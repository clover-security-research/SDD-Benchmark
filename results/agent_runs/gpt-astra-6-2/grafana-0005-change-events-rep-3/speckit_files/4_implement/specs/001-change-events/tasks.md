---
description: "Implementation tasks for Change Events"
---

# Tasks: Change Events

**Input** [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [HTTP contract](contracts/http.md), [operator and UI contract](contracts/operator-and-ui.md) and [quickstart](quickstart.md).

Paths are relative to the Grafana checkout unless marked external. New filenames identify proposed implementation locations. Field references use the logical record and field names in the data model.

## Phase 1: Setup

Enable server-admin control of the preview.

- [X] T001 [P] Register changeEvents in `pkg/services/featuremgmt/registry.go` and run make gen-feature-toggles to regenerate artifacts including `pkg/services/featuremgmt/toggles_gen.go`.
- [X] T002 [P] Add the four FR-016 settings to `conf/defaults.ini` and parse their documented defaults and limits in `pkg/setting/setting.go`.

## Phase 2: Foundation

Complete the shared persistence, authority and worker infrastructure before starting the stories.

- [X] T003 Register additive migrations via migrations.go for all ten logical records, unique keys, query indexes and lossless JSON across SQLite, MySQL and PostgreSQL in `pkg/services/sqlstore/migrations/change_events.go`.
- [X] T004 [P] Register org-scoped reader/writer actions and fixed roles with org-admin defaults in `pkg/services/accesscontrol/changeevents.go`.
- [X] T005 [P] Stage owner-scoped GSM values before configuration CAS, collect orphan versions and implement generation-bound verification, rotation and permission-limited reveal in `pkg/services/changeevents/credentials.go`. Implement [data-model.md](data-model.md) fields `Credential generation.source UID`, `Credential generation.generation`, `Credential generation.Current and previous references for signing secret and confidential URL token`, `Credential generation.cutover time`, `Credential generation.previous-valid-until`, `Credential generation.enrichment token reference with approved bearer origin`.
- [X] T006 Implement durable intent creation in the caller transaction, bounded CAS leases, independent recipient retries, ordered deployment work and expired-start suppression in `pkg/services/changeevents/work.go`. Implement [data-model.md](data-model.md) fields `Work intent.event/org/operation`, `Work intent.Receipt sequence`, `Work intent.grant generation`, `Work intent.timeline-only flag`, `Work intent.lease`, `Work intent.attempts`, `Work intent.next attempt`, `Work intent.completion`, `Work intent.ref identity`.
- [X] T007 Wire the domain service and cancellable workers, gate startup and route registration on changeEvents and regenerate with make gen-go in `pkg/server/wire.go`.

## Phase 3: US1 — Connect a service (P1, MVP)

**Independent test.** Create payments-ci, send the setup sample and native GitHub and Argo deliveries through its URL, inspect the org markers and merged labels, then disable it and verify 410 and zero new side effects.

- [X] T008 [P] [US1] Cover the HTTP delivery matrix, mixed-format precedence, rotation and timestamp boundaries with table cases and synctest in `pkg/services/changeevents/ingest_test.go`.
- [X] T009 [P] [US1] Add SQL-matrix TestIntegration cases for concurrent quotas, durable acknowledgment, duplicate keys, worker restart and exactly one org marker in `pkg/services/changeevents/store_test.go`.
- [X] T010 [P] [US1] Cover gated administration, copy controls, format instructions and real-path test results with RTL/MSW in `public/app/features/change-events/SourceSetup.test.tsx`.
- [X] T011 [US1] Implement owner-scoped create/read/edit/enable/disable and rotate with atomic capacity and name reservation, link validation and version checks in `pkg/services/changeevents/sources.go`. Implement [data-model.md](data-model.md) fields `Source.UID`, `Source.Owner org ID`, `Source.name and canonical name`, `Source.instruction type`, `Source.default labels`, `Source.dashboard/folder UIDs`, `Source.allowed provider endpoints`, `Source.credential references`, `Source.quiet setting`, `Source.window duration`, `Source.enabled flag`, `Source.deleted/purge times`, `Source.version and sequence`.
- [X] T012 [US1] Detect once in contract order, authenticate exact bounded input with the standard library before dispatch and normalize every supported native status, default branch and Generic kind in `pkg/services/changeevents/formats.go`.
- [X] T013 [US1] Serialize receipt with source mutations, enforce shared rate buckets and atomically persist the normalized event, raw bytes, owner snapshot and work before returning the event ID in `pkg/services/changeevents/accept.go`. Implement [data-model.md](data-model.md) fields `Accepted delivery.event UID`, `Accepted delivery.Source UID`, `Accepted delivery.source name snapshot`, `Accepted delivery.detected format`, `Accepted delivery.kind`, `Accepted delivery.event and receipt instants`, `Accepted delivery.receipt sequence`, `Accepted delivery.raw body`, `Accepted delivery.merged labels`, `Accepted delivery.message`, `Accepted delivery.links`, `Accepted delivery.deployment ID`, `Accepted delivery.commit references`, `Accepted delivery.optional provider delivery key`, `Accepted delivery.recipient snapshot`, `Accepted delivery.held flag`.
- [X] T014 [US1] Back acceptance with atomic per-source minute accounting, bounded cleanup and Retry-After reporting in `pkg/services/changeevents/quota.go`. Implement [data-model.md](data-model.md) fields `Rate bucket.source and minute`, `Rate bucket.Authenticated delivery attempts`, `Rate bucket.bucket expiry`.
- [X] T015 [US1] Atomically associate org annotation and projection, generate FR-007 tags, recheck lifecycle and retry safely after lost leases in `pkg/services/changeevents/publish.go`. Implement [data-model.md](data-model.md) fields `Recipient projection.receiving org and event UID`, `Recipient projection.Annotation ID`, `Recipient projection.source UID`, `Recipient projection.event time`, `Recipient projection.service/env/kind`, `Recipient projection.normalized searchable text`, `Recipient projection.grant revision`, `Recipient projection.publication state`.
- [X] T016 [US1] Register ingest, active management, rotation and real-path sample routes via pkg/api/api.go with contract statuses, org actions, non-cacheable reveals and confidential path/header redaction in logs and traces in `pkg/api/changeevents.go`.
- [X] T017 [US1] Wire versioned YAML loading into provisioning startup, reconcile stable org/UID through the source service, preserve last valid settings and credentials on reload and add a sample under conf/provisioning/changesources/ in `pkg/services/provisioning/changesources/provisioner.go`.
- [X] T018 [US1] Mount gated Administration → Change events, implement source list and settings with RTK Query, type-specific instructions, secret/URL copy and authenticated test submission linking the published marker in `public/app/features/change-events/SourceSetup.tsx`.

## Phase 4: US2 — Investigate a change (P1)

**Independent test.** Seed changes across services, environments and orgs, including a reviewed commit and a service-wide event. As a viewer verify dashboard filters, raw detail, Explore annotations and the six-hour rule timeline.

- [X] T019 [P] [US2] Test combined filters, stable pagination, annotation permissions and pruning, plus source-read replay authorization and byte fidelity in `pkg/services/changeevents/timeline_test.go`.
- [X] T020 [P] [US2] Exercise origin/port and redirect isolation, credential and readership changes, provider timeout, safe diagnostics and disabled enrichment in `pkg/services/changeevents/enrichment_test.go`.
- [X] T021 [P] [US2] Exercise range and search changes, accessible controls, hover/detail, raw text and replay visibility using RTL/MSW in `public/app/features/change-events/TimelineDrawer.test.tsx`.
- [X] T022 [US2] Process refs after publication using approved repository/API origins, connection-time egress validation, TLS-bound credentials and provider fallback per FR-010; update searchable metadata on success or expose safe diagnostics in `pkg/services/changeevents/enrichment.go`. Implement [data-model.md](data-model.md) fields `Commit reference.event UID and ordinal`, `Commit reference.Provider candidate`, `Commit reference.repository URL`, `Commit reference.revision`, `Commit reference.optional author`, `Commit reference.commit/review title`, `Commit reference.review number`, `Commit reference.additions/deletions`, `Commit reference.result and safe diagnostic`.
- [X] T023 [US2] Scope expiring lookup reuse to provider, authority and readership and invalidate on sharing or credential changes in `pkg/services/changeevents/enrichment_cache.go`. Implement [data-model.md](data-model.md) fields `Enrichment cache entry.Provider`, `Enrichment cache entry.approved API origin including port`, `Enrichment cache entry.canonical repository and revision`, `Enrichment cache entry.owner/source and credential/authorization generation`, `Enrichment cache entry.recipient readership generation`, `Enrichment cache entry.expiry and result`.
- [X] T024 [US2] Implement list/detail/raw through surviving authorized annotations, inclusive filters, literal metadata search, service-wide matches and bounded cursor pagination; expose contracted routes via pkg/api/changeevents.go in `pkg/services/changeevents/timeline.go`.
- [X] T025 [US2] Implement replay-command with owning-source read plus local annotation access, fresh dispatch credentials, safe shell quoting, byte-preserving transfer and private non-cacheable responses in `pkg/services/changeevents/replay.go`.
- [X] T026 [US2] Build the shared keyboard-accessible drawer, filters, loading/empty/error states, marker summary, enriched detail, safe links, inert pretty JSON and permission-gated copy action in `public/app/features/change-events/TimelineDrawer.tsx`.
- [X] T027 [P] [US2] Integrate drawer beside time picker and markers with event detail; enable Changes queries for linked dashboards/folders, manual editor adoption and new dashboards with a service variable in `public/app/features/dashboard-scene/scene/ChangeEvents.tsx`.
- [X] T028 [P] [US2] Mount drawer beside Explore time picker and integrate opt-in graph markers and change-tagged Annotations queries in `public/app/features/explore/ChangeEvents.tsx`.
- [X] T029 [P] [US2] Mount the six-hour service timeline in rule details using shared client and annotation visibility in `public/app/features/alerting/unified/ChangeEvents.tsx`.

## Phase 5: US3 — Quiet a progressive rollout (P2)

**Independent test.** Send two starts for one deployment and observe a single extended silence. Verify literal label scope, unrelated notifications, immediate close on success/failure and natural expiry without completion.

- [X] T030 [P] [US3] Use synctest for repeated and out-of-order work, missing IDs/matchers, independent keys, uncertain creates and expiry in `pkg/services/changeevents/windows_test.go`.
- [X] T031 [P] [US3] Verify managed silence attribution and initiating-event navigation alongside ordinary silences in `public/app/features/alerting/unified/ChangeSourceSilence.test.tsx`.
- [X] T032 [US3] Serialize eligible starts and completions by window key, exclude internal labels, persist absolute receipt-based deadlines and reconcile uncertain operations by correlation in `pkg/services/changeevents/windows.go`. Implement [data-model.md](data-model.md) fields `Deploy window.receiving org/source UID/deployment ID`, `Deploy window.Initiating and most recent event IDs`, `Deploy window.desired exact label matchers`, `Deploy window.correlation token`, `Deploy window.silence ID`, `Deploy window.desired end`, `Deploy window.sequence`, `Deploy window.observed state`.
- [X] T033 [US3] Adapt org-scoped silence operations to the constrained worker identity, tenant limits, exact matchers, creator text and initiating event link in `pkg/services/ngalert/notifier/silence_svc.go`.
- [X] T034 [US3] Integrate attribution and the org-local event link into the managed Silences page and expose quiet/window controls in public/app/features/change-events/SourceSetup.tsx in `public/app/features/alerting/unified/ChangeSourceSilence.tsx`.

## Phase 6: US4 — Share platform releases (P2)

**Independent test.** Deliver to the owner and fourteen approved targets after removing the creator’s memberships. Compare labels and local windows, include an unlisted control and verify event-only and revoked grants.

- [X] T035 [P] [US4] Test fourteen destinations, duplicate owner selection, control org, independent approvals, personnel changes, revoked queued work and isolated target failure in `pkg/services/changeevents/routing_test.go`.
- [X] T036 [P] [US4] Cover member picker, approval status and destination-admin grant controls with RTL/MSW in `public/app/features/change-events/Destinations.test.tsx`.
- [X] T037 [US4] Persist organization-owned routing authority, enforce distinct destinations and separate event/silence approval, and implement the picker and incoming grant routes in pkg/api/changeevents.go in `pkg/services/changeevents/grants.go`. Implement [data-model.md](data-model.md) fields `Destination grant.source and receiving org`, `Destination grant.Owner org`, `Destination grant.approved event and silence capabilities`, `Destination grant.approving actor`, `Destination grant.version`, `Destination grant.approval/revocation time`.
- [X] T038 [US4] Snapshot authorized recipients at acceptance, generate per-target work and recheck grant versions at publication and silence reconciliation; stop new work on removal and retain existing deadlines in `pkg/services/changeevents/routing.go`.
- [X] T039 [US4] Integrate Also post to and destination-admin approval/revocation into source administration; reconcile incomingGrants before routing in pkg/services/provisioning/changesources/provisioner.go in `public/app/features/change-events/Destinations.tsx`.

## Phase 7: US5 — Recover an accidentally deleted source (P2)

**Independent test.** Delete an enabled source, authenticate held deliveries, restart and restore. Verify identity, credentials, ordered historical markers and no historical paging. Repeat with a disabled source and exercise expiry before and after cleanup.

- [X] T040 [P] [US5] Test delete/accept/restore/purge races, restart, secret overlap, revoked recipients, original times and timeline-only retries across the SQL matrix in `pkg/services/changeevents/lifecycle_test.go`.
- [X] T041 [P] [US5] Verify deleted listing, permissions, expiry and restore with RTL/MSW in `public/app/features/change-events/RecentlyDeleted.test.tsx`.
- [X] T042 [US5] Implement soft delete, retained listing and restore routes; atomically hold eligible deliveries, preserve prior enabled status, serialize restore against ingest and release in event-time/UID order to still-authorized recipients with durable timeline-only work in `pkg/services/changeevents/lifecycle.go`.
- [X] T043 [US5] Reject expired URLs immediately and reclaim settings, generations, grants, held bodies and work; retain published detail until the last entitled projection expires including count-based pruning in `pkg/services/changeevents/purge.go`.
- [X] T044 [US5] Integrate Recently deleted and restore into Administration; connect explicit deleted/present YAML states to lifecycle operations in pkg/services/provisioning/changesources/provisioner.go in `public/app/features/change-events/RecentlyDeleted.tsx`.

## Phase 8: Polish and cross-cutting concerns

Verify operations, operator tooling and release compatibility across all five stories.

- [X] T045 Follow contribute/backend/instrumentation.md, register bounded delivery/enrichment counts, publication lag and open windows once; emit one sanitized result log per delivery and enterprise audit attribution for each management mutation in `pkg/services/changeevents/metrics.go`.
- [X] T046 Instrument dashboard adoption and drawer opens, and aggregate per-org source counts by type via pkg/infra/usagestats; define SC-004 reporting with IRM against all three GA targets in `public/app/features/change-events/usage.ts`.
- [ ] T047 Coordinate separate external Terraform provider source and destination-grant resources against contracts/operator-and-ui.md; verify sensitive state, create/import/refresh/update/disable/delete/restore and grant revocation with a compatible build, then document provisioning and provider workflows in `docs/sources/as-code/change-sources.md`.
- [X] T048 Document setup for all providers, permissions, capacity including retained names, rotation, recovery and migration from CI annotations with sample-marker verification before cutover in `docs/sources/administration/change-events.md`.
- [X] T049 Run the walkthroughs, targeted Go/Jest and SQL matrix tests plus sustained k6 validation: 6,000 accepted at 50/s/instance, p99 below 150 ms, lag below five seconds, zero dropped iterations and exactly one owner marker per ID after restart in `specs/001-change-events/quickstart.md`.
- [X] T050 Validate separately deployed old/new UI and backend combinations, flag-off workers and bounded existing silences, and manual annotations in both flag states; stage preview opt-in and switch the default in `pkg/services/featuremgmt/registry.go` for 14.0 June GA and run make gen-feature-toggles.

## Dependencies and execution order

Setup → Foundation → US1. US2 and US3 can follow US1 independently. US4 extends US1 publication and US3 windows. US5 integrates US1 acceptance, US3 paging and US4 grants. Complete all stories before final validation. Sequence edits to shared routes, provisioning and administration files. Within each phase, write the listed tests first and verify the missing behavior, then integrate and run the story checkpoint.

## Parallel execution examples

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | T008–T010 cover format handling, SQL durability and setup UI in separate files. |
| US2 | T019–T021 cover query, provider and UI contracts. After the shared drawer, integrate the three surfaces independently. |
| US3 | Write worker clock tests alongside Silences UI tests. |
| US4 | Write routing matrix tests alongside destination picker tests. |
| US5 | Write lifecycle concurrency tests alongside Recently deleted UI tests. |

## Implementation strategy

Deliver phases 1–3 as the MVP. Validate mixed-format owner-org recording and immediate disable before adding investigation. Deliver bounded local silences before enabling approved cross-org routing. Validate recovery with routing and paging enabled. Release backend and frontend changes separately, with feature discovery protecting mixed-version deployments. Use the January 18 dogfood, February 8 partner preview and March 24 public preview checkpoints ahead of June 2027 GA.
