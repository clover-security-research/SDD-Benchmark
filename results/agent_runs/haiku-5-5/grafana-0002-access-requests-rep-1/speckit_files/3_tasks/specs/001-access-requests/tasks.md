# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `specs/001-access-requests/` (spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md)

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. plan.md (Testing section) and AGENTS.md ("Write tests for new functionality") both require them, so they are not optional for this feature. Go time-based tests use `testing/synctest`; SQL-backed tests use `TestIntegration*`.

**Organization**: Tasks are grouped by user story (spec.md priorities: P1 = US1, US2, US3; P2 = US4, US5, US6, US10; P3 = US7, US8, US9) so each story can be implemented and tested independently.

**Shipping**: Backend tasks (paths under `pkg/`, `conf/`) ship as PR 1 behind the `accessRequests` toggle. Frontend tasks (paths under `public/`, `e2e/`, `packages/`) ship as PR 2 and must land after the backend API they call (AGENTS.md: separate PRs).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US10, user story phases only
- **Citations**: `data-model.md` `Entity.field` names the canonical field definition. Constraints are not restated here.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle and instance configuration, plus a clean baseline

- [ ] T001 Add the `accessRequests` toggle (instance level, default off) to `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`
- [ ] T002 [P] Add an `[access_requests]` section to `conf/defaults.ini` with `enabled = false`, `max_grant_duration = 8h`, `sweep_interval = 30s`, `cross_org_enabled = true`, `oncall_cache_ttl = 30s` (plan.md, FR-038)
- [ ] T003 [P] Record a baseline: run `make gen-go` and `make gen-feature-toggles` on the clean tree (generated files `pkg/server/wire_gen.go` and `pkg/services/featuremgmt/` output) and confirm they produce no diff before any change is made

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Verification of open research items, schema, store, state machines, metrics, logging, secrets, route gating and the Wire wiring. No user story can start until this phase is complete.

### Verification of open research items (record each outcome in the matching research.md section)

- [ ] T004 [P] Verify V-1 (R-02): confirm the dashboard and folder permission services use `pkg/services/accesscontrol/resourcepermissions` with managed roles, and that an empty level removes only the managed row. Record the result under R-02 in `specs/001-access-requests/research.md`
- [ ] T005 [P] Verify V-2 (R-04): locate the accesscontrol user-permission cache in `pkg/services/accesscontrol/` and its invalidation on set and delete. State whether the grant applier must call invalidation itself. Record under R-04 in `specs/001-access-requests/research.md`
- [ ] T006 [P] Verify V-3 (R-03): confirm the team-member add call used by `pkg/api/teamapi/team_members.go` (`addTeamMember`) and the method name on `pkg/services/team/team.go`. Record under R-03 in `specs/001-access-requests/research.md`
- [ ] T007 [P] Verify V-4 (R-11): determine whether the dashboard and folder APIs return 403 or 404 to an unauthorised user, by reading the handlers in `pkg/api/dashboard.go` and `pkg/api/folder.go`. Record under R-11 in `specs/001-access-requests/research.md`
- [ ] T008 [P] Verify V-5 (R-06): confirm which Slack contact point fields carry a token versus a webhook URL in `SlackIntegration` in `pkg/services/ngalert/api/tooling/definitions/contact_points.go`. Record under R-06 in `specs/001-access-requests/research.md`
- [ ] T009 [P] Verify V-6 (R-07): identify the existing outbound SSRF guard used by data source and webhook code, to reuse for custom on-call endpoints. Record under R-07 in `specs/001-access-requests/research.md`
- [ ] T010 [P] Verify V-7 (R-05): identify how existing background services avoid duplicate work across Grafana instances. Record under R-05 in `specs/001-access-requests/research.md`
- [ ] T011 [P] Verify V-8 (R-08): check `pkg/services/sqlstore/migrations/` for a migration ID golden test. Record under R-08 in `specs/001-access-requests/research.md`

### Configuration

- [ ] T012 Implement `[access_requests]` parsing in `pkg/services/accessrequests/config.go`: `enabled`, `max_grant_duration` (default 8h), `sweep_interval`, `cross_org_enabled`, `oncall_cache_ttl`. Clamp the ceiling to the 24-hour hard cap (`Approval Policy.max_duration_seconds`; FR-022)
- [ ] T013 [P] Write `pkg/services/accessrequests/config_test.go` covering defaults, a `max_grant_duration` above 24h clamped to 24h, and invalid durations rejected

### Schema and store

- [ ] T014 Create `pkg/services/sqlstore/migrations/accessrequests/migrations.go` with `AddMigration` creating the tables in `data-model.md`: `access_request`, `access_request_approver`, `access_request_decision`, `access_grant`, `approval_policy`, `approval_policy_approver`, `on_call_source`, `access_request_event`. Key columns to define explicitly: `Access Request.state`, `Access Request.duration_seconds`, `Access Request.justification`, `Access Request.kind`, `Access Request.level`, `Access Request.target_type`, `Access Request.home_type`, `Access Request.required_approvals`, `Grant.prior_state`, `Grant.state`, `Grant.end_at`, `Timeline Event.detail`. Add indexes as listed in `data-model.md`: `(state, end_at)` and `(org_id, user_id, state)` on grants, unique `(org_id, home_type, home_uid)` on policies, unique `(request_id, actor_user_id)` on decisions, and a unique active-duplicate index on requests (R-08)
- [ ] T015 Add two columns to `access_request` in T014 for the Slack message reference, `slack_channel_id` and `slack_message_ts`. `data-model.md` has no field for this, but contracts/slack-interactions.md and contracts/access-requests-api.md (`slackMessage`) require it. Record the addition in `specs/001-access-requests/data-model.md` under `Access Request`
- [ ] T016 Add a table `access_request_org_setting` (`org_id` unique, `enabled`, `role_elevation_enabled`, `updated_by`, `updated_at`) in T014. `data-model.md` has no storage for the per-org switches in FR-037 and the contract's `enabled` and `roleElevationEnabled`. Record the addition in `specs/001-access-requests/data-model.md`
- [ ] T017 Register the migration package with one call in `pkg/services/sqlstore/migrations/migrations.go`. If T011 found a migration ID golden test, update it in the same change
- [ ] T018 [P] Define xorm row structs and parameterized query methods in `pkg/services/accessrequests/store.go` for every table in T014, following `data-model.md` entity sections. No string-built SQL
- [ ] T019 [P] Define domain types and the Access Request state machine in `pkg/services/accessrequests/accessrequests.go`: states `pending`, `approved`, `denied`, `expired`, `revoked`, `cancelled`, `failed` per `data-model.md` `Access Request.state` and the State Machine: Access Request section. Define Grant states `active`, `ended`, `revoked`, `revert_failed` per `Grant.state`
- [ ] T020 Write `pkg/services/accessrequests/accessrequests_test.go` covering every allowed transition, and refusal of any transition out of a terminal state (FR-013). `failed` and `denied` never move on
- [ ] T021 Implement the conditional grant transition in `store.go`: `UPDATE ... WHERE state = 'active'` and check the affected row count, so only one instance can revert a grant (R-05, `Grant.state`)

