# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Job Bundles & Controller-to-Controller Promotion' (v1.4): let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from its dev controller to production in one step without a Jenkins administrator copying config.xml files by hand."

## Scope Note *(read first)*

This specification follows the PRD's goals, stories and scope. It deliberately differs from the PRD's §5–§9 in a small number of places where the PRD's mechanism would break the PRD's own goals G4 ("imports follow the same permissions as doing it by hand"), G5 ("a different person approves"), and G6 ("every import is a deliberate act by a known user"), or would weaken existing Jenkins security guarantees. Each difference is listed in **Deviations from the PRD** at the end of this document with its reason, so product and engineering leads can review them in one place.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and import a bundle with its secrets (Priority: P1)

A user exports a job or a whole folder from one controller as a single bundle file. They protect the secrets inside it with a passphrase. On another controller (or the same one), a user uploads the bundle into a folder, enters the passphrase once, reviews a preview of exactly what will be created or changed, and applies it. Secrets work on the target without anyone typing them in again. Jobs that already exist are updated in place and keep their build history, next build number and workspace.

**Why this priority**: This is the base for every other story. It covers story 4 (sandbox copy), story 5 (team move) and story 6 (scripted release). It already removes the `secrets/lost-after-copy` problem (G2) and the delete-and-recreate problem (G3), and it needs no link between controllers.

**Independent Test**: On controller A, export a folder that holds two jobs, one of them with a password parameter default. On controller B, import it into an empty folder and apply. Then change one job on A, export again, import again, and check that the job on B shows "update" in the preview, keeps its builds and build number after apply, and that the password parameter default works.

**Acceptance Scenarios**:

1. **Given** a user with Item/Configure on job `mobile/ios-nightly` whose configuration holds a stored secret, **When** they export it with a passphrase, **Then** they receive one bundle file holding the job's configuration, a manifest (item paths and types, source controller URL and identity fingerprint, exporting user, export time, plugin versions referenced), and the secret encrypted under the passphrase. No secret appears in plain text anywhere in the file.
2. **Given** a user who has Item/ExtendedRead but not Item/Configure on a job, **When** they export it, **Then** the export succeeds, but every secret value is left out of the bundle, the same as when they view `config.xml` today. The manifest and the export screen both say that secrets were left out.
3. **Given** a user who exports folder `games/arcade/` holding 312 jobs in nested folders, **When** some nested items are not visible to them, **Then** the bundle holds every item they can see, keeps the folder structure, and leaves out the rest without revealing that they exist.
4. **Given** a bundle and its passphrase, **When** a user with Item/Create on folder `sandbox/` uploads it there, **Then** they see one preview row per item marked **create**, **update** or **unchanged**, with a side-by-side configuration diff where secret values are masked (`••••`). The preview also lists missing plugins, credential IDs that do not exist on the target, and label expressions that match no node. Nothing changes until they press **Apply**.
5. **Given** a job `sandbox/ios-nightly` already exists with builds #1–#57, **When** a bundle holding a changed version of it is applied by a user with Item/Configure on that job, **Then** its configuration is replaced, builds #1–#57 remain, the next build is #58, and its workspace is untouched.
6. **Given** a bundle with five items where the fourth fails to load on the target, **When** the user applies it, **Then** none of the five items is created or changed. The user sees which item failed and why.
7. **Given** a wrong passphrase, **When** the user imports, **Then** the import stops before the preview with a "wrong passphrase" message, and nothing is staged for apply.
8. **Given** a script with a user's API token, **When** it uploads a bundle to a folder's import endpoint and asks to apply at once, **Then** the same permission checks, preview and apply rules run, and the script receives the result as structured data.

---

### User Story 2 - Promote from a linked source controller (pull) (Priority: P1)

A folder owner on the production controller links their folder once to the team's dev controller. The dev controller's administrator accepts the link once, choosing which source folders it may read from. From then on, a team lead on production opens the folder, chooses **Promote from… → dev-ci**, browses the allowed source items, picks jobs or folders, sees the preview, and applies. Build history on production is kept. Nobody types a passphrase or a secret.

**Why this priority**: This is the core of G1 and G7 (story 1, Corvane) and Meridian's ask: promotion without developers holding accounts on both controllers.

