# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Job Bundles & Controller-to-Controller Promotion' (v1.4): let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from its dev controller to production in one step without a Jenkins administrator copying `config.xml` files by hand."

## Specification Notes *(decisions taken while writing this spec)*

No one was available to answer questions, so every open point was decided here and recorded in **Assumptions**. In several places this spec intentionally **departs from the PRD's proposed design** because the design as written would contradict the PRD's own goals G4 ("imports follow the same permissions as doing it by hand"), G5 ("a second pair of eyes") and G6 ("every import is a deliberate act by a known user"). Each departure is listed in the table below so the product owner can review it. The intent of every user story is kept.

| # | PRD text | Problem found | Decision in this spec |
|---|----------|---------------|-----------------------|
| D1 | FR-2 / §8: export (with secrets decrypted into the bundle) needs only Item/ExtendedRead | Today, users with ExtendedRead but without Item/Configure get `config.xml` with secret values **masked**. Letting them export a bundle and open it with a passphrase they chose would hand them every stored secret in plain text. The Developer persona holds ExtendedRead on several teams' folders on production, so they could read other teams' production secrets. | Export stays available with ExtendedRead, but secret values are included **only for items where the exporter holds Item/Configure**. For other items, secrets are left out (blank) and the bundle and preview say so (FR-004, FR-005). |
| D2 | FR-12 / §6.2 step 4: the source exports pulled items "as the system", for any item a trusted controller asks for | Any user with Item/Create on any folder of the target could pull any job (and its secrets) from the source, including other teams' jobs they could never see. That is a new power, not "what a user could already do" (G4). | Each trust is **scoped by the source administrator**: which source folders may be pulled, and into which target folders. Pulls and tree listings outside the scope are refused (FR-018 – FR-021). |
| D3 | FR-13: `/promotion/import` is registered as a CSRF crumb exclusion so a browser on another site can POST to it | Any web page a signed-in user visits could then import (and, with `apply=true`, apply) jobs in that user's name. Jobs can run arbitrary build steps, so this is a direct path to code execution, and it breaks G6. | No crumb exclusion. The cross-controller handoff may only **stage** a bundle and show the preview; nothing is applied until the user clicks **Apply** on the target's own page, which is CSRF-protected. Script use keeps working with API tokens, which already do not need a crumb (FR-024). |
| D4 | FR-9: the source-URL check follows redirects and shows the first 2 KB of whatever the server returned | A folder owner (not an administrator) could make the controller fetch internal-only addresses (cloud metadata services, admin consoles) and read the responses on the form. | The check still follows redirects and reports the HTTP status, final URL and a plain-language reason, but does **not** echo the response body. Fetches to loopback, link-local and other non-routable addresses are refused unless an administrator allows them (FR-016). |
| D5 | FR-16: an approved request re-pulls from the source at apply time; "the approval stays valid as long as the list of items is the same" | The approver approves one version and a different, unseen version lands. The requester (or anyone who can change the job on the dev controller) can change it after approval, which defeats the second pair of eyes (G5). | Approval is bound to the **exact content** that was approved. At apply time the items are re-pulled; if the content differs in any way, nothing is applied and the request returns to **open** with a fresh preview that needs a new approval (FR-030, FR-031). |
| D6 | §8: importing (create **or update**) needs only Item/Create on the destination folder | Updating an existing job by hand requires Item/Configure on that job. Item/Create alone would let a user rewrite jobs they cannot configure (G4). | Creating items needs Item/Create on the parent folder; updating an existing item (job or folder) needs Item/Configure on that item. The preview shows which rows the user cannot apply (FR-009). |
| D7 | §9: passphrase may be sent as a query parameter on `GET …/export` | Passphrases in URLs end up in proxy and access logs and browser history. | The passphrase is accepted only in the request body or an interactive prompt, never in the URL (FR-003). |
| D8 | FR-18 / §8: Promotion history (including the configuration diff) is visible with Item/Read | Users with only Item/Read cannot see a job's configuration today. | History entries are visible with Item/Read; the configuration diff and manifest inside them need Item/ExtendedRead (FR-036). |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and import a bundle with a preview (Priority: P1)

