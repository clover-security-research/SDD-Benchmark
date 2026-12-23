---
description: "Task list for Private Plugin Catalog & In-App Provisioning (Plugin Hub)"
---

# Tasks: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Input**: Design documents from `/specs/001-plugin-hub/`

**Prerequisites**: plan.md and spec.md; research.md, data-model.md, contracts/, quickstart.md

**Tests**: No separate test tasks are listed. The feature specification defines independent test criteria, but does not request automated test tasks.

**Organization**: Tasks are grouped by user story so each story can be implemented and reviewed as an increment.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the integration point within Grafana's existing plugin management architecture.

- [X] T001 Create the Plugin Hub service package and register its service provider in `pkg/services/pluginsintegration/pluginhub/service.go` and `pkg/services/pluginsintegration/pluginsintegration.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide trusted platform context, control-plane access, persistence, authorization, and stable errors used by all stories.

- [X] T002 [P] Define the typed server-side control-plane client and transport configuration in `pkg/services/pluginsintegration/pluginhub/client.go` and `pkg/services/pluginsintegration/pluginhub/client_dto.go`
- [X] T003 [P] Resolve trusted account, stack, actor, and entitlement context for Plugin Hub operations in `pkg/services/pluginsintegration/pluginhub/context.go` and `pkg/services/featuremgmt/registry.go`
- [X] T004 [P] Register distinct submit, curate, install, view, and account-admin access-control actions in `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go`
- [X] T005 Add stack-local installation and job persistence migration for `Stack Installation.accountId`, `Stack Installation.stackId`, `Stack Installation.pluginId`, `Stack Installation.installedVersion`, `Stack Installation.approvedDigest`, `Stack Installation.targetOrgId`, `Stack Installation.state`, `Stack Installation.pinnedVersion`, `Stack Installation.autoProvisionEnabled`, `Stack Installation.lastAttemptAt`, `Stack Installation.lastErrorCode`, and uniqueness `(stackId, pluginId)` as defined in `specs/001-plugin-hub/data-model.md`, in `pkg/services/sqlstore/migrations/plugin_hub_mig.go`
- [X] T006 [P] Implement stable Plugin Hub error codes, sanitized messages, and request correlation handling in `pkg/services/pluginsintegration/pluginhub/errors.go`

**Checkpoint**: Stories can use trusted account context, typed control-plane operations, access-control actions, and stack-local persistence.

---

## Phase 3: User Story 1 - Submit and approve a private plugin (Priority: P1)

**Goal**: Let authorized publishers submit immutable private plugin builds and curators review, approve, or reject them within the account boundary.

**Independent Test**: Submit a valid signed build, inspect its manifest, file inventory, permissions, signature, and prior-version diff as a curator, approve it, and confirm the exact version becomes visible to authorized stack admins. Verify unauthorized submission, review, and cross-account access are denied.

### Tests for User Story 1

- [X] T007 [P] [US1] Write failing service and API contract tests for account isolation, role separation, duplicate submissions, and validation outcomes in `pkg/services/pluginsintegration/pluginhub/submissions_test.go` and `pkg/api/pluginhub_test.go`
- [X] T008 [P] [US1] Write failing React tests for submission feedback and curator review details in `public/app/features/plugins/admin/PluginHubSubmission.test.tsx` and `public/app/features/plugins/admin/PluginHubReview.test.tsx`

### Implementation for User Story 1

- [X] T009 [P] [US1] Parse uploaded archives and derive manifest, file inventory, permission summary, signature validation, and prior-version diff in `pkg/services/pluginsintegration/pluginhub/submissions.go`; enforce `Submission.archive`, `Submission.parsedManifest`, `Submission.validationResults`, `Submission.fileInventory`, `Submission.permissionSummary`, `Submission.diff`, and `Submission.submittedBy` from `specs/001-plugin-hub/data-model.md`
- [X] T010 [US1] Implement account-scoped submission and decision orchestration in `pkg/services/pluginsintegration/pluginhub/reviews.go`; enforce `Catalog Entry.accountId`, `Catalog Entry.pluginId`, `Catalog Entry.version`, `Catalog Entry.source`, `Catalog Entry.artifactDigest`, `Catalog Entry.manifestSummary`, `Catalog Entry.signature`, `Catalog Entry.reviewState`, `Catalog Entry.submittedBy`, `Catalog Entry.submittedAt`, `Catalog Entry.reviewedBy`, `Catalog Entry.reviewedAt`, `Catalog Entry.reviewReason`, `Catalog Entry.previousApprovedVersion`, `Catalog Entry.templateId`, and uniqueness `(accountId, pluginId, version)` from `specs/001-plugin-hub/data-model.md`
- [X] T011 [US1] Expose submission upload, pending submission reads, submission detail, and approve/reject routes with server-side permission checks in `pkg/api/pluginhub.go`
- [X] T012 [P] [US1] Add the private plugin submission form and upload feedback in `public/app/features/plugins/admin/PluginHubSubmission.tsx`
- [X] T013 [P] [US1] Add curator review details for file lists, permissions, signature information, validation outcomes, and version diffs in `public/app/features/plugins/admin/PluginHubReview.tsx`
- [X] T014 [US1] Record submission and decision actor, action, plugin/version, target where applicable, event time, and sanitized outcome through the account audit adapter in `pkg/services/pluginsintegration/pluginhub/audit.go`, enforcing `Account Audit Event.account`, `Account Audit Event.actor`, `Account Audit Event.action`, `Account Audit Event.pluginId`, `Account Audit Event.version`, `Account Audit Event.targetStack`, `Account Audit Event.eventTime`, and `Account Audit Event.outcome` from `specs/001-plugin-hub/data-model.md`

---

## Phase 4: User Story 2 - Find and install an approved plugin (Priority: P1)

**Goal**: Let stack admins browse public and private plugins, review safe configuration previews, and install an exact approved version through Grafana's installer.

**Independent Test**: Browse public and approved private entries, inspect source/version and a template preview, then install a permitted version. Confirm an unregistered host, revoked/unapproved entry, invalid signature, or invalid additional asset fails before activation and leaves any working version intact; confirm secret values never appear in responses.

### Tests for User Story 2

- [X] T015 [P] [US2] Write failing tests for source allowlisting, asset integrity, staged install atomicity, and template secret redaction in `pkg/services/pluginsintegration/pluginhub/installer_test.go` and `pkg/services/pluginsintegration/pluginhub/templates_test.go`
- [X] T016 [P] [US2] Write failing React tests for catalog source labels, safe template previews, and install outcomes in `public/app/features/plugins/admin/PluginHubCatalog.test.tsx` and `public/app/features/plugins/admin/PluginHubInstall.test.tsx`

### Implementation for User Story 2

- [X] T017 [P] [US2] Merge approved private entries with the public Grafana catalog and retain explicit source and trust metadata in `pkg/services/pluginsintegration/pluginhub/catalog.go`; enforce `Catalog Entry.source`, `Catalog Entry.signature`, `Catalog Entry.reviewState`, and `Catalog Entry.accountId` from `specs/001-plugin-hub/data-model.md`
- [X] T018 [US2] Retrieve only the approved artifact source, validate registered hosts and redirects, verify archive and additional-asset integrity, and activate through the staged plugin installer in `pkg/services/pluginsintegration/pluginhub/installer.go` and `pkg/plugins/manager/installer.go`; bind each install to `Catalog Entry.artifactDigest` and `Catalog Entry.source` from `specs/001-plugin-hub/data-model.md`
- [X] T019 [US2] Build safe template previews and apply template values through protected plugin settings in `pkg/services/pluginsintegration/pluginhub/templates.go` and `pkg/services/pluginsintegration/pluginsettings/service/service.go`; enforce `Shared Configuration Template.publicValues`, `Shared Configuration Template.secretFieldDescriptors`, `Shared Configuration Template.protectedSecretReferences`, and `Catalog Entry.templateId` from `specs/001-plugin-hub/data-model.md`
- [X] T020 [US2] Expose catalog, entry detail, installation request, and installation status routes with view/install authorization in `pkg/api/pluginhub.go`
- [X] T021 [P] [US2] Add catalog source badges, plugin/version detail, safe template preview, and install selection UI in `public/app/features/plugins/admin/PluginHubCatalog.tsx` and `public/app/features/plugins/admin/PluginHubInstall.tsx`

---

## Phase 5: User Story 3 - Trust internal plugins without weakening instance-wide enforcement (Priority: P1)

**Goal**: Let account admins manage trusted keys and narrowly scoped internal plugin designations while preserving Grafana's normal signature enforcement and global unsigned-plugin configuration.

**Independent Test**: Accept a private plugin signed by an active account key and a public Grafana-signed plugin; reject modified, untrusted, invalid-origin, or invalid-signature plugins. Verify an internal designation affects only its exact account/plugin ID and does not change the global unsigned-plugin setting.

### Tests for User Story 3

- [X] T022 [P] [US3] Write failing policy and signature authorization tests for trusted key rotation, public Grafana signatures, scoped internal IDs, and unchanged global unsigned configuration in `pkg/services/pluginsintegration/pluginhub/policy_test.go` and `pkg/plugins/manager/signature/authorizer_test.go`
- [X] T023 [P] [US3] Write failing React tests for account-admin key, source, and internal-ID policy controls in `public/app/features/plugins/admin/PluginHubPolicy.test.tsx`

### Implementation for User Story 3

- [X] T024 [US3] Implement account-admin read/write operations for trusted keys, allowed sources, and internal plugin IDs in `pkg/services/pluginsintegration/pluginhub/policy.go`; enforce `Trusted Signing Key.accountId`, `Trusted Signing Key.keyId`, `Trusted Signing Key.publicKeyMaterial`, `Trusted Signing Key.state`, `Trusted Signing Key.validityTimestamps`, `Artifact Source Policy.accountId`, `Artifact Source Policy.sourceId`, `Artifact Source Policy.sourceClass`, `Artifact Source Policy.normalizedHostAllowlist`, `Artifact Source Policy.state`, `Artifact Source Policy.actor`, `Artifact Source Policy.timestamps`, `Internal Plugin Designation.accountId`, `Internal Plugin Designation.pluginId`, `Internal Plugin Designation.actor`, and `Internal Plugin Designation.timestamps` from `specs/001-plugin-hub/data-model.md`
- [X] T025 [US3] Add an account-scoped runtime key and internal-plugin policy provider to Grafana signature authorization in `pkg/plugins/manager/signature/authorizer.go`; preserve Grafana public-key verification and do not alter `PluginsAllowUnsigned`
- [X] T026 [US3] Expose policy routes with account-admin authorization and add key/source/internal-ID management UI in `pkg/api/pluginhub.go` and `public/app/features/plugins/admin/PluginHubPolicy.tsx`

---

## Phase 6: User Story 4 - Keep fleet plugins current with version control (Priority: P2)

**Goal**: Support account-wide provisioning opt-in, automatic updates for unpinned installations, pins, revocation visibility, and lifecycle audit/telemetry.

**Independent Test**: Install an approved plugin on opted-in and non-opted-in stacks, approve a newer version, and confirm only eligible unpinned stacks update. Pin one installation and confirm it stays fixed; verify an invalid update leaves the active version unchanged and a revoked version is blocked for future installs/updates but remains visible where already installed.

### Tests for User Story 4

- [X] T027 [P] [US4] Write failing tests for pinning, provisioning eligibility, idempotent update jobs, revocation, and failed-update preservation in `pkg/services/pluginsintegration/pluginhub/provisioning_test.go` and `pkg/services/pluginsintegration/pluginhub/jobs_test.go`
- [X] T028 [P] [US4] Write failing React tests for installation status, pins, provisioning opt-in, and revocation visibility in `public/app/features/plugins/admin/PluginHubInstallations.test.tsx`

### Implementation for User Story 4

- [X] T029 [US4] Implement stack pin, pin clearing, provisioning opt-in, and approval/revocation dispatch handling in `pkg/services/pluginsintegration/pluginhub/provisioning.go`; enforce `Stack Installation.pinnedVersion` and `Stack Installation.autoProvisionEnabled` from `specs/001-plugin-hub/data-model.md`
- [X] T030 [US4] Orchestrate idempotent installation/update jobs, retry state, revocation checks, and staged replacement in `pkg/services/pluginsintegration/pluginhub/jobs.go`; enforce `Installation Job.accountId`, `Installation Job.stackId`, `Installation Job.pluginId`, `Installation Job.requestedVersion`, `Installation Job.requestedDigest`, `Installation Job.targetOrgId`, `Installation Job.actorOrProvisioningReason`, `Installation Job.status`, `Installation Job.attemptTimestamps`, `Installation Job.sanitizedFailureCode`, and `Installation Job.requestId` from `specs/001-plugin-hub/data-model.md`
- [X] T031 [US4] Emit lifecycle audit events and bounded adoption, approval, install, update-lag, and pin telemetry while suppressing outbound content and telemetry in custom-source air-gapped mode in `pkg/services/pluginsintegration/pluginhub/audit.go` and `pkg/services/pluginsintegration/pluginhub/metrics.go`; enforce `Stack Audit/Telemetry Event.actor`, `Stack Audit/Telemetry Event.action`, `Stack Audit/Telemetry Event.plugin`, `Stack Audit/Telemetry Event.version`, `Stack Audit/Telemetry Event.stackTarget`, and `Stack Audit/Telemetry Event.timestamp` from `specs/001-plugin-hub/data-model.md`
- [X] T032 [US4] Expose installation status, pin changes, provisioning opt-in, and revocation visibility routes with install/admin authorization in `pkg/api/pluginhub.go`
- [X] T033 [P] [US4] Add installation/update status, pin controls, and provisioning opt-in UI in `public/app/features/plugins/admin/PluginHubInstallations.tsx`

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete integration and operational behavior across the user stories.

- [X] T034 Wire Plugin Hub routes, service dependencies, entitlement checks, and frontend feature gating into the existing plugin administration experience in `pkg/api/api.go`, `pkg/services/pluginsintegration/pluginhub/service.go`, and `public/app/features/plugins/admin/PluginHub.tsx`
- [X] T035 Add operational configuration for the server-side control-plane endpoint and credentials, and document the development setup in `conf/defaults.ini` and `docs/sources/administration/plugin-management/plugin-hub.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establish the service integration point first.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories. Complete trusted context, client, permissions, persistence, and error handling before story work.
- **User Stories (Phase 3+)**: Depend on Phase 2. The stories can be implemented in parallel after foundation, subject to shared API and audit file coordination.
- **Polish (Phase 7)**: Depends on all intended stories and completes route/UI/configuration integration.

