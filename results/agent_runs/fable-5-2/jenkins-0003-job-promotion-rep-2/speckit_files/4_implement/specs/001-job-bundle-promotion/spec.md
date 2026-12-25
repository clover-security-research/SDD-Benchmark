# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Job Bundles & Controller-to-Controller Promotion (v1.4, approved for build). Let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from its dev controller to production in one step without a Jenkins administrator copying `config.xml` files by hand."

## Overview

Teams that run several controllers (dev, staging, production) copy jobs between them by hand. Secrets stored in job configuration are lost on every copy, existing jobs must be deleted and re-created (losing build history), and most moves end up as a ticket to the central CI team.

This feature introduces:

- **Bundles**: a single file holding one or more jobs and folders, optionally with their stored secrets in a portable, passphrase-protected form.
- **Import with preview**: every import shows exactly what will be created or changed before anything is written, and updates existing jobs in place.
- **Linked controllers**: after a one-time link, a team can pull jobs from a source controller into its folder without anyone holding accounts on both controllers.
- **Protected folders**: imports into a protected folder become promotion requests that a second person must approve.
- **Promotion history**: every import is recorded against the items it touched.

The guiding rule (PRD goal G4) is that promotion is a faster way to do what a user could already do by hand, never a new set of powers. Where the PRD's detailed design would have given a user more than they have today, this specification follows G4 and records the departure under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Move a job between controllers with a bundle and a preview (Priority: P1)

A team lead exports a job (or a whole folder) from one controller as a bundle, protected by a passphrase they choose. On another controller they import the bundle into their folder, enter the passphrase once, and see a preview with one row per item: create, update or unchanged, with a side-by-side configuration diff and warnings about anything the target is missing. They click **Apply**. New jobs are created; existing jobs are updated in place and keep their build history, next build number and workspace. Secrets arrive working, without anyone re-typing them.

**Why this priority**: This is the foundation every other story builds on and already replaces the `get-job | create-job` scripts and the lost-secret tickets on its own. It serves backup, sandbox experiments and team migrations without any controller link.

**Independent Test**: Export a job with a stored secret from controller A, import it into a folder on controller B where a job of the same name already has builds, and confirm the preview shows an update, the build history is intact after Apply, and a build that uses the secret succeeds.

**Acceptance Scenarios**:

1. **Given** a user who may configure a job that stores a secret, **When** they export it with a passphrase and import it on another controller with the same passphrase, **Then** the job on the target uses the secret successfully and nobody re-entered it.
2. **Given** a job at the same path already exists on the target with builds up to #412, **When** the import is applied, **Then** the job's configuration is replaced, builds #1–#412 remain, and the next build is #413.
3. **Given** a bundle has been uploaded, **When** the preview is shown, **Then** nothing on the target has changed, each item is marked create, update or unchanged, secret values appear only as `••••`, and missing plugins, missing credential IDs and label expressions that match no node are listed.
4. **Given** a bundle of 10 items where the 7th cannot be loaded on the target, **When** the import is applied, **Then** the apply fails, the 6 items already written are back in their pre-import state, and the user is told which item failed and why.
5. **Given** a user with permission to create items in a folder but not to configure an existing job there, **When** their bundle would update that job, **Then** the preview marks the row as not permitted and the import cannot be applied.
6. **Given** a user who can view a job's configuration but may not configure it, **When** they export it, **Then** they receive a bundle whose secret values are omitted, and on import the preview lists those secrets as needing to be supplied.
7. **Given** a wrong passphrase, **When** a bundle with secrets is imported, **Then** the import is refused with a clear message and nothing is staged for apply.
8. **Given** a folder of 312 jobs in nested folders, **When** an administrator exports it and imports it on a new controller, **Then** all items arrive with their relative paths preserved.

---

### User Story 2 - Promote from a linked source controller (Priority: P2)

An administrator on the dev controller accepts a link from the production controller once, naming which dev folders production may read. From then on, a team lead on production opens their folder, chooses **Promote from… → dev-ci**, browses the folders the link covers, picks a job, reviews the same preview as for an uploaded bundle, and clicks **Apply**. No passphrase is typed and the team lead needs no account on dev.

