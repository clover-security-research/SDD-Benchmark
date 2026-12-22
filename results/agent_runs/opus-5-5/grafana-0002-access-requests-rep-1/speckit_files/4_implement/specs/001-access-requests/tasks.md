---

description: "Task list for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD, but the plan's gate G3 and research R20 make tests part of the deliverable (the repository's AGENTS.md requires tests for new functionality, `testing/synctest` for time-dependent Go logic, `TestIntegration*` only for SQL-matrix tests, and the `frontend-testing-strategy` skill for frontend tests). Test tasks are listed before implementation in each story; write them first and make sure they fail.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Backend** (PR series 1): `pkg/services/accessrequests/` (subpackages `slack/`, `oncall/`, `accessrequeststest/`), plus `pkg/setting/`, `pkg/services/sqlstore/migrations/`, `pkg/services/featuremgmt/`, `pkg/services/accesscontrol/ossaccesscontrol/`, `pkg/api/`, `pkg/server/`, `pkg/registry/backgroundsvcs/`, `pkg/services/navtree/navtreeimpl/`, `emails/`, `pkg/tests/api/accessrequests/`
- **Frontend** (PR series 2): `public/app/features/access-requests/` plus integration points in existing pages, `packages/grafana-*`, `e2e-playwright/`
- Backend and frontend tasks must land in separate PRs (AGENTS.md). Backend tasks of a story are always ordered before its frontend tasks.

## Data-model citations

Constrained fields are cited as `data-model.md` *Entity*.`field`, where *Entity* is the section heading in [data-model.md](./data-model.md): **Access Request** (`access_request`), **Decision** (`access_request_decision`), **Grant** (`access_request_grant`), **Timeline event** (`access_request_event`), **Approval Policy** (`access_request_policy`), **Org Access Requests Settings** (`access_request_org_settings`), **In-app notification** (`access_request_notification`), **Resource Summary** (value object), and **Enumerations**. data-model.md is canonical for every cited constraint; tasks only state constraints that add to or narrow it.

## Decisions taken while generating tasks (no one available to ask)

- **Tests included** (see above).
- **Home derivation, effective-policy resolution and the single eligibility function are Foundational**, because every story (including the P1 MVP, whose approver is a folder admin) depends on them. Policy *CRUD*, multi-approval counting and policy-limit enforcement belong to US2.
- **The inbox (`/access-requests`, *My requests* / *To decide*) is in US1**, because the US1 approver flow needs a place to decide; US8 adds the org-admin *All* tab and org settings.
- **The `via=email` decision channel and the email link landing are in US4** (spec Story 4.5); US1 records web decisions and sends email notifications whose links open the card.
- **Data source requests are capability-gated (research R4)** in US1; in OSS the kind is offered only when `dspermissions.enforcement` is licensed.
- **The `grafana/alerting` Slack `signingSecret` schema change is an external dependency**; US4 code tolerates its absence (research R11 fallback).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, configuration and package skeleton

- [X] T001 Add the `accessRequests` feature toggle (stage experimental, owner `identityAccessTeam`, `Generate{Go: true, React: true}`) to `pkg/services/featuremgmt/registry.go` per contracts/settings.md, then run `make gen-feature-toggles` and commit the regenerated `pkg/services/featuremgmt/toggles_gen.*` and `packages/grafana-data/src/types/featureToggles.gen.ts`
- [X] T002 [P] Add the `[access_requests]` section with every key and default from contracts/settings.md (`enabled`, `max_grant_duration`, `sweep_interval`, `cross_org_requests`, `oncall_cache_ttl`, `oncall_allowed_destinations`, `slack_app_signing_secret`, `pending_request_ttl`, `max_pending_per_user`) to `conf/defaults.ini` and a commented copy to `conf/sample.ini`
- [X] T003 [P] Create `pkg/setting/setting_access_requests.go` with `AccessRequestsSettings` and `readAccessRequestsSettings`, applying the clamping rules in contracts/settings.md (24h ceiling with startup warning, sweep interval 10s–60s, cache TTL ≤ 5m, destination list parsed into hostnames / `*.domain` / CIDRs), call it from `pkg/setting/setting.go` to populate `cfg.AccessRequests`, and add table tests in `pkg/setting/setting_access_requests_test.go`
- [X] T004 Create `pkg/services/accessrequests/accessrequests.go` with the `Service` interface (Preview, Create, Get, Timeline, List, Cancel, Decide, Revoke, policy get/effective/upsert/delete/test-source, org settings get/update, notifications list/unread-count/mark-read) and the package logger `log.New("accessrequests")`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, storage, RBAC, routing core, service wiring and frontend plumbing used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Backend core

