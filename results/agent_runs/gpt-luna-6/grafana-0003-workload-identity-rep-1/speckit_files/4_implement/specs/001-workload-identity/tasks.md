---
description: "Task list for Workload Identity Federation"
---

# Tasks: Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/workload-identity-http.md`, `quickstart.md`

**Tests**: Included because repository guidance requires tests for new functionality. Add focused Go, database, API authorization, and React Testing Library coverage alongside each story.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the workload-identity domain foundation and configure its instance-level defaults.

- [X] T001 Create the workload-identity package structure and domain service interface in `pkg/services/workloadidentity/service.go` and `pkg/services/workloadidentity/models.go`.
- [X] T002 [P] Add the instance enable switch and lifetime, issuer-cache, exchange-rate, and history defaults in `conf/defaults.ini` and `pkg/setting/setting.go`.
- [X] T003 [P] Register the workload-identity feature toggle in `pkg/services/featuremgmt/registry.go` and generated metadata in `pkg/services/featuremgmt/toggles_gen.csv` and `pkg/services/featuremgmt/toggles_gen.json`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish persistent storage, domain models, dependency wiring, and scoped permission definitions needed by every story.

**⚠️ CRITICAL**: Complete this phase before implementing user stories.

- [X] T004 Create trust-policy and organization-configuration SQL tables and indexes in `pkg/services/sqlstore/migrations/workload_identity_mig.go`, covering policy uniqueness, organization/account scope, and the 20-policy-per-service-account limit (data-model.md: `Trust Policy.uid`, `Trust Policy.orgId`, `Trust Policy.serviceAccountUid`, `Trust Policy.name`; `Organization Workload Identity Configuration.orgId`, `Organization Workload Identity Configuration.enabled`, `Organization Workload Identity Configuration.updatedAt`).
- [X] T005 Define trust-policy and condition models with validation for ownership, unique non-empty names, exact issuer URLs, required audience, supported condition operators/value shapes, role mapping output, lifetime ceiling, static JWKS, enabled state, update ordering, and last-used tracking in `pkg/services/workloadidentity/models.go` (data-model.md: `Trust Policy.uid`, `Trust Policy.orgId`, `Trust Policy.serviceAccountUid`, `Trust Policy.name`, `Trust Policy.issuer`, `Trust Policy.audience`, `Trust Policy.conditions`, `Trust Policy.roleMapping`, `Trust Policy.maxLifetimeSeconds`, `Trust Policy.enabled`, `Trust Policy.staticJWKS`, `Trust Policy.updatedAt`, `Trust Policy.lastUsedAt`, `ClaimCondition.claim`, `ClaimCondition.operator`, `ClaimCondition.value`).
- [X] T006 Define workload-credential, exchange-record, issuer-cache, and rate-counter storage models and their field validation in `pkg/services/workloadidentity/models.go` (data-model.md: `Workload Credential.id`, `Workload Credential.verifier`, `Workload Credential.orgId`, `Workload Credential.serviceAccountUid`, `Workload Credential.policyUid`, `Workload Credential.role`, `Workload Credential.issuedAt`, `Workload Credential.expiresAt`, `Workload Credential.workloadClaims`; `Exchange Record.id`, `Exchange Record.orgId`, `Exchange Record.serviceAccountUid`, `Exchange Record.policyUid`, `Exchange Record.occurredAt`, `Exchange Record.outcome`, `Exchange Record.reasonCode`, `Exchange Record.diagnostic`, `Exchange Record.identityClaims`, `Exchange Record.credentialId`, `Exchange Record.role`, `Exchange Record.credentialExpiresAt`; `Issuer Cache`; `Rate Counter`).
- [X] T007 Implement SQL repositories and query boundaries for policies, organization state, credentials, exchange history, and distributed rate counters in `pkg/services/workloadidentity/database/store.go` and `pkg/services/workloadidentity/database/`.
- [X] T008 Register workload-identity services, database, API, and authn dependencies in `pkg/server/bootstrap/wire/sets.go` and regenerate `pkg/server/bootstrap/wire/wire_gen.go`.
- [X] T009 Define service-account-scoped workload-identity read/write/check/history permissions and organization-admin policy controls in `pkg/services/workloadidentity/api/access_control.go`.
- [X] T010 [P] Add migration coverage for workload-identity tables and indexes in `pkg/services/sqlstore/migrations/workload_identity_mig_test.go`.