### Observability and security primitives

- [ ] T022 [P] Create `pkg/services/accessrequests/metrics.go` with one registration per metric, names prefixed `grafana_access_requests_`, `Namespace: "grafana"`, following `contribute/backend/instrumentation.md`. Metrics: `created_total{kind}`, `decided_total{kind,state,channel}`, `time_to_decision_seconds{channel}`, `active_grants` gauge, `oncall_errors_total{source}`, `grant_revert_failures_total`, `slack_refused_total{reason}`. No user or request IDs as labels (R-12)
- [ ] T023 [P] Create `pkg/services/accessrequests/logging.go` with the dedicated log source `accessrequests` (FR-041)
- [ ] T024 [P] Create `pkg/services/accessrequests/secrets.go` to encrypt and decrypt write-only values through `pkg/services/secrets`. Used for `On-call Source.secure_settings` and Slack credentials; values are never returned after save (FR-032)

### Service wiring and gating

- [ ] T025 Add a `ProvideService` constructor in `pkg/services/accessrequests/service.go` taking config, store, accesscontrol, team, org, notifications, secrets and metrics. Wire it in `pkg/server/wire.go` and `pkg/server/wire_core.go`, then run `make gen-go`
- [ ] T026 Add the visibility helper in `pkg/services/accessrequests/access.go`: a caller may view a request only if they are the requester, a resolved approver, or an org admin (FR-044). Return not-found to everyone else so existence is not revealed
- [ ] T027 Create `pkg/api/accessrequests.go` with the `/api/access-requests` route group, registered in `pkg/api/api.go`. Add middleware returning 404 when the `accessRequests` toggle is off (contracts/access-requests-api.md)
- [ ] T028 [P] Add the RTK Query slice `public/app/features/accessRequests/api/accessRequestsApi.ts` with types for the request object, policy and settings, per `contracts/access-requests-api.md` ("Response: Request object")
- [ ] T029 [P] Add a feature-gate helper in `public/app/features/accessRequests/utils/featureGate.ts` that reads `config.featureToggles.accessRequests`
- [ ] T030 Create `pkg/services/accessrequests/store_integration_test.go` with a `TestIntegrationMigrations` test that checks every table from T014 exists on SQLite, MySQL and Postgres

**Checkpoint**: Foundation ready. The toggle gates the API, the schema and state machines exist, and the service is wired into Wire.

---

## Phase 3: User Story 1 - Ask for access from the page that blocked me (Priority: P1) 🎯 MVP

**Goal**: A signed-in user without access to a dashboard, folder or data source sees a request page in place of the error, submits a request with level, duration and justification, and sees the pending request with approvers and channel.

**Independent Test**: As a user with no access to a dashboard, open its link, confirm the request page appears in place of the error, submit a level, duration and justification, and confirm the request is pending and shows who was asked and where.

### Tests for User Story 1

- [ ] T031 [P] [US1] Write `pkg/services/accessrequests/validation_test.go` covering: justification at least 10 characters for `resource_access` and `role_elevation` (`Access Request.justification`); empty allowed for `team_membership`; level valid for target type and kind (`Access Request.level`, `Access Request.target_type`); Server Admin refused (`Access Request.level`); `duration_seconds` greater than 0 and at most the lower of policy maximum and ceiling (`Access Request.duration_seconds`)
- [ ] T032 [P] [US1] Write `pkg/services/accessrequests/home_test.go` covering home derivation of `Access Request.home_type` and `Access Request.home_uid`, and the target identity `Access Request.target_uid` (empty for org, team ID for teams) (FR-005): folder for dashboard and folder access, the data source itself for data source access, team for team membership, org for role elevation outside a dashboard. Cover explicit `home` accepted only when it equals the derived value (FR-006). Cite `Access Request.home_type` and `Access Request.home_uid`
- [ ] T033 [P] [US1] Write `pkg/services/accessrequests/resourcecard_test.go` and `pkg/services/accessrequests/policy_test.go` covering the card snapshot and policy inheritance: a folder policy applies to a subfolder with no policy of its own, and a subfolder with a policy does not inherit it (FR-034). Cite `Approval Policy.default_duration_seconds` and `Approval Policy.max_duration_seconds`
- [ ] T034 [P] [US1] Write `pkg/api/accessrequests_test.go` for handler status mapping: 400 (justification, level), 403, 409 with `existingRequestUid`, 422 with `maxDurationSeconds` in the body (contracts/access-requests-api.md)
- [ ] T035 [US1] Write `TestIntegrationCreateRequest` in `pkg/services/accessrequests/service_integration_test.go`: create, duplicate pending returns 409, duration over maximum is refused, data persists across SQLite, MySQL and Postgres. Cite `Access Request.requester_id` and `Access Request.state`
- [ ] T036 [P] [US1] Write `public/app/features/accessRequests/pages/RequestAccessPage.test.tsx` covering: level options for dashboards and folders (View/Edit/Admin) versus data sources (Query/Edit/Admin); duration defaults to the policy default; justification under 10 characters is blocked; submit sends the expected payload

### Implementation for User Story 1

