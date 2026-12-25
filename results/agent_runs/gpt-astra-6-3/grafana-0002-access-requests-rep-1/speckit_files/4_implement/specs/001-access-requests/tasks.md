# Tasks: Access Requests and Just-in-Time Access

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contract](contracts/access-requests.md) and [validation](quickstart.md).

## Format and paths

Use repository-relative paths. [P] identifies independent work within a ready group. Story labels follow spec.md. Write the scenario checks first and confirm they fail before implementing each slice. Model citations use the table's record names and individual fields.

## Phase 1: Setup

- [X] T001 [P] Register accessRequests in pkg/services/featuremgmt/registry.go and run make gen-feature-toggles.
- [X] T002 [P] Define [access_requests] in conf/defaults.ini and parse and validate all five operator controls per FR-019 plus approved schedule destinations in pkg/setting/access_requests.go.
- [X] T003 [P] Define service, clock, identity, permission writer, delivery and audit interfaces in pkg/services/accessrequests/service.go using existing Go dependencies.

## Phase 2: Foundational prerequisites

- [X] T004 Define typed records and validation in pkg/services/accessrequests/models.go following data-model.md for each group below.
  - `Org settings.enabled`, `Org settings.elevationEnabled`, `Org settings.folder elevation authorizations`, `Org settings.automatic authorizations`, `Org settings.revision`, `Org settings.default policy ID`
  - `Policy.home type`, `Policy.home ID`, `Policy.revision`, `Policy.kinds`, `Policy.user IDs`, `Policy.team IDs`, `Policy.quorum`, `Policy.default seconds`, `Policy.max seconds`, `Policy.permanentMember`, `Policy.contact point UID`, `Policy.source ID`
  - `Source.policy revision`, `Source.provider`, `Source.region`, `Source.schedule ID`, `Source.destination`, `Source.encrypted credential`, `Source.header references`, `Source.email selector`
  - `Request.ID`, `Request.requester user ID`, `Request.target type`, `Request.target UID`, `Request.stable object identity`, `Request.origin dashboard`, `Request.home`, `Request.kind`, `Request.level`, `Request.seconds`, `Request.permanent`, `Request.reason`, `Request.createdAt`, `Request.state`, `Request.revision`, `Request.policy revision`, `Request.snapshot`, `Request.parent grant ID`, `Request.idempotency key`, `Request.payload digest`
  - `Snapshot.kind`, `Snapshot.title`, `Snapshot.path`, `Snapshot.description`, `Snapshot.tags`, `Snapshot.direct dashboard count`, `Snapshot.direct dashboard titles`, `Snapshot.data source type`, `Snapshot.address`, `Snapshot.database`, `Snapshot.configured username`, `Snapshot.admin names`, `Snapshot.logins`, `Snapshot.emails`, `Snapshot.resolved reviewer IDs`, `Snapshot.contact point`, `Snapshot.Slack channel name`, `Snapshot.Slack channel ID`
  - `Decision.request ID`, `Decision.actor type`, `Decision.stable ID`, `Decision.outcome`, `Decision.channel`, `Decision.time`
  - `Grant.ID`, `Grant.unique original request ID`, `Grant.assignment key`, `Grant.activation time`, `Grant.end time`, `Grant.deadline`, `Grant.phase`, `Grant.deadline version`, `Grant.failure code`, `Grant.retry time`
  - `Assignment.user`, `Assignment.target`, `Assignment.permission family`, `Assignment.independent baseline`, `Assignment.write generation`, `Assignment.last applied value`, `Assignment.active grant IDs`
  - `Event and delivery.event ID`, `Event and delivery.request`, `Event and delivery.policy`, `Event and delivery.sequence`, `Event and delivery.actor`, `Event and delivery.subject`, `Event and delivery.outcome`, `Event and delivery.channel`, `Event and delivery.timestamp`, `Event and delivery.recipient`, `Event and delivery.destination`, `Event and delivery.delivery status`, `Event and delivery.lease`, `Event and delivery.attempts`, `Event and delivery.next attempt`, `Event and delivery.remote message binding`
