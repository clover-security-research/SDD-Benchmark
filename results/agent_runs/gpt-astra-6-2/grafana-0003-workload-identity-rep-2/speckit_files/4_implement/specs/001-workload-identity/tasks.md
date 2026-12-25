---
description: "Implementation tasks for service-account workload identity"
---

# Tasks: Workload Identity for Service Accounts

Use [plan.md](plan.md) for architecture, [spec.md](spec.md) for acceptance scenarios, [research.md](research.md) for trust and concurrency decisions, and [quickstart.md](quickstart.md) for runtime validation. Paths below are repository-relative. Field references use the record and field labels in [data-model.md](data-model.md). Within each story, write the indicated tests first and demonstrate the missing behavior. A [P] pair may run together once its prerequisites are met.

## Phase 1 — Setup

- [X] T001 [P] Register workloadIdentity in pkg/services/featuremgmt/registry.go and run make gen-feature-toggles.
- [X] T002 [P] Add default-off enablement, maximum lifetime, discovery TTL, rate and retention settings in conf/defaults.ini and pkg/setting/workload_identity.go. Load them at startup, reject nonpositive limits and test defaults and overrides in pkg/setting/workload_identity_test.go.

## Phase 2 — Shared foundation

- [X] T003 Register portable policy, preference, history, quota and refresh coordination migrations in pkg/services/sqlstore/migrations/workload_identity.go and pkg/services/sqlstore/migrations/migrations.go. Implement ownership, indexes and uniqueness from data-model.md for Trust policy.account ID, Trust policy.org ID, Org preference.Org ID, Account exchange history.Attempt ID and Rate window.minute bucket. Exercise migration and rollback-on-transaction-failure behavior across the SQL matrix in pkg/services/serviceaccounts/database/workload_identity_test.go.
- [X] T004 Define typed policy input, validation, defaults and persisted metadata in pkg/services/serviceaccounts/workloadidentity/policy.go per data-model.md fields Trust policy.Stable UID, Trust policy.account ID, Trust policy.org ID, Trust policy.display name, Trust policy.preset kind, Trust policy.exact issuer, Trust policy.audience, Trust policy.condition array, Trust policy.optional public Kubernetes JWKS, Trust policy.optional role expression, Trust policy.max seconds, Trust policy.enabled, Trust policy.created/updated UTC, Condition.Claim name, Condition.operator and Condition.scalar pattern or nonempty string list. Compile role expressions on save and validate operands and duplicate conditions.
- [X] T005 Extend View/Admin action sets, org-admin grants and action definitions for serviceaccounts.trustpolicies:read/write in pkg/services/accesscontrol/ossaccesscontrol/service_account.go and pkg/services/accesscontrol/accesscontrol.go. Expose scoped capability metadata for direct and team grants.
- [X] T006 Implement account-local attempt projection, encrypted storage, atomic success recording and deletion cleanup in pkg/services/serviceaccounts/database/workload_history.go using data-model.md fields Account exchange history.Attempt ID, Account exchange history.account ID and UID, Account exchange history.org, Account exchange history.time, Account exchange history.candidate checks and policy identifiers/names at attempt time, Account exchange history.outcome and reason, Account exchange history.protected claims and original presentation, Account exchange history.optional winning policy, Account exchange history.jti, Account exchange history.effective role and Account exchange history.expiry. Preserve attempt-time policy details after policy deletion.

## Phase 3 — US1 · Run Terraform without a stored Grafana secret (P1, MVP)

**Independent test.** A team-delegated Editor configures GitHub trust on one account. A PR reads as Viewer for 3600 seconds and cannot write. Main applies as Admin. Cross-org selectors fail.