A developer exports `mobile/ios-nightly` from the production controller as a single bundle file, protected with a passphrase they type in. On the dev controller they import it into `sandbox/`, enter the passphrase once, and see a preview: one row per item (create, update or unchanged), a side-by-side configuration diff with secret values masked, plus warnings for missing plugins, unknown credential IDs and label expressions that match no node. They click **Apply** and the job appears under `sandbox/mobile/ios-nightly` (or `sandbox/ios-nightly`, depending on what they exported), with the secrets they were allowed to carry working on the new controller.

**Why this priority**: This is the foundation for everything else: the bundle format, portable secrets, the preview and the apply step. On its own it already replaces the `get-job | create-job` scripts and the re-typing of secrets (G2), and supports backup and migration (Tessellate).

**Independent Test**: On two independent controllers, export a job containing a password-parameter default and an SCM password, import it on the other controller with the passphrase, apply, and run a build that uses both secrets successfully without anyone re-entering them.

**Acceptance Scenarios**:

1. **Given** a user with Item/ExtendedRead and Item/Configure on a job, **When** they export it with a passphrase, **Then** they receive one bundle file containing the job's configuration, a manifest (item paths and types, source controller URL and identity fingerprint, exporting user, export time, referenced plugin versions) and its secret values protected by the passphrase.
2. **Given** a user with Item/ExtendedRead but **not** Item/Configure on a job, **When** they export it, **Then** the export succeeds, the bundle contains no secret values for that job, and both the export confirmation and the manifest list which secrets were left out.
3. **Given** a bundle and its passphrase, **When** a user with Item/Create on `sandbox/` imports it there, **Then** they see a preview and nothing on the controller has changed yet.
4. **Given** the preview, **When** the user clicks **Apply**, **Then** the job is created under `sandbox/` keeping its relative path, its secrets are stored encrypted with the target controller's own key, and a Promotion history entry records the user and the uploaded file.
5. **Given** a wrong passphrase, **When** the user imports, **Then** the import is refused with a clear "passphrase does not match this bundle" message and nothing is staged.
6. **Given** a bundle whose configuration references plugins, credential IDs or labels that do not exist on the target, **When** the preview is shown, **Then** each missing plugin (with the version the source had), each missing credential ID and each label expression that matches no node is listed as a warning.

---

### User Story 2 - Update an existing job in place, keeping history (Priority: P1)

Ivo's release lead imports a newer version of `payments/settlement-batch` onto production, where the job already exists with build #412. The preview shows the row as **update** with a three-line diff and "1 secret updated". After **Apply**, the job's configuration is the bundle's, and builds #1–#412, the next build number and the workspace are unchanged.

**Why this priority**: G3. Losing build history on every copy is the main complaint about the Job Import plugin. Without in-place update, promotion is not usable for production.

**Independent Test**: Run several builds of a job on controller B, import a modified bundle of the same job, apply, and check that the configuration changed while the build records, next build number and workspace are intact.

**Acceptance Scenarios**:

1. **Given** an existing job with builds, **When** a user with Item/Configure on that job applies a bundle containing it, **Then** its configuration is replaced and its build records, next build number and workspace are kept.
2. **Given** an existing folder, **When** a bundle containing that folder is applied by a user with Item/Configure on it, **Then** the folder's own settings (views, properties, folder-level settings) and its items in the bundle are updated, and items on the target that are not in the bundle are left alone.
3. **Given** a user with Item/Create on the folder but without Item/Configure on an existing job in the bundle, **When** they preview, **Then** that row is marked "you cannot update this item" and **Apply** is disabled for the whole import until the row is removed or a user with the right permission applies it.
4. **Given** a bundle of 20 items where item 14 fails to load on the target, **When** the user applies, **Then** no item is changed: the 13 already written are restored exactly as they were, and the user sees which item failed and why.
5. **Given** an item whose bundle content is identical to the target, **When** previewing, **Then** the row is **unchanged** and applying does not touch it or add a history entry for it.

