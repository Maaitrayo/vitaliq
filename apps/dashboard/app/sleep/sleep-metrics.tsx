import { sleepStateLabels, type SleepDay, type SleepReport, type SleepSegment } from "../../lib/backend-api";
import { formatCalendarDate, formatImportTime } from "../../lib/local-day";

export function formatSleepDuration(seconds: number) {
  const wholeSeconds = Math.round(seconds);
  if (wholeSeconds === 0 && seconds > 0) return "<1s";
  const hours = Math.floor(wholeSeconds / 3600);
  const minutes = Math.floor(wholeSeconds / 60) % 60;
  const remainder = wholeSeconds % 60;
  return [hours && `${hours}h`, minutes && `${minutes}m`, remainder && `${remainder}s`]
    .filter(Boolean).join(" ") || "0m";
}

export function SleepSnapshot({ day, timeZone }: { day: SleepDay; timeZone: string }) {
  const night = day.primary;
  if (!night) return <p className="message">No primary sleep episode on this wake date.</p>;
  return (
    <dl className="data-list sleep-values">
      <div><dt>Time asleep</dt><dd>{formatSleepDuration(night.asleep_seconds)}</dd></div>
      <div><dt>Recorded awake</dt><dd>{formatSleepDuration(night.seconds_by_state.awake ?? 0)}</dd></div>
      <div><dt>Sleep onset</dt><dd><time dateTime={night.sleep_start_at}>{formatImportTime(night.sleep_start_at, timeZone)}</time></dd></div>
      <div><dt>Wake time</dt><dd><time dateTime={night.wake_at}>{formatImportTime(night.wake_at, timeZone)}</time></dd></div>
    </dl>
  );
}

export function SleepTimeline({ segments, timeZone }: { segments: SleepSegment[]; timeZone: string }) {
  return (
    <>
      <div className="sleep-timeline" aria-hidden="true">
        {segments.map((segment) => (
          <span key={segment.start_at} data-state={segment.state} data-conflict={segment.has_conflict}
            style={{ flexGrow: Date.parse(segment.end_at) - Date.parse(segment.start_at) }} />
        ))}
      </div>
      <div className="sleep-timeline-labels" aria-hidden="true">
        <span>{formatImportTime(segments[0].start_at, timeZone)}</span>
        <span>{formatImportTime(segments[segments.length - 1].end_at, timeZone)}</span>
      </div>
      <details className="heart-details">
        <summary>Timeline intervals and conflicts</summary>
        <ol className="sleep-intervals">
          {segments.map((segment) => (
            <li key={segment.start_at}>
              <strong>{sleepStateLabels[segment.state]}{segment.has_conflict ? " · Source conflict" : ""}</strong>
              <span>{formatImportTime(segment.start_at, timeZone)} to {formatImportTime(segment.end_at, timeZone)}</span>
            </li>
          ))}
        </ol>
      </details>
    </>
  );
}

const efficiencyReasons = {
  missing_in_bed: "No continuous in-bed records cover this episode.",
  shared_in_bed_window: "Several episodes share the in-bed window.",
  incomplete_sleep_wake_coverage: "Sleep or awake records do not cover the full in-bed window.",
};

export function NightBreakdown({ day }: { day: SleepDay }) {
  const night = day.primary;
  if (!night) return null;
  return (
    <>
      <dl className="data-list sleep-values">
        {Object.entries(sleepStateLabels).map(([state, label]) => {
          const seconds = night.seconds_by_state[state as keyof typeof sleepStateLabels];
          if (seconds === undefined || state === "awake") return null;
          return (
            <div key={state}>
              <dt><span className="sleep-swatch" data-state={state} aria-hidden="true" />{label}</dt>
              <dd>{formatSleepDuration(seconds)}</dd>
            </div>
          );
        })}
        <div><dt>Time in bed</dt><dd>{night.in_bed_seconds === null ? "Unavailable" : formatSleepDuration(night.in_bed_seconds)}</dd></div>
        <div><dt>Sleep efficiency</dt><dd>{night.efficiency === null
          ? "Unavailable"
          : night.efficiency.toLocaleString(undefined, { style: "percent", maximumFractionDigits: 1 })}</dd></div>
      </dl>
      {night.efficiency_null_reason && <p className="message">{efficiencyReasons[night.efficiency_null_reason]}</p>}
    </>
  );
}

export function SleepTrends({ report, day }: { report: SleepReport; day: SleepDay }) {
  const { trend } = day;
  const maxSeconds = Math.max(...report.days.map(({ primary }) => primary?.asleep_seconds ?? 0));
  return (
    <>
      {maxSeconds > 0 ? (
        <div className="sleep-duration-chart" aria-hidden="true">
          {report.days.map(({ date, primary }) => (
            <span key={date} data-selected={date === day.date}>
              {primary && <i style={{ height: `${primary.asleep_seconds / maxSeconds * 100}%` }} />}
            </span>
          ))}
        </div>
      ) : <p className="message">No primary sleep episodes in this reporting period.</p>}
      <dl className="data-list sleep-values">
        <div><dt>Sleep onset variation</dt><dd>{trend.onset_spread_seconds === null ? "Unavailable" : formatSleepDuration(trend.onset_spread_seconds)}</dd></div>
        <div><dt>Wake time variation</dt><dd>{trend.wake_spread_seconds === null ? "Unavailable" : formatSleepDuration(trend.wake_spread_seconds)}</dd></div>
        <div><dt>Observed sleep shortfall</dt><dd>{trend.shortfall_seconds === null ? "Unavailable" : formatSleepDuration(trend.shortfall_seconds)}</dd></div>
      </dl>
      <p className="message">
        {formatCalendarDate(trend.start_date)} to {formatCalendarDate(day.date)} · {trend.observed_nights} observed {trend.observed_nights === 1 ? "night" : "nights"}.
        {trend.onset_spread_seconds === null && " Timing variation needs at least 3 observed nights."}
      </p>
      <p className="message">
        {trend.shortfall_null_reason === "target_not_set" ? "Set a sleep target to see observed shortfall."
          : trend.shortfall_null_reason === "insufficient_coverage" ? "Shortfall needs a night with continuous sleep or awake classifications."
          : `Target ${formatSleepDuration((report.target_minutes ?? 0) * 60)} per night · ${trend.shortfall_nights} qualifying ${trend.shortfall_nights === 1 ? "night" : "nights"}.`}
      </p>
      <details className="heart-details">
        <summary>Daily duration and timing variation</summary>
        <ul className="sleep-intervals">
          {report.days.map(({ date, primary, trend: daily }) => (
            <li key={date}>
              <strong>{formatCalendarDate(date)}</strong>
              <span>{primary ? formatSleepDuration(primary.asleep_seconds) + " asleep" : "No primary sleep episode"}</span>
              {daily.onset_spread_seconds !== null && daily.wake_spread_seconds !== null && (
                <span>Onset variation {formatSleepDuration(daily.onset_spread_seconds)} · Wake variation {formatSleepDuration(daily.wake_spread_seconds)}</span>
              )}
            </li>
          ))}
        </ul>
      </details>
    </>
  );
}
