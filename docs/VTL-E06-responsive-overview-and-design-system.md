# VTL-E06 · Responsive overview and design system

## What you will see

Open VITALIQ after placing an export in the inbox. The first screen should answer two questions immediately. Which import am I looking at? How much of today does it cover? The proposed layout below uses illustrative labels. The graphite background, teal accents and accessible navigation are in the approved plan.

~~~text
VITALIQ     Overview    Data management
Morning overview
Last successful import     [date and time]
Data available through     [last observation date]
Latest attempt             [processing / complete / failed]
                           View import report
Today's coverage
[Available categories]     [Categories with gaps]
~~~

On desktop the status and coverage panels can sit side by side. On iPhone they can stack in reading order. Selecting the report opens the import detail. If a newer attempt fails, the overview still identifies the successful snapshot being displayed. A missing observation must read as missing, never as zero. Heart, sleep, activity and recovery cards arrive as their analytics epics land.

## How close is the final app to Apple Health and Fitness?

The roadmap shares the summary-to-detail experience and several metric families. It promises a narrower product. Importing the entire archive does not establish that every Apple category has a dashboard, that every feature has exportable inputs, or that Apple's calculations can be reproduced. The inspected archive contains 49 direct record types, plus workouts and activity summaries. A record type is not a screen or a feature. [Export inventory](DATA_DICTIONARY.md)

| What you want to see | Where the roadmap gets you |
|---|---|
| Heart, cardiovascular fitness and sleep | E07 and E08 add supported trends, sleep stages and nightly summaries, with source and coverage context. |
| Activity and workout history | E09 adds activity summaries and workout detail. Apple's Fitness summary also includes rings, trends, sessions and awards. Exact ring behavior, awards and coaching need individual coverage decisions. [Apple Fitness guide](https://support.apple.com/en-ie/guide/iphone/iph4c34a8a95/ios) |
| Every Health category | The plan has no acceptance test for browsing every category. For example, nutrition, hearing and medications have no dedicated epic. A category with no data for this owner still needs an explicit display decision. |
| Research-backed extra features | E10 covers training load and recovery, E11 covers trends and associations, E12 evaluates an explainable readiness score, E13 unifies the dashboard and charts, and E14 covers evidence-linked summaries. |

To make full coverage a deliverable, review a matrix with one row per Apple category or Fitness feature, its export inputs, the corresponding VITALIQ screen, and how to verify it. Distinguish data present in this export, supported data absent here, and features whose inputs are unavailable. This is a proposed roadmap addition.

The current plan requires versioned formulas, assumptions, limitations and confidence. That establishes transparency. For the requested research standard, each derived metric should also link its primary research, specify inputs and units, show one worked example, and identify any VITALIQ-specific adaptation. A paper supporting a component does not validate a combined score.

## Epic delivery and architecture

1. **T001** delivers the responsive shell and navigation across desktop, iPad and iPhone.
2. **T002** connects the overview and data-management views to the E05 read contracts.

~~~mermaid
flowchart LR
    A[Browser overview or import detail] --> B[Local Next.js UI server]
    B -->|Same-origin UI requests forwarded locally| C[FastAPI E05 read API]
    C --> D[(PostgreSQL import history and published observations)]
~~~

Private responses stay out of shared caches. Acceptance includes keyboard focus, contrast, touch targets, textual chart alternatives, three viewport sizes, and synthetic successful, partial, failed and empty imports. At review, start a new import and refresh on a narrow screen. The previous successful snapshot should remain readable, and the new attempt's status should be distinguishable from the age of the measurements.

E06 is recorded as locked pending explicit approval and merge of E05 and availability of its OpenAPI contracts and synthetic cases. [Approved roadmap](PROJECT_PLAN.md)
