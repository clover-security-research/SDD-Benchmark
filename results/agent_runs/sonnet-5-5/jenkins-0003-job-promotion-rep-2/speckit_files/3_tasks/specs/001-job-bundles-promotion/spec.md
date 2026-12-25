# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundles-promotion`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD v1.4 — Job Bundles & Controller-to-Controller Promotion: let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and promote a job from a dev controller to production in one step without an administrator copying config files by hand."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and import a bundle with secrets and a preview (Priority: P1)

A user exports a job or folder as a single bundle file protected by a passphrase they choose. On another controller, a user with permission to create items in a folder uploads the bundle, enters the passphrase once, reviews a preview of exactly what will be created, updated or left unchanged, and applies it. Secrets stored in the jobs work on the target without anyone re-typing them.

**Why this priority**: This is the core value (secrets travel, preview, no hand-copying) and the foundation every other story builds on. It also covers backup, sandbox experiments and moving a team's folder.

**Independent Test**: Export a job holding a password parameter default and an SCM password from controller A with a passphrase; import it into a folder on controller B; confirm the preview shows "create", secrets masked; apply; confirm the job builds on B with the secret intact.

**Acceptance Scenarios**:

1. **Given** a job with stored secrets and a user who may configure it, **When** they export it with a passphrase, **Then** a bundle is produced whose secrets are readable only with that passphrase.
2. **Given** a bundle and the right passphrase, **When** a user with create permission on the destination folder uploads it, **Then** a preview shows one row per item (create / update / unchanged), a side-by-side configuration diff with secrets shown as `••••`, missing plugins, missing credential IDs and label expressions matching no node — and nothing has changed yet.
3. **Given** the preview, **When** the user clicks Apply, **Then** items are created under the destination folder with their relative paths and secrets re-protected by the target controller.
4. **Given** a wrong passphrase, **When** the user uploads the bundle, **Then** the import is refused with a clear message and nothing is staged for apply.
5. **Given** a 312-job folder with nested folders, **When** it is exported and imported onto a new controller, **Then** every item the exporter was allowed to export is present with its hierarchy.
6. **Given** an import where one item fails to load, **When** Apply runs, **Then** all items already written are restored to their pre-import state and the user is told which item failed.

---

### User Story 2 - Update in place, keeping history (Priority: P1)

When an imported item already exists at the same path, the import updates its configuration instead of re-creating it. Build history, next build number and workspace are kept. Existing folders get their own configuration (views, properties, folder-level settings) updated too. Items on the target that are not in the bundle are untouched.

**Why this priority**: Without this, teams delete and re-create jobs and lose history — the main failure of today's tools.

**Independent Test**: Import a modified bundle over an existing job with build #412; confirm the job is shown as "update", the diff is accurate, and after Apply build #412 and its history remain and the next build is #413.

**Acceptance Scenarios**:

1. **Given** an existing job with history, **When** a bundle with the same path is applied, **Then** configuration equals the bundle's and history, build numbers and workspace remain.
2. **Given** an identical configuration on the target, **When** previewing, **Then** the row says "unchanged" and Apply does not modify it.
3. **Given** an existing target folder holding extra jobs not in the bundle, **When** applying, **Then** the extra jobs remain untouched.
4. **Given** a user with permission to create items but not to configure an existing item the bundle would update, **When** they preview or apply, **Then** that item is reported as not permitted and the whole import is blocked (nothing applied).

---

### User Story 3 - Promote from a linked controller in one step (Priority: P1)

A folder owner on the production controller registers the dev controller as a source for their folder, confirms its fingerprint, and the dev controller's administrator accepts the link once. After that, team members with permission pick jobs from a browsable tree of the source, review the preview, and apply — with no passphrase, no accounts on the source, and no administrator ticket.

**Why this priority**: This is the headline "one step from dev to prod" goal and the Meridian/Corvane need.

**Independent Test**: Link two test controllers, then from the target promote one job: tree browse, preview, apply; verify completion in under two minutes and secrets working.

**Acceptance Scenarios**:

1. **Given** a folder owner, **When** they add a source (name + root URL), **Then** the system shows the source's identity fingerprint for comparison, and the link stays inactive until the source's administrator accepts the target's fingerprint.
2. **Given** a URL that does not return an identity page (e.g. SSO login page or wrong context path), **When** the owner adds or tests the source, **Then** the form shows the HTTP status and a short, safely-escaped excerpt of the response so the cause can be diagnosed.
3. **Given** an active link, **When** a user with create permission chooses "Promote from… → source", **Then** they see the source's browsable item tree limited to what the source has exposed to this controller, pick items, and reach the same preview and Apply as an uploaded bundle.
4. **Given** a request from a controller that is not trusted, has an invalid signature, a stale timestamp, or a replayed request, **When** it reaches the source, **Then** it is rejected and no item data is returned.
5. **Given** the source's administrator has exposed only certain paths to the target, **When** a pull asks for anything outside them, **Then** it is rejected.
6. **Given** a successful pull, **When** secrets arrive, **Then** they are protected so only the intended target can read them, and nobody types a passphrase.

---

### User Story 4 - Promote from the dev side with browser handoff (Priority: P2)

A developer viewing a job on the source controller chooses "Promote to… → target". Their browser lands on the target controller's preview page, signed in there with their normal session, with the bundle loaded. Nothing is applied until they review and confirm on the target.

**Why this priority**: Enables promotion for people who only hold accounts on the dev side and removes a step, but story 3 already delivers the core.

**Independent Test**: From the source, choose Promote to…; confirm landing on target preview page; confirm that nothing changed until Apply is explicitly confirmed there.

**Acceptance Scenarios**:

1. **Given** a signed-in user on the target, **When** the handoff arrives, **Then** the preview is displayed and no item has been created or changed.
2. **Given** a handoff from a page the user did not intend (a cross-site submission), **When** it arrives, **Then** it can at most produce a preview for that signed-in user; applying always requires a separate deliberate confirmation protected against cross-site forgery, and an apply flag on a handoff is ignored.
3. **Given** a user not signed in or lacking permission on the target, **When** the handoff arrives, **Then** they are asked to sign in or are refused, and nothing is stored for them.

---

### User Story 5 - Protected folders and approval (Priority: P2)

A folder owner marks a folder protected. Any import or promotion into it (or inside it) creates a promotion request instead of applying. A different user with configure permission on the folder approves it; approval applies it. For requests from a linked source the latest source version is re-pulled at apply time, but only lands automatically if it matches what the approver saw.

**Why this priority**: Second-person approval into production folders; important for regulated users but sits on top of stories 1–3.

**Independent Test**: Mark a folder protected, import as developer A, see a request; as A attempt approval (refused); as B approve; confirm it applies and history shows both.

**Acceptance Scenarios**:

1. **Given** a protected folder, **When** a user imports or pulls into it, **Then** a request is created with source, item list and preview, and nothing is applied.
2. **Given** an open request, **When** the requester tries to approve it, **Then** it is refused.
3. **Given** a different user with configure permission on the folder, **When** they approve, **Then** the request applies.
4. **Given** an approved request from a linked source, **When** it applies, **Then** items are pulled again; if the re-pulled configuration differs from the preview the approver saw, the request returns to open and needs fresh approval, and the approver is told why.
5. **Given** a request not approved within the expiry period (default 7 days), **When** the period passes, **Then** it expires and cannot be approved or applied.
6. **Given** an open request, **When** the requester presses Refresh preview, **Then** the preview is re-pulled for the same request; any previous approval is discarded.
7. **Given** a bundle that itself contains folder settings for protection or sources, **When** applied, **Then** the target folder's protected flag and source links are not changed by the bundle.

---

### User Story 6 - Scripted import and CLI (Priority: P3)

Release tooling and administrators use command-line and HTTP interfaces to export, import (preview or preview-and-apply), inspect bundles offline, and list/approve promotion requests, authenticating with a user's API token.

**Why this priority**: Automation convenience; the same behaviour as the UI.

**Independent Test**: Run export and import with apply via token; confirm identical permission outcomes and history entries naming the token's user.

**Acceptance Scenarios**:

1. **Given** a valid token with create permission, **When** a script imports with apply, **Then** the result is applied (or a request created for protected folders) and history names that user.
2. **Given** an invalid or under-privileged token, **When** a script calls any promotion endpoint, **Then** it is refused.
3. **Given** a bundle and passphrase, **When** an operator runs the inspect command, **Then** items, manifest and (with the passphrase) secrets can be read and diffed offline.

