---

description: "Task list for Private Plugin Catalog & In-App Provisioning (Plugin Hub)"
---

# Tasks: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Input**: Design documents from `/specs/001-plugin-hub/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: Included because the plan and quickstart specify Go, React, and API contract validation for this feature.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. The account control plane is an external dependency; tasks implement Grafana's stack-side client and integration.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Enable the feature through Grafana's generated feature-toggle system.

- [X] T001 Add the Plugin Hub feature toggle in `pkg/services/featuremgmt/registry.go` and regenerate the definitions with `make gen-feature-toggles`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish the stack-side service, authenticated control-plane boundary, shared API gating, authorization, and verification hooks required by all stories.

- [X] T002 Define the stack-facing Hub models in `pkg/services/pluginhub/models.go`, covering CatalogEntryVersion, AccountTrustConfiguration and TrustedSigningKey, StackPluginAssignment, Stack PluginInstall resource mapping, SharedConfigurationTemplate, and AuditEvent; cite canonical fields in `data-model.md`: `CatalogEntryVersion.accountID`, `CatalogEntryVersion.pluginID`, `CatalogEntryVersion.version`, `CatalogEntryVersion.sourceKind`, `CatalogEntryVersion.artifactURL`, `CatalogEntryVersion.artifactDigest`, `CatalogEntryVersion.signatureType`, `CatalogEntryVersion.manifestSummary`, `CatalogEntryVersion.fileInventory`, `CatalogEntryVersion.sharedTemplateID`, `CatalogEntryVersion.lifecycleState`, `CatalogEntryVersion.submittedBy`, `CatalogEntryVersion.submittedAt`, `CatalogEntryVersion.decisionBy`, `CatalogEntryVersion.decisionAt`, `CatalogEntryVersion.decisionReason`, `AccountTrustConfiguration.accountID`, `AccountTrustConfiguration.trustedKeys`, `AccountTrustConfiguration.trustedOrigins`, `AccountTrustConfiguration.internalPluginIDs`, `AccountTrustConfiguration.updatedBy`, `AccountTrustConfiguration.updatedAt`, `TrustedSigningKey.keyID`, `TrustedSigningKey.publicKey`, `TrustedSigningKey.fingerprint`, `TrustedSigningKey.keyType`, `TrustedSigningKey.status`, `TrustedSigningKey.createdAt`, `TrustedSigningKey.revokedAt`, `StackPluginAssignment.accountID`, `StackPluginAssignment.stackID`, `StackPluginAssignment.pluginID`, `StackPluginAssignment.desiredVersion`, `StackPluginAssignment.autoUpdate`, `StackPluginAssignment.pinnedVersion`, `StackPluginAssignment.sharedConfigRef`, `StackPluginAssignment.reconcileState`, `StackPluginAssignment.installedVersion`, `StackPluginAssignment.updatedAt`, `StackPluginAssignment.errorCode`, `Stack PluginInstall resource.metadata.namespace`, `Stack PluginInstall resource.metadata.name`, `Stack PluginInstall resource.spec.id`, `Stack PluginInstall resource.spec.version`, `Stack PluginInstall resource.spec.url`, `Stack PluginInstall resource.install-source annotation`, `Stack PluginInstall resource.status`, `SharedConfigurationTemplate.templateID`, `SharedConfigurationTemplate.accountID`, `SharedConfigurationTemplate.pluginID`, `SharedConfigurationTemplate.version`, `SharedConfigurationTemplate.publicSettings`, `SharedConfigurationTemplate.credentialFields`, `SharedConfigurationTemplate.secretRefs`, `AuditEvent.namespace`, `AuditEvent.subjectUID`, `AuditEvent.verb`, `AuditEvent.outcome`, `AuditEvent.object`, `AuditEvent.extra`, and `AuditEvent.observedAt`.
- [X] T003 Define the authenticated, account-scoped control-plane client interface and adapter in `pkg/services/pluginhub/controlplane.go` for catalog, submission/review, trust, stack assignment, install descriptor, status, and aggregate usage operations in `contracts/control-plane-client.md`; resolve account identity from trusted server context, never request data.
- [X] T004 Register the `/api/plugins/hub` route group and common feature, license, and account eligibility gates in `pkg/api/api.go`, returning the contract's unavailable/forbidden responses while leaving existing plugin routes unchanged.
- [X] T005 Add separate Hub submission, curation/trust administration, and installation authorization actions in `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go`.
- [X] T006 Implement Hub signature policy inputs and fail-closed verification integration in `pkg/services/pluginhub/verification.go` and `pkg/services/pluginsintegration/pipeline/steps.go`, reusing existing manifest, key, origin, and file-integrity verification rather than changing the global unsigned-plugin setting.
- [X] T007 Implement the service constructor and API dependency injection in `pkg/services/pluginhub/service.go` and `pkg/api/http_server.go`, injecting the control-plane client, verifier, install-resource adapter, audit, and secret services through `ServerOptions.PluginHubService`. Cloud/Enterprise supplies deployment-specific control-plane credentials and identity.
- [X] T008 Add safe structured Hub audit and aggregate usage adapters in `pkg/services/pluginhub/service.go` using `pkg/apiserver/auditing` and `pkg/infra/usagestats`; exclude artifacts, manifest blobs, secret values/references, and unsafe errors.