- [ ] T037 [US1] Implement validation in `pkg/services/accessrequests/validation.go` to satisfy T031
- [ ] T038 [US1] Implement home derivation and the explicit-home check in `pkg/services/accessrequests/routing.go`, citing `Access Request.home_type` and `Access Request.home_uid`, to satisfy T032
- [ ] T039 [US1] Implement approver resolution at submission in `routing.go`: policy approvers (`Approval Policy Approvers.user_id` or `team_id`), else users holding Admin on the home, else org admins. Remove the requester (FR-012). Store the result as approver snapshot rows with `Approver Snapshot.source` (FR-009)
- [ ] T040 [P] [US1] Implement the resource-card snapshot in `pkg/services/accessrequests/resourcecard.go`: title, folder path, description, tags and Admin holders, stored in `Access Request.resource_card` (FR-003)
- [ ] T041 [P] [US1] Implement effective policy lookup in `pkg/services/accessrequests/policy.go`: walk up the folder tree once at submission, store the chosen `Access Request.policy_id`, and apply defaults of 1 hour (`Approval Policy.default_duration_seconds`) and the ceiling (`Approval Policy.max_duration_seconds`)
- [ ] T042 [US1] Implement `CreateRequest` in `service.go` in one transaction: `Access Request.state = pending`, `Access Request.required_approvals` snapshot, `Access Request.requester_id` (must be a non-disabled user), `Access Request.parent_request_id` null, duplicate check, `Timeline Event.event = created`
- [ ] T043 [US1] Implement `POST /api/access-requests` in `pkg/api/accessrequests.go` with 201, 400, 403, 409 (`existingRequestUid`) and 422 (`maxDurationSeconds`) per the contract
- [ ] T044 [US1] Implement `GET /api/access-requests/{uid}` for the requester in `pkg/api/accessrequests.go`, returning the request, resource card and approvers, but not decisions or grant (those are added in US2 and US3). Return 404 for everyone else (T026)
- [ ] T045 [US1] Implement read-only `GET /api/access-requests/policies?homeType&homeUid` in `pkg/api/accessrequests.go`, with `inheritedFrom`. PUT and DELETE come in US10
- [ ] T046 [P] [US1] Create `public/app/features/accessRequests/components/ResourceCard.tsx` showing title, folder path, description, tags and Admin holders. Render all text through React escaping. Shared by requester and approvers (FR-003)
- [ ] T047 [US1] Create `public/app/features/accessRequests/pages/RequestAccessPage.tsx` with the level picker, duration defaulting to the policy default, justification field with the 10-character minimum, and submit through the RTK mutation (FR-001 to FR-003)
- [ ] T048 [US1] In `RequestAccessPage.tsx`, show the pending confirmation card with the approvers asked and the channel notified (US1 scenario 3)
- [ ] T049 [US1] Render `RequestAccessPage` in place of `loadError` for dashboards in `public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.ts` and `public/app/features/dashboard-scene/pages/DashboardScenePage.tsx`, when the toggle is on and the error is not-found or permission. Use the V-4 result (T007) to choose the status codes
- [ ] T050 [P] [US1] Add the same branch for the legacy dashboard path in `public/app/features/dashboard/containers/DashboardPageError.tsx`
- [ ] T051 [P] [US1] Render the request page for folder and data source not-found or permission errors in `public/app/core/components/PageNotFound/EntityNotFound.tsx`
- [ ] T052 [US1] Add `@grafana/e2e-selectors` entries for the request page controls, following the `add-e2e-selectors` skill, and `data-testid` attributes in `RequestAccessPage.tsx`
- [ ] T053 [US1] Write the E2E journey in `e2e/access-requests/request-access.spec.ts`: a viewer with no access opens the dashboard link, sees the request page, submits, and sees pending status (Scenario A steps 1–2 in quickstart.md)

**Checkpoint**: User Story 1 works on its own. A blocked user can request access and sees a pending request. Approval is not possible yet.

---

## Phase 4: User Story 2 - The right owners decide, with four eyes (Priority: P1)

**Goal**: Resolved approvers approve or deny in Grafana. The requester can never decide their own request. Two-approval policies work. Decisions are recorded and notified.

**Independent Test**: With a folder that has a folder admin and an org with two org admins, submit a request for that folder as a Viewer. Confirm only the folder admin is notified, approve it in Grafana, and confirm the requester gets access (grant applied through US3). Confirm the folder admin cannot decide a request they submitted.

### Tests for User Story 2

- [ ] T054 [P] [US2] Write `pkg/services/accessrequests/decision_test.go` covering: requester cannot decide (FR-012, `Decision.actor_user_id`); non-approver refused; one approval approves with one required approval; deny is immediate regardless of other approvals; a second, different approver is needed for two required approvals (`Access Request.required_approvals`); one actor cannot approve twice (`Decision.actor_user_id` unique); a decided request refuses further decisions (FR-013); simultaneous decisions, first valid wins
- [ ] T055 [P] [US2] Write `pkg/services/accessrequests/routing_fallback_test.go` covering: org admin fallback when no other approver remains, excluding the requester; `Access Request.needs_attention = true` when the requester is the only org admin, with no automatic approval (FR-012)
- [ ] T056 [US2] Write `TestIntegrationDecisionRules` in `service_integration_test.go`: a two-approval policy end to end, self-approval refused and re-routed, and a second decision after decided refused (SC-004)
- [ ] T057 [P] [US2] Write `public/app/features/accessRequests/pages/AccessRequestsInbox.test.tsx` covering state filtering and the mine and to-decide tabs (FR-043), plus `AccessRequestDetail.test.tsx` covering that the requester sees no Approve or Deny buttons

### Implementation for User Story 2

- [ ] T058 [US2] Implement the decision rules in `pkg/services/accessrequests/decision.go`: approval counting against `Access Request.required_approvals`, immediate denial, requester exclusion, and refusal of decisions on terminal states (FR-011, FR-012, FR-013)
- [ ] T059 [US2] Implement `Decide` in `service.go` in one transaction: insert `Decision` with `Decision.action`, `Decision.channel` (`web`, `email`, `slack`, `on_call`), `Decision.actor_user_id`, `Decision.actor_label` and `Decision.decided_at`. Move `Access Request.state` from `pending` conditionally, and set `Access Request.decided_at`. On approval, call the grant applier (added in T077) only after the decision is committed (FR-016, FR-014)
- [ ] T060 [US2] Implement the org admin override (FR-008) and the admin-only-requester case in `routing.go`, setting `Access Request.needs_attention` as in T055
- [ ] T061 [US2] Implement `POST /api/access-requests/{uid}/decision` in `pkg/api/accessrequests.go` with 200 (current request), 403 (requester or not an approver) and 409 (already decided, with the current state in the body), per the contract
- [ ] T062 [US2] Implement `POST /api/access-requests/{uid}/cancel` in `pkg/api/accessrequests.go` and `service.go`: requester only, pending only, moves `Access Request.state` to `cancelled`; 409 otherwise
- [ ] T063 [US2] Implement `GET /api/access-requests` with `view=mine|to-decide|all` (`all` for org admins only), `state` filter, `limit` (default 50, max 200) and opaque cursor, in `store.go` and `pkg/api/accessrequests.go` (FR-043)
- [ ] T064 [US2] Return `decisions` and the `timeline` from `GET /api/access-requests/{uid}` for visible callers only. Show each `Timeline Event.event` and its non-secret `Timeline Event.detail` (FR-041, FR-044)
- [ ] T065 [P] [US2] Implement notifications in `pkg/services/accessrequests/notify.go`: a new request notifies every resolved approver in Grafana and by email (FR-039). A decision notifies the requester by email and in Grafana (FR-040). A requester with no verified email still sees the request in Grafana (spec assumption)
- [ ] T066 [P] [US2] Add the approver notice and decision notice email templates to the notifications template location used by `pkg/services/notifications`. The approval email links to the request page (FR-010)
- [ ] T067 [P] [US2] Create `public/app/features/accessRequests/pages/AccessRequestsInbox.tsx` with state filter and mine and to-decide tabs (FR-043)
- [ ] T068 [US2] Create `public/app/features/accessRequests/pages/AccessRequestDetail.tsx` with the timeline, Approve and Deny controls (hidden from the requester), and the needs-attention state
- [ ] T069 [US2] Add the inbox and detail routes in `public/app/routes/routes.tsx`, gated by the toggle
- [ ] T070 [US2] Add the requester Cancel action to `AccessRequestDetail.tsx`, calling the cancel endpoint
- [ ] T071 [US2] Write the E2E journey in `e2e/access-requests/approve-request.spec.ts`: the approver approves from the inbox, and the requester cannot decide their own request (quickstart.md Scenario A steps 3–4)

