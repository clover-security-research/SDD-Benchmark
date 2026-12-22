# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Git-Backed Collections' (Draft v0.6): link an Outline collection to a folder in a Git repository on GitHub, GitLab, Gitea or a self-hosted Git server, and keep the two in sync both ways. Changes pushed to the linked branch are imported into Outline, and edits made in Outline are committed back. The Git side uses the Open Knowledge Format (OKF) bundle that Outline already exports."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection and import a Git folder (Priority: P1)

Priya manages the "Platform Runbooks" collection. She opens the collection's Git settings and chooses the provider. She enters the repository URL, an access token, the branch and the folder (`docs/runbooks`), and picks a sync direction. She tests the connection and saves. Outline then imports every Markdown file in that folder at the branch head into the collection and keeps the folder structure as document nesting.

**Why this priority**: Nothing else works without a link and a first import. On its own, this story already replaces the manual "export, copy and paste" workflow that 32% of exporting workspaces do repeatedly.

**Independent Test**: Link a collection to a test repository folder with nested Markdown files, then check that the collection has the same titles and nesting as the folder. No webhook or outbound sync is needed for this test.

**Acceptance Scenarios**:

1. **Given** Priya has *Manage* on a collection and Git sync is on for the workspace, **When** she enters a valid provider, repository URL, token, branch and folder and chooses *Test connection*, **Then** she sees an inline success result naming the repository and branch.
2. **Given** the token is wrong, **When** Priya tests the connection, **Then** she sees an inline failure with the status code and a short excerpt of the server's response, so she can tell a wrong token from a wrong URL. The excerpt never includes the token or other credentials.
3. **Given** Priya pastes a clone URL that contains a deploy-token username and token (`https://user:token@git.example.com/group/repo.git`), **When** she saves, **Then** the link is created and the credentials are moved into the link's encrypted secret. The stored, displayed and returned repository URL is `https://git.example.com/group/repo.git` with no credentials.
4. **Given** the link was saved, **When** the save completes, **Then** Priya sees the link's webhook URL and, for GitHub, GitLab and Gitea, its webhook secret. A first full import from the branch head starts.
5. **Given** the folder contains `db/index.md` and `db/failover.md`, **When** the first import completes, **Then** the collection contains a *db* document (from `index.md`) with a *Failover* child document. Titles come from the front matter `title` when present.
6. **Given** a member does not have *Manage* on the collection, **When** they try to create, edit, test or delete a link, **Then** the request is refused.
7. **Given** a workspace admin turned Git sync off, **When** a manager opens the collection settings, **Then** linking is unavailable, and existing links stop syncing until Git sync is turned back on.

---

### User Story 2 - Pushes to the branch update Outline (Priority: P1)

Marco pushes a change to `docs/runbooks/db/failover.md` on the linked branch. He may have no Outline account. Within seconds, the *Failover* document in Outline shows the new content, and people who have it open see the change live. Renaming or moving a file that Outline wrote earlier keeps the same document, along with its history, comments, stars and inbound links. Deleting a file archives its document.

**Why this priority**: This is the most requested outcome (G1, G2): runbooks in Git are always current in Outline.

**Independent Test**: With a linked collection, push an edit, a rename, a new file and a deletion to the branch, then send the webhook. Check that the collection matches the folder and that renamed documents keep their identity.

**Acceptance Scenarios**:

1. **Given** a linked GitHub collection, **When** a correctly signed push event for the linked branch arrives, **Then** Outline compares the last synced commit with the current branch head, applies the changed files under the linked folder, and updates the last synced commit.
2. **Given** a push event to a different branch, **When** it arrives, **Then** it is acknowledged and ignored.
3. **Given** a request claims to be from GitHub, GitLab or Gitea but has a missing or invalid signature or token, **When** it arrives, **Then** it is rejected and nothing is synced.
4. **Given** a link whose provider is GitHub, GitLab or Gitea, **When** a request arrives without a provider event header, **Then** it is rejected. Unsigned generic hooks are never accepted for these links.
5. **Given** an *Other Git server* link, **When** a generic post-receive request arrives with the link's webhook secret, **Then** a sync run is queued. Without the correct secret, it is rejected.
6. **Given** a file whose front matter `resource` points to a document in this linked collection, **When** the file is renamed or moved in Git, **Then** that same document is updated and moved to the matching place in the collection tree.
7. **Given** a file whose `resource` points to a document outside the linked collection, in another workspace or that does not exist, **When** it is imported, **Then** no document outside the collection is read, changed or moved. The file is imported as a new document in the linked collection, and the run records a warning.
8. **Given** a file under the linked folder is deleted on the branch, **When** the push is synced, **Then** its document is archived. Documents outside the linked collection are never affected.
9. **Given** two pushes arrive in quick succession, **When** they are processed, **Then** they are applied one at a time, in order, and the collection ends at the later branch head.
10. **Given** a document is open in an editor, **When** a push changes its file, **Then** the editor shows the new content without a reload.

