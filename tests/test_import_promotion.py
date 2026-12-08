import json
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from xml.sax.saxutils import quoteattr

import pytest
from sqlalchemy import func, insert, select

from backend.app.ingestion import __main__ as intake_cli, promotion
from backend.app.ingestion.service import stage_export
from backend.app.models import (
    ActivitySummary, ImportRunMember, Observation, ObservationRevision, PromotionAttempt, Source,
    Workout, WorkoutChild,
)
from test_export_intake import staging_engine


START = "2026-12-08 08:00:00 +0530"
END = "2026-12-08 08:30:00 +0530"


def record(value, *, metric="HeartRate", unit="count/min", version=None, sync_id="sample"):
    metadata = "" if version is None else (
        f'<MetadataEntry key="HKMetadataKeySyncIdentifier" value="{sync_id}"/>'
        f'<MetadataEntry key="HKMetadataKeySyncVersion" value="{version}"/>'
    )
    return (f'<Record type="HKQuantityTypeIdentifier{metric}" sourceName="Watch" '
            f'unit="{unit}" value="{value}" startDate="{START}" endDate="{END}">'
            f'{metadata}</Record>')


def effort(value="6"):
    return record(value, metric="WorkoutEffortScore", unit="appleEffortScore")


def workout(*children, activity="HKWorkoutActivityTypeWalking"):
    return (f'<Workout workoutActivityType="{activity}" sourceName="Watch" '
            f'startDate="{START}" endDate="{END}">{"".join(children)}</Workout>')


def stage(engine, tmp_path, name, *elements):
    folder = tmp_path / name
    folder.mkdir()
    (folder / "export.xml").write_text("<HealthData>" + "".join(elements) + "</HealthData>",
                                      encoding="utf-8")
    return stage_export(engine, tmp_path, folder)["run_id"]


def count(engine, model):
    with engine.connect() as connection:
        return connection.scalar(select(func.count()).select_from(model))


def test_promotion_replays_and_reconciles_revisions(staging_engine, tmp_path, monkeypatch):
    engine = staging_engine
    monkeypatch.setattr(promotion, "BATCH_SIZE", 1)
    first = stage(engine, tmp_path, "first", record("70", version=1), record("4", unit="bogus"))
    initial = promotion.promote_run(engine, first)
    assert initial["counts"] == {
        "staged": 2, "accepted": 1, "duplicates": 0, "rejected": 1, "linked": 0,
        "new_links": 0, "new_observations": 1, "new_revisions": 0,
    }
    assert initial["reasons"] == {"unsupported_unit": 1}
    same_bytes = stage(engine, tmp_path, "copy", record("70", version=1), record("4", unit="bogus"))
    assert same_bytes == first
    assert promotion.promote_run(engine, same_bytes) == {**initial, "reused": True}
    equivalent = stage(engine, tmp_path, "equivalent", record("70.0", version=1), "\n")
    assert equivalent != first
    assert promotion.promote_run(engine, equivalent)["counts"]["duplicates"] == 1

    later = stage(engine, tmp_path, "later", record("70", version=1), record("75", version=2),
                  record("76", version=3), record("77", version=3), record("80"))
    report = promotion.promote_run(engine, later)
    assert report["counts"]["new_observations"] == 1
    assert report["counts"]["new_revisions"] == 1
    assert report["counts"]["duplicates"] == 1
    assert report["reasons"] == {"conflicting_sync_revision": 2}
    conflicting = stage(engine, tmp_path, "conflicting", record("79", version=2))
    assert promotion.promote_run(engine, conflicting)["reasons"] == {"conflicting_sync_revision": 1}
    assert count(engine, Observation) == 2
    assert count(engine, ObservationRevision) == 3
    assert count(engine, ImportRunMember) == 5


