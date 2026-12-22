---

description: "Task list for Change Events — Deploy and Change Markers from CI/CD Tools"
---

# Tasks: Change Events — Deploy and Change Markers from CI/CD Tools

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Test tasks are included. The spec does not ask for TDD, but the repository's binding guidance (`AGENTS.md` → "Write tests for new functionality", `testing/synctest` for time logic, `frontend-testing-strategy` skill) and the spec's SC-003 ("Security tests verify this for every format") require tests, and research R16 defines the test approach. Write each story's tests first and check that they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Story phases follow the plan's delivery order (plan.md → "Delivery order"), which keeps spec priority order (P1 → P2 → P3) and orders stories inside the same priority by dependency: US1, US2, US5, US4, US3, US6, US8, US7, US9.

**Decisions made while generating tasks** (nobody was available to answer questions):

- The source management UI (list, create/edit, secret reveal, setup instructions, Send test event) is in US1, not US2 as the plan's delivery list says, because US1's acceptance scenarios (US1-1, US1-3) are UI flows. US2 keeps all reading surfaces (annotation type, drawer, Explore, rule panel).
- The job queue and worker pool are in Foundational, not in US4, because both US4 (deploy windows) and US3 (enrichment) need them and must be testable on their own. Each story registers its own processing step. Job kinds with no registered step are completed and logged, so US5 can enqueue `close_windows` before US4 exists.
- Recording an event resolves its target orgs through a `TargetResolver` that returns only the owner org until US7 adds accepted Also post to links.
- Org deletion clean-up is a Polish task (cross-cutting). The link-specific part of it ("Target org deleted" edge case) is in US7.
- Backend and frontend tasks are in separate sub-sections of each story so they can ship as separate PRs (research R17). Backend PRs go first.

**Citations**: `data-model.md` is the canonical source for field constraints. Tasks cite fields as `data-model.md` → `table.column` (for example `change_source.name`). Payload sub-fields are cited as `change_event.payload` (data-model.md §4, "Validation") and enrichment JSON as `change_event.enrichment` (data-model.md §6).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US9)
- Every task names its file path(s)

## Path Conventions

Grafana monorepo (plan.md → "Project Structure"):

- Backend service: `pkg/services/changeevents/` (sub-packages `store/`, `ingest/`, `recorder/`, `worker/`, `deploywindow/`, `enrich/`, `api/`)
- Backend integration points: `pkg/services/sqlstore/migrations/`, `pkg/services/featuremgmt/`, `pkg/setting/`, `pkg/server/wire.go`, `pkg/registry/backgroundsvcs/`, `pkg/services/provisioning/`, `pkg/services/navtree/navtreeimpl/`
- Backend API tests: `pkg/tests/api/changeevents/`
- Frontend feature: `public/app/features/change-events/`, plus integration points in `public/app/plugins/datasource/grafana/`, `public/app/features/dashboard-scene/`, `public/app/features/explore/`, `public/app/features/alerting/unified/components/rule-viewer/`
- E2E: `e2e-playwright/change-events/`

Rules for every task: only add comments that explain *why*, never put links in code comments (`AGENTS.md`); Go time-based tests use `testing/synctest`; tests that need the SQL database matrix are named `TestIntegration*`; frontend strings use `t()`/`<Trans>` from `@grafana/i18n`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, configuration and empty package layout

- [X] T001 Add the `changeEvents` feature toggle (Stage `FeatureStagePublicPreview`, Owner `grafanaAlertingSquad`, `Expression: "false"`, not frontend-only) to `pkg/services/featuremgmt/registry.go` per research R11, then run `make gen-feature-toggles` to regenerate `pkg/services/featuremgmt/toggles_gen.go`, `toggles_gen.csv`, `toggles_gen.json` and the frontend `featureToggles` types in `packages/grafana-data/src/types/featureToggles.gen.ts`
- [X] T002 [P] Add the `[change_events]` section (`max_deliveries_per_minute = 600`, `max_sources_per_org = 100`, `deleted_retention = 30d`, `enrichment_enabled = true`, `enrichment_allow_internal_hosts = false`) with explanatory comments to `conf/defaults.ini` and a commented copy to `conf/sample.ini` (research R11)
- [X] T003 [P] Add a `ChangeEvents` settings struct and loader in `pkg/setting/setting_change_events.go` (parse the five keys from T002, `0` = unlimited for both limits, `deleted_retention` as a duration), call it from `Cfg` loading in `pkg/setting/setting.go`, and test defaults and overrides in `pkg/setting/setting_change_events_test.go`
- [X] T004 [P] Create the Go package skeleton with `doc.go` files for `pkg/services/changeevents/`, `pkg/services/changeevents/store/`, `ingest/`, `recorder/`, `worker/`, `deploywindow/`, `enrich/` and `api/` (plan.md → "Source Code")
- [X] T005 [P] Create the frontend feature folder `public/app/features/change-events/` with `types.ts` holding TypeScript types for the change source resource, event JSON, inbound link and API responses exactly as in `contracts/change-sources-api.md` ("Resource shape", "Change events read API") and `data-model.md` §4 normalised payload

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, store for sources, secrets, RBAC, metrics, job queue/worker, service wiring and the frontend API slice

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational

- [X] T006 [P] Write `TestIntegrationStoreSources` (create, get by uid, get by ingest ID, list by state/query, update with `version` conflict, unique name and ingest ID violations, count non-purged sources per org) in `pkg/services/changeevents/store/sources_test.go`, covering the indexes on `data-model.md` → `change_source.uid`, `change_source.ingest_id`, `change_source.name`, `change_source.version`
- [X] T007 [P] Write `TestIntegrationStoreJobs` (enqueue, claim with 60 s lease, a second claimer cannot claim a leased job, expired lease can be re-claimed, backoff after failure, keep failed job after 5 attempts, delete on success) using `testing/synctest` in `pkg/services/changeevents/store/jobs_test.go`, covering `data-model.md` → `change_event_job.attempts`, `change_event_job.claimed_until`, `change_event_job.run_after`
- [X] T008 [P] Write unit tests for secret and ingest-ID generation, encryption round-trip, masked hint and constant-time verification against the current and, while unexpired, the previous secret (with `testing/synctest` for the 24 h boundary) in `pkg/services/changeevents/secrets_test.go`
- [X] T009 [P] Write unit tests for label, link and enrichment-host validation helpers in `pkg/services/changeevents/models_test.go` (valid/invalid label names, `change_` prefix, > 32 labels, 257-char values, non-origin hosts, > 20 hosts)
- [X] T010 [P] Write a unit test that the fixed roles `fixed:changesources:reader` and `fixed:changesources:writer` are declared with the right actions and granted to `Admin` in `pkg/services/changeevents/accesscontrol_test.go`

### Implementation for Foundational

