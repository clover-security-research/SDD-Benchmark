---

description: "Task list for Workload Identity for Service Accounts (Keyless CI)"
---

# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md lists test files for every package, research R19 fixes the testing approach, the plan's security notes require cross-token confusion tests, and the repository rules (`AGENTS.md`) require tests for new functionality. Test tasks sit next to the code they cover; they do not have to be written first.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Backend: `pkg/services/workloadidentity/` (new) plus the existing packages listed in plan.md → Project Structure
- Frontend: `public/app/features/serviceaccounts/` (tasks marked **(frontend PR)** ship in a separate PR from backend tasks, per `AGENTS.md`)
- Design references: `R<n>` = decision in `specs/001-workload-identity/research.md`; `data-model.md` = `specs/001-workload-identity/data-model.md`; contracts are in `specs/001-workload-identity/contracts/`
- Field constraints are cited as `Entity.field` from data-model.md and are not repeated here

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, configuration and package skeleton

- [ ] T001 Add the `workloadIdentity` feature toggle (experimental, identity-access team owner, frontend-visible, off by default) to `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` to regenerate `pkg/services/featuremgmt/toggles_gen.*` and the generated frontend toggle types (R16)
- [ ] T002 [P] Add the `[auth.workload_identity]` settings (keys, defaults, bounds and out-of-range fallback per `contracts/configuration.md`) in `pkg/setting/setting_workload_identity.go`, read them from `pkg/setting/setting.go`, and cover parsing and bounds in `pkg/setting/setting_workload_identity_test.go`
- [ ] T003 [P] Add the `[auth.workload_identity]` section with comments exactly as in `contracts/configuration.md` to `conf/defaults.ini` and (commented out) to `conf/sample.ini`
- [ ] T004 [P] Create the package root `pkg/services/workloadidentity/workloadidentity.go` with the `Service` and `Store` interfaces and the package's `errutil` errors (not found, duplicate name, policy limit, validation, disabled), following the layout of `pkg/services/signingkeys/signingkeys.go` (R1)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, models, permissions and wiring that every user story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Define `TrustPolicy`, `Condition`, `ExchangeRecord`, the issuer kind, operator and outcome constants, and the create/update/list commands and DTOs in `pkg/services/workloadidentity/models.go`, with fields and types per data-model.md `Trust policy.id`, `Trust policy.uid`, `Trust policy.org_id`, `Trust policy.service_account_id`, `Trust policy.name`, `Trust policy.enabled`, `Trust policy.issuer_kind`, `Trust policy.issuer`, `Trust policy.audience`, `Trust policy.conditions`, `Trust policy.role_mapping`, `Trust policy.max_lifetime_seconds`, `Trust policy.jwks`, `Trust policy.created_by`, `Trust policy.created`, `Trust policy.updated`; `Condition.claim`, `Condition.operator`, `Condition.value`, `Condition.values`; and `Exchange record.id`, `Exchange record.org_id`, `Exchange record.service_account_id`, `Exchange record.policy_id`, `Exchange record.policy_name`, `Exchange record.outcome`, `Exchange record.reason`, `Exchange record.verified`, `Exchange record.issuer`, `Exchange record.subject`, `Exchange record.claims`, `Exchange record.claims_truncated`, `Exchange record.token_id`, `Exchange record.role`, `Exchange record.expires_at`, `Exchange record.created`; JSON names per the trust policy and history objects in `contracts/trust-policy-api.md`
- [ ] T006 Create the xorm migrations for tables `workload_identity_trust_policy` and `workload_identity_exchange` in `pkg/services/sqlstore/migrations/workloadidentity/migrations.go`, with every column, type, nullability, default and index exactly as in data-model.md sections "Trust policy" (all `Trust policy.*` columns and its four indexes) and "Exchange record" (all `Exchange record.*` columns and its two indexes)
- [ ] T007 [P] Add the action constants `serviceaccounts.trustpolicies:read` and `serviceaccounts.trustpolicies:write` to `pkg/services/serviceaccounts/models.go` (data-model.md "Permissions")
- [ ] T008 [P] Add the read action to `fixed:serviceaccounts:reader` and the write action to `fixed:serviceaccounts:writer` in `pkg/services/serviceaccounts/manager/roles.go` (depends on T007)
- [ ] T009 [P] Add the read action to the `Edit` and `Admin` level action lists and the write action to the `Admin` level (and to the matching `serviceaccounts:edit` / `serviceaccounts:admin` action sets) in `pkg/services/accesscontrol/ossaccesscontrol/service_account.go`, updating its existing tests (depends on T007; R15)
- [ ] T010 Add a code migration in `pkg/services/sqlstore/migrations/accesscontrol/trust_policy_actions_migration.go` that grants the read action to managed roles holding `serviceaccounts:read` and the write action to managed roles holding `serviceaccounts:delete` on a `serviceaccounts:id:` scope, modelled on `service_account_action_set_migration.go`, idempotent (R15)
- [ ] T011 Register the migrations from T006 and T010 in `pkg/services/sqlstore/migrations/migrations.go` and regenerate the golden file with `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden` (`pkg/services/sqlstore/migrations/testdata/migration_ids.txt`)
- [ ] T012 [P] Add `TestIntegrationTrustPolicyActionsMigration` in `pkg/services/sqlstore/migrations/accesscontrol/test/trust_policy_actions_migration_test.go` covering Edit-level, Admin-level, unrelated roles and a second run (depends on T010)
- [ ] T013 Implement the SQL store in `pkg/services/workloadidentity/database/store.go` with parameterised queries only: policy create (count and insert in one transaction against the limit in data-model.md "Trust policy" validation), get/update/delete keyed by `(org_id, service_account_id, uid)` together, list by service account, the exchange candidate lookup (enabled policies with issuer exactly equal to the given string, joined to a non-disabled service account `user` row, optionally restricted to a service account UID, optionally excluding a set of org IDs; R8 step 3), and exchange record insert, list newest-first with a limit, get by `(org_id, service_account_id, id)`, and trim by retention pool (R13). Map duplicate `(service_account_id, name)` to the duplicate-name error
- [ ] T014 Add `TestIntegrationWorkloadIdentity*` store tests in `pkg/services/workloadidentity/database/store_test.go`: CRUD, 20-policy limit under concurrent inserts, duplicate name, cross-org and cross-account lookups returning not found, candidate lookup excluding disabled policies, disabled or deleted service accounts and excluded orgs, record list ordering and trim pools (follow the short-mode guard in `contribute/backend/style-guide.md`)
- [ ] T015 [P] Add deletes for `workload_identity_trust_policy` and `workload_identity_exchange` to `ServiceAccountDeletions` in `pkg/services/serviceaccounts/database/store.go` and extend its test so deleting a service account removes both (R6, FR-036)
- [ ] T016 [P] Create the test issuer helper in `pkg/services/workloadidentity/witest/issuer.go`: an `httptest.NewTLSServer` serving `/.well-known/openid-configuration` and a JWKS, with functions to mint tokens with arbitrary claims, header and algorithm, rotate the key, count fetches, and misbehave (wrong `issuer` in discovery, redirect, non-200, oversized body)
- [ ] T017 [P] Create the fake `Service` in `pkg/services/workloadidentity/witest/fake.go` for use by other packages' tests
- [ ] T018 Create the service skeleton and Wire provider in `pkg/services/workloadidentity/wiimpl/service.go` (dependencies: `setting.Cfg`, `featuremgmt.FeatureToggles`, store, `signingkeys.Service`, `serviceaccounts.Service`, `kvstore.KVStore`, `httpclient.Provider`, `accesscontrol`, `routing.RouteRegister`, `prometheus.Registerer`), add the providers and interface bindings to `pkg/server/wire.go`, and run `make gen-go` to regenerate `pkg/server/wire_gen.go`

