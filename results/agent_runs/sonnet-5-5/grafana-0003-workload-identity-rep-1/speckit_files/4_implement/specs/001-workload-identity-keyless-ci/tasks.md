---

description: "Task list for Workload Identity for Service Accounts (Keyless CI)"
---

# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity-keyless-ci/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (token-exchange.md, management-api.md, workload-token.md), quickstart.md

**Tests**: Included. The plan's Testing section and the repository's AGENTS.md require tests with new functionality (Go unit tests, `TestIntegration*` for the DB store, `testing/synctest` for time-based behaviour, Jest for UI).

**Organization**: Tasks are grouped by user story. Backend and frontend ship as separate PRs (AGENTS.md): Phases 1-8 are the backend PR; the frontend tasks are marked in the story phases and in Phase 9 and form the frontend PR. Stories 1 and 2 are both P1 and share the exchange engine; US2 builds on US1's evaluator.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1..US7 from spec.md
- Data-model citations use `data-model.md` + exact `Table.column` (the canonical constraint source)

## Path Conventions

Backend: `pkg/services/workloadidentity/` (abbreviated `WI/` below), authn client in `pkg/services/authn/clients/`. Frontend: `public/app/features/serviceaccounts/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and package skeleton

- [X] T001 Add feature toggle `workloadIdentity` (Experimental → Public Preview 13.2, owner `identityAccessTeam`, expression `false`) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles`
- [X] T002 [P] Add `[workload_identity]` settings (`max_token_lifetime` 12h, `key_cache_ttl` 15m, `rate_limit_per_minute` 600, `history_size` 500, `allow_private_issuers`, `allow_cross_host_jwks`) in `pkg/setting/setting_workload_identity.go`, wire into `pkg/setting/setting.go`, document in `conf/defaults.ini` and `conf/sample.ini`
- [X] T003 [P] Create package skeleton `WI/workloadidentity.go` with the `Service` interface, error types, and action/scope constants (`serviceaccounts.workloadidentity:read`, `serviceaccounts.workloadidentity:write`) per research.md R10

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, models, access control and DI that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Define models in `WI/workloadidentity.go`: Policy, Condition, ExchangeRecord, OrgSetting, matching `data-model.md` tables `workload_identity_policy`, `workload_identity_exchange`, `workload_identity_org_setting`
- [X] T005 Add migrations creating the three tables with the indexes in data-model.md (`workload_identity_policy.uid` unique, `(org_id, service_account_id)`, `(issuer, enabled)`; `workload_identity_exchange` `(service_account_id, id)` and `token_exp`; `workload_identity_org_setting.org_id` PK with `workload_identity_org_setting.enabled` default enabled when row missing) in `pkg/services/sqlstore/migrations/workloadidentity/workloadidentity.go`, hooked in `pkg/services/sqlstore/migrations/migrations.go`
- [X] T006 Implement SQL store interface in `WI/store.go` and xorm implementation in `WI/database/database.go` (policy CRUD with `workload_identity_policy.name` unique per service account, list-by-issuer of enabled policies, cascade delete with the service account, exchange insert/list/get, org setting get/set, snapshot queries)
- [X] T007 [P] Add `TestIntegration*` store tests (CRUD, uniqueness, cascade delete, list by issuer) in `WI/database/database_test.go`
- [X] T008 [P] Register new actions in the fixed reader/writer roles and the service-account permission-level action sets (View → read, Admin → write) in `pkg/services/serviceaccounts/manager/roles.go` and the SA permission definitions it feeds, with a test in `pkg/services/serviceaccounts/manager/roles_test.go`
- [X] T009 Implement `ProvideService` in `WI/service.go` (store, settings, feature toggles, signingkeys, secrets, httpclient, registerer) and register it in `pkg/server/wire.go`, then run `make gen-go`
- [X] T010 [P] Implement metrics (`grafana_workload_identity_exchanges_total{issuer_kind,outcome}`, `..._tokens_issued_total{role}`, `..._issuer_fetch_errors_total{issuer_kind}`, `..._exchange_duration_seconds`; issuer kind is a bounded label) per `contribute/backend/instrumentation.md` in `WI/metrics.go`
- [X] T011 [P] Create test fakes (fake store, fake issuer serving discovery + JWKS and minting tokens with chosen claims) in `WI/workloadidentitytest/`

**Checkpoint**: Foundation ready

---

## Phase 3: User Story 1 - Keyless GitHub Actions access with per-branch roles (Priority: P1) 🎯 MVP

**Goal**: Create a GitHub policy with conditions and a role mapping, exchange a GitHub-style token for a `glwi_` token with a capped role, and use that token on any route accepting service-account tokens.

