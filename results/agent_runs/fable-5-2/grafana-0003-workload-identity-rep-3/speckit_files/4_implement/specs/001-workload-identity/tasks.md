---

description: "Task list for Workload Identity for Service Accounts (Keyless CI)"
---

# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for test-first development, but plan.md (Constitution Check, research.md R18) and the repository's `AGENTS.md` require tests for new functionality, so every story has test tasks. They sit beside the code they test and are listed before the implementation tasks of each story; strict red-green ordering is not required.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Backend: Go, under `pkg/` at the repository root. The new package is `pkg/services/serviceaccounts/workloadidentity/`. Tests are `*_test.go` beside the code.
- Frontend: TypeScript/React under `public/app/features/serviceaccounts/`. Tests are `*.test.tsx` beside the code.
- **Two pull requests** (plan.md, "Delivery order"): tasks marked **(frontend PR)** ship in a separate pull request after the backend. Every other task belongs to the backend pull request(s).
- **Field citations**: `data-model.md` `<Entity>.<field>` refers to the row for that field in the table of that entity in [data-model.md](./data-model.md) (entities: `Trust policy`, `Condition`, `Exchange record`, `Organization setting`, `Issuer key cache`, `Policy and organization state cache`, `Permissions`). That row is the canonical definition of the field's type, limits and rules; tasks cite it and do not repeat it.
- R*n* refers to a decision in [research.md](./research.md). FR-*nnn* and SC-*nnn* refer to [spec.md](./spec.md).

## Decisions made while generating these tasks

Nobody was available to answer questions; these choices were made here and should be reviewed with the plan's open items.

1. **Tests are included** (see above).
2. **The role hook and the AuthZ role bound (R6) are in User Story 1, not User Story 4.** plan.md requires them in the same pull request as the authn client. They are also needed without role mapping: a token issued while the service account was Viewer must not gain Admin when the service account's role is raised later.
3. **The restricted outbound client, both rate limiters and the revocation state cache are in User Story 1.** The exchange endpoint is unauthenticated and must not exist in any increment without them (FR-016, FR-020, FR-024). User Stories 5 and 7 add the remaining behaviour and the tests that prove these.
4. **User Story 1 answers every rejection with the generic descriptions only.** Per-policy detail, `exchange_ref` and history rows arrive with User Story 3. This is the safe direction: an increment never discloses more than the final feature.
5. **The history table is created in the Foundational phase but written from User Story 3 onwards.** An increment that stops at User Story 1 or 2 does not yet satisfy FR-026; do not release the feature toggle to users before User Story 3 is in.
6. **`GET /api/org/workload-identity` is in User Story 2** (the editor needs the default audience and ceiling); `PUT` is in User Story 7.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, configuration and the empty package the rest builds on

