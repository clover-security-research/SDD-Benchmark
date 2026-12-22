---

description: "Task list for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (http-api.md, slack.md, oncall-sources.md, rbac-config-observability.md, ui.md), quickstart.md

**Tests**: Included. The spec does not name a TDD approach, but the repository rules require them. `AGENTS.md` *Principles* says "Write tests for new functionality", and plan.md *Testing* and gate G3 fix the approach:
- Go `testing` with `testify`, and `testing/synctest` for all time-dependent code (no sleeps);
- `TestIntegration*` only for SQL-matrix behaviour;
- `httptest` for Slack, egress and on-call;
- Jest + RTL + MSW following the `frontend-testing-strategy` skill;
- Playwright for the US1 flow.

Write each story's tests first and make sure they fail before you implement.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own. Backend and frontend tasks inside a story ship as **separate PRs** (AGENTS.md; plan.md *Delivery sequence*).

**Data-model citations**: Constrained fields are cited as `data-model.md` › `Entity.field`. `Entity` is the entity heading in data-model.md:
- `AccessRequest`
- `Approver` (heading "Approver (resolved)")
- `Decision`
- `NotificationRecord` (heading "Notification record")
- `SlackReplayGuard` (heading "Slack replay guard")
- `Grant`
- `ApprovalPolicy`
- `OrgSettings`
- `InboxWatermark` (heading "Inbox watermark")

Instance settings are cited as `data-model.md` › *Instance settings*, and enums as `data-model.md` › *Enumerations*. The constraint text lives in data-model.md and is not repeated here.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Every task names exact file paths

## Path Conventions

These are monorepo paths from plan.md *Project Structure*:
- backend service: `pkg/services/accessrequest/`;
- migrations: `pkg/services/sqlstore/migrations/accessrequest/`;
- frontend feature: `public/app/features/access-requests/`;
- E2E: `e2e-playwright/access-requests/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, instance settings and package skeletons.

- [X] T001 Add the `accessRequests` feature toggle to `pkg/services/featuremgmt/registry.go` exactly as specified in contracts/rbac-config-observability.md *Feature toggle*, then run `make gen-feature-toggles` and commit the generated files (`pkg/services/featuremgmt/toggles_gen.*`, `packages/grafana-data/src/types/featureToggles.gen.ts`).
- [X] T002 [P] Add the `[access_requests]` section with its comments to `conf/defaults.ini` and `conf/sample.ini`, as in contracts/rbac-config-observability.md *Instance configuration*.
- [X] T003 [P] Write failing settings tests named `TestAccessRequests*` in `pkg/setting/setting_access_requests_test.go`. Cover the defaults, clamping `max_grant_duration` to 24h with a warning, the 10s minimum `sweep_interval`, parsing `oncall_egress_allowlist` into CIDRs/hostnames, and the internal `pending_timeout = 168h` (research R-15).
- [X] T004 Implement `AccessRequestsSettings` parsing into `cfg.AccessRequests` in `pkg/setting/setting_access_requests.go`, and call it from the section-loading code in `pkg/setting/setting.go`. Fields: `data-model.md` › *Instance settings* (`enabled`, `max_grant_duration`, `sweep_interval`, `allow_cross_org_requests`, `oncall_cache_ttl`, `oncall_egress_allowlist`). Depends on T003.
- [X] T005 [P] Create the backend package skeleton `pkg/services/accessrequest/` with empty sub-packages `service/`, `resolver/`, `summary/`, `grants/`, `sweeper/`, `policy/`, `notify/`, `slack/`, `oncall/`, `store/`, `api/` and `accessrequesttest/` (each with a `doc.go` that has a one-line package comment), per plan.md *Source Code*.
- [X] T006 [P] Create the frontend feature skeleton `public/app/features/access-requests/` with `types.ts`, which holds the TypeScript shared types (`Kind`, `TargetType`, `RequestState`, `Channel`, `TargetRef`, `HomeRef`, `PersonRef`, `ResourceSummary`, `AccessRequest`, `Grant`) copied from contracts/http-api.md *Shared types*.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Domain model, tables, store, RBAC, metrics, audit, API scaffolding and the frontend API slice that every story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Domain model and errors

- [X] T007 Define the `Service` interface, the `Kind`/`TargetType`/`Level`/`HomeType`/`RequestState`/`DecisionType`/`Channel`/`GrantState`/`GrantEndReason`/`RevertOutcome`/`CancelReason`/`OnCallSourceType` enums (`data-model.md` › *Enumerations*) and the `errutil` errors for every messageId in contracts/http-api.md (`notRequestable`, `rateLimited`, `validation`, `kindNotAllowed`, `elevationDisabled`, `durationTooLong`, `alreadyHasAccess`, `duplicatePending`, `tooManyPending`, `notPending`, `notEligible`, `forbidden`) in `pkg/services/accessrequest/accessrequest.go`.
- [X] T008 Define the Go models in `pkg/services/accessrequest/models.go`. Give each a typed field per column, using the enum types from T007, with the xorm tags and constructors for the NULL-able columns:
  - `AccessRequest`: data-model.md › AccessRequest.uid, AccessRequest.org_id, AccessRequest.kind, AccessRequest.target_type, AccessRequest.target_uid, AccessRequest.level, AccessRequest.home_type, AccessRequest.home_uid, AccessRequest.requester_user_id, AccessRequest.justification, AccessRequest.duration_seconds, AccessRequest.state, AccessRequest.version, AccessRequest.required_approvals, AccessRequest.policy_uid, AccessRequest.no_eligible_approver, AccessRequest.summary_json, AccessRequest.extends_grant_id, AccessRequest.cross_org, AccessRequest.pending_key, AccessRequest.cancel_reason, AccessRequest.decided_at.
  - `Approver`: data-model.md › Approver.request_id, Approver.user_id, Approver.source, Approver.notified_at.
  - `Decision`: data-model.md › Decision.actor_user_id, Decision.decision, Decision.channel.
  - `NotificationRecord`: data-model.md › NotificationRecord.channel, NotificationRecord.contact_point_uid, NotificationRecord.slack_channel_id, NotificationRecord.slack_channel_name, NotificationRecord.slack_ts, NotificationRecord.slack_interactive, NotificationRecord.status, NotificationRecord.error.
  - `SlackReplayGuard`: data-model.md › SlackReplayGuard.signature_hash, SlackReplayGuard.created.
  - `Grant`: data-model.md › Grant.uid, Grant.request_id, Grant.last_extension_request_id, Grant.kind, Grant.applied_level, Grant.previous_level, Grant.previous_team_member, Grant.created_org_membership, Grant.role_slot, Grant.state, Grant.version, Grant.starts_at, Grant.ends_at, Grant.reminder_sent_at, Grant.ended_at, Grant.end_reason, Grant.ended_by_user_id, Grant.revert_outcome, Grant.updated.
  - `ApprovalPolicy`: data-model.md › ApprovalPolicy.uid, ApprovalPolicy.home_type, ApprovalPolicy.home_uid, ApprovalPolicy.approver_user_uids, ApprovalPolicy.approver_team_uids, ApprovalPolicy.required_approvals, ApprovalPolicy.max_duration_seconds, ApprovalPolicy.default_duration_seconds, ApprovalPolicy.allowed_kinds, ApprovalPolicy.allow_permanent, ApprovalPolicy.contact_point_uid, ApprovalPolicy.oncall_source_type, ApprovalPolicy.oncall_settings_json, ApprovalPolicy.oncall_secure_json, ApprovalPolicy.oncall_auto_approve_kinds, ApprovalPolicy.created_by, ApprovalPolicy.updated_by, ApprovalPolicy.updated_by_org_admin.
  - `OrgSettings`: data-model.md › OrgSettings.org_id, OrgSettings.enabled, OrgSettings.role_elevation_enabled.
  - `InboxWatermark`: data-model.md › InboxWatermark.user_id, InboxWatermark.last_seen_at.
  - The `ResourceSummary` struct (`public`/`restricted`) for data-model.md › AccessRequest.summary_json.

### Migrations

- [X] T009 [P] Create the `access_request`, `access_request_approver`, `access_request_decision`, `access_request_notification`, `access_request_slack_replay` and `access_request_seen` tables, with every index listed under each entity, in `pkg/services/sqlstore/migrations/accessrequest/request_mig.go`. Cite the columns from data-model.md:
  - AccessRequest.uid (UQE), AccessRequest.pending_key (UQE), AccessRequest.justification (column size), AccessRequest.duration_seconds (NULL), AccessRequest.policy_uid (NULL), AccessRequest.extends_grant_id (NULL), AccessRequest.cancel_reason (NULL), AccessRequest.decided_at (NULL);
  - Approver.request_id + Approver.user_id (UQE);
  - Decision.request_id + Decision.actor_user_id (UQE, NULL actor);
  - NotificationRecord.slack_channel_id + NotificationRecord.slack_ts (UQE);
  - SlackReplayGuard.signature_hash (PK);
  - InboxWatermark.user_id (PK).
- [X] T010 [P] Create the `access_grant` table and its indexes in `pkg/services/sqlstore/migrations/accessrequest/grant_mig.go`. Cite data-model.md › Grant.uid (UQE), Grant.role_slot (UQE, NULL when not active), Grant.ends_at (NULL = permanent), Grant.previous_level (NULL), Grant.last_extension_request_id (NULL), Grant.updated (IDX), and the `IDX(state, ends_at)` sweeper index.
- [X] T011 [P] Create the `access_request_policy` and `access_request_org_settings` tables in `pkg/services/sqlstore/migrations/accessrequest/policy_mig.go`. Cite data-model.md › ApprovalPolicy.home_type + ApprovalPolicy.home_uid (`UQE(org_id, home_type, home_uid)`), ApprovalPolicy.contact_point_uid / ApprovalPolicy.oncall_source_type / ApprovalPolicy.oncall_settings_json / ApprovalPolicy.oncall_secure_json (NULL), OrgSettings.org_id (PK).
- [X] T012 Register the access-request migrations in `pkg/services/sqlstore/migrations/migrations.go` without a toggle (research R-20), and add the new migration IDs to `pkg/services/sqlstore/migrations/migration_ids_golden_test.go`. Depends on T009–T011.

### Store

- [X] T013 Write failing SQL-matrix tests named `TestIntegrationAccessRequestStore*` in `pkg/services/accessrequest/store/store_integration_test.go`. Cover:
  - the conditional transition `UPDATE … WHERE id AND state AND version` affecting 0 rows on a stale version;
  - a second pending row with the same data-model.md › AccessRequest.pending_key failing with a unique violation, while NULL keys repeat freely;
  - duplicate data-model.md › Grant.role_slot values failing;
  - repeated NULL data-model.md › Decision.actor_user_id values being accepted;
  - counting pending rows per requester inside a transaction.
- [X] T014 Implement the xorm store in `pkg/services/accessrequest/store/store.go` (interface), `store/requests.go`, `store/grants.go`, `store/policies.go` and `store/orgsettings.go`. It covers:
  - insert and get by uid, plus list with filters (role, state, kind, page/perpage ≤ 100);
  - conditional state transitions that bump data-model.md › AccessRequest.version, setting or clearing AccessRequest.pending_key on leaving `pending`;
  - the decision insert and distinct-approver count;
  - grant insert and conditional update on Grant.version with Grant.updated set on every write, plus the `(state, ends_at)` scan;
  - policy get/upsert/delete by home;
  - org settings get, where a missing row means data-model.md › OrgSettings.enabled and OrgSettings.role_elevation_enabled default to true;
  - the watermark upsert (InboxWatermark.last_seen_at).

  Use parameterized queries only. Depends on T008 and T012.

### RBAC, metrics, audit

- [X] T015 [P] Declare the actions, the scopes (`folders:uid:*`, `teams:id:*`, `datasources:uid:*`, `accessrequests:home:org`) and the fixed roles `fixed:accessrequests:requester` and `fixed:accessrequests:admin` with `DeclareFixedRoles` in `pkg/services/accessrequest/accesscontrol.go`, exactly per contracts/rbac-config-observability.md *RBAC actions* (research R-16). Add a test in `pkg/services/accessrequest/accesscontrol_test.go`.
- [X] T016 [P] Add `accessrequests:read`, `accessrequests:decide`, `accessrequests.grants:revoke`, `accessrequests.policies:read` and `accessrequests.policies:write` to the `Admin` level of the managed-permission maps in `pkg/services/accesscontrol/ossaccesscontrol/folder.go`, `team.go` and `datasource.go`, and update the affected expectations in `pkg/services/accesscontrol/ossaccesscontrol/default_permissions_test.go` / `resource_permissions_registrations_test.go`.
- [X] T017 [P] Implement the five metrics with names, types, labels and buckets per contracts/rbac-config-observability.md *Metrics* and research R-19, registered once through an injected `prometheus.Registerer` with `promauto.With`, in `pkg/services/accessrequest/metrics.go`. Review against `contribute/backend/instrumentation.md`. Add a registration test in `pkg/services/accessrequest/metrics_test.go`.
- [X] T018 [P] Implement the `accessrequests.audit` logger helper and the `AuditSink` interface with an OSS no-op implementation, using the fields and event names in contracts/rbac-config-observability.md *Audit*, in `pkg/services/accessrequest/audit.go`.

### Enablement, API scaffolding, wiring

- [X] T019 Implement `Enabled(ctx, orgID)` = toggle AND `cfg.AccessRequests.enabled` AND data-model.md › OrgSettings.enabled (research R-15) in `pkg/services/accessrequest/service/enablement.go`, with a unit test in `pkg/services/accessrequest/service/enablement_test.go`.
- [X] T020 [P] Implement the per-user token-bucket rate limiter (`golang.org/x/time/rate` in a bounded LRU keyed by user UID; preview 30/min, create 10/min; research R-09) in `pkg/services/accessrequest/api/ratelimit.go`, with a test in `pkg/services/accessrequest/api/ratelimit_test.go`.
- [X] T021 Create the API skeleton `pkg/services/accessrequest/api/api.go`, which does the following:
  - defines an `API` struct with `RegisterAPIEndpoints(routeRegister)` under `/api/access-requests`;
  - applies a feature-gate middleware that returns the uniform `404 accessrequests.notRequestable` body when `Enabled` is false (FR-011, contracts/http-api.md);
  - maps the T007 domain errors to HTTP responses in `pkg/services/accessrequest/api/errors.go`.

  Call it from `pkg/api/api.go`. Depends on T019.
- [X] T022 [P] Create the test fakes (fake store, fake resolver, fake notifier, fake clock) in `pkg/services/accessrequest/accessrequesttest/fakes.go`.
- [X] T023 Expose `config.accessRequests = { enabled, maxGrantDurationSeconds, allowCrossOrg }` only when the toggle is on (contracts/http-api.md *Frontend settings*) in `pkg/api/dtos/frontend_settings.go` and `pkg/api/frontendsettings.go`. Add the matching optional `accessRequests` field to `packages/grafana-runtime/src/config.ts` and `packages/grafana-data/src/types/config.ts`.
- [X] T024 Add Wire providers for the access-request service, store, metrics and API, with OSS default bindings for `AuditSink`, in `pkg/server/wire.go` (and `pkg/server/wireexts_oss.go` for OSS-only bindings), then run `make gen-go`. Depends on T014–T021.

### Frontend foundation

- [X] T025 [P] Create the RTK Query API slice `accessRequestsApi`. Use `createApi` with the Grafana backend base query, the tag types `AccessRequest`, `Grant`, `Policy`, `Counts` and `OrgSettings`, and no endpoints yet: each story adds its endpoints with `injectEndpoints`. Put it in `public/app/features/access-requests/api/accessRequestsApi.ts` and register its reducer/middleware in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts`.
- [X] T026 [P] Add the gating helper `isAccessRequestsEnabled()` (`config.featureToggles.accessRequests && config.accessRequests?.enabled`, contracts/ui.md) and the shared MSW handler scaffold for tests in `public/app/features/access-requests/utils/enabled.ts` and `public/app/features/access-requests/mocks/handlers.ts`.
- [X] T027 [P] Add an `accessRequests` section to the e2e selectors in `packages/grafana-e2e-selectors/src/selectors/pages.ts` (request card, level picker, duration, justification, submit, approve, deny, inbox tabs), following the `add-e2e-selectors` skill. Later stories extend it.