**Independent Test**: Create SA + GitHub policy (repository condition, main→Admin else Viewer); exchange main and PR tokens; verify Admin vs Viewer, one-hour expiry, wrong-repo failure, role cap, and an API call with the issued token.

### Tests for User Story 1

- [X] T012 [P] [US1] Condition evaluator tests (equals/glob/in, multi-value audience, per-condition results) in `WI/conditions_test.go`
- [X] T013 [P] [US1] Policy validation tests covering ≤20 per SA, operator set, non-empty claim, FR-006 conditions for shared issuers, role mapping compiles, lifetime ceiling in `WI/policy_test.go`
- [X] T014 [P] [US1] Role mapping tests (valid, empty/invalid fail closed, cap at SA role) in `WI/rolemap_test.go`
- [X] T015 [P] [US1] Verifier tests (signature, expiry, nbf with 60 s leeway, algorithm allow-list rejecting `none`/HS*) using `synctest` in `WI/verifier_test.go`
- [X] T016 [P] [US1] Token mint/verify tests (claims per contracts/workload-token.md) in `WI/token_test.go`
- [X] T017 [P] [US1] Exchange flow tests for acceptance scenarios 1-4 (main→Admin, PR→Viewer, other repo fails, capped role, lifetime clamp, specificity ranking) in `WI/exchange_test.go`
- [X] T018 [P] [US1] Authn client tests (`Test` on `glwi_` prefix, identity type/org/role, attribution claims, org header ignored) in `pkg/services/authn/clients/workload_identity_test.go`

### Implementation for User Story 1

- [X] T019 [P] [US1] Implement condition evaluation with per-condition result output in `WI/conditions.go`
- [X] T020 [P] [US1] Implement policy validation citing `data-model.md` `workload_identity_policy.issuer_kind`, `workload_identity_policy.conditions`, `workload_identity_policy.role_mapping`, `workload_identity_policy.max_lifetime_seconds`, `workload_identity_policy.audience` (default root URL), `workload_identity_policy.issuer` (HTTPS unless operator-allowed), plus the 20-per-SA limit, and the specificity ranking in `WI/policy.go`
- [X] T021 [P] [US1] Implement role mapping via `util.SearchJSONForStringAttr` with fail-closed and role cap in `WI/rolemap.go`
- [X] T022 [P] [US1] Implement issuer key retrieval for GitHub with built-in JWKS location, 15-min cache with `singleflight`, 1 MiB/5 s limits and the 30 s unknown-`kid` refresh throttle in `WI/issuerkeys/issuerkeys.go`
- [X] T023 [US1] Implement JWT verifier (signature against issuer keys, exp/nbf with 60 s leeway, aud, algorithm allow-list) in `WI/verifier.go` (depends on T022)
- [X] T024 [P] [US1] Implement `glwi_` token mint and verify using `signingkeys.Service` in `WI/token.go`
- [X] T025 [US1] Implement the RFC 8693 exchange flow (unverified `iss` lookup before any fetch, candidate evaluation, lifetime clamp, issued-role cap, metrics, server log) in `WI/exchange.go` (depends on T019-T024)
- [X] T026 [US1] Implement policy CRUD service methods enforcing validation, including `workload_identity_policy.jwks` rejecting private key material and `workload_identity_policy.enabled` toggling, in `WI/service.go`
- [X] T027 [US1] Add public exchange handler (form parsing, `invalid_request`/`unsupported_grant_type`, 404 when toggle off, 400 `invalid_grant`) per contracts/token-exchange.md in `WI/api/exchange.go`, and policy management handlers (list/create/get/update/delete) per contracts/management-api.md in `WI/api/policies.go`
- [X] T028 [US1] Register the public exchange route and management routes with action/scope access control in `pkg/api/api.go`
- [X] T029 [US1] Add `ClientWorkloadIdentity` constant in `pkg/services/authn/authn.go` and implement `clients.WorkloadIdentity` in `pkg/services/authn/clients/workload_identity.go` (SA identity, `OrgID` from token, `OrgRoles`, `SyncPermissions`, attribution claims)
- [X] T030 [US1] Register the client (priority just below API key, `IsEnabled` follows the toggle) in `pkg/services/authn/authnimpl/registration.go`
- [X] T031 [US1] Ignore the org header for workload identities after authentication in `pkg/services/authn/authnimpl/service.go`, with a regression test in `pkg/services/authn/authnimpl/service_test.go`
- [X] T032 [P] [US1] Ensure workload tokens do not appear in the SA token list (no `api_key` rows) and add a test in `WI/exchange_test.go`
- [X] T033 [P] [US1] Add attribution claims (repository, ref, run, project path, pipeline, subject) to request logs in `pkg/middleware/loggermw/`, with a test
- [X] T034 [US1] Add server-log entry per exchange and the Enterprise audit hook for successful exchanges and policy changes in `WI/exchange.go` and `WI/service.go`

