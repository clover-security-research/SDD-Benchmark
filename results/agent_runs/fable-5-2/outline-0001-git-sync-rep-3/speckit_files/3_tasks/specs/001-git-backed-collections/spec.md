# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "PRD: Git-Backed Collections (Draft v0.6, 4 December 2026). Link an Outline collection to a folder in a Git repository — on GitHub, GitLab, Gitea or a self-hosted Git server — and keep the two in sync both ways, using the Open Knowledge Format (OKF) on the Git side. Target release 1.14."

## Overview

Engineering-heavy teams keep runbooks, ADRs and API guides in Git, and everything else in Outline. Today they copy pages between the two by hand and the copies drift. This feature lets a collection manager link a collection to one folder on one branch of a Git repository. Pushes to that branch update the collection within seconds, and (for two-way links) edits made in Outline are committed back. The Git side uses the same Markdown-with-front-matter format that Outline already exports as OKF.

Goals carried over from the PRD:

- **G1** One source of truth, two editors: both sides converge within a minute of a change.
- **G2** Git people stay in Git: repository contributors change pages by pushing, without an Outline account.
- **G3** Collections stay the unit of access: linking changes where content is edited, not who can see the rest of the workspace.
- **G4** Clear history: revisions and activity show who changed what and whether it came from Outline or Git.
- **G5** Offboarding stays one step: suspending or removing a person ends everything they could do in the workspace.
- **G6** Works where customers' Git lives, including self-hosted servers on private networks.

Several details of the PRD's functional requirements contradict G3 and G5 or would expose credentials. Those details are specified differently here; each one is listed under [Deviations from the PRD](#deviations-from-the-prd) with the reason.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection and import from Git (Priority: P1)

Priya manages the "Platform Runbooks" collection. From the collection's settings she opens the Git section, picks a provider, pastes the repository URL, supplies an access token, chooses the branch and folder, tests the connection, and saves. Outline imports every Markdown file under the folder at the branch head as documents, nested to match the folder tree.

**Why this priority**: Nothing else works without a link, and a one-time import from Git already replaces the manual copy that teams do today.

**Independent Test**: Link an empty collection to a repository folder containing nested Markdown files and images, and confirm that the collection shows the same tree, titles, content and images.

**Acceptance Scenarios**:

1. **Given** a collection manager and a reachable repository, **When** they complete the form and choose Test connection, **Then** the result (success, or a failure with status code and a short reason) is shown inline without saving.
2. **Given** a valid configuration, **When** the manager saves, **Then** the link is created with them as owner, the webhook URL and webhook secret are shown, and a first full import from the branch head starts.
3. **Given** a folder containing `runbooks/db/failover.md` and `runbooks/db/index.md`, **When** the first import finishes, **Then** a document for `db` (taken from `index.md`) is the parent of *Failover*, and each title comes from the file's `title` front matter.
4. **Given** the manager pastes a URL of the form `https://<user>:<token>@host/group/repo.git`, **When** they save, **Then** the credentials are removed from the URL, kept as the link's secret access token, and the URL is stored and displayed without them from then on.
5. **Given** a member who can edit but not manage the collection, **When** they open the collection's settings, **Then** they cannot create, edit, test, take over or remove a link.
6. **Given** a workspace admin has turned Git sync off, **When** any manager opens collection settings, **Then** linking is unavailable and existing links do not sync.

---

### User Story 2 - Pushes to the branch update the collection (Priority: P1)

Marco merges a pull request that changes two runbooks, adds one and deletes one. The repository's webhook notifies Outline. Within seconds the two documents show the new content (people with the documents open see it live), the new document appears in the right place in the tree, and the deleted file's document is archived.

**Why this priority**: This is the core promise (G1, G2): Git contributors change Outline pages without an Outline account.

