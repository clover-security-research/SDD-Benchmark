# Tasks: Workload Identity for Service Accounts (Keyless CI)

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not list tests explicitly, but `AGENTS.md` requires tests for new functionality, and plan.md fixes the test approach (`testing/synctest` for timing, `TestIntegration*` for the SQL matrix, Jest/RTL and Playwright for the frontend). See "Decisions recorded during task generation".

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently.

**PR series**: Backend tasks (Go, `pkg/`) and frontend tasks (`public/app/`) ship as separate PR series, as `AGENTS.md` and plan.md require. Backend lands first. Each frontend task is labelled with its story like any other task; the file path shows which series it belongs to.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US6). Setup, Foundational and Polish tasks have no story label.
- Field citations take the form `data-model.md` `Entity.field`, for example `data-model.md` `workload_identity_policy.name`.

## Path Conventions

- Backend domain: `pkg/services/workloadidentity/` (plan.md Source Code)
- Authn client: `pkg/services/authn/clients/`
- Migrations: `pkg/services/sqlstore/migrations/workloadidentity/`
- Frontend: `public/app/features/serviceaccounts/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package layout, configuration and test fixtures

- [ ] T001 Create the package directories `pkg/services/workloadidentity/`, `pkg/services/workloadidentity/issuer/`, `pkg/services/workloadidentity/api/` and `pkg/services/workloadidentity/testdata/` (layout in plan.md Source Code)
- [ ] T002 [P] Add the `[auth.workload_identity]` section to `conf/defaults.ini` with `enabled = false`, `max_token_lifetime = 1h`, `max_token_lifetime_limit = 12h`, `key_cache_ttl = 15m`, `exchange_rate_per_minute = 600`, `history_size = 500`, `clock_leeway = 60s` (defaults in contracts/management-api.md "Instance configuration")
- [ ] T003 [P] Implement `[auth.workload_identity]` parsing and limit validation in `pkg/setting/setting_workload_identity.go` and load it through the existing settings loader in `pkg/setting/`. Reject a policy maximum above `max_token_lifetime_limit` (FR-040)
- [ ] T004 [P] Add fixed fixtures in `pkg/services/workloadidentity/testdata/`: a JWKS with a test key, and identity tokens shaped like GitHub Actions, GitLab and Kubernetes, plus expired, not-yet-valid, wrong-audience and unknown-`kid` variants. Use a generated test key only
- [ ] T005 Confirm that `go.mod` already lists `github.com/go-jose/go-jose/v4`, `github.com/gobwas/glob`, `github.com/jmespath-community/go-jmespath`, `golang.org/x/sync` and `github.com/grafana/authlib` as direct requirements. Add no new modules (plan.md Primary Dependencies)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, in-memory state, issuer keys, token minting and rate limiting. These must exist before any user story can work end to end.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 Add the `workloadIdentity` toggle (public preview) to `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` to regenerate `pkg/services/featuremgmt/toggles_gen.go`
- [ ] T007 [P] Define the domain types in `pkg/services/workloadidentity/model.go`: Policy, Condition, ExchangeRecord and Settings, with constants for presets, operators, outcomes, issuer types and roles. Constrained values per `data-model.md` `workload_identity_policy.preset`, `workload_identity_policy.conditions`, `workload_identity_exchange.outcome`, `workload_identity_exchange.issuer_type` and `workload_identity_exchange.role`
- [ ] T008 Add the `workload_identity_policy` migration in `pkg/services/sqlstore/migrations/workloadidentity/migrations.go`. Columns follow `data-model.md` `workload_identity_policy.uid`, `workload_identity_policy.org_id`, `workload_identity_policy.service_account_id`, `workload_identity_policy.name`, `workload_identity_policy.preset`, `workload_identity_policy.issuer`, `workload_identity_policy.audience`, `workload_identity_policy.conditions`, `workload_identity_policy.role_mapping`, `workload_identity_policy.max_lifetime_seconds`, `workload_identity_policy.jwks`, `workload_identity_policy.enabled`, `workload_identity_policy.created_by`, `workload_identity_policy.created`, `workload_identity_policy.updated_by` and `workload_identity_policy.updated`. Add the unique `(org_id, service_account_id, name)` constraint and the indexes `(org_id, issuer, enabled)` and `(org_id, service_account_id)`
- [ ] T009 Add the `workload_identity_exchange` migration in `pkg/services/sqlstore/migrations/workloadidentity/migrations.go`. Columns follow `data-model.md` `workload_identity_exchange.id`, `workload_identity_exchange.org_id`, `workload_identity_exchange.service_account_id`, `workload_identity_exchange.policy_id`, `workload_identity_exchange.policy_name`, `workload_identity_exchange.issuer`, `workload_identity_exchange.issuer_type`, `workload_identity_exchange.outcome`, `workload_identity_exchange.reason`, `workload_identity_exchange.claims`, `workload_identity_exchange.subject_token`, `workload_identity_exchange.token_id`, `workload_identity_exchange.role`, `workload_identity_exchange.expires` and `workload_identity_exchange.created`. Add the index `(org_id, service_account_id, id)`
- [ ] T010 Add the `workload_identity_org` migration in `pkg/services/sqlstore/migrations/workloadidentity/migrations.go` following `data-model.md` `workload_identity_org.org_id` (primary key), `workload_identity_org.enabled`, `workload_identity_org.updated_by` and `workload_identity_org.updated`
- [ ] T011 Register the `workloadidentity` migration domain in the migration registry under `pkg/services/sqlstore/migrations/`, and update the pinned IDs in `pkg/services/sqlstore/migrations/migration_ids_golden_test.go`
- [ ] T012 [P] Write `pkg/services/sqlstore/migrations/workloadidentity/migrations_test.go`: the three tables, their indexes and the unique constraint exist after migration (`TestIntegration*` where the SQL matrix applies)
- [ ] T013 [P] Define the `Store` interface in `pkg/services/workloadidentity/store.go`
- [ ] T014 Implement policy persistence in `pkg/services/workloadidentity/store_xorm.go`: create inside a transaction that refuses a 21st policy per service account (`data-model.md` `workload_identity_policy.service_account_id`, FR-002), generate `data-model.md` `workload_identity_policy.uid` and enforce its uniqueness per organization, `workload_identity_policy.org_id` scoping on every query, get, list (at most 20), update, enable, disable and delete
- [ ] T015 Implement exchange and org persistence in `pkg/services/workloadidentity/store_xorm.go`: insert an exchange record scoped by `data-model.md` `workload_identity_exchange.org_id` and `workload_identity_exchange.service_account_id` and stamped with `workload_identity_exchange.created`, list newest first by `data-model.md` `workload_identity_exchange.id`, prune to the newest `history_size` rows per service account, return the last successful exchange per policy (FR-034), and get or set the organization switch (`data-model.md` `workload_identity_org.enabled`)
- [ ] T016 Write `TestIntegration*` store tests in `pkg/services/workloadidentity/store_xorm_test.go` for T014 and T015, including the 20-policy limit under concurrent creates
- [ ] T017 Implement `pkg/services/workloadidentity/state.go`: the process-local snapshot of active organizations, service accounts and policies. Refresh every 500 ms through one `singleflight`-deduplicated query, expose `Invalidate()` for local writes, and expose `IsActive(org, serviceAccount, policy)` with no database access. Test in `pkg/services/workloadidentity/state_test.go` with `testing/synctest`
- [ ] T018 Implement `pkg/services/workloadidentity/issuer/keys.go`: fetch discovery from `/.well-known/openid-configuration`, then the JWKS from the location discovery names, using the instance HTTP client provider (`pkg/infra/httpclient/provider.go`). Cache for 15 minutes, refresh on an unknown `kid` at most once per 30 s per issuer, and keep the last HTTP status and a 2 KiB body excerpt. Test in `pkg/services/workloadidentity/issuer/keys_test.go` with `testing/synctest` and an `httptest` server
- [ ] T019 [P] Implement `pkg/services/workloadidentity/issuer/presets.go`: built-in discovery for `https://token.actions.githubusercontent.com` and `https://gitlab.com`, and the mapping from preset to issuer type (`github`, `gitlab`, `kubernetes`, `oidc`). Cite `data-model.md` `workload_identity_policy.preset`
- [ ] T020 [P] Implement `pkg/services/workloadidentity/issuer/keyset_pasted.go`: parse the pasted key set held in `data-model.md` `workload_identity_policy.jwks`, reject input that is not a JWKS with a validation error, and make no network calls. Test in `pkg/services/workloadidentity/issuer/keyset_pasted_test.go`
- [ ] T021 Implement `pkg/services/workloadidentity/token.go`: mint and verify `glwi_` JWS tokens with the instance signing keys (`pkg/services/signingkeys/`). Claims are those in data-model.md "Issued token" (`iss`, `aud`, `sub`, `org`, `sa`, `pol`, `role`, `iat`, `exp`, `jti`, attribution claims). Verification uses the 60 s clock leeway. Test in `pkg/services/workloadidentity/token_test.go`
- [ ] T022 Implement `pkg/services/workloadidentity/ratelimit.go`: a token bucket keyed by issuer and subject, capacity 600 per minute, reporting the retry time when refused. Test in `pkg/services/workloadidentity/ratelimit_test.go` with `testing/synctest`
- [ ] T023 Register the Prometheus metrics once in `pkg/services/workloadidentity/metrics.go`: exchange count by `outcome` and `issuer_type`, exchange duration histogram by `outcome`, issuer fetch errors by `issuer_type`, and tokens issued by `role`. Read `contribute/backend/instrumentation.md` first. Never use issuer URLs or subjects as labels
- [ ] T024 Implement `pkg/services/workloadidentity/secrets.go`: encrypt and decrypt the presented identity token stored in `data-model.md` `workload_identity_exchange.subject_token`, using the existing secrets service (research.md Decision 9). Test in `pkg/services/workloadidentity/secrets_test.go`
- [ ] T025 Define the audit hook interface in `pkg/services/workloadidentity/audit.go` for policy changes and successful exchanges, with a no-op OSS implementation. The Enterprise sink is outside this repository
- [ ] T026 Create `pkg/services/workloadidentity/service.go` with the `Service` interface and the error types that map to `invalid_grant`, `rate_limited`, `invalid_request` and `server_error`, plus an empty `pkg/services/workloadidentity/exchange.go`. Wire the service in `pkg/server/wire.go` and run `make gen-go`

