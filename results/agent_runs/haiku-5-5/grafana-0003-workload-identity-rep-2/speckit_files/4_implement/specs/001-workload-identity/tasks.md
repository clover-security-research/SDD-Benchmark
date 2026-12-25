# Tasks: Workload Identity for Service Accounts

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's testing strategy (research.md R16) and `AGENTS.md` ("Write tests for new functionality") require them, even though the spec does not ask for TDD explicitly. Each story's test tasks come before its implementation tasks and must fail first.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered on its own.

**Shipping**: Backend and frontend ship as separate PRs (`AGENTS.md`, plan.md). Frontend tasks are marked **(frontend PR)**. Every other task is backend.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1 to US6). Only user story phases carry a story label.
- Citations to `data-model.md` use the form `(data-model.md: Entity.field)`.

## Path Conventions

- Backend feature package: `pkg/services/workloadidentity/` (plus `api/` subpackage)
- Authn client: `pkg/services/authn/clients/`
- Settings: `pkg/setting/`
- Migrations: `pkg/services/sqlstore/migrations/`
- Frontend: `public/app/features/serviceaccounts/workloadIdentity/` and `e2e/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the open items that research.md left for tasks, and add the configuration and feature gate that every later phase reads.

- [X] T001 Verify how `pkg/services/authn/authnimpl/service.go` orders clients and whether a non-matching client returns a skip result, by reading `pkg/services/authn/clients/api_key.go` and `pkg/services/authn/authnimpl/registration.go`; record the result under R3 in `specs/001-workload-identity/research.md`
- [X] T002 Verify in `pkg/services/serviceaccounts/manager/roles.go` that "Admin on the service account" maps to `serviceaccounts.permissions:write` scoped to the service account, and that `serviceaccounts:read` and `serviceaccounts:write` scoped to the service account match the existing `GET /tokens` and token-create routes; record the result under R12 in `specs/001-workload-identity/research.md`
- [X] T003 [P] Add the `[auth.workload_identity]` section with defaults to `conf/defaults.ini`: `enabled = false`, `max_token_lifetime = 12h`, `key_cache_ttl = 15m`, `key_refresh_min_interval = 30s`, `exchange_rate_limit_per_minute = 600`, `max_policies_per_service_account = 20`, `history_size = 500`, `clock_skew = 60s` (research.md R13)
- [X] T004 [P] Register the `workloadIdentity` feature flag in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` to regenerate the flag code

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The settings, storage, domain types, metrics and the core policy evaluator. Every user story reads or writes these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 [P] Write tests for the instance settings in `pkg/setting/setting_workload_identity_test.go`: defaults from T003, the 12-hour instance maximum, and rejection of a non-positive `history_size`, `exchange_rate_limit_per_minute` or `max_policies_per_service_account`
- [X] T006 Implement `[auth.workload_identity]` parsing in `pkg/setting/setting_workload_identity.go` and load it from the existing settings loader in `pkg/setting/setting.go` so that the `enabled`, `max_token_lifetime`, `key_cache_ttl`, `key_refresh_min_interval`, `exchange_rate_limit_per_minute`, `max_policies_per_service_account`, `history_size` and `clock_skew` values are available (research.md R13)
- [X] T007 [P] Add the feature-owned migration package `pkg/services/sqlstore/migrations/workloadidentity/migrations.go` that creates `workload_identity_trust_policy` and `workload_identity_exchange` with every column, type, nullability and index listed in `specs/001-workload-identity/data-model.md`. Cover `(data-model.md: Trust Policy.uid, Trust Policy.org_id, Trust Policy.service_account_id, Trust Policy.name, Trust Policy.issuer, Trust Policy.issuer_type, Trust Policy.audience, Trust Policy.conditions, Trust Policy.role_mapping, Trust Policy.max_lifetime_seconds, Trust Policy.pasted_key_set, Trust Policy.enabled, Trust Policy.updated)` and `(data-model.md: Exchange Record.uid, Exchange Record.outcome, Exchange Record.reason, Exchange Record.claims, Exchange Record.presented_token, Exchange Record.issued_token_id, Exchange Record.issued_role, Exchange Record.issued_expires)`
- [X] T008 Wire the new migration into `pkg/services/sqlstore/migrations/migrations.go` and add its migration IDs to `pkg/services/sqlstore/migrations/migration_ids_golden_test.go` (depends on T007)
- [X] T009 Define the domain types in `pkg/services/workloadidentity/model.go`: `TrustPolicy`, `Condition` (`claim`, `operator` as one of `equals`, `glob`, `in`, `value` as a string or a string list), the issuer types `github`, `gitlab`, `kubernetes`, `oidc`, the exchange outcomes `success`, `refused`, `rate_limited`, `issuer_unreachable`, `malformed`, `signature_invalid`, `expired`, `feature_off`, and the roles `Viewer`, `Editor`, `Admin`. Cite `(data-model.md: Condition.operator, Condition.claim, Condition.value, Trust Policy.issuer_type, Exchange Record.outcome, Exchange Record.issued_role)`
- [X] T010 [P] Write tests for metric registration in `pkg/services/workloadidentity/metrics_test.go`: the four metrics register once with an injected registry, a second registry does not panic, and label sets are limited to the bounded enums
- [X] T011 [P] Implement `pkg/services/workloadidentity/metrics.go` with the four metrics from research.md R14: `grafana_workload_identity_exchanges_total{issuer_type,outcome}`, `grafana_workload_identity_exchange_duration_seconds{issuer_type,outcome}`, `grafana_workload_identity_issuer_fetch_failures_total{issuer_type}`, `grafana_workload_identity_tokens_issued_total{role}`. Register with the injected registerer only, following `contribute/backend/instrumentation.md`
- [X] T012 [P] Write store integration tests in `pkg/services/workloadidentity/store_integration_test.go` named `TestIntegrationStore*`, covering: a 21st policy on one service account is refused with a message stating the limit (in the same transaction as the insert), `(service_account_id, name)` uniqueness, `(org_id, uid)` uniqueness, cascade delete of policies and exchange rows with their service account, and candidate lookup by `issuer` for enabled policies only
- [X] T013 Implement the policy persistence in `pkg/services/workloadidentity/store.go` using parameterized xorm queries only: create with the `max_policies_per_service_account` check in the same transaction, get, list by service account, update, delete, and list enabled policies by issuer. Cite `(data-model.md: Trust Policy.org_id, Trust Policy.service_account_id, Trust Policy.name, Trust Policy.uid, Trust Policy.updated)` (depends on T007, T009, T012)
- [X] T014 Implement exchange history persistence in `pkg/services/workloadidentity/store.go`: insert a row and trim the same service account to the newest `history_size` rows by `id` in one transaction, list newest first with a limit, and get by `uid`. Cite `(data-model.md: Exchange Record.service_account_id, Exchange Record.created, Exchange Record.uid)` (depends on T013)
- [X] T015 [P] Write table-driven tests in `pkg/services/workloadidentity/evaluate_test.go` for the core evaluator: `equals` (string and non-string claims compared after JSON stringification), `glob` where `*` crosses `/` and `:`, `in` against a list, audience matching when `aud` is a string or an array, a missing claim failing its condition and being reported by name, and AND semantics across conditions. Cite `(data-model.md: Condition.operator, Condition.value, Condition.claim, Trust Policy.audience)`
- [X] T016 Implement the core evaluator in `pkg/services/workloadidentity/evaluate.go`: the three operators, the audience check, missing-claim reporting, and compiling `glob` patterns once with `github.com/gobwas/glob` and no separators (research.md R5). Cite `(data-model.md: Condition.operator, Condition.value, Condition.claim, Trust Policy.audience)` (depends on T015)

