---

description: "Task list for the Change Events feature"
---

# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The repository rules in `AGENTS.md` require tests for new functionality, and plan.md, research.md §31 and the "Required security tests" table in quickstart.md make the tests below mandatory. Go tests use `testing/synctest` for anything time-based; store tests are named `TestIntegration*`; frontend tests follow the `frontend-testing-strategy` skill and run with `pnpm exec jest --no-watch`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Every task names the files it touches

## Path Conventions

- Backend: `pkg/services/changeevents/` (new service), plus the existing files listed in plan.md
- Frontend: `public/app/features/change-events/` (new feature folder), plus the existing files listed in plan.md
- Section references such as "research §6" point at `specs/001-change-events/research.md`; "contracts/…" points at `specs/001-change-events/contracts/`
- Field references such as `change_source.name` point at the entity and column of that name in `specs/001-change-events/data-model.md`, which is the single source for types, lengths, enum values, defaults and limits. Tasks cite it and do not repeat its rules

## Rules that apply to every task

- Everything is behind the `changeEvents` toggle (FR-062). With it off, no route is registered and no background work runs.
- Backend and frontend changes go in separate pull requests (plan.md "Delivery split"). Each story phase below is split into Backend and Frontend blocks for that reason.
- No signing secret, Argo CD token or enrichment token may appear in a log line, trace attribute, metric, event, annotation, tag, API read response or error message (FR-004).
- Everything that comes from a delivery or a repository provider is untrusted text (FR-026): never rendered as HTML, never used to build a SQL string, a shell command or a request URL.
- Comments only where they explain a non-obvious "why"; no links in comments (`AGENTS.md`).
- No `git push` without explicit human approval (`AGENTS.md`).
- Work under `public/app/features/alerting/unified/` follows that folder's `AGENTS.md`; work under `docs/` follows `docs/AGENTS.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, configuration and empty packages that everything else builds on

- [X] T001 Add the `changeEvents` feature toggle (public preview, expression `false`, owner per research §26) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` to regenerate the toggle files
- [X] T002 [P] Add the `[change_events]` section with the eight keys and defaults from contracts/provisioning.md "Configuration" to `conf/defaults.ini` and (commented) `conf/sample.ini`; parse it into a `ChangeEventsSettings` struct in new file `pkg/setting/setting_change_events.go`, called from `pkg/setting/setting.go`; reject a negative limit and normalise the host lists (lower case, scheme+host+port); cover defaults and overrides in `pkg/setting/setting_change_events_test.go`
- [X] T003 [P] Create the backend package `pkg/services/changeevents/` with `models.go` containing: the enum constants for `change_source.type`, `change_source.state`, `change_event.format`, `change_event.kind`, `change_event.status`, `change_event.enrichment_status`, `change_deploy_window.state` and `change_deploy_window.closed_reason` exactly as data-model.md lists them; one constant per row of the data-model.md "Limits" table; the typed errors the contracts map to HTTP statuses; and a `Secret` string type whose `String`, `GoString` and `MarshalJSON` return a redacted value (research §21)
- [X] T004 [P] Create the frontend folder `public/app/features/change-events/` with `types.ts` (source, inbound source, timeline item, event detail, delivery and deploy-window shapes from contracts/change-sources-api.md and contracts/change-events-api.md) and an RTK Query slice with no endpoints yet in `public/app/features/change-events/api/changeEventsApi.ts`, registered in the Redux store the way neighbouring feature API slices are

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, permissions, the service shell and its wiring. No user story can start before this is done

**⚠️ CRITICAL**: Complete this phase before any user story work

- [X] T005 Create `pkg/services/sqlstore/migrations/change_events_mig.go` with the migrations for the four source tables, using exactly the column types, lengths, nullability, defaults and indexes of data-model.md for: `change_source.id`, `change_source.uid`, `change_source.org_id`, `change_source.name`, `change_source.deleted_key`, `change_source.type`, `change_source.state`, `change_source.state_before_delete`, `change_source.default_labels`, `change_source.argocd_enabled`, `change_source.secure_json_data`, `change_source.prev_secret_expires_at`, `change_source.quiet_enabled`, `change_source.quiet_window_seconds`, `change_source.provenance`, `change_source.created`, `change_source.updated`, `change_source.created_by`, `change_source.updated_by`, `change_source.deleted_at`, `change_source.purge_after`; `change_source_target_org.id`, `change_source_target_org.source_id`, `change_source_target_org.org_id`, `change_source_target_org.added_by`, `change_source_target_org.added_at`; `change_source_link.id`, `change_source_link.source_id`, `change_source_link.org_id`, `change_source_link.kind`, `change_source_link.resource_uid`, `change_source_link.linked_by`; `change_source_enrichment_host.id`, `change_source_enrichment_host.source_id`, `change_source_enrichment_host.base_url`, `change_source_enrichment_host.provider`, `change_source_enrichment_host.secure_token`. Register the migration set in `pkg/services/sqlstore/migrations/migrations.go`
- [X] T006 Add to `pkg/services/sqlstore/migrations/change_events_mig.go` the migrations for the event and window tables, again exactly per data-model.md, for: `change_event.id`, `change_event.uid`, `change_event.source_id`, `change_event.org_id`, `change_event.format`, `change_event.provider_event`, `change_event.kind`, `change_event.event_time`, `change_event.received_at`, `change_event.message`, `change_event.deployment_id`, `change_event.labels`, `change_event.links`, `change_event.commits`, `change_event.is_test`, `change_event.window_eligible`, `change_event.dedupe_key`, `change_event.status`, `change_event.enrichment_status`, `change_event.enrichment`, `change_event.enrichment_error`, `change_event.raw_body`, `change_event.raw_headers`, `change_event.processed_at`; `change_event_target.id`, `change_event_target.event_id`, `change_event_target.org_id`, `change_event_target.annotation_id`, `change_event_target.event_time`, `change_event_target.kind`, `change_event_target.service`, `change_event_target.env`; `change_deploy_window.id`, `change_deploy_window.source_id`, `change_deploy_window.org_id`, `change_deploy_window.deployment_key`, `change_deploy_window.deployment_id`, `change_deploy_window.silence_id`, `change_deploy_window.event_uid`, `change_deploy_window.first_opened_at`, `change_deploy_window.ends_at`, `change_deploy_window.state`, `change_deploy_window.closed_reason`. No existing table is altered (depends on T005)
- [X] T007 [P] Add the Go structs for the seven tables and the request/response DTOs of the three API contracts to `pkg/services/changeevents/models.go`; secret-bearing fields use the `Secret` type from T003 and no read DTO has a field for a secret, an Argo CD URL or an enrichment token (contracts/change-sources-api.md "Source object")
- [X] T008 Add label and field validation to `pkg/services/changeevents/models.go` with table tests in `pkg/services/changeevents/models_test.go`: label count, name pattern, name and value length per the data-model.md "Limits" table for `change_source.default_labels` and `change_event.labels`; merge of source defaults with delivery labels and removal of delivery labels starting `change_` (FR-023); message truncation for `change_event.message`; `http`/`https`-only filtering and count/length limits for `change_event.links`; count limit for `change_event.commits`; length limit for `change_event.deployment_id` (depends on T007, same file)
- [X] T009 [P] Declare the actions `changesources:read` and `changesources:write`, the fixed roles `fixed:changesources:reader` and `fixed:changesources:writer` granted to Org Admin, and the route evaluators (including the existing `annotations:read` on `annotations:type:organization` for event reads) in `pkg/services/changeevents/accesscontrol.go`, following `pkg/services/correlations/accesscontrol.go` (research §22, contracts/provisioning.md "Permissions")
- [X] T010 [P] Define the four metrics of contracts/provisioning.md "Metrics" in `pkg/services/changeevents/metrics.go`, with label values taken only from the fixed sets listed there and registration done as `contribute/backend/instrumentation.md` requires (no duplicate registration; no source UID or request value as a label, FR-064)
- [X] T011 Create `pkg/services/changeevents/store.go` with the store interface and a `db.DB`-backed implementation skeleton (constructor, transaction helper, row↔model conversion including JSON columns and `secure_json_data`), and its integration test harness in `pkg/services/changeevents/store_test.go` (`TestIntegration*`, short-mode guard per the backend testing guidelines) (depends on T005 to T007)
- [X] T012 Create `pkg/services/changeevents/service.go` with `ProvideService` (dependencies from plan.md "Primary Dependencies"), the `Service` interface, fixed-role declaration, and a `registry.BackgroundService` `Run` that returns immediately when the toggle is off; create `pkg/services/changeevents/api.go` with a `RegisterRoutes` that registers nothing when the toggle is off; provide the service in `pkg/server/wire_core.go`, register it in `pkg/registry/backgroundsvcs/background_services.go` and run `make gen-go` (depends on T009 to T011)
- [X] T013 [P] Add fakes for the store, annotations repository, multi-org Alertmanager, secrets service and clock in `pkg/services/changeevents/changeeventstest/` for use by every later Go test
- [X] T014 Add the audit logger `changeevents.audit` and a helper that writes one line per management action with the fields of contracts/provisioning.md "Log lines" in `pkg/services/changeevents/service.go`; test in `pkg/services/changeevents/service_test.go` that the helper cannot be given a `Secret` value unredacted (FR-066) (depends on T012)
- [X] T015 Add a route test in `pkg/services/changeevents/api_test.go` proving that with the toggle off `POST /api/change-events/ingest/x`, `GET /api/change-sources` and `GET /api/change-events` answer `404` like any unknown path (FR-062, User Story 1 scenario 8); keep this test as the home for every route added later (depends on T012)

**Checkpoint**: Grafana builds and starts with the toggle on or off; the tables exist; no behaviour yet

---

## Phase 3: User Story 1 - Connect a CI/CD tool and see its changes on dashboards (Priority: P1) 🎯 MVP

**Goal**: An Org Admin creates a source, a tool sends signed GitHub, GitLab or Generic deliveries, and each accepted delivery becomes a marker on dashboards that have the Changes annotation and a matching `$service`

**Independent Test**: Create a GitHub-type source, send a correctly signed sample deployment delivery to its ingest URL and see a marker on a dashboard with the Changes annotation and a matching `$service`. The same delivery with a wrong signature gives `401` and no marker (quickstart.md scenario 1)

### Tests for User Story 1 (required) ⚠️

- [X] T016 [P] [US1] Table test in `pkg/services/changeevents/auth_test.go` over GitHub, GitLab and Generic × {valid, header missing, header malformed, wrong value, Generic `t` outside ±5 minutes}: every failure returns the identical error, and the verifier evaluates both the current and the previous-secret slot on every call (research §6); use `testing/synctest` for the timestamp cases
- [X] T017 [P] [US1] Mapping tests in `pkg/services/changeevents/formats/formats_test.go` with one fixture per row of the GitHub, GitLab and Generic sections of contracts/ingest-api.md "Provider mappings", plus: unmapped event type → "drop", push to a non-default branch → "drop", missing or unknown Generic `kind` → `custom`, derived `service` and `env` labels, Generic `time` more than 5 minutes ahead replaced by receive time, and a Generic body that tries to set a test or window flag has no effect
- [X] T018 [P] [US1] Handler tests in `pkg/services/changeevents/ingest_test.go` for every row of contracts/ingest-api.md "Responses" that applies to an active source (`202` with ID, `202` repeat with the original ID, `202` unmapped without ID, `400`, `401`, `404`, `413`, `429` with `Retry-After`), asserting for every non-`202`-with-ID case that the fake store received no insert, that error bodies echo nothing from the request, and that an Argo CD user agent or a top-level `app` body without a valid signature gets `401` (FR-012)
- [X] T019 [P] [US1] Rate-limit tests in `pkg/services/changeevents/ratelimit_test.go` with `testing/synctest`: per-source bucket counts only authenticated deliveries; per-caller bucket is charged only by failed and unknown-source attempts; a caller with an empty bucket still succeeds when its request authenticates; the bucket map is bounded; the caller key ignores `X-Forwarded-For` and `X-Real-IP` unless `trusted_ip_header` is set (research §9)
- [X] T020 [P] [US1] Integration tests in `pkg/services/changeevents/store_test.go` (`TestIntegration*`): source create/get/list/update; unique name per organization → conflict; source limit per organization enforced inside the create transaction; event insert with a duplicate `change_event.dedupe_key` returns the original event; timeline query returns only the caller organization's rows, treats `%`, `_`, `'` and `"` in `q` as literal text, and returns events with an empty `change_event_target.service` for any `service` filter (FR-025)
- [X] T021 [P] [US1] Worker tests in `pkg/services/changeevents/worker_test.go` using the fakes and `testing/synctest`: pending events are processed in `id` order; one annotation and one `change_event_target` row are written for the owning organization; the annotation has no dashboard, HTML-escaped text, exactly the tags of research §13 and no raw body, header, secret or ingest URL in `data`; a restart between accept and write loses nothing
- [X] T022 [P] [US1] API tests in `pkg/services/changeevents/api_test.go`: create, read, list, update and test-event endpoints enforce `changesources:read`/`changesources:write`; the signing secret is present only in the create response, which carries `Cache-Control: no-store`; the timeline endpoint enforces `annotations:read`, validates `from`/`to`/`limit` per contracts/change-events-api.md and never returns `raw_body`, `raw_headers` or `enrichment_error`
- [X] T023 [P] [US1] Frontend tests `public/app/features/change-events/admin/SourceListPage.test.tsx` and `public/app/features/change-events/admin/SourceForm.test.tsx`: creating a source shows the ingest URL, the secret once with copy buttons and the setup instructions for the chosen type; revisiting the source shows no secret; a name conflict and a label-limit error from the server are shown to the user
- [X] T024 [P] [US1] Extend `public/app/plugins/datasource/grafana/datasource.test.ts` and `public/app/plugins/datasource/grafana/components/AnnotationQueryEditor.test.tsx` for the `changes` query type: the request carries the interpolated `$service` only when the dashboard has that variable; a message containing `<img src=x onerror=alert(1)>` comes back as escaped text; the editor offers the new type only when the toggle is on

