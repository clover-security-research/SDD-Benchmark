# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "PRD: Git-Backed Collections (Draft v0.6, 4 December 2026) — link an Outline collection to a folder in a Git repository on GitHub, GitLab, Gitea or another self-hosted Git server and keep the two in sync both ways, using the Open Knowledge Format (Markdown with YAML front matter, one file per document, folders for nesting) on the Git side."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection to a Git folder (Priority: P1)

Priya manages the "Platform Runbooks" collection. From the collection's settings she opens the Git section, chooses a provider (GitHub, GitLab, Gitea or Other Git server), pastes the repository's HTTPS URL, supplies an access token, picks a branch and folder (default `docs/`) and a direction (Two-way by default, or From Git only). She tests the connection, saves, and is shown a webhook URL and a webhook secret to paste into the repository's webhook settings. Outline then imports every document under the folder from the head of the branch.

**Why this priority**: Nothing else in the feature exists without a link. A link plus the first import already replaces the manual "export and copy" routine for a one-off refresh.

**Independent Test**: Link an empty collection to a repository folder containing nested Markdown files and confirm that the collection shows the same documents, titles and nesting once the first import finishes.

**Acceptance Scenarios**:

1. **Given** a member with Manage permission on a collection and Git sync enabled for the workspace, **When** they complete the link form with valid details and save, **Then** the link is created with them as owner, the webhook URL and webhook secret are shown, and a first full import from the branch head starts.
2. **Given** a member without Manage permission on the collection, **When** they try to create, edit, test, take over or remove a link, **Then** the action is refused and nothing changes.
3. **Given** a pasted repository URL of the form `https://<user>:<token>@host/group/repo.git`, **When** the link is saved, **Then** the embedded credentials are accepted as the link's access token without a separate step, and every place that later stores for display, shows, logs or returns the repository URL contains it without the credentials.
4. **Given** a wrong token, a wrong URL or a proxy page in front of the server, **When** the manager chooses Test connection, **Then** the result is shown inline with the status code and enough of the server's reply to tell these three cases apart, and it never contains the access token.
5. **Given** a workspace admin has turned Git sync off for the workspace, **When** a manager opens the collection's settings, **Then** linking is unavailable, and existing links neither import nor commit until it is turned back on.
6. **Given** a repository folder `docs/runbooks/db/` containing `index.md` and `failover.md`, **When** the first import runs, **Then** the collection contains a document for *db* (from `index.md`) with *Failover* nested beneath it, each titled from its front matter `title`.
7. **Given** a collection that already has a link, **When** a manager tries to add a second one, **Then** it is refused.

---

### User Story 2 - Pushes to the branch update Outline (Priority: P1)

Marco edits `docs/runbooks/db/failover.md` in the monorepo and merges his pull request. The repository's webhook notifies Outline, and within seconds the *Failover* document in Outline shows his change, including for people who have it open. He has no Outline account and does not need one.

**Why this priority**: This is the core promise for engineering teams (G2) and the direction every design partner needs.

**Independent Test**: With a linked collection, push a commit that adds one file, modifies one, renames one and deletes one, and confirm that Outline shows one new document, one updated, one moved with its history intact, and one archived.

**Acceptance Scenarios**:

1. **Given** a linked collection and a correctly signed push notification for the linked branch, **When** a commit adds or modifies Markdown files under the linked folder, **Then** the matching documents are created or updated in the linked collection within 60 seconds, and open editors see the new content without reloading.
2. **Given** a push to any other branch, or one that touches only files outside the linked folder, **When** the notification arrives, **Then** no document changes.
3. **Given** a commit that removes a file under the linked folder, **When** it is applied, **Then** the document that file was synced with is archived (not permanently deleted).
4. **Given** a file written by Outline whose front matter names its document, **When** the file is renamed or moved inside the linked folder, **Then** the same document is updated and moved to the matching place in the tree, keeping its history, comments, stars and inbound links.
5. **Given** a file whose front matter names a document that is outside the linked collection, in another workspace, or that does not exist, **When** it is applied, **Then** that document is left untouched, a new document is created in the linked collection instead, and the sync run records that the reference was ignored.
6. **Given** a notification that fails verification for the link (missing or wrong secret or signature, unknown link, or a format that does not match the link's provider), **When** it arrives, **Then** it is rejected, nothing is queued, and the reply does not reveal whether the link exists.
7. **Given** several pushes arriving in quick succession for one link, **When** they are processed, **Then** they are applied one at a time in the order received, and the collection ends up matching the branch head.
8. **Given** a document with an image referenced by a path relative to the file, **When** the file is applied, **Then** the image is read from the same repository at the same commit and displayed in the document.
9. **Given** a document with an image referenced by an absolute URL, **When** the file is applied, **Then** the image is copied into Outline so the page keeps working if the external host disappears; if the URL cannot be fetched safely the original reference is kept and the rest of the document is still applied.

---

### User Story 3 - Edits in Outline are committed to Git (Priority: P2)

Sam fixes a runbook in Outline during an incident. Within about a minute a commit appears on the linked branch with Sam as author and "Outline" as committer, containing the updated file.

**Why this priority**: Two-way sync is the default direction and the reason non-engineers can keep working in Outline, but a From Git only link is already useful without it.

**Independent Test**: On a two-way link, edit, create and move documents in Outline and confirm that the corresponding commits appear on the branch with the right files, paths and authors.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** a published document in the collection is edited, **Then** its file is committed to the linked branch, with at most one commit per document per 60 seconds however many edits were made.
2. **Given** a new document published in the collection, **When** it is first committed, **Then** its file's front matter carries the document's reference so later renames in Git are recognised.
3. **Given** a document moved within the collection in Outline, **When** the change syncs, **Then** its file moves to the matching path in the repository.
4. **Given** the file changed in Git after the last sync of that document, **When** Outline has a newer edit to send, **Then** the file in Git is not overwritten: Outline's version is committed beside it as `<name>.outline-conflict.md` and the document shows a conflict notice.
5. **Given** a From Git only link, **When** someone opens a synced document in Outline, **Then** its content is read-only with a notice pointing to the repository, and nothing is ever committed to Git.
6. **Given** a change that Outline has just committed to Git, **When** the repository notifies Outline of that same commit, **Then** no new revision is created and no further commit is produced.
7. **Given** a draft or a document outside the linked collection, **When** it is edited, **Then** nothing is committed.

---

### User Story 4 - Readers see where content comes from (Priority: P2)

Rui opens the collection and sees a "Synced with Git" badge in the header showing the repository, the branch, the last synced commit and when it happened, with an *Open in Git* link. Priya clicks the same badge and gets the sync panel, with recent runs, the webhook details and the last error in full.

**Why this priority**: Without status, people cannot tell whether Outline is current or where to propose a change, and managers cannot fix a broken link themselves.

**Independent Test**: View a linked collection as a reader, as a manager and through a public share, and compare what each sees against the visibility rules below.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** anyone who can read the collection opens it, **Then** the badge shows the repository location (without credentials), branch, last synced commit, its time, whether the last sync succeeded, and an *Open in Git* link.
2. **Given** a collection manager, **When** they open the sync panel, **Then** they see the owner, recent sync runs, the webhook URL, the ability to reveal the webhook secret, and the last error with the request Outline made and the reply it got, with all credentials removed.
3. **Given** a reader who is not a manager, **When** they open the sync panel, **Then** they see the owner, recent sync runs and a plain-language summary of the last error, but not the webhook URL, the webhook secret, or request and response details.
4. **Given** a collection with a public share link, **When** a visitor opens the share, **Then** the badge is shown only if a manager has switched on "Show Git source on public share" for the link, and it never includes the sync panel.
5. **Given** any role, **When** link details are shown or returned, **Then** the access token is never included.

---

### User Story 5 - History shows who changed what (Priority: P3)

Looking at a document's history, a reader can tell which revisions came from Git and who wrote them. In Git, `blame` shows the Outline editor who made each change.

**Why this priority**: Attribution is what makes the two sides trustworthy to each other, but sync is functional without it.

**Independent Test**: Push commits authored by a workspace member's email and by an unknown email, edit the same document in Outline, and check the document history, activity feed and Git log.

**Acceptance Scenarios**:

1. **Given** a commit whose author email exactly matches (ignoring case) one active member of the workspace, **When** it is applied, **Then** the revision, "last edited by" and activity feed credit that member and are visibly marked *via Git*.
2. **Given** a commit whose author email matches no active member, **When** it is applied, **Then** the change is credited to the link's owner, marked *via Git* with the commit author's name.
3. **Given** any change that arrived from Git, **When** it is shown in history, the activity feed or a notification, **Then** it is always distinguishable from an edit made inside Outline.
4. **Given** an edit made in Outline on a two-way link, **When** it is committed, **Then** the commit author is the Outline editor and the committer is "Outline".

---

### User Story 6 - Links survive and respect offboarding (Priority: P3)

The person who set up a link leaves the company and is suspended in Outline. The link stops syncing at once, collection managers are told, and any of them can choose **Take over** to become the owner and resume syncing.

**Why this priority**: Needed for the feature to be safe to leave running, but only matters once links exist and people change roles.

**Independent Test**: Suspend a link's owner, confirm pushes and edits no longer sync, take over as another manager and confirm sync catches up.

**Acceptance Scenarios**:

1. **Given** a link whose owner is suspended, removed from the workspace or no longer has Manage on the collection, **When** a push arrives or a document is edited, **Then** nothing is imported or committed, the badge shows the link as paused, and collection managers are notified.
2. **Given** a paused link, **When** a collection manager chooses Take over, **Then** they become the owner, are prompted to keep or replace the access token, and the link catches up to the branch head.
3. **Given** any collection manager, **When** they edit the branch, folder or direction, rotate the token or webhook secret, or unlink, **Then** the change takes effect immediately; after unlinking nothing more syncs and every document stays in the collection.
4. **Given** a rotated webhook secret, **When** a notification signed with the old secret arrives, **Then** it is rejected.

---

### Edge Cases

- The folder or branch does not exist, or is deleted or force-pushed after linking: the run fails with a clear error, no documents are archived because of the failure itself, and the next successful run reconciles against the branch head.
- A push removes every file under the folder: documents are archived (recoverable), never permanently deleted.
- Two files name the same document in their front matter: the first in path order updates the document, the others create new documents, and the run records it.
- A file has invalid front matter, is not valid text, or exceeds the size limit: it is skipped and reported in the run; other files in the push are still applied.
- A file has no `title`: the title is taken from the file name.
- `*.outline-conflict.md` files in the repository are never imported as documents.
- A push contains more changed files than the notification lists (providers truncate large pushes), or its notification is missed entirely: the link is reconciled against the branch rather than trusting the list.
- The first import targets a collection that already has documents: they are kept; on a two-way link they are then written to the repository, on a From Git only link they stay Outline-only and editable.
- The access token expires or loses write access: runs fail with an authentication error visible in the panel, managers are notified, pending Outline edits are kept and sent once a working token is supplied.
- The provider rate-limits or is unreachable: the run is retried with back-off and stays in order behind earlier runs for the link.
- A linked collection is archived or deleted: the link stops syncing; deleting the collection removes the link and its stored credentials.
- A document is moved out of the linked collection in Outline: on a two-way link its file is removed from the repository; the document itself is unaffected.
- An image URL or repository address resolves to an internal or otherwise disallowed address: the request is not made (see FR-031 to FR-033).
- Git LFS pointers, submodules and non-Markdown files other than referenced images are ignored.

## Requirements *(mandatory)*

### Functional Requirements

**Workspace control**

- **FR-001**: Workspace admins MUST be able to turn Git sync on or off for the workspace from the workspace feature settings; it is on by default for new and existing workspaces.
- **FR-002**: While Git sync is off for a workspace, links MUST NOT be created, import or commit, and incoming notifications MUST be rejected; existing links and their settings are retained.

**Linking**

- **FR-003**: Members with Manage permission on a collection MUST be able to link it from the collection's settings by providing provider (GitHub, GitLab, Gitea, Other Git server), repository HTTPS URL, access token, branch, folder (default `docs/`) and direction (Two-way by default, or From Git only).
- **FR-004**: A collection MUST have at most one link, and a link covers exactly one branch and one folder.
- **FR-005**: The system MUST accept only HTTPS repository URLs, and the folder MUST be a path inside the repository (no parent-directory segments).
- **FR-006**: The system MUST accept repository URLs with embedded credentials, treat those credentials as the link's access token when no separate token is entered, and remove them from the URL before it is stored for display, shown, logged, included in events or returned to anyone.
- **FR-007**: The access token and webhook secret MUST be stored encrypted. The access token MUST never be shown or returned after it is saved; it can only be replaced.
- **FR-008**: Managers MUST be able to test the connection before and after saving. A failure MUST show the status code, a classification (authentication failed, repository or branch not found, not a Git server reply, unreachable, blocked address) and a short, length-limited plain-text excerpt of the server's reply. The result MUST never contain credentials.
- **FR-009**: On save, the system MUST generate a webhook URL unique to the link and a webhook secret for every provider, including Other Git server, show both to the manager, and start a first full import from the branch head.
- **FR-010**: Managers MUST be able to edit the branch, folder and direction, replace the access token, rotate the webhook secret, change the public-share badge setting and unlink. Provider and repository URL cannot be edited on an existing link; changing them means unlinking and linking again, so a stored token is never sent to a different server.
- **FR-011**: Unlinking MUST stop all syncing immediately, delete the stored credentials, and leave every document in the collection.

**Receiving pushes**

- **FR-012**: A single notification address MUST serve all providers; each link's notifications are distinguished by the link identifier in its webhook URL.
- **FR-013**: Every notification MUST be verified against the link's webhook secret before anything is queued, using the method of the link's configured provider (signature or token as that provider sends it; for Other Git server and generic post-receive hooks, a secret token sent with the request). The provider is determined by the link's configuration, never by the request alone; a notification whose format does not match the link's provider, or that omits the provider's proof, MUST be rejected.
- **FR-014**: Rejected notifications MUST produce the same reply whether or not the link exists, MUST be rate-limited, and MUST be bounded in size.
- **FR-015**: Pushes to a branch other than the link's branch MUST be ignored.
- **FR-016**: The list of added, modified and removed files in a notification MAY be used to decide which files to fetch, but file content, commit identity and commit author MUST always be read from the linked repository, and the commit being applied MUST belong to the linked branch. Notifications that only give a before and after commit are resolved by comparing the two in the repository.
- **FR-017**: Pushes MUST be queued per link and applied one at a time in order; a failed run MUST NOT block later runs indefinitely and MUST NOT leave the collection behind the branch head once a later run succeeds.
- **FR-018**: A verified notification MUST be acknowledged quickly and processed in the background, and re-delivery of an already-applied push MUST have no further effect.

**Applying files from Git**

- **FR-019**: Markdown files under the linked folder MUST be read as OKF: front matter plus Markdown body. `title` sets the document title; folders set nesting; a folder's `index.md` is that folder's parent document.
- **FR-020**: Only content fields (title and other descriptive fields already supported by OKF import) may be set from front matter. Front matter MUST NOT be able to change permissions, sharing, ownership, the target collection or workspace, or any other access setting.
- **FR-021**: A file whose front matter references a document MUST update that document in place, and move it to match the file's position, only when the document belongs to the linked collection. In every other case the reference MUST be ignored and the file treated as new. Sync MUST NOT read, change, move or archive any document outside the linked collection.
- **FR-022**: Files with no usable reference MUST create new documents in the linked collection; when Outline next writes such a file on a two-way link it adds the document's reference.
- **FR-023**: When a file is removed, the document synced with that path in the linked collection MUST be archived.
- **FR-024**: Changes from Git MUST be applied with authority limited to the linked collection — the ability to create, update, move and archive documents in it — and never with the owner's wider permissions in the workspace.
- **FR-025**: Applied content MUST reach people who have the document open without them reloading, and MUST produce a revision and the usual document activity.
- **FR-026**: Images referenced by relative path MUST be read from the same repository at the same commit, from within the repository only, and stored as attachments.
- **FR-027**: Images referenced by absolute URL MUST be copied into Outline as attachments, subject to FR-032. If copying fails the reference is left unchanged.
- **FR-028**: The system MUST enforce limits on file size, image size, number of files per run and nesting depth while reading; items over a limit are skipped and reported, without failing the rest of the run.

**Network safety**

- **FR-029**: All requests to a Git server MUST go only to the host of the link's stored repository URL (or, for GitHub.com and GitLab.com, the provider's own API host). Redirects to another host MUST NOT be followed with credentials.
- **FR-030**: Requests to publicly routable Git servers MUST work with no additional setup.
- **FR-031**: Requests to a Git server on a private network address MUST be made only when that server's host has been approved for the workspace by a workspace admin in the Git sync settings, or is already permitted by the installation's operator. Approval is done in Outline and requires no change to server configuration. Loopback, link-local and cloud metadata addresses MUST never be reachable through admin approval. On the multi-tenant cloud service, private addresses are never reachable.
- **FR-032**: Fetching images by absolute URL MUST never reach private, loopback, link-local or metadata addresses, regardless of approved Git hosts, MUST NOT send any link credentials, and MUST be limited by size and content type.
- **FR-033**: The address check MUST apply to the address actually connected to, including after redirects and name resolution.