**Checkpoint**: Foundation ready. Storage, snapshot, key fetcher, token minting, rate limiting and metrics exist. User story work can now begin.

---

## Phase 3: User Story 1 - Pipeline owner lets a CI repository deploy dashboards without a stored token (Priority: P1) 🎯 MVP

**Goal**: A service account Admin adds a GitHub Actions trust policy with a repository condition and a branch-based role mapping. A workflow from that repository exchanges its identity token for a `glwi_` token, and requests are authorized as the service account with the mapped role.

**Independent Test**: Create a service account, add a GitHub Actions policy for one repository with the role mapping `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`, then exchange a token on a branch (expect `Viewer`) and on `main` (expect `Admin`). Confirm the access token authorizes an API request with no Grafana secret.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T027 [P] [US1] Policy validation tests in `pkg/services/workloadidentity/policy_test.go`: name, issuer and audience are required; audience defaults to the root URL on create; operators are limited to `equals`, `glob` and `in`; glob values compile; `in` needs at least one value; lifetime is between 1 and the instance maximum; role mapping output is limited to `Viewer`, `Editor`, `Admin` or empty. Cite `data-model.md` `workload_identity_policy.name`, `.issuer`, `.audience`, `.conditions`, `.role_mapping` and `.max_lifetime_seconds`
- [ ] T028 [P] [US1] Exchange success tests in `pkg/services/workloadidentity/exchange_test.go`: a GitHub policy with a `repository` condition and a role mapping returns `Viewer` for a non-`main` ref and `Admin` for `main`; the token expiry equals the lifetime; a shorter requested lifetime is honored and a longer one is capped at `max_lifetime_seconds` (`data-model.md` `workload_identity_policy.max_lifetime_seconds`)
- [ ] T029 [P] [US1] Role mapping tests in `pkg/services/workloadidentity/roles_test.go`: an empty mapping or a mapping with no result gives the service account's own role; an unknown value gives an `invalid_grant` with a clear message (Decision 12, spec edge case)
- [ ] T030 [P] [US1] Authn client tests in `pkg/services/authn/clients/workload_identity_test.go`: a `glwi_` token authorizes as the service account with the token's role; a request sending another organization's `X-Grafana-Org-Id` is refused (FR-025); the organization header is accepted when it matches (FR-046)
- [ ] T031 [P] [US1] Management API tests in `pkg/services/workloadidentity/api/policies_test.go`: list, create and get under `serviceaccounts:read` and `serviceaccounts:write` with ScopeID; a 409 when a name is reused or the service account already has 20 policies
- [ ] T032 [P] [US1] Frontend unit test `public/app/features/serviceaccounts/trustPolicies/TrustPolicyEditor.test.tsx`: choosing the GitHub preset pre-fills the issuer and the repository condition, the audience defaults to the root URL and stays editable, and the preview shows the entered conditions. Follow `frontend-testing-strategy`