**Checkpoint**: Settings, migrations, store, metrics and the core evaluator are in place. User stories can begin.

---

## Phase 3: User Story 1 - Pipeline calls Grafana without a stored secret (Priority: P1) 🎯 MVP

**Goal**: A workload presents its platform identity token to `POST /api/workload-identity/token` and receives a `glwi_` access token that acts as the service account on API routes.

**Independent Test**: Seed one enabled trust policy for a service account with a test issuer (a pasted key set is enough). Present a matching token and confirm an access token comes back and works on `GET /api/user` as the service account. Present a token from another repository and confirm the exchange is refused with no access token.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T017 [P] [US1] Write `pkg/services/workloadidentity/issuer_test.go` with `testing/synctest` (no sleeps) covering: keys cached for 15 minutes, one refresh on an unknown `kid` and no more than one refresh per 30 seconds per issuer, concurrent misses share one fetch, a key still unknown after refresh is refused, the built-in discovery URLs for `github.com` and `gitlab.com`, and HTTP fetches that are `https`-only, do not follow redirects, and stop at 5 seconds or 64 KiB
- [X] T018 [P] [US1] Write `pkg/services/workloadidentity/exchange_test.go` table tests for the exchange flow: `alg` `none`, `HS256` and any other value refused before key lookup; bad signature refused as `signature_invalid`; expiry and not-before accepted within 60 seconds of skew and refused beyond it as `expired`; audience mismatch refused even when all conditions match; two candidates resolved by most conditions then most recently updated; disabled policy and disabled service account refused; requested lifetime longer than the policy maximum capped; shorter requested lifetime honored (data-model.md: Trust Policy.max_lifetime_seconds)
- [X] T019 [P] [US1] Write `pkg/services/workloadidentity/ratelimit_test.go` with `testing/synctest`: 600 exchanges per minute per `(issuer, sub)`, the 601st refused with a retry-later result and a `Retry-After` value, and idle buckets evicted after 10 minutes
- [X] T020 [P] [US1] Write `pkg/services/workloadidentity/token_test.go`: the issued token starts with `glwi_`, is an ES256 JWS signed by the `workload-identity` signing key, carries every claim in data-model.md "Workload Access Token" (`iss`, `aud`, `sub`, `iat`, `nbf`, `exp`, `jti`, `org_id`, `sa_id`, `role`, `trust_policy`), copies attribution claims only when present, and `jti` is 128-bit base64url. Cite `(data-model.md: Workload Access Token.role, Workload Access Token.org_id, Workload Access Token.sa_id)`
- [X] T021 [P] [US1] Write `pkg/services/authn/clients/workload_identity_test.go` with generated RS256 and ES256 keys: a non-`glwi_` bearer is "not applicable", `alg` `none` and `HS256` are refused, an expired token is refused, a token signed by another key is refused, a `glwi_` token with `X-Grafana-Org-Id` for another org is refused rather than switched, and the client makes no database call (it takes no store dependency). Include a benchmark for verification
- [X] T022 [P] [US1] Write `pkg/services/workloadidentity/api/exchange_test.go` for the public exchange endpoint: HTTP 200 body with `access_token`, `token_type`, `expires_in`, `service_account` and `role`; refusals as HTTP 400 with `invalid_grant`; HTTP 429 with `Retry-After`; and no authentication required
- [X] T023 [P] [US1] Add a test in `pkg/services/serviceaccounts/api/api_test.go` that workload tokens never appear in `GET /api/serviceaccounts/:id/tokens` (FR-025), since they have no `api_key` row

