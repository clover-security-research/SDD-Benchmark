# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` requires tests for new functionality, and plan.md defines the test strategy (Go unit tests with fakes, `TestIntegration*` store tests, `testing/synctest` for timing, Jest + React Testing Library, Playwright journeys). Each story phase therefore has test tasks that are written before the implementation they cover.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently.

**Delivery split**: Backend tasks (paths under `pkg/`, `conf/`) ship in PR 1. Frontend tasks (paths under `public/`, `packages/`) ship in PR 2 after PR 1 is merged, because the frontend calls the backend API (`AGENTS.md`: separate PRs; backend first).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US10). Setup, Foundational and Polish tasks have no story label.
- Every task names its exact file path(s). Constrained fields are cited as `data-model.md` `Entity.field`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle and generated code that gate every later task (FR-049)

- [X] T001 Resolve research VERIFY-7: choose the owning squad for the `accessRequests` toggle and record it in `specs/001-access-requests/research.md` (R-11 and the open items table). Owner recorded as a decision, to be confirmed by the product owner.
- [X] T002 Add the `accessRequests` toggle (`Stage: FeatureStagePublicPreview`, `Expression: "false"`, `Generate` for Go and frontend, owner from T001) in `pkg/services/featuremgmt/registry.go`
- [X] T003 Run `make gen-feature-toggles` to regenerate the toggle code in `pkg/services/featuremgmt/toggles_gen.go` and the frontend toggle definitions

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Resolve the research VERIFY items, then build the schema, domain model, store, routing, grant primitives, audit and service skeleton. No user story can start until this phase is complete.

**CRITICAL**: No user story work can begin until this phase is complete.

### Resolve research VERIFY items (run in parallel; results recorded in research.md)

- [X] T004 [P] Resolve VERIFY-1: read `pkg/services/accesscontrol/resourcepermissions/store.go` and the `resource_permission` table schema; record in `specs/001-access-requests/research.md` R-2 whether row id or `updated` distinguishes a same-level rewrite made during a window. This decides the US3 same-level keep rule.
- [X] T005 [P] Resolve VERIFY-2: decide how webhook-mode Slack contact points deliver clicks (Slack app Interactivity Request URL). Record the decision and the operator setup note in `specs/001-access-requests/research.md` R-7 and `specs/001-access-requests/contracts/slack-interactions.md`. Decision to record: keep FR-039 (both modes post Approve and Deny), and document that webhook clicks need the Slack app's Request URL pointed at Grafana.
- [X] T006 [P] Resolve VERIFY-3: find the egress restriction used by other admin-configured server-side calls (data source proxy or alerting webhook allowlist) in `pkg/services/`; record in `specs/001-access-requests/research.md` R-8.
- [X] T007 [P] Resolve VERIFY-4: read `pkg/services/accesscontrol/dualwrite` and the zanzana/shadow paths; record in `specs/001-access-requests/research.md` R-6 whether grant apply and revert must call the same service method as the Permissions tab.
- [X] T008 [P] Resolve VERIFY-5: find the secure-settings accessor for alerting receivers in `pkg/services/ngalert/`; confirm it can be called from `pkg/services/accessrequest/` without an import cycle; record in `specs/001-access-requests/research.md` R-7.
- [X] T009 [P] Resolve VERIFY-6: locate the not-found and permission-error branches in `public/app/features/dashboard-scene/pages/DashboardScenePage.tsx`, the folder Permissions tab in `public/app/features/browse-dashboards/`, the team page in `public/app/features/teams/` and the data source Permissions tab in `public/app/features/datasources/`; record hook points in `specs/001-access-requests/research.md` R-12.
- [X] T010 [P] Resolve VERIFY-8: read the Playwright config referenced by `pnpm e2e:playwright` (`package.json`, Playwright config files) and record the journey spec location in `specs/001-access-requests/research.md` R-12.
- [X] T011 [P] Resolve the other research notes: folder ancestry lookup in `pkg/services/folder/` (R-5); whether the IRM on-call interface is available in OSS (R-8); the in-app notification store and mail templates in `pkg/services/notifications/` (R-9); the org settings store for org admin controls (R-11, prefer existing org preferences to avoid a new table). Record results in `specs/001-access-requests/research.md`.

### Schema

- [X] T012 Create migration `pkg/services/sqlstore/migrations/accessrequest_mig.go` for the policy and on-call tables: `ApprovalPolicy` and `ApprovalPolicyApprover`, and `OnCallSource`. Implement the constraints in `specs/001-access-requests/data-model.md`: `ApprovalPolicy.org_id`, `ApprovalPolicy.home_type`, `ApprovalPolicy.home_uid` (unique together), `ApprovalPolicy.required_approvals` (1 or 2), `ApprovalPolicy.default_duration_seconds`, `ApprovalPolicy.max_duration_seconds` (default ≤ max; instance cap applied in service), `ApprovalPolicy.allowed_kinds`, `ApprovalPolicy.team_permanent_allowed` (team policies only), `ApprovalPolicy.slack_contact_point_uid`, `ApprovalPolicy.oncall_source_id`, `ApprovalPolicyApprover.principal_type` (`user` or `team`) and `ApprovalPolicyApprover.policy_id` / `principal_id` (unique together), `OnCallSource.org_id`, `OnCallSource.name` (unique per org), `OnCallSource.kind`, `OnCallSource.config`, `OnCallSource.secret_encrypted`. Note: CHECK constraints are service-enforced; see "Migration decisions" in data-model.md.
- [X] T013 Extend `pkg/services/sqlstore/migrations/accessrequest_mig.go` with the request tables: `AccessRequest`, `Decision`, `Grant`, `Timeline`. Cite and implement: `AccessRequest.uid`, `AccessRequest.org_id`, `AccessRequest.requester_user_id`, `AccessRequest.kind`, `AccessRequest.target_type`, `AccessRequest.target_uid`, `AccessRequest.home_type`, `AccessRequest.home_uid`, `AccessRequest.requested_duration_seconds`, `AccessRequest.granted_duration_seconds`, `AccessRequest.duration_capped`, `AccessRequest.justification` (text), `AccessRequest.item_summary`, `AccessRequest.state`, `AccessRequest.decided_by_user_id`, `AccessRequest.decided_channel`, `AccessRequest.decided_at`, `AccessRequest.cancel_reason`, `AccessRequest.slack_channel_id`, `AccessRequest.slack_message_ts`; the partial unique index on `(org_id, requester_user_id, target_type, target_uid, kind)` where `state = 'pending'`, with the fallback noted in data-model.md when partial indexes are unsupported; `Decision.request_id`, `Decision.decider_user_id` (unique with `request_id` when not NULL), `Decision.outcome`, `Decision.channel`; `Grant.request_id` (unique), `Grant.org_id`, `Grant.user_id`, `Grant.kind`, `Grant.target_type`, `Grant.target_uid`, `Grant.starts_at`, `Grant.ends_at`, `Grant.state`, `Grant.end_reason`, `Grant.reminded_at`, `Grant.applied`, `Grant.applied_value`, `Grant.revert_status`, `Grant.revert_attempts`, `Grant.last_error`; `Timeline.request_id`, `Timeline.event`, `Timeline.actor_user_id`, `Timeline.channel`, `Timeline.detail`. Indexes: `Grant` on `(state, ends_at)`, `(state, reminded_at, ends_at)`, `(org_id, user_id)`. Note: partial unique index is used on SQLite and PostgreSQL; MySQL uses a plain index and the service enforces uniqueness. See "Migration decisions" in data-model.md.
- [X] T014 Update `pkg/services/sqlstore/migrations/migration_ids_golden_test.go` with the new migration IDs. Note: the golden data file `testdata/migration_ids.txt` was regenerated with `-update-golden` (18 IDs added, none removed), but it carries git's skip-worktree flag, so `git status` and `git diff` do not show it until that flag is cleared.