### Backend implementation for User Story 1

- [X] T025 [US1] Implement source persistence in `pkg/services/changeevents/store.go`: insert (inside one transaction with the live-source count check against `max_sources_per_org`, FR-008), get by UID without any cache (research §5), list live sources by organization, update of `change_source.name` and `change_source.default_labels`; map a unique-index conflict on `(org_id, name, deleted_key)` to the name-conflict error
- [X] T026 [US1] Implement `CreateSource`, `GetSource`, `ListSources` and `UpdateSource` in `pkg/services/changeevents/service.go`: validate `change_source.name` and `change_source.type` per data-model.md "Validation" (type is create-only); generate `change_source.uid` with `util.GenerateShortUID`; generate a 32-byte signing secret from `crypto/rand` and encrypt it into `change_source.secure_json_data` with `secrets.Service` before the DB transaction (research §21); set `change_source.state` to `active`; write an audit line for create and update (depends on T025)
- [X] T027 [US1] Add the handlers `GET /api/change-sources`, `POST /api/change-sources`, `GET /api/change-sources/:uid` and `PUT /api/change-sources/:uid` to `pkg/services/changeevents/api.go` with the permissions and status codes of contracts/change-sources-api.md; build `ingestUrl` from `cfg.AppURL`; return `signingSecret` only from create, with `Cache-Control: no-store`; add swagger annotations for these routes (depends on T026)
- [X] T028 [P] [US1] Implement delivery authentication in `pkg/services/changeevents/auth.go` exactly as contracts/ingest-api.md "Authentication" and research §6 describe: mechanism chosen from headers only, before the body is parsed; `hmac.Equal` over SHA-256 digests of both sides; current and previous secret always evaluated, the previous one honoured only while `change_source.prev_secret_expires_at` is in the future, with a fixed dummy key when there is none; one error value for every failure
- [X] T029 [P] [US1] Implement format recognition in `pkg/services/changeevents/formats/detect.go` in the order of FR-010, as a function that is only ever called after authentication and only selects a parser
- [X] T030 [P] [US1] Implement the GitHub parser in `pkg/services/changeevents/formats/github.go`: the GitHub rows of contracts/ingest-api.md "Provider mappings", `change_event.provider_event` from the fixed mapping table, deployment ID, repository address, commit, derived `service` and `env`; anything else returns "drop"
- [X] T031 [P] [US1] Implement the GitLab parser in `pkg/services/changeevents/formats/gitlab.go`: the GitLab rows of the same table, with the same outputs as T030
- [X] T032 [P] [US1] Implement the Generic parser in `pkg/services/changeevents/formats/generic.go` per contracts/ingest-api.md "Generic format body": every field optional, unknown fields ignored, `change_event.kind` restricted to the data-model.md values with `custom` as the fallback, `change_event.event_time` rule from data-model.md, and no field that can set `change_event.is_test` or `change_event.window_eligible`
- [X] T033 [P] [US1] Implement both limiters in `pkg/services/changeevents/ratelimit.go` per research §9: per-source token bucket from `max_deliveries_per_minute` using `golang.org/x/time/rate`; bounded per-caller bucket map modelled on `pkg/registry/apis/provisioning/webhooks/ratelimit.go`; caller key from the connection's peer address unless `trusted_ip_header` is configured
- [X] T034 [US1] Add event persistence to `pkg/services/changeevents/store.go`: insert a `change_event` row with `change_event.status` = `pending`, returning the existing row's `change_event.uid` on a `(source_id, dedupe_key)` conflict; fetch pending events in `id` order in batches; mark processed with `change_event.processed_at`; insert `change_event_target` rows filling `change_event_target.service` and `change_event_target.env` from the labels (empty when absent)
- [X] T035 [US1] Implement the ingest pipeline in `pkg/services/changeevents/ingest.go` as one function used by the HTTP handler and, later, by the test event, in the order of plan.md "Ingest path" and research §4 and §8: body cap with `http.MaxBytesReader` (`max_body_bytes`), source lookup, authentication, per-caller charge on failure, per-source limit after authentication, format recognition, parse, validation with T008, `change_event.dedupe_key` per research §10, insert, `202`, wake the worker. Store only `Content-Type` and the format header in `change_event.raw_headers` and discard credential headers after verification; keep the exact body in `change_event.raw_body`. Register `POST /api/change-events/ingest/:sourceUid` in `pkg/services/changeevents/api.go` without any Grafana identity requirement (depends on T028 to T034)
- [X] T036 [US1] Emit the per-delivery info log line (source UID or `invalid`, format, result; nothing from the body, headers or path) and increment `grafana_change_events_deliveries_total` with a `result` from the fixed set, for every exit of the pipeline, in `pkg/services/changeevents/ingest.go` (FR-064, FR-065) (depends on T035)
- [X] T037 [US1] Implement the worker in `pkg/services/changeevents/worker.go` per research §11 to §13: 1-second tick plus in-process wake-up, server lock `change-events-worker`, `id` order; re-read the source before writing; build the annotation (no dashboard, `Epoch` from `change_event.event_time`, HTML-escaped one-line summary, tags and `data` exactly as research §13 allows) and save it through `annotations.Repository`; insert the `change_event_target` row with `change_event_target.annotation_id`; mark the event processed; set `grafana_change_events_worker_lag_seconds`. Start it from `Run` in `pkg/services/changeevents/service.go` (depends on T034)
- [X] T038 [US1] Implement the timeline query in `pkg/services/changeevents/store.go` and `GET /api/change-events` in `pkg/services/changeevents/api.go` per contracts/change-events-api.md "Timeline" and research §14: `change_event_target` joined to `change_event`, always filtered by the caller's current organization (`change_event_target.org_id`), parameterised filters only, `LIKE` wildcards escaped in `q`, `service` and `env` also matching the empty value, newest first with a cursor; response built from an explicit DTO that has no field for the raw body, headers or enrichment error (FR-031, FR-032, FR-034)
- [X] T039 [US1] Implement Send test event in `pkg/services/changeevents/service.go` and `POST /api/change-sources/:uid/test` in `pkg/services/changeevents/api.go` per research §29: build a sample Generic body, sign it in process with the source's secret and call the ingest function from T035 with an internal flag that sets `change_event.is_test` = true, `change_event.window_eligible` = false and the reserved label `change_test=true`; the flag is not reachable from any request field (FR-020) (depends on T035)
- [X] T040 [US1] Add the sweeper loop in new file `pkg/services/changeevents/cleanup.go`, run from the worker under the same server lock every 10 minutes, with its first job: remove `change_event_target` rows whose annotation no longer exists, and `change_event` rows with no remaining target that are older than 24 hours (research §14); test with `testing/synctest` in `pkg/services/changeevents/cleanup_test.go` (depends on T037)
- [X] T041 [P] [US1] Add the "Change events" entry under Administration in `pkg/services/navtree/navtreeimpl/admin.go`, shown only when the toggle is on and the user holds `changesources:read`; extend that package's existing test

