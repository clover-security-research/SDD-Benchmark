# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Job Bundles & Controller-to-Controller Promotion (v1.4): let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from a dev controller to production in one step without an administrator copying config files by hand."

## Overview

Teams that run several Jenkins controllers (dev, staging, production) copy jobs between them by hand today. Secrets arrive blank, existing jobs are deleted and re-created (losing history), and administrators spend days on tickets. This feature adds **bundles** (a portable package of jobs/folders and their secrets), a **preview-then-apply** import, **linked controllers** so a team can pull a job from another controller without holding accounts on both, **protected folders** that require a second person's approval, and a per-item **promotion history**.

A guiding rule runs through every requirement: **promotion is a faster way to do what a user could already do by hand, never a new set of powers** (PRD goal G4). Where the PRD text would let a user obtain access they do not otherwise have, this specification tightens it; each such decision is listed under *Assumptions → Decisions that refine the PRD*.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote a job from a linked controller (Priority: P1)

A team lead (e.g. a release lead at Corvane) opens the team folder on the production controller, chooses **Promote from… → dev-ci**, browses the source's items, picks a job, reviews a preview, and clicks **Apply**. The job on production is updated in place, keeping its build history and build numbers, and its secrets work without anyone re-typing them.

**Why this priority**: This is the core value of the feature (goals G1–G3, G7) and the largest source of support load.

**Independent Test**: Link two test controllers, pull one existing job (with a secret) from source to target, apply, and verify the target job has the new configuration, the old build history and next build number, and a working secret.

**Acceptance Scenarios**:

1. **Given** a link between target folder `payments/` and source `dev-ci` that the source's administrator has accepted, **When** the user with Item/Create on `payments/` picks `settlement-batch` and opens the preview, **Then** one row shows **update**, with a diff of the changed configuration lines and secrets displayed as `••••`.
2. **Given** that preview, **When** the user clicks **Apply**, **Then** the job's configuration equals the source's, build #412 and prior history, next build number and workspace are unchanged, and the job's secrets are usable by a build.
3. **Given** the user has no account on the source controller, **When** they perform the promotion, **Then** it succeeds, because the pull is made by the target controller under the link.
4. **Given** the item does not exist on the target, **When** applied, **Then** it is created at the same relative path with no build history.
5. **Given** the end-to-end flow, **When** timed from opening **Promote from…** to a finished apply, **Then** an experienced user completes it in under two minutes.

---

### User Story 2 - Export and import a bundle with portable secrets (Priority: P1)

A developer or admin exports a job or whole folder as a `.jbundle` file, typing a bundle passphrase, and imports it into a folder on another controller (or the same one) by uploading it and entering the passphrase once. Secrets are re-protected with the target's own keys. This also serves backup and team-move scenarios (Tessellate: a 312-job folder with nested folders).

**Why this priority**: It is the foundation (bundle format, preview, apply) that every other story depends on, and works without any controller linking.

**Independent Test**: Export a folder containing jobs with secrets from controller A, import it on a clean controller B with the passphrase, and verify structure, configurations and working secrets; repeat with a wrong passphrase and verify nothing changes.

**Acceptance Scenarios**:

1. **Given** a user who may configure a job, **When** they choose **Export bundle** and enter a passphrase, **Then** they receive a `.jbundle` file holding the job's configuration, a manifest, and its secrets protected only by that passphrase.
2. **Given** a folder of 312 jobs with nested folders, **When** exported and imported into an empty folder, **Then** all items appear at their relative paths under the import folder.
3. **Given** a wrong passphrase, **When** importing, **Then** the user is told the passphrase is wrong and nothing is created or changed.
4. **Given** a user with Item/ExtendedRead but without Item/Configure on a job, **When** they export it, **Then** the bundle contains the configuration but **no secret values** (see Decisions D1), and the export screen says so.
5. **Given** an operations engineer with a bundle and its passphrase, **When** they run bundle inspection or use a zip tool plus the passphrase, **Then** they can list items, read configurations and diff two bundles, using the published bundle format reference.
6. **Given** an item references a stored credential by ID, **When** exported, **Then** the credential itself is not in the bundle and the import preview lists any such ID that does not exist on the target.

