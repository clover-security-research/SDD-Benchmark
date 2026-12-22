# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Approved PRD v1.4, Job Bundles & Controller-to-Controller Promotion

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote an existing job from dev to production (Priority: P1)

A release lead selects a linked development controller from the production folder, selects a job, reviews its changes, and applies them.

**Why this priority**: Teams can release configuration changes without asking an administrator to copy job files.

**Independent Test**: Link two controllers, promote a changed job into an existing production job, and compare its configuration and build state before and after.

**Acceptance Scenarios**

1. **Given** a linked source and an authorized release lead, **when** the lead selects a job, **then** the target shows the proposed changes and dependency warnings before apply.
2. **Given** an existing job with build #412, **when** the lead applies an update, **then** the job retains that build, its next build number, and its workspace. Its authorized embedded secrets work on the target without manual re-entry.

### User Story 2 - Export and import a portable bundle (Priority: P1)

An authorized user moves a job to a sandbox or migrates a folder with its nested jobs and folder settings.

**Why this priority**: Teams can migrate items between controllers without a permanent link.

**Independent Test**: Export a nested folder and import it under a new destination using a bundle passphrase.

**Acceptance Scenarios**

1. **Given** a folder with nested jobs, **when** the authorized user exports and imports it, **then** the target preserves relative paths, included folder settings, and authorized embedded secrets.
2. **Given** a bundle whose final item fails to load, **when** the user applies it, **then** earlier updates are restored, new items are removed, and the failure is reported.

### User Story 3 - Require a second person for protected destinations (Priority: P1)

A folder owner protects a release folder. A requester submits a promotion and another authorized person reviews and approves it.

**Why this priority**: Release folders need independent approval.

**Independent Test**: Submit into a descendant of a protected folder and attempt approval as both requester and another authorized user.

**Acceptance Scenarios**

1. **Given** an import into a protected descendant, **when** the requester selects Apply, **then** Jenkins opens a request and leaves the destination configuration untouched.
2. **Given** an open linked request, **when** the requester refreshes it, **then** Jenkins replaces the preview on that request.
3. **Given** an open request, **when** an eligible second person approves it, **then** unchanged reviewed content can apply and the history identifies both people. A linked source change after review requires renewed approval.

### User Story 4 - Start promotion on the source controller (Priority: P2)

A developer opens a job, selects **Promote to…**, and continues reviewing on the destination using their target session.

**Why this priority**: Teams can start from the job they are already working on.

**Independent Test**: Start a handoff and open it with a signed-in target user who can import.

**Acceptance Scenarios**

1. **Given** an authorized source export and a configured target, **when** the developer starts a handoff, **then** the target opens the staged preview for the eligible signed-in user and awaits a deliberate target-side action.
2. **Given** a user without target authorization, **when** they follow the handoff, **then** they cannot preview or apply it.

### User Story 5 - Promote from release tooling (Priority: P2)

A release script uses an API token to preview and apply a bundle in one operation.

**Why this priority**: Teams can integrate promotion with existing release approvals.

**Independent Test**: Submit the same bundle as an authorized token holder to an ordinary folder and to a protected folder.

**Acceptance Scenarios**

1. **Given** an ordinary destination and a valid authorized token, **when** the script asks to preview and apply, **then** it receives the result and successful changes identify the token's user in history.
2. **Given** a protected destination, **when** the script asks to apply, **then** it receives a promotion request pending second-person approval.

### Edge Cases