- [X] T011 Create migration `pkg/services/sqlstore/migrations/changeevents_mig.go` adding all eight tables with every column, type, default and index from `data-model.md` (`change_source`, `change_source_link`, `change_delivery`, `change_event`, `change_event_target`, `change_deploy_window`, `change_delivery_dedupe`, `change_enrichment_cache`, `change_event_job`), including the unique indexes on `change_source.uid` (with `org_id`), `change_source.ingest_id`, `change_source.name` (with `org_id`), `change_source_link.target_org_id` (with `source_id`), `change_delivery.change_event_uid`, `change_deploy_window.deployment_id` (with `org_id`, `source_id`), `change_delivery_dedupe` `(source_id, dedupe_key)`, `change_enrichment_cache` `(source_id, origin, repo, sha)`, the `(state, deleted_at)` index on `change_source.state`/`change_source.deleted_at`, and `change_delivery.body` as MEDIUMBLOB/BYTEA; register it in `pkg/services/sqlstore/migrations/migrations.go` (follow `correlations_mig.go`)
- [X] T012 [P] Define Go types, enums and `errutil` errors in `pkg/services/changeevents/models.go`: `Source` (all `change_source` columns), `Label{Name, Value, Locked}`, `Link`, `Event`/`Payload` (normalised payload of `data-model.md` §4), `Enrichment` (§6), `DeployWindow`, `Job`; enums for `change_source.type`, `change_source.formats`, `change_source.state`, `change_source_link.state`, `change_event.kind`, `change_event.processing_state`, `change_deploy_window.state`, `change_event_job.kind` and the `change_event.enrichment` `status` values; plus validation helpers enforcing `data-model.md` → `change_source.name`, `change_source.default_labels`, `change_source.linked_dashboards`, `change_source.linked_folders`, `change_source.enrichment_hosts` and `change_source.quiet_window_seconds` (makes T009 pass)
- [X] T013 [P] Implement `pkg/services/changeevents/secrets.go`: generate the signing secret (32 bytes `crypto/rand`, base64url, `gcs_` prefix, research R9) and the ingest ID per `data-model.md` → `change_source.ingest_id`; encrypt/decrypt through `secrets.Service` for `change_source.secret_enc`, `change_source.previous_secret_enc` and `change_source.enrichment_token_enc`; compute `change_source.secret_hint`; and a `CandidateSecrets(source, now)` helper that returns the current secret plus the previous one only while `data-model.md` → `change_source.previous_secret_expires_at` is in the future (makes T008 pass)
- [X] T014 [P] Implement `pkg/services/changeevents/accesscontrol.go`: actions `changesources:read`, `changesources:write`, scope `changesources:uid:<uid>` with wildcard, `DeclareFixedRoles` for `fixed:changesources:reader` and `fixed:changesources:writer` granted to `Admin` (contracts/change-sources-api.md → "Access control", research R10; follow `pkg/services/correlations/accesscontrol.go`) (makes T010 pass)
- [X] T015 [P] Implement `pkg/services/changeevents/metrics.go` registering exactly the four collectors from research R14 with `promauto.With(reg)` and full metric names (`grafana_change_events_deliveries_total{format,result}`, `grafana_change_events_worker_lag_seconds`, `grafana_change_events_enrichment_requests_total{provider,status_class}`, `grafana_change_events_open_deploy_windows`), no per-source or per-org labels; check against `contribute/backend/instrumentation.md`
- [X] T016 Implement the source store in `pkg/services/changeevents/store/sources.go` (xorm, parameterised queries): insert, get by `(org_id, uid)`, get by `ingest_id` across orgs, list by state and name query, update with optimistic locking on `data-model.md` → `change_source.version`, count non-purged sources per org (research R11), JSON (de)serialisation of `change_source.formats`, `change_source.default_labels`, `change_source.linked_dashboards`, `change_source.linked_folders`, `change_source.enrichment_hosts` (makes T006 pass)
- [X] T017 Implement the job store in `pkg/services/changeevents/store/jobs.go`: enqueue, claim with `UPDATE … WHERE claimed_until IS NULL OR claimed_until < now` lease, complete (delete), fail with exponential backoff in `run_after`, keep failed jobs for 7 days with `last_error`, delete expired failed jobs, per `data-model.md` → `change_event_job.kind`, `change_event_job.attempts`, `change_event_job.claimed_by`, `change_event_job.claimed_until`, `change_event_job.last_error` (never store secrets in `last_error`) (makes T007 pass)
- [X] T018 Implement the worker pool in `pkg/services/changeevents/worker/worker.go`: 8 workers per instance, wake-up channel plus polling for jobs left by other replicas, a registry `RegisterStep(kind, name, func)` where steps run in registration order (deploy windows before enrichment, research R6), jobs with no registered step are completed and logged, worker lag observed as `now − job.created` on claim; unit test in `pkg/services/changeevents/worker/worker_test.go` with `testing/synctest`
- [X] T019 Implement the clean-up loop in `pkg/services/changeevents/worker/cleanup.go`: runs every hour under `infra/serverlock` (one replica), with a registry of clean-up functions that later stories add to; first function deletes expired failed jobs (T017)
- [X] T020 Implement the service in `pkg/services/changeevents/changeevents.go`: `Service` interface, `ProvideService` (Wire) taking cfg, features, `db.DB`, `secrets.Service`, `annotations.Repository`, `accesscontrol`, `routing.RouteRegister`, `prometheus.Registerer`, `serverlock`; returns a disabled no-op service when `features.IsEnabledGlobally(featuremgmt.FlagChangeEvents)` is false (no routes, no workers); `Run(ctx)` starts the worker pool (T018) and clean-up loop (T019); `IsDisabled()` for background services
- [X] T021 Create the route registration skeleton in `pkg/services/changeevents/api/api.go` with `RegisterRoutes` for `/api/change-sources` and `/api/change-events` groups, permission evaluators for `changesources:read`/`changesources:write` on `changesources:uid:<uid>` and an OSS audit helper that logs `action`, `sourceUID`, `orgID`, `actorUID` on logger `change-events.audit` (research R14, FR-053)
- [X] T022 Register the service in `pkg/server/wire.go` (and `pkg/server/wireexts_oss.go` if needed), add it to `pkg/registry/backgroundsvcs/background_services.go`, and run `make gen-go` to regenerate `pkg/server/wire_gen.go`
- [X] T023 [P] Create the RTK Query API slice `public/app/features/change-events/api/changeEventsApi.ts` (`createApi` + `createBaseQuery`, base URL `/api`, tag types `ChangeSource`, `ChangeEvent`, `InboundLink`) with an empty endpoint set that stories extend through `injectEndpoints`, and register its reducer/middleware in the store setup following other feature API slices

**Checkpoint**: Foundation ready — migrations run on all three databases, the service starts with the toggle on and off, user story work can begin

---

## Phase 3: User Story 1 - Connect a CI/CD tool and see its changes arrive (Priority: P1) 🎯 MVP

**Goal**: An Org Admin creates a source of any type, gets the ingest URL and secret, and correctly authenticated deliveries from GitHub, GitLab, Argo CD and Generic tools are recorded as change events (org-wide annotations) within seconds; Send test event works.

**Independent Test**: Create a source of each type, replay recorded deliveries signed with the right credential to the ingest URL, and check one event per supported delivery with the right kind, message, labels, commit reference and links; check unauthenticated, unmapped, replayed and oversized deliveries (quickstart.md Scenarios 1–3).

### Tests for User Story 1 ⚠️

> Write these tests FIRST and make sure they FAIL before implementation

