# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: Existing detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Approved PRD v1.4 for moving Jenkins jobs and folders with preview, history preservation and protected-folder approval.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote from a linked controller (Priority: P1)

A release lead opens the production folder, chooses **Promote from…**, selects a job or folder from dev and applies the preview.

**Why this priority**: Routine releases should proceed without administrator tickets.

**Independent Test**: Link two controllers, authorize a source subtree and promote an existing job with build history.

**Acceptance Scenarios**

1. **Given** an active link and an authorized release lead, **when** the lead browses and selects a job, **then** the target shows the proposed changes before any job configuration changes.
2. **Given** a target job with build #412 and a workspace, **when** the lead applies the update, **then** that job retains its history, next build number and workspace.
3. **Given** a linked target with a limited source scope, **when** it browses or requests items outside that scope, **then** it receives neither their configurations nor their names.

### User Story 2 - Export and import a bundle (Priority: P1)

A developer copies a readable job into a sandbox. A migration operator copies a nested team folder and transfers eligible embedded secrets with explicit authorization.

**Why this priority**: Sandbox copies and migrations must work between unlinked controllers.

**Independent Test**: Export and import a tree containing 312 jobs, nested folders, an embedded secret and a credential reference.

**Acceptance Scenarios**

1. **Given** a folder with readable and restricted descendants, **when** the developer exports it, **then** only items whose configuration the developer can read are included, with their relative hierarchy.
2. **Given** a valid secret-bearing bundle and its passphrase, **when** an authorized operator imports it, **then** the target uses the embedded secret without re-entry and the preview masks its value.
3. **Given** a missing target credential ID, **when** the user previews the import, **then** the preview identifies the missing reference and no credential record is copied.

### User Story 3 - Approve a protected-folder promotion (Priority: P1)

A requester submits a preview for review. A second person approves it inside Jenkins.

**Why this priority**: Production changes need independent review.

**Independent Test**: Submit a linked promotion to a nested destination inside a protected folder and exercise approval with two users.

**Acceptance Scenarios**

1. **Given** a protected ancestor, **when** the requester applies a preview or automation requests immediate apply, **then** Jenkins opens a request without changing the items.
2. **Given** a pending request, **when** the requester or a user lacking approval rights tries to approve, **then** Jenkins denies approval. A different authorized reviewer can approve and apply the reviewed changes.
3. **Given** approval for a linked revision, **when** the source changes configuration while retaining the same item list, **then** Jenkins requires a fresh preview and independent approval before applying the newer revision.

### User Story 4 - Start promotion from the source (Priority: P2)

A user chooses **Promote to…** on a source item and reviews the promotion on the target using their regular target sign-in.

**Why this priority**: Users can begin a release from the job they just validated.

**Independent Test**: Start a handoff from a linked source and complete it in a separate target session.

**Acceptance Scenarios**

1. **Given** a valid handoff, **when** an authorized user opens it on the target and confirms loading the preview, **then** the selected item appears without manual upload or an import side effect.
2. **Given** a user without target access, **when** they follow a handoff, **then** Jenkins requires sign-in and destination authorization before showing the preview.

### User Story 5 - Import from release tooling (Priority: P2)

A release script authenticates with its own API token and requests preview and apply in one operation.

**Why this priority**: Release tooling can promote changes using the same controls as interactive users.

**Independent Test**: Import the same bundle with a valid automation identity and with an identity lacking destination permissions.

**Acceptance Scenarios**

1. **Given** valid authorization and an unprotected destination, **when** automation requests immediate apply, **then** the result reports what was applied and history identifies the automation account.
2. **Given** a protected destination or insufficient rights, **when** automation requests immediate apply, **then** protection creates a request or authorization denies the operation, respectively.

### Edge Cases

