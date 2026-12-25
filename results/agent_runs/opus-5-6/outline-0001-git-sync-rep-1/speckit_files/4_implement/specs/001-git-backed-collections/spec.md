# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD: Git-Backed Collections (Draft v0.6, 4 December 2026, target release 1.14). Link an Outline collection to a folder in a Git repository — on GitHub, GitLab, Gitea or a self-hosted Git server — and keep the two in sync both ways. Engineers keep writing docs in Markdown next to their code and opening pull requests; everyone else reads, comments on and edits the same pages in Outline. When a push lands on the linked branch, Outline imports the changed files within seconds; when someone edits a page in Outline, Outline commits the change back. Files use the Open Knowledge Format (OKF) Outline already exports."

**Terms**: A *link* connects one collection to one folder on one branch of one repository. The *link owner* is the person who set it up or last took it over. A *collection manager* is anyone with *Manage* on the collection, including workspace admins where they have it today. A *contributor* is anyone who can push to the linked branch.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection and import it from Git (Priority: P1)

Priya manages the "Platform Runbooks" collection. In Collection → Settings → Git she chooses the provider, pastes the repository URL, supplies an access token, picks the branch and folder, tests the connection and saves. Outline imports the folder, and the runbooks appear as nested documents.

**Why this priority**: Nothing else works without a link, and a first import alone replaces the copy-and-paste teams do today.

**Independent Test**: Link an empty collection to a repository folder with nested Markdown files and images, and compare the resulting documents, titles, nesting and images with the folder.

**Acceptance Scenarios**:

1. **Given** a collection manager with a valid token, **When** they save the link, **Then** every Markdown file under the folder at the branch head becomes a document with the right title and nesting, and progress is visible in the sync panel.
2. **Given** a pasted URL of the form `https://<user>:<token>@host/group/repo.git`, **When** the link is saved, **Then** the token is stored as the link's access token and the URL is stored, shown and logged everywhere without it.
3. **Given** a wrong token, a wrong repository path, or a proxy page in front of the server, **When** the manager selects Test connection, **Then** the result shows the status code and tells the three cases apart, without showing any credential.
4. **Given** a person who can edit but not manage the collection, **When** they try to create, change, test or remove a link by any route, **Then** they are refused.
5. **Given** a self-hosted Git server on a private address the operator has allowed, **When** a manager links to it, **Then** it works; **Given** a private address that is not allowed, **Then** the request is not made and the message names the operator setting that permits it.

---

### User Story 2 - Pushes to Git update Outline (Priority: P1)

Marco, who may have no Outline account, merges a pull request changing two runbooks. Within seconds the documents change in Outline, including for people who have them open, and history says who made the change and that it came from Git.

**Why this priority**: Stale content in Outline is the main problem reported by design partners.

**Independent Test**: With a linked collection, push commits that add, edit, rename and remove files, and check the documents, their history and their identity.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** an authenticated push notification arrives for the linked branch, **Then** added and modified files are applied, and documents for removed files are archived.
2. **Given** a push to another branch, **When** its notification arrives, **Then** nothing changes.
3. **Given** a file that Outline has written to Git, **When** a contributor renames or moves it, **Then** the same document moves with its history, comments, stars and inbound links intact.
4. **Given** a file whose `resource` points to a document outside the linked collection, **When** it is pushed, **Then** that document is neither changed, moved nor disclosed, and the file becomes a new document in the linked collection.
5. **Given** a notification without valid proof of the link's webhook secret, in any provider's format or none, **When** it arrives, **Then** it is rejected and no sync starts.
6. **Given** an authenticated notification naming a commit that is not on the linked branch, such as one from a fork, **When** it is processed, **Then** no content from that commit is applied.
7. **Given** a commit whose author email matches an active member, **When** it is applied, **Then** the edit is credited to that member and visibly marked *via Git*.

---

### User Story 3 - Edits in Outline reach Git (Priority: P2)

Sam corrects a runbook during an incident. Shortly afterwards the repository has a commit with the fix, authored by Sam and committed by "Outline".

**Why this priority**: It completes two-way sync, but inbound-only sync is already useful.

