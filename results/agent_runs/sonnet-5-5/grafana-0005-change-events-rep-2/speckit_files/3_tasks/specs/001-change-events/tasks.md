---

description: "Task list for Change Events"
---

# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R16), data-model.md, contracts/ (delivery-endpoint, management-api, timeline-api), quickstart.md

**Tests**: Included. The plan and quickstart require unit, `TestIntegration*`, Jest/RTL and one Playwright flow, and AGENTS.md requires tests for new functionality (use `testing/synctest` for time-based Go logic; backend DB-matrix tests are named `TestIntegration*`).

**Organization**: Tasks are grouped by user story. Backend and frontend land as separate PRs (plan "Delivery Phasing"): backend tasks first, frontend tasks are marked `(frontend)`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: US1–US8 from spec.md
- Constraint citations: "`data-model.md` `Entity.field`" means the canonical rule in data-model.md applies; it is not restated here.

## Path Conventions

Backend: `pkg/services/changeevents/` (sub-packages `store`, `ingest`, `worker`, `enrich`, `quiet`), routes in `pkg/api/changeevents.go`. Frontend: `public/app/features/change-events/`. Paths per plan.md "Project Structure".

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and package skeleton

- [ ] T001 Add the `changeEvents` feature toggle (off by default, preview stage) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` to regenerate derived files
- [ ] T002 [P] Add the `[change_events]` settings section per research R16 (`deliveries_per_minute`, `max_sources_per_org`, `deleted_retention_days`, `enrichment_enabled`, `max_body_bytes`, `held_max_deliveries`, `held_max_bytes`, `worker_count`) in `pkg/setting/setting_change_events.go`, wire into `pkg/setting/setting.go`, and add documented defaults to `conf/defaults.ini` and `conf/sample.ini`
- [ ] T003 [P] Create package skeleton `pkg/services/changeevents/` with `models.go` (Source, Delivery, DeployWindow, Event DTOs, sentinel errors) and `service.go` (Service interface: CRUD, rotate, restore, purge, timeline) following the plan structure; Source/Delivery/DeployWindow structs must mirror every column in data-model.md
- [ ] T004 [P] Register fixed-label metrics in `pkg/services/changeevents/metrics.go` per research R14 (`deliveries_total{format,result}`, `worker_lag_seconds`, `enrichment_requests_total{provider,status_class}`, `open_deploy_windows`, `fanout_failures_total{reason}`; no source/org labels), following `contribute/backend/instrumentation.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, RBAC, secrets and service wiring required by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Write migrations for `change_source`, `change_delivery`, `change_deploy_window` in `pkg/services/sqlstore/migrations/changeevents_mig.go` (register in the migrations list); implement every column, unique constraint and index from data-model.md, specifically `change_source.uid`, `change_source.name` (unique per org among non-deleted rows), `change_source.argocd_token_hash`, `change_delivery.delivery_uid`, `change_delivery.dedup_key` (unique with `source_id`), `change_delivery.status`, `change_delivery.received_at` and `change_deploy_window` unique (source_id, org_id, deployment_id); must work on SQLite, MySQL and Postgres
- [ ] T006 [P] Integration test `TestIntegrationChangeEventsMigrations` in `pkg/services/sqlstore/migrations/changeevents_mig_test.go` (apply on all DBs in the matrix; verify unique constraints reject duplicates)
- [ ] T007 Implement sqlstore repositories in `pkg/services/changeevents/store/` (`source_store.go`, `delivery_store.go`, `window_store.go`): source CRUD by uid/org/state, delivery insert with dedup-conflict detection, claim with lease (`SKIP LOCKED` where supported, otherwise optimistic `UPDATE … WHERE status='pending'`), status transitions, window upsert/close/list-expired, purge
- [ ] T008 [P] Integration tests `TestIntegration*` for the stores in `pkg/services/changeevents/store/store_test.go` (name uniqueness among non-deleted rows, dedup unique index, claim exclusivity under concurrency, status transitions)
- [ ] T009 [P] Register actions `change.sources:read`, `change.sources:write`, scope `change.sources:uid:*`, Admin basic-role grants and fixed roles `fixed:change.sources:reader` / `fixed:change.sources:writer` in `pkg/services/changeevents/accesscontrol.go`, hooked into `pkg/services/accesscontrol/ossaccesscontrol/` per research R10
- [ ] T010 [P] Implement secret helpers in `pkg/services/changeevents/secrets.go` using `secrets.Service` (encrypt/decrypt for `data-model.md` `change_source.secret_current`, `change_source.secret_previous`, `change_source.argocd_token_enc`, `change_source.enrichment_token_enc`; random secret and ≥128-bit address token generation; SHA-256 hash for `change_source.argocd_token_hash`; purge nulling ciphertext)
- [ ] T011 Implement the Service in `pkg/services/changeevents/service.go` (+ `service_impl.go`) over the stores: validation, org-scoped lookup, audit logging helper emitting structured records with acting user and source uid (FR-039); no secrets in any returned struct beyond create/rotate responses
- [ ] T012 Register the service, stores and background services in `pkg/server/wire.go` and run `make gen-go` to update `pkg/server/wire_gen.go`; add `pkg/api/changeevents.go` with route group skeleton returning 404 when `changeEvents` is off (FR-038, Story 8.1)

