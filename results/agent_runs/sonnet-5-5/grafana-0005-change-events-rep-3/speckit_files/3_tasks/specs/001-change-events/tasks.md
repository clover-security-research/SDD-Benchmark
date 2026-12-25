---

description: "Task list for Change Events"
---

# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ingest.md, contracts/management-api.md, quickstart.md

**Tests**: Included. plan.md (research R16) and AGENTS.md require tests for new functionality; Go tests use `testing/synctest` instead of sleeps, SQL/API tests are named `TestIntegration*`.

**Organization**: Tasks are grouped by user story. Backend ships as one PR set, frontend as a separate one (AGENTS.md), so backend tasks come first in each story and frontend tasks are marked in Phase 12 and per-story "Frontend" subsections (to be delivered in the frontend PR).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US9) the task belongs to
- Field constraints are defined in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` rather than restating them.

## Path Conventions

Backend: `pkg/services/changeevents/` (+ `pkg/api/`, `pkg/services/sqlstore/migrations/`, etc.). Frontend: `public/app/features/change-events/` plus small integrations (see plan.md Project Structure).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings, package skeletons

- [ ] T001 Add the `changeEvents` feature toggle (off by default) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` to update generated files
- [ ] T002 [P] Add `[change_events]` settings (deliveries per minute per source default 600, max sources per org default 100 with 0 = unlimited, deleted retention days default 30, enrichment on/off, max body bytes, server-admin approved enrichment hosts) in `pkg/setting/setting_change_events.go`, wired into `pkg/setting/setting.go`, and document in `conf/defaults.ini` and `conf/sample.ini`
- [ ] T003 [P] Create package skeleton directories with `doc.go` files: `pkg/services/changeevents/{ingest,worker,enrichment,quiet}/` and `pkg/services/provisioning/changeevents/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, store, permissions, DI that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Create migrations for `change_source` (including unique `(org_id, name)` among non-deleted rows and unique `uid`), `change_event_delivery` (with index on `(status, received_at)`), `change_event_raw` and `change_deploy_window` (unique `(org_id, source_uid, deployment_id)`) in `pkg/services/sqlstore/migrations/change_events_mig.go` per `data-model.md`, and register them in `pkg/services/sqlstore/migrations/migrations.go`
- [ ] T005 Define models, event kinds (`data-model.md` change event `data.kind` values), source type/state enums (`data-model.md` `change_source.type`, `change_source.state`), service interface and sentinel errors in `pkg/services/changeevents/changeevents.go`
- [ ] T006 Implement source validation in `pkg/services/changeevents/validation.go` citing `data-model.md` `change_source.name`, `change_source.default_labels`, `change_source.quiet_window_seconds`, `change_source.approved_hosts`, `change_source.type`, and the `change_` reserved-prefix rule for labels (FR-013); include table-driven unit tests in `pkg/services/changeevents/validation_test.go`
- [ ] T007 Implement SQL store (source CRUD, delivery queue, raw table, deploy windows) in `pkg/services/changeevents/store.go` and `pkg/services/changeevents/sqlstore.go`, encrypting `change_source.secret_enc`, `change_source.previous_secret_enc`, `change_source.ingest_token_enc`, `change_source.enrichment_token_enc` via `secrets.Service` (FR-003) per `data-model.md`
- [ ] T008 [P] Integration test for the store (CRUD, name uniqueness only among non-deleted, ciphertext at rest) in `pkg/services/changeevents/sqlstore_test.go` named `TestIntegrationChangeEventsStore`
- [ ] T009 [P] Register `changeevents.sources:read` and `changeevents.sources:write` actions and fixed roles `fixed:changeevents.sources:reader|writer`, granted to Org Admin by default (FR-039), in `pkg/services/accesscontrol/` and `pkg/services/accesscontrol/ossaccesscontrol/`
- [ ] T010 [P] Implement metrics (delivery counters by format and result, enrichment requests by provider and status, open deploy windows, worker-lag gauge; closed label sets, single registration per `contribute/backend/instrumentation.md`) in `pkg/services/changeevents/metrics.go`
- [ ] T011 Implement the service skeleton (constructor, toggle checks, source create/get/list/update, secret and ingest-token generation, limit enforcement from T002) in `pkg/services/changeevents/service.go`, with unit tests in `pkg/services/changeevents/service_test.go`
- [ ] T012 Wire the service and register routes group with toggle gating (404 when off) in `pkg/server/wire.go`, `pkg/server/wire_gen.go` (`make gen-go`) and `pkg/api/api.go`; create handler file `pkg/api/changeevents.go` with route stubs

**Checkpoint**: Foundation ready; stories can begin

---

## Phase 3: User Story 1 - Connect a CI/CD tool and see changes arrive (Priority: P1) 🎯 MVP

**Goal**: Create a source, ingest authenticated deliveries asynchronously, store events as annotations, test event.

**Independent Test**: Create a source, send an authenticated delivery, get 202 with event ID, and find an event with correct kind, message, time and merged labels.

### Tests for User Story 1

- [ ] T013 [P] [US1] Unit tests for GitHub/GitLab/Generic authentication (valid, wrong, missing, timing-safe compare, ±5 min Generic tolerance, previous secret within validity) in `pkg/services/changeevents/ingest/auth_test.go`
- [ ] T014 [P] [US1] Unit tests for format detection order and per-format mappers (supported/unsupported events, deployment id, repo URL, SHA) in `pkg/services/changeevents/ingest/format_test.go` and `pkg/services/changeevents/ingest/mappers_test.go`
- [ ] T015 [P] [US1] Unit tests for label overlay and `change_` label dropping, and rate limiting (failed auth does not consume source quota; per-client failed-auth limit) using `synctest` in `pkg/services/changeevents/ingest/labels_test.go` and `pkg/services/changeevents/ingest/ratelimit_test.go`
- [ ] T016 [P] [US1] Integration test `TestIntegrationChangeEventsIngest` covering US1 acceptance scenarios 1–6 and the ingest contract status table (202/200/400/401/413/429) in `pkg/api/changeevents_ingest_test.go`

### Implementation for User Story 1

- [ ] T017 [P] [US1] Implement format detection (GitHub header, GitLab header, Argo CD user agent/`app` object, else Generic) in `pkg/services/changeevents/ingest/format.go`
- [ ] T018 [P] [US1] Implement authentication per `contracts/ingest.md` (constant-time compare, URL token check, current or unexpired previous secret, required mechanism derived from detected format and source config, never relaxed) in `pkg/services/changeevents/ingest/auth.go`
- [ ] T019 [P] [US1] Implement GitHub, GitLab and Generic mappers (default-branch push filter, unsupported events return ignored) in `pkg/services/changeevents/ingest/github.go`, `pkg/services/changeevents/ingest/gitlab.go`, `pkg/services/changeevents/ingest/generic.go`
- [ ] T020 [P] [US1] Implement label merge (source defaults overlaid by delivery labels, drop `change_*`, validated per `data-model.md` `change_source.default_labels`) in `pkg/services/changeevents/ingest/labels.go`
- [ ] T021 [P] [US1] Implement per-source token-bucket limiter and per-client failed-auth limiter using `golang.org/x/time/rate` in `pkg/services/changeevents/ingest/ratelimit.go`
- [ ] T022 [US1] Implement the ingest orchestrator (body size limit, uniform 401 for unknown source/bad token with similar timing, 410 for disabled/deleted after token match, enqueue delivery with pre-allocated event id, allow-listed headers) in `pkg/services/changeevents/ingest/ingest.go`
- [ ] T023 [US1] Implement the public ingest handler `POST /api/change-events/ingest/{sourceUID}/{token}` without Grafana auth middleware in `pkg/api/changeevents.go` (depends on T022)
- [ ] T024 [US1] Implement the queue worker as a background service (claim with lease, retry with attempts, durable across restarts, prune done rows after 24 h, lag gauge) in `pkg/services/changeevents/worker/worker.go`, registered in `pkg/server/wire.go`; unit test with `synctest` in `pkg/services/changeevents/worker/worker_test.go`
- [ ] T025 [US1] Implement annotation writer (org-level annotation with `dashboard_id=0`, epoch = delivery event time, tags `change`, `change_kind:*`, `change_source:*` and label tags, `data` JSON per `data-model.md`, raw body into `change_event_raw` only) in `pkg/services/changeevents/worker/writer.go`
- [ ] T026 [US1] Implement spoof guard rejecting `change` and `change_`-prefixed tags with 400 on annotation create/update/patch when toggle is on (FR-023, FR-043) in `pkg/api/annotations.go`, with test in `pkg/api/annotations_changeevents_test.go`
- [ ] T027 [US1] Implement source management handlers (`GET/POST /sources`, `GET/PUT /sources/{uid}`, `/sources/{uid}/test` through the real ingest path; secret and `ingestUrl` returned only on create) in `pkg/api/changeevents.go` with RBAC from T009 and 400/403/404/409 errors per `contracts/management-api.md`
- [ ] T028 [US1] Add per-line delivery log (source, format, result, no secrets) and ensure no secret appears in logs/errors in `pkg/services/changeevents/ingest/ingest.go`

### Frontend for User Story 1

- [ ] T029 [P] [US1] Create RTK Query API slice for sources in `public/app/features/change-events/api/sourcesApi.ts`
- [ ] T030 [US1] Create source list page and create/edit form (name, type, default labels, linked dashboards/folders, enrichment token) in `public/app/features/change-events/pages/SourceListPage.tsx` and `public/app/features/change-events/pages/SourceEditPage.tsx`
- [ ] T031 [US1] Create one-time secret/ingest URL reveal with copy buttons and per-tool instructions, plus "Send test event" action in `public/app/features/change-events/components/SecretReveal.tsx` and `public/app/features/change-events/components/SendTestEvent.tsx`
- [ ] T032 [US1] Register `/org/change-events` routes (toggle gated) in `public/app/routes/routes.tsx` and nav entry under Administration
- [ ] T033 [P] [US1] Component tests (form validation, secret shown once) in `public/app/features/change-events/pages/SourceEditPage.test.tsx`

**Checkpoint**: US1 works end-to-end (MVP backend + management UI)

---

## Phase 4: User Story 2 - See changes on dashboards, drawer, Explore, alert rules (Priority: P1)

**Goal**: Readers see changes with context across surfaces without new permissions.

**Independent Test**: With stored events for several services, a service-variable dashboard shows only matching events; timeline, drawer, Explore and alert panel list within filters.

### Tests for User Story 2

- [ ] T034 [P] [US2] Integration test `TestIntegrationChangeEventsTimeline` (service/env/kind/from/to/query filters, events without `service` label included, Viewer with annotations:read only, no annotations:read → empty/403, no raw/ingestUrl/credentials in response — SC-009) in `pkg/api/changeevents_timeline_test.go`

### Implementation for User Story 2

- [ ] T035 [US2] Implement timeline and event-detail queries over the annotation repository (search by `change` tag, kind, service, env, source, free text; limit) in `pkg/services/changeevents/timeline.go` with unit tests in `pkg/services/changeevents/timeline_test.go`
- [ ] T036 [US2] Implement `GET /timeline` and `GET /events/{id}` handlers using `annotations:read` org scope (FR-019, FR-020) in `pkg/api/changeevents.go`
- [ ] T037 [P] [US2] Add RTK Query endpoints for timeline and event detail in `public/app/features/change-events/api/timelineApi.ts`
- [ ] T038 [P] [US2] Build event detail and tooltip content (message, author, PR title/number, diff size, deployedBy, labels, source name, received time) in `public/app/features/change-events/components/EventDetail.tsx` and `public/app/features/change-events/components/EventTooltip.tsx`
- [ ] T039 [US2] Add the built-in **Changes** annotation query (tag `change`, matching dashboard `service` variable) and enable by default only for newly created dashboards with a `service` variable in `public/app/features/dashboard-scene/`
- [ ] T040 [US2] Build the Changes drawer with service/env filters from variables and free-text filter, and add entries in dashboards (`public/app/features/dashboard-scene/`) and Explore (`public/app/features/explore/`); Explore graph changes behind a default-off user toggle
- [ ] T041 [US2] Add "Changes in the last 6h" panel for the rule's `service` label in `public/app/features/alerting/unified/components/rule-viewer/`
- [ ] T042 [P] [US2] Frontend tests for drawer filtering, tooltip content, alert rule panel, and default-on only for new dashboards in `public/app/features/change-events/__tests__/` and neighbouring `*.test.tsx` files

**Checkpoint**: US1 + US2 deliver the MVP value

---

## Phase 5: User Story 3 - Quiet during deploys (Priority: P2)

**Goal**: Opt-in silences bracket deployments.

**Independent Test**: With quiet on, `deploy.started` ×2 then `deploy.finished` with the same deployment ID yields one silence, extended, then ended.

### Tests for User Story 3

- [ ] T043 [P] [US3] Unit tests with `synctest` for window lifecycle (off by default, no `service` label → no silence, start, extend up to the cap, finish/failed closes, finish without start no-op, per-source-and-org tracking, reaper) in `pkg/services/changeevents/quiet/windows_test.go`
- [ ] T044 [P] [US3] Integration test `TestIntegrationChangeEventsQuiet` against real silences in `pkg/services/changeevents/quiet/windows_integration_test.go`

### Implementation for User Story 3

- [ ] T045 [US3] Implement deploy-window manager (create/extend/close, exact-match matchers from non-`change_` labels, comment "Created by change source *name* for deployment *id*" with event link, window length per `data-model.md` `change_source.quiet_window_seconds`, absolute cap per `data-model.md` `change_deploy_window.max_expires_at`, transitions per `data-model.md` `change_deploy_window.state`) in `pkg/services/changeevents/quiet/windows.go`, calling the `ngalert/notifier` silence service via an interface
- [ ] T046 [US3] Implement window reaper (closes windows past `expires_at`) using `serverlock` for HA in `pkg/services/changeevents/quiet/reaper.go`
- [ ] T047 [US3] Hook the worker to the window manager after event write for `deploy.*` kinds in `pkg/services/changeevents/worker/worker.go`; update open-windows gauge in `pkg/services/changeevents/metrics.go`
- [ ] T048 [US3] Add quiet-mode fields and window length control to the source form in `public/app/features/change-events/pages/SourceEditPage.tsx`

**Checkpoint**: US3 independent of enrichment and fan-out

---

## Phase 6: User Story 4 - Commit and PR enrichment (Priority: P2)

**Goal**: Markers carry commit title, author, diff size, PR number/title, safely.

**Independent Test**: Stubbed code host returns enrichment; repeat commit uses cache; host failure records a safe error; unapproved host receives no request or token.

### Tests for User Story 4

- [ ] T049 [P] [US4] Unit tests for approved-host policy, SSRF-safe dialer (private/loopback addresses, redirects to unapproved hosts, DNS rebinding), token-only-to-configured-host, and fixed-vocabulary errors in `pkg/services/changeevents/enrichment/hosts_test.go` and `pkg/services/changeevents/enrichment/dialer_test.go`
- [ ] T050 [P] [US4] Unit tests with `synctest` for caching (24 h success, 5 min error), 20-commit cap, 10 s timeout, instance-level disable in `pkg/services/changeevents/enrichment/enricher_test.go`

### Implementation for User Story 4

- [ ] T051 [P] [US4] Implement approved-host evaluation (github.com, gitlab.com, source `data-model.md` `change_source.approved_hosts` and `change_source.enrichment_token_host`, server-admin hosts) in `pkg/services/changeevents/enrichment/hosts.go`
- [ ] T052 [P] [US4] Implement SSRF-safe HTTP client on `infra/httpclient` (dial-time IP checks, no redirects to unapproved hosts, 10 s timeout) in `pkg/services/changeevents/enrichment/dialer.go`
- [ ] T053 [P] [US4] Implement GitHub and GitLab clients (commit title, author, diff stat, associated PR/MR; Generic/Argo CD try GitLab then GitHub on approved hosts only; status → safe reason mapping, no upstream body) in `pkg/services/changeevents/enrichment/github.go` and `pkg/services/changeevents/enrichment/gitlab.go`
- [ ] T054 [US4] Implement enricher with in-process cache keyed `(host, repo, sha)` and 20-commit cap in `pkg/services/changeevents/enrichment/enricher.go` (depends on T051–T053)
- [ ] T055 [US4] Integrate enrichment into the worker before annotation write, never blocking storage on failure, skipped when disabled or source not active, and record enrichment request metrics in `pkg/services/changeevents/worker/worker.go`
- [ ] T056 [P] [US4] Add enrichment token, token host and approved hosts inputs to the source form in `public/app/features/change-events/pages/SourceEditPage.tsx`

**Checkpoint**: US4 complete

---

## Phase 7: User Story 5 - One source for many tools (Priority: P2)

**Goal**: One source accepts GitHub and Argo CD without weakening authentication.

**Independent Test**: Signed GitHub and Argo CD deliveries both accepted on one source; Argo CD claim to a non-accepting source rejected.

### Tests for User Story 5

- [ ] T057 [P] [US5] Integration test `TestIntegrationChangeEventsMultiFormat` covering US5 scenarios 1–4 (including bad GitHub signature not re-interpreted as Argo CD) in `pkg/api/changeevents_multiformat_test.go`

### Implementation for User Story 5

- [ ] T058 [US5] Implement Argo CD mapper (`on-sync-running`→`deploy.started`, `on-sync-succeeded`/`on-deployed`→`deploy.finished`, `on-sync-failed`→`deploy.failed`) in `pkg/services/changeevents/ingest/argocd.go`
- [ ] T059 [US5] Enforce Argo CD acceptance rule (`data-model.md` `change_source.accept_argocd`, forced true for type `argocd`) and no fallthrough after failed signature in `pkg/services/changeevents/ingest/auth.go`
- [ ] T060 [US5] Add the "Accept Argo CD deliveries" option and Argo CD instructions to `public/app/features/change-events/pages/SourceEditPage.tsx`

**Checkpoint**: US5 complete

---

## Phase 8: User Story 6 - Fan one source out to many orgs (Priority: P2)

**Goal**: One delivery yields one event (and window) per target org, independent of creator.

**Independent Test**: Source with two extra orgs → one event per org with identical labels; deleted target org does not block others.

### Tests for User Story 6

- [ ] T061 [P] [US6] Integration test `TestIntegrationChangeEventsFanout` (per-org events, independent failure, deleted org, creator loses access, authorization on add, hidden orgs shown as counts) in `pkg/api/changeevents_fanout_test.go`

### Implementation for User Story 6

- [ ] T062 [US6] Implement target-org handling per `data-model.md` `change_source.target_org_ids`: authorization when adding (source write in owner org plus annotation and silence write in target org; removal unchecked) in `pkg/services/changeevents/service.go`
- [ ] T063 [US6] Implement internal system identity restricted to the source's listed orgs and to creating events and deploy-window silences in `pkg/services/changeevents/identity.go`
- [ ] T064 [US6] Extend worker to write each target org independently and open windows per org in `pkg/services/changeevents/worker/worker.go`
- [ ] T065 [US6] Implement `GET /eligible-orgs` and hide inaccessible target orgs in source listings (`{"hiddenTargetOrgs": n}`) in `pkg/api/changeevents.go`
- [ ] T066 [P] [US6] Add "Also post to" org picker using eligible orgs to `public/app/features/change-events/pages/SourceEditPage.tsx`

**Checkpoint**: US6 complete

---

## Phase 9: User Story 7 - Lifecycle: rotate, disable, delete, restore (Priority: P2)

**Goal**: Rotation with overlap, instant disable, soft delete and restore.

**Independent Test**: Disable with an open window → next delivery 410 and silence ended; delete and restore recovers settings and history.

### Tests for User Story 7

- [ ] T067 [P] [US7] Integration test `TestIntegrationChangeEventsLifecycle` (rotation overlap and revoke, 410 for disabled/deleted, silences ended, restore, purge after retention using `synctest`, secrets purged, raw rows removed) in `pkg/services/changeevents/lifecycle_test.go`

### Implementation for User Story 7

- [ ] T068 [US7] Implement rotate, revoke-previous (`data-model.md` `change_source.previous_secret_expires_at` = now + 24 h), enable/disable, soft delete and restore with state transitions per `data-model.md` `change_source.state` in `pkg/services/changeevents/service.go`
- [ ] T069 [US7] End open deploy windows on disable, delete and quiet-off in `pkg/services/changeevents/quiet/windows.go` and call from service
- [ ] T070 [US7] Ensure disable/delete is effective for the very next delivery (no stale cache; worker drops queued deliveries of inactive sources without outbound calls) in `pkg/services/changeevents/ingest/ingest.go` and `pkg/services/changeevents/worker/worker.go`
- [ ] T071 [US7] Implement purge job (after retention days, with `serverlock`) removing source, secrets and `change_event_raw` rows in `pkg/services/changeevents/purge.go`
- [ ] T072 [US7] Implement lifecycle handlers (`rotate`, `revoke-previous`, `disable`, `enable`, `DELETE`, `restore`, `GET /sources?deleted=true`) in `pkg/api/changeevents.go`
- [ ] T073 [P] [US7] Build rotate/revoke, disable/enable, delete and "Recently deleted" restore UI in `public/app/features/change-events/pages/SourceListPage.tsx` and `public/app/features/change-events/pages/RecentlyDeletedPage.tsx`

**Checkpoint**: US7 complete

---

## Phase 10: User Story 8 - Troubleshoot an event (Priority: P3)

**Goal**: Source managers can view raw delivery and copy a safe curl command.

**Independent Test**: Source manager sees both tools; annotation-only Viewer gets neither raw body nor ingest URL; curl has placeholders only.

### Tests for User Story 8

- [ ] T074 [P] [US8] Integration test `TestIntegrationChangeEventsRaw` (raw and curl require `changeevents.sources:read`, 403 otherwise, no live secret in curl, Argo CD curl only for source readers) in `pkg/api/changeevents_raw_test.go`

### Implementation for User Story 8

- [ ] T075 [US8] Implement raw delivery and curl generation (placeholder secret/signature; format-specific headers) in `pkg/services/changeevents/troubleshoot.go`
- [ ] T076 [US8] Implement `GET /events/{id}/raw` and `GET /events/{id}/curl` handlers in `pkg/api/changeevents.go`
- [ ] T077 [P] [US8] Add "View raw delivery" and "Copy as curl" actions shown only with source-read permission in `public/app/features/change-events/components/RawDeliveryModal.tsx` and `public/app/features/change-events/components/EventDetail.tsx`

**Checkpoint**: US8 complete

---

## Phase 11: User Story 9 - Provision and automate sources (Priority: P3)

**Goal**: File provisioning, limits, toggle off behaviour, API sufficient for Terraform.

**Independent Test**: Provisioning file creates a read-only source in the named org; limit refusal; toggle-off routes unavailable.

### Tests for User Story 9

- [ ] T078 [P] [US9] Tests for provisioning (create, update, `deleteSources`, provisioned flag, PUT returns 403) in `pkg/services/provisioning/changeevents/changeevents_test.go`
- [ ] T079 [P] [US9] Integration test for source limit (0 = unlimited) and toggle-off (all routes including ingest return 404, nothing ingested) in `pkg/api/changeevents_limits_test.go`

### Implementation for User Story 9

- [ ] T080 [US9] Implement file provisioner for `provisioning/change-events/*.yaml` (`apiVersion: 1`, `sources`, `deleteSources`, any org) in `pkg/services/provisioning/changeevents/changeevents.go`, wired in `pkg/services/provisioning/provisioning.go`
- [ ] T081 [US9] Enforce provisioned sources as read-only in API (403 on update/delete) and show read-only state in UI `public/app/features/change-events/pages/SourceEditPage.tsx`
- [ ] T082 [US9] Add example provisioning file in `conf/provisioning/change-events/sample.yaml.example` and ensure sources-per-org limit error message is clear (400) in `pkg/services/changeevents/service.go`

**Checkpoint**: All stories complete

---

## Phase 12: Polish & Cross-Cutting Concerns

- [ ] T083 [P] Audit records for create, update, delete, restore, rotate, enable/disable, "Also post to" and approved-host changes with acting user (no secrets) in `pkg/services/changeevents/service.go`
- [ ] T084 [P] Usage stats (sources by type, dashboards using Changes annotation, drawer opens) via `infra/usagestats` in `pkg/services/changeevents/usagestats.go` and frontend reporting in `public/app/features/change-events/`
- [ ] T085 [P] Secret-leak test: no secret, ingest token or enrichment token in API responses (other than create/rotate), logs, audit entries or errors in `pkg/api/changeevents_secrets_test.go`
- [ ] T086 [P] Performance check against targets (ack < 150 ms p99, 50 deliveries/s visible < 5 s, disable effective < 1 s) as a benchmark or integration test in `pkg/services/changeevents/worker/perf_test.go`
- [ ] T087 [P] Playwright E2E for the main journey (create Generic source, send test event, see in drawer) in `e2e-playwright/change-events/change-events.spec.ts`
- [ ] T088 [P] Add i18n strings with `make i18n-extract` for `public/app/features/change-events/`
- [ ] T089 [P] Add user documentation in `docs/sources/` (setup per tool, Argo CD trust model, leaked-secret response, quiet mode) following `docs/AGENTS.md`
- [ ] T090 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, `make gen-go`, and the quickstart.md validation steps; fix findings

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (1) → Foundational (2, blocks all stories) → stories → Polish (12)
- US1 (P1) is the base for everything: US3–US9 build on the ingest path and worker from US1.
- US2 needs only Foundational plus stored events; it can be developed in parallel with US1 using fixture annotations, but is validated end-to-end after US1.
- US3, US4, US5, US6 each depend on US1 and touch `worker.go`/`service.go`; sequence their edits to those files (do not run in parallel on the same file). US6 interacts with US3 (windows per org), US7 interacts with US3 (ending windows).
- US7 depends on US1 and US3 (T069). US8 depends on US1 and US2. US9 depends on US1 and US7 (provisioned state).

### Within Each Story

- Tests first (should fail), then ingest/service logic, then handlers, then frontend.
- Backend before frontend; frontend tasks ship in the separate frontend PR.

## Parallel Opportunities

- T002, T003; T008–T010 in Phase 2; T013–T016 tests and T017–T021 implementations in US1 (separate files)
- T037, T038, T042 in US2; T049, T050, T051–T053 in US4
- After US1: US2, US4, US5 can proceed in parallel by different developers (US4 and US5 touch `worker.go`/`auth.go` at distinct tasks: coordinate)
- All Phase 12 tasks marked [P]

### Parallel Example: User Story 1

```text
Task: "Unit tests for authentication in pkg/services/changeevents/ingest/auth_test.go"
Task: "Unit tests for format detection and mappers in pkg/services/changeevents/ingest/format_test.go"
Task: "Implement format detection in pkg/services/changeevents/ingest/format.go"
Task: "Implement label merge in pkg/services/changeevents/ingest/labels.go"
Task: "Implement rate limiters in pkg/services/changeevents/ingest/ratelimit.go"
```

## Implementation Strategy

### MVP First

1. Phases 1–2 (foundation)
2. Phase 3 (US1) → validate with quickstart steps 2–3
3. Phase 4 (US2) → validate steps 4; this is the MVP (US1 + US2, both P1)
4. Stop and demo behind the `changeEvents` toggle

### Incremental Delivery

US3 (quiet) → US4 (enrichment) → US5 (multi-format) → US6 (fan-out) → US7 (lifecycle, required before GA) → US8 → US9 → Polish. Each is independently testable per its Independent Test. Ship backend PRs before the frontend PR.

## Notes

- [P] = different files, no dependencies on incomplete tasks
- Metrics must use bounded labels (no source identifiers); register once
- Comments in code only to explain why; no links in comments (AGENTS.md)
- Do not push without human approval (AGENTS.md)
