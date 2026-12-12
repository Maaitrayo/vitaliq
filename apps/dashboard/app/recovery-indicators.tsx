import Link from "next/link";
import {
  recoveryMethods, recoveryReasons, workoutDevices, type RecoveryIndicator,
} from "../lib/backend-api";
import { formatCalendarDate, shiftCalendarDate } from "../lib/local-day";
import { activityNumber } from "./activity/activity-metrics";

const directions = { below: "Below baseline", above: "Above baseline", equal: "Matches baseline" };
const evidence = { sufficient: "Sufficient evidence", limited: "Limited evidence", unavailable: "Evidence unavailable" };

function RecoveryEvidence({ indicator }: { indicator: RecoveryIndicator }) {
  const {
    method, value, baseline, direction, reason, current_count, reference_count, source_id = null, local_hour = null,
    workout_source, recent_workouts, prior_workouts, prior_contributing_workouts,
  } = indicator;
  const { label, unit } = recoveryMethods[method];
  const workout = workout_source !== undefined;
  const sleep = method === "sleep_duration";
  const lastDay = shiftCalendarDate(indicator.current_end, -1);
  const referenceEnd = shiftCalendarDate(indicator.current_start, -1);
  const coverage = workout
    ? `${current_count} of ${recent_workouts} recent workouts · ${prior_contributing_workouts} of ${prior_workouts} prior workouts · ${reference_count} of 4 prior weeks`
    : sleep
      ? `${current_count} usable primary episode · ${reference_count} prior nights`
      : `${current_count} samples · ${reference_count} prior observed days`;

  return (
    <dd>
      {workout && <strong>{label}<br /></strong>}
      {value !== null && <span>{activityNumber(value)} {unit} · </span>}
      {direction ? <strong>{directions[direction]}</strong> : <span>{reason && recoveryReasons[reason]}</span>}
      <small className="activity-note">
        {evidence[indicator.evidence]}{" · "}
        {workout ? workout_source === "all" ? "All workout devices" : workoutDevices[workout_source] :
          source_id === null ? null : `Source ${source_id}${local_hour === null ? "" :
            ` · ${String(local_hour).padStart(2, "0")}:00 local`}`}
        {source_id !== null || workout ? " · " : ""}{coverage}
      </small>
      {workout && <small className="activity-note">
        Recent {formatCalendarDate(indicator.current_start)} to {formatCalendarDate(lastDay)}
      </small>}
      <small className="activity-note">
        {baseline === null ? "Baseline unavailable" : `Baseline ${activityNumber(baseline)} ${unit}`}
        {indicator.reference_start < indicator.current_start &&
          <> · {formatCalendarDate(indicator.reference_start)} to {formatCalendarDate(referenceEnd)}</>}
      </small>
      {workout && <Link className="text-action" href={`/activity?date=${lastDay}&source=${workout_source}`} prefetch={false}>
        View workout evidence
      </Link>}
    </dd>
  );
}

export function RecoveryIndicators({ heart, sleep, load }: {
  heart: RecoveryIndicator[];
  sleep: RecoveryIndicator | null;
  load: RecoveryIndicator | null;
}) {
  const groups = [
    { label: recoveryMethods.sdnn.label, indicators: heart.filter(({ method }) => method === "sdnn") },
    { label: recoveryMethods.resting_hr.label, indicators: heart.filter(({ method }) => method === "resting_hr") },
    { label: recoveryMethods.sleep_duration.label, indicators: sleep ? [sleep] : [] },
    { label: "Recent training", indicators: load ? [load] : [] },
  ];

  return (
    <dl className="data-list">
      {groups.map(({ label, indicators }) => (
        <div key={label}>
          <dt>{label}</dt>
          {indicators.length ? indicators.map((indicator) => (
            <RecoveryEvidence key={`${indicator.source_id}-${indicator.local_hour}`} indicator={indicator} />
          )) : <dd className="message">Data unavailable.</dd>}
        </div>
      ))}
    </dl>
  );
}
