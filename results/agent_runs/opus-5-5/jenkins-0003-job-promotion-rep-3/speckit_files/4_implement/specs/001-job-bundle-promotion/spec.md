# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) below (PRD v1.4 — Job Bundles & Controller-to-Controller Promotion): let teams move jobs and folders between Jenkins controllers as a single bundle, with their secrets, through a preview that shows exactly what will change, and let a team promote a job from its dev controller to production in one step without a Jenkins administrator copying `config.xml` files by hand."

## Overview

Teams running several Jenkins controllers (dev/sandbox, staging, production) need to move jobs and folders between them without losing secrets, build history or build numbers, and without asking an administrator to do it. This feature adds:

- **Bundles**: a portable, documented file holding one or more items (jobs and folders) with their configuration and their stored secret values, protected so that only the intended recipient can read the secrets.
- **Import with preview**: a per-item preview (create / update / unchanged, configuration diff, warnings) followed by an all-or-nothing apply that updates existing items in place.
- **Linked controllers**: a one-time, administrator-approved trust between two controllers so that folder owners can then pull items from a source controller without holding an account there.
- **Protected folders and promotion requests**: changes into a protected folder only land after a second, different person approves the exact content that will land.
- **Promotion history**: a per-item record of who imported what, from where, and who approved it.

The PRD's goal G4 ("imports follow the same permissions as doing it by hand; not a new set of powers") and goal G5 ("a second pair of eyes") are treated as overriding constraints. Where a literal reading of a PRD requirement would contradict G4 or G5, this specification resolves the conflict in favour of G4/G5 and records the decision in the **Decisions & Deviations from the PRD** section below.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a job or folder and import it on another controller with a preview (Priority: P1)

A developer or administrator exports a job or a whole folder from one controller as a bundle, protected by a passphrase they choose, and imports it into a folder on another controller. Before anything changes they see, per item, whether it will be created, updated or left unchanged, a side-by-side configuration diff with secret values masked, and warnings for missing plugins, missing credential IDs and label expressions that match no agent. They then apply, and every item lands — or none does.

**Why this priority**: This is the foundation every other story builds on (bundle format, secret portability, preview, atomic apply, update-in-place). It alone already replaces the `get-job | create-job` scripts and covers the sandbox (PRD story 4), team move (PRD story 5) and scripted release (PRD story 6) use cases.

**Independent Test**: On two independent controllers, create a job with a stored password parameter default and some build history on the target; export from the source with a passphrase; import into the target folder; verify the preview, apply, and confirm the job builds with the secret intact and the target's build history and next build number are kept.

**Acceptance Scenarios**:

1. **Given** a job `mobile/ios-nightly` on controller A with a stored secret value, and a user holding Item/Configure on that job, **When** the user exports it with a passphrase and imports the bundle into `sandbox/` on controller B with the same passphrase, **Then** the preview lists one item to **create**, the secret is shown as `••••` in the diff, and after **Apply** the job exists at `sandbox/ios-nightly` and its secret value equals the original.
2. **Given** a job already exists on the target at the same relative path with 412 builds, **When** a bundle containing that job is applied, **Then** the job's configuration equals the bundle's, builds #1–#412 remain, the next build number is unchanged and the workspace is untouched.
3. **Given** a bundle of a folder with 312 jobs in nested folders, **When** it is imported into an empty folder on a new controller, **Then** all 312 jobs and nested folders are created at their relative paths.
4. **Given** a bundle of 10 items where one item's configuration cannot be loaded on the target, **When** the user applies it, **Then** no item on the target is created or changed, and the user sees which item failed and why.
5. **Given** a bundle whose configuration references a plugin not installed on the target, a credential ID that does not exist on the target and a label expression no agent matches, **When** the preview is shown, **Then** each is listed as a warning on the affected item.
6. **Given** a user who has Item/ExtendedRead but not Item/Configure on a job, **When** they export it, **Then** the export succeeds but every secret value is replaced by a redaction marker (exactly as they would see in `config.xml` today), and the preview on import flags those items as "secrets not included".
7. **Given** a release tool with a user's API token, **When** it posts a bundle and passphrase to the import endpoint with `apply=true`, **Then** the items are previewed and applied in one call and the response contains the per-item result.
8. **Given** a wrong passphrase, **When** the user imports, **Then** the import is refused before any preview with a clear "passphrase does not match" message, and nothing is written.

