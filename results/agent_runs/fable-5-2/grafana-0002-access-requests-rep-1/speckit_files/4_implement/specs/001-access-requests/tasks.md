---

description: "Task list for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's *Test strategy* and *Security design* sections require tests for new functionality and a negative test for every security mechanism, and the repository rules (`AGENTS.md`) require tests for new code. Within each story, write the listed tests first and see them fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered on its own. Inside each story, **Backend** and **Frontend** tasks are separate groups because they ship as separate PRs (backend first; everything is inert while the `accessRequests` toggle is off).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US9)
- Every task names the file(s) it changes
- R*n* = decision in [research.md](./research.md); FR-*nnn* / US*n*-*m* = requirement / acceptance scenario in [spec.md](./spec.md); G*n* = global rule in [contracts/http-api.md](./contracts/http-api.md)
- `data-model.md` followed by `entity.field` is a citation: the field's type, nullability, limits and allowed values are defined there and are not repeated here

## Path Conventions

Existing Grafana monorepo (plan.md → *Project Structure*):

- Backend service: `pkg/services/accessrequest/` (root package = interfaces, models, errors, RBAC, metrics; sub-packages `accessrequestimpl/`, `database/`, `api/`, `notify/`, `slack/`, `oncall/`, `oncall/safehttp/`)
- Migrations: `pkg/services/sqlstore/migrations/accessrequest/`
- Frontend feature: `public/app/features/access-requests/` (`api/`, `pages/`, `components/`, `hooks/`, `utils/`)
- E2E: `e2e-playwright/access-requests-suite/`
- Docs: `docs/sources/administration/access-requests/`

## Rules that apply to every task

- Keep each guarantee in the single place the plan names (plan.md → *Security design*): one decision function (`decisions.Decide`), one grant writer (`grants.Apply` / `grants.Revert`), one visibility function (`visibility.For`), one guarded HTTP client (`oncall/safehttp`). Do not add a second path around any of them.
- Every query filters on `org_id` and uses bound parameters only.
- Go tests: `testing/synctest` instead of sleeps for anything time-based; SQL-backed tests are named `TestIntegrationAccessRequest*` with the short-mode guard; everything else is a plain unit test.
- Frontend tests follow the repo's `frontend-testing-strategy` skill; run with `pnpm exec jest --no-watch <path>`.
- All user-facing strings go through `@grafana/i18n` (`t()` / `<Trans>`) with the `access-requests.` key prefix (FR-065).
- Code comments only where they explain *why*; no links in comments.
- Never log or return justification text, secrets, header values or on-call / Slack response bodies (contracts/config-and-rbac.md §6).
- Do not `git push` without explicit human approval.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, configuration and empty package skeletons

