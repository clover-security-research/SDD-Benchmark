# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: `001-job-bundle-promotion`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Job Bundles & Controller-to-Controller Promotion (v1.4)"

## Overview

Teams running several Jenkins controllers (dev or sandbox, staging, production) today copy jobs between them with scripts or plugins. Secrets come out blank on the target, updates re-create jobs and lose build history, and anyone copying a job into production needs a Jenkins administrator. This feature lets teams:

- export a job or folder as a single **bundle** that carries its configuration and secrets;
- preview exactly what an import will change before anything is written;
- **promote** a job or folder from a linked controller in one action, updating existing jobs in place;
- mark folders **protected** so that changes into them need approval from a second person.

Scope is items (jobs and folders) and what is stored inside their configuration. Agents, clouds, global configuration, system credential stores, build records, artifacts and workspaces are out of scope. Promotion is one-way per action.

## Clarifications

### Session 2026-12-24

No live clarification was possible (no one was available to answer). The open questions in PRD §12 and the points where the PRD conflicts with its own goals were resolved as documented decisions in the **Assumptions** section, marked **[Decision]**. Each one should be confirmed by the product and security owners before the feature ships.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote a job from a linked dev controller to production (Priority: P1)

A release lead on the production controller opens a team folder, chooses to promote from a linked source controller, picks one job, reviews a preview of what will change, and applies it. The existing job keeps its build history and build numbers, and its secrets work on the target without being typed again.

**Why this priority**: This is the core value of the feature for the design partners (Corvane Bank) and the reason the feature exists. Everything else builds on bundles and the preview.

**Independent Test**: With two controllers linked, promote one existing job that has a password parameter and an SCM credential secret. Verify the preview lists it as "update", shows the changed configuration with secret values masked, and after apply the job's build number and history are unchanged and the job builds using its secrets without re-entry.

**Acceptance Scenarios**:

1. **Given** a folder on the target with a linked source controller and an existing job of the same path on the source with changed configuration and secrets, **When** the user promotes that job and reviews the preview, **Then** the preview shows the job as "update", lists the changed configuration with every secret value shown as masked characters, and shows no plaintext secret.
2. **Given** the same preview, **When** the user applies it, **Then** the job's configuration matches the source, its build history, next build number and workspace are unchanged, and its secrets work on the target without re-entry.
3. **Given** a job that is identical on source and target, **When** the user previews a promotion of it, **Then** the preview marks it "unchanged" and applying it changes nothing.

---

### User Story 2 - Promote from the dev side with a browser handoff (Priority: P1)

A developer on the dev controller opens a job and chooses "Promote to…" a linked production controller. Their browser opens the production controller's preview page, already loaded with the bundle, signed in with their own session there. They review and apply on production.

**Why this priority**: Lets developers start a promotion without holding a production-side workflow of their own, and is one of the three design partners' asks (Meridian Rail). Equally critical to Story 1 for the same reason.

**Independent Test**: From a job on controller A with a link to controller B, use "Promote to…" B. Verify the browser arrives on B's preview page, the bundle is pre-loaded, and nothing is written to B until a signed-in user on B clicks Apply.

**Acceptance Scenarios**:

1. **Given** a signed-in user on A with rights to the job and a signed-in session on B with rights to the destination folder, **When** the user chooses "Promote to… B", **Then** the browser lands on B's preview for the bundle of that job, and B has changed nothing yet.
2. **Given** the user has no session on B, **When** the handoff opens, **Then** B asks them to sign in and the preview is shown after sign-in, with nothing applied.
3. **Given** the handoff form arrives from another site, **When** it is submitted to B, **Then** B stages a preview only and does not apply, and the user must press Apply themselves.

---

### User Story 3 - Protected folder requires a second approver (Priority: P1)

A folder owner marks a release folder as protected. A developer's promotion into that folder becomes a promotion request. A different member of the team with change rights on the folder approves it, and the change lands.