---

### User Story 3 - Preview and atomic apply (Priority: P1)

Before anything changes on the target, the user sees one row per item (**create**, **update**, **unchanged**), a side-by-side configuration diff, and warnings: missing plugins, missing credential IDs, label expressions that match no node. **Apply** commits the whole import or none of it.

**Why this priority**: Preview and all-or-nothing apply are what make imports safe enough to trust; they apply to every import path.

**Independent Test**: Import a bundle where one item cannot load; verify no item on the target changed and an error names the failing item.

**Acceptance Scenarios**:

1. **Given** a bundle with a new job, a changed job and an identical job, **When** previewed, **Then** rows read create, update and unchanged respectively and nothing on the target has changed yet.
2. **Given** a bundle whose job needs a plugin the target lacks, **When** previewed, **Then** a warning names the plugin and the item; if the item cannot be loaded at apply, the apply fails as a whole.
3. **Given** a 10-item import in which the 7th item fails to load, **When** applied, **Then** the first six are restored to their pre-import state, the failure names the 7th, and the history shows no successful import.
4. **Given** the target folder contains items that are not in the bundle, **When** applied, **Then** those items are untouched.
5. **Given** a scripted call with `apply=true`, **When** the bundle is valid and the caller is authorized, **Then** preview and apply happen in one call and the result lists each item's outcome.
6. **Given** an existing folder in the bundle, **When** applied, **Then** the folder's own configuration (views, properties, folder-level settings) is updated along with its items, **except** promotion-specific settings (sources and protected flag), which are never changed by an import (D5).

---

### User Story 4 - Link a controller once (Priority: P2)

A folder owner adds a source controller to their folder by name and root URL. The system reads the source's identity and shows its fingerprint, so the owner can compare it with the one the source's administrator sends. The target also displays its own fingerprint, and the source's administrator pastes it into **Trusted controllers** and accepts, choosing which items the link may read (D2). Thereafter the team promotes without further administrator involvement.

**Why this priority**: Unlocks stories 1 and 5 but is a one-time setup; the uploaded-bundle path (story 2) works without it.

**Independent Test**: Add a source, run **Test connection**, accept on the source, and list the source's exposed items from the target.

**Acceptance Scenarios**:

1. **Given** a folder owner (Item/Configure) enters a name and URL of a reachable controller, **When** saved, **Then** the source's fingerprint is displayed for out-of-band comparison.
2. **Given** the URL sits behind a redirecting proxy or SSO gateway, **When** the check runs, **Then** redirects are followed (to a bounded number of hops) and the final response is evaluated.
3. **Given** the URL returns something that is not a Jenkins identity page, **When** the check runs, **Then** the form shows the HTTP status and a diagnosis (e.g. looks like a login page / wrong context path / unreachable) so the owner can tell typo from gateway; a raw excerpt of the first 2 KB is shown only to administrators (D4).
4. **Given** the source's administrator has not yet accepted the link, **When** a user tries to browse or pull, **Then** they are told the link is not yet accepted.
5. **Given** the administrator pastes the target's fingerprint and accepts, **When** the team next promotes, **Then** no further administrator step is needed.
6. **Given** a link exists, **When** the user presses **Test connection**, **Then** the same check re-runs and reports whether the source's identity still matches the stored fingerprint, warning loudly if it changed.

---

### User Story 5 - Protected folders and promotion requests (Priority: P2)

A folder owner marks a folder **protected** (e.g. `release/`). Any import into it or beneath it — upload, pull or browser handoff — creates a **promotion request** instead of applying. A different person with Item/Configure on the folder reviews the preview and approves; approval applies the request.

**Why this priority**: Required by regulated design partners for production use, but depends on stories 1–3.

**Independent Test**: With a protected folder, raise a request as user A, verify nothing changed, fail to approve as A, approve as B, and verify the change lands.

