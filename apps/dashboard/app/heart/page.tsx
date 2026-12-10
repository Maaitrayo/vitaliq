import type { Metadata } from "next";
import Link from "next/link";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../../components/ui/card";
import { getHeartReport, heartMetrics, type HeartDay, type HeartReport, type HeartWorkout } from "../../lib/backend-api";
import { formatCalendarDate, localDay, selectLocalDay } from "../../lib/local-day";
import { HeartChart } from "./heart-chart";
import { baselineLabel, formatHeartValue, HeartSnapshot, referencePeriod, sourceLabel } from "./heart-metrics";

export const metadata: Metadata = { title: "Heart" };

const runningActivity = "HKWorkoutActivityTypeRunning";

function seriesKey(point: HeartDay) {
  return `${point.source_id}:${point.local_hour ?? "day"}`;
}

function Trend({ report, date, metric, series }: {
  report: HeartReport; date: string; metric?: string | string[]; series?: string | string[];
}) {
  const current = report.metrics.find(({ definition }) => definition.id === metric) ?? report.metrics[1];
  const sources = new Map<string, string>();
  for (const point of current.days) sources.set(seriesKey(point), sourceLabel(point));
  const firstObserved = current.days.find((point) => point.value !== null);
  const selected = typeof series === "string" && sources.has(series) ? series
    : firstObserved ? seriesKey(firstObserved) : sources.keys().next().value;
  const days = current.days.filter((point) => seriesKey(point) === selected);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Trends</CardTitle>
        <CardDescription>{formatCalendarDate(report.startDate)} – {formatCalendarDate(date)}</CardDescription>
      </CardHeader>
      <CardContent>
        <form className="coverage-date-form" action="/heart" method="get">
          <input type="hidden" name="date" value={date} />
          <div className="coverage-date-field">
            <label htmlFor="heart-metric">Metric</label>
            <select id="heart-metric" name="metric" defaultValue={current.definition.id}>
              {heartMetrics.map(({ id, label }) => <option key={id} value={id}>{label}</option>)}
            </select>
          </div>
          {sources.size > 0 && <div className="coverage-date-field">
            <label htmlFor="heart-source">Source and time window</label>
            <select id="heart-source" name="series" defaultValue={selected}>
              {[...sources].map(([key, label]) => <option key={key} value={key}>{label}</option>)}
            </select>
          </div>}
          <button type="submit" className="action action-secondary">View trend</button>
        </form>
        <h3 className="heart-subheading">{current.definition.label} <span>· {current.definition.unit}</span></h3>
        <p className="message">{current.definition.method}</p>
        {days.length === 0 ? <p className="message">No observations in this reporting window.</p> : (
          <>
            {days.some((point) => point.value !== null) ? <>
              <HeartChart days={days} unit={current.definition.unit} />
              <p className="heart-legend"><span>Daily value</span><span>Prior baseline</span></p>
            </> : <p className="message">No observations in this reporting window for this series.</p>}
            <details className="heart-details">
              <summary>Daily values and reference periods</summary>
              <dl className="heart-snapshot heart-daily-list">
                {days.map((point) => (
                  <div key={point.date}>
                    <dt><time dateTime={point.date}>{formatCalendarDate(point.date)}</time></dt>
                    <dd>
                      <p>{point.value === null ? "No observations" :
                        `${formatHeartValue(point.value)} ${current.definition.unit} · ${point.sample_count} ${point.sample_count === 1 ? "sample" : "samples"}`}</p>
                      <p>{baselineLabel(point, current.definition.unit)}</p>
                      <p>Reference {referencePeriod(point)}</p>
                      {point.deviation_null_reason === "zero_baseline_spread" && <p>Deviation unavailable · zero baseline spread</p>}
                    </dd>
                  </div>
                ))}
              </dl>
            </details>
          </>
        )}
      </CardContent>
    </Card>
  );
}

