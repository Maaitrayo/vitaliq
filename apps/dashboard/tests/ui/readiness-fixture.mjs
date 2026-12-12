import { createServer } from "node:http";
import { readFileSync } from "node:fs";

let mode = "ready";
const waiting = new Set();
let scenario = "empty";
const scenarios = new Set(["empty", "processing", "staged", "successful", "failed", "unavailable", "coverage-error", "historical"]);
const heart = JSON.parse(readFileSync(new URL("../../../../tests/fixtures/heart.json", import.meta.url), "utf8"));
const sleep = JSON.parse(readFileSync(new URL("../../../../tests/fixtures/sleep.json", import.meta.url), "utf8"));
const activity = JSON.parse(readFileSync(new URL("../../../../tests/fixtures/activity.json", import.meta.url), "utf8"));
const kolkataDate = new Intl.DateTimeFormat("en-CA", { dateStyle: "short", timeZone: "Asia/Kolkata" });
const kolkataHour = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", timeZone: "Asia/Kolkata" });
const heartUnits = {
  HeartRate: "count/min", RestingHeartRate: "count/min", WalkingHeartRateAverage: "count/min",
  HeartRateVariabilitySDNN: "ms", VO2Max: "mL/min·kg",
};
const metrics = {
  HKQuantityTypeIdentifierHeartRate: ["decimal", "count/min", 5, 8],
  HKCategoryTypeIdentifierSleepAnalysis: ["category", null, 0, 2],
  HKQuantityTypeIdentifierStepCount: ["decimal", "count", 1, 4],
};

function sendJson(response, status, body) {
  response.writeHead(status, { "Content-Type": "application/json", "Cache-Control": "no-store" });
  response.end(JSON.stringify(body));
}

function sendReadiness(response) {
  const ready = mode === "ready";
  sendJson(response, ready ? 200 : 503, { status: ready ? "ready" : "unavailable" });
}

function timestamp(dayOffset, minute) {
  const date = new Date(`${kolkataDate.format(new Date())}T00:00:00+05:30`);
  date.setUTCDate(date.getUTCDate() + dayOffset);
  date.setUTCMinutes(date.getUTCMinutes() + minute);
  return date.toISOString();
}

function attempt(id, status, dayOffset, minute) {
  return {
    id,
    started_at: timestamp(dayOffset, minute),
    finished_at: status === "running" ? null : timestamp(dayOffset, minute + 1),
    status,
  };
}

function runsForScenario() {
  if (scenario === "empty") return [];
  const prior = { staging: attempt(2, "succeeded", -1, 0), promotion: attempt(12, "succeeded", -1, 1) };
  const older = { staging: attempt(1, "succeeded", -2, 0), promotion: attempt(11, "succeeded", -2, 1) };
  if (scenario === "historical") return [prior, older];
  const staging = attempt(3, scenario === "processing" ? "running" : "succeeded", 0, 0);
  const promotion = scenario === "processing" || scenario === "staged" ? null : (
    attempt(13, scenario === "failed" ? "failed" : "succeeded", 0, 1)
  );
  return [{ staging, promotion }, prior, older];
}

function sendImports(response, url) {
  const runs = runsForScenario();
  if (url.pathname === "/imports") {
    const newest = runs[0];
    const published = runs.find((run) => run.promotion?.status === "succeeded");
    const olderPage = url.searchParams.has("before_id");
    if (olderPage && url.searchParams.get("before_id") !== "2") {
      sendJson(response, 422, { detail: "Invalid synthetic cursor" });
      return;
    }
    sendJson(response, 200, {
      runs: olderPage ? runs.slice(2) : runs.slice(0, 2),
      next_before_id: !olderPage && runs.length > 2 ? 2 : null,
      latest_attempt: newest ? {
        run_id: newest.staging.id,
        phase: newest.promotion ? "promotion" : "staging",
        attempt: newest.promotion ?? newest.staging,
      } : null,
      latest_successful_import: published ? { ...published.promotion, run_id: published.staging.id } : null,
    });
    return;
  }

  const run = runs.find((entry) => url.pathname === `/imports/${entry.staging.id}`);
  if (!run) {
    sendJson(response, 404, { detail: "Import run not found" });
    return;
  }
  sendJson(response, 200, {
    ...run,
    staged_counts: run.staging.status === "succeeded" ? { records: 5, workouts: 0, activity_summaries: 0 } : null,
    staging_issues: {},
    promotion_counts: run.promotion ? { accepted: 4, rejected: 1 } : {},
    promotion_rejections: run.promotion ? { unsupported_type: 1 } : {},
    promotion_error: run.promotion?.status === "failed" ? "promotion_failed" : null,
    input_path: "private-fixture-export.xml",
  });
}

