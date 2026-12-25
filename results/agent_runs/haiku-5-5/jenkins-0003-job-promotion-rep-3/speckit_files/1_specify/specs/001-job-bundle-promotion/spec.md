# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion` (no branch created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Job Bundles & Controller-to-Controller Promotion (PRD v1.4): let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from its dev controller to production in one step without a Jenkins administrator copying `config.xml` files by hand."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote a job from a linked dev controller to production (Priority: P1)

A release lead on the production controller opens a team folder (for example `payments/`), chooses to promote from the linked dev controller, and picks a job. Jenkins shows a preview of exactly what will change. After the lead confirms, the job is updated on production with its configuration and secrets, and it keeps its build history and next build number.

**Why this priority**: This is the core value of the feature. It removes the administrator ticket and the secret re-entry that cause most `config/migration` and `secrets/lost-after-copy` support load.

**Independent Test**: Link a source controller to a folder, promote one existing job that has a password parameter and a build history, and confirm the preview lists it as "update", the job builds on the target without re-entering any secret, and its build numbers continue from where they were.

**Acceptance Scenarios**:

1. **Given** a folder with a linked source controller and an existing job with build #412 on the target, **When** the release lead picks that job from the source and the preview shows one "update" row, **Then** after Apply the job's configuration matches the source, build #412 and earlier builds are still listed, and the next build number is unchanged.
2. **Given** a job whose configuration contains secret values, **When** it is promoted, **Then** the target job runs with the same secret values and nobody is asked to type a secret.
3. **Given** the preview is open, **When** the user has not pressed Apply, **Then** the target's configuration, history and secrets are unchanged.

---

### User Story 2 - Production folders need a second approver (Priority: P1)

A team lead marks `release/` as protected. A developer promotes a job into it. Instead of applying immediately, Jenkins records a promotion request with the source, the item list and the preview. Another team member who can configure the folder approves it, and only then does the change land.

**Why this priority**: Required for regulated design partners. It is the only control that stops a single person changing production folders.

**Independent Test**: Mark a folder protected, have user A request a promotion into it, and confirm that user A cannot approve their own request while user B can, after which the change lands.

**Acceptance Scenarios**:

1. **Given** a protected folder, **When** a developer applies a promotion into it, **Then** no item changes and an open promotion request appears with the preview.
2. **Given** an open request, **When** its requester tries to approve it, **Then** approval is refused.
3. **Given** an open request, **When** a different user who can configure the folder approves it, **Then** the request is applied and the approver is recorded in the item's promotion history.
4. **Given** an approved request whose source job has changed since approval, **When** the approved request is applied, **Then** the newer source content is not applied silently; the request returns to open with the new preview for a second approval.

---

### User Story 3 - Export a job as a bundle and import it into a sandbox (Priority: P2)

A user exports a job as a bundle file, protected by a passphrase they choose, and imports it into their team's `sandbox/` folder on another controller. Secrets are carried across, and the passphrase is entered once on import.

**Why this priority**: Gives users a manual path for trying changes and for backups. It is also the basis for the scripted path in User Story 5.

**Independent Test**: Export a job with a secret from controller A with a passphrase, import the file on controller B into `sandbox/` with the same passphrase, and confirm the job exists with working secrets.

**Acceptance Scenarios**:

1. **Given** a job with secrets and a user who can configure it, **When** the user exports it with a passphrase, **Then** the downloaded file is a bundle containing the job's configuration, a manifest, and secret values that cannot be read without the passphrase.
2. **Given** a bundle and the correct passphrase, **When** it is imported into a folder, **Then** the preview lists each item with create, update or unchanged, and secret values are shown masked.
3. **Given** a wrong passphrase, **When** the import is attempted, **Then** nothing is previewed or applied and the user is told the passphrase is wrong.

---

### User Story 4 - Developer pushes a job from the dev side (Priority: P2)

A developer on the dev controller opens a job and chooses "Promote to…" a linked production controller. The browser opens the production controller's preview page, signed in there, with the bundle loaded. The developer does not need to type a passphrase and does not need to copy anything.

**Why this priority**: Meridian Rail's requirement that developers can start promotions without holding production accounts used for export. It is useful but not required for the first release, because User Story 1 already covers the core flow.

**Independent Test**: From a job on controller A, choose "Promote to…" controller B; confirm the browser lands on B's preview page with the job listed as an item, and that nothing has changed on B until Apply is pressed by a signed-in user.

**Acceptance Scenarios**:

1. **Given** a linked target controller, **When** the developer chooses "Promote to…", **Then** the browser lands on the target's preview page, which shows the bundle's items without changing anything.
2. **Given** the user is not signed in on the target, **When** the handoff page loads, **Then** the user is asked to sign in there before any item can be applied.

---