### Implementation for User Story 1

- [X] T024 [US1] Implement `pkg/services/workloadidentity/issuer.go`: discovery from `<iss>/.well-known/openid-configuration` reading `jwks_uri`, built-in discovery for `https://token.actions.githubusercontent.com` and `https://gitlab.com`, a per-issuer JWKS cache with a 15-minute TTL, one refresh per 30 seconds per issuer behind a per-issuer mutex, the HTTP limits from T017, the `grafana_workload_identity_issuer_fetch_failures_total` metric, and logs that carry the issuer type but not the URL. Cite `(data-model.md: Trust Policy.issuer)` for the `https`-only rule (depends on T011, T017)
- [X] T025 [US1] Implement `pkg/services/workloadidentity/token.go`: issue and format the `glwi_` ES256 JWT using `signingkeys.GetOrCreatePrivateKey(ctx, "workload-identity", ES256)`, with the claims in data-model.md "Workload Access Token", lifetime equal to the smaller of the requested lifetime and `(data-model.md: Trust Policy.max_lifetime_seconds)`, and a random 128-bit base64url `jti` (depends on T020)
- [X] T026 [US1] Implement `pkg/services/workloadidentity/ratelimit.go`: a per-process token bucket keyed by `(issuer, sub)` using the `exchange_rate_limit_per_minute` setting, with 10-minute idle eviction. It is applied only after signature verification so that `sub` is trusted (research.md R9) (depends on T019)
- [X] T027 [US1] Implement the exchange flow in `pkg/services/workloadidentity/exchange.go`: parse the token (a malformed token is outcome `malformed`), allow only `RS256` and `ES256` before key lookup, load candidate policies by issuer through the store, look up keys through `issuer.go`, verify the signature, check `exp` and `nbf` with `clock_skew`, apply the rate limit, check the audience, evaluate conditions with `evaluate.go`, select the most specific match (more conditions wins, then most recently updated), refuse disabled policies and disabled service accounts, issue the token through `token.go`, record the exchange through the store, write one server-log line with `log.New("workloadidentity.exchange")` (no token or claim values), and update the metrics from T011. Encrypt the presented identity token with `secrets.Service.Encrypt` before it is stored. Cite `(data-model.md: Exchange Record.outcome, Exchange Record.presented_token, Exchange Record.issued_token_id, Exchange Record.issued_expires)` (depends on T014, T016, T024, T025, T026)
- [X] T028 [US1] Implement `pkg/services/workloadidentity/service.go` with the constructor used for dependency injection. It takes the store, issuer cache, token issuer, rate limiter, evaluator, secrets service, settings and metrics, and is provided to Wire
- [X] T029 [US1] Add the workload identity service to `pkg/server/wire.go` and regenerate with `make gen-go` (depends on T028)
- [X] T030 [US1] Implement the public exchange endpoint in `pkg/services/workloadidentity/api/exchange.go` and `pkg/services/workloadidentity/api/api.go`: `POST /api/workload-identity/token` with no authentication. Accepts `token` and optional `serviceAccount`, returns the success body from FR-014, returns `invalid_grant` errors with HTTP 400, and returns HTTP 429 with `Retry-After` for rate limits. Routes are registered only when the feature flag and `[auth.workload_identity] enabled` are on (depends on T027, T029)
- [X] T031 [US1] Implement the authn client in `pkg/services/authn/clients/workload_identity.go`: match only `Bearer glwi_`, verify the signature with the `workload-identity` public key, check `exp`, `nbf`, `iss` (the root URL) and `aud` (`grafana`), refuse a request whose `X-Grafana-Org-Id` differs from the token's `org_id` (research.md R4), and return a service-account identity with `sa_id` as the ID and `role` as the role. The identity carries the attribution claims for logging. Cite `(data-model.md: Workload Access Token.org_id, Workload Access Token.sa_id, Workload Access Token.role, Workload Access Token.sub)` (depends on T021, T025)
- [X] T032 [US1] Register the client in `pkg/services/authn/authnimpl/registration.go` only when the feature flag and `[auth.workload_identity] enabled` are both on, ordered before the API key client as verified in T001 (depends on T001, T031)
- [X] T033 [US1] Implement the policy-state checks for FR-024 in `pkg/services/workloadidentity/exchange.go`: a disabled policy, or one whose service account is disabled or deleted, produces no new token from the moment the change is committed (depends on T027)
- [X] T034 [US1] Write `pkg/services/workloadidentity/exchange_integration_test.go` as `TestIntegrationWorkloadIdentityExchangeFlow`: exchange, then an API call with the token, then the history row. Covers the end-to-end path from research.md R16 (depends on T030, T032)

