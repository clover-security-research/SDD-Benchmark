# Tasks: Workload Identity for Service Accounts

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [HTTP and UI contracts](contracts/http.md) and [validation guide](quickstart.md).

Paths start at the repository root. [P] marks independent work within a batch. Write the specified acceptance tests first and confirm they fail for the expected reason. Keep backend and frontend changes in separate releases.

## Phase 1: Setup

- [X] T001 Confirm pinned tools, existing go-jose and JMESPath dependencies in go.mod and frontend scripts in package.json against specs/001-workload-identity/plan.md. Install with pnpm install --frozen-lockfile.
- [X] T002 [P] Register disabled workloadIdentity in pkg/services/featuremgmt/registry.go and run make gen-feature-toggles.
- [X] T003 [P] Add disabled workload_identity defaults to conf/defaults.ini and parse all four positive operator limits per plan in pkg/setting/setting.go with boundary coverage in pkg/setting/workload_identity_test.go.

## Phase 2: Foundational prerequisites

- [X] T004 [P] Register additive tables, unique slots and lookup, retention and lease indexes in pkg/services/sqlstore/migrations/workload_identity.go and pkg/services/sqlstore/migrations/migrations.go following data-model.md.
- [X] T005 [P] Define service types and storage interfaces in pkg/services/workloadidentity/model.go using data-model.md `Organization preference.orgID`, `Organization preference.enabled`, `Organization preference.revision` and data-model.md `Policy.UID`, `Policy.orgID`, `Policy.accountID`, `Policy.slot`, `Policy.name`, `Policy.enabled`, `Policy.preset`, `Policy.issuer`, `Policy.audience`, `Policy.public JWKS`, `Policy.ordered conditions`, `Policy.roleExpression`, `Policy.maxLifetimeSeconds`, `Policy.creatorID`, `Policy.createdAt`, `Policy.updatedAt`, `Policy.revision`.
- [X] T006 Implement shared instance gates, account resolution and scoped read versus explicit Admin checks including teams and org admins in pkg/services/serviceaccounts/api/workload_identity.go using pkg/services/accesscontrol/ossaccesscontrol/service_account.go. Expose effective capabilities and defaults to authorized UI callers.
- [X] T007 Provide service dependencies including primary SQL, secrets, clock, signingkeys and injectable audit sink in pkg/services/workloadidentity/service.go and pkg/server/wire.go. Run make gen-go.

**Checkpoint** Confirm migrations apply on all three engines and both gates independently suppress availability.

## Phase 3: User Story 1 — Run a pipeline without stored Grafana secrets (P1, MVP)

**Goal** Configure a GitHub Actions policy and use a scoped grant. **Independent test** Compare PR Viewer and main Admin operations using only platform identities, including denied writes and conflicting organization headers.

### Tests

- [X] T008 [P] [US1] Cover policy creation and listing plus gated access in pkg/services/serviceaccounts/api/workload_identity_test.go against contracts/http.md.
- [X] T009 [P] [US1] Cover RFC 8693 form errors, selectors, lifetime and success payloads in pkg/api/workload_identity_test.go.
- [X] T010 [P] [US1] Exercise TLS discovery, signature and time boundaries, audience, conditions, winner ties, role errors and shared attempt 601 in pkg/services/workloadidentity/exchange_test.go with httptest and synctest.
- [X] T011 [P] [US1] Verify local auth, simultaneous roles, strict expiry, zero authentication SQL reads, Basic routing, org conflicts and traditional token compatibility in pkg/services/authn/clients/workload_identity_test.go.
- [X] T012 [P] [US1] Test GitHub defaults, optional suggestions, preview, validation and hidden controls on older servers in public/app/features/serviceaccounts/PolicyEditor.test.tsx.

### Implementation