**Sending changes to Git**

- **FR-034**: On two-way links, publishing, editing, moving, archiving or deleting a published document in the linked collection MUST be reflected in the repository as a commit on the linked branch (file written, moved or removed), with at most one commit per document per 60 seconds.
- **FR-035**: Files written by Outline MUST be OKF and MUST carry the document's reference in front matter.
- **FR-036**: The commit author MUST be the Outline member who made the edit (name and email) and the committer "Outline". Each link MUST offer an option, presented when linking, to use a non-personal address instead of members' email addresses.
- **FR-037**: If a file changed in Git since that document was last synced, Outline MUST NOT overwrite it; it commits its version beside it as `<name>.outline-conflict.md` and shows a conflict notice on the document until the conflict file is removed from the repository or the document is next synced cleanly.
- **FR-038**: Changes that originated from Git MUST NOT be committed back, and commits made by Outline MUST NOT be re-imported as new revisions.
- **FR-039**: On From Git only links nothing is committed, and the content of documents synced from Git is read-only in Outline with a notice linking to the repository. Comments, sharing and other non-content actions are unaffected.
- **FR-040**: Drafts, and documents outside the linked collection, MUST never be written to the repository. Comments, reactions and permissions are never written.
- **FR-041**: Before saving a two-way link, the manager MUST be told that the collection's published documents will be written to the repository and be readable by everyone with access to it.

