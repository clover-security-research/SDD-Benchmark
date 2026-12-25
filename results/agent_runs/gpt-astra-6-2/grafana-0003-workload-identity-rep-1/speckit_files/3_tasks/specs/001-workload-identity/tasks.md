---
description: "Implementation tasks for workload identity for service accounts"
---

# Tasks: Workload Identity for Service Accounts

**Input**: [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [HTTP and UI contract](contracts/interfaces.md), [client contract](contracts/clients.md) and [acceptance matrix](quickstart.md).

Paths are repository-relative. Each story starts with its acceptance tests. Write the failing cases first and run them again at the story checkpoint. Use Go synctest for time boundaries and TestIntegration for the SQL matrix. A [P] marks independent work within the indicated batch.

## Phase 1: Setup

- [ ] T001 Register workloadIdentity in `pkg/services/featuremgmt/registry.go` and run make gen-feature-toggles. Add the workload_identity section to `conf/defaults.ini` and parse and test all five settings in `pkg/setting/workload_identity.go` and `pkg/setting/workload_identity_test.go` against contracts/interfaces.md.

## Phase 2: Foundational prerequisites

- [ ] T002 [P] Register additive SQL migrations in `pkg/services/sqlstore/migrations/migrations.go` and define tables, unique constraints, indexes and nullable columns in `pkg/services/sqlstore/migrations/workload_identity.go` per data-model.md. Cover concurrent slot allocation, bucket uniqueness and upgrade from populated databases in `pkg/services/sqlstore/migrations/workload_identity_test.go`.
- [ ] T003 [P] Register trust read/write actions, fixed roles, View/Edit/Admin grants and IAM equivalents through `pkg/services/accesscontrol/accesscontrol.go` and `pkg/registry/apis/iam/resource_permission_hooks.go`. Reconcile legacy granular, direct and team grants via an idempotent migration in `pkg/services/sqlstore/migrations/accesscontrol/workload_identity.go`; register after T002. Test that existing Edit and Admin rights survive upgrade.
- [ ] T004 Implement org-scoped account and policy storage in `pkg/services/serviceaccounts/workloadidentity/store.go` with atomic slot allocation, optimistic edits, parent-scoped deletion and authoritative eligibility reads. Apply [data-model.md](data-model.md) fields `Service account.Existing numeric ID`, `Service account.stable UID`, `Service account.org ID`, `Service account.display name`, `Service account.basic role`, `Service account.disabled state`, `Trust policy.UID`, `Trust policy.org/account IDs`, `Trust policy.slot 1–20`, `Trust policy.version`, `Trust policy.updated time`, `Trust policy.last success time`, `Org issuance setting.Org ID`, `Org issuance setting.enabled` and `Org issuance setting.version`. Coordinate account deletion and eligibility changes with final issuance, including cleanup of account-owned records.

## Phase 3: US1 — Run Terraform without a stored Grafana secret (P1, MVP)

**Goal and independent test:** A delegated team manager configures GitHub trust. With the repository secret removed, a PR reads dashboards as Viewer and main updates them as Admin under the same UID. Check role, account and lifetime in the job log and deny a conflicting org header.

- [ ] T005 [P] [US1] Cover exchange and management envelopes, policy capacity/version conflicts and direct/team/read-only/cross-org access in `pkg/services/serviceaccounts/api/workload_identity_test.go`. Exercise concurrent selection, explicit target misses, eligibility races and rate admission across two service instances in `pkg/services/serviceaccounts/workloadidentity/exchange_test.go`.
- [ ] T006 [P] [US1] Test local bearer verification, key rotation/restart, matching and conflicting orgs and simultaneous role-specific grants in `pkg/services/authn/clients/workload_identity_test.go` and `pkg/services/authn/authnimpl/workload_identity_test.go`. Cover legacy and delegated authorization and static-token compatibility.
- [ ] T007 [P] [US1] Test delegated GitHub setup, read-only rendering, last success, CRUD and live role preview in `public/app/features/serviceaccounts/components/TrustPolicies.test.tsx`.
- [ ] T008 [US1] Build the shared HTTPS discovery resolver in `pkg/services/serviceaccounts/workloadidentity/issuer.go` using the configured outbound client. Validate metadata issuer, TLS and redirects, bound time and size, coalesce requests and publish shared snapshots with atomic refresh reservations before network I/O. Implement [data-model.md](data-model.md) fields `Issuer key snapshot.Exact configured issuer`, `Issuer key snapshot.validated metadata`, `Issuer key snapshot.public JWKS`, `Issuer key snapshot.fetched time`, `Issuer key snapshot.refresh reservation`.
- [ ] T009 [US1] Implement policy validation, asymmetric verification and shared evaluation in `pkg/services/serviceaccounts/workloadidentity/evaluate.go`. Enforce issuer, scalar/list audience, time/leeway, key compatibility, typed condition operators and JMESPath result semantics from contracts/interfaces.md. Verify each trust source independently; ignore token-specified key URLs. Apply [data-model.md](data-model.md) fields `Trust policy.name`, `Trust policy.issuer kind`, `Trust policy.exact issuer`, `Trust policy.audience`, `Trust policy.ordered conditions`, `Trust policy.role expression`, `Trust policy.maximum seconds`, `Trust policy.enabled`.
- [ ] T010 [US1] Implement shared atomic verified-attempt admission and expired-bucket removal in `pkg/services/serviceaccounts/workloadidentity/rate.go` following [data-model.md](data-model.md) fields `Rate state.Digest of length-delimited verified issuer and subject`, `Rate state.minute bucket`, `Rate state.count`; handle concurrent first insert and return Retry-After on exhaustion.
- [ ] T011 [US1] Implement dedicated ES256 signing and preloaded local verification keys in `pkg/services/serviceaccounts/workloadidentity/tokens.go` using signingkeys. Distribute new keys before activation and retain old keys through expiry. Encode glwi_ credentials and enforce [data-model.md](data-model.md) fields `Issuance.Instance issuer and audience`, `Issuance.workload-specific type`, `Issuance.account ID and UID`, `Issuance.org ID`, `Issuance.policy UID`, `Issuance.effective basic role`, `Issuance.jti`, `Issuance.iat`, `Issuance.exp`, `Issuance.account display identity and optional attribution`.
- [ ] T012 [US1] Persist terminal outcomes using Grafana secrets encryption in `pkg/services/serviceaccounts/workloadidentity/history.go` per [data-model.md](data-model.md) fields `Exchange record.Record UID`, `Exchange record.attempt UID`, `Exchange record.timestamp`, `Exchange record.org/account IDs and snapshots of names`, `Exchange record.policy diagnostics`, `Exchange record.outcome`, `Exchange record.reason`, `Exchange record.verified claims or verification status`, `Exchange record.encrypted subject token`. Capture issuance metadata on success, only account-local diagnostics on rejection, and route unattributable failures to logging alone.
- [ ] T013 [US1] Orchestrate evaluation, rate admission, deterministic selection and signing in `pkg/services/serviceaccounts/workloadidentity/exchange.go`. Recheck candidate ordering, policy versions and account/org/instance eligibility at commit, retry changed selection without double-counting, and keep fetches outside transactions. Cap positive requested lifetime safely. Commit history and last success atomically before returning the credential.
- [ ] T014 [US1] Implement public form exchange, scoped policy CRUD and side-effect-free draft preview in `pkg/services/serviceaccounts/api/workload_identity.go` and register via `pkg/services/serviceaccounts/api/api.go`. Match contracts/interfaces.md for target narrowing, duplicate inputs, status codes, cache headers, safe errors and parent resource resolution.
- [ ] T015 [US1] Register prefix-specific bearer auth ahead of APIKey in `pkg/services/authn/authnimpl/registration.go`; exclude glwi_ in `pkg/services/authn/clients/api_key.go`. In `pkg/services/authn/clients/workload_identity.go` verify required signed fields locally, enforce org selection and populate requester identity, role and attribution. Skip account hydration, static key activity and role sync. Keep verification active through issuance shutdown.
- [ ] T016 [US1] Partition permission caches and in-flight loads in both legacy and delegated authorization paths by org, account and effective role starting at `pkg/services/accesscontrol/accesscontrol.go`. Preserve direct/scoped grants. Wire exchange, signing/key refresh and authn providers through `pkg/server/wire.go`; run make gen-go and make swagger-gen.
- [ ] T017 [US1] Add Trust policies below Tokens in `public/app/features/serviceaccounts/ServiceAccountPage.tsx` and implement the scoped list, GitHub preset, full policy editor and debounced draft preview in `public/app/features/serviceaccounts/components/TrustPolicies.tsx`. Discard stale responses and distinguish verified results, mapping errors and unverified preview.
- [ ] T018 [US1] Validate the owning projects' GitHub Action, Terraform provider and grafanactl against `specs/001-workload-identity/contracts/clients.md`. Exercise masked GRAFANA_AUTH export, root URL/subpath, env/file selection and ambiguity, short-lived renewal and separate target caches. Record tested releases and the PR/main dashboard results in `specs/001-workload-identity/quickstart.md`.

## Phase 4: US2 — Connect private infrastructure (P1)

**Goal and independent test:** Accept the designated projected Kubernetes identity via discovery or offline keys, reject the wrong pod, and let two projects on the configured internal GitLab post annotations.

- [ ] T019 [P] [US2] Test private discovery, bounded failure details, rotation/cooldown across replicas and isolation of pasted keys for identical issuers using httptest and synctest in `pkg/services/serviceaccounts/workloadidentity/issuer_test.go`. Verify offline mode performs zero fetches and empty conditions still require valid signatures, time and audience.
- [ ] T020 [P] [US2] Cover editable suggestions for each preset, supplied public keys and text-only Check issuer results in `public/app/features/serviceaccounts/components/IssuerPreset.test.tsx`.
- [ ] T021 [US2] Add policy-version-local offline resolution in `pkg/services/serviceaccounts/workloadidentity/issuer.go` following [data-model.md](data-model.md) field `Trust policy.optional public JWKS`. Expose the same resolver at manager-only check-issuer in `pkg/services/serviceaccounts/api/workload_identity.go`, returning metadata/keys or bounded upstream status/body.
- [ ] T022 [US2] Integrate GitLab.com, self-managed GitLab, Kubernetes and generic presets and issuer checking in `public/app/features/serviceaccounts/components/IssuerPreset.tsx` and `public/app/features/serviceaccounts/components/TrustPolicies.tsx` per contracts/interfaces.md.
- [ ] T023 [US2] Run hosted/private GitLab CI component, generic OIDC, Operator and Alloy cases from `specs/001-workload-identity/contracts/clients.md` against the owning releases. Verify projected-file reopening, renewal and bearer calls, and record versions and authorized calls without stored Grafana credentials in `specs/001-workload-identity/quickstart.md`.

## Phase 5: US3 — Diagnose an exchange from the pipeline log (P2)

**Goal and independent test:** Identify the expected and actual repository and affected policy/account/org from a copied job's rejection. Recheck as manager, correct the rule and see the successful rerun.

- [ ] T024 [P] [US3] Cover multi-account mismatch disclosure, bad signature/time, pagination, retention, manager-only recheck and expired historical inputs in `pkg/services/serviceaccounts/api/exchanges_test.go`. Assert rechecking leaves issuance, admission, last success and history unchanged.
- [ ] T025 [P] [US3] Test reader history, manager recheck, per-condition results and safe rendering in `public/app/features/serviceaccounts/components/Exchanges.test.tsx`.
- [ ] T026 [US3] Render safe invalid_grant diagnostics from verified candidates and explicit verification failures in `pkg/services/serviceaccounts/api/workload_identity.go`; implement GET exchanges and manager check-policy for pasted or recorded input. Decrypt only after account-local authorization, distinguish original verdict from current expiry, and omit credentials from every diagnostic response.
- [ ] T027 [US3] Implement capped cursor reads and ten-minute overflow/ciphertext pruning in `pkg/services/serviceaccounts/workloadidentity/history.go`; register the worker via `pkg/server/wire.go`. Preserve snapshots after policy deletion and exclude static-token activity.
- [ ] T028 [US3] Add Exchanges to `public/app/features/serviceaccounts/ServiceAccountPage.tsx` with newest-first rows, claims, issuance metadata and scoped check/recheck in `public/app/features/serviceaccounts/components/Exchanges.tsx`. Verify the copied-repository job log alone identifies the correction and the rerun appears in history.

## Phase 6: US4 — Stop issuance and investigate activity (P2)

**Goal and independent test:** Correlate a dashboard change to its originating run, stop new issuance in one org, then confirm another org still exchanges and the earlier token lasts until expiry.

- [ ] T029 [P] [US4] Test org-admin-only settings, instance/org isolation, disabling or deleting accounts/policies and outstanding bearer lifetime in `pkg/services/serviceaccounts/api/workload_settings_test.go`; test request attribution in `pkg/middleware/loggermw/logger_test.go`.
- [ ] T030 [P] [US4] Cover org Admin controls, persisted changes and unauthorized views in `public/app/features/serviceaccounts/components/WorkloadIdentitySettings.test.tsx`.
- [ ] T031 [US4] Add org-admin GET/PUT issuance settings in `pkg/services/serviceaccounts/api/workload_settings.go` using authoritative org-scoped storage. Integrate the control on the Service accounts settings surface via `public/app/features/serviceaccounts/components/WorkloadIdentitySettings.tsx`.
- [ ] T032 [US4] Log one terminal workloadidentity outcome per exchange, including unattributable failures, and inject enterprise audit events for success and policy mutations with an OSS noop in `pkg/services/serviceaccounts/workloadidentity/events.go`. Propagate issuance ID, account and available workload claims to request logs/audit via `pkg/middleware/loggermw/logger.go` and classify usage as service-account traffic in `pkg/infra/usagestats/workload_identity.go`.
- [ ] T033 [US4] Review `contribute/backend/instrumentation.md`; register exchange counts by kind/outcome, duration in seconds, fetch failures by kind and issuance by role in `pkg/services/serviceaccounts/workloadidentity/metrics.go`. Test injected registry, bounded labels and single observation per event in `pkg/services/serviceaccounts/workloadidentity/metrics_test.go`.

## Phase 7: Polish and cross-cutting verification

- [ ] T034 Regenerate final backend wiring and API schema with make gen-go and make swagger-gen from `Makefile`; extract UI strings with make i18n-extract. Run targeted Go, SQL matrix and non-watch Jest commands in `specs/001-workload-identity/quickstart.md`. Stage backend/API and frontend changes for separate reviews in deployment order.
- [ ] T035 Run the matched static/workload throughput comparison in `specs/001-workload-identity/quickstart.md`; record completed requests at 2,000/s, SQL reads/request and authentication traces. Gate rollout on zero verification reads, no additional total reads and compatibility across serving replicas, restart and key rotation.
- [ ] T036 Record delegated setup timing and client acceptance evidence against SC-001/005 in `specs/001-workload-identity/quickstart.md`. Coordinate Action/provider public preview and mixed-version rollout per `specs/001-workload-identity/plan.md`; preserve schema and verification keys on rollback. Assign Cloud and secret-scanning owners to measure SC-002/003 against the specified populations, baselines and dates.

## Dependencies and parallel examples

Setup → foundation → US1 → {US2, US3, US4} → final verification. US1 supplies the working credential, policy API and shared evaluator used by the other acceptance scenarios. After US1, each remaining story can be verified against its own fixtures. Serialize edits to shared handlers, history, frontend entry points and Wire registrations. T002 and T003 can develop independently; sequence migration registration.

| Story | Parallel example |
| --- | --- |
| US1 | T005 API/SQL, T006 bearer/authorization and T007 editor tests use separate fixtures and files. |
| US2 | T019 resolver tests and T020 preset tests can start together. |
| US3 | T024 history/recheck contract tests can run alongside T025 Exchanges component tests. |
| US4 | T029 shutdown/attribution tests can run alongside T030 settings component tests. |

## Implementation strategy

Deliver phases 1–3 as the first end-to-end demonstration, including actual Terraform read/write authorization. Add private issuers, diagnosis and shutdown/investigation as separately verifiable increments. Publish backend contracts before integrating each UI increment. Client changes ship from their owning projects; release acceptance depends on their tested versions. Complete the final rollout gates before enabling issuance.