- [X] T013 [US1] Implement scoped list, create, slot retry and primary eligibility queries in pkg/services/workloadidentity/policies.go including exact issuer, unique optional UID, participation and active account filters.
- [X] T014 [US1] Validate drafts, defaults, conditions and compiled expressions in pkg/services/workloadidentity/validation.go per data-model.md and contracts/http.md.
- [X] T015 [US1] Implement bounded TLS discovery, advertised key retrieval, singleflight, shared refresh leases and cooldown including failed refreshes in pkg/services/workloadidentity/discovery.go per research.md and data-model.md `Discovery.issuer`, `Discovery.digest`, `Discovery.metadata`, `Discovery.public JWKS`, `Discovery.fetchedAt`, `Discovery.refreshStartedAt`, `Discovery.leaseUntil`, `Discovery.generation`.
- [X] T016 [US1] Verify configured groups independently with go-jose in pkg/services/workloadidentity/verify.go per research.md including algorithm and key checks, required subject, expiry and optional nbf with skew.
- [X] T017 [US1] Charge verified attempts once before comparisons across replicas and selectors in pkg/services/workloadidentity/allowance.go per data-model.md `Allowance.Digest of length-delimited issuer and subject`, `Allowance.recent admitted timestamps`, `Allowance.revision`.
- [X] T018 [US1] Implement ordered audience and claim comparisons, specificity and recency ranking, tie rejection and winner-only JMESPath mapping in pkg/services/workloadidentity/evaluate.go per FR-010–012.
- [X] T019 [US1] Persist encrypted attributable outcomes and snapshots transactionally in pkg/services/workloadidentity/history.go per data-model.md `Attempt.UID`, `Attempt.requestID`, `Attempt.orgID`, `Attempt.accountID`, `Attempt.time`, `Attempt.policyUID`, `Attempt.candidate reasons and name snapshots`, `Attempt.encrypted claims and presented token`, `Attempt.outcome`, `Attempt.issuance ID`, `Attempt.role`, `Attempt.expiry`.
- [X] T020 [US1] Implement dedicated persistent signing, replica preload before activation, background rotation and old-key retention in pkg/services/workloadidentity/signing.go per data-model.md `Workload credential.Transient signed claims` and all header, identity and attribution fields in contracts/http.md.
- [X] T021 [US1] Orchestrate verification, allowance, selection, minimum lifetime and issuance in pkg/services/workloadidentity/exchange.go. Recheck eligibility and revisions before history commit, retry changes without double charging and keep network calls outside transactions.
- [X] T022 [US1] Register gated list/create in pkg/services/serviceaccounts/api/workload_identity.go and public sessionless form exchange in pkg/api/workload_identity.go and pkg/api/api.go with ingress throttling, no-store, sanitized errors and sensitive payload exclusion.
- [X] T023 [US1] Reserve glwi_ before ordinary API keys including Basic api_key in pkg/services/authn/authnimpl/registration.go and pkg/services/authn/clients/api_key.go. Implement fail-closed local verification, strict organization selectors and unsynced service-account identity in pkg/services/authn/clients/workload_identity.go.
- [X] T024 [US1] Apply issued basic role alongside account grants and isolate permission caches by organization, account and role in pkg/services/accesscontrol/acimpl/service.go. Preserve service-account usage without token events.
- [X] T025 [US1] Build capability-aware RTK Query bindings in public/app/features/serviceaccounts/workloadIdentityApi.ts and mount Policies below Tokens in public/app/features/serviceaccounts/ServiceAccountPage.tsx. Implement GitHub creation, optional conditions, role and lifetime inputs, warnings, live preview and inline errors in public/app/features/serviceaccounts/PolicyEditor.tsx.

**Checkpoint** Run quickstart.md steps 2–3 with GitHub claims and verify unchanged token inventory.

## Phase 4: User Story 2 — Delegate and withdraw trust (P1)

**Goal** Manage policy and organization participation. **Independent test** Exercise existing team Admin, View and Edit grants across two accounts, then withdraw each trust source and compare fresh grants with outstanding credentials.

### Tests

- [X] T026 [P] [US2] Cover settings and policy mutation responses, inherited permissions, stale revisions and cross-org denial in pkg/services/serviceaccounts/api/workload_identity_test.go.
- [X] T027 [P] [US2] Add TestIntegration cases for concurrent slot 20, reuse, withdrawal races, scoped purge and shared limits in pkg/services/workloadidentity/store_test.go.
- [X] T028 [P] [US2] Test read-only controls, policy lifecycle and org settings in public/app/features/serviceaccounts/WorkloadIdentitySettings.test.tsx.