**Independent Test**: With a two-way link, publish, edit, move and archive documents, then inspect the commits.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** Sam edits a document several times within 60 seconds, **Then** one commit updates its file, with Sam as author and "Outline" as committer.
2. **Given** a new published document, **When** it is first committed, **Then** its file carries a `resource` URL identifying the document.
3. **Given** a document moved in Outline, **When** the change syncs, **Then** its file moves to the matching path.
4. **Given** an unpublished draft, **When** it is edited, **Then** nothing is sent to Git.
5. **Given** a commit made by Outline, **When** the provider notifies Outline of it, **Then** no new revision or further commit results.
6. **Given** a *From Git only* link, **When** someone opens a document that comes from Git, **Then** its content is read-only with a pointer to the file in Git, and commenting still works.

---

### User Story 4 - See sync status and diagnose problems (Priority: P2)

Rui sees a "Synced with Git" badge and follows it to the repository to propose a change. When syncing fails, Priya opens the sync panel and can see what went wrong.

**Why this priority**: Readers need to know where content lives, and managers must be able to fix failures without server logs.

**Independent Test**: View a linked collection as a manager, a reader and an anonymous share visitor, in healthy and failing states, and compare what each receives.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** a reader opens it, **Then** the badge shows the credential-free repository URL, the branch, the last synced commit and time, and *Open in Git*.
2. **Given** a failed sync, **When** a manager opens the panel, **Then** they see the failing operation, status code, affected file, and a plain explanation.
3. **Given** the same failure, **When** a non-manager reader opens the panel, **Then** they see recent runs, the kind of failure and when it occurred, but no request details or webhook secret.
4. **Given** a public share of the collection, **When** an anonymous visitor opens it, **Then** they can receive only the badge information, never the panel, owner, errors or webhook details.

---

### User Story 5 - Keep both versions when both sides change (Priority: P2)

Sam and Marco change the same runbook before either change has synced. Neither person's work is lost.

**Why this priority**: Two-way sync is not trustworthy if it can silently discard work.

**Independent Test**: Change the same file and document between syncs and check both versions survive.

**Acceptance Scenarios**:

1. **Given** a file and its document both changed since the last sync, **When** sync runs, **Then** the Git file is not overwritten, the Outline version is committed beside it as `<name>.outline-conflict.md`, the document takes the Git version, the Outline version stays in revision history, and the document shows a conflict notice.
2. **Given** a conflict copy in the folder, **When** later syncs run, **Then** it is not imported as a document.
3. **Given** a conflict notice, **When** an editor dismisses it or the conflict copy is removed from Git, **Then** the notice disappears.

---

### User Story 6 - Links survive people leaving (Priority: P3)

The person who set up a link is suspended. Syncing pauses visibly, the remaining managers are told, and one of them takes over. Everything missed is caught up.

**Why this priority**: It is needed for safe operation over time, but not for first use.

**Independent Test**: Suspend a link owner, push and edit, confirm nothing syncs, take over as another manager, and confirm both sides converge.

**Acceptance Scenarios**:

1. **Given** an active link, **When** its owner is suspended, removed, or loses *Manage* on the collection, **Then** syncing stops in both directions, including queued work, and managers are notified with a prompt to take over.
2. **Given** a paused link, **When** another manager selects **Take over** and supplies a working access token, **Then** they become owner, the previous token is erased, and all changes made in the meantime are synced.
3. **Given** any link, **When** a manager unlinks, **Then** syncing stops at once, the token and secret are erased, and the documents stay.

---

### User Story 7 - Control the feature for the workspace (Priority: P3)

Dana turns Git sync off in Settings → Features, and all links stop until it is turned on again.

**Why this priority**: It is an administrative safeguard rather than daily functionality.

**Independent Test**: Toggle the setting with active links and observe both directions.

**Acceptance Scenarios**:

1. **Given** active links, **When** a workspace admin turns Git sync off, **Then** no sync or link management is possible and badges are hidden, but links are retained.
2. **Given** it is turned back on, **When** syncing resumes, **Then** links whose owners are still eligible catch up.

### Edge Cases