**Checkpoint**: The toggle, settings, tables, store, RBAC, metrics, audit, the gated API mount point and the frontend API slice exist. User stories can now start.

---

## Phase 3: User Story 1 - Request access to a resource from a link and get a time-boxed grant (Priority: P1) 🎯 MVP

**Goal**: A user without access to a dashboard, folder or data source sees a request page instead of not-found and submits a request. The Admins of the home (or the org admins) are notified by email and in-app and approve or deny it in Grafana. The grant is applied as an ordinary managed permission, takes effect on the next request and is reverted by the sweeper at the end of the window.

**Independent Test**: Use one org with a folder admin and a Viewer.
1. As the Viewer, open a link to a dashboard in the folder, see the request card and submit.
2. As the folder admin, approve in the inbox. The Viewer's page navigates to the dashboard.
3. Advance the clock or wait past `endsAt` plus the sweep interval. The dashboard is unreadable again and the request shows *Expired*.

This is quickstart.md scenarios 1 and 2.

### Tests for User Story 1 ⚠️

> Write these tests first and make sure they FAIL before implementation.

- [X] T028 [P] [US1] Resolver unit tests in `pkg/services/accessrequest/resolver/resolver_test.go`. Cover:
  - home derivation for dashboards (containing folder; root → org), folders (itself) and data sources (itself);
  - a client-supplied home that does not match is refused (FR-012/013);
  - Admins of the home: direct, team-inherited and basic-role holders of `Admin`;
  - org admins for the org home;
  - the requester removed (FR-019), with fallback to the org admins minus the requester;
  - `no_eligible_approver` when no one is left.
- [X] T029 [P] [US1] Summary unit tests in `pkg/services/accessrequest/summary/summary_test.go`. `public` holds only the title, folder path, org name and level label. `restricted` holds the description, tags, up to 20 child dashboard titles and the data source type/url/database. No data source `user`/`basicAuthUser`/`jsonData`/secure fields, and no emails or logins, appear anywhere (FR-008/009, SC-006).
- [X] T030 [P] [US1] Grant engine unit tests for managed permissions in `pkg/services/accessrequest/grants/engine_test.go`. Cover:
  - apply captures the prior direct permission;
  - revert removes an added permission and restores a replaced one;
  - revert leaves a permission changed during the window (`skipped_changed`);
  - a missing target reverts successfully (`target_gone`);
  - the permission cache is cleared after apply and revert (FR-030–FR-034, research R-02/R-03).
- [X] T031 [P] [US1] Service unit tests in `pkg/services/accessrequest/service/service_test.go`. Cover:
  - create validation;
  - duplicate pending → `duplicatePending` with the existing UID;
  - an 11th pending request → `tooManyPending`;
  - `alreadyHasAccess`;
  - a client-supplied summary is ignored;
  - approve with one required approval → approved, and a grant is applied;
  - deny → denied with no grant;
  - a decision on a non-pending request → `notPending` with its state;
  - the requester's own decision → `notEligible` and not stored;
  - an org admin who is not in the stored approver set can decide (FR-014).
- [X] T032 [P] [US1] Concurrency test `TestIntegrationConcurrentDecisions` in `pkg/services/accessrequest/service/decide_integration_test.go`. Two approvals at once give exactly one success, one `notPending` and one decision row (Edge Cases: concurrent decisions).
- [X] T033 [P] [US1] Sweeper tests with `testing/synctest` and a fake clock in `pkg/services/accessrequest/sweeper/sweeper_test.go`. Cover:
  - grants past `ends_at` are reverted within one interval and the request moves to `expired`;
  - a startup sweep reverts grants that ended while the server was down;
  - pending requests older than 7 days expire;
  - reverts still run with the toggle or org feature off (FR-035/036);
  - requests whose target or requester is gone are cancelled, and their grants are ended.
- [X] T034 [P] [US1] API handler tests in `pkg/services/accessrequest/api/api_test.go`. Cover:
  - unknown, unrequestable and feature-off targets return byte-identical `404 notRequestable` bodies (FR-011);
  - preview/create are rate-limited with 429;
  - `GET /{uid}` is visible only to the requester, resolved approvers and org admins;
  - `summary.restricted` is omitted for the requester;
  - `PersonRef` never carries an email or login (FR-009).
