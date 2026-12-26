# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Job Bundles & Controller-to-Controller Promotion (v1.4, approved for build). Let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from its dev controller to production in one step without a Jenkins administrator copying `config.xml` files by hand."

## Overview

Teams that run several controllers (dev, staging, production) copy jobs between them by hand today. Secrets stored in the job are lost on every copy, existing jobs must be deleted and re-created (losing build history), and most moves end up as a ticket to a Jenkins administrator.

This feature introduces:

- **Bundles**: a single portable file holding one or more jobs/folders and, where the exporter is entitled to them, their stored secrets protected by a passphrase.
- **Import with preview**: every import shows exactly what will be created or updated before anything changes, updates existing items in place (history kept) and is all-or-nothing.
- **Linked controllers**: a one-time, administrator-accepted link that lets a team folder on one controller pull items from a defined part of another controller, with secrets, without anyone holding accounts on both.
- **Protected folders**: imports into a protected folder land only after a second person has reviewed and approved exactly what will land.
- **Promotion history**: every import is attributed to a known user and recorded on the item.

Goals carried over from the PRD: G1 one step from dev to prod; G2 secrets travel with the job; G3 updates, not re-creates; G4 imports follow the same permissions as doing it by hand; G5 protected folders get a second pair of eyes; G6 every import is a deliberate act by a known user; G7 administrators link controllers once.

Where the PRD's stated mechanism would contradict one of these goals or expose data to people who cannot see it today, this specification keeps the goal and changes the mechanism. Each such decision is listed under [Assumptions](#assumptions) → "Decisions that differ from the PRD".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Move a job or folder as a bundle, with a preview (Priority: P1)

A developer or administrator exports a job or a whole folder from one controller as a single bundle file, takes it to another controller, and imports it into a folder. Before anything changes they see one row per item (create / update / unchanged), a side-by-side configuration diff with secret values masked, and warnings about things that will not work on the target (missing plugins, missing credential IDs, labels that match no node). They press **Apply** and the items are created or updated in place. If the exporter was entitled to the stored secrets, the imported jobs build without anyone re-typing a secret.

**Why this priority**: This is the foundation every other story builds on (pulls, requests and scripted imports all go through the same preview and apply), and on its own it already replaces the `get-job | create-job` scripts, covers backup, and covers moving a team between controllers (Tessellate).

**Independent Test**: On two unlinked controllers, export a folder containing nested folders and jobs with stored secrets, import it into a folder on the second controller, and verify the preview, the applied result, kept build history on updated items, and working secrets.

**Acceptance Scenarios**:

1. **Given** a user who may view and configure a job that stores a secret, **When** they export it and enter a bundle passphrase, **Then** they receive a single bundle file containing the job's configuration and its secret protected by that passphrase, and nothing in the file reveals the secret without the passphrase.
2. **Given** a user who may view a job's configuration but may not configure it, **When** they export it, **Then** the bundle contains the configuration with stored secrets left out, and the export result tells them secrets were omitted and why.
3. **Given** a folder with 312 jobs in nested folders, some of which the exporting user may not view the configuration of, **When** they export the folder, **Then** the bundle contains only the items whose configuration they may view, and the export result names the visible items that were skipped.
4. **Given** a bundle and its passphrase, **When** a user with the required permissions imports it into a folder, **Then** nothing on the controller changes until they press **Apply**, and the preview lists every item as create, update or unchanged with a masked diff and warnings.
5. **Given** an item of the same path already exists on the target with build #412, **When** the import is applied, **Then** the item's configuration is replaced, and its build history, next build number and workspace are unchanged.
6. **Given** an import of 10 items where the 7th fails to load, **When** apply runs, **Then** the 6 items already written are restored to their pre-import state, no new items remain, and the user is told which item failed and why.
7. **Given** a wrong passphrase, **When** a user imports a bundle that contains secrets, **Then** the import is refused with a clear message and nothing is staged for apply.
8. **Given** a user with Item/Create on a folder but without Item/Configure on an existing job inside it, **When** they import a bundle that would update that job, **Then** the preview marks that row as not permitted and Apply is refused for the whole import.