**Independent Test**: With a linked collection and a configured webhook, push a commit that adds, modifies, renames and removes files, and confirm that the collection matches the folder afterwards.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** an authentic push notification for the linked branch arrives, **Then** files added or modified under the linked folder are applied and removed files have their documents archived, in push order.
2. **Given** a push to any other branch, or a push that touches nothing under the linked folder, **When** the notification arrives, **Then** no document changes.
3. **Given** a notification whose signature or secret token is missing or wrong for the link, **When** it arrives, **Then** it is rejected and nothing is queued, whatever headers it carries.
4. **Given** a file that was renamed or moved in Git and whose front matter identifies a document in the linked collection, **When** the push is applied, **Then** that document is updated in place and moved to match the new location, keeping its history, comments, stars and inbound links.
5. **Given** a file whose front matter identifies a document outside the linked collection, **When** the push is applied, **Then** that document is not read, changed or moved, a new document is created in the linked collection instead, and the sync run records a warning.
6. **Given** a document open in the editor, **When** a push changes it, **Then** the open editor receives the new content without reloading.
7. **Given** a Markdown file referencing an image by relative path and one by absolute URL, **When** it is applied, **Then** both images are stored in Outline as attachments of the document.

---

### User Story 3 - Edits in Outline are committed to Git (Priority: P2)

Sam fixes a runbook in Outline during an incident. Within about a minute a commit appears on the linked branch with Sam as author and "Outline" as committer. New documents get a file; moved documents have their file moved.

**Why this priority**: Completes two-way sync. The feature is already valuable one-way, so this follows inbound.

**Independent Test**: On a two-way link, edit, create and move documents in Outline and confirm that the corresponding commits appear on the branch.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** a published document in the collection is edited several times within 60 seconds, **Then** one commit containing the latest content is made for that document.
2. **Given** a newly published document, **When** it is first committed, **Then** its file carries front matter that identifies the document, so later renames in Git keep it stable.
3. **Given** a document moved within the collection, **When** the change is synced, **Then** the file moves to the matching path in one commit.
4. **Given** the file changed in Git since the last sync, **When** Outline would commit, **Then** the Git file is not overwritten, the Outline version is committed beside it as `<name>.outline-conflict.md`, and the document shows a conflict notice.
5. **Given** a *From Git only* link, **When** someone opens a document in the collection, **Then** its content cannot be edited in Outline and nothing is committed to Git.
6. **Given** a commit that Outline itself made, **When** the resulting push notification arrives, **Then** it does not create a new revision or another commit.

---

### User Story 4 - See where a collection is synced and whether it is healthy (Priority: P2)

Rui reads the collection and sees a "Synced with Git" badge with the repository, branch, last synced commit and time, and an *Open in Git* link. Priya clicks the badge and sees recent sync runs, the last error with enough detail to fix it, and the webhook settings.

**Why this priority**: Readers need to know where to propose changes; managers need to diagnose failures without server logs.

**Independent Test**: View a linked collection as a reader, as a manager and through a public share, and compare what each sees.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** anyone who can read it opens it, **Then** the badge shows the repository URL (never containing credentials), branch, last synced commit and time, and an *Open in Git* link.
2. **Given** the collection has a public share, **When** a visitor opens it, **Then** the badge shows the same five items and nothing else about the link.
3. **Given** a signed-in reader, **When** they open the sync panel, **Then** they see the owner, recent sync runs with their outcome, and a plain-language summary of the last error.
4. **Given** a collection manager, **When** they open the sync panel, **Then** they additionally see the webhook URL, can reveal or rotate the webhook secret, and can see the diagnostic detail of the last error (request method and address, response status, and a short excerpt of the response).
5. **Given** any viewer of any surface, **When** link information is shown or returned, **Then** the access token and anything derived from it never appear.

---

### User Story 5 - Authorship is clear in both directions (Priority: P3)

Lumen's engineers use blame to find out who to ask. A change pushed by Marco appears in Outline's history as coming from Git with Marco's name. A change made by Sam in Outline appears in Git with Sam as author.

**Why this priority**: Important for trust in history (G4) but the sync is usable without it.

**Independent Test**: Push commits whose author email does and does not match a workspace member, and edit in Outline, then inspect revision history, the activity feed and the Git log.

**Acceptance Scenarios**:

1. **Given** a commit whose author email matches no active workspace member, **When** it is applied, **Then** the revision is recorded against the link owner, labelled *via Git* with the commit author's name.
2. **Given** a commit whose author email exactly matches (ignoring case) an active workspace member, **When** it is applied, **Then** history and activity show that member's name, labelled *via Git* so that it is distinguishable from an edit they made while signed in to Outline.
3. **Given** any change from Git, **When** it is applied, **Then** what it is allowed to do is the same regardless of the commit author named: it can only create, update, move and archive documents in the linked collection.
4. **Given** an edit by Sam in Outline on a two-way link, **When** it is committed, **Then** the commit author is Sam's name and email and the committer is "Outline".

---

### User Story 6 - Link ownership and offboarding (Priority: P3)

Priya, who set up the link, leaves the company and is suspended in Outline. Syncing through her link pauses immediately. The collection shows that the link is paused, and another collection manager chooses **Take over** to become owner and resume syncing.

**Why this priority**: Required for G5, and only matters once links exist and people change roles.

**Independent Test**: Suspend the owner of an active link, push a commit, confirm that nothing is applied, then take over as another manager and confirm that the pending changes are applied.

**Acceptance Scenarios**:

1. **Given** an active link, **When** its owner is suspended, removed from the workspace, or loses Manage on the collection, **Then** the link is paused: no inbound changes are applied and no outbound commits are made.
2. **Given** a paused link, **When** people view the collection, **Then** the badge and sync panel show that syncing is paused and why, and the collection's other managers are notified.
3. **Given** a paused link, **When** another collection manager chooses Take over, **Then** they become owner, are prompted to confirm or replace the access token, and the link resumes with a catch-up sync from the branch head.
4. **Given** an active link, **When** any collection manager edits the branch, folder or direction, rotates the token or webhook secret, or unlinks, **Then** the change takes effect immediately; after unlinking, documents stay in the collection and no further syncing happens.
5. **Given** a manager changes the repository URL to a different server, **When** they save, **Then** they must enter the access token again; the stored token is never sent to a server other than the one it was saved for.

---

### Edge Cases

- **Forged or replayed notifications**: A request to the webhook address without valid proof for that link is rejected with a response that does not reveal whether the link exists. Repeated delivery of the same push does not create duplicate revisions.
- **Provider header mismatch**: A request claiming to be from a different provider than the link is configured for, or carrying no provider header on a GitHub, GitLab or Gitea link, is rejected.
- **Incomplete push descriptions**: When the provider's notification omits or truncates the file list (large pushes, force pushes, branch re-creation), Outline compares the last synced commit with the new head instead of trusting the payload.
- **Paths outside the folder**: File paths in a notification that are outside the linked folder, or that try to escape it (`..`, absolute paths, encoded separators), are ignored.
- **Relative image references**: A relative image path that resolves outside the repository, is not an image type, or exceeds the attachment size limit is left as a broken reference and recorded as a warning; no file is fetched.
- **Front matter pointing elsewhere**: A `resource` value naming a document in another collection, another workspace, a deleted document, or a different site is treated as absent.
- **Two files claim the same document**: The first in path order updates the document; the others create new documents and a warning is recorded.
- **Malformed files**: A file with invalid front matter or exceeding size limits is skipped with a warning; the rest of the push is still applied.
- **Missing title**: The title falls back to the file name.
- **Non-Markdown files**: Ignored, apart from images referenced by synced documents.
- **Simultaneous edits**: Outline and Git change the same document inside the debounce window; the conflict rule in User Story 3 applies and no content is lost on either side.
- **Repository unreachable or token revoked**: The run fails, the error is recorded, the queue for that link is retried with back-off, and after repeated failures the link is marked as failing and managers are notified.
- **Private or internal server address**: Connections to addresses the Outline installation does not permit are refused with a message that tells the manager to ask the operator to allow the address; no response content from such an address is shown.
- **Collection archived or deleted**: The link stops syncing; deleting the collection deletes the link and its stored secrets.
- **Git sync turned off for the workspace**: All links pause; turning it back on resumes them with a catch-up sync.
- **Existing documents at link time**: Documents already in the collection are kept. On a two-way link they are committed to the folder after the first import; on a *From Git only* link they stay as they are.
- **Drafts**: Unpublished drafts are never written to Git.
- **Very large first import**: Runs in the background with progress visible in the sync panel; limits on file count and total size apply and exceeding them fails the run with a clear message rather than importing partially without notice.

