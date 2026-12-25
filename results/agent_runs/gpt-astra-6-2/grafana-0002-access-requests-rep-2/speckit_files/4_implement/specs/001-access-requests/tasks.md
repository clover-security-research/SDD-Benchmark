---
description: "Implementation tasks for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

Use [spec.md](spec.md) for acceptance, [plan.md](plan.md) and [research.md](research.md) for implementation decisions, [data-model.md](data-model.md) for persisted invariants, and [the API contract](contracts/access-requests.md) for every transport. Source paths are repository-relative. Within a phase, tasks marked [P] can run together as described below. Write the indicated regression tests before implementing each story.

## Phase 1: Setup

- [X] T001 [P] Register the disabled accessRequests toggle in `pkg/services/featuremgmt/registry.go` and run make gen-feature-toggles.
- [X] T002 [P] Define operator settings in `conf/defaults.ini` and parse and validate enablement, duration ceiling, worker interval, cross-org admission, cache TTL and permitted destinations in `pkg/setting/access_requests.go` using the contract defaults.

## Phase 2: Foundation

- [X] T003 Create org-scoped domain types and typed service/store boundaries in `pkg/services/accessrequests/model.go`. Implement the canonical field definitions below.
  - [data-model.md](data-model.md) — `Org settings.Org ID`, `Org settings.local enablement`, `Org settings.elevation enablement`, `Org settings.default policy reference`, `Org settings.revision`.
  - [data-model.md](data-model.md) — `Home policy.Org`, `Home policy.home kind and UID`, `Home policy.home kind`, `Home policy.UID`, `Home policy.revision`, `Home policy.allowed kinds`, `Home policy.named users and teams`, `Home policy.named users`, `Home policy.teams`, `Home policy.required votes`, `Home policy.default and maximum term`, `Home policy.default`, `Home policy.maximum term`, `Home policy.permanent membership option`, `Home policy.optional contact point and schedule`, `Home policy.optional contact point`, `Home policy.schedule`.
  - [data-model.md](data-model.md) — `Elevation delegation.Owning org`, `Elevation delegation.authorized home`, `Elevation delegation.maximum basic role`, `Elevation delegation.permitted decision makers or schedule`, `Elevation delegation.revision`.
  - [data-model.md](data-model.md) — `Schedule configuration.Org`, `Schedule configuration.policy revision`, `Schedule configuration.provider and region`, `Schedule configuration.provider`, `Schedule configuration.region`, `Schedule configuration.approved destination`, `Schedule configuration.selector and encrypted secret references`, `Schedule configuration.selector`, `Schedule configuration.encrypted secret references`.
  - [data-model.md](data-model.md) — `Request.Opaque UID`, `Request.org`, `Request.requester`, `Request.kind`, `Request.target kind/UID`, `Request.home kind/UID`, `Request.level`, `Request.term`, `Request.justification`, `Request.timestamps`, `Request.policy revision`, `Request.threshold`, `Request.state`, `Request.version`, `Request.optional grant to extend`.
  - [data-model.md](data-model.md) — `Submission snapshot.Request UID`, `Submission snapshot.limited target label`, `Submission snapshot.restricted inventory fields`, `Submission snapshot.resolved user IDs`, `Submission snapshot.contact-point UID and Slack destination details`, `Submission snapshot.contact-point UID`, `Submission snapshot.Slack destination details`.
  - [data-model.md](data-model.md) — `Decision and history.Request UID`, `Decision and history.ordered event sequence`, `Decision and history.actor type and ID`, `Decision and history.actor type`, `Decision and history.ID`, `Decision and history.timestamp`, `Decision and history.channel`, `Decision and history.action`, `Decision and history.optional reason and associated grant`, `Decision and history.optional reason`, `Decision and history.associated grant`.
  - [data-model.md](data-model.md) — `Grant.UID`, `Grant.unique originating request UID`, `Grant.beneficiary`, `Grant.owning org`, `Grant.entitlement key and value`, `Grant.entitlement key`, `Grant.value`, `Grant.start`, `Grant.optional end`, `Grant.state`, `Grant.version`, `Grant.end reason`, `Grant.reminder generation`.
  - [data-model.md](data-model.md) — `Entitlement contribution.Grant UID`, `Entitlement contribution.org`, `Entitlement contribution.beneficiary`, `Entitlement contribution.entitlement type`, `Entitlement contribution.target UID`, `Entitlement contribution.granted value`, `Entitlement contribution.applied revision`.
  - [data-model.md](data-model.md) — `Entitlement projection.Unique org/user/entitlement/target key`, `Entitlement projection.independent assignment and revision`, `Entitlement projection.independent assignment`, `Entitlement projection.revision`, `Entitlement projection.effective value`, `Entitlement projection.desired and acknowledged write revisions`, `Entitlement projection.desired`, `Entitlement projection.acknowledged write revisions`.
  - [data-model.md](data-model.md) — `Delivery and inbox.Immutable event ID`, `Delivery and inbox.request or grant`, `Delivery and inbox.org`, `Delivery and inbox.recipient or contact point`, `Delivery and inbox.channel`, `Delivery and inbox.delivery state`, `Delivery and inbox.attempts`, `Delivery and inbox.due time and external message binding`, `Delivery and inbox.due time`, `Delivery and inbox.external message binding`.
