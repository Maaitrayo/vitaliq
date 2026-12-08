"""Normalize staged Apple Health records before promotion."""

import hashlib
import json
import re
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation


QUANTITY_UNITS = {
    "appleEffortScore": "EstimatedWorkoutEffortScore WorkoutEffortScore",
    "cm": "Height RunningVerticalOscillation WalkingStepLength",
    "count": "AppleSleepingBreathingDisturbances BodyMassIndex FlightsClimbed StepCount",
    "count/min": (
        "HeartRate HeartRateRecoveryOneMinute RespiratoryRate RestingHeartRate "
        "WalkingHeartRateAverage"
    ),
    "dBASPL": "EnvironmentalAudioExposure HeadphoneAudioExposure",
    "degC": "AppleSleepingWristTemperature",
    "kcal": "ActiveEnergyBurned BasalEnergyBurned",
    "kcal/hr·kg": "PhysicalEffort",
    "kg": "BodyMass LeanBodyMass",
    "km": "DistanceCycling DistanceWalkingRunning",
    "km/hr": "RunningSpeed WalkingSpeed",
    "m": "DistanceSwimming RunningStrideLength SixMinuteWalkTestDistance",
    "m/s": "StairAscentSpeed StairDescentSpeed",
    "min": "AppleExerciseTime AppleStandTime TimeInDaylight",
    "mL/min·kg": "VO2Max",
    "ms": "HeartRateVariabilitySDNN RunningGroundContactTime",
    "W": "RunningPower",
    "%": "AppleWalkingSteadiness BodyFatPercentage OxygenSaturation WalkingAsymmetryPercentage",
}
UNITS = {
    f"HKQuantityTypeIdentifier{name}": unit
    for unit, names in QUANTITY_UNITS.items()
    for name in names.split()
}
UNITS.update({
    f"HKCategoryTypeIdentifier{name}": None
    for name in ("AppleStandHour", "AudioExposureEvent", "LowHeartRateEvent",
                 "MindfulSession", "SleepAnalysis")
})
UNITS["HKDataTypeSleepDurationGoal"] = "hr"
SCALES = {"cm": ("m", -2), "km": ("m", 3), "%": ("%", 2)}
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
SYNC_ID = "HKMetadataKeySyncIdentifier"
SYNC_VERSION = "HKMetadataKeySyncVersion"
DEVICE_ADDRESS = re.compile(r"\A<<HKDevice: 0x[0-9a-fA-F]+>")


class RejectedRecord(ValueError):
    """A record cannot be normalized, with a safe reason code."""


def _key(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=True).encode()).hexdigest()


def source_fields(attributes):
    name = attributes.get("sourceName")
    if not name or not name.strip():
        raise RejectedRecord("missing_source")
    device = attributes.get("device") or None
    # The leading HKDevice address identifies an object in the exporter process.
    stable_device = DEVICE_ADDRESS.sub("<<HKDevice>", device) if device else None
    return {"identity_key": _key("apple-health-source-v1", name, stable_device),
            "name": name, "device": device}