---

### User Story 3 - Promote from a linked dev controller in one step (Priority: P2)

A source controller (`dev-ci`) is linked once: the folder owner of `payments/` on production adds `dev-ci` as a source and compares fingerprints with the dev administrator; the dev administrator accepts production as a trusted controller, scoped to dev's `payments/` folder pulling into production's `payments/` folder. From then on, the release lead on production chooses **Promote from… → dev-ci**, browses dev's `payments/` tree, picks `settlement-batch`, sees the preview and clicks **Apply**, with no passphrase, no account on dev, and no administrator ticket.

**Why this priority**: G1 and G7, and Meridian's requirement that developers need not hold accounts on both controllers. It builds on Stories 1 and 2.

**Independent Test**: Link two controllers with a scoped trust, promote a job from the source's allowed folder into the allowed target folder in under two minutes, and confirm that items outside the scope can be neither listed nor pulled.

**Acceptance Scenarios**:

1. **Given** a folder owner (Item/Configure on the folder), **When** they add a source by name and root URL, **Then** the target fetches the source's identity, shows its fingerprint for comparison, and shows the target's own fingerprint to send to the source administrator.
2. **Given** the source URL leads to a login page, wrong context path or unreachable host, **When** the owner saves or clicks **Test connection**, **Then** they see the HTTP status, final URL after redirects and a plain-language reason ("this looks like a sign-in page", "no Jenkins identity found at this address", "host not reachable"), but not the response body.
3. **Given** the source administrator accepts the target's fingerprint with scope "source `payments/` → target `payments/`", **When** a user with Item/Create on target `payments/` opens **Promote from… → dev-ci**, **Then** they can browse only source `payments/` and its contents.
4. **Given** that link, **When** a user on the target tries to pull `signalling/interlock-tests` from the source, or pull into target `mobile/`, **Then** the source refuses and the target shows "not covered by the trust granted by dev-ci".
5. **Given** a pulled bundle, **When** it reaches the target, **Then** its secrets are readable only by the target controller, are stored with the target's own key, and the same preview and apply as Story 1 is used.
6. **Given** a captured pull request, **When** it is replayed to the source later or by another party, **Then** the source refuses it.
7. **Given** a link, **When** the source administrator revokes the trust, **Then** subsequent tree listings and pulls from that target are refused immediately.

---

### User Story 4 - Protected folders and second-person approval (Priority: P2)

Jonas marks `release/` as protected. A developer's import or promotion into `release/` (or anything under it) creates a **promotion request** instead of changing anything. The next morning a team member who holds Item/Configure on `release/`, and is not the requester, reviews the preview and clicks **Approve**. The approved content lands; if the job on the source changed overnight, the request reopens with a new preview instead of landing something nobody reviewed.

**Why this priority**: G5, and the most common requirement from regulated design partners. Depends on Stories 1–3.

**Independent Test**: Mark a folder protected; as user A import into it and confirm a request is created and nothing changed; as user A try to approve (refused); as user B with Item/Configure approve and confirm the exact previewed content landed and history shows both users.

**Acceptance Scenarios**:

1. **Given** a protected folder, **When** any user imports or promotes into it or any folder below it, by UI, API or CLI, including with `apply=true`, **Then** a promotion request is created holding the source, the item list, the requester and the preview, and no item changes.
2. **Given** an import into a parent folder whose bundle would write items inside a protected subfolder, **When** the user previews, **Then** the import as a whole becomes a promotion request for that protected folder.
3. **Given** an open request, **When** the requester tries to approve it, **Then** they are refused, even if they hold Item/Configure.
4. **Given** an open request, **When** a different user with Item/Configure on the protected folder approves it, **Then** the request is applied and the history entry records requester and approver.
5. **Given** an approved request from a linked source, **When** it is applied and the re-pulled content is identical to what was approved, **Then** it lands; **When** the content differs in any way, **Then** nothing is applied and the request returns to **open** with the new preview and the earlier approval cleared.
6. **Given** an open request, **When** the requester clicks **Refresh preview**, **Then** the items are re-pulled, the preview is replaced and any approval is cleared.
7. **Given** a request not approved within the configured expiry (default 7 days), **When** the expiry passes, **Then** it becomes **expired** and can no longer be approved.

---

### User Story 5 - Promote to… from the source side (browser handoff) (Priority: P3)

A developer on the dev controller opens `signalling/interlock-tests` and chooses **Promote to… → prod-ci**. Their browser is taken to the production controller, where they are signed in with their own production session (or asked to sign in), and they see the preview of that job in the chosen folder. Nothing changes on production until they click **Apply** there (or a request is created, for protected folders).

**Why this priority**: A convenience path for the same outcome as Story 3; the pull flow already covers Meridian's main need.

**Independent Test**: From the source page, trigger **Promote to…**, land on the target's preview while signed in, confirm nothing was applied, click Apply, confirm it lands and history shows the target user.

**Acceptance Scenarios**:

1. **Given** a user signed in on both controllers, **When** they choose **Promote to… → prod-ci**, **Then** they land on prod's preview page with the bundle staged and nothing applied.
2. **Given** a third-party web page that submits a bundle to the target's import address in a signed-in user's browser, **When** it does so (with or without `apply=true`), **Then** nothing is applied and no promotion request is created in that user's name; at most a staged preview awaits the user's explicit action, and it expires with the normal staging retention.
3. **Given** the landing page, **When** the user clicks **Apply**, **Then** the normal permission checks and protected-folder rules apply.

---

### User Story 6 - Scripted import and folder-level migration (Priority: P3)

Corvane's release tool calls the import endpoint with a bundle, the passphrase and `apply=true` using a user's API token after a change ticket is approved. Ruth exports the whole `games/arcade/` folder (312 jobs, nested folders) and imports it onto a new controller with the CLI.

**Why this priority**: Automation and bulk migration reuse Stories 1–2; they add the API/CLI surface and scale requirements.

**Independent Test**: Run CLI export of a folder with 300+ jobs and CLI import with apply on a fresh controller; run the HTTP import with `apply=true` using an API token; both succeed and history shows the token's user.

**Acceptance Scenarios**:

1. **Given** a valid API token for a user with the needed permissions, **When** a script imports with `apply=true`, **Then** the preview is computed and applied in one call and the result lists each item and its outcome.
2. **Given** the same call into a protected folder, **When** it runs, **Then** a promotion request is created and its identifier returned instead of applying.
3. **Given** a folder with 312 jobs and nested folders, **When** exported and imported, **Then** all items the exporter can see are carried with their relative paths, and items they cannot see are not mentioned in the bundle.
4. **Given** the CLI, **When** users run `export-bundle`, `import-bundle`, `bundle-inspect`, `list-promotion-requests` and `approve-promotion-request`, **Then** each enforces the same permissions as the UI and `bundle-inspect` shows the manifest and item list without revealing secrets unless the passphrase is supplied.

---

### Edge Cases