- [X] T004 Register additive schema and migrations in `pkg/services/sqlstore/migrations/access_requests.go` and the migration registry. Implement all model records, unique vote/grant/delivery constraints, idempotency storage, authorization generations, paged inbox/history and due-work indexes across all three SQL dialects.
- [X] T005 Implement transaction-context-aware repository operations, conditional version updates, append-only events and atomic work enqueue in `pkg/services/accessrequests/store.go`. Claim bounded batches with expiring leases and fence stale acknowledgements.
- [X] T006 [P] Resolve canonical target/home and ownership in `pkg/services/accessrequests/policy.go`. Apply nearest-home inheritance, global/org gates, delegation, allowed levels, term bounds, named user/team expansion, home-admin defaults, eligible org-admin fallback and self-exclusion. Return approval availability even when the threshold cannot be met.
- [X] T007 [P] Implement serialized standing assignments and grant contributions in `pkg/services/accessrequests/projection.go`. Preserve independent equal-value writes from native, bulk, provisioning and sync paths. Recompute effective access on every change. Share the native transaction locally or persist and reconcile versioned intent before acknowledgement for remote writers.
- [X] T008 Integrate generation-aware native access and identity reads in `pkg/services/accesscontrol/cacheutils.go` and the authn role/membership loaders under `pkg/services/authn/authnimpl/`. Commit beneficiary generations with effective changes and check freshness on ordinary requests across nodes.
- [X] T009 Register the service, worker and authenticated API group in `pkg/server/wire.go`, `pkg/registry/backgroundsvcs/background_services.go` and `pkg/api/api.go`. Enforce CSRF on session writes, derive actor and org server-side, implement contract errors and keep cleanup running when admission closes. Regenerate Wire with make gen-go.

## Phase 3: US1 — Ask from a resource link (P1, MVP)

**Independent test.** Start as a None-role user at a restricted dashboard. Submit, review as an eligible owner, approve and observe the original tab open. Repeat across organizations and check membership before and after approval.

- [X] T010 [P] [US1] Cover preview/create/detail/list/cancel and single web approval in `pkg/api/access_requests_test.go`, including ambiguous owners, invisible fields, duplicate submission, concurrent final votes and normal endpoint access after apply and expiry.
- [X] T011 [P] [US1] Cover masked errors, capability fallback, safe routing display and navigation after confirmed application in `public/app/features/access-requests/ResourceRequest.test.tsx`.
- [X] T012 [US1] Implement allowlisted preview and immutable submission snapshot projection in `pkg/services/accessrequests/card.go`. Apply FR-004 viewer checks to every field on each read and notification, sanitize URLs and suppress unavailable cross-org previews.
- [X] T013 [US1] Implement creation, idempotent retries/body conflicts, requester cancellation, filtered cursor lists and authorized detail/history in `pkg/services/accessrequests/requests.go`. Recompute admission on submit and commit routing, snapshot and delivery intent together.
- [X] T014 [US1] Implement shared decision transaction in `pkg/services/accessrequests/decision.go`: recheck target, gate, authority and threshold, serialize distinct votes/denial against closure, record actor/channel and emit one grant intent on final approval. Return retry/conflict outcomes per contract.
- [X] T015 [US1] Apply and revert dashboard/folder direct permissions in `pkg/services/accessrequests/resource.go` and implement real scoped data source Query/Edit/Admin writes in `pkg/services/accesscontrol/ossaccesscontrol/datasource.go`. Integrate native independent writes with projection and confirm effective rights before exposing approval. Create missing cross-org membership at None only on successful approval and retain it on expiry.
- [X] T016 [US1] Implement startup and periodic deadline reconciliation in `pkg/services/accessrequests/worker.go` using leased work, current deadline/version and native reversion. Recover partial apply/revert, including when admission is disabled.
- [X] T017 [US1] Expose preview, submit, mine/inbox, detail, cancel and web decision endpoints in `pkg/api/access_requests.go` per contract, with signed-in None-role access and server-projected results.
- [X] T018 [US1] Add RTK Query client and shared preview/form/card, requester list and owner inbox with web decisions in `public/app/features/access-requests/api.ts`, `public/app/features/access-requests/RequestCard.tsx` and `public/app/features/access-requests/RequestsPage.tsx`. Register routes in `public/app/routes/routes.tsx`.
- [X] T019 [US1] Mount `public/app/features/access-requests/ResourceRequest.tsx` on blocked dashboard, browse-folder and connection/data-source pages. Render contract levels, default term, reason and safe routing, poll pending cards, switch owning org and retry the ordinary resource route after apply. Preserve ordinary error pages when preview is unavailable.