- [X] T005 Define in `pkg/services/accessrequests/models.go` the Go enums from data-model.md **Enumerations** (`RequestKind`, `TargetKind`, `Level`, `HomeKind`, `RequestState`, `GrantState`, `DecisionOutcome`, `Channel`, `CancelReason`, `OnCallSourceType`), the row structs for all seven tables, the API DTOs from contracts/rest-api.md (`Target`, `AccessRequest`, `RequestSummary`, `TimelineEvent`, preview/create/policy/settings bodies), and `errutil` errors for every `accessrequests.*` messageId listed in contracts/rest-api.md (`invalid`, `durationTooLong`, `kindNotAllowed`, `permanentNotAllowed`, `elevationDisabled`, `kindUnavailable`, `duplicate`, `alreadyHasAccess`, `coveredByGrant`, `identityNotAllowed`, `tooManyPending`, `alreadyDecided`, `notEligible`, `disabledForOrg`, `destinationNotAllowed`)
- [X] T006 Create `pkg/services/sqlstore/migrations/accessrequests_mig.go` creating the seven tables with the column types, nullability, defaults and indexes exactly as in data-model.md — including the unique `data-model.md` Access Request.`uid`, the duplicate-rule unique index over Access Request.`org_id`/`requester_user_id`/`kind`/`target_kind`/`target_uid`/`pending_key`, length limits of Access Request.`justification` and Decision.`note`, nullable Access Request.`duration_seconds`/`decided_at`/`extends_grant_id`, the unique Decision index over Decision.`request_id`/`actor_user_id`/`actor_kind`, nullable Grant.`end_at`, Grant.`last_error` length, unique Approval Policy.`uid` and Approval Policy.`org_id`/`owner_kind`/`owner_uid`, Org Access Requests Settings.`org_id` primary key, and the In-app notification index; register it in `pkg/services/sqlstore/migrations/migrations.go` and add its IDs to `pkg/services/sqlstore/migrations/migration_ids_golden_test.go`
- [X] T007 Implement the SQL store in `pkg/services/accessrequests/store.go` (interface) and `pkg/services/accessrequests/database.go` (xorm sessions, org-scoped queries; "mine" by requester across orgs): insert/get/list requests with filters, conditional transitions `UPDATE … WHERE state='pending' AND version=?` per data-model.md Access Request.`state` and Access Request.`version` (zero rows → `alreadyDecided`), maintenance of Access Request.`pending_key` on every transition out of `pending`, pending-count query for the per-user cap, decision/event/grant/policy/org-settings/notification CRUD, sweeper batch queries (batch size 500) keyed on Grant.`state`/Grant.`end_at`, and an `EXISTS` query for active grants
- [X] T008 [P] Write `TestIntegrationAccessRequestsStore` in `pkg/services/accessrequests/database_test.go`: duplicate pending rejected by the unique index and allowed again after the first leaves `pending`; conditional transition fails on stale version; same approver cannot insert two Decision rows; "mine" query spans orgs; sweeper batch queries return only due grants
- [X] T009 [P] Create `pkg/services/accessrequests/accesscontrol.go` with the action constants from research R9 (`accessrequests:read`, `accessrequests:decide`, `accessrequests.policies:read`, `accessrequests.policies:write`, `accessrequests.settings:read`, `accessrequests.settings:write`, `accessrequests.elevation:write`), home-scope helpers (`folders:uid:`, `teams:id:`, `datasources:uid:`, org), the `fixed:accessrequests:admin` fixed role granted to basic role `Admin` declared via `DeclareFixedRoles`, and the row-visibility filter for FR-046 (requester OR org admin OR `accessrequests:read` on home scope OR named approver)
- [X] T010 [P] Add `accessrequests:read`, `accessrequests:decide`, `accessrequests.policies:read` and `accessrequests.policies:write` to the Admin action sets in `pkg/services/accesscontrol/ossaccesscontrol/folder.go` and `pkg/services/accesscontrol/ossaccesscontrol/team.go` (not to dashboard Admin, research R9), and extend the existing permission-set tests in that package (`resource_permissions_registrations_test.go`) to assert them
- [X] T011 [P] Create `pkg/services/accessrequests/metrics.go` registering the R17 collectors with `promauto.With(reg)` and closed label sets, following `contribute/backend/instrumentation.md`
- [X] T012 [P] Create `pkg/services/accessrequests/audit.go` with the `AuditSink` interface, a no-op OSS implementation, and a helper that logs create/decision/auto-approval/apply/revert/revoke/policy-change/Slack-rejection events (request UID, org, actor ID, kind, outcome; never justification secrets, tokens, headers or on-call bodies — FR-054)
- [X] T013 Implement non-elevation home derivation in `pkg/services/accessrequests/home.go` (FR-009, research R5): dashboard → containing folder (root/General → org), folder → itself, data source → itself, team → itself, producing `data-model.md` Access Request.`home_kind` and Access Request.`home_uid`; any client-supplied home is never read
- [X] T014 Implement effective-policy resolution in `pkg/services/accessrequests/policy.go`: home's own policy → nearest ancestor folder via `folder.Service.GetParents` → org default (owner `org`) → built-in defaults (1 approval, default 1h, max = instance max, all kinds), returning the policy and its source owner, keyed by `data-model.md` Approval Policy.`owner_kind`/Approval Policy.`owner_uid`; for team and data source homes without own policy only the org default's duration/kind limits apply
- [X] T015 Implement the single eligibility function and approver resolution in `pkg/services/accessrequests/eligibility.go` following research R5 steps 1–5 (requester never eligible; org admins always; elevation → org admins or org-admin-named elevation approvers from `data-model.md` Approval Policy.`elevation_approver_user_ids`/`elevation_approver_team_ids`; named approvers from Approval Policy.`approver_user_ids`/`approver_team_ids` must still hold `accessrequests:decide` on the home; otherwise `accessrequests:decide` on the home scope), and `ResolveApprovers` using `SearchUsersPermissions`, dropping the requester, capping notified approvers at 50 and setting Access Request.`no_approver_available` when none remain
- [X] T016 [P] Write unit tests `pkg/services/accessrequests/home_test.go`, `pkg/services/accessrequests/policy_test.go` (inheritance through nested folders, org default, built-in defaults) and `pkg/services/accessrequests/eligibility_test.go` (requester excluded even when sole folder admin; org admin fallback; named approver who lost Admin is ineligible; no approver → flag) using `actest`/`foldertest` fakes
- [X] T017 Implement `pkg/services/accessrequests/summary.go`: build the approver-level snapshot stored in `data-model.md` Access Request.`summary_snapshot` for dashboards, folders (direct dashboards, max 50), data sources and teams, and redact per viewer per `data-model.md` Resource Summary (requester view live; approver/org-admin view from snapshot; data source user name, credentials and secure fields never included), with tests in `pkg/services/accessrequests/summary_test.go`
- [X] T018 [P] Implement `pkg/services/accessrequests/ratelimit.go`: per-user token buckets in an expirable LRU for create (5/min burst 10) and preview (30/min burst 30), plus a per-IP + global limiter type reused by the Slack endpoint (research R16, R11); tests with `testing/synctest` in `pkg/services/accessrequests/ratelimit_test.go`
- [X] T019 Implement the notification fan-out in `pkg/services/accessrequests/notify.go`: write In-app notification rows (`data-model.md` In-app notification.`type`), send emails via `notifications.Service` `SendEmailCommand` with plain-text-escaped data, record Access Request.`notified_approver_ids` and Access Request.`notified_channels`, and expose a `ChatNotifier` hook that is a no-op until US4
- [X] T020 Implement `pkg/services/accessrequests/provider.go` (`ProvideService` with dependencies from plan.md Technical Context) and the route group in `pkg/services/accessrequests/api.go` under `/api/access-requests` with the availability middleware from contracts/rest-api.md (toggle or instance `enabled` off → `404`; org disabled via `data-model.md` Org Access Requests Settings.`enabled` → `403 accessrequests.disabledForOrg` except reads), and the identity check rejecting service accounts, API keys, anonymous and render identities with `403 accessrequests.identityNotAllowed`; add the provider to `pkg/server/wire.go` and run `make gen-go`
- [X] T021 Create the background sweeper skeleton in `pkg/services/accessrequests/sweeper.go` as a `registry.BackgroundService` ticking at `cfg.AccessRequests.SweepInterval` under `serverlock.LockExecuteAndRelease("access-requests-sweep", …)`, running when the feature is enabled **or** any active grant exists (research R7), with an ordered list of step functions filled in by later tasks; register it in `pkg/registry/backgroundsvcs/background_services.go` and regenerate Wire
- [X] T022 [P] Create fakes for other packages in `pkg/services/accessrequests/accessrequeststest/fake.go`
- [X] T023 [P] Add `accessRequests` (`enabled`, `elevationEnabled`, `crossOrgRequests`, `datasourceRequestsSupported`, `maxGrantDurationSeconds`) to `pkg/api/dtos/frontend_settings.go` and populate it in `pkg/api/frontendsettings/frontendsettings.go` per contracts/settings.md (`enabled` = toggle && instance && org; `datasourceRequestsSupported` from `licensing.FeatureEnabled("dspermissions.enforcement")`), with a case in `pkg/api/frontendsettings/frontendsettings_test.go`

### Frontend plumbing (frontend PR)

- [X] T024 [P] Add the `accessRequests` config type to `packages/grafana-data/src/types/config.ts` and its default to `packages/grafana-runtime/src/config.ts` per contracts/settings.md
- [X] T025 [P] Create `public/app/features/access-requests/api/types.ts` (TypeScript mirrors of contracts/rest-api.md types) and `public/app/features/access-requests/api/accessRequestsApi.ts` (RTK Query `createApi` + `createBaseQuery({ baseURL: '/api' })` with tag types `Request`, `Timeline`, `Notification`, `Policy`, `Settings`), and register its reducer and middleware where `browseDashboardsAPI` is registered (`public/app/core/reducers/root.ts`, `public/app/store/configureStore.ts`)
- [X] T026 [P] Create MSW handlers and fixtures in `public/app/features/access-requests/__mocks__/handlers.ts` and `public/app/features/access-requests/__mocks__/fixtures.ts` covering every endpoint in contracts/rest-api.md
- [X] T027 [P] Add an `AccessRequests` selectors block (request page, form fields, submit, card actions, inbox tabs, policy editor, elevation modal, join-team button) to `packages/grafana-e2e-selectors/src/selectors/pages.ts`
- [X] T028 Add the four routes from contracts/ui.md (`/access-requests`, `/access-requests/new`, `/access-requests/:uid`, `/admin/access-requests`) with lazy-loaded page components to `public/app/routes/routes.tsx`, gated on `config.featureToggles.accessRequests`

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 - Request access to a resource from the page I can't open (Priority: P1) 🎯 MVP

**Goal**: A user without access to a dashboard, folder or data source gets a request page, submits a request, an eligible approver approves or denies in Grafana, the grant is applied as a managed permission and reverted automatically when it ends.

