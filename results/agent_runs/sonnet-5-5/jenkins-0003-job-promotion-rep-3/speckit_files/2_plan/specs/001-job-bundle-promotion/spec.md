# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD v1.4 — Job Bundles & Controller-to-Controller Promotion: let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and promote a job from a dev controller to production in one step without an administrator copying `config.xml` files by hand."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a bundle and import it elsewhere, secrets intact (Priority: P1)

A developer or admin exports a job or folder as a single bundle file, protected by a passphrase they choose. They import that file into a folder on another controller (or the same one). Before anything changes they see a preview with one row per item (create / update / unchanged), a side-by-side configuration diff with secret values masked, and warnings for missing plugins, missing credential IDs and label expressions that match no node. After they apply, the jobs build on the target without anyone re-typing a secret.

**Why this priority**: This is the core value. It removes the `get-job | create-job` secret loss and is the foundation for every other story (pulls, handoff and requests all reuse the same bundle, preview and apply).

**Independent Test**: Export a job holding a password parameter default and an SCM password from controller A. Import it into a folder on controller B with the passphrase. Confirm the preview, apply it, and confirm the job builds on B with the secrets working.

**Acceptance Scenarios**:

1. **Given** a job with secret values, **When** a user with enough rights exports it with a passphrase and imports it elsewhere with the same passphrase, **Then** the preview lists one "create" row with secrets masked, and after Apply the secrets work on the target without being re-entered.
2. **Given** a wrong passphrase, **When** the user imports, **Then** the import is rejected before any preview of secrets or any change, with a clear message.
3. **Given** a job that already exists on the target at the same path, **When** the bundle is imported and applied, **Then** the job is updated in place and keeps its build history, next build number and workspace.
4. **Given** a folder bundle (nested folders, hundreds of jobs) and a target that already has some of those items, **When** it is applied, **Then** existing items are updated, missing ones created, and target items not in the bundle are left alone.
5. **Given** one item in the bundle fails to load during apply, **When** apply runs, **Then** every item already written is restored to its pre-import state and nothing from the import remains.
6. **Given** a bundle referencing credential IDs that don't exist on the target, **When** previewed, **Then** the missing IDs are listed and the credentials themselves are not carried in the bundle.

---

### User Story 2 - Promote from a linked controller in one step (Priority: P1)

A team lead on the production controller opens their folder, chooses **Promote from… → dev-ci**, browses the source's promotable items, picks a job or folder, reviews the preview and clicks **Apply**. No passphrase is typed, and the lead needs no account on the source controller. The existing job keeps its history.

**Why this priority**: This is the headline "dev to prod in under two minutes" outcome and the answer to the "developers have no production accounts" ask.

**Independent Test**: Link two controllers (folder owner adds the source; source admin accepts). Pull a job from source into a target folder, confirm preview and apply, confirm history preserved.

**Acceptance Scenarios**:

1. **Given** a folder owner entering a source name and URL, **When** the controller reaches the source's identity page (following redirects), **Then** the source's fingerprint is shown for comparison with the one the source administrator provides.
2. **Given** the URL returns something that is not a Jenkins identity page, **When** the form is submitted, **Then** the HTTP status and a short, safely displayed excerpt are shown so a login page or wrong context path can be told from a typo.
3. **Given** the source administrator has accepted the target's fingerprint, **When** a user with Create rights on the target folder picks items from the source's browsable tree, **Then** a bundle is pulled and shown in the same preview as an uploaded one.
4. **Given** the link has not been accepted, **When** a pull is attempted, **Then** it is refused and the user is told the source administrator must accept the link.
5. **Given** a pull request that is replayed, altered, older than 5 minutes, or aimed at a different source, **When** the source receives it, **Then** it is rejected.
6. **Given** a pull, **When** the bundle arrives, **Then** secrets are carried without any passphrase and are only usable by the intended target controller.

---

### User Story 3 - Protected folders require a second person's approval (Priority: P2)

A folder owner marks a folder as **protected**. Any import or promotion into that folder (or anything inside it) creates a **promotion request** instead of applying. Someone else with Configure rights on the folder reviews the preview and approves; approval applies it. Requests not approved within 7 days expire.

