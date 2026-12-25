---
description: "Implementation tasks for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP contract](contracts/http.md) and [validation guide](quickstart.md).

Paths are relative to the repository root. Each story includes its backend and frontend work for traceability. Deliver the contract first and the client in a separate PR. Write the specified tests before implementing the behavior. Use the repository frontend testing conventions for React tests and deterministic Go clocks for lifecycle tests.

## Phase 1: Setup

- [X] T001 Register the default-off accessRequests toggle in `pkg/services/featuremgmt/registry.go` and regenerate with `make gen-feature-toggles`.
- [X] T002 Configure and validate the operator settings from FR-016 in `conf/defaults.ini` and `pkg/setting/access_requests.go`, including permitted rota destinations and positive bounded durations. Cover defaults and invalid overrides in `pkg/setting/access_requests_test.go`.

## Phase 2: Foundation

- [X] T003 Implement org-scoped records, typed stable references, verified user attribution, UTC timestamps and validation in `pkg/services/accessrequests/model.go`. Apply the field definitions and invariants in [data-model.md](data-model.md).

  - For Org settings, implement `Org settings.Org ID`, `Org settings.request and elevation switches`, `Org settings.revision`.
  - For Approval policy, implement `Approval policy.Home type and ID`, `Approval policy.revision`, `Approval policy.kinds`, `Approval policy.user/team delegates`, `Approval policy.threshold`, `Approval policy.default and maximum seconds`, `Approval policy.team permanence`, `Approval policy.contact point integration UID`, `Approval policy.source settings and encrypted secret references`.
  - For Request, implement `Request.Opaque ID`, `Request.requester`, `Request.target`, `Request.explicit home`, `Request.optional dashboard context`, `Request.requested level`, `Request.justification`, `Request.duration or permanent`, `Request.created time`, `Request.policy revision and decision rules`, `Request.frozen card summary and routing`, `Request.state`, `Request.version`, `Request.optional parent grant`.
  - For Decision, implement `Decision.Request ID`, `Decision.human user ID or schedule identity`, `Decision.approve/deny`, `Decision.channel`, `Decision.timestamp`, `Decision.policy/source revision`.
  - For Grant, implement `Grant.ID`, `Grant.originating request`, `Grant.contribution key and level`, `Grant.prior standing state/revision`, `Grant.activation time`, `Grant.optional end`, `Grant.status and version`.
  - For Assignment projection, implement `Assignment projection.Org`, `Assignment projection.user`, `Assignment projection.assignment type and target`, `Assignment projection.standing value and revision`, `Assignment projection.applied value`, `Assignment projection.projection version`.
  - For Application operation, implement `Application operation.Request/grant`, `Application operation.operation`, `Application operation.expected revision`, `Application operation.status`, `Application operation.last error category`, `Application operation.next attempt`.
  - For Notification/event, implement `Notification/event.Event ID`, `Notification/event.request and transition version`, `Notification/event.intended recipient/destination`, `Notification/event.channel`, `Notification/event.status`, `Notification/event.retry time`, `Notification/event.Slack workspace/channel/message reference`.
- [X] T004 Register additive migrations in `pkg/services/sqlstore/migrations/migrations.go` and implement them in `pkg/services/sqlstore/migrations/access_requests.go`. Enforce the model's composite uniqueness, submission/effect/delivery keys and indexes for contribution lookup, due work and stable inbox pagination.
- [X] T005 Implement transactional persistence, version checks, durable operation claims, outbox and cursor primitives in `pkg/services/accessrequests/store.go`. Cover conflicting writers, lease reclamation, idempotency and org isolation across SQLite, MySQL and PostgreSQL in `pkg/services/accessrequests/store_test.go` using the repository SQL test classification.
- [X] T006 Implement effective switches, canonical target and explicit home validation, nearest-home inheritance, default policy, current delegate expansion, owner/admin fallback and duration/kind checks in `pkg/services/accessrequests/policy.go` per FR-001–005 and FR-016. Handle root dashboards, missing owners, disabled cross-org access, excluded requesters and insufficient quorum.
- [X] T007 Wire service, store and background runner through `pkg/services/accessrequests/service.go` and `pkg/server/wire.go`, register the worker for recovery even when intake is disabled, and regenerate with `make gen-go`.

## Phase 3: US1 — Open a shared dashboard (P1, MVP)

**Independent test** — Submit from a restricted link as a Viewer. Approve from the owning org and observe automatic opening and both notifications. Repeat as a nonmember with denial, approval and cross-org requests disabled.

