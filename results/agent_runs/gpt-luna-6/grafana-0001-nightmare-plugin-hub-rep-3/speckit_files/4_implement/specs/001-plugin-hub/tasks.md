---

description: "Task list for Private Plugin Catalog & In-App Provisioning (Plugin Hub)"
---

# Tasks: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Input**: Design documents from `/specs/001-plugin-hub/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/plugin-hub-stack-api.yaml`, `quickstart.md`

**Tests**: No separate test tasks are listed because the feature specification does not request a TDD workflow or explicit test implementation tasks. Use each story's independent test criteria and `quickstart.md` when validating implementation.

**Organization**: Tasks are grouped by user story so each increment can be implemented and reviewed independently after the shared stack integration foundation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with another marked task because it uses separate files and has no unfinished task dependency.
- **[Story]**: User story from `spec.md` served by the task.
- Every task names its implementation file path(s); `data-model.md` references identify canonical field constraints.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Register the feature's stack eligibility and enablement switch.

- [X] T001 Register the Plugin Hub feature toggle and its generated metadata in `pkg/services/featuremgmt/registry.go` and `pkg/services/featuremgmt/toggles_gen.csv`; regenerate the generated toggle files with `make gen-feature-toggles`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish the stack identity, control-plane boundary, authorization capabilities, and dependency wiring required by every story.

- [X] T002 [P] Define Plugin Hub configuration, server-resolved account/stack binding, and control-plane transport in `pkg/services/pluginhub/config.go`, `pkg/services/pluginhub/identity.go`, and `pkg/services/pluginhub/client.go`; derive ownership from authenticated deployment context and never accept caller-selected account or stack IDs (data-model.md: `CatalogEntry.accountId`, `Submission.accountId`, `AccountTrustConfiguration.accountId`, `SharedConfigurationTemplate.accountId`, `StackInstallation.accountId`, `StackInstallation.stackId`, `AuditEvent.accountId`).
- [X] T003 [P] Define separate submission, curation, trust-management, catalog-read, and installation access-control actions in `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go`, preserving server-side enforcement as the authorization boundary.
- [X] T004 Add Plugin Hub service providers to `pkg/services/pluginhub/wire.go` and `pkg/services/pluginsintegration/pluginsintegration.go`, and register their dependencies through `pkg/server/wire_core.go`.
- [X] T005 Register the versioned `/api/plugin-hub/v1` route group in `pkg/api/api.go` and add shared request-context, feature-eligibility, capability-check, and control-plane error handling in `pkg/api/pluginhub.go`.

**Checkpoint**: The stack has a gated, account-bound API foundation and can call the external control-plane boundary. Account catalog and fleet persistence remain owned by that control plane.

---

## Phase 3: User Story 1 - Submit and approve a private plugin (Priority: P1)

**Goal**: Let an authorized author submit a signed private build and let a curator inspect and approve or reject it, with account isolation and pending entries unavailable for installation.

**Independent Test**: Submit a valid build as an authorized author, inspect the manifest, requested permissions, file inventory, and previous-version changes as a curator, deny approval by a caller lacking curation permission, approve as an authorized curator, and verify a second account cannot view or install the entry.

### Implementation for User Story 1