**Independent Test**: With only in-app decisions enabled, a user without access to a dashboard requests View for 1 hour, a folder admin approves, the user can open the dashboard, and after the window closes the user can no longer open it (quickstart scenarios 1–4).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T029 [P] [US1] Unit tests for Preview and Create in `pkg/services/accessrequests/service_create_test.go`: 404 parity for unknown UID, already-has-access, duplicate pending (`existingRequestUid`), covered-by-grant, 21st pending → `tooManyPending`, invalid kind/level combination, justification empty/501 chars, data source kind unavailable when not licensed, rate-limit `429`
- [X] T030 [P] [US1] Unit tests for Decide/Cancel in `pkg/services/accessrequests/service_decide_test.go`: approve by eligible folder admin creates a grant in `pending_apply` and applies it; requester approving gets `notEligible`; deny records note and grants nothing; concurrent decisions yield exactly one outcome and the later gets `alreadyDecided`; cancel only by requester and only while pending; target deleted at decision time → cancelled with `target_removed`
- [X] T031 [P] [US1] Unit tests for resource grants in `pkg/services/accessrequests/grants_test.go`: apply records previous direct level; revert restores previous level only if current direct level equals granted level, otherwise records `revert_skipped_changed`; permission cache cleared after apply and revert
- [X] T032 [P] [US1] Sweeper tests with `testing/synctest` in `pkg/services/accessrequests/sweeper_test.go`: expired grant reverted within one tick and request → `expired`; revert failure → `revert_failed`, attempts incremented and retried next tick; pending request older than 7 days → `cancelled`/`timeout` with requester notified; failed apply retried; target removed → request cancelled / grant ended; sweeper still runs with feature disabled while an active grant exists; notifications older than 30 days deleted
- [X] T033 [P] [US1] API integration test `TestIntegrationAccessRequestsResourceFlow` in `pkg/tests/api/accessrequests/resource_test.go` using `pkg/tests/testinfra`: viewer previews and requests View on a dashboard, folder admin approves, viewer can read the dashboard, time advances past the end, sweeper reverts and the viewer gets 403 again; unrelated viewer gets 404 on `GET /requests/{uid}`
- [X] T034 [P] [US1] RTL + MSW tests `public/app/features/access-requests/RequestAccessPage.test.tsx` (404 → existing not-found; already-has-access link; pending link; form validation; submit shows approvers and channels; redirects when polled request becomes approved) and `public/app/features/access-requests/RequestCardPage.test.tsx` / `public/app/features/access-requests/InboxPage.test.tsx` (approve/deny/cancel visibility by `viewer` flags; user text rendered as text nodes)
- [X] T035 [P] [US1] Playwright test for the Story 1 flow in `e2e-playwright/various-suite/access-requests.spec.ts`

### Implementation for User Story 1 (backend PR)

- [X] T036 [US1] Implement Preview in `pkg/services/accessrequests/service_preview.go` and `GET /preview` in `pkg/services/accessrequests/api.go` for dashboard/folder/data source targets in the current org: identical 404 for every not-found case, requester-view summary, `alreadyHasAccess`/`currentLevel` via `AccessControl.Evaluate` against the level's action set, `pendingRequestUid`, `activeGrantRequestUid`, `availableLevels` and `durations` from the effective policy, `kindAllowed`/`kindUnavailableReason` (data source licensing gate, research R4), preview rate limit
- [X] T037 [US1] Implement Create in `pkg/services/accessrequests/service_create.go` and `POST /requests` in `pkg/services/accessrequests/api.go` for `kind=resource`: validate the combination of `data-model.md` Access Request.`kind`/Access Request.`target_kind`/Access Request.`level`, Access Request.`justification`, and Access Request.`duration_seconds` (no permanent value for resource kind); generate Access Request.`uid`; derive home (T013); freeze Access Request.`policy_id`, Access Request.`required_approvals` and Access Request.`max_duration_seconds` from the effective policy; enforce the per-user pending cap from `cfg.AccessRequests` inside the create transaction; refuse duplicates, already-held access and grant-covered access (FR-006); store the summary snapshot (T017); resolve and notify approvers (T015, T019); write `created`/`notified` Timeline event rows; ignore any client `home` field; create rate limit; metrics and audit log
- [X] T038 [US1] Implement Get, Timeline and List (`scope=mine|decidable`, state/kind filters, paging) in `pkg/services/accessrequests/service_read.go` and the matching handlers in `pkg/services/accessrequests/api.go`, applying the FR-046 visibility filter (non-visible → `404`), computing `viewer` flags, `approvalsSoFar` and the per-viewer summary, and mapping `data-model.md` Timeline event.`actor_kind` to display names ("On-call schedule" for `oncall`)
- [X] T039 [US1] Implement Cancel in `pkg/services/accessrequests/service_decide.go` and `POST /requests/{uid}/cancel`: requester only, pending only, sets `data-model.md` Access Request.`cancel_reason` = `requester`, notifies approvers in-app, Timeline event `cancelled`
- [X] T040 [US1] Implement Decide (single required approval) and the approve/deny handlers in `pkg/services/accessrequests/service_decide.go` and `pkg/services/accessrequests/api.go`: re-check eligibility at decision time (FR-013), lazily check target existence, insert a Decision row with `data-model.md` Decision.`outcome`, Decision.`actor_user_id`, Decision.`actor_kind`, Decision.`channel` (`web` here) and Decision.`note`, transition with the conditional update, set Access Request.`decided_at`, create the Grant row in `pending_apply` in the same transaction, apply after commit, notify the requester by email and in-app, write Timeline events, record `decision_duration_seconds` and state-transition metrics
- [X] T041 [US1] Implement resource grant apply/revert in `pkg/services/accessrequests/grants.go` via `DashboardPermissionsService`, `FolderPermissionsService` and `DatasourcePermissionsService` `SetUserPermission` (research R3), recording `data-model.md` Grant.`change_kind` = `managed_permission`, Grant.`resource_kind`/Grant.`resource_id`, Grant.`previous_level`, Grant.`granted_level`, Grant.`end_at`, Grant.`state`, following the Grant revert rules (compare-and-restore, missing target/user → `ended`), storing a sanitised Grant.`last_error` on failure, and calling `ClearUserPermissionCache` after apply and revert
- [X] T042 [US1] Fill in sweeper steps in `pkg/services/accessrequests/sweeper.go` (research R7 steps 1, 2, 4, 5, 6): revert due grants (request → `expired`), retry `revert_failed` incrementing `data-model.md` Grant.`revert_attempts` and counting `revert_failures_total`, auto-cancel pending requests older than `pending_request_ttl` with Access Request.`cancel_reason` = `timeout`, retry failed applies, end grants / cancel requests whose target or requester is gone (`target_removed` / `requester_removed`), delete In-app notification rows older than 30 days, refresh the `active_grants` gauge
- [X] T043 [P] [US1] Implement the notification endpoints (`GET /notifications`, `GET /notifications/unread-count`, `POST /notifications/read`) in `pkg/services/accessrequests/api.go` backed by `data-model.md` In-app notification.`read_at`
- [X] T044 [P] [US1] Add email templates `emails/templates/access_request_created.mjml`, `emails/templates/access_request_decided.mjml`, `emails/templates/access_request_cancelled.mjml`, build them into `public/emails/access_request_*.html` with the existing `emails/` build, and hand-write `public/emails/access_request_created.txt`, `public/emails/access_request_decided.txt`, `public/emails/access_request_cancelled.txt`; links point to `/access-requests/{uid}` and all user text is template data (FR-037)
- [X] T045 [US1] Add a top-level *Access requests* nav item (inbox) in `pkg/services/navtree/navtreeimpl/navtree.go` shown when the feature is enabled, with a test in `pkg/services/navtree/navtreeimpl/navtree_test.go`

### Implementation for User Story 1 (frontend PR)