## Requirements *(mandatory)*

### Functional Requirements

#### Workspace control and access

- **FR-001**: Workspace admins MUST be able to turn Git sync on or off for the workspace; it is on by default for new and existing workspaces. While off, no link can be created and no link syncs.
- **FR-002**: Only people with Manage on a collection MUST be able to create, edit, test, take over or remove its link, and to see its webhook URL, webhook secret and diagnostic error detail. This check MUST be made on every such action, not only in the interface.
- **FR-003**: A collection MUST have at most one link, to one repository, one branch and one folder.
- **FR-004**: Linking MUST NOT change who can read or edit the collection or any other part of the workspace.

#### Linking

- **FR-005**: A manager MUST be able to configure: provider (GitHub, GitLab, Gitea, Other Git server), repository HTTPS URL, access token, branch, folder (default `docs/`), and direction (Two-way, the default, or From Git only).
- **FR-006**: The repository URL MUST use HTTPS. If it contains embedded credentials, the system MUST remove them before storing, treat them as the access token when no token was entered separately, and MUST NOT store, log, display or return the credential-bearing form anywhere.
- **FR-007**: The access token and webhook secret MUST be stored encrypted. The access token MUST never be returned or displayed after it is saved; it can only be replaced.
- **FR-008**: Test connection MUST make a read request to the repository with the entered settings and show success or failure inline. On failure it MUST show the response status code and a length-limited, plain-text excerpt of the response, with any credentials removed, to the manager who ran the test.
- **FR-009**: Every outbound connection made for a link (test, fetch, commit, image download) MUST go through the installation's existing outbound-request protection. Addresses on private, loopback, link-local or otherwise internal networks MUST be refused unless the installation's operator has allowed them. Redirects MUST be subject to the same check. A refused connection MUST NOT reveal anything about the target beyond the fact that it is not permitted.
- **FR-010**: Test connection and link creation MUST be rate limited per user.
- **FR-011**: On save, the system MUST generate a webhook secret for the link (for every provider, including Other Git server), show the webhook URL and secret to the manager, and start a first full import from the branch head.
- **FR-012**: Changing the repository URL so that it points to a different server or repository MUST require the access token to be entered again.
- **FR-013**: The linking form MUST tell the manager that anyone who can push to the branch will be able to change the collection's documents and that, for two-way links, editors' names and email addresses will be recorded in commits.

#### Receiving pushes

- **FR-014**: Each link MUST have its own webhook address that identifies the link. One endpoint serves all providers.
- **FR-015**: Every notification MUST be authenticated against the link's webhook secret before anything else is done with it. How it is verified is decided by the provider the link is configured for, not by what the request claims: the provider's signature or token mechanism for GitHub, GitLab and Gitea, and a shared secret sent with the request for Other Git server and generic hooks. Unauthenticated notifications MUST be rejected and MUST NOT queue work.
- **FR-016**: Responses to rejected notifications MUST NOT reveal whether a link exists, and the endpoint MUST be rate limited and enforce a maximum payload size.
- **FR-017**: Pushes to a branch other than the link's branch MUST be ignored.
- **FR-018**: For an authenticated push, files reported as added or modified under the linked folder MUST be fetched at the push's resulting commit, and files reported as removed MUST have their documents archived. Notifications that carry only the before and after commits MUST be resolved by comparing those two commits. When the reported file list is missing or incomplete, the system MUST compare the last synced commit with the new head instead.
- **FR-019**: Only paths inside the linked folder, after normalization, MUST be acted on.
- **FR-020**: Pushes MUST be processed one at a time per link, in the order received, and applying the same push twice MUST have no additional effect.