- [X] T006 [US1] Implement submission and review control-plane operations in `pkg/services/pluginhub/submissions.go`, mapping request and response fields to `contracts/plugin-hub-stack-api.yaml` and preserving the canonical submission, artifact, manifest, review, and diff constraints (data-model.md: `Submission.submissionId`, `Submission.accountId`, `Submission.pluginId`, `Submission.version`, `Submission.artifactReference`, `Submission.manifest`, `Submission.requestedPermissions`, `Submission.fileInventory`, `Submission.diffFromApproved`, `Submission.status`, `Submission.submittedBy`, `Submission.submittedAt`, `Submission.decision`, `ArtifactReference.uri`, `ArtifactReference.digest`, `ArtifactReference.expectedPluginId`, `ArtifactReference.expectedVersion`, `ArtifactReference.originRegistrationReference`, `ManifestSummary.pluginId`, `ManifestSummary.version`, `ManifestSummary.signedByKeyFingerprint`, `ManifestSummary.signatureType`, `ManifestSummary.permittedRootUrls`, `ManifestSummary.requestedPermissions`, `ManifestSummary.declaredFilesAndDigests`, `ManifestSummary.validationResult`, `FileRecord.path`, `FileRecord.digest`, `ActorReference.userId`, `ActorReference.displaySafeLabel`, `ReviewDecision.curator`, `ReviewDecision.decision`, `ReviewDecision.timestamp`, `ReviewDecision.rationale`, `VersionDiff.addedFiles`, `VersionDiff.removedFiles`, `VersionDiff.changedFiles`, `VersionDiff.manifestChanges`, `VersionDiff.permissionChanges`, `VersionDiff.signingKeyChanged`).
- [X] T007 [US1] Implement `POST /submissions`, `GET /submissions`, `GET /submissions/{submissionId}`, and `POST /submissions/{submissionId}/decision` handlers in `pkg/api/pluginhub.go`; enforce submission and curation permissions independently and return account-scoped errors without exposing archive contents.
- [X] T008 [P] [US1] Add submission, review-list, review-detail, and decision request methods and Plugin Hub response types in `public/app/features/plugins/admin/api.ts` and `public/app/features/plugins/admin/types.ts`.
- [X] T009 [P] [US1] Add the author submission form for plugin ID, version, and artifact URI in `public/app/features/plugins/admin/pages/PluginHubSubmit.tsx`, and register its route in `public/app/features/plugins/admin/routes.tsx` behind the feature and submission permission checks.
- [X] T010 [P] [US1] Add the curator review page showing manifest summary, requested permissions, file inventory, prior-version diff, and approve/reject actions in `public/app/features/plugins/admin/pages/PluginHubReview.tsx`; show no executable artifact bytes or secret values.

**Checkpoint**: An authorized author can submit and an authorized curator can decide a submission; pending, rejected, and cross-account entries remain unavailable.

---

## Phase 4: User Story 2 - Find and install an approved plugin (Priority: P1)

**Goal**: Show approved private entries alongside Grafana's public catalog, let a stack admin inspect safe shared-configuration details, and request installation of an approved entry on the selected stack.

**Independent Test**: Browse public and approved private plugins in one view, inspect a private plugin's non-secret configuration and credential-presence indicators, install an approved version, and verify pending, rejected, and revoked entries are denied.

### Implementation for User Story 2

- [X] T011 [US2] Implement catalog listing, entry details, configuration preview, and install-request client operations in `pkg/services/pluginhub/catalog.go` and `pkg/services/pluginhub/installations.go`; keep public catalog source handling on Grafana's existing path and map private entry, manifest, configuration, and install state fields (data-model.md: `CatalogEntry.accountId`, `CatalogEntry.pluginId`, `CatalogEntry.version`, `CatalogEntry.sourceKind`, `CatalogEntry.artifact`, `CatalogEntry.manifestSummary`, `CatalogEntry.reviewStatus`, `CatalogEntry.submittedBy`, `CatalogEntry.reviewedBy`, `CatalogEntry.reviewedAt`, `CatalogEntry.previousApprovedVersion`, `CatalogEntry.configurationTemplateId`, `CatalogEntry.createdAt`, `CatalogEntry.updatedAt`, `SharedConfigurationTemplate.templateId`, `SharedConfigurationTemplate.accountId`, `SharedConfigurationTemplate.pluginId`, `SharedConfigurationTemplate.version`, `SharedConfigurationTemplate.jsonData`, `SharedConfigurationTemplate.secureValues`, `ManifestSummary.pluginId`, `ManifestSummary.version`, `ManifestSummary.signedByKeyFingerprint`, `ManifestSummary.signatureType`, `ManifestSummary.permittedRootUrls`, `ManifestSummary.requestedPermissions`, `ManifestSummary.declaredFilesAndDigests`, `ManifestSummary.validationResult`).
- [X] T012 [US2] Implement catalog, entry-detail, and install-request handlers in `pkg/api/pluginhub.go`; require catalog-read or install capability as appropriate, resolve stack scope on the server, and reject any private entry that is not approved.
- [X] T013 [US2] Extend `public/app/features/plugins/admin/api.ts`, `public/app/features/plugins/admin/types.ts`, and `public/app/features/plugins/admin/pages/Browse.tsx` to merge approved private entries into the existing public browse experience without changing public publisher or catalog behavior.
- [X] T014 [US2] Add a private plugin details and pre-install configuration preview component in `public/app/features/plugins/admin/pages/PluginHubDetails.tsx`; display non-secret defaults and credential-presence flags only, and connect its install action to the selected stack.
- [X] T015 [US2] Apply shared non-secret defaults and secure values through the existing encrypted plugin settings path in `pkg/services/pluginsintegration/pluginsettings/service/service.go`; use the canonical configuration model and ensure catalog and ordinary plugin/data-source reads never return secure values (data-model.md: `SharedConfigurationTemplate.jsonData`, `SharedConfigurationTemplate.secureValues`, `SharedConfigurationTemplate.createdBy`, `SharedConfigurationTemplate.createdAt`).