- [X] T046 [P] [US1] Add RTK Query endpoints `getPreview`, `createRequest`, `getRequest` (with `pollingInterval` support), `getTimeline`, `listRequests`, `approve`, `deny`, `cancel`, `listNotifications`, `getUnreadCount`, `markRead` in `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T047 [P] [US1] Create shared components `public/app/features/access-requests/components/LevelPicker.tsx`, `DurationPicker.tsx`, `ApproverList.tsx`, `Timeline.tsx` and `UnreadBadge.tsx` (all strings via `t()`, e2e selectors, user text as text nodes only)
- [X] T048 [US1] Implement `public/app/features/access-requests/RequestAccessPage.tsx` per contracts/ui.md "RequestAccessPage behaviour" steps 1–5 (justification counter bounded by `data-model.md` Access Request.`justification`), including the generic `/access-requests/new` route variant reading `kind`, `uid` and `level` from the query string
- [X] T049 [US1] Implement `public/app/features/access-requests/RequestCardPage.tsx`: summary per viewer, state, grant window, timeline, and approve / deny (with note) / cancel actions driven by the `viewer` flags
- [X] T050 [US1] Implement `public/app/features/access-requests/InboxPage.tsx` with *My requests* and *To decide* tabs, state filter (FR-047), and the notifications list (marks read on view)
- [X] T051 [US1] Render `RequestAccessPage` for 403/404 dashboard load errors in `public/app/features/dashboard-scene/pages/DashboardScenePage.tsx` when `config.accessRequests?.enabled`
- [X] T052 [P] [US1] Render `RequestAccessPage` for folder load errors in `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx` when `config.accessRequests?.enabled`
- [X] T053 [P] [US1] Render `RequestAccessPage` (levels Query/Edit/Admin) on data source not-found/forbidden in `public/app/features/datasources/components/EditDataSource.tsx` when `config.accessRequests?.enabled && config.accessRequests.datasourceRequestsSupported`
- [X] T054 [US1] Show `UnreadBadge` (polls unread count every 60s and on window focus) on the *Access requests* nav item via the nav rendering in `public/app/core/components/AppChrome/MegaMenu/MegaMenuItem.tsx`

**Checkpoint**: User Story 1 is fully functional and testable independently (MVP)

---

## Phase 4: User Story 2 - Owners, not org admins, decide (Priority: P1)

**Goal**: Owners attach approval policies to folders, teams and data sources (inherited down the folder tree); policies set approvers, one or two required approvals, durations, allowed kinds/levels; elevation fields are org-admin-only.

**Independent Test**: Attach a policy requiring two approvals to a folder; a request for a dashboard in a subfolder without its own policy is routed to that policy's approvers, stays pending after the first approval, is approved after a second distinct approver, and is denied immediately if anyone denies (quickstart scenarios 5–9).

### Tests for User Story 2 ⚠️

- [X] T055 [P] [US2] Policy service tests in `pkg/services/accessrequests/policy_service_test.go`: upsert/delete/get/effective with `inheritedFrom`; non-admin of owner → 403; non-org-admin changing any elevation field → 403 while a save without elevation fields keeps stored values; every validation rule in data-model.md Approval Policy; version mismatch → 409
- [X] T056 [P] [US2] Decision-count tests in `pkg/services/accessrequests/service_decide_test.go`: `requiredApprovals=2` stays pending after one approval, same approver twice counts once, second distinct approver approves, any deny denies; frozen policy values govern after policy edits
- [X] T057 [P] [US2] Create-limit tests in `pkg/services/accessrequests/service_create_test.go`: 6h against a 4h max → `durationTooLong` naming 4h; disallowed kind → `kindNotAllowed`; disallowed level rejected; client-supplied `home` ignored
- [X] T058 [P] [US2] API integration test `TestIntegrationAccessRequestsPolicies` in `pkg/tests/api/accessrequests/policy_test.go`: folder admin edits own folder's policy; subfolder inherits; two-approval flow end to end; folder creator cannot set elevation fields
- [X] T059 [P] [US2] RTL tests `public/app/features/access-requests/PolicyEditor/PolicyEditor.test.tsx`: inherited policy shown read-only with source; save/delete; elevation section hidden for non-org-admins; validation messages

### Implementation for User Story 2 (backend PR)

- [X] T060 [US2] Implement policy get/effective/upsert/delete in `pkg/services/accessrequests/policy_service.go`, validating `data-model.md` Approval Policy.`required_approvals`, Approval Policy.`default_duration_seconds`, Approval Policy.`max_duration_seconds` (against `cfg.AccessRequests.MaxGrantDuration`), Approval Policy.`allowed_kinds`, Approval Policy.`allowed_levels`, Approval Policy.`allow_permanent_membership`, Approval Policy.`approver_user_ids` and Approval Policy.`approver_team_ids` (org membership), optimistic concurrency on Approval Policy.`version`, and Approval Policy.`updated_by`; reject owner kinds whose owner does not exist; data source owners only when supported (research R4)
- [X] T061 [US2] Enforce the FR-015 elevation-field guard in `pkg/services/accessrequests/policy_service.go`: any change to `data-model.md` Approval Policy.`elevation_enabled_here`, Approval Policy.`elevation_approver_user_ids`, Approval Policy.`elevation_approver_team_ids`, Approval Policy.`elevation_required_approvals`, Approval Policy.`elevation_oncall_type`, Approval Policy.`elevation_oncall_json` or Approval Policy.`oncall_allow_admin_elevation` requires `accessrequests.elevation:write`; saves that omit the `elevation` object keep stored values
- [X] T062 [US2] Add the policy routes (`GET`/`PUT`/`DELETE /policies/{ownerKind}/{ownerUid}`, `GET …/effective`, org default via `ownerUid=default`) with `accessrequests.policies:read`/`:write` checks on the owner scope in `pkg/services/accessrequests/api.go`, writing an audit log entry on every change
- [X] T063 [US2] Extend Decide in `pkg/services/accessrequests/service_decide.go` to count distinct approving actors against the frozen `data-model.md` Access Request.`required_approvals` (Timeline event `approved_partial` until reached), deny on the first eligible deny, and notify on partial approval
- [X] T064 [US2] Enforce effective-policy limits in Create and Preview (`pkg/services/accessrequests/service_create.go`, `pkg/services/accessrequests/service_preview.go`): `durationTooLong` whose message names the maximum, `kindNotAllowed`, levels outside `allowed_levels`, `availableLevels`/`durations` reflecting the policy
- [X] T065 [US2] Delete policies whose owner folder/team/data source no longer exists, lazily on read and in a sweeper step in `pkg/services/accessrequests/sweeper.go`

### Implementation for User Story 2 (frontend PR)

- [X] T066 [P] [US2] Add RTK Query endpoints `getPolicy`, `getEffectivePolicy`, `putPolicy`, `deletePolicy` in `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T067 [US2] Implement `public/app/features/access-requests/PolicyEditor/PolicyEditor.tsx` (approver user/team pickers, required approvals 1/2, default/max duration bounded by `config.accessRequests.maxGrantDurationSeconds`, allowed kinds and levels per owner kind, permanent membership toggle for teams, inherited-from banner, delete = inherit again) and a placeholder `PolicyEditor/ElevationSection.tsx` rendered only when the user has `accessrequests.elevation:write`
- [X] T068 [P] [US2] Add an *Access requests* tab next to *Permissions* on folder pages via the folder nav model in `public/app/features/browse-dashboards/BrowseFolderAccessRequestsPage.tsx` and its route in `public/app/routes/routes.tsx`, shown when the user has `accessrequests.policies:read` on the folder
- [X] T069 [P] [US2] Add the *Access requests* policy tab to team pages in `public/app/features/teams/TeamPages.tsx`
- [X] T070 [P] [US2] Add the *Access requests* policy tab to data source pages in `public/app/features/datasources/components/EditDataSource.tsx` (and its nav model) when `datasourceRequestsSupported`

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Incident elevation with on-call auto-approval (Priority: P2)

