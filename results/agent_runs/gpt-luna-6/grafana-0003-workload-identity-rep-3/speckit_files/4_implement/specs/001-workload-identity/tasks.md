---
description: "Task list for workload identity for service accounts"
---

# Tasks: Workload Identity for Service Accounts

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/workload-identity.openapi.yaml, quickstart.md

**Tests**: Include focused Go, SQL integration, and React tests because the repository instructions require tests for new functionality.

**Organization**: Tasks are grouped by user story. The API and persistence contracts are defined in `contracts/workload-identity.openapi.yaml`; constrained field definitions remain canonical in `data-model.md`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature's package and configuration entry points.

- [X] T001 Add workload identity defaults and operational limit settings to `conf/defaults.ini` and `pkg/setting/setting.go` (instance enablement defaults off; maximum lifetime, key cache, refresh interval, rate limit, and history limit follow `data-model.md` instance settings).
- [X] T002 [P] Add the workload identity service package scaffold and service interfaces in `pkg/services/serviceaccounts/workloadidentity/service.go`.
- [X] T003 [P] Add the workload identity API route registration scaffold in `pkg/services/serviceaccounts/api/workload_identity.go`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared persistence, organization setting access, OIDC primitives, authorization, and dependency wiring required by the stories.

**⚠️ CRITICAL**: Complete this phase before user story implementation.

- [X] T004 Create SQL tables and indexes for organization settings, trust policies, credential grants, exchange attempts, and policy evaluations in `pkg/services/sqlstore/migrations/workload_identity_mig.go`.
- [X] T005 [P] Implement the workload identity SQL store interfaces and organization-setting persistence in `pkg/services/serviceaccounts/database/workload_identity_store.go`; cover `data-model.md` Organization Workload Identity Settings.org_id, Organization Workload Identity Settings.enabled, Organization Workload Identity Settings.updated_at, and Organization Workload Identity Settings.updated_by.
- [X] T006 [P] Add SQLite store tests for organization settings and migration-backed workload identity tables in `pkg/services/serviceaccounts/database/workload_identity_store_test.go`.
- [X] T007 Implement instance setting parsing, validation, and injection for the workload identity service in `pkg/setting/setting.go` and `pkg/services/serviceaccounts/workloadidentity/service.go`.
- [X] T008 [P] Register the dedicated service-account workload identity Admin action and preserve Read-only policy/history inspection in `pkg/services/accesscontrol/ossaccesscontrol/service_account.go` and `pkg/services/serviceaccounts/api/api.go`.
- [X] T009 [P] Implement bounded HTTPS issuer discovery/JWKS retrieval, redirect and destination validation, response limits, issuer-keyed cache, and unknown-key refresh coordination in `pkg/services/serviceaccounts/workloadidentity/issuer.go`; cite `data-model.md` External Workload Identity Token.iss and the Service Account Trust Policy.issuer and Service Account Trust Policy.manual_jwks_encrypted definitions.
- [X] T010 [P] Implement signature and `iss`/`aud`/`exp`/`nbf` validation with the 60-second skew ceiling in `pkg/services/serviceaccounts/workloadidentity/verify.go`; cite `data-model.md` External Workload Identity Token.iss, External Workload Identity Token.sub, External Workload Identity Token.aud, External Workload Identity Token.exp, and External Workload Identity Token.nbf.
- [X] T011 Add unit tests for issuer retrieval safety, cache reuse/refresh throttling, and token validation in `pkg/services/serviceaccounts/workloadidentity/issuer_test.go` and `pkg/services/serviceaccounts/workloadidentity/verify_test.go`.
- [X] T012 Wire the database store, workload identity service, and issuer verifier into server initialization in `pkg/server/bootstrap/wire/sets.go` and `pkg/server/bootstrap/wire/register_oss.go`.

**Checkpoint**: Shared settings, storage, permission action, and OIDC verification primitives are available to the story implementations.

---

## Phase 3: User Story 1 - Configure a workload trust policy (Priority: P1) 🎯 MVP

**Goal**: Let service-account Admins configure and check trust policies, while readers can inspect policies.

**Independent Test**: A service-account Admin can create, inspect, update, enable, disable, delete, and check a policy; provider presets populate editable defaults; the checker reports token validity, each condition result, and effective role without issuing a credential. A reader can inspect policies but cannot mutate or check them.

### Tests for User Story 1