**Checkpoint**: Shared gates, authorization, account identity, service dependencies, and verification entry points are ready for story implementation.

---

## Phase 3: User Story 1 - Submit and approve a private plugin (Priority: P1) 🎯 MVP

**Goal**: Let an authorized account author submit a signed private build and let a curator inspect, approve, or reject it with an auditable, account-isolated lifecycle.

**Independent Test**: Submit a valid signed build as an authorized author, inspect its manifest, files, permissions, and prior-version diff as a curator, then approve it and confirm it is available only within that account; verify unauthorized decisions and duplicate versions are rejected.

### Tests for User Story 1

- [X] T009 [P] [US1] Add service tests for private submission validation, account-scoped duplicate rejection, review material, and lifecycle transitions in `pkg/services/pluginhub/service_test.go`.
- [X] T010 [P] [US1] Add API contract tests for submit, review, approve/reject, permission denial, eligibility gates, and cross-account isolation in `pkg/api/pluginhub_test.go`.

### Implementation for User Story 1

- [X] T011 [US1] Implement signed private build submission, digest and manifest identity checks, optional non-secret template registration, and submitted-state persistence through the control-plane client in `pkg/services/pluginhub/service.go`; enforce `CatalogEntryVersion.pluginID`, `CatalogEntryVersion.version`, `CatalogEntryVersion.artifactURL`, `CatalogEntryVersion.artifactDigest`, `CatalogEntryVersion.signatureType`, `CatalogEntryVersion.sharedTemplateID`, `CatalogEntryVersion.lifecycleState`, `CatalogEntryVersion.submittedBy`, and `CatalogEntryVersion.submittedAt` as defined in `data-model.md`.
- [X] T012 [US1] Implement curator review retrieval with bounded manifest summary, normalized file inventory, requested permissions, and prior approved-version diff in `pkg/services/pluginhub/service.go`; enforce `CatalogEntryVersion.manifestSummary`, `CatalogEntryVersion.fileInventory`, and `CatalogEntryVersion.accountID` as defined in `data-model.md`.
- [X] T013 [US1] Implement atomic approve/reject decisions, lifecycle conflict handling, and decision attribution in `pkg/services/pluginhub/service.go`; enforce `CatalogEntryVersion.lifecycleState`, `CatalogEntryVersion.decisionBy`, `CatalogEntryVersion.decisionAt`, and `CatalogEntryVersion.decisionReason` as defined in `data-model.md`.
- [X] T014 [US1] Add submission, review, and decision HTTP handlers matching `contracts/plugin-hub-stack-api.yaml` in `pkg/api/pluginhub.go`, deriving actor/account context server-side and returning safe errors.
- [X] T015 [P] [US1] Implement author submission and curator review/decision pages in `public/app/features/plugins/hub/pages/SubmitPage.tsx` and `public/app/features/plugins/hub/pages/ReviewPage.tsx`, showing manifest, file, permission, and version-diff data without secret values.
- [X] T016 [US1] Add Hub submission/review API methods and query/mutation state in `public/app/features/plugins/hub/api.ts` and `public/app/features/plugins/hub/state/`, then connect the pages to authorization-aware loading and decision flows.

