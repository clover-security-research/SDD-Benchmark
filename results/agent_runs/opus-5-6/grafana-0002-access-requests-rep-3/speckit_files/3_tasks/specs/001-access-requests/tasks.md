---
description: "Task list for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. SC-004 to SC-006 are defined by tests, plan.md has a Testing section, and `AGENTS.md` requires tests for new functionality.

**Organization**: Tasks are grouped by user story, in the priority order of spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks in the same group (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 to US9)
- **R1 to R12** refer to sections of research.md. **FR** and **SC** refer to spec.md
- "Constraints" lists fields whose rules are defined in `data-model.md`, written as `table.field`. Read the rule there; it is not repeated here

## Path conventions

- `AR/` is short for `pkg/services/accessrequests/`, and `FE/` for `public/app/features/access-requests/`. All other paths are from the repository root
- Go tests sit next to the code as `*_test.go`. Tests that need the database matrix are named `TestIntegrationAccessRequests*`. Use `testing/synctest` instead of sleeps
- Backend and frontend tasks are listed under separate headings because they must ship in separate PRs, backend first
- Do not push or open a PR without human approval

## Decisions made while writing these tasks

Nobody was available to confirm these. They fill gaps in the design documents without changing them.

| # | Decision | Reason |
|---|---|---|
| 1 | The smallest releasable increment is US1 **and** US2, not US1 alone | plan.md forbids enabling the toggle before ending and side effects work |
| 2 | Policy storage and lookup are foundational. US3 tests save policies through the store; the policy API and editor are in US4 | Routing in US1 already needs the lookup, and US3 stays testable without US4 |
| 3 | Role elevation from the org home (org admins decide) is built in US2 through the API. Folder delegation, on-call and all elevation UI are in US3 | US2 must prove that elevations end correctly |
| 4 | The sweeper finds deleted dashboards, folders and data sources by checking that targets still exist | Only data sources publish a deletion event today |
| 5 | After a role elevation starts, the frontend does a full page load instead of only reloading permissions | The org role and menus are in the boot data |
| 6 | For incoming-webhook contact points, the outcome is posted as a second message | FR-037 needs the outcome shown, and webhook messages cannot be edited |
| 7 | `slack.fingerprint` is added to the policy `GET` response | `POST /confirm-slack` refers to it, but the example response leaves it out |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and package skeleton

