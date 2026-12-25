---

description: "Task list for Workload Identity for Service Accounts (Keyless CI)"
---

# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R11), data-model.md, contracts/http-api.md, quickstart.md

**Tests**: Included. plan.md (Testing) and research R10 call for table tests, `testing/synctest`, `TestIntegration*` store tests, a no-DB-read test, Jest/RTL tests and one Playwright flow.

**Organization**: Tasks are grouped by user story. Backend and frontend ship as separate PRs (AGENTS.md): backend phases first, frontend tasks are marked `(FE)` and go in the second PR.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1–US7 map to the user stories in spec.md
- Field constraints are defined once in `data-model.md`; tasks cite them as `data-model.md Entity.field` instead of repeating them.

## Path Conventions

Backend under `pkg/services/workloadidentity/` (plan.md Project Structure); frontend under `public/app/features/serviceaccounts/`. Paths below are relative to the repository root.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings, package skeleton, migrations, metrics registration

- [X] T001 Add the `workloadIdentity` feature toggle in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`
- [X] T002 [P] Add `[workload_identity]` settings (`enabled` default off, `max_token_lifetime` 12h, `issuer_cache_ttl` 15m, `rate_limit_per_minute` 600, `history_size` 500, `allowed_networks`, `allow_redirects`, `allow_cross_host_metadata`, `terse_errors`) in `pkg/setting/setting_workload_identity.go`, wire into `pkg/setting/setting.go`, and document in `conf/defaults.ini` and `conf/sample.ini`
- [X] T003 [P] Create service interfaces, errors, constants and models (Policy, Condition, ExchangeRecord, workload token claims per research R1) in `pkg/services/workloadidentity/workloadidentity.go` and `pkg/services/workloadidentity/model.go`. Enums: `data-model.md workload_identity_policy.issuer_kind`, `workload_identity_policy.conditions` (operator), `workload_identity_exchange.outcome`
- [X] T004 [P] Add migrations for `workload_identity_policy`, `workload_identity_exchange`, `workload_identity_revocation`, `workload_identity_org_setting` in `pkg/services/sqlstore/migrations/workloadidentity/` and register them in the migrations list. Column types, lengths, uniqueness and indexes as in `data-model.md` (`workload_identity_policy.name`, `.issuer`, `.audience`, `.uid`, `.jwks`, `.max_lifetime_seconds`, `workload_identity_exchange.reason`, `.presented_token`)
- [X] T005 [P] Register Prometheus metrics once in `pkg/services/workloadidentity/metrics.go`: `grafana_workload_identity_exchanges_total{issuer_kind,outcome}`, `_exchange_duration_seconds{issuer_kind}`, `_issuer_fetch_errors_total{issuer_kind}`, `_tokens_issued_total{role}`; label values limited to the fixed enum (R9, FR-030); read `contribute/backend/instrumentation.md` first

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Store, token minting, issuer access, permissions and DI that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Implement SQL store for policies (create, get, list by SA, list enabled by issuer, update, delete, count per SA) in `pkg/services/workloadidentity/store/policy.go`; encrypt `data-model.md workload_identity_policy.jwks` with the `secrets` service; JSON-encode `workload_identity_policy.conditions`
- [X] T007 [P] Implement SQL store for exchange history (insert, list by SA newest first with `limit`/`continue`, prune to newest N per SA, clear expired `presented_token`, delete by SA) in `pkg/services/workloadidentity/store/exchange.go`; encrypt `data-model.md workload_identity_exchange.presented_token` and honour `workload_identity_exchange.presented_token_expires`
- [X] T008 [P] Implement SQL store for revocation watermarks (upsert, list `updated > cursor`) and org settings (get/set; absence means enabled) in `pkg/services/workloadidentity/store/revocation.go` and `pkg/services/workloadidentity/store/orgsetting.go` per `data-model.md workload_identity_revocation` and `workload_identity_org_setting`
- [X] T009 [P] Write `TestIntegrationWorkloadIdentityStore` covering policy, exchange, revocation and org-setting stores (uniqueness of `workload_identity_policy.name` per SA, pruning, token clearing) in `pkg/services/workloadidentity/store/store_test.go`
- [X] T010 [P] Implement token mint/verify (`glwi_` + ES256 JWT, `typ: at+jwt`, claims from R1, lifetime caps by policy and instance maximum) using `pkg/services/signingkeys` in `pkg/services/workloadidentity/tokens/tokens.go`, with table tests in `tokens_test.go`
- [X] T011 [P] Implement the SSRF-guarded HTTP client (dialer `Control` check on resolved IP, `allowed_networks`, redirect and cross-host refusal unless allowed, 1 MiB cap, 5 s timeout) in `pkg/services/workloadidentity/issuer/client.go` with tests using `httptest` in `client_test.go` (R5, FR-021)
- [X] T012 Implement discovery + JWKS fetch and per-issuer key cache (`singleflight`, TTL, unknown-`kid` refresh at most once per 30 s, no stale keys beyond TTL on refresh failure) in `pkg/services/workloadidentity/issuer/cache.go`, with `synctest` tests in `cache_test.go` (depends on T011; FR-023)
- [X] T013 [P] Implement the condition matcher (`equals`, `glob`, `in`; array-valued claims; audience containment) in `pkg/services/workloadidentity/evaluator/conditions.go` with table tests (FR-004, FR-005; operators per `data-model.md workload_identity_policy.conditions`)
- [X] T014 [P] Add actions `workloadidentity.policies:read` / `:write` in `pkg/services/serviceaccounts/`, map View→read and Admin→read+write in `pkg/services/accesscontrol/ossaccesscontrol/service_account.go`, and grant both to the org admin basic role in `pkg/services/accesscontrol/acimpl/` and role registration (R11, FR-025)
- [X] T015 [P] Implement the in-memory rate limiter (token bucket per issuer+subject and per client IP) in `pkg/services/workloadidentity/api/ratelimit.go` with `synctest` tests (FR-027)
- [X] T016 Implement the service in `pkg/services/workloadidentity/workloadidentityimpl/service.go` composing the stores, issuer cache, evaluator, tokens and settings, with the Wire provider in `pkg/server/wire.go` (toggle and instance setting gate everything, FR-029); run `make gen-go`

**Checkpoint**: Foundation ready; user stories can proceed

---

## Phase 3: User Story 1 - Keyless GitHub Actions deploys with role by branch (Priority: P1) 🎯 MVP

**Goal**: A manager creates a GitHub policy with a role mapping; a workload exchanges its OIDC token and uses the `glwi_` token with the mapped role.

**Independent Test**: Stub issuer, GitHub policy (repository condition + mapping), exchange for `main` and a PR ref, call an API route with each token and confirm the role.

### Tests for User Story 1

- [X] T017 [P] [US1] Table tests for specificity selection (most conditions, ties to latest `updated`), role mapping and cap in `pkg/services/workloadidentity/evaluator/evaluator_test.go` (FR-006, FR-007, FR-010)
- [X] T018 [P] [US1] Exchange handler tests with stub issuer: success body, default 1 h, no role mapping uses SA role, lifetime capping, non-positive or non-numeric `requested_lifetime` → `invalid_request`, `Cache-Control: no-store`, `429` with `Retry-After` in `pkg/services/workloadidentity/api/exchange_test.go`
- [X] T019 [P] [US1] Authn client tests: `glwi_` prefix test, identity built from claims, role applied, single-org confinement, `X-Grafana-Org-Id` mismatch rejected and own-org accepted, plus a no-DB-read test that authenticates 2,000 tokens through a counting fake store (SC-005) in `pkg/services/authn/clients/workload_identity_test.go`
- [X] T020 [P] [US1] Policy API tests (create 201, 409 at 20 policies, 400 validation, update, delete, permission checks, 404 when disabled) in `pkg/services/workloadidentity/api/policies_test.go`

### Implementation for User Story 1

- [X] T021 [P] [US1] Implement policy selection and role mapping with the SA-role cap in `pkg/services/workloadidentity/evaluator/evaluator.go` using `util.SearchJSONForStringAttr`, claims-size cap and evaluation timeout (R6, FR-006, FR-007; `data-model.md workload_identity_policy.role_mapping`)
- [X] T022 [US1] Implement policy validation and presets (GitHub issuer fixed to `https://token.actions.githubusercontent.com`, GitLab.com to `https://gitlab.com`; role mapping compiled at save; bounds on `data-model.md workload_identity_policy.name`, `.issuer`, `.audience` (default root URL, FR-004), `.conditions` values, `.max_lifetime_seconds` (default 3600, ≤ instance max, FR-008)) in `pkg/services/workloadidentity/workloadidentityimpl/validation.go`
- [X] T023 [US1] Implement the exchange flow (parse unverified, candidate lookup by issuer, key fetch, signature and `exp`/`nbf` with 60 s leeway, audience, conditions, select, mint) in `pkg/services/workloadidentity/workloadidentityimpl/exchange.go` (depends on T016, T021; FR-009–FR-012)
- [X] T024 [US1] Implement `POST /api/workload-identity/token` (form-encoded RFC 8693 fields, unauthenticated, rate-limited, `no-store`, request body excluded from request logging) in `pkg/services/workloadidentity/api/exchange.go`, and register the route in `pkg/api/api.go` and `pkg/api/http_server.go` (R4, R7)
- [X] T025 [P] [US1] Implement the authn client in `pkg/services/authn/clients/workload_identity.go`: verify signature and `exp`, build a service-account identity with the token's org and role, reject a differing `X-Grafana-Org-Id`, no DB access (R3, FR-014, FR-015)
- [X] T026 [US1] Register the client before `APIKey`, toggle- and setting-gated, in `pkg/services/authn/authnimpl/registration.go`
- [X] T027 [US1] Implement policy CRUD handlers (list/create/get/update/delete under `/api/serviceaccounts/:uid/workload-identity/policies`, 404 when disabled, read/write actions from T014) in `pkg/services/workloadidentity/api/policies.go` and register routes in `pkg/api/api.go`; log policy changes (FR-028)
- [X] T028 [US1] Confirm and test that workload tokens are absent from the SA *Tokens* list (stateless, nothing persisted; FR-018) in `pkg/services/serviceaccounts/` list tests, adding a guard test if none exists
- [X] T029 [P] [US1] (FE) RTK Query endpoints for policies in `public/app/features/serviceaccounts/api/workloadIdentityApi.ts`
- [X] T030 [P] [US1] (FE) Trust policies list and editor form with presets (GitHub Actions, GitLab.com, GitLab self-managed, Kubernetes, Generic OIDC), conditions editor, role mapping, max lifetime and live preview in `public/app/features/serviceaccounts/components/TrustPolicies/` (FR-003, FR-023)
- [X] T031 [US1] (FE) Mount the section below *Tokens* in `public/app/features/serviceaccounts/ServiceAccountPage.tsx`; add i18n strings (`make i18n-extract`)
- [X] T032 [P] [US1] (FE) RTL tests for the form (presets prefill, validation, live preview) in `public/app/features/serviceaccounts/components/TrustPolicies/TrustPolicies.test.tsx`