- **Path tricks in a bundle**: entries with `..`, absolute paths, links, duplicate names or names Jenkins would reject are refused as a whole bundle before anything is staged.
- **Oversized or zip-bomb bundles**: bundles above the maximum size (default 200 MB), or whose unpacked size or entry count exceeds safe limits, are refused with a clear message.
- **Bundle tampering**: changing any item or the manifest after export is detected (integrity check fails) and the import is refused.
- **Name collision with a different type**: a bundle item is a job but the target has a folder with that name (or vice versa) → the row is marked as a conflict and the import cannot be applied.
- **Existing item the user cannot see**: if the target has an item at a bundle path that the importing user cannot see, the import is refused for that row without revealing what is there (same behaviour as creating an item by hand with a taken name).
- **Imported configuration with security-sensitive settings** (e.g. per-item authorization properties): treated the same as creating or updating the item by hand through its configuration; no extra power is granted.
- **Source unreachable or link revoked while a request is waiting**: applying the approved request fails, the request becomes **failed** with the reason, nothing changes, and the requester can raise a new request.
- **Item renamed or deleted on the source** after a request was raised: the re-pull fails; the request becomes **failed**.
- **Concurrent imports or edits** to the same item during apply: the second apply waits or fails cleanly; the atomic restore never overwrites a newer change made by someone else outside the import without reporting it.
- **Controller restart during apply**: on startup, an interrupted apply is rolled back from the kept pre-import copy and reported in the item's history.
- **Clock skew** between linked controllers greater than the 5-minute window: pulls are refused with an explanatory message naming clock skew as a likely cause.
- **Source identity key changes** (controller rebuilt): the fingerprint no longer matches; pulls stop and the folder owner and source administrator must re-link.
- **Approver loses permission** between approval and apply: apply checks permissions at apply time and fails if the approver no longer holds Item/Configure.
- **Protected flag removed while requests are open**: open requests stay as requests and still need approval; they are not silently applied.
- **Missing plugins on the target**: preview warns; if the target cannot load an item because of a missing plugin, apply fails for the whole import (atomic) and says which plugin.

## Requirements *(mandatory)*

### Functional Requirements

**Bundles and export**

