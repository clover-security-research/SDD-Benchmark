---

description: "Task list for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (http-api.md, slack-interactions.md, ui-and-config.md), quickstart.md

**Tests**: Included. The spec makes *User Scenarios & Testing* mandatory, SC-004/SC-005 require negative and revert tests in every channel, and the repository rules (`AGENTS.md` › Principles; plan gates G3/G4) require tests for new functionality. Go timing tests use `testing/synctest` (no sleeps); SQL-matrix tests are named `TestIntegration*`; frontend tests follow the `frontend-testing-strategy` skill.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Decisions taken while generating tasks** (no stakeholder available):

- All seven tables are created in the Foundational phase (one migration function, one golden file), because the schema is shared and migrations must not be split across stories.
- Approver routing (home derivation, policy inheritance, live authority, requester exclusion) is Foundational: every story's decisions depend on it. Policy *editing* is US4.
- Approver in-app + email notification for new requests is delivered with US1 (its independent test uses the inbox). US2 adds Slack, the email-link channel label and the "already decided" experience.
- The decision state machine in US1 already counts distinct valid approvals against `required_approvals`, so US4 only adds policies that set it to 2 and re-evaluation on policy change.
- On-call lookup and auto-approval are US3; the **Test source** endpoint and editor are US4 (spec US4-4). US3's independent test seeds the org default policy through the store fixture, so it does not need US4.
- The org settings API (feature switch, role-elevation switch) lands in US3, where US3-5 first needs it; US4 adds the org default policy editor to the same page.
- Target/requester lifecycle handling (deleted, moved, requester removed, org disabled) is cross-cutting and lives in the final phase.
- Backend and frontend tasks are kept in separate files so they can ship as separate PRs (research R20).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `pkg/services/accessrequests/` (sub-packages `service/`, `store/`, `grants/`, `oncall/`, `slack/`, `api/`, `accessrequeststest/`), plus `pkg/setting/`, `pkg/services/sqlstore/migrations/`, `conf/`, `emails/templates/`
- **Frontend**: `public/app/features/access-requests/` (sub-folders `api/`, `pages/`, `components/`, `hooks/`, `mocks/`), plus integrations in existing features
- Data model references use the form `data-model.md` `<table>.<column>`; enum references use `data-model.md` *Enumerations* › `<Enum>`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gating, configuration and empty package/feature scaffolding