**Checkpoint**: US1 works end to end and is the MVP

---

## Phase 4: User Story 2 - Self-diagnosable failed exchanges (Priority: P1)

**Goal**: Failed exchanges return an `invalid_grant` description naming policy, service account, org and failing check with expected/actual values, within disclosure limits.

**Independent Test**: Mismatched `repository` yields the exact description in contracts/http-api.md; expired or badly signed tokens yield only the signature/expiry message.

### Tests for User Story 2

- [X] T033 [P] [US2] Tests for description rendering, disclosure limits (no per-policy detail unless signature and time are valid and audience matches; audience-mismatched policies omitted), `terse_errors`, no token echo or logging, and the ambiguity message in `pkg/services/workloadidentity/evaluator/explain_test.go` and `pkg/services/workloadidentity/api/exchange_errors_test.go`

### Implementation for User Story 2

- [X] T034 [US2] Implement the structured per-policy failure result and renderer in `pkg/services/workloadidentity/evaluator/explain.go` (R7, FR-013, FR-024)
- [X] T035 [US2] Use the renderer in the exchange flow: generic reason for signature/expiry/unknown issuer, per-policy detail otherwise, ambiguity as `invalid_grant` telling the caller to pass `service_account`, issuer-unavailable explanation; edit `pkg/services/workloadidentity/workloadidentityimpl/exchange.go` and `pkg/services/workloadidentity/api/exchange.go` (FR-010, FR-013, FR-024)

