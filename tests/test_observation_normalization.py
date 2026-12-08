from collections import Counter
from datetime import UTC, datetime
from io import BytesIO

import pytest

from backend.app.ingestion.normalization import (
    SYNC_ID, SYNC_VERSION, RejectedRecord, normalize_record, normalize_records,
)
from backend.app.ingestion.xml import staged_elements


def sample(**changes):
    return {
        "type": "HKQuantityTypeIdentifierHeartRate",
        "sourceName": "Synthetic Watch",
        "startDate": "2026-11-01 01:30:00 -0400",
        "endDate": "2026-11-01 01:15:00 -0500",
        "value": "60",
        "unit": "count/min",
        **changes,
    }


@pytest.mark.parametrize(("metric", "unit", "raw", "canonical", "canonical_unit"), [
    ("OxygenSaturation", "%", "0.975", "97.5", "%"),
    ("BodyFatPercentage", "%", "0.24", "24", "%"),
    ("WalkingAsymmetryPercentage", "%", "0", "0", "%"),
    ("AppleWalkingSteadiness", "%", "1", "100", "%"),
    ("DistanceWalkingRunning", "km", "1.25", "1250", "m"),
    ("Height", "cm", "175", "1.75", "m"),
    ("HeartRate", "count/min", "0", "0", "count/min"),
])
def test_numeric_measurements(metric, unit, raw, canonical, canonical_unit):
    revision = normalize_record(sample(
        type=f"HKQuantityTypeIdentifier{metric}", unit=unit, value=raw,
    ))["revision"]
    assert (revision["value"], revision["unit"]) == (raw, unit)
    assert revision["details"]["canonical_value"] == canonical
    assert revision["details"]["canonical_unit"] == canonical_unit


@pytest.mark.parametrize(("changes", "reason"), [
    ({"value": None}, "missing_value"),
    ({"value": ""}, "missing_value"),
    ({"unit": "bpm"}, "unsupported_unit"),
    ({"type": "Unlisted"}, "unsupported_type"),
    ({"type": "HKQuantityTypeIdentifierOxygenSaturation", "value": "97", "unit": "%"},
     "invalid_percentage"),
    ({"value": "NaN"}, "invalid_number"),
    ({"value": "1e999999999999999999999"}, "invalid_number"),
    ({"startDate": "2026-11-01 01:30:00"}, "invalid_timestamp"),
    ({"endDate": "2026-11-01 01:15:00 -0400"}, "reversed_interval"),
    ({"sourceName": ""}, "missing_source"),
])
def test_rejection_reasons(changes, reason):
    with pytest.raises(RejectedRecord, match=f"^{reason}$"):
        normalize_record(sample(**changes))


def test_category_keeps_value_without_a_unit():
    revision = normalize_record(sample(
        type="HKCategoryTypeIdentifierSleepAnalysis",
        value="HKCategoryValueSleepAnalysisAsleepREM", unit=None,
    ))["revision"]
    assert revision["details"]["canonical_value"] == revision["value"]
    assert revision["details"]["canonical_unit"] is None


def test_fallback_identity_and_dst_offsets():
    candidate = normalize_record(sample(creationDate="2026-11-01 12:00:00 +0530"))
    observation = candidate["observation"]
    assert observation["start_at"] == datetime(2026, 11, 1, 5, 30, tzinfo=UTC)
    assert observation["end_at"] == datetime(2026, 11, 1, 6, 15, tzinfo=UTC)
    assert (observation["start_offset_minutes"], observation["end_offset_minutes"]) == (-240, -300)
    assert candidate["revision"]["created_at"] == datetime(2026, 11, 1, 6, 30, tzinfo=UTC)
    assert candidate["revision"]["created_offset_minutes"] == 330
    key = observation["identity_key"]
    assert normalize_record(sample(value="60.0"))["observation"]["identity_key"] == key
    assert normalize_record(sample(value="61"))["observation"]["identity_key"] != key
    assert normalize_record(sample(sourceName="Synthetic Phone"))["observation"]["identity_key"] != key
    assert normalize_record(sample(device="Synthetic Watch 2"))["observation"]["identity_key"] != key
    assert normalize_record(sample(sourceVersion="2"))["observation"]["identity_key"] == key