### Domain model, store, routing, grants

- [X] T015 Create `pkg/services/accessrequest/models.go` with the domain types and constants: request kinds (`view`, `edit`, `admin`, `query`, `member`, `role_editor`, `role_admin`), target types, home types (`folder`, `team`, `datasource`, `org`) with the `Home` reference type, request states, decision channels (`web`, `email`, `slack`, `oncall`), cancel reasons, grant states and end reasons, timeline events, principal types. Cite: `AccessRequest.kind`, `AccessRequest.state`, `AccessRequest.cancel_reason`, `AccessRequest.decided_channel`, `Decision.channel`, `Grant.state`, `Grant.end_reason`, `Timeline.event`, `ApprovalPolicyApprover.principal_type`, `ApprovalPolicy.home_type`, and the `Home` entity in `specs/001-access-requests/data-model.md`.
- [X] T016 Create `pkg/services/accessrequest/store.go` with the SQL store on `sqlstore`: parameterised queries only (FR-054, `AGENTS.md` SQL injection rule); conditional state transitions `UPDATE ... WHERE state='pending'` per research R-4 and the state machine in `specs/001-access-requests/data-model.md`; insert of `Grant` guarded by the unique `Grant.request_id`; the pending-duplicate lookup used by FR-005; policy and approver CRUD (`ApprovalPolicy`, `ApprovalPolicyApprover`); on-call source CRUD (`OnCallSource`).
- [X] T017 [P] Create `pkg/services/accessrequest/store_integration_test.go` with `TestIntegration*` tests for the conditional transitions, the pending unique index, the decision uniqueness, the grant `request_id` uniqueness, and the sweep selection query using `(state, ends_at)`. Run across SQLite, PostgreSQL and MySQL.
- [X] T018 Create `pkg/services/accessrequest/routing.go`: home resolution per FR-008 (folder containing the item, folder itself, data source, team, or elevation home from the dashboard folder or `org`); approver resolution per FR-009 to FR-011 (nearest folder policy walking ancestors per R-5, team or data source policy, else home Admins, else org admins; expand teams; de-duplicate; remove the requester; fall back to org admins other than the requester; otherwise return no-eligible-approver). Keep it a pure function over loaded inputs.
- [X] T019 [P] Create `pkg/services/accessrequest/routing_test.go` with table tests: folder policy inherited by subfolders; subfolder's own policy wins; team and data source homes; org fallback; requester excluded; org admin fallback excluding the requester; `no_eligible_approver` when nobody is left.
- [X] T020 Create `pkg/services/accessrequest/grant.go` with grant apply and exact revert, per research R-2: record the pre-state snapshot in `Grant.applied` (`permission.existed`, previous level, `team_member.was_member`, `basic_role.before`, `org_member_before`) and `Grant.applied_value`; apply through `pkg/services/accesscontrol/resourcepermissions` (`SetUserPermission`), the team service (add member), and the org service (basic role change). Revert removes only what the grant created, keeps separately given access (same-level rule per the T004 outcome), and for roles keeps the higher of the current and the snapshot role. Set `Grant.revert_status`, `Grant.revert_attempts`, `Grant.last_error` per `specs/001-access-requests/data-model.md`. Apply must be idempotent for a retry.
- [X] T021 [P] Create `pkg/services/accessrequest/grant_test.go` with unit tests using fakes for the apply snapshot, idempotent re-apply, and revert of each kind (resource permission, team membership, basic role). Same-level and higher-role cases are added in US3.
- [X] T022 Create `pkg/services/accessrequest/metrics.go`: read `contribute/backend/instrumentation.md` first; register once in the constructor `grafana_access_requests_requests_total{kind,outcome}`, `grafana_access_requests_decision_seconds{channel}` (histogram), `grafana_access_requests_active_grants` (gauge), `grafana_access_requests_oncall_lookups_total{source,result}`. No user, item or request identifiers as labels.
- [X] T023 Create `pkg/services/accessrequest/audit.go`: write `Timeline` rows (`Timeline.request_id`, `Timeline.event`, `Timeline.actor_user_id`, `Timeline.channel`, `Timeline.detail` with non-sensitive detail only) and one structured server-log line per event on logger `accessrequest` (FR-051). Add an OSS no-op audit interface.
- [X] T024 [P] Create `pkg/services/accessrequest/audit_enterprise.go` with `//go:build enterprise` implementing the audit-log writer for FR-052.
- [X] T025 Create `pkg/services/accessrequest/service.go` with the `Service` struct, its constructor and dependency injection (store, routing, grant, metrics, audit, notifications). Method bodies are added in the story phases.

### Wiring and route gating

- [X] T026 Register the access request service and its providers in the Wire set in `pkg/server/` (`wire.go` or the relevant wireset), then run `make gen-go`
- [X] T027 Create `pkg/api/accessrequest.go` route registration under `/api/access-requests`, mounted only when the `accessRequests` toggle is on (FR-049); register the group in the existing API route setup in `pkg/api/api.go`
- [X] T028 [P] Create `pkg/api/accessrequest_test.go` with a test that every route returns 404 when the toggle is off (FR-049)

**Checkpoint**: Foundation ready. Schema, store, routing, grant primitives, audit, metrics and route gating exist. User story work can now begin.

---

## Phase 3: User Story 1 - Ask for access from the page that blocked me (Priority: P1) 🎯 MVP

**Goal**: A signed-in user who hits a dashboard, folder or data source they cannot open lands on a request page that describes the item, lets them choose level and duration, takes a justification, and shows the approvers and channels notified.

**Independent Test**: As a Viewer who is not an admin on a dashboard, open its link, confirm the request page appears with the dashboard summary, submit a request for Edit for one hour with a justification, and confirm the page shows the approvers and channels notified.

### Tests for User Story 1

- [X] T029 [P] [US1] Add API tests in `pkg/api/accessrequest_test.go` for `GET /api/access-requests/item` (same body for missing vs forbidden items; plain 404 for missing), `GET /team/{teamUid}`, `GET /eligibility`, and `POST /requests` status codes (201, 200 existing, 400, 403, 409, 404) per `specs/001-access-requests/contracts/http-api.md`
- [X] T030 [P] [US1] Add service tests in `pkg/services/accessrequest/service_test.go` for: item summary snapshot (FR-003); already-held access refused with 409 (FR-004); duplicate pending request returns the existing one (FR-005); duration below 15 minutes refused and above the cap capped and marked (FR-021, `AccessRequest.requested_duration_seconds`, `AccessRequest.granted_duration_seconds`, `AccessRequest.duration_capped`); kind not allowed by policy refused (FR-035)
- [X] T031 [P] [US1] Add Jest + RTL tests in `public/app/features/access-requests/RequestPage/RequestPage.test.tsx` for: summary renders with no item access; "already has access" and "pending exists" states; justification rendered as text, not markup (FR-055). Follow the `frontend-testing-strategy` skill.