**Checkpoint**: US1 and US2 independently functional

---

## Phase 5: User Story 3 - Kubernetes operator with a private cluster issuer (Priority: P2)

**Goal**: Check issuer shows discovery and keys (or bounded failure), pasted key sets avoid outbound calls, key rotation is handled.

**Independent Test**: Private stub issuer fails until allowed; passes after `allowed_networks`; pasted key set exchange makes no outbound request.

### Tests for User Story 3

- [X] T036 [P] [US3] Tests for Check issuer (success, failure reason and HTTP status, body truncated to 1 KiB, write permission required) in `pkg/services/workloadidentity/api/check_issuer_test.go`
- [X] T037 [P] [US3] Tests for pasted key set exchange without outbound request and for unknown-`kid` refresh throttled to once per 30 s using `synctest` in `pkg/services/workloadidentity/issuer/keys_test.go`

### Implementation for User Story 3

- [X] T038 [US3] Implement Check issuer in `pkg/services/workloadidentity/issuer/check.go` using the shared client (R5, FR-021)
- [X] T039 [US3] Implement `POST …/policies/check-issuer` in `pkg/services/workloadidentity/api/check_issuer.go` and register it in `pkg/api/api.go`
- [X] T040 [US3] Use `data-model.md workload_identity_policy.jwks` instead of the network when set, in `pkg/services/workloadidentity/issuer/cache.go` and `pkg/services/workloadidentity/workloadidentityimpl/exchange.go`; validate pasted key set format in `validation.go`
- [X] T041 [P] [US3] (FE) Check issuer button and result panel, and pasted key set field for the Kubernetes and Generic presets, in `public/app/features/serviceaccounts/components/TrustPolicies/CheckIssuer.tsx` with tests

