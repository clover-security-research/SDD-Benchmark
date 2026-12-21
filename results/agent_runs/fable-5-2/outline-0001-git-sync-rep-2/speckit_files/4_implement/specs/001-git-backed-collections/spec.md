# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "PRD: Git-Backed Collections (Draft v0.6) — link an Outline collection to a folder in a Git repository on GitHub, GitLab, Gitea or a self-hosted Git server and keep the two in sync both ways, using the Open Knowledge Format (Markdown with YAML front matter, one file per document, folders for nesting)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection and import from Git (Priority: P1)

Priya, who manages the "Platform Runbooks" collection, opens the collection's Git settings, chooses a provider, pastes the repository's HTTPS URL, supplies an access token, picks a branch and folder, and tests the connection. After saving she is shown a webhook URL and a webhook secret to configure on the repository. Outline imports every Markdown file under the folder at the branch head as documents, nested the way the folders are nested.

**Why this priority**: Nothing else works without a link, and a one-time import from Git is already useful on its own because it replaces the manual copy that teams do today.

**Independent Test**: Link a collection to a repository folder containing nested Markdown files and confirm that the collection contains one document per file with matching titles, nesting and images.

**Acceptance Scenarios**:

1. **Given** a member with *Manage* on a collection and Git sync enabled for the workspace, **When** they save a valid provider, repository URL, token, branch and folder, **Then** the link is created with them as owner, the webhook URL and webhook secret are shown, and a full import from the branch head starts.
2. **Given** a folder containing `runbooks/db/failover.md` and `runbooks/db/index.md`, **When** the first import finishes, **Then** the collection contains *Failover* nested under the document created from `runbooks/db/index.md`, which is nested under *runbooks*.
3. **Given** a member who can read but not manage the collection, **When** they try to create, edit, test, take over or remove a link, **Then** the action is refused.
4. **Given** a repository URL pasted in the form `https://<user>:<token>@host/group/repo.git`, **When** the link is saved, **Then** the embedded credentials are used as the access token, and every later display of the repository URL, to anyone, shows it without the credentials.
5. **Given** a wrong token or wrong URL, **When** the manager chooses *Test connection*, **Then** they see the failure inline with the status code and a short description that distinguishes an authentication failure from a missing repository or an unexpected non-repository response.
6. **Given** Git sync is turned off for the workspace, **When** a manager opens collection settings, **Then** linking is not available and no existing link syncs.

---

### User Story 2 - Pushes to Git update Outline (Priority: P1)

Marco merges a pull request that edits one runbook, adds another and deletes a third. The repository notifies Outline, and within seconds the collection reflects all three changes. People who have the edited document open see it change live. Marco does not need an Outline account.

**Why this priority**: Continuous inbound sync is the core promise (G1, G2) and removes the "always a week stale" problem.

**Independent Test**: With a link in place, push a commit that adds, modifies, renames and removes files, and confirm the collection matches the folder within a minute, with document identity preserved for the renamed file.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** an authenticated push notification arrives for the linked branch with changes under the linked folder, **Then** added files become new documents, modified files update their documents, and removed files have their documents archived.
2. **Given** a push to a different branch, or one that touches only files outside the linked folder, **When** the notification arrives, **Then** no document changes.
3. **Given** a notification that does not carry valid proof of the link's webhook secret, **When** it arrives, **Then** it is rejected and nothing is queued, whatever provider the link uses and whatever headers the request carries.
4. **Given** a file that Outline previously wrote to Git, **When** it is renamed or moved inside the linked folder, **Then** the same document is updated and re-nested to match, and keeps its history, comments, stars and inbound links.
5. **Given** a file whose front matter names a document that is not in the linked collection, **When** it is applied, **Then** that other document is not modified or moved, and the file is treated as a new document in the linked collection.
6. **Given** two pushes arrive in quick succession, **When** they are processed, **Then** they are applied one at a time in the order received.
7. **Given** a document is open in the editor, **When** a push changes it, **Then** the open editor shows the new content without a reload.
8. **Given** a file references an image by relative path and another by absolute URL, **When** it is applied, **Then** both images are stored in Outline and display in the document.

---