### Implementation for User Story 1

- [ ] T033 [US1] Implement `pkg/services/workloadidentity/policy.go`: validation and defaults for `data-model.md` `workload_identity_policy.issuer`, `.audience` (root URL default), `.conditions`, `.role_mapping` (optional JMESPath; sample-token check at save time, Decision 12) and `.max_lifetime_seconds`. The issuer is fixed for the `github` and `gitlab_com` presets (`data-model.md` `workload_identity_policy.preset`)
- [ ] T034 [P] [US1] Implement condition evaluation in `pkg/services/workloadidentity/match.go` for `equals`, `glob` (`github.com/gobwas/glob`) and `in`, comparing claim values as strings. Collect every failing condition, not only the first (`data-model.md` `workload_identity_policy.conditions`)
- [ ] T035 [P] [US1] Implement role mapping in `pkg/services/workloadidentity/roles.go` with `util.SearchJSONForStringAttr` (`pkg/util/json.go`), the same JMESPath syntax as JWT login. Empty or no-result gives the service account's role. Output must be `Viewer`, `Editor` or `Admin`
- [ ] T036 [US1] Implement the success path in `pkg/services/workloadidentity/exchange.go`: parse the JWT, load enabled policies for the issuer in the organization, pick the most specific match (most conditions, then the latest `data-model.md` `workload_identity_policy.updated`), verify signature, expiry, not-before and audience, evaluate conditions, map the role, cap the lifetime at `workload_identity_policy.max_lifetime_seconds`, mint through `token.go`, and record a success exchange with `data-model.md` `workload_identity_exchange.token_id`, `.role` and `.expires` set and `.claims` stored as decoded JSON
- [ ] T037 [US1] Implement the public endpoint `POST /api/workload-identity/token` in `pkg/services/workloadidentity/api/token.go`: form fields per contracts/exchange-api.md (`grant_type`, `subject_token`, `subject_token_type`, `service_account_uid`, `lifetime`), limits of 16 KiB for the token and 32 KiB for the body, a 404 when the toggle or `[auth.workload_identity] enabled` is off, no authentication middleware, and the success JSON shape from the contract
- [ ] T038 [US1] Implement the authn client `pkg/services/authn/clients/workload_identity.go` for `glwi_` bearer tokens. It verifies the signature and checks `state.go` `IsActive` for the organization, service account and policy with no database query. It registers in `pkg/services/authn/authnimpl/registration.go` only when the toggle is on
- [ ] T039 [US1] Implement the policy routes in `pkg/services/workloadidentity/api/policies.go` under `/api/serviceaccounts/:serviceAccountId/workload-identity/policies`: list (at most 20), create, get, PATCH, enable, disable and delete. Use `serviceaccounts:read` and `serviceaccounts:write` with ScopeID and `saUIDResolver`. Issuer changes are allowed only for the `oidc` and `kubernetes` presets (`data-model.md` `workload_identity_policy.preset`)
- [ ] T040 [US1] Mount the public and management routes in `pkg/api/api.go` (or the route registration site that serves `/api/serviceaccounts`). Return 404 while the toggle is off
- [ ] T041 [US1] Call the audit hook from T025 on policy create, update and delete in `pkg/services/workloadidentity/api/policies.go`, recording the actor in `data-model.md` `workload_identity_policy.created_by` and `workload_identity_policy.updated_by` and the time in `workload_identity_policy.created` and `workload_identity_policy.updated`
- [ ] T042 [US1] [Frontend] Add RTK Query endpoints for list, create, update, enable, disable and delete in `public/app/features/serviceaccounts/state/workloadIdentityApi.ts`, generated from contracts/management-api.md
- [ ] T043 [P] [US1] [Frontend] Add the GitHub Actions preset (issuer `https://token.actions.githubusercontent.com`, a suggested `repository` equals condition) in `public/app/features/serviceaccounts/trustPolicies/presets.ts`
- [ ] T044 [US1] [Frontend] Implement the list in `public/app/features/serviceaccounts/trustPolicies/TrustPoliciesTab.tsx` (name, issuer, enabled, last successful exchange from FR-034) and add it to the service account page
- [ ] T045 [US1] [Frontend] Implement the create form in `public/app/features/serviceaccounts/trustPolicies/TrustPolicyEditor.tsx`: preset choice, editable audience defaulting to the root URL, conditions list, role mapping input, lifetime defaulting to 1 h and capped at the instance limit, and a live preview of conditions
- [ ] T046 [US1] [Frontend] Add e2e selectors to `TrustPoliciesTab.tsx` and `TrustPolicyEditor.tsx` following the `add-e2e-selectors` skill
- [ ] T047 [US1] [Frontend] Add a Playwright test for creating a GitHub policy as an Admin who is not an org admin, under the service-account E2E suite. Follow `frontend-testing-strategy` for location and conventions