**Checkpoint**: An authorized author can submit a private version and a curator can independently review and decide it; account and role checks are enforced server-side.

---

## Phase 4: User Story 2 - Find and install an approved plugin (Priority: P1)

**Goal**: Let stack admins browse public and approved private catalog entries, review configuration, and install a selected plugin only after source, integrity, signature, permission, and secret-handling checks pass.

**Independent Test**: Browse public and private entries, install an approved entry into an eligible stack, and verify it loads only after trusted source and signature checks; verify untrusted/modified artifacts and unauthorized installs fail without activation, and secrets never appear in reads.

### Tests for User Story 2

- [X] T017 [P] [US2] Add service and installer tests for catalog source labels, source and redirect allowlists, digest/signature/file verification, install authorization, and preservation of the active version after failure in `pkg/services/pluginhub/verification_test.go` and `pkg/services/pluginhub/service_test.go`.
- [X] T018 [P] [US2] Add API tests for catalog/install responses, safe credential handling, eligibility, and forbidden installation in `pkg/api/pluginhub_test.go`.
- [X] T019 [P] [US2] Add React tests for source/signature labels, install confirmation, non-secret settings, credential field descriptions, and hidden secret values in `public/app/features/plugins/hub/pages/CatalogPage.test.tsx`.

### Implementation for User Story 2

- [X] T020 [US2] Implement unified catalog listing with public descriptors from the public source and account-scoped private entries from the control plane in `pkg/services/pluginhub/service.go`; enforce `CatalogEntryVersion.accountID`, `CatalogEntryVersion.sourceKind`, and `CatalogEntryVersion.lifecycleState` as defined in `data-model.md`.
- [X] T021 [US2] Implement initial URL and every-redirect origin validation against normalized registered origins in `pkg/services/pluginhub/verification.go`, rejecting unregistered or unreachable sources before artifact activation.
- [X] T022 [US2] Implement approved-entry installation orchestration, target-stack membership checks, descriptor validation, and desired-version assignment through the control-plane client and `apps/plugins` install resource adapter in `pkg/services/pluginhub/service.go` and `pkg/services/pluginhub/store.go`; enforce `StackPluginAssignment.accountID`, `StackPluginAssignment.stackID`, `StackPluginAssignment.pluginID`, `StackPluginAssignment.desiredVersion`, and `StackPluginAssignment.reconcileState` as defined in `data-model.md`.
- [X] T023 [US2] Map Hub desired installs into the existing `apps/plugins` resource and reconcile through `pkg/services/pluginsintegration/installsync/syncer.go`; enforce `Stack PluginInstall resource.metadata.namespace`, `Stack PluginInstall resource.metadata.name`, `Stack PluginInstall resource.spec.id`, `Stack PluginInstall resource.spec.version`, `Stack PluginInstall resource.spec.url`, `Stack PluginInstall resource.install-source annotation`, and `Stack PluginInstall resource.status` as defined in `data-model.md`.
- [X] T024 [US2] Connect account signing keys, public signing keys, signed manifest origins, and internal-ID policy to the existing installer/load boundary through `pkg/services/pluginhub/verification.go` and the optional signature-policy hook in `pkg/services/pluginsintegration/pipeline/steps.go`; the deployment supplies the stack identity resolver and account trust client. Invalid signatures or changed contents are never bypassed.
- [X] T025 [US2] Apply shared public settings and write-only credentials through the injected `SharedConfigWriter` in `pkg/services/pluginhub/service.go`; enforce `SharedConfigurationTemplate.publicSettings`, `SharedConfigurationTemplate.credentialFields`, and `SharedConfigurationTemplate.secretRefs` as defined in `data-model.md`, and redact secret values from responses and errors. Installation fails closed if deployment has not supplied its Grafana Secrets Manager/plugin secure settings adapter.
- [X] T026 [US2] Add catalog listing and install HTTP handlers matching the stack API contract in `pkg/api/pluginhub.go`, including sanitized installation status responses.
- [X] T027 [P] [US2] Implement catalog browsing, source/signature labels, entry details, configuration review, and target-stack selection in `public/app/features/plugins/hub/pages/CatalogPage.tsx` and `public/app/features/plugins/hub/pages/InstallPage.tsx`.
- [X] T028 [US2] Add catalog, stack-selection, installation, and status API methods/state in `public/app/features/plugins/hub/api.ts` and `public/app/features/plugins/hub/state/`, keeping credentials write-only and out of cached read state.
- [X] T029 [US2] Report submissions, approvals, installs, update lag, and pin coverage through configured aggregate telemetry in `pkg/services/pluginhub/service.go`, enforcing local-only or disabled reporting and no external artifact/telemetry traffic for custom-source air-gapped mode. The service defaults to local-only; deployments opt in to the control-plane usage reporter explicitly.

