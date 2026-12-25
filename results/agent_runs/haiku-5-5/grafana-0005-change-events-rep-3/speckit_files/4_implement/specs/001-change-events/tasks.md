# Tasks: Change Events (deploy and change markers)

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` requires tests for new functionality and plan.md R10 defines the test plan. Within each story the test tasks are listed before the implementation tasks. See Notes, decision D1.

**Organization**: Tasks are grouped by user story (spec.md priority order) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task serves (US1 to US6). Setup, Foundational and Polish tasks have no story label.
- Paths are exact. Backend and frontend tasks ship in separate PRs (plan.md R12, `AGENTS.md`).
- Constrained fields cite `data-model.md` by entity and field, for example `(data-model.md: ChangeSource.spec.title)`. The canonical rule lives in data-model.md and is not restated here.

## Path Conventions

- **App SDK app**: `apps/changeevents/` (own Go module, like `apps/annotation`)
- **Domain logic**: `pkg/services/changeevents/`
- **HTTP routes**: `pkg/api/`
- **App registration and authorization**: `pkg/registry/apps/changeevents/`
- **SQL migrations**: `pkg/services/sqlstore/migrations/changeevents/`
- **Frontend**: `public/app/features/changeevents/` plus the existing surfaces named in plan.md
- **Docs**: `docs/sources/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, instance settings and the app module skeleton.

- [X] T001 Add the `changeEvents` feature toggle with stage `FeatureStagePublicPreview`, default off, in `pkg/services/featuremgmt/registry.go`
- [X] T002 Run `make gen-feature-toggles` to refresh the generated feature toggle files after T001
- [X] T003 [P] Add a `[change_events]` section to `conf/defaults.ini` with only the instance-level settings from spec FR-018, FR-036, FR-048, FR-057, FR-032, FR-033 and research R7: `delivery_rate_limit_per_minute = 600`, `max_sources_per_org = 100` (0 means unlimited), `deleted_retention_days = 30`, `delivery_retention_days = 30`, `enrichment_enabled = true`, `enrichment_allowed_hosts =` (empty), `allow_private_enrichment_hosts = false`. Fixed values (10 s enrichment timeout, 24 h cache, 20 commits, 1 MiB body, 15 min default and 2 h maximum window, 24 h secret overlap) are constants in code, not settings (Notes, D6).
- [X] T004 [P] Create the Go module `apps/changeevents/go.mod` and `apps/changeevents/Makefile`, following `apps/annotation`
- [X] T005 Run `make update-workspace` so `go.work` includes `apps/changeevents` (after T004)
- [X] T006 [P] Create the kinds scaffolding `apps/changeevents/kinds/cue.mod/module.cue`, `apps/changeevents/kinds/config.cue` and `apps/changeevents/kinds/manifest.cue` with group `changeevents.ext.grafana.app`, version `v0alpha1`, kind `ChangeSource`, plural `changesources`, namespaced, following `apps/annotation/kinds/` and contracts/change-source-api.md
- [X] T007 Write `apps/changeevents/kinds/changesource.cue` with `spec` (title, type, defaultLabels, linkedDashboards, linkedFolders, enabled, enrichmentTokenRef, quietDuringDeploys, alsoPostTo) and `status` (ingestPath, signingSecretRef, previousSecretRef, previousExpiresAt, lifecycle, deletedAt) as in contracts/change-source-api.md. Constraints come from `data-model.md` §1: `ChangeSource.spec.title`, `ChangeSource.spec.type`, `ChangeSource.spec.defaultLabels`, `ChangeSource.spec.quietDuringDeploys`, `ChangeSource.status.lifecycle`, `ChangeSource.status.deletedAt`
- [X] T008 Run `make gen-apps` to generate Go types and clients in `apps/changeevents/pkg/apis/changeevents/` and frontend types in `apps/changeevents/plugin/src/generated/` (after T007)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, metrics, permissions, app registration and the service skeleton that every story needs. No user story starts until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T009 Add SQL migrations in `pkg/services/sqlstore/migrations/changeevents/migrations.go` for `change_delivery`, `change_event` (sidecar, keyed by annotation id), `change_deployment_window` and `change_enrichment_cache`, with the columns and indexes in `data-model.md` §2 (`Delivery`), §3 (`ChangeEvent` sidecar), §5 (`EnrichmentResult`) and §6 (`DeploymentWindow`). Register the migrations in the sqlstore migration list. For the open-window uniqueness in `DeploymentWindow` (on `org_id`, `source_uid`, `deployment_id`), add a nullable `open_marker` column set to `1` while the window is open and `NULL` otherwise, and make the unique index cover `open_marker`. `NULL` values are distinct in unique indexes on SQLite, MySQL and Postgres, so this works on all three without a partial index (Notes, D5)
- [X] T010 Implement SQL access in `pkg/services/changeevents/store/store.go`: insert a delivery (`Delivery.result` starts as `pending`), set its result and `processed_at`, read a delivery body by id, write and read the `ChangeEvent` sidecar, create, extend, end and expire `DeploymentWindow` rows, get and put `EnrichmentResult` rows with a `fetched_at` TTL check, and prune old rows. Use `sqlstore` parameters only, never string-built SQL (after T009)
- [X] T011 [P] Write `pkg/services/changeevents/store/store_integration_test.go` with `TestIntegration*` tests for the migrations and the open-window uniqueness: a second open window for the same (org, source, deployment id) is rejected, and a new one is allowed after the previous one is ended or expired. These run on the SQLite, MySQL and Postgres matrix (after T009)
- [X] T012 [P] Create `pkg/services/changeevents/metrics/metrics.go` with `grafana_change_events_deliveries_total` (labels `format`, `result`), `grafana_change_events_worker_lag_seconds`, `grafana_change_events_enrichment_requests_total` (labels `provider`, `status`) and `grafana_change_events_open_deployment_windows`. Register them as `contribute/backend/instrumentation.md` requires. No metric is labelled by source (FR-060)
- [X] T013 [P] Add the accesscontrol actions source-read and source-write for the change-source resource and the two fixed roles (source reader, source writer) in `pkg/services/accesscontrol/` (FR-051, FR-052, FR-053). The Org Admin role receives both actions by default
- [X] T014 Register the app in `pkg/registry/apps/changeevents/register.go` with the managed `ChangeSource` kind, and write authorization in `pkg/registry/apps/changeevents/authz.go`. Source-read covers get and list. Source-write covers create, update, delete and the custom actions. Follow `pkg/registry/apps/annotation/authz.go` (after T008 and T013)
- [X] T015 [P] Add the secure-value helper in `pkg/services/changeevents/store/secrets.go` to create, read internally, replace and delete secure values through `pkg/registry/apis/secret`, not the deprecated `pkg/services/secrets` (research R2). Values are never returned by a read API
- [X] T016 Create the service in `pkg/services/changeevents/service.go` as a Wire provider with lifecycle hooks that start and stop the background worker. Export it for `pkg/server/wire.go`
- [X] T017 Run `make gen-go` to regenerate Wire after T016 (`pkg/server/wire_gen.go`)

