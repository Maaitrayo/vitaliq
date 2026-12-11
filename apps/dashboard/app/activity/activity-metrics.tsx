import { activityMetrics, type ActivityPeriod, type ActivityReport } from "../../lib/backend-api";
import { formatCalendarDate, shiftCalendarDate } from "../../lib/local-day";

const numbers = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 });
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
