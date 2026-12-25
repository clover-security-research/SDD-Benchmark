# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Job Bundles & Controller-to-Controller Promotion (v1.4, approved for build). Let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from its dev controller to production in one step without a Jenkins administrator copying configuration files by hand."

## Overview

Organisations that run several Jenkins controllers (dev, staging, production) copy jobs between them by hand. Secrets stored in the job are lost on every copy, existing jobs have to be deleted and re-created (losing build history), and most moves end up as a ticket to a Jenkins administrator.

This feature introduces:

- **Bundles**: a single file holding one or more jobs and folders, optionally with their secrets in a portable, protected form.
- **Import with preview**: a bundle is always shown as a per-item list of what will be created, updated or left unchanged before anything changes, and is applied as a whole or not at all.
- **Linked controllers**: a one-time, administrator-approved link that lets a team pull jobs straight from another controller without typing a passphrase and without holding an account on the source.
- **Protected folders**: folders into which promoted changes land only after a second person has reviewed and approved exactly what will land.
- **Promotion history**: a record on every item of who promoted what, from where, and who approved.

The PRD is the source for scope and intent. Where the PRD's stated mechanism would contradict its own goals (in particular G4 "imports follow the same permissions as doing it by hand", G5 "a second pair of eyes" and G6 "every import is a deliberate act by a known user"), this specification keeps the goal and adjusts the mechanism. Every such adjustment is listed under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and import a bundle with preview (Priority: P1)

A user exports a job or a whole folder from one controller as a bundle file, takes it to another controller, and imports it into a folder there. Before anything changes they see one row per item (create, update or unchanged) with a side-by-side configuration diff and warnings about anything the target is missing. They apply, and existing jobs are updated in place with their build history intact.

**Why this priority**: This is the foundation every other story builds on, and on its own it replaces the `get-job | create-job` scripts and the delete-and-re-create workflow. It also covers folder migration when splitting controllers.

**Independent Test**: Export a folder containing nested folders and jobs from controller A, import it into a folder on controller B where some of those jobs already exist with builds, and confirm the preview is accurate, the apply is all-or-nothing, and existing jobs keep their builds and next build number.

**Acceptance Scenarios**:

1. **Given** a user who can view an item's configuration, **When** they choose Export bundle on a job, **Then** they receive a bundle file containing that job's configuration and a manifest describing the items, the source controller, the exporting user, the export time and the plugins the configuration relies on.
2. **Given** a folder containing items the user can view the configuration of and items they cannot, **When** they export the folder, **Then** the bundle contains only the items whose configuration they may view, and the export summary states how many items were left out.
3. **Given** a bundle and a destination folder in which the user may create items, **When** they upload the bundle, **Then** nothing on the controller changes and they see one row per item marked create, update or unchanged, with a side-by-side diff for updates.
4. **Given** a preview containing an item that already exists on the target with build #412, **When** the user applies the import, **Then** the item's configuration is replaced by the bundle's and its build history, next build number and workspace are unchanged.
5. **Given** a destination folder that contains items not present in the bundle, **When** the import is applied, **Then** those items are untouched.
6. **Given** an import of several items where one item fails to load during apply, **When** the failure occurs, **Then** every item already written by this import is restored to its pre-import state, newly created items are removed, and the user is told which item failed and why.
7. **Given** a bundle that references plugins not installed on the target, credential identifiers that do not exist for the destination, or agent labels that match no agent, **When** the preview is shown, **Then** each of these is listed as a warning against the affected item.
8. **Given** a bundle whose item would update an existing item the user is not allowed to configure, **When** the preview is shown, **Then** that row is marked not permitted, shows no diff of the existing item, and the import cannot be applied.
9. **Given** a folder of 312 jobs in nested folders, **When** it is exported and imported onto a new controller, **Then** both operations complete and the preview lists every item.

---

### User Story 2 - Secrets travel with the bundle (Priority: P1)

A user who is allowed to configure a job exports it with its secrets, protected by a passphrase they choose. On import, they enter the passphrase once and the imported job works on the target without anyone re-typing a secret. Users who may only view a job's configuration can still export it, but its secrets are left out, exactly as they are left out of the configuration those users can read today.

**Why this priority**: Lost secrets are the largest source of support tickets and the reason teams paste secrets into chat. Without this, a bundle is no better than today's scripts.

**Independent Test**: Export a job holding a stored secret with a passphrase as a user who can configure it, import it on a second controller with the passphrase, and confirm the job builds using the secret. Repeat as a view-only user and confirm the bundle contains no recoverable secret.

**Acceptance Scenarios**:

1. **Given** a user who may configure a job that stores secrets, **When** they export it and supply a passphrase, **Then** the bundle contains the secrets in a form that can only be recovered with that passphrase.
2. **Given** a user who may view but not configure a job, **When** they export it (with or without a passphrase), **Then** the bundle contains no recoverable secret values for that job, and the manifest and export summary mark the job's secrets as omitted.
3. **Given** a folder export where the user may configure some items and only view others, **When** they export with a passphrase, **Then** secrets are included only for the items they may configure.
4. **Given** a bundle with protected secrets, **When** the importer enters the correct passphrase once, **Then** all secrets in the bundle become usable on the target and are stored there protected by the target controller's own protection.
5. **Given** a bundle with protected secrets, **When** the importer enters a wrong passphrase or the bundle's protected content has been altered, **Then** the import is refused with a clear message and nothing is staged or changed.
6. **Given** a bundle with protected secrets, **When** the importer supplies no passphrase, **Then** they may continue with secrets omitted, and the preview flags each item whose secrets will be blank.
7. **Given** any preview, history entry, promotion request, log line or inspection output, **When** it shows a configuration that contains secrets, **Then** secret values appear only as a fixed mask.
8. **Given** an export that would include secrets, **When** the user supplies the passphrase, **Then** the passphrase is never part of a web address and is never written to logs or stored on the controller.

---

### User Story 3 - Link controllers once (Priority: P2)

A folder owner adds a source controller to their team folder by name and address, and confirms its identity by comparing a fingerprint. The source controller's administrator accepts the link once, stating which part of the source's job tree that team folder may pull from. After that, the team promotes on its own.

**Why this priority**: Required for one-step promotion (Story 4). It is separated because the link is what determines who can pull what from the source, and must be right before any pull is allowed.

**Independent Test**: Add a source to a folder, verify the connection check, have the source administrator accept the link with a scope, and confirm the link shows as active for that folder and inactive for any other folder.

**Acceptance Scenarios**:

1. **Given** a folder owner, **When** they add a source controller by name and address, **Then** the controller contacts that address, shows the source's identity fingerprint for comparison, and stores the source's identity with the link once the owner confirms.
2. **Given** an address that does not answer as a Jenkins controller, **When** the check runs, **Then** the owner sees a short categorised result (unreachable, not a Jenkins controller, redirected to another host, or the response status) and is never shown any of the content the remote server returned.
3. **Given** a link awaiting acceptance, **When** the folder owner views it, **Then** they see their own controller's identity and the folder the link belongs to, in a form they can send to the source administrator.
4. **Given** a source administrator with the target's identity and folder, **When** they accept the link, **Then** they must choose which source folders that target folder may pull from; nothing can be pulled until at least one is chosen.
5. **Given** an accepted link, **When** the source administrator narrows its scope or removes it, **Then** the change takes effect for the very next request.
6. **Given** an active link, **When** the source's identity later differs from the one stored with the link, **Then** the link stops working and the folder owner is asked to compare and confirm the new fingerprint before it can be used again.
7. **Given** a user without permission to configure the folder, **When** they try to add, edit, remove or test a source, **Then** the action is refused.

---

### User Story 4 - Promote from a linked controller (Priority: P2)

A team lead opens their folder on the production controller, chooses Promote from → dev-ci, browses the part of the dev controller's job tree their folder is linked to, picks a job or folder, sees the preview and applies. No passphrase is typed, the secrets arrive intact, and the lead does not need an account on the dev controller.

**Why this priority**: This is the headline "one step from dev to prod" experience and removes the administrator from routine promotions.

**Independent Test**: With an active link, promote a job that already exists on the target and holds a secret; confirm the preview, that the applied job keeps its history, and that it builds with the promoted secret.

**Acceptance Scenarios**:

1. **Given** an active link, **When** a user who may create items in the folder chooses Promote from and the source, **Then** they can browse only the source folders the link's scope allows and pick jobs or folders.
2. **Given** picked items, **When** the pull completes, **Then** the user sees the same preview as for an uploaded bundle, without being asked for a passphrase.
3. **Given** a pulled bundle with secrets, **When** it is applied, **Then** the secrets work on the target, and at no point between the two controllers could they be read by anyone other than the target controller.
4. **Given** a request for items outside the link's scope, **When** the source receives it, **Then** it refuses with the same response it gives for items that do not exist.
5. **Given** a request that is not from a controller with an accepted link, is a repeat of an earlier request, is too old, or was addressed to a different controller, folder or operation, **When** the source receives it, **Then** it refuses without revealing anything about its items or its accepted links.
6. **Given** a different folder on the same target controller that has no accepted link, **When** its owner adds the same source, **Then** they can pull nothing until the source administrator accepts a link for that folder.
7. **Given** a response that does not verifiably come from the source identity stored with the link, **When** the target receives it, **Then** the pull is rejected and nothing is staged.
8. **Given** a user who completes Promote from for a single existing job, **When** timed from opening the folder to the applied result, **Then** the task takes under two minutes.

---

### User Story 5 - Second-person approval for protected folders (Priority: P2)

A folder owner marks a folder as protected. From then on, any import or promotion that would create or change anything inside it becomes a promotion request instead of applying. A different person who may configure the protected folder reviews the preview and approves; what lands is exactly what they reviewed.

**Why this priority**: Regulated and production users will not adopt promotion without a second pair of eyes on production folders.

