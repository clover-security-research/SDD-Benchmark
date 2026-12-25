# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (ingest.md, sources-api.md, provisioning.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but AGENTS.md requires tests for new functionality, and plan.md's Testing section sets the approach (Go `testing` with `testing/synctest` for time-dependent behavior, `TestIntegration*` for the SQL matrix, Jest for frontend units, Playwright for the two E2E flows). Test tasks are placed before the implementation they cover within each story.

**Organization**: Tasks are grouped by user story (spec.md priorities) so each story can be implemented and tested independently.

**Data-model citations**: Where a task touches a constrained field, it cites `data-model.md` by `Entity.field` (the table name, for example `change_source.name`) and does not restate the constraint.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1 to US8). Setup, Foundational and Polish tasks have no story label.
- Every description names the exact file path or directory.

## Path Conventions

Paths follow plan.md "Source Code (repository root)":

- Backend domain: `pkg/services/changeevents/`
- Migrations: `pkg/services/sqlstore/migrations/changeevents/`
- HTTP routes: `pkg/api/changeevents_*.go`
- Frontend: `public/app/features/changeEvents/`
- E2E: `e2e/changeEvents/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the package skeletons, toggle and instance options that every later task builds on.

- [X] T001 Create the backend package skeleton in `pkg/services/changeevents/` with package files and sub-directories `sources/`, `ingest/`, `mapping/`, `worker/`, `windows/`, `enrichment/`, `secrets/`, `purge/`, `store/`, plus `service.go` and `metrics.go`, as laid out in plan.md "Source Code"
- [X] T002 [P] Register the `changeEvents` feature toggle in `pkg/services/featuremgmt/registry.go` at public preview stage, default off, then run `make gen-feature-toggles`
- [X] T003 [P] Add a `[change_events]` section for instance options in `conf/defaults.ini` and parse it in `pkg/setting/` with these keys: `max_deliveries_per_minute_per_source` (600), `max_sources_per_org` (100, 0 means unlimited), `deleted_source_retention_days` (30), `enrichment_enabled` (true), `enrichment_allowed_hosts` (empty list). Covers FR-046 and FR-035.
- [X] T004 [P] Create the frontend feature skeleton under `public/app/features/changeEvents/` with sub-directories `sources/`, `drawer/`, `annotations/` and `api/`, each with an `index.ts` barrel file

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, domain types, secrets, access control, the worker queue, service wiring and route skeletons. No user story can start until this phase is complete.

**CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Create the migration for `change_source` in `pkg/services/sqlstore/migrations/changeevents/` with the columns listed in `data-model.md` `change_source`, a unique key on `(org_id, name)` covering all states including deleted rows, and a unique key on `uid` (data-model.md `change_source.uid`, `change_source.name`, `change_source.state`, `change_source.type`, `change_source.deploy_window_minutes`, `change_source.default_labels`, `change_source.also_post_org_ids`)
- [X] T006 Create the migration for `change_source_secret` in `pkg/services/sqlstore/migrations/changeevents/` with a foreign key to `change_source.id` that cascades on delete, a unique key on `(source_id, kind)`, which gives at most one row per kind, and a unique index on `lookup_hash` that allows NULL (data-model.md `change_source_secret.kind`, `change_source_secret.lookup_hash`, `change_source_secret.expires_at`)
- [X] T007 Create the migration for `change_deploy_window` in `pkg/services/sqlstore/migrations/changeevents/` with a unique key on `(org_id, source_id, deployment_id)` (data-model.md `change_deploy_window.deployment_id`, `change_deploy_window.ends_at`)
- [X] T008 Create the migration for `change_event_detail` in `pkg/services/sqlstore/migrations/changeevents/` with a unique foreign key on `annotation_id` that cascades on delete with the annotation (data-model.md `change_event_detail.annotation_id`, `change_event_detail.deployment_id`, `change_event_detail.raw_body`, `change_event_detail.commit_refs`, `change_event_detail.enrichment_status`, `change_event_detail.labels`, `change_event_detail.kind`)
- [X] T009 [P] Write `TestIntegration*` migration tests in `pkg/services/sqlstore/migrations/changeevents/migrations_test.go` that run the four migrations and verify the uniqueness rules, the NULL-permitting `lookup_hash` index and the cascade deletes on SQLite, MySQL and PostgreSQL
- [X] T010 Create domain types and validation in `pkg/services/changeevents/types.go` and `pkg/services/changeevents/validation.go`: `Source`, `SourceType`, `SourceState`, `EventKind`, `Format`, `Labels`, `CommitRef` and `DeployWindow`, plus validation for name, type, state, deploy window, label keys and values, and the reserved `*` label value (data-model.md `change_source.name`, `change_source.type`, `change_source.state`, `change_source.deploy_window_minutes`, `change_source.default_labels`, `change_event_detail.kind`). Add table-driven tests in `validation_test.go`.
- [X] T011 [P] Implement secret handling in `pkg/services/changeevents/secrets/secrets.go`: generate the random signing secret, generate the 256-bit base64url Argo CD credential, compute its SHA-256 lookup hash (data-model.md `change_source_secret.lookup_hash`), and encrypt and decrypt through `pkg/services/secrets`. Plaintext is never stored. Unit tests in `secrets_test.go` cover the hash and the round trip.
- [X] T012 [P] Register the actions `changesources:read` and `changesources:write` and the two fixed roles (source reader, source writer) in `pkg/services/accesscontrol/`, granted to Org Admin by default (FR-041, FR-042). Add tests in the existing accesscontrol test files.
- [X] T013 Implement the sqlstore repositories in `pkg/services/changeevents/store/sources.go` and `pkg/services/changeevents/store/secrets.go`: create (with the name check across deleted rows), get by UID, list by state, update, set state, upsert secret by kind, and look up by `lookup_hash`. Use transactions. Depends on T005, T006, T010, T011.
- [X] T014 [P] Add `TestIntegration*` store tests in `pkg/services/changeevents/store/sources_integration_test.go`. Cover the name uniqueness that includes deleted rows and the guarantee that no source query returns secret rows (FR-015, SC-007).
- [X] T015 Register the Prometheus metrics in `pkg/services/changeevents/metrics.go`, once, as `contribute/backend/instrumentation.md` requires: deliveries by `format` and `result`, queue depth, worker lag, enrichment requests by `provider` and `status`, and open deploy windows. Do not put a source identifier in any label (FR-040).
- [X] T016 Implement the bounded in-memory queue and sharded worker pool in `pkg/services/changeevents/worker/queue.go`. Shard by hash of `(sourceUID, deploymentID)`, falling back to the source UID when there is no deployment ID. Keep FIFO order per shard. A full queue returns `ErrQueueFull`. Add `synctest` tests in `queue_test.go` for per-shard ordering and full-queue rejection.
- [X] T017 Register the worker pool as a background service via `registry.BackgroundService` (confirm the pattern first) with a graceful drain on shutdown (FR-037). Add a `synctest` drain test in `worker/lifecycle_test.go`. Depends on T016.
- [X] T018 Implement the domain service facade in `pkg/services/changeevents/service.go`. Its constructor takes the store, secrets, worker, metrics, settings, the annotations repository and an interface over the silence store, and exposes the methods the API layer calls. Depends on T013, T015, T016, T003.
- [X] T019 Register the service in Wire in `pkg/server/wire.go` and run `make gen-go`. Depends on T018.
- [X] T020 Create the route skeletons in `pkg/api/changeevents_ingest.go`, `pkg/api/changeevents_sources.go` and `pkg/api/changeevents_events.go`. Register the ingest routes outside the authenticated middleware group (contracts/ingest.md). Every route returns `404` while the `changeEvents` toggle is off. Add a test in `pkg/api/changeevents_routes_test.go` that checks the `404` for each path with the toggle off. Depends on T002, T018, T019.

**Checkpoint**: Foundation ready. User story implementation can begin in parallel.

---

## Phase 3: User Story 1 - Connect a CI/CD tool to a change source with no scripts (Priority: P1) 🎯 MVP

**Goal**: An Org Admin creates a source of any type, gets one ingest URL and one signing secret shown once, with setup instructions, and a delivery with a valid credential is accepted (`202`) and stored as an event. Deliveries with a missing or invalid credential are rejected and store nothing.

**Independent Test**: Create a GitHub source, send the test event from the setup screen, then post a GitHub-signed delivery. The response is `202`, the event is stored (the dashboard view is US2), and a bad signature returns `401` with nothing stored. Argo CD, GitLab and Generic are covered by their own tests in this phase.

### Tests for User Story 1

- [X] T021 [P] [US1] Write a format-detection test in `pkg/services/changeevents/ingest/format_test.go` covering the FR-005 precedence: GitHub header, then GitLab header, then Argo CD user agent or top-level `app` object, then Generic
- [X] T022 [P] [US1] Write a GitHub signature test in `pkg/services/changeevents/ingest/github_test.go`: a valid `X-Hub-Signature-256` is accepted, and a missing or wrong signature is rejected with `401` (contracts/ingest.md Authentication per format)
- [X] T023 [P] [US1] Write a Generic signature and replay test in `pkg/services/changeevents/ingest/generic_test.go` using `testing/synctest`, covering the five-minute window in both directions
- [X] T024 [P] [US1] Write an ingest API test in `pkg/api/changeevents_ingest_test.go`: invalid signature gives `401` and stores nothing, unknown source gives `404`, non-JSON content type gives `415`, a body over the limit gives `413`, and a GitLab/GitHub delivery to the Argo CD URL gives `400`
- [X] T025 [P] [US1] Write a source create and get test in `pkg/api/changeevents_sources_test.go`: `201` returns the secrets once, `GET` never returns them, a duplicate name gives `409`, and a bad type gives `400`
- [X] T026 [P] [US1] Write a rate-limit test in `pkg/services/changeevents/ingest/ratelimit_test.go` using `testing/synctest`: the per-source token bucket rejects with `429` and `Retry-After` above the configured rate, and counts the rejection

### Implementation for User Story 1

- [X] T027 [US1] Implement format detection in `pkg/services/changeevents/ingest/format.go` (FR-005)
- [X] T028 [US1] Implement GitHub parsing and authentication in `pkg/services/changeevents/ingest/github.go`: HMAC-SHA256 over the raw body, compared with `crypto/subtle`, and read `X-GitHub-Event` (contracts/ingest.md)
- [X] T029 [US1] Implement Generic parsing and authentication in `pkg/services/changeevents/ingest/generic.go`: `X-Change-Events-Timestamp` and `X-Change-Events-Signature: v1=<hex>` over `timestamp + "." + body`, with the replay window. Validate `kind` against data-model.md `change_event_detail.kind`.
- [X] T030 [US1] Implement GitLab authentication in `pkg/services/changeevents/ingest/gitlab.go`: `X-Gitlab-Token` compared in constant time, and read `X-Gitlab-Event`
- [X] T031 [US1] Implement Argo CD ingest in `pkg/services/changeevents/ingest/argocd.go`: resolve the credential through `change_source_secret.lookup_hash` with no signature, reject a credential-less or mismatched URL as contracts/ingest.md specifies, and never log the credential path
- [X] T032 [P] [US1] Implement GitHub payload mapping in `pkg/services/changeevents/mapping/github.go`: `deployment_status` states to `deploy.started`, `deploy.finished` or `deploy.failed`; `push` to the default branch as `custom` with `event=push`; anything else dropped with `202` (FR-006, data-model.md Event mapping)
- [X] T033 [P] [US1] Implement GitLab payload mapping in `pkg/services/changeevents/mapping/gitlab.go` for deployment hooks and push hooks (data-model.md Event mapping, GitLab)
- [X] T034 [P] [US1] Implement Argo CD payload mapping in `pkg/services/changeevents/mapping/argocd.go`: phases to event kinds, labels from the app's labels with the source's defaults as fallback, and `deployment` set to app name plus revision (data-model.md Event mapping, Argo CD)
- [X] T035 [P] [US1] Implement Generic payload mapping in `pkg/services/changeevents/mapping/generic.go`. An unknown `kind` gives `400` and a log line (data-model.md Event mapping, Generic; `change_event_detail.kind`)
- [X] T036 [US1] Implement label merge in `pkg/services/changeevents/mapping/labels.go`: source default labels overlaid by the delivery's labels, with the delivery winning (FR-008). Enforce the limit in data-model.md `change_event_detail.labels`. Depends on T010.
- [X] T037 [US1] Implement the ingest pipeline in `pkg/services/changeevents/ingest/ingest.go`: read the body up to the limit (data-model.md `change_event_detail.raw_body`), detect the format, authenticate, check the rate limit, enqueue, and return `202 {"status":"accepted"}`. Do not wait for the write (FR-036). Unmapped events return `202` and enqueue nothing. Depends on T027 to T036.
- [X] T038 [US1] Implement the per-source rate limiter in `pkg/services/changeevents/ingest/ratelimit.go` as an in-process token bucket keyed by source UID, with the rate taken from `max_deliveries_per_minute_per_source` (FR-038)
- [X] T039 [US1] Implement the event store in `pkg/services/changeevents/store/events.go`: write the marker as an annotation in the source's org through the annotations repository, using the background ingest identity, with tags `change`, `source:<uid>`, `kind:<kind>`, one `key:value` per label and `deployment:<id>` when present (data-model.md Annotation marker). Write the `change_event_detail` row with `format`, `received_at`, `raw_body`, `labels` and `enrichment_status=none` (data-model.md `change_event_detail.deployment_id`, `change_event_detail.raw_body`, `change_event_detail.received_at`)
- [X] T040 [US1] Wire the worker handler in `pkg/services/changeevents/service.go`: process each queued delivery through T039, and write one info log line per delivery with source UID, format and result, never the body, headers, signature, secret or Argo CD path (FR-039). Update the delivery metrics. Depends on T039.
- [X] T041 [US1] Implement source create and update in `pkg/services/changeevents/sources/service.go`: generate the UID and secrets, enforce name uniqueness and the org limit (data-model.md `change_source.name`), and make org and UID immutable on update. Return the secrets only in the create response. Depends on T013, T011.
- [X] T042 [US1] Implement the source routes `POST /api/change-sources`, `GET /api/change-sources` (with the `state` query), `GET /api/change-sources/{uid}` and `PUT /api/change-sources/{uid}` in `pkg/api/changeevents_sources.go`, with the error mapping in contracts/sources-api.md (`changesources:read` and `changesources:write`). Depends on T041.
- [X] T043 [US1] Implement the test-event route `POST /api/change-sources/{uid}/test-event` in `pkg/api/changeevents_sources.go`. It sends a synthetic Generic `custom` delivery with `test=true`, signed by the current secret, through the ingest pipeline T037 and not around it (contracts/ingest.md Test delivery).
- [X] T044 [US1] Implement the secrets route `GET /api/change-sources/{uid}/secrets` in `pkg/api/changeevents_sources.go`, for `changesources:read` only. It returns the signing secret, and the credential URL for Argo CD sources (FR-015, FR-041).
- [X] T045 [US1] Create the RTK Query API slice in `public/app/features/changeEvents/api/changeEventsApi.ts` for list, get, create, update, secrets and test-event, with the types in `api/types.ts`
- [X] T046 [US1] Create the source list page in `public/app/features/changeEvents/sources/SourceListPage.tsx`. Add the route and the Connections navigation entry, following the pattern in `public/app/core/navtree/` (confirm the pattern first).
- [X] T047 [US1] Create the new-source form in `public/app/features/changeEvents/sources/SourceForm.tsx` with name, type picker (GitHub, GitLab, Argo CD, Generic) and default labels, using `@grafana/ui`
- [X] T048 [US1] Create the setup screen in `public/app/features/changeEvents/sources/SourceSetup.tsx`: ingest URL and signing secret shown once with copy buttons, per-type instructions (GitHub, GitLab, Argo CD, Generic with its header names), the Argo CD credential URL for Argo CD sources, and a "Send test event" action that shows the `202` result (US1 scenario 2)
- [X] T049 [P] [US1] Write Jest tests in `public/app/features/changeEvents/sources/SourceSetup.test.tsx` and `SourceForm.test.tsx` with React Testing Library, following `frontend-testing-strategy`: the secret is shown once, per-type instructions render, the test-event result renders, and the type picker offers the four types
- [X] T050 [US1] Write the E2E flow in `e2e/changeEvents/source-setup.spec.ts`: create a GitHub source, send the test event, and confirm `202`. Add selectors through the `add-e2e-selectors` skill.

**Checkpoint**: User Story 1 works end to end. Events are stored. Their dashboard view comes in US2.

---

## Phase 4: User Story 2 - See what changed on the dashboards I already use (Priority: P1)

**Goal**: The built-in Changes annotation shows markers for the selected service and environment, within the time range. Events with no `service` label appear on every service their source covers. Viewers see markers without any extra grant.

**Independent Test**: With events stored for two services, open a dashboard with a `service` variable and the Changes annotation for one service. Only that service's markers appear in the range. A viewer-only user sees the same markers.

### Tests for User Story 2

- [X] T051 [P] [US2] Write the Go filter test in `pkg/services/changeevents/query_test.go`: events are matched by `service` and `env`, an event with no `service` matches every service, and free text `q` is applied (FR-009, FR-013)
- [X] T052 [P] [US2] Write the API test in `pkg/api/changeevents_events_test.go` for `GET /api/change-events`: it requires `annotations:read`, the range is bounded by `from` and `to`, `limit` is respected, and `continue` pages correctly
- [X] T053 [P] [US2] Write Jest tests in `public/app/plugins/datasource/grafana/annotations/changesQuery.test.ts` for mapping the `changes` response to dashboard annotations and for the service and environment variable substitution

### Implementation for User Story 2

- [X] T054 [US2] Implement the events query in `pkg/services/changeevents/query.go`: fetch annotations by the `change` tag and time range through the annotations repository, with no `dashboard_uid` filter (research.md decision 3), then filter in Go by `service`, `env` and `q`
- [X] T055 [US2] Implement `GET /api/change-events` in `pkg/api/changeevents_events.go` with the parameters in contracts/sources-api.md (`from`, `to`, `service`, `env`, `q`, `limit`, `continue`) and `annotations:read`. Depends on T054.
- [X] T056 [US2] Add the `changes` annotation query type to `public/app/plugins/datasource/grafana/` (editor and runner). It calls `/api/change-events` and maps results to annotations. Adding it to a dashboard needs dashboard edit permission, which is the existing permission (FR-044).
- [X] T057 [US2] Update `packages/grafana-schema` and `kinds/` only if the new annotation query type needs a schema type, then run `make gen-cue`. If the existing annotation schema already fits, record that in the task note and skip the generation step.
- [X] T058 [US2] Make the events visible in Explore: search by the `change` tag through the annotations query type (FR-012). Changes stay off the Explore graph by default (spec Assumptions).
- [X] T059 [US2] Create the Changes drawer in `public/app/features/changeEvents/drawer/ChangesDrawer.tsx` with a list of events in the time range, opened from the dashboard
- [X] T060 [P] [US2] Write Jest tests in `public/app/features/changeEvents/drawer/ChangesDrawer.test.tsx` for the free-text filter and the service and environment variable filter (FR-013; spec User Story 3 scenario 3)
- [X] T061 [US2] Add the drawer's free-text filter and the dashboard variable filter (FR-013) in `drawer/ChangesDrawer.tsx`, driven by the drawer's query state
- [X] T062 [P] [US2] Write the E2E flow in `e2e/changeEvents/dashboard-changes.spec.ts`: a dashboard with a `service` variable shows only the matching marker, and a viewer-only user sees the markers and opens the drawer (US2 scenarios 1, 2 and 4)

**Checkpoint**: User Stories 1 and 2 work together. This is the MVP: connect a source, see its changes on a dashboard.

---

## Phase 5: User Story 3 - Understand a change in context during an incident (Priority: P2)

**Goal**: The event detail shows the enrichment (commit, author, diff size, PR number and title), the enrichment error when the provider fails, the raw delivery pretty-printed, and the Changes alert panel on alert rule detail pages.

**Independent Test**: Deliver an event with a commit the provider can resolve. Open its detail and confirm the title, author, PR number and diff size. Then force a provider error and confirm the first 2 KB of its body is shown.

### Tests for User Story 3

- [X] T063 [US3] Write the event detail API test in `pkg/api/changeevents_events_test.go` for `GET /api/change-events/{annotationId}`: it requires `annotations:read` on that annotation, returns the fields in contracts/sources-api.md, and never includes a secret (FR-011, SC-007)
- [X] T064 [P] [US3] Write host allowlist and derivation tests in `pkg/services/changeevents/enrichment/hosts_test.go`: `github.com` and `gitlab.com` are allowed, instance-listed hosts are allowed, self-managed hosts are derived with scheme, host and port (FR-030), and a host off the list is skipped with an explanatory error and no token sent (FR-031)
- [X] T065 [P] [US3] Write the GitHub and GitLab client tests in `pkg/services/changeevents/enrichment/github_test.go` and `gitlab_test.go` against `httptest` servers: commit and PR or MR fields are parsed, the 10 s timeout is enforced, redirects are not followed, and the first 2 KB of a non-success body becomes the error (FR-032, FR-033)
- [X] T066 [P] [US3] Write the cache and worker test in `pkg/services/changeevents/enrichment/worker_test.go` using `testing/synctest`: a 24 h cache TTL, at most 20 commit refs per event, a slow or unreachable provider still stores the event without enrichment, and ten deployments of one commit make one provider request (FR-034, SC-010)
- [X] T067 [P] [US3] Write Jest tests in `public/app/features/changeEvents/drawer/RawDelivery.test.tsx`: the body is pretty-printed, and `<script>` content renders as text, never as HTML (AGENTS.md security)

### Implementation for User Story 3

- [X] T068 [US3] Implement the detail read in `pkg/services/changeevents/store/events.go`: join `change_event_detail` on `annotation_id` (data-model.md `change_event_detail.annotation_id`). Omit `ingest.url` for Argo CD sources and always return the secret placeholder. Depends on T039.
- [X] T069 [US3] Implement `GET /api/change-events/{annotationId}` in `pkg/api/changeevents_events.go` with an `annotations:read` check on that annotation. Depends on T068.
- [X] T070 [US3] Implement the host allowlist and derivation in `pkg/services/changeevents/enrichment/hosts.go`, reading `enrichment_allowed_hosts` (FR-030, FR-031)
- [X] T071 [P] [US3] Implement the GitHub enrichment client in `pkg/services/changeevents/enrichment/github.go`: commit title, author and diff size, plus the associated PR number and title (FR-029). No redirects followed, 10 s timeout, first 2 KB of a non-success body captured (FR-032).
- [X] T072 [P] [US3] Implement the GitLab enrichment client in `pkg/services/changeevents/enrichment/gitlab.go` with the same limits, reading the merge request
- [X] T073 [US3] Implement the 24-hour enrichment cache in `pkg/services/changeevents/enrichment/cache.go`: a bounded LRU keyed by `(host, repository, commit)` (FR-034). Depends on T071 and T072.
- [X] T074 [US3] Implement the enrichment worker in `pkg/services/changeevents/enrichment/worker.go`. It runs after the event is stored, processes at most 20 commit refs per event (data-model.md `change_event_detail.commit_refs`), and writes `enrichment_status` and `enrichment` or `enrichment_error` (data-model.md `change_event_detail.enrichment_status`). It never loses the event and updates the enrichment metric. Depends on T064 to T073.
- [X] T075 [US3] Gate enrichment on the instance setting `enrichment_enabled` and the source field `change_source.enrichment_enabled`, and wire the worker into `pkg/services/changeevents/service.go` after storage (FR-035). Depends on T074.
- [X] T076 [US3] Build the event detail panel in `public/app/features/changeEvents/drawer/EventDetail.tsx`: message, author, commit and PR enrichment, labels, source name, received time, enrichment error and silence error (FR-011)
- [X] T077 [US3] Build the "View raw delivery" view in `public/app/features/changeEvents/drawer/RawDelivery.tsx`: pretty-print `rawBody` when it is JSON, otherwise show it as text, never as HTML
- [X] T078 [US3] Add the "Changes in the last 6h" panel for the rule's `service` label on the alert rule detail page in `public/app/features/alerting/unified/`, gated by the `changeEvents` toggle. Read `public/app/features/alerting/unified/AGENTS.md` first (FR-010).
- [X] T079 [P] [US3] Write Jest tests for the alert rule panel in `public/app/features/alerting/unified/` that cover the service-label filter and the toggle gate

**Checkpoint**: Event detail is complete with enrichment, raw delivery and the alert panel.

---

## Phase 6: User Story 4 - Troubleshoot an event that did not show up (Priority: P2)

**Goal**: Users can copy an event as a `curl` command that re-sends the delivery without the signing secret, and source readers can list recent deliveries. Viewers see the raw body but no secret, token or credential.

**Independent Test**: Take an existing event, use **Copy as curl**, fill in the secret placeholder, run the command, and confirm a second event with the same content is recorded.

### Tests for User Story 4

- [X] T080 [US4] Write the deliveries API test in `pkg/api/changeevents_sources_test.go` for `GET /api/change-sources/{uid}/deliveries`: it requires `changesources:read`, pages newest first, and returns event IDs, times and results
- [X] T081 [P] [US4] Write Jest tests in `public/app/features/changeEvents/drawer/copyAsCurl.test.ts`: the command contains the ingest URL and the shell-escaped body, the signature header carries `<SIGNING_SECRET>`, Argo CD is hidden for viewers, and Argo CD shows the credential URL only to source readers (FR-015, US4 scenario 3)
- [X] T082 [US4] Write an API permission test in `pkg/api/changeevents_events_test.go`: a viewer can read the raw delivery but gets no secret, token or Argo CD credential in any response (SC-007)

### Implementation for User Story 4

- [X] T083 [US4] Implement `GET /api/change-sources/{uid}/deliveries` in `pkg/api/changeevents_sources.go`: list `change_event_detail` rows by `source_uid`, newest first, paginated. Rejected deliveries are not stored, so the list covers stored deliveries only; record this in the task note.
- [X] T084 [US4] Implement the Copy as curl builder in `public/app/features/changeEvents/drawer/copyAsCurl.ts`, with single-quote shell escaping of the body and the URL to prevent command injection (AGENTS.md security). It never includes the signing secret.
- [X] T085 [US4] Add the "Copy as curl" button to `public/app/features/changeEvents/drawer/EventDetail.tsx`. Hide it for Argo CD sources when the user lacks `changesources:read` (depends on T084).
- [X] T086 [US4] Add a recent deliveries list to the source detail page in `public/app/features/changeEvents/sources/SourceDetail.tsx`, which links each entry to its event detail

**Checkpoint**: Troubleshooting works with no support ticket.

---

## Phase 7: User Story 5 - Keep alerts quiet during a rollout (Priority: P2)

**Goal**: With **Quiet during deploys** on, `deploy.started` creates a silence in each org, extended by repeated starts, and expired by `deploy.finished` or `deploy.failed` or when the window ends.

**Independent Test**: Enable Quiet during deploys on a source. Send `deploy.started` for deployment `d-42` and confirm a silence matching the event's labels with the expected comment. Send `deploy.finished` for `d-42` and confirm the silence ends at once.

### Tests for User Story 5

- [X] T087 [P] [US5] Write the window test in `pkg/services/changeevents/windows/windows_test.go` using `testing/synctest`: a start opens a window for `deploy_window_minutes`, a second start 10 minutes later extends it to 15 minutes after the second start (US5 scenario 2), finish or failed expires it now, a start after expiry opens a new window, and concurrent starts for one deployment yield one window
- [X] T088 [P] [US5] Write the matcher and comment test in `pkg/services/changeevents/windows/matchers_test.go`: the internal labels `source`, `kind` and `change` are excluded, empty values are dropped, and the comment reads "Created by change source *<name>* for deployment *<id>*" with a link to the event (FR-018, FR-022)
- [X] T089 [US5] Write the API test in `pkg/api/changeevents_sources_test.go` for `quiet_during_deploys` and `deploy_window_minutes`: a value outside 1 to 120 gives `400`, and the default is off (FR-018, FR-019)

### Implementation for User Story 5

- [X] T090 [US5] Implement the window store in `pkg/services/changeevents/store/windows.go`: upsert by `(org_id, source_id, deployment_id)` (data-model.md `change_deploy_window.deployment_id`), extend `ends_at` (data-model.md `change_deploy_window.ends_at`), and set `closed_at` and `silence_id`
- [X] T091 [US5] Implement the silence adapter in `pkg/services/changeevents/windows/silences.go` using `MultiOrgAlertmanager.CreateSilence` and `UpdateSilence` from `pkg/services/ngalert/notifier`. Expiring sets the end time to now and keeps the silence visible. If the org has no Alertmanager, record the error in `change_event_detail.silence_error` and keep the event. Confirm that the background identity passes the silence access check first (research.md section 7).
- [X] T092 [US5] Implement the window rules in `pkg/services/changeevents/windows/windows.go`: open or extend on `deploy.started`, expire on `deploy.finished` or `deploy.failed`, and cap the window at 2 hours (FR-019). Read `change_source.quiet_during_deploys` and `change_source.deploy_window_minutes`. Depends on T090, T091.
- [X] T093 [US5] Wire the window rules into the worker in `pkg/services/changeevents/service.go`, after storage, for sources with Quiet during deploys on. Update the open-deploy-windows gauge in `metrics.go`. Depends on T092.
- [X] T094 [US5] Add the "Quiet during deploys" toggle and window field (1 to 120 minutes) to `public/app/features/changeEvents/sources/SourceForm.tsx`, with a Jest test in `SourceForm.test.tsx`

**Checkpoint**: Quiet during deploys works in one org.

---

## Phase 8: User Story 6 - One source for several tools and several orgs (Priority: P2)

**Goal**: Each event is written to the source's org and each org in **Also post to** with identical labels, and each org gets its own deploy windows. The picker lists only orgs the user belongs to. The source keeps working after its creator leaves.

**Independent Test**: Create a source with two extra orgs. Send one event and confirm it is stored in all three orgs with the same labels. Confirm that a source with GitHub and Argo CD deliveries for one service produces events under one source.

### Tests for User Story 6

- [X] T095 [P] [US6] Write the fan-out test in `pkg/services/changeevents/worker/fanout_test.go`: one event is written to the source's org and each `also_post_org_ids` org with identical labels, and a failing org does not block the others (FR-023, SC-009)
- [X] T096 [US6] Write the permission test in `pkg/api/changeevents_sources_test.go`: saving `also_post_org_ids` gives `403` for the first org where the saving user is not Org Admin (data-model.md `change_source.also_post_org_ids`, spec Assumptions)
- [X] T097 [P] [US6] Write the ownership test in `pkg/services/changeevents/sources/service_test.go`: a source keeps accepting deliveries after its creator is removed (FR-025)

### Implementation for User Story 6

- [X] T098 [US6] Implement the fan-out in `pkg/services/changeevents/worker/fanout.go`: write the annotation and detail per target org, and open each org's deploy window and silence separately (FR-023). Depends on T040 and T092.
- [X] T099 [US6] Implement the Org Admin check for `also_post_org_ids` in `pkg/services/changeevents/sources/service.go`, using the accesscontrol org role check. Cite data-model.md `change_source.also_post_org_ids` in the code comment. Depends on T041.
- [X] T100 [US6] Add the "Also post to" picker to `public/app/features/changeEvents/sources/SourceForm.tsx`, listing only the orgs the user belongs to (FR-024)
- [X] T101 [P] [US6] Write Jest tests in `public/app/features/changeEvents/sources/AlsoPostPicker.test.tsx` covering the org list and the selection

**Checkpoint**: Fan-out works across orgs.

---

## Phase 9: User Story 7 - Disable, delete and restore a source safely (Priority: P3)

**Goal**: A disabled source returns `410 Gone` for every delivery. A deleted source moves to **Recently deleted** for 30 days, accepts deliveries in the meantime, and can be restored. A daily job purges sources after retention.

**Independent Test**: Disable a source and confirm `410` with nothing stored. Delete a source, send a delivery, restore the source, and confirm the event is in the timeline.

### Tests for User Story 7

- [X] T102 [P] [US7] Write the ingest lifecycle test in `pkg/services/changeevents/ingest/lifecycle_test.go`: a disabled source returns `410` for every delivery and stores nothing, and a deleted source's deliveries are accepted and processed (FR-026, FR-028, SC-005)
- [X] T103 [P] [US7] Write the restore and name-clash test in `pkg/services/changeevents/sources/lifecycle_test.go`: restore gives `409` when the name is taken or the org limit is reached, a create with a deleted source's name gives `409`, and the recently-deleted list shows `purge_at` (contracts/sources-api.md)
- [X] T104 [P] [US7] Write the purge test in `pkg/services/changeevents/purge/purge_test.go` using `testing/synctest`: a source deleted 31 days ago is removed with its secrets and windows, and one deleted 29 days ago is kept (US7 scenario 3)

### Implementation for User Story 7

- [X] T105 [US7] Implement the state changes in `pkg/services/changeevents/sources/service.go`: disable, enable, delete (set `deleted_at`), restore, and the name and limit checks on restore (data-model.md `change_source.state`, `change_source.deleted_at`). Depends on T041.
- [X] T106 [US7] Implement the 410 path for disabled sources and the accept path for deleted sources in `pkg/services/changeevents/ingest/ingest.go` (data-model.md `change_source.state`; FR-028)
- [X] T107 [US7] Implement the lifecycle routes in `pkg/api/changeevents_sources.go`: `POST .../disable`, `POST .../enable`, `DELETE /api/change-sources/{uid}` (`202`), `GET /api/change-sources/recently-deleted` and `POST .../restore`. Depends on T105.
- [X] T108 [US7] Implement the purge job in `pkg/services/changeevents/purge/purge.go`: a daily background service that removes sources deleted past `deleted_source_retention_days`, with their secret rows and deploy windows, and registers through `registry.BackgroundService`
- [X] T109 [US7] Add disable and enable, the delete confirmation and the "Recently deleted" list with restore to `public/app/features/changeEvents/sources/`. Add Jest tests in `sources/Lifecycle.test.tsx`.

**Checkpoint**: Safety and recovery paths work.

---

## Phase 10: User Story 8 - Rotate a signing secret without dropped deliveries (Priority: P3)

**Goal**: A rotation shows the new secret once. For 24 hours, deliveries signed with the old or the new secret are accepted for every format. After that, only the new secret is accepted.

**Independent Test**: Rotate a secret. Confirm deliveries signed with the old and new secrets are accepted within 24 hours, and that only the new secret is accepted after that.

### Tests for User Story 8

- [X] T110 [P] [US8] Write the rotation test in `pkg/services/changeevents/ingest/rotation_test.go` using `testing/synctest`: after rotation, the previous secret is accepted for GitHub, GitLab and Generic within 24 hours and rejected after it (FR-003, US8 scenarios 1 and 2)
- [X] T111 [US8] Write the rotate-secret API test in `pkg/api/changeevents_sources_test.go`: it requires `changesources:write`, returns the new secret once, and replaces the previous secret row (data-model.md `change_source_secret.kind`)

### Implementation for User Story 8

- [X] T112 [US8] Implement rotation in `pkg/services/changeevents/sources/rotate.go`: the current secret becomes `signing_previous` with `expires_at` set to 24 hours later, a new `signing_current` is created, and the older previous row is replaced (data-model.md `change_source_secret.expires_at`, `change_source_secret.kind`)
- [X] T113 [US8] Accept `signing_current` and an unexpired `signing_previous` in `pkg/services/changeevents/ingest/github.go`, `gitlab.go` and `generic.go` (data-model.md `change_source_secret.kind`)
- [X] T114 [US8] Add `POST /api/change-sources/{uid}/rotate-secret` to `pkg/api/changeevents_sources.go`. Depends on T112.
- [X] T115 [US8] Add the Rotate action to `public/app/features/changeEvents/sources/SourceDetail.tsx`, showing the new secret once in a dialog, with a Jest test

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Provisioning, API docs, audit, analytics, log hygiene, the separate PRs and verification.

- [X] T116 Implement file provisioning in `pkg/services/provisioning/` for `changeSources`, following `contracts/provisioning.md`: server admins only (FR-045), `$NAME` environment references for secrets, write-only tokens, and invalid entries logged by index without affecting the rest. Add a test.
- [X] T117 [P] Add Swagger annotations to every handler in `pkg/api/changeevents_*.go` and run `make swagger-gen` (contracts/sources-api.md Compatibility)
- [X] T118 [P] Record source create, update, delete, restore and secret rotation in the enterprise audit log with the acting user (FR-047). Ingest writes are attributed to the background identity (spec Assumptions).
- [X] T119 [P] Add the product analytics events for sources per org by type, Changes annotation adoption and drawer opens (FR-048) in `public/app/features/changeEvents/`
- [X] T120 Redact the Argo CD credential path from the HTTP request log in `pkg/middleware/` (research.md section 4). Confirm the existing redaction hook first, and add a test.
- [X] T121 Audit log hygiene: add a test that captures logs from ingest, the worker and enrichment and asserts that no body, header, signature, secret, token or Argo CD credential appears (FR-039, SC-007)
- [X] T122 Review all metrics against `contribute/backend/instrumentation.md`: registration happens once, labels are bounded, and no source identifier is used as a label (FR-040)
- [X] T123 [P] Write setup and migration documentation in `docs/sources/` under the docs style guide in `docs/AGENTS.md`. This goes in its own docs PR.
- [X] T124 Align `specs/001-change-events/spec.md` "Source name uniqueness" in Assumptions with the stricter rule in Edge Cases and plan.md Security (names unique across all states within the org)
- [ ] T125 Run the backend checks: `make lint-go`, `make test-go-unit`, `make test-go-integration`, and the postgres and mysql integration targets. Run the frontend checks: `pnpm lint`, `pnpm typecheck`, `pnpm exec jest --no-watch public/app/features/changeEvents`, and both Playwright flows.
- [ ] T126 Validate `quickstart.md` end to end against a local Grafana with the toggle on
- [ ] T127 Prepare the backend, frontend and docs as separate branches and PRs, as AGENTS.md requires. Stop before `git push` and show the human reviewer a summary of changes for approval (AGENTS.md Human Review Gates).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3 to 10)**: All depend on Foundational. US1 and US2 are the MVP. Later stories can start in parallel once Foundational is done.
- **Polish (Final Phase)**: Depends on the user stories you intend to ship.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent.
- **US2 (P1)**: Starts after Foundational. Its dashboard view reads the events US1 writes, so run its end-to-end checks after US1. Its unit tests run independently.
- **US3 (P2)**: Needs stored events from US1 (T039). Enrichment and the detail view are independent of US2.
- **US4 (P2)**: Needs the detail view from US3 (T069, T076) for Copy as curl.
- **US5 (P2)**: Needs the worker from US1 (T040). Its fan-out path needs US6 (T098).
- **US6 (P2)**: Needs the worker (T040) and windows (T092).
- **US7 (P3)**: Needs source management from US1 (T041, T042).
- **US8 (P3)**: Needs the auth code from US1 (T028 to T030).

### Within Each User Story

- Tests come first and must fail before the implementation they cover.
- Models and mapping before the ingest pipeline. Store before service. Service before routes. Routes before UI.

### Parallel Opportunities

- Setup tasks T002 to T004 can run in parallel.
- Foundational T009, T011, T012 and T014 can run in parallel with their neighbors.
- Within US1, the format, mapping and test tasks in different files can run in parallel (T021 to T026, T032 to T035).
- Within US3, the GitHub and GitLab enrichment clients (T071, T072) can run in parallel.
- Once Foundational is complete, different stories can be staffed in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "Format-detection test in pkg/services/changeevents/ingest/format_test.go"
Task: "GitHub signature test in pkg/services/changeevents/ingest/github_test.go"
Task: "Generic signature and replay test in pkg/services/changeevents/ingest/generic_test.go"

# Mappers for US1 together (different files):
Task: "GitHub mapping in pkg/services/changeevents/mapping/github.go"
Task: "GitLab mapping in pkg/services/changeevents/mapping/gitlab.go"
Task: "Argo CD mapping in pkg/services/changeevents/mapping/argocd.go"
Task: "Generic mapping in pkg/services/changeevents/mapping/generic.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1 (connect a source, store events)
4. Complete Phase 4: US2 (see changes on dashboards)
5. **STOP and VALIDATE**: Run the US1 and US2 tests, then the two E2E flows
6. Demo or ship the preview if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1 + US2: MVP (connect and see changes)
3. US3 + US4: context and troubleshooting
4. US5 + US6: deploy silences and fan-out
5. US7 + US8: lifecycle and rotation
6. Polish: provisioning, docs, audit, verification, PRs

---

## Notes

- Decisions made without a reviewer (the spec and plan leave these open; each is recorded here so it can be redirected):
  1. **Tests included.** The template makes tests optional, but AGENTS.md requires tests for new functionality and plan.md sets the test approach, so test tasks are included.
  2. **MVP is US1 plus US2.** The spec says Story 2 is needed with Story 1 for the MVP, so the template's "US1 only" MVP is widened.
  3. **Argo CD, GitLab and Generic sit in US1.** Each is a format of the "connect a tool" story. Each has its own tests, so they can be split out later if needed.
  4. **Deliveries endpoint covers stored deliveries only (T083).** Rejected deliveries are not stored, so they cannot appear in the list.
  5. **Instance option key names (T003)** are chosen here: `[change_events]` with the five keys listed. Rename them if the server-admin docs use other names.
  6. **Changes query schema (T057).** Generation runs only if the annotation schema needs a new type. Otherwise the task is skipped and noted. Outcome: no schema change. `AnnotationTarget` in kinds/dashboard/dashboard_kind.cue has `type: string` and lets the datasource add its own fields, so `queryType: changes` fits without generation.
  7. **Constitution.** `.specify/memory/constitution.md` is still the unfilled template and was not enforced. plan.md records this as an open item.
- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps the task to its user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- Avoid vague tasks, same-file conflicts and cross-story dependencies that break independence