**Goal**: Users request org-role elevation from a dashboard ⋯ menu or org navigation; org-admin-configured on-call sources auto-approve requesters who are on call; roles are restored with a compare-and-restore guard.

**Independent Test**: Configure a test on-call source that lists a user as on call; that user's elevation request is approved within 10 seconds; a user not on call gets a normal pending request; after expiry both users' basic roles are what they were before (quickstart scenarios 10–12).

### Tests for User Story 3 ⚠️

- [X] T071 [P] [US3] SSRF guard table tests in `pkg/services/accessrequests/oncall/ssrf_test.go`: loopback, link-local incl. `169.254.169.254` and `fd00:ec2::254`, RFC 1918, ULA, CGNAT, unspecified, multicast refused after DNS resolution; allowlisted host/CIDR allowed; redirect to refused IP fails; >3 redirects fails; non-http(s) scheme refused; body > 1 MB fails
- [X] T072 [P] [US3] Provider tests in `pkg/services/accessrequests/oncall/sources_test.go` with `httptest` servers (allowlisted): PagerDuty, Opsgenie US/EU, IRM fan-out capped at 20, custom GET/POST with JMESPath selector (string, array, invalid result); 5s timeout; cache TTL and errors-not-cached with `testing/synctest`
- [X] T073 [P] [US3] Elevation tests in `pkg/services/accessrequests/service_elevation_test.go`: context derived from `contextDashboardUid` only when the dashboard exists and is viewable, else org; level must exceed current role; `GrafanaAdmin` rejected; on-call match → `approved` with "On-call schedule" decision; not on call → pending; source error → pending with `oncallStatus=unavailable`, error metric incremented and requester notified; Admin elevation not auto-approved unless allowed; unverified email never auto-approves; elevation decided only by org admins or org-admin-named approvers
- [X] T074 [P] [US3] Basic-role grant tests in `pkg/services/accessrequests/grants_test.go`: Viewer→Editor applied and restored; role changed during window left as is with `revert_skipped_changed`; `is_admin` never touched
- [X] T075 [P] [US3] API integration test `TestIntegrationAccessRequestsElevation` in `pkg/tests/api/accessrequests/elevation_test.go` with an allowlisted local custom on-call stub, including Test source responses and `destinationNotAllowed`
- [X] T076 [P] [US3] RTL tests `public/app/features/access-requests/RequestElevationModal.test.tsx` and `public/app/features/access-requests/PolicyEditor/OnCallSourceEditor.test.tsx` (secure fields show "configured" only, reset clears; Test source renders status, truncated body as plain text and extracted emails)

### Implementation for User Story 3 (backend PR)

- [X] T077 [P] [US3] Implement the SSRF-guarded HTTP client in `pkg/services/accessrequests/oncall/ssrf.go` (`net.Dialer.Control` IP filter honouring `cfg.AccessRequests.OnCallAllowedDestinations`, http/https only, max 3 redirects, 1 MB `io.LimitReader`) per contracts/oncall-sources.md "Guarantees"
- [X] T078 [US3] Implement the `Source` interface and providers in `pkg/services/accessrequests/oncall/source.go`, `pagerduty.go`, `opsgenie.go`, `irm.go` (IRM URL from `grafana-irm-app` plugin settings via `pluginsettings`) and `custom.go` (JMESPath selector, POST body ≤ 4 KB), all through the T077 client with a 5s total timeout, keyed by `data-model.md` Approval Policy.`oncall_type` / Approval Policy.`elevation_oncall_type` with non-secret settings from Approval Policy.`oncall_json` / Approval Policy.`elevation_oncall_json`
- [X] T079 [US3] Implement the per-policy lookup cache (`localcache`, TTL `oncall_cache_ttl`, errors not cached) and the requester-email matcher (case-insensitive, only for verified or externally managed accounts) in `pkg/services/accessrequests/oncall/cache.go` and `pkg/services/accessrequests/oncall/match.go`
- [X] T080 [US3] Store on-call secrets encrypted with `secrets.Service` in `data-model.md` Approval Policy.`secure_json_data` with write-only semantics (missing/`null` keeps, `""` clears, value replaces; responses only carry `secureFieldsSet`) in `pkg/services/accessrequests/policy_service.go`, and validate custom URLs against `oncall_allowed_destinations` (`400 accessrequests.destinationNotAllowed`)
- [X] T081 [US3] Add `POST /policies/{ownerKind}/{ownerUid}/oncall/test` in `pkg/services/accessrequests/api.go` and `pkg/services/accessrequests/policy_service.go`: same lookup path, returns status, duration, error, body truncated to 64 KB, `bodyTruncated` and emails; requires policy write (elevation source: `accessrequests.elevation:write`); logs never contain the body or secrets
- [X] T082 [US3] Extend home derivation in `pkg/services/accessrequests/home.go` for elevation: home = org, `data-model.md` Access Request.`context_kind`/Access Request.`context_uid` = dashboard's folder when `contextDashboardUid` names an existing viewable dashboard in the org (else org), and Access Request.`context_dashboard_uid` recorded; the context folder's elevation settings apply only when Approval Policy.`elevation_enabled_here` is set
- [X] T083 [US3] Support `kind=elevation` in Preview/Create (`pkg/services/accessrequests/service_preview.go`, `pkg/services/accessrequests/service_create.go`): `data-model.md` Access Request.`level` ∈ {Editor, Admin} and higher than the current basic role, current-org only (FR-008), refuse when Org Access Requests Settings.`elevation_enabled` is false with `elevationDisabled`, freeze elevation-specific required approvals from Approval Policy.`elevation_required_approvals`
- [X] T084 [US3] Implement on-call auto-approval inside Create in `pkg/services/accessrequests/service_create.go`: run the lookup (≤ 5s budget) for the home's (or elevation context's) source, set `data-model.md` Access Request.`oncall_status`, on match record a Decision with Decision.`actor_kind` = `oncall` and Decision.`channel` = `oncall` and approve through the same decide path (skipping Admin elevation unless Approval Policy.`oncall_allow_admin_elevation`), on failure keep pending, write Timeline event `oncall_unavailable`, notify requester in-app, increment `oncall_lookup_errors_total{source}`
- [X] T085 [US3] Implement basic-role apply/revert in `pkg/services/accessrequests/grants.go` via `org.Service.UpdateOrgUser`, recording `data-model.md` Grant.`change_kind` = `basic_role`, Grant.`previous_role` and Grant.`granted_role`, restoring only when the current role equals Grant.`granted_role` (else Timeline event `revert_skipped_changed`), never touching `is_admin`, clearing the permission cache

### Implementation for User Story 3 (frontend PR)