### Implementation for User Story 1

- [X] T032 [US1] In `pkg/services/accessrequest/service.go`, implement item summary lookup for dashboards, folders and data sources (kind, title, folder path, description, tags; folder child dashboards; data source type, URL, database, user name; current Admin holders with name, login, email). Return the same body for missing-or-forbidden items, and a plain not-found for missing items (FR-002, FR-003, SC-002). Store the summary snapshot in `AccessRequest.item_summary`.
- [X] T033 [US1] In `pkg/services/accessrequest/service.go`, implement eligibility: `already_has_access`, `pending_exists` (with request UID), `requestable` (with policy maxima and allowed durations), `refused` (with reason) (FR-004, FR-005)
- [X] T034 [US1] In `pkg/services/accessrequest/service.go`, implement request creation with server-side validation (FR-054): `AccessRequest.kind`, `AccessRequest.target_type`, `AccessRequest.target_uid` (for team membership, store the team ID per `data-model.md` `AccessRequest.target_uid` and accept the team UID from the API, resolved server-side), `AccessRequest.justification` (max 1000 characters, plain text), `AccessRequest.requester_user_id` (active user only, edge case), `AccessRequest.home_type` and `AccessRequest.home_uid`. Duration minimum 15 minutes and cap to the lower of policy and instance maxima (FR-021). Conditional insert with the pending duplicate check; return the existing pending request when one exists.
- [X] T035 [US1] In `pkg/services/accessrequest/service.go`, include the resolved approvers and their notification channels in the request response (FR-003, SC-010), using `routing.go` from T018
- [X] T036 [US1] In `pkg/api/accessrequest.go`, implement handlers `GET /item`, `GET /team/{teamUid}`, `GET /eligibility`, `POST /requests` with the status mapping in `specs/001-access-requests/contracts/http-api.md`. Input validation at the handler boundary; no trust in browser-supplied home for elevation (handled in US3).
- [X] T037 [US1] Create the RTK Query slice in `public/app/features/access-requests/api/api.ts` for item, team, eligibility and create-request endpoints (PR 2)
- [X] T038 [P] [US1] Create `public/app/features/access-requests/RequestPage/RequestPage.tsx`: item summary card, level, duration and justification form, and the submitted state listing each approver and channel. Render the justification as text children only (FR-055). Use `useStyles2` and `@grafana/ui` components (PR 2)
- [X] T039 [P] [US1] Create `public/app/features/access-requests/NotFoundOrRequest.tsx`, the wrapper that shows the request page in place of not-found and permission-error results, and returns the original error when the feature is off (PR 2)
- [X] T040 [US1] Hook `NotFoundOrRequest` into the not-found and permission-error branches in `public/app/features/dashboard-scene/pages/DashboardScenePage.tsx`, the folder page under `public/app/features/browse-dashboards/`, and the data source page under `public/app/features/datasources/`, at the hook points from T009 (PR 2)
- [X] T041 [P] [US1] Add e2e selectors to `RequestPage.tsx` and `NotFoundOrRequest.tsx` using the `add-e2e-selectors` skill (PR 2)

**Checkpoint**: User Story 1 is fully functional: a blocked user can open the request page and submit a request. Approval is not yet possible.

---

## Phase 4: User Story 2 - Owners decide the request in Grafana or by email (Priority: P1)

**Goal**: Approvers are notified in-app and by email, decide in Grafana (from the card, the timeline or the inbox), and the requester is notified of the outcome. The requester can never decide their own request.

**Independent Test**: Create a folder with one folder admin and a requester who is not an admin. Submit a request from the requester. Confirm the folder admin, and no one else, receives the notification, and that approving it grants access that is visible on the requester's next page load.

### Tests for User Story 2

- [X] T042 [P] [US2] Add service tests in `pkg/services/accessrequest/service_test.go` for: one-approval policy approves on first approve and denies on first deny (FR-013); two-approval policy stays pending on one approval, approves on two different approvers, and same approver twice counts once; denial before quorum denies; a decided request refuses a new decision and returns the existing outcome (FR-015); the requester cannot decide their own request even as org admin (FR-011, SC-004); the requester's cancel moves a pending request to `cancelled` with `requester_cancelled` (FR-006)
- [X] T043 [P] [US2] Add API tests in `pkg/api/accessrequest_test.go` for `POST /requests/{uid}/decision` (403 for non-approver and for the requester; 200 with `alreadyDecided`; 409 on conflicting outcome), `GET /requests/{uid}` (404 for users without requester, approver or org admin role, FR-048), `GET /requests?scope=mine|to-decide|all` (`all` org admin only), and `POST /requests/{uid}/cancel`
- [X] T044 [P] [US2] Add notification tests in `pkg/services/accessrequest/notify_test.go` for: every resolved approver except the requester is notified in-app and by email on creation (FR-036, SC-009); the requester is notified on each decision (FR-037); the email contains the request page link (requires sign-in)
- [X] T045 [P] [US2] Add Jest + RTL tests in `public/app/features/access-requests/Inbox/Inbox.test.tsx` and in the decision controls of `RequestPage.test.tsx` for: inbox scopes; approve and deny controls shown only to approvers and org admins; timeline shown to requester, approvers and org admins

### Implementation for User Story 2

- [X] T046 [US2] In `pkg/services/accessrequest/service.go`, implement `Decide` for channels `web` and `email`: conditional transition from `pending` (`AccessRequest.state`), insert of the `Decision` row (`Decision.request_id`, `Decision.decider_user_id`, `Decision.outcome`, `Decision.channel`), quorum counting per FR-013, and the grant apply via `grant.go` on approval (`AccessRequest.decided_by_user_id`, `AccessRequest.decided_channel`, `AccessRequest.decided_at`). Requester excluded (FR-011). Refuse decisions by anyone who is not a resolved approver or org admin (FR-016).
- [X] T047 [US2] In `pkg/services/accessrequest/service.go`, implement `Cancel` for the requester (`AccessRequest.cancel_reason = requester_cancelled`) and the read paths for the card, the timeline and the inbox scopes, with the visibility rule of FR-048
- [X] T048 [US2] Create `pkg/services/accessrequest/notify.go` for in-app and email notifications on request creation (every resolved approver except the requester) and on each decision (requester), using the existing notification channels from T011 (FR-036, FR-037, FR-038: no digests). The email links to the request page, and the decision is made after sign-in.
- [X] T049 [US2] In `pkg/api/accessrequest.go`, implement `GET /requests/{uid}`, `GET /requests`, `POST /requests/{uid}/cancel`, `POST /requests/{uid}/decision` per `specs/001-access-requests/contracts/http-api.md`. The decision response includes the current outcome.
- [X] T050 [US2] Extend the RTK Query slice in `public/app/features/access-requests/api/api.ts` with the card, inbox, cancel and decision endpoints (PR 2)
- [X] T051 [P] [US2] Create `public/app/features/access-requests/Inbox/Inbox.tsx` for the access requests inbox with the `mine`, `to-decide` and `all` scopes (PR 2)
- [X] T052 [US2] Extend `public/app/features/access-requests/RequestPage/RequestPage.tsx` with the request card and timeline for requester, approver and org admin, the approve and deny controls, and the cancel control for the requester (PR 2)
- [X] T053 [US2] Register the frontend routes for the request page (`/access-requests/:uid`) and the inbox in the app route definitions under `public/app/routes/` so email links open the page after sign-in (PR 2)

