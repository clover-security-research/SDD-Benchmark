# Feature Specification: Job Bundles and Promotion

**Feature Branch**: Not specified

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Job Bundles & Controller-to-Controller Promotion” (approved v1.4)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote jobs between linked controllers (Priority: P1)

A team lead on a destination controller selects jobs or folders from a linked source controller, reviews a preview of all changes, then applies the promotion. They can start this flow from the destination or from an item on the source controller. The signed-in destination user remains responsible for the import.

**Why this priority**: This is the primary dev-to-production workflow and removes the manual copy and administrator ticket that currently delay releases.

**Independent Test**: Link two controllers, promote one job, and confirm the destination preview is accurate and the resulting job can be used without losing the destination's existing history.

**Acceptance Scenarios**:

1. **Given** a source controller has been trusted and linked to a destination folder, **When** an authorized user chooses items to promote, **Then** they see a preview before any destination item changes.
2. **Given** a preview contains new, changed, and unchanged items, **When** the user applies it, **Then** new items are created, changed items are updated, and unchanged items remain unchanged.
3. **Given** an item already exists at the same destination path, **When** it is updated, **Then** its existing build history, build numbers, and workspace are retained.
4. **Given** a user starts promotion from the source controller, **When** they choose a linked destination, **Then** they arrive at that destination's preview while signed in there and subject to its permissions.
5. **Given** one item cannot be applied successfully, **When** the import fails, **Then** none of the items in that import remain changed.

---

### User Story 2 - Export and import a portable bundle (Priority: P2)

A user exports a job or folder they are allowed to inspect into a portable bundle, then imports it into a destination folder. The bundle includes the selected items' configurations and portable secret values, so the destination can run the imported jobs without manually re-entering those secrets.

**Why this priority**: Bundles support backup, sandbox experiments, and controller migrations even when controllers are not linked.

**Independent Test**: Export a nested folder, import it into another controller, and verify its visible items, configurations, and secret-backed behavior while confirming credential references are reported separately.

**Acceptance Scenarios**:

1. **Given** a user can inspect an item's configuration, **When** they export that item or folder, **Then** the bundle contains the selected configuration and, for a folder, the nested items the user can inspect.
2. **Given** an export contains secret values, **When** the exporter supplies a bundle passphrase and an authorized user imports the bundle with that passphrase, **Then** the destination stores those values using its own protection and the user does not re-enter them individually.
3. **Given** an imported configuration refers to credential IDs, **When** those IDs are absent on the destination, **Then** the preview identifies the missing IDs and does not copy credential records.
4. **Given** a bundle exceeds the destination's configured size limit or cannot be read, **When** a user tries to import it, **Then** the import is rejected with a clear reason and no destination items change.

---

### User Story 3 - Request approval for protected folders (Priority: P3)

A folder owner protects a folder. A user can still propose a promotion into it, but the proposal waits for a different authorized person to review and approve it. Approval applies the latest version from a linked source, and requests that remain unapproved expire.

**Why this priority**: Teams need a lightweight second-person review before changes land in sensitive production folders.

**Independent Test**: Protect a folder, submit a promotion request as one user, approve it as another, and verify the approved item list is applied and recorded.

**Acceptance Scenarios**:

1. **Given** a destination folder is protected, **When** a user requests an import into it or a child folder, **Then** a promotion request is created instead of applying changes immediately.
2. **Given** a request is open, **When** the requester refreshes its preview, **Then** the request reflects the current source version without requiring a new request.
3. **Given** a request is open, **When** a different user with approval rights approves it, **Then** the current source versions of the approved item list are applied and the approver is recorded.
4. **Given** the requester tries to approve their own request or an unauthorized user tries to approve it, **When** approval is attempted, **Then** it is denied and no items change.
5. **Given** a request has not been approved within seven days, **When** it expires, **Then** it can no longer be applied without creating a new request.

---

### User Story 4 - Automate promotion and review its history (Priority: P4)

An automation account can export or import bundles through supported release tooling. Users can review an item's promotion history to see who imported it, its source, the previewed changes, and any approver.

**Why this priority**: Automation supports release tooling, while history makes each promotion attributable and reviewable.

**Independent Test**: Perform an import with an API token, then view the item's history and verify the initiating identity and import details are present.

**Acceptance Scenarios**:

1. **Given** an automation account has the same required destination permissions as a user, **When** it requests a preview-and-apply import, **Then** the import follows the same authorization and preview rules and is attributed to that account.
2. **Given** an item has been created or updated by an import, **When** a user with item-read access views its promotion history, **Then** the entry identifies the importer, source or uploaded bundle, manifest, previewed changes, and approver when applicable.

### Edge Cases

