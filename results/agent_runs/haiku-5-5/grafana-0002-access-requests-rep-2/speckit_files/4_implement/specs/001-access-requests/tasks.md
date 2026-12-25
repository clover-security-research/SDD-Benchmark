# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not request TDD explicitly, but `AGENTS.md` requires tests for new functionality and plan R17 names the test types per story. Each story's test tasks are listed before its implementation tasks.

**Organization**: Tasks are grouped by user story (US1–US8 from spec.md, in priority order) so each story can be implemented, tested and demonstrated on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: Which user story the task belongs to (US1–US8). Setup, Foundational and Polish tasks have no story label.
- Paths are repository-relative. Entity and field citations use `data-model.md` §section `table.field`.

## Path Conventions

- Backend domain service: `pkg/services/accessrequests/` (new)
- Backend HTTP: `pkg/api/accessrequests*.go` (new)
- Migrations: `pkg/services/sqlstore/migrations/accessrequests/` (new)
- Frontend: `public/app/features/access-requests/` (new), plus existing folders named in plan.md Structure

## Delivery Split (plan R18)

Four PRs, in order. Each phase below is labeled with its PR where it differs:

1. **PR 1, backend foundation**: Phases 1–2, plus US1–US3 backend tasks (HTTP API behind the toggle)
2. **PR 2, backend integrations**: US4 and US5 backend tasks. The Slack signing-secret change in `pkg/services/ngalert/` (T081) is a separate PR within this series
3. **PR 3, frontend**: all `public/app/` and `packages/` tasks, plus Playwright
4. **PR 4, follow-ups**: US7 and US8

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Resolve the plan's open items and close the data-model gaps found while planning the tasks. No runtime code.

- [X] T001 Create the new directories named in plan.md Structure Decision (`pkg/services/accessrequests/oncall/`, `pkg/services/accessrequests/slack/`, `pkg/services/sqlstore/migrations/accessrequests/`, `public/app/features/access-requests/{api,pages,components,utils}/`). Each directory gets its first file in the task that creates it.
- [X] T002 [P] Add the `accessRequests` toggle to `pkg/services/featuremgmt/registry.go` with stage `PublicPreview` and expression `false`. Set the owner using the squad variable chosen for research R13 (open item 3), then record the choice in `specs/001-access-requests/research.md` R13. Run `make gen-feature-toggles` to regenerate `pkg/services/featuremgmt/toggles_gen.go` and `toggles_gen.json`.
- [X] T003 [P] Add the `[access_requests]` section to `conf/defaults.ini` with keys `enabled = false`, `max_grant_duration = 8h`, `sweep_interval = 60s`, `cross_org_enabled = true`, `oncall_cache_ttl = 30s`, per spec Assumptions "Defaults for configuration" and research R13.
- [X] T004 Read the `[access_requests]` section in `pkg/setting/` into an `AccessRequestsSettings` struct. Reject a `max_grant_duration` above the 24-hour hard ceiling (FR-016) and reject a non-positive `sweep_interval`. Depends on T003.
- [X] T005 [P] Resolve open item 1 (research R3): find the create and remove methods for a single user permission on a resource in `pkg/services/accesscontrol/resourcepermissions/`. Record the exact method names in `specs/001-access-requests/research.md` R3.
- [X] T006 [P] Resolve open item 2 (research R12): find which outbound URL restriction the alerting webhook notifier applies, under `pkg/services/ngalert/notifier/`. Record it in research R12. If on-call calls need an operator allowance for private addresses, add `allow_private_oncall_endpoints = false` to `conf/defaults.ini` under `[access_requests]`. This is a follow-up to T003.
- [X] T007 [P] Resolve open items 4 and 5 (research R9, R10): keep the plan's assumptions. An email link opens the request page and the decision needs a sign-in step. The `response_url` window and follow-up behavior are an assumption until product confirms them. Record both as assumptions in `specs/001-access-requests/research.md`.
- [X] T008 Close the data-model gaps in `specs/001-access-requests/data-model.md`:
  - §1 `access_request.justification`: set the cap to 500 characters, and change the broken "see §6" reference to §8.
  - §4 `access_approval_policy`: add `allow_permanent_membership` (bool, default false). FR-020 needs a per-team-policy switch for permanent membership, and no field carries it today.
  - §2 `access_request_decision`: note that the unique key is on `decider_user_id`, while research R5 names `approver_user_id`. Use `decider_user_id`, as in the data model.

**Checkpoint**: Open items recorded, data model complete.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, state machine, store, service skeleton, grant application, HTTP route group behind the toggle, and frontend base. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Schema

- [X] T009 Create migrations for `access_request` (`data-model.md` §1, including indexes `(org_id, state)`, `(org_id, requester_user_id, target_type, target_uid, level, state)`, and `(org_id, home_type, home_uid, state)`), `access_request_decision` (§2, unique `(request_id, decider_user_id)` where the decider is set), and `access_request_notification` (§6) in `pkg/services/sqlstore/migrations/accessrequests/`. Register them in `pkg/services/sqlstore/migrations/migrations.go`.
- [X] T010 Create migrations for `access_grant` (`data-model.md` §3: unique `request_id`, index `(state, ends_at)`), `access_approval_policy` (§4: unique `(org_id, home_type, home_uid)`, plus the `allow_permanent_membership` column from T008), and `access_oncall_source` (§5) in `pkg/services/sqlstore/migrations/accessrequests/`. Register them in `pkg/services/sqlstore/migrations/migrations.go`. Not parallel with T009 because both edit `migrations.go`.
- [X] T011 Update `pkg/services/sqlstore/migrations/migration_ids_golden_test.go` for the new migration IDs if the golden file requires it, and run `pkg/services/sqlstore/migrations/migrations_test.go`.

### Model, state machine and store