**Checkpoint**: Foundation ready. Storage, metrics, permissions, the app kind and the service skeleton exist, and user story work can begin.

---

## Phase 3: User Story 1 - Connect a CI/CD tool and see its deliveries as changes (Priority: P1) 🎯 MVP

**Goal**: An Org Admin creates a GitHub source, copies its ingest address and secret, sends a test event, and sees a signed GitHub delivery appear as a change within seconds. A wrong signature creates no event.

**Independent Test**: Create a GitHub source, send a test event from the setup screen, then push a commit to a test repository configured with the ingest address. The change appears in the change timeline with the expected message and labels.

### Tests for User Story 1

- [X] T018 [P] [US1] Write `pkg/services/changeevents/auth/signature_test.go` for the constant-time HMAC-SHA256 check of `X-Hub-Signature-256`: valid signature, wrong signature, missing `sha256=` prefix, empty secret
- [X] T019 [P] [US1] Write `pkg/services/changeevents/formats/github_test.go`: `deployment_status` states map to `deploy.started` (`in_progress`), `deploy.finished` (`success`), `deploy.failed` (`failure`, `error`), and unmapped states to `dropped_unsupported`. A `push` to the default branch maps to `custom`. A GitHub `star` event is `dropped_unsupported` (FR-011). Commit SHAs are extracted and capped at 20 (`ChangeEvent.commits`). Decision D2 explains the mapping
- [X] T020 [P] [US1] Write `pkg/services/changeevents/ingest/ingest_test.go`: a body above 1 MiB gets `413` and is not stored; a bad signature gets `401` with a `rejected` delivery row and no change event; a valid delivery gets `202` with a `pending` row; log lines carry source, format and result and never the body, headers or secrets (FR-059)
- [X] T021 [P] [US1] Write `pkg/services/changeevents/ingest/ratelimit_test.go` with `testing/synctest`: 600 deliveries per minute per source, then `429` with `Retry-After`. Other sources are not affected (FR-018)
- [X] T022 [P] [US1] Write `pkg/services/changeevents/events/write_test.go`: annotation tags (`change`, `kind:<kind>`, `service:<service>`, `env:<env>`, other labels as `<key>:<value>`), `epoch` from the delivery time or the receive time, the delivery's label wins over the source default for the same key (FR-020), and a label set over the annotation tag limit is rejected with `reject_reason` (Notes, D4)
- [X] T023 [P] [US1] Write `pkg/api/changeevents_ingest_test.go`: the route returns `404` when `changeEvents` is off, is registered without signed-in middleware (FR-008), and returns `202` for a valid signed body
- [X] T024 [P] [US1] Write `pkg/services/changeevents/ingest/ingest_integration_test.go` with `TestIntegrationIngestToAnnotation`: a signed GitHub delivery produces a `change_delivery` row with `accepted`, an organization-wide annotation with `dashboard_id = 0` and the `change` tag, and a sidecar row. A wrong signature produces no annotation
- [X] T025 [P] [US1] Write `apps/changeevents/pkg/app/app_test.go` for create: generated ingest name, signing secret returned once, title uniqueness (`409`), `type` immutable (`400`), `defaultLabels` validation (`400`), source limit per organization (`409`, FR-057)
- [X] T026 [P] [US1] Write `public/app/features/changeevents/sources/SourceForm.test.tsx` and `SourceList.test.tsx`: the create flow shows the ingest address and the secret once, with copy controls and GitHub setup steps. The page is hidden when the `changeEvents` toggle is off
- [X] T027 [P] [US1] Write the Playwright journey `e2e/changeevents/create-source.spec.ts`: create a GitHub source, send a test event, and see it arrive in the change timeline (SC-001)

### Implementation for User Story 1