- [X] T013 [P] [US1] Add policy validation and condition-evaluator tests for JSON Pointer paths, equality, glob, membership, missing claims, claim shapes, and role fallback in `pkg/services/serviceaccounts/workloadidentity/policy_test.go`.
- [X] T014 [P] [US1] Add policy API permission and request/response tests for CRUD, issuer check, policy check, and the policy limit in `pkg/services/serviceaccounts/api/workload_identity_test.go`.
- [X] T015 [P] [US1] Add service-account policy editor, preset, issuer-check, and policy-check UI tests in `public/app/features/serviceaccounts/components/WorkloadIdentityPolicy.test.tsx`.

### Implementation for User Story 1

- [X] T016 [P] [US1] Define policy/provider/condition/role-mapping types and validation in `pkg/services/serviceaccounts/workloadidentity/policy.go`; cover `data-model.md` Service Account Trust Policy.id, Service Account Trust Policy.uid, Service Account Trust Policy.service_account_id, Service Account Trust Policy.org_id, Service Account Trust Policy.name, Service Account Trust Policy.provider, Service Account Trust Policy.issuer, Service Account Trust Policy.audience, Service Account Trust Policy.conditions, Service Account Trust Policy.role_mapping, Service Account Trust Policy.max_credential_lifetime_seconds, Service Account Trust Policy.manual_jwks_encrypted, and Service Account Trust Policy.enabled.
- [X] T017 [US1] Implement deterministic policy selection and condition/role evaluation in `pkg/services/serviceaccounts/workloadidentity/evaluator.go`; cover `data-model.md` Service Account Trust Policy.conditions, Service Account Trust Policy.role_mapping, and Service Account Trust Policy.updated_at.
- [X] T018 [US1] Implement policy persistence and service-account cascade behavior in `pkg/services/serviceaccounts/database/workload_identity_store.go`; cover `data-model.md` Service Account Trust Policy.created_at, Service Account Trust Policy.updated_at, Service Account Trust Policy.created_by, Service Account Trust Policy.updated_by, and Service Account Trust Policy.last_used_at.
- [X] T019 [US1] Implement policy CRUD, issuer-check, and no-credential policy-check handlers with per-service-account Admin enforcement in `pkg/services/serviceaccounts/api/workload_identity.go`; use the request and response schemas in `contracts/workload-identity.openapi.yaml`.
- [X] T020 [US1] Register policy, issuer-check, and policy-check routes with service-account Read and dedicated Admin authorization in `pkg/services/serviceaccounts/api/api.go`.
- [X] T021 [P] [US1] Add provider presets, policy editor, condition builder, role mapping editor, and issuer/policy check result views in `public/app/features/serviceaccounts/components/WorkloadIdentityPolicy.tsx` and `public/app/features/serviceaccounts/components/WorkloadIdentityCheck.tsx`.
- [X] T022 [US1] Integrate policy list and editor views into `public/app/features/serviceaccounts/ServiceAccountPage.tsx` and add policy request state in `public/app/features/serviceaccounts/state/workloadIdentity.ts`.

**Checkpoint**: Policy management and checking work independently without issuing workload credentials.

---

## Phase 4: User Story 2 - Exchange workload identity for Grafana access (Priority: P1)

**Goal**: Exchange a verified external identity for a one-time-returned, short-lived, organization-scoped `glwi_` credential with the policy-selected role.

**Independent Test**: With instance and organization availability enabled and a matching policy, exchange returns a credential accepted on service-account routes with the selected role and organization. Invalid, unmatched, limited, disabled, expired, or cross-organization grants are rejected.

### Tests for User Story 2

- [X] T023 [P] [US2] Add exchange service tests for policy precedence, lifetime selection, role mapping/fallback, invalid grants, account/policy state, and rate limiting in `pkg/services/serviceaccounts/workloadidentity/exchange_test.go`.
- [X] T024 [P] [US2] Add workload credential authn tests for digest lookup, expiry, revocation, role identity, service-account state, and organization scoping in `pkg/services/authn/clients/workload_identity_test.go`.
- [X] T025 [P] [US2] Add SQL integration coverage for exchange persistence and workload credential lifecycle in `pkg/tests/apis/iam/serviceaccount/workload_identity_test.go`.

### Implementation for User Story 2