- [X] T012 [P] Create `pkg/services/accessrequests/model.go` with the enums for `access_request.kind`, `target_type`, `level`, `home_type`, `state`, decision `outcome` and `channel`, grant `state` and `revert_reason`, and notification `kind`. Add the state machine from `data-model.md` §7 as `CanTransition(from, to)`, and `ValidLevels(kind, targetType)` from `data-model.md` §8 (`Query` only for data sources, FR-001). Add `model_test.go` with `TestAccessRequestStateMachine` and `TestAccessRequestValidLevels`, covering refusal from terminal states (FR-012).
- [X] T013 Create `pkg/services/accessrequests/store.go`: a `Store` interface and its sqlstore implementation. Cover request insert, get and list (org-scoped, every query carries `org_id`), a conditional state update `UPDATE ... WHERE id = ? AND state = 'pending'` (research R5, `access_request.state`), decision insert (`access_request_decision.outcome`, `channel`, `decider_user_id`), grant CRUD (`access_grant.request_id` unique), policy get and upsert, on-call source CRUD, and notification records (`access_request_notification.kind`).
- [X] T014 Create `pkg/services/accessrequests/store_test.go` with `TestIntegrationStore*`, run across SQLite, MySQL and Postgres. Cover: the first conditional update wins and the second updates zero rows; the decision unique key refuses a second decision from the same approver; one grant per request; every query is org-scoped.

### Policy, routing and grants

- [X] T015 Create `pkg/services/accessrequests/policy.go` with effective-policy resolution (FR-024, `data-model.md` §4 inheritance): walk the folder's ancestors through the folder service, take the first `access_approval_policy` found for `access_approval_policy.home_type` and `access_approval_policy.home_uid`, fall back to the org default row, then to the built-in default (approvers are the home's admins, all kinds allowed). Add `policy_test.go` with a subfolder-inherits-parent case.
- [X] T016 Create `pkg/services/accessrequests/routing.go`: home derivation from the target (research R7; `access_request.home_type` and `access_request.home_uid`) and approver resolution (research R6). Resolution takes explicit users and teams from `access_approval_policy.approver_user_ids` and `access_approval_policy.approver_team_ids`, expands team members, drops deleted teams, falls back to Admin holders of the home, falls back to org admins for the org home, removes the requester (FR-009), and returns no eligible approver when none is left. Add `routing_test.go`.
- [X] T017 Create `pkg/services/accessrequests/grants.go` with the apply and revert of dashboard, folder and data source permissions through the resource-permission service (research R3; method names from T005). Before any change, write the `access_grant.changes` JSON with `created` flags. Revert removes only items recorded as created (FR-017). Add `grants_test.go` covering: a pre-existing permission is left alone, revert is idempotent per item, and access given by another route survives. Team and org changes are added in US3, US7 and US8.

### Service skeleton, metrics, wiring

- [X] T018 Create `pkg/services/accessrequests/service.go` with `ProvideService` taking its dependencies: store, routing, grants, policy, the folder, team, org, users and notification services, and the `accessrequests` logger (`pkg/infra/log`, research R16). It holds the lifecycle skeleton only, with no business logic yet.
- [X] T019 [P] Create `pkg/services/accessrequests/metrics.go` with the `grafana_access_requests_` metrics from research R15: `requests_total{kind,outcome}`, `decisions_total{channel}`, `grants_active`, `grants_reverted_total{reason}`, `oncall_lookups_total{provider,outcome}`, `sweep_duration_seconds`. Register each once in the constructor. Labels are bounded enums only (`contribute/backend/instrumentation.md`). Add a test that a second construction does not panic on duplicate registration.
- [X] T020 Register `accessrequests.ProvideService` in `pkg/server/wire.go` and run `make gen-go` to regenerate `pkg/server/wire_gen.go`. Depends on T018.
- [X] T021 Create `pkg/api/accessrequests.go` with the route group `/api/access-requests`, registered in `pkg/api/api.go`. Gate it on the `accessRequests` toggle and `[access_requests] enabled` (FR-043): routes return 404 when either is off. Routes are added by the story phases. Depends on T018.
- [X] T022 [P] Create `pkg/api/accessrequests_test.go` with `TestAccessRequestsRoutesDisabled`, confirming every route returns 404 when the toggle is off.

### Frontend base

- [X] T023 [P] Create the RTK Query slice in `public/app/features/access-requests/api/index.ts` (`createApi` with the base URL `/api/access-requests`). Add the feature-check helper `public/app/features/access-requests/utils/featureEnabled.ts`, which reads `config.featureToggles.accessRequests` (research R8). Story tasks add endpoints.

**Checkpoint**: Foundation ready. Story phases can begin. Phases 3 and 4 both need the grant path, so start them after T017 and T018.

---

## Phase 3: User Story 1 - Request access from the page I cannot open (Priority: P1) 🎯 MVP

**Goal**: A signed-in user who opens a link to a dashboard, folder or data source they cannot see gets a request page, and submits a request that records the approvers asked.

**Independent Test**: As a user with no access to a folder, open a dashboard link in it. The request page appears instead of a not-found error. Submit a request. The page shows the pending request and the approvers asked.

### Tests for User Story 1

- [X] T024 [P] [US1] In `pkg/services/accessrequests/service_test.go`, add `TestAccessRequestCreateValidation`: a duration above the policy maximum is refused with a message naming the maximum (`access_request.requested_duration_seconds`, data-model §8 FR-016); a level invalid for the target type is refused (`access_request.level`); a Server Admin role target is refused (FR-044, `access_request.kind`); a justification over 500 characters is refused (`access_request.justification`).
- [X] T025 [P] [US1] In `pkg/services/accessrequests/service_test.go`, add `TestAccessRequestDuplicateOpen`: a second open request for the same requester, target and level is refused with a message containing the first request's uid (`access_request.state`, data-model §1 index).
- [X] T026 [P] [US1] In `pkg/api/accessrequests_test.go`, add handler tests for `GET /api/access-requests/preview` (200 for a user with no access; 404 for a missing target), and for `POST /api/access-requests` (201 with `approvers` and `notified_at`; 422 with the message body).
- [X] T027 [P] [US1] Create `public/app/features/access-requests/pages/RequestPage.test.tsx` covering: the card shows the target; View/Edit/Admin for a dashboard and Query/Edit/Admin for a data source; the duration selector is capped at `max_duration_seconds`; the justification renders as text; submit shows the pending state with the approvers and channels.
- [X] T028 [P] [US1] Add a test that the request page replaces the not-found and permission error in `public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.test.tsx` (or the existing test file for that state manager if one exists). Confirm the page renders with the toggle on and the error stays unchanged with it off.

### Implementation for User Story 1