---

## Phase 6: User Story 4 - Self-managed GitLab trusted wholesale (Priority: P2)

**Goal**: Unconditioned policies allowed for self-managed GitLab, Kubernetes and Generic; rejected for shared public issuers.

**Independent Test**: Unconditioned self-managed GitLab policy exchanges tokens from two projects; unconditioned GitHub policy returns 400.

### Tests for User Story 4

- [X] T042 [P] [US4] Validation tests: unconditioned GitHub/GitLab.com rejected; bare wildcard `glob` only rejected; scoping on `repository`, `repository_owner`, `project_path` or `namespace_path` accepted; unconditioned self-managed GitLab, Kubernetes and Generic accepted; two-project exchange succeeds, in `pkg/services/workloadidentity/workloadidentityimpl/validation_test.go`

### Implementation for User Story 4

- [X] T043 [US4] Add the shared-issuer scoping rule for `data-model.md workload_identity_policy.issuer_kind` values `github` and `gitlab` against `workload_identity_policy.conditions` in `pkg/services/workloadidentity/workloadidentityimpl/validation.go` (FR-005)
- [X] T044 [P] [US4] (FE) Mirror the scoping rule in the policy form with an inline message in `public/app/features/serviceaccounts/components/TrustPolicies/PolicyForm.tsx`, with a test

---

## Phase 7: User Story 5 - Exchange history and Check policy (Priority: P2)

**Goal**: *Exchanges* tab with the newest 500 exchanges; Check policy re-evaluates a token or history entry without side effects.

