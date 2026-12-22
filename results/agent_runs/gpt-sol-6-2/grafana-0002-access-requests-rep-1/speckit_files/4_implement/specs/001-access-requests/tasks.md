---
description: "Implementation tasks for Access Requests & Just-in-Time Access"
---

# Tasks — Access Requests & Just-in-Time Access

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP and UI contract](contracts/http-and-ui.md), and [validation guide](quickstart.md).

**Format** — [P] identifies work that can proceed alongside the tasks named in the parallel examples once their prerequisites are ready. Story labels trace work to the specification. New filenames below are proposed implementation paths. Write the planned contract and behavior tests first in each phase and confirm they fail for the expected reason.

## Phase 1 — Setup

- [ ] T001 [P] Register the disabled-by-default accessRequests flag in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` (FR-014).
- [ ] T002 [P] Add and validate admission, cross-org, duration ceiling, expiry interval, lookup reuse and custom destination settings in `pkg/setting/setting_access_requests.go` and `conf/defaults.ini` using the defaults in the spec and plan (FR-011, FR-013, FR-014).

## Phase 2 — Foundational

- [ ] T003 Add workflow tables, tenant-scoped relations, uniqueness, revisions and requester/inbox/due-work indexes in `pkg/services/sqlstore/migrations/access_requests.go` and register them in `pkg/services/sqlstore/migrations/migrations.go`. Implement the org and policy persistence constraints from [data-model.md](data-model.md) for Org settings.Org ID, Org settings.admission enabled, Org settings.elevation enabled, Org settings.default policy reference, Approval policy.Org ID, Approval policy.typed home, Approval policy.revision, Approval policy.enabled kinds, Approval policy.approver user/team refs, Approval policy.threshold, Approval policy.default/max seconds, Approval policy.permanent team flag, Approval policy.receiver/integration ref, Approval policy.schedule source ref and Approval policy.discoverability authorization.
- [ ] T004 Implement transactional request, grant, decision and work persistence in `pkg/services/accessrequests/store.go`, with opaque IDs, UTC, tenant checks, compare-and-set revisions, transactional events and durable intent. Enforce the persistence rules in [data-model.md](data-model.md) for Request.ID, Request.owner org, Request.requester ID, Request.target identity, Request.policy snapshot/revision, Request.state/revision, Request.timestamps, Decision.Request ID, Decision.actor user ID or schedule source provenance, Decision.outcome, Decision.channel, Decision.timestamp, Grant.ID, Grant.original request ID, Grant.target, Grant.entitlement, Grant.beneficiary, Grant.state/revision, Grant.application and reversal status, Event, work and delivery.Event ID, Event, work and delivery.org/request/grant refs, Event, work and delivery.event kind, Event, work and delivery.actor/channel, Event, work and delivery.timestamp, Event, work and delivery.sanitized result, Event, work and delivery.Work item kind, Event, work and delivery.stable dedupe key, Event, work and delivery.due time, Event, work and delivery.lease, Event, work and delivery.attempts and status, Event, work and delivery.Delivery channel, Event, work and delivery.recipient ref, Event, work and delivery.provider message binding and delivery status.
- [ ] T005 [P] Implement shared target and owning-org resolution, ancestry, verified context matching, direct/inherited/default and implicit policy resolution, and roster expansion in `pkg/services/accessrequests/policy.go`. Enforce [data-model.md](data-model.md) Request.home and Resource summary and roster.eligible resolved users with routing provenance (FR-002–FR-004).
- [ ] T006 [P] Implement the shared human decision command and Grafana endpoint in `pkg/services/accessrequests/decision.go` and `pkg/api/access_requests_decisions.go`. Recheck current eligibility and scoped elevation delegation, enforce four-eyes and one/two vote rules, make denial terminal, and record stable grant work at threshold with same-actor replay (FR-008, FR-009).
- [ ] T007 Register service, HTTP route group and leased background worker in `pkg/server/wire.go`, `pkg/api/api.go` and `pkg/services/accessrequests/worker.go`. Generate Wire with `make gen-go`. Enforce signed-in human and owning-org checks on human routes and keep existing work processing active when admission closes (FR-014).
- [ ] T008 Implement shared grant application and due reversal in `pkg/services/accessrequests/grants.go` using idempotent effects, revision checks, retry and cache refresh after committed mutations. Implement activation, reminder scheduling and terminal reversal projections under [data-model.md](data-model.md) Grant.start/end, Grant.state/revision, Grant.application and reversal status and Contribution.Grant ID. Recheck target incarnation, current authority and limits before applying, and mark permanent failures unfulfillable (FR-010, FR-011).
- [ ] T009 Implement recipient-scoped in-app and email delivery and the notifications endpoint in `pkg/services/accessrequests/notifications.go` and `pkg/api/access_requests_notifications.go`. Queue approval fanout and requester outcomes by stable event keys, record contacted recipients, and link to authenticated canonical records. Apply [data-model.md](data-model.md) Resource summary and roster.contacted-recipient references (FR-006, FR-007).

## Phase 3 — US1 Request access from a resource link (P1)

**Goal** — Request dashboard, folder or data source access, get a Grafana decision and return when access works.

**Independent test** — Submit from a restricted link, approve as an eligible actor and observe notifications and navigation. Repeat across orgs and verify basic role None, mismatched home rejection and viewer-specific disclosure.

- [ ] T010 [P] [US1] Test preview, submit, list and detail contracts in `pkg/api/access_requests_test.go` for role None, unavailable targets, home mismatch, idempotency, cursor/state filters and viewer isolation.
- [ ] T011 [P] [US1] Test request card, form and redirect after access verification in `public/app/features/access-requests/RequestPage.test.tsx`.
- [ ] T012 [US1] Implement admission, submission and authorized projections in `pkg/services/accessrequests/requests.go`. Freeze routing and allowlisted summary, reevaluate visibility per field and child on each read, and restrict record visibility to requester, resolved approvers and owning-org admins. Enforce [data-model.md](data-model.md) Request.entitlement, Request.duration or permanent marker, Request.justification, Request.home, Request.policy snapshot/revision, Resource summary and roster.Request ID, Resource summary and roster.allowlisted snapshot fields and Resource summary and roster.per-field visibility requirements (FR-001–FR-007, FR-011).
- [ ] T013 [US1] Implement ordinary scoped RBAC writes and exact grant-owned removal for dashboard, folder and edition-appropriate data source actions in `pkg/services/accessrequests/resource_grants.go` and `pkg/services/accesscontrol/resourcepermissions/store.go`. Create baseline None membership only when needed in the owning org and preserve existing membership/role. Implement [data-model.md](data-model.md) Contribution.entitlement key and Contribution.attributable role/assignment ID or managed projection reference (FR-002, FR-010).
- [ ] T014 [US1] Implement preview, submit, list and detail handlers and their contract errors in `pkg/api/access_requests.go`.
- [ ] T015 [US1] Add the RTK Query API, shared projected card, request form, authenticated detail/timeline with decision controls, My requests view and notice links in `public/app/features/access-requests/api.ts`, `public/app/features/access-requests/RequestCard.tsx`, `public/app/features/access-requests/RequestPage.tsx` and `public/app/features/access-requests/MyRequestsPage.tsx`. Verify effective access before canonical navigation and handle withdrawal/deletion during the check.
- [ ] T016 [US1] Register the request pages and wire eligible resource access errors to server-projected request links in `public/app/routes/routes.tsx` and `public/app/features/access-requests/ResourceRequestAction.tsx`, integrating the dashboard, folder and data source access-error callers (FR-001).

## Phase 4 — US2 Decide requests through existing channels (P1)

**Goal** — Decide through Grafana, authenticated email links or verified Slack callbacks.

**Independent test** — Approve a two-vote request with two distinct eligible people. Exercise denial, replay, requester exclusion, email authentication, Slack attribution and message updates.

- [ ] T017 [P] [US2] Test decision and Slack callback contracts in `pkg/api/access_requests_decisions_test.go` for thresholds, concurrent/retried votes, requester exclusion, stale signatures, binding and current identity/eligibility.
- [ ] T018 [P] [US2] Test the approver inbox, projected timeline and eligible controls in `public/app/features/access-requests/ApproverInboxPage.test.tsx`.
- [ ] T019 [US2] Add the owning-org Slack receiver adapter, single solicitation and decision update or status follow-up in `pkg/services/ngalert/notifier/access_requests.go` and `pkg/services/accessrequests/slack_delivery.go`. Bind interactive bot messages to installation, request and actions, and render destination-authorized fields and authenticated Grafana links (FR-007, FR-008).
- [ ] T020 [US2] Authenticate Slack callbacks and durably accept bound actions before acknowledgment in `pkg/api/access_requests_slack.go` and `pkg/services/accessrequests/slack_actions.go`. Resolve the administrator-mapped actor, dedupe work and use the shared decision command to recheck eligibility (FR-008, FR-009).
- [ ] T021 [US2] Add the state-filtered approver inbox, waiting-for-eligible-approvers state and signed-in email deep-link flow in `public/app/features/access-requests/ApproverInboxPage.tsx` and `public/app/routes/routes.tsx` (FR-007–FR-009).

## Phase 5 — US3 Elevate during an incident (P1)

**Goal** — Grant temporary org Editor or Admin under org-authorized policy and verified on-call eligibility, with human fallback.

**Independent test** — Request Editor as an on-call Viewer through a delegated dashboard policy and confirm effective Editor, schedule attribution and restoration on expiry. Exercise human fallback and unauthorized folder decisions.

- [ ] T022 [P] [US3] Test org-role projection, verified schedule approval, fallback and expiry in `pkg/services/accessrequests/elevation_test.go`.
- [ ] T023 [P] [US3] Test schedule diagnostics authorization, response sanitization and matching in `pkg/api/access_requests_schedule_test.go`.
- [ ] T024 [US3] Implement encrypted credential references, verified identity links, bounded cache and restricted shared test/live transport in `pkg/services/accessrequests/schedule.go`. Enforce [data-model.md](data-model.md) Schedule source.Org ID, Schedule source.source type and endpoint/region selector, Schedule source.schedule identifier and Schedule source.encrypted credential ref and revision. Apply custom HTTPS destination approval, DNS and redirect restrictions and request/response limits from research (FR-012, FR-013).
- [ ] T025 [US3] Implement Grafana IRM, PagerDuty, Opsgenie US/EU and approved custom adapters in `pkg/services/accessrequests/schedule_providers.go`, using the configured identity data and bounding positive reuse by the known schedule boundary.
- [ ] T026 [US3] Implement authorized schedule source test handling in `pkg/api/access_requests_schedule.go` and automatic schedule decisions under one-approval policies in `pkg/services/accessrequests/elevation.go`. Record schedule provenance and send off-call, ambiguous, failed and two-approval cases to humans (FR-009, FR-012, FR-013).
- [ ] T027 [US3] Track ordinary role writes, sync, same-value writes and deletion at shared boundaries in `pkg/services/org/access_requests.go` and project the highest baseline or active contribution in `pkg/services/accessrequests/org_grants.go`. Preserve last-admin protections and reconcile incomplete effects (FR-010).
- [ ] T028 [US3] Integrate eligible dashboard and org elevation entry points with the request flow in `public/app/features/access-requests/ElevationAction.tsx` and `public/app/features/access-requests/RequestPage.tsx` (FR-001, FR-003, FR-014).

## Phase 6 — US5 Extend, expire or revoke access (P1)

**Goal** — Update an active timed grant after fresh approval and end only attributable access.

**Independent test** — Extend a timed grant, then revoke it while an independent entitlement exists. Verify expiry, short-grant and permanent reminder behavior and restart recovery.

- [ ] T029 [P] [US5] Test extension and revoke HTTP contracts, including actor checks, replay and state conflicts, in `pkg/api/access_requests_grants_test.go`.
- [ ] T030 [P] [US5] Test extension/reversal races, worker recovery, overlapping grants, same-value writes and expiry with admission disabled across supported SQL engines in `pkg/services/accessrequests/grants_integration_test.go`.
- [ ] T031 [US5] Implement linked extension submission and application, expiry and reminder rescheduling, current-eligibility revocation and pending-extension closure in `pkg/services/accessrequests/grant_actions.go`. Apply [data-model.md](data-model.md) Request.optional extension grant ID and original end time, Grant.start/end, Grant.state/revision and Event, work and delivery.stable dedupe key, including approval-time ceilings and the persisted grant end revision (FR-010, FR-011).
- [ ] T032 [US5] Expose extension and revoke endpoints in `pkg/api/access_requests_grants.go`.
- [ ] T033 [US5] Render reminder Extend links, eligible grant actions and terminal states in `public/app/features/access-requests/GrantActions.tsx` and `public/app/features/access-requests/RequestPage.tsx`.

## Phase 7 — US4 Join a team (P2)

**Goal** — Request timed or policy-authorized permanent team Member access.

**Independent test** — Approve a join request as a team admin, verify permanent membership has no reminder, and verify a timed-only policy limits the offered durations.

- [ ] T034 [P] [US4] Test team request preview/submission, permanent/timed apply and reversal through SQL and IAM-backed paths in `pkg/services/accessrequests/team_grants_test.go`.
- [ ] T035 [P] [US4] Test Join action visibility and permanent/timed form options in `public/app/features/access-requests/TeamJoinAction.test.tsx`.
- [ ] T036 [US4] Implement independent membership baseline mutation tracking and projection in `pkg/services/team/access_requests.go` and `pkg/services/accessrequests/team_grants.go`, integrating SQL and IAM writes, same-value operations, deletion and retries. Use [data-model.md](data-model.md) Contribution.entitlement key, Contribution.attributable role/assignment ID or managed projection reference and Grant.start/end (FR-010, FR-011).
- [ ] T037 [US4] Enable team targets and team admin routing through shared preview and submission in `pkg/services/accessrequests/team_requests.go`, enforcing [data-model.md](data-model.md) Request.duration or permanent marker and Approval policy.permanent team flag (FR-001, FR-003–FR-005, FR-011).
- [ ] T038 [US4] Wire the team page Join action to the shared projected form in `public/app/features/access-requests/TeamJoinAction.tsx` and `public/app/features/access-requests/RequestPage.tsx`.

## Phase 8 — US6 Configure request policy (P2)

**Goal** — Configure policy, admission, role delegation and schedule diagnostics with operational history.

**Independent test** — Compare org default, inherited folder and direct child policies. Test sanitized diagnostics, defaults and ceilings, independent elevation gating, cleanup after disablement and lifecycle telemetry.

- [ ] T039 [P] [US6] Test policy and org settings contracts in `pkg/api/access_requests_policy_test.go` for authority, disclosure permissions, inheritance, stale revisions, defaults and ceilings, gating and sanitized projections.
- [ ] T040 [P] [US6] Test policy and org settings UI in `public/app/features/access-requests/PolicyEditor.test.tsx`.
- [ ] T041 [US6] Implement revisioned policy CRUD, org settings, delegation and policy events in `pkg/services/accessrequests/policy_admin.go` and `pkg/api/access_requests_policy.go`. Enforce all policy and org settings invariants in [data-model.md](data-model.md), including Approval policy.discoverability authorization and Org settings.elevation enabled (FR-004, FR-005, FR-013–FR-015).
- [ ] T042 [US6] Place policy controls beside Permissions for folder, team and data source, and expose org admission, elevation, delegation and defaults in `public/app/features/access-requests/PolicyEditor.tsx` and `public/app/features/access-requests/OrgRequestSettings.tsx`. Show inheritance source and sanitized schedule test results (FR-005, FR-013, FR-014).
- [ ] T043 [US6] Expose durable lifecycle history through the workflow history and optional Enterprise audit integration in `pkg/services/accessrequests/audit.go`. Register request kind/state, decision latency by channel, persisted active grant count and failed lookups by source in `pkg/services/accessrequests/metrics.go` following `contribute/backend/instrumentation.md`, with bounded labels and replica-safe counting (FR-015).

## Phase 9 — Polish and cross-cutting verification

- [ ] T044 Add the browser acceptance flow in `e2e-playwright/access-requests.spec.ts` and run it with the focused Go, SQL matrix and Jest suites and `specs/001-access-requests/quickstart.md`. Exercise SQL and IAM modes and relevant editions, cache refresh, admission shutdown, recovery and target deletion. Record on-call latency, participant submission success and expiry preservation checks (SC-001, SC-004, SC-005).
- [X] T045 Record the rollout measurement windows and baseline collection for support tickets and standing Admin assignments in `specs/001-access-requests/quickstart.md` (SC-002, SC-003).

## Dependencies and execution order

- Setup → Foundation → US1 → US2, US3 and US5 → US4 → US6 → cross-cutting verification. US2, US3 and US5 use the shared workflow from Foundation and US1. Their isolated backend work can overlap, with shared API and UI edits sequenced.
- US1 includes basic Grafana decisions, email and in-app delivery, and automatic cleanup through Foundation. US2 adds inbox and Slack. US3 exercises scheduled role expiry through Foundation without needing US5's extension or manual revoke controls. US4 uses the shared grant lifecycle. US3 and US4 can be verified with seeded policy and org settings before US6 adds policy administration.
- Within a story, write tests first, deliver domain changes before dependent handlers, then integrate the UI. Read the applicable directory guidance and frontend testing skill before implementation. Keep backend and frontend review increments separate behind the feature gates.

## Parallel examples

- Setup — T001 and T002. Foundation — T005 and T006 after T004.
- US1 — T010 API tests alongside T011 UI tests.
- US2 — T017 decision contract tests alongside T018 inbox tests.
- US3 — T022 role/schedule behavior tests alongside T023 diagnostics contract tests.
- US5 — T029 HTTP contract tests alongside T030 SQL lifecycle tests.
- US4 — T034 backend tests alongside T035 Join UI tests.
- US6 — T039 policy contract tests alongside T040 policy UI tests.

## Implementation strategy

Deliver Foundation and US1 as the MVP. Seed a policy for a restricted resource and validate the full signed-in requester and Grafana approver flow through effective access and automated cleanup. Add US2, US3 and US5 as individually verifiable P1 increments, then add US4 and US6. Run cross-cutting validation before rollout and collect the operational outcome measurements in their specified windows.