**Checkpoint**: Foundation ready — user stories can start

---

## Phase 3: User Story 1 - Connect a CI/CD tool and see changes appear (Priority: P1) 🎯 MVP

**Goal**: Create a source, receive authenticated deliveries in GitHub/GitLab/Generic/Argo CD formats, and record normalised events as org-wide annotations.

**Independent Test**: Create a source, send correctly authenticated deliveries in each format, and verify events with expected kind, message, labels and links via `GET /api/change-events/timeline` within 5 s; bad credentials record nothing.

### Tests for User Story 1

- [ ] T013 [P] [US1] Unit tests for format detection order and enabled-format gating (imitated formats rejected, SC-004) in `pkg/services/changeevents/ingest/detect_test.go`
- [ ] T014 [P] [US1] Unit tests for the four authenticators (valid/invalid/missing credential, stale and future Generic timestamp, current+previous secret, constant-time compare) in `pkg/services/changeevents/ingest/auth_test.go`
- [ ] T015 [P] [US1] Unit tests for parsers (supported mappings per FR-010, unsupported event → ignored, non-default-branch push ignored, absent time → received time) with fixture payloads in `pkg/services/changeevents/ingest/testdata/` and `parse_test.go`
- [ ] T016 [P] [US1] Unit test for label merge (defaults overlaid by delivery, `change_*` keys dropped, tag-value sanitisation) in `pkg/services/changeevents/worker/labels_test.go`
- [ ] T017 [P] [US1] Integration test `TestIntegrationIngestEndToEnd` in `pkg/api/changeevents_ingest_test.go`: 401 identical body for unknown UID vs bad credential, 413, 202/200 dedup, 202 ignored, nothing recorded on auth failure
- [ ] T018 [P] [US1] Integration test `TestIntegrationChangeEventsAnnotationAccess` in `pkg/services/changeevents/worker/annotations_test.go` verifying org-wide `change`-tagged annotations are readable with `annotations:read` only and hand-built annotations are unaffected (research R2 note, FR-019)

### Implementation for User Story 1