- [X] T008 [P] [US1] Write preview/create/list/detail/decision/cancel handler contract tests in `pkg/api/access_requests_test.go` covering identity, error codes, hidden fields, retry conflicts and feature switches.
- [X] T009 [P] [US1] Write RTL tests in `public/app/features/access-requests/RequestCard.test.tsx` for safe previews, justification, routing labels, partial approvals, application progress and automatic dashboard refresh.
- [X] T010 [US1] Build authorized snapshots and per-reader projections in `pkg/services/accessrequests/card.go` for every FR-006 field, including folder inventory, sanitized data-source metadata, admins and routing. Apply field-specific authority on every render and use channel-safe projections for delivery.
- [X] T011 [US1] Implement preview, idempotent creation, requester/approver inbox, detail, cancellation and serialized human votes in `pkg/services/accessrequests/requests.go`. Freeze rules and routing at submission, revalidate eligible people and target at decision, enforce distinct voters, handle denial, and atomically close voting and reserve application at quorum.
- [X] T012 [US1] Implement versioned standing-state and contribution projection in `pkg/services/accessrequests/projection.go`. Serialize ordinary writes with internal apply/revert, capture standing intent even for equal values, and reconcile abandoned or partial effects. Apply only recorded intent, compensate owned changes on terminal failure, and publish success only after authoritative confirmation.
- [X] T013 [US1] Connect ordinary dashboard/folder writes including bulk changes in `pkg/services/accesscontrol/resourcepermissions/service.go` and implement UID-scoped user Query/Edit/Admin enforcement in `pkg/services/accesscontrol/ossaccesscontrol/datasource.go`. Preserve inherited and licensed behavior. Verify all three data-source levels through real runtime routes in `pkg/services/accessrequests/resource_grant_test.go`.
- [X] T014 [US1] Implement approval-time cross-org enrollment and resource application in `pkg/services/accessrequests/resource_grant.go`; preserve existing membership, persist successful None enrollment and invalidate affected identity/permission caches across replicas. Exercise next-check enforcement, denial and partial failure in `pkg/services/accessrequests/resource_grant_test.go`.
- [X] T015 [US1] Persist in-app events with transitions and deliver per-person email with retries in `pkg/services/accessrequests/delivery.go` and `public/emails/access_request.html`. Notify eligible approvers on submission and requester on decisions, exclude self, and keep the inbox usable during mail failure.
- [X] T016 [US1] Register authenticated org-scoped preview, request collection/detail, cancel and decision routes in `pkg/api/api.go` and `pkg/api/access_requests.go` per contracts/http.md, including CSRF, Swagger annotations, cursor/state/perspective filters and continued access to outstanding records.
- [X] T017 [US1] Add typed RTK Query calls in `public/app/features/access-requests/api.ts` and build shared request form/card, decision page and filtered inbox in `public/app/features/access-requests/RequestCard.tsx` and `public/app/features/access-requests/Inbox.tsx`. Show permitted actions, timeline, approvers, destinations, missing votes, status and recoverable errors.
- [X] T018 [US1] Integrate signed-in restricted dashboard, folder and data-source entry points through `public/app/routes/routes.tsx` and `public/app/features/dashboard/containers/DashboardPageError.tsx`. Resolve ambiguous owning orgs from known context, preview before privileged editors, poll submitted requests and reopen the dashboard under the owning org on confirmed activation.

## Phase 4: US2 — End or extend temporary access (P1)

**Independent test** — Seed active grants and separately exercise reminders, approved and denied extensions, expiry and repeated revocation. Verify the next access check and timeline against the latest standing assignment.

- [X] T019 [P] [US2] Write revoke/extend contract tests in `pkg/api/access_requests_lifecycle_test.go` for authorization, repeat submissions, outstanding grants when disabled and stale extensions.
- [X] T020 [P] [US2] Write synctest scenarios in `pkg/services/accessrequests/lifecycle_test.go` for deadlines, short-grant reminders, concurrent extension/expiry, overlaps, newer standing assignments, restart and failed reversion. Exercise each grant family as its adapter lands.
- [X] T021 [US2] Implement batched leased startup/interval scans in `pkg/services/accessrequests/lifecycle.go`. Emit one reminder per deadline revision, retire only the due or revoked contribution, retry failed reversion and confirm effective access before final state. Process overdue grants within one configured interval.
- [X] T022 [US2] Implement linked same-intent extensions in `pkg/services/accessrequests/extension.go` with fresh policy and decision, server-time locking, current remaining-window limits, once-only deadline addition, reminder rescheduling and linked timelines.
- [X] T023 [US2] Expose authenticated revoke and extend routes with Swagger in `pkg/api/access_requests_lifecycle.go`; surface reminder, extension and early revocation actions and outcomes in `public/app/features/access-requests/GrantActions.tsx`, integrating with the shared card and inbox.