- [X] T028 [P] [US1] Implement `pkg/services/changeevents/auth/signature.go`: constant-time HMAC-SHA256 check against the current signing secret. Previous-secret overlap is added in US6 (T104)
- [X] T029 [P] [US1] Implement the GitHub format in `pkg/services/changeevents/formats/github.go` (detect by `X-GitHub-Event`, map events and states as in T019, extract up to 20 commit references; data-model.md: ChangeEvent.kind, ChangeEvent.commits)
- [X] T030 [US1] Implement `pkg/services/changeevents/ingest/ingest.go`: bounded read of the body (1 MiB, `413` before parsing; data-model.md: Delivery.body), format dispatch (GitHub only in this story; the rest arrive in US5), authentication, `change_delivery` insert (`pending`, or `rejected` with `auth_result` and `reject_reason`, or `dropped_unsupported`; data-model.md: Delivery.format, Delivery.auth_result, Delivery.result, Delivery.reject_reason), enqueue the delivery id, `202` with an empty body, and one operational log line per delivery (FR-059). Status codes follow contracts/ingest.md (depends on T028, T029, T010)
- [X] T031 [P] [US1] Implement `pkg/services/changeevents/ingest/ratelimit.go`: an in-process token bucket per source, 600 per minute from `delivery_rate_limit_per_minute` (FR-018, `ChangeSource` by source name). Depends on T003
- [X] T032 [US1] Implement `pkg/services/changeevents/api/ingest_handler.go` as a thin HTTP handler that calls the ingest package (after T030, T031)
- [X] T033 [US1] Register `POST /api/change-events/ingest/:sourceUID` in `pkg/api/api.go` with `routing.Wrap` and no signed-in middleware, only when `changeEvents` is on. Write `pkg/api/changeevents_ingest.go` (depends on T032)
- [X] T034 [US1] Implement the worker in `pkg/services/changeevents/worker/worker.go`: a bounded in-process queue consumer, a timer that picks up `pending` rows as the fallback for a full queue or a restart, sets `Delivery.result` to `accepted` and `Delivery.processed_at` (data-model.md: Delivery.result, Delivery.processed_at), and records `grafana_change_events_worker_lag_seconds` (research R5). Depends on T010, T012
- [X] T035 [US1] Implement the annotation projection in `pkg/services/changeevents/events/write.go` per `data-model.md` §3 (`ChangeEvent`): `text`, `epoch`, tags, `dashboard_id = 0`, and the `change_event` sidecar (`kind`, `deployment_id`, `service`, `env`, `commits` capped at 20, `links`, `received_at`, `source_uid`, `delivery_id`). Labels are the source defaults overlaid with the delivery labels, the delivery wins (`ChangeSource.spec.defaultLabels`). Cite data-model.md: ChangeEvent.kind, ChangeEvent.commits, ChangeEvent.service, ChangeEvent.env. Write through the existing annotations repository. Labels over the tag limit are rejected (Notes, D4) (depends on T010, T034)
- [X] T036 [US1] Wire the worker to call the projection for each `pending` delivery in `pkg/services/changeevents/worker/worker.go` (depends on T034, T035)
- [X] T037 [US1] Implement create in `apps/changeevents/pkg/app/app.go`: generate `metadata.name` as the ingest UID, generate the signing secret, store it as a secure value (T015), set `status.ingestPath`, `status.signingSecretRef` and `status.lifecycle = active`, and return the secret once in the create response. Validate title uniqueness (`409`), `type` immutable (`400`), `defaultLabels`, and the source limit per organization (`409`). Cite `data-model.md` §1 `ChangeSource.spec.title`, `ChangeSource.spec.type`, `ChangeSource.spec.defaultLabels`, `ChangeSource.status.signingSecretRef` (depends on T008, T014, T015)
- [X] T038 [US1] Implement the `test-event` custom action in `apps/changeevents/pkg/app/app.go`: build a sample GitHub `deployment_status` delivery signed with the current secret and send it through the same ingest path as a real delivery. Return the delivery id (contracts/change-source-api.md, User Story 1 scenario 3) (depends on T030, T037)
- [X] T039 [US1] Run `make gen-go` after the route and service changes in T033 and T036
- [X] T040 [US1] Create the frontend API slice `public/app/features/changeevents/api.ts` (RTK Query) for ChangeSource create, read, list, update, delete and the `test-event` action, using the types generated in T008 (depends on T008)
- [X] T041 [US1] Create `public/app/features/changeevents/index.ts` and the change sources page in `public/app/features/changeevents/sources/SourceList.tsx`, gated on the `changeEvents` toggle and linked from the Alerting and Administration navigation (quickstart §1)
- [X] T042 [US1] Create `public/app/features/changeevents/sources/SourceForm.tsx` for name (title), type GitHub, and default labels. On save, show the ingest address and the one-time secret with copy controls and GitHub setup steps (FR-003, depends on T040)
- [X] T043 [US1] Add the "Send test event" button and the result display (delivery id, arrival) to `public/app/features/changeevents/sources/SourceForm.tsx` (depends on T038, T042)

**Checkpoint**: User Story 1 is fully functional and testable on its own. A GitHub source can be created, a test event sent, a signed delivery accepted, and a wrong signature rejected.

---

## Phase 4: User Story 2 - Changes appear on every dashboard for the services it covers (Priority: P1)

**Goal**: The built-in **Changes** annotation shows changes whose `service` label matches the dashboard's service variable, is on by default for new dashboards with a service variable, and needs no change-source permission to view.

**Independent Test**: Create two changes, one with `service=payments-api` and one with `service=checkout`. Open a dashboard whose service variable is `payments-api` with the Changes annotation enabled. Only the payments change appears, and only within the selected time range.

### Tests for User Story 2

- [X] T044 [P] [US2] Write `pkg/services/changeevents/events/annotation_query_integration_test.go` with `TestIntegrationChangesAnnotationQuery`: the annotation query `tags=change&tags=service:payments-api` with `from` and `to` returns only the payments change inside the range. A user with annotation read but no change-source permission can see it (FR-022)
- [X] T045 [P] [US2] Extend `public/app/features/dashboard/state/DashboardModel.test.ts`: a new dashboard with a `service` variable gets the built-in Changes annotation enabled, a dashboard without one does not, and the annotation is absent when `changeEvents` is off (FR-023)
- [X] T046 [P] [US2] Extend `public/app/features/dashboard-scene/serialization/transformSaveModelSchemaV2ToScene.test.ts`: the built-in Changes annotation query carries `tags=change` and `tags=service:${service}`

### Implementation for User Story 2

- [X] T047 [US2] Add the built-in **Changes** annotation next to "Annotations & Alerts" in `public/app/features/dashboard/state/DashboardModel.ts`. It queries `tags=change` and `tags=service:${service}`, is enabled by default for new dashboards that have a `service` variable, and needs only dashboard edit permission (FR-054). Decision D3 defines "service variable" (Notes)
- [X] T048 [US2] Add the same built-in annotation to scene serialization in `public/app/features/dashboard-scene/serialization/transformSaveModelSchemaV2ToScene.ts` (depends on T047 for the shared definition)