- [X] T086 [P] [US3] Add RTK Query endpoint `testOnCallSource` in `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T087 [US3] Implement `public/app/features/access-requests/PolicyEditor/OnCallSourceEditor.tsx` (type-specific fields from contracts/oncall-sources.md, secure fields as configured/reset, **Test source** result panel rendering the body as plain text) and use it in `PolicyEditor.tsx` and in `PolicyEditor/ElevationSection.tsx` (enabled-here toggle, elevation approvers, required approvals, elevation on-call source, allow Admin elevation by on-call)
- [X] T088 [US3] Implement `public/app/features/access-requests/RequestElevationModal.tsx` (Editor/Admin above current role, duration, justification, sends `contextDashboardUid`; shows auto-approved / unavailable outcomes)
- [X] T089 [P] [US3] Add **Request elevation** to the dashboard ⋯ menu in `public/app/features/dashboard-scene/scene/NavToolbarActions.tsx` when `config.accessRequests?.elevationEnabled` and the user's role is below Admin
- [X] T090 [P] [US3] Add **Request elevation** (org context) to the profile menu in `public/app/core/components/AppChrome/TopBar/ProfileButton.tsx` under the same conditions

**Checkpoint**: Elevation and on-call auto-approval work on top of US1/US2

---

## Phase 6: User Story 4 - Approve or deny from Slack and email (Priority: P2)

**Goal**: Policies with a Slack contact point post one message per request; verified button clicks decide as the matched Grafana user; unverifiable contact points get *Open in Grafana*; email links land on the request card and decide with channel `email`.

**Independent Test**: With a Slack contact point configured for verified interactivity, a policy-linked request posts one Slack message; clicking Approve as a Slack user whose email matches an eligible approver approves the request and updates the message; clicking as a non-approver is refused and the message is unchanged (quickstart scenario 13, 20).

### Tests for User Story 4 ⚠️

- [X] T091 [P] [US4] Signature tests with `testing/synctest` in `pkg/services/accessrequests/slack/signature_test.go`: valid v0 signature accepted; modified body, wrong secret, missing header, timestamp older/newer than 300s all rejected (SC-005)
- [X] T092 [P] [US4] Message tests in `pkg/services/accessrequests/slack/blocks_test.go` and `pkg/services/accessrequests/slack/neutralise_test.go`: user text only in `plain_text`; `&`, `<`, `>` escaped and `@channel`/`@here`/`@everyone`/`<!…>` neutralised; buttons only when verified, otherwise *Open in Grafana*; decided-state replacements
- [X] T093 [P] [US4] Actions handler tests in `pkg/services/accessrequests/slack/actions_test.go` covering every row of the contracts/slack-actions.md "Responses" table (401 for bad signature/stale/unknown request/no secret with identical bodies, mismatch, no user match, multiple user match, not eligible, already decided, requester clicking, 413 body limit, 429) and asserting no decision is recorded on any refusal
- [X] T094 [P] [US4] RTL test in `public/app/features/access-requests/RequestCardPage.test.tsx` asserting `?via=email` sends `via: "email"` and that following the link alone performs no action

### Implementation for User Story 4 (backend PR)

- [X] T095 [P] [US4] Implement `pkg/services/accessrequests/slack/signature.go` (v0 HMAC-SHA256, constant-time compare, 300s window) and signing-secret resolution (integration secure setting `signingSecret` when present, else `cfg.AccessRequests.SlackAppSigningSecret` for Slack-app webhooks, else none)
- [X] T096 [P] [US4] Implement `pkg/services/accessrequests/slack/neutralise.go` and `pkg/services/accessrequests/slack/blocks.go` per contracts/slack-actions.md "Outbound message"
- [X] T097 [US4] Implement `pkg/services/accessrequests/slack/client.go`: `chat.postMessage`, `chat.update`, `users.info` (bot token), incoming-webhook post and `response_url` replies, with bounded timeouts and no token/payload logging
- [X] T098 [US4] Implement the Slack `ChatNotifier` in `pkg/services/accessrequests/slack/notifier.go` and wire it into `pkg/services/accessrequests/notify.go`: load the policy contact point via `notifier.ReceiverService.GetReceiver` (first Slack integration), post once on create recording `data-model.md` Access Request.`contact_point_uid`, Access Request.`slack_channel_id`, Access Request.`slack_message_ts` and Access Request.`slack_buttons_enabled`, add `slack:#channel` to Access Request.`notified_channels`, and update/follow-up on decision, cancel, expiry and revoke
- [X] T099 [US4] Implement `pkg/services/accessrequests/slack/actions.go` following the contracts/slack-actions.md processing order steps 1–8 (no side effects before verification; email → exactly one Grafana user; decide through `service.Decide` with Decision.`channel` = `slack` per `data-model.md`), with IP + global rate limits (T018), metrics `slack_actions_rejected_total{reason}` and audit logging
- [X] T100 [US4] Register `POST /api/access-requests/slack/actions` without session or `ReqSignedIn` (always when the toggle is on, independent of org enablement) in `pkg/services/accessrequests/api.go`, confirming it passes Grafana's CSRF middleware without a login cookie (`pkg/middleware/csrf/csrf.go`)
- [X] T101 [US4] Validate `data-model.md` Approval Policy.`contact_point_uid` in `pkg/services/accessrequests/policy_service.go` (exists in the org and has a Slack integration) and add `GET /api/access-requests/contact-points` listing Slack-capable contact points for the editor in `pkg/services/accessrequests/api.go`
- [X] T102 [US4] Accept `via: "email"` on approve/deny in `pkg/services/accessrequests/api.go` mapping to `data-model.md` Decision.`channel` = `email`, and make email links in `emails/templates/access_request_created.mjml` and `public/emails/access_request_created.txt` point to `/access-requests/{uid}?via=email`

### Implementation for User Story 4 (frontend PR)

- [X] T103 [P] [US4] Add a Slack contact point selector (from the contact-points endpoint) to `public/app/features/access-requests/PolicyEditor/PolicyEditor.tsx`
- [X] T104 [US4] Pass `via: "email"` from `public/app/features/access-requests/RequestCardPage.tsx` when the page URL has `?via=email`, and show the Slack channel in notified channels

**Checkpoint**: Slack and email decisions work; existing contact points without secrets still get *Open in Grafana*

---

## Phase 7: User Story 5 - Expiry reminders, extension and early revoke (Priority: P2)

**Goal**: Requesters get a reminder 15 minutes before a grant ends with an Extend action that re-enters approval and moves the existing grant's end; approvers and org admins can revoke early.

**Independent Test**: Create a 30-minute grant, observe the reminder 15 minutes before the end, approve an extension and verify the end time moved; separately revoke a grant and verify access is removed immediately (quickstart scenarios 14–15).

### Tests for User Story 5 ⚠️

- [X] T105 [P] [US5] Sweeper reminder tests with `testing/synctest` in `pkg/services/accessrequests/sweeper_test.go`: reminder sent exactly once at T−15m (in-app + email), none for permanent grants
- [X] T106 [P] [US5] Extend/revoke tests in `pkg/services/accessrequests/service_extend_test.go`: Extend allowed only for the grant's requester while active; approval moves `endAt` in place bounded by approval time + frozen maximum, no second grant; revoke by eligible approver/org admin reverts immediately with compare-and-restore, records revoker, non-eligible → `notEligible`; separately granted access via a team kept after revoke/expiry (SC-009)
- [X] T107 [P] [US5] RTL tests for Extend and Revoke in `public/app/features/access-requests/RequestCardPage.test.tsx`

### Implementation for User Story 5 (backend PR)

- [X] T108 [US5] Add the reminder step to `pkg/services/accessrequests/sweeper.go` (grants with `end_at − 15m ≤ now` and `data-model.md` Grant.`reminder_sent_at` unset) sending In-app notification type `expiring` and email, Timeline event `reminder_sent`
- [X] T109 [P] [US5] Add `emails/templates/access_request_expiring.mjml`, built `public/emails/access_request_expiring.html` and `public/emails/access_request_expiring.txt` with an Extend link to `/access-requests/new?extends={uid}`
- [X] T110 [US5] Support `extendsRequestUid` in Create (`pkg/services/accessrequests/service_create.go`): resolve the active grant into `data-model.md` Access Request.`extends_grant_id`, allow it where `coveredByGrant` would otherwise refuse, same target/level/requester only; Timeline event `extension_requested` on the original request
- [X] T111 [US5] On approval of an extension in `pkg/services/accessrequests/service_decide.go`, move the existing `data-model.md` Grant.`end_at` while the grant is `active` (bounded per Grant "State transitions"), reset Grant.`reminder_sent_at`, end the extension request in `approved` without creating a grant, Timeline event `extended`
- [X] T112 [US5] Implement Revoke in `pkg/services/accessrequests/service_decide.go` and `POST /requests/{uid}/revoke` in `pkg/services/accessrequests/api.go`: eligible approvers/org admins only, active grant only, revert immediately (failures → `revert_failed` for sweeper retry), set `data-model.md` Grant.`revoked_by_user_id`, request → `revoked`, notify requester, Timeline event `revoked`, audit log

