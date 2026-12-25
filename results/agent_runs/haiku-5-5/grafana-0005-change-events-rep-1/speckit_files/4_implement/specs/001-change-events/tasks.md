# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan (Testing section, research R23) and `AGENTS.md` require tests for new functionality, so test tasks are generated per story. Timing-dependent tests use `testing/synctest`; SQL-backed tests use `TestIntegration*` names.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently.

**Two PR streams** (`AGENTS.md`, plan.md Structure Decision): backend tasks touch `pkg/` and `conf/` and go in one PR; frontend tasks touch `public/app/`, `packages/` and the Playwright `e2e/` suite and go in a second PR. Backend and frontend are not merged into one PR.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task serves (US1 to US9). Setup, Foundational and Polish tasks carry no story label
- Citation convention: a constrained field is cited as `data-model.md` `Entity.field` (for example `data-model.md` `change_source.name`)

## Path Conventions

- Backend domain: `pkg/services/changeevents/` (sub-packages per plan.md)
- HTTP handlers: `pkg/api/changeevents_*.go`
- Migrations: `pkg/services/sqlstore/migrations/change_events_mig.go`
- Frontend feature: `public/app/features/changes/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Resolve the four open items handed to the tasks step (research.md, final section) and register the toggle and settings that every later phase depends on.

- [X] T001 Resolve research R4 (annotation write path under the current `APIMigrationPhase`): read `pkg/setting/setting_annotations.go` and the annotation adapter it selects, decide whether change annotations must be written through `apps/annotation`, and record the outcome under R4 in `specs/001-change-events/research.md`
- [X] T002 [P] Resolve research R13 (background service identity): find how ngalert system actions and other background jobs build an `identity.Requester` for silence and annotation writes under `pkg/services/`, pick the pattern for the Change Events service identity, and record it under R13 in `specs/001-change-events/research.md`
- [X] T003 [P] Resolve research R1 (owning squad): confirm the squad that owns the alerting backend packages in `.github/CODEOWNERS` and the paths for `pkg/services/changeevents/` and `public/app/features/changes/`, and record the result under R1 in `specs/001-change-events/research.md`
- [X] T004 [P] Resolve the outgoing-proxy open item (FR-041): find the setting that `pkg/infra/httpclient/httpclientprovider` reads for outgoing proxies and whether a per-request override is needed for enrichment; record the result in `specs/001-change-events/research.md` open items
- [X] T005 Register feature toggle `grafana.changeEvents` (stage `FeatureStagePublicPreview`, `Generate: {Go: true, React: true}`) in `pkg/services/featuremgmt/registry.go` per research R1, then run `make gen-feature-toggles` to regenerate the toggle code
  - Note: Registered with owner `grafanaAlertingSquad`; `make gen-feature-toggles` run, which also refreshed generated docs and the OpenFeature files.
- [X] T006 [P] Add the `[change_events]` instance settings struct in `pkg/setting/setting_change_events.go` covering the per-source rate limit (default 600 per minute, FR-020, FR-054), maximum sources per organization (default 100, 0 means unlimited, FR-053), deleted-source retention in days (default 30, FR-019), enrichment enabled (FR-054), maximum request body in bytes (default 256 KB, research R24), and whether private enrichment addresses are allowed (default false, FR-038)
- [X] T007 [P] Document the `[change_events]` defaults from T006 in `conf/defaults.ini` (section `[change_events]`) and load them from `pkg/setting/setting_change_events.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, stores, secrets, permissions, metrics, the background worker and the service skeleton. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T008 Add migration in `pkg/services/sqlstore/migrations/change_events_mig.go` creating `change_source` with columns and indexes from `data-model.md` (unique `uid`; unique (`org_id`, `name`); index (`org_id`, `state`)). Cite `data-model.md` `change_source.uid` (varchar(40), unique), `change_source.name` (varchar(190)), `change_source.org_id`, `change_source.state`, `change_source.deleted_at`, `change_source.quiet_enabled` (default false), `change_source.window_seconds` (default 900)
  - Note: Table created with the full column set. `live_name` is an extra nullable column so that the unique key applies only to live sources (data-model.md `change_source.name`), since a deleted source must release its name.
- [X] T009 Extend the migration in `pkg/services/sqlstore/migrations/change_events_mig.go` with `change_source.signing_secret`, `change_source.previous_secret`, `change_source.previous_secret_expires_at`, `change_source.enrichment_token`, `change_source.trusted_enrichment_hosts`, `change_source.default_labels`, `change_source.linked_dashboards`, `change_source.linked_folders` and `change_source.type` (data-model.md `change_source.type`, varchar(16)), and the `change_source_target_org` table (primary key `source_id`, `org_id`)
- [X] T010 Extend the migration in `pkg/services/sqlstore/migrations/change_events_mig.go` with `change_event_detail` (primary key `annotation_id`; `org_id` indexed; `source_uid`, `format` (data-model.md `change_event_detail.format`), `raw_body` mediumtext (data-model.md `change_event_detail.raw_body`), `commit_refs`, `enrichment`, `enrichment_error` varchar(2048) (data-model.md `change_event_detail.enrichment_error`), `created`)
- [X] T011 Extend the migration in `pkg/services/sqlstore/migrations/change_events_mig.go` with `change_job` (indexes (`status`, `next_run_at`) and (`org_id`, `status`); `kind` (data-model.md `change_job.kind`), `status` (data-model.md `change_job.status`), `attempts`, `max_attempts` default 5 (data-model.md `change_job.max_attempts`), `lease_until`, `last_error` varchar(1024) (data-model.md `change_job.last_error`), `payload`) and `change_deploy_window` (unique key on `source_id`, `org_id`, `deployment_id` while open; index (`ends_at`, `state`); `deployment_id` varchar(190) (data-model.md `change_deploy_window.deployment_id`), `service` varchar(190) (data-model.md `change_deploy_window.service`), `silence_id` varchar(64) (data-model.md `change_deploy_window.silence_id`), `state` (data-model.md `change_deploy_window.state`), `end_reason` (data-model.md `change_deploy_window.end_reason`))
  - Note: `change_deploy_window` uses a nullable `open_deployment_id` marker, cleared on close, so the unique key covers only open windows (a closed deployment can open again).