**Why this priority**: Required for regulated and production use, but only meaningful once import and pull work.

**Independent Test**: Mark a folder protected; as a developer promote a job into it and confirm nothing changed and a request is open; as the requester try to approve (refused); as another Configure holder approve and confirm it lands.

**Acceptance Scenarios**:

1. **Given** a protected folder, **When** a user imports or pulls into it (UI, API or CLI, including with `apply=true`), **Then** a request is created, nothing is applied, and the caller is told so.
2. **Given** an open request, **When** the requester tries to approve it, **Then** this is refused.
3. **Given** an open request, **When** a different user with Configure on the folder approves it, **Then** it is applied and recorded as applied with both requester and approver.
4. **Given** a request from a linked source, **When** approved and applied, **Then** the items are fetched again so the latest version is considered; if their content differs from what the approver reviewed, the request does not apply and returns to open with the new preview for re-approval.
5. **Given** a requester fixes the job on the source, **When** they press **Refresh preview**, **Then** the open request's preview is updated without a new request, and any earlier approval no longer counts.
6. **Given** a request not approved within the expiry period, **Then** it becomes expired and can no longer be approved.
7. **Given** a bundle whose items land partly in a protected subfolder, **When** imported into an unprotected parent, **Then** the whole import becomes a request.

---

### User Story 4 - Promote from the dev side with "Promote to…" (Priority: P2)

A developer on the dev controller chooses **Promote to… → prod-ci** on an item. Their browser lands on the production controller's preview page, signed in there with their normal session, with the bundle loaded. Nothing is applied until they confirm there.

**Why this priority**: Serves teams who work on the source side; depends on import/preview.

**Independent Test**: Trigger "Promote to…" from the source, confirm the target preview opens for the signed-in user, nothing has changed, and Apply works only through a deliberate action on the target.

**Acceptance Scenarios**:

1. **Given** a signed-in user on the target, **When** the handoff arrives, **Then** only a staged, unapplied preview is created, visible only to that user.
2. **Given** a handoff from a page on another website or a user who isn't signed in, **When** it arrives, **Then** no item is created or changed, and an unauthenticated visitor is sent to sign in first.
3. **Given** the preview, **When** the user confirms Apply on the target, **Then** the import runs under their permissions and is attributed to them.
4. **Given** a handoff bundle, **When** it needs secrets, **Then** the user supplies the bundle passphrase on the target.

---

### User Story 5 - Scripted import and promotion (Priority: P3)

A release tool calls the import (or pull) API with a user's API token, optionally preview-and-apply in one call, or uses the CLI (`export-bundle`, `import-bundle`, `bundle-inspect`, `list-promotion-requests`, `approve-promotion-request`).

**Why this priority**: Enables automation after change-ticket approval; builds on P1.

**Independent Test**: Call the import API with a token and `apply=true` into an unprotected folder and observe the result and history entry attributed to the token's user.

**Acceptance Scenarios**:

1. **Given** a valid token and Create rights, **When** import is called with `apply=true`, **Then** the result reports per-item outcomes and history names the token's user.
2. **Given** a target folder that is protected, **When** `apply=true` is used, **Then** a request is created instead and the response says so.
3. **Given** a bundle, **When** `bundle-inspect` is run with the passphrase, **Then** item paths, manifest, and the secrets section are readable and diffable by tooling.

---

### User Story 6 - Promotion history and audit (Priority: P3)

Anyone who can read an item can see when it was last created or updated by promotion and by whom. Users with configuration-reading rights can also see the source, manifest and diff, and for requests, the approver.

**Why this priority**: Accountability, but not needed for the first end-to-end flow.

**Independent Test**: Apply an import, open the item's Promotion history, confirm entry contents at each permission level.

**Acceptance Scenarios**:

1. **Given** an applied import, **Then** each created or updated item has a history entry with the importing user, the source (link name or uploaded file), time, and for requests the approver.
2. **Given** a user with only Item/Read, **When** viewing history, **Then** they see who/when/source but not the diff or manifest.
3. **Given** an audit plugin, **When** an import completes, **Then** it is notified of the outcome through an extension point.

