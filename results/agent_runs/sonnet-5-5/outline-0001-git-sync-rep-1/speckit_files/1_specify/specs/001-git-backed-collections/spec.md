# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD: Git-Backed Collections (Draft v0.6) — link an Outline collection to a folder in a Git repository (GitHub, GitLab, Gitea or another self-hosted Git server) and keep the two in sync both ways, using the Open Knowledge Format (Markdown with YAML front matter) on the Git side."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection and get a first import (Priority: P1)

Priya, who has *Manage* on the "Platform Runbooks" collection, opens Collection → Settings → Git. She chooses a provider, pastes the repository URL, supplies an access token (or relies on one embedded in the pasted URL), picks a branch and folder (default `docs/`) and a direction (*Two-way* by default, or *From Git only*). She runs **Test connection**, saves, and Outline imports the folder from the branch head.

**Why this priority**: Nothing else works without a link; the first import alone replaces the manual export/copy routine.

**Independent Test**: Link a collection to a test repository and confirm the folder's Markdown files appear as nested documents.

**Acceptance Scenarios**:

1. **Given** a collection manager and a reachable repository, **When** they save a valid link, **Then** a first full import runs and documents appear with the nesting implied by the folder structure (a folder's `index.md` is the parent document).
2. **Given** a failing connection, **When** they run Test connection, **Then** they see the failure reason (status code and a sanitized excerpt of the response) so they can tell a wrong token from a wrong URL or a proxy page.
3. **Given** a pasted URL containing `user:token@`, **When** the link is saved, **Then** the embedded credential is accepted, stored as a secret, and never shown again in clear text anywhere (form, badge, panel, logs, errors).
4. **Given** a self-hosted Git server on a private address, **When** the manager links it, **Then** it works without the Outline operator changing server-wide configuration, subject to FR-004.
5. **Given** a saved link, **When** the manager views the sync panel, **Then** they see the link's webhook URL and (for GitHub, GitLab, Gitea) the webhook secret to paste into the repository settings.

---

### User Story 2 - Pushes to Git update Outline (Priority: P1)

Marco pushes Markdown changes to the linked branch. Within seconds the changed files are reflected in the collection; removed files archive their documents; open editors see changes live. Marco needs no Outline account.

**Why this priority**: Core promise of the feature (G1, G2).

**Independent Test**: Send a signed push notification for the linked branch that adds, modifies and removes files and verify the documents.

**Acceptance Scenarios**:

1. **Given** a push to the linked branch that adds/modifies files under the linked folder, **When** the notification is received and authenticated, **Then** those files are fetched at the push's resulting commit and applied.
2. **Given** a push removing a file, **When** processed, **Then** its document is archived (not permanently deleted).
3. **Given** a push to a different branch, **When** received, **Then** it is ignored.
4. **Given** a notification that fails authentication, **When** received, **Then** it is rejected, nothing is fetched or changed, and no information about the link is revealed.
5. **Given** several pushes in quick succession, **When** processed, **Then** they apply in order for that link.
6. **Given** a file whose front matter carries a `resource` URL of a document in the linked collection, **When** the file is renamed or moved in Git, **Then** the same document is updated in place and moved to match, preserving history, comments, stars and inbound links; files without `resource` create new documents.
7. **Given** relative image paths, **When** imported, **Then** the images are read from the repository at the same commit; absolute image URLs are copied into Outline as attachments.

---

### User Story 3 - Outline edits are committed back to Git (Priority: P2)

Sam edits a runbook during an incident. For a two-way link, the change is committed to the branch (at most one commit per document per 60 seconds) with Sam as commit author and "Outline" as committer; moving a document moves the file; new documents get a `resource` URL in front matter on first commit.

**Why this priority**: Completes the two-way promise; Git-to-Outline carries most of the value alone.

**Independent Test**: Edit and publish a document in a two-way linked collection and verify one commit appears with the right author and file content.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** a document is published or edited, **Then** its file is committed within the debounce window with the editor's name/email as author.
2. **Given** several edits to one document within 60 seconds, **When** the window elapses, **Then** one commit contains the latest content.
3. **Given** the file changed in Git since the last sync, **When** Outline would commit, **Then** it does not overwrite; it commits the Outline version as `<name>.outline-conflict.md` and shows a conflict notice on the document.
4. **Given** a *From Git only* link, **When** documents are edited in Outline, **Then** nothing is committed.

---

### User Story 4 - Authorship and history are accurate (Priority: P2)

Changes from Git are credited to the commit author. If the commit author's email matches a workspace member, the change is that member's edit; otherwise it is recorded under the link owner labelled *via Git* with the commit author's name.

**Why this priority**: Lumen's primary ask (G4).

**Independent Test**: Push commits from a matching and a non-matching author and inspect revisions and activity.

**Acceptance Scenarios**:

1. **Given** a commit by an author whose email matches a member, **When** applied, **Then** revision author, "last edited by", activity and notifications show that member.
2. **Given** a non-matching author, **When** applied, **Then** the change shows the link owner labelled *via Git* with the author's name.
3. **Given** a matching member who lacks edit permission on the collection (for example a Viewer), **When** their commit is applied, **Then** the content change still applies (repository write access is the authority for Git-side edits) but the record shows *via Git* attribution rather than granting that member any additional Outline permission.

---

### User Story 5 - Readers see sync status (Priority: P2)

Everyone who can see a linked collection, including visitors of its public share, sees a "Synced with Git" badge showing repository URL (without credentials), branch, last synced commit and time, and an *Open in Git* link. Collection managers can open the sync panel for runs, webhook details and errors.

**Why this priority**: Tells readers where to propose changes (Orbit).

**Independent Test**: View a linked collection as a member, as a public share visitor and as a manager.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** a reader or public-share visitor views it, **Then** they see the badge with non-secret details only.
2. **Given** a non-manager, **When** they look at the link, **Then** they never receive the webhook URL, webhook secret, token, or raw request/response error detail.
3. **Given** a manager and a failed sync, **When** they open the panel, **Then** they see the failing request (method, URL without credentials, status) and a sanitized response excerpt, with secrets redacted. Readers see only a generic "last sync failed" state.

---

### User Story 6 - Link ownership and offboarding (Priority: P2)

The link belongs to its creator. Any collection manager can edit branch, folder and direction, rotate the token, take over ownership or unlink (stops syncing immediately; documents remain). When the owner is suspended or removed, the link stops applying changes under that person's identity until a collection manager takes over, with a clear notice in the panel and to managers.

**Why this priority**: Required for G5; prevents a departed person's access persisting.

**Independent Test**: Suspend the owner and confirm syncing pauses, then take over and confirm it resumes.

**Acceptance Scenarios**:

1. **Given** a suspended or removed owner, **When** a push arrives, **Then** it is held (not applied) and the panel shows "Owner unavailable — take over to resume"; after take-over, held pushes are applied in order.
2. **Given** a manager who takes over, **When** confirmed, **Then** they become owner and must supply or confirm the token; the previous owner's identity is no longer used.
3. **Given** a user who loses *Manage* on the collection, **When** they try to edit or unlink, **Then** they are refused.
4. **Given** a collection that is deleted or archived, **When** this occurs, **Then** the link stops syncing and secrets are discarded.

---

### User Story 7 - Workspace admin control (Priority: P3)

Dana can turn Git sync on or off in Settings → Features (on by default). When off, links are paused (not deleted), no pushes are applied and no commits made, and linking is unavailable.

**Independent Test**: Toggle the setting and verify webhooks and outbound commits stop and resume.

**Acceptance Scenarios**:

1. **Given** the workspace toggle off, **When** a push arrives or a document is edited, **Then** nothing syncs and the badge shows paused.
2. **Given** it is turned back on, **When** the next push arrives, **Then** syncing resumes from the last synced commit.

---

### Edge Cases

- Push to a deleted or force-pushed branch; `before` commit no longer exists — fall back to a full resync of the folder and note it in the run log.
- Very large pushes or repositories: processed in batches without blocking other work; status shows progress.
- Malformed front matter or non-UTF-8 files: file is skipped, run continues, error is listed per file.
- File paths that escape the linked folder (`..`, absolute paths) and images referenced outside the repository are rejected.
- A `resource` URL pointing to a document outside the linked collection, on another workspace, or that no longer exists: never updates or moves that document; the file is treated as a new document (and `resource` rewritten on next outbound commit).
- Two files claiming the same `resource`: the first in path order wins; the other is reported.
- Duplicate titles / folder-name clashes and very deep nesting.
- Outbound commit rejected (branch protection, token read-only): error recorded, no silent retry loop, manager notified in panel.
- Echo loops: a commit made by Outline must not re-import as a change.
- Repository URL that redirects, resolves to a different host, or to loopback/metadata addresses (see FR-004).
- Non-Markdown files other than images, LFS pointers and submodules are ignored.
- Collection already linked; link attempt on a second collection to the same repository folder (allowed, but two-way on overlapping folders is rejected to avoid conflicts).

## Requirements *(mandatory)*

### Functional Requirements

**Linking**

- **FR-001**: A user with *Manage* on a collection MUST be able to link it by providing provider (GitHub, GitLab, Gitea, Other Git server), repository HTTPS URL, optional access token, branch, folder (default `docs/`) and direction (Two-way default, or From Git only). One link per collection.
- **FR-002**: Credentials embedded in a pasted repository URL MUST be accepted, moved into protected secret storage, and stripped from the stored/displayed URL. Tokens and webhook secrets MUST never be returned by any read operation, logged, or included in error output (write-only; rotation replaces them).
- **FR-003**: *Test connection* MUST report success or failure inline, including status code and a sanitized, size-limited response excerpt, visible only to collection managers.
- **FR-004**: Outline MUST be able to reach self-hosted Git servers on private networks without server-wide configuration changes by the operator, while preventing the feature from being used to probe the internal network. Therefore: requests go only to the host in the link's repository URL; redirects to other hosts are not followed; loopback, link-local and cloud-metadata addresses are always refused; private-network access for a link host requires explicit action by a workspace admin (approving that host for Git sync in Settings → Features, a per-host allow-list that the operator never has to edit), and the Test-connection excerpt for non-Git-looking responses is truncated and never returns bodies from unapproved hosts. Hosts already permitted by the operator's existing private-address allow-list count as approved.
- **FR-005**: After saving, a first full import from the branch head MUST run.
- **FR-006**: Branch, folder and direction MUST be editable by any collection manager; changing folder or branch triggers a resync and MUST NOT delete existing documents.

**Webhooks**

- **FR-007**: Each link MUST have its own webhook URL. Every webhook request MUST be authenticated against a per-link secret, regardless of provider: GitHub/GitLab/Gitea requests via the provider's signature or token mechanism, and generic post-receive hooks via a per-link shared secret sent as a bearer credential. A request without valid authentication MUST be rejected. The link's configured provider decides the accepted mechanism; a request cannot select a weaker mechanism by omitting or changing provider headers. (This deliberately differs from the PRD's "unsigned generic hook" because an unauthenticated endpoint would let anyone who learns the URL rewrite documents.)
- **FR-008**: Webhook authentication failures MUST return a uniform response that does not reveal whether a link exists, and MUST be rate limited. Signature comparison MUST be constant time. Payload size MUST be limited.
- **FR-009**: The webhook URL and secret MUST be shown only to collection managers (not to all readers or public-share visitors); readers see status only. Managers can rotate the webhook secret.
- **FR-010**: Pushes to branches other than the link's branch MUST be ignored. Changes are applied as described by the push payload (added/modified files under the linked folder fetched at the resulting commit; removed files' documents archived); generic hooks sending only before/after commits are diffed between them. Payload paths are untrusted and MUST be validated against the linked folder.
- **FR-011**: Pushes MUST be queued and processed in order per link, idempotently (re-delivery of the same push does not duplicate changes).

**Applying Git content**

- **FR-012**: Files MUST be parsed as OKF (YAML front matter + Markdown). `title` sets the title; folders set nesting; a folder's `index.md` is the parent document.
- **FR-013**: A file whose front matter `resource` identifies a document **in the linked collection** MUST update and, if needed, move that document in place. A `resource` that identifies a document in any other collection or workspace, or is invalid, MUST be ignored for matching purposes (treated as a new document) and MUST never cause a read, write or move outside the linked collection.
- **FR-014**: Changes from Git MUST be applied as the link, never beyond its scope: they may only create, update, move and archive documents inside the linked collection, regardless of the owner's wider permissions. Content changes MUST propagate live to open editors.
- **FR-015**: Relative images MUST be read from the repository at the same commit, restricted to the repository and to image types; absolute image URLs MUST be copied as attachments using the standard guarded download path (private-address filtering applies).
- **FR-016**: Authorship follows User Story 4. Commit-author emails are unverified claims, so a match to a member MUST only affect attribution, never permissions, and MUST apply only to verified/primary workspace emails with exact case-insensitive equality. Where the repository host reports the push as made by an authenticated account whose email is verified, that is preferred.
- **FR-017**: Documents created or changed from Git MUST emit the same document events, revisions and notifications as edits made in Outline, plus sync run events.

**Sending to Git**

- **FR-018**: For two-way links, publishing, editing and moving documents MUST commit the OKF file (with `resource` front matter), debounced to one commit per document per 60 seconds, author = Outline editor, committer = "Outline"; commits made by Outline MUST NOT be re-imported.
- **FR-019**: Outline MUST NOT overwrite a file that changed in Git since the last sync; it MUST commit `<name>.outline-conflict.md` beside it and show a conflict notice on the document.
- **FR-020**: Outbound commits MUST only include documents the editor could read and that belong to the linked collection; drafts are not committed until published.
- **FR-021**: Outbound content MUST NOT include internal-only data (permissions, comments, secrets).

**Status and visibility**

- **FR-022**: Every linked collection MUST show the "Synced with Git" badge (credential-free repository URL, branch, last commit and time, *Open in Git*) to everyone who can see it, including public share visitors, and MUST show a paused/failed state when applicable.
- **FR-023**: Collection managers MUST be able to open a sync panel with recent runs, webhook details, owner and last error with request/response detail (redacted per FR-002). Non-managers MUST NOT receive this detail.

**Ownership and access**

- **FR-024**: The link records its owner. Managers can edit, rotate tokens, take over and unlink; unlinking stops syncing immediately and keeps documents.
- **FR-025**: If the owner is suspended or removed, syncing MUST stop acting under their identity (no continuing access via the stored credentials of a person who has been offboarded) until a manager takes over; inbound pushes are held and applied in order after take-over; outbound commits pause. Managers are told in the panel.
- **FR-026**: Taking over MUST require the taking-over manager to confirm the repository credential (supply a new token or explicitly reuse the existing one) and MUST be recorded as an event.
- **FR-027**: Workspace admins MUST be able to switch Git sync on or off for the workspace (default on), pausing but not deleting links. The feature is also gated behind a feature flag during the beta.
- **FR-028**: Content permissions in Outline are unchanged; linking MUST NOT widen access to any other collection or document.

**Observability**

- **FR-029**: Events `gitSync.created`, `gitSync.updated`, `gitSync.deleted`, `gitSync.run` (link, commit, files changed, duration) MUST be recorded alongside document events. Sync errors MUST be logged with link id, provider and failing request, with credentials redacted.

### Key Entities

- **Git Link**: one per collection; provider, credential-free repository URL, branch, folder, direction, owner, status, last synced commit/time, last error summary. Secrets (access token, webhook secret) held separately and write-only.
- **Sync Run**: a record of one inbound or outbound sync (trigger, commit, files changed, duration, outcome, errors).
- **Git-synced Document**: a document with a stable `resource` identity, a file path, and a last-synced content marker used to detect conflicts.
- **Commit Author Identity**: name and email on a Git commit, resolved to a workspace member (attribution only) or to the owner labelled *via Git*.
- **Conflict Copy**: a sibling file holding the Outline version when Git changed first.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A change pushed to the linked branch appears in Outline within 15 seconds for the median push and within one minute for 95% of pushes.
- **SC-002**: An edit made in Outline reaches Git within 90 seconds (60-second debounce plus delivery) for 95% of edits.
- **SC-003**: A manager can link a collection and see the first imported documents in under 5 minutes, from a cold start, for a repository of up to 500 files.
- **SC-004**: Fewer than 2 conflict copies per 1,000 syncs.
- **SC-005**: 100% of unauthenticated or wrongly authenticated webhook requests are rejected with no content change, and no secret (token, webhook secret, embedded URL credential) is ever visible to any user in any screen, response or log.
- **SC-006**: After an owner is suspended or removed, 0 changes are applied under their access; syncing resumes within one minute of a manager taking over.
- **SC-007**: Renaming or moving a file in Git preserves document history, comments, stars and inbound links in 100% of cases where the file carries a valid `resource`.
- **SC-008**: In acceptance testing with the four design partners' setups (GitHub, self-hosted GitLab, Gitea, public GitHub), each completes a link, an inbound push and (where two-way) an outbound edit without operator-side configuration.
- **SC-009**: Support tickets tagged `git` drop by 50% within two quarters of GA.

## Assumptions

- **Open question 1 (From Git only)**: documents stay editable in Outline; edits are overwritten by the next push touching that file, and the editor shows a notice. Read-only enforcement is deferred.
- **Open question 2**: one folder per collection in v1.
- **Open question 3**: 60-second debounce for outbound commits.
- **Open question 4**: first import runs as a sync run shown in the sync panel; appearing in Settings → Import is deferred.
- The PRD's unsigned generic webhook, readers seeing the webhook URL, unfiltered private-address access, ownership persisting after suspension, and email-based identity trust are replaced by FR-007, FR-009, FR-004, FR-025 and FR-016 respectively, because they would break goals G3 and G5 or allow unauthenticated content changes. Product should confirm.
- Git-side authority: anyone who can push to the linked branch can change the linked collection's documents; this is intended (G2) and is limited to that collection (FR-014).
- Workspace admins approve private hosts; hosts the operator already allows need no extra step.
- Only HTTPS repository URLs are supported. Only the Markdown/OKF format and images are synced; comments, reactions, permissions, LFS, submodules are out of scope.
- The workspace has a working background job system, and the Git provider's API is reachable from the Outline server.
- Beta uses a feature flag; GA enables the workspace toggle by default for new and existing workspaces.