---

### User Story 2 - Pull a job from a linked dev controller in one step (Priority: P1)

A team lead on the production controller opens their team folder, chooses **Promote from… → dev-ci**, browses the items the link allows them to see on dev-ci, picks a job, sees the preview and applies. No passphrase is needed and nobody needs an account on the dev controller. The link was set up once: the folder owner added the source on the target, and the source administrator accepted the target, scoped to specific source folders and to the specific target folder.

**Why this priority**: This is the headline goal (G1, G7) and Corvane's and Meridian's primary ask.

**Independent Test**: Link two controllers (target folder `payments/` ⇐ source folder `payments/`), pull `payments/settlement-batch`, apply; verify history is kept and the time from opening the picker to completed apply is under two minutes.

**Acceptance Scenarios**:

1. **Given** a folder owner with Item/Configure on `payments/` on the target, **When** they add source `dev-ci` with its root URL, **Then** the target retrieves the source's identity and shows its fingerprint for out-of-band comparison, and shows the target's own fingerprint to send to the source administrator.
2. **Given** the source administrator accepts the target's fingerprint, scoped to source folder `payments/` and target folder `payments/`, **When** a user with Item/Create on target `payments/` opens **Promote from… → dev-ci**, **Then** they see only items under source `payments/`, and can pick jobs or folders.
3. **Given** a linked source, **When** the user picks `payments/settlement-batch` and the job exists on the target with build #412, **Then** the preview shows one **update** with the configuration diff and "1 secret changed", and after **Apply** the job keeps build #412 and its history.
4. **Given** a trust scoped to target folder `payments/`, **When** another folder owner on the same target adds the same source to folder `mobile/` and tries to pull, **Then** the source refuses the pull and the target shows "this controller has not been authorised to pull into this folder".
5. **Given** a pull request that names a source item outside the accepted source scope, **When** the source receives it, **Then** it is refused and nothing is returned.
6. **Given** a source URL whose identity fetch returns a login page, redirect loop or non-Jenkins response, **When** the folder owner adds or tests the source, **Then** the form shows a categorised error (HTTP status, "redirected to a different host", "not a Jenkins identity page", "TLS error", "timeout") without echoing the response body.
7. **Given** the source's identity key changes after the link was set up, **When** a pull is attempted, **Then** it is refused with "source identity changed" until the folder owner re-confirms the new fingerprint.

---

### User Story 3 - Protected folder with second-person approval (Priority: P2)

A folder owner marks `release/` as protected. When anyone imports or pulls into `release/` (or anything inside it, or replaces `release/` itself), the change becomes a **promotion request** instead of applying. A different person with Item/Configure on `release/` reviews the exact preview and approves; only then does exactly that content land.

**Why this priority**: G5 and Ostrava's primary ask; it builds on Stories 1 and 2.

**Independent Test**: Mark a folder protected; import as user A; verify a request is created and nothing changed; approve as user A (refused), approve as user B (applies); verify history records requester A and approver B.

**Acceptance Scenarios**:

1. **Given** `release/` is protected, **When** a developer with Item/Create on `release/` imports or pulls into it, **Then** a promotion request is created holding the source, item list and preview, and no item changes.
2. **Given** an open request raised by user A, **When** user A tries to approve it (by UI, API or CLI, under any session or API token), **Then** approval is refused.
3. **Given** an open request, **When** user B with Item/Configure on `release/` approves it, **Then** exactly the content B reviewed is applied, and history records A as requester and B as approver.
4. **Given** a request from a linked source was approved, **When** at apply time the source's current version of any listed item differs from the version shown at approval, **Then** the request is **not** applied; it returns to `open` with a fresh preview and needs a new approval.
5. **Given** an open request, **When** the requester presses **Refresh preview** after fixing the job on the source, **Then** the preview is replaced with the current source version and any existing approval is cleared.
6. **Given** an open request older than the configured expiry (default 7 days), **When** the expiry passes, **Then** it becomes `expired` and cannot be approved.
7. **Given** `release/` is protected, **When** a user imports into the parent folder a bundle that contains `release/` itself or items under it, **Then** the whole import becomes a promotion request on `release/` (it does not bypass protection by targeting the parent).
8. **Given** an existing protected folder, **When** an import updates that folder's own configuration, **Then** its protected flag and its list of linked sources are kept from the target and are never changed by the bundle.