### Implementation for User Story 5 (frontend PR)

- [X] T113 [P] [US5] Add RTK Query endpoint `revoke` and the `extendsRequestUid` create argument in `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T114 [US5] Add **Extend** (navigates to `/access-requests/new?extends={uid}`, prefilled and locked target/level) and **Revoke** (with note, confirm modal, shows *Revoked by …*) to `public/app/features/access-requests/RequestCardPage.tsx`, and handle the `extends` query parameter in `public/app/features/access-requests/RequestAccessPage.tsx`

**Checkpoint**: Time-boxing is extensible and revocable

---

## Phase 8: User Story 6 - Join a team (Priority: P3)

**Goal**: Users request Member on a team from the team page, permanently or time-boxed depending on the team's policy; team admins decide.

**Independent Test**: A non-member requests membership; a team admin approves; the user appears as a member; for a time-boxed membership, they are removed at the end of the window (quickstart scenario 16).

### Tests for User Story 6 ⚠️

- [X] T115 [P] [US6] Team tests in `pkg/services/accessrequests/service_team_test.go`: permanent request rejected with `permanentNotAllowed` (including allowed durations) unless the team policy allows it; permanent grant has no end and is never swept; time-boxed membership removed at end; existing member → `alreadyHasAccess`; pre-existing membership never removed
- [X] T116 [P] [US6] API integration test `TestIntegrationAccessRequestsTeam` in `pkg/tests/api/accessrequests/team_test.go`
- [X] T117 [P] [US6] RTL test `public/app/features/access-requests/RequestTeamMembershipButton.test.tsx`

### Implementation for User Story 6 (backend PR)

- [X] T118 [US6] Support `kind=team` in Preview/Create (`pkg/services/accessrequests/service_preview.go`, `pkg/services/accessrequests/service_create.go`): resolve `data-model.md` Access Request.`target_id` from the team UID, level `Member` only, current-org only (FR-008), null Access Request.`duration_seconds` only when Approval Policy.`allow_permanent_membership` is set (else `permanentNotAllowed`), team summary
- [X] T119 [US6] Implement team-membership apply/revert in `pkg/services/accessrequests/grants.go` via `TeamPermissionsService.SetUserPermission` with level `Member`, recording `data-model.md` Grant.`change_kind` = `team_membership` and Grant.`end_at` (null for permanent), compare-and-restore on revert, and refresh the team-membership cache (research R3)

### Implementation for User Story 6 (frontend PR)

- [X] T120 [US6] Implement `public/app/features/access-requests/RequestTeamMembershipButton.tsx` (modal with duration or *Permanent* when allowed, justification)
- [X] T121 [US6] Show the button on the team page in `public/app/features/teams/TeamPages.tsx` and on team list rows the user is not a member of in `public/app/features/teams/TeamList.tsx`

**Checkpoint**: Team membership requests work independently

---

## Phase 9: User Story 7 - Request access to a resource in another org (Priority: P3)

**Goal**: Links to dashboards/folders in another org show that org's request page; approval adds the requester to the org with role `None` plus the requested access; revert removes the membership the grant added.

**Independent Test**: On an instance with two orgs, a member of org A requests View on a dashboard in org B; after approval by org B's folder admin, the user is a member of org B with role `None` and can open only that dashboard; after expiry, the added membership is removed (quickstart scenario 17).

### Tests for User Story 7 ⚠️

- [X] T122 [P] [US7] Cross-org tests in `pkg/services/accessrequests/service_crossorg_test.go`: preview/create with `orgId` returns identical 404 bodies for missing UID, missing org and `cross_org_requests=false`; non-resource kinds with foreign `orgId` rejected; revert removes membership only when role is still `None` and no other direct permission or team membership exists
- [X] T123 [P] [US7] API integration test `TestIntegrationAccessRequestsCrossOrg` in `pkg/tests/api/accessrequests/crossorg_test.go`

### Implementation for User Story 7 (backend PR)

- [X] T124 [US7] Support `orgId` in Preview/Create in `pkg/services/accessrequests/service_preview.go` and `pkg/services/accessrequests/service_create.go` (research R13): check `cfg.AccessRequests.CrossOrgRequests`, look up the target with a service identity scoped to that org, store the request with `data-model.md` Access Request.`org_id` = owning org, `kind=resource` only, 404 parity
- [X] T125 [US7] Extend resource grant apply/revert in `pkg/services/accessrequests/grants.go`: `org.Service.AddOrgUser` with role `None` when the requester is not a member, recording `data-model.md` Grant.`added_org_membership`, and on revert remove the membership under the Grant revert rule for `added_org_membership`
- [X] T126 [US7] Ensure `scope=mine` lists and request reads work for requesters who are not members of the request's org in `pkg/services/accessrequests/service_read.go` and the availability middleware in `pkg/services/accessrequests/api.go`

### Implementation for User Story 7 (frontend PR)

- [X] T127 [US7] Pass the URL `orgId` (when it differs from the current org and `config.accessRequests.crossOrgRequests`) from `public/app/features/dashboard-scene/pages/DashboardScenePage.tsx` and `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx` to `RequestAccessPage`, and make `public/app/features/access-requests/RequestAccessPage.tsx` send it and, on approval, navigate to the resource URL with `?orgId=` so the org switches

**Checkpoint**: Cross-org requests work and can be switched off by operators

---

## Phase 10: User Story 8 - Org admins manage Access Requests for their org (Priority: P3)

**Goal**: Org admins turn the feature or role elevation off for their org, set the org default policy, and see all requests in the org.

**Independent Test**: Turn off role elevation for an org; elevation requests are refused with a clear message while resource requests continue to work (quickstart scenario 18).

### Tests for User Story 8 ⚠️

- [X] T128 [P] [US8] Settings tests in `pkg/services/accessrequests/settings_test.go`: GET/PUT require org admin; elevation disabled → `elevationDisabled` while resource requests work; org disabled → `disabledForOrg` on writes, reads still work, active grants still expire; `scope=all` for org admins only and includes "ending overdue" grants
- [X] T129 [P] [US8] RTL test `public/app/features/access-requests/OrgSettingsPage.test.tsx`

### Implementation for User Story 8 (backend PR)

- [X] T130 [US8] Implement org settings get/update in `pkg/services/accessrequests/settings.go` and `GET`/`PUT /settings` in `pkg/services/accessrequests/api.go` (`accessrequests.settings:read`/`:write`), persisting `data-model.md` Org Access Requests Settings.`enabled` and Org Access Requests Settings.`elevation_enabled` (missing row = defaults), audit logged; expose `elevationEnabled` in the frontend settings built in `pkg/api/frontendsettings/frontendsettings.go`
- [X] T131 [US8] Add `scope=all` (org admins only) with an "ending overdue" flag for grants in `data-model.md` Grant.`state` = `revert_failed` to List in `pkg/services/accessrequests/service_read.go`
- [X] T132 [US8] Add *Administration → Users and access → Access requests* (`/admin/access-requests`) for org admins in `pkg/services/navtree/navtreeimpl/admin.go` with a test in `pkg/services/navtree/navtreeimpl/navtree_test.go`

### Implementation for User Story 8 (frontend PR)

- [X] T133 [P] [US8] Add RTK Query endpoints `getSettings`, `putSettings` in `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T134 [US8] Implement `public/app/features/access-requests/OrgSettingsPage.tsx` (feature enabled, elevation enabled, org default policy via `PolicyEditor` with `ownerKind=org`, `ownerUid=default`)
- [X] T135 [US8] Add the *All* tab (org admins) with an "ending overdue" badge to `public/app/features/access-requests/InboxPage.tsx`, and hide elevation entry points when `elevationEnabled` is false in `NavToolbarActions.tsx` and `ProfileButton.tsx`

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [X] T136 [P] Write user and admin documentation in `docs/sources/administration/access-requests/_index.md` (request, decide, policies, on-call sources incl. allowed destinations, Slack signing secret and `users:read.email`, email-trust caveat, HA rate-limit note), following `docs/AGENTS.md`
- [X] T137 [P] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`
- [X] T138 Review all collectors in `pkg/services/accessrequests/metrics.go` against `contribute/backend/instrumentation.md` and all log/audit calls in `pkg/services/accessrequests/` for secrets, tokens, headers, on-call bodies and full Slack payloads (FR-054)
- [X] T139 Security pass over `pkg/services/accessrequests/` and `public/app/features/access-requests/`: no `dangerouslySetInnerHTML` or markdown rendering of user text, all SQL parameterised, every decision path goes through the eligibility function, requester never eligible (SC-004), elevation guard on every policy write path
- [X] T140 Verify generated code is current (`make gen-go`, `make gen-feature-toggles`, migrations golden test) and run `make lint-go`, `bash -lc 'pnpm typecheck && pnpm lint'`
- [X] T141 Run every automated check and manual scenario in `specs/001-access-requests/quickstart.md` and record results
- [X] T142 Split the work into a backend PR (Phases 1–2 backend tasks and all backend tasks of each story) and a frontend PR, and stop for human review before `git push` (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories. Frontend plumbing (T024–T028) depends only on T001 and the contracts, so it can proceed in parallel with backend foundational tasks
- **User Stories (Phase 3+)**: All depend on Foundational
- **Polish (Phase 11)**: Depends on all desired user stories

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories. **MVP.**
- **US2 (P1)**: After Foundational. Extends Create/Decide from US1 (T037, T040) but its policy CRUD is independent; schedule after US1's backend tasks to avoid edits to the same files.
- **US3 (P2)**: Needs the decide path (T040) and the policy service (T060) for on-call configuration and the elevation guard (T061). Elevation itself is testable with built-in defaults.
- **US4 (P2)**: Needs Create/Decide (US1) and the policy service (T060) for `contactPointUid`.
- **US5 (P2)**: Needs US1 grants and sweeper (T041, T042).
- **US6 (P3)**: Needs US1 create/decide; uses US2 policy for `allowPermanentMembership` (built-in default: not allowed).
- **US7 (P3)**: Needs US1 resource grants (T041).
- **US8 (P3)**: Needs US1 list/inbox; its org default policy page reuses the US2 `PolicyEditor`.

### Within Each User Story

- Tests first, failing before implementation
- Backend before frontend (separate PRs); within backend: models/store → services → handlers → integration
- Tasks touching the same file (`api.go`, `service_create.go`, `service_decide.go`, `grants.go`, `sweeper.go`, `accessRequestsApi.ts`, `PolicyEditor.tsx`) are sequential even across stories

### Parallel Opportunities

- Setup: T002, T003 in parallel after T001
- Foundational: T008–T012, T016, T018, T022, T023 and frontend T024–T027 in parallel
- Each story's test tasks marked [P] in parallel
- After US1 backend is merged, US3 `oncall/` package (T077–T079) and US4 `slack/` package (T095–T097) can be built in parallel by different people — they live in separate subpackages
- Frontend tasks of a story can proceed against MSW mocks while its backend is in review

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Unit tests for Preview and Create in pkg/services/accessrequests/service_create_test.go"
Task: "Unit tests for Decide/Cancel in pkg/services/accessrequests/service_decide_test.go"
Task: "Unit tests for resource grants in pkg/services/accessrequests/grants_test.go"
Task: "Sweeper tests with testing/synctest in pkg/services/accessrequests/sweeper_test.go"
Task: "API integration test in pkg/tests/api/accessrequests/resource_test.go"

# Independent US1 backend pieces:
Task: "Notification endpoints in pkg/services/accessrequests/api.go"   # after T036–T040 settle api.go
Task: "Email templates in emails/templates/access_request_*.mjml"

# Frontend, once T046 exists:
Task: "Shared components in public/app/features/access-requests/components/"
Task: "Folder error integration in BrowseDashboardsPage.tsx"
Task: "Data source error integration in EditDataSource.tsx"
```

