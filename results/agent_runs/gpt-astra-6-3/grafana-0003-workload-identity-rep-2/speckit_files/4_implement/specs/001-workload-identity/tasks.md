# Tasks: Workload Identity for Service Accounts

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [HTTP contract](contracts/http.md) and [validation guide](quickstart.md).

## Format and paths

IDs follow execution order. [P] marks independent work within a batch. Story labels retain specification numbering. Paths start at the repository root. Model citations use the table's record and field names, splitting grouped fields into individual references. Run acceptance tests before and after each implementation increment. Use synctest for clock boundaries and TestIntegration names for SQL matrix cases.

## Phase 1: Setup

- [X] T001 [P] Register the default-off workloadIdentity flag in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`.
- [X] T002 [P] Add the plan's six settings and defaults in `conf/defaults.ini` and `pkg/setting/workload_identity.go`, validating positive bounds and requiring usable signing configuration for issuance.
- [X] T003 [P] Prepare disposable TLS issuer, rotating RSA JWKS, signed job fixtures and two organization owners for reuse in `pkg/services/serviceaccounts/workloadidentity/fixtures_test.go` using go-jose/v4 from `go.mod`.

## Phase 2: Foundational prerequisites

- [X] T004 Define domain types and storage interfaces in `pkg/services/serviceaccounts/workloadidentity/model.go` with UTC timestamps, versioned JSON and separate safe response projections. Implement [data-model.md](data-model.md) (`Organization preference.org ID`, `Organization preference.optedOut`, `Organization preference.updatedAt`, `Organization preference.actor`).
- [X] T005 Add and register additive owner, preference, policy, attempt, counter and discovery tables with model indexes and uniqueness in `pkg/services/sqlstore/migrations/workload_identity.go` and `pkg/services/sqlstore/migrations/migrations.go` for all three databases.
- [X] T006 [P] Implement shared organization and owner transaction locks, SQLite write-first ordering and effective gate reads in `pkg/services/serviceaccounts/workloadidentity/store.go`. Keep remote calls outside transactions.
- [X] T007 [P] Extend scoped View and Admin coverage in `pkg/services/serviceaccounts/manager/roles.go` and resolve active-org account owners for read and management routes in `pkg/services/serviceaccounts/api/api.go`, including delegated team and org admins.
- [X] T008 Define service dependencies and narrow local verifier, evidence and enterprise audit interfaces in `pkg/services/serviceaccounts/workloadidentity/service.go`. Separate verification availability from issuance controls.

**Checkpoint** Confirm schema initialization, scoped ownership and independent verifier construction before story work.

## Phase 3: User Story 1 - Run a pipeline without stored secrets (P1, MVP)

**Goal** Exchange GitHub job identities for role-specific access.

**Independent test** Follow `specs/001-workload-identity/quickstart.md` with team Admin and no write grants. Expect one-hour Viewer on PR and Admin on main, only main updating the dashboard. Deny conflicting org headers and reader writes while allowing reads.

### Tests

- [X] T009 [P] [US1] Add management contract cases in `pkg/services/serviceaccounts/api/workload_identity_test.go` for CRUD statuses, direct and delegated access, owner isolation, invalid replacement and revision conflicts.
- [X] T010 [P] [US1] Cover sessionless RFC 8693 forms, duplicate or unsupported parameters, target restriction, duration boundaries, success headers and denial envelopes in `pkg/services/serviceaccounts/api/exchange_test.go`.
- [X] T011 [P] [US1] Exercise partial matches, tie order, missing and typed claims, all operators, audience arrays, time leeway, mapping errors and TTL caps in `pkg/services/serviceaccounts/workloadidentity/evaluator_test.go`.
- [X] T012 [P] [US1] Test tampering, strict expiry, org header statuses, zero authentication queries, static compatibility and alternating roles with retained team permissions in `pkg/services/authn/authnimpl/workload_identity_test.go`.
- [X] T013 [P] [US1] Cover reader visibility, team management, live preview, validation and unavailable servers in `public/app/features/serviceaccounts/components/TrustPolicies.test.tsx`.
- [X] T014 [P] [US1] Race creates at 19 disabled policies and assert capacity and revision consistency in `pkg/services/serviceaccounts/workloadidentity/policies_test.go`.

### Implementation

- [X] T015 [US1] Implement transactional CRUD, capacity checks and ranking updates in `pkg/services/serviceaccounts/workloadidentity/policies.go` per [data-model.md](data-model.md) (`Trust policy.UID`, `Trust policy.org ID`, `Trust policy.account ID`, `Trust policy.creator`, `Trust policy.createdAt`, `Trust policy.updatedAt`, `Trust policy.revision`, `Trust policy.name`, `Trust policy.enabled`).
- [X] T016 [US1] Validate drafts and defaults atomically in `pkg/services/serviceaccounts/workloadidentity/validation.go` per [data-model.md](data-model.md) (`Trust policy.kind`, `Trust policy.issuer`, `Trust policy.audience`, `Trust policy.conditions`, `Trust policy.role expression`, `Trust policy.maxSeconds`). Compile glob and JMESPath rules before saving.
- [X] T017 [P] [US1] Expose scoped policies GET/POST and UID PUT/DELETE with contract DTOs and status mapping in `pkg/services/serviceaccounts/api/workload_identity.go`.
- [X] T018 [P] [US1] Implement shared throttling and coordinated issuer caching in `pkg/services/serviceaccounts/workloadidentity/controls.go` per [data-model.md](data-model.md) (`Exchange controls.hashed issuer/subject`, `Exchange controls.minute bucket`, `Exchange controls.count`, `Exchange controls.refresh lease`, `Exchange controls.last forced refresh`, `Exchange controls.validated public metadata`, `Exchange controls.keys`, `Exchange controls.freshness deadline`). Coalesce misses and enforce the fleet-wide unknown-kid cooldown.
- [X] T019 [P] [US1] Load and rotate dedicated replica key rings and sign purpose-bound glwi_ grants in `pkg/services/serviceaccounts/workloadidentity/grant.go` per [data-model.md](data-model.md) (`Grant.purpose`, `Grant.Grafana issuer`, `Grant.audience`, `Grant.grant ID`, `Grant.account ID`, `Grant.UID`, `Grant.login`, `Grant.org ID`, `Grant.policy UID`, `Grant.effective role`, `Grant.issued time`, `Grant.expiry time`, `Grant.source issuer`, `Grant.subject`, `Grant.bounded job attribution`). Verify locally with strict expiry and overlapping keys.
- [X] T020 [US1] Implement configured-issuer TLS discovery and advertised JWKS retrieval in `pkg/services/serviceaccounts/workloadidentity/discovery.go` with exact metadata checks, outbound controls at resolution, dial and redirect, bounded responses, deadlines and one coordinated refresh.
- [X] T021 [US1] Verify asymmetric algorithm and key compatibility, signature, issuer, subject and times per trust source in `pkg/services/serviceaccounts/workloadidentity/verify.go`. Ignore token key URLs.
- [X] T022 [US1] Evaluate audience and every condition, rank complete matches and map only the winner using JWT role semantics in `pkg/services/serviceaccounts/workloadidentity/evaluator.go`. Return structured check results and fail closed on mapping errors.
- [X] T023 [US1] Persist encrypted owner-bound evidence and safe snapshots in `pkg/services/serviceaccounts/workloadidentity/attempts.go` per [data-model.md](data-model.md) (`Attempt.ID`, `Attempt.time`, `Attempt.org ID`, `Attempt.account ID`, `Attempt.policy UID`, `Attempt.snapshot names`, `Attempt.grouped reasons`, `Attempt.outcome`, `Attempt.safe claims`, `Attempt.encrypted original identity`, `Attempt.grant ID`, `Attempt.role`, `Attempt.expiry`). Record only the winner or grouped verified failures per owner.
- [X] T024 [US1] Orchestrate throttling, fresh instance-wide exact issuer lookup, optional UID filtering before discovery, evaluation, locked eligibility and revision recheck, minimum TTL signing and atomic success recording in `pkg/services/serviceaccounts/workloadidentity/exchange.go`. Log every outcome safely including unattributed failures.
- [X] T025 [US1] Register bounded sessionless form POST /api/workload-identity/token in `pkg/services/serviceaccounts/api/exchange.go` and `pkg/services/serviceaccounts/api/api.go` with contract field checks, no-store responses and sanitized invalid_grant categories.
- [X] T026 [US1] Implement local TypeServiceAccount authentication in `pkg/services/authn/clients/workload_identity.go`, register ahead of API keys in `pkg/services/authn/authnimpl/registration.go` and exclude prefix fallback in `pkg/services/authn/clients/api_key.go`. Enforce 401/403 semantics, skip synced-user fetch and static last-used writes, preserve usage attribution.
- [X] T027 [US1] Apply issued role alongside normal account and team grants in `pkg/services/authn/authnimpl/sync/rbac_sync.go` and partition permission caches by org, owner and issued role in `pkg/services/accesscontrol/acimpl/accesscontrol.go`.
- [X] T028 [US1] Wire backend providers in `pkg/server/wire.go` and run `make gen-go`. Verify local authentication starts with issuance disabled.
- [X] T029 [P] [US1] Add scoped policy requests, revision handling and independent loading/error state in `public/app/features/serviceaccounts/state/actionsServiceAccountPage.ts` and `public/app/features/serviceaccounts/state/reducers.ts`.
- [X] T030 [P] [US1] Build the GitHub editor with editable full root audience, suggested claims, live conditions, role and lifetime inputs and inline validation in `public/app/features/serviceaccounts/components/TrustPolicyEditor.tsx`.
- [X] T031 [US1] Mount `public/app/features/serviceaccounts/components/TrustPolicies.tsx` below Tokens in `public/app/features/serviceaccounts/ServiceAccountPage.tsx`. Support reader lists, manager CRUD and toggling, capacity feedback and hiding unavailable controls on older servers.

**Checkpoint** Demonstrate the two-job test with static authentication unchanged. Keep issuance off outside the test deployment.

## Phase 4: User Story 2 - Trust private and hosted workloads (P1)

**Goal** Support all five presets and isolated offline Kubernetes keys.

**Independent test** Check approved private discovery and exact operator subject online and disconnected. Reject wrong subjects and issuers. Post annotations from both unrestricted internal projects and complete GitLab.com and Generic OIDC operations.

### Tests

- [X] T032 [P] [US2] Verify scoped check-issuer responses, sanitized failures and reader denial in `pkg/services/serviceaccounts/api/check_issuer_test.go`.
- [X] T033 [P] [US2] Exercise approved private endpoints, denied redirects, metadata mismatch, cache expiry, concurrent unknown-kid refresh and offline isolation in `pkg/services/serviceaccounts/workloadidentity/discovery_test.go`.
- [X] T034 [P] [US2] Test all preset defaults, claim suggestions, editable audiences and public key input in `public/app/features/serviceaccounts/components/TrustPolicyEditor.test.tsx`.

### Implementation

- [X] T035 [US2] Validate preset-specific inputs and [data-model.md](data-model.md) (`Trust policy.Kubernetes public JWKS`) in `pkg/services/serviceaccounts/workloadidentity/validation.go`. Select policy-local offline verification without network or cache sharing in `pkg/services/serviceaccounts/workloadidentity/verify.go`.
- [X] T036 [US2] Implement scoped POST /check-issuer in `pkg/services/serviceaccounts/api/check_issuer.go` using the shared outbound controls for explicit manager drafts. Return safe metadata, keys or sanitized status and body.
- [X] T037 [US2] Add both GitLab variants, Kubernetes and Generic OIDC per the contract preset table in `public/app/features/serviceaccounts/components/TrustPolicyEditor.tsx`, with offline key replacement and text-only issuer check results.

**Checkpoint** Repeat the five-preset runs in quickstart.md using distinct trust sources.

## Phase 5: User Story 4 - Control rollout and stop issuance (P1)

**Goal** Allow operators and organization admins to stop new grants immediately.

**Independent test** Change each gate in a two-org deployment. Reverse local opt-out, disable or delete each account and policy separately, verify no targeted fallback and use earlier grants through expiry across replicas.

### Tests

- [X] T038 [P] [US4] Test settings GET/PUT authorization, isolation, reversibility and global precedence in `pkg/services/serviceaccounts/api/workload_settings_test.go`.
- [X] T039 [P] [US4] Race opt-out, deletion, disablement and role changes against issuance and test independent subject windows and key rollover in `pkg/services/serviceaccounts/workloadidentity/lifecycle_test.go`.
- [X] T040 [P] [US4] Cover settings visibility, disabled instance and opt-in restoration in `public/app/features/serviceaccounts/components/WorkloadIdentitySettings.test.tsx`.

### Implementation

- [X] T041 [US4] Coordinate preference writes with exchange locks in `pkg/services/serviceaccounts/workloadidentity/preferences.go` and expose current-org admin GET/PUT /api/serviceaccounts/workload-identity/settings with separate availability in `pkg/services/serviceaccounts/api/workload_settings.go`. Register before dynamic owner routes in `pkg/services/serviceaccounts/api/api.go`.
- [X] T042 [US4] Integrate account state transitions and transactional policy and evidence deletion in `pkg/services/serviceaccounts/manager/service.go` and `pkg/services/serviceaccounts/manager/store.go`. Preserve policy snapshots on policy-only removal and reject stale in-flight selections.
- [X] T043 [US4] Link admin Settings from `public/app/features/serviceaccounts/ServiceAccountsListPage.tsx` and implement availability-aware opt-out and restoration in `public/app/features/serviceaccounts/components/WorkloadIdentitySettings.tsx`.

**Checkpoint** Confirm direct requests respect every gate independently of UI visibility.

## Phase 6: User Story 3 - Diagnose and investigate exchanges (P2)

**Goal** Explain verified denials and enable safe investigation and rechecking.

**Independent test** Rename a repository, diagnose from job output, recheck a corrected draft and retry. Expect exactly two history entries, a correlated grant ID and no workload entries under Tokens.

### Tests

- [X] T044 [P] [US3] Test verified versus unverified diagnostic disclosure, missing values, redaction and control characters in `pkg/services/serviceaccounts/api/diagnostics_test.go`.
- [X] T045 [P] [US3] Test GET /exchanges and POST /check-policy scope, safe DTOs, exclusive input selection and side-effect-free rechecks in `pkg/services/serviceaccounts/api/exchanges_test.go`.
- [X] T046 [P] [US3] Test deterministic newest-N reads, deleted-policy snapshots, evidence binding and batched ciphertext removal in `pkg/services/serviceaccounts/workloadidentity/attempts_test.go`.
- [X] T047 [P] [US3] Assert metric registration and labels, audit events and safe request correlation in `pkg/services/serviceaccounts/workloadidentity/telemetry_test.go` and `pkg/middleware/logger_test.go`.
- [X] T048 [P] [US3] Cover reader lists, manager recheck, transient paste and escaped diagnostics in `public/app/features/serviceaccounts/components/Exchanges.test.tsx`.

### Implementation

- [X] T049 [US3] Format every verified candidate's policy, account, org ID/name and failed expected/actual checks in `pkg/services/serviceaccounts/api/exchange.go`. Keep no-match, time, signature, mapping and rate errors distinct without exposing unverified details or credentials.
- [X] T050 [US3] Implement newest-first safe reads and ten-minute batched pruning with ID tie breaks in `pkg/services/serviceaccounts/workloadidentity/attempts.go`. Expire spent counters and unused issuer entries in `pkg/services/serviceaccounts/workloadidentity/cleanup.go` and register in `pkg/registry/backgroundsvcs/background_services.go`.
- [X] T051 [US3] Expose scoped history and manager dry runs in `pkg/services/serviceaccounts/api/exchanges.go` and `pkg/services/serviceaccounts/api/api.go`. Decrypt only bound evidence or accept transient paste, evaluate current or draft rules at current time and return validation, conditions and role without signing or recording.
- [X] T052 [US3] Review `contribute/backend/instrumentation.md`, then implement and connect bounded kind/outcome, duration, fetch failure and role metrics plus enterprise policy-change and grant audit events in `pkg/services/serviceaccounts/workloadidentity/telemetry.go`, `pkg/services/serviceaccounts/workloadidentity/discovery.go`, `pkg/services/serviceaccounts/workloadidentity/policies.go` and `pkg/services/serviceaccounts/workloadidentity/exchange.go`. Register once and use unknown buckets.
- [X] T053 [US3] Carry signed owner, org, policy, grant and all FR-017 job fields through `pkg/services/authn/clients/workload_identity.go` into `pkg/middleware/logger.go`. Exclude credentials, headers and bodies from logs and tracing.
- [X] T054 [US3] Load history independently in `public/app/features/serviceaccounts/state/actionsServiceAccountPage.ts` and `public/app/features/serviceaccounts/state/reducers.ts`. Render safe claims, reasons and grant metadata in `public/app/features/serviceaccounts/components/Exchanges.tsx` below policies in `public/app/features/serviceaccounts/ServiceAccountPage.tsx`.
- [X] T055 [US3] Connect history selection and transient paste to manager checks in `public/app/features/serviceaccounts/components/TrustPolicyEditor.tsx`. Display each check and role as text and clear pasted evidence without storing it in Redux.

**Checkpoint** Confirm a reader can investigate both outcomes without receiving reusable evidence.

## Phase 7: Polish and cross-cutting concerns

- [X] T056 Regenerate Wire with `make gen-go` and execute Go, SQL matrix and non-watch Jest commands from `specs/001-workload-identity/quickstart.md`. Verify generated files and static token regressions.
- [ ] T057 [P] Automate dashboard, annotation, scope, recheck and rollout journeys in `e2e-playwright/serviceaccounts/workload-identity.spec.ts`. Exercise environment and rotated file renewal for Terraform, grafanactl, Operator and Alloy per `specs/001-workload-identity/quickstart.md`. **Partial** — Playwright passed. External clients unavailable.
- [X] T058 [P] Run comparative 2,000 requests/s fleet replay and alternating roles per `specs/001-workload-identity/quickstart.md`. Record zero authentication reads, failure and storage deltas against static tokens and verify SC-003.
- [ ] T059 [P] Measure SC-001 and SC-004 using `specs/001-workload-identity/quickstart.md`. Record median setup time and unaided correction rate against the ten-minute and 90% thresholds. **Pending** — No participants available. See the quickstart validation record.
- [X] T060 Review mapped Admin and verified cross-org disclosures before preview. Record verifier-first rollout, overlapping rotation, rollback through expiry, external release milestones and SC-005/006 measurement owners and windows in `specs/001-workload-identity/quickstart.md` using `specs/001-workload-identity/spec.md`.

## Dependencies and execution order

Setup → Foundation → US1 → {US2, US4, US3} → Polish. Deliver P1 before P2. US2 and US4 can proceed independently after US1. US3 uses US1 evidence and evaluation. Serialize shared route registration, exchange hooks and editor changes in phase order. Within each story write the listed tests first, then implement backend contracts before connecting UI. Keep backend and frontend changes in separate PRs.

## Parallel examples

- **US1** Run T009 and T010 together for management and public exchange.
- **US2** Run T032 and T033 together for issuer checks and discovery.
- **US4** Run T038 and T039 together for settings and lifecycle races.
- **US3** Run T044 and T045 together for diagnostics and history.

## Implementation strategy

Deliver US1 first on a disposable deployment. Validate each additional story against its independent test before integrating. Split parallel test work by file and use the contract for UI fixtures. Keep production issuance disabled until all stories pass and verification keys are deployed fleet-wide.