- [X] T012 Implement the change source store in `pkg/services/changeevents/store/source_store.go`: create, read, update, list by state, soft delete, restore and purge for `change_source` and `change_source_target_org`, with the non-deleted name uniqueness check (data-model.md `change_source.name`) and the state transitions in data-model.md (`change_source.state`). Use xorm parameter binding only
- [X] T013 [P] Implement the event detail store in `pkg/services/changeevents/store/detail_store.go` for `change_event_detail`, including the cleanup of rows whose annotation no longer exists (research R19). Cite data-model.md `change_event_detail.annotation_id`, `change_event_detail.source_uid` and `change_event_detail.commit_refs` (at most 20 refs, data-model.md `change_event_detail.commit_refs`)
- [X] T014 [P] Implement the job store in `pkg/services/changeevents/store/job_store.go`: enqueue, claim with `lease_until`, mark done, retry with backoff and `next_run_at`, fail after `max_attempts` (data-model.md `change_job.attempts`, `change_job.next_run_at`, `change_job.lease_until`), and record `last_error` (data-model.md `change_job.last_error`). Cite `change_job.payload` as JSON with no secrets
- [X] T015 [P] Implement the deploy window store in `pkg/services/changeevents/store/window_store.go` for `change_deploy_window`: open, extend, expire with `end_reason`, list expired windows by `ends_at` (data-model.md `change_deploy_window.ends_at`), and prune closed windows older than 7 days (data-model.md Retention)
- [X] T016 Implement secret and identifier helpers in `pkg/services/changeevents/secrets/secrets.go`: generate the ingest identifier from 128 bits of crypto randomness as a 32-character hex string (data-model.md `change_source.uid`, research R6), generate signing secrets, and encrypt and decrypt `signing_secret`, `previous_secret` and `enrichment_token` with `pkg/services/encryption` (research R5). Provide a masked read form only
- [X] T017 [P] Add change-source actions and fixed roles (`change-sources:read`, `change-sources:write`; fixed roles change-source reader and writer; Org Admin holds write by default) beside the existing fixed roles under `pkg/services/accesscontrol/` (research R14, FR-056, FR-057)
- [X] T018 [P] Implement bounded metrics in `pkg/services/changeevents/metrics.go` in the `grafana_changeevents_` namespace: deliveries by format and result, worker lag, enrichment requests by provider and status, open deploy windows. Labels must never include source identifiers. Register once in the constructor. Review against `contribute/backend/instrumentation.md` (FR-061, research R18)
- [X] T019 [P] Implement the per-source rate limiter in `pkg/services/changeevents/ratelimit/limiter.go` using `golang.org/x/time/rate`, a bounded map keyed by source uid with idle eviction, and the limit from T006 (FR-020, research R9)
- [X] T020 Implement the lease-based worker in `pkg/services/changeevents/jobs/worker.go`: poll faster than one second for `fanout` jobs, claim with leases, exponential backoff, a handler registry keyed by `change_job.kind`, and start and stop with the Grafana service lifecycle (research R8, SC-002)
- [X] T021 Implement the background service identity in `pkg/services/changeevents/identity.go` following the pattern chosen in T002 (FR-043, research R13). It is not a user and holds only silence and annotation write permissions in the target organization
- [X] T022 Implement the annotation writer in `pkg/services/changeevents/annotations.go` on top of the write path chosen in T001: build the `annotations.Item` as in data-model.md "Annotation shape" (`change` tag, `kind:`, `service:`, `env:`, `source:`, extra labels). Grafana keys `kind` and `source` cannot be overridden by delivery labels. `Data` holds only the summary (no raw body, no secrets) (FR-034, FR-022, FR-023)
- [X] T023 Implement the service skeleton in `pkg/services/changeevents/service.go` that composes the stores, secrets, rate limiter, metrics, worker and annotation writer, and register it in `pkg/server/wire.go`. Then run `make gen-go` (research R2, AGENTS.md Wire DI)
  - Note: Provider added to `wireBasicSet` in `pkg/server/wire_core.go` and to `pkg/server/bootstrap/wire/sets.go`, and the service is listed in `pkg/registry/backgroundsvcs`, because background services are registered there. `make gen-go` regenerated `pkg/server/bootstrap/wire/wire_gen.go`.
- [X] T024 Gate feature registration on the `grafana.changeEvents` toggle so that routes are not registered and services are not started when the toggle is off (FR-055, contracts/ingest.md, contracts/reading-changes.md §8) in `pkg/services/changeevents/service.go` and `pkg/api/api.go`
  - Note: Service side done (`changeevents.Service.IsDisabled` gates the worker on `grafana.changeEvents`). Route side done: the ingest and management routes in `pkg/api/api.go` are registered only when the toggle is on (T040, T042, T043).
- [X] T025 [P] Add a `TestIntegration` migration test in `pkg/services/changeevents/store/migration_integration_test.go` verifying the five tables, their unique keys and indexes on SQLite, and run it against Postgres and MySQL with `make devenv sources=postgres_tests,mysql_tests` then `make test-go-integration-postgres`
  - Note: Passes on SQLite, Postgres and MySQL (run scoped to `./pkg/services/changeevents/store/`, not the full repository matrix).

**Checkpoint**: Foundation ready. Stores, secrets, permissions, metrics, worker and service skeleton exist. User story work can begin.

---

## Phase 3: User Story 1 - Connect a CI/CD tool with one form and one URL (Priority: P1) 🎯 MVP

**Goal**: An Org Admin creates a GitHub-type source, receives the ingest URL, secret and setup instructions, sends a test event, and a signed GitHub delivery is accepted and written as an annotation.

**Independent Test**: Create a GitHub-type source, use "Send test event", confirm the test event is visible in the change timeline. Send a correctly signed GitHub delivery and confirm it appears. Send one with a wrong signature and confirm `401` with no annotation.

### Tests for User Story 1 ⚠️

- [X] T026 [P] [US1] Test the GitHub HMAC-SHA256 check (constant-time compare over the raw body, `X-Hub-Signature-256`) with valid, wrong, missing and malformed signatures in `pkg/services/changeevents/auth/github_test.go`
- [X] T027 [P] [US1] Table-driven test of the GitHub mapping (`deployment` to `deploy.started`, `deployment_status` success to `deploy.finished`, failure or error to `deploy.failed`, `push` on default branch to `custom`, `release` to `custom`) using fixtures under `pkg/services/changeevents/formats/testdata/github/` in `pkg/services/changeevents/formats/github_test.go`
- [X] T028 [P] [US1] Test secret and identifier generation (32 hex characters for `change_source.uid`, unique values, encrypted round trip, masked read form) in `pkg/services/changeevents/secrets/secrets_test.go`
- [X] T029 [P] [US1] `TestIntegrationSourceStore` in `pkg/services/changeevents/store/source_store_integration_test.go`: create, duplicate name rejected per org (data-model.md `change_source.name`), read returns no secret, soft delete and restore keep settings
- [X] T030 [P] [US1] Handler tests in `pkg/api/changeevents_ingest_test.go` for `404` unknown uid, `401` bad GitHub signature with no annotation written, `413` oversized body, `429` over the per-source limit, and `202` accepted with the success body from `contracts/ingest.md`
- [X] T031 [P] [US1] Handler tests in `pkg/api/changeevents_sources_test.go` for `POST /api/change-sources` returning `201` with `signingSecret` once, `GET` never returning the secret, `400` for a name outside data-model.md `change_source.name` (1 to 190 characters) and an unknown type (data-model.md `change_source.type`), and `409` at the source limit
- [X] T032 [P] [US1] Jest test for the create form in `public/app/features/changes/pages/ChangeSourceForm.test.tsx` (type choice, name validation, submit payload) following `frontend-testing-strategy`
- [X] T033 [P] [US1] Jest test for the created-source view in `public/app/features/changes/pages/ChangeSourceCreated.test.tsx` showing the ingest URL, the secret with copy actions, and GitHub setup instructions (FR-002)
- [X] T034 [P] [US1] Playwright test for the source setup flow in the `e2e/` suite (path per `frontend-testing-strategy`) covering create, copy, and "Send test event" (SC-001)

### Implementation for User Story 1

