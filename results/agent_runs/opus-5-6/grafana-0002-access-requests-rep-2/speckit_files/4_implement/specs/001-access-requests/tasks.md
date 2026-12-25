---

description: "Task list for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-api.md, slack.md, operations.md), quickstart.md

**Tests**: Included. The plan's Test strategy and the repository's `AGENTS.md` both require them. Use `testing/synctest` for anything involving time, `TestIntegrationAccessRequests*` for tests that need the SQL matrix, and the `frontend-testing-strategy` and `add-e2e-selectors` skills for frontend work.

**Organization**: Tasks are grouped by user story. Within a story, **Backend** and **Frontend** tasks go in separate pull requests, backend first.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1 to US7)
- `Rn` refers to a section of research.md, `FR-nnn` to a requirement in spec.md

## Path Conventions

- `$AR` = `pkg/services/accessrequests`
- `$FE` = `public/app/features/access-requests`
- All other paths are relative to the repository root
- Field constraints are defined only in data-model.md. Tasks cite them as data-model.md `table.column`; read the definition there before implementing

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggles, settings and package skeleton

- [X] T001 Register `accessRequests` (experimental, off, `Generate{LegacyGo: true, React: true}`) and `accessRequests.orgAdminElevation` (off) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`
- [X] T002 [P] Add the `[access_requests]` settings of contracts/operations.md, with their clamping rules, in new `pkg/setting/setting_access_requests.go`; load them from `pkg/setting/setting.go`; document them in `conf/defaults.ini` and `conf/sample.ini`; test defaults, clamping and allowlist parsing in `pkg/setting/setting_access_requests_test.go`
- [X] T003 [P] Define the domain types, enums, legal state transitions and level ordering in `$AR/models.go`, the `errutil` errors in `$AR/errors.go`, and the service interface in `$AR/accessrequests.go`. Values come from data-model.md `access_request.kind`, data-model.md `access_request.target_kind`, data-model.md `access_request.level`, data-model.md `access_request.home_kind`, data-model.md `access_request.state`, data-model.md `access_grant.status` and data-model.md `access_grant.end_reason`
- [X] T004 [P] Add ownership entries for `/pkg/services/accessrequests/`, `/public/app/features/access-requests/` and the new e2e spec to `.github/CODEOWNERS`, using the identity/access squad that owns the neighbouring entries

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, attribution of writes, standing authority and wiring. The ledger hooks land before any grant can exist, so no grant is ever unattributed (plan, Delivery steps 0 and 1).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage

- [X] T005 Create `pkg/services/sqlstore/migrations/access_request_mig.go` with `access_request` and all its indexes, and register it last in `pkg/services/sqlstore/migrations/migrations.go`. Columns follow data-model.md `access_request.uid`, data-model.md `access_request.org_id`, data-model.md `access_request.requester_id`, data-model.md `access_request.requester_uid`, data-model.md `access_request.requester_login`, data-model.md `access_request.requester_name`, data-model.md `access_request.requester_org_id`, data-model.md `access_request.kind`, data-model.md `access_request.target_kind`, data-model.md `access_request.target_uid`, data-model.md `access_request.target_title`, data-model.md `access_request.level`, data-model.md `access_request.duration_seconds`, data-model.md `access_request.permanent`, data-model.md `access_request.justification`, data-model.md `access_request.home_kind`, data-model.md `access_request.home_uid`, data-model.md `access_request.context_dashboard_uid`, data-model.md `access_request.state`, data-model.md `access_request.version`, data-model.md `access_request.pending_key`, data-model.md `access_request.extends_grant_id`, data-model.md `access_request.resource_snapshot`, data-model.md `access_request.expires_at` and data-model.md `access_request.decided_at`
- [X] T006 Add `access_request_decision`, `access_request_event` and `access_request_notification` to `pkg/services/sqlstore/migrations/access_request_mig.go`:
  - Decision: data-model.md `access_request_decision.request_id`, data-model.md `access_request_decision.author_kind`, data-model.md `access_request_decision.author_id`, data-model.md `access_request_decision.author_name`, data-model.md `access_request_decision.author_login`, data-model.md `access_request_decision.decision`, data-model.md `access_request_decision.channel`, data-model.md `access_request_decision.source_type`, data-model.md `access_request_decision.comment`, and the unique key on author
  - Event: data-model.md `access_request_event.request_id`, data-model.md `access_request_event.type`, data-model.md `access_request_event.actor_kind`, data-model.md `access_request_event.actor_id`, data-model.md `access_request_event.actor_name`, data-model.md `access_request_event.channel`, data-model.md `access_request_event.data`
  - Notification: data-model.md `access_request_notification.request_id`, data-model.md `access_request_notification.event_type`, data-model.md `access_request_notification.channel`, data-model.md `access_request_notification.recipient`, data-model.md `access_request_notification.dedupe_key`, data-model.md `access_request_notification.status`, data-model.md `access_request_notification.attempts`, data-model.md `access_request_notification.next_attempt_at`, data-model.md `access_request_notification.last_error`, data-model.md `access_request_notification.slack_integration_uid`, data-model.md `access_request_notification.slack_token_hash`, data-model.md `access_request_notification.slack_channel_id`, data-model.md `access_request_notification.slack_message_ts`
- [X] T007 Add `access_grant`, `access_standing` and `access_grant_effect` to `pkg/services/sqlstore/migrations/access_request_mig.go`:
  - Grant: data-model.md `access_grant.uid`, data-model.md `access_grant.request_id`, data-model.md `access_grant.org_id`, data-model.md `access_grant.user_id`, data-model.md `access_grant.target_kind`, data-model.md `access_grant.target_uid`, data-model.md `access_grant.level`, data-model.md `access_grant.status`, data-model.md `access_grant.added_org_membership`, data-model.md `access_grant.starts_at`, data-model.md `access_grant.ends_at`, data-model.md `access_grant.end_reason`, data-model.md `access_grant.reminded_at`, data-model.md `access_grant.attempts`, data-model.md `access_grant.next_attempt_at`, data-model.md `access_grant.last_error`, data-model.md `access_grant.lease_until`, data-model.md `access_grant.version`
  - Standing: data-model.md `access_standing.org_id`, data-model.md `access_standing.user_id`, data-model.md `access_standing.target_kind`, data-model.md `access_standing.target_uid`, data-model.md `access_standing.level`, data-model.md `access_standing.is_member`, data-model.md `access_standing.version`
  - Effect: data-model.md `access_grant_effect.grant_id`, data-model.md `access_grant_effect.org_id`, data-model.md `access_grant_effect.actor_id`, data-model.md `access_grant_effect.effect_kind`, data-model.md `access_grant_effect.target_kind`, data-model.md `access_grant_effect.target_uid`, data-model.md `access_grant_effect.principal_kind`, data-model.md `access_grant_effect.principal_id`, data-model.md `access_grant_effect.previous`, data-model.md `access_grant_effect.applied`, data-model.md `access_grant_effect.benefits_grantee`, data-model.md `access_grant_effect.disposition`, data-model.md `access_grant_effect.kept_by_id`
- [X] T008 Add `access_policy` and `access_asserted_email` to `pkg/services/sqlstore/migrations/access_request_mig.go`:
  - Policy: data-model.md `access_policy.org_id`, data-model.md `access_policy.home_kind`, data-model.md `access_policy.home_uid`, data-model.md `access_policy.approvers`, data-model.md `access_policy.required_approvals`, data-model.md `access_policy.max_duration_seconds`, data-model.md `access_policy.default_duration_seconds`, data-model.md `access_policy.allowed_kinds`, data-model.md `access_policy.allow_permanent`, data-model.md `access_policy.contact_point_uid`, data-model.md `access_policy.oncall_type`, data-model.md `access_policy.oncall_settings`, data-model.md `access_policy.oncall_secrets`, data-model.md `access_policy.elevation_state`, data-model.md `access_policy.slack_state`, data-model.md `access_policy.slack_fingerprint`, data-model.md `access_policy.slack_team_id`, data-model.md `access_policy.slack_channel_id`, data-model.md `access_policy.version`, data-model.md `access_policy.updated_by_id`, data-model.md `access_policy.updated_by_name`
  - Asserted email: data-model.md `access_asserted_email.user_id`, data-model.md `access_asserted_email.email`, data-model.md `access_asserted_email.auth_module`, data-model.md `access_asserted_email.asserted_at`
- [ ] T009 **Human step**: have a person review T005 to T008 and regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` using the command printed by `TestOSSMigrationIDsGolden`. An agent must not regenerate it; leave the test failing and report it. Migrations are frozen once merged, so column changes after this point are not possible
- [X] T010 Implement the SQL store in `$AR/accessrequestsimpl/store.go`: request insert that returns the existing row on a data-model.md `access_request.pending_key` conflict, compare-and-set on data-model.md `access_request.version`, decision insert that itself refuses the requester as author, grant lease acquire/release, outbox claim, event append, and inbox queries. Parameterized queries only; multi-row changes run in one transaction
- [X] T011 Write `TestIntegrationAccessRequestsStore` in `$AR/accessrequestsimpl/store_test.go`: uniqueness, stale version, self-decision refusal, duplicate decision author, lease exclusivity, outbox dedupe