**Checkpoint**: A workload can exchange a token and call the API as its service account. Story 1 is independently testable through the API with a seeded policy.

---

## Phase 4: User Story 2 - Service account manager sets up a trust policy without an admin ticket (Priority: P1)

**Goal**: A user with Admin on a service account (but no org admin rights) creates, edits, enables, disables and deletes trust policies, and runs Check issuer and Check policy. Read-only users can view but not change or check.

**Independent Test**: As a user with Admin on a service account but not org admin, create a GitHub Actions policy, run Check issuer and Check policy with a sample token. Confirm the policy is saved, the checks report results, and no token is issued.

### Tests for User Story 2 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T035 [P] [US2] Write `pkg/services/workloadidentity/service_test.go` table tests for save validation: required `name`, `issuer`, `audience` and `max_lifetime_seconds`; `issuer` must be an absolute `https` URL; at most 20 conditions; each `claim` non-empty; `operator` one of `equals`, `glob`, `in`; `glob` patterns compile; `in` needs a non-empty list; name unique per service account; the lifetime cannot exceed the instance maximum; audience defaults to the root URL. Cite `(data-model.md: Trust Policy.issuer, Trust Policy.name, Trust Policy.audience, Trust Policy.conditions, Trust Policy.max_lifetime_seconds, Condition.operator, Condition.value, Condition.claim)`
- [X] T036 [P] [US2] Write `pkg/services/workloadidentity/api/api_test.go` covering the permission matrix in research.md R12 and FR-031: read-only users list and get policies but get 403 on create, update, delete, check-issuer and check; Admin on the service account can write; org admin can write; check responses contain no `glwi_` token and add no `api_key` row
- [X] T037 [P] [US2] Write `pkg/services/workloadidentity/issuer_check_test.go` for Check issuer: returns discovery metadata and keys on success, returns the HTTP status and truncated body on a non-2xx response, returns the connection error when unreachable, and issues no token

### Implementation for User Story 2