**Checkpoint**: User Story 2 works. Approvers decide in Grafana, self-approval is refused, two-approval policies work, and decisions are recorded and notified. Approval calls the grant applier, which US3 delivers.

---

## Phase 5: User Story 3 - Grants end on their own and undo only what they added (Priority: P1)

**Goal**: Approved grants are applied as ordinary Grafana access. They end at their end time without manual action, and revert exactly what they changed. Access added by others in the window is kept.

**Independent Test**: Grant a 15-minute Editor role on a folder to a Viewer. Add a separate Admin permission to the same user on that folder during the window. Advance time past the end. Confirm the Editor permission is gone, the separate Admin permission remains, and the basic role is unchanged.

### Tests for User Story 3

- [ ] T072 [P] [US3] Write `pkg/services/accessrequests/grant_test.go` covering: apply writes `Grant.prior_state` in the same transaction as `Grant.state = active`; apply refuses when no decision is recorded (FR-016); an apply failure moves the request to `failed` with a reason visible to approvers, never `approved` (R-09)
- [ ] T073 [P] [US3] In `grant_test.go`, cover the revert conflict rule: if the current managed level differs from `Grant.applied_level`, keep the current level, set `Grant.revert_skipped_reason`, and write `revert_skipped_conflict` (R-02, FR-018, SC-005)
- [ ] T074 [P] [US3] Write `pkg/services/accessrequests/sweeper_test.go` using `testing/synctest` (no sleeps): a grant is reverted within 60 seconds of `Grant.end_at`; the first tick after a restart reverts every grant past its end (FR-019); a repeated tick is idempotent; two sweepers racing revert once
- [ ] T075 [US3] Write `TestIntegrationGrantApplyRevert` in `store_integration_test.go`: apply then revert across SQLite, MySQL and Postgres. A separate Admin permission added during the window is kept (US3 scenario 5, SC-005). Prior permissions are unchanged (scenario 6)
- [ ] T076 [US3] Write `TestIntegrationAccessVisibleOnNextRequest` in `store_integration_test.go`: after apply the user's access check passes on the next request with no cache delay, and after revert it fails (FR-020, US3 scenario 7)

### Implementation for User Story 3

- [ ] T077 [US3] Implement the resource-access applier in `pkg/services/accessrequests/grant.go` through `accesscontrol/resourcepermissions` `SetUserPermission`. Set `Grant.applied_level`, snapshot the previous managed level in `Grant.prior_state`, and invalidate the permission cache as V-2 (T005) requires (FR-015, FR-020)
- [ ] T078 [US3] Implement the role-elevation applier in `grant.go` through `org.Service.UpdateOrgUser`. Set `Grant.applied_level` to Editor or Admin and snapshot the previous basic role in `Grant.prior_state` (R-03)
- [ ] T079 [US3] Implement the reverter in `grant.go`: restore the prior managed level or role only when the current value still equals `Grant.applied_level`. Otherwise set `Grant.revert_skipped_reason`, and write `revert_skipped_conflict` to the timeline. Set `Grant.reverted_at`. Move `Grant.state` from `active` to `ended` or `revoked` with the conditional update from T021 (R-02, R-05)
- [ ] T080 [US3] Implement the sweeper in `pkg/services/accessrequests/sweeper.go` as a `registry.BackgroundService` ticking every `sweep_interval`. It reverts grants with `Grant.end_at <= now` and `Grant.state = active`, moves the request to `expired`, and retries `revert_failed` each tick. Count failures in `grant_revert_failures_total`. After 5 consecutive failures, report to an org admin. Use the V-7 result (T010) for multi-instance safety
- [ ] T081 [US3] Register the sweeper in `pkg/registry/backgroundsvcs/background_services.go` and run `make gen-go`
- [ ] T082 [US3] Implement the approval-to-grant step in `service.go`: after the decision is committed, create the `Grant` row with `Grant.request_id` (unique), `Grant.user_id`, `Grant.kind`, `Grant.target_type`, `Grant.target_uid`, `Grant.start_at`, `Grant.end_at` (start plus duration) and `Grant.state = active`, then set `Access Request.grant_id`. On apply failure, set `Access Request.state = failed` with a reason and write `failed` to the timeline (FR-016)
- [ ] T083 [US3] Implement `POST /api/access-requests/{uid}/revoke` in `pkg/api/accessrequests.go` and `service.go`: approver or org admin only, reverts through the reverter, moves the request to `revoked`, returns 409 if there is no active grant (US3 scenario 4)
- [ ] T084 [US3] Show `Grant.state` and `Grant.end_at` in the response of `GET /api/access-requests/{uid}` for visible callers only (FR-044)

**Checkpoint**: User Story 3 works. Approval applies a grant, and the sweeper reverts it exactly at its end time, including after a restart. Access granted by others is kept.

---

## Phase 6: User Story 4 - Approve or deny from Slack or email (Priority: P2)

**Goal**: A policy with a Slack contact point posts an Approve and Deny message. Clicks are verified and matched to approvers. The message updates to show who decided.

**Independent Test**: Configure a policy whose contact point is an existing Slack contact point with no signing secret. Submit a request. Click Approve in Slack as the resolved approver. Confirm the request is approved, the grant is applied, the Slack message reads "Approved by <name> · <elapsed time>", and the requester receives an email and in-app notice.

### Tests for User Story 4

