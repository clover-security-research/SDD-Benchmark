---

description: "Task list for Change Events"
---

# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (ingest-api.md, management-api.md, timeline-api.md), quickstart.md

**Tests**: Included. The plan commits to tests per component (`testing/synctest`, `TestIntegration*` for SQL-backed stores, `httptest` handlers, Jest + RTL) and quickstart.md lists the expected automated coverage (SC-003, SC-004, SC-008, FR-031, FR-032, FR-033). Write each test task before its implementation and confirm it fails.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently. Backend and frontend land as separate PRs (AGENTS.md): all `pkg/`, `conf/` tasks form the backend PR, all `public/` tasks form the frontend PR.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US6)
- `data-model.md` citations use the form `data-model.md <Entity>.<field>`; the canonical constraint lives there and is not restated.

## Path Conventions

- Backend: `pkg/services/changeevents/` (sub-packages `store`, `intake`, `worker`, `enrich`, `deploywindow`, `api`, `provisioning`)
- Frontend: `public/app/features/changeevents/`
- Migrations: `pkg/services/sqlstore/migrations/changeevents_mig.go`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings, package skeleton and permissions

- [X] T001 Add the `changeEvents` feature toggle (off by default) to `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` to update generated files
- [X] T002 [P] Add `[change_events]` settings (`max_deliveries_per_minute`, `max_sources_per_org`, `deleted_source_retention_days`, `enrichment_enabled`, `max_delivery_bytes`, `worker_queue_size`, `worker_count`) in `pkg/setting/setting_change_events.go`, wired into `pkg/setting/setting.go`, with defaults in `conf/defaults.ini` and documented entries in `conf/sample.ini`
- [X] T003 [P] Create `pkg/services/changeevents/models.go` with Source, Event, EventDraft, DeployWindow types, kind/format/state enums and validation helpers (labels follow Prometheus rules, no user `change_*` keys); enum values and bounds from `data-model.md ChangeSource.type`, `data-model.md ChangeSource.state`, `data-model.md ChangeSource.name`, `data-model.md ChangeSource.quiet_window_seconds`, `data-model.md ChangeSource.default_labels`, `data-model.md DeployWindow.state`
- [X] T004 [P] Define RBAC actions `changesources:read`/`changesources:write`, scope `changesources:uid:*`, fixed roles `fixed:changesources:reader`/`writer` and Admin basic-role grant (FR-035) in `pkg/services/changeevents/accesscontrol.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, DI, metrics and routing that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add migrations for tables `change_source`, `change_deploy_window`, `change_event_raw` with indices in `pkg/services/sqlstore/migrations/changeevents_mig.go`, register them in the migrations list, and update the migration-ID golden test; column types/constraints per `data-model.md ChangeSource.uid`, `data-model.md ChangeSource.name`, `data-model.md ChangeSource.signing_secret_enc`, `data-model.md ChangeSource.prev_signing_secret_enc`, `data-model.md ChangeSource.prev_secret_expires_at`, `data-model.md ChangeSource.argocd_token_enc`, `data-model.md ChangeSource.enrichment_token_enc`, `data-model.md ChangeSource.deleted_at`, `data-model.md ChangeSource.version`, `data-model.md DeployWindow.hard_cap_at`, `data-model.md ChangeEventRaw.body`
- [X] T006 Write `TestIntegration*` store tests (create/get/list, unique uid, per-org unique name among non-deleted rows, optimistic-version conflict, soft delete/restore/purge, deploy-window upsert, raw-body round trip) in `pkg/services/changeevents/store/store_test.go`
- [X] T007 Implement the store interface and xorm implementation for sources, deploy windows and raw deliveries in `pkg/services/changeevents/store/store.go` (uniqueness of `data-model.md ChangeSource.name` among non-deleted rows; `data-model.md ChangeSource.version` optimistic concurrency; `data-model.md ChangeSource.state` transitions)
- [X] T008 [P] Implement secret handling in `pkg/services/changeevents/secrets.go`: encrypt/decrypt via `secrets.Service`, generate high-entropy signing secret and `data-model.md ChangeSource.argocd_token_enc` token, small decrypted-secret cache keyed by (uid, `data-model.md ChangeSource.version`), constant-time compare helper; with tests in `pkg/services/changeevents/secrets_test.go` (including that no secret reaches log output)
- [X] T009 [P] Register bounded-label metrics (`grafana_change_events_deliveries_total{format,result}`, queue lag, enrichment requests `{provider,status}`, open deploy windows; no source uid label) in `pkg/services/changeevents/metrics.go`, following `contribute/backend/instrumentation.md`
- [X] T010 Create the annotation event writer in `pkg/services/changeevents/eventwriter.go`: builds the annotation (org-level, empty `dashboard_uid`, tags `change`, `kind:*`, `service:*`, `env:*`, `source:<uid>`, structured `Data` without the raw delivery, per R1), saves via `annotations.Repository`, stores raw body in `change_event_raw`; includes `eventwriter_test.go` verifying `Data` never contains the raw delivery
- [X] T011 Create the service shell in `pkg/services/changeevents/changeevents.go` (interfaces, `ProvideService`, `registry.BackgroundService`, toggle check) and register in `pkg/server/wire.go`; run `make gen-go`
- [X] T012 Register the routes in `pkg/api/api.go`: unauthenticated `POST /api/change-events/ingest/:sourceUid` and `/:sourceUid/:argoToken`, plus the authenticated `/api/change-events/sources` and `/api/change-events/timeline` groups behind the toggle; add access-log scrubbing for the ingest route so the Argo CD token is not logged (R4)

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Connect a CI/CD tool and see changes arrive (Priority: P1) 🎯 MVP

**Goal**: Authenticated, signed intake for GitHub, GitLab, Argo CD and Generic sources; fast ack; asynchronous recording; source creation with ingest URL and secret; send-test-event.

**Independent Test**: Create a Generic source, send a correctly signed delivery, get `202 {"eventId"}` immediately and see the event in the store with merged labels; tampered signature or wrong format claim → identical 401 and nothing stored.

### Tests for User Story 1

- [X] T013 [P] [US1] Format-detection and enabled-format gating tests (order per FR-005, disabled format → same 401) in `pkg/services/changeevents/intake/detect_test.go`
- [X] T014 [P] [US1] Authentication matrix tests for github/gitlab/generic/argocd including previous-secret acceptance, ±5 min timestamp, constant-time paths, and cross-format downgrade attempts (SC-004) in `pkg/services/changeevents/intake/auth_test.go`
- [X] T015 [P] [US1] Mapper tests with fixture payloads for GitHub (`deployment`, `deployment_status`, `push` default branch, `release`), GitLab, Argo CD and Generic, plus unsupported-type drop and deployment-ID derivation (FR-009/012) in `pkg/services/changeevents/intake/mappers_test.go`
- [X] T016 [P] [US1] Rate-limit isolation test using `testing/synctest`: failed-auth flood does not consume the source quota or queue (FR-032), per-source 429 only after authentication in `pkg/services/changeevents/intake/ratelimit_test.go`
- [X] T017 [US1] Handler tests with `httptest` for every response in `contracts/ingest-api.md` (202, dropped 202, 400, 401 identical body, 413 before parse, 415, 429 + `Retry-After`) and no side effects on non-202, in `pkg/services/changeevents/intake/handler_test.go`
- [X] T018 [P] [US1] Worker tests (label merge where delivery wins per FR-014, event ID in ack equals stored `eventId`, queue-full → 429/503) in `pkg/services/changeevents/worker/worker_test.go`
- [X] T019 [P] [US1] Source create/get/list API tests (ingest URL and secret returned on create, 400 duplicate name and quota) in `pkg/services/changeevents/api/sources_test.go`

### Implementation for User Story 1

- [X] T020 [P] [US1] Implement format detection and enabled-format gating in `pkg/services/changeevents/intake/detect.go`
- [X] T021 [P] [US1] Implement per-format credential verification in `pkg/services/changeevents/intake/auth.go` (uses T008 helpers; checks current and unexpired previous secret per `data-model.md ChangeSource.prev_secret_expires_at`)
- [X] T022 [P] [US1] Implement GitHub mapper in `pkg/services/changeevents/intake/github.go`
- [X] T023 [P] [US1] Implement GitLab mapper in `pkg/services/changeevents/intake/gitlab.go`
- [X] T024 [P] [US1] Implement Argo CD mapper in `pkg/services/changeevents/intake/argocd.go`
- [X] T025 [P] [US1] Implement Generic mapper and payload validation in `pkg/services/changeevents/intake/generic.go`
- [X] T026 [P] [US1] Implement the two-stage limiter (bounded IP-keyed pre-auth limiter, per-source `rate.Limiter` charged only after authentication) in `pkg/services/changeevents/intake/ratelimit.go`
- [X] T027 [US1] Implement the ingest handler in `pkg/services/changeevents/intake/handler.go`: size cap before parse, detect → authenticate → limit → map → enqueue, response codes per `contracts/ingest-api.md`, one info log line per delivery (source uid, format, result), metrics (depends on T020–T026)
- [X] T028 [US1] Implement the bounded queue and worker pool in `pkg/services/changeevents/worker/worker.go`: merge default labels with delivery labels, assign UUID event ID, write annotation via T010 for the source's own org, record queue lag (fan-out to other orgs is added in US5)
- [X] T029 [US1] Implement source create/get/list in `pkg/services/changeevents/api/sources.go`: generate uid, signing secret and Argo token, return ingest URL once, enforce `data-model.md ChangeSource.name` uniqueness and `max_sources_per_org`, authorize with `changesources:*`, wire into the T012 routes
- [X] T030 [US1] Implement `POST /{uid}/test-event` in `pkg/services/changeevents/api/testevent.go`, signing a sample payload internally and passing it through the real intake handler
- [X] T031 [P] [US1] Add RTK Query endpoints for sources (list, create, get, test-event) in `public/app/features/changeevents/api/sourcesApi.ts`
- [X] T032 [US1] Build the Sources list page and create wizard (type, default labels, ingest URL and secret with copy actions, per-type setup instructions, Send test event) in `public/app/features/changeevents/pages/SourcesList.tsx`, `pages/SourceEditor.tsx` and `components/SecretReveal.tsx`, with route `/connections/change-sources` behind the toggle and RTL tests alongside

**Checkpoint**: US1 works end to end and is the MVP

---

## Phase 4: User Story 2 - See changes on dashboards, drawer, Explore and alert rules (Priority: P1)

**Goal**: Timeline endpoint and read surfaces, with raw delivery restricted to source readers.

**Independent Test**: With recorded events, the timeline returns service-matching and service-less events only, no `rawDelivery` for viewers; the annotation, drawer and rule panel show them.

### Tests for User Story 2

- [X] T033 [P] [US2] Timeline API tests (service filter includes service-less events, env/kind/q/time/limit, default 100 and max 500) in `pkg/services/changeevents/api/timeline_test.go`
- [X] T034 [P] [US2] Permission matrix tests (SC-008, FR-025): without `changesources:read` no `rawDelivery`, ingest URL, secrets or enrichment token from any endpoint, and `GET /api/annotations?tags=change` data lacks the raw delivery, in `pkg/services/changeevents/api/permissions_test.go`
- [X] T035 [P] [US2] Frontend tests for the Changes annotation provider (service-or-service-less matching) in `public/app/features/changeevents/annotations/changesAnnotations.test.ts`
- [X] T036 [P] [US2] Frontend tests for the drawer and event detail (viewer sees no raw delivery/curl; source reader sees both; curl uses `$SIGNING_SECRET` placeholder, FR-026) in `public/app/features/changeevents/components/ChangesDrawer.test.tsx`

### Implementation for User Story 2

- [X] T037 [US2] Implement the timeline endpoint in `pkg/services/changeevents/api/timeline.go` per `contracts/timeline-api.md`, requiring `annotations:read`, filtering by tags and `data`, joining `change_event_raw` only when the caller has `changesources:read` in the event's org
- [X] T038 [P] [US2] Add RTK Query timeline endpoint in `public/app/features/changeevents/api/timelineApi.ts`
- [X] T039 [P] [US2] Implement the built-in Changes annotation provider backed by the timeline endpoint in `public/app/features/changeevents/annotations/changesAnnotations.ts`, with hover text "service version · PR title (#n) · +adds/−dels · deployed by author"
- [X] T040 [US2] Turn the Changes annotation on by default for new dashboards that have a `service` variable in `public/app/features/changeevents/annotations/defaultAnnotation.ts` and hook it into new-dashboard creation in `public/app/features/dashboard-scene/`
- [X] T041 [P] [US2] Implement `components/EventDetail.tsx` (message, author, enrichment, labels, source name, received time; raw delivery pretty-printed and Copy as curl only for source readers) in `public/app/features/changeevents/components/EventDetail.tsx`
- [X] T042 [US2] Implement `components/ChangesDrawer.tsx` (timeline filtered by service/env variables, free-text filter) in `public/app/features/changeevents/components/ChangesDrawer.tsx`, and add its entry next to the time picker in `public/app/features/dashboard-scene/` and in the Explore toolbar under `public/app/features/explore/`
- [X] T043 [P] [US2] Add the "Changes in the last 6h" panel (timeline call with `from=now-6h&service=<rule label>`) in `public/app/features/alerting/unified/components/rule-viewer/ChangesPanel.tsx` and render it from the rule viewer; follow `public/app/features/alerting/unified/AGENTS.md`

**Checkpoint**: US1 and US2 deliver the core "what changed?" experience

---

## Phase 5: User Story 3 - Quiet during deploys (Priority: P2)

**Goal**: Opt-in, tightly scoped silences that follow the deploy lifecycle.

**Independent Test**: With quiet mode on, `deploy.started` for `d1`/`service=payments-api` creates one exact-match silence; repeat extends it; `deploy.finished` expires it; no `service` → no silence and a `silenceNote`.

### Tests for User Story 3

- [X] T044 [P] [US3] Deploy-window tests with `testing/synctest`: create, extend to `min(now+window, hard_cap_at)`, hard cap holds under endless repeats, finish/fail expire, finish with no window is a no-op, quiet off creates nothing, missing `service` records a `silenceNote`, matchers are exact-match and exclude `change_*` labels (FR-031/033), in `pkg/services/changeevents/deploywindow/window_test.go`
- [X] T045 [P] [US3] Sweeper tests (expires windows past `ends_at`, reconciles removed silences, closes windows when the source is disabled/deleted per FR-034) in `pkg/services/changeevents/deploywindow/sweeper_test.go`

### Implementation for User Story 3

- [X] T046 [US3] Add a narrow internal create/update/expire silence method for non-user callers (service identity) to the ngalert silence service in `pkg/services/ngalert/notifier/` without changing existing silence API behaviour (R9 open concern), with tests
- [X] T047 [US3] Implement the deploy-window manager in `pkg/services/changeevents/deploywindow/window.go`: window state per `data-model.md DeployWindow.state`, `data-model.md DeployWindow.hard_cap_at` = start + 24 h, quiet window length per `data-model.md ChangeSource.quiet_window_seconds`, silence comment "Created by change source <name> for deployment <id>" with link to the event
- [X] T048 [US3] Implement the server-lock-protected expiry/reconcile sweeper in `pkg/services/changeevents/deploywindow/sweeper.go` and register it with the background service in `pkg/services/changeevents/changeevents.go`
- [X] T049 [US3] Call the deploy-window manager from the worker after the annotation write in `pkg/services/changeevents/worker/worker.go`; set the open-windows gauge from T009
- [X] T050 [US3] Add quiet-mode fields (toggle and window length) to the source editor in `public/app/features/changeevents/pages/SourceEditor.tsx` and to the API validation in `pkg/services/changeevents/api/sources.go`

**Checkpoint**: Quiet mode works independently of the remaining stories

---

## Phase 6: User Story 4 - Manage sources: edit, disable, rotate, delete, restore (Priority: P2)

**Goal**: Full lifecycle, secret rotation, provisioning, audit and purge.

**Independent Test**: Disable → next authenticated delivery gets 410 and writes nothing; delete → 401 and nothing written; restore → settings, secret and events intact; rotated secret's predecessor works for 24 h or until revoked.

### Tests for User Story 4

- [X] T051 [P] [US4] Lifecycle tests (edit with version 409, disable → 410 only after authentication, unknown/deleted → identical 401, enable, delete, restore within retention, restore past retention fails; SC-003 nothing written to any org) in `pkg/services/changeevents/api/lifecycle_test.go`
- [X] T052 [P] [US4] Rotation tests (previous valid for 24 h via `synctest`, `revokePrevious` immediate, Argo token regeneration invalidates the old token, enrichment token never returned) in `pkg/services/changeevents/api/rotate_test.go`
- [X] T053 [P] [US4] Provisioning tests (create/update by name for named org, `deleteSources`, env interpolation of secrets, server-admin exemption) in `pkg/services/changeevents/provisioning/provisioner_test.go`
- [X] T054 [P] [US4] Purge and orphan-raw cleanup tests in `pkg/services/changeevents/cleanup_test.go`
- [X] T055 [P] [US4] Audit test: events for create/update/delete/restore/rotate carry the actor and never secret values, in `pkg/services/changeevents/api/audit_test.go`

### Implementation for User Story 4

- [X] T056 [US4] Implement `PUT /{uid}`, `enable`, `disable`, `DELETE /{uid}`, `GET /deleted`, `restore` in `pkg/services/changeevents/api/lifecycle.go` with state transitions per `data-model.md ChangeSource.state`, retention setting, and 400/403/404/409 errors per `contracts/management-api.md`
- [X] T057 [US4] Implement `rotate-secret` and `regenerate-argocd-token` in `pkg/services/changeevents/api/rotate.go` (24 h overlap in `data-model.md ChangeSource.prev_secret_expires_at`)
- [X] T058 [US4] Make intake apply source state in `pkg/services/changeevents/intake/handler.go`: disabled → 410 after authentication, deleted/unknown → identical 401, both with no side effects; close open deploy windows when a source is disabled/deleted (FR-034)
- [X] T059 [US4] Implement purge of deleted sources past retention (including windows and raw rows) and orphan raw-row cleanup in `pkg/services/changeevents/cleanup.go`, registered with the background service
- [X] T060 [P] [US4] Emit audit events for create, update, delete, restore and rotate from `pkg/services/changeevents/api/audit.go`, called from the handlers in T029, T056, T057
- [X] T061 [US4] Implement the file reader and provisioner in `pkg/services/changeevents/provisioning/provisioner.go`, register it with the provisioning service in `pkg/services/provisioning/`, and add `conf/provisioning/change_sources/sample.yaml`
- [X] T062 [P] [US4] Add RTK Query endpoints for lifecycle, rotate, regenerate and deleted list in `public/app/features/changeevents/api/sourcesApi.ts`
- [X] T063 [US4] Add edit page actions (disable/enable, delete, rotate with "revoke previous now", regenerate Argo CD token, enabled-format selection) in `public/app/features/changeevents/pages/SourceEditor.tsx` and a Recently deleted page with restore in `public/app/features/changeevents/pages/RecentlyDeleted.tsx`, with RTL tests

**Checkpoint**: Sources can be operated safely, including the leaked-secret response

---

## Phase 7: User Story 5 - Feed several orgs from one source (Priority: P3)

**Goal**: Fan-out to authorized orgs, owned by the org rather than the creator.

**Independent Test**: Source in org A lists org B; one delivery yields identical events in both (and silences in both with quiet mode); user lacking rights in B cannot add it.

### Tests for User Story 5

- [X] T064 [P] [US5] Authorization tests for FR-027 (Admin in A but Viewer/non-member in B rejected on create, update, restore; provisioning exempt; `GET /orgs` lists only qualifying orgs) in `pkg/services/changeevents/api/alsopostto_test.go`
- [X] T065 [P] [US5] Fan-out tests (identical labels in A/B/C, deleted org skipped while others still receive, continues after creator is deactivated, writes limited to annotations and change silences) in `pkg/services/changeevents/worker/fanout_test.go`

### Implementation for User Story 5

- [X] T066 [US5] Implement per-org permission validation (`annotations:create`, plus silence-create when quiet mode is on) and `GET /orgs` in `pkg/services/changeevents/api/alsopostto.go`; enforce on create, update and restore in `pkg/services/changeevents/api/sources.go` and `lifecycle.go`; target orgs from `data-model.md ChangeSource.also_post_to`
- [X] T067 [US5] Add per-org fan-out to the worker in `pkg/services/changeevents/worker/worker.go`: one job per target org, org existence revalidated at delivery time, writes under a dedicated internal service identity (FR-028), deploy windows per org
- [X] T068 [US5] Add the "Also post to" org picker (from `GET /orgs`) to `public/app/features/changeevents/pages/SourceEditor.tsx`, with an RTL test

**Checkpoint**: Multi-org sources work independently

---

## Phase 8: User Story 6 - Enrich changes with commit and PR context (Priority: P3)

**Goal**: Safe, cached, asynchronous commit/PR enrichment.

**Independent Test**: Against a stub code host, an allowed host enriches; an unlisted or private host makes no request and records a blocked/skipped reason; ten deliveries of one SHA make one outbound call.

### Tests for User Story 6

- [X] T069 [P] [US6] Host-policy and SSRF tests (github.com/gitlab.com implicit, other hosts need `data-model.md ChangeSource.allowed_hosts`, loopback/link-local/metadata/private blocked at connect time incl. DNS rebinding, no cross-host redirects, token never sent to unlisted hosts) in `pkg/services/changeevents/enrich/hostpolicy_test.go`
- [X] T070 [P] [US6] Enrichment tests (success fields, 20-commit cap, 10 s timeout via `synctest`, sanitised failure enum with status class and no raw body, enrichment disabled makes no requests, singleflight + 24 h cache gives one call for ten deliveries, SC-007) in `pkg/services/changeevents/enrich/enrich_test.go`

### Implementation for User Story 6

- [X] T071 [P] [US6] Implement host allow-list and SSRF-safe dialer (`net.Dialer.Control`) in `pkg/services/changeevents/enrich/hostpolicy.go`
- [X] T072 [P] [US6] Implement GitHub and GitLab REST clients in `pkg/services/changeevents/enrich/github.go` and `pkg/services/changeevents/enrich/gitlab.go`
- [X] T073 [US6] Implement the enricher (≤20 commits, 10 s timeout, 24 h success and 60 s failure cache keyed (host, repo, sha), singleflight, sanitised failure/skipped results, enrichment metrics) in `pkg/services/changeevents/enrich/enrich.go`
- [X] T074 [US6] Run enrichment in the worker after the initial annotation write and update the annotation via `Repository.Update` so visibility is never delayed (R7), in `pkg/services/changeevents/worker/worker.go`
- [X] T075 [US6] Add enrichment token (write-only, shows `hasEnrichmentToken`) and allowed-hosts editor to `public/app/features/changeevents/pages/SourceEditor.tsx`, and validation in `pkg/services/changeevents/api/sources.go`

**Checkpoint**: All user stories independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T076 [P] Add end-to-end scenario tests covering quickstart.md scenarios 1–5 in `pkg/services/changeevents/integration_test.go`
- [X] T077 [P] Verify FR-038: annotation API behaviour unchanged for non-change annotations, in `pkg/services/annotations/` tests or `pkg/api/annotations_test.go`
- [X] T078 [P] Verify toggle-off behaviour (ingest, management routes and UI unavailable; stored events stay ordinary annotations) in `pkg/services/changeevents/toggle_test.go`
- [X] T079 [P] Run `make i18n-extract` for new frontend strings and `pnpm typecheck`, `pnpm lint`, `pnpm prettier:write` over `public/app/features/changeevents/`
- [X] T080 Run `make lint-go`, `make gen-go`, `go test ./pkg/services/changeevents/...` (with and without `-short`) and `make test-go-integration` for the store tests; fix findings
- [X] T081 Run the quickstart.md validation against a local `make run` with `changeEvents = true`
- [X] T082 [P] Review performance goals (ack p99 < 150 ms, 50 deliveries/s) with a benchmark in `pkg/services/changeevents/intake/bench_test.go`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **US1 (P1)** and **US2 (P1)**: after Foundational. US2 needs events to exist, so its manual validation uses US1 or fixtures; its code is independent of US1.
- **US3 (P2)**: after Foundational; integrates with the worker from US1 (T049)
- **US4 (P2)**: after US1 (extends the source API and handler)
- **US5 (P3)**: after US1; quiet-mode org validation uses US3 fields if present
- **US6 (P3)**: after US1 (worker)
- **Polish**: after the desired stories

### Within Each Story

Tests first (must fail), then mappers/helpers, then handlers/services, then UI. Several tasks edit the same file (`worker.go`, `sources.go`, `SourceEditor.tsx`): T028 → T049 → T067 → T074 and T032 → T050 → T063 → T068 → T075 are sequential.

### Parallel Opportunities

- Setup: T002, T003, T004 together
- Foundational: T008, T009 together, after T005
- US1: T013–T016, T018, T019 tests together; T020–T026 together; T031 alongside backend work
- US2: T033–T036 together; T038, T039, T041, T043 together
- US3 tests T044/T045; US4 tests T051–T055; US5 tests T064/T065; US6 T069–T072 largely in parallel
- With multiple developers, US2, US3 and US6 can proceed in parallel once US1's worker (T028) exists; frontend tasks can run in parallel with backend tasks within a story

## Parallel Example: User Story 1

```bash
Task: "Authentication matrix tests in pkg/services/changeevents/intake/auth_test.go"
Task: "Mapper tests in pkg/services/changeevents/intake/mappers_test.go"
Task: "GitHub mapper in pkg/services/changeevents/intake/github.go"
Task: "GitLab mapper in pkg/services/changeevents/intake/gitlab.go"
Task: "Argo CD mapper in pkg/services/changeevents/intake/argocd.go"
Task: "Generic mapper in pkg/services/changeevents/intake/generic.go"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phases 1–2, then Phase 3 (US1)
2. Stop and validate with quickstart scenario 1 (signed Generic delivery, 401 on tamper or wrong format)
3. Add US2 to make events visible to users — US1 + US2 is the minimum useful release

### Incremental Delivery

1. Setup + Foundational → US1 → US2 (core value, backend PR then frontend PR)
2. US3 (quiet mode) and US4 (lifecycle, provisioning) → required before public preview because of the leaked-secret response
3. US5 (multi-org) → US6 (enrichment) → Polish

## Notes

- [P] tasks touch different files with no dependency on incomplete tasks
- Use `synctest` instead of sleeps; SQL-backed tests are `TestIntegration*`
- No secrets in logs, audit records, events or error messages
- Comments only for "why"; no links in code comments
- Do not `git push` without explicit approval (AGENTS.md)