- [X] T007 [P] [US1] Cover exchange forms, OAuth errors, no-store headers, disabled route, management CRUD, account/team scope and quota conflicts from contracts/http.md in pkg/services/serviceaccounts/api/workload_identity_test.go.
- [X] T008 [P] [US1] Test terminal prefix dispatch, cold replicas, org selector conflicts, mapped/explicit permissions and zero authentication SQL through legacy and namespace middleware in pkg/services/authn/authnimpl/workload_identity_test.go.
- [X] T009 [P] [US1] Exercise ranking, missing claims, multi-audience input, UID pinning, glob/list/equality, invalid and inherited roles, lifetime caps, signature/time boundaries and concurrent quota/issuance races in pkg/services/serviceaccounts/workloadidentity/exchange_test.go and pkg/services/serviceaccounts/database/exchange_test.go. Use synctest for time and TestIntegration cases for the database matrix.
- [ ] T010 [P] [US1] Test delegated editor and read-only controls, editable defaults, errors and live preview in public/app/features/serviceaccounts/TrustPolicies.test.tsx. Cover GitHub Action and Terraform preview behavior using the acceptance fixtures defined by specs/001-workload-identity/contracts/clients.md.
- [X] T011 [US1] Implement scoped CRUD, transactional account quota, candidate selection and mutation coordination in pkg/services/serviceaccounts/database/workload_policy.go. Serialize concurrent final-slot inserts, include disabled policies, derive ownership, and invalidate issuance snapshots on account/policy changes or org opt-out.
- [X] T012 [US1] Implement bounded, credential-free TLS fetch and issuer-bound go-jose verification in pkg/services/serviceaccounts/workloadidentity/issuer.go against data-model.md fields Platform presentation.Original compact ID token, Platform presentation.issuer, Platform presentation.subject, Platform presentation.string/string-array audience, Platform presentation.expiry, Platform presentation.optional nbf and Platform presentation.claims. Pin GitHub keys, validate destinations at dial and redirect, enforce algorithm/key compatibility and time leeway. Cache by issuer, coalesce misses and coordinate unknown-key refresh across replicas with one retry.
- [X] T013 [US1] Implement atomic quota charging and expired-window cleanup in pkg/services/serviceaccounts/database/workload_rate.go per data-model.md fields Rate window.Verified issuer/subject digest, Rate window.minute bucket, Rate window.counter and Rate window.expiry. Fail closed on store errors.
- [X] T014 [US1] Implement verified candidate evaluation and issuance in pkg/services/serviceaccounts/workloadidentity/exchange.go. Restrict by UID before matching, rank per data-model.md, evaluate the winner’s JMESPath role and resolve scoped permissions at exchange. Serialize eligibility/version revalidation with mutations, retry stale selection and commit success history before releasing the signed token.
- [X] T015 [US1] Implement signing and local verification in pkg/services/serviceaccounts/workloadidentity/token.go using Grafana signing keys and data-model.md fields Issued access token.glwi_ prefix plus signed envelope, Issued access token.token purpose, Issued access token.Grafana issuer/audience, Issued access token.org, Issued access token.numeric account ID and UID, Issued access token.effective basic role, Issued access token.policy UID, Issued access token.unique jti, Issued access token.iat/exp and Issued access token.optional run claims. Bind login/display and authorization snapshot or immutable digest. Distribute keys and large snapshots before replica readiness and retain through outstanding expiry.
- [X] T016 [US1] Reserve the prefix in pkg/services/authn/authnimpl/service.go and implement pkg/services/authn/clients/workload_identity.go. Authenticate locally, enforce every header/query/namespace selector, bypass database-backed auth hooks and prevent fallback even alongside a valid session.
- [X] T017 [US1] Register gated sessionless exchange and account-scoped management CRUD in pkg/services/serviceaccounts/api/workload_identity.go per contracts/http.md. Enforce parent-scoped authorization, bounded singleton form fields, distinct OAuth errors and 429 Retry-After. Wire providers and handlers in pkg/server/wire.go and regenerate with make gen-go.
- [X] T018 [US1] Add RTK Query calls and access action types in public/app/features/serviceaccounts/state/workloadIdentityApi.ts and public/app/types/accessControl.ts. Mount Trust policies in public/app/features/serviceaccounts/ServiceAccountPage.tsx and implement GitHub preset, CRUD, enable/disable, live condition preview, empty-trust summary, audience, role and lifetime in public/app/features/serviceaccounts/TrustPolicies.tsx.
- [ ] T019 [US1] Validate the owning projects’ GitHub Action and Terraform releases against specs/001-workload-identity/contracts/clients.md. Exercise exact audience, masked GRAFANA_AUTH export, success summary, env/file sources, coalesced refresh, rotation and expired-source errors, then run the PR/main Terraform checkpoint in specs/001-workload-identity/quickstart.md.

## Phase 4 — US2 · Connect a private cluster or internal CI fleet (P1)

**Independent test.** Use a projected token online and offline. Only the configured pod subject succeeds. Two self-managed GitLab projects can post annotations under an unconditional policy.

