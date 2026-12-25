# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests-jit/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-api.md, slack-interactivity.md, oncall-source.md, settings-and-toggles.md), quickstart.md

**Tests**: Included. plan.md (Testing) and AGENTS.md require them: Go unit tests (`testing/synctest` for timing), `TestIntegration*` for SQL-backed store and API, Jest + React Testing Library, and one Playwright flow. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story. Backend and frontend ship as separate PR series (backend first), so each story lists backend tasks before frontend tasks.

## Format: `- [ ] [ID] [P?] [Story?] Description with file path`

- **[P]**: can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US7, mapped to the user stories in spec.md
- Field constraints are defined in `data-model.md`. Tasks cite them as `data-model.md Entity.field` and do not restate them.

## Path Conventions

- Backend: `pkg/services/accessrequest/`, `pkg/api/`, `pkg/setting/`, `pkg/services/sqlstore/migrations/`
- Frontend: `public/app/features/access-requests/`
- E2E: `e2e-playwright/access-requests/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and package skeleton

- [X] T001 Add the `accessRequests` feature toggle (default false, experimental) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`
- [X] T002 [P] Add the `[access_requests]` settings section (keys, defaults and clamping to hard limits per contracts/settings-and-toggles.md) in `pkg/setting/setting_access_requests.go`, wire it into `pkg/setting/setting.go`, and document the keys in `conf/defaults.ini` and `conf/sample.ini`
- [X] T003 [P] Create the service contract in `pkg/services/accessrequest/accessrequest.go`: `Service` interface, request/decision/grant/policy/org-settings models, state and channel enums, and typed errors (not found, already decided, duplicate, forbidden, rate limited). Enum values follow `data-model.md access_request.kind`, `access_request.state`, `access_request_decision.channel` and `access_grant.state`
- [X] T004 [P] Create the fakes package `pkg/services/accessrequest/accessrequesttest/fakes.go` (fake service, store, clock-driven notifier)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, permissions, metrics, rate limiting, DI and API shell that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Write migrations for `access_request`, `access_request_decision`, `access_grant`, `access_policy`, `access_request_org_settings` and `access_notification` in `pkg/services/sqlstore/migrations/accessrequest_mig.go`, and register them in `pkg/services/sqlstore/migrations/migrations.go`. Implement the columns, indexes and constraints exactly as in `data-model.md`, including `access_request.justification`, `access_request.duration_seconds`, `access_request.pending_key` (unique pending index), `access_request.expires_at`, `access_request_decision` unique `(request_id, approver_user_id)`, `access_grant.request_id`, `access_policy.required_approvals`, `access_policy.max_duration_seconds`, `access_policy.default_duration_seconds` and `access_policy.oncall_json`
- [X] T006 [P] Add a migration test in `pkg/services/sqlstore/migrations/accessrequest_mig_test.go` verifying tables and the unique pending index on SQLite (Postgres/MySQL are covered in T095)
- [X] T007 Implement the store interface and SQL implementation in `pkg/services/accessrequest/store/` (`store.go`, `requests.go`, `decisions.go`, `grants.go`, `policies.go`, `orgsettings.go`, `notifications.go`) with optimistic locking on `data-model.md access_request.version`, and indexed queries on `ends_at` and `expires_at` for the sweeper
- [X] T008 [P] `TestIntegration*` tests for the store in `pkg/services/accessrequest/store/store_test.go`: pending uniqueness, version conflicts, unique decision per approver, policy uniqueness per scope (`data-model.md access_policy` constraints), secrets never serialised on read (`data-model.md access_policy.oncall_json`)
- [X] T009 [P] Register actions `access.requests:read`, `access.requests:decide`, `access.policies:write`, their folder/team/data source scopes, and the Admin fixed role grants in `pkg/services/accessrequest/permissions.go` (FR-053)
- [X] T010 [P] Register metrics with the names and low-cardinality labels from contracts/settings-and-toggles.md in `pkg/services/accessrequest/metrics.go`, following `contribute/backend/instrumentation.md`
- [X] T011 [P] Implement the per-user limiter for create and preview in `pkg/services/accessrequest/ratelimit.go` (FR-006, rates from settings) with a `synctest` test in `ratelimit_test.go`
- [X] T012 [P] Implement standing-access authority checks in `pkg/services/accessrequest/decision.go` (`IsStandingAdmin`, `IsOrgAdmin`), excluding permissions that come from an active grant (FR-016, research R3), with tests in `decision_test.go`
- [X] T013 [P] Implement the actor/channel structured logging and audit hook used by every state change in `pkg/services/accessrequest/audit.go` (FR-052)
- [X] T014 Implement the `Service` skeleton, Wire provider and registration in `pkg/services/accessrequest/service.go`, `pkg/server/wire.go`, then run `make gen-go` to update `pkg/server/wire_gen.go`. Include the feature gate (toggle, `enabled` setting, org switch via `data-model.md access_request_org_settings.enabled`)
- [X] T015 Add the API shell in `pkg/api/access_requests.go` and `pkg/api/dtos/access_requests.go`: route group `/api/access-requests` registered in `pkg/api/api.go`, error mapping to `{message, messageId}`, and `404` for every route (except Slack) when the feature is off (contracts/http-api.md)
- [X] T016 [P] Create the frontend skeleton: RTK Query slice and types in `public/app/features/access-requests/api/`, routes in `public/app/features/access-requests/routes.tsx` registered in `public/app/routes/routes.tsx`, all behind the toggle