---

### User Story 2 - Promote from a linked controller (Priority: P2)

A team lead links their folder on the production controller to the team's folder on the dev controller: they enter a name and the dev controller's address, compare the fingerprint shown with the one the dev administrator sent, and the dev administrator accepts the link once, choosing which part of the dev controller that folder may pull from. From then on, anyone who can import into the production folder chooses **Promote from… → dev-ci**, browses the items the link exposes, picks jobs or folders, sees the same preview as an uploaded bundle, and applies. No passphrase is typed and nobody needs an account on the dev controller.

**Why this priority**: This is the headline value (G1, G7; Corvane and Meridian), but it depends on Story 1's preview and apply.

**Independent Test**: Link a folder on controller B to a folder on controller A, accept the link on A, promote a job with a stored secret from A into B, and verify the preview, the applied job, the working secret, and that items outside the accepted scope on A cannot be listed or pulled from B.

**Acceptance Scenarios**:

1. **Given** a folder owner on the target, **When** they add a source by name and address, **Then** the controller reads the source's identity, shows its fingerprint for comparison, and the link is saved only after the owner confirms the fingerprint.
2. **Given** an address that does not answer as a controller identity page, **When** the owner adds or tests it, **Then** the form shows a short diagnosis (for example "sign-in page", "not found", "redirected to another host", "not a Jenkins controller", "unreachable") and never shows content returned by the remote server.
3. **Given** a saved but not yet accepted link, **When** a user tries to promote from it, **Then** they are told the link is awaiting acceptance by the source administrator and shown the target's fingerprint and folder to send them.
4. **Given** the source administrator accepts a link for target folder `payments/` with source scope `payments/`, **When** a user in the target's `payments/` folder opens **Promote from… → dev-ci**, **Then** they can browse and pick only items under the source's `payments/`.
5. **Given** an accepted link for target folder `payments/`, **When** the owner of a different folder on the same target controller adds the same source, **Then** their link is not active and they can neither browse nor pull until the source administrator accepts a link for their folder.
6. **Given** an active link, **When** a user picks `payments/settlement-batch` and applies, **Then** the job is updated in place, keeps its history, its stored secrets work on the target, and nobody typed a passphrase or secret.
7. **Given** the source administrator removes a trusted controller entry, **When** anyone next tries to browse or pull over that link, **Then** the attempt is refused immediately.

---

### User Story 3 - Protected folders and second-person approval (Priority: P3)

A release manager marks the `release/` folder as protected. From then on, any import or promotion into `release/` or anything inside it does not apply; it becomes a promotion request showing the source, the items and the preview. A different person who is allowed to configure the protected folder reviews the request and approves it; what lands is exactly what they reviewed. Requests nobody approves within 7 days expire.

**Why this priority**: A distinct control (G5; Ostrava) layered on Stories 1 and 2. Valuable to regulated teams but not needed for basic movement.

**Independent Test**: Mark a folder protected, import into it as user A, verify nothing changed and a request exists, verify A cannot approve it, approve as user B, and verify the applied content matches the content B was shown.

**Acceptance Scenarios**:

1. **Given** a protected folder, **When** a user imports or promotes into it or any folder inside it (through the UI, the API with the apply option, or the CLI), **Then** no item changes and a promotion request is created.
2. **Given** an open request, **When** the requester tries to approve it, **Then** approval is refused even if the requester holds Item/Configure on the protected folder.
3. **Given** an open request from a linked source whose items changed on the source after the request was raised, **When** an approver opens it to approve, **Then** they are shown the current source version and its diff, and must approve that version; the older preview cannot be approved.
4. **Given** an approver has approved a request, **When** it is applied, **Then** the content that lands is identical to the content shown at approval; if the source or the target items changed in the meantime, the request returns to open for a fresh review instead of landing.
5. **Given** an open request, **When** the requester presses **Refresh preview** after fixing the job on the source, **Then** the request shows the new version and no new request is needed.
6. **Given** a request that has been open for 7 days (or the configured expiry), **When** the expiry passes, **Then** the request can no longer be approved and its staged content, including any secrets, is deleted.
7. **Given** a bundle containing a folder whose own configuration has protection turned off, **When** it is imported over a protected folder, **Then** the folder stays protected.