- [X] T020 [P] [US2] Test Check issuer results and failures, hosted and discovered keys, restricted private egress, issuer mismatch, offline policy-key isolation and no offline network I/O in pkg/services/serviceaccounts/workloadidentity/discovery_test.go using contracts/http.md.
- [X] T021 [P] [US2] Test preset suggestions, custom issuer, optional pasted public keys, safe metadata/status/body display and unconditional trust preview in public/app/features/serviceaccounts/IssuerEditor.test.tsx.
- [X] T022 [US2] Extend pkg/services/serviceaccounts/workloadidentity/issuer.go for pinned GitLab.com keys, exact-issuer discovery and advertised JWKS for configured issuers, and offline Kubernetes keys scoped to policy revision. Implement the write-scoped draft Check issuer route using that same resolver in pkg/services/serviceaccounts/api/workload_identity.go.
- [X] T023 [US2] Integrate GitLab.com, self-managed GitLab, Kubernetes and generic OIDC presets plus Check issuer in public/app/features/serviceaccounts/IssuerEditor.tsx and public/app/features/serviceaccounts/TrustPolicies.tsx per FR-002 and FR-014.
- [ ] T024 [US2] Exercise hosted, generic, private, disconnected and two-project jobs per specs/001-workload-identity/quickstart.md. Validate downstream GitLab job id_tokens, grafanactl env/file refresh and Operator/Alloy projected-file replacement against specs/001-workload-identity/contracts/clients.md in the owning projects.

## Phase 5 — US3 · Diagnose a failed run (P2)

**Independent test.** Rename a repository, identify the correction from the job log, recheck the stored attempt as manager, edit the condition and exchange successfully.

- [X] T025 [P] [US3] Test verified multi-account diagnostics, unverified failures, scoped cursor reads, protected presentations and dry-run side effects for both check inputs in pkg/services/serviceaccounts/api/workload_diagnostics_test.go against contracts/http.md.
- [X] T026 [P] [US3] Test manager recheck, read-only history, missing claims, expired presentations and safe rendering in public/app/features/serviceaccounts/Exchanges.test.tsx.
- [X] T027 [US3] Generate bounded sanitized invalid_grant details and persist verified candidate-local failure projections in pkg/services/serviceaccounts/workloadidentity/diagnostics.go and connect to exchange.go in that directory. Include expected/actual failures, policy/account names and org ID/name only within verified trust contexts.
- [X] T028 [US3] Implement newest-first retention-bounded cursor reads and scoped check endpoints in pkg/services/serviceaccounts/api/workload_diagnostics.go. Require exactly one pasted token or local exchange ID, restrict decryption to managers, reverify against current time and policy, and return per-check results and mapped role without issuance, quota or history side effects.
- [X] T029 [US3] Add Exchanges and Check policy to public/app/features/serviceaccounts/ServiceAccountPage.tsx and public/app/features/serviceaccounts/Exchanges.tsx. Show sanitized history and check results, accept either check input and support correcting the policy and rerunning the job.

## Phase 6 — US4 · Trace and stop exchanges (P2)

**Independent test.** Correlate a request to a run and issued token, disable its policy, then opt out one of two orgs. Only affected new exchanges stop. Existing tokens expire normally.

- [X] T030 [P] [US4] Test admin-only settings, policy/account disable and deletion, opt-out races across replicas, continued bearer validity, history pruning and static Tokens isolation in pkg/services/serviceaccounts/api/workload_lifecycle_test.go against contracts/http.md.
- [X] T031 [P] [US4] Test Settings route precedence and admin visibility in public/app/routes/routes.test.tsx and public/app/features/serviceaccounts/WorkloadIdentitySettings.test.tsx.
- [X] T032 [US4] Implement org preference updates in pkg/services/serviceaccounts/database/workload_preferences.go per data-model.md fields Org preference.Org ID, Org preference.enabled and Org preference.updated time. Register literal settings GET/PUT ahead of account routes in pkg/services/serviceaccounts/api/api.go and apply effective gates in the issuance transaction.
- [X] T033 [US4] Implement ten-minute history pruning in pkg/services/serviceaccounts/workloadidentity/pruner.go, register the worker in pkg/server/wire.go and regenerate Wire. Test retention between sweeps and cleanup after account deletion with clock-controlled tests.
- [X] T034 [US4] Register bounded metrics per contribute/backend/instrumentation.md in pkg/services/serviceaccounts/workloadidentity/metrics.go. Instrument exchange counts/duration, fetch failures and issued roles. Emit one sanitized workloadidentity log per attempt including unattributable failures and enterprise audit events for success and policy mutations via pkg/services/serviceaccounts/workloadidentity/events.go.
- [X] T035 [US4] Propagate signed repository, ref, run ID, project path, pipeline ID, subject and jti into request completion logs in pkg/middleware/loggermw/logger.go. Verify trace correlation, metric dimensions, audit delivery and credential redaction in pkg/services/serviceaccounts/workloadidentity/events_test.go.
- [X] T036 [US4] Implement the org admin opt-out control in public/app/features/serviceaccounts/WorkloadIdentitySettings.tsx, link it from ServiceAccountsListPage.tsx in the same directory and register Settings before the dynamic account route in public/app/routes/routes.tsx. Show winning token ID, role and expiry in public/app/features/serviceaccounts/Exchanges.tsx.