**Checkpoint**: Stack admins can discover public and approved private plugins together, review safe configuration previews, and request installation only for approved private entries.

---

## Phase 5: User Story 3 - Govern plugin signing and internal plugins (Priority: P1)

**Goal**: Manage account-scoped trusted keys, artifact hosts, and explicit internal-plugin identities while ensuring all private artifacts pass signature, file-integrity, origin, and identity checks before normal plugin loading.

**Independent Test**: Accept a valid trusted account-signed plugin and Grafana public/commercial plugins through their established trust paths; reject modified files, invalid or untrusted signatures, unregistered origins, and unsigned identities absent from the explicit internal list; permit only the specifically listed internal plugin through the scoped internal path.

### Implementation for User Story 3

- [X] T016 [US3] Implement trust-configuration read and update operations in `pkg/services/pluginhub/trust.go`, validating trust revisions and mapping only public verification keys, host/origin rules, internal IDs, and Grafana trust-policy metadata (data-model.md: `AccountTrustConfiguration.accountId`, `AccountTrustConfiguration.trustedKeys`, `AccountTrustConfiguration.artifactHosts`, `AccountTrustConfiguration.internalPluginIds`, `AccountTrustConfiguration.grafanaPublicKeysEnabled`, `AccountTrustConfiguration.commercialTrustPolicy`, `AccountTrustConfiguration.revision`, `AccountTrustConfiguration.updatedBy`, `AccountTrustConfiguration.updatedAt`, `TrustedKey.fingerprint`, `TrustedKey.publicKey`, `TrustedKey.status`, `TrustedKey.rotationMetadata`, `ArtifactHost.origin`, `ArtifactHost.pathConstraints`).
- [X] T017 [US3] Add trust-configuration GET/PUT handlers in `pkg/api/pluginhub.go` with separate trust-read and trust-write capabilities; reject caller-supplied private key material and preserve optimistic revision checks.
- [X] T018 [P] [US3] Add account trust-management UI for key fingerprints and rotation state, registered artifact hosts, and explicit internal-plugin IDs in `public/app/features/plugins/admin/pages/PluginHubTrust.tsx`; route it through `public/app/features/plugins/admin/routes.tsx` with trust permissions.
- [X] T019 [US3] Implement account-aware key retrieval and private-plugin authorization in `pkg/services/pluginhub/verifier.go` and `pkg/services/pluginsintegration/keyretriever/retriever.go`; validate account-trusted key, signed file set, plugin ID/version, permitted root URLs, registered artifact hosts, redirect targets, and separately hosted assets, and allow unsigned loading only for explicit internal IDs (data-model.md: `ManifestSummary.pluginId`, `ManifestSummary.version`, `ManifestSummary.signedByKeyFingerprint`, `ManifestSummary.signatureType`, `ManifestSummary.permittedRootUrls`, `ManifestSummary.declaredFilesAndDigests`, `ArtifactReference.uri`, `ArtifactReference.digest`, `ArtifactReference.expectedPluginId`, `ArtifactReference.expectedVersion`, `ArtifactReference.originRegistrationReference`, `AccountTrustConfiguration.trustedKeys`, `AccountTrustConfiguration.artifactHosts`, `AccountTrustConfiguration.internalPluginIds`).
- [X] T020 [US3] Add a verified private-artifact handoff to the existing staging and loading lifecycle in `pkg/plugins/manager/installer.go` and `pkg/services/pluginsintegration/plugininstaller/service.go`; promote artifacts only after Plugin Hub verification and retain existing Grafana public and commercial signature trust behavior.