- **Missed, repeated or reordered notifications, and force pushes**: each run compares the last synced commit with the current branch head, so the outcome does not depend on notification contents. If the last synced commit no longer exists, a full comparison is made.
- **Branch, folder or repository missing or unreadable**: the run fails with an error; documents are not archived because of it.
- **Two files with the same `resource`**: the file already associated with the document keeps it, otherwise the first by path; the others become new documents and the run reports it.
- **`resource` naming a deleted document, a draft or another workspace**: treated like a file without a `resource`. If it names a document this link archived, that document is restored.
- **Files without a `resource`**: once imported, a file stays associated with its document by path, so later pushes update the document rather than duplicate it. A rename reported by the provider keeps the association.
- **Folder without `index.md`**: a parent document named after the folder is created. The linked folder's own top-level `index.md` is an OKF listing, so it is neither imported nor overwritten.
- **Malformed, oversized or non-UTF-8 files**: the file is skipped and reported; the rest of the run continues.
- **Symbolic links, submodules, LFS pointers and paths leading outside the repository**: skipped and reported.
- **Titles that collide or contain characters unsafe in file names**: a unique, safe file name is chosen, and kept across later edits.
- **Write refused, for example by a protected branch**: the edit stays in Outline, the error is shown, and it is retried without overwriting newer Git content.
- **Image cannot be fetched**: the page is still imported with its original image address, and the run reports it.
- **Token expires or is revoked**: the link shows an error; rotating the token resumes and catches up.
- **Collection archived or deleted**: an archived collection's link pauses; deletion removes the link and its credentials.
- **Concurrent setup**: only one link can exist per collection.

## Requirements *(mandatory)*

### Functional Requirements

**Linking and access**

- **FR-001**: Collection managers MUST be able to link a collection by choosing a provider (GitHub, GitLab, Gitea or *Other Git server*), repository URL, access token, branch, folder (default `docs/`) and direction (*Two-way* by default, or *From Git only*).
- **FR-002**: Creating, viewing the configuration of, editing, testing, taking over and removing a link MUST require *Manage* on that collection, checked on every request. Selecting *Two-way* MUST additionally require permission to export the collection.
- **FR-003**: Each collection MUST have at most one link, to one folder. Personal collections MUST NOT be linkable.
- **FR-004**: Repository URLs MUST use HTTPS. If a URL contains credentials, the system MUST move the token to protected storage before saving anything and MUST never persist, return, display or log the URL with credentials.
- **FR-005**: Access tokens and webhook secrets MUST be encrypted at rest. Access tokens MUST never be returned after entry. Webhook secrets MUST be shown only to collection managers.
- **FR-006**: The access token MUST only be sent to the host of the linked repository URL, never to another host through a redirect. Changing the repository URL or provider MUST require entering a token again.
- **FR-007**: Test connection MUST show the status code and distinguish rejected credentials, repository not found, unreachable server, disallowed address, and a response that did not come from a Git provider. It MAY show the error message from a recognized provider response, but MUST NOT return raw response bodies, headers or credentials.
- **FR-008**: Before saving, the form MUST state that the token will be used for all managers of the collection and should be limited to this repository; that published documents and editors' names and emails will be written to the repository for two-way links; and that anyone who can push to the branch can change the collection.
- **FR-009**: Saving a link MUST start a full import from the branch head. For two-way links, published documents already in the collection MUST then be committed to the folder. For *From Git only* links they MUST be left alone.
- **FR-010**: Collection managers MUST be able to change branch, folder and direction, rotate the token and secret, retry a sync, and unlink. A branch or folder change MUST trigger a full import from the new location.

**Network safety**

- **FR-011**: Private network destinations MUST be reachable only when the server operator has allowed the address through the existing private-address allow list. This MUST apply to connection tests, syncing and every redirect, and to the address actually connected to. When refused, the message on self-hosted installations MUST name the setting.
- **FR-012**: Images fetched from absolute URLs in synced files MUST never be fetched from private network addresses, including addresses allowed for Git servers.
- **FR-013**: All requests MUST have time limits, and all content read from Git, image hosts or notifications MUST have size and count limits enforced while reading, consistent with existing import limits.

**Receiving pushes**