---

### User Story 4 - Promote to… from the source controller (Priority: P4)

A developer looking at a job on the dev controller chooses **Promote to… → prod-ci**. Their browser goes to the production controller, where they are signed in with their normal session, and lands on the promote page with the source and the job already selected. They confirm, see the preview and apply (or raise a request if the folder is protected).

**Why this priority**: A convenience entry point to Story 2 for people who start from the job they have just finished changing (Meridian). No new capability.

**Independent Test**: With an active link, start **Promote to…** on the source job, verify the browser arrives on the target with the selection pre-filled, that nothing was pulled or staged before the user confirmed on the target, and that the result is identical to starting from the target.

**Acceptance Scenarios**:

1. **Given** a job inside the scope of an accepted link, **When** the user chooses **Promote to… → prod-ci**, **Then** their browser opens the target's promote page for the linked folder with that source and item pre-selected.
2. **Given** the user arrives on the target by that navigation, **When** the page loads, **Then** nothing has been pulled, staged or changed; the pull and preview happen only after the user confirms on the target.
3. **Given** a job outside every accepted link's scope, **When** the user opens its side panel, **Then** **Promote to…** offers no target for it.
4. **Given** a page on any other website that tries to submit an import or promotion to the target using a signed-in user's browser, **When** the request arrives, **Then** it is refused like any other cross-site request.

---

### User Story 5 - Scripted release (Priority: P5)

A release tool, after its change ticket is approved, calls the import or pull interface with a user's API token and asks for preview-and-apply in one call. It receives a machine-readable result listing what was created, updated, unchanged, or why it was refused.

**Why this priority**: Automation of Stories 1–3 (Corvane); lower reach than interactive use.

**Independent Test**: With an API token, call import with the apply option against an unprotected folder and a protected folder; verify the first applies and the second returns a request identifier without changing anything.

**Acceptance Scenarios**:

1. **Given** a valid API token whose user has the required permissions, **When** the tool imports a bundle with the apply option, **Then** the import is applied and the response lists each item and its outcome.
2. **Given** the destination is protected, **When** the tool imports with the apply option, **Then** nothing is applied and the response carries the new request's identifier and state.
3. **Given** the token's user lacks a permission needed for any item, **When** the tool imports with the apply option, **Then** nothing is applied and the response names the items and the missing permission.
4. **Given** command-line users, **When** they use the export, import, inspect, list-requests and approve-request commands, **Then** each behaves as its UI counterpart, with the same permission checks.

---

### User Story 6 - See who promoted what (Priority: P6)

Anyone who can see an item opens its **Promotion history** and sees each import that created or changed it: who imported, when, from which linked source or uploaded file, and, for requests, who approved. People entitled to view the item's configuration can also open the manifest and the masked diff.

**Why this priority**: Accountability (G6) and support diagnosis; depends on the other stories producing entries.

**Independent Test**: Apply one direct import and one approved request to the same item and verify two entries with the right people, sources and diffs, and that a user with only Item/Read sees the entries but not the diffs.

**Acceptance Scenarios**:

1. **Given** an item updated by a direct import, **When** a user with Item/Read opens its Promotion history, **Then** they see the importer, time and source.
2. **Given** an item updated through an approved request, **When** its history is viewed, **Then** the entry shows both requester and approver.
3. **Given** a user with Item/Read but not Item/ExtendedRead, **When** they open an entry, **Then** the configuration diff and manifest details are not shown.
4. **Given** any history entry, **When** it is viewed by anyone, **Then** secret values appear only as `••••`.

---

### Edge Cases