**Why this priority**: This is the headline "one step from dev to prod" outcome (G1, G7) and removes the admin ticket, but it depends on the bundle, preview and apply behaviour from Story 1.

**Independent Test**: Link two controllers, pull a job that exists on both through **Promote from…**, and confirm the preview and in-place update work end to end in under two minutes with no passphrase and no account on the source.

**Acceptance Scenarios**:

1. **Given** an accepted link scoped to `payments/` on dev, **When** a production team lead picks `payments/settlement-batch` under **Promote from… → dev-ci** and applies, **Then** the job is updated in place on production with its secrets working.
2. **Given** a folder owner adds a source by name and URL, **When** the form is saved, **Then** the source's identity fingerprint is shown for comparison with the one the source administrator sent, and the link stays inactive until the source administrator accepts it.
3. **Given** the URL entered does not lead to a controller identity page, **When** the form is saved or **Test connection** is pressed, **Then** the owner sees the outcome (for example "redirected to a sign-in page" or "not found", with the HTTP status) but none of the content the remote server returned.
4. **Given** an accepted link scoped to `payments/`, **When** the target requests an item outside `payments/`, **Then** the source refuses, returns no item data, and records the refused attempt.
5. **Given** a controller that has not been accepted, or a previously captured request sent again, **When** it reaches the source, **Then** it is refused with a response that does not reveal whether the requested items exist.
6. **Given** the bundle received from the source was altered in transit or did not come from the controller whose identity was recorded for the link, **When** the target receives it, **Then** the pull fails and no preview is offered.
7. **Given** a source administrator revokes a trusted controller, **When** that controller next attempts to browse or pull, **Then** it is refused.

---

### User Story 3 - Second-person approval for protected folders (Priority: P2)

A release manager marks `release/` as protected. From then on an import into `release/` or anything beneath it does not apply; it becomes a promotion request showing the source, the items and the preview. A different person who may configure the protected folder reviews the request and approves it, and exactly what they reviewed lands. If the source has changed since the preview was produced, the approver is shown the current version before they can approve.

**Why this priority**: This is the control that makes it safe to let teams promote into production folders on their own (G5). It builds on Stories 1 and 2.

**Independent Test**: Protect a folder, raise a request as one user, confirm the requester cannot approve it, approve as a second user, and confirm the applied configuration is identical to the preview the approver saw.

**Acceptance Scenarios**:

1. **Given** `release/` is protected, **When** a user imports or pulls into `release/` or any nested folder, **Then** nothing is applied and an open promotion request is created.
2. **Given** an import run on an unprotected parent folder that contains items landing inside a protected sub-folder, **When** it is submitted, **Then** the whole import becomes a promotion request.
3. **Given** an open request, **When** the requester tries to approve it by any route (UI, API, CLI), **Then** the approval is refused.
4. **Given** an open request from a linked source and the source job changed overnight, **When** the approver opens the request, **Then** they are told the source has changed and shown the refreshed preview, and their approval applies that refreshed content.
5. **Given** the source changes after the approver loaded the preview but before the approval is applied, **When** approval is submitted, **Then** nothing is applied, the request stays open with the new preview, and the approver is asked to review again.
6. **Given** an open request, **When** the requester presses **Refresh preview** after fixing the job on the source, **Then** the request shows the new preview without a new request being raised.
7. **Given** a request has not been approved within the expiry period (default 7 days), **When** the period passes, **Then** the request expires and can no longer be approved.
8. **Given** a scripted import with "apply immediately" into a protected folder, **When** it is submitted, **Then** the response states that a promotion request was created and nothing was applied.

---

### User Story 4 - Start a promotion from the source controller (Priority: P3)

A developer looking at a job on the dev controller chooses **Promote to… → prod-ci**. Their browser is taken to the production controller, where they are signed in with their normal session and see the job already selected for promotion from dev. They confirm, see the preview, and apply (or raise a request if the folder is protected).

**Why this priority**: A convenience entry point for people who start on the dev side. Everything it does is already possible from the target (Story 2).

**Independent Test**: From a job page on the source, choose **Promote to…**, arrive on the target with the item pre-selected, confirm, and see the standard preview.

**Acceptance Scenarios**:

1. **Given** a linked target, **When** a user chooses **Promote to… → prod-ci** on a job, **Then** their browser arrives on the target's promotion page for the linked folder with that job pre-selected.
2. **Given** the user has just arrived on the target, **When** they have not yet confirmed anything there, **Then** nothing has been pulled, staged, created or changed on the target.
3. **Given** a page on any other website sends a user's browser to the target's import or promotion addresses, **When** the user is signed in to the target, **Then** nothing is imported, staged or applied without a deliberate, forgery-protected confirmation by that user on the target itself.
4. **Given** the user has no account or insufficient permission on the target, **When** they arrive, **Then** they see the normal sign-in or access-denied behaviour and nothing else happens.

---

### User Story 5 - Scripted promotion from release tooling (Priority: P3)

A release tool, after a change ticket is approved, uploads a bundle or triggers a pull using a user's API token and asks for it to be applied in the same call. A command-line equivalent exists for export, import, inspecting a bundle, listing promotion requests and approving one.

**Why this priority**: Automation is important for mature teams, but it exposes the same behaviour as the UI and adds no new capability.

**Independent Test**: With an API token, call the import with "apply immediately" and confirm the result matches what the same user would get through the UI.

**Acceptance Scenarios**:

1. **Given** a valid API token for a user who holds the required permissions, **When** the tool imports a bundle with "apply immediately", **Then** the import is applied and the response lists each item and its outcome.
2. **Given** the same call without "apply immediately", **When** it completes, **Then** the response is the preview in a machine-readable form and nothing has changed.
3. **Given** a token whose user lacks a permission needed for one item, **When** the call is made, **Then** nothing is applied and the response identifies the item and the missing permission.
4. **Given** an operator with a bundle file and its passphrase, **When** they run the inspect command, **Then** they see the manifest and item list, with secret values masked unless they explicitly ask to reveal them.

---

### User Story 6 - See who promoted what (Priority: P3)

Anyone who can see a job opens its **Promotion history** and sees each import that created or updated it: who imported it, when, from which linked source or uploaded file, and who approved it if it went through a request. People allowed to view the job's configuration can also open the manifest and the diff for each entry.

**Why this priority**: Needed for audit and trust in the feature, but the other stories deliver value without it.

**Independent Test**: Apply two imports to a job (one direct, one approved request) and confirm both entries appear with the right people and sources.

**Acceptance Scenarios**:

1. **Given** a job updated by a direct import and later by an approved request, **When** its Promotion history is opened, **Then** two entries show importer, time and source, and the second also shows the approver.
2. **Given** a user who can see a job but may not view its configuration, **When** they open Promotion history, **Then** they see the summary entries but not the configuration diff.
3. **Given** any history entry, **When** its diff is viewed, **Then** secret values are masked.

---

### Edge Cases

- **Type clash**: the bundle has a job at a path where the target has a folder (or a different kind of job). The preview marks the row as a conflict and the import cannot be applied.
- **Unsafe bundle contents**: entries whose paths would land outside the destination folder, illegal item names, entries not listed in the manifest (or listed but absent), or links instead of regular files. The bundle is rejected as a whole before any preview.
- **Oversized bundles**: a bundle over the size limit, or a small file that expands to an enormous size or item count. It is rejected with a message naming the limit.
- **Folder settings carried in a bundle**: an exported folder's own promotion settings (its sources and protected flag) and any credentials stored on the folder. These are not carried in bundles, and the target folder's own are left untouched by an import.
- **Missing plugin**: an item whose kind is provided by a plugin missing on the target cannot be created; the preview shows this as a blocking problem. A plugin that is present but older than on the source is a warning only.
- **Concurrent change**: an item on the target is modified between preview and apply. Apply is refused and the user is asked to preview again.
- **Running builds**: an item being updated has a build in progress. The update follows the same behaviour as saving the job's configuration by hand.
- **Lost permission**: the user's permissions change between preview and apply. Permissions are evaluated again at apply.
- **Source unavailable**: the source cannot be reached at preview, refresh or approval. The action fails with a clear message; an open request stays open.
- **Link removed while a request is open**: the request can no longer be refreshed or approved and is marked failed with that reason.
- **Item removed at source**: an item in an open request no longer exists on the source. The approver is shown the problem and cannot approve until the requester raises a new request.
- **Abandoned preview**: a bundle is previewed and never applied. It is removed after the staging retention period (default 24 hours). A bundle backing an open request is kept until the request is closed.
- **Clock difference** between controllers greater than the allowed window. Pulls are refused with a message that points to the clock.
- **Same person, different route**: the requester tries to approve via API or CLI, or with a different token of the same account. Refused.

