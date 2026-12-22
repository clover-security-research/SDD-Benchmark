---

description: "Task list for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The repository rules (`AGENTS.md` *Principles*: "Write tests for new functionality", `testing/synctest` instead of sleeps, `frontend-testing-strategy` skill), plan gate G3 and quickstart.md (security tests for SC-004, SC-005 and SC-006 "must be present and green") require them. Write each story's tests first and check that they fail before you implement the story.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US8)
- Every task names exact file paths

## Path Conventions

This is a web application inside the Grafana monorepo (plan.md *Project Structure*):

- App SDK module: `apps/accessrequests/` (kinds, manifest, generated types, admission, authorizer)
- Installer and thin route handlers: `pkg/registry/apps/accessrequests/`
- Business logic: `pkg/services/accessrequests/` (sub-packages `routing`, `grants`, `sweeper`, `oncall`, `oncall/safehttp`, `slack`, `notify`, `summary`, `ratelimit`, `metrics`)
- Slack callback: `pkg/api/`. Settings: `pkg/setting/`. API integration tests: `pkg/tests/apis/accessrequests/`
- Frontend: `public/app/features/accessrequests/`, generated client in `packages/grafana-api-clients/src/clients/rtkq/accessrequests/v0alpha1/` with the wrapper in `public/app/api/clients/accessrequests/v0alpha1/`
- Email templates: sources in `emails/templates/*.mjml|*.txt`, built output in `public/emails/` (see `emails/README.md`)

## Decisions made while generating tasks

Nobody was available to answer questions, so these choices were made here. They do not contradict the plan:

- **D1**: Email templates are written as `.mjml` + `.txt` sources in `emails/templates/` and built to `.html` + `.txt` in `public/emails/`. This is the repository's actual pipeline. The plan's `access_request_*.{html,txt}` names refer to the built output.
- **D2**: The generated RTK Query client goes in `packages/grafana-api-clients/src/clients/rtkq/accessrequests/v0alpha1/` (registered in `packages/grafana-api-clients/src/scripts/generate-rtk-apis.ts`). The app-side wrapper goes in `public/app/api/clients/accessrequests/v0alpha1/index.ts`, which is the current pattern for `shorturl`.
- **D3**: Checks that need Grafana services (Slack contact point existence, on-call type authorization by org setting, SSRF check of a policy URL at save time) can't run inside the `apps/accessrequests` module, because it must not import `pkg/services` (research R3). They run in a validator injected by the installer in `pkg/registry/apps/accessrequests/`. Pure schema checks stay in `apps/accessrequests/pkg/app/validate.go`.
- **D4**: Cleanup after target or requester deletion (spec edge cases) runs as a sweeper step instead of hooks into dashboard, folder, team and user deletion. This keeps the change inside the feature's packages, and the sweeper interval already bounds the delay.
- **D5**: Elevation enforcement of the org `elevationEnabled` setting belongs to US4 (Story 4 #6). The settings UI and settings write authorization belong to US5.
- **D6**: Frontend and backend tasks share phases for traceability, but they ship in separate PRs as research R19 describes.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: feature gating, instance configuration and the new App SDK module skeleton

- [ ] T001 Register the `accessRequests` toggle (`Stage: FeatureStageExperimental`, `Owner: identityAccessTeam`, `Expression: "false"`, `Generate: {LegacyGo: true, React: true}`, research R15) in pkg/services/featuremgmt/registry.go. Run `make gen-feature-toggles` to update pkg/services/featuremgmt/toggles_gen.go, toggles_gen.csv, toggles_gen.json and packages/grafana-data/src/types/featureToggles.gen.ts, plus the generated OpenFeature hook, then check that `go test ./pkg/services/featuremgmt/ -run TestFeatureToggleFiles` passes
- [ ] T002 [P] Add the `[access_requests]` section with every key and default from contracts/configuration.md to conf/defaults.ini, and a commented copy to conf/sample.ini
- [ ] T003 [P] Create the `AccessRequestsSettings` struct and `readAccessRequestsSettings` in pkg/setting/setting_access_requests.go with the start-up validation from contracts/configuration.md: cap `max_grant_duration` at 24h with a warning, use the default when ≤ 0, raise `sweep_interval` below 60s to 60s with a warning, return an error for an invalid `oncall_allowed_hosts` entry, require `max_requests_per_hour` ≥ 1 and `max_pending_per_user` ≥ 1. Add the `AccessRequests` field to `Cfg` and call the reader in pkg/setting/setting.go
- [ ] T004 [P] Write table tests for T003 in pkg/setting/setting_access_requests_test.go: defaults, 48h → 24h plus warning (Story 5 #2), sweep floor, invalid CIDR/host error, `GF_ACCESS_REQUESTS_ENABLED` override
- [ ] T005 Scaffold the App SDK module apps/accessrequests/ (go.mod, Makefile, kinds/cue.mod, kinds/config.cue), copying apps/shorturl. Run `make update-workspace` to update go.work and go.work.sum, and add `/apps/accessrequests/`, `/pkg/services/accessrequests/`, `/pkg/registry/apps/accessrequests/`, `/pkg/tests/apis/accessrequests/` and `/public/app/features/accessrequests/` owned by the identity-access team to .github/CODEOWNERS
- [ ] T006 [P] When the toggle is on, add `accessRequests {enabled, maxGrantDuration}` (contracts/configuration.md *Frontend boot data*) to pkg/api/dtos/frontend_settings.go and fill it in pkg/api/frontendsettings.go. Add the matching optional field to packages/grafana-runtime/src/config.ts

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: kinds, codegen, installer, service skeleton, authorization primitives, metrics, generated client. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Kinds and codegen

- [ ] T007 [P] Define the `AccessRequest` kind in apps/accessrequests/kinds/accessrequest.cue. It holds every spec and status field of data-model.md §1 and must encode the enum, length and cardinality constraints of `data-model.md` `AccessRequest.spec.kind`, `AccessRequest.spec.target.kind`, `AccessRequest.spec.target.uid`, `AccessRequest.spec.level`, `AccessRequest.spec.role`, `AccessRequest.spec.home.kind`, `AccessRequest.spec.home.uid`, `AccessRequest.spec.context.dashboardUID`, `AccessRequest.spec.requester`, `AccessRequest.spec.justification`, `AccessRequest.spec.duration`, `AccessRequest.spec.extends`, `AccessRequest.spec.crossOrg`, `AccessRequest.spec.summary` (§1.1), `AccessRequest.spec.policyRef`, `AccessRequest.spec.requiredApprovals`, `AccessRequest.status.state`, `AccessRequest.status.approvers`, `AccessRequest.status.approverTeams`, `AccessRequest.status.decisions` (items per data-model.md §2 `Decision.actor.type`, `Decision.actor.userUID`, `Decision.actor.displayName`, `Decision.channel`, `Decision.decision`, `Decision.comment`, `Decision.time`), `AccessRequest.status.grantRef`, `AccessRequest.status.announcement`, `AccessRequest.status.timeline`, `AccessRequest.status.createdAt`, `AccessRequest.status.decidedAt` and `AccessRequest.status.endedAt`
- [ ] T008 [P] Define the `AccessGrant` kind in apps/accessrequests/kinds/accessgrant.cue with the fields of data-model.md §3: `data-model.md` `AccessGrant.spec.requestName`, `AccessGrant.spec.user`, `AccessGrant.spec.kind`, `AccessGrant.spec.target`, `AccessGrant.spec.level`, `AccessGrant.spec.role`, `AccessGrant.spec.startTime`, `AccessGrant.spec.endTime` (nullable), `AccessGrant.status.state`, `AccessGrant.status.applied.permission`, `AccessGrant.status.applied.teamMembership`, `AccessGrant.status.applied.orgMembership`, `AccessGrant.status.applied.basicRole`, `AccessGrant.status.revert` (reason/outcome enums), `AccessGrant.status.reminderSentAt` and `AccessGrant.status.extensions`
- [ ] T009 [P] Define the `AccessPolicy` kind in apps/accessrequests/kinds/accesspolicy.cue with the fields and defaults of data-model.md §4 and §4.1: `data-model.md` `AccessPolicy.spec.home`, `AccessPolicy.spec.approvers.users`, `AccessPolicy.spec.approvers.teams`, `AccessPolicy.spec.requiredApprovals`, `AccessPolicy.spec.defaultDuration`, `AccessPolicy.spec.maxDuration`, `AccessPolicy.spec.allowPermanent`, `AccessPolicy.spec.allowedKinds`, `AccessPolicy.spec.autoApprove`, `AccessPolicy.spec.contactPointUID`, `AccessPolicy.spec.onCall.type`, `AccessPolicy.spec.onCall.scheduleID`, `AccessPolicy.spec.onCall.region`, `AccessPolicy.spec.onCall.url`, `AccessPolicy.spec.onCall.method`, `AccessPolicy.spec.onCall.emailSelector`, `AccessPolicy.spec.onCall.secure.apiToken` and `AccessPolicy.spec.onCall.secure.headers`. If CUE codegen can't express `common.InlineSecureValue`, hand-write the Go types in apps/accessrequests/pkg/apis/accessrequests/v0alpha1/accesspolicy_types.go following apps/provisioning/pkg/apis/provisioning/v0alpha1/connections.go (research R14)
- [ ] T010 [P] Define the singleton `AccessRequestSettings` kind in apps/accessrequests/kinds/accessrequestsettings.cue with the defaults of `data-model.md` `AccessRequestSettings.enabled`, `AccessRequestSettings.elevationEnabled`, `AccessRequestSettings.folderApproversDecideEditorElevation`, `AccessRequestSettings.acceptCrossOrg` and `AccessRequestSettings.homeAdminOnCallTypes`
- [ ] T011 Write apps/accessrequests/kinds/manifest.cue (`appName: "accessrequests"`, group `accessrequests.grafana.app`, version `v0alpha1`, the four kinds) and declare the namespaced custom routes `preview`, `requests` (GET/POST), `requests/count`, `requests/{name}`, `requests/{name}/decide`, `requests/{name}/cancel`, `requests/{name}/revoke`, `requests/{name}/extend` and `policies/{name}/test-oncall`, with request and response schemas from contracts/accessrequests-api.md, following apps/annotation/kinds/manifest.cue (depends on T007–T010)
- [ ] T012 Run `make gen-apps app=accessrequests` to generate apps/accessrequests/pkg/apis/accessrequests/v0alpha1/ and the manifest, and commit the generated files (depends on T011)
- [ ] T013 Create the label constants and helpers (`accessrequests.grafana.app/state`, `/requester`, `/home`, `/target`, data-model.md *Labels*) and the bounded timeline append helper (max 100 entries, `data-model.md` `AccessRequest.status.timeline`) in apps/accessrequests/pkg/apis/accessrequests/v0alpha1/labels.go and apps/accessrequests/pkg/apis/accessrequests/v0alpha1/timeline.go

### App, authorizer and installer

- [ ] T014 Create apps/accessrequests/pkg/app/app.go (app config, kinds, hook points for an injected validator and route handlers) following apps/shorturl/pkg/app/app.go
- [ ] T015 Create apps/accessrequests/pkg/app/authorizer.go so that generic create/update/delete/get/list on `accessrequests` and `accessgrants` is denied to every identity except the access-requests service identity (research R2, contracts/accessrequests-api.md *Kinds via generic CRUD*). Leave an extension point for policy and settings rules, which US2 and US5 fill in
- [ ] T016 [P] Write apps/accessrequests/pkg/app/authorizer_test.go: users (Viewer, Editor, org Admin) get 403 on generic writes and reads of requests and grants. The service identity is allowed
- [ ] T017 Create the installer pkg/registry/apps/accessrequests/register.go, following pkg/registry/apps/shorturl/register.go and active only when the `accessRequests` toggle is on. Register it in pkg/registry/apps/apps.go and pkg/registry/apps/wireset.go
- [ ] T018 Create pkg/registry/apps/accessrequests/routes.go with the custom route dispatcher. It parses the namespace into the org, resolves the caller identity, returns 404 when the toggle is off and `403 accessrequests.disabled` when instance or org enablement is off, and delegates to `accessrequests.Service`. The per-route handlers are added in the story phases

### Service skeleton and shared primitives

- [ ] T019 [P] Create pkg/services/accessrequests/model.go with internal types and `errutil` errors for every message ID in contracts/accessrequests-api.md (`accessrequests.notFound`, `disabled`, `invalidJustification`, `invalidLevel`, `roleNotHigher`, `durationExceedsMax` with `max` field, `homeMismatch`, `kindNotAllowed`, `elevationDisabled`, `crossOrgKindNotAllowed`, `alreadyHasAccess`, `duplicatePending` with `name` field, `rateLimited`, `tooManyPending`, `notApprover`, `notPending`)
- [ ] T020 Create pkg/services/accessrequests/service.go with the `Service` interface (`Preview`, `Create`, `List`, `Count`, `Get`, `Decide`, `Cancel`, `Revoke`, `Extend`, `TestOnCall`), a `ServiceImpl` constructor that takes an injectable clock, and `ProvideService` for Wire (depends on T019)
- [ ] T021 Create pkg/services/accessrequests/store.go, a typed unified-storage client for the four kinds. It runs as the `accessrequests` service identity (built with the existing `identity` service-identity helpers), supports label-selected lists, update with `resourceVersion` and retry-on-conflict helpers (research R8), and maps namespace ↔ org ID
- [ ] T022 Create pkg/services/accessrequests/enablement.go: effective enablement = toggle ∧ `cfg.AccessRequests.Enabled` ∧ org `AccessRequestSettings.enabled`, with defaults when the singleton is missing (`data-model.md` `AccessRequestSettings.enabled`), plus a settings getter for other packages (contracts/configuration.md *Effective enablement*)
- [ ] T023 [P] Create pkg/services/accessrequests/accesscontrol.go: register the fixed role `fixed:accessrequests:admin` (actions `accessrequests:admin` on `accessrequests:*` and `accessrequests.settings:write`) granted to basic role Admin, and add evaluators `AdminOfHome(home)` for folder (`folders.permissions:write` on `folders:uid:<uid>`), team (`teams.permissions:write` on `teams:id:<id>`), data source (`datasources.permissions:write` on `datasources:uid:<uid>`) and org (`accessrequests:admin`) (research R6)
- [ ] T024 [P] Create pkg/services/accessrequests/metrics/metrics.go with the collectors from research R17, registered through `promauto.With(reg)` on the injected registerer. Labels are bounded enums only (`kind`, `state`, `channel`, `source_type`, `reason`)
- [ ] T025 [P] Create pkg/services/accessrequests/logging.go with the `log.New("accessrequests")` logger and helpers for structured event logs (request name, org ID, actor ID, channel, outcome, never secrets) and tracing spans `accessrequests.<operation>` (FR-034, research R17)
- [ ] T026 Wire `accessrequests.ProvideService` and its dependencies into pkg/server/wire.go (and pkg/server/wireexts_oss.go if needed), then run `make gen-go` to update pkg/server/wire_gen.go (depends on T017, T020)
- [ ] T027 [P] Create the integration test harness pkg/tests/apis/accessrequests/helpers_test.go: start the test server with `accessRequests` and `[access_requests] enabled=true`, add helpers to create users (Viewer, folder Admin, org Admin), folders, dashboards and teams, and add typed callers for the custom routes

### Frontend foundation

- [ ] T028 Add `accessrequests/v0alpha1` to packages/grafana-api-clients/src/scripts/generate-rtk-apis.ts and generate packages/grafana-api-clients/src/clients/rtkq/accessrequests/v0alpha1/ (endpoints and types). Export it from packages/grafana-api-clients/src/clients/rtkq/index.ts (depends on T012)
- [ ] T029 Create the wrapper public/app/api/clients/accessrequests/v0alpha1/index.ts (`accessRequestsAPIv0alpha1`, tag invalidation for requests, policies and settings) following public/app/api/clients/shorturl/v1beta1/index.ts (depends on T028)
- [ ] T030 [P] Create public/app/features/accessrequests/hooks/useAccessRequestsEnabled.ts. It combines the generated OpenFeature `accessRequests` flag (not `config.featureToggles`), `config.accessRequests.enabled` and the org `AccessRequestSettings.enabled` setting
- [ ] T031 [P] Add the e2e selectors listed in contracts/ui.md *e2e selectors* (request form submit, level picker, duration picker, justification, approve/deny/revoke/extend/cancel buttons, inbox tabs, policy editor save) to packages/grafana-e2e-selectors/src/selectors/pages.ts and packages/grafana-e2e-selectors/src/selectors/components.ts

**Checkpoint**: Kinds are served, the custom routes respond (no handlers yet), the service is wired and the client is generated. User story work can now start.

---

## Phase 3: User Story 1 - Request access to a resource from a link and get it time-boxed (Priority: P1) 🎯 MVP

**Goal**: The core loop for dashboard, folder and (where supported) data source access: request page → server-derived home → default approvers → in-Grafana decision → Granter applies a managed permission → sweeper reverts at end time. Email and in-app notifications are included.

**Independent Test**: With only this story, a Viewer opens a dashboard they can't see, gets the request page, requests Edit, a folder Admin approves in Grafana, the Viewer can edit within ~5 s, and after the window edit is gone, the request shows *Expired*, and separately granted access is kept (quickstart.md S1).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T032 [P] [US1] Table tests for home derivation and home mismatch (dashboard in folder → folder, dashboard at root → org, folder → itself, data source → data source, supplied home ≠ derived → `homeMismatch`) in pkg/services/accessrequests/routing/home_test.go
- [ ] T033 [P] [US1] Table tests for default approver resolution (Admins of home, org admins for the org home, requester removed, empty set falls back to org admins, org admins always allowed, cap 50 for display) in pkg/services/accessrequests/routing/approvers_test.go
- [ ] T034 [P] [US1] Redaction tests for `RequesterCard` and `ApproverSummary` (no emails, logins, data source URL, database, user or secure fields; restricted folder segments become "restricted folder") in pkg/services/accessrequests/summary/summary_test.go (SC-006)
- [ ] T035 [P] [US1] Granter tests for dashboard and folder permissions: apply records the previous direct level, revert restores the previous level or removes the entry, compare-before-revert gives `notRevertedChangedExternally`, a deleted target gives `targetGone` and counts as success, the permission cache is cleared, in pkg/services/accessrequests/grants/granter_test.go
- [ ] T036 [P] [US1] Sweeper tests with `testing/synctest`: reverts at `endTime`, catches up on overdue grants after start-up, repairs approved requests without a grant, cancels pending requests and ends active grants when the target or requester is gone (D4), updates the active-grants gauge, in pkg/services/accessrequests/sweeper/sweeper_test.go
- [ ] T037 [P] [US1] Service tests for create validation (justification length, invalid level, duration > max → `durationExceedsMax` with max, already has access, duplicate pending returns the existing name, rate limit and pending cap), decide (self-decision → `notApprover`, non-pending → `notPending`, concurrent approve/deny gives exactly one terminal state through a `resourceVersion` conflict) and cancel, in pkg/services/accessrequests/service_test.go
- [ ] T038 [P] [US1] Rate limiter tests (create per hour, preview per minute, bucket roll-over with synctest) in pkg/services/accessrequests/ratelimit/ratelimit_test.go
- [ ] T039 [P] [US1] Integration test `TestIntegrationAccessRequestsResourceLoop` covering preview (no emails in the body), create, approve by a folder Admin, the requester can edit, deny, cancel, list `view=mine|awaiting`, Get returns 404 to unrelated users, and expiry through a sweeper tick with an injected clock, in pkg/tests/apis/accessrequests/requests_test.go
- [ ] T040 [P] [US1] Jest/RTL tests for AccessRequestPage (renders the card from a preview mock, submits in ≤ 3 interactions with the default duration, shows `alreadyHasAccess` and `existingPendingRequest` states, polls and navigates on `approved`, shows the max from `durationExceedsMax`) in public/app/features/accessrequests/AccessRequestPage.test.tsx
- [ ] T041 [P] [US1] Jest/RTL tests for the inbox tabs and state filter and for the details page decide/cancel buttons per view type in public/app/features/accessrequests/AccessRequestsInboxPage.test.tsx and public/app/features/accessrequests/AccessRequestDetailsPage.test.tsx

### Implementation for User Story 1 (backend)

- [ ] T042 [P] [US1] Implement `DeriveHome(target, context)` and `ValidateSuppliedHome` for the resource kinds in pkg/services/accessrequests/routing/home.go. It must produce `data-model.md` `AccessRequest.spec.home.kind` and `AccessRequest.spec.home.uid` from `AccessRequest.spec.target.kind` and `AccessRequest.spec.target.uid` (FR-006, FR-016, research R7). Elevation and team derivation are added in US4 and US7
- [ ] T043 [P] [US1] Implement `ResolveApprovers` and `CanDecide` in pkg/services/accessrequests/routing/approvers.go following the five steps of research R7 for the no-policy case: default approvers through `accesscontrol.Service.SearchUsersPermissions` with the `AdminOfHome` evaluator from T023. The result fills `data-model.md` `AccessRequest.status.approvers` (display list only). `CanDecide` evaluates the single deciding user
- [ ] T044 [P] [US1] Implement `RequesterCard` (allow-list DTO, per-segment `folders:read` check on the folder path) and `ApproverSummary` (captured into `data-model.md` `AccessRequest.spec.summary`, §1.1; data source `connectionDisplayName` = host name only; never secure JSON) plus a live `CurrentSummary` in pkg/services/accessrequests/summary/summary.go (FR-013..FR-015, research R10)
- [ ] T045 [P] [US1] Implement the remotecache counters `ar:create:<orgID>:<userID>:<hour>` and `ar:preview:<userID>:<minute>` (data-model.md §7) and the pending-count check through a label-selected list in pkg/services/accessrequests/ratelimit/ratelimit.go (FR-041, research R13)
- [ ] T046 [US1] Implement `Preview` for dashboard, folder and data source targets in the current org in pkg/services/accessrequests/preview.go. It resolves the target with the service identity, returns the same `notFound` for missing or unsupported targets (FR-017), reports `currentAccess`, `alreadyHasAccess`, `existingPendingRequest`, levels, durations from instance defaults, approvers' display names and rate limits (depends on T042–T045)
- [ ] T047 [US1] Implement `Create` for kind `resource` in pkg/services/accessrequests/create.go, following the data-model.md §1 *Validation summary*: enforce `data-model.md` `AccessRequest.spec.justification` (trimmed), `AccessRequest.spec.level`, `AccessRequest.spec.duration` (against the instance `max_grant_duration` until US2 adds the policy max), `AccessRequest.spec.requester` (from the session, never the body), `AccessRequest.spec.requiredApprovals` and `AccessRequest.spec.policyRef` (built-in defaults until US2). Set the state, requester, home and target labels, reject duplicates by the target label, capture the summary, resolve approvers, append a `created` timeline event, count metrics and log (depends on T046)
- [ ] T048 [US1] Implement `Decide` in pkg/services/accessrequests/decide.go: re-resolve deciders (FR-010), reject the requester (FR-008), de-duplicate per `data-model.md` `Decision.actor.userUID`, write a decision with `Decision.actor.type`, `Decision.channel` (`web`), `Decision.decision`, `Decision.comment` and `Decision.time`, transition `AccessRequest.status.state` (deny → `denied`, approvals ≥ `AccessRequest.spec.requiredApprovals` → `approved`), update with `resourceVersion` and reload and re-evaluate on conflict (research R8), then create the `AccessGrant` with the same name idempotently, call the Granter, and record the decision-duration histogram
- [ ] T049 [US1] Implement `Cancel` (requester only, pending only → `cancelled`) in pkg/services/accessrequests/cancel.go
- [ ] T050 [US1] Implement `Get`, `List` (`view=mine|awaiting|all`, repeatable `state`, `limit` default 50 max 200, `continue`) and `Count` (cached per user for 15 s in `localcache`) in pkg/services/accessrequests/views.go. Build `RequesterRequestView` and `ApproverRequestView` as allow-list DTOs exactly as in contracts/accessrequests-api.md, and return `notFound` to anyone who is not the requester, a decider or an org admin (FR-015, FR-040)
- [ ] T051 [US1] Implement the Granter `Apply(ctx, grantRef)` and `Revert(ctx, grantRef, reason)` for dashboard and folder permissions through `DashboardPermissionsService` and `FolderPermissionsService.SetUserPermission` as the `accessrequests-granter` service identity in pkg/services/accessrequests/grants/granter.go. Write `data-model.md` `AccessGrant.status.applied.permission`, `AccessGrant.status.revert`, `AccessGrant.status.state`, `AccessGrant.spec.startTime` and `AccessGrant.spec.endTime`, re-read the approved request before acting, apply the compare-before-revert rule of research R4, and clear the user permission cache (FR-018..FR-021)
- [ ] T052 [US1] Add data source permission apply/revert behind a capability check (`IsDatasourcePermissionsEnabled()`-style on the provider in pkg/services/accesscontrol/ossaccesscontrol/datasource.go). Report the data source kind as unsupported in OSS from preview and create (research R5), in pkg/services/accessrequests/grants/datasource.go
- [ ] T053 [US1] Implement the sweeper background service in pkg/services/accessrequests/sweeper/sweeper.go: tick every `sweep_interval` inside `serverlock.LockExecuteAndRelease("accessrequests-sweeper", …)`, iterate enabled orgs, list grants with label `state=active`, revert those with `endTime <= now` (reason `expired`, request → `expired`), repair approved requests without a grant, apply D4 cleanup (target gone → pending `cancelled` / active `revoked` with reason `targetDeleted`; requester gone → reason `requesterRemoved`), and set the active-grants gauge. Register it in pkg/registry/backgroundsvcs/background_services.go (FR-023, research R9)
- [ ] T054 [P] [US1] Create the email templates emails/templates/access_request_new.mjml/.txt, access_request_decided.mjml/.txt and access_request_ended.mjml/.txt, and build them into public/emails/ (D1). They receive only the external-safe DTO: no connection details, no approver or admin emails (FR-031)
- [ ] T055 [US1] Implement notification fan-out in pkg/services/accessrequests/notify/notify.go: new request → email every resolved approver except the requester with a link to `/access-requests/<name>?orgId=<id>&src=email`; decided, expired and revoked → email the requester, through `notifications.Service` `SendEmailCommand` (FR-030, research R11). Add a `notify_test.go` that checks the email data contains no email addresses or connection details
- [ ] T056 [US1] Add handlers for `GET preview`, `POST requests`, `GET requests`, `GET requests/count`, `GET requests/{name}`, `POST requests/{name}/decide` and `POST requests/{name}/cancel` in pkg/registry/apps/accessrequests/routes.go. Handlers only parse and delegate (plan gate G2)
- [ ] T057 [US1] Add the *Access requests* nav item with an "awaiting" badge (profile area and *Administration → Users and access*), shown only when enabled, in pkg/services/navtree/navtreeimpl/navtree.go and pkg/services/navtree/navtreeimpl/admin.go, with a case in pkg/services/navtree/navtreeimpl/navtree_test.go

### Implementation for User Story 1 (frontend)

- [ ] T058 [P] [US1] Create public/app/features/accessrequests/hooks/usePreview.ts (wraps the preview query, maps `notFound` to "no card")
- [ ] T059 [US1] Create public/app/features/accessrequests/AccessRequestPage.tsx: the preview card, level picker, duration picker (default from policy, capped at max), justification textarea (1–500), approvers and channel name, `alreadyHasAccess` and `existingPendingRequest` states, submit, then poll `GET requests/{name}` every 5 s while pending and navigate to the target on `approved` (contracts/ui.md *AccessRequestPage behaviour*). Use `useStyles2`, `t()`/`<Trans>` and the selectors from T031
- [ ] T060 [P] [US1] Create public/app/features/accessrequests/AccessRequestsInboxPage.tsx with the *Awaiting my decision* and *My requests* tabs and a state filter
- [ ] T061 [P] [US1] Create public/app/features/accessrequests/AccessRequestDetailsPage.tsx: requester vs approver view by response type, approve/deny with an optional comment, cancel, a timeline, captured summary next to the current summary, and `EntityNotFound` on 404
- [ ] T062 [US1] Register `/access-requests`, `/access-requests/:name` and `/access-requests/new` behind `useAccessRequestsEnabled` in public/app/routes/routes.tsx
- [ ] T063 [US1] Render `AccessRequestPage` instead of the error when a dashboard load fails with 403/404 and preview returns 200, in public/app/features/dashboard-scene/pages/DashboardScenePage.tsx. Add a case to public/app/features/dashboard-scene/pages/DashboardScenePage.test.tsx
- [ ] T064 [P] [US1] Render `AccessRequestPage` for folder 403/404 in public/app/features/browse-dashboards/BrowseDashboardsPage.tsx (plus a test in BrowseDashboardsPage.test.tsx)
- [ ] T065 [P] [US1] Render `AccessRequestPage` for data source 403/404 where the kind is supported, in the data source edit page under public/app/features/datasources/components/ (plus a co-located test)

**Checkpoint**: User Story 1 works end to end on its own (quickstart.md S1). This is the MVP.

---

## Phase 4: User Story 2 - Owners manage approval policies (Priority: P1)

**Goal**: Home admins and org admins manage `AccessPolicy` objects (approvers, one or two approvals, durations, allowed kinds), with folder inheritance. Requests use the effective policy.

**Independent Test**: A folder Admin sets `requiredApprovals = 2` and max 2h on folder F. A request for a dashboard in F needs two distinct approvers and can't exceed 2h. A non-admin can't read or change the policy. A 48h max is rejected (quickstart.md S2).

### Tests for User Story 2 ⚠️

- [ ] T066 [P] [US2] Admission validation tests (name must equal `<homeKind>-<homeUID>`, requiredApprovals ∉ {1,2}, default > max, max > instance max rejected, `allowPermanent` on a non-team home, Admin elevation in autoApprove) in apps/accessrequests/pkg/app/validate_test.go
- [ ] T067 [P] [US2] Policy CRUD authorization tests (folder Admin allowed on their folder and subfolders, non-admin denied, org admin allowed on any policy and `org-default`, list filtered to visible homes, `secure` never returned) in apps/accessrequests/pkg/app/authorizer_test.go
- [ ] T068 [P] [US2] Tests for policy inheritance (nearest folder ancestor with a policy, then `org-default`, then built-in defaults) and for policy-based approvers (users + team members, requester still excluded) in pkg/services/accessrequests/routing/policy_test.go
- [ ] T069 [P] [US2] Two-approval decide tests (one approve stays pending at 1 of 2, the same approver twice counts once, a second distinct approver approves, a deny before that denies) in pkg/services/accessrequests/decide_test.go
- [ ] T070 [P] [US2] Integration test `TestIntegrationAccessRequestsPolicies` (CRUD auth, inheritance, two approvals, `durationExceedsMax` with the policy max, `kindNotAllowed`) in pkg/tests/apis/accessrequests/policies_test.go
- [ ] T071 [P] [US2] Jest/RTL tests for AccessPolicyEditor (approver picker, required approvals, durations, allowed kinds, save errors shown) in public/app/features/accessrequests/AccessPolicyEditor.test.tsx

### Implementation for User Story 2

- [ ] T072 [US2] Implement schema admission validation of `AccessPolicy` in apps/accessrequests/pkg/app/validate.go following apps/shorturl/pkg/app/validate.go: `data-model.md` `AccessPolicy.spec.home` (must match the object name), `AccessPolicy.spec.requiredApprovals`, `AccessPolicy.spec.defaultDuration`, `AccessPolicy.spec.maxDuration` (rejected above instance `max_grant_duration`, passed in through app config, plan *Decisions*), `AccessPolicy.spec.allowPermanent`, `AccessPolicy.spec.allowedKinds` and `AccessPolicy.spec.autoApprove`
- [ ] T073 [US2] Extend apps/accessrequests/pkg/app/authorizer.go for `accesspolicies`: allow get/create/update/delete for `AdminOfHome` of the policy's home or org admins, filter list to visible homes, strip `secure` from every read (FR-033, research R6). The `AdminOfHome` check is injected from pkg/registry/apps/accessrequests/register.go
- [ ] T074 [US2] Implement `EffectivePolicy(home)` in pkg/services/accessrequests/routing/policy.go: folder inheritance through `folder.Service` `GetParents`, then `org-default`, then built-in defaults from data-model.md §4. Return `policyRef` for `data-model.md` `AccessRequest.spec.policyRef`
- [ ] T075 [US2] Extend `ResolveApprovers` in pkg/services/accessrequests/routing/approvers.go with policy approvers: `data-model.md` `AccessPolicy.spec.approvers.users` and `AccessPolicy.spec.approvers.teams` (team members expanded through `team.Service`), filling `AccessRequest.status.approverTeams`. Empty users and teams = Admins of home
- [ ] T076 [US2] Use the effective policy in pkg/services/accessrequests/preview.go and pkg/services/accessrequests/create.go: `defaultDuration` and `maxDuration` for the card and validation (`durationExceedsMax` returns the policy max), `allowedKinds` → `kindNotAllowed`, and `requiredApprovals` copied into `data-model.md` `AccessRequest.spec.requiredApprovals`
- [ ] T077 [US2] Show "N of M approvals" (`approvalsSoFar`) in pkg/services/accessrequests/views.go and add a `decision` timeline event per approval in pkg/services/accessrequests/decide.go
- [ ] T078 [US2] Log policy create/update/delete events (actor, home, never secure values) from the installer hooks in pkg/registry/apps/accessrequests/register.go (FR-034)
- [ ] T079 [US2] Create public/app/features/accessrequests/AccessPolicyEditor.tsx (approvers users/teams or "Admins of the home", required approvals 1/2, default/max duration capped by `config.accessRequests.maxGrantDuration`, allowed kinds for the home kind, team-only `allowPermanent`) with save and delete through the generated client
- [ ] T080 [P] [US2] Add an *Access requests* tab next to *Permissions* for folder Admins in public/app/features/browse-dashboards (folder page tabs, the nav model in pkg/services/navtree/navtreeimpl or the folder page's tab builder) rendering `AccessPolicyEditor`
- [ ] T081 [P] [US2] Add an *Access requests* tab for team Admins in public/app/features/teams/TeamPages.tsx rendering `AccessPolicyEditor`, with a case in TeamPages.test.tsx
- [ ] T082 [P] [US2] Add an *Access requests* tab for data source Admins, only where the data source kind is supported, in public/app/features/datasources/components/ (tab registration of the data source edit page)

**Checkpoint**: US1 + US2 together give owner-routed, policy-driven requests with four-eyes (quickstart.md S1, S2).

---

## Phase 5: User Story 3 - Approve or deny from email and Slack (Priority: P2)

**Goal**: Policies announce requests to a Slack contact point (interactive when a signing secret exists, otherwise link-only), verified Slack clicks decide requests, and email links land on the request page with channel `email-link`.

**Independent Test**: With a Slack contact point that has a signing secret, clicking Approve in Slack approves the request and the message updates. Forged, stale, replayed or mismatched clicks are rejected and nothing changes (quickstart.md S3).

### Tests for User Story 3 ⚠️

- [ ] T083 [P] [US3] Table tests for the verification order 1–6 of contracts/slack-interactivity.md (stale and future timestamp with synctest, value parse, missing or changed contact point UID/version, missing secret, bad signature, replay through remotecache, channel/ts mismatch), each asserting the 401 and the `slack_actions_rejected_total{reason}` label, in pkg/services/accessrequests/slack/verify_test.go (SC-005)
- [ ] T084 [P] [US3] Action handler tests (unmapped or ambiguous email → ephemeral and no decision, non-approver → ephemeral, non-pending → "already <state>", valid → decision with channel `slack`; payload `user.name`/email fields ignored; `response_url` used only for `hooks.slack.com`) in pkg/services/accessrequests/slack/handler_test.go
- [ ] T085 [P] [US3] Block Kit tests (interactive vs link-only, button `value` and `action_id`, justification truncated to 300, terminal update removes buttons, never contains any email or connection detail) in pkg/services/accessrequests/slack/blocks_test.go
- [ ] T086 [P] [US3] HTTP test for `POST /api/access-requests/slack/actions` (404 when toggle or instance disabled, 64 KiB body limit, no session needed) in pkg/api/access_requests_slack_test.go

### Implementation for User Story 3

- [ ] T087 [US3] External prerequisite: once the grafana/alerting PR that adds the optional secure `signing_secret` to the Slack integration has merged, bump `github.com/grafana/alerting` in go.mod and go.sum. Until then, the code in T088–T093 treats every contact point as having no signing secret (link-only), as research R12 describes
- [ ] T088 [P] [US3] Implement Block Kit builders for new and updated messages with the status lines from contracts/slack-interactivity.md in pkg/services/accessrequests/slack/blocks.go
- [ ] T089 [US3] Implement the Slack client in pkg/services/accessrequests/slack/client.go: load the decrypted contact point through the ngalert receiver service as the service identity, choose interactive, link-only or webhook-only mode, call `chat.postMessage`, `chat.update`, `users.info` and the `response_url` reply. Store `data-model.md` `AccessRequest.status.announcement` (contact point UID and version, channel ID, message ts, `interactive`)
- [ ] T090 [US3] Implement verification steps 1–6 in pkg/services/accessrequests/slack/verify.go (constant-time HMAC compare, `ar:slack:sig:<signature>` SETNX with a 10 min TTL from data-model.md §7)
- [ ] T091 [US3] Implement the action handler in pkg/services/accessrequests/slack/handler.go: steps 7–10 (bot-token `users.info` → `profile.email` → exactly one org member through `org.Service.SearchOrgUsersByEmails`, then `Service.Decide` with channel `slack`), ephemeral replies, asynchronous message update (FR-028, FR-029)
- [ ] T092 [US3] Register the unauthenticated `POST /api/access-requests/slack/actions` in pkg/api/api.go only when the toggle and instance `enabled` are on, with the handler in pkg/api/access_requests_slack.go that reads the raw body (64 KiB limit) and delegates to the Slack handler
- [ ] T093 [US3] Announce new requests to the policy's contact point and update the message on every decision and terminal state (approved, denied, cancelled, expired, revoked) from pkg/services/accessrequests/notify/notify.go. A missing or changed contact point must not block the request (edge case)
- [ ] T094 [US3] Validate `data-model.md` `AccessPolicy.spec.contactPointUID` (must be an existing Slack contact point in the org) in the injected validator pkg/registry/apps/accessrequests/validator.go (D3)
- [ ] T095 [US3] Record channel `email-link` for `decide` with `source=email` in pkg/services/accessrequests/decide.go (`data-model.md` `Decision.channel`)
- [ ] T096 [P] [US3] Pass `source: "email"` when the details page was opened with `?src=email` in public/app/features/accessrequests/AccessRequestDetailsPage.tsx, with a test case in AccessRequestDetailsPage.test.tsx
- [ ] T097 [P] [US3] Add a Slack-only contact point picker (with a hint when the contact point has no signing secret) to public/app/features/accessrequests/AccessPolicyEditor.tsx, with a test case in AccessPolicyEditor.test.tsx

**Checkpoint**: Decisions work from Grafana, email links and Slack.

---

## Phase 6: User Story 4 - Incident role elevation with on-call auto-approval (Priority: P2)

**Goal**: Org basic role elevation (Editor/Admin) from the dashboard ⋯ menu or the org entry point, routed under FR-009, applied and reverted as a basic-role change with compare-before-revert, and auto-approved by an on-call source within the policy's scope.

**Independent Test**: With an on-call source returning the requester's email, an Editor elevation request from a dashboard in the policy's folder is auto-approved in < 10 s as "On-call schedule" and reverted at the end of the window. A demotion during the window is kept (quickstart.md S4).

### Tests for User Story 4 ⚠️

- [ ] T098 [P] [US4] Elevation routing table tests (folder home from `context.dashboardUID` only if the requester can view a dashboard in that folder, org home otherwise; Admin → org admins only; Editor with folder home → folder approvers only when `folderApproversDecideEditorElevation`; requester excluded) in pkg/services/accessrequests/routing/elevation_test.go (SC-004)
- [ ] T099 [P] [US4] Granter basic-role tests (apply records previous/granted, revert restores only if current == granted, otherwise `notRevertedChangedExternally` and a timeline entry; cache cleared) in pkg/services/accessrequests/grants/basicrole_test.go
- [ ] T100 [P] [US4] SSRF transport tests (loopback, link-local, RFC 1918/4193, CGNAT, unspecified and multicast blocked at dial time; allow-listed host or CIDR allowed; HTTP refused unless `oncall_allow_http`; redirects re-validated, max 3) in pkg/services/accessrequests/oncall/safehttp/safehttp_test.go
- [ ] T101 [P] [US4] Provider tests with `httptest` for `grafana_irm`, `pagerduty`, `opsgenie` (US/EU host) and `custom` (JMESPath selector, wrong type → `selectorNotStringList`, invalid JSON, non-2xx, 1 MiB body limit, 5 s timeout) in pkg/services/accessrequests/oncall/providers_test.go
- [ ] T102 [P] [US4] Evaluator and cache tests (match is case-insensitive; outside scope, cross-org or Admin elevation never auto-approve; errors never approve and are not cached; TTL by `(policy name, resourceVersion)` with synctest; error metric and `oncallLookupFailed` timeline event) in pkg/services/accessrequests/oncall/evaluator_test.go
- [ ] T103 [P] [US4] Integration test `TestIntegrationAccessRequestsElevation` (Editor elevation approved by a folder approver, Admin elevation rejected for a folder Admin with `notApprover`, `roleNotHigher`, `elevationDisabled`, on-call auto-approval against an allow-listed `httptest` TLS server, `test-oncall` response without body) in pkg/tests/apis/accessrequests/elevation_test.go
- [ ] T104 [P] [US4] Jest/RTL tests for RequestElevationModal (roles above current only, Admin warning shown, context dashboard sent) in public/app/features/accessrequests/RequestElevationModal.test.tsx

### Implementation for User Story 4

- [ ] T105 [US4] Add elevation to `DeriveHome` in pkg/services/accessrequests/routing/home.go: the folder of `data-model.md` `AccessRequest.spec.context.dashboardUID` if the requester can `dashboards:read` a dashboard there (search with the requester's identity, limit 1), else the org (FR-006, FR-016)
- [ ] T106 [US4] Add FR-009 rules to `ResolveApprovers` and `CanDecide` in pkg/services/accessrequests/routing/approvers.go (Admin → org admins only; Editor from a folder home → folder approvers only when `data-model.md` `AccessRequestSettings.folderApproversDecideEditorElevation` is on)
- [ ] T107 [US4] Accept kind `elevation` in pkg/services/accessrequests/create.go and pkg/services/accessrequests/preview.go: validate `data-model.md` `AccessRequest.spec.role` (must be higher than the current basic role → else `roleNotHigher`; never Grafana Admin), reject with `elevationDisabled` when `AccessRequestSettings.elevationEnabled` is off (D5), and add the `adminElevationSideEffects` warning for Admin
- [ ] T108 [US4] Implement basic-role apply/revert through `org.Service.UpdateOrgUser` in pkg/services/accessrequests/grants/basicrole.go, writing `data-model.md` `AccessGrant.status.applied.basicRole` and applying FR-032 compare-before-revert. Call `ClearUserPermissionCache` explicitly (research R9)
- [ ] T109 [P] [US4] Implement the SSRF-safe transport and client (`DialContext` checks resolved IPs against `oncall_allowed_hosts`, scheme rule, `CheckRedirect` max 3, 5 s deadline, 1 MiB body limit, `User-Agent: Grafana/<version>`) in pkg/services/accessrequests/oncall/safehttp/safehttp.go
- [ ] T110 [US4] Implement the `oncall.Source` interface and the providers `grafana_irm`, `pagerduty`, `opsgenie` and `custom` from contracts/oncall-sources.md in pkg/services/accessrequests/oncall/providers.go, using `data-model.md` `AccessPolicy.spec.onCall.type`, `AccessPolicy.spec.onCall.scheduleID`, `AccessPolicy.spec.onCall.region`, `AccessPolicy.spec.onCall.url`, `AccessPolicy.spec.onCall.method`, `AccessPolicy.spec.onCall.emailSelector` (compiled with `github.com/jmespath-community/go-jmespath`), `AccessPolicy.spec.onCall.secure.apiToken` and `AccessPolicy.spec.onCall.secure.headers` (decrypted server-side, never logged) (depends on T109)
- [ ] T111 [US4] Implement the evaluator and cache in pkg/services/accessrequests/oncall/evaluator.go: run once on create when the effective policy has `onCall`, the request is within `data-model.md` `AccessPolicy.spec.autoApprove` and not cross-org, and it isn't Admin elevation. Cache results in `localcache` for `oncall_cache_ttl`, record the error metric and timeline event on failures, and return a sanitized error category for Test source
- [ ] T112 [US4] Call the evaluator from pkg/services/accessrequests/create.go and, on a match, record a decision with `data-model.md` `Decision.actor.type` = `oncall`, `Decision.actor.displayName` = `On-call schedule`, `Decision.channel` = `oncall` and approve through the same path as `Decide` (FR-024)
- [ ] T113 [US4] Implement `TestOnCall` in pkg/services/accessrequests/testoncall.go (policy admins only; optional unsaved `onCall` body; `{ok, httpStatus, emails, error}` with no body) and its handler for `POST policies/{name}/test-oncall` in pkg/registry/apps/accessrequests/routes.go
- [ ] T114 [US4] Validate `data-model.md` `AccessPolicy.spec.onCall.type` against `AccessRequestSettings.homeAdminOnCallTypes` (types outside the list only by org admins; any type on `org-default` only by org admins) and run the SSRF address check on `AccessPolicy.spec.onCall.url` at save in pkg/registry/apps/accessrequests/validator.go (D3, FR-033)
- [ ] T115 [P] [US4] Create public/app/features/accessrequests/RequestElevationModal.tsx (roles above the current one, duration, justification, Admin side-effect warning, `context.dashboardUID` when opened from a dashboard)
- [ ] T116 [US4] Add *Request elevation* to the dashboard ⋯ menu (when elevation is enabled and the user isn't Admin) in public/app/features/dashboard-scene/scene/NavToolbarActions.tsx (or the dashboard-scene ⋯ menu builder), and *Request role elevation* to the profile menu through pkg/services/navtree/navtreeimpl/navtree.go and its frontend handler
- [ ] T117 [P] [US4] Add the on-call section (type select limited by `homeAdminOnCallTypes` for non-org-admins, provider fields, secure inputs, *Test source* button showing status and emails, warning when email verification isn't enforced, auto-approve scope) to public/app/features/accessrequests/AccessPolicyEditor.tsx, with tests in AccessPolicyEditor.test.tsx

**Checkpoint**: Incident responders can get time-boxed elevation, auto-approved by on-call where configured.

---

## Phase 7: User Story 5 - Org admin and instance operator controls (Priority: P2)

**Goal**: Org admins turn the feature or elevation off for their org, set the org default policy and allowed on-call types. Instance settings gate and cap everything.

**Independent Test**: With the feature disabled for an org, inaccessible links show the existing not-found behaviour and `POST requests` returns `403 accessrequests.disabled` (quickstart.md S5).

### Tests for User Story 5 ⚠️

- [ ] T118 [P] [US5] Settings authorization tests (any org member reads `default`, only `accessrequests.settings:write` writes, other names rejected) in apps/accessrequests/pkg/app/settings_authorizer_test.go
- [ ] T119 [P] [US5] Integration test `TestIntegrationAccessRequestsOrgControls` (org disabled → preview and create `403 accessrequests.disabled`; toggle off → 404 on all routes; instance disabled → 403) in pkg/tests/apis/accessrequests/settings_test.go
- [ ] T120 [P] [US5] Jest/RTL tests for OrgAccessRequestSettingsPage and for the request pages falling back to the existing error when disabled in public/app/features/accessrequests/OrgAccessRequestSettingsPage.test.tsx

### Implementation for User Story 5

- [ ] T121 [US5] Add `AccessRequestSettings` rules to apps/accessrequests/pkg/app/authorizer.go (get for org members, create/update for `accessrequests.settings:write`, singleton name `default` only) and settings validation of `data-model.md` `AccessRequestSettings.homeAdminOnCallTypes` (known on-call types only) to apps/accessrequests/pkg/app/validate.go
- [ ] T122 [US5] Check that every request route and the sweeper honour org `data-model.md` `AccessRequestSettings.enabled` through pkg/services/accessrequests/enablement.go, and log when an org has disabled the feature while grants are still active (they still expire)
- [ ] T123 [P] [US5] Create public/app/features/accessrequests/OrgAccessRequestSettingsPage.tsx (enabled, elevation enabled, folder approvers decide Editor elevation, accept cross-org shown only when the instance allows it, allowed on-call types) with the org default policy via `AccessPolicyEditor` for `org-default`
- [ ] T124 [US5] Register `/admin/access-requests` in public/app/routes/routes.tsx and add the *Administration → Users and access → Access requests* admin nav entry for org admins in pkg/services/navtree/navtreeimpl/admin.go

**Checkpoint**: Safe rollout controls are in place.

---

## Phase 8: User Story 6 - Cross-org requests (Priority: P3)

**Goal**: With `allow_cross_org_requests` on and the target org accepting, a user can request resource access in another org. On approval they join it with role `None` plus only that access, and the membership is removed afterwards if the grant created it.

**Independent Test**: A user in org A requests View on an org B dashboard. After approval by an org B approver they can view only that dashboard in B. After expiry they are no longer a member of B. With cross-org off, an existing UID and a random UID give identical 404s (quickstart.md S6).

### Tests for User Story 6 ⚠️

- [ ] T125 [P] [US6] Oracle tests: identical status and body for missing UID, UID in an unreachable org, UID in an opted-out org, and cross-org off, for both preview and create, in pkg/services/accessrequests/crossorg_test.go (SC-006, FR-017)
- [ ] T126 [P] [US6] Granter cross-org tests (membership created with `None` and recorded; removal only if created, role still `None` and no other managed permissions or team memberships) in pkg/services/accessrequests/grants/orgmembership_test.go
- [ ] T127 [P] [US6] Integration test `TestIntegrationAccessRequestsCrossOrg` in pkg/tests/apis/accessrequests/crossorg_test.go

### Implementation for User Story 6

- [ ] T128 [US6] Add the cross-org UID lookup to pkg/services/accessrequests/preview.go (only when instance `allow_cross_org_requests` ∧ target org `data-model.md` `AccessRequestSettings.acceptCrossOrg`). Return the limited card (kind, title, org name only) and the same `notFound` otherwise
- [ ] T129 [US6] Create cross-org requests in the owning org's namespace in pkg/services/accessrequests/create.go: set `data-model.md` `AccessRequest.spec.crossOrg`, accept only kind `resource` (else `crossOrgKindNotAllowed`), and never auto-approve
- [ ] T130 [US6] Let the requester see and cancel their cross-org request from their own org: list across namespaces where the user is the requester in pkg/services/accessrequests/views.go
- [ ] T131 [US6] Implement `org.Service.AddOrgUser(role=None)` before the resource step and the guarded removal on revert in pkg/services/accessrequests/grants/orgmembership.go, writing `data-model.md` `AccessGrant.status.applied.orgMembership`
- [ ] T132 [P] [US6] Show the cross-org card (title + org name), switch to the owning org's `orgId` after approval, and handle cross-org links in public/app/features/accessrequests/AccessRequestPage.tsx, with test cases in AccessRequestPage.test.tsx

**Checkpoint**: Multi-org instances can opt in to cross-org requests.

---

## Phase 9: User Story 7 - Join a team (Priority: P3)

**Goal**: Users request team membership from the team page. Team admins (or the team policy's approvers) decide. Membership is time-boxed or permanent per policy.

**Independent Test**: A join request routed to team admins adds the user as Member when approved, and removes the membership at expiry if it was time-boxed. A membership that existed before is kept (quickstart.md S7).

### Tests for User Story 7 ⚠️

- [ ] T133 [P] [US7] Granter team tests (membership `created` true/false, permanent has no end, revert removes only a membership the grant created that still has the granted permission) in pkg/services/accessrequests/grants/team_test.go
- [ ] T134 [P] [US7] Integration test `TestIntegrationAccessRequestsTeamJoin` (team admins as default approvers, permanent only with `allowPermanent`, expiry removes membership) in pkg/tests/apis/accessrequests/team_test.go

### Implementation for User Story 7

- [ ] T135 [US7] Add team targets to `DeriveHome` (home = the team) in pkg/services/accessrequests/routing/home.go and team targets to preview in pkg/services/accessrequests/preview.go (`data-model.md` `AccessRequest.spec.target.kind` = `team` only with kind `team`; level `Member`)
- [ ] T136 [US7] Accept kind `team` in pkg/services/accessrequests/create.go, including `"permanent"` for `data-model.md` `AccessRequest.spec.duration` only when the team policy's `AccessPolicy.spec.allowPermanent` is true
- [ ] T137 [US7] Implement team membership apply/revert through `TeamPermissionsService.SetUserPermission(…, "Member")` in pkg/services/accessrequests/grants/team.go, writing `data-model.md` `AccessGrant.status.applied.teamMembership` and leaving `AccessGrant.spec.endTime` null for permanent grants. Clear the permission cache. Make the sweeper skip grants without an end in pkg/services/accessrequests/sweeper/sweeper.go
- [ ] T138 [US7] Add a *Request to join* button for non-members that opens `AccessRequestPage` for the team in public/app/features/teams/TeamPages.tsx, with a case in TeamPages.test.tsx

**Checkpoint**: Team membership requests reuse the same flow.

---

## Phase 10: User Story 8 - Expiry reminder, extension and early revoke (Priority: P3)

**Goal**: Reminders 15 minutes before a grant ends, linked extension requests that move `endTime` when approved, and early revoke by approvers, org admins or the requester.

**Independent Test**: An active 30-minute grant produces a reminder at T-15m. An approved extension moves the end time. A revoke removes access within seconds (quickstart.md S8).

### Tests for User Story 8 ⚠️

- [ ] T139 [P] [US8] Sweeper reminder tests with synctest (sent once at `endTime - 15m`, `reminderSentAt` set, none for permanent grants) in pkg/services/accessrequests/sweeper/reminder_test.go
- [ ] T140 [P] [US8] Extend and revoke service tests (extend only by the requester on an active grant, extension requests need approval and can't exceed the policy max, on approval move `endTime` and append to `extensions` without a new grant, and expire with the extended grant; revoke allowed for the requester, deciders and org admins only; revoke on non-active → `notPending`) in pkg/services/accessrequests/extend_revoke_test.go
- [ ] T141 [P] [US8] Integration test `TestIntegrationAccessRequestsExtendRevoke` in pkg/tests/apis/accessrequests/extend_revoke_test.go

### Implementation for User Story 8

- [ ] T142 [P] [US8] Create emails/templates/access_request_expiring.mjml/.txt with an *Extend* link, and build it into public/emails/ (D1, FR-031)
- [ ] T143 [US8] Add the reminder step to pkg/services/accessrequests/sweeper/sweeper.go: for active grants with `endTime - 15m <= now` and no `data-model.md` `AccessGrant.status.reminderSentAt`, notify the requester through pkg/services/accessrequests/notify/notify.go and set `reminderSentAt`
- [ ] T144 [US8] Implement `Extend` in pkg/services/accessrequests/extend.go: create a request with `data-model.md` `AccessRequest.spec.extends` (same requester, kind, target and level as the grant). On approval in pkg/services/accessrequests/decide.go, move the grant's `AccessGrant.spec.endTime`, append to `AccessGrant.status.extensions`, set `AccessRequest.status.grantRef` to the extended grant, clear `reminderSentAt`, and expire the extension request together with that grant in the sweeper. On-call auto-approval applies under the same rules
- [ ] T145 [US8] Implement `Revoke` in pkg/services/accessrequests/revoke.go (requester for their own grant, deciders, org admins; Granter `Revert` with reason `revoked`; request → `revoked`; notify the requester; update the Slack message)
- [ ] T146 [US8] Add handlers for `POST requests/{name}/extend` and `POST requests/{name}/revoke` in pkg/registry/apps/accessrequests/routes.go and set `canRevoke` and `canExtend` in pkg/services/accessrequests/views.go
- [ ] T147 [US8] Add Revoke and Extend actions (Extend opens a duration + justification form) to public/app/features/accessrequests/AccessRequestDetailsPage.tsx, with test cases in AccessRequestDetailsPage.test.tsx

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Changes that affect several stories, documentation and final validation

- [ ] T148 [P] Add the OpenAPI snapshot pkg/tests/apis/openapi_snapshots/accessrequests.grafana.app-v0alpha1.json and register the group in pkg/tests/apis/openapi_test.go
- [ ] T149 [P] Add a cross-cutting security integration suite `TestIntegrationAccessRequestsSecurity` (self-approval on every channel, Admin elevation by non-org-admins, home spoofing, Get/decide by unrelated users → 404, response bodies scanned for `@` and data source URLs) in pkg/tests/apis/accessrequests/security_test.go (SC-004, SC-006)
- [ ] T150 [P] Write the Playwright scenario for the core loop (request page → approve → access → revoke) using the e2e selectors in e2e-playwright/various-suite/access-requests.spec.ts
- [ ] T151 [P] Write admin and user documentation in docs/sources/administration/roles-and-permissions/access-control/access-requests/_index.md, following docs/AGENTS.md: enablement, `[access_requests]` keys, policies, Slack setup (scopes, interactivity URL, signing secret), on-call sources and SSRF allow-list, limitations (identical-value revert, Admin elevation side effects, email trust, data sources OSS)
- [ ] T152 Run `make i18n-extract` to update public/locales/en-US/grafana.json and fix untranslated strings in public/app/features/accessrequests/
- [ ] T153 Check metric names and label cardinality against contribute/backend/instrumentation.md and verify `curl localhost:3000/metrics | grep grafana_access_requests_` (quickstart.md *Observability check*) for pkg/services/accessrequests/metrics/metrics.go
- [ ] T154 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, `pnpm prettier:write` and check that `make gen-go`, `make gen-apps` and `make gen-feature-toggles` leave no diff in pkg/server/wire_gen.go, apps/accessrequests/ and pkg/services/featuremgmt/
- [ ] T155 Run every automated check and manual scenario S1–S8 in specs/001-access-requests/quickstart.md and record the results in the PR descriptions. Stop for human approval before any `git push` (AGENTS.md *Human Review Gates*)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T005 must finish before Phase 2's app module tasks.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.** Inside it: T007–T010 → T011 → T012 → T013/T014 → T015, T017 → T018. T019 → T020 → T021/T022 → T026. T012 → T028 → T029.
- **User stories (Phases 3–10)**: All depend on Foundational.
- **Polish (Phase 11)**: Depends on the stories being shipped.

### User Story Dependencies

- **US1 (P1)**: Only depends on Foundational. This is the MVP.
- **US2 (P1)**: Depends on Foundational. It extends files from US1 (`approvers.go`, `create.go`, `preview.go`, `decide.go`, `views.go`), so do it after US1 or coordinate on those files. Its policy CRUD, admission and editor are testable on their own.
- **US3 (P2)**: Depends on US1 (decide path, notify). It reads the contact point from US2 policies but can be tested with a policy created through the API.
- **US4 (P2)**: Depends on US1 (create/decide/Granter) and US2 (effective policy for `onCall` and `autoApprove`).
- **US5 (P2)**: Depends on Foundational (enablement). The settings UI embeds `AccessPolicyEditor` from US2 for the org default policy.
- **US6 (P3)**: Depends on US1 (resource requests) and on US5 settings (`acceptCrossOrg`).
- **US7 (P3)**: Depends on US1. Team policy `allowPermanent` validation comes from US2.
- **US8 (P3)**: Depends on US1 (grants, sweeper, notify). Slack message updates on revoke need US3 if it is present.

### Within Each User Story

- Tests are written first and fail before implementation
- Kinds/models before services, services before route handlers, backend before UI that consumes it
- `create.go`, `decide.go`, `approvers.go`, `home.go`, `preview.go`, `views.go`, `routes.go`, `authorizer.go`, `AccessPolicyEditor.tsx` and `sweeper.go` are touched by several stories. Tasks on the same file are sequential and never marked [P]

### Parallel Opportunities

- Setup: T002, T003, T004 and T006 in parallel after T001
- Foundational: the four kind definitions T007–T010; then T016, T019, T023, T024, T025, T027, T030 and T031 in parallel
- In each story, all tasks under *Tests* marked [P] run in parallel
- US1: T042, T043, T044, T045 and T054 in parallel; the frontend pages T060, T061, T064 and T065 in parallel once T059 and the client exist
- After US1 and US2, US3, US5 and US7 can run in parallel by different developers; US4 after US2; US6 after US5; US8 after US1

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Table tests for home derivation in pkg/services/accessrequests/routing/home_test.go"
Task: "Table tests for default approver resolution in pkg/services/accessrequests/routing/approvers_test.go"
Task: "Redaction tests in pkg/services/accessrequests/summary/summary_test.go"
Task: "Granter tests in pkg/services/accessrequests/grants/granter_test.go"
Task: "Sweeper synctest tests in pkg/services/accessrequests/sweeper/sweeper_test.go"
Task: "Integration test TestIntegrationAccessRequestsResourceLoop in pkg/tests/apis/accessrequests/requests_test.go"

# Launch independent building blocks together:
Task: "DeriveHome in pkg/services/accessrequests/routing/home.go"
Task: "ResolveApprovers in pkg/services/accessrequests/routing/approvers.go"
Task: "RequesterCard/ApproverSummary in pkg/services/accessrequests/summary/summary.go"
Task: "Rate limiter in pkg/services/accessrequests/ratelimit/ratelimit.go"
Task: "Email templates in emails/templates/access_request_*.mjml|.txt"
```

## Parallel Example: User Story 4

```bash
Task: "SSRF transport tests in pkg/services/accessrequests/oncall/safehttp/safehttp_test.go"
Task: "Provider tests in pkg/services/accessrequests/oncall/providers_test.go"
Task: "Elevation routing tests in pkg/services/accessrequests/routing/elevation_test.go"
Task: "Granter basic-role tests in pkg/services/accessrequests/grants/basicrole_test.go"
Task: "SSRF-safe client in pkg/services/accessrequests/oncall/safehttp/safehttp.go"
Task: "RequestElevationModal in public/app/features/accessrequests/RequestElevationModal.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart.md S1 and the US1 tests
5. Demo behind `accessRequests` + `[access_requests] enabled = true`. Everything stays dormant by default

### Incremental Delivery (matches research R19 PR split)

1. Setup → PR 1 (toggle + settings)
2. Foundational → PR 2 (app kinds, codegen, installer)
3. US1 + US2 backend → PR 3; US1 + US2 frontend → PR 4
4. US4 + US5 backend → PR 5, then their frontend
5. grafana/alerting `signing_secret` (external) → bump → US3 backend, then the frontend bits
6. US6, US7, US8 backend, then frontend
7. Polish: docs, e2e, OpenAPI snapshot, i18n

### Parallel Team Strategy

1. The team completes Setup + Foundational together
2. Developer A: US1 → US2 (shared core files)
3. Developer B (after US1 lands): US3 Slack, Developer C: US4 on-call/safehttp (safehttp and providers can start immediately as they are self-contained)
4. Developer D: US5 UI + settings, then US6/US7/US8

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Field constraints are canonical in data-model.md. Tasks cite `Entity.field` instead of restating them
- Use `testing/synctest` for every time-dependent test (sweeper, reminders, caches, Slack freshness). No sleeps
- Comments only explain "why", and never contain links (AGENTS.md *Comments*)
- No SQL migrations are added (plan gate G6). If a task seems to need one, stop and ask a human
- Commit after each task or logical group. Stop at each checkpoint to validate the story on its own