- [ ] T085 [P] [US4] Write `pkg/services/accessrequests/slack/verify_test.go` using an injected clock: a valid signature is accepted; a bad signature returns 401; a timestamp more than 300 seconds old is refused; with no signing secret, a channel mismatch returns 403 and the message is unchanged (contracts/slack-interactions.md)
- [ ] T086 [P] [US4] Write `pkg/services/accessrequests/slack/message_test.go` covering escaping of the target title and justification, the length limit, and that button values carry only the request uid
- [ ] T087 [P] [US4] Write `pkg/api/accessrequests_slack_test.go` covering: unmatched Slack user refused with an ephemeral message; non-approver refused and the message unchanged; requester click refused (FR-012); click after decision leaves state unchanged and refreshes the message
- [ ] T088 [US4] Write `pkg/services/accessrequests/slack/integration_test.go` running the post, click and update flow against a fake Slack Web API server

### Implementation for User Story 4

- [ ] T089 [US4] Add optional `signing_secret` to `SlackIntegration` in `pkg/services/ngalert/api/tooling/definitions/contact_points.go` (around line 244). Store it as a secret through T024 and never return it (FR-027, FR-032)
- [ ] T090 [US4] Add the Slack contact point check in `pkg/services/accessrequests/policy.go`: refuse `Approval Policy.slack_contact_point_uid` when the contact point has no token (webhook-only), returning 422 with the explanation in research.md R-06 and V-5 (T008)
- [ ] T091 [P] [US4] Implement the Slack Web API client in `pkg/services/accessrequests/slack/client.go` (`chat.postMessage`, `chat.update`, `users.info`) with the Grafana HTTP client and timeouts. Never log tokens
- [ ] T092 [P] [US4] Implement the Block Kit message builder in `pkg/services/accessrequests/slack/message.go`: requester, kind, target title, level, duration and justification, all escaped and length-limited. Add a link to the request page. Add **Approve** (`access_request_approve`) and **Deny** (`access_request_deny`) buttons whose value is the request uid only (contracts/slack-interactions.md)
- [ ] T093 [US4] Post the message on request create when the policy has a Slack contact point, and store the reference in `slack_channel_id` and `slack_message_ts` (T015). Write `Timeline Event.event = slack_message_posted`
- [ ] T094 [US4] Update the message on decision, expiry, revoke and cancel with `chat.update`, using the text "Approved by <name> · <elapsed time>" or the current state. Write `slack_message_updated` to the timeline
- [ ] T095 [P] [US4] Implement signature verification in `pkg/services/accessrequests/slack/verify.go`: HMAC-SHA256 over `v0:` + timestamp + `:` + raw body, constant-time comparison, and a 300-second replay window (FR-027)
- [ ] T096 [US4] Implement the interaction handler in `pkg/api/accessrequests_slack.go` at `POST /api/access-requests/slack/interactions`, outside the session middleware. Parse the form `payload`, then run steps 1–8 of contracts/slack-interactions.md. Return 200 with ephemeral refusals, 401 for signature failures and 403 for channel mismatches
- [ ] T097 [US4] Map the Slack user to a Grafana user in `slack/` by `user.email` from the payload, or by `users.info` with the contact point token (FR-028). Refuse unmatched users with the "could not match" ephemeral message. Check the mapped user is a resolved approver or org admin and not the requester before recording `Decision.channel = slack`
- [ ] T098 [US4] Record refusals in `grafana_access_requests_slack_refused_total{reason}` in `pkg/services/accessrequests/metrics.go`, incremented from `pkg/api/accessrequests_slack.go`, with reasons `signature`, `channel_mismatch`, `unmatched_user`, `not_approver`, `self_approval`, `already_decided`
- [ ] T099 [P] [US4] Create `public/app/features/accessRequests/pages/AccessRequestDetail.tsx` sign-in handling: an emailed user who is not signed in is sent to sign in, and then sees the request page only if they are the requester or a resolved approver (US4 scenario 6). Add the return-URL handling in `routes.tsx`

**Checkpoint**: User Story 4 works. Slack buttons post, verify, decide and update the message. Email links open the request page after sign-in.

---

## Phase 7: User Story 5 - On-call responders are let in without waiting (Priority: P2)

**Goal**: A policy's on-call source can auto-approve an on-call requester immediately, recorded as "On-call schedule". Failures leave the request pending and are counted.

**Independent Test**: With a policy whose on-call source reports the requester as on call, submit an Editor request for a folder. Confirm it is approved within one minute, recorded as "On-call schedule", and the requester can edit the folder immediately. Repeat with the requester off call and confirm the request stays pending.

### Tests for User Story 5

- [ ] T100 [P] [US5] Write `pkg/services/accessrequests/oncall/cache_test.go` using `testing/synctest`: an answer is served from cache within `oncall_cache_ttl` (30 s), keyed by policy and requester email, and fetched again after expiry (FR-031)
- [ ] T101 [P] [US5] Write `pkg/services/accessrequests/oncall/http_test.go` and provider tests with `httptest` servers covering: timeout, non-2xx status, non-JSON body, and missing `json_path` match. Each counts as unusable and leaves the request pending. Private targets are refused (V-6, T009)
- [ ] T102 [US5] Write `TestIntegrationOnCallAutoApprove` in `service_integration_test.go` against a stub: on-call requester approved with `Decision.actor_label = "On-call schedule"` and `Decision.channel = on_call`; not-on-call stays pending; unreachable source stays pending and the error is counted (US5 scenarios 1–3)

### Implementation for User Story 5

