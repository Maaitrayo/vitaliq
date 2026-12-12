import json
from copy import deepcopy
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert, text

from backend.app import main
from backend.app.analytics.activity import EXERCISE, STEPS
from backend.app.models import ActivitySummary, Observation, ObservationRevision, Source, Workout, WorkoutChild
from backend.app.schemas.metrics import DateWindow
from backend.app.services import metrics
from test_export_intake import staging_engine


HEART = "HKQuantityTypeIdentifierHeartRate"
DISTANCE = "HKQuantityTypeIdentifierDistanceWalkingRunning"
OBSERVATIONS = f"/api/v1/metrics/{HEART}/observations"
PERIOD = {"start_date": "2026-03-07", "end_date": "2026-03-10", "timezone": "America/New_York"}
HEART_FIXTURE = json.loads((Path(__file__).with_name("fixtures") / "heart.json").read_text(encoding="utf-8"))
SLEEP_FIXTURE = json.loads((Path(__file__).with_name("fixtures") / "sleep.json").read_text(encoding="utf-8"))
ACTIVITY_FIXTURE = json.loads((Path(__file__).with_name("fixtures") / "activity.json").read_text(encoding="utf-8"))


@pytest.fixture
def client(staging_engine, monkeypatch):
    monkeypatch.delenv("VITALIQ_SLEEP_TARGET_MINUTES", raising=False)
    monkeypatch.setattr(main, "create_engine", lambda *args, **kwargs: staging_engine)
    with TestClient(main.app) as client:
        yield client