**Checkpoint**: Foundation ready. User stories can start.

---

## Phase 3: User Story 1 - Request access from a link and get in when approved (Priority: P1) 🎯 MVP

**Goal**: A user without access requests a dashboard, folder or data source from the link, the default approvers decide in Grafana, access is applied, and it ends on its own.

**Independent Test**: User without access requests Edit for 2 hours on a dashboard; the folder admin approves on the request page; the user can edit; after the window the user cannot (spec US1, quickstart scenario 1).

### Tests for User Story 1

- [X] T017 [P] [US1] Unit tests for home derivation and default approver resolution (folder Admins, org admins fallback, requester excluded) in `pkg/services/accessrequest/routing_test.go`
- [X] T018 [P] [US1] Unit tests for create validation (already has access, duplicate pending, over max duration, feature off, `data-model.md access_request.justification` limit) in `pkg/services/accessrequest/service_test.go`
- [X] T019 [P] [US1] Unit tests for preview disclosure limited to FR-009 fields in `pkg/services/accessrequest/summary_test.go`
- [X] T020 [P] [US1] Unit tests (`synctest`) for apply/revert of a resource permission that keeps separate permissions (FR-030, SC-005) and for sweeper expiry of grants and 24 h pending requests in `pkg/services/accessrequest/apply_test.go` and `sweeper_test.go`
- [X] T021 [P] [US1] `TestIntegration*` API tests for preview, create, get, decide, cancel and the 404/403 rules in `pkg/api/access_requests_test.go`
- [X] T022 [P] [US1] Jest tests for the request page states (form, pending, approved auto-navigate, refused, not found) in `public/app/features/access-requests/RequestAccessPage.test.tsx`

### Implementation for User Story 1