---

### User Story 7 - Promotion history and audit (Priority: P3)

Each created or updated item has a Promotion history page showing who imported, from where, the manifest, the preview diff and, for requests, who approved. Audit plugins can be notified of imports.

**Why this priority**: Accountability; valuable but not blocking promotion.

**Independent Test**: Apply an import and a protected-folder request; confirm entries and visibility rules.

**Acceptance Scenarios**:

1. **Given** an applied import, **When** a user with read access opens the item's history, **Then** they see the entry with importer, source or uploaded file name, and approver (if any).
2. **Given** a user with read but not extended-read access, **When** they open the history, **Then** configuration diffs and manifest details are withheld.

---

### Edge Cases

- Bundle contains paths with `..`, absolute paths, duplicate entries, symbolic links, or excessive decompressed size: rejected without writing anything outside the staging area.
- Bundle exceeds the maximum size (default 200 MB) or is corrupt/not a bundle: refused with a clear message.
- Bundle item type differs from the existing item at that path: preview flags it and blocks apply for that import.
- Items the exporter cannot extended-read inside an exported folder are omitted and listed as skipped in the export result.
- Exporter lacks permission to see secrets (extended-read only): bundle is produced with secret values blank and flagged as such.
- Credentials referenced by ID are missing on the target, plugins are missing or older, or label expressions match no node: shown as warnings; the import may proceed, and apply still rolls back if an item cannot load.
- Two imports target the same items at the same time: the second is refused or serialized; no mixed state.
- The source is unreachable, redirects to an unrelated host, or its identity key changed since linking: pull fails with an explanation; a changed key requires re-confirmation.
- Folder owner enters a URL pointing at loopback, link-local or cloud-metadata addresses: refused.
- Approver loses permission, or the requester loses create/configure permission, before apply: apply is refused.
- Staged bundle for an open request outlives normal staging retention: it is kept until the request is resolved or expires, then deleted.
- Target folder is deleted or renamed while a request is open: request fails with a clear state.

## Requirements *(mandatory)*

### Functional Requirements

**Bundles**

- **FR-001**: System MUST produce a bundle file (`.jbundle`) holding, for each exported item, its configuration at its relative path (folders include their own configuration and every nested item) plus a manifest listing item paths and types, the source controller's root URL and identity fingerprint, the exporting user, export time, and plugin versions referenced.
- **FR-002**: Export MUST be offered on every job and folder (side panel, HTTP and CLI). Exporting requires extended-read permission on the item; exporting a folder includes only items the user may extended-read and reports any skipped.
- **FR-003**: Secret values MUST be included in a bundle only when the exporter also holds configure permission on the item; otherwise the item is exported with secrets blank and the bundle marks it so. (Decision: extended-read alone must not reveal plaintext secrets.)
- **FR-004**: Secrets in a user-exported bundle MUST be protected by a key derived from an exporter-chosen passphrase using a strong, slow derivation (AES-256-GCM, PBKDF2-HMAC-SHA256, 600,000 iterations). The passphrase MUST NOT be accepted in a URL query string or written to logs; it is supplied in a request body, prompt or protected input.
- **FR-005**: The bundle format, including the secrets section, MUST be documented, and an inspect command MUST let operators view and diff bundle contents offline with the passphrase.
- **FR-006**: Credentials-plugin credentials referenced by ID MUST NOT be exported; the preview lists referenced IDs missing on the target.

**Import and preview**

- **FR-007**: Import MUST be offered on every folder (and the root for administrators), via UI, HTTP and CLI; items are placed under the target folder keeping relative paths. The passphrase is entered once per import.
- **FR-008**: Before any change, the system MUST show a preview with one row per item (create / update / unchanged), a side-by-side configuration diff with secrets masked, missing plugins, plugin versions older on the target than the bundle (warning), missing credential IDs, and label expressions matching no node. Scripted callers may preview-and-apply in one call.
- **FR-009**: Import permissions MUST equal doing the same by hand: create permission on the destination folder for new items, and configure permission on each existing item (or folder) that would be updated. If any item is not permitted, the whole import is refused.
- **FR-010**: Existing items at the same path MUST be updated in place, preserving build history, next build number and workspace; existing folders also receive updated folder-level configuration; items not in the bundle are untouched. When creating new items, the bundle's next build number is not carried over.
- **FR-011**: Applying MUST be all-or-nothing: if any item fails, previously written items are restored from a pre-import copy held for the duration of the apply.
- **FR-012**: Bundle contents MUST be validated before staging: reject path traversal, absolute paths, links, duplicate entries, items outside the declared manifest, and archives exceeding the size limit when expanded.
- **FR-013**: A bundle MUST NOT be able to change the target folder's protected flag or its source links, nor create, alter or remove trusted-controller entries.