### Attribution and standing access

- [X] T012 Create the leaf package `$AR/grantledger/` (imports only `db` and `identity`): `standing.go` with the `access_standing` store, a filter returning which users hold org Admin only through a grant, and an unexported-key context marker that identifies the feature's own reconciling writes
- [X] T013 Implement `BeforeWrite(ctx, Effect) error` in `$AR/grantledger/ledger.go` per R2 and R4. It runs in the caller's transaction and:
  - returns immediately for marked reconciling writes, and after one cheap lookup when neither actor nor subject has an open grant; it works with the toggle off
  - records an effect when the actor needed a grant to make the write, and treats a service account or token that is itself a recorded effect as its grantee
  - updates `access_standing` when somebody else changes a granted target, and moves the grant to `reverting` with end reason `admin_changed` when they set it below the granted level
  - fails closed: if the effect cannot be recorded, the write is refused
- [X] T014 Test T012 and T013 in `$AR/grantledger/ledger_test.go`: no open grant, standing access suffices, chained service account, third-party raise and lower, rollback with the caller, recording failure refuses the write
- [X] T015 Call the ledger inside the write transaction for `SetUserPermission`, `SetTeamPermission`, `SetBuiltInRolePermission` and `SetPermissions` (including team membership and creator defaults) in `pkg/services/accesscontrol/resourcepermissions/service.go` and `store.go`; pass the dependency through `pkg/services/accesscontrol/ossaccesscontrol/*.go`
- [X] T016 [P] Call the ledger from `AddOrgUser`, `UpdateOrgUser` and `RemoveOrgUser` in `pkg/services/org/orgimpl/store.go`, injected through `orgimpl/org.go`; removing a user marks their open grants in that org for ending with `user_removed` and restores nothing
- [X] T017 [P] Call the ledger from service account create, update, enable and `AddServiceAccountToken` in `pkg/services/serviceaccounts/manager/service.go` and `store.go`
- [X] T018 Add attribution tests in `$AR/accessrequestsimpl/attribution_test.go`: one case per legacy row of R4's table, plus a listing test that fails when a new caller of those stores skips the ledger, with a documented exemption list for Kubernetes rows until T139 to T141
- [X] T019 Implement `StandingAccess` in `$AR/accessrequestsimpl/standing.go` per R3 (FR-022 to FR-024): standing Admins of a folder, data source, team or org home; team expansion without grant-only memberships; exclusion of disabled users, service accounts, the requester and ledger effects. It must not use `ac.Evaluate`
- [X] T020 Test T019 in `$AR/accessrequestsimpl/standing_test.go`: inherited, team-based, basic-role (not an approver), grant-only, effect-only and disabled holders, and org admins with a lower standing role

### Identity

- [X] T021 [P] Reset `email_verified` in `pkg/services/user/userimpl/store.go` whenever the email changes and the caller did not set it explicitly, with a regression test in `store_test.go` for the R10 takeover. Ship as a standalone pull request
- [X] T022 Create `$AR/accessrequestsimpl/authn_hook.go`, a post-auth hook at priority 45 that stores provider-asserted addresses only when changed (data-model.md `access_asserted_email.email`), and a `ConfirmedEmail` lookup in `$AR/accessrequestsimpl/confirmed_email.go` that is case-insensitive and yields exactly one active user or none (FR-056). A failure in the hook must never break sign-in. Test both in `authn_hook_test.go` and `confirmed_email_test.go`
- [X] T023 [P] Add a method that drops the cached signed-in user for (org, user) to `user.Service` in `pkg/services/user/user.go`, implement it in `pkg/services/user/userimpl/user.go` and `legacy_user.go`, and update the fakes in `pkg/services/user/usertest/`

### Service, API and frontend skeleton