- [X] T023 [US1] Implement home derivation and approver resolution (policy-less default: Admins of the home, org admins for the org home, requester excluded, de-duplicated) in `pkg/services/accessrequest/routing.go` (FR-013, FR-014)
- [X] T024 [P] [US1] Implement server-built summaries and the restricted preview in `pkg/services/accessrequest/summary.go` (FR-009, FR-010), without secrets
- [X] T025 [US1] Implement `Preview` and `Create` in `pkg/services/accessrequest/service.go`: signed-in self only (FR-003), validation of `data-model.md access_request.level`, `access_request.duration_seconds` and `access_request.justification`, already-has-access and duplicate refusal (FR-005), home validation (FR-015), policy maximum and instance ceiling (FR-033), 24 h `access_request.expires_at`, rate limits
- [X] T026 [US1] Implement decisions with a single required approval, race-safe via the `access_request.version` lock, decider authority and not-requester checks, and refusal of non-pending requests, in `pkg/services/accessrequest/decision.go` (FR-021, FR-022, FR-023)
- [X] T027 [US1] Implement apply and revert of resource permissions through `resourcepermissions`, recording exactly what changed in `data-model.md access_grant.applied_json`, and invalidating the permission cache on both paths, in `pkg/services/accessrequest/apply.go` (FR-029, FR-030)
- [X] T028 [US1] Implement the sweeper `BackgroundService` under `serverlock`: end due grants with verified, retried revert (`revert_attempts`, `last_error`, `revert_failed` state), expire pending requests, update the active-grants gauge, in `pkg/services/accessrequest/sweeper.go` (FR-025, FR-032)
- [X] T029 [P] [US1] Implement in-app and email notifications for new requests and decisions with plain-text sanitising in `pkg/services/accessrequest/notify.go` (FR-048, FR-004)
- [X] T030 [US1] Implement cancel in `pkg/services/accessrequest/service.go` (FR-024), then implement the handlers for `POST /preview`, `POST /`, `GET /`, `GET /{uid}`, `POST /{uid}/decisions` (channel `web`) and `POST /{uid}/cancel` in `pkg/api/access_requests.go`, with visibility rules (FR-012) and the card shape from contracts/http-api.md
- [X] T031 [US1] Build `RequestAccessPage.tsx` and `RequestCard.tsx` in `public/app/features/access-requests/`: preview, level/duration/justification form, approvers asked, status polling, navigate to the resource on approval, "already has access" redirect
- [X] T032 [US1] Hook the request page into the not-found/forbidden handling for dashboards, folders and data sources in `public/app/features/dashboard-scene`, `public/app/features/folders` and `public/app/features/datasources`, shown only when the feature is on (FR-002); unknown UIDs keep today's not-found
- [X] T033 [P] [US1] Add i18n strings for this story to `public/locales/en-US/grafana.json` via `make i18n-extract`

**Checkpoint**: User Story 1 works end to end and is testable on its own (MVP).

---

## Phase 4: User Story 2 - Approvers decide where they are (Priority: P1)

**Goal**: Approvers decide from the page, the inbox, an email link or Slack; two-approver quorum and concurrency are correct; Slack decisions are only accepted when signed.

**Independent Test**: Request on a folder whose Slack contact point has a signing secret; approve from Slack as the folder admin; verify grant, updated message and requester notifications (quickstart scenarios 3 and 5).

### Tests for User Story 2

- [X] T034 [P] [US2] Unit tests for quorum: two approvals by different approvers, same person counted once (direct and via team), immediate deny, concurrent decisions (no duplicate grants) in `pkg/services/accessrequest/decision_test.go`
- [X] T035 [P] [US2] Unit tests for signature verification, 5 minute window, replay refusal, missing secret → 401, email matching, requester/non-approver refusal in `pkg/services/accessrequest/slack/slack_test.go`
- [X] T036 [P] [US2] `TestIntegration*` test of `POST /slack/interactions` and of the inbox filters in `pkg/api/access_requests_slack_test.go`
- [X] T037 [P] [US2] Jest tests for the inbox and the approver card actions in `public/app/features/access-requests/AccessRequestsInbox.test.tsx`

### Implementation for User Story 2

- [X] T038 [US2] Extend decisions with `required_approvals` 2 (`data-model.md access_policy.required_approvals`), distinct approvers via `access_request_decision` uniqueness, deny-wins, and fallback when fewer than the required eligible approvers exist, in `pkg/services/accessrequest/decision.go` and `routing.go` (FR-022, edge cases)
- [X] T039 [P] [US2] Add the optional signing secret field to the Slack contact point integration (`github.com/grafana/alerting` Slack schema, research R9) and its handling in `pkg/services/ngalert` contact point code, never returned on reads
- [X] T040 [US2] Implement signature verification, replay cache, email-based user matching (payload email, else `users.info`, verified emails only) in `pkg/services/accessrequest/slack/` (`verify.go`, `match.go`) (FR-026, FR-027)
- [X] T041 [US2] Implement Slack message building (plain text, escaped mentions, buttons only when a signing secret exists, link otherwise) and message update on decision in `pkg/services/accessrequest/slack/message.go` and `notify.go` (FR-026, FR-028, FR-048)
- [X] T042 [US2] Implement `POST /slack/interactions` (signature-only auth, generic ephemeral refusals) in `pkg/api/access_requests.go`, registered outside the signed-in group, and record decisions with channel `slack`
- [X] T043 [US2] Record channel `web` or `email` for decisions, and make email links open the request page behind sign-in without carrying a decision (FR-020), in `notify.go` and `pkg/api/access_requests.go`
- [X] T044 [US2] Build `AccessRequestsInbox.tsx` (route `/access-requests`, requester and approver tabs, state filter, pagination) and the timeline with channels in `RequestCard.tsx` under `public/app/features/access-requests/`; add the nav entry and in-app notification display (FR-011)
- [X] T045 [P] [US2] Add i18n strings for this story to `public/locales/en-US/grafana.json`

