# Tasks: Access Requests & Just-in-Time Access

**Input** [Specification](spec.md), [plan](plan.md), [model](data-model.md), [contract](contracts/access-requests.md), [research](research.md) and [validation](quickstart.md). Paths are repository-relative. [P] marks independent work within the indicated batch. Model citations retain the table’s record and field wording.

## Phase 1: Setup

Prepare operator controls and integration boundaries.

- [ ] T001 [P] Register default-off accessRequests in pkg/services/featuremgmt/registry.go and run make gen-feature-toggles.

- [ ] T002 [P] Define and validate all contract operator defaults, ceilings and destination rules in conf/defaults.ini and pkg/setting/setting.go.

- [ ] T003 [P] Define injectable clock, provider capabilities, audit, schedule and delivery interfaces in pkg/services/accessrequests/service.go with unavailable integrations safely gated.

## Phase 2: Foundation

Block all stories until storage, authorization and recovery primitives are ready.

- [ ] T004 [P] Register additive tables, composite keys, indexes and revision rows from the model in pkg/services/sqlstore/migrations/access_requests.go and pkg/services/sqlstore/migrations/migrations.go for all three SQL engines.

- [ ] T005 [P] Define settings and inherited availability in pkg/services/accessrequests/settings.go. Implement per data-model.md `Organization settings.org`, `Organization settings.requests and elevation switches`, `Organization settings.requests switch`, `Organization settings.elevation switch`, `Organization settings.revision`, `Organization settings.default policy reference`.

- [ ] T006 [P] Define policy validation, reviewer children and versioned configuration in pkg/services/accessrequests/policy.go. Implement per data-model.md `Policy.org`, `Policy.home kind`, `Policy.home ID`, `Policy.version`, `Policy.allowed kinds`, `Policy.threshold`, `Policy.default and max seconds`, `Policy.default seconds`, `Policy.max seconds`, `Policy.team-only permanent switch`, `Policy.receiver UID`, `Policy.schedule family`, `Policy.endpoint`, `Policy.list path`, `Policy.secret references`, `Policy.Reviewer children`, `Policy.user or team IDs`.

- [ ] T007 Implement org-scoped SQL transactions, conditional updates, indexed pagination and expiring batch claims in pkg/services/accessrequests/store.go.

- [ ] T008 Implement append-only server history, Enterprise sink with OSS fallback and transactional outbox in pkg/services/accessrequests/events.go. Implement per data-model.md `Event and delivery.event ID`, `Event and delivery.org`, `Event and delivery.item`, `Event and delivery.time`, `Event and delivery.actor`, `Event and delivery.channel`, `Event and delivery.action`, `Event and delivery.sanitized outcome`, `Event and delivery.event`, `Event and delivery.destination`, `Event and delivery.purpose`, `Event and delivery.attempt`, `Event and delivery.lease`, `Event and delivery.next retry`, `Event and delivery.status`, `Event and delivery.Slack workspace/channel/message binding`, `Event and delivery.extension request ID`.

- [ ] T009 Resolve trusted org or unique permitted UID, immutable target and actual home for every contract kind in pkg/services/accessrequests/resolve.go. Apply cross-org gates and uniform hidden errors.

- [ ] T010 Implement cycle-safe nearest whole override, default bounds, kind/level checks, current home admins, team expansion, independent org escalation and shortfall in pkg/services/accessrequests/routing.go.

- [ ] T011 Implement authenticated route group, actor derivation including nonmembers, CSRF, capability gates and sanitized contract errors in pkg/api/api.go and pkg/api/access_requests.go. Preserve reads and removal when disabled.

## Phase 3: User Story 1 — Ask the owner from a blocked link (P1, MVP)

**Independent test** Use quickstart run 1 with a None user and folder admin. Verify filtered preview, inbox, automatic Edit opening versus denial, foreign membership only on success and automatic expiry.

- [ ] T012 [P] [US1] Add preview, create, list, detail and decision contract cases for hidden targets, authorization, filters, retries and conflicts in pkg/api/access_requests_test.go.

- [ ] T013 [P] [US1] Cover concurrent final votes, standing edits, replica checks and mutation crashes in pkg/services/accessrequests/application_test.go using TestIntegration for SQL matrix cases and synctest for expiry.

- [ ] T014 [P] [US1] Cover blocked and authorized navigation, disclosure and pending refresh in public/app/features/accessRequests/RequestPage.test.tsx.