- [X] T001 Add the `workloadIdentity` toggle (experimental, identity and access team owner, off by default) to `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` to regenerate `pkg/services/featuremgmt/toggles_gen.go`, `toggles_gen.csv`, `toggles_gen.json` and the frontend toggle types
- [X] T002 [P] Add the `[service_accounts.workload_identity]` section with the seven keys and defaults of contracts/configuration.md ("Settings") to `conf/defaults.ini` and, commented out, to `conf/sample.ini`
- [X] T003 Create `pkg/setting/setting_workload_identity.go` with a `WorkloadIdentitySettings` struct read from `[service_accounts.workload_identity]` (keys, defaults and "invalid values stop startup" per contracts/configuration.md; `allowed_private_issuer_destinations` parsed into host names and CIDR ranges), call it from `pkg/setting/setting.go`, and cover defaults, parsing and each invalid value in `pkg/setting/setting_workload_identity_test.go`
- [X] T004 [P] Create `pkg/services/serviceaccounts/workloadidentity/workloadidentity.go` with the package's shared types and errors: `TrustPolicy` and `Condition` (fields per `data-model.md` `Trust policy.*` and `Condition.*`), `ExchangeRecord` (fields per `data-model.md` `Exchange record.*`), the issuer-kind, operator, outcome and reason constants (values per `data-model.md` `Trust policy.issuer_kind`, `Condition.operator`, `Exchange record.outcome`, `Exchange record.reason`), the `WorkloadTokenClaims` type (claims per contracts/workload-token.md), the small interfaces other packages depend on (policy store, exchange store, organization setting, token validator, audit recorder), an `Enabled(cfg, features)` helper that is true only when both the setting and the toggle are on, and typed errors for not found, name conflict, validation and limit reached

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, permissions, the policy store and service wiring that every user story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create `pkg/services/sqlstore/migrations/workloadidentity/migrations.go` with migrations 1 and 2 of data-model.md ("Migrations"): table `sa_trust_policy` with one column per field and the four indexes listed under the table (column types and sizes per `data-model.md` `Trust policy.id`, `Trust policy.uid`, `Trust policy.org_id`, `Trust policy.service_account_id`, `Trust policy.name`, `Trust policy.enabled`, `Trust policy.issuer_kind`, `Trust policy.issuer`, `Trust policy.audience`, `Trust policy.conditions`, `Trust policy.role_mapping`, `Trust policy.max_ttl_seconds`, `Trust policy.jwks`, `Trust policy.revision`, `Trust policy.created_by`, `Trust policy.created`, `Trust policy.updated`), and table `sa_token_exchange` with its index (per `data-model.md` `Exchange record.id`, `Exchange record.uid`, `Exchange record.org_id`, `Exchange record.service_account_id`, `Exchange record.policy_uid`, `Exchange record.policy_name`, `Exchange record.outcome`, `Exchange record.reason`, `Exchange record.detail`, `Exchange record.claims`, `Exchange record.token_id`, `Exchange record.token_role`, `Exchange record.token_expires`, `Exchange record.created`); register them in `pkg/services/sqlstore/migrations/migrations.go`
- [X] T006 [P] Add the three actions of `data-model.md` `Permissions.serviceaccounts.trustpolicies:read`, `Permissions.serviceaccounts.trustpolicies:write` and `Permissions.serviceaccounts.workloadidentity:write` as constants in `pkg/services/serviceaccounts/models.go`
- [X] T007 Add the new actions to `fixed:serviceaccounts:reader` and `fixed:serviceaccounts:writer` in `pkg/services/serviceaccounts/manager/roles.go` exactly as the "Granted to" column of data-model.md ("Permissions") assigns them (depends on T006)
- [X] T008 Add the trust-policy read action to the managed *Edit* and *Admin* levels and the write action to *Admin* only in `pkg/services/accesscontrol/ossaccesscontrol/service_account.go` (data-model.md "Permissions", R14) and extend the existing tests of that file's permission levels (depends on T006)
- [X] T009 Add migration 3 of data-model.md ("Migrations") as `pkg/services/sqlstore/migrations/accesscontrol/service_account_trust_policy_actions.go`, following the managed-permission migrators already in that directory: for every existing managed service-account grant, *Edit* gains the read action and *Admin* gains read and write; make it idempotent, register it in `pkg/services/sqlstore/migrations/accesscontrol/migrations.go` or `pkg/services/sqlstore/migrations/migrations.go` as its neighbours are, and add a test beside it under `pkg/services/sqlstore/migrations/accesscontrol/test/`
- [X] T010 Regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden` and confirm `go test -run 'TestMigrations' ./pkg/services/sqlstore/migrations/` passes (depends on T005, T009)
- [X] T011 Implement the trust-policy store in `pkg/services/serviceaccounts/workloadidentity/store/policy.go`: create, get, list by service account, update, delete, count by service account, and list enabled policies by issuer (optionally restricted to one service account) joined with the service account so that disabled service accounts are excluded. Every statement that addresses one policy filters by organization, service account and policy UID together (FR-032, R14). The store generates `data-model.md` `Trust policy.uid`, fills `Trust policy.org_id`, `Trust policy.service_account_id` and `Trust policy.created_by` from its arguments and never from a request body, maintains `Trust policy.revision` as that field defines, and maps a duplicate of `Trust policy.name` to the name-conflict error
- [X] T012 [P] Implement the organization switch in `pkg/services/serviceaccounts/workloadidentity/store/orgsetting.go` on `kvstore`, with namespace, key, values and the meaning of an absent value per `data-model.md` `Organization setting.enabled`
- [X] T013 Add `TestIntegrationWorkloadIdentityPolicyStore` in `pkg/services/serviceaccounts/workloadidentity/store/policy_test.go` (database matrix, short-mode guard per the backend testing guidelines): CRUD, name uniqueness per service account, a policy UID addressed under another service account or organization is not found, revision changes only for the fields named in `data-model.md` `Trust policy.revision`, the issuer lookup skips disabled policies and disabled service accounts; and organization-switch tests in `pkg/services/serviceaccounts/workloadidentity/store/orgsetting_test.go` (depends on T011, T012)
- [X] T014 [P] Create `pkg/services/serviceaccounts/workloadidentity/metrics.go` with the four metrics and fixed label-value lists of contracts/configuration.md ("Metrics"), registered with `promauto.With(reg)` and full names per `contribute/backend/instrumentation.md`; a helper maps any other issuer kind to `unknown`; add `metrics_test.go` beside it that asserts no duplicate registration and that label values outside the lists cannot be emitted
- [X] T015 [P] Create `pkg/services/serviceaccounts/workloadidentity/audit.go` with the recorder interface of contracts/configuration.md ("Audit") and a no-op implementation, and provide the no-op from `pkg/server/wireext/oss.go` so Enterprise can replace it
- [X] T016 [P] Create a test OIDC issuer helper in `pkg/services/serviceaccounts/workloadidentity/witest/issuer.go`: an `httptest` TLS server serving `/.well-known/openid-configuration` and a key set, with functions to sign a token with chosen claims, header parameters and algorithm, rotate its key, count requests received, and answer with redirects, arbitrary bodies, wrong issuer names and oversized responses
- [X] T017 Create `pkg/services/serviceaccounts/workloadidentity/service.go` with the service constructor (settings, toggles, stores, signing keys, route register, access control, metrics, audit recorder, logger `serviceaccounts.workloadidentity`), which does nothing and registers no route when `Enabled` is false; add its providers to `pkg/server/wire_core.go` and run `make gen-go` to regenerate `pkg/server/wire_gen.go` (depends on T003, T004, T011, T012, T014, T015)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - A pipeline calls Grafana without a stored Grafana credential (Priority: P1) 🎯 MVP

**Goal**: A workload exchanges its platform token at `POST /api/workload-identity/token` for a `glwi_` token and uses it on any route that accepts service-account tokens, as the service account, in its organization, with a role no higher than the service account's.

**Independent Test**: With a trust policy inserted through the store for the test issuer, exchange a token that satisfies it and call `GET /api/org` with the result (200 as the service account); the call returns 401 once the token has expired; a token with a wrong signature, audience, time or failing condition yields `invalid_grant` and no token (quickstart.md scenario 1).

### Tests for User Story 1

- [X] T018 [P] [US1] Condition tests in `pkg/services/serviceaccounts/workloadidentity/policy/conditions_test.go`: each operator of `data-model.md` `Condition.operator`; `glob` matches the whole value, case-sensitively, with no separator semantics; a missing claim is never met; number, boolean, array and object claims compared as R10 states; audience equality rejects prefixes and substrings
- [X] T019 [P] [US1] Restricted-client tests in `pkg/services/serviceaccounts/workloadidentity/issuer/httpclient_test.go`: every blocked address class of R9 including IPv4-mapped forms and `169.254.169.254`; a permitted host name and a permitted CIDR; a redirect to a blocked address; a redirect to `http`; more than 3 redirects; a name whose resolved address is blocked although the URL looks public; environment proxy variables ignored; time and size limits
- [X] T020 [P] [US1] Key-cache tests with `testing/synctest` in `pkg/services/serviceaccounts/workloadidentity/issuer/cache_test.go`: built-in locations for the two shared public issuers; discovery accepted only when it names the same issuer; cache lifetime from settings; an unknown key ID causes one refresh and at most one per 30 seconds per issuer however many callers arrive; concurrent callers share one fetch; failures cached for 30 seconds
- [X] T021 [P] [US1] Verification tests in `pkg/services/serviceaccounts/workloadidentity/exchange/verify_test.go` using the T016 issuer: `alg: none`, HS256 signed with the issuer's public key, and `jwk`, `jku`, `x5u`, `x5c` headers are refused or ignored per R8; missing `exp`; `exp`, `nbf` and `iat` at the edges of the 60-second leeway; a token over 16 KiB; a token starting with `glwi_` or whose issuer is the instance
- [X] T022 [P] [US1] Workload-token tests with `testing/synctest` in `pkg/services/serviceaccounts/workloadidentity/token/token_test.go`: sign-then-validate round trip; each validation step of contracts/workload-token.md ("Validation, in order") failing on its own; an ID token and a plugin access token signed by the same instance keys are refused, with and without the `glwi_` prefix; a token signed in one month still validates after the key ID changes with the month (research.md open item 6); policy and organization state is reloaded at most every 30 seconds and concurrent loads collapse into one
- [X] T023 [P] [US1] Rate-limiter tests with `testing/synctest` in `pkg/services/serviceaccounts/workloadidentity/exchange/ratelimit_test.go`: the per-issuer-and-subject limit and its refill; the per-address limit for unverified requests using the socket peer, and the configured header only when `client_ip_header` is set; the process-wide ceiling; bounded maps evict least recently used keys
- [X] T024 [P] [US1] Endpoint tests in `pkg/services/serviceaccounts/workloadidentity/exchange/http_test.go` covering contracts/token-exchange.md: the success body and headers; default and requested lifetime (FR-007, spec edge case "Requested lifetime"); each `invalid_request` case; each generic `invalid_grant` row of the disclosure table with assertions on what the description never contains; selection across service accounts and the ambiguous case (FR-013); no outbound request when no enabled policy names the issuer; 429 with `Retry-After`; the same token exchanged twice; 404 when the feature is off
- [X] T025 [P] [US1] Authn client tests modelled on `api_key_test.go` in `pkg/services/authn/clients/workload_identity_test.go` (names starting `TestWorkloadIdentity`): `Test` accepts the bearer and basic-auth forms and `APIKey.Test` now declines them; the identity is a service account in the token's organization; another organization in the header, query parameter or `/apis` namespace is refused and the token's own is accepted; the role hook yields the lower of the token's and the stored role and sets the capped flag; a disabled or deleted service account is refused; no "last used" write happens
- [X] T026 [P] [US1] AuthZ role-bound tests (names starting `TestWorkloadIdentity`) in `pkg/services/authz/workload_identity_test.go` and `pkg/services/authz/rbac/workload_identity_test.go`: an identity that is not capped passes through unchanged; a capped identity is evaluated with the lower role by the in-process service; permission and denial cache entries of the full role are never served to a capped identity and the reverse; a capped identity is denied on a remote engine and on Zanzana; an identity that claims workload authentication without exposing the bound is denied

### Implementation for User Story 1

- [X] T027 [P] [US1] Implement condition and audience evaluation in `pkg/services/serviceaccounts/workloadidentity/policy/conditions.go`: compile and evaluate a list of conditions over a token's top-level claims and return a per-check result (claim, operator, expected, actual, met), with operator semantics and text-form comparison per R10 and the shapes of `data-model.md` `Condition.claim`, `Condition.operator`, `Condition.value` and `Condition.values`
- [X] T028 [P] [US1] Implement the restricted HTTP client in `pkg/services/serviceaccounts/workloadidentity/issuer/httpclient.go` exactly as R9 describes: the destination check in the dialer's `Control` function on the address being connected to, the blocked classes, the operator allowlist from T003, HTTPS only including redirects, at most 3 redirects, no environment proxy, no cookies or credentials, 5 seconds per fetch, and the two response size limits; return typed failures using the `reason` list of contracts/configuration.md
- [X] T029 [US1] Implement discovery in `pkg/services/serviceaccounts/workloadidentity/issuer/discovery.go`: the built-in locations for GitHub Actions and GitLab.com, the standard discovery document for other issuers accepted only when it names the policy's issuer exactly, and the key set from its `jwks_uri`, all through the T028 client (FR-018)
- [X] T030 [US1] Implement the per-issuer cache in `pkg/services/serviceaccounts/workloadidentity/issuer/cache.go` with the entry fields of `data-model.md` `Issuer key cache.issuer`, `Issuer key cache.metadata`, `Issuer key cache.keys`, `Issuer key cache.fetched_at`, `Issuer key cache.expires_at`, `Issuer key cache.last_refresh_at` and `Issuer key cache.last_error`, collapsing concurrent fetches and counting failures in the issuer-fetch-errors metric (FR-019; depends on T029)
- [X] T031 [US1] Implement presented-token verification in `pkg/services/serviceaccounts/workloadidentity/exchange/verify.go` with `go-jose/v4` per R8: the explicit algorithm list, an unverified read of issuer and key ID used only to find candidates, verification per policy with that policy's key source only (the shared issuer cache at this stage), time checks, and refusal of oversized tokens, of tokens starting with `glwi_` and of tokens issued by the instance (depends on T030)
- [X] T032 [P] [US1] Implement the two limiters in `pkg/services/serviceaccounts/workloadidentity/exchange/ratelimit.go` per R12 ("Rate limits"), following the bounded limiter in `pkg/registry/apis/provisioning/webhooks/ratelimit.go`
- [X] T033 [P] [US1] Implement signing in `pkg/services/serviceaccounts/workloadidentity/token/signer.go`: `glwi_` plus an ES256 compact JWS from `signingkeys.Service` with key prefix `workload-identity`, with the header and claims of contracts/workload-token.md; attribution values are cut and stripped as that contract states when the token is issued
- [X] T034 [P] [US1] Implement the revocation state cache in `pkg/services/serviceaccounts/workloadidentity/token/statecache.go` with both entry kinds and lifetimes of `data-model.md` `Policy and organization state cache` (rows "policy UID" and "org ID"), loaded through the T011 and T012 stores with concurrent loads collapsed (R7)
- [X] T035 [US1] Implement validation in `pkg/services/serviceaccounts/workloadidentity/token/validator.go`: steps 2 to 4, 6 and 7 of contracts/workload-token.md ("Validation, in order") and the separation rules of R5, returning the parsed claims (depends on T033, T034)
- [X] T036 [US1] Implement the exchange in `pkg/services/serviceaccounts/workloadidentity/exchange/service.go` in the order of work of R12: candidate policies before any fetch, verification, limiters, conditions, selection (FR-013), lifetime as the lowest of requested, `data-model.md` `Trust policy.max_ttl_seconds` and the instance ceiling, role equal to the service account's current role, signing, one log line per exchange without either token, and the exchange and tokens-issued metrics. Rejections return only the generic descriptions of contracts/token-exchange.md (rows 1, 2, 5 and 6 of the disclosure table); a named service account that cannot be used gets the row-5 text (depends on T027, T031, T032, T033)
- [X] T037 [US1] Implement the HTTP handler in `pkg/services/serviceaccounts/workloadidentity/exchange/http.go` and register `POST /api/workload-identity/token` from `pkg/services/serviceaccounts/workloadidentity/service.go` outside sign-in and session-based CSRF checks, only when `Enabled` is true: form parsing, 64 KiB body limit, the parameters, success body, response headers and error codes of contracts/token-exchange.md; values copied from the token into a description are cut and stripped as that contract states (depends on T036)
- [X] T038 [P] [US1] Add a workload-token field (token ID, policy UID, role, capped flag, attribution) to `pkg/services/authn/identity.go` next to `ServiceAccountTokenID`, and carry it through the conversion to `user.SignedInUser` in `pkg/services/user/identity.go` with an accessor the AuthZ wrapper can read (R6 step 2)
- [X] T039 [US1] Implement the authn client in `pkg/services/authn/clients/workload_identity.go` (name constant in `pkg/services/authn/clients/constants.go`) per R4: `Test` on the `glwi_` prefix in the header forms `APIKey` reads, priority ahead of `APIKey`, validation through the T035 validator interface, step 5 of contracts/workload-token.md for the request's organization, a service-account identity with `FetchSyncedUser` and `SyncPermissions`, and a post-auth role hook that applies R6 step 1; make `Test` in `pkg/services/authn/clients/api_key.go` return false for the prefix (depends on T035, T038)
- [X] T040 [US1] Register the client and its role hook in `pkg/services/authn/authnimpl/registration.go`, only when `Enabled` is true, with the hook priority between `FetchSyncedUserHook` (100) and the permission hooks (110); update `pkg/services/authn/authnimpl/registration_test.go`; run `make gen-go` (depends on T039)
- [X] T041 [US1] Wrap the access client and the user-permissions client provided in `pkg/services/authz/rbac.go` (and `pkg/services/authz/user_permissions_client.go` where that client is built) with the role bound of R6 step 3, including denial where the engine is remote or Zanzana and denial of a workload identity that does not expose the bound (depends on T038)
- [X] T042 [US1] Make the in-process RBAC service in `pkg/services/authz/rbac/service.go` use a supplied role bound instead of the stored basic role and include it in the permission and denial cache keys in `pkg/services/authz/rbac/cache.go` (R6 step 3; depends on T041; must merge in the same pull request as T039 and T040)

**Checkpoint**: A workload can exchange a token and call the API. No per-policy error detail and no history yet.

---

## Phase 4: User Story 2 - The team that owns the pipeline sets it up themselves (Priority: P1)

**Goal**: A user with Admin on a service account creates, edits, disables, enables and deletes its trust policies from presets, without an organization admin; everyone else is refused.

**Independent Test**: As an Editor holding Admin on one service account, run the full policy life cycle through the API and the UI; the same user gets 403 or 404 on another service account, on the first policy's UID addressed under another service account, and from another organization; the 21st policy and a GitHub Actions policy without an ownership condition are refused with their messages (quickstart.md scenario 2).

### Tests for User Story 2

- [X] T043 [P] [US2] Validation tests in `pkg/services/serviceaccounts/workloadidentity/policy/validate_test.go`: one case per 400 cause of contracts/management-api.md ("Errors") except those for pasted key sets and role mapping; the shared-issuer rule of R10 for both platforms — recognised by issuer URL whatever `issuerKind` says, no condition refused, a condition on `ref` only refused, each ownership claim accepted with `equals` and `in`, `glob` accepted only when the pattern fixes the owner (including the `sub` forms), and a dedicated issuer accepted with no conditions (FR-008, FR-009)
- [X] T044 [P] [US2] API tests in `pkg/services/serviceaccounts/workloadidentity/api/policies_test.go`: every route and status code of contracts/management-api.md ("Trust policies"); read needs the read action and write the write action on that service account; managed *Edit* can read but not write; organization Admin can do both; a policy UID under another service account or organization answers 404; body fields naming another service account or organization are ignored; the 21st policy names the limit; duplicate name is 409; an externally managed service account is refused; disabling a policy makes the next exchange relying on it fail (US2 scenario 4); all routes answer 404 when the feature is off; `GET /api/org/workload-identity` returns the documented body
- [X] T045 [P] [US2] **(frontend PR)** Jest tests following the `frontend-testing-strategy` skill in `public/app/features/serviceaccounts/components/workloadidentity/TrustPolicyEditor.test.tsx` and `TrustPoliciesSection.test.tsx`: each preset pre-fills issuer, audience and suggested conditions (FR-003); the audience warning (FR-004); the empty-conditions statement for dedicated issuers and the blocked save for shared ones; the live preview follows the form; server validation messages are shown; the section and its buttons follow the two actions in the service account's `accessControl`; nothing renders when the feature is unavailable

### Implementation for User Story 2

- [X] T046 [US2] Implement save-time validation in `pkg/services/serviceaccounts/workloadidentity/policy/validate.go`, citing and enforcing the rules of `data-model.md` `Trust policy.name`, `Trust policy.issuer_kind`, `Trust policy.issuer`, `Trust policy.audience`, `Trust policy.conditions`, `Trust policy.max_ttl_seconds`, `Condition.claim`, `Condition.operator`, `Condition.value` and `Condition.values`, and the list "Validation on save" in data-model.md (policy count, service account in the caller's organization and not externally managed, every `glob` compiles). Until User Stories 4 and 5 add their rules, a non-empty `Trust policy.role_mapping` or `Trust policy.jwks` is refused as not yet supported, so that neither is ever stored unvalidated. Each failure returns a message written for the manager
- [X] T047 [US2] Implement the shared-public-issuer rule in `pkg/services/serviceaccounts/workloadidentity/policy/sharedissuer.go` per R10 (recognition by issuer URL, the ownership claims per platform, and when a `glob` pattern counts as fixing the owner) and call it from `validate.go` (FR-009; depends on T046)
- [X] T048 [US2] Implement the policy handlers in `pkg/services/serviceaccounts/workloadidentity/api/policies.go`: the five routes, policy object and errors of contracts/management-api.md; `:serviceAccountId` resolved in the caller's organization as the existing routes in `pkg/services/serviceaccounts/api/api.go` do; owner and organization taken from the URL and the stored row only (FR-032); `jwks` never returned for a caller without the write action; audit recorder called for create, update, enable, disable and delete (depends on T046, T047)
- [X] T049 [US2] Create `pkg/services/serviceaccounts/workloadidentity/api/api.go` that registers the management routes with access-control middleware for the two trust-policy actions scoped `serviceaccounts:id:<id>`, only when `Enabled` is true, and call it from `pkg/services/serviceaccounts/workloadidentity/service.go`; add `GET /api/org/workload-identity` in `pkg/services/serviceaccounts/workloadidentity/api/org.go` with the permission and body of contracts/management-api.md ("Organization setting") (depends on T048)
- [X] T050 [US2] Make existing service-account responses carry the two new actions in `accessControl` (contracts/management-api.md, "Service-account responses"): check the metadata path in `pkg/services/serviceaccounts/api/api.go`, change it only if the new actions are not already included, and assert it in `pkg/services/serviceaccounts/api/api_test.go`
- [X] T051 [US2] Add Swagger annotations for the management routes and the exchange endpoint in `pkg/services/serviceaccounts/workloadidentity/api/swagger.go` and run `make swagger-gen` to regenerate `public/api-merged.json` and `public/openapi3.json`
- [X] T052 [P] [US2] **(frontend PR)** Add the three new actions to the `AccessControlAction` enum in `public/app/types/accessControl.ts`
- [X] T053 [P] [US2] **(frontend PR)** Create `public/app/features/serviceaccounts/api/workloadIdentityApi.ts` with RTK Query endpoints and types for the trust-policy routes and `GET /api/org/workload-identity` of contracts/management-api.md, with cache tags per service account
- [X] T054 [P] [US2] **(frontend PR)** Create `public/app/features/serviceaccounts/components/workloadidentity/presets.ts` with the five presets of FR-003 (issuer kind, issuer or issuer placeholder, suggested conditions) and the list of shared public issuer URLs used for the editor's hint
- [X] T055 [P] [US2] **(frontend PR)** Create `public/app/features/serviceaccounts/components/workloadidentity/ConditionsPreview.tsx`: a live, read-only rendering of issuer, audience and conditions as the sentence a token must satisfy; claim values are rendered as text only
- [X] T056 [US2] **(frontend PR)** Create `public/app/features/serviceaccounts/components/workloadidentity/TrustPolicyEditor.tsx`: preset picker, form for name, enabled, issuer, audience (default from the organization endpoint, warning per FR-004), conditions with the three operators, maximum lifetime up to the reported ceiling, the plain statement before saving a policy without conditions (FR-008), the shared-issuer hint, server errors shown beside the form, strings through `@grafana/i18n`, styles through `useStyles2` (depends on T053, T054, T055)
- [X] T057 [US2] **(frontend PR)** Create `public/app/features/serviceaccounts/components/workloadidentity/TrustPoliciesSection.tsx` (list with name, kind, issuer, enabled state; add, edit, enable or disable, delete with confirmation) and render it below *Tokens* in `public/app/features/serviceaccounts/ServiceAccountPage.tsx` only when the toggle is on, the organization endpoint reports the feature available and the user holds the read action (FR-035; depends on T052, T056)

**Checkpoint**: User Stories 1 and 2 together are the first usable increment: a team sets up a policy and its pipeline calls Grafana.

---

## Phase 5: User Story 3 - A pipeline author fixes a failed exchange from the pipeline log (Priority: P2)

**Goal**: A failed exchange tells the pipeline author which policy and claim rejected the token and what the token carried, without revealing anything to callers who did not present an authentic token for a named service account; the manager sees the same attempt, with expected values, in the service account's exchange history.

**Independent Test**: Exchange a token that fails one condition, naming the service account: the error names the policy, service account, claim and the token's value and carries an `exchange_ref`, without the expected value; the *Exchanges* tab lists the attempt with expected and actual values; the same token without `service_account`, or naming an unknown one, gets the generic text (quickstart.md scenario 3).

### Tests for User Story 3

- [X] T058 [P] [US3] `TestIntegrationWorkloadIdentityExchangeStore` in `pkg/services/serviceaccounts/workloadidentity/store/exchange_test.go`: insert and list newest first with the `outcome` and `limit` parameters, scoped to organization and service account; a list for another service account or organization returns nothing
- [X] T059 [P] [US3] Disclosure and recording tests with `testing/synctest` in `pkg/services/serviceaccounts/workloadidentity/exchange/disclosure_test.go` and `record_test.go`: every row of the disclosure table of contracts/token-exchange.md with assertions on the "Never contains" column; expected values never appear in a response; detail only for policies for which the token is verified (R8); every row of the "Recording" table; neither token appears in a row or a log line, whole, in part or hashed; claims are cut and marked per `data-model.md` `Exchange record.claims`; the failure write budget and de-duplication of R13 hold under 1,000 failures with distinct subjects and successes are still written
- [X] T060 [P] [US3] API tests in `pkg/services/serviceaccounts/workloadidentity/api/exchanges_test.go`: the list needs the read action on that service account; the body matches contracts/management-api.md ("Exchange history"); 404 for a service account in another organization
- [X] T061 [P] [US3] **(frontend PR)** Jest tests in `public/app/features/serviceaccounts/components/workloadidentity/ExchangesTab.test.tsx`: rows show time, policy, outcome, reason, expected and actual values and claims; successes show token ID, role and expiry; claim values containing markup are rendered as text; the empty state; the tab is absent without the read action or when the feature is unavailable

### Implementation for User Story 3

- [X] T062 [US3] Implement the history store in `pkg/services/serviceaccounts/workloadidentity/store/exchange.go`: insert and list, generating `data-model.md` `Exchange record.uid` and filling `Exchange record.org_id`, `Exchange record.service_account_id`, `Exchange record.policy_uid`, `Exchange record.policy_name`, `Exchange record.outcome`, `Exchange record.reason`, `Exchange record.detail`, `Exchange record.claims`, `Exchange record.token_id`, `Exchange record.token_role`, `Exchange record.token_expires` and `Exchange record.created` as those fields define; lists are always filtered by organization and service account
- [X] T063 [US3] Implement recording in `pkg/services/serviceaccounts/workloadidentity/exchange/record.go`: build a row for a success and for a verified rejection by policies of a named service account, following the "Recording" table of contracts/token-exchange.md and the "Rules" list under the exchange-record table in data-model.md; claims prepared per `data-model.md` `Exchange record.claims`; the per-service-account failure budget and de-duplication of R13; a write failure is logged and never fails or delays the exchange response beyond a short bound (depends on T062)
- [X] T064 [US3] Implement the description builder in `pkg/services/serviceaccounts/workloadidentity/exchange/disclosure.go` for rows 3 and 4 of the disclosure table of contracts/token-exchange.md (per-policy detail for a named service account, restricted to policies for which the token is verified; the unusable-service-account case keeps the generic text and writes no row), with every token-derived value cut and stripped as that contract states and no expected value in any response (FR-015)
- [X] T065 [US3] Use T063 and T064 in `pkg/services/serviceaccounts/workloadidentity/exchange/service.go` and return `exchange_ref` from `pkg/services/serviceaccounts/workloadidentity/exchange/http.go` whenever an attempt was recorded or logged; successes are now recorded too and the audit recorder is called for them (FR-026)
- [X] T066 [US3] Add `GET /api/serviceaccounts/:serviceAccountId/exchanges` in `pkg/services/serviceaccounts/workloadidentity/api/exchanges.go` with the permission, parameters and body of contracts/management-api.md ("Exchange history"), register it in `pkg/services/serviceaccounts/workloadidentity/api/api.go`, and add its Swagger annotation to `pkg/services/serviceaccounts/workloadidentity/api/swagger.go` (depends on T062)
- [X] T067 [US3] **(frontend PR)** Add the exchange-history endpoint and types to `public/app/features/serviceaccounts/api/workloadIdentityApi.ts`
- [X] T068 [US3] **(frontend PR)** Create `public/app/features/serviceaccounts/components/workloadidentity/ExchangesTab.tsx`: a table of the entries with an expandable row for per-check detail and claims, and an outcome filter (depends on T067)
- [X] T069 [US3] **(frontend PR)** Give `public/app/features/serviceaccounts/ServiceAccountPage.tsx` tabs, with the existing content as the first tab and *Exchanges* as a second tab shown under the same conditions as the trust-policy section (FR-035), keeping the existing tests in `ServiceAccountPage.test.tsx` passing (depends on T068)

**Checkpoint**: Failures are diagnosable from the pipeline log and visible to the manager; FR-026 is satisfied from here on.

---

## Phase 6: User Story 4 - One service account serves read-only and deploy jobs (Priority: P2)

**Goal**: A policy's role mapping gives tokens a role computed from their claims, never above the service account's own role, and that role holds on every authorization path.

**Independent Test**: On an Admin service account with a mapping returning `Viewer` for one claim value and `Admin` for another, exchange one token of each kind; the Viewer token is refused on `POST /api/folders` and on folder creation through `/apis/folder.grafana.app/...`, the Admin token succeeds on both; on a Viewer service account a mapping returning `Admin` yields a Viewer token; a mapping returning `Owner` or a number fails the exchange (quickstart.md scenario 4).

### Tests for User Story 4

- [X] T070 [P] [US4] Role-mapping tests in `pkg/services/serviceaccounts/workloadidentity/policy/rolemapping_test.go`: the three roles; no result and the empty string mean "no mapping"; another string (including `GrafanaAdmin` and `None`), a number, a boolean, an array and an object fail; an evaluation error fails; an expression that does not compile or exceeds the limit of `data-model.md` `Trust policy.role_mapping` is refused on save; the result is the lower of the mapped role and the service account's role
- [X] T071 [P] [US4] End-to-end role tests in `pkg/services/serviceaccounts/workloadidentity/exchange/role_test.go`: the five acceptance scenarios of User Story 4; reasons `role_mapping_invalid` and `role_mapping_error` are recorded in the history; a Viewer-mapped token of an Admin service account is refused on a write route authorized by legacy evaluation and on one authorized through the AuthZ client; permissions granted directly to the service account still apply; lowering the service account's role takes effect on the next request

### Implementation for User Story 4

- [X] T072 [US4] Implement compile and evaluate in `pkg/services/serviceaccounts/workloadidentity/policy/rolemapping.go` with the JMESPath engine used by JWT sign-in, reading the raw result as R11 requires rather than through `util.SearchJSONForStringAttr`
- [X] T073 [US4] Replace the temporary refusal of a non-empty role mapping in `pkg/services/serviceaccounts/workloadidentity/policy/validate.go` with the rules of `data-model.md` `Trust policy.role_mapping` (depends on T072)
- [X] T074 [US4] Apply the mapping in `pkg/services/serviceaccounts/workloadidentity/exchange/service.go`: the issued role is the mapping result limited to the service account's role at the time of issue, the service account's role when there is no mapping or no result, and the exchange fails with the matching reason of `data-model.md` `Exchange record.reason` on an invalid result or an evaluation error; the response's `role` and the tokens-issued metric use the issued role (FR-006; depends on T072)
- [X] T075 [US4] **(frontend PR)** Add the role-mapping field to `public/app/features/serviceaccounts/components/workloadidentity/TrustPolicyEditor.tsx` with help text stating that the result never exceeds the service account's role and that a mapping without a fallback gives the service account's role, and extend `TrustPolicyEditor.test.tsx`

**Checkpoint**: One service account serves read-only and deploy jobs on in-process authorization; the limit on remote AuthZ and Zanzana (R6) is documented in T101.

---

## Phase 7: User Story 5 - Trusting a private Kubernetes cluster or self-managed GitLab (Priority: P2)

**Goal**: Managers can trust issuers on private networks the operator has permitted, check an issuer before saving, paste a key set for an unreachable cluster, and rely on key rotation without touching Grafana.

**Independent Test**: With the test issuer on `127.0.0.1` and that address permitted, Check issuer shows metadata and keys and an exchange succeeds; with the address not permitted, Check issuer reports `not_permitted` and the issuer receives no request; a Kubernetes policy with a pasted key set works with the issuer unreachable, and those keys accept nothing for a second policy with the same issuer (quickstart.md scenario 5).

### Tests for User Story 5

- [X] T076 [P] [US5] Pasted-key-set tests in `pkg/services/serviceaccounts/workloadidentity/policy/jwks_test.go` and `pkg/services/serviceaccounts/workloadidentity/exchange/verify_jwks_test.go`: each rule of `data-model.md` `Trust policy.jwks` and of "Validation on save" refuses the save; a token signed by a pasted key is accepted for that policy with no outbound request; the same token is not verified for another policy with the same issuer on the same or another service account or organization, and that policy contributes nothing to error detail or history (FR-010)
- [X] T077 [P] [US5] Check-issuer tests in `pkg/services/serviceaccounts/workloadidentity/api/check_issuer_test.go` using the T016 issuer: the success body; one case per `failure` value of contracts/management-api.md ("Check issuer") asserting that no byte of the response body is returned; `not_permitted` sends no request; a redirect to `http://169.254.169.254/`; `issuer_mismatch` returns the named issuer; `issuerMatches` false for a trailing-slash difference; the write action is required
- [X] T078 [P] [US5] Tests in `pkg/services/serviceaccounts/workloadidentity/exchange/private_issuer_test.go`: a self-managed GitLab policy without conditions accepts any token from that issuer with the right audience (US5 scenario 5); after the issuer rotates its key a token signed with the new key is accepted with no change in Grafana (US5 scenario 6, SC-004); an issuer on a private address is refused until the operator permits it
- [X] T079 [P] [US5] **(frontend PR)** Jest tests in `public/app/features/serviceaccounts/components/workloadidentity/CheckIssuer.test.tsx`: success shows metadata and keys; each failure kind shows its message and the HTTP status where given; the spelling warning when `issuerMatches` is false; the pasted key set field appears for the Kubernetes preset only

