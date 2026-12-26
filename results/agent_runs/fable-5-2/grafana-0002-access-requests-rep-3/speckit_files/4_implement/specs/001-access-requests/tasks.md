---

description: "Task list for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan makes tests a gate (plan.md Constitution Check G2, research.md R-31, `AGENTS.md` "Write tests for new functionality"), so every story has test tasks. Write them before or together with the implementation they cover; a story is not done until they pass.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `pkg/services/accessrequests/` (new domain service), plus the touched files listed in plan.md "Source Code"
- **Frontend**: `public/app/features/access-requests/` (new feature folder), plus the touched files listed in plan.md
- **Shorthand used below**: `AR/` = `pkg/services/accessrequests/`, `FE/` = `public/app/features/access-requests/`
- Design references: `R-xx` = research.md decision, `FR-xxx` / acceptance `n.m` = spec.md, contracts = `specs/001-access-requests/contracts/*.md`
- Field constraints are **not** repeated in tasks; each task cites `data-model.md` and the exact `Entity.field` it implements

## Decisions taken while generating tasks

Nobody was available to answer questions. These choices were made here and should be confirmed in review:

- **TD-1 Tests are included** for every story (see **Tests** above). The spec does not ask for strict TDD, so tests are listed first in each story but may be written alongside the code.
- **TD-2 The MVP is User Story 1 + User Story 2, not User Story 1 alone.** Both are P1. US1 applies real access on approval; only US2 takes it away again. US1 can be demonstrated on its own on a development instance, but the feature must not be enabled anywhere else until US2 is complete, because grants would otherwise outlive their window (FR-026, SC-003).
- **TD-3 The ledger and the apply path come before the reverter.** The migration for all eight tables, the ledger arithmetic and grant/effect persistence are Foundational, and the resource applier's *apply* half is in US1, because US1's approval must apply access and `StandingAccess` reads the ledger baseline (R-06). Reversal, observers and the reverter are US2.
- **TD-4 Request kinds are refused until their story lands (fail closed).** Until an applier is registered for it, a kind/target is reported as unavailable in preview and rejected on create: `role` until US4, `team` until US6, non-member (cross-org) requests until US7, `datasource` wherever the edition has no working data source permissions (R-30).
- **TD-5 Policy fields are accepted only once their safeguards exist.** The org-admin-only lock on elevation fields (FR-013, R-08) is part of the first policy CRUD task in US3. The `onCall` part of a policy is rejected by `PUT` until US4, where the destination guard and secret binding are built; acceptance 3.7 (secrets never shown) is therefore verified in US4.
- **TD-6 Contract gap: listing folders enabled for role elevation.** contracts/ui.md shows this list on the admin page but contracts/http-api.md has no endpoint for it. T156 adds `GET /api/access-requests/policies?elevationEnabled=true` (standing org admins only, own org only) and records it in contracts/http-api.md.
- **TD-7 Backend and frontend are separate PRs per story** (R-04). Within each story the backend tasks come first. Nothing is pushed without explicit human approval (`AGENTS.md` Human Review Gates).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, instance settings and empty packages that everything else builds on

- [X] T001 Add the `accessRequests` feature toggle in `pkg/services/featuremgmt/registry.go` as specified in contracts/configuration.md "Feature toggle" and R-03, then run `make gen-feature-toggles` and keep the generated files
- [X] T002 [P] Parse the `[access_requests]` section in new `pkg/setting/setting_access_requests.go` (all keys, defaults, clamps and the startup warning from contracts/configuration.md "Instance settings"), hook it into `pkg/setting/setting.go`, and cover defaults and every clamp in `pkg/setting/setting_access_requests_test.go`
- [X] T003 [P] Add the documented `[access_requests]` section with defaults to `conf/defaults.ini` and (commented) to `conf/sample.ini` per contracts/configuration.md
- [X] T004 [P] Create the backend package skeleton: `pkg/services/accessrequests/accessrequests.go` with the service interfaces and the error set (`messageId` values prefixed `accessrequests.` and the status mapping from contracts/http-api.md "Common rules"), and empty packages `accessrequestsimpl/`, `grants/`, `oncall/`, `slack/`, `store/`, `api/`, `accessrequeststest/` as laid out in plan.md
- [X] T005 [P] Create the frontend feature folder `public/app/features/access-requests/` with `types.ts` holding the `RequestView` (limited and full), preview, policy, settings and notification types exactly as shaped in contracts/http-api.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, gates, ledger arithmetic, service wiring and API scaffolding that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Database schema (one migration file, additive, SQLite/MySQL/PostgreSQL)

- [X] T006 Create `pkg/services/sqlstore/migrations/accessrequests/migrations.go` and add table `access_request` with its indexes per data-model.md §1: `access_request.id`, `access_request.uid`, `access_request.org_id`, `access_request.requester_user_id`, `access_request.requester_org_member`, `access_request.kind`, `access_request.target_kind`, `access_request.target_uid`, `access_request.level`, `access_request.home_kind`, `access_request.home_uid`, `access_request.context_dashboard_uid`, `access_request.justification`, `access_request.duration_seconds`, `access_request.required_approvals`, `access_request.state`, `access_request.close_reason`, `access_request.summary`, `access_request.announce_binding_id`, `access_request.announce_receiver_name`, `access_request.announce_channel_name`, `access_request.announce_channel_id`, `access_request.announce_message_ts`, `access_request.extends_grant_id`, `access_request.pending_key`, `access_request.lapses_at`, `access_request.decided_at`, `access_request.version`, `access_request.created`, `access_request.updated`
- [X] T007 Add table `access_request_decision` with its unique constraint to `pkg/services/sqlstore/migrations/accessrequests/migrations.go` per data-model.md §2: `access_request_decision.id`, `access_request_decision.request_id`, `access_request_decision.org_id`, `access_request_decision.actor_kind`, `access_request_decision.actor_user_id`, `access_request_decision.actor_label`, `access_request_decision.verdict`, `access_request_decision.channel`, `access_request_decision.created`
- [X] T008 Add table `access_grant` with its indexes to `pkg/services/sqlstore/migrations/accessrequests/migrations.go` per data-model.md §3: `access_grant.id`, `access_grant.uid`, `access_grant.request_id`, `access_grant.org_id`, `access_grant.user_id`, `access_grant.effect_id`, `access_grant.org_member_effect_id`, `access_grant.level`, `access_grant.status`, `access_grant.starts_at`, `access_grant.ends_at`, `access_grant.end_reason`, `access_grant.ended_by_user_id`, `access_grant.ended_at`, `access_grant.reminder_sent_at`, `access_grant.revert_attempts`, `access_grant.last_error`, `access_grant.next_attempt_at`, `access_grant.version`
- [X] T009 Add table `access_grant_effect` with its unique constraint to `pkg/services/sqlstore/migrations/accessrequests/migrations.go` per data-model.md §4: `access_grant_effect.id`, `access_grant_effect.org_id`, `access_grant_effect.user_id`, `access_grant_effect.effect_kind`, `access_grant_effect.target_kind`, `access_grant_effect.target_uid`, `access_grant_effect.baseline`, `access_grant_effect.applied`, `access_grant_effect.version`, `access_grant_effect.updated`
- [X] T010 Add table `access_policy` with its unique constraint to `pkg/services/sqlstore/migrations/accessrequests/migrations.go` per data-model.md §5: `access_policy.id`, `access_policy.uid`, `access_policy.org_id`, `access_policy.home_kind`, `access_policy.home_uid`, `access_policy.approver_user_ids`, `access_policy.approver_team_ids`, `access_policy.required_approvals`, `access_policy.default_duration_seconds`, `access_policy.max_duration_seconds`, `access_policy.allowed_kinds`, `access_policy.allow_permanent_membership`, `access_policy.receiver_uid`, `access_policy.oncall_type`, `access_policy.oncall_settings`, `access_policy.oncall_secure_settings`, `access_policy.oncall_destination_fp`, `access_policy.elevation_enabled`, `access_policy.elevation_max_auto_role`, `access_policy.version`, `access_policy.created`, `access_policy.updated`, `access_policy.updated_by`
- [X] T011 Add table `access_request_org_settings` to `pkg/services/sqlstore/migrations/accessrequests/migrations.go` per data-model.md §6: `access_request_org_settings.org_id`, `access_request_org_settings.enabled`, `access_request_org_settings.role_elevation_enabled`, `access_request_org_settings.allow_non_member_requests`, `access_request_org_settings.updated`, `access_request_org_settings.updated_by`
- [X] T012 Add table `access_request_slack_binding` with its unique constraints to `pkg/services/sqlstore/migrations/accessrequests/migrations.go` per data-model.md §7: `access_request_slack_binding.id`, `access_request_slack_binding.public_id`, `access_request_slack_binding.org_id`, `access_request_slack_binding.receiver_uid`, `access_request_slack_binding.signing_secret`, `access_request_slack_binding.settings_fp`, `access_request_slack_binding.created_by`, `access_request_slack_binding.updated_by`, `access_request_slack_binding.created`, `access_request_slack_binding.updated`
- [X] T013 Add table `access_request_notification` with its index to `pkg/services/sqlstore/migrations/accessrequests/migrations.go` per data-model.md §8: `access_request_notification.id`, `access_request_notification.org_id`, `access_request_notification.user_id`, `access_request_notification.request_uid`, `access_request_notification.type`, `access_request_notification.created`, `access_request_notification.read_at`
- [X] T014 Register the new migration in `pkg/services/sqlstore/migrations/migrations.go` (not gated by the toggle, R-03) and refresh `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` so `migration_ids_golden_test.go` and `migrations_test.go` pass