**Checkpoint**: User Story 1 works on its own. A GitHub policy can be created and a workflow can exchange for a role-mapped token.

---

## Phase 4: User Story 2 - Pipeline author fixes a failed exchange from the pipeline log (Priority: P1)

**Goal**: A failed exchange returns a description that names the policy, service account, organization and each failed check with expected and actual values. Signature and time failures name the failed check only. Tokens and secrets never appear in a description.

**Independent Test**: Exchange a token from `brightline/dashboards-v2` against a policy requiring `brightline/dashboards`. The description must contain the policy name, the service account name, the organization ID and name, and `repository: expected "brightline/dashboards", got "brightline/dashboards-v2"`. Add the repository to the policy and the next exchange succeeds.

### Tests for User Story 2 ⚠️

- [ ] T048 [P] [US2] Failure description tests in `pkg/services/workloadidentity/match_test.go`: each enabled policy considered is listed with its policy name, service account name, organization ID and name, and every failed check with expected and actual values, in the format of the contract example (FR-020)
- [ ] T049 [P] [US2] Failure classification tests in `pkg/services/workloadidentity/exchange_test.go`: a bad signature, an expired token or a token not yet valid names that check and lists no condition mismatches (FR-021); an audience mismatch names `audience`; no enabled policy for the issuer gives the generic message and reveals no other service account or organization (FR-022); no description contains the identity token, access token or a secret (FR-023)
- [ ] T050 [P] [US2] Narrowing tests in `pkg/services/workloadidentity/exchange_test.go`: with `service_account_uid`, only that service account's policies are considered, and a failure names only that service account (FR-011)
- [ ] T051 [P] [US2] Error mapping tests in `pkg/services/workloadidentity/api/token_test.go`: `invalid_grant` returns 400, `rate_limited` returns 429 with `Retry-After`, `invalid_request` names the bad field, and an internal error returns a generic 500 `server_error` (contracts/exchange-api.md)