def test_activity_and_workouts_match_dashboard_fixture(client, staging_engine):
    fixture = ACTIVITY_FIXTURE
    watch, phone = fixture["watch"], fixture["phone"]
    with staging_engine.begin() as connection:
        connection.execute(insert(Source), [
            {"id": source, "name": "private-fixture-source", "identity_key": f"{source:064x}",
             "device": f"<<HKDevice: 0xFE>, hardware:{hardware}>"}
            for source, hardware in ((1, "Watch7,5"), (2, "iPhone16,1"))
        ])
        for session, source in (
            ({**watch, "id": 1, "start_at": "2026-11-30T05:00:00Z", "end_at": "2026-11-30T06:00:00Z"}, 1),
            ({**watch, "id": 2, "start_at": "2026-12-01T05:00:00Z", "end_at": "2026-12-01T06:00:00Z"}, 1),
            (watch, 1), (phone, 2),
            ({**watch, "id": 5, "start_at": "2026-12-02T19:00:00Z", "end_at": "2026-12-02T20:00:00Z"}, 1),
            ({**watch, "id": 6, "start_at": "2026-11-25T05:00:00Z", "end_at": "2026-11-25T06:00:00Z",
              "duration": "1200", "duration_unit": "s"}, 1),
        ):
            connection.execute(insert(Workout).values(
                id=session["id"], source_id=source, identity_key=f"{session['id']:064x}",
                activity_type=session["activity_type"], start_at=datetime.fromisoformat(session["start_at"]),
                end_at=datetime.fromisoformat(session["end_at"]), start_offset_minutes=0, end_offset_minutes=0,
                duration=session["duration"], duration_unit=session["duration_unit"],
            ))
        connection.execute(insert(WorkoutChild), [
            {"workout_id": 3, "kind": "WorkoutStatistics", "position": 1, "details": {
                "attributes": {"type": HEART, "unit": "count/min", "average": "130"}, "children": [],
            }},
            {"workout_id": 3, "kind": "WorkoutActivity", "position": 1, "details": {
                "attributes": {}, "children": [{"kind": "WorkoutStatistics", "attributes": {
                    "type": DISTANCE, "unit": "km", "sum": "3.5",
                }, "children": []}],
            }},
            {"workout_id": 3, "kind": "WorkoutZoneGroup", "position": 1, "details": {
                "attributes": {"type": HEART, "unit": "count/min"},
                "children": [
                    {"kind": "WorkoutZone", "attributes": {"maximum": "120", "duration": "5", "durationUnit": "min"}},
                    {"kind": "WorkoutZone", "attributes": {"minimum": "120", "duration": "600", "durationUnit": "s"}},
                ],
            }},
        ])
        start, end, *_ = fixture["steps_input"][-1]
        rows = [(STEPS, t0, t1, source, value, None) for t0, t1, source, value in fixture["steps_input"]]
        rows.append((EXERCISE, start, end, 1, "4", None))
        for metric, source, value, parent in [
            ("WorkoutEffortScore", 1, "7", 3), ("WorkoutEffortScore", 2, "7", 3),
            ("EstimatedWorkoutEffortScore", 1, "5", 3), ("WorkoutEffortScore", 1, "10", None),
        ]:
            rows.append((f"HKQuantityTypeIdentifier{metric}", watch["start_at"], watch["end_at"], source, value, parent))
        for identity, (metric, t0, t1, source, value, parent) in enumerate(rows, 1):
            connection.execute(insert(Observation).values(
                id=identity, source_id=source, workout_id=parent, identity_key=f"{identity:064x}", metric_type=metric,
                start_at=datetime.fromisoformat(t0), end_at=datetime.fromisoformat(t1),
                start_offset_minutes=0, end_offset_minutes=0,
            ))
            connection.execute(insert(ObservationRevision).values(
                observation_id=identity, content_key=f"{identity:064x}", revision_number=1,
                value="1" if identity == 4 else value, details={"canonical_value": "1" if identity == 4 else value},
            ))
            if identity == 4:
                connection.execute(insert(ObservationRevision).values(
                    observation_id=identity, content_key="a" * 64, revision_number=2, value=value,
                    details={"canonical_value": value},
                ))
        connection.execute(insert(ActivitySummary).values(
            local_date=date.fromisoformat(fixture["date"]), measures=fixture["ring_summary"],
        ))

    response = client.get("/api/v1/activity", params={"date": fixture["date"], "scope": "periods"})
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    report = response.json()
    daily = client.get("/api/v1/activity", params={"date": fixture["date"]}).json()
    assert report["measures"] == daily["measures"]
    assert daily["week"] is None and daily["month"] is None
    assert daily["goals"] == daily["trend"] == []
    assert daily["training_load"] is None
    assert daily["recovery"] is None
    assert report["training_load"] == fixture["training_load"]
    assert "private-fixture" not in response.text
    overview_response = client.get("/api/v1/activity", params={
        "date": fixture["date"], "include_recovery": True,
    })
    assert overview_response.status_code == 200
    assert overview_response.headers["cache-control"] == "no-store"
    overview = overview_response.json()
    recovery = overview["recovery"]
    assert overview["training_load"] is None
    assert (recovery["method"], recovery["current_end"], recovery["value"]) == ("volume", fixture["date"], "80")
    assert recovery["current_count"] == recovery["recent_workouts"] == 3
    assert recovery["reason"] == "insufficient_history"
    assert report["goals"] == fixture["goals"]
    assert report["trend"] == fixture["trend"]
    assert report["measures"][STEPS]["value"] == fixture["steps"]
    assert report["measures"][EXERCISE]["ring_check"] == {
        "values": ["6"], "status": "discrepancy", "difference": "-2",
    }
    assert daily["workout_count"] == fixture["daily_workouts"]
    for key, name, observed in [("week", "weekly", 3), ("month", "monthly", 2)]:
        assert report[key]["start_date"] == fixture[f"{key}_start"]
        assert report[key]["end_date"] == fixture["end_date"]
        assert report[key]["workout_count"] == fixture[f"{name}_workouts"]
        assert report[key]["measures"][STEPS] == {
            "unit": "count", "value": fixture[f"{name}_steps"], "observed_days": observed, "flagged_days": observed,
        }
    first_day = client.get("/api/v1/activity", params={"date": fixture["week_start"]}).json()
    assert "cross_midnight" in first_day["measures"][STEPS]["flags"]

    window = {"start_date": fixture["month_start"], "end_date": fixture["end_date"], "timezone": fixture["timezone"]}
    response = client.get("/api/v1/workouts", params={**window, "limit": 1})
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert "private-fixture" not in response.text
    first = response.json()
    assert first["workouts"] == [phone]
    cursor = first["next_cursor"]
    second = client.get("/api/v1/workouts", params={
        **window, "limit": 1, "after_start_at": cursor["start_at"], "after_id": cursor["id"],
    }).json()
    assert second["workouts"] == [watch]
    filtered = client.get("/api/v1/workouts", params={**window, "source": "iphone"}).json()
    assert filtered == {"workouts": [phone], "next_cursor": None}
    filtered_report = client.get("/api/v1/activity", params={
        "date": fixture["date"], "source": "iphone", "scope": "periods",
    }).json()
    assert filtered_report["measures"] == report["measures"]
    assert filtered_report["goals"] == report["goals"]
    assert filtered_report["trend"] == [
        {**point, "workout_count": count} for point, count in zip(fixture["trend"], (0, 1), strict=True)
    ]
    assert filtered_report["workout_count"] == filtered_report["month"]["workout_count"] == 1
    assert filtered_report["training_load"]["recent_workouts"] == 1
    assert filtered_report["training_load"]["volume"]["recent"]["totals"] == []
    assert filtered_report["training_load"]["recorded_effort"]["recent"]["sessions"] == 0
    assert filtered_report["training_load"]["zones"] == []
    assert client.get("/api/v1/workouts", params={**window, "after_id": 1}).status_code == 422
    assert client.get("/api/v1/activity", params={"date": fixture["date"], "source": "invalid"}).status_code == 422