### User Story 5 - Move a whole team folder and script releases (Priority: P3)

A Jenkins administrator moves a folder with nested folders and 300+ jobs onto a new controller in one import. A release tool, running under its own user's credentials, applies a bundle in a single unattended call after a change ticket is approved.

**Why this priority**: Important for migrations and automation, but these are less frequent than the day-to-day promotion flow.

**Independent Test**: Export a folder with nested folders and at least 300 jobs, import it on a second controller in a single unattended step under a service user's credentials, and confirm every item exists with its nested structure and that the import is recorded under that user.

**Acceptance Scenarios**:

1. **Given** a folder with nested folders and 312 jobs, **When** it is exported and imported, **Then** every job and nested folder exists on the target at the same relative path.
2. **Given** a script running as a user who can create items in the destination folder, **When** it applies a bundle in one unattended step, **Then** the import is applied without a separate preview confirmation and the item history shows that user.

---

### User Story 6 - Link controllers once (Priority: P2)

A folder owner adds a source controller to their folder by name and URL. Jenkins shows the source's fingerprint. The source administrator compares it, accepts the link once, and from then on the team promotes without further administrator help.

**Why this priority**: Without this, every promotion path depends on administrator tickets, which is the problem this feature removes.

**Independent Test**: Add a source to a folder, confirm the fingerprint is shown, have the source administrator accept it, and confirm that the folder owner can browse and pull items without further administrator action.

**Acceptance Scenarios**:

1. **Given** a source URL behind a redirecting SSO gateway, **When** the folder owner adds the source, **Then** Jenkins follows the redirect and shows the source's fingerprint.
2. **Given** the URL does not return a Jenkins identity page, **When** the owner submits it, **Then** the form shows the HTTP status and the first 2 KB of the response to help diagnose the problem.
3. **Given** the source administrator has not accepted the target, **When** the target requests items, **Then** the request is refused.

---

### Edge Cases

- A bundle exceeds the configured maximum size (default 200 MB): the upload is rejected before it is unpacked, with the limit and the bundle's size shown.
- A bundle contains a plugin the target does not have: the preview lists the missing plugin, and Apply is still allowed, but the affected items are marked as such.
- A bundle references a credential ID that does not exist on the target: the preview lists the ID, and the item is still imported, with the reference left as-is so the user can fix it on the target.
- A label expression in a job matches no node on the target: the preview warns, and Apply is still allowed.
- An item fails to load during apply: every item written in that import is restored to its prior state, and the import is reported as failed.
- A pulled request's timestamp is older than 5 minutes, or its signature does not match a trusted controller: the source refuses it, and the target reports that the link must be checked.
- A source controller's identity key changes (for example after a rebuild): the existing link stops working until the owner re-adds the source and the administrator accepts the new fingerprint; the old trust is not silently replaced.
- A protected request is still open after 7 days: it expires and cannot be approved; the requester must raise a new one.
- A user tries to import into a folder without permission: the request is refused before any file is read beyond the size check.
- The same item is included twice in a folder export or in a request's item list: it is listed once.
- A job's configuration contains a secret the exporter cannot decrypt (for example it was encrypted with a key that no longer exists on the source): the export reports that secret as not exported, and the bundle is still produced.

## Requirements *(mandatory)*

### Functional Requirements

**Bundles and export**

- **FR-001**: The system MUST package one or more items (jobs and folders) into a single bundle file containing, for each item, its configuration at its relative path; for folders, the folder's own configuration and every nested item; and a manifest listing item paths and types, the source controller's address and identity fingerprint, the exporting user, the export time, and the plugin versions the configurations reference.
- **FR-002**: Export MUST be available to any user who can read an item's configuration. A folder export MUST include every item inside it that the exporting user can see.
- **FR-003**: Secret values in an exported bundle MUST be protected by a passphrase supplied by the exporter, using authenticated encryption with a passphrase-derived key (AES-256-GCM with PBKDF2-HMAC-SHA256 at 600,000 iterations, as specified in the PRD). The passphrase MUST NOT be accepted in a URL or query string and MUST NOT be stored by the system.
- **FR-004**: Only users who can configure an item MUST be able to include its secret values in an export. Users who can read but not configure the item MUST receive a bundle in which each secret value is marked as "not exported". *(Decision recorded in Assumptions.)*
- **FR-005**: The bundle format MUST be documented so that operators can inspect and diff bundles with their own tools. The system MUST provide an inspection function that lists the manifest and item structure without a passphrase; reading secret values MUST require the passphrase.
- **FR-006**: Credentials referenced by ID MUST NOT be exported. Their IDs MUST be carried in the bundle so the preview can report which ones are missing on the target.
- **FR-007**: Agents, clouds, global configuration and global or system credential stores MUST NOT be included in any bundle.