- [X] T029 [US1] In `pkg/services/accessrequests/service.go`, implement `CreateRequest` for `resource_access`. Validate `access_request.kind`, `access_request.target_type`, `access_request.level` (data-model §8 level rule), `access_request.requested_duration_seconds` (must be at most the policy maximum and the instance maximum), `access_request.justification` (500-character cap from T008). Reject a missing target. Check the duplicate open request. Derive `access_request.home_type` and `access_request.home_uid` (research R7), and reject an explicit home that does not match the target. Store `resource_snapshot` and `approvers_notified` (FR-039).
- [X] T030 [P] [US1] Create `pkg/services/accessrequests/snapshot.go` to build `resource_snapshot` for dashboard, folder and data source targets (title, folder path, description, tags, folder's dashboard titles, data source type, URL, database and user, Admin holders with name, login and email), per FR-039. Never include secrets.
- [X] T031 [US1] In `pkg/services/accessrequests/service.go`, implement `GetPreview` for any signed-in user (FR-040): the card, `allowed_kinds`, `allowed_levels`, `default_duration_seconds`, `max_duration_seconds`, the resolved approvers with channels, and `role_elevation_offered`.
- [X] T032 [US1] In `pkg/api/accessrequests.go`, add `GET /api/access-requests/preview` and `POST /api/access-requests` per `contracts/http-api.md`. Map refusals to 422 with the message, and a missing target to 404.
- [X] T033 [P] [US1] Create `public/app/features/access-requests/components/RequestCard.tsx`, the shared card component for preview and decided views (FR-039). Render all user text as text, never as markup.
- [X] T034 [US1] Create `public/app/features/access-requests/pages/RequestPage.tsx`. It shows the preview card, the level choice for the target type, a duration selector capped at the policy maximum with the default preselected, and a justification field. Submit through an RTK Query mutation. Depends on T033.
- [X] T035 [US1] In `RequestPage.tsx`, show the post-submit state: the request is pending, the approvers asked, and the channels they are reached through (acceptance scenario 2). Depends on T034.
- [X] T036 [US1] Edit `public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.ts` so the "Dashboard not found" and permission error paths (around lines 355, 729 and 1258) render the request page when the toggle is on (FR-003).
- [ ] T037 [US1] Render the request page from the folder not-found or permission path in `public/app/features/browse-dashboards/` and from the data source not-found or permission path in `public/app/features/datasources/` (acceptance scenario 5).
  - Partial: the data source path and the folder subpages (alerting, variables) are done. The main folder browse list (`BrowseDashboardsPage`) has no request-page path yet.
- [X] T038 [US1] Register the `/access-requests/new` route in `public/app/routes/` and point it at `RequestPage.tsx`, behind the feature check.
- [X] T039 [US1] Add versioned selectors for the request page to `packages/grafana-e2e-selectors/src/` with the `add-e2e-selectors` skill, and wire `data-testid` into `RequestPage.tsx` and `RequestCard.tsx`.
- [X] T040 [P] [US1] Create `e2e-playwright/access-requests/request-access.spec.ts`: a requester with no folder access opens the dashboard link, sees the request page, submits, and sees the pending state with approvers (SC-004).

**Checkpoint**: User Story 1 is testable on its own.

---

## Phase 4: User Story 2 - Owners decide the request (Priority: P1)

**Goal**: Approvers decide in Grafana through an inbox and the request card. Requesters cannot decide their own requests. Two-approval quorum, notifications, cancel, and the no-eligible-approver case.

**Independent Test**: A folder with one Admin (user A) and a requester (B). B requests View on a dashboard in it. A sees the request and B cannot approve it. A approves and B gains access. A second request is denied, and B is notified and gains nothing.

### Tests for User Story 2

- [X] T041 [P] [US2] In `pkg/services/accessrequests/service_test.go`, add `TestAccessRequestDecide`: the requester is refused (FR-009); with two required approvals the first approval leaves the request pending and the second, different approver approves it; the same approver twice is refused (`access_request_decision.decider_user_id` unique); any denial denies immediately (FR-011); a decision on a decided request is refused with "already decided" and changes nothing (FR-012, `access_request.state`); two concurrent decisions leave only the first recorded.
- [X] T042 [P] [US2] In `pkg/services/accessrequests/routing_test.go`, add cases for: an approver removed from the folder is dropped and the request re-routes to the rest or to org admins; a deleted team is ignored; no eligible approver leaves the request pending and raises `no_eligible_approver` for org admins (spec edge cases).
- [X] T043 [P] [US2] In `pkg/api/accessrequests_test.go`, add handler tests for `POST /api/access-requests/{uid}/decisions` (200 with `state`; 409 "already decided"; 403 for the requester) and `GET /api/access-requests/{uid}` (404 for a user who is neither requester nor approver nor org admin, per the contract).
- [X] T044 [P] [US2] Create `public/app/features/access-requests/pages/InboxPage.test.tsx` and `public/app/features/access-requests/components/DecisionControls.test.tsx`. Cover: the inbox lists pending requests for the approver; Approve and Deny are hidden for the requester (`can_decide` false); a 409 shows "already decided".
- [X] T045 [P] [US2] Create `e2e-playwright/access-requests/approve.spec.ts`: the owner sees the inbox entry, the requester cannot approve, the owner approves, the requester's request shows *Approved*, and the requester is notified (User Story 1 scenario 3, User Story 2 scenarios 1–3).

### Implementation for User Story 2

- [X] T046 [US2] In `pkg/services/accessrequests/service.go`, implement `Decide`. Resolve approvers at decision time through `routing.go` (re-routing per edge case). Refuse the requester (FR-009) and non-approvers (403). Record `access_request_decision` with `access_request_decision.outcome`, `access_request_decision.channel` and `access_request_decision.decider_user_id` (FR-013). Apply the quorum rule (FR-011). Use the conditional state update from T013 so the first decision wins (research R5). On approval, call the grant path in T066. On denial, move to `denied` and notify the requester.
- [X] T047 [US2] In `pkg/services/accessrequests/service.go`, implement `CancelRequest` for the requester, and cancellation when the target is deleted or moved while pending (`access_request.state`, data-model §7). No grant is applied on cancel.
- [X] T048 [US2] In `pkg/api/accessrequests.go`, add `GET /api/access-requests/{uid}` (card, timeline, `can_decide`; 404 for users who may not see it), `POST /api/access-requests/{uid}/decisions` (`web` or `email` channel only, per the contract), and `POST /api/access-requests/{uid}/cancel`.
- [X] T049 [US2] Create `pkg/services/accessrequests/notify.go` for in-app notification records (research R11, `access_request_notification.kind`: `request_arrived`, `request_decided`, `no_eligible_approver`). Add `GET /api/access-requests/notifications` and `POST /api/access-requests/notifications/{id}/read` in `pkg/api/accessrequests.go`.
- [X] T050 [US2] In `pkg/services/notifications/` (research R10), add email templates for request arrived (to approvers), and request decided (to the requester). Each carries a link to the request page with no decision capability.
- [X] T051 [US2] Send `request_arrived` in-app and email notifications to resolved approvers when a request is created (FR-014). Hook this into `CreateRequest` in T029. Skip the requester (FR-009). Depends on T049 and T050.
- [X] T052 [US2] Implement the org admin fallback and the `no eligible approver` flag: a pending request with no eligible approver is listed under `role=org_admin` and notified to org admins once (spec edge case).
- [X] T053 [US2] In `pkg/api/accessrequests.go`, add `GET /api/access-requests?role=requester|approver|org_admin&state=...` for the inbox, per the contract.
- [X] T054 [US2] In `public/app/features/access-requests/api/index.ts`, add RTK Query endpoints for list, get, decide, cancel and notifications.
- [X] T055 [US2] Create `public/app/features/access-requests/pages/InboxPage.tsx` and register `/access-requests` in `public/app/routes/` behind the feature check. Depends on T054.
- [X] T056 [US2] Create `public/app/features/access-requests/pages/RequestCardPage.tsx` for `/access-requests/:id`, showing the card (current Admin holders, justification, requested window, approvers and where notified) and the decision timeline (FR-041). Create `public/app/features/access-requests/components/DecisionControls.tsx` with Approve and Deny, shown when `can_decide` is true.
- [X] T057 [US2] Add an "Access requests" entry with an unread-count badge to the navigation config (locate the nav-tree builder under `public/app/core/`), reading the notifications endpoint.
- [X] T058 [US2] Add `data-testid` selectors for the inbox and decision controls through `add-e2e-selectors` in `packages/grafana-e2e-selectors/src/`.

**Checkpoint**: User Stories 1 and 2 work together. Approval grants access once US3 grants are in.

---

## Phase 5: User Story 3 - Time-boxed access that ends on its own (Priority: P1)

**Goal**: Every approved grant has an end time. The sweeper reverts exactly what the grant added and restores the prior org role. Early revoke and extension are supported.

**Independent Test**: Approve a 15-minute Editor grant. The user can edit during the window and loses the grant at the end or on early revoke. Access given by another route during the window survives.

### Tests for User Story 3

- [X] T059 [P] [US3] In `pkg/services/accessrequests/grants_test.go`, add cases for the org role: the grant records `previous_role` before applying; revert restores it only when the current role still equals `applied_role`, so an Admin granted by someone else during the window is not lowered (spec edge case, `access_grant.changes`).
- [X] T060 [P] [US3] Create `pkg/services/accessrequests/sweeper_test.go` with `testing/synctest` (no sleeps). Cover: a grant is reverted within one minute of `ends_at` (SC-002, `access_grant.state`); overdue grants are reverted on the first run after restart (spec edge case); two sweepers do not double-revert, because the conditional update on `access_grant.state` wins once; a partial revert failure leaves the grant for the next run.
- [X] T061 [P] [US3] In `pkg/services/accessrequests/service_test.go`, add `TestAccessRequestGrantWindow`: the window is the requested duration capped at the instance maximum (`access_grant.ends_at - starts_at`, FR-016); `RevokeGrant` moves the grant to `revoked` and the request to `revoked` (FR-023), and refuses with 409 when no active grant exists; an approved extension moves the existing grant's end time and creates no second grant (FR-021, `access_request.parent_grant_id`).
- [X] T062 [P] [US3] In `pkg/services/accessrequests/sweeper_test.go`, add a reminder test: 15 minutes before `ends_at` the `grant_expiring` notification is sent once and `access_grant.reminder_sent_at` is set (FR-022).
- [X] T063 [P] [US3] Create `public/app/features/access-requests/components/DecisionControls.test.tsx` cases for Revoke and Extend (`can_revoke`, `can_extend`), and for the *Expired* and *Revoked* states on the card.
- [X] T064 [P] [US3] Create `e2e-playwright/access-requests/time-boxed.spec.ts`: approve a grant, confirm edit access, revoke early as the owner, confirm the access is removed and the request shows *Revoked*. Use a shortened `sweep_interval` for the expiry path (SC-002).

### Implementation for User Story 3

- [X] T065 [US3] In `pkg/services/accessrequests/grants.go`, add the org role grant: `UpdateOrgUser` through the org service, recording `previous_role` and `applied_role` in `access_grant.changes.org_role` before applying (research R3). Revert follows T059.
- [X] T066 [US3] In `pkg/services/accessrequests/grants.go`, add `ApplyGrant`: window `starts_at` to `ends_at` as the approved duration capped at the instance maximum (FR-016, `access_grant.starts_at`, `ends_at`), `state = active`, `changes` written before application. `Decide` in T046 calls this on approval.
- [X] T067 [US3] Create `pkg/services/accessrequests/sweeper.go`: a background service in the style of `pkg/services/grpcserver/service.go`, running every `sweep_interval`. Select `access_grant` rows where `state = active` and `ends_at` has passed. Move each to `ended` or `revoked` with a conditional update, then revert (`revert_reason`, `reverted_at`). Retry remaining items on the next run after a partial failure. Register the sweeper in `pkg/server/wire.go` and run `make gen-go`.
- [X] T068 [US3] In the sweeper, move the request to `expired` after a grant reverts (`access_request.state`, data-model §7). Update `grants_active` and `grants_reverted_total{reason}` and record `sweep_duration_seconds` (R15, `metrics.go`).
- [X] T069 [US3] In `pkg/api/accessrequests.go`, add `POST /api/access-requests/{uid}/revoke` for approvers and org admins (FR-023), returning 409 with no active grant.
- [X] T070 [US3] In `pkg/api/accessrequests.go` and `pkg/services/accessrequests/service.go`, add `POST /api/access-requests/{uid}/extend`. It opens a new request with `parent_request_uid` set, which sets `access_request.parent_grant_id`, and it goes through approval again (FR-021).
- [X] T071 [US3] In the sweeper, send the `grant_expiring` reminder 15 minutes before `ends_at` with an Extend link, and set `access_grant.reminder_sent_at` so it is sent once (FR-022).
- [X] T072 [US3] Send requester notifications for `grant_ended` and `grant_revoked` (in-app and email), from `pkg/services/accessrequests/notify.go` and templates in `pkg/services/notifications/` (FR-014, FR-018).
- [X] T073 [US3] In `DecisionControls.tsx` and `RequestCardPage.tsx`, show Revoke and Extend (`can_revoke`, `can_extend`), the grant window, and the *Expired* and *Revoked* states (FR-018, FR-021, FR-023).

**Checkpoint**: User Stories 1–3 deliver the core loop, with time-boxed grants.

---

## Phase 6: User Story 4 - Approve from Slack or email (Priority: P2)

**Goal**: A Slack contact point on the policy gets a request card with Approve and Deny buttons. Clicks are recorded as the matching Grafana user. Email links open the request page and record channel `email`.

**Independent Test**: With an existing Slack contact point on a folder policy, submit a request and click Approve as an approver. The message updates, the requester is notified, and access is granted. A click from an unmatched email records nothing.

### Tests for User Story 4

- [X] T074 [P] [US4] Create `pkg/services/accessrequests/slack/verify_test.go`: a valid signature is accepted; an invalid signature is refused; a timestamp more than 5 minutes off is refused (contract *Verification* 1); an unsigned contact point accepts a click only when the uid and channel match the posted message, and refuses otherwise (FR-031).
- [X] T075 [P] [US4] Create `pkg/services/accessrequests/slack/card_test.go`: the Block Kit card has `access_request_approve` and `access_request_deny` action IDs with the request uid as `value`; the justification is escaped; a second post for the same request is not sent (FR-029, `access_approval_policy.slack_contact_point_uid`).
- [X] T076 [P] [US4] Create `pkg/api/accessrequests_slack_test.go`: a click from a matched Slack user records channel `slack` (FR-030); an unmatched email records nothing and gets an ephemeral reply; a click from the requester changes nothing (FR-009); a click on a decided request changes nothing; the response is sent within the 3-second window and the message update is asynchronous.
- [X] T077 [P] [US4] In `pkg/services/accessrequests/service_test.go`, add a case that `channel = email` is accepted only from the email-link path, and that a decision from email does not record `slack` or `oncall` (`access_request_decision.channel`, contract).

### Implementation for User Story 4

- [ ] T078 [US4] Add an optional encrypted `signingSecret` to the Slack integration in `pkg/services/ngalert/api/tooling/definitions/contact_points.go`. This is a separate PR, because it changes alerting configuration and is reviewed under the alerting rules (plan Delivery 2, research R9 gap).
  - Blocked: the pinned `grafana/alerting` Slack v1 schema has no signing-secret field, and only `token` and `url` are marked secure. Adding it here would store the secret unencrypted, so it needs a module bump first. Until then, Slack clicks use the unsigned check (uid and channel match, FR-031).
- [X] T079 [US4] Create `pkg/services/accessrequests/slack/card.go`: builds the Block Kit request card with Approve and Deny buttons, escapes the requester name and justification, and posts through the existing Slack contact point path used by alerting. Posts once per request (FR-029). Called from `CreateRequest` when `access_approval_policy.slack_contact_point_uid` is set. Depends on T075.
- [X] T080 [US4] Create `pkg/services/accessrequests/slack/verify.go`: HMAC-SHA256 over `v0:{timestamp}:{body}` with the constant-time comparison and the 5-minute window (FR-031). Depends on T074.
- [X] T081 [US4] Create `pkg/api/accessrequests_slack.go` with `POST /api/access-requests/slack/interactions`. Verify the signature for signed contact points, or the uid and channel match for unsigned ones (FR-031). Parse the payload only after verification. Respond within 3 seconds. Depends on T080.
- [X] T082 [US4] In `pkg/api/accessrequests_slack.go`, map the Slack `user.email` to a Grafana user (FR-030). Record the decision through `Decide` with channel `slack`. If no user matches, record nothing and send an ephemeral reply. Depends on T081.
- [X] T083 [US4] Update the Slack message asynchronously through `response_url` with `replace_original: true`, showing "Approved by <name> · <elapsed time>" or "Denied by ...", and remove the buttons (FR-032). If `response_url` has expired, post a follow-up to the channel. Depends on T082.
- [X] T084 [US4] After a web or email decision, post a follow-up to the Slack channel with the outcome (FR-032, contract *Message update*). Store the posted channel and message timestamp for the unsigned check (T081).
- [X] T085 [US4] In `public/app/features/access-requests/pages/RequestCardPage.tsx`, read the email-link context (for example `?via=email`) and send `channel: email` with the decision (acceptance scenario 6). Keep the decision behind the sign-in step (research R10).

**Checkpoint**: Slack and email decisions work alongside the web flow.

---

## Phase 7: User Story 5 - On-call responder gets access immediately (Priority: P2)

**Goal**: A policy's on-call source approves an on-call requester at once, recorded as "On-call schedule". Failures fall back to normal approvers and never approve.

**Independent Test**: A folder policy with a custom on-call endpoint listing the requester. The request is approved within a minute with no approver action, recorded as the on-call schedule. Removing the requester from the response leaves the request pending.

### Tests for User Story 5

- [X] T086 [P] [US5] Create `pkg/services/accessrequests/oncall/provider_test.go` with `testing/synctest`: the answer is cached per policy for 30 seconds (FR-036, `access_oncall_source`); a lookup times out at 5 seconds; any failure resolves to "not on call" and never approves (FR-035).
- [X] T087 [P] [US5] Create `pkg/services/accessrequests/oncall/http_test.go` with recorded responses: `email_path` selects emails; matching is case-insensitive; malformed JSON, a path matching nothing, and non-string values resolve to not on call (`access_oncall_source.email_path`); a redirect to another host is not followed.
- [X] T088 [P] [US5] Create `pkg/services/accessrequests/oncall/irm_test.go`, `pagerduty_test.go` and `opsgenie_test.go` with recorded responses. Cover each parser and the empty-list case, and the Opsgenie region (`access_oncall_source.endpoint` is `us` or `eu`).
- [X] T089 [P] [US5] In `pkg/services/accessrequests/service_test.go`, add `TestAccessRequestOnCall`: an on-call requester is approved at once with `decider_label = "On-call schedule"`, `channel = oncall` and no `decider_user_id` (FR-033); a requester not on call stays pending; a failed lookup keeps the request pending and increments `oncall_lookups_total{outcome="error"}` (acceptance scenario 3).
- [X] T090 [P] [US5] In `pkg/api/accessrequests_test.go`, add handler tests for `POST /api/access-requests/policies/oncall/test`: it returns status, body and emails; secret header values are masked in the body; it is refused for users who cannot edit the policy (FR-037).
- [X] T091 [P] [US5] Create `public/app/features/access-requests/components/OnCallSourceFields.test.tsx`: Test source shows the status and body; secret header values are never shown.

### Implementation for User Story 5

- [X] T092 [US5] Create `pkg/services/accessrequests/oncall/provider.go`: the `Provider` interface, the per-policy 30-second cache (FR-036, `oncall_cache_ttl`), the 5-second timeout, and the `ok`, `error`, `malformed` and `empty` outcomes (research R12, R15). Failures resolve to not on call (FR-035).
- [X] T093 [P] [US5] Create `pkg/services/accessrequests/oncall/irm.go`: the IRM schedule provider, its token read from the secrets service.
- [X] T094 [P] [US5] Create `pkg/services/accessrequests/oncall/pagerduty.go`: `GET /oncalls?schedule_ids[]={id}` with the token in `Authorization`, emails from `user.email`.
- [X] T095 [P] [US5] Create `pkg/services/accessrequests/oncall/opsgenie.go`: the region endpoint for `us` or `eu` (`access_oncall_source.endpoint`), the key in `Authorization: GenieKey`.
- [X] T096 [US5] Create `pkg/services/accessrequests/oncall/http.go`: a custom HTTPS endpoint (`access_oncall_source.endpoint`) with configured headers and `email_path` as a JSON path (validated on save). Follow no redirect to another host. Apply the URL restriction chosen in T006.
- [X] T097 [US5] Store on-call credentials and header values in `access_oncall_source.secrets_encrypted` through `pkg/services/secrets` (FR-038). The API returns `"set"` for a stored value and never the value. Never log them.
- [X] T098 [US5] In `CreateRequest` in `pkg/services/accessrequests/service.go`, when `access_approval_policy.oncall_source_id` is set, check the requester. If on call, approve at once and grant (FR-033). Otherwise, or on failure, use normal routing (FR-035). Depends on T092.
- [X] T099 [US5] In `pkg/api/accessrequests.go`, add `POST /api/access-requests/policies/oncall/test` (FR-037): run the provider, mask secret values, truncate the body to a fixed maximum, and record no decision.
- [X] T100 [US5] Create `public/app/features/access-requests/components/OnCallSourceFields.tsx` with the source type, endpoint, `email_path` and headers (write-only), and a Test source button showing status and body. Used by PolicyForm in T110.

**Checkpoint**: On-call approval works alongside the normal flow.

---

## Phase 8: User Story 6 - Policies that owners manage (Priority: P2)

**Goal**: Folder, team and data source admins, and org admins, set an approval policy in a tab beside Permissions. The org has a default policy and org-level settings.

**Independent Test**: As a folder admin, set a policy requiring two approvals and a 2-hour maximum. A subfolder inherits it. A 4-hour request is refused. A subfolder policy overrides the parent.

### Tests for User Story 6

- [X] T101 [P] [US6] Create `pkg/services/accessrequests/policy_test.go` cases: `required_approvals` is 1 or 2 only; `default_duration_seconds` must not exceed `max_duration_seconds`; `max_duration_seconds` is capped at the instance maximum with `capped: true` (FR-028, scenario 4); `allowed_kinds` is a subset of the three kinds; `email_path` is a valid JSON path; an `http` endpoint must be `https` unless allowed (`access_oncall_source.endpoint`, data-model §8).
- [X] T102 [P] [US6] In `pkg/services/accessrequests/service_test.go`, add `TestAccessRequestPolicyKinds`: a request of a kind not in `access_approval_policy.allowed_kinds` is refused and the message names the allowed kinds (FR-027, scenario 5). Add a subfolder-inherits-parent and subfolder-overrides-parent case (scenario 2).
- [X] T103 [P] [US6] In `pkg/api/accessrequests_test.go`, add handler tests for `GET` and `PUT /api/access-requests/policies`: a folder Admin may save; a View-only user gets 403; an org admin may save; `GET` returns `inherited_from` (FR-026, scenario 3).
- [X] T104 [P] [US6] Create `public/app/features/access-requests/components/PolicyForm.test.tsx`: read-only for users without edit rights; saving two required approvals sends `required_approvals: 2`.
- [X] T105 [P] [US6] Create `e2e-playwright/access-requests/policy.spec.ts`: a folder admin sets a two-approval policy, a subfolder inherits it, and a subfolder policy overrides it (User Story 6 independent test).

### Implementation for User Story 6

- [X] T106 [US6] In `pkg/services/accessrequests/policy.go`, implement save with the validation rules from T101, `access_approval_policy.required_approvals`, `default_duration_seconds`, `max_duration_seconds` (capped at the instance maximum), `allowed_kinds`, and `slack_contact_point_uid`. Log each change (FR-041).
- [X] T107 [US6] In `pkg/services/accessrequests/service.go`, enforce `access_approval_policy.allowed_kinds` in `CreateRequest` (FR-027), refusing a disallowed kind and naming the allowed kinds.
- [X] T108 [US6] In `pkg/api/accessrequests.go`, add `GET` and `PUT /api/access-requests/policies?home_type=...&home_uid=...` (FR-026): editable by Admins of the home and org admins only. Viewers get a read-only response.
- [X] T109 [US6] In `pkg/api/accessrequests.go`, add `GET` and `PUT /api/access-requests/settings` for org admins (FR-042): `enabled`, `role_elevation_enabled`, and the org default policy stored as `access_approval_policy` with `home_type = org`.
- [X] T110 [US6] Create `public/app/features/access-requests/components/PolicyForm.tsx` with approvers (users and teams), required approvals (1 or 2), default and maximum duration, allowed kinds, the Slack contact point, and the `OnCallSourceFields` from T100.
- [X] T111 [US6] Add the *Access requests* policy tab beside *Permissions* for folders in `public/app/features/browse-dashboards/` (PolicyForm, read-only for View-only users).
- [X] T112 [P] [US6] Add the policy tab beside *Permissions* for data sources in `public/app/features/datasources/`.
- [X] T113 [P] [US6] Add the policy tab for teams in `public/app/features/teams/`, including the `allow_permanent_membership` switch from T008.
- [X] T114 [US6] Create `public/app/features/access-requests/pages/OrgSettingsPage.tsx` for org admins: enable toggle, role elevation toggle, and the org default policy. Register its route behind the feature check.
- [X] T115 [US6] Add `data-testid` selectors for the policy tab and the settings page through `add-e2e-selectors`.

**Checkpoint**: Policies drive routing, limits and on-call behavior.

---

## Phase 9: User Story 7 - Request team membership and role elevation (Priority: P3)

**Goal**: A user can request team membership (time-boxed or permanent as the team's policy allows), and a Viewer or None user can request Editor or Admin. Elevation from a dashboard is routed to its folder's approvers; from elsewhere, to org admins.

**Independent Test**: From a team page, request a time-boxed membership. The team admin approves, and the user is removed at the end. From a dashboard in Payments, request Editor. The Payments folder admins are asked, not all org admins. Disable elevation and the option disappears.

### Tests for User Story 7

- [X] T116 [P] [US7] In `pkg/services/accessrequests/service_test.go`, add `TestAccessRequestTeamMembership`: a time-boxed membership is removed at the end, and a membership held before the request is kept (acceptance scenario 1, `access_grant.changes.team_memberships.created`); a team whose policy allows permanent membership gives a grant with no end (scenario 2, `allow_permanent_membership`, FR-020).
- [X] T117 [P] [US7] In `pkg/services/accessrequests/service_test.go`, add `TestAccessRequestRoleElevation`: a request from a dashboard routes to the folder's approvers (scenario 3, FR-005); from the home page, to org admins (scenario 4); a Server Admin role is refused (FR-044); with `role_elevation_enabled` off, the request is refused and the option is hidden (scenario 5).
- [X] T118 [P] [US7] Create `public/app/features/access-requests/pages/RequestPage.elevation.test.tsx`: the elevation option is hidden when `role_elevation_offered` is false; the team page membership request button is shown for a team with a policy.

### Implementation for User Story 7

- [X] T119 [US7] In `pkg/services/accessrequests/grants.go`, add team membership apply and revert through the team service. Record `team_memberships` with `created` and `permanent_before` in `access_grant.changes` (data-model §3). Revert removes only what the grant added.
- [X] T120 [US7] In `pkg/services/accessrequests/service.go`, add `team_membership` request creation: `home_type = team`, membership permanent only when `allow_permanent_membership` is set on the team policy (FR-020), otherwise time-boxed.
- [X] T121 [US7] In `pkg/services/accessrequests/service.go`, add `role_elevation` request creation: `level` is `Editor` or `Admin` (data-model §1 `access_request.level`); `home_type` is the dashboard's folder when requested from a dashboard, otherwise the org (FR-005, research R7); refuse the Server Admin role (FR-044); refuse when `role_elevation_enabled` is off (FR-042).
- [X] T122 [US7] Add the team membership request on the team page in `public/app/features/teams/` (acceptance: "request membership").
- [X] T123 [US7] In `RequestPage.tsx`, offer role elevation only when `role_elevation_offered` is true, and allow Editor or Admin for a Viewer or None user.

**Checkpoint**: Team and role requests work through the same loop. Follow-up PR 4.

---

## Phase 10: User Story 8 - Cross-org requests (Priority: P3)

**Goal**: A link to a resource in another org opens the request page for that org. Approval adds the requester to that org with the None role plus the requested access. An operator can turn this off.

**Independent Test**: Two orgs on one instance. Open a dashboard link from org 2 while signed in to org 1. The request page for org 2 appears. Approve as an org 2 approver and the user can open the dashboard in org 2. With the setting off, no request is created.

### Tests for User Story 8

- [X] T124 [P] [US8] In `pkg/services/accessrequests/service_test.go`, add `TestAccessRequestCrossOrg`: the request is created in the owning org (`access_request.target_org_id` differs from `org_id`); with `cross_org_enabled` off it is refused and no request is created (scenario 3); approval adds the None role plus access (scenario 2); revert removes the org membership only when the grant created it (scenario 4, `access_grant.changes.org_membership.created`).
- [X] T125 [P] [US8] In `pkg/api/accessrequests_test.go`, add a handler test for `GET /api/access-requests/preview` with `target_org_id`: `cross_org` is true when allowed, and the request is refused with the setting off.

### Implementation for User Story 8

- [X] T126 [US8] In `pkg/services/accessrequests/service.go` and `pkg/api/accessrequests.go`, accept `target_org_id` in preview and create. Resolve the target in the owning org, refuse when `[access_requests] cross_org_enabled` is off (FR-004), and record `access_request.target_org_id` (data-model §1).
- [X] T127 [US8] In `pkg/services/accessrequests/grants.go`, add org membership apply through the org service (`AddOrgUser` with the None role plus the requested access), recording `org_membership.created` in `access_grant.changes`. Revert removes the membership only when `created` is true.
- [X] T128 [US8] In `RequestPage.tsx`, show the owning org name for a cross-org target and open its request page.
- [X] T129 [P] [US8] Create `e2e-playwright/access-requests/cross-org.spec.ts`: two orgs, request from org 1 for an org 2 dashboard, approve in org 2, open the dashboard. Repeat with the setting off.

**Checkpoint**: All stories are implemented.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, security, metrics, full test matrix, and quickstart validation.

- [X] T130 [P] Add user and admin documentation under `docs/sources/` following `docs/AGENTS.md`: the request page, inbox, policies, on-call sources, and the `[access_requests]` settings.
- [X] T131 Security review: confirm all user text (justification, Slack names, snapshot fields) renders as text or is escaped (XSS, `AGENTS.md`); queries are parameterised; no secret value (signing secret, on-call key, header) is returned, logged or stored in plain text (FR-038); outbound calls obey the T006 restriction.
- [X] T132 Metrics review against `contribute/backend/instrumentation.md`: names are prefixed, registration is once, no label uses a user, request id or uid (research R15).
- [X] T133 Regenerate the OpenAPI document with `make swagger-gen` for the new routes (research R14, `contracts/http-api.md` Stability).
- [ ] T134 Run the migration and store integration matrix: `make devenv sources=postgres_tests,mysql_tests`, then `make test-go-integration-postgres` and the MySQL equivalent.
  - Partial: Postgres 17 and MySQL 8 containers were started and the `TestIntegrationStore*` and migration tests were run against both. The MySQL run found an index name over 64 characters, now fixed. The full `make test-go-integration-*` targets were not run.
- [ ] T135 Run lint and checks: `make lint-go`, `pnpm lint`, `pnpm typecheck`, and `pnpm exec jest --no-watch public/app/features/access-requests`.
  - Partial: `pnpm typecheck` passes. Jest passes for the access-requests and touched areas (57 suites). ESLint and Prettier pass on every touched file. golangci-lint passes on the touched Go packages (81 findings fixed). `make lint-go` and whole-repo `pnpm lint` were not run.
- [ ] T136 Walk through `specs/001-access-requests/quickstart.md` on a local Grafana, and record any step that does not match the expected outcome. Replace the planned test and file names in that document with the exact paths from the implementation.
  - Partial: a live API smoke test covered quickstart sections 2, 3, 6 and 8 (role elevation toggle), with the toggle-off 404 gate. The on-call (section 5), Slack, cross-org and team paths were not walked, and the UI walkthrough was not done. Known difference: the quickstart expects `grants reverted` log lines, but the code emits only the `grafana_access_requests_grants_reverted_total` metric. The quickstart file names were not updated.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T005, T006 and T007 can run in parallel. T003 precedes T004 and T006 refines T003.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all stories. Within it, T009 precedes T010 (same file), and T018 precedes T020, T021 and T029.
- **User Story 1 (P1)**: Depends on Foundational.
- **User Story 2 (P1)**: Depends on Foundational and US1 (T029 and T051 share `CreateRequest`). Its grant call depends on US3 (T066).
- **User Story 3 (P1)**: Depends on Foundational and T017. Its approval path depends on US2 (T046).
- **User Story 4 (P2)**: Depends on US2 (`Decide`) and US1 (`CreateRequest`).
- **User Story 5 (P2)**: Depends on US3 (`ApplyGrant`) and the policy code in US6 (T106 is needed for `oncall_source_id`). The provider tasks T092–T097 can start earlier.
- **User Story 6 (P2)**: Depends on Foundational (T015) and US1 (`CreateRequest`).
- **User Story 7 (P3)**: Depends on US3 (org role grant) and US6 (team policy).
- **User Story 8 (P3)**: Depends on US3 (grant revert) and US1 (preview).
- **Polish (Final Phase)**: Depends on the stories you ship.

### Within Each User Story

- Tests come before implementation. Each test task is written to fail first.
- Models and store before services. Services before handlers. Handlers before the frontend that calls them.
- Story complete before the next priority.

### Parallel Opportunities

- Setup: T005, T006 and T007 (after T003 and T004 where noted).
- Foundational: T012, T019, T022, T023 once their dependencies exist.
- Per story: every `[P]` test task can run in parallel.
- On-call providers T093, T094 and T095 are parallel with each other.
- Policy tabs T112 and T113 are parallel with each other.
- US4 Slack verification (T080) is parallel with the Slack card (T079).
- US2 and US3 can run in parallel on separate developers, once Foundational and T017 are done, if the grant path (T066) is coordinated.

---

## Parallel Example: User Story 5

```bash
# Launch the provider tests together:
Task: "T086 provider cache and timeout tests in pkg/services/accessrequests/oncall/provider_test.go"
Task: "T087 http provider tests in pkg/services/accessrequests/oncall/http_test.go"
Task: "T088 irm, pagerduty and opsgenie tests in pkg/services/accessrequests/oncall/"

# Launch the provider implementations together, after T092:
Task: "T093 IRM provider in pkg/services/accessrequests/oncall/irm.go"
Task: "T094 PagerDuty provider in pkg/services/accessrequests/oncall/pagerduty.go"
Task: "T095 Opsgenie provider in pkg/services/accessrequests/oncall/opsgenie.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 and its dependencies)

Because User Story 1 alone cannot grant access, the smallest useful slice is US1 plus US2 and US3's grant path.

1. Phase 1: Setup (T001–T008)
2. Phase 2: Foundational (T009–T023)
3. Phase 3: US1 (request page and pending request)
4. Phase 4: US2 (owners decide)
5. Phase 5: US3 (time-boxed grants)
6. **STOP and VALIDATE**: run the US1–US3 independent tests and the quickstart sections 2–4

### Incremental Delivery

1. Foundation, then US1 through US3 (PR 1 and PR 3, behind the toggle)
2. Add US4 and US5 (PR 2 for backend, Slack signing secret in its own PR)
3. Add US6 (policy tab and settings)
4. Add US7 and US8 (PR 4)

---

## Notes

- `[P]` tasks touch different files and have no dependency on unfinished tasks.
- `[Story]` maps each task to a user story for traceability.
- Each story is independently completable and testable.
- Verify tests fail before implementing.
- Commit after each task or logical group. Do not push without review (`AGENTS.md`).
- Enterprise audit entries (spec Assumptions) belong to the enterprise repository and are not in this task list. Track them as a follow-up there.
- Recorded decisions made without a reviewer:
  - Tests are included for every story (AGENTS.md and plan R17).
  - The justification cap is 500 characters (T008).
  - `allow_permanent_membership` is added to `access_approval_policy` (T008, T010), since FR-020 needs it and the data model had no field for it.
  - The Slack signing-secret change is a separate PR (T078), as plan R18 requires.