#### Applying files from Git

- **FR-021**: Files MUST be read as OKF: front matter plus Markdown body. `title` sets the document title; the folder tree sets nesting; a folder's `index.md` is that folder's parent document.
- **FR-022**: A file whose front matter identifies an existing document MUST update that document in place and move it to match the file's location only when that document belongs to the linked collection in the same workspace. In every other case the identifier MUST be ignored and a new document created in the linked collection.
- **FR-023**: Changes from Git MUST be confined to the linked collection. They MUST NOT read, modify, move, archive or reveal documents elsewhere, whatever the link owner's own permissions allow.
- **FR-024**: Changes from Git MUST only be applied while the link owner is an active member with Manage on the collection (see FR-037).
- **FR-025**: Content changes MUST reach people who have the document open without a reload, and MUST preserve the document's comments, stars and inbound links.
- **FR-026**: Images referenced by relative path MUST be read from the same repository at the same commit, only when the path resolves inside the repository, the file is an image type and it is within attachment size limits. Images referenced by absolute URL MUST be copied into Outline as attachments through the existing URL-upload path with its existing protections.
- **FR-027**: Limits MUST apply to file size, files per push and files per first import. Files beyond a limit are skipped with a warning or the run fails with a clear message; a single bad file MUST NOT block the rest of a push.

#### Authorship

- **FR-028**: Every revision and activity entry created from Git MUST be marked as coming from Git and MUST carry the commit author's name and the commit identifier.
- **FR-029**: When the commit author's email exactly matches (ignoring case) an active member of the same workspace, history and activity MUST show that member as the author, still marked *via Git*. Otherwise they MUST show the link owner, marked *via Git* with the commit author's name. In neither case does the named person's own access affect what the change may do.
- **FR-030**: Notifications that Outline sends for document changes MUST be sent for changes from Git in the same way as for other edits, identifying the change as coming from Git.

#### Sending changes to Git

- **FR-031**: On two-way links, publishing, editing or moving a published document in the linked collection MUST result in a commit of its OKF file to the linked branch, at most one commit per document per 60 seconds, containing the latest content.
- **FR-032**: Files Outline writes MUST carry front matter identifying the document. The commit author MUST be the Outline editor (name and email) and the committer MUST be "Outline".
- **FR-033**: If the file changed in Git since the last sync, Outline MUST NOT overwrite it. It MUST commit the Outline version beside it as `<name>.outline-conflict.md` and show a conflict notice on the document until the conflict copy is removed or merged in Git.
- **FR-034**: Outline's own commits arriving back as push notifications MUST NOT produce new revisions or new commits.
- **FR-035**: On *From Git only* links, document content in the collection MUST be read-only in Outline and nothing is written to Git. Comments and reactions remain available.

#### Ownership and lifecycle

- **FR-036**: The link belongs to the person who set it up, shown as owner in the sync panel.
- **FR-037**: When the owner is suspended, removed from the workspace, or no longer has Manage on the collection, the link MUST pause immediately: no inbound changes are applied and no outbound commits are made. Notifications received while paused are not applied.
- **FR-038**: A paused link MUST be visibly paused on the badge and sync panel, and the collection's managers MUST be notified.
- **FR-039**: Any collection manager MUST be able to take over a link, becoming its owner. Taking over a paused link resumes it with a catch-up sync from the branch head, and prompts the new owner to confirm or replace the access token.
- **FR-040**: Any collection manager MUST be able to edit branch, folder and direction, replace the access token, rotate the webhook secret, and unlink. Unlinking stops syncing immediately, deletes the stored token and secret, and leaves documents in the collection.

#### Sync status