function sendCoverage(response, url) {
  const startDate = url.searchParams.get("start_date");
  const endDate = url.searchParams.get("end_date");
  const zone = url.searchParams.get("timezone");
  const ids = url.searchParams.getAll("metric_id");
  const date = new Date(`${startDate}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + 1);
  if (!zone || !Number.isFinite(date.getTime()) || date.toISOString().slice(0, 10) !== endDate ||
      ids.length !== 3 || ids.some((id) => !Object.hasOwn(metrics, id))) {
    sendJson(response, 422, { detail: "Invalid synthetic coverage query" });
    return;
  }

  const yesterday = kolkataDate.format(new Date(timestamp(-1, 0)));
  const noSamples = scenario === "empty" || (scenario === "historical" && startDate !== yesterday);
  sendJson(response, 200, {
    window: { start_date: startDate, end_date: endDate, timezone: zone },
    metrics: ids.map((id) => {
      const [valueKind, unit, previousCount, publishedCount] = metrics[id];
      const samples = noSamples ? 0 : scenario === "successful" ? publishedCount : previousCount;
      return {
        metric: { id, value_kind: valueKind, unit },
        days: [{ date: startDate, sample_count: scenario === "coverage-error" ? -1 : samples,
          null_reason: samples === 0 ? "no_observations" : null }],
      };
    }),
  });
}

function offsetDate(day, count) {
  const date = new Date(`${day}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + count);
  return date.toISOString().slice(0, 10);
}

function heartFixtureDays(metric) {
  return heart.expected_points.filter((point) => point.metric === metric).flatMap(({ metric, ...expected }) => {
    const days = [];
    for (let date = heart.window.start_date; date < heart.window.end_date; date = offsetDate(date, 1)) {
      const observations = heart.observations.filter(([kind, time, source]) => kind === metric &&
        source === expected.source_id && kolkataDate.format(new Date(time)) === date &&
        (expected.local_hour === null || Number(kolkataHour.format(new Date(time))) === expected.local_hour));
      // The fixture supplies exact selected-day outputs. Earlier sparse points support the trend UI checks.
      const value = date === heart.date ? expected.value : observations[0]?.[3] ?? null;
      const point = {
        ...expected, value, date, sample_count: date === heart.date ? expected.sample_count : observations.length,
        baseline_start: offsetDate(date, -28), baseline_days: date === heart.date ? expected.baseline_days : 0,
        baseline_median: date === heart.date ? expected.baseline_median : null,
        baseline_mad: date === heart.date ? expected.baseline_mad : null,
        standardized_deviation: null, null_reason: value === null ? "no_observations" : null,
        deviation_null_reason: value === null ? "no_observations" : "insufficient_history",
      };
      days.push(point);
    }
    return days;
  });
}

function recoveryIndicator(method, day, fields = {}) {
  const reason = Object.hasOwn(fields, "reason") ? fields.reason : "no_observations";
  return {
    method, current_start: day, current_end: offsetDate(day, 1), reference_start: offsetDate(day, -28),
    value: null, baseline: null, direction: null, reason, current_count: 0, reference_count: 0,
    ...fields,
    evidence: reason === null ? "sufficient" : reason === "no_observations" ? "unavailable" : "limited",
  };
}

function sendHeart(response, url) {
  const window = Object.fromEntries(url.searchParams);
  if (window.timezone !== "Asia/Kolkata") {
    sendJson(response, 422, { detail: "Invalid synthetic reporting zone" });
    return;
  }
  if (window.end_date === "2026-12-07") {
    sendJson(response, 503, { detail: "private-fixture-export.xml" });
    return;
  }
  const hasData = window.start_date === heart.window.start_date &&
    window.end_date === heart.window.end_date;
  const day = offsetDate(window.end_date, -1);
  sendJson(response, 200, {
    window,
    metrics: Object.entries(heartUnits).map(([name, unit]) => ({
      metric: { id: `HKQuantityTypeIdentifier${name}`, unit, value_kind: "decimal" },
      days: hasData ? heartFixtureDays(name) : [],
    })),
    workouts: hasData ? [heart.expected_workout, {
      ...heart.expected_workout, id: 2, running_heart_rate: [],
      zone_groups: [{ activity_position: null, covered_seconds: null, scope_seconds: null, zones: [],
        reason: "insufficient_interval_coverage" }],
    }] : [],
    recovery: hasData ? heart.expected_points.flatMap((point) => {
      const method = { RestingHeartRate: "resting_hr", HeartRateVariabilitySDNN: "sdnn" }[point.metric];
      if (!method) return [];
      return [recoveryIndicator(method, day, {
        source_id: point.source_id, local_hour: point.local_hour, value: point.value, baseline: point.baseline_median,
        current_count: point.sample_count, reference_count: point.baseline_days,
        direction: point.baseline_median === null ? null : "above",
        reason: point.baseline_median === null ? "insufficient_history" : null,
      })];
    }) : ["sdnn", "resting_hr"].map((method) => recoveryIndicator(method, day)),
  });
}

