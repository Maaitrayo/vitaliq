import type { Metadata } from "next";
import Link from "next/link";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../../components/ui/card";
import { getSleepReport } from "../../lib/backend-api";
import { formatCalendarDate, formatImportTime, localDay, selectLocalDay } from "../../lib/local-day";
import { formatSleepDuration, NightBreakdown, SleepSnapshot, SleepTimeline, SleepTrends } from "./sleep-metrics";

export const metadata: Metadata = { title: "Sleep" };

export default async function SleepPage({ searchParams }: { searchParams: Promise<{ date?: string | string[] }> }) {
  const { date } = await searchParams;
  const today = localDay();
  const selection = selectLocalDay(date, today);
  const day = selection ?? today;
  const result = await getSleepReport(day, true);
  const report = result.kind === "ok" ? result.data : null;
  const selected = report?.days.find((entry) => entry.date === day.date);
  return (
    <>
      <header className="page-heading dashboard-heading">
        <div>
          <h1>Sleep</h1>
          <p><time dateTime={day.date}>{formatCalendarDate(day.date)}</time> · {day.timeZone}</p>
          <Link className="text-action" href={`/?date=${day.date}`} prefetch={false}>View this date in Overview</Link>
        </div>
        <form className="coverage-date-form" action="/sleep" method="get">
          <div className="coverage-date-field">
            <label htmlFor="sleep-date">Wake date</label>
            <input id="sleep-date" type="date" name="date" defaultValue={day.date} max={today.date} required />
          </div>
          <button className="action action-secondary" type="submit">View date</button>
        </form>
      </header>
      {!selection && <p className="message">Choose a valid date on or before today. Showing today.</p>}
      {report && selected ? (
        <div className="sleep-layout">
          <Card>
            <CardHeader>
              <CardTitle>Selected night</CardTitle>
              <CardDescription>Sleep classified by the records available for this wake date.</CardDescription>
            </CardHeader>
            <CardContent>
              <SleepSnapshot day={selected} timeZone={day.timeZone} />
              {report.timeline.length > 0 && <SleepTimeline segments={report.timeline} timeZone={day.timeZone} />}
              <NightBreakdown day={selected} />
              {selected.other_episodes.length > 0 && (
                <>
                  <h3 className="heart-subheading">Other episodes</h3>
                  <ul className="sleep-intervals">
                    {selected.other_episodes.map((episode) => (
                      <li key={episode.sleep_start_at}>
                        <strong>{episode.kind === "nap" ? "Nap" : "Secondary overnight episode"} · {formatSleepDuration(episode.asleep_seconds)} asleep</strong>
                        <span>{formatImportTime(episode.sleep_start_at, day.timeZone)} to {formatImportTime(episode.wake_at, day.timeZone)}</span>
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Sleep trends</CardTitle>
              <CardDescription>Nightly duration · {formatCalendarDate(report.days[0].date)} to {formatCalendarDate(day.date)}</CardDescription>
            </CardHeader>
            <CardContent>
              <SleepTrends report={report} day={selected} />
              <p className="message">Sleep score unavailable until a scoring method is approved.</p>
            </CardContent>
          </Card>
        </div>
      ) : <p className="message" role="status">Sleep data is unavailable.</p>}
    </>
  );
}