**Why this priority**: The second-approver control is a stated requirement for the Ostrava Logistics release process and is a security control for production; without it, the promotion feature weakens change control.

**Independent Test**: Mark a folder protected. Have user A request a promotion into it. Verify nothing is applied, a request is listed, user A cannot approve it, and user B can approve it, after which the change lands.

**Acceptance Scenarios**:

1. **Given** a protected folder, **When** a user imports or promotes an item into it, **Then** nothing is written to the folder and a promotion request is created holding the source, the item list and the preview.
2. **Given** an open request, **When** its requester tries to approve it, **Then** approval is refused.
3. **Given** an open request, **When** a different user with change rights on the folder approves it, **Then** the change is applied and the request is marked applied with both users recorded.
4. **Given** an approved request whose source content has changed since approval, **When** apply is attempted, **Then** the change is not applied, the request returns to open with the new preview, and a fresh approval is needed.

---

### User Story 4 - Try a job in a sandbox with its secrets (Priority: P2)

A developer exports a job from production as a bundle, enters a bundle passphrase, and imports it into their team's sandbox folder on the dev controller. The job's secrets work there after the passphrase is entered once.

**Why this priority**: Enables safe experimentation and a manual, portable copy path. Valuable, but the linked-controller flow (Stories 1–2) delivers the main outcome first.

**Independent Test**: Export a job with secrets from controller A with a passphrase, then import the file into a sandbox folder on controller B with the same passphrase. Verify the job exists on B with working secrets and that a wrong passphrase is rejected before anything is written.

**Acceptance Scenarios**:

1. **Given** a job with secrets and a passphrase, **When** the user exports it, **Then** the downloaded bundle contains no plaintext secret, and its contents can be inspected with the passphrase.
2. **Given** a bundle and the correct passphrase, **When** it is imported into a folder where the user has create rights, **Then** the preview is shown and, after apply, the job's secrets work on that controller.
3. **Given** a bundle and a wrong passphrase, **When** the import runs, **Then** it fails before any item is written and says that the passphrase is wrong.

---

### User Story 5 - Move a whole team folder (Priority: P2)

An administrator exports a large folder with nested folders (hundreds of jobs) and imports it onto a new controller, which creates the folders and jobs with their secrets.

**Why this priority**: Needed for controller splits and backups (Tessellate Games). Lower frequency than promotion, so it follows Stories 1–3.

**Independent Test**: Export a folder containing at least 300 jobs and three nesting levels. Import it into an empty folder on another controller. Verify every item exists with the same relative path and the preview listed all of them as "create".

**Acceptance Scenarios**:

1. **Given** a folder the user can view, **When** the user exports it, **Then** the bundle contains every nested item the user can see and no item the user cannot see.
2. **Given** a bundle of a folder tree and an empty destination folder, **When** the import is applied, **Then** all folders and items exist at the same relative paths and the build history of existing target items is untouched.
3. **Given** a bundle that exceeds the configured maximum size, **When** the user tries to export or import it, **Then** the operation is refused up front with a message naming the limit.

---

### User Story 6 - Scripted release with an API token (Priority: P2)

A release tool calls the import API with a bundle, a passphrase and an automation user's token, asking for apply in one call, after a change ticket is approved.

**Why this priority**: Lets teams automate releases, and it must follow the same permissions as the UI.

**Independent Test**: Call the import with `apply` set, using a token of a user with create rights on the destination and no rights elsewhere. Verify the item changes and its history names that user.

**Acceptance Scenarios**:

1. **Given** a token for a user with create rights on the destination folder, **When** the release tool imports with apply, **Then** the items are applied and the history entry names that user.
2. **Given** a token for a user without create rights, **When** the same call is made, **Then** it is refused and nothing is written.
3. **Given** the destination folder is protected, **When** the same call is made with apply, **Then** a promotion request is created instead of applying and the response says so.

---

