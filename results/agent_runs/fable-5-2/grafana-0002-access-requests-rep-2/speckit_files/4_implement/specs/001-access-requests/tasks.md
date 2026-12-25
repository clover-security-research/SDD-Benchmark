---

description: "Task list for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but the plan's gate G2 (`AGENTS.md`: tests for new functionality) and [research R21](./research.md#r21-testing) make tests part of the work. Nobody was available to confirm, so this was decided here: each story lists its test tasks first; write them with or before the code they cover. Go tests that involve time use `testing/synctest`; frontend tests follow the `frontend-testing-strategy` skill.

**Organization**: Tasks are grouped by user story. Within a story, backend tasks come before frontend tasks, and the two groups ship as separate pull requests ([research R22](./research.md#r22-delivery)).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 … US8)
- Every task names the file or files it changes
- Field rules are not repeated in tasks. A task that implements a constrained field cites it as `data-model.md` `Entity.field`; the rule is the one written there

## Path Conventions

Existing monorepo, paths relative to the repository root:

- App SDK app (kinds): `apps/accessrequests/`
- App installer: `pkg/registry/apps/accessrequests/`
- Domain service: `pkg/services/accessrequests/` with sub-packages `api/`, `store/`, `home/`, `authority/`, `policy/`, `grants/`, `sweeper/`, `notify/`, `slack/`, `oncall/`, `egress/`
- API integration tests: `pkg/tests/api/accessrequests/`
- Frontend feature: `public/app/features/access-requests/`
- Generated frontend client: `packages/grafana-api-clients/src/clients/rtkq/accessRequests/`, wrapped in `public/app/api/clients/accessRequests/`

File names inside the new sub-packages are chosen here; the plan fixes only the package layout.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Flag, settings and empty module and package skeletons

- [X] T001 Add the flag `grafana.accessRequests` to `pkg/services/featuremgmt/registry.go` as specified in [contracts/configuration.md](./contracts/configuration.md#feature-flag) and [research R4](./research.md#r4-gating), then run `make gen-feature-toggles` and keep the generated files
- [X] T002 [P] Create `pkg/setting/setting_access_requests.go` reading every key of `[access_requests]` with the defaults, ranges and clamp-with-warning behaviour in [contracts/configuration.md](./contracts/configuration.md), add the `AccessRequests` field and the read call to `pkg/setting/setting.go`, and cover defaults and clamping in `pkg/setting/setting_access_requests_test.go`
- [X] T003 [P] Add the `[access_requests]` section to `conf/defaults.ini` and, commented out, to `conf/sample.ini`, with the keys and defaults from [contracts/configuration.md](./contracts/configuration.md)
- [X] T004 Scaffold the App SDK module `apps/accessrequests/` (`go.mod`, `Makefile`, `kinds/cue.mod/`, `kinds/config.cue`, `kinds/manifest.cue` for group `accessrequests.grafana.app` version `v0alpha1`) following `apps/shorturl/`, then run `make update-workspace` so `go.work` and the root `go.mod` include it
- [X] T005 [P] Add ownership entries for `/apps/accessrequests/`, `/pkg/registry/apps/accessrequests/`, `/pkg/services/accessrequests/`, `/pkg/tests/api/accessrequests/`, `/public/app/features/access-requests/` and the generated client directory to `.github/CODEOWNERS` (identity and access team, as for the flag owner in T001; `.github/AGENTS.md` applies)
- [X] T006 [P] Create `pkg/services/accessrequests/accessrequests.go` with the `Service` interface (create, decide, cancel, revoke, extend, policy and settings operations), the domain models mirroring [data-model.md](./data-model.md), and one `errutil` base per row of the error table in [contracts/http-api.md](./contracts/http-api.md#error-identifiers), with a single `accessrequests.notFound` base shared by every not-found case

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The three kinds, the closed app, typed storage, the service shell, route gating, the sweeper shell, metrics and logging. Every story needs these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 [P] Define the `AccessRequest` kind in `apps/accessrequests/kinds/accessrequest.cue` with the name and label scheme in [data-model.md](./data-model.md#accessrequest). Encode the types and rules of these fields from `data-model.md`: `TargetRef.kind`, `TargetRef.uid`, `HomeRef.kind`, `HomeRef.uid`, `Level` (allowed values per request kind), `AccessRequest.spec.kind`, `AccessRequest.spec.target`, `AccessRequest.spec.level`, `AccessRequest.spec.home`, `AccessRequest.spec.requester`, `AccessRequest.spec.requesterOrgMember`, `AccessRequest.spec.justification`, `AccessRequest.spec.durationSeconds`, `AccessRequest.spec.permanent`, `AccessRequest.spec.extendsGrant`, `AccessRequest.spec.context.dashboardUid`, `AccessRequest.spec.targetSummary`, `TargetSummary.title`, `TargetSummary.folderPath`, `TargetSummary.description`, `TargetSummary.tags`, `TargetSummary.dashboards`, `TargetSummary.datasource`, `TargetSummary.adminHolders`, `AccessRequest.status.state`, `AccessRequest.status.stateReason`, `AccessRequest.status.decisions`, `AccessRequest.status.requiredApprovals`, `AccessRequest.status.asked`, `AccessRequest.status.cannotBeFullyApproved`, `AccessRequest.status.announcements`, `AccessRequest.status.onCall`, `AccessRequest.status.grant`, `AccessRequest.status.timeline`, `AccessRequest.status.requesterSeenAt`, `AccessRequest.status.createdAt`, `AccessRequest.status.decidedAt`, `AccessRequest.status.closedAt`, `Decision.verdict`, `Decision.by`, `Decision.channel`, `Decision.at`, `Announcement.channel`, `Announcement.slack`, `Announcement.error`
- [X] T008 [P] Define the `AccessGrant` kind in `apps/accessrequests/kinds/accessgrant.cue` with the name and labels in [data-model.md](./data-model.md#accessgrant). Encode from `data-model.md`: `AccessGrant.spec.request`, `AccessGrant.spec.holder`, `AccessGrant.spec.subject`, `AccessGrant.spec.prior`, `AccessGrant.spec.applied`, `AccessGrant.spec.baseline`, `AccessGrant.spec.createdOrgMembership`, `AccessGrant.spec.permanent`, `AccessGrant.spec.startsAt`, `AccessGrant.status.phase`, `AccessGrant.status.expiresAt`, `AccessGrant.status.revokeRequested`, `AccessGrant.status.outcome`, `AccessGrant.status.revertAttempts`, `AccessGrant.status.lastError`, `AccessGrant.status.overdueSince`, `AccessGrant.status.reminderSentAt`, `AccessGrant.status.extendedBy`
- [X] T009 [P] Define the `ApprovalPolicy` kind in `apps/accessrequests/kinds/approvalpolicy.cue` with the naming rule in [data-model.md](./data-model.md#approvalpolicy) and an inline secure-values block ([research R14](./research.md#r14-secrets)). Encode from `data-model.md`: `ApprovalPolicy.spec.home`, `ApprovalPolicy.spec.approvers.users`, `ApprovalPolicy.spec.approvers.teams`, `ApprovalPolicy.spec.requiredApprovals`, `ApprovalPolicy.spec.defaultDurationSeconds`, `ApprovalPolicy.spec.maxDurationSeconds`, `ApprovalPolicy.spec.allowedKinds`, `ApprovalPolicy.spec.allowPermanentMembership`, `ApprovalPolicy.spec.contactPoint`, `ApprovalPolicy.spec.onCall`, `ApprovalPolicy.spec.elevation`, `ApprovalPolicy.spec.org`, `OnCallSource.type`, `OnCallSource.scheduleId`, `OnCallSource.url`, `OnCallSource.emailsPath`, `OnCallSource.headerNames`, `OnCallSource.secretsBoundTo`, `OrgSettings.enabled`, `OrgSettings.elevationEnabled`, `OrgSettings.allowIncomingCrossOrg`, `OrgSettings.slack`, `ApprovalPolicy.secure.onCallToken`, `ApprovalPolicy.secure.onCallHeader.<name>`, `ApprovalPolicy.secure.slackSigningSecret`, `ApprovalPolicy.status.changes`, `ApprovalPolicy.status.contactPointError`, `ApprovalPolicy.status.onCallError`
- [X] T010 Register the three kinds in `apps/accessrequests/kinds/manifest.cue`, run `make gen-apps`, and keep the generated code under `apps/accessrequests/pkg/apis/` (depends on T007–T009)
- [X] T011 [P] Implement `apps/accessrequests/pkg/app/authorizer.go` so that only service identities pass on every verb and every other caller is denied ([research R2](./research.md#r2-where-the-logic-lives)), with `apps/accessrequests/pkg/app/authorizer_test.go` covering a user, an org admin, a server admin and a service identity
- [X] T012 [P] Implement the admission validator in `apps/accessrequests/pkg/app/validate.go` with `apps/accessrequests/pkg/app/validate_test.go`: reject any update that changes `AccessRequest.spec` or `AccessGrant.spec` (both fixed at creation in `data-model.md`), or `ApprovalPolicy.spec.home`; enforce the bounds `data-model.md` gives for `AccessRequest.spec.justification`, `AccessRequest.spec.durationSeconds`, `AccessRequest.spec.permanent`, `ApprovalPolicy.spec.approvers.users`, `ApprovalPolicy.spec.approvers.teams`, `ApprovalPolicy.spec.requiredApprovals`, `ApprovalPolicy.spec.defaultDurationSeconds`, `ApprovalPolicy.spec.allowPermanentMembership`, and `ApprovalPolicy.spec.org` (only on `org-default`); enforce the secret-binding rule on `OnCallSource.secretsBoundTo` (stored on-call secure values are dropped when `OnCallSource.type` or `OnCallSource.url` changes without new ones)
- [X] T013 Implement `apps/accessrequests/pkg/app/app.go` wiring the kinds, the authorizer from T011 and the validator from T012 (no reconcilers, no custom routes)
- [X] T014 Add the installer `pkg/registry/apps/accessrequests/register.go` following `pkg/registry/apps/shorturl/register.go` (unified storage only, no legacy storage, not gated by the feature setting or flag), add it to `pkg/registry/apps/apps.go` and `pkg/registry/apps/wireset.go`, add the manifest to `pkg/storage/unified/resource/app_manifests.go`, and add the OpenAPI snapshot under `pkg/tests/apis/openapi_snapshots/`
- [X] T015 Implement `pkg/services/accessrequests/store/store.go` (plus one file per kind): typed create, get, list by label selector, status update conditional on `resourceVersion`, and delete for the three kinds through `pkg/services/apiserver/client.K8sHandler` under `identity.WithServiceIdentity`; conflict and already-exists are returned as distinct typed errors; unit tests in `pkg/services/accessrequests/store/store_test.go`
- [X] T016 Write `pkg/tests/api/accessrequests/storage_test.go` (`TestIntegrationAccessRequestsStorage`, with `TestMain` calling `testsuite.Run` in `pkg/tests/api/accessrequests/main_test.go`) that settles items 1 and 2 of [research "Not verified"](./research.md#not-verified--check-first-during-implementation): an all-namespace list by phase label under a service identity, and writing then decrypting an inline secure value on `ApprovalPolicy` in a default OSS install; also assert a signed-in user gets a denial on every verb for all three kinds. If item 1 fails, change `store` to list per org; if item 2 fails, stop Phase 5 and Phase 6 and escalate ([research R14](./research.md#r14-secrets)). Record both results in `specs/001-access-requests/research.md` under "Not verified"
- [X] T017 [P] Create `pkg/services/accessrequests/metrics.go` registering the seven metrics in [contracts/configuration.md](./contracts/configuration.md#metrics) through an injected `prometheus.Registerer` with `promauto.With(reg)`, label values from fixed enumerations only, following `contribute/backend/instrumentation.md`; test for duplicate registration in `pkg/services/accessrequests/metrics_test.go`
- [X] T018 [P] Create `pkg/services/accessrequests/audit.go`: one function per event in [contracts/configuration.md](./contracts/configuration.md#log-and-audit-events) that writes a constant-message entry on logger `accessrequests` with the listed keys and sends the same event to the API server's audit logger ([research R17](./research.md#r17-audit-logs-metrics)); `pkg/services/accessrequests/audit_test.go` asserts that no call path can pass justification text, secrets, tokens or response bodies
- [X] T019 Create `pkg/services/accessrequests/service.go` with `ProvideService` taking settings, store, registerer, feature client and the core services listed in plan.md's Technical Context; provide it in `pkg/server/wire_core.go` and run `make gen-go` (depends on T006, T015, T017, T018)
- [X] T020 Create `pkg/services/accessrequests/sweeper/sweeper.go` as a `registry.BackgroundService` without `IsDisabled`, ticking every `sweep_interval` under `serverlock.LockExecuteAndRelease`, running an ordered list of sweep steps (empty for now), and exposing a "first sweep done" signal; register it in `pkg/registry/backgroundsvcs/background_services.go` ([research R10](./research.md#r10-expiry-and-recovery)); `pkg/services/accessrequests/sweeper/sweeper_test.go` uses `testing/synctest` to assert ticking, single execution under the lock, and that it runs with `[access_requests] enabled = false`
- [X] T021 Create `pkg/services/accessrequests/api/api.go` and `pkg/services/accessrequests/api/errors.go`: register the `/api/access-requests` group with `routing.RouteRegister` only when `[access_requests] enabled` is on; middleware for "signed-in user, not anonymous, not a service account", for the per-request flag check answering the uniform 404, and for the 503 `accessrequests.notReady` on create and decide routes until T020's signal fires — all as in [contracts/http-api.md](./contracts/http-api.md#rules-that-apply-to-every-route). No handlers yet
- [X] T022 Test the gating in `pkg/services/accessrequests/api/api_test.go`: routes absent when the setting is off; byte-identical uniform 404 when the flag is off; 503 before the first sweep; anonymous and service-account callers refused

**Checkpoint**: The kinds exist and are closed to everyone but the service; the service starts; the sweeper ticks. Story work can begin.

---

## Phase 3: User Story 1 - Request access from a link and get a time-boxed grant (Priority: P1) 🎯 MVP

**Goal**: A user without access to a dashboard or folder (and, where the build supports it, a data source) lands on a request page, submits level, duration and justification; an approver decides in Grafana; access is applied as ordinary access and removed when the window closes. With no policy configured, the org default applies: admins of the home, one approval, instance maximum.

**Independent Test**: With one dashboard, one folder admin and one user without access: the user requests Edit for 1 hour from the dashboard link, the folder admin approves in Grafana, the user can edit the dashboard, and one hour later cannot open it any more ([quickstart scenario 1](./quickstart.md#scenario-1--request-approve-expire-user-story-1)).

### Tests for User Story 1

- [X] T023 [P] [US1] Home resolution tests in `pkg/services/accessrequests/home/home_test.go`: every row of the home table in [data-model.md](./data-model.md#homeref), a root-level dashboard, a missing target, and a caller-supplied home that differs
- [X] T024 [P] [US1] Target summary tests in `pkg/services/accessrequests/home/summary_test.go`: truncation, the folder children cap, and that a data source address loses user info, query string and fragment and no secure field is ever read
- [X] T025 [P] [US1] Authority tests in `pkg/services/accessrequests/authority/authority_test.go`: requester refused whatever their role (SC-005); org admin by baseline role allowed; approver set from Admin holders of the home including inherited and team-held Admin; authority lost between request and decision; each of the three grant-derived substitutions in [research R8](./research.md#r8-authority-and-approvers); inactive actor; actor from another org
- [X] T026 [P] [US1] Ledger tests in `pkg/services/accessrequests/grants/ledger_test.go`: apply and revert for a single grant; prior lower access restored; outside raise, lower and removal left alone with outcome `superseded`; plus a property-style test over random interleavings of grants, outside changes, revokes and expiries asserting invariants 1 and 2 of [data-model.md](./data-model.md#invariants)
- [X] T027 [P] [US1] Request state machine tests in `pkg/services/accessrequests/service_test.go` with fakes: every row of the transition table in [data-model.md](./data-model.md#states); two simultaneous decisions yield one outcome and the loser gets `stateChanged`; duplicate submission returns the first request; `unnecessary`; pending and hourly limits; pre-apply re-check failure cancels with a reason
- [X] T028 [P] [US1] Sweeper step tests with `testing/synctest` in `pkg/services/accessrequests/sweeper/expire_test.go`: revert at `expiresAt`; retry and overdue marking of a failing revert; the three outcomes for a grant stuck in `Applying`; target deleted while active; pending request cancelled when target or requester is gone or the target moved home; lapse after `pending_ttl`; overdue grants reverted in the first sweep before the readiness signal
- [X] T029 [P] [US1] API integration test `pkg/tests/api/accessrequests/requests_test.go` (`TestIntegrationAccessRequestsCoreLoop`, short-mode guard): the acceptance scenarios 1–9 of User Story 1 over HTTP, including that a third user gets a 404 byte-identical to that for a made-up UID, the requester view never contains `targetSummary` or `requester.login`, and `GET` on the approve and deny paths is not routed

### Backend implementation for User Story 1

- [X] T030 [P] [US1] Implement target lookup and home computation in `pkg/services/accessrequests/home/home.go` for dashboards and folders under a service identity, producing `HomeRef.kind` and `HomeRef.uid` as `data-model.md` defines them, validating `TargetRef.kind` and `TargetRef.uid`, and refusing a differing caller-supplied `AccessRequest.spec.home` with `accessrequests.homeMismatch`
- [X] T031 [P] [US1] Implement target summary capture in `pkg/services/accessrequests/home/summary.go` for dashboards and folders under a service identity, filling `TargetSummary.title`, `TargetSummary.folderPath`, `TargetSummary.description`, `TargetSummary.tags`, `TargetSummary.dashboards` and `TargetSummary.adminHolders` within the limits `data-model.md` gives for each
- [X] T032 [P] [US1] Implement policy resolution in `pkg/services/accessrequests/policy/resolve.go`: create `org-default` on first read with the defaults `data-model.md` gives for `ApprovalPolicy.spec.requiredApprovals`, `ApprovalPolicy.spec.defaultDurationSeconds`, `ApprovalPolicy.spec.maxDurationSeconds` and `ApprovalPolicy.spec.allowedKinds`; return the policy in force for a home following [data-model.md "Resolution"](./data-model.md#resolution), using `folder.Service.GetParents` under a service identity; tests in `pkg/services/accessrequests/policy/resolve_test.go`
- [X] T033 [US1] Implement approver resolution in `pkg/services/accessrequests/authority/approvers.go`: named approvers from the policy, otherwise Admin holders of the home from `GetPermissions` (direct users and members of teams holding Admin), org admins for the org home; requester removed; the notification cap and the org-admin top-up from [research R8](./research.md#r8-authority-and-approvers); output fills `AccessRequest.status.asked` and `AccessRequest.status.cannotBeFullyApproved` (data-model.md) (depends on T030, T032)
- [X] T034 [US1] Implement `MayDecide(ctx, request, actor)` in `pkg/services/accessrequests/authority/authority.go` exactly as [research R8](./research.md#r8-authority-and-approvers) lists it, resolving home and policy at call time and substituting baseline values for anything the actor holds through an active grant (invariant 4 in data-model.md); it is the only function in the service that answers this question (depends on T033)
- [X] T035 [P] [US1] Implement the ledger in `pkg/services/accessrequests/grants/ledger.go`: the apply and revert sequences and the baseline rule of [research R5](./research.md#r5-grant-ledger-and-revert) behind an `Applier` interface (read, set), writing `AccessGrant.spec.subject`, `AccessGrant.spec.prior`, `AccessGrant.spec.applied`, `AccessGrant.spec.baseline`, `AccessGrant.spec.startsAt`, `AccessGrant.status.phase`, `AccessGrant.status.expiresAt`, `AccessGrant.status.outcome`, `AccessGrant.status.revertAttempts`, `AccessGrant.status.lastError` and `AccessGrant.status.overdueSince` as `data-model.md` defines them, and following its phase table
- [X] T036 [US1] Implement the resource-permission applier for dashboards and folders in `pkg/services/accessrequests/grants/resource.go` using the read and write calls in the first row of the table in [research R6](./research.md#r6-applying-each-kind-of-access) (direct, managed, non-inherited entries only), with `pkg/services/accessrequests/grants/resource_test.go`
- [X] T037 [P] [US1] Implement limits in `pkg/services/accessrequests/limits.go`: the per-user hourly counter and the probe counter in `remotecache`, and the pending count by label selector ([research R16](./research.md#r16-limits-and-replay-protection)), reading `max_pending_per_user` and `max_requests_per_hour_per_user`; tests in `pkg/services/accessrequests/limits_test.go`
- [X] T038 [US1] Implement `Create` in `pkg/services/accessrequests/service.go` for `AccessRequest.spec.kind` `resource`: take `AccessRequest.spec.requester` from the session only; validate `AccessRequest.spec.target`, `AccessRequest.spec.level`, `AccessRequest.spec.justification` and `AccessRequest.spec.durationSeconds` against `data-model.md` and the policy in force; judge "grants nothing new" on effective access ([research R6](./research.md#r6-applying-each-kind-of-access)); derive the name and labels from [data-model.md](./data-model.md#accessrequest) so duplicates collide; apply T037's limits; store `AccessRequest.spec.targetSummary`; resolve approvers; set `AccessRequest.status.state`, `AccessRequest.status.requiredApprovals`, `AccessRequest.status.createdAt` and the first `AccessRequest.status.timeline` entry; emit the audit event and metric
- [X] T039 [US1] Implement `Approve` and `Deny` in `pkg/services/accessrequests/service.go`: `MayDecide`; append `Decision.verdict`, `Decision.by`, `Decision.channel` and `Decision.at` under the rules `data-model.md` gives for `AccessRequest.status.decisions`; transition per the state table with a status update conditional on `resourceVersion`; on the deciding approval run the pre-apply re-check of FR-022 (target and home unchanged, requester active, `MayDecide` for every recorded approval, policy still allows kind and duration), then the ledger apply, then set `AccessRequest.status.grant` and `AccessRequest.status.decidedAt`; refused attempts are audited (depends on T034, T035, T036, T038)
- [X] T040 [US1] Add sweep steps 1–4 of [research R10](./research.md#r10-expiry-and-recovery) in `pkg/services/accessrequests/sweeper/expire.go` and `pkg/services/accessrequests/sweeper/reconcile.go`: revert due grants and retry `Reverting` ones; resolve `Applying`; close grants whose target is gone and revert grants whose holder is disabled or deleted; cancel pending requests whose target, home or requester is gone or whose target changed home; lapse after `pending_ttl`; set `AccessRequest.status.stateReason` to the fixed codes in `data-model.md` and `AccessRequest.status.closedAt`; update the active-grant, overdue and revert-duration metrics
- [X] T041 [P] [US1] Add email templates `emails/templates/access_request_new.mjml`, `emails/templates/access_request_new.txt`, `emails/templates/access_request_update.mjml` and `emails/templates/access_request_update.txt`, build them into `public/emails/`, with no value passed through `__dangerouslyInjectHTML` ([research R15](./research.md#r15-email-and-in-app-notifications))
- [X] T042 [US1] Implement `pkg/services/accessrequests/notify/notify.go`: email to each resolved approver (approver view) on creation and to the requester (requester view) on approval, denial, expiry, cancellation and lapse through `notifications.EmailSender`; skip and log once when SMTP is off; record each delivery as `Announcement.channel` / `Announcement.error` in `AccessRequest.status.announcements` (data-model.md); a failure never blocks or undoes a state change; tests in `pkg/services/accessrequests/notify/notify_test.go` (depends on T041)
- [X] T043 [US1] Implement the two response shapes in `pkg/services/accessrequests/api/views.go`: requester view and approver view exactly as in [contracts/http-api.md](./contracts/http-api.md#get-requestsuid), chosen by the server from the caller's relationship to the request, with `asked` names only for org members, `lastingChangesWarning`, `canDecide` and `canRevoke`; tests in `pkg/services/accessrequests/api/views_test.go` assert the requester view cannot carry any `TargetSummary` field, login, email or channel identifier (SC-007)
- [X] T044 [US1] Implement handlers with `// swagger:route` annotations in `pkg/services/accessrequests/api/requests.go`: `GET /target` (rate limited, uniform 404 for every non-requestable case), `POST /requests`, `GET /requests` with `scope` `mine` and `to_decide`, `GET /requests/{uid}` (sets `AccessRequest.status.requesterSeenAt` for the requester), `POST /requests/{uid}/approve`, `POST /requests/{uid}/deny`, and `GET /inbox/count`, per [contracts/http-api.md](./contracts/http-api.md) (depends on T039, T043)
- [X] T045 [US1] Settle item 5 of [research "Not verified"](./research.md#not-verified--check-first-during-implementation) and add data source targets: a startup capability check plus the data source applier in `pkg/services/accessrequests/grants/datasource.go` (apply confirmed by read-back), the data source branch in `pkg/services/accessrequests/home/home.go`, and `TargetSummary.datasource` in `pkg/services/accessrequests/home/summary.go` as `data-model.md` restricts it; where the capability is absent the probe answers the uniform 404 ([research R7](./research.md#r7-data-source-access-in-oss)). Record the result in `specs/001-access-requests/research.md`
- [X] T046 [P] [US1] Add the "Access requests" item under *Users and access* in `pkg/services/navtree/navtreeimpl/admin.go`, shown only when the setting and flag are on, with a test in the existing navtree test file
- [X] T047 [US1] Run `make swagger-gen` so the routes from T044 are in `public/openapi3.json` and the swagger files, and check that `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden` passes unchanged

### Frontend implementation for User Story 1 (separate pull request)

- [X] T048 [US1] Add `accessRequests` to `packages/grafana-api-clients/src/scripts/generate-rtk-apis.ts`, generate `packages/grafana-api-clients/src/clients/rtkq/accessRequests/` (pattern: `migrate-to-cloud`), export it from `packages/grafana-api-clients/src/clients/rtkq/index.ts` and `packages/grafana-api-clients/package.json`, and add the wrapper `public/app/api/clients/accessRequests/index.ts`
- [X] T049 [P] [US1] Create `public/app/features/access-requests/hooks/useRequestableTarget.ts` wrapping `GET /target`, returning "not requestable" on 404 and when the flag is off (via `getFeatureFlagClient()`), with `public/app/features/access-requests/hooks/useRequestableTarget.test.ts`
- [X] T050 [US1] Create `public/app/features/access-requests/RequestAccessPage.tsx`: form with the levels and durations from the probe, justification as a plain-text field bounded by `data-model.md` `AccessRequest.spec.justification`; pending state showing how many were asked and, when present, their display names; polling every 5 seconds and redirect to `grant.targetUrl` on approval; shows only kind and identifier of the target; tests in `public/app/features/access-requests/RequestAccessPage.test.tsx`
- [X] T051 [P] [US1] Create `public/app/features/access-requests/AccessRequestPage.tsx` with `components/RequestTimeline.tsx` and `components/TargetSummaryCard.tsx`: requester view and approver view as returned by the server, Approve and Deny (sending `via: "email_link"` when opened from an email link), the lasting-changes notice, all justification and title text as text nodes; tests in `public/app/features/access-requests/AccessRequestPage.test.tsx`
- [X] T052 [P] [US1] Create `public/app/features/access-requests/AccessRequestsInboxPage.tsx` with "My requests" and "To decide" tabs, state filter and unread indicator from `GET /inbox/count`; tests in `public/app/features/access-requests/AccessRequestsInboxPage.test.tsx`
- [X] T053 [US1] Add the flag-gated routes `/access-requests`, `/access-requests/new` and `/access-requests/:uid` to `public/app/routes/routes.tsx`
- [X] T054 [P] [US1] In `public/app/features/dashboard/containers/DashboardPageError.tsx`, call the probe on any load failure of an existing route (item 7 of research "Not verified") and render `RequestAccessPage` when it answers yes; otherwise render exactly what is rendered today; extend the existing test file
- [X] T055 [P] [US1] In `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx`, add an error branch for a failed folder fetch that calls the probe and renders `RequestAccessPage`, falling back to today's behaviour on 404; extend the existing test file
- [X] T056 [P] [US1] In `public/app/features/datasources/components/EditDataSource.tsx` and `public/app/features/datasources/components/DataSourceLoadError.tsx`, call the probe on load failure and render `RequestAccessPage` when it answers yes; extend the existing tests
- [X] T057 [US1] Run `make i18n-extract` so the `access-requests.*` keys are in `public/locales/en-US/grafana.json`, then `pnpm typecheck` and `pnpm lint`
- [X] T058 [US1] Add the User Story 1 journey to `e2e-playwright/various-suite/access-requests.spec.ts` (request from a dashboard link, approve as folder admin, page advances, access expires)

**Checkpoint**: User Story 1 works end to end with the org default policy. This is the MVP.

---

## Phase 4: User Story 2 - Owners set the approval policy for what they own (Priority: P2)

**Goal**: Admins of a folder, team or data source, and org admins, view and edit the home's approval policy: approvers, one or two approvals, default and maximum duration, allowed kinds, contact point. Subfolders inherit.

**Independent Test**: Set a folder policy with two required approvals and a 2-hour maximum; a 4-hour request is refused, one approval leaves the request pending, a second approval from a different person grants access ([quickstart scenario 2](./quickstart.md#scenario-2--policy-with-two-approvals-and-a-maximum-user-story-2)).

**Depends on**: User Story 1

### Tests for User Story 2

- [X] T059 [P] [US2] Policy validation and edit-rule tests in `pkg/services/accessrequests/policy/validate_test.go`: every 400 and 403 case listed for `PUT /policies` in [contracts/http-api.md](./contracts/http-api.md#put-policieshomekindhomeuid) except the on-call ones; a folder admin cannot change `elevation`; a folder admin cannot change approvers or allowed kinds while elevation is enabled
- [X] T060 [P] [US2] `MayManage` tests in `pkg/services/accessrequests/authority/manage_test.go`: Admin on the home through ordinary access allowed; Admin held only through an active grant refused (FR-014); org admin allowed; `org` home only for org admins; 403 when the caller can see the home and uniform 404 when they cannot
- [X] T061 [P] [US2] API integration test `pkg/tests/api/accessrequests/policies_test.go` (`TestIntegrationAccessRequestsPolicies`): acceptance scenarios 1–6 and 8 of User Story 2, quickstart scenario 2 step 9 (a named approver who is the requester), stale `version` gives 409, and a policy changed while a request is pending is the one applied at decision time

### Backend implementation for User Story 2

- [X] T062 [US2] Implement `MayManage(ctx, home, actor)` in `pkg/services/accessrequests/authority/manage.go` with the same grant-derived substitution as `MayDecide` ([research R8](./research.md#r8-authority-and-approvers))
- [X] T063 [US2] Implement policy validation and edit rules in `pkg/services/accessrequests/policy/validate.go` for `ApprovalPolicy.spec.home`, `ApprovalPolicy.spec.approvers.users`, `ApprovalPolicy.spec.approvers.teams`, `ApprovalPolicy.spec.requiredApprovals`, `ApprovalPolicy.spec.defaultDurationSeconds`, `ApprovalPolicy.spec.maxDurationSeconds`, `ApprovalPolicy.spec.allowedKinds`, `ApprovalPolicy.spec.allowPermanentMembership`, `ApprovalPolicy.spec.contactPoint` and `ApprovalPolicy.spec.elevation` as `data-model.md` defines each, plus the org-admin-only rules of [research R9](./research.md#r9-role-elevation); unknown users and teams are refused; the contact point is accepted only if `ReceiverAccess.AuthorizeReadByUID` passes for the saving user
- [X] T064 [US2] Implement policy get, save and delete in `pkg/services/accessrequests/policy/policy.go`: save conditional on `version`; append to `ApprovalPolicy.status.changes` (data-model.md) with field names only and emit the policy-changed audit event (FR-035); delete returns the home to the inherited policy and is refused for `org`
- [X] T065 [US2] Implement `GET`, `PUT` and `DELETE /policies/{homeKind}/{homeUid}` in `pkg/services/accessrequests/api/policies.go` per [contracts/http-api.md](./contracts/http-api.md#policies), including `own`, `inheritedFrom`, `instanceMaxDurationSeconds`, `canEditElevation`, `canEditApprovers` and `secureFields` (names only); then run `make swagger-gen`
- [X] T066 [US2] Enforce the policy in `pkg/services/accessrequests/service.go`: `accessrequests.durationTooLong` with the maximum in `data`; a kind not in `ApprovalPolicy.spec.allowedKinds` is refused on create and absent from the probe; two approvals from two different people when `ApprovalPolicy.spec.requiredApprovals` says so; `AccessRequest.status.requiredApprovals` re-evaluated at each decision (data-model.md)

### Frontend implementation for User Story 2 (separate pull request)

- [X] T067 [US2] Regenerate `packages/grafana-api-clients/src/clients/rtkq/accessRequests/` for the policy endpoints and create `public/app/features/access-requests/ApprovalPolicyDrawer.tsx` (approvers picker, required approvals, durations bounded by `instanceMaxDurationSeconds`, allowed kinds, contact point picker, elevation control read-only unless `canEditElevation`, approvers read-only unless `canEditApprovers`, inherited-policy notice, remove own policy) with `public/app/features/access-requests/ApprovalPolicyDrawer.test.tsx`
- [X] T068 [P] [US2] Add "Approval policy" beside "Manage permissions" in `public/app/features/browse-dashboards/components/FolderActionsButton.tsx`, flag-gated, opening the drawer; extend the existing test
- [X] T069 [P] [US2] Add an "Approval policy" tab to data source pages in `public/app/features/datasources/state/navModel.ts`, flag-gated, rendering the policy editor
- [X] T070 [P] [US2] Add an "Approval policy" tab to team pages in `public/app/features/teams/state/navModel.ts` and `public/app/features/teams/TeamPages.tsx`, flag-gated, rendering the policy editor
- [X] T071 [US2] Show the stated maximum on a `durationTooLong` refusal and the "cannot currently be fully approved" notice in `public/app/features/access-requests/RequestAccessPage.tsx`; show approval progress (1 of 2) in `public/app/features/access-requests/AccessRequestPage.tsx`; run `make i18n-extract`
- [X] T072 [US2] Add the User Story 2 journey to `e2e-playwright/various-suite/access-requests.spec.ts` (two approvals, maximum duration)

**Checkpoint**: Stories 1 and 2 work; owners control who approves and for how long.

---

## Phase 5: User Story 3 - On-call responders are let in immediately (Priority: P3)

**Goal**: A policy names an on-call source. A requester who is on call right now is approved without a human, recorded as "On-call schedule". Role elevation requests (Editor, Admin) are supported, decided by org admins or by a policy on which an org admin enabled elevation.

**Independent Test**: With an on-call source on a folder policy and elevation enabled by an org admin: a user on the schedule requests Editor for 2 hours and holds it within a minute with no human involved; a user not on the schedule waits for a human; after 2 hours the first user has their previous role ([quickstart scenario 3](./quickstart.md#scenario-3--on-call-automatic-approval-user-story-3)).

**Depends on**: User Stories 1 and 2, and a pass on item 2 in T016

### Tests for User Story 3

- [X] T073 [P] [US3] Egress guard tests in `pkg/services/accessrequests/egress/egress_test.go` against local listeners: each refused address class in [contracts/oncall-sources.md](./contracts/oncall-sources.md#outbound-call-rules-all-types) including IPv4-mapped forms and the server's own addresses; a name that resolves to a refused address; a redirect to a refused address; the redirect cap; headers dropped on host change; environment proxy ignored; timeout; oversize body; allow-listed host, `host:port` and CIDR
- [X] T074 [P] [US3] On-call tests in `pkg/services/accessrequests/oncall/oncall_test.go`: recorded-response tests for PagerDuty, Opsgenie US and EU and Grafana IRM; custom path yielding a string, a list of strings and neither; every failure class yields no match and a fixed error code; cache reuse per policy version and no caching of failures; the three matching conditions of FR-041 (unverified address, address shared as another user's email or login, case-insensitive match)
- [X] T075 [P] [US3] Elevation rule tests in `pkg/services/accessrequests/policy/elevation_test.go` and `pkg/services/accessrequests/grants/orgrole_test.go`: folder home only if the requester can view the folder; folder without elevation enabled falls to the org default and org admins only; a subfolder's own policy starts with elevation disabled; overlapping Editor and Admin grants end at the original role in either order; a role lowered during the window is not raised (SC-004); `org.ErrLastOrgAdmin` leaves the grant `Reverting` and overdue; externally synced role refused
- [X] T076 [P] [US3] API integration test `pkg/tests/api/accessrequests/oncall_test.go` (`TestIntegrationAccessRequestsOnCall`) with a local HTTP server as custom source: acceptance scenarios 1–9 of User Story 3, that secrets are never returned by policy read or test-source, that changing `type` or `url` drops stored secrets, the test-source rate limit, and a measurement of how fast a changed org role reaches an already signed-in user (item 4 of research "Not verified")

### Backend implementation for User Story 3

- [X] T077 [P] [US3] Implement the guarded HTTP client in `pkg/services/accessrequests/egress/egress.go`: address check in `net.Dialer.Control`, scheme rule, redirect rule, no proxy, timeout and size bounds, and the `oncall_allowed_endpoints` allow-list, all per [contracts/oncall-sources.md](./contracts/oncall-sources.md#outbound-call-rules-all-types); expose a save-time check that refuses a URL without making a call
- [X] T078 [P] [US3] Implement the source interface `OnCallEmails(ctx, policy)` and the provider sources in `pkg/services/accessrequests/oncall/pagerduty.go`, `pkg/services/accessrequests/oncall/opsgenie.go` and `pkg/services/accessrequests/oncall/irm.go` per the table in [contracts/oncall-sources.md](./contracts/oncall-sources.md#source-types), each calling out only through T077's client; `OnCallSource.type` and `OnCallSource.scheduleId` as in `data-model.md`; `grafana_irm` unavailable while `irm_api_url` is empty
- [X] T079 [P] [US3] Implement the custom source in `pkg/services/accessrequests/oncall/custom.go` using `OnCallSource.url`, `OnCallSource.emailsPath` and `OnCallSource.headerNames` (data-model.md) with `github.com/PaesslerAG/jsonpath`, sending only what [contracts/oncall-sources.md](./contracts/oncall-sources.md#custom-endpoint) lists
- [X] T080 [US3] Implement requester matching and the answer cache in `pkg/services/accessrequests/oncall/match.go`: the three conditions of [contracts/oncall-sources.md](./contracts/oncall-sources.md#matching-a-requester) with the verified-email rule from [research R13](./research.md#r13-on-call-sources-and-outbound-calls); cache keyed by policy and policy version for `oncall_cache_ttl`; failures counted in the lookup-failure metric
- [X] T081 [US3] Extend `pkg/services/accessrequests/policy/validate.go`, `pkg/services/accessrequests/policy/policy.go` and `pkg/services/accessrequests/api/policies.go` for the on-call source: validate `ApprovalPolicy.spec.onCall` and the `OnCallSource` fields as `data-model.md` defines them; write `ApprovalPolicy.secure.onCallToken` and `ApprovalPolicy.secure.onCallHeader.<name>` from the `secure` body and never return them; maintain `OnCallSource.secretsBoundTo` and drop stored secrets when type or URL changes without new ones (FR-034); refuse a custom URL outside the egress rules with `accessrequests.endpointNotAllowed` without calling; allow `elevation.enabled` only with named approvers or an on-call source; record failures in `ApprovalPolicy.status.onCallError`
- [X] T082 [US3] Implement `POST /policies/{homeKind}/{homeUid}/test-oncall` in `pkg/services/accessrequests/api/policies.go` per [contracts/http-api.md](./contracts/http-api.md#post-policieshomekindhomeuidtest-oncall): stored secrets used only when type and URL equal the saved ones, cache bypassed, fixed error codes, bounded `responseSample` for `custom` only, per-user-and-policy rate limit through `pkg/services/accessrequests/limits.go`
- [X] T083 [US3] Extract the "role is externally synced" check from `pkg/api/login.go` into an exported helper with no change in behaviour, and use it from `pkg/api/login.go`, `pkg/api/org_users.go`, `pkg/api/user.go` and the access requests service ([research R6](./research.md#r6-applying-each-kind-of-access))
- [X] T084 [US3] Implement the org-role applier in `pkg/services/accessrequests/grants/orgrole.go` using the third row of the table in [research R6](./research.md#r6-applying-each-kind-of-access), clearing the user's permission cache after each change, and, if T076's measurement exceeds a few seconds, invalidating the session's cached identity on apply and revert
- [X] T085 [US3] Implement the elevation rules in `pkg/services/accessrequests/policy/elevation.go` and `pkg/services/accessrequests/home/home.go`: home from `AccessRequest.spec.context.dashboardUid` only when the requester passes `folders:read` on that folder, otherwise the org; a folder policy without `ApprovalPolicy.spec.elevation` enabled hands the request to the org default policy and org admins only; `MayDecide` in `pkg/services/accessrequests/authority/authority.go` applies the same rule (FR-013)
- [X] T086 [US3] Extend `Create` in `pkg/services/accessrequests/service.go` for `AccessRequest.spec.kind` `elevation` (levels from `data-model.md` `Level`; refused when `OrgSettings.elevationEnabled` is off, when the role is externally synced, or when no higher role exists) and add the on-call step for every kind the policy allows: lookup bounded at 5 seconds, on a match record a decision with the system actor and channel `oncall`, run the same pre-apply re-check and apply, fill `AccessRequest.status.onCall` (data-model.md), and on failure add the `oncall_check_failed` timeline entry and continue to human approvers
- [X] T087 [US3] Implement `GET /elevation` in `pkg/services/accessrequests/api/requests.go` per [contracts/http-api.md](./contracts/http-api.md#get-elevation), then run `make swagger-gen`

### Frontend implementation for User Story 3 (separate pull request)

- [X] T088 [US3] Regenerate the client and add the on-call section to `public/app/features/access-requests/ApprovalPolicyDrawer.tsx`: source type, schedule or URL and path, header names, write-only secret fields shown as "configured" from `secureFields`, a notice that changing type or URL clears stored secrets, **Test source** with result and bounded sample, and the last `onCallError`; extend `ApprovalPolicyDrawer.test.tsx`
- [X] T089 [P] [US3] Add the flag-gated "Request elevation" action to `public/app/features/dashboard-scene/scene/new-toolbar/Actions.tsx`, offered only when `GET /elevation` answers 200, opening `/access-requests/new` with the dashboard as context; extend the existing test
- [X] T090 [US3] Support elevation in `public/app/features/access-requests/RequestAccessPage.tsx` (role choice from `GET /elevation`) and show "On-call schedule" decisions and the failed on-call check in `public/app/features/access-requests/components/RequestTimeline.tsx`; add tests; run `make i18n-extract`

**Checkpoint**: On-call responders get access in under a minute; nobody else's path changes.

---

## Phase 6: User Story 4 - Approve or deny from Slack (Priority: P4)

**Goal**: A request is posted once to the policy's Slack contact point. Where the org has a signing secret and the integration has a bot token, the message has Approve and Deny buttons; a verified click by an entitled approver decides the request. Otherwise the message links to the request page.

**Independent Test**: An approver clicks Approve and the request is approved as that Grafana user with channel "Slack"; a click by a channel member who is not an approver changes nothing; a forged call gets an empty 401 ([quickstart scenario 4](./quickstart.md#scenario-4--slack-user-story-4)).

**Depends on**: User Stories 1 and 2, and a pass on item 2 in T016

### Tests for User Story 4

- [X] T091 [P] [US4] Verification tests in `pkg/services/accessrequests/slack/verify_test.go` with `testing/synctest`: each of the six checks in [contracts/slack-interactivity.md](./contracts/slack-interactivity.md#verification--all-before-the-payload-is-parsed) in order; every 401 has the same empty body whether or not the named request exists; a replay within 10 minutes; a stale timestamp; the payload is not parsed before check 6 passes
- [X] T092 [P] [US4] Message builder tests in `pkg/services/accessrequests/slack/message_test.go`: the three message variants; justification and titles containing markup, links, `@here`, `<!channel>` and over-long text come out inert and cut to the contract's limits; outcome lines for every state
- [X] T093 [P] [US4] API integration test `pkg/tests/api/accessrequests/slack_test.go` (`TestIntegrationAccessRequestsSlack`) with a fake Slack API: acceptance scenarios 1–6 of User Story 4; the SC-006 case (caller knows request UID, channel and approver emails but not the secret); a payload naming a request from another org or another message; the requester clicking their own request; an email matching two Grafana users; `user.email` in the payload ignored

### Backend implementation for User Story 4

- [X] T094 [US4] Settle item 6 of [research "Not verified"](./research.md#not-verified--check-first-during-implementation) from the Slack API documentation, then implement the Web API client in `pkg/services/accessrequests/slack/client.go` (`chat.postMessage`, `chat.update`, `users.info`, `auth.test`, webhook post) talking only to `https://slack.com/api`, with the bot token read from the contact point through `notifier.ReceiverService.GetReceiver` with `decrypt=true` under a service identity. Record the confirmed field names and scopes in `specs/001-access-requests/research.md`
- [X] T095 [P] [US4] Implement the message builder in `pkg/services/accessrequests/slack/message.go` per [contracts/slack-interactivity.md](./contracts/slack-interactivity.md#outbound-the-request-message): content limited to what approvers may see, `plain_text` for requester- and resource-derived text, escaping where `mrkdwn` is unavoidable, the button and block identifiers, and the outcome update
- [X] T096 [US4] Implement `GET` and `PUT /settings` in `pkg/services/accessrequests/api/settings.go`, org admins only, limited in this story to the Slack part of [contracts/http-api.md](./contracts/http-api.md#org-settings): store `ApprovalPolicy.secure.slackSigningSecret` on `org-default`, generate `hookId` into `OrgSettings.slack` (data-model.md) when the secret is set, return `slack.configured` and `interactivityUrl`, never the secret; then run `make swagger-gen`
- [X] T097 [US4] Announce and update in `pkg/services/accessrequests/notify/notify.go`: post exactly one message per request to the policy's contact point; buttons only when the org has a signing secret and the integration has a bot token; store `Announcement.slack` (data-model.md) with team, channel, timestamp, `interactive` and `updatable`; update the message and remove buttons on every later state change from any channel; record failures in `Announcement.error` and `ApprovalPolicy.status.contactPointError` without affecting the request; return `contactPoint.buttons` in the policy response
- [X] T098 [US4] Implement inbound verification in `pkg/services/accessrequests/slack/verify.go`: per-IP token bucket, body cap, `hookId` lookup, timestamp window, constant-time HMAC over the raw body, and single-use nonce in `remotecache`, counting each rejection in `grafana_access_requests_slack_rejected_total` with its reason and logging it
- [X] T099 [US4] Implement `POST /slack/actions/{hookId}` in `pkg/services/accessrequests/api/slack.go` (no session, no CSRF) and the handling steps 1–7 of [contracts/slack-interactivity.md](./contracts/slack-interactivity.md#handling-a-verified-call) in `pkg/services/accessrequests/slack/handler.go`: bind the click to a request in the hook's org whose `Announcement.slack` matches the payload; identify the clicker only by `users.info` on `user.id`; match to exactly one active Grafana user with a verified email; call `MayDecide`; record the decision with `Decision.channel` `slack` through the same service method as the web path; answer the clicker ephemerally through `response_url`

### Frontend implementation for User Story 4 (separate pull request)

- [X] T100 [US4] Regenerate the client and create `public/app/features/access-requests/OrgSettingsPage.tsx` with the Slack section only (write-only signing secret, "configured" state, interactivity URL with copy, remove), add its route to `public/app/routes/routes.tsx`, with `public/app/features/access-requests/OrgSettingsPage.test.tsx`
- [X] T101 [P] [US4] In `public/app/features/access-requests/ApprovalPolicyDrawer.tsx`, show beside the contact point whether its messages will carry buttons or a link (`contactPoint.buttons`) and the last `contactPointError`; show channel "Slack" on decisions in `public/app/features/access-requests/components/RequestTimeline.tsx`; add tests; run `make i18n-extract`

**Checkpoint**: Approvers can decide from Slack; unverifiable calls change nothing.

---

## Phase 7: User Story 5 - Ask to join a team (Priority: P5)

**Goal**: A user who can see a team requests membership from the team's page; team admins (or the team policy's approvers) decide; membership is permanent or time-boxed according to the policy.

**Independent Test**: A user requests membership of a team whose policy allows permanent membership; a team admin approves; the user is a Member and stays one. With a time-boxed policy the membership ends with the window ([quickstart scenario 5](./quickstart.md#scenario-5--team-membership-user-story-5)).

**Depends on**: User Stories 1 and 2

### Tests for User Story 5

- [X] T102 [P] [US5] Team applier tests in `pkg/services/accessrequests/grants/team_test.go`: add and remove membership; revert only when still a plain, non-external Member; a member promoted to team admin during the window is left alone; a permanent grant is never swept
- [X] T103 [P] [US5] API integration test `pkg/tests/api/accessrequests/teams_test.go` (`TestIntegrationAccessRequestsTeams`): acceptance scenarios 1–4 of User Story 5; a team the caller cannot see gives the uniform 404; a provisioned or externally synced team gives the uniform 404; `permanent` refused when the policy does not allow it; team membership revert from the sweeper with `kubernetesTeamsRedirect` on (item 3 of research "Not verified")

### Backend implementation for User Story 5

- [X] T104 [US5] Settle item 3 of [research "Not verified"](./research.md#not-verified--check-first-during-implementation), then implement the team-membership applier in `pkg/services/accessrequests/grants/team.go` behind an interface that accepts a loopback client, using the second row of the table in [research R6](./research.md#r6-applying-each-kind-of-access). If reverts from the background job fail under `kubernetesTeamsRedirect`, this story is blocked for release until they pass. Record the result in `specs/001-access-requests/research.md`
- [X] T105 [US5] Add the team branch to `pkg/services/accessrequests/home/home.go` and `pkg/services/accessrequests/home/summary.go`: a team is a target only for callers who can already see it, its home is the team, and provisioned or externally synced teams are not requestable
- [X] T106 [US5] Extend `Create`, the probe and the ledger for `AccessRequest.spec.kind` `team` in `pkg/services/accessrequests/service.go`, `pkg/services/accessrequests/api/requests.go` and `pkg/services/accessrequests/grants/ledger.go`: `AccessRequest.spec.permanent` accepted only as `data-model.md` allows and tied to `ApprovalPolicy.spec.allowPermanentMembership`; a permanent grant sets `AccessGrant.spec.permanent` and has no `AccessGrant.status.expiresAt`; the probe returns `permanentAllowed`; team memberships joined through an active time-boxed grant are ignored by `MayDecide`

### Frontend implementation for User Story 5 (separate pull request)

- [X] T107 [US5] In `public/app/features/teams/TeamPages.tsx`, offer "Request membership" to non-members when the probe answers yes, and render `RequestAccessPage` on a team load failure when the probe answers yes; extend the existing tests
- [X] T108 [P] [US5] Support team requests in `public/app/features/access-requests/RequestAccessPage.tsx` (duration or "Permanent" when `permanentAllowed`) and add the "Allow permanent membership" control for team homes to `public/app/features/access-requests/ApprovalPolicyDrawer.tsx`; add tests; run `make i18n-extract`

**Checkpoint**: Team membership goes through the same loop as resource access.

---

## Phase 8: User Story 6 - Reminder, extension and early revoke (Priority: P6)

**Goal**: The holder is reminded 15 minutes before a grant ends and can ask for an extension, which goes through approval and moves the existing grant's end time. Approvers and org admins can revoke any active grant. Requesters can cancel their pending requests.

**Independent Test**: With an active 1-hour grant: the holder gets the reminder at 45 minutes, requests an extension, an approver approves and the end time moves; an approver then revokes and access is gone within a minute ([quickstart scenario 6](./quickstart.md#scenario-6--reminder-extension-revoke-user-story-6)).

**Depends on**: User Story 1

### Tests for User Story 6

- [X] T109 [P] [US6] Tests with `testing/synctest` in `pkg/services/accessrequests/sweeper/remind_test.go` and `pkg/services/accessrequests/service_extend_test.go`: reminder sent once at 15 minutes and immediately for shorter windows; extension moves the end time and never beyond approval time plus policy maximum; denied or undecided extension leaves the original end; the holder cannot approve their own extension; an on-call match approves an extension; revoke by an approver and by an org admin, not by the holder; revoke with a failing revert stays `Reverting`; cancel only by the requester and only while pending
- [X] T110 [P] [US6] API integration test `pkg/tests/api/accessrequests/lifecycle_test.go` (`TestIntegrationAccessRequestsLifecycle`): acceptance scenarios 1–5 of User Story 6 over HTTP, including that revoke still works for an org admin with the flag off

### Backend implementation for User Story 6

- [X] T111 [P] [US6] Add `emails/templates/access_grant_expiring.mjml` and `emails/templates/access_grant_expiring.txt` and build them into `public/emails/`
- [X] T112 [US6] Add sweep step 5 in `pkg/services/accessrequests/sweeper/remind.go`: remind the holder in the inbox and by email, once, guarded by `AccessGrant.status.reminderSentAt` (data-model.md), and send the same reminder at approval when the window is shorter than 15 minutes (FR-030)
- [X] T113 [US6] Implement `Extend` in `pkg/services/accessrequests/service.go`: a new request with `AccessRequest.spec.extendsGrant` validated as `data-model.md` requires, subject to every rule of a new request; on approval move `AccessGrant.status.expiresAt` within its `data-model.md` bound, append to `AccessGrant.status.extendedBy`, create no second grant, and close the extension request together with the grant it extended
- [X] T114 [US6] Implement `Revoke` and `Cancel` in `pkg/services/accessrequests/service.go`: revoke requires `MayDecide` or org admin and refuses the holder, sets `AccessGrant.status.revokeRequested` (data-model.md), reverts at once and leaves a failed revert to the sweeper, ending in `Revoked` with who revoked it; cancel is requester-only and pending-only; both notify the requester and update any Slack message
- [X] T115 [US6] Implement `POST /requests/{uid}/cancel`, `POST /requests/{uid}/revoke` (kept available to org admins when the flag or org switch is off) and `POST /requests/{uid}/extend` in `pkg/services/accessrequests/api/requests.go` per [contracts/http-api.md](./contracts/http-api.md), then run `make swagger-gen`

### Frontend implementation for User Story 6 (separate pull request)

- [X] T116 [US6] Regenerate the client and add Cancel (requester, pending), Revoke (`canRevoke`), Extend (holder, grant active), the "ending" state for a grant in `Reverting`, and the remaining time to `public/app/features/access-requests/AccessRequestPage.tsx`; extend its tests
- [X] T117 [P] [US6] Show expiring grants with an Extend action in `public/app/features/access-requests/AccessRequestsInboxPage.tsx`; extend its tests; run `make i18n-extract`

**Checkpoint**: Time-boxing has no cliff edge, and owners have a kill switch.

---

## Phase 9: User Story 7 - Request access to something in another org (Priority: P7)

**Goal**: When the operator and the owning org allow it, a signed-in user can request resource access to a dashboard, folder or data source in an org they are not a member of. On approval they join that org with role `None` plus the requested access; the membership is removed again on revert if the grant created it and nothing else depends on it.

**Independent Test**: On an instance with two orgs, a member of org A only requests View on a dashboard in org B; an org B folder admin approves; the user can switch to org B and open only that dashboard; after expiry they are no longer a member of org B ([quickstart scenario 7](./quickstart.md#scenario-7--cross-org-user-story-7)).

**Depends on**: User Story 1

### Tests for User Story 7

- [X] T118 [P] [US7] Cross-org tests in `pkg/services/accessrequests/home/crossorg_test.go` and `pkg/services/accessrequests/grants/orgmembership_test.go`: `orgId` given; identifier in exactly one other org; identifier in two other orgs gives not-found; the candidate-org cap; operator switch off; org incoming switch off; membership removed on revert only under all conditions of FR-046 (flag set, role still `None`, no other grant, no managed permission, no team membership); team and elevation kinds refused for non-members
- [X] T119 [P] [US7] API integration test `pkg/tests/api/accessrequests/crossorg_test.go` (`TestIntegrationAccessRequestsCrossOrg`): acceptance scenarios 1–5 of User Story 7; the request is stored in the owning org; the requester view shows the org name but no `asked` names; a non-member never receives a `TargetSummary` field

### Backend implementation for User Story 7

- [X] T120 [US7] Implement cross-org target resolution in `pkg/services/accessrequests/home/crossorg.go` per [research R19](./research.md#r19-cross-org): gated by `allow_cross_org_requests` and `OrgSettings.allowIncomingCrossOrg` (data-model.md), `orgId` from the link or a single match among the capped candidate orgs, uniform 404 otherwise; the probe in `pkg/services/accessrequests/api/requests.go` returns `org` only for such targets
- [X] T121 [US7] Implement the org-membership step in `pkg/services/accessrequests/grants/orgmembership.go` using the fourth row of the table in [research R6](./research.md#r6-applying-each-kind-of-access): add the holder with role `None` before the resource apply and set `AccessGrant.spec.createdOrgMembership` (data-model.md); on revert run the "no other access" check first and never set `ShouldDeleteOrphanedUser`
- [X] T122 [US7] Extend `Create`, `MayDecide` and the views for non-member requesters in `pkg/services/accessrequests/service.go`, `pkg/services/accessrequests/authority/authority.go` and `pkg/services/accessrequests/api/views.go`: store the request in the owning org with `AccessRequest.spec.requesterOrgMember` false (data-model.md); accept only kind `resource`; `GET /requests` with `scope=mine` lists the caller's requests across orgs; omit `asked` names and deciders' names for non-members

### Frontend implementation for User Story 7 (separate pull request)

- [X] T123 [US7] Pass `orgId` from the link through `public/app/features/access-requests/hooks/useRequestableTarget.ts` and the dashboard, folder and data source error hooks from T054–T056; show the owning org's name on `public/app/features/access-requests/RequestAccessPage.tsx`; after approval, switch to the owning org before redirecting to the target; add tests; run `make i18n-extract`

**Checkpoint**: Multi-org instances can use the feature across orgs when both switches allow it.

---

## Phase 10: User Story 8 - Org admins and operators stay in control (Priority: P8)

**Goal**: Org admins turn the feature or role elevation off for their org, set the org default policy, see every request and active grant in their org, and decide or revoke any of them except their own. Operator settings behave as documented; switching off never stops grants from being reverted.

**Independent Test**: An org admin disables role elevation; the elevation action disappears and a direct attempt is refused, while existing elevation grants still end on time ([quickstart scenario 8](./quickstart.md#scenario-8--switches-and-recovery-user-story-8-fr-025-fr-051)).

**Depends on**: User Story 1; scenario 3 also needs User Story 3

### Tests for User Story 8

- [X] T124 [P] [US8] Tests with `testing/synctest` in `pkg/services/accessrequests/sweeper/switches_test.go`: each row of the "Behaviour when switched off" table in [contracts/configuration.md](./contracts/configuration.md#behaviour-when-switched-off); retention purge removes only terminal requests older than `retention` and never a grant not yet reverted
- [X] T125 [P] [US8] API integration test `pkg/tests/api/accessrequests/admin_test.go` (`TestIntegrationAccessRequestsAdmin`): acceptance scenarios 1–4 of User Story 8; `scope=org` refused for non-admins; `grants=active` filter; an overdue revert is visible to org admins; an org admin cannot decide their own request; restart with an overdue grant reverts it before create answers anything but 503

### Backend implementation for User Story 8

- [X] T126 [US8] Extend `GET` and `PUT /settings` in `pkg/services/accessrequests/api/settings.go` with `OrgSettings.enabled`, `OrgSettings.elevationEnabled` and `OrgSettings.allowIncomingCrossOrg` (data-model.md), `crossOrgAllowedByOperator` and `instance.maxGrantDurationSeconds`; emit the org-settings-changed audit event; then run `make swagger-gen`
- [X] T127 [US8] Enforce the org switch in `pkg/services/accessrequests/api/api.go` (uniform 404 for every route except revoke by org admins) and cancel the org's pending requests when `OrgSettings.enabled` is set to false; extend sweep step 4 in `pkg/services/accessrequests/sweeper/reconcile.go` to cancel pending requests with reason `feature_disabled` when the setting, the flag or the org switch is off, while reverts continue
- [X] T128 [US8] Add `scope=org`, the repeatable `state` filter, `grants=active`, `limit` and `continue` to `GET /requests` in `pkg/services/accessrequests/api/requests.go`, and `grant.overdue` in the approver view in `pkg/services/accessrequests/api/views.go`
- [X] T129 [US8] Add sweep step 6 in `pkg/services/accessrequests/sweeper/purge.go`: delete terminal requests and their grants older than `[access_requests] retention`, per [data-model.md "Retention"](./data-model.md#retention)

### Frontend implementation for User Story 8 (separate pull request)

- [X] T130 [US8] Regenerate the client and complete `public/app/features/access-requests/OrgSettingsPage.tsx`: feature switch with a notice that pending requests are cancelled and grants still end on time, elevation switch, incoming cross-org switch (disabled with an explanation when the operator has it off), the instance ceiling, and a link to edit the org default policy in `ApprovalPolicyDrawer`; extend its tests
- [X] T131 [P] [US8] Add the org-admin "All requests" and "Active grants" views with state filter, paging and an overdue-revert indicator to `public/app/features/access-requests/AccessRequestsInboxPage.tsx`; extend its tests; run `make i18n-extract`

**Checkpoint**: All eight stories work; every switch is safe to turn at any time.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Work that spans stories, and the final checks

- [X] T132 Call the service from the user delete and disable handlers in `pkg/api/admin_users.go`, next to the existing clean-up calls, so pending requests are cancelled and grants reverted at once ([research R20](./research.md#r20-things-that-disappear-while-a-request-or-grant-is-open)); extend the existing handler tests
- [X] T133 [P] Add `pkg/tests/api/accessrequests/negative_test.go` (`TestIntegrationAccessRequestsZeroCriteria`) with one negative test per "zero" success criterion across every channel built: SC-005 (self-approval by web, Slack and extension; elevation under a policy no org admin enabled), SC-006 (unverified Slack calls), SC-007 (every route called as a user without access returns no `TargetSummary` field, title, path, owner login or email)
- [X] T134 [P] Add a text-safety test `public/app/features/access-requests/textSafety.test.tsx` rendering a justification and titles containing HTML, links and mentions on the request page, inbox and policy drawer and asserting they appear as literal text; add the matching email assertion to `pkg/services/accessrequests/notify/notify_test.go`
- [X] T135 [P] Write user documentation in `docs/sources/administration/access-requests/_index.md` (requesting, deciding, policies, on-call sources, Slack setup from [contracts/slack-interactivity.md](./contracts/slack-interactivity.md#setting-it-up-org-admin), the lasting-changes limitation) following `docs/AGENTS.md`
- [X] T136 [P] Document `[access_requests]`, the flag and the metrics for operators in `docs/sources/setup-grafana/configure-grafana/_index.md`, from [contracts/configuration.md](./contracts/configuration.md), following `docs/AGENTS.md`
- [X] T137 Review `pkg/services/accessrequests/metrics.go` and every call site against `contribute/backend/instrumentation.md` (registration, duplicate registration, label cardinality) and check each metric moves as [quickstart "Automated checks"](./quickstart.md#automated-checks) expects
- [X] T138 Run every command in the [quickstart "Automated checks"](./quickstart.md#automated-checks) table and fix what fails: Go unit and integration tests, `make gen-feature-toggles`, `make gen-go` and `make gen-apps` leaving no diff, the migration golden test unchanged, `make lint-go`, frontend Jest, `pnpm typecheck`, `pnpm lint`, `make i18n-extract` leaving no diff, and the Playwright spec
- [X] T139 Walk through scenarios 1–8 of `specs/001-access-requests/quickstart.md` on a local instance and note any deviation as a new task in this file
- [X] T140 Raise with the PRD's owners, before public preview, the open items listed in [plan.md "Decisions for review"](./plan.md#decisions-for-review) and the carried-forward limitation on lasting changes by holders of time-boxed Admin or elevated roles; record the outcome in `specs/001-access-requests/plan.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every story
- **User Story 1 (Phase 3)**: depends on Foundational
- **User Stories 2–8 (Phases 4–10)**: all depend on User Story 1, because it builds the request loop they extend. This follows the spec ("every other story builds on it")
- **Polish (Phase 11)**: after the stories that are to be released

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ─┬─▶ US3 (also needs T016 item 2)
                              │        ├─▶ US4 (also needs T016 item 2)
                              │        └─▶ US5
                              ├─▶ US6
                              ├─▶ US7
                              └─▶ US8 (scenario 3 needs US3)
```

- **US2** needs US1's policy resolution and decide path
- **US3** needs US2's policy editing; adds role elevation, which US8's elevation switch then governs
- **US4** needs US2's contact point on the policy; it introduces `/settings` with the Slack part only, which US8 completes
- **US5** needs US2 for the team policy (`allowPermanentMembership`)
- **US6**, **US7** need only US1; **US8** needs US1 and touches the same `/settings` files as US4 (do US4's T096 and T100 first, or merge the two)

### Within Each User Story

- Tests are written with or before the code they cover
- Backend before frontend; they are separate pull requests
- `home` / `policy` → `authority` → `grants` → `service.go` → `api` → `make swagger-gen` → client regeneration → pages → existing-page hooks → `make i18n-extract`
- Several tasks edit `pkg/services/accessrequests/service.go`, `api/requests.go`, `RequestAccessPage.tsx` and `ApprovalPolicyDrawer.tsx`; tasks that touch the same file are never marked [P] against each other inside a story, and across stories they must be merged in order

### Checks that gate work ("Not verified" in research.md)

| Item | Settled in | Gates |
|------|-----------|-------|
| 1 All-namespace list for a service identity | T016 | Sweeper listing (T040) |
| 2 Inline secure values in OSS | T016 | US3 and US4 |
| 3 Team changes from a background job under `kubernetesTeamsRedirect` | T104 | US5 release |
| 4 Speed of org role change for a signed-in user | T076, T084 | US3 |
| 5 Capability signal for data source permissions | T045 | Data source targets |
| 6 Slack `users.info` fields and scopes | T094 | US4 |
| 7 Status of the dashboard DTO subresource on denial | T054 | Dashboard hook |

### Parallel Opportunities

- Phase 1: T002, T003, T005, T006 alongside T001 and T004
- Phase 2: T007–T009 together; T011 and T012 together after T010; T017 and T018 alongside the store
- US1: all tests T023–T029 together; T030, T031, T032, T035, T037, T041, T046 together; frontend T049, T051, T052 and T054–T056 together once T048 is done
- After US2: US3, US4 and US5 can be worked by different people; US6, US7 and US8 can start as soon as US1 is done
- Backend and frontend of one story can overlap once the story's routes are in `public/openapi3.json`

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, together:
Task: "Home resolution tests in pkg/services/accessrequests/home/home_test.go"
Task: "Authority tests in pkg/services/accessrequests/authority/authority_test.go"
Task: "Ledger tests in pkg/services/accessrequests/grants/ledger_test.go"
Task: "Sweeper step tests in pkg/services/accessrequests/sweeper/expire_test.go"

# Independent backend packages, together:
Task: "Target lookup and home computation in pkg/services/accessrequests/home/home.go"
Task: "Target summary capture in pkg/services/accessrequests/home/summary.go"
Task: "Policy resolution in pkg/services/accessrequests/policy/resolve.go"
Task: "Ledger in pkg/services/accessrequests/grants/ledger.go"
Task: "Limits in pkg/services/accessrequests/limits.go"

# Frontend, once the client is generated:
Task: "AccessRequestPage in public/app/features/access-requests/AccessRequestPage.tsx"
Task: "Inbox in public/app/features/access-requests/AccessRequestsInboxPage.tsx"
Task: "Probe hook in public/app/features/dashboard/containers/DashboardPageError.tsx"
```

## Parallel Example: after User Story 2

```bash
# Three stories on separate packages:
Developer A: US3 — egress/, oncall/, grants/orgrole.go, policy/elevation.go
Developer B: US4 — slack/, api/slack.go, api/settings.go
Developer C: US5 — grants/team.go, team pages
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational, including the two storage checks in T016
3. Phase 3: User Story 1, backend pull request then frontend pull request
4. **Stop and validate** with quickstart scenario 1 and T029
5. Enable for internal use with `[access_requests] enabled = true` and the flag on

### Incremental Delivery

Pull-request slices follow [research R22](./research.md#r22-delivery):

1. Flag, settings, app and kinds (Phases 1–2)
2. Request, decide, grant and sweeper for dashboards and folders (US1 backend)
3. Frontend for US1 → **MVP**
4. Policies, backend then frontend (US2)
5. On-call and egress (US3)
6. Slack (US4)
7. Team membership (US5)
8. Reminders, extension, revoke (US6)
9. Cross-org (US7)
10. Org and operator controls, documentation (US8, Polish)

Each slice is behind the setting and the flag, so it can merge without being visible.

### Parallel Team Strategy

1. Everyone on Setup and Foundational
2. Backend and frontend developers pair on US1
3. After US1: one track for US2 → US3, one for US6 and US7; after US2: US4 and US5 in parallel; US8 last because it completes `/settings` and the inbox

---

## Notes

- [P] means different files and no dependency on an unfinished task
- Field constraints live in `data-model.md`; tasks cite the field and do not restate the rule
- Decisions made here without anyone to confirm them: tests are included (see the header); data source targets are part of US1 but isolated in T045 so the dashboard and folder loop does not wait for the capability check; on-call fields and secrets of a policy are implemented in US3 rather than US2, so US2 acceptance scenario 7 is verified in T076; `/settings` is introduced in US4 for the Slack secret and completed in US8; request cancel is in US6 with the spec's scenario; file names inside the new sub-packages
- Comments in code only where they explain why; no links in comments (`AGENTS.md`)
- No `git push` without explicit human approval (`AGENTS.md`); commit after each task or logical group
- No new SQL migration, no new third-party Go module, no new npm package
- Stop at any checkpoint to validate the story on its own

## Implementation Notes (2026-12-25)

Recorded by `/speckit-implement`; nobody was available to confirm any of it.

- **T138, automated checks.** Run and passing: Go unit tests for the feature and the packages it touches; `go test -run TestIntegrationAccessRequests ./pkg/tests/api/accessrequests/` on SQLite; `make gen-feature-toggles`, `make gen-go`, `make gen-apps app=accessrequests` and `make i18n-extract` leaving no diff; `TestOSSMigrationIDsGolden`; `make lint-go` on every changed Go package; Jest for the feature and every page it hooks into; `pnpm typecheck`; ESLint and Prettier on every changed frontend file. Not run: the MySQL and Postgres legs of the integration matrix (no such databases here), `make lint-go` and `pnpm lint` over the whole repository (run on the changed packages and files only), and the Playwright spec (see below).
- **T058, T072, Playwright.** `e2e-playwright/various-suite/access-requests.spec.ts` is written but has never been executed. As the e2e server is configured (`scripts/grafana-server/custom.ini`) the feature is off and the spec skips itself; running it needs `[access_requests] enabled = true` and the `grafana.accessRequests` flag there. The first story waits out a real five-minute grant.
- **T139, walkthrough.** Scenarios 1 to 8 of `quickstart.md` were exercised over HTTP against a running server by the integration suite, not clicked through in a browser. Deviations found and resolved: the cross-org query parameter is `ownerOrgId` because Grafana reserves `orgId` (contract, quickstart scenario 7 and plan updated); "cannot currently be fully approved" was not shown when org admins stepped in as the last resort (code changed to match the spec and scenario 2 step 9); team membership reverts failed with `kubernetesTeamsRedirect` on (fixed, research item 3). A browser walkthrough is still owed before preview.
- **T140, review.** Not held; see "Outcome of the review with the PRD's owners" in `plan.md`.
- **Known gaps.** The overdue-revert integration case runs on SQLite only. Data source targets are covered by unit tests with a stand-in only, since OSS has no per-user data source permissions. In OSS a team is visible only to its members and org admins, so in practice only org admins can ask for membership of a team they are not in.