- **Type clash**: the bundle has a folder where the target has a job of the same path (or the reverse). The row is blocked and the import cannot be applied.
- **Unsafe bundle contents**: item paths that would escape the destination folder, absolute paths, invalid item names, duplicate paths, entries not listed in the manifest, or a bundle that expands beyond the size or item-count limits. The whole bundle is refused before anything is staged.
- **Target changed after preview**: an item in the preview was modified, created or deleted on the target between preview and Apply. Apply is refused and the user is asked to preview again.
- **Two imports touching the same item at once**: the second waits or is refused; items are never left half from one import and half from another.
- **Bundle without secrets** (exporter not entitled, or link accepted without secrets): on update, the target's existing stored secrets for those fields are kept; on create, the fields are empty; the preview says so per item.
- **Missing plugin or older plugin on target**: shown as a warning; if an item then fails to load during apply, the whole import is rolled back.
- **Source unreachable, link revoked, or source identity changed** when browsing, pulling, refreshing or approving: the action fails with a clear message, nothing changes, and a link whose source identity no longer matches the confirmed fingerprint stops working until its owner re-confirms it.
- **Linked folder renamed, moved or deleted on the target**: the link stops being active; a folder later created at the old path does not inherit it.
- **Item in the request no longer exists on the source** at approval: the request cannot be approved as is; the requester must refresh or raise a new one.
- **Requester loses access** before approval: the request cannot be approved.
- **Protection turned on while imports are previewed but not applied**: those imports become requests at Apply.
- **Repeated or delayed controller-to-controller messages**: a captured pull or browse message cannot be replayed, used for a different operation, used against a different controller, or used outside a few minutes of its creation.
- **Passphrase forgotten**: the bundle's configurations remain readable, the secrets do not; import without secrets is offered.
- **Export of a very large folder** (300+ items): completes within the configured size limit or fails cleanly with a message naming the limit; no partial bundle is delivered.

## Requirements *(mandatory)*

### Functional Requirements

#### Bundles and export

- **FR-001**: A bundle MUST be a single file (`.jbundle`) holding, for each exported item, its configuration at the item's relative path; for a folder, the folder's own configuration and every nested item included in the export; and a manifest listing item paths and types, the source controller's address and identity fingerprint, the exporting user, the export time, and the plugin versions the configurations refer to.
- **FR-002**: Users MUST be able to export any job or folder from its side panel, from the remote API and from the command line, provided they hold Item/ExtendedRead on it.
- **FR-003**: Exporting a folder MUST include only nested items on which the exporting user holds Item/ExtendedRead. Items the user can see but not export MUST be named in the export result; items the user cannot see MUST NOT be mentioned.
- **FR-004**: Stored secret values MUST be included in an exported bundle only for items on which the exporting user holds Item/Configure. For all other items the configuration MUST be exported with secrets left out, exactly as that user sees the configuration today, and the export result and manifest MUST record which items were exported without secrets.
- **FR-005**: Secrets included in a bundle MUST be protected by a passphrase supplied by the exporter, using the scheme the PRD names (AES-256-GCM with a PBKDF2-HMAC-SHA256 key, 600,000 iterations), such that they cannot be recovered without the passphrase. The controller MUST refuse passphrases shorter than 12 characters and MUST NOT store the passphrase.
- **FR-006**: The passphrase MUST never be carried in a web address or query string, and MUST never appear in logs, history, error messages or request records. Export that includes secrets MUST be a request that carries the passphrase in its body and is protected against cross-site submission.
- **FR-007**: Credentials referenced by ID MUST NOT be exported; only the reference travels.
- **FR-008**: Promotion settings of a folder (its linked sources and its protected flag) MUST NOT be written to bundles.
- **FR-009**: The bundle format, including how secrets are stored, MUST be documented, and a command-line inspect command MUST list a bundle's manifest and items with secret values masked.

#### Import, preview and apply

