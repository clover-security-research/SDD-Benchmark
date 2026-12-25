---

description: "Task list for Workload Identity for Service Accounts (Keyless CI)"
---

# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan (research.md D12) and AGENTS.md require tests for new functionality: table-driven Go tests, `testing/synctest` for time logic (no sleeps), `TestIntegration*` for DB-backed stores, and Jest + React Testing Library for the frontend.

**Organization**: Tasks are grouped by user story. Backend and frontend land as separate PRs (plan D13): Phases 1–8 are the backend PR, Phase 9 is the frontend PR.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US6)
- Field constraints are defined in `data-model.md`; tasks cite `data-model.md` `Entity.field` instead of restating them.

## Path Conventions

Monorepo. Backend: `pkg/services/workloadidentity/` (new), `pkg/services/authn/`, `pkg/api/`, `pkg/setting/`. Frontend: `public/app/features/serviceaccounts/workloadidentity/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and package skeleton

- [ ] T001 Add the `workloadIdentity` experimental feature toggle in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` to update the generated files (research.md D11)
- [ ] T002 [P] Create `pkg/setting/setting_workload_identity.go` loading every `[workload_identity]` key from `contracts/configuration.md` (durations, limits, `allowed_issuer_hosts`, `allowed_issuer_networks`), wire it into `pkg/setting/setting.go`, and add the section to `conf/defaults.ini` and `conf/sample.ini` (`enabled = false`)
- [ ] T003 [P] Create the package skeleton `pkg/services/workloadidentity/` with `workloadidentity.go` (Service interface, error values, `glwi_` prefix constant, issuer kind enum per `data-model.md` `TrustPolicy.issuer_kind`)
- [ ] T004 [P] Add a unit test for settings parsing and defaults in `pkg/setting/setting_workload_identity_test.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, RBAC, token minting/verification, revocation, metrics and the issuer key fetcher. All user stories depend on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Add migrations creating tables `workload_identity_policy` and `workload_identity_exchange` with the indexes and unique keys described in `data-model.md` (`TrustPolicy.uid`, `TrustPolicy.name`, `TrustPolicy.issuer`, `TrustPolicy.revision`, `ExchangeRecord.created`) in `pkg/services/sqlstore/migrations/workloadidentity_mig.go`, and register them in `pkg/services/sqlstore/migrations/migrations.go`
- [ ] T006 Define models and commands/queries in `pkg/services/workloadidentity/models.go`: `TrustPolicy` (all fields per `data-model.md` TrustPolicy), `ExchangeRecord` (per `data-model.md` ExchangeRecord), condition type with operators from `data-model.md` `TrustPolicy.conditions`
- [ ] T007 Implement the sqlstore-backed policy store in `pkg/services/workloadidentity/store/policy.go`: create/get/list/update/delete, lookup of enabled policies by `data-model.md` `TrustPolicy.issuer`, per-service-account count, `revision` increment on every change (`TrustPolicy.revision`), `created_by`/`updated_by` recording (FR-030)
- [ ] T008 Implement the history store in `pkg/services/workloadidentity/store/exchange.go`: insert, paginated list per service account, prune to newest N per service account (FR-022/FR-023)
- [ ] T009 [P] Integration tests (`TestIntegration*`) for both stores, including policy limit, uniqueness, revision bumps and pruning, in `pkg/services/workloadidentity/store/store_test.go`
- [ ] T010 [P] Implement the SSRF-safe HTTP client in `pkg/services/workloadidentity/issuer/ssrf.go`: `net.Dialer.Control` rejection of loopback, link-local, private, unspecified and multicast addresses after DNS resolution; operator allowlist bypass; max 3 redirects on the issuer host; 5 s timeout and 1 MiB body limits from settings (FR-012, research D4)
- [ ] T011 [P] SSRF unit tests (loopback, 169.254.169.254, private ranges, DNS-rebinding fake resolver, allowlisted host/CIDR, cross-host redirect) in `pkg/services/workloadidentity/issuer/ssrf_test.go`
- [ ] T012 Implement discovery + JWKS cache in `pkg/services/workloadidentity/issuer/cache.go`: per-issuer TTL, at most one refresh per issuer per `key_refresh_min_interval`, singleflight coalescing, refresh only for issuers with an enabled policy, `jwks_uri` host must match the issuer unless allowlisted, pasted key sets used without any fetch (FR-013, research D5). Depends on T010
- [ ] T013 [P] `synctest`-based tests for TTL, refresh limiting, unknown-issuer no-fetch and singleflight in `pkg/services/workloadidentity/issuer/cache_test.go`
- [ ] T014 [P] Implement `glwi_` token minting and verification with `pkg/services/signingkeys` in `pkg/services/workloadidentity/token/token.go`: claims per `data-model.md` "WorkloadToken claims", only whitelisted attribution claims copied (research D1)
- [ ] T015 Implement the revocation cache in `pkg/services/workloadidentity/token/revocation.go`: in-memory `saID`/`policyID` revision and disabled state plus org/instance flags, 15 s batched refresh from the DB with full snapshot on start, immediate local writes on disable/delete (FR-019, research D2). Depends on T007
- [ ] T016 [P] `synctest` tests for token verify (expiry, leeway, tampering) and revocation lag within 60 s in `pkg/services/workloadidentity/token/token_test.go` and `revocation_test.go`
- [ ] T017 [P] Define metrics in `pkg/services/workloadidentity/metrics.go` exactly as research D10 (four metrics, enum-only labels, registered through the injected `prometheus.Registerer`), following `contribute/backend/instrumentation.md` (FR-028)
- [ ] T018 [P] Add RBAC actions `serviceaccounts.trustpolicies:read` and `:write` scoped to `serviceaccounts:id:*` in `pkg/services/serviceaccounts/models.go`, and default grants (read with the SA view role, write with SA admin and org admin) in `pkg/services/accesscontrol/ossaccesscontrol/` (FR-026, research D8)
- [ ] T019 [P] Add the `ClientWorkloadIdentity` constant in `pkg/services/authn/authn.go`
- [ ] T020 Implement the per-org on/off switch (key `workload_identity.enabled`, default enabled) using the org preferences/settings store in `pkg/services/workloadidentity/orgsetting.go`, feeding the revocation cache (FR-027, research D9). Depends on T015
- [ ] T021 Implement the service shell in `pkg/services/workloadidentity/service.go` (constructor, dependency wiring, enabled gate requiring toggle + setting + org switch) and register it in `pkg/server/wire.go`; run `make gen-go`. Depends on T007, T008, T012, T014, T015, T017, T020

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Keyless GitHub Actions pipeline with per-branch roles (Priority: P1) 🎯 MVP

**Goal**: A service account manager defines a GitHub policy with role mapping; a job exchanges its OIDC token for a short-lived `glwi_` token that works on SA-accepting routes with the mapped, capped role, in its own org only.

**Independent Test**: With one service account and one GitHub policy, a valid GitHub-style token yields a `glwi_` token with the expected role that authenticates as the service account; a mismatched org header is rejected.

### Tests for User Story 1

- [ ] T022 [P] [US1] Table-driven evaluation tests (issuer/audience match, `equals`/`glob`/`in`, specificity, ties by `updated`, cross-SA ambiguity, named SA) in `pkg/services/workloadidentity/evaluate_test.go`
- [ ] T023 [P] [US1] Role mapping tests (main→Admin/else Viewer, cap to SA role, empty result falls back to SA role, unknown value is an error, invalid expression rejected) in `pkg/services/workloadidentity/rolemap_test.go`
- [ ] T024 [P] [US1] Policy validation and CRUD service tests (public-issuer condition rule, 20-policy cap, duplicate name, non-org-admin manager succeeds) in `pkg/services/workloadidentity/service_test.go`
- [ ] T025 [P] [US1] Exchange endpoint tests (success body, lifetime capping, `invalid_request`, 404 when off, 429) in `pkg/services/workloadidentity/api/exchange_test.go`
- [ ] T026 [P] [US1] authn client tests (valid token, org-header mismatch rejected, expired, revoked, no DB access, attribution claims in log context) in `pkg/services/authn/clients/workload_identity_test.go`

### Implementation for User Story 1

- [ ] T027 [US1] Implement matching in `pkg/services/workloadidentity/evaluate.go`: parse unverified only for `iss`/`aud`, issuer index lookup, signature/`exp`/`nbf` verification with 60 s leeway, conditions per `data-model.md` `TrustPolicy.conditions` using the repo's glob library (no regexp), specificity, ambiguity across service accounts (FR-004/005/009/011, research D3)
- [ ] T028 [US1] Implement role mapping in `pkg/services/workloadidentity/rolemap.go`, reusing the JWT role-attribute-path evaluation from `pkg/services/auth/jwt`, validating per `data-model.md` `TrustPolicy.role_mapping` and capping to the SA's role (FR-006/017, research D6)
- [ ] T029 [US1] Implement policy create/update/delete/get/list in `pkg/services/workloadidentity/service.go`, enforcing validation per `data-model.md` TrustPolicy "Validation" and field constraints on `TrustPolicy.name`, `TrustPolicy.issuer_kind`, `TrustPolicy.issuer`, `TrustPolicy.audience` (default: instance root URL), `TrustPolicy.max_lifetime_seconds`, `TrustPolicy.key_set`, `TrustPolicy.service_account_id`; bump `TrustPolicy.revision` and update the revocation cache on disable/delete (FR-001/002/004/007/010/030)
- [ ] T030 [US1] Implement the exchange orchestration in `pkg/services/workloadidentity/service.go`: gate, evaluate, role-map, cap lifetime, mint token, return the contract response (FR-007/014). Depends on T027, T028
- [ ] T031 [US1] Implement the exchange HTTP handler in `pkg/services/workloadidentity/api/exchange.go` per `contracts/token-exchange.md`: 16 KiB body cap, form parsing, RFC 8693 parameter validation, error mapping; register `POST /api/workload-identity/token` unauthenticated in `pkg/api/api.go` (FR-008/015)
- [ ] T032 [US1] Implement the policy management handlers (list/create/get/update/delete) in `pkg/services/workloadidentity/api/policies.go` per `contracts/management-api.md` (400/403/409 mapping, JSON shape) and register routes with `serviceaccounts.trustpolicies:*` authorization in `pkg/api/api.go`
- [ ] T033 [US1] Implement the authn client in `pkg/services/authn/clients/workload_identity.go`: accept `glwi_` bearer tokens, verify locally, check the revocation cache, reject mismatched `X-Grafana-Org-Id`, return an identity as the SA with the token's role in its org, and add attribution claims to request log context; register it in `pkg/services/authn/authnimpl/registration.go` so every SA-token-accepting route accepts it, without listing it in the SA Tokens tab (FR-018/020/028)
- [ ] T034 [US1] Add structured per-exchange logging and metrics emission to the exchange path in `pkg/services/workloadidentity/service.go` (FR-028). Depends on T030

**Checkpoint**: User Story 1 is fully functional and testable independently (MVP)

---

## Phase 4: User Story 2 - Pipeline author diagnoses a failed exchange from the log (Priority: P1)

**Goal**: Failed exchanges return actionable `invalid_grant` messages that never leak other tenants' configuration.

**Independent Test**: A token failing one condition of a known policy, naming that SA, returns policy, SA, org, claim, expected and actual values; an unverifiable token returns only the signature/expiry message.

### Tests for User Story 2

- [ ] T035 [P] [US2] FR-021 disclosure matrix tests (unverified token; named SA; unnamed with partial match; unnamed with no match; policy with no conditions) in `pkg/services/workloadidentity/diagnostics_test.go`
- [ ] T036 [P] [US2] Endpoint tests for the exact `error_description` format in `contracts/token-exchange.md` in `pkg/services/workloadidentity/api/exchange_test.go`

### Implementation for User Story 2

- [ ] T037 [US2] Implement diagnostics builder in `pkg/services/workloadidentity/diagnostics.go`: per-condition expected/actual reporting, org ID and name, disclosure rules of FR-021, generic `signature or expiry check failed` for unverifiable tokens
- [ ] T038 [US2] Integrate diagnostics into the exchange failure path and handler (`service.go`, `api/exchange.go`) returning `400 invalid_grant` per FR-015; ambiguous matches ask the caller to name a service account (FR-009)
- [ ] T039 [US2] Implement exchange rate limiting in `pkg/services/workloadidentity/ratelimit.go`: global per-IP limiter before verification and per-(issuer, `sub`) limiter after (default 600/min), returning `429 rate_limited` (FR-016, research D7); `synctest` tests in `ratelimit_test.go`

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Kubernetes workloads on private clusters (Priority: P2)

**Goal**: Kubernetes policies work with a reachable allowlisted issuer (with Check issuer) or a pasted key set.

**Independent Test**: A Kubernetes policy against a test issuer passes Check issuer and a matching `sub` exchanges; with a pasted key set and no reachable issuer the exchange still succeeds with no outbound fetch.

### Tests for User Story 3

- [ ] T040 [P] [US3] Tests for Check issuer (success summary, unreachable, SSRF-blocked, sanitized ≤200-char excerpt) in `pkg/services/workloadidentity/api/checkissuer_test.go`
- [ ] T041 [P] [US3] Tests for pasted key set exchange (no outbound fetch) and key rotation (unknown `kid` refreshes once, rate-limited) in `pkg/services/workloadidentity/issuer/rotation_test.go`

### Implementation for User Story 3

- [ ] T042 [US3] Parse and validate pasted JWKS at save time for `data-model.md` `TrustPolicy.key_set` (Kubernetes only) in `pkg/services/workloadidentity/service.go`, and make the evaluator use it instead of fetching (research D5)
- [ ] T043 [US3] Implement Check issuer in `pkg/services/workloadidentity/service.go` and handler `POST /api/serviceaccounts/:id/trustpolicies/check-issuer` in `pkg/services/workloadidentity/api/policies.go`, using the SSRF-safe client and returning discovery metadata plus a JWKS summary or a bounded sanitized failure (FR-012/025); register the route in `pkg/api/api.go`
- [ ] T044 [US3] Record issuer fetch failures in `grafana_workload_identity_issuer_fetch_errors_total` from `pkg/services/workloadidentity/issuer/cache.go`

**Checkpoint**: Kubernetes policies work independently

---

## Phase 6: User Story 4 - Self-managed GitLab and generic OIDC issuers (Priority: P2)

**Goal**: Condition-free policies are allowed for self-managed/generic issuers and refused for shared public issuers.

**Independent Test**: A condition-free self-managed GitLab policy exchanges successfully; a condition-free GitHub or GitLab.com policy is rejected at save.

### Tests for User Story 4

- [ ] T045 [P] [US4] Tests for save-time rule per issuer kind (`github`, `gitlab_com` rejected without repository/project condition; `gitlab_self`, `generic`, `kubernetes` accepted) in `pkg/services/workloadidentity/service_test.go`
- [ ] T046 [P] [US4] Exchange test for a condition-free self-managed GitLab policy in `pkg/services/workloadidentity/api/exchange_test.go`

### Implementation for User Story 4

- [ ] T047 [US4] Implement the per-kind repository/project claim requirement for `data-model.md` `TrustPolicy.issuer_kind` and `TrustPolicy.conditions` in the policy validation of `pkg/services/workloadidentity/service.go` (FR-010), and verify the exchange path accepts empty condition lists (FR-005)

**Checkpoint**: Stories 1–4 work independently

---

## Phase 7: User Story 5 - Review history and test policies (Priority: P3)

**Goal**: Managers see recent exchanges and can run Check policy without issuing a token.

**Independent Test**: Successful and failed exchanges appear with required fields; read-only users do not see `presented_token`; Check policy reports per-condition results and role.

### Tests for User Story 5

- [ ] T048 [P] [US5] History tests: only verified, identifiable failures stored; flood of invalid tokens adds no rows; newest 500 kept after pruning; read-only users get no `presented_token` in `pkg/services/workloadidentity/history_test.go`
- [ ] T049 [P] [US5] Check policy tests (per-condition results, resulting role, no token issued, no history row) in `pkg/services/workloadidentity/api/checkpolicy_test.go`

### Implementation for User Story 5

- [ ] T050 [US5] Write history records from the exchange path in `pkg/services/workloadidentity/service.go`: `data-model.md` `ExchangeRecord.outcome`, `ExchangeRecord.reason` (sanitized), `ExchangeRecord.presented_token` (signature segment stripped), claims, jti/role/expiry for successes; only for verified tokens with an identifiable SA/policy (FR-022/023)
- [ ] T051 [US5] Implement the background pruning service in `pkg/services/workloadidentity/store/prune.go` (10-minute interval from settings, serverlock for HA, configurable limit), register it as a background service in `pkg/server/wire.go`
- [ ] T052 [US5] Implement `GET /api/serviceaccounts/:id/trustpolicies/exchanges` with pagination, omitting `ExchangeRecord.presented_token` unless the caller holds the write permission (FR-022), in `pkg/services/workloadidentity/api/exchanges.go`; register in `pkg/api/api.go`
- [ ] T053 [US5] Implement Check policy (`POST /api/serviceaccounts/:id/trustpolicies/:uid/check`): verify the presented token, return per-condition outcome and resulting role without minting or recording, in `pkg/services/workloadidentity/service.go` and `api/policies.go`; register in `pkg/api/api.go`

**Checkpoint**: Stories 1–5 work independently

---

## Phase 8: User Story 6 - Operators and admins control the feature (Priority: P3)

**Goal**: Feature gating at instance and org level, revocation on disable, observability and Enterprise audit hooks.

**Independent Test**: With the feature off at the instance or org level, exchanges are refused and tokens are revoked within 60 s; metrics and logs are produced.

### Tests for User Story 6

- [ ] T054 [P] [US6] Gating tests (toggle off, setting off, org off → exchange refused, outstanding tokens rejected within 60 s via `synctest`; disabling/deleting an SA or policy likewise) in `pkg/services/workloadidentity/gating_test.go`
- [ ] T055 [P] [US6] Org switch API tests (org admin only) in `pkg/services/workloadidentity/api/settings_test.go`
- [ ] T056 [P] [US6] Metrics tests (labels are enums only; counters move on success/failure/fetch error) in `pkg/services/workloadidentity/metrics_test.go`

### Implementation for User Story 6

- [ ] T057 [US6] Implement `GET/PUT /api/serviceaccounts/workload-identity/settings` (org admin) in `pkg/services/workloadidentity/api/settings.go` and register in `pkg/api/api.go` (FR-027)
- [ ] T058 [US6] Hook service-account disable/delete in `pkg/services/serviceaccounts/` to bump revocation state in the workload identity service (FR-019)
- [ ] T059 [US6] Add audit hooks for successful exchanges and policy changes (Enterprise audit interface with OSS no-op) in `pkg/services/workloadidentity/audit.go` (FR-028/030)
- [ ] T060 [US6] Verify existing service-account tokens, JWT login and OAuth login are unaffected (FR-029): add regression tests in `pkg/services/authn/clients/workload_identity_test.go` ensuring non-`glwi_` tokens are ignored by the new client

**Checkpoint**: Backend complete

---

## Phase 9: Frontend (separate PR) — policy editor and Exchanges tab

**Purpose**: UI for US1, US3, US4 and US5 on the service account page, behind the `workloadIdentity` toggle. Starts after the backend contracts are stable.

- [ ] T061 [P] [US1] Add RTK Query endpoints and types for policies, check-issuer, check-policy, exchanges and org settings in `public/app/features/serviceaccounts/workloadidentity/api.ts` (shapes per `contracts/management-api.md`)
- [ ] T062 [P] [US1] Implement issuer presets (GitHub Actions, GitLab.com, GitLab self-managed, Kubernetes, Generic OIDC) with suggested conditions in `public/app/features/serviceaccounts/workloadidentity/presets.ts` (FR-003)
- [ ] T063 [US1] Implement the policy list and editor (preset picker, conditions, role mapping, lifetime, enable toggle, live condition preview, client-side validation mirroring FR-010) in `public/app/features/serviceaccounts/workloadidentity/PolicyEditor.tsx` and `PolicyList.tsx` (FR-024)
- [ ] T064 [US3] Add **Check issuer** and the pasted key set field for Kubernetes to the editor in `public/app/features/serviceaccounts/workloadidentity/PolicyEditor.tsx`
- [ ] T065 [US5] Add **Check policy** (token input, per-condition results and resulting role) in `public/app/features/serviceaccounts/workloadidentity/CheckPolicy.tsx`
- [ ] T066 [US5] Implement the **Exchanges** tab (outcome, reason, claims, token ID, role, expiry; `presented_token` only when returned) in `public/app/features/serviceaccounts/workloadidentity/ExchangesTab.tsx`
- [ ] T067 [US6] Add the org-level off switch to the service account settings UI in `public/app/features/serviceaccounts/workloadidentity/OrgSwitch.tsx`
- [ ] T068 [US1] Mount the section and Exchanges tab on the service account page, gated by the toggle and `serviceaccounts.trustpolicies:*` permissions, in `public/app/features/serviceaccounts/ServiceAccountPage.tsx`
- [ ] T069 [P] [US1] RTL tests for the editor, presets, validation and permission gating in `public/app/features/serviceaccounts/workloadidentity/PolicyEditor.test.tsx` (use the `frontend-testing-strategy` skill)
- [ ] T070 [P] [US5] RTL tests for Check policy and the Exchanges tab in `public/app/features/serviceaccounts/workloadidentity/ExchangesTab.test.tsx`
- [ ] T071 Run `make i18n-extract` to update `public/locales/en-US/grafana.json`, then `pnpm typecheck` and `pnpm lint`

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T072 [P] Run `make lint-go`, `make gen-go` check and `make swagger-gen` for the new routes; fix findings
- [ ] T073 [P] Add a burst test or benchmark for workload-token authentication (2,000 req/s, zero DB reads) in `pkg/services/authn/clients/workload_identity_bench_test.go` (SC-004)
- [ ] T074 [P] Security review pass over SSRF, disclosure and replay-safety paths (SC-005, SC-007) using the matrices in research D12
- [ ] T075 [P] Documentation for the feature and configuration in `docs/sources/` (separate follow-up per plan D13; follow `docs/AGENTS.md`)
- [ ] T076 Run the `quickstart.md` validation end to end (backend tests, manual exchange, SSRF check, frontend tests)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Phase 1; blocks all stories
- **US1 (Phase 3)** → starts after Phase 2; MVP
- **US2 (Phase 4)**: after Phase 2; modifies the exchange path from US1 (T030/T031), so start after US1's exchange tasks
- **US3 (Phase 5)**, **US4 (Phase 6)**: after US1 policy service (T029); independent of each other
- **US5 (Phase 7)**: after US1 (exchange path); T052/T053 independent of US3/US4
- **US6 (Phase 8)**: after Phase 2; T058 and T059 touch US1 paths
- **Frontend (Phase 9)**: after backend contracts are stable
- **Polish (Phase 10)**: after desired stories

### Within Each Story

Tests first (they should fail), then models/evaluation, then service, then handlers, then integration.

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T009, T010/T011, T013, T014/T016, T017, T018, T019 touch different files
- Each story's test tasks are [P]
- US3 and US4 can proceed in parallel after US1; frontend T061/T062 in parallel

## Parallel Example: User Story 1

```bash
Task: "Evaluation tests in pkg/services/workloadidentity/evaluate_test.go"
Task: "Role mapping tests in pkg/services/workloadidentity/rolemap_test.go"
Task: "authn client tests in pkg/services/authn/clients/workload_identity_test.go"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 User Story 1
3. **Stop and validate** with the quickstart manual exchange (steps 1–3, 5)

### Incremental Delivery

1. Foundation → US1 (MVP) → US2 (diagnostics, rate limiting; needed before any design-partner preview)
2. US3 and US4 (issuer breadth)
3. US5 and US6 (history, controls)
4. Backend PR ready, then the frontend PR (Phase 9), then docs

## Notes

- [P] tasks touch different files with no incomplete dependencies
- Several tasks edit `service.go` and `pkg/api/api.go`; those are sequential, not [P]
- Use `testing/synctest` rather than sleeps; classify DB tests as `TestIntegration*`
- Do not push without human approval (AGENTS.md)