**Checkpoint**: Tables, store, permissions and DI exist; the feature is inert. User stories can start.

---

## Phase 3: User Story 1 - A workload calls Grafana without a stored credential (Priority: P1) 🎯 MVP

**Goal**: A workload posts its platform token to the exchange endpoint, receives a `glwi_` workload token for the service account whose policy it satisfies, and uses it as that service account in that org only.

**Independent Test**: Seed one trust policy (through the store or `witest`) for the test issuer, exchange a token that satisfies it, and call an API with the result (quickstart.md Scenario 1). Expired, unsigned, wrongly signed and cross-org uses are refused.

### Implementation for User Story 1

- [ ] T019 [P] [US1] Implement the outbound fetch rules in `pkg/services/workloadidentity/issuer/discovery.go`: client from `httpclient.Provider`, HTTPS only for the issuer and `jwks_uri`, no redirects, 10 s timeout, 1 MiB cap, link-local/multicast/unspecified addresses refused at dial time, discovery `issuer` must equal the requested issuer exactly; return a structured error carrying step (`discovery`, `issuer_mismatch`, `keys`), status and the first 2 KiB of the body (R9, FR-027, FR-028)
- [ ] T020 [US1] Implement `KeyProvider` in `pkg/services/workloadidentity/issuer/provider.go`: in-process cache with the fields of data-model.md `Issuer key cache.issuer`, `Issuer key cache.metadata`, `Issuer key cache.keys`, `Issuer key cache.fetchedAt`, TTL from `jwks_cache_ttl`, built-in JWKS locations for the GitHub Actions and GitLab.com issuers, discovery through T019 for all others, concurrent fetches for one issuer collapsed; never accepts pasted keys (R9, FR-029)
- [ ] T021 [P] [US1] Implement condition evaluation in `pkg/services/workloadidentity/wiimpl/conditions.go` for the operators of data-model.md `Condition.operator` against `Condition.claim`, `Condition.value` and `Condition.values`, with the semantics of R10 (string/boolean/integer claims only, whole-string case-sensitive glob with only `*` and `?`, via `gobwas/glob` with other metacharacters quoted), returning for each check the expected and actual value
- [ ] T022 [P] [US1] Implement workload token signing and verification in `pkg/services/workloadidentity/wiimpl/token.go` per `contracts/workload-token.md`: `glwi_` + ES256 JWS from `signingkeys.Service.GetOrCreatePrivateKey("workload-identity", ES256)`, header and claims as listed, `attr` values limited to 256 characters; verifier requires all of prefix, `alg`, `typ`, `kid` prefix, `iss`, `aud` and `nbf`..`exp`, and holds public keys in an in-process map by `kid` filled from `GetJWKS` with at most one reload per 30 s on an unknown `kid` (R2, R3, FR-034)
- [ ] T023 [P] [US1] Implement the rate limiters in `pkg/services/workloadidentity/wiimpl/ratelimit.go`: `golang.org/x/time/rate` limiters keyed by a hash of issuer and subject, and separately by client IP for requests that fail before or at verification, in a size-bounded expiring map, rate from `exchange_rate_limit_per_minute` (R12, FR-026)
- [ ] T024 [P] [US1] Define and register the four metrics of `contracts/configuration.md` in `pkg/services/workloadidentity/wiimpl/metrics.go` with label values from fixed sets only; read `contribute/backend/instrumentation.md` first and follow its naming and registration rules (R17, FR-047)
- [ ] T025 [US1] Implement the exchange flow in `pkg/services/workloadidentity/wiimpl/exchange.go` in the fixed order of R8: unverified parse allowing only the asymmetric algorithms listed there; candidate lookup through the store, failing with `issuer is not trusted` and no outbound call when empty (FR-020); signature verification per candidate with the issuer `KeyProvider`; `exp`/`nbf`/`iat` with 60 s leeway; issuer+subject rate limit; audience (string or list, exact) and conditions; most-specific match with the R8 tie-break; role = the service account's own role (never server admin); lifetime = `min(policy max, instance ceiling, requested)` (R11, FR-022); sign; one `workloadidentity` log line with the fields in `contracts/configuration.md` and no token; update metrics. Verification failures return only `token verification failed: <reason>`; a verified non-match returns `no trust policy matched (N evaluated)` (depends on T013, T020–T024)
- [ ] T026 [US1] Implement `POST /api/workload-identity/token` in `pkg/services/workloadidentity/wiapi/exchange.go` per `contracts/token-exchange.md`: form parsing with 64 KiB body and 16 KiB token caps, parameter validation → `invalid_request`, ignore any `Authorization` header or session cookie, OAuth error JSON, `Cache-Control: no-store`, `429` + `Retry-After`, `403 access_denied` when `[auth.workload_identity] enabled` is false; register the route without authentication and only when the `workloadIdentity` toggle is on; add swagger annotations (R7)
- [ ] T027 [P] [US1] Add `WorkloadIdentityAuthModule = "workload-identity"` to `pkg/services/login/authinfo.go` and the `ClientWorkloadIdentity` name to `pkg/services/authn/authn.go`
- [ ] T028 [US1] Implement the authn client and its role hook in `pkg/services/authn/clients/workload_identity.go` (constants in `pkg/services/authn/clients/constants.go`): priority 25; `Test` true only for bearer or `api_key` basic credentials starting with `glwi_`; `Authenticate` returns unauthorized when the toggle or `enabled` is off, verifies through T022, rejects `r.OrgID` that is non-zero and differs from the token's org and otherwise sets it (R4, FR-032), and returns a service-account identity with `AuthenticatedBy` from T027 and `ClientParams{FetchSyncedUser: true, SyncPermissions: true}`; the hook sets `OrgRoles[orgID]` to the lower of the token role and the loaded account role and forces `IsGrafanaAdmin=false`, only for identities from this client (R3, R5)
- [ ] T029 [US1] Make `Test` in `pkg/services/authn/clients/api_key.go` return false for credentials starting with `glwi_` (next to the existing local access policy prefix check) so a rejected workload token never falls through to another client, and extend `pkg/services/authn/clients/api_key_test.go`
- [ ] T030 [US1] Register the client and the post-auth hook at priority 105 (after `FetchSyncedUserHook`, before `SyncPermissionsHook`) in `pkg/services/authn/authnimpl/registration.go` and update `pkg/services/authn/authnimpl/registration_test.go`; re-run `make gen-go` if the provider signature changes
- [ ] T031 [US1] Carry the token ID, policy UID and `attr` values on the identity (`pkg/services/authn/identity.go`) and add `wiTokenId`, `wiPolicy` and the `wi`-prefixed attribution fields to the request logger in `pkg/services/contexthandler/contexthandler.go`, next to `saTokenId` (FR-035, `contracts/workload-token.md` "Resulting identity")