def test_activity_goals_preserve_zero_and_hide_conflicting_or_invalid_fields(client, staging_engine):
    day = date(2026, 12, 3)
    with staging_engine.begin() as connection:
        connection.execute(insert(Source).values(id=1, name="Synthetic", identity_key="a" * 64))
        connection.execute(insert(ActivitySummary), [
            {"local_date": day, "source_id": None, "measures": {
                "activeEnergyBurned": "500", "activeEnergyBurnedUnit": "kJ", "activeEnergyBurnedGoal": "300",
                "appleExerciseTime": "0", "appleExerciseTimeGoal": "0",
                "appleStandHours": "8", "appleStandHoursGoal": "12",
            }},
            {"local_date": day, "source_id": 1, "measures": {"appleStandHours": "4", "appleStandHoursGoal": "10"}},
        ])
    result = client.get("/api/v1/activity", params={"date": day.isoformat(), "scope": "periods"})
    assert result.status_code == 200
    report = result.json()
    assert report["goals"] == [
        {"kind": "move", "unit": "kcal", "value": None, "goal": None},
        {"kind": "exercise", "unit": "min", "value": "0", "goal": None},
        {"kind": "stand", "unit": "h", "value": None, "goal": None},
    ]
    assert report["trend"][-1] == {
        "date": day.isoformat(), "steps": None, "exercise_minutes": None, "workout_count": 0,
    }


def test_empty_catalog_coverage_and_invalid_parameters(client):
    catalog = {metric["id"]: metric for metric in client.get("/api/v1/metrics").json()}
    assert catalog[DISTANCE]["unit"] == "m"
    assert catalog["HKCategoryTypeIdentifierSleepAnalysis"]["value_kind"] == "category"
    assert client.get(OBSERVATIONS, params=PERIOD).json()["samples"] == []
    response = client.get("/api/v1/overview", params={**PERIOD, "metric_id": [DISTANCE, HEART]})
    assert response.status_code == 200
    assert [item["metric"]["id"] for item in response.json()["metrics"]] == [DISTANCE, HEART]
    assert response.json()["metrics"][0]["days"][0] == {
        "date": "2026-03-07", "sample_count": 0, "null_reason": "no_observations",
    }
    assert response.headers["Cache-Control"] == "no-store"
    for update in ({"end_date": "2026-03-07"}, {"end_date": "2026-03-06"},
                   {"end_date": "2026-04-08"}, {"timezone": "private-zone"},
                   {"limit": 501}, {"after_id": 1},
                   {"after_start_at": "2026-03-07T05:00:00", "after_id": 1}):
        invalid = client.get(OBSERVATIONS, params={**PERIOD, **update})
        assert invalid.status_code == 422
        assert "private-zone" not in invalid.text
    assert client.get("/api/v1/metrics/unknown/observations", params=PERIOD).status_code == 404
    assert client.get("/api/v1/overview", params={**PERIOD, "metric_id": "unknown"}).status_code == 422
    assert client.get("/api/v1/overview", params={
        **PERIOD, "metric_id": [HEART] * 9,
    }).status_code == 422