**Checkpoint**: The domain, configuration, storage, permissions, and dependency graph are ready for story implementation.

---

## Phase 3: User Story 1 - Exchange workload identity for Grafana access (Priority: P1) 🎯 MVP

**Goal**: Validate a signed workload identity, select the applicable trust policy, and issue short-lived Grafana access as the associated service account.

**Independent Test**: Configure a trusted workload, exchange its valid identity, and use the credential on an allowed action. Confirm invalid, expired, not-yet-valid, unmatched, disabled, or cross-organization identities receive no credential.

### Tests for User Story 1

- [X] T011 [P] [US1] Cover signature, issuer, audience, expiry, not-before, claim-condition, and unknown-key refresh validation in `pkg/services/workloadidentity/issuer/jwt_test.go`.
- [X] T012 [P] [US1] Cover policy specificity, updated-time tie breaking, role mapping fallback, requested lifetime bounds, and rate limiting in `pkg/services/workloadidentity/manager/exchange_test.go`.
- [X] T013 [P] [US1] Cover workload-credential authentication, expiry, organization scoping, and workload attribution in `pkg/services/authn/clients/workload_identity_test.go`.
- [X] T014 [P] [US1] Cover exchange request/response, actionable errors, feature gates, and credential omission on failure in `pkg/services/workloadidentity/api/exchange_test.go`.

### Implementation for User Story 1

- [X] T015 [P] [US1] Implement bounded OIDC discovery and JWKS retrieval, cache TTL, static Kubernetes JWKS support, and unknown-key refresh throttling in `pkg/services/workloadidentity/issuer/issuer.go` and `pkg/services/workloadidentity/issuer/jwks.go` (data-model.md: `Issuer Cache`).
- [X] T016 [US1] Verify signed identity JWTs using an asymmetric algorithm allowlist and enforce issuer, expiry, not-before, audience containment, and configured conditions with at most 60 seconds leeway in `pkg/services/workloadidentity/issuer/jwt.go`.
- [X] T017 [US1] Implement enabled-policy lookup, all-condition evaluation, most-specific selection with latest-update tie breaking, and Viewer/Editor/Admin role mapping fallback in `pkg/services/workloadidentity/manager/policy_evaluator.go` (data-model.md: `Trust Policy.issuer`, `Trust Policy.audience`, `Trust Policy.conditions`, `Trust Policy.roleMapping`, `Trust Policy.updatedAt`, `ClaimCondition.claim`, `ClaimCondition.operator`, `ClaimCondition.value`).
- [X] T018 [US1] Implement shared SQL-backed issuer/subject fixed-window exchange limiting and expired-bucket cleanup in `pkg/services/workloadidentity/database/rate_limit.go` (data-model.md: `Rate Counter`).
- [X] T019 [US1] Implement exchange orchestration, instance/organization/account/policy gates, selected-role and lifetime calculation, and success/failure history writes in `pkg/services/workloadidentity/manager/exchange.go` (data-model.md: `Workload Credential.role`, `Workload Credential.issuedAt`, `Workload Credential.expiresAt`, `Workload Credential.workloadClaims`; `Exchange Record.occurredAt`, `Exchange Record.outcome`, `Exchange Record.reasonCode`, `Exchange Record.diagnostic`, `Exchange Record.identityClaims`, `Exchange Record.credentialId`, `Exchange Record.role`, `Exchange Record.credentialExpiresAt`).
- [X] T020 [US1] Generate one-time high-entropy bearer credentials, persist only their one-way verifier, and implement verifier lookup and expiry enforcement in `pkg/services/workloadidentity/manager/credential.go` and `pkg/services/workloadidentity/database/credentials.go` (data-model.md: `Workload Credential.id`, `Workload Credential.verifier`, `Workload Credential.orgId`, `Workload Credential.serviceAccountUid`, `Workload Credential.policyUid`, `Workload Credential.expiresAt`).
- [X] T021 [US1] Resolve workload credentials into the existing service-account authn identity with role, organization, and workload attribution in `pkg/services/authn/clients/workload_identity.go`.
- [X] T022 [US1] Implement the unauthenticated `POST /api/workload-identity/exchange` handler and contract response/error envelope in `pkg/services/workloadidentity/api/exchange.go`.
- [X] T023 [US1] Ensure workload credentials are excluded from static service-account token creation, listing, and revocation flows in `pkg/services/serviceaccounts/api/token.go` and `pkg/services/serviceaccounts/database/token_store.go`.
- [X] T024 [US1] Carry workload attribution through request activity and audit records in `pkg/services/authn/identity.go` and `pkg/apiserver/auditing/event.go`.