## Phase 4: US2 — Decide from inbox, email or Slack (P1)

**Independent test.** Seed a two-vote folder request. Vote from Slack, repeat as the same person from email, then decide as a second person. Verify grant count, history and the original message. Repeat with denial and an ineligible requester-admin.

- [X] T020 [P] [US2] Test authenticated email attribution, notification paging and verified/mismatched/replayed Slack interactions in `pkg/api/access_requests_channels_test.go`. Check cross-channel duplicate votes, denial after one vote and current eligibility.
- [X] T021 [P] [US2] Test deduplicated delivery, retries, projected content and webhook-only follow-up in `pkg/services/accessrequests/delivery_test.go`, including self-exclusion and insufficient approvers.
- [X] T022 [US2] Implement individual in-app and email notices, signed request-bound email context and paged recipient notifications in `pkg/services/accessrequests/delivery.go` and `pkg/api/access_requests.go`. Dispatch committed events with retry/backoff and preserve attribution only on an authenticated explicit decision.
- [X] T023 [US2] Implement org-scoped contact-point resolution, safe bot/webhook posting, saved original message binding, edits and link-based follow-up in `pkg/services/accessrequests/slack.go`. Reflect decision actor, progress and duration.
- [X] T024 [US2] Register the installation-scoped Slack callback in `pkg/api/access_requests_slack.go`. Verify original bytes and freshness before parsing actions, bind installation/workspace/channel/message/request, resolve one eligible verified account and reuse the decision command. Handle retries and signed-in fallback per contract.
- [X] T025 [US2] Extend `public/app/features/access-requests/RequestsPage.tsx` and `public/app/features/access-requests/RequestCard.tsx` with notification links, authenticated email arrival, state filters, chronological channel/actor history, remaining approvals and unavailable/closed states.

## Phase 5: US3 — End or extend access (P1)

**Independent test.** Seed a temporary grant, add overlapping and independent access, request an extension from its reminder, then race approval with expiry or revocation. Verify the deadline, history and remaining ordinary rights.

- [X] T026 [P] [US3] Test extension/revocation contracts and multi-connection SQL races in `pkg/services/accessrequests/lifecycle_integration_test.go`. Cover both overlap orders, equal standing writes, late votes and next-request rights on a second node.
- [X] T027 [P] [US3] Test reminder boundaries, stale generations, retries, restart and disablement in `pkg/services/accessrequests/worker_test.go` with controlled time and testing/synctest.
- [X] T028 [US3] Implement reminders, revoke and linked extensions in `pkg/services/accessrequests/lifecycle.go`; hook worker, delivery and decision processing into these operations. Serialize against the active grant, retain its UID, extend from the former deadline, and cancel pending extensions with history when expiry/revocation wins.
- [X] T029 [US3] Add beneficiary extension and currently authorized revocation endpoints in `pkg/api/access_requests.go` and reminder, Extend, Revoke and linked-history controls in `public/app/features/access-requests/RequestCard.tsx`. Confirm ordinary reversion before reporting completion.

## Phase 6: US4 — Elevate during an incident (P2)

**Independent test.** Under an org-authorized folder policy, submit as on-duty and off-duty Viewers. Check ordinary Editor access and its reversion for the former and pending human review for the latter.

- [X] T030 [P] [US4] Cover provider fixtures, pagination, region, verified emails, network/selector bounds, credential isolation, shift boundaries and policy changes during lookup in `pkg/services/accessrequests/schedule_test.go`.
- [X] T031 [P] [US4] Cover dashboard-originated elevation, two-vote schedule satisfaction, human fallback, unauthorized delegation and independent role replacement in `pkg/services/accessrequests/elevation_test.go`. Assert ordinary org operations after apply/revert.
- [X] T032 [US4] Implement IRM, PagerDuty, Opsgenie US/EU and custom HTTPS adapters in `pkg/services/accessrequests/schedule.go`. Apply contract connection-time destination checks, secret storage, bounded selection/pagination, verified email normalization and revision/shift-limited cache. Share resolver with masked, cache-free draft/saved source diagnostics.
- [X] T033 [US4] Implement org-role projection and delegated elevation in `pkg/services/accessrequests/elevation.go`. Connect normal org-role writes, preserve independent changes and last-admin safeguards, recheck authorization/revision after network I/O and record On-call schedule only on a verified current match. Route indeterminate lookups to humans.
- [X] T034 [US4] Integrate `public/app/features/access-requests/ElevationRequest.tsx` into the incident dashboard menu using the common form and server capabilities for role and term. Display the policy home and owning-org privilege scope.

