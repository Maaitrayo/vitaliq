import type { Metadata } from "next";
import Link from "next/link";
import { Activity, ArrowUpRight, Database, HeartPulse, Moon, RefreshCw } from "lucide-react";
import { ImportStatus } from "../components/import-status";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { getActivityReport, getDailyCoverage, getHeartReport, getImportHistory, getSleepReport } from "../lib/backend-api";
import { formatCalendarDate, formatImportTime, localDay, selectLocalDay } from "../lib/local-day";
import { HeartSnapshot } from "./heart/heart-metrics";
import { SleepSnapshot } from "./sleep/sleep-metrics";
import { ActivitySnapshot } from "./activity/activity-metrics";
import { RecoveryIndicators } from "./recovery-indicators";

export const metadata: Metadata = { title: "Overview" };

export default async function OverviewPage({ searchParams }: {
  searchParams: Promise<{ date?: string | string[] }>;
}) {
  const { date } = await searchParams;
  const today = localDay();
  const selection = selectLocalDay(date, today);
  const day = selection ?? today;
  const [history, coverage, heart, sleep, activity] = await Promise.all([
    getImportHistory(), getDailyCoverage(day), getHeartReport(day), getSleepReport(day),
    getActivityReport(day, false, "all", true),
  ]);
  const latest = history.kind === "ok" ? history.data.latest_attempt : null;
  const publication = history.kind === "ok" ? history.data.latest_successful_import : null;
  const stale = publication && localDay(new Date(publication.finished_at)).date < today.date;

  return (
    <>
      <header className="page-heading dashboard-heading">
        <div>
          <h1>Overview</h1>
          <p><time dateTime={today.date}>{today.date}</time> · {today.timeZone}</p>
        </div>
        <form method="get" action="/">
          {date !== undefined && selection && <input type="hidden" name="date" value={selection.date} />}
          <button type="submit" className="action action-secondary">
            Refresh overview <RefreshCw size={16} aria-hidden="true" />
          </button>
        </form>
      </header>
      <div className="dashboard-grid">
        <Card>
          <CardHeader>
            <span className="panel-icon" aria-hidden="true"><Database size={22} /></span>
            <CardTitle>Morning import</CardTitle>
            <CardDescription>Track processing and open the last published report.</CardDescription>
          </CardHeader>
          <CardContent>
            {history.kind !== "ok" ? <p className="message">Import status is unavailable.</p> : (
              <dl className="status-list">
                <div>
                  <dt>Latest attempt</dt>
                  <dd>
                    {latest ? (
                      <>
                        <ImportStatus attempt={latest.attempt} phase={latest.phase} awaitingPublication />
                        <p className="message">
                          Run #{latest.run_id} · {latest.phase}<br />
                          Started <time dateTime={latest.attempt.started_at}>{formatImportTime(latest.attempt.started_at, today.timeZone)}</time>
                        </p>
                        {latest.run_id !== publication?.run_id && (
                          <Link className="text-action" href={`/data-management/imports/${latest.run_id}`} prefetch={false}>
                            View latest attempt report
                          </Link>
                        )}
                      </>
                    ) : <p className="message">No import attempts yet.</p>}
                  </dd>
                </div>
                <div>
                  <dt>Last successful import</dt>
                  <dd>
                    {publication ? (
                      <>
                        <p className="message">
                          <time dateTime={publication.finished_at}>{formatImportTime(publication.finished_at, today.timeZone)}</time>
                          {stale && <span className="stale-label"> · Stale</span>}
                        </p>
                        <Link className="text-action" href={`/data-management/imports/${publication.run_id}`} prefetch={false}>
                          View last successful report
                        </Link>
                      </>
                    ) : <p className="message">No successful imports yet.</p>}
                  </dd>
                </div>
              </dl>
            )}
            <Link className="action" href="/data-management" prefetch={false}>
              Check service status <ArrowUpRight size={16} aria-hidden="true" />
            </Link>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <span className="panel-icon" aria-hidden="true"><Activity size={22} /></span>
            <CardTitle>{day.date === today.date ? "Today’s coverage" : `Coverage for ${formatCalendarDate(day.date)}`}</CardTitle>
            <CardDescription>Published sample counts for the selected local date.</CardDescription>
          </CardHeader>
          <CardContent>
            <form className="coverage-date-form" method="get" action="/">
              <div className="coverage-date-field">
                <label htmlFor="coverage-date">Coverage date</label>
                <input key={day.date} id="coverage-date" type="date" name="date" defaultValue={day.date} max={today.date} required />
              </div>
              <button className="action action-secondary" type="submit">View date</button>
            </form>
            {!selection && <p className="message">Choose a valid date on or before today. Showing today’s coverage.</p>}
            {coverage.kind !== "ok" ? <p className="message">Coverage is unavailable.</p> : (
              <dl className="data-list">
                {coverage.data.map(({ label, samples }) => (
                  <div key={label}>
                    <dt>{label}</dt>
                    <dd>{samples === 0 ? "No observations" : `${samples.toLocaleString()} ${samples === 1 ? "sample" : "samples"}`}</dd>
                  </div>
                ))}
              </dl>
            )}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Recovery indicators</CardTitle>
            <CardDescription>{formatCalendarDate(day.date)} · Compared with your prior recorded data.</CardDescription>
          </CardHeader>
          <CardContent>
            <RecoveryIndicators
              heart={heart.kind === "ok" ? heart.data.recovery : []}
              sleep={sleep.kind === "ok" ? sleep.data.recovery : null}
              load={activity.kind === "ok" ? activity.data.recovery : null}
            />
          </CardContent>
        </Card>
        <Card className="heart-overview">
          <CardHeader>
            <span className="panel-icon" aria-hidden="true"><HeartPulse size={22} /></span>
            <CardTitle>Cardiovascular</CardTitle>
            <CardDescription>{formatCalendarDate(day.date)} · {day.timeZone}. Daily values derived from published samples and Apple summaries.</CardDescription>
          </CardHeader>
          <CardContent>
            {heart.kind === "ok" ? <HeartSnapshot report={heart.data} date={day.date} />
              : <p className="message">Cardiovascular data is unavailable.</p>}
            <Link className="text-action" href={`/heart?date=${day.date}`} prefetch={false}>View heart trends</Link>
          </CardContent>
        </Card>
        <Card className="sleep-overview">
          <CardHeader>
            <span className="panel-icon" aria-hidden="true"><Moon size={22} /></span>
            <CardTitle>Sleep summary</CardTitle>
            <CardDescription>Wake date {formatCalendarDate(day.date)} · {day.timeZone}</CardDescription>
          </CardHeader>
          <CardContent>
            {sleep.kind === "ok" ? <SleepSnapshot day={sleep.data.days[0]} timeZone={day.timeZone} />
              : <p className="message">Sleep data is unavailable.</p>}
            <Link className="text-action" href={`/sleep?date=${day.date}`} prefetch={false}>View sleep trends</Link>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <span className="panel-icon" aria-hidden="true"><Activity size={22} /></span>
            <CardTitle>Activity summary</CardTitle>
            <CardDescription>{formatCalendarDate(day.date)} · {day.timeZone}</CardDescription>
          </CardHeader>
          <CardContent>
            {activity.kind === "ok" ? <ActivitySnapshot report={activity.data} />
              : <p className="message">Activity data is unavailable.</p>}
            <Link className="text-action" href={`/activity?date=${day.date}`} prefetch={false}>View activity and workouts</Link>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
