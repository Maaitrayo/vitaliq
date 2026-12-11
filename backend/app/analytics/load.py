from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from backend.app.schemas.activity import (
    DeviceFamily, LoadSeries, LoadWindow, TrainingLoad, WorkoutEffort, WorkoutSource, ZoneExposure,
)
from backend.app.schemas.metrics import HeartZone


WEEK_DAYS = 7
PRIOR_WEEKS = 4
ZoneBounds = tuple[tuple[Decimal | None, Decimal | None], ...]


def load_dates(end: date) -> tuple[date, date]:
    last_boundary = end.toordinal()
    return (
        date.fromordinal(max(1, last_boundary - WEEK_DAYS * (1 + PRIOR_WEEKS))),
        date.fromordinal(max(1, last_boundary - WEEK_DAYS)),
    )


@dataclass
class LoadWorkout:
    day: date
    device: DeviceFamily
    seconds: Decimal | None
    efforts: list[WorkoutEffort]
    zones: list[HeartZone]


@dataclass
class Contribution:
    day: date
    values: tuple[Decimal, ...]
    devices: tuple[DeviceFamily, ...]


def _window(entries: list[Contribution], end: date) -> LoadWindow:
    days = {entry.day for entry in entries}
    return LoadWindow(
        totals=[sum(values) / 60 for values in zip(*(entry.values for entry in entries), strict=True)],
        sessions=len(entries),
        days=len(days),
        weeks=len({(end.toordinal() - day.toordinal() - 1) // WEEK_DAYS for day in days}),
        devices=sorted({device for entry in entries for device in entry.devices}),
    )


def _series(entries: list[Contribution], recent_start: date, end: date) -> LoadSeries:
    recent = _window([entry for entry in entries if entry.day >= recent_start], end)
    prior = _window([entry for entry in entries if entry.day < recent_start], recent_start)
    return LoadSeries(
        recent=recent, prior=prior,
        prior_weekly=[value / PRIOR_WEEKS for value in prior.totals] if prior.weeks == PRIOR_WEEKS else [],
    )


def training_load(workouts: list[LoadWorkout], end: date, source: WorkoutSource) -> TrainingLoad:
    prior_start, recent_start = load_dates(end)
    volume: list[Contribution] = []
    effort: dict[str, list[Contribution]] = {"recorded": [], "estimated": []}
    zones: dict[ZoneBounds, list[Contribution]] = defaultdict(list)
    recent_workouts = prior_workouts = 0
    for workout in workouts:
        if not prior_start <= workout.day < end:
            continue
        if workout.day >= recent_start:
            recent_workouts += 1
        else:
            prior_workouts += 1
        if workout.seconds is None:
            continue
        volume.append(Contribution(workout.day, (workout.seconds,), (workout.device,)))
        for kind, entries in effort.items():
            scores = [score for score in workout.efforts if score.kind == kind]
            if len(scores) == 1 and workout.seconds > 0:
                score = scores[0]
                entries.append(Contribution(workout.day, (score.value * workout.seconds,), tuple(score.devices)))
        if workout.zones:
            bounds = tuple((zone.minimum, zone.maximum) for zone in workout.zones)
            zones[bounds].append(Contribution(
                workout.day, tuple(zone.seconds for zone in workout.zones), (workout.device,),
            ))

    return TrainingLoad(
        source=source, recent_start=recent_start, prior_start=prior_start, end_date=end,
        recent_workouts=recent_workouts, prior_workouts=prior_workouts,
        volume=_series(volume, recent_start, end),
        recorded_effort=_series(effort["recorded"], recent_start, end),
        estimated_effort=_series(effort["estimated"], recent_start, end),
        zones=[ZoneExposure(bounds=bounds, **_series(entries, recent_start, end).model_dump())
               for bounds, entries in zones.items()],
    )