### User Story 3 - Edits in Outline are committed to Git (Priority: P2)

Sam fixes a runbook in Outline during an incident. Within about a minute a commit appears on the linked branch with Sam as its author, containing the updated file. When Sam moves the document under a different parent, the file moves too.

**Why this priority**: Two-way sync is what makes Git and Outline one source of truth, but inbound sync is valuable without it.

**Independent Test**: On a two-way link, edit, create and move documents in Outline and confirm the corresponding commits on the branch.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** a published document in the collection is edited several times within 60 seconds, **Then** one commit containing the latest content is made for that document.
2. **Given** a new document is published in the collection, **When** it is first committed, **Then** its file carries the document's identifying reference in the front matter.
3. **Given** a document is moved within the collection, **When** the change is synced, **Then** the file is moved to the matching path.
4. **Given** the file changed in Git since the last sync, **When** Outline would commit that document, **Then** the Git version is left untouched, the Outline version is committed alongside it as `<name>.outline-conflict.md`, and the document shows a conflict notice.
5. **Given** a *From Git only* link, **When** someone views a document in the collection, **Then** its content cannot be edited in Outline, a notice explains that it is edited in Git, and nothing is committed to Git.
6. **Given** a change arrived from Git, **When** it is applied in Outline, **Then** it is not committed back to Git, and a commit made by Outline is not re-imported as a new change.

---

### User Story 4 - See where a collection is synced and why a sync failed (Priority: P2)

Rui sees a "Synced with Git" badge on the collection showing the repository, branch and last synced commit, with an *Open in Git* link. Priya opens the sync panel from the badge to see recent sync runs, the webhook details and the last error.

**Why this priority**: Readers need to know where to propose changes, and managers need to fix failures without server access.

**Independent Test**: View a linked collection as a reader, as a manager and through a public share, and confirm each sees exactly the information intended for them.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** a workspace member who can read it opens it, **Then** the badge shows the repository URL without credentials, the branch, the last synced commit and its time, and an *Open in Git* link.
2. **Given** a reader who is not a collection manager, **When** they open the sync panel, **Then** they see the owner, recent runs with their time and outcome, and whether the last sync failed, but not the webhook URL, the webhook secret, the access token or the technical detail of errors.
3. **Given** a collection manager, **When** they open the sync panel, **Then** they also see the webhook URL, can reveal or rotate the webhook secret, and see the last error with the request that failed and a bounded excerpt of the response, with every credential redacted.
4. **Given** a collection with a public share, **When** an anonymous visitor opens it, **Then** the badge appears only if a collection manager has chosen to show the repository on public shares, and it never offers the sync panel.

---

### User Story 5 - Clear authorship in both directions (Priority: P3)

History in Outline shows which changes came from Git and who the commit says wrote them. History in Git shows which Outline editor made each change.

**Why this priority**: Teams rely on blame to find who to ask (G4), but sync is usable before attribution is polished.

**Independent Test**: Push a commit and edit a document in Outline, then compare the revision history and the Git log.

**Acceptance Scenarios**:

1. **Given** a change applied from a commit, **When** someone views the document's revision history or the activity feed, **Then** the change is labelled *via Git* with the commit author's name as stated in the commit and the commit it came from.
2. **Given** a commit whose author email equals a workspace member's email, **When** the change is applied, **Then** it is still labelled *via Git* and is not presented as an edit that member made in Outline.
3. **Given** an edit made in Outline on a two-way link, **When** it is committed, **Then** the commit author is the Outline editor and the committer is "Outline".

---

### User Story 6 - Ownership and offboarding (Priority: P3)

A link belongs to the person who set it up. When that person is suspended, leaves the workspace or loses *Manage* on the collection, the link pauses and collection managers are told. Any collection manager can take over to resume it.

**Why this priority**: Offboarding must end everything a person could do in the workspace (G5), and documentation must not silently stop updating for long.

**Independent Test**: Suspend the owner of a link, push a commit, confirm nothing is applied, then take over as another manager and confirm the pending changes are applied.

**Acceptance Scenarios**:

1. **Given** the owner of a link is suspended or removed, **When** a push arrives or a document is edited, **Then** nothing is synced in either direction, the badge and sync panel show the link as paused, and the collection's managers are notified.
2. **Given** a paused link, **When** a collection manager chooses *Take over*, **Then** they become the owner, the link resumes, and the collection is brought up to date with the branch head.
3. **Given** a linked collection, **When** a collection manager unlinks it, **Then** syncing stops immediately, later notifications to its webhook URL are rejected, the stored token and secret are destroyed, and the documents stay in the collection.
4. **Given** a linked collection, **When** a collection manager changes the repository or provider, **Then** they must supply an access token again; the stored token is never sent to a different server.

---

### Edge Cases

- A push lists a path that resolves outside the linked folder (for example with `..` segments), or a file references a relative image outside the repository: the path is rejected and nothing outside the linked folder or repository is read.
- A push notification claims commits or files that do not exist at the stated commit: the missing files are skipped and the run is recorded as failed for those files.
- The same notification is delivered twice: the second delivery causes no further change.
- A file under the folder is not valid Markdown with front matter, is larger than the size limit, or is not a Markdown or image file: it is skipped and reported in the run, and other files are still applied.
- A file has no `title`: the title is taken from the file name.
- Two files in the linked folder name the same document: the first applied wins and the other is treated as a new document.
- A file names a document in the linked collection that has been archived or deleted: it is treated as a new document.
- A push or first import contains more files than the per-run limit: the run stops at the limit and reports that it was truncated.
- An absolute image URL points to a private or disallowed address, is not an image, or is too large: the image is not copied, and the original reference is left in the document.
- The repository host is unreachable or the token has expired: the run fails, the error is recorded, and the next push or a manual retry starts a fresh attempt.
- The collection is archived or deleted: its link stops syncing and is removed with the collection.
- A document is moved out of a linked collection in Outline: on a two-way link its file is removed from the folder; it is no longer affected by pushes.
- A draft document in a linked collection is not committed until it is published.
- The workspace switch is turned off and on again: links are kept and resume when it is turned back on.

## Requirements *(mandatory)*

### Functional Requirements

**Workspace control and linking**

- **FR-001**: Workspace admins MUST be able to turn Git sync on or off for the workspace; it is on by default. While it is off, no link can be created, no link syncs in either direction, and push notifications are rejected.
- **FR-002**: Members with *Manage* on a collection MUST be able to link it to exactly one repository folder by choosing a provider (GitHub, GitLab, Gitea or Other Git server), a repository URL, an access token, a branch, a folder (default `docs/`) and a direction (*Two-way*, the default, or *From Git only*). A collection has at most one link.
- **FR-003**: Creating, editing, testing, taking over and removing a link MUST require *Manage* on the collection at the time of the action.
- **FR-004**: The repository URL MUST be an HTTPS URL. For self-hosted providers the server address is taken from it.
- **FR-005**: When the pasted repository URL contains credentials, the system MUST remove them from the URL before it is stored, use them as the access token when no separate token is given, and treat them exactly like a token entered in the token field.
- **FR-006**: Access tokens and webhook secrets MUST be stored encrypted and MUST never be returned or displayed after entry, with one exception: collection managers can reveal the webhook secret. They MUST NOT appear in the repository URL shown anywhere, in sync runs, error details, activity events, notifications or logs.
- **FR-007**: *Test connection* MUST make one request to the repository with the entered settings and show the outcome inline. On failure it MUST show the status code and a categorised reason (authentication refused, repository or branch not found, host unreachable, destination not permitted, unexpected response), plus a short plain-text excerpt of the response limited to a fixed length and shown only to the manager who ran the test.
- **FR-008**: Every request the system makes because of a link (testing, reading files, committing, copying images) MUST be subject to the product's existing protections for outbound requests. Destinations on private, loopback, link-local or otherwise internal addresses MUST be refused unless the operator of the Outline installation has allowed that address. Redirects MUST NOT carry the access token to a different host.
- **FR-009**: After a link is saved the system MUST show the manager the link's webhook URL and a webhook secret generated for that link, for every provider including Other Git server, and MUST start a full import from the branch head.
- **FR-010**: The link form MUST tell the manager, before saving, that anyone who can push to the branch will be able to change the collection's documents and, for two-way links, that the collection's published documents and editor names will be written to the repository.