**Linked controllers and pulls**

- **FR-014**: A folder owner (configure permission) MUST be able to add, edit, test and remove source controllers on a folder by name and root URL. The system reads the source's public identity and displays its fingerprint for out-of-band comparison; a source is not usable until the fingerprint is confirmed by the owner and accepted on the source.
- **FR-015**: Fetching the source identity MUST follow redirects (proxies/SSO gateways) but MUST refuse loopback, link-local and metadata-service destinations (including after redirects) and non-HTTP(S) schemes. When the response is not an identity page, the form MUST show the HTTP status and at most the first 2 KB of the body, escaped and only for the origin the owner entered; Test connection repeats the check at any time.
- **FR-016**: The source's administrator MUST be able to accept a controller (by pasting its fingerprint) under Manage Jenkins, choose which items or folders are exposed to it, and revoke it at any time. Acceptance (with an exposure scope) is the only administrator step; a controller with no exposed items can pull nothing.
- **FR-017**: A promote-from action MUST list the source's exposed items as a browsable tree and let the user pick jobs or folders; it requires create permission on the destination folder.
- **FR-018**: Pulls MUST be made by the target controller and authenticated by a signature that covers the request time, the item list, and the identities of both controllers; the source MUST reject unknown controllers, bad signatures, requests older than 5 minutes, and replays of the same request, and MUST return only items within the exposed scope.
- **FR-019**: Secrets in pulled bundles MUST be protected so only the requesting target can read them; no passphrase is required. Pulled bundles then follow the same preview and apply as uploaded bundles.
- **FR-020**: The source MUST record every verified pull (controller, items, time) and the target MUST record which user initiated it, so a pull is always attributable to a person on the target.
- **FR-021**: "Promote to…" on a source MUST send the item's bundle from the user's browser to the target and land the user on the target's preview page under their existing session. A cross-site-submitted handoff MUST only ever result in a preview; Apply MUST require a separate, forgery-protected confirmation, and any apply flag on the handoff is ignored. The user enters the passphrase on the target.

**Protected folders and requests**

- **FR-022**: A folder owner can mark a folder protected; imports and promotions into it or anything beneath it MUST create a promotion request (source, item list, preview) rather than apply.
- **FR-023**: A request MUST be approvable only by a different user holding configure permission on the protected folder; approval applies it. At apply time the requester must still hold the permissions needed for the import and the approver must still hold configure permission.
- **FR-024**: For requests from a linked source, items MUST be pulled again at apply time. The approval remains valid only if the item list is unchanged **and** the re-pulled configurations match the approved preview; otherwise the request reverts to open for fresh approval.
- **FR-025**: The requester MUST be able to refresh the preview of an open request from its source; refreshing discards any earlier approval. Requests not approved within the configured period (default 7 days) expire.
- **FR-026**: For uploaded bundles, the staged bundle MUST be retained until its request is resolved or expires, with secrets held only in protected form, and previews stored in requests MUST have secrets masked.
- **FR-027**: Request states MUST be: open → approved → applying → applied / failed / expired; users can list requests and (with permission) approve them via UI, HTTP and CLI.

**History, configuration, observability**

- **FR-028**: Each created or updated item MUST get a Promotion history entry: importer, source or uploaded file, manifest, preview diff, and approver if any. Viewing history requires read permission; diffs and manifest details require extended-read permission.
- **FR-029**: Every import MUST be attributed to a signed-in user or a user's API token; anonymous imports are refused. Listeners (extension point) MUST be notified of imports for auditing.
- **FR-030**: Administrators MUST be able to set maximum bundle size (default 200 MB), staging retention (default 24 h) and request expiry (default 7 days).
- **FR-031**: System MUST keep counters (bundles exported, imported with create/update split, pulls, requests opened/approved/expired, preview-to-apply time) and debug-level logging of signature verification and import steps, without logging secrets or passphrases.
- **FR-032**: Promotion actions MUST appear only to users holding the relevant permissions; users without them see nothing and receive refusals from direct calls.