**Checkpoint**: User Stories 1 and 2 work together: requests are routed, decided in Grafana or by email, and the requester is notified.

---

## Phase 5: User Story 3 - Access is granted for a window and removed automatically (Priority: P1)

**Goal**: An approved request gives exactly the requested access with an end time (permission, team membership or basic role). When the window closes, or an approver ends it early, Grafana removes exactly what it granted and keeps separately given access. A background sweep does this within 60 seconds, including after restart.

**Independent Test**: Approve a one-hour Editor request for a dashboard. Confirm Editor access works during the window, then confirm that after the window it is gone while an Admin permission an admin added separately during the window remains.

### Tests for User Story 3

- [X] T054 [P] [US3] Create `pkg/services/accessrequest/sweep_test.go` with `testing/synctest` tests (no sleeps) for: an active grant is reverted within 60 seconds of `Grant.ends_at` and the request moves to `expired` (FR-020, FR-025, SC-003); the sweep is rebuilt from the database after a simulated restart mid-window and still reverts on time; a failed reversal is retried on later ticks and logged as `revert_failed` (edge case)
- [X] T055 [P] [US3] Extend `pkg/services/accessrequest/grant_test.go` for: a separate permission at a different level survives reversal (US3 scenario 3); a separate permission at the same level survives when the row was rewritten (per the T004 outcome); the basic role returns to the snapshot role (US3 scenario 4); a role raised by someone else is not lowered; a role given separately is never lowered
- [X] T056 [P] [US3] Add tests in `pkg/services/accessrequest/service_test.go` for: duration above policy max or instance max is capped and `AccessRequest.duration_capped` is set (US3 scenario 5); elevation home derived server-side from the dashboard folder, falling back to `org` (FR-008); a grant applied in the window and then ended early moves the request to `revoked` (US3 scenario 6)
- [X] T057 [P] [US3] Add Jest + RTL test in `public/app/features/access-requests/RequestPage/RequestPage.test.tsx` for the capped-duration notice and the grant state shown on the card (PR 2)

### Implementation for User Story 3

- [X] T058 [US3] Add the instance maximum grant duration (default 8 hours, hard ceiling 24 hours) as a setting in `pkg/setting/setting.go` with defaults in `conf/defaults.ini` (for example section `[access_requests]`, key `max_grant_duration`). Validate the ceiling at load (FR-021).
- [X] T059 [US3] In `pkg/services/accessrequest/service.go`, on approval set `Grant.starts_at`, `Grant.ends_at = starts_at + granted duration`, `Grant.state` from `applying` to `active`, and `AccessRequest.granted_duration_seconds`. A crash between steps leaves `applying`, which the sweep resolves (data-model.md Grant rules, R-4).
- [X] T060 [US3] Create `pkg/services/accessrequest/sweep.go` as a `registry.BackgroundService` ticking every 15 seconds under serverlock (`pkg/services/serverlock`): select active grants with `Grant.ends_at <= now` using the `(state, ends_at)` index, revert via `grant.go`, and set the request state to `expired` (`Grant.end_reason = expired`) using conditional updates `WHERE state='active'`. Retry failed reversals on later ticks (`Grant.revert_attempts`, `Grant.last_error`, `Grant.revert_status`). Resolve `applying` grants (re-apply idempotently or revert).
- [X] T061 [US3] In `sweep.go`, cancel pending requests older than 7 days with `AccessRequest.cancel_reason = lapsed_7d` and notify the requester (spec Assumptions, R-13)
- [X] T062 [US3] Register the sweep as a background service in the Wire set in `pkg/server/` and run `make gen-go`
- [X] T063 [US3] Implement the early revert path in `grant.go` and `service.go` for `Grant.end_reason = revoked`, used by US8. Keep the revert logic shared with the sweep.
- [X] T064 [US3] Implement role elevation kinds `role_editor` and `role_admin` in `grant.go` (basic role change through the org service, snapshot in `Grant.applied` with `basic_role.before`, reversal restores the higher-of rule per the edge case)
- [X] T065 [US3] Show the capped duration notice and the grant start and end on the request card in `public/app/features/access-requests/RequestPage/RequestPage.tsx` (PR 2)

**Checkpoint**: User Stories 1 to 3 are the MVP. Access is granted for a window and removed by the sweep within 60 seconds.

---

## Phase 6: User Story 4 - Approve requests from Slack (Priority: P2)

**Goal**: Approvers receive the request card in the policy's Slack contact point with Approve and Deny buttons. Clicks are verified and recorded as the approver's Grafana account, and the Slack message is updated. Existing Slack contact points work without reconfiguration (SC-008), and those without a signing secret are accepted under FR-041.

**Independent Test**: Configure a policy with an existing Slack contact point that has no signing secret. Submit a request, click Approve in Slack as an approver whose Slack email matches their Grafana account, and confirm the Grafana request is approved and the Slack message shows the approver.

### Tests for User Story 4

- [X] T066 [P] [US4] Create `pkg/services/accessrequest/slack/interactions_test.go` for: valid signature accepted; missing or invalid signature rejected with 401 and no state change (FR-040); timestamp older than 5 minutes rejected; no-secret path accepted only when `message.ts` and `channel.id` match `AccessRequest.slack_message_ts` and `AccessRequest.slack_channel_id` and the user is a resolved approver (FR-041); unmatched email gets the "cannot decide" response (FR-042); duplicate clicks on a decided request change nothing
- [X] T067 [P] [US4] Create `pkg/services/accessrequest/slack/message_test.go` for: card carries Approve and Deny with `action_id` values and only the request UID as `value`; justification escaped for mrkdwn and shown as text (FR-055)
- [X] T068 [P] [US4] Add tests in `pkg/api/accessrequest_slack_test.go` for `POST /api/access-requests/slack/interactions`: form-encoded `payload`, 400 on malformed payload without logging the payload, 401 on invalid signature, 200 ephemeral responses per `specs/001-access-requests/contracts/slack-interactions.md`

### Implementation for User Story 4