## Requirements *(mandatory)*

Each requirement notes the PRD requirement it comes from where there is one.

### Functional Requirements

#### Bundles and export

- **FR-001** (PRD FR-1): A bundle MUST be a single `.jbundle` file containing the configuration of each included item at its relative path, the configuration of each included folder together with its nested items, and a manifest listing: item paths and kinds, the source controller's address and identity fingerprint, the exporting user, the export time, and the plugins and versions the configurations rely on.
- **FR-002** (PRD FR-2): Users MUST be able to export any job or folder for which they may view the configuration (Item/ExtendedRead), from the item's side panel, a web API and a command-line command.
- **FR-003** (PRD FR-2): A folder export MUST include only the nested items whose configuration the exporting user may view; other items are silently left out and not named in the manifest.
- **FR-004** (PRD FR-3, G4): A bundle MUST carry an item's stored secret values only when the exporting user holds Item/Configure on that item. For every other item the secret values MUST be omitted, exactly as they are hidden when that user views the configuration today, and the manifest MUST record that they were omitted.
- **FR-005** (PRD FR-3): Secret values carried in an exported bundle MUST be protected by a passphrase supplied by the exporter using an authenticated, industry-standard passphrase-based scheme, so that they cannot be read or altered without the passphrase. The system MUST reject passphrases shorter than 12 characters.
- **FR-006** (PRD §9): A passphrase MUST never be accepted or emitted as part of a web address, and MUST never be written to logs, history, requests or staging data. Export with secrets MUST therefore be submitted with the passphrase in the request body; the command-line commands MUST be able to read it without it appearing in the command line.
- **FR-007** (PRD FR-4): Credentials referenced by ID MUST NOT be exported. Credentials stored on a folder itself MUST NOT be exported either.
- **FR-008**: A folder's own promotion settings (its source links and protected flag) MUST NOT be included in a bundle.
- **FR-009** (PRD FR-3): The bundle format, including how secrets are protected, MUST be publicly documented, and an inspect command MUST let an operator list a bundle's manifest and items, masking secret values unless the operator supplies the passphrase and explicitly asks to reveal them.

#### Import, preview and apply

- **FR-010** (PRD FR-5): Users MUST be able to import a bundle into a folder (or the top level) from the folder's page, a web API and a command-line command. Items are placed under that folder keeping their relative paths.
- **FR-011** (PRD §8, G4): Import MUST require the same permissions as making each change by hand, evaluated per item: Item/Create on the immediate parent folder for each item that would be created, and Item/Configure on each existing item (job or folder) that would be updated. If any item fails this check, the entire import MUST be blocked and the preview MUST say which rows are not permitted.
- **FR-012**: Items created or updated by import MUST pass the same validation and restrictions that apply when the same user creates or updates an item from raw configuration by hand (permitted item kinds, name rules, any configuration the platform would refuse).
- **FR-013**: Before a preview is produced, a bundle MUST be rejected in full if it exceeds the configured maximum size, expands beyond a configured limit on total unpacked size or item count, contains any entry whose path would resolve outside the destination, contains illegal item names, or disagrees with its own manifest.
- **FR-014** (PRD FR-6): Before anything changes, the user MUST be shown one row per item marked create, update, unchanged, conflict or not permitted, with a side-by-side configuration diff, and lists of missing plugins, older plugins, missing credential IDs, omitted secrets, and label expressions that match no node.
- **FR-015** (PRD FR-6): Secret values MUST never be displayed in a preview, diff, request or history entry; they are shown as `••••` with an indication of whether the value is new, changed or omitted.
- **FR-016**: A preview MUST show the existing configuration of a target item only to a user who may view that item's configuration, and MUST report a credential ID as missing or present only with respect to credentials that user is allowed to use in that folder.
- **FR-017**: Manifest details of an uploaded bundle (source address, exporting user, export time) MUST be presented as unverified claims; only bundles received over an accepted link are presented as coming from a verified source.
- **FR-018** (PRD FR-6): **Apply** MUST commit exactly the content that was previewed. It MUST be available only to the user who produced the preview, MUST re-check that user's permissions, and MUST be refused if any affected target item changed since the preview.
- **FR-019** (PRD FR-6, §9): The API MUST accept an option to preview and apply in one call. All checks in FR-011 to FR-018 apply unchanged.
- **FR-020** (PRD FR-7, G3): When an item already exists at the same path and is of the same kind, import MUST update it in place: its configuration is replaced and its build history, next build number and workspace are kept. Items on the target that are not in the bundle MUST be left alone.
- **FR-021** (PRD FR-7): When a folder already exists, import MUST update the folder's own configuration (views, properties, folder-level settings) as well as its items, except that the target folder's promotion settings and any credentials stored on the folder MUST be preserved as they were.
- **FR-022** (PRD open question 1): When an item is created by import, its build numbering MUST start as for any new item; the source's next build number is not carried.
- **FR-023** (PRD FR-8): Apply MUST be all-or-nothing. If any item fails, every item already written MUST be restored to its pre-import state, newly created items MUST be removed, and the user MUST be told which item failed and why.
- **FR-024** (PRD §7, §10): Uploaded and pulled bundles awaiting apply MUST be accessible only to the user who staged them (and, for requests, to those entitled to view the request), MUST hold secret values only in a protected form, and MUST be deleted after apply or after the staging retention period, whichever comes first. A bundle backing an open promotion request is retained until that request is closed.

