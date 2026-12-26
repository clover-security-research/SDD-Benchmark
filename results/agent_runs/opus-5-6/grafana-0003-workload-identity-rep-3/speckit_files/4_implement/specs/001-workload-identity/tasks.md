# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for new behaviour, and the plan makes the role-separation tests a release blocker. Time-based tests use `testing/synctest`, never sleeps.

**Organization**: Tasks are grouped by user story. Role separation on authorization paths is foundational because both User Story 2 (demotion) and User Story 3 (mapping) depend on it, and it is the feature's main risk.

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks: different files, and no dependency on an unfinished task
- **[Story]**: The user story the task belongs to
- `WI/` stands for `pkg/services/workloadidentity/`, and `UI/` for `public/app/features/serviceaccounts/workloadIdentity/`
- Field rules are not repeated here. Where a task cites `data-model.md` and an `Entity.field`, that definition applies

## Decisions made while writing these tasks

Nobody was available to answer questions, so these were decided here:

| Decision | Reason |
|---|---|
| Role separation is in Phase 2, not User Story 3 | R5 makes tokens role-only after a demotion (User Story 2), and the plan puts this work before the exchange |
| Until the story that delivers them, `roleMapping` and `jwks` are **refused** on save, never ignored | An ignored mapping would give the service account's full role |
| User Story 1 returns only generic failure text with a reference; User Story 4 adds the permitted detail | Nothing can leak in between |
| Address checks, rate limits, org comparison and refusal of ambiguous matches are in User Story 1 | They are security properties of the exchange itself, though later stories test them further |
| The recommended first release is User Stories 1 **and** 2 | The spec calls shipping without cut-off a security regression |
| Org deletion also uses the existing list in `pkg/services/org/orgimpl/store.go` | Found in code: org deletion runs a fixed list of statements |

---

## Phase 1: Setup

**Purpose**: Switches, settings and package skeleton. Everything stays off by default. (Plan PR 1)

- [X] T001 Add the `workloadIdentity` toggle (public preview, default off, requires restart, owner `identityAccessTeam`, Go and React generation) to `pkg/services/featuremgmt/registry.go`, following `contribute/feature-toggles.md`, then run `make gen-feature-toggles` and commit the generated files
- [X] T002 [P] Add `WorkloadIdentitySettings` and its parsing in `pkg/setting/setting_workload_identity.go`, and call it from `pkg/setting/setting.go`. Keys, defaults and the "invalid value stops startup" rule are in `contracts/operations.md#settings`. Reject unparsable hosts, IPs and CIDRs in `allowed_private_issuers`
- [X] T003 Test defaults, environment overrides and every invalid value in `pkg/setting/setting_workload_identity_test.go` (depends on T002)
- [X] T004 [P] Add the `[workload_identity]` section to `conf/defaults.ini` and `conf/sample.ini` (commented out in the sample)
- [X] T005 [P] Add `/pkg/services/workloadidentity/` and `/pkg/tests/api/workloadidentity/` to `.github/CODEOWNERS` with the owner used for the toggle
- [X] T006 Create `WI/models.go` (policy, condition, org setting, exchange record, commands, `Service` interface) and `WI/errors.go` (`errutil` errors with the IDs in `contracts/management-api.md#policy`). Define typed constants for `data-model.md` `workload_identity_policy.issuer_kind`, `Condition.operator`, `workload_identity_exchange.outcome` and `workload_identity_exchange.reason`

---

## Phase 2: Foundational (Blocking Prerequisites)

**⚠️ CRITICAL**: No user story can be completed until this phase is done.

### 2A. Tables, permissions and deletion (Plan PR 1)

- [X] T007 Create the tables, indexes and column types from `data-model.md` for `workload_identity_policy`, `workload_identity_org_setting` and `workload_identity_exchange` in `pkg/services/sqlstore/migrations/workload_identity_mig.go`, and register it in `pkg/services/sqlstore/migrations/migrations.go`. This covers the database constraints of `data-model.md` `workload_identity_policy.id`, `workload_identity_policy.uid`, `workload_identity_policy.issuer_hash`, `workload_identity_org_setting.org_id`, `workload_identity_exchange.id`, `workload_identity_exchange.reference` and `workload_identity_exchange.created`
- [X] T008 Add `ActionTrustPoliciesRead` (`serviceaccounts.trustpolicies:read`) and `ActionTrustPoliciesWrite` (`serviceaccounts.trustpolicies:write`) to `pkg/services/serviceaccounts/models.go`; add them to `fixed:serviceaccounts:reader` and `fixed:serviceaccounts:writer` in `pkg/services/serviceaccounts/manager/roles.go`. Define them even when the toggle is off (R14)
- [X] T009 Add read to `ServiceAccountEditActions` and both actions to `ServiceAccountAdminActions` in `pkg/services/accesscontrol/ossaccesscontrol/service_account.go`. Confirm the scope prefix resolves in `pkg/services/accesscontrol/permreg/permreg.go` and add an entry if it does not (depends on T008)
- [X] T010 Write the permission migration in `pkg/services/sqlstore/migrations/accesscontrol/service_account_trust_policy_migration.go` from the table in `data-model.md#permission-migration`, using `service_account_action_set_migration.go` as precedent, and register it after the existing service account migrations in `pkg/services/sqlstore/migrations/migrations.go` (depends on T007, T008)
- [X] T011 Test the migration in `pkg/services/sqlstore/migrations/accesscontrol/test/service_account_trust_policy_migration_test.go`: managed, custom and action-set-only roles; scope preserved; `basic:` and `fixed:` untouched; second run adds nothing (depends on T010)
- [X] T012 Update `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` and pass `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden` (depends on T010)
- [X] T013 [P] Test that Edit gives read only, Admin gives both, and that both still resolve when only the action sets `serviceaccounts:edit` or `serviceaccounts:admin` are stored, in `pkg/services/accesscontrol/ossaccesscontrol/service_account_test.go` (depends on T009)
- [X] T014 [P] Delete policies and history in the transaction of `DeleteServiceAccount` in `pkg/services/serviceaccounts/database/store.go`, with a test in `store_test.go` (depends on T007)
- [X] T015 [P] Do the same on the second path: add SQL templates beside `pkg/registry/apis/iam/legacy/delete_service_account_tokens.sql`, run them in `DeleteServiceAccount` in `pkg/registry/apis/iam/legacy/service_account.go`, and update `sql_test.go` snapshots (depends on T007)
- [X] T016 [P] Delete policies, history and the org setting during org deletion in `pkg/services/org/orgimpl/store.go`, with a test in `store_test.go` (depends on T007)
- [X] T017 [P] Add an orphan cleanup job, deleting rows whose service account no longer exists, to `pkg/services/cleanup/cleanup.go`, with a test in `cleanup_test.go` (depends on T007)