**Independent Test**: Mark a folder protected, raise a promotion into it as one user, confirm it does not apply, approve as a second user, and confirm exactly the previewed change lands. Confirm the requester cannot approve their own request and that a change to the source after review prevents the stale approval from applying.

**Acceptance Scenarios**:

1. **Given** a protected folder, **When** a user imports or promotes anything that would create or update an item in it or below it (including when the import was started from a folder above it), **Then** nothing is applied and a promotion request is created holding the requester, the origin, the item list and the preview.
2. **Given** an open request, **When** the requester tries to approve it, **Then** the approval is refused.
3. **Given** an open request, **When** a different user who may configure the protected folder approves it, **Then** the request is applied and the content that lands is identical to the preview that approver was shown.
4. **Given** an open request from a linked source whose items have changed on the source since the preview was produced, **When** an approver approves, **Then** nothing is applied, the request shows the updated preview, and an approval of the updated preview is required.
5. **Given** an open request, **When** the requester presses Refresh preview, **Then** the preview is replaced with the current source version and any approval given against the earlier preview no longer counts.
6. **Given** an approver looking at a preview that was refreshed after they opened it, **When** they press Approve, **Then** the approval is refused and they are shown the current preview.
7. **Given** a request that has not been approved within the expiry period, **When** the period elapses, **Then** the request expires, can no longer be approved, and its held content is deleted.
8. **Given** a request whose requester no longer holds the permissions the import needs, **When** it is approved, **Then** it fails without changing anything and records why.
9. **Given** a script calling the import with "apply immediately" into a protected folder, **When** the call completes, **Then** the response says a promotion request was created and nothing was applied.
10. **Given** a bundle that contains a folder's own configuration, **When** it is imported, **Then** the destination folder's protected flag and its linked sources are never added, removed or changed by the import.

---

### User Story 6 - Start a promotion from the source controller (Priority: P3)

A developer looking at a job on the dev controller chooses Promote to → prod-ci. Their browser opens the production controller, signed in there with their normal account, on the promotion page for the linked folder with that job already selected. They confirm, see the preview, and apply or raise a request.

**Why this priority**: A convenience entry point for people who live on the dev controller. The underlying capability is Story 4.

**Independent Test**: From a job on the source that falls within an accepted link's scope, choose Promote to, and confirm the browser arrives at the target's promotion page with the item preselected and that nothing has been fetched, staged or changed on the target until the user confirms there.

**Acceptance Scenarios**:

1. **Given** a job within the scope of an accepted link, **When** a user views the job on the source, **Then** Promote to lists the target folders that may pull it.
2. **Given** the user chooses a target, **When** their browser arrives on the target, **Then** they see the target's Promote from page for the linked folder with the item preselected, and the target has not yet contacted the source, staged anything or changed anything.
3. **Given** the preselected page, **When** the user confirms, **Then** the flow continues exactly as in Story 4 (or Story 5 for a protected folder), under the user's own permissions on the target.
4. **Given** a link that arrives on the target for a user who is not signed in or lacks permission, **When** the page loads, **Then** they go through the normal sign-in and permission checks.
5. **Given** any web page other than the target controller itself, **When** it causes a signed-in user's browser to send a request to the target, **Then** no bundle is imported, staged or applied as a result.

---

### User Story 7 - Scripted promotion (Priority: P3)

Release tooling, authenticating as a user with that user's API token, exports, inspects, imports and promotes bundles and lists and approves promotion requests, from a script or the command line.

**Why this priority**: Needed by teams with change-ticket tooling, but depends on all earlier stories.

**Independent Test**: With an API token, run an import with "apply immediately" against a folder and confirm the applied result is returned and recorded in history under the token's user.

**Acceptance Scenarios**:

1. **Given** a valid API token for a user who may import into a folder, **When** a script submits a bundle with "apply immediately", **Then** the import is previewed and applied in one call and the response lists each item's outcome and all warnings.
2. **Given** an import with "apply immediately" where any item is not permitted or the bundle is invalid, **When** the call completes, **Then** nothing is applied and the response says why.
3. **Given** the command line, **When** a user runs the export, import, inspect, list-requests and approve-request commands, **Then** each behaves as its web counterpart with the same permission checks.
4. **Given** a bundle file, **When** a user inspects it, **Then** they see the manifest and item list, and secret values are never printed.

---

### User Story 8 - Promotion history (Priority: P3)

Anyone who can see an item can see when it was promoted, by whom, from where and who approved. People who may view the item's configuration can additionally open the configuration diff of each promotion.

**Why this priority**: Audit value; depends on imports existing.

**Independent Test**: Apply an import and an approved request, then open the item's Promotion history and confirm both entries and their visibility rules.

**Acceptance Scenarios**:

1. **Given** an item created or updated by an import, **When** a user who can see the item opens Promotion history, **Then** they see an entry with who imported, when, the origin (linked source name or uploaded file) and, for requests, who approved.
2. **Given** a history entry, **When** a user who may view the item's configuration opens it, **Then** they also see the manifest and the configuration diff with secrets masked.
3. **Given** a history entry, **When** a user who may see the item but not its configuration opens it, **Then** the manifest and diff are not shown.
4. **Given** an entry for an uploaded bundle, **When** it is displayed, **Then** the source controller and exporting user named in the bundle's manifest are labelled as claimed by the bundle rather than verified.

---

### Edge Cases

- **Malformed or hostile bundle**: a bundle containing item paths that would resolve outside the destination folder, illegal item names, duplicate paths, entries that are not item configurations or the manifest, or a manifest that does not match the contents is rejected as a whole before staging.
- **Oversized bundle**: a bundle that exceeds the size limit, either as transferred or once unpacked, or that contains more items than the item limit, is rejected; the unpacked check happens while unpacking, not after.
- **Hostile configuration content**: item configurations in a bundle are untrusted input. They are read without resolving any external references, and anything taken from a bundle or from a source controller (names, addresses, user names, descriptions) is displayed as plain text.
- **Target changed since preview**: if any affected item on the target was changed, created or deleted between preview and apply, the apply is refused and a fresh preview is required.
- **Type conflict**: a bundle item whose path exists on the target as a different kind of item (job vs folder, or a different job type) is reported as a conflict and blocks the apply.
- **Name hidden from the user**: a bundle item whose path is taken by an item the user cannot see is reported as not permitted, with no further detail.
- **Concurrent imports**: two applies touching the same item cannot interleave; the second is refused and asked to re-preview.
- **Job is building during update**: the update follows the same behaviour as changing the job's configuration by hand while it builds.
- **Missing or older plugin on the target**: shown as a warning per item. If the item then fails to load during apply, the whole import is rolled back.
- **Abandoned preview**: staged content that is never applied is deleted after the retention period; a preview whose staged content is gone asks the user to start again.
- **Staged content of another user**: a user cannot view, apply or discard a preview that someone else started, unless it is a promotion request they are entitled to see.
- **Link moved**: if the folder holding an accepted link is renamed or moved, the link becomes inactive until the source administrator accepts it for the new location.
- **Source unreachable at approval**: the approval is not applied, the request stays open, and the approver is told the source could not be checked.
- **Request for an uploaded bundle**: its held content is kept for as long as the request is open, independent of the retention period for ordinary previews.
- **Protected flag changed while requests are open**: open requests stay requests and still need approval. Turning protection on or off is itself recorded and visible in the folder's promotion history.
- **Clock difference between controllers**: requests are accepted only within a small tolerance either side of the source's clock; outside it the user sees a message pointing at clock difference.
- **Controller restart during apply**: on restart the interrupted import is rolled back to the pre-import state and reported as failed.
- **No links accepted**: a controller that has accepted no links reveals nothing through the controller-to-controller entry point.

## Requirements *(mandatory)*

### Functional Requirements

#### Bundles and export