---

### Edge Cases

- Wrong, empty or lost passphrase; passphrase must never appear in logs, history, requests or URLs recorded by the server.
- Bundle exceeding the configured maximum size, a corrupted or non-bundle file, a bundle with paths that try to escape the destination (e.g. `../`), absolute paths, duplicate entries, or an abnormally large expansion ratio: rejected before staging content is used.
- Manifest that disagrees with the contents; item type that differs from the existing item at the same path (rejected, never silently converted).
- Source controller down, behind a redirecting SSO gateway, using a changed identity key (fingerprint mismatch with the pinned one): pull is refused and the owner told to re-verify.
- Item exists on target but the user lacks Configure on it: that item cannot be updated and the whole import is blocked at preview, not half-applied.
- Concurrent imports into the same paths; a build running on a job being updated; an item deleted between preview and apply (apply re-validates and fails atomically).
- Staged previews left unapplied are deleted after the retention period; a staged import cannot be applied by anyone other than its creator.
- Plugins referenced but missing or older on target: preview warns; an item that cannot load fails the apply atomically.
- Folder export contains items the exporter cannot see or cannot export secrets for (see FR-004): they are omitted or exported without secrets, and the exporter is told which.
- Importing at the root is limited to administrators.
- Approver loses Configure rights, or the requester is also the only Configure holder: request cannot be approved until another eligible person exists or it expires.

## Requirements *(mandatory)*

### Functional Requirements

**Bundles**

- **FR-001**: The system MUST export any job or folder as a single `.jbundle` file (a zip) containing each item's `config.xml` at its relative path (for folders: the folder's own config plus every nested item) and a manifest listing item paths and types, source controller root URL and identity fingerprint, exporting user, export time and referenced plugin versions.
- **FR-002**: **Export bundle** MUST appear in the side panel of every job and folder and be available via HTTP and the `export-bundle` CLI command to users permitted by FR-004.
- **FR-003**: Every secret value in an exported config MUST be written to the bundle protected by a key derived from a user-supplied bundle passphrase (AES-256-GCM, PBKDF2-HMAC-SHA256, 600,000 iterations), and on import re-protected with the target controller's own secret key. The bundle format, including the secrets section, MUST be publicly documented, and `bundle-inspect` MUST let operators inspect and diff bundles.
- **FR-004**: Exporting **with secrets** exposes plaintext secrets that ordinary configuration reading does not, so it MUST require Item/Configure on the item. Users with only Item/ExtendedRead MUST still be able to export, but secret values are left blank in the bundle and the preview on import says so. Folder exports MUST apply this per item and include only items the user can view.
- **FR-005**: Credentials-plugin credentials referenced by ID MUST NOT be exported; the import preview MUST list referenced IDs missing on the target.
- **FR-006**: Passphrases MUST be accepted in a request body, form field or CLI input, and MUST NOT be written to logs, history, requests or staged data.

**Import and preview**

- **FR-007**: **Import bundle** MUST appear on every folder (and on the root for administrators), and be available over HTTP (bundle + passphrase) and via `import-bundle`. Items are placed under the folder the import runs on, keeping relative paths.
- **FR-008**: Before anything changes, the user MUST see one row per item (create / update / unchanged), a side-by-side `config.xml` diff with secrets masked, missing plugins, missing credential IDs, and label expressions matching no node. **Apply** commits. Script callers MAY request preview-and-apply in one call.
- **FR-009**: Import MUST enforce the same permissions as doing it by hand: Item/Create on the destination folder (and the usual item-type creation checks) for new items, and Item/Configure on each existing item to be updated. Any item the user may not create or update blocks the whole import at preview.
- **FR-010**: Updating an existing item MUST replace its configuration while keeping build history, next build number and workspace. Existing folders also get their own configuration (views, properties, settings) updated. Items not in the bundle are left untouched. The bundle's next-build-number MUST NOT be applied to newly created items.
- **FR-011**: Apply MUST be atomic: if any item fails, every item already written is restored from a pre-import copy held for the apply.
- **FR-012**: Bundles MUST be validated before use: size limit, structural validity, safe paths confined to the destination, no entries outside the manifest, bounded expansion. Failures reject the whole import.
- **FR-013**: Staged previews MUST be visible and applicable only to the user who created them, and removed after apply or after the retention period (default 24 hours).
- **FR-014**: Plugin-version differences (target older than source) MUST be shown as warnings; they MUST NOT block apply on their own. Apply is blocked only by actual failure (e.g. an item that cannot load).
- **FR-015**: Large folder exports (300+ jobs) MUST complete without failing for lack of memory on a controller sized for that instance.