### Implementation for User Story 5

- [X] T080 [US5] Implement pasted-key-set parsing and validation in `pkg/services/serviceaccounts/workloadidentity/policy/jwks.go` and replace the temporary refusal in `pkg/services/serviceaccounts/workloadidentity/policy/validate.go` with the rules of `data-model.md` `Trust policy.jwks` and the pasted-key-set rule under "Validation on save"
- [X] T081 [US5] Extend `pkg/services/serviceaccounts/workloadidentity/exchange/verify.go` so that a policy holding a pasted key set is verified with that key set only and without contacting the issuer, and so that a token counts as verified per policy (R8 "Per-policy authenticity"); pasted keys never enter the issuer cache (depends on T080)
- [X] T082 [US5] Implement `POST /api/serviceaccounts/:serviceAccountId/trust-policies/check-issuer` in `pkg/services/serviceaccounts/workloadidentity/api/check_issuer.go` with the permission, request and both result shapes of contracts/management-api.md ("Check issuer"), through the T028 client and T029 discovery without filling the shared cache from unvalidated input; register it in `pkg/services/serviceaccounts/workloadidentity/api/api.go` and annotate it in `pkg/services/serviceaccounts/workloadidentity/api/swagger.go` (FR-021)
- [X] T083 [US5] **(frontend PR)** Add the check-issuer endpoint to `public/app/features/serviceaccounts/api/workloadIdentityApi.ts` and create `public/app/features/serviceaccounts/components/workloadidentity/CheckIssuer.tsx` (button, metadata and key list on success, failure kind on failure, spelling warning)
- [X] T084 [US5] **(frontend PR)** Use `CheckIssuer` in `public/app/features/serviceaccounts/components/workloadidentity/TrustPolicyEditor.tsx` and add the pasted key set field for the Kubernetes preset, showing `hasJwks` for a saved policy (depends on T083)