**Checkpoint**: User Stories 1 and 2 both work. Changes appear on dashboards whose service matches.

---

## Phase 5: User Story 3 - Understand a change in context and troubleshoot it (Priority: P2)

**Goal**: Viewers see enriched event detail (commit, pull request, author, diff size), the raw delivery, a copy-as-curl command, the Changes drawer, the alert rule panel, and Explore search by the `change` tag.

**Independent Test**: Send a GitHub deployment delivery for a commit that has an associated pull request. Open its event detail. The title, author, pull request number and diff size appear, and the raw-delivery view matches the body that was sent.

### Tests for User Story 3

- [X] T049 [P] [US3] Write `pkg/services/changeevents/enrichment/hostguard_test.go`: an empty allow-list sends no token; public hosts `github.com` and `gitlab.com` work without a token; a host not on the allow-list gets no token; loopback, private and link-local addresses are refused on the resolved IP (so DNS rebinding is blocked) unless `allow_private_enrichment_hosts` is on; scheme and port are kept (FR-031, FR-032, FR-033)
- [X] T050 [P] [US3] Write `pkg/services/changeevents/enrichment/enrich_test.go` with `testing/synctest`: 10 s timeout (FR-034), at most 20 commits per event, cache reuse for 24 h per (host, repository, commit) (FR-035), an error cached for 5 minutes (Notes, D7), error text stored in its first 2 KB, and a failure does not fail the delivery
- [X] T051 [P] [US3] Write `pkg/api/changeevents_read_test.go` for the detail endpoint (sidecar fields, source title resolved, annotation read required) and the raw-delivery endpoint (`Delivery.body` returned pretty-printed, annotation read required)
- [X] T052 [P] [US3] Write `pkg/services/changeevents/api/curl_test.go`: GitHub and Generic commands recompute the signature from the stored body and the current secret, and the Generic command gets a fresh timestamp. The GitLab command contains `$CHANGE_SOURCE_SECRET` and never the secret. The Argo CD command is returned only to source-read users (contracts/change-events-read.md §5)
- [X] T053 [P] [US3] Write `public/app/features/changeevents/events/EventDetail.test.tsx`: message, author, commit and PR enrichment, labels, source name, received time, and the enrichment error shown when present (User Story 3 scenario 4). Also View raw delivery and Copy as curl
- [X] T054 [P] [US3] Write `public/app/features/changeevents/drawer/ChangesDrawer.test.tsx`: filters for service, environment, kind, time range and free text (FR-029), applied to the annotation query
- [X] T055 [P] [US3] Extend `public/app/features/alerting/unified/RuleViewer.test.tsx`: the "Changes in the last 6 hours" panel queries the rule's `service` label over 6 hours, and a rule with no `service` label shows an empty state, not all changes (FR-025, contracts/change-events-read.md §4)
- [X] T056 [P] [US3] Add an Explore test that an annotations query with the `change` tag returns change events (FR-028, User Story 3 scenario 5). No backend change is expected

### Implementation for User Story 3

- [X] T057 [P] [US3] Implement `pkg/services/changeevents/enrichment/hostguard.go`: the allow-list from `enrichment_allowed_hosts`, the dialer guard on resolved addresses for loopback, private and link-local ranges unless `allow_private_enrichment_hosts`, and keeping the scheme and port (FR-031, FR-032, FR-033, research R8)
- [X] T058 [US3] Implement `pkg/services/changeevents/enrichment/enrich.go`: commit title, author and diff size, and the associated pull or merge request number and title, through the existing outgoing HTTP client with the instance proxy. 10 s timeout. At most 20 commits per event (`ChangeEvent.commits`). Cache results per (host, repository, commit) for 24 h, and errors for 5 minutes (`EnrichmentResult.fetched_at`, Notes D7). Store the provider error text in its first 2 KB (`ChangeEvent.enrichment`). Never send the token to a host outside the allow-list. Skip when `enrichment_enabled` is false (FR-036). Record `grafana_change_events_enrichment_requests_total` (depends on T057, T010, T012)
- [X] T059 [US3] Call enrichment from the worker after the projection in `pkg/services/changeevents/worker/worker.go`. Store the result on the sidecar and the author on `ChangeEvent.author`. An enrichment failure does not fail the delivery (FR-034) (depends on T058, T036)
- [X] T060 [US3] Implement the change event detail and raw-delivery endpoints in `pkg/services/changeevents/api/read.go`, and register them in `pkg/api/changeevents_read.go` (Notes, D8). The detail returns the fields in contracts/change-events-read.md §5. The raw endpoint returns `Delivery.body` pretty-printed. Both require annotation read (FR-022, FR-026, FR-027) (depends on T010)
- [X] T061 [US3] Implement the server-built copy-as-curl action in `pkg/services/changeevents/api/curl.go` per format: GitHub and Generic recompute the signature from the stored body (`Delivery.body`) and the current secret, Generic gets a fresh timestamp, GitLab gets the `$CHANGE_SOURCE_SECRET` placeholder, and Argo CD gets the address only for source-read users (depends on T060)
- [X] T062 [US3] Build `public/app/features/changeevents/events/EventDetail.tsx` with the detail fields, the enrichment error, View raw delivery (pretty-printed, rendered as text, never as HTML) and Copy as curl (the server response is copied, not built in the browser) (depends on T060, T061, T040)
- [X] T063 [US3] Build the Changes drawer in `public/app/features/changeevents/drawer/ChangesDrawer.tsx`, filtered by the dashboard's `service` and `env` variables, with kind, time range and free-text filters (FR-024, FR-029) (depends on T040)
- [X] T064 [US3] Add the drawer button next to the time picker in the dashboard toolbar under `public/app/features/dashboard-scene/` (locate the time picker controls) and in Explore (depends on T063)
- [X] T065 [US3] Add the "Changes in the last 6 hours" panel to `public/app/features/alerting/unified/RuleViewer.tsx`, with the empty state for rules without a `service` label (FR-025) (depends on T063)