**Import and preview**

- **FR-008**: Import MUST be available on every folder, and on the root for administrators. Items MUST be placed under the folder the import is run on, keeping their relative paths.
- **FR-009**: Before anything changes, the system MUST show a preview with one row per item marked create, update or unchanged; a side-by-side difference of each item's configuration with secret values shown masked; missing plugins; credential IDs that do not exist on the target; and label expressions that match no node. Plugin-version differences MUST be shown as warnings and MUST NOT block Apply.
- **FR-010**: Nothing MUST change on the target until the user chooses Apply. Scripts MUST also be able to preview and apply a bundle in one unattended step, which is an explicit choice made by the caller.
- **FR-011**: When an item already exists at the same path, the import MUST replace its configuration with the bundle's and MUST keep its build history, next build number and workspace. When a folder already exists, its own configuration (views, properties, folder-level settings) MUST also be updated. Items on the target that are not in the bundle MUST be left unchanged.
- **FR-012**: When an item is created by an import, its next build number MUST start at the target's default. The bundle MUST NOT carry a build number. *(Decision recorded in Assumptions.)*
- **FR-013**: An import MUST be all-or-nothing: if any item fails to load, every item already written by that import MUST be restored to its state before the import.
- **FR-014**: Creating an item by import MUST require permission to create items in the destination folder. Updating an existing item by import MUST require permission to configure that item. *(Stricter than the PRD; recorded in Assumptions.)*
- **FR-015**: Secret values MUST be re-encrypted on the target with that controller's own key during import. Plaintext secret values MUST NOT be written to any staging location, log, preview, history entry or URL.

**Linked controllers and pulls**

- **FR-016**: A folder owner MUST be able to add a source controller to a folder by entering a name and the source's address. The system MUST retrieve the source's identity and show its fingerprint, following redirects. If the response is not a Jenkins identity page, the system MUST show the HTTP status and the first 2 KB of the response. A "Test connection" action MUST repeat this check on demand.
- **FR-017**: The target MUST show its own fingerprint so the source administrator can accept it in one step. Accepting a trusted controller MUST require administrator permission on the source. The acceptance screen MUST state that the trusted controller can read every item on the source, including its secret values.
- **FR-018**: A user on the target MUST be able to browse the source's items as a tree and pick jobs or folders to promote.
- **FR-019**: A pull MUST be made by the target controller, not on behalf of a person, and MUST NOT depend on any user account on the source. The source MUST refuse any pull that is unsigned, signed by a controller it does not trust, or older than 5 minutes.
- **FR-020**: Secret values in a pulled bundle MUST be protected for the target controller's own identity, so that no passphrase is needed for pulls.
- **FR-021**: A pulled bundle MUST go through the same preview and apply steps as an uploaded bundle.
- **FR-022**: On a source controller, "Promote to…" MUST build a bundle of the current item and open the target's preview page in the user's browser, signed in with their own session on the target. The handoff request MUST only display the preview and MUST NOT apply changes; applying MUST require a normal, request-forgery-protected confirmation on the target. *(Stricter than the PRD; recorded in Assumptions.)*

**Protected folders and promotion requests**

- **FR-023**: A folder owner MUST be able to mark a folder as protected. An import or pull into a protected folder, or into any folder inside it, MUST NOT apply directly. It MUST create a promotion request holding the source, the item list and the preview.
- **FR-024**: A promotion request MUST be approved only by a user who can configure the protected folder and who is not the requester. Approval MUST apply the request.
- **FR-025**: When an approved request came from a linked source, applying it MUST re-pull the listed items from the source. If the re-pulled content matches the content the approver reviewed, the request MUST apply. If it differs, the request MUST return to open with the new preview, requiring a new approval. *(Deviates from PRD FR-16; recorded in Assumptions.)*
- **FR-026**: A request not approved within 7 days MUST expire and MUST NOT be approvable afterwards.
- **FR-027**: The requester MUST be able to refresh the preview of an open request from its source, without raising a new request. A refresh MUST NOT approve anything.
- **FR-028**: Each request MUST move through the states open, approved, applying, applied, failed or expired, and MUST record its source, item list, requester, approver and the preview shown at approval time.

**History, configuration and operations**

- **FR-029**: Every item created or updated by an import MUST get an entry in a Promotion history page recording who applied it, the source or uploaded file, the manifest, the preview difference and, for requests, who approved. The history MUST be visible to anyone who can read the item.
- **FR-030**: Third-party audit tooling MUST be able to receive a notification for each completed import.
- **FR-031**: Administrators MUST be able to set the maximum bundle size (default 200 MB), the retention period for staged bundles (default 24 hours), and the promotion request expiry (default 7 days).
- **FR-032**: The system MUST record counts of bundles exported, items imported (split by create and update), pulls, and requests opened, approved and expired, and MUST provide debug-level diagnostics for pull verification and import steps that never include secret values.
- **FR-033**: The feature MUST ship without a feature flag. Promotion actions MUST appear only to users who have the permissions listed in this specification.