- **FR-010**: Users MUST be able to import a bundle into any folder from its side panel, the remote API and the command line; importing at the top level of the controller requires Overall/Administer. Items are placed under the folder the import is run on, keeping their relative paths.
- **FR-011**: An import MUST require, of the importing user, the same permissions as making each change by hand: Item/Create on the parent folder for each item that would be created, Item/Configure on each existing item that would be updated (including an existing folder whose own configuration would be updated), and whatever further permission a by-hand save of that configuration would require. If any row is not permitted, no row may be applied.
- **FR-012**: Imports MUST be carried out with the authority of the acting user (or, for requests, per FR-041), never with the controller's own unrestricted authority, so that every existing safeguard that applies when a user saves a configuration applies equally to imported configurations.
- **FR-013**: Before anything changes, the user MUST be shown a preview with one row per item marked create, update, unchanged or not permitted/blocked; a side-by-side configuration diff; missing plugins; plugin versions older than the bundle's; credential IDs that do not exist on the target; and label expressions that match no node.
- **FR-014**: Secret values MUST appear only as `••••` in every preview, diff, API response, history entry, request and log. A preview MAY state that a secret is added, changed or unchanged without revealing it.
- **FR-015**: The current configuration of an existing target item MUST be shown in a diff only to users who may view that item's configuration; other users see that the item will be updated and the incoming configuration only.
- **FR-016**: A preview MUST be usable only by the user who created it, for the folder it was created for, and only until the staging retention period ends. Apply MUST be a separate, deliberate action by that user, protected against cross-site submission.
- **FR-017**: The remote API MUST offer preview-and-apply in one call for scripts; this option MUST enforce every check of the interactive flow and MUST return a machine-readable per-item result.
- **FR-018**: When an item of the same path and type exists, apply MUST update it in place: configuration replaced, build history, next build number and workspace kept. For an existing folder, its own configuration is updated as well as its items, except that the target folder's promotion settings (FR-008) are always kept. Items on the target that are not in the bundle MUST be left alone.
- **FR-019**: Newly created items MUST start their own build numbering; the source's next build number is not carried.
- **FR-020**: Apply MUST be all-or-nothing: if any item fails, every item already written is restored to its pre-import state and every item already created is removed.
- **FR-021**: Apply MUST be refused, and a new preview required, if any target item in the preview changed since the preview was computed.
- **FR-022**: On import with the correct passphrase, secrets MUST be re-protected with the target controller's own key; staged bundles MUST never hold secrets in readable form at rest. A wrong passphrase MUST be refused with nothing staged; the user MAY choose to import without secrets.
- **FR-023**: Bundles MUST be treated as untrusted input. The controller MUST refuse, before staging, any bundle whose paths would place content outside the destination folder, whose item names are not valid, whose contents do not match its manifest, or whose compressed size, expanded size or item count exceeds the administrator-set limits.
- **FR-024**: For uploaded bundles, the source controller, exporter and export time in the manifest MUST be presented and recorded as *claimed by the bundle*, not as verified facts.
- **FR-025**: Staged content MUST be deleted after apply, on expiry of the staging retention period, or when its request ends, whichever applies.

#### Linked controllers