---

### User Story 3 - Edits in Outline are committed to Git (Priority: P2)

Sam edits a runbook in Outline during an incident. Within about a minute, a commit appears on the linked branch that updates the document's file. Sam is credited as the commit author, and "Outline" is the committer. Moving the document in Outline moves the file in Git. If someone changed the file in Git in the meantime, Outline doesn't overwrite it. Instead it commits Sam's version next to it as a conflict copy and shows a conflict notice on the document.

**Why this priority**: Two-way sync is the headline promise, but read-only import (Stories 1–2) already delivers most of the value for the design partners.

**Independent Test**: With a two-way link, edit, publish and move documents in Outline. Check the branch for the expected commits, file paths, authors and front matter. Then change a file in Git before an Outline edit is committed and check that a conflict copy is created.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** a document in the collection is published, **Then** its OKF file is committed to the matching path under the linked folder, with a `resource` URL in its front matter.
2. **Given** several edits to one document within 60 seconds, **When** the debounce window ends, **Then** exactly one commit is made for that document, and it contains the latest content.
3. **Given** Sam edits the document, **When** the commit is made, **Then** the commit author is Sam's display name with his email, and the committer is "Outline".
4. **Given** the document is moved under another parent in Outline, **When** the change is synced, **Then** the file moves to the matching path, and no stale copy is left at the old path.
5. **Given** the file changed on the branch since the last sync, **When** Outline commits, **Then** the file is not overwritten. Outline's version is committed as `<name>.outline-conflict.md`, and the document shows a conflict notice to people who can edit it.
6. **Given** a *From Git only* link, **When** someone edits a document in Outline, **Then** nothing is committed. Editing is blocked for linked documents, and a notice says that changes must be made in Git.
7. **Given** a draft or a document outside the linked collection, **When** it is edited, **Then** nothing is committed.
8. **Given** a change that came from Git, **When** Outline applies it, **Then** Outline does not commit it back to Git, so changes don't echo between the two sides.

---

### User Story 4 - Everyone can see that a collection is synced (Priority: P2)

Rui reads the collection, either in Outline or through its public share link. A "Synced with Git" badge in the collection header shows the repository, branch, last synced commit and time, and an *Open in Git* link, so Rui knows where to propose changes. Priya and other managers can open the sync panel from the badge, which shows recent sync runs, the owner, the webhook URL and details of the last error.

**Why this priority**: The badge builds trust and points readers to the right place. The panel lets managers fix problems themselves. Neither blocks the core sync.

**Independent Test**: Open a linked collection as a manager, as a member with read access, and as an anonymous visitor of a public share. Check what each of them sees.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** anyone who can read it opens it (including through a public share), **Then** they see the badge with the repository URL without credentials, the branch, the last synced commit and its time, and *Open in Git*.
2. **Given** a reader without *Manage*, or an anonymous share visitor, **When** they view the badge or ask for link details, **Then** they see the sync status ("Up to date", "Syncing" or "Last sync failed" with a time). They never see the webhook URL, webhook secret, token, owner contact details, request or response details, or the server's response body.
3. **Given** a collection manager, **When** they open the sync panel, **Then** they see the owner, recent sync runs (time, commit, files changed, duration and result), the webhook URL, and the last error. The error shows the provider, HTTP method, the request URL without credentials, the status code and a truncated response excerpt with secrets redacted.
4. **Given** the webhook secret, **When** a manager needs it again, **Then** they can rotate it, and the new secret is shown once. The current secret is never shown again after it is first displayed.

---

### User Story 5 - Manage, hand over and unlink a link (Priority: P3)

Any collection manager can change the branch, folder or direction, rotate the token or webhook secret, take over ownership, or unlink. If the link's owner is suspended, removed, or loses permission on the collection, the link pauses until a manager takes it over.

**Why this priority**: These are maintenance flows. They are needed for safe long-term operation, but they aren't on the critical path to first value.

**Independent Test**: Create a link as one manager, then suspend that user. Check that syncing pauses and that the panel explains why. Take over as another manager and check that syncing resumes under the new owner.