**Checkpoint**: User Story 3 works on top of US1. Viewers can open the detail, the raw delivery, the copy-as-curl command, the drawer and the rule panel.

---

## Phase 6: User Story 4 - Keep alerts quiet during a deploy, then loud again (Priority: P3)

**Goal**: With **Quiet during deploys** on, a "deployment started" event silences matching alerts for the window. A repeated start extends it, and a finished or failed event ends it at once. Each silence has a comment that names the source and deployment and links to the event.

**Independent Test**: Enable Quiet during deploys on a source with a 15-minute window. Send a "deployment started" event with service and env labels. Confirm a silence matching those labels exists with the expected comment and end time. Send a "deployment finished" event with the same deployment identifier and confirm the silence has ended.

### Tests for User Story 4

- [X] T066 [P] [US4] Write `pkg/services/changeevents/windows/windows_test.go` with `testing/synctest`: a started event opens a window of the configured length (default 15 min, max 2 h). A repeated start extends it to now plus the length (FR-041). Finished or failed ends it immediately. The window expires at `ends_at`. A finished event with no open window changes nothing. A start after the window closed opens a new one (`DeploymentWindow.status`, `DeploymentWindow.ends_at`)
- [X] T067 [P] [US4] Write `pkg/services/changeevents/windows/silence_test.go`: the silence matches event labels minus Grafana-internal labels (FR-038), the comment is `Created by change source <name> for deployment <id>` with a link to the event (FR-042), expiry calls `DeleteSilence`, and a failed expiry is retried by the worker and the window is marked for expiry
- [X] T068 [P] [US4] Write `apps/changeevents/pkg/app/app_test.go` cases for quiet settings: `quietDuringDeploys.windowMinutes` outside 1 to 120 is rejected (`400`), and `quietDuringDeploys.enabled` with no writable target organization is rejected at save (`ChangeSource.spec.quietDuringDeploys`)
- [X] T069 [P] [US4] Extend `public/app/features/changeevents/sources/SourceForm.test.tsx`: Quiet during deploys is off by default, the window accepts 1 to 120 minutes, and out-of-range values are rejected (FR-037, FR-039)
- [X] T070 [P] [US4] Write a Jest test for the silence comment link in `public/app/features/alerting/unified/components/silences/` (FR-042)

### Implementation for User Story 4

- [X] T071 [US4] Implement the window state machine in `pkg/services/changeevents/windows/windows.go`: open, extend, end and expire. Keep the one-open-window rule through `open_marker` (T009). Track `DeploymentWindow.status` and `DeploymentWindow.ends_at` (`data-model.md` §6). Window length from the source setting, 15 min default and 2 h max (depends on T010)
- [X] T072 [US4] Implement `pkg/services/changeevents/windows/silence.go`: create through `MultiOrgAlertmanager.CreateSilence(ctx, orgID, silence)` and expire through `DeleteSilence` (research R6). Store `silence_id` on the window. Expire at once on finish or failure (SC-006). Retry a failed expiry and mark the window for expiry (depends on T071)
- [X] T073 [US4] Hook windows into the projection in `pkg/services/changeevents/events/write.go`. A started event with a `service` label and quiet on opens a window in the organization. An event with no `service` label opens no window and no silence (Assumptions). Finished and failed events end the window with the same `deployment_id` (depends on T071, T072, T035)
- [X] T074 [US4] Add the quiet settings checks to `apps/changeevents/pkg/app/app.go`: `windowMinutes` 1 to 120, and the target-organization check at save (`ChangeSource.spec.quietDuringDeploys`) (depends on T037)
- [X] T075 [US4] Add a worker pass in `pkg/services/changeevents/worker/worker.go` that expires windows whose `ends_at` has passed, retries failed silence expiry, and updates `grafana_change_events_open_deployment_windows` (depends on T072, T012)
- [X] T076 [US4] Add the Quiet during deploys section to `public/app/features/changeevents/sources/SourceForm.tsx`: a toggle (off by default) and a window in minutes (1 to 120) (depends on T042)
- [X] T077 [US4] Make the silence comment link to the change event on the Silences page in `public/app/features/alerting/unified/components/silences/` (small edit, follow `public/app/features/alerting/unified/AGENTS.md`) (FR-042)

**Checkpoint**: User Story 4 works. Deploy-time alerts are silenced and released as specified.

---

## Phase 7: User Story 5 - One source serves several tools, services and organizations (Priority: P3)

**Goal**: One source accepts GitHub, GitLab, Argo CD and Generic deliveries, each recognized by its own format. **Also post to** writes each event into every listed organization with identical labels, and fan-out survives the creator leaving.

**Independent Test**: Create a source with "Also post to" listing two other organizations the admin belongs to. Send one event. The event appears in all three organizations with identical labels, and a quiet window (if enabled) opens in each.

### Tests for User Story 5

