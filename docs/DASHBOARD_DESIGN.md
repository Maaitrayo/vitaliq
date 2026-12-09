# Dashboard shell

## Routes

| Route | Purpose |
|---|---|
| `/` | Morning overview with daily sample availability, the latest import attempt and the last successful report. Use `?date=YYYY-MM-DD` to reopen a selected day. |
| `/data-management` | Local service readiness and paginated import history. Check again refreshes the current history page. |
| `/data-management/imports/[runId]` | Staged category counts, promotion results and sanitized validation issues for a run. |

The Next.js server calls FastAPI at `127.0.0.1:8000` using `/ready`, `/imports`, `/imports/{runId}` and `/api/v1/overview`. Set `VITALIQ_API_PORT` in the dashboard process environment if FastAPI uses a different loopback port. Readiness, history and coverage requests each have a five-second timeout. Report details have a 15-second timeout to allow for the API’s staged-count query. The dashboard requests data on demand with `no-store` and sends private, non-cacheable responses.

## Morning workflow

1. Place the expanded export in the inbox and run the local import workflow in the [import walkthrough](IMPORT_WALKTHROUGH.md).
2. Open **Overview**. **Latest attempt** shows processing, staged and awaiting publication, published, or failed. **Last successful import** shows when the last publication finished and links to its report. That link stays available while a newer run processes or fails.
3. Overview starts with today’s coverage. To see earlier published data, choose a **Coverage date** and select **View date**. **Refresh overview** reloads the selected date and the latest import status. Open **Data Management** to browse older runs and review staged counts, promotion results and validation issues.

**Stale** means the last successful publication finished before today in the laptop’s time zone. The coverage card lists published sample counts for heart rate, sleep and steps on the selected local date. It groups observations by their local start date and counts samples across sources. **No observations** means there are no samples for that metric on the selected date. **Coverage is unavailable** means the API could not supply the coverage result. The selected date filters coverage. Latest attempt and publication freshness continue to reflect current import status.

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

In the dashboard directory, build and test against a synthetic loopback service. Playwright starts its own production server. It covers the morning workflow in Chromium and exercises the shell on desktop Chromium and iPhone and iPad profiles in WebKit.

```powershell
npx playwright install chromium webkit
npm run build
npm run test:ui
```
