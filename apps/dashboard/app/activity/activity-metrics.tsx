import {
  activityMetrics, workoutDevices, type ActivityPeriod, type ActivityReport, type LoadSeries, type TrainingLoad,
} from "../../lib/backend-api";
import { formatCalendarDate, shiftCalendarDate } from "../../lib/local-day";

const numbers = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });
const labels = Object.entries(activityMetrics);
const ringStatus: Record<string, string> = {
  agreement: "Matches interval total",
  discrepancy: "Differs from interval total",
  unsupported_ring_unit: "Ring unit unavailable or unsupported",
  invalid_ring_value: "Ring value invalid",
  conflicting_ring_values: "Conflicting ring values",
  missing_ring_value: "Ring value unavailable",
  missing_interval_value: "Interval value unavailable for comparison",
};
const flagLabels: Record<string, string> = {
  cross_midnight: "Interval spans midnight",
  partial_overlap: "Partly overlapping record omitted",
  conflicting_overlap: "Conflicting records",
  conflicting_stand_hour: "Conflicting standing records",
  partial_day: "Partial coverage",
  zero_duration: "Record duration unavailable",
  invalid_observation_value: "Invalid observation",
};

export function activityNumber(value: string | number) {
  return numbers.format(Number(value));
}

function measureValue(value: string | null, unit: string) {
  if (value === null) return "No observations";
  return unit === "count" ? activityNumber(value) : `${activityNumber(value)} ${unit}`;
}

export function ActivitySnapshot({ report, detail = false }: { report: ActivityReport; detail?: boolean }) {
  return (
    <dl className="data-list">
      {labels.map(([id, label]) => {
        const { value, unit, flags, ring_check: ring } = report.measures[id];
        const notes = flags.map((flag) => flagLabels[flag]).filter(Boolean);
        return (
          <div key={id}>
            <dt>{label}</dt>
            <dd>
              {measureValue(value, unit)}
              {notes.length > 0 && <small className="activity-note">{notes.join(" · ")}</small>}
              {detail && ring && (
                <small className="activity-note">
                  Ring check. {ring.values.length > 0 && <>{ring.values.map((entry) => measureValue(entry, unit)).join(", ")} · </>}
                  {ringStatus[ring.status]}
                  {ring.difference !== null && ring.status === "discrepancy" && <> ({activityNumber(ring.difference)} {unit} difference)</>}
                </small>
              )}
            </dd>
          </div>
        );
      })}
      <div><dt>Workouts</dt><dd>{report.workout_count}</dd></div>
    </dl>
  );
}

export function ActivityPeriodTotals({ period }: { period: ActivityPeriod }) {
  const last = shiftCalendarDate(period.end_date, -1);
  const days = (Date.parse(period.end_date) - Date.parse(period.start_date)) / 86_400_000;
  return (
    <>
      <p className="message">{formatCalendarDate(period.start_date)} to {formatCalendarDate(last)}</p>
      <dl className="data-list">
        {labels.map(([id, label]) => {
          const measure = period.measures[id];
          return (
            <div key={id}>
              <dt>{label}</dt>
              <dd>
                {measureValue(measure.value, measure.unit)}
                <small className="activity-note">
                  {measure.observed_days} of {days} days observed
                  {measure.flagged_days > 0 && <> · {measure.flagged_days} flagged</>}
                </small>
              </dd>
            </div>
          );
        })}
        <div><dt>Workouts</dt><dd>{period.workout_count}</dd></div>
      </dl>
    </>
  );
}

function loadCoverage(window: LoadSeries["recent"], workouts: number) {
  const devices = window.devices.map((device) => workoutDevices[device]).join(", ");
  return `${window.sessions} of ${workouts} workouts · ${window.days} workout days${devices ? ` · ${devices}` : ""}`;
}

function loadTotal(totals: string[], unit: string, bands?: string[]) {
  if (!totals.length) return "No usable evidence";
  return totals.map((value, index) => (
    `${bands ? `${bands[index]} bpm: ` : ""}${activityNumber(value)} ${unit}`
  )).join(" · ");
}

export function ActivityTrainingLoad({ load }: { load: TrainingLoad }) {
  const methods = [
    { label: "Workout volume", unit: "min", series: load.volume },
    { label: "Recorded effort load", unit: "score × min", series: load.recorded_effort },
    { label: "Estimated effort load", unit: "score × min", series: load.estimated_effort },
    ...load.zones.map((zone) => ({
      label: "Recorded heart-rate zone exposure",
      unit: "min",
      series: zone,
      bands: zone.bounds.map(([min, max]) => min === null ? `Below ${max}` : max === null ? `${min}+` : `${min}–${max}`),
    })),
  ];
  const availableMinutes = (window: "recent" | "prior") => Number(load.volume[window].totals[0] ?? 0);
  const zoneCoverage = (window: LoadSeries["recent"], period: "recent" | "prior") =>
    `${activityNumber(window.totals.reduce((total, value) => total + Number(value), 0))} of ${activityNumber(availableMinutes(period))} workout min with zone data`;

  return (
    <>
      <p className="message">Recent 7 days, {formatCalendarDate(load.recent_start)} to {formatCalendarDate(shiftCalendarDate(load.end_date, -1))}.
        { " " }Prior 28 days, {formatCalendarDate(load.prior_start)} to {formatCalendarDate(shiftCalendarDate(load.recent_start, -1))}.</p>
      <dl className="data-list">
        {methods.map(({ label, unit, series, ...zone }) => {
          const bands = "bands" in zone ? zone.bands : undefined;
          return (
            <div key={bands ? bands.join(",") : label}>
              <dt>{label}</dt>
              <dd>
                <div>Recent · {loadTotal(series.recent.totals, unit, bands)}</div>
                <small className="activity-note">
                  {loadCoverage(series.recent, load.recent_workouts)}
                  {bands && <> · {zoneCoverage(series.recent, "recent")}</>}
                </small>
                <div>Prior total · {loadTotal(series.prior.totals, unit, bands)}</div>
                <small className="activity-note">
                  {loadCoverage(series.prior, load.prior_workouts)} · {series.prior.weeks} of 4 weeks with evidence
                  {bands && <> · {zoneCoverage(series.prior, "prior")}</>}
                </small>
                <div>Prior weekly average · {series.prior_weekly.length
                  ? loadTotal(series.prior_weekly, unit, bands) : "Insufficient history"}</div>
              </dd>
            </div>
          );
        })}
      </dl>
      {load.zones.length === 0 && <p className="message">No usable recorded heart-rate zone exposure.</p>}
    </>
  );
}