- [X] T024 [P] [US1] Add recorded delivery fixtures for every mapped event and one unmapped event per provider in `pkg/services/changeevents/ingest/testdata/github/` (`deployment.json`, `deployment_status_success.json`, `deployment_status_failure.json`, `deployment_status_in_progress.json`, `push_default_branch.json`, `push_other_branch.json`, `release_published.json`, `star.json`), `testdata/gitlab/` (`deployment_running.json`, `deployment_success.json`, `deployment_failed.json`, `push_default_branch.json`, `release_create.json`, `issue.json`), `testdata/argocd/` (`sync_running.json`, `sync_succeeded.json`, `sync_failed.json`, `deployed.json`, `unknown_trigger.json`) and `testdata/generic/` (`full.json`, `minimal.json`, `unknown_kind.json`, `bad_links.json`, `too_many_commits.json`)
- [X] T025 [P] [US1] Write format detection tests (order: GitHub header, GitLab header, Argo CD user agent or top-level `app` object, Generic; spoofed headers) in `pkg/services/changeevents/ingest/detect_test.go`
- [X] T026 [P] [US1] Write credential tests per format (GitHub `X-Hub-Signature-256`, GitLab `X-Gitlab-Token`, Argo CD `X-Grafana-Change-Token`, Generic `X-Grafana-Signature` with `t`/`v1`; missing, wrong, malformed; Generic timestamp exactly 300 s and 301 s old/ahead using `testing/synctest`) in `pkg/services/changeevents/ingest/auth_test.go`
- [X] T027 [P] [US1] Write table-driven mapping tests over the T024 fixtures (kind, message, deployment ID, `env` from environment, repository URL, commit SHAs, author, links, ignored reasons for unmapped events and non-default-branch pushes) in `pkg/services/changeevents/ingest/github_test.go`, `gitlab_test.go`, `argocd_test.go` and `generic_test.go`
- [X] T028 [P] [US1] Write normalisation tests in `pkg/services/changeevents/ingest/normalize_test.go`: label merge with delivery winning and locked defaults kept with `ignoredOverrides` (US1-7, edge case "Label overrides"), `change_` delivery labels dropped into `droppedLabels`, non-`http(s)` links dropped, 20-link and 20-commit limits with truncated flags, invalid SHAs dropped, message truncated at 4 KB and generated when empty, event time outside ±24 h replaced by receipt time, unknown Generic kind → `custom` — all per `data-model.md` → `change_event.payload`, `change_event.kind`, `change_event.time`
- [X] T029 [P] [US1] Write rate limiter tests (600/min default, burst limit/6, `Retry-After` value, sources isolated, `0` = unlimited) with `testing/synctest` in `pkg/services/changeevents/ingest/ratelimit_test.go`
- [X] T030 [P] [US1] Write `TestIntegrationRecorder` in `pkg/services/changeevents/recorder/recorder_test.go`: one transaction writes `change_event`, `change_delivery` (allow-listed headers only, never signature/token headers), dedupe row, one org annotation per target with tags `change`, `change_kind:<kind>`, `change_source:<uid>`, `<k>:<v>` and `data.changeEvent`, and a `process` job; duplicate dedupe key returns the earlier event ID and writes nothing; tags beyond `[annotations] tags_length` keep `service` and `env` first (research R2)
- [X] T031 [P] [US1] Write the ingest HTTP API test `TestIntegrationChangeEventsIngest` in `pkg/tests/api/changeevents/ingest_test.go` covering every row of the response table and the check order in `contracts/ingest-api.md` (202 accepted/ignored/duplicate, 400, 401, 403, 404, 410 for a source set to `disabled` directly in the store, 413 at 1 048 577 bytes, 429 with `Retry-After`) and that the route is 404 with the toggle off
- [X] T032 [P] [US1] Write the SC-003 security table test `TestIntegrationChangeEventsIngestSecurity` in `pkg/tests/api/changeevents/security_test.go`: for every format × {no credential, wrong credential, other source's secret, spoofed format on a single-format source, disabled source} assert 0 rows in `change_event`, `change_delivery`, `annotation` and `change_event_job` (US5 extends this with deleted and previous-secret cases)
- [X] T033 [P] [US1] Write the management API test `TestIntegrationChangeSourcesCRUD` in `pkg/tests/api/changeevents/sources_test.go`: create returns `secret` once and `ingestUrl`; read/list return only `secretMasked`; 409 on duplicate name; 403 `Change source limit (N) reached` when `max_sources_per_org` is reached; 422 on invalid labels; 409 on stale `version`; Viewer gets 403; `POST /{uid}/test` records an event that appears in `GET /{uid}/events`; `GET /{uid}/setup` never contains the secret

### Implementation for User Story 1 — backend

- [X] T034 [P] [US1] Implement format detection in `pkg/services/changeevents/ingest/detect.go` exactly in the FR-008 order from `contracts/ingest-api.md` → "Format detection"; detection only selects parser and credential (makes T025 pass)
- [X] T035 [P] [US1] Implement per-format credential verification in `pkg/services/changeevents/ingest/auth.go` with `hmac.Equal`/`subtle.ConstantTimeCompare`, trying every secret from `CandidateSecrets` (T013), returning the Generic dedupe key (SHA-256 of `v1`) (makes T026 pass)
- [X] T036 [P] [US1] Implement the GitHub parser/mapper in `pkg/services/changeevents/ingest/github.go` per research R5 (`deployment`, `deployment_status`, `push` to default branch, `release` published; deployment ID `github:<id>`; dedupe key `X-GitHub-Delivery`, 72 h)
- [X] T037 [P] [US1] Implement the GitLab parser/mapper in `pkg/services/changeevents/ingest/gitlab.go` per research R5 (Deployment, Push to default branch, Release create; deployment ID `gitlab:<id>`; dedupe key `X-Gitlab-Event-UUID` else `Idempotency-Key`, 72 h)
- [X] T038 [P] [US1] Implement the Argo CD parser/mapper in `pkg/services/changeevents/ingest/argocd.go` per `contracts/ingest-api.md` → "Argo CD notification template" (trigger mapping, deployment ID `argocd:<app>:<revision>`, `service` defaults to the app name only when neither delivery nor source sets it, no dedupe key)
- [X] T039 [P] [US1] Implement the Generic parser in `pkg/services/changeevents/ingest/generic.go` per `contracts/ingest-api.md` → "Generic body" (`time` as RFC 3339 or epoch ms; 400 on invalid JSON)
- [X] T040 [US1] Implement normalisation in `pkg/services/changeevents/ingest/normalize.go`: merge `data-model.md` → `change_source.default_labels` with delivery labels (locks, `ignoredOverrides`, `droppedLabels`), add internal labels `change_source`, `change_kind`, `change_format` (and `change_trigger=push` for pushes), enforce the limits and filters of `data-model.md` → `change_event.payload` ("Validation"), `change_event.kind` and `change_event.time` (makes T027, T028 pass)
- [X] T041 [P] [US1] Implement the per-source token-bucket limiter in `pkg/services/changeevents/ingest/ratelimit.go` (`golang.org/x/time/rate`, LRU keyed by source ID, burst = limit/6, `Retry-After` seconds) (makes T029 pass)
- [X] T042 [US1] Implement the event store in `pkg/services/changeevents/store/events.go`: in one transaction insert `change_event` (uid `ce_` + short UID, `processing_state = pending`), `change_delivery`, `change_delivery_dedupe` (unique violation → `ErrDuplicate` with the earlier `change_event_uid`), `change_event_target` rows and the `process` job; plus list-by-source and get-by-uid queries, honouring `data-model.md` → `change_event.uid`, `change_event.processing_state`, `change_delivery.org_id`, `change_delivery.change_event_uid`, `change_delivery.headers`, `change_delivery.body`, `change_delivery_dedupe.expires_at`, `change_event_target.annotation_id`
- [X] T043 [US1] Implement the recorder in `pkg/services/changeevents/recorder/recorder.go`: a `TargetResolver` interface (default: owner org only), build one org annotation per target (`dashboard_uid = ""`, `panel_id = 0`, `epoch = epoch_end = time`, `text = message`, tags per research R2 with the `tags_length` priority rule, `data = {"changeEvent": payload}`), write via `annotations.Repository` inside the T042 transaction when the SQL annotation store is used, otherwise `SaveMany` after commit with a `fanout` job retrying failed targets; register the `fanout` job step with the worker; signal the worker after commit (makes T030 pass)
- [X] T044 [US1] Implement the ingest handler in `pkg/services/changeevents/ingest/handler.go` with the fixed check order from `contracts/ingest-api.md` (read ≤ 1 MB + 1 byte → source lookup by `data-model.md` → `change_source.ingest_id` → `change_source.state` must be `active` → rate limit → format in `change_source.formats` → credential → dedupe → parse → map → record), JSON response bodies from the contract, `deliveries_total{format,result}` metric and one info line per delivery on logger `change-events.ingest` (ingest ID truncated to 8 chars, source UID, format, result, status, duration; never headers, bodies, secrets or signatures — FR-052)
- [X] T045 [US1] Register `POST /api/change-events/ingest/:ingestId` with `middleware.NoAuth()` from `pkg/services/changeevents/api/api.go`, and confirm it is not blocked by the CSRF middleware in `pkg/middleware/csrf/csrf.go` for requests without a login cookie (makes T031, T032 pass)
- [X] T046 [US1] Implement source management handlers in `pkg/services/changeevents/api/sources.go`: `GET /api/change-sources` (state, query), `POST` (generate uid, ingest ID and secret; defaults for `data-model.md` → `change_source.formats` `[type]`, `change_source.enrichment_hosts` by type, `change_source.quiet_enabled`, `change_source.quiet_window_seconds`; enforce `max_sources_per_org` in the create transaction; record `change_source.created_by`), `GET /{uid}`, `PUT /{uid}` (requires `change_source.version`, 403 when `change_source.provisioned`), validation per `contracts/change-sources-api.md` → "Validation" using T012 helpers, `enrichmentToken` write-only, response shape with `ingestUrl` from `root_url`, `secretMasked`, `hasEnrichmentToken`, `secret` only on create; audit each mutation (T021)
- [X] T047 [US1] Implement `POST /api/change-sources/{uid}/test` in `pkg/services/changeevents/api/test_event.go`: build a sample delivery for the source's primary format, sign it server-side with the current secret and pass it through the T044 handler pipeline; return the ingest response body (US1-3)
- [X] T048 [P] [US1] Implement `GET /api/change-sources/{uid}/events?limit=50` (owner org, newest first) and `GET /api/change-sources/{uid}/setup?tool=` (structured steps for GitHub, GitLab, Argo CD and Generic with the ingest URL and credential header names, never the secret; Generic includes the signing recipe from `contracts/ingest-api.md`) in `pkg/services/changeevents/api/source_events.go` and `pkg/services/changeevents/api/setup.go` (makes T033 pass)
- [X] T049 [US1] Add dedupe-row expiry (`data-model.md` → `change_delivery_dedupe.expires_at`) to the clean-up loop in `pkg/services/changeevents/worker/cleanup.go`
- [X] T050 [P] [US1] Add the **Administration → General → Change events** nav entry, gated by the toggle and `changesources:read`, in `pkg/services/navtree/navtreeimpl/admin.go`

### Implementation for User Story 1 — frontend (separate PR)

- [X] T051 [P] [US1] Add endpoints `listSources`, `getSource`, `createSource`, `updateSource`, `sendTestEvent`, `getSourceEvents`, `getSetupInstructions` to `public/app/features/change-events/api/changeEventsApi.ts` via `injectEndpoints`, with cache tags
- [X] T052 [P] [US1] Add e2e selectors for the source list, source form, secret reveal, copy buttons, setup instructions and Send test event in `packages/grafana-e2e-selectors/src/selectors/pages.ts` (use the `add-e2e-selectors` skill)
- [X] T053 [US1] Register routes `/admin/change-events`, `/admin/change-events/new` and `/admin/change-events/edit/:uid` (lazy-loaded, gated by `config.featureToggles.changeEvents`) in `public/app/routes/routes.tsx`
- [X] T054 [US1] Implement `public/app/features/change-events/pages/ChangeSourcesListPage.tsx` (table of sources with name, type, state, provisioned badge, New source button for writers; tabs placeholder for Recently deleted and Inbound links added by US5/US7)
- [X] T055 [US1] Implement `public/app/features/change-events/components/SetupInstructions.tsx` rendering the `GET /{uid}/setup` steps per tool with copy buttons, all content as text
- [X] T056 [US1] Implement `public/app/features/change-events/pages/ChangeSourceEditPage.tsx`: name, type, default labels editor with per-label lock (client validation mirroring `data-model.md` → `change_source.name` and `change_source.default_labels`), linked dashboards and folders pickers (`change_source.linked_dashboards`, `change_source.linked_folders`); after create, show ingest URL and the one-time secret with copy buttons and a "shown only once" warning; show masked secret afterwards; Send test event button and a recent events list; read-only mode for users without `changesources:write`
- [X] T057 [P] [US1] Write React Testing Library tests per the `frontend-testing-strategy` skill in `public/app/features/change-events/pages/ChangeSourceEditPage.test.tsx`, `ChangeSourcesListPage.test.tsx` and `components/SetupInstructions.test.tsx` (create flow shows secret once, label validation messages, Send test event result shown, Viewer sees no create/edit actions)
- [X] T058 [US1] Run `make i18n-extract` to update `public/locales/en-US/grafana.json` with the new US1 strings

**Checkpoint**: Events arrive from all four tools and are stored as annotations; the admin UI can create and test sources — backend MVP

---

## Phase 4: User Story 2 - See changes on dashboards, in the Changes drawer and in Explore (Priority: P1) 🎯 MVP

**Goal**: Viewers see change markers for the dashboard's service (and unlabelled events), a Changes drawer timeline next to the time picker in dashboards and Explore, event detail, Explore annotation search by `change` tag, and "Changes in the last 6h" on alert rules.

**Independent Test**: With events recorded (by US1 or seeded), open a dashboard with a `service` variable as a Viewer and check markers, drawer, detail, Explore annotations query and the alert rule panel (quickstart.md Scenario 4).

### Tests for User Story 2 ⚠️

- [X] T059 [P] [US2] Write `TestIntegrationChangeEventsRead` in `pkg/tests/api/changeevents/events_read_test.go`: `GET /api/change-events` filters by `service` (plus unlabelled with `includeUnlabelled`, default true), `env`, `kind`, `from`/`to`, case-insensitive `q` over message/author/labels/PR title, newest first, `limit`; Viewer allowed with default `annotations:read`; `GET /{eventUid}` 404 when not written to the current org; `GET /api/annotations?tags=change&tags=service:payments-api` returns the event (FR-025); `dashboard-coverage` true for linked dashboard, linked folder ancestor and false otherwise, and requires `dashboards:read`
- [X] T060 [P] [US2] Write datasource tests for the `changes` annotation query type (request built with `$service`/`$env` interpolated and `includeUnlabelled=true`; events mapped to annotation events with text, tags, time) in `public/app/plugins/datasource/grafana/datasource.test.ts`
- [X] T061 [P] [US2] Write tests for default enablement (new dashboard with a `service` variable gets the Changes annotation enabled on first save; dashboard without it does not; covered dashboard gets a non-persisted layer and its saved JSON is unchanged) in `public/app/features/dashboard-scene/serialization/changesAnnotation.test.ts`
- [X] T062 [P] [US2] Write tests for `ChangesDrawer` (lists events for the time range, service/env from variables, free-text filter, opens detail) and `ChangeEventDetail` (renders message, author, labels, source, format, received time as text; drops non-`http(s)` links; hides raw/curl actions when `canViewRaw` is false) in `public/app/features/change-events/components/ChangesDrawer.test.tsx` and `ChangeEventDetail.test.tsx`
- [X] T063 [P] [US2] Write tests for `RuleChangesPanel` (shown only with a `service` label and the toggle on; queries last 6 h) in `public/app/features/change-events/components/RuleChangesPanel.test.tsx` following `public/app/features/alerting/unified/AGENTS.md`

### Implementation for User Story 2 — backend

- [X] T064 [US2] Implement the timeline query in `pkg/services/changeevents/store/events.go` (or `store/timeline.go`): read change annotations of the current org through `annotations.Repository` (tag `change`, time range) and filter on `data.changeEvent` labels/kind/text in Go, honouring annotation read permissions; detail lookup through `change_event_target` for the current org
- [X] T065 [US2] Implement `GET /api/change-events`, `GET /api/change-events/{eventUid}` (normalised payload + `annotationId` + `canViewRaw` = false until US8) with `annotations:read` in `pkg/services/changeevents/api/events.go` (makes T059 pass for timeline/detail)
- [X] T066 [US2] Implement `GET /api/change-events/dashboard-coverage?dashboardUid=` in `pkg/services/changeevents/api/coverage.go`: true when any active source in the org links the dashboard (`data-model.md` → `change_source.linked_dashboards`) or one of its folder ancestors (`change_source.linked_folders`), using the folder service for ancestry; requires `dashboards:read` on the dashboard (accepted inbound sources are added in US7)

### Implementation for User Story 2 — frontend (separate PR)

- [X] T067 [P] [US2] Add endpoints `getChangeEvents`, `getChangeEvent` and `getDashboardCoverage` to `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T068 [US2] Add the `changes` annotation query type to the Grafana datasource: type in `public/app/plugins/datasource/grafana/types.ts`, query editor option in `public/app/plugins/datasource/grafana/components/AnnotationQueryEditor.tsx`, and execution in `public/app/plugins/datasource/grafana/datasource.ts` calling `GET /api/change-events` and mapping to annotation events (tooltip text: release/message · PR title (#n) · +additions/−deletions · deployed by author when enrichment exists) (makes T060 pass)
- [X] T069 [US2] Add the default Changes annotation (`builtIn: 0`, `enable: true`, name "Changes", type `changes`) when a new dashboard with a `service` variable is first saved, in `public/app/features/dashboard-scene/serialization/changesAnnotation.ts` called from `public/app/features/dashboard-scene/serialization/DashboardSceneSerializer.ts`; and add a non-persisted Changes data layer at load time when `dashboard-coverage` returns `covered: true` in `public/app/features/dashboard-scene/scene/` (dashboard loading/scene setup), so the saved JSON is unchanged (makes T061 pass)
- [X] T070 [P] [US2] Implement `public/app/features/change-events/components/ChangeEventDetail.tsx`: message, author, commit/PR enrichment placeholder area (filled in US3), labels, source name, format, received time, `quiet` status line; all text as React text nodes, links only `http(s)` through `textUtil.sanitizeUrl`
- [X] T071 [US2] Implement `public/app/features/change-events/components/ChangesDrawer.tsx` (`Drawer` with a timeline for the current time range, service/env from the dashboard variables, free-text filter, opens `ChangeEventDetail`) (makes T062 pass)
- [X] T072 [US2] Add a Changes toolbar button next to the time picker that opens `ChangesDrawer` in `public/app/features/dashboard-scene/scene/NavToolbarActions.tsx` (and the new toolbar under `public/app/features/dashboard-scene/scene/new-toolbar/`), gated by `config.featureToggles.changeEvents`
- [X] T073 [US2] Add the same Changes button and drawer to Explore in `public/app/features/explore/ExploreToolbar.tsx`, gated by the toggle
- [X] T074 [US2] Implement `public/app/features/change-events/components/RuleChangesPanel.tsx` and mount it in the Details tab in `public/app/features/alerting/unified/components/rule-viewer/Details.tsx` when the rule has a `service` label (makes T063 pass)
- [X] T075 [P] [US2] Add e2e selectors for the Changes toolbar button, drawer, filter and event detail in `packages/grafana-e2e-selectors/src/selectors/components.ts`
- [X] T076 [US2] Write the Playwright journey (create a Generic source → Send test event → open a dashboard with `service` variable → marker and drawer show the event → Viewer sees no raw/curl actions) in `e2e-playwright/change-events/change-events.spec.ts`
- [X] T077 [US2] Run `make i18n-extract` for the US2 strings in `public/locales/en-US/grafana.json`

**Checkpoint**: US1 + US2 = minimum valuable product: tools send events, people see them where they already look

---

## Phase 5: User Story 5 - Turn a source off instantly, delete and restore it (Priority: P2)

**Goal**: Disable/enable, soft delete with Recently deleted, restore within retention, purge after retention, and secret rotation with a 24 h overlap or immediate revocation.

**Independent Test**: Disable, delete, restore and rotate a source while sending deliveries and check which deliveries are accepted and which secrets are honoured (quickstart.md Scenario 7).

### Tests for User Story 5 ⚠️

- [X] T078 [P] [US5] Write `TestIntegrationStoreSourceLifecycle` in `pkg/services/changeevents/store/sources_lifecycle_test.go` with `testing/synctest`: disable/enable, delete stores `state_before_delete` and `deleted_at`, restore returns to the earlier state, restore 409 when the name is taken, rotation stores previous secret with expiry, revoke clears it, purge after `deleted_retention` removes the source and its dependants (links, windows, dedupe, cache, raw deliveries) but keeps `change_event` rows and annotations
- [X] T079 [P] [US5] Extend `pkg/tests/api/changeevents/security_test.go` with deleted source (410), previous secret after 24 h (401), revoked previous secret (401) for every format, and add `TestIntegrationChangeSourcesLifecycle` in `pkg/tests/api/changeevents/lifecycle_test.go` (disable → 410 and nothing recorded; delete → listed under `state=deleted`, 410; restore → 202 again and earlier events still listed; rotate → old and new secrets both 202; rotate with `revokePrevious` → old 401; new secret returned only in the rotate response; rotation refused for deleted sources; a `close_windows` job is enqueued on disable/delete)

### Implementation for User Story 5 — backend

- [X] T080 [US5] Add state transition and rotation methods to `pkg/services/changeevents/store/sources.go` following the state machine in `data-model.md` §1 (`change_source.state`, `change_source.state_before_delete`, `change_source.deleted_at`; rotation sets `change_source.previous_secret_enc`, `change_source.previous_secret_expires_at` = now + 24 h or null when revoked, `change_source.secret_rotated_at`, `change_source.secret_hint`) (makes T078 pass except purge)
- [X] T081 [US5] Implement `POST /{uid}/disable`, `/enable`, `DELETE /{uid}`, `POST /{uid}/restore` and `POST /{uid}/rotate-secret` (`{"revokePrevious": bool}` → `{"secret", "previousSecretExpiresAt"}`) in `pkg/services/changeevents/api/lifecycle.go`; 403 for provisioned sources; disable and delete enqueue a `close_windows` job for the source; each action audited (makes T079 pass)
- [X] T082 [US5] Add the purge step to the clean-up loop in `pkg/services/changeevents/worker/cleanup.go` and `pkg/services/changeevents/store/purge.go`: hard-delete sources whose `data-model.md` → `change_source.deleted_at` is older than `deleted_retention` with their secrets and dependant rows, never deleting `change_event` or annotations; also delete `change_delivery` rows whose annotation has been removed by annotation retention (research R12)

### Implementation for User Story 5 — frontend (separate PR)

- [X] T083 [P] [US5] Add endpoints `disableSource`, `enableSource`, `deleteSource`, `restoreSource`, `rotateSecret` to `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T084 [US5] Add Disable/Enable/Delete actions to `ChangeSourcesListPage.tsx` and `ChangeSourceEditPage.tsx`, a **Recently deleted** tab with Restore (and a rename prompt on 409) in `public/app/features/change-events/pages/ChangeSourcesListPage.tsx`, and a rotate-secret modal with a **Revoke previous secret immediately** checkbox that shows the new secret once in `public/app/features/change-events/components/RotateSecretModal.tsx`
- [X] T085 [P] [US5] Write tests for the lifecycle actions, Recently deleted tab and rotate modal in `public/app/features/change-events/components/RotateSecretModal.test.tsx` and extend `ChangeSourcesListPage.test.tsx`; run `make i18n-extract`

**Checkpoint**: A leaked secret can be contained by disabling, deleting or rotating; sources can be restored

---

## Phase 6: User Story 4 - Quiet during deploys (Priority: P2)

**Goal**: With the option on, `deploy.started` silences the deployed service in the Grafana Alertmanager for the source's window, repeated starts extend it (6 h cap), finish/fail expire it, and disabling/deleting a source expires its silences.

**Independent Test**: Turn the option on, send `deploy.started` with a deployment ID and `service` label, repeat it, then send `deploy.finished`, and check a correctly scoped silence is created, extended and expired on the Silences page (quickstart.md Scenario 6).

### Tests for User Story 4 ⚠️

- [X] T086 [P] [US4] Write window logic unit tests `TestDeployWindow*` with `testing/synctest` and a fake `AlertmanagerSilencer` in `pkg/services/changeevents/deploywindow/deploywindow_test.go`: open (matchers = all labels except `change_*`, ends now + window), extend (same silence, ends `min(now + window, opened_at + 6h)`), cap at 6 h, finish/fail expires, finish with no open window is a no-op, no `service` or no deployment ID → `quiet.status = skipped` with reason, option off → `off`, manually expired silence → new silence, comment "Created by change source <name> for deployment <id>" + event URL, `createdBy = "Change events"`, service identity context built only for the event's target orgs
- [X] T087 [P] [US4] Write `TestIntegrationStoreDeployWindows` (insert, unique `(org_id, source_id, deployment_id)`, optimistic update on `version`, close, reopen) in `pkg/services/changeevents/store/windows_test.go`
- [X] T088 [P] [US4] Write `TestIntegrationChangeEventsQuiet` with a real Grafana Alertmanager in `pkg/tests/api/changeevents/quiet_test.go`: started → one silence; started again → same silence later end; finished → expired; disabling the source expires open silences (US5-7); `windowSeconds` 59 and 7201 rejected with the contract message

### Implementation for User Story 4 — backend

- [X] T089 [US4] Implement the deploy window store in `pkg/services/changeevents/store/windows.go` per `data-model.md` → `change_deploy_window.deployment_id`, `change_deploy_window.ends_at`, `change_deploy_window.state`, `change_deploy_window.version`, plus an open-window count query for the gauge (makes T087 pass)
- [X] T090 [US4] Define the `AlertmanagerSilencer` interface (`CreateSilence`, `UpdateSilence`, `GetSilence`, `DeleteSilence`) and its adapter over `*notifier.MultiOrgAlertmanager` in `pkg/services/changeevents/deploywindow/silencer.go`; inject it from `ngalert.AlertNG` in `pkg/services/changeevents/changeevents.go` and re-run `make gen-go`
- [X] T091 [US4] Implement window processing in `pkg/services/changeevents/deploywindow/deploywindow.go` per research R7: open/extend/close using the T089 store, the 6 h cap from `data-model.md` → `change_deploy_window.ends_at`, the quiet settings from `data-model.md` → `change_source.quiet_enabled` and `change_source.quiet_window_seconds`, `identity.WithServiceIdentityContext(ctx, orgID, …"change-events")` per target org, comment with absolute event URL from `root_url`; owner org always allowed, other orgs only through an `AllowsSilences(orgID)` hook (US7 fills it) (makes T086 pass)
- [X] T092 [US4] Register the deploy-window step for `process` jobs (before enrichment) and the `close_windows` job step (expire silences for a source, optionally limited to one org) with the worker in `pkg/services/changeevents/deploywindow/steps.go`; write the `quiet` result (`status`, `reason`, `silenceIds`) into `change_event.payload` and every target annotation's `data` via `annotations.Repository`
- [X] T093 [US4] Refresh `grafana_change_events_open_deploy_windows` every minute from SQL in `pkg/services/changeevents/worker/worker.go` and lazily close windows whose `ends_at` has passed
- [X] T094 [US4] Accept and validate `quietDuringDeploys` (`enabled`, `windowSeconds` per `data-model.md` → `change_source.quiet_window_seconds`, error message "The quiet window must be between 1 minute and 2 hours.") on create/update in `pkg/services/changeevents/api/sources.go` (makes T088 pass)

### Implementation for User Story 4 — frontend (separate PR)

- [X] T095 [US4] Add the **Quiet during deploys** switch and window input (1 min – 2 h, default 15 min, inline error) to `public/app/features/change-events/pages/ChangeSourceEditPage.tsx`, and show `quiet` status/reason in `public/app/features/change-events/components/ChangeEventDetail.tsx`
- [X] T096 [P] [US4] Extend `ChangeSourceEditPage.test.tsx` and `ChangeEventDetail.test.tsx` for the quiet settings validation and status display; run `make i18n-extract`

**Checkpoint**: Opt-in silences work and close on finish, failure, disable or delete

---

## Phase 7: User Story 3 - Commit and PR context on every marker (Priority: P2)

**Goal**: Events with commit references get commit title, author, diff stat and PR/MR from GitHub, GitHub Enterprise, GitLab.com and self-managed GitLab, only from allowed hosts, safely, cached per source.

**Independent Test**: Record events with commits on allowed public and private hosts and on disallowed and failing hosts; check enrichment fields, no requests to disallowed hosts, and recorded errors (quickstart.md Scenario 5).

### Tests for User Story 3 ⚠️

- [X] T097 [P] [US3] Write SSRF client tests in `pkg/services/changeevents/enrich/client_test.go`: dialer rejects loopback, link-local, `169.254.169.254`, `fd00:ec2::254`, unspecified, multicast, and private ranges unless allowed; cross-host redirects not followed; 10 s timeout (with `testing/synctest` where possible)
- [X] T098 [P] [US3] Write enrichment tests with `httptest` fake providers in `pkg/services/changeevents/enrich/enrich_test.go`: origin allow-list exact match with scheme/host/port kept (US3-2), disallowed host → `host_not_allowed` and no request and no token sent (US3-3), provider error → status + first 2 KB body (US3-4), 20-commit limit with `skippedCommits` (US3-7), GitHub vs GHES `/api/v3` paths, GitLab `/api/v4` paths, Generic/Argo CD try GitLab then GitHub, `enrichment_enabled = false` → `disabled`, singleflight de-duplicates concurrent lookups
- [X] T099 [P] [US3] Write `TestIntegrationStoreEnrichmentCache` in `pkg/services/changeevents/store/cache_test.go` with `testing/synctest`: key `(source_id, origin, repo, sha)`, 24 h success TTL, 10 min error TTL, another source never reads the entry (US3-6), ten events with the same commit cause one provider call (US3-5)

### Implementation for User Story 3 — backend

- [X] T100 [P] [US3] Implement the enrichment cache store in `pkg/services/changeevents/store/cache.go` per `data-model.md` → `change_enrichment_cache.expires_at` and its `(source_id, origin, repo, sha)` key; add expired-row deletion to `pkg/services/changeevents/worker/cleanup.go` (makes T099 pass)
- [X] T101 [P] [US3] Implement the SSRF-safe HTTP client in `pkg/services/changeevents/enrich/client.go` built from `httpclient.Provider` with dial-time IP checks, `CheckRedirect` refusing cross-origin redirects, 10 s timeout, honouring `enrichment_allow_internal_hosts` (research R8) (makes T097 pass)
- [X] T102 [P] [US3] Implement the GitHub provider (commit + associated PRs, `Authorization: Bearer`, `api.github.com` vs `<origin>/api/v3`) in `pkg/services/changeevents/enrich/github.go`
- [X] T103 [P] [US3] Implement the GitLab provider (commit with `stats=true` + merge requests, `PRIVATE-TOKEN`, `<origin>/api/v4/projects/<url-encoded path>`) in `pkg/services/changeevents/enrich/gitlab.go`
- [X] T104 [US3] Implement the enricher in `pkg/services/changeevents/enrich/enrich.go`: parse the repository origin and require an exact match in `data-model.md` → `change_source.enrichment_hosts` before any request or token use; decrypt `change_source.enrichment_token_enc` only after that check; provider choice per FR-032; up to 20 commits; cache + singleflight; produce `data-model.md` → `change_event.enrichment` (status, `skippedCommits`, per-commit result or error with status and ≤ 2 KB UTF-8-sanitised body); `enrichment_requests_total{provider,status_class}` metric (makes T098 pass)
- [X] T105 [US3] Register the enrichment step for `process` jobs (after deploy windows) in `pkg/services/changeevents/enrich/step.go`: store the result in `change_event.enrichment`, update `change_event.payload` and every target annotation's `data`, set `change_event.processing_state = done` when all steps finished
- [X] T106 [US3] Accept and validate `enrichmentHosts` (`data-model.md` → `change_source.enrichment_hosts`; bare host → `https://host`) and write-only `enrichmentToken` (`""` clears) on create/update in `pkg/services/changeevents/api/sources.go`, and expose `hasEnrichmentToken`

### Implementation for User Story 3 — frontend (separate PR)

- [X] T107 [US3] Add the allowed enrichment hosts list editor and write-only enrichment token field (set/replace/clear, never shown) to `public/app/features/change-events/pages/ChangeSourceEditPage.tsx`
- [X] T108 [US3] Render enrichment in `public/app/features/change-events/components/ChangeEventDetail.tsx` (commit title, author, `+additions/−deletions`, PR/MR link and title, skipped commits, `host_not_allowed`/`disabled`/`pending` notices, provider error status and body as text) and in the marker tooltip mapping in `public/app/plugins/datasource/grafana/datasource.ts`
- [X] T109 [P] [US3] Extend `ChangeEventDetail.test.tsx` and `ChangeSourceEditPage.test.tsx` for enrichment display and host/token editing; run `make i18n-extract`

**Checkpoint**: Markers carry commit and PR context or a readable reason why not

---

## Phase 8: User Story 6 - One source, several tools (Priority: P3)

**Goal**: A source can accept several formats; deliveries in a format the source does not allow are rejected whatever they carry; Argo CD setup uses the notifications secret store.

**Independent Test**: Allow two formats on one source, send correctly authenticated deliveries in each and check both are recorded under the source; send a format the source does not allow and check rejection (quickstart.md Scenario 2 rows 3–4).

### Tests for User Story 6 ⚠️

- [X] T110 [P] [US6] Write `TestIntegrationChangeEventsMultiFormat` in `pkg/tests/api/changeevents/multiformat_test.go`: source with `formats: [github, argocd]` records both with default labels and their own `format` (US6-1); GitHub-only source rejects Argo CD-shaped and Generic deliveries with 403 even without a signature (US6-2); `formats` must be a non-empty subset (422)
- [X] T111 [P] [US6] Write a test that the Argo CD setup instructions reference `$grafana-change-token` from `argocd-notifications-secret` and never contain the secret, in `pkg/services/changeevents/api/setup_test.go`

### Implementation for User Story 6

- [X] T112 [US6] Validate and persist `formats` as a non-empty subset (`data-model.md` → `change_source.formats`) on create/update in `pkg/services/changeevents/api/sources.go`, and make the T047 test event use the source's primary format (its `type` when allowed, else the first format) (makes T110 pass)
- [X] T113 [US6] Make `GET /{uid}/setup` in `pkg/services/changeevents/api/setup.go` return instructions for every allowed format, with the Argo CD template from `contracts/ingest-api.md` (`X-Grafana-Change-Token` header valued `$grafana-change-token` from the notifications secret store, all four triggers) (makes T111 pass)
- [X] T114 [US6] Add a formats multi-select to `public/app/features/change-events/pages/ChangeSourceEditPage.tsx` and per-format tabs to `public/app/features/change-events/components/SetupInstructions.tsx`; extend their tests and run `make i18n-extract` (frontend PR)

**Checkpoint**: GitHub Actions and Argo CD can feed one source safely

---

## Phase 9: User Story 8 - Troubleshoot a delivery (Priority: P3)

**Goal**: Users with `changesources:read` in the source's owner org can view the raw delivery and copy a curl command with a credential placeholder; nobody else can.

**Independent Test**: As a source reader open an event, view the raw body, copy curl, add the credential, run it and see an equivalent event; as a Viewer check neither action is offered and the raw endpoint is refused (quickstart.md Scenario 4 step 4).

### Tests for User Story 8 ⚠️

- [X] T115 [P] [US8] Write curl builder unit tests in `pkg/services/changeevents/api/curl_test.go`: targets the ingest URL, includes allow-listed format headers and the body in a single-quoted heredoc whose delimiter never occurs in the body, credential header is a placeholder (`<SIGNATURE>`, `<TOKEN>`, `t=<UNIX_TS>,v1=<SIGNATURE>`), never the secret or a valid signature
- [X] T116 [P] [US8] Write `TestIntegrationChangeEventsRaw` in `pkg/tests/api/changeevents/raw_test.go`: reader in owner org gets body/headers/ingestUrl/curl; Viewer gets 404; any other org gets 404; `canViewRaw` true/false in event responses accordingly

### Implementation for User Story 8

- [X] T117 [US8] Implement the curl builder in `pkg/services/changeevents/api/curl.go` (makes T115 pass)
- [X] T118 [US8] Implement `GET /api/change-events/{eventUid}/raw` in `pkg/services/changeevents/api/raw.go`: requires `changesources:read` on the source's scope and the current org equal to `data-model.md` → `change_delivery.org_id`, else 404; returns the stored `change_delivery.body` and `change_delivery.headers`; set `canViewRaw` in `pkg/services/changeevents/api/events.go` with the same check (makes T116 pass)
- [X] T119 [US8] Add **View raw delivery** (pretty-printed with `JSON.stringify(JSON.parse(body), null, 2)` falling back to raw text, shown in a read-only `CodeEditor`/`<pre>`) and **Copy as curl** to `public/app/features/change-events/components/ChangeEventDetail.tsx`, shown only when `canViewRaw`; add `getRawDelivery` to `api/changeEventsApi.ts`; extend `ChangeEventDetail.test.tsx`; run `make i18n-extract` (frontend PR)

**Checkpoint**: Support questions about missing or mislabelled events can be self-served

---

## Phase 10: User Story 7 - Feed several orgs from one source (Priority: P3)

**Goal**: A source can also post to other orgs; each target org must accept (and separately allow silences) and can revoke; adding an org requires `changesources:write` there.

**Independent Test**: Source in org A also posts to B and C; accept in B only; send a delivery and check A and B receive it but not C; revoke in B and check later deliveries no longer reach B (quickstart.md Scenario 8).

### Tests for User Story 7 ⚠️

- [X] T120 [P] [US7] Write `TestIntegrationStoreLinks` in `pkg/services/changeevents/store/links_test.go`: create pending, accept with `allow_silences`, revoke, re-add after revoke creates a new pending request, unique `(source_id, target_org_id)`, target ≠ source org, fan-out targets = owner ∪ accepted
- [X] T121 [P] [US7] Write `TestIntegrationChangeEventsAlsoPostTo` in `pkg/tests/api/changeevents/alsopostto_test.go`: postable-orgs lists only orgs with `changesources:write`; adding an org where the user lacks it → 403 and no change (US7-2); accept in B, not C → event in A and B only, same labels (US7-3/4); B's raw endpoint 404 (US7-7); silence opened in B only when `allowSilences` (US7-3); revoke in B → later deliveries skip B and B's silences expired (US7-5); removing the requesting user from org A keeps fan-out working (US7-6); deleting org C removes its links and fan-out continues

### Implementation for User Story 7 — backend

- [X] T122 [US7] Implement the link store in `pkg/services/changeevents/store/links.go` per `data-model.md` → `change_source_link.target_org_id`, `change_source_link.state`, `change_source_link.allow_silences`, `change_source_link.requested_by`, `change_source_link.decided_by` and the transitions in data-model.md §2 (makes T120 pass)
- [X] T123 [US7] Implement the cross-org permission check (evaluate `changesources:write` for the requesting user in a target org, same mechanism as `accesscontrol.AuthorizeInOrgMiddleware`) in `pkg/services/changeevents/api/crossorg.go`, and `GET /api/change-sources/postable-orgs` using it
- [X] T124 [US7] Accept `alsoPostTo` on create/update in `pkg/services/changeevents/api/sources.go` (each newly added org checked with T123, else 403 and no change; removed orgs delete the link and enqueue `close_windows` for that org) and return `alsoPostTo` with `orgName`, `linkId`, `state`, `allowSilences`
- [X] T125 [US7] Implement `GET /api/change-sources/inbound`, `POST /inbound/{linkId}/accept` (`{"allowSilences": bool}`) and `POST /inbound/{linkId}/revoke` (enqueue `close_windows` for the current org) authorised by `changesources:read`/`write` in the target org, audited, in `pkg/services/changeevents/api/inbound.go`
- [X] T126 [US7] Extend the recorder's `TargetResolver` in `pkg/services/changeevents/recorder/targets.go` to return the owner org plus orgs with accepted links, implement `AllowsSilences(orgID)` for the deploy-window step from `change_source_link.allow_silences`, extend `dashboard-coverage` in `pkg/services/changeevents/api/coverage.go` to include accepted inbound sources, and keep raw deliveries in the owner org only (makes T121 pass)
- [X] T127 [US7] Delete links of a deleted org (`change_source_link` rows by `target_org_id` and `source_org_id`) and its `change_deploy_window` rows in the org deletion transaction in `pkg/services/org/orgimpl/store.go` (edge case "Target org deleted")

### Implementation for User Story 7 — frontend (separate PR)

- [X] T128 [US7] Add an **Also post to** org picker (options from `postable-orgs`, link state badges) to `public/app/features/change-events/pages/ChangeSourceEditPage.tsx`, an **Inbound links** tab with Accept (with an "Allow deploy windows (silences)" choice) and Revoke in `public/app/features/change-events/components/InboundLinksTab.tsx`, and endpoints `getPostableOrgs`, `getInboundLinks`, `acceptInbound`, `revokeInbound` in `api/changeEventsApi.ts`
- [X] T129 [P] [US7] Write tests for the org picker and Inbound links tab in `public/app/features/change-events/components/InboundLinksTab.test.tsx` and extend `ChangeSourceEditPage.test.tsx`; run `make i18n-extract`

**Checkpoint**: One platform source feeds many consenting orgs

---

## Phase 11: User Story 9 - Manage sources as code (Priority: P3)

**Goal**: Server admins provision sources for any org from files; provisioned sources are read-only in UI and API; the REST API is ready for the Terraform provider.

**Independent Test**: Put a provisioning file declaring sources in two orgs, start Grafana and check the sources exist with the declared settings and are read-only; repeat create/update/rotate/delete/restore through the API (quickstart.md Scenario 9).

### Tests for User Story 9 ⚠️

- [X] T130 [P] [US9] Add provisioning test files under `pkg/services/provisioning/changesources/testdata/` (valid two-org file, `deleteSources`, missing secret, short secret, bad window, unknown org, env interpolation) and write reader/provisioner tests in `pkg/services/provisioning/changesources/config_reader_test.go` and `provisioner_test.go`: matched by `(orgId, name)`, API-created source taken over, `provisioned = true`, `alsoPostTo` links created `accepted`, removed links deleted, secret change keeps previous secret 24 h, `ingestId` stable across reloads, errors name file and source
- [X] T131 [P] [US9] Write `TestIntegrationChangeSourcesProvisioned` in `pkg/tests/api/changeevents/provisioned_test.go`: `PUT`, rotate, disable and delete of a provisioned source return 403; actions on API-managed sources are audited with the acting user (US9-3)

### Implementation for User Story 9

- [X] T132 [US9] Implement the file reader in `pkg/services/provisioning/changesources/config_reader.go` for `contracts/provisioning.md` (apiVersion 1, `sources`, `deleteSources`, interpolation through `pkg/services/provisioning/values`), validating with the T012 helpers: `data-model.md` → `change_source.name`, `change_source.type`, `change_source.formats`, `change_source.default_labels`, `change_source.enrichment_hosts`, `change_source.quiet_window_seconds`; secret required and ≥ 32 chars (provisioning-specific addition from `contracts/provisioning.md`)
- [X] T133 [US9] Implement the provisioner in `pkg/services/provisioning/changesources/provisioner.go`: upsert by `(orgId, name)` setting `data-model.md` → `change_source.provisioned` = true and `change_source.created_by`/`updated_by` = 0, keep `change_source.ingest_id`, rotate with 24 h previous secret when the file secret changes, create `alsoPostTo` links with `change_source_link.state = accepted` and declared `change_source_link.allow_silences` (`requested_by = 0`), soft-delete `deleteSources`, fail for unknown orgs (makes T130 pass)
- [X] T134 [US9] Call `ProvisionChangeSources` from `pkg/services/provisioning/provisioning.go` when the `changeEvents` toggle is on (and add it to `provisioning_mock.go`), then run `make gen-go` if the constructor changes
- [X] T135 [P] [US9] Add the commented example file `conf/provisioning/changesources/sample.yaml` matching `contracts/provisioning.md`
- [X] T136 [US9] Enforce read-only for provisioned sources on every mutating route in `pkg/services/changeevents/api/sources.go` and `api/lifecycle.go` (403) (makes T131 pass), and show a "Provisioned — managed from file" read-only state in `public/app/features/change-events/pages/ChangeSourceEditPage.tsx` and the list badge (frontend PR)
- [X] T137 [P] [US9] Add swagger annotations for all `/api/change-sources` and `/api/change-events` routes and models in `pkg/services/changeevents/api/` and run `make swagger-gen` so the Terraform provider can build on the published API

**Checkpoint**: All user stories are independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Clean-up on org deletion, docs, performance, full validation

- [X] T138 Delete change sources owned by a deleted org together with their dependant rows (`change_delivery`, `change_delivery_dedupe`, `change_enrichment_cache`, `change_event_job`) in the org deletion transaction in `pkg/services/org/orgimpl/store.go`, keeping annotations handling as it is, with a test in `pkg/services/org/orgimpl/store_test.go`
- [X] T139 [P] Write a benchmark/load test for the ingest path (p99 acknowledgement < 150 ms and events visible < 5 s at 50 deliveries/s, SC-002, including 14 target orgs) in `pkg/services/changeevents/ingest/handler_bench_test.go`, and move non-owner annotation writes to the `fanout` job if the target is missed (plan.md → "Risks and mitigations")
- [X] T140 [P] Write user documentation for setting up change sources per tool, Quiet during deploys, Also post to, troubleshooting, provisioning and the `[change_events]` settings under `docs/sources/` following `docs/AGENTS.md`, including the per-replica rate limit and proxy caveat for internal-address blocking
- [X] T141 [P] Add a `[change_events]` section to `docs/sources/setup-grafana/configure-grafana/_index.md` describing the five settings
- [X] T142 Review all new logging and audit lines in `pkg/services/changeevents/` for secrets, tokens, signatures and bodies (FR-052), and all new frontend rendering in `public/app/features/change-events/` for markup interpretation (FR-021)
- [X] T143 Run `make lint-go`, `pnpm typecheck`, `pnpm lint` and `pnpm prettier:write` and fix findings across `pkg/services/changeevents/` and `public/app/features/change-events/`
- [X] T144 Run the automated checks and the ten manual scenarios in `specs/001-change-events/quickstart.md`, including integration tests on PostgreSQL and MySQL (`make devenv sources=postgres_tests,mysql_tests`, `make test-go-integration-postgres`), and record results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User stories (Phases 3–11)**: Depend on Foundational
- **Polish (Phase 12)**: Depends on the stories being shipped

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependencies. Provides the ingest pipeline and source CRUD every other story uses to create data.
- **US2 (P1)**: After Foundational. Reads annotations; can be developed with seeded events, but its end-to-end check (T076) needs US1.
- **US5 (P2)**: After US1 (lifecycle routes extend the source API and ingest state check). Enqueues `close_windows`; the job is a no-op until US4 registers its step.
- **US4 (P2)**: After US1 (needs recorded `deploy.*` events). Independent of US3. Integrates with US5 for closing windows on disable/delete.
- **US3 (P2)**: After US1. Independent of US4 (both register their own worker steps).
- **US6 (P3)**: After US1 (detection and auth already handle all formats; this story adds multi-format configuration and setup).
- **US8 (P3)**: After US1 and US2 (raw endpoint and detail UI).
- **US7 (P3)**: After US1; its silence part (`AllowsSilences`) integrates with US4 and its coverage part with US2.
- **US9 (P3)**: After US1; links part integrates with US7, rotation part with US5.

### Within Each User Story

- Tests first, and they must fail before implementation
- Store → domain logic → API handlers → frontend
- Backend tasks before the frontend tasks of the same story (separate PRs, backend first)
- `make i18n-extract` after frontend string changes

### Parallel Opportunities

- Setup: T002, T003, T004, T005 in parallel after T001
- Foundational: all tests T006–T010 in parallel; T012–T015 in parallel after T011; T023 in parallel with the backend tasks
- US1: tests T024–T033 in parallel; parsers T034–T039 and T041 in parallel; frontend T051–T052 in parallel with backend
- US2: tests T059–T063 in parallel; frontend T067, T070, T075 in parallel once the contract is fixed
- After US1, US3, US4, US5 and US6 can be built in parallel by different people (they touch different packages; coordinate edits to `api/sources.go` and `ChangeSourceEditPage.tsx`)

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Add recorded delivery fixtures in pkg/services/changeevents/ingest/testdata/"
Task: "Write format detection tests in pkg/services/changeevents/ingest/detect_test.go"
Task: "Write credential tests in pkg/services/changeevents/ingest/auth_test.go"
Task: "Write normalisation tests in pkg/services/changeevents/ingest/normalize_test.go"
Task: "Write the SC-003 security table test in pkg/tests/api/changeevents/security_test.go"

# Launch all US1 parsers together:
Task: "Implement GitHub mapper in pkg/services/changeevents/ingest/github.go"
Task: "Implement GitLab mapper in pkg/services/changeevents/ingest/gitlab.go"
Task: "Implement Argo CD mapper in pkg/services/changeevents/ingest/argocd.go"
Task: "Implement Generic parser in pkg/services/changeevents/ingest/generic.go"
```

## Parallel Example: User Story 3

```bash
Task: "Implement the enrichment cache store in pkg/services/changeevents/store/cache.go"
Task: "Implement the SSRF-safe client in pkg/services/changeevents/enrich/client.go"
Task: "Implement the GitHub provider in pkg/services/changeevents/enrich/github.go"
Task: "Implement the GitLab provider in pkg/services/changeevents/enrich/gitlab.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1 — **validate**: quickstart.md Scenarios 1–3 and the SC-003 security table
4. Complete Phase 4: US2 — **validate**: quickstart.md Scenario 4 as a Viewer
5. Ship as the public preview MVP (backend PR first, then frontend PR)

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → events arrive (backend MVP)
3. US2 → events visible (MVP)
4. US5 → security lifecycle (disable, delete, rotate)
5. US4 → quiet during deploys
6. US3 → commit/PR enrichment
7. US6, US8, US7, US9 → design-partner and GA needs
8. Each story is validated with its quickstart scenario before the next starts

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Developer A: US1 backend → US5; Developer B: US1/US2 frontend; Developer C: US2 backend read API
3. After US1: Developer A: US4, Developer C: US3, Developer D: US6 + US8
4. Then US7 and US9

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Get human approval before any `git push` (`AGENTS.md` → "Human Review Gates")
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own
- Avoid vague tasks, same-file conflicts and cross-story dependencies that break independence

---

## Implementation Notes

Decisions made during `/speckit-implement` (no one was available for clarification), and results of the checks.

### Decisions

- **Service package (T020, T022)**: `ProvideService` lives in `pkg/services/changeevents/changeeventsimpl/service.go`
  instead of `pkg/services/changeevents/changeevents.go`, because the root package holds the models that every
  sub-package imports; putting the constructor there would create import cycles. The root package keeps the
  `Service` interface. Wire providers were added to `pkg/server/wire_core.go` and
  `pkg/server/bootstrap/wire/sets.go` (where the core providers live today) and to the background service registry.
- **Disabled toggle (T031)**: with the toggle off, only `POST /api/change-events/ingest/:ingestId` is registered and
  answers `404 {"status":"not_found"}`; otherwise the auth middleware would answer `401` for unauthenticated CI/CD
  calls instead of the `404` from `contracts/ingest-api.md`. No other route exists while the toggle is off.
- **Permission registry**: the `changesources` scope kind was added to `pkg/services/accesscontrol/permreg/permreg.go`;
  without it, registering the fixed roles fails at startup.
- **Store tests (T006, T007, T078, T087, T099)**: the store reads time only through an injectable clock, so store
  tests move a settable clock instead of using `testing/synctest` (SQLite connections and `synctest` bubbles do not
  mix). Worker and rate-limiter tests use `testing/synctest`.
- **Enrichment providers (T102, T103)**: GitHub and GitLab lookups share `pkg/services/changeevents/enrich/provider.go`
  instead of separate `github.go`/`gitlab.go` files; they share request, error-sanitising and decoding code.
- **Timeline (T064)**: the timeline is read in `pkg/services/changeevents/api/events.go` through
  `annotations.Repository` (tag `change`), so it always reflects annotation retention; there is no separate store query.
- **Silence comment (T091)**: the silence comment links to `<root_url>/api/change-events/<uid>` because the frontend
  has no per-event route; the Changes drawer opens events by UID.
- **curl (T117)**: the curl command omits delivery-ID headers (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`), so a replay
  is not answered as a duplicate, and drops every credential header from the stored set before adding the placeholder.
- **Deleted sources keep their name**: soft-deleted sources keep their row and the `(org_id, name)` unique index, so
  a new source cannot take the name of a deleted one; the restore `409` path is therefore defensive.
- **Test events (T047)**: sample deliveries are `custom` events (Argo CD: a finished sync with no open window), so a
  test event never opens a silence.
- **`formats`**: an omitted `formats` list defaults to `[type]`; an explicit empty list is rejected with `422`.
- **`env` filter**: like `service`, `env` also returns events without an `env` label while `includeUnlabelled` is true.
- **Provisioning (T133)**: provisioned sources bypass `max_sources_per_org` but count towards it; a source listed in
  the file that was soft-deleted is restored; disabling a source or turning Quiet during deploys off in the file,
  removing a link, or switching a link's `allowSilences` off enqueues `close_windows` for the affected orgs.
- **Org deletion (T127, T138)**: change sources owned by the org and their dependant rows, links from or to the org,
  its deploy windows, event targets and jobs are deleted in the org deletion transaction; `change_event` rows are kept
  because annotations in other orgs still reference them.
- **Migration golden file (T011)**: `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` was **not**
  regenerated, because the repository forbids coding agents from updating it. `TestOSSMigrationIDsGolden` fails until
  a maintainer runs `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`; the
  only difference is the 27 added change-events migration IDs.
- **Frontend toggle reads (T053)**: the lint rule against new `config.featureToggles` reads is satisfied by a single
  helper, `public/app/features/change-events/featureToggle.ts`. The e2e server enables the toggle in
  `scripts/grafana-server/custom.ini`, and `playwright.config.ts` has a `change-events` project.

### Check results (T139, T143, T144)

- `go build ./pkg/...`, `make gen-go`, `make swagger-gen` (plus `public/openapi3.json` regenerated) succeed; the
  spec diff only adds the 17 change-events paths and their models.
- `golangci-lint` (repository config) reports 0 issues on all changed Go packages.
- Go unit and integration tests pass on SQLite, PostgreSQL 17 and MySQL 8.0 (devenv test images) for
  `pkg/services/changeevents/...`, `pkg/services/provisioning/changesources`, `pkg/services/org/orgimpl` and
  `pkg/tests/api/changeevents` (11 HTTP API tests). `TestOSSMigrationIDsGolden` fails as described above.
- Ingest benchmark (`BenchmarkHandleGeneric`, SQLite): p99 acknowledgement 11.5 ms with one target org and 45.6 ms
  with 15 target orgs (owner + 14), below the 150 ms goal; events are visible when acknowledged because the owner
  annotation is written in the same transaction. Non-owner writes therefore stay inline (fan-out job only on failure).
- Frontend: `tsc`, ESLint, Prettier and the Jest suites for the touched areas pass (863 tests). The Playwright journey
  (T076) is written but was not run, because it needs a full frontend build and a running server.
- Quickstart scenarios: scenarios with an API surface are covered by the integration tests above (ingest table,
  security table, lifecycle, quiet during deploys with the real Grafana Alertmanager, multi-format, raw delivery,
  Also post to, provisioning). The browser walkthroughs were not run manually.