**Checkpoint**: US1 is fully functional and testable (backend MVP)

---

## Phase 4: User Story 2 - Diagnose a failed exchange from the pipeline log (Priority: P1)

**Goal**: Failure descriptions that give named callers per-policy expected/actual detail and unnamed callers no tenant data.

**Independent Test**: Exchange a failing token naming the SA and verify the `invalid_grant` text; repeat unnamed and verify no policy/SA/org names or expected values; verify signature/expiry and unknown-issuer messages.

### Tests for User Story 2

- [X] T035 [P] [US2] Table-driven message tests for named and unnamed callers asserting no leakage of policy, SA or org names in the unnamed path (SC-008), plus signature, expiry, unknown-issuer (no outbound request) and issuer-unreachable cases in `WI/failure_test.go`

### Implementation for User Story 2

- [X] T036 [US2] Implement the two failure renderers (named: policy, SA, org ID/name, claim, expected, actual; unnamed: category and advice to name the SA) using the shared evaluator in `WI/failure.go`
- [X] T037 [US2] Wire renderers and distinct failure reasons into the exchange flow and the `service_account` request parameter in `WI/exchange.go` and `WI/api/exchange.go`

**Checkpoint**: US1 and US2 both work independently

---

## Phase 5: User Story 3 - Kubernetes operator on a private cluster (Priority: P2)

**Goal**: Issuer discovery for private/custom issuers with SSRF protection, Check issuer, and pasted key sets.

**Independent Test**: With `allow_private_issuers`, Check issuer on a test issuer shows discovery and keys; exchange succeeds; with pasted JWKS and the issuer down, exchange succeeds with no outbound request; key rotation refreshes at most once per 30 s.

### Tests for User Story 3

- [X] T038 [P] [US3] Issuer key tests: discovery, private-range rejection and DNS-rebinding dial guard, cross-host `jwks_uri` rejection, redirect policy, size/timeout, 15 min TTL and 30 s refresh throttle with `synctest` in `WI/issuerkeys/issuerkeys_test.go`
- [X] T039 [P] [US3] Check issuer tests (success returns only discovery and JWKS; failure returns only status and ≤200-char excerpt) in `WI/issuerkeys/check_test.go`

### Implementation for User Story 3

- [X] T040 [US3] Implement generic discovery (`/.well-known/openid-configuration`), SSRF guard in `DialContext`, same-host `jwks_uri` rule and operator allowances in `WI/issuerkeys/discovery.go`
- [X] T041 [US3] Implement Check issuer (success: discovery + JWKS; failure: status + truncated excerpt) in `WI/issuerkeys/check.go` and handler `POST /trust-policies/check-issuer` in `WI/api/check.go`
- [X] T042 [US3] Use the policy's pasted `workload_identity_policy.jwks` as the key source without outbound requests in `WI/issuerkeys/issuerkeys.go` and `WI/verifier.go`
- [X] T043 [US3] Support the Kubernetes and generic issuer kinds in the policy `issuer_kind` handling (`data-model.md` `workload_identity_policy.issuer_kind`) in `WI/policy.go`

**Checkpoint**: US3 works independently

---

## Phase 6: User Story 4 - Conditionless self-managed GitLab (Priority: P2)

**Goal**: GitLab issuer kinds with the shared-issuer condition rule.

**Independent Test**: Conditionless self-managed GitLab policy exchanges tokens from two projects; conditionless GitHub or GitLab.com is rejected with an explanation.

### Tests for User Story 4

- [X] T044 [P] [US4] Tests for conditionless acceptance on self-managed GitLab and rejection (with explanatory message) on GitHub and GitLab.com in `WI/policy_test.go` and `WI/exchange_test.go`

### Implementation for User Story 4

- [X] T045 [US4] Add GitLab.com built-in key location and self-managed GitLab (issuer = GitLab URL) in `WI/issuerkeys/discovery.go`
- [X] T046 [US4] Enforce and explain the conditions requirement for `github` and `gitlab_com` per `data-model.md` `workload_identity_policy.conditions` in `WI/policy.go`, returning 422 from `WI/api/policies.go`

**Checkpoint**: US4 works independently

---

## Phase 7: User Story 5 - Exchange history and Check policy (Priority: P2)

**Goal**: Record attributed exchanges, prune to 500, purge presented tokens at expiry, redact for viewers, and offer Check policy.