def test_workout_links_summary_and_later_standalone_copy(staging_engine, tmp_path):
    engine = staging_engine
    summary = '<ActivitySummary dateComponents="2026-12-08" activeEnergyBurned="25"/>'
    event = '<WorkoutEvent type="pause"><MetadataEntry key="key" value="value"/></WorkoutEvent>'
    group = '<WorkoutZoneGroup><WorkoutZone zoneIndex="1"/></WorkoutZoneGroup>'
    first = stage(engine, tmp_path, "first", effort(), summary)
    promotion.promote_run(engine, first)

    second = stage(engine, tmp_path, "linked", effort(), workout(event, group, effort()), summary)
    report = promotion.promote_run(engine, second)
    assert report["counts"] == {
        "staged": 4, "accepted": 1, "duplicates": 3, "rejected": 0, "linked": 2,
        "new_links": 1, "new_observations": 0, "new_revisions": 0,
    }
    assert count(engine, Workout) == count(engine, ActivitySummary) == count(engine, Observation) == 1
    assert count(engine, WorkoutChild) == 2
    with engine.connect() as connection:
        assert connection.scalar(select(Observation.workout_id)) == connection.scalar(select(Workout.id))
        details = connection.scalar(select(WorkoutChild.details).where(WorkoutChild.kind == "WorkoutZoneGroup"))
        assert details["children"][0]["attributes"] == {"zoneIndex": "1"}
    third = stage(engine, tmp_path, "standalone", effort(), "\n")
    assert promotion.promote_run(engine, third)["counts"]["duplicates"] == 1
    assert count(engine, Observation) == 1


def test_effort_ambiguity_and_summary_conflict_preserve_published_rows(staging_engine, tmp_path):
    engine = staging_engine
    first = stage(engine, tmp_path, "first", effort(),
                  '<ActivitySummary dateComponents="2026-12-08" activeEnergyBurned="25"/>')
    promotion.promote_run(engine, first)
    second = stage(engine, tmp_path, "ambiguous", effort(), workout(effort()),
                   workout(effort(), activity="HKWorkoutActivityTypeRunning"),
                   '<ActivitySummary dateComponents="2026-12-08" activeEnergyBurned="35"/>')
    report = promotion.promote_run(engine, second)
    assert report["reasons"] == {"ambiguous_effort_link": 3, "conflicting_activity_summary": 1}
    assert report["counts"]["accepted"] == 2
    with engine.connect() as connection:
        assert connection.execute(select(Observation.workout_id)).all() == [(None,)]
        assert connection.scalar(select(ActivitySummary.measures)) == {"activeEnergyBurned": "25"}


def test_export_device_address_changes_reuse_observations_workouts_and_summaries(staging_engine, tmp_path):
    engine = staging_engine

    def export(address, hardware="Watch7,5"):
        device = quoteattr(f"<<HKDevice: {address}>, name:Watch, hardware:{hardware}>")
        summary = '<ActivitySummary dateComponents="2026-12-08" sourceName="Watch"/>'
        return tuple(element.replace('sourceName="Watch"', f'sourceName="Watch" device={device}')
                     for element in (record("70"), workout(effort()), summary))

    first = stage(engine, tmp_path, "first", *export("0x1234"))
    second = stage(engine, tmp_path, "second", *export("0xABCD"))
    promotion.promote_run(engine, first)
    replay = promotion.promote_run(engine, second)
    assert replay["counts"]["duplicates"] == 4
    assert replay["counts"]["linked"] == 1
    assert replay["counts"]["new_observations"] == 0
    assert replay["reasons"] == {}
    assert count(engine, Source) == 1
    third = stage(engine, tmp_path, "distinct", *export("0x1234", "Watch8,1"))
    assert promotion.promote_run(engine, third)["counts"]["new_observations"] == 2
    assert count(engine, Source) == count(engine, Workout) == count(engine, ActivitySummary) == 2