---

### User Story 4 - Promote from the dev side with a browser hand-off (Priority: P3)

A developer on the dev controller opens a job and chooses **Promote to… → prod-ci**. Their browser lands on the production controller's import preview page, signed in there with their normal session, with the bundle already staged. They review and apply (or raise a request, if protected) on the production controller.

**Why this priority**: Convenience on top of Stories 1–3 (Meridian story 2); the same outcome is reachable via Story 2 from the target side.

**Independent Test**: From the source, use **Promote to…**; verify the user lands on the target's staged preview and that nothing is applied until they press **Apply** on the target.

**Acceptance Scenarios**:

1. **Given** a source controller that has accepted `prod-ci` as a trusted target, **When** a user with Item/Configure on the job chooses **Promote to… → prod-ci → folder**, **Then** the browser is taken to the target's preview page with the bundle staged, and secrets in the handed-off bundle are readable only by the target controller.
2. **Given** the hand-off arrives at the target, **When** the page loads, **Then** nothing has been applied and no promotion request has been created; the user must press **Apply** (or **Request promotion**) on the target, which is a normal CSRF-protected action.
3. **Given** a third-party web page that submits a bundle to a target's hand-off endpoint while a signed-in target user visits it, **When** that submission arrives, **Then** at most a staged preview is created (no item is created or changed, no request is raised, `apply=true` is ignored), and staged previews from hand-offs expire with the normal staging retention.
4. **Given** the user is not signed in on the target, **When** the hand-off arrives, **Then** they are asked to sign in and then returned to the staged preview.

---

### User Story 5 - Promotion history and audit (Priority: P3)

Anyone who can see an item can see who promoted it and when; people who can see the item's configuration can also see the manifest and the diff that was applied.

**Why this priority**: G6 (every import is a deliberate act by a known user) and audit needs of regulated partners.

**Independent Test**: Import, pull and approve a request; check the item's Promotion history page as users with Item/Read only and with Item/ExtendedRead.

**Acceptance Scenarios**:

1. **Given** an item updated by a pull, **When** a user with Item/Read opens **Promotion history**, **Then** they see the date, the importing user, the source (link name or uploaded file fingerprint) and, for requests, the approver.
2. **Given** the same item, **When** a user with Item/ExtendedRead opens the entry, **Then** they also see the manifest and the applied diff, with secrets masked.
3. **Given** an audit plugin listening for promotion events, **When** an import is applied, **Then** it is notified with the user, source, items and outcome.

---

### Edge Cases

- **Path traversal / unsafe names in a bundle**: entries containing `..`, absolute paths, symlinks, or item names that are not valid on the target are rejected at upload, before any preview.
- **Oversized or malformed bundle**: bundles larger than the configured maximum (default 200 MB), zip bombs (excessive uncompressed size or entry count), missing or invalid manifest — rejected with a clear message; nothing staged.
- **Bundle item type differs from existing target item** (e.g. bundle has a folder where target has a job): the preview marks it as a conflict and apply is blocked for the whole import.
- **Items on the target not in the bundle** are left untouched.
- **Existing item the importer cannot configure**: the preview marks the row "not permitted to update" and apply is blocked for the whole import (atomicity).
- **Concurrent change**: an item on the target is changed by someone else between preview and apply; apply detects it and asks the user to re-preview.
- **Two imports into overlapping paths at the same time**: the second waits or is refused; they never interleave.
- **Controller restarts during apply**: on restart, any partially applied import is rolled back from the pre-import copy, or clearly reported as failed with the copy retained for the administrator.
- **Source unreachable during approval-time re-check**: the request is marked `failed` with the reason and can be re-approved later; nothing is applied.
- **Source item deleted or moved out of scope since the request was raised**: the request goes back to `open` with an updated preview showing the missing item.
- **Replay of a signed pull**: a pull message older than 5 minutes or already seen is refused.
- **Link revoked** on the source (trusted controller removed) or source removed from the target folder: subsequent tree listings, pulls and request re-checks fail with a clear message; existing open requests from that source cannot be applied.
- **Target plugin older than the one referenced in the bundle**: shown as a warning (non-blocking) on the affected item.
- **Bundle contains folder-level security settings** (e.g. folder-scoped authorization properties) or other settings a user could only change with additional permission by hand: subject to the same check as editing them by hand; if the importer lacks it, apply is blocked.
- **Exporter lacks Item/Configure on some items in an exported folder**: those items are exported with secrets redacted; items the exporter cannot see at all are omitted; the manifest records both.
- **Import at the root**: only for users with Overall/Administer.