- [ ] T019 [P] [US1] Implement format detection (FR-008) in `pkg/services/changeevents/ingest/detect.go`
- [ ] T020 [P] [US1] Implement authenticators `auth_github.go`, `auth_gitlab.go`, `auth_generic.go`, `auth_argocd.go` in `pkg/services/changeevents/ingest/` per research R6 (current and unexpired previous secret per `data-model.md` `change_source.previous_expires_at`; Argo token lookup via `change_source.argocd_token_hash`)
- [ ] T021 [P] [US1] Implement parsers `parse_github.go`, `parse_gitlab.go`, `parse_argocd.go`, `parse_generic.go` in `pkg/services/changeevents/ingest/` producing the normalised event (kinds per data-model.md "Change Event"; Generic payload per contracts/delivery-endpoint.md)
- [ ] T022 [US1] Implement the ingest handler in `pkg/services/changeevents/ingest/handler.go` (size limit → cached source lookup → detect → reject disabled format as auth failure → authenticate → dummy-HMAC path for unknown UID (R4) → compute dedup key → insert `pending` delivery storing `change_delivery.headers` (credentials stripped) and `change_delivery.body` exact bytes → respond per contracts/delivery-endpoint.md); depends on T019–T021
- [ ] T023 [US1] Register the public route `POST /api/change-events/ingest/:sourceUID[/:addressToken]` in `pkg/api/changeevents.go` with a fixed route label and log/metric path redaction of the address token (R6); emit one structured log line per delivery without credentials and increment `deliveries_total`
- [ ] T024 [US1] Implement the worker in `pkg/services/changeevents/worker/` (`worker.go`, `labels.go`, `annotations.go`): claim with lease, re-read source state per delivery, bounded `change_delivery.attempts` retries, label merge (FR-015), write annotation per research R2/data-model.md "Change Event" with `change_event_id` idempotency check, record per-target `change_delivery.result`, observe `worker_lag_seconds`; register as a `registry.BackgroundService`
- [ ] T025 [US1] Implement source create/get/list/update in `pkg/services/changeevents/service_impl.go` and handlers in `pkg/api/changeevents.go` per contracts/management-api.md; create returns `deliveryAddress` and one-time `signingSecret`; validate per `data-model.md` `change_source.name`, `change_source.accepted_formats`, `change_source.default_labels`, `change_source.linked_dashboards` and `change_source.type` (Argo CD acceptance opt-in per FR-009); GET returns `hasSigningSecret`/`hasEnrichmentToken` booleans only; add swagger annotations
- [ ] T026 [US1] Implement `POST /api/change-sources/{uid}/test` in `pkg/api/changeevents.go` and `pkg/services/changeevents/ingest/testevent.go`: build a sample delivery in the source's primary format, sign with the current secret internally and submit through the same handler pipeline (FR-006)
- [ ] T027 [US1] Implement the timeline read API `GET /api/change-events/timeline` in `pkg/services/changeevents/timeline.go` and `pkg/api/changeevents.go` per contracts/timeline-api.md (permission `annotations:read` only, `change` tag filter, `from`/`to`/`service`/`env`/`kind`/`q`/`limit`/`includeUnscoped`, reader DTO omits raw delivery and non-public enrichment detail)
- [ ] T028 [P] [US1] (frontend) RTK Query endpoints and types for sources, test event and timeline in `public/app/features/change-events/api/` and `public/app/features/change-events/types.ts`
- [ ] T029 [P] [US1] (frontend) Source list and create/edit form with per-type setup instructions and one-time secret/address display with copy buttons in `public/app/features/change-events/pages/SourceList.tsx`, `SourceForm.tsx`, `SourceDetail.tsx`; "Send test event" action; render remote strings as React text only; i18n via `t()`/`<Trans>`
- [ ] T030 [US1] (frontend) Add permission-gated routes `/admin/change-sources` in `public/app/routes/routes.tsx` and the nav entry
- [ ] T031 [P] [US1] (frontend) Jest/RTL tests for form validation and one-time secret display in `public/app/features/change-events/pages/SourceForm.test.tsx`

**Checkpoint**: US1 functional — sources can be created and deliveries become readable events

---

## Phase 4: User Story 2 - See changes on dashboards and in a timeline (Priority: P1)

**Goal**: Viewers see markers, hover summaries, a Changes drawer (dashboards and Explore) and an alert-rule "Changes in the last 6h" panel; source readers get raw delivery and curl.