- [X] T078 [P] [US5] Write `pkg/services/changeevents/formats/gitlab_test.go`: `X-Gitlab-Event` detection, deployment and push hooks mapped to kinds, and a wrong `X-Gitlab-Token` gets `401` (FR-014)
- [X] T079 [P] [US5] Write `pkg/services/changeevents/formats/argocd_test.go`: detection by user-agent or a top-level `application` object (FR-009). The route token (current or previous) is the credential and no signature is checked (FR-016). An unsupported notification gets `dropped_unsupported`
- [X] T080 [P] [US5] Write `pkg/services/changeevents/formats/generic_test.go` with `testing/synctest`: the `X-Change-Timestamp` and `X-Change-Signature` check (FR-015). A timestamp more than 5 minutes from the clock is rejected with `401`. A body that does not match the Generic shape gets `400` with the reason recorded. A `kind` outside the seven values is rejected (`ChangeEvent.kind`)
- [X] T081 [P] [US5] Write `pkg/services/changeevents/formats/formats_test.go` for detection order (FR-009): GitHub header, then GitLab header, then Argo CD, then Generic
- [X] T082 [P] [US5] Write `pkg/services/changeevents/events/write_fanout_test.go`: an event is written to the source's organization and to each `alsoPostTo` organization with identical labels (FR-044). A removed or unavailable target is skipped and the others still receive it (FR-046). Deliveries keep working after the creator leaves (FR-007). An event with no `service` label carries no `service:` tag (FR-021)
- [X] T083 [P] [US5] Extend `apps/changeevents/pkg/app/app_test.go`: `alsoPostTo` containing an organization the caller is not in is rejected with `422` (FR-045), and listing the source's own organization is rejected (`ChangeSource.spec.alsoPostTo`)
- [X] T084 [P] [US5] Write `public/app/features/changeevents/sources/OrgPicker.test.tsx`: the "Also post to" picker lists only organizations the current user is a member of (FR-045)
- [X] T085 [P] [US5] Add `TestIntegrationMultiToolSource` to `pkg/services/changeevents/ingest/ingest_integration_test.go`: GitHub and Argo CD deliveries to one source are each recognized in their own format and written with the source's labels (User Story 5 scenario 1)

### Implementation for User Story 5

- [X] T086 [P] [US5] Implement `pkg/services/changeevents/formats/gitlab.go`: detection by `X-Gitlab-Event`, deployment and push hooks, and a constant-time `X-Gitlab-Token` check against the signing secret (research R4). The previous-secret overlap is added in US6 (T104)
- [X] T087 [P] [US5] Implement `pkg/services/changeevents/formats/argocd.go`: detection by user-agent or `application` object, notifications mapped to `deploy.*` kinds, and the route token check (current or previous within the overlap) (FR-016, research R3)
- [X] T088 [P] [US5] Implement `pkg/services/changeevents/formats/generic.go`: the JSON shape (`kind`, `time`, `message`, `deploymentId`, `labels`), the seven allowed kinds, the signature over `<timestamp>.<body>`, and the 5-minute window through an injected clock (research R4). A non-matching body gets `400` with the reason recorded
- [X] T089 [US5] Implement `pkg/services/changeevents/formats/formats.go`: `Detect` in the FR-009 order, dispatching to the GitHub, GitLab, Argo CD and Generic handlers (depends on T086, T087, T088)
- [X] T090 [US5] Extend `pkg/services/changeevents/ingest/ingest.go` to use `Detect` and every format's authentication (depends on T089, T030)
- [X] T091 [US5] Register the Argo CD route `POST /api/change-events/ingest/:sourceUID/:routeToken` in `pkg/api/changeevents_ingest.go` (depends on T090)
- [X] T092 [US5] Implement the fan-out in `pkg/services/changeevents/events/write.go`: for each target in `alsoPostTo`, re-check membership at delivery time and write the annotation, sidecar and windows in that organization with identical labels. Skip a target that is missing or not writable (`ChangeSource.spec.alsoPostTo`, FR-046) (depends on T073, T035)
- [X] T093 [US5] Implement `alsoPostTo` validation in `apps/changeevents/pkg/app/app.go`: caller membership (`422`) and no own-organization entry (depends on T037)
- [X] T094 [US5] Build the "Also post to" organization picker in `public/app/features/changeevents/sources/OrgPicker.tsx` and wire it into `SourceForm.tsx`, listing only the organizations the user belongs to (FR-045) (depends on T042)

**Checkpoint**: User Story 5 works. Multiple tools and organizations share one source.

---

## Phase 8: User Story 6 - Respond to a leaked secret and recover from accidental deletion (Priority: P3)

**Goal**: Disable stops ingest with `410 Gone` at once. Delete keeps the source in **Recently deleted** for 30 days and keeps accepting deliveries. Restore brings the source back intact. Secret rotation keeps the old secret valid for 24 hours.

**Independent Test**: Disable an active source and send a delivery; confirm `410 Gone` and no change event is created. Delete and restore a second source and confirm its earlier history and secret are intact. Rotate a secret and confirm deliveries signed with either the old or the new secret are accepted for 24 hours.

### Tests for User Story 6

- [X] T095 [P] [US6] Extend `pkg/services/changeevents/ingest/ingest_test.go`: a disabled source gets `410` with `source disabled` for every delivery, writes nothing, and creates no change event or silence (FR-047, `ChangeSource.status.lifecycle`). A deleted source's delivery is accepted and processed (FR-049). An unknown or purged source gets `404`
- [X] T096 [P] [US6] Extend `pkg/services/changeevents/auth/signature_test.go` and the GitLab and Argo CD tests with `testing/synctest`: a delivery signed with the previous secret is accepted within 24 h of rotation and rejected after. A second rotation inside the window drops the previous secret at once (`ChangeSource.status.previousSecretRef`, `ChangeSource.status.previousExpiresAt`)
- [X] T097 [P] [US6] Extend `apps/changeevents/pkg/app/app_test.go` for the lifecycle: disable sets `lifecycle = disabled`, delete sets `deleted` with `deletedAt`, restore is valid only from `deleted`, and restore keeps the secret, settings, dashboards and history unchanged (FR-050). Rotation returns the new secret once and sets `previousExpiresAt` to now plus 24 h. Argo CD rotation issues a new route token with the same overlap
- [X] T098 [P] [US6] Write `pkg/services/changeevents/worker/purge_test.go` with `testing/synctest`: a source deleted more than `deleted_retention_days` ago is removed with its secrets and history (FR-048, `ChangeSource.status.deletedAt`)
- [X] T099 [P] [US6] Write `public/app/features/changeevents/sources/RecentlyDeleted.test.tsx` and `RotateSecret.test.tsx`: Recently deleted lists sources with their purge time and offers restore. The rotated secret is shown once and not shown again