- **FR-014**: Each link MUST have its own webhook URL, `https://<workspace>/api/gitSync.webhook?id=<link id>`, and its own unguessable webhook secret, for every provider including *Other Git server*.
- **FR-015**: Every notification MUST prove knowledge of the link's secret, before any work is queued: GitHub, GitLab and Gitea in the way each provider sends it, and generic hooks (such as `curl` from a server-side hook or CI step) by sending the secret in a request header. A missing or unrecognized provider header MUST NOT relax this check. The link settings MUST show a ready-to-copy generic hook example.
- **FR-016**: Notifications MUST be rate limited, and rejections MUST NOT reveal whether a link exists.
- **FR-017**: Notification contents MUST be treated only as a signal that the branch may have changed. The changed files, commits and authors MUST be read from the repository by comparing the last synced commit with the head of the linked branch.
- **FR-018**: Runs for a link MUST be processed one at a time and in order. Waiting notifications MAY be combined. Repeating a run MUST NOT create duplicates.

**Applying files from Git**

- **FR-019**: Files MUST be read as OKF: `title` sets the title, falling back to the first heading and then the file name; folders set nesting; and a folder's `index.md` is its parent document. Front matter fields Outline does not use MUST be preserved when it writes the file back.
- **FR-020**: A file's `resource` MUST select an existing document only if that document is published in the linked collection, or was archived from it by this link. Otherwise it MUST be ignored and the file handled as if it had none, without revealing whether the document exists.
- **FR-021**: Changes from Git MUST be confined to documents in the linked collection. They MUST NOT change permissions, memberships, sharing or any other collection.
- **FR-022**: Files are matched by valid `resource`, then by their existing association. Matched documents MUST be updated and moved in place; unmatched files MUST create documents in the linked collection. Removed files MUST archive, not permanently delete, their documents.
- **FR-023**: Applied changes MUST appear live to people with the document open, and MUST NOT create a revision when content is unchanged.
- **FR-024**: Images with relative paths MUST be read from the same repository at the same commit. Images with absolute URLs MUST be copied into Outline. Only image content is accepted.
- **FR-025**: Synced content MUST go through the same sanitization as other imported content.

**Permissions and authorship**

- **FR-026**: At the start of each run, and before each write, the system MUST confirm that the link owner is active in the workspace and still has *Manage* on the collection. Changes are applied with that person's current permissions, never those of the commit author.
- **FR-027**: When the commit author's email exactly matches, ignoring case, one active member of the workspace, the change MUST be credited to that member in revision history, "last edited by", the activity feed and notifications. Otherwise it MUST be credited to the link owner, with the commit author's name.
- **FR-028**: Every change from Git, matched or not, MUST be marked *via Git* wherever it is credited, with the commit reference available in history. The audit record MUST also contain the link, the link owner and the commit author as stated in Git.
- **FR-029**: A matched email MUST NOT grant access, count as sign-in activity or be used for any authorization decision.
- **FR-030**: When several commits change a file in one run, the system MUST create one revision credited to the latest commit author for that file and list the other authors.

**Sending changes to Git**

- **FR-031**: For two-way links, publishing or editing a document MUST commit its OKF file to the linked branch, at most once per document per 60 seconds. Moving it MUST move the file. Archiving, deleting, unpublishing or moving it out of the collection MUST remove the file.
- **FR-032**: Commits MUST carry the Outline editor's name and email as author and "Outline" as committer. When several people edited, the latest editor is the author and the others are named in the commit message.
- **FR-033**: Only published documents in the linked collection MUST be sent. Drafts, templates, comments, reactions and permissions MUST NOT be sent.
- **FR-034**: Images in a document MUST be committed with it and referenced by relative path, but only if they belong to a document in the linked collection. References to any other attachment MUST NOT cause its content to be sent.
- **FR-035**: The system MUST NOT write outside the linked folder or to another branch, MUST NOT force-push, and MUST recognize its own commits so that changes do not loop.
- **FR-036**: If a file and its document both changed since the last sync, whichever direction is running, both versions MUST be kept as described in User Story 5. A later conflict MUST NOT overwrite an unresolved conflict copy.
- **FR-037**: For *From Git only* links, the content, title and position of documents that come from Git MUST be read-only in Outline for everyone. Comments and reactions remain available, and other documents in the collection are unaffected.