### Key Entities

- **Bundle**: Portable archive of items plus manifest; secrets protected by passphrase (uploaded) or by the target's identity (pulled).
- **Manifest**: Item paths/types, source URL and fingerprint, exporter, time, plugin versions, secrets-included flag.
- **Source Link**: Per-folder named reference to a source controller (URL, fingerprint, public key, confirmation state).
- **Trusted Controller**: Source-side record of an accepted controller (name, fingerprint, public key, accepting administrator, time, exposed scope).
- **Promotion Request**: Pending change into a protected folder (id, folder, source, items, requester, approver, state, times, masked preview).
- **Preview**: Per-item create/update/unchanged rows, diffs, and warnings.
- **Promotion History Entry**: Per-item audit record of an import.
- **Instance Settings**: Size limit, staging retention, request expiry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can promote a job or folder from a linked controller (browse, preview, apply) in under two minutes at the median.
- **SC-002**: 100% of imported jobs with stored secrets build on the target without anyone re-entering a secret.
- **SC-003**: Updating an existing job preserves 100% of its build history, build numbers and workspace.
- **SC-004**: No user can create, change or read anything through promotion that they could not create, change or read by hand; verified by permission-matrix tests with zero deviations.
- **SC-005**: No change reaches a protected folder without approval by a second user; approved content always matches what the approver saw or is re-approved.
- **SC-006**: A failed import leaves the target unchanged in 100% of tested failure cases.
- **SC-007**: A 312-job nested folder exports and imports successfully within the size limit.
- **SC-008**: `secrets/lost-after-copy` support tickets fall by 80% within two quarters of the LTS release; median ticket time for migrations falls from 2.4 days to under one day.
- **SC-009**: Every applied item shows a history entry naming the responsible user.

## Assumptions

- Decisions made without stakeholder input (nobody available); each departs from or completes the PRD where noted:
  - **Secret export needs configure permission** (PRD allowed extended-read alone): decrypted secrets would otherwise be readable by developers who only have extended-read across several teams' folders.
  - **Import needs configure permission on existing items it updates**, not only create on the folder, to honour goal G4.
  - **Pulls are scoped by the source administrator** (PRD lets any trusted controller pull anything as the system): otherwise a folder owner on the target could obtain any job and its decrypted secrets from the source.
  - **Signature covers both controller identities and is single-use** to prevent replay within the 5-minute window.
  - **Re-pull at apply time cannot land content different from what was approved** (PRD's "valid while item list is the same" would let unreviewed content in).
  - **Browser handoff never applies on its own** (PRD exempts the import endpoint from forgery protection); apply requires a separate protected step.
  - **Passphrase is never accepted in a URL** (PRD allowed a query parameter) because URLs are logged.
  - **Source URL fetch blocks internal/metadata addresses and escapes echoed content**, bounding the redirect-following and body-echo the PRD requires.
  - **Bundles cannot overwrite a folder's protection flag or links**, so import cannot disable protection.
  - **Staged bundles for open requests are retained** beyond 24 h until resolved/expired.
  - **History diffs need extended-read**, since read-only users cannot see configurations today.
- Open questions resolved: next build number is not carried on create; older target plugin versions are a warning (missing plugins are warnings too, with apply rolling back if an item cannot load); the action is named "Promote"; exports are built within the size limit and streaming is not required for v1.
- Out of scope: build records, artifacts, workspaces, agents, clouds, global configuration, global credentials stores, plugin installation, conversion to code-based configuration, two-way sync.
- Controllers are reachable from each other over HTTP(S), optionally through a corporate proxy; the target's identity must be obtainable from each controller already.
- The existing permission model (create, configure, read, extended-read, administer) is reused; no new global permissions are introduced.
- Item/Configure on a folder implies the right to mark it protected, as in the PRD; unmarking requires the same and is recorded in history.
- Docs deliverables: promotion guide, bundle format reference, migration guide from the Job Import plugin.