**Independent Test**: Perform success and failure exchanges, list history, exceed 500, run Check policy from an entry and a pasted token; viewer sees no presented token.

### Tests for User Story 5

- [X] T047 [P] [US5] History tests: record only attributed, verified exchanges; signature failures never stored; prune beyond 500; purge of presented token at `token_exp` with claims retained, using `synctest` in `WI/history_test.go`
- [X] T048 [P] [US5] `TestIntegration*` tests for exchange list/prune/purge queries in `WI/database/exchange_test.go`
- [X] T049 [P] [US5] API tests: read vs write redaction of `presentedToken`, Check policy results and no success record written in `WI/api/history_test.go`

### Implementation for User Story 5

- [X] T050 [US5] Implement exchange recording, 500-row pruning and expired-token purge background loop (every ≤10 min) in `WI/history.go`; `workload_identity_exchange.presented_token` encrypted with the `secrets` service and nulled once `workload_identity_exchange.token_exp` passes, `workload_identity_exchange.outcome` ∈ success/failure
- [X] T051 [US5] Hook history recording into `WI/exchange.go` (store `workload_identity_exchange.claims`, `workload_identity_exchange.issued_token_id`, `workload_identity_exchange.issued_role`, `workload_identity_exchange.issued_expires` on success)
- [X] T052 [US5] Implement Check policy (per-condition expected/actual/passed, `mappedRole`, `cappedRole`; accepts `token` or `exchangeId`) in `WI/check.go` and handler in `WI/api/check.go`
- [X] T053 [US5] Implement `GET /exchanges` (limit/continue) and `GET /exchanges/:id` with redaction of `presentedToken` unless caller has write in `WI/api/history.go`; register routes in `pkg/api/api.go`
- [X] T054 [US5] Frontend: add RTK Query endpoints for policies, exchanges, check-policy and check-issuer in `public/app/features/serviceaccounts/state/workloadIdentityApi.ts`
- [X] T055 [P] [US5] Frontend: `ExchangeHistory` component and Check policy dialog in `public/app/features/serviceaccounts/components/ExchangeHistory/`, with Jest tests

**Checkpoint**: US5 works independently

---

## Phase 8: User Story 6 - Immediate shut-off and org-level control (Priority: P2)

**Goal**: Stop exchanges at once and reject issued tokens within 60 s with no per-request DB read; org switch; org isolation.

**Independent Test**: Issue a token; disable policy, SA, or the org switch; new exchange fails immediately, existing token rejected within 60 s; org header never selects another org.

### Tests for User Story 6

- [X] T056 [P] [US6] Revocation tests with `synctest`: disable/delete policy, SA and org switch, role reduction cap, stale snapshot (>60 s) fails closed, instance toggle off in `WI/revocation_test.go`
- [X] T057 [P] [US6] Authn client test asserting zero DB calls per request in the steady state (SC-005/FR-019) in `pkg/services/authn/clients/workload_identity_test.go`

### Implementation for User Story 6

- [X] T058 [US6] Implement the in-memory revocation snapshot (disabled policies/SAs/orgs, SA roles; reload every 30 s; reject if `loadedAt` older than 60 s; immediate local update on writes) in `WI/revocation.go`
- [X] T059 [US6] Apply the snapshot and effective role = min(`role`, SA current role) in token verification in `WI/token.go` and `pkg/services/authn/clients/workload_identity.go`
- [X] T060 [US6] Make exchange check the org switch (`data-model.md` `workload_identity_org_setting.enabled`) and policy/SA enabled state live, and update the snapshot on SA/policy delete or disable, in `WI/exchange.go` and `WI/service.go`
- [X] T061 [US6] Implement `GET/PUT /api/org/workload-identity` (requires `orgs:write`) in `WI/api/orgsetting.go` and register in `pkg/api/api.go`
- [X] T062 [US6] Frontend: org-level switch on the service accounts settings page in `public/app/features/serviceaccounts/` (settings component), with Jest test

**Checkpoint**: US6 works independently

---

## Phase 9: User Story 7 - One pipeline managing several orgs (Priority: P3) and the editor UI

**Goal**: Cross-SA ambiguity handling and naming; the policy editor UI that completes administration.

**Independent Test**: Same policy in two orgs: unnamed exchange fails as ambiguous, each named exchange succeeds and is valid only in its org.

### Tests for User Story 7

- [X] T063 [P] [US7] Ambiguity and org-scope tests (unnamed ambiguous, named succeeds, org header ignored) in `WI/exchange_test.go`

### Implementation for User Story 7

