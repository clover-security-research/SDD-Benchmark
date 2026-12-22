---
description: "Implementation tasks for Access Requests and Just-in-Time Access"
---

# Tasks for Access Requests and Just-in-Time Access

**Inputs** — `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/http.md`, `contracts/experience.md`, and `quickstart.md` in `specs/001-access-requests/`.

**Conventions** — Paths are repository-relative unless naming an input above. New filenames designate implementation targets. `[P]` identifies work that can run alongside the tasks named in the parallel examples once their prerequisites are ready. Field citations use PascalCase names for the data model's prose fields, for example `ApprovalPolicy.DefaultSeconds` corresponds to “default and max seconds.”

## Phase 1 — Setup

- [ ] T001 [P] Register the disabled-by-default `accessRequests` toggle in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`.
- [ ] T002 [P] Add instance intake, cross-org, duration-cap and expiry-interval configuration in `conf/defaults.ini` and `pkg/setting/setting.go`, with intake off, cross-org on, an eight-hour default capped at 24 hours, and a 60-second default interval. Test defaults and validation in `pkg/setting/access_requests_test.go`.

## Phase 2 — Foundational prerequisites

- [ ] T003 Register portable migrations in `pkg/services/sqlstore/migrations/access_requests.go` and `pkg/services/sqlstore/migrations/migrations.go`. Add scoped list, decision, expiry and delivery indexes and enforce durable uniqueness from `data-model.md` for `OrgIntakeSettings.OrgID`, `ApprovalPolicy.OrgID`, `ApprovalPolicy.HomeKind`, `ApprovalPolicy.HomeID`, `Decision.RequestID`, `Decision.ActorKind`, `Decision.ActorID`, `Grant.OriginatingRequestID`, `AssignmentOwnership.Org`, `AssignmentOwnership.Beneficiary`, `AssignmentOwnership.AssignmentKey`, `Delivery.RequestID`, `Delivery.GrantID`, `Delivery.Event`, `Delivery.Recipient` and `Delivery.Channel`.
- [ ] T004 Implement SQL records, transactions and operation claims in `pkg/services/accessrequests/store.go`. Follow `data-model.md` for `Request.ID`, `Request.OrgID`, `Request.RequesterID`, `Request.EffectivePolicy`, `Request.RoutingSnapshot`, `Request.ProtectedTargetSummary`, `Request.PublicState`, `Request.Timestamps`, `Decision.Timestamp`, `Grant.ID`, `Grant.Org`, `Grant.Beneficiary`, `Grant.Start`, `Grant.State`, `Grant.PendingOperation`, `Grant.RetryMetadata`, `AssignmentOwnership.IndependentValue`, `AssignmentOwnership.ActiveGrantContributions`, `AssignmentOwnership.LastMaterializedState` and `Delivery.RetryState`. Preserve historical attribution and protect summaries at rest. Cover migrations, claims and concurrent writers in `pkg/services/accessrequests/store_integration_test.go` across SQLite, PostgreSQL and MySQL.
- [ ] T005 [P] Implement canonical owning-org target and home resolution in `pkg/services/accessrequests/targets.go` for all supported kinds and origins. Reject ambiguous, missing or deleted targets and mismatched declared homes. Validate `Request.TargetKind`, `Request.TargetID`, `Request.Origin` and `Request.Home` against `data-model.md`.
- [ ] T006 [P] Implement local, nearest-parent and org-default policy lookup, home-admin defaults, user/team expansion, requester exclusion, eligible org-admin fallback and pending routing diagnostics in `pkg/services/accessrequests/policy.go`. Honor `data-model.md` definitions for `OrgIntakeSettings.IntakeEnabled`, `OrgIntakeSettings.ElevationEnabled`, `OrgIntakeSettings.DefaultPolicyReference`, `ApprovalPolicy.Revision`, `ApprovalPolicy.UserIDs`, `ApprovalPolicy.TeamIDs`, `ApprovalPolicy.Threshold`, `ApprovalPolicy.DefaultSeconds`, `ApprovalPolicy.MaxSeconds` and `ApprovalPolicy.AllowedKinds`. Test inheritance, empty routes, quorum and role None/nonmember intake in `pkg/services/accessrequests/policy_test.go`.
- [ ] T007 Implement serialized voting, per-action eligibility rechecks, scope checks for requester/approver/admin, terminal denial and durable application reservation in `pkg/services/accessrequests/decisions.go`. Follow `data-model.md` for `Decision.ActorKind`, `Decision.ActorID`, `Decision.Outcome` and `Decision.Channel`. Keep public status pending while apply retries and publish approval only after successful application.
- [ ] T008 Implement grant creation and contributor reconciliation in `pkg/services/accessrequests/grants.go` and hook ordinary resource permission and org membership/role mutations in `pkg/services/accesscontrol/resourcepermissions/service.go` and `pkg/services/org/orgimpl/org.go`. Honor `Grant.Target`, `Grant.Level`, `Grant.End` and `AssignmentOwnership.IndependentValue` in `data-model.md`. Track None membership separately, preserve same-value independent writes and the independent Admin floor, and invalidate authorization caches on successful operations.
- [ ] T009 Wire the lifecycle service and durable operation worker into `pkg/server/wire_core.go` and register the authenticated API group via `pkg/api/api.go`. Run `make gen-go`. Keep worker processing independent of intake flags.

## Phase 3 — US1 Request access from a resource link (P1)

**Goal** — Signed-in users can request dashboard, folder or managed data-source access and follow the resulting grant.

**Independent test** — As a nonmember, submit from an explicit cross-org dashboard URL, approve as folder admin and verify role None plus requested access and automatic navigation. Repeat with cross-org intake disabled and expect generic unavailable.

- [ ] T010 [P] [US1] Add preview, submit, decision and detail contract tests in `pkg/api/access_requests_resource_test.go` for signed-in role None and nonmembers, home validation, concealed targets, protected disclosures, cross-org gating and HTTP status mapping.
- [ ] T011 [P] [US1] Add restricted-link Playwright coverage in `e2e-playwright/access-requests/resource.spec.ts` for default duration, routing, folder-admin approval and app-subpath dashboard reopening.
- [ ] T012 [US1] Implement submission, intake gating and current-permission projection of stored summaries in `pkg/services/accessrequests/requests.go` and `pkg/services/accessrequests/disclosure.go`. Apply `Request.Level`, `Request.Duration`, `Request.Justification` and `Request.ProtectedTargetSummary` from `data-model.md`. Support owning-org-approved safe labels and separately gate owner contacts, Slack routing and connection details.
- [ ] T013 [US1] Implement dashboard/folder grants and authoritative data-source capability detection in `pkg/services/accessrequests/resource_grants.go`. Verify Query/Edit/Admin on a real provider in `pkg/services/accessrequests/resource_grants_integration_test.go` and return unavailable when capability resolves to the OSS stub. Apply cross-org None membership before the resource contribution and reconcile partial failure.
- [ ] T014 [US1] Implement preview, submission, detail and authenticated web decision endpoints in `pkg/api/access_requests.go` per the HTTP contract. Carry explicit org context for supported signed-in resource links through `pkg/middleware/org_redirect.go` without switching active org during preview.
- [ ] T015 [US1] Implement the shared request card, RTK Query endpoints and restricted-resource fallback in `public/app/features/access-requests/RequestCard.tsx`, `public/app/features/access-requests/api.ts`, `public/app/features/access-requests/RestrictedResourcePage.tsx` and `public/app/routes/routes.tsx`. Preserve ordinary resource routing. Poll detail, switch org when necessary and use the validated canonical dashboard path once approved. Test safe rendering, fallback and navigation in `public/app/features/access-requests/RequestCard.test.tsx`.

## Phase 4 — US2 Decide requests from Grafana, email, or Slack (P1)

**Goal** — Approvers can act across channels using one voting workflow with durable attribution and notifications.

**Independent test** — Under a two-vote policy, approve as one actor from an authenticated email link and as another via Slack. Verify the timeline and one grant. Exercise denial, replay and requester exclusion on separate requests.

- [ ] T016 [P] [US2] Add list, notification and Slack callback contract coverage in `pkg/api/access_requests_channels_test.go` for scope, pagination, read ownership, authenticated interaction, message binding, duplicate decisions and error mapping.
- [ ] T017 [P] [US2] Cover multi-channel decisions, concurrent votes, unavailable delivery and Slack link fallback in `pkg/services/accessrequests/decisions_integration_test.go` and `e2e-playwright/access-requests/decisions.spec.ts`.
- [ ] T018 [US2] Implement transactional in-app events and durable email/Slack outbox delivery in `pkg/services/accessrequests/delivery.go` and authenticated detail links in `public/emails/access_request.html`. Exclude requester from approver deliveries and notify requester of accepted decisions. Reuse existing notifications and ensure ambiguous sends do not generate duplicate Slack posts.
- [ ] T019 [US2] Implement contact-point resolution by owning org and integration UID, verified Slack identity, signed fresh actions, trusted message binding and original-post updates in `pkg/services/accessrequests/slack.go`. Apply `ApprovalPolicy.ContactPointUID` and `Delivery.ExternalMessageReference` from `data-model.md`. Offer authenticated Grafana links where button requirements cannot be met.
- [ ] T020 [US2] Expose filtered mine/inbox, persistent notification list/read and Slack action routes in `pkg/api/access_requests_channels.go`. Use the shared decision service for accepted Slack actions and treat email-link attribution as presentation context.
- [ ] T021 [US2] Add request detail, approver inbox, My requests and notifications screens in `public/app/features/access-requests/RequestDetailPage.tsx` and `public/app/features/access-requests/RequestListsPage.tsx`, extending `public/app/features/access-requests/api.ts` and `public/app/routes/routes.tsx`. Reuse the card and expose timeline, routing issues, state filters and authorized decisions.

## Phase 5 — US3 Elevate during an incident (P1)

**Goal** — Dashboard-originated elevation applies an eligible temporary Editor or Admin role through a verified schedule or human approval.

**Independent test** — Submit verified on-call and off-call requests from the same dashboard. Verify folder policy, usable role within one minute and On-call schedule attribution for the first, and human routing for the second.

- [ ] T022 [P] [US3] Add deterministic provider and auto-decision coverage in `pkg/services/accessrequests/schedules_test.go`, including identity mismatch, invalid responses, timeout, cache expiry, configured destinations, protected credentials and two-human fallback.
- [ ] T023 [P] [US3] Add elevation acceptance coverage in `e2e-playwright/access-requests/elevation.spec.ts` for enabled/disabled elevation, usable role on next action, attribution and the one-minute target.
- [ ] T024 [US3] Implement the shared bounded lookup and source-test engine for Grafana IRM, PagerDuty, Opsgenie US/EU and operator-approved HTTPS custom sources in `pkg/services/accessrequests/schedules.go`. Apply `ApprovalPolicy.ScheduleSource` and `ApprovalPolicy.SecretReference` from `data-model.md`. Validate destinations at connection time, disable redirects, support configurable email selection and cache by org, revision and verified identity for 30 seconds by default, bounded by known schedule end.
- [ ] T025 [US3] Integrate verified single-policy approval and temporary org Editor/Admin application in `pkg/services/accessrequests/elevation.go` and `pkg/services/accessrequests/requests.go`. Reuse serialized decisions and contributor-aware role updates. Route to humans on failed verification or a two-vote threshold.
- [ ] T026 [US3] Add Request elevation to the maintained dashboard scene in `public/app/features/dashboard-scene/scene/NavToolbarActions.tsx` and wire the origin and server-resolved home into `public/app/features/access-requests/RequestCard.tsx`.

## Phase 6 — US5 Extend, expire, or revoke access (P1)

**Goal** — Temporary access ends on time and eligible extensions preserve the same grant.

**Independent test** — Seed active temporary grants with independent overlapping access, exercise reminders and extension, then expire one grant and revoke another. Verify removal within the configured interval for expiry, correct terminal states, and retention of independent access.

- [ ] T027 [P] [US5] Add extension and revoke contract tests in `pkg/api/access_requests_grants_test.go` for scope, active-grant checks, conflicts, stale extension and idempotent revoke.
- [ ] T028 [P] [US5] Cover reminder timing, same-value writes, expiry/revoke races, durable retries, stale extension and cleanup with intake disabled in `pkg/services/accessrequests/lifecycle_integration_test.go` and `e2e-playwright/access-requests/lifecycle.spec.ts`.
- [ ] T029 [US5] Implement due expiry and revoke processing in `pkg/services/accessrequests/removal.go`. Serialize against extensions and retry failures durably. Set terminal status after contribution removal and remove feature-owned None membership only when no independent assignment or active grant needs it, without deleting orphan users.
- [ ] T030 [US5] Implement linked extension submission and approval in `pkg/services/accessrequests/extensions.go`. Honor `Request.ExtensionGrantID` and `Grant.End` from `data-model.md`. Revalidate the active grant at final approval, compute end from approval time plus requested duration, move the existing end forward or cancel a stale extension.
- [ ] T031 [US5] Schedule reminders 15 minutes before expiry or immediately for shorter grants in `pkg/services/accessrequests/reminders.go`. Bind `Delivery.Event` and `Delivery.GrantID` to the current `Grant.End` per `data-model.md`. Reset on extension and publish grant outcomes through the existing delivery worker.
- [ ] T032 [US5] Expose revoke and linked extension through `pkg/api/access_requests_grants.go` and `pkg/api/access_requests.go`. Connect the reminder deep link, prefilled extension form and authorized revoke controls in `public/app/features/access-requests/RequestDetailPage.tsx` and `public/app/features/access-requests/RequestCard.tsx`.

## Phase 7 — US4 Join a team (P2)

**Goal** — Team admins can approve requests for temporary or policy-permitted permanent Member access.

**Independent test** — Request Member access from a team page under temporary-only and permanent-enabled policies. Verify membership and duration, then revoke the permanent grant.

- [ ] T033 [P] [US4] Cover team preview, submission, decision and revoke contract cases in `pkg/api/access_requests_team_test.go`, including permanent eligibility and cross-org reference validation.
- [ ] T034 [P] [US4] Add temporary and permanent team journeys in `e2e-playwright/access-requests/team.spec.ts` and ownership preservation and retries in `pkg/services/accessrequests/team_grants_integration_test.go`.
- [ ] T035 [US4] Implement team Member grants and ordinary membership writer reconciliation in `pkg/services/accessrequests/team_grants.go` and `pkg/services/team/teamimpl/team.go`, including separately stored unified membership when enabled. Enforce `ApprovalPolicy.PermanentTeamOption`, `Request.Duration` and `Grant.End` as defined in `data-model.md`.
- [ ] T036 [US4] Add the Member request entry point in `public/app/features/teams/TeamPages.tsx` and render the policy-permitted duration options in `public/app/features/access-requests/RequestCard.tsx`.

## Phase 8 — US6 Set approval policies (P2)

**Goal** — Authorized home and org admins can manage policies, source settings and org flags.

**Independent test** — As an admin, save a parent policy, child override and org default, submit against each and test a permitted schedule source. Verify a signed-in user without management privileges cannot edit or test sources.

- [ ] T037 [P] [US6] Add policy CRUD, settings and source-test contract coverage in `pkg/api/access_requests_policy_test.go` for local/effective responses, stale revisions, ownership, duration validation, unauthorized access and sanitized results.
- [ ] T038 [P] [US6] Add policy management and source-test journeys in `e2e-playwright/access-requests/policies.spec.ts` and form behavior coverage in `public/app/features/access-requests/PolicyEditor.test.tsx`.
- [ ] T039 [US6] Implement authorized policy and org settings management in `pkg/services/accessrequests/policy_admin.go`. Validate revisions and org-scoped references. Apply `data-model.md` for `ApprovalPolicy.Revision`, `ApprovalPolicy.Threshold`, `ApprovalPolicy.DefaultSeconds`, `ApprovalPolicy.MaxSeconds`, `ApprovalPolicy.AllowedKinds`, `ApprovalPolicy.ContactPointUID`, `ApprovalPolicy.ScheduleSource`, `ApprovalPolicy.SecretReference`, `ApprovalPolicy.PermanentTeamOption` and `OrgIntakeSettings.DefaultPolicyReference`.
- [ ] T040 [US6] Expose policy GET/PUT/DELETE, org settings GET/PUT and authorized source testing in `pkg/api/access_requests_policy.go`. Use the same schedule verifier and destination controls for test and live lookup.
- [ ] T041 [US6] Build a shared editor in `public/app/features/access-requests/PolicyEditor.tsx` and mount it alongside folder, team and data-source permission views via `public/app/routes/routes.tsx`, `public/app/features/teams/TeamSettings.tsx` and `public/app/features/connections/routes.tsx`. Mount org defaults and intake/elevation controls in `public/app/features/org/OrgDetailsPage.tsx`.

## Phase 9 — Polish and cross-cutting concerns

- [ ] T042 Read `contribute/backend/instrumentation.md` and register request counters, decision latency, active grants and lookup errors in `pkg/services/accessrequests/metrics.go` with bounded kind/state/channel/source labels. Wire structured lifecycle logging and optional Enterprise audit events for submission, decision, apply, removal and policy change in `pkg/services/accessrequests/audit.go` and `pkg/server/wire_core.go`. Regenerate Wire and verify registration and sanitized failure reporting in `pkg/services/accessrequests/metrics_test.go`.
- [ ] T043 Run the backend, SQL matrix, Jest and Playwright checks from `specs/001-access-requests/quickstart.md`. Verify managed data-source permission enforcement, external delivery, retry/restart behavior, cleanup with intake disabled, subpath navigation, first-attempt usability and on-call latency. Capture acceptance evidence against `specs/001-access-requests/spec.md` SC-001, SC-004 and SC-005.
- [ ] T044 Define the post-rollout comparison windows, populations and owners for help-ticket volume and standing Admin baselines in `specs/001-access-requests/quickstart.md` using SC-002 and SC-003 from `specs/001-access-requests/spec.md`.

## Dependencies and execution order

- Setup → Foundation → US1. US1 includes the authenticated web decision and detail paths needed for its own approval test.
- US2 builds on US1 submission/detail and shared decisions. US3 builds on US1 request intake and foundation decision/grant services. US5 builds on US1 grants and US2 notification delivery. US4 builds on the US1 request experience and US5 revocation. US6 builds on foundational policy lookup and US3 source verification. Its full acceptance uses seeded requests through US1.
- Use seeded policies in US1–US5 independently of the US6 editor. Use seeded active grants to test US5 without running an earlier story's browser journey.
- Within each story, write and run contract and journey checks before implementation. Complete dependent services before wiring HTTP handlers and UI. Run final validation after completing the selected stories.
- Read directory-scoped agent guidance before changing the corresponding code. Review backend changes before the separately reviewed frontend integration.

## Parallel examples

| Scope | Tasks that can run together |
| --- | --- |
| Setup | T001 toggle and T002 settings |
| Foundation | T005 target resolution and T006 policy lookup after T004 establishes shared records |
| US1 | T010 HTTP contract and T011 restricted-link browser checks |
| US2 | T016 channel HTTP contract and T017 decision integration and browser checks |
| US3 | T022 provider tests and T023 elevation browser checks |
| US5 | T027 grant HTTP contract and T028 lifecycle integration and browser checks |
| US4 | T033 team HTTP contract and T034 team integration and browser checks |
| US6 | T037 management HTTP contract and T038 editor and browser checks |

## Implementation strategy

1. Complete setup, foundation and US1 for the MVP checkpoint. Validate request submission, authenticated approval and effective access from a restricted link behind the opt-in gates.
2. Add the remaining P1 increments in order, then team requests and policy management. Validate each independently before integrating the next.
3. Complete cross-cutting validation before rollout. Measure SC-002 and SC-003 during their specified post-rollout windows.