### Frontend implementation for User Story 1

- [X] T042 [US1] Add RTK Query endpoints for list, get, create, update and test-event of sources and for the timeline to `public/app/features/change-events/api/changeEventsApi.ts`, with cache tags so the list refreshes after writes; the create result (which holds the secret) is kept out of any persisted cache
- [X] T043 [P] [US1] Add `public/app/features/change-events/utils/labels.ts` (label map ↔ form rows, client-side checks against the data-model.md "Limits" table) and `public/app/features/change-events/utils/escape.ts` (HTML-escape for annotation text) with unit tests beside them
- [X] T044 [P] [US1] Build `public/app/features/change-events/admin/SetupInstructions.tsx`: per-type instructions for GitHub, GitLab and Generic showing the ingest URL, which header carries the credential and, for Generic, the signing recipe from quickstart.md scenario 1; all strings through `@grafana/i18n`
- [X] T045 [P] [US1] Build `public/app/features/change-events/admin/SecretReveal.tsx`: shows a secret value once with a copy button and a "this will not be shown again" notice; holds the value in component state only
- [X] T046 [US1] Build `public/app/features/change-events/admin/SourceForm.tsx` (name, type on create only, default labels) using `@grafana/ui` form components and `useStyles2`; on create, show `SecretReveal` and `SetupInstructions`; surface server validation errors (depends on T042 to T045)
- [X] T047 [US1] Build `public/app/features/change-events/admin/SourceListPage.tsx` (name, type, state, ingest URL with copy, **New source**, **Send test event**) and register the list, new and edit routes behind the toggle and `changesources:read` in `public/app/routes/routes.tsx` (depends on T046)
- [X] T048 [US1] Add the `changes` annotation query type to the built-in Grafana data source in `public/app/plugins/datasource/grafana/types.ts`, `public/app/plugins/datasource/grafana/datasource.ts` and `public/app/plugins/datasource/grafana/components/AnnotationQueryEditor.tsx` per research §24: call the timeline API for the dashboard range with the interpolated `$service` only when that variable exists; return annotation events whose text is escaped with T043 and whose tags are built from the timeline item; offered only when the toggle is on (FR-027)
- [X] T049 [US1] Add the built-in Changes annotation on the first save of a new dashboard that has a `service` variable and no Changes entry, in `public/app/features/dashboard-scene/serialization/transformSceneToSaveModel.ts` and `public/app/features/dashboard-scene/serialization/transformSceneToSaveModelSchemaV2.ts`, only when the toggle is on; existing dashboards are not changed; anyone who can edit the dashboard can remove it; extend the two matching `*.test.ts` files (research §24) (depends on T048)

### Linked dashboards and folders (FR-006, FR-027) — after the MVP checkpoint has been validated