## Requirements *(mandatory)*

### Functional Requirements

#### Bundles and export

- **FR-001**: The system MUST define a documented bundle file format that contains, for each included item, its configuration at the item's path relative to the export root (folders include their own configuration and all included nested items), plus a manifest listing item paths and types, the source controller's root URL and identity fingerprint, the exporting user, export time, the plugin versions referenced, and which items had their secrets redacted.
- **FR-002**: Users MUST be able to export any job or folder they can view the configuration of (Item/ExtendedRead) from the item's page, via an HTTP endpoint and via a CLI command. Exporting a folder MUST include only nested items the user can see.
- **FR-003**: An export MUST include usable secret values for an item only when the exporting user holds Item/Configure on that item. For items where the user holds only Item/ExtendedRead, secret values MUST be redacted exactly as they are in today's read-only configuration view.
- **FR-004**: Included secret values MUST be stored in the bundle encrypted with a key derived from a passphrase the exporter supplies, using authenticated encryption and a slow, salted key derivation (AES-256-GCM, PBKDF2-HMAC-SHA256, at least 600,000 iterations, random salt and nonce per bundle), so that the secrets are unreadable without the passphrase. Plaintext secrets MUST never be written to the bundle, to logs, or to staging storage.
- **FR-005**: The passphrase MUST only be accepted in the body of a POST request (form field or CLI standard input / prompt), never in a URL query string, and MUST be subject to a minimum length (12 characters) when the bundle contains secrets.
- **FR-006**: Credentials referenced by ID from the credentials store MUST NOT be exported; only the reference is carried.
- **FR-007**: The system MUST provide a CLI command to inspect a bundle (list items, manifest, and — given the passphrase — which secret fields are present) without importing it. The format documentation MUST allow third-party tools to inspect and diff bundles.

#### Import, preview and apply