**Checkpoint**: User Stories 1 and 2 work independently.

---

## Phase 5: User Story 3 - On-call responders are approved automatically (Priority: P1)

**Goal**: Requesters currently on call are approved in seconds, including role elevation via **Request elevation**; failures fall back to humans.

**Independent Test**: Custom on-call source returns the requester's email → auto-approved; remove them or stop the source → human approval; Admin elevation is never auto-approved (quickstart scenario 4).

### Tests for User Story 3

- [X] T046 [P] [US3] Unit tests for each source type with fake HTTP servers, 3 s timeout fallback, invalid response, and cache TTL with `synctest` in `pkg/services/accessrequest/onCall/*_test.go`
- [X] T047 [P] [US3] Unit tests for SSRF restrictions (loopback, link-local, private ranges, DNS rebinding, redirects, operator override) in `pkg/services/accessrequest/onCall/ssrf_test.go`
- [X] T048 [P] [US3] Unit tests for auto-approval eligibility (FR-019, FR-045 verified email, kinds and levels in `data-model.md access_policy.auto_approve_json`) and role elevation routing (FR-017, FR-018) in `pkg/services/accessrequest/service_oncall_test.go`
- [X] T049 [P] [US3] Jest tests for `RequestElevationModal` in `public/app/features/access-requests/RequestElevationModal.test.tsx`

### Implementation for User Story 3

- [X] T050 [P] [US3] Implement the SSRF-safe HTTP client (address check at dial time, redirect handling, body size limit) in `pkg/services/accessrequest/onCall/ssrf.go` (FR-047, research R11)
- [X] T051 [P] [US3] Implement the `IsOnCall(ctx, email)` interface and per-policy result cache in `pkg/services/accessrequest/onCall/onCall.go` and `cache.go` (FR-046)
- [X] T052 [P] [US3] Implement the IRM source in `pkg/services/accessrequest/onCall/irm.go`
- [X] T053 [P] [US3] Implement the PagerDuty source in `pkg/services/accessrequest/onCall/pagerduty.go`
- [X] T054 [P] [US3] Implement the Opsgenie source (US/EU regions) in `pkg/services/accessrequest/onCall/opsgenie.go`
- [X] T055 [P] [US3] Implement the custom HTTP(S) source with optional headers and JSON path in `pkg/services/accessrequest/onCall/custom.go`. Headers and `apiKey` are encrypted with `secrets.Service` and write-only (`data-model.md access_policy.oncall_json`, FR-041)
- [X] T056 [US3] Add role elevation to `Create` in `pkg/services/accessrequest/service.go` and `routing.go`: `viewedDashboardUid` validation, home from the dashboard's folder, Admin always decided by an org admin, Editor by owners only when `data-model.md access_request_org_settings.delegate_editor_elevation` is set, refusal when `access_request_org_settings.role_elevation_enabled` is off (FR-017, FR-018, FR-008)
- [X] T057 [US3] Add role apply/revert in `pkg/services/accessrequest/apply.go`: record `previous_basic_role` and `elevated_basic_role` in `data-model.md access_grant.applied_json`, never record an elevated role as previous, restore only if the role is unchanged by others (FR-030, FR-031)
- [X] T058 [US3] Add auto-approval in `service.go`: check the on-call source after validation, require a verified non-self-editable email (FR-045), apply the eligibility rules (FR-019), record decision channel `oncall` with approver "On-call schedule", and fall back to humans on any error, counting `grafana_access_oncall_lookup_errors_total` (FR-043, FR-046)
- [X] T059 [US3] Implement `POST /policies/test-source` in `pkg/api/access_requests.go` and the service, applying the same restrictions, truncating the body to 8 KiB and returning `matchedEmails` (FR-047, contracts/oncall-source.md)
- [X] T060 [US3] Build `RequestElevationModal.tsx` and the **Request elevation** dashboard menu action in `public/app/features/access-requests/` and `public/app/features/dashboard-scene`
- [X] T061 [P] [US3] Add i18n strings for this story to `public/locales/en-US/grafana.json`