def _timestamp(value):
    try:
        local = datetime.strptime(value, "%Y-%m-%d %H:%M:%S %z")
        offset = local.utcoffset()
        if offset.total_seconds() % 60:
            raise ValueError
        return local.astimezone(UTC), int(offset.total_seconds() // 60)
    except (TypeError, ValueError, OverflowError):
        raise RejectedRecord("invalid_timestamp") from None


def _measurement(metric, raw_value, unit):
    if raw_value is None or not raw_value.strip():
        raise RejectedRecord("missing_value")
    if metric not in UNITS:
        raise RejectedRecord("unsupported_type")
    if unit != UNITS[metric]:
        raise RejectedRecord("unsupported_unit")
    if unit is None:
        return raw_value, None
    if len(raw_value) > 128 or not NUMBER.fullmatch(raw_value):
        raise RejectedRecord("invalid_number")
    try:
        value = Decimal(raw_value)
    except InvalidOperation:
        raise RejectedRecord("invalid_number") from None
    if unit == "%" and not 0 <= value <= 1:
        raise RejectedRecord("invalid_percentage")
    canonical_unit, shift = SCALES.get(unit, (unit, 0))
    if not value:
        return "0", canonical_unit
    sign, digits, exponent = value.as_tuple()
    if abs(exponent) > 128:
        raise RejectedRecord("invalid_number")
    scaled = Decimal((sign, digits, exponent + shift))
    canonical = format(scaled, "f")
    if "." in canonical:
        canonical = canonical.rstrip("0").rstrip(".")
    return canonical, canonical_unit


def normalize_record(attributes, metadata=()):
    """Return source, observation and revision fields for one staged record."""
    source = source_fields(attributes)
    source_key = source["identity_key"]
    metric = attributes.get("type")
    raw_value, unit = attributes.get("value"), attributes.get("unit")
    canonical_value, canonical_unit = _measurement(metric, raw_value, unit)
    start, start_offset = _timestamp(attributes.get("startDate"))
    end, end_offset = _timestamp(attributes.get("endDate"))
    if end < start:
        raise RejectedRecord("reversed_interval")
    created = attributes.get("creationDate")
    created_at, created_offset = _timestamp(created) if created is not None else (None, None)

    sync = defaultdict(set)
    for entry in metadata:
        key = entry.get("key")
        if key in (SYNC_ID, SYNC_VERSION):
            sync[key].add(entry.get("value"))
    if any(len(values) > 1 for values in sync.values()):
        raise RejectedRecord("conflicting_sync_metadata")
    sync_id = next(iter(sync[SYNC_ID]), None)
    version_text = next(iter(sync[SYNC_VERSION]), None)
    version = None
    if sync_id and sync_id.strip() and version_text and re.fullmatch(r"[0-9]{1,19}", version_text):
        supplied_version = int(version_text)
        if 0 < supplied_version <= 2**63 - 1:
            version = supplied_version

    interval = (start.isoformat(), end.isoformat())
    if version is None:
        identity = _key("apple-health-record-v1", source_key, metric, *interval,
                        canonical_value, canonical_unit)
    else:
        identity = _key("apple-health-sync-v1", source_key, metric, sync_id)
    source_version = attributes.get("sourceVersion")
    content_key = _key("apple-health-content-v1", identity, version, *interval,
                       canonical_value, canonical_unit, start_offset, end_offset,
                       created_at.isoformat() if created_at is not None else None,
                       created_offset, source_version)
    return {
        "source": source,
        "observation": {
            "identity_key": identity, "metric_type": metric,
            "start_at": start, "end_at": end,
            "start_offset_minutes": start_offset, "end_offset_minutes": end_offset,
        },
        "revision": {
            "content_key": content_key, "value": raw_value, "unit": unit,
            "created_at": created_at, "created_offset_minutes": created_offset,
            "source_version": source_version,
            "details": {
                "canonical_value": canonical_value, "canonical_unit": canonical_unit,
                "sync_version": version,
            },
        },
    }


def normalize_records(elements):
    """Return candidates and rejection codes keyed by staged position for one run."""
    # shortcut: holds one run in memory, use database-backed conflict grouping for full-export promotion.
    records = {}
    metadata = defaultdict(list)
    for element in elements:
        if element["kind"] == "Record":
            records[element["position"]] = element
        if (element["kind"] == "MetadataEntry"
                and element["attributes"].get("key") in (SYNC_ID, SYNC_VERSION)):
            metadata[element["parent_position"]].append(element["attributes"])

    accepted = {}
    rejected = {}
    groups = defaultdict(list)
    for position, record in records.items():
        try:
            candidate = normalize_record(record["attributes"], metadata.get(position, ()))
        except RejectedRecord as error:
            rejected[position] = str(error)
            continue
        workout_position = record["parent_position"]
        candidate["workout_position"] = workout_position
        observation = candidate["observation"]
        groups[workout_position, observation["identity_key"]].append(position)
        accepted[position] = candidate

    for positions in groups.values():
        if len(positions) == 1:
            continue
        versions = defaultdict(list)
        intervals = set()
        for position in positions:
            candidate = accepted[position]
            observation, revision = candidate["observation"], candidate["revision"]
            intervals.add(tuple(observation[field] for field in (
                "start_at", "end_at", "start_offset_minutes", "end_offset_minutes",
            )))
            versions[revision["details"]["sync_version"]].append(position)
        for version, members in versions.items():
            content_keys = {accepted[position]["revision"]["content_key"] for position in members}
            if len(content_keys) == 1 and len(intervals) == 1:
                continue
            reason = "ambiguous_fingerprint" if version is None else "conflicting_sync_revision"
            for position in members:
                del accepted[position]
                rejected[position] = reason
    return accepted, rejected