### Implementation for User Story 2

- [ ] T052 [US2] Implement the failure description builder in `pkg/services/workloadidentity/match.go`, using the per-policy results from T034
- [ ] T053 [US2] Implement the signature, time and audience checks in `pkg/services/workloadidentity/exchange.go`, returning `invalid_grant` that names the failed check (`signature`, `expired`, `not yet valid`, `audience`)
- [ ] T054 [US2] Implement the no-policy path in `pkg/services/workloadidentity/exchange.go`: when no enabled policy matches the issuer, return the generic message from FR-022. When `service_account_uid` is set, name only that service account
- [ ] T055 [US2] Record every failed exchange in `workload_identity_exchange` through `store_xorm.go`, with the reason from T052 and the `data-model.md` `workload_identity_exchange.policy_name` and `workload_identity_exchange.issuer` snapshots, scoped by `workload_identity_exchange.org_id` and `workload_identity_exchange.service_account_id`. Store the decoded claims in `workload_identity_exchange.claims` where they were read. Write one server log line per exchange (FR-041) and update the metrics from T023
- [ ] T056 [US2] Apply the rate limit from T022 in `pkg/services/workloadidentity/exchange.go` before policy lookup, keyed by issuer and subject. Refusals are recorded with `outcome` `rate_limited` and the retry time in `reason` (FR-015)
- [ ] T057 [US2] Map errors to HTTP responses in `pkg/services/workloadidentity/api/token.go`, as in contracts/exchange-api.md "Failure responses"

**Checkpoint**: Failed exchanges explain themselves in the pipeline log. A pipeline author can fix the policy without opening the Grafana UI.

---

## Phase 5: User Story 3 - Platform team lets a Kubernetes operator on a private cluster authenticate (Priority: P2)

**Goal**: An org admin adds a Kubernetes policy for a cluster issuer, runs "Check issuer" to see discovery data and keys or the HTTP status and body, and can use a pasted key set when the issuer is unreachable. Key rotation needs no admin action.

**Independent Test**: Run "Check issuer" against a reachable test issuer and confirm the discovery document and keys are shown. Exchange a projected token for the matching subject and confirm success. Run it against an unreachable address and confirm the HTTP status and body are shown.

### Tests for User Story 3 ⚠️

- [ ] T058 [P] [US3] Check issuer tests in `pkg/services/workloadidentity/api/policies_test.go`: a reachable issuer returns discovery metadata and key `kid`, `kty`, `alg` and `use` only; a failing fetch returns `failedStep`, `httpStatus` and a body excerpt of at most 2 KiB; the body is shown only to `serviceaccounts:write`
- [ ] T059 [P] [US3] Kubernetes behavior tests in `pkg/services/workloadidentity/exchange_test.go`: a policy with a pasted key set exchanges successfully with no network call (FR-018, SC-005); an unknown `kid` triggers exactly one refresh within a 30 s window and the exchange then succeeds (FR-019, SC-007), using `testing/synctest`
- [ ] T060 [P] [US3] Frontend unit test `public/app/features/serviceaccounts/trustPolicies/CheckIssuerModal.test.tsx`: the modal shows discovery and keys on success, and the HTTP status and body as text on failure

### Implementation for User Story 3

