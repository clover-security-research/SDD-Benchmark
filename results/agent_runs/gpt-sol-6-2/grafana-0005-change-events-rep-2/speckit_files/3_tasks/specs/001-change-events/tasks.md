---
description: "Implementation tasks for Change Events"
---

# Tasks — Change Events

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP contract](contracts/http.md), [UI contract](contracts/ui.md), and [validation quickstart](quickstart.md).

**Conventions** — Paths are relative to the repository root. [P] marks work that can run concurrently with the companion tasks identified below. Contract tests come before the corresponding behavior. Use controlled clocks or `testing/synctest` for Go timing coverage, the SQL backend matrix for storage integration, and React Testing Library and Playwright for UI behavior.

## Phase 1 — Setup

- [ ] T001 Register `changeEvents` with its public-preview default off in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`. Use the generated client flag in subsequent frontend work.
- [ ] T002 Add and validate operator settings for source quota, delivery rate, deletion retention and enrichment availability in `conf/defaults.ini` and `pkg/setting/setting_change_events.go` using FR-015 defaults.

## Phase 2 — Foundational

- [ ] T003 [P] Add SQL migrations for sources, delivery identity, shared quotas and leased destination work in `pkg/services/sqlstore/migrations/change_events_mig.go` and register them in `pkg/services/sqlstore/migrations/migrations.go`. Add org/name uniqueness, identity uniqueness, readiness and timeline indexes.
- [ ] T004 [P] Define source reader/writer actions, scopes, fixed roles and Org Admin grants in `pkg/services/accesscontrol/change_events.go`. Provide owner and destination authorization checks for management and restricted detail.
- [ ] T005 Implement source records, revision-aware configuration validation and transactional quota/name checks in `pkg/services/changeevents/source.go`. Reuse Grafana secrets for credential storage. Apply `data-model.md` rules for `Change Source.UID`, `Change Source.owner org ID`, `Change Source.name`, `Change Source.Setup type`, `Change Source.Labels and scope links`, `Change Source.Signing and Argo credentials` (initial storage and verification), `Change Source.Enrichment and quieting`, and `Change Source.Lifecycle` (revision and generation fields).
- [ ] T006 Implement durable acceptance and fenced work claims in `pkg/services/changeevents/journal.go` and `pkg/services/changeevents/worker.go`. Atomically validate source eligibility, account for shared quota and freeze accepted configuration. Apply `data-model.md` rules for `Delivery and normalized change.identity`, `Delivery and normalized change.tracking UID`, `Delivery and normalized change.source generation`, `Delivery and normalized change.receipt time`, `Delivery and normalized change.encrypted original JSON`, `Delivery and normalized change.format`, `Delivery and normalized change.outcome`, `Delivery and normalized change.retry time`, `Delivery and normalized change.attempt count`, and `Delivery and normalized change.lease token`. Use database time, bounded leases and batches, retry backoff, independent effect checkpoints and durable deduplication.
- [ ] T007 Wire the domain service and gated worker into `pkg/server/wire.go` and `pkg/registry/backgroundsvcs/background_services.go`. Regenerate Wire with `make gen-go` and gate both routes and background effects.

## Phase 3 — US1 Connect CI/CD and verify a delivery (P1, MVP)

**Goal** — Create a source and send sample and authenticated provider deliveries through the same ingest path.

**Independent test** — Create a source in Settings, send a sample and real GitHub, GitLab, Argo CD and Generic deliveries, verify label overrides and one marker per accepted identity, and confirm that an authenticated unsupported delivery creates no marker.

- [ ] T008 [P] [US1] Add HTTP contract tests for source list/create/read/update/test and ingest in `pkg/api/change_events_ingest_test.go`. Cover authorization, credential disclosure, detection priority, signature and size checks, quota, malformed payloads, unsupported events and response codes.
- [ ] T009 [P] [US1] Add SQL integration tests for retries, restart, lease takeover and idempotent annotation projection in `pkg/services/changeevents/delivery_integration_test.go`.
- [ ] T010 [US1] Implement provider detection, authentication, supported mappings and normalization in `pkg/services/changeevents/adapters.go`. Apply `data-model.md` rules for `Delivery and normalized change.event UID`, `Delivery and normalized change.occurrence time`, `Delivery and normalized change.receipt time`, `Delivery and normalized change.message`, `Delivery and normalized change.kind`, `Delivery and normalized change.deployment ID`, `Delivery and normalized change.merged string labels`, `Delivery and normalized change.links`, `Delivery and normalized change.commit references`, and `Delivery and normalized change.frozen source snapshot`. Authenticate before discarding unsupported deliveries.
- [ ] T011 [US1] Register source management, sample and bounded unauthenticated ingest routes in `pkg/api/api.go` and implement handlers in `pkg/api/change_events_ingest.go`. Return one-time setup values with no-store, submit samples through the normal ingest path, and return tracking IDs only after durable acceptance. Redact Argo token paths in request logging.
- [ ] T012 [US1] Implement owner-org annotation projection in `pkg/services/changeevents/projection.go` and `pkg/services/annotations/change_events.go`. Apply `data-model.md` rules for `Destination projection.event and destination org`, `Destination projection.annotation identity`, `Destination projection.projection checkpoint`, `Destination projection.silence checkpoint`, `Destination projection.enrichment state`, `Destination projection.annotation`, and `Destination projection.public event snapshot`. Use an atomic SQL checkpoint or stable backend identity and reconciliation. Add annotation-driven cleanup and preserve mixed-version compatibility where a storage interface changes.
- [ ] T013 [US1] Add versioned YAML loading and admin org selection in `pkg/services/provisioning/provisioning.go` and `pkg/services/provisioning/change_events.go`. Resolve secret references, use shared validators, apply by org/UID idempotently, preserve last valid settings and expose provisioning provenance. US5 adds explicit lifecycle operations.
- [ ] T014 [US1] Add the Settings route in `public/app/routes/routes.tsx` and source list, edit and setup UI in `public/app/features/change-events/SourceSettings.tsx`. Include label and scope configuration, enrichment settings, copy controls, provider guidance and Send test event.
- [ ] T015 [US1] Verify setup and real signed delivery journeys, including a single marker on replay and mixed formats on one source, in `e2e-playwright/change-events/setup.spec.ts`.

## Phase 4 — US2 Investigate a change in context (P1)

**Goal** — Make changes searchable and readable in context, with asynchronous commit enrichment and authorized raw delivery access.

**Independent test** — Seed projected events for several services and environments. Verify markers and filters across dashboard and Explore, the six-hour panel on a labeled alert, enriched detail, and access differences between annotation readers and source writers.

- [ ] T016 [P] [US2] Add HTTP contract tests for timeline filtering and pagination, safe detail, raw JSON and local-credential replay authorization, cross-org reads and retention in `pkg/api/change_events_timeline_test.go`.
- [ ] T017 [P] [US2] Add provider enrichment tests for public and private results, approved origins and ports, redirects, deadlines, scope-specific caching and sanitized failures in `pkg/services/changeevents/enrichment_test.go`.
- [ ] T018 [US2] Implement annotation-backed timeline/detail and restricted delivery routes in `pkg/api/change_events_timeline.go` and `pkg/services/changeevents/timeline.go`. Enforce destination annotation access and owner-source write permission for raw/replay, apply stable cursor and filters, validate links and construct shell-safe replay with credential placeholders.
- [ ] T019 [US2] Implement independent GitHub/GitLab enrichment jobs and cache in `pkg/services/changeevents/enrichment.go`. Validate provider origin, port, repository scope, resolved connection addresses and redirects. Apply `data-model.md` rules for `Enrichment.provider`, `Enrichment.canonical repository`, `Enrichment.immutable commit`, `Enrichment.authorization scope`, `Enrichment.title`, `Enrichment.author`, `Enrichment.additions`, `Enrichment.deletions`, `Enrichment.pull/merge request number`, `Enrichment.pull/merge request title`, `Enrichment.outcomes`, `Enrichment.failure detail`, `Enrichment.cache TTL`, and `Enrichment.per-request deadline`. Reuse the canonical lookup cap in `data-model.md` for `Delivery and normalized change.commit references`.
- [ ] T020 [US2] Build the shared RTK Query client, accessible drawer and safe/restricted detail views in `public/app/features/change-events/changeEventsApi.ts`, `public/app/features/change-events/ChangesDrawer.tsx` and `public/app/features/change-events/ChangeDetail.tsx`. Include filter and request states, formatted JSON and copy replay, with UI coverage in `public/app/features/change-events/ChangesDrawer.test.tsx`.
- [ ] T021 [P] [US2] Add dashboard controls and annotation defaults in `public/app/features/dashboard-scene/scene/NavToolbarActions.tsx` and `public/app/features/dashboard-scene/scene/ChangeAnnotations.ts`. Wire time/service/environment, linked dashboard and folder read-time defaults, unlabeled coverage and persisted editor choices through existing serializers.
- [ ] T022 [P] [US2] Add the active-pane drawer and change-tag discovery in `public/app/features/explore/ExploreToolbar.tsx`, keeping graph overlays opt-in.
- [ ] T023 [P] [US2] Add the rolling six-hour service panel to `public/app/features/alerting/unified/components/rule-viewer/RuleViewer.tsx`. Omit the panel for unlabeled rules.
- [ ] T024 [US2] Verify viewer filters, marker defaults, manual annotation coexistence, Explore discovery, the alert panel and restricted detail in `e2e-playwright/change-events/context.spec.ts`.

## Phase 5 — US3 Quiet rollout notifications (P2)

**Goal** — Manage one organization-scoped silence per eligible deployment window.

**Independent test** — Send a start, exact retry, distinct progress, and finish or failure. Verify matcher scope, deadline extension, immediate closure, expiry and the event link. Repeat with missing service or deployment ID.

- [ ] T025 [P] [US3] Test ordering, retries, interruption after Alertmanager effects, eligibility, expiry and notification behavior in `pkg/services/changeevents/window_test.go` using controlled time.
- [ ] T026 [P] [US3] Test the managed silence event link contract and organization scope in `pkg/services/ngalert/notifier/change_events_test.go`.
- [ ] T027 [US3] Add durable window state and reconciliation in `pkg/services/sqlstore/migrations/change_events_window_mig.go` and `pkg/services/changeevents/window.go`. Apply `data-model.md` rules for `Deployment window.destination org`, `Deployment window.source UID`, `Deployment window.deployment ID`, `Deployment window.generation`, `Deployment window.last applied receipt sequence`, `Deployment window.desired end time`, `Deployment window.lifecycle state`, `Deployment window.Alertmanager silence ID`, `Deployment window.opening/current event`, and `Deployment window.durable operation intent`. Persist the terminal sequence even without a window, order ties by ingest ordinal, and use the data model's receipt-time deadline to keep retries from extending quieting.
- [ ] T028 [US3] Implement org-scoped Alertmanager reconciliation in `pkg/services/ngalert/notifier/change_events.go`. Reuse managed metadata and deterministic correlation to recover ambiguous writes, apply exact eligible matchers, reconcile closed windows and expose the typed event link.
- [ ] T029 [US3] Wire quieting controls in `public/app/features/change-events/SourceSettings.tsx` and the event link in `public/app/features/alerting/unified/components/silences/SilenceDetails.tsx`. Verify the journey in `e2e-playwright/change-events/quieting.spec.ts`.

## Phase 6 — US4 Share changes across organizations (P2)

**Goal** — Project one copy and any eligible silence to each authorized destination, independently of the configuring operator.

**Independent test** — Send to an owner and 14 targets, inject one destination failure, then remove the configuring operator's membership and send again. Verify identical labels, isolated retries and no writes to unrelated orgs.

- [ ] T030 [P] [US4] Test membership, target write grants, eligible destination listing and the server-admin provisioning exception in `pkg/api/change_events_destinations_test.go`.
- [ ] T031 [P] [US4] Test 15-org projection and silence isolation, membership removal and destination-only retry in `pkg/services/changeevents/fanout_integration_test.go`.
- [ ] T032 [US4] Implement destination validation in `pkg/services/changeevents/destinations.go` and the eligible-destinations route in `pkg/api/change_events_destinations.go`. Apply `data-model.md` rules for `Change Source.Destinations` on API and provisioning writes.
- [ ] T033 [US4] Snapshot authorized destinations at acceptance and fan out through independent annotation and silence checkpoints in `pkg/services/changeevents/journal.go` and `pkg/services/changeevents/worker.go`. Preserve labels across copies, handle removed organizations and retry only unfinished effects.
- [ ] T034 [US4] Add the eligible organization picker and its membership/error states in `public/app/features/change-events/DestinationPicker.tsx` and integrate it into `public/app/features/change-events/SourceSettings.tsx`.

## Phase 7 — US5 Recover a source or stop deliveries (P2)

**Goal** — Preserve recoverable history and credentials, stop writes immediately on disable and rotate credentials safely.

**Independent test** — Rotate secrets, delete and deliver, restore, then disable during processing. Verify overlap boundaries, Gone on later authenticated deliveries, and preservation of disabled state when restoring a deleted disabled source.

- [ ] T035 [P] [US5] Test enable, disable, delete, restore, rotation, recovery listing and Terraform-compatible import/read/update/destroy responses in `pkg/api/change_events_lifecycle_test.go`.
- [ ] T036 [P] [US5] Test replica races, pending-write fencing, purge and retention, name reservation and overlap expiry in `pkg/services/changeevents/lifecycle_integration_test.go`.
- [ ] T037 [US5] Implement disable barriers, generation invalidation, re-enable, soft delete, restore and purge in `pkg/services/changeevents/lifecycle.go` and fence effects in `pkg/services/changeevents/worker.go`. Apply `data-model.md` rules for `Change Source.Lifecycle` and `Change Source.name` through recovery and purge.
- [ ] T038 [US5] Implement atomic rotation in `pkg/services/changeevents/credentials.go` and management actions in `pkg/api/change_events_lifecycle.go`. Apply `data-model.md` rules for `Change Source.Signing and Argo credentials` and return the new value once. Wire explicit provisioning lifecycle operations in `pkg/services/provisioning/change_events.go`.
- [ ] T039 [US5] Add Recently deleted, enable/disable, restore and rotation controls and explanations in `public/app/features/change-events/SourceSettings.tsx`. Exercise the workflow in `e2e-playwright/change-events/lifecycle.spec.ts`.
- [ ] T040 [US5] Exercise revision-aware HTTP Terraform apply, drift read, import by org/UID and soft destroy without credentials in state using `pkg/services/changeevents/testdata/terraform/main.tf` and the declarative scenario in `specs/001-change-events/quickstart.md`. Coordinate native resource and import coverage with the external Terraform provider for its release.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T041 [P] Instrument bounded delivery, lag, enrichment and open-window metrics in `pkg/services/changeevents/metrics.go` after reviewing `contribute/backend/instrumentation.md`. Emit one redacted informational result log per delivery and record management actors in the enterprise audit seam. Verify outputs in `pkg/services/changeevents/observability_test.go`.
- [ ] T042 [P] Report source counts by org and setup type through `pkg/infra/usagestats/change_events.go` and Changes adoption and drawer opens through `public/app/features/change-events/analytics.ts` and the viewer entry points.
- [ ] T043 [P] Write provider onboarding, administration, declarative setup and migration from CI annotation steps in `docs/sources/administration/change-events/_index.md`. Document preview and GA defaults and Terraform provider availability.
- [ ] T044 Run the journeys, SQL matrix, mixed-version checks where applicable, toggle-off regression and stalled-enrichment load trial in `specs/001-change-events/quickstart.md`. Record SC-001 through SC-004 results, including 50 deliveries/sec, acknowledgement latency and marker visibility.
- [ ] T045 At the GA release, change the default in `pkg/services/featuremgmt/registry.go` and regenerate `pkg/services/featuremgmt/toggles_gen.go`. Use the post-release validation in `specs/001-change-events/quickstart.md` to compare adoption, support volume and IRM drawer use against SC-005.

## Dependencies and execution order

- Setup → foundation → US1. US1 supplies persisted sources, the ingest path and annotation projections used by later stories.
- US1 → US2. US2 supplies the safe detail entry point for the US3 silence link. US3 window and Alertmanager work can start with US1 projections.
- US1 → US4 for annotation fan-out, with US3 required for destination silences. US5 depends on US1 source and journal work. Coordinate US4 and US5 changes to worker effects and Settings.
- Cross-cutting verification follows the completed stories. The GA default and adoption checks follow the release schedule. The window deadline uses persisted receipt time per the data model and research. The MVP uses the annotation marker as the first verification surface, with dedicated viewer surfaces in US2.

## Parallel examples

| Story | Concurrent work |
|---|---|
| US1 | T008 HTTP tests and T009 SQL integration tests after foundation |
| US2 | T016 timeline contract tests and T017 enrichment tests. After T020, T021, T022 and T023 extend separate viewer surfaces. |
| US3 | T025 window behavior tests and T026 silence link contract tests after US1 |
| US4 | T030 destination authorization tests and T031 failure isolation tests after US3 |
| US5 | T035 lifecycle API tests and T036 SQL concurrency tests after US1 |

T003 and T004 can run together. T041–T043 can run concurrently after the story integrations.

## Implementation strategy

1. Deliver US1 as a gated MVP with source administration, setup and authenticated delivery through annotation projection. Validate real mixed-format deliveries and sample setup before expanding the viewer surfaces.
2. Add US2 viewer context and enrichment, then US3 quieting and US4 fan-out. Validate each increment with its independent test.
3. Complete US5 recovery and rotation, then run cross-cutting verification. Review backend and frontend changes separately and keep the preview default off until the GA release.