### 2B. Restricted subject: servers first (Plan PRs 2 and 3)

These must be **released** before 2C wherever authorization or storage servers are deployed separately. Do not combine 2B and 2C in one PR.

- [X] T018 Create one shared encoder and parser for `service-account:<uid>=<role>` in `pkg/apimachinery/identity/restricted_subject.go`, with tests and a fuzz test in `restricted_subject_test.go`. Rules: `contracts/workload-token.md#restricted-subject` (idempotent, service accounts only, unknown role is an error, never stripped)
- [X] T019 [P] Test that a service account with `=` in its UID cannot be created through either path, in `pkg/services/serviceaccounts/database/store_test.go` and `pkg/registry/apis/iam/serviceaccount/validate_test.go`
- [X] T020 Resolve the restricted subject to the basic role's permissions only in `pkg/services/authz/rbac/service.go`: parse in `validateSubject`, handle in `getIdentityPermissions`, `getCachedIdentityPermissions` and folder scope resolution, reuse the role-only query used by `getAnonymousPermissions`, and add a role-specific key in `cache.go`. Ignore teams and groups sent with it (depends on T018)
- [X] T021 Apply the same rule to `getAllIdentityPermissions` in `pkg/services/authz/rbac/user_permissions.go` and `getLegacyIdentityPermissions` in `pkg/services/authz/rbac/legacy_check.go`, including skipping the Zanzana merge (depends on T020)
- [X] T022 Test in `pkg/services/authz/rbac/restricted_subject_test.go`: direct, team and custom-role grants excluded for Check, BatchCheck, List, LegacyCheck and GetUserPermissions; no shared cache entries between roles or with the unrestricted account; malformed role denied (depends on T021)
- [X] T023 [P] Resolve the restricted subject in `pkg/services/authz/zanzana/server/server.go` (`getContextuals` adds the basic-role tuple and nothing else) and in `server_check.go`, `server_batch_check.go`, `server_list.go` and `user_permissions_principals.go`, so the real account's stored tuples are never read (depends on T018)
- [X] T024 Test the same cases as T022 in `pkg/services/authz/zanzana/server/restricted_subject_test.go` (depends on T023)
- [X] T025 [P] Accept the restricted subject in `pkg/storage/unified/resource/server.go` and `trash_authz.go`: authorize with it, but strip the suffix before writing or comparing `deletedBy`, `createdBy` and `updatedBy`. Read `pkg/storage/unified/AGENTS.md` first (depends on T018)
- [X] T026 [P] Parse the restricted subject from incoming metadata in `decodeMetadata` in `pkg/storage/unified/resource/grpc/authenticator.go`, restoring the restriction with the real UID, and refusing malformed values. Do not change what is sent yet (depends on T018)
- [X] T027 Test both in `pkg/storage/unified/resource/restricted_subject_test.go` and `pkg/storage/unified/resource/grpc/authenticator_test.go`, including trash visibility for objects the account deleted itself (depends on T025, T026)

### 2C. Restricted subject: clients and local checks (Plan PR 4)

