# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: Not created (no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Job Bundles & Controller-to-Controller Promotion (v1.4)"

**Source PRD summary**: Let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change. Let a team promote a job from its dev controller to production in one step, without a Jenkins administrator copying configuration files by hand.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and import a bundle with secrets, after previewing it (Priority: P1)

A team member exports a job or folder from one controller as a single bundle file. The bundle carries the item's configuration and every secret stored in it, protected by a passphrase the exporter chooses. Another team member imports that bundle into a folder on another controller. Before anything changes, the importer sees a preview listing each item as **create**, **update** or **unchanged**, a side-by-side comparison of configuration with secret values masked, and any missing plugins, missing credential IDs or label expressions that match no node. Only when they confirm does the import take effect.

**Why this priority**: This is the core value of the feature. Every other story (linked promotion, approvals, scripting) depends on bundles being exportable, importable, secret-preserving and previewable. It replaces the `get-job | create-job` workflow and removes the largest source of support tickets (secrets lost after copy).

**Independent Test**: Export a job with a password parameter default and an SCM password from controller A, import it into a folder on controller B using the passphrase, and verify on B that (a) the preview showed the correct create/update status and masked secret values, (b) after apply the job's configuration matches A's and the secret values work without anyone re-typing them.

**Acceptance Scenarios**:

1. **Given** a job with stored secrets and a user with permission to view its configuration, **When** the user exports it and enters a passphrase, **Then** a bundle file is produced whose secret values are not readable without the passphrase.
2. **Given** a bundle and the correct passphrase, **When** an authorised user imports it into a folder where the items do not yet exist, **Then** the preview lists every item as "create", shows secret values as masked, and nothing changes on the target until the user confirms.
3. **Given** the preview is displayed, **When** the user confirms **Apply**, **Then** the items are created with their configuration and their secret values are usable on the target without re-entry.
4. **Given** a bundle and an incorrect passphrase, **When** the user attempts to import, **Then** the import is refused with a clear message, and no item on the target changes.
5. **Given** a bundle, **When** the user closes the preview without confirming, **Then** no item on the target is created, updated or removed.

---

### User Story 2 - Promote a job over an existing one without losing its history (Priority: P1)

A release lead on the production controller promotes `payments/settlement-batch` from the dev controller. The job already exists on production and has build history up to build #412. After the preview shows one item to be **updated**, the lead applies it. The job's configuration is replaced with the dev version, its build history, next build number and workspace are kept, and build #413 is the next build.

**Why this priority**: Updating in place is what teams cannot do today with the Job Import plugin and is a stated goal (G3). Without it, promotion forces delete-and-recreate and loses audit trail and build numbering.

**Independent Test**: Create a job on the target with a build history, import a bundle that changes the job's configuration, apply, and verify the build history and next build number are unchanged and the configuration matches the bundle.

**Acceptance Scenarios**:

1. **Given** an item exists on the target with build history, **When** a bundle containing an item with the same path is applied, **Then** the item's configuration equals the bundle's, and its build history, next build number and workspace are unchanged.
2. **Given** a folder exists on the target, **When** a bundle containing that folder is applied, **Then** the folder's own settings are updated to the bundle's, and items already on the target that are not in the bundle remain untouched.
3. **Given** a bundle item identical to the target item, **When** the preview is shown, **Then** the item is listed as "unchanged" and the apply makes no change to it.

---

### User Story 3 - Promote from a linked dev controller without holding accounts on it (Priority: P2)

A folder owner on the production controller links the dev controller once: they enter a name and the dev controller's root address, check the fingerprint shown against the one the dev controller's administrator sends, and then a dev-controller administrator accepts the production controller's fingerprint. After that, the folder owner opens **Promote from… → dev-ci**, browses the dev controller's items in a tree, picks `payments/settlement-batch`, reviews the preview and applies. The promotion is made by the controllers themselves, so the folder owner and the developers do not need accounts on the dev controller.

**Why this priority**: This is the one-step dev-to-prod flow that drives the business case, and it addresses the requirement that developers should not need production accounts or source accounts. It depends on Stories 1 and 2 for the preview and apply.