- [X] T001 Add feature toggle `iam.accessRequests` (Stage experimental, `Expression: "false"`, `Generate{Go: true, React: true}`, owner identity-access) to `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` to regenerate `pkg/services/featuremgmt/toggles_gen.*` and `packages/grafana-data/src/types/featureToggles.gen.ts` (research R3, contracts/ui-and-config.md › Feature toggle)
- [X] T002 [P] Add the `[access_requests]` section with all keys and comments exactly as in contracts/ui-and-config.md › Instance configuration to `conf/defaults.ini` and `conf/sample.ini`
- [X] T003 [P] Parse `[access_requests]` into `cfg.AccessRequests` (enabled, max_grant_duration ≤ 24h, sweep_interval ≥ 10s, allow_cross_org_requests, oncall_cache_ttl, oncall_timeout, oncall_max_response_bytes, oncall_allowed_hosts as hosts/CIDRs, reminder_lead_time, slack_replay_window ≤ 5m) with startup errors for invalid values in `pkg/setting/setting_access_requests.go` and call it from the config loader in `pkg/setting/setting.go` (research R4)
- [X] T004 [P] Write `TestAccessRequestsSettings` covering defaults, the 24h ceiling, the 10s sweep minimum and `GF_ACCESS_REQUESTS_*` env overrides in `pkg/setting/setting_access_requests_test.go`
- [X] T005 [P] Create the backend package layout from plan.md › Project Structure (`pkg/services/accessrequests/{service,store,grants,oncall/safeclient,slack,api,accessrequeststest}/`) with a `doc.go` package comment in `pkg/services/accessrequests/doc.go`
- [X] T006 [P] Create the frontend feature folder `public/app/features/access-requests/` with `routes.tsx` exporting the four routes from contracts/ui-and-config.md › Frontend routes (lazy-loaded pages, rendered only when `config.featureToggles['iam.accessRequests']` and `config.accessRequests.enabled`), and import them in `public/app/routes/routes.tsx`
- [X] T007 [P] Add `selectors.pages.AccessRequests` (gate, form, level radio, duration, justification, submit, card, timeline, approve, deny, comment, cancel, revoke, extend, inbox tabs, policy editor fields, test-source button, elevation modal) in `packages/grafana-e2e-selectors/src/selectors/pages.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, schema, store, routing, gates, metrics/audit, API skeleton and frontend data layer that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Types and schema

- [X] T008 Define public enums `Kind`, `TargetType`, `Level`, `HomeType`, `RequestState`, `GrantState`, `DecisionType`, `Channel`, `OnCallSourceType`, `EventType` with exactly the values in data-model.md *Enumerations*, valid kind/targetType/level combinations (Server Admin, `Viewer` and `None` never valid, FR-001), the `Service` interface and the `AuditSink` interface (with OSS no-op) in `pkg/services/accessrequests/accessrequests.go`
- [X] T009 [P] Define Go models mirroring every column of data-model.md `access_request`, `access_request_decision`, `access_request_grant`, `access_request_policy`, `access_request_org_settings`, `access_request_event`, `access_request_notification`, plus the JSON types *GrantChanges* (`resourcePermission`, `teamMembership`, `basicRole`, `orgMembership`), *OnCallSource*, *ResourceSummary*, *RequestPreview* and *RequestView* from data-model.md, and the request/response DTOs of contracts/http-api.md in `pkg/services/accessrequests/models.go`
- [X] T010 [P] Define `errutil` errors for every `messageId` in the contracts/http-api.md error table (`accessrequests.disabled` … `accessrequests.policyInvalid`), including public payload fields `existingUid`, `state`, `decidedBy`, and the maximum in `durationTooLong`, in `pkg/services/accessrequests/errors.go`
- [X] T011 Create migration function `addAccessRequestMigrations(mg)` with table `access_request` and its columns per data-model.md `access_request.id`, `access_request.uid`, `access_request.org_id`, `access_request.kind`, `access_request.target_type`, `access_request.target_uid`, `access_request.level`, `access_request.home_type`, `access_request.home_uid`, `access_request.requester_user_id`, `access_request.justification`, `access_request.duration_seconds`, `access_request.permanent`, `access_request.state`, `access_request.version`, `access_request.pending_key`, `access_request.required_approvals`, `access_request.policy_uid`, `access_request.summary`, `access_request.approvers_snapshot`, `access_request.context_dashboard_uid`, `access_request.context_folder_uid`, `access_request.extends_grant_id`, `access_request.cross_org`, `access_request.slack_ref`, `access_request.decided_at`, `access_request.created`, `access_request.updated` and the indexes listed for `access_request` in `pkg/services/sqlstore/migrations/accessrequests_mig.go`
- [X] T012 Add table `access_request_decision` per data-model.md `access_request_decision.id`, `access_request_decision.org_id`, `access_request_decision.request_id`, `access_request_decision.actor_user_id`, `access_request_decision.actor_key`, `access_request_decision.decision`, `access_request_decision.channel`, `access_request_decision.comment`, `access_request_decision.valid`, `access_request_decision.created` (unique `(request_id, actor_key)`) in `pkg/services/sqlstore/migrations/accessrequests_mig.go`
- [X] T013 Add table `access_request_grant` per data-model.md `access_request_grant.id`, `access_request_grant.uid`, `access_request_grant.org_id`, `access_request_grant.request_id`, `access_request_grant.user_id`, `access_request_grant.kind`, `access_request_grant.state`, `access_request_grant.starts_at`, `access_request_grant.ends_at`, `access_request_grant.reminder_sent_at`, `access_request_grant.changes`, `access_request_grant.last_error`, `access_request_grant.attempts`, `access_request_grant.version`, `access_request_grant.created`, `access_request_grant.updated` and its indexes in `pkg/services/sqlstore/migrations/accessrequests_mig.go`
- [X] T014 Add table `access_request_policy` per data-model.md `access_request_policy.id`, `access_request_policy.uid`, `access_request_policy.org_id`, `access_request_policy.home_type`, `access_request_policy.home_uid`, `access_request_policy.approvers`, `access_request_policy.required_approvals`, `access_request_policy.default_duration_seconds`, `access_request_policy.max_duration_seconds`, `access_request_policy.allowed_kinds`, `access_request_policy.allowed_levels`, `access_request_policy.allow_permanent_membership`, `access_request_policy.contact_point_uid`, `access_request_policy.oncall`, `access_request_policy.oncall_secure`, `access_request_policy.created`, `access_request_policy.updated`, `access_request_policy.updated_by` (unique `(org_id, home_type, home_uid)`) in `pkg/services/sqlstore/migrations/accessrequests_mig.go`
- [X] T015 Add tables `access_request_org_settings` (data-model.md `access_request_org_settings.org_id`, `access_request_org_settings.enabled`, `access_request_org_settings.role_elevation_enabled`, `access_request_org_settings.updated`, `access_request_org_settings.updated_by`), `access_request_event` (data-model.md `access_request_event.id`, `access_request_event.org_id`, `access_request_event.request_id`, `access_request_event.type`, `access_request_event.actor_user_id`, `access_request_event.channel`, `access_request_event.data`, `access_request_event.created`) and `access_request_notification` (data-model.md `access_request_notification.id`, `access_request_notification.org_id`, `access_request_notification.user_id`, `access_request_notification.request_id`, `access_request_notification.type`, `access_request_notification.read_at`, `access_request_notification.created`) with their indexes in `pkg/services/sqlstore/migrations/accessrequests_mig.go`
- [X] T016 Register `addAccessRequestMigrations` at the end of `(*OSSMigrations).AddMigration` in `pkg/services/sqlstore/migrations/migrations.go` and add the new migration IDs to the golden data used by `pkg/services/sqlstore/migrations/migration_ids_golden_test.go` (`pkg/services/sqlstore/migrations/testdata/`) — **Note**: the migration is registered, but `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` was deliberately NOT regenerated: the golden test instructs coding agents not to update it themselves. A maintainer must run `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`; until then `TestOSSMigrationIDsGolden` fails.

### Store

- [X] T017 Define the `Store` interface (requests, decisions, grants, policies, org settings, events, notifications) in `pkg/services/accessrequests/store/store.go`
- [X] T018 Implement request persistence: insert enforcing unique data-model.md `access_request.uid` and unique `(org_id, access_request.pending_key)` (map the unique violation to `duplicate` with the existing UID), get by UID (org-scoped and global for requester), list by view/state/kind with paging ≤ 100, and conditional transition `UPDATE … WHERE state='pending' AND version=?` that bumps data-model.md `access_request.version`, sets `access_request.decided_at` and clears `access_request.pending_key` when leaving `pending` (research R7) in `pkg/services/accessrequests/store/requests.go`
- [X] T019 [P] Implement decision persistence with idempotent insert on unique `(request_id, access_request_decision.actor_key)`, counting distinct `access_request_decision.valid` approvals, and bulk invalidation, per data-model.md `access_request_decision`, in `pkg/services/accessrequests/store/decisions.go`
- [X] T020 [P] Implement grant persistence: insert with data-model.md `access_request_grant.state`=`applying` in the same transaction as the request's move to `approved` (outbox), conditional state updates on `access_request_grant.version`, `access_request_grant.changes` written before `active`, `access_request_grant.attempts`/`access_request_grant.last_error` bookkeeping, and sweeper queries on `(state, ends_at)` and `(state, reminder_sent_at, ends_at)` in `pkg/services/accessrequests/store/grants.go`
- [X] T021 [P] Implement policy and org-settings persistence (get by home, nearest-of-list lookup, upsert, delete; missing org-settings row = defaults) per data-model.md `access_request_policy` and `access_request_org_settings` in `pkg/services/accessrequests/store/policies.go`
- [X] T022 [P] Implement timeline events (written in the caller's transaction, ordered by `(request_id, created)`) and in-app notifications (insert, list by user/unread, mark read, count unread, delete older than 30 days) per data-model.md `access_request_event` and `access_request_notification` in `pkg/services/accessrequests/store/events.go`
- [X] T023 Write `TestIntegrationAccessRequestStore` covering unique `pending_key` with multiple NULLs, concurrent conditional transitions (exactly one wins), idempotent decision insert, outbox insert, sweeper index queries and notification GC on the SQL matrix in `pkg/services/accessrequests/store/store_test.go`

### Service core, routing, gates, observability

- [X] T024 [P] Register Prometheus collectors once via the injected `prometheus.Registerer` (`grafana_access_requests_requests_total{kind,state}`, `decision_duration_seconds{channel}` with 1s…24h buckets, `active_grants{kind}`, `oncall_lookup_errors_total{source}`, `sweep_errors_total{operation}`, `sweep_duration_seconds`) with enum-only labels in `pkg/services/accessrequests/metrics.go` (contracts/ui-and-config.md › Metrics, `contribute/backend/instrumentation.md`)
- [X] T025 [P] Implement the audit helper writing `logger=accessrequests.audit` Info lines (`action`, `orgID`, `requestUID`, `kind`, `targetType`, `targetUID`, `actorUserID`, `channel`; never justification or secrets) and forwarding to `AuditSink` in `pkg/services/accessrequests/service/audit.go`
- [X] T026 Implement `ProvideService` (dependencies from plan.md › Technical Context), the three-layer gate check (toggle via OpenFeature, `cfg.AccessRequests.Enabled`, per-org data-model.md `access_request_org_settings.enabled`) and a `BackgroundService.Run` loop that ticks every `sweep_interval` under `serverlock.LockAndExecute("access-requests-sweep", interval/2, …)` and runs one tick immediately at startup (research R8) in `pkg/services/accessrequests/service/service.go`
- [X] T027 Implement routing: server-side home derivation (dashboard → folder or org for root, folder → itself, datasource → itself, team → itself, elevation → org) with `homeMismatch` on a differing client home (FR-009/010), governing-policy resolution walking `folder.Service.GetParents` to the nearest policy, then org default, then built-in defaults (research R10), approver fan-out (listed users, members of listed teams, managed Admin holders of the home; cap 100; data-model.md `access_request.approvers_snapshot` holds names + IDs only), live authority check (org admin, listed approver, or Admin-on-home via `accesscontrol.Service.Evaluate` on the home's `*.permissions:write`; requester always excluded; elevation → org admins only) and the org-admin fallback / `noApprover` (FR-012/013/017) in `pkg/services/accessrequests/service/routing.go`
- [X] T028 Write routing unit tests: home derivation for each target type, `homeMismatch`, folder inheritance through nested folders, built-in defaults, team-approver expansion, fan-out cap, requester exclusion with org-admin fallback and `noApprover`, elevation decided only by org admins, in `pkg/services/accessrequests/service/routing_test.go`
- [X] T029 [P] Add fakes for `Service` and `Store` for other packages' tests in `pkg/services/accessrequests/accessrequeststest/fake.go`
- [X] T030 Implement API route registration under `/api/access-requests` with `routing.Wrap`, `reqSignedInNoAnonymous`, a gate middleware returning `404 accessrequests.disabled` (except `GET/PUT /settings` for org admins), and swagger `access_requests` tag scaffolding in `pkg/services/accessrequests/api/api.go`
- [X] T031 Wire `accessrequests/service.ProvideService` and the OSS no-op `AuditSink` in `pkg/server/wire.go`, add the service to `pkg/registry/backgroundsvcs/background_services.go`, and run `make gen-go` — Wired in `pkg/server/bootstrap/wire/sets.go` and `pkg/server/wire_core.go` (this repo's equivalent of `wire.go`); `make gen-go` run.
- [X] T032 [P] Expose `accessRequests: { enabled, roleElevationEnabled, crossOrgEnabled }` for the current user/org in `pkg/api/dtos/frontend_settings.go` and `pkg/api/frontendsettings/frontendsettings.go` (contracts/http-api.md › Frontend settings exposure) — Also adds `datasourceSupported`; computed in `pkg/api/bootdata.go` because `frontendsettings.GetBaseFrontendSettings` has no access to services.

### Frontend data layer

- [X] T033 [P] Add TypeScript types for `RequestPreview`, `RequestView`, `RequestListItem`, notifications, policy and settings DTOs mirroring contracts/http-api.md in `public/app/features/access-requests/types.ts`, and the `accessRequests` field on the frontend config type in `packages/grafana-runtime/src/config.ts`
- [X] T034 Create the RTK Query slice (`createApi` with `createBaseQuery` against `/api/access-requests`) with endpoint stubs and tag types (`Request`, `Notifications`, `Policy`, `Settings`), and register its reducer/middleware in the app store, in `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T035 [P] Add MSW handlers and fixtures for every endpoint in contracts/http-api.md in `public/app/features/access-requests/mocks/handlers.ts`
- [X] T036 [P] Implement `useAccessRequestsConfig` (toggle + `config.accessRequests` flags) in `public/app/features/access-requests/hooks/useAccessRequestsConfig.ts`