**Checkpoint**: A valid workload can exchange identity and use short-lived access within its service account's organization; failures issue no credential and are recorded.

---

## Phase 4: User Story 2 - Configure and manage trust policies (Priority: P1)

**Goal**: Let service-account managers and organization administrators create, inspect, update, check, enable, disable, and delete policies, and let organization administrators disable exchanges for their organization.

**Independent Test**: Create a policy with an authorized manager, inspect and disable it, then confirm exchange is blocked. Verify unauthorized users cannot read or change protected policy data, and policy 21 is rejected.

### Tests for User Story 2

- [X] T025 [P] [US2] Cover policy CRUD, validation, account scoping, 20-policy limit, and manager/organization-admin authorization in `pkg/services/workloadidentity/api/policies_test.go`.
- [X] T026 [P] [US2] Cover issuer-check response limits and policy-check evaluation without credential issuance in `pkg/services/workloadidentity/api/check_test.go`.
- [X] T027 [P] [US2] Cover policy editor, enable/disable, issuer check, and policy check states in `public/app/features/serviceaccounts/workload-identity/PolicyEditor.test.tsx`.

### Implementation for User Story 2

- [X] T028 [US2] Implement policy create/read/list/update/enable/disable/delete operations with service-account and organization scoping in `pkg/services/workloadidentity/manager/policies.go` (data-model.md: `Trust Policy.orgId`, `Trust Policy.serviceAccountUid`, `Trust Policy.name`, `Trust Policy.issuer`, `Trust Policy.audience`, `Trust Policy.conditions`, `Trust Policy.roleMapping`, `Trust Policy.maxLifetimeSeconds`, `Trust Policy.enabled`, `Trust Policy.staticJWKS`).
- [X] T029 [US2] Implement authenticated policy CRUD routes and service-account permission enforcement in `pkg/services/workloadidentity/api/policies.go` and `pkg/services/workloadidentity/api/routes.go`.
- [X] T030 [US2] Implement read-only issuer discovery/JWKS status checks with bounded response details in `pkg/services/workloadidentity/manager/issuer_check.go` and `pkg/services/workloadidentity/api/issuer_check.go`.
- [X] T031 [US2] Implement policy checking for pasted identities or recorded exchanges using the exchange evaluator without creating credentials in `pkg/services/workloadidentity/manager/policy_check.go` and `pkg/services/workloadidentity/api/policy_check.go`.
- [X] T032 [US2] Persist organization-level enablement and enforce organization-admin access and the effective instance/org/account/policy gate in `pkg/services/workloadidentity/manager/organization.go` and `pkg/services/workloadidentity/api/organization.go` (data-model.md: `Organization Workload Identity Configuration.orgId`, `Organization Workload Identity Configuration.enabled`, `Organization Workload Identity Configuration.updatedAt`).
- [X] T033 [US2] Implement policy list, editor, issuer configuration, claim conditions, role mapping, lifetime, static JWKS, enablement, and check UI in `public/app/features/serviceaccounts/workload-identity/PolicyList.tsx`, `public/app/features/serviceaccounts/workload-identity/PolicyEditor.tsx`, and `public/app/features/serviceaccounts/workload-identity/PolicyCheck.tsx`.
- [X] T034 [US2] Add organization Workload Identity setting controls and connect them to the organization API in `public/app/features/org/WorkloadIdentitySettings.tsx` and `public/app/features/org/OrgProfile.tsx`.

**Checkpoint**: Authorized managers can fully manage and diagnose trust policies; organization administrators can stop new exchanges for their organization.

---

## Phase 5: User Story 3 - Diagnose exchanges and review activity (Priority: P2)

**Goal**: Give workload operators actionable exchange failures and let authorized service-account readers inspect bounded exchange history.