**Independent Test**: Link two controllers with the fingerprint check and administrator acceptance, then from the target promote one job from the source with no user account on the source, and verify the preview and applied result.

**Acceptance Scenarios**:

1. **Given** a folder owner enters a valid source address, **When** they save the source, **Then** the controller fetches the source's identity, shows its fingerprint, and the link is not active until the source administrator accepts it.
2. **Given** the source address leads to a login page, a redirect or a wrong path, **When** the owner runs the connection test, **Then** the form shows the HTTP status and the beginning of the returned content so the owner can tell which of these it is.
3. **Given** an accepted link, **When** a folder owner browses the source tree and picks items, **Then** the source's items are shown as a tree and the selected items produce a preview on the target identical in content to a manual export of those items.
4. **Given** the source does not trust the target's identity (not accepted, or a different key), **When** the target requests items, **Then** the request is refused and the target shows a clear message.
5. **Given** a request whose timestamp is more than 5 minutes old, **When** it is received by the source, **Then** it is refused.
6. **Given** a pulled bundle, **When** the target applies it, **Then** secrets become usable on the target without anyone entering a passphrase.

---

### User Story 4 - Promote from the dev side into production (Priority: P2)

A developer on the dev controller opens `signalling/interlock-tests` and chooses **Promote to… → prod-ci**. Their browser opens the production controller's preview page, already signed in with their own production session and with the bundle loaded. If they lack permission on the production folder, the page says so and nothing is changed.

**Why this priority**: It lets developers start a promotion from where they work, and it matches how the Meridian Rail team works. It relies on the import preview and permissions from Story 1.

**Independent Test**: From a source item, trigger **Promote to…** a target, confirm the browser lands on the target's preview page signed in as the same user, and verify that a user without permission cannot apply.

**Acceptance Scenarios**:

1. **Given** a signed-in user with permission to import into a target folder, **When** they choose **Promote to…** on a source item, **Then** their browser lands on that target folder's preview page with the bundle loaded, and they are signed in there as themselves.
2. **Given** the same user lacks permission on the target folder, **When** the preview page loads, **Then** no apply action is offered and nothing changes.
3. **Given** the user is not signed in on the target, **When** the preview page loads, **Then** they are asked to sign in and the loaded bundle is not applied without their confirmation.

---

### User Story 5 - Second-person approval for protected folders (Priority: P2)

A release manager marks `release/` as protected. A developer promotes a job into `release/`. Instead of applying, the promotion becomes a **promotion request** holding the source, the item list and the preview. Another team member who can configure the folder and is not the requester reviews and approves it the next morning, and it lands. Because the source may have changed overnight, when an approved request comes from a linked source, the latest version of the listed items is fetched at apply time.

