import { type LocalDay } from "./local-day";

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