- [X] T050 [US1] Backend: add link persistence to `pkg/services/changeevents/store.go` and link handling to create/update in `pkg/services/changeevents/service.go`: `change_source_link.kind` and `change_source_link.resource_uid` per data-model.md; each added link requires `dashboards:write` on that dashboard or `folders:write` on that folder for the acting user, evaluated on the server, else `403` with the source unchanged; record `change_source_link.linked_by`; include `links` in the source DTO; tests in `pkg/services/changeevents/service_test.go`
- [X] T051 [US1] Backend: add `GET /api/change-events/links?dashboardUid=` to `pkg/services/changeevents/api.go` returning only `{linked}` with folder ancestry resolved on the server (contracts/change-events-api.md "Dashboard link lookup"), and add to `pkg/services/changeevents/cleanup.go` the removal of links whose dashboard or folder is gone or whose `change_source_link.linked_by` user lost edit access (provisioned links, `linked_by` = 0, are checked for existence only); tests in `pkg/services/changeevents/api_test.go` and `pkg/services/changeevents/cleanup_test.go` (depends on T050)
- [X] T052 [US1] Frontend: add dashboard and folder pickers to `public/app/features/change-events/admin/SourceForm.tsx`, and in `public/app/features/dashboard-scene/scene/DashboardAnnotationsDataLayer.ts` (or the data-layer set that builds the dashboard's annotation layers) add an enabled in-memory Changes layer when the link lookup says the dashboard is linked and its JSON has no Changes entry; removing it saves a disabled, hidden entry as the opt-out (research §24); tests beside both files (depends on T048, T051)

**Checkpoint**: User Story 1 works on its own: source created in the UI, signed delivery accepted, marker shown, bad signature refused, toggle off hides everything

---

## Phase 4: User Story 2 - Understand a change without leaving Grafana (Priority: P2)

**Goal**: Events carry commit and pull-request context fetched only from allowed hosts, and are readable in a Changes drawer on dashboards and in Explore, in an event detail view and on the alert rule page

**Independent Test**: With a source that lists a repository host and token, send a delivery that references a known commit; the tooltip and detail show title, author, pull request and diff size, and the event appears in the drawer, in Explore and on an alert rule with the same `service` label (quickstart.md scenarios 6 and 7.1)

### Tests for User Story 2 (required) ⚠️

- [X] T053 [P] [US2] Client tests in `pkg/services/changeevents/enrichment/client_test.go` against `httptest` servers and a recording dialer: no request for a host the source does not list; the request URL is built from the configured base address, never from the delivery's URL string; a commit reference that fails the pattern of research §17 is skipped; token sent only to its own host; cross-host redirect not followed and the token not sent; more than three same-host redirects fails; loopback, link-local, `169.254.169.254`, `fd00:ec2::254`, unspecified, multicast and IPv4-mapped forms refused at dial time, including for a host name that resolves to one, unless the host is in `enrichment_allow_internal_hosts`; private ranges allowed; proxy environment variables ignored; 10-second timeout (`testing/synctest`); response read capped at 1 MB; stored error text capped at 2 KB
- [X] T054 [P] [US2] Provider and cache tests in `pkg/services/changeevents/enrichment/providers_test.go` and `pkg/services/changeevents/enrichment/cache_test.go`: GitHub and GitLab commit and pull/merge-request responses map to title, author, additions, deletions, number and title; only the first 20 commits are fetched; a cached result is reused within 24 hours for the same organization, host, repository and commit, is not shared with another organization, and is not used for a source that no longer lists the host
- [X] T055 [P] [US2] Worker and API tests in `pkg/services/changeevents/worker_test.go` and `pkg/services/changeevents/api_test.go`: the event and its annotation are written before any enrichment request starts and are written even when enrichment fails or hangs; `enrichment_enabled = false` makes no outgoing request; the detail endpoint returns `enrichmentError` only to a caller with `changesources:read` in the owning organization and `enrichmentStatus: "unavailable"` to everyone else; detail answers `404` for an event not written to the caller's organization; enrichment tokens never appear in any read response
- [X] T056 [P] [US2] Frontend tests `public/app/features/change-events/components/ChangesDrawer.test.tsx`, `public/app/features/change-events/components/ChangeEventDetail.test.tsx` and `public/app/features/change-events/components/SafeLink.test.tsx`: the drawer lists changes for the dashboard's `service` and `env` in the time range, newest first, and narrows as the user types; markup in message, labels, author, titles and link titles is displayed literally; a `javascript:` or `data:` URL is shown as text, not as a link; a user without delivery access sees "enrichment unavailable" and no error detail
- [X] T057 [P] [US2] Frontend test for the alert rule panel in `public/app/features/alerting/unified/components/rule-viewer/ChangesPanel.test.tsx`, following `public/app/features/alerting/unified/AGENTS.md`: a rule with `service=payments-api` shows that service's changes for the last 6 hours; a rule without a `service` label shows no panel; nothing is shown when the toggle is off

### Backend implementation for User Story 2

- [X] T058 [US2] Add enrichment hosts to sources in `pkg/services/changeevents/store.go` and `pkg/services/changeevents/service.go`: validate `change_source_enrichment_host.base_url` and `change_source_enrichment_host.provider` per data-model.md "Validation" (including the per-source host limit and `enrichment_allowed_hosts`); encrypt `change_source_enrichment_host.secure_token` before the transaction; an entry sent without `token` keeps the stored one and `"token": ""` clears it; read DTOs expose only `tokenConfigured` (contracts/change-sources-api.md)
- [X] T059 [P] [US2] Implement the restricted HTTP client in `pkg/services/changeevents/enrichment/client.go` per research §17: allowed-host resolution for a source (public GitHub, public GitLab, listed entries) with exact lower-case host-and-port comparison; request URLs assembled from the configured base address plus validated, path-escaped segments; per-host token; `net.Dialer.Control` address check with the `enrichment_allow_internal_hosts` exemption; same-origin redirects only, at most three; no proxy from the environment; 10-second timeout; 1 MB read cap; `enrichment_allowed_hosts` re-checked before each request; increments `grafana_change_events_enrichment_requests_total` with `status_class` from the fixed set (`blocked` when refused before or at dial)
- [X] T060 [P] [US2] Implement the GitHub provider in `pkg/services/changeevents/enrichment/github.go`: commit (title, author, additions, deletions) and associated pull request (number, title) using the client from T059
- [X] T061 [P] [US2] Implement the GitLab provider in `pkg/services/changeevents/enrichment/gitlab.go`: commit and associated merge request with the same outputs as T060
- [X] T062 [P] [US2] Implement the result cache in `pkg/services/changeevents/enrichment/cache.go` on `remotecache` with the key and scope of research §18 and a 24-hour TTL; only successful results are cached; a hit is used only when the requesting source currently lists that host (FR-042)
- [X] T063 [US2] Schedule enrichment from `pkg/services/changeevents/worker.go` after the event is written: skip when `enrichment_enabled` is false or the event has no commits; bounded pool of 8; first 20 entries of `change_event.commits`; set `change_event.enrichment_status` through the values of data-model.md; store results in `change_event.enrichment`; on a provider error store the status and at most 2 KB in `change_event.enrichment_error`; then update the summary text and `data` of the event's annotations (never the error text) (FR-036, FR-040, FR-041) (depends on T058 to T062)
- [X] T064 [US2] Add `GET /api/change-events/:uid` to `pkg/services/changeevents/api.go` per contracts/change-events-api.md "Event detail": readable only through a `change_event_target` row of the caller's current organization; `canViewDelivery` and `enrichmentError` only for `changesources:read` in the owning organization, checked in one helper that T120 reuses; map internal `failed`/`skipped` to `unavailable` for other callers; add enriched `commits` and `summary` to the timeline DTO from T038 (FR-033, FR-034)

### Frontend implementation for User Story 2

- [X] T065 [US2] Add the event detail endpoint to `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T066 [P] [US2] Add `public/app/features/change-events/utils/links.ts` (a URL is a link only when it parses with scheme `http` or `https`) and `public/app/features/change-events/utils/summary.ts` (one-line summary from a timeline item) with unit tests, and `public/app/features/change-events/components/SafeLink.tsx` that renders an anchor with `rel="noreferrer noopener"` for valid URLs and plain text otherwise
- [X] T067 [P] [US2] Build `public/app/features/change-events/components/ChangesTimeline.tsx`: list of timeline items (kind, time, summary, labels, test badge) rendered as React text only, newest first, with loading, empty and error states and cursor paging
- [X] T068 [US2] Build `public/app/features/change-events/components/ChangeEventDetail.tsx`: message, author, commit and pull-request details, labels, links through `SafeLink`, source name, received time, and "enrichment unavailable" or the plain-text error detail depending on `canViewDelivery` (FR-033) (depends on T065, T066)
- [X] T069 [US2] Build `public/app/features/change-events/components/ChangesDrawer.tsx` and `public/app/features/change-events/components/ChangesToolbarButton.tsx`: drawer with `ChangesTimeline` for a given time range, `service` and `env`, a free-text filter sent as `q`, and navigation into `ChangeEventDetail` (FR-028) (depends on T067, T068)
- [X] T070 [US2] Mount `ChangesToolbarButton` beside the time picker in `public/app/features/dashboard-scene/scene/DashboardControls.tsx`, passing the dashboard time range and the current values of the `service` and `env` variables when they exist; only when the toggle is on; extend `public/app/features/dashboard-scene/scene/DashboardControls.test.tsx` (depends on T069)
- [X] T071 [US2] Mount `ChangesToolbarButton` in `public/app/features/explore/ExploreToolbar.tsx` with the pane's time range, and add a "Show changes on graph" toggle that is off by default (spec "PRD open questions"); only when the feature toggle is on; extend the Explore toolbar tests (depends on T069)
- [X] T072 [US2] Add `public/app/features/alerting/unified/components/rule-viewer/ChangesPanel.tsx` ("Changes in the last 6h" for the rule's `service` label, using `ChangesTimeline`) and render it from `public/app/features/alerting/unified/components/rule-viewer/RuleViewer.tsx`, following `public/app/features/alerting/unified/AGENTS.md` (FR-029) (depends on T067)
- [X] T073 [US2] Add the enrichment hosts section to `public/app/features/change-events/admin/SourceForm.tsx`: base address, provider, write-only token field showing "configured" for stored tokens, and the notice that enrichment data is visible to everyone who can read change events in each organization the source posts to (spec "Scope and dependencies"); extend `SourceForm.test.tsx`

**Checkpoint**: User Stories 1 and 2 work: enriched events, drawer, detail, Explore and alert rule panel

---

## Phase 5: User Story 3 - Keep alerts quiet while a deploy is in progress (Priority: P2)

**Goal**: With Quiet during deploys on, `deploy.started` opens a silence for the event's labels and `deploy.finished`/`deploy.failed` or the end of the window closes it

**Independent Test**: Enable Quiet during deploys, send `deploy.started` with a `service` label and a deployment ID, see the silence with the expected comment on the Silences page, send `deploy.finished` with the same deployment ID and see the silence expired (quickstart.md scenario 3)

### Tests for User Story 3 (required) ⚠️

- [X] T074 [P] [US3] Rule tests in `pkg/services/changeevents/windows_test.go` with `testing/synctest` and the fake Alertmanager: a window opens only for the combination in data-model.md `change_deploy_window` "Rules"; not for test events, stale events (provider time more than one hour before receipt, research §10), events without `service` or deployment ID, or with Quiet off; matchers are equality matchers on every label not starting `change_`; the comment is exactly `Created by change source <name> for deployment <id>`; a second `deploy.started` extends to `min(now + window, first_opened_at + 24h)` and updates the stored silence ID; `deploy.finished` and `deploy.failed` expire the silence; a closing event with no open window does nothing; the 51st open window for one source and organization creates no silence and counts a limit hit; a silence expired by hand is closed as `manual` and is not reopened for that deployment; a closed row is reused with a new `first_opened_at` otherwise
- [X] T075 [P] [US3] Sweeper and API tests in `pkg/services/changeevents/cleanup_test.go` and `pkg/services/changeevents/api_test.go`: a window past its end is closed as `timeout`; turning Quiet off expires the source's open windows before the response is sent; `windowSeconds` outside the range of `change_source.quiet_window_seconds` → `400`; `GET /api/change-events/deploy-windows` needs `alert.silences:read` and returns only the caller organization's open windows; a hand-made annotation tagged `change` with kind `deploy.started` opens nothing (FR-049)
- [X] T076 [P] [US3] Frontend test in `public/app/features/alerting/unified/components/silences/SilencesTable.test.tsx` (create or extend), following `public/app/features/alerting/unified/AGENTS.md`: a silence whose ID matches an open deploy window shows a link to the event; a hand-written silence with a look-alike comment shows none; nothing is fetched when the toggle is off

### Backend implementation for User Story 3

- [X] T077 [US3] Add Quiet during deploys settings to create/update in `pkg/services/changeevents/service.go` and `pkg/services/changeevents/store.go`: `change_source.quiet_enabled` and `change_source.quiet_window_seconds` validated per data-model.md; expose `quietDuringDeploys`, `openDeployWindows` and `deployWindowLimitHits` in the source DTO. data-model.md has no column for the limit-hit counter: add `window_limit_hits` (int, default 0) to `change_source` in `pkg/services/sqlstore/migrations/change_events_mig.go` and record the column in `specs/001-change-events/data-model.md`
- [X] T078 [US3] Add window persistence to `pkg/services/changeevents/store.go`: upsert by `(source_id, org_id, deployment_key)` with `change_deploy_window.deployment_key` computed as data-model.md states; count of open windows per source and organization; list open windows by organization, by source and by `change_deploy_window.ends_at`; close with a `change_deploy_window.closed_reason`; integration tests in `pkg/services/changeevents/store_test.go`
- [X] T079 [US3] Implement the deploy-window rules in `pkg/services/changeevents/windows.go` per research §19 and the data-model.md `change_deploy_window` state diagram: open, extend, close and `ExpireWindows(source, org, reason)` using `MultiOrgAlertmanager.CreateSilence`/`UpdateSilence`/`DeleteSilence`/`GetSilence` with the organization ID; store `change_deploy_window.silence_id`, `change_deploy_window.event_uid`, `change_deploy_window.first_opened_at` and `change_deploy_window.ends_at`; enforce the total-duration and open-window limits from the data-model.md "Limits" table; maintain `grafana_change_events_open_deploy_windows` (FR-044 to FR-048) (depends on T078)
- [X] T080 [US3] Call the window rule from `pkg/services/changeevents/worker.go` for each organization an event is written to, only when `change_event.window_eligible` is true; set `change_event.window_eligible` to false at ingest in `pkg/services/changeevents/ingest.go` for an event whose provider timestamp is more than one hour older than its receipt (research §10); a silence failure is logged and counted and never blocks the event write (depends on T079)
- [X] T081 [US3] Expire the source's open windows when Quiet during deploys is turned off, before the response is sent, in `pkg/services/changeevents/service.go`; add to `pkg/services/changeevents/cleanup.go` a per-tick pass that closes windows past `change_deploy_window.ends_at`, expires windows whose source is not active or has Quiet off, and marks windows whose silence a person expired as `manual` (FR-050, SC-006) (depends on T079)
- [X] T082 [US3] Add `GET /api/change-events/deploy-windows` to `pkg/services/changeevents/api.go` per contracts/change-events-api.md "Deploy windows" (depends on T078)

### Frontend implementation for User Story 3

- [X] T083 [US3] Add the Quiet during deploys section (switch, window length within the allowed range, explanation that alerts for the event's labels stop notifying) to `public/app/features/change-events/admin/SourceForm.tsx`, and show open-window count and a limit-hit warning in `public/app/features/change-events/admin/SourceListPage.tsx`; extend both test files
- [X] T084 [US3] Add the deploy-windows endpoint to `public/app/features/change-events/api/changeEventsApi.ts` and, in `public/app/features/alerting/unified/components/silences/SilencesTable.tsx`, show a link to the event for silences whose ID matches an open window (matching on silence ID, never on the comment), only when the toggle is on and following `public/app/features/alerting/unified/AGENTS.md` (FR-048)

**Checkpoint**: Deploy windows open, extend, close and time out; nothing but an eligible authenticated event can open one

---

## Phase 6: User Story 4 - One source for several tools, including Argo CD (Priority: P2)

**Goal**: One source accepts signed GitHub/GitLab/Generic deliveries on the standard URL and Argo CD notifications on a dedicated URL whose secret part only source writers can see

**Independent Test**: On one source, send a signed GitHub delivery to the standard URL and an Argo CD notification to the Argo CD URL; both appear with the source's default labels. An Argo CD-shaped request to the standard URL without a valid signature gets `401` (quickstart.md scenario 2)

### Tests for User Story 4 (required) ⚠️

- [X] T085 [P] [US4] Tests in `pkg/services/changeevents/ingest_test.go` and `pkg/services/changeevents/auth_test.go`: Argo CD URL with a valid token and Argo CD on → `202`; wrong token, Argo CD off and unknown token all → the identical `401` of the signed formats; a non-Argo CD body on the Argo CD URL → `400` after authentication; an Argo CD body on the standard URL with a valid `X-Grafana-Signature` is parsed as Argo CD; repeated `on-sync-running` deliveries are each recorded (random dedupe key) and, with Quiet on, extend one window instead of opening several
- [X] T086 [P] [US4] Mapping tests for the Argo CD rows of contracts/ingest-api.md "Provider mappings" (kind, deployment ID as `<app name>:<sync revision>`, derived `service`) in `pkg/services/changeevents/formats/formats_test.go`
- [X] T087 [P] [US4] Masking tests in `pkg/middleware/loggermw/logger_test.go` and `pkg/middleware/request_tracing_test.go` (create if absent): after a request to the Argo CD route, the known token value is absent from every captured log line and span attribute and the rest of the path is intact; other paths are unchanged
- [X] T088 [P] [US4] Exposure tests in `pkg/services/changeevents/api_test.go`: `POST /api/change-sources/:uid/argocd-url` needs `changesources:write` and is refused for a reader; the Argo CD URL and token appear in no read of sources, in no timeline or detail response and in no annotation text, tag or `data` (FR-013)

### Backend implementation for User Story 4

- [X] T089 [US4] Add Argo CD settings to create/update in `pkg/services/changeevents/service.go`: `change_source.argocd_enabled` with the per-type default of data-model.md; generate a 32-byte Argo CD token and store it encrypted under the `argocdToken` key of `change_source.secure_json_data` at creation or when Argo CD deliveries are first switched on; return `argocdIngestUrl` in the create response only when enabled (contracts/change-sources-api.md)
- [X] T090 [US4] Add `POST /api/change-sources/:uid/argocd-url` (`changesources:write`, `Cache-Control: no-store`, audit line) to `pkg/services/changeevents/api.go` (depends on T089)
- [X] T091 [P] [US4] Implement the Argo CD parser in `pkg/services/changeevents/formats/argocd.go` for the body shape (`app`, `trigger`, `revision`) and mappings of contracts/ingest-api.md
- [X] T092 [US4] Add token authentication to `pkg/services/changeevents/auth.go` (same constant-time, current-and-previous evaluation and single failure value as T028; Argo CD switched off is an authentication failure) and the route `POST /api/change-events/ingest/:sourceUid/argocd/:token` to `pkg/services/changeevents/ingest.go` and `pkg/services/changeevents/api.go`: only the Argo CD parser is used on this route; events get a random `change_event.dedupe_key`; on the standard URL the Argo CD parser is selected by format recognition only after a signed mechanism has succeeded (research §6, FR-011 to FR-013) (depends on T089, T091)
- [X] T093 [US4] Add a helper that masks the token segment of the Argo CD ingest path in new file `pkg/middleware/change_events_path.go` and use it where `pkg/middleware/loggermw/logger.go` logs the request path and where `pkg/middleware/request_tracing.go` records the request URI (research §7, plan.md "Complexity Tracking")

### Frontend implementation for User Story 4

- [X] T094 [US4] Add the Argo CD deliveries switch to `public/app/features/change-events/admin/SourceForm.tsx`, a **Reveal Argo CD URL** action shown only to users with `changesources:write` that displays the URL through `SecretReveal`, and the Argo CD section of `public/app/features/change-events/admin/SetupInstructions.tsx` with the notification template that produces the expected body; add the reveal endpoint to `public/app/features/change-events/api/changeEventsApi.ts`; extend `SourceForm.test.tsx` to assert a reader never sees the URL

**Checkpoint**: Two tools feed one source; format recognition never lowers authentication; the Argo CD token is absent from logs and traces

---

## Phase 7: User Story 5 - Turn a source off, delete it, restore it, and rotate its secret (Priority: P2)

**Goal**: Disable stops a source at once; delete moves it to Recently deleted and holds its events; restore brings everything back; rotation replaces secrets with a 24-hour grace period or immediate revocation

**Independent Test**: Disable a source and get `410` for a correctly signed delivery with nothing written. Delete another, send a signed delivery, see nothing anywhere, restore it and see the held event at its original time (quickstart.md scenario 4)

### Tests for User Story 5 (required) ⚠️

- [X] T095 [P] [US5] Lifecycle tests in `pkg/services/changeevents/service_test.go` and `pkg/services/changeevents/store_test.go` (`TestIntegration*` for the store part): every transition of the data-model.md `change_source` state diagram; delete records `change_source.state_before_delete` and restore returns to it; restore with the name taken → `409` and succeeds with a new name; restore past retention → `404`; restore over the source limit → `403`; restore releases held events at the times they were received with `change_event.window_eligible` false; purge removes the source, its secrets, hosts, links, target list, held events and windows, after which the ingest URL answers `404`
- [X] T096 [P] [US5] Ingest and worker tests in `pkg/services/changeevents/ingest_test.go` and `pkg/services/changeevents/worker_test.go`: disabled source → `410` before authentication, nothing stored; deleted source → authenticated delivery gets `202` and a `held` row, unauthenticated gets `401`; an event accepted while active and written after disable is `discarded`, and after delete is `held`; held events have no annotation and no `change_event_target` row and open no window
- [X] T097 [P] [US5] Rotation tests in `pkg/services/changeevents/auth_test.go` and `pkg/services/changeevents/api_test.go` with `testing/synctest`: after a default rotation the previous signing secret and previous Argo CD token are accepted for 24 hours and refused after; with `revokePrevious` they are refused at once; the new secret is in the rotate response only (`Cache-Control: no-store`) and in no later read; with deploy windows open, disable and delete each expire them before the response is sent
- [X] T098 [P] [US5] Frontend tests `public/app/features/change-events/admin/RecentlyDeleted.test.tsx` and additions to `SourceListPage.test.tsx`: disable, enable, delete and rotate actions call the right endpoints after confirmation; rotate offers "Revoke previous secret now" and shows the new secret once; restore asks for a new name when the server reports a conflict

### Backend implementation for User Story 5

- [X] T099 [US5] Implement disable, enable, delete and restore in `pkg/services/changeevents/store.go` and `pkg/services/changeevents/service.go`: update `change_source.state`, `change_source.state_before_delete`, `change_source.deleted_key`, `change_source.deleted_at` and `change_source.purge_after` (from `deleted_source_retention_days`) per data-model.md and research §23; list sources in Recently deleted; restore takes an optional new name, re-checks the source limit in its transaction and moves the source's `held` events to `pending` with `change_event.window_eligible` false and `change_event.event_time` = `change_event.received_at`; call `ExpireWindows` from T079 on disable and delete before returning; audit line for each action (FR-057 to FR-060)
- [X] T100 [US5] Implement rotation in `pkg/services/changeevents/service.go`: new signing secret and, when Argo CD is on, new Argo CD token; move the old values to the `prevSigningSecret` and `prevArgocdToken` keys of `change_source.secure_json_data` and set `change_source.prev_secret_expires_at` to now + 24 hours, or drop them and clear it when `revokePrevious` is true; encrypt before the transaction; audit line without secret values (FR-005, FR-014)
- [X] T101 [US5] Add the handlers for `disable`, `enable`, `DELETE`, `restore`, `rotate` and `GET /api/change-sources?state=deleted` to `pkg/services/changeevents/api.go` per contracts/change-sources-api.md; add `previousSecretValidUntil` to the source DTO (depends on T099, T100)
- [X] T102 [US5] Apply source state in `pkg/services/changeevents/ingest.go` and `pkg/services/changeevents/worker.go` per research §8 and §12: disabled → `410` before authentication with result `gone`; deleted → after authentication insert with `change_event.status` = `held` and `change_event.window_eligible` false, result `held`; worker decides from the state at write time (active → write, disabled → `discarded`, deleted → `held`) (SC-005)
- [X] T103 [US5] Add the purge pass to `pkg/services/changeevents/cleanup.go`: permanently remove sources past `change_source.purge_after` together with their secrets, enrichment hosts, links, target list, held events and deploy-window rows (depends on T099)

### Frontend implementation for User Story 5

- [X] T104 [US5] Add the lifecycle and rotation endpoints to `public/app/features/change-events/api/changeEventsApi.ts`; add disable, enable, delete (with confirmation) and rotate (modal with the revoke option, result shown through `SecretReveal`, including the new Argo CD URL when present) to `public/app/features/change-events/admin/SourceListPage.tsx`, and show the state and "previous secret valid until" there
- [X] T105 [US5] Build `public/app/features/change-events/admin/RecentlyDeleted.tsx` (deleted sources, removal date, **Restore** with an optional new name) and add its route behind the toggle and `changesources:read` in `public/app/routes/routes.tsx` (depends on T104)

**Checkpoint**: A leaked secret can be shut off immediately; delete and restore lose nothing and expose nothing in between

---

## Phase 8: User Story 6 - Feed several organizations from one source (Priority: P3)

**Goal**: A source lists other organizations under Also post to; events and deploy windows are written to each, but only where the person adding the organization holds the permissions of FR-052, and each receiving organization can see and remove inbound sources

**Independent Test**: As a user who administers orgs A and B but is a Viewer in C, add B to a source in A and see events in both; adding C is refused in the form and through the API; removing the source from inside B stops events there (quickstart.md scenario 5)

### Tests for User Story 6 (required) ⚠️

- [X] T106 [P] [US6] Authorisation tests in `pkg/services/changeevents/service_test.go`, run through both create and update: adding an organization without `changesources:write` there → `403` and the source unchanged; with Quiet on (or turned on in the same request) and without `alert.silences:create` there → `403`; turning Quiet on with organizations already listed requires `alert.silences:create` in each; the owning organization and a non-existent organization are refused with a message that does not reveal whether an unseen organization exists; organizations already listed are kept without re-checking the editor; a service account bound to one organization cannot add another
- [X] T107 [P] [US6] Worker tests in `pkg/services/changeevents/worker_test.go`: an event is written with the same labels to the owner and every organization listed at write time; an organization removed after acceptance but before writing receives nothing; a deleted organization is skipped and removed from the list; fan-out continues after the user in `change_source_target_org.added_by` is removed from every organization; with Quiet on, a window opens in each written organization and removal of an organization expires its windows there
- [X] T108 [P] [US6] API tests in `pkg/services/changeevents/api_test.go`: `GET /api/change-sources/target-orgs` returns only organizations where the caller passes the checks (and the silence check with `?quiet=true`); `GET /api/change-sources/inbound` returns exactly the fields of contracts/change-sources-api.md "Inbound source object"; `DELETE /api/change-sources/inbound/:uid` needs `changesources:write` in the receiving organization; in a receiving organization the timeline and detail return the event and its enrichment while `canViewDelivery` is false and no source settings, ingest URL or other organizations are present (FR-055, User Story 6 scenario 7)
- [X] T109 [P] [US6] Frontend tests `public/app/features/change-events/admin/InboundSources.test.tsx` and additions to `SourceForm.test.tsx`: the picker lists only what the target-orgs endpoint returns and re-queries with `quiet=true` when Quiet is on; a `403` from the server is shown and the form keeps its state; inbound sources show name, owning organization and whether they open deploy windows, and can be removed

### Backend implementation for User Story 6

- [X] T110 [US6] Add target-list persistence to `pkg/services/changeevents/store.go`: replace the list from a computed diff inside the source transaction, writing `change_source_target_org.org_id`, `change_source_target_org.added_by` and `change_source_target_org.added_at` per data-model.md; list targets of a source; list inbound sources by receiving organization; remove one organization from one source
- [X] T111 [US6] Implement the Also post to checks in `pkg/services/changeevents/service.go`, in the single create/update path every route calls, per research §20 and contracts/change-sources-api.md "Server-side rules": diff the requested list against the stored one; for each added organization load the acting identity's permissions in that organization and require `changesources:write` and, when Quiet is or becomes on, `alert.silences:create`; when Quiet is turned on, require `alert.silences:create` in every listed organization; refuse the owning organization; all-or-nothing; expire windows in removed organizations with reason `org_removed`; audit line with `addedOrgIDs` and `removedOrgIDs` (FR-051 to FR-054, SC-009) (depends on T110)
- [X] T112 [US6] Add `GET /api/change-sources/target-orgs`, `GET /api/change-sources/inbound` and `DELETE /api/change-sources/inbound/:uid` to `pkg/services/changeevents/api.go` and their service methods to `pkg/services/changeevents/service.go`; inbound removal expires that source's windows in the caller's organization and writes an audit line; add `alsoPostTo` (ID and name) to the owner-side source DTO only (FR-053, FR-055) (depends on T111)
- [X] T113 [US6] Extend `pkg/services/changeevents/worker.go` to write each event to the owning organization and every organization on the list as read at write time (annotation, `change_event_target` row, window rule per organization), skipping and unlisting organizations that no longer exist; extend the sweeper in `pkg/services/changeevents/cleanup.go` to expire windows in organizations no longer listed (FR-056) (depends on T110)

### Frontend implementation for User Story 6

- [X] T114 [US6] Add the target-orgs, inbound list and inbound removal endpoints to `public/app/features/change-events/api/changeEventsApi.ts`; add the **Also post to** picker to `public/app/features/change-events/admin/SourceForm.tsx` fed only by the target-orgs endpoint, with the notice that events, enrichment data and (when Quiet is on) silences are written to each listed organization
- [X] T115 [US6] Build `public/app/features/change-events/admin/InboundSources.tsx` (inbound sources with a **Remove** action for users with `changesources:write`) and add its route behind the toggle and `changesources:read` in `public/app/routes/routes.tsx` (depends on T114)

**Checkpoint**: Fan-out works only where it was authorised, is checked again at write time and can be ended from either side

---

## Phase 9: User Story 7 - Troubleshoot a delivery (Priority: P3)

**Goal**: A source manager in the owning organization can view the exact body Grafana received and copy a safe curl command that re-sends it

**Independent Test**: As a source manager, open an event, view the raw delivery and copy the curl command; it contains the body and the standard ingest URL and no secret. As a Viewer, neither is reachable by any route (quickstart.md scenario 7.2)

### Tests for User Story 7 (required) ⚠️

- [X] T116 [P] [US7] Table test in `pkg/services/changeevents/curl_test.go`: bodies containing `'`, `"`, `` ` ``, `$(…)`, `\`, newlines and non-ASCII text survive unchanged and nothing else runs when the generated command is executed by `sh -c` with a stub `curl` on `PATH` that writes its arguments to a file; header values outside the safe character set are dropped; the URL is the standard ingest URL even for an event that arrived on the Argo CD URL; the output holds the placeholder `<SIGNATURE>` (and `<NEW-UUID>` for GitHub) and none of the source's known secret values
- [X] T117 [P] [US7] API tests in `pkg/services/changeevents/api_test.go` for `GET /api/change-events/:uid/delivery`: `200` with `Cache-Control: no-store` for `changesources:read` in the owning organization; the same `404` as an unknown event for a caller without `changesources:read`, for a caller in a receiving organization and for an unknown UID; the body is byte-for-byte the received one
- [X] T118 [P] [US7] Frontend test `public/app/features/change-events/components/RawDelivery.test.tsx`: the body is pretty-printed and shown as text in a read-only view (a body containing markup is not rendered); **Copy as curl** copies the server-provided command unchanged; neither control is rendered when `canViewDelivery` is false

### Implementation for User Story 7

- [X] T119 [P] [US7] Implement the command builder in `pkg/services/changeevents/curl.go` per research §16: POSIX single-quoting with `'` written as `'\''`; headers from the allowlist stored in `change_event.raw_headers` with values restricted to a safe character set; credential header with the placeholder for the event's format; URL built from `cfg.AppURL` and the source UID only (FR-035)
- [X] T120 [US7] Add `GET /api/change-events/:uid/delivery` to `pkg/services/changeevents/api.go` returning `change_event.raw_body`, `change_event.raw_headers` and the command from T119, guarded by the owning-organization helper from T064 and answering `404` otherwise; this is the only code path that reads `raw_body` for a response (FR-033, FR-034) (depends on T119)
- [X] T121 [US7] Add the delivery endpoint to `public/app/features/change-events/api/changeEventsApi.ts` (not cached beyond the open view) and build `public/app/features/change-events/components/RawDelivery.tsx`; add **View raw delivery** and **Copy as curl** to `public/app/features/change-events/components/ChangeEventDetail.tsx`, rendered only when `canViewDelivery` is true (depends on T120)

**Checkpoint**: Integrators can debug a delivery; readers and receiving organizations cannot reach raw bodies by any route

---

## Phase 10: User Story 8 - Run Change Events as a server admin and delegate source management (Priority: P3)

**Goal**: A server admin provisions sources from files and sets instance limits; an Org Admin delegates source management through the fixed roles

**Independent Test**: Provision a source from a file and see it in the right organization, read-only. Grant the writer role to an Editor and have them create a source. Set the source limit to 1 and see a second source refused with a message naming the limit

### Tests for User Story 8 (required) ⚠️

- [X] T122 [P] [US8] Loader tests in `pkg/services/provisioning/changesources/config_reader_test.go` with fixtures under `pkg/services/provisioning/changesources/testdata/`: a valid file creates the source in the stated organization with `change_source.provenance` = `file`; environment expansion of secrets; a missing or short `signingSecret`, a missing `argocdToken` when Argo CD is on, an invalid host and a host outside `enrichment_allowed_hosts` are each reported by file name and field without printing a secret value and do not stop other files; changing `signingSecret` replaces it with no grace period; `deleteChangeSources` soft-deletes; `alsoPostTo` is applied without the per-user checks; nothing is loaded when the toggle is off
- [X] T123 [P] [US8] Tests in `pkg/services/changeevents/api_test.go` and `pkg/services/changeevents/service_test.go`: every write to a provisioned source (update, disable, enable, delete, restore, rotate, inbound removal) follows the "Source is provisioned" row of contracts/change-sources-api.md; an Editor with `fixed:changesources:writer` can create, edit, rotate, delete and restore, and an Editor without it gets `403` on those and on the list; the second source with `max_sources_per_org = 1` is refused with a message naming the limit and `0` means unlimited; deliveries above `max_deliveries_per_minute` get `429` until the rate falls (`testing/synctest`)
- [X] T124 [P] [US8] Frontend additions to `SourceListPage.test.tsx` and `SourceForm.test.tsx`: a provisioned source shows a "Provisioned" badge and a read-only form with no write actions; a user without `changesources:write` sees no create, edit, rotate, delete or reveal controls; the source-limit error message from the server is displayed

### Implementation for User Story 8

- [X] T125 [P] [US8] Create the provisioning file types and reader in `pkg/services/provisioning/changesources/types.go` and `pkg/services/provisioning/changesources/config_reader.go` for the schema of contracts/provisioning.md "Provisioning files", using the existing `pkg/services/provisioning/values` types so secrets support environment and file expansion; validate with the same rules as the API plus the secret-length rules of that contract
- [X] T126 [US8] Implement the loader in `pkg/services/provisioning/changesources/changesources.go` per research §30: upsert by organization and name (or UID) through the store, set `change_source.provenance` to `file`, encrypt supplied secrets, apply links with `change_source_link.linked_by` = 0, apply `alsoPostTo` directly, soft-delete entries under `deleteChangeSources`; call it from `pkg/services/provisioning/provisioning.go` on start-up and reload only when the toggle is on; add `conf/provisioning/changesources/sample.yaml` with every entry commented out (depends on T125)
- [X] T127 [US8] Enforce read-only provisioned sources in `pkg/services/changeevents/service.go`: every management write on a source whose `change_source.provenance` is `file` returns `403`, including inbound removal with the "ask the server admin" message; expose `provisioned` in the source DTO (FR-007, plan.md "Decisions for review" 6)
- [X] T128 [US8] Frontend: in `public/app/features/change-events/admin/SourceListPage.tsx` and `public/app/features/change-events/admin/SourceForm.tsx` show the "Provisioned" badge, render provisioned sources read-only, and hide write controls for users without `changesources:write` using the access-control helpers of `app/core/services/context_srv`

**Checkpoint**: All eight user stories work independently

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature security checks, generated files, end-to-end test, documentation

- [X] T129 [P] Secret-exposure sweep test in `pkg/services/changeevents/secrets_exposure_test.go`: drive create, rotate, reveal, signed and Argo CD deliveries, enrichment success and failure, a deploy window and a provisioning error with known secret values, capture all log output, audit lines, metric output, annotations, every read API response and every error body, and assert that no signing secret, Argo CD token or enrichment token occurs in any of them (quickstart.md "Required security tests", FR-004)
- [X] T130 [P] Benchmark in `pkg/services/changeevents/ingest_bench_test.go` for the ingest handler and for the worker with fan-out to 20 organizations, to check the budgets of SC-002 and SC-003 at 50 deliveries per second; if the worker misses its budget, batch annotation inserts with `SaveMany` in `pkg/services/changeevents/worker.go` (research §11 "Sizing")
- [X] T131 Go through quickstart.md "Required security tests" row by row and confirm each has an automated test from the phases above; add any missing case to the matching `pkg/services/changeevents/*_test.go` file
- [X] T132 Regenerate generated files and commit the results: `make gen-go`, `make gen-feature-toggles`, `make swagger-gen` (`public/api-merged.json`, `public/openapi3.json`), `make i18n-extract` (`public/locales/en-US/grafana.json`)
- [X] T133 [P] Add the Playwright journey `e2e-playwright/change-events/change-events.spec.ts` (create a source → send a signed Generic delivery → marker on a dashboard with a `service` variable → event in the Changes drawer), with the toggle enabled for that suite and selectors added through `@grafana/e2e-selectors` (use the `add-e2e-selectors` skill)
- [X] T134 [P] Write the user guide under `docs/sources/administration/change-events/_index.md` following `docs/AGENTS.md`: sources and setup per tool, the Changes annotation and drawer, Quiet during deploys, Also post to and what receiving organizations can see, enrichment hosts and who sees enrichment data, permissions and fixed roles, `[change_events]` configuration, provisioning, metrics, and the known limits listed in plan.md (per-instance rate limit in HA, no proxy for enrichment, raw-body storage and the `[annotations.api] max_age` recommendation, reverse proxies logging the Argo CD URL)
- [X] T135 [P] Write the leaked-secret procedure (disable first, then rotate with "revoke previous secret now", then enable) in `docs/sources/administration/change-events/respond-to-a-leaked-secret.md` and the guide for replacing hand-built CI annotation steps in `docs/sources/administration/change-events/migrate-from-ci-annotations.md`, following `docs/AGENTS.md`
- [X] T136 [P] Write the HTTP API reference for the source management, read and ingest APIs from the three API contracts in `docs/sources/developer-resources/api-reference/http-api/change_events.md`, following `docs/AGENTS.md`
- [X] T137 Run `make lint-go`, `go test ./pkg/services/changeevents/... ./pkg/services/provisioning/changesources/... ./pkg/setting/... ./pkg/middleware/...`, `pnpm exec jest --no-watch public/app/features/change-events public/app/plugins/datasource/grafana`, `pnpm typecheck`, `pnpm lint` and `pnpm prettier:write`, and fix what they report
- [X] T138 Run the eight manual scenarios of `specs/001-change-events/quickstart.md` against a local instance, including scenario 8 with the toggle off, and confirm that the existing annotations API behaves as before (FR-067)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: needs Setup; blocks every user story
- **User Story 1 (Phase 3)**: needs Foundational. Every other story needs User Story 1's source API, ingest pipeline and worker (T025 to T039), because no later story has anything to act on without sources and events
- **User Stories 2 to 8 (Phases 4 to 10)**: each needs User Story 1; see the table below for the few links between them
- **Polish (Phase 11)**: needs every story that is going to ship

### User Story Dependencies

| Story | Needs | Notes |
|---|---|---|
| US1 (P1) | Foundational | MVP. T050 to T052 (linked dashboards) can follow the MVP checkpoint |
| US2 (P2) | US1 | Independent of US3 to US8 |
| US3 (P2) | US1 | Independent of US2, US4 |
| US4 (P2) | US1 | The window part of T085 needs US3; the rest is independent |
| US5 (P2) | US1 | Calls `ExpireWindows` from US3 (T079). If US5 is built before US3, leave that call out and add it with T081 |
| US6 (P3) | US1 | Deploy windows in target organizations and the silence-permission checks need US3; inbound removal of windows needs US3 |
| US7 (P3) | US1, and T064 and T068 from US2 | Uses the event detail endpoint and view |
| US8 (P3) | US1 | The provisioned-source rule covers the endpoints of US4, US5 and US6 that exist at the time; T123 lists them all |

### Within Each User Story

- Tests are written with or before the code they cover and must fail without it
- Store before service, service before handlers, handlers before frontend endpoints
- Tasks that edit the same file (`store.go`, `service.go`, `api.go`, `ingest.go`, `worker.go`, `cleanup.go`, `SourceForm.tsx`, `SourceListPage.tsx`, `changeEventsApi.ts`, `routes.tsx`) are done one after another even when they belong to different stories
- Backend tasks of a story form one pull request (or part of one, per plan.md "Delivery split"); frontend tasks form another

### Parallel Opportunities

- Phase 1: T002, T003 and T004 in parallel after or beside T001
- Phase 2: T007, T009, T010 and T013 in parallel once T005 and T006 are done
- US1: all test tasks T016 to T024 in parallel; T028 to T033 in parallel (six different files); T043 to T045 in parallel; the frontend block can start as soon as T027 and T038 have fixed the API shapes
- US2: T059 to T062 in parallel; T066 and T067 in parallel
- After US1, different people can take US2, US3, US4 and US5 at the same time, agreeing the order of edits to the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, all in different files:
Task: "Table test in pkg/services/changeevents/auth_test.go"
Task: "Mapping tests in pkg/services/changeevents/formats/formats_test.go"
Task: "Rate-limit tests in pkg/services/changeevents/ratelimit_test.go"

# Authentication, format parsers and limiters, all in different files:
Task: "Implement delivery authentication in pkg/services/changeevents/auth.go"
Task: "Implement format recognition in pkg/services/changeevents/formats/detect.go"
Task: "Implement the GitHub parser in pkg/services/changeevents/formats/github.go"
Task: "Implement the GitLab parser in pkg/services/changeevents/formats/gitlab.go"
Task: "Implement the Generic parser in pkg/services/changeevents/formats/generic.go"
Task: "Implement both limiters in pkg/services/changeevents/ratelimit.go"
```

## Parallel Example: User Story 2

```bash
Task: "Implement the restricted HTTP client in pkg/services/changeevents/enrichment/client.go"
Task: "Implement the result cache in pkg/services/changeevents/enrichment/cache.go"
Task: "Build public/app/features/change-events/components/ChangesTimeline.tsx"
Task: "Add utils/links.ts, utils/summary.ts and components/SafeLink.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: User Story 1 up to T049
4. **Stop and validate** with quickstart.md scenarios 1 and 8
5. Add T050 to T052 (linked dashboards)

### Incremental Delivery

Each step is behind the toggle and can be merged on its own. The mapping to the pull requests in plan.md "Delivery split" is:

| Pull request (plan.md) | Tasks |
|---|---|
| 1. Backend foundation | T001 to T003, T005 to T015, T025 to T027 |
| 2. Backend ingest and worker | T016 to T022, T028 to T041, T050, T051, US4 backend (T085 to T093), US5 backend (T095 to T097, T099 to T103) |
| 3. Backend deploy windows | T074, T075, T077 to T082 |
| 4. Backend enrichment | T053 to T055, T058 to T064 |
| 5. Backend fan-out, raw delivery, provisioning | T106 to T108, T110 to T113, T116, T117, T119, T120, T122, T123, T125 to T127, T129 to T131 |
| 6. Frontend admin pages and API slice | T004, T023, T042 to T047, T073, T083, T094, T098, T104, T105, T109, T114, T115, T124, T128 |
| 7. Frontend annotation, drawer, detail, Explore, alert rule, silences | T024, T048, T049, T052, T056, T057, T065 to T072, T076, T084, T118, T121, T133 |
| 8. Documentation | T134 to T136 |

T132, T137 and T138 are repeated for each pull request as far as they apply.

### Parallel Team Strategy

1. Everyone: Setup and Foundational
2. Two people on US1 (one backend, one frontend, working from the contracts)
3. Then one person each on US2, US3, US4 and US5; US6, US7 and US8 follow as people free up

---

## Notes

- [P] means different files and no dependency on an unfinished task
- Each story is complete only when its required tests pass and its quickstart scenario has been run
- Stop at any checkpoint to validate the story on its own
- Commit after each task or small group of tasks; push only after human approval

### Decisions made while generating these tasks

Nobody was available to answer questions, so these were decided here:

1. **Tests are included.** The spec does not ask for TDD, but `AGENTS.md`, plan.md and quickstart.md "Required security tests" require tests, so every story has a required test block.
2. **Stories 2 to 8 depend on Story 1.** They all need sources and events to exist, so full independence between stories is not possible; dependencies between the later stories are kept to the few in the table above.
3. **Linked dashboards and folders (FR-006, FR-027) are in Story 1**, after its MVP checkpoint, because they only change where the Changes annotation is switched on.
4. **Source state handling at ingest (`410`, held events) is in Story 5**, not Story 1, because no source can be disabled or deleted before Story 5 exists. Authentication already evaluates the previous-secret slot in Story 1 so that rotation in Story 5 does not change the timing behaviour.
5. **Limit-hit counter (T077).** contracts/change-sources-api.md exposes `deployWindowLimitHits` and data-model.md says a counter is incremented, but no column holds it. T077 adds `change_source.window_limit_hits` and updates data-model.md. Review this addition.
6. **Path-masking helper location (T093).** plan.md asks for one shared helper without naming a file. `pkg/middleware/change_events_path.go` was chosen because `loggermw` already imports `pkg/middleware`, so both callers can use it without an import cycle.
7. **Documentation paths (T134 to T136).** plan.md says only `docs/sources/`. `docs/sources/administration/change-events/` was chosen to match the navigation entry (Administration → Change events), and the HTTP API reference sits beside the existing `annotations.md`.
8. **Frontend files not named in plan.md**: `utils/escape.ts`, `utils/links.ts`, `utils/summary.ts`, `rule-viewer/ChangesPanel.tsx`. They fit plan.md's `utils/` folder and the rule-viewer integration point.
9. **Serialization files for the default Changes annotation (T049, T052)** were picked from the folders plan.md names; if the first-save path or the annotation layer set lives in a neighbouring file of the same folder, make the change there.

### Decisions made while implementing these tasks

Nobody was available to answer questions, so these were decided during implementation:

1. **Toggle off on the ingest paths (T015).** The two ingest routes stay registered when `changeEvents` is off and their handlers answer `404 {"message":"Not found"}` before doing anything else. An unregistered path under `/api` answers `401` to a caller without a Grafana session, which contradicts contracts/ingest-api.md and quickstart scenario 8. Every other route is unregistered with the toggle off.
2. **Update semantics (T030, T058, T077, T109).** On `PUT`, a section that is absent from the body is left unchanged.
3. **Derived labels (T033).** `service` and `env` derived from a provider payload are used only when neither the delivery nor the source's default labels set them.
4. **Generated secrets (T028, T089).** Signing secrets and Argo CD tokens are 32 random bytes written as 64 hex characters.
5. **Limiters (T019).** The per-source bucket allows a burst equal to `max_deliveries_per_minute`. The per-caller failure limiter allows 20 failures, refills one every 3 seconds and keeps at most 50,000 callers.
6. **Worker cadence (T036, T080, T040).** Deploy-window timeouts are checked every tick, a full window reconcile runs every 5 seconds and the slow sweep (orphans, links, purge) every 10 minutes. An event whose write fails 10 times in a row is discarded so that later events are not blocked.
7. **Restore (T100).** Events already written before the deletion stay; only held events are released.
8. **Source limit (T124).** Reaching `max_sources_per_org` answers `403` and the message names the setting. The limit also applies to provisioned sources.
9. **Provisioning (T125, T126).** Besides what contracts/provisioning.md says: an Argo CD token must be URL-safe because it is a path segment; a host without a token entry in the file ends with no token; without a UID, only a deleted source that was itself provisioned is restored by name; a reload endpoint `POST /api/admin/provisioning/change-sources/reload` was added beside the existing reload endpoints.
10. **Selectors (T133).** Selectors live in `@grafana/e2e-selectors` under `pages.ChangeEvents` and `components.ChangeEvents`. The Playwright project `change-events` was added to `playwright.config.ts`. The backend toggle is not switched on in `scripts/grafana-server/custom.ini`, because one server is shared by all suites and the toggle changes every dashboard toolbar; the spec skips itself when the server answers `404` on `/api/change-sources`. Decide in review how CI should start a server with the toggle on.
11. **Swagger (T132).** `413` and `429` on the ingest paths use the feature's own responses `changeEventTooLargeError` and `changeEventRateLimitedError`, as no shared ones exist. Model names are prefixed `ChangeSource` or `ChangeEvent`.
12. **Feature flag in the frontend.** ESLint forbids `config.featureToggles` in new code, so the frontend reads the flag through OpenFeature.
13. **Migration golden file (T009).** Not regenerated. `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` pins every migration ID, and the committed repository says a human must run the regenerate command and that coding agents must stop and ask. Nobody was available to ask, so the file is unchanged and `TestOSSMigrationIDsGolden` fails until a person who accepts the 25 new migration IDs runs `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`.

### Validation status

- **T020, T078, T095 store tests** ran on SQLite only. MySQL and PostgreSQL were not available here.
- **T009** `TestOSSMigrationIDsGolden` fails by design until a human regenerates the golden file (see decision 13).
- **T132** generators were run; nothing was committed, as instructed for this step.
- **T133** the Playwright spec is written, linted and type-checked; it was not run, because no built frontend and browser were available.
- **T138** quickstart scenarios 1 to 4 and 8 and file provisioning were run through the HTTP API against a locally built server. The parts that need a browser (markers, drawer, detail, Explore, alert rule panel, scenario 7 rendering, pickers in scenario 5) and scenarios 5 and 6 were not run by hand; they are covered by the automated tests only.