**Why this priority**: It gives production a second pair of eyes without a change board (Ostrava's requirement). It is needed before production teams can adopt promotion, but depends on Stories 1 and 3.

**Independent Test**: Mark a folder protected, promote into it, verify no item changes; approve as a different user, verify the item lands with the source's latest version; verify the requester cannot approve their own request.

**Acceptance Scenarios**:

1. **Given** a protected folder, **When** an import is made into it or into anything inside it, **Then** no item changes and a promotion request is created holding the source, items and preview.
2. **Given** an open request, **When** a user other than the requester who can configure the protected folder approves it, **Then** the request is applied.
3. **Given** an open request, **When** the requester tries to approve it, **Then** the approval is refused.
4. **Given** an approved request from a linked source where the source item changed after the preview was made, **When** the approval is applied, **Then** the latest version from the source is applied, and the approval remains valid as long as the list of items is unchanged.
5. **Given** an approved request whose item list has changed since approval, **When** apply is attempted, **Then** the request is not applied and must be re-approved.
6. **Given** an open request, **When** no one approves it within 7 days, **Then** the request expires and nothing is applied.
7. **Given** an open request from a linked source, **When** the requester presses **Refresh preview** after fixing the source, **Then** the preview is refreshed from the source without creating a new request.

---

### User Story 6 - Try a single job in a sandbox (Priority: P2)

A developer exports `mobile/ios-nightly` from production as a bundle using their own account and imports it into `sandbox/` on the dev controller, with its secrets, to experiment. The developer can do this because they can view the job's configuration and can create items in their `sandbox/` folder.

**Why this priority**: It is a common everyday use and shows that export/import works for individuals under their normal permissions, without any new access.

**Independent Test**: As a user with view-configuration rights on a production job and create rights on a sandbox folder, export and import the job and verify the result; as a user without create rights on the sandbox folder, verify import is refused.

**Acceptance Scenarios**:

1. **Given** a user who can view a job's configuration, **When** they export it, **Then** the bundle is produced and contains only what they could already read.
2. **Given** a user with create rights on a folder, **When** they import a bundle there, **Then** the items are created under that folder keeping their relative paths.
3. **Given** a user without create rights on a folder, **When** they attempt to import there, **Then** the import is refused.

---

### User Story 7 - Move or back up a whole folder tree (Priority: P3)

A Jenkins administrator exports the whole `games/arcade/` folder (312 jobs across nested folders) as one bundle and imports it onto a new controller. The same tool is used for plain backup of a team's folder.

**Why this priority**: It serves migration and backup at scale. It is valuable but less frequent than single-job promotion, and it reuses Stories 1 and 2.

**Independent Test**: Export a folder with nested folders and 300+ jobs, import onto an empty controller, and verify all items and nested structure exist with their configuration and secrets.

**Acceptance Scenarios**:

1. **Given** a folder with nested folders and items, **When** a user exports it, **Then** the bundle contains every item inside the folder that the user is permitted to see, at its relative path.
2. **Given** an export of a folder with 300 or more jobs, **When** it is completed, **Then** the bundle is complete and imports without loss of items or nested structure.
3. **Given** the export includes items the user cannot see, **When** the bundle is produced, **Then** those items are omitted and the preview or manifest does not reveal them.

---

### User Story 8 - Scripted promotion from release tooling (Priority: P3)

A release tool calls the import endpoint with a bundle, a passphrase and its own API token, using apply-on-import, after a change ticket is approved. The import is recorded against the token's user.

**Why this priority**: It lets existing release automation replace manual steps. It depends on Story 1.

**Independent Test**: Call the import with `apply=true` using a token belonging to a user with create rights, verify the item is applied and the history records that user; call it with a token without rights and verify refusal.

**Acceptance Scenarios**:

1. **Given** a valid bundle, passphrase and token with create rights, **When** the script imports with apply-on-import, **Then** the import is applied in one call and the result reports the created and updated items.
2. **Given** the token lacks create rights, **When** the script calls the import, **Then** it is refused and nothing changes.
3. **Given** a preview-only call (without apply-on-import), **When** it completes, **Then** nothing on the target changes and the preview is returned.

---

### Edge Cases

- Bundle passphrase is wrong, or bundle file is corrupted or truncated: refused before any item changes.
- Bundle exceeds the instance's maximum size (default 200 MB): refused with the limit stated.
- One item in a multi-item import fails to load during apply: all items written by that import are restored to their state before the import; nothing from that import remains.
- A referenced credential ID does not exist on the target: the item is still imported; the preview lists the missing ID; the item's jobs will fail until the credential is created.
- A referenced label expression matches no node on the target: the preview warns; the import is not blocked.
- Plugins referenced by the configuration are missing on the target: the preview lists them; the import is not blocked; installing them is out of scope.
- Target plugin version is older than the version the bundle references: the preview shows a warning; the import is not blocked.
- An import targets a folder that is protected, or an item nested inside a protected folder: a promotion request is created, not an applied change.
- A user who can import but cannot configure a protected folder tries to approve a request: the approval is refused.
- The requester approves their own request: refused.
- A linked source becomes unreachable or stops trusting the target between preview and apply: apply is refused for that request with a clear message; no partial change is made.
- A request's source item is deleted on the source before apply: the apply is refused and reported, and no partial change is made (FR-016, FR-041).
- A pull's signature or timestamp is invalid, or the source is not trusted: refused.
- Two imports of the same item run at the same time: one completes, and the second is refused or re-previewed; the item is never left half-written.
- The source's address redirects to a sign-in page or serves a non-identity page: the link form shows the HTTP status and the beginning of the returned content.
- Export by a user who can view some but not all items in a folder: only the visible items are included.
- Staged files from abandoned imports are removed after the retention period (default 24 hours).
- A promotion request not approved within 7 days expires; an expired request cannot be applied.
- Promotion history for an item is visible only to users who can read the item.

## Requirements *(mandatory)*

### Functional Requirements

**Bundles**

- **FR-001**: The system MUST let users export a job or a folder as a single bundle file containing each item's configuration at its relative path, for folders the folder's own configuration and every nested item, and a manifest.
- **FR-002**: The manifest MUST record item paths and types, the source controller's address and identity fingerprint, the exporting user, the export time, and the plugin versions referenced by the configurations.
- **FR-003**: Export MUST be available to anyone who can view an item's configuration, and MUST include only items that the exporting user can view.
- **FR-004**: Every secret value in an exported bundle MUST be protected by a passphrase chosen by the exporter. Secret values MUST NOT be readable from the bundle without that passphrase.
- **FR-005**: The bundle's structure, including the secrets section, MUST be documented so that operations teams can inspect and compare bundles with their own tools.
- **FR-006**: Credentials referenced by identifier MUST NOT be included in the bundle. Their identifiers MUST be listed in the preview if they do not exist on the target.
- **FR-007**: Bundles MUST NOT include build records, artifacts, workspaces, agents, clouds, global configuration or credential stores.

**Import and preview**

- **FR-008**: The system MUST let users import a bundle into a folder, placing items under that folder with their relative paths. Import MUST be available on every folder and on the root for administrators.
- **FR-009**: Before any change, the system MUST show a preview with one row per item marked **create**, **update** or **unchanged**, a side-by-side comparison of configuration with secret values masked, and lists of missing plugins, missing credential identifiers and label expressions matching no node.
- **FR-010**: Nothing on the target MUST change until the user confirms **Apply**, or the import is requested with apply-on-import.
- **FR-011**: A bundle whose passphrase is wrong, or whose content cannot be read, MUST be refused before any item changes.
- **FR-012**: On confirmation, the system MUST re-protect secret values for the target so they are usable on the target without re-entry.
- **FR-013**: When an item with the same path exists on the target, the import MUST replace its configuration with the bundle's while keeping its build history, next build number and workspace.
- **FR-014**: When a folder with the same path exists on the target, the import MUST update the folder's own settings (views, properties, folder-level settings) to the bundle's. Items on the target that are not in the bundle MUST be left unchanged.
- **FR-015**: A newly created item MUST start with the target's own build numbering; the source's next build number MUST NOT be carried over.
- **FR-016**: An import MUST be all-or-nothing: if any item fails to apply, every item already written by that import MUST be restored to its prior state.
- **FR-017**: Two imports MUST NOT leave an item partly written; concurrent changes to the same item MUST be refused or re-previewed.
- **FR-018**: The import MUST accept an apply-on-import option so that scripts can preview and apply in one call. Without it, the call MUST return only the preview.
- **FR-019**: Missing plugins, plugin version differences and label expressions matching no node MUST produce warnings in the preview; they MUST NOT block the import. Installing plugins is out of scope.

**Linked controllers and promotion from a source**

- **FR-020**: A folder owner MUST be able to add a source controller to a folder by giving a name and the source's root address.
- **FR-021**: When a source is added or tested, the system MUST fetch the source's identity, show its fingerprint, and follow redirects. If the response is not a valid identity, the system MUST show the HTTP status and the first 2 KB of the response content.
- **FR-022**: The target MUST show its own identity fingerprint so the source administrator can accept it. A link MUST NOT be active until the source administrator accepts it on the source controller.
- **FR-023**: The source administrator MUST be the only administrator action needed to establish a link.
- **FR-024**: A folder owner MUST be able to browse the source's items as a tree and select jobs or folders to promote.
- **FR-025**: Requests from the target to the source MUST be authenticated with the target's controller identity, with a timestamp, and the source MUST refuse requests whose timestamp is more than 5 minutes old or whose signature does not match an accepted controller.
- **FR-026**: Promotion from a linked source MUST be performed by the controllers, not by the user's account on the source. The user does not need an account on the source.
- **FR-027**: Secrets in a pulled bundle MUST be protected for the target controller's identity so that no passphrase is needed for pulls.
- **FR-028**: A pulled bundle MUST go through the same preview and apply as an uploaded bundle.
- **FR-029**: A signed-in user on a source controller MUST be able to choose **Promote to…** a target, which opens the target's preview page with the bundle loaded in the user's browser, under the user's own session on the target.
- **FR-030**: The target's import entry for browser handoff MUST be exempt from the target's cross-site request protection, and MUST still require the user's authentication and permissions.

**Permissions**

- **FR-031**: Importing or promoting into a folder MUST require permission to create items in that folder. Export MUST require permission to view item configuration. Adding, editing or testing a source requires permission to configure the folder. Marking a folder protected requires permission to configure the folder. Accepting a trusted controller requires full administrator rights on the source controller.
- **FR-032**: Import, promotion and export MUST NOT grant any permission beyond what the user could do by hand in the UI.
- **FR-033**: Every import, promotion or apply MUST be recorded against the signed-in user or the API token's user. Scripts MUST NOT run under an anonymous or shared identity.

**Protected folders and promotion requests**

- **FR-034**: A folder owner MUST be able to mark a folder protected.
- **FR-035**: An import into a protected folder, or into anything inside it, MUST NOT apply directly. It MUST create a promotion request holding the source, the item list and the preview.
- **FR-036**: A promotion request MUST be approved by a user who can configure the protected folder and is not the requester. Approval applies the request.
- **FR-037**: When an approved request comes from a linked source, apply MUST fetch the listed items again from the source so the latest version is applied.
- **FR-038**: An approval MUST remain valid only while the list of items is the same as when it was approved. A change to the item list MUST require re-approval.
- **FR-039**: A requester MUST be able to refresh the preview of an open request from its linked source without creating a new request.
- **FR-040**: A request not approved within 7 days MUST expire and MUST NOT be applicable.
- **FR-041**: A request whose linked source cannot be reached or no longer trusts the target at apply time MUST fail with a clear message and make no partial change.

**History and audit**

- **FR-042**: Each created or updated item MUST get an entry in a Promotion history page showing who imported it, from which source or uploaded file, the manifest, the preview differences and, for requests, who approved.
- **FR-043**: Promotion history for an item MUST be visible to users who can read the item.
- **FR-044**: The system MUST expose counts of exports, imports (split between creates and updates), pulls and request outcomes, and the median time from preview to apply, for administrators.

**Interfaces**

- **FR-045**: Export, import, promotion, approval and refresh MUST be available through the web interface, a documented HTTP interface, and a command-line tool. The command-line tool MUST provide `export-bundle`, `import-bundle`, `bundle-inspect`, `list-promotion-requests` and `approve-promotion-request`.

**Configuration**

- **FR-046**: Administrators MUST be able to set, under system configuration, the maximum bundle size (default 200 MB), the retention period for staged files (default 24 hours) and the promotion request expiry (default 7 days).
- **FR-047**: Promotion actions MUST appear only to users who hold the permissions in FR-031. The feature MUST NOT require a feature flag.

### Key Entities

- **Bundle**: A single exported file holding the items, their configurations, the protected secret values and a manifest. Attributes: items, manifest, secret section, format version.
- **Bundle Manifest**: Describes the bundle: item paths and types, source address and identity fingerprint, exporting user, export time, referenced plugin versions.
- **Item**: A job or folder with a relative path, a type and a configuration. Folders contain items.
- **Source Link**: A named connection from a folder to another controller. Attributes: name, address, identity fingerprint, public key, state (pending or accepted).
- **Trusted Controller** (on the source): A controller whose identity is accepted by the source administrator. Attributes: name, fingerprint, public key, accepting administrator, acceptance time.
- **Protected Folder Mark**: A folder property stating that changes into the folder require approval.
- **Promotion Request**: A pending or completed proposal to apply items into a protected folder. Attributes: identifier, target folder, source (link or uploaded file), item list, requester, approver, state (open, approved, applying, applied, failed, expired), creation time, approval time, preview.
- **Promotion History Entry**: A record per item change. Attributes: user, source or file, manifest, preview differences, approver where applicable, time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can take a job from a linked dev controller to production, including previewing and applying it, in a median time under 2 minutes.
- **SC-002**: In acceptance tests, 100% of secrets in exported and promoted items are usable on the target without anyone re-entering them.
- **SC-003**: In acceptance tests, promoting an item that already exists keeps 100% of its build history, next build number and workspace.
- **SC-004**: In acceptance tests, no item on the target changes before the user confirms the preview, in 100% of runs.
- **SC-005**: In acceptance tests, users without the required permissions cannot export, import, promote or approve; every attempt is refused and nothing changes.
- **SC-006**: In acceptance tests, 100% of imports into protected folders create a promotion request and none apply directly.
- **SC-007**: A folder tree with 300 or more jobs across nested folders can be exported and imported as a single operation with no loss of items or structure.
- **SC-008**: After a source link is set up, the source controller administrator performs no further actions for promotions to that link in design-partner trials.
- **SC-009**: Support tickets tagged for secrets lost after copying fall by 80% within two quarters of the long-term support release.
- **SC-010**: Design-partner teams report in the post-launch review that promoting a job no longer requires an administrator to copy configuration files by hand.

## Assumptions

- **Scope**: The feature works between Jenkins controllers. Items are jobs and folders. Agents, clouds, global configuration, and the credentials store are out of scope.
- **Non-goals**: No build history, artifacts or workspaces are copied. No conversion to Job DSL or JCasC. No two-way sync. Plugins are not installed; the preview only warns.
- **Build numbering (resolves PRD open question 1)**: A newly created item starts at the target's own build numbering. The source's next build number is not carried over.
- **Plugin version differences (resolves PRD open question 2)**: Shown as a warning in the preview; they do not block apply. Blocking would prevent promotion in mixed-version fleets, and the preview already gives the user the information needed.
- **Naming (resolves PRD open question 3)**: The user-facing labels are **Export bundle**, **Import bundle**, **Promote from…** and **Promote to…**, as in the PRD. Keiko Ito's five-user test was not available to this specification, so renaming is left open for the design review; the requirements are not affected by the label.
- **Large exports (resolves PRD open question 4)**: The requirement is only that a 300+ job tree completes successfully (SC-007). Whether the bundle is streamed or built in memory is a planning decision, not a specification one.
- **Bundle limits**: The default maximum bundle size is 200 MB, the staging retention is 24 hours, and request expiry is 7 days. These are the PRD's defaults and are administrator-configurable.
- **Passphrases**: Passphrases are typed by the user for exports and uploaded imports. They are not stored by the system. Pulls from linked sources need no passphrase.
- **Linked-controller trust**: Each link is established once per pair of controllers by fingerprint comparison and administrator acceptance. Revoking a link is handled by the source administrator; the specification does not define a separate revocation workflow.
- **Accounts**: Developers and folder owners do not need accounts on the source controller for linked promotion. Browser handoff uses the user's own session on the target.
- **Automation identity**: Scripts act as the user who owns the API token they use; they are not anonymous.
- **Rollout**: The feature ships without a feature flag. Promotion actions appear only to users who hold the required permissions.
- **Prioritisation**: Priorities follow the design-partner asks: one-step promotion and secret preservation first, then linked promotion and approvals, then migration and scripting.
- **Existing systems**: The target and source controllers run versions that support this feature; mixed-version support beyond the plugin-version warning is not specified.
- **Other spec steps**: Technical design, data storage layout and internal components are deferred to the planning step.