**Independent Test**: Cause a claim mismatch and confirm the response names the failed condition and expected/actual values. Inspect the recorded exchange as an authorized reader and confirm unauthorized access is denied.

### Tests for User Story 3

- [X] T035 [P] [US3] Cover failure reason codes, claim diagnostics, success metadata, account scoping, and history limit enforcement in `pkg/services/workloadidentity/api/exchanges_test.go`.
- [X] T036 [P] [US3] Cover exchange history pagination, success/failure detail visibility, and empty/error states in `public/app/features/serviceaccounts/workload-identity/ExchangeHistory.test.tsx`.

### Implementation for User Story 3

- [X] T037 [US3] Implement descending account-scoped exchange history queries and prune records beyond the configured per-account history bound in `pkg/services/workloadidentity/database/exchanges.go` (data-model.md: `Exchange Record.id`, `Exchange Record.orgId`, `Exchange Record.serviceAccountUid`, `Exchange Record.policyUid`, `Exchange Record.occurredAt`, `Exchange Record.outcome`, `Exchange Record.reasonCode`, `Exchange Record.diagnostic`, `Exchange Record.identityClaims`, `Exchange Record.credentialId`, `Exchange Record.role`, `Exchange Record.credentialExpiresAt`).
- [X] T038 [US3] Implement the service-account-reader history endpoint with a hard cap at the configured limit and no raw identity JWT or bearer credential exposure in `pkg/services/workloadidentity/api/exchanges.go`.
- [X] T039 [P] [US3] Implement exchange history table and detail views for time, policy, outcome, diagnostics, claims, credential ID, role, and expiry in `public/app/features/serviceaccounts/workload-identity/ExchangeHistory.tsx`.
- [X] T040 [US3] Surface policy last-used time in policy management views using the persisted successful-exchange timestamp in `public/app/features/serviceaccounts/workload-identity/PolicyList.tsx` (data-model.md: `Trust Policy.lastUsedAt`).

**Checkpoint**: Authorized readers can inspect up to the configured latest exchanges and workload operators receive useful validation diagnostics.

---

## Phase 6: User Story 4 - Use supported workload platforms (Priority: P2)

**Goal**: Support standard identities from GitHub Actions on github.com, GitLab.com, self-managed GitLab, Kubernetes, and generic OIDC issuers, with lifetime controls and clear setup guidance.

**Independent Test**: Exchange valid identities from each supported issuer and a generic test issuer, then verify requested shorter lifetimes are honored and credentials never exceed policy or instance limits.

### Tests for User Story 4

- [X] T041 [P] [US4] Cover representative GitHub, GitLab, Kubernetes static-JWKS, and generic OIDC claims and requested-lifetime bounds in `pkg/services/workloadidentity/issuer/platform_claims_test.go`.
- [X] T042 [P] [US4] Cover platform preset selection and the documented setup flow in `public/app/features/serviceaccounts/workload-identity/PlatformSetup.test.tsx`.

### Implementation for User Story 4

- [X] T043 [P] [US4] Add issuer presets and platform-specific setup guidance in `public/app/features/serviceaccounts/workload-identity/platforms.ts` and `public/app/features/serviceaccounts/workload-identity/PlatformSetup.tsx`, covering GitHub Actions on github.com, GitLab.com, self-managed GitLab, Kubernetes, and generic OIDC.
- [X] T044 [P] [US4] Add Grafana administration guidance for instance enablement, issuer reachability, Kubernetes static JWKS, platform setup, and credential refresh behavior in `docs/sources/administration/service-accounts/workload-identity/index.md`.
- [X] T045 [US4] Validate that the exchange API and setup instructions cover platform-issued identities and shorter requested lifetimes in `specs/001-workload-identity/quickstart.md` and `specs/001-workload-identity/contracts/workload-identity-http.md`.

**Checkpoint**: Supported platforms can use the standard exchange contract and operators have issuer-specific setup instructions.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Close cross-story integration, configuration, and security requirements.