- [X] T069 [P] [US4] Create `pkg/services/accessrequest/slack/message.go` for card rendering for bot-token posting (`chat.postMessage`) and incoming-webhook posting (blocks), per the decision in T005
- [X] T070 [US4] Read the bot token and signing secret through the secure-settings accessor (T008), never return them (FR-030), in `pkg/services/accessrequest/slack/`
- [X] T071 [US4] In `pkg/services/accessrequest/notify.go`, post one Slack message to the policy's contact point on request creation (FR-036) and store `AccessRequest.slack_channel_id` and `AccessRequest.slack_message_ts`
- [X] T072 [US4] In `notify.go`, update the Slack message after each decision to "Approved by <name> · <time since request>" or "Denied by <name> · <time since request>" via `chat.update` or the payload `response_url` (`contracts/slack-interactions.md`). A failed update is logged; the decision stands.
- [X] T073 [US4] Implement `pkg/services/accessrequest/slack/interactions.go`: signature check with `X-Slack-Signature` and `X-Slack-Request-Timestamp` when a signing secret is set (FR-040); the no-secret fallback (FR-041); identity mapping by payload email or `users.info`, matched case-insensitively (FR-042); decision via `Decide` with channel `slack` (FR-043); the ephemeral responses in the contract
- [X] T074 [US4] Create the `POST /api/access-requests/slack/interactions` handler in `pkg/api/accessrequest_slack.go`, outside the normal auth middleware but inside the toggle gate; validate the payload server-side (FR-054); log request UID, team ID, channel ID, outcome, result code, never the raw payload or tokens (FR-030)

**Checkpoint**: Slack approvals work for both contact point types, and existing contact points need no changes (SC-008).

---

## Phase 7: User Story 5 - On-call responders are approved immediately (Priority: P2)

**Goal**: A policy can name an on-call source. A requester who is on call right now is approved immediately and recorded as decided by the on-call schedule. Lookup failures fall back to normal routing with no auto-approval. Results are cached for 30 seconds per policy.

**Independent Test**: Configure a folder policy whose on-call source reports the requester as on call. Submit a request for Editor for two hours and confirm it is approved within one minute, is recorded as approved by the on-call schedule, and that the grant ends at the end of the window.

### Tests for User Story 5

- [X] T075 [P] [US5] Create `pkg/services/accessrequest/oncall/source_test.go` with `testing/synctest` tests (no sleeps) for the 30-second per-policy cache keyed by `(policyID, email)`: a hit within 30 seconds does not call the source; after 30 seconds it does (FR-028)
- [X] T076 [P] [US5] Create `pkg/services/accessrequest/oncall/custom_test.go` with `httptest` stubs for: JSON array read at `emailsJsonPath`; unexpected shape is an error (treated as not on call); 5-second timeout; response larger than 64 KiB is an error; redirect to a different host refused; email match case-insensitive and trimmed; auth header never logged (`contracts/oncall-source.md`)
- [X] T077 [P] [US5] Create `pkg/services/accessrequest/oncall/pagerduty_test.go` and `opsgenie_test.go` with `httptest` stubs for on-call listing and email matching
- [X] T078 [P] [US5] Add tests in `pkg/services/accessrequest/service_test.go` for: on-call approves immediately with decider NULL and channel `oncall` (FR-026, FR-014); not on call routes normally with timeline `oncall_decision`; error routes normally, records `oncall_error`, and never auto-approves (FR-027); the lookup counter increments with the `result` label (FR-053)

### Implementation for User Story 5

- [X] T079 [P] [US5] Create `pkg/services/accessrequest/oncall/source.go` with the `Source` interface (`OnCall(ctx, email)`, `Test(ctx)`), `TestResult`, and the 30-second per-policy in-memory cache (FR-028)
- [ ] T080 [P] [US5] Create `pkg/services/accessrequest/oncall/irm.go` for Grafana on-call (IRM) schedules through the interface confirmed in T011
  BLOCKED: deferred in v1. Grafana IRM has no on-call interface in OSS `pkg/` (research R-8), so no `irm.go` was written; a save with kind `irm` is refused with a validation error (see `contracts/oncall-source.md` Implementation decisions).
- [X] T081 [P] [US5] Create `pkg/services/accessrequest/oncall/pagerduty.go` using the PagerDuty REST API with the token from encrypted storage
- [X] T082 [P] [US5] Create `pkg/services/accessrequest/oncall/opsgenie.go` using the Opsgenie REST API with the API key from encrypted storage
- [X] T083 [P] [US5] Create `pkg/services/accessrequest/oncall/custom.go` with the configured HTTP call, 5-second timeout, `io.LimitReader` at 64 KiB, no redirect to a different host, egress rules from T006, and checks at save time and call time (FR-031)
- [X] T084 [US5] In `pkg/services/accessrequest/service.go`, call the policy's on-call source when a request arrives under that policy. On "on call", approve via the approval path with decider NULL and channel `oncall`. On error, route normally and record `oncall_error`. Update the on-call lookup metric (FR-026 to FR-028, FR-053).
- [X] T085 [US5] Implement `OnCallSource` CRUD in `pkg/services/accessrequest/store.go` and the service, with the secret stored through the secrets service in `OnCallSource.secret_encrypted` and never returned in responses (FR-030). Cite `OnCallSource.kind`, `OnCallSource.config`, `OnCallSource.name`.
- [X] T086 [US5] Implement the on-call source routes in `pkg/api/accessrequest_policy.go`: `GET /oncall-sources` (PA or OA), `POST /oncall-sources` (OA), `PUT /oncall-sources/{id}` (OA; omitted secret keeps stored value), `POST /oncall-sources/{id}/test` (OA only sees the body) per `contracts/http-api.md` (FR-029)
- [X] T087 [P] [US5] Create `public/app/features/access-requests/Policy/OnCallSourceForm.tsx` for the source kind, config, write-only secret, and the test button showing status and body to org admins (PR 2)

**Checkpoint**: On-call responders get access within a minute when the source is configured. Failures never auto-approve.

---

## Phase 8: User Story 6 - Owners manage the approval policy for their item (Priority: P2)

**Goal**: Folder admins, team admins and data source admins get a Policy tab beside Permissions. Policies set approvers, required approvals, durations, allowed kinds, Slack contact point and on-call source. Subfolders inherit unless they set their own. Org admins set the org default.

**Independent Test**: As a folder admin, set a policy requiring two approvals on a folder, create a subfolder with no policy, submit a request in the subfolder, and confirm two different approvers are needed.

### Tests for User Story 6

- [X] T088 [P] [US6] Add service tests in `pkg/services/accessrequest/service_test.go` for policy save: non-admin refused (FR-034, US6 scenario 3); max duration above instance max capped on save (FR-035); `required_approvals` other than 1 or 2 refused; `default_duration_seconds` above max refused (`ApprovalPolicy.default_duration_seconds`, `ApprovalPolicy.max_duration_seconds`); `team_permanent_allowed` only on team policies (`ApprovalPolicy.team_permanent_allowed`); subfolder with its own policy uses it (US6 scenario 2)
- [X] T089 [P] [US6] Add API tests in `pkg/api/accessrequest_test.go` for `GET`, `PUT`, `DELETE /policies/{homeType}/{homeUid}` (403 for non-admins) and `GET`, `PUT /policies/org/default` (org admin only)
- [X] T090 [P] [US6] Add Jest + RTL tests in `public/app/features/access-requests/Policy/PolicyTab.test.tsx` for the approver picker, required approvals, durations, allowed kinds and the save error state (PR 2)

### Implementation for User Story 6