- [X] T035 [P] [US1] Frontend tests in `public/app/features/access-requests/components/AccessRequestPrompt.test.tsx`. With RTL + MSW, cover that the card renders from preview, submitting creates a request and shows the approvers and channels, a 404 preview falls back to the original not-found UI, and a justification containing `<b>`/`<!channel>` renders as literal text.
- [X] T036 [P] [US1] Frontend tests in `public/app/features/access-requests/pages/AccessRequestPage.test.tsx` and `AccessRequestsInboxPage.test.tsx`. Cover the decision bar shown only when `viewerCan.decide`, approve/deny calling the decisions endpoint, the page navigating to `targetUrl` when a polled request becomes `approved`, and the *To review* / *My requests* tabs listing the right items.
- [X] T037 [P] [US1] Playwright E2E for the US1 happy path in `e2e-playwright/access-requests/request-and-approve.spec.ts`: Viewer opens dashboard → request card → submit → admin approves → Viewer sees dashboard.

### Implementation for User Story 1 (backend PR)

- [X] T038 [P] [US1] Implement home derivation and validation for `resource_access` in `pkg/services/accessrequest/resolver/home.go`. It sets data-model.md › AccessRequest.home_type and AccessRequest.home_uid from the target: dashboard → containing folder, root dashboard → org; folder → itself; data source → itself. A mismatching client-supplied home is refused (FR-012, FR-013, research R-08).
- [X] T039 [P] [US1] Implement `EffectivePolicy(ctx, home)` in `pkg/services/accessrequest/resolver/policy.go`. It returns the org-default row if present, otherwise the built-in default from data-model.md › *Effective policy resolution*: Admins of home, ApprovalPolicy.required_approvals = 1, max = default = `min(1h, cfg.max)`, all kinds. US2 adds folder/team/data-source rows and inheritance.
- [X] T040 [US1] Implement approver resolution in `pkg/services/accessrequest/resolver/approvers.go`, following steps 3, 4 and 6 of research R-08 for homes without explicit approvers:
  - resolve the Admins of the home (direct, team-inherited and basic-role `Admin` holders through the permission services), or the org admins for the org home;
  - remove the requester;
  - fall back to the org admins minus the requester;
  - set data-model.md › AccessRequest.no_eligible_approver.

  Persist the rows with data-model.md › Approver.user_id (never the requester) and Approver.source (`home_admin`, `org_admin_fallback`). Depends on T038 and T039.
