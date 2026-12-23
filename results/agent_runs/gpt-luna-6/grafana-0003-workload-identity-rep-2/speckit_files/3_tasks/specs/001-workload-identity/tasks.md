---
description: "Task list for Workload Identity for Service Accounts"
---

# Tasks: Workload Identity for Service Accounts

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: plan.md and spec.md; research.md, data-model.md, contracts/openapi.yaml, quickstart.md

**Tests**: Included because the implementation plan calls for Go unit and SQL integration tests, API coverage, frontend tests, and end-to-end exchange validation.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because the task touches a different file and has no dependency on unfinished tasks.
- **[Story]**: User story served by the task (US1–US4).
- Every task names the implementation or test file it changes.

## Path Conventions

This feature extends the existing Grafana Go backend and TypeScript frontend. Paths below are repository-relative and follow `plan.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure.

No project initialization is needed: this feature extends existing Grafana service-account, authn, SQL migration, and frontend packages.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared persistence and instance controls required before story implementation.

- [ ] T001 Add append-only workload identity policy, organization setting, and exchange-history tables with organization/account indexes and history ordering index in `pkg/services/sqlstore/migrations/workload_identity_mig.go`; keep the schema aligned with `data-model.md` TrustPolicy.id, TrustPolicy.serviceAccountId, TrustPolicy.orgId, TrustPolicy.name, TrustPolicy.issuer, TrustPolicy.audience, TrustPolicy.conditions, TrustPolicy.roleMapping, TrustPolicy.maxLifetimeSeconds, TrustPolicy.enabled, TrustPolicy.signingKeys, TrustPolicy.createdAt, TrustPolicy.updatedAt, ExchangeRecord.id, ExchangeRecord.exchangeId, ExchangeRecord.serviceAccountId, ExchangeRecord.orgId, ExchangeRecord.policyId, ExchangeRecord.createdAt, ExchangeRecord.outcome, ExchangeRecord.reason, ExchangeRecord.failedChecks, ExchangeRecord.identityClaims, ExchangeRecord.presentedIdentityToken, ExchangeRecord.credentialId, ExchangeRecord.grantedRole, ExchangeRecord.credentialExpiresAt, and OrganizationWorkloadIdentitySetting.enabled.
- [ ] T002 Define the disabled-by-default instance feature flag and configurable maximum credential lifetime (default 12 hours) and issuer/subject exchange rate (default 600 per minute) in `pkg/services/featuremgmt/registry.go`, `pkg/setting/setting.go`, and `conf/defaults.ini`; run the repository feature-toggle generation workflow for the flag.
- [ ] T003 Implement the organization-scoped workload identity SQL store and dependency boundary for policy lookup, policy writes, organization settings, and GSM `EncryptionManager` encryption in `pkg/services/serviceaccounts/workloadidentity/database/store.go`; enforce the policy-count limit atomically and scope every lookup by organization and service account.

**Checkpoint**: Migration, instance controls, and shared storage boundaries are available to user-story work.

---

## Phase 3: User Story 1 - Authenticate an automated workload without a stored Grafana secret (Priority: P1) 🎯 MVP

**Goal**: Exchange a verified external OIDC identity for a short-lived, organization-bound Grafana credential that carries the matching service-account role.

**Independent Test**: Seed one enabled service account and matching trust policy in the test store, exchange a valid signed identity without a Grafana session, then use the returned bearer credential for an allowed service-account action. Verify the default one-hour expiry, a shorter requested expiry, and rejection of invalid issuer, audience, signature, time, condition, role, or disabled-account cases.

### Tests for User Story 1

- [ ] T004 [P] [US1] Add OIDC discovery, key retrieval, signature, issuer, audience, time-leeway, and key-rotation tests in `pkg/services/serviceaccounts/workloadidentity/oidc_test.go`.
- [ ] T005 [P] [US1] Add policy matching, specificity tie-break, role fallback, unsupported-role rejection, and lifetime-bound tests in `pkg/services/serviceaccounts/workloadidentity/service_test.go`.
- [ ] T006 [P] [US1] Add workload credential verification, organization isolation, role mapping, and service-account identity conversion tests in `pkg/services/authn/clients/workload_identity_test.go`.
- [ ] T007 [US1] Add unauthenticated exchange API tests for success, failed checks, requested lifetime, and the response contract in `pkg/services/serviceaccounts/api/workload_identity_test.go`.

### Implementation for User Story 1

- [ ] T008 [US1] Define trust policy, validated workload identity, and workload credential domain types in `pkg/services/serviceaccounts/workloadidentity/models.go`; follow `data-model.md` TrustPolicy.id, TrustPolicy.serviceAccountId, TrustPolicy.orgId, TrustPolicy.name, TrustPolicy.issuer, TrustPolicy.audience, TrustPolicy.conditions, TrustPolicy.roleMapping, TrustPolicy.maxLifetimeSeconds, TrustPolicy.enabled, TrustPolicy.signingKeys, TrustPolicy.createdAt, TrustPolicy.updatedAt, WorkloadIdentity.claims, WorkloadCredential.issuer, WorkloadCredential.audience, WorkloadCredential.subject, WorkloadCredential.orgId, WorkloadCredential.role, WorkloadCredential.policyId, WorkloadCredential.jti, WorkloadCredential.expiresAt, and WorkloadCredential.identityClaims.
- [ ] T009 [US1] Implement issuer-bound OIDC discovery and JWKS retrieval with bounded response/time, safe redirects, shared caching, unknown-key refresh throttling, private issuers allowed only from manager-configured policy issuers, and a testable retriever interface in `pkg/services/serviceaccounts/workloadidentity/oidc.go`.
- [ ] T010 [US1] Verify identity signatures and registered time claims before evaluating claims, require exact configured issuer and policy audience membership, and apply at most 60 seconds of clock leeway in `pkg/services/serviceaccounts/workloadidentity/oidc.go`.
- [ ] T011 [US1] Implement all-condition policy matching for exact, glob, and any-of values, deterministic most-conditions/most-recent selection, bounded sanitized diagnostics, and service-account role fallback in `pkg/services/serviceaccounts/workloadidentity/service.go`.
- [ ] T012 [US1] Implement exchange issuance that honors policy and instance lifetime limits, optional shorter requested lifetime, configured Viewer/Editor/Admin role mapping, and service-account enabled state in `pkg/services/serviceaccounts/workloadidentity/service.go`.
- [ ] T013 [US1] Add the unauthenticated `POST /api/workload-identity/exchange` handler and Swagger annotations for exchange request, success, and failure responses in `pkg/services/serviceaccounts/api/workload_identity.go`.
- [ ] T014 [US1] Implement the workload credential authn client that verifies Grafana-signed credentials and maps them to existing service-account identity and organization authorization in `pkg/services/authn/clients/workload_identity.go`.
- [ ] T015 [US1] Register the workload credential authn client in `pkg/services/authn/authnimpl/registration.go` and carry validated workload attribution into request records in `pkg/services/authn/identity.go`.
- [ ] T016 [US1] Enforce the configured shared-cache issuer/subject rate limit, one-minute expiry, hashed cache key, and fail-closed behavior in `pkg/services/serviceaccounts/workloadidentity/ratelimit.go`; implement ExchangeRateState.key, ExchangeRateState.count, ExchangeRateState.expiresAt, and ExchangeRateState.failClosed per `data-model.md`.

**Checkpoint**: A policy-backed workload can exchange without a Grafana login, and its Grafana credential follows normal service-account authorization.

---

## Phase 4: User Story 2 - Configure and manage which workloads a service account trusts (Priority: P1)

**Goal**: Let authorized managers create, inspect, test, edit, disable, and delete bounded trust policies, including common issuer presets and private Kubernetes signing keys.

**Independent Test**: As a service-account Admin, create a policy from a preset, edit its issuer and conditions, check it against matching and failing sample tokens, and confirm read-only/unauthorized users cannot mutate it and a 21st policy is rejected.

### Tests for User Story 2

- [ ] T017 [P] [US2] Add SQL-backed tests for organization scoping, policy CRUD, atomic 20-policy limit, signing-key encryption, and policy disable/delete behavior in `pkg/services/serviceaccounts/workloadidentity/database/store_test.go`.
- [ ] T018 [P] [US2] Add API tests for policy permissions, issuer checks, policy checks, validation errors, and policy limit responses in `pkg/services/serviceaccounts/api/workload_identity_test.go`.
- [ ] T019 [P] [US2] Add service-account page tests for preset selection, policy editing, condition results, role preview, and permission states in `public/app/features/serviceaccounts/ServiceAccountPage.test.tsx`.

### Implementation for User Story 2

- [ ] T020 [US2] Implement policy CRUD and listing with field validation, per-account limit enforcement, org scoping, Grafana public URL default audience, one-hour default maximum lifetime, and encrypted manager-supplied Kubernetes signing keys in `pkg/services/serviceaccounts/workloadidentity/service.go`; apply `data-model.md` TrustPolicy.name, TrustPolicy.issuer, TrustPolicy.audience, TrustPolicy.conditions, TrustPolicy.roleMapping, TrustPolicy.maxLifetimeSeconds, TrustPolicy.enabled, TrustPolicy.signingKeys, TrustPolicy.createdAt, and TrustPolicy.updatedAt constraints.
- [ ] T021 [US2] Implement issuer reachability and signing-key availability checks with bounded provider response details in `pkg/services/serviceaccounts/workloadidentity/issuer_check.go`.
- [ ] T022 [US2] Implement sample-identity policy checks that report signature, issuer, audience, time, condition, and resolved-role results without issuing a workload credential in `pkg/services/serviceaccounts/workloadidentity/service.go`.
- [ ] T023 [US2] Add authenticated policy list/create/get/update/delete, issuer-check, and policy-check handlers with service-account read/Admin authorization and Swagger annotations in `pkg/services/serviceaccounts/api/workload_identity.go`.
- [ ] T024 [US2] Add workload identity policy API actions and state handling to `public/app/features/serviceaccounts/state/workloadIdentity.ts`.
- [ ] T025 [US2] Add GitHub Actions for GitHub.com, GitLab.com, self-managed GitLab, Kubernetes, and generic OIDC presets with editable suggested issuer and condition values in `public/app/features/serviceaccounts/components/WorkloadIdentityPolicies.tsx`.
- [ ] T026 [US2] Integrate policy list, create/edit/disable/delete, issuer check, and sample-token policy check into the service-account detail page with existing permission checks in `public/app/features/serviceaccounts/ServiceAccountPage.tsx`.

**Checkpoint**: Managers can independently administer and validate trust policies through the service-account API and page.

---

## Phase 5: User Story 3 - Diagnose a failed exchange from the workload's own logs (Priority: P2)

**Goal**: Return actionable, safe exchange errors identifying the relevant policy, service account, organization, failed check, and expected/actual values when available.

**Independent Test**: Submit an identity with an incorrect repository claim and verify the exchange response names the applicable policy/account/organization and failed claim with expected and actual values; invalid signature/time failures must be explicit and must not claim policy conditions matched.

### Tests for User Story 3

- [ ] T027 [P] [US3] Add diagnostic tests for multiple applicable policies, named-service-account scoping, sanitized expected/actual values, and signature/time failure precedence in `pkg/services/serviceaccounts/workloadidentity/diagnostics_test.go`.

### Implementation for User Story 3

- [ ] T028 [US3] Aggregate relevant enabled-policy failures for exchange requests, restrict diagnostics to a named service account when supplied, and identify policy, account, organization, claim, expected value, and actual value where available in `pkg/services/serviceaccounts/workloadidentity/diagnostics.go`.
- [ ] T029 [US3] Map safe structured diagnostics to the public exchange failure response while ensuring invalid signatures and time claims are reported before any condition-match details in `pkg/services/serviceaccounts/api/workload_identity.go`.

**Checkpoint**: A pipeline author can identify and report a failed exchange from its response alone without exposing bearer secrets.

---

## Phase 6: User Story 4 - Review exchange history and contain access (Priority: P2)

**Goal**: Let authorized readers review bounded successful and failed exchange history, re-check retained identities, and let org admins disable future exchanges for their organization.

**Independent Test**: Generate successful and failed exchanges; verify an authorized reader can inspect the latest 500 records and re-check a retained identity, unauthorized readers are denied, and disabling the account, policy, or organization prevents new credentials and cross-organization use.

### Tests for User Story 4

- [ ] T030 [P] [US4] Add SQL-backed tests for encrypted identity-token storage, ordered 500-record retention, success metadata, and service-account deletion cleanup in `pkg/services/serviceaccounts/workloadidentity/database/history_test.go`.
- [ ] T031 [P] [US4] Add API tests for history read permissions, token re-check without issuance, org setting defaults/updates, and exchange denial when organization workload identity is disabled in `pkg/services/serviceaccounts/api/workload_identity_test.go`.
- [ ] T032 [P] [US4] Add frontend tests for exchange history details, policy re-check, and org setting visibility/permission states in `public/app/features/serviceaccounts/ServiceAccountPage.test.tsx`.

### Implementation for User Story 4

- [ ] T033 [US4] Implement exchange record types and SQL history storage with encrypted presented identity tokens, bounded sanitized claims/failed checks, and successful credential ID/role/expiry metadata in `pkg/services/serviceaccounts/workloadidentity/models.go` and `pkg/services/serviceaccounts/workloadidentity/database/history.go`; follow `data-model.md` ExchangeRecord.id, ExchangeRecord.exchangeId, ExchangeRecord.serviceAccountId, ExchangeRecord.orgId, ExchangeRecord.policyId, ExchangeRecord.createdAt, ExchangeRecord.outcome, ExchangeRecord.reason, ExchangeRecord.failedChecks, ExchangeRecord.identityClaims, ExchangeRecord.presentedIdentityToken, ExchangeRecord.credentialId, ExchangeRecord.grantedRole, and ExchangeRecord.credentialExpiresAt.
- [ ] T034 [US4] Enforce per-service-account newest-500 retention transactionally after insertion and decrypt presented tokens only for authorized history or policy-check operations in `pkg/services/serviceaccounts/workloadidentity/database/history.go`; use `data-model.md` ExchangeRecord.serviceAccountId, ExchangeRecord.createdAt, ExchangeRecord.id, and ExchangeRecord.presentedIdentityToken.
- [ ] T035 [US4] Record successful and failed evaluated policy outcomes from exchange processing without storing the signed Grafana credential or logging presented tokens in `pkg/services/serviceaccounts/workloadidentity/service.go`; use `data-model.md` ExchangeRecord.outcome, ExchangeRecord.reason, ExchangeRecord.failedChecks, ExchangeRecord.identityClaims, ExchangeRecord.credentialId, ExchangeRecord.grantedRole, and ExchangeRecord.credentialExpiresAt.
- [ ] T036 [US4] Include workload policy, organization setting, and exchange history rows in service-account deletion cleanup in `pkg/services/serviceaccounts/database/workload_identity.go`.
- [ ] T037 [US4] Add paginated service-account exchange-history and retained-token policy-check handlers with read permission enforcement and Swagger annotations in `pkg/services/serviceaccounts/api/workload_identity.go`.
- [ ] T038 [US4] Implement persisted org enablement that defaults to enabled only when the instance feature is on, can be changed by org admins, and blocks exchange when disabled in `pkg/services/serviceaccounts/workloadidentity/org_setting.go`; follow `data-model.md` OrganizationWorkloadIdentitySetting.enabled.
- [ ] T039 [US4] Add org workload identity setting GET/PUT handlers with org-admin authorization and Swagger annotations in `pkg/services/serviceaccounts/api/workload_identity.go`.
- [ ] T040 [US4] Enforce the persisted organization setting in exchange evaluation and reject workload credentials used outside their service-account organization in `pkg/services/serviceaccounts/workloadidentity/service.go` and `pkg/services/authn/clients/workload_identity.go`.
- [ ] T041 [US4] Add history API state and actions in `public/app/features/serviceaccounts/state/workloadIdentity.ts` and render the latest exchange outcomes, claims, credential metadata, and authorized token re-check action in `public/app/features/serviceaccounts/components/WorkloadIdentityHistory.tsx`.
- [ ] T042 [US4] Integrate workload identity organization controls and exchange history into the service-account detail experience with read/Admin permission states in `public/app/features/serviceaccounts/ServiceAccountPage.tsx`.

**Checkpoint**: Authorized users can investigate recent exchanges and org admins can contain future access without crossing organization boundaries.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete operator and integration guidance and validate the documented end-to-end flow.

- [ ] T043 [P] Document issuer setup, policy configuration, exchange, refresh, permission behavior, history, and troubleshooting for GitHub Actions, GitLab CI, Terraform, grafanactl compatibility, Kubernetes operators, and Alloy in `docs/sources/administration/service-accounts/workload-identity.md`.
- [ ] T044 Update `specs/001-workload-identity/quickstart.md` with implemented endpoint payloads and run the documented end-to-end validation against a disposable test issuer and service account.
- [ ] T045 Review generated Swagger output against `specs/001-workload-identity/contracts/openapi.yaml` and update the source handler annotations in `pkg/services/serviceaccounts/api/workload_identity.go` for any contract drift.
- [ ] T046 Add a workload-credential authentication benchmark and compare request-path overhead against equivalent service-account credentials in `pkg/services/authn/clients/workload_identity_test.go`, covering the 2,000 requests/second performance goal.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No project scaffolding is required.
- **Foundational (Phase 2)**: Complete migration, settings, and store boundary before story implementation.
- **User Stories (Phase 3+)**: All depend on Phase 2. US1 establishes the exchange path; US2 adds manager configuration and checks; US3 sharpens actionable failure detail; US4 adds durable history and organization containment. US3 and US4 can proceed in parallel after US1; US2 can proceed in parallel with US1 after the foundation, though its issuer and policy checks reuse US1 validation services.
- **Polish (Phase 7)**: Depends on all user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. It is independently testable using a seeded policy; production policy setup is delivered by US2.
- **US2 (P1)**: Starts after Phase 2 and can proceed alongside US1; issuer/policy check endpoints use the shared identity verification and matching implementation from US1.
- **US3 (P2)**: Depends on US1 exchange errors and may proceed alongside US4.
- **US4 (P2)**: Depends on Phase 2 and the US1 exchange flow to persist outcomes. History UI/API can be developed alongside US3.

### Within Each User Story

- Tests precede the implementation they cover.
- Domain models and verifier/matcher precede exchange and API integration.
- API services precede UI integration.
- History persistence precedes outcome recording and history endpoints.
- Authorization is enforced in backend handlers and service boundaries, with frontend permission checks matching backend access.

### Parallel Opportunities

- T004–T006 are separate unit-test files and can be authored in parallel; T007 follows the exchange API test setup.
- T017–T019 cover separate SQL, API, and frontend test files and can be authored in parallel.
- T025 is isolated to the preset UI component and can proceed alongside backend policy management after its state/API contract is defined.
- T027 is independent of US4 history work after US1 diagnostics exist.
- T030–T032 cover separate SQL, API, and frontend test files and can be authored in parallel.
- T043 can be drafted alongside final polish once the API contract and setup flows are stable.

## Parallel Example: User Story 2

```text
Task: T017 SQL-backed policy store tests in pkg/services/serviceaccounts/workloadidentity/database/store_test.go
Task: T018 policy API tests in pkg/services/serviceaccounts/api/workload_identity_test.go
Task: T019 policy UI tests in public/app/features/serviceaccounts/ServiceAccountPage.test.tsx
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 2 shared persistence, feature flag, and instance settings.
2. Complete Phase 3 exchange, credential verification, and authorization integration.
3. Validate a seeded matching policy can exchange and perform an allowed Grafana action without a stored Grafana secret.
4. Add US2 to expose policy setup and checks through supported management flows.

### Incremental Delivery

1. Complete the foundation and US1 to prove keyless exchange and normal authorization.
2. Add US2 so managers can configure and validate trust policies.
3. Add US3 for complete multi-policy diagnostics.
4. Add US4 for retained history and org-level containment.
5. Finish setup guidance and end-to-end validation.

### Parallel Team Strategy

After Phase 2, one contributor can build US1 exchange/authn while another builds US2 management APIs and UI against the shared store interface. After US1 lands, contributors can split US3 diagnostics and US4 history, persistence, and containment.

## Notes

- `[P]` tasks use separate files and have no unfinished-task dependency.
- `[US#]` labels map to the stories in `spec.md`.
- Constrained field rules are cited to `data-model.md` in the implementing tasks.
- Never persist the signed Grafana credential or log presented identity tokens.
- Client changes in Terraform, grafanactl, Kubernetes operators, and Alloy are outside this repository; this repo provides the stable contract and documentation.