#### Linked controllers and pulls

- **FR-025** (PRD FR-9): A user with Item/Configure on a folder MUST be able to add, edit, test and remove source controllers on that folder by name and address. The system contacts the address, reads the controller's identity and shows its fingerprint for comparison with the one supplied by the source's administrator. **Test connection** repeats the check at any time.
- **FR-026** (PRD FR-9): The identity check MUST follow redirects so that controllers behind gateways can be diagnosed, but MUST only ever contact web (`http`/`https`) addresses, MUST bound the number of redirects, response size and time, and MUST NOT show the user any content or headers returned by the remote server. When the result is not a controller identity, the user is shown the HTTP status and a plain classification of the outcome (for example: sign-in page, not found, not a Jenkins controller, unreachable).
- **FR-027**: Administrators MUST be able to restrict which addresses may be used as source controllers. With no restriction configured, any web address may be entered.
- **FR-028** (PRD FR-10): After adding a source, the folder owner MUST be shown the target controller's own identity fingerprint to pass to the source's administrator. Identity fingerprints used for linking MUST be of a strength that makes forging a matching identity infeasible.
- **FR-029** (PRD FR-10, G7): A user with Overall/Administer on the source MUST be able to accept a trusted controller by confirming its fingerprint, and in the same step MUST state which source folders that controller may read and which folder on the target may receive them. A link is active only for that scope. Accepting MUST be the only administrator step required.
- **FR-030**: Administrators MUST be able to view, change the scope of, and revoke trusted controllers, and folder owners MUST be able to remove sources; revocation takes effect for the next request.
- **FR-031** (PRD FR-11): On a folder with an active link, a user MUST be able to browse the source's items as a tree and pick jobs or folders. Only items inside the link's scope are listed.
- **FR-032** (PRD FR-11, FR-12): Pulls and tree listings MUST be made by the target controller under its own identity, so that no person needs an account on the source. The source MUST return items only when the request is proven to come from an accepted controller and every requested item lies inside the scope accepted for that controller and for the destination folder the request is made for. Otherwise it MUST return no item data.
- **FR-033** (PRD §6.2): Each controller-to-controller request MUST be bound to the specific source it is addressed to, the specific operation, the exact items and destination folder, and a short validity window (5 minutes), and MUST be usable only once. A request that is replayed, addressed to a different controller, older than the window, or dated in the future beyond the window MUST be refused.
- **FR-034**: Refusals from the controller-to-controller endpoints MUST NOT reveal whether an item exists or whether the caller is known, and repeated failed attempts MUST be limited.
- **FR-035**: The target MUST verify that a pulled bundle originates from the controller whose identity was recorded when the link was created and that it was not altered; otherwise the pull fails. Controller-to-controller requests MUST NOT be forwarded to any host other than the source's configured address.
- **FR-036** (PRD FR-11): Secrets in a pulled bundle MUST be readable only by the target controller that requested it, so that no passphrase is needed for pulls.
- **FR-037** (PRD FR-12, G6): The target MUST tell the source which user is acting, and the source MUST record every pull and tree request (controller, acting user as stated by the target, items, time, outcome) where its administrators can review it.
- **FR-038** (PRD FR-12, §8): A pulled bundle MUST go through the same preview, permission checks and apply as an uploaded bundle (FR-011 to FR-024). Promoting from a source additionally requires that the folder has an active link to that source.
- **FR-039** (PRD FR-13): On a source controller, a user who may view an item's configuration MUST be offered **Promote to… → <target>** for each accepted controller whose scope covers that item. Choosing it takes the user's browser to the target's promotion page for the linked folder with the item pre-selected.
- **FR-040** (PRD FR-13): Arriving on the target through **Promote to…** MUST NOT by itself pull, stage, create or change anything. Every state-changing promotion action on the target, including import, pull, apply, approve and refresh, MUST keep the platform's standard protection against cross-site request forgery; no exemption is made for this feature.

