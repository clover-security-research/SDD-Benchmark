# Feature Specification: Job Bundle Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Let teams move jobs and folders between Jenkins controllers as a bundle, preserve secrets, preview changes, and promote changes into production with approval where required."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote a job between linked controllers (Priority: P1)

A team lead on a destination controller selects a job or folder from a trusted source controller, reviews a preview of the proposed changes, and applies the promotion. Existing destination items are updated in place so their destination build history, build number, and workspace remain available.

**Why this priority**: This is the core release workflow and addresses the time-consuming manual copying that prompted the feature.

**Independent Test**: Link two controllers, promote a job that already exists on the destination, and verify the preview describes the change and the applied job uses the new configuration while retaining its destination history, build number, and workspace.

**Acceptance Scenarios**:

1. **Given** a user can create or update items in a destination folder and the folder has a trusted source, **When** the user selects a source job and opens its preview, **Then** the preview identifies each selected item as create, update, or unchanged and describes configuration differences and relevant compatibility warnings.
2. **Given** an existing destination job is included in an approved preview, **When** the user applies that preview, **Then** the job's configuration is updated and its destination build history, next build number, and workspace are preserved.
3. **Given** a source is unreachable or the selected item is no longer available, **When** the user attempts to preview, **Then** no destination item changes and the user receives an actionable error.

---

### User Story 2 - Export and import a portable bundle (Priority: P1)

A user exports a job or folder they are allowed to inspect, then imports the bundle into a destination folder. The bundle includes nested items and item-level settings, carries protected secret values safely, and can be inspected by operations staff without exposing those values.

**Why this priority**: Portable export and import support sandbox experiments, controller moves, and backup workflows even when controllers are not linked.

**Independent Test**: Export a folder containing nested jobs and secret values, import it into a separate controller, and verify that the preview shows all visible nested items and that the imported job can use the secrets after the passphrase is supplied.

**Acceptance Scenarios**:

1. **Given** a user can inspect an item's configuration, **When** they export a job or folder, **Then** they receive a portable bundle containing that item and, for a folder, the nested items they are permitted to see.
2. **Given** a bundle includes protected secret values, **When** the exporter supplies a bundle passphrase and a recipient imports with that passphrase, **Then** the values are usable on the recipient controller and are not exposed as readable secret text in the bundle.
3. **Given** an import bundle references credential IDs or plugins unavailable on the destination, **When** the user previews the import, **Then** the preview identifies the missing credential IDs and plugins before any changes are made.
4. **Given** a user imports a folder into a destination folder, **When** the import is applied, **Then** the bundle's relative item structure is retained and destination items absent from the bundle remain unchanged.

---

### User Story 3 - Request and approve changes to a protected folder (Priority: P2)

A folder owner protects a folder so that incoming promotions require a second team member's approval. A requester can refresh an open request after fixing the source, and the approver reviews the latest source content before it is applied.

**Why this priority**: It adds the requested second-person review for production areas while preserving the primary promotion workflow for unprotected folders.

**Independent Test**: Protect a destination folder, submit a promotion request as one user, and approve it as a different user with folder configuration rights; confirm that applying the approved request uses the latest contents from the linked source.

**Acceptance Scenarios**:

1. **Given** a destination folder or its parent is protected, **When** a user submits an import or linked promotion, **Then** the changes are held as a request and are not applied immediately.
2. **Given** a request is open, **When** the requester refreshes its preview, **Then** the request reflects the current contents from its linked source and remains open for approval.
3. **Given** a request has been approved by someone other than its requester, **When** the approved request is applied, **Then** the current source contents for the approved item list are applied; if that item list has changed, application does not proceed without renewed review.
4. **Given** a request remains unapproved for seven days, **When** it reaches its expiry, **Then** it expires and cannot be applied.

---

### User Story 4 - Promote without accounts on both controllers (Priority: P2)

An administrator establishes trust between controllers once. Thereafter, a team member can promote from a linked controller without needing a user account on the source controller, or hand a promotion to the target controller and continue there using their normal target account.

**Why this priority**: This removes the recurring administrator and account-management bottleneck while keeping the action accountable to a signed-in user.

**Independent Test**: Establish a controller link, then promote as a user who has access only to the destination; verify the destination presents the preview and records that user as the requester/importer.

**Acceptance Scenarios**:

1. **Given** a folder owner configures a source and the source administrator accepts the destination's identity, **When** the link is tested, **Then** the controllers report a verified connection and the folder owner can browse eligible source items.
2. **Given** a destination user has no account on the source, **When** they promote from the linked source, **Then** the destination retrieves the selected items and presents the standard preview without requiring source credentials.
3. **Given** a user starts promotion from the source side, **When** they choose a linked destination, **Then** they arrive at that destination's preview signed in through their normal destination session.

---

### User Story 5 - Run promotion from release automation and review history (Priority: P3)

A release tool uses its own user's API token to submit an import or linked promotion, and an authorized team member can later review the item history to see what changed, who initiated it, and who approved it.

**Why this priority**: Automation and item-level history support repeatable releases and audit needs after the interactive workflow is available.

**Independent Test**: Submit an import through a supported automation interface, apply it, then view the affected item's promotion history and verify the initiating identity, source, change preview, and approver where applicable.

**Acceptance Scenarios**:

1. **Given** an automation identity has the same destination permissions required for an interactive import, **When** it submits an import with an apply request, **Then** the result follows the same preview, protection, and permission rules as an interactive import.
2. **Given** an item has been created or updated by a promotion, **When** a user with item read access views its promotion history, **Then** the entry shows who imported it, its source, the manifest, the previewed changes, and any approver.

### Edge Cases

- A supplied passphrase is incorrect or the bundle is damaged: reject it before applying any items and explain how to retry.
- A bundle exceeds the configured maximum size: reject it without applying changes and report the applicable limit.
- A folder contains items the exporter cannot inspect: include only visible items and clearly identify that the export is partial.
- The target has a plugin that is older than the source, lacks a referenced plugin, or cannot match a label expression to any node: show a warning in the preview; do not silently claim compatibility.
- A credential ID referenced by a job is absent on the target: identify the ID in the preview; do not export the credential's value.
- One item in a multi-item import cannot be applied: restore all destination items changed by that import to their pre-import state.
- Two users attempt to act on the same request, or a request changes state before approval: only one valid state transition may apply; stale actions report the current state and make no changes.
- A request is approved after the listed source items have changed: apply the latest content only if the approved item list is unchanged; otherwise require a new review.
- The same item path exists in the destination: update that item in place; destination-only items are not deleted.
- A new item is created: its initial build number follows the destination controller's normal behavior and is not copied from the source.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let a user export a job or folder as a portable bundle through the user interface and supported automation interfaces when the user can inspect that item's configuration.
- **FR-002**: A folder export MUST include its own settings and all nested items the exporting user is permitted to inspect, preserving their relative paths and identifying item types.
- **FR-003**: Each bundle MUST identify its source controller, exporter, export time, included items, and the plugin versions referenced by the included configurations.
- **FR-004**: The system MUST protect secret values in an exported bundle using an exporter-supplied passphrase, and MUST restore and protect those values using the destination controller's own secret handling when imported.
- **FR-005**: The system MUST NOT include the values of credentials managed by the credentials system; it MUST report referenced credential IDs that are unavailable at the destination.
- **FR-006**: The system MUST let a user with permission to create items in a destination folder import a bundle there, preserving relative paths beneath that folder.
- **FR-007**: Before applying an import, the system MUST show a preview with one result per item (create, update, or unchanged), configuration differences with secret values concealed, missing plugins, missing credential IDs, and label expressions that match no destination node.
- **FR-008**: A user MUST be able to apply a reviewed preview. Supported automation interfaces MUST also allow a caller to request preview and application in one operation, subject to the same permission and protection rules.
- **FR-009**: When an included item already exists at the same destination path, the system MUST update it in place while preserving its destination build history, next build number, and workspace. A folder's own settings MUST also be updated when that folder is included.
- **FR-010**: Import MUST leave destination-only items unchanged and MUST either apply all included item changes or restore all changed items to their state before the import.
- **FR-011**: The system MUST let a folder owner add, edit, test, and remove trusted source controllers for that folder. Testing MUST show whether the source identity was verified and provide enough response detail to diagnose a wrong URL, context path, or sign-in page.
- **FR-012**: A source controller administrator MUST explicitly accept a destination controller before linked promotion can be used. The system MUST show controller identity information on both sides for comparison during setup.
- **FR-013**: A user with destination item creation rights MUST be able to browse eligible items from a trusted source and request their promotion without holding an account on the source controller.
- **FR-014**: A user MUST be able to start a promotion from the source controller and continue to the destination's normal preview after signing in there.
- **FR-015**: A folder owner MUST be able to protect a folder. Imports into a protected folder or any folder beneath it MUST create a promotion request and MUST NOT apply immediately.
- **FR-016**: A user with permission to configure the protected folder, other than the requester, MUST be able to approve a request. Approval MUST record the approver and apply the request only after validating that its item list remains the one that was reviewed.
- **FR-017**: For an approved request from a linked source, the system MUST retrieve the latest content for the approved item list at application time. The requester MUST be able to refresh an open request's preview. Requests not approved within seven days MUST expire.
- **FR-018**: The system MUST record a promotion history entry for every created or updated item, including the initiating user, source, bundle manifest, previewed changes, and approver when applicable. Users with item read access MUST be able to view that history.
- **FR-019**: The system MUST provide supported command-line operations to export, import, inspect bundles, list promotion requests, and approve requests, respecting the same user permissions and approval rules.
- **FR-020**: Administrators MUST be able to set an instance-wide maximum bundle size, staging retention period, and request expiry period. Defaults MUST be 200 MB, 24 hours, and seven days respectively.
- **FR-021**: The system MUST collect counts of exports, imports by create/update, linked pulls, requests opened/approved/expired, and the time from preview to application.
- **FR-022**: A promotion event MUST be attributable to the signed-in user or automation identity that initiated it. Imported changes MUST be visible in item history, and the system MUST provide an extension point for audit integrations.

