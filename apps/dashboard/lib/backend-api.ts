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
};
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
    return { startDate, metrics, workouts: value.workouts };
  });
}
