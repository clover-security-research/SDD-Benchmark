---
description: "Dependency-ordered implementation tasks for Access Requests & Just-in-Time Access"
---

# Tasks — Access Requests & Just-in-Time Access

**Input** — Design documents in `specs/001-access-requests/`, including `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/interfaces.md`, and `quickstart.md`.

**Format** — `[ID] [P?] [Story?] Description`. Tasks marked [P] have distinct file ownership and can run together once their prerequisites are complete. Paths are relative to the repository root. Proposed new files follow the package structure in the plan.

## Phase 1 — Setup

- [ ] T001 [P] Register the disabled-by-default accessRequests toggle in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`.
- [ ] T002 [P] Add instance options in `conf/defaults.ini` and `pkg/setting/setting.go` for the disabled-by-default enable switch, duration cap, cross-org switch, expiry cadence, schedule freshness and operator-authorized schedule destinations. Enforce the instance cap and defaults in `data-model.md`.

## Phase 2 — Foundational

- [ ] T003 Add and register additive SQL migrations for requests, policies, decisions, grants, entitlement contributions and delivery in `pkg/services/sqlstore/migrations/access_requests_mig.go` and `pkg/services/sqlstore/migrations/migrations.go`. Enforce the identities and uniqueness in `data-model.md` for Access request.ID, Approval policy.org, Approval policy.home kind/UID, Decision.Request ID, Decision.Grafana actor or schedule evidence reference, Access grant.Grant ID, Access grant.original request ID, Entitlement and contribution.org, Entitlement and contribution.grantee, Entitlement and contribution.entitlement kind and target, and Delivery.idempotency key. Add the request, entitlement, deadline and worker indexes.
- [ ] T004 Implement typed org-scoped workflow storage, transactions, revision checks and durable fenced claims in `pkg/services/accessrequests/store.go`. Follow `data-model.md` for Access request.org, Access request.requester, Access request.status, Access request.revision, Access request.policy snapshot, Access request.candidate IDs, Access request.routing problem, Access request.timestamps, Approval policy.revision, Decision.approve/deny, Decision.channel, Decision.creation time, Access grant.grantee, Access grant.org, Access grant.entitlement references, Access grant.start, Access grant.optional end, Access grant.lifecycle state/version, Access grant.last application or removal error, Access grant.active deadline revision, Entitlement and contribution.independent baseline and revision, Entitlement and contribution.per-grant contribution, Entitlement and contribution.applied revision, Entitlement and contribution.reconciliation intent, Delivery.Event ID, Delivery.channel, Delivery.recipient or contact point, Delivery.request or grant ID, Delivery.event revision, Delivery.retry and lease state, and Delivery.Slack message reference.
- [ ] T005 [P] Implement owning-org target and home resolution, membership rules, route validation and safe disclosure projections in `pkg/services/accessrequests/targets.go`. Follow `data-model.md` for Access request.typed target and home, Access request.optional context dashboard UID, Resource summary.identifiers and disclosure-approved labels, Resource summary.effective limits, and Resource summary.safe routing summary. Cover explicit org disambiguation, root dashboards and generic unavailable responses.
- [ ] T006 Implement policy resolution and approver eligibility in `pkg/services/accessrequests/policy.go`. Follow `data-model.md` for Approval policy.configured approver user/team IDs, Approval policy.quorum, Approval policy.allowed kinds, Approval policy.default and maximum seconds, Approval policy.permanent-team flag, Approval policy.org enable/elevation flags, and Approval policy.same-org Slack contact point reference. Resolve nearest folder policy, org default, eligible home and org admins and team expansion. Exclude the requester, retain unresolved quorum as a routing problem and recheck eligibility at decision time.
- [ ] T007 Implement native entitlement reconciliation in `pkg/services/accessrequests/entitlements.go` and integrate ordinary writers in `pkg/services/accesscontrol/resourcepermissions/service.go`, `pkg/services/org/orgimpl/org.go`, and `pkg/services/team/teamimpl/team.go` through their owning implementations. Serialize baseline and contribution changes including same-value writes, preserve independent and overlapping access, retain cross-org role None membership and invalidate permission and identity caches across replicas. Make the native authorization paths see changes on the next check.
- [ ] T008 Implement fenced apply and expiry processing in `pkg/services/accessrequests/worker.go`. Start the grant clock after access is effective, keep application failures visible as Applying, and publish Expired or Revoked after successful cleanup. Use indexed bounded work and consistent deadlines, retry transient failures, and keep expiry and revocation available when submissions are disabled.
- [ ] T009 Wire the service and background worker through `pkg/server/wire.go` and `pkg/registry/backgroundsvcs/background_services.go`, register the owning-org API route group in `pkg/api/api.go`, and run `make gen-go`. Apply session and authorized automation checks and the error conventions in `contracts/interfaces.md`.

## Phase 3 — US1 · Request access from a resource link (P1, MVP)

**Goal** — Request and receive scoped dashboard, folder or data source access from a restricted link.

**Independent test** — Open a restricted dashboard, submit View and approve as the folder admin. Verify the request page returns the requester to the dashboard after access applies. Repeat across orgs and verify role None membership plus the approved permission.

- [ ] T010 [P] [US1] Add preview, submit, detail, list and approve contract cases in `pkg/api/access_requests_test.go` and restricted-entry/card tests in `public/app/features/accessrequests/RequestCard.test.tsx`. Cover role None, org ambiguity, unauthorized disclosure and cross-org enabled/disabled behavior.
- [ ] T011 [P] [US1] Add native resource grant and cleanup acceptance cases in `pkg/services/accessrequests/resource_grants_test.go` for dashboard, folder and data source access in legacy and active alternate authorization paths.
- [ ] T012 [US1] Implement preview, idempotent submission, immutable summary, viewer-filtered request detail and paged My requests in `pkg/services/accessrequests/requests.go`. Share validation and apply `data-model.md` for Access request.level, Access request.trimmed justification, and Access request.duration or permanent selection.
- [ ] T013 [US1] Implement the authenticated Grafana decision path in `pkg/services/accessrequests/decisions.go`, including serialized approval/denial, distinct eligible actors, quorum and one durable grant intent per request. Add preview, submit, detail, mine and decision handlers in `pkg/api/access_requests.go`.
- [ ] T014 [US1] Implement dashboard, folder and data source grants in `pkg/services/accessrequests/resource_grants.go`. Apply only the approved access and provision cross-org membership at role None. Implement scoped Query/Edit/Admin for the OSS data source path through `pkg/services/accesscontrol/resourcepermissions/service.go` and the owning authorization implementation.
- [ ] T015 [US1] Build the RTK Query API, shared request card, timeline, My requests and authenticated review page in `public/app/features/accessrequests/api.ts`, `public/app/features/accessrequests/RequestCard.tsx` and `public/app/features/accessrequests/RequestPages.tsx`. Render text safely, localize strings, poll Pending/Applying, and redirect only after Ready to the canonical owning-org target.
- [ ] T016 [US1] Route eligible restricted dashboard, folder and data source views to the card in `public/app/routes/routes.tsx`, `public/app/features/dashboard/containers/DashboardPageError.tsx`, `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx` and `public/app/features/datasources/components/DataSourceTabPage.tsx`. Use safe generic unavailable behavior for unresolved links.
- [ ] T017 [US1] Add in-app and email outcome delivery for the requester through durable intents in `pkg/services/accessrequests/requester_notices.go`.

## Phase 4 — US2 · Decide where approvers work (P1)

**Goal** — Route requests to eligible approvers and record decisions consistently from Grafana, email links and verified Slack actions.

**Independent test** — Submit under a two-approver policy and record partial approval from Slack. Use email or the inbox for a distinct decision, verify the same Slack card updates, and confirm a requester who is also an admin receives no approval prompt and cannot decide.

- [ ] T018 [P] [US2] Add inbox, channel attribution, replay, denial and verified versus link-only Slack contract cases in `pkg/api/access_requests_channels_test.go`.
- [ ] T019 [P] [US2] Add distinct-actor and concurrent-decision tests in `pkg/services/accessrequests/decisions_test.go` and inbox filtering tests in `public/app/features/accessrequests/InboxPage.test.tsx`.
- [ ] T020 [US2] Add the authorized state-filtered inbox and server-issued authenticated review-link channel context in `pkg/services/accessrequests/review.go` and `pkg/api/access_requests.go`. Attribute email and fallback Slack decisions without trusting client channel input.
- [ ] T021 [US2] Deliver in-app and SMTP approver prompts and post one updatable Slack card via the owning-org alerting contact point in `pkg/services/accessrequests/approver_notices.go` and `pkg/services/accessrequests/slack.go`. Store channel and timestamp, order partial and terminal updates, and use authenticated fallback links where verification is unavailable.
- [ ] T022 [US2] Add dedicated Slack interaction handling in `pkg/api/access_requests_slack.go` and `pkg/services/accessrequests/slack.go`. Verify signature, timestamp, installation, workspace, action binding and actor mapping before invoking the shared decision path. Acknowledge verified retries idempotently.
- [ ] T023 [US2] Add the inbox, state filter and decision UI in `public/app/features/accessrequests/InboxPage.tsx` and register it in `public/app/routes/routes.tsx`.

## Phase 5 — US3 · Elevate during an incident (P1)

**Goal** — Give eligible on-call responders temporary org Editor or Admin access and route other requests to human reviewers.

**Independent test** — Submit a two-hour Editor request from a dashboard with a verified on-call match. Check effective role, schedule attribution and expiry. Repeat with missing, failed or ambiguous lookup and quorum two to verify human review.

- [ ] T024 [P] [US3] Add schedule adapter, redaction, freshness and fallback tests in `pkg/services/accessrequests/schedules_test.go` and elevation request contract tests in `pkg/api/access_requests_elevation_test.go`.
- [ ] T025 [P] [US3] Add role reconciliation and expiry tests in `pkg/services/accessrequests/role_grants_test.go` and elevation entry tests in `public/app/features/accessrequests/ElevationEntry.test.tsx`.
- [ ] T026 [US3] Implement IRM, PagerDuty, US/EU Opsgenie and custom HTTPS adapters in `pkg/services/accessrequests/schedules.go`. Follow `data-model.md` for Approval policy.optional schedule source, Schedule source.Policy reference, Schedule source.provider and region, Schedule source.schedule ID or authorized destination reference, Schedule source.email extraction configuration, and Schedule source.encrypted credentials or secret reference and Schedule source.Cache. Bound requests and responses, enforce operator-authorized destinations through DNS and redirects, and cache by org, policy and revision with fetch time and freshness.
- [ ] T027 [US3] Implement eligible elevation and single-quorum automated review in `pkg/services/accessrequests/elevation.go` and `pkg/services/accessrequests/decisions.go`. Verify a unique current match against the requester's verified email and record schedule evidence. Fall back to human review otherwise.
- [ ] T028 [US3] Apply and restore native org roles through `pkg/services/accessrequests/role_grants.go` and the owning role implementation in `pkg/services/org/orgimpl/org.go`. Require existing org membership and preserve independent role changes.
- [ ] T029 [US3] Add dashboard-context and global elevation entry points in `public/app/features/dashboard-scene/scene/dashboard-controls-menu/DashboardControlsMenu.tsx`, `public/app/routes/routes.tsx` and `public/app/features/accessrequests/ElevationEntry.tsx`.

## Phase 6 — US4 · Join a team (P2)

**Goal** — Request time-limited or policy-enabled permanent team membership.

**Independent test** — Submit Member from a team's page and approve as a team admin. Verify permanent membership has no expiry. Under a time-limited policy verify both caps and eventual cleanup.

- [ ] T030 [P] [US4] Add team-member preview and submit contract coverage in `pkg/api/access_requests_team_test.go` and team request UI tests in `public/app/features/accessrequests/TeamRequestAction.test.tsx`.
- [ ] T031 [P] [US4] Add native team contribution and permanent versus temporary cleanup tests in `pkg/services/accessrequests/team_grants_test.go`.
- [ ] T032 [US4] Validate the team home, existing owning-org membership and permanence eligibility in `pkg/services/accessrequests/requests.go`. Apply and reconcile Member in `pkg/services/accessrequests/team_grants.go` through the native membership writer in `pkg/services/team/teamimpl/team.go`.
- [ ] T033 [US4] Add the Member action and applicable duration options in `public/app/features/teams/TeamPages.tsx` and `public/app/features/accessrequests/TeamRequestAction.tsx`.

## Phase 7 — US5 · Extend or end a grant (P2)

**Goal** — Remind requesters before expiry, repeat review for extensions and allow authorized early revocation.

**Independent test** — Use a reminder to extend a temporary grant, verify approval advances the same deadline, then revoke and check independent access survives. Try approving a linked extension after the parent has ended.

- [ ] T034 [P] [US5] Add extension and revoke contract cases in `pkg/api/access_requests_grants_test.go` and reminder/extension UI cases in `public/app/features/accessrequests/GrantActions.test.tsx`.
- [ ] T035 [P] [US5] Add deadline race, overlap, obsolete reminder and failed cleanup retry tests in `pkg/services/accessrequests/lifecycle_test.go`. Use controlled time and test the SQL claims on supported engines.
- [ ] T036 [US5] Implement linked requests and atomic deadline updates in `pkg/services/accessrequests/extensions.go`. Follow `data-model.md` for Access request.optional linked grant ID and the extension lifecycle rules. Reapply current policy and eligible on-call review, preserve the original grant and close invalidated extensions with the applicable outcome.
- [ ] T037 [US5] Implement deadline-revision reminders, early revoke and ending-state projection to originals and extensions in `pkg/services/accessrequests/lifecycle.go` and `pkg/services/accessrequests/worker.go`. Deliver reminders through the requester notice path in `pkg/services/accessrequests/requester_notices.go`.
- [ ] T038 [US5] Add extension and revoke handlers in `pkg/api/access_requests.go` and the reminder deep link, linked form and authorized revoke action in `public/app/features/accessrequests/GrantActions.tsx`.

## Phase 8 — US6 · Configure approval policy (P2)

**Goal** — Let authorized administrators manage applicable policies and verify schedule mappings.

**Independent test** — Preview a child-folder request using an inherited parent policy, set a child override and verify effective routing and limits change. Test the configured schedule and verify safe output.

- [ ] T039 [P] [US6] Add policy GET/PUT/DELETE and schedule-test contract cases in `pkg/api/access_requests_policies_test.go`. Cover inheritance, stale revisions, authorization and redaction.
- [ ] T040 [P] [US6] Add policy form and placement tests in `public/app/features/accessrequests/PolicyEditor.test.tsx` for inherited and local policy, eligibility and schedule test output.
- [ ] T041 [US6] Expose authorized, revision-checked policy edits, deletes and effective reads in `pkg/services/accessrequests/policy_admin.go` and `pkg/api/access_requests_policies.go`. Validate policy and instance limits, owning-org references and Slack update capability. Protect credentials and reuse the authorized schedule path for sanitized test output.
- [ ] T042 [US6] Build the policy editor and place its links beside folder, data source and team Permissions and under org administration using `public/app/features/accessrequests/PolicyEditor.tsx`, `public/app/features/browse-dashboards/components/FolderDetailsActions/FolderDetailsActions.tsx`, `public/app/features/datasources/components/DataSourceTabPage.tsx`, `public/app/features/teams/TeamPages.tsx` and `public/app/routes/routes.tsx`. Expose org enablement, elevation controls and the default policy to org admins.

## Phase 9 — Polish and cross-cutting concerns

- [ ] T043 Instrument workflow counts by kind and state, decision latency by channel, active grants and lookup errors by provider in `pkg/services/accessrequests/metrics.go`. Use the injected registry and bounded labels. Follow `contribute/backend/instrumentation.md`.
- [ ] T044 Emit structured creation, decision, application, removal and policy events in `pkg/services/accessrequests/audit.go` and wire the optional Enterprise audit sink through `pkg/server/wire.go` where the overlay provides it.
- [ ] T045 Exercise the six stories and gated states in `e2e-playwright/various-suite/access-requests.spec.ts` and run `specs/001-access-requests/quickstart.md`. Run the Go, Jest and SQL matrix suites, including concurrent replica claims and native authorization checks. Measure median on-call submission to usable access and healthy default-cadence expiry under concurrent load, including queue time.
- [ ] T046 Record rollout acceptance evidence in `specs/001-access-requests/quickstart.md` against the milestones and measures in `specs/001-access-requests/spec.md`. Capture first-attempt completion during preview and establish the comparable ticket classification and partner Admin baselines for post-launch measurement.

## Dependencies and execution order

```text
Setup → Foundation → US1
                       ├─ US2 (shared decision and requester notice paths)
                       ├─ US3 (shared request and grant paths)
                       └─ US4 (shared request and grant paths)
