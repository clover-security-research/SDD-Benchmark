---

description: "Task list for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md, quickstart.md

**Tests**: Included. The plan's Testing section and AGENTS.md require tests for new functionality (`testing/synctest` for timing, `TestIntegration*` for SQL-backed code, Jest + RTL for the frontend, one Playwright golden path).

**Organization**: Tasks are grouped by user story. Backend and frontend ship as separate PRs (backend first), so each story has a backend block (`pkg/`) and a frontend block (`public/app/`). Backend blocks of all stories land before the frontend blocks are merged.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US9) from spec.md
- Field constraints are defined in `data-model.md`; tasks cite `Entity.field` instead of repeating them.

## Path Conventions

- Backend: `pkg/services/accessrequests/` (see plan.md Project Structure), plus the integration points listed in plan.md
- Frontend: `public/app/features/access-requests/`
- E2E: `e2e-playwright/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, configuration and package skeletons

- [X] T001 Add the `accessRequests` feature toggle (off by default) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` to update generated files
- [X] T002 [P] Add the `[access_requests]` settings section (`enabled_cross_org`, `max_duration` default 8h with ceiling 24h, `sweep_interval` 30s, `oncall_cache_ttl` 30s, `max_pending_per_user` 10) in `pkg/setting/setting_access_requests.go`, wire it into `pkg/setting/setting.go`, and document it in `conf/defaults.ini` and `conf/sample.ini`
- [X] T003 [P] Create the package skeletons `pkg/services/accessrequests/{notify,oncall,api}/` with `doc.go` files
- [X] T004 [P] Create the frontend feature folder `public/app/features/access-requests/` with `api/` and `Inbox/` subfolders and an `index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, store, RBAC and service wiring that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Write the migration creating `access_request`, `access_request_decision`, `access_grant`, `access_request_policy` and `access_request_event` with the indexes and unique keys in `data-model.md`, in `pkg/services/sqlstore/migrations/accessrequests_mig.go`, and register it in `pkg/services/sqlstore/migrations/migrations.go`
- [X] T006 [P] Define models and enums in `pkg/services/accessrequests/models.go`: `access_request.kind`, `access_request.target_kind`, `access_request.level`, `access_request.home_kind`, `access_request.state`, `access_request.required_approvals`, `access_request_decision.decision`, `access_request_decision.channel`, `access_grant.state`, `access_grant.undo` and `access_request_event.type` per `data-model.md`; include the allowed state transitions
- [X] T007 Implement the store interface in `pkg/services/accessrequests/store.go` and the SQL implementation in `pkg/services/accessrequests/store_sql.go`: CRUD for all five tables, compare-and-set state transitions (`access_request.state`, `access_grant.state`), the unique decision key `access_request_decision(request_uid, approver_user_id)`, and list queries by requester, approver, state and paging
- [X] T008 [P] Add `TestIntegration*` tests for the store and migration (CAS success and loss, unique decision, list filters) in `pkg/services/accessrequests/store_sql_test.go`, written to run in the SQLite/Postgres/MySQL matrix
- [X] T009 [P] Register RBAC actions `access.requests:read`, `access.requests:decide`, `access.requests.policies:read` and `access.requests.policies:write`, and grant them to the Admin fixed role, in `pkg/services/accesscontrol/` (`models.go` and `roles.go`) with a test in `pkg/services/accesscontrol/roles_test.go`
- [X] T010 [P] Implement metrics (`grafana_access_requests_total{kind,state}`, `..._decision_seconds{channel}`, `..._active_grants`, `..._oncall_errors_total{source}`, `..._revert_failures_total`), registered once in the service constructor, in `pkg/services/accessrequests/metrics.go`
- [X] T011 [P] Implement the timeline/audit helper that writes `access_request_event` rows, the server log and the audit log for each lifecycle event, in `pkg/services/accessrequests/events.go`
- [X] T012 Define the service interface and constructor skeleton in `pkg/services/accessrequests/service.go`, and add the Wire providers for the service and the background sweeper in `pkg/server/wire.go` and `pkg/server/wireexts_oss.go`; run `make gen-go`
- [X] T013 Create the API package with route registration gated on the toggle and org setting (behaves as route-not-found otherwise) in `pkg/services/accessrequests/api/api.go`, and register it in `pkg/api/api.go`
- [X] T014 [P] Create the RTK Query base slice with typed endpoints for the contract in `contracts/http-api.md` in `public/app/features/access-requests/api/accessRequestsApi.ts` and register it in the store (`public/app/store/configureStore.ts` / reducers)

**Checkpoint**: Foundation ready — user story work can begin

---

## Phase 3: User Story 1 - Request access from a link (Priority: P1) 🎯 MVP

**Goal**: A user without access sees a request page, submits a level, duration and justification, and an approver's decision grants access and opens the page.

**Independent Test**: As a user with no access to a dashboard, open its link, submit a request, approve it as a folder admin, and confirm the requester can open the dashboard at the requested level until the window ends.

### Tests for User Story 1

- [X] T015 [P] [US1] Contract tests for `GET /preview` (generic identical 404 for missing and unseen targets) and `POST /` (201, 400 for duration/unnecessary/out-of-scope, 409 duplicate or cap) in `pkg/services/accessrequests/api/api_test.go`
- [X] T016 [P] [US1] Unit tests for create validation and decide-approve flow in `pkg/services/accessrequests/service_test.go`
- [X] T017 [P] [US1] `TestIntegration*` apply-grant test for dashboard, folder and data source permissions (including pre-existing equal/greater access recorded as no-op) in `pkg/services/accessrequests/grants_test.go`
- [X] T018 [P] [US1] Jest tests for the request page (submit, max-duration error, generic not-available, auto-open on approval) in `public/app/features/access-requests/RequestAccessPage.test.tsx`

### Implementation for User Story 1 — Backend

- [X] T019 [US1] Implement home resolution (folder for dashboard/folder, itself for data source) and explicit-home validation (FR-007, FR-008) in `pkg/services/accessrequests/routing.go`, using `access_request.home_kind` and `access_request.home_uid` per `data-model.md`
- [X] T020 [US1] Implement default approver resolution (Admin holders of the home, org admins for the org home, org admins always, requester excluded) in `pkg/services/accessrequests/routing.go`
- [X] T021 [US1] Implement the preview with a minimal requester-visible summary, an approver-only summary and a uniform not-available response (`access_request.resource_summary`, `access_request.summary_captured_at` per `data-model.md`) in `pkg/services/accessrequests/preview.go`
- [X] T022 [US1] Implement `Create` in `pkg/services/accessrequests/service.go`: validate `access_request.justification`, `access_request.duration_seconds`, `access_request.level` and `access_request.kind` per `data-model.md`; enforce the instance maximum, unnecessary/out-of-scope refusal, duplicate-pending and per-user pending cap inside a transaction; snapshot `access_request.required_approvals` and `access_request.approvers_snapshot`
- [X] T023 [US1] Implement resource-grant apply in `pkg/services/accessrequests/grants.go` using the resource permission service, recording `access_grant.undo` (`createdPermission`, `noop`) and setting `access_grant.starts_at`/`ends_at` at apply time, then invalidating the permission cache
- [X] T024 [US1] Implement `Decide` for a single-approval request (CAS on `access_request.state`, record `access_request_decision` with channel, return 409 when already decided) in `pkg/services/accessrequests/service.go`
- [X] T025 [US1] Implement HTTP handlers for `GET /preview`, `POST /`, `GET /`, `GET /{uid}`, `POST /{uid}/decision` and `POST /{uid}/cancel` in `pkg/services/accessrequests/api/requests.go`
- [X] T026 [US1] Implement cross-org handling (owning-org request, add requester with basic role `None` on approval, refuse when `enabled_cross_org` is off) using `access_request.source_org_id` and `access_grant.undo.addedToOrg` per `data-model.md` in `pkg/services/accessrequests/service.go` and `pkg/services/accessrequests/grants.go`
- [X] T027 [US1] Implement requester cancel for pending requests in `pkg/services/accessrequests/service.go`
- [X] T028 [US1] Add the in-app requester notification on decision and the approver in-app notification via the inbox pending count in `pkg/services/accessrequests/notify/inapp.go`

### Implementation for User Story 1 — Frontend

- [X] T029 [P] [US1] Build `RequestAccessPage.tsx` (level, duration defaulting to policy default, justification, who-will-be-asked, polling and auto-open on approval) in `public/app/features/access-requests/RequestAccessPage.tsx`
- [X] T030 [P] [US1] Build `RequestCard.tsx` and `Timeline.tsx` (same card for requester and approver) in `public/app/features/access-requests/`
- [X] T031 [US1] Render the request page in place of not-found/forbidden for dashboards, folders and data sources (only when the toggle and org setting are on) in `public/app/features/dashboard-scene/`, `public/app/features/browse-dashboards/` and `public/app/features/datasources/` error handlers, and add routes `/access-requests` and `/access-requests/:uid` in `public/app/routes/routes.tsx`

**Checkpoint**: User Story 1 works end to end and is testable independently

---

## Phase 4: User Story 2 - Time-boxed grants that end on their own (Priority: P1)

**Goal**: Every grant is reverted precisely at expiry or on early revoke, survives restarts and HA, and has a reminder and extension flow.

**Independent Test**: Approve a short grant, let it expire, and confirm access returns to its prior state, including when other access was given separately in the meantime.

### Tests for User Story 2

- [X] T032 [P] [US2] `synctest` tests for sweeper expiry, backoff retry, reminder at T-15 min and the 2-minute bound in `pkg/services/accessrequests/sweeper_test.go`
- [X] T033 [P] [US2] `TestIntegration*` revert tests: separately-given access kept, role restored only if still `roleSetTo`, deleted target closes cleanly, double-sweeper CAS safety in `pkg/services/accessrequests/grants_revert_test.go`
- [X] T034 [P] [US2] Contract tests for `POST /{uid}/revoke` and `POST /{uid}/extend` in `pkg/services/accessrequests/api/lifecycle_test.go`
- [X] T035 [P] [US2] Jest tests for revoke and extend actions on the card in `public/app/features/access-requests/RequestCard.test.tsx`

### Implementation for User Story 2 — Backend

- [X] T036 [US2] Implement revert per kind (remove only `createdPermission`, `addedMember`, `addedToOrg`; restore `previousRole` only if the current role equals `roleSetTo`; treat missing targets as reverted) in `pkg/services/accessrequests/grants.go`
- [X] T037 [US2] Implement the background sweeper under a `serverlock` lock with CAS `active→reverting→ended`, retry bookkeeping (`access_grant.revert_attempts`, `last_error`, `next_attempt_at`), failure metric and logs, running even when the toggle is off, in `pkg/services/accessrequests/sweeper.go`
- [X] T038 [US2] Implement the T-15 minute reminder using `access_grant.reminder_sent_at` and an email template (`public/emails/access_request_reminder.html` plus text variant) in `pkg/services/accessrequests/sweeper.go` and `pkg/services/accessrequests/notify/email.go`
- [X] T039 [US2] Implement early revoke (resolved approvers and org admins) setting the request to `revoked` in `pkg/services/accessrequests/service.go`
- [X] T040 [US2] Implement extension: a linked request via `access_request.extends_grant_uid`, and on approval move the existing grant's `access_grant.ends_at` within duration limits, with the original end time standing on denial, in `pkg/services/accessrequests/service.go`
- [X] T041 [US2] Add handlers for `POST /{uid}/revoke` and `POST /{uid}/extend` in `pkg/services/accessrequests/api/lifecycle.go`
- [X] T042 [US2] Update `grafana_access_requests_active_grants` and the `total{state}` counters on apply, expiry and revoke in `pkg/services/accessrequests/metrics.go`

### Implementation for User Story 2 — Frontend

- [X] T043 [P] [US2] Add Revoke and Extend actions and the active-grant end time display to `public/app/features/access-requests/RequestCard.tsx`

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Owners decide, with four eyes (Priority: P1)

**Goal**: Requests route to the owners (with policy inheritance), requesters can never decide their own request, and two-approval policies work.

**Independent Test**: Create requests against homes with no policy, a one-approval policy and a two-approval policy; confirm who is notified and who can decide, and that a requester who is also an admin cannot decide their own request.

### Tests for User Story 3

- [X] T044 [P] [US3] Unit tests for approver resolution, policy inheritance (folder ancestors then org default), requester exclusion and the stuck-pending case in `pkg/services/accessrequests/routing_test.go`
- [X] T045 [P] [US3] `TestIntegration*` concurrency tests: simultaneous single-approval decisions (first wins), same approver twice counts once, any deny denies in two-approval policies in `pkg/services/accessrequests/decide_test.go`
- [X] T046 [P] [US3] Contract tests for decision 403 (not eligible, above own authority, requester) and 409 in `pkg/services/accessrequests/api/decision_test.go`

### Implementation for User Story 3

- [X] T047 [US3] Implement policy lookup and inheritance (home policy → nearest ancestor folder via the folder service → org default) with `access_request_policy.home_kind` and `access_request_policy.home_uid` (empty for org default) per `data-model.md` in `pkg/services/accessrequests/routing.go`
- [X] T048 [US3] Extend approver resolution for named users and teams and for team-derived admin rights, and reject kinds not in `access_request_policy.allowed_kinds` at create, in `pkg/services/accessrequests/routing.go` and `pkg/services/accessrequests/service.go`
- [X] T049 [US3] Implement the four-eyes rules in `Decide`: exclude the requester at resolution and re-check at decision time, enforce `access_request_policy.required_approvals` with distinct approvers counted in a transaction, immediate denial on any deny, eligibility checked against the policy in force at decision time (FR-017), and refusal above the approver's own authority (FR-015) in `pkg/services/accessrequests/service.go`
- [X] T050 [US3] Return the requester-visible "nobody else can decide" state on the card data in `pkg/services/accessrequests/api/requests.go`
- [X] T051 [P] [US3] Show resolved approvers, pending-approval progress and the stuck-pending message on the card in `public/app/features/access-requests/RequestCard.tsx`

**Checkpoint**: Stories 1–3 (all P1) work independently

---

## Phase 6: User Story 4 - Approve from Slack or email (Priority: P2)

**Goal**: Approvers decide from email links and signed Slack buttons; unsigned contact points get link-only messages.

**Independent Test**: Configure a policy with a Slack contact point with a signing secret, submit a request, click Approve in Slack as a mapped user, and confirm the decision is recorded as that Grafana user with channel Slack.

### Tests for User Story 4

- [X] T052 [P] [US4] Tests for signature verification (valid, tampered, stale timestamp, missing secret), email matching, non-approver refusal, already-decided and mismatched channel in `pkg/services/accessrequests/notify/slack_test.go`
- [X] T053 [P] [US4] Contract test for `POST /slack/actions` (401 on invalid signature with no state change) in `pkg/services/accessrequests/api/slack_test.go`

### Implementation for User Story 4

- [ ] T054 [US4] Add the optional secure setting `signingSecret` to the Slack contact point schema in `pkg/services/ngalert/notifier/` (Slack integration config and its schema/tests) and the matching frontend contact point form field in `public/app/features/alerting/unified/`
- [X] T055 [US4] Implement the approver email with decision links to `/access-requests/{uid}` and the requester decision email, with templates under `public/emails/`, in `pkg/services/accessrequests/notify/email.go`
- [X] T056 [US4] Implement Slack posting (bot-token and incoming-webhook contact points; exactly one message per request; buttons only with a signing secret, otherwise a link) and message update after a decision in `pkg/services/accessrequests/notify/slack.go`
- [X] T057 [US4] Implement Slack action verification (v0 HMAC-SHA256, 5-minute window, constant-time compare) against the contact point named in the message value, email-based user matching (payload, else `users.info`), and request/channel match checks in `pkg/services/accessrequests/notify/slack.go`
- [X] T058 [US4] Add the unauthenticated-by-session `POST /slack/actions` handler recording channel `slack` in `pkg/services/accessrequests/api/slack.go`
- [X] T059 [US4] Fan out notifications on create (each resolved approver by email, one contact-point message, requester excluded) and on decision, and record `notified` events, in `pkg/services/accessrequests/service.go`

**Checkpoint**: Decisions from web, email and Slack are recorded with the correct actor and channel

---

## Phase 7: User Story 5 - On-call auto-approval (Priority: P2)

**Goal**: A requester who is currently on call under the policy's source is approved immediately, with safe fallbacks and SSRF protection.

**Independent Test**: Configure a source whose schedule includes the requester, submit a request, and confirm approval within seconds; remove them and confirm the request waits for a human.

### Tests for User Story 5

- [X] T060 [P] [US5] Tests per source (IRM, PagerDuty, Opsgenie US/EU, custom JSONPath) with stub servers, timeout, size cap and TTL cache (`synctest`) in `pkg/services/accessrequests/oncall/oncall_test.go`
- [X] T061 [P] [US5] SSRF tests (private, loopback, link-local and metadata addresses, DNS rebinding, redirects) in `pkg/services/accessrequests/oncall/ssrf_test.go`
- [X] T062 [P] [US5] Tests for auto-approval limits (kind, level, duration, no Admin role elevation) and fallback on source failure in `pkg/services/accessrequests/autoapprove_test.go`

### Implementation for User Story 5

- [X] T063 [P] [US5] Define the `oncall.Source` interface and normalized email matching in `pkg/services/accessrequests/oncall/source.go`
- [X] T064 [P] [US5] Implement the IRM, PagerDuty and Opsgenie sources in `pkg/services/accessrequests/oncall/{irm,pagerduty,opsgenie}.go`
- [X] T065 [P] [US5] Implement the custom HTTP source with JSONPath email selection in `pkg/services/accessrequests/oncall/custom.go`
- [X] T066 [US5] Build the restricted outbound client (5s timeout, 1 MiB cap, instance outbound restrictions, DNS-resolved IP checks, redirect re-validation) used by all sources in `pkg/services/accessrequests/oncall/client.go`
- [X] T067 [US5] Implement the per-policy TTL cache (`oncall_cache_ttl`) and error counting into `grafana_access_requests_oncall_errors_total{source}` in `pkg/services/accessrequests/oncall/cache.go`
- [X] T068 [US5] Encrypt and store `access_request_policy.oncall` secure fields with the secrets service (write-only; return `{configured: bool}`) in `pkg/services/accessrequests/policy_secrets.go`
- [X] T069 [US5] Implement auto-approval in `Create` (record decision channel `oncall` with null `access_request_decision.approver_user_id`; fall back to normal approval on any failure) in `pkg/services/accessrequests/service.go`
- [X] T070 [US5] Implement `POST /policies/test-source` (status, emails, size-limited output, secrets never echoed, URL validated at save, test and call time) in `pkg/services/accessrequests/api/policies.go`

**Checkpoint**: On-call flow works with human fallback

---

## Phase 8: User Story 6 - Incident role elevation (Priority: P2)

**Goal**: A Viewer can request Editor or Admin for a window, decided only by org-wide admins, and reverted at the end.

**Independent Test**: As a Viewer, request Editor for two hours from a dashboard, get it approved, confirm editor abilities, and confirm return to Viewer at the end.

### Tests for User Story 6

- [X] T071 [P] [US6] Tests: only org admins can approve elevation, instance-level right refused, unnecessary refused, role elevation disabled refused, no-membership treated as join, on-call auto-approval allowed for Editor only in `pkg/services/accessrequests/elevation_test.go`
- [X] T072 [P] [US6] `TestIntegration*` role apply and revert (`previousRole`, `roleSetTo`, admin changed role kept) in `pkg/services/accessrequests/grants_role_test.go`
- [X] T073 [P] [US6] Jest test for the Request elevation entry point in `public/app/features/access-requests/RequestElevation.test.tsx`

### Implementation for User Story 6 — Backend

- [X] T074 [US6] Implement role elevation create-time validation (kind `role`, `access_request.target_kind` `org`, `access_request.level` Editor or Admin per `data-model.md`; refuse when `access_request_policy.role_elevation_enabled` is off) in `pkg/services/accessrequests/service.go`
- [X] T075 [US6] Implement role-elevation home resolution (folder of the viewed dashboard, else org) and org-admin-only decision authority with folder policy notifying only in `pkg/services/accessrequests/routing.go`
- [X] T076 [US6] Implement role apply and revert via `UpdateOrgUser`, recording `previousRole` and `roleSetTo`, in `pkg/services/accessrequests/grants.go`

### Implementation for User Story 6 — Frontend

- [X] T077 [P] [US6] Build the `RequestElevation` dialog (Editor/Admin, duration, justification) in `public/app/features/access-requests/RequestElevation.tsx`
- [X] T078 [US6] Add the *Request elevation* entry to the dashboard menu, shown only when elevation is enabled and the user's role is lower, in `public/app/features/dashboard-scene/`

**Checkpoint**: Elevation works end to end

---

## Phase 9: User Story 7 - Join a team (Priority: P3)

**Goal**: A user requests team membership, permanent or time-boxed as policy allows; team admins decide.

**Independent Test**: Request membership of a team, approve as a team admin, confirm membership and its removal at window end (or persistence if permanent).

### Tests for User Story 7

- [X] T079 [P] [US7] Tests: permanent allowed vs. duration required, already-member refused, apply and revert of membership, permanent grant not swept in `pkg/services/accessrequests/team_test.go`
- [X] T080 [P] [US7] Jest test for the Join team entry point in `public/app/features/access-requests/JoinTeam.test.tsx`

### Implementation for User Story 7

- [X] T081 [US7] Implement team-kind validation (`access_request.duration_seconds` null only for permanent membership, gated by `access_request_policy.allow_permanent_team` per `data-model.md`) in `pkg/services/accessrequests/service.go`
- [X] T082 [US7] Implement team membership apply and revert via the team service (recording `addedMember`) and skip sweeping for grants with no `access_grant.ends_at` in `pkg/services/accessrequests/grants.go` and `pkg/services/accessrequests/sweeper.go`
- [X] T083 [P] [US7] Build the `JoinTeam` request entry point on the team page in `public/app/features/access-requests/JoinTeam.tsx` and hook it into `public/app/features/teams/`

**Checkpoint**: Team join works

---

## Phase 10: User Story 8 - Manage approval policies and org settings (Priority: P2)

**Goal**: Home admins manage policies from a tab beside Permissions; org admins manage the default policy and switches.

**Independent Test**: As a folder admin, set a two-approver policy with a maximum duration and verify new requests honor it; as a non-admin, verify the tab and changes are refused.

### Tests for User Story 8

- [X] T084 [P] [US8] Contract tests for `GET/PUT/DELETE /policies/{homeKind}/{homeUid}` and `GET/PUT /policies/org-default` (403 for non-admins, secrets returned as `{configured}` only) in `pkg/services/accessrequests/api/policies_test.go`
- [X] T085 [P] [US8] Unit tests for policy validation and guardrails in `pkg/services/accessrequests/policy_test.go`
- [X] T086 [P] [US8] Jest tests for `ApprovalPolicyTab` (render, save, secret fields write-only, refused for non-admins) in `public/app/features/access-requests/ApprovalPolicyTab.test.tsx`

### Implementation for User Story 8 — Backend

- [X] T087 [US8] Implement policy validation in `pkg/services/accessrequests/policy.go`: `access_request_policy.default_duration_seconds` ≤ `access_request_policy.max_duration_seconds` ≤ instance max ≤ 24h, `access_request_policy.required_approvals`, `access_request_policy.allowed_kinds`, and not weakening the org default's guardrails
- [X] T088 [US8] Implement the policy service (get, replace, delete, org default with `enabled` and `role_elevation_enabled`, `updated_by`, `policy_changed` events and audit log) in `pkg/services/accessrequests/policy.go`
- [X] T089 [US8] Implement the policy handlers with authorization (Admin on home or org admin) in `pkg/services/accessrequests/api/policies.go`
- [X] T090 [US8] Apply the org-level `enabled` switch so that the feature-off behavior is the same as without the feature (routes, preview and page fallbacks) in `pkg/services/accessrequests/api/api.go` and `pkg/services/accessrequests/service.go`

### Implementation for User Story 8 — Frontend

- [X] T091 [P] [US8] Build `ApprovalPolicyTab.tsx` (approvers, required approvals, durations, allowed kinds, contact point, on-call source, Test source) in `public/app/features/access-requests/ApprovalPolicyTab.tsx`
- [X] T092 [US8] Add the *Approval policy* tab beside *Permissions* on folder, team and data source pages in `public/app/features/browse-dashboards/`, `public/app/features/teams/` and `public/app/features/datasources/`
- [X] T093 [P] [US8] Build the org default policy and org switches settings page in `public/app/features/access-requests/OrgSettings.tsx` and register its route in `public/app/routes/routes.tsx`

**Checkpoint**: Policies are manageable end to end

---

## Phase 11: User Story 9 - Request visibility and inbox (Priority: P3)

**Goal**: A shared request card, an inbox with role and state filters, and API creation with explicit home.

**Independent Test**: Create requests as several users and confirm each sees only the requests they are allowed to see, in the right inbox view.

### Tests for User Story 9

- [X] T094 [P] [US9] Tests for visibility (requester, resolved approver, org admin only), list filters (`role`, `state`, `limit`, `page`), preview disclosure split and invalid explicit home refusal in `pkg/services/accessrequests/api/visibility_test.go`
- [X] T095 [P] [US9] Jest tests for the inbox (my requests, waiting for me, state filter, pending badge) in `public/app/features/access-requests/Inbox/Inbox.test.tsx`

### Implementation for User Story 9

- [X] T096 [US9] Enforce per-request visibility and decide/revoke rights from resolved approvers and org admins in `pkg/services/accessrequests/service.go` and `pkg/services/accessrequests/api/requests.go`
- [X] T097 [US9] Complete the list endpoint filtering and paging in `pkg/services/accessrequests/api/requests.go`
- [X] T098 [P] [US9] Build the inbox (My requests / Waiting for me, state filter) in `public/app/features/access-requests/Inbox/Inbox.tsx`, and the pending-count badge/bell indicator in the nav
- [X] T099 [US9] Add a card view that shows the approver-only summary only to approvers and org admins in `public/app/features/access-requests/RequestCard.tsx`

**Checkpoint**: All user stories are independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T100 [P] Playwright golden-path E2E (request, approve, access, expiry) in `e2e-playwright/access-requests/golden-path.spec.ts`
- [X] T101 [P] Add i18n strings and run `make i18n-extract` for `public/app/features/access-requests/`
- [X] T102 [P] Run `make swagger-gen` if handlers carry swagger annotations, and review `contracts/http-api.md` against the implemented routes
- [X] T103 Verify the feature-off behavior (toggle and org switch) and that active grants still end when the toggle is off, in `pkg/services/accessrequests/toggle_test.go`
- [X] T104 Security review: XSS in justification rendering, SSRF paths, secret redaction in logs and responses, existence leakage in preview timing
- [X] T105 [P] Run `make lint-go`, `pnpm lint`, `pnpm prettier:write` and `pnpm typecheck`, and fix findings
- [ ] T106 Run the Postgres and MySQL integration variants (`make devenv sources=postgres_tests,mysql_tests`, `make test-go-integration-postgres`) for migrations and the store
- [ ] T107 Run the `quickstart.md` manual scenarios end to end

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **US1 (P1)**: after Foundational; it includes the basic routing and single-approval decide that later stories extend
- **US2 (P1)**: after Foundational; uses apply from US1 (T023) and the request card
- **US3 (P1)**: after US1 (extends `routing.go` and `Decide`)
- **US4, US5 (P2)**: after US1; US4 also needs the policy contact point (T047), US5 needs the policy model (T047, T068)
- **US6 (P2)**: after US1, US2 and US3 (and US5 for auto-approval)
- **US7 (P3)**: after US2 (revert and sweeper)
- **US8 (P2)**: after Foundational; its backend gates US4/US5 end-to-end configuration, so build it before the frontends of US4 and US5 are exercised
- **US9 (P3)**: after US1 and US3
- **Polish**: after the desired stories

### Within Each Story

- Tests first, and they must fail before implementation
- Models → services → handlers → frontend
- The backend of each story lands in a PR before its frontend

### Parallel Opportunities

- T002–T004 in Setup; T006, T008–T011, T014 in Foundational
- Within a story, all `[P]` tests, and the backend and frontend blocks on different files
- After US1, US2 and US3 backends can proceed in parallel by different developers when they avoid editing the same functions in `service.go` and `routing.go`
- US5 sources (T063–T065) are independent files

---

## Parallel Example: User Story 1

```text
# Tests together:
T015 contract tests in pkg/services/accessrequests/api/api_test.go
T016 service tests in pkg/services/accessrequests/service_test.go
T017 grant integration tests in pkg/services/accessrequests/grants_test.go
T018 request page tests in public/app/features/access-requests/RequestAccessPage.test.tsx

