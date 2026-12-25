---
description: 'Task list for Workload Identity for Service Accounts'
---

# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for new functionality, and the plan's Testing Focus lists the guarantees they must protect. Write each test task before the implementation it covers and see it fail.

**Organization**: Tasks are grouped by user story. The project constitution is an unfilled template, so `AGENTS.md` supplies the rules.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run alongside the other [P] tasks in its group, because it changes different files. If it lists dependencies, finish those first
- **[Story]**: The user story the task belongs to (US1 to US7)
- `R4`, `R9` and so on are sections of [research.md](./research.md)

## Conventions for all tasks

- Constraints on fields are in [data-model.md](./data-model.md) and are cited as `Entity.field`, not repeated. The entity names are:

| Name used here                                                                  | Section of data-model.md                                        |
| ------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| `workload_identity_trust_policy`                                                | Trust policy, including its Validation and State changes tables |
| `Condition`                                                                     | Condition (JSON), under Trust policy                            |
| `workload_identity_exchange`                                                    | Exchange record, including Ownership and Retention              |
| `OrgSetting`                                                                    | Org setting                                                     |
| `WorkloadToken`                                                                 | Workload token (not stored)                                     |
| `RevocationSnapshot`, `IssuerKeys`, `TokenVerificationKeys`, `RateLimitBuckets` | In memory, per server                                           |
| `WorkloadIdentity`                                                              | Identity additions                                              |