**Independent Test**: Link folder `payments/` on controller B to source A. On A, accept B and allow source folder `payments/`. On B, promote `payments/settlement-batch` from A. Check that the preview is correct, that apply keeps B's existing build #412, and that a secret changed on A now works on B.

**Acceptance Scenarios**:

1. **Given** a user with Item/Configure on folder `payments/` on the target, **When** they add a source named `dev-ci` with its root URL, **Then** the target fetches the source's public identity and shows its fingerprint so they can compare it with the one the source administrator sent them. The target also shows its own fingerprint, to be sent to the source administrator.
2. **Given** the source URL points to a login page, a redirect, or something that is not a Jenkins identity page, **When** the folder owner adds or tests the source, **Then** they see the HTTP status and a plain category ("not a Jenkins identity page", "redirected to another host", "connection refused", "TLS error", "timed out"). They do not see the body of the response.
3. **Given** a source administrator with Overall/Administer, **When** they accept the target controller by its fingerprint and choose which source folders it may pull from, **Then** the link is active for those folders only.
4. **Given** an active link, **When** a user with Item/Create on the target folder opens **Promote from… → dev-ci**, **Then** they can browse only the source items inside the allowed source folders.
5. **Given** the user picks items and confirms, **When** the pull completes, **Then** the pulled bundle goes through the same preview, permission checks and apply as an uploaded bundle (Story 1). Its secrets are readable only by the target controller.
6. **Given** the user picks a source item outside the folders the source administrator allowed for this target, **When** the pull is requested, **Then** the source refuses it, and the target tells the user the item is not shared with this controller.
7. **Given** a request to the source's pull or tree endpoint that is unsigned, carries an unknown or revoked signer, is older than 5 minutes, repeats a request already seen, or is addressed to a different source, **When** the source receives it, **Then** it refuses the request and returns no item data.

---

### User Story 3 - Protected folders and second-person approval (Priority: P2)

A release manager marks the `release/` folder as **protected**. Any import, pull or handoff that would create or change something inside `release/` becomes a **promotion request** instead of applying. A different user who holds Item/Configure on `release/` reviews the exact content and approves it. Only that approved content lands.

**Why this priority**: G5 (Ostrava). Needed for production adoption by regulated partners, but Stories 1 and 2 deliver value without it.

**Independent Test**: Mark `release/` protected. As user D, promote a job into `release/`. Check a request is created and nothing changed. Check D cannot approve it. As user L, approve it and check it lands with both D and L recorded. Change the job on the source after approval and check the change does not land without a new approval.

**Acceptance Scenarios**:

1. **Given** `release/` is protected, **When** user D imports, pulls or hands off anything that would create or change an item inside `release/` (including from a parent folder, or into a nested subfolder), **Then** nothing is applied, and a promotion request is created holding the source, the item list, the exact content and its preview.
2. **Given** an open request raised by D, **When** D tries to approve it, **Then** approval is refused, even if D holds Item/Configure on `release/`.
3. **Given** an open request, **When** user L (Item/Configure on `release/`, not D) approves it, **Then** exactly the content L reviewed is applied, and the item's history records D as requester and L as approver.
4. **Given** an open request from a linked source, **When** D presses **Refresh preview** after fixing something on the source, **Then** the request's content and preview are replaced with the newly pulled version and any prior approval is cleared.
5. **Given** an approved request whose source content has changed since approval, **When** it is about to be applied, **Then** it is not applied. It returns to **open** with the new content and preview and needs a fresh approval. The request shows a "source changed since approval" notice.
6. **Given** a request not approved within the configured expiry (default 7 days), **When** the expiry passes, **Then** the request becomes **expired** and can no longer be approved.
7. **Given** a user without Item/Configure on `release/`, **When** they try to mark it unprotected, change its promotion sources, or import a bundle that would change its protection or sources, **Then** they are refused. Bundles never carry or change a folder's protection flag or source links.

---

### User Story 4 - Promote to… from the source side (browser handoff) (Priority: P3)

A developer on the dev controller opens `signalling/interlock-tests` and chooses **Promote to… → prod-ci**. Their browser goes to the production controller, where they are signed in with their own account there. They land on a page that shows what is being promoted, the destination folder, and the preview. Nothing is created until they confirm on the production controller.

**Why this priority**: Convenience path for story 2 (Meridian). Stories 1 and 2 cover the same need, so it can ship later.