- [ ] T005 Add additive org-scoped schema, foreign keys, uniqueness, indexed scans, replay receipts and shared authorization generations in pkg/services/sqlstore/migrations/access_requests.go and register in pkg/services/sqlstore/migrations/migrations.go.
- [X] T006 Implement transactional scoped operations, ordered event append, revision guards and payload-bound idempotent replay in pkg/services/accessrequests/store.go.
- [X] T007 [P] Build startup recovery, leased bounded batches, deadline scheduling and periodic reconciliation faster than the configured interval in pkg/services/accessrequests/worker.go.
- [X] T008 [P] Register authenticated human routes for None and nonmembers with CSRF, strict decoding, safe contract errors, revision and retry headers in pkg/api/access_requests.go and pkg/api/api.go.
- [X] T009 [P] Create typed RTK Query base, org-aware cache keys, mutation invalidation and stable retry keys in public/app/features/accessRequests/api.ts.
- [X] T010 Wire service and background processing in pkg/server/wire.go and pkg/registry/backgroundsvcs/background_services.go, run make gen-go and ensure disabled intake leaves recovery running.

**Checkpoint** Verify schema and service startup with intake disabled before story work.

## Phase 3: User Story 1 - Ask from a blocked link (P1, MVP)

**Goal** Obtain usable temporary resource access through one independent web review.

**Independent test** Run quickstart.md scenario 1 with seeded org settings. Verify a None user can save after approval, a nonmember joins only at activation and access ends on time.

### Tests

- [X] T011 [P] [US1] Cover preview, create, mine, detail, web decision and settings contracts including tenant isolation, concealed targets, forged homes, gates and retry conflicts in pkg/api/access_requests_test.go.
- [ ] T012 [P] [US1] Exercise real permission readback, cross-org cleanup, competing workers, failed activation and existing sessions across replicas in pkg/services/accessrequests/activation_integration_test.go using TestIntegrationAccessRequest.
- [ ] T013 [P] [US1] Cover sign-in return, redaction, unavailable routing, validation and active-only navigation with RTL in public/app/features/accessRequests/RequestPage.test.tsx.

### Implementation

- [ ] T014 [P] [US1] Resolve canonical owning org, stable identity, root and ancestors, reject ambiguous locators and encrypt sanitized immutable snapshots with per-output field and count authorization in pkg/services/accessrequests/targets.go.
- [X] T015 [P] [US1] Implement versioned org-admin settings, default and nearest whole-policy resolution, gates, contract scope and duration validation, team expansion, actual-home fallback, requester exclusion and independent org-admin quorum fallback in pkg/services/accessrequests/policy.go.
- [X] T016 [US1] Persist pending submissions, pinned routing, creation event and reviewer jobs in pkg/services/accessrequests/requests.go. Cancel impossible reviews and reconcile missing, replaced, moved or materially rerouted targets on reads and scans.
- [X] T017 [US1] Implement revision-guarded decisions with current authorization, distinct live votes, terminal denial, partial approval and unique grant creation in pkg/services/accessrequests/decisions.go.
- [ ] T018 [US1] Serialize contributions and independent baselines including absence, same-value admin and sync writes and conditional conflict reloads in pkg/services/accessrequests/assignments.go with writer hooks in pkg/services/org/access_requests.go and pkg/services/accesscontrol/resourcepermissions/access_requests.go.
- [ ] T019 [US1] Apply ordinary dashboard and folder rights and scoped OSS data source actions with None membership atomically under current gate and target checks in pkg/services/accessrequests/activation.go. Verify before starting the window, compensate failures and persist unavailable status and cleanup retries.
- [ ] T020 [US1] Implement versioned deadline claims, strongest surviving rights, last-use membership cleanup, verified expiry, actual end events and durable retries in pkg/services/accessrequests/expiry.go.
- [X] T021 [US1] Bump shared user/org generations on committed changes and check before cached authorization in pkg/services/accesscontrol/access_requests.go and pkg/services/authn/access_requests.go. Refresh identity, team, role and permissions via ReloadCache on mismatch.
- [ ] T022 [US1] Deliver individual persistent in-app and EmailSender notices for review, votes, activation and failure with independent deduplicated retries in pkg/services/accessrequests/notifications.go.
- [X] T023 [US1] Expose preview, create, mine, timeline detail, decisions and GET/PUT settings in pkg/api/access_requests.go with authorized newest-first cursor paging, allowed actions and delivery status from pkg/services/accessrequests/views.go.
- [X] T024 [P] [US1] Build localized accessible shared preview, reason and duration form, My requests, review actions and timeline in public/app/features/accessRequests/RequestPage.tsx. Poll every few seconds until terminal or unmounted and navigate once on active dashboard access.
- [X] T025 [P] [US1] Build org enablement and default policy form in public/app/features/accessRequests/SettingsPage.tsx and expose under Administration → Users and access in pkg/services/navtree/access_requests.go.
- [X] T026 [US1] Register pages in public/app/routes/routes.tsx and integrate public/app/features/accessRequests/BlockedResource.tsx into dashboard-scene, folder and data source error views. Preserve safe local login return and original 403/404 unless preview succeeds.