def test_heart_report_matches_dashboard_fixture(client, staging_engine):
    fixture = HEART_FIXTURE
    date_start = datetime.fromisoformat("2026-12-08T03:00:00Z")
    date_end = datetime.fromisoformat("2026-12-08T03:10:00Z")
    with staging_engine.begin() as connection:
        connection.execute(insert(Source), [
            {"id": i, "name": f"private-fixture-source-{i}", "identity_key": f"{i:064x}"}
            for i in (1, 2)
        ])
        for workout_id, duration in ((1, "10"), (2, "1"), (3, "10")):
            connection.execute(insert(Workout).values(
                id=workout_id, source_id=1, identity_key=f"{workout_id:064x}",
                start_at=date_start, end_at=date_end, start_offset_minutes=330, end_offset_minutes=330,
                activity_type="HKWorkoutActivityTypeRunning", duration=duration, duration_unit="min",
            ))
            definition = deepcopy(fixture["zone_definition"])
            if workout_id == 3:
                definition["children"][1]["attributes"]["minimum"] = "130"
                definition = {"attributes": {"duration": "10", "durationUnit": "min"},
                              "children": [{"kind": "WorkoutZoneGroup", **definition}]}
            connection.execute(insert(WorkoutChild).values(
                workout_id=workout_id, kind="WorkoutActivity" if workout_id == 3 else "WorkoutZoneGroup",
                position=1, details=definition,
            ))

        for observation_id, (metric, timestamp, source, value, *workout) in enumerate(fixture["observations"], 1):
            moment = datetime.fromisoformat(timestamp)
            metric_id = f"HKQuantityTypeIdentifier{metric}"
            connection.execute(insert(Observation).values(
                id=observation_id, source_id=source, identity_key=f"{observation_id:064x}", metric_type=metric_id,
                start_at=moment, end_at=moment, start_offset_minutes=330, end_offset_minutes=330,
                workout_id=workout[0] if workout else None,
            ))
            # Each older revision would skew the dashboard value and sample count if read.
            for revision, sample in ((1, "999"), (2, value)):
                connection.execute(insert(ObservationRevision).values(
                    observation_id=observation_id, revision_number=revision,
                    content_key=f"{observation_id * 2 + revision:064x}", value=sample,
                    unit=metrics.METRICS[metric_id].unit, details={"canonical_value": sample},
                ))

    response = client.get("/api/v1/heart", params=fixture["window"])
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert "private-fixture" not in response.text
    report = response.json()
    assert report["window"] == fixture["window"]
    entries = {entry["metric"]["id"]: entry for entry in report["metrics"]}
    for expected in fixture["expected_points"]:
        expected = expected.copy()
        entry = entries[f"HKQuantityTypeIdentifier{expected.pop('metric')}"]
        point, = [p for p in entry["days"] if p["date"] == fixture["date"] and
                  p["source_id"] == expected["source_id"] and p["local_hour"] == expected["local_hour"]]
        assert {key: point[key] for key in expected} == expected
        assert point["baseline_start"] == "2026-11-10"
    heart, = [p for p in entries[HEART]["days"] if p["date"] == fixture["date"]]
    assert (heart["value"], heart["sample_count"]) == ("152", 3)
    resting = [signal for signal in report["recovery"] if signal["method"] == "resting_hr"]
    first_resting, second_resting = resting
    assert (first_resting["value"], first_resting["baseline"], first_resting["direction"]) == ("64", "57", "above")
    assert (second_resting["source_id"], second_resting["reason"]) == (2, "insufficient_history")
    hrv = [signal for signal in report["recovery"] if signal["method"] == "sdnn"]
    assert {signal["local_hour"] for signal in hrv} == {6, 7}
    first, over_scope, invalid = report["workouts"]
    assert first == fixture["expected_workout"]
    assert over_scope["running_heart_rate"] == []
    assert over_scope["zone_groups"][0]["reason"] == "insufficient_interval_coverage"
    assert over_scope["zone_groups"][0]["zones"] == []
    assert invalid["zone_groups"][0]["reason"] == "invalid_zone_definition"
    assert invalid["zone_groups"][0]["activity_position"] == 1


def test_heart_report_empty_and_validates_window(client):
    window = HEART_FIXTURE["window"]
    response = client.get("/api/v1/heart", params=window)
    assert response.status_code == 200
    assert len(response.json()["metrics"]) == 5
    assert all(not entry["days"] for entry in response.json()["metrics"])
    assert response.json()["workouts"] == []
    for invalid in ({"timezone": "UTC"}, {"start_date": "2026-11-01"}):
        response = client.get("/api/v1/heart", params={**window, **invalid})
        assert response.status_code == 422
        assert response.headers["cache-control"] == "no-store"