- [X] T038 [US2] Implement policy management in `pkg/services/workloadidentity/service.go`: create, get, list, update (including enable and disable, which bumps `updated`), and delete. Save-time validation covers every rule in T035, and the audience defaults to the instance root URL. Cite `(data-model.md: Trust Policy.enabled, Trust Policy.updated, Trust Policy.audience)` (depends on T013, T035)
- [X] T039 [US2] Implement the Check issuer method in `pkg/services/workloadidentity/issuer.go` and `pkg/services/workloadidentity/service.go`, reusing the exchange's discovery and fetch path so the output matches what an exchange would fetch (depends on T024, T037)
- [X] T040 [US2] Implement the stateless Check policy method in `pkg/services/workloadidentity/service.go`: takes a draft or saved policy and a pasted identity token, returns each condition with `passed`, `expected` and `actual`, the audience result, the signature and time results, and the resulting role. It issues no token and writes no exchange row (this is my decision; the spec does not say). Cite `(data-model.md: Condition.operator, Condition.claim)` (depends on T016, T024, T038)
- [X] T041 [US2] Implement the trust policy routes in `pkg/services/workloadidentity/api/api.go` following `specs/001-workload-identity/contracts/workload-identity-api.yaml`: `GET` and `POST /api/serviceaccounts/{serviceAccountUid}/trust-policies`, `GET`, `PUT`, `PATCH` and `DELETE .../trust-policies/{policyUid}`, `POST .../trust-policies/check-issuer`, `POST .../trust-policies/check` (depends on T038, T039, T040)
- [X] T042 [US2] Nest the routes in `pkg/services/serviceaccounts/api/api.go` under the existing service account group so they reuse the UID resolver and access-control evaluators, with `serviceaccounts:read` for reads and `serviceaccounts:write` for writes, both scoped to the service account, and with routes gated by the feature flag (depends on T002, T041)
- [X] T043 [US2] Add the org admin override and the Admin-on-service-account check for write operations in `pkg/services/workloadidentity/api/api.go`, as decided in T002 (depends on T041)
- [X] T044 [P] [US2] (frontend PR) Create the RTK Query slice `public/app/features/serviceaccounts/workloadIdentity/workloadIdentityApi.ts` with endpoints for trust policies, check issuer and check, with generated types matching the contract
- [X] T045 [P] [US2] (frontend PR) Write `public/app/features/serviceaccounts/workloadIdentity/TrustPolicyForm.test.tsx`: the GitHub Actions preset fills the issuer and suggests the repository, ref and environment conditions; the audience defaults to the root URL; a changed condition updates the live preview; a read-only user sees no edit controls
- [X] T046 [US2] (frontend PR) Implement `public/app/features/serviceaccounts/workloadIdentity/TrustPolicyForm.tsx` with the presets (GitHub Actions for github.com only, GitLab.com, self-managed GitLab, Kubernetes with an issuer or a pasted key set, generic OIDC), editable conditions, audience, lifetime, role mapping, and a debounced live preview that calls the stateless check endpoint. Use `useStyles2`, React function components and no `dangerouslySetInnerHTML` (depends on T044, T045)
- [X] T047 [US2] (frontend PR) Implement `public/app/features/serviceaccounts/workloadIdentity/TrustPoliciesTab.tsx` and add the "Trust policies" tab to `public/app/features/serviceaccounts/ServiceAccountPage.tsx`, with create, edit, enable, disable and delete hidden for read-only users (depends on T046)
- [X] T048 [P] [US2] (frontend PR) Write `public/app/features/serviceaccounts/workloadIdentity/CheckPolicyPanel.test.tsx` and `CheckIssuerPanel.test.tsx`: pass and fail rows show expected and actual values, the role is shown, and no access token is displayed
- [X] T049 [US2] (frontend PR) Implement `public/app/features/serviceaccounts/workloadIdentity/CheckIssuerPanel.tsx` and `CheckPolicyPanel.tsx` (depends on T044, T048)
- [X] T050 [US2] (frontend PR) Write `e2e/workload-identity.spec.ts` for the self-serve path (US2), with selectors added using the `add-e2e-selectors` skill (depends on T047, T049)

**Checkpoint**: A service account manager can set up a working GitHub Actions policy without org-admin help. Stories 1 and 2 both work on their own.

---

## Phase 5: User Story 3 - One service account serves read-only and deploy workloads (Priority: P2)

**Goal**: A role mapping on a trust policy sets the issued token's role from the token's claims, falls back to the service account's role when the mapping yields nothing valid, and is validated when the policy is saved.

**Independent Test**: Configure a mapping that returns Viewer unless the ref is `refs/heads/main`. Exchange a pull-request token and a main-branch token. Confirm the first has the Viewer role and the second has Admin.

### Tests for User Story 3 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T051 [P] [US3] Add table tests to `pkg/services/workloadidentity/evaluate_test.go` for role mapping: a mapping that returns Admin or Viewer is used; a value other than Viewer, Editor or Admin falls back to the service account's role; an empty or non-matching result falls back; a missing claim falls back. Cite `(data-model.md: Trust Policy.role_mapping, Workload Access Token.role)`
- [X] T052 [P] [US3] Add tests to `pkg/services/workloadidentity/service_test.go`: a role mapping that does not parse is refused on save, a probe that yields a value other than Viewer, Editor or Admin is refused on save, and each refusal message names the problem. Cite `(data-model.md: Trust Policy.role_mapping)`