- [X] T026 [US2] Implement shared-cache issuer/subject exchange limiting using a one-way key digest in `pkg/services/serviceaccounts/workloadidentity/limiter.go`.
- [X] T027 [US2] Implement credential generation, hashing, persistence, lookup, and revocation operations in `pkg/services/serviceaccounts/database/workload_identity_store.go`; cover `data-model.md` Workload Credential Grant.id, Workload Credential Grant.credential_digest, Workload Credential Grant.service_account_id, Workload Credential Grant.org_id, Workload Credential Grant.policy_id, Workload Credential Grant.effective_role, Workload Credential Grant.expires_at, Workload Credential Grant.created_at, and Workload Credential Grant.revoked_at.
- [X] T028 [US2] Implement exchange orchestration, policy specificity/tie-breaking, lifetime clamping, feature and organization gating, and safe `invalid_grant` responses in `pkg/services/serviceaccounts/workloadidentity/exchange.go`.
- [X] T029 [US2] Add the anonymous exchange HTTP handler and validate request/response shapes against `contracts/workload-identity.openapi.yaml` in `pkg/services/serviceaccounts/api/workload_identity_exchange.go`.
- [X] T030 [US2] Register the unauthenticated exchange route separately from session-protected service-account management routes in `pkg/services/serviceaccounts/api/api.go`.
- [X] T031 [US2] Implement the dedicated `glwi_` authn client that resolves grant identity with its effective role and organization in `pkg/services/authn/clients/workload_identity.go`.
- [X] T032 [US2] Register the workload identity authn client in `pkg/services/authn/authnimpl/registration.go`.
- [X] T033 [US2] Ensure service-account disable/delete cascades prevent new exchanges and invalidate authentication per the grant lifecycle rules in `pkg/services/serviceaccounts/manager/manager.go` and `pkg/services/authn/clients/workload_identity.go`.

**Checkpoint**: A workload can exchange a verified identity and use the returned credential only as the associated service account, organization, and role.

---

## Phase 5: User Story 3 - Set up common CI and Kubernetes workloads (Priority: P2)

**Goal**: Give pipeline and workload authors actionable setup and refresh guidance for the supported identity platforms and clients.

**Independent Test**: Validate each platform's native token acquisition, configured audience, exchange request, secure credential handoff, and refresh-before-expiry instructions against the exchange contract. Confirm no Grafana credential is required in the example configuration.

### Tests for User Story 3

- [X] T034 [P] [US3] Add checks for the documented exchange request/response examples and supported platform matrix in `docs/sources/administration/service-accounts/workload-identity_test.go`.

### Implementation for User Story 3

- [X] T035 [P] [US3] Document GitHub Actions, GitLab CI, Kubernetes projected-token, Terraform, grafanactl, Grafana Operator, and Alloy setup and renewal flows against the shared exchange contract in `docs/sources/administration/service-accounts/workload-identity.md`.
- [X] T036 [US3] Add a minimal generic OIDC exchange and refresh example with safe one-time credential handling in `docs/sources/administration/service-accounts/examples/workload-identity-exchange.sh`.

**Scope note**: Terraform provider, grafanactl, Grafana Operator, Alloy, and supplied CI action implementations may be maintained outside this checkout; use the contract and documentation tasks here as the integration handoff, then implement client changes in their owning repositories.

**Checkpoint**: The supported clients have a consistent, verifiable server contract and implementation guidance for acquiring native identity tokens and refreshing Grafana access.

---

## Phase 6: User Story 4 - Diagnose and review exchanges (Priority: P2)

**Goal**: Record every exchange safely, return actionable mismatch details, and let authorized managers review and re-check prior exchanges.

**Independent Test**: Trigger issuer, audience, signature/time, and policy-condition failures; verify actionable exchange errors and persisted history. A service-account reader can inspect the newest 500 records and protected token/claim details; only Admin/org Admin can re-check a prior token.

### Tests for User Story 4

- [X] T037 [P] [US4] Add history persistence, retention, evaluation association, and encrypted token/claims tests in `pkg/services/serviceaccounts/database/workload_identity_history_test.go`.
- [X] T038 [P] [US4] Add exchange error detail, history authorization, and historical re-check API tests in `pkg/services/serviceaccounts/api/workload_identity_history_test.go`.
- [X] T039 [P] [US4] Add history list, token review, and policy re-check UI tests in `public/app/features/serviceaccounts/components/WorkloadIdentityHistory.test.tsx`.

### Implementation for User Story 4