### User Story 7 - Refresh a pending request after a source fix (Priority: P3)

The requester of an open request fixes the job on the source controller and presses "Refresh preview" so the request shows the new version, without raising a new request.

**Why this priority**: Convenience that avoids re-raising requests; the core flow works without it.

**Independent Test**: Open a request for a linked job, change the job on the source, press Refresh preview, and verify the request's preview now shows the new content and its id is unchanged.

**Acceptance Scenarios**:

1. **Given** an open request, **When** the requester presses Refresh preview, **Then** the preview is re-read from the source and the request keeps its id and state.
2. **Given** an open request, **When** anyone other than the requester presses Refresh preview, **Then** it is refused.

---

### User Story 8 - Link a source controller once (Priority: P2)

A folder owner adds a source controller to a folder by name and URL, checks its identity fingerprint, and the source administrator accepts the link once. After that, the owner can promote without asking an administrator again.

**Why this priority**: Required for Stories 1, 2, 3 and 7 to work across controllers, but it is a one-time setup.

**Independent Test**: Add a source to a folder, confirm the fingerprint matches the one shown on the source, accept it on the source, then promote an item successfully without any administrator action on the target.

**Acceptance Scenarios**:

1. **Given** a source URL that serves a Jenkins identity page, **When** the owner adds it, **Then** the fingerprint is displayed for comparison.
2. **Given** a source URL that redirects (for example through an SSO gateway), **When** the owner adds it, **Then** the redirects are followed and the identity page is found.
3. **Given** a source URL that returns a login page or a non-Jenkins page, **When** the owner adds it, **Then** the form shows the HTTP status and the first 2 KB of the response so the owner can see what went wrong.
4. **Given** a link not yet accepted on the source, **When** the target tries to list or pull items, **Then** the pull is refused with a clear message and nothing is returned.
5. **Given** an accepted link, **When** the source administrator removes it, **Then** later pulls over that link are refused.

---

### Edge Cases

- A bundle contains an item whose configuration cannot be loaded on the target: no item from that import is left applied (all-or-nothing).
- An item in the bundle references a plugin the target does not have: preview warns about it; apply still proceeds unless the configuration cannot be loaded.
- An item references a credential ID that does not exist on the target: the preview lists the ID; the import is not blocked by it.
- A label expression matches no node on the target: the preview warns; the import is not blocked.
- A target folder already contains items not in the bundle: those items are left untouched.
- The destination folder path does not exist on the target: missing folders on the path are created as part of the import and shown as "create" in the preview.
- A pull request's timestamp is older than 5 minutes, or its signature does not match a trusted controller: the source refuses the request.
- The same bundle is applied twice: the second preview shows "unchanged" for every item.
- An approved request is never applied and is not approved within 7 days of creation: it expires.
- The source controller goes offline between preview and apply of a request whose apply re-reads from the source: apply fails, the request is marked failed, and nothing is written.
- The user's rights are removed between preview and apply: apply is refused.
- A bundle is opened for inspection with the wrong passphrase: inspection fails without revealing any content beyond the manifest.

## Requirements *(mandatory)*

### Functional Requirements

**Bundles and export**

- **FR-001**: System MUST package a job, or a folder with everything inside it, as a single bundle file that contains each item's configuration at its relative path, folder configurations for folders, and a manifest listing item paths and types, the source controller's address and identity fingerprint, the exporting user, the export time, and the plugin versions the configurations reference.
- **FR-002**: System MUST offer "Export bundle" on every job and folder, and as an equivalent API and command-line operation. Export MUST be available to any user who can view an item's configuration, and a folder export MUST include only the items that user can see.
- **FR-003**: System MUST protect secrets in a bundle with a passphrase chosen by the exporter. Secret values MUST NOT appear in plaintext anywhere in the bundle. The passphrase MUST be accepted only in the request body or form, never in a URL.
- **FR-004**: System MUST document the bundle format, including how secrets are protected, so that operations staff can inspect and compare bundles with their own tools given the passphrase.
- **FR-005**: System MUST NOT export credentials that are referenced by ID from the credentials store; it MUST list the referenced IDs so the importer can see which ones the target lacks.
- **FR-006**: System MUST refuse an export or import larger than the configured maximum bundle size, before writing or returning any content.