**Acceptance Scenarios**:

1. **Given** a link, **When** a manager changes the branch, folder or direction, **Then** the change is saved, recorded in the audit events, and takes effect on the next run.
2. **Given** a link, **When** a manager changes the provider or the repository server or URL, **Then** they must enter a new access token (or URL credentials). The stored token is discarded, and the stored webhook secret is replaced.
3. **Given** the link owner is suspended or removed from the workspace, or no longer has permission to update the collection, **When** a push or an Outline edit happens, **Then** nothing is synced. The link shows as *Paused – owner no longer has access*, and managers are told about it in the panel.
4. **Given** a paused or active link, **When** a manager chooses *Take over* and enters or confirms a token, **Then** they become the owner and syncing resumes under their permissions.
5. **Given** a link, **When** a manager unlinks, **Then** syncing stops immediately. Queued runs are dropped, later webhooks for that link are rejected, the stored token and secret are deleted, and all documents stay in the collection.

---

### Edge Cases

- **Credentials in URLs**: Credentials embedded in a pasted repository URL are taken out before anything is stored, logged, shown, returned through an API or included in error details.
- **Private or internal addresses**: Requests to a Git server address, and to image URLs found in imported files, follow the workspace's existing outbound request rules. Private, loopback, link-local and cloud-metadata addresses are refused unless the server operator has allowed them explicitly with the existing allow-list. A manager can't use *Test connection* or a sync run to reach internal services that the operator hasn't allowed. When a request is refused, the error says the address is not allowed and tells self-hosted operators how to allow it.
- **Redirects**: A Git server redirect that leads to a disallowed address, or to a different host, is not followed while the token is attached.
- **Forged or replayed webhooks**: The webhook body is only used as a hint. The content to apply is always read from the provider using the link's own token and the branch head the provider reports. A forged payload can't add files, paths, commits or content that aren't on the linked branch.
- **Paths outside the folder**: Files outside the linked folder, paths with `..` or absolute segments, symbolic links and submodules are ignored. Relative image references that resolve outside the repository are ignored.
- **Unsupported files**: Non-Markdown and non-image files, Git LFS pointers and files over the size limit are skipped, and the run records a warning.
- **Malformed files**: Invalid front matter or Markdown that can't be parsed fails only that file. The rest of the run continues, and the error appears in the run details.
- **Large changes**: Pushes and first imports that change more files than the per-run limit are processed in batches and still finish in order. Progress is visible in the sync panel.
- **Branch problems**: If the branch is deleted or force-pushed so that the last synced commit is no longer an ancestor, Outline does a full comparison against the branch head instead of a diff.
- **Provider errors**: When the provider rate-limits or is unavailable, the run is retried with backoff and the last error is shown. A run that keeps failing doesn't block later runs for other links.
- **Revoked tokens**: If the token is revoked or loses write access, syncing fails and the error is shown in the panel. When only write access is lost, inbound sync keeps working and outbound commits fail visibly.
- **Archived or deleted collection**: Syncing stops. Webhooks are rejected until the collection is restored.
- **Two links, one folder**: Two collections linked to the same repository folder are allowed, and each syncs on its own. A collection can have at most one link.
- **Spoofed commit email**: Someone who sets their commit email to a workspace member's address isn't credited as that member in Outline (see FR-032).
- **Disabled feature**: While Git sync is off for the workspace, webhooks are acknowledged but not processed, outbound commits aren't made, and existing link configuration is kept.

## Requirements *(mandatory)*

### Functional Requirements

**Workspace control**

- **FR-001**: Workspace admins MUST be able to turn Git sync on or off for the workspace. It is on by default for new and existing workspaces. During the beta, it is also limited by the `gitSync` feature flag.
- **FR-002**: When Git sync is off, the system MUST NOT create links, run inbound syncs or make outbound commits. Existing links are kept and resume when Git sync is turned back on.

**Linking (configuration)**

