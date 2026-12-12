import { shiftCalendarDate, type LocalDay } from "./local-day";

type JsonObject = Record<string, unknown>;
type AttemptStatus = "running" | "succeeded" | "failed";
type Phase = "staging" | "promotion";

export type Attempt = {
  id: number;
  started_at: string;
  finished_at: string | null;
  status: AttemptStatus;
};
export type ImportRun = { staging: Attempt; promotion: Attempt | null };
export type LatestAttempt = { run_id: number; phase: Phase; attempt: Attempt };
type Publication = Attempt & { run_id: number; status: "succeeded"; finished_at: string };
type History = {
  runs: ImportRun[];
  next_before_id: number | null;
  latest_attempt: LatestAttempt | null;
  latest_successful_import: Publication | null;
};
type Counts = Record<string, number>;
type ImportDetail = ImportRun & {
  staged_counts: Counts | null;
  staging_issues: Counts;
  promotion_counts: Counts;
  promotion_rejections: Counts;
  promotion_error: "interrupted" | "promotion_failed" | null;
};

export const coverageMetrics = [
  { id: "HKQuantityTypeIdentifierHeartRate", label: "Heart rate" },
  { id: "HKCategoryTypeIdentifierSleepAnalysis", label: "Sleep" },
  { id: "HKQuantityTypeIdentifierStepCount", label: "Steps" },
] as const;

export type Coverage = { label: string; samples: number };
export const heartMetrics = [
  { id: "HKQuantityTypeIdentifierHeartRate", label: "Sampled heart rate", unit: "count/min", method: "Daily mean of published heart rate samples." },
  { id: "HKQuantityTypeIdentifierRestingHeartRate", label: "Resting heart rate", unit: "count/min", method: "Daily median of Apple's published resting summaries." },
  { id: "HKQuantityTypeIdentifierWalkingHeartRateAverage", label: "Walking heart rate", unit: "count/min", method: "Daily median of Apple's published walking summaries." },
  { id: "HKQuantityTypeIdentifierHeartRateVariabilitySDNN", label: "HRV (SDNN)", unit: "ms", method: "Daily median of published SDNN for the same local clock hour." },
  { id: "HKQuantityTypeIdentifierVO2Max", label: "VO₂ max", unit: "mL/min·kg", method: "Daily median of Apple's published fitness estimates." },
] as const;

export type HeartDay = {
  date: string;
  source_id: number;
  local_hour: number | null;
  value: string | null;
  sample_count: number;
  baseline_start: string;
  baseline_days: number;
  baseline_median: string | null;
  baseline_mad: string | null;
  standardized_deviation: string | null;
  null_reason: "no_observations" | null;
  deviation_null_reason: "no_observations" | "insufficient_history" | "zero_baseline_spread" | null;
};
type HeartZone = ({ minimum: null; maximum: string } | { minimum: string; maximum: string | null }) & { seconds: string };
type HeartZoneGroup = { activity_position: number | null } & ({
  zones: HeartZone[];
  covered_seconds: string;
  scope_seconds: string;
  reason: null;
} | {
  zones: [];
  covered_seconds: null;
  scope_seconds: null;
  reason: "invalid_zone_definition" | "insufficient_interval_coverage";
});
type RunningHeartRate = { source_id: number; value: string; sample_count: number };
export type HeartWorkout = {
  id: number; date: string; activity_type: string; running_heart_rate: RunningHeartRate[]; zone_groups: HeartZoneGroup[];
};
export type HeartReport = {
  startDate: string;
  metrics: { definition: typeof heartMetrics[number]; days: HeartDay[] }[];
  workouts: HeartWorkout[];
  recovery: RecoveryIndicator[];
};