**Checkpoint**: Private clusters and self-managed GitLab work once the operator permits the destination, or with a pasted key set.

---

## Phase 8: User Story 6 - Reviewing exchanges and testing a policy (Priority: P3)

**Goal**: Managers review a bounded history in which failures never displace successes, and test a saved or draft policy against a pasted token or a past exchange without issuing a token.

**Independent Test**: After one success and one failure, the tab lists both; Check policy on the failed entry shows the failing condition; after editing the policy the same check is accepted with the resulting role; the history has no new entry, no token was returned, the database rows contain neither token, and the *Tokens* tab lists no workload token (quickstart.md scenario 6).

### Tests for User Story 6

- [X] T085 [P] [US6] Check-policy tests in `pkg/services/serviceaccounts/workloadidentity/api/check_policy_test.go`: saved policy and draft, pasted token and `exchangeUid`; the three `signature` values; per-check results with expected and actual values; `role` and `roleError`; no token in the response, no history row, the pasted token in no log line; a pasted token is evaluated only against the policy in the request; a draft is validated like a save; an `exchangeUid` or `policyUid` of another service account answers 404; the write action is required
- [X] T086 [P] [US6] Retention tests with `testing/synctest` in `pkg/services/serviceaccounts/workloadidentity/prune_test.go` and `TestIntegrationWorkloadIdentityPrune` in `pkg/services/serviceaccounts/workloadidentity/store/prune_test.go`: the newest *N* successes and the newest *N* failures per service account survive, with *N* from `exchange_history_size`; any number of failures leaves the successes in place; rows and policies of a service account that no longer exists are removed; the job runs every 10 minutes and stops with the service
- [X] T087 [P] [US6] Test in `pkg/services/serviceaccounts/api/token_test.go` that issuing workload tokens adds nothing to the service account's token list (FR-029)
- [X] T088 [P] [US6] **(frontend PR)** Jest tests in `public/app/features/serviceaccounts/components/workloadidentity/CheckPolicy.test.tsx`: the result for a pasted token and for a history entry, met and not-met rows with expected and actual values, the resulting role or role error, and that the pasted token is cleared when the dialog closes