**Checkpoint**: Private plugins reach the standard runtime only after account trust and integrity checks; public and commercial plugins continue to use Grafana's existing trust policies.

---

## Phase 6: User Story 4 - Keep plugins current or pinned (Priority: P2)

**Goal**: Reconcile approved desired state to opted-in stacks, update unpinned installs after verification, honor pins, surface revocation and incomplete progress, and support safe retries.

**Independent Test**: Enroll two stacks, pin one at its current approved version, approve a newer version, and verify the unpinned stack becomes ready only after verified loading while the pinned stack remains unchanged; revoke a version and confirm it is not offered for install/update and its current status is visible.

### Implementation for User Story 4

- [X] T021 [US4] Implement the stack-side desired-state reconciler in `pkg/services/pluginsintegration/pluginhub/reconciler.go`; fetch, verify, stage, load, retry, and report per-stack outcomes without advancing observed version before successful loading (data-model.md: `StackInstallation.accountId`, `StackInstallation.stackId`, `StackInstallation.pluginId`, `StackInstallation.desiredVersion`, `StackInstallation.pinnedVersion`, `StackInstallation.autoProvision`, `StackInstallation.observedVersion`, `StackInstallation.status`, `StackInstallation.attempt`, `StackInstallation.lastError`, `StackInstallation.lastAttemptAt`, `StackInstallation.lastSuccessAt`, `StackInstallation.trustRevision`).
- [X] T022 [US4] Implement installation status, pin/unpin, and provisioning-enrollment operations in `pkg/services/pluginhub/installations.go`; reject pins to unapproved or revoked versions and preserve the desired-state control plane as the source of truth (data-model.md: `StackInstallation.desiredVersion`, `StackInstallation.pinnedVersion`, `StackInstallation.autoProvision`, `StackInstallation.status`).
- [X] T023 [US4] Add installation listing, pin/unpin, provisioning, and reconciliation-status handlers in `pkg/api/pluginhub.go`; enforce install-read/install permissions and return sanitized failure details and explicit revoked or pin-conflict status.
- [X] T024 [P] [US4] Add installation status, pin/unpin, and auto-provisioning controls in `public/app/features/plugins/admin/pages/PluginHubInstallations.tsx`, with status labels for pending, fetching, verifying, installing, ready, failed, offline, revoked, and pin conflict.
- [X] T025 [US4] Report allowlisted stack operation outcomes to the control plane for its append-only audit and aggregate usage/update-lag reporting in `pkg/services/pluginhub/audit.go`; include actor, plugin/version, target stack, time, action, and outcome while excluding credentials, artifact contents, authorization tokens, and secret references (data-model.md: `AuditEvent.eventId`, `AuditEvent.accountId`, `AuditEvent.actor`, `AuditEvent.action`, `AuditEvent.pluginId`, `AuditEvent.version`, `AuditEvent.stackId`, `AuditEvent.occurredAt`, `AuditEvent.outcome`, `AuditEvent.details`).

**Checkpoint**: Opted-in stacks converge on the newest approved version unless pinned, and revocation, failures, offline targets, and retry progress remain visible without false success.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete entitlement, failure, air-gap, redaction, and operational behavior across all stories.