function WorkoutCoverage({ workout }: { workout: HeartWorkout }) {
  const running = workout.activity_type === runningActivity;
  const activity = workout.activity_type.replace(/^HKWorkoutActivityType/, "").replace(/([a-z])([A-Z])/g, "$1 $2");
  return (
    <details className="heart-details">
      <summary>{activity} · {formatCalendarDate(workout.date)}</summary>
      {running && (workout.running_heart_rate.length ? <ul className="heart-zone-list">
        {workout.running_heart_rate.map((entry) => <li key={entry.source_id}>
          Running HR mean {formatHeartValue(entry.value)} count/min · {entry.sample_count} linked samples · Source {entry.source_id}
        </li>)}
      </ul> : <p className="message">Running HR unavailable. No published heart rate samples are linked to this workout in the reporting window.</p>)}
      {workout.zone_groups.length === 0 ? <p className="message">Zone time unavailable. This workout has no recorded heart rate zone definitions.</p>
        : workout.zone_groups.map((group, index) => (
          <div className="heart-zone-group" key={index}>
            <h3 className="heart-subheading">{group.activity_position === null ? "Workout zones" : `Activity ${group.activity_position} zones`}</h3>
            {group.reason === null ? <>
                <p className="message">Recorded coverage {formatHeartValue(group.covered_seconds)} s of {formatHeartValue(group.scope_seconds)} s</p>
                <ul className="heart-zone-list">
                  {group.zones.map((zone, index) => <li key={index}>
                    Zone {index + 1} · {zone.minimum === null ? `Below ${formatHeartValue(zone.maximum)}`
                      : zone.maximum === null ? `${formatHeartValue(zone.minimum)} and above`
                        : `${formatHeartValue(zone.minimum)}–${formatHeartValue(zone.maximum)}`} count/min · {formatHeartValue(zone.seconds)} s
                  </li>)}
                </ul>
              </> : <p className="message">Zone time unavailable. {group.reason === "invalid_zone_definition"
                ? "The recorded boundaries or heart rate units are incomplete or unsupported."
                : "Recorded durations do not establish supported interval coverage."}</p>}
          </div>
        ))}
    </details>
  );
}

export default async function HeartPage({ searchParams }: {
  searchParams: Promise<{ date?: string | string[]; metric?: string | string[]; series?: string | string[] }>;
}) {
  const { date, metric, series } = await searchParams;
  const today = localDay();
  const selection = selectLocalDay(date, today);
  const day = selection ?? today;
  const result = await getHeartReport(day);

  return (
    <>
      <header className="page-heading dashboard-heading">
        <div>
          <h1>Heart</h1>
          <p><time dateTime={day.date}>{formatCalendarDate(day.date)}</time> · {day.timeZone}</p>
          <Link className="text-action" href={`/?date=${day.date}`} prefetch={false}>View this date in Overview</Link>
        </div>
        <form className="coverage-date-form" method="get" action="/heart">
          <div className="coverage-date-field">
            <label htmlFor="heart-date">Reporting date</label>
            <input id="heart-date" type="date" name="date" defaultValue={day.date} max={today.date} required />
          </div>
          {typeof metric === "string" && <input type="hidden" name="metric" value={metric} />}
          {typeof series === "string" && <input type="hidden" name="series" value={series} />}
          <button className="action action-secondary" type="submit">View date</button>
        </form>
      </header>
      {!selection && <p className="message">Choose a valid date on or before today. Showing today.</p>}
      {result.kind !== "ok" ? <p className="message" role="status">Cardiovascular data is unavailable.</p> : (
        <div className="heart-layout">
          <Trend report={result.data} date={day.date} metric={metric} series={series} />
          <Card>
            <CardHeader>
              <CardTitle>Selected day</CardTitle>
              <CardDescription>Daily values by source, with supporting sample counts.</CardDescription>
            </CardHeader>
            <CardContent><HeartSnapshot report={result.data} date={day.date} /></CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Workout heart rate</CardTitle>
              <CardDescription>Recorded zone time and heart rate samples linked to running workouts in this reporting window.</CardDescription>
            </CardHeader>
            <CardContent>
              {result.data.workouts.length === 0 ? <p className="message">No published workouts started in this reporting window.</p>
                : <>
                  {!result.data.workouts.some((workout) => workout.activity_type === runningActivity) &&
                    <p className="message">Running HR unavailable. No published running workouts started in this reporting window.</p>}
                  {result.data.workouts.map((workout) => <WorkoutCoverage key={workout.id} workout={workout} />)}
                </>}
            </CardContent>
          </Card>
        </div>
      )}
    </>
  );
}