**Import and preview**

- **FR-007**: System MUST offer "Import bundle" on every folder (and on the root for administrators), and as an equivalent API and command-line operation. Items MUST be placed under the folder the import runs on, keeping their relative paths.
- **FR-008**: System MUST show a preview before anything is written. The preview MUST list, for each item, whether it will be created, updated or left unchanged; a side-by-side comparison of configuration changes with every secret value masked; missing plugins; referenced credential IDs that do not exist on the target; and label expressions that match no node.
- **FR-009**: System MUST NOT write any item until the user confirms the preview with Apply. The API MUST offer a single call that previews and applies together, for scripts.
- **FR-010**: System MUST, on update of an existing item, replace its configuration with the bundle's while keeping its build history, next build number and workspace. For an existing folder, its own configuration MUST also be updated. Items on the target not present in the bundle MUST be left untouched.
- **FR-011**: System MUST apply an import all-or-nothing: if any item cannot be applied, every item already written by that import MUST be restored to its prior state.
- **FR-012**: System MUST, when a passphrase-protected bundle is imported, ask for the passphrase once and re-protect the secrets with the target controller's own protection. The passphrase is never stored.
- **FR-013**: System MUST refuse an import whose passphrase is wrong before writing anything.

**Linked controllers and promotion**

- **FR-014**: System MUST let a folder owner add a source controller to a folder by name and root address, show the source's identity fingerprint for comparison, and offer "Test connection" at any time.
- **FR-015**: System MUST follow redirects when fetching a source's identity. If the response is not a Jenkins identity page, System MUST show the HTTP status and the first 2 KB of the response to the owner.
- **FR-016**: System MUST show the target's own identity fingerprint so the source administrator can accept the link, and the source administrator MUST be able to accept it in a single step on the source. No other administrator action is required for links (see Assumptions for the trust scope).
- **FR-017**: System MUST let a user promote from a linked source by browsing the source's items as a tree and selecting jobs or folders, then reviewing the preview (FR-008) and applying (FR-009).
- **FR-018**: Pulls from a linked source MUST be performed by the target controller, not by the user, so the user needs no account on the source. Every pull MUST be authenticated by the target's identity and the source MUST refuse unauthenticated, unsigned, stale (older than 5 minutes) or untrusted pulls.
- **FR-019**: System MUST deliver secrets in a pulled bundle protected to the target controller's identity, so no passphrase is typed for pulls, and MUST re-protect them with the target's own protection on apply.
- **FR-020**: System MUST offer "Promote to…" on a job or folder, listing the controllers linked to the current controller. Choosing one MUST open that controller's preview page in the user's browser with the bundle loaded. Nothing MUST be applied on the target until a signed-in user there confirms Apply.
- **FR-021**: The target MUST accept the browser handoff only as a request to stage a preview. The handoff MUST NOT be able to apply, and it MUST NOT be exempt from protection for any other operation.

**Protected folders and promotion requests**

- **FR-022**: System MUST let a folder owner mark a folder as protected. Imports and promotions into a protected folder, or any folder inside it, MUST create a promotion request instead of applying.
- **FR-023**: A promotion request MUST hold its source, item list, requester, the preview shown at request time, and its state (open, approved, applying, applied, failed, expired).
- **FR-024**: Only a user with change rights on the protected folder who is not the requester MUST be able to approve a request. Approval MUST record the approver and the time.
- **FR-025**: Approval MUST be bound to the exact content that was previewed. When an approved request from a linked source is applied, System MUST re-read the items from the source; if the content differs from what was approved, the apply MUST NOT happen, and the request MUST return to open with the new preview for a fresh approval.
- **FR-026**: The requester MUST be able to refresh an open request's preview from its source without creating a new request. Only the requester MUST be able to do this.
- **FR-027**: A request not approved within 7 days of creation MUST expire and MUST not be applicable.
- **FR-028**: Applying a request MUST re-check the apply-time rights of the approver and requester, the current protected state of the folder, and the link's trust status; if any fails, the apply MUST be refused.