**Status and visibility**

- **FR-038**: Linked collections MUST show a "Synced with Git" badge with the credential-free repository URL, branch, last synced commit and time, and *Open in Git*, to everyone who can read the collection.
- **FR-039**: The collection's public share page MUST show the same badge, limited to those fields. Managers MUST be able to hide it there, and the link form MUST point out that the repository address will be public.
- **FR-040**: The sync panel MUST be available to signed-in people who can read the collection and show the owner, recent runs, webhook URL (not the secret), and the kind and time of the last error. Managers MUST additionally see the failing operation, repository path, status code, affected file and any recognized provider error message.
- **FR-041**: Access to the collection's documents MUST otherwise remain governed by existing collection and document permissions.

**Ownership and lifecycle**

- **FR-042**: If the link owner is suspended, removed or loses *Manage*, syncing MUST pause immediately in both directions and the stored token MUST NOT be used. The panel MUST say so, and the remaining managers, or workspace admins if there are none, MUST be notified.
- **FR-043**: Any collection manager MUST be able to take over a link by supplying a working access token. This MUST replace and erase the previous token, make them the owner, and sync everything missed.
- **FR-044**: Unlinking MUST immediately stop syncing, discard queued work, invalidate the webhook and erase the token and secret. Documents MUST remain and become ordinary editable documents.
- **FR-045**: Workspace admins MUST be able to turn Git sync on or off under Settings → Features, on by default. Turning it off MUST stop queued and new work in both directions while retaining links.

**Rollout, metrics and logging**

- **FR-046**: Until general availability, the feature MUST be limited to workspaces with the `gitSync` feature flag.
- **FR-047**: The system MUST record `gitSync.created`, `gitSync.updated`, `gitSync.deleted` and `gitSync.run` (link, commit, files changed, duration), ownership changes and pauses, plus the usual events for each document changed.
- **FR-048**: The system MUST measure linked collections per workspace, inbound and outbound commits per day, push-to-Outline latency and conflict copies per 1,000 syncs. Errors MUST be logged with link id, provider and failing operation, without credentials or response bodies.
- **FR-049**: Temporary failures MUST be retried with increasing delays that respect provider rate limits. The owner MUST be notified when a link keeps failing.

### Key Entities

- **Git link**: The connection between one collection and one repository folder. Holds provider, credential-free repository URL, branch, folder, direction, owner, state (active, paused, failing), last synced commit and time, and public badge visibility.
- **Link credentials**: The access token and webhook secret for one link. Protected separately from the link's settings and erased with it.
- **File association**: Ties a file path in the linked folder to a document, with the version last synced on each side. Used for matching, change detection and conflicts.
- **Sync run**: One inbound or outbound pass, with commit, files changed, skipped files, duration, outcome and error.
- **Git attribution**: The commit reference, stated author, and matched member if any, attached to a revision made from Git.
- **Conflict**: An unresolved divergence of a document and its file, pointing to the conflict copy.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A collection manager with a repository URL and token can link a collection and see the import start in under 3 minutes.
- **SC-002**: Half of pushes are visible in Outline within 15 seconds, and 95% within 60 seconds, for pushes changing up to 50 files.
- **SC-003**: 95% of Outline edits are in Git within 60 seconds of the end of the 60-second grouping window.
- **SC-004**: Once activity stops on both sides, the published documents and the linked folder have the same content in 100% of test runs, including after missed notifications, force pushes and pauses.
- **SC-005**: 100% of files written by Outline and later renamed or moved in Git keep their document's history, comments, stars and inbound links.
- **SC-006**: Fewer than 2 conflict copies are created per 1,000 syncs, and no conflict loses either version.
- **SC-007**: No push can read, change or move a document outside the linked collection in any test.
- **SC-008**: No repository credential appears in any page, response, log, event or error, for any audience, in any test.
- **SC-009**: No sync activity uses a person's permissions or token after they are suspended or removed.
- **SC-010**: For every change that came from Git, a reader can tell from history that it did and which commit it was.
- **SC-011**: All four design partners sync their documentation during the beta, and managers identify the cause of a wrong token, wrong URL or proxy page without server logs.