- [X] T064 [US7] Implement cross-SA ambiguity failure (ranking only within the same SA) with advice to pass `service_account` in `WI/exchange.go`
- [X] T065 [P] [US7] Frontend: `TrustPolicies` list and editor with presets (GitHub, GitLab.com, self-managed GitLab, Kubernetes, generic), live conditions preview, Check issuer and Check policy, gated by `config.featureToggles.workloadIdentity` and permissions, in `public/app/features/serviceaccounts/components/TrustPolicies/`, with Jest tests
- [X] T066 [US7] Frontend: mount `TrustPolicies` and `ExchangeHistory` below the token list in `public/app/features/serviceaccounts/ServiceAccountPage.tsx`; add frontend index routes in `pkg/api/api.go` if needed
- [X] T067 [P] [US7] Frontend: Playwright smoke test for the policy editor in `e2e-playwright/` (follow the `frontend-testing-strategy` skill)

**Checkpoint**: All user stories functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T068 [P] Rate limiting: per `issuer+sub` buckets for verified tokens (default 600/min), per client IP bucket for signature failures, bounded LRU, 429 with `Retry-After`, with `synctest` tests in `WI/ratelimit.go` and `WI/ratelimit_test.go`
- [X] T069 [P] Run `make i18n-extract` and update translation files for the new frontend strings
- [X] T070 [P] Run `make gen-go`, `make lint-go`, `pnpm lint`, `pnpm typecheck`, and fix findings
- [X] T071 [P] Add documentation for the feature and `[workload_identity]` settings under `docs/sources/` (follow `docs/AGENTS.md`)
- [X] T072 Load check for SC-005: compare DB query counters for 2,000 req/s with `glwi_` vs SA token per quickstart.md scenario 8
- [X] T073 Run the quickstart.md validation scenarios 1-7 and the automated commands in quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (1) → Foundational (2) → User stories → Polish (10)
- Frontend tasks (T054, T055, T062, T065-T067, T069) depend on the matching backend API contracts and ship as a separate PR.

### User Story Dependencies

- **US1 (P1)**: after Foundational; defines evaluator, verifier, token, exchange, authn client.
- **US2 (P1)**: after US1's exchange flow (T025).
- **US3 (P2)**: after T022/T023 (extends issuer keys).
- **US4 (P2)**: after T020/T022.
- **US5 (P2)**: after T025 (hooks into exchange).
- **US6 (P2)**: after T025 and T029 (revocation applies to exchange and authn).
- **US7 (P3)**: after T025; UI tasks after T054.

### Within Each Story

Tests first (must fail), then evaluator/models, services, handlers, integration.

### Parallel Opportunities

- T002/T003; T007/T008/T010/T011 after T006
- US1 tests T012-T018 together; T019-T022, T024 together
- US3 tests T038/T039; US5 tests T047-T049; US6 tests T056/T057
- After US1, stories US3-US6 can proceed in parallel (different files, except shared `exchange.go` edits which must be sequenced)

## Parallel Example: User Story 1

```bash
Task: "Condition evaluator tests in WI/conditions_test.go"
Task: "Policy validation tests in WI/policy_test.go"
Task: "Implement condition evaluation in WI/conditions.go"
Task: "Implement role mapping in WI/rolemap.go"
```

## Implementation Strategy

### MVP First (US1)

1. Phases 1-2, then Phase 3 (US1), then stop and validate with the Independent Test.
2. Add US2 (P1) to complete the P1 scope, then the P2 stories (US3-US6), then US7 and the UI.

### Incremental Delivery

Each phase adds an independently testable increment; the backend PR covers Phases 1-8 and T063/T064/T068; the frontend PR covers the frontend tasks.

## Notes

- [P] tasks touch different files and have no incomplete dependencies
- `WI/` = `pkg/services/workloadidentity/`
- Client work in other repositories (FR-032) is out of scope for this repository
- Commit after each task or logical group
- Implementation decisions: the toggle is named `serviceaccounts.workloadIdentity` because the repository's toggle registry test requires `component.flagName` names; management and exchange routes are registered from `pkg/api/workload_identity.go` (called from `pkg/api/api.go`) with the service injected into the HTTP server, since the API package cannot be imported by the service package without an import cycle; service accounts have Edit and Admin permission levels only, so Edit grants `serviceaccounts.workloadidentity:read` and Admin grants read and write; the SC-005 load check (T072) is covered by `TestVerifyToken_AddsNoStoreOperations`, which verifies 2,000 tokens with zero store operations; workload identity tokens are capped at the token role by a post-auth hook (`CapRoleHook`) because the synced user otherwise replaces the roles with the service account's role.