- **FR-026**: A user with Item/Configure on a folder MUST be able to add, edit, test and remove source controllers for that folder by name and address. The controller reads the source's identity, shows its fingerprint, and saves the link only after the user confirms the fingerprint. The confirmed identity is fixed to the link; if the source later presents a different identity the link MUST stop working until re-confirmed.
- **FR-027**: Outbound checks to a user-entered source address MUST be constrained so they cannot be used to reach or read other systems: only web addresses are accepted; addresses that resolve to the controller itself, to link-local or to cloud-metadata ranges are refused; redirects are followed only within the same host and only a small number of times; and administrators MAY restrict sources to a list of permitted hosts.
- **FR-028**: When a source check fails, the user MUST be shown only the outcome category and, where relevant, the status code and the host of a refused redirect. Content returned by the remote server MUST NOT be displayed, stored or logged.
- **FR-029**: After saving a link, the target MUST show the folder owner the target controller's fingerprint and the folder's path to send to the source administrator.
- **FR-030**: A user with Overall/Administer on the source MUST accept each link under **Manage Jenkins → Promotion → Trusted controllers** before it becomes active. An acceptance names: the target controller (by fingerprint), the target folder, the part of the source (one or more folders) that target folder may browse and pull, and whether stored secrets are included. The acceptance screen MUST state plainly that people who can import into that target folder will receive those items and, if chosen, their secrets.
- **FR-031**: The source MUST refuse any browse or pull that is not covered by an acceptance: wrong controller, wrong target folder, or any item outside the accepted scope. A refusal MUST NOT reveal whether an item exists.
- **FR-032**: Administrators MUST be able to see, edit and remove acceptances; removal takes effect immediately. Each acceptance records who accepted it and when.
- **FR-033**: Controller-to-controller messages MUST be verifiable as coming from the accepted target controller and MUST be bound to the specific source controller, the operation, the target folder, and the exact items or path requested. Each message MUST be usable once only and only within 5 minutes of its creation (in either direction of clock difference).
- **FR-034**: The controller-to-controller entry points on the source MUST disclose nothing to callers that are not accepted controllers, MUST respond identically to all failed verifications, and MUST be limited in rate and size so they cannot be used to exhaust the source.
- **FR-035**: The target MUST verify that a pulled bundle and a browsed item list come from the source identity confirmed for the link, and MUST refuse them otherwise.
- **FR-036**: Secrets in a pulled bundle MUST be readable only by the target controller that requested them; no passphrase is involved and no person sees them.
- **FR-037**: A user with the permissions of FR-011 on a folder that has an active link (or on a folder inside it) MUST be able to choose **Promote from… → source**, browse the items within the accepted scope, select jobs or folders, and continue to the same preview and apply as an uploaded bundle. Pulls do not depend on any person's account on the source.
- **FR-038**: On the source, **Promote to… → target** MUST be offered on items within an accepted scope to users with Item/ExtendedRead on the item. It MUST only navigate the user's browser to the target's promote page with the source and item pre-selected; it MUST NOT send item content or secrets through the browser, and the target MUST NOT pull, stage or change anything until the signed-in user confirms on the target.
- **FR-039**: No import, pull, apply, approve, refresh or settings action may be exempt from the controller's cross-site request protection.

#### Protected folders and promotion requests

- **FR-040**: A user with Item/Configure on a folder MUST be able to mark it protected or remove protection; each change MUST be recorded with user and time. While a folder is protected, every import or promotion into it or anything inside it, by any route, MUST create a promotion request instead of applying. Raising a request requires Item/Create on the destination folder.
- **FR-041**: A request MUST be approvable only by a user who is not the requester and who, at the moment of approval, holds Item/Configure on the protected folder and every permission FR-011 would require to apply the request themselves. The requester MUST still hold Item/Create on the destination at that moment.
- **FR-042**: Approval MUST apply exactly the content the approver was shown. For linked sources, the controller MUST fetch the current source version when the approver opens the request for approval and show that version and its diff against the current target; if what would be applied differs from what was approved for any reason, the request MUST return to open rather than apply.
- **FR-043**: The requester MUST be able to refresh an open request from its linked source any number of times; each refresh replaces the preview and is recorded. Requests from uploaded bundles keep their uploaded content for the life of the request.
- **FR-044**: A request MUST move through: open → approved → applying → applied or failed; and open → expired when not approved within the request expiry (default 7 days). Failed, expired and applied requests cannot be approved again.
- **FR-045**: Users with Item/Read on the protected folder MUST be able to list its requests; preview diffs follow FR-014 and FR-015.

#### History, settings and observability