### Implementation

- [X] T029 [US2] Implement revision-safe updates, enablement, deletion and participation changes in pkg/services/workloadidentity/policies.go. Preserve historical snapshots and purge scoped records on account and organization deletion through pkg/services/workloadidentity/cleanup.go and pkg/server/wire.go.
- [X] T030 [US2] Register static settings before dynamic account routes and expose scoped PUT/DELETE with contract status codes in pkg/services/serviceaccounts/api/api.go and pkg/services/serviceaccounts/api/workload_identity.go. Keep administration available during opt-out.
- [X] T031 [US2] Add settings and mutation bindings with cache invalidation in public/app/features/serviceaccounts/workloadIdentityApi.ts, org Admin Settings in public/app/features/serviceaccounts/ServiceAccountsListPage.tsx and permission-aware edit, toggle, delete and capacity handling in public/app/features/serviceaccounts/PolicyEditor.tsx.

**Checkpoint** Run quickstart.md steps 1 and 3 including separate credentials for separate organizations.

## Phase 5: User Story 3 — Connect private clusters and additional issuers (P1)

**Goal** Support all five presets and issuer checks. **Independent test** Complete permitted operations through approved private discovery, offline Kubernetes and two internal GitLab projects with no implicit restrictions.

### Tests

- [X] T032 [P] [US3] Test issuer-check permissions, success, truncated HTTP errors and connection failures in pkg/services/serviceaccounts/api/issuer_test.go.
- [X] T033 [P] [US3] Exercise distinct key hosts, private egress controls, redirects, rotation, unknown-key cooldown and isolated pinned sets with zero offline fetches in pkg/services/workloadidentity/discovery_test.go.
- [X] T034 [P] [US3] Cover five presets, explicit namespace glob, malformed keys and inert response rendering in public/app/features/serviceaccounts/IssuerEditor.test.tsx.

### Implementation

- [X] T035 [US3] Extend pkg/services/workloadidentity/validation.go and pkg/services/workloadidentity/verify.go for FR-004 presets and policy-exclusive Kubernetes public signing sets. Apply operator-approved private egress checks independently to both URLs in pkg/services/workloadidentity/discovery.go.
- [X] T036 [US3] Expose shared discovery and offline checks via Admin-only POST check-issuer in pkg/services/serviceaccounts/api/workload_identity.go with bounded contract results and no remote body logging.
- [X] T037 [US3] Add issuer checks in public/app/features/serviceaccounts/workloadIdentityApi.ts and integrate public/app/features/serviceaccounts/IssuerEditor.tsx into public/app/features/serviceaccounts/PolicyEditor.tsx with FR-004 suggestions, editable URLs, supplied JWKS and plain-text results.

**Checkpoint** Run quickstart.md step 4 across all presets including GitLab.com and Generic OIDC.

## Phase 6: User Story 4 — Diagnose and trace access (P2)

**Goal** Explain failures, replay drafts and correlate access. **Independent test** Rename a repository, diagnose from the job log, replay a corrected draft without side effects and trace the retry through a dashboard request.

### Tests

- [X] T038 [P] [US4] Assert complete verified comparisons, mixed-group isolation, redaction, metrics and audit correlation in pkg/services/workloadidentity/diagnostics_test.go.
- [X] T039 [P] [US4] Cover scoped list/detail, ordering, check-policy input exclusivity, current verification and unchanged allowance, history and issuance in pkg/services/serviceaccounts/api/exchanges_test.go.
- [X] T040 [P] [US4] Test retention and idle allowance cleanup with synctest in pkg/services/workloadidentity/cleanup_test.go and SQL matrix cases in pkg/services/workloadidentity/history_test.go.
- [X] T041 [P] [US4] Test reader history, manager replay, explicit retrieval and close-time clearing in public/app/features/serviceaccounts/Exchanges.test.tsx.