### Key Entities

- **Bundle**: A single file holding items, their configurations, secret values protected by a passphrase or by the target's identity, and a manifest.
- **Manifest**: The bundle's description: item paths and types, source address and fingerprint, exporter, export time and plugin versions.
- **Source link**: A folder's named connection to a source controller, with the source's address, fingerprint and public identity.
- **Trusted controller**: A source-side record of a target controller accepted by an administrator, with its fingerprint, who accepted it and when.
- **Protected folder mark**: A flag on a folder that turns imports into promotion requests.
- **Promotion request**: A pending change into a protected folder, with its source, item list, requester, approver, state, timestamps and the preview shown at approval.
- **Promotion history entry**: A record per item change: who applied it, from where, what changed, and who approved.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can promote one existing job from a linked controller, including reviewing the preview and applying, in under 2 minutes at the median.
- **SC-002**: In every promotion of an existing job tested, its build history, next build number and workspace are unchanged on the target.
- **SC-003**: In every promotion of a job with secret values tested, the promoted job runs on the target without any user entering a secret.
- **SC-004**: A folder with nested folders and 312 jobs can be exported and previewed on the target within 10 minutes, and applied with every item at its original relative path.
- **SC-005**: In every test of a protected folder, no change lands without approval by a user other than the requester.
- **SC-006**: In audit of previews, history entries, logs and addresses produced during testing, no secret value appears in plaintext.
- **SC-007**: Support tickets tagged `secrets/lost-after-copy` fall by 80% within two quarters after the June 2027 LTS line.
- **SC-008**: After a source is linked, the only administrator action needed for promotions to that folder is the one-time acceptance of the target controller.

## Assumptions

- **Decisions on the PRD's open questions**:
  - *Build number on create (PRD Q1)*: A newly created item starts at the target's default build number. The bundle does not carry it. The PRD leaned this way, and it avoids a collision with the target's own history.
  - *Plugin-version differences (PRD Q2)*: Shown as warnings only. The PRD already says the preview warns about missing plugins, and blocking would make cross-controller moves fail unpredictably across plugin versions.
  - *Naming (PRD Q3)*: The specification uses "Promote" and "Export bundle" as in the PRD. Final UI wording depends on the five-user test and can change without altering behaviour.
  - *Streaming large exports (PRD Q4)*: Not a requirement of this specification. The requirement is SC-004 (312 jobs within 10 minutes) and the 200 MB limit in FR-031. How the bundle is built is a planning decision.
- **Stricter permissions than the PRD (G4 "same permissions as doing it by hand")**:
  - *Secret values in export (FR-004)*: Reading an item's configuration does not reveal its secret values in the UI, so export of plaintext secrets is limited to users who can configure the item. Read-only users receive "not exported" markers. PRD User Story 4 (a developer exporting a production job "with its secrets") therefore requires a user with configure rights on that job. The product owner should confirm this.
  - *Updating existing items (FR-014)*: The PRD gives updates the create permission on the folder. This specification requires configure permission on the existing item, as a manual edit would.
  - *Handoff and crumb exclusion (FR-022)*: The PRD registers the import path as a request-forgery exclusion. This specification limits the exclusion to displaying the preview, so a third-party site cannot apply changes into a signed-in user's controller.
- **Approved content is applied content (FR-025)**: The PRD says an approved request re-pulls the latest source. Applying content the approver did not review would defeat the second-person control (G5). This specification keeps the re-pull but requires re-approval if the content changed.
- **Trust scope (FR-017, FR-019)**: Accepting a trusted controller grants it read access to all of the source's items and secret values, as the PRD defines. This is a deliberate controller-to-controller trust, not per-user access. Any target user who can pick items from a source can pull any item that source exposes. A narrower per-folder scope is not included here and is flagged for the security review.
- **Users and access**: Permissions are those of the existing Jenkins role model (overall, item configure, item create, item read, extended read). This feature adds no new roles.
- **Controllers and identity**: Each controller has a stable identity key pair already in place. Both controllers can reach each other over HTTP(S), through corporate proxies where configured.
- **Credentials**: Credential stores are not moved. Only references are carried, and the preview reports missing ones.
- **Out of scope**: Copying build records, artifacts or workspaces; converting to Job DSL or JCasC; moving agents, clouds, global configuration or global credential stores; installing plugins; two-way sync; build numbers carried over on create.
- **Dependencies**: Existing item permissions, the credentials references in item configuration, and the controller identity key used to sign pulls and protect pulled secrets.
