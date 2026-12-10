import type { HeartDay, HeartReport } from "../../lib/backend-api";
import { formatCalendarDate, shiftCalendarDate } from "../../lib/local-day";

const number = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 });

export function formatHeartValue(value: string) {
  return number.format(Number(value));
}

export function sourceLabel(point: HeartDay) {
  const hour = point.local_hour === null ? "" : ` · ${String(point.local_hour).padStart(2, "0")}:00 local`;
  return `Source ${point.source_id}${hour}`;
}

export function referencePeriod(point: HeartDay) {
  return `${formatCalendarDate(point.baseline_start)} – ${formatCalendarDate(shiftCalendarDate(point.date, -1))}`;
}

export function baselineLabel(point: HeartDay, unit: string) {
  if (point.baseline_median === null) return `Baseline unavailable · ${point.baseline_days} of 7 required days`;
  return `Baseline ${formatHeartValue(point.baseline_median)} ${unit} · ${point.baseline_days} observed days`;
}

export function HeartSnapshot({ report, date }: { report: HeartReport; date: string }) {
  return (
    <dl className="heart-snapshot">
      {report.metrics.map(({ definition, days }) => {
        const points = days.filter((point): point is HeartDay & { value: string } =>
          point.date === date && point.value !== null);
        return (
          <div key={definition.id}>
            <dt>{definition.label}</dt>
            {points.length === 0 ? <dd className="message">No observations for this date.</dd> : points.map((point) => (
              <dd key={sourceLabel(point)}>
                <div className="heart-reading">
                  <strong>{formatHeartValue(point.value)} {definition.unit}</strong>
                  <span>{point.sample_count} {point.sample_count === 1 ? "sample" : "samples"} · {sourceLabel(point)}</span>
                </div>
                <p>{baselineLabel(point, definition.unit)}</p>
                <p>Reference {referencePeriod(point)}</p>
              </dd>
            ))}
          </div>
        );
      })}
    </dl>
  );
}