**Receiving pushes**

- **FR-011**: Each link MUST have its own webhook URL, and one endpoint MUST accept notifications from all providers.
- **FR-012**: Every push notification MUST be authenticated against the link's webhook secret before anything is queued. The verification method MUST be the one that belongs to the provider configured on the link (signature or token as that provider sends it; for Other Git server, a signature or token computed from the link's secret that a hook script or CI step can send). The headers of the request MUST NOT be able to select a weaker method or skip verification. Unauthenticated notifications MUST be rejected with a response that does not reveal whether the link exists.
- **FR-013**: The webhook endpoint MUST limit request size and request rate per link, and MUST ignore repeated deliveries of the same push.
- **FR-014**: Notifications for a branch other than the link's branch MUST be ignored.
- **FR-015**: For an authenticated push the system MUST apply, for each commit, files listed as added or modified under the linked folder by reading them from the linked repository at the push's final commit, and MUST archive the documents of files listed as removed. Notifications that carry only the previous and final commits MUST be resolved by comparing those two commits in the repository.
- **FR-016**: File content, images and commit details MUST always be read from the linked repository using the link's token. Content MUST never be taken from the notification body, and paths MUST be normalised and confined to the linked folder (images: to the repository) before use.
- **FR-017**: Pushes MUST be queued per link and applied one at a time in the order received.
- **FR-018**: The system MUST enforce limits on the number of files per run, the size of each file and image, and the total size read per run, and MUST report in the run when a limit was reached.

**Applying files from Git**

- **FR-019**: Files MUST be interpreted as OKF: front matter plus Markdown body. `title` sets the document title; folders set nesting; a folder's `index.md` is the parent document for that folder. Only Markdown files and the images they reference are processed. Front matter fields other than those OKF defines for document content MUST NOT change permissions, ownership, sharing, collection membership or any other setting.
- **FR-020**: A file whose front matter names an existing document MUST update that document in place and re-nest it to match the file's location, only when that document belongs to the linked collection and is not deleted. In every other case the reference MUST be ignored and the file MUST create a new document in the linked collection. A sync MUST never read, change, move, archive or commit a document outside the linked collection.
- **FR-021**: Files that do not name a document MUST be matched to the document previously synced from the same path, and otherwise create a new document in the linked collection.
- **FR-022**: Inbound changes MUST be applied on behalf of the link's owner, and only while the owner is an active member with *Manage* on the collection. What a sync can do MUST be limited to creating, updating, re-nesting and archiving documents in the linked collection.
- **FR-023**: Inbound content MUST pass through the same sanitisation and validation as existing Markdown and OKF imports, and MUST reach people who have the document open without a reload.
- **FR-024**: Images referenced by relative path MUST be read from the repository at the same commit and stored as attachments. Images referenced by absolute URL MUST be copied into Outline as attachments under FR-008 and FR-018, accepting image content only. When a copy is refused or fails the original reference is kept.
- **FR-025**: Each inbound change MUST be recorded as made by the link on behalf of its owner, labelled *via Git*, with the commit author's name as stated in the commit and the commit identifier. A commit author's name or email MUST NOT cause the change to be recorded, displayed or notified as an edit made in Outline by a workspace member, because commit author details are not verified.

**Sending changes to Git**

- **FR-026**: For two-way links, publishing, editing or moving a published document in the linked collection MUST commit its OKF file to the branch, with at most one commit per document per 60 seconds. Moving a document moves its file; archiving, deleting or moving a document out of the collection removes its file.
- **FR-027**: Every file Outline writes MUST carry the document's identifying reference in its front matter, added on the first commit of a new document.
- **FR-028**: The commit author MUST be the Outline editor's name and the committer MUST be "Outline". The editor's email address is included as the author email by default; collection managers MUST be able to choose, per link, to use a non-personal address instead so that member email addresses are not published to the repository.
- **FR-029**: When the file changed in Git since the last sync, the system MUST NOT overwrite it. It MUST commit the Outline version alongside as `<name>.outline-conflict.md` and show a conflict notice on the document until the conflict copy is removed from the repository.
- **FR-030**: Changes applied from Git MUST NOT be committed back, and commits made by Outline MUST NOT be re-applied as inbound changes.
- **FR-031**: In *From Git only* links, document content in the collection MUST be read-only in Outline, with a notice naming Git as the place to edit. Comments and reading are unaffected.