### Implementation for User Story 3

- [X] T053 [US3] Implement role mapping in `pkg/services/workloadidentity/evaluate.go` with `util.SearchJSONForStringAttr` (the same call as `pkg/services/authn/clients/jwt.go`), returning the mapped role only when it is Viewer, Editor or Admin and otherwise the service account's own role. Cite `(data-model.md: Trust Policy.role_mapping)` (depends on T051)
- [X] T054 [US3] Implement save-time role mapping validation in `pkg/services/workloadidentity/service.go`: parse the expression, then evaluate it against a probe claim set built from each `equals` condition's expected value. Refuse the save with a message naming the problem when the expression does not parse or a probe yields an invalid role (research.md R6). Cite `(data-model.md: Trust Policy.role_mapping)` (depends on T052, T053)
- [X] T055 [US3] Use the mapped role in the exchange in `pkg/services/workloadidentity/exchange.go` and in the Check policy result in `pkg/services/workloadidentity/service.go`, recording it as `issued_role` on success. Cite `(data-model.md: Exchange Record.issued_role)` (depends on T053)
- [X] T056 [P] [US3] (frontend PR) Add the role mapping field to `public/app/features/serviceaccounts/workloadIdentity/TrustPolicyForm.tsx` with the server's validation message shown inline, and add its test to `TrustPolicyForm.test.tsx` (depends on T046)

**Checkpoint**: One service account can serve both read-only and deploy workloads without any pipeline change.

---

## Phase 6: User Story 4 - Pipeline author fixes a failed exchange from the pipeline log (Priority: P2)

**Goal**: Each refusal's `error_description` tells the pipeline author which check failed, what was expected and what the token contained, without leaking other organizations' policy details to unauthenticated callers.

**Independent Test**: Present a token that fails exactly one condition. Confirm the text names the policy, the failing condition, the expected value and the actual value. Have the admin add the value and confirm the same token is accepted.

### Tests for User Story 4 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T057 [P] [US4] Add table tests to `pkg/services/workloadidentity/exchange_test.go` for failure descriptions: with a service account named, each enabled candidate policy is listed with its policy name, service account name, org ID and org name, and each failed check with expected and actual values; without a service account, only the failed check type (for example "repository") is named, with the sentence telling the caller to name a service account for full details, and no org, service account or expected value; an expired or not-yet-valid token says so with no policy details; a bad signature says so with no policy details; a missing claim is named; a malformed token says it could not be read; a rate-limited exchange asks the caller to retry later

### Implementation for User Story 4

- [X] T058 [US4] Implement the failure description builder in `pkg/services/workloadidentity/exchange.go` covering each case in T057. Do not store the named-service-account detail in history for a refusal that has no attributable service account. Malformed tokens without a named service account are written to the server log only (research.md R10) (depends on T027, T057)

**Checkpoint**: A pipeline author can fix a refused exchange from the job log alone.

---

## Phase 7: User Story 5 - Admin reviews exchanges and attributes actions to a pipeline run (Priority: P2)

**Goal**: The admin sees the exchange history with outcomes and claims. Full presented tokens are visible only to Admin on the service account and org admins. API requests made with a workload token carry the attribution claims in the request log.

**Independent Test**: Make several successful and failed exchanges and one API call with an issued token. Confirm the history lists them newest first with the right outcomes, and that the request log carries the attribution claims.

### Tests for User Story 5 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T059 [P] [US5] Write `pkg/services/workloadidentity/api/exchanges_test.go`: the list is newest first and honors `limit`; a row has time, policy, outcome and reason; the detail shows claims and outcome to read-only users but not `presentedToken`; Admin on the service account and org admins see `presentedToken`; a successful row shows the issued token ID, role and expiry; Check policy against a stored exchange decrypts the token only for those permitted readers
- [X] T060 [P] [US5] Write a test in `pkg/middleware/` (or the request-log test that exists nearest to the request logging middleware) asserting that requests authenticated with a workload token log `repository`, `ref`, `run_id`, `project`, `pipeline`, `workload_sub` and `workload_iss` when present, and no other token claim values

### Implementation for User Story 5

