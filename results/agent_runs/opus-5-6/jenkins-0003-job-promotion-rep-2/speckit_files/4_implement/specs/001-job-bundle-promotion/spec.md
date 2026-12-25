# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Job Bundles & Controller-to-Controller Promotion (v1.4): let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from its dev controller to production in one step without a Jenkins administrator copying `config.xml` files by hand."

> References such as "PRD FR-9" point to the source PRD. Requirements numbered `FR-001` onwards belong to this specification. Where this specification deliberately differs from the PRD, the difference and its reason are listed under [Decisions that change the PRD](#decisions-that-change-the-prd).

## User Scenarios & Testing *(mandatory)*

**Terms**: the **source** is the controller items come from; the **target** is the controller they land on. A **bundle** is one file holding jobs and folders. A **share** is a source folder made available to one destination folder on a linked target.

### User Story 1 - Move jobs with a bundle file and a preview (Priority: P1)

Someone exports a job or folder as a single file protected by a passphrase, imports it into a folder on another controller, sees exactly what will change, and applies it. Existing jobs are updated in place. This serves trying a job in a sandbox, backing up a folder, and moving a team (Tessellate's 312-job `games/arcade/`).

**Why this priority**: Every other story depends on bundles, previews and safe apply. On its own it already replaces copy scripts and re-typed secrets.

**Independent Test**: Export a folder containing nested jobs with stored secrets from one controller, import it on a second, unlinked controller, and confirm that jobs build without re-entering secrets and that existing jobs keep their history.

**Acceptance Scenarios**:

1. **Given** a user with Item/Configure on a job that stores a secret, **When** they export it with a passphrase and import it elsewhere with the same passphrase, **Then** the job builds on the target without anyone re-typing the secret.
2. **Given** a user with Item/ExtendedRead but not Item/Configure on a job, **When** they export it, **Then** the bundle contains the configuration without its secret values, and both the export result and the import preview say which values are missing.
3. **Given** a target job at build #412, **When** an import updates it, **Then** its next build is #413 and its build history and workspace remain.
4. **Given** a preview is open, **When** the user has not chosen Apply, **Then** no item on the target has been created, changed or activated.
5. **Given** a user with Item/Create but not Item/Configure on an existing job, **When** they import a bundle that would update that job, **Then** the preview marks the row as not permitted and the import cannot be applied.
6. **Given** an import of 20 items in which one cannot be loaded, **When** it is applied, **Then** none of the 20 changes remain and the user is told which item failed and why.
7. **Given** a wrong passphrase or an altered bundle, **When** it is imported, **Then** it is rejected before a preview is shown and nothing changes.

---

### User Story 2 - Link controllers and promote from the target (Priority: P1)

A folder owner adds `dev-ci` as a source on `payments/`. The source administrator accepts the target controller once. The owner of the source folder shares it with `payments/` on the target. From then on, a release lead opens `payments/`, chooses **Promote from… → dev-ci**, picks `settlement-batch`, reviews the preview and applies it.

**Why this priority**: This is the headline outcome: dev to production in one step, without admin tickets.

**Independent Test**: Link two controllers, share one source folder, promote a job from it, and confirm that items outside the share can be neither listed nor fetched.

**Acceptance Scenarios**:

1. **Given** an active link and share, **When** a release lead promotes an existing job, **Then** the preview shows one updated item, its configuration changes and the number of changed secrets, and applying it keeps the job's history.
2. **Given** a user with no account on the source, **When** they promote from a shared folder, **Then** the promotion succeeds using their permissions on the target.
3. **Given** a linked controller, **When** it asks for an item that is not shared with the destination folder, **Then** the source refuses in the same way as for an item that does not exist.
4. **Given** a link accepted by the administrator, **When** a second team wants to promote, **Then** its folder owners can add the source and share their own folder without an administrator.
5. **Given** a source address that returns something other than a Jenkins identity page, **When** the owner tests it, **Then** the form explains the likely cause without displaying the content the server returned.
6. **Given** a source whose identity no longer matches the confirmed fingerprint, **When** a promotion is attempted, **Then** it is refused until a folder owner confirms the new fingerprint.

---

### User Story 3 - Second-person approval for protected folders (Priority: P2)

Jonas marks `release/` as protected. A developer's promotion into it becomes a promotion request. Another person who can configure the folder reviews the preview and approves it, and what they reviewed is what lands.

**Why this priority**: Regulated and release-focused teams need it before using promotion in production folders, but it builds on Stories 1 and 2.

**Independent Test**: Mark a folder protected, raise a request, and confirm the requester cannot approve it, a second authorised user can, and content that changed since review does not land without a new approval.

**Acceptance Scenarios**:

1. **Given** a protected folder, **When** anyone imports into it or into anything inside it by any route, **Then** a promotion request is created and no item changes.
2. **Given** a requester who also holds Item/Configure or Overall/Administer, **When** they try to approve their own request, **Then** approval is refused.
3. **Given** an approved request whose source content is unchanged since review, **When** it is applied, **Then** the reviewed change lands and history records requester and approver.
4. **Given** the source or target content changed after the approver's review, **When** the request would be applied, **Then** nothing lands, the approval is cleared, the preview is updated, and the request is open for a new review.
5. **Given** the requester refreshes an open request while an approver is viewing it, **When** the approver approves the older preview, **Then** the approval is refused and the new preview is shown.
6. **Given** an import on a parent folder that includes items inside a protected subfolder, **When** it is submitted, **Then** the whole import becomes a promotion request.
7. **Given** a request that has not been approved within 7 days, **When** the period ends, **Then** it expires and can no longer be approved.

---

### User Story 4 - Start a promotion from the source (Priority: P2)

A developer viewing `signalling/interlock-tests` on the dev controller chooses **Promote to… → prod-ci**. Their browser opens the production controller, where they are signed in as themselves, with the preview for that item loaded.

**Why this priority**: It matches where developers work and is Meridian's preferred flow, but Story 2 gives the same result from the other side.

**Independent Test**: Follow **Promote to…** between two controllers on unrelated domains and confirm the preview opens under the user's target account and nothing changes until they apply it.

**Acceptance Scenarios**:

1. **Given** an item shared with a folder on the target, **When** a user chooses **Promote to…**, **Then** they land on the target's preview for that item and destination folder.
2. **Given** the user is not signed in on the target, **When** they are handed off, **Then** they sign in first and then reach the same preview.
3. **Given** any web page that sends a signed-in user's browser to the target's promotion pages, **When** the page loads, **Then** no item changes and no promotion request is raised or approved unless the user confirms on the target itself.

---

### User Story 5 - Automate imports from release tooling (Priority: P2)

Corvane's release tool imports and applies a bundle in one call, using a user's API token, after a change ticket is approved.

**Why this priority**: Larger customers release through scripts, but the capability reuses the interactive behaviour.

**Independent Test**: Run a preview-and-apply import with an API token and compare the result, permissions and history with the same import made in the UI.

**Acceptance Scenarios**:

1. **Given** an API token whose user has the required permissions, **When** a script imports with apply requested, **Then** the changes are applied and the response lists the result for each item.
2. **Given** a protected destination, **When** a script requests apply, **Then** the response identifies the promotion request that was created and states that nothing was applied.
3. **Given** a signed-in browser session without the controller's own request-forgery protection token, **When** it submits an import, **Then** the request is refused.

---

### User Story 6 - See who promoted what (Priority: P3)

Anyone looking at a promoted job can see who promoted it, when, from where, and who approved it. People who may read its configuration can also see what changed.

**Why this priority**: It provides accountability, but promotions work without the page being complete.

**Independent Test**: Apply one direct import and one approved request, then view the history as users with different permissions.

**Acceptance Scenarios**:

1. **Given** a promoted item, **When** a user with Item/Read opens **Promotion history**, **Then** they see importer, time, source and any approver.
2. **Given** a user with Item/Read but not Item/ExtendedRead, **When** they open the history, **Then** configuration changes and manifest details are not shown.
3. **Given** a bundle that contained several items, **When** a user views the history of one, **Then** it does not reveal the names or contents of items they cannot see.

### Edge Cases

- **Different item type at the same path**: the preview reports a conflict for that row and the import cannot be applied.
- **Hidden name conflict**: if a path is taken by an item the user cannot see, the import is refused with the same wording Jenkins uses when creating an item by hand.
- **Target changed between preview and apply**: nothing is applied; the user gets an updated preview.
- **Unsafe or malformed bundle** (paths that leave the destination folder, links, duplicate paths, invalid names, content not listed in the manifest, excessive expanded size): rejected in full before preview.
- **Folder export with items the user cannot read**: omitted. The result states that some items may have been left out without naming them.
- **Missing plugins, credential IDs or labels, or an older plugin on the target**: shown as warnings. Apply is still allowed, but an item that cannot load fails the whole import.
- **A share or link is removed while a request is waiting**: applying fails with a clear reason and nothing changes.
- **A user's permission is removed between preview and apply, or approval and apply**: permissions are checked again and nothing is applied.
- **Controller restarts during apply**: on startup the import is rolled back to the pre-import state before the affected items can run.
- **Two imports touch the same item at once**: one proceeds; the other gets an updated preview.
- **Source unreachable**: the user sees that the source could not be reached; open requests stay open.
- **Folder deleted or renamed while requests are open**: requests for a deleted folder are closed; requests follow a renamed folder. A share names its destination, so it must be re-confirmed on the source after a rename.
- **An approved request fails while applying**: it is marked failed, all changes are rolled back, and a new request is needed.

## Requirements *(mandatory)*

### Functional Requirements

#### Bundles and export

- **FR-001**: Users MUST be able to export any job or folder they hold Item/ExtendedRead on as a single `.jbundle` file, from the item's page, the HTTP API and the command line.
- **FR-002**: A bundle MUST contain each item's configuration at its relative path and a manifest listing item paths and types, source address, source identity fingerprint, exporting user, export time and referenced plugin versions.
- **FR-003**: A folder export MUST include the folder's own configuration and every nested item on which the exporter holds Item/ExtendedRead, and MUST omit all others.
- **FR-004**: Secret values MUST be included only for items on which the exporter holds Item/Configure. For other items every value Jenkins redacts from users without Item/Configure MUST be left out and marked as omitted, and the exporter MUST be told before downloading.
- **FR-005**: Credentials stored in a folder's own configuration MUST be included only if the exporter may also manage credentials in that folder; otherwise they MUST be omitted and marked. Credentials referenced by ID MUST NOT be exported.
- **FR-006**: Included secrets MUST be encrypted with a key derived from a passphrase the exporter supplies, using AES-256-GCM and PBKDF2-HMAC-SHA256 with 600,000 iterations and a fresh random salt for each bundle. Secrets MUST never appear in a bundle in readable form or encrypted only with the source's own key.
- **FR-007**: Passphrases MUST be at least 14 characters, and the export form MUST offer to generate one. They MUST NOT be accepted in a web address or as a visible command-line argument, and MUST NOT be stored or logged.
- **FR-008**: Any change to a passphrase-protected bundle's manifest, configurations or secrets after export MUST be detected on import and cause rejection.
- **FR-009**: The bundle format MUST be publicly documented. The inspection command MUST list contents and compare bundles without displaying secret values.

#### Import and preview

- **FR-010**: Users MUST be able to import a bundle into a folder from its page, the HTTP API and the command line. Importing at the top level of the controller MUST require Overall/Administer. Items MUST keep their relative paths beneath the destination.
- **FR-011**: Imports MUST require the permissions needed to make the same change by hand, checked for every item: Item/Create in the folder where an item is created, including rules on which item types and names are allowed there; Item/Configure on every existing job or folder that is updated; and permission to manage credentials wherever folder credentials would change.
- **FR-012**: Every apply MUST run with the authority of the person applying it (for a promotion request, the approver) and MUST NOT run with system authority. Any existing review Jenkins requires for a configuration, such as script approval, MUST still apply.
- **FR-013**: Before anything changes, the preview MUST show for each item: create, update, unchanged, conflict or not permitted; a side-by-side configuration comparison; the number of secrets changed or omitted; and missing or older plugins, missing credential IDs and labels matching no node.
- **FR-014**: Previews MUST mask every secret value on both sides. Existing target configuration MUST be shown only to users holding Item/ExtendedRead on that item.
- **FR-015**: Changes to who can access a folder, and changes to stored folder credentials, MUST be called out separately in the preview.
- **FR-016**: Preparing a preview MUST NOT create, load into service, schedule or run any item.
- **FR-017**: Updating an item MUST replace its configuration while keeping its build history, next build number and workspace. Target items absent from the bundle MUST be left alone. Newly created items MUST start with their own build numbering.
- **FR-018**: Where a secret was omitted, an update MUST keep the target's current value for that field if there is one; otherwise the field MUST be left empty and listed in the preview.
- **FR-019**: A bundle MUST NOT carry or change a folder's protected status, source controllers or shares. The target's existing values MUST be kept on update, and the preview MUST state that new folders start unprotected.
- **FR-020**: Apply MUST be all-or-nothing. On any failure or interruption, created items MUST be removed and updated items restored to their pre-import configuration.
- **FR-021**: Apply MUST act on exactly the content that was previewed and MUST re-check permissions, protected status and the target's current state. If the target changed since the preview, the user MUST be given a new preview instead.
- **FR-022**: Bundles MUST be treated as untrusted. The system MUST enforce limits on uploaded size, expanded size and item count, and MUST reject any content that would be written outside the destination or that is not a valid item configuration.
- **FR-023**: Uploaded content awaiting apply MUST be available only to the user who submitted it (or, for a promotion request, those allowed to view the request), MUST NOT hold readable secrets, and MUST be deleted after apply or after the retention period.

#### Linked controllers

- **FR-024**: Users with Item/Configure on a folder MUST be able to add, edit, test and remove source controllers for it. Sources MUST be usable by that folder and its subfolders only.
- **FR-025**: When a source is added, the system MUST fetch its public identity and show its fingerprint for the owner to confirm. The confirmed identity MUST be used to verify every later response. Fingerprints MUST use SHA-256 or stronger.
- **FR-026**: Connection checks MUST accept only HTTP and HTTPS addresses and MUST refuse loopback, link-local and cloud-metadata destinations unless an administrator has explicitly allowed the address. The same checks MUST apply to the actual address connected to and to every redirect, for identity checks, item listings and pulls.
- **FR-027**: Connection checks MUST follow a limited number of redirects within the same host, including from HTTP to HTTPS. A redirect to another host MUST be reported by host name and not followed.
- **FR-028**: When a connection check fails, the form MUST show the HTTP status, where there is one, and a plain-language likely cause (sign-in page, wrong path, not Jenkins, unreachable). It MUST NOT show any of the returned content.
- **FR-029**: A source administrator (Overall/Administer) MUST be able to accept a target controller by its fingerprint, record its name and address, and later remove it. Removal MUST take effect immediately. Acceptance alone MUST NOT expose any item.
- **FR-030**: A user on the source MUST be able to share a folder with one named destination folder on an accepted target, and to withdraw the share. Sharing MUST require Item/Configure on the folder and everything in it at that time, and the form MUST explain that items added later are included. Folder credentials MUST be included only if the sharer may manage them.
- **FR-031**: A linked controller MUST be able to list and fetch only items within folders shared with the destination folder it is acting for. Requests for anything else MUST be refused without revealing whether the item exists.
- **FR-032**: Every listing and pull request MUST be signed by the target controller. The signature MUST cover the operation, the items, the destination folder, the intended source, the time and a single-use value. The source MUST reject unknown signers, altered requests, repeats, and requests more than 5 minutes from its own clock in either direction.
- **FR-033**: Every response MUST be verifiable as coming from the confirmed source and as the answer to that specific request. Secrets in it MUST be readable only by the requesting target. A pulled bundle MUST NOT be accepted as an uploaded bundle.
- **FR-034**: Users MUST be able to choose **Promote from…** on a folder, browse the shared items, select jobs or folders, and continue through the same preview, permission checks, protection rules and apply as an uploaded bundle, without entering a passphrase.
- **FR-035**: The source MUST record each pull with the requesting controller, destination folder, items, time and the target user reported by that controller.

#### Promote to…

- **FR-036**: Users with Item/ExtendedRead on an item inside a share MUST be offered **Promote to…** for that share's destination. It MUST open the target's preview for that item, which the target obtains over the link. No configuration or secret MUST pass through the browser hand-off.
- **FR-037**: The hand-off MUST work when the controllers are on unrelated domains and when the user must first sign in on the target.
- **FR-038**: Every operation that changes items, applies an import, or raises, refreshes or approves a request MUST require either the target's own request-forgery protection or an API token. No promotion route may be exempted from that protection. Anonymous users MUST NOT perform these operations.

#### Protected folders and promotion requests

- **FR-039**: Users with Item/Configure on a folder MUST be able to mark it protected or remove protection, and each change MUST be recorded with the user and time. Protection MUST cover everything inside the folder.
- **FR-040**: If any item in an import would land in a protected folder, the whole import MUST become a promotion request, whichever route was used and whoever made it, administrators included.
- **FR-041**: Raising a request MUST require Item/ExtendedRead on the destination folder and on every existing item to be updated. Raising one MUST NOT require Item/Create or Item/Configure.
- **FR-042**: An approver MUST hold Item/Configure on every protected folder affected and every permission in FR-011 for the changes, and MUST NOT be the requester. There MUST be no administrator exception.
- **FR-043**: An approval MUST apply only to the exact content the approver was shown, including secret values, whose change MUST be indicated without revealing them.
- **FR-044**: When applying an approved request from a linked source, the system MUST fetch the items again. If the content matches what was approved, it MUST apply it. If anything differs, it MUST apply nothing, clear the approval, update the preview, reopen the request and tell the requester and approver on the request page.
- **FR-045**: The requester MUST be able to refresh an open request from its linked source or cancel it. A refresh MUST keep the same item selection and replace the preview for all viewers.
- **FR-046**: Requests MUST expire when not approved within the configured period, counted from creation. Refreshing or reopening MUST NOT extend it.
- **FR-047**: Requests MUST be visible only to users with Item/ExtendedRead on the destination folder. Details of an item MUST be hidden from users who could not read that item's configuration.
- **FR-048**: Users MUST be able to list and approve requests from the command line and HTTP API under the same rules. An approval MUST identify the preview version it applies to.

#### History, administration and measurement

- **FR-049**: Each created or updated item MUST get a history entry with importer, time, source or uploaded file, and any requester and approver, visible with Item/Read. The changes and the manifest details for that item MUST require Item/ExtendedRead and MUST mask secrets.
- **FR-050**: Exports, shares, link changes, protection changes and refused pulls MUST be recorded in the controller's logs with the responsible user or controller. No log, error or history entry may contain a secret or passphrase.
- **FR-051**: Administrators MUST be able to set maximum bundle size (default 200 MB), retention of unapplied imports (default 24 hours), request expiry (default 7 days) and allowed connection addresses (default none).
- **FR-052**: Plugins MUST be able to observe completed imports to record them elsewhere, without receiving secret values.
- **FR-053**: The system MUST count exports, imports (created and updated), pulls, and requests opened, approved and expired, and MUST measure the median time from preview to apply.
- **FR-054**: Promotion actions MUST appear only to users who can use them, and the server MUST enforce every permission regardless of what is displayed.
- **FR-055**: User documentation MUST cover promoting jobs between controllers, the bundle format, and migrating from the Job Import plugin.

#### Permission summary

| Action | Required |
|---|---|
| Export configuration | Item/ExtendedRead on each item |
| Export secrets | Also Item/Configure on each item; credential management for folder credentials |
| Import: create an item | Item/Create where the item lands |
| Import: update an item or folder | Item/Configure on that item or folder |
| Import at the top level | Overall/Administer |
| Raise a request into a protected folder | Item/ExtendedRead on the folder and affected items |
| Approve a request | Item/Configure on the protected folder, plus the import permissions above; not the requester |
| Manage sources or protection | Item/Configure on the folder |
| Accept or remove a target controller | Overall/Administer on the source |
| Share a source folder | Item/Configure on the folder and its contents |
| View history / view its changes | Item/Read / Item/ExtendedRead |

### Key Entities

- **Bundle**: A portable file of items with a manifest and, optionally, protected secrets. Belongs to one export.
- **Preview**: The exact set of changes an import would make at a given moment, with warnings. Tied to one user and one version of the content.
- **Source link**: A source controller known to a target folder: name, address and confirmed identity.
- **Trusted controller**: A target accepted by a source administrator: name, address, identity, who accepted it and when.
- **Share**: Connects one source folder to one destination folder on a trusted controller, with who created it and when.
- **Promotion request**: A proposed import into a protected folder: destination, source, items, requester, approver, preview version, state and dates. States: open, approved, applying, applied, failed, expired, cancelled; an approved request returns to open when its content has changed.
- **Promotion history entry**: The record of one import's effect on one item.
- **Folder promotion settings**: A folder's sources, shares and protected status. Local to its controller and never carried in a bundle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The median time to move one job between linked controllers, from choosing to promote to having it applied, is under 2 minutes.
- **SC-002**: 100% of secrets included in a bundle or pull work on the target without being re-entered.
- **SC-003**: Support tickets about secrets lost after copying fall by 80% within two quarters of the LTS release.
- **SC-004**: 100% of updated jobs keep their build history, next build number and workspace.
- **SC-005**: A folder of 312 jobs in nested folders can be exported and imported in one operation while the controller stays usable for others.
- **SC-006**: After any failed or interrupted import, 100% of affected items match their pre-import state.
- **SC-007**: In permission testing across all personas and routes, no user creates, changes or reads through promotion anything they could not by hand, except shared source content that its owner has chosen to make available.
- **SC-008**: 100% of changes that reach a protected folder through promotion match content approved by someone other than the requester.
- **SC-009**: After the one-time acceptance of a controller, additional teams start promoting with zero administrator actions.
- **SC-010**: 100% of applied imports can be traced to a named user from the item's history.

## Assumptions

### Decisions that change the PRD

These were made without the product team available and should be confirmed by the product manager and engineering lead.

| PRD | Decision | Reason |
|---|---|---|
| FR-2, FR-3, §8, story 4: anyone with Item/ExtendedRead exports secrets | Secrets need Item/Configure (FR-004). A developer without it exports the job without secrets, or uses a share set up by the folder owner. | Those users do not see secrets today: Jenkins redacts them and refuses to copy a job containing them. A passphrase chosen by the exporter would reveal every stored password, across several teams' folders. |
| FR-7, §8: Item/Create is enough to update | Updating needs Item/Configure on each existing item (FR-011). | Goal G4: the same change by hand requires it. |
| FR-9: follow all redirects; show first 2 KB of the response | Only same-host redirects are followed, and content is never shown (FR-026 to FR-028). | A folder owner could otherwise use the controller to read internal pages. Classified causes still distinguish a sign-in page, a wrong path and a typo. |
| FR-12, §6.2: any trusted controller gets any item, read as the system | Source folder owners share specific folders with specific destinations (FR-030, FR-031). | Otherwise anyone able to import on a linked target could take any team's jobs and secrets. Sharing is done by folder owners, so G7 still holds; it adds one set-up step per team. |
| FR-13: browser form POST exempt from request-forgery protection | The browser carries only a reference and the target pulls the item over the link (FR-036 to FR-038). | An exemption would let any web page trigger imports as a signed-in user, against G6. Jenkins' default cookie setting also stops the session being sent with such a POST between unrelated domains, so the user would arrive signed out. |
| FR-16: approval covers the item list, latest content lands | Approval covers the reviewed content; changed content needs a new review (FR-043, FR-044). | Goal G5: otherwise unreviewed changes land. Stale versions still never land. |
| §9: passphrase in the address | Refused (FR-007). | Addresses are kept in browser history and in proxy and access logs. |
| §8: history visible with Item/Read | Changes and manifest details need Item/ExtendedRead (FR-049). | Configuration is not visible to Item/Read users today. |
| §6.2: signature over time and item list | Requests cover more fields and are single-use; responses are verified too (FR-032, FR-033). | Prevents replay, reuse against another source, and forged responses. |

### Answers to the PRD's open questions

- **Build number on create**: not carried; new items start their own numbering.
- **Older plugin on the target**: a warning, not a block. Items that then fail to load roll back the whole import.
- **Naming**: "Promote" is used until the user test on 15 January; a rename affects labels only.
- **Large exports**: must work within the size limit without holding the whole bundle in memory; the method is left to planning.

### Other assumptions

- Developers normally have no Item/Create in protected folders, yet the PRD expects them to raise requests there, so raising a request needs only read access to configuration.
- Protection covers imports and promotions only. Someone with Item/Configure can still edit a job by hand or remove protection, as with any folder setting; removal is recorded.
- Permission to use a share comes from the target: anyone who can import into the destination folder can use it. The sharing form says so.
- Uploaded manifests are information supplied by whoever made the bundle. They are shown as claims, not verified facts, unless the bundle came over a link.
- Item count defaults to a maximum of 5,000 per bundle and expanded size to ten times the maximum bundle size.
- An omitted passphrase is allowed only when the bundle contains no secrets; such bundles have no tamper protection, and the preview says so.
- Notifications about requests by email or chat are out of scope; status appears on the folder and request pages.
- Out of scope: copying build records, artifacts or workspaces; converting to Job DSL or JCasC; moving agents, clouds, global settings or global credentials; installing plugins; two-way synchronisation.

### Dependencies

- Folders, folder credentials and the instance identity key are supplied by plugins (`cloudbees-folder`, `credentials`, `instance-identity`), which this repository uses only in tests. Planning must decide how folder settings are stored and what is offered when these plugins are absent. Without instance identity, linking is unavailable but bundle files still work.
- Both linked controllers must run a version with this feature, and the target must be able to reach the source over HTTP or HTTPS. HTTPS is recommended, and the form warns when it is not used because configurations other than secrets are then readable in transit.
- The two controllers' clocks must agree to within 5 minutes.
- The project constitution is an unfilled template, so it imposed no constraints on this specification.
- Target dates: code freeze 2 March 2027, first weekly 9 March 2027, June 2027 LTS line.