- [ ] T015 [US1] Implement scope and justification validation, idempotent creation, atomic Pending history and snapshot capture in pkg/services/accessrequests/request.go. Implement per data-model.md `Request.ID`, `Request.org`, `Request.requester`, `Request.target kind/UID`, `Request.target kind`, `Request.target UID`, `Request.immutable identity`, `Request.level`, `Request.context dashboard identity`, `Request.actual home`, `Request.policy ID/version`, `Request.rule digest`, `Request.duration or permanent`, `Request.justification`, `Request.filtered snapshot`, `Request.destination references`, `Request.state`, `Request.version`, `Request.created/decided times`, `Request.created time`, `Request.decided time`, `Request.extended grant ID`, `Request.idempotency key`, `Request.input digest`.

- [ ] T016 [US1] Build contract card projections with capture and read authorization, credential stripping and current destination labels in pkg/services/accessrequests/card.go.

- [ ] T017 [US1] Persist inbox atomically with creation, refresh authority and paginate role/state lists including uninvited admins in pkg/services/accessrequests/inbox.go. Implement per data-model.md `Participant.Request`, `Participant.user`, `Participant.role`, `Participant.notification/read timestamps`, `Participant.notification timestamp`, `Participant.read timestamp`.

- [ ] T018 [US1] Serialize votes with conflict reload, revalidate prior voters and routing, cancel invalid scope, enforce independent quorum and immediate denial, and enqueue one approved intent in pkg/services/accessrequests/decision.go. Implement per data-model.md `Decision.Request`, `Decision.stable actor key`, `Decision.channel`, `Decision.outcome`, `Decision.timestamp`.

- [ ] T019 [US1] Implement locked contribution aggregation and journal recovery in pkg/services/accessrequests/entitlement.go. Implement per data-model.md `Entitlement.org`, `Entitlement.user`, `Entitlement.target identity`, `Entitlement.right family`, `Entitlement.standing direct value or absence`, `Entitlement.last applied value`, `Entitlement.revision`, `Entitlement.durable mutation intent`.

- [ ] T020 [US1] Coordinate independent writes including same-value edits in pkg/services/accesscontrol/resourcepermissions/service.go and pkg/services/org/orgimpl/org.go. Preserve inherited rights and serialize None membership before dependent writes.

- [ ] T021 [US1] Implement scoped dashboard/folder writers and enforce actual Query/Edit/Admin operations in pkg/services/accesscontrol/ossaccesscontrol/datasource.go and pkg/services/accessrequests/resources.go. Suppress unsupported providers.

- [ ] T022 [US1] Increment shared revisions on writes and force authenticated role, team and permission reload on mismatch or revision outage in pkg/services/accessrequests/refresh.go and pkg/services/authn/authnimpl/service.go.

- [ ] T023 [US1] Recheck gates, identity, policy and approval before applying in pkg/services/accessrequests/application.go. Journal external operations with conditional revisions, read back uncertain writes, compensate partial effects and verify refreshed access before reporting success. Implement per data-model.md `Grant.originating request`, `Grant.org`, `Grant.subject`, `Grant.entitlement key`, `Grant.level`, `Grant.application/removal phase`, `Grant.effective start`, `Grant.end`, `Grant.reminder version`, `Grant.retry time`, `Grant.failure code`, `Grant.version`.

- [ ] T024 [US1] Run leased recovery and expiry at earliest deadline plus periodic scan in pkg/services/accessrequests/worker.go. Remove only ended contributions under lock, verify before terminal history and retry visible failures with bounded backoff even while disabled.

- [ ] T025 [US1] Expose POST preview/requests/decisions and GET list/detail with timeline, delivery, allowed actions and application status in pkg/api/access_requests.go. Register service and worker in pkg/server/wire.go and pkg/server/service.go and run make gen-go.

- [ ] T026 [US1] Implement capability-aware RTK Query endpoints, stable retry keys and visible-page polling with backoff in public/app/features/accessRequests/api.ts.

- [ ] T027 [US1] Build localized accessible card and validated request form in public/app/features/accessRequests/RequestPage.tsx and public/app/features/accessRequests/AccessCard.tsx with defaults, reviewers, escalation and destinations.

- [ ] T028 [US1] Add My requests, filtered inbox and detail with explicit decisions, progress, failures and end times in public/app/features/accessRequests/Inbox.tsx and public/app/features/accessRequests/RequestDetail.tsx. Register routes in public/app/routes/routes.tsx and navigation in pkg/services/navtree/navtreeimpl/admin.go.

- [ ] T029 [US1] Preserve UID before guards in public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.ts, public/app/features/dashboard-scene/pages/DashboardScenePage.tsx, public/app/features/browse-dashboards/BrowseDashboardsPage.tsx and public/app/features/connections/Connections.tsx. Refresh session and retry safe local route only after effective access. Preserve ordinary and older-server navigation.