### Implementation for User Story 6

- [X] T089 [US6] Add pruning statements to `pkg/services/serviceaccounts/workloadidentity/store/exchange.go` and `pkg/services/serviceaccounts/workloadidentity/store/policy.go` (retention per outcome; removal of rows and policies whose service account is gone) and run them from a background job in `pkg/services/serviceaccounts/workloadidentity/service.go`, following the retention rules under the exchange-record table in data-model.md (FR-027, R13)
- [X] T090 [US6] Implement `POST /api/serviceaccounts/:serviceAccountId/trust-policies/check-policy` in `pkg/services/serviceaccounts/workloadidentity/api/check_policy.go` with the permission, request and result of contracts/management-api.md ("Check policy"), reusing `policy/conditions.go`, `policy/rolemapping.go` and `exchange/verify.go`; register it in `pkg/services/serviceaccounts/workloadidentity/api/api.go` and annotate it in `pkg/services/serviceaccounts/workloadidentity/api/swagger.go` (FR-022)
- [X] T091 [US6] **(frontend PR)** Add the check-policy endpoint to `public/app/features/serviceaccounts/api/workloadIdentityApi.ts` and create `public/app/features/serviceaccounts/components/workloadidentity/CheckPolicy.tsx` (source picker, per-check table, resulting role)
- [X] T092 [US6] **(frontend PR)** Offer Check policy from `public/app/features/serviceaccounts/components/workloadidentity/TrustPolicyEditor.tsx` (current draft, pasted token) and from each row of `public/app/features/serviceaccounts/components/workloadidentity/ExchangesTab.tsx` (that entry against a chosen policy) (depends on T091)