function sendSleep(response, url) {
  const { detail_date = null, ...window } = Object.fromEntries(url.searchParams);
  if (detail_date === "2026-12-09") {
    sendJson(response, 503, { detail: "private-fixture-export.xml" });
    return;
  }
  const days = [];
  for (let date = window.start_date; date < window.end_date; date = offsetDate(date, 1)) {
    const selected = date === sleep.date;
    const previous = sleep.prior_dates.indexOf(date);
    let primary = selected ? sleep.expected_night : null;
    if (previous >= 0) {
      const [sleep_start_at, wake_at] = sleep.observations[previous];
      primary = { ...sleep.expected_night, sleep_start_at, wake_at, seconds_by_state: { core: 25200 } };
    }
    const start_date = offsetDate(date, -6);
    const observed_nights = [...sleep.prior_dates, sleep.date]
      .filter((night) => night >= start_date && night <= date).length;
    days.push({
      date, primary, other_episodes: selected ? [sleep.expected_nap] : [],
      trend: {
        start_date, observed_nights, shortfall_nights: observed_nights,
        onset_spread_seconds: null, wake_spread_seconds: null,
        ...(observed_nights >= 3 ? sleep.expected_timing : {}),
        shortfall_seconds: null, shortfall_null_reason: "target_not_set",
      },
    });
  }
  sendJson(response, 200, {
    window, days, detail_date, target_minutes: null,
    timeline: detail_date === sleep.date ? sleep.expected_timeline : [],
    recovery: recoveryIndicator("sleep_duration", offsetDate(window.end_date, -1), window.end_date === offsetDate(sleep.date, 1)
      ? { value: String(sleep.expected_night.asleep_seconds / 60), reason: "insufficient_history",
          current_count: 1, reference_count: sleep.prior_dates.length }
      : {}),
  });
}

const activityUnits = {
  HKQuantityTypeIdentifierStepCount: "count",
  HKQuantityTypeIdentifierDistanceWalkingRunning: "m",
  HKQuantityTypeIdentifierActiveEnergyBurned: "kcal",
  HKQuantityTypeIdentifierBasalEnergyBurned: "kcal",
  HKQuantityTypeIdentifierAppleExerciseTime: "min",
  HKQuantityTypeIdentifierAppleStandTime: "min",
  HKCategoryTypeIdentifierAppleStandHour: "h",
};