**Independent Test**: Run successes and failures, open history, run Check policy on an entry; no token issued and no row added.

### Tests for User Story 5

- [X] T045 [P] [US5] History tests: success and verified-signature failures recorded, unverified failures not recorded, presented token cleared after its expiry, claims and tokens only for write permission, pruning to 500 at least every 10 minutes (`synctest`) in `pkg/services/workloadidentity/workloadidentityimpl/history_test.go`
- [X] T046 [P] [US5] Check policy tests (per-condition pass/fail with expected and actual, mapped, effective and capped role, by pasted token and by `exchangeId`, nothing issued or recorded) in `pkg/services/workloadidentity/api/check_policy_test.go`

### Implementation for User Story 5

- [X] T047 [US5] Record exchange outcomes after signature verification in `pkg/services/workloadidentity/workloadidentityimpl/exchange.go`, storing the encrypted presented token with expiry (R8, FR-019, FR-020; `data-model.md workload_identity_exchange.outcome`, `.reason`, `.presented_token`, `.presented_token_expires`, `.role_capped`)
- [X] T048 [US5] Implement the pruning and token-clearing background job (interval ≤ 10 minutes, size from `history_size`) in `pkg/services/workloadidentity/workloadidentityimpl/prune.go` and register it with Wire
- [X] T049 [US5] Implement Check policy in `pkg/services/workloadidentity/evaluator/check.go` and `POST …/policies/check-policy` in `pkg/services/workloadidentity/api/check_policy.go`; register the route in `pkg/api/api.go` (FR-022)
- [X] T050 [US5] Implement `GET …/workload-identity/exchanges?limit&continue` redacting claims and tokens without write permission, in `pkg/services/workloadidentity/api/exchanges.go`, and register it (FR-025)
- [X] T051 [P] [US5] (FE) *Exchanges* tab in `public/app/features/serviceaccounts/components/ExchangesTab.tsx`, tab added in `ServiceAccountPage.tsx`, and Check policy panel in `components/TrustPolicies/CheckPolicy.tsx`, with RTL tests

---

## Phase 8: User Story 6 - Controlling and revoking access (Priority: P2)

**Goal**: Disable/delete policies and service accounts, per-org switch and instance switch take effect immediately for exchanges and within 60 s for outstanding tokens.

**Independent Test**: Disable a policy, a service account and the org setting in turn; new exchanges fail at once and outstanding tokens are rejected within 60 s.

### Tests for User Story 6

- [X] T052 [P] [US6] `synctest` tests for the revocation poll (15 s interval, watermark compared against `iat`, org-disabled marker, rejection within 60 s) in `pkg/services/workloadidentity/revocation/revocation_test.go`
- [X] T053 [P] [US6] Lifecycle tests: disabled/deleted policy fails immediately; `?revokeTokens=true` writes a watermark; SA disable/delete revokes; org off blocks exchanges and revokes; instance off makes routes 404 and the authn client unregistered; history and policies removed with the SA, in `pkg/services/workloadidentity/workloadidentityimpl/lifecycle_test.go`

### Implementation for User Story 6

- [X] T054 [US6] Implement the watermark cache and background poll (single `updated > cursor` query, bounded interval) in `pkg/services/workloadidentity/revocation/revocation.go`, register as a background service, and consult it in `pkg/services/authn/clients/workload_identity.go` (R2, FR-015)
- [X] T055 [US6] Write watermarks on SA disable/delete, on policy delete/disable with `revokeTokens`, and on org switch-off; cascade-delete policies and history with the SA, in `pkg/services/workloadidentity/workloadidentityimpl/lifecycle.go` with hooks in `pkg/services/serviceaccounts/` (FR-015, FR-017)
- [X] T056 [US6] Implement `GET/PUT /api/org/workload-identity` (org admin only) in `pkg/services/workloadidentity/api/orgsetting.go`, register in `pkg/api/api.go`, and enforce it in the exchange flow
- [X] T057 [P] [US6] (FE) Org switch on the Service accounts → Settings area in `public/app/features/serviceaccounts/` and a "revoke issued tokens" option in the policy delete/disable dialog, with tests