def test_sleep_report_matches_dashboard_fixture(client, staging_engine, monkeypatch):
    fixture = SLEEP_FIXTURE
    with staging_engine.begin() as connection:
        connection.execute(insert(Source), [
            {"id": source, "name": f"private-sleep-source-{source}", "identity_key": f"{source:064x}"}
            for source in (1, 2)
        ])
        for identity, (start, end, source, category, *prior) in enumerate(fixture["observations"], 1):
            connection.execute(insert(Observation).values(
                id=identity, source_id=source, metric_type=metrics.SLEEP, identity_key=f"{identity:064x}",
                start_at=datetime.fromisoformat(start), end_at=datetime.fromisoformat(end),
                start_offset_minutes=330, end_offset_minutes=330,
            ))
            for revision, kind in enumerate([*prior, category], 1):
                value = f"HKCategoryValueSleepAnalysis{kind}"
                connection.execute(insert(ObservationRevision).values(
                    observation_id=identity, revision_number=revision, content_key=f"{identity * 3 + revision:064x}",
                    value=value, details={"canonical_value": value},
                ))

    params = {"start_date": "2026-12-07", "end_date": "2026-12-09", "timezone": "Asia/Kolkata"}
    response = client.get("/api/v1/sleep", params={**params, "detail_date": fixture["date"]})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert "private-sleep-source" not in response.text
    assert "source_id" not in response.text
    report = response.json()
    assert report["window"] == params
    assert report["timeline"] == fixture["expected_timeline"]
    assert report["recovery"]["method"] == "sleep_duration"
    assert report["recovery"]["reference_count"] == 2
    assert report["recovery"]["reason"] == "insufficient_history"
    missing, selected = report["days"]
    assert missing["primary"] is None
    assert missing["trend"]["observed_nights"] == 2
    assert missing["trend"]["onset_spread_seconds"] is None
    assert selected["primary"] == fixture["expected_night"]
    assert selected["other_episodes"] == [fixture["expected_nap"]]
    assert selected["trend"]["observed_nights"] == 3
    for key, value in fixture["expected_timing"].items():
        assert selected["trend"][key] == pytest.approx(value)
    assert selected["trend"]["shortfall_null_reason"] == "target_not_set"
    assert selected["trend"]["shortfall_seconds"] is None

    monkeypatch.setattr(main.app.state, "sleep_target_minutes", 480)
    overview = client.get("/api/v1/sleep", params={**params, "start_date": fixture["date"]}).json()
    assert overview["timeline"] == []
    assert overview["days"][0]["primary"] == selected["primary"]
    assert overview["target_minutes"] == 480
    assert overview["recovery"] == report["recovery"]
    assert overview["days"][0]["trend"]["shortfall_nights"] == 3
    assert overview["days"][0]["trend"]["shortfall_seconds"] == 10800


def test_sleep_report_empty_and_validates_dates(client):
    params = {"start_date": "2026-12-08", "end_date": "2026-12-09", "timezone": "Asia/Kolkata"}
    response = client.get("/api/v1/sleep", params={**params, "detail_date": "2026-12-08"})
    assert response.status_code == 200
    report = response.json()
    assert report["timeline"] == []
    assert report["days"][0]["primary"] is None
    for invalid in ({"timezone": "UTC"}, {"detail_date": "2026-12-09"}, {"start_date": "2026-11-01"}):
        response = client.get("/api/v1/sleep", params={**params, **invalid})
        assert response.status_code == 422
        assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("value", ["0", "-8", "7.5", "1441", "invalid"])
def test_sleep_target_rejects_invalid_configuration(monkeypatch, value):
    monkeypatch.setenv("VITALIQ_SLEEP_TARGET_MINUTES", value)
    with pytest.raises(ValueError, match="VITALIQ_SLEEP_TARGET_MINUTES"):
        main.sleep_target_minutes()


def test_sleep_target_can_be_configured(monkeypatch):
    monkeypatch.setenv("VITALIQ_SLEEP_TARGET_MINUTES", "480")
    assert main.sleep_target_minutes() == 480