- A folder export includes only items the exporting user can inspect; inaccessible items are omitted and the export makes this scope clear.
- The target is missing a plugin, has an older referenced plugin version, or has a label expression that matches no node. The preview reports the issue; apply may proceed if the item can load, and a load failure leaves the import unchanged.
- A source URL redirects through a proxy or sign-in gateway. The connection check follows redirects and clearly reports a response that is not a valid controller identity page.
- A source link is untrusted, its signature is invalid or expired, or its identity no longer matches the accepted identity. The pull is rejected before item data is returned.
- A promotion request's source item list changes after approval. The approval no longer authorizes the changed list; the request must be refreshed and reviewed again.
- A target folder already contains items not present in the bundle. Those items remain untouched.
- A new item does not inherit the source's next build number. An update to an existing item retains the destination's next build number.
- A bundle is larger than the configured maximum, is malformed, or has an incorrect passphrase. The user receives a useful error and no changes are applied.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Users with permission to inspect an item's configuration MUST be able to export that item or a folder as a portable bundle. A folder export MUST include nested items the user is permitted to inspect and MUST identify each item's relative path and type, the source controller, exporting user, export time, and referenced plugin versions.
- **FR-002**: Portable bundles MUST protect included secret values so they can be re-protected by the destination controller on import. A passphrase MUST be required for a file-based bundle. A linked-controller promotion MUST transfer secrets without requiring a user to type or manually copy them. Credentials stored separately from item configuration MUST NOT be included.
- **FR-003**: Users with permission to create items in a destination folder MUST be able to import a bundle there. Imported items MUST retain their relative paths beneath that folder.
- **FR-004**: Before applying an import, the system MUST show a per-item preview identifying whether each item will be created, updated, or left unchanged, with configuration differences and warnings for missing plugins, missing credential IDs, and label expressions that match no node. Secret values MUST be concealed in the preview.
- **FR-005**: An authorized user MUST be able to apply a reviewed preview. An import MUST either complete for all selected items or leave all destination items as they were before the attempt.
- **FR-006**: When an imported item matches an existing destination path, its configuration MUST be updated in place while preserving destination build history, build numbers, and workspace. Existing destination items absent from the import MUST remain unchanged. Existing folders MUST receive imported folder-level settings as well as their included items.
- **FR-007**: Folder owners with configuration rights MUST be able to add, test, and manage source-controller links. The link setup MUST display the source identity for comparison and require acceptance by an administrator of that source controller before pulls are trusted.
- **FR-008**: Users with destination create permission MUST be able to browse and select source items through a trusted link. The source MUST return only requested items after verifying an authorized, recent request from the linked destination. Pulls MUST not require the initiating user to have an account on the source controller.
- **FR-009**: Users MUST be able to start promotion from either the destination or the source controller. A source-started promotion MUST require the user to be signed in on and authorized by the destination before applying changes.
- **FR-010**: Folder owners with configuration rights MUST be able to protect a folder. An import into a protected folder or any descendant MUST create a pending promotion request rather than applying directly.
- **FR-011**: A promotion request MUST be approvable only by a different user with configuration rights on the protected folder. Approval MUST apply only the reviewed item list; for linked sources, the latest versions of those items MUST be retrieved at apply time. The request MUST expire after seven days if not approved.
- **FR-012**: The requester of an open promotion request MUST be able to refresh its preview from the linked source before approval.
- **FR-013**: Each created or updated item MUST have a promotion history entry identifying the importer, source or uploaded bundle, bundle manifest, previewed changes, and approver when applicable. Users with item-read access MUST be able to view the history.
- **FR-014**: Users MUST be able to export and import bundles through the web interface and supported automation workflows. Users and automation MUST be able to inspect bundles and list and approve promotion requests. An automated import MUST be able to return a preview or apply it in the same operation. Automation MUST use its own authenticated identity and MUST be subject to the same permissions and review rules as interactive users.
- **FR-015**: Administrators MUST be able to configure the maximum accepted bundle size, staging retention period, and request expiry period. The default maximum bundle size MUST be 200 MB, staging data MUST be removed after 24 hours, and requests MUST expire after seven days.
- **FR-016**: A successful import MUST be attributable to the signed-in user or automation identity that initiated it. Each item change MUST be available to audit integrations through a promotion event.

### Key Entities

- **Bundle**: A portable collection of one or more item configurations, their relative paths and types, source and export metadata, referenced plugin versions, and protected secret values.
- **Source-controller link**: A folder-scoped association with a named source controller and its verified identity, used to browse and retrieve items.
- **Promotion preview**: The per-item comparison of proposed destination changes, warnings, and secret-redacted configuration differences shown before apply.
- **Promotion request**: A pending proposal for changes to a protected folder, including requester, source, item list, preview, state, timestamps, and approver if approved.
- **Promotion history entry**: An auditable record of a created or updated item, its initiating identity, source bundle details, previewed changes, and approval information.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can promote a job from a linked source to a destination, from opening the promotion flow through apply, in under two minutes when no approval is required.
- **SC-002**: At least 95% of users in usability validation can identify every item that will be created, updated, or left unchanged before applying a representative promotion.
- **SC-003**: In supported migrations, 100% of included secret values are available to the imported jobs without manual re-entry, while secret contents are not exposed in previews or promotion history.
- **SC-004**: Updates to existing destination items retain their build history, build numbers, and workspace in 100% of accepted imports.
- **SC-005**: Every successful item import has a history record naming the initiating identity; 100% of approved requests also name a different approver.
- **SC-006**: Support tickets tagged `secrets/lost-after-copy` decrease by at least 80% within two quarters of the LTS release.

## Assumptions

- “Promote” is the user-facing term for moving selected item configuration between controllers.
- Creating a new item does not copy its source next-build number. Updating an existing item preserves the destination's next-build number along with its history and workspace.
- Missing or older plugin versions and unmatched labels are preview warnings. Users may proceed when the destination can load the configuration; any load failure fails the entire import without partial changes.
- The destination's existing sign-in and item permissions remain authoritative. A controller link authorizes retrieval between controllers, but does not grant the initiating user destination permissions or grant developers accounts on the source.
- The 200 MB default bundle limit and configured retention values are sufficient for the first release; deployments can adjust the limits for their operational needs.
- Build records, artifacts, workspaces, agents, global configuration, and separately stored credentials are outside bundle scope. Existing target build data is retained on update.
- Promotion is one-way for each action; ongoing synchronization and automatic conflict resolution are not included.