- [X] T061 [US5] Implement the exchange history routes in `pkg/services/workloadidentity/api/api.go`: `GET /api/serviceaccounts/{serviceAccountUid}/workload-exchanges` with `limit`, and `GET .../workload-exchanges/{exchangeUid}`. Decrypt `presented_token` through `secrets.Service` only for Admin on the service account or org admins (research.md R12). Cite `(data-model.md: Exchange Record.presented_token, Exchange Record.claims)` (depends on T014, T059)
- [X] T062 [US5] Extend the stateless Check policy in `pkg/services/workloadidentity/service.go` and `api.go` to accept an `exchangeUid` in place of a pasted token, for the same permitted readers as T061 (depends on T040, T061)
- [X] T063 [US5] Add the attribution claims to the request log entries for workload-token requests in the request-logging middleware, found in T060 (depends on T031, T060)
- [X] T064 [P] [US5] (frontend PR) Write `public/app/features/serviceaccounts/workloadIdentity/ExchangesTab.test.tsx`: rows show newest first with time, policy, outcome and reason; opening a row shows the token ID, role, expiry and claims; `presentedToken` is hidden for read-only users; claim values are rendered as text
- [X] T065 [US5] (frontend PR) Implement `public/app/features/serviceaccounts/workloadIdentity/ExchangesTab.tsx` and add the "Exchanges" tab to `public/app/features/serviceaccounts/ServiceAccountPage.tsx` (depends on T044, T064)

**Checkpoint**: The admin can answer "what did this token touch?" from the history and the request log.

---

## Phase 8: User Story 6 - Org admin controls and private issuers (Priority: P2)

**Goal**: An org admin can turn Workload Identity off for the whole organization, and it stops new exchanges immediately. Kubernetes policies can carry a pasted key set for clusters Grafana cannot reach.

**Independent Test**: Turn the org switch off and confirm new exchanges for that org are refused with the feature-off reason. Turn it on again and confirm the same token succeeds with no policy change. Use a pasted key set and confirm the exchange succeeds with no fetch.

### Tests for User Story 6 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T066 [P] [US6] Write `pkg/services/workloadidentity/orgswitch_test.go`: the absent key means on, `false` means off, and the refusal reason is "Workload Identity is turned off for this organization" with outcome `feature_off`; turning it back on needs no policy change. Cite `(data-model.md: Exchange Record.outcome)`
- [X] T067 [P] [US6] Add tests to `pkg/services/workloadidentity/service_test.go` for pasted key set validation: a value that does not parse as a JWKS is refused, and a key set with no key whose `alg` is `RS256` or `ES256` (or with an unknown `kty`) is refused. Cite `(data-model.md: Trust Policy.pasted_key_set)`
- [X] T068 [P] [US6] Add a test to `pkg/services/workloadidentity/exchange_test.go` that a policy with a pasted key set verifies against it and performs no fetch to the issuer (fetch count is zero). Cite `(data-model.md: Trust Policy.pasted_key_set)`
- [X] T069 [P] [US6] Add a test to `pkg/services/workloadidentity/issuer_test.go` that discovery and JWKS fetch succeed from a private-network HTTPS server (an `httptest` TLS server on loopback), with no IP blocklist

### Implementation for User Story 6

- [X] T070 [US6] Implement `pkg/services/workloadidentity/orgswitch.go` on `kvstore` (namespace `workload_identity`, key `enabled`, org-scoped), with get and set (research.md R11) (depends on T066)
- [X] T071 [US6] Add the org switch check to `pkg/services/workloadidentity/exchange.go` after the candidate's org is resolved, refusing with outcome `feature_off` (depends on T027, T070)
- [X] T072 [US6] Add `GET` and `PUT /api/org/workload-identity` in `pkg/services/workloadidentity/api/api.go`, restricted to org admins (depends on T070)
- [X] T073 [US6] Validate `pasted_key_set` on save in `pkg/services/workloadidentity/service.go` and use it in the key lookup in `exchange.go` and in Check issuer, so no fetch happens when a pasted key set is set. Cite `(data-model.md: Trust Policy.pasted_key_set)` (depends on T067, T068, T039)
- [X] T074 [US6] Confirm that the issuer fetch from T024 uses the private-network path with no IP blocklist, and that the test in T069 passes (depends on T024, T069)

**Checkpoint**: Org admins have an emergency off switch, and private Kubernetes clusters work with a pasted key set or with discovery from inside the network.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Items that affect several stories: audit, non-regression, observability review, and validation.