**Linked controllers and pulls**

- **FR-016**: A folder owner (Item/Configure) MUST be able to add, edit, remove and test source controllers on a folder by name and root URL. The controller MUST fetch the source's identity page (following a bounded number of redirects over http/https, never forwarding credentials), show its fingerprint, and pin it on save.
- **FR-017**: When the response is not a Jenkins identity page, the form MUST show the HTTP status and up to the first 2 KB of the response as escaped text, only when the response is textual. Binary or non-textual responses show status and content type only. **Test connection** repeats the check at any time. Each fetch MUST be recorded in the audit log with the user and URL.
- **FR-018**: Administrators MAY restrict which hosts may be configured as sources (default: unrestricted).
- **FR-019**: A source administrator MUST be able to accept a target by its fingerprint under **Manage Jenkins → Promotion → Trusted controllers**. Accepting requires Overall/Administer and is the only administrator step. Acceptance MUST also define which folders on the source that target may pull from; items outside that scope are neither listed nor served. Administrators can revoke a link at any time with immediate effect.
- **FR-020**: **Promote from… → <source>** MUST show the source's in-scope items as a browsable tree and let the user pick jobs or folders. The target controller then requests them using a signed request that binds the request to the intended source, the item list, a timestamp (rejected beyond 5 minutes) and a one-time value (a reused value is rejected). Signing identity is the target's instance identity.
- **FR-021**: Pulled secrets MUST be encrypted so only the requesting target can read them, with no passphrase. The target MUST verify the returned bundle comes from the source whose fingerprint was pinned and reject it otherwise.
- **FR-022**: Pulls run as the controller, not as a person, so the user needs no account on the source. Because source-side permissions therefore cannot be checked per person, the source MUST serve only the in-scope items from FR-019 and MUST log each pull (target, items, time). The user on the target MUST hold Item/Create on the destination folder, and the resulting bundle goes through the same preview, permission checks and apply as an uploaded one.
- **FR-023**: **Promote to… → <target>** MUST hand a bundle from the user's browser to the target controller so the user lands on the target's preview signed in with their existing session. The handoff MUST only stage a preview; it MUST NOT apply anything, MUST NOT bypass the target's request-forgery protection for any state-changing step (apply, approve), and an unauthenticated browser MUST be asked to sign in first. Apply happens only through a deliberate, protected action on the target.

**Protected folders and requests**

- **FR-024**: A folder owner (Item/Configure) MUST be able to mark a folder protected. Any import or pull whose paths fall in a protected folder or its descendants MUST create a promotion request instead of applying — through every entry point, including preview-and-apply.
- **FR-025**: A request MUST hold source, item list, requester, content digests of the reviewed configs, and the preview. It MUST be approvable only by a user with Item/Configure on the protected folder who is not the requester; approval applies it.
- **FR-026**: For requests from a linked source, the items MUST be re-fetched at apply time. If the item list or any config's content differs from what the approver reviewed, the request MUST NOT apply; it returns to open with the new preview and needs fresh approval. Uploaded-bundle requests apply exactly the reviewed content.
- **FR-027**: The requester MUST be able to refresh an open request's preview from the source; this invalidates prior approval. Requests unapproved after the expiry (default 7 days) become expired.
- **FR-028**: Request lifecycle MUST be open → approved → applying → applied | failed | expired, visible and listable (UI and `list-promotion-requests`) to the requester and users with Configure on the folder; approval is also available via `approve-promotion-request`.

**History, audit and settings**