- **FR-046**: Every item created or updated by an import MUST gain a Promotion history entry recording the acting user, time, the linked source or uploaded file (identified by its digest), the outcome and, for requests, the requester and approver. Entries are visible with Item/Read; the manifest and masked diff are visible only with Item/ExtendedRead. Entries cannot be edited or removed through item configuration.
- **FR-047**: Administrators MUST be able to set, instance-wide: maximum bundle size (default 200 MB, applied to both compressed and expanded size), staging retention (default 24 hours), request expiry (default 7 days), and optionally the permitted source hosts (FR-027).
- **FR-048**: Promotion actions MUST appear only to users who hold the permission the action requires.
- **FR-049**: The feature MUST expose counts of exports, imports (create/update), pulls and requests opened/approved/expired, diagnostic logging for link verification and import steps, and a notification point that audit extensions can use to record imports. None of these may contain secret values, passphrases or key material.
- **FR-050**: User documentation MUST cover promoting jobs between controllers (including what accepting a link grants), the bundle format, and migrating from the Job Import plugin.

### Permissions summary

| Action | Required |
|---|---|
| Export a job or folder | Item/ExtendedRead on each exported item |
| Include an item's stored secrets in an export | Item/Configure on that item |
| Import: create an item | Item/Create on its parent folder |
| Import: update an existing item or folder configuration | Item/Configure on that item or folder |
| Import at the top level of the controller | Overall/Administer |
| Add, edit, test or remove a source on a folder; mark protected | Item/Configure on the folder |
| Promote from a linked source | As for import, in a folder with an active link |
| Raise a promotion request | Item/Create on the destination folder |
| Approve a promotion request | Not the requester; Item/Configure on the protected folder and all import permissions for the request's changes |
| Accept, edit or remove a trusted controller; instance-wide settings | Overall/Administer |
| View Promotion history entries / their diffs | Item/Read / Item/ExtendedRead |

### Key Entities

- **Bundle**: a portable file of one or more item configurations plus a manifest; may contain passphrase-protected secrets (upload) or secrets readable only by the requesting controller (pull).
- **Manifest**: what the bundle contains and where it claims to come from: item paths and types, source address and fingerprint, exporter, time, plugin versions, items exported without secrets.
- **Source link** (target side, per folder): name, address, confirmed identity and fingerprint, state (awaiting acceptance / active / broken).
- **Trusted controller acceptance** (source side): target controller identity, target folder, accepted source scope, whether secrets are included, who accepted and when.
- **Import preview**: per-item action, masked diff, warnings and blocks; belongs to one user and one destination folder; short-lived.
- **Promotion request**: destination folder, source (link name or uploaded-file digest), item list, requester, approver, state, timestamps, the preview and the identity of the exact content approved.
- **Promotion history entry**: per item, who/when/from where/outcome/approver, manifest and masked diff.
- **Protected flag** (per folder) and **promotion settings** (instance-wide limits).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The median time for a team lead to move a job between linked controllers, from opening **Promote from…** to the job being applied, is under 2 minutes.
- **SC-002**: A job whose stored secrets were included in the bundle or pull runs its first build on the target without anyone re-entering a secret, in 100% of test promotions.
- **SC-003**: Support tickets tagged `secrets/lost-after-copy` fall by 80% within two quarters of the LTS release containing the feature.
- **SC-004**: In 100% of updates to existing items, build history, next build number and workspace are unchanged after import.
- **SC-005**: In 100% of failed applies, the target's items are identical to their state before the apply started.
- **SC-006**: No user obtains through export, preview, pull, request or history any configuration or secret they could not obtain by hand on the same controller, other than what a source administrator explicitly granted to a target folder when accepting a link; verified by a permission matrix test covering every persona and action.
- **SC-007**: 100% of changes landing in a protected folder through this feature carry an approver different from the requester, and the landed content is identical to the content shown to the approver.
- **SC-008**: After the one-time link acceptance, teams complete promotions with zero administrator involvement.
- **SC-009**: A folder of 312 jobs in nested folders can be exported and imported onto another controller in one operation each.
- **SC-010**: Every item created or changed by this feature shows who did it, from where and when in its Promotion history.

## Assumptions

### Decisions that differ from the PRD

Nobody was available to confirm these; each keeps a stated PRD goal where the PRD's mechanism would break it. They should be reviewed by the product manager and engineering lead before planning.