- **FR-001**: The system MUST represent a set of jobs and folders as a single bundle file containing each item's configuration at its relative path, each folder's own configuration with every included nested item, and a manifest stating item paths and types, the source controller's address and identity fingerprint, the exporting user, the export time, the plugin versions the configurations rely on, and which items had their secrets omitted.
- **FR-002**: Users MUST be able to export any job or folder they may view the configuration of, from the item's page, through a scriptable web interface and from the command line.
- **FR-003**: A folder export MUST include only those nested items whose configuration the exporting user may view, checked per item, and MUST tell the user how many items were left out.
- **FR-004**: Recoverable secret values MUST be included in an export only for items the exporting user is permitted to configure. For every other item the bundle MUST contain no recoverable secret, matching what that user can obtain from the item's configuration today.
- **FR-005**: When secrets are included in an exported file, they MUST be protected with a key derived from a passphrase supplied by the exporter, using an authenticated, industry-standard scheme with a deliberately slow key derivation (the PRD's stated parameters are the baseline), a fresh random salt per bundle, and protection that detects any alteration of a protected value or its position in the bundle.
- **FR-006**: The system MUST refuse to include secrets when no passphrase is given or when the passphrase is shorter than the minimum length (see Assumptions), and MUST offer to export without secrets instead.
- **FR-007**: A passphrase MUST only ever be supplied in a request body or interactive prompt. It MUST NOT be accepted in a web address, and MUST NOT be logged, stored, or echoed back.
- **FR-008**: Credentials held in a separate credentials store and referenced by identifier MUST NOT be exported; only the reference travels.
- **FR-009**: A bundle MUST NOT carry a folder's promotion settings (linked sources, protected flag) or any promotion history or requests.
- **FR-010**: The bundle format, including how secrets are protected, MUST be publicly documented so that operations teams can inspect and compare bundles with their own tools.
- **FR-011**: Users MUST be able to inspect a bundle (manifest, item list, configuration) from the command line; the inspection MUST NOT print secret values.

#### Import, preview and apply

- **FR-012**: Users MUST be able to import a bundle into any folder (and administrators into the top level) from the folder's page, through a scriptable web interface and from the command line. Items are placed under that folder keeping their relative paths.
- **FR-013**: Before anything is staged, the system MUST validate a bundle and reject it as a whole if: any path would resolve outside the destination, any item name is not a legal item name, paths are duplicated, it contains entries other than item configurations and the manifest, the manifest does not match the contents, or it exceeds the configured limits on transferred size, unpacked size or item count.
- **FR-014**: The system MUST treat every bundle and everything in it as untrusted, whether uploaded or pulled: configuration is read without resolving external references, and manifest and item data are shown as plain text.
- **FR-015**: Importing MUST never by itself change an item. The system MUST first show a preview with one row per item marked create, update, unchanged, conflict or not permitted, with a side-by-side configuration diff for updates in which every secret value is masked and secret changes are shown only as "secret changed".
- **FR-016**: The preview MUST list, per item: plugins the configuration relies on that are missing or older on the target; referenced credential identifiers that are not available to the destination; and agent labels that match no agent. These checks MUST reveal only what the importing user could already find out when configuring an item in that destination.
- **FR-017**: Each item in an import MUST be authorised individually as the importing user, using the same rules as doing the same thing by hand: creating an item requires permission to create that kind of item in its immediate parent folder; updating an existing item (including a folder's own configuration) requires permission to configure that item. Permission on the folder where the import was started MUST NOT substitute for these.
- **FR-018**: If any row is not permitted or in conflict, the import MUST NOT be applicable at all, and the preview MUST NOT show the existing configuration of an item the user may not view the configuration of.
- **FR-019**: Imported configuration MUST be subject to every validation and restriction that applies when the same user submits the same configuration through the existing configuration interfaces; an import MUST NOT grant, pre-approve or carry over anything those interfaces would not.
- **FR-020**: When an item with the same path already exists, apply MUST replace its configuration in place and keep its build history, next build number and workspace. For an existing folder, the folder's own configuration is updated as well as its items, except its promotion settings, which are always left as they are on the target. Items on the target that are not in the bundle MUST be left alone.
- **FR-021**: Newly created items MUST start with the target's normal first build number.
- **FR-022**: Apply MUST be all-or-nothing: if any item cannot be written or fails to load, every item already written is restored to its pre-import state, created items are removed, and the failure is reported per item. This MUST also hold if the controller stops during apply.
- **FR-023**: Apply MUST be refused, and a fresh preview required, if any affected item on the target has changed since the preview was computed or if another apply is in progress on any of the same items.
- **FR-024**: Permissions MUST be re-checked at apply time, not only at preview time.
- **FR-025**: Staged previews MUST be usable only by the user who created them (and, for promotion requests, the people entitled to see the request), MUST hold secrets only in a form protected by the target controller, and MUST be deleted after apply or after the configured retention period.
- **FR-026**: The scriptable interface MUST support preview-then-apply in a single call for use with API tokens, returning each item's outcome and all warnings. Requests that change state and are authenticated by a browser session MUST carry the controller's normal protection against cross-site request forgery, with no exemption for any promotion address.

#### Linked controllers

- **FR-027**: A user permitted to configure a folder MUST be able to add, edit, test and remove source controllers on that folder, each with a name and an address.
- **FR-028**: When a source is added or tested, the system MUST contact the address to read the source's identity and show a collision-resistant fingerprint of it for out-of-band comparison. The identity confirmed by the folder owner MUST be stored with the link and is what all later exchanges with that source are checked against. A later change in the source's identity MUST deactivate the link until re-confirmed.
- **FR-029**: The connection check MUST: accept only standard web addresses with no embedded credentials, query or fragment; follow redirects only within the same host and never from a secured to an unsecured address; apply time and size limits; send no credentials or signatures; and report only a categorised outcome (reachable Jenkins controller, unreachable, not a Jenkins controller, redirected to host X, response status). It MUST NOT display, store or log any body content returned by the remote server.
- **FR-030**: The system MUST warn the folder owner when a source address is not secured in transit.
- **FR-031**: For a link awaiting acceptance, the target MUST show its own identity and the folder the link belongs to so that they can be sent to the source administrator.
- **FR-032**: Only an administrator of the source controller MUST be able to accept a link. Accepting records the target controller's identity, the target folder, the target's address, the source folders that target folder may pull from (the scope), who accepted and when. A link with an empty scope allows nothing.
- **FR-033**: The source administrator MUST be able to view, narrow, widen and revoke accepted links at any time, with immediate effect.
- **FR-034**: A link MUST be usable only from the target folder it was accepted for and that folder's descendants. If that folder is renamed or moved, the link MUST become inactive until accepted again.

#### Pulls

- **FR-035**: Users who may create items in a folder with an active link MUST be able to browse the source's items within the link's scope and pick jobs and folders to promote.
- **FR-036**: Every request from a target to a source MUST be verifiably made by the target controller and MUST be bound to: the specific operation (browse or pull), the intended source controller, the requesting target folder, the exact items or path requested, the time of the request, and a value that makes it usable once. The source MUST reject requests that fail verification, are older or newer than a small tolerance, have been seen before, or were made out for a different controller, folder or operation.
- **FR-037**: The source MUST serve browse and pull requests only for items within the scope accepted for that target controller and folder, and MUST answer out-of-scope and non-existent items identically.
- **FR-038**: The source's controller-to-controller entry point MUST reveal nothing to unverified callers (not item names, not the existence of links, not which check failed) and MUST do only minimal work before a request is verified.
- **FR-039**: A pull MUST NOT depend on any person's account on the source. Within the accepted scope, the source returns the requested items regardless of which user on the target asked.
- **FR-040**: Secrets in a pulled bundle MUST be protected so that only the target controller named in the link can recover them; no passphrase is involved.
- **FR-041**: The target MUST verify that a pull or browse response comes from the source identity stored with the link and answers the request it sent, and MUST reject it otherwise.
- **FR-042**: Requests from a target to a source MUST NOT follow redirects to another host.
- **FR-043**: A pulled bundle MUST pass through exactly the same validation, preview, authorisation and apply rules as an uploaded bundle.
- **FR-044**: On a source controller, items within the scope of an accepted link MUST offer Promote to for each target folder that may pull them. Choosing one MUST do no more than open the target's Promote from page for that folder with the item preselected. No bundle, secret or passphrase passes through the browser, and nothing is fetched, staged or changed on the target until the user confirms on the target's own page.

#### Protected folders and promotion requests

- **FR-045**: A user permitted to configure a folder MUST be able to mark it protected or unprotected. Each change of the flag MUST be recorded with who and when and be visible in the folder's promotion history.
- **FR-046**: If any item in an import or promotion would be created or updated inside a protected folder or any of its descendants, wherever the import was started, the import as a whole MUST NOT apply and MUST instead create a promotion request holding the requester, the origin, the item list, the preview and the exact content previewed.
- **FR-047**: A promotion request MUST be approvable only by a user who may configure the protected folder (every protected folder involved, if more than one) and who is not the requester.
- **FR-048**: An approval MUST be tied to the exact content of the preview the approver was shown. Approval applies the request, and what is applied MUST be identical to that content. If the request's preview has changed since the approver loaded it, the approval MUST be refused.
- **FR-049**: For requests from a linked source, the system MUST check the source at approval time. If the listed items are unchanged since the preview, the request is applied. If they differ, nothing is applied, the request's preview is replaced with the current version, and approval of the new preview is required. No content MUST ever land in a protected folder that an approver other than the requester has not been shown.
- **FR-050**: The requester MUST be able to refresh an open request's preview from the linked source. Refreshing invalidates any approval in progress against the previous preview. The item list of a request cannot change; a different item list requires a new request.
- **FR-051**: At approval time the system MUST re-check that the requester still holds the permissions the import needs (FR-017) and that the target has not changed since the preview (FR-023); otherwise the request fails or is re-previewed without changing anything.
- **FR-052**: Requests not approved within the configured expiry period MUST expire, after which they cannot be approved and their held content is deleted. Held content for an open request MUST be kept until the request is applied, fails or expires.
- **FR-053**: A promotion request and its preview MUST be visible only to its requester and to users who may configure the protected folder. Requests MUST be listable and approvable from the folder's page, the scriptable interface and the command line.
- **FR-054**: A request MUST move through the states open, applying, applied, failed and expired, and MUST record requester, approver, timestamps and the preview that was approved.

#### History, administration and observability

- **FR-055**: Every item created or updated by an import MUST get a promotion history entry recording who imported, when, the origin (linked source, or uploaded file identified by its digest), the manifest, the preview diff with secrets masked and, for requests, who approved.
- **FR-056**: Users who can see an item MUST be able to see the who, when, origin and approver of its history entries. The manifest and configuration diff MUST be shown only to users who may view the item's configuration.
- **FR-057**: Manifest details of uploaded bundles (source controller, exporting user, export time) MUST be labelled as claimed, not verified, wherever shown.
- **FR-058**: Every import and every approval MUST be attributed to the authenticated user who performed it, or to the user whose API token was used. No import MUST occur without such a user having explicitly requested it on the target controller.
- **FR-059**: Administrators MUST be able to set instance-wide limits: maximum bundle size (default 200 MB, applied to transferred and to unpacked size), maximum number of items per bundle, retention of staged previews (default 24 hours) and request expiry (default 7 days).
- **FR-060**: Promotion actions MUST be shown to a user only where that user holds the permission the action needs.
- **FR-061**: The system MUST count bundles exported, bundles imported (items created and updated separately), pulls, requests opened, approved and expired, and the time from preview to apply.
- **FR-062**: The system MUST provide detailed diagnostic logging for request verification and import steps, and MUST notify registered audit integrations of exports, imports, link changes, and request state changes. Logs and notifications MUST never contain secret values, passphrases or request signatures.

### Permission summary

| Action | Who may do it |
|---|---|
| Export an item | May view the item's configuration (per item) |
| Include an item's secrets in an export | May configure that item |
| Import or promote: create an item | May create items in that item's immediate parent folder |
| Import or promote: update an item or a folder's own configuration | May configure that item |
| Add, edit, test or remove a source on a folder | May configure the folder |
| Mark a folder protected or unprotected | May configure the folder |
| View a promotion request | Requester, or may configure the protected folder |
| Approve a promotion request | May configure the protected folder and is not the requester |
| Accept, scope or revoke a link | Administrator of the source controller |
| Set instance-wide limits | Administrator |
| View promotion history summary | May see the item |
| View manifest and diff in promotion history | May view the item's configuration |

### Key Entities

- **Bundle**: a portable file holding the configuration of one or more jobs and folders, a manifest, and optionally protected secrets. Either passphrase-protected (exported to a file) or protected for one specific target controller (pulled).
- **Manifest**: describes a bundle: item paths and types, source controller address and identity fingerprint, exporting user, export time, plugin versions relied on, items whose secrets were omitted. Unverified for uploaded bundles.
- **Source link (target side)**: belongs to one folder; a name, the source's address and the source's confirmed identity; active or inactive.
- **Accepted link (source side)**: the target controller's identity and address, the target folder, the scope of source folders it may pull from, who accepted and when.
- **Staged import**: a validated bundle held on the target with its computed preview, owned by the user who started it, deleted after apply or after the retention period.
- **Preview**: per item, the planned action (create, update, unchanged, conflict, not permitted), the masked configuration diff and warnings; identified so that an apply or approval can be tied to one exact preview.
- **Promotion request**: a staged import waiting for approval: destination folder, origin, fixed item list, requester, approver, state, timestamps, and the preview and content to be applied.
- **Protected folder**: a folder flag that turns every import into it or below it into a promotion request.
- **Promotion history entry**: per item, per applied import: who, when, origin, manifest, masked diff, approver.
- **Instance settings**: bundle size and item limits, staged-preview retention, request expiry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The median time for a user to move one job between linked controllers, from opening the folder to seeing the applied result, is under 2 minutes.
- **SC-002**: A promoted job that stores secrets completes its first build on the target with no one re-entering a secret, in 100% of tested cases where the exporter was allowed to configure the job or the job was pulled over a link.
- **SC-003**: Support tickets tagged "secrets lost after copy" fall by 80% within two quarters of the long-term-support release that contains the feature.
- **SC-004**: In 100% of updates of an existing job, its build history, next build number and workspace are the same before and after.
- **SC-005**: In 100% of imports where one item fails, no item on the target differs from its pre-import state afterwards.
- **SC-006**: For every combination of persona and action in the permission summary, a user can do through bundles and promotion only what they could already do by hand on that controller; in particular no user obtains a secret, a configuration or an item name they could not obtain before, and no user changes an item they could not change before.
- **SC-007**: 100% of changes that land in a protected folder through promotion were shown, in exactly the form that landed, to a person other than the requester who then approved them.
- **SC-008**: After the one-time link acceptance, 95% of promotions between linked controllers complete without any administrator action.
- **SC-009**: 100% of imports appear in the history of each affected item with the user who performed them.
- **SC-010**: A folder of at least 500 jobs in nested folders can be exported and imported in one operation on a controller with default resource settings.
- **SC-011**: At least 90% of first-time users complete an export-and-import of a single job without consulting documentation.

## Decisions that depart from the PRD

Each item keeps the PRD's goal and changes a mechanism that would have worked against it. They are recorded here because nobody was available to confirm them; each should be reviewed by the product manager and engineering lead before planning.

1. **Secrets on export need permission to configure, not just to view (PRD FR-2, FR-3, story 4).** The PRD gives export, including decrypted secrets under a passphrase the exporter chooses, to anyone who may view configuration. Today those users receive configuration with secrets removed; and the PRD notes developers hold view rights across several teams' folders. As written, any developer could take every stored secret from every job they can view. Decision: view-only users can still export, without secrets (FR-004). Consequence for PRD story 4: a developer who cannot configure `mobile/ios-nightly` gets it without its secrets.
2. **Passphrase never in a web address (PRD §9 `export?passphrase=…`).** Addresses are recorded in access logs, proxies and browser history. Decision: body or prompt only (FR-007); an export that includes secrets is therefore not a plain link.
3. **Import is authorised per item, and updating needs permission to configure (PRD §8, FR-7).** The PRD requires only permission to create in the destination folder, which would let a user overwrite jobs and folder settings they may not configure, contradicting G4. Decision: FR-017 and FR-018.
4. **Imports never change promotion settings (PRD FR-7 "folder-level settings").** Otherwise a bundle could switch off a folder's protection or add a source to it. Decision: FR-009, FR-020.
5. **Connection check shows no remote content and does not follow redirects to other hosts (PRD FR-9).** Showing the first 2 KB of whatever any address returns, after following redirects, would let a folder owner use the controller to read internal services that only the controller can reach (for example cloud metadata or internal admin pages). Decision: categorised outcome only, same-host redirects only (FR-029). The redirect target's host name is shown so that a sign-in gateway can still be recognised.
6. **Links are accepted per target folder with an explicit source scope (PRD FR-10 to FR-12).** In the PRD a link trusts a whole controller and pulls run as the system, so any user who may configure any folder on a linked target could add the source to their folder and pull every job on the source with its secrets, and browse all item names. Decision: the source administrator accepts a link for one target folder and states which source folders it may pull (FR-032, FR-034, FR-037). Pulls still need no personal account on the source (FR-039). The administrator step remains one-time per team folder; G7 holds in that sense, though it is one acceptance per folder rather than per controller.
7. **Pull requests are bound to more than time and item list (PRD §6.2).** The PRD's signed content would let a request be repeated within five minutes, reused against another source that trusts the same target, or a browse request be reused as a pull. Decision: FR-036. Responses are also verified against the source's stored identity (FR-041), since the PRD leaves the returned bundle unauthenticated.
8. **Promote to… does not send a bundle through the browser and nothing is exempt from cross-site request protection (PRD FR-13).** Exempting the import address would let any web page a signed-in user visits submit a bundle to their production controller, and with "apply immediately" apply it. It would also carry the bundle and its secrets through the browser, and depends on browsers sending session cookies on cross-site posts, which current browsers increasingly do not. Decision: Promote to opens the target's Promote from page with the item preselected and the target pulls over the link (FR-044, FR-026). Cost: one extra confirmation click on the target compared with PRD story 2. Scripts with API tokens are unaffected.
9. **Approval is tied to the content reviewed; no silent re-pull after approval (PRD FR-16).** In the PRD, an approved request re-pulls at apply time and stays valid while the item list is unchanged, so a requester could change the job after it was reviewed and have the unreviewed version land, defeating G5. Decision: the source is checked when the approver approves; if it changed, the approver sees and must approve the new version (FR-048, FR-049). The PRD's freshness aim is kept: a stale version never lands, and neither does an unreviewed one. The separate "approved" waiting state is dropped because approval applies immediately.
10. **History diff needs permission to view configuration (PRD §8, FR-18).** Showing configuration diffs to everyone who can merely see the item would expose configuration to people who cannot read it today. Decision: FR-056.
11. **Held content for requests outlives the 24-hour staging retention (PRD §7 vs FR-16).** A request for an uploaded bundle can wait up to 7 days, so its content cannot be deleted after 24 hours. Decision: FR-052.

## Assumptions

- **PRD open question 1**: bundles do not carry the next build number; created items start at the target's normal first build number (FR-021).
- **PRD open question 2**: a missing or older plugin on the target is a warning, not a block; if the item then fails to load, the atomic apply rolls back. Scripted applies proceed with warnings returned in the result.
- **PRD open question 3**: the user-facing name is "Promote" / "Promotion" until the planned naming test says otherwise; the name is not a requirement.
- **PRD open question 4**: large exports are a capacity requirement (SC-010); how the bundle is produced is left to planning.
- **Minimum passphrase length** is 12 characters. The PRD's stated algorithm parameters are treated as a floor that planning may raise.
- **Fingerprints** shown for comparison use a collision-resistant digest of the full identity; if the controller's existing identity page shows a weaker fingerprint, the promotion pages show the stronger one.
- **Maximum items per bundle** defaults to 5,000 and is adjustable by administrators. The unpacked-size limit defaults to the same value as the bundle size limit.
- **Clock tolerance** for controller-to-controller requests is 5 minutes either side.
- **"Folder" means any item that can contain other items.** Folders and separate credentials stores are provided by plugins, not by this repository's core. Planning must decide how folder-level settings and credential-identifier checks are provided when those plugins are present and how the feature degrades when they are not (the top level of the controller is always a valid import destination for administrators).
- **Secrets** means values held with the controller's standard secret protection inside an item's configuration. Values a plugin stores in plain text in a configuration travel as plain text, as they already do today.
- **Applying an update while a job is building** follows existing behaviour for configuration changes.
- **Protection governs promotion only.** A user who may configure a protected folder can still change its jobs by hand or remove the flag; the flag change is recorded (FR-045). This matches the design partner's "not a change board" request.
- **Approver independence** is by user account. An API token acts as its user, so a requester's own token cannot approve their request.
- **A link from a subfolder** uses the nearest ancestor folder's sources; the source-side scope is what bounds what can be pulled.
- **Unsecured source addresses** are allowed with a warning, because secrets and responses are protected independently of transport; planning may add an administrator option to forbid them.
- **Out of scope**, as in the PRD: copying build records, artifacts or workspaces; converting jobs to other definition formats; moving agents, clouds, global configuration or global credential stores; installing plugins; two-way synchronisation.
- **Documentation** ("Promoting jobs between controllers", "Bundle format reference", "Migrating from Job Import plugin") is delivered with the feature but lives outside this repository.
- **The project constitution** is still an unfilled template, so no constitution principles were applied.