def test_source_identity_ignores_only_leading_hkdevice_address():
    raw = "<<HKDevice: 0x1234>, name:Watch, hardware:Watch7,5, localIdentifier:0xCAFE>"
    original = normalize_record(sample(device=raw))
    different_address = normalize_record(sample(device=raw.replace("0x1234", "0xABCD")))
    assert original["source"]["device"] == raw
    assert original["source"]["identity_key"] == different_address["source"]["identity_key"]
    assert original["observation"] == different_address["observation"]
    assert original["revision"] == different_address["revision"]
    for changed_device in (raw.replace("Watch7,5", "Watch8,1"), raw.replace("0xCAFE", "0xBEEF")):
        assert normalize_record(sample(device=changed_device))["source"]["identity_key"] != (
            original["source"]["identity_key"]
        )


def sync(version):
    return [{"key": SYNC_ID, "value": "reading"}, {"key": SYNC_VERSION, "value": version}]


@pytest.mark.parametrize("metadata", [[], sync(""), sync("-1"), sync("1.5"), sync("9" * 19)])
def test_missing_or_invalid_sync_metadata_uses_fallback(metadata):
    candidate = normalize_record(sample(), metadata)
    assert candidate == normalize_record(sample())
    assert candidate["revision"]["created_at"] is None


def test_conflicting_sync_metadata_is_rejected():
    with pytest.raises(RejectedRecord, match="^conflicting_sync_metadata$"):
        normalize_record(sample(), sync("1") + sync("2"))


def record(position, workout=None, **changes):
    return {"position": position, "parent_position": workout, "kind": "Record",
            "attributes": sample(**changes)}


def metadata_for(position, version):
    return [{"parent_position": position, "kind": "MetadataEntry", "attributes": entry}
            for entry in sync(version)]


def test_run_normalization_accepts_revisions_and_quarantines_conflicts():
    candidates, rejected = normalize_records([
        record(1), *metadata_for(1, "1"),
        record(4, value="62"), *metadata_for(4, "2"),
        record(7, value="63"), *metadata_for(7, "2"),
        record(10, workout=9, value="63"), *metadata_for(10, "2"),
        record(13, value="64", sourceName="Synthetic Phone"), *metadata_for(13, "1"),
        record(16, value="61"), *metadata_for(16, "3"),
        record(19, value="62", sourceVersion="1"),
        record(20, value="62", sourceVersion="2"),
        record(21, unit="unknown"),
    ])
    assert rejected == {4: "conflicting_sync_revision", 7: "conflicting_sync_revision",
                        19: "ambiguous_fingerprint", 20: "ambiguous_fingerprint",
                        21: "unsupported_unit"}
    assert sorted(candidates) == [1, 10, 13, 16]
    assert candidates[1]["observation"] == candidates[16]["observation"]
    assert candidates[1]["revision"]["content_key"] != candidates[16]["revision"]["content_key"]
    assert candidates[16]["revision"]["details"]["sync_version"] == 3
    assert candidates[10]["workout_position"] == 9
    assert candidates[13]["observation"]["identity_key"] != candidates[1]["observation"]["identity_key"]


def test_staged_xml_preserves_workout_context_and_replay_key():
    xml = BytesIO(b"""<HealthData><Workout>
        <Record type="HKQuantityTypeIdentifierStepCount" sourceName="Watch" unit="count"
            value="1" startDate="2026-01-01 00:00:00 +0000" endDate="2026-01-01 00:00:00 +0000"/>
        <Record type="HKQuantityTypeIdentifierStepCount" sourceName="Watch" unit="count"
            value="1.0" startDate="2026-01-01 00:00:00 +0000" endDate="2026-01-01 00:00:00 +0000"/>
        </Workout></HealthData>""")
    candidates, rejected = normalize_records(staged_elements(xml, Counter()))
    assert rejected == {}
    assert candidates[2]["workout_position"] == candidates[3]["workout_position"] == 1
    assert candidates[2]["revision"]["content_key"] == candidates[3]["revision"]["content_key"]