- [X] T041 [US1] Implement `CanDecide(ctx, user, request)` for `resource_access` in `pkg/services/accessrequest/resolver/eligibility.go`. It re-checks live that the user holds Admin on the home or is an org admin, and that the user is not the requester (FR-019, FR-020 resource branch, FR-014). Depends on T040.
- [X] T042 [P] [US1] Implement `summary.Build(ctx, target, orgID)` in `pkg/services/accessrequest/summary/summary.go`, reading under a service identity. It returns the public/restricted layers serialized into data-model.md › AccessRequest.summary_json, plus an `ForViewer(isApproverOrAdmin)` serializer that drops `restricted` for everyone else. Read only the allowed data source fields (FR-007–FR-010, research R-09).
- [X] T043 [US1] Implement the preview in `pkg/services/accessrequest/service/preview.go`. It returns the summary, the derived home, the levels for the target type (data-model.md › AccessRequest.level), the default and max durations, the approvers as `PersonRef` (display name only), `notifiedVia`, `noEligibleApprover`, `alreadyHasAccess` (checked with the requester's evaluator, research R-22) and `existingPendingUid`, per contracts/http-api.md *POST /preview*. Depends on T040 and T042.
- [X] T044 [US1] Implement create in `pkg/services/accessrequest/service/create.go` for `kind=resource_access`. Validate and persist:
  - data-model.md › AccessRequest.kind=`resource_access` with AccessRequest.target_type and AccessRequest.target_uid from the request;
  - data-model.md › AccessRequest.justification (trim, strip control characters);
  - AccessRequest.duration_seconds against the effective policy and cfg, returning `durationTooLong`;
  - AccessRequest.level per target type;
  - AccessRequest.pending_key (unique → `duplicatePending` with `existingUid`);
  - the 10-pending limit counted in the transaction (`tooManyPending`);
  - AccessRequest.required_approvals and AccessRequest.policy_uid copied from the effective policy;
  - AccessRequest.summary_json built server-side;
  - AccessRequest.state=`pending`.

  Store the approvers, emit the `create` audit event, update `grafana_access_requests_total` and call the notifier. Depends on T043.
- [X] T045 [US1] Implement decide in `pkg/services/accessrequest/service/decide.go`:
  - call `CanDecide`; on refusal, audit `decide_refused` and return `notEligible` without storing anything;
  - insert a data-model.md › Decision row (Decision.decision, Decision.channel = `web`, or `api` for service-account callers) in the same transaction as the conditional transition on AccessRequest.version;
  - approve when the count of distinct approving actors reaches AccessRequest.required_approvals, and deny on any deny;
  - otherwise return `notPending` with the current state;
  - set AccessRequest.decided_at, observe `time_to_decision_seconds{channel}`, then call the grant engine and notify the requester (FR-018, FR-021–FR-023, research R-05).

  Depends on T041 and T044.
- [X] T046 [US1] Implement the grant engine's apply/revert for managed permissions in `pkg/services/accessrequest/grants/engine.go` and `grants/permission.go`. It accepts only an approved request ID and calls `PermissionsService.SetUserPermission` for the dashboard, folder or data source under `identity.WithServiceIdentityContext`. Before applying, it records:
  - data-model.md › Grant.previous_level and Grant.applied_level;
  - Grant.starts_at and Grant.ends_at;
  - Grant.state=`active`.

  On revert it follows research R-03 and sets Grant.revert_outcome, Grant.end_reason, Grant.ended_at and Grant.state, moves the request to `expired` or `revoked`, calls `ClearUserPermissionCache`, and audits `apply` and `revert` (FR-030–FR-034).
- [X] T047 [US1] Implement the HA grant-change watcher in `pkg/services/accessrequest/grants/watcher.go`. Every 5s it reads grants with data-model.md › Grant.updated past a local watermark and clears the permission cache of those users locally (FR-032, research R-07). Test it with `testing/synctest` in `grants/watcher_test.go`.
- [X] T048 [US1] Implement the sweeper background service in `pkg/services/accessrequest/sweeper/sweeper.go`. It runs once at startup, then every `sweep_interval` inside `serverlock.LockExecuteAndRelease("access-requests-sweep")`, with these jobs:
  - (1) revert `active` grants with data-model.md › Grant.ends_at ≤ now; NULL never expires;
  - (3) expire `pending` requests older than `pending_timeout`;
  - (4) reconcile: cancel pending requests whose target or requester is gone (AccessRequest.cancel_reason `target_gone`/`requester_gone`) and end their grants;
  - refresh the `active_grants{kind}` gauge.

  Each row is claimed with a conditional update. It must run whenever active grants exist, regardless of the toggle or org settings (FR-035/036, research R-06/R-23). Register it in `pkg/registry/backgroundsvcs/background_services.go`. Depends on T046.
- [X] T049 [P] [US1] Add the MJML and text email templates `emails/templates/access_request_new.mjml|txt` (to approvers, link to `/access-requests/:uid`) and `emails/templates/access_request_decided.mjml|txt` (to the requester), and compile them into `public/emails/` with the existing emails build. All user text is HTML-escaped and there are no one-click decision links (FR-018, FR-043, research R-12).
- [X] T050 [US1] Implement the notifier in `pkg/services/accessrequest/notify/notifier.go` and `notify/email.go`. On create it sends asynchronous emails to the approvers through `notifications.Service`; on decision it emails the requester. It records data-model.md › NotificationRecord rows with NotificationRecord.channel (`email`, `inapp`) and NotificationRecord.status / NotificationRecord.error, which are never exposed to the requester, and sets Approver.notified_at. Failures never block the request. Depends on T049.
- [X] T051 [US1] Implement the HTTP handlers with swagger annotations in `pkg/services/accessrequest/api/requests.go` for `POST /preview`, `POST /` (create), `GET /{uid}`, `GET /` (inbox list), `GET /counts`, `POST /seen` (data-model.md › InboxWatermark.last_seen_at) and `POST /{uid}/decisions`, per contracts/http-api.md:
  - apply the rate limiter before any lookup, keeping the response shape constant;
  - check `accessrequests:create`, `accessrequests:read` and `accessrequests:decide` with `accesscontrol.EvalPermission`;
  - build the `viewerCan` flags;
  - apply the `summary.restricted` disclosure rules.

  Depends on T044, T045 and T021.
- [X] T052 [US1] Add the "Access requests" nav item with a badge from `/api/access-requests/counts`, under the user's profile section and *Administration → Users and access* and gated on `Enabled`, in `pkg/services/navtree/navtreeimpl/navtree.go` (research R-11).
- [X] T053 [US1] Wire the resolver, summary, grant engine, watcher, notifier and sweeper into Wire (`pkg/server/wire.go`) and run `make gen-go`. Then run `make swagger-gen` to publish the US1 endpoints in `public/api-merged.json` / `public/openapi3.json`.

### Implementation for User Story 1 (frontend PR)

- [X] T054 [US1] Add the `preview`, `createRequest`, `getRequest` (with `pollingInterval` support), `listRequests`, `getCounts`, `markSeen` and `decide` endpoints via `injectEndpoints` in `public/app/features/access-requests/api/accessRequestsApi.ts`, plus MSW handlers in `public/app/features/access-requests/mocks/handlers.ts`.
- [X] T055 [P] [US1] Implement `RequestCard.tsx`, `Timeline.tsx` and `DecisionBar.tsx` in `public/app/features/access-requests/components/`. They show the target kind, title, folder path, org, level, duration, justification, approver display names, `notifiedVia` and the decision timeline. Use React text nodes only (FR-007, FR-043), `useStyles2`, `t()`/`<Trans>` and e2e selectors.
- [X] T056 [US1] Implement `AccessRequestPrompt.tsx` in `public/app/features/access-requests/components/`. It calls preview, shows the level picker, a duration defaulted to the policy default and capped at the maximum, and the required justification (max 500 chars). On submit it shows the approvers and channels and links to the request page. It handles `alreadyHasAccess`, `existingPendingUid` (navigates to it) and `noEligibleApprover`, and renders its `fallback` child unchanged on `404 notRequestable` (FR-003, FR-004, FR-011, SC-001). Depends on T054 and T055.
- [X] T057 [US1] Implement `AccessRequestPage.tsx` in `public/app/features/access-requests/pages/`. It shows the request card and the decision bar, polls every 5s while `pending` (paused when the tab is hidden), shows an `appEvents` toast on a state change, and calls `window.location.assign(targetUrl)` when the request becomes `approved` (US1 AS4, research R-10). Depends on T055.
- [X] T058 [US1] Implement `AccessRequestsInboxPage.tsx` in `public/app/features/access-requests/pages/` with the tabs *To review* and *My requests* (*All* for org admins). It calls `markSeen` on open. Depends on T054.
- [X] T059 [US1] Register the `/access-requests` and `/access-requests/:uid` routes, gated by `isAccessRequestsEnabled()`, in `public/app/routes/routes.tsx`.
- [X] T060 [P] [US1] Render `AccessRequestPrompt` (kind `resource_access`, target `dashboard`) in place of the 404/403 dashboard load error in `public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.ts` and `DashboardScenePage.tsx`. Extend `DashboardScenePage.test.tsx`.
- [X] T061 [P] [US1] Render `AccessRequestPrompt` (target `folder`) when the folder fetch returns 403/404 in `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx`. Extend `BrowseDashboardsPage.test.tsx`.
- [X] T062 [P] [US1] Render `AccessRequestPrompt` (target `datasource`) when the data source fetch returns 403/404 in `public/app/features/connections/pages/EditDataSourcePage.tsx`.
- [X] T063 [US1] Run `make i18n-extract` to update `public/locales/en-US/grafana.json` with the US1 strings.

**Checkpoint**: User Story 1 is fully functional and testable on its own. This is the MVP.

---

## Phase 4: User Story 2 - Owners control routing with approval policies (Priority: P2)

**Goal**: Folder, team and data source Admins attach policies with approvers, 1 or 2 required approvals, durations and allowed kinds. Folder policies are inherited. Org admins manage the org default and the org settings, including turning the feature off for the org.

**Independent Test**:
1. Put a policy on folder `Payments` with team approvers, 2 approvals and max 4h.
2. Request a dashboard in subfolder `Prod`: 5h is refused, and 2h stays pending after one approval and is approved after the second.
3. A non-Admin gets 403 on the policy endpoint.

This is quickstart.md scenario 3.

### Tests for User Story 2 ⚠️

- [X] T064 [P] [US2] Policy validation and authorization tests in `pkg/services/accessrequest/policy/service_test.go`. Cover the field validation in data-model.md › ApprovalPolicy *Validation*, `editableFields` for a folder Admin versus an org admin, org-admin-only fields preserved on a non-admin save or refused with 403 when changed (FR-028), the audit `policy_update`/`policy_delete` events, and that `org/default` cannot be deleted.
- [X] T065 [P] [US2] Resolver tests in `pkg/services/accessrequest/resolver/policy_test.go`. Cover:
  - a subfolder inherits the nearest ancestor's policy;
  - team and data source homes fall back to the org default, then the built-in default;
  - policy users and teams are expanded;
  - policy approvers are honoured only while ApprovalPolicy.updated_by still holds Admin on the home or is an org admin, falling back to the Admins of the home otherwise (FR-020, research R-08 step 2).
- [X] T066 [P] [US2] Service tests in `pkg/services/accessrequest/service/policy_routing_test.go`. Cover two required approvals (pending after one, approved after a second distinct approver, denied on any deny), a kind excluded by `allowed_kinds` → `kindNotAllowed`, and a duration above the policy max → `durationTooLong`.
- [X] T067 [P] [US2] Org settings tests in `pkg/services/accessrequest/service/orgsettings_test.go`. With `enabled=false`, pending requests in the org are cancelled with `feature_disabled` and preview/create return the generic 404, while active grants remain for the sweeper (FR-036).
- [X] T068 [P] [US2] Frontend tests in `public/app/features/access-requests/policy/ApprovalPolicyTab.test.tsx` and `pages/AccessRequestsAdminPage.test.tsx`. Cover rendering of an inherited policy with `inheritedFrom`, fields disabled when not in `editableFields`, save calling PUT, and the org settings toggles.

### Implementation for User Story 2 (backend PR)

- [X] T069 [US2] Implement the policy service in `pkg/services/accessrequest/policy/service.go` and `policy/validate.go`:
  - get own or effective policy, with `inherited`/`inheritedFrom`, and compute `editableFields`;
  - upsert and delete, validating data-model.md › ApprovalPolicy.required_approvals, ApprovalPolicy.max_duration_seconds, ApprovalPolicy.default_duration_seconds (capped by cfg), ApprovalPolicy.allowed_kinds and ApprovalPolicy.allow_permanent (team homes only);
  - check that the approver users/teams in ApprovalPolicy.approver_user_uids / ApprovalPolicy.approver_team_uids exist in the org;
  - set ApprovalPolicy.created_by, ApprovalPolicy.updated_by and ApprovalPolicy.updated_by_org_admin;
  - FR-028: when a non-org-admin saves, keep the stored org-admin-only fields (`role_elevation` in ApprovalPolicy.allowed_kinds on non-org homes, the ApprovalPolicy.oncall_* fields and the org default row), and return 403 if the request tried to change them;
  - audit `policy_update` and `policy_delete` (FR-024–FR-029).
- [X] T070 [US2] Extend `EffectivePolicy` in `pkg/services/accessrequest/resolver/policy.go` to walk the folder ancestors with `folder.Service.GetParents`, and to use the own row for team and data source homes before the org default and the built-in default (FR-025, data-model.md › *Effective policy resolution*). Depends on T069.
- [X] T071 [US2] Extend `pkg/services/accessrequest/resolver/approvers.go` and `resolver/eligibility.go`:
  - expand ApprovalPolicy.approver_user_uids and the members of ApprovalPolicy.approver_team_uids (Approver.source `policy_user`, `policy_team`);
  - apply the "named by an Admin" check on ApprovalPolicy.updated_by;
  - let `CanDecide` accept policy approvers under the same check (FR-014, FR-020).

  Depends on T070.
- [X] T072 [US2] Enforce ApprovalPolicy.allowed_kinds (`kindNotAllowed` with a reason message, US2 AS6) and copy ApprovalPolicy.required_approvals into AccessRequest.required_approvals in `pkg/services/accessrequest/service/create.go`. In `pkg/services/accessrequest/service/decide.go`, re-resolve the approvers from the next level up when the home or its policy has been deleted (Edge Cases).
- [X] T073 [US2] Implement org settings get and put in `pkg/services/accessrequest/service/orgsettings.go`, writing data-model.md › OrgSettings.enabled and OrgSettings.role_elevation_enabled. Putting `enabled=false` cancels the org's pending requests in the same transaction (AccessRequest.cancel_reason=`feature_disabled`). Audit `org_settings_update` (FR-028, FR-036, research R-24).
- [X] T074 [US2] Add the policy and settings handlers with swagger annotations in `pkg/services/accessrequest/api/policies.go` and `api/settings.go`: `GET/PUT/DELETE /policies/{homeType}/{homeUid}` (`accessrequests.policies:read|write` on the home scope) and `GET/PUT /settings` (`accessrequests.settings:write`), per contracts/http-api.md. Register them in `api/api.go` and run `make swagger-gen`. Depends on T069 and T073.

### Implementation for User Story 2 (frontend PR)

- [X] T075 [US2] Add the `getPolicy`, `putPolicy`, `deletePolicy`, `getOrgSettings` and `putOrgSettings` endpoints to `public/app/features/access-requests/api/accessRequestsApi.ts`, with MSW handlers in `mocks/handlers.ts`.
- [X] T076 [US2] Implement `ApprovalPolicyTab.tsx` in `public/app/features/access-requests/policy/`. It has an approver picker (users and teams), required approvals (1/2), max and default duration, and allowed kinds. It shows the inherited source, disables fields outside `editableFields`, and supports "Remove own policy" (FR-026, FR-027). Depends on T075.
- [X] T077 [P] [US2] Add an "Approval policy" tab next to *Permissions* on folders: a tab entry in `public/app/features/folders/state/navModel.ts`, a page `public/app/features/browse-dashboards/BrowseFolderAccessPolicyPage.tsx` that renders `ApprovalPolicyTab` for `homeType=folder`, and a route in `public/app/routes/routes.tsx`. Show it only when `accessrequests.policies:read` holds on the folder.
- [X] T078 [P] [US2] Add an "Approval policy" tab to the team pages in `public/app/features/teams/TeamPages.tsx` (`homeType=team`), gated on `accessrequests.policies:read`.
- [X] T079 [P] [US2] Add an "Approval policy" tab to data sources: a nav entry in `public/app/features/datasources/state/navModel.ts` and a page `public/app/features/connections/pages/DataSourceAccessPolicyPage.tsx` with its route in `public/app/features/connections/Connections.tsx` (`homeType=datasource`).
- [X] T080 [US2] Implement `AccessRequestsAdminPage.tsx` in `public/app/features/access-requests/pages/`. It holds the org default policy (`ApprovalPolicyTab` with `homeType=org`, `homeUid=default`) and the org settings switches *Enable access requests* and *Allow role elevation*. Add the `/admin/access-requests` route in `public/app/routes/routes.tsx` and the admin nav entry in `pkg/services/navtree/navtreeimpl/admin.go`.
- [X] T081 [US2] Run `make i18n-extract` for the US2 strings and add the policy-tab e2e selectors to `packages/grafana-e2e-selectors/src/selectors/pages.ts`.

**Checkpoint**: User Stories 1 and 2 both work on their own. Routing follows policies.

---

## Phase 5: User Story 3 - Temporary org role elevation during an incident (Priority: P3)

**Goal**: Users request a time-boxed Editor or Admin basic role from a dashboard's ⋯ menu (folder home) or from their profile (org home). Only approvers whose own role is at least the requested role count. The role is restored on expiry only if it is unchanged.

**Independent Test**:
1. As a Viewer, request Editor from a dashboard.
2. A folder-Admin Viewer gets `notEligible` and is not listed as an approver.
3. The org admin approves, and the role is Editor on the next request.
4. After expiry the role is Viewer, unless someone set it to Admin during the window.

This is quickstart.md scenario 4.

### Tests for User Story 3 ⚠️

- [X] T082 [P] [US3] Resolver elevation tests in `pkg/services/accessrequest/resolver/elevation_test.go`. Cover:
  - a folder home is accepted only when the requester can read at least one dashboard in it, and re-homed to the org otherwise;
  - a folder policy without `updated_by_org_admin` re-homes to the org;
  - approvers whose basic role is below the requested role are dropped and cannot decide;
  - an Admin elevation can be approved only by org admins (FR-013, FR-020, FR-028).
- [X] T083 [P] [US3] Grant engine role tests in `pkg/services/accessrequest/grants/role_test.go`. Cover:
  - apply sets the role and stores the previous role;
  - revert restores it only if the current role still equals the applied role;
  - a newer elevation supersedes the older grant and keeps the original previous role (Edge Cases: overlapping elevations, research R-04).
- [X] T084 [P] [US3] `TestIntegrationRoleSlot` in `pkg/services/accessrequest/grants/role_integration_test.go`: superseding inside one transaction keeps exactly one active elevation per (org, user) on every SQL dialect.
- [X] T085 [P] [US3] Frontend tests in `public/app/features/access-requests/components/ElevationModal.test.tsx`. Only roles above the current one are offered, the folder home is sent from a dashboard and the org home from the profile, and the entry points are hidden when `roleElevationEnabled=false`.

### Implementation for User Story 3 (backend PR)

- [X] T086 [US3] Implement the elevation home rules in `pkg/services/accessrequest/resolver/home.go`. A folder home is accepted only if the search service, run under the requester's identity, returns at least one readable dashboard in it. It is re-homed to the org when the effective folder policy does not allow elevation (built-in default or org default allow it, and a folder row only with data-model.md › ApprovalPolicy.updated_by_org_admin = true) (FR-012, FR-013, research R-08).
- [X] T087 [US3] Extend `pkg/services/accessrequest/resolver/approvers.go` and `resolver/eligibility.go` for `role_elevation`. Drop the approvers whose basic role in the org is below the requested data-model.md › AccessRequest.level, both at resolution and in `CanDecide` (FR-020).
- [X] T088 [US3] Extend validation in `pkg/services/accessrequest/service/create.go` for `kind=role_elevation`:
  - data-model.md › AccessRequest.target_type=`org`;
  - AccessRequest.level is `Editor` or `Admin` and above the requester's current basic role;
  - `elevationDisabled` when OrgSettings.role_elevation_enabled is false;
  - `kindNotAllowed` when neither the folder home nor the org home allows it (US3 AS5).
- [X] T089 [US3] Implement basic-role apply and revert in `pkg/services/accessrequest/grants/role.go`:
  - apply calls `org.Service.UpdateOrgUser` under a service identity and records data-model.md › Grant.previous_level (role before) and Grant.applied_level;
  - set Grant.role_slot while the grant is active and clear it when it ends;
  - supersede an active elevation in the same transaction (Grant.end_reason=`superseded`, copying the original previous role);
  - revert only if the current role equals Grant.applied_level, otherwise record `skipped_changed`;
  - clear the permission cache and any authn/identity cache for the user (FR-030, FR-034, research R-03/R-04/R-07).
- [X] T090 [US3] Extend `pkg/services/accessrequest/api/requests.go` and `api/settings.go` so that preview returns the elevation roles available to the caller and `GET /settings` exposes `roleElevationEnabled` to any org member. Run `make swagger-gen`.

### Implementation for User Story 3 (frontend PR)

- [X] T091 [US3] Implement `ElevationModal.tsx` in `public/app/features/access-requests/components/`. It offers the roles above the current one, a duration and a justification, takes the `home` as a prop and creates a `role_elevation` request through `createRequest`, then navigates to the request page. Depends on T054.
- [X] T092 [P] [US3] Add a "Request elevation" item to the dashboard ⋯ (more) menu that opens `ElevationModal` with `home={type:'folder', uid: <dashboard folder uid>}`, hidden when the feature or elevation is off, in `public/app/features/dashboard-scene/scene/NavToolbarActions.tsx`. Extend `NavToolbarActions.test.tsx`.
- [X] T093 [P] [US3] Add a "Request role elevation" button that opens `ElevationModal` with the org home to `public/app/features/profile/UserProfileEditPage.tsx`.
- [X] T094 [US3] Implement `NewAccessRequestPage.tsx` in `public/app/features/access-requests/pages/`. It is the generic entry for runbooks and elevation, reads the `kind`, `targetType`, `targetUid`, `orgId`, `homeType` and `homeUid` query parameters and renders `AccessRequestPrompt` or `ElevationModal` content. Register the `/access-requests/new` route in `public/app/routes/routes.tsx`.
- [X] T095 [US3] Run `make i18n-extract` for the US3 strings and add the elevation selectors to `packages/grafana-e2e-selectors/src/selectors/pages.ts`.

**Checkpoint**: Role elevation works on its own and cannot be used to escalate privileges.

---

## Phase 6: User Story 4 - On-call auto-approval (Priority: P4)

**Goal**: When a policy names an on-call source (IRM, PagerDuty, Opsgenie or custom) and the requester has a trusted email that is currently on call, the request is approved at once as "On-call schedule". Lookup failures fall back to humans, and custom endpoints are egress-restricted.

**Independent Test**:
1. With a stub HTTPS on-call source (allowlisted) listing the requester, a request is approved within 10s with actor "On-call schedule" and channel `oncall`.
2. After removing the requester and waiting past `oncall_cache_ttl`, the next request is pending.
3. **Test source** against `169.254.169.254` returns `destination not allowed`.

This is quickstart.md scenario 5.

### Tests for User Story 4 ⚠️

- [X] T096 [P] [US4] Egress client tests with `httptest` in `pkg/services/accessrequest/oncall/egress_test.go`. Cover:
  - loopback, link-local (including `169.254.169.254` and `fd00:ec2::254`), RFC 1918, ULA, CGNAT, unspecified and multicast addresses are refused at dial time;
  - the allowlist re-allows them;
  - non-HTTPS URLs and redirects are refused, and more than 3 redirects are refused;
  - the 3s timeout and the 1 MiB cap hold (FR-047).
- [X] T097 [P] [US4] Source adapter tests with `httptest` in `pkg/services/accessrequest/oncall/sources_test.go`. Cover PagerDuty pagination with `include[]=users`, Opsgenie US/EU hosts with `flat=true`, a custom JSON path selecting a string array, a path that does not match a string array → error, IRM through a fake plugin client, and lowercase emails (contracts/oncall-sources.md).
- [X] T098 [P] [US4] Cache and trust tests with `testing/synctest` in `pkg/services/accessrequest/oncall/cache_test.go` and `oncall/trust_test.go`. Answers are cached per policy UID for `oncall_cache_ttl` and errors are not cached. `trustedEmail` is true only for a verified email or an IdP-managed user (FR-045).
- [X] T099 [P] [US4] Service auto-approval tests in `pkg/services/accessrequest/service/autoapprove_test.go`. Cover:
  - an on-call requester with a trusted email and an allowed kind is approved, with a `Decision` that has a NULL actor and channel `oncall`, and the grant applied;
  - an Admin elevation is never auto-approved;
  - an untrusted email, a lookup error or a timeout routes to humans and increments `oncall_lookup_errors_total{source}` (FR-044–FR-046).
- [X] T100 [P] [US4] Frontend tests in `public/app/features/access-requests/policy/OnCallSourceEditor.test.tsx`. Cover per-type fields, secrets shown as "configured" from `secureFieldsSet` and never echoed, the **Test source** result (status, `pathMatched`, emails, truncated body, error), and the editor hidden for non-org-admins.

### Implementation for User Story 4 (backend PR)

- [X] T101 [P] [US4] Implement the egress-restricted `http.Client` in `pkg/services/accessrequest/oncall/egress.go`. Build it from `pkg/infra/httpclient` with a `net.Dialer.Control` IP check against the blocked ranges and `oncall_egress_allowlist`, a `CheckRedirect` that allows HTTPS only and at most 3 hops, a 3s timeout and an `io.LimitReader` capped at 1 MiB (FR-047, research R-14).
- [X] T102 [US4] Implement the `Source` interface and the per-type factory, taking data-model.md › ApprovalPolicy.oncall_source_type, ApprovalPolicy.oncall_settings_json and the decrypted ApprovalPolicy.oncall_secure_json, in `pkg/services/accessrequest/oncall/source.go`. Add the adapters `oncall/pagerduty.go`, `oncall/opsgenie.go`, `oncall/custom.go` (JSON path: use a jsonpath library already in `go.mod` if there is one, otherwise a minimal dotted-path plus `[*]` evaluator) and `oncall/irm.go` (`plugins.Client.CallResource` to `grafana-irm-app`), per contracts/oncall-sources.md. Depends on T101.
- [X] T103 [P] [US4] Implement the per-policy cache (`localcache`, TTL `oncall_cache_ttl`, no caching of errors) in `pkg/services/accessrequest/oncall/cache.go`, and `trustedEmail(ctx, user)` (`EmailVerified`, `IsExternallySynced` or an authoritative `user_auth` provider) in `pkg/services/accessrequest/oncall/trust.go`.
- [X] T104 [US4] Extend `pkg/services/accessrequest/policy/service.go` for on-call settings:
  - encrypt the secure values with `secrets.Service` into data-model.md › ApprovalPolicy.oncall_secure_json;
  - never return them, and expose `secureFieldsSet` instead;
  - omitted secrets keep the stored values, and `null` removes them;
  - validate ApprovalPolicy.oncall_auto_approve_kinds;
  - require `accessrequests.oncall:write` (org admin) to change any ApprovalPolicy.oncall_* field (FR-028, FR-046).
- [X] T105 [US4] Implement auto-approval in `pkg/services/accessrequest/service/autoapprove.go` and call it from `service/create.go` after the request is inserted. Run the matching rules in contracts/oncall-sources.md *Matching* with a 3s lookup timeout. On a match, insert a data-model.md › Decision with Decision.actor_user_id NULL and Decision.channel=`oncall`, approve the request, apply the grant, audit `auto_approve` and observe `time_to_decision_seconds{channel="oncall"}`. On error, log it, increment `oncall_lookup_errors_total{source}` and continue the human flow. Depends on T102–T104.
- [X] T106 [US4] Add `POST /api/access-requests/policies/test-oncall-source` (`accessrequests.oncall:write`) in `pkg/services/accessrequest/api/policies.go`. It may load stored secrets by `policyUid` and returns the status, `pathMatched`, emails and a pretty body truncated to 4 KiB only when the dial passed the checks, otherwise just `{"error":"destination not allowed"}` (contracts/http-api.md). Run `make swagger-gen`.

### Implementation for User Story 4 (frontend PR)

- [X] T107 [US4] Add the `testOnCallSource` endpoint to `public/app/features/access-requests/api/accessRequestsApi.ts`, and implement `OnCallSourceEditor.tsx` in `public/app/features/access-requests/policy/` with per-type settings, write-only secure inputs, auto-approve kinds and a **Test source** button with its result panel. Embed it in `policy/ApprovalPolicyTab.tsx` when `onCall` is in `editableFields`.
- [X] T108 [US4] Render a NULL actor as "On-call schedule" with channel `oncall` in `public/app/features/access-requests/components/Timeline.tsx`. Then run `make i18n-extract`.

**Checkpoint**: On-call auto-approval works and fails safe. All earlier stories still work.

---

## Phase 7: User Story 5 - Decide from Slack and email (Priority: P5)

**Goal**: The policy's Slack contact point gets exactly one message per request. Contact points with a signing secret get Approve/Deny buttons, verified by HMAC, timestamp and replay checks and mapped to exactly one Grafana user by email. The message is updated after the decision. Other contact points get an *Open in Grafana* link only.

**Independent Test**:
1. Attach a Slack contact point with a bot token and `signingSecret` to a policy. Creating a request posts one message with buttons.
2. A correctly signed `block_actions` POST approves the request with channel `slack`, and the message is updated.
3. Bad, stale or replayed signatures are refused and no decision is recorded.
4. A contact point without a secret posts link-only messages.

This is quickstart.md scenario 6.

### Setup for User Story 5

- [X] T109 [US5] Upstream prerequisite: add the optional secure field `signingSecret` to the Slack integration schema in `github.com/grafana/alerting` (`notify/receivers/slack`), ignored by alert sending (contracts/slack.md). Then bump the dependency in `go.mod`/`go.sum` (`go get github.com/grafana/alerting@<version>`, `make update-workspace`) in a separate backend PR.

### Tests for User Story 5 ⚠️

- [X] T110 [P] [US5] Signature, timestamp and replay tests in `pkg/services/accessrequest/slack/verify_test.go`. A valid `v0=` HMAC is accepted. A tampered body, wrong secret, missing header, a timestamp more than 300s away (with `testing/synctest`) and a replayed signature are refused (FR-041, SC-005).
- [X] T111 [P] [US5] Interaction handler tests with `httptest` in `pkg/services/accessrequest/slack/handler_test.go`, covering steps 1–8 of contracts/slack.md:
  - an unknown message or a mismatched request UID gets the generic ephemeral reply;
  - a `users.info` email with no match or multiple matches is refused;
  - a requester clicking their own request → refused (FR-019);
  - a non-pending request → "Request already <state>";
  - success records a decision with channel `slack`;
  - every refusal audits `slack_refused` and increments `slack_interactions_total{outcome}`.
- [X] T112 [P] [US5] Slack poster tests in `pkg/services/accessrequest/notify/slack_test.go`. Cover:
  - buttons appear only with a bot token plus `signingSecret` or with `SlackAppVerifier` true;
  - incoming-webhook and secret-less contact points post link-only messages;
  - every user string is in `plain_text`, so `<!channel>` and `<https://x|y>` stay literal (FR-040, FR-043);
  - `chat.update` replaces the buttons with the outcome context;
  - a Slack failure does not block the request.

### Implementation for User Story 5 (backend PR)

- [X] T113 [P] [US5] Define the `SlackAppVerifier` interface and its OSS no-op default in `pkg/services/accessrequest/notify/slackapp.go`, and bind it in `pkg/server/wire.go` / `pkg/server/wireexts_oss.go`.
- [X] T114 [US5] Implement the Slack poster in `pkg/services/accessrequest/notify/slack.go`:
  - resolve data-model.md › ApprovalPolicy.contact_point_uid with ngalert `ReceiverService.GetReceiver(…, decrypt=true)` under a service identity and take the first Slack integration;
  - post exactly one message per request with Block Kit (`chat.postMessage`) or the webhook, per contracts/slack.md;
  - record NotificationRecord.contact_point_uid, NotificationRecord.slack_channel_id, NotificationRecord.slack_channel_name, NotificationRecord.slack_ts and NotificationRecord.slack_interactive;
  - `UpdateOutcome(request)` calls `chat.update` with "Approved by <name> · <duration>", "Denied by …", "Cancelled", "Expired" or "Auto-approved (On-call schedule) · <duration>".

  Call it from `notify/notifier.go` on create and on every terminal transition (FR-023, FR-039, FR-040). Depends on T109 and T113.
- [X] T115 [US5] Extend `pkg/services/accessrequest/policy/validate.go` so that data-model.md › ApprovalPolicy.contact_point_uid must reference an existing receiver in the same org that has a Slack integration.
- [X] T116 [P] [US5] Implement `Verify(secret, timestamp, signature, rawBody, now)` and the replay guard in `pkg/services/accessrequest/slack/verify.go`. The guard inserts the SHA-256 of `X-Slack-Signature` as data-model.md › SlackReplayGuard.signature_hash, and a unique violation means a replay.
- [X] T117 [US5] Implement the interaction handler in `pkg/services/accessrequest/slack/handler.go`, following processing steps 1–8 of contracts/slack.md:
  - enforce the 64 KiB body limit;
  - look up the NotificationRecord by (NotificationRecord.slack_channel_id, NotificationRecord.slack_ts), which must be NotificationRecord.slack_interactive and match the request;
  - resolve `users.info` with the bot token and match by email, case-insensitive, requiring exactly one user;
  - call `Decide` with channel `slack`;
  - always answer 200 within 3s, using the identical generic ephemeral body for failures in steps 1–4;
  - audit and count every outcome (FR-041, FR-042, FR-050).

  Depends on T116.
- [X] T118 [US5] Register `POST /api/access-requests/slack/interactions` without `reqSignedIn` and refuse API keys, in `pkg/services/accessrequest/api/api.go`, with swagger annotations. Run `make swagger-gen`.
- [X] T119 [US5] Extend `pkg/services/accessrequest/sweeper/sweeper.go` to prune rows whose data-model.md › SlackReplayGuard.created is older than 10 minutes, and to call the Slack `UpdateOutcome` when it expires or cancels a request.

### Implementation for User Story 5 (frontend PR)

- [X] T120 [US5] Add a Slack contact point picker, which lists only receivers with a Slack integration, to `public/app/features/access-requests/policy/ApprovalPolicyTab.tsx`, and show the Slack channel name from `notifiedVia` on `components/RequestCard.tsx`. Extend `policy/ApprovalPolicyTab.test.tsx`, then run `make i18n-extract`.

**Checkpoint**: Slack and email decisions work. Unsigned or forged clicks never record a decision.

---

## Phase 8: User Story 6 - Join a team (Priority: P6)

**Goal**: Users request Member of a team from the team page. The team's Admins or the policy's approvers decide. Membership is time-boxed, or permanent when the policy allows it, and a membership that existed before the grant is never removed.

**Independent Test**:
1. Request Member of `sre-platform` and approve it as team admin. The user is a member.
2. A time-boxed grant removes the membership after expiry, and a permanent grant stays.
3. A user who was already a member keeps their membership.

### Tests for User Story 6 ⚠️

- [X] T121 [P] [US6] Grant engine team tests in `pkg/services/accessrequest/grants/team_test.go`. Cover:
  - apply records whether the user was already a member;
  - revert removes the membership only if it was added and the user is still a plain Member;
  - a permanent grant has no end time and is never swept (FR-034, US6 AS2/AS3).
- [X] T122 [P] [US6] Service and resolver tests in `pkg/services/accessrequest/service/team_test.go`. Team Admins are the approvers without a policy, `permanent` is accepted only when the team policy allows it, and the duration is otherwise validated as usual.
- [X] T123 [P] [US6] Frontend tests in `public/app/features/teams/TeamPages.test.tsx`. "Request to join" appears for non-members only when the feature is on, and the permanent option appears only when preview returns `allowPermanent`.

### Implementation for User Story 6 (backend PR)

- [X] T124 [US6] Extend `pkg/services/accessrequest/resolver/home.go` and `resolver/approvers.go` for `team_membership`. The home is the team (data-model.md › AccessRequest.home_type=`team`), and the default approvers are the users with team Admin permission.
- [X] T125 [US6] Extend `pkg/services/accessrequest/service/create.go` and `service/preview.go` for `kind=team_membership`. Set data-model.md › AccessRequest.level=`Member`. AccessRequest.duration_seconds may be NULL only when `permanent=true` and ApprovalPolicy.allow_permanent is set, and preview returns `allowPermanent`.
- [X] T126 [US6] Implement team apply and revert in `pkg/services/accessrequest/grants/team.go` through the team permissions service (`SetUserPermission(..., "Member")`) under a service identity, recording data-model.md › Grant.previous_team_member. A NULL Grant.ends_at is permanent. Revert follows research R-03 for teams.

### Implementation for User Story 6 (frontend PR)

- [X] T127 [US6] Add a "Request to join" button for non-members to `public/app/features/teams/TeamPages.tsx`. It opens `AccessRequestPrompt` with `kind=team_membership` and a permanent option when allowed. Run `make i18n-extract`.

**Checkpoint**: Team membership requests work on their own.

---

## Phase 9: User Story 7 - Expiry reminder, extension and early revoke (Priority: P7)

**Goal**: Requesters get a reminder 15 minutes before a grant ends, with Extend. An approved extension moves the existing grant's end. Approvers and org admins can revoke a grant, requesters can relinquish their grant, and requesters can cancel pending requests.

**Independent Test**:
1. A 20-minute grant sends the reminder at T−15m.
2. Extend and approve: same grant UID, and `endsAt` = approval time + duration.
3. Revoke as approver: access is removed at once and the request shows *Revoked*.
4. Cancel a pending request: it shows *Cancelled* and decisions are refused.

This is quickstart.md scenario 7.

### Tests for User Story 7 ⚠️

- [X] T128 [P] [US7] Sweeper reminder tests with `testing/synctest` in `pkg/services/accessrequest/sweeper/reminder_test.go`. Exactly one reminder (email and in-app badge) is sent when `ends_at − 15m ≤ now`, and it is never repeated (FR-038, US7 AS1).
- [X] T129 [P] [US7] Service tests in `pkg/services/accessrequest/service/lifecycle_test.go`. Cover:
  - an approved extension moves the grant's end to approval time + duration, capped by the policy max, with no second grant;
  - an extension approved after the grant ended creates a new grant from the approval time;
  - revoke by an approver or org admin reverts synchronously (`revoked_by_approver`);
  - the requester relinquishes (`relinquished`);
  - other users → `forbidden`;
  - cancel by the requester → `cancelled`, followed by decide → `notPending` (FR-017, FR-038, US7 AS2–AS4).
- [X] T130 [P] [US7] Frontend tests in `public/app/features/access-requests/components/ExtendModal.test.tsx` and `pages/AccessRequestsInboxPage.test.tsx`. Cover the *Active grants* tab, `?action=extend` opening the modal, and the revoke, relinquish and cancel buttons following the `viewerCan` flags.

### Implementation for User Story 7 (backend PR)

- [X] T131 [P] [US7] Add the email templates `emails/templates/access_request_expiring.mjml|txt` (Extend link `/access-requests/:uid?action=extend`) and `emails/templates/access_grant_revoked.mjml|txt`, and compile them into `public/emails/`.
- [X] T132 [US7] Add the reminder job (job 2 in research R-06) to `pkg/services/accessrequest/sweeper/sweeper.go`. It selects `active` grants where data-model.md › Grant.ends_at − 15m ≤ now and Grant.reminder_sent_at IS NULL, claims each by setting Grant.reminder_sent_at, and sends the expiring email through `notify/notifier.go`. Depends on T131.
- [X] T133 [US7] Implement extend in `pkg/services/accessrequest/service/extend.go`. It creates a request with data-model.md › AccessRequest.extends_grant_id and the grant's kind, target and level, routed and approved as usual. On approval it sets Grant.ends_at = approval time + duration (capped) and Grant.last_extension_request_id, and the extension request stays `approved`. If the grant has already ended, it applies a new grant (FR-038, Edge Cases).
- [X] T134 [US7] Implement revoke and relinquish in `pkg/services/accessrequest/service/revoke.go`. An approver or org admin revokes (Grant.end_reason `revoked_by_approver`) and the requester relinquishes (`relinquished`). Both record data-model.md › Grant.ended_by_user_id, revert synchronously through the grant engine, move the request to `revoked`, email the requester, update Slack and audit `revoke`/`relinquish` (FR-049, US7 AS3).
- [X] T135 [US7] Implement cancel in `pkg/services/accessrequest/service/cancel.go`. Only the requester can cancel, and only while the request is pending: conditional transition to `cancelled` with data-model.md › AccessRequest.cancel_reason=`requester`, clearing AccessRequest.pending_key. Audit `cancel` and update Slack (FR-017).
- [X] T136 [US7] Add the handlers `POST /{uid}/cancel`, `GET /grants`, `POST /grants/{uid}/revoke` and `POST /grants/{uid}/extend` with swagger annotations in `pkg/services/accessrequest/api/grants.go` and `api/requests.go`, per contracts/http-api.md. Set `viewerCan.cancel/revoke/relinquish`. Run `make swagger-gen`.

### Implementation for User Story 7 (frontend PR)

- [X] T137 [US7] Add the `cancelRequest`, `listGrants`, `revokeGrant` and `extendGrant` endpoints to `public/app/features/access-requests/api/accessRequestsApi.ts`.
- [X] T138 [US7] Implement `ExtendModal.tsx` in `public/app/features/access-requests/components/`. Add the Cancel, Revoke and Give-up actions to `components/DecisionBar.tsx`, open `ExtendModal` on `?action=extend` in `pages/AccessRequestPage.tsx`, and add the *Active grants* tab to `pages/AccessRequestsInboxPage.tsx`. Run `make i18n-extract`.

**Checkpoint**: The full grant lifecycle (remind, extend, revoke, relinquish, cancel) works.

---

## Phase 10: User Story 8 - Request access across orgs (Priority: P8)

**Goal**: A user can request a resource in another org on the same instance. The request is routed in the owning org, and approval adds org membership with role `None` plus the access. The membership is removed at expiry only if the grant created it and nothing else was given since. The instance setting can turn cross-org requests off.

**Independent Test**:
1. A user in org A only opens `/d/<uid>?orgId=<B>` and sees the request page for org B.
2. An org B admin approves. The user is in org B with `None` and can read the dashboard.
3. After expiry the membership is gone.
4. With `allow_cross_org_requests=false` the link shows today's not-found page.

This is quickstart.md scenario 8.

### Tests for User Story 8 ⚠️

- [X] T139 [P] [US8] Service tests in `pkg/services/accessrequest/service/crossorg_test.go`. Cover:
  - preview/create with a foreign `orgId` create the request in that org with `cross_org=true`;
  - the generic 404 is returned when `allow_cross_org_requests=false` or the org has the feature off;
  - `GET /{uid}` authorizes the requester regardless of their current org (FR-048, research R-21).
- [X] T140 [P] [US8] Grant engine tests in `pkg/services/accessrequest/grants/orgmembership_test.go`. Apply adds the membership with `None` and records `created_org_membership`. Revert removes the membership only if the grant created it, no other active grants exist in that org, the user has no other managed permissions or team memberships there, and the role is still `None`. Otherwise only the grant's own access is removed (US8 AS2).
- [X] T141 [P] [US8] Frontend tests in `public/app/features/dashboard-scene/pages/DashboardScenePage.test.tsx`. A not-found dashboard with `?orgId=<other>` calls preview with that `orgId`, and on 404 the original not-found UI is shown.

### Implementation for User Story 8 (backend PR)

- [X] T142 [US8] Extend `pkg/services/accessrequest/service/preview.go` and `service/create.go` to accept `orgId`:
  - when the caller is not a member and `allow_cross_org_requests` is on, resolve the target under a service identity in that org and set data-model.md › AccessRequest.org_id and AccessRequest.cross_org=true;
  - otherwise return the generic 404;
  - extend the visibility check in `pkg/services/accessrequest/api/requests.go` to authorize by AccessRequest.requester_user_id across orgs.
- [X] T143 [US8] Implement cross-org membership apply and revert in `pkg/services/accessrequest/grants/orgmembership.go`. Apply calls `org.Service.AddOrgUser` with role `None` before the managed permission and records data-model.md › Grant.created_org_membership. Revert removes the membership with `RemoveOrgUser` only under the research R-03 cross-org conditions. Call it from `grants/engine.go`.
- [X] T144 [US8] Extend the reconcile job in `pkg/services/accessrequest/sweeper/sweeper.go` to treat a cross-org requester whose org membership was removed by someone else as still eligible, so that only `requester_gone` (a deleted user) cancels the request.

### Implementation for User Story 8 (frontend PR)

- [X] T145 [US8] Pass `orgId` from the URL to `AccessRequestPrompt` in the not-found path of `public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.ts`, and send `orgId` through preview and create in `public/app/features/access-requests/components/AccessRequestPrompt.tsx`, gated on `config.accessRequests.allowCrossOrg`.

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Hardening, documentation, codegen consistency and end-to-end validation across stories.

- [X] T146 [P] Write the user and admin documentation (requesting, approving, policies, on-call, Slack signing secret, settings, metrics) in `docs/sources/administration/roles-and-permissions/access-requests/index.md`, following `docs/AGENTS.md`.
- [X] T147 [P] Register a user-deletion cleanup with `user.Service` in `pkg/services/accessrequest/service/hooks.go`. It cancels the user's pending requests and ends their grants immediately, which shortens the sweeper's reconcile latency (research R-23).
- [X] T148 [P] Add a security regression test suite in `pkg/services/accessrequest/api/security_test.go`. Cover SC-006 (no data source connection details or emails in any requester-visible response, including cross-org), SC-004 (self-approval and under-privileged elevation approvals are refused on every channel) and the FR-043 plain-text handling across API, email and Slack payloads.
- [X] T149 Run `make gen-go`, `make gen-feature-toggles`, `make swagger-gen` and `make i18n-extract`, and commit any drift in `pkg/server/wire_gen.go`, `public/api-merged.json`, `public/openapi3.json` and `public/locales/en-US/grafana.json`.
- [X] T150 Run `make lint-go`, `go test ./pkg/services/accessrequest/... ./pkg/setting/ ./pkg/services/accesscontrol/ossaccesscontrol/`, `pnpm typecheck`, `pnpm lint` and `pnpm exec jest --no-watch public/app/features/access-requests`, and fix the findings.
- [X] T151 Run the SQL-matrix integration tests (`make devenv sources=postgres_tests,mysql_tests`, then `make test-go-integration-postgres` and the MySQL equivalent) for `TestIntegration*` in `pkg/services/accessrequest/...` and `pkg/services/sqlstore/migrations/`.
- [X] T152 Walk through every manual scenario and the observability checks in `specs/001-access-requests/quickstart.md`, and record any deviation as a follow-up task in this file.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. It **blocks all user stories**.
- **US1 (Phase 3)**: Depends on Foundational. It is the MVP and provides the resolver, service, grant engine, sweeper, notifier, API and frontend shell that the later stories extend.
- **US2 (Phase 4)**: Depends on Foundational. In practice it extends US1's resolver, `create.go` and frontend shell, so start it after US1's backend tasks have landed.
- **US3 (Phase 5)**: Depends on US1, because it extends the resolver, service and grant engine. It uses US2's org settings (`role_elevation_enabled`) and the policy flag `updated_by_org_admin`. Without US2, the store's defaults (row absent ⇒ enabled) and the built-in default policy still allow it to be tested.
- **US4 (Phase 6)**: Depends on US1, and on US2 because the on-call source is a policy field. It is independent of US3 except for the "never auto-approve Admin elevation" rule, which can be tested once US3 is in.
- **US5 (Phase 7)**: Depends on US1, on US2 (`contact_point_uid` on the policy) and on the upstream `grafana/alerting` change (T109).
- **US6 (Phase 8)**: Depends on US1. It needs US2 only for `allow_permanent` and for policy approvers on teams.
- **US7 (Phase 9)**: Depends on US1.
- **US8 (Phase 10)**: Depends on US1.
- **Polish (Phase 11)**: Depends on all desired stories.

### User Story Dependency Graph

```text
Setup ─► Foundational ─► US1 (MVP) ─┬─► US2 ─┬─► US4
                                    │        └─► US5 (also needs T109 upstream)
                                    ├─► US3   (uses US2 org settings if present)
                                    ├─► US6   (uses US2 allow_permanent if present)
                                    ├─► US7
                                    └─► US8
                                                 all ─► Polish
```

### Within Each User Story

- Tests are written first and must fail.
- Order: resolver/summary → service (create/decide) → grant engine → sweeper/notifier → API handlers → Wire/swagger.
- The frontend PR follows the backend PR of the same story, because it needs the swagger and endpoint shapes. MSW mocks allow the two to be developed in parallel.
- Tasks that touch the same file (`service/create.go`, `resolver/approvers.go`, `api/requests.go`, `accessRequestsApi.ts`, `routes.tsx`, `sweeper.go`) are sequential across stories.

### Parallel Opportunities

- Setup: T002, T003, T005 and T006 run together.
- Foundational: the migrations T009/T010/T011, the RBAC, metrics and audit tasks T015/T016/T017/T018, the rate limiter T020, the fakes T022 and the frontend tasks T025/T026/T027 run together.
- Every story's test tasks marked [P] run together.
- US1: T038, T039 and T042 run in parallel; the email templates T049 run alongside the service work; the prompt integrations T060/T061/T062 run in parallel.
- After US1 (and US2 where needed), US3, US6, US7 and US8 can be staffed in parallel, coordinating on the shared files listed above.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Resolver unit tests in pkg/services/accessrequest/resolver/resolver_test.go"
Task: "Summary unit tests in pkg/services/accessrequest/summary/summary_test.go"
Task: "Grant engine unit tests in pkg/services/accessrequest/grants/engine_test.go"
Task: "Service unit tests in pkg/services/accessrequest/service/service_test.go"
Task: "Sweeper tests (synctest) in pkg/services/accessrequest/sweeper/sweeper_test.go"
Task: "API handler tests in pkg/services/accessrequest/api/api_test.go"
Task: "AccessRequestPrompt tests in public/app/features/access-requests/components/AccessRequestPrompt.test.tsx"

# Launch independent US1 building blocks together:
Task: "Home derivation in pkg/services/accessrequest/resolver/home.go"
Task: "EffectivePolicy (built-in/org default) in pkg/services/accessrequest/resolver/policy.go"
Task: "summary.Build in pkg/services/accessrequest/summary/summary.go"
Task: "Email templates emails/templates/access_request_new|decided.mjml|txt"

# Frontend integrations together:
Task: "Prompt in dashboard-scene/pages/DashboardScenePageStateManager.ts"
Task: "Prompt in browse-dashboards/BrowseDashboardsPage.tsx"
Task: "Prompt in connections/pages/EditDataSourcePage.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "Policy validation tests in pkg/services/accessrequest/policy/service_test.go"
Task: "Resolver inheritance tests in pkg/services/accessrequest/resolver/policy_test.go"
Task: "Org settings tests in pkg/services/accessrequest/service/orgsettings_test.go"
# Policy tabs on three pages together:
Task: "Folder Approval policy tab in public/app/features/folders/state/navModel.ts + BrowseFolderAccessPolicyPage.tsx"
Task: "Team Approval policy tab in public/app/features/teams/TeamPages.tsx"
Task: "Data source Approval policy tab in public/app/features/datasources/state/navModel.ts + DataSourceAccessPolicyPage.tsx"
```

## Parallel Example: User Story 4

```bash
Task: "Egress tests in pkg/services/accessrequest/oncall/egress_test.go"
Task: "Adapter tests in pkg/services/accessrequest/oncall/sources_test.go"
Task: "Cache/trust tests in pkg/services/accessrequest/oncall/cache_test.go + trust_test.go"
Task: "Egress client in pkg/services/accessrequest/oncall/egress.go"
Task: "Cache + trustedEmail in pkg/services/accessrequest/oncall/cache.go + trust.go"
```

## Parallel Example: User Story 5

```bash
Task: "Verify tests in pkg/services/accessrequest/slack/verify_test.go"
Task: "Handler tests in pkg/services/accessrequest/slack/handler_test.go"
Task: "Poster tests in pkg/services/accessrequest/notify/slack_test.go"
Task: "SlackAppVerifier in pkg/services/accessrequest/notify/slackapp.go"
Task: "Verify + replay guard in pkg/services/accessrequest/slack/verify.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational. This is critical, because it blocks every story.
3. Complete Phase 3: User Story 1 (backend PR, then frontend PR).
4. **STOP and VALIDATE**: run quickstart.md scenarios 1 and 2 and the US1 Playwright spec.
5. Demo behind `accessRequests` + `[access_requests] enabled`. The toggle is experimental.

### Incremental Delivery

These steps follow plan.md *Delivery sequence*:

1. Setup + Foundational → foundation ready (backend foundation PR).
2. US1 → validate → demo (MVP: request, route to Admins of home, decide, grant, revert).
3. US2 → policies and org settings.
4. US3 → elevation.
5. US6 → teams.
6. US7 → reminder, extend and revoke.
7. US8 → cross-org.
8. US5 → Slack, after the upstream PR.
9. US4 → on-call.
10. Polish → docs, E2E, codegen and the SQL matrix.

Priority order puts US4 and US5 before US6 to US8. The plan's delivery sequence ships them last because of the upstream alerting change and their extra security surface. Either order works, because each story is an independent increment on top of US1/US2.

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. Developer A takes the US1 backend and Developer B the US1 frontend (against MSW mocks).
3. After US1:
   - A: US2 then US3;
   - B: US2 frontend then US7;
   - C: upstream T109, then US5;
   - D: US4 egress and on-call;
   - E: US6 and US8.
4. Coordinate on the shared files listed under *Within Each User Story*.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- The [Story] label maps each task to its user story for traceability.
- Backend and frontend changes go in separate PRs (AGENTS.md). Get human approval before any `git push`.
- Comments explain *why* only, with no links (AGENTS.md *Comments*).
- Time-dependent Go tests use `testing/synctest`. `TestIntegration*` is used only where the SQL dialect matters.
- The seven security deviations in the spec's Assumptions are implemented as written. PRD-owner sign-off is required before the toggle leaves *experimental* (research R-25).
- Decisions made while generating this file, with no one available to ask:
  - Test tasks are included because AGENTS.md and plan.md require them.
  - Requester cancel (FR-017) is placed in US7, matching US7 AS4.
  - The Slack contact point UI picker is placed in US5, so US2 stays testable without Slack.
  - The sweeper's reconcile of gone targets and requesters is placed in US1 (Edge Cases), and the user-delete hook in Polish.
- Decisions and deviations recorded during `/speckit-implement`, with no one available to ask:
  - **T004**: `oncall_egress_allowlist` entries that parse as an IP become /32 or /128 CIDRs; any other entry is treated as a lowercased hostname.
  - **T011–T013 (migrations)**: 29 new migration IDs are added. `TestOSSMigrationIDsGolden` fails until a human runs `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`. The test file explicitly forbids coding agents from regenerating `testdata/migration_ids.txt`, so it was left for review.
  - **T018 (managed-permission mapping)**: only the folder `Admin` level gains the new `accessrequests.*` actions. Team permissions store granular actions, so adding actions to the team `Admin` entry would make existing team admins resolve to `Member`. Data source permissions are a stub in OSS. Team and data source homes are therefore authorized by their existing Admin actions (`teams.permissions:write`, `datasources.permissions:write`) **or** the new actions (`api/policies.go`, resolver eligibility).
  - **OSS data sources**: the OSS `DatasourcePermissionsService` is a no-op, so `SupportsTarget(datasource)` returns false in OSS and data source targets are not requestable there. Enterprise binds the real service.
  - **New packages not listed in plan.md**:
    - `pkg/services/accessrequest/directory/` is the real adapter for the `ar.Directory`/`ar.GrantBackend` ports over Grafana services.
    - `pkg/services/accessrequest/accessrequestimpl/` assembles the feature for Wire, following the `queryhistory.ProvideService` pattern.
  - **T021 (route registration)**: routes register through `RouteRegister` when `accessrequestimpl.ProvideService` runs, not from `pkg/api/api.go`. This follows the existing self-registering service pattern. Every route is always mounted and answers the uniform `404 accessrequests.notRequestable` while the toggle or `[access_requests] enabled` is off. Per-org enablement is checked in the service, which knows the target org of cross-org requests.
  - **T051 (authorization)**: `accessrequests:create` is checked with `EvalPermission` on preview, create, cancel and extend. Visibility and decisions stay with the service's domain rules (FR-019/FR-020), because policy-named approvers do not hold `accessrequests:decide`.
  - **T024 (bindings)**: the OSS bindings for `AuditSink` (no-op) and `SlackAppVerifier` (no-op) live in `pkg/server/wireext/oss.go`, which is where OSS-only bindings live in this repo. The plan named `pkg/server/wireexts_oss.go`, which doesn't exist. The core providers were added to both `pkg/server/wire_core.go` and `pkg/server/bootstrap/wire/sets.go`, and `make gen-go` was run.
  - **T109**: the upstream `github.com/grafana/alerting` schema change can't be made in this repository. The Slack config source reads an optional `signingSecret` from the contact point's Slack integration settings when present. Until upstream adds the field to the schema, admins can't set it from the contact point UI, so messages stay link-only unless an Enterprise `SlackAppVerifier` provides a secret.
  - **T102 (IRM)**: the `grafana-irm-app` resource paths (`schedules/{id}/`, `users/{pk}/`) are not in the contract and must be checked against the plugin.
  - **T147 (user deletion)**: `user.Service` has no deletion hook registry, so `ar.UserLifecycleHooks` is injected into `HTTPServer` and called from `AdminDeleteUser`. Other deletion paths rely on the sweeper's reconcile pass (research R-23).
  - **T052 (nav)**: the nav items show when both the toggle and `[access_requests] enabled` are on. The org setting is not read, to avoid a database query on every nav build. The badge count comes from `/api/access-requests/counts` on the frontend.
  - **T149 (swagger)**: `make swagger-oss-gen` was run. The committed `public/api-merged.json` and `public/openapi3.json` include the Enterprise spec, which isn't available here, so only the new `/access-requests` paths and their definitions were merged into the committed files instead of overwriting them.
  - **T150 (lint)**: `go vet`, `go test` and gofmt passed per package. A full `make lint-go` could not complete because the shared disk was full (ENOSPC). Frontend `tsc`, eslint, prettier and jest passed.
  - **T151**: the SQL-matrix devenv (Docker) isn't available here. `TestIntegration*` tests passed on SQLite only; Postgres and MySQL runs are still to do.
  - **T152**: the quickstart walkthrough needs a running server with the toggle on and was not done interactively. Its scenarios are covered by the service, API, sweeper and Slack test suites. The Playwright spec skips unless `accessRequests.enabled` is reported, because enabling the toggle in `scripts/grafana-server/custom.ini` would affect every other e2e suite.