## Phase 5: US3 — Elevate during an on-call incident (P1)

**Independent test** — Request two hours of Editor under a folder policy requiring two votes. Only a confirmed on-duty requester gains ordinary Editor immediately. Check fallback with off-duty, unavailable and ambiguous identities.

- [X] T024 [P] [US3] Write fixture-based provider, freshness, isolation, redaction and human-fallback tests in `pkg/services/accessrequests/sources_test.go`, including both Opsgenie regions and a shift ending during the cache window.
- [X] T025 [P] [US3] Write role writer and next-check tests in `pkg/services/accessrequests/role_grant_test.go` for Editor/Admin, bulk or external standing changes, later demotion, overlap and lifecycle reversion.
- [X] T026 [US3] Build shared live/test provider pipeline in `pkg/services/accessrequests/sources.go` for IRM, PagerDuty, Opsgenie US/EU and permitted custom endpoints. Apply destination policy at resolution, connection and redirects, TLS, bounded responses/timeouts, secret-backed headers, bounded selectors and redacted previews. Cache by org, policy revision, source and verified identity within freshness and shift limits.
- [X] T027 [US3] Implement org-role projection in `pkg/services/accessrequests/role_grant.go` and integrate ordinary org role writers and identity invalidation. In `pkg/services/accessrequests/requests.go` record a confirmed schedule decision satisfying the full threshold, otherwise retain human review. Enforce org elevation settings for dashboard and programmatic intents.
- [X] T028 [US3] Connect the dashboard elevation menu to `public/app/features/access-requests/ElevationAction.tsx` for bounded Editor/Admin requests with explicit folder or root-org home. Show schedule attribution, pending fallback and confirmed activation in the shared card.

## Phase 6: US4 — Decide wherever the request arrives (P2)

**Independent test** — Approve once in Slack, repeat the click, open email and verify one pending vote. A different eligible voter approves via authenticated POST or denies in a separate run. Inspect the original Slack message and requester notifications.

- [X] T029 [P] [US4] Write Slack callback contract tests in `pkg/api/access_requests_slack_test.go` for verified receipt, timestamp, message binding, identity ambiguity, replay and eligibility changes.
- [X] T030 [P] [US4] Write email landing and decision tests in `public/app/features/access-requests/EmailDecision.test.tsx` confirming that opening the link leaves votes unchanged and an authenticated action uses the server-issued origin.
- [X] T031 [US4] Resolve the owning-org contact point/integration and protected secrets in `pkg/services/ngalert/notifier/access_requests.go`; implement outbox-backed bot/webhook posting, receipt storage and original-message updates with actor, duration and outcome in `pkg/services/accessrequests/slack.go`. Use signed-in live links when interactive verification or update capability is unavailable.
- [X] T032 [US4] Register the instance callback in `pkg/api/access_requests_slack.go` and `pkg/api/api.go`. Verify Slack signature/time, bind workspace/channel/message/action, durably deduplicate before acknowledgement, then uniquely resolve verified member email via authorized lookup and recheck eligibility through the common vote path.
- [X] T033 [US4] Add server-issued request-bound email attribution in `pkg/services/accessrequests/delivery.go` and the signed-in landing in `public/app/features/access-requests/EmailDecision.tsx`. Pass origin only on explicit POST and show the current outcome for stale links.

## Phase 7: US5 — Join a team under its own policy (P2)

**Independent test** — Request Member at two teams with different permanence rules. Confirm ordinary membership, bounded expiry and preservation of independent membership and team attributes.

- [X] T034 [P] [US5] Exercise SQL and unified-authoritative team modes in `pkg/services/accessrequests/team_grant_test.go`, including external sync, existing team admin, overlapping grants, failed writes and first access after reversion.
- [X] T035 [P] [US5] Cover bounded and permanent choices, validation and confirmation in `public/app/features/access-requests/TeamRequest.test.tsx`.
- [X] T036 [US5] Implement team projection and standing-write hooks for individual, bulk and external changes in `pkg/services/accessrequests/team_grant.go` and the authoritative team writers. Preserve unrelated membership attributes, reconcile across stores and invalidate team-mediated access. Enforce the effective team's permanence setting on submission and application against the accepted intent.
- [X] T037 [US5] Connect the team page to `public/app/features/access-requests/TeamRequest.tsx` and shared form for Member requests with explicit team home, effective duration choices and team-admin decision routing.

