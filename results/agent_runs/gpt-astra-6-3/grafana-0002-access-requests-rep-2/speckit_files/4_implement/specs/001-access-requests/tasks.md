# Tasks: Access Requests and Just-in-Time Access

**Input** [Plan](plan.md), [stories](spec.md), [research](research.md), [model](data-model.md), [HTTP contract](contracts/access-requests.md) and [validation](quickstart.md).

Paths start at the repository root. Each model citation uses the record and field names in the persistence table. Write each phase's tests first and run them again at its checkpoint. Use synctest for time, TestIntegrationAccessRequest names for database matrix cases and the frontend-testing-strategy skill for Jest and React Testing Library.

## Phase 1: Setup

- [X] T001 [P] Define operator switches, schedule destination restrictions, defaults and duration ceiling validation in `conf/defaults.ini` and `pkg/setting/access_requests.go` per FR-21 and quickstart.md.
- [X] T002 [P] Register accessRequests in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`.
- [X] T003 [P] Prepare reusable two-org identity, resource and clock fixtures from quickstart.md in `pkg/services/accessrequests/fixtures_test.go`.

## Phase 2: Foundational prerequisites

- [X] T004 [P] Cover defaults, invalid intervals and ceiling enforcement in `pkg/setting/access_requests_test.go`.
- [ ] T005 [P] Cover additive migration, uniqueness, concurrent conditional writes and lease recovery in `pkg/services/accessrequests/store_test.go` across all three databases.
- [ ] T006 Define shared opaque identifiers, UTC clocks, revisioned aggregates and service ports in `pkg/services/accessrequests/model.go` following data-model.md.
- [ ] T007 Implement settings and policy persistence in `pkg/services/accessrequests/policies.go` per data-model.md — Organization settings.org ID, Organization settings.enabled, Organization settings.elevation enabled, Organization settings.default policy reference, Policy.org, Policy.home kind, Policy.UID, Policy.revision, Policy.allowed kind/level pairs, Policy.default and maximum seconds, Policy.team permanent opt-in, Policy.threshold, Policy.user/team IDs, Policy.contact UID, Policy.source ID, Policy.org-admin elevation authorization and Policy.bound revision.
- [ ] T008 Implement transactional request storage and replay records in `pkg/services/accessrequests/requests.go` per data-model.md — Request.ID, Request.org, Request.requester, Request.canonical target, Request.home, Request.origin, Request.local destination, Request.level, Request.reason, Request.duration or permanent, Request.policy reference/version, Request.threshold, Request.immutable card and routing snapshot, Request.optional parent grant, Request.state and Request.created/settled times.
- [X] T009 Implement vote insertion and ordered reads in `pkg/services/accessrequests/votes.go` per data-model.md — Decision.Request ID, Decision.actor key, Decision.channel, Decision.verdict, Decision.time and Decision.sequence.
- [ ] T010 Implement grant storage and extension ledger in `pkg/services/accessrequests/grants.go` per data-model.md — Grant.ID, Grant.unique origin request, Grant.entitlement key, Grant.prior assignment, Grant.level, Grant.applied time, Grant.nullable deadline, Grant.status, Grant.removal cause, Grant.confirmation time, Grant.extension request, Grant.old and revised deadlines.
- [ ] T011 Implement serialized assignment tracking in `pkg/services/accessrequests/entitlements.go` per data-model.md — Entitlement.org/user/resource/assignment type, Entitlement.independent baseline, Entitlement.last managed value, Entitlement.writer generation and Entitlement.operation ID.
- [ ] T012 Implement durable outbox and recipient storage in `pkg/services/accessrequests/work.go` per data-model.md — Work and notices.Event ID, Work and notices.request, Work and notices.operation, Work and notices.recipient, Work and notices.deadline revision, Work and notices.due time, Work and notices.lease, Work and notices.attempts, Work and notices.safe error, Work and notices.delivery status, Work and notices.read time, Work and notices.channel, Work and notices.Slack workspace, Work and notices.message timestamp and Work and notices.action binding.
- [ ] T013 Implement source persistence with secrets service replacement and clearing in `pkg/services/accessrequests/sources.go` per data-model.md — Schedule.Org, Schedule.ID, Schedule.revision, Schedule.provider, Schedule.endpoint/region, Schedule.selector, Schedule.encrypted credential and header references.
- [ ] T014 Register additive tables, replay keys, unique constraints and query indexes for T007–T013 in `pkg/services/sqlstore/migrations/access_requests.go` and `pkg/services/sqlstore/migrations/migrations.go`.
- [ ] T015 Connect stores to SQL transactions and implement bounded leased workers with revision fencing, retry and operator alerts in `pkg/services/accessrequests/store.go` and `pkg/services/accessrequests/workers.go`. Keep cleanup running independently of intake.
- [ ] T016 Implement common human identity, CSRF, contract errors and capability gating in `pkg/api/access_requests.go`. Register the service and workers in `pkg/server/wire.go` and run `make gen-go`.
- [ ] T017 Create capability-aware RTK Query base and identity/org cache reset in `public/app/features/accessRequests/api.ts`. Hide unsupported surfaces on older servers.

**Checkpoint** Require working migrations, worker recovery and default-off behavior before stories.

## Phase 3: User Story 1 - Ask from a blocked link (P1, MVP)

**Goal and independent test** Sign in as None from a restricted dashboard, request four hours of Edit, approve on the detail page as folder admin and verify automatic navigation and actual editing. Repeat cross-org with denial and approval.

### Tests

- [ ] T018 [P] [US1] Cover preview, create, detail and page decision HTTP contracts including automated home validation, replay conflicts, hidden targets, redaction and cross-org gates in `pkg/api/access_requests_test.go`.
- [ ] T019 [P] [US1] Exercise moves, deletion, duplicate settlement, onboarding failure, readback, overlap, independent writes and timed cleanup across resource levels in `pkg/services/accessrequests/application_test.go`.
- [ ] T020 [P] [US1] Cover login return, projected card, invalid terms, retry state and usable-only navigation in `public/app/features/accessRequests/RequestPage.test.tsx`.

### Implementation

- [ ] T021 [US1] Resolve owner, origin, validated local return path and canonical home including root fallback in `pkg/services/accessrequests/targets.go`. Suppress ambiguous, missing and disabled cross-org discovery.
- [ ] T022 [US1] Implement gate precedence, cycle-safe nearest complete rule, fallback terms, kind/level checks, duration bounds and trimmed justification per contract in `pkg/services/accessrequests/policy.go`.
- [ ] T023 [US1] Resolve current home admins, named users, teams and org overrides in `pkg/services/accessrequests/reviewers.go`. Deduplicate, exclude self and queue admin alerts for insufficient reviewers.
- [ ] T024 [US1] Build sanitized FR-03 snapshots and reproject every field for current reader or delivery rights with safe fallback labels in `pkg/services/accessrequests/card.go`.
- [ ] T025 [US1] Implement preview and actor/operation-scoped idempotent creation with canonical home comparison, pending events and payload conflict handling in `pkg/services/accessrequests/submit.go`.
- [ ] T026 [US1] Serialize decisions in `pkg/services/accessrequests/settle.go`. Recheck current voters, handle duplicates and terminal clicks, apply denial and distinct thresholds, cancel invalid requests and commit history, audit, notices and immediate application work together.
- [ ] T027 [US1] Track independent assignments including identical writes and sync at shared resource mutation boundaries in `pkg/services/accesscontrol/resourcepermissions/service.go` and `pkg/services/accessrequests/ownership.go`. Serialize by entitlement and alert on ambiguous drift.
- [ ] T028 [US1] Implement ordinary dashboard, folder and data source writes and enforcement in `pkg/services/accessrequests/resources.go` and `pkg/services/accesscontrol/ossaccesscontrol/datasource.go`. Verify each level and suppress unsupported adapters.
- [ ] T029 [US1] Implement approval-only None onboarding, safe partial compensation and existing-role preservation in `pkg/services/accessrequests/onboarding.go` using org.Service.
- [ ] T030 [US1] Implement retryable application in `pkg/services/accessrequests/apply.go`. Revalidate gates, ownership, terms and votes on every attempt, persist intent, reconcile uncertain writes, invalidate across replicas and verify effective access before starting timers or returning a usable destination.
- [ ] T031 [US1] Implement deadline jobs and recovery sweep in `pkg/services/accessrequests/expiry.go`. Fence obsolete work, restore independent and highest remaining direct rights, preserve inherited rights and successful onboarding, retry and alert until verified removal and update linked states.
- [ ] T032 [US1] Expose preview, creation, authorized detail with timeline and application status, and page decisions per contract in `pkg/api/access_requests.go` and `pkg/api/api.go`.
- [ ] T033 [US1] Implement localized shared card, form and detail with owner actions in `public/app/features/accessRequests/RequestCard.tsx` and `public/app/features/accessRequests/RequestPage.tsx`. Add queries to `public/app/features/accessRequests/api.ts` and poll visible waiting pages every five seconds until safe owner-org navigation or a terminal failure.
- [ ] T034 [US1] Restore validated paths after login and handle denied links before management guards and Connections redirects in `public/app/routes/routes.tsx`, `public/app/features/dashboard/containers/DashboardPageError.tsx`, `public/app/features/browse-dashboards/`pkg/services/accessrequests/rowseDashboardsPage.tsx`` and `public/app/features/datasources/components/EditDataSource.tsx`. Preserve ordinary guards.

**Checkpoint** Run quickstart.md scenario 1 with seeded settings and confirm expiry before expanding scope.

## Phase 4: User Story 2 - Decide from the inbox, email or Slack (P1)

**Goal and independent test** Under a seeded two-vote policy, repeat one Slack vote by email, then deny via inbox. Repeat with two distinct approvals and verify one grant, history and delivery.

### Tests

- [ ] T035 [P] [US2] Cover list cursors, notice ownership/read replay, inbox decisions, email attribution and signed callback contracts in `pkg/api/access_requests_channels_test.go`.
- [ ] T036 [P] [US2] Exercise concurrent votes, removed reviewers, self, callback replay, unverifiable actors, uncertain sends and SMTP outage in `pkg/services/accessrequests/channels_test.go`.
- [ ] T037 [P] [US2] Cover filtered lists, progress, review links and read acknowledgement in `public/app/features/accessRequests/Inbox.test.tsx`.

### Implementation

- [ ] T038 [US2] Implement mine/approver and state filtering before cursor pagination plus recipient-only notice reads and acknowledgement in `pkg/services/accessrequests/inbox.go`.
- [ ] T039 [US2] Implement immediate individual reviewer and per-decision requester notices and email via notifications in `pkg/services/accessrequests/delivery.go`. Bind signed attribution to recipient and request, keep GET read-only and retry independently.
- [ ] T040 [US2] Resolve org contact points and deliver one minimal bot/webhook message with bound actions, actor, duration, progress and outcome updates in `pkg/services/accessrequests/slack.go`. Reconcile uncertain sends and fall back to authenticated links when binding or edits are unavailable.
- [ ] T041 [US2] Verify raw signature, freshness and replay before durable acknowledgement in `pkg/services/accessrequests/callback.go`. Check original binding and unique verified Slack email or bot lookup before shared settlement. Direct unverifiable actions to authenticated review.
- [ ] T042 [US2] Register list, notices, read and isolated sessionless Slack routes and authenticated inbox/email decision context in `pkg/api/api.go` and `pkg/api/access_requests.go`.
- [ ] T043 [US2] Add My requests, Access requests inbox, notice feed, authenticated email landing and inline actions in `public/app/features/accessRequests/Inbox.tsx`, `public/app/features/accessRequests/api.ts`, `public/app/features/accessRequests/RequestPage.tsx` and `public/app/routes/routes.tsx`.

**Checkpoint** Run quickstart.md scenario 2 and require zero invalid votes.

## Phase 5: User Story 3 - Elevate during an incident (P1)

**Goal and independent test** With an authorized fixture policy compare on-duty and off-duty Viewers. Verify Editor use within one minute, oncall attribution, human fallback and restoration.

### Tests

- [ ] T044 [P] [US3] Cover member-only elevation preview and submit, dashboard versus org homes and org veto in `pkg/api/access_requests_elevation_test.go`.
- [ ] T045 [P] [US3] Exercise all provider fixtures, timeouts, freshness isolation, malformed results, redaction and role restoration after independent changes in `pkg/services/accessrequests/duty_test.go`.
- [ ] T046 [P] [US3] Check menu visibility and origin propagation in `public/app/features/accessRequests/Elevation.test.tsx`.

### Implementation

- [ ] T047 [US3] Build shared restricted HTTP transport in `pkg/services/accessrequests/schedule_http.go` using Grafana httpclient, allowlisted destinations, dial-time address checks, host-bound secrets, no redirects, bounded bodies and five-second budget.
- [ ] T048 [US3] Implement IRM, PagerDuty, Opsgenie US/EU and custom HTTP(S) adapters with optional headers, bounded PaesslerAG JSONPath and normalized email extraction in `pkg/services/accessrequests/providers.go`.
- [ ] T049 [US3] Implement revision-scoped successful result caching and verified requester match in `pkg/services/accessrequests/duty.go` and `pkg/services/accessrequests/submit.go` for all permitted submissions. Settle as On-call schedule via oncall or route to humans on any uncertainty.
- [ ] T050 [US3] Enforce member-only Editor/Admin requests, canonical dashboard or org origin, elevation veto and revision-bound org authorization in `pkg/services/accessrequests/targets.go` and `pkg/services/accessrequests/policy.go`.
- [ ] T051 [US3] Track independent role writes and sync in `pkg/services/org/orgimpl/org.go` and apply and restore via UpdateOrgUser with overlap and cache verification in `pkg/services/accessrequests/roles.go`.
- [ ] T052 [US3] Expose Request elevation in `public/app/features/dashboard-scene/scene/dashboard-controls-menu/DashboardControlsMenu.tsx` and org context via `pkg/services/navtree/navtreeimpl/navtree.go` and `public/app/features/accessRequests/Elevation.tsx` using shared form and signed-in routes in `public/app/routes/routes.tsx`.

**Checkpoint** Run quickstart.md scenario 3 and measure each successful operation and median.

## Phase 6: User Story 4 - Manage membership and grant expiry (P1)

**Goal and independent test** Approve timed team membership, extend from a reminder, cross the first deadline and revoke. Verify independent permanent membership survives.

### Tests

- [ ] T053 [P] [US4] Cover team terms, holder-only linked extensions, replay and reviewer/admin revoke responses in `pkg/api/access_requests_grants_test.go`.
- [ ] T054 [P] [US4] Race extension, disablement, expiry and revoke across replicas with restart, stale jobs and failed removal in `pkg/services/accessrequests/expiry_test.go`.
- [ ] T055 [P] [US4] Cover team entry, reminders, linked outcomes and removal status in `public/app/features/accessRequests/GrantActions.test.tsx`.

### Implementation

- [ ] T056 [US4] Integrate authoritative Member writes, independent sync tracking and external membership protection in `pkg/services/accessrequests/membership.go` and `pkg/services/team/teamimpl/team.go`. Support permanent grants only with local opt-in and omit their timers.
- [ ] T057 [US4] Schedule one Extend reminder per timed deadline including immediate short-window delivery in `pkg/services/accessrequests/expiry.go` and `pkg/services/accessrequests/delivery.go`.
- [ ] T058 [US4] Implement same-subject and level linked requests under current rules in `pkg/services/accessrequests/extend.go`. Require fresh settlement, atomically add time once before expiry, replace timers and preserve deadlines on denial.
- [ ] T059 [US4] Implement authorized immediate revocation in `pkg/services/accessrequests/expiry.go`. Block and cancel pending extensions on termination, verify restoration and retain history and cleanup during disablement.
- [ ] T060 [US4] Register extend and revoke handlers in `pkg/api/access_requests.go` and `pkg/api/api.go` with replay handling and removal status.
- [ ] T061 [US4] Integrate membership requests in `public/app/features/teams/TeamPages.tsx` and reminder links, deadline, Extend and Revoke controls in `public/app/features/accessRequests/GrantActions.tsx`, `public/app/features/accessRequests/api.ts` and `public/app/features/accessRequests/RequestPage.tsx`.

**Checkpoint** Run quickstart.md scenario 4 across every grant type and verify cleanup within one interval.

## Phase 7: User Story 5 - Set local approval rules (P2)

**Goal and independent test** Override one child of a configured parent, confirm sibling inheritance and org veto, then test a schedule without creating requests or grants.

### Tests

- [ ] T062 [P] [US5] Cover policy GET/PUT/DELETE, settings GET/PUT and source test contracts including scope, stale revisions and secret presence in `pkg/api/access_requests_policy_test.go`.
- [ ] T063 [P] [US5] Verify inheritance reset, authorization invalidation and sanitized no-cache provider tests in `pkg/services/accessrequests/policy_test.go`.
- [ ] T064 [P] [US5] Cover management visibility, inherited values, validation and explicit secret replacement/clear in `public/app/features/accessRequests/PolicyEditor.test.tsx`.

### Implementation

- [ ] T065 [US5] Implement home and org admin rule management, provenance, revision checks, inheritance reset, scoped references and validation of all FR-09 options in `pkg/services/accessrequests/manage.go`. Restrict defaults, enablement and elevation authorization to org admins and invalidate affected authorizations on edits.
- [ ] T066 [US5] Implement authorized source tests using shared transport and reconstructed bounded safe fields in `pkg/services/accessrequests/source_test_action.go` without cache or domain writes.
- [ ] T067 [US5] Expose policy, settings and test routes in `pkg/api/api.go` and `pkg/api/access_requests.go` with secret-presence responses and generic provider failures.
- [ ] T068 [US5] Build localized policy and source forms with inheritance reset, reviewer, contact, duration, threshold, permanent and provider options in `public/app/features/accessRequests/PolicyEditor.tsx` and `public/app/features/accessRequests/api.ts`.
- [ ] T069 [US5] Place tabs beside Permissions for folders, teams and data sources using `public/app/routes/routes.tsx`, `public/app/features/teams/TeamPages.tsx`, `public/app/features/datasources/components/EditDataSource.tsx` and `public/app/features/accessRequests/PolicyEditor.tsx`.
- [ ] T070 [US5] Add Administration → Users and access → Access requests for org settings, defaults and authorization in `pkg/services/navtree/navtreeimpl/navtree.go`, `public/app/routes/routes.tsx` and `public/app/features/accessRequests/OrgSettings.tsx`.

**Checkpoint** Repeat the inheritance and test-source checks in quickstart.md scenario 3 through the UI.

## Phase 8: Polish and cross-cutting concerns

- [ ] T071 [P] Follow `contribute/backend/instrumentation.md` in `pkg/services/accessrequests/metrics.go` and `pkg/services/accessrequests/metrics_test.go`. Register once and verify bounded transition counts, decision latency, replica-safe SQL active gauge and lookup failures per plan.md.
- [ ] T072 [P] Wire lifecycle and policy events to structured logs and Enterprise audit adapter in `pkg/services/accessrequests/audit.go` and `pkg/services/accessrequests/audit_test.go`. Verify FR-22 fields, event IDs and exclusion of reasons, bodies and secrets.
- [ ] T073 [P] Automate the five story checkpoints in `e2e-playwright/dashboards-suite/access-requests.spec.ts` using quickstart.md fixtures and timing criteria.
- [ ] T074 Run generation, focused Go and Jest suites, SQL matrix and Playwright per `specs/001-access-requests/quickstart.md`. Verify mixed-version capability fallback, disablement, restart, cleanup and rollback before enablement.
- [X] T075 Record usability protocol, rollout checkpoints and baseline collection owners by role in `specs/001-access-requests/quickstart.md` for SC-02 through SC-04. Keep future outcome measurements separate from build acceptance.

## Dependencies and execution order

Setup → Foundation → US1 → {US2, US3}. US1 + US2 → US4 for reminder delivery. US1 + US3 → US5 for shared rule resolution and provider tests. All five → Polish.

Use seeded rules until US5. Within each story start with the parallel tests below, then follow task order from business logic through routes and UI. Serialize edits to shared routes, policy resolution, delivery and query files across branches.

## Parallel examples by story

| Story | Concurrent tasks in separate files |
| --- | --- |
| US1 | T018 HTTP, T019 application, T020 waiting page |
| US2 | T035 channels, T036 settlement, T037 inbox |
| US3 | T044 elevation, T045 providers, T046 menu |
| US4 | T053 grants, T054 timer races, T055 actions |
| US5 | T062 management, T063 rules, T064 editor |

## Implementation strategy

Demonstrate T001–T034 as the controlled MVP with seeded settings. Add human channels, incident elevation, membership lifecycle and administration incrementally. Keep the backend and frontend in separate reviews and deployments, delivering the additive backend first. Keep intake off until cleanup-capable binaries run everywhere and the final checks pass. To roll back, disable intake and confirm all timed cleanup before withdrawing workers.