US1 + US3 → US5 (grant lifecycle and schedule review for extensions)
US1 + US2 + US3 → US6 (effective preview, Slack contact points and schedule tests)
US1–US6 → Cross-cutting validation
```

Tests in each story precede implementation. Use policy fixtures for US1–US5, including a Slack test contact point on a production-folder policy for US2 and a deterministic schedule for US3 and existing seeded grants for US5. Schedule work that edits shared files sequentially, especially `pkg/api/access_requests.go`, `pkg/services/accessrequests/decisions.go` and `public/app/routes/routes.tsx`.

### Parallel examples

| Story | Tasks that can run together |
| --- | --- |
| US1 | T010 contract and card tests with T011 resource grant tests |
| US2 | T018 channel contract tests with T019 decision and inbox tests |
| US3 | T024 schedule and contract tests with T025 role and entry tests |
| US4 | T030 contract and action tests with T031 team reconciliation tests |
| US5 | T034 contract and UI tests with T035 lifecycle tests |
| US6 | T039 policy contract tests with T040 editor tests |

## Implementation strategy

Complete setup and the foundation, then validate US1 independently as the MVP with fixture policies and authenticated Grafana approval. Add US2 and US3 for the remaining P1 workflows, then deliver team membership, grant management and policy administration. Stage backend and frontend changes as separate PRs under the disabled-by-default gates. Complete the cross-cutting validation before rollout.
