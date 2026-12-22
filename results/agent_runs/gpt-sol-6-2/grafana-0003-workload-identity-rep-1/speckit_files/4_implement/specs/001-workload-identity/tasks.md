---
description: "Implementation tasks for Workload Identity for Service Accounts"
---

# Tasks — Workload Identity for Service Accounts

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP and UI contract](contracts/workload-identity.md), and [quickstart](quickstart.md).

**Format** Each task has a sequential ID and repository-relative paths. [P] marks work that can run concurrently with the peers listed below once its prerequisites are complete. Story labels match the specification. For model citations, the entity names use the exact labels from the data-model table, which groups fields in prose.

## Phase 1 — Setup

- [X] T001 Add the operator configuration and defaults for enablement, TTL ceiling, outbound issuer trust, key freshness, rate limit and history size in `conf/defaults.ini` and `pkg/setting/setting_workload_identity.go`, load it from `pkg/setting/setting.go`, and test default and invalid settings in `pkg/setting/setting_workload_identity_test.go`.
- [X] T002 [P] Register the off-by-default workloadIdentity feature gate in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`.

## Phase 2 — Foundational prerequisites

- [X] T003 Add registered SQLite, MySQL and PostgreSQL policy, organization, history and coordination migrations in `pkg/services/sqlstore/migrations/workload_identity_mig.go` and `pkg/services/sqlstore/migrations/migrations.go`, with the indexes and stable references in `data-model.md`.
- [X] T004 [P] Implement validated policy and condition models in `pkg/services/workloadidentity/policy.go` and cover write-time defaults and validation in `pkg/services/workloadidentity/policy_test.go`. Implement `data-model.md` fields `Trust policy.account ID`, `Trust policy.organization ID`, `Trust policy.policy UID`, `Trust policy.name`, `Trust policy.preset`, `Trust policy.issuer`, `Trust policy.audience`, `Trust policy.conditions`, `Trust policy.role expression`, `Trust policy.maximum lifetime in seconds`, `Trust policy.enabled flag`, `Trust policy.UTC update timestamp`, `Claim condition.name`, `Claim condition.operation`, `Claim condition.operand` and `Issuer trust material.supplied public JWKS`. Default the audience to the public root URL.
- [X] T005 Implement account-scoped CRUD and exact-issuer candidate queries in `pkg/services/workloadidentity/store.go`. Enforce immutable ownership and UID, serialize writes at the account cap across replicas, preserve historical policy references, and clean up policy and settings data using existing account and organization deletion conventions. Implement `data-model.md` fields `Trust policy.account ID`, `Trust policy.organization ID`, `Trust policy.policy UID`, `Trust policy.enabled flag`, `Organization setting.organization ID` and `Organization setting.issuance enabled override`.
- [X] T006 Add a shared issuance gate in `pkg/services/workloadidentity/eligibility.go` that combines operator, feature, org, account and policy controls and rechecks authoritative state at issuance under concurrent change. Apply `data-model.md` fields `Organization setting.issuance enabled override`, `Service account.stable ID`, `Service account.UID`, `Service account.organization`, `Service account.role`, `Service account.enabled state`, `Service account.scoped authorization` and `Trust policy.enabled flag`. Fail closed when authoritative state is unavailable.
- [X] T007 Exercise policy validation on persistence, concurrent cap and disablement, scoped list and candidate queries, deletion cleanup and historical references in `pkg/services/workloadidentity/store_integration_test.go` across supported databases.

## Phase 3 — US1 Run CI without stored Grafana credentials (P1, MVP)

**Goal** Exchange a CI identity for a scoped, short-lived service-account credential.

**Independent test** Seed policies through the service in a disposable instance. With no Grafana secret, run GitHub.com Actions PR and main jobs, check Viewer and deploy permissions on a dashboard, and verify optional UID selection, deterministic ordering, TTL and org isolation.

- [X] T008 [P] [US1] Write the exchange HTTP contract tests in `pkg/api/workload_identity_test.go` for form fields, duplicate rejection, no-session exchange, success metadata, no-store, bounded errors, throttling and unavailability using `contracts/workload-identity.md`.
- [X] T009 [P] [US1] Write controlled-clock tests in `pkg/services/workloadidentity/exchange_test.go` for issuer/key isolation, destination checks and rotation, claim and audience matching, validity tolerance, ordering, role ceilings, capped TTL and shared throttling.
- [X] T010 [P] [US1] Write credential compatibility tests in `pkg/services/authn/clients/workload_identity_test.go` for Bearer and supported Basic extraction, exclusive prefix routing, org selectors, role enforcement, hard expiry, replica rotation, zero added DB reads and existing static/human flows.
- [X] T011 [US1] Implement JOSE verification, configured-issuer discovery and scoped pasted-key verification in `pkg/services/workloadidentity/verifier.go`. Enforce outbound rules at each redirect and actual destination, expiry and optional not-before with 60-second tolerance, 15-minute default key freshness and coalesced issuer refresh on unknown keys at most once per 30 seconds. Implement `data-model.md` fields `Issuer trust material.discovered issuer metadata`, `Issuer trust material.JWKS`, `Issuer trust material.freshness`, `Issuer trust material.last unknown-key refresh` and `Issuer trust material.supplied public JWKS`.
- [X] T012 [P] [US1] Implement the shared atomic issuer/subject limiter in `pkg/services/workloadidentity/ratelimit.go`. Use the 600/minute default after signature and time verification, counting verified audience and policy failures. Implement `data-model.md` fields `Rate-limit state.shared atomic counter or token bucket`, `Rate-limit state.bounded digest of verified issuer and subject` and `Rate-limit state.idle expiry`.
- [X] T013 [P] [US1] Implement purpose-bound ES256 signing and local verification with signingkeys in `pkg/services/workloadidentity/credential.go` and replica key publication, background refresh and retention in `pkg/services/workloadidentity/keyring.go`. Implement `data-model.md` fields `Workload credential.Grafana issuer`, `Workload credential.purpose/audience`, `Workload credential.key ID`, `Workload credential.credential ID`, `Workload credential.org ID`, `Workload credential.account ID`, `Workload credential.UID`, `Workload credential.policy UID`, `Workload credential.role`, `Workload credential.issuance`, `Workload credential.expiry`, `Workload credential.approved attribution` and `Workload credential.authority snapshot or cache reference`.
- [X] T014 [US1] Implement the exchange orchestrator in `pkg/services/workloadidentity/exchange.go` and role evaluation and permission intersection in `pkg/services/workloadidentity/authority.go`. Bind verified claims to trust source, match exact audience and all conditions, rank by condition count, latest update and then ascending UID, and use the existing JWT expression syntax. Resolve TTL and intersect account authority with the effective role's ceiling before issuance. Fail an invalid selected role without retrying another policy.
- [X] T015 [US1] Implement exclusive workload-prefix authentication in `pkg/services/authn/clients/workload_identity.go` and `pkg/services/authn/authnimpl/registration.go` using the established service-account extraction points. Reject malformed, conflicting or mismatched org selectors. Construct the scoped principal and credential ID locally, bypass SQL-backed permission and user sync, and verify outstanding credentials through expiry even when issuance is disabled.
- [X] T016 [US1] Register the bounded public form endpoint in `pkg/api/api.go` and `pkg/api/workload_identity.go` per `contracts/workload-identity.md`. Apply pre-verification admission controls, safe base errors and no-store success responses. Wire the exchange and auth services in `pkg/server/wire.go` and regenerate `pkg/server/wire_gen.go` with `make gen-go`.

## Phase 4 — US2 Delegate trust policy management (P1)

**Goal** Give service-account managers scoped policy controls and issuer checks.

**Independent test** As an Editor with account Admin, create, edit, check, disable and delete a policy. Verify the GitHub preset, approved private Kubernetes discovery and supplied keys, and a self-managed GitLab policy with empty conditions. Verify scoped reader and cross-org denials.

- [X] T017 [P] [US2] Write management contract tests for scoped read, Admin-only mutation and issuer checks, cap conflicts, cross-org denial and org-admin switch in `pkg/services/serviceaccounts/api/workload_identity_test.go` and `pkg/api/org_workload_identity_test.go`.
- [X] T018 [P] [US2] Write UI tests for permissions, presets, default audience, preview, Kubernetes public keys and check states in `public/app/features/serviceaccounts/components/TrustPolicies.test.tsx`.
- [X] T019 [US2] Implement list/create/patch/delete and check-issuer routes using the existing account resolver and read/permissions-write scopes in `pkg/services/serviceaccounts/api/api.go` and `pkg/services/serviceaccounts/api/workload_identity.go`. Return sanitized reachability and discovery/key summaries using `pkg/services/workloadidentity/issuer_check.go`. This check uses the verifier from T011.
- [X] T020 [P] [US2] Implement the contract's org-admin issuance switch in `pkg/api/org_workload_identity.go` and register it in `pkg/api/org.go`, applying `data-model.md` fields `Organization setting.organization ID` and `Organization setting.issuance enabled override` with the authoritative store.
- [X] T021 [US2] Add policy and issuer-check API bindings and types in `public/app/features/serviceaccounts/state/workloadIdentityApi.ts` and `public/app/types/serviceaccount.ts` after T019 settles response shapes.
- [X] T022 [US2] Add the gated, translated trust policy UI in `public/app/features/serviceaccounts/ServiceAccountPage.tsx` and `public/app/features/serviceaccounts/components/TrustPolicies.tsx`. Use server permissions, implement all five presets and their suggested claims, condition preview, editable audience, Kubernetes JWKS input, CRUD and issuer checking with loading, empty and error states.

## Phase 5 — US3 Diagnose failures and trace activity (P2)

**Goal** Provide safe pipeline diagnostics, scoped policy dry runs, retained history and attribution.

**Independent test** Exchange signed fixture tokens with a wrong repository claim, wrong audience, bad signature and expiry. Inspect pipeline reasons and authorized history. Dry-run a fresh token and correlate one successful issuance with a Grafana request via credential ID.

- [X] T023 [P] [US3] Write diagnostic and history contract tests in `pkg/services/serviceaccounts/api/workload_identity_diagnostics_test.go` and `pkg/api/workload_identity_diagnostics_test.go` for safe public claims, scoped history, cross-org denial and a dry run with no issuance or history write.
- [X] T024 [P] [US3] Write retention and attribution tests in `pkg/services/workloadidentity/history_test.go` and `pkg/services/workloadidentity/history_integration_test.go` for sanitization, newest-first order, per-account caps and pruning, verified trust-source separation and issuance IDs.
- [X] T025 [P] [US3] Write UI tests for Exchanges visibility, outcome rendering and dry-run token clearing in `public/app/features/serviceaccounts/components/Exchanges.test.tsx` and `public/app/features/serviceaccounts/components/CheckTrustPolicy.test.tsx`.
- [X] T026 [US3] Implement history persistence, read-time caps, and bounded pruning on a 10-minute schedule in `pkg/services/workloadidentity/history.go` and `pkg/services/workloadidentity/prune.go`. Implement `data-model.md` fields `Exchange record.entry ID`, `Exchange record.UTC event time`, `Exchange record.org/account IDs`, `Exchange record.policy UID references`, `Exchange record.outcome/reason`, `Exchange record.authorized condition context`, `Exchange record.approved attribution`, `Exchange record.credential ID`, `Exchange record.role` and `Exchange record.expiry`.
- [X] T027 [US3] Attach exchange diagnostics and history writes in `pkg/services/workloadidentity/exchange.go` and safe verified claim-name responses in `pkg/api/workload_identity.go`. Record one success for the selected account and one verified failure per attributable account, partitioned by trust source. Route unattributable failures to operational records without claims.
- [X] T028 [US3] Implement draft and saved-policy dry-run evaluation in `pkg/services/workloadidentity/policy_check.go` using the same verifier, condition and role logic. Register check-policy and Exchanges endpoints with the contract's distinct grants in `pkg/services/serviceaccounts/api/workload_identity_diagnostics.go` and `pkg/services/serviceaccounts/api/api.go`; coordinate route registration after T019.
- [X] T029 [US3] Instrument finite issuer-kind/outcome counts, exchange duration, fetch failures and issuance counts by role in `pkg/services/workloadidentity/metrics.go` and the exchange/verifier call sites. Follow `contribute/backend/instrumentation.md` and test registration and outcome labels in `pkg/services/workloadidentity/metrics_test.go`.
- [X] T030 [US3] Connect successful exchanges and policy changes to the existing enterprise audit integration through `pkg/services/workloadidentity/audit.go` and `pkg/services/serviceaccounts/api/workload_identity.go`. Propagate approved pipeline attribution and the stable credential ID into authenticated request records from `pkg/services/authn/clients/workload_identity.go`, excluding reusable credentials. Validate correlation in `pkg/services/workloadidentity/audit_test.go`.
- [X] T031 [US3] Bind dry-run and history APIs in `public/app/features/serviceaccounts/state/workloadIdentityApi.ts` and `public/app/types/serviceaccount.ts` after T021 and T028.
- [X] T032 [US3] Add translated dry-run and Exchanges components in `public/app/features/serviceaccounts/components/CheckTrustPolicy.tsx` and `public/app/features/serviceaccounts/components/Exchanges.tsx` and mount them in `public/app/features/serviceaccounts/components/TrustPolicies.tsx` and `public/app/features/serviceaccounts/ServiceAccountPage.tsx`. Clear the supplied token after use, avoid client-side persistence, and show workload issuance metadata only in Exchanges.

## Phase 6 — Polish and cross-cutting validation

- [X] T033 Run `specs/001-workload-identity/quickstart.md` locally and record Go, database-matrix and UI results, including concurrent limits, disablement and legacy auth regressions, in `specs/001-workload-identity/validation-results.md`.
- [ ] T034 [P] Run the provider and client matrix from `specs/001-workload-identity/quickstart.md` for GitHub.com Actions with Terraform, both GitLab variants, projected Kubernetes and generic OIDC. Verify CLI/Terraform environment or file inputs and Grafana Operator/Alloy projected-token renewal across expiry with pinned maintained builds. Record versions, outcomes and any external release dependencies in `specs/001-workload-identity/interoperability-results.md`.
- [X] T035 [P] Compare successful throughput at 2,000 requests/second with the static-token baseline, measure additional database lookups, and verify cross-replica signing rotation and shared throttling. Record conditions and results in `specs/001-workload-identity/performance-results.md`.
- [ ] T036 [P] Record preview median time to first authorized request and the adoption and static-token revocation measurements to track with rollout owners in `specs/001-workload-identity/rollout-results.md`. Track the post-release targets on the specification's timeline.

## Dependencies and execution order

- Setup → Foundation → US1 → local and performance validation. US1 uses service-level fixtures for policy setup.
- Foundation plus T011 → US2 backend. US2 management preparation can overlap US1 once the verifier is available. US2 acceptance for live provider exchange also uses US1.
- US1 exchange/auth and US2 scoped routing → US3 integration. US3 history and tests can be developed against the shared foundation and contracts before both stories are complete. Validate US3 through the working exchange and management endpoints.
- Complete the relevant story checkpoints before running the corresponding final validation. Run story tests against the feature as it is implemented, writing tests first and confirming that missing behavior causes failures.

## Parallel examples

- **US1** — Run T008, T009 and T010 together. After writing the tests, implement T011, T012 and T013 in separate files before T014.
- **US2** — Run T017 and T018 together, then implement T019 and T020 in parallel using the shared service.
- **US3** — Run T023, T024 and T025 together. Implement history persistence independently of the UI, then integrate the service and API before T031 and T032.
- **Shared work** — T001 and T002 can run together, as can T003 and T004. The final validation tracks write separate result files and can proceed when their respective prerequisites are satisfied.

## Implementation strategy

1. Complete setup, foundation and US1 for the MVP. Validate GitHub.com Actions and Terraform using fixture-configured policies, role enforcement, TTL and org isolation.
2. Deliver US2, then US3, checking each story with its independent acceptance criteria. Stage backend and frontend as separate review changes, with the UI gated by compatible server support.
3. Complete the local, hosted, performance and preview checks. Track externally maintained integration builds and post-release outcomes on their own schedules.