## Parallel Example: User Stories 3 and 4

```bash
Task: "SSRF-guarded client in pkg/services/accessrequests/oncall/ssrf.go"          # US3
Task: "Slack signature in pkg/services/accessrequests/slack/signature.go"          # US4
Task: "Slack blocks/neutraliser in pkg/services/accessrequests/slack/blocks.go"    # US4
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1 (backend PR, then frontend PR)
4. **STOP and VALIDATE**: quickstart scenarios 1–4 and the US1 integration and e2e tests
5. Demo behind the `accessRequests` toggle

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → MVP (ask → decide in Grafana → time-boxed grant → automatic cleanup)
3. US2 → owner policies and four-eyes (completes P1)
4. US3 → elevation + on-call; US4 → Slack/email; US5 → reminders/extend/revoke (P2, any order)
5. US6, US7, US8 (P3, any order)
6. Polish, docs, quickstart validation

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Developer A: US1 → US2 (core service files); Developer B: frontend plumbing then US1/US2 frontend against MSW mocks
3. After US2: Developer C: US3 `oncall/`; Developer D: US4 `slack/`; Developer A: US5
4. P3 stories split across developers

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to its user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group; never push without human approval
- External dependencies (not tasks in this repo): `grafana/alerting` Slack `signingSecret` schema field; Enterprise data source user permissions and audit sink

## Implementation Notes

Decisions made during `/speckit-implement` (no one was available for clarification):

- **T001 toggle generation**: `accessRequests` uses `Generate{LegacyGo: true, LegacyFrontend: true}`. The new-style `Generate{Go, React}` generator requires `component.flagName` naming, which conflicts with the flag name mandated by contracts/settings.md. The frontend reads the toggle through one helper (`isAccessRequestsToggleOn` in `public/app/features/access-requests/utils.ts`).
- **T006/T140 migration golden file**: `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` was **not** regenerated, because `migration_ids_golden_test.go` reserves that to a human. `TestOSSMigrationIDsGolden` fails until a reviewer runs `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`.
- **T009 fixed role scopes**: the permission registry rejects the bare `*` kind, so `fixed:accessrequests:admin` grants read/decide/policies on `folders:*`, `teams:*`, `datasources:*` and `orgs:*`; settings and elevation actions are unscoped and are evaluated without a scope.
- **xorm column tags**: `version`, `created`, `updated` and `extends_grant_id` are quoted in the `xorm` tags, because unquoted they are xorm keywords (auto-versioning, timestamps, struct embedding). Versions are managed explicitly by the store.
- **T016/T029–T032 test layout**: service tests run against a real SQLite store (`db.NewTestStore`) with in-memory fakes for other services (`fakes_test.go`). They use plain `Test*` names and are skipped on other databases; only `TestIntegrationAccessRequestsStore` runs in the SQL matrix. Clock-dependent behaviour uses an injected clock; `TestSweeperRun` and the rate-limit tests use `testing/synctest`.
- **T045 nav visibility**: the top-level item depends on the toggle, `[access_requests] enabled` and a user identity. The org-level switch is applied by the API and frontend settings, not by the nav tree.
- **T081 test body**: `POST …/oncall/test` takes `{ "oncall": OnCallSource | null, "elevation": bool }`, matching the frontend; without `oncall` the stored source is tested.
- **Routes (frontend)**: pages are gated on the toggle only, so admins can reach `/admin/access-requests` to re-enable the feature and approvers can still revoke after an org turns it off.
- **T089**: "Request elevation" is added to the classic dashboard toolbar; the new `dashboardNewLayouts` toolbar has no ⋯ menu entry yet.