**Independent Test**: With events for two services, add the Changes annotation to a dashboard with a service variable, switch variable, and verify markers, drawer and rule panel show only matching events; Viewer sees no raw delivery/curl.

### Tests for User Story 2

- [ ] T032 [P] [US2] Integration test `TestIntegrationChangeEventRedaction` in `pkg/api/changeevents_timeline_test.go`: Viewer vs `change.sources:read` holder for timeline fields, raw delivery endpoint, and curl endpoint (FR-020)
- [ ] T033 [P] [US2] (frontend) Jest/RTL tests for `ChangeMarkerTooltip`, `ChangesDrawer` filtering and `RuleChangesPanel` in `public/app/features/change-events/components/*.test.tsx`

### Implementation for User Story 2

- [ ] T034 [US2] Implement `GET /api/change-sources/{uid}/events/{eventId}/delivery` and `GET /api/change-sources/{uid}/events/{eventId}/curl` in `pkg/api/changeevents.go` with `change.sources:read` enforcement; curl targets the delivery address, contains no secret or signature, and is withheld for Argo CD deliveries from non-readers
- [ ] T035 [US2] Add server-side field filtering of extra timeline fields (`rawDeliveryAvailable`, enrichment diagnostics, `curlAvailable`) for `change.sources:read` holders in `pkg/services/changeevents/timeline.go`
- [ ] T036 [P] [US2] (frontend) Built-in Changes annotation layer wrapping `/api/change-events/timeline` filtered by the dashboard `service` variable in `public/app/features/change-events/annotations/` and registered in `public/app/features/dashboard-scene/`
- [ ] T037 [P] [US2] (frontend) `ChangeMarkerTooltip` and `ChangeEventDetail` (message, author, commits/PR, labels, source name, received time, links per FR-021; raw delivery and Copy-as-curl only when caller can read sources) in `public/app/features/change-events/components/`
- [ ] T038 [US2] (frontend) `ChangesDrawer` (scenes `SceneDrawer`) with service/env filters and free-text search in `public/app/features/change-events/components/ChangesDrawer.tsx`, entry points in `public/app/features/dashboard-scene/` and `public/app/features/explore/`
- [ ] T039 [P] [US2] (frontend) Explore `change` tag annotations query (graph markers off by default behind a user toggle) in `public/app/features/explore/`
- [ ] T040 [P] [US2] (frontend) `RuleChangesPanel` (rule `service` label, last 6 h) embedded in `public/app/features/alerting/unified/components/rule-viewer/`; read `public/app/features/alerting/unified/AGENTS.md` first
- [ ] T041 [US2] (frontend) Default-on Changes annotation for new dashboards that have a `service` variable, behind the toggle, in the new-dashboard creation path under `public/app/features/dashboard-scene/`
- [ ] T042 [US2] (frontend) Playwright flow covering quickstart scenarios 1 and 4 in `e2e-playwright/` (follow the `frontend-testing-strategy` skill)

**Checkpoint**: US1 + US2 deliver the MVP user value end to end

---

## Phase 5: User Story 3 - Commit and PR context on every marker (Priority: P2)

**Goal**: Enrich up to 20 commits per event from allow-listed hosts with SSRF-safe requests, caching, and sanitised failure reasons.

**Independent Test**: Send a delivery with a commit on a fake provider in `allowedEnrichmentHosts` and verify enrichment; a non-listed or private host gets no request or token; failures show status plus fixed reason.

### Tests for User Story 3

- [ ] T043 [P] [US3] Unit tests for the SSRF-safe dialer (loopback, link-local, private, metadata blocked unless explicitly allowed; IP pinning; redirect re-validation; response size cap) in `pkg/services/changeevents/enrich/transport_test.go`
- [ ] T044 [P] [US3] Unit tests for allow-list matching (`scheme://host[:port]`, implicit github.com/gitlab.com), token only to allowed hosts, failure-reason vocabulary, cache reuse across ten events, 20-commit cap, 10 s timeout (`testing/synctest`) in `pkg/services/changeevents/enrich/enrich_test.go`