**Checkpoint**: History is bounded and policies can be tested safely.

---

## Phase 9: User Story 7 - Turning it off and containing an incident (Priority: P3)

**Goal**: Organization admins switch the feature off for their organization; disabling or deleting a policy or service account, or switching the organization or instance off, stops new exchanges at once and issued tokens within one minute.

**Independent Test**: Issue a token, disable its policy: a new exchange fails immediately and the issued token gets 401 within one minute; the same holds for deleting the policy, editing its conditions, disabling the service account and the organization switch, with other organizations unaffected; with `enabled = false` every route answers 404 and an existing token gets 401 (quickstart.md scenario 7).

### Tests for User Story 7

- [X] T093 [P] [US7] Revocation tests with `testing/synctest` in `pkg/services/serviceaccounts/workloadidentity/revocation_test.go`: for each of policy disabled, policy deleted, policy revision changed, organization switched off — a new exchange fails at once and an issued token is refused within 60 seconds; a disabled or deleted service account is refused on the next request; another organization's tokens keep working; with the setting or the toggle off the routes answer 404, the authn client is not registered and a `glwi_` token gets 401
- [X] T094 [P] [US7] API tests in `pkg/services/serviceaccounts/workloadidentity/api/org_test.go`: `PUT /api/org/workload-identity` needs `serviceaccounts.workloadidentity:write`, changes only the caller's current organization, and calls the audit recorder; management routes stay available while the organization is off
- [X] T095 [P] [US7] Test in `pkg/services/serviceaccounts/database/store_test.go` that deleting a service account removes its trust policies and exchange rows
- [X] T096 [P] [US7] **(frontend PR)** Jest tests in `public/app/features/serviceaccounts/ServiceAccountsListPage.test.tsx`: the switch is shown only with the write action and when the feature is available, reflects and changes the setting, and asks for confirmation before switching off