## Phase 8: US6 — Set rules for a service (P2)

**Independent test** — Compare child previews before override, after override and after removal. Disable elevation and confirm both menu and API honor the switch. Test a permitted source as home admin and inspect the redacted response.

- [X] T038 [P] [US6] Write settings, policy CRUD and test-source contract tests in `pkg/api/access_requests_policy_test.go` for local/effective rules, revisions, delegation boundaries, switches and safe previews.
- [X] T039 [P] [US6] Exercise inheritance, override removal, accessible form validation, source testing and disabled elevation in `public/app/features/access-requests/PolicyEditor.test.tsx`.
- [X] T040 [US6] Implement revision-checked org settings/defaults and per-home policy changes in `pkg/services/accessrequests/policy_admin.go`. Check home/org administration, validate every policy field, encrypt credential changes and restrict destination approval to org admins within operator bounds.
- [X] T041 [US6] Register GET/PUT settings, GET/PUT/DELETE policy and POST test-source per contract in `pkg/api/access_requests_policy.go` and `pkg/api/api.go`. Run proposed/stored configurations through the same bounded provider pipeline and return sanitized diagnostics.
- [X] T042 [US6] Add the org administration page under Users and access via `pkg/services/navtree/access_requests.go`, `public/app/routes/routes.tsx` and `public/app/features/access-requests/SettingsPage.tsx`. Integrate `public/app/features/access-requests/PolicyEditor.tsx` beside folder, data-source and team Permissions, showing inherited/effective values, all configurable fields, source test, override removal and preview.

## Phase 9: Polish and cross-cutting concerns

- [X] T043 [P] Implement FR-017 metrics in `pkg/services/accessrequests/metrics.go` following `contribute/backend/instrumentation.md`. Use an injected registry, bounded labels, committed counts and replica-safe aggregation for request counts, decision latency, active grants and lookup errors. Verify registration and transitions in `pkg/services/accessrequests/metrics_test.go`.
- [X] T044 [P] Implement committed lifecycle logging and real Enterprise audit sink integration in `pkg/services/accessrequests/audit.go` using the existing auditing seam. Cover create, decision, apply, revert and policy events in HTTP and worker contexts with attributable IDs and sanitized outcomes. Verify both sinks in `pkg/services/accessrequests/audit_test.go`.
- [X] T045 Regenerate annotated API and translated strings for `pkg/api/access_requests.go` and `public/app/features/access-requests/RequestCard.tsx` with `make swagger-gen` and `make i18n-extract`. Verify all feature screens use accessible labelled controls, translations and loading/error states.
- [X] T046 Exercise the journeys from `specs/001-access-requests/quickstart.md` with Playwright in `e2e-playwright/access-requests/access-requests.spec.ts`, focused Go/Jest and SQL matrix suites. Verify disabled defaults, separate sessions/replicas, SC-004 card comprehension, SC-005 grant isolation and median submission-to-confirmed-access under one minute for SC-001.
- [X] T047 Record rollout measurement instructions in `specs/001-access-requests/quickstart.md` for SC-002 first-quarter GA access-help tickets (at most 392) and SC-003 standing Admin assignments in the same partner orgs at rollout and end of Q3 2027 (at least 30% reduction).

## Dependencies and execution order

Setup → foundation → US1. US2 and US4 build on US1 decisions and deliveries. US3 and US5 use US1 application and US2 cleanup. US6 uses the policy resolver and US3 source pipeline. Use seeded policies for earlier stories and seeded active grants for lifecycle tests. Run the full three-family lifecycle matrix once US3 and US5 land. Polish follows all stories.

## Parallel examples

Within each story, the first two tasks can run together after its prerequisites. US1 pairs HTTP contracts with requester UI tests, US2 pairs lifecycle endpoints with worker timing, US3 pairs provider fixtures with role enforcement, US4 pairs Slack callbacks with email landing, US5 pairs team authority with duration choices, and US6 pairs administration contracts with editor tests. Serialize edits to shared route registration, APIs and cards.

## Implementation strategy

Validate the restricted-dashboard journey first with seeded defaults and a single human approver. Treat US1 as the demonstration MVP. Keep rollout gated until US2 reliably ends timed access. Add on-call elevation, channel decisions, team membership and policy administration as independently validated increments. For each increment land backend support before enabling its frontend. Run the integrated quickstart before rollout.