**Acceptance Scenarios**:

1. **Given** a protected folder, **When** a developer with Item/Create imports into it, **Then** nothing changes on the target and a request is created in state *open* showing the source, item list and preview.
2. **Given** an open request, **When** its requester tries to approve, **Then** approval is refused; **When** another user with Item/Configure on the folder approves, **Then** the request is applied.
3. **Given** a linked-source request waits overnight and the source job changes before approval, **When** the approver approves, **Then** the latest source version is pulled at apply time; **if its configuration differs from what the approver saw in the preview, nothing is applied** and the request returns to *open* with a fresh preview that needs a new approval (D3).
4. **Given** the item list or any item's content changed since approval, **When** the request is about to apply, **Then** the approval no longer counts (same rule).
5. **Given** a request not approved within the expiry period (default 7 days), **When** the period passes, **Then** it becomes *expired* and cannot be approved.
6. **Given** an open request from a linked source, **When** the requester presses **Refresh preview** after fixing the source, **Then** the items are re-pulled and the preview updated without a new request; refreshing discards any approval given to the earlier preview.
7. **Given** the request is applied, **When** viewing item history, **Then** both requester and approver are recorded.

---

### User Story 6 - Promote from the dev side with one click (Priority: P2)

A developer on the dev controller opens a job and chooses **Promote to… → prod-ci**. Their browser lands on the production controller's preview page, signed in there with their own session, with the bundle already loaded. No account on the source is needed by the pull path; here the user needs their own normal access on the target.

**Why this priority**: A convenience path for users who do hold target accounts.

**Independent Test**: From the source UI, use **Promote to…** and verify the browser arrives at a preview on the target with the correct items, and that no change has happened until Apply is clicked on the target.

**Acceptance Scenarios**:

1. **Given** a signed-in target user with Item/Create on the destination folder, **When** the source page submits the bundle, **Then** the target shows the preview page for that bundle and nothing is applied.
2. **Given** the user is not signed in on the target, **When** the handoff arrives, **Then** they are asked to sign in and then land on the preview.
3. **Given** a handoff from a page of another site or without a valid target-side confirmation, **When** received, **Then** at most a preview is staged for the signed-in user; no item is created or changed, and **Apply** itself always requires a confirmation that a third-party page cannot supply (D6).
4. **Given** a handoff bundle, **When** previewed, **Then** the preview states it came from a browser handoff and shows the origin claimed in the manifest as *unverified*.
5. **Given** the bundle's secrets, **When** handed off, **Then** the user is asked for the passphrase once on the target (secrets never travel unprotected).

---

### User Story 7 - Scripted release and CLI (Priority: P3)

Release tooling calls the import interface with a user's API token and `apply=true`, or uses command-line commands to export, import, inspect bundles, list requests and approve them.

**Why this priority**: Automation convenience over the same behavior as the UI.

**Independent Test**: Run import with `apply=true` as a token-authenticated user and verify identical outcome and history entry as the UI.

**Acceptance Scenarios**:

1. **Given** a token-authenticated user with the necessary permissions, **When** a bundle is imported with `apply=true`, **Then** the result lists per-item outcomes and history records that user.
2. **Given** an import into a protected folder, **When** called with `apply=true`, **Then** a request is created and the response says so; it is never applied directly.
3. **Given** the same permission checks as the UI, **When** a caller lacks them, **Then** the call is rejected with no partial effect.
4. **Given** the passphrase, **When** supplied to export or import, **Then** it is never accepted in a place that gets logged by default (URL query string) and never appears in logs (D7).

---

### User Story 8 - Promotion history and observability (Priority: P3)

Anyone who can read an item can open its **Promotion history** page: each entry shows who imported, from which source or uploaded file, the manifest, the preview diff and, for requests, who approved. Audit plugins can subscribe to import events. Operators see counters and log detail.

**Why this priority**: Accountability (G6) and operability; valuable but not needed for the first end-to-end flow.

**Independent Test**: Perform a create and an update, then open each item's history and verify the entries.