### Models, gates, store, ledger

- [X] T015 [P] Define the domain types in `pkg/services/accessrequests/models.go` (Request, Decision, Grant, Effect, Policy, OrgSettings, SlackBinding, Notification, Home, the non-persisted shapes of data-model.md §9) with typed constants and validity helpers for the enumerated fields as defined in data-model.md: `access_request.kind`, `access_request.target_kind`, `access_request.level`, `access_request.state`, `access_request.close_reason`, `access_request_decision.actor_kind`, `access_request_decision.verdict`, `access_request_decision.channel`, `access_grant.status`, `access_grant.end_reason`, `access_grant_effect.effect_kind`, `access_policy.home_kind`, `access_policy.oncall_type`, `access_policy.elevation_max_auto_role`, `access_request_notification.type`; include the request and grant state machines (allowed transitions only) and the level orders of data-model.md §4
- [X] T016 [P] Implement the human-user guard and the feature gates in `pkg/services/accessrequests/accesscontrol.go`: refuse anonymous, service-account, API-key and render identities (R-05); "feature on" = toggle AND `[access_requests] enabled` AND the org switch (R-03); expose separate checks for "instance gates" and "org gate" because existing requests stay readable/revocable when only the org switch is off (contracts/http-api.md "Common rules")
- [X] T017 Define the store interfaces in `pkg/services/accessrequests/store/store.go` and the shared SQL foundation in `pkg/services/accessrequests/store/sql.go`: transaction helper, compare-and-set update on a `version` column, org settings read where a missing row means the defaults of data-model.md `access_request_org_settings.enabled`, `access_request_org_settings.role_elevation_enabled`, `access_request_org_settings.allow_non_member_requests`, and grant + effect persistence (create/lock/update/delete effect rows, list grants by `access_grant.status`) using parameterised queries only
- [X] T018 [P] Implement the ledger arithmetic as pure functions in `pkg/services/accessrequests/grants/ledger.go`: compute `access_grant_effect.applied` from `access_grant_effect.baseline` and the grants in `applying`/`active`, fold an outside write into the baseline, and decide what to write when a grant ends — exactly invariants 1–6 of data-model.md §4 (FR-025, R-10, R-11)
- [X] T019 [P] Table-driven unit tests for every ledger invariant and level order in `pkg/services/accessrequests/grants/ledger_test.go` (overlapping grants, prior lower access, same-level outside write, demotion below `applied`, last grant ends)
- [X] T020 [P] Implement the audit logger and the `AuditSink` extension point (OSS no-op) in `pkg/services/accessrequests/accessrequestsimpl/audit.go` with the event names and common keys of contracts/configuration.md "Log / audit events"; user-supplied text only as attributes, never justification text or secrets (R-28)
- [X] T021 [P] Implement the five metrics in `pkg/services/accessrequests/accessrequestsimpl/metrics.go` exactly as named and labelled in contracts/configuration.md "Metrics", registered once on the injected registerer and zero-initialised, following `contribute/backend/instrumentation.md` (R-29)
- [X] T022 Implement `ProvideService` in `pkg/services/accessrequests/accessrequestsimpl/service.go` (dependencies from plan.md "Primary Dependencies", gates from T016, an applier registry that starts empty), provide it in `pkg/server/wire.go` and run `make gen-go` to refresh `pkg/server/wire_gen.go`
- [X] T023 Create route registration and DTOs in `pkg/services/accessrequests/api/api.go` and `pkg/services/accessrequests/api/dtos.go`: group `/api/access-requests` behind `middleware.ReqSignedIn` and the human-user guard, answer `404` for every route when the instance gates are off, size-limit bodies, reject unknown JSON fields, and map service errors to the status table in contracts/http-api.md
- [X] T024 [P] Add fakes for other packages' tests in `pkg/services/accessrequests/accessrequeststest/fake.go` (service, store, clock)
- [X] T025 Store tests on the SQL matrix in `pkg/services/accessrequests/store/sql_test.go` as `TestIntegration*` with the short-mode guard from `contribute/backend/style-guide.md`: org settings defaults, effect uniqueness, one grant per request (`access_grant.request_id` in data-model.md), compare-and-set conflict
- [X] T026 [P] Handler tests in `pkg/services/accessrequests/api/api_test.go`: every registered route answers `404` with either gate off, and `403` for anonymous, service-account, API-key and render identities

### Frontend scaffolding