- **FR-008**: Users MUST be able to import a bundle into any folder from the folder page, an HTTP endpoint and a CLI command; import at the root of the controller MUST require Overall/Administer. Items MUST be placed under the destination folder at their relative paths.
- **FR-009**: Before anything changes, the system MUST show a preview with one row per item: **create**, **update**, **unchanged** or **blocked** (with reason), a side-by-side configuration diff with secret values masked as `••••` and changed secrets indicated, missing plugins, older plugin versions, missing credential IDs, and label expressions matching no agent.
- **FR-010**: Apply MUST be an explicit, CSRF-protected action by the user (or an API call with `apply=true` authenticated by the user's API token or session with a valid crumb). The preview and apply MUST run with the permissions of the user performing them.
- **FR-011**: Permission checks MUST match what the user could do by hand for each affected item:
  - creating an item requires Item/Create on the folder it is created in (for nested folders created by the import, the check is made on the user's permissions as they would apply to the new parent);
  - updating an existing item (job or folder) requires Item/Configure on that item;
  - any configuration a user could only change by hand with additional permission (for example security-related folder properties) requires that same additional permission.
  If any row fails a permission check, the whole import MUST be blocked and the preview MUST say which item and which permission.
- **FR-012**: When an item already exists at the same path, apply MUST replace its configuration in place, keeping its build history, next build number and workspace. For existing folders the folder's own configuration is updated as well as its included items, except the folder's protected flag and linked sources, which MUST always be kept from the target. Items on the target that are not in the bundle MUST be left untouched.
- **FR-013**: New items MUST NOT take a next build number from the bundle (they start at 1).
- **FR-014**: Apply MUST be all-or-nothing: if any item fails, all items already written MUST be restored from a pre-import copy, and newly created items MUST be removed. The user MUST be told which item failed and why.
- **FR-015**: The system MUST reject unsafe bundles before staging completes: entries with path traversal, absolute paths, links, invalid item names, more than the configured maximum compressed size (default 200 MB), excessive uncompressed size or entry count, or a missing/invalid manifest.
- **FR-016**: Staged bundles MUST be readable only by the controller, MUST be bound to the user who staged them (another user cannot view or apply someone else's staged preview), and MUST be deleted after apply or after the configured retention (default 24 hours).
- **FR-017**: Secret values MUST be re-encrypted with the target controller's own secret key when applied; they MUST never appear in plaintext in the preview, API responses or history.

#### Linked controllers and pulls

- **FR-018**: A folder owner (Item/Configure on the folder) MUST be able to add, edit, test and remove named source controllers on that folder by entering a name and the source's root URL. The system MUST retrieve the source's identity public key and show its fingerprint for out-of-band comparison, and MUST show the target controller's own fingerprint so it can be sent to the source administrator.
- **FR-019**: Adding or testing a source MUST be a POST action restricted to folder owners and MUST NOT turn the controller into a general-purpose fetcher: only `http`/`https` URLs are accepted; redirects are followed only to the same scheme and host (up to 5 hops) unless the administrator has allowed additional hosts; the response is parsed only as an identity page; and on failure the user sees a categorised error (HTTP status code, final host, "not a Jenkins identity page", "redirected off-host", "TLS error", "timeout") but never the response body. Connections MUST use the controller's configured proxy settings.
- **FR-020**: On the source controller, an administrator (Overall/Administer) MUST be able to accept a target controller by pasting its fingerprint under the controller's management pages, and when accepting MUST specify (a) one or more source folders the target may read from and (b) the target folder path(s) the target may pull into. The administrator MUST be able to list, edit and revoke trusted controllers. This is the only administrator step required per link.
- **FR-021**: Users with Item/Create on a folder with a linked source MUST be able to browse the source's items within the accepted scope and pick jobs or folders to pull. The browse listing and the pull MUST be requested by the target controller, signed with the target's identity key, and MUST include the requesting target folder, the item list, a timestamp and a unique nonce.
- **FR-022**: The source MUST answer a browse or pull only if the signature verifies against a trusted controller's key, the timestamp is within 5 minutes, the nonce has not been seen within that window, the target folder is within that trusted controller's accepted target scope, and every requested item is within the accepted source scope. Any other request MUST be refused without revealing which check failed beyond "not authorised".
- **FR-023**: A pulled bundle MUST carry secrets encrypted to the requesting target controller's identity key (no passphrase), and MUST then go through the same preview, permission checks and apply as an uploaded bundle (FR-009 – FR-017). The pull MUST be recorded on the target with the target user who initiated it.
- **FR-024**: The target MUST verify that the source's identity at pull time matches the fingerprint confirmed when the source was added, and refuse otherwise.
- **FR-025**: On the source, the system MUST record each served pull (requesting controller, target folder, items, time) in a log visible to administrators.

#### Browser hand-off ("Promote to…")

- **FR-026**: On a source controller, a user with Item/Configure on an item MUST be able to choose **Promote to…** a trusted target controller and a destination folder. The source MUST build a bundle with secrets encrypted to the target's identity key and send the user's browser to the target with that bundle.
- **FR-027**: The target endpoint that receives a hand-off MUST only stage the bundle and show its preview; it MUST NOT apply, MUST NOT create a promotion request, and MUST ignore `apply=true`. Applying (or raising a request) MUST be a separate CSRF-protected action by the signed-in target user. The general import endpoint MUST remain CSRF-protected; only the stage-only hand-off endpoint may be exempt from the crumb check.
- **FR-028**: Hand-off bundles MUST be accepted only if their manifest is signed by a controller the target lists as a source on the destination folder.

#### Protected folders and promotion requests

- **FR-029**: A folder owner (Item/Configure) MUST be able to mark a folder protected and unprotect it. Changes to the protected flag MUST be recorded in the folder's history.
- **FR-030**: Any import, pull or hand-off whose items include a protected folder itself, or any item inside a protected folder, MUST NOT apply directly; it MUST create a promotion request for the nearest protected folder, holding the source, item list, the exact bundle content (by content fingerprint) and its preview.
- **FR-031**: A promotion request MUST be approvable only by a user who holds Item/Configure on the protected folder and is not the requester. The approver's own permissions (per FR-011) MUST also be sufficient for every item at apply time.
- **FR-032**: An approval MUST bind to the exact content shown to the approver (the content fingerprint of every item), not only to the item list. At apply time, for requests from linked sources the system MUST re-pull the listed items; if any item's content differs from the approved content, the request MUST NOT be applied and MUST return to `open` with the new preview, requiring a fresh approval.
- **FR-033**: The requester MUST be able to **Refresh preview** on an open request to re-pull from the source; any refresh MUST clear any existing approval. Requests MUST NOT be refreshable while `applying`.
- **FR-034**: Requests not approved within the configured expiry (default 7 days) MUST become `expired`. Requests MUST follow the lifecycle `open` → `approved` → `applying` → `applied` | `failed` (back to `open` on content change), and `open` → `expired` | `withdrawn` (by requester).
- **FR-035**: Users MUST be able to list, view, approve, refresh and withdraw requests via UI, HTTP API and CLI, each subject to the rules above.

#### History, configuration and observability

- **FR-036**: Each created or updated item MUST get a **Promotion history** entry: importing user, time, source (link name or uploaded file fingerprint), requester and approver for requests, and outcome. Users with Item/Read see the summary; the manifest and the diff require Item/ExtendedRead.
- **FR-037**: The system MUST provide an extension point notified on export, pull served, import applied, request opened/approved/refreshed/expired, so audit plugins can record them.
- **FR-038**: Administrators MUST be able to configure maximum bundle size (default 200 MB), staging retention (default 24 h), request expiry (default 7 days) and additional allowed redirect hosts for source identity checks.
- **FR-039**: The system MUST count bundles exported, imported (create/update split), pulls, requests opened/approved/expired and preview-to-apply time, and MUST provide detailed logging of signature verification and import steps without logging secrets or passphrases.
- **FR-040**: Promotion actions MUST be shown only to users who hold the permission required for them.

### Key Entities

- **Bundle**: a portable file holding item configurations, a manifest and an encrypted secrets section; identified by a content fingerprint.
- **Manifest**: metadata of a bundle — item paths and types, source controller URL and identity fingerprint, exporting user, export time, plugin versions, redacted-secret markers, and (for pulls/hand-offs) the signing controller.
- **Source Link** (on a target folder): name, URL, confirmed source identity fingerprint and public key.
- **Trusted Controller** (on a source): name, identity fingerprint and public key, accepted source scope (folders), accepted target scope (target folder paths), accepted-by, accepted-at.
- **Staged Import**: a staged, not-yet-applied bundle with its preview, owning user, origin (upload, pull, hand-off) and expiry.
- **Promotion Request**: id, protected folder, source (link name or uploaded-file fingerprint), item list, per-item content fingerprints, requester, approver, state, created/approved times, preview shown at approval.
- **Promotion History Entry**: per item — user, time, source, requester/approver, manifest, diff, outcome.
- **Protected flag**: per-folder setting enabling the request/approval flow for the folder and everything inside it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can promote a single job from a linked controller — from opening the picker to completed apply — in under 2 minutes (median), with no administrator involvement after the one-time link.
- **SC-002**: 100% of stored secret values in a job exported by a user with Item/Configure are present and correct on the target after import or pull, with nobody re-entering them.
- **SC-003**: Updating an existing job through import or pull keeps 100% of its build records, its next build number and its workspace.
- **SC-004**: A folder of at least 312 jobs in nested folders can be exported and imported in a single operation, and its preview is shown within 60 seconds.
- **SC-005**: In tests, no user can obtain, through export, import, pull, hand-off or request approval, any secret value, configuration change or item they could not obtain or make by hand with their existing permissions (zero escalation findings in the security review).
- **SC-006**: 100% of changes landing in a protected folder have been approved by a person other than the requester, and the content that landed is identical to the content that person approved.
- **SC-007**: A failed apply leaves the target in exactly its pre-import state in 100% of fault-injection tests.
- **SC-008**: Support tickets tagged `secrets/lost-after-copy` drop by 80% within two quarters of the LTS release that includes the feature.

## Decisions & Deviations from the PRD

These were made without stakeholder input (none available) and should be reviewed by product and security.

1. **Secrets in exports require Item/Configure, not Item/ExtendedRead (PRD FR-2/FR-3).** Today, users with only ExtendedRead see secret values redacted in `config.xml`. The PRD notes developers commonly hold ExtendedRead across several teams' production folders; exporting decrypted secrets to them would let any developer extract other teams' production secrets — contrary to G4. ExtendedRead users can still export, with secrets redacted.
2. **Updating an existing item requires Item/Configure on it (PRD §8 says Item/Create on the folder).** Updating a job by hand requires Configure; requiring only Create would let a sandbox-level user overwrite jobs they cannot configure. Folder-level settings that need extra permission by hand need it here too.
3. **Linked-controller trust is scoped (PRD FR-10/FR-12, §6.2).** The PRD's trust is controller-wide and pulls run as the system on the source, so any user with Item/Create on any target folder could pull — and receive working secrets of — any item on the source, and any folder owner on the target could add the source to their own folder. The source administrator now accepts a target with an explicit source-folder scope and target-folder scope; the target's signed request names the destination folder. This keeps Meridian's ask (no accounts on both controllers) while bounding what a link exposes.
4. **Approval binds to content, not just the item list (PRD FR-16/FR-17).** Re-pulling at apply time and keeping the approval valid if only the item list matches would let a requester change the job on the source after approval and land unreviewed content in production, defeating G5. Re-pull is kept (freshness), but if content changed, the request goes back for re-approval; Refresh clears approval.
5. **Imports that touch a protected folder from its parent are also protected, and imports never change a folder's protected flag or sources.** Otherwise protection could be bypassed by importing into the parent or by importing a folder config that switches protection off.
6. **No general crumb exclusion on `/promotion/import` (PRD FR-13).** Exempting the import endpoint from CSRF protection would let any website make a signed-in user's browser import — and, with `apply=true`, apply — attacker-chosen jobs. The hand-off instead goes to a stage-only endpoint that never applies; applying is a separate CSRF-protected click. Hand-off bundles must be signed by a linked source, and their secrets are encrypted to the target so they are never readable in the browser.
7. **Source URL checks do not echo response bodies (PRD FR-9).** Following arbitrary redirects and showing the first 2 KB of the response would let a folder owner read internal-network services (e.g. cloud metadata endpoints) through the controller. Diagnostics are categorised instead; redirects are limited to the same host unless an administrator allows others.
8. **Passphrase never in the URL (PRD §9 `GET …/export?passphrase=`).** Query strings end up in access logs, proxies and browser history. Export with a passphrase is a POST.
9. **Promotion history detail requires ExtendedRead (PRD §8 says Item/Read).** The diff and manifest reveal configuration that Read-only users cannot see today. The summary remains visible with Item/Read.
10. **Signed requests carry a nonce and are refused on replay**, in addition to the 5-minute timestamp window.

### Resolution of PRD open questions

1. **Carry `nextBuildNumber` when creating?** No; new items start at build 1 (FR-013).
2. **Older target plugin version?** Warning, non-blocking (FR-009); missing plugins are also a warning, since loading may still succeed — a load failure blocks atomically (FR-014).
3. **Naming "Promote" vs "Copy to controller"?** The spec uses "Promote"; UI labels are a design decision pending the 15 Jan user test and do not change requirements.
4. **Streaming for large exports?** Required in effect by SC-004 and the 200 MB limit; exports and imports must not need the whole bundle in memory (left to planning).

## Assumptions

- Controllers in a link can reach each other over HTTP(S) (target → source), directly or through the configured proxy; each has a stable instance identity key.
- Folder support (nested item groups) is available on controllers that use folders; the root of the controller acts as a folder for administrators.
- The documented bundle format is versioned; this release defines version 1 and rejects unknown major versions.
- Credentials-store contents are out of scope; jobs referencing missing credential IDs are imported with a warning and the user is expected to create those credentials separately.
- Out of scope (per PRD non-goals): copying build records, artifacts or workspaces; conversion to Job DSL/JCasC; agents, clouds, global configuration and global/system credential stores; plugin installation; two-way sync.
- Shipped in a weekly release without a feature flag; actions appear only for users with the relevant permission.
- Documentation deliverables: "Promoting jobs between controllers", "Bundle format reference", "Migrating from Job Import plugin", plus a security note describing the trust model and the decisions above.
- The constitution file in this repository is an unfilled template, so no project-specific governance constraints beyond the repository's existing contribution rules were applied.