- [ ] T001 Add the `accessRequests` toggle to `pkg/services/featuremgmt/registry.go` as described in contracts/configuration.md, then run `make gen-feature-toggles`
- [ ] T002 [P] Add `[access_requests]` to `conf/defaults.ini` and `conf/sample.ini`, and parse it in a new `pkg/setting/setting_access_requests.go` called from `pkg/setting/setting.go`. Clamp out-of-range values with a warning, following contracts/configuration.md. Test defaults and every clamp in `pkg/setting/setting_access_requests_test.go`
- [ ] T003 [P] Create `AR/errors.go` with `errutil` errors for every `messageId` in contracts/http-api.md, under the `accessrequests.` prefix
- [ ] T004 [P] Add owners for `AR/`, `FE/`, `pkg/tests/api/accessrequests/`, `e2e-playwright/various-suite/access-requests.spec.ts` and the new docs folder to `.github/CODEOWNERS`, using the team that owns access control

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, standing access, role overlay and grant roles. Backend only

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Have Access Control review the [decisions to confirm](./research.md#decisions-to-confirm) first

### Data

- [ ] T005 Create `pkg/services/sqlstore/migrations/accessrequests_mig.go`, call it from `pkg/services/sqlstore/migrations/migrations.go` whether or not the feature is on, and add the request, decision and event tables with their indexes. Constraints: `data-model.md` → `access_request.id`, `access_request.uid`, `access_request.org_id`, `access_request.requester_id`, `access_request.kind`, `access_request.target_kind`, `access_request.target_uid`, `access_request.level`, `access_request.duration_seconds`, `access_request.justification`, `access_request.home_kind`, `access_request.home_uid`, `access_request.summary`, `access_request.state`, `access_request.version`, `access_request.requester_is_member`, `access_request.deliverable`, `access_request.extends_grant_id`, `access_request.on_call_check`, `access_request.slack_contact_point_uid`, `access_request.slack_channel`, `access_request.slack_message_ts`, `access_request.slack_fingerprint`, `access_request.created_at`, `access_request.expires_at`, `access_request.closed_at`, `access_request.pending_key`, `access_request_decision.id`, `access_request_decision.request_id`, `access_request_decision.actor_kind`, `access_request_decision.actor_id`, `access_request_decision.outcome`, `access_request_decision.channel`, `access_request_decision.reason`, `access_request_decision.created_at`, `access_request_event.id`, `access_request_event.request_id`, `access_request_event.type`, `access_request_event.actor_kind`, `access_request_event.actor_id`, `access_request_event.channel`, `access_request_event.details`, `access_request_event.created_at`
- [ ] T006 Add the grant and side effect tables with their indexes to `pkg/services/sqlstore/migrations/accessrequests_mig.go`. Constraints: `data-model.md` → `access_grant.id`, `access_grant.uid`, `access_grant.request_id`, `access_grant.org_id`, `access_grant.user_id`, `access_grant.kind`, `access_grant.target_kind`, `access_grant.target_uid`, `access_grant.level`, `access_grant.state`, `access_grant.permanent`, `access_grant.added_org_membership`, `access_grant.membership_claim`, `access_grant.starts_at`, `access_grant.ends_at`, `access_grant.state_changed_at`, `access_grant.end_reason`, `access_grant.ended_by`, `access_grant.attempts`, `access_grant.next_attempt_at`, `access_grant.last_error`, `access_grant.reminded_at`, `access_grant_side_effect.id`, `access_grant_side_effect.uid`, `access_grant_side_effect.grant_id`, `access_grant_side_effect.org_id`, `access_grant_side_effect.actor_id`, `access_grant_side_effect.kind`, `access_grant_side_effect.subject_kind`, `access_grant_side_effect.subject_id`, `access_grant_side_effect.object_kind`, `access_grant_side_effect.object_id`, `access_grant_side_effect.before_value`, `access_grant_side_effect.after_value`, `access_grant_side_effect.state`, `access_grant_side_effect.closed_by`, `access_grant_side_effect.created_at`, `access_grant_side_effect.closed_at`, `access_grant_side_effect.last_error`
- [ ] T007 Add the policy, org settings and Slack connection tables with their indexes to `pkg/services/sqlstore/migrations/accessrequests_mig.go`. Constraints: `data-model.md` → `access_policy.id`, `access_policy.org_id`, `access_policy.home_kind`, `access_policy.home_uid`, `access_policy.version`, `access_policy.approvers`, `access_policy.required_approvals`, `access_policy.max_duration`, `access_policy.default_duration`, `access_policy.allowed_kinds`, `access_policy.contact_point_uid`, `access_policy.slack_confirmed_fingerprint`, `access_policy.slack_confirmed_by`, `access_policy.on_call_source`, `access_policy.on_call_secrets`, `access_policy.allow_permanent_membership`, `access_policy.elevation_delegation`, `access_policy.elevation_on_call_secrets`, `access_policy.created_by`, `access_policy.updated_by`, `access_policy.created_at`, `access_policy.updated_at`, `access_org_settings.org_id`, `access_org_settings.enabled`, `access_org_settings.elevation_enabled`, `access_org_settings.cross_org_enabled`, `access_org_settings.updated_by`, `access_org_settings.updated_at`, `access_slack_connection.org_id`, `access_slack_connection.contact_point_uid`, `access_slack_connection.signing_secret`, `access_slack_connection.set_by`, `access_slack_connection.updated_at`
- [ ] T008 Create `AR/models.go` with the row types, enums, commands and queries for all eight tables, and `AR/accessrequests.go` with the `Service`, `AuditRecorder` (no-op default) and feature-availability types from contracts/internal-interfaces.md. Every enum value comes from data-model.md (depends on T007)
- [ ] T009 Create `AR/accessrequestsimpl/store.go`: inserts, reads by UID, filtered lists, event inserts, and compare-and-set state changes for requests and grants as in R7. Constraints: `data-model.md` → `access_request.state`, `access_request.version`, `access_request.pending_key`, `access_grant.state`, `access_grant.state_changed_at`, `access_grant.request_id`. Cover the unique indexes and concurrent updates in `AR/accessrequestsimpl/store_test.go` on the database matrix (depends on T008)
- [ ] T010 [P] Create `AR/accessrequestsimpl/policy_store.go`: read, save and delete policies with a version check, encrypt secrets with `secrets.Service`, and read org settings with defaults when no row exists. Constraints: `data-model.md` → `access_policy.version`, `access_policy.on_call_secrets`, `access_policy.elevation_on_call_secrets`, `access_org_settings.enabled`, `access_org_settings.elevation_enabled`, `access_org_settings.cross_org_enabled`. Test in `policy_store_test.go` (depends on T008)
- [ ] T011 [P] Add the three encrypted columns to key rotation and rollback in `pkg/services/secrets/migrator/migrator.go`, with a test. Constraints: `data-model.md` → `access_policy.on_call_secrets`, `access_policy.elevation_on_call_secrets`, `access_slack_connection.signing_secret` (depends on T007)

### Effective role (R1)

- [ ] T012 Create the leaf package `AR/elevation/` with the `Resolver` from contracts/internal-interfaces.md. It depends only on the database, ignores the toggle and settings, and falls back to the standing role on error. Constraints: `data-model.md` → `access_grant.state`, `access_grant.ends_at`, `access_grant.kind`, `access_grant.level`. Test overlaps, expiry, non-members and database errors in `AR/elevation/elevation_test.go` (depends on T006)
- [ ] T013 Apply the resolver after both the Kubernetes and legacy lookups in `GetSignedInUser` in `pkg/services/user/userimpl/user.go`, and carry the elevation's end time in `pkg/services/user/identity.go`. Test both lookups in `pkg/services/user/userimpl/user_test.go` (depends on T012)
- [ ] T014 Carry the end time through `pkg/services/authn/identity.go` and `pkg/services/authn/authnimpl/sync/user_sync.go`. Add a regression test that an effective role is never written to `org_user.role` during sign-in, which depends on the hook order in R1 (depends on T013)
- [ ] T015 Limit ID token lifetime and cache time for elevated users in `pkg/services/auth/idimpl/service.go` as in R6, with tests in `service_test.go` (depends on T014)
- [ ] T016 [P] Use the effective role in `pkg/services/authz/rbac/store/basic_role_query.sql` and `pkg/services/authz/rbac/store/permission_store.go`, and update the golden files in `pkg/services/authz/rbac/store/testdata/` (depends on T012)
- [ ] T017 [P] Use the effective role in `basicRoleAssignsSQL` and `GetUsersBasicRoles` in `pkg/services/accesscontrol/database/database.go`, with tests (depends on T012)
- [ ] T018 [P] Use the effective role for basic role bindings in `pkg/services/accesscontrol/dualwrite/collectors.go`, with tests (depends on T012)
- [ ] T019 Search `pkg/` for every other reader of `org_user.role`. Fix any that turns the role into authority, and record the ones that only display or count it in R1 of `specs/001-access-requests/research.md` (depends on T013, T016, T017, T018)

### Grant roles and standing access (R2, R4)

- [ ] T020 Add the `accessrequest:` role prefix to `pkg/services/accesscontrol/roles.go`, and load it through `OSSRolesPrefixes` in `pkg/services/accesscontrol/acimpl/service.go` and the prefix list in `pkg/services/authz/rbac/legacypermissions/loader.go`, with tests in both packages
- [ ] T021 Add the optional `GrantPermissionsService` interface to `pkg/services/accesscontrol/accesscontrol.go` and implement it in `pkg/services/accesscontrol/resourcepermissions/service.go` and `store.go`. Both methods can safely be repeated, and neither touches the managed role. Test in `store_test.go` that a standing View survives setting and removing an Edit grant (depends on T020)
- [ ] T022 Add `StandingOnly` to `accesscontrol.Options` and `GetUserPermissionsQuery` in `pkg/services/accesscontrol/models.go`. Support it in `pkg/services/accesscontrol/acimpl/service.go` and `pkg/services/accesscontrol/database/database.go`: skip the cache, grant roles and elevations, with tests (depends on T020, T017)
- [ ] T023 Create `AR/accessrequestsimpl/standing.go` with the `StandingResolver` and its three questions from R4, always reading from the database. Ignore time-boxed team memberships and open side effects. Constraints: `data-model.md` → `access_grant.membership_claim`, `access_grant_side_effect.state`, `access_grant_side_effect.subject_kind`, `access_grant_side_effect.subject_id`. In `standing_test.go`, cover temporary admins, colleagues given access by one, service accounts, disabled users and anonymous users (depends on T022, T009)

### Caches, identity and wiring

- [ ] T024 [P] Add a method that clears one user's cached grants, denials, teams and basic role to `pkg/services/authz/rbac/service.go` and `cache.go`, with tests in `cache_test.go`
- [ ] T025 Create `AR/accessrequestsimpl/cache_watcher.go`: every 5 s on every instance, find changed grants and clear those users' caches in `acimpl` and the embedded AuthZ service (R6). Constraints: `data-model.md` → `access_grant.state_changed_at`. Test with `synctest`, including two changes in the same second (depends on T024, T009)
- [ ] T026 [P] Create `AR/accessrequestsimpl/audit.go`: structured logs with `logger=accessrequests` plus the `AuditRecorder`, recording actor, target and result. Test that keys, tokens and header values never appear (depends on T008)
- [ ] T027 [P] Create `AR/accessrequestsimpl/text.go`: clean user text for email and Slack as in "Untrusted text" in R12, and strip credentials from URLs. Test links, mentions, control and bidirectional characters in `text_test.go`
- [ ] T028 Create `AR/accessrequestsimpl/service.go` with `ProvideService` and the availability check: toggle, instance setting, org setting, `StandingOnly` support, and `zanzanaNoLegacyClient` (R12). Ending grants must not depend on it. Add fakes in `AR/accessrequeststest/` (depends on T023, T010, T026, T002, T001)
- [ ] T029 [P] Declare `accessrequests:read`, `accessrequests:decide` and `accesspolicies:write` with the default holders in contracts/http-api.md in `AR/api/accesscontrol.go`, including basic role `None`
- [ ] T030 Register the service, leaf packages and cache watcher in `pkg/server/wire_core.go`, the OSS-only defaults in `pkg/server/wireext/oss.go`, and background services in `pkg/registry/backgroundsvcs/background_services.go`, then run `make gen-go` (depends on T028, T025, T029, T012)

**Checkpoint**: Grafana builds and behaves as before. A grant row inserted by hand raises the user's effective role until its end time, and nothing writes `org_user.role`

---

## Phase 3: User Story 1 - Request access from a link and get it approved (Priority: P1) 🎯 MVP, part 1

**Goal**: A blocked user requests access to a dashboard or folder, an owner approves it in Grafana or from the email link, and the target opens

**Independent Test**: Quickstart scenario 1, with one restricted dashboard, a viewer and a folder admin, and no org admin involved

### Tests for User Story 1 ⚠️

> Write these first and check that they fail

- [ ] T031 [P] [US1] API integration tests for preview, create, get, list, cancel and decision in `pkg/tests/api/accessrequests/requests_test.go`, covering every status and `messageId` in contracts/http-api.md that applies to members, plus refused callers (FR-003) and 404 for requests the caller may not see
- [ ] T032 [P] [US1] Database matrix tests in `AR/accessrequestsimpl/decide_test.go`: simultaneous decisions give one outcome and one grant, own request refused, the same person counts once, an approver who lost their rights is not counted, any denial closes the request
- [ ] T033 [P] [US1] Disclosure test in `pkg/tests/api/accessrequests/disclosure_test.go`: plant marker values in every approver-only field and check that no requester response or email contains them (SC-006)

### Backend for User Story 1

- [ ] T034 [P] [US1] Create `AR/accessrequestsimpl/home.go`: look up dashboard, folder and data source targets, work out the home, and reject a stated home that does not match (FR-015, FR-016). Constraints: `data-model.md` → `access_request.target_kind`, `access_request.home_kind`, `access_request.home_uid`. Test in `home_test.go`
- [ ] T035 [P] [US1] Create `AR/accessrequestsimpl/policy.go`: find the effective policy using the lookup rules in the `access_policy` section of data-model.md, and apply the instance limits. Constraints: `data-model.md` → `access_policy.max_duration`, `access_policy.default_duration`, `access_policy.allowed_kinds`, `access_policy.required_approvals`. Test each lookup level in `policy_test.go`
- [ ] T036 [US1] Create `AR/accessrequestsimpl/approvers.go`: expand named users and teams, default to standing Admin holders on the home, fall back to org admins, always leave out the requester, and return `no-approver` when nobody is left (FR-017, FR-018). Constraints: `data-model.md` → `access_policy.approvers`. Test in `approvers_test.go` (depends on T035, T034)
- [ ] T037 [P] [US1] Create `AR/accessrequestsimpl/summary.go` to build the approver summary (FR-012), with credentials removed before it is stored. Constraints: `data-model.md` → `access_request.summary`. Test in `summary_test.go`
- [ ] T038 [US1] Create `AR/accessrequestsimpl/view.go` with separate requester and approver response types and filtered timelines. A requester always gets the requester view. Constraints: `data-model.md` → `access_request_event.details` (depends on T036, T037)
- [ ] T039 [US1] Add preview, create, cancel, get and list for resource requests by members to `AR/accessrequestsimpl/service.go`: validation, limits from R12, already-has-access check, one pending request, and events. Non-members get 404 for now. Offer data sources only when `GrantPermissionsService` is available. Constraints: `data-model.md` → `access_request.requester_id`, `access_request.kind`, `access_request.level`, `access_request.duration_seconds`, `access_request.justification`, `access_request.pending_key`, `access_request.expires_at`. Test in `service_test.go` (depends on T038)
- [ ] T040 [US1] Create `AR/accessrequestsimpl/decide.go` with the single `Decide` function in step 3 of "How a request flows" in plan.md. The approval creates an `applying` grant in the same transaction. Constraints: `data-model.md` → `access_request_decision.actor_kind`, `access_request_decision.actor_id`, `access_request_decision.outcome`, `access_request_decision.channel`, `access_request_decision.reason`, `access_grant.request_id` (depends on T039)
- [ ] T041 [US1] Create `AR/accessrequestsimpl/apply.go`: one applier per kind, starting with resource access through `SetGrantPermission`. Take only a grant ID, reload and compare the approved request, use the `access-requests` service identity, and set the window only on success. On failure, record it and set the next attempt. Constraints: `data-model.md` → `access_grant.starts_at`, `access_grant.ends_at`, `access_grant.attempts`, `access_grant.next_attempt_at`, `access_grant.last_error`. Test mismatches, repeats and retries in `apply_test.go` (depends on T040)
- [ ] T042 [P] [US1] Create `emails/templates/access_request_new.{mjml,txt}` and `access_request_decided.{mjml,txt}`, and build them into `public/emails/` with the steps in `emails/README.md`
- [ ] T043 [US1] Create `AR/accessrequestsimpl/notify.go`: email each approver except the requester, and email the requester on a denial or once access is applied. Links use the URLs in contracts/configuration.md. Send after the transaction; a failure is logged and never blocks (FR-047). Test in `notify_test.go` (depends on T041, T042, T027)
- [ ] T044 [P] [US1] Create `AR/accessrequestsimpl/metrics.go` with the request counter and decision histogram from the Monitoring section of data-model.md, using an injected registerer as in `contribute/backend/instrumentation.md`
- [ ] T045 [US1] Create `AR/accessrequestsimpl/sweeper.go` using `serverlock`: expire old pending requests, retry `applying` grants, and cancel requests whose target or requester is gone or disabled. Wake as in R6. Constraints: `data-model.md` → `access_request.expires_at`, `access_request.closed_at`, `access_grant.next_attempt_at`. Register it in `pkg/registry/backgroundsvcs/background_services.go`. Test with `synctest` (depends on T041)
- [ ] T046 [US1] Create `AR/api/api.go` and `AR/api/models.go` with preview, create, get, list, cancel and decision, strict JSON decoding, the human-only check, the preview rate limit, the feature-off behaviour, and Swagger annotations. Run `make gen-go` (depends on T043, T044, T045)

### Frontend for User Story 1 (separate PR)

- [ ] T047 [US1] Create the RTK Query endpoints and types in `FE/api/accessRequestsApi.ts`, and register them in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts` (depends on T046)
- [ ] T048 [P] [US1] Add versioned selectors for the request, review and inbox pages to `packages/grafana-e2e-selectors/src/selectors/pages.ts`
- [ ] T049 [P] [US1] Build `FE/request/RequestAccessPage.tsx`, `RequestAccessForm.tsx` and `RequestStatus.tsx` following "Request page" in contracts/ui.md: fall back to the original error, poll, and open the target only once it loads. Test each state in `RequestAccessPage.test.tsx` (depends on T047, T048)
- [ ] T050 [P] [US1] Build `FE/review/ReviewRequest.tsx` and `Timeline.tsx` following "Approver page" in contracts/ui.md. Render user text as plain text only. In `ReviewRequest.test.tsx`, include the 409 case and check that `?action=approve` does nothing (depends on T047, T048)
- [ ] T051 [P] [US1] Build `FE/inbox/AccessRequestsPage.tsx` with the "My requests" and "To review" lists, and test it in `AccessRequestsPage.test.tsx` (depends on T047, T048)
- [ ] T052 [US1] Add `/access-requests` and `/access-requests/:uid` to `public/app/routes/routes.tsx`, showing the request or approver view from the response (depends on T049, T050, T051)
- [ ] T053 [US1] Add the inbox link with pending count to `public/app/core/components/AppChrome/TopBar/SingleTopBarActions.tsx`, following contracts/ui.md, with tests in `SingleTopBarActions.test.tsx` (depends on T052)
- [ ] T054 [P] [US1] Show `RequestAccessPage` for 403 and 404 in `public/app/features/dashboard/containers/DashboardPageError.tsx`, with the exceptions in contracts/ui.md. Test that nothing changes with the toggle off (depends on T049)
- [ ] T055 [P] [US1] Handle the folder query's error in `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx`, with tests in `BrowseDashboardsPage.test.tsx` (depends on T049)
- [ ] T056 [P] [US1] Show the request page for load errors in `public/app/features/datasources/components/EditDataSource.tsx` when data source requests are available, with tests in `EditDataSource.test.tsx` (depends on T049)
- [ ] T057 [US1] Playwright test for the whole story in `e2e-playwright/various-suite/access-requests.spec.ts`, with the toggle and setting enabled for that run (depends on T052, T054)

**Checkpoint**: Quickstart scenario 1 passes. Do not enable the toggle for anyone yet

---

## Phase 4: User Story 2 - Access ends on its own (Priority: P1) 🎯 MVP, part 2

**Goal**: Every grant ends on time or when revoked. The user keeps exactly their standing access, and anything created through the grant ends with it

**Independent Test**: Quickstart scenarios 2 and 3. Compare the user with a twin who never had the grant. Later kinds join this comparison in US6, US7 and US8

### Tests for User Story 2 ⚠️

- [ ] T058 [P] [US2] Twin comparison tests in `pkg/tests/api/accessrequests/ending_test.go` (SC-004) for resource and elevation grants: compare permissions, role, teams and orgs. Include overlaps, standing changes during the window, a restart at the end time and the feature turned off
- [ ] T059 [P] [US2] Table-driven tests in `pkg/tests/api/accessrequests/side_effects_test.go` with one case for each write path in the R5 table, on both the legacy and Kubernetes paths. Each checks that the access ends, that a kept one stays, and that a write is refused when recording fails
- [ ] T060 [P] [US2] Tests in `pkg/tests/api/accessrequests/authority_test.go` that a temporary admin, and a colleague they gave access to, cannot decide, revoke or keep side effects (FR-023), and that a temporary admin is never counted as the last org admin

### Ending grants (backend)

- [ ] T061 [US2] Support `role_elevation` with the org as home in `AR/accessrequestsimpl/service.go` and `apply.go`: only standing org admins decide, it is refused when turned off for the org or when an identity provider controls the role, and applying only activates the grant. Constraints: `data-model.md` → `access_request.level`, `access_request.home_kind`, `access_org_settings.elevation_enabled`. Test in `apply_test.go`
- [ ] T062 [US2] Create `AR/accessrequestsimpl/end.go` with the five repeatable steps under "Ending a grant" in data-model.md, calling a side effect reverter in step 3. Constraints: `data-model.md` → `access_grant.state`, `access_grant.end_reason`, `access_grant.ended_by`, `access_grant.attempts`, `access_grant.next_attempt_at`, `access_grant.last_error`. In `end_test.go`, fail each step once and check that the retry finishes
- [ ] T063 [US2] Add revoke and give up to `AR/accessrequestsimpl/end.go`. Approvers and org admins must qualify through standing access; requesters may end only their own. An `applying` grant can be withdrawn. An early end sets the request to `revoked` (depends on T062)
- [ ] T064 [US2] Extend `AR/accessrequestsimpl/sweeper.go` to end due grants, retry `ending` ones, and end grants whose user is disabled or gone or whose target no longer exists. Keep it running with the feature off. Constraints: `data-model.md` → `access_grant.ends_at`, `access_grant.next_attempt_at`. Use `synctest` for timing, a restart and two instances (depends on T062)
- [ ] T065 [P] [US2] Call `EndForRemovedMember` in the same transaction when a member is removed, in `pkg/services/org/orgimpl/store.go` and in the Kubernetes path in `pkg/registry/apis/iam/legacy/user.go`. Test that adding the user back does not restore an elevation
- [ ] T066 [P] [US2] Clean up when an owner is deleted, following "Retention and deletion" in data-model.md: use the registrars in `pkg/services/org/orgdelete/delete.go` and `pkg/services/team/teamdelete/delete.go`, the data source deletion event, and user deletion in `pkg/services/user/userimpl/user.go`. Put the handlers in `AR/accessrequestsimpl/deletion.go`, with tests in `deletion_test.go`
- [ ] T067 [P] [US2] Create `emails/templates/access_request_ended.{mjml,txt}`, build it into `public/emails/`, and notify the requester of early revocation from `AR/accessrequestsimpl/notify.go`

### Access created with a grant (backend, R5)

- [ ] T068 [US2] Create the leaf package `AR/guard/` with `Guard`, `AccessWrite` and `ObjectRef` from contracts/internal-interfaces.md, plus a holder connected at startup. Until connected, refuse writes by users with an active grant. Test in `AR/guard/guard_test.go`
- [ ] T069 [US2] Create `AR/accessrequestsimpl/side_effects.go`, implementing `Guard` with every rule in R5: fail closed with 503, follow the chain, supersede, move between overlapping grants, and settle old intents. Constraints: `data-model.md` → `access_grant_side_effect.kind`, `access_grant_side_effect.state`, `access_grant_side_effect.actor_id`, `access_grant_side_effect.before_value`, `access_grant_side_effect.after_value`, `access_grant_side_effect.created_at`. Test each rule in `side_effects_test.go` (depends on T068)
- [ ] T070 [US2] Add the reverter and "keep" to `AR/accessrequestsimpl/side_effects.go`: undo only increases that still have the value the holder set; disable service accounts, then revoke their tokens. Constraints: `data-model.md` → `access_grant_side_effect.closed_by`, `access_grant_side_effect.closed_at`, `access_grant_side_effect.last_error`. Call it from `end.go` and connect the guard in `pkg/server/wire_core.go`, then run `make gen-go` (depends on T069, T062)
- [ ] T071 [P] [US2] Call the guard for resource permission writes, including default creator permissions, in `pkg/services/accesscontrol/resourcepermissions/service.go` (depends on T068)
- [ ] T072 [P] [US2] Call the guard in `pkg/registry/apis/iam/resourcepermission/storage_backend.go` (depends on T068)
- [ ] T073 [P] [US2] Call the guard for adding members and changing roles in `pkg/services/org/orgimpl/org.go` and `pkg/registry/apis/iam/user/store.go` (depends on T068)
- [ ] T074 [P] [US2] Call the guard for creating invitations in `pkg/services/temp_user/tempuserimpl/temp_user.go`. Attribute the membership created on acceptance to the same grant in `applyUserInvite` in `pkg/api/org_invite.go` (depends on T068)
- [ ] T075 [P] [US2] Call the guard for creating teams and adding or raising members in `pkg/services/team/teamimpl/team.go`, `pkg/registry/apis/iam/team/store.go`, `pkg/registry/apis/iam/team/rest_add_member.go` and `pkg/registry/apis/iam/teambinding/store.go` (depends on T068)
- [ ] T076 [P] [US2] Call the guard for creating, enabling and changing service accounts and creating tokens in `pkg/services/serviceaccounts/manager/service.go`, `pkg/registry/apis/iam/serviceaccount/store.go` and `pkg/registry/apis/iam/serviceaccounttoken/rest_tokens.go` (depends on T068)
- [ ] T077 [US2] Search `pkg/` for other code that writes `permission`, `user_role`, `org_user`, `team_member`, `temp_user` or service account rows for a signed-in user. Guard each one and add a case to `pkg/tests/api/accessrequests/side_effects_test.go`; note anything left out on purpose in R5 of `specs/001-access-requests/research.md` (depends on T071, T072, T073, T074, T075, T076)

### API and monitoring (backend)

- [ ] T078 [US2] Add revoke, keep and the `overdue=true` filter to `AR/api/api.go`, and return `grant` and `sideEffects` as in contracts/http-api.md. These and listing grants keep working with the feature off while grants exist (depends on T063, T070, T064)
- [ ] T079 [P] [US2] Add the active and overdue gauges, read from the database, to `AR/accessrequestsimpl/metrics.go`. "Overdue" is defined under the `access_grant` states in data-model.md

### Frontend for User Story 2 (separate PR)

- [ ] T080 [US2] Add revoke and give up with confirmation, the grant's window, and overdue and failed states to `FE/review/ReviewRequest.tsx` and `FE/request/RequestStatus.tsx`, with tests (depends on T078, T052)
- [ ] T081 [US2] Build `FE/review/SideEffects.tsx` with the list and **Keep** for org admins, and show the FR-029 notice where contracts/ui.md asks for it, with tests in `SideEffects.test.tsx` (depends on T080)
- [ ] T082 [P] [US2] Add an overdue filter for org admins to `FE/inbox/AccessRequestsPage.tsx`, with tests (depends on T078, T051)

**Checkpoint**: Quickstart scenarios 1 to 3 pass. This is the smallest increment that is safe to enable

---

## Phase 5: User Story 3 - Incident elevation for on-call responders (Priority: P2)

**Goal**: A responder requests Editor from a dashboard and gets it within seconds if on call; otherwise people decide

**Independent Test**: Save a delegated policy through the store with a test on-call source, then submit once on call and once off call. Quickstart scenario 4

### Tests for User Story 3 ⚠️

- [ ] T083 [P] [US3] API integration tests in `pkg/tests/api/accessrequests/elevation_test.go`: with and without delegation, Admin always needing a standing org admin, a dashboard the requester cannot view, unverified email, and each on-call failure falling back to people
- [ ] T084 [P] [US3] Client tests in `AR/oncall/client_test.go` for every rule in R9: blocked addresses including IPv4-mapped forms, DNS changes, cross-host redirects, proxy variables, timeout and size limit

### Backend for User Story 3

- [ ] T085 [US3] Create the restricted HTTP client in `AR/oncall/client.go` as in R9
- [ ] T086 [P] [US3] Add the Grafana IRM source in `AR/oncall/irm.go`, with tests (depends on T085)
- [ ] T087 [P] [US3] Add the PagerDuty source in `AR/oncall/pagerduty.go`, with tests (depends on T085)
- [ ] T088 [P] [US3] Add the Opsgenie source in `AR/oncall/opsgenie.go`, with tests (depends on T085)
- [ ] T089 [P] [US3] Add the custom source in `AR/oncall/custom.go` with plain JSONPath only, with tests that filters and scripts are rejected (depends on T085)
- [ ] T090 [US3] Create `AR/oncall/oncall.go`: pick the source, decrypt its secrets, cache answers for up to `oncall_cache_ttl` without caching errors, match emails exactly ignoring case, and count errors by source. Constraints: `data-model.md` → `access_policy.on_call_source`, `access_policy.on_call_secrets`, `access_policy.elevation_on_call_secrets`. Add the error counter to `AR/accessrequestsimpl/metrics.go` (depends on T086, T087, T088, T089)
- [ ] T091 [P] [US3] Create `AR/accessrequestsimpl/verified_email.go` with the verified and unique email rules in R10, with tests per sign-in module in `verified_email_test.go`
- [ ] T092 [US3] Support elevation from a dashboard in `AR/accessrequestsimpl/home.go`, `approvers.go` and `service.go`: the home is the dashboard's folder, the requester must be able to view the dashboard, and folder approvers count only under a delegation (FR-016, FR-019, FR-020). Support `for=role_elevation` in preview. Constraints: `data-model.md` → `access_policy.elevation_delegation`
- [ ] T093 [US3] Run the on-call check at submission in `AR/accessrequestsimpl/service.go`, outside any transaction and for members only. If on call, record the `on_call` decision and apply at once; otherwise notify people. Never for the Admin role. Constraints: `data-model.md` → `access_request.on_call_check`, `access_request_decision.actor_kind`, `access_request_decision.channel`, `access_request_event.type` (depends on T090, T091, T092)

### Frontend for User Story 3 (separate PR)

- [ ] T094 [US3] Build `FE/request/RequestElevationDrawer.tsx` with role, duration, justification and the FR-029 notice, and do a full page load once the elevation is active. Test in `RequestElevationDrawer.test.tsx` (depends on T093, T081)
- [ ] T095 [US3] Add **Request elevation** to the dashboard **⋯** menu in `public/app/features/dashboard-scene/scene/NavToolbarActions.tsx` and `public/app/features/dashboard-scene/scene/new-toolbar/Actions.tsx`, hidden when unavailable, with tests for both toolbars (depends on T094)
- [ ] T096 [P] [US3] Add **Request elevation** to `FE/inbox/AccessRequestsPage.tsx`, using the org as home, with tests (depends on T094)

**Checkpoint**: Quickstart scenario 4 passes with a policy saved through the store. Owners can set delegations themselves once US4 is done

---

## Phase 6: User Story 4 - Set an approval policy (Priority: P2)

**Goal**: Owners set approvers, limits, notifications and on-call sources, and org admins control elevation delegation

**Independent Test**: Set a policy on a folder, then submit requests for it and a subfolder and check routing and limits. Quickstart scenario 5 covers the address limits

### Tests for User Story 4 ⚠️

- [ ] T097 [P] [US4] API integration tests in `pkg/tests/api/accessrequests/policies_test.go` for every policy endpoint and error in contracts/http-api.md: permissions by role, delegation changes, version conflicts, secrets never returned and discarded on address change, unreadable contact points, and disallowed hosts
- [ ] T098 [P] [US4] Tests in `AR/accessrequestsimpl/policy_test.go` for two approvals, inheritance to a subfolder, and a policy or folder changing while a request is pending

### Backend for User Story 4

- [ ] T099 [US4] Create `AR/accessrequestsimpl/policy_service.go` with get, save and delete: check standing Admin on the home, let only standing org admins change a delegation or the org default, and validate all fields. Log every change without secrets. Constraints: `data-model.md` → `access_policy.home_kind`, `access_policy.home_uid`, `access_policy.version`, `access_policy.approvers`, `access_policy.required_approvals`, `access_policy.max_duration`, `access_policy.default_duration`, `access_policy.allowed_kinds`, `access_policy.contact_point_uid`, `access_policy.on_call_source`, `access_policy.on_call_secrets`, `access_policy.allow_permanent_membership`, `access_policy.elevation_delegation`, `access_policy.elevation_on_call_secrets`, `access_policy.created_by`, `access_policy.updated_by`
- [ ] T100 [P] [US4] Create `AR/accessrequestsimpl/contact_points.go`: list Slack contact points the caller may read, using `pkg/services/ngalert/notifier/receiver_svc.go`, and give the same error for unreadable and missing ones (FR-044)
- [ ] T101 [US4] Add **Test source** to `AR/accessrequestsimpl/policy_service.go` with the limits, masking and access rules in contracts/http-api.md. Use stored secrets only when type and address match (depends on T099, T090)
- [ ] T102 [US4] Add the `GET`, `PUT`, `DELETE` and `test-oncall` policy endpoints to `AR/api/policies.go` with Swagger annotations. Until US5, `slack.buttons` is `unavailable` (depends on T101, T100)

### Frontend for User Story 4 (separate PR)

- [ ] T103 [US4] Build `FE/policy/PolicyEditor.tsx` following "Policy editor" in contracts/ui.md, with the endpoints added to `FE/api/accessRequestsApi.ts`. Test inheritance, validation and version conflicts in `PolicyEditor.test.tsx` (depends on T102, T047)
- [ ] T104 [US4] Build `FE/policy/OnCallSourceFields.tsx` with **Test source** and write-only secrets that clear when type or address changes, with tests in `OnCallSourceFields.test.tsx` (depends on T103)
- [ ] T105 [US4] Build `FE/policy/ElevationDelegation.tsx`, read-only unless `canEditDelegation`, with the team warning and its own on-call source, with tests in `ElevationDelegation.test.tsx` (depends on T104)
- [ ] T106 [P] [US4] Add the policy tab for folders in `public/app/features/folders/state/navModel.ts`, a new `public/app/features/browse-dashboards/BrowseFolderAccessPolicyPage.tsx` and `public/app/routes/routes.tsx`, with tests (depends on T103)
- [ ] T107 [P] [US4] Add the policy tab for teams in `public/app/features/teams/state/navModel.ts` and `public/app/features/teams/TeamPages.tsx`, with tests (depends on T103)
- [ ] T108 [P] [US4] Add the policy tab for data sources, when available, in `public/app/features/datasources/state/navModel.ts` and `public/app/features/connections/routes.tsx`, with tests (depends on T103)
- [ ] T109 [US4] Playwright test for editing a folder policy in `e2e-playwright/various-suite/access-requests.spec.ts` (depends on T106, T105)

**Checkpoint**: Quickstart scenarios 4 and 5 pass without touching the database

---

## Phase 7: User Story 5 - Approve from Slack (Priority: P2)

**Goal**: Approvers decide from Slack where the click can be verified; other Slack contact points get a link

**Independent Test**: One contact point set up for buttons and one that is not; send genuine, forged and replayed clicks. Quickstart scenario 6

### Tests for User Story 5 ⚠️

- [ ] T110 [P] [US5] Tests in `AR/slack/verify_test.go` for signatures, old timestamps, body limit, wrong channel or message, and identical 401 responses for unknown and badly signed requests
- [ ] T111 [P] [US5] API integration tests in `pkg/tests/api/accessrequests/slack_test.go` against a fake Slack server: approve, deny, requester's own click, not an approver, already decided, a replay, and a changed connection
- [ ] T112 [P] [US5] Extend `pkg/tests/api/accessrequests/disclosure_test.go` to check that Slack messages contain only the fields in FR-013

### Backend for User Story 5

- [ ] T113 [P] [US5] Create `AR/slack/client.go` for posting, updating, ephemeral replies and user lookup against the fixed Slack API address, plus incoming webhooks for link-only messages. Never call an address taken from a payload
- [ ] T114 [US5] Create `AR/accessrequestsimpl/slack_connection.go`: save and delete the signing secret with the standing right to update that contact point, compute the fingerprint (R8), and delete the row with its contact point. Constraints: `data-model.md` → `access_slack_connection.org_id`, `access_slack_connection.contact_point_uid`, `access_slack_connection.signing_secret`, `access_slack_connection.set_by`. Test in `slack_connection_test.go`
- [ ] T115 [US5] Create `AR/accessrequestsimpl/slack_eligibility.go` with the rules in R8 for when buttons are sent, including the requester having set the secret or confirmed the connection. Add confirming a connection to `policy_service.go`, for anyone who may manage the policy through standing access. Constraints: `data-model.md` → `access_policy.slack_confirmed_fingerprint`, `access_policy.slack_confirmed_by`, `access_policy.contact_point_uid`. Test in `slack_eligibility_test.go` (depends on T114)
- [ ] T116 [P] [US5] Create `AR/slack/message.go` for the pending and decided messages, using `plain_text` blocks for user text, with tests in `message_test.go`
- [ ] T117 [US5] Post one message per request, and update it on every outcome whatever the channel, from `AR/accessrequestsimpl/notify.go`. For webhooks, post the outcome as a new message. Elevation without a delegation uses the org policy's contact point. Constraints: `data-model.md` → `access_request.slack_contact_point_uid`, `access_request.slack_channel`, `access_request.slack_message_ts`, `access_request.slack_fingerprint` (depends on T113, T115, T116)
- [ ] T118 [US5] Create `AR/slack/verify.go` with checks 1 to 4 in R8, in that order
- [ ] T119 [US5] Create `AR/accessrequestsimpl/slack_action.go`: after the 200 response, compare fingerprints, match the person who clicked to one Grafana user (checks 5 and 6), call `Decide` with channel `slack`, and explain refusals privately (depends on T117, T118, T091)
- [ ] T120 [US5] Add the Slack callback (no session, exempt from CSRF checks), the `slack-connections` endpoints and `confirm-slack` to `AR/api/slack.go`, and return the real `slack` state and fingerprint from the policy `GET` in `AR/api/policies.go` (depends on T119, T102)

### Frontend for User Story 5 (separate PR)

- [ ] T121 [P] [US5] Read `public/app/features/alerting/unified/AGENTS.md`, then add the write-only signing secret for Slack contact points to `public/app/features/alerting/unified/components/contact-points/EditContactPoint.tsx`, with tests in `EditContactPoint.test.tsx` (depends on T120)
- [ ] T122 [P] [US5] Build `FE/policy/SlackConnection.tsx` to show the button state, the reason, who must confirm, and **Confirm**, with tests in `SlackConnection.test.tsx`. Add it to `FE/policy/PolicyEditor.tsx` (depends on T120, T103)

**Checkpoint**: Quickstart scenario 6 passes with a Slack test app

---

## Phase 8: User Story 6 - Request access across orgs (Priority: P3)

**Goal**: A non-member requests access from a link into another org, without learning whether the target exists

**Independent Test**: Quickstart scenario 7, with two orgs

### Tests for User Story 6 ⚠️

- [ ] T123 [P] [US6] API integration tests in `pkg/tests/api/accessrequests/cross_org_test.go`: identical status, body shape and headers for real and invented targets on preview, create and get; membership added and removed; membership kept when the user gained other access; both off switches

### Backend for User Story 6

- [ ] T124 [US6] Support non-members in preview and create in `AR/accessrequestsimpl/service.go` as in R11, looking up the target and notifying only after the response. Skip the on-call check. Constraints: `data-model.md` → `access_request.org_id`, `access_request.requester_is_member`, `access_request.deliverable`, `access_org_settings.cross_org_enabled`
- [ ] T125 [US6] Add the non-member requester response to `AR/accessrequestsimpl/view.go`, and allow only denial of requests over the home's limit in `AR/accessrequestsimpl/decide.go` (depends on T124)
- [ ] T126 [US6] Add the user with role `None` before applying in `AR/accessrequestsimpl/apply.go`, and remove the membership in step 4 of ending in `AR/accessrequestsimpl/end.go`. Constraints: `data-model.md` → `access_grant.added_org_membership`. Add the case to `pkg/tests/api/accessrequests/ending_test.go` (depends on T125)
- [ ] T127 [P] [US6] Let page loads by non-members continue for dashboard, folder and data source paths in `pkg/middleware/org_redirect.go`, only when the feature and cross-org requests are on. API requests still get 404. Test each case in `org_redirect_test.go`

### Frontend for User Story 6 (separate PR)

- [ ] T128 [US6] Add `FE/request/CrossOrgGate.tsx` around the routes in `public/app/routes/RoutesWrapper.tsx`: if `orgId` is not the current org after load, show the request page and call no resource API. Test that no such call is made in `CrossOrgGate.test.tsx` (depends on T126, T127, T049)
- [ ] T129 [US6] Support the non-member preview in `FE/request/RequestAccessPage.tsx`, and switch org by a full page load once access is active, with tests (depends on T128)

**Checkpoint**: Quickstart scenario 7 passes

---

## Phase 9: User Story 7 - Join a team (Priority: P3)

**Goal**: A user asks to join a team for a limited time, or permanently where the team allows it

**Independent Test**: Quickstart scenario 8, step 1, with one team that allows permanent membership and one that does not

### Tests for User Story 7 ⚠️

- [ ] T130 [P] [US7] API integration tests in `pkg/tests/api/accessrequests/teams_test.go`: time-boxed and permanent membership, permanent refused where not allowed, externally managed teams refused, and membership kept when a standing admin sets it again. Add teams to `pkg/tests/api/accessrequests/ending_test.go`

### Backend for User Story 7

- [ ] T131 [US7] Support team targets, homes and approvers, and permanent duration, in `AR/accessrequestsimpl/home.go` and `service.go`. Refuse the teams listed in R3. Constraints: `data-model.md` → `access_policy.allow_permanent_membership`, `access_request.kind`, `access_request.level`, `access_request.duration_seconds`
- [ ] T132 [US7] Add and remove members through `TeamPermissionsService` in `AR/accessrequestsimpl/apply.go` and `end.go` as in R3. Constraints: `data-model.md` → `access_grant.permanent`, `access_grant.membership_claim`, `access_grant.ends_at` (depends on T131)
- [ ] T133 [US7] Mark the claim `superseded` when someone with standing rights sets the same membership, from the guard in `AR/accessrequestsimpl/side_effects.go`, with tests. Constraints: `data-model.md` → `access_grant.membership_claim` (depends on T132)

### Frontend for User Story 7 (separate PR)

- [ ] T134 [US7] Add **Request to join** to `public/app/features/teams/TeamPages.tsx` for non-members, including when the team cannot be loaded, with tests in `TeamPages.test.tsx`. Offer permanent in `FE/request/RequestAccessForm.tsx` only when preview allows it (depends on T133, T049)

**Checkpoint**: Quickstart scenario 8, step 1 passes

---

## Phase 10: User Story 8 - Extend a grant (Priority: P3)

**Goal**: A reminder 15 minutes before the end offers an extension, which needs approval again

**Independent Test**: Quickstart scenario 8, step 2, once approved and once not

### Tests for User Story 8 ⚠️

- [ ] T135 [P] [US8] API integration tests in `pkg/tests/api/accessrequests/extend_test.go`: approval moves the same grant's end and creates no second grant; undecided and denied extensions end on time; approval after the grant ended changes nothing; only the holder can extend

### Backend for User Story 8

- [ ] T136 [US8] Accept `extends` in `AR/accessrequestsimpl/service.go`: only the holder's active grant with the same kind, target and level, and without the already-has-access check. Constraints: `data-model.md` → `access_request.extends_grant_id`
- [ ] T137 [US8] Move the end time with compare-and-set instead of creating a grant in `AR/accessrequestsimpl/decide.go` and `apply.go`. Never shorten the window, and cap the new end as in FR-032. Reset the reminder. Constraints: `data-model.md` → `access_grant.ends_at`, `access_grant.reminded_at` (depends on T136)
- [ ] T138 [US8] Send one reminder per window from `AR/accessrequestsimpl/sweeper.go` and `notify.go`, using new `emails/templates/access_request_reminder.{mjml,txt}` built into `public/emails/`. Skip permanent grants. Constraints: `data-model.md` → `access_grant.reminded_at`. Test with `synctest` (depends on T137)

### Frontend for User Story 8 (separate PR)

- [ ] T139 [US8] Add **Extend** and the linked request to `FE/request/RequestStatus.tsx` and `FE/inbox/AccessRequestsPage.tsx`, and show grants about to end in the inbox, with tests (depends on T138, T080)

**Checkpoint**: Quickstart scenario 8, step 2 passes

---

## Phase 11: User Story 9 - Administer the feature for an org (Priority: P3)

**Goal**: Org admins turn the feature, elevation and cross-org requests on or off, and set the default policy

**Independent Test**: Change each setting in one org and check that another org is unaffected. Quickstart scenario 8, step 3

### Tests for User Story 9 ⚠️

- [ ] T140 [P] [US9] API integration tests in `pkg/tests/api/accessrequests/settings_test.go`: standing org admins only, temporary admins refused, no effect on another org, and existing grants still ending when the feature is off

### Backend for User Story 9

- [ ] T141 [US9] Add `GET` and `PUT /api/access-requests/settings` to `AR/api/settings.go`, saving through `AR/accessrequestsimpl/policy_store.go` and logging changes. Constraints: `data-model.md` → `access_org_settings.org_id`, `access_org_settings.enabled`, `access_org_settings.elevation_enabled`, `access_org_settings.cross_org_enabled`, `access_org_settings.updated_by`
- [ ] T142 [P] [US9] Add **Access requests** under *Users and access*, linking to `/admin/access-requests`, in `pkg/services/navtree/navtreeimpl/admin.go`, for org admins when the feature is on, with a test in `navtree_test.go`

### Frontend for User Story 9 (separate PR)

- [ ] T143 [US9] Build `FE/admin/AccessRequestsAdminPage.tsx` with the org settings, the default policy through `PolicyEditor`, and active and overdue grants with revoke. Add the route to `public/app/routes/routes.tsx` and the title to `public/app/core/utils/navBarItem-translations.ts`. Test in `AccessRequestsAdminPage.test.tsx` (depends on T141, T142, T103, T080)

**Checkpoint**: All user stories work

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Release readiness

- [ ] T144 [P] Delete old closed requests and their rows from `pkg/services/cleanup/cleanup.go`, following "Retention and deletion" in data-model.md. Constraints: `data-model.md` → `access_request.closed_at`. Test that unfinished grants are skipped
- [ ] T145 Run all `TestIntegrationAccessRequests*` tests on PostgreSQL and MySQL with the commands in `specs/001-access-requests/quickstart.md`, and fix differences
- [ ] T146 [P] Check the query limits in "Performance Goals" in plan.md with a benchmark in `AR/elevation/elevation_bench_test.go` and a query plan review of the sweeper and list queries on each database
- [ ] T147 [P] Run `make swagger-gen` and commit the changes to `public/api-merged.json` and `public/openapi3.json`
- [ ] T148 [P] Run `make i18n-extract` and check that no string in `FE/` is untranslated
- [ ] T149 [P] Check keyboard use, focus, labels and status announcements on every page in `FE/`, and fix problems
- [ ] T150 [P] Read `docs/AGENTS.md`, then write user, approver and policy docs in `docs/sources/administration/roles-and-permissions/access-requests/`. Include verified email requirements, what ends with a grant, Slack app setup and on-call sources
- [ ] T151 [P] Document `[access_requests]`, the metrics, and ending all grants before a downgrade in `docs/sources/setup-grafana/configure-grafana/_index.md`
- [ ] T152 [P] Document the signing secret in `docs/sources/alerting/configure-notifications/manage-contact-points/integrations/configure-slack.md`, and the three new permissions in `docs/sources/administration/roles-and-permissions/access-control/custom-role-actions-scopes/`
- [ ] T153 Check that the feature reports itself unavailable, with a clear log line, when an item in "What Enterprise must provide" in `specs/001-access-requests/contracts/internal-interfaces.md` is missing. Add tests in `AR/accessrequestsimpl/service_test.go`, and list the open Enterprise work for the Access Control team
- [ ] T154 Repeat the searches in T019 and T077 on the final code, and add any missing cases to `pkg/tests/api/accessrequests/side_effects_test.go`
- [ ] T155 Review the change against every row of "Security design" in `specs/001-access-requests/plan.md`, and confirm that each control has a test
- [ ] T156 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and `pnpm prettier:write`, and fix problems in the changed files under `pkg/` and `public/`
- [ ] T157 Run every scenario in `specs/001-access-requests/quickstart.md`, including scenario 9, and record the results for the reviewers

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─► Foundational ─► US1 ─► US2 ─┬─► US3 ─► US4 ─► US5
                                     ├─► US6
                                     ├─► US7
                                     ├─► US8
                                     └─► US9 (page needs the US4 editor)
                                          all ─► Polish
```

- **Setup and Foundational** block everything
- **US1** needs only the foundation
- **US2** needs US1, because it ends what US1 grants. The guard tasks (T068, T071 to T076) depend only on the foundation, so they can start alongside US1
- **US3** needs US2. It does not need US4, because its tests save policies through the store
- **US4** needs US2. Only **Test source** (T101) needs US3's on-call client, so the rest can run alongside US3
- **US5** needs US4 for the contact point setting, and T091 from US3
- **US6, US7 and US8** need US2 and can run in any order. Owners can allow permanent team membership only once US4 is done
- **US9** backend needs only US2; its page needs the policy editor (T103)
- **Polish** comes after the stories being released. T144, T154, T155 and T157 apply to every release stage

### Within each story

- Write tests first and check that they fail
- Backend before frontend, in separate PRs
- Tasks without [P] in the same group usually share a file, so do them in order

### Parallel opportunities

- **Setup**: T002, T003 and T004
- **Foundational**: after T012, the readers T016, T017 and T018. The role overlay and the grant role work can be done by two people until T022
- **US2**: ending (T062 to T064) and the guard (T068 to T076) are separate streams that meet at T070
- **Across stories**: US6 to US9 after US2. Several of them edit `service.go`, `apply.go` and `end.go`, so merge those often

---

## Requirement coverage

| Requirements | Main tasks |
|---|---|
| FR-001 to FR-007 (requesting) | T039, T040, T046, T049, T054 to T056, T045; elevation T061, T092; teams T131 |
| FR-008, FR-011 (other orgs) | T124 to T127, T128, T129 |
| FR-009 (entry points) | T095, T096, T134 |
| FR-010, FR-012 to FR-014 (visibility) | T037, T038, T033, T112 |
| FR-015 to FR-020 (routing) | T034, T035, T036, T092 |
| FR-021 to FR-025 (deciding) | T023, T040, T032, T060, T050 |
| FR-026 to FR-028 (granting) | T012 to T018, T021, T041, T062, T058 |
| FR-029 (access created with a grant) | T068 to T077, T081, T059 |
| FR-030, FR-031 (revoking, reliable ending) | T063, T064, T079, T082 |
| FR-032 (extending) | T136 to T139 |
| FR-033 to FR-037 (Slack) | T113 to T122 |
| FR-038 to FR-042 (on-call) | T085 to T091, T093, T101, T104 |
| FR-043 to FR-045 (policies) | T010, T099, T100, T102, T103 |
| FR-046 (settings) | T002, T141, T143 |
| FR-047 to FR-050 (notifications, history, monitoring) | T043, T053, T117, T038, T026, T044, T079, T090 |

SC-007 and SC-008 are measured after release and have no task.

---

## Parallel Example: User Story 1

```bash
# Tests first
Task: T031  # pkg/tests/api/accessrequests/requests_test.go
Task: T032  # AR/accessrequestsimpl/decide_test.go
Task: T033  # pkg/tests/api/accessrequests/disclosure_test.go

# Independent building blocks
Task: T034  # home.go
Task: T035  # policy.go
Task: T037  # summary.go
Task: T042  # email templates
Task: T044  # metrics.go

# Error pages, once the request page exists
Task: T054  # DashboardPageError.tsx
Task: T055  # BrowseDashboardsPage.tsx
Task: T056  # EditDataSource.tsx
```

## Parallel Example: User Story 2

```bash
# One write path each, once the guard package exists
Task: T071  # resource permissions
Task: T072  # resource permissions, Kubernetes
Task: T073  # org members and roles
Task: T074  # invitations
Task: T075  # teams
Task: T076  # service accounts and tokens
```

## Parallel Examples: other stories

| Story | Can run together |
|---|---|
| US3 | T086, T087, T088 and T089 after T085; T091 at any time |
| US4 | T106, T107 and T108 after T103 |
| US5 | T113 and T116; then T121 and T122 after T120 |
| US6 | T127 alongside T124 |
| US7 | T130 alongside T131 |
| US8 | T135 alongside T136 |
| US9 | T141 and T142 |

---

## Implementation Strategy

### MVP first (User Stories 1 and 2)

1. Complete Setup and Foundational
2. Complete US1 and run quickstart scenario 1. Demo on a test instance only
3. Complete US2 and run quickstart scenarios 2 and 3
4. **Stop and validate**: SC-004 to SC-006 pass on all three databases
5. Run T154, T155 and T156, then enable the toggle for design partners

US1 alone must not be enabled: grants would not end, and access created with them would stay. If US2 is late, move the preview date.

### Incremental delivery

| Step | Adds | Value |
|---|---|---|
| 1 | US1 and US2 | Safe requests with automatic ending |
| 2 | US3 and US4 | On-call approval and owner-defined rules. Release them together, because delegations need the policy API |
| 3 | US5 | Decisions from Slack |
| 4 | US6 to US9 | Other orgs, teams, extensions and org settings, in any order |
| 5 | Polish | Public preview and later stages |

### Parallel team strategy

1. Two backend developers share the foundation: role overlay, and grant roles with standing access
2. One takes US1 while the other starts the guard tasks of US2. A frontend developer starts on US1 pages when T046 is ready
3. After US2, split US3 with US4, and US6 to US9, between them

---

## Notes

- Every task that changes access must keep the rule that a failure never raises access
- A new way to write access without a case in `side_effects_test.go` should block the review
- Commit after each task or small group, and stop at each checkpoint to validate