**Independent Test**: Link dev → prod. On dev, choose **Promote to… → prod-ci** on a job. Check the browser lands on prod's preview with the bundle loaded, signed in as the user's prod identity, and that nothing changes until **Apply** is pressed on prod. Check that a page on an unrelated site posting a bundle to prod's import endpoint creates or changes nothing.

**Acceptance Scenarios**:

1. **Given** a user on the source with Item/ExtendedRead on a job and a configured target, **When** they choose **Promote to… → prod-ci**, **Then** their browser lands on the target's handoff page for the chosen folder, with the bundle staged and the preview shown under their target session.
2. **Given** the user is not signed in on the target, **When** the handoff arrives, **Then** they are asked to sign in. After signing in they land on the same staged preview.
3. **Given** a staged handoff, **When** the user does not press **Apply** on the target (an action protected by the target's normal request-forgery checks), **Then** nothing is created, changed or requested on the target.
4. **Given** any web page (on another site, or on a source that the target does not know) sends a cross-site form POST to the target's import endpoint, **When** the request arrives, **Then** the target creates, changes and requests nothing, and does not apply even if `apply=true` is set.
5. **Given** the user has no account or no Item/Create on the destination folder on the target, **When** they land on the handoff page, **Then** they see a clear "you cannot import here" message, and they are offered the option of asking a target folder owner to pull the item via Story 2.

---

### User Story 5 - Promotion history and audit (Priority: P3)

Anyone who can see an item can see a **Promotion history** page for it: who imported it, when, from which source or uploaded file, and for requests who requested and who approved. Users who can view the item's configuration can also see the manifest and the configuration diff. Audit plugins can record every import.

**Why this priority**: G6 and compliance needs (Meridian, regulated). Cheap once Stories 1–3 exist.

**Independent Test**: Apply an upload and an approved request on the same job. Check two history entries with correct users, sources and approvers. Check that a user with only Item/Read sees the entries but not the diff.

**Acceptance Scenarios**:

1. **Given** an applied import, **When** a user with Item/Read opens the item's Promotion history, **Then** they see the importing user, time, source (link name or uploaded file fingerprint) and, for requests, requester and approver.
2. **Given** the same entry, **When** the user lacks Item/ExtendedRead, **Then** the manifest and configuration diff are hidden.
3. **Given** an audit plugin listening for imports, **When** an import is applied, **Then** it is notified with the item, the acting user(s) and the source.

---

### Edge Cases

- **Paths that escape the destination folder**: A bundle entry or manifest path with `..`, an absolute path, a backslash or drive letter, a symbolic link, or a name Jenkins does not allow is rejected before preview. Nothing from the bundle is written outside the import's staging area or outside the destination folder.
- **Oversized or compressed-bomb bundles**: A bundle larger than the configured maximum (default 200 MB), or one that expands to more than 10 times that size or holds more than 10,000 entries, is rejected before anything is staged.
- **Items that are neither jobs nor folders, or types not installed on the target**: The preview shows them as "cannot import: missing plugin X". Apply stays disabled while any item cannot be loaded. The import is all-or-nothing.
- **Plugin older on the target than on the source**: This is shown as a warning, and apply remains possible (see Assumptions).
- **Existing item of a different type at the same path** (e.g. a folder where the bundle has a job): The row shows "conflict: type differs", and apply is blocked for the whole import.
- **Bundle includes an item the importing user cannot update**: The row shows "no permission to update". Apply is blocked for the whole import, and no partial import happens.
- **Two imports touching the same item at the same time**: The second apply waits or fails with "item is being changed by another import". It never interleaves.
- **Controller restart during apply**: On startup, any half-applied import is restored from the pre-import copy, and the user's history shows the import as failed.
- **Source link with changed identity** (source re-keyed or impersonated): The pull fails with "source identity changed". The folder owner must re-confirm the new fingerprint.
- **Trusted target revoked on the source**: Pulls fail at once. Open requests from that source cannot refresh or be applied. They show "source link revoked".
- **Source item renamed or deleted after a request was raised**: Applying an approved request whose items no longer exist on the source fails the request with a clear reason. Nothing is applied.
- **Requester loses permission before approval**: Approval still requires the approver's permissions on every item touched. The requester's lost permissions are recorded but do not block an approver who has them.
- **Approver is the same person under a second account or API token**: Approval is refused when the approving user ID matches the requester, whatever authentication method is used.
- **Passphrase in URLs**: Passphrases are never accepted in a URL query string, so they do not land in access logs, browser history or proxy logs.
- **Folder with nested protected subfolder**: Importing into the parent creates a request for the protected part only if any touched item is inside the protected subfolder. In that case the whole import becomes a single request, so nothing is split.
- **Bundle from an untrusted origin modifies folder-level settings**: Folder updates replace views and folder settings. They never change promotion sources, the protected flag, or folder-level permission settings, unless the importer has the permission those settings already require.

## Requirements *(mandatory)*

### Functional Requirements

#### Bundles and export

- **FR-001**: The system MUST produce a bundle as a single portable file holding, for each exported item, its configuration at the item's relative path; for folders, the folder's own configuration and every nested item included; and a manifest listing item paths and types, the source controller's root URL and identity fingerprint, the exporting user, the export time, the plugin versions the configurations reference, and whether secrets are included.
- **FR-002**: Users MUST be able to export a job or folder from the item's side panel, through the remote API, and through the CLI. Export requires Item/ExtendedRead on each item included. A folder export includes only the nested items the user can see, and does not disclose the names of the others.
- **FR-003**: The system MUST include secret values in a bundle only for items on which the exporting user holds Item/Configure. For items where the user holds only Item/ExtendedRead, secret values MUST be left out, the same way they are hidden from that user when reading `config.xml` today. The manifest MUST record, per item, whether its secrets are included.
- **FR-004**: Included secret values MUST be encrypted in the bundle under a key derived from a passphrase chosen by the exporting user, using authenticated encryption and a deliberately slow key-derivation step (PRD: AES-256-GCM, PBKDF2-HMAC-SHA256, 600,000 iterations). Passphrases MUST have at least 12 characters, MUST only be accepted in the request body (form field, CLI input or stdin), and MUST NOT be logged, stored or echoed.
- **FR-005**: The bundle format, including the secrets section, MUST be documented so operators can inspect and diff bundles with their own tools. The CLI MUST provide `bundle-inspect`, which shows the manifest and configurations of a local bundle file and shows secrets as masked unless the passphrase is given.
- **FR-006**: References to credentials by ID MUST NOT be exported as credentials. The preview MUST list referenced credential IDs that do not exist on the target where the item will land.

#### Import, preview and apply

- **FR-007**: Users MUST be able to import a bundle into a folder from the folder's page (and into the root, for users with Overall/Administer), through the remote API, and through the CLI. Items land under the folder the import is run on, keeping their relative paths.
- **FR-008**: The system MUST reject a bundle before staging if any path is absolute, contains parent-directory segments, backslashes or drive letters, is a link, or is not a legal item name, or if the bundle exceeds the configured size, expanded-size or entry-count limits.
- **FR-009**: Before any change, the system MUST show a preview with one row per item: **create**, **update**, **unchanged**, or a blocking reason (missing plugin, type conflict, no permission). Each row shows a side-by-side configuration diff with secret values masked, missing plugins, plugin version differences, missing credential IDs, and label expressions that match no node.
- **FR-010**: Import permissions MUST match doing the same change by hand (G4):
  - Creating an item requires Item/Create on its direct parent folder.
  - Updating an existing job or folder requires Item/Configure on that item.
  - Changing a folder's views requires the permission that change needs in the UI.
  - Every check is made for the user who presses Apply, or for the approver when a request is applied.
- **FR-011**: Pressing **Apply** MUST re-check permissions and apply all items or none. If any item fails, items already written MUST be restored to their pre-import state, including after a controller restart during apply.
- **FR-012**: When an item already exists at the same path and type, apply MUST replace its configuration in place and keep its build history, next build number and workspace. Items on the target not in the bundle MUST be left alone.
- **FR-013**: When a bundle updates an existing folder, the folder's views and folder-level settings MUST be updated. Its promotion sources and protected flag MUST NOT be changed by any import.
- **FR-014**: The API MUST allow a script authenticated with a user's API token to preview and apply in one call. The same permission, protected-folder and validation rules apply, and the result is returned as structured data.
- **FR-015**: Staged bundles MUST be deleted after apply, after cancel, or after the configured staging retention (default 24 hours). Only the user who staged a bundle (or an administrator) can view or apply it.

#### Linked controllers and pulls

- **FR-016**: A user with Item/Configure on a folder MUST be able to add, edit, remove and test source controllers for that folder, giving a name and root URL. The system fetches the source's public identity and shows its fingerprint for comparison, and shows the target's own fingerprint for the source administrator.
- **FR-017**: The identity fetch and the **Test connection** check MUST:
  - use the controller's configured proxy settings;
  - follow redirects only to the same host and scheme, and refuse to downgrade from HTTPS to HTTP;
  - refuse to connect to loopback, link-local and cloud-metadata addresses, unless an administrator has explicitly allowed them;
  - on failure, report only the HTTP status and a failure category, never the response body.
- **FR-018**: A source administrator (Overall/Administer on the source) MUST be able to accept a target controller by its fingerprint, choose the source folders that target may browse and pull from, and later edit or revoke that trust. No other administrator action is needed for teams to promote (G7).
- **FR-019**: On a folder with an active link, users with Item/Create on that folder MUST be able to browse the source's items inside the source folders shared with this target, and pick jobs or folders to pull.
- **FR-020**: Every request from target to source (browse or pull) MUST be signed with the target's identity. The signature covers the target identity, the source's root URL, a unique request ID, the timestamp, the operation and the requested items. The source MUST refuse requests that:
  - are unsigned or carry an unknown or revoked signer;
  - are older than 5 minutes;
  - repeat a request ID it has already seen;
  - are addressed to another source;
  - ask for items outside the folders shared with that target.
- **FR-021**: The source MUST answer a verified pull with a bundle of the requested items inside the shared folders, including secrets encrypted so that only the requesting target controller can decrypt them. The target MUST then run the bundle through the same preview, permission checks and apply as an uploaded bundle (FR-009 to FR-013). Nobody types a passphrase for pulls.
- **FR-022**: The pull MUST NOT depend on any user's account on the source. What a target may read is decided only by the source administrator's sharing choice (FR-018). What lands on the target is decided only by the target user's permissions there (FR-010).

#### Promote to… (browser handoff)

- **FR-023**: On a source, users with Item/ExtendedRead on an item MUST be able to choose **Promote to… → <target>** for targets configured on the source. Their browser then goes to the target's handoff page for the chosen folder, with the bundle staged (secrets encrypted to the target's identity, and included only per FR-003).
- **FR-024**: A handoff MUST NOT create, change, or raise a request for anything on the target until the user presses **Apply** on a target page. That action is protected by the target's normal request-forgery checks and runs under the user's target session. The import endpoint MUST NOT be exempt from those checks. Cross-site POSTs MUST at most stage a bundle that only the signed-in user can see, and MUST never apply it.
- **FR-025**: The target MUST accept a handoff only when the bundle is signed by a source controller that some folder on the target has linked (FR-016). Other handoffs are refused.