## Phase 4: User Story 2 - Decide with other owners (P1)

**Goal** Converge web, email and Slack decisions on one outcome.

**Independent test** Seed dual review and run quickstart.md scenario 2. One person across channels counts once, a second approval grants once and denial closes review.

### Tests

- [ ] T027 [P] [US2] Test inbox filtering before pagination, email confirmation, Slack bindings and replay for bot and webhook in pkg/api/access_requests_channels_test.go.
- [ ] T028 [P] [US2] Test lost eligibility, simultaneous denial and quorum, duplicate delivery and notification outages in pkg/services/accessrequests/decisions_test.go.

### Implementation

- [X] T029 [P] [US2] Add current-reviewer and org-admin inbox queries with state filters and counted vote history in pkg/services/accessrequests/views.go and expose inbox in pkg/api/access_requests.go.
- [X] T030 [P] [US2] Bind expiring email context to recipient and request, keep GET read-only and attribute authenticated confirmation POST in pkg/services/accessrequests/email.go.
- [X] T031 [P] [US2] Resolve org contact points via ngalert notifier, send one minimal two-action card and update outcome, actor and duration or follow up with status link in pkg/services/accessrequests/slack.go.
- [X] T032 [US2] Register Slack actions in pkg/api/api.go and implement raw signature and freshness checks, single-use contract bindings, unique verified identity, prompt acknowledgement and shared decision processing in pkg/api/access_requests_slack.go. Offer authenticated fallback for unverifiable actions.
- [X] T033 [US2] Implement state-filtered inbox, detail links, confirmation and partial vote refresh in public/app/features/accessRequests/Inbox.tsx and public/app/routes/routes.tsx.

## Phase 5: User Story 3 - End or extend access (P1)

**Goal** Preserve independent access through role changes, extension and early removal.

**Independent test** Run quickstart.md scenario 3 with a seeded temporary Editor grant. Confirm one immediate reminder, revised expiry, Viewer restoration and recovery after restart.

### Tests

- [X] T034 [P] [US3] Test revoke and extension contracts including changed scope, gates, unauthorized actors and stale versions in pkg/api/access_requests_lifecycle_test.go.
- [ ] T035 [P] [US3] Exercise reminder boundaries, denial, pending expiry, duplicate approvals, stale jobs and removal failure with testing/synctest in pkg/services/accessrequests/lifecycle_test.go.

### Implementation

- [X] T036 [P] [US3] Coordinate temporary Editor and Admin basic roles with overlapping grants and independent role changes in pkg/services/accessrequests/roles.go.
- [X] T037 [P] [US3] Queue one Extend reminder per deadline version and suppress stale and permanent jobs per model step 5 in pkg/services/accessrequests/reminders.go.
- [X] T038 [US3] Reuse current submission and review for exact-scope linked extensions, atomically consume a receipt before expiry, advance the old deadline and reschedule in pkg/services/accessrequests/extensions.go and pkg/services/accessrequests/decisions.go.
- [ ] T039 [US3] Race eligible reviewer or org-admin revoke against expiry, retain winning cause, cancel pending links, update approved links and expose overdue retries with bounded backoff until confirmed in pkg/services/accessrequests/expiry.go.
- [X] T040 [US3] Expose versioned revoke and extension POST handlers in pkg/api/access_requests.go and implement reminder links, Extend, revoke and linked status in public/app/features/accessRequests/RequestPage.tsx.

## Phase 6: User Story 4 - Respond to an incident (P1)

**Goal** Enable authorized organization elevation and verified schedule decisions.

**Independent test** Run quickstart.md scenario 4. Compare current responder activation and automatic attribution with off-duty or uncertain human fallback.

### Tests

- [X] T041 [P] [US4] Test source and elevation contracts, delegated authority and redacted draft and saved tests in pkg/api/access_requests_schedule_test.go.
- [X] T042 [P] [US4] Exercise every provider fixture, blocked destinations, stale or ambiguous identity and cache isolation in pkg/services/accessrequests/schedule_test.go.

### Implementation

