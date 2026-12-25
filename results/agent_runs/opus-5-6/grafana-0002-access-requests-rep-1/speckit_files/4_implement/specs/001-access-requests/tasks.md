---

description: "Task list for Access Requests & Just-in-Time Access"
---

# Tasks: Access Requests & Just-in-Time Access

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. plan.md has a Testing section, `AGENTS.md` requires tests for new functionality, and SC-007 to SC-010 are defined by testing. Write a story's test tasks first and see them fail.

**Organization**: Grouped by user story. Within a story, **Backend** and **Frontend** are separate pull requests, as the repository requires.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbours (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- *R1* to *R17* are sections of research.md. *FR* and *SC* numbers are in spec.md.
- Names like `access_request.kind` are `Entity.field` definitions in data-model.md, which is the only source for their constraints.

## Path Conventions

- Workflow: `pkg/services/accessrequests/`
- Overlay: `pkg/services/accesscontrol/grants/`
- Frontend: `public/app/features/access-requests/`
- Go tests sit beside the code. Tests that need the SQL matrix are named `TestIntegration*`. Use `testing/synctest` for time, never sleeps.

## Decisions made while generating tasks

Nobody was available to ask, so these gaps in the design documents were settled as follows.

| # | Gap | Decision |
|---|---|---|
| D1 | `grants.Applier.Apply` is idempotent per grant, so it can't also add access created later under that grant | Add `AddDerived(ctx, grantUID, Access)` to `Applier` (T025), and update `contracts/configuration-and-internals.md` in the same change |
| D2 | No default duration is given for an org that never saved a default policy | 4 hours, lowered to the instance maximum if that is shorter; one approval; no permanent access; every kind that suits the home (T047) |
| D3 | A grant of 15 minutes or less would get its reminder immediately | No reminder for windows of 15 minutes or less (T133) |
| D4 | The API contract covers all kinds and policy fields, but stories land one at a time | Until its story lands, a kind is refused as `accessrequests.cannot-request` and a policy field as `accessrequests.invalid` (T050, T078) |
| D5 | Trusted email is needed by both US4 and US5 | Built first in US4 (T108 to T112), as in plan step 8. US5 needs only those tasks from US4 |
| D6 | `pkg/services/accessrequests/accessrequestsimpl/store.go` would be edited by every story | Policies, deliveries and quotas get their own `store_*.go` files |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Switches, configuration and empty packages. Plan step 1.

- [X] T001 Add the `accessRequests` toggle (public preview, off by default) in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`
- [X] T002 [P] Parse and validate `[access_requests]` in new `pkg/setting/setting_access_requests.go`, call it from `pkg/setting/setting.go`, and add the section to `conf/defaults.ini` and `conf/sample.ini` as given in `contracts/configuration-and-internals.md`. Invalid values stop startup; `slack_app_signing_secret` is redacted in the settings API. Test limits, defaults and redaction in `pkg/setting/setting_access_requests_test.go`
- [X] T003 [P] Create the workflow package: `Service` interface in `pkg/services/accessrequests/accessrequests.go`, domain types in `pkg/services/accessrequests/models.go`, `errutil` errors for every message ID in `contracts/rest-api.md` in `pkg/services/accessrequests/errors.go`, and a fake in `pkg/services/accessrequests/accessrequeststest/fake.go`
- [X] T004 [P] Create the overlay package `pkg/services/accesscontrol/grants/grants.go` with the interfaces from `contracts/configuration-and-internals.md` and the `Grant`, `Item`, `Access`, `Authority` and `EndReason` types. It may import only low-level packages, so that user, org and team code can import it
- [X] T005 [P] Add owners for `pkg/services/accessrequests/`, `pkg/services/accesscontrol/grants/`, `public/app/features/access-requests/` and the new docs folder to `.github/CODEOWNERS`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, overlay, standing evaluation, cache versioning and the guard. Plan steps 1 to 3.

**⚠️ CRITICAL**: No story may apply a grant until this phase is complete, **including the guard**. A folder Admin grant already lets its holder give access to others.

### Schema

- [X] T006 Create the request tables in `pkg/services/sqlstore/migrations/access_requests_mig.go` and register the file in `migrations.go`. Take columns, types, nullability, uniqueness and indexes from data-model.md for:
  - `access_request.id`, `access_request.uid`, `access_request.org_id`, `access_request.requester_id`, `access_request.kind`, `access_request.target_kind`, `access_request.target_uid`, `access_request.origin_dashboard_uid`, `access_request.level`, `access_request.home_kind`, `access_request.home_uid`, `access_request.duration_seconds`, `access_request.justification`, `access_request.state`, `access_request.state_reason`, `access_request.required_approvals`, `access_request.summary`, `access_request.extends_grant_uid`, `access_request.pending_key`, `access_request.oncall_state`, `access_request.created`, `access_request.updated`, `access_request.expires_at`, `access_request.decided_at`
  - `access_request_decision.id`, `access_request_decision.request_uid`, `access_request_decision.decider_id`, `access_request_decision.decider_type`, `access_request_decision.outcome`, `access_request_decision.channel`, `access_request_decision.source`, `access_request_decision.created`
  - `access_request_event.id`, `access_request_event.request_uid`, `access_request_event.type`, `access_request_event.actor_id`, `access_request_event.channel`, `access_request_event.data`, `access_request_event.created`
  - `access_request_delivery.id`, `access_request_delivery.request_uid`, `access_request_delivery.type`, `access_request_delivery.channel`, `access_request_delivery.recipient_id`, `access_request_delivery.receiver_uid`, `access_request_delivery.integration_uid`, `access_request_delivery.fingerprint`, `access_request_delivery.slack_team_id`, `access_request_delivery.slack_channel_id`, `access_request_delivery.slack_message_ts`, `access_request_delivery.action_token_hash`, `access_request_delivery.state`, `access_request_delivery.attempts`, `access_request_delivery.next_attempt_at`, `access_request_delivery.last_error`. Slack rows must store 0 in `recipient_id`, as data-model.md says, never null: databases treat nulls as distinct, so the unique index wouldn't stop a second post
  - `access_request_notification.id`, `access_request_notification.user_id`, `access_request_notification.org_id`, `access_request_notification.request_uid`, `access_request_notification.type`, `access_request_notification.created`, `access_request_notification.read_at`
- [X] T007 Add the grant, policy and small tables to `pkg/services/sqlstore/migrations/access_requests_mig.go`, following data-model.md for:
  - `access_grant.uid`, `access_grant.request_uid`, `access_grant.org_id`, `access_grant.user_id`, `access_grant.state`, `access_grant.starts_at`, `access_grant.ends_at`, `access_grant.reminder_sent_at`, `access_grant.end_reason`, `access_grant.ended_by`, `access_grant.attempts`, `access_grant.next_attempt_at`, `access_grant.last_error`
  - `access_grant_item.id`, `access_grant_item.grant_uid`, `access_grant_item.org_id`, `access_grant_item.kind`, `access_grant_item.derived`, `access_grant_item.created_by`, `access_grant_item.assignee_type`, `access_grant_item.assignee_id`, `access_grant_item.role_id`, `access_grant_item.ref`, `access_grant_item.value`, `access_grant_item.created`, `access_grant_item.removed_at`
  - `access_request_policy.org_id`, `access_request_policy.home_kind`, `access_request_policy.home_uid`, `access_request_policy.required_approvals`, `access_request_policy.default_duration_seconds`, `access_request_policy.max_duration_seconds`, `access_request_policy.allow_permanent`, `access_request_policy.allowed_kinds`, `access_request_policy.receiver_uid`, `access_request_policy.integration_uid`, `access_request_policy.receiver_fingerprint`, `access_request_policy.receiver_confirmed_by`, `access_request_policy.oncall_type`, `access_request_policy.oncall_config`, `access_request_policy.oncall_secure`, `access_request_policy.oncall_changed_by`, `access_request_policy.elevation_delegated`, `access_request_policy.elevation_delegated_by`, `access_request_policy.elevation_suspended`, `access_request_policy.version`
  - `access_request_policy_approver.policy_id`, `access_request_policy_approver.type`, `access_request_policy_approver.approver_id`
  - `access_request_org_settings.org_id`, `access_request_org_settings.enabled`, `access_request_org_settings.elevation_enabled`, `access_request_org_settings.updated_by`, `access_request_org_settings.updated`; `access_request_user_quota.user_id` and its counters; `access_epoch.org_id`, `access_epoch.epoch`
- [X] T008 Add the columns on existing tables to `pkg/services/sqlstore/migrations/access_requests_mig.go`, following data-model.md for `org_user.elevated_role`, `org_user.grant_only`, `team_member.grant_only`, `temp_user.access_grant_uid` and `user.email_trust`. No backfill
- [X] T009 Regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`, and add `TestIntegration*` coverage of the unique and nullable indexes in `pkg/services/sqlstore/migrations/access_requests_mig_test.go`

### Overlay reads: effective role and hidden grant roles (R2)

- [X] T010 Move the OSS role prefixes to one shared variable that includes `grants:` in `pkg/services/accesscontrol/roles.go`, and use it in `pkg/services/accesscontrol/acimpl/service.go` and `pkg/services/authz/rbac/legacypermissions/loader.go`
- [X] T011 [P] Return the higher of `org_user.role` and `org_user.elevated_role` (data-model.md) as the org role in `pkg/services/user/userimpl/queries/get_signed_in_user.sql`, and update the snapshots in `pkg/services/user/userimpl/testdata/`
- [X] T012 [P] Use the effective role in `pkg/services/authz/rbac/store/basic_role_query.sql` and update the snapshots in `pkg/services/authz/rbac/store/testdata/`
- [X] T013 Use the effective role in `basicRoleAssignsSQL`, and add an `ExcludeGrants` option to `GetUserPermissionsQuery` and `SearchOptions` that excludes `grants:%` roles, `elevated_role` and `grant_only` memberships, in `pkg/services/accesscontrol/{models.go,accesscontrol.go,database/database.go}`. Test both modes in `pkg/services/accesscontrol/database/database_test.go`
- [X] T014 [P] Make the org store overlay-aware in `pkg/services/org/orgimpl/store.go`: `AddOrgUser` on a row with `org_user.grant_only` set (data-model.md) writes the standing role and clears the flag instead of failing; `RemoveOrgUser` marks the user's grants in that org as due in the same transaction. Test in `store_test.go`, including that `validate_org_admin.sql` ignores temporary Admins (FR-028)
- [X] T015 [P] Make team membership overlay-aware in `pkg/services/team/teamimpl/store.go`, the membership hooks in `pkg/services/accesscontrol/ossaccesscontrol/team.go`, and `pkg/registry/apis/iam/legacy/team_binding.go`: adding a member whose row has `team_member.grant_only` set (data-model.md) makes the row standing and clears the flag; removing a member keeps the row while a grant covers it. Test in `pkg/services/team/teamimpl/store_test.go`
- [X] T016 [P] In `pkg/services/authn/authnimpl/sync/org_sync.go`, keep `grant_only` memberships that the provider doesn't assert, and clear the flag on those it does. Test in `org_sync_test.go` that signing in neither ends nor extends a grant
- [X] T017 Remove grant roles and mark grants as due when their user, org, team or resource is deleted, in `pkg/services/accesscontrol/database/database.go`, `pkg/services/org/orgimpl/store.go` and `pkg/services/team/teamimpl/store.go`. Confirm by test that `DeleteResourcePermissions` in `pkg/services/accesscontrol/resourcepermissions/store.go` removes `grants:` rows for a deleted scope

### Cache versioning (R6)

- [X] T018 Implement `Epochs` in `pkg/services/accesscontrol/grants/grantsimpl/epochs.go`, and context helpers plus the newest epoch seen per org in `pkg/services/accesscontrol/grants/epoch_context.go`. `Bump` fails outside a transaction. Follow data-model.md `access_epoch.epoch` for a missing row
- [X] T019 Load the epoch once per authenticated request after identity is resolved, in new `pkg/services/authn/authnimpl/sync/epoch_sync.go` registered in `pkg/services/authn/authnimpl/registration.go`. Skip the read when the feature is unavailable and no unfinished grant existed at startup
- [X] T020 Add the epoch to the direct, team, basic role and search cache keys, and make clearing by key use the newest epoch seen, in `pkg/services/accesscontrol/cacheutils.go` and `pkg/services/accesscontrol/acimpl/{service.go,legacy_user_permissions.go}`
- [X] T021 [P] Add the epoch to the signed-in user cache key in `pkg/services/user/userimpl/legacy_user.go`
- [X] T022 [P] Add the epoch to the RBAC service's keys in `pkg/services/authz/rbac/{cache.go,service.go}` and the keys in `pkg/services/authz/rbac/legacypermissions/loader.go`. The RBAC service reads the epoch from its own store, because the in-process channel drops context values

### Applying, ending and standing evaluation (R2 to R4)

- [X] T023 [P] Define the access levels from R3 in `pkg/services/accesscontrol/grants/levels.go`: dashboard and folder action sets, data source Query/Edit/Admin, and Team Member. Take the values low-level packages can't import as parameters. Test in `pkg/services/accesscontrol/grants/levels_test.go`
- [X] T024 Write the overlay tests as a table in `pkg/services/accesscontrol/grants/grantsimpl/applier_integration_test.go`: every order of grant, standing change and end, asserting that final access equals standing access plus the remaining grants (FR-025, FR-026, SC-007). Cover overlaps, a lower standing permission, a lowered role, separate team or org additions during the window, already deleted rows, and ending twice
- [X] T025 Implement `Applier` (`Apply`, `Extend`, `End`, and `AddDerived` from D1) with its store in `pkg/services/accesscontrol/grants/grantsimpl/{applier.go,store.go}`. Follow data-model.md's grant state diagram for `access_grant.state` and its table of what ending does for each `access_grant_item.kind`. Name roles `grants:<grantUID>:<assignee>`, store action sets, recompute `org_user.elevated_role`, set `access_grant.starts_at` and `access_grant.ends_at` only as access is applied, and bump the epoch in the same transaction
- [X] T026 [P] Write tests for the standing evaluator in `pkg/services/accesscontrol/grants/grantsimpl/standing_integration_test.go`: folder inheritance, team access, `grant_only` teams, elevated roles, Grafana Server Admin not counting as org admin, service accounts created under a grant having no standing access, and no use of caches
- [X] T027 Implement `StandingEvaluator` in `pkg/services/accesscontrol/grants/grantsimpl/standing.go` using `ExcludeGrants` (T013)

### Guard (R5, FR-027)

- [X] T028 Write guard tests in `pkg/services/accesscontrol/grants/grantsimpl/guard_integration_test.go` for each row of the R5 table: standing authority wins, the latest-ending sufficient grant is chosen, otherwise the earliest-ending of those involved, chained access, a token created under a grant acting under that grant, non-overlay changes refused, and an evaluation error returning an error rather than standing
- [X] T029 Implement `Guard` in `pkg/services/accesscontrol/grants/grantsimpl/guard.go`, with `accesscontrol.grant-not-delegable` (403) in `pkg/services/accesscontrol/grants/errors.go`
- [X] T030 Wire the overlay providers in `pkg/server/wire.go`, bind the interfaces in the OSS set in `pkg/server/wireext/oss.go`, and run `make gen-go`. Fix any import cycle by moving types into `pkg/services/accesscontrol/grants/`, not by weakening the guard
- [X] T031 Call the guard in `SetUserPermission`, `SetTeamPermission`, `SetBuiltInRolePermission` and `SetPermissions` in `pkg/services/accesscontrol/resourcepermissions/service.go`: raising access under a grant adds a derived item, while lowering or removing acts on standing access. Test in `service_test.go`
- [X] T032 Tie only the creator's own permission on new content to the grant, and leave the standard Editor/Viewer defaults standing, in `pkg/registry/apis/folders/folder_storage.go`, the `SetDefaultPermissionsAfterCreate` path in `pkg/services/dashboards/service/dashboard_service.go`, and `pkg/services/accesscontrol/ossaccesscontrol/{receivers.go,routes.go}`. Test in `pkg/services/dashboards/service/default_permissions_test.go` and beside the others
- [X] T033 [P] Call the guard when adding a member or changing a role in `pkg/api/org_users.go`. Under a grant, write a derived `org_member` or `basic_role` item (data-model.md `access_grant_item.kind`). Test in `org_users_test.go`
- [X] T034 [P] Call the guard for invitations in `pkg/api/org_invite.go`, storing data-model.md `temp_user.access_grant_uid` through `pkg/services/temp_user/{model.go,tempuserimpl/store.go}`. An invitation accepted during the window becomes a derived membership; a revoked one or one whose grant has ended is refused. Test in `pkg/api/org_invite_test.go`
- [X] T035 [P] Call the guard for accounts and tokens in `pkg/services/serviceaccounts/manager/service.go`, recording them as derived `service_account` and `service_account_token` items. Test in `service_test.go` that ending disables the account and revokes the tokens
- [X] T036 [P] Refuse grant-backed writes to users, teams, team bindings, service accounts, tokens, roles, role bindings and resource permissions in `IdentityAccessManagementAPIBuilder.Validate` in `pkg/registry/apis/iam/register.go`, covering create, update and delete. If an operation doesn't reach `Validate`, refuse it in that resource's store. Test in `pkg/registry/apis/iam/register_test.go`
- [X] T037 Include the end time in success messages for the permission, member, role, invitation, service account and token endpoints when the caller relies on a grant, in `pkg/services/accesscontrol/resourcepermissions/api.go`, `pkg/api/{org_users.go,org_invite.go}` and `pkg/services/serviceaccounts/api/{api.go,token.go}`
- [X] T038 Add a test in `pkg/services/accesscontrol/grants/callers_test.go` that parses `pkg/` and fails when `AddOrgUser`, `UpdateOrgUser`, `CreateTempUser`, `CreateServiceAccount` or `AddServiceAccountToken` gains a caller missing from a reviewed list. Give each listed caller a reason

### Availability and proof

- [X] T039 Implement the availability check from R9 in `pkg/services/accessrequests/accessrequestsimpl/availability.go`: toggle, instance setting, Zanzana as primary engine, `zanzanaNoLegacyClient`, the three Kubernetes redirects, and whether the access control implementation declares grant support. Log an error at startup with the reason. Ending grants never consults it. Test in `availability_test.go`
- [X] T040 Write a two-server integration test on one database in `pkg/tests/api/accessrequests/two_servers_test.go`: with the user active on both, applying and ending on one is visible on the other's next request (FR-029)

**Checkpoint**: Grants can be applied and ended in code, nothing outlives them, and existing suites pass unchanged with the feature off.

---

## Phase 3: User Story 1 - Request access from a link and get a time-boxed grant (Priority: P1) 🎯 MVP

**Goal**: Ask, decide in Grafana, open the target, and lose the access on time, for dashboards, folders and data sources.

**Independent Test**: With no policies, Slack or on-call source, a user without access requests a dashboard, a folder admin approves it in Grafana, the user can open it, and after the window they cannot (quickstart scenarios 1, 2 and 9).

### Tests for User Story 1

- [X] T041 [P] [US1] Submission tests in `pkg/services/accessrequests/accessrequestsimpl/submit_test.go`: validation, the limits in FR-006, duplicates under concurrency, home mismatch, already has access, non-human identities, and one generic refusal for every case listed under `accessrequests.cannot-request`
- [X] T042 [P] [US1] Decision tests in `pkg/services/accessrequests/accessrequestsimpl/decide_integration_test.go`: two decisions at once, the requester's own request, an approver who lost standing, a moved target, a deleted target, a failed apply and its retry, and org admins added when too few approvers remain
- [X] T043 [P] [US1] Sweeper tests with `synctest` in `pkg/services/accessrequests/accessrequestsimpl/sweeper_test.go`: ending on time and at startup, 7-day expiry, resumed applies, one failure not blocking others, backoff, and ending with the feature off
- [X] T044 [P] [US1] API tests in `pkg/services/accessrequests/api/api_test.go`: `GET /target` and `POST /` responses byte for byte equal for existing and missing targets apart from the UID (SC-008); no emails, logins, folder path or summary in the requester view; the same 404 for hidden and missing requests; 404 everywhere when unavailable

### Backend for User Story 1

- [X] T045 [US1] Implement the request, decision and event store in `pkg/services/accessrequests/accessrequestsimpl/store.go` with `sqltemplate` queries in `pkg/services/accessrequests/accessrequestsimpl/queries/`. Events (data-model.md `access_request_event.type`) have insert and list only. Derive `access_request.pending_key` as data-model.md defines it, and clear it on leaving pending
- [X] T046 [P] [US1] Implement per-user limits in `pkg/services/accessrequests/accessrequestsimpl/store_quota.go`, locking the counter row first (R7). Follow data-model.md `access_request_user_quota.user_id`
- [X] T047 [P] [US1] Implement effective policy resolution with the built-in defaults from D2 in `pkg/services/accessrequests/accessrequestsimpl/policies.go`, behind a function that US2 extends with stored policies
- [X] T048 [P] [US1] Derive the home and build the resource summary from the live target in `pkg/services/accessrequests/accessrequestsimpl/homes.go`, for dashboards (including those without a folder), folders and data sources. Remove user info and query string from URLs; never read `secureJsonData` or `jsonData`. Test in `homes_test.go`
- [X] T049 [US1] Resolve eligible approvers in `pkg/services/accessrequests/accessrequestsimpl/approvers.go` with `StandingEvaluator`, per data-model.md's validation rules and R3's meaning of "Admin on the home". Leave out the requester, add org admins when too few remain, and report when nobody can approve. Test in `approvers_test.go`
- [X] T050 [US1] Implement submission in `pkg/services/accessrequests/accessrequestsimpl/submit.go` in the order given in plan.md, committing the quota count first. Validate against data-model.md `access_request.kind`, `access_request.target_kind`, `access_request.level`, `access_request.duration_seconds` and `access_request.justification`. Accept only kind `resource` in this story (D4)
- [X] T051 [US1] Implement `Decide`, cancel, revoke and retry in `pkg/services/accessrequests/accessrequestsimpl/decide.go` as R7 describes: one transaction for the decision, a second for applying. Follow data-model.md for `access_request.state` transitions, `access_request.required_approvals`, `access_request_decision.outcome` and `access_request_decision.channel`
- [X] T052 [US1] Implement in-app notifications and email in `pkg/services/accessrequests/accessrequestsimpl/notify.go` and `store_deliveries.go`, with retry state per data-model.md `access_request_delivery.state` and `access_request_notification.read_at`. Email content is limited to FR-039. Without SMTP, in-app still works
- [X] T053 [P] [US1] Add new-request and outcome emails as `emails/templates/access_request_new.{mjml,txt}` and `emails/templates/access_request_outcome.{mjml,txt}`, and generate them into `public/emails/` with `emails/Makefile`. User-written text is escaped, and links open the request page only
- [X] T054 [US1] Implement the sweeper in `pkg/services/accessrequests/accessrequestsimpl/sweeper.go` as R8 describes: end due grants, expire requests per data-model.md `access_request.expires_at`, resume stale applies, end grants of disabled or removed users and deleted targets, cancel requests whose target is gone, retry deliveries, and delete notifications after the period in data-model.md
- [X] T055 [P] [US1] Register the metrics in `pkg/services/accessrequests/accessrequestsimpl/metrics.go` following `contracts/configuration-and-internals.md` and `contribute/backend/instrumentation.md`. Leave out the on-call and Slack ones until US4 and US5
- [X] T056 [P] [US1] Add structured logs for the FR-056 events and an `AuditRecorder` with a no-op OSS implementation in `pkg/services/accessrequests/accessrequestsimpl/audit.go`, bound in `pkg/server/wireext/oss.go`
- [X] T057 [US1] Assemble the service in `pkg/services/accessrequests/accessrequestsimpl/service.go`, register the sweeper always in `pkg/registry/backgroundsvcs/background_services.go`, wire it in `pkg/server/wire.go`, and run `make gen-go`
- [X] T058 [US1] Implement routes and DTOs in `pkg/services/accessrequests/api/{api.go,dtos.go,views.go}` for `/target`, submit, list, get, cancel, decisions, revoke, retry, `/notifications` and `/my-grants` per `contracts/rest-api.md`. Requester and approver views are separate types, not one filtered type. Require a signed-in human user
- [X] T059 [US1] Add `accessRequests` to the frontend settings in `pkg/api/dtos/frontend_settings.go` and `pkg/api/bootdata.go`, and an *Access requests* nav item in `pkg/services/navtree/navtreeimpl/navtree.go`, both only when the feature is available
- [X] T060 [US1] In `pkg/api/api.go`, serve the app for data source edit pages and the new frontend routes to signed-in users when the feature is available, instead of blocking on the server. With the feature off the checks stay as they are. Test both in `pkg/api/api_test.go`
- [X] T061 [US1] Add swagger annotations in `pkg/services/accessrequests/api/` and run `make swagger-gen`

### Frontend for User Story 1

- [X] T062 [US1] Add the access request endpoints to the filter in `packages/grafana-api-clients/src/scripts/generate-rtk-apis.ts`, run `pnpm --filter @grafana/api-clients generate-apis`, and add cache tags in `public/app/features/access-requests/api/accessRequestsApi.ts` on top of `public/app/api/clients/legacy/index.ts`. Type the new setting in `packages/grafana-runtime/src/config.ts`
- [X] T063 [P] [US1] Add mock handlers for the API in `packages/grafana-test-utils/src/handlers/api/access-requests/handlers.ts` and register them in `packages/grafana-test-utils/src/handlers/all-handlers.ts`
- [X] T064 [US1] Build the request page in `public/app/features/access-requests/pages/RequestAccessPage.tsx` and form in `public/app/features/access-requests/components/RequestForm.tsx`, showing only kind and UID before submission, with "the owners' default" preselected. Show it identically for 403 and 404. Test in `RequestAccessPage.test.tsx`
- [X] T065 [US1] Build the pending and outcome view in `public/app/features/access-requests/components/RequestStatus.tsx` and the hook `public/app/features/access-requests/hooks/useRequestStatus.ts`: poll every 3 seconds, and on approval load the target with a full navigation so permissions are fresh. Include cancel, timeline and "nobody else can approve". Test in `RequestStatus.test.tsx`
- [X] T066 [US1] Build the inbox and own requests in `public/app/features/access-requests/pages/AccessRequestsPage.tsx`, and the single request page in `public/app/features/access-requests/pages/RequestDetailsPage.tsx` with `public/app/features/access-requests/components/{ResourceSummary,DecisionActions,Timeline}.tsx`, for approve, deny, revoke and retry. All user-written text renders as plain text. Test in `RequestDetailsPage.test.tsx`, including already-decided and own-request errors
- [X] T067 [US1] Add the routes from `contracts/configuration-and-internals.md` in `public/app/routes/routes.tsx`, and an unread badge polling every 60 seconds on the nav item using `public/app/features/access-requests/hooks/useUnreadCount.ts`
- [X] T068 [P] [US1] Show the request page for permission and not-found errors on dashboards in `public/app/features/dashboard/containers/DashboardPageError.tsx`, keeping today's error when the feature is off or the user is anonymous. Test both in `DashboardPageError.test.tsx`
- [X] T069 [P] [US1] Add an error state for folders in `public/app/features/browse-dashboards/BrowseDashboardsPage.tsx`, and test it in `BrowseDashboardsPage.test.tsx`
- [X] T070 [P] [US1] Show the request page for data sources the user can't open in `public/app/features/connections/pages/EditDataSourcePage.tsx` and `public/app/features/datasources/components/EditDataSource.tsx`, and test it in `EditDataSource.test.tsx`
- [X] T071 [US1] Build a grant notice in `public/app/features/access-requests/components/GrantNotice.tsx` from `/my-grants`, and show it in `public/app/core/components/AccessControl/Permissions.tsx`, `public/app/features/teams/TeamPermissions.tsx`, `public/app/features/users/UsersListPage.tsx`, `public/app/features/org/UserInvitePage.tsx` and `public/app/features/serviceaccounts/{ServiceAccountCreatePage,ServiceAccountPage}.tsx` (FR-027). Test in `GrantNotice.test.tsx`

**Checkpoint**: The core loop works end to end. Validate it with quickstart scenarios 1, 2 and 9.

---

## Phase 4: User Story 2 - Owners control how their access is requested (Priority: P1)

**Goal**: Folder, team and data source admins set approvers, approvals, durations and kinds; org admins manage everything and can switch the feature off.

**Independent Test**: Set a two-approver policy on a folder, request a dashboard in a subfolder, and confirm two different named approvers are needed (quickstart scenario 3).

### Tests for User Story 2

- [X] T072 [P] [US2] Policy tests in `pkg/services/accessrequests/accessrequestsimpl/policies_integration_test.go`: nearest-ancestor inheritance, what the org default does and doesn't supply (FR-034), version conflicts, temporary admins refused (FR-016), and limits against the instance maximum
- [X] T073 [P] [US2] Extend `pkg/services/accessrequests/accessrequestsimpl/decide_integration_test.go` with two approvals, a single final denial, the same person approving twice, an earlier approver losing eligibility, and a policy that changes while a request is pending
- [X] T074 [P] [US2] API tests in `pkg/services/accessrequests/api/policies_test.go` for policy and settings permissions, and for an inherited policy whose folder the viewer can't see

### Backend for User Story 2

- [X] T075 [US2] Implement the policy, approver and org settings store in `pkg/services/accessrequests/accessrequestsimpl/store_policies.go`, using data-model.md `access_request_policy.version` for concurrency and data-model.md `access_request_org_settings.enabled` for a missing row
- [X] T076 [US2] Extend `pkg/services/accessrequests/accessrequestsimpl/policies.go` with stored policies and inheritance. Validate against data-model.md `access_request_policy.required_approvals`, `access_request_policy.default_duration_seconds`, `access_request_policy.max_duration_seconds`, `access_request_policy.allow_permanent`, `access_request_policy.allowed_kinds` and `access_request_policy_approver.type`. Saving needs standing Admin on the home or org admin
- [X] T077 [US2] Use named users and teams and the required approvals in `pkg/services/accessrequests/accessrequestsimpl/{approvers.go,decide.go}`: count only approvals from people still eligible, and return `accessrequests.policy-changed` when the request no longer fits
- [X] T078 [US2] Add the policy endpoints (GET, PUT, DELETE) in `pkg/services/accessrequests/api/policies.go` and `/settings` in `pkg/services/accessrequests/api/settings.go`, with swagger annotations. Refuse contact point, on-call and delegation fields until US5, US4 and US3 (D4)
- [X] T079 [US2] When an org turns the feature off, cancel its pending requests in the same transaction, in `pkg/services/accessrequests/accessrequestsimpl/policies.go`, and make the frontend settings in `pkg/api/bootdata.go` follow the current org. Active grants still end
- [X] T080 [US2] Remove policies when their folder, team or data source is deleted, and approver rows when the user or team is, as a sweeper step in `pkg/services/accessrequests/accessrequestsimpl/sweeper.go`. Run `make swagger-gen`

### Frontend for User Story 2

- [X] T081 [US2] Regenerate the client (as T062) and build the policy editor in `public/app/features/access-requests/components/PolicyEditor.tsx` with approver picker, approvals, durations, kinds, inherited state and version conflicts. Test in `PolicyEditor.test.tsx`
- [X] T082 [P] [US2] Split the folder permissions drawer into *Permissions* and *Access requests* tabs in `public/app/features/browse-dashboards/components/FolderActionsButton.tsx` and `public/app/features/browse-dashboards/components/FolderDetailsActions/FolderDetailsActions.tsx`, and test it in `FolderActionsButton.test.tsx`
- [X] T083 [P] [US2] Add an *Access requests* tab for teams in `public/app/features/teams/state/navModel.ts` and `public/app/features/teams/TeamPages.tsx`
- [X] T084 [P] [US2] Add an *Access requests* tab for data sources, in OSS too, in `public/app/features/datasources/state/navModel.ts` and `public/app/features/connections/routes.tsx`, with a page in `public/app/features/connections/pages/DataSourceAccessRequestsPage.tsx`
- [X] T085 [US2] Build org settings and the default policy in `public/app/features/access-requests/pages/OrgSettingsPage.tsx`, routed at `/admin/access-requests` in `public/app/routes/routes.tsx`. Test in `OrgSettingsPage.test.tsx`
- [X] T086 [US2] Backend PR: add the settings page to the Administration nav in `pkg/services/navtree/navtreeimpl/admin.go`, for org admins only

**Checkpoint**: First usable release (plan steps 1 to 6).

---

## Phase 5: User Story 3 - Temporary role elevation (Priority: P2)

**Goal**: Request Editor or Admin for a limited time, decided by org admins or by a folder's approvers where an org admin delegated it.

**Independent Test**: Request Editor from a dashboard in a folder with and without delegation; confirm who is asked each time and that the role reverts (quickstart scenarios 4 and 5).

### Tests for User Story 3

- [X] T087 [P] [US3] Home and delegation tests in `pkg/services/accessrequests/accessrequestsimpl/elevation_integration_test.go`: every condition in FR-013, org Admin always decided by org admins, suspension and confirmation, a subfolder with its own policy not inheriting, an origin dashboard the user can't view, and elevation disabled for the org
- [X] T088 [P] [US3] End-to-end chained access test in `pkg/tests/api/accessrequests/elevation_test.go`, following quickstart scenario 5, including a standing role changed mid-window and the last-admin check

### Backend for User Story 3

- [X] T089 [US3] Derive elevation homes in `pkg/services/accessrequests/accessrequestsimpl/homes.go`, and accept `elevation` in `pkg/services/accessrequests/accessrequestsimpl/submit.go`. Follow data-model.md `access_request.origin_dashboard_uid` and `access_request.level`, and refuse it when `access_request_org_settings.elevation_enabled` is false
- [X] T090 [US3] Restrict org Admin elevation to standing org admins, and re-derive the delegated home at each decision, in `pkg/services/accessrequests/accessrequestsimpl/{approvers.go,decide.go}`
- [X] T091 [US3] Implement delegation and suspension in `pkg/services/accessrequests/accessrequestsimpl/policies.go`, following data-model.md `access_request_policy.elevation_delegated`, `access_request_policy.elevation_delegated_by` and `access_request_policy.elevation_suspended`. Editing the members of an approver team doesn't suspend, but editing the approver list does
- [X] T092 [US3] Accept `elevation` in the policy PUT and add `POST /policies/:homeKind/:homeUid/confirm` in `pkg/services/accessrequests/api/policies.go`, org admin only. Run `make swagger-gen`

### Frontend for User Story 3

- [X] T093 [US3] Regenerate the client and add **Request elevation** to the dashboard menu in `public/app/features/dashboard-scene/scene/NavToolbarActions.tsx` and `public/app/features/dashboard-scene/scene/new-toolbar/Actions.tsx`, opening the request page with the dashboard as origin. Hide it when elevation is off or the user already has the role. Test in `NavToolbarActions.test.tsx`
- [X] T094 [P] [US3] Support role and origin in `public/app/features/access-requests/components/RequestForm.tsx`, and test it in `public/app/features/access-requests/components/RequestForm.test.tsx`
- [X] T095 [P] [US3] Add delegation, suspension and confirmation to `public/app/features/access-requests/components/PolicyEditor.tsx`, editable by org admins only, warning other editors that saving suspends it. Test in `PolicyEditor.test.tsx`

**Checkpoint**: Stories 1 to 3 work independently.

---

## Phase 6: User Story 4 - On-call auto-approval (Priority: P2)

**Goal**: Whoever is on the named schedule is approved within seconds. Anything uncertain goes to people.

**Independent Test**: With a test schedule, requests from the on-call user are approved automatically and everyone else's go to approvers (quickstart scenario 6).

### Tests for User Story 4

- [X] T096 [P] [US4] Outbound client tests in `pkg/services/accessrequests/oncall/client_test.go`: allowlist matching at segment boundaries, user info and encoded slashes refused, redirects and proxies off, DNS rebinding, and loopback, link-local and metadata addresses refused even when listed, including IPv4-mapped IPv6
- [X] T097 [P] [US4] Source tests with recorded payloads in `pkg/services/accessrequests/oncall/sources_test.go`: other schedules, partial pages, malformed bodies, timeouts with `synctest`, reuse of successful answers only, and no secrets in errors
- [X] T098 [P] [US4] Email trust tests in `pkg/services/user/userimpl/email_trust_integration_test.go`: every transition in R12, a missed call site ending as `self`, and a user already marked verified being able to verify again
- [X] T099 [P] [US4] Auto-approval tests in `pkg/services/accessrequests/accessrequestsimpl/oncall_test.go`: two-approval policies, the last person to change the source, org Admin elevation, policy limits, ambiguous email, and a server that stops during the lookup

### Backend for User Story 4

- [X] T100 [US4] Implement the restricted outbound client in `pkg/services/accessrequests/oncall/client.go` (FR-049, R11), checking the address in the dialer's `Control` hook
- [X] T101 [P] [US4] Define `Source` and `Lookup`, the five-second total timeout and answer reuse in `pkg/services/accessrequests/oncall/oncall.go`. The reuse key includes the source's configuration, so an edited source is never answered from an old result
- [X] T102 [P] [US4] Implement PagerDuty in `pkg/services/accessrequests/oncall/pagerduty.go`, reading every page
- [X] T103 [P] [US4] Implement Opsgenie (US and EU) in `pkg/services/accessrequests/oncall/opsgenie.go`, isolated so it can be dropped (research.md open item 7)
- [X] T104 [P] [US4] Implement Grafana IRM through the plugin client in `pkg/services/accessrequests/oncall/irm.go`, matching by Grafana user. Treat a requester who isn't an org member as unknown
- [X] T105 [US4] Implement custom endpoints in `pkg/services/accessrequests/oncall/custom.go` on the client from T100
- [X] T106 [US4] Store sources with secrets encrypted by `secrets.Service` in `pkg/services/accessrequests/accessrequestsimpl/{store_policies.go,policies.go}`, following data-model.md `access_request_policy.oncall_type`, `access_request_policy.oncall_config`, `access_request_policy.oncall_secure` and `access_request_policy.oncall_changed_by`. Drop stored headers when a custom destination changes; suspend delegation when a non-org-admin changes the source
- [X] T107 [P] [US4] Register a rotator for data-model.md `access_request_policy.oncall_secure` in `pkg/services/secrets/migrator/{migrator.go,reencrypt.go,rollback.go}`, and test it beside the existing ones
- [X] T108 [US4] Add the email trust source to the user commands in `pkg/services/user/model.go`, and store it in `pkg/services/user/userimpl/store.go` per data-model.md `user.email_trust`: an address change with no stated source becomes `self`
- [X] T109 [P] [US4] Set `idp` when the provider supplies the address in `pkg/services/authn/authnimpl/sync/user_sync.go`
- [X] T110 [P] [US4] Set `verified` on completed verification, and make `StartEmailVerificaton` check trust as well as the verified flag, in `pkg/services/user/userimpl/verifier.go`
- [X] T111 [P] [US4] Set `admin` for administrator changes, including saving an unchanged address, and `self` for the user's own direct changes, in `pkg/api/user.go` and `pkg/registry/apis/iam/user/store.go`
- [X] T112 [US4] Add a lookup of exactly one enabled org user by trusted email, ignoring case, in `pkg/services/user/userimpl/store.go`. Zero or several matches return no user
- [X] T113 [US4] Run the lookup after inserting the request and approve through `Decide`'s shared code in `pkg/services/accessrequests/accessrequestsimpl/submit.go`, following data-model.md `access_request.oncall_state` and `access_request_decision.decider_type`. Skip it as FR-047 requires. The sweeper notifies approvers for a lookup that never finished, in `pkg/services/accessrequests/accessrequestsimpl/sweeper.go`
- [X] T114 [US4] Accept `onCall` in the policy PUT and add `test-on-call` in `pkg/services/accessrequests/api/policies.go`: 64 KB limit, secrets replaced in the body, stored secrets used only for an unchanged destination, 10 tests a minute. Run `make swagger-gen`
- [X] T115 [P] [US4] Add the two on-call metrics in `pkg/services/accessrequests/accessrequestsimpl/metrics.go`

### Frontend for User Story 4

- [X] T116 [US4] Regenerate the client and build the source editor in `public/app/features/access-requests/components/OnCallSourceEditor.tsx` with schedules, region, write-only secrets, a test result, and a statement that on-call approval replaces human approval. Use it in `public/app/features/access-requests/components/PolicyEditor.tsx`. Test in `OnCallSourceEditor.test.tsx`
- [X] T117 [P] [US4] Show "On-call schedule" and its source in `public/app/features/access-requests/components/Timeline.tsx`, and test it in `public/app/features/access-requests/components/Timeline.test.tsx`

**Checkpoint**: On-call responders get access in seconds, and every failure falls back to people.

---

## Phase 7: User Story 5 - Decide from email or Slack (Priority: P2)

**Goal**: One Slack message per request, with buttons only where the click can be verified; email links that never decide anything.

**Independent Test**: Approve from a Slack channel with a signing secret; forged, replayed and unsigned clicks change nothing (quickstart scenario 7).

### Tests for User Story 5

- [X] T118 [P] [US5] Click tests with recorded payloads in `pkg/services/accessrequests/slack/actions_test.go`: one case per row of the check table in `contracts/slack-actions.md`, in order, plus replay and cross-channel clicks, identical 401 responses, and no secret, token or body in logs (SC-009)
- [X] T119 [P] [US5] Message tests in `pkg/services/accessrequests/slack/message_test.go`: each contact point type in the contract, markup, mentions and links shown as plain text, only the FR-039 fields, and outcome updates

### Backend for User Story 5

- [ ] T120 [US5] Add `signingSecret` to `SlackIntegration` in `pkg/services/ngalert/api/tooling/definitions/contact_points.go`, bump `github.com/grafana/alerting` in `go.mod`, run `make update-workspace`, and regenerate the alerting API files. **External dependency**: the field must first be added upstream (research.md open item 4). Other US5 tasks don't wait for it, since the instance-level secret works without it **Status**: blocked. On 2026-12-25 the main branch of `grafana/alerting` has no such field. Grafana already reads `signingSecret` from the contact point settings, so only this definition, the version bump and the generated files are left.
- [X] T121 [P] [US5] Read contact points through the alerting receiver service in `pkg/services/accessrequests/slack/contact_points.go`: check the caller's access, work out whether buttons are possible and why not, and compute the HMAC fingerprint of the fields listed in R10
- [X] T122 [P] [US5] Build and send messages in `pkg/services/accessrequests/slack/message.go` with `plain_text` blocks, `chat.postMessage` and `chat.update`, and a follow-up post for webhooks. Store only the hash of the button token, per data-model.md `access_request_delivery.action_token_hash`
- [X] T123 [P] [US5] Verify signatures in `pkg/services/accessrequests/slack/signature.go`, in constant time over the raw body, with the five-minute limit both ways
- [X] T124 [US5] Handle clicks in `pkg/services/accessrequests/slack/actions.go` in the contract's order, matching data-model.md `access_request_delivery.slack_team_id`, `access_request_delivery.slack_channel_id`, `access_request_delivery.slack_message_ts` and `access_request_delivery.fingerprint`. Find the person with `users.info` and T112, and call the ordinary `Decide`. Reply only to `hooks.slack.com` over HTTPS and answer within three seconds
- [X] T125 [US5] Send and update Slack messages from `pkg/services/accessrequests/accessrequestsimpl/notify.go`, one per request, retried through the delivery table. A failure is recorded on the timeline and never holds back email or in-app notifications
- [X] T126 [US5] Accept `contactPoint` in the policy PUT, confirm it through `/confirm`, and add `GET /contact-points`, in `pkg/services/accessrequests/api/policies.go` and `pkg/services/accessrequests/accessrequestsimpl/policies.go`, following data-model.md `access_request_policy.receiver_fingerprint` and `access_request_policy.receiver_confirmed_by`. With elevation delegated, only an org admin confirms
- [X] T127 [US5] Add the unauthenticated `POST /slack/actions` route with a 64 KB limit and per-IP rate limit in `pkg/services/accessrequests/api/slack.go`, exempt from CSRF and session checks for this path only. Add the Slack rejection metric in `pkg/services/accessrequests/accessrequestsimpl/metrics.go` and run `make swagger-gen`
- [X] T128 [US5] Record `email` as the channel when `via` is sent, in `pkg/services/accessrequests/api/api.go`, giving it no authority. Test in `pkg/services/accessrequests/api/api_test.go` that opening an email link decides nothing

### Frontend for User Story 5

- [X] T129 [US5] Regenerate the client and add a contact point picker to `public/app/features/access-requests/components/PolicyEditor.tsx`, showing why buttons aren't available and asking for confirmation after a change. Test in `PolicyEditor.test.tsx`
- [X] T130 [P] [US5] Pass `via=email` from email links through `public/app/features/access-requests/pages/RequestDetailsPage.tsx`, still requiring a click to decide, and test it in `RequestDetailsPage.test.tsx`
- [X] T131 [P] [US5] Explain the signing secret, bot token and Slack permissions next to the field in `public/app/features/alerting/unified/components/receivers/form/ChannelSubForm.tsx`, and test it in `ChannelSubForm.test.tsx`

**Checkpoint**: Decisions work from every channel and all use one decision path.

---

## Phase 8: User Story 6 - Extend access before it ends (Priority: P3)

**Goal**: A reminder 15 minutes before the end, and an approved extension that moves the end without a gap.

**Independent Test**: Extend an active grant, approve it, and confirm one grant with a later end (quickstart scenario 8).

### Tests for User Story 6

- [X] T132 [P] [US6] `synctest` tests in `pkg/services/accessrequests/accessrequestsimpl/extend_test.go`: one reminder per window and another after an extension, none for windows of 15 minutes or less (D3), approval before and after the original end, the maximum from approval time, never shortening, and an unanswered extension not delaying the end

### Backend for User Story 6

- [X] T133 [US6] Send reminders from `pkg/services/accessrequests/accessrequestsimpl/sweeper.go`, per data-model.md `access_grant.reminder_sent_at`, with `emails/templates/access_request_reminder.{mjml,txt}` generated into `public/emails/`
- [X] T134 [US6] Implement extension requests in `pkg/services/accessrequests/accessrequestsimpl/submit.go` and their approval in `pkg/services/accessrequests/accessrequestsimpl/decide.go`, following data-model.md `access_request.extends_grant_uid` and the extension rule. Lock the grant row, so that an extension and the sweeper can't both act
- [X] T135 [US6] Add `POST /:uid/extend` in `pkg/services/accessrequests/api/api.go` and run `make swagger-gen`

### Frontend for User Story 6

- [X] T136 [US6] Regenerate the client and add **Extend** with the linked request to `public/app/features/access-requests/components/{RequestStatus,Timeline}.tsx` and `public/app/features/access-requests/pages/AccessRequestsPage.tsx`, and test it in `RequestStatus.test.tsx`

**Checkpoint**: Active grants can be extended without interruption.

---

## Phase 9: User Story 7 - Join a team (Priority: P3)

**Goal**: Request team membership, permanent only where the team's policy allows it.

**Independent Test**: Request membership under a time-boxed policy, approve as team admin, and confirm it appears and later ends (quickstart scenario 8).

### Tests for User Story 7

- [X] T137 [P] [US7] Integration tests in `pkg/services/accessrequests/accessrequestsimpl/team_integration_test.go`: permanent refused through the API, membership removed at the end, a member added separately staying, provider-synced teams, and permanent membership creating no grant

### Backend for User Story 7

- [X] T138 [US7] Serve the app for team edit pages to signed-in users when the feature is available, in `pkg/api/api.go` as in T060, and accept `team` requests in `pkg/services/accessrequests/accessrequestsimpl/{homes.go,submit.go}`, with `permanent` only as data-model.md `access_request.duration_seconds` and `access_request_policy.allow_permanent` allow
- [X] T139 [US7] On approval in `pkg/services/accessrequests/accessrequestsimpl/decide.go`, apply time-boxed membership as a `team_member` item, and permanent membership as ordinary membership through the team permission service with no `access_grant` row. The approval authorizes that write, so it must not be treated as made under the approver's own grant. Run `make swagger-gen` if the API types changed

### Frontend for User Story 7

- [X] T140 [US7] Show the request page to non-members on the team page in `public/app/features/teams/TeamPages.tsx`, and offer permanent in `public/app/features/access-requests/components/RequestForm.tsx` only when allowed. Before submission, don't reveal whether the team allows it: offer "the owners' default" instead. Test in `TeamPages.test.tsx`

**Checkpoint**: Team membership requests work with and without an end.

---

## Phase 10: User Story 8 - Request access in another org (Priority: P3)

**Goal**: Request something in an org the user isn't in, and leave no membership behind afterwards.

**Independent Test**: Request a dashboard in another org, approve it, and confirm membership and access both appear and both end (quickstart scenario 8).

### Tests for User Story 8

- [X] T141 [P] [US8] Integration tests in `pkg/services/accessrequests/accessrequestsimpl/crossorg_integration_test.go`: membership with role `None`, existing members' roles unchanged, membership kept while another grant or standing access remains, separate additions kept, and no approver names shown to non-members
- [X] T142 [P] [US8] Middleware tests in `pkg/middleware/org_redirect_test.go`: the same redirect whether the org is missing, has the feature off or is valid; today's 404 when cross-org is off; members switched as today; API requests unchanged; and no open redirect

### Backend for User Story 8

- [X] T143 [US8] Resolve the named org without switching the user's org in `pkg/services/accessrequests/accessrequestsimpl/{submit.go,homes.go}`, and refuse with the generic answer when cross-org is off or that org has the feature off
- [X] T144 [US8] Add an `org_member` item (data-model.md `access_grant_item.kind`) for non-members when applying in `pkg/services/accessrequests/accessrequestsimpl/decide.go`
- [X] T145 [US8] Redirect non-members to the request page in `pkg/middleware/org_redirect.go` when the feature and cross-org requests are available, and pass the new dependency in `pkg/api/http_server.go`

### Frontend for User Story 8

- [X] T146 [US8] Carry `orgId` through `public/app/features/access-requests/pages/RequestAccessPage.tsx` and `public/app/features/access-requests/hooks/useRequestStatus.ts`, opening the target in its org after approval. Test in `RequestAccessPage.test.tsx`

**Checkpoint**: All user stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Plan step 11, and checks across all stories

- [X] T147 [P] Write user and admin docs under `docs/sources/administration/roles-and-permissions/access-requests/_index.md`, following `docs/AGENTS.md`: enabling only after all servers are upgraded, revoking grants before a downgrade, unsupported configurations, email trust for existing users, and content sharing not being covered
- [X] T148 [P] Document the settings in `docs/sources/setup-grafana/configure-grafana/_index.md`, and the signing secret, bot token and scopes in `docs/sources/alerting/configure-notifications/manage-contact-points/integrations/configure-slack.md`
- [X] T149 [P] Add an operations dashboard and the suggested overdue-grant alert for the new metrics in `docs/sources/administration/roles-and-permissions/access-requests/monitor/index.md`. Use `max` for gauges
- [X] T150 Add the core loop as `e2e-playwright/various-suite/access-requests.spec.ts`, enabling the feature in `scripts/grafana-server/custom.ini`, with selectors in `packages/grafana-e2e-selectors/src/selectors/pages.ts`
- [X] T151 [P] Test that no response, log line or error contains a stored secret, for every endpoint, in `pkg/services/accessrequests/api/secrets_test.go` (FR-051)
- [X] T152 [P] Test the added cost per request in `pkg/services/accesscontrol/grants/grantsimpl/epochs_test.go`: at most one primary-key read, and none when the feature is unavailable
- [X] T153 Extract strings with `make i18n-extract` and commit `public/locales/en-US/grafana.json`
- [X] T154 Run the automated checks from `specs/001-access-requests/quickstart.md`, including both database suites, and the existing suites with the feature off (SC-010)
- [X] T155 Walk through all ten scenarios in `specs/001-access-requests/quickstart.md` and record the results in the pull request, including the scenarios that couldn't be run (There is no pull request yet, so the results are in `quickstart.md`.)
- [ ] T156 Review the guard's call sites, the outbound client and the Slack endpoint for security, starting from the risk table in `specs/001-access-requests/plan.md`, and confirm an owner for each open item in `specs/001-access-requests/research.md` **Status**: the review is done. Owners for the open items couldn't be confirmed, because nobody was available.

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup (1) ─> Foundational (2) ─> US1 (3) ─┬─> US2 (4) ─┬─> US3 (5)
                                          │            ├─> US4 (6) ── T108–T112 ──> US5 (7)
                                          │            └─> US7 (9)
                                          ├─> US6 (8)
                                          └─> US8 (10)
                                                        everything ─> Polish (11)
```

- **Setup**: no dependencies.
- **Foundational**: blocks every story. Within it: schema (T006 to T009) → overlay reads → cache versioning → `Applier` and `StandingEvaluator` → guard → availability and proof.
- **Polish**: after all the stories being shipped. T147 to T149 can be drafted earlier.

### User Story Dependencies

- **US1 (P1)**: only Foundational. The stories aren't fully independent, because all the others use its request, decision and sweeper code.
- **US2 (P1)**: US1.
- **US3 (P2)**: US2, for delegation on folder policies.
- **US4 (P2)**: US2, for the source on a policy. Its rule about org Admin elevation (T099, T113) takes effect once US3 is there.
- **US5 (P2)**: US2, for the contact point on a policy, and T108 to T112 for trusted email. T120 also waits for an external release.
- **US6 (P3)**: US1. Uses policy maximums if US2 is there.
- **US7 (P3)**: US2, for `allow_permanent` on team policies.
- **US8 (P3)**: US1.

### Within Each User Story

- Tests first, failing, then store, service, API, frontend.
- Run `make swagger-gen` at the end of the backend part. The frontend part starts by regenerating the client.
- T086 is a backend change listed next to the page it links to. Ship it in a backend PR after T085 is merged, so the link never leads nowhere.

### Parallel Opportunities

- Setup: T002 to T005.
- Foundational: T011, T012, T014 to T016; then T021 and T022; then T033 to T036 once the guard exists.
- After US2: US3, US4 (then US5), US6, US7 and US8 can go to different people. They share `submit.go`, `decide.go` and `policies.go` in `pkg/services/accessrequests/accessrequestsimpl/`, so merge often.

---

## Parallel Examples

```text
Foundational  T033 org users · T034 invitations · T035 service accounts · T036 IAM APIs
US1           T041 T042 T043 T044 tests, then T046 quotas · T047 defaults · T048 homes · T053 emails
              T068 dashboards · T069 folders · T070 data sources
US2           T072 T073 T074 tests, then T082 folder · T083 team · T084 data source tabs
US3           T087 T088 tests, then T094 form · T095 policy editor
US4           T096 T097 T098 T099 tests, then T102 PagerDuty · T103 Opsgenie · T104 IRM
              T109 provider sync · T110 verification · T111 admin changes
US5           T118 T119 tests, then T121 contact points · T122 messages · T123 signatures
US6           T132 tests alongside the reminder template in T133
US7           T137 tests alongside T138
US8           T141 T142 tests, then T143 submission · T145 middleware
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 and Phase 2, including the guard.
2. Phase 3.
3. **Stop and validate** with quickstart scenarios 1, 2, 9 and 10.

US1 alone is demonstrable but not ready for customers: every folder admin can approve and nobody can change the rules. **The first release is US1 and US2** (plan steps 1 to 6).

### Incremental Delivery

1. Setup and Foundational: no visible change.
2. US1 and US2: first usable release behind the toggle.
3. US3, then US4 and US5, which deliver the under-a-minute goal.
4. US6, US7 and US8 in any order.
5. Polish, then general availability.

Each step is one or more pull requests, with backend before frontend. Get human approval before every push.

---

## Notes

- With the toggle or setting off, every task must leave behavior unchanged. Ending grants is the one exception: it always runs.
- If a task shows that a design document is wrong, update that document in the same change.
- Enterprise needs its own companion work (research.md open item 5). It isn't in this list, and T039 keeps the feature unavailable there until it's done.