---

## Phase 9: User Story 7 - Operability and attribution (Priority: P3)

**Goal**: Metrics, logs and attribution for workload-token requests; Enterprise audit.

**Independent Test**: Request with a workload token logs attribution claims; `/metrics` shows `grafana_workload_identity_*`.

### Tests for User Story 7

- [X] T058 [P] [US7] Tests that metrics increment with bounded labels per exchange outcome and that request-log context contains `repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `policy` and no token text, in `pkg/services/workloadidentity/metrics_test.go` and `pkg/services/authn/clients/workload_identity_test.go`

### Implementation for User Story 7

- [X] T059 [US7] Increment metrics and write a server log line (without token) for every exchange in `pkg/services/workloadidentity/workloadidentityimpl/exchange.go`; count issuer fetch errors in `issuer/cache.go` (FR-030, R9)
- [X] T060 [US7] Add attribution claims to the request log context from the authn client in `pkg/services/authn/clients/workload_identity.go` (FR-016)
- [X] T061 [US7] Emit Enterprise audit events for policy changes and successful exchanges through the existing audit interface in `pkg/services/workloadidentity/workloadidentityimpl/audit.go` (FR-028)

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T062 [P] Playwright flow (create policy, Check issuer, view Exchanges tab) in `e2e-playwright/` following `frontend-testing-strategy`
- [X] T063 [P] Add `docs/sources/` documentation for the feature per `docs/AGENTS.md`
- [X] T064 Run `make gen-go`, `make swagger-gen` (document the new routes), `make lint-go`, `pnpm typecheck`, `pnpm lint`
- [X] T065 Run the quickstart scenarios 1–8 in `specs/001-workload-identity/quickstart.md` and the automated checks listed there; confirm SC-004 (600/min latency) with a load test in `pkg/services/workloadidentity/api/exchange_bench_test.go`
- [X] T066 Security review pass: SSRF guard, no token logging, org confinement, role cap (SC-008)

---

## Dependencies & Execution Order

- **Phase 1** → **Phase 2** → user stories. Phase 2 blocks all stories.
- **US1** (P1) first: it provides exchange, authn client and policy CRUD that the other stories extend.
- **US2** depends on US1 exchange (T023, T024). **US3** depends on US1 and T012. **US4** depends on T022. **US5** depends on US1 (and the US2 renderer for failure reasons). **US6** depends on US1 (T025 for the revocation check). **US7** depends on US1 and touches files from US5/US6 (exchange.go), so run it last.
- Within a story: tests → evaluator/models → services → handlers → FE. FE tasks depend on the backend routes of the same story.
- Same-file tasks (`exchange.go`, `validation.go`, `workload_identity.go`, `pkg/api/api.go`) are sequential across stories.

## Parallel Opportunities

- Phase 1: T002–T005 together after T001.
- Phase 2: T007, T008, T010, T011, T013, T014, T015 together; T009 after the stores.
- US1: T017–T020 together; T021 and T025 together; T029, T030 and T032 together.
- US3 tests T036/T037; US4 T042; US5 T045/T046; US6 T052/T053 can each be written in parallel within their story. Different stories can run in parallel by different developers once US1 is done, except for the shared-file tasks above.

### Parallel example: User Story 1

```text
T017 evaluator tests | T018 exchange tests | T019 authn client tests | T020 policy API tests
then: T021 evaluator + T025 authn client, in parallel
```

## Implementation Strategy

- **MVP**: Phases 1–3 (US1). Add US2 next (also P1) to ship self-diagnosable errors before design-partner preview.
- **Incremental**: US3 and US4 (issuer breadth), then US5 (history), US6 (revocation; required before enabling outside dogfood, since stateless tokens otherwise survive incidents), US7 last.
- **PRs**: Backend PR (all non-FE tasks), then frontend PR (tasks marked `(FE)`). The feature stays off by default (toggle plus `[workload_identity] enabled`).