- **FR-003**: Only users who can update (*Manage*) a collection MUST be able to create, edit, test, take over or delete its link. Creating or taking over a *Two-way* link also requires permission to export the collection, because two-way sync copies collection content outside Outline.
- **FR-004**: A link MUST record its provider (GitHub, GitLab, Gitea or Other Git server), HTTPS repository URL, branch, folder (default `docs/`) and direction (*Two-way* by default, or *From Git only*). A collection has at most one link.
- **FR-005**: The system MUST accept repository URLs that contain credentials, take the credentials out, and store them only as the link's encrypted secret. The stored and displayed repository URL MUST NOT contain credentials. A separately entered access token is optional when the URL contains one. Non-HTTPS URLs MUST be rejected.
- **FR-006**: Access tokens and webhook secrets MUST be stored encrypted. They MUST NOT be returned by any read API, written to logs, events or error details, or shown in the interface. The only exception is the webhook secret, which is shown once to the manager who creates or rotates it.
- **FR-007**: Changing the provider, or the host or path of the repository URL, MUST require a new access token (or new URL credentials) in the same request. The stored token is discarded, so an existing token is never sent to a new destination.
- **FR-008**: *Test connection* MUST make one read request to the repository through the provider and show the result inline. On failure, it shows the status code and a response excerpt of at most 500 characters with secrets redacted.
- **FR-009**: All outbound requests to Git servers and to image URLs MUST follow the existing outbound request rules for private, loopback, link-local and metadata addresses, including when redirects are followed. Private-network Git servers MUST be reachable only through the existing operator-controlled allow-list. Any user who can manage a collection must not be able to reach other internal addresses.
- **FR-010**: After a link is saved, the system MUST show its webhook URL (`/api/gitSync.webhook?id=<link id>` on the workspace's host) and webhook secret, and MUST start a first full import from the branch head.

**Receiving pushes**

- **FR-011**: One webhook endpoint MUST serve all providers. It recognizes GitHub, GitLab and Gitea requests from their event headers, and checks each request using that provider's signature or token method together with the link's webhook secret.
- **FR-012**: A request without a provider event header MUST be accepted only for links whose provider is *Other Git server*, and only when it presents the link's webhook secret. Every other unsigned or wrongly signed request MUST be rejected, and nothing is queued.
- **FR-013**: Requests for unknown, deleted or paused links, or for disabled workspaces, MUST NOT queue work. Responses MUST NOT reveal whether a link exists beyond what an authenticated provider needs. The endpoint MUST be rate limited for each link.
- **FR-014**: Pushes to a branch other than the link's branch MUST be ignored.
- **FR-015**: For each accepted push, the system MUST ask the provider (with the link's token) for the current head of the linked branch. It MUST work out the changed files under the linked folder by comparing the last synced commit with that head, using the provider's compare capability. The file lists and commits in the webhook body are only hints, and are never trusted as the source of content.
- **FR-016**: Sync runs MUST be queued and processed one at a time for each link, in the order they arrive. Runs for different links MUST NOT block each other.

**Applying files from Git**

- **FR-017**: Files MUST be parsed as OKF: YAML front matter plus a Markdown body. `title` sets the document title, and if there is no title the file name is used. The folder structure sets the nesting. A folder's `index.md` becomes the parent document for that folder. A folder without `index.md` gets a placeholder parent document titled after the folder.
- **FR-018**: A file whose front matter `resource` identifies a document that belongs to the linked collection MUST update that document in place and move it to match the file's location in the folder tree, so the document keeps its history, comments, stars and inbound links.
- **FR-019**: A `resource` that points to a document outside the linked collection, in another workspace, or to a document that doesn't exist, MUST NOT cause that document to be read, updated, moved or archived. The file creates a new document in the linked collection, and the run records a warning.
- **FR-020**: Files without a `resource` that match an existing synced document by path MUST update that document. Otherwise a new document MUST be created in the linked collection.
- **FR-021**: Inbound changes MUST be applied on behalf of the link owner. The owner's current permissions are checked at the start of every run, and the run can only create, update, move or archive documents in the linked collection. If the owner is suspended, removed, or can no longer update the collection, the run MUST NOT apply anything and the link MUST be marked paused.
- **FR-022**: Content changes from Git MUST be applied so that people with the document open see them live, without losing collaborative state.
- **FR-023**: When a file is removed from the folder on the branch, its document MUST be archived. Archived documents can be restored with the existing archive features.
- **FR-024**: Images referenced with relative paths MUST be read from the repository at the synced commit, within the repository only, and stored as attachments. Images referenced by absolute URL MUST be copied into Outline as attachments, following FR-009, with the existing attachment size limits.
- **FR-025**: Only Markdown files and the images they reference are processed. Files bigger than the per-file size limit, Git LFS pointers, submodules, symbolic links and paths outside the linked folder MUST be skipped, and the run records a warning.
- **FR-026**: A failure on one file MUST NOT stop the other files in the run. After a run, the last synced commit MUST move forward only to a commit whose changes have all been handled (applied, skipped with a warning, or recorded as an error).

**Sending changes to Git**

- **FR-027**: For *Two-way* links, publishing, editing, moving or archiving a published document in the linked collection MUST commit the change to the branch under the linked folder. Commits are debounced to at most one commit per document every 60 seconds. Drafts and documents outside the collection MUST NOT be committed.
- **FR-028**: Every committed file MUST include the document's `resource` URL in its front matter. A document's first commit adds it.
- **FR-029**: The commit author MUST be the Outline user who made the change (display name and email). The committer MUST be "Outline". Moving a document MUST move its file, and archiving a document MUST remove its file.
- **FR-030**: If the target file changed on the branch since the last sync, the system MUST NOT overwrite it. It commits Outline's version next to it as `<name>.outline-conflict.md` and shows a conflict notice on the document to people who can edit it. Changes that came from Git MUST NOT be committed back to Git.
- **FR-031**: For *From Git only* links, documents in the linked collection MUST be read-only in Outline for everyone, with a notice that points to the repository. Managers can still unlink to make them editable again.

**Authorship and history**

- **FR-032**: Each revision made from Git MUST be recorded as made by the link owner, labelled *via Git*, and MUST show the commit author's name and the commit identifier in revision history and the activity feed. Commit author emails can't be verified, so a commit MUST NOT be credited to a workspace member, and MUST NOT send notifications as that member, just because its author email matches theirs.
- **FR-033**: The system MUST record audit events when a link is created, updated, tested, taken over, paused, resumed or deleted, and when its secret or token is rotated. Each sync run MUST be recorded with the link, the commit, the number of files changed, the duration and the result. The usual document events MUST be recorded for each document a sync changes.

**Status, panel and ownership**

- **FR-034**: Every linked collection MUST show a "Synced with Git" badge to anyone who can read it, including visitors of its public share. The badge shows the repository URL without credentials, the branch, the last synced commit and time, the sync status, and an *Open in Git* link.
- **FR-035**: The sync panel's full details (owner, recent runs, webhook URL, webhook secret rotation and last error details) MUST be available only to collection managers. Readers and share visitors MUST receive only the badge fields in FR-034.
- **FR-036**: Error details shown to managers MUST include the provider, HTTP method, request URL without credentials, status code and a response excerpt of at most 500 characters. Authorization headers, tokens, secrets and URL credentials MUST be redacted. Server logs MUST record the link id, provider and failing request with the same redaction.
- **FR-037**: A link MUST record the user who set it up as its owner. Any collection manager MUST be able to take over ownership, which makes them the owner and resumes a paused link.
- **FR-038**: Any collection manager MUST be able to edit the branch, folder and direction, rotate the token or webhook secret, or unlink. Unlinking MUST stop syncing immediately and delete stored secrets, and the documents stay in the collection.
- **FR-039**: When the owner is suspended or removed from the workspace, or loses permission to update the collection, the link MUST pause, and nothing can act on the owner's behalf. This keeps offboarding a single step (G5). Collection managers MUST see why the link is paused and how to take it over.

### Key Entities

- **Git Link**: The connection between one collection and one folder on one branch of a repository. It has a provider, a repository URL without credentials, a branch, a folder, a direction, an owner (a user), a status (active, syncing, paused or failed), the last synced commit and its time, and a summary of the last error. It belongs to one collection and one workspace.
- **Git Link Secret**: The encrypted credentials for a link: the access token and the webhook secret. They are never readable through the product after they are entered, except that the webhook secret is shown once after creation or rotation.
- **Sync Run**: One inbound or outbound sync attempt for a link. It records the direction, the trigger (webhook, first import, Outline edit or manual), the commit range, the files changed and skipped, warnings, duration, result and redacted error details.
- **Synced Document Mapping**: The link between a document in the linked collection and its file path on the branch, with the commit or content fingerprint last synced. It is used for rename detection, conflict detection and avoiding echoes.
- **Conflict Notice**: A marker on a document saying that its Outline version was committed as a conflict copy. It names the conflict file and clears when the conflict is resolved by a later sync.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For 95% of pushes that change 50 files or fewer, the changes show in Outline within 60 seconds of the push. The median is under 15 seconds.
- **SC-002**: For two-way links, 95% of Outline edits appear as a commit on the branch within 2 minutes of the last edit. This allows for the 60-second debounce.
- **SC-003**: A collection manager can link a collection, see the first import complete for a folder of up to 200 files, and see the webhook details in under 5 minutes, without help from a workspace admin.
- **SC-004**: Fewer than 2 conflict copies are created per 1,000 sync runs.
- **SC-005**: 100% of renamed or moved files that have a valid in-collection `resource` keep their document's history, comments and inbound links.
- **SC-006**: Security tests find no case where tokens, secrets or URL credentials show up in any API response, the interface (apart from the one-time webhook secret), logs, events or error details. They also find no case where an unsigned or wrongly signed webhook, or a forged `resource`, changes content, and no case where a disallowed internal address is reached.
- **SC-007**: After a link owner is suspended, no inbound or outbound sync happens on their behalf. A manager can take over and resume syncing in under 1 minute.
- **SC-008**: Within the first 90 days after GA, repeated manual Markdown or OKF exports in workspaces that use Git sync fall by at least 50%, and support tickets tagged `git` fall by at least 30%.

## Assumptions

- **Open question 1 (From Git only edits)**: Decided that linked documents are read-only in Outline (FR-031). This avoids silent data loss when the next push overwrites an edit.
- **Open question 2 (folders per collection)**: Decided on one folder for each collection in v1.
- **Open question 3 (debounce)**: Decided on a 60-second debounce for each document.
- **Open question 4 (first import as an Import)**: Decided that the first import is a sync run shown in the sync panel, not an entry in Settings → Import.
- **Deviation from PRD §6.1 (private-network Git servers)**: The PRD asks for private-network servers to work with no operator configuration, "the same way OIDC works". OIDC addresses are set by the server operator, but a Git link URL can be entered by any collection manager. Allowing it to reach private addresses would let any manager make the server request internal services and read the responses through *Test connection* and error details. Private-network Git servers therefore need the operator to add them to the existing private-address allow-list (FR-009). Cloud workspaces can't reach customer private networks in any case.
- **Deviation from PRD §6.2 and §8 (sync panel visibility)**: The PRD shows the webhook URL and full error details (the request and response) to every reader and to public share visitors. The request includes the token, and the response can include internal data. The full panel is limited to collection managers. Readers and share visitors see only the badge and its status (FR-034, FR-035), and error details are redacted (FR-036).
- **Deviation from PRD §6.3 (trusting payloads and unsigned hooks)**: The PRD accepts unsigned generic hooks for any link and applies file lists from the payload. Because the link id is visible, anyone could then trigger syncs or inject paths. Unsigned hooks are therefore accepted only for *Other Git server* links that present the webhook secret (FR-012). The changes to apply always come from the provider (FR-015).
- **Deviation from PRD §6.4 (`resource` matching)**: The PRD updates and moves whichever document a `resource` URL points to, using the link owner's permissions. Anyone who can push to the branch could then change or pull in documents from other collections, which breaks G3. Matching is limited to documents in the linked collection (FR-018, FR-019).
- **Deviation from PRD §6.4 (authorship by email)**: Git commit emails are self-declared, so anyone could commit as a workspace member and be recorded as that member, including in notifications. Inbound changes are recorded as the link owner *via Git*, with the commit author's name shown (FR-032). Outbound authorship (Outline editor → Git author) is unchanged.
- **Deviation from PRD §6.6 (suspended owners)**: The PRD keeps syncing under a suspended or removed owner, which goes against G5. The link pauses until a manager takes it over (FR-039).
- **Added safeguard (changing the URL)**: Changing the provider or repository requires a new token (FR-007), so a manager can't redirect another person's stored token to a server they control.
- **Added safeguard (two-way requires export)**: Creating a two-way link sends collection content outside Outline, so it requires the existing collection export permission as well as *Manage* (FR-003).
- **Outbound author email**: Commits use the Outline editor's account email as the PRD asks. Managers are responsible for choosing a repository whose visibility suits that. The link form warns that editor names and emails become visible to anyone who can read the repository.
- **Limits**: Default limits are 5 MB per Markdown file, the existing attachment limits for images, and 500 files per batch. These are reasonable defaults that can be tuned during planning.
- **Reuse**: The existing OKF export and import format, Markdown conversion, collaborative-state updates, attachment-from-URL pipeline, encrypted integration secrets, outbound request protections, rate limiting and feature-flag mechanisms are reused.
- **Out of scope (from the PRD's non-goals)**: Syncing comments, reactions or permissions; a merge-conflict resolution interface; Git LFS; submodules; non-Markdown files other than images; and changes to the existing GitHub, GitLab and Gitea unfurl integrations.