### Implementation for User Story 6

- [X] T100 [US6] Add the lifecycle checks to `pkg/services/changeevents/ingest/ingest.go`: `disabled` returns `410` and writes nothing. `deleted` accepts and processes (FR-049). An unknown or purged source returns `404` (contracts/ingest.md) (depends on T030)
- [X] T101 [US6] Implement disable, enable and delete in `apps/changeevents/pkg/app/app.go`: disable sets `spec.enabled = false` and `status.lifecycle = disabled` and leaves open windows to end at their scheduled time (Assumptions). Enable is a plain update from `disabled` (Notes, D9). Delete sets `status.lifecycle = deleted` and `status.deletedAt` (`ChangeSource.status.lifecycle`) (depends on T037)
- [X] T102 [US6] Implement restore and the recently-deleted list in `apps/changeevents/pkg/app/app.go`: restore is valid only from `deleted`, clears `deletedAt`, and keeps everything else (contracts/change-source-api.md) (depends on T101)
- [X] T103 [US6] Implement the `rotate-secret` action in `apps/changeevents/pkg/app/app.go`: the new secret is stored as a secure value and returned once. The old one moves to `status.previousSecretRef` with `status.previousExpiresAt` = now plus 24 h. A second rotation drops the previous secret at once. Argo CD also gets a new route token with the same overlap (FR-004, `ChangeSource.status.previousSecretRef`, `ChangeSource.status.previousExpiresAt`) (depends on T015, T037)
- [X] T104 [US6] Accept the previous secret or token inside its overlap in `pkg/services/changeevents/auth/signature.go`, `formats/gitlab.go` and `formats/argocd.go`, and ignore it after `previousExpiresAt` (depends on T103, T086, T087)
- [X] T105 [US6] Implement the purge in `pkg/services/changeevents/worker/worker.go`: remove sources past `deleted_retention_days`, with their secure values and history (FR-048) (depends on T101, T015)
- [X] T106 [US6] Build the disable, enable and delete actions in `public/app/features/changeevents/sources/SourceList.tsx`, the Recently deleted view `public/app/features/changeevents/sources/RecentlyDeleted.tsx` (restore), and the rotate-secret dialog `public/app/features/changeevents/sources/RotateSecret.tsx` (secret shown once) (depends on T040, T102, T103)

**Checkpoint**: All six user stories work independently.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Items that span several stories: provisioning, audit, retention, metrics checks, docs, security and validation.

- [X] T107 [P] File provisioning of ChangeSource with the same fields as the UI, limited to server administrators, with a provisioned marker that makes the UI read-only (FR-005, FR-055, contracts/change-source-api.md §Provisioning). Locate the existing app provisioning path under `pkg/services/provisioning/`
- [X] T108 [P] Record create, update, delete, restore and rotate in the audit trail with the acting user, where auditing is available (FR-058) in `apps/changeevents/pkg/app/app.go`
- [X] T109 [P] Add delivery retention pruning in `pkg/services/changeevents/worker/worker.go`, keeping `Delivery` rows for `delivery_retention_days` (default 30, Notes D6) (`data-model.md` §2 Delivery retention)
- [X] T110 [P] Add `pkg/services/changeevents/metrics/metrics_test.go` to check that no metric has a source label and every label value is bounded (FR-060, `contribute/backend/instrumentation.md`)
- [X] T111 [P] Add a benchmark `pkg/services/changeevents/ingest/ingest_bench_test.go` at 50 deliveries per second. Check that p99 time to `202` is under 150 ms (SC-003, plan risk table)
- [X] T112 [P] Write the migration guide in `docs/sources/` for replacing hand-built CI annotation and silence scripts (FR-062). Follow `docs/AGENTS.md`. Cover the disable-versus-delete rule (spec Assumptions), that the Argo CD address is secret and may appear in access logs, and the enrichment token allow-list
- [X] T113 Security pass: confirm that secrets and route tokens never reach logs, metric labels or stored headers (`pkg/services/changeevents/ingest/ingest.go`), that all SQL uses parameters, that delivery bodies and messages render as text, and that SSRF guards apply to every enrichment request. Add a test for log redaction in `pkg/services/changeevents/ingest/ingest_test.go`
- [X] T114 Verify that the feature toggle off hides the UI and returns `404` on ingest, and that existing annotations are unchanged (FR-056, FR-061). Add the check to `pkg/api/changeevents_ingest_test.go`
- [X] T115 Run `make lint-go`, `pnpm lint` and `pnpm typecheck`, and fix findings in the changed files
- [X] T116 Run the validation steps in `specs/001-change-events/quickstart.md` (sections 1 to 11) against a local Grafana and record the outcome of each step

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 8)**: All depend on Foundational. Priority order: US1 and US2 (P1), then US3 (P2), then US4, US5 and US6 (P3)
- **Polish (Phase 9)**: Depends on the stories that it covers

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories
- **US2 (P1)**: Starts after Foundational. Needs US1's annotation writes (T035) to show real data, but its code and tests can be written in parallel
- **US3 (P2)**: Depends on US1 (deliveries and projection) and on the frontend API slice (T040)
- **US4 (P3)**: Depends on US1 (projection, T035) and the worker (T034)
- **US5 (P3)**: Depends on US1 (ingest, T030) and the projection (T035). Its fan-out (T092) uses the windows from US4 (T073). Can run before US4 if T092 skips windows until US4 lands
- **US6 (P3)**: Depends on US1 (ingest, T030, and the app actions, T037). Rotation (T104) builds on the formats from US5 (T086, T087)

### Within Each User Story

- Tests come before the implementation they cover. Tests must be written before the code they check, and a test that passes before its code exists needs a second look.
- Backend before frontend. Backend and frontend ship as separate PRs (plan R12)
- Models and store before services, services before routes, core before integration

### Parallel Opportunities