function sendActivity(response, url) {
  const date = url.searchParams.get("date");
  const isSelected = date === activity.date;
  const source = url.searchParams.get("source");
  const wantsPeriods = url.searchParams.get("scope") === "periods";
  const count = (all, watch) => !isSelected ? 0 : source === "iphone" ? 1 : source === "watch" ? watch :
    source === "other" ? 0 : all;
  const measure = (metric, unit, steps) => ({
    unit,
    value: !isSelected ? null : metric.endsWith("StepCount") ? steps :
      metric.endsWith("AppleExerciseTime") ? "4" : null,
  });
  const measures = Object.fromEntries(Object.entries(activityUnits).map(([metric, unit]) => {
    const value = measure(metric, unit, activity.steps);
    return [metric, {
      ...value, flags: [value.value === null ? "no_accepted_observations" : "partial_day"],
      ring_check: isSelected && metric.endsWith("AppleExerciseTime") ?
        { values: ["6"], status: "discrepancy", difference: "-2" } : null,
    }];
  }));
  const period = (key, name, days, watch) => ({
    start_date: isSelected ? activity[`${key}_start`] : date, end_date: offsetDate(date, 1),
    workout_count: count(activity[`${name}_workouts`], watch),
    measures: Object.fromEntries(Object.entries(activityUnits).map(([metric, unit]) => {
      const value = measure(metric, unit, activity[`${name}_steps`]);
      return [metric, { ...value, observed_days: value.value === null ? 0 : metric.endsWith("StepCount") ? days : 1,
        flagged_days: days }];
    })),
  });
  const emptyLoadWindow = { totals: [], sessions: 0, days: 0, weeks: 0, devices: [] };
  const emptyLoadSeries = { recent: emptyLoadWindow, prior: emptyLoadWindow, prior_weekly: [] };
  const trainingLoad = isSelected && (source === "all" || source === "watch") ? {
    ...activity.training_load, source, recent_workouts: count(4, 3),
  } : {
    method_version: "workout-load-v1", source, end_date: offsetDate(date, 1),
    recent_start: offsetDate(date, -6), prior_start: offsetDate(date, -34),
    recent_workouts: count(4, 3), prior_workouts: 0,
    volume: emptyLoadSeries, recorded_effort: emptyLoadSeries, estimated_effort: emptyLoadSeries, zones: [],
  };
  const occupiedWindow = date === heart.date;
  const recovery = recoveryIndicator("volume", offsetDate(date, -7), {
    current_end: date, workout_source: source, recent_workouts: occupiedWindow ? 4 : 0,
    prior_workouts: 0, prior_contributing_workouts: 0,
    ...(occupiedWindow ? { value: "90", current_count: 3, reason: "incomplete_workout_coverage" } : {}),
  });
  sendJson(response, 200, {
    date, timezone: activity.timezone, measures, workout_count: count(activity.daily_workouts, 1),
    week: wantsPeriods ? period("week", "weekly", 3, 3) : null,
    month: wantsPeriods ? period("month", "monthly", 2, 2) : null,
    goals: wantsPeriods ? activity.goals.map((goal) => isSelected ? goal : { ...goal, value: null, goal: null }) : [],
    trend: wantsPeriods && isSelected ? activity.trend.map((point) => ({
      ...point, workout_count: source === "iphone" ? Number(point.date === date) : point.workout_count,
    })) : [],
    training_load: wantsPeriods ? trainingLoad : null,
    recovery: url.searchParams.get("include_recovery") === "true" ? recovery : null,
  });
}

function sendWorkouts(response, url) {
  const source = url.searchParams.get("source");
  const after = url.searchParams.get("after_id");
  const earlier = { ...activity.watch, id: 2, start_at: "2026-12-01T05:00:00Z", end_at: "2026-12-01T06:00:00Z" };
  const filtered = [activity.phone, activity.watch, earlier].filter((workout) =>
    url.searchParams.get("end_date") === activity.end_date &&
    (source === "all" || workout.device === source) && (!after || workout.id < Number(after)));
  sendJson(response, 200, {
    workouts: filtered.slice(0, 2),
    next_cursor: filtered.length > 2 ? { start_at: filtered[1].start_at, id: filtered[1].id } : null,
  });
}

createServer((request, response) => {
  if (request.url === "/health") {
    response.end("ok");
    return;
  }
  if (request.method === "POST" && ["/hold", "/ready", "/unavailable"].includes(request.url)) {
    mode = request.url.slice(1);
    if (mode !== "hold") {
      for (const pending of waiting) sendReadiness(pending);
      waiting.clear();
    }
    response.writeHead(204).end();
    return;
  }
  if (request.url === "/ready") {
    if (mode === "hold") {
      waiting.add(response);
      response.on("close", () => waiting.delete(response));
    } else {
      sendReadiness(response);
    }
    return;
  }

  const url = new URL(request.url, "http://127.0.0.1");
  if (request.method === "POST" && url.pathname.startsWith("/scenario/")) {
    const next = url.pathname.slice("/scenario/".length);
    if (scenarios.has(next)) {
      scenario = next;
      response.writeHead(204).end();
      return;
    }
  }
  if (url.pathname === "/api/v1/heart") {
    sendHeart(response, url);
    return;
  }
  if (url.pathname === "/api/v1/sleep") {
    sendSleep(response, url);
    return;
  }
  if (url.pathname === "/api/v1/activity") {
    sendActivity(response, url);
    return;
  }
  if (url.pathname === "/api/v1/workouts") {
    sendWorkouts(response, url);
    return;
  }
  if (["/api/v1/overview", "/imports"].includes(url.pathname) || url.pathname.startsWith("/imports/")) {
    if (scenario === "unavailable") sendJson(response, 503, { detail: "private-fixture-export.xml" });
    else if (url.pathname === "/api/v1/overview") sendCoverage(response, url);
    else sendImports(response, url);
    return;
  }
  response.writeHead(404).end();
}).listen(8106, "127.0.0.1");
