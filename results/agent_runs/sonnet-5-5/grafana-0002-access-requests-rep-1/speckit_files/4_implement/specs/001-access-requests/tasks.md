---

description: "Task list for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/access-requests-api.md, quickstart.md

**Tests**: Included. plan.md and research R-12 commit to unit tests with fakes, `TestIntegration*` store tests, `synctest` for time logic, frontend RTL tests and one Playwright flow (AGENTS.md: write tests for new functionality). Tests sit before implementation within each story.

**Organization**: Tasks are grouped by user story. Backend and frontend ship as separate PRs (AGENTS.md): all backend tasks (Phases 1-2 and the `pkg/` tasks of each story) land first; `public/app/` and `e2e-playwright/` tasks land second.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1-US8)
- Field constraints are defined in `data-model.md`; tasks cite `data-model.md` `Entity.field` instead of repeating them.

## Path Conventions

- Backend: `pkg/services/accessrequest/` (sub-packages `api/`, `store/`, `oncall/`, `notify/`)
- Frontend: `public/app/features/access-requests/`
- Paths are repository-root relative.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Verify open dependencies, add toggle, settings and package skeleton.

- [X] T001 Verify the dependency notes in `specs/001-access-requests/research.md` R-6 and R-7: check whether the vendored `grafana/alerting` Slack integration schema already has a `signingSecret` field (inspect `go.mod` and the vendored module and `pkg/services/ngalert/`), and whether `pkg/util/proxyutil` or an existing SSRF helper can be reused. Record both outcomes as a short "Resolved at task time" note appended to `specs/001-access-requests/research.md`.
- [X] T002 Add the `accessRequests` feature toggle (experimental) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` and keep the generated files.
- [X] T003 [P] Add the `[access_requests]` settings section (`enabled`, `max_duration` with hard 24h ceiling enforced in code, `sweep_interval`, `allow_cross_org`, `oncall_cache_ttl`, `oncall_allowed_hosts`, `pending_lifetime`, `max_pending_per_user`) in `pkg/setting/settings_access_requests.go`, wire it into `pkg/setting/setting.go`, and add a settings unit test `pkg/setting/settings_access_requests_test.go` covering defaults and ceiling clamping.
- [X] T004 [P] Document the defaults from the configuration contract in `conf/defaults.ini` and `conf/sample.ini`.
- [X] T005 [P] Create the backend package skeleton with `doc`-level files: `pkg/services/accessrequest/model.go` (kinds, target types, states, decision channels as typed constants matching `data-model.md` `access_request.kind`, `access_request.target_type`, `access_request.state`, `access_request_decision.decision`, `access_request_decision.channel`, `access_grant.state`, `access_policy.scope_type`; typed errors) and `pkg/services/accessrequest/accessrequest.go` (Service interface: Preview, Create, Decide, Cancel, Revoke, Extend, Get, List, policy and settings methods).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: SQL schema, store, permissions, metrics, DI wiring. No user story can start before this completes.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T006 Write migrations for `access_request`, `access_request_decision`, `access_grant`, `access_policy` and `access_org_setting` in `pkg/services/sqlstore/migrations/accessrequest_mig.go`, following `data-model.md` for every column, the listed indexes and the unique constraints (`access_request.uid`; `access_request_decision.request_id`+`decider_user_id`; `access_policy.org_id`+`scope_type`+`scope_uid`; `access_policy.oncall_secret` as an encrypted blob). Register in `pkg/services/sqlstore/migrations/migrations.go` and update the golden migration IDs test if present.
- [X] T007 Define the store interface and record types in `pkg/services/accessrequest/store/store.go` (org-scoped queries only; conditional state transitions `WHERE state = ?`; the pending-duplicate check runs in a transaction; sweeper claim `active → reverting`).
- [X] T008 Implement the SQL store in `pkg/services/accessrequest/store/sqlstore.go` for requests, decisions, grants, policies and org settings (parameterized queries, `data-model.md` `access_request.state` transitions, `access_request_decision` append-only, `access_grant.revert_record` JSON, `access_policy.oncall_secret` stored as given ciphertext).
- [X] T009 [P] Write `TestIntegration*` store tests in `pkg/services/accessrequest/store/sqlstore_test.go`: round-trip each entity, concurrent conditional transition has one winner, duplicate decider rejected by `access_request_decision` uniqueness, `(state, ends_at)` sweeper query, org isolation.
- [X] T010 [P] Define permission actions `accessrequests:read`, `accessrequests:decide`, `accessrequests.policies:write` with scopes on `folders:uid:*`, `teams:id:*`, `datasources:uid:*` and org, and register them on the matching Admin fixed roles in `pkg/services/accesscontrol/` (`models.go`/`roles.go` per the existing pattern); add a role-registration test.
- [X] T011 [P] Implement Prometheus metrics in `pkg/services/accessrequest/metrics.go` (`grafana_access_requests_total{kind,state}`, `grafana_access_request_decision_seconds{channel}`, `grafana_access_grants_active`, `grafana_access_oncall_errors_total{source}`, `grafana_access_grant_revert_failures_total`) per `contribute/backend/instrumentation.md`, registered once.
- [X] T012 [P] Implement structured audit logging helper in `pkg/services/accessrequest/audit.go` (log every create, decision, apply, revert, policy change with actor; mirror to `pkg/services/auditing` when available; never log secrets) with a test that secret values are not emitted.
- [X] T013 Implement the service skeleton in `pkg/services/accessrequest/service.go` (constructor, feature gate check using toggle, `[access_requests] enabled` and org setting `access_org_setting.enabled`) and register providers in `pkg/server/wire_core.go`; run `make gen-go`.
- [X] T014 Register the HTTP route group skeleton in `pkg/services/accessrequest/api/api.go` and hook it from `pkg/api/` route registration; every route returns 404 when the toggle or setting is off (with a test in `pkg/services/accessrequest/api/api_test.go`).

**Checkpoint**: Foundation ready; user stories can begin.

---

## Phase 3: User Story 1 - Request access to something I was linked to (Priority: P1) 🎯 MVP

**Goal**: A user without access sees a request page for a dashboard, folder or data source, submits a request, an approver approves it, and the requester receives ordinary access.

**Independent Test**: As a Viewer, open a dashboard link in a folder you cannot see, submit, approve as the folder admin, confirm the dashboard opens at the requested level. (Loss of access at window end is verified once US5's sweeper exists.)

### Tests for User Story 1

- [X] T015 [P] [US1] Unit tests for create-request validation in `pkg/services/accessrequest/service_test.go`: invalid level for target type, duration bounds, home mismatch (FR-006), Server Admin / org Admin requester refused (FR-003), redundant level, duplicate pending, pending limit; cite `data-model.md` `access_request.level`, `access_request.duration_seconds`, `access_request.home_type`, `access_request.home_uid`.
- [X] T016 [P] [US1] Preview privacy and anti-enumeration tests in `pkg/services/accessrequest/preview_test.go`: identical body for nonexistent IDs and cross-org-disabled IDs, minimal field set only (FR-033, R-10).
- [X] T017 [P] [US1] `TestIntegration*` apply/revert round-trip for dashboard, folder and data source permissions in `pkg/services/accessrequest/grants_test.go`: apply records `access_grant.revert_record`, revert is conditional and preserves separately obtained access (FR-016), caches invalidated (FR-015).
- [X] T018 [P] [US1] Cross-org tests in `pkg/services/accessrequest/crossorg_test.go`: request created in owning org, org membership added with role `None` and recorded in `access_grant.revert_record`, disabled by `allow_cross_org` returns 403.
- [X] T019 [P] [US1] API tests for `GET /preview`, `POST /requests`, `GET /requests/{uid}`, `POST /requests/{uid}/decision` happy path and error codes (400/403/409/429) in `pkg/services/accessrequest/api/requests_test.go`.

### Implementation for User Story 1

- [X] T020 [US1] Implement home derivation and default approver resolution (home admins; org admins for org home) in `pkg/services/accessrequest/approvers.go` using folder ancestry via the folder service (FR-005, FR-007; policy lookup is added in US2/US7).
- [X] T021 [US1] Implement `Preview` in `pkg/services/accessrequest/preview.go`: minimal shape from contracts, neutral not-available response (R-10), cross-org handling per `allow_cross_org` (R-14), never reading data source secrets.
- [X] T022 [US1] Implement `Create` in `pkg/services/accessrequest/service.go`: validation per `data-model.md` `access_request` Validation section, generate unguessable `access_request.uid`, snapshot approvers and caps into `access_request.policy_snapshot`, capture `access_request.resource_summary`, set `access_request.pending_until` from `pending_lifetime`.
- [X] T023 [US1] Implement the apply/revert engine for resource grants in `pkg/services/accessrequest/grants.go` using `resourcepermissions.Service` for folders, dashboards and data sources; populate `access_grant.revert_record` (`previous_permission`, `permission_set`, `org_membership_added`); conditional revert; clear access-control caches on apply and revert; read-time `ends_at` check (R-2).
- [X] T024 [US1] Implement basic `Decide` for single-approval approve and deny in `pkg/services/accessrequest/service.go`: eligibility evaluated at decision time (FR-013), conditional `pending → approved|denied` transition, write `access_request_decision`, apply grant on approval inside the flow, emit metrics and audit logs.
- [X] T025 [US1] Implement HTTP handlers for `GET /preview`, `POST /requests`, `GET /requests/{uid}`, `POST /requests/{uid}/decision` in `pkg/services/accessrequest/api/requests.go` with request/response types in `api/types.go` and swagger annotations; run `make swagger-gen`.
- [X] T026 [US1] Add the frontend settings flag and the dashboard/folder/datasource not-found hook in `pkg/api/` (frontend settings exposure only; per R-13 server 404 responses stay unchanged).

### Frontend for User Story 1 (second PR)

- [X] T027 [P] [US1] RTK Query endpoints for preview, create, get and decision in `public/app/features/access-requests/api/accessRequestsApi.ts` with types.
- [X] T028 [P] [US1] Component tests in `public/app/features/access-requests/RequestAccessPage.test.tsx` (card shown, level options per kind, duration default, submit, redirect on approval, neutral not-available state, cross-org-disabled message) following `frontend-testing-strategy`.
- [X] T029 [US1] Implement `public/app/features/access-requests/RequestAccessPage.tsx` and shared `RequestCard.tsx` (resource card, level picker, duration, justification, pending status with approvers and destinations, polling redirect on approval); add i18n keys.
- [X] T030 [US1] Add lazy route `/access-request/:kind/:uid` in `public/app/routes/routes.tsx` and route 403/404 loads of dashboards, folders and data sources to it when the feature is enabled in `public/app/features/{browse-dashboards,dashboard-scene,datasources}`; behavior unchanged when off. Run `make i18n-extract`.

**Checkpoint**: US1 delivers request → approve → access for resources (MVP).

---

## Phase 4: User Story 2 - Owners decide, and nobody approves their own request (Priority: P1)

**Goal**: Correct approver routing from policy/fallbacks, requester exclusion in every channel, two-approval flow, scope limits.

**Independent Test**: Create requests for a folder, a team and a data source; verify each reaches the right approvers; a requester who is also an approver cannot approve their own request.

### Tests for User Story 2

- [X] T031 [P] [US2] Table-driven unit tests in `pkg/services/accessrequest/approvers_test.go`: policy → home admins → org admins fallback, deleted approvers, requester always excluded (even org admin/folder admin/listed approver), `no_eligible_approver` flag (`data-model.md` `access_request.no_eligible_approver`).
- [X] T032 [P] [US2] Decision tests in `pkg/services/accessrequest/decide_test.go`: two required approvals (`data-model.md` `access_request.required_approvals`), second distinct approver approves, any deny denies, same approver cannot count twice (`access_request_decision.decider_user_id` uniqueness), concurrent decisions use `synctest`/goroutines with a single winner, eligibility re-evaluated at decision time, scope check FR-009, self-decision returns 403 and writes no row.

### Implementation for User Story 2

- [X] T033 [US2] Extend `pkg/services/accessrequest/approvers.go`: nearest-ancestor folder policy walk then org default (R-4), policy approvers (users and teams), fallbacks, requester exclusion, `no_eligible_approver` marking.
- [X] T034 [US2] Extend `Decide` in `pkg/services/accessrequest/service.go` for required approvals 1 or 2, distinct-approver counting, first-decision-wins with `409` message, org admin override rights, and FR-009 scope enforcement.
- [X] T035 [US2] Implement `Cancel` (requester, pending only) and `Revoke` hooks stubs wired to the API in `pkg/services/accessrequest/api/requests.go`; ensure the decision endpoint maps errors to 403/409 per the contract.
- [X] T036 [US2] Integration test for resolution across folder, team and data source homes in `pkg/services/accessrequest/approvers_integration_test.go` (`TestIntegration*`).

**Checkpoint**: US1 + US2 give the safe core loop.

---

## Phase 5: User Story 5 - Time-boxed grants: expiry, reminders, extension, early revoke (Priority: P2)

**Goal**: Every grant ends on its own, exactly reverting what it applied; extend and revoke work. (Placed before US3/US4 because US1's "access ends" depends on it.)

**Independent Test**: Approve a short grant of each kind (resource permission, team membership, role change), advance time past the end, verify each is reverted and unrelated access given meanwhile is untouched.

### Tests for User Story 5

- [X] T037 [P] [US5] `synctest` sweeper tests in `pkg/services/accessrequest/sweeper_test.go`: expiry within one interval, catch-up after downtime, pending lifetime → `cancelled` with `access_request.cancel_reason = pending_expired`, 15-minute reminder only for grants ≥30 minutes and sent once (`access_grant.reminder_sent_at`), retry bookkeeping (`access_grant.revert_attempts`, sanitized `access_grant.last_error`), two concurrent sweepers revert once.
- [X] T038 [P] [US5] `TestIntegration*` revert-exactness tests in `pkg/services/accessrequest/grants_revert_test.go`: role restored only if still the granted one, permission removed only if unchanged, org membership dropped only if no other access remains, team membership not removed if already present before.
- [X] T039 [P] [US5] Extension and revoke tests in `pkg/services/accessrequest/extend_test.go`: extension creates linked request (`access_request.extends_grant_id`), approval moves `access_grant.ends_at` capped by policy max, deny leaves it unchanged, only while active, early revoke by eligible approver or org admin sets state `revoked`.

### Implementation for User Story 5

- [X] T040 [US5] Extend `pkg/services/accessrequest/grants.go` with team-membership and role-elevation apply/revert (`revert_record` fields `team_member_before`, `role_before`, `role_set`, `org_membership_added`), `access_grant.state` `reverting` claim before undo, failure bookkeeping and `grafana_access_grant_revert_failures_total`.
- [X] T041 [US5] Implement the sweeper background service in `pkg/services/accessrequest/sweeper.go`: `serverlock`-guarded tick at `sweep_interval`, run on startup, expiry (`approved → expired`), pending lifetime, reminders, revert retries; register in the background-services registry (`pkg/server/wire_core.go`, run `make gen-go`).
- [X] T042 [US5] Implement `Extend` and `Revoke` in `pkg/services/accessrequest/service.go` and handlers `POST /requests/{uid}/extend` and `/revoke` in `pkg/services/accessrequest/api/requests.go` (R-9, FR-019, FR-020).
- [X] T043 [US5] Ensure grants for a disabled org are still reverted (US7-7) and that cancellation on target deletion sets `access_request.cancel_reason = target_deleted`; add tests in `pkg/services/accessrequest/sweeper_test.go`.
- [X] T044 [P] [US5] Frontend: Extend and Revoke actions with remaining-time display on `public/app/features/access-requests/RequestCard.tsx` plus tests in `RequestCard.test.tsx`.

**Checkpoint**: Grants are time-boxed end to end; US1's independent test is fully verifiable.

---

## Phase 6: User Story 3 - Approve or deny from Slack and email (Priority: P2)

**Goal**: Notifications to approvers and requesters; decisions from email links and verified Slack buttons.

**Independent Test**: Folder policy with Slack contact point; click Approve as a user whose email matches a Grafana user; decision recorded for that user via channel Slack and the message updates.

### Tests for User Story 3

- [X] T045 [P] [US3] Slack signature tests in `pkg/services/accessrequest/api/slack_test.go`: valid, tampered body, stale timestamp (>5 min), missing headers, missing signing secret → 401 and no state change; replayed call is idempotent; clicker matching cases (no match, ambiguous, not approver, requester, already decided) give ephemeral responses; case-insensitive email match.
- [X] T046 [P] [US3] Notification tests in `pkg/services/accessrequest/notify/notify_test.go`: approvers notified in-app and by email, requester never notified of own request as an approver, decision notifications, link-only Slack message when no signing secret, `access_request.notify_destinations` records channel names only.

### Implementation for User Story 3

- [X] T047 [US3] If T001 found no `signingSecret` in the Slack integration, add it to the ngalert receiver settings layer under `pkg/services/ngalert/` as a secure setting; otherwise reuse the existing field. Add tests for secure-setting handling.
- [X] T048 [P] [US3] Add email templates (new request, decision, expiry reminder with Extend link) under `public/emails/` and register them in `pkg/services/notifications/`.
- [X] T049 [P] [US3] Implement in-app notification/inbox feed support and email sending in `pkg/services/accessrequest/notify/notify.go`.
- [X] T050 [US3] Implement the Slack message builder/updater in `pkg/services/accessrequest/notify/slack.go` reading the contact point through the alerting receiver provisioning service, bot-token and incoming-webhook types, buttons only when a signing secret exists, `chat.update`/`response_url` update after decision (R-6, FR-032).
- [X] T051 [US3] Implement `POST /slack/actions` in `pkg/services/accessrequest/api/slack.go`: HMAC-SHA256 `v0` verification with constant-time compare and 5-minute window, clicker lookup by verified email (payload, else `users.info`), calls the shared `Decide()` with channel `slack`; public route excluded from session auth in `pkg/api/` registration.
- [X] T052 [US3] Implement email-link decision handling: links open the request page (`/access-request/...`) where the approver decides with channel `web`/`email` recorded; add the `email` channel attribution via a signed `via=email` query hint recorded on the decision, in `pkg/services/accessrequest/api/requests.go`.
- [X] T053 [US3] Call notifications from `Create`, `Decide`, `Cancel`, expiry reminder in `pkg/services/accessrequest/service.go` and `sweeper.go`; record `access_request_decision.channel` for each path.

**Checkpoint**: Decisions possible from web, email and Slack, with verified identity.

---

## Phase 7: User Story 4 - Incident elevation with on-call auto-approval (Priority: P2)

**Goal**: Requests auto-approve when the requester is on call per the policy's source; fail closed otherwise; role elevation request kind.

**Independent Test**: Policy with an on-call source listing the requester → approved within seconds, history shows "On-call schedule", reverts at window end; non-on-call goes to humans.

### Tests for User Story 4

- [X] T054 [P] [US4] Table-driven SSRF tests in `pkg/services/accessrequest/oncall/ssrf_test.go`: loopback, link-local, private, metadata IPs, DNS rebinding after resolution, redirects, operator allowlist (`oncall_allowed_hosts`).
- [X] T055 [P] [US4] Source client tests with stub HTTP servers in `pkg/services/accessrequest/oncall/sources_test.go` for IRM, PagerDuty, Opsgenie US/EU and custom JSON path: case-insensitive email match, timeout (3s), >64KB response, malformed JSON, ambiguity, all failing closed and incrementing `grafana_access_oncall_errors_total`.
- [X] T056 [P] [US4] `synctest` cache TTL tests in `pkg/services/accessrequest/oncall/cache_test.go` (30s default, per-policy, never longer than configured).
- [X] T057 [P] [US4] Role elevation tests in `pkg/services/accessrequest/role_test.go`: home is the org, `context_folder_uid` informational only, never auto-approved for Admin, Editor auto-approval only under org default policy with an on-call source, org setting `access_org_setting.role_elevation_enabled` off refuses, role restored only if unchanged.

### Implementation for User Story 4

- [X] T058 [US4] Implement the SSRF-guarded HTTP client in `pkg/services/accessrequest/oncall/client.go` (3s timeout, 64KB limit, dialer `Control` hook, redirect re-validation, allowlist) reusing the helper identified in T001 where possible.
- [X] T059 [P] [US4] Implement the `oncall.Source` interface and the IRM, PagerDuty, Opsgenie and custom sources in `pkg/services/accessrequest/oncall/{source,irm,pagerduty,opsgenie,custom}.go`.
- [X] T060 [US4] Implement the per-policy TTL cache in `pkg/services/accessrequest/oncall/cache.go`.
- [X] T061 [US4] Integrate auto-approval into `Create` in `pkg/services/accessrequest/service.go`: on a positive lookup, record a decision with `access_request_decision.decider_user_id` null, `decider_label` `On-call schedule`, channel `oncall`; fail closed on any error; apply the Admin/Editor role rules (FR-023, R-5).
- [X] T062 [US4] Implement role-elevation validation (`data-model.md` `access_request.level` Editor/Admin for `kind=role`) and its approvers (org admins or org default policy approvers) in `pkg/services/accessrequest/approvers.go` and `service.go`, plus org-admin informing of the context folder's admins.
- [X] T063 [P] [US4] Frontend: role-elevation entry point on the dashboard view and on-call approval state in `RequestAccessPage.tsx`/`RequestCard.tsx` under `public/app/features/access-requests/`, with tests.

**Checkpoint**: On-call auto-approval and role elevation work, failing closed.

---

## Phase 8: User Story 6 - Request to join a team (Priority: P3)

**Goal**: Request Member of a team, time-boxed or permanent if policy allows.

**Independent Test**: Request team membership, approve as team admin, verify membership and (time-boxed) removal at the end.

- [X] T064 [P] [US6] Tests in `pkg/services/accessrequest/team_test.go`: permanent allowed only with `data-model.md` `access_policy.allow_permanent`, otherwise duration ≤ policy max (`access_request.duration_seconds` null only for permanent team membership), redundant when already a member, permanent grant has null `access_grant.ends_at` and is not swept.
- [X] T065 [US6] Implement team-kind validation and team home resolution (home = team, approvers from team policy or team admins) in `pkg/services/accessrequest/service.go` and `approvers.go`; apply/revert already in `grants.go` (T040).
- [X] T066 [P] [US6] Frontend: "Request to join" action on the team page in `public/app/features/teams/` using `RequestAccessPage.tsx`, with a permanent-option toggle driven by preview `allowPermanent`, plus tests.

---

## Phase 9: User Story 7 - Manage approval policies and org settings (Priority: P3)

**Goal**: Policy CRUD, org settings and on-call source testing.

**Independent Test**: As a folder admin edit the policy (two approvals, max 2h, Slack contact point) and verify new requests follow it; a non-admin cannot edit it.

### Tests for User Story 7

- [X] T067 [P] [US7] Policy service tests in `pkg/services/accessrequest/policy_test.go`: `access_policy.required_approvals` 1 or 2, effective max = min(`access_policy.max_duration_seconds`, instance ceiling) returned alongside stored value, `access_policy.allowed_kinds` refusing disallowed kinds, one org default per `access_policy.scope_type=org`, pending requests keep their snapshot, `access_policy.updated_by` audit, `slack_signing_secret_missing` warning.
- [X] T068 [P] [US7] Secret-handling tests in `pkg/services/accessrequest/policy_secret_test.go`: `access_policy.oncall_secret` and headers encrypted via the secrets service, write-only (response has only `hasSecret: true`), absent from logs and responses; `access_policy.oncall_source` validated and stored without secrets.
- [X] T069 [P] [US7] API authorization tests in `pkg/services/accessrequest/api/policies_test.go`: Admin on home or org admin may write, others refused (403), org settings org-admin only; test-source returns bounded redacted excerpt and is SSRF-guarded.

### Implementation for User Story 7

- [X] T070 [US7] Implement policy CRUD, validation and secret handling in `pkg/services/accessrequest/policy.go` (fields per `data-model.md` `access_policy.approvers`, `access_policy.default_duration_seconds`, `access_policy.contact_point_uid`, `access_policy.allow_permanent`); record audit entries for every change (US7-6).
- [X] T071 [US7] Implement org settings (`access_org_setting.enabled`, `access_org_setting.role_elevation_enabled`) in `pkg/services/accessrequest/orgsettings.go` and enforce them in `Create`.
- [X] T072 [US7] Implement handlers `GET|PUT /policies/{scopeType}/{scopeUid}`, `GET|PUT /policies/org-default`, `POST /policies/.../test-source`, `GET|PUT /settings` in `pkg/services/accessrequest/api/policies.go` with RBAC (`accessrequests.policies:write`) and swagger annotations; run `make swagger-gen`.
- [X] T073 [US7] Make `Create` and `Preview` consume the effective policy (allowed kinds, default/max duration, approvals) in `pkg/services/accessrequest/service.go` and `preview.go`.
- [X] T074 [P] [US7] Frontend: RTK Query policy and settings endpoints in `public/app/features/access-requests/api/policiesApi.ts`.
- [X] T075 [P] [US7] Frontend tests for the editor and org settings in `public/app/features/access-requests/policy/PolicyEditor.test.tsx` and `OrgSettings.test.tsx`.
- [X] T076 [US7] Implement `public/app/features/access-requests/policy/PolicyEditor.tsx` (approvers, approvals, durations with effective-max display, kinds, contact point, on-call source with test button and replace-only secrets) and `OrgSettings.tsx`; add the Policy tab next to *Permissions* in `public/app/features/{browse-dashboards,teams,datasources}` and an org settings route in `public/app/routes/routes.tsx`.

---

## Phase 10: User Story 8 - Request card, history and inbox (Priority: P3)

**Goal**: Shared card with timeline, "my requests" and "awaiting me" views, visibility limits.

**Independent Test**: Create and decide a request; verify card and timeline for requester, approver and org admin, and that an unrelated user cannot see it.

- [X] T077 [P] [US8] Visibility tests in `pkg/services/accessrequest/api/visibility_test.go`: only requester, resolved approvers and org admins can get a request/timeline (403 otherwise); `resourceSummary` only for approvers and org admins; list returns only visible requests, paged, filterable by `role` and `state`.
- [X] T078 [US8] Implement `Get` (card with timeline of decisions including channel and time), `List` (requester/approver views, paging) in `pkg/services/accessrequest/service.go` and the role-checked serializer in `api/types.go`; wire `GET /requests` in `api/requests.go`.
- [X] T079 [P] [US8] Frontend tests in `public/app/features/access-requests/Inbox.test.tsx` and `RequestCard.test.tsx` (timeline, tabs for my requests and awaiting me, approve/deny actions, hidden resource summary for requester).
- [X] T080 [US8] Implement `public/app/features/access-requests/Inbox.tsx` and timeline in `RequestCard.tsx`; add the `/access-requests` lazy route in `public/app/routes/routes.tsx` and a nav entry gated by the feature flag.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T081 [P] End-to-end Playwright flow (request → approve → revoke) in `e2e-playwright/access-requests/request-approve.spec.ts` per `frontend-testing-strategy` (use `add-e2e-selectors` for new selectors).
- [X] T082 [P] Verify the off state from quickstart §7: `404` from `/api/access-requests/*` and unchanged not-found behavior, test in `pkg/services/accessrequest/api/api_test.go` and a frontend test.
- [X] T083 [P] Security pass: grep logs and responses in tests for secrets, confirm no secret leaves any serializer, review SQL for org scoping in `pkg/services/accessrequest/store/`.
- [ ] T084 Run quickstart.md validation steps 1-7 manually against `make run`; fix gaps found.
- [ ] T085 Run `make gen-feature-toggles`, `make gen-go`, `make swagger-gen`, `make i18n-extract`, `make lint-go`, `pnpm lint`, `pnpm typecheck`, `go test ./pkg/services/accessrequest/...` and the jest suite; commit generated files.

---

## Dependencies & Execution Order

- **Phase 1 → Phase 2** blocks everything. T001 informs T047 and T058.
- **US1 (P1)** starts after Phase 2. **US2 (P1)** extends US1's `approvers.go`/`Decide` (depends on T020-T024).
- **US5** depends on US1 (grant engine) and extends it to team/role kinds; US6 and US4's role elevation reuse T040.
- **US3** depends on US1 + US2 (shared `Decide()`); **US4** depends on US1 + US2 (policies are consumed via US7 for real configuration, but tests can seed policies in the store).
- **US7** depends on Phase 2; US3/US4 are fully configurable only once US7 ships, but are testable with seeded policies.
- **US8** depends on US1.
- **Polish** depends on all desired stories.
- Frontend tasks depend on the backend API of their story; ship as the second PR.

Suggested order: Setup → Foundational → US1 → US2 → US5 → US3 → US4 → US7 → US6 → US8 → Polish.

## Parallel Opportunities

- Setup: T003, T004, T005 together.
- Foundational: T009, T010, T011, T012 together after T008.
- US1: tests T015-T019 together; frontend T027/T028 together.
- US3: T048, T049 in parallel; US4: T054-T057 tests and T059 sources in parallel.
- US7: T067-T069 together, then T074/T075.
- Different stories can be staffed in parallel after US1+US2 land (US3, US4, US5, US7).

## Implementation Strategy

- **MVP**: Phases 1-2, US1, US2 and US5's sweeper (T037-T043) so the core loop is safe and time-boxed. Frontend for US1 follows as the second PR.
- **Increment 2**: US3 (Slack/email), US4 (on-call and role elevation).
- **Increment 3**: US7 (policies UI), US6 (teams), US8 (inbox), Polish.
- Validate each story at its checkpoint using its Independent Test before proceeding.

## Implementation notes

- T047: the vendored `grafana/alerting` Slack schema has no `signingSecret` field and it cannot be changed from this repository. The adapter reads `signingSecret` from the contact point's secure settings when present (tested in `adapters/wiring_test.go`); without it messages are link-only and the policy editor warns.
- T084 (manual quickstart run) and the parts of T085 that need `make swagger-gen`, `make i18n-extract`, `pnpm lint`, `pnpm typecheck` and the jest suite were not run in this environment (no `node_modules`, no running instance). `make gen-feature-toggles` and the Wire generation were done, and the Go tests, `go vet` and `go build` pass. They stay open.