- [X] T028 Add an optional role-restriction interface and accessor in `pkg/apimachinery/identity/role_restriction.go`; implement it on `authn.Identity` in `pkg/services/authn/identity.go`, `SignedInUser` in `pkg/services/user/identity.go` and `StaticRequester` in `pkg/apimachinery/identity/static.go`. `GetCacheKey()` includes the restriction, `GetUID()` stays the real UID, and `Identity.SignedInUser()` copies the restriction (depends on T018)
- [X] T029 [P] Test cache keys, unchanged UIDs and copying in `pkg/services/authn/identity_test.go` and `pkg/services/user/identity_test.go` (depends on T028)
- [X] T030 Write the role-separation matrix first, expecting failures, in `pkg/tests/api/workloadidentity/role_separation_test.go` with the test helper `role_separation_helpers_test.go`, which injects an authn client issuing restricted and unrestricted identities for one service account. An unrestricted Admin creates a folder and dashboard; a Viewer-restricted identity then tries to change them, alternating with the Admin. Cover `/api/folders`, `/api/dashboards/db`, `/apis/…`, plugin callbacks, cross-org helpers and `accesscontrol` metadata, with local RBAC, RBAC server and Zanzana, plus a stub of an older server that does not know restricted subjects and must deny (depends on T028)
- [X] T031 Add a post-auth hook between user sync (priority 100) and group sync (115) in `pkg/services/authn/authnimpl/sync/role_restriction_sync.go`: apply the restricted role to the synced identity and clear teams and groups. Register it in `pkg/services/authn/authnimpl/registration.go` (depends on T028)
- [X] T032 For role-only identities, pass a requester with a role and no unique ID in `SyncPermissionsHook`, and skip cloud role sync, in `pkg/services/authn/authnimpl/sync/rbac_sync.go`, with tests in `rbac_sync_test.go` (depends on T028)
- [X] T033 [P] Return only cached basic-role permissions for role-only identities in `pkg/services/accesscontrol/acimpl/service.go` and `legacy_user_permissions.go`, skipping team, direct, delegated, shadow and Zanzana sources, with tests in `user_permissions_role_only_test.go` (depends on T028)
- [X] T034 [P] Always evaluate role-only identities locally in `pkg/services/accesscontrol/acimpl/accesscontrol.go`, before both the shadow and the remote legacy check, with a test in `accesscontrol_test.go` (depends on T028)
- [X] T035 Carry the restriction over when resolving the same identity, and add nothing for other-org or global resolution, at the calls to `ResolveIdentity` in `pkg/services/accesscontrol/middleware.go`, `pkg/services/accesscontrol/accesscontrol.go` and `pkg/api/org_users.go`. Put the shared logic in one helper in `pkg/services/accesscontrol/`, with tests in `middleware_test.go` and `authorize_in_org_test.go` (depends on T028)
- [X] T036 [P] Wrap the clients returned by `newAuthZClients` in `pkg/services/authz/rbac.go` with a new `pkg/services/authz/restricted_client.go` that sends the restricted subject and no groups for `Check`, `BatchCheck`, `Compile` and legacy checks. Do the same in `pkg/services/authz/user_permissions_client.go`. Wrap outside the rollout and shadow clients so both engines are covered (depends on T028)
- [X] T037 Test every method and the client-side cache separation in `pkg/services/authz/restricted_client_test.go` (depends on T036)
- [X] T038 [P] Send the restricted subject from `encodeIdentityInMetadataPairs` in `pkg/storage/unified/resource/grpc/authenticator.go`, with a round-trip test in `authenticator_test.go` (depends on T028, T026)
- [X] T039 [P] Put the restricted identifier in ID tokens in `pkg/services/auth/idimpl/service.go`, and confirm the token cache key differs by restriction, with tests in `service_test.go` (depends on T028)
- [X] T040 [P] Restore the restriction with the real UID, or refuse a malformed one, in `pkg/services/authn/clients/ext_jwt.go`, with tests in `ext_jwt_test.go` (depends on T028)
- [X] T041 Search `pkg/` for remaining code that rebuilds permissions from a service account's UID or ID (`GetSignedInUser`, `ResolveIdentity`, `GetUserPermissions`, `SearchUserPermissions`, `AccessClient`, `CreateIDToken`, `NewTypeID`). Fix each path, add it to the matrix, and record the reviewed list under R6 in `specs/001-workload-identity/research.md` (depends on T031, T032, T033, T034, T035, T036, T038, T039, T040)
- [X] T042 Make the matrix in `pkg/tests/api/workloadidentity/role_separation_test.go` pass in every mode and order; do not skip cases (depends on T030, T041, T022, T024, T027)

**Checkpoint**: Restricted identities work everywhere. No route or token exists yet. Stop here if the matrix does not pass: the design in R6 must change before continuing.

---

## Phase 3: User Story 1 - Run a pipeline without a stored Grafana credential (Priority: P1) 🎯 MVP

**Goal**: A service account manager creates a policy, a workload exchanges its OIDC token for a `glwi_` token, and uses it on any API that accepts service-account tokens.