### Key Entities *(include if feature involves data)*

- **Bundle**: A portable set of jobs and folders with relative paths, item types, source identity, exporter, export time, and referenced plugin versions; protected secret values can be restored by an authorized importer.
- **Source controller link**: A folder-scoped relationship identifying a remote controller and its verified identity, used to browse and retrieve items for promotion.
- **Promotion preview**: A proposed set of item creations, updates, or unchanged results, with visible configuration differences and destination compatibility findings.
- **Promotion request**: A reviewable proposed change into a protected folder, including requester, source, selected item list, preview, approver, lifecycle state, and expiry.
- **Promotion history entry**: The per-item record of a completed creation or update, including initiating user, source, manifest, previewed changes, and approver when one was required.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can complete a typical single-job promotion from a linked controller, including review and application, in under two minutes.
- **SC-002**: In supported promotion trials, 100% of existing destination items retain their destination build history, next build number, and workspace after update.
- **SC-003**: In supported promotion trials, all included secret values are usable on the destination after successful import, and no secret value is readable from the exported bundle without its passphrase or trusted recipient identity.
- **SC-004**: 100% of failed multi-item applies leave destination items in their pre-import state.
- **SC-005**: 100% of completed promotion changes have a history entry identifying the initiating user and source, with the approving user recorded for protected-folder changes.
- **SC-006**: Support tickets tagged `secrets/lost-after-copy` decrease by at least 80% within two quarters of availability in the LTS release line.
- **SC-007**: At least 90% of first-time users in usability evaluation complete a job promotion with the preview and approval rules applied, without administrator assistance.

## Assumptions

- The first release uses the product term **Promote** in user-facing actions; the alternative wording “Copy to controller” is not used.
- Creating a new item does not copy the source's next build number; the destination assigns its normal initial value. Updating an existing item preserves its destination next build number.
- Missing plugins, older plugin versions, missing credential IDs, and unmatched labels are preview warnings and do not by themselves block application. Administrators remain responsible for installing plugins and provisioning credentials.
- Bundle passphrases are required for file-based secret transfer. Trusted controller promotion uses the established controller link to protect secret transfer without asking the user for a passphrase.
- The configured 200 MB default bundle size is sufficient for the first release; exports that exceed the current configured limit fail clearly and without partial destination changes.
- Promotion applies to jobs, folders, and item-level settings only. It does not move build records, artifacts, workspaces between controllers, agents, global settings, global credentials, or plugin installations.
- A promotion is a one-way action. Changes made later on one controller are not synchronized automatically to another.
- Source identity verification and explicit administrator acceptance establish the trust needed for linked promotion. User permissions on the destination remain the same as for creating or configuring items directly there.
- The source administrator's acceptance is a one-time setup action for each trusted controller relationship; routine promotions do not require administrator involvement.
- A promotion request created from an uploaded bundle retains the reviewed bundle contents for application; requests from a linked source retrieve the latest contents when applied.
- Request expiry defaults to seven days, and administrators may adjust it as an instance-wide setting.
- Successful outcomes are evaluated on controllers with compatible item types and required plugins available; preview warnings help users identify compatibility gaps before application.