- [X] T091 [US6] In `pkg/services/accessrequest/service.go`, implement `GetPolicy` (with inheritance source, FR-032), `PutPolicy` (validation and capping per FR-033 and FR-035; the policy cites `ApprovalPolicy.home_type`, `ApprovalPolicy.home_uid`, `ApprovalPolicy.required_approvals`, `ApprovalPolicy.allowed_kinds`, `ApprovalPolicy.slack_contact_point_uid`, `ApprovalPolicy.oncall_source_id`) and `DeletePolicy`. Admin check: item admin or org admin (FR-034).
- [X] T092 [US6] In `pkg/services/accessrequest/store.go`, implement policy persistence with approver rows in `ApprovalPolicyApprover` (`principal_type` `user` or `team`) replaced transactionally on save
- [X] T093 [US6] Implement the org default policy (`ApprovalPolicy.home_type = org`, `home_uid = org`) and org admin checks in `service.go` and `store.go` (FR-047)
- [X] T094 [US6] Create `pkg/api/accessrequest_policy.go` with the policy routes from `contracts/http-api.md`, validating all input server-side (FR-054)
- [X] T095 [US6] Create `public/app/features/access-requests/Policy/PolicyTab.tsx` as the shared policy tab component (approvers, required approvals, durations, allowed kinds, Slack contact point, on-call source) (PR 2)
- [X] T096 [P] [US6] Add the Policy tab beside Permissions for folders in `public/app/features/browse-dashboards/`, for data sources in `public/app/features/datasources/`, gated by the toggle (PR 2)

**Checkpoint**: Owners route requests through their own policy, and subfolder inheritance works.

---

## Phase 9: User Story 7 - Ask to join a team (Priority: P3)

**Goal**: A user can request membership of a team from the team page. The team policy decides permanent or time-boxed membership. Approval adds the user, and time-boxed membership is removed at the end.

**Independent Test**: On a team whose policy allows time-boxed membership for up to four hours, request membership for two hours, approve it, confirm membership, then confirm it is removed when the window ends.

### Tests for User Story 7

- [X] T097 [P] [US7] Add service tests in `pkg/services/accessrequest/service_test.go` for: permanent membership approved when the team policy allows it (US7 scenario 1); permanent request refused or capped when only time-boxed is allowed (FR-022, US7 scenario 2); time-boxed removal keeps separately given membership (US7 scenario 3)
- [X] T098 [P] [US7] Add Jest + RTL test in `public/app/features/teams/` for the request membership control (PR 2)

### Implementation for User Story 7

- [X] T099 [US7] In `pkg/services/accessrequest/service.go`, handle kind `member` with the home set to the team and `AccessRequest.target_uid` storing the team ID. Apply the permanent rule (FR-022, `ApprovalPolicy.team_permanent_allowed`). Membership grant and reversal use `grant.go` (`team_member.was_member` snapshot).
- [X] T100 [US7] Add the request membership control to the team page under `public/app/features/teams/`, and the team Policy tab wiring (PR 2)

---

## Phase 10: User Story 8 - Extend or end a grant early (Priority: P3)

**Goal**: Fifteen minutes before a grant ends, the requester is reminded once with an Extend action. An approved extension moves the existing grant's end time. Approvers and org admins can end any active grant early.

**Independent Test**: Let a one-hour grant run to 45 minutes, confirm the reminder arrives, click Extend, approve it, and confirm the end time moves and the reminder is not sent again.

### Tests for User Story 8

- [X] T101 [P] [US8] Add `testing/synctest` tests in `pkg/services/accessrequest/sweep_test.go` for: reminder sent once at 15 minutes before `Grant.ends_at` and `Grant.reminded_at` set (FR-023, US8 scenario 1); reminder not sent again on later ticks
- [X] T102 [P] [US8] Add service tests in `pkg/services/accessrequest/service_test.go` for: approved extension moves `Grant.ends_at` and creates no second grant (FR-023, US8 scenario 2); denied extension leaves the original window (US8 scenario 3); approver or org admin ends an active grant early, reverts it, and moves the request to `revoked` (FR-024, US8 scenario 4); a requester cannot end a grant
- [X] T103 [P] [US8] Add API tests in `pkg/api/accessrequest_test.go` for `POST /requests/{uid}/extend` and `POST /requests/{uid}/end` (403 for non-approver)

### Implementation for User Story 8

- [X] T104 [US8] In `pkg/services/accessrequest/sweep.go`, send the single reminder 15 minutes before `Grant.ends_at` with the Extend action and set `Grant.reminded_at` (FR-023)
- [X] T105 [US8] In `pkg/services/accessrequest/service.go`, implement `Extend` (new request for the same access, linked to the grant) and, on approval, move `Grant.ends_at` on the existing grant without inserting a second row
- [X] T106 [US8] In `pkg/services/accessrequest/service.go`, implement `End` for approvers and org admins: `Grant.end_reason = revoked`, revert through `grant.go` (T063), and `AccessRequest.state = revoked`
- [X] T107 [US8] Add `POST /requests/{uid}/extend` and `POST /requests/{uid}/end` to `pkg/api/accessrequest.go`
- [X] T108 [US8] Add the Extend action to the reminder and an End control on the request page in `public/app/features/access-requests/` (PR 2)

---

## Phase 11: User Story 9 - Request access in another organization (Priority: P3)

**Goal**: A link to a dashboard, folder or data source in another organization on the same instance shows the request page for the owning organization. Approval adds the requester to that organization with basic role None plus the requested access, and reversal removes the membership if it was created by the grant. Instance operators can turn this off.

**Independent Test**: As a user who is not a member of organization B, open a dashboard link into organization B, submit a request, approve it, and confirm membership with role None and the requested access. Confirm that after expiry the membership is removed.

### Tests for User Story 9

- [X] T109 [P] [US9] Add service tests in `pkg/services/accessrequest/service_test.go` for: request created in the owning org (FR-044); approval adds org membership with basic role None plus access (FR-045); reversal removes membership when `Grant.applied.org_member_before` is false; the instance setting off yields not-found or permission error (FR-046)
- [X] T110 [P] [US9] Add Jest + RTL test in `public/app/features/access-requests/RequestPage/RequestPage.test.tsx` for the cross-org request page label (PR 2)

### Implementation for User Story 9

- [X] T111 [US9] In `pkg/services/accessrequest/service.go`, resolve the item's owning org and create the request there (`AccessRequest.org_id`, `Grant.org_id`) (FR-044)
- [X] T112 [US9] In `pkg/services/accessrequest/grant.go`, add org membership with basic role None and the requested access on approval; record `Grant.applied.org_member_before`; remove the membership on reversal only when the grant added it (FR-045)
- [X] T113 [US9] Add the instance setting that disables cross-organization requests in `pkg/setting/setting.go` and `conf/defaults.ini`, enforced in service and API (FR-046)
- [X] T114 [US9] Show the owning organization on the request page in `public/app/features/access-requests/RequestPage/RequestPage.tsx` (PR 2)

---

## Phase 12: User Story 10 - Organization admins control the feature (Priority: P3)

**Goal**: Org admins turn Access Requests off for their organization, disable role elevation while keeping other kinds, and set the organization default policy. Org admins see and decide every request in their org.

**Independent Test**: As an org admin, disable role elevation, then confirm an elevation request is refused and a folder access request still works. Turn the feature off and confirm the request page shows the normal error.

### Tests for User Story 10