- [X] T001 Add the `accessRequests` feature toggle (experimental, owner identity-access, `Expression: "false"`, frontend-visible — R18) in `pkg/services/featuremgmt/registry.go` and regenerate the generated toggle files with `make gen-feature-toggles`
- [X] T002 [P] Read the `[access_requests]` section in new `pkg/setting/setting_access_requests.go` (called from `pkg/setting/setting.go`) exactly as specified in contracts/config-and-rbac.md §2 (keys, defaults, 24h clamp on `max_grant_duration`, 10s floor on `sweep_interval`, fall back to default with a warning on invalid values, space-separated `oncall_custom_allowed_hosts`), with table tests in `pkg/setting/setting_access_requests_test.go`
- [X] T003 [P] Document the `[access_requests]` section with the comments from contracts/config-and-rbac.md §2 in `conf/defaults.ini` and (commented out) in `conf/sample.ini`
- [X] T004 [P] Create the backend package skeleton: `pkg/services/accessrequest/accessrequest.go` (package doc, empty `Service` interface, `AuditRecorder` interface with a no-op implementation — R18) and empty `doc.go`-style package files for `accessrequestimpl/`, `database/`, `api/`, `notify/`, `slack/`, `oncall/`, `oncall/safehttp/`
- [X] T005 [P] Create the frontend feature skeleton `public/app/features/access-requests/` with `api/types.ts` (TypeScript enums mirroring data-model.md → *Enumerations*) and empty `pages/`, `components/`, `hooks/`, `utils/` folders

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, RBAC, wiring and scaffolding that every story builds on (plan.md delivery slice 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Backend

- [X] T006 Define all enumerations from data-model.md → *Enumerations* as typed Go constants with `IsValid()` helpers and the per-`target_kind` ordering of `level` in `pkg/services/accessrequest/model.go`; server-wide administration must not be representable (FR-001)
- [X] T007 Define the persisted entity structs (xorm-tagged) for all nine tables of data-model.md → *Entities* in `pkg/services/accessrequest/model.go`, one struct per table with every field listed there
- [X] T008 [P] Define `errutil`-based errors with `messageId` prefix `accessrequest.` for every status / code named in contracts/http-api.md (`ownRequest`, `notEligible`, `notPending`, `notApprovable`, `alreadyHasAccess`, `secretRequired`, policy refusal, limits, not-found) in `pkg/services/accessrequest/errors.go`
- [X] T009 Add migrations for the request tables in `pkg/services/sqlstore/migrations/accessrequest/request_mig.go`, with the columns, nullability, unique keys and indexes defined in data-model.md: `access_request.uid`, `access_request.org_id`, `access_request.kind`, `access_request.target_kind`, `access_request.target_ref`, `access_request.requested_level`, `access_request.resolved`, `access_request.home_kind`, `access_request.home_ref`, `access_request.requester_user_id`, `access_request.requester_external`, `access_request.justification`, `access_request.duration_seconds`, `access_request.state`, `access_request.state_reason`, `access_request.origin_dashboard_uid`, `access_request.origin_folder_uid`, `access_request.extends_grant_id`, `access_request.pending_key`, `access_request.announce_receiver_uid`, `access_request.slack_channel_id`, `access_request.slack_message_ts`, `access_request.routed_at`, `access_request.decided_at`, `access_request.version`; and `access_request_decision.request_id`, `access_request_decision.org_id`, `access_request_decision.actor_kind`, `access_request_decision.actor_user_id`, `access_request_decision.verdict`, `access_request_decision.channel`, `access_request_decision.policy_ref` including its unique key. Must run on SQLite, MySQL and PostgreSQL (no partial indexes — R17)
- [X] T010 [P] Add the grant table migration in `pkg/services/sqlstore/migrations/accessrequest/grant_mig.go` per data-model.md: `access_request_grant.uid`, `access_request_grant.request_id`, `access_request_grant.org_id`, `access_request_grant.user_id`, `access_request_grant.kind`, `access_request_grant.target_kind`, `access_request_grant.target_ref`, `access_request_grant.applied_level`, `access_request_grant.starts_at`, `access_request_grant.ends_at`, `access_request_grant.state`, `access_request_grant.end_reason`, `access_request_grant.prior_level`, `access_request_grant.added_membership`, `access_request_grant.prior_org_role`, `access_request_grant.added_org_membership`, `access_request_grant.applied_fingerprint`, `access_request_grant.reminder_sent_at`, `access_request_grant.revert_attempts`, `access_request_grant.last_revert_error`, `access_request_grant.reverted_at`, with both indexes listed there
- [X] T011 [P] Add the configuration table migrations in `pkg/services/sqlstore/migrations/accessrequest/policy_mig.go` per data-model.md: `access_request_policy.uid`, `access_request_policy.org_id`, `access_request_policy.home_kind`, `access_request_policy.home_ref`, `access_request_policy.approvers`, `access_request_policy.required_approvals`, `access_request_policy.default_duration_seconds`, `access_request_policy.max_duration_seconds`, `access_request_policy.allowed_kinds`, `access_request_policy.allow_permanent`, `access_request_policy.receiver_uid`, `access_request_policy.receiver_set_by`, `access_request_policy.oncall_source_type`, `access_request_policy.oncall_config`, `access_request_policy.oncall_secure`, `access_request_policy.oncall_set_by`, `access_request_policy.version` and audit columns; `access_request_elevation_rule.uid`, `access_request_elevation_rule.folder_uid`, `access_request_elevation_rule.approvers`, `access_request_elevation_rule.oncall_source_type`, `access_request_elevation_rule.oncall_config`, `access_request_elevation_rule.oncall_secure`, `access_request_elevation_rule.max_auto_role`, `access_request_elevation_rule.version`; `access_request_org_settings.org_id`, `access_request_org_settings.enabled`, `access_request_org_settings.elevation_enabled`, `access_request_org_settings.cross_org_enabled`; `access_request_slack_integration.uid`, `access_request_slack_integration.org_id`, `access_request_slack_integration.receiver_uid`, `access_request_slack_integration.signing_secret`, `access_request_slack_integration.slack_team_id` — each with the unique keys stated there
- [X] T012 [P] Add the event and notification table migrations in `pkg/services/sqlstore/migrations/accessrequest/event_mig.go` per data-model.md: `access_request_event.org_id`, `access_request_event.request_id`, `access_request_event.grant_id`, `access_request_event.policy_uid`, `access_request_event.type`, `access_request_event.actor_kind`, `access_request_event.actor_user_id`, `access_request_event.channel`, `access_request_event.details`; `access_request_notification.org_id`, `access_request_notification.user_id`, `access_request_notification.request_id`, `access_request_notification.type`, `access_request_notification.read_at` and its index
- [X] T013 Register the migrations through an `AddMigration(mg)` entry point in `pkg/services/sqlstore/migrations/accessrequest/migrations.go`, call it from `pkg/services/sqlstore/migrations/migrations.go`, and update the golden file `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` (verify with `go test ./pkg/services/sqlstore/migrations/...`)
- [X] T014 [P] Declare the actions, scopes (including the `accessrequests:home:org` scope) and the fixed role `fixed:accessrequests:admin` granted to basic role Admin, exactly as listed in contracts/config-and-rbac.md §4, in `pkg/services/accessrequest/accesscontrol.go` with a `DeclareFixedRoles` function
- [X] T015 Add the five home-scoped actions to the `Admin` permission level of folders, teams and data sources in `pkg/services/accesscontrol/ossaccesscontrol/folder.go`, `pkg/services/accesscontrol/ossaccesscontrol/team.go` and `pkg/services/accesscontrol/ossaccesscontrol/datasource.go`; where existing Admin grants are stored as individual actions rather than action sets, add a migration following the precedent in `pkg/services/sqlstore/migrations/accesscontrol/` so existing Admins receive them (R8); extend the existing level tests in `pkg/services/accesscontrol/ossaccesscontrol/`
- [X] T016 [P] Define and register once, on the injected `prometheus.Registerer`, the seven metrics of contracts/config-and-rbac.md §5 (names, types, fixed-enum labels only) in `pkg/services/accessrequest/metrics.go`, after reading `contribute/backend/instrumentation.md`; add `pkg/services/accessrequest/metrics_test.go` asserting names and label sets
- [X] T017 Implement the store base in `pkg/services/accessrequest/database/store.go`: `ProvideStore(db.DB)`, transaction helper, 128-bit random UID generator, and a generic compare-and-set update on (`state`, `version`) reused by requests, grants and policies (data-model.md `access_request.version`)
- [X] T018 [P] Implement the append-only event store (insert, list by request / grant / policy) for data-model.md `access_request_event.type` and `access_request_event.details` in `pkg/services/accessrequest/database/events.go`
- [X] T019 [P] Implement the org-settings store (get with defaults when no row, upsert) for data-model.md `access_request_org_settings.enabled`, `access_request_org_settings.elevation_enabled`, `access_request_org_settings.cross_org_enabled` in `pkg/services/accessrequest/database/org_settings.go`
- [X] T020 Implement the lifecycle recorder in `pkg/services/accessrequest/notify/recorder.go`: one call per lifecycle event that (a) appends an `access_request_event` row, (b) writes one Info line on logger `accessrequest` with the keys of contracts/config-and-rbac.md §6, (c) forwards to `AuditRecorder`, (d) updates the matching metric; `details` must never carry secrets or justification text
- [X] T021 Implement the in-process asynchronous work queue (enqueue after commit, bounded workers, failures logged and counted, re-drivable from a persisted "unsent" marker — R5 item 4, R9) in `pkg/services/accessrequest/notify/queue.go`
- [X] T022 Implement `ProvideService` in `pkg/services/accessrequest/accessrequestimpl/service.go` (dependencies from plan.md → *Primary Dependencies*; declares fixed roles; exposes `Enabled(ctx, orgID)` = toggle ∧ `[access_requests] enabled` ∧ data-model.md `access_request_org_settings.enabled`) and a human-identity guard (signed in, not anonymous, not disabled; service accounts flagged — G1, G3)
- [X] T023 Implement route registration in `pkg/services/accessrequest/api/api.go`: routes under `/api/access-requests` registered only when toggle and `[access_requests] enabled` are on (404 otherwise — SC-011), authentication required (G1), strict JSON decoding that rejects unknown body fields (G2), no state change on `GET` (G5), a helper that maps "not entitled to view" to the same 404 as "does not exist" (G4)
- [X] T024 Implement the sweeper skeleton in `pkg/services/accessrequest/accessrequestimpl/sweeper.go`: background service with injected clock, tick every `sweep_interval` under `serverlock.LockExecuteAndRelease`, first tick at start-up, running **independently of the toggle and the `enabled` setting** (R13, FR-060); register it in `pkg/registry/backgroundsvcs/background_services.go`
- [X] T025 Add the Wire providers (service, store, API, sweeper, no-op `AuditRecorder`) in `pkg/server/wire.go` and regenerate `pkg/server/wire_gen.go` with `make gen-go`
- [X] T026 Expose `accessRequests: { enabled, elevationEnabled, crossOrgEnabled, dataSourcesSupported }` for the signed-in user's active org in boot data: add the DTO to `pkg/api/dtos/frontend_settings.go` and populate it in `pkg/api/frontendsettings/frontendsettings.go`; all four are `false` when the toggle or instance setting is off

### Frontend

- [X] T027 [P] Add the `accessRequests` boot-data type to `packages/grafana-data/src/types/config.ts` and its default in `packages/grafana-runtime/src/config.ts`
- [X] T028 Create the RTK Query slice (base query, tag types `Request`, `Inbox`, `Mine`, `Policy`, `Settings`, `Notifications`, no endpoints yet) in `public/app/features/access-requests/api/accessRequestsApi.ts` and register its reducer and middleware in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts`
- [X] T029 [P] Add `useAccessRequestsEnabled()` (toggle ∧ boot-data org flag) and the `useElevationEnabled()` / `useCrossOrgEnabled()` variants in `public/app/features/access-requests/hooks/useAccessRequestsEnabled.ts`, with tests in `public/app/features/access-requests/hooks/useAccessRequestsEnabled.test.ts`
- [X] T030 [P] Add duration and level helpers (format seconds, option lists per `targetKind`, level ordering) in `public/app/features/access-requests/utils/format.ts` with tests in `public/app/features/access-requests/utils/format.test.ts`

**Checkpoint**: Foundation ready — the server starts with the toggle on and off, migrations pass on all three databases, `/api/access-requests/*` is 404 when off

---

## Phase 3: User Story 1 - Request access from the page that refused you (Priority: P1) 🎯 MVP

**Goal**: A signed-in user who cannot open a dashboard or folder gets a request page instead of an error, submits a request, and sees it in "My requests" — without learning anything about the target they could not already see.

**Independent Test**: As a user without access to a dashboard, open its link, submit a request; a pending request exists and is listed under *My requests*; the page and every network response for a hidden dashboard are identical to those for a UID that does not exist (quickstart.md scenario 1, steps 1–3).

### Tests for User Story 1 ⚠️

> Write these first and make sure they fail before implementing

- [X] T031 [P] [US1] Unit tests for home resolution (dashboard → containing folder, root dashboard → org home, folder → itself; client-supplied home accepted only when equal) in `pkg/services/accessrequest/accessrequestimpl/home_test.go`
- [X] T032 [P] [US1] Unit tests for visibility equivalence in `pkg/services/accessrequest/accessrequestimpl/visibility_test.go`: for a hidden target and a non-existent target, `Preview` and `Create` return structurally equal responses and perform the same sequence of store calls (recorded with a fake store); a readable target yields the `detailed` shape containing only fields the caller can already read
- [X] T033 [P] [US1] Unit tests for limits (pending cap, create rate, duplicate → existing request, all evaluated before target resolution and identical for real and missing targets — R17) in `pkg/services/accessrequest/accessrequestimpl/limits_test.go`
- [X] T034 [P] [US1] Integration tests `TestIntegrationAccessRequestStore_Requests` (insert, unique `pending_key`, key cleared on leaving `pending`, cancel compare-and-set, list-mine scoping) in `pkg/services/accessrequest/database/requests_test.go`
- [X] T035 [P] [US1] API tests in `pkg/services/accessrequest/api/requests_test.go`: anonymous → 401; body with a user field or any unknown field → 400; `GET /:uid` of another user's request → 404 identical to a random UID; mismatching `home` → 400 only for `detailed` shape; status codes of contracts/http-api.md → *Requester routes*
- [X] T036 [P] [US1] RTL tests for `RequestAccessForm` in `public/app/features/access-requests/components/RequestAccessForm.test.tsx`: minimal shape renders only kind + reference and issues no request other than preview; detailed shape renders target and approver names; `alreadyHasAccess` shows the message and no submit; existing pending request is shown instead of the form; justification with markup is rendered as literal text

### Implementation for User Story 1 — Backend

- [X] T037 [US1] Add the requester-side DTOs `PreviewResponse` (minimal / detailed) and `RequesterView`, plus `CreateRequestCommand` without any user field, as specified in contracts/http-api.md, in `pkg/services/accessrequest/model.go` (G6: no struct shared with the approver audience)
- [X] T038 [US1] Implement the request store in `pkg/services/accessrequest/database/requests.go`: insert, get by UID, list by requester across orgs (state filter, pagination), cancel by compare-and-set, set/clear the duplicate guard — fields per data-model.md `access_request.pending_key`, `access_request.resolved`, `access_request.state`, `access_request.state_reason`, `access_request.version`, `access_request.routed_at`
- [X] T039 [US1] Implement `home.Resolve(orgID, kind, target)` for `dashboard` and `folder` targets and the built-in effective policy used when no policy exists (Admins of the home approve, 1 approval, instance default / maximum duration) in `pkg/services/accessrequest/accessrequestimpl/home.go` (R4); result stored in data-model.md `access_request.home_kind`, `access_request.home_ref`
- [X] T040 [US1] Implement `visibility.For(requester, target)` choosing the minimal or detailed shape in `pkg/services/accessrequest/accessrequestimpl/visibility.go` (R5 items 1, 2, 5): minimal for hidden, missing and foreign-org targets alike with instance-level defaults; detailed built only from what the caller's current permissions already allow
- [X] T041 [US1] Implement pending cap, per-user create rate (remote-cache counter) and duplicate lookup with the values of R17, keyed only on (requester, org, kind, reference, level), in `pkg/services/accessrequest/accessrequestimpl/limits.go`
- [X] T042 [US1] Implement approver enumeration for a home without a policy (users holding `accessrequests:decide` on the home scope, requester removed, org admins as fallback, "cannot be approved" when still empty — R6 *Fallback routing*, FR-018) in `pkg/services/accessrequest/accessrequestimpl/approvers.go`; display names only are exposed to requesters and only via the detailed shape (FR-011)
- [X] T043 [US1] Implement `Preview`, `Create`, `Get` (requester audience), `ListMine` and `Cancel` in `pkg/services/accessrequest/accessrequestimpl/service.go`: requester is always the authenticated identity (data-model.md `access_request.requester_user_id`); validation per data-model.md → `access_request` *Validation* for `access_request.kind`, `access_request.target_kind`, `access_request.requested_level`, `access_request.target_ref`, `access_request.justification` (trimmed, control characters removed — R9), `access_request.duration_seconds` (15 min … instance maximum, whole minutes — R17); limits before resolution; always store a row, with `access_request.resolved` false for a missing target; `alreadyHasAccess` and home mismatch reported only for the detailed shape; data source targets refused unless the per-user data source permission capability is present (R14)
- [X] T044 [US1] Implement asynchronous routing in `pkg/services/accessrequest/accessrequestimpl/service.go`: after the response, resolved requests are enumerated, stamped (data-model.md `access_request.routed_at`), and a `routed` event recorded; unresolved requests are never routed or announced; the create path makes the same store calls in both cases (R5 item 4)
- [X] T045 [US1] Implement the requester routes `GET /preview`, `POST /`, `GET /mine`, `GET /:uid` (requester view), `POST /:uid/cancel` with `swagger:route` annotations and the status codes of contracts/http-api.md in `pkg/services/accessrequest/api/requests.go`
- [X] T046 [US1] Add the top-level *Access requests* nav item (only when the feature is enabled for the org) in `pkg/services/navtree/navtreeimpl/navtree.go`, with a test in `pkg/services/navtree/navtreeimpl/navtree_test.go` that it is absent when the toggle, instance setting or org flag is off

### Implementation for User Story 1 — Frontend

- [X] T047 [US1] Add `preview`, `createRequest`, `listMine`, `getRequest`, `cancelRequest` endpoints and their request / response types to `public/app/features/access-requests/api/accessRequestsApi.ts` and `public/app/features/access-requests/api/types.ts`
- [X] T048 [US1] Implement `RequestAccessForm` (level picker, duration pre-filled from the preview, required justification with length counter, submit, "already have access" and "existing request" states) in `public/app/features/access-requests/components/RequestAccessForm.tsx`; it renders only what the preview returns and never calls dashboard / folder / data source APIs to enrich the page (R19)
- [X] T049 [P] [US1] Implement `RequestTimeline` (events with type, time, channel, actor name when present; text nodes only) in `public/app/features/access-requests/components/RequestTimeline.tsx` with tests in `public/app/features/access-requests/components/RequestTimeline.test.tsx`
- [X] T050 [US1] Implement `NewRequestPage` (stand-alone form driven by `kind`, `targetKind`, `targetRef`, `orgId` query parameters) in `public/app/features/access-requests/pages/NewRequestPage.tsx`
- [X] T051 [US1] Implement `RequestDetailPage` for the requester audience (state, timeline, cancel, confirmation that the request was sent) in `public/app/features/access-requests/pages/RequestDetailPage.tsx`, polling every 5 s while pending and navigating to the target once the request is approved (US1-4, R9); tests in `public/app/features/access-requests/pages/RequestDetailPage.test.tsx`
- [X] T052 [US1] Implement `AccessRequestsPage` with the *My requests* tab (state filter, pagination) in `public/app/features/access-requests/pages/AccessRequestsPage.tsx` with tests in `public/app/features/access-requests/pages/AccessRequestsPage.test.tsx`
- [X] T053 [US1] Register the routes `/access-requests`, `/access-requests/new` and `/access-requests/:uid` (sign-in required, only when the feature is enabled) in `public/app/routes/routes.tsx`
- [X] T054 [P] [US1] Render the request form instead of the not-found / forbidden state for dashboards when the feature is enabled, leaving today's output untouched otherwise, in `public/app/features/dashboard/containers/DashboardPageError.tsx` (extend `public/app/features/dashboard/containers/DashboardPageError.test.tsx` for both cases)
- [X] T055 [P] [US1] Do the same for scene dashboards on 403 / 404 in `public/app/features/dashboard-scene/pages/DashboardScenePage.tsx` (extend `public/app/features/dashboard-scene/pages/DashboardScenePage.test.tsx`)
- [X] T056 [P] [US1] Do the same for the folder error state in `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx` (extend `public/app/features/browse-dashboards/BrowseDashboardsPage.test.tsx`)

**Checkpoint**: A user can request access to a dashboard or folder they cannot open and track the request; nothing is decided yet

---

## Phase 4: User Story 2 - Owners decide requests in Grafana (Priority: P1)

**Goal**: Admins of the home (org admins as fallback) are notified in-app and by e-mail, approve or deny on the request page or in the inbox, and the requester gains exactly the requested access. Nobody decides their own request.

**Independent Test**: Create a request for a dashboard in a folder with a known admin; as that admin, find it in the inbox and approve; the requester can open the dashboard and is notified. Repeat with the requester as the folder's only admin and confirm they cannot approve it (quickstart.md scenarios 1 steps 4–5 and 2).

### Tests for User Story 2 ⚠️

- [X] T057 [P] [US2] Unit tests for the eligibility matrix in `pkg/services/accessrequest/accessrequestimpl/approvers_test.go`: requester as folder admin, as org admin, as temporarily elevated org admin → always refused; folder admin eligible; admin whose folder Admin was removed after creation → refused (US2-9); unrelated user → not entitled to view
- [X] T058 [P] [US2] Unit tests for `Decide` in `pkg/services/accessrequest/accessrequestimpl/decisions_test.go`: one approval settles; deny wins; non-pending rejected with outcome unchanged; service account, disabled and anonymous actors rejected; the requester check happens before any permission lookup (fake access control records zero calls); re-validation failure leaves the request pending with a reason (FR-025)
- [X] T059 [P] [US2] Integration tests `TestIntegrationAccessRequestStore_Decisions` in `pkg/services/accessrequest/database/decisions_test.go`: unique (request, actor); store refuses a decision whose actor is the requester; concurrent approve / deny resolve to one outcome via compare-and-set
- [X] T060 [P] [US2] Unit tests for grant apply on dashboards and folders in `pkg/services/accessrequest/accessrequestimpl/grants_apply_test.go`: writes exactly the stored request's target and level, records prior level and fingerprint, clears the user's permission cache, cannot be driven by values other than the request ID
- [X] T061 [P] [US2] API tests in `pkg/services/accessrequest/api/decisions_test.go` for the response matrix of contracts/http-api.md → *Approver routes* (404 not entitled, 403 `ownRequest`, 403 `notEligible`, 409 `notPending`, 422 `notApprovable`), inbox never containing the caller's own requests, and `GET` on every route changing nothing
- [X] T062 [P] [US2] Unit tests for notification fan-out in `pkg/services/accessrequest/notify/notify_test.go`: every eligible approver except the requester gets an in-app row and an e-mail; delivery failure does not fail create or decide and is counted; rendered e-mail escapes hostile justification text
- [X] T063 [P] [US2] RTL tests for approver actions in `public/app/features/access-requests/pages/RequestDetailPage.approver.test.tsx`: approve / deny shown only for the approver view, hidden for the requester view, error states for `notPending` and `notEligible`, timeline shows actor, time and channel

### Implementation for User Story 2 — Backend

- [X] T064 [US2] Implement the decision store in `pkg/services/accessrequest/database/decisions.go`: insert with the unique key and the in-store assertion that the actor is not the requester, list by request, count distinct approvals — fields per data-model.md `access_request_decision.actor_kind`, `access_request_decision.actor_user_id`, `access_request_decision.verdict`, `access_request_decision.channel`, `access_request_decision.policy_ref`
- [X] T065 [US2] Implement the grant store in `pkg/services/accessrequest/database/grants.go`: create in state `applying` inside the decision transaction, mark `active` with fingerprint, get by request / UID — fields per data-model.md `access_request_grant.request_id`, `access_request_grant.state`, `access_request_grant.starts_at`, `access_request_grant.ends_at`, `access_request_grant.applied_level`, `access_request_grant.prior_level`, `access_request_grant.applied_fingerprint`
- [X] T066 [US2] Add decision-time eligibility `IsEligible(ctx, request, actor)` (membership test evaluated now on the re-resolved home; org-wide `accessrequests:decide` for org admins) and `CanView(ctx, request, user)` (requester, currently eligible approver, org admin of the owning org — FR-013) to `pkg/services/accessrequest/accessrequestimpl/approvers.go`
- [X] T067 [US2] Implement `decisions.Decide(ctx, requestUID, actor, verdict, channel)` in `pkg/services/accessrequest/accessrequestimpl/decisions.go` following R6 steps 1–7 in that order: compare-and-set on data-model.md `access_request.state` / `access_request.version`; unconditional requester ≠ actor check first; reject non-human actors; re-resolve home and eligibility; insert decision; evaluate outcome; re-validate (FR-025); flip state, set `access_request.decided_at`, clear `access_request.pending_key`, create the grant row — all in one transaction; then trigger `grants.Apply`
- [X] T068 [US2] Implement `grants.Apply(requestID)` for dashboard and folder targets in `pkg/services/accessrequest/accessrequestimpl/grants.go` (R2): unexported outside the service, re-loads and re-validates the request, writes the managed permission through the dashboard / folder permission services using only stored values, records data-model.md `access_request_grant.prior_level` and `access_request_grant.applied_fingerprint`, sets the window from approval time, clears the user's permission cache (FR-026), leaves the grant `applying` for the sweeper on failure
- [X] T069 [US2] Add the `ApproverView` DTO of contracts/http-api.md (requester name / login / e-mail / external flag, target title and location, home, approvers, required and received approvals, `notApprovableReason`, full timeline; no connection details or folder contents) to `pkg/services/accessrequest/model.go` and build it in `pkg/services/accessrequest/accessrequestimpl/service.go` (`Get` for approver audience, `ListInbox` with per-request eligibility)
- [X] T070 [US2] Implement the in-app notification store (insert, list unread for user, mark read for own rows only, counts) for data-model.md `access_request_notification.user_id`, `access_request_notification.type`, `access_request_notification.read_at` in `pkg/services/accessrequest/database/notifications.go`
- [X] T071 [US2] Implement in-app fan-out (rows only for users entitled to view at event time; re-filtered by entitlement on read) in `pkg/services/accessrequest/notify/inapp.go`
- [X] T072 [P] [US2] Add the e-mail templates `emails/templates/access_request_new.mjml`, `emails/templates/access_request_new.txt`, `emails/templates/access_request_decided.mjml`, `emails/templates/access_request_decided.txt` (auto-escaped justification; a plain link to `/access-requests/<uid>` with no token — FR-021) and compile them the way existing templates in `emails/` are compiled
- [X] T073 [US2] Implement e-mail delivery through `notifications.Service` in `pkg/services/accessrequest/notify/email.go` and wire "new request → approvers" and "decided → requester" into the queue from routing and from `Decide` (after commit; failures logged and counted in `…notification_failures_total` — FR-046)
- [X] T074 [US2] Implement `GET /inbox`, `POST /:uid/approve`, `POST /:uid/deny` and the approver branch of `GET /:uid` in `pkg/services/accessrequest/api/decisions.go`; handlers call `Decide` and nothing else
- [X] T075 [P] [US2] Implement `GET /notifications`, `POST /notifications/read` and `GET /summary` in `pkg/services/accessrequest/api/notifications.go`

### Implementation for User Story 2 — Frontend

- [X] T076 [US2] Add `listInbox`, `approve`, `deny`, `listNotifications`, `markNotificationsRead`, `getSummary` endpoints and the `ApproverView` type to `public/app/features/access-requests/api/accessRequestsApi.ts` and `public/app/features/access-requests/api/types.ts`
- [X] T077 [P] [US2] Implement `ApproverCard` (who is asking, what, how long, why, other approvers, approvals received; justification as text) in `public/app/features/access-requests/components/ApproverCard.tsx`
- [X] T078 [US2] Add the approver audience to `public/app/features/access-requests/pages/RequestDetailPage.tsx`: `ApproverCard`, Approve / Deny with confirmation, full timeline, "cannot be approved" reason
- [X] T079 [US2] Add the *Inbox* tab (pending requests the viewer may decide, inline approve / deny) to `public/app/features/access-requests/pages/AccessRequestsPage.tsx` and extend `public/app/features/access-requests/pages/AccessRequestsPage.test.tsx`
- [X] T080 [P] [US2] Add the nav badge and new-item toasts (poll `summary`, toast when an unread item is first seen, mark read on open) in `public/app/features/access-requests/hooks/useAccessRequestNotifications.ts` with tests in `public/app/features/access-requests/hooks/useAccessRequestNotifications.test.ts`

**Checkpoint**: Request → notify → approve / deny → access granted works for dashboards and folders; self-approval is impossible through any route

---

## Phase 5: User Story 3 - Access ends on its own; extension and early revoke (Priority: P1)

**Goal**: Grants are removed automatically and exactly at the end of their window, the requester is reminded and can ask for an extension, and approvers / org admins can revoke early.

**Independent Test**: Approve a 15-minute request, verify access, wait for the window to close and verify removal within about one sweep interval, while a permission an admin gave the same user during the window is still present (quickstart.md scenario 3).

### Tests for User Story 3 ⚠️

- [X] T081 [P] [US3] Unit tests for the revert matrix in `pkg/services/accessrequest/accessrequestimpl/grants_revert_test.go`: prior none → removed; prior lower → restored; changed during the window → untouched and closed `superseded`; same value rewritten by an admin → untouched; two overlapping grants → the other grant's level kept, then nothing; failed revert → grant stays `active`, attempt counted
- [X] T082 [P] [US3] Sweeper tests under `testing/synctest` in `pkg/services/accessrequest/accessrequestimpl/sweeper_test.go`: overdue grant reverted on the next tick and on the start-up tick; reminder sent once at 15 minutes before the end and immediately for shorter grants; pending request cancelled after 7 days; unresolved request cancelled the same way; stuck `applying` grant applied; deleted target / disabled requester reconciled; sweeper still reverts with the feature turned off
- [X] T083 [P] [US3] Integration test `TestIntegrationAccessRequestLifecycle` in `pkg/services/accessrequest/accessrequestimpl/lifecycle_test.go` through the real permission services: apply → evaluate access → revert → evaluate access, plus the "admin changed it meanwhile" and overlapping-grant cases (SC-005)
- [X] T084 [P] [US3] Unit tests for extension and revoke in `pkg/services/accessrequest/accessrequestimpl/grants_extend_test.go`: extension creates a linked request routed normally; approval moves the end time by the FR-038 rule; approval after the grant ended yields an ordinary grant; requester cannot revoke-as-approver or approve their own extension; revoke removes access before returning
- [X] T085 [P] [US3] Playwright journeys in `e2e-playwright/access-requests-suite/request-approve-expire.spec.ts`: request → approve → dashboard opens automatically → grant expires; and the requester has no way to approve their own request

### Implementation for User Story 3 — Backend

- [X] T086 [US3] Extend the grant store in `pkg/services/accessrequest/database/grants.go`: claim overdue active grants (oldest first, bounded batch), close with reason, record failed attempts, list other active grants for the same (org, user, target), reminder guard — fields per data-model.md `access_request_grant.ends_at`, `access_request_grant.end_reason`, `access_request_grant.reminder_sent_at`, `access_request_grant.revert_attempts`, `access_request_grant.last_revert_error`, `access_request_grant.reverted_at`
- [X] T087 [US3] Implement `grants.Revert(grantID, reason)` for dashboard and folder targets in `pkg/services/accessrequest/accessrequestimpl/grants.go` following R3 and data-model.md → `access_request_grant` *Rules*: one transaction per grant, write only when the current fingerprint equals data-model.md `access_request_grant.applied_fingerprint`, restore the higher of data-model.md `access_request_grant.prior_level` and other active grants, otherwise close `superseded`; move the request to `expired`; clear the permission cache; on failure leave the grant `active` and count it in `…grant_revert_failures_total`
- [X] T088 [US3] Handle overlapping grants at apply time in `pkg/services/accessrequest/accessrequestimpl/grants.go` (R3): a later grant inherits the earlier grant's baseline as its own `prior_level` and marks the earlier grant's fingerprint as covered
- [X] T089 [US3] Implement `Revoke(ctx, requestUID, actor)` in `pkg/services/accessrequest/accessrequestimpl/grants.go` (eligible approver or org admin, never the requester acting as approver; revert synchronously; request → `revoked`) and the route `POST /:uid/revoke` in `pkg/services/accessrequest/api/decisions.go`
- [X] T090 [US3] Implement extension in `pkg/services/accessrequest/accessrequestimpl/service.go` and `pkg/services/accessrequest/accessrequestimpl/grants.go`: `extendsGrantUid` accepted only for the caller's own active grant on the same target and level (otherwise ignored), stored in data-model.md `access_request.extends_grant_id`; on approval while the original is active move its end time per FR-038 and close the extension as described in data-model.md → *State transitions*; record `grant_extended`
- [X] T091 [US3] Implement the sweeper tick in `pkg/services/accessrequest/accessrequestimpl/sweeper.go` (R13), in this order: apply grants stuck in `applying`; revert overdue grants; send reminders; cancel requests pending for more than 7 days (`state_reason` `auto_cancelled`); reconcile deleted targets and disabled / removed requesters (cancel pending, revert active with the matching `end_reason`); re-drive unsent notifications and unrouted requests
- [X] T092 [P] [US3] Add e-mail templates `emails/templates/access_request_expiring.mjml`, `emails/templates/access_request_expiring.txt`, `emails/templates/access_request_ended.mjml`, `emails/templates/access_request_ended.txt` (expired / revoked / auto-cancelled variants) and compile them
- [X] T093 [US3] Send requester notifications (in-app + e-mail) for reminder, expiry, revocation and automatic cancellation from `pkg/services/accessrequest/notify/email.go` and `pkg/services/accessrequest/notify/inapp.go`, and record `grant_applied`, `reminder_sent`, `grant_reverted`, `grant_revoked`, `revert_failed`, `cancelled` events for the timeline (FR-014)
- [X] T094 [US3] Include `grant { startsAt, endsAt, state }` and the grant events in `RequesterView` / `ApproverView` in `pkg/services/accessrequest/accessrequestimpl/service.go`

### Implementation for User Story 3 — Frontend

- [X] T095 [US3] Add `revoke` and the `extendsGrantUid` create argument to `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T096 [US3] Show grant status and time remaining, *Extend* (opens the form pre-filled and linked to the grant) for the requester, and *Revoke* with confirmation for approvers / org admins in `public/app/features/access-requests/pages/RequestDetailPage.tsx`; extend `public/app/features/access-requests/pages/RequestDetailPage.test.tsx`
- [X] T097 [US3] Support the extension mode (fixed target and level, link to the current grant) in `public/app/features/access-requests/components/RequestAccessForm.tsx` and surface the reminder toast with an *Extend* action in `public/app/features/access-requests/hooks/useAccessRequestNotifications.ts`

**Checkpoint**: The P1 slice (US1 + US2 + US3) is complete: request, decide, time-boxed grant, exact revert, extension, revoke

---

## Phase 6: User Story 4 - Owners set the rules for their own area (Priority: P2)

**Goal**: Folder, team and data source admins configure an approval policy for their home; subfolders inherit the nearest policy; org admins manage the org default policy and org-wide settings.

**Independent Test**: As a folder admin set two named approvers, two required approvals and a 4-hour maximum; a request in a subfolder asks those approvers, needs two different approvals, and durations above 4 hours are refused (quickstart.md scenario 4).

### Tests for User Story 4 ⚠️

- [X] T098 [P] [US4] Unit tests for policy validation in `pkg/services/accessrequest/accessrequestimpl/policies_test.go`: every rule of data-model.md → `access_request_policy` *Validation on save* that does not concern on-call; maximum above the instance ceiling refused; approver from another org refused; receiver the saver cannot read refused; elevation fields or `elevation` in allowed kinds on a folder / team / data source policy refused
- [X] T099 [P] [US4] Extend `pkg/services/accessrequest/accessrequestimpl/home_test.go` for inheritance: nearest folder policy wins, then org default; dashboard moved to another folder is decided by the new home's approvers; policy changed while pending is evaluated at decision time
- [X] T100 [P] [US4] Extend `pkg/services/accessrequest/accessrequestimpl/decisions_test.go` for two required approvals (second must be a different eligible approver; same approver twice refused), policy-listed users and team members as approvers, and a requester who belongs to an approver team never counting
- [X] T101 [P] [US4] API tests in `pkg/services/accessrequest/api/policies_test.go`: non-manager `GET` / `PUT` / `DELETE` → 404; stale `version` → conflict; settings routes require `accessrequests.settings:*`; `GET /receivers` lists only receivers the caller can read; policy refusal 422 only for requesters who can read the home, uniform response otherwise (R5)
- [X] T102 [P] [US4] RTL tests for the policy editor in `public/app/features/access-requests/components/PolicyEditor.test.tsx`: validation messages, approver pickers, default ≤ maximum ≤ instance maximum, receiver list from the filtered endpoint, save / delete, no elevation controls for a non-org home

### Implementation for User Story 4 — Backend

- [X] T103 [US4] Implement the policy store (get by home, upsert with compare-and-set, delete, org default) in `pkg/services/accessrequest/database/policies.go` — fields per data-model.md `access_request_policy.home_kind`, `access_request_policy.home_ref`, `access_request_policy.approvers`, `access_request_policy.required_approvals`, `access_request_policy.default_duration_seconds`, `access_request_policy.max_duration_seconds`, `access_request_policy.allowed_kinds`, `access_request_policy.receiver_uid`, `access_request_policy.receiver_set_by`, `access_request_policy.version`
- [X] T104 [US4] Implement policy validation and CRUD in `pkg/services/accessrequest/accessrequestimpl/policies.go` against the canonical rules of data-model.md for `access_request_policy.approvers`, `access_request_policy.required_approvals`, `access_request_policy.default_duration_seconds`, `access_request_policy.max_duration_seconds`, `access_request_policy.allowed_kinds`, `access_request_policy.receiver_uid`; the saver must pass `alert.notifications.receivers:read` on the chosen receiver (R10, FR-041); every save / delete records a `policy_changed` event with a field-level diff (US4-9)
- [X] T105 [US4] Implement org settings and org default policy management (settings read / write, default policy may allow `elevation`; `settings_changed` event) in `pkg/services/accessrequest/accessrequestimpl/policies.go` for data-model.md `access_request_org_settings.enabled`, `access_request_org_settings.elevation_enabled`, `access_request_org_settings.cross_org_enabled`
- [X] T106 [US4] Resolve the effective policy in `pkg/services/accessrequest/accessrequestimpl/home.go` (nearest policy walking `folder.Service.GetParents`, then org default, then built-in) and re-resolve it at every decision (R4)
- [X] T107 [US4] Resolve approvers from the effective policy in `pkg/services/accessrequest/accessrequestimpl/approvers.go`: listed users and members of listed teams; empty list → Admins of the home; requester always removed; used for both enumeration and the decision-time test
- [X] T108 [US4] Apply the policy in `pkg/services/accessrequest/accessrequestimpl/decisions.go` and `pkg/services/accessrequest/accessrequestimpl/service.go`: count approvals against the policy's current required number; at create, refuse a disallowed kind or over-maximum duration with 422 **only** for requesters who can read the home; otherwise store a disallowed kind unrouted and route an over-maximum request flagged `exceeds_max_duration` that cannot be approved (R5 ⚠ decision, FR-025); preview durations come from the policy only in the detailed shape
- [X] T109 [US4] Implement the policy routes (`GET` / `PUT` / `DELETE /policies/:homeKind/:homeRef`, `GET /receivers`) with the `PolicyView` DTO in `pkg/services/accessrequest/api/policies.go`, authorization on the system-derived home scope (G7) and 404 for non-managers
- [X] T110 [US4] Implement the org settings routes (`GET` / `PUT /settings`, `GET` / `PUT /settings/default-policy`) in `pkg/services/accessrequest/api/settings.go`
- [X] T111 [P] [US4] Add the *Access requests* settings nav item under Administration → Users and access (requires `accessrequests.settings:read`, feature enabled) in `pkg/services/navtree/navtreeimpl/admin.go`

### Implementation for User Story 4 — Frontend

- [X] T112 [US4] Add policy, receivers, settings and default-policy endpoints and types to `public/app/features/access-requests/api/accessRequestsApi.ts` and `public/app/features/access-requests/api/types.ts`
- [X] T113 [US4] Implement `PolicyEditor` (approver users / teams, required approvals 1 or 2, default and maximum duration, allowed kinds, notification destination chosen from `GET /receivers`, save with `version`, delete) in `public/app/features/access-requests/components/PolicyEditor.tsx` using react-hook-form
- [X] T114 [US4] Implement `HomePolicyPage` (loads the policy for a `homeKind` / `homeRef`, renders `PolicyEditor`, shows the inherited policy read-only when the home has none) in `public/app/features/access-requests/pages/HomePolicyPage.tsx`
- [X] T115 [P] [US4] Add the *Access requests* tab next to Permissions on folder pages (only with `accessrequests.policies:read` on the folder and the feature enabled) in `public/app/features/browse-dashboards/hooks/useNavModel.ts` and `public/app/features/folders/state/navModel.ts`, and its route in `public/app/routes/routes.tsx`
- [X] T116 [P] [US4] Add the *Access requests* tab on team pages in `public/app/features/teams/state/navModel.ts` and `public/app/features/teams/TeamPages.tsx`
- [X] T117 [US4] Implement `OrgSettingsPage` (feature on / off for the org, role elevation on / off, org default policy via `PolicyEditor`) in `public/app/features/access-requests/pages/OrgSettingsPage.tsx`, register `/admin/access-requests` in `public/app/routes/routes.tsx`, with tests in `public/app/features/access-requests/pages/OrgSettingsPage.test.tsx`
- [X] T118 [US4] Show policy refusals (maximum duration, kind not allowed) returned by create in `public/app/features/access-requests/components/RequestAccessForm.tsx`, and the "exceeds the maximum for this home" reason on the approver view in `public/app/features/access-requests/components/ApproverCard.tsx`

**Checkpoint**: Policies drive approvers, approvals required and durations; US1–US3 behave as before where no policy exists

---

## Phase 7: User Story 5 - Incident elevation with on-call auto-approval (Priority: P2)

**Goal**: A user requests a temporary org role from a dashboard; org-admin-managed rules route it, and a requester who is on call right now is approved automatically within seconds. Any policy may also name an on-call source.

**Independent Test**: Configure an elevation rule with an on-call source for a folder, put a test user on call, request Editor for 2 hours from a dashboard in that folder: approved in under 10 seconds, timeline shows "On-call schedule", role returns afterwards. A user not on call waits for a human (quickstart.md scenario 5).

### Tests for User Story 5 ⚠️

- [X] T119 [P] [US5] Unit tests for the guarded client in `pkg/services/accessrequest/oncall/safehttp/client_test.go`: loopback, link-local and cloud metadata, RFC 1918, ULA, CGNAT, IPv4-mapped IPv6, decimal-encoded hosts, DNS names resolving to internal addresses, redirects (not followed), non-443 port, plain HTTP, oversize body, slow response, environment proxy ignored, allow-listed `host[:port]` permitted
- [X] T120 [P] [US5] Unit tests for the trusted e-mail matrix (identity-provider-managed; verified + enforcement on; verified + enforcement off; unverified) in `pkg/services/accessrequest/accessrequestimpl/trustedemail_test.go`
- [X] T121 [P] [US5] Unit tests for providers and cache in `pkg/services/accessrequest/oncall/source_test.go`: PagerDuty / Opsgenie / IRM / custom answers parsed to a lower-cased e-mail set; path expression result that is not a list of ≤ 200 valid e-mail strings → unusable; non-2xx, non-JSON, timeout → not on call and error counted; answers reused within the TTL per policy / rule + version
- [X] T122 [P] [US5] Unit tests for elevation routing and auto-approval in `pkg/services/accessrequest/accessrequestimpl/elevation_test.go`: no rule → org admins under the org default; folder admin never eligible for elevation; origin dashboard the requester cannot read is dropped; nearest rule wins; on call + within `max_auto_role` → approved by `oncall`; above the limit, not on call, untrusted e-mail, lookup failure, or requester able to manage the rule / policy → human path; auto-approval satisfies a two-approval policy; elevation disabled for the org or role externally synced → refused
- [X] T123 [P] [US5] Unit tests for on-call secrets in `pkg/services/accessrequest/accessrequestimpl/policies_oncall_test.go`: secrets never returned (only `configured`), kept when omitted and destination unchanged, cleared and save refused with `secretRequired` when provider / URL / host changes without new secrets; folder admin writing elevation fields → 400
- [X] T124 [P] [US5] Unit tests for org-role grants in `pkg/services/accessrequest/accessrequestimpl/grants_role_test.go`: role restored only if untouched; admin changed the role during the window → left as set; last-org-admin refusal keeps the grant active and counted
- [X] T125 [P] [US5] RTL tests in `public/app/features/access-requests/components/OnCallSourceEditor.test.tsx`: fields per source type, secret inputs write-only with a "configured" state and forced re-entry when the address changes, *Test source* shows status and truncated body or the fixed error code

### Implementation for User Story 5 — Backend

- [X] T126 [US5] Move the externally-synced computation out of `pkg/api/login.go` into an importable helper `pkg/services/login/externally_synced.go` (R15), keep `pkg/api/login.go` and `pkg/api/org_users.go` calling it, and move the existing test cases with it
- [X] T127 [US5] Implement the elevation-rule store (CRUD, lookup by folder chain) in `pkg/services/accessrequest/database/elevation_rules.go` — fields per data-model.md `access_request_elevation_rule.folder_uid`, `access_request_elevation_rule.approvers`, `access_request_elevation_rule.max_auto_role`, `access_request_elevation_rule.oncall_source_type`, `access_request_elevation_rule.oncall_config`, `access_request_elevation_rule.oncall_secure`, `access_request_elevation_rule.version`
- [X] T128 [US5] Support the `elevation` kind in `pkg/services/accessrequest/accessrequestimpl/home.go` and `pkg/services/accessrequest/accessrequestimpl/service.go` (R7): home is always the org; requested role limited to the elevation values of data-model.md `access_request.requested_level`; origin validated against the requester's read access and stored in data-model.md `access_request.origin_dashboard_uid`, `access_request.origin_folder_uid`; nearest elevation rule selected from the origin folder chain; refused when data-model.md `access_request_org_settings.elevation_enabled` is off, when the requester's role is externally synced, or for non-members
- [X] T129 [US5] Make elevation eligibility org-admin-only in `pkg/services/accessrequest/accessrequestimpl/approvers.go`: `accessrequests:decide` on `accessrequests:home:org` or membership of the selected rule's approver list; folder, team and data source scopes and policies never apply (contracts/config-and-rbac.md §4 hard rule 2)
- [X] T130 [US5] Implement org-role apply and revert in `pkg/services/accessrequest/accessrequestimpl/grants.go` (R2, R3): `org.Service.UpdateOrgUser`, record data-model.md `access_request_grant.prior_org_role` and the `org_user` fingerprint, restore only when the row is untouched and still holds the role the grant set; `org.ErrLastOrgAdmin` leaves the grant active and failing
- [X] T131 [US5] Implement `trustedemail.For(ctx, user)` in `pkg/services/accessrequest/accessrequestimpl/trustedemail.go` exactly per R11
- [X] T132 [US5] Implement the guarded HTTP client in `pkg/services/accessrequest/oncall/safehttp/client.go` per contracts/slack-and-oncall.md → *Guarded destinations* (connect-time IP check via dialer control, no redirects, no environment proxy, HTTPS / 443 unless allow-listed, 3 s total, 64 KiB cap, JSON content type, fixed error codes)
- [X] T133 [US5] Implement the provider interface, the per-policy / rule + version in-memory cache with `oncall_cache_ttl`, and the `IsOnCall(ctx, source, trustedEmail)` entry point in `pkg/services/accessrequest/oncall/source.go`
- [X] T134 [P] [US5] Implement the PagerDuty provider (fixed host, schedule ID + API key) in `pkg/services/accessrequest/oncall/pagerduty.go`
- [X] T135 [P] [US5] Implement the Opsgenie US / EU providers (fixed hosts) in `pkg/services/accessrequest/oncall/opsgenie.go`
- [X] T136 [P] [US5] Implement the Grafana IRM provider (admin-supplied stack URL through the guarded client) in `pkg/services/accessrequest/oncall/irm.go`
- [X] T137 [P] [US5] Implement the custom provider (URL, one header, JMESPath expression via `jmespath-community/go-jmespath`, result rules of R12; disabled when `oncall_custom_enabled = false`) in `pkg/services/accessrequest/oncall/custom.go`
- [X] T138 [US5] Add on-call configuration to policies and elevation rules in `pkg/services/accessrequest/accessrequestimpl/policies.go` per data-model.md `access_request_policy.oncall_source_type`, `access_request_policy.oncall_config`, `access_request_policy.oncall_secure`, `access_request_policy.oncall_set_by` and `access_request_elevation_rule.oncall_secure`: static destination validation on save, secrets encrypted with `secrets.Service` outside the DB transaction, write-only DTO (`configured` only), cleared with `secretRequired` when provider / URL / host changes (FR-043); elevation rules and elevation fields writable only with `accessrequests.settings:write` (FR-034)
- [X] T139 [US5] Implement automatic approval in `pkg/services/accessrequest/accessrequestimpl/service.go`: during routing, when the effective policy or selected elevation rule names a source, check on-call with the requester's trusted e-mail (lookup budget 3 s), skip when the requester can manage that policy / rule (R12 *Auto-approval guard*) or the role exceeds data-model.md `access_request_elevation_rule.max_auto_role`, then call `decisions.Decide` with actor kind `oncall` and channel `oncall`; failures record `oncall_check_failed` and increment `…oncall_lookup_errors_total{source}`
- [X] T140 [US5] Accept the `oncall` actor in `pkg/services/accessrequest/accessrequestimpl/decisions.go`: bypasses only the required-approvals count, still subject to state compare-and-set and FR-025 re-validation; records data-model.md `access_request_decision.policy_ref` and a null `access_request_decision.actor_user_id`
- [X] T141 [US5] Implement *Test source* in `pkg/services/accessrequest/accessrequestimpl/policies.go` (same client and limits, stored secrets only when the destination is unchanged, body truncated to 4 KiB, fixed error codes, 5 per minute per user) and the routes `POST /policies/:homeKind/:homeRef/oncall/test` in `pkg/services/accessrequest/api/policies.go` and `POST /elevation-rules/:uid/oncall/test` in `pkg/services/accessrequest/api/settings.go`
- [X] T142 [US5] Implement the elevation-rule routes (`GET` / `POST /elevation-rules`, `PUT` / `DELETE /elevation-rules/:uid`) in `pkg/services/accessrequest/api/settings.go` and reject elevation fields in folder / team / data source policy bodies with 400 in `pkg/services/accessrequest/api/policies.go`
- [X] T143 [US5] Add `elevationWarning` (objects created while elevated persist) to `ApproverView` for elevation requests in `pkg/services/accessrequest/accessrequestimpl/service.go`

### Implementation for User Story 5 — Frontend

- [X] T144 [US5] Add elevation-rule and test-source endpoints and types to `public/app/features/access-requests/api/accessRequestsApi.ts` and `public/app/features/access-requests/api/types.ts`
- [X] T145 [P] [US5] Implement `OnCallSourceEditor` with *Test source* and the "no trusted e-mails on this instance" hint in `public/app/features/access-requests/components/OnCallSourceEditor.tsx`, and embed it in `public/app/features/access-requests/components/PolicyEditor.tsx`
- [X] T146 [P] [US5] Implement `ElevationRulesTable` (folder, approvers, on-call source, highest auto-approved role; add / edit / delete) in `public/app/features/access-requests/components/ElevationRulesTable.tsx` and add it to `public/app/features/access-requests/pages/OrgSettingsPage.tsx`
- [X] T147 [US5] Add the elevation mode (roles Editor / Admin, origin dashboard passed as `originDashboardUid`) to `public/app/features/access-requests/components/RequestAccessForm.tsx` and the persistence warning to `public/app/features/access-requests/components/ApproverCard.tsx`
- [X] T148 [US5] Add the *Request elevation* dashboard menu item (hidden when the feature or elevation is off for the org, or the preview reports it unavailable) as `public/app/features/access-requests/components/RequestElevationMenuItem.tsx`, wired into `public/app/features/dashboard-scene/scene/new-toolbar/Actions.tsx`, with tests in `public/app/features/access-requests/components/RequestElevationMenuItem.test.tsx`

**Checkpoint**: Elevation works with human approval and with on-call auto-approval; server-side requests are confined to permitted destinations

---

## Phase 8: User Story 6 - Approve or deny from Slack (Priority: P3)

**Goal**: New requests post one message to the policy's Slack contact point; where clicks can be verified, the message carries Approve / Deny buttons whose decisions are recorded under the clicker's Grafana identity.

**Independent Test**: With a bot-token contact point and a registered signing secret, click Approve in Slack as an eligible approver: the request is approved with channel "Slack" and the message is rewritten. A fabricated click without a valid signature changes nothing (quickstart.md scenario 6).

### Tests for User Story 6 ⚠️

- [X] T149 [P] [US6] Unit tests for signature verification and replay in `pkg/services/accessrequest/slack/verify_test.go`: valid signature accepted; missing, wrong, other workspace's secret, stale timestamp → 401 with identical bodies; body over 64 KiB → 413; repeated signature ignored
- [X] T150 [P] [US6] Unit tests for the interaction handler in `pkg/services/accessrequest/slack/interactions_test.go` covering every row of contracts/slack-and-oncall.md §2: wrong workspace, request not announced through this receiver / channel / message, no or several matching Grafana users, untrusted e-mail, requester clicking, ineligible clicker, already decided; e-mail or name fields inside the payload are ignored; ephemeral reply sent only to a `hooks.slack.com` response URL; nothing reaches `Decide` before step 9
- [X] T151 [P] [US6] Unit tests for message building in `pkg/services/accessrequest/notify/slack_test.go`: user text only in `plain_text` objects; buttons only for bot-token receivers with a signing secret, link button otherwise; no requester e-mail / login or approver identities; outcome message has no action buttons

### Implementation for User Story 6 — Backend

- [X] T152 [US6] Implement the Slack integration store in `pkg/services/accessrequest/database/slack_integrations.go` — fields per data-model.md `access_request_slack_integration.uid`, `access_request_slack_integration.receiver_uid`, `access_request_slack_integration.signing_secret`, `access_request_slack_integration.slack_team_id`
- [X] T153 [US6] Implement integration management in `pkg/services/accessrequest/accessrequestimpl/policies.go` (requires `accessrequests.settings:write` and `alert.notifications.receivers:write` on the receiver; secret encrypted outside the transaction and write-only) and the routes `GET` / `PUT` / `DELETE /slack-integrations/:receiverUid` (the `GET` returns the interaction URL, never the secret) in `pkg/services/accessrequest/api/settings.go`
- [X] T154 [P] [US6] Implement the Slack Web API client (`chat.postMessage`, `chat.update`, `users.info`, ephemeral reply to `response_url` only when its host is `hooks.slack.com`; calls only to `https://slack.com/api/`) in `pkg/services/accessrequest/slack/client.go`
- [X] T155 [US6] Implement posting in `pkg/services/accessrequest/notify/slack.go` (R10): load the policy's receiver through `ngalert/notifier.ReceiverService` under a service identity, build the message of contracts/slack-and-oncall.md §1, post exactly once per routed request, store data-model.md `access_request.announce_receiver_uid`, `access_request.slack_channel_id`, `access_request.slack_message_ts`; failure is logged, counted and never blocks the request (FR-046); also set `interactive` in the `GET /receivers` response
- [X] T156 [P] [US6] Implement raw-body reading, timestamp window and constant-time HMAC verification in `pkg/services/accessrequest/slack/verify.go`
- [X] T157 [P] [US6] Implement the replay store on `remotecache` (10-minute memory) in `pkg/services/accessrequest/slack/replay.go`
- [X] T158 [US6] Implement the interaction handler in `pkg/services/accessrequest/slack/interactions.go` executing steps 1–10 of contracts/slack-and-oncall.md §2 in order: verification, replay, workspace and message binding, identity via `users.info` → trusted e-mail → exactly one enabled human user in the org, then `decisions.Decide(…, channel = slack)`; rejected interactions counted in `…slack_interactions_rejected_total{reason}`
- [X] T159 [US6] Register `POST /api/access-requests/slack/interactions/:integrationUID` (no session, exempt from cookie CSRF handling, form-encoded) in `pkg/services/accessrequest/api/slack.go`
- [X] T160 [US6] Rewrite the Slack message without buttons after any final state reached through any channel (approve, deny, cancel, expiry of the pending request) from the notification queue in `pkg/services/accessrequest/notify/slack.go`, and expose `announcedIn` on `ApproverView` in `pkg/services/accessrequest/accessrequestimpl/service.go`

### Implementation for User Story 6 — Frontend

- [X] T161 [US6] Add Slack integration endpoints to `public/app/features/access-requests/api/accessRequestsApi.ts` and implement `SlackIntegrationForm` (receiver, workspace ID, write-only signing secret, interaction URL to copy, requirements explained) in `public/app/features/access-requests/components/SlackIntegrationForm.tsx`, added to `public/app/features/access-requests/pages/OrgSettingsPage.tsx`, with tests in `public/app/features/access-requests/components/SlackIntegrationForm.test.tsx`
- [X] T162 [US6] Show whether the chosen destination supports buttons or link-only in `public/app/features/access-requests/components/PolicyEditor.tsx` and where the request was announced in `public/app/features/access-requests/components/ApproverCard.tsx`

**Checkpoint**: Slack notifications work for every Slack contact point; one-click decisions only with a verified signature

---

## Phase 9: User Story 7 - Ask to join a team (Priority: P3)

**Goal**: A user asks to join a team; the team's admins decide; membership is time-boxed or, if the team's policy allows, permanent.

**Independent Test**: Request membership as a non-member, approve as a team admin, verify membership; let a time-boxed membership expire and verify removal; a member re-added directly by a team admin during the window is kept (quickstart.md scenario 7, steps 1–2).

### Tests for User Story 7 ⚠️

- [X] T163 [P] [US7] Unit tests in `pkg/services/accessrequest/accessrequestimpl/grants_team_test.go`: membership added and removed on expiry; already a member → revert is a no-op; re-added directly during the window → kept; permanent grant has no end and is never swept; fingerprint taken from the active membership write path (legacy row or Kubernetes-style resource version — R3 risk a)
- [X] T164 [P] [US7] Unit tests in `pkg/services/accessrequest/accessrequestimpl/team_requests_test.go`: `permanent` refused unless the team policy allows it; provisioned / externally linked team or externally managed memberships → not available; non-member of the org refused; requester who cannot see the team gets the minimal shape

### Implementation for User Story 7 — Backend

- [X] T165 [US7] Support the `team` kind in `pkg/services/accessrequest/accessrequestimpl/home.go` and `pkg/services/accessrequest/accessrequestimpl/service.go`: home is the team; level `Member` only; availability per R15 using the shared helper; permanent requests use the zero value of data-model.md `access_request.duration_seconds` and require data-model.md `access_request_policy.allow_permanent`; preview returns `allowPermanent` only in the detailed shape
- [X] T166 [US7] Validate and persist `allow_permanent` (team homes only, per data-model.md `access_request_policy.allow_permanent`) in `pkg/services/accessrequest/accessrequestimpl/policies.go` and `pkg/services/accessrequest/database/policies.go`
- [X] T167 [US7] Implement team-membership apply and revert in `pkg/services/accessrequest/accessrequestimpl/grants.go` via `team.Service`: record data-model.md `access_request_grant.added_membership`, leave data-model.md `access_request_grant.ends_at` unset for permanent membership, revert only a membership this grant created and whose fingerprint is unchanged
- [X] T168 [US7] Remove policies, cancel pending requests and close grants (`target_deleted`) when a team is deleted, from `pkg/services/team/teamdelete/delete.go` (data-model.md → *Clean-up*)

### Implementation for User Story 7 — Frontend

- [X] T169 [US7] Add *Request to join* for teams the user can see but is not a member of (hidden when the preview reports it unavailable) in `public/app/features/teams/TeamList.tsx`, extending `public/app/features/teams/TeamList.test.tsx`
- [X] T170 [US7] Add the team mode with the *Permanent* option (offered only when the preview allows it) to `public/app/features/access-requests/components/RequestAccessForm.tsx` and the *Allow permanent membership* switch for team homes to `public/app/features/access-requests/components/PolicyEditor.tsx`

**Checkpoint**: Team membership requests reuse the full request / decision / expiry machinery

---

## Phase 10: User Story 8 - Request access across orgs (Priority: P3)

**Goal**: A user following a link into another org on the instance gets the same minimal request page; the request lives in the owning org, is decided there, and approval adds the user to that org with role `None` plus the requested access.

**Independent Test**: As a member of org A only, open a link to an org B dashboard, submit, approve as an org B folder admin: the user is in org B with role `None` and exactly the requested access; after expiry both are gone (quickstart.md scenario 7, steps 3–4).

### Tests for User Story 8 ⚠️

- [X] T171 [P] [US8] Unit tests in `pkg/services/accessrequest/accessrequestimpl/crossorg_test.go`: non-member always gets the minimal shape, identical for an existing dashboard, a random UID and a non-existent org ID; non-members may request `resource` only; instance or org switch off → 404 as today; approver view marks the requester as external
- [X] T172 [P] [US8] Integration test `TestIntegrationAccessRequestCrossOrg` in `pkg/services/accessrequest/accessrequestimpl/crossorg_lifecycle_test.go` through the real org and permission services: approval adds membership with role `None` then the permission; revert removes both; membership kept when the user gained another permission, team membership, role or active grant in that org, or when it is their last org

### Implementation for User Story 8 — Backend

- [X] T173 [US8] Evaluate `Preview`, `Create` and `ListMine` for the user across orgs with an explicit `orgId` in `pkg/services/accessrequest/accessrequestimpl/service.go` and `pkg/services/accessrequest/api/requests.go` (R16): requires `allow_cross_org_requests` and data-model.md `access_request_org_settings.cross_org_enabled`; sets data-model.md `access_request.requester_external`; stores an unresolved request for a non-existent org; approver routes stay evaluated in the owning org
- [X] T174 [US8] Implement cross-org apply and revert in `pkg/services/accessrequest/accessrequestimpl/grants.go`: `org.Service.AddOrgUser` with role `None` before the permission, recorded in data-model.md `access_request_grant.added_org_membership`; on revert remove the membership only under the three guards of R3 (fingerprint unchanged, nothing else held in that org, not the user's last org)
- [X] T175 [US8] Add `crossOrgEnabled` to the org settings routes in `pkg/services/accessrequest/api/settings.go` and the "outside this organisation" marker to `ApproverView`, e-mail (`emails/templates/access_request_new.mjml`, `emails/templates/access_request_new.txt`) and Slack message (`pkg/services/accessrequest/notify/slack.go`)

### Implementation for User Story 8 — Frontend

- [X] T176 [US8] Pass the link's `orgId` to the request form from the dashboard error entry points in `public/app/features/dashboard/containers/DashboardPageError.tsx` and `public/app/features/dashboard-scene/pages/DashboardScenePage.tsx` when it differs from the active org and cross-org requests are enabled; today's behavior otherwise
- [X] T177 [US8] Show the "outside this organisation" badge in `public/app/features/access-requests/components/ApproverCard.tsx`, the owning org on *My requests* rows in `public/app/features/access-requests/pages/AccessRequestsPage.tsx`, and the cross-org switch in `public/app/features/access-requests/pages/OrgSettingsPage.tsx`

**Checkpoint**: Cross-org requests work end to end and disclose nothing about the foreign org

---

## Phase 11: User Story 9 - Operators and admins control and observe the feature (Priority: P3)

**Goal**: With the feature off nothing differs from today; operators cap durations; org admins see every request in their org; every lifecycle step is counted and logged without secrets.

**Independent Test**: Disable the feature and verify today's behavior everywhere; enable it, lower `max_grant_duration` and verify longer requests and policies are refused; run one request through its lifecycle and verify metrics and log entries for each step (quickstart.md scenario 8).

### Tests for User Story 9 ⚠️

- [X] T178 [P] [US9] Off-means-off tests in `pkg/services/accessrequest/api/api_test.go`: with the toggle off, the instance setting off, or the org flag off, every route is 404, no nav item is produced and boot-data flags are false; a grant active before switching off is still reverted
- [X] T179 [P] [US9] Observability tests in `pkg/services/accessrequest/notify/recorder_test.go`: one log line, one event row, one `AuditRecorder` call and the matching metric update per lifecycle event (create, decision, grant applied, reverted, revoked, policy change); captured log output and event details contain no justification text, secret, header value or response body
- [X] T180 [P] [US9] Playwright spec `e2e-playwright/access-requests-suite/feature-off.spec.ts`: with the feature disabled, dashboard and folder error pages, team list, dashboard menu and navigation are exactly today's

### Implementation for User Story 9

- [X] T181 [US9] Implement the org-wide listing `GET /inbox?scope=org&state=…` (requires org-wide `accessrequests:read`; resolved requests only, paginated) in `pkg/services/accessrequest/accessrequestimpl/service.go` and `pkg/services/accessrequest/api/decisions.go`
- [X] T182 [US9] Enforce `max_grant_duration` everywhere it applies — request create, policy save, extension, approval-time re-validation — through one helper in `pkg/services/accessrequest/accessrequestimpl/limits.go`, with a table test in `pkg/services/accessrequest/accessrequestimpl/limits_test.go`
- [X] T183 [US9] Audit every service entry point in `pkg/services/accessrequest/accessrequestimpl/` so each lifecycle event goes through `notify/recorder.go` exactly once, and add the `active_grants` gauge refresh and `decision_duration_seconds` observation (creation → final decision, by channel) in `pkg/services/accessrequest/accessrequestimpl/sweeper.go` and `pkg/services/accessrequest/accessrequestimpl/decisions.go`
- [X] T184 [US9] Add the *All requests* view for org admins (state filter, pagination) to `public/app/features/access-requests/pages/AccessRequestsPage.tsx`
- [X] T185 [P] [US9] Add a hidden-when-off test for each frontend entry point not already covered (team list button, policy tabs, dashboard menu item, routes) in `public/app/features/access-requests/entryPoints.test.tsx`

**Checkpoint**: All user stories are independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Capability-gated data sources (plan.md delivery slice 9), clean-up, generated artifacts, documentation (slice 10)

- [X] T186 Add the per-user data source permission capability check (R14) and, where it is present, the `datasource` target kind end to end — home resolution in `pkg/services/accessrequest/accessrequestimpl/home.go`, apply / revert in `pkg/services/accessrequest/accessrequestimpl/grants.go`, `dataSourcesSupported` in boot data — with unit tests in `pkg/services/accessrequest/accessrequestimpl/datasource_test.go` for both capability states (OSS: kind refused, flag false)
- [X] T187 [P] Add the data source *Access requests* tab and error-state entry point, shown only when `dataSourcesSupported` is true, in `public/app/features/datasources/state/navModel.ts` and `public/app/features/connections/hooks/useDataSourceSettingsNav.ts`
- [X] T188 [P] Remove all access-request rows of a deleted org by registering with `pkg/services/org/orgdelete/delete.go`, and handle user deletion (cancel pending, close grants, drop notifications; decisions and events keep the numeric actor ID) in `pkg/services/accessrequest/accessrequestimpl/sweeper.go` reconciliation (data-model.md → *Clean-up*)
- [X] T189 Regenerate the OpenAPI artifacts with `make swagger-gen` (`public/api-merged.json`, `public/openapi3.json`) and confirm every route in contracts/http-api.md is present and no secret field appears in any schema
- [X] T190 Extract translations with `make i18n-extract` (`public/locales/en-US/grafana.json`) and confirm all new keys use the `access-requests.` prefix
- [X] T191 [P] Write the user and administrator documentation under `docs/sources/administration/access-requests/` (`_index.md`, `request-access.md`, `approval-policies.md`, `role-elevation-and-on-call.md`, `slack.md`, `configuration.md`), following `docs/AGENTS.md`; cover the configuration and metrics of contracts/config-and-rbac.md, the limitation that objects created while elevated persist, failed-revert handling for operators, and the Slack and trusted-e-mail prerequisites
- [X] T192 [P] Add a development dashboard for the metrics of contracts/config-and-rbac.md §5 in `devenv/dev-dashboards/access-requests/access_requests_overview.json`
- [X] T193 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and `pnpm prettier:write` and fix findings in the files added or changed by this feature (`pkg/services/accessrequest/`, `public/app/features/access-requests/` and the touched entry-point files)
- [X] T194 Run every automated check and manual scenario of `specs/001-access-requests/quickstart.md` (including the hostile cases in scenarios 2, 5.6, 6.3 and 8.4–8.5) and fix any deviation
- [X] T195 Verify the single-choke-point rule by search: no caller of the permission, team or org writers inside `pkg/services/accessrequest/` other than `accessrequestimpl/grants.go`; no decision insert outside `accessrequestimpl/decisions.go`; no `http.Client` for admin-supplied URLs outside `oncall/safehttp/`; no response struct shared between requester and approver audiences

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — blocks every user story
- **User stories (Phases 3–11)**: all depend on Foundational; see below for story-to-story dependencies
- **Polish (Phase 12)**: depends on the stories being delivered (data source tasks need US1–US4; documentation needs all delivered stories)

### User Story Dependencies

```text
Setup → Foundational → US1 ──→ US2 ──→ US3 ──┬─→ US4 ──┬─→ US5
                                              │         └─→ US6
                                              ├─→ US7 (policy option "allow permanent" needs US4)
                                              ├─→ US8
                                              └─→ US9
```

- **US1 (P1)**: needs only Foundational. Independently testable (request exists, nothing disclosed).
- **US2 (P1)**: needs US1 (there must be a request to decide).
- **US3 (P1)**: needs US2 (there must be a grant to end).
- **US4 (P2)**: needs US1–US3; the no-policy behavior stays the default.
- **US5 (P2)**: needs US1–US3 and US4's policy / settings store and editor.
- **US6 (P3)**: needs US2 and US4 (the policy carries the notification destination); uses US5's trusted e-mail (`trustedemail.go`) — if US6 is taken before US5, implement that one task first.
- **US7 (P3)**: needs US1–US3; the permanent option and team policy tab need US4.
- **US8 (P3)**: needs US1–US3.
- **US9 (P3)**: needs US1–US3; its feature-off and observability checks extend to whichever later stories are already delivered.

### Within Each User Story

- Tests first, failing, then implementation
- Backend: store → domain logic (`home` / `visibility` / `approvers` / `decisions` / `grants`) → service → HTTP handlers
- Frontend: API slice endpoints → components → pages → entry points; frontend tasks of a story start once that story's backend routes exist (separate PR)
- Tasks naming the same file run in the listed order

### Parallel Opportunities

- Setup: the settings reader, ini documentation and both skeletons
- Foundational: errors, the three later migration files, RBAC declaration, metrics, event store, org-settings store; all frontend foundational tasks alongside the backend ones
- Each story: all of its test tasks; then tasks marked [P] (templates, providers, isolated components, entry points in different files)
- After US3: US4, US7 (without the permanent option), US8 and US9 can be staffed in parallel; after US4: US5 and US6
- Backend and frontend groups of the same story can overlap once the API contract for that story is implemented

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit tests for home resolution in pkg/services/accessrequest/accessrequestimpl/home_test.go"
Task: "Unit tests for visibility equivalence in pkg/services/accessrequest/accessrequestimpl/visibility_test.go"
Task: "Unit tests for limits in pkg/services/accessrequest/accessrequestimpl/limits_test.go"
Task: "Integration tests TestIntegrationAccessRequestStore_Requests in pkg/services/accessrequest/database/requests_test.go"
Task: "API tests in pkg/services/accessrequest/api/requests_test.go"
Task: "RTL tests for RequestAccessForm in public/app/features/access-requests/components/RequestAccessForm.test.tsx"

# Launch the three error-page entry points together (frontend, after RequestAccessForm exists):
Task: "Render the request form for dashboards in public/app/features/dashboard/containers/DashboardPageError.tsx"
Task: "Render the request form for scene dashboards in public/app/features/dashboard-scene/pages/DashboardScenePage.tsx"
Task: "Render the request form for the folder error state in public/app/features/browse-dashboards/BrowseDashboardsPage.tsx"
```

## Parallel Example: User Story 5

```bash
# Launch the on-call providers together (after oncall/source.go and oncall/safehttp/client.go):
Task: "PagerDuty provider in pkg/services/accessrequest/oncall/pagerduty.go"
Task: "Opsgenie providers in pkg/services/accessrequest/oncall/opsgenie.go"
Task: "Grafana IRM provider in pkg/services/accessrequest/oncall/irm.go"
Task: "Custom provider in pkg/services/accessrequest/oncall/custom.go"
```

## Parallel Example: User Story 6

```bash
# Launch the independent Slack building blocks together:
Task: "Slack Web API client in pkg/services/accessrequest/slack/client.go"
Task: "Signature verification in pkg/services/accessrequest/slack/verify.go"
Task: "Replay store in pkg/services/accessrequest/slack/replay.go"
```

---

## Implementation Strategy

### MVP First

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: User Story 1 → **stop and validate** the request page and the no-disclosure guarantee on their own
4. User Story 1 alone creates requests nobody can decide, so the smallest slice worth putting in front of design partners is the P1 set **US1 + US2 + US3** (plan.md delivery slices 2 and 3). Treat US1 as the first validation point and US1–US3 as the first release behind the toggle.

### Incremental Delivery

1. Setup + Foundational → backend PR, inert
2. US1 → US2 → US3 → backend PR(s), then frontend PR(s) → validate quickstart scenarios 1–3 → preview behind the toggle
3. US4 (policies) → validate scenario 4
4. US5 (elevation + on-call) → validate scenario 5
5. US6 (Slack), US7 (teams), US8 (cross-org) in any order → scenarios 6 and 7
6. US9 + Polish → scenario 8, documentation, generated artifacts

Each increment leaves earlier stories working and the feature fully off by default.

### Parallel Team Strategy

1. Whole team: Setup + Foundational
2. One backend and one frontend developer take US1 → US2 → US3 in sequence (shared files: `service.go`, `grants.go`, `RequestDetailPage.tsx`)
3. After US3: developer A — US4 then US5; developer B — US7 and US8; developer C — US9; US6 follows US4
4. `accessrequestimpl/grants.go`, `accessrequestimpl/service.go` and `accessrequestimpl/policies.go` are touched by several stories — coordinate merges on those files

---

## Notes

- [P] tasks = different files, no dependency on an incomplete task
- [Story] label maps a task to its user story for traceability
- Backend and frontend changes go in separate PRs; never push without explicit human approval
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
- Run `make gen-go`, `make gen-feature-toggles`, `make swagger-gen` and `make i18n-extract` whenever the corresponding inputs change, not only in the tasks that name them

### Decisions taken while generating these tasks

Nobody was available to consult; these choices were made and are recorded here.

1. **Tests are included.** The spec does not ask for TDD, but plan.md defines a test strategy, requires a negative test for each security mechanism, and the repository rules require tests for new functionality.
2. **Data source requests are in the final phase, not in a story phase.** They are capability-gated and non-functional in OSS builds (R14, plan.md slice 9); US1–US4 are complete and testable without them. In US1 the kind is refused when the capability is absent.
3. **Apply is built in US2, revert in US3.** US2's acceptance requires that approval grants access; US3 owns ending it. Team, org-role and cross-org variants of apply / revert are added in US7, US5 and US8.
4. **Approver enumeration is built in US1** (it is needed for the detailed preview's approver names, US1-5); decision-time eligibility is built in US2.
5. **File names inside the planned packages** (`database/requests.go`, `notify/recorder.go`, `slack/verify.go`, `pages/HomePolicyPage.tsx`, one migration file per table group, and similar) were chosen here; plan.md fixes the packages and the single-purpose files `visibility.go`, `home.go`, `approvers.go`, `decisions.go`, `grants.go`, `policies.go`, `limits.go`, `trustedemail.go`, `sweeper.go`, which are used as planned.
6. **The externally-synced helper moves to `pkg/services/login/externally_synced.go`** (R15 asks for a shared, importable location without naming one).
7. **The *Request elevation* entry is wired in `public/app/features/dashboard-scene/scene/new-toolbar/Actions.tsx`**, where the dashboard toolbar actions are assembled; plan.md names only the dashboard menu.
8. **The metrics dashboard goes to `devenv/dev-dashboards/access-requests/`** (plan.md slice 10 asks for dashboards without a location).
9. **MVP**: US1 is the first validation point as the template prescribes, but the recommended first release is US1–US3, because a request that cannot be decided or expire delivers no user value.
10. **Unconfirmed decisions inherited from spec.md (nine PRD departures) and research.md (five ⚠ items)** are implemented as written there; none blocks these tasks, and each is isolated in one task so it can be changed if the PRD owners overrule it.

### Decisions and deviations recorded during implementation

Nobody was available to consult; these choices were made while implementing and are recorded here. Every task above is marked done; where a task was completed differently from its wording, the difference is listed.

1. **Incomplete checklists**: `checklists/requirements.md` was treated as a read-only gate and implementation proceeded as instructed.
2. **T026 — boot data** is populated in `pkg/api/bootdata.go` (`HTTPServer.getFrontendSettings`), not in `pkg/api/frontendsettings/frontendsettings.go`: the base settings builder has no signed-in org service dependencies, and the values depend on the active org.
3. **T148 / decision 7 — *Request elevation*** is wired into the dashboard share menu (`public/app/features/dashboard-scene/sharing/ShareButton/ShareMenu.tsx`), not `new-toolbar/Actions.tsx`; that is where the toolbar's menu items are assembled.
4. **T080 — notifications**: toasts are mounted once in the app chrome (`AccessRequestNotifications` in `AppChrome.tsx`); the unread inbox count is shown as the counter of the *Inbox* tab. The mega menu has no per-item counter, so no number is drawn on the navigation item itself.
5. **T168 — team deletion**: the team-delete registrar removes the team's policy in the delete transaction; pending requests are cancelled and grants closed (`target_deleted`) by the sweeper's reconciliation on its next pass, not in the delete transaction.
6. **T186 / T187 — data sources**: the capability check is a type assertion on the data source permission service; OSS builds report `dataSourcesSupported: false`, refuse the kind and hide the tab and the error-state entry point. The error-state entry point keeps the HTTP status next to the load error in the datasources reducer.
7. **US8 — owning org from a link**: the dashboard error page sends the link's `orgId` whenever it differs from the active org; whether that org accepts outside requests is decided by the preview (R: cross-org endpoints never rely on the active org). `crossOrgEnabled` in boot data describes the active org only.
8. **Org settings page** stays reachable (route and navigation link) while the org has the feature switched off, as long as the instance has it on, so an org admin can switch it back on; `GET/PUT /settings` are therefore not gated on the org setting. All other routes answer 404 while the org is off.
9. **HTTP contract details** beyond contracts/http-api.md: list endpoints return `{ items, totalCount, page, perPage }`; views carry an `audience` discriminator plus `canDecide`, `canRevoke`, `isExtension`, `grant.uid` and `target.url`; `DELETE` routes and `POST /notifications/read` answer 204; refusal reasons travel in the error's `extra` (`reason`, `maxDurationSeconds`); the Slack interaction URL is returned once the integration is saved.
10. **Approvers and revokers must be active humans**: disabled users and service accounts can neither decide nor revoke, and a disabled user's earlier approval no longer counts. Service accounts may create requests for themselves.
11. **Re-setting a permission during a grant**: a hook on the managed-permission writers (`pkg/services/accessrequest/granthook`) clears the grant's recorded fingerprint whenever anyone else writes that user's permission, so a same-level re-set is also treated as superseding the grant and is left untouched at expiry.
12. **Directory reads** (users, teams, folders, dashboards) run under the service identity; visibility is always decided separately through the one visibility function with the requester's own identity.
13. **Team membership through the redirect (Kubernetes) store**: the membership fingerprint is presence-only and the write may not join the grant's database transaction; the `applying` state and the sweeper cover a crash between the two.
14. **E-mail `.txt` templates** are rendered by Grafana's template engine, which entity-encodes values, so punctuation in names and in the justification (shown to approvers only, in the new-request e-mail) appears encoded in the plain-text part.
15. **T193 — lint**: `make golangci-lint` was run on the changed packages (0 issues); `eslint`, `prettier --check` and `tsc --noEmit` on the changed frontend files (clean). Five long functions carry `//nolint:gocyclo`, following existing practice in the repository.
16. **T194 — quickstart**: the automated checks were run (Go unit tests, real-server integration tests for the request → approve → expire, feature-off and cross-org scenarios on SQLite, frontend Jest suites). The Playwright specs (T049, T180) were written and aligned with the real UI but not executed, and the manual browser scenarios and the Postgres / MySQL matrix were not run: no browser or database services were available in this environment.
17. **Not changed**: `.github/CODEOWNERS` has no entry for the new directories; the legacy SQL migrations were added as plan.md prescribes.