## Phase 4: User Story 2 — Decide from any supported channel (P1)

**Independent test** Seed a two-person pending request. Repeat one vote via Slack and email, then approve or deny in inbox. Verify one counted vote per person, requester exclusion, delivery progress and offline fallback.

- [ ] T030 [P] [US2] Cover raw signature, replay, binding, identity, duplicate votes and confirmation-only links in pkg/api/access_requests_slack_test.go.

- [ ] T031 [P] [US2] Exercise mail outages and ambiguous Slack send recovery in pkg/services/accessrequests/delivery_test.go.

- [ ] T032 [US2] Consume outbox leases in pkg/services/accessrequests/delivery.go for individual in-app and immediate email reviewer invitations and requester notices per decision. Keep inbox independent and expose retry status.

- [ ] T033 [US2] Resolve scoped receivers in pkg/services/accessrequests/slack.go. Validate bot/webhook update capability, reconcile by correlation before reposting, persist coordinates and update one message with progress, actor and duration. Surface legacy sync limits.

- [ ] T034 [US2] Register isolated POST /slack/actions in pkg/api/api.go and pkg/api/access_requests_slack.go. Verify timestamp and signed bytes before parsing, reject mismatches, deduplicate and durably queue before prompt acknowledgment.

- [ ] T035 [US2] Bind workspace/channel/message/request and trusted directory email to one current eligible actor in pkg/services/accessrequests/slack_actions.go. Route verified buttons through shared decisions and issue confirmation links for unverifiable identities or unsupported verification.

- [ ] T036 [US2] Implement server-bound channel context in pkg/api/access_requests.go and signed-in explicit POST confirmation in public/app/features/accessRequests/RequestDetail.tsx for email and Slack. Keep GET side-effect free.

## Phase 5: User Story 3 — Elevate during an incident (P1)

**Independent test** Seed a two-hour contextual Editor policy. Compare scheduled and unscheduled Viewers, verify schedule attribution, org-wide access, uncertain lookup fallback and Viewer restoration.

- [ ] T037 [P] [US3] Cover all schedule families, freshness boundaries, cache isolation and uncertain matches in pkg/services/accessrequests/schedule_test.go.

- [ ] T038 [P] [US3] Cover contextual and global scope, downgrade rejection and disabled elevation in pkg/api/access_requests_elevation_test.go.

- [ ] T039 [US3] Implement shared bounded live/test client in pkg/services/accessrequests/client.go with regional host pinning, scheme/port rules, dial-time address checks, metadata exclusion, proxy/redirect restrictions and org secret resolution.

- [ ] T040 [US3] Normalize IRM, PagerDuty, Opsgenie US/EU and custom path/header responses in pkg/services/accessrequests/schedule.go. Cache only successful results by org, policy version and full configuration including secret revision until freshness or shift end.

- [ ] T041 [US3] Check unique verified email before human dispatch in pkg/services/accessrequests/request.go and pkg/services/accessrequests/application.go. Credit On-call schedule for either quorum, recheck before commit, fall back to human review on uncertainty and block stale approved intents.

- [ ] T042 [US3] Implement contextual and global Editor/Admin application through org service in pkg/services/accessrequests/roles.go. Share contributions across homes, reject downgrades and restore current standing role on removal.

- [ ] T043 [US3] Expose gated Request elevation in public/app/features/dashboard-scene/scene/dashboard-controls-menu/DashboardControlsMenu.tsx and pkg/services/navtree/navtreeimpl/admin.go. Pass validated dashboard context or org home to public/app/features/accessRequests/RequestPage.tsx.

## Phase 6: User Story 4 — Extend or end access (P1)

**Independent test** Start with timed Member. Verify immediate short-window reminder, single approved addition, unchanged end on denial, separate expiry and revocation runs, and survival of independent rights.

- [ ] T044 [P] [US4] Cover extension/revoke authorization, immutable scope and retry conflicts in pkg/api/access_requests_lifecycle_test.go.

- [ ] T045 [P] [US4] Exercise reminder boundaries with synctest and TestIntegration races between workers, extensions, expiry and standing membership in pkg/services/accessrequests/lifecycle_test.go.

- [ ] T046 [US4] Coordinate managed and independent team writes in pkg/services/accessrequests/membership.go and pkg/services/team/teamapi/team_members.go. Preserve union, support policy-enabled permanent Member and verify downstream authorization.