#### Protected folders and promotion requests

- **FR-026**: A user with Item/Configure on a folder MUST be able to mark it protected or unprotected. The change is recorded in the folder's history.
- **FR-027**: Any import, pull or handoff that would create or change an item inside a protected folder (at any depth, whatever folder the import was started from) MUST NOT apply. It MUST instead create one promotion request holding the requester, the source, the item list, the exact content to apply (with secrets kept encrypted to the target), a fingerprint of that content, and its preview.
- **FR-028**: A request MUST be approvable only by a user who is not the requester and who holds Item/Configure on the protected folder and every permission FR-010 requires for the items touched. Approval applies the request immediately, under the approver's permissions.
- **FR-029**: An approved request MUST apply exactly the content whose fingerprint was approved. If the request came from a linked source, the system checks the source's current version at apply time. If it differs, the system MUST NOT apply. The request returns to **open** with the new content and preview, the previous approval is cleared, and a "source changed since approval" notice is shown.
- **FR-030**: The requester MUST be able to press **Refresh preview** on an open request to re-pull from the source. This replaces the content and preview, keeps the request ID, and clears any existing approval.
- **FR-031**: Requests not approved within the configured expiry (default 7 days) MUST become **expired**. A request's life is: open → approved → applying → applied, failed or expired. A request can also be withdrawn by its requester while open.
- **FR-032**: Users with Item/Read on a protected folder MUST be able to list its requests. Users with Item/ExtendedRead on it MUST be able to see their previews. The CLI MUST offer `list-promotion-requests` and `approve-promotion-request`.