### Tests for User Story 1

- [ ] T032 [P] [US1] Tests in `pkg/services/workloadidentity/issuer/provider_test.go` and `pkg/services/workloadidentity/issuer/discovery_test.go` using `witest` and `testing/synctest`: TTL expiry, collapsed concurrent fetches, built-in locations bypass discovery, issuer mismatch, HTTP issuer or `jwks_uri` refused, redirect not followed, oversized body, link-local address refused, private/loopback allowed
- [ ] T033 [P] [US1] Table tests in `pkg/services/workloadidentity/wiimpl/conditions_test.go` for every operator and claim type in R10, including missing claims, arrays, objects, non-integer numbers and glob metacharacter quoting
- [ ] T034 [P] [US1] Tests in `pkg/services/workloadidentity/wiimpl/token_test.go`: round trip, expiry and `nbf` with `testing/synctest`, and rejection of each altered element (prefix, `alg` including `none` and HS256, `typ`, `kid` prefix, `iss`, `aud`, signature), plus a token signed by the instance under a different key prefix
- [ ] T035 [P] [US1] Tests in `pkg/services/workloadidentity/wiimpl/ratelimit_test.go` with `testing/synctest`: allowance per issuer+subject, window recovery, map bound, and that unverified requests count against the IP limiter only
- [ ] T036 [US1] Tests in `pkg/services/workloadidentity/wiimpl/exchange_test.go` covering spec US1 acceptance scenarios 1, 3, 4 and 7 and the edge cases: audience as a list, unknown issuer makes no fetch (assert the `witest` fetch count), unsigned/HS256/wrong-key/expired/not-yet-valid tokens with 60 s leeway, most-specific match and tie-break, requested lifetime above the maximum reduced, lowered instance ceiling applied, forged tokens not consuming the subject's allowance, verification failures containing no policy, service account or org text, and no token in captured log output
- [ ] T037 [P] [US1] Handler tests in `pkg/services/workloadidentity/wiapi/exchange_test.go` for every row of the error table in `contracts/token-exchange.md`, the success body and headers, ignored `Authorization` header, size caps, `404` with the toggle off and `403` with `enabled = false`
- [ ] T038 [US1] `TestWorkloadIdentity*` tests in `pkg/services/authn/clients/workload_identity_test.go`: `Test` matching, bearer and basic forms, toggle or setting off → unauthorized, org mismatch through header/query/namespace → 401 and same org or none → success (SC-006), expired token, disabled and deleted service account rejected by the existing hooks, role hook lowering and never raising, `IsGrafanaAdmin` false, and cross-token confusion in both directions (an ID token or other instance-signed token presented to this client; a `glwi_` token presented to the API key, JWT and ID-token verifiers)
- [ ] T039 [US1] Add a test in `pkg/services/authn/authnimpl/service_test.go` that authenticates one request with a service-account token and one with a workload token against counting fakes and asserts the workload token makes no API key lookup and no additional store call (FR-033, SC-005)

**Checkpoint**: Quickstart Scenario 1 passes with a seeded policy. This is the MVP backend.

---

## Phase 4: User Story 2 - A service account manager sets up trust without an org admin (Priority: P1)