- [ ] T061 [US3] Add the Kubernetes preset to `pkg/services/workloadidentity/issuer/presets.go` and accept a pasted `jwks` only for that preset on create and update (`data-model.md` `workload_identity_policy.jwks`, `.preset`), validated by `keyset_pasted.go`
- [ ] T062 [US3] Implement `POST /api/serviceaccounts/:serviceAccountId/workload-identity/check-issuer` in `pkg/services/workloadidentity/api/policies.go`, returning the contract shape. Keys list only `kid`, `kty`, `alg` and `use`. `responseBody` is truncated to 2 KiB and included only for `serviceaccounts:write`
- [ ] T063 [US3] Use the key cache from T018 in the verification path of `pkg/services/workloadidentity/exchange.go` for `oidc` and `kubernetes` issuers. A pasted key set never reaches the network
- [ ] T064 [US3] [Frontend] Implement `public/app/features/serviceaccounts/trustPolicies/CheckIssuerModal.tsx`, rendering the result as text only
- [ ] T065 [US3] [Frontend] Add the Kubernetes preset to `public/app/features/serviceaccounts/trustPolicies/presets.ts`, with an issuer field and a key set paste area in `TrustPolicyEditor.tsx`

**Checkpoint**: Kubernetes operators on private clusters authenticate with a pasted key set or a checked issuer, and key rotation needs no admin action.

---

## Phase 6: User Story 4 - Team trusts every pipeline on a self-managed GitLab (Priority: P2)

**Goal**: A GitLab self-managed policy with no conditions lets every job from that instance act as the service account. Disabling the policy fails all of them with a message that says the policy is disabled.

**Independent Test**: Add a policy with no conditions for a self-managed GitLab issuer. Run jobs from two projects and confirm both succeed. Disable the policy and confirm both fail with the disabled message.

### Tests for User Story 4 ⚠️

- [ ] T066 [P] [US4] Test in `pkg/services/workloadidentity/exchange_test.go`: a policy with no conditions matches tokens from two different projects on the same GitLab issuer
- [ ] T067 [P] [US4] Test in `pkg/services/workloadidentity/exchange_test.go`: a disabled policy returns `invalid_grant` with a description that says the policy is disabled, and the history row has outcome `disabled` (`data-model.md` `workload_identity_exchange.outcome`)

### Implementation for User Story 4

- [ ] T068 [US4] Add the GitLab presets to `pkg/services/workloadidentity/issuer/presets.go`: `gitlab_com` uses the built-in `https://gitlab.com` discovery, and `gitlab_self_managed` requires the user to enter the issuer URL (`data-model.md` `workload_identity_policy.preset`, `.issuer`)
- [ ] T069 [US4] Apply enable and disable in `pkg/services/workloadidentity/api/policies.go` and `pkg/services/workloadidentity/state.go`: a disable takes effect for new exchanges at once and invalidates the local snapshot (`data-model.md` `workload_identity_policy.enabled`)
- [ ] T070 [P] [US4] [Frontend] Add the GitLab.com and GitLab self-managed presets to `public/app/features/serviceaccounts/trustPolicies/presets.ts`, and the enable and disable toggle to `TrustPoliciesTab.tsx`

**Checkpoint**: Conditions are optional, and disabling a policy takes effect at once.

---

## Phase 7: User Story 5 - Admin controls, revokes and audits workload access (Priority: P2)

**Goal**: Managers see the last 500 exchanges per service account. Disabling or deleting a policy, a service account or the organization switch stops exchanges and already-issued tokens within 1 s. Workload tokens are kept out of the Tokens tab.

**Independent Test**: Make several successful and failed exchanges and confirm the history shows them newest first. Disable the policy and confirm the next exchange fails at once. Disable the organization switch and confirm the existing token is refused.

### Tests for User Story 5 ⚠️

- [ ] T071 [P] [US5] History listing tests in `pkg/services/workloadidentity/api/exchanges_test.go`: with 510 exchanges, only the newest 500 are listed; `limit` defaults to 50 and is capped at 500; `pageToken` pages correctly; `issued` appears only for successes
- [ ] T072 [P] [US5] Prune tests in `pkg/services/workloadidentity/store_xorm_test.go`: rows beyond the newest 500 per service account are removed by the job within 10 minutes of exceeding the limit, using `testing/synctest` for the interval (FR-032)
- [ ] T073 [P] [US5] Revocation tests in `pkg/services/authn/clients/workload_identity_test.go`: after a service account is disabled or deleted, after a policy is disabled or deleted, and after the organization switch is turned off, a `glwi_` token is refused within 1 s (SC-004), using `testing/synctest`
- [ ] T074 [P] [US5] Test in `pkg/services/workloadidentity/exchange_test.go` that a successful exchange writes no `api_key` row, so the workload token never appears on the Tokens tab (FR-028)

### Implementation for User Story 5