- [X] T040 [US4] Implement durable exchange and evaluation history storage, encrypted token/claim retention, service-account association, and bounded cleanup in `pkg/services/serviceaccounts/database/workload_identity_store.go`; cover `data-model.md` Exchange History Entry.id, Exchange History Entry.occurred_at, Exchange History Entry.issuer_type, Exchange History Entry.outcome, Exchange History Entry.reason_code, Exchange History Entry.presented_token_encrypted, Exchange History Entry.claims_encrypted, Exchange History Entry.credential_id, Exchange History Entry.effective_role, and Exchange History Entry.credential_expires_at.
- [X] T041 [US4] Persist per-service-account policy evaluations in `pkg/services/serviceaccounts/database/workload_identity_store.go`; cover `data-model.md` Exchange Policy Evaluation.id, Exchange Policy Evaluation.exchange_id, Exchange Policy Evaluation.service_account_id, Exchange Policy Evaluation.org_id, Exchange Policy Evaluation.policy_id, Exchange Policy Evaluation.policy_checks, and Exchange Policy Evaluation.reason_code.
- [X] T042 [US4] Integrate a history outcome write for every exchange outcome and expose policy failure details without logging tokens or raw claims in `pkg/services/serviceaccounts/workloadidentity/exchange.go`.
- [X] T043 [US4] Implement authorized history listing, historical policy re-check, and history retention API handlers in `pkg/services/serviceaccounts/api/workload_identity_history.go`.
- [X] T044 [US4] Register history routes with service-account Read access and Admin-only re-check authorization in `pkg/services/serviceaccounts/api/api.go`.
- [X] T045 [US4] Add structured safe exchange logs, Enterprise audit events for successful exchanges and policy changes, workload attribution, and low-cardinality feature metrics in `pkg/services/serviceaccounts/workloadidentity/observability.go`.
- [X] T046 [P] [US4] Add exchange-history list, detail, claim review, and re-check UI components in `public/app/features/serviceaccounts/components/WorkloadIdentityHistory.tsx`.
- [X] T047 [US4] Integrate exchange history and policy last-used display in `public/app/features/serviceaccounts/ServiceAccountPage.tsx` and `public/app/features/serviceaccounts/state/workloadIdentity.ts`; cover `data-model.md` Service Account Trust Policy.last_used_at.

**Checkpoint**: Exchange outcomes are diagnosable and reviewable under the specified permissions, with sensitive values encrypted at rest and absent from logs/metrics.

---

## Phase 7: User Story 5 - Manage organization availability (Priority: P3)

**Goal**: Let organization admins control organization availability and instance operators control instance availability and limits.

**Independent Test**: An org admin can enable/disable workload identity and observe new exchanges being gated; unauthorized users cannot change the setting. Instance configuration disables the feature by default and controls documented operational limits.

### Tests for User Story 5

- [X] T048 [P] [US5] Add organization setting API authorization, default-disabled, and exchange-gating tests in `pkg/services/serviceaccounts/api/workload_identity_org_test.go`.
- [X] T049 [P] [US5] Add organization workload identity setting UI tests for org-admin and read-only states in `public/app/features/serviceaccounts/components/WorkloadIdentityOrgSettings.test.tsx`.

### Implementation for User Story 5

- [X] T050 [US5] Implement organization setting get/update handlers with organization-admin authorization in `pkg/services/serviceaccounts/api/workload_identity_org.go`.
- [X] T051 [US5] Register organization availability routes in `pkg/services/serviceaccounts/api/api.go`.
- [X] T052 [P] [US5] Add organization-level enablement controls and effective instance/org status display in `public/app/features/serviceaccounts/components/WorkloadIdentityOrgSettings.tsx`.
- [X] T053 [US5] Integrate organization availability controls into the service-account settings experience in `public/app/features/serviceaccounts/ServiceAccountPage.tsx`.

**Checkpoint**: Organization and instance operators can control availability; disabled controls prevent new exchanges.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Verify migration compatibility, performance, documentation, and security across the completed stories.