**Goal**: Anyone with Admin on a service account can create, edit, disable, enable and delete its trust policies through the API and the UI; viewers can only see them.

**Independent Test**: As an Editor with Admin on one service account, create, edit, disable and delete a policy; confirm the same user gets `403`/`404` on another service account (quickstart.md Scenario 2).

### Implementation for User Story 2 (backend)

- [ ] T040 [US2] Implement save-time validation in `pkg/services/workloadidentity/wiimpl/service.go` (with the shared-issuer rule in `pkg/services/workloadidentity/wiimpl/conditions.go`) per data-model.md "Trust policy" validation for `Trust policy.name`, `Trust policy.issuer_kind`, `Trust policy.issuer`, `Trust policy.audience` (default `AppURL` when omitted), `Trust policy.conditions` with `Condition.claim`, `Condition.operator`, `Condition.value`, `Condition.values`, and `Trust policy.max_lifetime_seconds` (upper bound = `max_token_lifetime`); apply the shared-issuer rule of R10 by issuer host regardless of `issuer_kind` (FR-009); error messages name the field and the rule, using the exact limit and shared-issuer texts in `contracts/trust-policy-api.md`
- [ ] T041 [US2] Implement policy create, get, list, update (including enable/disable) and delete in `pkg/services/workloadidentity/wiimpl/service.go`: confirm the service account exists in the caller's org and is a service account, set `Trust policy.uid` with `util.GenerateShortUID`, `Trust policy.org_id` from the service account, `Trust policy.created_by` from the caller, and `Trust policy.created` / `Trust policy.updated` on every write (data-model.md "Trust policy"; FR-001, FR-003, FR-044)
- [ ] T042 [US2] Implement the five policy CRUD routes of `contracts/trust-policy-api.md` in `pkg/services/workloadidentity/wiapi/api.go` with `accesscontrol.Middleware`, the read/write actions on `serviceaccounts.ScopeID`, the existing service-account UID-to-ID resolver, status codes from the contract (`201`, `400`, `403`, `404`, `409`), swagger annotations, and registration only when the toggle is on (R15)
- [ ] T043 [P] [US2] Add `workloadIdentity: { enabled, maxTokenLifetimeSeconds, defaultAudience }` to `pkg/api/dtos/frontend_settings.go` and populate it in `pkg/api/frontendsettings/frontendsettings.go`, with a case in `pkg/api/frontendsettings/frontendsettings_test.go`

### Tests for User Story 2 (backend)

- [ ] T044 [P] [US2] Validation tests in `pkg/services/workloadidentity/wiimpl/service_test.go`: each rule in data-model.md "Trust policy" validation and "Condition", the 20-policy limit message, lifetime above the ceiling, fixed issuers for `github`/`gitlab`, and the shared-issuer rule table from R10 (`kestrel/*` and `repo:kestrel/app:*` pass; `*`, `*/*`, `kestrel*`, no condition, non-identifying claim fail; host case, trailing slash and default port; shared host entered under the `oidc` kind)
- [ ] T045 [P] [US2] API tests in `pkg/services/workloadidentity/wiapi/api_test.go` using the service-account API test helpers: Admin-level user can write, Edit-level user can read but gets `403` on write, user without access gets `403`, policy UID under another service account or org gets `404` (spec US2 scenarios 3 and 4), duplicate name `409`, routes absent with the toggle off
- [ ] T046 [US2] Add an exchange test in `pkg/services/workloadidentity/wiimpl/exchange_test.go` that a policy disabled or deleted through the service is no longer matched by the next exchange (spec US2 scenario 5, SC-007)

### Implementation for User Story 2 (frontend PR)