#### Protected folders and promotion requests

- **FR-041** (PRD FR-14): A user with Item/Configure on a folder MUST be able to mark it protected or remove that mark. Changing the mark is recorded in the folder's history.
- **FR-042** (PRD FR-14): If any item in an import or pull would be created or updated in a protected folder or anywhere beneath one, regardless of which folder the import was started on, the entire import MUST NOT apply and MUST instead create a single promotion request holding the requester, the source, the item list and the preview.
- **FR-043**: Raising a promotion request MUST require the same permissions as a direct import (FR-011).
- **FR-044** (PRD FR-15, G5): A request MUST be approvable only by a user who holds Item/Configure on every protected folder the request affects, holds the permissions in FR-011 for every item in it, and is a different person from the requester. This MUST hold across UI, API and CLI.
- **FR-045** (PRD FR-15, FR-16, G5): An approval MUST apply exactly the content the approver was shown. The approval is tied to that specific content; if what would be applied differs in any way from what the approver reviewed, nothing is applied.
- **FR-046** (PRD FR-16): So that stale versions do not land, when a request from a linked source is opened for review the system MUST check the source for a newer version and, if there is one, show the approver the refreshed preview and say that it changed. At approval the system MUST check once more; if the source changed again, the request returns to open with the new preview and the approver is asked to review again.
- **FR-047** (PRD FR-17): The requester MUST be able to refresh the preview of an open request from its linked source without raising a new request. A refresh is recorded on the request with its time. Only the requester may refresh on demand.
- **FR-048** (PRD FR-16, §6.3): A request MUST move through the states open, approved, applying, and then applied, failed or expired. Requests not approved within the expiry period (default 7 days) expire. Applied, failed and expired requests cannot be reopened.
- **FR-049**: Promotion requests and their previews MUST be visible only to the requester and to users who may view the configuration of the affected protected folder. A request's configuration diff is shown under the same rule as FR-016.
- **FR-050** (PRD §9): Users MUST be able to list the requests they may see and approve a request from the command line and the web API as well as the UI.

#### History, settings and observability

- **FR-051** (PRD FR-18, G6): Each item created or updated by an import MUST gain a Promotion history entry recording who imported, when, from which linked source or uploaded file, the manifest, the diff applied, and for requests who requested and who approved.
- **FR-052** (PRD §8): A user with Item/Read on an item MUST be able to see its Promotion history summary (who, when, source, approver). The manifest and configuration diff of an entry MUST be visible only to users who may view the item's configuration.
- **FR-053** (PRD §10): Administrators MUST be able to set, instance-wide: maximum bundle size (default 200 MB), limits on unpacked size and item count, staging retention (default 24 hours), request expiry (default 7 days), and permitted source addresses (FR-027).
- **FR-054** (PRD §10): The feature ships without a feature flag. Promotion actions MUST appear to a user only where that user holds the permission the action needs. A controller with no accepted trusted controllers MUST refuse every controller-to-controller request.
- **FR-055** (PRD §11): The system MUST count bundles exported, bundles imported (split by created and updated items), pulls, requests opened, approved and expired, and the time from preview to apply.
- **FR-056** (PRD §11): Diagnostic logging MUST be available for link verification and import steps, and MUST never contain secret values, passphrases or material that would let a request be replayed.
- **FR-057** (PRD §11): Other components MUST be able to be notified of each completed import, request, approval and pull so that audit tooling can record them.
- **FR-058** (PRD §10): User documentation MUST be provided for promoting jobs between controllers, the bundle format, and migrating from the Job Import plugin.