- [ ] T047 [US4] Schedule one reminder per end version including immediate short-window delivery in pkg/services/accessrequests/worker.go and pkg/services/accessrequests/delivery.go.

- [ ] T048 [US4] Create linked recipient requests under current policy in pkg/services/accessrequests/extension.go. Serialize against removal, commit unique effect and reminder reset together and distinguish late pending cancellation from failed approved application.

- [ ] T049 [US4] Implement independent reviewer/admin revocation through verified removal in pkg/services/accessrequests/worker.go and expose POST revoke and idempotent extensions in pkg/api/access_requests.go.

- [ ] T050 [US4] Add Member entry in public/app/features/teams/TeamPages.tsx, conditional permanent option in public/app/features/accessRequests/RequestPage.tsx and reminder, Extend, Revoke and removal status in public/app/features/accessRequests/RequestDetail.tsx.

## Phase 7: User Story 5 — Configure local review (P2)

**Independent test** Override and clear a child policy, compare siblings, test a data source schedule without granting, and enforce org elevation disablement through UI and API.

- [ ] T051 [P] [US5] Cover GET/PUT settings and policies, stale revisions, null override, manager scope and POST test sanitization in pkg/api/access_requests_policy_test.go.

- [ ] T052 [P] [US5] Cover inherited defaults, bounds and write-only credentials in public/app/features/accessRequests/PolicyEditor.test.tsx.

- [ ] T053 [US5] Implement authorized revision-conditional settings and policy replacement/clear in pkg/services/accessrequests/management.go including effective source, same-org principals and Slack receivers, secret rotation, cache invalidation and audited edits.

- [ ] T054 [US5] Expose contract settings, policies and Test source routes in pkg/api/api.go and pkg/api/access_requests_policy.go. Reuse live restrictions, bypass cache reads/writes and return bounded allowlisted scrubbed status/body/freshness only.

- [ ] T055 [US5] Build localized reviewer, quorum, kinds, durations, team permanence, Slack and schedule controls with configured indicators, Test source and stale-edit recovery in public/app/features/accessRequests/PolicyEditor.tsx and public/app/features/accessRequests/api.ts.

- [ ] T056 [US5] Mount home editors beside Permissions for folders, teams and data sources via public/app/routes/routes.tsx and public/app/features/accessRequests/PolicyPage.tsx. Add admin-only org switches and defaults under Users and access in pkg/services/navtree/navtreeimpl/admin.go and public/app/features/accessRequests/Settings.tsx.

## Phase 8: Polish & Cross-Cutting Concerns

Qualify the full release against quickstart.md.

- [ ] T057 [P] Follow contribute/backend/instrumentation.md in pkg/services/accessrequests/metrics.go. Register once with promauto.With(reg), export database counts by kind/state, active grants, channel latency, provider failures, overdue removals and oldest failure age. Alert on stalled removal and document replica max aggregation in specs/001-access-requests/quickstart.md.

- [ ] T058 [P] Automate the five multi-user runs in e2e-playwright/access-requests/access-requests.spec.ts including enabled, disabled and older servers, restart and second-replica checks.

- [ ] T059 Regenerate bindings from pkg/server/wire.go with make gen-go and translations from public/app/features/accessRequests/RequestPage.tsx with make i18n-extract. Check keyboard operation and localized errors across all pages.

- [ ] T060 Run all automated checks and acceptance runs in specs/001-access-requests/quickstart.md. Record SC-01/04/05 evidence, audit redaction, provider qualification and disable/drain rollback results. Schedule SC-02/03 baseline and follow-up reporting separately from release checks.

## Dependencies & Execution Order

Setup → foundation → US1 → {US2, US3, US4} → US5 integration → polish. US2–4 can use seeded policies independently. US5 needs US3’s client for Test source and US2’s receiver validation. US4 can use in-app reminders before email integration. Serialize shared API, navigation, worker and form edits. Run tests before implementation in each story and repeat at its checkpoint.

## Parallel examples by story

After setup, T004–T006 can proceed together. Within each story launch the following independent test files together before changing production code.

- US1 — T012 and T013 and T014
- US2 — T030 and T031
- US3 — T037 and T038
- US4 — T044 and T045
- US5 — T051 and T052

## Implementation Strategy

Demonstrate US1 first with manual inbox decisions and automatic cleanup. Keep rollout off until all required channels and lifecycle checks pass. Add each remaining story against fixtures, then repeat with configured policies. Group backend and frontend changes into separate PRs, deploying backend capabilities first. Keep compatible workers and schema through rollback until all grants including permanent memberships drain or are revoked.
