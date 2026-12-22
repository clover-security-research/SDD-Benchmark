---
description: "Implementation tasks for Workload Identity for Service Accounts"
---

# Tasks for Workload Identity for Service Accounts

**Design inputs** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/workload-identity.md), and [quickstart](quickstart.md).

Paths are repository-relative. New file names are proposed where the plan specifies only a directory. Tasks marked [P] can run alongside the tasks identified in the parallel examples. Story phases include the automated and workflow validation specified by the design.

## Phase 1 — Setup

- [ ] T001 [P] Define and validate instance configuration using the operator contract in `pkg/setting/workload_identity.go`, load it in `pkg/setting/setting.go`, and declare defaults in `conf/defaults.ini`.
- [ ] T002 [P] Register the workloadIdentity rollout toggle in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` to update `pkg/services/featuremgmt/toggles_gen.go` and companion outputs.

## Phase 2 — Foundation

- [ ] T003 [P] Register SQL migrations in `pkg/services/sqlstore/migrations/migrations.go` and define storage and indexes in `pkg/services/sqlstore/migrations/workload_identity.go` for the policy, org setting, credential, exchange/check record and coordination entities in `data-model.md`. Keep credential rows independent of account and policy deletion.
- [ ] T004 [P] Define shared policy and condition types and validation in `pkg/services/serviceaccounts/workloadidentity/policy.go` using `data-model.md` definitions for `Service account.ID`, `Service account.UID`, `Service account.login`, `Service account.org ID`, `Service account.basic role`, `Service account.disabled status`, `Trust policy.UID`, `Trust policy.owner org/account IDs`, `Trust policy.name`, `Trust policy.issuer type`, `Trust policy.exact issuer URL`, `Trust policy.audience`, `Trust policy.optional public JWKS`, `Trust policy.ordered conditions`, `Trust policy.optional role expression`, `Trust policy.lifetime seconds`, `Trust policy.enabled`, `Trust policy.revision`, `Trust policy.created/updated timestamps`, `Condition.Claim name`, `Condition.operator` and `Condition.value` (the string or list operand). Provide preset metadata and defaults from the contract and validate role expression syntax.
- [ ] T005 Implement issuer/owner queries, policy cap and optimistic revision writes, and a shared issuance/eligibility serialization boundary in `pkg/services/serviceaccounts/database/workload_identity.go`. Include account disable/delete in `pkg/services/serviceaccounts/database/store.go` and org setting access per `data-model.md` for `Org setting.Org ID` and `Org setting.workload identity opt-out`. Serialize candidate-set changes, including newly inserted candidates.
- [ ] T006 Implement credential and history persistence in `pkg/services/serviceaccounts/database/workload_records.go` per `data-model.md` for `Workload credential.credential ID`, `Workload credential.secret digest`, `Workload credential.account ID/UID/login`, `Workload credential.org ID`, `Workload credential.policy UID`, `Workload credential.effective role`, `Workload credential.issued/expiry times`, `Workload credential.approved attribution`, `Exchange/check record.Record ID`, `Exchange/check record.owner org/account IDs`, `Exchange/check record.nullable policy UID/display snapshot`, `Exchange/check record.timestamp`, `Exchange/check record.kind`, `Exchange/check record.outcome`, `Exchange/check record.bounded reason code`, `Exchange/check record.safe summary`, `Exchange/check record.credential ID`, `Exchange/check record.role`, `Exchange/check record.expiry`, and `Exchange/check record.verification, condition and role results`. Support atomic success writes and capped history reads.
- [ ] T007 Implement shared atomic metering, discovery/key reuse and refresh leasing in `pkg/services/serviceaccounts/database/workload_coordination.go`, following `data-model.md` for `Coordination.rate counter/window`, `Coordination.verified issuer and subject digest`, `Coordination.issuer discovery/JWKS cache`, `Coordination.expiry`, and `Coordination.atomic unknown-key refresh lease`.

## Phase 3 — US1 · Run CI without a stored Grafana credential (P1, MVP)

**Independent test** Exchange fresh pull-request and main-branch identities against a fixture policy on one account. Verify Viewer can read but cannot deploy, Admin can deploy, and explicit org switching and cross-org namespaces fail. Exercise both existing auth transports and confirm static credential parity.

### Tests

- [ ] T008 [P] [US1] Cover form and response contract, no-cache headers, selector isolation, ranking, requested lifetimes and safe errors in `pkg/api/workload_identity_test.go`.
- [ ] T009 [P] [US1] Cover JWT verification and time leeway, audience forms, key rotation, redirect/destination denials, policy-local static keys, rate limits, condition types and winner role errors in `pkg/services/serviceaccounts/workloadidentity/exchange_test.go`; use deterministic clocks.
- [ ] T010 [P] [US1] Cover Bearer and API-key Basic routing, explicit org selectors, role-cache partitioning, current direct grants, deleted account fallback, static parity and SQL read counts in `pkg/services/authn/authnimpl/workload_identity_test.go`; cover legacy and Kubernetes namespace and delegated identity boundaries in `pkg/api/workload_identity_auth_test.go`.

### Implementation

- [ ] T011 [P] [US1] Build bounded HTTPS discovery and key retrieval in `pkg/services/serviceaccounts/workloadidentity/discovery.go`, enforcing destination rules at URL, redirect, DNS and socket dial, TLS validation, issuer equality, shared cache and refresh leases and bounded fetch concurrency.
- [ ] T012 [P] [US1] Implement condition evaluation, deterministic ranking and typed JMESPath role evaluation in `pkg/services/serviceaccounts/workloadidentity/match.go`; distinguish absent or empty role results from invalid types and unsupported roles.
- [ ] T013 [US1] Implement remote and policy-local verification in `pkg/services/serviceaccounts/workloadidentity/verify.go` per `data-model.md` for `Verified identity.Exact issuer`, `Verified identity.string subject`, `Verified identity.audience`, `Verified identity.required numeric expiry`, `Verified identity.optional numeric not-before`, `Verified identity.transient verified claims`, and `Verified identity.trust-source identifier`. Isolate each pasted key set to its policy.
- [ ] T014 [US1] Implement eligibility, selector ambiguity handling, per-verified-pair metering, matching, bounded candidate revalidation retry and digest-backed issuance with atomic history in `pkg/services/serviceaccounts/workloadidentity/exchange.go`. Apply the disclosure rules to targeted and untargeted failures, record safe attribution, and fail grants when the winning role evaluation fails.
- [ ] T015 [US1] Register and implement the anonymous bounded RFC 8693 endpoint in `pkg/api/api.go` and `pkg/api/workload_identity.go`; reject duplicate fields, map protocol and grant errors, and set no-cache headers.
- [ ] T016 [US1] Implement prefix dispatch and one digest lookup in `pkg/services/authn/clients/workload_identity.go` and `pkg/services/authn/authnimpl/service.go`. Use the issuance snapshot, enforce expiry, instance gates and explicit org selection, and preserve existing service-account transports and attribution.
- [ ] T017 [US1] Apply issued basic role before permission composition, preserve current scoped direct grants, and support deleted-account role-only authorization with role-aware cache partitioning in `pkg/services/accesscontrol/workload_identity.go` and `pkg/services/authn/authnimpl/workload_identity.go`. Enforce the credential org through legacy routes, Kubernetes namespaces and delegated request identities.
- [ ] T018 [US1] Wire exchange and credential authentication providers in `pkg/server/wire.go` and regenerate `pkg/server/wire_gen.go` with `make gen-go`.

## Phase 4 — US2 · Set up and diagnose trust without an org admin (P2)

**Independent test** As an Editor with Admin on one account, configure and check a private Kubernetes issuer and a self-managed GitLab issuer. Verify offline pasted keys, condition and role preview without issuance, broad GitLab trust, targeted failure history, and read-only and cross-org permission boundaries.

### Tests

- [ ] T019 [P] [US2] Cover CRUD and check contracts, account Admin and org Admin grants, read-only access, cross-org denial, sanitized results, and no issuance from checks in `pkg/services/serviceaccounts/api/workload_identity_test.go`; cover concurrent policy creation and stale revisions across SQL backends in `pkg/services/serviceaccounts/database/workload_identity_test.go`.
- [ ] T020 [P] [US2] Cover presets, default audience, condition preview, broad trust and Admin indicators, delegated controls, transient token clearing and history rendering in `public/app/features/serviceaccounts/WorkloadIdentity.test.tsx`.

### Implementation

- [ ] T021 [US2] Implement issuer and policy checks, including draft selection, skipped network checks for static keys, safe upstream status and persisted reviewable results, in `pkg/services/serviceaccounts/workloadidentity/checks.go`.
- [ ] T022 [US2] Register scoped policy CRUD, checks and history in `pkg/services/serviceaccounts/api/api.go` and `pkg/services/serviceaccounts/api/workload_identity.go`. Reuse the owning-org resolver and account read and permissions-write grants; return presets, effective availability and contract errors.
- [ ] T023 [US2] Implement API bindings and permission-driven policy, check and history views in `public/app/features/serviceaccounts/state/workloadIdentityApi.ts`, `public/app/features/serviceaccounts/components/WorkloadIdentity.tsx`, and `public/app/features/serviceaccounts/ServiceAccountPage.tsx`. Include all presets and warnings, and clear the submitted sample token from transient input.

## Phase 5 — US3 · Control rollout and trace activity (P3)

**Independent test** Exchange and use a credential, inspect attribution and capped history, then disable or delete each issuance scope separately. Verify earlier credentials survive scoped changes through expiry, instance-wide gates stop authentication, and Tokens excludes workload credentials.

### Tests

- [ ] T024 [P] [US3] Cover org settings permissions and current-org isolation in `pkg/api/workload_identity_org_test.go` and the settings control in `public/app/features/serviceaccounts/WorkloadIdentitySettings.test.tsx`.
- [ ] T025 [P] [US3] Cover concurrent issue-versus-mutation across SQL backends, immediate query caps, ten-minute pruning, independent credential expiry and account deletion in `pkg/services/serviceaccounts/database/workload_lifecycle_test.go`.
- [ ] T026 [P] [US3] Cover bounded telemetry dimensions, audit event payloads, request attribution and credential redaction in `pkg/services/serviceaccounts/workloadidentity/observability_test.go`.

### Implementation

- [ ] T027 [P] [US3] Add org Admin GET and PUT settings in `pkg/api/org.go`, `pkg/api/api.go` and `pkg/api/workload_identity_org.go`, using the shared eligibility fence; surface the opt-out in `public/app/features/serviceaccounts/ServiceAccountsListPage.tsx`.
- [ ] T028 [P] [US3] Schedule replica-safe history and expired credential cleanup in `pkg/services/serviceaccounts/manager/workload_retention.go` and `pkg/services/serviceaccounts/database/workload_retention.go`. Preserve newest-first timestamp/record ID ordering and enforce physical retention within ten minutes.
- [ ] T029 [US3] Add bounded exchange, duration, retrieval and issuance metrics in `pkg/services/serviceaccounts/workloadidentity/metrics.go` per `contribute/backend/instrumentation.md`. Add sanitized operational outcomes and Enterprise audit hooks for successful exchanges and policy writes in `pkg/services/serviceaccounts/workloadidentity/exchange.go` and `pkg/services/serviceaccounts/api/workload_identity.go`; propagate approved verified identifiers via `pkg/services/authn/authnimpl/workload_identity.go`.
- [ ] T030 [US3] Wire management and retention lifecycle dependencies in `pkg/services/serviceaccounts/manager/service.go` and `pkg/server/wire.go`, then regenerate `pkg/server/wire_gen.go`.

## Phase 6 — Cross-cutting validation and release

- [ ] T031 [P] Document rollout, delegated setup, issuer approvals, diagnostics and all six reference flows in `docs/sources/administration/service-accounts/workload-identity.md`, following `docs/AGENTS.md`.
- [ ] T032 [P] Track GitHub Action and Terraform implementation, maintainer releases and preview smoke tests against `specs/001-workload-identity/contracts/workload-identity.md`; record release evidence in `specs/001-workload-identity/quickstart.md`. Cover audience and masked job output for the Action, and environment/file input, concurrent-safe renewal and rotated identity for Terraform.
- [ ] T033 Coordinate separately released GitLab CI templates, grafanactl, Grafana Operator and Alloy against `specs/001-workload-identity/contracts/workload-identity.md`; document smoke results in `specs/001-workload-identity/quickstart.md`. Cover GitLab.com and self-managed GitLab, CLI environment/file renewal, and projected-token file rotation and per-context credential reuse for both Kubernetes clients.
- [ ] T034 Run the Go, SQL matrix, frontend and workflow acceptance checks in `specs/001-workload-identity/quickstart.md`. Record static/workload throughput, authentication failures and persistent reads at 2,000 requests/sec under cold and warm caches, plus delegated setup timing and diagnostic usability against SC-003 and SC-004.
- [ ] T035 Track preview readiness for 13.2 on 2027-02-10 with the Action and Terraform, Cloud availability from 2027-03-01, GA in 13.4 on 2027-05-12, and post-rollout adoption and revocation measures in `specs/001-workload-identity/quickstart.md` against `specs/001-workload-identity/spec.md` FR-020 and SC-005.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → release acceptance.

- T001 and T002 are independent. T003 and T004 can proceed together, then complete T005–T007 before story work.
- US1 establishes exchange and auth. Seed the account and policy for MVP acceptance using test fixtures backed by the policy store. T013 joins T011's discovery implementation with policy validation. T014 follows T012 and T013, and T018 follows the exchange and auth changes.
- US2 reuses verification, evaluation and history from US1. Implement checks before exposing management routes and connecting the UI.
- US3 builds on the issuance fence and account views. T030 follows lifecycle implementation. Run story tests against their contracts before implementation and again at each checkpoint.
- T031 and T032 can overlap on separate files from each other. T033–T035 share acceptance evidence with T032, so sequence writes to the quickstart. External implementation and publication are owned by the respective maintainers. Public preview requires confirmed Action and Terraform releases.

## Parallel examples

- **US1** Write T008, T009 and T010 concurrently. After those tests are in place, implement discovery (T011) and matching (T012) concurrently.
- **US2** Write backend contract and SQL tests (T019) alongside frontend tests (T020).
- **US3** Write settings (T024), lifecycle (T025) and telemetry tests (T026) concurrently, then implement settings (T027) and retention (T028) concurrently.

## Implementation strategy

1. Deliver the server MVP by completing Setup, Foundation and US1. Validate pull-request and main access and org isolation using a seeded policy.
2. Add delegated management and diagnostics in US2, then operator controls and observability in US3. Keep frontend and backend changes in separate reviews.
3. Complete end-to-end and release acceptance, including separately owned preview client releases.