export const sleepStateLabels = {
  deep: "Deep",
  core: "Core",
  rem: "REM",
  asleep_unspecified: "Asleep, stage unspecified",
  asleep_stage_conflict: "Asleep, conflicting stages",
  awake: "Recorded awake",
  awake_asleep_conflict: "Conflicting awake and asleep records",
  in_bed: "In bed, sleep state unknown",
  unknown: "Unknown classification",
  unobserved: "No observation",
} as const;
type SleepState = keyof typeof sleepStateLabels;
export type SleepEpisode = {
  kind: "night" | "nap" | "other_overnight";
  sleep_start_at: string;
  wake_at: string;
  seconds_by_state: Partial<Record<SleepState, number>>;
  asleep_seconds: number;
  in_bed_seconds: number | null;
  efficiency: number | null;
  efficiency_null_reason: "missing_in_bed" | "shared_in_bed_window" | "incomplete_sleep_wake_coverage" | null;
};
type SleepTrend = {
  start_date: string;
  observed_nights: number;
  onset_spread_seconds: number | null;
  wake_spread_seconds: number | null;
  shortfall_nights: number;
  shortfall_seconds: number | null;
  shortfall_null_reason: "target_not_set" | "insufficient_coverage" | null;
};
export type SleepDay = {
  date: string;
  primary: SleepEpisode | null;
  other_episodes: SleepEpisode[];
  trend: SleepTrend;
};
export type SleepSegment = { start_at: string; end_at: string; state: SleepState; has_conflict: boolean };
export type SleepReport = {
  days: SleepDay[]; timeline: SleepSegment[]; target_minutes: number | null; recovery: RecoveryIndicator | null;
};

export const activityMetrics = {
  HKQuantityTypeIdentifierStepCount: "Steps",
  HKQuantityTypeIdentifierDistanceWalkingRunning: "Walking and running distance",
  HKQuantityTypeIdentifierActiveEnergyBurned: "Active energy",
  HKQuantityTypeIdentifierBasalEnergyBurned: "Basal energy",
  HKQuantityTypeIdentifierAppleExerciseTime: "Exercise time",
  HKQuantityTypeIdentifierAppleStandTime: "Stand time",
  HKCategoryTypeIdentifierAppleStandHour: "Standing hours",
} as const;
export const workoutDevices = { watch: "Apple Watch", iphone: "iPhone", other: "Other or unidentified" } as const;
type WorkoutDevice = keyof typeof workoutDevices;
export type WorkoutSource = "all" | WorkoutDevice;
export const recoveryMethods = {
  sdnn: { label: "HRV (SDNN)", unit: "ms" },
  resting_hr: { label: "Resting heart rate", unit: "bpm" },
  sleep_duration: { label: "Primary sleep duration", unit: "min" },
  recorded_effort: { label: "Recorded effort load", unit: "score × min" },
  estimated_effort: { label: "Estimated effort load", unit: "score × min" },
  volume: { label: "Workout volume", unit: "min" },
} as const;
export const recoveryReasons = {
  no_observations: "No observations in the selected window",
  insufficient_history: "Insufficient reference history",
  zero_baseline_spread: "No variation in the observed reference",
  incomplete_sleep_coverage: "The primary sleep episode has gaps or unresolved sleep/wake intervals",
  incomplete_workout_coverage: "Some workouts lack usable recorded duration",
} as const;
export type RecoveryIndicator = {
  method: keyof typeof recoveryMethods;
  current_start: string; current_end: string; reference_start: string;
  value: string | null; baseline: string | null;
  direction: "below" | "above" | "equal" | null;
  reason: keyof typeof recoveryReasons | null;
  evidence: "sufficient" | "limited" | "unavailable";
  current_count: number; reference_count: number;
  source_id?: number | null; local_hour?: number | null; workout_source?: WorkoutSource;
  recent_workouts?: number; prior_workouts?: number; prior_contributing_workouts?: number;
};
type ActivityValue = { value: string | null; unit: string };
type RingCheck = { values: string[]; difference: string | null; status: string };
type DailyActivity = ActivityValue & { flags: string[]; ring_check: RingCheck | null };
type PeriodActivity = ActivityValue & { observed_days: number; flagged_days: number };
export type ActivityPeriod = {
  start_date: string; end_date: string; workout_count: number; measures: Record<string, PeriodActivity>;
};
export type ActivityGoal = { kind: "move" | "exercise" | "stand"; unit: string; value: string | null; goal: string | null };
export type ActivityTrendDay = {
  date: string; steps: string | null; exercise_minutes: string | null; workout_count: number;
};
type LoadWindow = { totals: string[]; sessions: number; days: number; weeks: number; devices: WorkoutDevice[] };
export type LoadSeries = { recent: LoadWindow; prior: LoadWindow; prior_weekly: string[] };
type ZoneExposure = LoadSeries & { bounds: [string | null, string | null][] };
export type TrainingLoad = {
  recent_start: string; prior_start: string; end_date: string;
  recent_workouts: number; prior_workouts: number;
  volume: LoadSeries; recorded_effort: LoadSeries; estimated_effort: LoadSeries; zones: ZoneExposure[];
};
export type ActivityReport = {
  date: string; timezone: string; measures: Record<string, DailyActivity>; workout_count: number;
  week: ActivityPeriod | null; month: ActivityPeriod | null;
  goals: ActivityGoal[]; trend: ActivityTrendDay[];
  training_load: TrainingLoad | null;
  recovery: RecoveryIndicator | null;
};
export type WorkoutStatistic = {
  activity_position: number | null; type: string; unit: string; values: Record<string, string>;
};
type WorkoutEffort = { kind: "recorded" | "estimated"; value: string; devices: WorkoutDevice[] };
export type WorkoutSession = {
  id: number; activity_type: string; start_at: string; end_at: string; device: WorkoutDevice;
  duration: string | null; duration_unit: string | null; elapsed_seconds: number;
  statistics: WorkoutStatistic[]; efforts: WorkoutEffort[];
};
export type WorkoutCursor = { start_at: string; id: number };
type WorkoutHistory = { workouts: WorkoutSession[]; next_cursor: WorkoutCursor | null };
type ApiResult<T> = { kind: "ok"; data: T } | { kind: "missing" | "unavailable" };