### Implementation for User Story 3

- [ ] T045 [P] [US3] Implement the SSRF-safe `http.Client` in `pkg/services/changeevents/enrich/transport.go` per research R7
- [ ] T046 [P] [US3] Implement GitHub and GitLab commit/PR providers in `pkg/services/changeevents/enrich/github.go` and `gitlab.go`; provider chosen by source type (Generic/Argo try GitLab then GitHub by host)
- [ ] T047 [US3] Implement the enrichment orchestrator in `pkg/services/changeevents/enrich/enrich.go`: allow-list check using `data-model.md` `change_source.allowed_enrichment_hosts`, token from `change_source.enrichment_token_enc` attached only after host check, concurrency 4, `singleflight`, `pkg/infra/remotecache` cache keyed `changeevents:enrich:<host>:<repo>:<sha>` with 24 h TTL per data-model.md "Enrichment Result", fixed-vocabulary failure record, honour `enrichment_enabled` setting; record `enrichment_requests_total`
- [ ] T048 [US3] Integrate enrichment into the worker (`pkg/services/changeevents/worker/worker.go`) storing the result in the annotation `data` JSON (`ok|skipped|failed`) without failing the event when enrichment fails or is off
- [ ] T049 [P] [US3] (frontend) Source form fields for enrichment token (write-only) and allowed enrichment hosts, and enrichment status/failure reason display in `public/app/features/change-events/pages/SourceForm.tsx` and `components/ChangeEventDetail.tsx`

**Checkpoint**: US3 independently verifiable

---

## Phase 6: User Story 4 - Quiet alerts during deploys (Priority: P2)

**Goal**: Opt-in per-source silences from `deploy.started` to `deploy.finished/failed`, extendable up to 12 h.

**Independent Test**: Enable the option, send `deploy.started`, verify exact-matcher silence; send `deploy.finished` with same deployment ID and verify immediate expiry; no `service` label → no silence.

### Tests for User Story 4

- [ ] T050 [P] [US4] Unit tests with `testing/synctest` for window logic (create, extend capped at `started_at + 12 h`, close on finished/failed, no-op without open window, no deployment ID, no `service` label skip recorded, `change_*` excluded from matchers, plain-text comment) in `pkg/services/changeevents/quiet/manager_test.go`
- [ ] T051 [P] [US4] Integration test `TestIntegrationQuietSilences` verifying silences are created and expired in the org via `SilenceService` and alerts for another service are not matched, in `pkg/services/changeevents/quiet/manager_integration_test.go`

### Implementation for User Story 4

- [ ] T052 [US4] Implement the deploy-window manager in `pkg/services/changeevents/quiet/manager.go` per research R8: silence create/update/expire via ngalert `SilenceService` under an internal service identity limited to `alert.silences:create/write`; honour `data-model.md` `change_source.quiet_window_seconds` and `change_deploy_window.ends_at` extension cap; comment "Created by change source <name> for deployment <id>" with event link; update `open_deploy_windows` gauge
- [ ] T053 [US4] Implement the stale-window reaper as a `registry.BackgroundService` in `pkg/services/changeevents/quiet/reaper.go`
- [ ] T054 [US4] Hook the manager into the worker for `deploy.*` kinds in `pkg/services/changeevents/worker/worker.go`, recording `quiet{skipped?,windowId?}` in the event data; add `quiet` fields to create/update validation in `pkg/services/changeevents/service_impl.go`
- [ ] T055 [P] [US4] (frontend) "Quiet during deploys" toggle and window length (default and range per `data-model.md` `change_source.quiet_window_seconds`) in `public/app/features/change-events/pages/SourceForm.tsx`

**Checkpoint**: US4 independently verifiable

---

