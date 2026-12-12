# Dashboard shell

## Routes

| Route | Purpose |
|---|---|
| `/` | Morning overview with daily coverage, recovery indicators, cardiovascular values by source, sleep and activity summaries, the latest import attempt and the last successful report. Use `?date=YYYY-MM-DD` to reopen a selected day. |
| `/heart` | Daily cardiovascular values, a 28-day trend ending on the selected date and workout heart rate coverage. Use the metric and source controls to inspect a series. |
| `/sleep` | Selected-night timing, recorded stage and evidence breakdowns, naps, and 28 days of sleep history with seven-day timing variation. |
| `/activity` | Selected-day goal rings and ring comparisons, daily trend charts, period totals, and coverage-aware training load and workout history with a recording-device filter. |
| `/data-management` | Local service readiness and paginated import history. Check again refreshes the current history page. |
| `/data-management/imports/[runId]` | Staged category counts, promotion results and sanitized validation issues for a run. |

The Next.js server calls FastAPI at `127.0.0.1:8000` using `/ready`, `/imports`, `/imports/{runId}`, `/api/v1/overview`, `/api/v1/heart`, `/api/v1/sleep`, `/api/v1/activity` and `/api/v1/workouts`. Set `VITALIQ_API_PORT` in the dashboard process environment if FastAPI uses a different loopback port. Readiness, history and most analytics requests have a five-second timeout. The Activity period report has eight seconds to reconcile a full month. Import report details have 15 seconds for the API’s staged-count query. The dashboard requests data on demand with `no-store` and sends private, non-cacheable responses.

## Morning workflow

1. Place the expanded export in the inbox and run the local import workflow in the [import walkthrough](IMPORT_WALKTHROUGH.md).
2. Open **Overview**. **Latest attempt** shows processing, staged and awaiting publication, published, or failed. **Last successful import** shows when the last publication finished and links to its report. That link stays available while a newer run processes or fails.
3. Overview starts with today’s coverage. To see earlier published data, choose a **Coverage date** and select **View date**. **Refresh overview** reloads the selected date and the latest import status. Open **Data Management** to browse older runs and review staged counts, promotion results and validation issues.

**Stale** means the last successful publication finished before today in `Asia/Kolkata`. The coverage card lists published sample counts for heart rate, sleep and steps on the selected reporting date. It groups observations by their start date in that zone and counts samples across sources. **No observations** means the metric has no samples for that date. **Coverage is unavailable** means the API could not supply the coverage result. Latest attempt and publication freshness reflect current import status.