**History and audit**

- **FR-029**: System MUST record, for every created or updated item, a history entry showing who imported it, the source (linked controller name or uploaded file identity), the manifest, the preview diff and, for requests, who requested and who approved.
- **FR-030**: System MUST show each item's promotion history on a "Promotion history" page, visible to anyone who can read the item.
- **FR-031**: System MUST record every import, pull and approval so that audit tooling can consume them through an extension point.

**Permissions**

- **FR-032**: Import, promotion and pull actions MUST require the same permissions a user would need to do the same change manually in the UI: Item/Create on the destination folder to create or update items, and Item/Configure on the folder to manage its links or protected flag. Import MUST NOT grant any permission beyond these.
- **FR-033**: Only a user with administrative rights on a controller MUST be able to accept a trusted controller on that controller.
- **FR-034**: An import run with an automation user's API token MUST be recorded under that user.

**Operations**

- **FR-035**: Administrators MUST be able to set the maximum bundle size (default 200 MB), the staging retention (default 24 hours) and the request expiry (default 7 days) in a single settings area.
- **FR-036**: Staging data for an import MUST be deleted after apply or after the retention period, whichever comes first.
- **FR-037**: System MUST keep counts of bundles exported, imports (created and updated), pulls, and requests opened, approved and expired, and MUST record the median time from preview to apply.
- **FR-038**: The feature MUST ship without a feature flag and MUST show its actions only to users who hold the permissions above.

### Key Entities

- **Bundle**: A single exported package of one or more items. Attributes: items included, manifest (source address, source identity fingerprint, exporting user, export time, plugin versions), protected secret values.
- **Bundle Item**: One job or folder inside a bundle. Attributes: relative path, type (job or folder), configuration.
- **Source Link**: A named connection from a folder to a source controller. Attributes: name, root address, source identity fingerprint and public key, linked controller's acceptance status.
- **Trusted Controller**: A controller that a source has accepted to pull from it. Attributes: name, fingerprint, public key, accepting administrator, acceptance time.
- **Protected Folder Mark**: A flag on a folder that routes changes into it through approval.
- **Promotion Request**: A pending or completed change into a protected folder. Attributes: identifier, destination folder, source (link name or uploaded bundle identity), item list, requester, approver, state, preview shown, timestamps.
- **Promotion History Entry**: A record on an item of who changed it, from where, when, the diff and any approval.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can promote one existing job from a linked controller to another, from preview to applied, in under 2 minutes, measured as the median across users in the design-partner trials.
- **SC-002**: After promoting an existing job, its build history and next build number are unchanged in 100% of trial promotions.
- **SC-003**: Secrets in a promoted job work on the target without re-entry in 100% of promotions of jobs that reference only secrets stored in the job or the bundle (credentials referenced by ID excluded).
- **SC-004**: In 100% of tests, no plaintext secret value appears in an exported bundle, in a preview, in history, or in logs.
- **SC-005**: In 100% of tests on protected folders, no change lands without an approval by a different user, including the case where the source changed after approval.
- **SC-006**: A user with no account on the source controller can promote from it after the one-time link is accepted, in 100% of trials.
- **SC-007**: Importing a folder tree of 300 or more items on the design partner's test controller completes successfully with every item at its correct relative path.
- **SC-008**: Within two release cycles after release, support tickets tagged for lost secrets after a copy fall by 80% compared with the 12 months before release.