#### History, settings and observability

- **FR-033**: Every created or updated item MUST get a Promotion history entry recording the importing user, time, source (link name or uploaded-file fingerprint), the manifest, the preview diff, and for requests the requester and approver. Entry metadata is visible with Item/Read. The manifest and diff are visible only with Item/ExtendedRead.
- **FR-034**: The system MUST notify registered listeners (an extension point for audit plugins) for every applied, failed, requested, approved and expired import.
- **FR-035**: Administrators MUST be able to set the maximum bundle size (default 200 MB), the staging retention (default 24 hours) and the request expiry (default 7 days). Administrators MUST be able to view and revoke trusted targets.
- **FR-036**: The system MUST count bundles exported, imports (create/update split), pulls, requests opened/approved/expired, and preview-to-apply time. It MUST also log signature verification and import steps at a detailed level. Logs MUST NOT contain secret values or passphrases.
- **FR-037**: Promotion actions MUST appear only to users who hold the permissions above. No feature flag is needed.

### Key Entities *(include if feature involves data)*

- **Bundle**: A portable file holding one or more items' configurations in their relative folder structure, a manifest, and optionally an encrypted secrets section (encrypted under a passphrase, or to a specific target controller's identity).
- **Manifest**: Metadata describing a bundle: item paths and types, source URL and identity fingerprint, exporter, export time, plugin versions referenced, and per-item "secrets included" flags.
- **Source link** (target side, per folder): name, source root URL, the source's identity fingerprint and public key, as confirmed by the folder owner.
- **Trusted target** (source side, controller-wide): name, identity fingerprint and public key, the shared source folders, who accepted it and when, and a revoked flag.
- **Staged import**: A bundle unpacked for preview, owned by one user, holding the destination folder, the preview and a content fingerprint. It expires after the staging retention.
- **Promotion request**: id, protected destination folder, source (link name or uploaded-file fingerprint), item list, content and content fingerprint, preview, requester, approver, state (open, approved, applying, applied, failed, expired, withdrawn), and timestamps.
- **Promotion history entry**: Per item: action (create/update), acting user, approver if any, source, manifest, preview diff, time and outcome.
- **Promotion folder settings**: Per folder: list of source links and the protected flag. Never changed by an import.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead promotes a single job from a linked source into an unprotected folder, from opening the folder to the change applied, in under 2 minutes (median across the design-partner test sessions).
- **SC-002**: 100% of stored secrets in items the exporter may configure work on the target after an export/import or pull, with no secret re-typed.
- **SC-003**: Updating an existing job through a bundle or pull keeps 100% of its build records and its next build number in every acceptance test.
- **SC-004**: A 312-job nested-folder bundle (Tessellate scenario) previews in under 1 minute and applies in under 5 minutes on a standard controller. A forced failure on any item leaves the target exactly as it was before.
- **SC-005**: In security acceptance tests, 0 cases where a user gains through bundles or promotion an outcome they could not reach by hand: no secret readable without Item/Configure, no item changed without Item/Configure, no item created without Item/Create, no source item read outside the folders shared with that target, no change applied from a cross-site request, and no protected-folder change applied without a second person approving that exact content.
- **SC-006**: Support tickets tagged `secrets/lost-after-copy` drop by 80% within two quarters of the LTS release. Tickets tagged `config/migration` drop by 50% in the same period.
- **SC-007**: 100% of applied imports have a Promotion history entry naming the acting user (and approver, where there is one).
- **SC-008**: After the one-time link acceptance, teams complete promotions with no further administrator involvement in at least 90% of promotions across design partners.