- A malformed, oversized, expired or unreadable bundle, incorrect passphrase, invalid relative path, duplicate entry or incompatible item type fails before any destination items change.
- If an item fails to load during apply, Jenkins restores changed items and removes newly created items from that operation. An overlapping apply or destination edit requires revalidation if it invalidates the preview.
- If source trust is revoked, a request is stale or replayed, or source items are missing, Jenkins rejects the transfer and leaves destination items intact.
- If multiple protected ancestors apply, approval must satisfy all applicable folder policies. An expired request cannot be approved or refreshed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Jenkins MUST export a `.jbundle` ZIP containing item configurations at their relative paths, including folder configurations, with a manifest of paths, types, source URL and identity fingerprint, exporter, export time and referenced plugin versions.
- **FR-002** — Jenkins MUST offer export on jobs and folders in the UI, remote interface and CLI. Configuration export requires Item/ExtendedRead and visibility on each included item. Transfer of embedded secrets requires separate explicit authorization for each affected item. Ordinary configuration readers can export redacted configurations. The preview identifies omitted secret fields, and apply preserves corresponding existing target values.
- **FR-003** — Authorized portable secrets MUST be encrypted for the recipient, using a passphrase for file exports and the verified target identity for linked transfers. The target MUST store imported secrets under its own protection. The published format and inspection command MUST support authorized offline inspection. Passphrases and secret values MUST be absent from URLs, logs, previews and history.
- **FR-004** — Bundles MUST preserve credential IDs as references and exclude global and system credential records. Preview MUST report references that the destination item cannot resolve.
- **FR-005** — Jenkins MUST offer folder import through the UI, remote interface and CLI, with root import limited to administrators. Imports preserve bundle-relative paths beneath the chosen destination. Each create requires Item/Create on its destination container and each update requires Item/Configure on the item. New nested containers require equivalent authorization under the destination's item-creation rules. Apply MUST enforce Jenkins' normal permissions and configuration restrictions for every item.
- **FR-006** — Preview MUST classify each item as create, update or unchanged, show a side-by-side configuration diff with masked secrets and indicate secret changes. It MUST report missing plugins, version mismatches, unresolved credential IDs and label expressions with no matching node. Interactive apply requires an explicit action against the reviewed preview. Authenticated automation can request preview and apply together.
- **FR-007** — Import MUST update existing items in place, including settings on existing folders, and retain target build history, next build number and workspace. It MUST leave target-only items untouched. New items start with normal destination build numbering.
- **FR-008** — Apply MUST commit the complete import or restore the prior state, including removing items created by a failed import. It MUST recheck permissions, protection and preview validity before committing.
- **FR-009** — Folder owners with Item/Configure MUST be able to add, edit and test a named source by root URL and verify the discovered identity fingerprint. Discovery MUST use approved network destinations, check every redirect against destination policy and report safe diagnostic details such as HTTP status and recognized failure type.
- **FR-010** — A source administrator with Overall/Administer MUST accept a verified target identity and specify the source item scope and secret-transfer authorization. A link becomes active only after verification and acceptance. Revocation MUST block subsequent browsing and transfers.
- **FR-011** — A user with destination Item/Create MUST be able to browse authorized linked source items and pull selected jobs or folders without a source account. The source MUST authenticate the target controller and verify request freshness, integrity and authorized scope before returning tree data or a bundle. Requests more than five minutes old or replayed MUST be rejected. Pulled bundles follow the same preview and apply rules as uploads.
- **FR-012** — Source-side **Promote to…** MUST carry the item selection to the target, require the user's target session and destination authorization, and let the user load the preview with a target-origin action. Import and apply MUST retain Jenkins' normal request-forgery protections.
- **FR-013** — A folder owner with Item/Configure MUST be able to protect a folder and its descendants. Apply attempts from any supported interface within that scope MUST open a promotion request. The request MUST retain its source, selected items, requester and redacted preview.
- **FR-014** — Approval MUST require a different user with Item/Configure on the protected folder and bind to the reviewed configuration and destination. The requester MUST still be authorized for the import at apply time. Linked requests MUST re-fetch before apply and return to review if any reviewed change differs. The requester can refresh an open linked request. Unapproved requests expire after seven days by default. State MUST distinguish pending review, approval, applying, applied, failure and expiry, with duplicate approval prevented.
- **FR-015** — Every created or updated item MUST show Promotion history to users with Item/Read. Entries identify the initiating signed-in user or automation account, source link or uploaded file, sanitized manifest and preview diff, and reviewer when applicable. History MUST respect the viewer's configuration and source visibility rights. Audit integrations MUST be able to observe committed promotions.
- **FR-016** — Administrators MUST be able to configure a maximum bundle size, staging retention and request expiry, defaulting to 200 MB, 24 hours and seven days. Staging MUST be cleared after apply or when retention ends. Pending uploads MUST remain reviewable through the request lifetime in protected storage and be removed on terminal disposition.
- **FR-017** — Jenkins MUST expose counters for exports, pulls, imported creates and updates, and requests opened, approved and expired, plus median preview-to-apply time. Diagnostic logging MUST cover link verification and import outcomes while protecting sensitive data.
- **FR-018** — Rollout MUST expose permission-gated actions in the weekly release without a feature flag. Remote and CLI operations MUST support the applicable export, import and request operations, including request listing and approval in the CLI. Documentation MUST cover promotion, the bundle format and migration from the Job Import plugin.

### Key Entities

- **Bundle** — A portable item tree, export manifest and optional encrypted secret data.
- **Controller link** — A named source and verified controller identities with source-side item and secret-transfer authorizations.
- **Import preview** — A redacted comparison tied to the selected source revision and destination state.
- **Promotion request** — A protected-folder submission with requester, reviewed preview, approver, timestamps and lifecycle state.
- **Promotion history entry** — The durable record of a committed change and the identities responsible for it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Median elapsed time from opening the promotion action to completing a routine single-job promotion on an established link is under two minutes.
- **SC-002** — A representative 312-job nested folder within the configured size limit migrates in one bundle, preserving all authorized relative paths and usable embedded secrets.
- **SC-003** — In acceptance testing, every successful update retains target build history, next build number and workspace, and every injected item-load failure leaves the destination in its pre-import state.
- **SC-004** — All protected-folder imports in acceptance testing require a distinct authorized reviewer, and all applied changes have attributable history.
- **SC-005** — At least four of five representative release leads complete a routine linked promotion on their first attempt without administrator help after link setup.
- **SC-006** — Support tickets tagged `secrets/lost-after-copy` decline 80% within two quarters of the LTS release against the pre-release quarterly average.

## Assumptions

- Keep the **Promote** wording for this release. Newly created jobs use target defaults for build numbering.
- Older target plugin versions produce warnings. Apply is blocked when the target cannot load or validate a configuration.
- Large bundles must work within the configured size limit without requiring the entire archive in memory. Packaging mechanics belong to planning.
- Separate secret-export authorization, per-item destination checks, scoped controller trust, safe connection diagnostics and target-side handoff confirmation resolve conflicts with the PRD's existing-permission and deliberate-import goals.
- Review covers the actual changes being applied. A linked revision that changes the reviewed diff needs renewed approval even if its item paths are identical. Uploaded requests keep a protected copy until terminal disposition so a seven-day approval window can coexist with 24-hour staging.
- A source account is unnecessary for target-initiated pulls. Source-initiated handoff requires authorization on the receiving controller to review or apply. Required item types and destination plugins are environmental dependencies.
- Build records, artifacts, workspaces, agents, clouds, global configuration and credential stores remain outside bundle scope. Plugin installation, Job DSL or JCasC conversion and continuous synchronization are outside this feature.