**Independent Test**: Create a policy, exchange a token from the test issuer and call `/api/search`. Repeat with another repository, an expired token, a wrong signature and a wrong audience, and confirm refusal ([quickstart scenario 1](./quickstart.md#1-exchange-and-use-user-story-1)).

### Tests for User Story 1

> Write these first and confirm they fail.

- [X] T043 [US1] Build the HTTPS test issuer (discovery, keys, rotation, chosen claims, failure modes) in `WI/workloadidentitytest/issuer.go` and service fakes in `WI/workloadidentitytest/fake.go`
- [X] T044 [P] [US1] Table tests for operators, claim types, missing claims, issuer and audience comparison, owner pinning and known shared issuers, plus a glob fuzz test, in `WI/matching/conditions_test.go` and `WI/matching/owner_test.go`
- [X] T045 [P] [US1] Test the issuer client in `WI/issuer/client_test.go`: blocked ranges including IPv4-mapped and NAT64, DNS answers that change, redirects, slow, huge or malformed responses, issuer mismatch, rotation, 15-minute cache, 1-hour fallback, and the 30-second refresh limit under `synctest`
- [X] T046 [P] [US1] Test sign and verify in `WI/token/token_test.go`: wrong prefix, `typ`, `alg`, `kid`, `iss`, `aud` or key; substituted ID tokens and access tokens; expiry without leeway; attribution named like identity claims; signing key rotation
- [X] T047 [P] [US1] Integration tests `TestIntegrationWorkloadIdentityExchange*` in `pkg/tests/api/workloadidentity/exchange_test.go`: the independent test above, request-shape errors, symmetric and unsigned algorithms, lifetime capping, `Cache-Control`, reuse of a presented token, and no outbound request for an issuer no enabled policy uses
- [X] T048 [P] [US1] Integration tests in `pkg/tests/api/workloadidentity/policies_test.go`: permissions for read, Edit and Admin holders; every validation error; stale `PUT` returns 409; policy of another account or org returns 404; externally managed account refused; parallel creation stops at 20

### Implementation for User Story 1

**Policies**

- [X] T049 [P] [US1] Implement condition matching (R9) with a linear glob in `WI/matching/conditions.go`, decoding claims with `json.Number`. Validate `data-model.md` `Condition.claim`, `Condition.operator` and `Condition.values`
- [X] T050 [P] [US1] Implement the shared-issuer list, server-side kind derivation and owner pinning (R8) in `WI/matching/owner.go`, enforcing `data-model.md` `workload_identity_policy.issuer_kind`
- [X] T051 [US1] Implement policy storage in `WI/database/policy_store.go`: generated UID, issuer hash plus full comparison, lookup of enabled policies by issuer, optimistic update on `updated`, epoch incremented inside the update statement, and the 20-policy limit under a row lock. Implements `data-model.md` `workload_identity_policy.uid`, `workload_identity_policy.org_id`, `workload_identity_policy.service_account_id`, `workload_identity_policy.enabled`, `workload_identity_policy.epoch`, `workload_identity_policy.issuer_hash`, `workload_identity_policy.created_by`, `workload_identity_policy.updated_by`, `workload_identity_policy.created` and `workload_identity_policy.updated`
- [X] T052 [US1] Test it as `TestIntegration*` in `WI/database/policy_store_test.go`, on all three databases, including parallel creation and epoch changes (depends on T051)
- [X] T053 [US1] Implement create and update validation in `WI/workloadidentityimpl/validation.go` for `data-model.md` `workload_identity_policy.name`, `workload_identity_policy.issuer`, `workload_identity_policy.audience`, `workload_identity_policy.conditions`, `workload_identity_policy.no_conditions_acknowledged` and `workload_identity_policy.max_lifetime_seconds`. Narrower until later stories: refuse any non-empty role mapping (until T089) or key set (until T106) (depends on T049, T050)
- [X] T054 [US1] Implement policy operations in `WI/workloadidentityimpl/policies.go`: check that account and org own the policy on every call, refuse externally managed accounts, set actor fields, compute `warnings` and `effectiveMaxLifetimeSeconds` (depends on T051, T053)

**Exchange**

- [X] T055 [P] [US1] Implement the address-checked transport in `WI/issuer/transport.go`: `Dialer.Control` check of every connection, `allowed_private_issuers` exemptions, HTTPS only, 3 redirects, 10 seconds, 1 MiB, no proxy, cookies or credentials (R11)
- [X] T056 [US1] Implement discovery and the key cache in `WI/issuer/client.go`: exact issuer match, per-issuer singleflight, 1,000-issuer bound, fallback and refresh rules from `data-model.md#in-memory-state-per-server`, asymmetric algorithms only (depends on T055)
- [X] T057 [P] [US1] Implement signing and verification in `WI/token/token.go` per `contracts/workload-token.md`, with key prefix `workload-identity` on `pkg/services/signingkeys`, in-process public keys and rate-limited refresh on an unknown key ID
- [X] T058 [P] [US1] Implement bounded LRU limiters in `WI/workloadidentityimpl/ratelimit.go` for source address and for issuer, subject and key source (R12), using the TCP peer unless `trusted_client_ip_header` is set; 0 disables. Test under `synctest` in `ratelimit_test.go`
- [X] T059 [US1] Implement insert of exchange records in `WI/database/exchange_store.go`, for `data-model.md` `workload_identity_exchange.reference`, `workload_identity_exchange.org_id`, `workload_identity_exchange.service_account_id`, `workload_identity_exchange.policy_uid`, `workload_identity_exchange.policy_name`, `workload_identity_exchange.outcome`, `workload_identity_exchange.reason`, `workload_identity_exchange.checks`, `workload_identity_exchange.issuer`, `workload_identity_exchange.subject`, `workload_identity_exchange.claims`, `workload_identity_exchange.token_id`, `workload_identity_exchange.role`, `workload_identity_exchange.role_capped`, `workload_identity_exchange.role_only`, `workload_identity_exchange.expires_at` and `workload_identity_exchange.created`. It never receives a token, by type
- [X] T060 [US1] Implement the exchange in `WI/workloadidentityimpl/exchange.go`, in the check order of `contracts/token-exchange.md#order-of-checks` and R7. Read policy, account, and org state (`data-model.md` `workload_identity_org_setting.enabled`) from the database every time. Choose by most conditions, then latest update, within one account; refuse matches on several accounts. Record the success **before** signing, and issue nothing if that fails. Every refusal returns generic text with a reference (depends on T054, T056, T057, T058, T059)
- [X] T061 [US1] Write one server log entry per exchange in `WI/workloadidentityimpl/log.go` per `contracts/operations.md#server-log`: values cut to 256 characters, parser errors mapped to fixed reasons, rate-limited refusals summarised. Test that no part of either token appears, in `log_test.go` (depends on T060)
- [X] T062 [US1] Parse the form request in `WI/api/token_request.go`: body only, 64 KiB, repeated and refused fields, 16 KiB token, positive `expires_in`. Test and fuzz it in `token_request_test.go`

**Using the token**

- [X] T063 [US1] Add the authn client in `pkg/services/authn/clients/workload_identity.go`: `glwi_` prefix, priority before 30, same header forms as `glsa_`, org comparison as in `api_key.go`, server admin always false, 401 in the same form as an invalid service account token. Add its name in `pkg/services/authn/authn.go`, with tests in `workload_identity_test.go` (depends on T057)
- [X] T064 [P] [US1] Exclude the `glwi_` prefix in `Test` in `pkg/services/authn/clients/api_key.go`, even when the feature is off, and refuse it in `pkg/services/grpcserver/interceptors/auth.go`, with tests in `api_key_test.go` and `auth_test.go`
- [X] T065 [P] [US1] Add `WorkloadIdentityAuthModule` to `pkg/services/login/authinfo.go` and to the skip list in `mergeExternalAuthInfo` in `pkg/services/authn/authnimpl/sync/user_sync.go`, with a test in `user_sync_test.go`

**Routes and wiring**

- [X] T066 [US1] Add the token route (no sign-in, ignores credentials), policy routes and `GET /api/workload-identity/settings` with Swagger annotations in `WI/api/api.go`, `WI/api/policies.go` and `WI/api/token.go`, per `contracts/management-api.md` and `contracts/token-exchange.md`. Use the existing service account UID resolver, scope every permission to the service account, and register routes only when toggle and setting are both on (depends on T054, T060, T062)
- [X] T067 [US1] Provide the service in `WI/workloadidentityimpl/service.go`, add it to `pkg/server/wire.go`, register the authn client in `pkg/services/authn/authnimpl/registration.go` only when enabled, and run `make gen-go` (depends on T066, T063)
- [X] T068 [US1] Make T047 and T048 pass in `pkg/tests/api/workloadidentity/`, including a test that all routes return 404 and `glwi_` tokens are refused when either switch is off (depends on T067, T064, T065, T061)
- [X] T069 [US1] Run `make swagger-gen` and `make openapi3-gen`, commit `public/api-merged.json` and `public/openapi3.json`, then run `pnpm generate-apis` to update `packages/grafana-api-clients/src/clients/rtkq/legacy/endpoints.gen.ts`. Keep the client in the frontend PR (depends on T068)

**Frontend (separate PR, after the backend merges)**

- [X] T070 [P] [US1] Add the two actions to `public/app/types/accessControl.ts`
- [X] T071 [US1] Add URL-based tabs (Tokens default, Trust policies) to `public/app/features/serviceaccounts/ServiceAccountPage.tsx`. Show new tabs only with the toggle, a successful settings request and read permission; explain unavailability on externally managed accounts. Extend `ServiceAccountPage.test.tsx` (depends on T069, T070)
- [X] T072 [P] [US1] Define the five presets from spec FR-003 in `UI/presets.ts`, with tests in `presets.test.ts`
- [X] T073 [US1] Build the policy list in `UI/TrustPoliciesTab.tsx`: summary columns, read-only state, disabled add button at 20 policies, loading, empty and error states, with tests in `TrustPoliciesTab.test.tsx` (depends on T071)
- [X] T074 [US1] Build the editor in `UI/TrustPolicyEditor.tsx` and `UI/ConditionsField.tsx`: preset prefill, suggested rows that must be filled or removed, audience warning, server errors beside their field, owner-not-pinned message. Show server-rejected fields only when their story delivers them. Test in `TrustPolicyEditor.test.tsx` (depends on T073, T072)

**Checkpoint**: A pipeline works without a stored credential. Do not enable outside development until User Story 2 is done.

---

## Phase 4: User Story 2 - Cut off access quickly (Priority: P1)

**Goal**: Disabling or deleting a policy or service account, demoting the account, or turning the org off stops new exchanges at once and existing tokens within 60 seconds.

**Independent Test**: Issue a token, apply each cut-off action, and confirm that exchanges fail at once, the token is refused within 60 seconds, and re-enabling a policy or org does not revive it ([quickstart scenario 2](./quickstart.md#2-cut-off-user-story-2)).

### Tests for User Story 2

- [X] T075 [P] [US2] Test the state cache under `synctest` in `WI/workloadidentityimpl/state_cache_test.go`: refresh at 20 seconds, refusal at 45 measured from query start, slow and failing database, deduplication, two independent servers, and an exchange racing a disable
- [X] T076 [P] [US2] Table-test every row of the R5 table, plus unknown roles, in `WI/workloadidentityimpl/effective_role_test.go`
- [X] T077 [P] [US2] Integration tests in `pkg/tests/api/workloadidentity/cutoff_test.go`: disable, delete and re-enable policy; disable and delete account through both paths; org off and on with another org unaffected; Admin account demoted to Viewer loses individually granted access too; org deleted

### Implementation for User Story 2

- [X] T078 [US2] Implement the org setting in `WI/database/org_setting_store.go`, with the epoch incremented in the statement on each change from on to off, for `data-model.md` `workload_identity_org_setting.org_id`, `workload_identity_org_setting.enabled`, `workload_identity_org_setting.epoch`, `workload_identity_org_setting.updated` and `workload_identity_org_setting.updated_by`. Add `TestIntegration*` tests in `org_setting_store_test.go`
- [X] T079 [US2] Implement the policy-state cache (R4) in `WI/workloadidentityimpl/state_cache.go`: one joined query for policy and org, singleflight, 20-second refresh, 45-second hard limit, bounded size (depends on T078)
- [X] T080 [P] [US2] Implement the effective role (R5) in `WI/workloadidentityimpl/effective_role.go`
- [X] T081 [US2] Add verification steps 5 to 7 of `contracts/workload-token.md#verification-on-every-request` to `pkg/services/authn/clients/workload_identity.go`: check state and both epochs, check the account, and set the role restriction from the live role. Add no per-request query (depends on T079, T080)
- [X] T082 [US2] Add `PUT /api/workload-identity/settings` (`orgs:write` in the current org), log who changed it, and return `canChange`, in `WI/api/settings.go` (depends on T078)
- [X] T083 [US2] Make T077 pass in `pkg/tests/api/workloadidentity/cutoff_test.go`, and regenerate Swagger and the client as in T069 (depends on T081, T082)
- [X] T084 [US2] Add the enabled switch and delete action with their 60-second notices to `UI/TrustPoliciesTab.tsx`, and the "changes affect only new exchanges" notice to `UI/TrustPolicyEditor.tsx`. On 409, reload and explain. Extend both test files (depends on T083)
- [X] T085 [P] [US2] Build the org switch with confirmation in `UI/OrgSwitch.tsx` and show it on `public/app/features/serviceaccounts/ServiceAccountsListPage.tsx` for `orgs:write`; show the "off for this org" banner in the tabs through `UI/OrgDisabledBanner.tsx`. Test in `OrgSwitch.test.tsx` (depends on T083)

**Checkpoint**: User Stories 1 and 2 form the smallest releasable version.

---

## Phase 5: User Story 3 - One service account for read-only and deploy jobs (Priority: P2)

**Goal**: A role mapping gives each job Viewer, Editor or Admin, never above the service account's own role, and a lower role drops individually granted permissions.

**Independent Test**: Under one policy, exchange a `main` token and a pull-request token, use both concurrently, and confirm only the first can write ([quickstart scenario 3](./quickstart.md#3-role-separation-user-story-3--release-blocker)).

### Tests for User Story 3

- [X] T086 [P] [US3] Table tests in `WI/matching/role_mapping_test.go`: the three roles, null and empty string, `Admn`, `GrafanaAdmin`, non-text results, evaluation errors, syntax errors, over-long expressions, refused functions including nested ones, and capping against every account role including None
- [X] T087 [P] [US3] Repeat the matrix with real `glwi_` tokens from one mapped policy in `pkg/tests/api/workloadidentity/role_mapping_test.go`: concurrent use, a folder created by the Admin token, a custom role and a team grant on the account, `role_capped`, and promotion or demotion after issuance

### Implementation for User Story 3

- [X] T088 [US3] Implement the evaluator and save-time checks (R10) in `WI/matching/role_mapping.go`, keeping "nothing" separate from an error, for `data-model.md` `workload_identity_policy.role_mapping`
- [X] T089 [US3] Accept role mappings in `WI/workloadidentityimpl/validation.go`, replacing the temporary refusal, and return `workload-identity.invalid-role-mapping` for bad ones (depends on T088)
- [X] T090 [US3] Apply the mapping in `WI/workloadidentityimpl/exchange.go`: cap the role, set the `mapped` and `role_only` claims, return and record `role_capped`, and refuse with `role_mapping_failed` (depends on T088)
- [X] T091 [US3] Make T087 pass in `pkg/tests/api/workloadidentity/role_mapping_test.go` in every authorization mode (depends on T089, T090)
- [X] T092 [US3] Add the role mapping field to `UI/RoleMappingField.tsx` and use it in `UI/TrustPolicyEditor.tsx`, with the `ref`/`event_name` guidance and the role-limit guidance from `contracts/ui.md`, and tests in `RoleMappingField.test.tsx` (depends on T091)

**Checkpoint**: One service account safely serves read-only and deploy jobs.

---

## Phase 6: User Story 4 - Understand and fix a failed exchange (Priority: P2)

**Goal**: The pipeline log identifies the failed check from the token's own values, and the manager finds the expected value by reference.

**Independent Test**: Trigger each failure in the error table and confirm the log alone identifies the cause and reveals no policy names, expected values or org details ([quickstart scenario 4](./quickstart.md#4-failure-explanation-user-story-4)).

### Tests for User Story 4

- [X] T093 [P] [US4] Contract tests for every row of the error table in `pkg/tests/api/workloadidentity/failures_test.go`. Compare bodies for unknown account, no policy for the issuer, and disabled account, policy or org: identical apart from the reference. Search all bodies for expected values and policy, account and org names
- [X] T094 [P] [US4] Integration tests in `pkg/tests/api/workloadidentity/check_policy_test.go`: saved and draft policies, pasted token and history entry, write permission required, no token issued, nothing stored, and entries of another account or org return 404

### Implementation for User Story 4

- [X] T095 [US4] Return structured per-check results (check, expected, actual, passed) from one evaluator shared by exchange and **Check policy** in `WI/workloadidentityimpl/checks.go`, and use it in `exchange.go`, so the two cannot disagree. This fills `data-model.md` `workload_identity_exchange.checks`
- [X] T096 [US4] Build the failure responses in `WI/api/token_errors.go` per `contracts/token-exchange.md#errors`: combined failed checks without duplicates, listed identifying claims only, 256-character JSON-encoded values, one shared text for the cases that must not be told apart. Unit-test in `token_errors_test.go` (depends on T095)
- [X] T097 [US4] Record qualifying failures through a bounded background queue in `WI/workloadidentityimpl/failure_recorder.go`, following the "Recorded in history" column for `data-model.md` `workload_identity_exchange.reason`. A full queue drops the entry and logs it, never blocks. Flush on shutdown. Test under `synctest` in `failure_recorder_test.go` (depends on T095)
- [X] T098 [P] [US4] Add listing with `outcome`, `reference`, `limit` and `before`, and single-entry reads, to `WI/database/exchange_store.go` and `WI/workloadidentityimpl/history.go`, always filtered by account and org, with store tests in `exchange_store_test.go`
- [X] T099 [US4] Implement **Check policy** in `WI/workloadidentityimpl/check_policy.go` per `contracts/management-api.md#check-policy`: exactly one policy source and one claims source, and `signatureAndExpiryChecked` false for history entries. Drafts that contact an issuer use the per-user limiter, added to `ratelimit.go` (depends on T095, T098)
- [X] T100 [US4] Add the history and `trust-policies/check` routes with Swagger annotations in `WI/api/exchanges.go` and `WI/api/checks.go` (depends on T098, T099)
- [X] T101 [US4] Make T093 and T094 pass in `pkg/tests/api/workloadidentity/`, and regenerate Swagger and the client as in T069 (depends on T096, T097, T100)
- [X] T102 [US4] Add the *Exchanges* tab in `UI/ExchangesTab.tsx` and to `public/app/features/serviceaccounts/ServiceAccountPage.tsx`: time, policy, outcome, reason and reference; search by reference; expanded row with claims and expected and actual values rendered as plain text. Test in `ExchangesTab.test.tsx`, including markup in a claim (depends on T101)
- [X] T103 [US4] Build **Check policy** in `UI/CheckPolicyDrawer.tsx`, opened from the editor with a pasted token held only in component memory, and from a history entry with the "signature and expiry not re-checked" statement. Test in `CheckPolicyDrawer.test.tsx` that the token is cleared on close (depends on T102)

**Checkpoint**: Failures can be fixed without operator help.

---

## Phase 7: User Story 5 - Connect a private Kubernetes cluster or self-managed GitLab (Priority: P2)

**Goal**: Operators permit private issuers once; managers check them, paste keys for unreachable clusters, and knowingly accept every job of a private GitLab.

**Independent Test**: A private test issuer is refused by default, works once permitted, and pasted keys work with the issuer stopped ([quickstart scenario 5](./quickstart.md#5-private-issuers-user-story-5)).

### Tests for User Story 5

- [X] T104 [P] [US5] Integration tests in `pkg/tests/api/workloadidentity/private_issuer_test.go`: refused by default without a connection, permitted by host, IP and CIDR, public metadata or redirect to a private address refused, self-managed GitLab without conditions only when acknowledged
- [X] T105 [P] [US5] Integration tests in `pkg/tests/api/workloadidentity/pasted_keys_test.go`: no outbound request, keys never accepted for another policy with the same issuer, separate rate-limit allowance, and private, symmetric, oversized or shared-issuer key sets refused

### Implementation for User Story 5

- [X] T106 [US5] Validate `data-model.md` `workload_identity_policy.jwks` in `WI/issuer/pasted_keys.go`, and accept it in `WI/workloadidentityimpl/validation.go`, replacing the temporary refusal
- [X] T107 [US5] Verify against each key source separately in `WI/workloadidentityimpl/exchange.go`, so a pasted set authorizes only its own policy and never enters the shared cache; include the key source in the limiter key (depends on T106)
- [X] T108 [P] [US5] Implement **Check issuer** in `WI/issuer/check.go`, bypassing the cache but using the exchange's transport, and mapping errors to the fixed stages and categories in `contracts/management-api.md#check-issuer`. Unit-test in `check_test.go` that bodies, resolved IPs, mismatched issuer values and raw errors are never returned
- [X] T109 [US5] Add `POST /trust-policies/check-issuer` with the per-user limit, write permission and an actor log entry in `WI/api/checks.go`; reuse the limiter from T099, or add it to `WI/workloadidentityimpl/ratelimit.go` if that is not done (depends on T108)
- [X] T110 [US5] Make T104 and T105 pass in `pkg/tests/api/workloadidentity/`, and regenerate Swagger and the client as in T069 (depends on T107, T109)
- [X] T111 [US5] Add **Check issuer** in `UI/CheckIssuer.tsx` with the operator-setting hint for `not_permitted`, and the Kubernetes key-set field in `UI/KeySetField.tsx`; use both in `UI/TrustPolicyEditor.tsx`. Test in `CheckIssuer.test.tsx` and `KeySetField.test.tsx` (depends on T110)
- [X] T112 [US5] Add the no-conditions confirmation to `UI/TrustPolicyEditor.tsx`, sending the acknowledgement only after confirmation, with tests in `TrustPolicyEditor.test.tsx` (depends on T111)

**Checkpoint**: Private and unreachable issuers work without weakening address checks.

---

## Phase 8: User Story 6 - Review what workloads did (Priority: P3)

**Goal**: Managers review past exchanges, and operators trace a change to its pipeline run, with no token stored anywhere.

**Independent Test**: Produce successes and failures, delete a dashboard with a workload token, and trace the deletion to its pipeline run ([quickstart scenario 6](./quickstart.md#6-history-and-tracing-user-story-6)).

### Tests for User Story 6

- [X] T113 [P] [US6] `TestIntegration*` retention tests in `WI/database/exchange_retention_test.go`: the formula in `data-model.md#exchange-record-workload_identity_exchange` for mixed counts, odd sizes, a flood of failures, parallel inserts, and a lowered history size
- [X] T114 [P] [US6] Integration tests in `pkg/tests/api/workloadidentity/tracing_test.go`: a successful delete logs repository and run with `router_logging` off, a GET does not, and searching the log, all database tables and history responses finds no part of a presented or workload token

### Implementation for User Story 6

- [X] T115 [P] [US6] Trim history after insert, portably on all three databases, in `WI/database/exchange_store.go` (R13)
- [X] T116 [P] [US6] Carry the attribution, token ID and policy UID on the identity in `pkg/services/authn/identity.go`, set them in `pkg/services/authn/clients/workload_identity.go`, and add the log fields from `contracts/operations.md#request-log` where `saTokenId` is added in `pkg/services/contexthandler/contexthandler.go`. Use attribution for logs only
- [X] T117 [US6] Always log workload-token requests other than GET, HEAD and OPTIONS in `pkg/middleware/loggermw/logger.go`, with tests in `logger_test.go` (depends on T116)
- [X] T118 [P] [US6] Define the six events in `pkg/events/workload_identity.go` and publish them from `WI/workloadidentityimpl/events.go` per `contracts/operations.md#events-for-enterprise-audit`; log policy changes with actor and changed fields. Test that a failing listener changes nothing and that events hold no tokens or pasted keys, in `events_test.go`
- [X] T119 [US6] Make T113 and T114 pass in `WI/database/` and `pkg/tests/api/workloadidentity/` (depends on T115, T117, T118)
- [X] T120 [US6] Complete `UI/ExchangesTab.tsx`: role column, outcome filter, paging, and for successes the token ID, expiry and whether the role was limited. Extend `ExchangesTab.test.tsx` (depends on T102)

**Checkpoint**: Changes can be traced to a pipeline run.

---

## Phase 9: User Story 7 - One pipeline managing several orgs (Priority: P3)

**Goal**: A pipeline exchanges once per org, and each token works only in its own org.

**Independent Test**: With matching policies in two orgs, exchange once for each and confirm each token works only in its own org ([quickstart scenario 7](./quickstart.md#7-several-orgs-user-story-7)).

- [X] T121 [US7] Integration tests in `pkg/tests/api/workloadidentity/multi_org_test.go`: token accepted with its own org or none selected; refused with `X-Grafana-Org-Id`, `?orgId=`, `/api/orgs/:orgId/…` and `/apis/…/namespaces/…` for another org; unnamed exchange refused when two orgs match; each named exchange succeeds; a competing policy in another org cannot redirect a named exchange
- [X] T122 [P] [US7] Return the "name a service account" description for ambiguous matches in `WI/api/token_errors.go`, without listing or counting candidates (depends on T096)
- [X] T123 [US7] Close any org selection route that T121 finds uncovered in `pkg/services/authn/clients/workload_identity.go`, and make that test pass (depends on T121, T122)

**Checkpoint**: All user stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T124 Read `contribute/backend/instrumentation.md`, then add the four metrics from `contracts/operations.md#metrics` in `WI/workloadidentityimpl/metrics.go` and record them in the exchange and issuer client. Labels come from fixed lists only. Test label values and registration in `metrics_test.go`
- [X] T125 [P] Compare database queries per request for `glsa_` and `glwi_` tokens in `pkg/tests/api/workloadidentity/query_count_test.go`, and add a verification benchmark in `WI/token/token_bench_test.go` (SC-005)
- [X] T126 [P] Add one policy-editor journey (create from a preset, see a validation error, disable, delete) in `e2e-playwright/various-suite/workload-identity.spec.ts`, enabling the toggle and setting in the test server configuration. Use the `add-e2e-selectors` and `frontend-testing-strategy` skills
- [X] T127 Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`; check that all controls in `UI/` have labels and work by keyboard, and that status is not shown by colour alone
- [X] T128 [P] Write the user guide in `docs/sources/administration/service-accounts/workload-identity.md`, following `docs/AGENTS.md`: setup for each preset, role mapping with the `pull_request_target` warning, several orgs, failures, and cut-off. Include the documented limits in R4, R11 and R12 and the plan's "Risks and accepted limits". Link it from `_index.md`
- [X] T129 [P] Document the endpoints in `docs/sources/developer-resources/api-reference/http-api/api-legacy/workload_identity.md`
- [X] T130 [P] Document the actions and fixed-role changes in `docs/sources/administration/roles-and-permissions/access-control/custom-role-actions-scopes/index.md` and `docs/sources/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/index.md`
- [X] T131 [P] Document the settings, the rule to upgrade every server before enabling, and turning the feature off before a downgrade in `docs/sources/setup-grafana/configure-grafana/_index.md`
- [X] T132 Run every command under "Automated checks" in `specs/001-workload-identity/quickstart.md`, including Postgres and MySQL, and fix failures (depends on all implementation tasks)
- [X] T133 Run quickstart scenarios 1 to 9 in `specs/001-workload-identity/quickstart.md` against a running server, with two servers for scenario 2 and an upgrade from the previous version for scenario 8. Record results and anything not run (depends on T132)

### Release gates that need people

An agent cannot complete these. Leave them unchecked, and do not enable the toggle by default until they are done.

- [ ] T134 Compare request fields with PRD §8.2 and metric names with PRD §12, and update `specs/001-workload-identity/contracts/token-exchange.md` and `specs/001-workload-identity/contracts/operations.md`. Needed before the exchange PR (Phase 3) merges
- [ ] T135 Get product sign-off on D1 to D12 in `specs/001-workload-identity/spec.md`, and confirm that ID tokens of up to 10 minutes and open Live or watch connections are acceptable under FR-039
- [ ] T136 Get a security review of Phase 2C and the exchange, using the list recorded under R6 in `specs/001-workload-identity/research.md`
- [ ] T137 Have Enterprise owners run `pkg/tests/api/workloadidentity/role_separation_test.go` against Enterprise access control
- [ ] T138 Complete one change from a real GitHub Actions job, GitLab job and Kubernetes pod, following "Real platforms before preview" in `specs/001-workload-identity/quickstart.md` (SC-002)

---

## Dependencies & Execution Order

### Story completion order

```text
Phase 1 Setup
  └─ Phase 2 Foundational (2A in parallel with 2B ─release─> 2C)
       └─ US1 (P1) exchange and use
            ├─ US2 (P1) cut-off ──── US3 (P2) role mapping
            ├─ US4 (P2) failures ─┬─ US6 (P3) history and tracing
            │                     └─ US7 (P3) several orgs
            └─ US5 (P2) private issuers
                 └─ Phase 10 Polish, after all chosen stories
```

- **US1** needs Phase 2 and no other story.
- **US2** needs US1. **US3** needs US1 and the effective role from US2 (T080, T081).
- **US4** and **US5** each need only US1. They share the per-user limiter, which whichever comes first adds.
- **US6** backend needs only US1; its tab (T120) extends the US4 tab. **US7** needs the US4 error builder for its message only.

### Pull requests

`AGENTS.md` requires separate frontend and backend PRs, so split each story at its UI tasks. This keeps the plan's order but divides its PRs 5 to 7 by story:

| Plan PR | Tasks |
|---|---|
| 1 | Phase 1 and 2A |
| 2 | T018, T019, T020 to T024 |
| 3 | T025 to T027 |
| 4 | Phase 2C |
| 5 and 6 | Backend tasks of each story, and T124 |
| 7 | UI tasks of each story, T126 and T127 |
| 8 | T128 to T131 |

T038 changes the storage *client*, so it must not be in PR 3. Every push needs human approval first.

### Within each story

Tests first, then storage and logic, then routes, then regenerated client, then UI. The same file is never edited by two parallel tasks: `exchange.go`, `validation.go`, `ratelimit.go`, `registration.go`, `migrations.go`, `ServiceAccountPage.tsx` and `TrustPolicyEditor.tsx` are shared, so merge their tasks in order when stories run at the same time.

---

## Parallel Examples

**Phase 2**: after T018, three people can take RBAC (T020), Zanzana (T023) and storage (T025, T026). After T028: T033, T034, T036, T039, T040.

**User Story 1**: after T043, tests T044, T045, T046, T047 and T048. Then T049, T050, T055, T057, T058, T064 and T065.

**User Story 2**: T075, T076 and T077; then T080 beside T078. UI: T085 beside T084.

**User Story 3**: T086 and T087.

**User Story 4**: T093 and T094; then T098 beside T095.

**User Story 5**: T104 and T105; then T108 beside T106.

**User Story 6**: T113 and T114; then T115 beside T116 and T118.

**User Story 7**: T122 beside T121.

**Across stories**: after US1, US2, US4 and US5 can proceed at the same time, subject to the shared files above.

---

## Implementation Strategy

1. **Prove the risk first**: complete Phases 1 and 2. If the role-separation matrix does not pass, return to the plan.
2. **First working product**: complete US1 and demonstrate it with the toggle on in development only.
3. **First releasable version**: add US2, T124, the documentation and the release gates.
4. **Then by priority**: US3, US4 and US5, then US6 and US7. Each adds value alone and can be released separately. History grows without limit until T115, so bring that task forward if US6 is not in the first release.
5. Stop at each checkpoint and run that story's quickstart scenario.