- [X] T024 [P] Add the three RBAC actions and scopes in `$AR/accesscontrol.go`; add them to `FolderAdminActions` in `pkg/services/accesscontrol/ossaccesscontrol/folder.go` and to a fixed role granted to org Admin. Do **not** add them to the team or data source Admin action lists (R3); test that existing folder, team and data source Admin levels still display as Admin
- [X] T025 [P] Implement org settings on `kvstore` (data-model.md, Org settings) and a single feature gate combining toggle, instance switch and org setting in `$AR/accessrequestsimpl/settings.go`. Creating and deciding use the gate; ending grants never does (FR-038)
- [X] T026 [P] Implement the metrics of contracts/operations.md in `$AR/accessrequestsimpl/metrics.go` with an injected registerer, following `contribute/backend/instrumentation.md`; test names, labels and duplicate registration
- [X] T027 [P] Implement one event recorder in `$AR/accessrequestsimpl/events.go` that appends the timeline event, writes the structured log line and calls the audit logger (`pkg/apiserver/auditing`) for every FR-059 action, with the log keys and exclusions of contracts/operations.md
- [X] T028 Assemble the service in `$AR/accessrequestsimpl/service.go`, add the Wire providers in `pkg/server/wire.go`, register an empty sweeper in `pkg/registry/backgroundsvcs/background_services.go`, add fakes in `$AR/accessrequeststest/`, and run `make gen-go`. Confirm there is no import cycle
- [X] T029 Create the route skeleton in `$AR/api/api.go`: interactive-human-user check (FR-003), feature gate answering an identical 404, coarse RBAC middleware that also accepts `teams.permissions:write` and `datasources.permissions:write`, and per-user in-memory limiters in `$AR/api/ratelimit.go`. Test refusal of service accounts, API keys, anonymous and public-dashboard viewers in `$AR/api/api_test.go`
- [X] T030 [P] Serve `/access-requests` and `/access-requests/*` to signed-in, non-anonymous users in `pkg/api/api.go` (`/admin/access-requests` requires org Admin)
- [X] T031 [P] Create the RTK Query API in `$FE/api/accessRequestsApi.ts`, register it in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts`, and add lazy routes in `$FE/routes.tsx` included from `public/app/routes/routes.tsx`. Pages other than `/access-requests/:uid` are absent with the toggle off

**Checkpoint**: With the toggle off, sign-in, permission writes and role changes behave as before. User stories can begin.

---

## Phase 3: User Story 1 - Request access from a blocked link (Priority: P1) 🎯 MVP

**Goal**: A blocked user requests dashboard, folder or data source access; an owner approves in Grafana; the access is applied and removed on time. Uses built-in policy defaults.

**Independent Test**: With no policy, block a user from a dashboard, request View, approve as a folder admin, confirm the dashboard opens, then confirm access is gone after the window (quickstart scenarios 1 to 5, 10 and 11).

### Tests for User Story 1

> Write these first and confirm they fail before implementing

- [X] T032 [P] [US1] Test home derivation, mismatched client-supplied homes, moved and deleted targets in `$AR/accessrequestsimpl/home_test.go`
- [X] T033 [P] [US1] Test the decision function in `$AR/accessrequestsimpl/decide_test.go`: self-decision, lost eligibility, disabled approver, temporary Admin, already decided, repeated identical decision, one and two approvals, denial
- [X] T034 [P] [US1] Test exact JSON key sets per viewer, sanitized data source URLs, identical 404 bodies, and history that stays readable after its users, resource and policy are deleted (FR-061) in `$AR/accessrequestsimpl/views_test.go` (SC-007)
- [X] T035 [P] [US1] Write a property test in `$AR/accessrequestsimpl/grants_test.go` comparing random grant, overlap, expire and third-party change sequences with a simple model (SC-006), plus a crash after every apply and revert step followed by a restart
- [X] T036 [P] [US1] Test the sweeper under `synctest` in `$AR/accessrequestsimpl/sweeper_test.go`: ends on time, start-up recovery, capped backoff, 7-day expiry, running with the feature off, outbox retry
- [X] T037 [P] [US1] Write `TestIntegrationAccessRequestsConcurrency` in `$AR/accessrequestsimpl/concurrency_test.go`: simultaneous decisions, duplicate creates, two sweepers applying, reverting and notifying once

### Backend for User Story 1

- [X] T038 [P] [US1] Implement target resolution and home derivation in `$AR/accessrequestsimpl/home.go` with a read-only system identity (FR-016, FR-017). Offer data source targets only when `dspermissions.enforcement` is licensed
- [X] T039 [P] [US1] Implement effective policy lookup in `$AR/accessrequestsimpl/policy.go`: nearest folder upwards, org default, then built-in defaults
- [X] T040 [P] [US1] Build the sanitized resource snapshot in `$AR/accessrequestsimpl/card.go` for data-model.md `access_request.resource_snapshot`, with the FR-011 fields, at most 50 dashboard titles, and URLs stripped of credentials and query strings
- [X] T041 [US1] Implement preview, create, get, list and cancel in `$AR/accessrequestsimpl/service.go` (plan, Creating a request, steps 1 to 4). Validate data-model.md `access_request.justification`, data-model.md `access_request.duration_seconds` and data-model.md `access_request.level` on the server; refuse equal or higher existing access; count the hourly limit in the database (FR-006). The inbox approver query must return only requests the caller is currently eligible to decide, with a total count
- [X] T042 [US1] Implement separate requester and approver view builders in `$AR/accessrequestsimpl/views.go` to the exact field lists in contracts/http-api.md (FR-009 to FR-014); others get not-found
- [X] T043 [US1] Implement the only decision path in `$AR/accessrequestsimpl/decide.go` (plan, Deciding): lock by version, reload policy, re-resolve the target, recheck eligibility and account status, refuse the requester, insert the decision with data-model.md `access_request_decision.comment` and data-model.md `access_request_decision.channel`, recount approvals from still-eligible authors, and create the `applying` grant in the same transaction
- [X] T044 [US1] Implement `Reconcile(org, user, target)` and the grant-ID-only write identity in `$AR/accessrequestsimpl/grants.go` (FR-030, FR-032, FR-033) for dashboard, folder and data source targets. Refuse to apply when the user's existing direct permissions map to no known level, or when a Kubernetes redirect is on for the target. The redirect clients need a request context, so the sweeper could not revert through them until T138
- [X] T045 [US1] Implement leased write-ahead apply and end in `$AR/accessrequestsimpl/grants.go`: start the window only once applied, roll back a failed apply, set data-model.md `access_grant.ends_at` and data-model.md `access_grant.lease_until`, and retry idempotently. If the org, user or membership is gone, end without restoring anything
- [X] T046 [US1] At the end of a grant, process recorded `resource_permission`, `team_member`, `org_role` and `org_member` effects in `$AR/accessrequestsimpl/grants.go` before reconciling: undo those that benefit the grantee, mark the others `listed` (FR-036, data-model.md `access_grant_effect.disposition`), and count permission rows with no ledger entry as unattributed
- [X] T047 [US1] Clear the signed-in user and permission caches and reload permissions on the acting server after each change, and add the one-second `access_grant.updated` poller for other servers in `$AR/accessrequestsimpl/caches.go`, active only while the feature is on or grants are open (R6). `GET /{uid}` clears local caches before reporting a grant active
- [X] T048 [US1] Implement the sweeper in `$AR/accessrequestsimpl/sweeper.go` per R7: ends, stuck applies, failed reverts, 7-day expiry, undelivered notifications, and closing or re-routing pending requests whose target was deleted or moved. Log at error from the fifth failed revert
- [X] T049 [P] [US1] Add `access_request_created`, `access_request_decided` and `access_request_ended` templates (`.mjml` and `.txt`) in `emails/templates/`, escape user text, link only to the request page with `via=email`, and build the output into `public/emails/`
- [X] T050 [US1] Implement outbox delivery by email in `$AR/accessrequestsimpl/notify.go` (FR-046, FR-047): each eligible approver on creation, never the requester; the requester on decision, apply failure and end. A failed send never fails the request; use data-model.md `access_request_notification.dedupe_key`
- [X] T051 [US1] Add preview, create, get, list, decision and cancel handlers with DTOs and swagger annotations in `$AR/api/requests.go`, mapping errors as in contracts/http-api.md; `ownerOrgId` returns 404 until US7, and kinds `team` and `org_role` are refused until US6 and US3. Test status codes and rate limits in `$AR/api/requests_test.go`
- [X] T052 [US1] Record the US1 metrics (requests, decision time, active grants, revert failures, overdue) from the service and sweeper in `$AR/accessrequestsimpl/`
- [X] T053 [US1] In `pkg/api/api.go`, let signed-in, non-anonymous users past the guard on `/datasources/edit/*` and `/connections/datasources/edit/*` when the feature is on, because `datasources.EditPageAccess` otherwise turns requesters away before the frontend loads. Data source APIs keep their checks; test both toggle states
- [X] T054 [P] [US1] Add the *Access requests* navigation item in `pkg/services/navtree/navtreeimpl/navtree.go` for signed-in, non-anonymous users when the feature is on, without extra database queries

### Frontend for User Story 1

- [X] T055 [US1] Add typed preview, create, get, list, decide and cancel endpoints with cache tags in `$FE/api/accessRequestsApi.ts`
- [X] T056 [P] [US1] Build `RequestCard` in `$FE/components/RequestCard.tsx` and `Timeline` in `$FE/components/Timeline.tsx`: one layout for both views, user text rendered as plain text only
- [X] T057 [P] [US1] Build `RequestForm` in `$FE/components/RequestForm.tsx`: level, duration, justification, warnings and unavailable reasons from preview
- [X] T058 [P] [US1] Build `DecisionPanel` in `$FE/components/DecisionPanel.tsx`: approve and deny with an optional comment, reasons why the viewer cannot decide, and the already-decided state
- [X] T059 [US1] Build `$FE/pages/RequestPage.tsx` for `/access-requests/new` and `/access-requests/:uid`: poll every 5 s while open, pass `via=email` through to the decision, never decide on load, and move the requester to `targetUrl` when the grant becomes active (depends on T055 to T058)
- [X] T060 [P] [US1] Build `$FE/pages/InboxPage.tsx` with *My requests* and *Awaiting my decision*, state filter and paging
- [X] T061 [US1] Build `$FE/AccessBlocked.tsx`: call preview, render the request page on success, and render the original error unchanged on any failure or with the toggle off
- [X] T062 [US1] Use `AccessBlocked` for 403 and 404 in `public/app/features/dashboard/containers/DashboardPageError.tsx` (not for snapshots or provisioning previews), `public/app/features/datasources/components/DataSourceLoadError.tsx`, and `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx`, which today ignores the folder query's error. Pass the UID from callers where missing
- [X] T063 [P] [US1] Show the count of requests awaiting a decision on the navigation item in `public/app/core/components/AppChrome/MegaMenu/MegaMenuItem.tsx`, fetched only when the feature is on
- [X] T064 [P] [US1] Add selectors to `packages/grafana-e2e-selectors/src/selectors/pages.ts` and wire them into the US1 components
- [X] T065 [US1] Write behavior tests with a mocked API next to the components in `$FE/` (form, decision, timeline, page redirect, inbox, `AccessBlocked` fallback), and extend the tests of the three pages changed in T062
- [X] T066 [US1] Write the Playwright journey (blocked, request, approve, open) in `e2e-playwright/various-suite/access-requests.spec.ts`

**Checkpoint**: The core loop works without any policy or integration.

---

## Phase 4: User Story 2 - Set who decides and for how long (Priority: P1)

**Goal**: Owners set approvers, one or two approvals, durations and allowed kinds; org admins set the org default and org settings. Contact points are added in US4 and on-call sources in US3, so the editor never offers a setting that does nothing.

**Independent Test**: Set a two-approver policy on a folder, request access to a dashboard in it, and verify that neither one approval nor two by the same person grants access (quickstart scenario 6).

### Tests for User Story 2

- [X] T067 [P] [US2] Test policies in `$AR/accessrequestsimpl/policy_test.go`: inheritance and override, ceiling, default above maximum, disallowed kind and duration at create, stale version, grant-only Admin refused, approver outside the org, and policy change while a request is pending
- [X] T068 [P] [US2] Test the policy and settings endpoints in `$AR/api/policies_test.go`: who may read and write each home kind, `maxAllowedSeconds`, `source` and `inheritedFrom`, warnings

### Backend for User Story 2

- [X] T069 [US2] Implement save, read and delete in `$AR/accessrequestsimpl/policy.go` with standing-access checks (FR-042 to FR-044), validating data-model.md `access_policy.approvers`, data-model.md `access_policy.required_approvals`, data-model.md `access_policy.max_duration_seconds`, data-model.md `access_policy.default_duration_seconds`, data-model.md `access_policy.allowed_kinds`, data-model.md `access_policy.allow_permanent` and data-model.md `access_policy.version`. Return the `too_few_approvers` warning and record every change as an audit event
- [X] T070 [US2] Resolve explicit approvers (users and teams) into eligible approvers in `$AR/accessrequestsimpl/standing.go`, always adding org admins as eligible, and falling back to notifying org admins when nobody else qualifies
- [X] T071 [US2] Add policy `GET`, `PUT`, `DELETE` and `GET`/`PUT /settings` handlers with an ETag and swagger annotations in `$AR/api/policies.go`. Refuse `contactPointUid`, `onCall` and `elevation` with 400 until US4 and US3 implement them

### Frontend for User Story 2

- [X] T072 [US2] Add policy and settings endpoints to `$FE/api/accessRequestsApi.ts`
- [X] T073 [US2] Build `$FE/components/PolicyEditor.tsx`: approver picker, required approvals, durations with the ceiling shown, allowed kinds, inherited state, warnings and stale-version handling
- [X] T074 [P] [US2] Add the folder tab: `$FE/pages/FolderPolicyPage.tsx`, route in `public/app/routes/routes.tsx`, tab in `public/app/features/folders/state/navModel.ts`
- [X] T075 [P] [US2] Add the team tab in `public/app/features/teams/TeamPages.tsx` and `public/app/features/teams/state/navModel.ts`
- [X] T076 [P] [US2] Add the data source tab in `public/app/features/datasources/state/navModel.ts` and `public/app/features/connections/Connections.tsx`, shown only where data source permissions are enforced
- [X] T077 [P] [US2] Build `$FE/pages/OrgSettingsPage.tsx` (feature on/off, elevation on/off, default policy) and add its item in `pkg/services/navtree/navtreeimpl/admin.go` (backend pull request)
- [X] T078 [US2] Write behavior tests for the editor, tabs and settings page next to their files in `$FE/` and the changed feature folders

**Checkpoint**: US1 and US2 both work independently of any integration.

---

## Phase 5: User Story 3 - On-call responder gets in without waiting (Priority: P1)

**Goal**: Role elevation from a dashboard, approved automatically for a confirmed on-call user, otherwise by named approvers.

**Independent Test**: Enable elevation on a folder with a stubbed on-call source, request Editor as an on-call and an off-call user, and compare outcomes (quickstart scenarios 7 to 9).

### Tests for User Story 3

- [X] T079 [P] [US3] Test the outbound client in `$AR/oncall/httpclient_test.go`: each blocked range in IPv4, mapped and NAT64 forms, DNS rebinding, redirects, dropped headers, allowlist entries, ignored proxies, oversized and slow responses
- [X] T080 [P] [US3] Test the four sources against recorded fixtures in `$AR/oncall/sources_test.go`, including HTML, malformed JSON, empty results and bad expressions (FR-054)
- [X] T081 [P] [US3] Test elevation in `$AR/accessrequestsimpl/elevation_test.go`: every FR-018 to FR-021 rule, invisible or unrelated dashboards, suspension on each kind of change, subfolder policies, org Admin never automatic, on-call match with two required approvals, unverified email, and fallback within 10 s under `synctest`
- [X] T082 [P] [US3] Test last-admin protection with temporary Admins in `pkg/services/org/orgimpl/store_test.go` and `pkg/api/org_users_test.go`, and provider role resets (including an asserted role equal to the temporary one) in `$AR/accessrequestsimpl/authn_hook_test.go`

### Backend for User Story 3

- [X] T083 [P] [US3] Implement the safe HTTP client in `$AR/oncall/httpclient.go` per R9, checking the connected address in `net.Dialer.Control` (FR-055)
- [X] T084 [US3] Define the source interface in `$AR/oncall/oncall.go` with the 8 s budget, 1 MiB limit, error metric and a cache keyed by data-model.md `access_policy.version` honouring `oncall_cache_ttl`
- [X] T085 [P] [US3] Implement `$AR/oncall/irm.go`, resolving host and credentials from the IRM plugin's settings
- [X] T086 [P] [US3] Implement `$AR/oncall/pagerduty.go` and `$AR/oncall/opsgenie.go` (US and EU)
- [X] T087 [P] [US3] Implement `$AR/oncall/custom.go` using `util.SearchJSONForStringSliceAttr`
- [ ] T088 [US3] Verify the IRM, PagerDuty and Opsgenie calls marked **Verify** in R9 against vendor documentation or a live account; correct the fixtures in `$AR/oncall/testdata/` and record the result in `specs/001-access-requests/research.md`. If no live account is available, say so there and leave this task open
- [X] T089 [US3] Accept and store on-call settings in `$AR/accessrequestsimpl/policy.go` (FR-052, FR-058): data-model.md `access_policy.oncall_type`, data-model.md `access_policy.oncall_settings`, and envelope-encrypted data-model.md `access_policy.oncall_secrets`, encrypted outside the transaction and cleared when type or destination changes. Register the column in `pkg/services/secrets/migrator/migrator.go`
- [X] T090 [US3] Implement data-model.md `access_policy.elevation_state` transitions in `$AR/accessrequestsimpl/policy.go` (FR-019, FR-020), including suspension when a non-admin changes the policy, and return the `elevation_suspended` warning
- [X] T091 [US3] Support kind `role` in `$AR/accessrequestsimpl/home.go` and `service.go`: check that the requester can view data-model.md `access_request.context_dashboard_uid` with a normal permission check, route to the folder only when elevation is enabled there, otherwise to the org; refuse org Admin while `accessRequests.orgAdminElevation` is off, and all elevation when the org setting is off
- [X] T092 [US3] After creation, look up the on-call source and pass a confirmed match to the decision function as author kind `oncall` with data-model.md `access_request_decision.source_type` in `$AR/accessrequestsimpl/service.go` and `decide.go`. A match satisfies all required approvals; any other result sends the notifications (FR-053, FR-054)
- [X] T093 [US3] Support `org_role` in `Reconcile` in `$AR/accessrequestsimpl/grants.go` via `orgService.UpdateOrgUser`, never lowering a role and preserving a role changed by an admin during the window; refuse while `kubernetesUsersRedirect` is on, until T138
- [X] T094 [US3] Exclude temporary Admins from `validateOneAdminLeftInOrg` in `pkg/services/org/orgimpl/store.go` and `orgHasOtherAdmin` in `pkg/api/org_users.go`, inside the existing transaction, with an explicit skip option for the feature's own revert (FR-035)
- [X] T095 [US3] Extend `$AR/accessrequestsimpl/authn_hook.go` so an asserted role becomes the standing role, ends open role grants with `idp_reset` and notifies the requester (FR-034). Move `isExternallySynced` from `pkg/api/login.go` to a shared helper and use it for the `role_managed_by_idp` warning and `role_reset_every_request` in preview
- [X] T096 [US3] At the end of a grant, disable service accounts and revoke tokens recorded as effects in `$AR/accessrequestsimpl/grants.go`, unless their disposition is `kept` (FR-036)
- [X] T097 [US3] Add `POST /{homeKind}/{homeUID}/test-oncall` in `$AR/api/policies.go` to the limits in contracts/http-api.md, using a stored secret only when type and destination are unchanged; accept `onCall` and `elevation` in `PUT`, and kind `org_role` in the request handlers in `$AR/api/requests.go` (FR-057)

### Frontend for User Story 3

- [X] T098 [US3] Add the test endpoint and on-call types to `$FE/api/accessRequestsApi.ts`, and role options, identity provider warnings and unavailable reasons to `$FE/components/RequestForm.tsx`
- [X] T099 [P] [US3] Build `$FE/components/OnCallSourceEditor.tsx`: per-type fields, write-only secrets that must be re-entered when the destination changes, and *Test source* output shown as plain text
- [X] T100 [US3] Add elevation enable, suspended and confirm states to `$FE/components/PolicyEditor.tsx`, with a recommendation to name users rather than teams as elevation approvers
- [X] T101 [P] [US3] Add a *More actions* menu with *Request elevation* in `public/app/features/dashboard-scene/scene/new-toolbar/actions/MoreActionsButton.tsx` and register it in `new-toolbar/Actions.tsx`, shown only when the feature is on
- [X] T102 [US3] Write behavior tests for the on-call editor, elevation states, role form and menu in `$FE/components/OnCallSourceEditor.test.tsx`, `PolicyEditor.test.tsx`, `RequestForm.test.tsx` and `public/app/features/dashboard-scene/scene/new-toolbar/actions/MoreActionsButton.test.tsx`

**Checkpoint**: All P1 stories work: the smallest useful design-partner preview (plan, Delivery steps 0 to 4).

---

## Phase 6: User Story 4 - Decide from Slack or email (Priority: P2)

**Goal**: Requests are posted to the policy's Slack contact point, with signed buttons where verified and a link everywhere else. Email links already work from US1.

**Independent Test**: Post a request to a contact point with a signing secret, send correctly signed, unsigned, altered and replayed clicks, and verify only the first is accepted.

### Tests for User Story 4

- [X] T103 [P] [US4] Write `TestSlackCallback` in `$AR/slack/callback_test.go` with recorded payloads: valid, missing, wrong, stale, replayed, altered, wrong channel, wrong workspace, requester, ineligible, ambiguous, guest and bot clicks (SC-005)
- [X] T104 [P] [US4] Test messages in `$AR/slack/messages_test.go`: escaping, no mentions or unfurls, link-only fallback, and all four contact point rows of R8

### Backend for User Story 4

- [ ] T105 [US4] Start upstream: add the optional secure `signingSecret` field to the Slack v1 schema in `github.com/grafana/alerting`, then bump the module in `go.mod` and run `make update-workspace`. External dependency on the Alerting team; T106 to T109 do not wait for it
- [X] T106 [US4] Accept data-model.md `access_policy.contact_point_uid` in `$AR/accessrequestsimpl/policy.go` and `$AR/api/policies.go`: Slack only, viewable by the caller, no templated recipients; warn with `contact_point_missing` when deleted; changing it by a non-admin suspends elevation (FR-044, FR-020)
- [X] T107 [P] [US4] Implement the Slack client in `$AR/slack/client.go` (post, update, `users.info`, `response_url` limited to `hooks.slack.com` over HTTPS)
- [X] T108 [P] [US4] Implement message building in `$AR/slack/messages.go` per contracts/slack.md
- [X] T109 [US4] Deliver one Slack message per request, and its update or follow-up after a decision, through the outbox in `$AR/accessrequestsimpl/notify.go`, reading the contact point with `ReceiverService.GetReceiver` as a `BackgroundUser` limited to it. Store data-model.md `access_request_notification.slack_token_hash` and data-model.md `access_request_notification.slack_message_ts`; fill `notifiesSlack` and `notificationDestinations`. Link-only messages ship from here
- [X] T110 [P] [US4] Implement raw-body signature verification in `$AR/slack/signature.go` with constant-time comparison and the 300 s window (FR-049)
- [X] T111 [US4] Implement contact point verification and fingerprints in `$AR/slack/verification.go` (FR-050) using data-model.md `access_policy.slack_state`, data-model.md `access_policy.slack_fingerprint`, data-model.md `access_policy.slack_team_id` and data-model.md `access_policy.slack_channel_id`; compare before every post and on every click; add the `verify-slack` handler in `$AR/api/policies.go`
- [X] T112 [US4] Implement the callback in `$AR/slack/callback.go` with the exact check order of contracts/slack.md: identical 401s that are logged, acknowledge within 3 s, then a bounded worker that matches the user by confirmed email (FR-051) and calls the ordinary decision function with channel `slack`
- [X] T113 [US4] Register `POST /api/access-requests/integrations/slack/actions` without a session requirement in `$AR/api/api.go`, limited to 256 KiB, preserving the raw body, and not affected by CSRF checks

### Frontend for User Story 4

- [X] T114 [US4] Add the contact point picker, missing-contact-point warning and *Verify* action with its states to `$FE/components/PolicyEditor.tsx` and `$FE/api/accessRequestsApi.ts`; explain why webhook-only contact points stay link-only. Test the states in `$FE/components/PolicyEditor.test.tsx`

**Checkpoint**: Slack decisions follow the same rules as the web, and unverified contact points still receive a link.

---

## Phase 7: User Story 5 - Extend or end a grant (Priority: P2)

**Goal**: Reminders and extensions for requesters; early revocation and a list of side effects for approvers and org admins.

**Independent Test**: Extend a short grant and check its end time moves; revoke another and check access is gone.

### Tests for User Story 5

- [X] T115 [P] [US5] Test extension and reminders in `$AR/accessrequestsimpl/extend_test.go` under `synctest`: approval before and after the end, never shortening, current policy applied, reminder timing, none for grants of 15 minutes or less
- [X] T116 [P] [US5] Extend the property test in `$AR/accessrequestsimpl/grants_test.go` with extend, revoke and overlapping Editor and Admin role grants ending in any order

### Backend for User Story 5

- [X] T117 [US5] Support `extendsRequestUid` in `$AR/accessrequestsimpl/service.go`: own grant only, same target and level, linked through data-model.md `access_request.extends_grant_id`, and counted separately from an ordinary pending request (FR-005, FR-041)
- [X] T118 [US5] Apply approved extensions in `$AR/accessrequestsimpl/decide.go` and `grants.go`: move the end of an active grant and clear data-model.md `access_grant.reminded_at`; otherwise create a new grant
- [X] T119 [US5] Send the 15-minute reminder once from `$AR/accessrequestsimpl/sweeper.go`, with `access_request_reminder.mjml` and `.txt` in `emails/templates/` built into `public/emails/` (FR-040)
- [X] T120 [US5] Implement revoke in `$AR/accessrequestsimpl/grants.go` for eligible approvers and org admins with standing access (FR-024, FR-039). It works with the feature off and never revokes `permanent` membership
- [X] T121 [US5] Expose `effects` to org admins in `$AR/accessrequestsimpl/views.go`, notify them when listed or unattributed effects remain at the end, and implement keep with data-model.md `access_grant_effect.kept_by_id` in `$AR/accessrequestsimpl/grants.go`
- [X] T122 [US5] Add the `revoke` and `effects/{id}/keep` handlers and `extendsRequestUid` in `$AR/api/requests.go`, with tests in `$AR/api/requests_test.go`

### Frontend for User Story 5

- [X] T123 [US5] Add extend, revoke and keep endpoints to `$FE/api/accessRequestsApi.ts`, and *Extend* and *Revoke* (with confirmation) to `$FE/pages/RequestPage.tsx`
- [X] T124 [P] [US5] Build `$FE/components/GrantEffects.tsx` listing side effects with *Keep* for service accounts and tokens
- [X] T125 [US5] Write behavior tests for extend, revoke and effects next to their files in `$FE/`

**Checkpoint**: Grants can be prolonged only through approval, and ended at any time.

---

## Phase 8: User Story 6 - Join a team (Priority: P2)

**Goal**: Users ask to join a team from its page, time-boxed or permanently as policy allows.

**Independent Test**: Request membership as a non-member, approve as a team admin, verify membership and its expiry.

- [X] T126 [P] [US6] Test team requests in `$AR/accessrequestsimpl/team_test.go`: permanent refused by policy, independent addition during the window survives, already a member, externally managed team, team deleted during the window
- [X] T127 [US6] Support `team` targets in `$AR/accessrequestsimpl/home.go` and `service.go`, enforce data-model.md `access_request.permanent`, and report `team_externally_managed` for provisioned or synced teams. Accept the kind in `$AR/api/requests.go`
- [X] T128 [US6] Support team membership in `Reconcile` in `$AR/accessrequestsimpl/grants.go` using data-model.md `access_standing.is_member` and the `permanent` grant status, which counts as standing access. Refuse to apply while the teams redirect is on, until T138
- [X] T129 [US6] When the feature is on, let signed-in, non-anonymous users past the page guard for `/org/teams/edit/*` in `pkg/api/api.go`; the team APIs keep their checks
- [X] T130 [US6] Relax the matching route guard in `public/app/routes/routes.tsx`, render `AccessBlocked` for users without `teams:read` in `public/app/features/teams/TeamPages.tsx`, and offer *Request to join* to non-members who can already view it
- [X] T131 [US6] Add the permanent option and the externally-managed message to `$FE/components/RequestForm.tsx`, with behavior tests there and in `public/app/features/teams/TeamPages.test.tsx`

**Checkpoint**: Team membership uses the same request, decision and expiry path as resources.

---

## Phase 9: User Story 7 - Request access across orgs (Priority: P3)

**Goal**: A non-member requests access to a resource in another org and is added with basic role `None` for the duration.

**Independent Test**: With two orgs, request across them, approve, verify the exact access, then verify removal from the org at the end.

- [X] T132 [P] [US7] Test cross-org behavior in `$AR/accessrequestsimpl/crossorg_test.go`: reduced preview, identical 404s (operator switch off, owner org off, `single_organization`, unknown UID), membership kept when another grant, role or permission depends on it, and same UID in several orgs
- [X] T133 [US7] Support `ownerOrgId` in `$AR/accessrequestsimpl/service.go` and `$AR/api/requests.go`, creating the request in the owning org (FR-008) with data-model.md `access_request.requester_org_id`, and withhold title and names until approval in `$AR/accessrequestsimpl/views.go` (FR-010)
- [X] T134 [US7] Add and remove the `None` membership in `$AR/accessrequestsimpl/grants.go` using data-model.md `access_grant.added_org_membership`, applying membership before access, rolling both back on failure, and removing it only when nothing else depends on it (plan, Applying and ending)
- [X] T135 [US7] In the failure branch of `pkg/middleware/org_redirect.go`, redirect dashboard, folder and data source pages to `/access-requests/new?kind=&uid=&ownerOrgId=` through a small injected interface when a cross-org request is possible; otherwise answer exactly as today. Test both in `pkg/middleware/org_redirect_test.go`
- [X] T136 [US7] Render the cross-org card and pass `ownerOrgId` in `$FE/components/RequestCard.tsx` and `$FE/pages/RequestPage.tsx`; make the opened link switch org once access is active; add behavior tests

**Checkpoint**: All user stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

### Kubernetes writes and the org Admin release gate

Bring T137 to T141 forward for any deployment that has the Kubernetes redirects on; applying grants there is refused until they are done.

- [X] T137 Extract a context-based version of `setSinglePermissionToK8s` from `pkg/services/accesscontrol/resourcepermissions/api_adapter.go` into the service, under the same gates (R2), and keep the HTTP adapter's behavior unchanged
- [X] T138 Give the redirect writes a client that works without a request context in `pkg/services/accesscontrol/resourcepermissions/service.go` (`dynamicClientForContext` returns `ErrRestConfigNotAvailable` for background callers today), then use the redirected paths for folder, dashboard, team and org role targets in `$AR/accessrequestsimpl/grants.go`. Remove the refusals of T044, T093 and T128 only once a sweeper-driven revert is tested for each
- [X] T139 [P] Call the ledger from `pkg/registry/apis/iam/resourcepermission/storage_backend.go`
- [X] T140 [P] Call the ledger from `pkg/registry/apis/iam/team/store.go` and `pkg/registry/apis/iam/user/store.go`
- [X] T141 [P] Call the ledger from `pkg/registry/apis/iam/serviceaccount/store.go` and `pkg/registry/apis/iam/serviceaccounttoken/rest_tokens.go`
- [X] T142 Add the Kubernetes rows to `$AR/accessrequestsimpl/attribution_test.go` and remove their exemptions (depends on T139 to T141)
- [ ] T143 Track custom role assignment attribution in the Enterprise repository. Keep `accessRequests.orgAdminElevation` off in `pkg/services/featuremgmt/registry.go` until T142 and the Enterprise change are both released (FR-036)

### Documentation, generated files and validation

- [X] T144 [P] Write user, approver and administrator pages under `docs/sources/administration/roles-and-permissions/access-requests/`, following `docs/AGENTS.md`, including the on-call email confirmation rule and Slack app setup
- [X] T145 [P] Document `[access_requests]` in `docs/sources/setup-grafana/configure-grafana/_index.md` and the new actions in `docs/sources/administration/roles-and-permissions/access-control/custom-role-actions-scopes/index.md`
- [X] T146 [P] Run `make swagger-gen` and commit `public/api-merged.json` and `public/openapi3.json` with the backend pull requests that change the API
- [X] T147 [P] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json` with each frontend pull request
- [X] T148 Review the plan's Security properties table against the code in `$AR/`, confirming each row has a test, and check that logs contain none of the values excluded by contracts/operations.md
- [X] T149 Measure automatic approval latency, revert latency and added queries on ordinary requests against the plan's Performance Goals with a benchmark in `$AR/accessrequestsimpl/bench_test.go`
- [X] T150 Run every automated check and manual scenario in `specs/001-access-requests/quickstart.md`, including PostgreSQL, MySQL and two servers; report anything not run

---

## Dependencies & Execution Order

### Phase dependencies

```text
Phase 1 Setup ─▶ Phase 2 Foundational ─▶ US1 ─┬─▶ US2 ─┬─▶ US3
                                              │        └─▶ US4
                                              ├─▶ US5
                                              ├─▶ US6
                                              └─▶ US7
                                 all wanted stories ─▶ Phase 10
```

### User story dependencies

- **US1**: Foundational only. Every other story extends its request, decision and grant code
- **US2**: US1
- **US3**: US2, because elevation and on-call sources are policy settings
- **US4**: US2, because the contact point is a policy setting. Buttons also need T105; link-only messages do not
- **US5**: US1. The role-overlap case in T116 also needs US3
- **US6**: US1. The permanent option needs a US2 policy that allows it
- **US7**: US1

US4 to US6 share priority P2 and appear in spec order. The plan delivers US5 and US6 before US4 because of the alerting module; either order satisfies these dependencies. T127, T128 and T131 to T134 touch files other stories also edit, so coordinate merges.

### Within each story

- Tests first, failing before implementation
- Backend before frontend, in separate pull requests; T053, T054, T129 and the navigation part of T077 are backend work
- `make gen-go` after any constructor change

### Parallel opportunities

- **Setup**: T002, T003 and T004
- **Foundational**: T021, T023, T024, T025, T026 and T027 alongside storage work; T016 and T017 once T013 is done; T030 and T031 at any time
- **Stories**: after US1, US2, US5, US6 and US7 can be staffed separately; after US2, US3 and US4 can
- **Polish**: T139 to T141, and T144 to T147

---

## Parallel Examples

### User Story 1

```text
Tests:     T032 home   T033 decide   T034 views   T035 grants   T036 sweeper   T037 concurrency
Backend:   T038 home.go   T039 policy.go   T040 card.go   T049 email templates   T054 navigation
Frontend:  T056 card and timeline   T057 form   T058 decision panel   T060 inbox (after T055)
```

### User Story 2

```text
Tests:     T067 policy   T068 endpoints
Frontend:  T074 folder tab   T075 team tab   T076 data source tab   T077 org settings (after T073)
```

### User Story 3

```text
Tests:     T079 HTTP client   T080 sources   T081 elevation   T082 roles
Backend:   T085 IRM   T086 PagerDuty and Opsgenie   T087 custom (after T083 and T084)
Frontend:  T099 on-call editor   T101 More actions menu
```

### User Story 4

```text
Tests:     T103 callback   T104 messages
Backend:   T107 client   T108 messages   T110 signature
```

### User Story 5

```text
Tests:     T115 extend   T116 property test
Frontend:  T124 effects list, alongside T123
```

### User Stories 6 and 7

```text
T126 (US6 tests) and T132 (US7 tests); the remaining tasks share files and run in order
```

---

## Implementation Strategy

### MVP first (User Story 1)

1. Complete Phases 1 and 2. T009 needs a person, so schedule it early
2. Complete Phase 3
3. **Stop and validate** with US1's independent test
4. Demo behind the toggle with built-in defaults: standing Admins approve, one approval, 4 hours

### Incremental delivery

1. US1, then US2: usable on production folders
2. US3: the incident case, and the smallest useful design-partner preview
3. US5, US6 and US4 in the order that suits staffing and the alerting release
4. US7
5. Phase 10. Org Admin elevation stays off until T143 is satisfied

### Decisions made while generating these tasks

- **Contact points moved from US2 to US4, on-call settings from US2 to US3**, so no release offers a policy setting that has no effect
- **Undoing what grantees give themselves ships with US1** (T046), not with US5, because folder Admin grants can already be used that way. US5 adds only the list and *Keep*
- **Page guards for data sources and teams are relaxed in the backend** (T053, T129). The plan names only the frontend; the server turns requesters away first
- **Kubernetes redirects need a client that works without a request** (T138). The plan's extraction alone would let grants be applied that the sweeper could not end
- **Moved or deleted targets are detected at decision time and by the sweeper** (T043, T048), which avoids hooks in folder and dashboard deletion

---

## Notes

- Commit after each task or logical group; get explicit human approval before any `git push`
- Stop at any checkpoint to validate a story on its own
- Items marked **Confirm** in the plan's risk table remain open with Product and do not block these tasks

## Implementation notes

**Open tasks**

- **T009**: needs a person. `TestOSSMigrationIDsGolden` fails until then, as intended
- **T088**: no live IRM, PagerDuty or Opsgenie account was available; see R9 in research.md
- **T105**: needs a release of `github.com/grafana/alerting`. Until then Slack messages have a link but no usable buttons
- **T143**: belongs to the Enterprise repository. `accessRequests.orgAdminElevation` stays off

**Differences from the task descriptions**

- The ledger functions take the database session as a parameter instead of being injected (T013, T015, T016), as they must run in the transaction of the write
- The attribution tests are in `$AR/grantledger/attribution_test.go` (T018, T142)
- The Kubernetes hooks are in `pkg/registry/apis/iam/ledger.go`, `iam/legacy/*.go` and `iam/resourcepermission/` (T139 to T141), where the legacy tables are written
- Org role grants and memberships in other orgs are refused while `kubernetesUsersRedirect` is on (T093, T138). Folder, dashboard and team grants work with the redirects

**T150: what was run**

- Integration tests of the changed service packages on SQLite, PostgreSQL 17.4 and MySQL 8.0.32. Tests that need a synctest bubble are skipped on MySQL, whose driver does not work in one
- Scenarios 1 to 13 through the HTTP API of real servers, two of them on one PostgreSQL database (scenario 12 in one order; the property tests cover both), and the Playwright journey in Chromium
- golangci-lint on the changed packages, ESLint, Prettier, typecheck and the Jest tests

Not run: the integration tests of unrelated packages on PostgreSQL and MySQL, the Playwright suites of other features, and a live check with Slack.