Use **Coverage date** to update the **Recovery indicators** card. It shows HRV, resting heart rate, primary sleep duration and recent training with their prior reference, comparison direction and evidence coverage. **View workout evidence** opens Activity on the last completed day used by the comparison. [Recovery component methods](DATA_DICTIONARY.md#recovery-indicators--vtl-e10-t002)

Open **View heart trends** to carry the selected date from Overview to Heart. Both cardiovascular views use `Asia/Kolkata` and the same reporting window. They show the daily value, source, sample count and prior reference period for sampled heart rate, resting heart rate, walking heart rate, SDNN and VO₂ max. The trend chart leaves gaps where daily observations are missing. Its daily values and reference periods are also available as text. For SDNN, each selectable series represents one source and local hour. See the [metric definitions](DATA_DICTIONARY.md#daily-heart-series-and-baselines--vtl-e07-t001) for input provenance, aggregation and baseline limits.

Workout coverage lists reported zone durations only when the recorded definitions, units and durations support them. The total beside each group describes recorded coverage of the workout or activity. Running heart rate shows the mean and count of published samples linked to that workout and falling inside the reporting window. Each missing result has a reason in the workout details.

Open **View sleep trends** to carry the selected wake date from Overview to Sleep. Both views use `Asia/Kolkata`. Expand **Timeline intervals and conflicts** to read each interval and its classification as text. The duration chart leaves gaps for missing nights, and **Daily duration and timing variation** lists the values by date. Device stages are estimates, and gaps or unresolved classifications can leave sleep uncounted. See the [sleep report definitions](DATA_DICTIONARY.md#nightly-and-longitudinal-sleep-report--vtl-e08-t002).

To enable the observed shortfall estimate, set `VITALIQ_SLEEP_TARGET_MINUTES` to your chosen whole-minute target in the PowerShell session that starts FastAPI. Restart FastAPI after changing the target. The setting is optional and defaults to empty. The report presents component measurements while sleep score design awaits separate approval.

Open **View activity and workouts** to carry the Overview date into Activity. Both views show the reconciled daily values in `Asia/Kolkata`. On Activity, compare the ring check with the interval totals and use the observed-day count alongside the week-to-date and month-to-date totals. Open a workout to see recorded duration, elapsed time, available statistics, and recorded or estimated effort. **Workout device** filters the history and workout counts. **Older workouts** moves through the selected month, and the date control opens earlier months. [Activity and workout report definitions](DATA_DICTIONARY.md#activity-and-workout-reports--vtl-e09-t002)

The **Activity rings** show the imported Move, Exercise and Stand totals next to their goals. Use **Trend metric** to switch the month-to-date chart between steps, exercise minutes and workout count. **Daily trend values** lists the chart values by date, including missing observations. [Activity rings and trends](DATA_DICTIONARY.md#activity-rings-and-trends--vtl-e09-t002-s02)

The **Training load** card compares seven days ending on the selected date with the weekly average from the preceding 28 days. It lists workout volume, recorded and estimated effort load, and any usable recorded zone exposure separately. Each result shows its contributing workouts, workout days, device families and reference weeks. The **Workout device** filter applies to the card, and **Insufficient history** appears when the selected method lacks evidence in a reference week. [Training load methods](DATA_DICTIONARY.md#training-load--vtl-e10-t001)

## Planned unified dashboard

E13 brings the morning view and training charts together. Use a shared date and publication freshness indicator. Lead each section with the takeaway in plain language, its main value or chart and the date range. Place samples, source IDs, baselines and coverage detail one tap away. Use a consistent hierarchy and distinct VITALIQ visual design inspired by the clarity of Apple Health and Fitness.

| Section | At a glance | On tap |
|---|---|---|
| Recovery | A single Recovery Readiness result if E12 approves it, or a concise summary of the supported component comparisons and the unavailable reason | Qualified overnight vitals, contributing signals, reference periods and the score method if published |
| Sleep | Primary sleep duration for the selected wake date, with timing and coverage | Sleep stages, timeline and recent comparisons |
| Training | Recent load, prior reference and a compact trend preview | Interactive history with range, device and method controls, point details, a data table and contributing workouts |
| Activity | Move, Exercise and Stand progress with daily movement | Activity totals, trends and workout history |

The fuller Training chart plots the trailing seven-day observation beside its comparable weekly average from the prior 28 days. The date label identifies the last included workout day. When reached from Recovery, the chart opens on the last completed day used in that comparison. Volume, recorded effort and estimated effort each keep their own units. Show evidence gaps and partial weeks in the chart and its text equivalent. Support touch, keyboard and pointer inspection.

E14 adds a local evidence-backed summary first. An optional model can suggest a chart or explain a finding using approved aggregate evidence. The same local renderer supplies chart data and interaction. Each insight can carry the date and metric into the relevant view. The Overview, charts and component explanations work with AI disabled. [Dashboard and AI work packages](PROJECT_PLAN.md#vtl-e13--unified-dashboard-and-interactive-training-charts)

## Design tokens

| Role | Value |
|---|---|
| Canvas, sidebar and card | `#111615`, `#151b1a`, `#1b2422` |
| Selected surface and border | `#233b35`, `#344440` |
| Primary and muted text | `#eff5f1`, `#aebeba` |
| Action, selected text and focus ring | `#8be1ca` |
| Unavailable status | `#f4bf91` with an icon and text |
| Corners | 20 px panels and 8 px actions |
| Typography | System sans-serif with fluid page headings |
| Navigation and action targets | At least 44 × 44 CSS px |

Use the local card component for content groups. Keep the current page visible in the navigation and expose it with `aria-current`. Use text labels alongside icons. Brand geometry is CSS, icons come from the installed Lucide package, and fonts come from the operating system. Keep interface assets local and omit hosted fonts, external image URLs and telemetry.

## Layout

| Viewport | Navigation |
|---|---|
| Below 48 rem | Links wrap below the wordmark in document flow. |
| 48 to below 64 rem | Wordmark and links share a horizontal header. |
| 64 rem and above | Navigation moves into a 15 rem sidebar. |

The layout uses 16 px outer padding on narrow screens, 32 px from 40 rem, and 48 px within the desktop content area. The skip link appears on keyboard focus and moves focus to the main landmark.

## Local review

With FastAPI running as described in the [repository README](../README.md), run these PowerShell commands from the repository root and open `http://127.0.0.1:3000`.

```powershell
Set-Location apps/dashboard
npm ci
npm run dev
```

In the dashboard directory, build and test against a synthetic loopback service. Playwright starts its own production server. It covers the morning workflow in Chromium and exercises navigation, cardiovascular and sleep views on desktop Chromium and iPhone and iPad profiles in WebKit.

```powershell
npx playwright install chromium webkit
npm run build
npm run test:ui
```
