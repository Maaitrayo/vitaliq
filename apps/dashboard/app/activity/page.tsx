import type { Metadata } from "next";
import Link from "next/link";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../../components/ui/card";
import { getActivityReport, getWorkoutHistory, workoutDevices, workoutSource, type WorkoutSession } from "../../lib/backend-api";
import { formatCalendarDate, formatImportTime, localDay, selectLocalDay } from "../../lib/local-day";
import { ActivityPeriodTotals, ActivitySnapshot, ActivityTrainingLoad, activityNumber } from "./activity-metrics";
import { ActivityGoalRings, ActivityTrend } from "./activity-visuals";

export const metadata: Metadata = { title: "Activity" };

function recordLabel(type: string) {
  return type.replace(/^HK(?:WorkoutActivityType|QuantityTypeIdentifier|CategoryTypeIdentifier)/, "")
    .replace(/([a-z0-9])([A-Z])/g, "$1 $2") || "Unknown activity";
}

function WorkoutDetails({ workout, timeZone }: { workout: WorkoutSession; timeZone: string }) {
  return (
    <li>
      <details>
        <summary>
          <strong>{recordLabel(workout.activity_type)}</strong>
          <span>{formatImportTime(workout.start_at, timeZone)} · {workoutDevices[workout.device]}</span>
        </summary>
        <dl className="data-list">
          <div>
            <dt>Recorded duration</dt>
            <dd>{workout.duration !== null && workout.duration_unit
              ? `${activityNumber(workout.duration)} ${workout.duration_unit}` : "Unavailable"}</dd>
          </div>
          <div><dt>Elapsed time</dt><dd>{activityNumber(workout.elapsed_seconds / 60)} min</dd></div>
          <div>
            <dt>Effort</dt>
            <dd>{workout.efforts.length === 0 ? "Unavailable" : (
              <ul>
                {workout.efforts.map((effort) => (
                  <li key={`${effort.kind}-${effort.value}`}>
                    {effort.kind === "recorded" ? "Recorded" : "Estimated"} {activityNumber(effort.value)}
                    {" · "}{effort.devices.map((device) => workoutDevices[device]).join(", ")}
                  </li>
                ))}
              </ul>
            )}</dd>
          </div>
        </dl>
        <h3 className="heart-subheading">Recorded statistics</h3>
        {workout.statistics.length === 0 ? <p className="message">No recorded statistics.</p> : (
          <dl className="data-list">
            {workout.statistics.map((statistic, index) => (
              <div key={index}>
                <dt>{recordLabel(statistic.type)}{statistic.activity_position !== null && <> · Activity {statistic.activity_position}</>}</dt>
                <dd>{Object.entries(statistic.values).map(([kind, value]) => (
                  <small className="activity-note" key={kind}>{kind} {activityNumber(value)} {statistic.unit}</small>
                ))}</dd>
              </div>
            ))}
          </dl>
        )}
      </details>
    </li>
  );
}

export default async function ActivityPage({ searchParams }: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { date, source, after_start_at, after_id } = await searchParams;
  const today = localDay();
  const selection = selectLocalDay(date, today);
  const day = selection ?? today;
  const device = workoutSource(source);
  const [activity, history] = await Promise.all([
    getActivityReport(day, true, device),
    getWorkoutHistory(day, device, typeof after_start_at === "string" ? after_start_at : undefined,
      typeof after_id === "string" ? after_id : undefined),
  ]);
  const report = activity.kind === "ok" ? activity.data : null;
  const page = history.kind === "ok" ? history.data : null;
  const historyParams = new URLSearchParams({ date: day.date, source: device });
  const olderParams = new URLSearchParams(historyParams);
  if (page?.next_cursor) {
    olderParams.set("after_start_at", page.next_cursor.start_at);
    olderParams.set("after_id", String(page.next_cursor.id));
  }

  return (
    <>
      <header className="page-heading dashboard-heading">
        <div>
          <h1>Activity</h1>
          <p><time dateTime={day.date}>{formatCalendarDate(day.date)}</time> · {day.timeZone}</p>
          <Link className="text-action" href={`/?date=${day.date}`} prefetch={false}>View this date in Overview</Link>
        </div>
        <form className="coverage-date-form" action="/activity" method="get">
          <div className="coverage-date-field">
            <label htmlFor="activity-date">Activity date</label>
            <input id="activity-date" type="date" name="date" defaultValue={day.date} max={today.date} required />
          </div>
          <div className="coverage-date-field">
            <label htmlFor="workout-source">Workout device</label>
            <select id="workout-source" name="source" defaultValue={device}>
              <option value="all">All devices</option>
              {Object.entries(workoutDevices).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
            </select>
          </div>
          <button className="action action-secondary" type="submit">Apply filters</button>
        </form>
      </header>
      {!selection && <p className="message">Choose a valid date on or before today. Showing today.</p>}
      <div className="activity-layout">
        {report && (
          <>
            <Card>
              <CardHeader>
                <CardTitle>Activity rings</CardTitle>
                <CardDescription>Totals and goals from the imported Apple Health summary.</CardDescription>
              </CardHeader>
              <CardContent><ActivityGoalRings goals={report.goals} /></CardContent>
            </Card>
            <Card>
              <CardHeader><CardTitle>Month-to-date trends</CardTitle></CardHeader>
              <CardContent><ActivityTrend days={report.trend} selectedDate={day.date} /></CardContent>
            </Card>
          </>
        )}
        <Card>
          <CardHeader><CardTitle>Daily activity</CardTitle></CardHeader>
          <CardContent>
            {report ? <ActivitySnapshot report={report} detail /> : <p className="message" role="status">Activity totals are unavailable.</p>}
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Training load</CardTitle></CardHeader>
          <CardContent>
            {report?.training_load ? <ActivityTrainingLoad load={report.training_load} /> :
              <p className="message" role="status">Training load is unavailable.</p>}
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Workout history</CardTitle></CardHeader>
          <CardContent>
            {page === null ? <p className="message" role="status">Workout history is unavailable.</p> : (
              <>
                {page.workouts.length ? (
                  <ul className="activity-workouts">
                    {page.workouts.map((workout) => (
                      <WorkoutDetails key={workout.id} workout={workout} timeZone={day.timeZone} />
                    ))}
                  </ul>
                ) : <p className="message">No workouts in this month through the selected date for this device filter.</p>}
                {after_start_at && <Link className="text-action" href={`/activity?${historyParams}`} prefetch={false}>Newest workouts</Link>}
                {page.next_cursor && <Link className="text-action" href={`/activity?${olderParams}`} prefetch={false}>Older workouts</Link>}
              </>
            )}
          </CardContent>
        </Card>
        {report?.week && (
          <Card><CardHeader><CardTitle>Week to date</CardTitle></CardHeader>
            <CardContent><ActivityPeriodTotals period={report.week} /></CardContent></Card>
        )}
        {report?.month && (
          <Card><CardHeader><CardTitle>Month to date</CardTitle></CardHeader>
            <CardContent><ActivityPeriodTotals period={report.month} /></CardContent></Card>
        )}
      </div>
    </>
  );
}