## Phase 7: User Story 5 - Multi-tool sources (Priority: P2)

**Goal**: One source accepts several formats, each authenticated by its own mechanism, without downgrade.

**Independent Test**: Send GitHub and Argo CD deliveries to one source and verify both land with the same default labels; a non-enabled format is rejected.

- [ ] T056 [P] [US5] Integration test `TestIntegrationMultiFormatSource` in `pkg/api/changeevents_multiformat_test.go` (mixed-format source, imitation attempts, Argo token never present in logs or Viewer-visible DTOs)
- [ ] T057 [US5] Enforce Argo CD opt-in and confidentiality in `pkg/services/changeevents/service_impl.go` and `ingest/handler.go`: `acceptedFormats` may include argocd only when explicitly enabled; address token (`data-model.md` `change_source.argocd_token_enc`) returned only to `change.sources:read` holders
- [ ] T058 [P] [US5] (frontend) Multi-format selection UI with the Argo CD address-as-credential trade-off notice in `public/app/features/change-events/pages/SourceForm.tsx`

**Checkpoint**: US5 independently verifiable

---

## Phase 8: User Story 7 - Disable, delete, restore, rotate (Priority: P2)

**Goal**: Safe lifecycle: 410 on disable with discard, hold on delete, restore with no gap, purge destroys secrets, rotation with overlap or immediate revoke, all audited.

**Independent Test**: Disable with pending deliveries → discarded and later refused; delete, send, restore → no gap; rotate with and without revoke.

### Tests for User Story 7

- [ ] T059 [P] [US7] Integration tests `TestIntegrationSourceLifecycle` in `pkg/services/changeevents/lifecycle_test.go`: disable discards `pending`; 410 only with valid credential else identical 401; delete holds with cap and `503 Retry-After`; restore flips `held`→`pending` in received order; purge destroys secrets and deliveries; name-conflict 409
- [ ] T060 [P] [US7] Unit tests with `testing/synctest` for rotation overlap (24 h) and revoke-now in `pkg/services/changeevents/rotate_test.go`

### Implementation for User Story 7

- [ ] T061 [US7] Implement disable/enable/delete/restore/purge in `pkg/services/changeevents/lifecycle.go` per `data-model.md` `change_source.state` transitions, expiring open deploy windows and discarding `pending` deliveries on disable/delete (FR-030, FR-035); restore requires a unique name (`change_source.name`) else `409 name-conflict` with optional rename
- [ ] T062 [US7] Implement held-delivery handling for deleted sources in `pkg/services/changeevents/ingest/handler.go` and `store/delivery_store.go` (authenticated → `held`, per-source cap from `held_max_deliveries`/`held_max_bytes`, `503` with Retry-After over cap) and ensure the worker never processes `held` or non-active source rows (research R3, R5)
- [ ] T063 [US7] Implement `rotate-secret` in `pkg/services/changeevents/rotate.go` (new secret into `change_source.secret_current`, old into `change_source.secret_previous` with default `change_source.previous_expires_at` now+24 h, `revokePreviousNow` clears it; new secret returned once)
- [ ] T064 [US7] Add the lifecycle endpoints (`/disable`, `/enable`, `DELETE`, `/restore`, `/rotate-secret`, `GET ?state=deleted`) to `pkg/api/changeevents.go` with swagger annotations, and audit records for create/update/enable/disable/delete/restore/rotate with acting user
- [ ] T065 [US7] Implement the purge job as a `registry.BackgroundService` in `pkg/services/changeevents/purge.go` (sources past `deleted_retention_days`, held deliveries, windows, `done` deliveries beyond annotation retention, expired previous secrets)
- [ ] T066 [P] [US7] (frontend) Disable/enable, delete, rotate-secret dialog (with revoke-previous-now) and RecentlyDeleted page with restore/rename in `public/app/features/change-events/pages/RecentlyDeleted.tsx` and `SourceDetail.tsx`

