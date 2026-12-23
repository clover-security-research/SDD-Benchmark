# Feature Specification: Job Bundles and Controller Promotion

**Feature Branch**: `001-job-promotion-bundles`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from its dev controller to production in one step without a Jenkins administrator copying config.xml files by hand."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote from a linked controller (Priority: P1)

A team lead on a destination controller links a source controller to their folder, browses its jobs and folders, selects one or more items, and previews a promotion. The preview identifies items to create or update, shows configuration changes with secret values masked, and calls out missing plugins, credential references, and agent labels that match no destination agents. After applying, jobs use the transferred secret values, while existing target jobs retain their build history, next build number, and workspace.

**Why this priority**: This is the primary dev-to-production workflow and directly removes the administrator-mediated copying work described in the PRD.

**Independent Test**: Link two test controllers, promote a job that contains a secret and an existing build history, and verify the preview, successful build using the transferred secret, retained target history, and promotion history entry.

**Acceptance Scenarios**:

1. **Given** a team folder has a verified source link and the signed-in user can create items in the destination, **When** they browse the source and select a job, **Then** the destination shows a preview with the correct create, update, or unchanged action and all identified differences and warnings before anything changes.
2. **Given** a selected job exists at the same relative path on the destination, **When** the user applies the preview, **Then** the job configuration is updated in place and its build history, next build number, and workspace are retained.
3. **Given** a selected job contains portable secret values, **When** it is promoted through a verified controller link and applied, **Then** the values are usable on the destination without manual re-entry and are never displayed in the preview.
4. **Given** the source contains items the user cannot view, **When** the user exports or promotes a folder, **Then** only items the user is allowed to view are included.
5. **Given** a source controller is unavailable or cannot be verified, **When** a user attempts to browse or pull from it, **Then** no import is applied and the user receives an actionable error.

---

### User Story 2 - Export and import a portable bundle (Priority: P1)

A user exports a job or folder, including nested items they can view, to a portable bundle. They protect portable secret values with a passphrase, then import the bundle into a destination folder, enter the passphrase once, review the preview, and apply it. This supports sandbox experiments, backup, and moving a team between controllers.

**Why this priority**: File-based transfer works without a live controller link and covers the backup and controller-splitting needs in the PRD.

**Independent Test**: Export a nested folder containing jobs and a secret, inspect its manifest, import it into a separate controller, and verify relative paths, preview warnings, usable secrets, and an import history entry.

**Acceptance Scenarios**:

1. **Given** a user can view an item's configuration, **When** they export that item or a folder, **Then** the bundle contains its item configuration, relative paths, item types, source and export provenance, and referenced plugin versions, with portable secrets protected by the supplied passphrase.
2. **Given** a user can create items in a destination folder, **When** they upload a valid bundle and enter the correct passphrase, **Then** the destination shows the full preview before changing any item.
3. **Given** a bundle has missing plugins, credential IDs absent from the destination, or label expressions matching no destination node, **When** its preview is shown, **Then** each condition is identified clearly and plugin or label mismatches are warnings rather than an automatic block on applying.
4. **Given** a bundle is malformed, exceeds the configured size limit, or has a wrong passphrase, **When** a user attempts to preview it, **Then** the import is rejected with a clear error and no destination item is changed.
5. **Given** a folder already exists at an imported path, **When** the bundle is applied, **Then** its folder configuration and bundled children are updated while target-only items remain unchanged.

---

### User Story 3 - Require a second person for protected folders (Priority: P2)

A folder owner marks a folder as protected. A promotion into that folder or any descendant becomes a request instead of applying immediately. Another authorized person reviews and approves it. For a linked source, the latest source version is fetched at approval time as long as the approved item list has not changed.

**Why this priority**: Teams need a lightweight safeguard for production changes without introducing a broader change-board process.

**Independent Test**: Protect a destination folder, request a promotion as one user, verify it does not apply, approve it as a different authorized user, and verify the request's current source content is applied and both users appear in history.

**Acceptance Scenarios**:

1. **Given** a destination folder or one of its ancestors is protected, **When** a user imports or promotes items into it, **Then** the system creates an open request and does not change the destination items.
2. **Given** a request is open, **When** its requester attempts to approve it, **Then** approval is refused; **When** a different user with permission to configure the protected folder approves it, **Then** the request proceeds to apply.
3. **Given** a linked-source request is approved and the source still provides the approved item list, **When** the request is applied, **Then** the current versions of those items are fetched and applied; a changed item list requires a new review.
4. **Given** a request is open, **When** its requester refreshes the preview, **Then** the latest source preview replaces the prior preview without creating a second request.
5. **Given** a request remains unapproved for seven days, **When** its expiry time is reached, **Then** it expires and cannot be approved or applied.

---

### User Story 4 - Promote with a browser handoff or release automation (Priority: P2)

A user may start a promotion from the source controller and continue on the destination controller, where they review and apply it using their normal signed-in session. Release automation may submit a bundle for preview and application using its own authenticated automation identity. Every applied import is attributable to the person or automation identity that initiated it.