**Authorship**

- **FR-042**: Each change from Git MUST be credited using the commit author as recorded in the repository. If the author's email exactly matches, ignoring case, the email of exactly one active member of the workspace, that member is credited; otherwise the link's owner is credited together with the commit author's name.
- **FR-043**: Every revision, activity entry and notification produced by a change from Git MUST be marked *via Git*, whoever is credited, so it cannot be mistaken for an edit made inside Outline. Being credited grants no permissions.

**Status and visibility**

- **FR-044**: Everyone who can read a linked collection MUST see the "Synced with Git" badge with repository location, branch, last synced commit and time, sync health (synced, failing, paused, conflict) and an *Open in Git* link.
- **FR-045**: Everyone who can read the collection MUST be able to open the sync panel and see the owner, recent sync runs (time, commit, files changed, outcome) and a plain-language summary of the last error.
- **FR-046**: Only collection managers MUST be able to see the webhook URL, reveal the webhook secret, and see the last error's request and response details. Those details MUST have tokens, secrets, credential-bearing headers and URL credentials removed.
- **FR-047**: On a collection's public share page the badge MUST be shown only when a manager has enabled it for that link (off by default), limited to repository location, branch, last synced commit and time, and *Open in Git*. Visitors never see the sync panel, errors, owner or webhook details.