### User Story Dependencies

- **User Story 1 (P1)**: Depends on Phase 2 only. Approval records the exact entry and can dispatch provisioning intent; actual stack installation is implemented in US4.
- **User Story 2 (P1)**: Catalog browsing can start after Phase 2. Completing private installation depends on the runtime trust provider in US3; public catalog/install work can proceed independently.
- **User Story 3 (P1)**: Depends on Phase 2 only. Supplies the key and scoped internal-plugin policy used by runtime verification in US2 installation.
- **User Story 4 (P2)**: Depends on Phase 2 and US2's staged install path for update activation; it can develop pin, opt-in, job, and status behavior independently of US1 review UI.

### Parallel Opportunities

- T002, T003, T004, and T006 touch separate foundational files and can proceed in parallel after T001; T005 is independent once the persistence shape is agreed from the data model.
- In US1, T009, T012, and T013 can proceed in parallel; T010 depends on submission validation, T011 exposes service operations, and T014 supplies the audit adapter used by decision handling.
- In US2, T017 and T021 can proceed in parallel; T018 depends on the approved catalog source contract, while T019 can proceed independently of the installer implementation.
- In US3, T024 and T026 can proceed in parallel; T025 depends on the policy provider contract from T024.
- In US4, T029, T031, and T033 can proceed in parallel; T030 uses persisted state from T005 and the activation path from T018; T032 exposes the completed service operations.
- Separate story teams can work in parallel after Phase 2, coordinating shared edits to `pkg/api/pluginhub.go`, `audit.go`, and the plugin admin route entrypoint.