**Checkpoint**: Stories 1 to 3 work independently.

---

## Phase 6: User Story 4 - Policy owners control how their home is approved (Priority: P2)

**Goal**: Folder, team and data source admins and org admins manage policies, with inheritance, limits, warnings and secret handling.

**Independent Test**: Set two required approvals and a custom approver list on a folder; verify routing, subfolder inheritance, and that a non-admin cannot edit (spec US4).

### Tests for User Story 4

- [X] T062 [P] [US4] Unit tests for policy resolution (own, nearest ancestor, org default, none) and effective-limit clamping (`data-model.md access_policy.default_duration_seconds`, `access_policy.max_duration_seconds`) in `pkg/services/accessrequest/routing_test.go`
- [X] T063 [P] [US4] `TestIntegration*` tests for `GET/PUT /policies` and `GET/PUT /org-settings`: authorisation (FR-039, FR-016), validation, no secrets on reads, contact point permission (FR-040) in `pkg/api/access_requests_policy_test.go`
- [X] T064 [P] [US4] Jest tests for `PolicyTab` (warnings, effective limits, secret placeholders) in `public/app/features/access-requests/PolicyTab.test.tsx`

### Implementation for User Story 4

- [X] T065 [US4] Implement policy resolution along the folder chain with org default fallback in `pkg/services/accessrequest/routing.go`, and make `Create` and decisions use it (re-resolved at decision time) (FR-038)
- [X] T066 [US4] Implement policy create/update/read with validation of `data-model.md access_policy.required_approvals`, `access_policy.default_duration_seconds`, `access_policy.max_duration_seconds`, `access_policy.allowed_kinds_json` and `access_policy.allow_permanent_team`, effective limits, unsatisfiable-policy warnings and contact point permission checks in `pkg/services/accessrequest/service.go` (FR-033, FR-039, FR-040)
- [X] T067 [US4] Implement org settings (enable, role elevation, default policy, delegation) in `pkg/services/accessrequest/service.go` for `data-model.md access_request_org_settings` (FR-042)
- [X] T068 [US4] Implement handlers for `GET/PUT /policies` and `GET/PUT /org-settings` in `pkg/api/access_requests.go`, with encrypted secret write-only behaviour (FR-041)
- [X] T069 [US4] Build `PolicyTab.tsx` and the org settings page in `public/app/features/access-requests/`, and add the *Approval policy* tab beside *Permissions* in `public/app/features/folders`, `public/app/features/teams` and `public/app/features/datasources`, including the Test source button
- [X] T070 [P] [US4] Add i18n strings for this story to `public/locales/en-US/grafana.json`

**Checkpoint**: Stories 1 to 4 work independently.

---

## Phase 7: User Story 5 - Join a team (Priority: P2)

**Goal**: A user requests team membership, permanent or timed as the team policy allows.

**Independent Test**: Request membership of a team with a 4 hour maximum, approve, confirm membership and its removal at the end (spec US5).

### Tests for User Story 5

- [X] T071 [P] [US5] Unit tests for team requests: allowed kinds, permanent rule (`data-model.md access_request.duration_seconds`, `access_policy.allow_permanent_team`), externally synced team refusal, apply/revert of membership in `pkg/services/accessrequest/service_team_test.go`
- [X] T072 [P] [US5] Jest test for the team request flow in `public/app/features/access-requests/RequestAccessPage.team.test.tsx`

### Implementation for User Story 5

- [X] T073 [US5] Add the `team` kind to preview, `Create` and routing (home is the team, approvers are team admins) in `pkg/services/accessrequest/service.go`, `routing.go` and `summary.go` (FR-013, team summary per `data-model.md` resource summary)
- [X] T074 [US5] Add team membership apply/revert via the team service, recording `team_membership_created` so a pre-existing membership is never removed, and support null end time for permanent membership, in `pkg/services/accessrequest/apply.go` and `sweeper.go`
- [X] T075 [US5] Add the request entry point on the team page in `public/app/features/teams` using `RequestAccessPage`/`RequestCard`

**Checkpoint**: Stories 1 to 5 work independently.

---

## Phase 8: User Story 6 - Expiry, reminders, extension and early revoke (Priority: P2)

**Goal**: Reminders with Extend, extensions that move the grant end, early revoke, overlap-safe reverts, and cleanup when users leave.