**Ownership and offboarding**

- **FR-048**: A link belongs to the member who set it up, and the sync panel shows them as owner.
- **FR-049**: When the owner is suspended, removed from the workspace, or no longer has Manage on the collection, the link MUST pause in both directions immediately, show as paused, and notify the collection's managers. Notifications received while paused are not applied.
- **FR-050**: Any collection manager MUST be able to take over a link, becoming its owner; they are prompted to keep or replace the access token, and on resuming the link reconciles with the branch head and sends pending Outline edits.

**Audit and logging**

- **FR-051**: Creating, updating, taking over and deleting a link, and each sync run (link, commit, files changed, duration, outcome), MUST be recorded as events, alongside the usual document events for each document changed.
- **FR-052**: Sync errors MUST be logged with the link, provider and failing request; logs, events and stored errors MUST never contain tokens, webhook secrets or URL credentials.

### Key Entities *(include if feature involves data)*

- **Git link**: The connection between one collection and one repository folder. Holds provider, repository location (without credentials), branch, folder, direction, owner, state (active, paused, failing), last synced commit and time, last error, public-share badge setting and commit-email setting. Belongs to one collection and one workspace.
- **Link credentials**: The access token and the webhook secret for a link, kept encrypted and separate from the link's displayable settings.
- **Sync run**: One inbound or outbound sync for a link: trigger, commit, files changed, skipped items and reasons, duration, outcome, and sanitised error details.
- **Document–file mapping**: For each synced document, the repository path and the file version last synced, used to detect renames, removals and conflicts.
- **Approved Git host**: A private-network Git server host that a workspace admin has approved for use by the workspace's links.
- **Conflict**: A marker on a document that its Outline version was committed as a conflict copy because the file changed in Git.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A change made on either side appears on the other within 60 seconds in 95% of cases; half of pushes are visible in Outline within 15 seconds.
- **SC-002**: A collection manager can link a collection and see the first documents imported in under 5 minutes, without help from a workspace admin or (for publicly reachable servers) an installation operator.
- **SC-003**: Repository contributors with no Outline account can change a page by pushing to the branch, with no action needed in Outline.
- **SC-004**: Renaming or moving a file in Git preserves the document's history, comments, stars and inbound links in 100% of cases where the file carries its document reference.
- **SC-005**: Fewer than 2 conflict copies are created per 1,000 syncs.
- **SC-006**: In testing, no sequence of pushes, file contents or notifications changes, moves, archives or reveals any document outside the linked collection.
- **SC-007**: No access token or webhook secret appears in any screen, API reply, event, log or error visible to anyone after it is saved (webhook secret excepted for collection managers).
- **SC-008**: After a member is suspended or removed, no content is imported or committed through any link they own, starting with the next sync attempt.
- **SC-009**: 100% of revisions that came from Git are identifiable as such in document history.
- **SC-010**: Managers can diagnose a failed sync (wrong token, wrong URL, missing branch, blocked address) from the sync panel alone in at least 90% of cases, without access to server logs.
- **SC-011**: Among workspaces that previously ran more than five OKF or Markdown exports in 90 days, repeated manual exports fall by at least half within a quarter of general availability.