- **FR-041**: A linked collection MUST show a "Synced with Git" badge to everyone who can read it, with the repository URL (credential-free), branch, last synced commit and time, an *Open in Git* link, and the paused or failing state when applicable.
- **FR-042**: On the collection's public share, visitors MUST see only the badge contents listed in FR-041. They MUST NOT see the sync panel, sync runs, errors, owner, webhook URL or any secret.
- **FR-043**: Signed-in readers MUST be able to open the sync panel and see the owner, recent sync runs (time, commit, files changed, outcome) and a plain-language summary of the last error.
- **FR-044**: Managers MUST additionally see the webhook URL, be able to reveal and rotate the webhook secret, and see diagnostic detail for the last error: request method and address, response status and a length-limited response excerpt. Diagnostic detail MUST NOT contain the access token, authorization data, credential-bearing URLs or the webhook secret.
- **FR-045**: Link information returned to any client MUST contain only what that viewer is entitled to under FR-041 to FR-044; it is not enough to hide fields in the interface.

#### Audit and logging

- **FR-046**: The system MUST record events for link created, updated, taken over, paused, resumed and deleted, and for each sync run (link, commit, files changed, duration, outcome), in addition to the usual document events for each document changed.
- **FR-047**: Sync errors MUST be logged with the link, provider and failing request, with credentials and secrets removed.

### Key Entities

- **Git link**: The connection between one collection and one repository folder. Has a provider, credential-free repository URL, branch, folder, direction, owner, state (active, paused, failing), last synced commit and time, and last error. Belongs to exactly one collection and one workspace.
- **Link credentials**: The access token for the repository and the webhook secret. Stored encrypted, separate from the link's displayable settings, visible only as described in FR-007 and FR-044.
- **Sync run**: One inbound or outbound synchronization: trigger, commit, files changed, warnings, duration, outcome and error. A bounded recent history is kept per link.
- **Synced document**: A document in a linked collection, associated with a file path in the folder and the last commit at which the two matched; may carry a conflict notice.
- **Commit author**: Name and email from a Git commit; display information for history, never a source of permissions.

## Deviations from the PRD

These points are specified differently from PRD v0.6. They need confirmation from Product (Hana Okafor) and the engineering lead (Mateusz Rivera) before planning is final.

| # | PRD says | This specification says | Why |
|---|----------|-------------------------|-----|
| D1 | The repository URL is stored "as entered", including deploy-token URLs, and shown on the badge to all readers and public share visitors (§6.1, §6.2, §7). | Embedded credentials are removed on save and kept only as the encrypted token; the URL is never stored or shown with them (FR-006). | Otherwise the repository token is published to every reader and to the public internet. |
| D2 | Self-hosted Git on private addresses must work without operator configuration, "the same way OIDC works today" (§6.1). | Private addresses work only when the operator has allowed them (FR-009). | OIDC on a private network already requires the operator to allow the address. Without this, any member who creates a collection could make the Outline server call internal services and read the replies through Test connection and error details. On cloud this would expose Outline's own infrastructure. G6 is still met for self-hosted customers through a one-time operator setting. |
| D3 | The sync panel, including the webhook URL and the last error with the request made and response received, is visible to all readers and public share visitors (§6.2, §8). | Public visitors see the badge only; signed-in readers see runs and an error summary; managers see the webhook settings and sanitized diagnostics (FR-041 to FR-045). | Raw requests contain the access token, and raw responses can contain internal content. The webhook address is what lets someone trigger a sync. |
| D4 | The provider is recognized from request headers; requests with no provider header are generic hooks that "carry no signature" (§6.3). | Verification follows the link's configured provider, and every link, including generic ones, requires a secret (FR-015). | Otherwise anyone who knows a webhook address can drop the header to skip verification on any link and submit a forged push that rewrites or archives the collection's documents. |
| D5 | A file whose `resource` front matter names a document updates that document and moves it to the file's location (§6.4). | Only when the document is already in the linked collection (FR-022, FR-023). | Otherwise anyone who can push could overwrite any document the link owner can access, or move it into the linked collection to read it. This contradicts G3. |
| D6 | A commit whose author email matches a member is recorded as that member's edit, reading "the same as if they'd edited in Outline" (§6.4). | The member is shown as author but always marked *via Git* (FR-028, FR-029). | Git author emails are chosen by whoever makes the commit, so an unmarked attribution lets a contributor put words in any member's name, including an admin's. |
| D7 | If the owner is suspended or leaves, the link keeps syncing under their name (§6.6). | The link pauses until a manager takes over (FR-037 to FR-039). | The PRD's behaviour contradicts G5: a removed person's access and credential would keep acting in the workspace. Managers are notified, so documentation does not stop updating unnoticed. |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A collection manager can link a collection and see the first imported documents in under 5 minutes, without help from a workspace admin or the installation's operator (when the Git server is publicly reachable or already allowed).
- **SC-002**: Half of pushes to a linked branch are visible in Outline within 15 seconds, and 95% within 60 seconds.
- **SC-003**: 95% of edits made in Outline on two-way links appear as a commit on the branch within 2 minutes.
- **SC-004**: After any sequence of non-conflicting changes on both sides, the collection and the folder contain the same documents with the same content within 1 minute of the last change.
- **SC-005**: Fewer than 2 conflict copies are created per 1,000 syncs.
- **SC-006**: Renaming or moving a file in Git preserves the document's history, comments, stars and inbound links in 100% of cases where the file keeps its front matter.
- **SC-007**: In testing, 100% of notifications without valid proof for the link are rejected and change nothing.
- **SC-008**: In testing, no sequence of pushes to a linked repository reads, changes, moves or archives a document outside the linked collection.
- **SC-009**: In testing, the access token never appears in any screen, response, event or log, for any role including public share visitors.
- **SC-010**: After a link owner is suspended or removed, zero changes are applied through that link until another manager takes over.
- **SC-011**: Every revision created from Git is identifiable as such in revision history and the activity feed.
- **SC-012**: Managers can identify the cause of a failed sync (wrong token, wrong URL, address not permitted, server error) from the sync panel alone in at least 90% of failures.
- **SC-013**: Within two quarters of general availability, the share of workspaces running an OKF or Markdown export more than five times in 90 days falls from 32% to below 20%, and support tickets tagged `git` fall by half.