## Assumptions

- **Plugin version differences** (PRD open question 2): An older plugin version on the target is a warning, not a block. A missing plugin, or a type that cannot be loaded, blocks apply.
- **Next build number on create** (PRD open question 1): Bundles do not carry the build number. Newly created items start at build #1, and updated items keep their own number.
- **Naming** (PRD open question 3): The spec uses "Promote from…/Promote to…"; final labels follow the 15 Jan user test and do not change behaviour.
- **Large exports** (PRD open question 4): Large exports and imports must not need memory proportional to bundle size. Streaming is the expected approach, and the planning phase decides how.
- **Secrets for ExtendedRead exporters**: These users get bundles without secrets (FR-003). This keeps today's rule that only users who can configure an item can get its secrets. Teams that need secrets to travel ask someone with Item/Configure to export, or use a pull, where the source administrator's sharing choice authorises it.
- **Pull sharing scope**: Source administrators share specific folders with each target. Sharing the whole controller is allowed, but it must be an explicit choice, and it is not the default.
- **Identity**: The existing controller instance identity key pair is reused for signing pulls and handoffs and for encrypting secrets to a target.
- **Passphrase strength**: A 12-character minimum is a reasonable default for bundle files that may be stored on shared drives.
- **Expanded-size and entry limits**: These limits (10× the bundle limit, 10,000 entries) are reasonable defaults that cover the 312-job Tessellate case with ample margin.
- **Same-host redirects**: Allowing redirects to the same host covers reverse-proxy context-path redirects. SSO login redirects to other hosts are reported as "redirected to another host", which tells the owner their URL is wrong just as clearly as the PRD's 2 KB body would.
- **Scope**: The out-of-scope items are those the PRD lists as non-goals: build records, artifacts, workspaces, agents, clouds, global configuration, credentials stores, plugin installation, two-way sync, and conversion to Job DSL or JCasC.
- **Constitution**: The project constitution file is an unfilled template, so no project-specific principles beyond Jenkins' existing security model were applied.