def test_failure_rolls_back_writes_and_retry_keeps_attempt_history(staging_engine, tmp_path, monkeypatch):
    engine = staging_engine
    first = stage(engine, tmp_path, "first", record("70"))
    promotion.promote_run(engine, first)
    second = stage(engine, tmp_path, "second", record("75"))
    publish = promotion._publish

    def fail_after_writes(connection, run_id, progress):
        publish(connection, run_id, progress)
        assert connection.scalar(select(func.count()).select_from(Observation)) == 2
        assert count(engine, Observation) == 1
        raise RuntimeError("synthetic failure")

    with monkeypatch.context() as patch:
        patch.setattr(promotion, "_publish", fail_after_writes)
        with pytest.raises(promotion.PromotionError, match="^promotion_failed$") as failure:
            promotion.promote_run(engine, second)
    assert count(engine, Observation) == 1
    assert count(engine, ImportRunMember) == 1
    with engine.begin() as connection:
        interrupted = connection.scalar(insert(PromotionAttempt).values(run_id=second)
                                        .returning(PromotionAttempt.id))
    success = promotion.promote_run(engine, second)
    assert count(engine, Observation) == 2
    with engine.connect() as connection:
        attempts = connection.execute(select(
            PromotionAttempt.id, PromotionAttempt.status, PromotionAttempt.report,
        ).where(PromotionAttempt.run_id == second).order_by(PromotionAttempt.id)).all()
    assert attempts == [
        (failure.value.report["attempt_id"], "failed", {"code": "promotion_failed"}),
        (interrupted, "failed", {"code": "interrupted"}),
        (success["attempt_id"], "succeeded", {"counts": success["counts"], "reasons": {}}),
    ]


def test_concurrent_promotion_serializes_across_runs(staging_engine, tmp_path, monkeypatch):
    engine = staging_engine
    first = stage(engine, tmp_path, "first", record("70"))
    second = stage(engine, tmp_path, "second", record("70.0"))
    entered, release, second_started, second_entered = Event(), Event(), Event(), Event()
    publish = promotion._publish

    def hold_first(connection, run_id, progress):
        if run_id == first:
            entered.set()
            assert release.wait(10)
        else:
            second_entered.set()
        return publish(connection, run_id, progress)

    def promote_second():
        second_started.set()
        return promotion.promote_run(engine, second)

    monkeypatch.setattr(promotion, "_publish", hold_first)
    with ThreadPoolExecutor(max_workers=2) as executor:
        a = executor.submit(promotion.promote_run, engine, first)
        try:
            assert entered.wait(10)
            b = executor.submit(promote_second)
            assert second_started.wait(10)
            assert not second_entered.wait(0.3)
        finally:
            release.set()
        assert a.result(timeout=10)["counts"]["new_observations"] == 1
        assert b.result(timeout=10)["counts"]["duplicates"] == 1
    assert count(engine, Observation) == 1


def test_promotion_cli_reports_success_and_unknown_run(staging_engine, tmp_path, monkeypatch, capsys):
    run_id = stage(staging_engine, tmp_path, "first", record("70"))
    monkeypatch.setattr(intake_cli, "create_engine", lambda *args, **kwargs: staging_engine)
    monkeypatch.setattr("sys.argv", ["ingestion", "--promote-run", str(run_id)])
    monkeypatch.setattr(sys.stderr, "isatty", lambda: True)
    intake_cli.main()
    output = capsys.readouterr()
    report = json.loads(output.out)
    assert report["counts"]["accepted"] == 1
    assert "Waiting for promotion lock" in output.err
    assert "Preparing staged positions [####################] 100% 1/1" in output.err
    assert "Reconciling and publishing records" in output.err
    assert output.err.endswith("Committing promotion\n")
    intake_cli.main()
    output = capsys.readouterr()
    assert json.loads(output.out) == {**report, "reused": True}
    assert "Preparing staged positions" not in output.err
    monkeypatch.setattr(sys.stderr, "isatty", lambda: False)
    intake_cli.main()
    output = capsys.readouterr()
    assert json.loads(output.out) == {**report, "reused": True}
    assert output.err == ""
    monkeypatch.setattr("sys.argv", ["ingestion", "--promote-run", "999999"])
    with pytest.raises(SystemExit, match="1"):
        intake_cli.main()
    assert json.loads(capsys.readouterr().out)["code"] == "run_not_staged"