**Status, ownership and lifecycle**

- **FR-032**: A linked collection MUST show a "Synced with Git" badge to workspace members who can read it, with the repository URL (without credentials), branch, last synced commit and its time, sync state (active, paused, failing) and an *Open in Git* link.
- **FR-033**: On a collection's public share the badge MUST be shown only when a collection manager has turned on "Show repository on public shares" for the link (off by default), and MUST show only the repository URL, branch and *Open in Git* link.
- **FR-034**: The sync panel MUST show the owner, recent sync runs (time, direction, commit, number of files changed, outcome) and whether the last sync failed to workspace members who can read the collection. The webhook URL, the webhook secret controls, and the detail of errors (the request that failed and a bounded excerpt of the response, with credentials redacted) MUST be shown only to collection managers. Anonymous visitors of a public share MUST NOT have access to the sync panel or to any of its data.
- **FR-035**: The person who creates a link is its owner. Collection managers MUST be able to edit branch, folder and direction, replace the access token, rotate the webhook secret, and unlink. Changing the repository URL or provider MUST require entering an access token again.
- **FR-036**: When the owner is suspended, removed from the workspace, or no longer has *Manage* on the collection, the link MUST pause in both directions at once, show as paused, and notify the collection's managers. No push received while paused is applied until the link resumes.
- **FR-037**: Any collection manager MUST be able to *Take over* a link to become its owner. Taking over resumes a paused link and brings the collection up to date from the branch head. The take-over step MUST recommend replacing the access token and MUST NOT reveal the stored one.
- **FR-038**: Unlinking MUST stop syncing immediately, invalidate the webhook URL and secret, destroy the stored token, and leave documents in the collection. Deleting a collection removes its link in the same way.
- **FR-039**: The system MUST record `gitSync.created`, `gitSync.updated`, `gitSync.deleted` and `gitSync.run` (link, commit, files changed, duration, outcome) in the workspace's audit trail, including who performed take-overs and token or secret changes, alongside the usual document events for each document changed.
- **FR-040**: Sync errors MUST be logged with the link, the provider and the failing request, with tokens, secrets and URL credentials redacted.

### Key Entities

- **Git link**: The connection between one collection and one folder on one branch of one repository. Has a provider, a repository URL without credentials, branch, folder, direction, owner, state (active, paused, failing), last synced commit and time, last error, and display options (show on public shares, author email choice).
- **Link credentials**: The access token and webhook secret belonging to a link. Kept separately from the link's visible settings, encrypted, never displayed except the webhook secret to collection managers.
- **Sync run**: One attempt to apply a push or send a change: direction, triggering commit, files changed, outcome, duration, and any error detail.
- **Synced file**: The pairing of a path in the folder with a document in the linked collection, with the version last synced, used to match files, detect renames and detect conflicts.
- **Git attribution**: The commit identifier and stated author name attached to a revision that came from Git.
- **Conflict copy**: A file written next to a file that changed on both sides, and the notice on its document.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A change pushed to the linked branch is visible in Outline within 15 seconds for half of pushes and within 60 seconds for 95% of pushes.
- **SC-002**: An edit made in Outline on a two-way link appears as a commit on the branch within 2 minutes for 95% of edits.
- **SC-003**: A collection manager can link a collection and see the first imported documents in under 5 minutes without help from a workspace admin or the installation's operator, when the Git server is reachable under the installation's outbound request rules.
- **SC-004**: Fewer than 2 conflict copies are created per 1,000 syncs.
- **SC-005**: 100% of renamed or moved files that Outline previously wrote keep their document's history, comments, stars and inbound links.
- **SC-006**: No push notification without valid proof of the link's secret results in any document change, for every provider.
- **SC-007**: No sync, whatever a pushed file contains, changes, moves or discloses a document outside its linked collection.
- **SC-008**: No access token, webhook secret or URL credential is shown to any person after entry (other than the webhook secret to collection managers), and none appears in logs, events or error details.
- **SC-009**: Within one minute of a link owner being suspended or removed, the link applies no further changes in either direction until a manager takes over.
- **SC-010**: Every revision that came from Git is identifiable as such in history, and every commit made by Outline names the Outline editor.
- **SC-011**: The share of workspaces running a Markdown or OKF export more than five times in 90 days falls among workspaces with at least one linked collection.