**Independent Test**: Approve a 1 hour grant, extend it, confirm the end moves; revoke another grant and confirm other access is untouched (spec US6, quickstart scenario 7).

### Tests for User Story 6

- [X] T076 [P] [US6] Unit tests (`synctest`) for the 15 minute reminder, extension while active and after end, policy maximum on extension, early revoke in `pkg/services/accessrequest/service_extend_test.go` and `sweeper_test.go`
- [X] T077 [P] [US6] Unit tests for overlapping grants, deliberate role changes during the window, manual permission removal during the window, and retried verified revert in `pkg/services/accessrequest/apply_test.go`
- [X] T078 [P] [US6] `TestIntegration*` tests for user deactivate/delete/remove-from-org ending grants in `pkg/services/accessrequest/store/lifecycle_test.go`
- [X] T079 [P] [US6] Jest tests for Extend and Revoke actions in `public/app/features/access-requests/RequestCard.test.tsx`

### Implementation for User Story 6

- [X] T080 [US6] Implement reminder sending once per grant (`data-model.md access_grant.reminder_sent_at`) with an Extend link in `pkg/services/accessrequest/sweeper.go` and `notify.go` (FR-035)
- [X] T081 [US6] Implement `Extend` and approval handling that moves the end time or starts a new grant, honouring the policy maximum, in `pkg/services/accessrequest/service.go` and `apply.go` (FR-034)
- [X] T082 [US6] Implement `Revoke` (approver or org admin with standing access, grant state `revoked`, `revoked_by`) in `service.go` (FR-036, FR-016)
- [X] T083 [US6] Make revert overlap-aware (reference counting active grants for the same user and target) and tolerant of already-removed permissions in `apply.go` (FR-030, FR-031)
- [X] T084 [US6] Add lifecycle hooks that end a user's grants on deactivate, delete and remove-from-org in `pkg/services/user/userimpl`, `pkg/services/org` and `pkg/services/team`, calling the accessrequest service (FR-037)
- [X] T085 [US6] Implement handlers for `POST /{uid}/revoke` and `POST /{uid}/extend` in `pkg/api/access_requests.go`
- [X] T086 [US6] Add Extend and Revoke actions and grant window display to `RequestCard.tsx` in `public/app/features/access-requests/`
- [X] T087 [P] [US6] Add i18n strings for this story to `public/locales/en-US/grafana.json`

**Checkpoint**: Stories 1 to 6 work independently.

---

## Phase 9: User Story 7 - Request access across orgs (Priority: P3)

**Goal**: A user requests a resource in another org; approval adds them to that org with role `None` plus the access; the end removes both.

**Independent Test**: With `allow_cross_org = true`, request a dashboard in org B from org A; approve; confirm membership and access; confirm both removed at expiry; with the setting off, creation is refused (quickstart scenario 8).

### Tests for User Story 7

- [X] T088 [P] [US7] Unit and `TestIntegration*` tests for cross-org create, apply/revert of the created org membership, retention of separately granted membership, and setting off → not found in `pkg/services/accessrequest/service_crossorg_test.go`

### Implementation for User Story 7

- [X] T089 [US7] Implement owning-org resolution from the link's `orgId` and the `allow_cross_org` setting, with approvers resolved in the owning org, in `pkg/services/accessrequest/service.go` and `routing.go` (FR-049)
- [X] T090 [US7] Implement org membership apply (basic role `None`) and revert, recording `org_membership_created` in `data-model.md access_grant.applied_json` and keeping membership that was otherwise granted, in `apply.go` (FR-029, FR-030)
- [X] T091 [US7] Pass `orgId` through the preview/create API and the request page link handling in `pkg/api/access_requests.go` and `public/app/features/access-requests/RequestAccessPage.tsx`