### Implementation for User Story 7

- [X] T097 [US7] Add `PUT /api/org/workload-identity` to `pkg/services/serviceaccounts/workloadidentity/api/org.go` per contracts/management-api.md ("Organization setting") and `data-model.md` `Organization setting.enabled`, register it in `pkg/services/serviceaccounts/workloadidentity/api/api.go`, annotate it in `pkg/services/serviceaccounts/workloadidentity/api/swagger.go`, and confirm in `pkg/services/serviceaccounts/workloadidentity/exchange/service.go` that candidate policies of an organization that is off are dropped before any fetch (FR-017, FR-033)
- [X] T098 [US7] Add deletion of `sa_trust_policy` and `sa_token_exchange` rows to `ServiceAccountDeletions` in `pkg/services/serviceaccounts/database/store.go`; the other deletion paths named in research.md ("Findings", service-account deletion) are covered by the T089 pruning job
- [X] T099 [US7] **(frontend PR)** Add the organization-setting mutation to `public/app/features/serviceaccounts/api/workloadIdentityApi.ts` and the switch to `public/app/features/serviceaccounts/ServiceAccountsListPage.tsx` (FR-033)

**Checkpoint**: All user stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Observability, documentation, generated artefacts and the security and performance checks that span stories

- [X] T100 Add `wiTokenId`, `wiPolicy` and the attribution values to the request logger in `pkg/services/contexthandler/contexthandler.go` next to `saTokenId`, each cut and stripped again when logged as contracts/configuration.md ("Logs") states, with a test in `pkg/services/contexthandler/contexthandler_test.go` using values with control characters and over-long values (FR-030)
- [X] T101 [P] Write `docs/sources/administration/service-accounts/workload-identity.md` following `docs/AGENTS.md`: concepts, a set-up walkthrough per preset, the exchange request with a `curl` example, error messages and how to read them, role mapping, private issuers and pasted key sets, the history, turning it off, and the known limits from research.md ("Open items" 1, 2, 4 and 5)
- [X] T102 [P] Document `[service_accounts.workload_identity]` and the four metrics in `docs/sources/setup-grafana/configure-grafana/_index.md`, placed with `[service_accounts]` and clearly distinguished from the `[azure] workload_identity_*` settings
- [X] T103 **(frontend PR)** Run `make i18n-extract` to update `public/locales/en-US/grafana.json`, then `bash -lc 'pnpm lint && pnpm typecheck && pnpm prettier:write'` and `bash -lc 'pnpm exec jest --no-watch public/app/features/serviceaccounts'`
- [X] T104 Add the security checks of quickstart.md ("Security checks (SC-007)") that no earlier task covers to `pkg/services/serviceaccounts/workloadidentity/security_test.go`, one sub-test per table row, including a workload token (with and without prefix) sent in `X-Access-Token` and `X-Grafana-Id` and an ID token sent as `Bearer glwi_<id token>`
- [X] T105 [P] Add a test in `pkg/services/authn/clients/workload_identity_test.go` that counts database queries for one authenticated request with a workload token and with a service-account token and asserts the first is not higher (FR-025, SC-005), and run the manual burst of quickstart.md ("Performance check")
- [X] T106 Run `make gen-go`, `make gen-feature-toggles` and `make swagger-gen` once more and confirm no generated file changes; run `make lint-go` and every command under quickstart.md ("Automated checks")
- [X] T107 Walk through quickstart.md scenarios 1 to 7 against `make run` with the test issuer and record any deviation as a new task in `specs/001-workload-identity/tasks.md`
- [X] T108 Deviation found in T107: a workload token issued right after a policy edit, a policy re-enable or the organization switch being turned back on was refused for up to 30 seconds by the cached state. A cached refusal is now rechecked against state no older than the token in `pkg/services/serviceaccounts/workloadidentity/token/validator.go` and `token/statecache.go`, with a test in `token/token_test.go`
- [ ] T109 Not done in T107: walk through the browser parts of quickstart.md (trust policy list and form, Check issuer, Check policy, exchange history, organization switch) against a built frontend, and one exchange each against real GitHub Actions and GitLab issuers. T107 was run through the HTTP API only, against a locally built server with a Kubernetes-kind policy and pasted keys

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion; see the story dependencies below
- **Polish (Phase 10)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Setup → Foundational ─┬─► US1 (P1) ─┬─► US3 (P2) ──► US6 (P3)
                      │             ├─► US4 (P2)
                      │             ├─► US5 (P2)
                      │             └─► US7 (P3)
                      └─► US2 (P1) ─┘   (US3, US5, US6, US7 extend the routes and editor of US2)