- [X] T115 [P] [US10] Add API tests in `pkg/api/accessrequest_test.go` for `GET /settings` and `PUT /settings` (org admin only, 403 otherwise, US10 scenario 4); org disabled returns the normal not-found or permission error (US10 scenario 1); elevation disabled refuses `role_editor` and `role_admin` with 403 and still accepts resource requests (US10 scenario 2)
- [X] T116 [P] [US10] Add Jest + RTL test in `public/app/features/access-requests/` for the org settings form (PR 2)

### Implementation for User Story 10

- [X] T117 [US10] Store the org enable and elevation flags in the existing org preferences store chosen in T011 (no new table), in `pkg/services/accessrequest/service.go`
- [X] T118 [US10] Implement `GET /settings` and `PUT /settings` in `pkg/api/accessrequest_policy.go` (org admin only) and enforce the flags in service and API (FR-047)
- [X] T119 [US10] Add the org settings section for Access Requests (enable, elevation, default policy link) in the org admin area under `public/app/features/` (PR 2)

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Verification, end-to-end journeys, and the release checks

- [X] T120 [P] Review every metric against `contribute/backend/instrumentation.md`: names under `grafana_access_requests_`, labels limited to `kind`, `outcome`, `channel`, `source`, `result`, registration once in the constructor (`pkg/services/accessrequest/metrics.go`)
- [X] T121 [P] Verify the enterprise audit writer compiles with `go build -tags enterprise ./pkg/services/accessrequest/...` (`pkg/services/accessrequest/audit_enterprise.go`)
- [ ] T122 Write the Playwright journeys (request, approve by email link, expiry) in the location resolved by T010 (FR-002, SC-002, SC-003), following the `frontend-testing-strategy` skill (PR 2) BLOCKED: the three journeys are written in `e2e-playwright/access-requests-suite/` and type-check and lint clean, but they have not been executed. `pnpm e2e:playwright` needs a built backend (`make build-go`) and a frontend bundle, which are not in this worktree
- [X] T123 [P] Add e2e selectors to the Policy, Inbox and org settings components via the `add-e2e-selectors` skill (PR 2)
- [ ] T124 Run `go test ./pkg/services/accessrequest/... ./pkg/api/ -run AccessRequest`, `go test ./pkg/services/sqlstore/migrations/ -run Golden`, and `make test-go-integration` / `make test-go-integration-postgres` / `make test-go-integration-mysql`; fix failures. BLOCKED: `make test-go-integration` fails in 83 packages here because the plugin loader rejects the pnpm `node_modules` paths under this worktree (`walk: file ... not inside of plugin directory`). The access request packages and the migration tests pass on SQLite, PostgreSQL and MySQL (run with `GRAFANA_TEST_DB`), but the repo-wide target has not passed on any backend.
- [X] T125 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, and `pnpm exec jest --no-watch public/app/features/access-requests`; fix failures (PR 2 for frontend commands) (Note: `make lint-go` was run scoped to the touched packages with 0 issues, not repo-wide; `pnpm lint`, `tsc --noEmit` and the access-requests Jest suites pass.)
  - Backend note: `make lint-go` with `GO_LINT_FILES` set to the access request packages, `pkg/services/sqlstore/migrations/` and `pkg/api/` reports 0 issues. The pnpm commands and Jest belong to the frontend pass and were not run here.
- [ ] T126 Security review pass against FR-030 (no secret returned), FR-031 (on-call egress, timeout, size), FR-054 and FR-055 (server validation, plain-text justification), SC-004 (requester never decides), and the Slack no-secret trade-off in spec Assumptions (security reviewers to confirm). BLOCKED: the Slack no-signing-secret path (open finding S1 below) is an approval-level trade-off that needs human security sign-off, and the spec requires a `signing_secret` field before interactive decisions are production-safe. Every other item was checked and is fixed or recorded below.
  - Follow-ups from the backend Polish pass, deferred as not safe to change here: (a) the on-call secret still goes through the legacy `secrets.Service` (its SA1019 is suppressed in `service.go`); move it to the non-deprecated secret store. (b) `scope=to-decide` evaluates every pending request in the org on each list call to find the ones the caller can decide; a store-side filter on approvers would bound that cost. Inbox paging itself is done (see data-model.md, Polish decisions).
  - Security review, fixed in this pass (verified with the commands below): F1 `pkg/api/accessrequest.go` `decideAccessRequest` accepted any `channel` from the body, so a web decision could be recorded as `slack`; it now accepts only `web` (default) and `email`, as `contracts/http-api.md` says (test added in `pkg/api/accessrequest_test.go`). F2 `pkg/services/accessrequest/oncall/source.go` `checkHost` documented refusing URLs with credentials but did not; userinfo is now refused, so a credential cannot sit in the plain config that the API returns (test case in `oncall/custom_test.go`). F3 `oncall/source.go` `sameHostRedirect` allowed an https-to-http redirect on the same host, which would send the auth header in clear; scheme changes are now refused. F4 `oncall/pagerduty.go` `OnCall` gave each user read its own 5 s timer, so a lookup could run about 130 s; one 5 s deadline now covers the whole lookup. F5 `pkg/services/accessrequest/service.go` `summaryURL` (used by `loadItem`) returned a data source URL with its password to any signed-in user; the password is now dropped (test `TestSummaryURLDropsPassword` in `models_test.go`).
  - Security review, open follow-ups (not fixed here):
    - S1 (High, BLOCKED) `pkg/services/accessrequest/slack/interactions.go:136-157`, `slack/payload.go:94`, `slack/settings.go:54`: the signature check never runs because `SlackIntegration` has no `signing_secret` field (external `grafana/alerting` module). Without it, any unauthenticated POST to `/api/access-requests/slack/interactions` that carries a request UID, a matching channel and timestamp (webhook posts match on UID alone, `interactions.go:125`) and an approver's email in `user.email` (or a Slack user ID that `users.info` maps to one) approves or denies the request. This is the documented FR-041 trade-off; it needs security sign-off and the signing-secret field before interactive decisions are production-safe.
    - S2 (Medium) `pkg/services/accessrequest/oncall/source.go:354-377` `checkHost` and `custom.go` `checkScheme`: only literal IPs are checked, so a public name that resolves to a private address, `localhost.` and `*.localhost` pass. The shared egress validator (`pkg/services/validations/oss.go`) is a no-op in OSS. A resolve-then-check is not a control on its own (DNS rebinding between check and dial). A real fix needs a dial-time address check in the shared provider or the Enterprise validator. Not added here.
    - S3 (Medium) `oncall/custom.go` and `oncall_sources.go:209-217`: a query string on a custom URL (`?token=...`) is stored in the plain `config` and returned to org admins and policy admins. Userinfo is refused now; query strings are not, because some endpoints need them. Product decision: refuse secret-looking query keys, or require the credential in `authHeader`.
    - S4 (Low) `pkg/services/accessrequest/slack/client.go:35-51,104` and `pkg/services/accessrequest/notify.go:228-236` (`postSlack`): the Slack client does not use the shared `httpclientprovider`, so the egress validator does not run on it. The Web API host is fixed to `slack.com`, and the webhook URL is admin-set, as in the alerting Slack notifier. Route through the provider in a follow-up, with the test server base kept.
    - S5 (Low) `pkg/services/accessrequest/service.go:500-506` `PutPolicy`: the Slack contact point UID is checked for format only. It is org scoped (no cross-org read), but a folder or team admin can point justification and requester name at any org contact point that has a `url`. Validate that it exists and is a Slack type at save time.
    - S6 (Low) `oncall_sources.go:57-73` `ListOnCallSources`: a policy admin gets every org source with its config, not only the sources for the home they administer as `contracts/http-api.md` says. Filter by home or drop the config for non-org admins.
    - S7 (Privacy trade-off, FR-003, open for product) `service.go:843-905`: `ItemSummary` and `TeamSummary` show titles, admin names and emails, datasource URL, database and user, folder child dashboard titles (`loadItem` uses a service identity, so folder read permissions are not applied), and team names to any signed-in user. This is what FR-003 asks for, but titles of dashboards in restricted folders are visible to every signed-in user. Needs a product decision.
    - Checked and found sound: all store queries are parameterised, with literal ORDER BY and LIMIT (`store.go`); cursors are integers filtered by org; requester can never decide, end or revoke (`service.go` `authorizeDecider`, `RevokeGrant`, `routing.go` `withoutRequester`); Slack signature uses a 5 minute window, `hmac.Equal` and a 64 KiB body cap, and runs before any state change; secrets are write-only and never logged or in timeline detail; email `.html` templates escape through `html/template` and the subject carries no user text; the frontend has no HTML sinks, and the justification is rendered as text; the Slack message escapes `&<>` (`slack/message.go`).
  - Verification: `go test ./pkg/services/accessrequest/... -count=1` passes; `go test -run TestAccessRequest ./pkg/api/ -count=1` passes; `go build ./pkg/services/accessrequest/... ./pkg/api/...` and gofmt are clean on every changed file. No frontend file changed, so Jest was not run for this pass.