### Key Entities

- **Bundle**: A portable file holding the configuration of one or more jobs and folders, a manifest, and optionally protected secret values. Either passphrase-protected (exported by a person) or readable only by one target controller (pulled over a link).
- **Manifest**: The bundle's table of contents: item paths and kinds, where and when it was exported and by whom, which plugins the items rely on, and which items had secrets omitted.
- **Source link**: A folder's record of a source controller it may promote from: a name, the source's address and the source's identity as verified when the link was created.
- **Trusted controller**: The source side of a link: the accepted controller's identity, who accepted it and when, and its scope (which source folders it may read and which destination folder may receive them).
- **Folder promotion settings**: A folder's source links and its protected flag. Belong to the folder on that controller; never travel in bundles.
- **Staged import**: A bundle that has been uploaded or pulled and previewed but not yet applied, owned by the user who staged it, with a limited lifetime.
- **Preview**: The per-item result of comparing a staged import to the target: action, diff and warnings.
- **Promotion request**: A staged import into a protected folder awaiting a second person: destination folder, source (link name or identifier of the uploaded file), item list, requester, approver, state, timestamps, and the exact content last previewed.
- **Promotion history entry**: The lasting record on an item of one import that created or updated it.
- **Pull record**: The source's record of each controller-to-controller request and its outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can promote a job from a linked controller, from opening the folder to the job being updated on the target, in under 2 minutes (median).
- **SC-002**: 100% of secrets carried in a bundle work on the target after import without being re-entered.
- **SC-003**: Tickets tagged `secrets/lost-after-copy` fall by 80% within two quarters of the LTS release.
- **SC-004**: After an update by import, 100% of the target job's previous builds remain and the next build number continues from where it was.
- **SC-005**: After the one-time link acceptance, a team completes promotions with zero administrator actions.
- **SC-006**: In testing, no user obtains through export, preview, pull, request or history any secret value or configuration they could not already obtain by hand with the same permissions.
- **SC-007**: In testing, no import, pull or approval creates or changes an item that the acting user could not have created or changed by hand.
- **SC-008**: 100% of changes that land in a protected folder through this feature were approved by a person other than the requester, and the applied content is identical to what that person reviewed.
- **SC-009**: 100% of items created or updated by import show a history entry naming the signed-in user or token owner who performed it.
- **SC-010**: A folder of at least 500 jobs in nested folders can be exported and imported in one operation without failure and without making the controller unresponsive to other users.
- **SC-011**: A failed apply leaves 100% of affected items in their pre-import state.
- **SC-012**: In testing, no promotion action on a controller can be triggered by a page on another site without the signed-in user's deliberate confirmation on that controller.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to confirm these, so each was decided here in favour of the PRD's own goals (chiefly G4, G5 and G6) where its detailed design conflicted with them. They should be reviewed with the product manager and engineering lead before planning.