- Use `testing/synctest` instead of sleeps. Name tests that need the database matrix `TestIntegration*`.
- Never put a presented or issued token in an error, log line, trace attribute or test failure message. Do not put links in code comments.
- Get human approval before `git push`. Keep backend and frontend tasks in separate PRs (see [Pull requests](#pull-requests)).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, toggle and settings. The feature stays off.

- [X] T001 Create the package skeleton from plan.md in `pkg/services/workloadidentity/`: `workloadidentity.go` (service interfaces and the `AuditRecorder` interface), `models.go` (policy, condition, exchange, token and check types matching data-model.md and contracts/), and `errors.go` (`errutil` errors with the message IDs in contracts/exchange-api.md "Using the token" and stable IDs for the management API)
- [X] T002 [P] Add owners (`@grafana/identity-squad`) for `pkg/services/workloadidentity/`, `pkg/services/sqlstore/migrations/workloadidentity/`, `pkg/tests/api/workloadidentity/` and `e2e-playwright/various-suite/workload-identity.spec.ts` in `.github/CODEOWNERS`; read `.github/AGENTS.md` first
- [X] T003 [P] Add the `workloadIdentity` toggle, off by default, generated for Go and React with the `LegacyGo` target (R16), in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`
- [X] T004 [P] Write tests for defaults, bounds and invalid values, including that invalid values stop startup only when the feature is enabled, in `pkg/setting/setting_workload_identity_test.go`
- [X] T005 Implement the `[workload_identity]` settings from contracts/configuration-and-telemetry.md in `pkg/setting/setting_workload_identity.go`, load them in `pkg/setting/setting.go`, and document every key in `conf/defaults.ini` and `conf/sample.ini` (depends on T004)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: What every story needs: role binding in authorization, storage, permissions, the token format, and the revocation snapshot.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. The snapshot is here, not in User Story 2, because authenticating any workload token depends on it and must fail closed without it.

### 2A. Role binding (plan PR 1, no visible change)

This is the riskiest part of the feature. Follow the table in R4 row by row.

- [X] T006 [P] Write tests for encoding and parsing `service-account:<uid>~role.<role>`, for the lower-of-two-roles function (including `None`), and for rejecting unknown roles, in `pkg/apimachinery/identity/rolebound_test.go`
- [X] T007 Implement the bound-subject encoding, its parser and the lower-of-two-roles function in `pkg/apimachinery/identity/rolebound.go` (depends on T006)
- [X] T008 Add the optional `WorkloadIdentity` value from data-model.md "Identity additions" to `pkg/services/authn/identity.go` and `pkg/services/user/identity.go`: exclude it from JSON and the database, carry it through `SignedInUser()`, append the bound role in both `GetCacheKey` methods, and return keys unchanged for all other identities. Test in `pkg/services/authn/identity_test.go` and `pkg/services/user/identity_test.go` (depends on T007)
- [X] T009 [P] Write tests that Admin-bound, Viewer-bound and unbound subjects of one account never share permission, denial or `sf` entries in either order; that the lower of bound and stored role applies; that direct and team grants remain; and that a malformed bound subject is denied, in `pkg/services/authz/rbac/rolebound_test.go` (depends on T007)
- [X] T010 Read the bound role from the subject in the authorization server and add it to the permission, denial and `singleflight` keys in `pkg/services/authz/rbac/service.go` and `pkg/services/authz/rbac/cache.go`. Keep ID and team caches keyed by the real UID (depends on T009)
- [X] T011 Apply the same bound role to legacy checks, resolver cache keys and user permissions in `pkg/services/authz/rbac/legacy_check.go`, `legacy_resolvers.go`, `legacy_global.go`, `legacy_internal.go`, `user_permissions.go` and `legacypermissions/loader.go` in the same directory (depends on T010)
- [X] T012 [P] For a bound subject in `GetUserPermissions`, load the real account's grants, drop its basic-role assignments and add the bound one, and separate cached results by bound role, in `pkg/services/authz/zanzana/server/user_permissions_principals.go` and `user_permissions_cache.go`, with tests in `pkg/services/authz/zanzana/server/user_permissions_rolebound_test.go` (depends on T007)
- [X] T013 [P] Send the bound subject in `pkg/services/accesscontrol/acimpl/legacy_check_request.go` and `legacy_user_permissions.go`, and clear the unbound key and every bound-role key for service accounts in `ClearUserPermissionCache` in `pkg/services/accesscontrol/acimpl/service.go`, with tests in `pkg/services/accesscontrol/acimpl/rolebound_test.go` (depends on T008)
- [X] T014 [P] Set `authenticatedBy` to `workload_identity` in ID tokens of workload identities only, and cover it and the role in the cache key test, in `pkg/services/auth/idimpl/service.go` and `service_test.go` (depends on T008)
- [X] T015 [P] Write tests for the `AccessClient` decorator: `Check`, `BatchCheck` and `Compile` send the bound subject; bound identities always go to the RBAC client and never to Zanzana; callers known only by an ID token are bound by its verified `role`; a missing or invalid role is denied; other identities pass through untouched. Use `pkg/services/authz/rolebound_client_test.go` (depends on T008)
- [X] T016 Implement the decorator, overriding both `GetSubject()` and `GetUID()`, in `pkg/services/authz/rolebound_client.go` and make it outermost in every mode of `ProvideAuthZClients` and `ProvideStandaloneAuthZClient` in `pkg/services/authz/rbac.go`. With `zanzanaNoLegacyClient`, deny bound identities (depends on T015, T014)
- [X] T017 Send the bound subject for `GetUserPermissions` in `pkg/services/authz/user_permissions_client.go`, with tests in `user_permissions_client_test.go` (depends on T011, T012)
- [X] T018 Write a compatibility test that a server without this change denies a bound subject instead of granting the stored role, by sending the encoded subject through the unparsed lookup path, in `pkg/services/authz/rbac/rolebound_compatibility_test.go` (depends on T010)

### 2B. Storage and permissions

- [ ] T019 [P] Create both tables with their indexes in `pkg/services/sqlstore/migrations/workloadidentity/migrations.go`, register them last in `pkg/services/sqlstore/migrations/migrations.go`, and regenerate the golden file with `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`. Column types, lengths, nullability and defaults come from data-model.md:
  - data-model.md `workload_identity_trust_policy.id`, `workload_identity_trust_policy.uid`, `workload_identity_trust_policy.org_id`, `workload_identity_trust_policy.service_account_id`, `workload_identity_trust_policy.name`, `workload_identity_trust_policy.enabled`, `workload_identity_trust_policy.issuer_kind`, `workload_identity_trust_policy.issuer`, `workload_identity_trust_policy.issuer_hash`, `workload_identity_trust_policy.audience`, `workload_identity_trust_policy.conditions`, `workload_identity_trust_policy.role_mapping`, `workload_identity_trust_policy.max_lifetime_seconds`, `workload_identity_trust_policy.jwks`, `workload_identity_trust_policy.trust_all_workloads`, `workload_identity_trust_policy.token_epoch`, `workload_identity_trust_policy.tokens_revoked_at`, `workload_identity_trust_policy.version`, `workload_identity_trust_policy.created_by`, `workload_identity_trust_policy.created`, `workload_identity_trust_policy.updated`
  - data-model.md `workload_identity_exchange.id`, `workload_identity_exchange.reference_id`, `workload_identity_exchange.org_id`, `workload_identity_exchange.service_account_id`, `workload_identity_exchange.policy_uid`, `workload_identity_exchange.policy_name`, `workload_identity_exchange.success`, `workload_identity_exchange.reason`, `workload_identity_exchange.issuer`, `workload_identity_exchange.subject`, `workload_identity_exchange.claims`, `workload_identity_exchange.claims_truncated`, `workload_identity_exchange.checks`, `workload_identity_exchange.token_id`, `workload_identity_exchange.role`, `workload_identity_exchange.token_expires`, `workload_identity_exchange.created`
  - **Left open for a human**: the migrations are written and registered, but the golden file `testdata/migration_ids.txt` is not regenerated. The repository requires a person to run that command and tells coding agents not to. `TestOSSMigrationIDsGolden` fails until someone runs it.
- [X] T020 [P] Add `serviceaccounts.trustpolicies:read` and `serviceaccounts.trustpolicies:write` to `pkg/services/serviceaccounts/models.go`; add read to Edit and both to Admin in `pkg/services/accesscontrol/ossaccesscontrol/service_account.go`; add them to the fixed reader and writer roles in `pkg/services/serviceaccounts/manager/roles.go`; and add them wherever service account actions are listed in `pkg/services/authz/rbac/mapper.go` and `pkg/services/authz/zanzana/common/translations.go`. Update the affected tests
- [X] T021 Write `TestIntegration*` upgrade tests that existing Edit and Admin grants, and org admins, gain exactly the access in contracts/management-api.md "Permission assignment" without a migration, in `pkg/services/accesscontrol/ossaccesscontrol/service_account_trust_policies_test.go` (depends on T020)
- [X] T022 [P] Write `TestIntegration*` store tests in `pkg/services/workloadidentity/workloadidentityimpl/store_test.go`: org and account filters on every query, unique names, the limit of 20 under concurrent inserts, stale `version`, exact issuer comparison on a case-insensitive database, and org setting default
- [X] T023 Implement policy create, get, list, replace, delete, lookup of enabled policies by issuer hash, the snapshot query and org setting reads in `pkg/services/workloadidentity/workloadidentityimpl/store.go`. Generate data-model.md `workload_identity_trust_policy.uid` and `workload_identity_trust_policy.issuer_hash`; enforce `workload_identity_trust_policy.org_id`, `workload_identity_trust_policy.version` and the policy limit inside the transaction; and read data-model.md `OrgSetting.enabled` (depends on T019, T022)

### 2C. Tokens, snapshot and wiring

- [X] T024 [P] Write tests in `pkg/services/workloadidentity/token/token_test.go`: round trip; rejection of ID tokens, wrong `typ`, `kid`, algorithm, `iss` and `aud`; `authlib` rejects a `glwi_` token as an ID token; key rotation; and one reload at most every 10 seconds for unknown key IDs
- [X] T025 Implement issuing and verifying `glwi_` tokens (R2) in `pkg/services/workloadidentity/token/issuer.go` and `pkg/services/workloadidentity/token/verifier.go`, holding keys as described in data-model.md `TokenVerificationKeys.lifetime`. Set and validate data-model.md `WorkloadToken.iss`, `WorkloadToken.aud`, `WorkloadToken.sub`, `WorkloadToken.jti`, `WorkloadToken.iat`, `WorkloadToken.exp`, `WorkloadToken.org_id`, `WorkloadToken.sa_id`, `WorkloadToken.role`, `WorkloadToken.pol`, `WorkloadToken.epo` and `WorkloadToken.attr` (depends on T024)
- [X] T026 [P] Write `synctest` tests in `pkg/services/workloadidentity/revocation/snapshot_test.go` for every rule in R3: epoch mismatch, disabled or missing policy, account or org; a token newer than the snapshot causing one shared reload at most once per second; a lower epoch or older token rejected without a reload; age measured from query start; and rejection at 5 minutes without a successful reload, with recovery
- [X] T027 Implement the snapshot and its background reload with jitter in `pkg/services/workloadidentity/revocation/snapshot.go`, following data-model.md `RevocationSnapshot.contents` and `RevocationSnapshot.lifetime`. Authentication must not query the database except for the shared reload (depends on T026, T023)
- [X] T028 Implement the service, its Wire provider and the availability check in `pkg/services/workloadidentity/workloadidentityimpl/service.go`: available only when the toggle, evaluated at runtime through OpenFeature, and the setting are both on; unavailable with one logged reason under `zanzanaNoLegacyClient` (depends on T005, T003, T023, T025, T027)
- [X] T029 Register the service in `pkg/server/wire_core.go`, bind a no-op `AuditRecorder` in `pkg/server/wireext/oss.go`, add the snapshot reload to `pkg/registry/backgroundsvcs/background_services.go`, and run `make gen-go` (depends on T028)
- [X] T030 [P] Build the HTTPS test issuer in `pkg/services/workloadidentity/workloadidentitytest/issuer.go`: discovery, keys, chosen claims and algorithms, key rotation, failure modes, redirects and a connection counter. Add service fakes in `pkg/services/workloadidentity/workloadidentitytest/fake.go` and a small command to run the issuer by hand in `pkg/services/workloadidentity/workloadidentitytest/cmd/main.go`
- [X] T031 Create the integration harness in `pkg/tests/api/workloadidentity/main_test.go` and `helpers_test.go`: start one or two servers on one database with the test issuer, create accounts and policies, exchange tokens, and capture logs (depends on T029, T030)

**Checkpoint**: Nothing visible has changed. Existing `authn`, `authz` and `accesscontrol` tests pass, and user stories can begin.

---

## Phase 3: User Story 1 - Run a pipeline against Grafana without a stored secret (Priority: P1) 🎯 MVP

**Goal**: A manager creates a policy through the API, and a workload exchanges its OIDC token for a `glwi_` token that acts as the service account in one org.

**Independent Test**: Create a policy through the API, exchange a token signed by the test issuer, and create a dashboard with the result. Quickstart scenario 1.

**Scope until later stories**: Role mappings (US4), pasted key sets and the `gitlab_self_managed` and `kubernetes` kinds (US5) are refused with a clear validation error, never accepted and ignored.

### Tests for User Story 1

> Write these first and confirm they fail.

- [X] T032 [P] [US1] Write table tests for matching and saving rules in `pkg/services/workloadidentity/policy/conditions_test.go`, `glob_test.go` and `validate_test.go`: whole-value and case-sensitive comparison, `*` and `**`, list, number and missing claims, and every shared-issuer rule in R10, including `sub` prefixes, wildcard owners, `in` values, `job_workflow_ref` and a shared issuer hidden behind `generic_oidc`
- [X] T033 [P] [US1] Write tests for the guarded client in `pkg/services/workloadidentity/issuer/client_test.go`: every blocked range and embedded IPv4 form in R9, DNS that changes after the check, redirects to blocked addresses, more than 3 redirects, HTTP, oversized and slow responses, host, IP and CIDR allowlist entries, metadata addresses permitted only by an exact IP, and proxy behaviour
- [X] T034 [P] [US1] Write `synctest` tests for discovery and the key cache in `pkg/services/workloadidentity/issuer/keys_test.go`: issuer mismatch, blocked `jwks_uri`, cache expiry, unknown key ID refresh at most every 30 seconds per issuer, concurrent callers, and an outage while keys are still valid
- [X] T035 [P] [US1] Write tests for presented-token verification in `pkg/services/workloadidentity/exchange/verify_test.go`: `none`, HMAC and unknown algorithms, wrong key, missing `exp`, the 60-second leeway in both directions, and a presented `glwi_` token
- [X] T036 [P] [US1] Write contract tests in `pkg/services/workloadidentity/api/exchange_test.go` for contracts/exchange-api.md: every parameter rule, status, `error` and `reason`, `Cache-Control`, lifetime calculation, `Retry-After`, and `404` when the feature is off
- [X] T037 [P] [US1] Write contract tests in `pkg/services/workloadidentity/api/policies_test.go` for the policy routes in contracts/management-api.md: permissions of Edit, Admin, org admin and others, ID and UID paths, `404` for another account's or org's policy, `409` on a stale version, plugin-managed accounts, and the twenty-first policy
- [X] T038 [P] [US1] Write `TestIntegrationWorkloadIdentityExchange` in `pkg/tests/api/workloadidentity/exchange_test.go` covering quickstart scenario 1 over `/api` and `/apis`, and each org mismatch in R5

### Implementation for User Story 1

- [X] T039 [P] [US1] Implement condition matching and the glob matcher in `pkg/services/workloadidentity/policy/conditions.go` and `pkg/services/workloadidentity/policy/glob.go`, following data-model.md `Condition.claim`, `Condition.operator`, `Condition.value` and `Condition.values` (depends on T032)
- [X] T040 [P] [US1] Implement the shared-issuer table and owner-pinning rules, matched on the normalised host, in `pkg/services/workloadidentity/policy/shared_issuers.go` (depends on T032)
- [X] T041 [US1] Implement policy validation with one reason per field in `pkg/services/workloadidentity/policy/validate.go`, for data-model.md `workload_identity_trust_policy.name`, `workload_identity_trust_policy.issuer_kind`, `workload_identity_trust_policy.issuer`, `workload_identity_trust_policy.audience` (default from contracts/management-api.md), `workload_identity_trust_policy.conditions` and `workload_identity_trust_policy.max_lifetime_seconds`. Refuse this instance as issuer. The refusal for an unpinned shared issuer must say that any user of that issuer could match (depends on T039, T040)
- [X] T042 [P] [US1] Implement the guarded HTTP client (R9), with a dialer `Control` hook, allowlist and proxy checks, and failure kinds from contracts/management-api.md "Check issuer", in `pkg/services/workloadidentity/issuer/client.go` and `pkg/services/workloadidentity/issuer/addresses.go` (depends on T033)
- [X] T043 [US1] Implement discovery and the per-issuer key cache in `pkg/services/workloadidentity/issuer/discovery.go` and `pkg/services/workloadidentity/issuer/keys.go`, following data-model.md `IssuerKeys.contents` and `IssuerKeys.lifetime` (depends on T034, T042)
- [X] T044 [US1] Implement presented-token verification in the order given in R8 in `pkg/services/workloadidentity/exchange/verify.go`, contacting only issuers of an enabled policy (depends on T035, T043)
- [X] T045 [P] [US1] Implement the bounded limiters by client address and by issuer and subject in `pkg/services/workloadidentity/exchange/ratelimit.go` with `synctest` tests in `ratelimit_test.go`, following R12 and data-model.md `RateLimitBuckets.contents` and `RateLimitBuckets.lifetime`. Invalid tokens must not use up a subject's allowance, and forwarded headers count only when the operator names one
- [X] T046 [P] [US1] Implement the shared helper that cuts token values to 256 characters and replaces control characters in `pkg/services/workloadidentity/exchange/sanitise.go`, with tests in `sanitise_test.go`
- [X] T047 [US1] Implement the exchange in the contract's processing order in `pkg/services/workloadidentity/exchange/exchange.go`, with match selection and ambiguity tests in `exchange_test.go`. Read policy, account, role and org state from the database each time, verify before looking at `service_account`, set data-model.md `WorkloadToken.role`, `WorkloadToken.epo` and `WorkloadToken.attr`, create a reference ID, and write one sanitised log line per exchange as in contracts/configuration-and-telemetry.md (depends on T041, T044, T045, T046)
- [X] T048 [US1] Implement `POST /api/workload-identity/token` in `pkg/services/workloadidentity/api/exchange.go`: no authentication, body limit, parameters from the body only, repeated or unsupported parameters refused, RFC 6749 characters in `error_description`, and Swagger annotations (depends on T036, T047)
- [X] T049 [US1] Implement list, create, get, replace and delete in `pkg/services/workloadidentity/api/policies.go` and routes in `pkg/services/workloadidentity/api/api.go`, scoped to `serviceaccounts:id:{sa}`, resolving the account in the caller's org, refusing plugin-managed accounts, recording data-model.md `workload_identity_trust_policy.created_by`, returning `404` while the feature is unavailable, with Swagger annotations. Until T059 adds revocation, `PUT` must refuse to change `enabled` from true to false (depends on T037, T041, T028)
- [X] T050 [P] [US1] Write tests for the authentication client in `pkg/services/authn/clients/workload_identity_test.go`: Bearer and basic `api_key`, each message ID in contracts/exchange-api.md, every org source in R5 including conflicting ones, and rejection when the feature is off
- [X] T051 [US1] Implement the client with priority 12 in `pkg/services/authn/clients/workload_identity.go` (R5, R6), make `APIKey.Test` return false for `glwi_` in `pkg/services/authn/clients/api_key.go`, and populate `WorkloadIdentity` (depends on T050, T029)
- [X] T052 [US1] In `pkg/services/authn/authnimpl/registration.go` and `service.go`: always register the client; add the hook at 105 that sets the effective role in data-model.md "Workload token"; make this client's errors end authentication even when anonymous access is on; and refuse in `ResolveIdentity` to move a workload identity to another org or the global org. Test in `pkg/services/authn/authnimpl/service_test.go`, then run `make gen-go` (depends on T051)
- [X] T053 [P] [US1] Refuse `glwi_` tokens in the gRPC server and stop logging the rejected token, for all token types, in `pkg/services/grpcserver/interceptors/auth.go` and `auth_test.go`
- [X] T054 [US1] Run T038 and quickstart scenario 1, and add regression cases to `pkg/tests/api/workloadidentity/compatibility_test.go` that `glsa_`, JWT and OAuth sign-in behave the same with the feature on and off (FR-059) (depends on T048, T049, T052, T053)

**Checkpoint**: Keyless access works through the API. Do not expose it to users before User Story 2.

---

## Phase 4: User Story 2 - Cut off access immediately (Priority: P1)

**Goal**: Disabling or deleting a policy or service account, or turning the feature off for an org, ends access within 60 seconds on every server, permanently for tokens already issued.

**Independent Test**: Issue a token, disable the policy, and confirm that exchanges fail at once and the token stops working within 60 seconds. Quickstart scenario 2.

### Tests for User Story 2

- [X] T055 [P] [US2] Write `TestIntegration*` tests for every row of data-model.md "State changes", including rollback together with the causing change, in `pkg/services/workloadidentity/workloadidentityimpl/revocation_test.go`
- [X] T056 [P] [US2] Write `TestIntegration*` tests that each disable and delete path in R3 increments epochs or removes rows, in `pkg/services/serviceaccounts/database/store_test.go`, `pkg/registry/apis/iam/legacy/service_account_test.go` and `pkg/services/org/orgimpl/store_test.go`
- [X] T057 [P] [US2] Write contract tests for `GET` and `PUT /api/workload-identity/settings`, including that write on one account is not enough for `PUT`, in `pkg/services/workloadidentity/api/settings_test.go`
- [X] T058 [P] [US2] Write `TestIntegrationWorkloadIdentityRevocation` with two servers in `pkg/tests/api/workloadidentity/revocation_test.go`: quickstart scenario 2 steps 1 to 5, disable then enable between two polls, and another org unaffected

### Implementation for User Story 2

- [X] T059 [US2] Implement policy enable and disable, revocation through `PUT` with `enabled: false`, and epoch increments for one policy, one account and one org in `pkg/services/workloadidentity/workloadidentityimpl/store.go` and `service.go`, changing data-model.md `workload_identity_trust_policy.enabled`, `workload_identity_trust_policy.token_epoch` and `workload_identity_trust_policy.tokens_revoked_at` in one transaction (depends on T055)
- [X] T060 [US2] Increment epochs when an account is disabled in `UpdateServiceAccount` and `EnableServiceAccount`, giving the latter a transaction, and delete policies and history in `ServiceAccountDeletions`, in `pkg/services/serviceaccounts/database/store.go`. Use plain SQL there to avoid an import cycle (depends on T056)
- [X] T061 [P] [US2] Do the same in `UpdateServiceAccount` and `DeleteServiceAccount` in `pkg/registry/apis/iam/legacy/service_account.go`, with new SQL templates and `testdata` snapshots next to it (depends on T056)
- [X] T062 [P] [US2] Add both tables to the org deletion list in `pkg/services/org/orgimpl/store.go` (depends on T056)
- [X] T063 [US2] Implement the enable and disable routes in `pkg/services/workloadidentity/api/policies.go` with Swagger annotations and tests in `policies_test.go` (depends on T059)
- [X] T064 [US2] Implement the org setting write, with its epoch increments in the same transaction, in `pkg/services/workloadidentity/workloadidentityimpl/store.go`, and the settings routes in `pkg/services/workloadidentity/api/settings.go` with Swagger annotations, following data-model.md `OrgSetting.enabled` (depends on T057, T059)
- [X] T065 [P] [US2] Add an optional periodic check callback, every 30 seconds, that closes the socket on failure to `Config` in `apps/live/pkg/pushws/ws.go`, and use it in `push_stream.go` and `push_pipeline.go`, with `synctest` tests in `apps/live/pkg/pushws/ws_test.go`
- [X] T066 [US2] Give workload connections `ExpireAt` 30 seconds ahead and an `OnRefresh` recheck of expiry and snapshot, and pass the callback to the push handlers, in `pkg/services/live/live.go` with tests in `live_test.go`. Other connections keep their current behaviour (depends on T065)
- [X] T067 [US2] Run T058 and extend it with an open Live socket that closes within 60 seconds and with both `/api` and IAM API paths, in `pkg/tests/api/workloadidentity/revocation_test.go` (depends on T060, T061, T062, T063, T064, T066)

**Checkpoint**: The feature can be contained. User Stories 1 and 2 are the smallest safe release.

---

## Phase 5: User Story 3 - Set up and verify a policy without help (Priority: P2)

**Goal**: A manager creates and checks a policy from the service account page.

**Independent Test**: As an Editor holding Admin on one service account, create a working GitHub policy in the UI, using both checks. Quickstart scenario 6.

### Backend for User Story 3

- [X] T068 [P] [US3] Write contract tests for both checks in `pkg/services/workloadidentity/api/checks_test.go`: each step and failure kind, no response body, header or address in any answer, cache bypass, a disabled policy, no stored or logged token, write permission required, and the limit per user
- [X] T069 [US3] Implement Check issuer in `pkg/services/workloadidentity/issuer/check.go`, using the guarded client and returning only recognised metadata and public key fields (depends on T068)
- [X] T070 [US3] Implement Check policy for a pasted token in `pkg/services/workloadidentity/exchange/check.go`, sharing evaluation code with the exchange and never issuing a token (depends on T068)
- [X] T071 [US3] Implement the `check-issuer` and `{uid}/check` routes and the limit of 30 per minute per user in `pkg/services/workloadidentity/api/checks.go` with Swagger annotations. Refuse `exchangeId` until User Story 6 (depends on T069, T070)
- [X] T072 [US3] Run `make openapi3-gen` to update `public/api-merged.json` and `public/openapi3.json`, and confirm that the exchange, policy, settings and check routes and types match contracts/ (depends on T071)

### Frontend tests for User Story 3

Load the `frontend-testing-strategy` skill before writing these.

- [X] T073 [P] [US3] Write tests in `public/app/features/serviceaccounts/ServiceAccountPage.test.tsx` and `public/app/features/serviceaccounts/workload-identity/TrustPoliciesTab.test.tsx`: the page is unchanged when the toggle is off or settings return `404`; tabs appear otherwise; read-only holders see policies without edit controls; workload tokens never appear in _Tokens_
- [X] T074 [P] [US3] Write tests in `public/app/features/serviceaccounts/workload-identity/TrustPolicyEditor.test.tsx`: each preset's issuer, audience and suggested conditions, fixed issuers, field errors from the server, `409`, both checks and their failure messages, and that a pasted token is cleared when the check closes

### Frontend for User Story 3

- [X] T075 [US3] Run `pnpm generate-apis` to regenerate `packages/grafana-api-clients/src/clients/rtkq/legacy/endpoints.gen.ts`, and set cache tags for the new endpoints in `packages/grafana-api-clients/src/clients/rtkq/legacy/index.ts` (depends on T072)
- [X] T076 [P] [US3] Add both new actions to `public/app/types/accessControl.ts`
- [X] T077 [P] [US3] Define the presets, issuers, suggested conditions and help text from FR-004 in `public/app/features/serviceaccounts/workload-identity/presets.ts`. Offer GitLab (self-managed) and Kubernetes only once User Story 5 accepts them
- [X] T078 [US3] Add the _Tokens_ and _Trust policies_ tabs when the feature is available in `public/app/features/serviceaccounts/ServiceAccountPage.tsx`, and leave the page unchanged otherwise (depends on T073, T075, T076)
- [X] T079 [US3] Build the policy list with enable, disable and delete, and confirmations that explain revocation, in `public/app/features/serviceaccounts/workload-identity/TrustPoliciesTab.tsx` (depends on T078)
- [X] T080 [US3] Build the editor with `react-hook-form` in `public/app/features/serviceaccounts/workload-identity/TrustPolicyEditor.tsx` and `public/app/features/serviceaccounts/workload-identity/ConditionsField.tsx`. State that editing does not revoke issued tokens (FR-041), show the account's role as the ceiling, and state that direct, team and custom-role permissions apply to every workload token (FR-015) (depends on T074, T075, T077)
- [X] T081 [US3] Build Check issuer and Check policy in `public/app/features/serviceaccounts/workload-identity/CheckIssuer.tsx` and `public/app/features/serviceaccounts/workload-identity/CheckPolicy.tsx`, telling the manager to contact the operator on `not_permitted`. Keep the pasted token in component state only (depends on T080)
- [X] T082 [P] [US3] Build pipeline snippets that always name the service account UID (FR-024) in `public/app/features/serviceaccounts/workload-identity/Snippets.tsx`, with tests in `public/app/features/serviceaccounts/workload-identity/Snippets.test.tsx` (depends on T077)
- [X] T083 [P] [US3] Add the org switch for org admins, with a confirmation that issued tokens stop working, in `public/app/features/serviceaccounts/ServiceAccountsListPage.tsx`, with tests in `ServiceAccountsListPage.test.tsx` (depends on T075)
- [X] T084 [US3] Add selectors with the `add-e2e-selectors` skill, run `make i18n-extract`, and write the end-to-end setup flow of quickstart scenario 6 in `e2e-playwright/various-suite/workload-identity.spec.ts` (depends on T079, T081, T082, T083)

**Checkpoint**: A manager can set up GitHub Actions, GitLab.com and generic OIDC policies without help.

---

## Phase 6: User Story 4 - Give pull requests read-only access and main full access (Priority: P2)

**Goal**: One policy gives different roles to different jobs, and every permission decision uses the token's role.

**Independent Test**: Exchange tokens for `main` and for a pull request under one policy, then attempt a write with each. Quickstart scenario 3.

### Tests for User Story 4

- [X] T085 [P] [US4] Write tests for R11 in `pkg/services/workloadidentity/policy/rolemapping_test.go`: `null`, each valid role, a role above the ceiling, an account with no role, `false`, empty string, `None`, `GrafanaAdmin`, non-strings, evaluation errors, length, and the banned functions, including nested use
- [X] T086 [P] [US4] Write `TestIntegrationWorkloadIdentityRoleMatrix` in `pkg/tests/api/workloadidentity/role_matrix_test.go`: Admin and Viewer tokens for one account, alternating and overlapping, over `/api` and `/apis`, for every configuration in quickstart scenario 3, including a remote authorization server, plus lowering and raising the account's role after issue

### Implementation for User Story 4

- [X] T087 [US4] Implement compile, banned-function check and raw-result evaluation in `pkg/services/workloadidentity/policy/rolemapping.go`, and accept data-model.md `workload_identity_trust_policy.role_mapping` in `pkg/services/workloadidentity/policy/validate.go` (depends on T085)
- [X] T088 [US4] Apply the mapping after a full match in `pkg/services/workloadidentity/exchange/exchange.go`, returning the three role reasons in contracts/exchange-api.md, and report `role` and `roleReason` from Check policy in `pkg/services/workloadidentity/exchange/check.go`. Extend `exchange_test.go` (depends on T087)
- [X] T089 [US4] Add the role mapping field in `public/app/features/serviceaccounts/workload-identity/RoleMappingField.tsx` and use it in `public/app/features/serviceaccounts/workload-identity/TrustPolicyEditor.tsx`. Recommend `|| 'Viewer'`, and explain that no mapping gives the account's own role. Test in `public/app/features/serviceaccounts/workload-identity/RoleMappingField.test.tsx`
- [X] T090 [US4] Run T086 on every path and fix any place that ignores the bound role in the packages changed in Phase 2A, adding a unit test beside each fix; record the covered paths as subtests in `pkg/tests/api/workloadidentity/role_matrix_test.go` (depends on T088)

**Checkpoint**: One service account serves plan and apply jobs, and no Viewer token can use the Admin role.

---

## Phase 7: User Story 5 - Connect private clusters and self-managed GitLab (Priority: P2)

**Goal**: Kubernetes and self-managed GitLab work, through an operator-approved address or a pasted key set.

**Independent Test**: With a test issuer on a private address: refusal by default, success once permitted, and success with a pasted key set and no network access. Quickstart scenario 4.

### Tests for User Story 5

- [X] T091 [P] [US5] Write tests for pasted key sets in `pkg/services/workloadidentity/policy/jwks_test.go`: size and count limits, private, symmetric and non-signing keys, malformed input, and no key material in errors
- [X] T092 [P] [US5] Write tests in `pkg/services/workloadidentity/exchange/pasted_keys_test.go`: a pasted set verifies only its own policy, two clusters with one issuer name stay separate, no connection is made when only pasted sets exist, and a discovery failure does not block a pasted match
- [X] T093 [P] [US5] Write `TestIntegrationWorkloadIdentityPrivateIssuers` covering quickstart scenario 4 and a self-managed GitLab policy with no conditions in `pkg/tests/api/workloadidentity/private_issuers_test.go`

### Implementation for User Story 5

- [X] T094 [US5] Implement pasted key set validation in `pkg/services/workloadidentity/policy/jwks.go`, following data-model.md `workload_identity_trust_policy.jwks` (depends on T091)
- [X] T095 [US5] Accept the `gitlab_self_managed` and `kubernetes` values of data-model.md `workload_identity_trust_policy.issuer_kind`, accept `jwks`, and require data-model.md `workload_identity_trust_policy.trust_all_workloads` when there are no conditions, in `pkg/services/workloadidentity/policy/validate.go` and `validate_test.go`. Shared-issuer rules still win over the chosen kind (depends on T094)
- [X] T096 [US5] Try pasted sets separately from discovered keys and limit eligible policies to the holders of the verifying set (R8, FR-021) in `pkg/services/workloadidentity/exchange/verify.go` and `exchange.go`. Never put pasted keys in the shared cache. Use the same rule in `pkg/services/workloadidentity/exchange/check.go` (depends on T092, T095)
- [X] T097 [US5] Add the GitLab (self-managed) and Kubernetes presets in `public/app/features/serviceaccounts/workload-identity/presets.ts`, the key set field in `public/app/features/serviceaccounts/workload-identity/JwksField.tsx`, and the acknowledgement that every workload of the issuer is trusted in `public/app/features/serviceaccounts/workload-identity/TrustPolicyEditor.tsx`, with tests in `public/app/features/serviceaccounts/workload-identity/TrustPolicyEditor.test.tsx`
- [X] T098 [US5] Run T093 and confirm from the test issuer's connection counter in `pkg/tests/api/workloadidentity/private_issuers_test.go` that blocked issuers received no connection (depends on T096)

**Checkpoint**: All five presets work.

---

## Phase 8: User Story 6 - Diagnose a failed exchange (Priority: P2)

**Goal**: The pipeline log says what was presented and gives a reference ID. The manager uses it to see the failed check. Outsiders learn nothing.

**Independent Test**: Fail an exchange for each cause, and confirm that each response is actionable and contains nothing the caller did not already know. Quickstart scenario 5.

### Tests for User Story 6

- [X] T099 [P] [US6] Write `TestIntegrationWorkloadIdentityDisclosure` in `pkg/tests/api/workloadidentity/disclosure_test.go`: byte-identical responses, apart from the reference ID, for all cases in guarantee 1 of contracts/exchange-api.md, with and without a named account, and no policy, org or expected value in any failure
- [X] T100 [P] [US6] Write `TestIntegration*` tests in `pkg/services/workloadidentity/workloadidentityimpl/history_test.go`: the retention formula with failures and successes in different proportions, ownership rules including a pasted key from another org, survival after policy deletion, and size limits with the shortened flag
- [X] T101 [P] [US6] Write contract tests for the history route in `pkg/services/workloadidentity/api/history_test.go`: filters, paging with `before`, permissions, `404` across accounts and orgs, and Check policy with `exchangeId`

### Implementation for User Story 6

- [X] T102 [US6] Complete failure responses in `pkg/services/workloadidentity/exchange/response.go`: `presented`, `default_audience` and a readable `error_description` with sanitised, bounded values (depends on T099)
- [X] T103 [US6] Implement history insert, retention after each insert, and queries in `pkg/services/workloadidentity/workloadidentityimpl/history_store.go`, following data-model.md `workload_identity_exchange.reference_id`, `workload_identity_exchange.policy_uid`, `workload_identity_exchange.policy_name`, `workload_identity_exchange.reason`, `workload_identity_exchange.issuer`, `workload_identity_exchange.subject`, `workload_identity_exchange.claims`, `workload_identity_exchange.claims_truncated`, `workload_identity_exchange.checks`, `workload_identity_exchange.token_id`, `workload_identity_exchange.role` and `workload_identity_exchange.token_expires` (depends on T100)
- [X] T104 [US6] Implement the writer in `pkg/services/workloadidentity/exchange/history.go`, with `synctest` tests in `history_test.go`: successes stored before the response, failures through a bounded queue that drops and counts when full and drains on shutdown, and the ownership rules of FR-049. Register its background run in `pkg/registry/backgroundsvcs/background_services.go` (depends on T103)
- [X] T105 [US6] Record every attributable exchange with its real reason and per-check results from `pkg/services/workloadidentity/exchange/exchange.go`, evaluating disabled policies, accounts and orgs for the history only, so neither the response nor its timing depends on them (depends on T104, T102)
- [X] T106 [US6] Implement `GET /api/serviceaccounts/{sa}/workload-identity-exchanges` in `pkg/services/workloadidentity/api/history.go` and accept `exchangeId` in `pkg/services/workloadidentity/api/checks.go` and `pkg/services/workloadidentity/exchange/check.go`, marking signature and time as `skipped`, with Swagger annotations. Then run `make openapi3-gen` (depends on T101, T103)
- [X] T107 [US6] Run `pnpm generate-apis`, add the _Exchanges_ tab to `public/app/features/serviceaccounts/ServiceAccountPage.tsx`, and build it in `public/app/features/serviceaccounts/workload-identity/ExchangesTab.tsx` with search by reference ID, outcome filter, failed checks with expected and actual values, and Check policy from an entry. Render claims as text only. Test in `public/app/features/serviceaccounts/workload-identity/ExchangesTab.test.tsx` and extend `e2e-playwright/various-suite/workload-identity.spec.ts` (depends on T106)
- [X] T108 [US6] Run T099 and quickstart scenario 5, and add to `pkg/tests/api/workloadidentity/disclosure_test.go` that the reference ID from a response finds the failed check in the history (depends on T105, T106)

**Checkpoint**: Failures can be diagnosed from the log and the _Exchanges_ tab.

---

## Phase 9: User Story 7 - Find out which pipeline run did what (Priority: P3)

**Goal**: Any change made with a workload token can be traced to a repository and run, and no log holds a token.

**Independent Test**: Delete a dashboard with a workload token, then trace the request log entry to the exchange. Quickstart scenario 7.

### Tests for User Story 7

- [X] T109 [P] [US7] Write tests in `pkg/services/contexthandler/contexthandler_test.go` and `pkg/middleware/loggermw/logger_test.go`: the three request log keys, one line for a claim with a newline, successful mutating requests logged with `router_logging` off, and no change for other identities
- [X] T110 [P] [US7] Write `TestIntegrationWorkloadIdentitySecrecy` in `pkg/tests/api/workloadidentity/secrecy_test.go`: after successful, failed, checked and gRPC uses, no presented or issued token or signature is in captured logs, any table or recorded audit events

### Implementation for User Story 7

- [X] T111 [US7] Add `workloadTokenId`, `workloadPolicyUid` and `workloadAttribution` to the request logger in `pkg/services/contexthandler/contexthandler.go`, using the sanitising helper from T046 (depends on T109)
- [X] T112 [US7] Always log successful `POST`, `PUT`, `PATCH` and `DELETE` requests made with a workload token in `pkg/middleware/loggermw/logger.go` (depends on T109)
- [X] T113 [P] [US7] Call `AuditRecorder` for each event in contracts/configuration-and-telemetry.md from `pkg/services/workloadidentity/workloadidentityimpl/service.go` and `pkg/services/workloadidentity/exchange/exchange.go`, only after the change is committed, with tests in `pkg/services/workloadidentity/workloadidentityimpl/audit_test.go`
- [X] T114 [US7] Read `contribute/backend/instrumentation.md`, then add the metrics in contracts/configuration-and-telemetry.md with fixed label values in `pkg/services/workloadidentity/workloadidentityimpl/metrics.go`, registered on the injected registerer. Record them in the exchange, issuer, snapshot, history and authentication code, and test names, labels and duplicate registration in `metrics_test.go` (after T113, which changes the same files)
- [X] T115 [US7] Run T110 and quickstart scenario 7, and assert in `pkg/tests/api/workloadidentity/secrecy_test.go` that the logged token ID finds the matching success in the history (depends on T111, T112, T113, T114)

**Checkpoint**: All user stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T116 [P] Write `TestIntegrationWorkloadIdentityFeatureOff` for quickstart scenario 8 step 2 and FR-057 in `pkg/tests/api/workloadidentity/feature_off_test.go`
- [X] T117 [P] Write a benchmark comparing `glsa_` and `glwi_` authentication time and database queries in `pkg/tests/api/workloadidentity/bench_test.go`, then run the 2,000 requests per second comparison in quickstart scenario 9 and put the result in the PR description (SC-004)
- [X] T118 [P] Read `docs/AGENTS.md`, then write the setup guides, role mapping advice, direct-permission warning (FR-015), revocation, ambiguity and troubleshooting in `docs/sources/administration/service-accounts/workload-identity.md`, and link it from `docs/sources/administration/service-accounts/_index.md`
- [X] T119 [P] Document the exchange and management APIs in `docs/sources/developer-resources/api-reference/http-api/api-legacy/workload_identity.md`, and link it from `_index.md` there
- [X] T120 [P] Document the settings, per-server limits, private CA options, Zanzana limits and the requirement to upgrade every separately deployed service before enabling the toggle in `docs/sources/setup-grafana/configure-grafana/_index.md`
- [X] T121 Compare the parameter names, metric names and presets in `specs/001-workload-identity/contracts/` with the PRD (R18). The PRD is not in the repository, so if it is unavailable, list the unconfirmed names in the PR description as blocking publication of the exchange contract
- [X] T122 Run `make gen-go`, `make gen-feature-toggles`, `make openapi3-gen`, `pnpm generate-apis` and `make i18n-extract`, and confirm that generated files such as `public/openapi3.json` have no further changes
- [X] T123 Run the automated checks in `specs/001-workload-identity/quickstart.md`, including PostgreSQL and MySQL integration tests, `make lint-go`, `pnpm lint` and `pnpm typecheck`, and fix what fails
- [X] T124 Review the whole change against FR-016 to FR-021, FR-029 to FR-037 and FR-048 with the `security-review` skill, starting at `pkg/services/workloadidentity/`. Put the residual issuer-probing exposure (plan Risks, item 5) in the PR description for security to accept or reject
- [X] T125 Walk through all scenarios in `specs/001-workload-identity/quickstart.md`, including the upgrade from the previous version in scenario 8 step 1, and report any that could not be run (depends on T123)

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup and blocks all stories. 2A and 2B can proceed in parallel; 2C needs 2B.
- **User stories (Phases 3 to 9)**: Depend on Foundational and on the stories below.
- **Polish (Phase 10)**: Depends on the stories being released. T116 and T117 need only User Stories 1 and 2.

### User story dependencies

```text
Foundational ──> US1 (P1) ──┬──> US2 (P1) ──> US3 (P2) ──> frontend tasks of US4, US5 and US6
                            ├──> US4 backend (P2)
                            ├──> US5 backend (P2)
                            └──> US6 backend (P2) ──> US7 (P3)
```

- **US1**: Needs only Foundational. Every other story needs its exchange.
- **US2**: Needs US1 for tokens to revoke.
- **US3**: Needs US1 for policies, and US2 for the settings, enable and disable routes.
- **US4, US5, US6 backends**: Need US1. They share `exchange.go` and `validate.go`, so coordinate or merge them in order. The parts that change Check policy (`check.go`: T088, T096, T106) also need T070 from US3.
- **T089 and T097** need T080; **T107** needs T078 and T081.
- **US7**: Needs US1. Tracing a token ID to the history (T115) needs US6.

### Within each story

- Tests first, then the smallest packages (`policy`, `issuer`), then `exchange` and the store, then API routes, then frontend.
- A `verify` task closes the story by running its integration tests.

### Pull requests

Backend and frontend are separate, as in the plan's Delivery table. Each PR leaves the feature off.

| Plan PR                                 | Tasks                                                                                                      |
| --------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| 1. Backend: role binding                | T006 to T018                                                                                               |
| 2. Backend: foundation                  | T001 to T005, T019 to T031, T055, T056, T059 to T062                                                       |
| 3. Backend: policies and issuers        | US1 policy, issuer and management tasks; T063, T057, T064; US3 backend; T085, T087; T091, T094, T095       |
| 4. Backend: exchange and authentication | US1 exchange and authentication tasks; T058, T065, T066, T067; remaining backend tasks of US4, US5 and US6 |
| 5. Backend: observability               | US7, T116, T117                                                                                            |
| 6. Frontend                             | US3 frontend, T089, T097, T107                                                                             |
| 7. Documentation                        | T118 to T120                                                                                               |

PR 2 also carries the token format and snapshot, which the plan lists under PR 4, because both are foundational here. If work is merged in this PR order instead of story by story, T070 and its route move to PR 4, because they share evaluation code with the exchange.

**Release gate**: Do not enable the toggle in an environment until every service there that makes authorization calls runs PR 1.

---

## Parallel Examples

```bash
# Foundational, once T008 is done:
T012  Zanzana GetUserPermissions
T013  acimpl subject and cache clearing
T014  authenticatedBy in ID tokens

# User Story 1, all tests together, then the independent packages:
T032 T033 T034 T035 T036 T037 T038
T039 T040 T042 T045 T046 T053

# User Story 2: T055 T056 T057 T058, then T061 T062 T065
# User Story 3: T068 T073 T074, later T082 T083
# User Story 4: T085 T086
# User Story 5: T091 T092 T093
# User Story 6: T099 T100 T101
# User Story 7: T109 T110, then T113 alongside T111 and T112
```

---

## Implementation Strategy

### MVP first

1. Complete Phases 1 and 2. Merge and roll out role binding (2A) early, because it has the longest rollout.
2. Complete User Story 1 and validate it with quickstart scenario 1. This is the demonstrable MVP.
3. Complete User Story 2 before any real use. Without it, disabling and re-enabling a policy would revive issued tokens, and open Live connections would outlive revocation.

### Incremental delivery

1. **US1 + US2**: API-only release for design partners.
2. **US4 backend**: Kestrel's primary request, usable through the API.
3. **US5 and US6 backends**: Private issuers and diagnosis.
4. **US3 and the other frontend tasks**: Self-service setup.
5. **US7 and Polish**: Audit, metrics, documentation and release checks.

---

## Decisions Made While Generating Tasks

Nobody was available for questions, so these were decided here:

1. **Tests are included** although the spec does not ask for them by name, because `AGENTS.md` and the plan do.
2. **The revocation snapshot is foundational**, so authentication never exists in a form that skips it. User Story 2 adds the events that revoke tokens.
3. **The full address guard is in User Story 1**, not User Story 5, so issuer requests are never made without it.
4. **Both service account action lists outside the plan's file list** (`authz/rbac/mapper.go` and `authz/zanzana/common/translations.go`) are included in T020, because they list the existing service account actions.
5. **Fields not yet supported are refused** between stories, so no policy is saved with a rule that is silently ignored.
6. **The org switch UI is in User Story 3**, with the rest of the frontend. Its API is in User Story 2.