**Checkpoint**: Foundation ready — tables exist, store and routing are tested, service is wired and gated, frontend data layer is in place

---

## Phase 3: User Story 1 - Request access to a resource from a link and get it once approved (Priority: P1) 🎯 MVP

**Goal**: A user refused on a dashboard, folder or data source submits a time-boxed request; an owner approves or denies it in Grafana; the grant is applied as a managed permission and reverted automatically at the end of the window.

**Independent Test**: With the feature enabled, a Viewer opens a dashboard URL in a folder they cannot see, submits a 1-hour View request, a folder admin approves it from the in-Grafana inbox; the requester can then open the dashboard; after the window ends the requester is again unable to open it and all other access is unchanged (quickstart.md S1, S2).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T037 [P] [US1] Unit tests for create validation (invalid kind/level, duration bounds incl. message with maximum, `alreadyGranted`, `duplicate` with `existingUid`, `kindNotAllowed`, `kindUnsupported` for OSS datasource, `homeMismatch`, `noApprover`, summary captured without datasource user/credentials) in `pkg/services/accessrequests/service/create_test.go`
- [X] T038 [P] [US1] Unit tests for the decision state machine (approve/deny/cancel, requester cannot decide, non-approver rejected, idempotent repeat, concurrent approve+deny yields exactly one final state, grant row only on `approved`) in `pkg/services/accessrequests/service/decide_test.go`
- [X] T039 [P] [US1] Unit tests for the resource-permission applier (apply View/Edit/Admin, `applied:false` when equal or higher already held, revert restores `previousLevel` only when current managed level equals granted level, missing permission counts as reverted, cache cleared) in `pkg/services/accessrequests/grants/resource_test.go`
- [X] T040 [P] [US1] `testing/synctest` tests for the sweeper: expiry revert within one interval, `applying` retry and `failed` after max attempts, overdue grants reverted on the startup tick, in `pkg/services/accessrequests/service/sweeper_test.go`
- [X] T041 [P] [US1] `TestAccessRequestsAPI` handler tests for `GET /preview`, `POST /`, `GET /`, `GET /{uid}` (404 for unrelated users, `summary` omitted for requesters, no emails), `POST /{uid}/approve|deny|cancel`, `GET /notifications`, `POST /notifications/read` and the disabled gate in `pkg/services/accessrequests/api/api_test.go`
- [X] T042 [P] [US1] Frontend tests for `RequestAccessGate` (shows form on 403/404, redirects on `alreadyHeld`, links `existingPendingUid`, falls back to original error when disabled; submit in ≤ 3 interactions) in `public/app/features/access-requests/components/RequestAccessGate.test.tsx`
- [X] T043 [P] [US1] Frontend tests for `AccessRequestPage` (requester vs approver card, approve/deny with comment, cancel, timeline entries) and `AccessRequestsInboxPage` (*To decide* / *My requests* tabs) in `public/app/features/access-requests/pages/AccessRequestPage.test.tsx` and `public/app/features/access-requests/pages/AccessRequestsInboxPage.test.tsx`

### Implementation for User Story 1 (backend)

- [X] T044 [P] [US1] Implement the resource-permission applier for dashboards, folders and data sources via `DashboardPermissionsService`/`FolderPermissionsService`/`DatasourcePermissionsService.SetUserPermission`, recording data-model.md `access_request_grant.changes` (*GrantChanges* `resourcePermission`) with the revert rule, plus `Capabilities()` detection of the OSS datasource stub (research R5, R6) in `pkg/services/accessrequests/grants/resource.go`
- [X] T045 [US1] Implement the applier dispatcher that takes only a persisted approved grant row, selects the applier by data-model.md `access_request_grant.kind`, and calls `accesscontrol.Service.ClearUserPermissionCache` after every change (FR-019, FR-025) in `pkg/services/accessrequests/grants/grants.go`
- [X] T046 [US1] Implement read models: `Preview` (kind, title, folder-path titles, requestable levels, duration default/max, approver names, `alreadyHeld`, `existingPendingUid`; FR-003) and `RequestView` with viewer flags, stripping data-model.md `access_request.summary` for non-approvers and never returning emails (FR-004, FR-041) in `pkg/services/accessrequests/service/visibility.go`
- [X] T047 [US1] Implement `Create` for `resource_access`: validate data-model.md `access_request.kind`/`access_request.target_type`/`access_request.level` combination, `access_request.justification`, `access_request.duration_seconds` against the governing policy max and `cfg.AccessRequests.MaxGrantDuration`, `access_request.permanent` (rejected for this kind), already-held check, derive home into `access_request.home_type`/`access_request.home_uid`, set `access_request.pending_key`, snapshot `access_request.required_approvals`, `access_request.policy_uid` and `access_request.approvers_snapshot`, capture `access_request.summary` (*ResourceSummary*: never datasource `user`/`basicAuthUser`/secure JSON), write the `created` event and audit line, in `pkg/services/accessrequests/service/create.go`
- [X] T048 [US1] Implement `Approve`/`Deny`/`Cancel`: live FR-017 check, idempotent decision insert per data-model.md `access_request_decision.actor_key` with `access_request_decision.channel` and optional `access_request_decision.comment`, approve when distinct valid approvals reach data-model.md `access_request.required_approvals`, deny ends at once, optimistic transition on `access_request.version` with retry, outbox grant row in the same transaction (data-model.md `access_request_grant.starts_at`, `access_request_grant.ends_at` = approval time + duration), timeline events, metrics and audit (FR-015–FR-018) in `pkg/services/accessrequests/service/decide.go`
- [X] T049 [US1] Implement grant application after commit (outbox: `applying → active`, failure → `attempts`++ and sanitized `last_error`; `failed` after max attempts with `grant_apply_failed` event and org-admin notification) in `pkg/services/accessrequests/service/apply.go`
- [X] T050 [US1] Implement sweeper steps for expiry (revert then `active → ended`, request `approved → expired`, `expired` event, requester notification) and `applying` retries, with `sweep_errors_total`/`sweep_duration_seconds` metrics, in `pkg/services/accessrequests/service/sweeper.go`
- [X] T051 [P] [US1] Add email templates `access_request_new`, `access_request_decided` and `access_request_ended` (approver card fields only, link to `/access-requests/{uid}?orgId=…`, no one-click decisions, FR-040) in `emails/templates/access_request_new.mjml`, `emails/templates/access_request_new.txt`, `emails/templates/access_request_decided.mjml`, `emails/templates/access_request_decided.txt`, `emails/templates/access_request_ended.mjml`, `emails/templates/access_request_ended.txt`, and build them into `public/emails/`
- [X] T052 [US1] Implement notifications: in-app rows per data-model.md `access_request_notification.type` and emails via `notifications.Service.SendEmailCommandHandler` for new requests (every resolved approver except the requester, fan-out cap recorded in the `notified` event) and for decided/expired/cancelled (requester) in `pkg/services/accessrequests/service/notify.go`
- [X] T053 [US1] Implement handlers and swagger annotations for `GET /preview`, `POST /`, `GET /`, `GET /{uid}`, `POST /{uid}/approve`, `POST /{uid}/deny`, `POST /{uid}/cancel`, `GET /notifications`, `POST /notifications/read` per contracts/http-api.md in `pkg/services/accessrequests/api/requests.go` and `pkg/services/accessrequests/api/dtos.go`
- [X] T054 [US1] Add the *Access requests* nav item under the profile/"me" section when the feature is enabled in `pkg/services/navtree/navtreeimpl/navtree.go`

