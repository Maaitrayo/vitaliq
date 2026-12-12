# VITALIQ data dictionary

## Observation normalization · VTL-E04-T001

Normalization consumes staged records and their direct sync metadata. Each record position yields either a source, observation and revision candidate or a rejection code. Workout-linked candidates retain their staged parent position for promotion. Staged XML attributes remain the source for original metadata.

- **Measurements** — The explicit type/unit allowlist in `backend/app/ingestion/normalization.py` follows the inventory below. Lengths in `cm` and `km` convert to meters. Oxygen saturation, body fat, walking asymmetry and walking steadiness use the fractional input range 0–1 and convert to percentage points. Walking double support is excluded pending confirmation of its XML scale. Categories keep their original token with a null canonical unit. Missing values are rejected and numeric zero remains zero. Canonical numbers use exact decimal strings in revision `details`, alongside the original revision value and unit. [Apple Walking Steadiness](https://developer.apple.com/documentation/healthkit/hkquantitytypeidentifier/applewalkingsteadiness?language=objc) · [Apple Health XML percentage examples](https://mwproducts.biz/en/2026/10/13/healthkit-data-csv/)
- **Source and time** — Versioned SHA-256 keys identify sources by export source name and optional device. The source key omits the hexadecimal object address at the start of Apple's `HKDevice` description and includes the remaining device fields. Observations, workouts and summaries use the same rule. The source row retains the first imported description, and staging retains each original description. Source software version is revision provenance. Start, end and optional creation times use UTC and preserve the independently supplied minute offsets, including across DST.
- **Identity and revisions** — A usable sync pair has a nonblank identifier and a positive signed-64-bit integer version. The identity uses the source, metric and sync identifier. Otherwise the fingerprint uses source, metric, UTC interval and canonical measurement. Candidates are grouped by identity and staged workout context. Equivalent numeric spellings share a content key. Different values at the same time receive different fallback identities. [Apple HealthKit sync keys](https://developer.apple.com/documentation/healthkit/hkmetadatakeysyncidentifier)
- **Quarantine** — Missing sources or values, unsupported types or units, invalid numbers or percentages, malformed timestamps and reversed intervals each have a stable reason code. Contradictory sync metadata rejects the affected record. Conflicting content under one sync version rejects that version. Inconsistent intervals under a sync identity reject that group because the observation stores a single interval. Fallback identities with inconsistent revision provenance are reported as ambiguous fingerprints. Counts can be derived from the rejection codes while raw data remains in staging.
- **Promotion boundary** — The run-wide normalization helper is used for synthetic checks. The promotion entry point normalizes record batches and compares identities in PostgreSQL temporary tables.

## Atomic promotion · VTL-E04-T002

`--promote-run RUN_ID` accepts a successfully staged run. A database-wide advisory lock serializes promotion. A committed `promotion_attempt` identifies the work before publication begins. Snapshot writes, run membership and the success report commit together. The source XML and staged rows remain available throughout.

| Report field | Meaning |
|---|---|
| `staged` | Staged records, including nested records, plus workouts and activity summaries. Child metadata and workout detail rows contribute to their parent. |
| `accepted` | Positions that wrote a new observation revision, workout, workout detail, or summary. |
| `duplicates` | Valid positions whose content already exists or was written by another position in this run. Includes positions whose only change was establishing a workout link. |
| `rejected` | Positions skipped for a reason in `reasons`. The three counts above sum to `staged`. |
| `linked` | Non-rejected observation positions associated with a workout. This overlaps the accepted and duplicate counts. |
| `new_links` | Previously published stand-alone observations attached to a workout while retaining their IDs and lineage. |
| `new_observations`, `new_revisions` | New logical samples and additional versions of logical samples, respectively. |

- **Identity and coverage** — Equivalent normalized records share one revision, and every successful run retains membership for its accepted and duplicate observations, workouts and summaries. Valid sync versions remain queryable. Workout children retain staged order within their kind and keep their nested details. Promotion preserves published rows absent from later exports.
- **Workout links** — Effort copies match on source, observation identity and normalized revision content. A unique workout match reuses the observation and its revision. `ambiguous_effort_link` indicates multiple possible links or a conflict with a previously published identity. An observation without a verified link keeps its stand-alone context.
- **Rejections** — T001 measurement and identity reasons carry through, including conflicts with published revisions. `missing_activity_type`, `invalid_summary_date` and `rejected_workout_parent` identify invalid context. `conflicting_workout`, `conflicting_workout_child` and `conflicting_activity_summary` preserve the published values when those unversioned entities disagree. Review the staged evidence to resolve those cases.
- **Recovery** — `run_not_staged` means the run is missing or staging failed. Stage the export successfully first. `promotion_failed` means the publication transaction rolled back and the attempt can be retried. A process or connection loss can leave a running attempt. The next promotion marks it `interrupted` under the advisory lock. A successfully promoted run returns its original report on replay, with `reused: true`.

## Streaming and staging contract · VTL-E03-T002

- `import_file` identifies the validated XML by complete SHA-256. A PostgreSQL advisory lock keyed from that hash serializes attempts for the same bytes. A prior successful run for those bytes is reused.
- `import_run` records the attempt before staging starts. The staging transaction commits the rows and marks success together. Failure rolls back the staged rows and records a safe error code. After a hard interruption, the next run for that hash marks an abandoned running attempt failed while holding the lock.
- `staged_element` stores recognized XML attributes with a run ID, parse position and optional parent position in that run. Direct records, workouts and activity summaries have no parent. Supported nested workout, record metadata, zone and beat elements retain their hierarchy. The reader skips profile, clinical, route and unsupported subtrees, and opens only the primary XML.
- The reader submits batches of up to 1,000 elements, clears processed XML, and verifies the staged stream against the original hash. Entity declarations are rejected and external DTD loading and network access are disabled.
- CLI failure codes are `invalid_database_settings`, `schema_revision_mismatch`, `database_unavailable`, `invalid_xml`, `input_unavailable_or_changed`, and `staging_failed`. An interrupted attempt records `interrupted`. Output contains aggregate counts and status only.

The December 8 full-export benchmark used a disposable schema in the local test database. The run staged 1,283,178 direct records, 1,346 workouts and 777 activity summaries, matching S01. Intake took **283.92 s** and peaked at **97,366,016 bytes (92.9 MiB)** of importer working set, below the 1 GiB target. The staging relation and its indexes grew by **876,740,608 bytes (836.1 MiB)**. This disk measurement is for the staging relation. WAL and PostgreSQL process memory were outside the measurement.

## Expanded XML input contract · VTL-E03-T001-S02

The inspector opens only a regular, nonempty `export.xml` directly inside the selected export folder. The folder must resolve beneath `data/inbox/apple-health/`, and the primary XML path must resolve to that file. The provisional ceiling is **2 GiB (2,147,483,648 bytes)**. Revisit it after the T002 benchmark or measured export growth.

The reader checks file identity, size and modification time before and after reading. The inspector also compares SHA-256 across the scan. The December 5 and December 8 exports passed these checks and reproduced all S01 counts.

## Expanded export comparison · VTL-E03-T001-S01 · 2026-12-08

The developer ran the local, read-only inspector on the primary XML in both dated export folders. Both scans reached the end of the XML, and each file's size and SHA-256 matched its own pre-scan values. December 5 matched all four recorded baseline counts.

| Metric | December 5 | December 8 | Difference |
|---|---:|---:|---:|
| Primary XML size (bytes) | 601,666,490 | 607,847,280 | +6,180,790 |
| Direct records | 1,269,736 | 1,283,178 | +13,442 |
| Distinct direct record types | 49 | 49 | 0 |
| Workouts | 1,342 | 1,346 | +4 |
| Activity summaries | 774 | 777 | +3 |

These are differences in export totals. Record-level additions, revisions and overlap remain to be measured.

## Inspection baseline · 2026-12-05

The December 5 expanded export is now in the ignored directory `data/inbox/apple-health/apple_health_export_051226/`. A local, read-only, event-based pass reached the closing element of `export.xml`. Counts below describe the file structure. They contain no personal measurements, source names, device identifiers, exact dates, routes or profile fields.

| Artifact | Observed footprint | Use |
|---|---:|---|
| export.xml | 601,666,490 bytes | Primary inventory and future importer input |
| export_cda.xml | 366,841,120 bytes | Alternative representation, excluded from ingestion to avoid double counting |
| electrocardiograms | 106 CSV files | Presence only. Waveforms outside initial scope |
| workout-routes | 419 GPX files | Presence only. Coordinates outside initial scope |
| Total expanded tree | 527 files, 1,100,058,220 bytes | Historical expanded export inventory |

### XML hierarchy and coverage

- `HealthData` contains an export descriptor, a profile element, **1,269,736** direct `Record` elements across **49** types, **1,342** workouts across **19** activity types, and **774** daily activity summaries.
- Workouts contain 1,697 child records (365 estimated and 1,332 workout effort scores), 4,937 statistics, 3,450 events, 419 route references and 1,260 zone groups with 6,300 zones. Keep child associations. Adding child efforts to stand-alone totals could count the same observation twice.
- The record subtree contains 5,708 HRV metadata lists with 276,470 instantaneous beat entries. These are contextual samples. Raw optical sensor streams and Apple's complete estimation algorithms cannot be reconstructed from them.
- Record and workout intervals span **778 calendar days** inclusively. One numeric UTC offset was observed. The table counts distinct local **start dates** per type. Neither measure establishes continuous wear, sleep opportunities or completeness.
- Seven distinct source labels across records and workouts including workout child records. Device descriptors identify Watch and iPhone families, other descriptors and 195,903 elements without a descriptor. Names, free text, device identifiers and source versions stay private. Missing device metadata alone does not invalidate an observation.
- Record attributes include type, unit, value, start/end/creation timestamps, source name/version and optional device. Observed metadata keys include `HKWasUserEntered`, `HKTimeZone`, sync identifier/version, indoor-workout flag and average METs. Their presence varies. Never log values or assume a sync ID exists.
- The structural pass found no empty record values, absent start/end or source names, or backwards intervals in the common offset. Physiological plausibility, source overlap, exact duplicate counts, unit scaling and measurement accuracy remain unverified.

### Observed top-level records

The prefix column expands as Q = `HKQuantityTypeIdentifier`, C = `HKCategoryTypeIdentifier`, D = `HKDataType`. Concatenate it with the suffix for the exact XML identifier. “Category” indicates the absence of a unit attribute. Counts exclude workout children.

| Prefix | Identifier suffix | Export unit | Records | Days represented |
|---|---|---|---:|---:|
| C | AppleStandHour | category | 11,577 | 722 |
| C | AudioExposureEvent | category | 478 | 233 |
| C | LowHeartRateEvent | category | 1 | 1 |
| C | MindfulSession | category | 25 | 15 |
| C | SleepAnalysis | category | 17,359 | 501 |
| D | SleepDurationGoal | hr | 1 | 1 |
| Q | ActiveEnergyBurned | kcal | 228,268 | 773 |
| Q | AppleExerciseTime | min | 39,423 | 719 |
| Q | AppleSleepingBreathingDisturbances | count | 143 | 135 |
| Q | AppleSleepingWristTemperature | degC | 467 | 423 |
| Q | AppleStandTime | min | 24,366 | 718 |
| Q | AppleWalkingSteadiness | % | 111 | 111 |
| Q | BasalEnergyBurned | kcal | 217,808 | 773 |
| Q | BodyFatPercentage | % | 121 | 73 |
| Q | BodyMass | kg | 120 | 73 |
| Q | BodyMassIndex | count | 123 | 73 |
| Q | DistanceCycling | km | 18,865 | 160 |
| Q | DistanceSwimming | m | 71 | 70 |
| Q | DistanceWalkingRunning | km | 79,939 | 778 |
| Q | EnvironmentalAudioExposure | dBASPL | 25,274 | 722 |
| Q | EstimatedWorkoutEffortScore | appleEffortScore | 394 | 256 |
| Q | FlightsClimbed | count | 4,893 | 765 |
| Q | HeadphoneAudioExposure | dBASPL | 6,387 | 354 |
| Q | HeartRate | count/min | 273,459 | 720 |
| Q | HeartRateRecoveryOneMinute | count/min | 142 | 113 |
| Q | HeartRateVariabilitySDNN | ms | 5,708 | 708 |
| Q | Height | cm | 1 | 1 |
| Q | LeanBodyMass | kg | 123 | 73 |
| Q | OxygenSaturation | % | 9,590 | 705 |
| Q | PhysicalEffort | kcal/hr·kg | 140,827 | 728 |
| Q | RespiratoryRate | count/min | 20,734 | 567 |
| Q | RestingHeartRate | count/min | 691 | 686 |
| Q | RunningGroundContactTime | ms | 3,317 | 71 |
| Q | RunningPower | W | 8,821 | 71 |
| Q | RunningSpeed | km/hr | 8,795 | 71 |
| Q | RunningStrideLength | m | 2,558 | 69 |
| Q | RunningVerticalOscillation | cm | 3,411 | 71 |
| Q | SixMinuteWalkTestDistance | m | 61 | 61 |
| Q | StairAscentSpeed | m/s | 2,024 | 493 |
| Q | StairDescentSpeed | m/s | 2,875 | 598 |
| Q | StepCount | count | 61,772 | 778 |
| Q | TimeInDaylight | min | 4,543 | 329 |
| Q | VO2Max | mL/min·kg | 264 | 184 |
| Q | WalkingAsymmetryPercentage | % | 6,022 | 603 |
| Q | WalkingDoubleSupportPercentage | % | 11,338 | 720 |
| Q | WalkingHeartRateAverage | count/min | 607 | 602 |
| Q | WalkingSpeed | km/hr | 12,254 | 731 |
| Q | WalkingStepLength | cm | 12,253 | 731 |
| Q | WorkoutEffortScore | appleEffortScore | 1,332 | 480 |

### Interpretation and proposed database mapping

| Data class | Source semantics | Proposed mapping and calculation rule |
|---|---|---|
| Sampled observations | Heart rate, respiratory rate, wrist temperature and oxygen saturation are exported device measurements or estimates | `observation` with original type/unit/value, UTC instants and input offsets. Define canonical units by type. Validate percentage representation for each type before converting |
| Accumulations | Steps, distance, active/basal energy and exercise/stand time cover intervals | Preserve source and duration. Derive daily totals after resolving overlapping sources. Stand-hour classifications and stand minutes are distinct |
| Apple estimates and summaries | Resting HR, walking HR average, one-minute recovery, SDNN, fitness, steadiness and workout effort already embody upstream calculations | Tag provenance and aggregation method. Separate user-supplied effort from device estimates when metadata supports the distinction. Running speed exists, a dedicated running HR average type was not found |
| Sleep classifications | Awake, Core, Deep, REM, unspecified asleep | Store categorical intervals. Compute asleep duration from union of asleep intervals. Count unknown stages separately. In-bed classification absent, so whole-night time in bed and conventional sleep efficiency are unavailable from this inventory |
| Workouts and children | Type, interval, source and duration/unit. Statistics can have sum, average, minimum or maximum. Events include date/type and optional duration. Zone groups carry source/type/unit | `workout`, child statistic/event/zone and observation association. Treat available zone time and effort as conditional inputs. No interpolation across gaps or inference of personal HR zones from age |
| Daily ring summaries | Date components, move/active energy, exercise, stand and goal fields | `activity_summary` keyed by local date and source context where available. Reconcile independently of interval-derived totals |
| Source and metadata | Display labels can contain personal identifiers | Restricted source table with local surrogate IDs. Keep only interpretation/identity metadata that the importer needs. Preserve original input locally for replay |
| Ingestion lineage | File, import attempt, object identity and validation findings | `import_run`, per-run membership and issue counters. Keep conflicting source evidence and version revisions. Report only aggregate issue codes |
| VITALIQ-derived metrics | Daily/weekly totals, prior personal baseline, readiness signals, load estimates and paired trends | Derive from accepted rows with method version, timezone, observation window, coverage, units and reason for absence. Document formula/limits before publication |

Use offset-aware instants for joins and preserve source-local date semantics for summaries and sleep nights. An offset does not identify an IANA time zone. Distinguish a measured zero, an unsupported metric, a missing interval and a metric suppressed for inadequate coverage. Exact timestamps, GPS paths, ECG data, source labels and profile fields belong outside Git and external AI payloads.

## Daily heart series and baselines · VTL-E07-T001

Use one latest published canonical value per logical observation. Assign each observation to the day of its start time in the selected IANA time zone, matching the overview's date convention. Calculate a series for each stored source ID. Overlapping devices contribute to their own series. Each daily bucket reports the number of observations used, which describes sample support and can vary with wear time and sampling frequency.

| Metric | Canonical unit | Daily calculation per source |
|---|---|---|
| Sampled heart rate | `count/min` | Arithmetic mean of samples. Each sample has equal weight. |
| Resting heart rate | `count/min` | Median of Apple's reported resting summaries. |
| Walking heart rate average | `count/min` | Median of Apple's reported walking summaries. |
| Heart rate variability (SDNN) | `ms` | Median of reported SDNN values for each local clock hour. Each hour has its own daily series and comparison history. |
| VO₂ max | `mL/min·kg` | Median of reported fitness estimates. Days without an estimate remain missing. |

For day D, the reference interval is `[D − 28 calendar days, D)` in the selected zone. Supply that lookback before the first requested day. Include one daily aggregate per observed day for the same metric, source and, for SDNN, local hour. Repeated clock hours during a daylight-saving transition share a bucket. Missing hours have no aggregate. Same-hour matching controls for clock time. Activity, posture and measurement conditions can still differ.

With at least seven observed prior days, the baseline center is the median of those daily aggregates. The median absolute deviation (MAD) is `median(|prior aggregate − center|)`. The standardized deviation is `(today − center) / (1.4826 × MAD)`. A zero MAD preserves the baseline median and leaves the deviation unavailable. With fewer than seven days, report the prior-day count and leave the baseline and deviation unavailable.

For a source and hour seen during the requested range or lookback, emit every requested day and return a null value with a sample count of zero on a missing day. A previously observed series can have a baseline on a missing day. A metric with no observations in the requested range or lookback has no series. A measured zero remains a value.

Workout zone groups retain their recorded attributes, units, boundaries and workout or activity scope. Sparse samples leave time in zone undetermined. Any later duration calculation requires recorded definitions and supported interval coverage.

### Cardiovascular report · VTL-E07-T002

`GET /api/v1/heart` accepts an inclusive start date, an exclusive end date and `timezone=Asia/Kolkata`. Its response includes the requested dates and canonical units. Daily series read the latest published revision of each observation in one PostgreSQL snapshot. Source IDs stay separate and the API omits stored source names. The dashboard requests 28 days ending on the selected date. Each daily point has its own prior-only reference period, with the first day requiring up to 28 additional days of source observations.

Workout coverage includes workouts whose start falls in the reporting window. An explicit heart rate zone group must have a `count/min` unit and contiguous, ordered boundaries. The first zone can omit its lower bound and the last zone can omit its upper bound. Published durations use seconds, converted from recorded seconds or minutes. The total must be positive and within the recorded scope duration and workout elapsed time. A supported group can cover only part of its scope. Uncovered time has no zone assignment. Unsupported definitions or coverage carry a reason and omit durations. Separate groups keep their workout or activity scope and remain independent.

Running heart rate is the mean of explicitly linked published heart rate samples, grouped by source. A sample must start inside the run and the report period, and end within the run. The count describes the linked samples used. This result depends on the source export preserving workout associations.

## Sleep interval reconciliation · VTL-E08-T001

The calculation accepts the latest published SleepAnalysis intervals as start instant, end instant, source ID and canonical category. Supply complete episodes and any enclosing in-bed windows before filtering the results by wake date. Each interval is start-inclusive and end-exclusive. Elapsed durations use UTC, including both occurrences of a repeated local hour. The selected IANA reporting zone determines local times and wake dates.

**Overlaps.** The timeline assigns one state to each span and retains contributing source IDs. An explicit source order ranks sources with an awake or asleep classification ahead of unlisted sources. With equally ranked evidence, Core, Deep and REM refine unspecified asleep, including legacy `Asleep`. Conflicting named stages count once toward time asleep and have their own stage-conflict total. An equally ranked awake/asleep conflict has its own duration and contributes to neither total. The timeline flags disagreements across all recognized awake/asleep evidence, including sources resolved by priority. Unknown labels, in-bed-only evidence and spans without observations have separate states when no awake or asleep classification applies.

**Episodes.** Confirmed asleep spans separated by at most 90 elapsed minutes form one episode. Duration breakdowns cover first confirmed sleep to final confirmed wake and include any awake, unknown, disputed or uncovered spans between them. The timeline retains evidence outside that range. An episode wholly within 09:00–18:00 on one local date is a nap. Of the overnight episodes with the same wake date, the one with the most elapsed time asleep is the primary night, with earlier onset breaking a tie. Other overnight episodes remain available separately. Missing dates have no episode. The local time window is a heuristic for conventional schedules, so daytime main sleep and split schedules can be classified differently from the owner's intent.

**In-bed time and efficiency.** One continuous span of explicit in-bed records must cover the full episode and contain its confirmed sleep exclusively. Its elapsed duration is the denominator. Efficiency is time asleep divided by that duration, available only when resolved asleep or awake classifications cover the entire denominator, including time before onset and after wake within that span. The calculation distinguishes missing in-bed evidence, a window shared by multiple episodes and incomplete sleep/wake coverage. The inspected export inventory contains no in-bed classification.

### Nightly and longitudinal sleep report · VTL-E08-T002

`GET /api/v1/sleep` uses an inclusive wake-date start, an exclusive end and `timezone=Asia/Kolkata`. The report reads the latest published SleepAnalysis revisions with equal source priority, reconciles episodes before filtering on wake date, and returns every requested day. Missing primary nights have a null primary episode. Naps and secondary overnight episodes remain separate. The optional `detail_date` adds the selected primary night's timeline, with state and conflict flags. Time totals use elapsed seconds. Onset and wake times indicate the first and last boundaries of confirmed sleep evidence. Recorded awake time covers classified awake intervals inside those boundaries. Stage totals may include unspecified or conflicting stages, and gaps stay visible as separate states.

**Timing variation.** For each date, use the seven calendar wake dates ending on that date. Take the population standard deviation of observed primary-night onset and wake clock times, each expressed in seconds relative to local midnight on its wake date. This puts a 23:00 onset before midnight and a 01:00 onset after midnight two hours apart. At least three observed primary nights are required. The report includes their count. Timing variation reflects the available episode boundaries and can be sensitive to wear gaps.

**Observed sleep shortfall.** An optional owner-set whole-minute target is read from `VITALIQ_SLEEP_TARGET_MINUTES` in the FastAPI process environment. The allowed configuration range is 1 to 1440 minutes. A qualifying night has resolved asleep or awake coverage from observed onset through wake. Unspecified stages still count toward asleep duration. Sum the positive differences between the target and qualifying nights' elapsed asleep time over the same seven-date window. The estimate is bounded by the target times the number of qualifying nights. It carries that count and is unavailable with no target or no qualifying nights. Missing nights, naps and secondary episodes contribute no shortfall. The estimate measures a difference from the chosen target.

## Daily activity reconciliation · VTL-E09-T001

`reconcile_activity` takes latest canonical observations that overlap the requested window, source device descriptors and imported ring summaries. It returns each date from the inclusive start through the exclusive end in the selected IANA time zone. Records use their UTC instants. Ring summaries keep their imported date components.

| Measure | Unit | Source priority | Ring field |
|---|---|---|---|
| Steps | count | Watch, iPhone, other or unidentified | — |
| Walking and running distance | m | Watch, iPhone, other or unidentified | — |
| Active energy | kcal | Watch, iPhone, other or unidentified | `activeEnergyBurned` with unit `kcal` |
| Basal energy | kcal | Watch, iPhone, other or unidentified | — |
| Exercise time | min | Watch, iPhone, other or unidentified | `appleExerciseTime` |
| Stand time | min | Watch, iPhone, other or unidentified | — |
| Hours classified as stood | h | Watch, iPhone, other or unidentified | `appleStandHours` |

**Quantities.** Resolve each metric independently. Device hardware descriptors identify Watch and iPhone. Each unclassified source remains eligible. Visit higher-priority intervals first. For equal priority, visit the shortest record first, then order by source ID, start instant and value. Accept the whole interval if it is disjoint from those already accepted. A record fully covered by accepted intervals contributes no additional value. If an overlap leaves an uncovered portion, omit the record and mark `partial_overlap`. Mark `conflicting_overlap` when same-priority overlapping intervals differ in boundaries or value. Omit records that span local midnight and mark `cross_midnight` on each affected date. An interval ending exactly at midnight belongs to the preceding day. These rules can undercount activity when a discarded record has an unmeasurable contribution.

**Stand-hour classifications.** Resolve Stood and Idle by the local hour of each record's start, with repeated clock hours distinguished when daylight saving time ends. A confirmed Stood hour contributes one, and Idle contributes zero. Resolve disagreements by source priority, with Idle prevailing at equal priority. Mark disagreements with `conflicting_stand_hour`. Stand minutes remain a separate quantity.

**Coverage.** Each result includes the accepted record count for quantities or classified hour count for standing. Quantities also report the elapsed duration of accepted intervals. `partial_day` marks accepted coverage shorter than the reporting day. A day without accepted evidence has a null value and `no_accepted_observations`. A measured zero remains zero. When quantities have no accepted interval, zero-valued point records can report zero with no observed duration. Positive point values carry `zero_duration` and contribute no value. Invalid quantities or unrecognized stand categories carry `invalid_observation_value`.

**Ring checks.** Compare the interval-derived value with the matching local date and field. Report the interval value minus the ring value, with exact decimal equality classified as agreement. The comparison can run on partial days, so coverage flags still apply. Duplicate agreeing ring values collapse to one. Conflicting values are retained and suppress the difference. Missing values, invalid numeric fields and missing or unsupported active-energy units each carry a reason. Ring checks leave the interval totals intact. Goals and move time do not enter the comparison.

### Activity and workout reports · VTL-E09-T002

`GET /api/v1/activity?date=YYYY-MM-DD` returns the selected date, daily values and flags, ring comparisons, and the number of workouts that start on that date in `Asia/Kolkata`. Use `scope=periods` to include week-to-date from Monday and month-to-date from the first. Both include the selected date. Periods sum the daily reconciled values by measure, including accepted values on partial days. If no day has a value, the total is null. Each measure includes the number of days with a value and the number with any coverage flag, including missing days. A record that starts before the selected window and overlaps it is included when calculating flags.

`GET /api/v1/workouts` accepts an inclusive `start_date`, exclusive `end_date`, and `timezone=Asia/Kolkata`. Windows span at most 31 days. History sorts by descending start time and ID. The default page size is 20, with an upper limit of 100. Pass both returned cursor fields as `after_start_at` and `after_id` for the next page. The Activity page requests the selected month through the selected date. Both endpoints accept `source=all|watch|iphone|other`. This selects workouts by their recording device hardware and applies to session counts and history. Movement totals continue to use the reconciliation policy above. Workout records with unknown hardware use `other`.

Each workout reports the stored activity type, UTC start and end instants, recording device family, recorded duration with its explicit unit, and elapsed seconds calculated from the endpoints. Workout statistics retain their recorded units and available sum, average, minimum, and maximum. Statistics nested under a workout activity carry its one-based stored position. Effort comes from the latest published observations linked to that workout. Equal scores of the same recorded or estimated kind appear together with their contributing device families. Workout statistics and effort can be empty. Session details expose no raw source names or device descriptors. Both APIs use `Cache-Control: no-store`.

#### Activity rings and trends · VTL-E09-T002-S02

Activity's goal rings use the imported summaries for the selected date. Move uses `activeEnergyBurned` and `activeEnergyBurnedGoal` in kcal, Exercise uses `appleExerciseTime` and `appleExerciseTimeGoal` in minutes, and Stand uses `appleStandHours` and `appleStandHoursGoal` in hours. Each field is usable when the valid imported values agree. Goals must be positive and totals can be zero. Missing, invalid or conflicting fields are unavailable. The ring fills at 100% and keeps the measured total visible when it exceeds the goal.

`scope=periods` supplies the selected date's goals and one trend point per month-to-date calendar day, including the selected date. Steps and exercise use reconciled daily values, so missing observations appear as gaps and measured zeros stay zero. Workout counts include all published sessions that start on that date and match the selected device filter. The filter does not affect movement totals or imported rings.

## Training load · VTL-E10-T001

`GET /api/v1/activity?date=YYYY-MM-DD&scope=periods` returns `training_load` with method version `workout-load-v1`. Workouts are assigned by their start date in `Asia/Kolkata` and use the Activity recording-device filter. The recent window includes the selected date and six preceding local days. The reference uses the preceding four disjoint seven-day blocks. The response dates use inclusive starts and an exclusive end.

| Method | Calculation and units |
|---|---|
| Workout volume | Sum recorded workout duration in minutes. Convert supported seconds or minutes and omit missing, invalid, or greater-than-elapsed durations. The calculation uses the export's duration through pauses and has no elapsed-time fallback. |
| Recorded effort load | For each workout with positive recorded duration, multiply minutes by its single distinct published, linked `WorkoutEffortScore`. Sum in score × minutes. |
| Estimated effort load | Apply the same calculation separately to published, linked `EstimatedWorkoutEffortScore`. |
| Recorded heart-rate zone exposure | Sum recorded minutes per band with identical ordered bounds in bpm. Each included workout has one unambiguous workout-level heart-rate zone group that passes the Heart report's definition and duration checks. Nested or conflicting groups are omitted. Uncovered workout time has no zone assignment. |

Equal linked scores for a workout and effort kind contribute once, with all supporting device families. Conflicting scores of that kind and unlinked scores contribute no load. Device families identify the workout recorder for volume and zone exposure and the linked score sources for effort. The workout count describes stored sessions and can include separate records from different devices.

Each method reports observed totals, contributing sessions, distinct workout days, device families and weeks with evidence. The period workout counts give the coverage denominator. For each zone definition, compare summed band minutes with all usable recorded workout minutes in the same window. A window with no usable evidence has an empty totals array. An observed zero is reported as zero.

The prior weekly average is the observed reference total divided by four when every reference week has usable evidence for that method or zone definition. With a gap, the observed totals are still shown and the average is withheld. Even when all four weeks contribute, missed sessions and changes in effort or zone coverage can change the comparison. The report describes observed training and contains no outcome evidence for assessing overtraining.

## Recovery indicators · VTL-E10-T002

Overview shows component comparisons for the selected date in `Asia/Kolkata`. `/api/v1/heart` and `/api/v1/sleep` return `recovery` for the last date in their requested windows. `/api/v1/activity?date=YYYY-MM-DD&include_recovery=true` adds the recent training comparison. Each response carries inclusive window starts and exclusive ends. The start of the current window is also the end of its reference window.

| Component | Current evidence and reference |
|---|---|
| HRV (SDNN) | Daily median in ms for the same source and local clock hour. Compare each group with its prior 28-day median using at least seven observed days. |
| Resting heart rate | Daily median of the published Apple summaries in bpm for the same source, with the same 28-day and seven-observed-day rule. |
| Primary sleep duration | Asleep minutes from the primary episode on the selected wake date, compared with the median of at least seven usable primary episodes from the preceding 28 wake dates. Omit episodes with unobserved intervals or unresolved sleep/wake states. Stage disagreements with confirmed sleep still count toward duration. |
| Recent training | Seven completed local days through the day before the selection, compared with the prior four-week average. Prefer published recorded effort, then estimated effort, then workout minutes labeled as volume. Require a single compatible method with usable evidence for every stored workout in both windows and at least one qualifying workout in each prior week. The Activity link opens the last completed day so its period windows match. |

Directions are below, above, or equal to the reference, using the reported values before display rounding. For heart and sleep, a zero median absolute deviation leaves the direction unavailable and retains the observed value and baseline. Evidence labels describe rule coverage. **Sufficient** means the reference qualifies, **limited** means a coverage or spread requirement failed, and **unavailable** means no current observations. Use the observation and reference counts to interpret each comparison. The labels describe data coverage and descriptive departures from personal history.

The Overview response contains component evidence only. The synthetic candidate and the rationale for withholding a combined score are recorded in [VTL-ADR-013](DECISIONS.md#synthetic-composite-evaluation-for-vtl-adr-013).

## PostgreSQL storage contract · VTL-E02-T001

Alembic revision `2a412d4bfa46` establishes the following contract on PostgreSQL 15 or later. Each table has a generated integer primary key. Fields are required unless described as optional.

| Table | Fields and identity |
|---|---|
| `source` | Unique `identity_key`, source name and optional device descriptor. The importer supplies a stable key for the source/device identity. A missing descriptor is allowed. Source version is stored with the observation revision. |
| `import_file` | Unique lowercase SHA-256 of exact file bytes and nonnegative byte size. Repeat imports reference the same file row. |
| `import_run` | File foreign key, start timestamp, status and JSON issue counts. Each attempt has its own row. Running attempts have no finish timestamp. Succeeded and failed attempts require a finish at or after the start. |
| `workout` | Source foreign key and source-scoped identity key, activity type, interval and original offsets. Duration text and duration unit are optional. Activity type and start time are indexed together. |
| `workout_child` | Workout foreign key, kind, position within the kind and JSON details. The tuple is unique. Use for statistics, events, zones and route references. Preserve available source fields and their units in the details. |
| `observation` | Source foreign key, optional workout foreign key, logical identity key, original metric type, interval and original offsets. Identity is unique per source and workout context, including the stand-alone context. A nested effort can have its own source and points to its containing workout. Metric type and start time are indexed together. |
| `observation_revision` | Observation foreign key, positive revision number, content key, raw value text, optional original unit, optional creation timestamp and offset, optional source version and JSON details. Revision number and content key are independently unique per observation. Replays reuse the same content; revisions keep earlier values and metadata available. |
| `activity_summary` | Source-local date, optional source foreign key and JSON measures with their export units. There is at most one row per date and source context, including a date without source information. |
| `import_run_member` | Import run foreign key and exactly one foreign key to an observation revision, workout or activity summary. Each member appears at most once per run. Workout child rows trace back through their workout. |

Interval timestamps use `TIMESTAMPTZ` for instants and signed minute fields for the original endpoint offsets. An interval can have equal endpoints. Raw measurement text preserves categoricals and numeric precision. The importer will define deterministic encodings for the source, logical identity and revision content keys. It must use matching keys across attempts and keep ambiguous or conflicting evidence separate. The baseline versions observation payloads. Workout and summary rows have no revision history.

From the repository root, render the upgrade for review with `python -m alembic -c backend/alembic.ini upgrade head --sql`. Online Alembic commands use the repository's ignored `.env` and give process environment variables precedence. The file uses plain `KEY=value` entries. The integration test uses `VITALIQ_TEST_DATABASE` (default `vitaliq_test`) and rolls back a randomly named schema and its contents after replay. Run it with `python -m pytest -q tests/test_storage_contract.py`.

For a failed online migration, inspect `python -m alembic -c backend/alembic.ini current` after PostgreSQL rolls back the failed transaction. Diagnose the failure before retrying. Downgrading the baseline drops its tables and data. Use downgrade for disposable replay, and use an independently verified backup for recovery of an existing database.
