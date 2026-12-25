# Tasks: Workload Identity for Service Accounts

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [HTTP contract](contracts/http.md) and [validation guide](quickstart.md).

## Format and paths

Paths start at repository root. [P] marks independent work within a batch. Story labels follow spec order. For the prose table in [data-model.md](data-model.md), citations use the record name before the dot and a camelCase field after it. Grouped fields are expanded individually. Apply the entire cited row and its validation and transition rules.

## Phase 1: Setup

- [X] T001 [P] Register the disabled workloadIdentity flag in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`.
- [X] T002 [P] Add workload_identity defaults to `conf/defaults.ini` and parse and validate enablement, retention, discovery TTL, lifetime ceiling and subject quota in `pkg/setting/workload_identity.go` using plan.md defaults.
- [X] T003 [P] Trace the scoped Admin bundle in `pkg/services/accesscontrol/ossaccesscontrol/service_account.go` and bearer dispatch in `pkg/services/authn/authnimpl/service.go` to identify guard and terminal dispatch insertion points per research.md.

## Phase 2: Foundational prerequisites

- [X] T004 Define domain records and transactional store interfaces in `pkg/services/serviceaccounts/workloadidentity/model.go` covering all eight data-model.md rows, separating private evidence and signing material from response types.
- [X] T005 [P] Register additive portable tables, uniqueness constraints and indexes for all model rows in `pkg/services/sqlstore/migrations/workload_identity.go` and `pkg/services/sqlstore/migrations/migrations.go` using UTC integers and JSON text.
- [X] T006 [P] Implement both instance gates, active-org account resolution, scoped Read and full effective Admin checks including team grants and org Admin in `pkg/services/serviceaccounts/api/access.go`. Reuse these for capability metadata and every protected operation.
- [X] T007 Implement participation reads and atomic generation changes in `pkg/services/serviceaccounts/database/eligibility.go` and hook account lifecycle transactions and removal cleanup in `pkg/services/serviceaccounts/database/store.go` per data-model.md (Participation.orgId, Participation.participating, Participation.updatedAt, Participation.actor, Coordination.eligibilityGeneration).
- [X] T008 Implement encrypted rotating key storage in `pkg/services/serviceaccounts/database/signing.go` and fleet publication, activation barrier, startup preload and retirement in `pkg/services/serviceaccounts/workloadidentity/keys.go` per data-model.md (Signing material.kid, Signing material.encryptedPrivateKey, Signing material.publicJwk, Signing material.activationTime, Signing material.retirementTime, Signing material.latestGrantExpiry).

**Checkpoint** Schema, guards, eligibility transactions and local key readiness are available before any issuance.

## Phase 3: User Story 1 - Deploy from a trusted repository (P1, MVP)

**Goal** Let a team-delegated manager configure GitHub Actions and use role-specific grants without a Grafana secret.

**Independent test** Follow quickstart.md First job with a PR, main and another repository. Verify one-hour read-only Viewer, Admin dashboard writes, unchanged stored role and an actionable repository denial.

### Tests

- [X] T009 [P] [US1] Cover policy CRUD, capabilities, revision and capacity conflicts, issuer check and RFC 8693 form, status, cache headers, response and error cases from contracts/http.md in `pkg/services/serviceaccounts/api/workload_identity_test.go`.
- [X] T010 [P] [US1] Use signed fixtures and synctest in `pkg/services/serviceaccounts/workloadidentity/exchange_test.go` for JOSE failures, skew, refresh cooldown, condition operators, absent claims, ties, invalid mappings, lifetime bounds, renewal and isolated quota at attempt 601.
- [X] T011 [P] [US1] Add TestIntegration cases in `pkg/services/serviceaccounts/database/workload_identity_test.go` for concurrent creates at 19, disabled slots, deletion reuse, shared refresh and quota, history rollback and concurrent key rotation.
- [X] T012 [P] [US1] Verify cold and warm zero SQL reads including hooks, terminal rejection, strict expiry, restart, concurrent roles, independent grants and unchanged human and static authentication in `pkg/services/authn/authnimpl/workload_identity_test.go`.
- [X] T013 [P] [US1] Exercise delegated GitHub setup, defaults, unrestricted warning, validation, condition previews and CRUD in `public/app/features/serviceaccounts/ServiceAccountPage.test.tsx` with React Testing Library.

### Implementation

- [X] T014 [US1] Implement policy defaults, validation, anchored glob parsing and JMESPath compilation in `pkg/services/serviceaccounts/workloadidentity/policy.go` per data-model.md (Trust policy.name, Trust policy.enabled, Trust policy.issuerKind, Trust policy.issuerUrl, Trust policy.audience, Trust policy.conditions, Trust policy.conditions.claim, Trust policy.conditions.operator, Trust policy.conditions.value, Trust policy.roleExpression, Trust policy.maxSeconds).
- [X] T015 [US1] Implement scoped CRUD, transactional slot retries, revision checks, toggles and generation bumps in `pkg/services/serviceaccounts/database/policies.go` per data-model.md (Trust policy.uid, Trust policy.orgId, Trust policy.accountId, Trust policy.slot, Trust policy.creator, Trust policy.createdAt, Trust policy.updatedAt, Trust policy.revision).
- [X] T016 [US1] Implement active candidate snapshots, unique target resolution without fallback, issuer lookup across participating orgs and locked winner revalidation in `pkg/services/serviceaccounts/database/candidates.go`.
- [X] T017 [US1] Implement shared cache, refresh coalescing, cooldown, atomic subject quota and stale state cleanup in `pkg/services/serviceaccounts/database/coordination.go` per data-model.md (Coordination.issuer, Coordination.discoveryResult, Coordination.fetchedAt, Coordination.refreshLease, Coordination.hashedIssuerSubject, Coordination.minuteBucket, Coordination.count).
- [X] T018 [US1] Implement exact-issuer HTTPS discovery and JWKS retrieval in `pkg/services/serviceaccounts/workloadidentity/discovery.go` with Grafana outbound controls on DNS and redirects, deadlines, size limits, no caller credentials and one coordinated unknown-kid refresh of both documents.
- [X] T019 [US1] Verify bounded go-jose/v4 RS256 and ES256 inputs by configured trust source in `pkg/services/serviceaccounts/workloadidentity/verify.go` per data-model.md (Platform identity.compactJws, Platform identity.keyId, Platform identity.issuer, Platform identity.subject, Platform identity.audience, Platform identity.exp, Platform identity.nbf, Platform identity.claims). Ignore token URLs and apply plan.md skew.
- [X] T020 [US1] Implement verified issuer, audience and condition comparisons, deterministic ranking and winner-only role evaluation with inheritance and fail-closed errors in `pkg/services/serviceaccounts/workloadidentity/evaluate.go`. Return every verified mismatch and explicit missing values for contracts/http.md.
- [X] T021 [US1] Resolve role-replaced permission snapshots retaining independent grants in `pkg/services/accesscontrol/workload_identity.go`. Isolate caches by org, account and effective role without mutating the account.
- [X] T022 [US1] Implement glwi_ signing, minimum lifetime, fresh issuance and strict local verification in `pkg/services/serviceaccounts/workloadidentity/grant.go` per data-model.md (Grant.type, Grant.issuer, Grant.audience, Grant.keyId, Grant.jti, Grant.iat, Grant.exp, Grant.accountId, Grant.accountUid, Grant.accountName, Grant.orgId, Grant.orgName, Grant.policyUid, Grant.effectiveRole, Grant.permissions, Grant.attribution).
- [X] T023 [US1] Persist winner successes and distinct attributable account failures with sanitized projections and separately encrypted originals via Grafana secrets in `pkg/services/serviceaccounts/database/history.go` per data-model.md (Exchange.attemptUid, Exchange.accountId, Exchange.orgId, Exchange.timestamp, Exchange.policyUid, Exchange.policyName, Exchange.outcome, Exchange.reason, Exchange.claims, Exchange.candidateChecks, Exchange.evidenceReference, Exchange.jti, Exchange.role, Exchange.expiration, Evidence.id, Evidence.exchange, Evidence.orgId, Evidence.accountId, Evidence.encryptedSubjectToken).
- [X] T024 [US1] Orchestrate snapshot, verification outside locks, authenticated quota before matching, bounded generation retries without double charging, signing and atomic history and key-expiry commit in `pkg/services/serviceaccounts/workloadidentity/exchange.go`. Release only committed grants and log all outcomes by attempt ID without secrets.
- [X] T025 [US1] Build service-account Identity, OrgRoles and Permissions from local verification in `pkg/services/authn/clients/workload_identity.go`. Enforce organization headers before overrides, skip SQL enrichment and preserve usage accounting through original expiry.
- [X] T026 [US1] Register exclusive terminal glwi_ dispatch in `pkg/services/authn/authnimpl/registration.go` and `pkg/services/authn/authnimpl/service.go`, excluding the prefix from generic matching in `pkg/services/authn/clients/api_key.go`.
- [X] T027 [US1] Implement guarded policy routes and check-issuer in `pkg/services/serviceaccounts/api/policies.go` and sessionless bounded form exchange in `pkg/services/serviceaccounts/api/exchange.go` per contracts/http.md. Apply separate ingress limiting, safe diagnostics, no-store headers and all specified status mappings.
- [X] T028 [US1] Register routes in `pkg/services/serviceaccounts/api/api.go`, wire providers and key lifecycle in `pkg/server/wire.go` and run `make gen-go`. Keep verification active when issuance stops.
- [X] T029 [US1] Add typed RTK Query policy and issuer endpoints with account-scoped invalidation in `public/app/features/serviceaccounts/state/workloadIdentityApi.ts`.
- [X] T030 [US1] Mount translated policy summaries below Tokens in `public/app/features/serviceaccounts/ServiceAccountPage.tsx` and implement accessible GitHub presets, condition operators, warning, role and duration inputs, issuer results, capability-aware CRUD and conflict handling in `public/app/features/serviceaccounts/components/TrustPolicies.tsx`. Keep grants out of Tokens.

**Checkpoint** Demonstrate the GitHub job and renewal before adding other issuer presets.

## Phase 4: User Story 2 - Trust internal workloads (P1)

**Goal** Support private discovery, offline Kubernetes and hosted or custom issuers.

**Independent test** Run the exact pod subject online and offline, reject wrong subjects and audiences, then post annotations from two internal GitLab projects while rejecting another issuer. Include hosted GitLab and generic OIDC fixtures.

### Tests

- [X] T031 [P] [US2] Test check-issuer diagnostics, permitted private hosts, blocked redirects, manual key validation, offline verification and isolation between same-issuer policies in `pkg/services/serviceaccounts/api/issuer_test.go`.
- [X] T032 [P] [US2] Cover preset switching, suggestions, public key input and unrestricted GitLab warnings in `public/app/features/serviceaccounts/components/TrustPolicies.test.tsx`.

### Implementation

- [X] T033 [US2] Implement Kubernetes-only public key validation and policy-local offline verification and issuer checks in `pkg/services/serviceaccounts/workloadidentity/manual.go`, `pkg/services/serviceaccounts/workloadidentity/policy.go` and `pkg/services/serviceaccounts/workloadidentity/verify.go` per data-model.md (Trust policy.publicJwks). Preserve operator-permitted private discovery for online modes.
- [X] T034 [US2] Extend `public/app/features/serviceaccounts/components/TrustPolicies.tsx` and `public/app/features/serviceaccounts/state/workloadIdentityApi.ts` with GitLab.com, custom GitLab, Kubernetes and generic OIDC presets, plan.md suggestions, manual JWKS and sanitized local or upstream check results.

**Checkpoint** Confirm manual mode makes no outbound calls.

## Phase 5: User Story 3 - Control access across organizations (P1)

**Goal** Give org admins participation control while enforcing separate account grants.

**Independent test** Target two overlapping orgs, reject conflicting headers and ambiguous targets, opt one out and restore it. Verify readers can inspect policies and history but cannot change or check policies.

### Tests

- [X] T035 [P] [US3] Test org GET/PUT, both gates, scoped history cursors, direct and team Admin, Editor and reader restrictions in `pkg/services/serviceaccounts/api/participation_test.go`.
- [X] T036 [P] [US3] Race opt-out and policy or account disablement and deletion against issuance in `pkg/services/serviceaccounts/database/eligibility_test.go` using TestIntegration cases. Verify unaffected orgs, no fallback and existing grants through expiry.
- [X] T037 [P] [US3] Test admin-only restoration and scoped read-only presentation in `public/app/features/serviceaccounts/ServiceAccountsListPage.test.tsx` and `public/app/features/serviceaccounts/components/Exchanges.test.tsx`.

### Implementation

- [X] T038 [US3] Implement current-org admin participation GET/PUT with restoration during opt-out and gated setup in `pkg/services/serviceaccounts/api/participation.go` and register in `pkg/services/serviceaccounts/api/api.go`.
- [X] T039 [US3] Implement retention-bounded newest-first reads with scoped opaque cursors in `pkg/services/serviceaccounts/database/history.go` and the protected GET exchanges route in `pkg/services/serviceaccounts/api/history.go` and `pkg/services/serviceaccounts/api/api.go`. Preserve deleted policy labels.
- [X] T040 [US3] Add org-scoped participation and history queries and invalidation in `public/app/features/serviceaccounts/state/workloadIdentityApi.ts` and admin settings in `public/app/features/serviceaccounts/ServiceAccountsListPage.tsx`.
- [X] T041 [US3] Mount reader-visible paginated Exchanges in `public/app/features/serviceaccounts/ServiceAccountPage.tsx` and `public/app/features/serviceaccounts/components/Exchanges.tsx`. Respect account capabilities and clear prior org data on context changes.

**Checkpoint** Verify separate grants and zero successful cross-org requests.

## Phase 6: User Story 4 - Explain and investigate exchanges (P2)

**Goal** Diagnose failures and trace deployments without exposing credentials.

**Independent test** Rename a repository, diagnose from job output, simulate a corrected draft before and after expiry, then rerun and correlate the grant and request with the pipeline.

### Tests

- [X] T042 [P] [US4] Test check-policy input exclusivity, scope, redaction, every comparison, expired simulation, invalid signatures and absence of quota or issuance effects in `pkg/services/serviceaccounts/api/check_policy_test.go`.
- [X] T043 [P] [US4] Cover 501 entries, immediate visibility bounds, ten-minute evidence pruning, outcome logs, audit events and bounded metric counts in `pkg/services/serviceaccounts/workloadidentity/history_test.go` using synctest and store doubles.
- [X] T044 [P] [US4] Test manager-only pasted and historical simulations, accessible errors and grant details in `public/app/features/serviceaccounts/components/CheckPolicy.test.tsx`.

### Implementation

- [X] T045 [US4] Add scoped evidence retrieval and transactional excess-row and evidence deletion in `pkg/services/serviceaccounts/database/history.go`. Schedule ten-minute cleanup in `pkg/services/serviceaccounts/workloadidentity/cleanup.go` and register with `pkg/server/wire.go`.
- [X] T046 [US4] Reverify pasted or decrypted historical input against drafts in `pkg/services/serviceaccounts/workloadidentity/check.go`, reuse the evaluator without quota or issuance, flag expired simulations and suppress role results on invalid signatures. Register manager POST check-policy in `pkg/services/serviceaccounts/api/check_policy.go` and `pkg/services/serviceaccounts/api/api.go`.
- [X] T047 [US4] Add the check mutation in `public/app/features/serviceaccounts/state/workloadIdentityApi.ts`, connect `public/app/features/serviceaccounts/components/Exchanges.tsx` and `public/app/features/serviceaccounts/components/TrustPolicies.tsx` to `public/app/features/serviceaccounts/components/CheckPolicy.tsx` and show sanitized claims, reasons, grant identifiers, roles, expiry and per-check results without retaining pasted tokens.
- [X] T048 [US4] Read `contribute/backend/instrumentation.md` then register the four plan.md collectors once via promauto.With(reg) in `pkg/services/serviceaccounts/workloadidentity/metrics.go`. Instrument all exchange exits including early HTTP failures and issuer fetch failures in `pkg/services/serviceaccounts/api/exchange.go` and `pkg/services/serviceaccounts/workloadidentity/discovery.go`, with bounded labels and unknown fallback.
- [X] T049 [US4] Inject Enterprise audit callbacks with OSS no-op in `pkg/services/serviceaccounts/workloadidentity/audit.go` and `pkg/server/wire.go` for committed grants and policy changes. Propagate verified repository, ref, run_id, project_path, pipeline_id and sub to request logging through `pkg/middleware/loggermw/workload_identity.go`.

**Checkpoint** Correlate sanitized job output, history, server logs and audit events without raw tokens.

## Phase 7: Polish & cross-cutting concerns

- [X] T050 [P] Regenerate Wire and API documentation with `make gen-go` and `make swagger-gen`, review `pkg/server/wire_gen.go` and run the Go suites and SQLite, PostgreSQL and MySQL matrix in `specs/001-workload-identity/quickstart.md`.
- [X] T051 [P] Extract translations with `make i18n-extract`, run typecheck and non-watch Jest per `specs/001-workload-identity/quickstart.md` and verify keyboard navigation and errors in `public/app/features/serviceaccounts/ServiceAccountPage.tsx`.
- [ ] T052 Validate proposed fields in `specs/001-workload-identity/contracts/http.md` with Action, Terraform, grafanactl, GitLab, Operator and Alloy fixtures. Exercise environment, file and projected identity renewal without external client changes.
- [X] T053 Run fleet trials in `specs/001-workload-identity/quickstart.md` at 2,000 requests/s against static baseline. Block rollout for oversized untruncated grants, any auth SQL reads, increased failures or SQL per request, or cross-org successes.
- [ ] T054 Record usability and diagnosis trial results and schedule SC-002 and SC-003 reporting per `specs/001-workload-identity/quickstart.md`. Verify migration and verifier deployment precedes issuance and rehearse stop-issuance and expiry drain before verifier rollback per `specs/001-workload-identity/plan.md`.

## Dependencies & execution order

Setup → Foundation → US1 → {US2, US3} → US4 → Polish. US4 requires US3 history and US1 evaluation. US2 can proceed independently of US3 and is needed for complete issuer diagnostics. History capture starts in US1 and reader access lands in US3 to satisfy its independent test.

Run each story's tests first, confirm the expected failures, implement in listed order and rerun before its checkpoint. T005 and T006 can overlap after T004. Serialize edits to shared routes, Wire and RTK Query files. Run T050 and T051 together before client and fleet trials.

## Parallel examples

| Story | Independent tasks |
| --- | --- |
| US1 | T009–T013 across API, evaluator, SQL, authn and UI tests |
| US2 | T031 issuer fixtures alongside T032 form tests |
| US3 | T035 route tests, T036 lifecycle races and T037 UI tests |
| US4 | T042 simulation contract, T043 retention and telemetry, T044 UI tests |

## Implementation strategy

Deliver phases 1–3 as the GitHub MVP behind disabled defaults. Review backend and frontend changes separately. Add internal workloads and organization controls, then investigation and operational visibility. Use the full acceptance matrix before preview. Keep external client releases and long-term outcome measurements separate from implementation completion.