**Checkpoint**: Public/private catalog entries can be installed to eligible stacks through verified sources and the existing runtime boundary; configuration secrets remain protected.

---

## Phase 5: User Story 3 - Trust first-party plugins without weakening general verification (Priority: P2)

**Goal**: Let account admins manage trusted public signing material, account public keys/origins, and account-scoped legacy internal plugin IDs without enabling unsigned plugins globally.

**Independent Test**: Verify a private plugin signed by an active account key and an allowed origin, allow a designated legacy unsigned internal ID, and reject an undesignated unsigned plugin, revoked/untrusted key, bad origin, invalid signature, or modified file.

### Tests for User Story 3

- [X] T030 [P] [US3] Add trust-policy tests for key activation/revocation, origin canonicalization, internal-ID scope, public signing keys, and non-bypass of invalid signatures in `pkg/services/pluginhub/verification_test.go`.
- [X] T031 [P] [US3] Add API tests for trust reads/writes, account-admin authorization, key redaction, and account isolation in `pkg/api/pluginhub_test.go`.

### Implementation for User Story 3

- [X] T032 [US3] Implement account trust configuration retrieval and validated updates through the control-plane client in `pkg/services/pluginhub/service.go`; enforce `AccountTrustConfiguration.accountID`, `AccountTrustConfiguration.trustedKeys`, `AccountTrustConfiguration.trustedOrigins`, `AccountTrustConfiguration.internalPluginIDs`, `AccountTrustConfiguration.updatedBy`, and `AccountTrustConfiguration.updatedAt` as defined in `data-model.md`.
- [X] T033 [US3] Validate signing-key identity, public key/fingerprint, key type, active/revoked status, and lifecycle metadata in `pkg/services/pluginhub/verification.go`; enforce `TrustedSigningKey.keyID`, `TrustedSigningKey.publicKey`, `TrustedSigningKey.fingerprint`, `TrustedSigningKey.keyType`, `TrustedSigningKey.status`, `TrustedSigningKey.createdAt`, and `TrustedSigningKey.revokedAt` as defined in `data-model.md`.
- [X] T034 [US3] Implement account-scoped internal plugin ID policy and trusted public key availability at the installer boundary in `pkg/services/pluginsintegration/pipeline/steps.go`, allowing only matching legacy unsigned IDs and never overriding invalid or modified signature results.
- [X] T035 [US3] Add trust GET/PUT handlers matching `contracts/plugin-hub-stack-api.yaml` in `pkg/api/pluginhub.go`, enforcing account-admin permissions and excluding private signing material.
- [X] T036 [P] [US3] Implement account trust management UI for public keys, registered origins, and internal plugin IDs in `public/app/features/plugins/hub/pages/TrustPage.tsx`.
- [X] T037 [US3] Add trust read/update API methods and state in `public/app/features/plugins/hub/api.ts` and `public/app/features/plugins/hub/state/`.

**Checkpoint**: Account trust settings affect only that account's verification policy; existing global plugin verification defaults remain unchanged.

---

## Phase 6: User Story 4 - Keep fleet plugins current with controlled pins (Priority: P2)

**Goal**: Reconcile approved versions independently across opted-in stacks, update unpinned installs within the installed major version, preserve pinned versions, and audit all actions.