- [X] T046 Run the feature quickstart validation and reconcile any API, config, or UI gaps in `specs/001-workload-identity/quickstart.md`.
- [X] T047 Review request-size bounds, issuer fetch timeouts/redirects/response limits, secret redaction, organization isolation, and credential exclusion from static token APIs in `pkg/services/workloadidentity/` and `pkg/services/authn/clients/workload_identity.go`.
- [X] T048 Generate and verify Go dependency wiring and feature-toggle metadata in `pkg/server/bootstrap/wire/wire_gen.go` and `pkg/services/featuremgmt/`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes package entry points, settings, and the feature toggle.
- **Foundational (Phase 2)**: Depends on setup and blocks all story work through storage, models, permission definitions, and Wire registration.
- **User stories (Phases 3–6)**: Begin after Phase 2. Story 1 supplies credential exchange and shared evaluation. Story 2 builds policy management on the domain and issuer services. Story 3 exposes and presents records written by Story 1. Story 4 configures platform usage on the exchange contract.
- **Polish (Phase 7)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Can start after Foundational. It is the MVP and establishes the exchange/authentication flow.
- **US2 (P1)**: Depends on foundational models and persistence. Its CRUD API can proceed alongside US1, while end-to-end exchange requires US1.
- **US3 (P2)**: Depends on US1 history writes and the service-account permission model; the UI/history endpoint can be completed after those are available.
- **US4 (P2)**: Depends on the US1 exchange contract and US2 policy configuration. External client repositories (Terraform provider, Grafana Operator, Alloy, grafanactl, GitHub Action, and GitLab component) consume this contract as coordinated deliverables outside this checkout.

### Within Each User Story

- Tests are separate tasks and should be completed with the behavior they cover.
- Implement models and persistence before manager logic, then handlers, then UI integration.
- Keep exchange diagnostics safe for callers who cannot inspect the matched account or policy.
- Keep policy and history operations scoped to the owning service account and organization.

### Parallel Opportunities

- T002 and T003 can proceed in parallel after T001 establishes the feature package.
- T010 can proceed in parallel with T005 and T006 after T004 creates the migration; T005 and T006 are sequential because they extend the same model file. T007 follows the model and migration work.
- Within US1, issuer validation (T015–T016), authn resolution (T021), and API contract coverage (T014) are separable by files; exchange orchestration T019 depends on issuer, persistence, and rate-limit tasks.
- Within US2, policy UI work (T033) can proceed in parallel with backend CRUD/check/org endpoints after the contract shape is fixed. Issuer checking and policy checking are separate manager/API paths.
- Within US3, the history UI (T039) can proceed against the contract while database query and endpoint tasks are implemented.
- Within US4, platform setup UI (T043) and administration docs (T044) use the stable exchange contract and can proceed in parallel.

---

## Parallel Example: User Story 1

```text
Task: T011 issuer validation tests in pkg/services/workloadidentity/issuer/jwt_test.go
Task: T013 authn client tests in pkg/services/authn/clients/workload_identity_test.go
Task: T014 exchange API contract coverage in pkg/services/workloadidentity/api/exchange_test.go
Task: T015 issuer discovery and JWKS support in pkg/services/workloadidentity/issuer/issuer.go
```

## Parallel Example: User Story 2

```text
Task: T025 policy API authorization tests in pkg/services/workloadidentity/api/policies_test.go
Task: T027 policy editor tests in public/app/features/serviceaccounts/workload-identity/PolicyEditor.test.tsx
Task: T026 issuer and policy check API coverage in pkg/services/workloadidentity/api/check_test.go
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 to enable validated identity exchange, service-account authentication, short-lived credentials, and actionable failure records.
3. Validate US1 independently against the acceptance scenarios and quickstart; this is the suggested MVP scope.

### Incremental Delivery

1. Complete US1 and deliver trusted workload exchange.
2. Add US2 for policy and organization management.
3. Add US3 for exchange history and troubleshooting.
4. Add US4 for platform presets and setup guidance, with downstream client implementations coordinated in their repositories.
5. Complete cross-cutting security, generated wiring, and documentation tasks.

---

## Notes

- `[P]` marks tasks that can proceed in parallel without editing the same files or depending on incomplete tasks.
- `[US#]` labels identify the user story served by a task.
- Data-model citations point to canonical field constraints; do not duplicate the constraint prose when implementing them.
- Tests are required by the repository guidance and should cover the new backend, API, persistence, and frontend behavior.
- The Grafana repository does not contain source for all listed client integrations; those consume the exchange contract in their own coordinated deliverables.