- Setup: T003, T004 and T006 touch different files and can run in parallel
- Foundational: T011, T012, T013 and T015 touch different files and can run in parallel
- Within each story, all test tasks marked [P] can run in parallel, and so can the independent format files (T086, T087, T088)
- Different stories can be taken by different people once Foundational is complete

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together (different files):
Task: "T018 Signature check tests in pkg/services/changeevents/auth/signature_test.go"
Task: "T019 GitHub format tests in pkg/services/changeevents/formats/github_test.go"
Task: "T020 Ingest unit tests in pkg/services/changeevents/ingest/ingest_test.go"
Task: "T021 Rate limit tests in pkg/services/changeevents/ingest/ratelimit_test.go"
Task: "T026 Source form and list tests in public/app/features/changeevents/sources/"

# Launch the US1 implementation pieces that do not depend on each other:
Task: "T028 Signature check in pkg/services/changeevents/auth/signature.go"
Task: "T029 GitHub format in pkg/services/changeevents/formats/github.go"
Task: "T031 Rate limiter in pkg/services/changeevents/ingest/ratelimit.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: create a GitHub source, send a test event, send a signed delivery, and confirm a wrong signature creates nothing
5. Demo if ready

### Recommended first release: US1 and US2

US2 is also P1. A source with no dashboard marker gives no value in an incident, so the first release that is useful to users is US1 plus US2. Ship US2 with US1 for the public preview.

### Incremental Delivery

1. Setup and Foundational: foundation ready (plan PR 1)
2. US1 and US2: sources, ingest and dashboard markers (plan PR 2 for backend, frontend PR for the UI)
3. US3: detail, enrichment, drawer and rule panel (plan PR 3 for enrichment, frontend PR)
4. US4 and US5: quiet windows, formats and fan-out (plan PR 3)
5. US6: lifecycle, rotation and purge
6. Polish: provisioning, audit, retention, docs and validation (plan PR 5)

---

## Notes

These are the decisions taken without a clarification round, as the setup instruction asked. Each one can be revisited.

- **D1 (tests)**: Test tasks are included. The spec does not request TDD. The repo's `AGENTS.md` requires tests for new functionality, and plan R10 defines them, so they are included.
- **D2 (GitHub and format mapping)**: FR-017 refers to an "Integrations" section that is missing from `spec.md`. Mapping chosen: `deployment_status` `in_progress` → `deploy.started`; `success` → `deploy.finished`; `failure` and `error` → `deploy.failed`; other states → `dropped_unsupported`. `push` to the default branch → `custom`, so it does not open a quiet window. GitLab and Argo CD use the same logic by their notification or hook state. The spec needs a fix in its Integrations section.
- **D3 (service variable)**: The built-in Changes annotation treats a dashboard variable named `service` as the service variable. Dashboards with no such variable get no Changes annotation by default.
- **D4 (tag limit)**: If a delivery's labels push an annotation over the tag limit, the delivery is rejected with `reject_reason`, which is visible to source admins. This follows the data-model decision to reject or truncate, and rejecting keeps the data complete.
- **D5 (open-window uniqueness)**: Uniqueness uses a nullable `open_marker` column in the unique index, not a partial index, so it works on SQLite, MySQL and Postgres.
- **D6 (settings)**: Only the instance-level limits in FR-018, FR-036, FR-048, FR-057, FR-032 and FR-033 are `[change_events]` settings. Other values stated as fixed in the spec are code constants. Delivery retention (30 days) is a setting because research R7 lists it as an instance default.
- **D7 (enrichment error cache)**: Errors are cached for 5 minutes, results for 24 hours (data-model §5 decision, under review).
- **D8 (read endpoints)**: The detail and raw-delivery handlers live in `pkg/services/changeevents/api/read.go`, registered in `pkg/api/changeevents_read.go`. This is a file not listed in plan.md's structure, added to keep the route thin.
- **D9 (re-enable)**: Re-enabling a disabled source is a plain update, as in data-model §1. The spec says it is not required.
- **Story placement**: The Changes drawer and the alert rule panel (FR-024, FR-025) have no story of their own. They are in US3 with the detail views they open. Explore search (FR-028) is in US3 as well.
- **Paths beyond plan.md**: `store/secrets.go`, `formats/formats.go`, `api/read.go` and `pkg/api/changeevents_read.go`. Each follows the existing layering in plan.md.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so there are no constitution gates. `AGENTS.md` is the gate set, as plan.md records.
- **Hooks**: No `.specify/extensions.yml` exists, so no before or after hooks run.
- **D10 (checklist gate, implement run)**: `checklists/requirements.md` has two unchecked items (the disable-versus-delete conflict with FR-049, and the security review of enrichment hosts). The run was started with instructions to proceed without answers, so implementation continued. Both items stay open for review.
- **D11 (validation outcomes)**: T027 passes (`e2e-playwright/changeevents/create-source.spec.ts`, 2 of 2 with auth setup) after two selector fixes. The spec lives under `e2e-playwright/` rather than the `e2e/` path the task names, and it is not yet listed in `playwright.config.ts`. T116 outcomes: sections 2 to 7 and 11 pass (API and UI, with the UI partly checked); section 1 failed until the admin navigation link was added on the server side; section 8 found a crash when a silence had no creator, now fixed and covered by a test; section 9 is API-only and was not run as a UI step; section 10 passes for the Jest suites and the Go unit and SQL integration tests. Not checked: clipboard contents of "Copy as curl", the timing of the 5-second arrival target, and the Silences page link in a real browser. The T115 Go lint run used golangci-lint v2.14.0. Two `IsEnabledGlobally` calls keep `nolint:staticcheck`; the rest of the repo still uses them.
- **D12 (enrichment proxy)**: when an outgoing proxy is configured, the SSRF dialer guard sees the proxy address rather than the target. The host allow-list still applies. Operators with a private proxy need `allow_private_enrichment_hosts`.
- Commit after each task or logical group. Stop at any checkpoint to validate a story.