### Implementation for User Story 1 (frontend)

- [X] T055 [US1] Implement RTK Query endpoints `getPreview`, `createRequest`, `listRequests`, `getRequest`, `approve`, `deny`, `cancel`, `getNotifications` (60 s polling while visible), `markNotificationsRead` with cache-tag invalidation in `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T056 [P] [US1] Implement `RequestForm` (level radio from `requestableLevels`, duration select pre-filled with the default and bounded by the max, justification textarea, submit; `t()` keys `access-requests.*`; e2e selectors) in `public/app/features/access-requests/components/RequestForm.tsx`
- [X] T057 [P] [US1] Implement `RequestCard`, `Timeline` and `DecisionControls` (approve/deny with optional comment, cancel, driven by `viewer.*` flags) in `public/app/features/access-requests/components/RequestCard.tsx`, `public/app/features/access-requests/components/Timeline.tsx`, `public/app/features/access-requests/components/DecisionControls.tsx`
- [X] T058 [US1] Implement `RequestAccessGate` (calls preview; redirect on `alreadyHeld`; link on `existingPendingUid`; inline `RequestForm`; original error when disabled) in `public/app/features/access-requests/components/RequestAccessGate.tsx`
- [X] T059 [US1] Implement `AccessRequestPage`, `AccessRequestsInboxPage` (*To decide*, *My requests*, *All* for org admins) and `NewAccessRequestPage` (query params `kind`, `targetType`, `targetUid`) in `public/app/features/access-requests/pages/AccessRequestPage.tsx`, `public/app/features/access-requests/pages/AccessRequestsInboxPage.tsx`, `public/app/features/access-requests/pages/NewAccessRequestPage.tsx`
- [X] T060 [P] [US1] Implement `useNotificationsBadge` (badge = `unreadCount + pendingToDecide`, toast on new unread items) and attach it to the nav item in `public/app/features/access-requests/hooks/useNotificationsBadge.ts`
- [X] T061 [US1] Render `RequestAccessGate` with `targetType=dashboard` on dashboard 403/404 when the feature is on in `public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.ts` and `public/app/features/dashboard-scene/pages/DashboardScenePage.tsx`
- [X] T062 [P] [US1] Render `RequestAccessGate` with `targetType=folder` on folder 403/404 in `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx`
- [X] T063 [P] [US1] Render `RequestAccessGate` with `targetType=datasource` on data source 403/404 (only when datasource requests are supported) in `public/app/features/connections/pages/EditDataSourcePage.tsx`

**Checkpoint**: User Story 1 is fully functional and testable on its own (quickstart.md S1, S2)

---

## Phase 4: User Story 2 - Approvers decide from wherever they are (Priority: P1)

**Goal**: Approvers are reached in-app, by email and in Slack; they can decide from the request page, inbox, email link (to the page) or verified Slack buttons.

**Independent Test**: Create a request whose home policy names a Slack contact point configured with a signing secret; click *Approve* in Slack; verify the grant is applied, the Slack message updates to "Approved by <name> · <duration>", and the decision appears in the timeline with channel *Slack* (quickstart.md S4).

### Tests for User Story 2 ⚠️

- [X] T064 [P] [US2] Signature verification tests (valid, missing, tampered body, timestamp > 5 min, replayed signature, constant-time compare) in `pkg/services/accessrequests/slack/verify_test.go`
- [X] T065 [P] [US2] Block Kit tests (interactive vs link-only, mrkdwn escaping of `&`, `<`, `>`, justification truncated to 300 chars, no emails/secrets, status lines after each state) in `pkg/services/accessrequests/slack/blocks_test.go`
- [X] T066 [P] [US2] Callback handler tests: 401 for bad/old/missing signature, unknown contact point or no secret; ephemeral "not an approver" for unmapped users, the requester and service accounts; "Already approved by <name>"; decision recorded with `channel=slack` and `chat.update` called; contact point in path must match `slack_ref.contactPointUid`, in `pkg/services/accessrequests/api/slack_callback_test.go`
- [X] T067 [P] [US2] Frontend test: opening `/access-requests/:uid?via=email` records nothing until the approver clicks, then sends `channel=email_link`; already-decided response shows who decided, in `public/app/features/access-requests/components/DecisionControls.test.tsx`

### Implementation for User Story 2

- [X] T068 [US2] Upstream prerequisite: add the optional secure field `signingSecret` to the Slack v1 integration schema in `github.com/grafana/alerting` (`receivers/slack`), then bump the module pin in `go.mod`/`go.sum` (and `go.work.sum` if changed) (contracts/slack-interactions.md › Contact point extension, research R14) — **Note**: cannot be done in this repository (the field belongs to the upstream `github.com/grafana/alerting` module). The consumer side is implemented: `slack.FromReceiver` reads `signingSecret` from the decrypted integration settings, so contact points become interactive as soon as the upstream field exists. No `go.mod` bump was made; until then every Slack contact point is link-only.
- [X] T069 [P] [US2] Implement the Slack Web API client (`chat.postMessage`, `chat.update`, `users.info`, incoming-webhook post, `response_url` ephemeral reply) over the infra HTTP client provider in `pkg/services/accessrequests/slack/client.go`
- [X] T070 [P] [US2] Implement Block Kit builders for the approver card, Approve/Deny (`ar_approve`/`ar_deny`, value = request UID), *Open in Grafana* link and post-decision status lines per contracts/slack-interactions.md in `pkg/services/accessrequests/slack/blocks.go`
- [X] T071 [P] [US2] Implement signature verification (`v0=` HMAC-SHA256 over `v0:{ts}:{body}`, `|now − ts| ≤ cfg.SlackReplayWindow`, constant-time compare) and a 10-minute seen-signature replay cache (`infra/localcache`) in `pkg/services/accessrequests/slack/verify.go`
- [X] T072 [US2] Implement contact-point resolution via `ngalert/notifier.ReceiverService.GetReceiver(…, decrypt=true, service identity)` returning token, webhook URL, recipient, signing secret and `interactive` flag in `pkg/services/accessrequests/slack/contactpoint.go`
- [X] T073 [US2] Extend notifications to post exactly one Slack message to the governing policy's contact point (data-model.md `access_request_policy.contact_point_uid`) and store data-model.md `access_request.slack_ref` (`contactPointUid`, `channelId`, `ts`, `updatable`, `interactive`), and to `chat.update` the message on every later state change (approved, denied, cancelled, revoked, expired) in `pkg/services/accessrequests/service/notify.go`
- [X] T074 [US2] Implement `POST /api/access-requests/slack/interactions/{orgId}/{contactPointUid}` with no session/CSRF, following the 10 processing steps in contracts/slack-interactions.md (64 KiB body cap, inline steps 1–7, async steps 8–10 with 10 s deadline, `users.info` email → Grafana user in org, enabled, not a service account, FR-017 check, decision with `channel=slack`), Info logs `Rejected Slack interaction` with bounded `reason`, in `pkg/services/accessrequests/api/slack_callback.go`, and register it outside the signed-in group in `pkg/services/accessrequests/api/api.go`
- [X] T075 [US2] Return `alreadyDecided` with `state` and `decidedBy` display name for decisions on non-pending requests in every channel (US2-7) in `pkg/services/accessrequests/service/decide.go`
- [X] T076 [US2] Accept `channel=email_link` on approve/deny as a label only (no extra authority) and observe `decision_duration_seconds{channel}` on every recorded decision in `pkg/services/accessrequests/service/decide.go`
- [X] T077 [US2] Make email links carry `?via=email` and pass `channel=email_link` from `DecisionControls`, and show the "already decided by <name>" message, in `public/app/features/access-requests/components/DecisionControls.tsx`

**Checkpoint**: User Stories 1 and 2 both work independently (quickstart.md S4)

---

## Phase 5: User Story 3 - On-call responder gets elevated access in under a minute (Priority: P2)

**Goal**: Users request org role elevation (decided by org admins); requesters who are on call per the governing policy's on-call source are auto-approved; roles revert at the end of the window.

**Independent Test**: Configure the org default policy (seeded through the store) with a Custom endpoint on-call source returning the responder's email; as an org Viewer request Editor for 2 hours; verify approval within 10 s, the role is Editor, and after 2 hours (simulated clock) the role is back to Viewer (quickstart.md S5).

### Tests for User Story 3 ⚠️

- [X] T078 [P] [US3] Role applier tests (apply Editor/Admin from Viewer, `applied:false` when already ≥, revert only when current role still equals `grantedRole`) in `pkg/services/accessrequests/grants/role_test.go`
- [X] T079 [P] [US3] `safeclient` tests: non-HTTPS rejected, loopback/private/link-local/169.254.169.254/CGNAT/IPv6 ULA blocked at dial time, `oncall_allowed_hosts` exemption, redirect to a blocked host refused, > 3 redirects stopped, response size cap, timeout, in `pkg/services/accessrequests/oncall/safeclient/safeclient_test.go`
- [X] T080 [P] [US3] Provider tests with `httptest` TLS servers for IRM, PagerDuty, Opsgenie (US/EU) and Custom (JMESPath result must be a list of strings) in `pkg/services/accessrequests/oncall/provider_test.go`
- [X] T081 [P] [US3] `testing/synctest` tests for the per-policy lookup cache (TTL hit/expiry, failures not cached, errors counted by `source`) in `pkg/services/accessrequests/oncall/cache_test.go`
- [X] T082 [P] [US3] Service tests for elevation and auto-approval: on-call requester auto-approved with actor `oncall`/channel `oncall`; not on call, lookup failure or timeout falls back to human approval; requester without email falls back; folder-policy source never auto-approves elevation; elevation rejected when disabled; context dashboard/folder recorded; in `pkg/services/accessrequests/service/oncall_test.go`
- [X] T083 [P] [US3] Frontend tests for `RequestElevationModal` (hidden when `roleElevationEnabled=false` or user is Admin; sends `context.dashboardUid`) in `public/app/features/access-requests/components/RequestElevationModal.test.tsx`

### Implementation for User Story 3

- [X] T084 [P] [US3] Implement the basic-role applier via `org.Service.UpdateOrgUser`, recording *GrantChanges* `basicRole` in data-model.md `access_request_grant.changes` (research R5) in `pkg/services/accessrequests/grants/role.go`
- [X] T085 [US3] Extend `Create` for `role_elevation`: data-model.md `access_request.level` limited to `Editor`/`Admin`, home forced to org, `access_request.context_dashboard_uid`/`access_request.context_folder_uid` recorded for display only (FR-011), rejected with `kindNotAllowed` when data-model.md `access_request_org_settings.role_elevation_enabled` is false (US3-5), in `pkg/services/accessrequests/service/create.go`
- [X] T086 [US3] Implement org settings get/update for data-model.md `access_request_org_settings.enabled` and `access_request_org_settings.role_elevation_enabled` (org admins only; `settings_changed` audit line) in `pkg/services/accessrequests/service/settings.go`, and handlers `GET /settings` / `PUT /settings` (with read-only instance values) in `pkg/services/accessrequests/api/settings.go`
- [X] T087 [P] [US3] Implement `safeclient`: HTTPS only, `net.Dialer.Control` IP guard on the dialed address, `oncall_allowed_hosts` hosts/CIDRs, `CheckRedirect` re-validation (max 3), no env proxy, `oncall_timeout`, `io.LimitReader(oncall_max_response_bytes)` (FR-029) in `pkg/services/accessrequests/oncall/safeclient/safeclient.go`
- [X] T088 [US3] Define the `Provider` interface `CurrentOnCallEmails(ctx, cfg)` and the sanitized error categories (`timeout`, `blocked_destination`, `non_https`, `bad_status`, `bad_path`, `too_large`, `auth_failed`, `network`) in `pkg/services/accessrequests/oncall/provider.go`
- [X] T089 [P] [US3] Implement the Grafana IRM provider (API URL from the installed IRM plugin settings, schedules → `on_call_now` → user emails) in `pkg/services/accessrequests/oncall/irm.go`
- [X] T090 [P] [US3] Implement the PagerDuty provider (pinned `api.pagerduty.com`, `/oncalls?schedule_ids[]=…&include[]=users&earliest=true`) in `pkg/services/accessrequests/oncall/pagerduty.go`
- [X] T091 [P] [US3] Implement the Opsgenie provider (pinned `api.opsgenie.com` / `api.eu.opsgenie.com` per *OnCallSource* `region`, `/v2/schedules/{id}/on-calls?flat=true`) in `pkg/services/accessrequests/oncall/opsgenie.go`
- [X] T092 [P] [US3] Implement the Custom provider (HTTPS GET with configured headers, JMESPath `emailsPath` via `github.com/jmespath-community/go-jmespath`, result must be `[]string`) in `pkg/services/accessrequests/oncall/custom.go`
- [X] T093 [P] [US3] Implement encryption/decryption of data-model.md `access_request_policy.oncall_secure` (`apiKey`, `headers`) with `secrets.Service` and validation of data-model.md `access_request_policy.oncall` (*OnCallSource*: `custom.url` must be `https://`, `emailsPath` must compile, `region` only for Opsgenie, `scheduleIds` required for pagerduty/opsgenie/irm) in `pkg/services/accessrequests/oncall/secure.go`
- [X] T094 [US3] Implement the per-policy lookup cache in `infra/localcache` with `oncall_cache_ttl`, failures not cached, `oncall_lookup_errors_total{source}` and a log line on failure, in `pkg/services/accessrequests/oncall/cache.go`
- [X] T095 [US3] Wire auto-approval into `Create`: only when the request's own governing policy owns the source (elevation only via the org default policy, FR-028), synchronous lookup bounded by `oncall_timeout`, decision with data-model.md `access_request_decision.actor_key`=`oncall`, `access_request_decision.actor_user_id`=0, `access_request_decision.channel`=`oncall`, `auto_approved` event, grant applied before responding (SC-001), fallback to human approval and notifications on miss/failure, in `pkg/services/accessrequests/service/create.go`
- [X] T096 [US3] Implement RTK Query endpoints `getSettings`/`updateSettings` in `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T097 [P] [US3] Implement `RequestElevationModal` (role Editor/Admin, duration, justification, optional `context.dashboardUid`) in `public/app/features/access-requests/components/RequestElevationModal.tsx`
- [X] T098 [US3] Add *Request elevation* to the dashboard toolbar "more" menu in `public/app/features/dashboard-scene/scene/NavToolbarActions.tsx` and to the profile menu in `public/app/core/components/AppChrome/TopBar/ProfileButton.tsx` (hidden when `roleElevationEnabled=false` or user is already Admin)
- [X] T099 [US3] Implement `OrgAccessRequestsSettingsPage` with the feature and role-elevation switches and read-only instance values at `/admin/access-requests` (Administration → Users and access) in `public/app/features/access-requests/pages/OrgAccessRequestsSettingsPage.tsx`

**Checkpoint**: User Story 3 works independently (quickstart.md S5 steps 2–4, 6–7)

---

## Phase 6: User Story 4 - Owners manage approval policies (Priority: P2)

**Goal**: Home owners and org admins configure approvers, required approvals, durations, allowed kinds/levels, Slack contact point and on-call source on an *Access requests* tab next to *Permissions*; org admins set the org default policy.

**Independent Test**: As a folder admin, set a policy with two required approvals and a 4-hour maximum on folder F; request access to a dashboard in a subfolder of F; verify both limits apply and the request needs two distinct approvers (quickstart.md S3, S5 step 1/5).

### Tests for User Story 4 ⚠️

- [X] T100 [P] [US4] Policy service tests: authorization (Admin on home or org admin; org default only org admin; `policyForbidden`), validation (`required_approvals` 1|2, default ≤ max ≤ instance max with `policyInvalid`, `allowed_kinds` valid for the home type, contact point exists with a Slack integration), write-only secure fields (omit keeps, `null` clears, never returned), org default cannot be deleted, re-evaluation of pending requests (refresh required approvals, invalidate decisions of removed approvers, auto-approve when enough) in `pkg/services/accessrequests/service/policies_test.go`
- [X] T101 [P] [US4] Handler tests for `GET/PUT/DELETE /policies/{homeType}/{homeUid}` (inherited response with `inheritedFrom`, no channel ID or secrets) and `POST /policies/{homeType}/{homeUid}/oncall/test` (returns only `ok`, `httpStatus`, `emails`, `error`; never body or headers) in `pkg/services/accessrequests/api/policies_test.go`
- [X] T102 [P] [US4] Frontend tests for `PolicyEditor` (inherited read-only view with *Override*, max capped to instance value, two approvals, Test source result rendering, secure fields shown as "configured") in `public/app/features/access-requests/components/PolicyEditor.test.tsx`

### Implementation for User Story 4

- [X] T103 [US4] Implement policy get (own or inherited with effective values), upsert and delete with validation of data-model.md `access_request_policy.approvers`, `access_request_policy.required_approvals`, `access_request_policy.default_duration_seconds`, `access_request_policy.max_duration_seconds` (rejected above `cfg.AccessRequests.MaxGrantDuration`, US4-2), `access_request_policy.allowed_kinds`, `access_request_policy.allowed_levels`, `access_request_policy.allow_permanent_membership` (team homes only), `access_request_policy.contact_point_uid`, `access_request_policy.oncall` / `access_request_policy.oncall_secure` (via `oncall/secure.go`), setting `access_request_policy.updated_by`, authorization per FR-033, and `policy_changed` audit, in `pkg/services/accessrequests/service/policies.go`
- [X] T104 [US4] Implement re-evaluation of pending requests on policy change: refresh data-model.md `access_request.required_approvals` and `access_request.policy_uid`, set data-model.md `access_request_decision.valid`=false for actors no longer approvers, approve when distinct valid approvals now suffice (FR-035), in `pkg/services/accessrequests/service/policies.go`
- [X] T105 [US4] Enforce data-model.md `access_request_policy.allowed_levels` in `Create` and in preview's `requestableLevels` in `pkg/services/accessrequests/service/create.go` and `pkg/services/accessrequests/service/visibility.go`
- [X] T106 [US4] Implement **Test source** running the same provider lookup on stored or unsaved config and returning `{ok, httpStatus, emails, error}` with sanitized categories only (FR-030) in `pkg/services/accessrequests/service/oncall_test_source.go`
- [X] T107 [US4] Implement handlers and swagger for `GET/PUT/DELETE /policies/{homeType}/{homeUid}` (`homeUid` = `-` for org) and `POST /policies/{homeType}/{homeUid}/oncall/test` per contracts/http-api.md, exposing `contactPoint.interactive` but never channel IDs or secrets, in `pkg/services/accessrequests/api/policies.go`
- [X] T108 [US4] Implement RTK Query endpoints `getPolicy`, `updatePolicy`, `deletePolicy`, `testOnCallSource` in `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T109 [P] [US4] Implement `ContactPointPicker` (org contact points with Slack integrations, shows *interactive* and the Interactivity URL `/api/access-requests/slack/interactions/{orgId}/{cpUid}` when interactive) in `public/app/features/access-requests/components/ContactPointPicker.tsx`
- [X] T110 [P] [US4] Implement `OnCallSourceEditor` (type, schedule IDs, region, URL, JMESPath, `SecretInput` for API key and header values, **Test source** button showing `ok`, `httpStatus`, `emails[]`) in `public/app/features/access-requests/components/OnCallSourceEditor.tsx`
- [X] T111 [US4] Implement `PolicyEditor` (approvers user/team pickers with "Admins of this …" empty state, required approvals 1/2, default and max duration capped to instance max, allowed kinds and levels, permanent membership for teams, contact point, on-call source, inherited read-only view with *Override*) in `public/app/features/access-requests/components/PolicyEditor.tsx`
- [X] T112 [P] [US4] Add the *Access requests* tab next to *Permissions* for folder Admins and org admins in `public/app/features/folders/state/navModel.ts` and render `PolicyEditor` for `homeType=folder` in `public/app/features/browse-dashboards/BrowseFolderAccessRequestsPage.tsx` (route added in `public/app/features/access-requests/routes.tsx`)
- [X] T113 [P] [US4] Add the *Access requests* tab next to *Permissions* for users who can edit the team policy in `public/app/features/teams/TeamPages.tsx` and `public/app/features/teams/state/navModel.ts`
- [X] T114 [P] [US4] Add the *Access requests* tab next to *Permissions* on data source pages (only when datasource requests are supported) in `public/app/features/datasources/state/navModel.ts` and `public/app/features/connections/pages/EditDataSourcePage.tsx`
- [X] T115 [US4] Add the org default policy editor (`homeType=org`) to `public/app/features/access-requests/pages/OrgAccessRequestsSettingsPage.tsx`