## Phase 7 — Polish and cross-cutting validation

- [ ] T037 [P] Execute the pinned Go, SQL matrix, frontend Jest and browser journeys in specs/001-workload-identity/quickstart.md. Include feature-off, static tokens, human login, enterprise permissions, management scopes and all issuer families.
- [ ] T038 [P] Run the two-replica 2,000 requests/s comparison in specs/001-workload-identity/quickstart.md. Measure authentication SQL independently, exercise cold replicas, key rotation and realistic large grants through proxy limits, and require static-equivalent authorization with zero workload-auth reads.
- [ ] T039 Validate timed manager setup and unaided renamed-repository diagnosis in specs/001-workload-identity/quickstart.md. Use specs/001-workload-identity/plan.md for preview client readiness, Cloud and GA milestones, issuance rollback and aggregate SC-002/SC-003 follow-up against their specified denominators and baselines.

## Dependencies and parallel execution

Setup → foundation → US1 exchange/authentication → US2, US3 and US4 → final validation. The latter three use the US1 contract and can be validated separately. US4’s history UI integration follows US3’s Exchanges page. Sequence edits to common API, Wire and React files. Keep backend and frontend changes in separate PRs and ship each backend contract before its UI.

| Story | Parallel example |
| --- | --- |
| US1 | T007–T010 cover separate API, auth, evaluator/storage and UI suites. |
| US2 | T020 and T021 exercise issuer resolution and editor behavior separately. |
| US3 | T025 and T026 cover diagnostic access and the manager’s UI separately. |
| US4 | T030 and T031 cover backend lifecycle and route visibility separately. |

## Implementation strategy

Deliver phases 1–3 as the GitHub/Terraform MVP behind the instance gates. Validate the PR/main journey before extending issuer support. Deliver US2 for private workloads, US3 for diagnosis and US4 for administration. Validate each increment using its independent test. Coordinate consumer changes and releases in their owning projects against the shared client contract.

## Implementation verification

The OSS implementation and its tests are in this working tree. Open boxes include tasks with partial acceptance evidence.

- Two local HTTPS Grafana replicas sharing PostgreSQL accepted signed Kubernetes presentations with offline keys. The pull-request mapping returned Viewer with 30 permissions. The main-branch mapping returned Admin with 173 permissions, including dashboard writes. Both replicas authorized dashboard searches.
- A Chromium session signed into Grafana and displayed the saved trust policy and its exchange history. All 60 service-account and route Jest tests passed. The short service-account and authentication Go suites passed. Targeted storage and exchange tests ran with SQLite, PostgreSQL and MySQL.
- Two replicas received 4,000 dashboard search requests per credential type with matching Viewer roles and 48 client connections. At an offered 2,000 requests/s, all responses were HTTP 200. End-to-end throughput was 315 requests/s with static credentials and 919 with workload credentials. Separate authentication-dispatch tests measured zero database calls for legacy and namespace request paths. Key-rotation tests verified both generations on a second replica and carried 2,001 dashboard scopes in a bearer under 4 KiB. The live comparison did not establish the fleet throughput target.
- Downstream release checks need the owning Action, Terraform provider, GitLab, grafanactl, Operator and Alloy job environments. Enterprise audit deployment, representative-manager timings, unaided pipeline-author diagnosis and rollout/adoption milestones require external participants or deployments.