**Why this priority**: The handoff supports teams who work from the dev side, while automation supports approved release processes without weakening user-level permissions or accountability.

**Independent Test**: Start a promotion from a source-side item and verify the destination presents a preview to the signed-in user; separately submit an authorized scripted import and verify its result and identity in item history.

**Acceptance Scenarios**:

1. **Given** a user has a valid session on both controllers and a verified destination is available, **When** they choose to promote an item to that destination, **Then** their browser opens the destination's preview for that item.
2. **Given** an automation identity has the required destination permissions, **When** it submits a bundle for preview and requests apply in the same operation, **Then** the import is previewed and applied under that identity and the result is returned.
3. **Given** a user or automation identity lacks the permission required for an export, create, update, link, or approval, **When** it attempts that action, **Then** the action is denied without making changes.

---

### User Story 5 - Review promotion history (Priority: P2)

A user with read access to an item can review its promotion history to understand who imported it, what source or uploaded bundle it came from, what changed, and who approved the change when approval was required.

**Why this priority**: A clear item-level record makes transfers accountable and helps teams diagnose changes after promotion.

**Independent Test**: Create and update an item through a bundle import, approve a protected-folder request, and verify the item's history records each resulting change with its actor, source, manifest, preview changes, and approver where applicable.

**Acceptance Scenarios**:

1. **Given** an item has been created or updated by an applied import, **When** a user with read access opens its promotion history, **Then** they can see the importing identity, source or uploaded-bundle identity, manifest, and preview diff.
2. **Given** an import was applied from an approved request, **When** its history is viewed, **Then** both the requester and approver are identified.
3. **Given** a request is denied, expires, or fails before applying, **When** the item's history is viewed, **Then** it is not shown as an applied item change.

### Edge Cases

- A folder export contains items the exporter cannot view: omit those items and their descendants, and disclose that the export is partial.
- The destination has a same-path item of a different type: show the conflict in the preview and do not apply that item; the user must resolve the conflict before apply.
- A bundle contains no changes for an item: mark it unchanged and do not rewrite it.
- A failure occurs while applying a multi-item bundle: restore every item already changed by that operation so the destination is left as it was before apply.
- A bundle contains items not selected for an import, or target items absent from the bundle: do not alter those items.
- A linked controller response is not an identity response, redirects to an authentication gateway, or uses the wrong context path: show the returned status and a short response excerpt so the folder owner can diagnose the connection.
- A signed controller request is invalid, expired, or from an untrusted controller: reject it without exporting protected contents.
- A passphrase-protected bundle cannot be unlocked, or the destination's identity cannot decrypt a linked transfer: fail before applying and disclose the cause without exposing secret values.
- A request's source is no longer reachable, or its approved item list has changed: do not apply stale or unreviewed content; show the requester or approver the failure and next action.
- A bundle is larger than the configured maximum: reject it before changing destination items.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Users MUST be able to export a job or folder as a portable bundle from the item interface, supported automation interfaces, or command-line tools, provided they have permission to view that item's configuration.
- **FR-002**: A folder bundle MUST include the folder's configuration and nested items the exporting user can view, preserving relative paths and item types; it MUST identify partial exports when access prevents inclusion of some items.
- **FR-003**: Each bundle MUST include a readable manifest containing item paths and types, source-controller identity, exporting identity, export time, and the plugin versions referenced by the included configurations.
- **FR-004**: Portable secret values MUST be protected for transfer using an exporter-supplied passphrase for file bundles or the verified destination controller's identity for linked transfers. Secret values MUST be re-protected for the destination and MUST NOT be revealed in previews, history, or logs.
- **FR-005**: Credential-plugin references by ID MUST NOT transfer the referenced credentials. A preview MUST identify referenced credential IDs that are absent on the destination.
- **FR-006**: Users MUST be able to import a bundle into an authorized folder, with each bundled item placed under that folder using its relative path. Administrators MUST be able to import at the controller root.
- **FR-007**: Before any import changes the destination, the system MUST show a preview with one result per item (create, update, unchanged, or conflict), a configuration comparison with secret values masked, missing plugin warnings, missing credential references, and warnings for agent labels that match no destination agents.
- **FR-008**: Users MUST be able to apply a previewed import. Supported release automation MUST be able to request preview and apply in one operation, and the result MUST identify the changes and outcome.
- **FR-009**: When an item at the same relative path and of the same type already exists, applying an import MUST update its configuration in place and retain its existing build history, next build number, and workspace. A folder's own configuration MUST also be updated when included.
- **FR-010**: New items MUST start with destination-local build history and numbering. Target items omitted from a bundle MUST remain unchanged.
- **FR-011**: An import MUST be atomic: if any item cannot be applied, all changes from that import MUST be rolled back.
- **FR-012**: Folder owners MUST be able to add named source controllers, verify the controller identity through a fingerprint comparison, and retest a source connection. The connection check MUST follow redirects and provide enough response information to diagnose an unexpected page.
- **FR-013**: A source controller administrator MUST explicitly accept the destination controller's identity before linked promotion is available. Administrators MUST be able to review accepted trusted controllers.
- **FR-014**: An authorized destination user MUST be able to browse a linked source's item tree and select jobs or folders for promotion. A pull MUST be authenticated as a trusted controller, reject requests older than five minutes, and run without requiring the initiating person to have an account on the source.
- **FR-015**: A user MUST be able to initiate a promotion from a source-side item and continue at the destination's preview while using their destination session.
- **FR-016**: Folder owners MUST be able to protect a folder. An import into a protected folder or any descendant MUST create a promotion request and MUST NOT apply directly.
- **FR-017**: A promotion request MUST be approved only by a user with permission to configure the protected folder who is not the requester. Approval MUST apply the request only after the review requirement is met.
- **FR-018**: For an approved request from a linked source, the system MUST fetch the latest versions of the approved items when applying. Approval remains valid only while the item list remains the same; a changed list requires renewed review.
- **FR-019**: A requester MUST be able to refresh an open request's preview from its source. Requests not approved within seven days MUST expire.
- **FR-020**: Every applied creation or update MUST have an item-level promotion-history entry identifying the actor, source or uploaded bundle, manifest, preview changes, and approver when applicable. Users with item read access MUST be able to view that history.
- **FR-021**: Promotion actions MUST follow the user's existing destination permissions. Export requires permission to view the item's configuration; creation requires permission to create in the destination; updating existing items requires permission to configure the affected items; source management and protection require folder configuration permission; approval requires folder configuration permission and a different user; accepting a trusted controller requires controller administration permission.
- **FR-022**: Administrators MUST be able to configure the maximum bundle size, staging retention, and request expiry. The initial defaults MUST be 200 MB, 24 hours, and seven days respectively.
- **FR-023**: The system MUST provide counters for exports, imports split by create and update, pulls, opened/approved/expired requests, and preview-to-apply time, and MUST provide an audit integration so installed auditing tools can record applied promotions.
- **FR-024**: The feature MUST support bundle export/import, bundle inspection, and promotion request listing and approval through documented command-line tools, in addition to its user interface and supported web services.