- **FR-001**: The system MUST produce a bundle as a single file containing, for each exported item, its configuration at its relative path; for folders, the folder's own configuration and every nested item included; and a manifest listing item paths and types, the source controller's root URL and identity fingerprint, the exporting user, the export time, the plugin versions referenced, and which secrets were omitted.
- **FR-002**: Users MUST be able to export any job or folder from its page, from the HTTP API and from the CLI (`export-bundle`) when they hold Item/ExtendedRead on it. A folder export MUST include only the nested items on which the user holds Item/ExtendedRead; other items MUST NOT appear in the bundle or its manifest.
- **FR-003**: Export MUST require a passphrase supplied interactively or in the request body; the system MUST NOT accept a passphrase in a URL and MUST NOT write passphrases to logs, history or staging.
- **FR-004**: Secret values MUST be included in a bundle only for items on which the exporting user holds Item/Configure. Those values MUST be protected with a key derived from the passphrase using a memory/compute-hard key derivation and authenticated encryption (the PRD's AES-256-GCM with PBKDF2-HMAC-SHA256 at 600,000 iterations is the minimum).
- **FR-005**: For items where secrets were omitted (FR-004), the bundle and the export confirmation MUST say which fields were left out, and the import preview MUST flag them as "secret not included – will be empty" (or "kept from the existing item" on update, see FR-012).
- **FR-006**: Credentials referenced by ID MUST NOT be exported; the preview MUST list referenced credential IDs that do not resolve on the target in the destination's context.
- **FR-007**: The bundle MUST carry an integrity check covering the manifest and every entry, so that any modification after export is detected on import. The bundle format, including the secrets section, MUST be documented so that operations teams can inspect and diff bundles with their own tools; `bundle-inspect` MUST show contents without secrets unless given the passphrase.

**Import, preview and apply**

- **FR-008**: Users MUST be able to import a bundle into any folder (and into the root, for administrators) from the folder page, the HTTP API (multipart bundle + passphrase, optional `apply=true`) and the CLI (`import-bundle`). Items MUST be placed under the folder the import runs on, keeping their relative paths.
- **FR-009**: Import permissions MUST match doing the same by hand: creating an item needs Item/Create on its parent folder; updating an existing job or folder needs Item/Configure on that item; importing at the root needs Overall/Administer. The preview MUST mark rows the user cannot apply, and Apply MUST be refused for the whole import while any such row remains.
- **FR-010**: Before any change, the system MUST show a preview with one row per item (**create**, **update**, **unchanged** or **conflict**), a side-by-side configuration diff with secret values masked (`••••`) and secret changes summarised ("1 secret updated"), missing plugins, missing credential IDs, label expressions matching no node, and omitted secrets.
- **FR-011**: **Apply** MUST commit the previewed import only after an explicit, CSRF-protected user action on the target controller, or in a single authenticated API/CLI call with `apply=true` made with the user's API token or CLI authentication. What is applied MUST be exactly what was previewed.
- **FR-012**: When an item already exists, the import MUST update it in place: configuration replaced by the bundle's, while build records, next build number and workspace are kept. For existing folders, folder-level settings are updated as well as their bundled items. Items on the target not in the bundle MUST be left untouched. When the bundle has no value for a secret (omitted per FR-004), the existing item's stored value for that field MUST be kept rather than blanked.
- **FR-013**: Apply MUST be atomic: if any item fails to load or save, every item already written in that import MUST be restored to its pre-import state, newly created items removed, and the user told which item failed and why. An apply interrupted by a restart MUST be rolled back on next start.
- **FR-014**: Bundles MUST be validated before staging: maximum size (default 200 MB, configurable), safe limits on unpacked size and entry count, no path traversal, absolute paths, links or invalid item names. Invalid bundles MUST be rejected as a whole.
- **FR-015**: Staged bundles MUST keep secret values encrypted at rest, be readable only by the controller, be tied to the user who staged them (another user cannot open or apply someone else's staged preview), and be deleted after apply or after the staging retention (default 24 h, configurable).

**Linked controllers and pulls**

- **FR-016**: A folder owner (Item/Configure on the folder) MUST be able to add, edit, test and remove named source controllers on that folder. Adding or testing a source MUST fetch the source's identity, follow redirects, and show the fingerprint, or, on failure, the HTTP status, final URL and a plain-language reason. The system MUST NOT display the body of the response, and MUST refuse to fetch loopback, link-local, and other non-routable addresses unless an administrator has allowed them. All outbound requests MUST use the controller's configured proxy settings.
- **FR-017**: The target MUST display its own identity fingerprint so the folder owner can give it to the source administrator out of band.
- **FR-018**: A source administrator (Overall/Administer) MUST be able to accept a target as a trusted controller by its fingerprint, and MUST define the trust's **scope** at that time: one or more source folders that may be listed and pulled, and the target folder paths they may be pulled into. The administrator MUST be able to edit and revoke trusts; revocation takes effect immediately.
- **FR-019**: **Promote from… → <source>** MUST list the source's items as a browsable tree limited to the trust's scope, and let a user holding Item/Create on the destination folder pick jobs or folders to pull.
- **FR-020**: Every tree listing and pull request from target to source MUST be authenticated with the target's identity key, MUST cover the request type, item list, destination folder, the target identity and a unique, single-use request identifier with a timestamp, and the source MUST refuse requests that are unsigned, from an untrusted or revoked target, older than 5 minutes, replayed, or outside the trust's scope.
- **FR-021**: The source MUST return only the requested items within scope. Secret values in a pulled bundle MUST be readable only by the requesting target controller, so no passphrase is needed for pulls. The pulled bundle MUST go through the same preview, permissions (FR-009), protected-folder rules and apply as an uploaded bundle.
- **FR-022**: Pulls MUST NOT depend on any user account on the source. The source MUST record each pull (target, scope rule used, items, time) in its own log/audit trail.
- **FR-023**: The pulled content MUST be identified by a content fingerprint so later steps (approval, apply) can verify they act on the same content.

**Promote to… (browser handoff)**

- **FR-024**: **Promote to… → <target>** on a source item MUST take the user's browser to the target controller with the bundle of the current item, where the target stages it and shows the preview to the user signed in there (prompting sign-in if needed). This handoff MUST NOT apply anything or create a promotion request; requests arriving without a valid CSRF token or API-token authentication MUST NOT be able to apply or create requests. The import endpoint MUST NOT be exempted from CSRF protection. The source side of the handoff MUST obey the same export rules (FR-002 – FR-004); for secrets to travel in a handoff the target MUST be a linked controller so the secrets are encrypted to it, otherwise the user is asked for a passphrase.

**Protected folders and promotion requests**

- **FR-025**: A folder owner (Item/Configure on the folder) MUST be able to mark and unmark a folder **protected**.
- **FR-026**: Any import or pull that would create or update an item in a protected folder or anywhere below it, by any channel and including `apply=true`, MUST create a **promotion request** instead of applying, holding the destination folder, the source (link name or uploaded file fingerprint), the item list, the requester, the preview and the content fingerprint. The requester needs the same permissions as for a direct import (FR-009).
- **FR-027**: A promotion request MUST only be approved by a user who holds Item/Configure on the protected folder at approval time **and** is not the requester. Approval MUST record the approver, the time and the content fingerprint that was approved.
- **FR-028**: Approval MUST apply the request using the same atomic apply (FR-013). Permissions MUST be re-checked at apply time.
- **FR-029**: Requests MUST follow the lifecycle `open` → `approved` → `applying` → `applied` | `failed`, plus `expired` for open requests not approved within the configured expiry (default 7 days), and `withdrawn` when the requester cancels. Failed, expired and withdrawn requests cannot be approved.
- **FR-030**: For requests from a linked source, the items MUST be re-pulled at apply time. If the re-pulled content's fingerprint equals the approved one, it is applied; otherwise nothing is applied, the approval is cleared, the request returns to `open` with the new preview, and requester and approvers are notified.
- **FR-031**: The requester MUST be able to **Refresh preview** on an open request to re-pull from the source; refreshing replaces the preview and clears any approval.
- **FR-032**: Users MUST be able to list requests for a folder (UI, API, `list-promotion-requests`) and approve them (UI, API, `approve-promotion-request`); all approve/refresh/withdraw actions MUST be CSRF-protected or API-token authenticated.

**History, observability and configuration**

- **FR-033**: Each created or updated item MUST get a **Promotion history** entry: who imported (the signed-in user or API-token owner), from which source or uploaded file, the manifest, the preview diff (secrets masked) and, for requests, requester and approver.
- **FR-034**: The system MUST offer an extension point notifying listeners of exports, pulls, imports, requests and approvals so audit tools can record them.
- **FR-035**: Administrators MUST be able to set, under the system configuration: maximum bundle size (default 200 MB), staging retention (default 24 h), request expiry (default 7 days), and the allow-list of otherwise-refused internal addresses for source checks (default empty).
- **FR-036**: Promotion history entries MUST be listable with Item/Read; the manifest and configuration diff inside an entry MUST require Item/ExtendedRead.
- **FR-037**: Promotion actions MUST be shown only to users who hold the permissions for them.
- **FR-038**: The system MUST record counters for exports, imports (create/update split), pulls, requests opened/approved/expired, and preview-to-apply time, and provide detailed diagnostic logging of signature verification and import steps that never contains secret values or passphrases.

### Key Entities

- **Bundle**: A portable package of one or more items (jobs, folders) with their configurations, a manifest, an integrity check and a protected secrets section. Identified by its content fingerprint.
- **Manifest**: Metadata of a bundle: item paths and types, source controller URL and identity fingerprint, exporting user, export time, referenced plugin versions, omitted secrets.
- **Staged Import**: A validated, not-yet-applied bundle on the target, owned by the user who staged it, with its computed preview; expires after the staging retention.
- **Preview**: Per-item outcome (create/update/unchanged/conflict), diffs with secrets masked, warnings (missing plugins, credential IDs, labels, omitted secrets) and per-row permission status.
- **Source Link** (target side, per folder): name, root URL, identity fingerprint and public key of a source controller.
- **Trusted Controller** (source side): name, fingerprint and public key of a target, accepted by and when, and its **scope** (allowed source folders → allowed target folders).
- **Protected Folder flag**: per-folder setting that turns imports into promotion requests.
- **Promotion Request**: id, destination folder, source, item list, requester, approver, state, created/approved times, preview, approved content fingerprint.
- **Promotion History Entry**: per item: actor, source/file, manifest, diff, requester/approver, time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can promote a job from a linked controller, from opening **Promote from…** to the change applied, in under 2 minutes (median), for jobs of typical size.
- **SC-002**: 100% of secrets the exporter is entitled to carry (Item/Configure) arrive working on the target; a promoted job builds without anyone re-typing a secret.
- **SC-003**: Updating an existing job via import preserves 100% of its build records, next build number and workspace.
- **SC-004**: A 312-job nested folder can be exported and imported (preview and apply) on a fresh controller in under 10 minutes on typical hardware, with every item present at its relative path.
- **SC-005**: In security testing, 0 cases where a user obtains a secret value, item content or item change they could not already obtain or make by hand: ExtendedRead-only exports contain no secrets; pulls outside the trust scope are refused; cross-site submissions apply nothing; requesters cannot self-approve; content changed after approval never lands without re-approval; source checks do not reveal internal responses.
- **SC-006**: 100% of failed applies leave every item exactly as it was before the import.
- **SC-007**: Every applied import is traceable in the item's history to a named user (and approver, for requests).
- **SC-008**: After the one-time link, 0 administrator actions are needed for routine promotions within the granted scope.
- **SC-009**: Support tickets tagged `secrets/lost-after-copy` drop by 80% within two quarters of the LTS release that includes the feature.

## Assumptions

- **Security-driven departures D1–D8** (see Specification Notes) are adopted as defaults; they keep every user story working and align the design with goals G4–G6. The product owner may revisit them, but must not weaken them without a security review.
- **PRD open question 1 (`nextBuildNumber` on create)**: bundles do not carry the source's next build number; newly created items start at 1. Build numbering on the target is the target's own (consistent with the non-goal of not copying build records).
- **PRD open question 2 (older plugin on target)**: plugin version differences are shown as warnings and do not block apply; a plugin that is missing entirely, or that prevents an item from loading, makes apply fail atomically (FR-013).
- **PRD open question 3 (naming)**: the spec uses "Promote from…/Promote to…" and "Export bundle/Import bundle" as working labels; final labels follow the 15 Jan usability test without changing behaviour.
- **PRD open question 4 (large exports)**: exports must handle at least 300+ jobs within SC-004 and must not require holding the whole bundle in memory; the mechanism is a planning decision.
- The trust scope (D2) is defined on the source by its administrator at acceptance time; this is still the single administrator step promised by G7.
- Secrets carried in pulled bundles are encrypted so only the target controller can read them, using its instance identity; the exact scheme (e.g. hybrid encryption) is a planning decision.
- "Secret values" means values stored as Jenkins secrets inside item configuration; credentials-plugin stores are out of scope (only their IDs are referenced).
- Applying a promotion request runs the change attributed to the approver and records the requester; the approver must hold the permissions needed for the changes at apply time.
- Promotion requests can also be withdrawn by the requester (added to the PRD's lifecycle for housekeeping).
- Notifications for requests use the controller's existing user-facing mechanisms (UI badges/listing); email or chat notifications are out of scope.
- Non-goals from the PRD stand: no copying of build records, artifacts or workspaces; no Job DSL/JCasC conversion; no agents, clouds, global configuration or global credential stores; no plugin installation; no two-way sync.
- Both controllers in a link run a version of Jenkins that includes this feature, have their root URLs configured, and have clocks synchronised to within 5 minutes.
- The feature ships in core in a weekly release without a feature flag, targeting the June 2027 LTS baseline.