## Assumptions

Decisions taken where the PRD was open (PRD §12) or where two PRD requirements conflict. Each is marked **[Decision]** and should be confirmed by the product owner (Hanna Lindqvist) and the security reviewer before build.

- **[Decision — PRD §12.1] Build number on create**: Bundles do not carry `nextBuildNumber`. A newly created item starts from the target's default (build #1). Only updates keep the target's build number (FR-010).
- **[Decision — PRD §12.2] Plugin version differences**: A plugin that is missing or older on the target is shown as a warning in the preview and does not block apply. Only a configuration that cannot load blocks apply (FR-011).
- **[Decision — PRD §12.3] Naming**: The user-facing action names follow the PRD: "Promote to…", "Promote from…", "Export bundle", "Import bundle". The "Copy to controller" alternative is not adopted; the five-user naming test result can change labels without changing behaviour.
- **[Decision — PRD §12.4] Large exports**: The spec requires a size limit (FR-006) and an all-or-nothing result, but does not require streaming. How large exports are built is a planning decision.
- **[Decision — conflict: G5 vs FR-16] Approval binds to content**: The PRD says an approval stays valid while the item list is unchanged, which would let a source change land without a second look and defeat G5. This spec binds approval to the previewed content instead (FR-025). The freshness goal is still met: the request is re-previewed with the latest content and approved again, rather than applying a silently changed version.
- **[Decision — conflict: G4 vs FR-2 and FR-19] Secret-bearing export by ExtendedRead users**: The PRD grants export, including decrypted secrets protected by a passphrase, to anyone with Item/ExtendedRead, which is more than a user can do by hand today. This spec keeps the PRD's rule because Story 4 depends on it, but **flags it as a security decision** for review. If the security reviewer requires a stronger right for secret-bearing export, FR-002 changes and nothing else in this spec does.
- **[Decision — trust scope of a linked controller] Pull scope**: Accepting a trusted controller lets that controller pull any item the target asks for, including the secrets of those items, with no per-user check on the source. This is the PRD's design (FR-018, FR-019). The acceptance step MUST state this plainly to the source administrator (FR-016). Narrowing the grant to folders or items is a recommended follow-up and is not part of this version.
- **[Decision — PRD §6.2 / security] Staging and browser handoff**: The browser handoff can only stage a preview on the target (FR-021), so a cross-site form cannot apply a change. This keeps the PRD's exemption from the request-forgery check limited to the staging step.
- **[Decision — PRD §9] Passphrase transport**: The PRD example puts the passphrase in a URL query. This spec forbids it (FR-003), because URLs are written to logs and browser history.
- **[Decision — Story 6 / G6] Automation identity**: Scripted imports are attributed to the token's user (FR-034).
- **Users and roles**: Developers, folder owners, release approvers and administrators are the users described in PRD §3, and the permissions are those in PRD §8. Existing Jenkins permission rules are reused; no new roles are introduced.
- **Existing infrastructure**: The controller's own identity key pair and its proxy-aware outbound HTTP settings are reused for pulls and the identity fetch.
- **Folder creation**: Missing folders on the destination path are created by the import and appear as "create" in the preview.
- **Items with no configuration change**: Items whose configuration is identical to the target's are reported as "unchanged" and are not rewritten.
- **Defaults**: Maximum bundle size 200 MB, staging retention 24 hours, request expiry 7 days, unless an administrator changes them (FR-035).
- **Out of scope for this version**: Two-way sync, converting jobs to Job DSL or JCasC, moving agents, clouds, global configuration or system credential stores, plugin installation, copying build records, artifacts or workspaces, and per-item narrowing of a controller link.
- **Dependencies**: Design-partner trials (Corvane Bank, Meridian Rail, Ostrava Logistics, Tessellate Games) are needed to validate SC-001, SC-006 and SC-007. The LTS baseline target (June 2027) is a release constraint, not a dependency of this specification.