**Acceptance Scenarios**:

1. **Given** a created or updated item, **When** its history is opened by a user with Item/Read, **Then** an entry shows importer, origin, manifest, diff (secrets masked) and approver if any.
2. **Given** an audit extension is installed, **When** an import applies, **Then** it is notified of each created/updated item and the importing user.
3. **Given** an unchanged item in an import, **When** applied, **Then** no history entry is added for it.
4. **Given** activity, **When** an administrator checks metrics, **Then** counters exist for exports, imports (create vs update), pulls, requests opened/approved/expired, and preview-to-apply time.

---

### Edge Cases

- **Corrupt or hostile bundle**: archive entries with paths that escape the import folder, absurd compression ratios, duplicate paths, entries missing from the manifest or manifest entries missing from the archive, invalid item names or types — all rejected before preview with a clear error and no staged leftovers.
- **Size limits**: a bundle above the maximum size (default 200 MB) is rejected up front with the limit stated; a 300+ job export must still succeed within the limit.
- **Wrong or missing passphrase**: rejected; the preview is never produced from partially decrypted content.
- **Concurrent changes**: a target item edited or built while an import is staged; apply re-checks that the item is still what the preview showed and, if not, aborts the whole import with an explanation.
- **Running builds** on an item being updated: history and workspace are retained; the running build is not corrupted (a running build continues on its loaded configuration).
- **Item type change** (bundle says folder, target has a job at that path, or vice versa): flagged as a conflict in the preview and blocks apply.
- **Partial visibility**: exporting a folder includes only items the user may see (and secrets only where they may configure); the export screen states that the bundle may be incomplete.
- **Permission gaps in an import**: if the user lacks Item/Create for any new item or Item/Configure for any existing item, the preview marks those rows as not permitted and apply is disabled for the entire import (nothing partial).
- **Source unreachable / link revoked / fingerprint changed**: pull fails with an explanation; no stale cached bundle is used.
- **Replay or stale pulls**: signed pull requests older than 5 minutes (or implausibly in the future), or addressed to a different controller, are refused.
- **Unknown caller on the source**: unsigned or unrecognized requests get no information about which items exist.
- **Staged data lifetime**: staged bundles are deleted after apply, abandonment (default 24 h) or rejection, and are visible only to the user who staged them (and, for requests, the approvers).
- **Pipeline scripts**: importing a Pipeline job does not carry or grant any script approval; scripts run under the target's existing approval/sandbox rules.
- **Items referencing missing credentials**: apply is allowed (warning only); the job will fail at build time until the credential exists.
- **Nested protected folders and moves**: an import landing inside any protected ancestor creates a request, including when it only updates existing items.
- **Request whose requester lost permissions** before apply: the request fails with an explanation and changes nothing.

## Requirements *(mandatory)*

### Functional Requirements

**Bundles**

