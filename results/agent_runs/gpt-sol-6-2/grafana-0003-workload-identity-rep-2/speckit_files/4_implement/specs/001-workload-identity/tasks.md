---
description: "Implementation tasks for Workload Identity for Service Accounts"
---

# Tasks — Workload Identity for Service Accounts

**Inputs** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/workload-identity.md), and [quickstart](quickstart.md).

Tasks use sequential IDs and story labels. [P] identifies work that can run concurrently with the tasks named in the parallel examples.

## Phase 1 — Setup

- [X] T001 Add the default-off operator configuration and validated lifetime, cache, quota, retention and destination settings in `conf/defaults.ini` and `pkg/setting/setting_workload_identity.go`, using the interface contract.
- [X] T002 [P] Register the default-off `workloadIdentity` toggle in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`.

## Phase 2 — Foundational

- [X] T003 Define domain types and storage interfaces in `pkg/services/serviceaccounts/workloadidentity/models.go` and implement the policy and condition save validators in `pkg/services/serviceaccounts/workloadidentity/validation.go`. Implement the canonical definitions in `data-model.md` for `Trust policy.UID`, `Trust policy.org ID`, `Trust policy.account ID`, `Trust policy.name`, `Trust policy.enabled flag`, `Trust policy.issuer kind`, `Trust policy.exact issuer URL`, `Trust policy.audience`, `Trust policy.ordered conditions`, `Trust policy.optional role expression`, `Trust policy.max lifetime seconds`, `Trust policy.key source`, `Trust policy.optional public JWKS`, `Trust policy.optional diagnostic subject`, `Trust policy.created and updated timestamps`, `Trust policy.revision`, `Claim condition.Claim name`, `Claim condition.operator` and `Claim condition.expected string or nonempty string list`.
- [X] T004 [P] Register portable migrations in `pkg/services/sqlstore/migrations/workload_identity_mig.go` and `pkg/services/sqlstore/migrations/migrations.go` for policies, org settings, history, shared rate counters and issuer refresh leases. Add candidate, UID uniqueness and stable history paging indexes per `data-model.md`.
- [X] T005 Implement policy CRUD, issuer candidate lookup, atomic quota enforcement, org settings and issuance finalization in `pkg/services/serviceaccounts/database/workload_identity_store.go`. Serialize finalization with policy mutation, org settings changes and account lifecycle operations in `pkg/services/serviceaccounts/database/store.go`. Apply the definitions in `data-model.md` for `Service account.internal ID`, `Service account.UID`, `Service account.org ID`, `Service account.role`, `Service account.grants`, `Service account.disabled state`, `Org settings.Org ID` and `Org settings.workload exchange enabled override`. Preserve history on policy delete and remove it on account delete.
- [X] T006 Implement scoped policy routes and consistent toggle, instance and org eligibility handling in `pkg/services/serviceaccounts/api/workload_identity_policies.go` and `pkg/services/serviceaccounts/api/api.go`. Return authorized actions to readers, limit mutations to account Admins and org admins, scope all identifiers, and use the contract status codes including quota conflict.

## Phase 3 — US1 Run CI without Grafana secrets (P1)

**Goal** Exchange GitHub OIDC identities for short-lived credentials with distinct PR and main roles and explicit org isolation.

**Independent test** Run GitHub Actions Terraform from a PR and main against an Admin service account without a stored Grafana token. Verify a default one-hour Viewer credential cannot write even with direct account grants, main gets the mapped Admin role within current authority, and a separate exchange is needed for a second org.

### Tests

- [X] T007 [P] [US1] Add exchange contract tests for sessionless form parsing, token types, UID targeting, lifetime bounds, deterministic selection, response fields and cache headers in `pkg/services/serviceaccounts/api/workload_identity_exchange_test.go`.
- [X] T008 [P] [US1] Add Bearer tests for strict expiry, org selection including malformed and duplicate headers, role and scope intersection, cache isolation, downstream authorization, and cold/warm SQL read parity in `pkg/services/authn/authnimpl/workload_identity_test.go`.
- [X] T009 [P] [US1] Add React tests for reader and manager actions, GitHub presets, root URL audience and preview in `public/app/features/serviceaccounts/WorkloadIdentityPolicies.test.tsx`.

### Implementation

- [X] T010 [P] [US1] Implement managed OIDC discovery with approved HTTPS discovery, keys, redirects and dialed addresses in `pkg/services/serviceaccounts/workloadidentity/discovery.go`. Bound requests, redirects, bodies and cache size. Implement cache and refresh coordination using `pkg/services/serviceaccounts/database/workload_identity_refresh.go` and the definitions in `data-model.md` for `Issuer key cache.Exact issuer`, `Issuer key cache.discovery metadata`, `Issuer key cache.key set`, `Issuer key cache.fetch time`, `Issuer key cache.expiry` and `Issuer key cache.refresh coordination state`.
- [X] T011 [P] [US1] Implement shared atomic exchange rate accounting in `pkg/services/serviceaccounts/database/workload_identity_rate.go`, following `data-model.md` for `Rate counter.Verified issuer and subject digest`, `Rate counter.window` and `Rate counter.count`. Share quota across accounts and replicas and expire old counters.
- [X] T012 [P] [US1] Implement exact issuer and audience matching, claim operators, policy ranking and JWT-compatible role mapping in `pkg/services/serviceaccounts/workloadidentity/evaluate.go`. Rank by condition count, latest update and ascending UID. Fail invalid, unsupported or over-ceiling results for the winning policy without retrying lower-ranked policies.
- [X] T013 [US1] Build the verifier in `pkg/services/serviceaccounts/workloadidentity/verify.go` after T010. Resolve stored candidates before network access, verify signatures and distinguish time failures. Apply `data-model.md` to `Verified workload.Exact issuer`, `Verified workload.nonempty subject`, `Verified workload.audience`, `Verified workload.expiry`, `Verified workload.optional not-before` and `Verified workload.claims used by policy`.
- [X] T014 [P] [US1] Implement signing and validation in `pkg/services/serviceaccounts/workloadidentity/credential.go` and signing key reuse and expiry-safe rotation in `pkg/services/signingkeys/workload_identity.go`. Apply the definitions in `data-model.md` for `Workload credential.Signed version and purpose`, `Workload credential.installation identifier`, `Workload credential.key ID`, `Workload credential.unique issuance ID`, `Workload credential.org ID`, `Workload credential.account identity`, `Workload credential.policy UID`, `Workload credential.effective role`, `Workload credential.issued-at and expiry` and `Workload credential.bounded attribution`.
- [X] T015 [US1] Compose eligibility, verification, rate accounting, ranking and transactional issuance in `pkg/services/serviceaccounts/workloadidentity/exchange.go` after T011–T014. Reject ambiguous account targeting and clamp positive requested lifetimes. Expose the form contract with cheap ingress and body limits, sanitized failures, correlation IDs, rate retry headers and no-store responses in `pkg/services/serviceaccounts/api/workload_identity_exchange.go` and `pkg/services/serviceaccounts/api/api.go`.
- [X] T016 [US1] Register workload Bearer handling in `pkg/services/authn/clients/workload_identity.go` and `pkg/services/authn/authnimpl/registration.go` after T014. Reuse the usual account lookup and reject conflicting org selections before hydration. Carry the issuance identity and attribution on the normal authn path.
- [X] T017 [US1] Apply issued role and live authority intersection after hydration in `pkg/services/authn/authnimpl/sync/user_sync.go`, `pkg/services/authn/authnimpl/sync/rbac_sync.go` and `pkg/services/authn/identity.go` after T016. Constrain role checks, action and scope permissions, account-specific grants and downstream claims. Use role-safe caching and fold any required catalog into existing reads to preserve the standard SQL budget.
- [X] T018 [P] [US1] Add policy management, GitHub presets, condition preview and editable root URL audience in `public/app/features/serviceaccounts/components/WorkloadIdentityPolicies.tsx`, `public/app/features/serviceaccounts/state/workloadIdentityApi.ts` and `public/app/features/serviceaccounts/ServiceAccountPage.tsx`. Use server-provided actions and keep existing credentials under Tokens.
- [X] T019 [US1] Wire the service, API and authn providers in `pkg/server/wire_core.go` and regenerate `pkg/server/wire_gen.go` with `make gen-go` after T015–T017. Run the US1 API, authn and UI suites and the GitHub and two-org checks in `specs/001-workload-identity/quickstart.md`.

## Phase 4 — US2 Trust private workload issuers (P1)

**Goal** Exchange identities from private Kubernetes and self-managed GitLab, including disconnected Kubernetes with pasted keys.

**Independent test** Check an approved private Kubernetes issuer and exchange a projected token, repeat with pasted public keys and no discovery, and exchange a valid self-managed GitLab token under a policy with empty conditions.

### Tests

- [X] T020 [P] [US2] Add verifier tests for approved and denied destinations, discovery metadata issuer mismatch, redirected and dialed addresses, cache timing, coordinated unknown-key refresh and Kubernetes-only public JWKS in `pkg/services/serviceaccounts/workloadidentity/verify_test.go`. Use controlled time and Go synctest for time-dependent concurrency.
- [X] T021 [P] [US2] Add Check issuer contract tests for scoped authorization, draft input, discovery or pasted key status and sanitized errors in `pkg/services/serviceaccounts/api/workload_identity_issuer_test.go`.

### Implementation

- [X] T022 [P] [US2] Implement policy-revision-scoped pasted keys in `pkg/services/serviceaccounts/workloadidentity/pasted_keys.go` and attach the source in `pkg/services/serviceaccounts/workloadidentity/verify.go`. Keep discovery available for operator-approved private HTTPS issuers. Require a policy update to rotate pasted keys.
- [X] T023 [P] [US2] Add GitLab.com, self-managed GitLab, Kubernetes and generic OIDC presets and issuer-specific field suggestions in `public/app/features/serviceaccounts/components/workloadIdentityPresets.ts`, then connect them to the editor after T018.
- [X] T024 [US2] Implement scoped Check issuer in `pkg/services/serviceaccounts/api/workload_identity_issuer.go` and shared status reporting in `pkg/services/serviceaccounts/workloadidentity/check_issuer.go` after T022. Reuse verifier rules, return usable-key status without private response details, and register the route in `pkg/services/serviceaccounts/api/api.go`. Connect the check in `public/app/features/serviceaccounts/components/WorkloadIdentityPolicies.tsx` after T023.
- [X] T025 [US2] Run the issuer matrix in `specs/001-workload-identity/quickstart.md`, covering private Kubernetes with and without discovery, self-managed GitLab with empty conditions, GitLab.com and generic OIDC, destination denial and rotated keys.

## Phase 5 — US3 Diagnose and stop exchanges (P2)

**Goal** Give bound workloads safe claim diagnostics and authorized managers preview, history and disable controls.

**Independent test** Mismatch a secondary claim with a verified bound token, confirm claim-level output and scoped history, preview the same failure without issuance, and disable the policy before retrying on another replica.

### Tests

- [X] T026 [P] [US3] Add management contract tests for history paging, reader and manager permissions, sample verification, indeterminate replay, diagnostic disclosure and disable behavior in `pkg/services/serviceaccounts/api/workload_identity_diagnostics_test.go`.
- [X] T027 [P] [US3] Add SQL integration coverage for policy quota, rate accounting, concurrent issuance versus edits and disable, cursor ordering, retention and deletion in `pkg/services/serviceaccounts/database/workload_identity_integration_test.go`. Run it against SQLite, PostgreSQL and MySQL.
- [X] T028 [P] [US3] Add UI tests for authorized history, replay, sample checks and org controls in `public/app/features/serviceaccounts/WorkloadIdentityExchanges.test.tsx`.

### Implementation

- [X] T029 [P] [US3] Implement independently verified issuer, audience and exact subject binding with unique account attribution in `pkg/services/serviceaccounts/workloadidentity/diagnostics.go`. Allow only approved expected and actual values in detailed failures. Keep unknown and ambiguous cases generic and signature/time failures free of account details.
- [X] T030 [P] [US3] Implement transactional history insertion, scoped cursor queries and periodic pruning in `pkg/services/serviceaccounts/database/workload_identity_history.go` and `pkg/services/serviceaccounts/workloadidentity/retention.go`. Implement the canonical definitions in `data-model.md` for `Exchange history.Correlation ID`, `Exchange history.org and account IDs`, `Exchange history.stable policy UID and name snapshot`, `Exchange history.time`, `Exchange history.outcome and reason codes`, `Exchange history.approved claims` and `Exchange history.optional issuance ID, role and expiry`.
- [X] T031 [US3] Integrate diagnostic disclosure, sanitized operational events and attributable history in `pkg/services/serviceaccounts/workloadidentity/exchange.go` and `pkg/services/serviceaccounts/api/workload_identity_exchange.go` after T029 and T030. Record successful issuance metadata in the finalization transaction.
- [X] T032 [US3] Implement scoped history listing, Check policy and org settings APIs in `pkg/services/serviceaccounts/api/workload_identity_diagnostics.go` and `pkg/services/serviceaccounts/api/workload_identity_org_settings.go` after T030. Verify fresh samples through the exchange verifier, and replay only scoped sanitized history through condition and role evaluation with unavailable results marked indeterminate. Register the routes in `pkg/services/serviceaccounts/api/api.go`, enforce the existing org settings authorization and issue no credential from the check path.
- [X] T033 [US3] Add Exchanges, Check policy and policy and org disable controls in `public/app/features/serviceaccounts/components/WorkloadIdentityExchanges.tsx`, `public/app/features/serviceaccounts/components/WorkloadIdentityPolicies.tsx`, `public/app/features/serviceaccounts/state/workloadIdentityApi.ts` and `public/app/features/serviceaccounts/ServiceAccountsListPage.tsx` after T024 and T032.
- [X] T034 [US3] Register the retention lifecycle through `pkg/server/wire_core.go` and regenerate `pkg/server/wire_gen.go`. Run diagnostics, quota and lifecycle scenarios from `specs/001-workload-identity/quickstart.md`, covering another replica after policy disable or delete, account disable or delete, and org disable. Confirm outstanding credentials follow their expiry and live account authority.

## Phase 6 — Polish and cross-cutting work

- [X] T035 [P] Add bounded issuer-kind and outcome counters, exchange duration, issuer fetch failures and role issuance counts in `pkg/services/serviceaccounts/workloadidentity/metrics.go`. Wire the instruments into the exchange and discovery services and review registration and labels against `contribute/backend/instrumentation.md`.
- [ ] T036 [P] Add scoped exchange and policy-change audit hooks and redacted subsequent-request workload attribution in `pkg/services/serviceaccounts/workloadidentity/audit.go`, `pkg/services/serviceaccounts/api/workload_identity_policies.go` and `pkg/services/authn/clients/workload_identity.go`. Check Enterprise audit delivery in an Enterprise build, including success and policy mutations, and verify logs omit raw tokens.
- [ ] T037 [P] Coordinate Action and Terraform preview support with their maintainers and record client compatibility and release dependencies in `specs/001-workload-identity/quickstart.md`. Validate GitHub and GitLab CI, environment and file-based renewal for Terraform and grafanactl, and projected token rereads for Operator and Alloy. Track adoption and revocation measures from `specs/001-workload-identity/spec.md` in release reporting.
- [ ] T038 Run focused Go, React and Playwright acceptance, the SQL backend matrix, the comparative 2,000 requests/s benchmark, the cross-org matrix and setup and diagnosis usability exercises using `specs/001-workload-identity/quickstart.md`. Record outcomes against SC-001, SC-002, SC-003 and SC-005.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US3 → Polish
               US1 exchange core ────────↗
```

US2 extends US1 verification and editor components. US3 reuses the US1 exchange and US2 issuer checks and editor. Each story has its own acceptance checkpoint. Write the story tests first and confirm they fail on the missing behavior before implementing it. Keep backend and frontend reviews separate.

### Parallel examples

- Setup and foundation — T001 and T002 can run together. Then T003 and T004 can run together before T005.
- US1 — T007, T008 and T009 cover separate test surfaces. After those tests are written, T010, T011, T012, T014 and T018 can proceed concurrently.
- US2 — T020 and T021 can run together. T022 and the preset module in T023 can then proceed together before editor integration.
- US3 — T026, T027 and T028 can run together. T029 and T030 can proceed together before T031.
- Polish — T035, T036 and T037 can proceed concurrently before T038.

## Implementation strategy

Use US1 as the first MVP checkpoint because it exercises the exchange and downstream Bearer path. Verify the PR and main role split, two-org isolation and SQL read budget before extending issuer coverage. Deliver US2 next to complete P1 issuer coverage, then deliver US3 management and diagnostic controls. Run the final validation matrix and confirm external client readiness for public preview.