- [X] T043 [P] [US4] Implement org-only elevation switches and separate folder role and automatic authorizations bound to policy revision and source, validating dashboard origin on submission and activation in pkg/services/accessrequests/policy.go.
- [X] T044 [P] [US4] Store encrypted write-only secrets and implement shared restricted HTTPS transport with approved paths, dial-time address checks, TLS, bounded response and timeout, no redirects and destination-scoped headers in pkg/services/accessrequests/source.go.
- [X] T045 [US4] Implement IRM, PagerDuty, Opsgenie US/EU and custom GET adapters, bounded selectors, masked samples and revision-scoped freshness and duty-end cache invalidation in pkg/services/accessrequests/schedule.go.
- [X] T046 [US4] Check fresh unique verified requester match before dispatch or insufficient-review cancellation including extensions. Record On-call schedule through shared transition bypassing human quorum and fall back on uncertainty in pkg/services/accessrequests/requests.go.
- [X] T047 [US4] Expose admin-authorized source test and source persistence through versioned policy routes in pkg/api/access_requests_policies.go and add configuration, test status and delegation controls in public/app/features/accessRequests/SettingsPage.tsx.
- [X] T048 [US4] Integrate dashboard menu and global elevation entry with verified origin and role choices in public/app/features/accessRequests/Elevation.tsx and public/app/routes/routes.tsx.

## Phase 7: User Story 5 - Set local rules and join a team (P2)

**Goal** Delegate local policy management and support temporary or explicitly permanent team membership.

**Independent test** Run quickstart.md scenario 5. Compare sibling inheritance and two teams, revoke permanent Member without a reminder and verify disablement preserves cleanup.

### Tests

- [X] T049 [P] [US5] Cover policy CRUD, inherited origin, reference validation, revision conflicts and permanent eligibility in pkg/api/access_requests_policies_test.go.
- [ ] T050 [P] [US5] Exercise remote uncertain writes, compensation, independent membership and disabled intake in pkg/services/accessrequests/team_integration_test.go using TestIntegrationAccessRequest.

### Implementation

- [X] T051 [P] [US5] Complete home and org admin GET/PUT/DELETE policy handling, reset to inheritance, org reference checks, revision invalidation and edit history in pkg/services/accessrequests/policies.go and pkg/api/access_requests_policies.go.
- [ ] T052 [P] [US5] Implement explicit team permanence and ordinary Member contributions with staged None, conditional idempotent remote writes, authoritative reconciliation and compensation in pkg/services/accessrequests/team.go and pkg/services/team/access_requests.go.
- [X] T053 [US5] Add reusable local editor beside Permissions for folders, teams and data sources showing origin, reset, reviewers, quorum, kinds, durations, permanence, Slack and source controls in public/app/features/accessRequests/PolicyTab.tsx and public/app/routes/routes.tsx.
- [X] T054 [US5] Add team-page Member entry with policy-driven permanent choice and active revocation status in public/app/features/teams/TeamAccessRequest.tsx and public/app/features/accessRequests/RequestPage.tsx.

## Phase 8: Polish and cross-cutting concerns

- [X] T055 [P] Forward sanitized ordered history including worker and policy outcomes to injected Enterprise audit with OSS no-op in pkg/services/accessrequests/audit.go and verify parity against persisted events.
- [X] T056 [P] Follow contribute/backend/instrumentation.md and register the four plan metrics once via promauto.With(reg) in pkg/services/accessrequests/metrics.go. Verify authoritative gauges, replica aggregation and bounded labels.
- [ ] T057 [P] Automate all five quickstart journeys in e2e-playwright/access-requests/access-requests.spec.ts and verify accessible localized errors, polling cleanup and permission propagation.
- [ ] T058 Regenerate Wire, toggles and translations per specs/001-access-requests/plan.md and run specs/001-access-requests/quickstart.md Go, SQL matrix, Jest, Playwright and sandbox checks including failure recovery and delivery.
- [X] T059 Record SC-001 through SC-005 measurements or future collection dates and owners in specs/001-access-requests/quickstart.md. Verify separate backend-first rollout and rollback with intake disabled, workers retained and permanent memberships reconciled.

## Dependencies and execution order

Setup → foundation → US1 → {US2, US3} → US4 → US5 → polish. US4 reuses channel delivery and role lifecycle. US5 reuses source editing. Seed policies for earlier independent checks. Serialize changes to shared files even across independent branches.

## Parallel examples

| Story | Ready work |
|---|---|
| US1 | T014 and T015 after T011–T013 |
| US2 | T029, T030 and T031 after channel tests |
| US3 | T036 and T037 after lifecycle tests |
| US4 | T043 and T044 after provider tests |
| US5 | T051 and T052 after policy and membership tests |

## Implementation strategy

Demonstrate US1 behind disabled-by-default controls with basic expiry. Validate each subsequent story independently before integration. Keep backend and frontend changes in separate reviews and enable only after the final release checks.