## Phase 7: US5 — Join a team (P2)

**Independent test.** Request Member from a team page under timed and permanent policies. Verify ordinary membership and survival of independent membership or admin status on revocation.

- [X] T035 [P] [US5] Test timed/permanent approval, independently synced members and admin preservation in `pkg/services/accessrequests/membership_test.go`.
- [X] T036 [P] [US5] Test the policy-dependent term choices and submission from the team page in `public/app/features/access-requests/TeamRequest.test.tsx`.
- [X] T037 [US5] Implement team Member projection in `pkg/services/accessrequests/membership.go`, integrate team service and sync writers, and enforce team-home policy on preview, submit and apply, including explicit permanent terms.
- [X] T038 [US5] Mount the shared membership form in `public/app/features/teams/TeamPages.tsx`. Render allowed terms from preview and update ordinary team membership after approval.

## Phase 8: US6 — Set local approval rules (P2)

**Independent test.** Configure a parent policy and two children. Override one child, restore inheritance and disable elevation org-wide. Compare preview and API submission, including stale edits and unauthorized delegation changes.

- [X] T039 [P] [US6] Cover settings, policy CRUD, delegation and test-source contracts in `pkg/api/access_requests_policy_test.go`, including revision conflicts, receiver permissions, write-only secrets, redacted samples and no diagnostic side effects.
- [X] T040 [P] [US6] Cover inherited versus local settings, webhook capabilities, duration bounds and credential editing in `public/app/features/access-requests/PolicyEditor.test.tsx`.
- [X] T041 [US6] Implement authorized revision-checked override writes/deletion, org settings/defaults and independent delegation administration in `pkg/services/accessrequests/policy_admin.go`. Validate receiver access and settings, preserve omitted credentials, and invalidate effective policy/source caches.
- [X] T042 [US6] Expose policy, settings, delegation and test-source routes in `pkg/api/access_requests_policy.go` using the contract authorities and runtime source resolver for saved/draft settings.
- [X] T043 [US6] Add `public/app/features/access-requests/PolicyEditor.tsx` beside home Permissions and `public/app/features/admin/AccessRequestsSettings.tsx` under Administration → Users and access. Expose inheritance/reset, approvers, threshold, terms, routing capabilities, masked source tests, org gates and delegation according to authority.

## Phase 9: Polish and cross-cutting verification

- [X] T044 [P] Implement bounded collectors and structured lifecycle events in `pkg/services/accessrequests/metrics.go` and `pkg/services/accessrequests/audit.go`. Follow `contribute/backend/instrumentation.md` for single registration. Cover FR-016 dimensions, authoritative active count and OSS/Enterprise audit bindings with stable event IDs and redaction.
- [X] T045 [P] Add multi-session Playwright acceptance in `e2e-playwright/various-suite/access-requests.spec.ts` using isolated requester, approver and notification fixtures. Check ordinary rights and requester routing comprehension against SC-004.
- [X] T046 Run generation and regression commands from `specs/001-access-requests/plan.md` and `specs/001-access-requests/quickstart.md`, including i18n extraction, targeted Go/Jest/Playwright and SQL matrix runs. Validate replica freshness, expiry interval, on-call median, mixed-version capability handling and rollback/drain. Record timing results and the post-launch cohort/baseline measurement procedure for SC-002/003 in the quickstart.

## Dependencies and parallel execution

Setup → foundation → US1. US2, US3 and US5 build on US1. US4 uses the shared lifecycle from US3. US6 integrates US4 diagnostics and configures all supported kinds. Complete all six stories before final qualification. In the foundation, finish T003–T005 before starting T006 and T007 together.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T010 API scenarios and T011 component scenarios |
| US2 | T020 channel contracts and T021 delivery retries |
| US3 | T026 database races and T027 worker timing |
| US4 | T030 provider fixtures and T031 elevation behavior |
| US5 | T035 native membership and T036 form behavior |
| US6 | T039 policy API and T040 editor behavior |

Integrate shared handler, worker and card edits sequentially. Seed policies, pending requests or grants for each independent test so later UI is unnecessary.

## Implementation strategy

Deliver US1 first as the smallest end-to-end slice with signed-in web approval, ordinary resource access and automatic expiry. Add decision channels, lifecycle controls, incident elevation, team membership and policy administration in the listed order. For each increment, review and deploy backend contract changes separately before frontend integration. Keep admission disabled until upgraded workers and ordinary-access checks pass the quickstart.