1. **Secrets on export need Item/Configure, not Item/ExtendedRead (PRD FR-2/FR-3).** People with Item/ExtendedRead can read a job's configuration today but see its secrets hidden. Decrypting secrets into a bundle under a passphrase the exporter chooses would hand every stored secret to that wider group (the PRD notes developers hold this on several teams' folders in production). Export stays available to them, without secrets (FR-004). Consequence: in PRD user story 4 a developer without Item/Configure gets the job without its secrets.
2. **Passphrase never in the address (PRD §9 `export?passphrase=…`).** Addresses are kept in server, proxy and browser logs. The passphrase travels only in the request body (FR-006).
3. **Import needs by-hand permissions per change, not only Item/Create on the folder (PRD §8).** Updating an existing job or a folder's own configuration requires Item/Configure when done by hand; G4 says promotion must not add powers (FR-011, FR-012).
4. **Folder promotion settings never travel in bundles (PRD FR-7 "folder-level settings").** Otherwise an import could switch off protection or add sources (FR-008, FR-018).
5. **No remote content is shown when a source check fails, and redirects are limited (PRD FR-9).** Showing the first 2 KB of whatever any address returns, following redirects anywhere, would let a folder owner use the controller to read internal systems. A diagnosis category replaces it (FR-027, FR-028).
6. **Link acceptance is scoped (PRD FR-10/FR-11/FR-12).** As written, accepting a target controller would let any folder owner on that controller browse and pull every item on the source, with secrets. Acceptance therefore names the target folder, the source scope and whether secrets are included (FR-030, FR-031). It is still a single administrator step per link (G7), but it is per folder link, not per controller.
7. **Controller-to-controller messages are bound to more than timestamp and item list (PRD FR-11, §6.2)** and bundles returned by the source are verified against the confirmed identity (FR-033–FR-035), so messages cannot be replayed, redirected to another operation or controller, or answered by an impostor.
8. **"Promote to…" navigates instead of posting a bundle, and the import entry point keeps cross-site protection (PRD FR-13).** Exempting import from cross-site protection would let any website submit an import in a signed-in user's name, and posting the bundle through the browser would route secrets through it. The user still lands on the target's page with the item pre-selected, with one confirming click (FR-038, FR-039). "Promote to…" therefore requires an accepted link.
9. **Approval covers exactly what lands (PRD FR-16).** Re-pulling after approval would land content the approver never saw, defeating G5. Freshness is kept by fetching the current source version when the approver reviews (FR-042).
10. **History diffs need Item/ExtendedRead (PRD §8 "Item/Read").** Item/Read does not allow viewing configuration today (FR-046).

### PRD open questions, resolved

- **Next build number on create**: not carried (FR-019), following the PRD's lean.
- **Older plugin on target**: warning, not a block; atomic apply covers items that then fail to load.
- **Naming**: "Promote" / "Promotion" is used throughout pending the naming test; a rename would be label-only.
- **Large exports**: a behaviour requirement only (SC-009, size limits); how the bundle is produced is left to planning.

### Other assumptions

- The feature is delivered in Jenkins core, and folders mean any container of items able to hold promotion settings on the controller.
- Protection governs imports and promotions through this feature only; people with Item/Configure can still edit items in a protected folder by hand, as today.
- Requests cannot be rejected or withdrawn in this version; an unwanted request is left to expire (the PRD lifecycle has no such state).
- The 12-character passphrase minimum is a default chosen here; the PRD sets none.
- A link on a folder serves that folder and the folders inside it; the destination of a pull is the folder the user starts from.
- Bundles without secrets update non-secret configuration and keep the target's existing secret values for the same fields.
- Controllers on both ends run a version containing this feature, and their clocks are kept within a few minutes of each other.
- Out of scope, as in the PRD: build records, artifacts and workspaces; conversion to Job DSL or configuration-as-code; agents, clouds, global configuration and credential stores; plugin installation; two-way sync.
- The project constitution is still the unfilled template, so no additional project principles constrained this specification.