**Checkpoint**: US7 independently verifiable

---

## Phase 9: User Story 6 - Feed several orgs from one source (Priority: P3)

**Goal**: Fan-out of events and deploy windows to listed target orgs with permission checked at configuration time.

**Independent Test**: Configure a source with two extra orgs, send a delivery, verify the event (and silence if enabled) in all three; non-manager cannot add an org; deleted target org does not block others.

- [ ] T067 [P] [US6] Integration test `TestIntegrationMultiOrgFanOut` in `pkg/services/changeevents/worker/fanout_test.go` (identical labels in all orgs, windows opened in each, deleted org skipped and counted, one target failing does not block others)
- [ ] T068 [P] [US6] Integration test for target-org permission checks in `pkg/api/changeevents_targetorgs_test.go` (non-manager rejected on add, picker lists only qualifying orgs, check repeated on each edit adding an org, not on delivery)
- [ ] T069 [US6] Implement permission validation of `data-model.md` `change_source.target_org_ids` at write time via `accesscontrol` evaluation for the acting user in each added org (`change.sources:write` or org admin) and a configurable org-count cap, in `pkg/services/changeevents/service_impl.go`
- [ ] T070 [US6] Implement `GET /api/change-sources/target-orgs` in `pkg/api/changeevents.go`
- [ ] T071 [US6] Implement fan-out in the worker (`pkg/services/changeevents/worker/fanout.go`): independent per-target writes under `identity.WithServiceIdentity` limited to annotation create + silence, per-target idempotency, failure isolation, `fanout_failures_total{reason}`; call the quiet manager per target org
- [ ] T072 [P] [US6] (frontend) "Also post to orgs" picker in `public/app/features/change-events/pages/SourceForm.tsx` using the target-orgs endpoint

**Checkpoint**: US6 independently verifiable

---

## Phase 10: User Story 8 - Manage sources by API, files and fixed roles (Priority: P3)

**Goal**: Operational completeness: toggle gating, quotas, rate limits, file provisioning, reader/writer roles, secrets never returned.

**Independent Test**: Provision a source from a file, list it via the API as a reader-role user, confirm no secret is returned; toggle off → everything unavailable.

- [ ] T073 [P] [US8] Integration tests in `pkg/api/changeevents_limits_test.go`: toggle off → 404 on all surfaces including ingest, per-org quota → `422`, per-source rate → `429` with `Retry-After` without affecting other sources, failed-auth limit per (client IP, source UID), reader role sees no secret/token
- [ ] T074 [P] [US8] Integration test `TestIntegrationProvisioningChangeSources` in `pkg/services/provisioning/changeevents/provisioner_test.go` (create/update/remove reconciliation, provisioned sources read-only with `412`/`403` on edit via API)
- [ ] T075 [US8] Implement per-source delivery rate limiter and failed-auth limiter (global and per IP+source) in `pkg/services/changeevents/ingest/ratelimit.go`, wired into `ingest/handler.go`
- [ ] T076 [US8] Enforce `max_sources_per_org` (0 = unlimited) on create in `pkg/services/changeevents/service_impl.go` and return `422` with a clear message
- [ ] T077 [US8] Implement the file provisioner in `pkg/services/provisioning/changeevents/` (YAML under `conf/provisioning/change-sources/`, secrets via `$__file{}`/env expansion, `provisioned` flag, any org), register in provisioning wiring and `pkg/server/wire.go`, add a sample file; rerun `make gen-go`
- [ ] T078 [US8] Run `make swagger-gen` and verify the management API spec covers all endpoints in contracts/management-api.md
- [ ] T079 [P] [US8] (frontend) Read-only presentation for provisioned sources and quota/rate error messages in `public/app/features/change-events/pages/`