1. **Secrets are exported only by users who may configure the item (FR-004).** PRD FR-2/FR-3 give every Item/ExtendedRead holder a bundle containing the item's secrets under a passphrase of their own choosing. Today those users see configuration with secrets hidden, and the PRD notes developers hold ExtendedRead across several teams' folders, so this would hand them every stored secret in those folders. Users with ExtendedRead only still get a bundle, with secrets omitted. Consequence for PRD story 4: a developer copying a production job into a sandbox gets it without secrets unless they may configure that job.
2. **Updating an existing item needs Item/Configure on it, not only Item/Create on the folder (FR-011).** PRD §8 lets Item/Create on the destination folder overwrite any existing job or folder configuration beneath it, which is more than that permission allows by hand.
3. **Links are scoped (FR-029, FR-032).** PRD FR-12 has the source return any requested item to any accepted controller, acting as the system. Any folder owner on the target could then pull any job on the source, with secrets, into a folder they control. The administrator still performs a single acceptance step (G7), which now includes naming the source folders and the destination folder.
4. **Controller-to-controller requests are single-use and bound to their destination and operation (FR-033), and pulled bundles are verified as coming from the linked source (FR-035).** The PRD signs only the timestamp and item list, which would let a captured request be replayed within five minutes or presented to another controller, and does not let the target detect a substituted bundle.
5. **No exemption from cross-site request forgery protection (FR-039, FR-040).** PRD FR-13 posts a bundle from the source's page to the target and exempts the import address from forgery protection. Any website could then make a signed-in user's browser submit a bundle of its choosing to a production controller. **Promote to…** instead navigates the browser to the target with the item pre-selected, and the target pulls over the link after the user confirms there. This costs one extra click and means **Promote to…** needs an accepted link, not just a reachable target.
6. **An approval applies what was reviewed (FR-045, FR-046).** PRD FR-16 re-pulls after approval and applies whatever the source then holds, as long as the item names are unchanged, so content nobody reviewed could land in a protected folder. Freshness is kept by refreshing at review time and re-checking at approval.
7. **The link check never shows remote content (FR-026).** PRD FR-9 shows the first 2 KB of whatever the fetched address returns, after following redirects. That would let any folder owner read pages from the controller's internal network. The owner sees the status and a classification instead. An optional administrator restriction on source addresses is added (FR-027).
8. **Passphrases are not accepted in web addresses (FR-006).** PRD §9 allows `?passphrase=…`, which would leave passphrases in access logs, proxies and browser history.
9. **Folder promotion settings and folder-stored credentials do not travel and are not overwritten (FR-007, FR-008, FR-021).** PRD FR-7 replaces a folder's whole configuration, which would let a bundle remove a folder's protected flag, replace its source links, or overwrite its credentials.
10. **Protection applies wherever items land (FR-042).** The PRD wording covers this ("or anything inside it"); it is made explicit that starting the import on an unprotected parent does not avoid the request.
11. **History diffs need permission to view configuration (FR-052).** PRD §8 shows the full history, including the diff, to anyone with Item/Read, which would expose configuration those users cannot otherwise see.
12. **Raising a request needs the same permissions as a direct import (FR-043).** The PRD persona table suggests developers with read-only access raise requests, while PRD §8 requires Item/Create. §8 is followed. Teams that want developers to raise requests grant them Item/Create on the protected folder; protection ensures nothing lands without approval.

### Resolved open questions (PRD §12)

- **Next build number on create**: not carried (FR-022), following the PRD's stated leaning.
- **Older plugin on the target**: shown as a warning and does not block apply. A plugin that is missing altogether, such that an item cannot be loaded, blocks apply.
- **Naming**: "Promote", "Promote from…" and "Promote to…" are used. If the January user test favours other wording, only labels change.
- **Large exports**: exports of several hundred items must complete without exhausting the controller (SC-010); how is left to planning.

### Other assumptions

- Folders are available on the controllers concerned. The PRD treats folders, folder properties and folder-level settings as given; if folder support is supplied by a plugin rather than the core product, how this feature attaches to it is a planning decision.
- A source administrator accepting a link is given the target's address as well as its fingerprint, so that the source can obtain the target's identity and offer it under **Promote to…**.
- Every controller already has a unique identity that other controllers can read; this feature reuses it and does not introduce a new one.
- The specific cipher and key-derivation parameters named in PRD FR-3 are carried into planning as the intended scheme; this specification only requires that the scheme be authenticated, standard and documented (FR-005, FR-009).
- Protecting a folder governs imports and pulls only. Users who may configure items in the folder can still edit them directly, as today.
- Import of the top level follows the same per-item rules as any folder (FR-011); in practice this means administrators.
- Outbound requests to source controllers use the controller's existing outbound network settings, including any corporate proxy.
- Controllers' clocks are synchronised to within the 5-minute validity window.
- The metrics in FR-055 are available to administrators on each controller; collecting them across an organisation is outside this feature.
- Out of scope, as in the PRD: copying build records, artifacts or workspaces; converting jobs to other configuration formats; moving agents, clouds, global configuration or global and system credentials; installing plugins; two-way synchronisation.