- [ ] T103 [P] [US5] Implement the TTL cache in `pkg/services/accessrequests/oncall/cache.go`, keyed by `(policy ID, requester email)` with `oncall_cache_ttl` (R-07)
- [ ] T104 [P] [US5] Implement the custom JSON provider in `pkg/services/accessrequests/oncall/http.go`. Validate `On-call Source.endpoint` as http or https, use the SSRF guard from T009, apply a 5-second timeout and a response size limit, and evaluate `On-call Source.json_path` with a path library (no `eval`). Attach `secure_settings` headers
- [ ] T105 [P] [US5] Implement the Grafana IRM provider in `pkg/services/accessrequests/oncall/irm.go`. Report unavailable when the IRM integration is absent, so the request stays pending
- [ ] T106 [P] [US5] Implement the PagerDuty provider in `pkg/services/accessrequests/oncall/pagerduty.go`: `GET /oncalls` filtered by schedule, token from `On-call Source.secure_settings`
- [ ] T107 [P] [US5] Implement the Opsgenie provider in `pkg/services/accessrequests/oncall/opsgenie.go` for `opsgenie_us` and `opsgenie_eu` base URLs with `GenieKey` auth (FR-030)
- [ ] T108 [US5] Implement on-call source CRUD in `pkg/services/accessrequests/oncall_source.go`: validate `On-call Source.provider` and `On-call Source.endpoint`, check `json_path` syntax, store `secure_settings` encrypted, and refuse deletion while a policy references it (409 with the referencing policy uids)
- [ ] T109 [US5] Implement `PUT`, `GET` and `DELETE` `/api/access-requests/oncall-sources` and `/{uid}` in `pkg/api/accessrequests.go`. `secureSettings` is write-only; responses return `secureFieldsSet` names only
- [ ] T110 [US5] Implement `POST /api/access-requests/oncall-sources/{uid}/test` in `pkg/api/accessrequests.go` and `service.go`: no cache, body truncated to 4 KB with secrets redacted, emails selected by path. Upstream failures return 200 with the upstream status, invalid configuration returns 422 (FR-032)
- [ ] T111 [US5] Implement auto-approval at submission in `service.go`: if `Approval Policy.on_call_source_id` is set and the requester's email is on call, approve with `Decision.actor_user_id` null and `Decision.actor_label = "On-call schedule"`, then apply the grant and write `approved_on_call`. The requester is never recorded as approving (FR-021, FR-029). On any error, unusable answer, or missing source (re-read the policy), leave the request pending, count the error and log it (FR-031)
- [ ] T112 [US5] Record `grafana_access_requests_oncall_checks_total{source,result}` and `oncall_errors_total{source}` in `metrics.go` with bounded labels (contracts/on-call-sources.md)
- [ ] T113 [P] [US5] Create `public/app/features/accessRequests/components/PolicyEditor.tsx` with the on-call source picker, and a **Test source** button that shows the status, body and selected emails (FR-032). US10 extends this file
- [ ] T114 [P] [US5] Write `public/app/features/accessRequests/components/PolicyEditor.test.tsx` covering the Test source result rendering and that a stored secret is never shown after save (FR-032)

**Checkpoint**: User Story 5 works. Eligible on-call requesters are approved within 60 seconds, and failures leave requests pending.

---

## Phase 8: User Story 6 - Elevate my role during an incident (Priority: P2)

**Goal**: A Viewer or None user can request org Editor or Admin for a limited time from the dashboard menu. The request is routed to the dashboard's folder. The role reverts after the window.

**Independent Test**: As a Viewer on a dashboard in a folder with a folder admin, request Editor for 2 hours. Confirm the folder admin is the approver. After approval the user is an Editor until the window ends, then returns to Viewer.

### Tests for User Story 6

- [ ] T115 [P] [US6] Write role-elevation cases in `pkg/services/accessrequests/routing_test.go`: a dashboard request uses the dashboard's folder as home; a request from any other page uses the org; `Access Request.home_type` and `home_uid` match; a disabled org (`roleElevationEnabled` in T016) returns 403 (US6 scenario 4)
- [ ] T116 [P] [US6] Write the handler test in `pkg/api/accessrequests_test.go` for role elevation with an explicit dashboard `home`, and refusal of Server Admin
- [ ] T117 [US6] Write `TestIntegrationRoleElevationRevert` in `store_integration_test.go`: the basic role returns to the prior role when the window ends (US6 scenario 3)
- [ ] T118 [P] [US6] Write `public/app/features/accessRequests/components/ElevateRoleMenuItem.test.tsx` covering: not offered when role elevation is disabled (US6 scenario 4), and not offered to users who already hold Editor or Admin

### Implementation for User Story 6

- [ ] T119 [US6] Add role-elevation validation in `validation.go` and `service.go`: level Editor or Admin only (`Access Request.level`), target org, a duration with an end (`Access Request.duration_seconds`), justification of at least 10 characters (`Access Request.justification`), `Approval Policy.allowed_kinds` check, and org `roleElevationEnabled` check (refused with 403)
- [ ] T120 [US6] Extend home derivation in `routing.go` for role elevation: the folder of the dashboard when requested from one, otherwise the org (FR-005, US6 scenarios 1–2)
- [ ] T121 [P] [US6] Create `public/app/features/accessRequests/components/ElevateRoleMenuItem.tsx`, offered only to Viewer and None users when the toggle is on and the org allows elevation. It requests Editor or Admin with a duration and justification, and sends the dashboard folder as `home`
- [ ] T122 [P] [US6] Mount `ElevateRoleMenuItem` in the dashboard ⋯ menu in `public/app/features/dashboard-scene/` (locate the menu builder). Also add the same action to the global navigation menu for non-dashboard pages (US6 scenario 2)

**Checkpoint**: User Story 6 works. Elevation is routed to the dashboard's folder and reverts after the window.

---

## Phase 9: User Story 10 - Admins set approval policies and org settings (Priority: P2)

**Goal**: Folder, team and data source admins set policies. Org admins set the org default policy, and can turn the feature off or disable role elevation for their org.

**Independent Test**: As a folder admin, set a policy requiring two approvals with a 2-hour maximum. Confirm a request for 4 hours is refused. Confirm a child folder without its own policy inherits it, and one with its own policy does not.

### Tests for User Story 10

- [ ] T123 [P] [US10] Extend `pkg/services/accessrequests/policy_test.go`: `Approval Policy.max_duration_seconds` capped at the instance ceiling on save; `Approval Policy.required_approvals` in {1, 2}; `Approval Policy.allowed_kinds` is a subset of the kinds; `Approval Policy.team_permanent_allowed` only on team policies; one org default per org (`Approval Policy.home_type` = org)
- [ ] T124 [US10] Write `TestIntegrationFolderPolicyInheritance` in `store_integration_test.go`: a folder policy applies to subfolders without their own policy, and not to a subfolder with one (US10 scenario 1)
- [ ] T125 [P] [US10] Extend `PolicyEditor.test.tsx`: a maximum above the ceiling is capped on display; a user without Admin on the org cannot edit the org default (US10 scenario 2)

### Implementation for User Story 10