**Checkpoint**: All user stories functional

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T080 [P] Admin documentation (setup per tool, settings, security notes incl. Argo CD trade-off) under `docs/sources/` following `docs/AGENTS.md`
- [ ] T081 [P] Security review pass: confirm no credential/address token in logs, metrics, audit or DTOs; secrets absent from GET; constant-time comparisons; plain-text rendering of silence comments and remote strings in `pkg/services/changeevents/` and `public/app/features/change-events/`
- [ ] T082 [P] Performance check against plan goals (ack p99 < 150 ms, lag < 5 s at 50 deliveries/s) with a benchmark in `pkg/services/changeevents/ingest/handler_bench_test.go`
- [ ] T083 Run `make lint-go`, `go test ./pkg/services/changeevents/...`, `pnpm lint`, `pnpm typecheck`, `pnpm exec jest --no-watch public/app/features/change-events`, and `pnpm i18n-extract`; fix findings
- [ ] T084 Run the quickstart.md scenarios 1–10 manually and fix gaps

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (11)**
- Foundational blocks every story.

### User Story Dependencies

- **US1 (P1)**: after Foundational; no other story dependencies.
- **US2 (P1)**: after Foundational; backend needs US1's timeline (T027) and event writing (T024) to show data; frontend can start against the contracts.
- **US3 (P2)**: needs US1 worker (T024) for integration (T048).
- **US4 (P2)**: needs US1 worker (T024); fan-out of windows later via US6.
- **US5 (P2)**: needs US1 handler/auth (T020, T022).
- **US7 (P2)**: needs US1 source service and handler; hooks into US4 manager (window expiry) only when US4 is present.
- **US6 (P3)**: needs US1 worker; windows per org need US4 if quiet is enabled.
- **US8 (P3)**: needs US1 handler and service; quota/limits touch the same files as US1/US7 (sequence after them).

### Within Each Story

Tests first (should fail) → store/model → service → handlers/routes → frontend. Tasks touching the same file (`handler.go`, `worker.go`, `service_impl.go`, `pkg/api/changeevents.go`, `SourceForm.tsx`) are not marked [P] against each other.

### Parallel Opportunities

- Setup: T002, T003, T004 together.
- Foundational: T006, T008, T009, T010 in parallel once T005/T007 land.
- US1: T013–T018 tests together; T019, T020, T021 together; frontend T028, T029, T031 together.
- US2: T032, T033 tests; T036, T037, T039, T040 frontend components.
- US3: T043–T046 together. US4: T050/T051 together.
- After Foundational, backend stories can be split across developers; frontend work can proceed in parallel against contracts.

## Parallel Example: User Story 1

```bash
Task: "Unit tests for format detection in pkg/services/changeevents/ingest/detect_test.go"
Task: "Unit tests for authenticators in pkg/services/changeevents/ingest/auth_test.go"
Task: "Unit tests for parsers in pkg/services/changeevents/ingest/parse_test.go"
Task: "Implement format detection in pkg/services/changeevents/ingest/detect.go"
Task: "Implement authenticators in pkg/services/changeevents/ingest/auth_*.go"
Task: "Implement parsers in pkg/services/changeevents/ingest/parse_*.go"
```

## Implementation Strategy

### MVP First (US1 then US2)

1. Phases 1–2, then US1; validate with quickstart scenarios 1–3 (STOP and verify).
2. Add US2 for visible user value (the P1 pair is the MVP; US1 alone is a backend-only MVP).

### Incremental Delivery (aligned with plan PRs)

1. Backend A: Phases 1–2, source management parts of US1 (T025) and US7 (T061–T065), RBAC.
2. Backend B: rest of US1, US5, US8 limits (T075–T076).
3. Backend C: US3, US4, US6, provisioning (T077).
4. Frontend: all `(frontend)` tasks.

## Notes

- [P] = different files, no dependencies on incomplete tasks
- Every constrained field in data-model.md is cited at its implementing task (T005, T010, T020, T024/T025, T047, T052, T055, T057, T061–T063, T069)
- Commit after each task or logical group; do not push without human approval (AGENTS.md)