## Deviations from the PRD

These are decisions taken in place of a clarification round. Each one keeps the PRD's goals and closes a gap in the PRD's mechanism.

1. **Secrets on export (PRD FR-2/FR-3)**: The PRD exports decrypted secrets to anyone with Item/ExtendedRead. Today, Jenkins hides secret values in `config.xml` from users without Item/Configure. On partner controllers, developers hold ExtendedRead across several teams' folders, so the PRD rule would let them extract other teams' production secrets. **Decision**: secrets are included only for items the exporter can configure (FR-003).
2. **Import of existing items (PRD §8)**: The PRD requires only Item/Create on the destination for create *and* update. By hand, updating needs Item/Configure on the item (G4). **Decision**: FR-010.
3. **Pulls run as SYSTEM with no scope (PRD FR-12, §6.2 step 4)**: Any user with Item/Create on any folder on a trusted target could pull any item on the source, with its secrets, and browse its whole tree. **Decision**: source administrators share specific folders per target (FR-018, FR-020, FR-022). Pulls still do not need user accounts on the source, which preserves Meridian's ask.
4. **Crumb exclusion for `/promotion/import` (PRD FR-13)**: With the exclusion, any web page a signed-in user visits could import attacker-chosen jobs into folders that user can write to, and with `apply=true` apply them at once. That breaks G6. **Decision**: cross-site POSTs can only stage a bundle. Apply always needs a forgery-protected action on the target (FR-024, FR-025).
5. **Re-pull after approval (PRD FR-16)**: Landing the latest source version after approval means the approver did not see what lands, and the requester could change the job after approval. That breaks G5. **Decision**: an approval is tied to the approved content's fingerprint. Changed content returns the request for re-approval (FR-029). Refresh clears approval (FR-030).
6. **Identity fetch follows any redirect and shows 2 KB of the response (PRD FR-9)**: Folder owners are not administrators. This would let them make the controller fetch internal addresses and read the responses. **Decision**: FR-017.
7. **Passphrase in the query string (PRD §9)**: This would leak the passphrase into logs and history. **Decision**: body only (FR-004).
8. **Signature contents (PRD §6.2)**: Signing only timestamp and item list allows replay and redirection to another source within the 5-minute window. **Decision**: also sign the target identity, the source audience, a unique request ID and the operation, and reject replays (FR-020).
9. **Folder updates (PRD FR-7)**: Replacing a folder's full configuration could switch off protection or add sources. **Decision**: FR-013.
10. **History visibility (PRD §8)**: The preview diff is configuration content, which needs ExtendedRead today. **Decision**: FR-033.
11. **Protected scope**: "Imports into a protected folder" is defined by where items land, not where the import starts, so that importing from a parent folder cannot bypass protection (FR-027).