**Checkpoint**: User Story 4 works independently (quickstart.md S3)

---

## Phase 7: User Story 5 - Expiry reminder, extension and early revoke (Priority: P2)

**Goal**: Requesters get a reminder with *Extend* 15 minutes before a grant ends; extensions move the existing grant's end time after approval; approvers and org admins can revoke early.

**Independent Test**: Create a 30-minute grant; verify the reminder arrives 15 minutes before end; extend it and approve; verify the end time moved; then revoke it and verify access is removed immediately and the request is *Revoked* (quickstart.md S6).

### Tests for User Story 5 ⚠️

- [X] T116 [P] [US5] `testing/synctest` tests: reminder sent once at `ends_at − reminder_lead_time`, reset after extension; approved extension moves `ends_at` to approval time + duration bounded by policy max with no second grant; extension approved after the grant ended creates a fresh grant; revoke reverts synchronously and sets *Revoked*, in `pkg/services/accessrequests/service/extend_revoke_test.go`
- [X] T117 [P] [US5] Handler tests for `POST /{uid}/revoke` (FR-017 or org admin, active grant only) and `POST /{uid}/extend` (caller owns the grant, same kind/target/level) in `pkg/services/accessrequests/api/extend_revoke_test.go`
- [X] T118 [P] [US5] Frontend tests for Extend (pre-filled from `?extends=`) and Revoke controls in `public/app/features/access-requests/pages/NewAccessRequestPage.test.tsx`