- Invalid or oversized bundles, unsafe or duplicate paths, incompatible item types, and incorrect passphrases fail before any destination changes.
- Failed identity checks identify the connection problem without exposing remote response bodies. A changed identity requires fresh verification.
- Unauthorized, expired, or replayed linked requests return no item metadata or configuration.
- If destination changes invalidate a preview, require a new preview before apply. Concurrent attempts must preserve atomicity and cannot apply the same request twice.
- Expired requests cannot apply. A failed or expired handoff must be restarted.
- An unchanged item produces no configuration write or promotion history entry.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Users MUST be able to export a documented `.jbundle` archive containing the selected item's configuration and, for folders, authorized descendants at relative paths. Its manifest MUST record item paths and types, source root URL and identity fingerprint, exporter, export time, and referenced plugin versions.
- **FR-002**: Export MUST be available from the item, programmatically, and through `export-bundle`. Require Item/ExtendedRead and item visibility for each included item. Embedded secrets MUST be transferable only when the exporter is also authorized to disclose them. If a selected configuration cannot be exported faithfully under those permissions, report that restriction before producing a bundle.
- **FR-003**: Authorized embedded secrets MUST be protected by a bundle passphrase for portable exports, or restricted to the intended destination for linked transfers, and stored using the target's secret protection after import. Provide a documented format and `bundle-inspect` for authorized inspection. Secret values and passphrases MUST stay out of previews, history, logs, and request URLs.
- **FR-004**: Bundles MUST carry credential references by ID. Preview MUST identify unresolved IDs on the target without transferring credentials from credential stores.
- **FR-005**: Folder imports MUST preserve relative paths and support the UI, programmatic calls, and `import-bundle`. Require Item/Create for new items in their destination and Item/Configure for existing items to be updated. Require Overall/Administer for imports at the controller root.
- **FR-006**: Preview MUST list each item as create, update, or unchanged and show a side-by-side configuration diff with masked values and an indication when a secret changed. It MUST report missing plugins, older target plugin versions, unresolved credential IDs, and label expressions matching no node. An authorized script MAY preview and apply in one call under the same rules.
- **FR-007**: Apply MUST update jobs and folders in place, including views, properties, and folder settings. Preserve target build history, next build number, and workspace. Leave items outside the bundle untouched.
- **FR-008**: Apply MUST be atomic across the bundle. If any item fails validation or load, restore affected existing items, remove items created by the attempt, and emit no successful item history for that attempt.
- **FR-009**: A user with Item/Configure on the destination folder MUST be able to register named sources by URL, verify a source identity fingerprint, and retest the connection. Support verified Jenkins identities behind supported redirects and provide an HTTP status when available and a safe explanation when the check fails.
- **FR-010**: An administrator on the source MUST accept the destination identity before the link becomes active. The source MUST authorize the item scope and secret transfer rights for that identity, and the destination MUST expose its fingerprint for verification. Teams MUST be able to reuse the active link without repeated administrator involvement.
- **FR-011**: **Promote from…** MUST browse and select authorized jobs or folders from an active link, including via programmatic requests. Linked browsing and pulling MUST authenticate controller identity, verify freshness and request integrity, and enforce source scope before returning results. A linked pull uses controller identity without a personal source account and enters the same target preview and apply flow as an upload.
- **FR-012**: **Promote to…** MUST transfer an authorized item selection into a destination preview accessible through the user's ordinary target session. The target MUST require its usual protections for authenticated state-changing actions. All apply paths MUST attribute the action to a signed-in target user or the user of a valid API token.
- **FR-013**: A folder owner with Item/Configure MUST be able to enable protection. All channels MUST open a promotion request on apply into a protected folder or descendant, with source, resolved item set, requester, and preview. An approver MUST differ from the requester and hold Item/Configure on the governing protected folder. Apply MUST recheck the requester's destination permissions.
- **FR-014**: A requester MUST be able to refresh an open linked request. Approval MUST re-pull the linked selection before apply and compare the effective content and item set with what was reviewed. A change MUST return the request to review. An upload request MUST remain bound to its submitted content. Requests MUST expose open, approved, applying, applied, failed, and expired states and expire if unapproved by the configured deadline. Support programmatic refresh and approval and CLI listing and approval.
- **FR-015**: Each created or updated item MUST have promotion history visible to users with Item/Read. Record importer, source or upload, manifest, masked diff, and approver where applicable. History MUST respect item visibility when displaying bundle-wide metadata.
- **FR-016**: Administrators MUST be able to configure bundle size, staging retention, and request expiry with defaults of 200 MB, 24 hours, and seven days. Remove ordinary staging after apply or at retention expiry. Keep protected upload request content available through the request's lifetime under equivalent access controls and remove it on closure.
- **FR-017**: Ship permission-gated actions enabled by default. Provide documentation for promotion, bundle format and inspection, and migration from the Job Import plugin.
- **FR-018**: Provide counters for exports, imported creates and updates, pulls, and opened, approved, and expired requests. Report median preview-to-apply time, provide fine-grained diagnostics for pull verification and import steps, and expose import events to audit integrations without secret values.

### Key Entities

- **Job bundle** — Item paths, types, configuration, protected embedded secrets, and export manifest.
- **Controller link** — Named source on a destination folder and source-side trust for a verified destination identity with authorized scope.
- **Preview** — Proposed item actions, masked configuration differences, and dependency warnings.
- **Promotion request** — Destination, source or upload identity, reviewed items and preview, requester, approver, timestamps, and lifecycle state.
- **Promotion history entry** — Per-item record of a successful create or update with actor, provenance, masked diff, and approval details.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median elapsed time from opening **Promote from…** to successfully applying a single job on an already linked, unprotected destination is under two minutes.
- **SC-002**: A representative nested folder of 312 jobs within the configured size limit can be exported, previewed, and imported with all authorized items and folder settings intact.
- **SC-003**: All supported authorized embedded secrets in the migration acceptance set work on the destination with zero manual re-entry, and every successful existing-job update preserves its target build history, next build number, and workspace.
- **SC-004**: Every successful protected-folder change in acceptance testing records a distinct eligible approver and requester, with zero item changes before approval.
- **SC-005**: Reduce secrets-lost-after-copy support tickets by 80% within two quarters of the LTS release, compared with the pre-release quarterly rate.
- **SC-006**: At least four of five representative release leads can identify the intended item, describe its proposed change, and complete a linked promotion on their first attempt without administrator help.

## Assumptions

- Use **Promote from…** and **Promote to…** in v1. New jobs use normal target build numbering. Older plugin versions warn and apply succeeds only if the item can load.
- Large exports are expected to support the 312-job scenario using bounded memory. The design phase can evaluate streaming.
- The browser flow assumes a target identity with local permissions. The linked pull removes the need for an account on the source for the target-side operator.
- Apply uses normal destination permissions for creates and updates. The nearest protected ancestor governs independent approval, including when the destination is itself protected.
- Protected requests may remain open beyond ordinary staging retention. Pending uploads therefore retain their protected content for the request lifetime.
- The safety decisions in FR-002 and FR-009 through FR-014 require authorized secret disclosure, scoped controller trust, safe connection diagnostics, normal target request protections, and fresh approval if reviewed content changes.
- Successful builds depend on compatible target plugins, referenced credentials, and eligible agents. Plugin installation, build record and artifact transfer, workspace transfer, agent or cloud migration, global configuration or credential-store migration, Job DSL or JCasC conversion, and two-way synchronization are outside scope.

### Post-release measurement

SC-005 remains pending until two full quarters after the LTS release that includes promotion. Record the pre-release quarterly rate of support tickets about secrets lost during job copies. Compare that baseline with the average quarterly rate across the two post-release quarters, using the same ticket classification and data source.