# Frontend components together:
T029 RequestAccessPage.tsx
T030 RequestCard.tsx and Timeline.tsx
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup, then Phase 2 Foundational
2. Phase 3 (US1), backend PR first, then the frontend PR
3. **Stop and validate** with the US1 independent test. Note that without US2 the grants do not end, so keep the toggle off outside test environments until US2 ships.

### Incremental Delivery

1. Foundation → US1 → US2 (time-boxing; the minimum safe release) → US3 (four eyes and routing)
2. Then US8 (policies), US4 (Slack/email), US5 (on-call), US6 (elevation)
3. Then US7 and US9
4. Each increment keeps the toggle off by default

---

## Notes

- `[P]` means different files and no dependency on incomplete tasks
- Several backend tasks touch `service.go`, `routing.go` and `grants.go`; they are not marked `[P]` for that reason
- Commit after each task or logical group, and do not push without human review (AGENTS.md)

## Implementation Notes

Decisions made during implementation, with no human available to ask:

- **Toggle name**: the repository requires `component.flagName` names, so the toggle is `accessRequests.enabled` (`FlagAccessRequestsEnabled`), not `accessRequests`.
- **Org switches** default to on (feature on, role elevation on) when the toggle is on and the org has not stored a default policy.
- **Preview disclosure**: requesters get the same generic summary for existing and missing targets, plus the home the request form must state (FR-008). Title, owners and technical details are returned only to resolved approvers and org admins; the requester card shows the captured summary after submission.
- **T054 (open)**: the Slack integration schema lives in the external `grafana/alerting` module, so `signingSecret` cannot be added to the contact point form from this repository. The backend reads `signingSecret` from the contact point's decrypted settings; until the schema change lands upstream, Slack messages carry a link instead of buttons.
- **T106, T107 (open)**: the Postgres/MySQL matrix and the manual quickstart scenarios need services that are not available in this environment.
- **Data source grants**: the OSS data source permissions service ignores user-level permissions, so data source requests only change access where that service is backed by the licensed implementation.
- **Grant tests** (T017, T033, T072) run against a fake gateway and the real SQL store; the gateway itself is not covered by integration tests against the real permission services.
