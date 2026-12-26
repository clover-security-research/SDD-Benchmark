---

description: "Task list for the Change Events feature"
---

# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan asks for them (research R23, the plan's "Security controls that must each have a negative test" table) and the repository rules in `AGENTS.md` require tests for new functionality. Go tests use `testing/synctest` for anything time-based; SQL store tests are named `TestIntegration*`; frontend tests follow the `frontend-testing-strategy` skill.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US8)
- Every task names the file or directory it changes

## Path Conventions

- Backend: `pkg/services/changeevents/` (new domain service), plus the existing files listed in plan.md
- Frontend: `public/app/features/change-events/` (new feature folder), plus the integration points listed in plan.md
- Design references: `contracts/…`, `data-model.md`, `research.md` (R1 to R25) and `quickstart.md` are in `specs/001-change-events/`
- Field constraints are cited as data-model.md `entity.field`; the definition in data-model.md is authoritative and is not repeated here

## Decisions taken while generating these tasks

Nobody was available to answer questions, so these were decided here:

1. **Tests are included** (see above). Within a story, write the tests first and see them fail.
2. **Constitution**: `.specify/memory/constitution.md` is the unfilled template, so there are no constitution gates. The `AGENTS.md` rules used as gates in plan.md apply to every task.
3. **Backend and frontend ship in separate pull requests** (`AGENTS.md`, research R24). Inside each story the tasks are split under "Backend" and "Frontend" headings; do not mix them in one pull request. Nothing is pushed without human approval.
4. **All four delivery formats, including the Argo CD address, are part of US1**, because US1's independent test sends a delivery "in each supported format". US6 adds only what a multi-format source needs: editing the accepted formats and the UI for it.
5. **The ingest state check (`410`) is built in US1**, because the pipeline order is fixed by the contract; the operations that put a source into those states are US5.
6. **Tables are added story by story** in the one migration file: `change_source`, `change_delivery`, `change_event` in Foundational; `change_source_link` in US2; `change_source_host` in US3; `change_deploy_window` in US4; `change_source_target` in US7.
7. **US1 is verified without the timeline API** (which is US2): through store tests and `GET /api/annotations?tags=change`. The UI check "appears in the timeline" of US1 scenario 6 becomes fully visible once US2 is in.
8. **Cross-squad confirmations** (plan.md, "Items needing confirmation from other squads") cannot be done by an implementing agent. Tasks that touch another squad's code are marked "**Review**: <squad>" so the pull request description can ask for it.
9. **Docs** tasks cover feature, API and configuration pages. The migration guide and the Terraform provider are out of scope (spec, Assumptions).

---

## Decisions and status recorded during implementation

Nobody was available to answer questions, so these choices were made during `/speckit-implement`:

- The state a source had before deletion is kept in its tombstone name key, so no extra column was added; restore returns the source to that state.
- Turning "Quiet during deploys" off ends the open windows but does not drop deliveries that are still pending.
- `PUT /sources/:uid` leaves omitted properties unchanged.
- "Send test event" sends a sample in the source's first accepted format (Generic preferred), signed with the real secret and flagged as a test. On a deleted source it answers not found.
- Turning "Quiet during deploys" on requires both `alert.silences:create` and `alert.instances:create`, because the Alertmanager asks for both for a silence that is not bound to a rule.
- The owner organization's copy of an event has the delivery's UID.
- A Grafana server admin who is not a member of an organization cannot add it under "Also post to".
- Deploy windows use a second `SilenceService` instance exposed by `ngalert`; it is nil when unified alerting is disabled and windows then record a failure instead of silencing.
- Enrichment caches successful lookups only.
- Generic deliveries with an invalid kind, message or time get `422`; a tool push with more than 100 commits is refused.
- Secrets in provisioning files replace the stored ones without an overlap period. A provisioned source takes over a source of the same name created in the UI, as data source provisioning does.
- Marker annotations are written by an access-policy identity that holds only `annotations:create` and `annotations:delete` on organization annotations in one organization. With `[annotations.app_platform]` proxying the annotation API server accepts reserved tags from any access-policy identity; this needs confirmation from the annotations owners.
- Label values that are longer than 100 characters, contain `:` or have surrounding spaces are left off the marker's tags (the tag table cannot hold them); they stay complete on the event.
- Feature toggles are read through OpenFeature in new frontend code, because the lint rule refuses `config.featureToggles` there.
- Explore markers are opt-in on `GraphContainer` so that the alert rule editor preview does not show them.
- The `changeevents.sources` kind was added to the access control permission registry; without it the server does not start with the fixed roles declared.
- The migration ID golden file was regenerated as its test instructs. That test also warns that new legacy SQL schema is discouraged; the plan's choice of SQL tables was kept and needs confirmation from the database owners.
- Target rows are removed in the organization delete transaction; sources owned by a deleted organization are not removed.

Status of the tasks that could not be completed as written:

- T166: the Playwright journey is written but was not run (no e2e environment here).
- T169: Go tests ran on SQLite only (no MySQL or Postgres matrix); `make lint-go` was not run because `golangci-lint` is not installed; `go vet`, `gofmt`, Jest, `pnpm typecheck`, ESLint, Prettier and `make gen-feature-toggles gen-go` (no further diff) passed. Full-server Go tests under `pkg/tests/api` fail in this checkout at core plugin discovery because of `node_modules` symlinks, unrelated to this feature.
- T170: not done as written. A reduced check ran against a locally built server with the toggle on: create a source, send a test event, see it on the timeline and as a marker annotation, reserved tag refused with `400`, unauthenticated delivery refused with `401`. Scenarios 1 to 8 in the browser, with real tools, and the performance check were not run.
- T171: not done. Nothing was committed or pushed, per the instructions for this step.
- Known gaps left for follow-up: a failed marker write is not retried; failed deliveries retry without backoff; deliveries from one source may be processed out of order by different workers; enrichment that has not run when an instance stops is lost; restoring a deleted source through provisioning does not check `max_sources_per_org`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggles, settings and empty packages that everything else builds on