def test_page_ties_latest_revision_and_local_day_boundaries(client, staging_engine):
    moments = (
        "2026-03-07T04:59:59+00:00", "2026-03-08T04:59:59+00:00",
        "2026-03-08T05:00:00+00:00", "2026-03-08T05:00:00+00:00",
        "2026-03-09T03:59:59+00:00", "2026-03-10T04:00:00+00:00",
    )
    with staging_engine.begin() as connection:
        connection.execute(insert(Source), [
            {"id": i, "name": f"Synthetic {i}", "identity_key": f"{i:064x}"}
            for i in (1, 2)
        ])
        for i, moment in enumerate(moments, 1):
            instant = datetime.fromisoformat(moment)
            connection.execute(insert(Observation).values(
                id=i, source_id=2 if i == 4 else 1, identity_key=f"{i:064x}",
                metric_type=HEART, start_at=instant, end_at=instant,
                start_offset_minutes=0, end_offset_minutes=0,
            ))
            connection.execute(insert(ObservationRevision).values(
                observation_id=i, revision_number=1, content_key=f"{i:064x}",
                value="63", unit="count/min", details={"canonical_value": "63"},
            ))
        connection.execute(insert(ObservationRevision).values(
            observation_id=3, revision_number=7, content_key="a" * 64,
            value="0", unit="count/min", details={"canonical_value": "0"},
        ))

    page = client.get(OBSERVATIONS, params={**PERIOD, "limit": 2}).json()
    assert [sample["id"] for sample in page["samples"]] == [2, 3]
    assert page["samples"][1]["value"] == "0"
    cursor = page["next_cursor"]
    page = client.get(OBSERVATIONS, params={
        **PERIOD, "limit": 2, "after_start_at": cursor["start_at"], "after_id": cursor["id"],
    }).json()
    assert [sample["id"] for sample in page["samples"]] == [4, 5]
    assert page["samples"][0]["source_id"] == 2
    assert page["next_cursor"] is None
    report = client.get("/api/v1/overview", params={**PERIOD, "metric_id": HEART}).json()
    assert report["metrics"][0]["days"] == [
        {"date": "2026-03-07", "sample_count": 1, "null_reason": None},
        {"date": "2026-03-08", "sample_count": 3, "null_reason": None},
        {"date": "2026-03-09", "sample_count": 0, "null_reason": "no_observations"},
    ]
    assert metrics.window_bounds(DateWindow(
        start_date=date(2026, 11, 1), end_date=date(2026, 11, 2), timezone="America/New_York",
    )) == (datetime(2026, 11, 1, 4, tzinfo=UTC), datetime(2026, 11, 2, 5, tzinfo=UTC))


def test_query_plan_on_representative_volume(staging_engine):
    window = DateWindow(start_date=date(2026, 1, 20), end_date=date(2026, 1, 21), timezone="UTC")
    bounds = metrics.window_bounds(window)
    with staging_engine.begin() as connection:
        connection.execute(insert(Source).values(id=1, name="Synthetic", identity_key="a" * 64))
        connection.execute(text("""
            INSERT INTO observation
                (id, source_id, identity_key, metric_type, start_at, end_at,
                 start_offset_minutes, end_offset_minutes)
            SELECT g, 1, lpad(g::text, 64, '0'), CASE WHEN g % 3 = 0 THEN :heart ELSE :distance END,
                at_time, at_time, 0, 0
            FROM generate_series(1, 100000) AS series(g)
            CROSS JOIN LATERAL (
                SELECT '2026-01-01T00:00:00Z'::timestamptz + g * interval '1 minute' AS at_time
            ) AS times
        """), {"heart": HEART, "distance": DISTANCE})
        connection.execute(text("""
            INSERT INTO observation_revision (observation_id, revision_number, content_key,
                                              value, details)
            SELECT id, 1, identity_key, '63', '{"canonical_value":"63"}'::jsonb FROM observation
        """))
        connection.execute(text("ANALYZE observation"))
        connection.execute(text("ANALYZE observation_revision"))
        for label, query in (
            ("observation page", metrics.observation_page(HEART, bounds, None, 100)),
            ("daily coverage", metrics.daily_counts([HEART], bounds, window.timezone)),
        ):
            sql = query.compile(staging_engine, compile_kwargs={"literal_binds": True})
            result = connection.exec_driver_sql(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}")
            plan = result.scalar()[0]
            assert "ix_observation_metric_type_start_at" in json.dumps(plan)
            print(f"{label}: {plan['Execution Time']:.3f} ms, observation metric/date index used")