- **FR-029**: Each created or updated item MUST get a **Promotion history** entry: importer, source (link name or uploaded file digest), time, and for requests the approver. The manifest and diff are shown only to users with Item/ExtendedRead on the item; the page itself needs Item/Read. Every import is attributed to a signed-in user or the user owning the API token.
- **FR-030**: Administrators MUST be able to set maximum bundle size (default 200 MB), staging retention (default 24 h) and request expiry (default 7 days) under System settings.
- **FR-031**: The system MUST record counters (bundles exported, imported with create/update split, pulls, requests opened/approved/expired, preview-to-apply time), emit fine-grained logs for pull verification and import steps, and offer an extension point notifying audit plugins of completed imports.
- **FR-032**: Promotion actions MUST appear only for users who hold the relevant permission, and need no feature flag.

### Key Entities

- **Bundle**: A single file of items and a manifest, with secrets protected by a passphrase (uploaded) or a recipient key (pulled).
- **Manifest**: Item paths/types, source URL and fingerprint, exporter, time, referenced plugin versions.
- **Source link**: A folder's named reference to another controller with its URL and pinned identity.
- **Trusted controller**: A target accepted by a source administrator, with scope of folders it may pull, who accepted, and when.
- **Preview**: Per-item create/update/unchanged rows, masked diffs, warnings.
- **Protected folder**: A folder where changes require approval.
- **Promotion request**: A pending/finished change into a protected folder, with requester, approver, state, reviewed content digests and preview.
- **Promotion history entry**: Per-item record of an import.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can promote a job or folder from a linked controller (select, review preview, apply) in under 2 minutes at the median.
- **SC-002**: 100% of secrets in promoted items work on the target with nobody re-typing them, verified on a representative set of secret-bearing job types.
- **SC-003**: 100% of updates to existing items keep build history, next build number and workspace.
- **SC-004**: A failed import leaves zero items changed in 100% of tested failure cases.
- **SC-005**: A user can never create, update, export secrets of, or pull an item that they could not do by hand through the UI, or beyond the scope an administrator exposed, in 100% of permission-matrix tests.
- **SC-006**: No change lands in a protected folder without approval from a different eligible person, across all entry points (UI, API, CLI, browser handoff, scripted apply).
- **SC-007**: A 312-job nested folder exports and imports successfully with a preview shown before apply.
- **SC-008**: Tickets tagged `secrets/lost-after-copy` fall 80% within two quarters of the LTS release containing the feature.
- **SC-009**: Every applied import has a history entry naming a known user, in 100% of cases.

## Assumptions

- **Resolved open questions**: bundles do not carry next-build-number for created items; plugin-version differences warn rather than block; user-facing name is "Promote" (revisit after the 15 Jan naming test); large exports must not fail on memory, with the exact approach left to planning.
- **Export of secrets needs Configure** (FR-004), a deliberate tightening of the PRD, which allowed ExtendedRead. Decrypted secrets are a stronger power than reading encrypted config, and the PRD's goal G4 forbids new powers.
- **Browser handoff does not skip request-forgery protection for applying** (FR-023): instead of exempting the whole import endpoint, handoff only stages a preview and apply needs the target's normal protection. This keeps G6 (deliberate acts) while preserving the one-click landing.
- **Pull scope** (FR-019/022) is an addition: the PRD's "as the system, any item" would let any linked target read anything on the source, including secrets. Scope is chosen by the source admin when accepting. Default scope: nothing until the administrator selects folders.
- **Approvals bind to reviewed content** (FR-026): the PRD's "valid while the item list is unchanged" would allow content to change after approval. Fresh pulls are kept, but changed content needs re-approval.
- **History visibility** is split (FR-029) so Item/Read users do not see configuration diffs they could not otherwise read.
- Requests and bundles carry no build records, artifacts, workspaces, agents, clouds, global config or global credential stores; plugin installation stays with administrators; promotion is one direction per action.
- Both controllers are reachable from each other's operators' networks as needed (target → source for pulls; user's browser → target for handoff), proxies honoured.
- Passphrase handling policy (minimum strength) is not mandated beyond being non-empty.
- Docs deliverables: "Promoting jobs between controllers", "Bundle format reference", "Migrating from Job Import plugin".