### Implementation

- [X] T042 [US4] Format distinct grant failures and all verified candidate details per FR-015 in pkg/services/workloadidentity/diagnostics.go and pkg/api/workload_identity.go including missing values, control escaping and credential redaction.
- [X] T043 [US4] Add scoped newest-first summaries and explicit decrypted detail in pkg/services/workloadidentity/history.go. Schedule ten-minute batched per-account trimming and idle allowance expiry in pkg/services/workloadidentity/cleanup.go and pkg/server/wire.go.
- [X] T044 [US4] Reverify pasted or scoped historical tokens against validated drafts using shared evaluation without exchange effects in pkg/services/workloadidentity/check.go. Expose check-policy and both exchanges routes in pkg/services/serviceaccounts/api/workload_identity.go.
- [X] T045 [US4] Read contribute/backend/instrumentation.md and register FR-020 collectors once with bounded labels in pkg/services/workloadidentity/metrics.go. Instrument pkg/services/workloadidentity/exchange.go and pkg/services/workloadidentity/discovery.go including unattributed failures.
- [X] T046 [US4] Emit sanitized workloadidentity attempt logs and Enterprise adapter events for successful grants and policy changes in pkg/services/workloadidentity/audit.go, pkg/services/workloadidentity/exchange.go and pkg/services/workloadidentity/policies.go. Propagate issuance and workload context into pkg/middleware/logger.go without sensitive headers, bodies or traces.
- [X] T047 [US4] Mount public/app/features/serviceaccounts/Exchanges.tsx below Policies in public/app/features/serviceaccounts/ServiceAccountPage.tsx. Fetch summaries via public/app/features/serviceaccounts/workloadIdentityApi.ts, keep explicit sensitive detail outside Redux and clear on close. Show pasted and historical checks with ordered results and role in public/app/features/serviceaccounts/PolicyEditor.tsx.

**Checkpoint** Run quickstart.md step 5 and confirm no raw credentials in operational output.

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T048 [P] Run make gen-feature-toggles, make gen-go and make swagger-gen for pkg/server/wire.go and pkg/api/workload_identity.go. Run targeted Go suites and all three SQL backends per specs/001-workload-identity/quickstart.md.
- [X] T049 [P] Localize public/app/features/serviceaccounts/PolicyEditor.tsx, public/app/features/serviceaccounts/IssuerEditor.tsx, public/app/features/serviceaccounts/Exchanges.tsx and public/app/features/serviceaccounts/ServiceAccountsListPage.tsx, run make i18n-extract and execute the non-watch Jest suite in specs/001-workload-identity/quickstart.md.
- [X] T050 Execute replica restart, rotation, authentication SQL instrumentation and comparative 2,000 requests/s checks in specs/001-workload-identity/quickstart.md. Require SC-002–003 before rollout.
- [ ] T051 Record SC-001 and SC-004 usability results and SC-005–006 aggregate follow-up measures in specs/001-workload-identity/quickstart.md. Document security and privacy review of all four sensitive decisions in spec.md, external interoperability dependencies, backend-first deployment and instance-disable rollback before preview.

## Dependencies & Execution Order

Setup → foundation → US1 → {US2, US3} → US4 → polish. US4 uses US1 history and evaluation, US2 mutation events and US3 verification groups. US2 and US3 can start independently after US1. Serialize edits to shared handlers, bindings and editor in phase order. Run each story’s tests before implementation and rerun at its checkpoint.

## Parallel Examples

- US1 can split form contract, verification, authentication and editor tests.
- US2 can split permission, SQL concurrency and settings UI tests.
- US3 can split issuer HTTP, TLS fixture and preset UI tests.
- US4 can split diagnostics, replay API, cleanup and history UI tests.

## Implementation Strategy

Demonstrate US1 first in isolation with both gates explicitly enabled. Add delegation and issuer coverage incrementally, then diagnostics. Keep preview disabled until review and replica checks pass. Ship each backend contract before its UI and verify older-server behavior. Track long-term adoption and revocations after release.