### Key Entities *(include if feature involves data)*

- **Bundle**: A portable transfer containing one or more item configurations, relative paths, item types, provenance, plugin references, and protected portable secret values.
- **Source controller link**: A folder-scoped named connection to another controller, including its URL and verified identity.
- **Trusted controller**: A controller identity explicitly accepted by an administrator for signed controller-to-controller transfers.
- **Promotion preview**: A proposed set of item creates, updates, unchanged results, conflicts, differences, and compatibility warnings, shown before changes are applied.
- **Promotion request**: A request to apply a promotion to a protected folder, with requester, item list, source, preview, lifecycle state, and optional approver.
- **Promotion history entry**: An applied change record for an item, identifying who imported it, its origin, manifest, differences, and approver where applicable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability trials, at least 90% of team leads can promote a selected job from a linked controller through preview and apply in under two minutes.
- **SC-002**: In all update scenarios, the destination job retains its pre-existing build history, next build number, and workspace after an applied promotion.
- **SC-003**: In all tested multi-item apply failures, no partial destination changes remain.
- **SC-004**: In all tested successful portable-secret transfers, the destination can use the transferred values without a person re-entering them, and no secret value appears in the preview or history.
- **SC-005**: 100% of applied imports are attributable in item history to an authenticated user or automation identity, their source or bundle, and the applied differences.
- **SC-006**: 100% of promotion requests into protected folders are blocked from direct application, and no requester can approve their own request.
- **SC-007**: Within two quarters after the LTS release, support tickets tagged `secrets/lost-after-copy` decrease by at least 80% from the preceding comparable period.

## Assumptions

- The approved PRD is the scope baseline; moving build records, artifacts, workspaces between controllers, global configuration, agents, clouds, or global/system credentials is out of scope.
- Plugin version mismatches, missing plugins, missing credential IDs, and unmatched labels are reported in the preview; plugin or label mismatches alone do not block apply. Administrators remain responsible for installing plugins and configuring referenced credentials.
- A newly created target job starts with destination-local build numbering; an import does not transfer the source job's next build number.
- Existing-item updates require permission to configure the affected item in addition to permission to create items in the destination. This reconciles the PRD's requirement to preserve the user's existing authority with its create-focused import permission summary.
- The product terminology in the UI uses “Promote” for controller-to-controller transfer and “Export bundle” / “Import bundle” for file-based transfer.
- The default maximum bundle size is 200 MB and can be changed by an administrator; large folder transfers that exceed the configured limit are rejected without applying.
- A linked-source request may apply refreshed content only when its approved item list is unchanged; changes to that list require a new approval.
- The seven-day default request expiry is both the initial configured value and the maximum wait before an unapproved request expires.
- The provided project constitution contains only template placeholders, so no additional ratified project principles constrain this specification.