function isObject(value: unknown): value is JsonObject {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isCount(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function isId(value: unknown): value is number {
  return isCount(value) && value > 0;
}

export function isIdParameter(value: string | string[] | undefined): value is string {
  return typeof value === "string" && /^[1-9]\d{0,18}$/.test(value) && BigInt(value) <= 9223372036854775807n;
}

function isTimestamp(value: unknown): value is string {
  return typeof value === "string" && Number.isFinite(Date.parse(value));
}

function isAttempt(value: unknown): value is Attempt {
  return isObject(value) && isId(value.id) && isTimestamp(value.started_at) && (
    value.status === "running" && value.finished_at === null ||
    (value.status === "succeeded" || value.status === "failed") && isTimestamp(value.finished_at)
  );
}

function isImportRun(value: unknown): value is ImportRun {
  return isObject(value) && isAttempt(value.staging) && (value.promotion === null || isAttempt(value.promotion));
}

function isLatestAttempt(value: unknown): value is LatestAttempt {
  return isObject(value) && isId(value.run_id) && (value.phase === "staging" || value.phase === "promotion") &&
    isAttempt(value.attempt);
}

function isPublication(value: unknown): value is Publication {
  return isObject(value) && isId(value.run_id) && isAttempt(value) && value.status === "succeeded";
}

function isHistory(value: unknown): value is History {
  return isObject(value) && Array.isArray(value.runs) && value.runs.every(isImportRun) &&
    (value.next_before_id === null || isId(value.next_before_id)) &&
    (value.latest_attempt === null || isLatestAttempt(value.latest_attempt)) &&
    (value.latest_successful_import === null || isPublication(value.latest_successful_import));
}

function isCounts(value: unknown): value is Counts {
  return isObject(value) && Object.entries(value).every(([key, count]) => /^[a-z][a-z_]*$/.test(key) && isCount(count));
}

function isImportDetail(value: unknown): value is ImportDetail {
  return isObject(value) && (value.staged_counts === null || isCounts(value.staged_counts)) &&
    isCounts(value.staging_issues) && isCounts(value.promotion_counts) && isCounts(value.promotion_rejections) &&
    (value.promotion_error === null || value.promotion_error === "interrupted" || value.promotion_error === "promotion_failed") &&
    isImportRun(value);
}

async function readBackend<T>(
  path: string,
  decode: (payload: unknown) => T | undefined,
  timeout = 5000,
): Promise<ApiResult<T>> {
  const port = process.env.VITALIQ_API_PORT || "8000";
  if (!/^\d{1,5}$/.test(port) || Number(port) < 1 || Number(port) > 65535) {
    return { kind: "unavailable" };
  }

  try {
    const response = await fetch(`http://127.0.0.1:${port}${path}`, {
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(timeout),
    });
    if (response.ok) {
      const data = decode(await response.json());
      if (data !== undefined) return { kind: "ok", data };
    } else {
      await response.body?.cancel();
      if (response.status === 404) return { kind: "missing" };
    }
  } catch {
    // Keep upstream response and connection details out of the dashboard.
    return { kind: "unavailable" };
  }

  return { kind: "unavailable" };
}

export function getReadiness() {
  return readBackend("/ready", (value) => isObject(value) && value.status === "ready" ? true : undefined);
}

export function getImportHistory(beforeId?: string) {
  const params = new URLSearchParams({ limit: "20" });
  if (beforeId) params.set("before_id", beforeId);
  return readBackend(`/imports?${params}`, (value) => isHistory(value) ? value : undefined);
}

export function getImportDetail(runId: string) {
  if (!isIdParameter(runId)) return Promise.resolve({ kind: "missing" } as const);
  // The backend gives exact staged counts a ten-second statement budget.
  return readBackend(`/imports/${runId}`, (value) => isImportDetail(value) ? value : undefined, 15000);
}

export function getDailyCoverage(day: LocalDay) {
  const params = new URLSearchParams({ start_date: day.date, end_date: day.nextDate, timezone: day.timeZone });
  for (const metric of coverageMetrics) params.append("metric_id", metric.id);

  return readBackend(`/api/v1/overview?${params}`, (value): Coverage[] | undefined => {
    if (!isObject(value) || !isObject(value.window) || value.window.start_date !== day.date ||
        value.window.end_date !== day.nextDate || value.window.timezone !== day.timeZone ||
        !Array.isArray(value.metrics) || value.metrics.length !== coverageMetrics.length) return undefined;
    const buckets = new Map<string, number>();

    for (const entry of value.metrics) {
      if (!isObject(entry) || !isObject(entry.metric) || typeof entry.metric.id !== "string" ||
          !Array.isArray(entry.days) || entry.days.length !== 1 || buckets.has(entry.metric.id)) return undefined;
      const [bucket] = entry.days;
      if (!isObject(bucket) || bucket.date !== day.date || !isCount(bucket.sample_count) ||
          bucket.null_reason !== (bucket.sample_count === 0 ? "no_observations" : null)) return undefined;
      buckets.set(entry.metric.id, bucket.sample_count);
    }

    const rows = [];
    for (const { id, label } of coverageMetrics) {
      const samples = buckets.get(id);
      if (samples === undefined) return undefined;
      rows.push({ label, samples });
    }
    return rows;
  });
}

function isDecimal(value: unknown): value is string {
  return typeof value === "string" && /^[+-]?\d+(?:\.\d+)?(?:e[+-]?\d+)?$/i.test(value) &&
    Number.isFinite(Number(value));
}

function isNullableDecimal(value: unknown): value is string | null {
  return value === null || isDecimal(value);
}

function isCalendarDate(value: unknown): value is string {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(`${value}T00:00:00Z`);
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

function isActivityValue(value: unknown): value is ActivityValue {
  return isObject(value) && isNullableDecimal(value.value) && typeof value.unit === "string";
}

function isRingCheck(value: unknown): value is RingCheck {
  return isObject(value) && Array.isArray(value.values) && value.values.every(isDecimal) &&
    isNullableDecimal(value.difference) && typeof value.status === "string";
}

function isDailyActivity(value: unknown): value is DailyActivity {
  return isObject(value) && Array.isArray(value.flags) && value.flags.every((flag) => typeof flag === "string") &&
    (value.ring_check === null || isRingCheck(value.ring_check)) && isActivityValue(value);
}

function isPeriodActivity(value: unknown): value is PeriodActivity {
  return isObject(value) && isCount(value.observed_days) && isCount(value.flagged_days) && isActivityValue(value);
}

function activityValues<T>(value: unknown, isMeasure: (measure: unknown) => measure is T): value is Record<string, T> {
  return isObject(value) && Object.keys(activityMetrics).every((key) => isMeasure(value[key]));
}

function isActivityPeriod(value: unknown): value is ActivityPeriod {
  return isObject(value) && isCalendarDate(value.start_date) && isCalendarDate(value.end_date) &&
    isCount(value.workout_count) && activityValues(value.measures, isPeriodActivity);
}

function isActivityGoal(value: unknown): value is ActivityGoal {
  return isObject(value) && (value.kind === "move" || value.kind === "exercise" || value.kind === "stand") &&
    typeof value.unit === "string" && isNullableDecimal(value.value) &&
    (value.goal === null || isDecimal(value.goal) && Number(value.goal) > 0);
}

function isActivityTrendDay(value: unknown): value is ActivityTrendDay {
  return isObject(value) && isCalendarDate(value.date) && isNullableDecimal(value.steps) &&
    isNullableDecimal(value.exercise_minutes) && isCount(value.workout_count);
}

function isLoadWindow(value: unknown, size: number): value is LoadWindow {
  return isObject(value) && isCount(value.sessions) && isCount(value.days) && isCount(value.weeks) &&
    Array.isArray(value.totals) && value.totals.length === (value.sessions ? size : 0) &&
    value.totals.every(isDecimal) && Array.isArray(value.devices) && value.devices.every(isWorkoutDevice);
}

function isLoadSeries(value: unknown, size: number): value is LoadSeries {
  return isObject(value) && isLoadWindow(value.recent, size) && isLoadWindow(value.prior, size) &&
    Array.isArray(value.prior_weekly) && value.prior_weekly.length === (value.prior.weeks === 4 ? size : 0) &&
    value.prior_weekly.every(isDecimal);
}

function isZoneExposure(value: unknown): value is ZoneExposure {
  return isObject(value) && Array.isArray(value.bounds) && value.bounds.length > 0 &&
    value.bounds.every((pair) => Array.isArray(pair) && pair.length === 2 && pair.every(isNullableDecimal)) &&
    isLoadSeries(value, value.bounds.length);
}

function isTrainingLoad(value: unknown, day: LocalDay, source: WorkoutSource): value is TrainingLoad {
  return isObject(value) && value.method_version === "workout-load-v1" && value.source === source &&
    value.end_date === day.nextDate && isCalendarDate(value.recent_start) && isCalendarDate(value.prior_start) &&
    isCount(value.recent_workouts) && isCount(value.prior_workouts) &&
    isLoadSeries(value.volume, 1) && isLoadSeries(value.recorded_effort, 1) &&
    isLoadSeries(value.estimated_effort, 1) && Array.isArray(value.zones) && value.zones.every(isZoneExposure);
}

function isRecoveryIndicator(value: unknown): value is RecoveryIndicator {
  return isObject(value) && typeof value.method === "string" && Object.hasOwn(recoveryMethods, value.method) &&
    isCalendarDate(value.current_start) && isCalendarDate(value.current_end) && isCalendarDate(value.reference_start) &&
    isNullableDecimal(value.value) && isNullableDecimal(value.baseline) &&
    (value.evidence === "sufficient" || value.evidence === "limited" || value.evidence === "unavailable") &&
    isCount(value.current_count) && isCount(value.reference_count) &&
    (value.source_id == null || isId(value.source_id)) &&
    (value.local_hour == null || isCount(value.local_hour) && value.local_hour <= 23) &&
    (value.workout_source === undefined || (
      (value.workout_source === "all" || isWorkoutDevice(value.workout_source)) &&
      [value.recent_workouts, value.prior_workouts, value.prior_contributing_workouts].every(isCount)
    )) &&
    (value.reason === null
      ? value.value !== null && value.baseline !== null &&
        (value.direction === "below" || value.direction === "above" || value.direction === "equal")
      : typeof value.reason === "string" && Object.hasOwn(recoveryReasons, value.reason) && value.direction === null);
}

export function getActivityReport(day: LocalDay, periods = false, source: WorkoutSource = "all", includeRecovery = false) {
  const params = new URLSearchParams({ date: day.date, scope: periods ? "periods" : "day", source });
  if (includeRecovery) params.set("include_recovery", "true");
  return readBackend(`/api/v1/activity?${params}`, (value): ActivityReport | undefined => {
    if (isObject(value) && value.date === day.date && value.timezone === day.timeZone &&
        isCount(value.workout_count) && activityValues(value.measures, isDailyActivity) &&
        Array.isArray(value.goals) && value.goals.every(isActivityGoal) &&
        Array.isArray(value.trend) && value.trend.every(isActivityTrendDay) &&
        (periods ? isActivityPeriod(value.week) && isActivityPeriod(value.month) :
          value.week === null && value.month === null)) {
      return {
        date: day.date, timezone: day.timeZone, measures: value.measures, workout_count: value.workout_count,
        week: isActivityPeriod(value.week) ? value.week : null,
        month: isActivityPeriod(value.month) ? value.month : null,
        goals: value.goals, trend: value.trend,
        training_load: isTrainingLoad(value.training_load, day, source) ? value.training_load : null,
        recovery: isRecoveryIndicator(value.recovery) && value.recovery.current_end === day.date &&
          value.recovery.workout_source === source ? value.recovery : null,
      };
    }
  }, periods ? 8000 : 5000);
}

function isWorkoutDevice(value: unknown): value is WorkoutDevice {
  return typeof value === "string" && Object.hasOwn(workoutDevices, value);
}

export function workoutSource(value: unknown): WorkoutSource {
  return isWorkoutDevice(value) ? value : "all";
}

function isWorkoutStatistic(value: unknown): value is WorkoutStatistic {
  return isObject(value) && (value.activity_position === null || isId(value.activity_position)) &&
    typeof value.type === "string" && typeof value.unit === "string" &&
    isObject(value.values) && Object.values(value.values).every(isDecimal);
}

function isWorkoutEffort(value: unknown): value is WorkoutEffort {
  return isObject(value) && (value.kind === "recorded" || value.kind === "estimated") &&
    isDecimal(value.value) && Array.isArray(value.devices) && value.devices.every(isWorkoutDevice);
}

function isWorkoutSession(value: unknown): value is WorkoutSession {
  return isObject(value) && isId(value.id) && typeof value.activity_type === "string" &&
    isTimestamp(value.start_at) && isTimestamp(value.end_at) && isWorkoutDevice(value.device) &&
    isNullableDecimal(value.duration) && (typeof value.duration_unit === "string" || value.duration_unit === null) &&
    typeof value.elapsed_seconds === "number" && Number.isFinite(value.elapsed_seconds) && value.elapsed_seconds >= 0 &&
    Array.isArray(value.statistics) && value.statistics.every(isWorkoutStatistic) &&
    Array.isArray(value.efforts) && value.efforts.every(isWorkoutEffort);
}

function isWorkoutCursor(value: unknown): value is WorkoutCursor {
  return isObject(value) && isTimestamp(value.start_at) && isId(value.id);
}

export function getWorkoutHistory(day: LocalDay, source: WorkoutSource, afterStart?: string, afterId?: string) {
  const params = new URLSearchParams({
    start_date: `${day.date.slice(0, 7)}-01`, end_date: day.nextDate, timezone: day.timeZone, source,
  });
  if (isTimestamp(afterStart) && isIdParameter(afterId)) {
    params.set("after_start_at", afterStart);
    params.set("after_id", afterId);
  }
  return readBackend(`/api/v1/workouts?${params}`, (value): WorkoutHistory | undefined => {
    if (isObject(value) && Array.isArray(value.workouts) && value.workouts.every(isWorkoutSession) &&
        (value.next_cursor === null || isWorkoutCursor(value.next_cursor))) {
      return { workouts: value.workouts, next_cursor: value.next_cursor };
    }
  });
}

function isHeartDay(value: unknown): value is HeartDay {
  return isObject(value) && isCalendarDate(value.date) && isId(value.source_id) &&
    (value.local_hour === null || isCount(value.local_hour) && value.local_hour < 24) &&
    isNullableDecimal(value.value) && isCount(value.sample_count) &&
    value.null_reason === (value.value === null ? "no_observations" : null) &&
    (value.sample_count === 0) === (value.value === null) &&
    isCalendarDate(value.baseline_start) && value.baseline_start < value.date &&
    isCount(value.baseline_days) && value.baseline_days <= 28 &&
    isNullableDecimal(value.baseline_median) && isNullableDecimal(value.baseline_mad) &&
    isNullableDecimal(value.standardized_deviation) &&
    (value.deviation_null_reason === null || value.deviation_null_reason === "no_observations" ||
     value.deviation_null_reason === "insufficient_history" || value.deviation_null_reason === "zero_baseline_spread");
}

function isHeartZone(value: unknown): value is HeartZone {
  return isObject(value) && isNullableDecimal(value.minimum) && isNullableDecimal(value.maximum) &&
    (value.minimum !== null || value.maximum !== null) && isDecimal(value.seconds);
}

function isHeartZoneGroup(value: unknown): value is HeartZoneGroup {
  return isObject(value) && (value.activity_position === null || isId(value.activity_position)) &&
    Array.isArray(value.zones) && value.zones.every(isHeartZone) && (
      value.reason === null && value.zones.length > 0 && isDecimal(value.covered_seconds) && isDecimal(value.scope_seconds) ||
      (value.reason === "invalid_zone_definition" || value.reason === "insufficient_interval_coverage") &&
      value.zones.length === 0 && value.covered_seconds === null && value.scope_seconds === null
    );
}

function isRunningHeartRate(value: unknown): value is RunningHeartRate {
  return isObject(value) && isId(value.source_id) && isId(value.sample_count) && isDecimal(value.value);
}

function isHeartWorkout(value: unknown): value is HeartWorkout {
  return isObject(value) && isId(value.id) && isCalendarDate(value.date) &&
    typeof value.activity_type === "string" && Array.isArray(value.running_heart_rate) &&
    value.running_heart_rate.every(isRunningHeartRate) && Array.isArray(value.zone_groups) &&
    value.zone_groups.every(isHeartZoneGroup);
}

export function getHeartReport(day: LocalDay) {
  const startDate = day.date < "0001-01-29" ? "0001-01-02" : shiftCalendarDate(day.date, -27);
  const params = new URLSearchParams({ start_date: startDate, end_date: day.nextDate, timezone: day.timeZone });
  return readBackend(`/api/v1/heart?${params}`, (value): HeartReport | undefined => {
    if (!isObject(value) || !isObject(value.window) || value.window.start_date !== startDate ||
        value.window.end_date !== day.nextDate || value.window.timezone !== day.timeZone ||
        !Array.isArray(value.metrics) || value.metrics.length !== heartMetrics.length ||
        !Array.isArray(value.workouts) || !value.workouts.every(isHeartWorkout)) return undefined;
    const entries: unknown[] = value.metrics;
    const metrics: HeartReport["metrics"] = [];
    for (const definition of heartMetrics) {
      const entry = entries.find((item) => isObject(item) && isObject(item.metric) && item.metric.id === definition.id);
      if (!isObject(entry) || !isObject(entry.metric) || entry.metric.unit !== definition.unit ||
          !Array.isArray(entry.days) || !entry.days.every(isHeartDay)) return undefined;
      metrics.push({ definition, days: entry.days });
    }
    const recovery = Array.isArray(value.recovery) ? value.recovery.filter((entry): entry is RecoveryIndicator =>
      isRecoveryIndicator(entry) && entry.current_start === day.date &&
      (entry.method === "sdnn" || entry.method === "resting_hr")) : [];
    return { startDate, metrics, workouts: value.workouts, recovery };
  });
}

function isNonnegative(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value) && value >= 0;
}

function isSleepState(value: unknown): value is SleepState {
  return typeof value === "string" && Object.hasOwn(sleepStateLabels, value);
}

function isSleepEpisode(value: unknown): value is SleepEpisode {
  return isObject(value) &&
    (value.kind === "night" || value.kind === "nap" || value.kind === "other_overnight") &&
    isTimestamp(value.sleep_start_at) && isTimestamp(value.wake_at) &&
    Date.parse(value.sleep_start_at) <= Date.parse(value.wake_at) &&
    isNonnegative(value.asleep_seconds) && value.asleep_seconds > 0 &&
    isObject(value.seconds_by_state) &&
    Object.entries(value.seconds_by_state).every(([state, seconds]) => isSleepState(state) && isNonnegative(seconds)) &&
    (value.in_bed_seconds === null || isNonnegative(value.in_bed_seconds)) &&
    (value.efficiency === null
      ? value.efficiency_null_reason === "missing_in_bed" ||
        value.efficiency_null_reason === "shared_in_bed_window" ||
        value.efficiency_null_reason === "incomplete_sleep_wake_coverage"
      : isNonnegative(value.efficiency) && value.efficiency <= 1 && value.efficiency_null_reason === null);
}

function isSleepTrend(value: unknown): value is SleepTrend {
  return isObject(value) && isCalendarDate(value.start_date) &&
    isCount(value.observed_nights) && value.observed_nights <= 7 &&
    isCount(value.shortfall_nights) && value.shortfall_nights <= value.observed_nights &&
    (value.observed_nights < 3
      ? value.onset_spread_seconds === null && value.wake_spread_seconds === null
      : isNonnegative(value.onset_spread_seconds) && isNonnegative(value.wake_spread_seconds)) &&
    (value.shortfall_seconds === null
      ? value.shortfall_null_reason === "target_not_set" || value.shortfall_null_reason === "insufficient_coverage"
      : isNonnegative(value.shortfall_seconds) && value.shortfall_null_reason === null);
}

function isSleepDay(value: unknown): value is SleepDay {
  return isObject(value) && isCalendarDate(value.date) &&
    (value.primary === null || isSleepEpisode(value.primary) && value.primary.kind === "night") &&
    Array.isArray(value.other_episodes) &&
    value.other_episodes.every((episode) => isSleepEpisode(episode) && episode.kind !== "night") &&
    isSleepTrend(value.trend);
}

function isSleepSegment(value: unknown): value is SleepSegment {
  return isObject(value) && isTimestamp(value.start_at) && isTimestamp(value.end_at) &&
    Date.parse(value.start_at) <= Date.parse(value.end_at) &&
    isSleepState(value.state) && typeof value.has_conflict === "boolean";
}

export function getSleepReport(day: LocalDay, detailed = false) {
  const startDate = !detailed ? day.date : day.date < "0001-01-29" ? "0001-01-02" : shiftCalendarDate(day.date, -27);
  const detailDate = detailed ? day.date : null;
  const params = new URLSearchParams({ start_date: startDate, end_date: day.nextDate, timezone: day.timeZone });
  if (detailDate) params.set("detail_date", detailDate);
  return readBackend(`/api/v1/sleep?${params}`, (value): SleepReport | undefined => {
    if (!isObject(value) || !isObject(value.window) || value.window.start_date !== startDate ||
        value.window.end_date !== day.nextDate || value.window.timezone !== day.timeZone ||
        value.detail_date !== detailDate || !Array.isArray(value.days) || value.days.at(-1)?.date !== day.date ||
        value.days.length > 28 || !value.days.every((entry, index) =>
          isSleepDay(entry) && entry.date === shiftCalendarDate(startDate, index)) ||
        !Array.isArray(value.timeline) || !value.timeline.every(isSleepSegment) ||
        (!detailDate && value.timeline.length !== 0) ||
        !(value.target_minutes === null || isId(value.target_minutes) && value.target_minutes <= 1440)) return undefined;
    const recovery = isRecoveryIndicator(value.recovery) && value.recovery.method === "sleep_duration" &&
      value.recovery.current_start === day.date ? value.recovery : null;
    return { days: value.days, timeline: value.timeline, target_minutes: value.target_minutes, recovery };
  });
}
