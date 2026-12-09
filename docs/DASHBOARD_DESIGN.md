# Dashboard shell

## Routes

| Route | Purpose |
|---|---|
| `/` | Overview and entry point to Data management. |
| `/data-management` | Local data service readiness. The page shows loading, ready or unavailable and supports an explicit recheck. |

The Next.js server calls FastAPI at `127.0.0.1:8000/ready`. Set `VITALIQ_API_PORT` in the dashboard process environment if FastAPI uses a different loopback port. Each check has a five-second timeout. The dashboard fetches readiness on demand with `no-store` and sends a private, non-cacheable page response.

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

In the dashboard directory, build and test against a synthetic loopback service. Playwright starts its own production server and exercises desktop Chromium and iPhone and iPad profiles in WebKit.

```powershell
npx playwright install chromium webkit
npm run build
npm run test:ui
```