## Assumptions

**Resolved open questions from the PRD**

- From Git only links make synced documents' content read-only in Outline rather than allowing edits that the next push would silently overwrite.
- One folder per collection in v1.
- Outbound commits are debounced to one per document per 60 seconds.
- The first import runs as an ordinary sync run shown in the sync panel, not as an entry under Settings → Import.

**Decisions that depart from the PRD text**

These were made because the PRD's wording conflicts with its own goals G3 (collections stay the unit of access) and G5 (offboarding stays one step), or would expose credentials or internal systems. Each should be confirmed by Product and Engineering before planning.

- *Notifications are always verified (PRD §6.3).* The PRD lets requests with no provider header through unsigned and picks the verification method from the request. That would let anyone who learns a webhook URL rewrite or archive a collection's documents, and bypass signature checks on any link by omitting a header. Every link gets a secret, generic hooks send it as a token, and the link's configured provider decides how to verify (FR-013).
- *Document references are honoured only inside the linked collection (PRD §6.4).* As written, a file's `resource` could point at any document and have it overwritten and moved into the collection by anyone able to push (FR-021).
- *Sync acts with collection-scoped authority, and pauses when the owner is offboarded (PRD §6.4, §6.6).* The PRD applies changes with the owner's full permissions and keeps syncing under a suspended person's name, contrary to G5. The link pauses and managers are prompted to take over (FR-024, FR-049).
- *Credentials are stripped from the repository URL (PRD §6.1, §7).* Storing the URL "as entered" and displaying it in the badge would show deploy tokens to every reader and share visitor (FR-006).
- *Webhook details and raw error details are for managers only; the public-share badge is opt-in (PRD §6.2, §8).* Readers still see status, runs and an error summary. Orbit's public-repository case is met by switching the share badge on (FR-045 to FR-047).
- *Private-network Git servers need a one-time approval by a workspace admin inside Outline, and are unavailable on the multi-tenant cloud service (PRD §6.1).* This keeps the PRD's requirement that no installation operator has to change server configuration, while preventing any collection creator from using Test connection and its error output to probe internal services. Unlike the OIDC provider address, which the operator sets, a repository URL is entered by ordinary members (FR-031).
- *Image downloads never reach internal addresses (PRD §6.4).* Image URLs are chosen by anyone who can push (FR-032).
- *Changes from Git are always marked "via Git", including when the author email matches a member (PRD §6.4).* Commit author emails are not verified by Git, so recording such a change exactly as if the member had edited in Outline would let any pusher put words in a colleague's name (FR-043).
- *Content and authors are read from the repository, not from the notification body (PRD §6.3).* The file list is still used to keep large monorepos fast (FR-016).
- *Provider and repository URL are fixed after linking (PRD §6.6 lists only branch, folder, direction and token as editable)* (FR-010).
- *Commit email is on by default as the PRD states, with a per-link option to use a non-personal address,* since member email addresses become permanent in the repository's history, which may be public (FR-036).

**Other assumptions**

- "Collection manager" means a member holding Manage on the collection under existing collection permissions, including workspace admins where they already have it.
- Anyone able to push to the linked branch is trusted to change content in the linked collection, and nothing beyond it; protecting the branch is the repository owner's responsibility.
- Removed files archive their documents; archived documents follow existing retention and restore rules.
- OKF as produced by the existing export is the file format in both directions; its existing reference field identifies documents.
- "Recent sync runs" means the latest 20 runs per link; older runs are discarded.
- Limits (file size, image size, files per run, reply excerpt length) follow the limits already applied to document and attachment imports unless planning identifies a reason to differ.
- Existing GitHub, GitLab and Gitea link-preview integrations are unchanged and independent of Git links.
- Out of scope for v1: syncing comments, reactions or permissions; a merge-conflict resolution interface; Git LFS; submodules; non-Markdown files other than referenced images; SSH repository URLs; more than one link per collection.
- Rollout follows the PRD: design-partner beta behind a feature flag from 5 January 2027, general availability in 1.14 on 16 March 2027.