## Parallel Example: User Story 1

```text
Task: "Parse uploaded archives and derive manifest, inventory, permissions, signature validation, and diff in pkg/services/pluginsintegration/pluginhub/submissions.go"
Task: "Add the private plugin submission form in public/app/features/plugins/admin/PluginHubSubmission.tsx"
Task: "Add curator review details in public/app/features/plugins/admin/PluginHubReview.tsx"
```

## Parallel Example: User Story 2

```text
Task: "Merge approved private entries with the public Grafana catalog in pkg/services/pluginsintegration/pluginhub/catalog.go"
Task: "Add catalog source badges and detail UI in public/app/features/plugins/admin/PluginHubCatalog.tsx"
Task: "Build safe template previews through protected plugin settings in pkg/services/pluginsintegration/pluginhub/templates.go"
```

## Parallel Example: User Story 3

```text
Task: "Implement trusted key, allowed source, and internal plugin policy operations in pkg/services/pluginsintegration/pluginhub/policy.go"
Task: "Add policy management UI in public/app/features/plugins/admin/PluginHubPolicy.tsx"
```

## Parallel Example: User Story 4

```text
Task: "Implement pin, provisioning opt-in, and dispatch handling in pkg/services/pluginsintegration/pluginhub/provisioning.go"
Task: "Add lifecycle audit and bounded telemetry in pkg/services/pluginsintegration/pluginhub/audit.go and metrics.go"
Task: "Add installation status and pin controls in public/app/features/plugins/admin/PluginHubInstallations.tsx"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2 to establish trusted context, control-plane access, access control, persistence, and error handling.
2. Complete Phase 3 to submit, review, and approve a verified private plugin.
3. Validate the independent US1 criterion before starting broader catalog and fleet rollout.

### Incremental Delivery

1. Deliver US1 submission and curation as the governed publication MVP.
2. Add US3 trust policy and US2 catalog/install in coordinated backend/frontend increments; complete US3 runtime trust enforcement before enabling private plugin activation in US2.
3. Add US4 fleet provisioning, pins, updates, revocation visibility, and lifecycle reporting.
4. Complete Phase 7 integration and configuration after the desired stories are implemented.

## Notes

- `[P]` marks tasks that touch separate files and have no dependency on unfinished tasks.
- `[US#]` maps each story task to the corresponding user story in `spec.md`.
- Data-model citations identify the canonical constrained fields in `data-model.md`; implementation should enforce those definitions instead of duplicating constraints in this task list.