### Implementation for User Story 5

- [X] T119 [P] [US5] Add the `access_request_reminder` email template with an *Extend* link to `/access-requests/new?extends=<grantUid>` in `emails/templates/access_request_reminder.mjml` and `emails/templates/access_request_reminder.txt`, and build it into `public/emails/`
- [X] T120 [US5] Add the reminder step to the sweeper (grants with data-model.md `access_request_grant.ends_at` − `reminder_lead_time` ≤ now and `access_request_grant.reminder_sent_at` NULL; set `reminder_sent_at`; `reminder_sent` event; in-app + email reminder) in `pkg/services/accessrequests/service/sweeper.go` and `pkg/services/accessrequests/service/notify.go`
- [X] T121 [US5] Implement extension requests in `Create` (data-model.md `access_request.extends_grant_id` must reference the caller's grant with the same kind/target/level; `extension_requested` event) in `pkg/services/accessrequests/service/create.go`
- [X] T122 [US5] Implement applying an approved extension: move the linked grant's data-model.md `access_request_grant.ends_at` to approval time + duration (≤ approval time + policy max, FR-024), clear `access_request_grant.reminder_sent_at`, `extended` event, no second grant; if the linked grant already ended, create a fresh grant (US5-4), in `pkg/services/accessrequests/service/decide.go`
- [X] T123 [US5] Implement `Revoke`: FR-017 check or org admin, active grant only, synchronous revert then `active → revoked` and request `approved → revoked`, `revoked` event, requester notification, Slack update, audit `grant_revoked`, in `pkg/services/accessrequests/service/decide.go`
- [X] T124 [US5] Implement handlers and swagger for `POST /{uid}/revoke` and `POST /{uid}/extend` in `pkg/services/accessrequests/api/requests.go`
- [X] T125 [US5] Implement RTK Query endpoints `revoke` and `extend`, *Revoke* / *Extend* controls driven by `viewer.canRevoke`/`viewer.canExtend`, and `extends` query param handling in `public/app/features/access-requests/api/accessRequestsApi.ts`, `public/app/features/access-requests/components/DecisionControls.tsx` and `public/app/features/access-requests/pages/NewAccessRequestPage.tsx`

**Checkpoint**: User Story 5 works independently (quickstart.md S6)

---

## Phase 8: User Story 6 - Join a team (Priority: P3)

**Goal**: Users request team membership (time-boxed, or permanent when the team policy allows it); team admins or the policy's approvers decide.

**Independent Test**: Request membership of team T for 1 hour; team admin approves; user is a member; after an hour the membership is removed unless it existed before the grant (quickstart.md S7 steps 1–2).

### Tests for User Story 6 ⚠️

- [X] T126 [P] [US6] Team applier tests (`existedBefore=true` adds and removes nothing; removal only if still a plain Member; permanent grant has no end and is never swept) in `pkg/services/accessrequests/grants/team_test.go`
- [X] T127 [P] [US6] Service tests for team requests (`permanentNotAllowed` without policy flag, permanent allowed with it, `alreadyGranted` for members, team admins decide) in `pkg/services/accessrequests/service/team_test.go`
- [X] T128 [P] [US6] Frontend test for *Request to join* (shown to non-members only, *Permanent* offered only when `allowPermanent`) in `public/app/features/teams/TeamPages.test.tsx`

### Implementation for User Story 6

- [X] T129 [P] [US6] Implement the team-membership applier via `TeamPermissionsService.SetUserPermission(…, "Member")`, recording *GrantChanges* `teamMembership` in data-model.md `access_request_grant.changes` (research R5) in `pkg/services/accessrequests/grants/team.go`
- [X] T130 [US6] Extend `Create` for `team_membership`: data-model.md `access_request.level`=`Member`, home = team, data-model.md `access_request.permanent` only when data-model.md `access_request_policy.allow_permanent_membership` is true (then `access_request.duration_seconds` NULL and grant `access_request_grant.ends_at` NULL), in `pkg/services/accessrequests/service/create.go`
- [X] T131 [US6] Add the *Request to join* action for non-members opening `NewAccessRequestPage` with `kind=team_membership&targetType=team`, and the *Permanent* duration option when `allowPermanent`, in `public/app/features/teams/TeamPages.tsx` and `public/app/features/access-requests/components/RequestForm.tsx`

**Checkpoint**: User Story 6 works independently

---

## Phase 9: User Story 7 - Request access to something in another org (Priority: P3)

**Goal**: With `allow_cross_org_requests` on, a non-member following a link into another org can request access there; on approval they join that org with role `None` plus the requested access, and both are reverted at the end.

**Independent Test**: With `allow_cross_org_requests = true`, a user who is a member of org A only opens a dashboard link in org B, requests View for 1 hour, an org B folder admin approves, the user can open the dashboard in org B; after expiry both the permission and the org B membership added by the grant are removed (quickstart.md S7 step 3).

### Tests for User Story 7 ⚠️

- [X] T132 [P] [US7] Preview tests: for another org, existing and missing UIDs return identical status and body (`"Dashboard in <org name>"`, empty `folderPath` and `approverNames`); cross-org preview refused when disabled, in `pkg/services/accessrequests/service/crossorg_test.go`
- [X] T133 [P] [US7] Org-membership applier tests (adds with role `None`; revert removes only if `existedBefore=false` and role still `None`) in `pkg/services/accessrequests/grants/orgmembership_test.go`
- [X] T134 [P] [US7] Frontend test: link with another `orgId` shows the cross-org gate when enabled and the normal not-found page when disabled, in `public/app/features/access-requests/components/RequestAccessGate.crossorg.test.tsx`

### Implementation for User Story 7

- [X] T135 [P] [US7] Implement the org-membership applier via `org.Service.AddOrgUser(role=None)` / `RemoveOrgUser`, recording *GrantChanges* `orgMembership` in data-model.md `access_request_grant.changes`, applied before the resource permission, in `pkg/services/accessrequests/grants/orgmembership.go`
- [X] T136 [US7] Implement the cross-org preview path that is indistinguishable for missing and existing UIDs (FR-005) in `pkg/services/accessrequests/service/visibility.go`
- [X] T137 [US7] Extend `Create` for `orgId` ≠ current org: only when `allow_cross_org_requests`, request stored with data-model.md `access_request.org_id` = target org and `access_request.cross_org`=true, approvers resolved in that org, target-not-found reported only after submission, in `pkg/services/accessrequests/service/create.go`
- [X] T138 [US7] Allow requesters to list (`view=mine` across orgs by `requester_user_id`) and read their own cross-org requests without org membership, with notification links carrying `?orgId=`, in `pkg/services/accessrequests/service/visibility.go` and `pkg/services/accessrequests/api/requests.go`
- [X] T139 [US7] Detect a link into another org where the user is not a member and pass `orgId` to preview/create when `crossOrgEnabled`, in `public/app/features/access-requests/components/RequestAccessGate.tsx`

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Lifecycle edge cases, generated artifacts, E2E, docs and validation across all stories

- [X] T140 Write `testing/synctest` tests for the sweeper validation pass (deleted target → pending `cancelled`, active grant ended; moved dashboard → re-routed, approvals invalidated, new approvers notified; requester deleted/disabled/removed → pending cancelled, grants ended; org disabled → pending cancelled, active grants keep expiring) in `pkg/services/accessrequests/service/lifecycle_test.go`
- [X] T141 Implement the sweeper validation pass (research R9) setting data-model.md `access_request.state` to `cancelled`, re-deriving `access_request.home_type`/`access_request.home_uid` with `rerouted` event and `access_request_decision.valid`=false on move, and ending grants for deleted targets or removed requesters, in `pkg/services/accessrequests/service/sweeper.go`
- [X] T142 [P] Add notification GC (delete data-model.md `access_request_notification` rows older than 30 days) and refresh the `active_grants{kind}` gauge each tick in `pkg/services/accessrequests/service/sweeper.go`
- [X] T143 [P] Run `make swagger-gen` and commit the regenerated OpenAPI specs (`public/api-merged.json`, `public/openapi3.json`) — `make swagger-gen` (valid) and the `openapi3conv` steps were run. The committed specs were already out of date with unrelated upstream code, so a full regeneration also rewrote unrelated sections. Only the new `/access-requests` paths and their definitions/responses were kept in both files, which keeps the diff additive. Not committed, as instructed.
- [X] T144 [P] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json` — Ran the OSS step (`i18next-cli extract --sync-primary`): `public/locales/en-US/grafana.json` has 248 added lines and no deletions. The packages/plugins extract steps were skipped because none of their strings changed. Not committed, as instructed.
- [X] T145 [P] Write the Playwright E2E for the core loop (gate → submit → approve as folder admin → dashboard opens → revoke) in `e2e-playwright/various-suite/access-requests.spec.ts` — Spec written. **Not executed:** it needs a running backend with `iam.accessRequests` and `[access_requests] enabled=true`, and it skips itself when `/api/access-requests/settings` returns 404.
- [X] T146 [P] Write administrator documentation (enablement, policies, Slack app setup and Interactivity URL per contact point, on-call sources, `oncall_allowed_hosts`, OSS data source limitation) following `docs/AGENTS.md` in `docs/sources/administration/access-requests/_index.md`
- [X] T147 Security review across `pkg/services/accessrequests/`: no justification text, emails, tokens or payloads in logs; mrkdwn escaping; parameterized queries only; 404 (not 403) for unauthorized reads; no self-approval in any channel (SC-004)
- [X] T148 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, `go test ./pkg/services/accessrequests/...`, `go test -run TestMigrationIDs ./pkg/services/sqlstore/migrations/` and `pnpm exec jest --no-watch public/app/features/access-requests`, and fix findings — Results:
  - `make lint-go` on the new and changed Go packages: 0 issues.
  - `go test -race ./pkg/services/accessrequests/...`: all pass; the store integration test runs on SQLite.
  - `go vet ./pkg/api/ ./pkg/server/...`: OK.
  - Root `tsc --noEmit`: OK. Full `pnpm typecheck` was not run.
  - eslint and prettier on the changed frontend files: clean.
  - jest for the feature and its integration points: passing.
  - `TestOSSMigrationIDsGolden` **fails by design** until a human updates the golden file (see T016).
  - `pnpm lint` across the whole repo was not run.
- [X] T149 Run the manual scenarios S1–S8 in `specs/001-access-requests/quickstart.md` and record results; stop for human approval before any `git push` (AGENTS.md › Human Review Gates) — **Not executed:** there is no interactive browser or Slack/PagerDuty environment in this run, so scenarios S1–S8 were not run by hand. They are covered by service, API and jest tests; S2 (real Slack) and S3 (real on-call providers) remain unverified end to end. Nothing was committed or pushed; the human review gate before `git push` still applies.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phase 3–9)**: All depend on Foundational
  - US1 (P1) first: it provides the request/decide/grant/sweep machinery
  - US2 (P1), US3 (P2), US4 (P2), US5 (P2), US6 (P3), US7 (P3) build on US1's `create.go`, `decide.go`, `notify.go`, `sweeper.go` and frontend pages
- **Polish (Phase 10)**: Depends on the stories that are in scope

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories
- **US2 (P1)**: After US1 (extends `notify.go`, `decide.go`, `DecisionControls`). T068 (upstream `grafana/alerting` change) can start any time and is the long pole; until it merges, every contact point is link-only, which still satisfies FR-038
- **US3 (P2)**: After US1 (grant/revert machinery). Independent of US4: its test seeds the org default policy through the store
- **US4 (P2)**: After US1. Uses `oncall/secure.go` and providers from US3 for on-call fields and **Test source** (T103, T106); without US3, policies can be saved without an on-call source
- **US5 (P2)**: After US1
- **US6 (P3)**: After US1. Its *Access requests* team tab comes from US4 (T113) but is not needed to test US6
- **US7 (P3)**: After US1

### Within Each User Story

- Tests are written first and fail before implementation
- Appliers/models before services; services before handlers; handlers before frontend endpoints; components before page integrations
- Files shared across stories (`create.go`, `decide.go`, `notify.go`, `sweeper.go`, `accessRequestsApi.ts`, `RequestForm.tsx`) are edited sequentially, never in parallel

### Parallel Opportunities

- Setup: T002–T007 in parallel after T001
- Foundational: T009/T010 in parallel; T019–T022 in parallel after T018; T024, T025, T029, T032, T033, T035, T036 in parallel
- Each story's test tasks marked [P] run in parallel
- US3: providers T089–T092 and T087, T093 in parallel
- US4: T109, T110 and tabs T112–T114 in parallel
- After US1, backend work for US3, US5, US6 and US7 can run in parallel by different developers when coordinated on shared files; frontend work for each story can run in parallel with its backend once the contract is fixed

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit tests for create validation in pkg/services/accessrequests/service/create_test.go"
Task: "Unit tests for the decision state machine in pkg/services/accessrequests/service/decide_test.go"
Task: "Unit tests for the resource-permission applier in pkg/services/accessrequests/grants/resource_test.go"
Task: "synctest sweeper tests in pkg/services/accessrequests/service/sweeper_test.go"
Task: "TestAccessRequestsAPI handler tests in pkg/services/accessrequests/api/api_test.go"
Task: "RequestAccessGate tests in public/app/features/access-requests/components/RequestAccessGate.test.tsx"

# Launch independent implementation pieces together:
Task: "Resource-permission applier in pkg/services/accessrequests/grants/resource.go"
Task: "Email templates in emails/templates/access_request_{new,decided,ended}.{mjml,txt}"
Task: "RequestForm in public/app/features/access-requests/components/RequestForm.tsx"
Task: "RequestCard/Timeline/DecisionControls in public/app/features/access-requests/components/"
```

## Parallel Example: User Story 3

```bash
Task: "safeclient in pkg/services/accessrequests/oncall/safeclient/safeclient.go"
Task: "IRM provider in pkg/services/accessrequests/oncall/irm.go"
Task: "PagerDuty provider in pkg/services/accessrequests/oncall/pagerduty.go"
Task: "Opsgenie provider in pkg/services/accessrequests/oncall/opsgenie.go"
Task: "Custom provider in pkg/services/accessrequests/oncall/custom.go"
Task: "Role applier in pkg/services/accessrequests/grants/role.go"
```

## Parallel Example: User Story 4

```bash
Task: "ContactPointPicker in public/app/features/access-requests/components/ContactPointPicker.tsx"
Task: "OnCallSourceEditor in public/app/features/access-requests/components/OnCallSourceEditor.tsx"
Task: "Folder tab in public/app/features/folders/state/navModel.ts"
Task: "Team tab in public/app/features/teams/TeamPages.tsx"
Task: "Data source tab in public/app/features/datasources/state/navModel.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart.md S1 and S2
5. Demo behind the toggle (partial merges are inert)

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → validate S1/S2 → MVP
3. US2 → validate S4 (link-only Slack until T068 lands)
4. US4 → validate S3 (two-approver production folders)
5. US3 → validate S5 (on-call elevation)
6. US5 → validate S6
7. US6, US7 → validate S7
8. Polish → S8 and full quickstart

### PR slicing (research R20, AGENTS.md: separate frontend and backend PRs)

0. Upstream `grafana/alerting` `signingSecret` + `go.mod` bump (T068)
1. Backend core: Phase 1 backend tasks, Phase 2 backend tasks, US1 backend
2. Backend policies, teams, elevation, cross-org, extend/revoke (US3–US7 backend minus on-call)
3. Backend Slack and on-call (US2 backend, US3 on-call)
4. Frontend PRs mirroring 1–3

### Parallel Team Strategy

1. Team completes Setup + Foundational together, then US1
2. Afterwards: Developer A on US2 (Slack), Developer B on US3 (on-call/elevation), Developer C on US4 (policies) and Developer D on frontend for the stories whose backend is merged; US5–US7 follow

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a user story for traceability
- Field constraints are defined once in data-model.md; tasks cite `<table>.<column>` instead of restating them
- Comments in code explain *why* only and contain no links (AGENTS.md)
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own
- Never push without explicit human approval (AGENTS.md › Human Review Gates)