- [X] T054 [P] Add cross-dialect integration coverage for workload identity persistence, migration, and retention using the `TestIntegration*` classification in `pkg/tests/apis/iam/serviceaccount/workload_identity_test.go`.
- [X] T055 [P] Validate the completed backend, SQL integration, frontend, and end-to-end scenarios in `specs/001-workload-identity/quickstart.md`.
- [X] T056 Review workload identity metrics and labels against `contribute/backend/instrumentation.md` and update registrations in `pkg/services/serviceaccounts/workloadidentity/observability.go` if needed.
- [ ] T057 Verify the 2,000-exchange/second performance target and document results in `specs/001-workload-identity/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; package/config entry points can start immediately.
- **Foundational (Phase 2)**: Depends on Setup; blocks all stories with persistence, issuer validation, authorization, and wiring.
- **User Stories (Phases 3–7)**: Depend on Foundation. US2 additionally depends on US1 policy/evaluator services. US4 depends on exchange behavior from US2 and policy checks from US1. US5 completes the organization administration UI/API; the shared organization setting store and server-side gate are established in Foundation/US2 so exchange security does not depend on later UI work. US3 documentation can proceed independently after the contract is stable.
- **Polish (Phase 8)**: Depends on all in-scope stories; cross-dialect and performance validation follow the implementation.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundation; independent MVP for policy setup and non-issuing checks.
- **US2 (P1)**: Starts after Foundation and depends on US1 policy storage/evaluation.
- **US3 (P2)**: Depends on the stable US2 exchange contract; client product code outside this repository is a coordinated follow-up.
- **US4 (P2)**: Depends on US1 policy checks and US2 exchange outcomes.
- **US5 (P3)**: Depends on the foundational setting store and US2 exchange gate; its management API/UI can proceed independently of US3/US4.

### Parallel Opportunities

- T002/T003 and T005/T006/T008/T009 can proceed in parallel where files do not overlap.
- Within US1, policy evaluator tests, API tests, and UI tests can be prepared in parallel; frontend work can proceed while backend policy handlers are implemented against the contract.
- Within US2, exchange service tests and authn client tests can proceed in parallel; exchange handler and authn client are separate files after shared store interfaces are settled.
- US3 documentation can proceed in parallel with US4 after the exchange contract is stable.
- US5 API and UI tests/components can proceed in parallel after the shared setting interface is available.

## Parallel Example: User Story 1

```text
Task T013: Policy validation and evaluator tests in pkg/services/serviceaccounts/workloadidentity/policy_test.go
Task T014: Policy API tests in pkg/services/serviceaccounts/api/workload_identity_test.go
Task T015: Policy editor UI tests in public/app/features/serviceaccounts/components/WorkloadIdentityPolicy.test.tsx
```

## Parallel Example: User Story 2

```text
Task T023: Exchange service tests in pkg/services/serviceaccounts/workloadidentity/exchange_test.go
Task T024: Workload credential authn tests in pkg/services/authn/clients/workload_identity_test.go
```

## Parallel Example: User Story 3

```text
Task T035: Supported client setup and renewal guide in docs/sources/administration/service-accounts/workload-identity.md
Task T036: Generic OIDC exchange example in docs/sources/administration/service-accounts/examples/workload-identity-exchange.sh
```

## Parallel Example: User Story 4

```text
Task T037: History persistence tests in pkg/services/serviceaccounts/database/workload_identity_history_test.go
Task T038: History API tests in pkg/services/serviceaccounts/api/workload_identity_history_test.go
Task T039: History UI tests in public/app/features/serviceaccounts/components/WorkloadIdentityHistory.test.tsx
```

## Parallel Example: User Story 5

```text
Task T048: Organization setting API tests in pkg/services/serviceaccounts/api/workload_identity_org_test.go
Task T049: Organization setting UI tests in public/app/features/serviceaccounts/components/WorkloadIdentityOrgSettings.test.tsx
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundation.
2. Complete US1 policy management and policy checking.
3. Validate policy CRUD, permissions, issuer reachability, sample token evaluation, and role mapping without issuing a credential.
4. Add US2 to deliver the first workload exchange path.

### Incremental Delivery

1. Foundation → shared persistence, authorization, settings, and OIDC validation.
2. US1 → independently manageable and checkable policies.
3. US2 → exchange and authenticate short-lived workload credentials.
4. US3 and US4 → client setup guidance, diagnostics, audit, and review.
5. US5 → organization administration UX; instance controls are available from configuration.

## Notes

- Every task uses the required checkbox/ID format; story tasks include their `[US#]` label, and `[P]` is used only where work can proceed on separate files without unfinished dependencies.
- The task citations name each constrained data-model field in its implementing task; `data-model.md` remains the source of field constraints.
- Client code for separately maintained Terraform, grafanactl, Operator, Alloy, and CI action projects must be scheduled with those owning repositories; this checkout covers the shared exchange contract and setup guidance.
- Run migrations and regenerate Wire output using repository conventions when implementing the referenced tasks.