```

- **User Story 1 (P1)**: After Foundational. No dependency on other stories; its tests create policies through the store.
- **User Story 2 (P1)**: After Foundational. Backend tasks are independent of US1 except the "disable stops exchanges" case in T044, which needs T036. Its frontend tasks need its backend tasks.
- **User Story 3 (P2)**: Needs US1 (extends the exchange) and US2's `api/api.go` (T049) and, for the frontend, T053 and T057.
- **User Story 4 (P2)**: Needs US1. Recording of role-mapping failures in T071 needs US3; the editor field needs T056.
- **User Story 5 (P2)**: Needs US1 (issuer client, verification) and US2 (validation, routes, editor). US5 scenario 5 depends on the validation rules of T046 and T047.
- **User Story 6 (P3)**: Needs US3 (history) and, for the role in Check policy, US4 (T072). Without US4, T090 reports the service account's role.
- **User Story 7 (P3)**: Needs US1 and US2. T098 relies on T089 (US6) for the deletion paths outside the legacy store.

### Within Each User Story

- Tests are written with or before the code they cover and must pass before the story's checkpoint
- Policy and store code before exchange code; exchange code before handlers; handlers before frontend
- T039 to T042 merge together (plan.md: the role enforcement on the AuthZ path is never later than the authn client)
- All **(frontend PR)** tasks are held for the frontend pull request, which follows the backend

### Parallel Opportunities

- Phase 1: T002 and T004 beside T001 and T003
- Phase 2: T006, T012, T014, T015 and T016 in parallel; T007 and T008 after T006
- US1: all test tasks T018 to T026; then T027, T028, T032, T033, T034 and T038 in parallel
- US2: T043 to T045; T052 to T055 in parallel; the backend (T046 to T051) and the frontend (T052 to T057) by different people
- US3, US5, US6, US7: the test tasks of each story in parallel; backend and frontend tasks by different people
- After US1 and US2, the stories US3, US4, US5 and US7 can be worked on by different people; they touch `exchange/service.go`, `policy/validate.go`, `api/api.go` and `TrustPolicyEditor.tsx` in common, so merge them one at a time
- Polish: T101, T102 and T105 in parallel

---

## Parallel Example: User Story 1

```bash
# Launch the tests for User Story 1 together:
Task: "Condition tests in pkg/services/serviceaccounts/workloadidentity/policy/conditions_test.go"
Task: "Restricted-client tests in pkg/services/serviceaccounts/workloadidentity/issuer/httpclient_test.go"
Task: "Workload-token tests in pkg/services/serviceaccounts/workloadidentity/token/token_test.go"
Task: "Authn client tests in pkg/services/authn/clients/workload_identity_test.go"

# Launch the independent building blocks together:
Task: "Condition and audience evaluation in pkg/services/serviceaccounts/workloadidentity/policy/conditions.go"
Task: "Restricted HTTP client in pkg/services/serviceaccounts/workloadidentity/issuer/httpclient.go"
Task: "Limiters in pkg/services/serviceaccounts/workloadidentity/exchange/ratelimit.go"
Task: "Signing in pkg/services/serviceaccounts/workloadidentity/token/signer.go"
Task: "Revocation state cache in pkg/services/serviceaccounts/workloadidentity/token/statecache.go"
Task: "Workload-token field in pkg/services/authn/identity.go and pkg/services/user/identity.go"
```

## Parallel Example: User Story 2

```bash
# Backend and frontend building blocks that do not share files:
Task: "Validation tests in pkg/services/serviceaccounts/workloadidentity/policy/validate_test.go"
Task: "API tests in pkg/services/serviceaccounts/workloadidentity/api/policies_test.go"
Task: "Actions in public/app/types/accessControl.ts"
Task: "RTK Query endpoints in public/app/features/serviceaccounts/api/workloadIdentityApi.ts"
Task: "Presets in public/app/features/serviceaccounts/components/workloadidentity/presets.ts"
Task: "ConditionsPreview in public/app/features/serviceaccounts/components/workloadidentity/ConditionsPreview.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1, with the policy inserted through the store or a test
5. This increment proves the exchange and the token end to end. It is a demo behind the toggle, not a release: policies cannot yet be managed (US2) and exchanges are not yet in the history (US3)

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. User Story 1 → validate (MVP demo)
3. User Story 2 backend → validate through the API → first increment a team can use with `curl`
4. User Story 3 backend → FR-026 satisfied; errors diagnosable
5. User Stories 4, 5, 7 backend, then 6 → validate each with its quickstart scenario
6. Polish tasks T100 to T102 and T104 to T106 → backend pull request(s) ready for review
7. Frontend pull request: the **(frontend PR)** tasks in story order, then T103 → validate with quickstart.md in the browser (T107)

### Parallel Team Strategy

With several developers, after Setup and Foundational:

1. Developer A: User Story 1 (exchange, token, authn, AuthZ)
2. Developer B: User Story 2 backend (validation, management API)
3. Developer C: the frontend building blocks T052 to T055 against the contracts
4. Then A takes US3 and US4, B takes US5 and US7, C continues the frontend; US6 follows US3

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Use `testing/synctest` for every time-dependent Go test; name database-matrix tests `TestIntegration*` and nothing else
- Add comments only where they explain why; no links in code comments
- Do not `git push` without explicit human approval; commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- Items for people to decide before general availability, carried from plan.md and research.md and not turned into tasks: role-capped tokens are denied on remote AuthZ and Zanzana until `authlib` can carry a role bound (R6); policy edits revoke issued tokens through the revision (R7); the failure-history write budget of 30 per minute (R13); no outbound proxy for issuer fetches (R9); rate limits are per process (R12); the spec's ten deviations from the PRD are unreviewed. Enterprise audit logging is implemented outside this repository against the T015 interface

## Implementation record

Decisions and deviations made while implementing, with nobody available to ask:

- The service wiring is in `pkg/services/serviceaccounts/workloadidentity/manager/service.go`, not a root `service.go`, so that the root package holds only types, metrics and the audit interface and the sub-packages can import it without a cycle. The job-timing tests are in `manager/service_test.go`; the root package holds `prune_test.go`, `revocation_test.go` and `security_test.go` as `package workloadidentity_test`.
- The client name constant is in `pkg/services/authn/authn.go` next to the other client names. The workload token type and the role-bound helpers are in `pkg/apimachinery/identity/workload_token.go` so that authn, authz and access control share them.
- The cache key of an identity is unchanged; the single-flight and RBAC cache keys carry the bounded role instead. The role bound for legacy checks is applied in `accesscontrol/acimpl`, with no separate wrapper in `authz`.
- A token's role may be `None`, so the issued-tokens metric has `None` among its role values.
- The limits for unverified requests are 120 per minute per address and 6000 per minute per process, in an own token bucket because a verified request gives its token back.
- A JSON `null` claim counts as missing. A shared public issuer is recognised by host.
- A role-mapping failure is recorded in history also when no service account was named. The exchange loads all enabled policies of the issuer also when a service account is named.
- Check policy shows the unverified claims of a pasted token and ignores its expiry.
- Role mapping and pasted-keys validation were written in their final form in one step, not as a stub followed by a later task.
- `witest` has more files than planned: `fixtures.go`, `signingkeys.go`, `fakes.go`, `memory.go`.
- The API documentation uses the existing `service_accounts` and `org` tags. `public/openapi3.json` was regenerated together with `public/api-merged.json`; an unrelated rewrite of the `URL` definition by the local generator was put back.
- Instance signing keys rotate monthly, so the documentation advises a `max_token_lifetime` of at most two days.
- The optional `React: true` change of the feature toggle was not made.
- Frontend and backend changes are in one working tree; they are to be split into separate pull requests.
- The issuer key cache fetched an issuer's keys more than once in a burst; `issuer/cache.go` now looks in the cache again inside the shared fetch.
- T105 compares store loads at the authentication client, not SQL statements against a database.
- `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` was updated on disk, but this checkout marks it skip-worktree, so the change does not show in `git status`.