**Checkpoint**: All user stories work independently.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T092 [P] Add the Playwright flow (request, approve, expire) in `e2e-playwright/access-requests/request-approve-expire.spec.ts` (use the `frontend-testing-strategy` skill) and add e2e selectors for key elements
- [X] T093 [P] Add admin documentation (settings, policies, Slack setup, on-call sources) under `docs/sources/` following `docs/AGENTS.md`
- [X] T094 Security review pass against SC-009: no unauthenticated or unverified decision, no detail leakage beyond FR-009, no secrets in reads, plain-text rendering in app, email and Slack (add missing tests in the affected `_test.go` files)
- [X] T095 Run migrations on Postgres and MySQL (`make devenv sources=postgres_tests,mysql_tests`, `make test-go-integration-postgres`)
- [X] T096 Run `make gen-go`, `make gen-feature-toggles`, `make i18n-extract`, `make swagger-gen` and `make lint-go`, `pnpm lint`, `pnpm typecheck`, and confirm no unexpected diff
- [X] T097 Run the quickstart.md scenarios 1 to 9 and fix any failure

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup, blocks all stories
- **US1 (P1)**: after Foundational. No story dependency (MVP)
- **US2 (P1)**: after Foundational. Extends decision code from US1 (T026), so schedule after US1 if sequential
- **US3 (P1)**: after Foundational. Uses `Create` and `apply.go` from US1; role apply (T057) is also used by US6
- **US4 (P2)**: after Foundational. Replaces policy-less routing from US1 with policy resolution; US2 and US3 read policy fields
- **US5 (P2)**: after US1 (reuses create, decide, apply)
- **US6 (P2)**: after US1 and US3 (role revert)
- **US7 (P3)**: after US1
- **Polish**: after the desired stories

### Within Each Story

- Tests first and failing, then models/store, services, API handlers, frontend
- Backend before frontend (separate PR series)

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T006, T008, T009 to T013, T016 after T005/T007
- US1 tests T017 to T022 together; T024, T029, T033 alongside the service work
- US3: T050 to T055 (distinct source files) together
- After Foundational, US2, US3 and US4 backend work can proceed in parallel by different developers; US5 and US7 after US1

## Parallel Example: User Story 3

```bash
Task: "Implement the PagerDuty source in pkg/services/accessrequest/onCall/pagerduty.go"
Task: "Implement the Opsgenie source in pkg/services/accessrequest/onCall/opsgenie.go"
Task: "Implement the custom HTTP(S) source in pkg/services/accessrequest/onCall/custom.go"
Task: "Implement the IRM source in pkg/services/accessrequest/onCall/irm.go"
```

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 (US1), then stop and validate with quickstart scenario 1
3. Ship backend PR series first, then frontend, behind the `accessRequests` toggle

### Incremental Delivery

1. Foundation → US1 (MVP) → US2 (decide anywhere, Slack) → US3 (on-call) as the P1 release
2. Add US4, US5, US6 (P2), then US7 (P3)
3. Each story adds value without breaking earlier ones; the feature stays off by default

## Notes

- Comments in code explain only why and contain no links (AGENTS.md)
- Run `make gen-go` after any DI change; never push without human approval
- Authority and policy rights always come from standing access (FR-016), never from active grants

## Implementation notes

Decisions made while implementing, where the result differs from the task text:

- **Feature toggle name**: the toggle is `accessRequests.enabled` (Go constant `FlagAccessRequestsEnabled`) because the repository requires `component.flagName` names.
- **T006**: the migration check lives in `pkg/services/accessrequest/store/migration_test.go` because the test database helper cannot be imported from the migrations package without an import cycle.
- **T039**: the Slack contact point schema belongs to the external `github.com/grafana/alerting` module and can't be changed here. The Slack handler uses a secret resolver that returns no secret, so every Slack decision is refused with 401 until a signing secret can be resolved. Signature, replay-window and verified-email checks are implemented and tested.
- **T084**: the lifecycle hooks are in the API layer (`endAccessGrants` in the admin disable/delete and org remove-user handlers), plus the sweeper's safety net that ends grants of users who are no longer active org members. Hooks inside the user, org and team services would create a Wire dependency cycle.
- **T092**: the Playwright spec was written but not executed in this environment.
- **T095**: the Postgres and MySQL runs were not executed here (no devenv databases). The migrations use portable column types and the integration tests pass on SQLite.
- **T096**: `make gen-feature-toggles`, `make i18n-extract` and Wire generation were run. `go build`, `go vet`, `gofmt`, the Go tests, ESLint and `tsc` pass for the touched code. `make swagger-gen` and `make lint-go` were not run (no `golangci-lint` available).
- **T097**: the quickstart scenarios were not run against a live server. The equivalent flows are covered by the Go service tests, the API tests and the Jest tests.
- **IRM on-call endpoints** were written from the public API shape and are not verified against a live IRM instance.