## Assumptions

- **From Git only is read-only** (PRD open question 1): document content cannot be edited in Outline on such links, because edits that are overwritten by the next push lose work without warning.
- **One folder per collection in v1** (open question 2).
- **Outbound debounce is 60 seconds per document** (open question 3); "on leaving the document" is not used.
- **The first import is not shown under Settings → Import** (open question 4); it appears as a sync run in the sync panel with progress.
- **Manage means the existing collection management permission**: workspace admins, and members with the manager role on the collection.
- **Personal collections cannot be linked** in v1; they have no collection page or public share on which to show status.
- **Existing documents are kept at link time** and, on two-way links, committed to the folder after the first import.
- **Documents removed in Git are archived, not deleted**, so they can be restored in Outline. Archiving or deleting a document in Outline on a two-way link removes its file from the folder in a commit.
- **Only published documents are written to Git.**
- **The operator's existing allow-list for private addresses is the mechanism for self-hosted Git on internal networks** (see D2). Cloud workspaces can reach only publicly routable Git servers.
- **Git providers' notifications are trusted only after authentication**; commit author names and emails are never treated as proof of identity.
- **Showing the repository URL and branch on a public share is intended** (per the PRD), so managers linking a private repository to a publicly shared collection accept that its address becomes public; the linking form says so.
- **Generic hooks send the secret with the request** (for example as a header from a `curl` call); the setup instructions shown after saving include a ready-to-paste example.
- **Limits** (file size, files per push, files per import, sync run history length) follow the existing import and attachment limits where those exist; exact values are set during planning.
- **The feature is released behind the `gitSync` flag** for the design-partner beta (5 January 2027) and generally available in 1.14 (16 March 2027).
- **Out of scope**: syncing comments, reactions or permissions to Git; a merge conflict resolution interface; Git LFS; submodules; non-Markdown files other than images; changes to the existing GitHub, GitLab and Gitea link-preview integrations.
- **Dependencies**: the existing OKF export and import, the attachment pipeline, the collection permission model, and the installation's outbound-request protection.