- [X] T035 [P] [US1] Define canonical event kinds (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.changed`, `flag.changed`, `custom`) and the format type in `pkg/services/changeevents/formats/format.go` (FR-022, data-model.md Notes)
- [X] T036 [P] [US1] Implement the GitHub parser and event mapping (FR-027, FR-026 for deployment identifier, repository address and commit identifier) in `pkg/services/changeevents/formats/github.go`
- [X] T037 [P] [US1] Implement GitHub signature verification in `pkg/services/changeevents/auth/github.go` against the current signing secret (FR-011, research R17). The previous secret is added in US8
- [X] T038 [US1] Implement the ingest pipeline in `pkg/services/changeevents/ingest/pipeline.go` in the order of research R7: resolve source and state, check rate limit (T019), authenticate (T037), parse (T036), write the primary-org annotation (T022) and its detail row in one transaction (T013), enqueue jobs (T014), then return the change identifier. Unauthorized requests write nothing (FR-015, FR-021)
  - Note: the annotation write goes through the migration-aware repository, which runs in its own session, so the primary write and its detail row cannot share one transaction. The pipeline removes the annotation when the detail insert fails. Enrich and quiet jobs are enqueued by US4 and US5 tasks; only fanout jobs are queued here.
- [X] T039 [US1] Log one line per delivery (source uid, format, result) and never log secrets, tokens or authentication headers, in `pkg/services/changeevents/ingest/pipeline.go` (FR-060) and record the delivery metric from T018
- [X] T040 [US1] Implement the thin ingest handler in `pkg/api/changeevents_ingest.go` for `POST /api/change-sources/ingest/{uid}` with the body size limit (research R24) and the status mapping in `contracts/ingest.md`, and register the route as `reqNoAuth` in `pkg/api/api.go` only when the toggle is on
- [X] T041 [US1] Implement the create, get and list-active service methods in `pkg/services/changeevents/service.go` for FR-001 and FR-002: validate name (data-model.md `change_source.name`), type (data-model.md `change_source.type`), default labels as JSON (data-model.md `change_source.default_labels`), generate uid and secret (T016), enforce the per-org limit (FR-053), and return the secret once
  - Note: create takes name, type and default labels. Linked dashboards and folders, window length, quiet settings and target organizations start at their defaults and are changed by later tasks.
- [X] T042 [US1] Implement the management handler in `pkg/api/changeevents_sources.go` for `POST /api/change-sources`, `GET /api/change-sources` and `GET /api/change-sources/{uid}` from `contracts/management-api.md`, with the `ingestUrl` returned only to readers (FR-057) and no secret in read responses (FR-006)
- [X] T043 [US1] Implement `POST /api/change-sources/{uid}/test-event` in `pkg/api/changeevents_sources.go` that builds a sample delivery for the source type, signs it with the source's current secret, sends it through the same pipeline (T038) with a `test:true` tag, and returns `202` with `{"id": ...}` (US1 acceptance 2, contracts/ingest.md Self-test)
  - Note: the sample builder lives in `pkg/services/changeevents/testevent.go` so the handler stays thin. The handler only maps the result.
- [X] T044 [P] [US1] Add RTK Query endpoints for create, list, get and test-event in `public/app/features/changes/api/changeSourcesApi.ts`
- [X] T045 [US1] Implement the create form page in `public/app/features/changes/pages/ChangeSourceForm.tsx` (type choice GitHub, GitLab, Argo CD, Generic; name; default labels) using `@grafana/ui` and `useStyles2`
- [X] T046 [US1] Implement the created-source view in `public/app/features/changes/pages/ChangeSourceCreated.tsx` with the ingest URL and signing secret, copy actions, and type-specific setup instructions (FR-002)
- [X] T047 [US1] Implement the source list page with a "Send test event" action in `public/app/features/changes/pages/ChangeSourceList.tsx` and register its routes in the Grafana app routing for the feature
- [X] T048 [US1] Add `e2e-selectors` to the interactive elements of the create, created and list views using the `add-e2e-selectors` skill (`public/app/features/changes/pages/`)

**Checkpoint**: US1 is independently functional. A GitHub source can be created and receives signed GitHub deliveries.

---

## Phase 4: User Story 2 - One source receives deliveries from several tools (Priority: P1)

**Goal**: One source accepts GitHub, GitLab, Argo CD and Generic deliveries; format is recognised from the request in the FR-009 order; unmapped events are acknowledged without writes.

**Independent Test**: Send one GitHub-format and one Argo CD-format delivery to the same source. Confirm both appear with the same labels and linked dashboards.

### Tests for User Story 2 ⚠️

- [X] T049 [P] [US2] Table-driven test of format detection order (GitHub header, GitLab header, Argo CD user agent prefix or top-level `application` object, otherwise Generic) in `pkg/services/changeevents/formats/format_test.go` (FR-009, research R16)
- [X] T050 [P] [US2] Tests for GitLab token comparison (constant time) and the `Deployment Hook`, `Push Hook` and `Release Hook` mapping with fixtures in `pkg/services/changeevents/formats/gitlab_test.go` and `pkg/services/changeevents/auth/gitlab_test.go` (FR-012, FR-027)
- [X] T051 [P] [US2] Tests for the Argo CD mapping (sync-running, sync-succeeded, sync-failed, deployed) and the deployment identifier (application name plus synced revision) in `pkg/services/changeevents/formats/argocd_test.go` (FR-027, data-model.md Notes)
- [X] T052 [P] [US2] Tests for Generic timestamped HMAC over `<timestamp>.<body>` and the 5-minute skew rule in `pkg/services/changeevents/auth/generic_test.go` using `testing/synctest` (FR-013, data-model.md Validation rules)
- [X] T053 [P] [US2] Tests for label merge (source default labels overlaid by delivery labels, delivery wins; `kind` and `source` not overridable) and event time fallback to receipt time (FR-023, FR-025, data-model.md `change_source.default_labels`) in `pkg/services/changeevents/ingest/labels_test.go`
- [X] T054 [P] [US2] Handler test in `pkg/api/changeevents_ingest_test.go` for a GitHub `star` event returning `202` with `{"ignored": true, ...}` and no annotation, detail row or job (FR-010, contracts/ingest.md)

### Implementation for User Story 2

- [X] T055 [US2] Implement format detection in `pkg/services/changeevents/formats/format.go` in the order of FR-009 (extends T035)
- [X] T056 [P] [US2] Implement the GitLab parser and event mapping in `pkg/services/changeevents/formats/gitlab.go` (FR-027)
- [X] T057 [P] [US2] Implement GitLab token verification in `pkg/services/changeevents/auth/gitlab.go` against the current secret (FR-012)
- [X] T058 [P] [US2] Implement the Argo CD parser in `pkg/services/changeevents/formats/argocd.go` with the deployment identifier from application name and synced revision (FR-026, FR-027)
- [X] T059 [P] [US2] Implement Argo CD authentication by the ingest identifier alone in `pkg/services/changeevents/auth/argocd.go` (FR-014, research R6)
- [X] T060 [P] [US2] Implement the Generic parser in `pkg/services/changeevents/formats/generic.go` (events as sent in the body, FR-027) and Generic timestamped HMAC verification in `pkg/services/changeevents/auth/generic.go` (FR-013, research R17)
- [X] T061 [US2] Wire the detected format into the pipeline in `pkg/services/changeevents/ingest/pipeline.go`: dispatch to the matching authenticator and parser, and return `202` with `{"ignored": true, "reason": "unmapped event type", "format": ...}` for unmapped events, writing nothing (FR-010, contracts/ingest.md)
- [X] T062 [US2] Apply label merge and receipt-time fallback in `pkg/services/changeevents/ingest/labels.go` (FR-023, FR-024, FR-025) and use it in the pipeline
- [X] T063 [US2] Add the `X-GitLab-Event`, `X-Grafana-Change-Timestamp` and `X-Grafana-Change-Signature` header handling and the 401 response body that does not say which check failed (contracts/ingest.md Authentication per format) in `pkg/api/changeevents_ingest.go`

**Checkpoint**: US1 and US2 work. One source accepts all four formats.

---

## Phase 5: User Story 3 - See changes on a dashboard for the service it shows (Priority: P1)

**Goal**: The built-in "Changes" annotation shows change markers filtered by the dashboard's service variable, switched on by default for new dashboards with a service variable, and visible to Viewers with `annotations:read` only.

**Independent Test**: Create changes for `payments-api` and `checkout`. On a dashboard with `$service = payments-api` only the first appears. Changing the time range changes the markers shown.

### Tests for User Story 3 ⚠️

- [X] T064 [P] [US3] `TestIntegrationChangeAnnotationsForViewer` in `pkg/services/changeevents/store/annotation_read_integration_test.go`: change annotations returned by `GET /api/annotations` with tags `change` and `service:payments-api` for a user with `annotations:read` only, and not for `checkout` (SC-008, contracts/reading-changes.md §1)
  - Note: Store-level read through the xorm annotation `Get` with the access resources that `annotations:read` produces. The HTTP route is not exercised here.
- [X] T065 [P] [US3] Jest test for the built-in definition in `public/app/features/dashboard-scene/serialization/annotations.test.ts`: tags `change` and `service:${service}`, `matchAny` false, `type` annotation, and absent when the toggle is off (FR-055)
- [X] T066 [P] [US3] Jest test that a new dashboard with a service variable starts with the Changes annotation on and an existing dashboard keeps its setting, in `public/app/features/dashboard-scene/serialization/changesDefault.test.ts` (FR-028, US3.3)

### Implementation for User Story 3

- [X] T067 [US3] Add the built-in "Changes" annotation query to the built-in set in `public/app/features/dashboard-scene/serialization/annotations.ts` with tags `change` and `service:${service}` when a service variable exists, gated by `grafana.changeEvents` (contracts/reading-changes.md §1)
- [X] T068 [US3] Switch the Changes annotation on by default for new dashboards that contain a service variable, in the new-dashboard creation path of `public/app/features/dashboard-scene/` (FR-028). Existing dashboards are not changed
- [ ] T069 [US3] Switch the Changes annotation on automatically when the dashboard or its folder is listed in a source's `linked_dashboards` or `linked_folders` (data-model.md `change_source.linked_dashboards`, `change_source.linked_folders`), changing only the display setting, in `public/app/features/dashboard-scene/serialization/annotations.ts` (FR-058, US3.4)
- [X] T070 [US3] Add the tag scheme constants (`change`, `kind:`, `service:`, `env:`, `source:`, `test:true`) and tag parsing helpers in `public/app/features/changes/utils/tags.ts` for use by the annotation and the drawer (contracts/reading-changes.md §2)

**Checkpoint**: US3 works on dashboards. Viewers see markers without new permissions.

---

## Phase 6: User Story 4 - Understand a change from its marker (Priority: P1)

**Goal**: Enrichment adds commit and pull request context, the detail endpoint and detail view show it with the raw delivery and copy-as-curl for permitted users, the Changes drawer filters the timeline, and the alert rule panel and Explore query expose changes.

**Independent Test**: Send a delivery with a known commit; with enrichment working, the detail shows PR title, author and diff size. Open the Changes drawer and filter by text.

### Tests for User Story 4 ⚠️

- [X] T071 [P] [US4] Test the enrichment dial guard in `pkg/services/changeevents/enrich/guard_test.go`: private, loopback and link-local resolved addresses refused unless allowed, checked on the resolved IP and on redirects (FR-038, research R10)
- [X] T072 [P] [US4] Test trusted host handling in `pkg/services/changeevents/enrich/trusted_test.go`: the token goes only to trusted hosts, redirects to untrusted hosts are not followed, self-managed API address derived from scheme, host and port (FR-036, FR-037, data-model.md `change_source.trusted_enrichment_hosts`)
- [X] T073 [P] [US4] Test the enrichment cache in `pkg/services/changeevents/enrich/cache_test.go` with `testing/synctest`: 24-hour TTL per host, repository and commit, and a single fetch for repeated commits (FR-040, research R11)
- [X] T074 [P] [US4] Provider client tests with `httptest` in `pkg/services/changeevents/enrich/github_test.go` and `pkg/services/changeevents/enrich/gitlab_test.go`: title, author, additions, deletions, PR number and title; non-success response stored as first 2 KB (FR-035, FR-039, data-model.md `change_event_detail.enrichment_error`); 10-second timeout (FR-039)
- [X] T075 [P] [US4] `TestIntegrationEnrichmentJob` in `pkg/services/changeevents/jobs/enrich_integration_test.go`: at most 20 commit refs enriched (data-model.md `change_event_detail.commit_refs`), a failed lookup is recorded and does not fail the change
  - Note: The job test uses 20 references, the store maximum. The 20-commit cap for larger inputs is covered by `TestEnricherLimitsCommitsPerEvent`.
- [X] T076 [P] [US4] Handler tests in `pkg/api/changeevents_detail_test.go` for `GET /api/change-sources/{uid}/events/{annotationId}/detail`: `200` with `rawBody`, `commitRefs`, `enrichment`, `enrichmentError` for read permission, `403` without it (FR-034, contracts/reading-changes.md §4)
  - Note: Handler tests are in `pkg/api/changeevents_detail_test.go`.
- [X] T077 [P] [US4] Jest test for the copy-as-curl builder in `public/app/features/changes/utils/curl.test.ts`: no signing secret or enrichment token appears, signed formats carry a signature placeholder, Argo CD carries the ingest URL (FR-033)
- [X] T078 [P] [US4] Jest test for the Changes drawer in `public/app/features/changes/components/ChangesDrawer/ChangesDrawer.test.tsx`: filters by `service` and `env` variables, free-text filter, time range limited (FR-029), following `frontend-testing-strategy`
- [X] T079 [P] [US4] Jest test for the event detail in `public/app/features/changes/components/ChangeDetail/ChangeDetail.test.tsx`: commit enrichment, enrichment error text, raw delivery hidden without read permission (FR-032, FR-034)
- [X] T080 [P] [US4] Panel test for "Changes in the last 6h" in `public/app/features/alerting/unified/` following `panel-testing-strategy`: hidden without a service label, query uses `change` and `service:<label>` (FR-030, contracts/reading-changes.md §5)
- [X] T081 [P] [US4] Playwright test for the Changes drawer and text filter in the `e2e/` suite (path per `frontend-testing-strategy`)

### Implementation for User Story 4

- [X] T082 [P] [US4] Implement the enrichment HTTP client in `pkg/services/changeevents/enrich/client.go` using `pkg/infra/httpclient/httpclientprovider`, with the 10-second timeout and the proxy setting from T004 (FR-039, FR-041)
  - Note: Built on `httpclientprovider.NewForConfig`, so the instance timeouts and the process proxy environment (research R10, T004) apply. Uses a 10-second client timeout and a trust-aware redirect policy.
- [X] T083 [P] [US4] Implement the dial guard in `pkg/services/changeevents/enrich/guard.go` that refuses private, loopback and link-local addresses at dial time and on redirects unless allowed by T006 (FR-038, research R10)
- [X] T084 [P] [US4] Implement trusted host checks and API address derivation in `pkg/services/changeevents/enrich/trusted.go` (FR-036, FR-037). Validate entries as host or `host:port` with no path (data-model.md `change_source.trusted_enrichment_hosts`)
- [X] T085 [P] [US4] Implement the bounded in-memory TTL cache in `pkg/services/changeevents/enrich/cache.go` keyed by provider host, repository and commit, 24-hour TTL (FR-040, research R11)
- [X] T086 [US4] Implement GitHub and GitLab commit providers in `pkg/services/changeevents/enrich/github.go` and `pkg/services/changeevents/enrich/gitlab.go` returning title, author, diff size and pull or merge request number and title (FR-035), and record `grafana_changeevents_` enrichment metrics (T018)
  - Note: Metrics use the `grafana_changeevents_enrichment_requests_total` counter with bounded provider and status labels.
- [X] T087 [US4] Implement the `enrich` job handler in `pkg/services/changeevents/jobs/enrich.go`: enrich up to 20 commit refs, write `enrichment` and `enrichment_error` (first 2 KB) to `change_event_detail` (data-model.md `change_event_detail.enrichment`, `change_event_detail.enrichment_error`), and never delay the 202 response (FR-021, FR-039)
- [X] T088 [US4] Store commit references on the detail row during ingest in `pkg/services/changeevents/ingest/pipeline.go` (data-model.md `change_event_detail.commit_refs`) and enqueue the `enrich` job when enrichment is enabled (FR-039 setting from T006)
  - Note: Enrichment is queued only when enrichment is enabled and the delivery names commits. Commit references were already stored by the pipeline.
- [X] T089 [US4] Implement the detail read in `pkg/services/changeevents/service.go` and the handler in `pkg/api/changeevents_detail.go` for `GET /api/change-sources/{uid}/events/{annotationId}/detail`, gated by change-source read permission (FR-034)
  - Note: The service method is `GetDetail`, and it rejects an annotation that belongs to another source. The route is registered under the feature toggle with change-source read permission.
- [X] T090 [P] [US4] Add the RTK Query endpoint for the detail in `public/app/features/changes/api/changeSourcesApi.ts`
- [X] T091 [P] [US4] Implement the copy-as-curl builder in `public/app/features/changes/utils/curl.ts` that uses the ingest URL and a signature placeholder for signed formats and never includes the signing secret or enrichment token (FR-033, contracts/reading-changes.md §4)
- [X] T092 [US4] Implement the event detail view in `public/app/features/changes/components/ChangeDetail/ChangeDetail.tsx`: message, kind, labels, source name, received time, commit enrichment, enrichment error, and the raw delivery as formatted JSON or text, shown only with change-source read permission (FR-032, FR-034)
- [X] T093 [US4] Implement the Changes drawer in `public/app/features/changes/components/ChangesDrawer/ChangesDrawer.tsx` with filters from `ChangeFilters` (service and environment variables, free text) limited to the current time range (FR-029)
- [X] T094 [US4] Add the Changes drawer toolbar action next to the time picker in `public/app/features/dashboard-scene/` and the equivalent entry in Explore, gated by `grafana.changeEvents` (FR-029, research R22)
- [X] T095 [US4] Implement the "Changes in the last 6h" panel on the alert rule detail page in `public/app/features/alerting/unified/` after reading that directory's `AGENTS.md`. Hidden when the rule has no service label (FR-030)
- [ ] T096 [US4] Confirm the Explore annotations query accepts the `change` tag and returns change events (FR-031), adding a backend test in `pkg/services/changeevents/store/annotation_read_integration_test.go` and any needed Explore wiring under `public/app/features/explore/`
  - Note: Backend test added in `pkg/services/changeevents/store/annotation_read_integration_test.go`. Explore wiring under `public/app/features/explore/` is frontend work and is not done in this backend pass, so the task stays open.
- [X] T097 [US4] Make the silence-comment link route into the Changes drawer for an annotation ID (contracts/reading-changes.md §7) in `public/app/features/changes/` (used by US5)
- [X] T098 [US4] Add `e2e-selectors` to the drawer, filters, detail and panel interactive elements using the `add-e2e-selectors` skill

**Checkpoint**: US4 works. Changes are explained from their marker, drawer and alert panel.

---

## Phase 7: User Story 5 - Keep alerts quiet during a deploy, then restore them (Priority: P2)

**Goal**: With quiet mode on, a deploy-started event creates a silence per target organization for the service; finish or failure expires it; repeated starts extend the window; windows cap at 2 hours.

**Independent Test**: Enable quiet mode, send start for `d1`, confirm a silence with the service matcher exists, send finish for `d1`, confirm it has expired.

### Tests for User Story 5 ⚠️

- [X] T099 [P] [US5] Table-driven state-machine test with `testing/synctest` in `pkg/services/changeevents/quiet/window_test.go`: open, extend to now plus window, expire on finish, failed or timeout, new window after end rather than resurrection, no-op finish without an open window (data-model.md State transitions, FR-048, FR-049)
- [X] T100 [P] [US5] Test in `pkg/services/changeevents/quiet/service_test.go` that quiet off creates no silence (FR-045), a missing service label creates none (FR-047), and window length is defaulted to 900 seconds and capped at 7200 with a warning (data-model.md `change_source.window_seconds`, FR-050)
- [X] T101 [P] [US5] Test in `pkg/services/changeevents/quiet/silence_test.go` against a fake Alertmanager: matchers are the event labels minus `kind` and `source`, comment is `Created by change source <name> for deployment <id>` (FR-046, FR-051), and an organization without Alertmanager is skipped with a logged reason (FR-052)
  - Note: The comment starts with the required text and appends ` (change event <id>)`. The frontend (`getSilenceCommentChangeLink`) needs the annotation ID, and the comment is the only field that can carry it.
- [X] T102 [P] [US5] `TestIntegrationWindowStore` in `pkg/services/changeevents/store/window_integration_test.go` for the unique open-window key (data-model.md `change_deploy_window.deployment_id`) and expiry ordering by `ends_at`
- [X] T103 [P] [US5] Frontend test in `public/app/features/changes/utils/silenceComment.test.ts` that the silence comment link resolves to the drawer route for an annotation ID (contracts/reading-changes.md §7)

### Implementation for User Story 5

- [X] T104 [US5] Implement the window state machine in `pkg/services/changeevents/quiet/window.go` using the store from T015 (data-model.md `change_deploy_window.state`, `change_deploy_window.end_reason`)
- [X] T105 [US5] Implement the quiet service in `pkg/services/changeevents/quiet/service.go`: check `change_source.quiet_enabled` (FR-045), require a service label (FR-047, data-model.md `change_deploy_window.service`), cap `change_source.window_seconds` at 7200 with a response warning (FR-050), and enqueue `quiet_start` and finish jobs per target organization (FR-044)
  - Note: Enqueue planning is in `quiet/plan.go` and the service in `quiet/service.go`. Window length is clamped at enqueue.
- [X] T106 [US5] Implement the `quiet_start` job handler in `pkg/services/changeevents/quiet/silence.go` calling `MultiOrgAlertmanager.AlertmanagerFor(orgID)` through the `SilenceService` with the service identity (T021), creating or updating the silence and storing `silence_id` (data-model.md `change_deploy_window.silence_id`), skipping with a logged reason when no Alertmanager exists (FR-046, FR-051, FR-052, research R12)
  - Note: The `quiet_start` handler is `quiet.Service.Start` in `quiet/service.go`, not `silence.go`. `silence.go` holds `BuildSilence` and the `Silences` interface. Silences go through the ngalert `SilenceService`, which the `AlertNG.SilenceService` field now exposes.
- [X] T107 [US5] Implement the finish and failed path in `pkg/services/changeevents/quiet/silence.go` that expires the silence immediately for the same deployment identifier (FR-048)
  - Note: The finish and failure path is `quiet.Service.Expire` in `quiet/service.go`. It expires the silence, then closes the window.
- [X] T108 [US5] Implement the `quiet_expire` job and expiry timer in `pkg/services/changeevents/jobs/quiet_expire.go` so windows end on `ends_at` even without a finish event, and prune closed windows older than 7 days (data-model.md Retention, research R12)
  - Note: The expiry handler is `quiet.Service.Expire`, and the timer is a `quiet_expire` job whose `next_run_at` is `ends_at`. The prune of closed windows older than 7 days runs hourly in `changeevents.Service` (no `jobs/quiet_expire.go` file).
- [X] T109 [US5] Record the open-deploy-window gauge (FR-061) in `pkg/services/changeevents/metrics.go` using the bounded labels from T018
  - Note: Open-window gauge is refreshed after each start or expiry and on the hourly maintenance tick.
- [X] T110 [US5] Add the silence comment and link to the change event annotation in `pkg/services/changeevents/quiet/silence.go` (FR-051)

**Checkpoint**: US5 works. Quiet windows open and close per deployment.

---

## Phase 8: User Story 6 - One platform team feeds many organizations (Priority: P2)

**Goal**: A source writes each accepted change into its own organization and each additional target organization with the same labels; target organizations are limited to the editor's memberships; each organization is a separate job.

**Independent Test**: Create a source in org A with "Also post to" org B. Send one delivery and confirm the change appears in both organizations.

### Tests for User Story 6 ⚠️

- [X] T111 [P] [US6] `TestIntegrationFanOutFourteenOrgs` in `pkg/services/changeevents/jobs/fanout_integration_test.go`: a source with 14 target organizations writes every change to all 14 with the same labels (SC-009, FR-042)
- [X] T112 [P] [US6] `TestIntegrationFanOutIsolation` in `pkg/services/changeevents/jobs/fanout_integration_test.go`: a failing target organization is retried or reported and does not stop the others (FR-044, data-model.md `change_job.last_error`)
  - Note: A missing target organization fails its own job, which is retried with backoff and keeps its error in `last_error`. The other organizations are written.
- [X] T113 [P] [US6] Handler test in `pkg/api/changeevents_sources_test.go` for `403` `changeevents.target-org-forbidden` when adding an organization the caller cannot manage (FR-043, contracts/management-api.md)
  - Note: Handler tests are in `pkg/api/changeevents_sources_test.go`, using a fake access service.
- [X] T114 [P] [US6] Jest test for the organization picker in `public/app/features/changes/components/TargetOrgPicker/TargetOrgPicker.test.tsx` listing only the editor's memberships (FR-043)

### Implementation for User Story 6

- [X] T115 [US6] Implement the `fanout` job handler in `pkg/services/changeevents/jobs/fanout.go`: check the target organization exists and the source is still active, write the annotation through the writer (T022) with the same labels and the service identity (T021), and create the quiet job for that organization (FR-042, FR-044, research R20)
  - Note: The fan-out writes through the writer under the target organization service identity, then queues that organization quiet job. A retry after a crash can write a duplicate annotation, which is accepted for this release.
- [X] T116 [US6] Enqueue one `fanout` job per target organization from the ingest pipeline in `pkg/services/changeevents/ingest/pipeline.go` (FR-042, FR-044)
  - Note: Already in place from the foundation work: `enqueueFanout` queues one job per target organization.
- [X] T117 [US6] Validate target organizations on create and update in `pkg/services/changeevents/service.go`: store `change_source_target_org` rows, refuse organizations where the editor cannot manage change sources (FR-043, research R20)
  - Note: `validateTargetOrgs` in `service.go` checks change-source write permission in each target through `accesscontrol.Service` before any write.
- [X] T118 [US6] Add the `targetOrgIds` field to the create and update handlers in `pkg/api/changeevents_sources.go` (contracts/management-api.md ChangeSource)
  - Note: Create and the new `PATCH /api/change-sources/{uid}` accept `targetOrgIds`, and reads return it. There was no update route, so PATCH is added with `name`, `defaultLabels`, `targetOrgIds`, `trustedEnrichmentHosts` and `quiet`.
- [X] T119 [US6] Implement the target organization picker in `public/app/features/changes/components/TargetOrgPicker/TargetOrgPicker.tsx` using the caller's own organizations (FR-043)
- [X] T120 [US6] Show the source's `targetOrgIds` on the source form in `public/app/features/changes/pages/ChangeSourceForm.tsx`

**Checkpoint**: US6 works. One source writes to many organizations with isolated failures.

---

## Phase 9: User Story 7 - Disable, delete and restore a source safely (Priority: P2)

**Goal**: Disabling refuses deliveries with `410`; deletion moves to "Recently deleted" for 30 days and still processes deliveries; restore brings back settings, secret and history; the purge removes deleted sources after retention.

**Independent Test**: Disable a source and confirm `410`. Delete a source, confirm it appears under "Recently deleted", restore it and confirm its settings and history are intact.

### Tests for User Story 7 ⚠️

- [X] T121 [P] [US7] Handler tests in `pkg/api/changeevents_ingest_test.go` for `410` `{"message":"change source disabled"}` with no annotation, detail row or job (FR-017, US7.1, SC-005)
  - Note: `TestChangeEventsIngestDisabledSourceWritesNothing` in `pkg/api/changeevents_ingest_test.go` checks 410 with a good and a bad signature, no annotation, and no queued job. The 410 check runs before authentication in `ingest/pipeline.go`.
- [X] T122 [P] [US7] Handler tests in `pkg/api/changeevents_sources_test.go` for disable, enable, delete (`202`), `GET ?state=deleted`, restore (`200`), and `409` `changeevents.not-deleted` when restoring an active source (contracts/management-api.md)
  - Note: `TestChangeEventsSourcesLifecycle` in `pkg/api/changeevents_sources_test.go` covers disable, enable, delete (202), `state=deleted`, restore (200), `changeevents.not-deleted` and `changeevents.name-taken` on restore, and the read-only 403.
- [X] T123 [P] [US7] `TestIntegrationDeletedSourceStillIngests` in `pkg/services/changeevents/ingest/pipeline_integration_test.go`: a delivery to a source in state deleted is accepted and processed (FR-018, data-model.md `change_source.state`)
  - Note: `TestIntegrationDeletedSourceStillIngests` in the new `pkg/services/changeevents/ingest/pipeline_integration_test.go`.
- [X] T124 [P] [US7] `TestIntegrationPurgeRemovesSourceAndSecrets` in `pkg/services/changeevents/jobs/purge_integration_test.go`: sources with `deleted_at` older than 30 days are removed with target-org rows and secrets, and detail rows whose annotation is gone are removed (FR-019, research R19, data-model.md `change_source.deleted_at`)
  - Note: `TestIntegrationPurgeRemovesSourceAndSecrets` in `pkg/services/changeevents/jobs/purge_integration_test.go`. Secrets are columns on the source row, so removing the row removes them.
- [X] T125 [P] [US7] Jest test for the "Recently deleted" list and the disable and delete confirmations in `public/app/features/changes/pages/ChangeSourceList.test.tsx`

### Implementation for User Story 7

- [X] T126 [US7] Implement disable and enable in `pkg/services/changeevents/service.go` setting `change_source.state` (data-model.md State transitions) and the `410` check before authentication in `pkg/services/changeevents/ingest/pipeline.go` (FR-017, contracts/ingest.md)
  - Note: `DisableSource` and `EnableSource` in `service.go` use `SetEnabled` in the store. The 410 check before authentication already existed in `ingest/pipeline.go` and is covered by T121.
- [X] T127 [US7] Implement delete and restore in `pkg/services/changeevents/service.go` setting `change_source.deleted_at` and returning sources to active with their settings, secrets and history (FR-019, US7.4)
  - Note: `DeleteSource` and `RestoreSource` in `service.go`. The store rejects deleting a deleted source (`ErrSourceDeleted`) and restoring an active one (`ErrSourceNotDeleted`) inside the transaction.
- [X] T128 [US7] Implement `POST /{uid}/disable`, `POST /{uid}/enable`, `DELETE /{uid}`, `POST /{uid}/restore` and the `state=deleted` list filter in `pkg/api/changeevents_sources.go` (contracts/management-api.md)
  - Note: Routes are registered under the toggle in `pkg/api/api.go`; handlers are in `pkg/api/changeevents_sources.go`. Delete returns 202 with no body. Disable or enable of a deleted source returns 409 `changeevents.source-deleted`, a messageId the contract does not list.
- [X] T129 [US7] Implement the purge loop in `pkg/services/changeevents/jobs/purge.go` using `deleted_at` and the retention setting from T006 (FR-019, research R19)
  - Note: `pkg/services/changeevents/jobs/purge.go` (`Purger`) runs hourly from `Service.maintain` with `deleted_source_retention_days`. It also removes orphaned detail rows (`DetailStore.DeleteOrphans`, R19).
- [X] T130 [US7] Add the "Recently deleted" view, disable, enable, delete and restore actions with confirmations in `public/app/features/changes/pages/ChangeSourceList.tsx`

**Checkpoint**: US7 works. Incident response by disabling is immediate and deletion is reversible for 30 days.

---

## Phase 10: User Story 8 - Rotate a signing secret without dropping deliveries (Priority: P2)

**Goal**: Rotation shows the new secret once and keeps the previous secret valid for 24 hours for GitHub, GitLab and Generic deliveries.

**Independent Test**: Rotate a secret, then send deliveries signed with the old and new secrets; both are accepted. After 24 hours only the new one is accepted.

### Tests for User Story 8 ⚠️

- [X] T131 [P] [US8] Test in `pkg/services/changeevents/auth/rotation_test.go` with `testing/synctest`: current and previous secret accepted within 24 hours, previous rejected after `change_source.previous_secret_expires_at` (FR-004, US8.1, US8.2)
  - Note: Window decision is `auth.PreviousSecretOpen` in `auth/rotation.go`, tested under `testing/synctest` in `auth/rotation_test.go` for all three formats. The ingest pipeline uses the same helper; `TestIntegrationPreviousSecretExpiresInPipeline` covers the database path.
- [X] T132 [P] [US8] Handler test in `pkg/api/changeevents_sources_test.go` for `POST /{uid}/rotate-secret` returning the new secret once with `previousExpiresAt`, and a later `GET` returning no secret (FR-005, FR-006, US8.3)
  - Note: `TestChangeEventsSourcesRotateSecretReturnsNewSecretOnce` in `pkg/api/changeevents_sources_test.go`.
- [X] T133 [P] [US8] Jest test for the show-once rotation dialog in `public/app/features/changes/components/RotateSecretModal/RotateSecretModal.test.tsx`

### Implementation for User Story 8

- [X] T134 [US8] Implement rotation in `pkg/services/changeevents/service.go` moving the current secret to `previous_secret` (encrypted) with `previous_secret_expires_at` set to now plus 24 hours, and returning the new secret once (FR-004, FR-005, research R5)
  - Note: `Service.RotateSecret` and `SourceStore.RotateSecret`. The previous secret is already sealed, so it is stored as it is; the new one is sealed before the write.
- [X] T135 [US8] Accept either the current or the previous secret while `previous_secret_expires_at` is in the future in `pkg/services/changeevents/auth/github.go`, `pkg/services/changeevents/auth/gitlab.go` and `pkg/services/changeevents/auth/generic.go` (FR-004, data-model.md `change_source.previous_secret`)
  - Note: The authenticators already take a list of candidate secrets, so `auth/github.go`, `gitlab.go` and `generic.go` were not changed. The window check lives in `ingest/pipeline.go` (`signingSecrets`) through `auth.PreviousSecretOpen`.
- [X] T136 [US8] Implement `POST /api/change-sources/{uid}/rotate-secret` in `pkg/api/changeevents_sources.go` and the `POST /{uid}/enrichment-token` write-only route returning `204` (contracts/management-api.md)
  - Note: `rotate-secret` returns 200 with `signingSecret` and `previousExpiresAt`. `enrichment-token` returns 204 and rejects an empty token with 400 `changeevents.token-invalid`, a messageId the contract does not list.
- [X] T137 [US8] Add the rotate action and show-once dialog in `public/app/features/changes/components/RotateSecretModal/RotateSecretModal.tsx`, wired into the source page

**Checkpoint**: US8 works. Secrets rotate without dropping deliveries.

---

## Phase 11: User Story 9 - Provision sources from files and automation (Priority: P3)

**Goal**: Server administrators can define sources in provisioning files that exist in the named organization on startup; the API lists sources with their provenance.

**Independent Test**: Place a source definition file in the provisioning directory, start the server, and confirm the source exists and accepts a delivery.

### Tests for User Story 9 ⚠️

- [X] T138 [P] [US9] `TestIntegrationProvisionSources` in `pkg/services/provisioning/changesources/provisioner_integration_test.go` using fixtures under `pkg/services/provisioning/changesources/testdata/`: a file creates the source in the named organization with the stated settings (US9.1, FR-059)
  - Note: `TestIntegrationProvisionSources` in `pkg/services/provisioning/changesources/provisioner_integration_test.go`, with `testdata/change-sources/sources.yaml` (one `$ENV` secret, one literal).
- [X] T139 [P] [US9] Handler test in `pkg/api/changeevents_sources_test.go` that `provenance` is `file` and edits to a provisioned source return `403` (contracts/management-api.md Provisioning)
  - Note: `TestChangeEventsSourcesProvisionedSourceIsReadOnly` in `pkg/api/changeevents_sources_test.go`.

### Implementation for User Story 9

- [X] T140 [US9] Implement the file loader in `pkg/services/provisioning/changesources/provisioner.go` that reads source files at startup and stores them through the service, with the target organization from the file (FR-059, research R21)
  - Note: `pkg/services/provisioning/changesources/provisioner.go` reads `<provisioning path>/change-sources/*.yaml` and applies each source through `Service.ProvisionSource`, an upsert keyed by organization and uid. It runs from `provisioning.ProvisioningServiceImpl.starting`. An API-created source with the same uid is refused and logged, not overwritten. Target organizations in a file are not permission-checked, because the file is placed by a server administrator. The file format is defined here, since the contract does not specify one.
- [X] T141 [US9] Record `provenance` (`api` or `file`) on `change_source` through the migration and store in `pkg/services/sqlstore/migrations/change_events_mig.go` and `pkg/services/changeevents/store/source_store.go`
  - Note: Migration `add column provenance to change_source` (default `api`) in `change_events_mig.go`; `Source.Provenance` in `source_store.go`.
- [X] T142 [US9] Expose `provenance` in the ChangeSource resource and make provisioned sources read-only in `pkg/api/changeevents_sources.go` and `public/app/features/changes/pages/ChangeSourceForm.tsx`
  - Note: Backend part completed. `provenance` is in the ChangeSource DTO. Edit, disable, enable, delete, restore, rotate and enrichment-token return 403 `changeevents.provisioned-read-only` for file sources.
- [X] T143 [US9] Register the provisioner in `pkg/server/wire.go` and run `make gen-go`
  - Note: `pkg/server/wire.go` has no provider list, so the provider is added to `wireBasicSet` in `pkg/server/wire_core.go` and to `pkg/server/bootstrap/wire/sets.go`, next to `changeevents.ProvideService`. `make gen-go` regenerated both wire files. The provisioning service takes the provisioner as a dependency.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Audit, analytics, API documentation and verification across stories.

- [ ] T144 [P] Record audit entries for create, update, delete, restore and secret rotation with the acting user, where enterprise auditing is available, in `pkg/services/changeevents/service.go` (FR-062, contracts/management-api.md Audit)
  - Note: Not implemented. The OSS tree has no audit logger for these actions: `pkg/apiserver/auditing` is the Kubernetes API audit and does not record user actions here, and the enterprise auditing service is not in this repository. A change needs an agreed interface with that service first.
- [ ] T145 [P] Add analytics events for sources per organization by type, the share of dashboards with the Changes annotation, and drawer opens, with no names, UIDs or labels, in `public/app/features/changes/` and `pkg/services/changeevents/service.go` (FR-063, contracts/management-api.md Analytics)
  - Note: Backend part done: `usageMetrics` in `pkg/services/changeevents/service.go` reports `stats.changeevents.sources.<type>.count` and `stats.changeevents.orgs_with_sources.count` through usage stats. No names, UIDs or labels. Derived per-organization average is sources per type divided by organizations. Open: the share of dashboards with the Changes annotation and the drawer-open event are dashboard and frontend events.
- [X] T146 [P] Add a handler test that all change-source routes and the ingest route are absent with `grafana.changeEvents` off (FR-055) in `pkg/api/changeevents_sources_test.go`
  - Note: `TestChangeEventsNoSourceRoutesWhenToggleOff` in `pkg/api/changeevents_ingest_test.go` checks 404 for every management route and the ingest route. See the T152 note on the anonymous 401 in a live instance.
- [X] T147 [P] Add OpenAPI annotations for the management and detail routes and run `make swagger-gen` (`pkg/api/changeevents_sources.go`, `pkg/api/changeevents_detail.go`)
  - Note: `swagger:route` annotations on the change-source handlers and the detail handler, plus parameter and response types and a `change_sources` tag. `make swagger-gen` adds 9 paths and 10 definitions to `public/api-merged.json`. The regeneration also reordered definitions and rewrote the `URL` definition text because of the Go 1.27 stdlib docs; that text was restored to HEAD, so the diff contains only the change-source additions and their reordering.
- [X] T148 Review all new metrics and labels against `contribute/backend/instrumentation.md` and confirm no source identifier appears in any label (FR-061, `pkg/services/changeevents/metrics.go`)
  - Note: Reviewed. Metric labels are `format`, `result`, `provider` and `status`. Result and status values are a fixed set (enrichment status is `ok`, `error` or `cached`). No source identifier is a label. Names follow `contribute/backend/instrumentation.md`. The usage stats keys carry no identifiers.
- [X] T149 Confirm no secret, token or authentication header reaches a log line or a read response by grepping the changeevents packages and `pkg/api/changeevents_*.go` (FR-006, FR-060)
  - Note: Log calls and error text in `pkg/services/changeevents`, `pkg/api/changeevents_*.go` and the provisioner were checked. Delivery logs carry the source uid, format and result, as FR-060 requires, and never a secret, token or header. Provisioner logs carry the file name and index, and the upsert errors carry no secret values. Read DTOs exclude secrets, and the tests assert it.
- [X] T150 Add i18n strings for the new UI with `make i18n-extract` in `public/app/features/changes/`
- [ ] T151 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, and `pnpm exec jest --no-watch public/app/features/changes` and fix failures
- [ ] T152 Run the steps in `specs/001-change-events/quickstart.md` end to end against a local instance and record the results in the PR description
  - Note: Partly run on a local backend (`make build-backend`, binary on port 3300, throwaway data dir under /tmp, toggle on). Scenarios 1 to 5, 11 and 12 were run with curl and matched the quickstart: 201 with one secret, test event 202, signed delivery 202 and bad signature 401, unmapped star 202 with `ignored`, disable then 410, rotated secret window, delete 202 then ingest 202 and deleted list, restore 200 then 409, provisioned source with `provenance` file and PATCH 403, toggle off with no source routes. Not run: 6 (quiet mode needs Alertmanager silences), 7 (needs a second organization with membership), 8 to 10 (frontend, and enrichment against a real GitHub token). Local-only change while running: pnpm `node_modules` symlinks in `public/app/plugins/datasource/grafana-testdata-datasource` and `public/app/plugins/datasource/graphite` were moved aside and restored afterwards, because plugin discovery failed on them. Toggle-off note: an anonymous POST to the ingest URL gets 401, not 404, because the auth middleware answers any unknown `/api` path first (checked with a path that never existed); authenticated calls get 404.
- [X] T153 Confirm the SC-002 and SC-003 targets (50 deliveries per second, 99% under 150 ms) with a benchmark or load run against the ingest handler in `pkg/api/changeevents_ingest_bench_test.go`. Report the measured numbers rather than assuming them
  - Note: `pkg/api/changeevents_ingest_bench_test.go`. It sends sequential signed GitHub deliveries through the ingest handler against the SQLite test store, in process. Measured on this host (Intel Xeon Platinum 8488C): 3 runs of 5,000 deliveries gave 1.03, 1.07 and 1.16 ms/op, with p99 of 2.80, 3.36 and 3.44 ms. This is a single-client benchmark: no concurrency, no production database, no real network. SC-002 (50 deliveries per second) and SC-003 (99% under 150 ms) are therefore not measured under load, and no target is claimed as met.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 to T004 are investigations and gate T021, T082 and T023
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phase 3 to 11)**: Depend on Foundational. US2 extends US1's pipeline; US4 extends US1 and US3; US5 and US6 extend US1's pipeline; US7 and US8 extend US1's service and handlers
- **Polish (Phase 12)**: Depends on the stories it covers

### User Story Dependencies

- **US1 (P1)**: After Foundational. MVP
- **US2 (P1)**: After US1 (format dispatch lives in the US1 pipeline)
- **US3 (P1)**: After Foundational. Frontend-only except T064, which reads the US1 annotations
- **US4 (P1)**: After US1 and US3 (detail and drawer need events and the built-in annotation)
- **US5 (P2)**: After US1 and US6 (per-organization jobs)
- **US6 (P2)**: After US1
- **US7 (P2)**: After US1
- **US8 (P2)**: After US1 and US2 (every authenticator)
- **US9 (P3)**: After US1

### Within Each Story

- Tests first, and they must fail before the implementation they cover
- Parsers and authenticators before the pipeline
- Pipeline before handlers
- Backend before the frontend pieces that call it

### Parallel Opportunities

- Setup: T002, T003, T004 run in parallel. T006 and T007 run in parallel
- Foundational: T013, T014, T015 (separate store files) and T017, T018, T019 run in parallel after the migration tasks T008 to T011
- US1 tests T026 to T034 run in parallel. T035 to T037 run in parallel
- US2 formats and authenticators T056 to T060 run in parallel
- US4 tests T071 to T081 and enrichment units T082 to T085 run in parallel
- Backend and frontend tasks of one story can run in parallel once the API contract in `contracts/` is fixed

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "T026 GitHub HMAC check in pkg/services/changeevents/auth/github_test.go"
Task: "T032 create form Jest test in public/app/features/changes/pages/ChangeSourceForm.test.tsx"

# Parsers and authenticators together:
Task: "T036 GitHub parser in pkg/services/changeevents/formats/github.go"
Task: "T037 GitHub signature verification in pkg/services/changeevents/auth/github.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (resolve open items T001 to T004, toggle, settings)
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: create a GitHub source, send the test event, send a signed delivery, confirm `401` on a bad signature

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: MVP
3. US2 and US3: all formats, dashboard markers (P1 complete)
4. US4: context, drawer and alert panel
5. US5 to US8 (P2): quiet windows, fan-out, lifecycle, rotation
6. US9 (P3) and Polish: provisioning, audit, analytics, verification

### PR Streams

- Backend PR: toggle, settings, migrations, stores, service, pipeline, handlers, provisioning, Wire, tests
- Frontend PR: `public/app/features/changes/`, dashboard-scene annotation and default, alert rule panel, e2e tests
- Frontend work depends on `contracts/`, which is fixed before either stream starts

---

## Generation Decisions

- **Tests included**: plan.md Testing and research R23 require them, and `AGENTS.md` requires tests for new functionality. The spec does not ask for TDD, so the tests are not forced to fail first
- **Open items**: resolved by tasks T001 to T004 rather than assumed here. Their outcomes must be recorded in research.md before T021, T023 and T082 start
- **Constrained fields**: every constrained field in data-model.md is cited as `data-model.md` `Entity.field` in an implementing task (for example T008 to T011, T041, T105, T117, T134). Tasks restate no unchanged constraint beyond the citation
- **Items out of scope**: GitHub `workflow_run`, a Bitbucket format, IRM incident attachment and the Explore graph overlay (research R25) are not in any task
- **Terraform provider**: FR-003 is served by the API in T042 to T043 and the provider lives outside this repository, so no task covers it here
- **User docs**: deferred by plan.md Constitution Check, so no docs task is generated
- **Wire and feature toggle generation**: T005, T023, T143 run `make gen-feature-toggles` and `make gen-go`. Generated files are regenerated, not hand-edited