- [ ] T047 [P] [US2] **(frontend PR)** Add TypeScript types for the trust policy, condition, check and history objects of `contracts/trust-policy-api.md` in `public/app/features/serviceaccounts/workloadidentity/types.ts`, and the `workloadIdentity` settings field in `packages/grafana-data/src/types/config.ts` and `packages/grafana-runtime/src/config.ts`
- [ ] T048 [US2] **(frontend PR)** Create the RTK Query slice with `createBaseQuery` in `public/app/features/serviceaccounts/workloadidentity/api.ts` (policy list/get/create/update/delete with cache tags) and register its reducer and middleware in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts` (R18)
- [ ] T049 [P] [US2] **(frontend PR)** Define the issuer presets (kind, fixed or editable issuer, suggested conditions per FR-005) in `public/app/features/serviceaccounts/workloadidentity/presets.ts`
- [ ] T050 [US2] **(frontend PR)** Add `TabsBar` tabs `Tokens`, `Trust policies`, `Exchanges` to `public/app/features/serviceaccounts/ServiceAccountPage.tsx`, showing the last two only when the `workloadIdentity` toggle is on, `config.workloadIdentity.enabled` is true and the user holds `serviceaccounts.trustpolicies:read`; keep the existing tokens content under `Tokens`
- [ ] T051 [US2] **(frontend PR)** Build `public/app/features/serviceaccounts/workloadidentity/TrustPoliciesTab.tsx`: policy table (name, issuer kind, issuer, conditions summary, enabled), add/edit/delete and enable/disable controls rendered only with the write action, delete confirmation, server error display; strings through `@grafana/i18n`, styles with `useStyles2`
- [ ] T052 [US2] **(frontend PR)** Build `public/app/features/serviceaccounts/workloadidentity/TrustPolicyForm.tsx` with `react-hook-form`: preset picker, issuer and audience pre-filled (audience from `config.workloadIdentity.defaultAudience`), conditions editor with the three operators, suggested conditions from T049, maximum lifetime bounded by `maxTokenLifetimeSeconds`, a preview of the conditions that will be enforced, and server validation messages shown on the field they name
- [ ] T053 [P] [US2] **(frontend PR)** Tests following the `frontend-testing-strategy` skill in `public/app/features/serviceaccounts/workloadidentity/TrustPoliciesTab.test.tsx`, `public/app/features/serviceaccounts/workloadidentity/TrustPolicyForm.test.tsx` and `public/app/features/serviceaccounts/ServiceAccountPage.test.tsx`: GitHub preset pre-fill and preview (spec US2 scenario 1), read-only user sees policies without controls, limit and shared-issuer errors displayed, tabs hidden with the toggle off

**Checkpoint**: Quickstart Scenarios 1 and 2 pass end to end without seeding.

---

## Phase 5: User Story 3 - A pipeline author fixes a failed exchange from the pipeline log (Priority: P2)

**Goal**: A verified token that matches nothing gets a description naming each evaluated policy and each failed check; unverified tokens get nothing but the verification reason.

**Independent Test**: Present a validly signed token whose `repository` differs from the policy's condition; the `error_description` names the policy, service account, org ID and name, the claim, expected and actual values (quickstart.md Scenario 3).

- [ ] T054 [US3] Extend `pkg/services/workloadidentity/wiimpl/exchange.go` to return, for a verified non-match, the per-policy failed checks (audience and conditions) together with policy name, service account name, org ID and org name, for at most 10 policies ordered by fewest failed checks, with the count of the rest; include only policies whose own key source verified the token (R8, R13, FR-024)
- [ ] T055 [US3] Format the `invalid_grant` description in `pkg/services/workloadidentity/wiapi/exchange.go` exactly as in `contracts/token-exchange.md` "No policy matched": JSON string quoting, `got nothing` for a missing claim, `expected glob`, `expected one of [...]`, `and N more`
- [ ] T056 [US3] Tests in `pkg/services/workloadidentity/wiimpl/exchange_test.go` and `pkg/services/workloadidentity/wiapi/exchange_test.go`: spec US3 scenarios 1 to 3 (with `service_account` only that account's policies are evaluated and listed), a golden description for the contract example, the 10-policy cap and ordering, and that signature, expiry and not-yet-valid failures contain no policy, service account or org names even when matching policies exist

**Checkpoint**: Quickstart Scenario 3 passes.

---

## Phase 6: User Story 4 - Trusting private and self-hosted issuers (Priority: P2)

**Goal**: Internal issuers can be checked from the UI, clusters Grafana cannot reach work with a pasted key set bound to one policy, and key rotation needs no action.

**Independent Test**: Run Check issuer against a reachable and an unreachable issuer; exchange with a pasted key set and an unresolvable issuer; rotate the test issuer's key and exchange again (quickstart.md Scenario 4).

- [ ] T057 [US4] Add the unknown-`kid` refresh to `pkg/services/workloadidentity/issuer/provider.go`: one refresh per issuer per 30 s tracked in data-model.md `Issuer key cache.lastRefreshAttempt`, concurrent refreshes collapsed, later unknown-key tokens in the window fail without a fetch; count failures in `grafana_workload_identity_issuer_fetch_errors_total` (R9, FR-029, SC-008)
- [ ] T058 [US4] Validate pasted key sets on save in `pkg/services/workloadidentity/wiimpl/service.go` per data-model.md `Trust policy.jwks` (and the `kubernetes` rule in `Trust policy.issuer`); reject private or symmetric key material without storing or logging it (FR-030)
- [ ] T059 [US4] Make per-candidate verification in `pkg/services/workloadidentity/wiimpl/exchange.go` use the policy's own key source: a policy with `Trust policy.jwks` is verified only with those keys and makes no outbound call; a policy without is verified only with fetched keys; pasted keys never enter the issuer cache; candidates the token does not verify for are dropped before evaluation, description and recording (R8 step 4, R9, FR-019)
- [ ] T060 [US4] Implement Check issuer in `pkg/services/workloadidentity/wiimpl/check.go` and the `POST .../trust-policies/check-issuer` route (write action) in `pkg/services/workloadidentity/wiapi/api.go` per `contracts/trust-policy-api.md` "Check issuer": same fetch rules as T019, cache neither read nor filled, failure body returned as size-limited text (R14, FR-040)
- [ ] T061 [P] [US4] Tests in `pkg/services/workloadidentity/issuer/provider_test.go` with `testing/synctest`: rotation succeeds on the first new-`kid` token, a second unknown `kid` within 30 s makes no fetch, a fetch is allowed again after the window
- [ ] T062 [P] [US4] Tests in `pkg/services/workloadidentity/wiimpl/service_test.go` for `Trust policy.jwks` validation: non-`kubernetes` kind, zero and too many keys, oversize, RSA private key, `oct` key, short RSA, unsupported curve
- [ ] T063 [US4] Tests in `pkg/services/workloadidentity/wiimpl/exchange_test.go`: pasted keys with an unresolvable issuer succeed with zero fetches; with two policies on one issuer where only one has pasted keys, a token signed by the pasted key never matches, is described for or is recorded against the other (spec edge case); a conditionless `gitlab_self_managed` policy matches any valid token with its audience (spec US4 scenario 3)
- [ ] T064 [P] [US4] Tests for Check issuer in `pkg/services/workloadidentity/wiimpl/check_test.go` and `pkg/services/workloadidentity/wiapi/api_test.go`: reachable issuer, each failure `step`, 2 KiB truncation, built-in issuer omits `metadata`, cache untouched, `403` without the write action
- [ ] T065 [US4] **(frontend PR)** Add the `checkIssuer` mutation to `public/app/features/serviceaccounts/workloadidentity/api.ts`, build `public/app/features/serviceaccounts/workloadidentity/CheckIssuerModal.tsx` (metadata and keys, or step, status and the response body rendered as plain text), and add the Check issuer button and the pasted key set field (Kubernetes preset only) to `public/app/features/serviceaccounts/workloadidentity/TrustPolicyForm.tsx`
- [ ] T066 [P] [US4] **(frontend PR)** Tests in `public/app/features/serviceaccounts/workloadidentity/CheckIssuerModal.test.tsx`: success view, failure view, and that an HTML response body is shown as text

**Checkpoint**: Quickstart Scenario 4 passes.

---

## Phase 7: User Story 5 - One service account, different access per job (Priority: P3)

**Goal**: A policy's role mapping lowers the role a token carries, never above the service account's own role.

**Independent Test**: Service account role Admin, mapping `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`; exchange for both refs and compare returned and enforced roles (quickstart.md Scenario 5).

- [ ] T067 [P] [US5] Implement role mapping in `pkg/services/workloadidentity/wiimpl/rolemapping.go` with `util.SearchJSONForStringAttr` over the verified claims: empty result or missing path → the service account's role; `Viewer`/`Editor`/`Admin` → the lower of mapped and account role; anything else (including `GrafanaAdmin` and `None`) → an error naming the policy and value; plus a compile check used on save (R11, FR-010, FR-023)
- [ ] T068 [US5] Call the compile check for data-model.md `Trust policy.role_mapping` in the validation in `pkg/services/workloadidentity/wiimpl/service.go`, and apply the mapping in `pkg/services/workloadidentity/wiimpl/exchange.go`, returning `invalid_grant` with the text in `contracts/token-exchange.md` "Role mapping" when it fails
- [ ] T069 [P] [US5] Tests in `pkg/services/workloadidentity/wiimpl/rolemapping_test.go` and `pkg/services/workloadidentity/wiimpl/exchange_test.go` for spec US5 scenarios 1 to 5, and in `pkg/services/authn/clients/workload_identity_test.go` that a token issued as Admin is evaluated as Viewer after the account's role is lowered and that a Viewer token on an Admin account stays Viewer
- [ ] T070 [US5] **(frontend PR)** Add the role mapping field with help text (result is limited to the service account's role; permissions granted directly to the service account still apply) to `public/app/features/serviceaccounts/workloadidentity/TrustPolicyForm.tsx` and cover it in `public/app/features/serviceaccounts/workloadidentity/TrustPolicyForm.test.tsx`

**Checkpoint**: Quickstart Scenario 5 passes (the "failed entry in the history" step needs User Story 6).

---

## Phase 8: User Story 6 - Reviewing exchange history and testing a policy (Priority: P3)

**Goal**: Each service account shows its recent exchanges, and Check policy explains a pasted token or past exchange against one policy without issuing anything.

**Independent Test**: One successful and one failed exchange appear with the listed details; Check policy on the failed one shows the per-condition result and the history does not grow (quickstart.md Scenario 6).

- [ ] T071 [US6] Record exchanges from `pkg/services/workloadidentity/wiimpl/exchange.go` per R13 using the columns of data-model.md "Exchange record": one row per evaluated policy (at most 10 on failure), `Exchange record.policy_name` copied, `Exchange record.verified`, `Exchange record.claims` with `Exchange record.claims_truncated` (keep standard and condition-referenced claims when over the cap), and `Exchange record.token_id`, `Exchange record.role`, `Exchange record.expires_at` on success only, plus role-mapping failures with their reason; unverified attempts only when the request names a service account, with null `Exchange record.policy_id`, limited to 10 rows per service account per minute; never the presented or issued token (FR-038, FR-039)
- [ ] T072 [US6] Implement `GET /api/serviceaccounts/:serviceAccountId/exchanges` (read action) in `pkg/services/workloadidentity/wiapi/api.go` and its service method in `pkg/services/workloadidentity/wiimpl/service.go`, returning the newest `exchange_history_size` rows in the shape of `contracts/trust-policy-api.md` "Exchange history"
- [ ] T073 [P] [US6] Implement history trimming in `pkg/services/workloadidentity/wiimpl/cleanup.go` (per service account: newest `exchange_history_size` successes, newest `exchange_history_size` verified failures, newest 50 unverified rows; R13) and call it from `clean` in `pkg/services/cleanup/cleanup.go`, skipping when the feature is off
- [ ] T074 [US6] Implement Check policy in `pkg/services/workloadidentity/wiimpl/check.go` and `POST .../trust-policies/:policyUid/check` (write action) in `pkg/services/workloadidentity/wiapi/api.go` per `contracts/trust-policy-api.md` "Check policy": exactly one of `token` or `exchangeId`, the history entry loaded by org, service account and ID together, verification result for pasted tokens using the policy's own key source, audience, per-condition and role results; issues nothing, records nothing, and neither stores nor logs the token (R14, FR-041)
- [ ] T075 [P] [US6] Tests in `pkg/services/workloadidentity/wiimpl/exchange_test.go` and `pkg/services/workloadidentity/wiimpl/cleanup_test.go`: rows written for success, verified failure and named-account unverified attempts; no row for unverified attempts without a named account; the per-minute cap on unverified rows; claims truncation; no stored column contains the presented or issued token; a flood of verified failures or forged tokens leaves successes in place after trimming (spec edge case)
- [ ] T076 [P] [US6] Tests in `pkg/services/workloadidentity/wiimpl/check_test.go` and `pkg/services/workloadidentity/wiapi/api_test.go`: history entry and pasted-token modes, both or neither input → `400`, entry of another service account → `404`, exchange count unchanged after a check, token absent from captured logs, history readable with the read action and check refused without the write action
- [ ] T077 [P] [US6] Add a case to `pkg/services/serviceaccounts/api/token_test.go` asserting `GET /api/serviceaccounts/:serviceAccountId/tokens` is unchanged after workload tokens are issued (FR-037)
- [ ] T078 [US6] **(frontend PR)** Add `listExchanges` and `checkPolicy` endpoints to `public/app/features/serviceaccounts/workloadidentity/api.ts` and build `public/app/features/serviceaccounts/workloadidentity/ExchangesTab.tsx` (time, policy, outcome, reason, unverified marker, expandable claims, and token ID, role and expiry for successes), wired into the `Exchanges` tab of `public/app/features/serviceaccounts/ServiceAccountPage.tsx`
- [ ] T079 [US6] **(frontend PR)** Build `public/app/features/serviceaccounts/workloadidentity/CheckPolicyModal.tsx` (paste a token or pick a history entry; show verification, audience, each condition as holding or not, mapped and effective role) and open it from `TrustPoliciesTab.tsx` and from a history row in `ExchangesTab.tsx`, only with the write action
- [ ] T080 [P] [US6] **(frontend PR)** Tests in `public/app/features/serviceaccounts/workloadidentity/ExchangesTab.test.tsx` and `public/app/features/serviceaccounts/workloadidentity/CheckPolicyModal.test.tsx` for spec US6 scenarios 1 to 3

**Checkpoint**: Quickstart Scenario 6 passes.

---

## Phase 9: User Story 7 - Admin and operator controls (Priority: P3)

**Goal**: Org admins can turn Workload Identity off for their org; the instance settings behave as documented.

**Independent Test**: Turn the feature off for one org; exchanges for that org fail while another org's succeed (quickstart.md Scenario 7).

- [ ] T081 [US7] Implement the org switch in `pkg/services/workloadidentity/wiimpl/service.go` on `kvstore` exactly as data-model.md "Org Workload Identity setting" (namespace, key, value, absent means on), and pass the switched-off org IDs to the candidate lookup in `pkg/services/workloadidentity/wiimpl/exchange.go` so their policies are never evaluated, described or recorded (FR-018, FR-036, FR-045)
- [ ] T082 [US7] Implement `GET` and `PUT /api/org/workload-identity` in `pkg/services/workloadidentity/wiapi/api.go` requiring the read and write actions on `serviceaccounts:*`, acting on the caller's org only (`contracts/trust-policy-api.md` "Org switch")
- [ ] T083 [P] [US7] Tests in `pkg/services/workloadidentity/wiimpl/exchange_test.go`, `pkg/services/workloadidentity/wiimpl/service_test.go` and `pkg/services/workloadidentity/wiapi/api_test.go` for spec US7 scenarios 1 to 4: org off fails only that org's exchanges, instance `enabled = false` refuses exchanges and workload tokens, a 13 h maximum against a 12 h ceiling is refused, disabled or deleted service account fails the exchange, the org switch is refused for a user with Admin on a single service account only, and `429` with `Retry-After` when the configured rate is exceeded
- [ ] T084 [US7] **(frontend PR)** Add `getOrgSetting` and `setOrgSetting` to `public/app/features/serviceaccounts/workloadidentity/api.ts` and an on/off switch on `public/app/features/serviceaccounts/ServiceAccountsListPage.tsx`, shown only with the toggle on and the write action on `serviceaccounts:*`, with a case in `public/app/features/serviceaccounts/ServiceAccountsListPage.test.tsx`

**Checkpoint**: All user stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Generated artifacts, documentation and final verification

- [ ] T085 Run `make swagger-gen` and include the regenerated `public/api-merged.json` and `public/openapi3.json` for the routes in `pkg/services/workloadidentity/wiapi/` (backend PR)
- [ ] T086 **(frontend PR)** Run `make i18n-extract` and include the updated `public/locales/en-US/grafana.json`
- [ ] T087 [P] Document the `[auth.workload_identity]` section in `docs/sources/setup-grafana/configure-grafana/_index.md`, including that the rate limit and key cache are per instance in HA, following `docs/AGENTS.md`
- [ ] T088 [P] Document the exchange and trust policy endpoints in `docs/sources/developer-resources/api-reference/http-api/api-legacy/serviceaccount.md` from `contracts/token-exchange.md` and `contracts/trust-policy-api.md`, following `docs/AGENTS.md`
- [ ] T089 [P] Write the setup guide `docs/sources/administration/service-accounts/workload-identity.md` (one section per platform preset, troubleshooting from the failure descriptions, and the behaviours in research.md "Decisions for feature owners to confirm" items 1, 2 and 7 that users observe), following `docs/AGENTS.md`
- [ ] T090 Review the metrics in `pkg/services/workloadidentity/wiimpl/metrics.go` against `contribute/backend/instrumentation.md` (names, single registration, bounded label values) and review every code comment added by this feature against the `AGENTS.md` comment rules (why only, no links)
- [ ] T091 Run the backend checks from quickstart.md "Automated checks" (`go test ./pkg/services/workloadidentity/...`, the authn, store and migration test selectors, `make lint-go`) and fix failures
- [ ] T092 **(frontend PR)** Run `bash -lc 'pnpm exec jest --no-watch public/app/features/serviceaccounts'` and `bash -lc 'pnpm typecheck && pnpm lint'` and fix failures
- [ ] T093 Walk through quickstart.md Scenarios 1 to 7 and the observability check on a local instance, including the searches confirming that no `glwi_` token or platform token appears in `data/log/grafana.log` or in table `workload_identity_exchange`
- [ ] T094 Prepare the summaries for the backend PR and the frontend PR in `specs/001-workload-identity/pr-notes.md`, listing the nine items under research.md "Decisions for feature owners to confirm" and the enterprise follow-up (audit logging must not record the exchange request body), then stop for human approval before any `git push`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 9)**: All depend on Foundational
- **Polish (Phase 10)**: Depends on the stories being delivered; T085, T091 belong to the backend PR and T086, T092 to the frontend PR

### User Story Dependencies

```text
Setup → Foundational ─┬─► US1 (P1, MVP) ─┬─► US3 (P2)
                      │                   ├─► US4 (P2)   (pasted keys also need US2's save path)
                      │                   ├─► US5 (P3)   (save-time compile needs US2)
                      │                   ├─► US6 (P3)
                      │                   └─► US7 (P3)
                      └─► US2 (P1) ───────┘
```

- **US1 (P1)**: After Foundational. Independent of US2 because policies can be seeded through the store in tests.
- **US2 (P1)**: After Foundational. Independent of US1 except T046, which needs the exchange from T025.
- **US3 (P2)**: Needs US1 (extends the exchange result).
- **US4 (P2)**: Needs US1 (key provider and exchange) and US2 (validation and API file for T058 and T060).
- **US5 (P3)**: Needs US1 and US2.
- **US6 (P3)**: Needs US1 and US2; its role-mapping failure rows need US5.
- **US7 (P3)**: Needs US1 and US2 (API file).
- **Frontend tasks**: T047–T053 first (types, slice, tabs); T065, T070, T078, T079 and T084 build on them. All ship after the backend routes they call.

### Within Each User Story

- Models and store (Foundational) before services; services before routes; routes before UI
- Tasks that touch the same file run in ID order: `wiimpl/exchange.go` (T025, T054, T059, T068, T071, T081), `wiimpl/service.go` (T018, T040, T041, T058, T068, T072, T081), `wiapi/api.go` (T042, T060, T072, T074, T082), `issuer/provider.go` (T020, T057), `workloadidentity/api.ts` (T048, T065, T078, T084), `TrustPolicyForm.tsx` (T052, T065, T070)
- Time-dependent tests use `testing/synctest`, never sleeps

### Parallel Opportunities

- Setup: T002, T003 and T004 together
- Foundational: T007 first, then T008 and T009 together; T015, T016 and T017 alongside T013; T012 after T010
- US1: T019, T021, T022, T023, T024 and T027 together; then T032 to T035 and T037 together
- US2: T043 alongside T040 to T042; T044 and T045 together; frontend T047 and T049 together
- After US1 and US2, the backend parts of US3, US4, US5, US6 and US7 can be staffed separately, coordinating on the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Independent building blocks (different files):
Task: "T019 Outbound fetch rules in pkg/services/workloadidentity/issuer/discovery.go"
Task: "T021 Condition evaluation in pkg/services/workloadidentity/wiimpl/conditions.go"
Task: "T022 Workload token signing and verification in pkg/services/workloadidentity/wiimpl/token.go"
Task: "T023 Rate limiters in pkg/services/workloadidentity/wiimpl/ratelimit.go"
Task: "T024 Metrics in pkg/services/workloadidentity/wiimpl/metrics.go"
Task: "T027 Auth module constant and client name in pkg/services/login/authinfo.go and pkg/services/authn/authn.go"

# Their tests, once each block exists:
Task: "T032 Issuer tests in pkg/services/workloadidentity/issuer/"
Task: "T033 Condition tests in pkg/services/workloadidentity/wiimpl/conditions_test.go"
Task: "T034 Token tests in pkg/services/workloadidentity/wiimpl/token_test.go"
Task: "T035 Rate limit tests in pkg/services/workloadidentity/wiimpl/ratelimit_test.go"
```

## Parallel Example: User Story 2

```bash
# Backend and frontend groundwork:
Task: "T043 Frontend settings in pkg/api/dtos/frontend_settings.go and pkg/api/frontendsettings/frontendsettings.go"
Task: "T047 Types in public/app/features/serviceaccounts/workloadidentity/types.ts"
Task: "T049 Presets in public/app/features/serviceaccounts/workloadidentity/presets.ts"

# Backend tests:
Task: "T044 Validation tests in pkg/services/workloadidentity/wiimpl/service_test.go"
Task: "T045 API tests in pkg/services/workloadidentity/wiapi/api_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md Scenario 1 with a seeded policy; T036, T038 and T039 green
5. The result is inert with the toggle off and can merge as the first backend PR after human review

US1 alone has no way to create policies outside tests, so the first increment usable by a customer is US1 + US2 backend (both P1).

### Incremental Delivery

1. Setup + Foundational → inert foundation
2. US1 → keyless exchange and token use (MVP)
3. US2 backend → policies manageable through the API; US2 frontend PR → manageable in the UI
4. US3 → actionable failures; US4 → private issuers, pasted keys, rotation
5. US5 → role mapping; US6 → history and Check policy; US7 → org switch
6. Polish → generated specs, docs, quickstart run

Every backend increment is behind the `workloadIdentity` toggle and `[auth.workload_identity] enabled`.

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Developer A: US1. Developer B: US2 backend. Developer C: US2 frontend against the contract
3. Then A: US3 and US4; B: US5 and US7; C: frontend for US4, US6, US7 and, once B frees up, US6 backend

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Security ordering in `wiimpl/exchange.go` (R8) must survive every later edit to that file: no policy-dependent output before verification, rate limit after verification, a policy evaluated only when its own key source verified the token
- Backend and frontend changes go in separate PRs; never `git push` without explicit human approval (`AGENTS.md`)
- Code comments only where they explain why; no links in comments

### Decisions made while generating these tasks (nobody was available to ask)

- **Tests are included** although the spec does not request TDD, because plan.md, research R19 and `AGENTS.md` require them. They are placed after the implementation tasks of each story rather than test-first.
- **`.specify/memory/constitution.md` is still the unfilled template**, so no constitution principles constrain these tasks; the `AGENTS.md` gates used in plan.md were applied instead.
- **Rate limiting, metrics, the exchange log line and the instance `enabled` gate are in US1**, not US7: the exchange endpoint is unauthenticated and should not exist without them. US7 keeps the org switch and the tests for the operator controls.
- **Lifetime ceiling validation is in US2** (policy validation); US7 only tests it.
- **Exchange recording is in US6.** US1 to US5 log every exchange but write no history rows until US6 lands.
- **Unknown-key refresh (rotation) is in US4**, per its acceptance scenario 5. Until then a new issuer key is picked up when the cache TTL expires.
- **US1's non-match error is the one-line summary**; the per-policy detail is US3.
- **T031 adds identity fields** in `pkg/services/authn/identity.go`, a file plan.md does not list, because `contexthandler` reads log attribution from the identity.
- **T094 creates `pr-notes.md`** in the feature directory so the open items in research.md reach the reviewers; it is the only file here not named in plan.md's documentation tree.
- Planning decisions that tighten the spec (existing tokens stop when their service account is disabled or deleted, role capped on every request, retention pools, per-IP limit) are implemented as research.md decided and remain open for the feature owners.