**Independent Test**: Install one plugin on two stacks, pin one stack, approve a newer compatible version, and verify only the unpinned stack updates after verification; confirm failed updates preserve the prior active version and stack failures do not block other stacks.

### Tests for User Story 4

- [X] T038 [P] [US4] Add service/reconciliation tests for auto-update eligibility, major-version boundaries, pin set/clear, per-stack failures, and last-verified-version preservation in `pkg/services/pluginhub/service_test.go` and `pkg/services/pluginsintegration/installsync/syncer_test.go`.
- [X] T039 [P] [US4] Add API tests for installation status and pin changes, including audit attribution and account/stack authorization in `pkg/api/pluginhub_test.go`.
- [X] T040 [P] [US4] Add UI tests for installed version, desired version, update state, and pin/unpin behavior in `public/app/features/plugins/hub/pages/InstallPage.test.tsx`.

### Implementation for User Story 4

- [X] T041 [US4] Implement fleet update discovery and per-stack assignment reconciliation, limiting automatic updates to the installed major version and skipping revoked or pinned versions in `pkg/services/pluginhub/service.go`; enforce `StackPluginAssignment.autoUpdate`, `StackPluginAssignment.pinnedVersion`, and `StackPluginAssignment.desiredVersion` as defined in `data-model.md`. `ReconcileUpdates` is exposed for the platform scheduler; this repository does not configure a Hub-specific scheduler.
- [X] T042 [US4] Persist per-stack reconciliation outcomes and safe error codes while preserving the last verified active version in `pkg/services/pluginhub/store.go`; enforce `StackPluginAssignment.reconcileState`, `StackPluginAssignment.installedVersion`, `StackPluginAssignment.updatedAt`, and `StackPluginAssignment.errorCode` as defined in `data-model.md`.
- [X] T043 [US4] Implement pin set/clear and approved-version validation through the control-plane client in `pkg/services/pluginhub/service.go`, synchronizing the pinned and desired versions atomically.
- [X] T044 [US4] Add installation listing and pin mutation handlers matching `contracts/plugin-hub-stack-api.yaml` in `pkg/api/pluginhub.go`.
- [X] T045 [US4] Emit structured audit events for submission, decision, trust/key change, install, pin, update, revocation, and supported authorization failures in `pkg/services/pluginhub/service.go`; enforce `AuditEvent.namespace`, `AuditEvent.subjectUID`, `AuditEvent.verb`, `AuditEvent.outcome`, `AuditEvent.object`, `AuditEvent.extra`, and `AuditEvent.observedAt` as defined in `data-model.md`.
- [X] T046 [P] [US4] Implement installation status, update controls, and pin/unpin interactions in `public/app/features/plugins/hub/pages/InstallPage.tsx`.
- [X] T047 [US4] Add installation listing and pin mutation API methods/state in `public/app/features/plugins/hub/api.ts` and `public/app/features/plugins/hub/state/`.

**Checkpoint**: Stack updates reconcile independently, pins hold selected approved versions, and failed updates leave the active verified version intact.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Validate the complete experience against the contract and preserve additive behavior.

- [X] T048 [P] Add cross-story regression coverage for disabled Hub behavior and unchanged instance-local plugin installs in `pkg/api/pluginhub_test.go` and `pkg/services/pluginsintegration/plugininstaller/service_test.go`.
- [X] T049 [P] Complete Hub page routing, navigation, loading/error/empty states, and authorization-aware visibility in `public/app/features/plugins/hub/`.
- [X] T050 Run the focused scenarios in `specs/001-plugin-hub/quickstart.md` and record any implementation gaps in the relevant service, API, verifier, reconciliation, or UI tasks.