## Assumptions

### Decisions that differ from the PRD

The PRD contains requirements that conflict with its own goals or with protections Outline already has. Nobody was available to decide, so these were resolved as follows and **should be confirmed by Product and Engineering before planning is finalized**.

| PRD | Decision here | Reason |
|---|---|---|
| §6.1: private Git servers work with no operator change, "the same way" as OIDC | The operator must allow the address once, using the existing allow list (FR-011) | OIDC addresses are set by the operator. Here any collection manager types the address, so an automatic exemption would let them send requests from the Outline server to any internal system, including in cloud. Northwind, Lumen and other private installations need this one-time setting before the beta. |
| §6.1, §7: repository URL stored as entered | Credentials are removed from the URL first (FR-004) | The URL is shown on the badge, including publicly. Pasting such URLs still works as one step. |
| §6.1, §6.2: server responses shown, to all readers and share visitors | Status and diagnosis for managers, failure kind for readers, nothing for visitors (FR-007, FR-040) | Raw responses can contain internal data or secrets. |
| §6.2, §8: sync panel available to public share visitors | Badge only (FR-039) | Visitors need to know where to propose changes, not how sync is configured. |
| §6.3: generic hooks are unauthenticated | They send the webhook secret in a header (FR-015) | Otherwise anyone with the URL could trigger syncs, and omitting a header would bypass the provider checks. It adds one option to the `curl` command. |
| §6.3: file lists and `after` commit taken from the notification | Read from the repository by comparing commits (FR-017) | Providers shorten long lists, notifications get lost, and a named commit may belong to a fork. Only changed files are fetched, so large repositories stay fast. |
| §6.4: `resource` updates any document it names | Only documents in the linked collection (FR-020) | Otherwise a contributor could overwrite, or move into a public collection, any document the link owner can reach, contrary to G3. |
| §6.4: matched commits read the same as Outline edits | Credited to the member, but always marked *via Git* (FR-028) | Commit emails are self-declared, so anyone who can push can use a colleague's. G4 also asks for the origin to be visible. |
| §6.6: link keeps syncing under a suspended owner | Syncing pauses, managers are notified, and takeover needs a new token (FR-042, FR-043) | G5 says suspension ends everything a person could do, including through connected apps. The notification meets the aim that documentation not stop *quietly*. |

### Answers to the PRD's open questions

- *From Git only* documents are read-only in Outline, so edits are never silently lost.
- One folder per collection in v1.
- Outbound commits are grouped over 60 seconds, not on leaving the document. G1's "within a minute" is therefore measured from the end of that window for outbound changes.
- The first import does not appear in Settings → Import, which is for administrators. Its progress appears in the sync panel.

### Other assumptions

- Two-way sync includes removals: archiving, deleting or unpublishing in Outline removes the file, which stays recoverable from Git history. The PRD does not say this, but G1 requires it.
- After a conflict the document takes the Git version, since the repository is the reviewed copy.
- Personal collections cannot be linked, as they have no sharing or member settings.
- Someone who can push to the branch is trusted to change the linked collection's content. Repository and branch protection rules remain the repository's responsibility.
- Any manager may point a link at another folder of the same repository using the owner's token, as the PRD specifies. FR-008 tells the owner this, and changes are recorded.
- Writing editor emails into commits is intended, including in public repositories, and is disclosed when linking.
- *Other Git server* means a server with a Gitea-compatible interface. Servers without one are not supported in v1.
- The Git server must be able to reach Outline to send notifications, and Outline must be able to reach the Git server.
- PRD §6.1 says Kestrel uses private addresses, but §9 and Appendix A say it uses GitHub's cloud. The latter is assumed.
- The feature depends on Outline's existing OKF export and import, attachments, revisions, collection permissions and private-address allow list. The PRD's §7 system design is input to planning, except where the table above differs.

### Out of scope

- Syncing comments, reactions or permissions; a merge conflict resolution interface; Git LFS, submodules and non-Markdown files other than images; more than one folder per collection; and changes to the existing GitHub, GitLab and Gitea link previews.
