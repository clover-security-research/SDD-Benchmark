---
description: "Implementation tasks for Change Events"
---

# Tasks: Change Events

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP contract](contracts/http.md), [declarative contract](contracts/provisioning.md) and [validation guide](quickstart.md).

Paths are repository-relative. Each story begins with its acceptance coverage. Write those cases first and confirm they detect the missing behavior. Use Go synctest for clock transitions, the SQL integration matrix for database-dependent cases and the repository frontend testing conventions for React and Playwright. A **[P]** task can run alongside the indicated peer after their shared prerequisites.

## Phase 1 — Setup

- [ ] T001 [P] Register changeEvents disabled for 13.6 preview in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`.
- [ ] T002 [P] Add the four change_events defaults from plan.md in `conf/defaults.ini` and parse them in `pkg/setting/setting.go`, including unlimited mode for the org source cap.

## Phase 2 — Foundation

- [ ] T003 [P] Register additive, portable tables and indexes for the seven records in data-model.md in `pkg/services/sqlstore/migrations/change_events.go` and `pkg/services/sqlstore/migrations/migrations.go`. Include atomic quota accounting, unique local effects, ordered leases, cache partitioning and timeline filter indexes. Verify upgrade and uniqueness on the database matrix.
- [ ] T004 [P] Declare org-admin-default fixed reader/writer roles and source-scoped action checks in `pkg/services/changeevents/access.go`. Include read in write and keep annotation visibility and destination authority as separate checks.
- [ ] T005 Define the service, transaction, target requester and worker interfaces in `pkg/services/changeevents/service.go`. Wire the service and background lifecycle in `pkg/server/wire.go`, regenerate Wire and gate API registration, admission and claiming. On disable, preserve queued work and ordinary annotation reads.

## Phase 3 — US1 Connect a service’s delivery tools (P1, MVP)

**Independent test.** Create payments-ci, copy its connection details, send the form test, then a GitHub default-branch push and an Argo rollout. The source timeline shows both detected formats, the same UID and the delivery label overrides.

- [ ] T006 [P] [US1] Cover management roles, secret redaction, stale edits, four-format detector precedence, exact-byte authentication, supported mappings and every ingest response in contracts/http.md in `pkg/api/change_events_test.go`. Verify ignored and rejected inputs schedule no work.
- [ ] T007 [P] [US1] Exercise concurrent source caps, shared replica quotas, atomic receipt, lease recovery after uncertain annotation creation and retention in `pkg/services/changeevents/admission_integration_test.go` on SQLite, MySQL and PostgreSQL, including migration-routed annotations.
- [ ] T008 [P] [US1] Cover the four tool setup trials, permission-sensitive controls, normal test receipt and owner timeline in `public/app/features/change-events/SourcePage.test.tsx`.
- [ ] T009 [US1] Implement validated, revision-checked source create/list/get/edit with transactional name reservation and source cap in `pkg/services/changeevents/sources.go`. Implement settings and identity from [data-model.md](data-model.md) (`Change source.UID`, `Change source.owner org`, `Change source.name`, `Change source.type`, `Change source.default labels`, `Change source.covered services`, `Change source.linked dashboard/folder UIDs`, `Change source.provider origins`, `Change source.enrichment preference`, `Change source.quiet flag`, `Change source.duration`, `Change source.enabled`, `Change source.deletedAt`, `Change source.purgeAt`, `Change source.version`).
- [ ] T010 [US1] Create and encrypt independent credentials using Grafana secrets in `pkg/services/changeevents/credentials.go`. Preserve omitted secrets, scope provider authorization and cache generations, and separate initial disclosure from masked reads and authorized connection copy per [data-model.md](data-model.md) (`Credential set.Source UID`, `Credential set.encrypted current signing secret`, `Credential set.previous encrypted secret`, `Credential set.expiry`, `Credential set.independent encrypted Argo credential`, `Credential set.optional encrypted read-only repository token`, `Credential set.generation`).
- [ ] T011 [US1] Implement bounded ingest detection, credential verification and normalization for every mapping in contracts/http.md in `pkg/services/changeevents/normalize.go`. Authenticate before ignoring unsupported input, check Generic skew, merge labels and snapshot the delivery per [data-model.md](data-model.md) (`Delivery.Event ID`, `Delivery.source UID`, `Delivery.name at receipt`, `Delivery.detected format`, `Delivery.event time`, `Delivery.receipt time`, `Delivery.receipt ordering sequence`, `Delivery.raw JSON bytes`, `Delivery.normalized kind`, `Delivery.message`, `Delivery.deployment ID`, `Delivery.merged labels`, `Delivery.service coverage`, `Delivery.safe links`, `Delivery.commit references`).
- [ ] T012 [US1] Serialize admission with source mutation and cross-replica quota checks in `pkg/services/changeevents/admission.go`. Atomically persist the accepted delivery and distinct target work before returning its ID, initially for the owner. Distinguish retransmissions from new deployment waves.
- [ ] T013 [US1] Implement leased projection through the routed annotation repository in `pkg/services/changeevents/projector.go` per [data-model.md](data-model.md) (`Target projection.org`, `Target projection.event ID`, `Target projection.annotation ID`, `Target projection.event time`, `Target projection.labels`, `Target projection.coverage`, `Target projection.searchable text`, `Target projection.delivery reference`, `Target projection.lease`, `Target projection.attempt count`, `Target projection.next attempt`). Apply FR-008 tags, persist opaque correlation in Data and an internal tag, adopt ambiguous creates under serialization, persist annotation ID before completion and avoid recreating expired markers. Reap orphan projections and release raw bytes only after the last projection and pending job disappear.
- [ ] T014 [US1] Register owner management, connection, real signed test-delivery and webhook routes in `pkg/api/change_events.go` and `pkg/api/api.go`. Implement contracts/http.md status codes, no-store handling and credential redaction including Argo query strings in request logs and traces.
- [ ] T015 [US1] Expose the initial owner event list in `pkg/api/change_event_timeline.go` through live local annotation reads so the setup form can show processed deliveries.
- [ ] T016 [US1] Add gated Administration navigation in `pkg/services/navtree/navtreeimpl/navtree.go` and route in `public/app/routes/routes.tsx`. Build source list/create/edit, tool instructions, copy controls, test delivery and source timeline using RTK Query in `public/app/features/change-events/SourcePage.tsx`.
- [ ] T017 [US1] Reconcile stable org/UID source settings at startup through the domain service in `pkg/services/provisioning/changesources/changesources.go` and `pkg/services/provisioning/provisioning.go`. Supply `conf/provisioning/changesources/sample.yaml` following contracts/provisioning.md, including interpolation, server-admin scope, omitted secrets and idempotent reapply.

## Phase 4 — US2 Answer “what changed?” during an incident (P1)

**Independent test.** Seed two services, including an enriched payments change. An annotation reader filters the payments dashboard, follows its marker to author, commit, PR and diff, finds the change tag in Explore and sees only the rule service’s last six hours.

- [ ] T018 [P] [US2] Test timeline, facets, stable cursors, coverage, detail/raw visibility after local retention and replay authorization against contracts/http.md in `pkg/api/change_event_timeline_test.go`.
- [ ] T019 [P] [US2] Test origin/port, token isolation, redirect handling, fallback, deadlines, throttling, cache expiry, 21 refs and diagnostic sanitization in `pkg/services/changeevents/enrichment_test.go`.
- [ ] T020 [P] [US2] Cover linked, manual and service-variable query enablement and save/reload deduplication in `public/app/features/dashboard-scene/scene/DashboardAnnotationsDataLayer.test.tsx`. Cover dashboard, Explore and rule investigation as annotation reader in `e2e-playwright/change-events-investigation.spec.ts`.
- [ ] T021 [US2] Implement a separate bounded enrichment pool in `pkg/services/changeevents/enrichment.go` per [data-model.md](data-model.md) (`Enrichment.Host including port`, `Enrichment.provider`, `Enrichment.repo`, `Enrichment.revision`, `Enrichment.access namespace`, `Enrichment.generation`, `Enrichment.expiry`, `Enrichment.author`, `Enrichment.commit`, `Enrichment.PR/MR number`, `Enrichment.title`, `Enrichment.additions`, `Enrichment.deletions`, `Enrichment.safe diagnostic`). Apply FR-011 limits, trust configured origins on every request, disable redirects, allow explicit tokenless HTTP, encode repository coordinates, honor throttling and apply authorized results independently of base markers.
- [ ] T022 [US2] Extend `pkg/api/change_event_timeline.go` and implement queries in `pkg/services/changeevents/timeline.go` for all HTTP list filters, facets, inclusive event time, service-less coverage, stable visible pagination, detail and raw. Check live annotation access before returning any projection or facet. Require owner writer and local read for safely quoted, freshly authenticated, no-store replay commands.
- [ ] T023 [US2] Build the shared Grafana UI drawer and RTK Query client in `public/app/features/change-events/TimelineDrawer.tsx` and `public/app/features/change-events/api.ts`. Bind range, service, env, kind and text filters, pagination, optional enrichment fields, safe links, pretty-printed raw text and writer-only replay.
- [ ] T024 [US2] Implement the named Changes query in `public/app/plugins/datasource/grafana/components/AnnotationQueryEditor.tsx` and `public/app/plugins/datasource/grafana/datasource.ts`. Integrate service selection, linked dashboard/folder enablement, editor-added queries and new service-variable dashboards in `public/app/features/dashboard-scene/scene/DashboardAnnotationsDataLayer.ts`. Deduplicate across reload and preserve existing annotations.
- [ ] T025 [P] [US2] Open the drawer beside the time picker and route marker selection to local detail in `public/app/features/dashboard-scene/scene/DashboardControls.tsx`.
- [ ] T026 [P] [US2] Mount the drawer for the active Explore pane in `public/app/features/explore/ExploreToolbar.tsx`, preserving tag-based Annotations queries and opt-in graph overlays.
- [ ] T027 [P] [US2] Render recent changes for a concrete service over the last six hours in `public/app/features/alerting/unified/components/rules/RuleDetails.tsx`, with an empty view for rules without that label.

## Phase 5 — US3 Contain a leak or recover a deleted source (P1)

**Independent test.** Disable and resend for 410 and zero effects. Delete an enabled source, deliver during retention and restore its original connection and history. Repeat with a disabled source and at the purge deadline.

- [ ] T028 [P] [US3] Cover rotation boundaries, disabled/deleted combinations, purge before cleanup, retained history and revision conflicts in `pkg/services/changeevents/lifecycle_test.go` using synctest.
- [ ] T029 [P] [US3] Exercise declarative disable, delete, restore and repeated reconciliation in `pkg/services/provisioning/changesources/changesources_test.go` against contracts/provisioning.md.
- [ ] T030 [US3] Implement disable, idempotent soft delete, restore and purge in `pkg/services/changeevents/lifecycle.go`. Enforce enabled/deadline under the admission lock, preserve prior enabled state and snapshots, release reserved name/quota and destroy credentials/config/grants at purge. Implement independent signing and Argo rotations and their verification boundaries in `pkg/services/changeevents/credentials.go`.
- [ ] T031 [US3] Expose deleted collection, restore, deletion and both rotations in `pkg/api/change_events.go`. Map present/deleted desired states to the same service in `pkg/services/provisioning/changesources/changesources.go`, preserving deletion deadlines on reapply.
- [ ] T032 [US3] Add disable, rotation, Recently deleted and restore to `public/app/features/change-events/SourcePage.tsx`. Explain continued ingest in the delete dialog, offer disable first and display replacement secrets once.
- [ ] T033 [US3] Publish resource schema, API examples and apply/import/update/destroy/restore lifecycle fixtures under `pkg/services/changeevents/testdata/terraform/resource.json` and `pkg/services/changeevents/testdata/terraform/main.tf`. Cover revision checks, stable destination sets, write-only credential changes and clean import plans per contracts/provisioning.md.

## Phase 6 — US4 Quiet a progressive rollout (P2)

**Independent test.** Start two IDs, repeat the first start, then finish or fail it. Only matching alerts are quiet. The first window closes immediately and the second expires even during worker downtime.

- [ ] T034 [P] [US4] Test overlapping keys, stale transitions, exact expiry, ambiguous creates, missing ID/matchers, default-off and duration limits in `pkg/services/changeevents/windows_test.go` with synctest.
- [ ] T035 [P] [US4] Cover local origin text and event navigation in `public/app/features/alerting/unified/components/silences/SilenceDetails.test.tsx`.
- [ ] T036 [US4] Persist ordered transition intent and reconcile via target-scoped SilenceService in `pkg/services/changeevents/windows.go` per [data-model.md](data-model.md) (`Deployment window.org`, `Deployment window.source UID`, `Deployment window.deployment ID`, `Deployment window.opening local event`, `Deployment window.latest receipt sequence`, `Deployment window.equality matchers`, `Deployment window.desired expiry`, `Deployment window.silence ID`, `Deployment window.reconcile state`). Use eligible merged equality matchers, exclude change_* and prevent catch-all matches. Skip expired starts, extend on fresh receipt, close on finish/failure and adopt ambiguous creates by local event link. Trigger from durable projection independently of enrichment.
- [ ] T037 [US4] Bind opt-in duration and quiet settings in `public/app/features/change-events/SourcePage.tsx` and display “Created by change source <name> for deployment <id>” with the local event link in `public/app/features/alerting/unified/components/silences/SilenceDetails.tsx`.

## Phase 7 — US5 Publish across organizations (P2)

**Independent test.** Grant fourteen destinations, include a duplicate and remove the creator. A rollout produces fifteen local markers and, when enabled, fifteen silences with identical labels. The control org receives neither. Revocation blocks subsequent writes.

- [ ] T038 [P] [US5] Exercise destination discovery and PUT/DELETE grant permissions, consent expansion, creator removal and whole-list rejection in `pkg/api/change_event_grants_test.go`.
- [ ] T039 [P] [US5] Exercise the fourteen-target scenario, quota rejection, revocation during queued work, independent local retention and HA restart after marker/silence creation in `pkg/services/changeevents/fanout_integration_test.go`.
- [ ] T040 [US5] Implement durable target consent and revoke in `pkg/services/changeevents/grants.go` per [data-model.md](data-model.md) (`Destination grant.Source UID`, `Destination grant.target org`, `Destination grant.allowed publish and manage-deployment-silence rights`, `Destination grant.authorizer`, `Destination grant.generation`, `Destination grant.revokedAt`). Expose membership-scoped picker options and target-admin grant endpoints in `pkg/api/change_event_grants.go`, checking publication and applicable silence rights.
- [ ] T041 [US5] Extend `pkg/services/changeevents/admission.go`, `pkg/services/changeevents/projector.go` and `pkg/services/changeevents/windows.go` to snapshot deduplicated authorized orgs with owner once, commit all work atomically and recheck grant generation before target effects under a grant-backed identity. Apply equivalent destination validation in file reconciliation.
- [ ] T042 [US5] Add Also post to selection and target-org grant/revoke controls to `public/app/features/change-events/SourcePage.tsx`. Surface missing consent and require fresh authorization when enabling quiet windows expands the requested rights.

## Phase 8 — Polish and release validation

- [ ] T043 [P] Implement bounded delivery/enrichment counters, oldest pending seconds and active windows in `pkg/services/changeevents/metrics.go` per `contribute/backend/instrumentation.md`. Register once and emit one redacted info log per ingest. Add actor-attributed post-commit Enterprise audit hooks in `pkg/services/changeevents/audit.go` for all specified mutations.
- [ ] T044 [P] Aggregate anonymous org/type source counts and dashboard adoption in `pkg/services/changeevents/usage.go` and instrument drawer opens in `public/app/features/change-events/TimelineDrawer.tsx`. Exclude credentials and event contents.
- [ ] T045 [P] Write provider setup, proxy redaction, lifecycle, provisioning/Terraform and parallel CI annotation migration/rollback guidance in `docs/sources/administration/change-events/index.md`, following `docs/AGENTS.md`. Include tag verification before removing the old CI step.
- [ ] T046 Run the suites and acceptance scenarios in `specs/001-change-events/quickstart.md`, including flag toggling, mixed-version recovery, storage visibility delays and a compatible external Terraform provider’s init/apply/import/plan/destroy/reapply. Require a provider release passing the fixtures before reporting Terraform support.
- [ ] T047 Run the five-minute capacity exercise in `specs/001-change-events/quickstart.md` at 50 deliveries/s/instance across sources within quota, with 14 destinations and delayed providers. Verify p99 acknowledgment <150 ms and lag <5 s. Record the four-format setup and dashboard incident trial outcomes.
- [ ] T048 Validate the January 18 dogfood, February 8 design-partner and March 24 public-preview gates in `specs/001-change-events/plan.md`. At June 2027 GA validate SC-004 using its specified denominators and comparison periods and switch the 14.0 default in `pkg/services/featuremgmt/registry.go`, regenerating flag artifacts.

## Dependencies and execution order

Setup → Foundation → US1. US2, US3 and US4 each build on US1 and can be validated separately. US5 requires US1 for publication and US4 for its silence acceptance case. US3 supplies grant cleanup at purge. Polish and release validation follow all five stories. Serialize edits to shared handlers and SourcePage when integrating concurrent branches.

## Parallel execution examples

| Story | Work that can proceed together |
| --- | --- |
| US1 | T006 HTTP contract, T007 storage recovery and T008 form coverage |
| US2 | T018–T020 acceptance coverage. After T023–T024, T025–T027 integrate separate surfaces. |
| US3 | T028 clock boundaries and T029 declarative reconciliation |
| US4 | T034 window transitions and T035 silence presentation |
| US5 | T038 grant contract and T039 multi-org recovery |

## Implementation strategy

Deliver Phases 1–3 as the owner-only MVP. Demonstrate a real push and rollout from one source before expanding the read surfaces. Deliver incident investigation and recovery next, followed by opt-in windows and authorized fan-out. For each increment, land the gated backend contract and workers before the separate frontend change. Validate each story at its checkpoint. Terraform lifecycle acceptance requires the separately versioned Grafana provider.