**T050 validation record (2026-12-22):** Focused Go service/API/pipeline tests, plugin install/sync tests, Hub Jest tests, ESLint, Prettier, and `pnpm typecheck` passed. Full end-to-end scenarios requiring an account control-plane deployment, licensed test stack, signed artifact fixtures, and a Secrets Manager test backend could not run in this repository environment. The account identity resolver, Hub service, verification/key policy, secure configuration writer, and telemetry mode are injected interfaces for Cloud/Enterprise deployment wiring. `ReconcileUpdates` is exposed to the deployment scheduler; this repository does not configure a Hub-specific scheduler. Existing instance-local installation and signature defaults remain unchanged.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; generates the feature-toggle definitions used by the API gate.
- **Foundational (Phase 2)**: Depends on Setup and blocks all stories; establishes the service, control-plane identity boundary, route gates, RBAC, install mapping, verification hooks, and audit/telemetry adapters.
- **User Stories (Phase 3+)**: Depend on the Foundational phase. US1 is the catalog approval MVP. US2 depends on approved catalog entries from US1 and uses preconfigured trust from the control plane. US3 manages trust policy used by US2 verification; trust management may be developed after US2 because installs can consume account trust already provisioned by the control plane. US4 depends on install and reconciliation behavior from US2.
- **Polish (Phase 7)**: Depends on all desired user stories being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on another story.
- **User Story 2 (P1)**: Starts after Phase 2 and requires US1's approved catalog lifecycle before end-to-end install journeys can be completed. Its stack-side verifier consumes trust data through the foundational control-plane boundary.
- **User Story 3 (P2)**: Starts after Phase 2; the trust management surface is independently testable, while its policy is consumed by US2's verifier.
- **User Story 4 (P2)**: Requires US2 installation and stack reconciliation. It can proceed after US2's install resource mapping and verification behavior are in place.

### Within Each User Story

- Story tests precede their implementation and cover the story's independent test criteria.
- Service and verification behavior precedes API/UI wiring that consumes it.
- Hub credentials remain write-only from submission through install and auditing.
- Control-plane failures and per-stack failures must preserve verified current state.

### Parallel Opportunities

- Within US1, T009 and T010 can be authored in parallel; T015 can proceed independently of backend implementation once the API contract is stable.
- Within US2, T017–T019 can be authored in parallel; catalog and install pages in T027 can be built in parallel with backend work after the API shape is agreed.
- Within US3, T030 and T031 can be authored in parallel; the trust page T036 can proceed against the contract independently of trust-service implementation.
- Within US4, T038–T040 can be authored in parallel; the status/pin UI task T046 can proceed against the contract while reconciliation behavior is implemented.
- Story work can be split across teams after the foundational phase, with US1 preceding end-to-end US2 and US2's install mapping preceding US4.

## Parallel Example: User Story 1

```bash
# Write focused tests in parallel:
Task: "Service lifecycle tests in pkg/services/pluginhub/service_test.go"
Task: "API contract and authorization tests in pkg/api/pluginhub_test.go"

# After the API contract is stable, build the review UI alongside backend work:
Task: "Author submission and curator review pages in public/app/features/plugins/hub/pages/SubmitPage.tsx and ReviewPage.tsx"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2 so the feature is gated, account-scoped, and connected to the control-plane boundary.
2. Complete Phase 3 to submit, review, approve, and reject private plugin versions.
3. Validate US1 independently using its service/API tests and the submission/review quickstart scenario.
4. Treat US1 as the first deliverable; installation, trust administration UI, and fleet reconciliation follow in their own increments.

### Incremental Delivery

1. Complete Setup + Foundational to establish the safe stack boundary.
2. Deliver US1 catalog submission and approval.
3. Deliver US2 catalog browsing and verified installation with secret-safe configuration.
4. Deliver US3 account trust administration and legacy internal-ID compatibility.
5. Deliver US4 fleet updates and pins; each stack reconciles independently.

### Parallel Team Strategy

1. Complete Setup and Foundational tasks together because they define shared service and security boundaries.
2. Split UI and backend work within each story after the API contract shape is stable.
3. Start US3 trust administration UI alongside US2 installation work; complete end-to-end verification coverage once both are integrated.
4. Start US4 after US2's desired-state and installer reconciliation path is available.

## Notes

- `[P]` tasks touch separate files and have no dependency on incomplete tasks.
- `[US#]` labels map implementation and test tasks to the corresponding specification story.
- Every task names its target repository path; data-model field citations point to the canonical definitions rather than duplicating their constraints.
- The account control-plane service itself is an external platform dependency, not implemented in this Grafana repository.
