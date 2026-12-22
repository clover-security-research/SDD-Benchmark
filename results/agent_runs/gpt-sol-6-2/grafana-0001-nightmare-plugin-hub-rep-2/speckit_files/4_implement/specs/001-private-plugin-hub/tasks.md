# Tasks for Private Plugin Catalog & In-App Provisioning

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/hub.md), and [validation guide](quickstart.md).

Paths are relative to the repository root. `[P]` identifies work that can proceed concurrently once its prerequisites are complete. Write each story’s tests against its contract before implementing the corresponding behavior. Use Go unit and SQL integration tests, React Testing Library, and browser acceptance checks as specified in the plan.

## Phase 1 — Setup

**Purpose** — Establish rollout controls and acceptance fixtures.

- [X] T001 Define default-off preview, Enterprise GA and per-account Cloud rollout controls in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles` (FR-001).
- [X] T002 [P] Prepare test fixtures for two accounts, two stacks, signed private and upstream releases, an isolated artifact store, and a data-source test service in `pkg/services/pluginhub/testdata/README.md`, following `specs/001-private-plugin-hub/quickstart.md`.

## Phase 2 — Foundational prerequisites

**Purpose** — Provide tenant boundaries, persistence, and safe API wiring for all stories.

- [ ] T003 [P] Implement deployment adapters and server-side entitlement, membership, action permission, and stack ownership checks shared by HTTP and workers in `pkg/services/pluginhub/access.go`. Use distinct submit, curate, install and trust actions, and enforce Enterprise licensing (FR-001–002).
- [ ] T004 [P] Define control-plane and stack schemas, uniqueness constraints, account-scoped references, and transactional store primitives in `pkg/services/sqlstore/migrations/pluginhub.go`, `pkg/services/sqlstore/migrations/migrations.go`, and `pkg/services/pluginhub/store.go`. Implement the canonical fields and invariants in `data-model.md` using these entity and field references.

  - `data-model.md` — Account policy.Account ID, Account policy.enablement, Account policy.trust revision, Account policy.active signer ID, Account policy.configured sources, Account policy.first-party plugin IDs.
  - `data-model.md` — Signing key.Account ID, Signing key.key ID, Signing key.verification material, Signing key.provider reference, Signing key.status and timestamps (Signing key.status, Signing key.timestamps).
  - `data-model.md` — Artifact source.Account, Artifact source.source ID, Artifact source.kind, Artifact source.permitted origins, Artifact source.enabled state, Artifact source.protected store credential reference.
  - `data-model.md` — Release.Account, Release.source, Release.plugin ID, Release.SemVer, Release.signed descriptor and immutable fingerprints (Release.signed descriptor, Release.immutable fingerprints), Release.signing key, Release.artifact reference, Release.manifest summary, Release.file and asset inventory, Release.permissions, Release.state and approval metadata (Release.state, Release.approval metadata).
  - `data-model.md` — Template.Release reference, Template.nonsecret settings, Template.secret-field presence, Template.protected credential reference, Template.internal content identity.
  - `data-model.md` — Stack preference.Account, Stack preference.stack ID, Stack preference.automatic provisioning flag.
  - `data-model.md` — Installation.Account, Installation.stack, Installation.plugin ID, Installation.desired source/release, Installation.active source/release, Installation.optional pinned release, Installation.revision, Installation.status, Installation.managed data-source ID.
  - `data-model.md` — Work and activation.Durable operation ID, Work and activation.account, Work and activation.stack/plugin target or fan-out cursor, Work and activation.desired revision, Work and activation.lease, Work and activation.attempts, Work and activation.staged and prior references.

- [ ] T005 [P] Implement transactional, idempotent lifecycle audit recording and asynchronous operation correlation in `pkg/services/pluginhub/audit.go`, following `data-model.md` for Audit event.Event ID, Audit event.actor or automation identity, Audit event.action, Audit event.account, Audit event.plugin, Audit event.version, Audit event.optional stack, Audit event.outcome, and Audit event.timestamp. Exclude credentials and raw artifact locations (FR-011).
- [ ] T006 [P] Establish the gated API namespace, shared safe REST error mapping, and account-scoped cursor validation in `pkg/api/plugin_hub.go` and `pkg/api/api.go` using `specs/001-private-plugin-hub/contracts/hub.md`.
- [ ] T007 Wire the Hub service and deployment adapters in `pkg/server/wire.go` and `pkg/server/wire_core.go`. Regenerate `pkg/server/wire_gen.go` with `make gen-go` once providers are wired.

## Phase 3 — User Story 1 · Submit and approve a private release (P1, MVP)

**Goal** — Give authors an account signing and submission path and curators a verified review and approval workflow.

**Independent test** — Submit a signed fixture, replay identical input, reject changed content for the same version, review the first release and a subsequent diff, approve and check actor attribution and same-account visibility. Reject unauthorized and foreign-account approval without changing state.

### Tests

- [ ] T008 [P] [US1] Test signing, submission, details, catalog visibility, review, approve and revoke REST contracts, including licensing, permissions, pagination and foreign resources, in `pkg/api/plugin_hub_releases_test.go`.
- [ ] T009 [P] [US1] Test verified review, SQL replay and conflict, terminal revocation, and transactional approval/audit/fan-out in `pkg/services/pluginhub/releases_test.go`.
- [ ] T010 [P] [US1] Test author submission and curator review of manifest, inventory, permissions and baseline changes in `public/app/features/plugins/admin/HubReview.test.tsx`.

### Implementation

- [ ] T011 [P] [US1] Implement shared authorized artifact retrieval and signature/integrity verification in `pkg/services/pluginhub/verification.go`, `pkg/plugins/repo/hub_artifacts.go`, and `pkg/plugins/manager/signature/hub.go`. Apply policy to prefetch, cache reuse, redirects and supplemental assets, and bind verified bytes to descriptor identity, signed file coverage, external digests and exact private target origin (FR-005–006).
- [ ] T012 [P] [US1] Implement authorized signing of canonical descriptors through an account signing provider in `pkg/services/pluginhub/signing.go`, keeping private key material in the provider (FR-003).
- [ ] T013 [US1] Implement immutable private submission and verified review/diff, visibility, approve/revoke and audit in `pkg/services/pluginhub/releases.go`. Commit approval and resumable fan-out atomically, and enqueue rechecks on revocation (FR-003–004, FR-007–008).
- [ ] T014 [US1] Implement signing and release handlers, private catalog pagination and status/approver reads in `pkg/api/plugin_hub_releases.go` and register the routes in `pkg/api/plugin_hub.go`.
- [ ] T015 [US1] Build the gated Hub catalog and author/curator workflow using RTK Query and Grafana UI in `public/app/features/plugins/admin/hubApi.ts`, `public/app/features/plugins/admin/HubReview.tsx`, `public/app/features/plugins/admin/HubCatalog.tsx`, and `public/app/features/plugins/routes.tsx`.

## Phase 4 — User Story 2 · Install from the catalog across stacks (P1)

**Goal** — Install eligible public and private releases manually and provision opted-in stacks when a private release is approved.

**Independent test** — Approve a fixture with one opted-in and one manual stack, then install private and public releases and verify normal runtime use. Reject unauthorized sources and signature, identity, origin or integrity failures before activation. Verify previous eligible state survives failure and retries preserve queued work.

### Tests

- [ ] T016 [P] [US2] Test preferences, installations and operation contracts, including 202 responses, scoped idempotency and safe errors, in `pkg/api/plugin_hub_stack_test.go`.
- [ ] T017 [P] [US2] Test durable fan-out, account concurrency, expiry and fencing, verification rejection, restart recovery, rollback and unchanged instance-local plugins in `pkg/services/pluginhub/reconcile_test.go` and `pkg/plugins/manager/hub_activation_test.go`.
- [ ] T018 [P] [US2] Test install selection, distinct provenance for matching plugin IDs, provisioning preference and operation status in `public/app/features/plugins/admin/HubInstallations.test.tsx`.

### Implementation

- [ ] T019 [P] [US2] Federate upstream public catalog metadata and source-qualified opaque release IDs in `pkg/services/pluginhub/catalog.go` and `pkg/plugins/repo/hub_catalog.go`. Use configured public distribution and upstream signing trust for public candidates (FR-004–006).
- [ ] T020 [P] [US2] Implement durable approval fan-out, retryable leases, per-stack/plugin serialization and configurable four-slot per-account scheduling in `pkg/services/pluginhub/queue.go` (FR-008).
- [ ] T021 [P] [US2] Integrate Hub-only staging, verified activation, runtime loading and recoverable rollback in `pkg/plugins/manager/hub_activation.go`. Keep existing instance-local plugin behavior intact (FR-006–008).
- [ ] T022 [US2] Implement reconciliation and activation checkpoints in `pkg/services/pluginhub/reconcile.go`. Recheck entitlement, trust and desired revision at commit. Disable active releases that lose trust or are revoked, restore eligible prior state on failure, and reconcile interrupted operations. Record install outcomes with actor or automation identity (FR-007–008, FR-011).
- [ ] T023 [US2] Implement preference, installation and operation handlers in `pkg/api/plugin_hub_stack.go`, wire them in `pkg/api/plugin_hub.go`, and connect public federation to catalog reads in `pkg/api/plugin_hub_releases.go`. Enforce revision and idempotency semantics from `specs/001-private-plugin-hub/contracts/hub.md`.
- [ ] T024 [US2] Add source-qualified selection, manual install, provisioning preference and operation status in `public/app/features/plugins/admin/HubInstallations.tsx` and integrate the catalog and API in `public/app/features/plugins/admin/HubCatalog.tsx` and `public/app/features/plugins/admin/hubApi.ts`.

## Phase 5 — User Story 3 · Install a preconfigured data source (P2)

**Goal** — Apply version-specific settings and write-only credentials to a usable stack-local data source.

**Independent test** — Submit a template, preview settings and credential presence, install and connect to a test service. Verify secret values are absent from reads and operational output, and interruption or retry leaves one fully provisioned data source or restores the prior state.

### Tests

- [ ] T025 [P] [US3] Test template submission and preview contracts, identical replay and changed-template conflict in `pkg/api/plugin_hub_templates_test.go`.
- [ ] T026 [P] [US3] Test encrypted storage, redaction, data-source connectivity, stable identity and activation recovery in `pkg/services/pluginhub/templates_test.go`.
- [ ] T027 [P] [US3] Test template write controls and credential presence preview in `public/app/features/plugins/admin/HubTemplate.test.tsx`.

### Implementation

- [ ] T028 [US3] Validate and attach templates to private data-source releases in `pkg/services/pluginhub/templates.go` and `pkg/services/pluginhub/releases.go`. Use an account-scoped Grafana secrets reference, internal duplicate comparison and sanitized preview. Implement `data-model.md` Template.Release reference, Template.nonsecret settings, Template.secret-field presence, Template.protected credential reference and Template.internal content identity (FR-009).
- [ ] T029 [US3] Provision validated settings and secure fields using a stable Hub-owned data-source ID in `pkg/services/pluginhub/template_activation.go` and integrate recovery in `pkg/services/pluginhub/reconcile.go`. Restore the prior template on failure or remove first-install partial state (FR-009).
- [ ] T030 [US3] Wire write-only template input and sanitized details DTOs in `pkg/api/plugin_hub_releases.go` and add template editing and preview in `public/app/features/plugins/admin/HubTemplate.tsx`, `public/app/features/plugins/admin/HubReview.tsx`, and `public/app/features/plugins/admin/hubApi.ts`.

## Phase 6 — User Story 4 · Control updates by stack (P2)

**Goal** — Honor eligible version pins, reconcile automatic same-source same-major updates, and allow explicit eligible major upgrades.

**Independent test** — Pin one of two installed stacks and approve a newer same-major release. Verify only the unpinned stack updates, the latest pin wins concurrent approval, and a failed candidate or newer major leaves the current eligible version in place until an eligible explicit change.

### Tests

- [ ] T031 [P] [US4] Test set/change/clear pin contracts, stale revision conflicts and safe replay in `pkg/api/plugin_hub_pins_test.go`.
- [ ] T032 [P] [US4] Test SemVer and provenance selection, explicit major upgrade, pin/approval races and pinned invalidation in `pkg/services/pluginhub/updates_test.go`.
- [ ] T033 [P] [US4] Test stack pin controls, active and pending versions, and conflict refresh in `public/app/features/plugins/admin/HubPins.test.tsx`.

### Implementation

- [ ] T034 [P] [US4] Implement desired-version selection in `pkg/services/pluginhub/updates.go` using current eligibility, explicit intent, eligible pin and installed source/major. Implement `data-model.md` Installation.desired source/release, Installation.active source/release, Installation.optional pinned release and Installation.revision (FR-010).
- [ ] T035 [P] [US4] Implement revision-checked, idempotent pin writes with transactional audit and reconciliation enqueue in `pkg/services/pluginhub/pins.go` and expose PUT/DELETE pin handlers in `pkg/api/plugin_hub_pins.go` (FR-010–011).
- [ ] T036 [US4] Apply selection to durable approval and update work in `pkg/services/pluginhub/reconcile.go`, register pin routes in `pkg/api/plugin_hub.go`, and add pin controls in `public/app/features/plugins/admin/HubPins.tsx`, `public/app/features/plugins/admin/HubInstallations.tsx`, and `public/app/features/plugins/admin/hubApi.ts`.

## Phase 7 — User Story 5 · Manage trust and isolated deployments (P2)

**Goal** — Let account administrators manage trust and artifact sources for connected and air-gapped stacks.

**Independent test** — Rotate keys and confirm retained signatures still verify, withdraw trust and observe affected active releases disable, then sign and approve a legacy first-party build and install it from a registered local source with public egress unavailable.

### Tests

- [ ] T037 [P] [US5] Test admin-only source, key and first-party contracts, account isolation and write-only configuration in `pkg/api/plugin_hub_policy_test.go`.
- [ ] T038 [P] [US5] Test rotation overlap, withdrawal and first-party eligibility, plus catalog and install with no external refresh, content or telemetry traffic, in `pkg/services/pluginhub/policy_test.go`.
- [ ] T039 [P] [US5] Test current signer, retained keys, withdrawal status and source management in `public/app/features/plugins/admin/HubTrust.test.tsx`.

### Implementation

- [ ] T040 [P] [US5] Implement versioned account policy, rotation and withdrawal, registered sources with protected credential references and first-party designation in `pkg/services/pluginhub/policy.go`. Commit trust changes with durable invalidation work and maintain signature and approval checks for first-party plugins (FR-005–007).
- [ ] T041 [P] [US5] Implement connected public trust refresh and isolated local distribution and trust configuration in `pkg/services/pluginhub/deployment.go` and `pkg/plugins/repo/hub_trust.go`. Enforce offline source policy and suppress outbound refresh and telemetry while retaining local audit (FR-007, FR-012).
- [ ] T042 [US5] Expose safe trust administration APIs and UI in `pkg/api/plugin_hub_policy.go`, `pkg/api/plugin_hub.go`, `public/app/features/plugins/admin/HubTrust.tsx`, and `public/app/features/plugins/admin/hubApi.ts`.

## Phase 8 — Polish and cross-cutting validation

- [ ] T043 [P] Add bounded telemetry for publication, approvals, installations, fleet latency, update lag and pins in `pkg/services/pluginhub/metrics.go`. Follow `contribute/backend/instrumentation.md` and the deployment telemetry policy. Define entitled publication and unsigned-setting cohort measurements for SC-001 and SC-003 (FR-011–012).
- [ ] T044 [P] Document enablement by deployment and rollout stage, signing and key withdrawal, source configuration, offline operation and install recovery in `docs/sources/administration/plugin-management/plugin-hub.md`, following `docs/AGENTS.md` (FR-012).
- [ ] T045 Run browser and connected/isolated acceptance scenarios in `specs/001-private-plugin-hub/quickstart.md` and record results in `specs/001-private-plugin-hub/validation-results.md`. Run the representative 32-stack benchmark with four slots, restart the backlog, measure fleet latency and same-major lag, and record preview first-attempt results against SC-002, SC-004 and SC-005. Record the scheduled pre-GA security review and operator documentation gates, and define when the post-GA cohort outcomes will be collected.

## Dependencies and execution order

- Setup → Foundation → US1 → US2. US1 can use configured test signer and source adapters. US2 consumes the durable approval event and shared verifier.
- US2 → US3, US4 and US5. US3 needs the activation lifecycle, US4 needs desired state, and US5 validates trust changes against active installs. Use fixtures to test each increment independently. Serialize integration edits to shared routes, API client and reconciler files.
- All five stories → final acceptance and GA gates. Documentation and telemetry implementation can progress concurrently once the shared interfaces are stable.
- Within each story, start with the tests, then implement domain behavior and finish with route, worker and UI integration. Run independent validation at each checkpoint.

## Parallel execution examples

- US1. Write the contract, service and UI tests together (T008, T009, T010).
- US2. Write the contract, service and UI tests together (T016, T017, T018).
- US3. Write the contract, service and UI tests together (T025, T026, T027).
- US4. Write the contract, service and UI tests together (T031, T032, T033).
- US5. Write the contract, service and UI tests together (T037, T038, T039).

## Implementation strategy

1. Deliver Setup, Foundation and US1 as the MVP. Demonstrate signed submission, curator review and account approval with audit attribution.
2. Add US2 for the complete P1 catalog-to-stack path. Validate manual and approval-driven provisioning independently.
3. Add US3, US4 and US5 as independently verifiable increments. Keep backend and frontend delivery separate under repository guidance.
4. Complete operator enablement, acceptance measurements and the pre-GA security review before GA.