- [X] T001 Add the `changeEvents` (public preview, off) and `changeEventsExploreGraph` (experimental, frontend, off) toggles per contracts/configuration.md in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` and keep the generated Go, TypeScript, CSV and JSON files
- [X] T002 [P] Add the `[change_events]` section reader with the seven keys and defaults of contracts/configuration.md in `pkg/setting/setting_change_events.go` (parse `enrichment_private_hosts` into `host[:port]` entries), call it from `pkg/setting/setting.go`, and test defaults and overrides in `pkg/setting/setting_change_events_test.go`
- [X] T003 [P] Add the `[change_events]` section with defaults and comments (including the "per Grafana instance" note for rate limits, research R9) to `conf/defaults.ini` and, commented out, to `conf/sample.ini`
- [X] T004 [P] Create the service package with interfaces (`SourceService`, `IngestService`, `TimelineService`, `DeployWindowEnder`) and the `errutil` errors for every `messageId` in contracts/sources-api.md ("Errors") in `pkg/services/changeevents/changeevents.go`
- [X] T005 [P] Create the frontend feature folder with shared types mirroring the read shapes of contracts/sources-api.md and contracts/timeline-api.md in `public/app/features/change-events/types.ts`, and an empty RTK Query slice in `public/app/features/change-events/api/changeEventsApi.ts` registered in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts` (same pattern as `publicDashboardApi`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, permissions, secrets and wiring that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Create the `change_source` table and indexes in `pkg/services/sqlstore/migrations/changeevents_mig.go` and register it in `pkg/services/sqlstore/migrations/migrations.go`. Columns and types per data-model.md: `change_source.id`, `change_source.uid`, `change_source.org_id`, `change_source.name`, `change_source.name_key`, `change_source.type`, `change_source.formats`, `change_source.default_labels`, `change_source.state`, `change_source.provisioned`, `change_source.secret_current`, `change_source.secret_previous`, `change_source.secret_previous_expires_at`, `change_source.argocd_secret_current`, `change_source.argocd_secret_previous`, `change_source.argocd_secret_previous_expires_at`, `change_source.enrichment_token`, `change_source.enrichment_token_rev`, `change_source.quiet_enabled`, `change_source.quiet_window_seconds`, `change_source.quiet_enabled_by`, `change_source.created_by`, `change_source.updated_by`, `change_source.created`, `change_source.updated`, `change_source.deleted_at`. Must work on SQLite, MySQL and PostgreSQL
- [X] T007 Add the `change_delivery` table and indexes to `pkg/services/sqlstore/migrations/changeevents_mig.go`. Columns per data-model.md: `change_delivery.id`, `change_delivery.uid`, `change_delivery.source_id`, `change_delivery.org_id`, `change_delivery.format`, `change_delivery.dedupe_key`, `change_delivery.body`, `change_delivery.normalized`, `change_delivery.is_test`, `change_delivery.status`, `change_delivery.attempts`, `change_delivery.claimed_by`, `change_delivery.claimed_until`, `change_delivery.received_at`, `change_delivery.processed_at`, `change_delivery.last_error`
- [X] T008 Add the `change_event` table and indexes to `pkg/services/sqlstore/migrations/changeevents_mig.go`. Columns per data-model.md: `change_event.id`, `change_event.uid`, `change_event.org_id`, `change_event.delivery_id`, `change_event.source_id`, `change_event.source_uid`, `change_event.source_name`, `change_event.source_org_id`, `change_event.format`, `change_event.kind`, `change_event.time`, `change_event.received_at`, `change_event.message`, `change_event.deployment_id`, `change_event.service`, `change_event.env`, `change_event.labels`, `change_event.links`, `change_event.commits`, `change_event.enrichment`, `change_event.is_test`, `change_event.annotation_id`
- [X] T009 [P] Define the Go models `Source`, `Delivery`, `Event`, `NormalizedEvent`, the enumerations (data-model.md `change_source.type`, `change_source.state`, `change_delivery.status`, `change_event.kind`), the read DTOs of contracts/sources-api.md and contracts/timeline-api.md, and the limit constants of the "Field limits" table (data-model.md `change_event.labels`, `change_event.message`, `change_event.deployment_id`, `change_event.links`, `change_event.commits`, `change_event.time`) in `pkg/services/changeevents/models.go`. Read DTOs must have no field for a secret, the Argo CD address or the enrichment token (FR-004)
- [X] T010 [P] Define actions `changeevents.sources:read` and `changeevents.sources:write`, scope `changeevents.sources:uid:<uid>`, fixed roles `fixed:changeevents.sources:reader` and `fixed:changeevents.sources:writer` (granted to `Admin`), a `DeclareFixedRoles` function and the evaluators (including a `ConfigurationPageAccess` evaluator for the nav entry) per research R14 in `pkg/services/changeevents/accesscontrol.go`, with a test in `pkg/services/changeevents/accesscontrol_test.go`
- [X] T011 [P] Implement secret generation (`crypto/rand`, 32 bytes, base62), encryption and decryption through `secrets.Service` outside database transactions, and constant-time candidate matching against current and still-valid previous values per research R10 in `pkg/services/changeevents/service/secrets.go`, with `testing/synctest` tests for previous-secret expiry in `pkg/services/changeevents/service/secrets_test.go`
- [X] T012 [P] Register the four collectors of contracts/configuration.md ("Metrics") on an injected `prometheus.Registerer` with enumerated label values only, following `contribute/backend/instrumentation.md`, in `pkg/services/changeevents/metrics.go`, with a test that registering twice on separate registries does not panic in `pkg/services/changeevents/metrics_test.go`
- [X] T013 Move construction of the migration-aware annotation repository (`annotationsapi.NewMigrationRepository`) out of `pkg/api/http_server.go` into a Wire provider in `pkg/services/annotations/annotationsapi/` so `HTTPServer` and the new service share one instance (research R3); behaviour of the existing annotation API must not change. **Review**: dashboards squad
- [X] T014 Implement `ProvideService` (dependencies: `setting.Cfg`, `db.DB`, `featuremgmt.FeatureToggles`, `accesscontrol.Service` for `DeclareFixedRoles`, `secrets.Service`, `routing.RouteRegister`, the shared annotation repository, `prometheus.Registerer`) and a background `Run` that does nothing while `changeEvents` is off in `pkg/services/changeevents/service/service.go`; add the providers to `pkg/server/wire.go`, register the background service in `pkg/registry/backgroundsvcs/background_services.go`, and run `make gen-go` (depends on T004, T010, T011, T012, T013)
- [X] T015 Add toggle-gated route registration (no route is registered when `changeEvents` is off, so every `/api/change-events/*` path is a plain `404`, FR-019) in `pkg/services/changeevents/api/api.go`, with a test for both toggle states in `pkg/services/changeevents/api/api_test.go` (depends on T014)
- [X] T016 [P] Add the plain-text and link helpers (`isSafeHttpUrl` accepting only `http` and `https`, HTML-escape helper for annotation text) per research R20 in `public/app/features/change-events/utils/plainText.ts`, with tests for `javascript:`, `data:`, relative and malformed URLs in `public/app/features/change-events/utils/plainText.test.ts`
- [X] T017 [P] Add fakes for `SourceService`, `IngestService`, `TimelineService` and the silence client for other packages' tests in `pkg/services/changeevents/changeeventstest/fake.go`

**Checkpoint**: Migrations run, the service is wired and inert with the toggle off, and stories can start

---

## Phase 3: User Story 1 - Connect a CI/CD tool and see changes arrive (Priority: P1) 🎯 MVP

**Goal**: An Org Admin creates a source, gets its ingest address and secret once, and authenticated deliveries in any of the four formats become change events (a `change_event` row plus a marker annotation) in the source's organization within seconds. Unauthenticated deliveries leave nothing behind.

**Independent Test**: quickstart.md Scenario 1. Create a source, send a correctly authenticated delivery in each format and confirm a `change_event` row and a marker (`GET /api/annotations?tags=change`) with the expected kind, time, message and labels; repeat with a wrong or missing credential and confirm nothing is recorded.

### Tests for User Story 1 ⚠️

> Write these first and see them fail before implementing

- [X] T018 [P] [US1] `TestIntegration*` store tests for source create, get, list and update, the unique `(org_id, name_key)` rule and organization isolation in `pkg/services/changeevents/store/sources_test.go`
- [X] T019 [P] [US1] `TestIntegration*` store tests for delivery insert, duplicate `(source_id, dedupe_key)` returning the existing `uid`, claim with lease, and mark processed in `pkg/services/changeevents/store/deliveries_test.go`
- [X] T020 [P] [US1] Authentication tests per format (valid; missing, wrong and truncated credential; Generic timestamp outside ±5 minutes with `testing/synctest`; unknown source takes the dummy-HMAC path and returns the identical `401` body) in `pkg/services/changeevents/ingest/auth_test.go`
- [X] T021 [P] [US1] Recognition tests for a single-format source of each type, including "a request on the ordinary address is never Argo CD" and "`User-Agent` and body shape are ignored" in `pkg/services/changeevents/ingest/recognise_test.go`
- [X] T022 [P] [US1] Table-driven mapping tests for every row of the "Mapping of tool events" table in contracts/ingest-api.md, unmapped types returning "ignored", derived `service` and `env` labels (research R25) and deployment identifiers, with payload fixtures under `pkg/services/changeevents/ingest/formats/testdata/` and tests in `pkg/services/changeevents/ingest/formats/formats_test.go`
- [X] T023 [P] [US1] Validation and label-merge tests: every row of the "Field limits" table in data-model.md refused with the field named and nothing truncated, `change_` labels ignored, precedence derived < default < explicit (research R25; spec US1 scenario 4) in `pkg/services/changeevents/ingest/validate_test.go`
- [X] T024 [P] [US1] Rate-limit tests with `testing/synctest` (per-source bucket, per-IP bucket for unknown sources, bounded bucket map, `Retry-After`) in `pkg/services/changeevents/ingest/ratelimit_test.go`
- [X] T025 [P] [US1] Pipeline order tests proving the limit and body-size checks run before any authentication work and that a refused delivery makes no store call (SC-003 negative test) using fakes in `pkg/services/changeevents/ingest/pipeline_test.go`
- [X] T026 [P] [US1] HTTP contract tests for both ingest routes covering every row of the "Responses" table in contracts/ingest-api.md, and that no Grafana session or token is consulted, in `pkg/services/changeevents/api/ingest_test.go`
- [X] T027 [P] [US1] HTTP contract tests for `GET/POST /sources`, `GET/PUT /sources/{uid}` and `POST /sources/{uid}/test`: permissions, other-organization source is `404`, secrets returned only in the create response, no secret field in any read or error body (SC-007 negative test) in `pkg/services/changeevents/api/sources_test.go`
- [X] T028 [P] [US1] Processor tests: one `change_event` row and one marker per accepted delivery, marker tags and escaped text per data-model.md "Marker annotation", delivery discarded when the source is not active at write time (SC-004 negative test), test events tagged `change_test:true`, in `pkg/services/changeevents/processor/processor_test.go`
- [X] T029 [P] [US1] Logger tests proving the Argo CD address secret is replaced by `:addressSecret` in `pkg/middleware/loggermw/logger_test.go` and in the tracing middleware test beside `pkg/middleware/request_tracing.go`
- [X] T030 [P] [US1] Jest and React Testing Library tests for the source form (required fields, label editor), the secret-once dialog (secret shown, copy buttons, not retrievable after close) and Send test event in `public/app/features/change-events/admin/SourceForm.test.tsx` and `public/app/features/change-events/admin/SecretOnceDialog.test.tsx`

### Implementation for User Story 1 — Backend

- [X] T031 [P] [US1] Implement source queries (insert, get by UID without cache for ingest, get by UID in organization, list by state, update) in `pkg/services/changeevents/store/sources.go`; set `name_key` equal to the name for live sources (data-model.md `change_source.name_key`)
- [X] T032 [P] [US1] Implement delivery queries (insert returning the existing `uid` on a duplicate key, claim with `claimed_by`/`claimed_until`, mark processed or failed with a category-only error) per data-model.md `change_delivery.dedupe_key`, `change_delivery.status`, `change_delivery.last_error` in `pkg/services/changeevents/store/deliveries.go`
- [X] T033 [P] [US1] Implement event queries (insert per organization, set `annotation_id`, get by UID in organization) including the `service` and `env` copies (data-model.md `change_event.service`, `change_event.env`) in `pkg/services/changeevents/store/events.go`
- [X] T034 [US1] Implement source create, get, list and update in `pkg/services/changeevents/service/sources.go`: validation per data-model.md `change_source.name`, `change_source.type` (immutable), `change_source.default_labels`; on create `change_source.formats` is the single format matching the type (FR-011), the signing secret is generated, and an Argo CD address secret is generated when the type is `argocd` (data-model.md `change_source.argocd_secret_current`); return plaintext secrets only from create; write one `changeevents.audit` log line per action with user, source UID and changed field names, never values (research R22) (depends on T011, T031)
- [X] T035 [US1] Implement handlers and routes for `GET /sources`, `GET /sources/{uid}`, `POST /sources`, `PUT /sources/{uid}` with access-control middleware and `ingestUrl` built from `root_url`, per contracts/sources-api.md, in `pkg/services/changeevents/api/sources.go` and register them in `pkg/services/changeevents/api/api.go` (depends on T034)
- [X] T036 [P] [US1] Implement the per-source and per-client-IP token buckets on `golang.org/x/time/rate` with a bounded bucket map (pattern of `pkg/registry/apis/provisioning/webhooks/ratelimit.go`, research R9) in `pkg/services/changeevents/ingest/ratelimit.go`
- [X] T037 [P] [US1] Implement format recognition in the fixed order of contracts/ingest-api.md step 3, limited to the source's enabled formats and using only headers and the route, in `pkg/services/changeevents/ingest/recognise.go`
- [X] T038 [P] [US1] Implement per-format authentication per the "Authentication per format" table in contracts/ingest-api.md with `crypto/hmac.Equal` / `crypto/subtle`, the dummy HMAC for unknown sources and one fixed failure value (research R7) in `pkg/services/changeevents/ingest/auth.go`
- [X] T039 [P] [US1] Implement the Generic mapper (required `kind` and `message`, `time` defaulting to receipt, unknown properties ignored; data-model.md `change_event.kind`) and its dedupe key in `pkg/services/changeevents/ingest/formats/generic.go`
- [X] T040 [P] [US1] Implement the GitHub mapper (`deployment`, `deployment_status`, default-branch `push`, published `release`; derived labels; commit references; `X-GitHub-Delivery` dedupe key) in `pkg/services/changeevents/ingest/formats/github.go`
- [X] T041 [P] [US1] Implement the GitLab mapper (`Deployment Hook`, default-branch `Push Hook`, `Release Hook` create; derived labels; `X-Gitlab-Event-UUID` or body-hash dedupe key) in `pkg/services/changeevents/ingest/formats/gitlab.go`
- [X] T042 [P] [US1] Implement the Argo CD mapper for the documented template body (`sync-running`, `sync-succeeded`, `deployed`, `sync-failed`; deployment identifier `<app name>@<revision>`; body-hash dedupe key) in `pkg/services/changeevents/ingest/formats/argocd.go`
- [X] T043 [P] [US1] Implement field validation and the label merge in `pkg/services/changeevents/ingest/validate.go`, enforcing the "Field limits" table by citation: data-model.md `change_event.labels`, `change_event.message`, `change_event.deployment_id`, `change_event.links`, `change_event.commits`, `change_event.time`; return the offending field path for the `422` body; task-specific addition: merge precedence is derived < source defaults < explicit Generic labels (research R25)
- [X] T044 [US1] Implement `ingest.Pipeline` with the eight ordered steps of contracts/ingest-api.md (rate limit → `http.MaxBytesReader` → recognise → authenticate → state → replay → map and validate → insert pending delivery and signal the workers); increment `grafana_changeevents_deliveries_total{format,result}` and write one `changeevents.ingest` log line with `sourceUID`, `format`, `result` and nothing else (FR-064) in `pkg/services/changeevents/ingest/pipeline.go` (depends on T032, T036 to T043)
- [X] T045 [US1] Implement the two unauthenticated ingest routes (`POST /api/change-events/ingest/:sourceUID` and `…/argocd/:addressSecret`), exempt from sign-in and mapped to the response table of contracts/ingest-api.md, in `pkg/services/changeevents/api/ingest.go` and register them in `pkg/services/changeevents/api/api.go` (depends on T044)
- [X] T046 [P] [US1] Redact the last path segment of the Argo CD ingest route to `:addressSecret` in `pkg/middleware/loggermw/logger.go` and in the URL attribute set by `pkg/middleware/request_tracing.go` (research R8). **Review**: backend platform squad
- [X] T047 [US1] Implement the restricted writer identity (`identity.StaticRequester` for one organization with only the annotation actions the marker write needs, FR-055) in `pkg/services/changeevents/processor/identity.go`
- [X] T048 [US1] Implement the marker writer (organization annotation through the shared migration-aware repository; fields per data-model.md "Marker annotation": HTML-escaped `text`, reserved `tags`, `user_id` 0, no `data`) in `pkg/services/changeevents/processor/marker.go` (depends on T013, T047)
- [X] T049 [US1] Implement the workers in `pkg/services/changeevents/processor/processor.go`: in-process wake signal plus a 1-second poll, claim, a transaction that locks the source row, checks `state = active`, inserts the `change_event` row for the owning organization and marks the delivery processed; then re-read the source state and write the marker; observe `grafana_changeevents_processing_lag_seconds` (research R5, R6); start the workers from `Run` in `pkg/services/changeevents/service/service.go` only when the toggle is on (depends on T032, T033, T048)
- [X] T050 [US1] Implement Send test event: build a sample Generic event server-side, pass it through `ingest.Pipeline` with `is_test` set by the server (data-model.md `change_delivery.is_test`, `change_event.is_test`), expose `POST /sources/{uid}/test` in `pkg/services/changeevents/service/sources.go` and `pkg/services/changeevents/api/sources.go` (FR-008) (depends on T044)
- [X] T051 [P] [US1] Add the "Change events" entry under Administration, shown only with the `changeEvents` toggle and `changeevents.sources:read`, in `pkg/services/navtree/navtreeimpl/admin.go`

### Implementation for User Story 1 — Frontend (separate pull request)

- [X] T052 [US1] Add `listSources`, `getSource`, `createSource`, `updateSource` and `sendTestEvent` endpoints with cache tags to `public/app/features/change-events/api/changeEventsApi.ts`; the create result's `secrets` must not be kept in the RTK Query cache after the dialog closes
- [X] T053 [P] [US1] Build the tool setup instructions for GitHub, GitLab, Argo CD (including the notification template of contracts/ingest-api.md and the "store it like a password" warning) and Generic (signature recipe) in `public/app/features/change-events/admin/SetupInstructions.tsx`
- [X] T054 [P] [US1] Build the secret-once dialog showing the ingest address, signing secret and, when present, the Argo CD ingest address with copy buttons in `public/app/features/change-events/admin/SecretOnceDialog.tsx`
- [X] T055 [US1] Build the source form (type, name, default labels) with client-side checks that mirror, not replace, the server's (data-model.md `change_source.name`, `change_source.default_labels`) in `public/app/features/change-events/admin/SourceForm.tsx`, and the new and edit pages in `public/app/features/change-events/admin/NewSourcePage.tsx` and `public/app/features/change-events/admin/EditSourcePage.tsx` with the Send test event button (depends on T052 to T054)
- [X] T056 [US1] Build the sources list page with a Sources tab (name, type, state, ingest address with copy button) in `public/app/features/change-events/admin/SourcesListPage.tsx`
- [X] T057 [US1] Add toggle-gated routes for the list, new and edit pages in `public/app/routes/routes.tsx`; all user-facing strings go through `@grafana/i18n`

**Checkpoint**: quickstart.md Scenario 1 passes, including every negative check and the toggle-off check

---

## Phase 4: User Story 2 - See what changed on dashboards, in Explore and next to alerts (Priority: P1)

**Goal**: Readers see change markers on dashboards through a built-in Changes annotation, open a Changes drawer on dashboards and in Explore, find changes with the `change` tag, and see "Changes in the last 6h" on an alert rule. Ordinary annotations can never pass as change events, and markers never reach public dashboards.

**Independent Test**: quickstart.md Scenario 2. With events for two services and two environments, each surface shows exactly the events for its service, environment and time range as a Viewer; a user without annotation read gets none.

### Tests for User Story 2 ⚠️

- [X] T058 [P] [US2] `TestIntegration*` tests for the timeline query: service and env filters including the "no label matches everything" rule (FR-023), kind, free text through the dialect's `LIKE` helper with wildcard characters in the input, range, test events excluded by default, cursor paging, organization isolation, in `pkg/services/changeevents/store/timeline_test.go`
- [X] T059 [P] [US2] HTTP contract tests for `GET /timeline`, `GET /events/{uid}` and `GET /links/resolve`: parameters and limits of contracts/timeline-api.md, `403` without `annotations:read` with no events and no counts, `404` across organizations, and no raw body, `providerMessage`, secret or ingest address in the timeline response, in `pkg/services/changeevents/api/timeline_test.go`
- [X] T060 [P] [US2] Tests for the reserved-tag helper and the annotation API guards: `400` on create or update with `change` or a `change_*` key, `403` on update, patch or delete of a marker, and unchanged behaviour with the toggle off (FR-025, FR-066), in `pkg/services/annotations/reserved_tags_test.go` and `pkg/api/annotations_test.go`
- [X] T061 [P] [US2] Test that the new annotation API applies the same reserved-tag rule in `pkg/registry/apps/annotation/k8s_adapter_test.go`
- [X] T062 [P] [US2] Test that public dashboard annotation queries skip type `changes` and drop results tagged `change` (FR-032) in `pkg/services/publicdashboards/internal/service/query_test.go`
- [X] T063 [P] [US2] Tests for linking: adding a link needs edit permission on the dashboard or folder (`403` `changeevents.link-forbidden`), and `links/resolve` is true for a dashboard in a linked folder, in `pkg/services/changeevents/service/links_test.go`
- [X] T064 [P] [US2] Jest tests for the Changes annotation in the built-in Grafana data source (calls the timeline API with the interpolated `service` variable, builds escaped tooltip text) in `public/app/plugins/datasource/grafana/datasource.test.ts` and `public/app/features/change-events/annotation/tooltipText.test.ts`
- [X] T065 [P] [US2] React Testing Library tests for the Changes drawer (filters by current service and environment, free-text filter, plain-text rendering, empty and error states) in `public/app/features/change-events/components/ChangesDrawer.test.tsx`
- [X] T066 [P] [US2] Jest tests for default-on logic (only for a new dashboard that has a `service` variable, only on first save) and linked-dashboard logic (applied at load, not persisted, skipped when the dashboard has its own saved Changes annotation) in `public/app/features/change-events/annotation/defaultChangesAnnotation.test.ts` and `public/app/features/change-events/annotation/linkedDashboards.test.ts`

### Implementation for User Story 2 — Backend

- [X] T067 [US2] Implement the timeline query (filters, free text over message, service, deployment identifier and source name with parameterised SQL, cursor, limits) on the `(org_id, time)` and `(org_id, service, time)` indexes in `pkg/services/changeevents/store/timeline.go`
- [X] T068 [US2] Implement `GET /api/change-events/timeline` and `GET /api/change-events/events/{uid}` (base event shape) requiring `annotations:read` with the organization annotation scope, per contracts/timeline-api.md, in `pkg/services/changeevents/api/timeline.go` and register them in `pkg/services/changeevents/api/api.go` (depends on T067)
- [X] T069 [P] [US2] Add the reserved-tag helper (`change` and keys starting `change_`, active only with the toggle on) and a "is this annotation a change marker" check in `pkg/services/annotations/reserved_tags.go`
- [X] T070 [US2] Call the helper from `PostAnnotation`, `UpdateAnnotation`, `PatchAnnotation` and `PostGraphiteAnnotation`, and refuse update, patch and delete of marker annotations, in `pkg/api/annotations.go` (research R4) (depends on T069). **Review**: dashboards squad
- [X] T071 [US2] Apply the same rule in the validation of `pkg/registry/apps/annotation/k8s_adapter.go` (depends on T069). **Review**: dashboards squad
- [X] T072 [P] [US2] Skip annotation queries of type `changes` and drop results tagged `change` in `FindAnnotations` in `pkg/services/publicdashboards/internal/service/query.go` (research R21)
- [X] T073 [US2] Add the `change_source_link` table and indexes to `pkg/services/sqlstore/migrations/changeevents_mig.go` (data-model.md `change_source_link.id`, `change_source_link.source_id`, `change_source_link.org_id`, `change_source_link.kind`, `change_source_link.resource_uid`) and its queries (replace links of a source, resolve by dashboard UID and parent folder UIDs) in `pkg/services/changeevents/store/links.go`
- [X] T074 [US2] Accept `links` on source create and update in `pkg/services/changeevents/service/sources.go`, checking that the caller can edit each dashboard or folder being added (FR-007; data-model.md `change_source_link.kind`), and add `GET /api/change-events/links/resolve` in `pkg/services/changeevents/api/timeline.go` (depends on T073)

### Implementation for User Story 2 — Frontend (separate pull request)

- [X] T075 [US2] Add `getTimeline`, `getEvent` and `resolveLinks` endpoints to `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T076 [P] [US2] Implement the marker tooltip text builder (summary line, HTML-escaped because annotation tooltips render sanitised HTML, research R20) in `public/app/features/change-events/annotation/tooltipText.ts`
- [X] T077 [US2] Add `GrafanaAnnotationType.Changes` in `public/app/plugins/datasource/grafana/types.ts`, query the timeline API with the interpolated `service` (and `env`, if present) variable in `public/app/plugins/datasource/grafana/datasource.ts`, and offer the type (toggle-gated) in `public/app/plugins/datasource/grafana/components/AnnotationQueryEditor.tsx` (depends on T075, T076)
- [X] T078 [US2] Implement default-on (add an enabled Changes annotation when a new dashboard with a `service` variable is first saved) in `public/app/features/change-events/annotation/defaultChangesAnnotation.ts` and call it from the first-save path in `public/app/features/dashboard-scene/saving/`
- [X] T079 [US2] Implement the load-time Changes layer for linked dashboards (from `links/resolve`, not persisted, skipped when a saved Changes annotation exists, never on public dashboards, left out when a snapshot is built) in `public/app/features/change-events/annotation/linkedDashboards.ts` and wire it into the dashboard load path in `public/app/features/dashboard-scene/`
- [X] T080 [P] [US2] Build the shared event list (kind, time, message, labels, source name as text nodes only; links through the helper of T016) in `public/app/features/change-events/components/EventList.tsx`
- [X] T081 [US2] Build the Changes drawer (service and environment taken from the caller, free-text filter, time range) and its toolbar button in `public/app/features/change-events/components/ChangesDrawer.tsx` and `public/app/features/change-events/components/ChangesDrawerButton.tsx` (depends on T075, T080)
- [X] T082 [US2] Show the drawer button next to the time picker in `public/app/features/dashboard-scene/scene/DashboardControls.tsx` (toggle-gated, hidden on public dashboards) and in `public/app/features/explore/ExploreToolbar.tsx` (depends on T081)
- [X] T083 [P] [US2] Add the "Changes in the last 6h" panel for the rule's `service` label, hidden when the rule has none, following `public/app/features/alerting/unified/AGENTS.md`, in `public/app/features/alerting/unified/components/rule-viewer/ChangesPanel.tsx` with a test in `public/app/features/alerting/unified/components/rule-viewer/ChangesPanel.test.tsx`, and render it from `public/app/features/alerting/unified/components/rule-viewer/RuleViewer.tsx`. **Review**: alerting squad
- [X] T084 [P] [US2] Behind `changeEventsExploreGraph`, pass change markers for the visible range as annotation frames to the Explore graph in `public/app/features/explore/Graph/GraphContainer.tsx`

**Checkpoint**: quickstart.md Scenario 2 passes; US1 and US2 together are the P1 increment

---

## Phase 5: User Story 3 - Commit and pull request context on a marker (Priority: P2)

**Goal**: Events show commit title, author, diff size and pull or merge request, fetched only from hosts the source allows. Source readers can view the raw delivery; source managers can copy a credential-free curl command and delete events.

**Independent Test**: quickstart.md Scenario 3. An event with a commit on an allowed host shows enrichment; one naming another host causes no outgoing request and shows "host not allowed".

### Tests for User Story 3 ⚠️

- [X] T085 [P] [US3] Host-selection tests: exact host and port match only, request URL built from the entry and never from the delivery, strict repository path and SHA patterns, no match gives `host_not_allowed` and zero requests (SC-005 negative test) in `pkg/services/changeevents/enrich/hosts_test.go`
- [X] T086 [P] [US3] Guarded-client tests with `httptest`: loopback, private, link-local and metadata, CGNAT and IPv6 unique-local addresses blocked at connect time unless listed in `enrichment_private_hosts`; redirects that change scheme, host or port refused; 10-second timeout with `testing/synctest`; 1 MiB response bound; environment proxy ignored; token sent only to the listed host (FR-037 to FR-039) in `pkg/services/changeevents/enrich/client_test.go`
- [X] T087 [P] [US3] Provider tests against `httptest` stubs for GitHub and GitLab: success, each failure category of data-model.md `change_event.enrichment`, provider message truncated to 2 KB, in `pkg/services/changeevents/enrich/github_test.go` and `pkg/services/changeevents/enrich/gitlab_test.go`
- [X] T088 [P] [US3] Cache tests: one fetch for ten events with the same commit through one source (SC-009), no reuse across sources or after a token change (FR-041), 24-hour expiry with `testing/synctest`, in `pkg/services/changeevents/enrich/cache_test.go`
- [X] T089 [P] [US3] HTTP contract tests for `GET /events/{uid}` capabilities and `providerMessage` gating, `GET /events/{uid}/raw` (owning organization and read permission only; `403` from a target organization's copy and for an annotation-only reader), `GET /events/{uid}/curl` (write permission; output contains placeholders and no secret, secret-bearing address or valid signature for each format) and `DELETE /events/{uid}` (SC-007 negative tests) in `pkg/services/changeevents/api/events_test.go`
- [X] T090 [P] [US3] React Testing Library tests for event detail: raw and curl actions shown only per `capabilities`, markup in message, labels and enrichment text displayed literally, non-`http(s)` links not clickable (FR-034), in `public/app/features/change-events/components/EventDetail.test.tsx`

### Implementation for User Story 3 — Backend

- [X] T091 [US3] Add the `change_source_host` table and unique index to `pkg/services/sqlstore/migrations/changeevents_mig.go` (data-model.md `change_source_host.id`, `change_source_host.source_id`, `change_source_host.host`, `change_source_host.port`, `change_source_host.provider`, `change_source_host.allow_insecure_http`) and its queries in `pkg/services/changeevents/store/hosts.go`
- [X] T092 [US3] Accept `enrichment.token` (omit keeps, `null` removes; increments data-model.md `change_source.enrichment_token_rev`; stored in `change_source.enrichment_token`) and `enrichment.hosts` on create and update in `pkg/services/changeevents/service/sources.go`: validate per data-model.md `change_source_host.host`, `change_source_host.port`, `change_source_host.provider`, `change_source_host.allow_insecure_http` and the per-source maximum stated there; add the default `github.com` or `gitlab.com` entry on create for the matching type; expose only `tokenConfigured` and `hosts` in the read shape (depends on T091)
- [X] T093 [P] [US3] Implement allowed-host selection and request-URL construction (`api.github.com`, `<host>/api/v3`, `<host>/api/v4`) with strict, path-escaped repository and SHA handling in `pkg/services/changeevents/enrich/hosts.go` (research R11)
- [X] T094 [P] [US3] Implement the guarded `http.Client` (`net.Dialer.Control` address check with the `enrichment_private_hosts` exception, no proxy, `CheckRedirect`, 10-second timeout, `io.LimitReader`) in `pkg/services/changeevents/enrich/client.go`, using the IP predicate of `apps/provisioning/pkg/repository/url_validator.go` as the reference
- [X] T095 [P] [US3] Implement the GitHub provider (commit title, author, additions, deletions, associated pull request; failure categories) in `pkg/services/changeevents/enrich/github.go`
- [X] T096 [P] [US3] Implement the GitLab provider (commit, stats, associated merge request; failure categories) in `pkg/services/changeevents/enrich/gitlab.go`
- [X] T097 [P] [US3] Implement the result cache on `remotecache` with the key of data-model.md "Derived views" (source ID and token revision in the key), 24-hour TTL and in-process `singleflight` in `pkg/services/changeevents/enrich/cache.go`
- [X] T098 [US3] Implement the enricher in `pkg/services/changeevents/enrich/enricher.go`: first 20 commit references only, status `skipped` with category `disabled` when `enrichment_enabled` is false (no outgoing request, FR-042), write data-model.md `change_event.enrichment` for every organization's copy, count `grafana_changeevents_enrichment_requests_total{provider,outcome}`; call it from `pkg/services/changeevents/processor/processor.go` after the marker is written so it never delays visibility (depends on T093 to T097)
- [X] T099 [US3] Extend `GET /events/{uid}` with `capabilities` and gate `enrichment.commits[].providerMessage` on `viewRawDelivery`; implement `GET /events/{uid}/raw` (body exactly as received from data-model.md `change_delivery.body`, decided by `change_event.source_org_id`; `404` once the source is purged), `GET /events/{uid}/curl` (ordinary ingest address, placeholders only) and `DELETE /events/{uid}` (this organization's copy and its marker) per contracts/timeline-api.md in `pkg/services/changeevents/api/timeline.go`, with the logic in `pkg/services/changeevents/service/events.go`

### Implementation for User Story 3 — Frontend (separate pull request)

- [X] T100 [US3] Add `getRawDelivery`, `getCurlCommand` and `deleteEvent` endpoints to `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T101 [P] [US3] Build the enrichment summary (title, author, `+additions/−deletions`, pull or merge request, failure category label; provider message only when present) in `public/app/features/change-events/components/EnrichmentSummary.tsx`, and add the "+38/−12 · deployed by" part to `public/app/features/change-events/annotation/tooltipText.ts`
- [X] T102 [P] [US3] Build the raw delivery modal (pretty-printed in the client, shown as text) in `public/app/features/change-events/components/RawDeliveryModal.tsx` and the copy button in `public/app/features/change-events/components/CopyAsCurlButton.tsx`
- [X] T103 [US3] Build event detail (message, author, commits, labels, source name, time received, actions per `capabilities`) in `public/app/features/change-events/components/EventDetail.tsx`, open it from `public/app/features/change-events/components/EventList.tsx`, and add a toggle-gated event route in `public/app/routes/routes.tsx` (depends on T100 to T102)
- [X] T104 [US3] Add the enrichment section (token field that is write-only, allowed hosts editor with provider, port and insecure-HTTP opt-in) to `public/app/features/change-events/admin/SourceForm.tsx`

**Checkpoint**: quickstart.md Scenario 3 passes

---

## Phase 6: User Story 4 - Quiet during deploys (Priority: P2)

**Goal**: With the setting on, `deploy.started` opens a silence for the deploying service, `deploy.finished` or `deploy.failed` ends it at once, repeats extend it within a cumulative limit, and the Silences page links back to the event.

**Independent Test**: quickstart.md Scenario 4.

### Tests for User Story 4 ⚠️

- [X] T105 [P] [US4] State-machine tests with `testing/synctest` and a fake silence client for every transition in data-model.md "change_deploy_window" (open, extend capped by the cumulative budget, end by finish or failure from the same source only, no window without `service` label or deployment identifier, test and duplicate deliveries never touch a window, Alertmanager error gives `failed` and the event is still recorded; SC-008 negative tests) in `pkg/services/changeevents/deploywindow/window_test.go`
- [X] T106 [P] [US4] Tests that the silence identity holds only silence read, create and write in one organization, and that matchers are equality matchers on all labels except `change_*` with the comment text of FR-047, in `pkg/services/changeevents/deploywindow/silences_test.go`
- [X] T107 [P] [US4] Reconciler tests with `testing/synctest`: windows end when the source is not active, the setting is off or the silence was ended by hand; expiry at `ends_at`; gauge value, in `pkg/services/changeevents/deploywindow/reconciler_test.go`
- [X] T108 [P] [US4] Service and API tests: window above the maximum rejected with an explanation, turning the setting on needs `alert.silences:create` in the owning organization (`403` `changeevents.silence-permission-required`), defaults on create, and `GET /deploy-windows/by-silence/{silenceId}` including `404` for a hand-made silence, in `pkg/services/changeevents/service/quiet_test.go` and `pkg/services/changeevents/api/timeline_test.go`
- [X] T109 [P] [US4] `TestIntegration*` store tests for the unique `(source_id, org_id, deployment_id)` row and lookups by state and by silence in `pkg/services/changeevents/store/windows_test.go`

### Implementation for User Story 4 — Backend

- [X] T110 [US4] Add the `change_deploy_window` table and indexes to `pkg/services/sqlstore/migrations/changeevents_mig.go` (data-model.md `change_deploy_window.id`, `change_deploy_window.source_id`, `change_deploy_window.org_id`, `change_deploy_window.deployment_id`, `change_deploy_window.silence_id`, `change_deploy_window.opening_event_uid`, `change_deploy_window.first_opened_at`, `change_deploy_window.ends_at`, `change_deploy_window.state`, `change_deploy_window.ended_reason`, `change_deploy_window.last_error`) and its queries in `pkg/services/changeevents/store/windows.go`
- [X] T111 [US4] Expose ngalert's silence service through an accessor on `AlertNG` in `pkg/services/ngalert/ngalert.go` (research R12). **Review**: alerting squad
- [X] T112 [US4] Implement the silence client interface and its adapter over ngalert's silence service, called as an `identity.StaticRequester` limited to one organization and the silence actions, with matcher and comment construction, in `pkg/services/changeevents/deploywindow/silences.go`; wire it in `pkg/services/changeevents/service/service.go` and `pkg/server/wire.go`, then run `make gen-go` (depends on T111)
- [X] T113 [US4] Implement the window state machine (open, extend, end, fail) per data-model.md `change_deploy_window.state`, `change_deploy_window.ends_at`, `change_deploy_window.first_opened_at`, `change_deploy_window.ended_reason`, looking silences up only through the window row, in `pkg/services/changeevents/deploywindow/window.go` (depends on T110, T112)
- [X] T114 [US4] Call the state machine from `pkg/services/changeevents/processor/processor.go` for each committed non-test `change_event` after re-reading the source state (research R6) (depends on T113)
- [X] T115 [US4] Accept `quietDuringDeploys` on create and update in `pkg/services/changeevents/service/sources.go`: validate data-model.md `change_source.quiet_window_seconds`, require `alert.silences:create` in the owning organization to turn it on and record `change_source.quiet_enabled_by`, and end the source's open windows when `change_source.quiet_enabled` is turned off (FR-048)
- [X] T116 [US4] Implement the reconciler (end windows of sources that are not active or have the setting off, mark manually ended silences, expire at `ends_at`, set `grafana_changeevents_deploy_windows_open`) in `pkg/services/changeevents/deploywindow/reconciler.go`, implement `DeployWindowEnder` for use by other stories, and start it from `pkg/services/changeevents/service/service.go`
- [X] T117 [US4] Implement `GET /api/change-events/deploy-windows/by-silence/{silenceId}` per contracts/timeline-api.md in `pkg/services/changeevents/api/timeline.go`, and surface data-model.md `change_deploy_window.last_error` to source readers on the source read shape in `pkg/services/changeevents/api/sources.go`

### Implementation for User Story 4 — Frontend (separate pull request)

- [X] T118 [US4] Add the Quiet during deploys section (switch, window length with the maximum explained, the trust note from the spec's "Other assumptions") to `public/app/features/change-events/admin/SourceForm.tsx`, with a test in `public/app/features/change-events/admin/SourceForm.test.tsx`
- [X] T119 [US4] Add a `getDeployWindowBySilence` endpoint to `public/app/features/change-events/api/changeEventsApi.ts` and render a link to the event in `public/app/features/alerting/unified/components/silences/SilenceViewContent.tsx` when one is returned (toggle-gated), with a test in `public/app/features/alerting/unified/components/silences/SilenceViewPage.test.tsx`. **Review**: alerting squad

**Checkpoint**: quickstart.md Scenario 4 steps 1 to 6 pass (step 7 needs US5's disable)

---

## Phase 7: User Story 5 - Turn a source off, rotate its secret, delete and restore it (Priority: P2)

**Goal**: Disabling or deleting a source stops it from the next delivery on and discards what was waiting; secrets rotate with a 24-hour overlap or immediate revocation; deleted sources can be restored for 30 days and are then purged.

**Independent Test**: quickstart.md Scenario 5.

### Tests for User Story 5 ⚠️

- [X] T120 [P] [US5] `TestIntegration*` store tests for state transitions under the source row lock, deletion of pending deliveries in the same transaction, `name_key` tombstone and name reuse, in `pkg/services/changeevents/store/lifecycle_test.go`
- [X] T121 [P] [US5] Service tests for every transition of the data-model.md "change_source" state diagram, restore returning to the previous state, restore with a taken name (`409` `changeevents.name-taken`), and open windows ended on disable and delete, in `pkg/services/changeevents/service/lifecycle_test.go`
- [X] T122 [P] [US5] Rotation tests with `testing/synctest`: both secrets valid for 24 hours, only the new one afterwards, `revokePrevious` immediate, second rotation ends the oldest (at most two valid), for `signing` and `argocd` targets, in `pkg/services/changeevents/service/rotate_test.go`
- [X] T123 [P] [US5] End-to-end negative tests through the ingest handler and processor: a correctly authenticated delivery to a disabled or deleted source gets `410` and writes nothing; a wrongly authenticated one still gets `401` (state not revealed); a delivery accepted before a disable is never written (SC-003, SC-004) in `pkg/services/changeevents/api/ingest_lifecycle_test.go`
- [X] T124 [P] [US5] Job tests with `testing/synctest`: purge after `deleted_retention_days` removes the source, secrets, hosts, targets, links and windows and keeps events; expired previous secrets are cleared; jobs run under `serverlock`, in `pkg/services/changeevents/jobs/jobs_test.go`
- [X] T125 [P] [US5] HTTP contract tests for `disable`, `enable`, `rotate-secret`, `DELETE` and `restore` routes and for `GET /sources?state=deleted` in `pkg/services/changeevents/api/sources_lifecycle_test.go`

### Implementation for User Story 5 — Backend

- [X] T126 [US5] Implement locked state transitions that also delete the source's pending deliveries, the `name_key` tombstone on delete and `deleted_at` (data-model.md `change_source.state`, `change_source.name_key`, `change_source.deleted_at`) in `pkg/services/changeevents/store/sources.go`
- [X] T127 [US5] Implement disable, enable, delete and restore (optional new name, back to the previous state) in `pkg/services/changeevents/service/lifecycle.go`, calling `DeployWindowEnder` with the matching `ended_reason` when it is wired, and writing audit log lines (depends on T126)
- [X] T128 [US5] Implement secret rotation for `signing` and `argocd` targets with the 24-hour overlap or immediate revocation (data-model.md `change_source.secret_previous`, `change_source.secret_previous_expires_at`, `change_source.argocd_secret_previous`, `change_source.argocd_secret_previous_expires_at`), returning the new value once, in `pkg/services/changeevents/service/rotate.go`
- [X] T129 [US5] Add the `disable`, `enable`, `rotate-secret`, `DELETE` and `restore` routes and the `state` list filter per contracts/sources-api.md to `pkg/services/changeevents/api/sources.go` (depends on T127, T128)
- [X] T130 [P] [US5] Implement the purge job and the expired-previous-secret sweep under `serverlock` in `pkg/services/changeevents/jobs/purge.go` and `pkg/services/changeevents/jobs/secret_expiry.go`, and schedule them from `pkg/services/changeevents/service/service.go`

### Implementation for User Story 5 — Frontend (separate pull request)

- [X] T131 [US5] Add `disableSource`, `enableSource`, `rotateSecret`, `deleteSource`, `restoreSource` and the deleted-state list to `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T132 [P] [US5] Build the rotate dialog (target, "revoke the previous secret now" option, new secret shown once through the secret-once dialog) in `public/app/features/change-events/admin/RotateSecretDialog.tsx` with a test in `public/app/features/change-events/admin/RotateSecretDialog.test.tsx`
- [X] T133 [P] [US5] Build the Recently deleted tab with restore and the rename prompt on a name conflict in `public/app/features/change-events/admin/RecentlyDeletedTab.tsx` with a test in `public/app/features/change-events/admin/RecentlyDeletedTab.test.tsx`
- [X] T134 [US5] Add enable, disable, rotate and delete (with confirmation) actions and the Recently deleted tab to `public/app/features/change-events/admin/SourcesListPage.tsx` and `public/app/features/change-events/admin/EditSourcePage.tsx` (depends on T131 to T133)

**Checkpoint**: quickstart.md Scenario 5 passes, and Scenario 4 step 7 if US4 is in

---

## Phase 8: User Story 6 - One source fed by several tools (Priority: P3)

**Goal**: A manager chooses which delivery formats a source accepts, so GitHub and Argo CD (for example) can feed one source, each authenticated by its own rule.

**Independent Test**: quickstart.md Scenario 6.

### Tests for User Story 6 ⚠️

- [X] T135 [P] [US6] Extend recognition and authentication tests for multi-format sources: mixed markers resolve to the first enabled format in order and must pass that format's check; an Argo CD-shaped request to a source without that format, and an Argo CD body on the ordinary address, are `401` (authentication-downgrade negative tests) in `pkg/services/changeevents/ingest/recognise_test.go` and `pkg/services/changeevents/api/ingest_test.go`
- [X] T136 [P] [US6] Service tests for editing formats: empty set rejected, enabling `argocd` generates the address secret and returns `argocdIngestUrl` once, disabling it clears both Argo CD secrets, in `pkg/services/changeevents/service/formats_test.go`

### Implementation for User Story 6

- [X] T137 [US6] Accept `formats` on update in `pkg/services/changeevents/service/sources.go` per the validation rules of data-model.md `change_source.formats` (including generation and clearing of `change_source.argocd_secret_current` and `change_source.argocd_secret_previous`), return `secrets.argocdIngestUrl` once from `PUT /sources/{uid}` in `pkg/services/changeevents/api/sources.go`, and audit the change
- [X] T138 [US6] (Frontend, separate pull request) Add the accepted-formats selection to `public/app/features/change-events/admin/SourceForm.tsx`, show the Argo CD ingest address once after it is generated or rotated through `public/app/features/change-events/admin/SecretOnceDialog.tsx`, and show per-format instructions in `public/app/features/change-events/admin/SetupInstructions.tsx`, with a test in `public/app/features/change-events/admin/SourceForm.test.tsx`

**Checkpoint**: quickstart.md Scenario 6 passes

---

## Phase 9: User Story 7 - One platform team, many organizations (Priority: P3)

**Goal**: A source can also post to other organizations, but only ones where the person adding them may manage change sources; target administrators can see and stop incoming sources; fan-out survives staff changes.

**Independent Test**: quickstart.md Scenario 7.

### Tests for User Story 7 ⚠️

- [X] T139 [P] [US7] Authorisation tests: adding an organization where the caller lacks `changeevents.sources:write` (including Viewer membership), or one that does not exist, rejects the whole request with the same `403` and changes nothing; existing targets can be kept or removed by a manager without rights there but not added; service account tokens cannot add other organizations (SC-006 negative tests) in `pkg/services/changeevents/service/targets_test.go`
- [X] T140 [P] [US7] Tests for the per-target deploy-window flag: needs `alert.silences:create` in the target at the time, a caller without rights can only keep or clear it, in `pkg/services/changeevents/service/targets_test.go`
- [X] T141 [P] [US7] Processor fan-out tests: one event copy and marker per listed organization with the same labels; a target removed (or its organization deleted) while a delivery waits gets nothing and others are unaffected; fan-out works after the configuring user loses their role; windows open only in targets with the flag, in `pkg/services/changeevents/processor/fanout_test.go`
- [X] T142 [P] [US7] HTTP contract tests for `GET /target-orgs`, `GET /incoming-sources` (only the fields of contracts/sources-api.md "Incoming sources") and `DELETE /incoming-sources/{sourceUid}` (ends that source's windows in this organization) in `pkg/services/changeevents/api/targets_test.go`
- [X] T143 [P] [US7] `TestIntegration*` store tests for target rows, the incoming-sources join and removal on organization deletion in `pkg/services/changeevents/store/targets_test.go`

### Implementation for User Story 7 — Backend

- [X] T144 [US7] Add the `change_source_target` table and indexes to `pkg/services/sqlstore/migrations/changeevents_mig.go` (data-model.md `change_source_target.id`, `change_source_target.source_id`, `change_source_target.org_id`, `change_source_target.added_by`, `change_source_target.added_at`, `change_source_target.deploy_windows`, `change_source_target.deploy_windows_enabled_by`) and its queries, including the incoming-sources join of data-model.md "Derived views", in `pkg/services/changeevents/store/targets.go`
- [X] T145 [US7] Implement cross-organization permission evaluation (`authn.Service.ResolveIdentity` for the caller in the other organization, then `accesscontrol.AccessControl`) for `changeevents.sources:write` and `alert.silences:create` in `pkg/services/changeevents/service/crossorg.go` (research R13)
- [X] T146 [US7] Accept `alsoPostTo` on create and update in `pkg/services/changeevents/service/sources.go`: validate per data-model.md `change_source_target.org_id` and the per-source maximum stated there, authorise only added organizations and newly set flags through T145, record `change_source_target.added_by` and `change_source_target.deploy_windows_enabled_by`, reject the whole request before any write on a failure, end windows in removed organizations (FR-048), and audit the change (depends on T144, T145)
- [X] T147 [US7] Extend the write transaction in `pkg/services/changeevents/processor/processor.go` to re-read the target list under the source lock and insert one `change_event` per listed organization, then write each marker with the restricted identity for that organization and, where `change_source_target.deploy_windows` is true, call the window state machine for that organization (depends on T144)
- [X] T148 [US7] Implement `GET /target-orgs`, `GET /incoming-sources` and `DELETE /incoming-sources/{sourceUid}` per contracts/sources-api.md in `pkg/services/changeevents/api/sources.go`, with the logic in `pkg/services/changeevents/service/targets.go`
- [X] T149 [US7] Remove target rows when an organization is deleted, and extend the reconciler in `pkg/services/changeevents/deploywindow/reconciler.go` to end windows whose target row is gone (`target_removed`)

### Implementation for User Story 7 — Frontend (separate pull request)

- [X] T150 [US7] Add `getTargetOrgs`, `getIncomingSources` and `removeIncomingSource` to `public/app/features/change-events/api/changeEventsApi.ts`, and the Also post to picker (only organizations from `target-orgs`; existing targets the user cannot manage shown as keep-or-remove; per-target deploy-window switch) to `public/app/features/change-events/admin/SourceForm.tsx`
- [X] T151 [US7] Build the Incoming tab (name, owning organization, deploy-window flag, stop action with confirmation) in `public/app/features/change-events/admin/IncomingSourcesTab.tsx`, add it to `public/app/features/change-events/admin/SourcesListPage.tsx`, with a test in `public/app/features/change-events/admin/IncomingSourcesTab.test.tsx`

**Checkpoint**: quickstart.md Scenario 7 passes

---

## Phase 10: User Story 8 - Manage sources as configuration (Priority: P3)

**Goal**: Server admins provision sources from files for any organization and set instance limits; provisioned sources are read-only; the API covers the full lifecycle for infrastructure-as-code tooling.

**Independent Test**: quickstart.md Scenario 8.

### Tests for User Story 8 ⚠️

- [X] T152 [P] [US8] Config reader tests with fixtures under `pkg/services/provisioning/changesources/testdata/`: valid file, environment interpolation of secrets, missing required secret, invalid field named with the file and no secret value in the error, `deleteSources`, in `pkg/services/provisioning/changesources/config_reader_test.go`
- [X] T153 [P] [US8] Provisioner tests: create and update in the named organization, `alsoPostTo` must exist but needs no user permission, secrets never generated or written back, in `pkg/services/provisioning/changesources/provisioner_test.go`
- [X] T154 [P] [US8] Service tests: every mutating call on a provisioned source is `403` `changeevents.provisioned`; create and restore beyond `max_sources_per_org` are `403` `changeevents.source-limit-reached`, `0` means unlimited; with `enrichment_enabled = false` no outgoing request is made, in `pkg/services/changeevents/service/limits_test.go`
- [X] T155 [P] [US8] One API test that runs the whole cycle of US8's independent test (list, create, update, rotate, disable, enable, delete, restore) in the caller's organization only, in `pkg/services/changeevents/api/sources_cycle_test.go`

### Implementation for User Story 8

- [X] T156 [P] [US8] Implement the YAML types (with `values` types for environment interpolation) and the config reader for `<provisioning>/change-sources/*.yaml` per contracts/configuration.md, modelled on `pkg/services/provisioning/datasources/`, in `pkg/services/provisioning/changesources/types.go` and `pkg/services/provisioning/changesources/config_reader.go`
- [X] T157 [US8] Implement the provisioner (upsert with `provisioned = true`, data-model.md `change_source.provisioned`, `created_by`/`updated_by` set to `provisioning`; the same validation as the API; `deleteSources`) through a provisioning-only entry point on the source service in `pkg/services/provisioning/changesources/provisioner.go` and `pkg/services/changeevents/service/provisioning.go` (depends on T156)
- [X] T158 [US8] Call the provisioner next to `ProvisionDatasources` (start and reload), only with the toggle on, in `pkg/services/provisioning/provisioning.go`; add `conf/provisioning/change-sources/sample.yaml`
- [X] T159 [US8] Refuse every mutating operation on a provisioned source, and enforce the per-organization source limit on create and restore (data-model.md "change_source" validation, FR-006), in `pkg/services/changeevents/service/sources.go` and `pkg/services/changeevents/service/lifecycle.go`
- [X] T160 [US8] (Frontend, separate pull request) Show provisioned sources as read-only with a "managed by provisioning" notice in `public/app/features/change-events/admin/EditSourcePage.tsx` and `public/app/features/change-events/admin/SourcesListPage.tsx`, and show the limit error from create, with a test in `public/app/features/change-events/admin/SourcesListPage.test.tsx`

**Checkpoint**: quickstart.md Scenario 8 passes; all stories work on their own

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Work that spans stories

- [X] T161 [P] Implement the retention job applying `[annotations.api]` `max_age` and `max_annotations_to_keep` to `change_event` and removing `change_delivery` rows no event refers to (research R17), under `serverlock`, in `pkg/services/changeevents/jobs/retention.go` with `testing/synctest` tests in `pkg/services/changeevents/jobs/retention_test.go`
- [X] T162 [P] Register usage statistics (number of sources by type only, no identifiers or labels) through `usagestats.Service.RegisterMetricsFunc` in `pkg/services/changeevents/service/usagestats.go` with a test
- [X] T163 Review every metric against `contribute/backend/instrumentation.md` (names, single registration, enumerated label values, no source, organization or service label) in `pkg/services/changeevents/metrics.go`
- [X] T164 Check the plan's "Security controls that must each have a negative test" table row by row against the test files under `pkg/services/changeevents/` and add any missing negative test beside the code it covers; add a test that scans every source read, list, error and log output of the API tests for the generated secrets (FR-004) in `pkg/services/changeevents/api/secrets_leak_test.go`
- [X] T165 [P] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`
- [X] T166 [P] Add a Playwright journey (create a source, send a test event, see it in the Changes drawer) with the `changeEvents` toggle enabled in `e2e-playwright/various-suite/change-events.spec.ts`, adding any needed selectors through the `add-e2e-selectors` skill
- [X] T167 [P] Write the feature documentation (sources, tool setup, formats, Quiet during deploys and its trust note, Also post to, known limitation on pre-existing `change` tags from research R4, proxy-log note from research R8, no-proxy limitation for enrichment from research R11) under `docs/sources/administration/change-events/`, following `docs/AGENTS.md`
- [X] T168 [P] Document the HTTP API (ingest, sources, timeline) in `docs/sources/developer-resources/api-reference/http-api/change-events.md`, the `[change_events]` settings in `docs/sources/setup-grafana/configure-grafana/_index.md`, and file provisioning under `docs/sources/administration/provisioning/`, following `docs/AGENTS.md`
- [X] T169 Run the "Automated checks" block of `specs/001-change-events/quickstart.md` (Go tests, integration tests, Jest, `pnpm typecheck`, `pnpm lint`, `make lint-go`, `make gen-feature-toggles gen-go` with no diff) and fix what fails
- [ ] T170 Run quickstart.md Scenarios 1 to 8 by hand against `make run`, then the performance check (SC-002), and record the results in the pull request description
- [ ] T171 Prepare pull requests in the order of research R24, backend and frontend separate, each description listing the **Review** squads of its tasks and the plan's items needing confirmation; show the summary and wait for human approval before any `git push`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: needs Setup; blocks every story
- **US1 (Phase 3)**: needs Foundational
- **US2 to US8 (Phases 4 to 10)**: need Foundational and US1 (sources, ingest and the processor are what produce events)
- **Polish (Phase 11)**: needs the stories being shipped

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 (P1) ─┬─▶ US2 (P1)
                                   ├─▶ US3 (P2)      event detail UI builds on US2's EventList
                                   ├─▶ US4 (P2)
                                   ├─▶ US5 (P2)      ends windows through US4's DeployWindowEnder when present
                                   ├─▶ US6 (P3)      Argo CD secret rotation comes from US5
                                   ├─▶ US7 (P3)      per-target deploy windows need US4
                                   └─▶ US8 (P3)      full-cycle API test (T155) needs US5
```

- **US1**: no dependency on other stories.
- **US2**: needs US1 for data. Backend tasks are independent of US3 to US8.
- **US3**: needs US1. Frontend task T103 opens from US2's event list (T080).
- **US4**: needs US1. Scenario 8 (windows end on disable or delete) is completed by US5's T127 calling `DeployWindowEnder`, and is also covered by the reconciler (T116).
- **US5**: needs US1. Works without US4 (the ender is optional).
- **US6**: needs US1. The `argocd` rotation target is delivered by US5 (T128).
- **US7**: needs US1. Per-target deploy windows (T140, the window call in T147, T149) need US4; the rest does not.
- **US8**: needs US1. T154's enrichment check needs US3; T155 and the restore limit need US5.

### Within Each User Story

- Tests first, failing, then implementation
- Migration and store → service → API handlers → processor integration
- Backend pull request before the frontend pull request of the same story
- Tasks that edit the same file run in order: `changeevents_mig.go` (T006 to T008, T073, T091, T110, T144), `service/sources.go` (T034, T050, T074, T092, T115, T137, T146, T159), `api/sources.go`, `api/timeline.go`, `processor/processor.go` (T049, T098, T114, T147), `SourceForm.tsx`, `changeEventsApi.ts`

### Parallel Opportunities

- Setup: T002 to T005 after or beside T001
- Foundational: T009 to T012, T016, T017 together; T006 to T008 in order; T013 → T014 → T015
- US1: all test tasks T018 to T030 together; T031 to T033 together; T036 to T043 together; T046 and T051 at any time; frontend T053 and T054 together
- After US1: US2, US3, US4, US5 can be staffed in parallel if the shared files listed above are coordinated; US6, US7 and US8 after their noted dependencies
- Polish: T161, T162, T165 to T168 together

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, all in different files:
Task: "T020 Authentication tests per format in pkg/services/changeevents/ingest/auth_test.go"
Task: "T021 Recognition tests in pkg/services/changeevents/ingest/recognise_test.go"
Task: "T022 Mapping tests in pkg/services/changeevents/ingest/formats/formats_test.go"
Task: "T023 Validation and label-merge tests in pkg/services/changeevents/ingest/validate_test.go"
Task: "T024 Rate-limit tests in pkg/services/changeevents/ingest/ratelimit_test.go"

# Ingest building blocks, all in different files:
Task: "T036 Token buckets in pkg/services/changeevents/ingest/ratelimit.go"
Task: "T037 Format recognition in pkg/services/changeevents/ingest/recognise.go"
Task: "T038 Per-format authentication in pkg/services/changeevents/ingest/auth.go"
Task: "T039 Generic mapper in pkg/services/changeevents/ingest/formats/generic.go"
Task: "T040 GitHub mapper in pkg/services/changeevents/ingest/formats/github.go"
Task: "T041 GitLab mapper in pkg/services/changeevents/ingest/formats/gitlab.go"
Task: "T042 Argo CD mapper in pkg/services/changeevents/ingest/formats/argocd.go"
Task: "T043 Validation and label merge in pkg/services/changeevents/ingest/validate.go"
```

## Parallel Example: User Story 3

```bash
Task: "T093 Allowed-host selection in pkg/services/changeevents/enrich/hosts.go"
Task: "T094 Guarded HTTP client in pkg/services/changeevents/enrich/client.go"
Task: "T095 GitHub provider in pkg/services/changeevents/enrich/github.go"
Task: "T096 GitLab provider in pkg/services/changeevents/enrich/gitlab.go"
Task: "T097 Result cache in pkg/services/changeevents/enrich/cache.go"
```

---

## Implementation Strategy

### MVP First

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: US1 → **stop and validate** with quickstart.md Scenario 1 (sources, authenticated ingest, events and markers recorded)
4. Phase 4: US2 → validate with Scenario 2. US1 alone proves the delivery path; US1 + US2 (both P1) is the smallest increment a reader can use, and is the suggested scope of the first preview build

### Incremental Delivery

1. Setup + Foundational → wired and inert behind the toggle
2. US1 → US2 → P1 increment
3. US3 (commit context) → US4 (Quiet during deploys) → US5 (disable, rotate, delete, restore). US5 must be in before the feature is offered publicly (spec, US5 priority note)
4. US6 → US7 → US8
5. Polish, then the quickstart and performance runs

Every step stays behind `changeEvents`, so partial delivery changes nothing for instances with the toggle off.

### Parallel Team Strategy

1. Everyone: Setup and Foundational
2. Backend pair on US1 backend; a frontend developer starts US1 frontend against the contracts
3. After US1: one developer each on US2 backend, US3 enrichment (`enrich/` is self-contained), US4 deploy windows (`deploywindow/` is self-contained) and US5 lifecycle; agree an order for the shared files listed under "Within Each User Story"

---

## Notes

- [P] means different files and no dependency on an unfinished task
- data-model.md is the source of every field constraint; where a task cites `entity.field` the definition there applies unchanged unless the task states an addition
- Comments in code explain why only, and contain no links (`AGENTS.md`)
- All user-facing frontend strings go through `@grafana/i18n`; all delivery and enrichment text is rendered as text nodes
- Commit after each task or logical group; never push without human approval
- Stop at any checkpoint to validate the story on its own