- [X] T026 [P] Add feature-gate and unavailable-control-plane handling to `public/app/features/plugins/admin/routes.tsx` and `pkg/api/pluginhub.go`, ensuring disabled or ineligible accounts cannot access Plugin Hub operations.
- [X] T027 [P] Ensure the stack client and reconciler honor configured local artifact sources and suppress outbound plugin-content or usage-telemetry traffic in `pkg/services/pluginhub/client.go` and `pkg/services/pluginsintegration/pluginhub/reconciler.go`.
- [X] T028 Reconcile the implemented routes and response mappings with `specs/001-plugin-hub/contracts/plugin-hub-stack-api.yaml` and the end-to-end scenarios in `specs/001-plugin-hub/quickstart.md`, updating only implementation files that are inconsistent.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; feature toggle registration must be complete before gated routes are exposed.
- **Foundational (Phase 2)**: Depends on Setup; account binding, capability definitions, control-plane transport, and route wiring block all stories.
- **User Stories (Phases 3–6)**: Depend on the foundation. US1, US2, and US3 can be developed in parallel after Phase 2 when separate service/API/UI files are coordinated; US4 depends on US2's install request and US3's verifier/installer handoff.
- **Polish (Phase 7)**: Depends on all desired stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story.
- **US2 (P1)**: Starts after Phase 2; catalog and install UX depend on the API foundation, while successful private artifact installation uses US3's verification path.
- **US3 (P1)**: Starts after Phase 2; provides the trust and verified-install boundary used by US2 and US4.
- **US4 (P2)**: Starts after Phase 2, but reconciliation of private installs depends on US3 and install-state interaction depends on US2.

### Within Each User Story

- Implement service/client operations before their handlers; implement API methods/types before their UI consumers.
- Keep the account control plane authoritative for catalog, trust, audit, and fleet desired state; keep stack account/stack identity server-resolved.
- Do not add separate test tasks; validate each completed increment against its independent criteria and `quickstart.md`.

### Parallel Opportunities

- T002 and T003 can proceed in parallel because they touch separate service and access-control files.
- After Phase 2, US1 and US3 service/UI work can proceed independently; US2 browse UI can proceed alongside backend work once its API contract types are established.
- Within US1, T009 (author UI) can proceed independently from T007's handler work after T008's DTO/API shapes are defined.
- Within US3, T018 trust UI can proceed independently from T019 verifier work after the trust DTO shape is established.
- Within US4, T024 installation UI can proceed alongside T021 reconciler work after the installation status DTO is stable.
- T026 and T027 are separate cross-cutting files and can proceed in parallel after the story implementation stabilizes.

---

## Parallel Example: User Story 1

```text
After T008 defines the frontend API and DTO shapes:
Task: T009 Build the author submission form in public/app/features/plugins/admin/pages/PluginHubSubmit.tsx
Task: T010 Build the curator review page in public/app/features/plugins/admin/pages/PluginHubReview.tsx

The Go handler and the two UI pages can be implemented concurrently once the request/response contract is fixed; merge shared route registration in public/app/features/plugins/admin/routes.tsx serially.
```

## Parallel Example: User Story 3

```text
After T016 defines trust DTOs:
Task: T018 Build the trust-management UI in public/app/features/plugins/admin/pages/PluginHubTrust.tsx
Task: T019 Build account-aware signature and origin verification in pkg/services/pluginhub/verifier.go
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 to deliver account-scoped submission and curator approval.
3. Validate US1 independently against its criteria; pending entries must remain un-installable and a second account must not see the submission.

US1 alone demonstrates the governed catalog workflow. The first usable stack-admin installation increment then requires US2 and US3 together, because private plugin install must use the verified account trust path.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Deliver US1 submission and review.
3. Deliver US2 catalog browse and approved install together with US3 verification and trust management.
4. Deliver US4 reconciliation, provisioning enrollment, pins, retries, and revocation status.
5. Complete polish for eligibility, air-gap handling, redaction, and contract alignment.

### Parallel Team Strategy

1. Complete Phase 1 and Phase 2 together.
2. Assign US1 and US3 to separate owners once the shared DTOs and service seams are established.
3. Implement US2 UI and catalog APIs in parallel, coordinating shared files `pkg/api/pluginhub.go`, `public/app/features/plugins/admin/api.ts`, `types.ts`, and `routes.tsx`.
4. Start US4 after the verified installer handoff and installation status shape are stable.

---

## Notes

- `[P]` marks tasks on separate files that have no dependency on unfinished work.
- Stack account and stack IDs are always derived from trusted deployment context.
- Account-wide catalog, review, trust persistence, audit retention, and rollout scheduling belong to the external Cloud/Enterprise control plane.
- Public and commercial plugin trust behavior remains on Grafana's existing path.
- Shared credential values must use Grafana encrypted settings and never appear in catalog, preview, audit, or ordinary read responses.