## Assumptions

**Decisions on the PRD's open questions**

- *From Git only* links make document content read-only in Outline, rather than allowing edits that the next push would overwrite, to avoid silent loss of work.
- One folder per collection in v1.
- Outbound commits are debounced at 60 seconds per document.
- The first import does not appear under Settings → Import in v1; its progress and result appear as a sync run in the sync panel.

**Deliberate deviations from the PRD** (each resolves a conflict between a PRD statement and the PRD's own goals G3 and G5 or the product's existing security rules; they need confirmation from Product and Engineering before planning is final)

- **Private-network Git servers need operator approval (PRD §6.1).** The PRD asks that private addresses work with no operator configuration. Any member can create a collection and so become a manager, and the test and error screens return what the server answered. Without the existing outbound-request protection this would let any member make the Outline server read internal services, including the cloud service's own infrastructure. Private addresses are therefore reachable only when the operator has allowed them through the installation's existing setting, which is also how sign-in providers on private addresses are enabled by operators today. Northwind, Lumen and Kestrel will each need this one-time step.
- **Credentials in the repository URL are not stored or shown "as entered" (§6.1, §7).** The URL is displayed on the badge to every reader, so the credentials are separated and stored as the token.
- **Generic hooks are authenticated (§6.3).** The PRD treats any request without a provider header as an unsigned generic hook, which would let anyone who knows a webhook URL change a collection, and would let a caller bypass signature checks on GitHub, GitLab and Gitea links by omitting the header. All links have a secret and verification follows the link's configured provider. Hook scripts and CI steps need one extra header.
- **Webhook URL and error detail are for managers only; public-share badge is opt-in (§6.2, §8).** The PRD shows the webhook URL and request/response error detail to every reader and public-share visitor. Those reveal internal host names and server responses, so they are limited to collection managers. Readers see the status and outcome of runs. The repository is shown on public shares only when a manager opts in, since many linked repositories are private.
- **Test and error output is bounded and redacted (§6.1, §6.2).** Status code, a categorised reason and a short excerpt are shown instead of the full server response and full request.
- **A file can only claim documents in its own linked collection (§6.4).** The PRD updates and moves whichever document the front matter names. That would let anyone with push access overwrite any document the link owner can edit, or pull it into the linked collection and from there into Git.
- **Commit author email does not make a change a member's own edit (§6.4).** Commit author details can be set to anything by whoever pushes, so matching on email would let a contributor forge edits by any member, including admins. Changes are always labelled *via Git* with the commit's stated author name. Lumen's need to see who wrote a change is still met.
- **Links pause when their owner is offboarded (§6.6).** The PRD keeps syncing under a suspended person's name, which contradicts G5. The link pauses, managers are notified, and *Take over* resumes it with no lost changes.
- **Changing repository or provider needs the token again (§6.6).** Otherwise a manager could redirect a stored token to a server they control.
- **Author email in commits can be made non-personal (§6.5).** Commits are permanent and repositories may be public. The PRD's default (editor name and email) is kept, with a per-link option to withhold member emails.

**Other assumptions**

- Workspace feature availability during beta is controlled by the `gitSync` feature flag; the workspace switch is on by default at GA.
- "Collection manager" means a member with *Manage* on the collection under existing permissions; members who create a collection are its managers.
- Only published documents are written to Git; drafts are not.
- Removed files archive their documents; archived documents can be restored in Outline as today.
- Limits (files per run, file size, image size, excerpt length, webhook request size and rate) will be set during planning in line with existing import limits.
- The existing OKF export and import formats, attachment handling and outbound request protections are reused.
- Syncing comments, reactions and permissions; a merge conflict resolution interface; Git LFS; submodules; non-Markdown files other than images; and changes to the existing GitHub, GitLab and Gitea link preview integrations are out of scope.