- [X] T075 [P] Define the audit hook interface in `pkg/services/workloadidentity/audit.go` with an OSS no-op implementation, and call it on successful exchanges and on policy changes, so Enterprise can attach the audit log (FR-037, research.md R14)
- [X] T076 [P] Add a test that with the feature flag or `[auth.workload_identity] enabled` off, the routes from T030, T041, T061 and T072 return 404, and that `glsa_` tokens, `[auth.jwt]` and `[auth.generic_oauth]` behave as before (FR-035)
- [X] T077 [P] Review the metrics against `contribute/backend/instrumentation.md`: confirm that label values are bounded to the enums in data-model.md and that no issuer URL or subject appears as a label
- [X] T078 [P] Add a benchmark in `pkg/services/authn/clients/workload_identity_test.go` for local verification, to check the 5 ms p95 budget in SC-004
- [X] T079 Run `make gen-go`, `make gen-feature-toggles` and `make update-workspace` if needed, and confirm the generated code is current
- [X] T080 Run `make lint-go` and `go test -run TestWorkloadIdentity ./pkg/services/workloadidentity/... ./pkg/services/authn/clients/`, then `make test-go-integration` for the `TestIntegration*` store tests
- [ ] T081 (frontend PR) Run `pnpm exec jest --no-watch public/app/features/serviceaccounts/workloadIdentity`, `pnpm lint`, `pnpm typecheck`, and `pnpm e2e:playwright e2e/workload-identity.spec.ts`
- [ ] T082 Run the validation steps in `specs/001-workload-identity/quickstart.md` against a local instance, sections 1 to 11, and record any step that does not match its Expected line

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T003 and T004 are independent of T001 and T002.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3+)**: Each depends on Foundational. US1 is the MVP. US2 is needed for self-serve use, but US1 can be tested with a policy seeded through the store.
- **Polish (Final Phase)**: Depends on the stories that are in scope.

### User Story Dependencies

- **US1 (P1)**: Depends on Foundational only.
- **US2 (P1)**: Depends on Foundational, and on T024 from US1 (issuer fetch is reused by Check issuer).
- **US3 (P2)**: Depends on T027 from US1 (role is decided in the exchange).
- **US4 (P2)**: Depends on T027 from US1 (failure text is built in the exchange).
- **US5 (P2)**: Depends on T014 (history) and T031 (authn identity for attribution).
- **US6 (P2)**: Depends on T027 from US1 and on T039 from US2.

### Within Each User Story

- Tests come first and must fail before implementation.
- Domain logic comes before the handlers.
- Backend tasks come before the frontend tasks that use them.

### Shipping Split

- **Backend PR**: Phases 1, 2, 3, 5, 6, 8 (backend tasks), plus US2 backend tasks (T035 to T043), US5 backend tasks (T059 to T063), and Polish backend tasks.
- **Frontend PR**: Tasks marked **(frontend PR)**: T044 to T050, T056, T064, T065, T081.

### Parallel Opportunities

- Setup: T003 and T004 can run in parallel.
- Foundational: T005, T007, T010, T011, T012 and T015 are in different files and can run in parallel. T013 and T014 share `store.go` and run in order.
- US1 tests (T017 to T023) can all run in parallel.
- US2 backend tests (T035 to T037) can run in parallel. Frontend tasks T044 and T045 can run in parallel with backend work.
- US3 tests (T051, T052) can run in parallel.
- US5 tests (T059, T060) can run in parallel, and T064 can run in parallel with backend work.
- US6 tests (T066 to T069) can run in parallel.
- Polish tasks T075 to T078 can run in parallel.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together (they must fail before implementation):
Task: "T017 issuer_test.go with synctest"
Task: "T018 exchange_test.go table tests"
Task: "T019 ratelimit_test.go with synctest"
Task: "T020 token_test.go"
Task: "T021 authn workload_identity_test.go"
Task: "T022 api/exchange_test.go"
Task: "T023 serviceaccounts api_test.go token list"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Exchange a token and call the API with it, using a seeded policy
5. Deploy or demo the backend if ready. Self-serve use needs Phase 4.

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: exchange and API use (MVP)
3. US2: self-serve management API and form (usable without an admin ticket)
4. US3 and US4: role mapping and clear failures
5. US5: history and attribution
6. US6: org switch and private issuers
7. Polish and validation

---

## Notes

- `[P]` means different files and no dependency on an incomplete task.
- `[Story]` maps each task to its user story for traceability.
- Each story has an independent test and can be stopped at its checkpoint.
- Verify each test fails before implementing it.
- Commit only after review. Do not push without approval (AGENTS.md).
- Decisions made here without a reviewer, for the reviewers listed in the spec and research files to confirm:
  - Tests are included because research.md R16 and AGENTS.md require them.
  - Check policy with a pasted token or a stored exchange writes no exchange row and issues no token (T040, T062).
  - Refusals with no named service account are written to the server log only, not to history (T058, research.md R10).
  - Org switch has an API (T072) but no UI task, because the plan defines no UI surface for it. Add a UI task if one is wanted.
  - Frontend and backend tasks are split by PR as noted above.