- [X] T027 Add the boot flag `accessRequests: { enabled, roleElevation }` to `pkg/api/dtos/frontend_settings.go` and populate it in `pkg/api/frontendsettings.go` only when both instance gates are on, for the current org (contracts/http-api.md "Boot data"); extend the existing frontend-settings test in `pkg/api/` to assert it is absent when off
- [X] T028 [P] Expose the boot flag on the frontend config in `packages/grafana-data/src/types/config.ts` and `packages/grafana-runtime/src/config.ts`
- [X] T029 [P] Create the empty RTK Query slice in `public/app/features/access-requests/api/accessRequestsApi.ts` (base path `/api/access-requests`, tag types for requests, policies, settings, notifications) and register its reducer and middleware in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts`

**Checkpoint**: Foundation ready — schema exists, service is wired, all routes are `404` when off, nothing is visible in the UI

---

## Phase 3: User Story 1 - Request access from a link and get a decision in Grafana (Priority: P1) 🎯 MVP (with US2)

**Goal**: A signed-in user who cannot open a dashboard or folder gets a request page, submits a request, the owners of the home are notified in-app and by email, one of them approves or denies on the request page or in the inbox, and on approval the resource opens for the requester.

**Independent Test**: With no policies configured, a Viewer opens a link to a dashboard they cannot see, submits a request, a folder admin approves it from the request page, and the Viewer can open the dashboard at the level requested (quickstart.md scenario 1, including the negatives in steps 5–6).

### Tests for User Story 1

- [X] T030 [P] [US1] Unit tests for eligibility in `pkg/services/accessrequests/accessrequestsimpl/eligibility_test.go`: requester never eligible even as home Admin, named approver or org admin (FR-015, acceptance 1.7); non-eligible viewer refused (1.8); eligibility read from current state (FR-016); authority held only through an active grant gives nothing (FR-017); ledger/stored-state disagreement fails closed (R-06)
- [X] T031 [P] [US1] Unit tests for home derivation and default approvers in `pkg/services/accessrequests/accessrequestsimpl/home_test.go`: dashboard → folder, root dashboard → org, folder → itself, stated home ≠ derived home rejected, home in another org rejected (FR-010, FR-011, R-09); fallback to org admins and "no eligible approver" (R-07)
- [X] T032 [P] [US1] Unit tests for the card in `pkg/services/accessrequests/accessrequestsimpl/summary_test.go`: the limited view is built by allow-list and contains none of the fields forbidden by FR-007 (assert on the serialised JSON keys), data source URL credentials are stripped and no secure field is read (FR-008), the view is chosen from the viewer at read time (R-18)
- [X] T033 [P] [US1] Unit tests for create/cancel/list in `pkg/services/accessrequests/accessrequestsimpl/requests_test.go`: each rejection of FR-004, kinds without an applier refused (TD-4), justification bounds, rate limits applied before approver resolution and before any notification (FR-009, R-19), nonexistent UID is `404`, duplicate returns the existing request
- [X] T034 [P] [US1] Unit tests for deciding in `pkg/services/accessrequests/accessrequestsimpl/decisions_test.go`: approve applies and notifies, deny applies nothing, decision after lapse refused, decision on a closed request returns the existing outcome, eligibility re-checked at decision time, apply receives only the approved request's fields (FR-023)
- [X] T035 [P] [US1] Store tests on the SQL matrix in `pkg/services/accessrequests/store/sql_requests_test.go` (`TestIntegration*`): `pending_key` uniqueness while pending and reuse after close, exactly one outcome for concurrent approve/deny, one decision per actor (R-17, FR-019)
- [X] T036 [P] [US1] Handler authorisation tests in `pkg/services/accessrequests/api/requests_test.go` for preview, create, list (`mine`, `inbox`), get, cancel and decisions: non-viewers get `404` not `403`, viewers who may not decide get `403`, response shape is limited or full per caller, `429` on limits (contracts/http-api.md)

### Implementation for User Story 1 — backend

- [X] T037 [US1] Add request, decision and notification persistence to `pkg/services/accessrequests/store/store.go` and `pkg/services/accessrequests/store/sql.go`: create with `access_request.pending_key` and `access_request.lapses_at` as defined in data-model.md, list by requester/home/state, the decision transaction of R-17 (insert decision + compare-and-set on `access_request.state` and `access_request.version`, grant row created in `applying` in the same transaction), append-only decisions with no update or delete method (FR-020), per-user creation counts for rate limits, notification insert/list/mark-read scoped to the owner
- [X] T038 [P] [US1] Implement `StandingAccess` in `pkg/services/accessrequests/accessrequestsimpl/standing.go` per R-06: Admins of a folder home and of the org from the existing permission services, teams and basic roles expanded, everything attributable to an active grant subtracted using `access_grant_effect.baseline` (data-model.md §4 invariant 6), server-admin status confers nothing, fail closed on disagreement
- [X] T039 [P] [US1] Implement `HomeResolver` and built-in policy defaults in `pkg/services/accessrequests/accessrequestsimpl/home.go` per R-09 and data-model.md §5 "Resolution" (built-in defaults only; stored policies arrive in US3): locate the target in the caller's current org only with a background identity, derive the home, compare with the stated home, re-derive on demand for decision time
- [X] T040 [P] [US1] Implement summary assembly and the two renderings in `pkg/services/accessrequests/accessrequestsimpl/summary.go` per R-18 and data-model.md §9: assemble with a background identity, sanitise, store once in `access_request.summary`, and build `RequestLimitedView` by allow-list and `RequestFullView` separately
- [X] T041 [US1] Implement `Eligibility` in `pkg/services/accessrequests/accessrequestsimpl/eligibility.go` (`canView`, `canDecide`, `canCancel`, with a reason) on top of T038 and T039: approvers resolved from the current home, requester excluded at resolution and at decision, org-admin fallback and top-up (R-07), result shape of data-model.md §9
- [X] T042 [P] [US1] Implement the `Applier` interface and registry in `pkg/services/accessrequests/grants/applier.go` and the apply half of the folder/dashboard applier in `pkg/services/accessrequests/grants/applier_resource.go` per R-10 and plan.md "Request lifecycle" step 4: lock or create the effect, capture the baseline on first use, write the ledger result through the matching permissions service as a background identity, mark the write as Access Requests' own in the context, clear the user's permission caches (R-14), set `access_grant.status`, `access_grant.starts_at` and `access_grant.ends_at` per data-model.md §3; register the data source applier only when the edition's `DatasourcePermissionsService` works (R-30)
- [X] T043 [P] [US1] Implement in-app and email fan-out in `pkg/services/accessrequests/accessrequestsimpl/notify.go`: new request → every resolved approver (never the requester); approved/denied/cancelled → requester; rows use `access_request_notification.type` from data-model.md and carry no resource details; email via `notifications.Service`, skipped silently without SMTP, containing only the fields allowed by FR-043 and a request-page link with `src=email` (R-26, R-27)
- [X] T044 [P] [US1] Add email templates `emails/templates/access_request_new.mjml`/`.txt` and `emails/templates/access_request_decided.mjml`/`.txt` with all user-supplied text auto-escaped (R-22) and build the compiled output as described in `emails/README.md`
- [X] T045 [US1] Implement preview, create, cancel, get and list (`mine`, `inbox`) in `pkg/services/accessrequests/accessrequestsimpl/requests.go` following plan.md "Request lifecycle" steps 1–2: validation per data-model.md §1 "Validation" for `access_request.kind`, `access_request.target_kind`, `access_request.level`, `access_request.justification` and `access_request.duration_seconds`; already-has-access check against standing access; unavailable kinds refused (TD-4); preview limiter (`golang.org/x/time/rate`) and database-backed creation limits (R-19); audit events and the `grafana_access_requests_total` counter
- [X] T046 [US1] Implement deciding in `pkg/services/accessrequests/accessrequestsimpl/decisions.go` per plan.md "Request lifecycle" step 3 and R-17: re-derive the home (moved target → current home's approvers; deleted target → Cancelled with `access_request.close_reason`), refuse after `access_request.lapses_at`, eligibility inside the transaction, count approvals by distinct currently eligible approvers against `access_request.required_approvals`, any deny is final, channel label from `source` (`web`/`email`) grants nothing, apply after commit through the applier registry, then notify; record audit events and the decision-duration histogram
- [X] T047 [US1] Add handlers with swagger annotations for `GET /preview`, `POST /`, `GET /`, `GET /:uid`, `POST /:uid/cancel`, `POST /:uid/decisions` in `pkg/services/accessrequests/api/requests.go` exactly as in contracts/http-api.md "Requests" (org-off: preview and create `404`, reads still work)
- [X] T048 [US1] Add handlers for `GET /notifications` and `POST /notifications/read` in `pkg/services/accessrequests/api/notifications.go` (caller's own rows only)
- [X] T049 [US1] Add the "Access requests" navigation entry for every signed-in human user in `pkg/services/navtree/navtreeimpl/navtree.go`, present only when the feature is on for the org, and cover on/off in `pkg/services/navtree/navtreeimpl/navtree_test.go`

### Implementation for User Story 1 — frontend (separate PR)

- [X] T050 [US1] Add endpoints for preview, create, get, list, cancel, decide, notifications and mark-read to `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T051 [P] [US1] Build `public/app/features/access-requests/components/ResourceCard.tsx`: render exactly the `summary` it is given (limited or full) as text nodes, with no knowledge of fields it was not given (contracts/ui.md "Card")
- [X] T052 [P] [US1] Build `public/app/features/access-requests/components/RequestForm.tsx`: level select from `levels`, duration pre-filled with the default and capped at the maximum, required plain-text justification, inline API validation errors, duplicate → show the existing request (contracts/ui.md "Form")
- [X] T053 [P] [US1] Build `public/app/features/access-requests/components/Timeline.tsx` and `public/app/features/access-requests/components/DecisionButtons.tsx` (Approve/Deny, confirmation for Admin level, disabled with the server's reason when not eligible)
- [X] T054 [US1] Build `public/app/features/access-requests/pages/RequestPage.tsx` for both `/access-requests/new` (preview + form) and `/access-requests/:uid` (card, "Asked: … · via …", state badge, Cancel, timeline, approver actions); poll every 5s while pending and the tab is visible and navigate to the resource on approval (R-20); send `source=email` when opened with `src=email`
- [X] T055 [US1] Build `public/app/features/access-requests/pages/RequestsListPage.tsx` with "My requests" and "Inbox" tabs and a state filter
- [X] T056 [US1] Register `/access-requests/new`, `/access-requests/:uid` and `/access-requests` in `public/app/routes/routes.tsx`, only when boot data has `accessRequests.enabled`
- [X] T057 [US1] Implement `public/app/features/access-requests/hooks/useAccessRequestFallback.ts`: after a 403/404 load failure and only when the feature is enabled, call preview; `200` → render the request page in place, `404` → keep today's page (contracts/ui.md "Entry points")
- [X] T058 [US1] Use the fallback hook in `public/app/features/dashboard/containers/DashboardPageError.tsx`
- [X] T059 [US1] Use the fallback hook on the scenes dashboard load-error path in `public/app/features/dashboard-scene/pages/DashboardScenePage.tsx`
- [X] T060 [US1] Use the fallback hook on the folder load-error path in `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx`
- [X] T061 [US1] Use the fallback hook on the data source load-error path in `public/app/features/datasources/components/EditDataSource.tsx` (effective only where preview reports the data source kind as available, R-30)
- [X] T062 [US1] Implement `public/app/features/access-requests/hooks/useUnreadNotifications.ts` (60s poll, toast linking to the request, unread badge on the nav item) per contracts/ui.md "Notifications"
- [X] T063 [P] [US1] Add selectors for the request page, form, card, decision buttons and lists to `packages/grafana-e2e-selectors/src/selectors/pages.ts` and wire them as `data-testid` (use the `add-e2e-selectors` skill)
- [X] T064 [US1] Component tests following the `frontend-testing-strategy` skill in `public/app/features/access-requests/pages/RequestPage.test.tsx`, `public/app/features/access-requests/components/ResourceCard.test.tsx`, `public/app/features/access-requests/components/RequestForm.test.tsx` and `public/app/features/access-requests/hooks/useAccessRequestFallback.test.tsx`: what a limited viewer can and cannot see, disabled actions with reasons, hostile markup shown as text, no preview call when the feature is off or the load succeeded, navigation on approval
- [X] T065 [US1] Playwright journey `e2e-playwright/access-requests/core-loop.spec.ts`: Viewer lands on the request page, submits, folder admin approves from the inbox, the dashboard opens for the Viewer without reload

**Checkpoint**: The core loop works end to end. Do not enable outside a development instance before US2 is complete (TD-2).

---

## Phase 4: User Story 2 - Granted access ends on its own, can be revoked early, and can be extended (Priority: P1) 🎯 MVP (with US1)

**Goal**: Every grant is reverted within two minutes of its end time to exactly the state the user would have had without it, can be revoked or given up early, and can be extended through a new approved request.

**Independent Test**: Approve a request for a short window, confirm the access works during the window and is gone within two minutes of the end time with the request shown as Expired; repeat with an early revoke (quickstart.md scenario 2, all eight steps that do not need role elevation; step 5 is completed in US4).

### Tests for User Story 2

- [X] T066 [P] [US2] Table-driven reversal matrix in `pkg/services/accessrequests/grants/reversal_matrix_test.go` covering acceptance 2.3, 2.4, 2.5 and 2.6 for resource permissions (rows for team and org-role/org-member effects are added in T139, T105 and T145): after the grant ends the stored access equals the no-grant state (SC-004)
- [X] T067 [P] [US2] Reverter tests with `testing/synctest` (no sleeps) in `pkg/services/accessrequests/grants/reverter_test.go`: revert within the interval after `ends_at`, retry until success with the grant staying `ending` and the failure metric counted, catch-up on start after downtime, half-applied grants finished, reminder sent once at 15 minutes and only for windows longer than 15 minutes, 7-day lapse, target/user gone, runs for existing grants with the feature off and does nothing when there are none (FR-026, R-12)
- [X] T068 [P] [US2] Observer tests in `pkg/services/accessrequests/grants/observer_test.go`: own writes ignored, outside same-level write keeps access, outside demotion/removal stands and ends remaining grants as `superseded_by_admin_change`, unexplained drift becomes the baseline and nothing is written (R-11)
- [X] T069 [P] [US2] Handler and service tests in `pkg/services/accessrequests/api/grants_test.go` for revoke, give-up and extend: who may call each, `409` without an active grant, extension moves `ends_at` and creates no second grant, denied extension changes nothing, extension after the grant ended becomes an ordinary request (FR-027, FR-029, R-15)

### Implementation for User Story 2 — backend

- [X] T070 [US2] Implement the revert half of `pkg/services/accessrequests/grants/applier_resource.go`: recompute the effect with the ledger, compare stored state with `access_grant_effect.applied` before writing, write or delete through the permissions service, delete the effect row when the last grant ends (data-model.md §4 invariants 2 and 4), clear caches (R-14)
- [X] T071 [US2] Implement the in-transaction observer in `pkg/services/accessrequests/grants/observer.go` per R-11 and data-model.md §4 invariant 3, including the context marker that identifies Access Requests' own writes and moving superseded grants to `ending` with the matching `access_grant.end_reason`
- [X] T072 [US2] Invoke the observer from the existing `OnSetUser` option in `pkg/services/accesscontrol/ossaccesscontrol/folder.go` and `pkg/services/accesscontrol/ossaccesscontrol/dashboard.go` (small additive change; a no-op when no effect covers the write) and extend the existing tests there
- [X] T073 [US2] Implement the background sweep in `pkg/services/accessrequests/grants/reverter.go` per R-12 steps 1–6: run on start then every `revert_interval` under `serverlock.ServerLockService.LockExecuteAndRelease`; report a grant `ended`/`revoked` and set `access_grant.ended_at` only after the reversal succeeded, otherwise keep `ending` and record `access_grant.revert_attempts`, `access_grant.last_error` and `access_grant.next_attempt_at` per data-model.md §3; move the request to Expired or Revoked; close lapsed requests as Cancelled; cancel requests and end grants whose target or user is gone or disabled; delete notification rows older than 30 days (data-model.md §8); never gated by toggle, instance setting or org switch
- [X] T074 [US2] Register the reverter in `pkg/registry/backgroundsvcs/background_services.go` and run `make gen-go`
- [X] T075 [US2] Implement revoke and give-up in `pkg/services/accessrequests/accessrequestsimpl/decisions.go`: `canRevoke`/`canGiveUp` added to `pkg/services/accessrequests/accessrequestsimpl/eligibility.go` (same rules as decide; holder may give up), grant set to `ending` and reverted immediately in the same call, with the reverter as the retry path (FR-027)
- [X] T076 [US2] Implement Extend in `pkg/services/accessrequests/accessrequestsimpl/requests.go` and its approval branch in `pkg/services/accessrequests/accessrequestsimpl/decisions.go` per R-15, using `access_request.extends_grant_id` from data-model.md; the extending request then follows the state of the grant it extended (data-model.md §1 state machine)
- [X] T077 [US2] Extend `pkg/services/accessrequests/accessrequestsimpl/notify.go` and add `emails/templates/access_request_ended.mjml`/`.txt` and `emails/templates/access_request_expiring.mjml`/`.txt`: revoked and expired → requester (FR-028), expiring-soon reminder with the Extend link (FR-029), tracked with `access_grant.reminder_sent_at`
- [X] T078 [US2] Add handlers with swagger annotations for `POST /:uid/revoke`, `POST /:uid/give-up` and `POST /:uid/extend` in `pkg/services/accessrequests/api/requests.go` per contracts/http-api.md; they stay available when only the org switch is off
- [X] T079 [US2] End a user's active grants and cancel their pending requests before the user is deleted or disabled, in `pkg/services/user/userimpl/user.go` (delete/disable paths) through a narrow interface, per data-model.md §10 and the "Requester disabled or removed" edge case; add a test next to the existing user service tests

### Implementation for User Story 2 — frontend (separate PR)

- [X] T080 [US2] Add revoke, give-up and extend endpoints to `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T081 [US2] Add the grant section to `public/app/features/access-requests/pages/RequestPage.tsx`: remaining time, Revoke for approvers, "Give up access" and Extend for the holder, Expired/Revoked states, grant events in the timeline
- [X] T082 [P] [US2] Build `public/app/features/access-requests/components/ExtendForm.tsx` and open it from the expiring-soon toast and from the email link (contracts/ui.md "Entry points")
- [X] T083 [US2] Component tests in `public/app/features/access-requests/pages/RequestPage.grant.test.tsx` and `public/app/features/access-requests/components/ExtendForm.test.tsx`: actions shown per `actions` flags only, confirmation and result of revoke/give-up, extend validation against the maximum

**Checkpoint**: US1 + US2 together are the MVP: access is requested, decided, applied, and reliably taken away again.

---

## Phase 5: User Story 3 - Owners set an approval policy for what they own (Priority: P2)

**Goal**: Folder, team and data source admins (and org admins for the org default) set approvers, one or two required approvals, default and maximum duration, allowed kinds and the Slack contact point; folder policies apply to subfolders until one sets its own.

**Independent Test**: Set a two-approver policy with a named approver team on a folder; requests for dashboards in that folder and its subfolders are routed to that team and need two different people to approve (quickstart.md scenario 3).

### Tests for User Story 3

- [X] T084 [P] [US3] Unit tests in `pkg/services/accessrequests/accessrequestsimpl/policies_test.go`: who may read/write (standing Admin of the home, standing org admin, not grant-derived, FR-017), maximum above the instance maximum rejected, default above maximum rejected, approvers outside the org rejected, contact point must be a Slack integration of the org, version conflict, elevation fields and (on elevation-enabled folders) contact point refused for non-org-admins, `onCall` rejected until US4 (TD-5), delete not allowed for `org`
- [X] T085 [US3] Extend `pkg/services/accessrequests/accessrequestsimpl/home_test.go` with policy resolution: own policy → nearest ancestor → org default → built-in defaults; subfolder with its own policy stops inheritance (acceptance 3.2)
- [X] T086 [US3] Extend `pkg/services/accessrequests/accessrequestsimpl/decisions_test.go` and `pkg/services/accessrequests/accessrequestsimpl/requests_test.go`: two approvals by two different people, one approval stays pending, deny at any point is final, an approval by someone who lost eligibility no longer counts, org admins top up when only one eligible approver exists (acceptance 3.3, edge cases); duration over the policy maximum rejected with the maximum in the error, kind not allowed rejected (3.4, 3.6)
- [X] T087 [P] [US3] Handler tests in `pkg/services/accessrequests/api/policies_test.go` for `GET`/`PUT`/`DELETE /policies/:homeKind/:homeUid` including `403` on locked fields and `409` on version mismatch
- [X] T088 [P] [US3] Store tests on the SQL matrix in `pkg/services/accessrequests/store/sql_policies_test.go` (`TestIntegration*`): one policy per home, optimistic update

### Implementation for User Story 3 — backend

- [X] T089 [US3] Add policy persistence to `pkg/services/accessrequests/store/store.go` and `pkg/services/accessrequests/store/sql.go` (get by home, upsert with `access_policy.version`, delete, list by org)
- [X] T090 [US3] Implement policy read/write/delete in `pkg/services/accessrequests/accessrequestsimpl/policies.go` with the validation of data-model.md §5 "Validation" for `access_policy.approver_user_ids`, `access_policy.approver_team_ids`, `access_policy.required_approvals`, `access_policy.default_duration_seconds`, `access_policy.max_duration_seconds`, `access_policy.allowed_kinds`, `access_policy.allow_permanent_membership`, `access_policy.receiver_uid`, `access_policy.elevation_enabled` and `access_policy.elevation_max_auto_role`; the org-admin-only lock of FR-013/R-08 applies from this task on; reject the `onCall` object until US4 (TD-5); effective/inherited policy returned read-only with `own: false`; `policy.changed` audit events listing field names only
- [X] T091 [US3] Add `canManagePolicy` to `pkg/services/accessrequests/accessrequestsimpl/eligibility.go` (standing Admin of the home, standing org admin; org default: org admins only) per plan.md "Authorisation summary"
- [X] T092 [US3] Extend `pkg/services/accessrequests/accessrequestsimpl/home.go` with stored-policy resolution per data-model.md §5 "Resolution" (walk `folder.Service.GetParents`), and resolve approvers from the policy's users and teams with the requester excluded
- [X] T093 [US3] Use the resolved policy in `pkg/services/accessrequests/accessrequestsimpl/requests.go` for preview (default/maximum duration, levels, availability) and create (kind allowed, duration ≤ policy maximum ≤ instance maximum, `access_request.required_approvals` copied from the policy per data-model.md §1)
- [X] T094 [US3] Re-read the policy at decision time in `pkg/services/accessrequests/accessrequestsimpl/decisions.go` so required approvals and approvers reflect the current policy (FR-016)
- [X] T095 [US3] Add handlers with swagger annotations for `GET`, `PUT` and `DELETE /policies/:homeKind/:homeUid` in `pkg/services/accessrequests/api/policies.go` per contracts/http-api.md "Policies"

### Implementation for User Story 3 — frontend (separate PR)

- [X] T096 [US3] Add policy endpoints to `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T097 [US3] Build `public/app/features/access-requests/components/PolicyEditor.tsx` per contracts/ui.md "Policy editor tab": approver user and team pickers, required approvals, default and maximum duration bounded by the instance maximum, allowed kinds, permanent membership (teams), Slack contact point picker, inherited policy shown read-only
- [X] T098 [US3] Add the "Access requests" tab to `public/app/features/folders/state/navModel.ts` with its route in `public/app/routes/routes.tsx`, shown only to those who may manage the policy; update `public/app/features/folders/state/navModel.test.ts`
- [X] T099 [US3] Add the "Access requests" tab to `public/app/features/teams/state/navModel.ts` and render it in `public/app/features/teams/TeamPages.tsx`; update `public/app/features/teams/TeamPages.test.tsx`
- [X] T100 [US3] Add the "Access requests" tab to `public/app/features/datasources/state/navModel.ts` with its route in `public/app/routes/routes.tsx` (only where data source requests are available)
- [X] T101 [US3] Component tests in `public/app/features/access-requests/components/PolicyEditor.test.tsx`: maximum bounded and API errors shown, inherited policy read-only, tab hidden without the feature flag

**Checkpoint**: Decisions are routed to named owners, with one or two approvals and policy-bounded durations.

---

## Phase 6: User Story 4 - On-call responder is let in immediately (Priority: P2)

**Goal**: A policy can name an on-call source; a requester who is on call now, matched by a verified email, is approved at once as "On-call schedule". Role elevation becomes requestable, homed on folders an org admin has enabled, otherwise on the org.

**Independent Test**: Configure an on-call source on a folder that lists a test user as on call; that user requests access homed on the folder and receives it in under a minute with no human decision; a user not on call waits for approvers (quickstart.md scenario 4 and scenario 2 step 5).

### Tests for User Story 4

- [X] T102 [P] [US4] Destination guard tests in `pkg/services/accessrequests/oncall/httpclient_test.go`: loopback, private, link-local and cloud-metadata, unspecified and IPv4-mapped addresses refused at connect time by resolved IP (including a name that resolves to a refused address and a redirect to one), redirects not followed, allowed host exemption exact (no wildcards), timeout, 64 KiB cap, no environment proxy (FR-037, R-24)
- [X] T103 [P] [US4] Source tests in `pkg/services/accessrequests/oncall/source_test.go` and `pkg/services/accessrequests/oncall/custom_test.go`: verified or IdP-asserted email only and exactly one match (FR-035, R-23), error/timeout/non-2xx/oversized/unparsable → not on call and failure counted (FR-036), cache per policy for at most the TTL and dropped on policy change (use `testing/synctest`), JMESPath selection
- [X] T104 [US4] Extend `pkg/services/accessrequests/accessrequestsimpl/home_test.go` and `pkg/services/accessrequests/accessrequestsimpl/eligibility_test.go` for elevation: home is the nearest elevation-enabled folder at or above the dashboard's folder else the org, the whole policy comes from that folder and never from a nearer subfolder (R-08), human approval counts only with a standing role at least the requested one (FR-014), auto-approval capped by `elevation_max_auto_role`, org switch off → refused, Server Admin not requestable (FR-001)
- [X] T105 [P] [US4] Role applier and sync tests in `pkg/services/accessrequests/grants/applier_orgrole_test.go` plus rows in `pkg/services/accessrequests/grants/reversal_matrix_test.go`: two overlapping elevation grants end on the no-grant role (acceptance 2.6), administrator demotion during the window stands (2.5), provider sync keeps the grant for its window and ends on the provider's role, elevation refused where that cannot be guaranteed (R-13)
- [X] T106 [US4] Extend `pkg/services/accessrequests/accessrequestsimpl/policies_test.go` and `pkg/services/accessrequests/api/policies_test.go`: secrets never returned (acceptance 3.7), secrets required when the destination fingerprint changes (FR-033), refused destination on save and on test makes no call (4.6), "Test source" only for those who may edit that policy's on-call source and rate limited, on-call source locked to org admins on elevation-enabled folders

### Implementation for User Story 4 — backend

- [X] T107 [P] [US4] Implement the guarded HTTP client and URL validator in `pkg/services/accessrequests/oncall/httpclient.go` per R-24 using `oncall_allowed_hosts`, `oncall_timeout` and `oncall_max_response_bytes`; log `oncall.destination_refused`
- [X] T108 [US4] Implement the `Source` interface, per-policy cache (`oncall_cache_ttl`) and verified-email matching in `pkg/services/accessrequests/oncall/source.go` (R-23, R-24); count `grafana_access_requests_oncall_lookup_failures_total` and log `oncall.lookup_failed`
- [X] T109 [P] [US4] Implement the PagerDuty source (fixed vendor host) in `pkg/services/accessrequests/oncall/pagerduty.go`
- [X] T110 [P] [US4] Implement the Opsgenie US/EU source (fixed vendor hosts) in `pkg/services/accessrequests/oncall/opsgenie.go`
- [X] T111 [P] [US4] Implement the Grafana IRM source (base URL from `irm_api_url`, unavailable when empty) in `pkg/services/accessrequests/oncall/irm.go`
- [X] T112 [P] [US4] Implement the custom endpoint source (HTTPS, `GET`, optional headers, JMESPath emails path) in `pkg/services/accessrequests/oncall/custom.go`
- [X] T113 [US4] Accept the `onCall` object in `pkg/services/accessrequests/accessrequestsimpl/policies.go` per R-25 and data-model.md §5: `access_policy.oncall_type`, `access_policy.oncall_settings`, `access_policy.oncall_secure_settings` (encrypted with `secrets.Service`, reads return only `configured`), `access_policy.oncall_destination_fp` (new secrets required when it changes); validate a custom URL with the guard on save; on-call source org-admin-only on elevation-enabled folders
- [X] T114 [US4] Implement "Test source" in `pkg/services/accessrequests/accessrequestsimpl/policies.go` and `POST /policies/:homeKind/:homeUid/oncall/test` in `pkg/services/accessrequests/api/policies.go` per contracts/http-api.md: identical code path and destination rules as a real lookup, stored secrets reused only for an unchanged destination, rate limited
- [X] T115 [US4] Add the on-call check to creation in `pkg/services/accessrequests/accessrequestsimpl/requests.go` and an on-call decision path in `pkg/services/accessrequests/accessrequestsimpl/decisions.go`: when the resolved policy has a source and the requester's email is usable, a match records a decision with `access_request_decision.actor_kind`, `access_request_decision.actor_label` and `access_request_decision.channel` for on-call as defined in data-model.md §2 and applies the grant; any failure continues on the normal path without notifying less (FR-034, FR-036)
- [X] T116 [US4] Add role elevation to `pkg/services/accessrequests/accessrequestsimpl/home.go` and `pkg/services/accessrequests/accessrequestsimpl/requests.go`: target and `access_request.context_dashboard_uid` per data-model.md §1, elevation home and policy anchored per R-08, refused when `access_request_org_settings.role_elevation_enabled` is off, when the requester is not an org member, or when the applier's capability check says the role cannot be held reliably (R-13); preview reports `available`/`unavailableReason`
- [X] T117 [US4] Enforce FR-014 and the auto-approval cap in `pkg/services/accessrequests/accessrequestsimpl/eligibility.go` and `pkg/services/accessrequests/accessrequestsimpl/decisions.go` (standing role from the ledger baseline; `decideBlockedReason` set)
- [X] T118 [US4] Implement the org-role effect in `pkg/services/accessrequests/grants/applier_orgrole.go` (apply and revert through `org.Service.UpdateOrgUser`, capability check as an extension point for other editions, signed-in-user cache cleared per R-14) and register it
- [X] T119 [US4] Invoke the ledger observer from `UpdateOrgUser` in `pkg/services/org/orgimpl/org.go` through a narrow optional interface (no-op when no effect covers the user) and extend `pkg/services/org/orgimpl/org_test.go`
- [X] T120 [US4] Add the "provider sync" mode to `pkg/services/accessrequests/grants/observer.go` and pass it from `pkg/services/authn/authnimpl/sync/org_sync.go` so the provider's role becomes the baseline while the stored role stays the ledger result (R-13); extend `pkg/services/authn/authnimpl/sync/org_sync_test.go`; confirm and use the helper that tells whether a user's role is externally synced (research.md "To verify during implementation")

### Implementation for User Story 4 — frontend (separate PR)

- [X] T121 [US4] Build `public/app/features/access-requests/components/OnCallSourceEditor.tsx` and embed it in `public/app/features/access-requests/components/PolicyEditor.tsx`: type, schedule or URL, emails path, write-only secret fields that show "configured", secrets cleared and required again when the destination changes, "Test source" showing status and body as text in a read-only code block; add the test endpoint to `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T122 [US4] Add the "Role elevation" section to `public/app/features/access-requests/components/PolicyEditor.tsx` for folder homes: read-only unless `elevation.editable`; when enabled, on-call source and contact point read-only for non-org-admins
- [X] T123 [US4] Add "Request elevation" to the dashboard menu in `public/app/features/dashboard-scene/scene/NavToolbarActions.tsx`, shown only when boot data has `accessRequests.roleElevation` and the user's role is below Admin, linking to the request page with `kind=role` and `contextDashboardUid`; add its selector to `packages/grafana-e2e-selectors/src/selectors/pages.ts`
- [X] T124 [US4] Component tests in `public/app/features/access-requests/components/OnCallSourceEditor.test.tsx` and `public/app/features/access-requests/components/PolicyEditor.elevation.test.tsx`: secret values never rendered back, destination change clears secrets, test-source body rendered as text, locked fields read-only, menu item hidden when elevation is off

**Checkpoint**: On-call responders are approved in seconds; elevation works only on org-admin-enabled folders or the org.

---

## Phase 7: User Story 5 - Approve or deny from Slack (Priority: P3)

**Goal**: New requests post one message to the policy's Slack contact point; where Grafana can verify clicks (signing secret set by an org admin and still valid), approvers decide with buttons; otherwise the message links to the request page. The message is updated after any outcome.

**Independent Test**: With a contact point that has a signing secret, post a request, click Approve as a Slack user whose email matches an eligible approver, and see the request approved with channel "Slack"; a click by a non-approver is refused; a forged call gets `401` and records nothing (quickstart.md scenario 5).

### Tests for User Story 5

- [X] T125 [P] [US5] Signature tests in `pkg/services/accessrequests/slack/verify_test.go`: valid `v0` signature accepted; missing, malformed or wrong signature, missing or non-numeric timestamp and timestamps outside ±5 minutes rejected; comparison is constant-time; the raw body is what is signed (contracts/slack-actions.md steps 2–3)
- [X] T126 [P] [US5] Pipeline tests in `pkg/services/accessrequests/slack/actions_test.go`, one case per row of the verification table in contracts/slack-actions.md with the expected status, plus: request announced through a different binding refused, channel id or message ts mismatch refused, email taken from `users.info` and never from the payload, zero or several matching users refused, unverified email refused, requester and non-approver refused, already decided returns the existing outcome; assert no decision row exists after every rejection (SC-005, SC-006) and that steps 1–4 reveal nothing about request existence
- [X] T127 [P] [US5] Binding and client tests in `pkg/services/accessrequests/slack/bindings_test.go` and `pkg/services/accessrequests/slack/client_test.go`: only standing org admins may set a secret, secret never returned, fingerprint change makes the binding invalid, buttons only for the official Slack API host, webhook-URL contact points get a link-only message, user text escaped and sent as `plain_text` (R-21, R-22)

### Implementation for User Story 5 — backend

- [X] T128 [US5] Add Slack binding persistence to `pkg/services/accessrequests/store/store.go` and `pkg/services/accessrequests/store/sql.go` (by org + receiver, by `access_request_slack_binding.public_id`)
- [X] T129 [US5] Implement bindings in `pkg/services/accessrequests/slack/bindings.go` per R-21 and data-model.md §7: `access_request_slack_binding.signing_secret` encrypted with `secrets.Service`, `access_request_slack_binding.settings_fp` computed from the contact point's Slack settings read through `ngalert/notifier.ReceiverService` with a background identity, validity check, standing-org-admin-only writes, `slack_binding.changed` audit event
- [X] T130 [P] [US5] Implement the Slack Web API client in `pkg/services/accessrequests/slack/client.go` (`chat.postMessage`, `chat.update`, `users.info`, ephemeral reply) with bounded timeouts and response sizes
- [X] T131 [P] [US5] Implement signature and timestamp verification in `pkg/services/accessrequests/slack/verify.go` per contracts/slack-actions.md steps 2–3
- [X] T132 [US5] Add the Slack channel to `pkg/services/accessrequests/accessrequestsimpl/notify.go` per contracts/slack-actions.md "Outgoing message": exactly one message per request, buttons only with a valid binding, link otherwise, only FR-043 fields, store `access_request.announce_binding_id`, `access_request.announce_receiver_name`, `access_request.announce_channel_name`, `access_request.announce_channel_id` and `access_request.announce_message_ts` per data-model.md §1; update the message after every decision, cancel, lapse, revoke or expiry through any channel (FR-042); post/update failures are logged and never block the request
- [X] T133 [US5] Implement the incoming action pipeline in `pkg/services/accessrequests/slack/actions.go`, running the nine checks of contracts/slack-actions.md in order and stopping at the first failure, then calling the same decision transaction as the web path with channel `slack`; log `slack.action_rejected` with the failed step
- [X] T134 [US5] Add `POST /slack/actions/:publicId` and the `GET`/`PUT`/`DELETE /slack-bindings` handlers in `pkg/services/accessrequests/api/slack.go` per contracts/http-api.md and contracts/slack-actions.md: the action route has no Grafana session and is authenticated only by the Slack signature, reads the raw body once (64 KiB limit) and must be reachable without a CSRF token (check how `pkg/middleware/csrf/csrf.go` treats session-less requests and keep the exemption limited to this exact route); add handler tests in `pkg/services/accessrequests/api/slack_test.go` including the forged call from quickstart.md scenario 5 step 5

### Implementation for User Story 5 — frontend (separate PR)

- [X] T135 [US5] Add Slack binding endpoints to `public/app/features/access-requests/api/accessRequestsApi.ts` and build `public/app/features/access-requests/components/SlackBindingsTable.tsx` (status, request URL to paste into Slack, write-only secret field, "re-enter secret" state when `valid` is false)
- [X] T136 [US5] Show the "Access Requests" signing-secret section for Slack contact points to org admins in `public/app/features/alerting/unified/components/receivers/form/GrafanaReceiverForm.tsx`, following `public/app/features/alerting/unified/AGENTS.md`
- [X] T137 [US5] Show in `public/app/features/access-requests/components/PolicyEditor.tsx` whether the chosen contact point will get buttons or a link (`contactPoint.buttons`)
- [X] T138 [US5] Component tests in `public/app/features/access-requests/components/SlackBindingsTable.test.tsx`: secret never displayed after saving, invalid binding prompts re-entry, non-admins do not see the section

**Checkpoint**: Approvers can decide from Slack; unverifiable clicks never decide anything.

---

## Phase 8: User Story 6 - Ask to join a team (Priority: P3)

**Goal**: A non-member asks to join a team as Member, time-boxed or (where the team's policy allows) permanently; the team's admins or policy approvers decide; time-boxed membership is removed at the end.

**Independent Test**: A non-member requests to join a team, a team admin approves, the user appears as a member, and for a time-boxed request the membership is removed at the end; an existing member keeps their membership (quickstart.md scenario 6).

### Tests for User Story 6

- [X] T139 [P] [US6] Team applier tests in `pkg/services/accessrequests/grants/applier_team_test.go` plus rows in `pkg/services/accessrequests/grants/reversal_matrix_test.go`: membership added and removed at the end (acceptance 6.3), pre-existing membership untouched (6.4), membership removed by an administrator during the window stays removed, team deleted during the window ends cleanly
- [X] T140 [US6] Extend `pkg/services/accessrequests/accessrequestsimpl/requests_test.go` and `pkg/services/accessrequests/accessrequestsimpl/standing_test.go`: permanent refused unless the policy allows it (6.2), already a member refused, externally synchronised team not offered, non-members of the org refused (7.5), team home routes to team admins or policy approvers (6.1), a team joined through a grant confers no approver authority (R-06)

### Implementation for User Story 6

- [X] T141 [US6] Implement and register the team-membership effect in `pkg/services/accessrequests/grants/applier_team.go` through `accesscontrol.TeamPermissionsService.SetUserPermission` per R-10; a permanent grant has `access_grant.ends_at` unset as defined in data-model.md §3
- [X] T142 [US6] Invoke the ledger observer from the existing `OnSetUser` option in `pkg/services/accesscontrol/ossaccesscontrol/team.go`
- [X] T143 [US6] Enable the `team` kind in `pkg/services/accessrequests/accessrequestsimpl/home.go`, `pkg/services/accessrequests/accessrequestsimpl/standing.go` and `pkg/services/accessrequests/accessrequestsimpl/requests.go`: team home and its Admins, permanent duration only per `access_request.duration_seconds` and `access_policy.allow_permanent_membership` in data-model.md, refused for externally synchronised teams (R-13) and for non-members of the org; preview returns `permanentAllowed`
- [X] T144 [US6] Add the "Request to join" button for non-members to `public/app/features/teams/TeamPages.tsx` (hidden for externally synced teams and when the feature is off), add "Permanent" to `public/app/features/access-requests/components/RequestForm.tsx` when `permanentAllowed`, and cover both in `public/app/features/teams/TeamPages.test.tsx` and `public/app/features/access-requests/components/RequestForm.test.tsx`

**Checkpoint**: Team membership can be requested and is time-boxed like any other grant.

---

## Phase 9: User Story 7 - Request access to something in another org (Priority: P3)

**Goal**: A link to a resource in another org on the instance shows the request page; the request is created in and decided by the owning org; approval adds the user to that org with no basic role plus the requested access; the membership is removed again at the end unless the user has since been given something else there.

**Independent Test**: A user who is a member of org A only requests a dashboard in org B; an approver in org B approves; the user can open the dashboard and nothing else in org B; after expiry the user is no longer a member (quickstart.md scenario 7).

### Tests for User Story 7

- [X] T145 [P] [US7] Org-member effect tests in `pkg/services/accessrequests/grants/applier_orgmember_test.go` plus rows in `pkg/services/accessrequests/grants/reversal_matrix_test.go`: member added with role `None` and exactly the requested access (acceptance 7.2), membership removed at the end only when nothing else is held (7.3, data-model.md §4 invariant 5), kept when a role, team membership, other permission or other active grant exists, user who was already a member untouched
- [X] T146 [US7] Extend `pkg/services/accessrequests/accessrequestsimpl/home_test.go`, `pkg/services/accessrequests/accessrequestsimpl/requests_test.go` and `pkg/services/accessrequests/accessrequestsimpl/summary_test.go`: lookup in other orgs only when `allow_cross_org` and the owning org's switch allow it, UID present in several other orgs resolved only with `orgId` (R-16), request created in the owning org and decided by its approvers (7.1), switched off → today's `404` (7.4), non-members limited to `resource` (7.5), a non-member always gets the limited view and never another org's approver-only details (SC-007)

### Implementation for User Story 7

- [X] T147 [US7] Extend target lookup in `pkg/services/accessrequests/accessrequestsimpl/home.go` and preview/create in `pkg/services/accessrequests/accessrequestsimpl/requests.go` per R-16: current org first, then other orgs under `allow_cross_org` and `access_request_org_settings.allow_non_member_requests`; set `access_request.org_id` and `access_request.requester_org_member` per data-model.md §1; non-members may only create `resource` requests; preview returns `orgId` and `crossOrg`
- [X] T148 [US7] Implement the `org_member` effect in `pkg/services/accessrequests/grants/applier_orgrole.go` (`org.Service.AddOrgUser` with `org.RoleNone` / `RemoveOrgUser`) and link it from the grant through `access_grant.org_member_effect_id` per data-model.md §3; removal only under data-model.md §4 invariant 5
- [X] T149 [US7] Invoke the ledger observer from `AddOrgUser` and `RemoveOrgUser` in `pkg/services/org/orgimpl/org.go` (same narrow interface as T119) and extend `pkg/services/org/orgimpl/org_test.go`
- [X] T150 [US7] Pass `orgId` from the link through `public/app/features/access-requests/hooks/useAccessRequestFallback.ts`, show the owning org on `public/app/features/access-requests/pages/RequestPage.tsx` when `crossOrg`, and after approval switch to the owning org before navigating to the resource; cover in `public/app/features/access-requests/pages/RequestPage.crossorg.test.tsx`

**Checkpoint**: Cross-org requests work and leave nothing behind when they end.

---

## Phase 10: User Story 8 - Administrators control and oversee the feature (Priority: P3)

**Goal**: Org admins get Administration → Users and access → Access requests: org switches, the org default policy, folders enabled for role elevation, Slack signing secrets, and every request in the org. With the instance gates off nothing in Grafana changes.

**Independent Test**: An org admin disables role elevation; elevation can no longer be requested in that org while resource requests still work (quickstart.md scenario 8).

### Tests for User Story 8

- [X] T151 [P] [US8] Unit and handler tests in `pkg/services/accessrequests/accessrequestsimpl/settings_test.go` and `pkg/services/accessrequests/api/settings_test.go`: only standing org admins (not grant-elevated ones, FR-017) read or write settings and list `scope=org`; org switch off → preview/create `404` while get, revoke and give-up still work; role elevation off → `kind=role` rejected and boot flag `roleElevation` false; an org admin can view, decide (unless requester) and revoke any request of their org (acceptance 8.4)
- [X] T152 [P] [US8] Feature-off regression test in `pkg/services/accessrequests/api/feature_off_test.go` and `pkg/services/navtree/navtreeimpl/navtree_test.go`: with the toggle or `[access_requests] enabled` off there is no route, nav item or boot flag (SC-011, acceptance 8.5)

### Implementation for User Story 8

- [X] T153 [US8] Implement org settings read/write in `pkg/services/accessrequests/accessrequestsimpl/settings.go` (and the upsert in `pkg/services/accessrequests/store/sql.go`) for `access_request_org_settings.enabled`, `access_request_org_settings.role_elevation_enabled` and `access_request_org_settings.allow_non_member_requests` as defined in data-model.md §6, with `settings.changed` audit events
- [X] T154 [US8] Add `GET /settings` and `PUT /settings` handlers with swagger annotations in `pkg/services/accessrequests/api/settings.go` per contracts/http-api.md "Org settings" (read-only `instance` block included)
- [X] T155 [US8] Add `scope=org` to list in `pkg/services/accessrequests/accessrequestsimpl/requests.go` and `pkg/services/accessrequests/api/requests.go` (standing org admins only, state filter, paging)
- [X] T156 [US8] Add `GET /policies?elevationEnabled=true` (standing org admins, own org only) in `pkg/services/accessrequests/accessrequestsimpl/policies.go` and `pkg/services/accessrequests/api/policies.go`, and document it in `specs/001-access-requests/contracts/http-api.md` (TD-6)
- [X] T157 [US8] Add the "Access requests" entry under `navtree.NavIDCfgAccess` for org admins in `pkg/services/navtree/navtreeimpl/admin.go`
- [X] T158 [US8] Add settings, org-list and elevation-folder endpoints to `public/app/features/access-requests/api/accessRequestsApi.ts`
- [X] T159 [US8] Build `public/app/features/access-requests/pages/AdminAccessRequestsPage.tsx` per contracts/ui.md "Admin page": three switches, org default policy (reusing `PolicyEditor`), folders enabled for role elevation, `SlackBindingsTable`, table of all requests with a state filter; register `/admin/access-requests` in `public/app/routes/routes.tsx`
- [X] T160 [US8] Component tests in `public/app/features/access-requests/pages/AdminAccessRequestsPage.test.tsx`: switches save and reflect server state, page unavailable to non-admins, request table filters by state

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Generated artifacts, documentation and whole-feature verification

- [X] T161 Run `make swagger-gen` and commit `public/openapi3.json` and `public/api-merged.json`; then confirm `make gen-go && make gen-feature-toggles && make swagger-gen && git diff --exit-code` is clean (quickstart.md "Automated checks")
- [X] T162 Run `make i18n-extract` so every new string is in `public/locales/en-US/grafana.json`; confirm no hard-coded user-facing strings remain under `public/app/features/access-requests/`
- [X] T163 Delete an org's Access Requests rows (after ending its active grants) when the org is deleted, in `pkg/services/org/orgimpl/org_delete_svc.go`, with a test in `pkg/services/org/orgimpl/org_delete_svc_test.go` (data-model.md §10)
- [X] T164 [P] Write operator and user documentation under `docs/sources/administration/access-requests/_index.md` following `docs/AGENTS.md`: enabling the feature, `[access_requests]` settings, policies, on-call sources and `oncall_allowed_hosts`, Slack app requirements from contracts/slack-actions.md, and the known limitation from spec.md (what a holder creates during a window is not reverted)
- [X] T165 [P] Review metrics in `pkg/services/accessrequests/accessrequestsimpl/metrics.go` against `contribute/backend/instrumentation.md` (single registration, bounded labels, names) and check the spot check in quickstart.md "Metrics spot check"
- [X] T166 Security pass over `pkg/services/accessrequests/` against plan.md gate G11 and add any missing test: no self-approval on any channel (SC-005), grant-derived authority never confers eligibility, unverified Slack actions never decide (SC-006), limited view never widened (SC-007), every authorisation and verification path fails closed, no secret or justification text in logs, all queries parameterised
- [X] T167 [P] Review all new code comments under `pkg/services/accessrequests/` and `public/app/features/access-requests/` against `AGENTS.md` "Comments" (why-only, no links)
- [X] T168 Run `make lint-go`, `go test ./pkg/services/accessrequests/...`, `pnpm exec jest --no-watch public/app/features/access-requests`, `pnpm typecheck`, `pnpm lint` and `pnpm prettier:write`, and fix what they report
- [X] T169 Run the store tests on the SQL matrix (`make devenv sources=postgres_tests,mysql_tests`, `make test-go-integration-postgres` and the MySQL equivalent) for `pkg/services/accessrequests/store/`
- [X] T170 Walk through every manual scenario in `specs/001-access-requests/quickstart.md` on a running instance and record deviations as new tasks
- [X] T171 Prepare separate backend and frontend PR series per story (R-04), list the decisions needing reviewer confirmation (`specs/001-access-requests/spec.md` "Decisions that depart from or tighten the PRD", `specs/001-access-requests/research.md` R-06 note, R-08, R-13, R-21, and TD-1 to TD-7 in `specs/001-access-requests/tasks.md`) in the PR descriptions, and stop for explicit human approval before any `git push` (`AGENTS.md` "Human Review Gates")
- [X] T172 Keep requests readable after their home folder is deleted: tolerate a missing folder in `resolvePolicy` in `pkg/services/accessrequests/accessrequestsimpl/home.go`, with a regression test in `pkg/services/accessrequests/accessrequestsimpl/sweep_test.go` (found by T170: the org-wide list answered 404 once any request pointed at a deleted folder)
- [X] T173 Register the page routes `/access-requests`, `/access-requests/*` and `/admin/access-requests` in `pkg/api/api.go` when the instance gates are on (found by T170: a full page load answered HTTP 404 although the page rendered)
- [X] T174 Wait until the granted dashboard or folder stops refusing the requester before opening it, in `public/app/features/access-requests/pages/RequestPage.tsx` with tests in `public/app/features/access-requests/pages/RequestPage.test.tsx`, and make `e2e-playwright/access-requests/core-loop.spec.ts` assert that the dashboard itself loaded (found by T170: Grafana caches a refusal for `[authorization] cache_ttl`, 30s by default, so a requester refused moments before approval landed on the request form again)
- [X] T175 Offer "Request elevation" in the dashboard controls row used by the new layouts, in `public/app/features/dashboard-scene/scene/DashboardControls.tsx` with tests in `public/app/features/dashboard-scene/scene/DashboardControls.test.tsx`, and remove the entry that never rendered from `public/app/features/dashboard-scene/scene/new-toolbar/Actions.tsx` (found by T170: the button was not visible in the default dashboard view)
- [X] T176 [US6] Show the request to join on a team's page to someone who may not open the team: load the page for signed-in users in `pkg/api/api.go` and `public/app/routes/routes.tsx` when the feature is on, fall back to the request form in `public/app/features/teams/TeamPages.tsx` through `public/app/features/access-requests/hooks/useAccessRequestFallback.ts`, with tests in `public/app/features/teams/TeamPages.test.tsx` (found by T170: non-members without team permissions were redirected home before seeing "Request to join")
- [X] T177 [P] Document the authorization cache delay for grants taking effect and ending in `docs/sources/administration/access-requests/_index.md` (found by T170: identical to hand-made permission changes, so the host cache is left alone)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (needs applied grants to revert). US1 + US2 form the MVP (TD-2)
- **US3 (Phase 5)**: Depends on US1; independent of US2 for development, but ships after the MVP
- **US4 (Phase 6)**: Depends on US2 (reversal, observer) and US3 (policies)
- **US5 (Phase 7)**: Depends on US1 and US3 (policy contact point); independent of US4
- **US6 (Phase 8)**: Depends on US2; uses US3 for team policies but works with built-in defaults
- **US7 (Phase 9)**: Depends on US2; independent of US3–US6
- **US8 (Phase 10)**: Depends on US1; its admin page embeds `PolicyEditor` (US3) and `SlackBindingsTable` (US5), and its role-elevation switch is exercised by US4
- **Polish (Phase 11)**: Depends on all stories that are being shipped

### User Story Dependency Graph

```text
Setup ─► Foundational ─► US1 ─► US2 ─┬─► US4 (also needs US3)
                           │         ├─► US6
                           │         └─► US7
                           ├─► US3 ──┬─► US4
                           │         └─► US5
                           └─► US8 (embeds US3 and US5 components)
```

### Within Each User Story

- Tests are written before or with the code they cover and must pass before the story's checkpoint
- Store → resolvers (standing, home, summary) → eligibility → service operations → API handlers
- Backend PR before frontend PR
- Tasks that name the same file run in ID order; `store/sql.go`, `accessrequestsimpl/requests.go`, `accessrequestsimpl/decisions.go`, `accessrequestsimpl/eligibility.go`, `accessrequestsimpl/home.go`, `accessrequestsimpl/policies.go`, `FE/api/accessRequestsApi.ts`, `FE/components/PolicyEditor.tsx`, `FE/pages/RequestPage.tsx` and `public/app/routes/routes.tsx` are touched by several stories and must not be edited by two tasks at once

### Parallel Opportunities

- Setup: T002, T003, T004, T005 after or alongside T001
- Foundational: T006–T014 are sequential (one file); T015, T016, T018, T019, T020, T021, T024 can run in parallel with them; T028 and T029 in parallel once T027 is defined
- US1: all tests T030–T036 together; then T038, T039, T040, T042, T043, T044 together; frontend components T051, T052, T053, T063 together
- US2: tests T066–T069 together; T082 alongside T081
- US3: tests T084, T087, T088 together
- US4: tests T102, T103, T105 together; sources T109–T112 together with T107
- US5: tests T125–T127 together; T130 and T131 together
- After US2 and US3 are merged, US4, US5, US6, US7 and US8 can be staffed in parallel, coordinating on the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit tests for eligibility in pkg/services/accessrequests/accessrequestsimpl/eligibility_test.go"
Task: "Unit tests for home derivation in pkg/services/accessrequests/accessrequestsimpl/home_test.go"
Task: "Unit tests for the card in pkg/services/accessrequests/accessrequestsimpl/summary_test.go"
Task: "Unit tests for create/cancel/list in pkg/services/accessrequests/accessrequestsimpl/requests_test.go"
Task: "Unit tests for deciding in pkg/services/accessrequests/accessrequestsimpl/decisions_test.go"
Task: "Store tests in pkg/services/accessrequests/store/sql_requests_test.go"
Task: "Handler authorisation tests in pkg/services/accessrequests/api/requests_test.go"

# Launch the independent backend building blocks together:
Task: "StandingAccess in pkg/services/accessrequests/accessrequestsimpl/standing.go"
Task: "HomeResolver in pkg/services/accessrequests/accessrequestsimpl/home.go"
Task: "Summary and views in pkg/services/accessrequests/accessrequestsimpl/summary.go"
Task: "Applier registry and resource apply in pkg/services/accessrequests/grants/applier.go and applier_resource.go"
Task: "Notification fan-out in pkg/services/accessrequests/accessrequestsimpl/notify.go"
Task: "Email templates in emails/templates/access_request_*.mjml|txt"

# Launch the independent frontend components together:
Task: "ResourceCard in public/app/features/access-requests/components/ResourceCard.tsx"
Task: "RequestForm in public/app/features/access-requests/components/RequestForm.tsx"
Task: "Timeline and DecisionButtons in public/app/features/access-requests/components/"
```

## Parallel Example: User Story 2

```bash
Task: "Reversal matrix in pkg/services/accessrequests/grants/reversal_matrix_test.go"
Task: "Reverter tests in pkg/services/accessrequests/grants/reverter_test.go"
Task: "Observer tests in pkg/services/accessrequests/grants/observer_test.go"
Task: "Revoke / give-up / extend tests in pkg/services/accessrequests/api/grants_test.go"
```

## Parallel Example: User Story 4

```bash
Task: "Guarded HTTP client in pkg/services/accessrequests/oncall/httpclient.go"
Task: "PagerDuty source in pkg/services/accessrequests/oncall/pagerduty.go"
Task: "Opsgenie source in pkg/services/accessrequests/oncall/opsgenie.go"
Task: "Grafana IRM source in pkg/services/accessrequests/oncall/irm.go"
Task: "Custom source in pkg/services/accessrequests/oncall/custom.go"
```

## Parallel Example: User Story 5

```bash
Task: "Signature tests in pkg/services/accessrequests/slack/verify_test.go"
Task: "Pipeline tests in pkg/services/accessrequests/slack/actions_test.go"
Task: "Slack client in pkg/services/accessrequests/slack/client.go"
Task: "Signature verification in pkg/services/accessrequests/slack/verify.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1 and validate it on a development instance (quickstart.md scenario 1)
4. Complete Phase 4: User Story 2 and validate it (quickstart.md scenario 2)
5. **STOP and VALIDATE**: only now is the feature safe to enable for anyone, because grants end (TD-2)

### Incremental Delivery

1. Setup + Foundational → nothing visible, schema and wiring in place
2. US1 + US2 → MVP: request, decide, apply, expire, revoke, extend
3. US3 → owners' policies and two approvals
4. US4 → on-call auto-approval and role elevation
5. US5 → Slack decisions
6. US6 → team membership requests
7. US7 → cross-org requests
8. US8 → admin page and org switches
9. Polish → generated artifacts, docs, full quickstart run

Each increment is behind the toggle and `[access_requests] enabled`, leaves earlier stories working, and ships as a backend PR followed by a frontend PR.

### Parallel Team Strategy

1. The whole team completes Setup and Foundational, then US1 and US2 (shared core files)
2. Then: Developer A — US3 followed by US4; Developer B — US6 then US7; Developer C — US8, then US5 once US3 is merged
3. Coordinate on the shared files listed under "Within Each User Story"

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Field constraints live in data-model.md; tasks cite `Entity.field` instead of repeating them
- Use `testing/synctest` for anything time-dependent; name store tests `TestIntegration*` only when they need the SQL matrix
- Frontend tests follow the `frontend-testing-strategy` skill; run Jest with `pnpm exec jest --no-watch`
- Comments explain why only, and contain no links
- Commit after each task or logical group; never `git push` without explicit human approval
- Stop at any checkpoint to validate the story independently