- [ ] T075 [US5] Implement `GET /api/serviceaccounts/:serviceAccountId/workload-identity/exchanges` in `pkg/services/workloadidentity/api/exchanges.go` per contracts/management-api.md, with newest first, `limit`, `pageToken` and no presented token in the list. Rows come from `workload_identity_exchange.expires` and `workload_identity_exchange.claims`, filtered by `workload_identity_exchange.org_id`
- [ ] T076 [US5] Implement the periodic prune job in `pkg/services/workloadidentity/store_xorm.go`, running at least every 5 minutes, and register it with the background services in `pkg/server/wire.go`
- [ ] T077 [US5] Implement `GET` and `PUT /api/workload-identity/settings` in `pkg/services/workloadidentity/api/org.go`. Only organization admins may call them. A change writes `workload_identity_org` (`data-model.md` `workload_identity_org.enabled`) and invalidates the snapshot. While off, exchanges for the organization are refused with the organization message
- [ ] T078 [US5] Invalidate the workload identity snapshot when a service account is disabled or deleted, by hooking the service account lifecycle in `pkg/services/serviceaccounts/`. A disabled or missing service account gets the message from FR-029
- [ ] T079 [US5] Keep exchange history when a policy is deleted: `policy_id` becomes null and `policy_name` stays as the snapshot, so the history shows the policy as deleted (`data-model.md` `workload_identity_exchange.policy_id`, `.policy_name`)
- [ ] T080 [P] [US5] [Frontend] Implement `public/app/features/serviceaccounts/exchanges/ExchangesTab.tsx`: last 500 exchanges with time, policy, outcome, reason, claims and, for successes, token ID, role and expiry. Render all values as text
- [ ] T081 [P] [US5] [Frontend] Implement `public/app/features/serviceaccounts/orgSwitch/WorkloadIdentitySwitch.tsx`, visible to organization admins only
- [ ] T082 [US5] [Frontend] Add the Exchanges tab to the service account page, using the RTK Query endpoints from T042 for exchanges and settings

**Checkpoint**: Access is visible in the history, and disabling any part of the chain revokes access within 1 s.

---

## Phase 8: User Story 6 - Admin tests a policy against a real token before relying on it (Priority: P3)

**Goal**: "Check policy" shows which conditions hold, the mapped role and whether the policy would match. It issues no token and writes no history entry for a successful check. A token can be picked from the history.

**Independent Test**: Check a token from a known repository on `main` against a policy with a role mapping. Confirm each condition result matches the real exchange outcome, and confirm no token or history entry is created on success.

### Tests for User Story 6 ⚠️

- [ ] T083 [P] [US6] Check policy tests in `pkg/services/workloadidentity/api/policies_test.go`: each condition is reported with expected, actual and `ok`; the mapped role is returned; `wouldMatch` is correct; signature and time failures are reported without evaluating conditions (FR-021); no access token is issued and no exchange row is written for a success (FR-036)
- [ ] T084 [P] [US6] Test in `pkg/services/workloadidentity/api/policies_test.go` that `exchangeId` re-runs the stored token, decrypted through `secrets.go`, against the policy (FR-033)

### Implementation for User Story 6

- [ ] T085 [US6] Implement a dry-run `Check` in `pkg/services/workloadidentity/exchange.go` that returns per-check results (`issuerOk`, `audience`, `signature`, `time`, `conditions`, `role`, `wouldMatch`) and never mints a token or writes a success record
- [ ] T086 [US6] Implement `POST /api/serviceaccounts/:serviceAccountId/workload-identity/policies/:policyUid/check` in `pkg/services/workloadidentity/api/policies.go`, accepting `subjectToken` or `exchangeId` (contracts/management-api.md)
- [ ] T087 [US6] [Frontend] Implement `public/app/features/serviceaccounts/trustPolicies/CheckPolicyModal.tsx`: paste a token or pick one from history, and show the results with no token issued
- [ ] T088 [US6] [Frontend] Add a "Check policy" action per row to `ExchangesTab.tsx`, pre-filled with that exchange's ID

**Checkpoint**: Policy authors can debug conditions without creating history noise.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Attribution, security, observability, and validation across all stories