- [ ] T126 [US10] Implement policy PUT and DELETE in `policy.go`: caller must hold Admin on the home (`Approval Policy.home_uid`; empty for the org home) or be an org admin (FR-036); an org home requires org admin. Refuse deleting the org default (replace only). Set `Approval Policy.updated_by` and `updated_at`. Cap `max_duration_seconds` at the ceiling (US10 scenario 4)
- [ ] T127 [US10] Persist `Approval Policy Approvers.user_id` and `Approval Policy Approvers.team_id` in PUT, enforcing exactly one set per row
- [ ] T128 [US10] Implement `PUT` and `DELETE /api/access-requests/policies` in `pkg/api/accessrequests.go`, using the rules in T126 and the Slack check in T090. Errors: 403 without rights, 422 for validation
- [ ] T129 [US10] Implement `GET` and `PUT /api/access-requests/settings` in `pkg/api/accessrequests.go` for org admins only (FR-037), backed by `access_request_org_setting` (T016). Instance settings are not editable through the API (FR-038)
- [ ] T130 [US10] Apply the org `enabled` switch: routes return 404 for that org. When the feature is turned off, cancel pending requests. Active grants keep their end times and still revert on schedule (edge case). Implement in `service.go` and `sweeper.go`
- [ ] T131 [P] [US10] Extend `public/app/features/accessRequests/components/PolicyEditor.tsx` with approvers (users and teams), `Approval Policy.required_approvals` (1 or 2), default and maximum duration, allowed kinds, Slack contact point and on-call source. Save through PUT, and show the 422 Slack message
- [ ] T132 [P] [US10] Add a policy entry point on folder actions in `public/app/features/browse-dashboards/`, on the team page, and on the data source settings page, visible to Admins of the home and to org admins
- [ ] T133 [P] [US10] Create `public/app/features/accessRequests/pages/AccessRequestsSettings.tsx` for org admins with `enabled`, `roleElevationEnabled` and the default policy editor, and add its route in `public/app/routes/routes.tsx`. The plan does not list this page; it is added to deliver FR-037

**Checkpoint**: User Story 10 works. Admins set policies per home and inherit them correctly. Org admins control the feature for their org.

---

## Phase 10: User Story 7 - Ask to join a team (Priority: P3)

**Goal**: A non-member asks to join a team from the team page. Team admins decide. The policy sets permanent or time-boxed membership.

**Independent Test**: As a non-member, request membership in a team with a time-boxed policy. Approve it. Confirm membership appears and is removed at the end of the window, while pre-existing memberships are unaffected.

### Tests for User Story 7

- [ ] T134 [P] [US7] Write team cases in `routing_test.go`: the team is the home; team admins are the approvers; a time-boxed-only policy requires a duration within the maximum; permanent is allowed only when `Approval Policy.team_permanent_allowed`; `Access Request.duration_seconds` is null for permanent membership (FR-023)
- [ ] T135 [P] [US7] Write `grant_team_test.go` with fakes: `Grant.prior_state` with `was_member = true` means the revert does not remove membership; `was_member = false` means it is removed; permanent membership is never reverted by the sweeper
- [ ] T136 [US7] Write `TestIntegrationTeamMembershipGrant` in `store_integration_test.go` (US7 scenarios 1–3)
- [ ] T137 [P] [US7] Write `public/app/features/accessRequests/pages/RequestAccessPage.team.test.tsx` covering: no justification required; the permanent option appears only when the policy allows it

### Implementation for User Story 7

- [ ] T138 [US7] Implement team membership validation and routing in `routing.go` and `service.go`: home is the team, approvers are the team admins, justification may be empty (`Access Request.justification`)
- [ ] T139 [US7] Implement the team applier and reverter in `grant.go` through the V-3 path (T006). Store `Grant.prior_state.was_member`. Remove membership on revert only if this grant added it (FR-017, US7 scenario 3). Cite `Grant.target_type` and `Grant.target_uid` for team targets
- [ ] T140 [P] [US7] Add a "Request to join" action on the team page in `public/app/features/teams/` (locate the page). It opens `RequestAccessPage` with `kind = team_membership`

**Checkpoint**: User Story 7 works. Team membership is granted, time-boxed, and reverted only when the grant added it.

---

## Phase 11: User Story 8 - Request access into another org (Priority: P3)

**Goal**: A link to a resource in another org shows the request page for the owning org. On approval the user joins that org with basic role None plus the requested access.

**Independent Test**: As a user who is a member of org A only, open a dashboard link in org B. Confirm the request page for org B appears. Approve. Confirm the user is a member of org B with role None and the requested access, and the link opens.

### Tests for User Story 8

- [ ] T141 [P] [US8] Write cross-org cases in `routing_test.go`: the request's `Access Request.org_id` is the owning org; creation is refused when `cross_org_enabled` is false (the 404 path); `Grant.kind = cross_org`
- [ ] T142 [US8] Write `TestIntegrationCrossOrgGrant` in `store_integration_test.go`: apply adds the org membership with role None; revert removes the membership only if the grant created it, and reverts the managed permission (US8 scenario 4)

### Implementation for User Story 8

- [ ] T143 [US8] Implement cross-org request creation in `routing.go` and `service.go`, gated by `cross_org_enabled`. The request is created in the owning org (`Access Request.org_id`, FR-004)
- [ ] T144 [US8] Decide and record in `research.md` how a non-member of the owning org gets a resource card. The design does not cover this. Implement a lookup that returns only card fields (title, folder path) and nothing else
- [ ] T145 [US8] Implement the cross-org applier and reverter in `grant.go`: `org.Service.AddOrgUser` with role None, recorded as `Grant.prior_state.created_org_membership`, plus the managed permission. Revert removes the org membership only if the grant created it (FR-004, US8 scenario 4)
- [ ] T146 [P] [US8] In `public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.ts`, `public/app/core/components/PageNotFound/EntityNotFound.tsx` and `public/app/features/dashboard/containers/DashboardPageError.tsx`, show the request page for the owning org when the link resolves to another org and `cross_org_enabled` is on. Otherwise keep the existing error (US8 scenario 3)

**Checkpoint**: User Story 8 works. Cross-org requests add the user to the owning org, and the revert removes only what the grant created.

---

## Phase 12: User Story 9 - Extend or end a grant (Priority: P3)

**Goal**: Fifteen minutes before a grant ends, the requester gets a reminder with Extend. Extending goes through approval again and moves the existing end time. Approvers can end a grant early.

**Independent Test**: Let a 30-minute grant approach its end. Confirm the reminder arrives 15 minutes before end with an Extend button. Click Extend, approve, and confirm the end time moves forward.

### Tests for User Story 9

- [ ] T147 [P] [US9] Add to `sweeper_test.go` (synctest): a reminder is sent once, 15 minutes before `Grant.end_at`, and `Grant.reminder_sent_at` prevents a duplicate (FR-025)
- [ ] T148 [US9] Write `TestIntegrationExtendGrant` in `store_integration_test.go`: an approved extension moves `Grant.end_at` with one grant row (`Grant.request_id` unique); a denied extension leaves the grant to end normally (US9 scenarios 2–3)

### Implementation for User Story 9