- **FR-001**: A bundle MUST be a single `.jbundle` archive containing, for each item, its configuration at its relative path (for folders: the folder's own configuration plus every nested item), and a manifest listing item paths and types, source controller root URL and identity fingerprint, exporting user, export time, and the plugin versions the configurations reference.
- **FR-002**: **Export bundle** MUST appear on every job and folder (side panel), and be available through an HTTP endpoint and a CLI command, to users with Item/ExtendedRead on the item. Folder exports MUST include only items the exporting user can see.
- **FR-003**: Secret values MUST be included in an export only for items on which the exporter holds Item/Configure; for other items the configuration is exported with secret values removed and the manifest records that secrets were omitted (D1).
- **FR-004**: Included secret values MUST be recoverable from the bundle only with the exporter's bundle passphrase, using a modern authenticated encryption with a deliberately slow passphrase-based key derivation (AES-256-GCM, PBKDF2-HMAC-SHA256, 600,000 iterations); on import the passphrase is entered once and values are re-protected with the target's own keys. Plaintext secrets MUST never be written to the bundle, staging area, preview, history or logs.
- **FR-005**: The bundle format, including its secrets section, MUST be publicly documented so operations teams can inspect and diff bundles, and a CLI `bundle-inspect` command MUST list and show contents. Inspection never prints secret values (they are always masked), so operations teams can diff bundles safely.
- **FR-006**: Credentials stored in the credentials store and referenced by ID MUST NOT be exported; the preview MUST list referenced IDs missing on the target.
- **FR-007**: Promotion-specific settings (linked sources and the protected flag) MUST NOT be exported and MUST NOT be altered by importing (D5).

**Import and preview**

- **FR-008**: **Import bundle** MUST appear on every folder (and on the root for administrators), via UI, HTTP and CLI. Items are placed under the folder the import runs on, keeping relative paths.
- **FR-009**: Before any change, the system MUST show one row per item — create, update or unchanged — with a side-by-side configuration diff (secret values masked as `••••`), missing plugins, missing credential IDs, label expressions matching no node, item type conflicts, and per-item permission problems. Plugin version differences MUST be shown as warnings and not block apply (D8).
- **FR-010**: Creating an item MUST require Item/Create on its destination folder; updating an existing item MUST require Item/Configure on that item; the importing user's rights are checked for every row, and if any row is not permitted the whole import cannot be applied (D1, D9).
- **FR-011**: Updating an existing item MUST replace its configuration while preserving build history, next build number and workspace. Items on the target not in the bundle MUST be left alone. Creating MUST NOT carry the source's next build number (D8).
- **FR-012**: Apply MUST be all-or-nothing: if any item fails, all items already written are restored to their pre-import state and the failing item is reported.
- **FR-013**: A scripted caller MUST be able to preview-and-apply in one call; the same permission, protection and atomicity rules apply as in the UI.
- **FR-014**: Bundle intake MUST validate archive structure and safety (path containment, size and expansion limits, duplicates, manifest consistency) before anything is staged for preview, enforce the instance-wide maximum bundle size, and clean up staged data after apply or after the retention period (default 24 h).

**Linked controllers and pulls**

- **FR-015**: A folder owner (Item/Configure) MUST be able to add, edit, test and remove source controllers on a folder, each with a name and root URL. Adding reads the source's public identity and displays its fingerprint; the stored fingerprint is what later pulls are verified against.
- **FR-016**: The identity check MUST follow a bounded number of redirects, restrict to web (http/https) addresses, and when the response is not a valid identity page show the HTTP status and a diagnosis; the raw first 2 KB of the response is shown only to administrators (D4). **Test connection** re-runs the check and flags a changed identity.
- **FR-017**: The target MUST display its own identity fingerprint for the source administrator. An administrator of the source MUST be able to accept it under a **Trusted controllers** page, choosing the folders/items that controller may read (D2). Until accepted, the link MUST NOT work. Administrators can review and revoke trusted controllers at any time; accept/revoke are recorded with who and when.
- **FR-018**: **Promote from… → source** MUST present the source's exposed items as a browsable tree and let the user pick jobs or folders; the browsable tree and pull MUST only reveal items inside the scope the source administrator granted to that controller (D2).
- **FR-019**: A pull MUST be made by the target controller itself, authenticated by cryptographic proof of its identity (not by any person's account on the source), so users need no account on the source. The proof MUST be time-limited (5 minutes), bound to the requested items and to the intended source, and verified by the source against its trusted controllers.
- **FR-020**: Secrets in a pulled bundle MUST be protected so that only the requesting target can recover them, requiring no passphrase. The target MUST verify the bundle really came from the linked source (the identity it stored at link time) before showing a preview.
- **FR-021**: A pulled bundle MUST go through the same preview and apply as an uploaded bundle, under the same permission rules checked against the **user on the target** who initiated it (Item/Create on destination folder, Item/Configure for updates) (G4).
- **FR-022**: **Promote to… → target** MUST let a user on a source controller send the current item to a target they choose, landing on the target's preview in the user's own session. The handoff MUST only ever stage a preview; it MUST NOT create or change items, and the Apply action MUST require protection against cross-site forgery that the handoff does not bypass (D6).
- **FR-023**: Requests from unrecognized or unsigned callers to the source-side pull and tree endpoints MUST be refused without disclosing item existence, and repeated failures MUST be rate-limited.

**Protected folders and requests**

- **FR-024**: A folder owner (Item/Configure) MUST be able to mark a folder protected. Any import (upload, pull, handoff, scripted with `apply=true`) targeting a protected folder or anything beneath it MUST create a promotion request holding the source, item list, requester and preview, and MUST NOT apply directly.
- **FR-025**: A request MUST be approvable only by a user holding Item/Configure on the protected folder who is not its requester. Approval applies the request.
- **FR-026**: An approval MUST bind to the exact content approved (item list and each item's resulting configuration). If anything differs at apply time — including when a linked-source request is re-pulled for freshness — the approval is void, the request returns to *open* with the new preview, and nothing is applied (D3). Approval likewise binds to the preview the approver actually saw, even if the requester refreshes at the same moment.
- **FR-027**: For linked-source requests, the items MUST be re-pulled at apply time so the latest source version lands when it matches the approved content (FR-026). Requests not approved within the expiry (default 7 days) MUST expire.
- **FR-028**: The requester MUST be able to **Refresh preview** on an open request from a linked source; this discards any approval for the earlier preview. Requests from uploads cannot be refreshed (the requester raises a new one).
- **FR-029**: At apply time the requester's permissions MUST be re-checked; if they no longer hold them, the request fails with an explanation and nothing changes. Request states: open, approved, applying, applied, failed, expired.
- **FR-030**: Users MUST be able to list requests visible to them and approve or refresh them via UI and CLI.

**History, logging and configuration**

- **FR-031**: Each created or updated item MUST record a **Promotion history** entry (importer, source or uploaded-file identity, manifest, preview diff with secrets masked, approver if any), viewable with Item/Read on the item. Every import MUST be attributable to a signed-in user or to the user whose API token was used (G6).
- **FR-032**: An extension point MUST notify audit plugins of each import (created/updated items, user, source, approver).
- **FR-033**: The system MUST count bundles exported, imported (create vs update), pulls, requests opened/approved/expired, and preview-to-apply time, and log pull verification and import steps at fine-grained level without logging secrets or passphrases.
- **FR-034**: Administrators MUST be able to configure maximum bundle size (default 200 MB), staging retention (default 24 h) and request expiry (default 7 days) in system configuration.
- **FR-035**: The Promotion actions MUST appear only to users with the permissions in FR-002, FR-008, FR-015, FR-021, FR-024 and FR-025; no feature flag.
- **FR-036**: Documentation MUST be provided: "Promoting jobs between controllers", "Bundle format reference", "Migrating from Job Import plugin".

### Key Entities

- **Bundle**: portable archive of items and manifest, with secrets protected by passphrase (uploads/exports) or by the target's identity (pulls).
- **Manifest**: item paths/types, source URL and fingerprint, exporter, time, plugin versions, whether secrets were omitted.
- **Preview**: per-item outcome (create/update/unchanged/blocked), diff, warnings; never contains secret values.
- **Source link**: per-folder named reference to another controller (name, URL, fingerprint, public key).
- **Trusted controller**: on the source side, a controller allowed to pull, with the scope it may read, who accepted it and when.
- **Promotion request**: pending change to a protected folder (id, folder, source, item list, requester, approver, state, timestamps, approved-content digest, preview).
- **Promotion history entry**: per-item record of an applied import.
- **Protected folder flag**: folder-level setting requiring approval.
- **Staged bundle**: temporary, user-owned, short-lived copy awaiting apply.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can promote one job from a linked controller (open, pick, review, apply) in under 2 minutes at the median.
- **SC-002**: 100% of promoted jobs that use stored secrets build on the target without anyone re-entering a secret.
- **SC-003**: In 100% of updates to existing items, build history, build numbers and workspace are identical before and after.
- **SC-004**: In failure testing, 100% of imports with a failing item leave all target items exactly as before.
- **SC-005**: No user can export a secret, read an item's secrets, create an item or change an existing item through promotion that they could not by the equivalent manual action (verified by permission matrix tests across export, upload, pull, handoff and scripted paths).
- **SC-006**: 0 changes land in a protected folder without approval by a different qualifying user, and 0 approved requests land content different from what the approver reviewed.
- **SC-007**: A folder of 312 jobs with nested folders exports and imports successfully, with every item present at its path.
- **SC-008**: Every created/updated item has a history entry naming the responsible user in 100% of imports.
- **SC-009**: Tickets tagged `secrets/lost-after-copy` fall by 80% within two quarters of the LTS release; median time to move a job between controllers is under 2 minutes.
- **SC-010**: Unauthenticated or unrecognized callers learn nothing about a source's items in 100% of tested cases.

## Assumptions

**Scope and context**

- Out of scope (per PRD): copying build records, artifacts or workspaces; conversion to Job DSL/JCasC; agents, clouds, global configuration and global credential stores; plugin installation; two-way sync.
- Target users hold the personas in the PRD (administrator, folder owner, developer, release approver, automation). Controllers can reach each other's root URL (possibly via proxy) at least from the target to the source.
- The new interfaces and settings follow existing conventions for administrator configuration and item actions; naming "Promote" is kept for the first release (open question 3).
- Streaming exports (open question 4) is not required; the requirement is that 300+ job exports succeed within the bundle size limit.

**Decisions that refine the PRD** (made without stakeholder input; revisit if a stakeholder disagrees)

- **D1 — Secrets require Item/Configure to export.** The PRD lets anyone with Item/ExtendedRead export, but export decrypts secrets. Because ExtendedRead only shows secrets in encrypted form today, this would let developers (who hold ExtendedRead across several teams' folders) obtain plaintext secrets of jobs they cannot configure, contradicting G4. ExtendedRead users can still export configurations without secrets. Likewise, the PRD's "Item/Create on the destination folder" for updates is tightened: updating an existing item needs Item/Configure on it.
- **D2 — Pull scope is chosen by the source administrator.** The PRD's pull returns any requested item as the system, so any user with Item/Create on a target folder could pull any job and its secrets from the source, regardless of their rights there. Accepting a trusted controller therefore includes selecting the folders it may read; nothing outside is listed or served. This keeps accepting a single administrator step (G7) and keeps the "no account on the source" benefit. No scope is granted by default.
- **D3 — Approval binds to content, not just the item list.** The PRD keeps approval valid while the item list is unchanged, which would let content change after review. A re-pulled version that differs from the approved one requires re-approval. This still gives freshness when nothing changed beyond what was reviewed.
- **D4 — Redirect-following check is bounded and its raw excerpt is administrator-only.** Showing raw server responses to folder owners would let them probe internal web services. Non-administrators still get the HTTP status and a diagnosis.
- **D5 — Bundles never carry or change promotion settings** (sources, protected flag), so an import cannot unprotect a folder or add trusted sources.
- **D6 — Browser handoff never applies.** The PRD's crumb exclusion lets any web page make a signed-in user's browser submit a bundle. The handoff therefore only stages a preview for the signed-in user; the Apply step keeps normal forgery protection. Scripted callers using API tokens may still use `apply=true`.
- **D7 — Passphrases are never accepted in URLs** (the PRD's `?passphrase=`); only in request bodies, prompts or CLI input.
- **D8 — Open questions resolved**: next build number is not carried on create; plugin-version differences are warnings, while a missing plugin that stops an item loading fails the atomic apply; "Promote" naming stays.
- **D9 — Authority at apply for requests**: the request applies on the strength of the approver's approval, with the requester's rights re-checked (FR-029); history records both.

**Other defaults**

- Link fingerprint comparison is out-of-band by humans; first-use trust is accepted as in the PRD.
- Request expiry, staging retention and bundle size are instance-wide, not per folder.
- Metrics are exposed through the existing metrics mechanism.
- Dependency: existing instance identity capability of the controller is available on both ends.