- [ ] T127 Run the `specs/001-access-requests/quickstart.md` sections 2 to 7 and record results; do not push. Confirm the backend diff touches only `pkg/`, `conf/`, and migrations, and the frontend diff only `public/` and `packages/`, then present the summary for human approval before any `git push` (`AGENTS.md` Human Review Gates). BLOCKED: quickstart sections 2 and 3 ran and pass, and the diff check is recorded. Sections 4 to 7 could not run here (no running Grafana, no Slack or on-call accounts); see the Verification record in `quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Starts immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. T004 blocks T020 and T055 (same-level rule). T005 blocks T069 and T073. T006 blocks T083. T009 blocks T040. T010 blocks T122.
- **User Stories (Phase 3+)**: Depend on Foundational. US1 is the MVP. US2 needs the grant apply path (T020). US3 completes the time-boxed behaviour. US4 and US5 depend on US2 decisions. US6 depends on US1 routing. US7 to US10 depend on US3 grants and US6 policies.
- **Polish (Final Phase)**: Depends on the stories being built.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories.
- **US2 (P1)**: After Foundational. Uses US1 request creation.
- **US3 (P1)**: After Foundational. Uses US2 approval for end-to-end testing.
- **US4 (P2)**: After US2 (decision path and notifications).
- **US5 (P2)**: After US2 (approval path). Uses US6 policy for the on-call source reference.
- **US6 (P2)**: After US1 (routing). Its tests reuse US2 decisions.
- **US7 (P3)**: After US3 (membership grant and revert) and US6 (team policy).
- **US8 (P3)**: After US3 (sweep, revert).
- **US9 (P3)**: After US3 (grant revert) and US1 (cross-org request).
- **US10 (P3)**: After US6 (org default policy).

### Within Each User Story

- Tests are written first and must fail before their implementation.
- Models and store before services, services before handlers, backend before frontend (PR 2).
- The story is complete before moving to the next priority.

### Parallel Opportunities

- Setup: T001 then T002, T003 (sequential).
- Foundational VERIFY tasks T004 to T011 can run in parallel.
- Within the foundation: T017, T019, T021, T024, T028 can run in parallel with their implementation files; T022 and T023 are separate files.
- Each story's test tasks marked [P] can run in parallel.
- Oncall source files T079 to T083 are separate files and can run in parallel.
- Once Foundational is complete, US1 and US3 backend work can proceed in parallel by different developers.

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together:
Task: "Add API tests in pkg/api/accessrequest_test.go for item, team, eligibility and POST /requests (T029)"
Task: "Add service tests in pkg/services/accessrequest/service_test.go for item summary, eligibility and duration (T030)"
Task: "Add Jest + RTL tests in public/app/features/access-requests/RequestPage/RequestPage.test.tsx (T031)"

# Then the independent frontend components (PR 2, after the backend PR is merged):
Task: "Create public/app/features/access-requests/RequestPage/RequestPage.tsx (T038)"
Task: "Create public/app/features/access-requests/NotFoundOrRequest.tsx (T039)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (critical: blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: a blocked user sees the request page and submits a request
5. Demo if ready. Approval is not yet possible at this point.

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1: request page and submission (blocked user can ask)
3. US2 and US3: approval, grant, and automatic reversal. This is the P1 product increment, and the first increment that grants access.
4. US4 and US5: Slack and on-call (P2)
5. US6: owner policies (P2)
6. US7 to US10: team membership, extend and end, cross-org, org controls (P3)
7. Polish

### Release Order

- Backend PR 1: Phases 1, 2, and backend tasks in Phases 3 to 12 (toggle off by default, FR-049).
- Frontend PR 2: all `public/` tasks, after PR 1 merges.

---

## Notes

- [P] tasks = different files, no dependency on incomplete tasks
- [Story] label maps the task to its user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group. Do not push without human approval (`AGENTS.md`).
- Avoid vague tasks, same-file conflicts, and cross-story dependencies that break independence

### Decisions made during task generation (no reviewer was available)

1. **Tests included**: `AGENTS.md` requires tests for new functionality and plan.md defines the test strategy, so test tasks are included per story rather than omitted.
2. **VERIFY items as blocking tasks**: research.md says implementation must start with these checks. Each is a task (T004 to T011) that records its answer in `research.md`. Where the research marks a decision as product-facing (VERIFY-2 webhook clicks), the task records the decision rather than waiting for one.
3. **Team target stored as team ID**: `data-model.md` defines `AccessRequest.target_uid` as the team ID for `member`. The API accepts the team UID and resolves it (T034, T099), so the stored value and the canonical definition agree.
4. **Elevation has no separate story**: role elevation (`role_editor`, `role_admin`) is implemented in US3 because FR-017 and US3 scenario 4 define the basic-role grant. US10 only adds the org switch that disables it.
5. **Org controls use existing org preferences** (T117) rather than a new table, per the research R-11 preference. This avoids a second migration.
6. **Instance settings added in `conf/defaults.ini`** for the 8-hour default and 24-hour ceiling (T058) and the cross-org switch (T113). The exact key names are my choice and can be renamed in review.
7. **Frontend tasks are marked PR 2** and must not be merged before their backend endpoints.
8. **Format validation**: every task above uses the checklist format `- [ ] Txxx [P?] [USn?] Description` with a file path, except the Setup, Foundational, and Polish tasks, which have no story label by design. Story phases (3 to 12) carry a story label on every task.