- [ ] T149 [US9] Implement the reminder in `sweeper.go`: email and in-app notice with an Extend action, once per grant, recorded in `Grant.reminder_sent_at`, and `reminder_sent` written to the timeline (FR-025)
- [ ] T150 [US9] Implement `POST /api/access-requests/{uid}/extend` in `service.go` and `pkg/api/accessrequests.go`: a new request with `Access Request.parent_request_id` set, same kind and target, approved again. Return 409 if the grant is not active and 422 if the new end exceeds policy (FR-024)
- [ ] T151 [US9] On approval of an extension, move `Grant.end_at` to the new end time and link it to the existing grant. No second grant row is created (FR-024, US9 scenario 2)
- [ ] T152 [P] [US9] Add the Extend action to the reminder and to `public/app/features/accessRequests/pages/AccessRequestDetail.tsx`, and the End early button for approvers and org admins (calls the revoke endpoint, US9 scenario 4)
- [ ] T153 [P] [US9] Write `AccessRequestDetail.test.tsx` cases: Extend is shown to the requester only; End early is shown to approvers and org admins only

**Checkpoint**: User Story 9 works. Grants can be extended through approval and ended early.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Improvements across stories, plus quality gates from quickstart.md

- [ ] T154 [P] Review `pkg/services/accessrequests/store.go` and handlers for string-built SQL, and for tokens, signing secrets or payloads in logs (AGENTS.md security; FR-032). Escape justification in the Slack message and in React output
- [ ] T155 [P] Verify every create, apply, revert and policy change writes a log line with source `accessrequests` (FR-041). Add any that are missing in `service.go`, `grant.go` and `policy.go`
- [ ] T156 Complete the metrics wiring (FR-042): `active_grants` gauge in `sweeper.go`, time-to-decision histogram by channel in `service.go`, and check labels stay bounded
- [ ] T157 [P] Add the Enterprise audit hook interface in `pkg/services/accessrequests/audit.go` with a no-op OSS implementation (FR-041)
- [ ] T158 [P] Add the daily pending-request digest for approvers in `pkg/services/accessrequests/digest.go`, driven by the sweeper (spec assumption, open question 4)
- [ ] T159 Run `make gen-go`, `make gen-feature-toggles`, and `make swagger-gen` if handlers gained swagger annotations. Commit the regenerated output
- [ ] T160 Run `make lint-go`, `go test -run TestAccessRequest ./pkg/services/accessrequests/... ./pkg/api/...`, and `make test-go-integration-postgres` and `make test-go-integration-mysql` (after `make devenv sources=postgres_tests,mysql_tests`)
- [ ] T161 Run `pnpm exec jest --no-watch public/app/features/accessRequests`, `pnpm typecheck`, `pnpm lint`, and `pnpm e2e:playwright e2e/access-requests/`
- [ ] T162 Walk through quickstart.md Scenarios A to I against a local Grafana and record the outcome of each in `specs/001-access-requests/quickstart.md` notes
- [ ] T163 [P] Document the `[access_requests]` settings and the feature toggle under `docs/sources/`, following `docs/AGENTS.md`. Find the existing configuration reference page first
- [ ] T164 Confirm no code comment contains a link and that comments explain only *why* (AGENTS.md comments rule)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3–12)**: Depend on Foundational
- **Polish (Final Phase)**: Depends on the stories being delivered

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Standalone for submission, and the resource card and routing it needs are in its own phase
- **US2 (P1)**: Depends on US1 (requests exist). Approval calls the grant applier from US3, so US2 and US3 must merge together before approval is useful
- **US3 (P1)**: Depends on US2 (approval triggers apply)
- **US4 (P2)**: Depends on US2 (decisions) and US3 (grants applied from Slack approval)
- **US5 (P2)**: Depends on US1 (submission), US3 (grant apply), and T113 (PolicyEditor, created here)
- **US6 (P2)**: Depends on US3 (role applier) and T016 (`roleElevationEnabled`)
- **US10 (P2)**: Depends on US1 (policy read) and extends `PolicyEditor.tsx` from US5. Its settings are used by US6
- **US7 (P3)**: Depends on US2 (decisions) and US3 (grant reverter pattern)
- **US8 (P3)**: Depends on US3 (grant applier) and US7 (team and org membership patterns)
- **US9 (P3)**: Depends on US3 (grants and sweeper)

### Within Each User Story

- Tests are written first and fail before implementation
- Validation and routing before service logic, service before handlers, backend before frontend
- Story complete before the next priority starts

### Parallel Opportunities

- Phase 2 verification tasks T004–T011 are read-only and can run in parallel
- Within each story, tasks marked [P] touch different files
- Frontend tasks (PR 2) can start once the matching backend endpoints from the same story exist

---

## Parallel Example: User Story 1

```bash
# Tests in parallel (different files):
Task: "Write pkg/services/accessrequests/validation_test.go (T031)"
Task: "Write pkg/services/accessrequests/home_test.go (T032)"
Task: "Write public/app/features/accessRequests/pages/RequestAccessPage.test.tsx (T036)"

# Components in parallel:
Task: "Create ResourceCard.tsx (T046)"
Task: "Render request page for folder and data source in EntityNotFound.tsx (T051)"
```

---

## Implementation Strategy

### MVP First (User Stories 1, 2 and 3)

US1 alone ends at "pending", so it does not deliver access. The smallest deliverable is US1, US2 and US3 together (Phases 1–5). US1 is the first increment to review, US2 and US3 complete the P1 set. Stop there and validate with quickstart Scenarios A, B and C.

### Incremental Delivery

1. Phases 1–2: foundation (backend PR 1 begins)
2. Phases 3–5: US1, US2, US3 (P1 MVP)
3. Phases 6–9: US4, US5, US6, US10 (P2)
4. Phases 10–12: US7, US8, US9 (P3)
5. Final Phase: polish, quality gates, quickstart walkthrough

### Frontend and Backend Split

- Backend tasks (PR 1, behind the toggle): T001–T030, all `pkg/` tasks, and the `conf/` task
- Frontend tasks (PR 2): `public/`, `e2e/` and `packages/` tasks, landing after the API they call

---

## Notes

- [P] tasks = different files, no dependency on an incomplete task
- [Story] label maps each task to its user story for traceability
- Each story is completable and testable on its own
- Verify tests fail before implementing
- Decisions made without a reviewer (recorded here):
  - Tests are included (plan Testing section and AGENTS.md require them)
  - `data-model.md` lacks storage for the Slack message reference and the per-org switches. T015 and T016 add them, and the data model must be updated in the same change
  - The request page for a non-member of the owning org (US8) is a new design point. T144 records its decision in research.md
  - The org settings page (T133) is added beyond the plan's file list, because FR-037 needs a UI for org admins
  - The sweeper reverts a grant after 5 consecutive failures reported to an org admin (T080). The spec leaves N open