- [ ] T089 Add the attribution claims (`repo`, `ref`, `run`, `project_path`, `pipeline`, `subject`) to the request log for `glwi_` requests in `pkg/services/authn/clients/workload_identity.go` (FR-042, SC-008)
- [ ] T090 Review the metrics from T023 against `contribute/backend/instrumentation.md`: one registration, bounded labels, and no rename affecting dashboards or alerts (AGENTS.md metrics rule)
- [ ] T091 Add a test in `pkg/services/workloadidentity/exchange_test.go` that scans log and error output for identity tokens, access tokens and secrets (FR-023)
- [ ] T092 Complete the security review of presented-token retention for `data-model.md` `workload_identity_exchange.subject_token` (research.md Decision 9 open point) and record the outcome in `specs/001-workload-identity/research.md`
- [ ] T093 [P] Document `[auth.workload_identity]` in the configuration reference under `docs/sources/setup-grafana/`, following `docs/AGENTS.md`
- [ ] T094 Add a test in `pkg/services/authn/clients/workload_identity_test.go` that an authorized `glwi_` request makes no database query (FR-026, SC-006)
- [ ] T095 Run `make lint-go`, `make test-go-unit`, `make test-go-integration-postgres` and `make test-go-integration-mysql`. Update `pkg/services/sqlstore/migrations/migration_ids_golden_test.go` if needed
- [ ] T096 [P] [Frontend] Run `pnpm lint`, `pnpm typecheck` and `pnpm exec jest --no-watch` on the changed files under `public/app/features/serviceaccounts/`. Run `make i18n-extract` if strings were added
- [ ] T097 Run the scenarios in `specs/001-workload-identity/quickstart.md` against a local instance and record the results in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3+)**: All depend on Phase 2. Within the backend series, US1 comes first, then US2 (it extends the exchange path), then US3 to US6. Stories US4 to US6 can run in parallel once US1 is done.
- **Polish (Phase 9)**: Depends on the stories it covers.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. No dependency on other stories. This is the MVP.
- **US2 (P1)**: Builds on the exchange path from US1 (T036) and the matcher (T034).
- **US3 (P2)**: Uses the key cache (T018) and the pasted key set (T020). Independent of US2, but the failure messages from US2 are needed for its check results.
- **US4 (P2)**: Uses the presets (T019) and the enable path (T039). Independent of US2 and US3.
- **US5 (P2)**: Uses the store (T015) and the snapshot (T017). It needs the exchange history from US1 and US2.
- **US6 (P3)**: Reuses the exchange path (T036) and the decryption helper (T024). Independent of US3 to US5 except the history UI from US5 (T088).

### Within Each User Story

- Tests are written first and must fail before implementation
- Models and validation before services
- Services before endpoints
- Backend before frontend within a story. The frontend depends on the RTK Query endpoints (T042)
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002, T003 and T004 can run in parallel
- Foundational: T007, T012, T013, T019, T020 and T022 touch separate files and can run in parallel. T008 to T011 share the migration file and run in order
- US1 tests T027 to T032 can run in parallel
- US2 tests T048 to T051 can run in parallel
- US3 tests T058 to T060 can run in parallel
- US4 tests T066 and T067 can run in parallel
- US5 tests T071 to T074 can run in parallel. T080 and T081 can run in parallel
- US6 tests T083 and T084 can run in parallel
- Backend and frontend series can run in parallel once the API from T039 is available

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together, before implementation:
Task: "T027 Policy validation tests in pkg/services/workloadidentity/policy_test.go"
Task: "T028 Exchange success tests in pkg/services/workloadidentity/exchange_test.go"
Task: "T029 Role mapping tests in pkg/services/workloadidentity/roles_test.go"
Task: "T030 Authn client tests in pkg/services/authn/clients/workload_identity_test.go"
Task: "T031 Management API tests in pkg/services/workloadidentity/api/policies_test.go"
Task: "T032 Editor unit test in public/app/features/serviceaccounts/trustPolicies/TrustPolicyEditor.test.tsx"

# Then the independent implementation files:
Task: "T034 Condition evaluation in pkg/services/workloadidentity/match.go"
Task: "T035 Role mapping in pkg/services/workloadidentity/roles.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: a GitHub workflow on a branch gets `Viewer`, and on `main` gets `Admin`
5. Ship the backend PR series behind the `workloadIdentity` toggle if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: GitHub exchange works (MVP)
3. US2: failure messages make the feature self-serve (P1 complete)
4. US3 and US4: Kubernetes, GitLab, and pasted key sets (P2 path)
5. US5: history, revocation and org switch (P2 complete)
6. US6: Check policy (P3)
7. Polish: security, observability, validation

---

## Decisions recorded during task generation

- **Tests included.** The spec does not ask for tests, but `AGENTS.md` requires tests for new functionality, and plan.md fixes the test approach. Test tasks are written before the implementation they cover.
- **Outcome for disabled policies.** `data-model.md` lists `disabled` as an exchange outcome, while `contracts/exchange-api.md` returns HTTP 400 `invalid_grant` for a disabled policy. Resolution: the history row and the `outcome` metric label record `disabled`. The HTTP response keeps `invalid_grant`. See T067.
- **Out of this repository.** The GitHub Action, the GitLab CI component, the Terraform provider and the Grafana CLI (FR-044 to FR-045) are not in this plan's scope, as plan.md states. No tasks are generated for them.
- **Enterprise audit sink.** Only the OSS no-op hook is built here (T025). The Enterprise sink is out of scope for this repository.
- **Clients and rollout metrics.** SC-009 (adoption share) is a product measure, not a task.
- **Constitution.** `.specify/memory/constitution.md` is still the unfilled template, so no constitution gates apply beyond `AGENTS.md`, as research.md Decision 10 records.

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] labels map each task to its user story for traceability
- Each user story is complete and testable on its own at its checkpoint
- Verify that tests fail before implementing
- Commit after each task or logical group, and never push without human review (AGENTS.md)
