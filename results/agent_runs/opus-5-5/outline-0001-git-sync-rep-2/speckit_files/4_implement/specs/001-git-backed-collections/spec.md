# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Git-Backed Collections (Draft v0.6). Link an Outline collection to a folder in a Git repository on GitHub, GitLab, Gitea or a self-hosted Git server, and keep the two in sync both ways using the Open Knowledge Format (OKF) bundle Outline already exports."

## Clarifications

### Session 2026-12-12

No stakeholder was available to answer questions, so each open point was decided using the PRD's goals, Outline's existing behavior and the repository's security rules. Where a PRD instruction conflicts with a PRD goal (in particular G3 "collections stay the unit of access" and G5 "offboarding stays one step") or with a repository security rule, the goal and the rule take precedence. Each decision is recorded here and in Assumptions.

- Q: Should *From Git only* links make documents read-only in Outline, or allow edits that the next push overwrites? → A: Edits stay allowed with unchanged permissions, but every document in a *From Git only* collection shows a notice that Outline edits are not sent to Git and are replaced the next time Git changes that file. (PRD open question 1.)
- Q: More than one folder per collection in v1? → A: No. Exactly one repository, branch and folder per collection. (PRD open question 2.)
- Q: Outbound commit debounce? → A: 60 seconds after the last change per document. (PRD open question 3.)
- Q: Should the first import of a large repository appear in Settings → Import? → A: No. The first import is shown as the first sync run in the collection's sync panel, with progress and errors. (PRD open question 4.)
- Q: Which provider rules apply to an incoming webhook: the one named in the request headers, or the one configured on the link? → A: The link's configured provider. Request headers can never select a weaker check, and a request that omits provider headers is rejected for a GitHub, GitLab or Gitea link.
- Q: Do generic (*Other Git server*) hooks carry no authentication, as the PRD states? → A: They must present the link's webhook secret. An unauthenticated URL that anyone can call would let any reader trigger syncs, and the PRD exposes that URL widely.
- Q: Is a commit author's email enough to credit a change to a workspace member? → A: No. Commit author details are set by whoever makes the commit and are not verified, so Git changes are always recorded as the link owner, labelled *via Git* with the commit author's name and email shown as unverified text. They never generate edits, activity or notifications in another member's name.
- Q: Should a link keep syncing under a suspended or removed owner? → A: No. Syncing pauses until a collection manager takes over, so suspension ends everything the person could do (G5).
- Q: Who sees the webhook URL, the last error with the request and response, and the sync run details? → A: Collection managers only. Readers and public share visitors see the badge with a credential-free repository URL, the branch, the last synced commit and its time, and *Open in Git*.
- Q: Can a self-hosted Git server on a private address be linked without operator configuration? → A: No. Any collection manager can link a collection, so private, loopback and link-local addresses remain blocked unless the operator has allowed them through Outline's existing private-address allowlist. The PRD's OIDC comparison does not apply, because OIDC endpoints are set by the operator, not by workspace members.
- Q: Can a `resource` URL in a file's front matter target any document in the workspace? → A: No. It can only match a document that is already in the linked collection. Otherwise the file is treated as having no `resource`.
- Q: Should the repository URL be stored "as entered", including embedded deploy-token credentials? → A: Credentials in the URL are accepted when entered, then removed from the stored and displayed URL and kept with the other encrypted credentials.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection and import it from Git (Priority: P1)

Priya manages the "Platform Runbooks" collection. She opens the collection's Git settings, chooses a provider, pastes the repository URL, enters an access token (or pastes a deploy-token clone URL that already contains one), picks the branch and folder, and tests the connection. After saving, she sees the webhook URL and secret to paste into the repository, and Outline imports every Markdown file in the folder as documents nested by folder.

**Why this priority**: Nothing else works without a link and an initial import. It alone removes the manual copy-and-paste work that motivates the feature.

**Independent Test**: Link an empty collection to a repository folder with nested Markdown files and verify the documents, titles and nesting appear, with the badge showing the imported commit.

**Acceptance Scenarios**:

1. **Given** Priya has *Manage* on a collection and Git sync is on for the workspace, **When** she enters a valid provider, repository URL, token, branch and folder and tests the connection, **Then** she sees a success result inline.
2. **Given** the token is wrong, **When** she tests the connection, **Then** she sees the status code and a short, credential-free description of the server's response (for example "401 Unauthorized") that tells a wrong token apart from a wrong URL or an unexpected non-Git page.
3. **Given** she pastes `https://deploy-user:token@git.example.com/group/repo.git` and leaves the token field empty, **When** she saves, **Then** the link works with that token, and the URL shown anywhere afterwards is `https://git.example.com/group/repo.git`.
4. **Given** she saves the link, **When** the save completes, **Then** she sees the webhook URL and webhook secret, and a first full import of the folder at the branch head starts and appears as the first run in the sync panel.
5. **Given** the folder contains `runbooks/db/index.md` and `runbooks/db/failover.md`, **When** the import completes, **Then** the collection contains *db* (from `index.md`) with *Failover* nested under it, titled from front matter `title` where present.
6. **Given** Priya has only *Read* or *Edit* on the collection, **When** she opens collection settings, **Then** she cannot create, edit, test or delete a link.
7. **Given** a workspace admin has turned Git sync off, **When** any member opens collection settings, **Then** Git linking is unavailable and existing links stop syncing.
8. **Given** the repository URL resolves to a private, loopback or link-local address that the operator has not allowed, **When** Priya tests or saves, **Then** the request is refused with a message saying that the server address is not allowed and that the Outline administrator can allow it.

---

### User Story 2 - Pushes to the branch update Outline (Priority: P1)

Marco edits `docs/runbooks/db/failover.md` in the monorepo and merges a pull request. Within seconds the *Failover* page in Outline shows his change, including to people who have it open. He has no Outline account and doesn't need one.

**Why this priority**: Keeping Outline current with Git is the main reason customers asked for the feature (G1, G2).

**Independent Test**: With a linked collection, push a commit that adds, modifies, renames and removes files in the folder, and verify the documents are created, updated, moved and archived accordingly.

**Acceptance Scenarios**:

1. **Given** a linked collection and a correctly configured webhook, **When** a commit modifying a file in the folder is pushed to the linked branch, **Then** the matching document's content is updated and open editors see the change without reloading.
2. **Given** a push to a different branch, **When** the webhook arrives, **Then** nothing changes.
3. **Given** a file in Git has a `resource` URL pointing to a document in the linked collection, **When** the file is renamed or moved in Git, **Then** the same document is updated and moved to match, keeping its history, comments, stars and inbound links.
4. **Given** a file's `resource` URL points to a document outside the linked collection, or to one that doesn't exist, **When** the push is applied, **Then** that document is untouched and the file is handled as a file without `resource`.
5. **Given** a file is removed in Git, **When** the push is applied, **Then** its document is archived, not deleted.
6. **Given** a webhook request with a missing or invalid signature or secret, **When** it arrives, **Then** it is rejected and no sync runs.
7. **Given** a webhook payload names an `after` commit that is not on the linked branch (for example, a commit from a fork), **When** the sync runs, **Then** nothing from that commit is applied.
8. **Given** two pushes arrive close together, **When** they are processed, **Then** they are applied in order and the final content matches the later push.
9. **Given** the commit author is "Marco <marco@example.com>", **When** the change is applied, **Then** the revision is recorded as the link owner with a *via Git* label showing "Marco" and the email as unverified commit details, and no edit, activity entry or notification is attributed to any other member.
10. **Given** a file references `images/diagram.png` with a relative path inside the linked folder, **When** the push is applied, **Then** the image is imported from the same commit and shown in the document.
11. **Given** a file references an image by absolute `https://` URL, **When** the push is applied, **Then** the image is copied into Outline as an attachment.

---

### User Story 3 - Edits in Outline are committed to Git (Priority: P2)

Sam edits a runbook in Outline during an incident. About a minute after he stops typing, a commit appears on the branch updating that file, so the next pull request starts from his version.

**Why this priority**: Two-way sync is the default, but the feature already delivers value one way (Git → Outline).

**Independent Test**: In a *Two-way* linked collection, edit, publish and move documents in Outline and verify the expected commits on the branch.

**Acceptance Scenarios**:

1. **Given** a *Two-way* link, **When** Sam publishes a new document, **Then** within about 60 seconds a commit adds its OKF file at the matching path, and the file's front matter includes the document's `resource` URL.
2. **Given** Sam makes several edits within a minute, **When** the debounce window ends, **Then** one commit contains the final content.
3. **Given** Sam moves a document in Outline, **When** the change is sent, **Then** the file moves to the matching path in the folder.
4. **Given** the file changed in Git since the last sync, **When** Outline sends Sam's change, **Then** the Git file is not overwritten. A `<name>.outline-conflict.md` file with Sam's version is committed next to it, and the document shows a conflict notice.
5. **Given** a *From Git only* link, **When** Sam edits a document, **Then** nothing is committed and the document shows a notice that Outline edits are not sent to Git and are replaced the next time Git changes the file.
6. **Given** a draft or a document in another collection, **When** it is edited, **Then** nothing is committed.
7. **Given** Sam edits a document, **When** the commit is made, **Then** the commit author is Sam's name, the committer is "Outline", and the author email is a non-identifying address unless the link is set to include editor email addresses.

---

### User Story 4 - See sync status (Priority: P2)

Rui reads the collection in Outline or through its public share link. A "Synced with Git" badge shows the repository, branch, last synced commit and time, and an *Open in Git* link, so Rui knows where to propose changes. Priya opens the sync panel to see recent runs, the webhook URL and the last error.

**Why this priority**: People need to know where content comes from and whether it's current, and managers need to diagnose failures without server logs.

**Independent Test**: View a linked collection as a manager, a reader and a public share visitor, and compare what each one sees.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** any member who can read it opens it, **Then** they see the badge with the credential-free repository URL, the branch, the last synced commit, its time, and *Open in Git*.
2. **Given** the collection is shared publicly, **When** a visitor opens the share, **Then** they see the same badge and nothing else about the link.
3. **Given** Priya manages the collection, **When** she opens the sync panel, **Then** she sees the owner, recent sync runs, the webhook URL, and the last error with the failing operation, status code and a redacted response summary.
4. **Given** Rui only reads the collection, **When** he opens the badge, **Then** he does not see the webhook URL, webhook secret, run errors or request and response details.
5. **Given** any view of the link, **When** it is shown to anyone, **Then** the access token and the webhook secret are never shown. The secret is shown only to the manager who just created or rotated it.

---

### User Story 5 - Manage, take over and unlink (Priority: P3)

Priya changes the branch, rotates the token or unlinks the collection. When the person who set up the link leaves the company, syncing pauses and the sync panel asks a manager to take over. Priya chooses **Take over**, and syncing resumes under her permissions.

**Why this priority**: Needed for ongoing operation and offboarding, but not for first value.

**Independent Test**: Suspend the link owner and verify syncing pauses, then take over as another manager and verify syncing resumes.

**Acceptance Scenarios**:

1. **Given** a link, **When** any collection manager changes the branch, folder or direction, or rotates the token or webhook secret, **Then** the change takes effect for the next sync.
2. **Given** a manager changes the repository URL so that it points at a different server, **When** they save, **Then** a new access token is required. The stored token is never sent to the new server.
3. **Given** a manager unlinks, **When** the unlink completes, **Then** pending and future syncs stop, webhooks for that link are rejected, credentials are deleted, and all documents stay in the collection.
4. **Given** the link owner is suspended, removed, or no longer has *Manage* on the collection, **When** a push arrives or an Outline edit happens, **Then** nothing is synced, the badge shows that syncing is paused, and managers see a prompt to take over.
5. **Given** syncing is paused, **When** a collection manager chooses **Take over**, **Then** they become the owner and the next sync runs with their permissions, starting from the last synced commit.

---

### Edge Cases

- The webhook is called for a link that is deleted, a collection that is deleted or archived, or a workspace with Git sync turned off: the request is rejected or ignored, and nothing is applied.
- A push changes more files, or larger files, than the limits allow: the sync stops reading once a limit is reached, records the run as failed with a clear reason, and applies nothing from that push.
- A file has invalid YAML front matter or is not valid UTF-8: that file is skipped and listed in the run's errors, and the rest of the push is applied.
- Front matter contains fields other than `title` and `resource` (for example, an author, collection, permissions or creation date): they are ignored and cannot change ownership, location or access.
- A relative image path escapes the linked folder (for example `../../.env`), or points at a file that is not a supported image type: the image is not imported and the reference is left unchanged.
- An absolute image URL is not an absolute `http(s)` URL with a hostname, points at a blocked address, or exceeds the attachment size limit: it is not copied.
- Two files in the same push carry the same `resource` URL: the first by path order wins, and the others are treated as files without `resource` and reported in the run.
- A folder has no `index.md`: a parent document is created with the folder name as its title.
- A push removes and re-adds a file in the same push: the final state at `after` wins.
- The provider is unreachable, rate limits Outline or returns an error: the run is retried with backoff, then recorded as failed without updating the last synced commit, so the next push re-applies the missed changes.
- A document is edited in Outline while a push for the same file is being applied: the Git change is applied to the current document state and the debounced Outline commit then detects the Git change and creates a conflict copy rather than overwriting it.
- Outline's own outbound commit comes back as a webhook push: it is recognized and does not create a new revision or a loop.
- The token lacks write access on a *Two-way* link: outbound commits fail, the error appears in the sync panel, and inbound sync continues.
- A collection manager tries to link a collection that already has a link: they are told to edit or unlink the existing one.

## Requirements *(mandatory)*

### Functional Requirements

**Workspace control and access**

- **FR-001**: Workspace admins MUST be able to turn Git sync on or off for the workspace in Settings → Features. It is on by default. While it is off, linking is unavailable, webhooks are rejected and no syncing happens in either direction.
- **FR-002**: Only people with *Manage* on a collection MUST be able to create, edit, test, rotate credentials for, take over or delete its link.
- **FR-003**: Linking a collection MUST NOT change who can read or edit any document in Outline. Collection and document permissions stay as they are.

**Linking**

- **FR-004**: A link MUST record provider (GitHub, GitLab, Gitea or *Other Git server*), HTTPS repository URL, access token, branch, folder (default `docs/`), direction (*Two-way* by default, or *From Git only*), and whether outbound commits include editor email addresses (off by default).
- **FR-005**: The system MUST accept a repository URL with embedded credentials (`https://user:token@host/path.git`), use the embedded token when no separate token is given, and store and display only the URL without credentials. Repository URLs that are not HTTPS MUST be rejected.
- **FR-006**: Access tokens and webhook secrets MUST be stored encrypted. They MUST NOT appear in the stored repository URL, any API response other than the one-time display of a newly created or rotated webhook secret, logs, error reports, events or the sync panel.
- **FR-007**: A collection MUST have at most one link.
- **FR-008**: **Test connection** MUST make one read request to the repository through the provider's API and show success, or the status code and a short, credential-free description of the failure. It MUST NOT show the raw response body from the remote server.
- **FR-009**: All requests to a Git server (test, sync, image fetches) MUST refuse private, loopback, link-local and other internal addresses unless the operator has allowed them through Outline's existing private-address allowlist, and MUST apply this check to the resolved address of every request, including redirects.
- **FR-010**: Changing a link's repository host MUST require entering a new access token. A stored token MUST NOT be sent to a server other than the one it was entered for.
- **FR-011**: After saving, the system MUST show the link's webhook URL and webhook secret to the saving manager, and MUST start a first full import of the folder at the current branch head.
- **FR-012**: Testing and saving links MUST be rate limited per user.

**Status and visibility**

- **FR-013**: Any collection with a link MUST show a "Synced with Git" badge, to everyone who can read the collection and to visitors of its public share, with the credential-free repository URL, the branch, the last synced commit, its time, an *Open in Git* link, and a paused state when syncing is paused.
- **FR-014**: The sync panel MUST show collection managers the owner, recent sync runs (commit, files changed, duration, result), the webhook URL, and the last error with the failing operation, the status code and a response summary with credentials and secrets removed.
- **FR-015**: People who can read but not manage the collection, and public share visitors, MUST NOT receive the webhook URL, webhook secret, token, run errors or request and response details.

**Receiving pushes**

- **FR-016**: Each link MUST have its own webhook URL in the form `https://<workspace>/api/gitSync.webhook?id=<link id>`.
- **FR-017**: The webhook MUST verify each request according to the link's configured provider, regardless of the request's headers: a GitHub or Gitea signature over the body, a GitLab token header, and for *Other Git server* links the webhook secret sent in a request header. Requests that fail verification MUST be rejected without queueing any work.
- **FR-018**: The webhook MUST ignore pushes to branches other than the link's branch, and non-push events.
- **FR-019**: Before applying any changes, the sync MUST confirm through the provider that the push's `after` commit is on the linked branch, and for generic hooks that `before` is an ancestor of `after`. Unconfirmed commits MUST NOT be applied.
- **FR-020**: For verified pushes, the sync MUST apply files listed as added or modified under the linked folder as of `after`, and archive documents for files listed as removed. Generic hooks that send only `before` and `after` MUST be diffed between those two commits through the provider.
- **FR-021**: Pushes for the same link MUST be processed one at a time in the order received.
- **FR-022**: The webhook MUST be rate limited per link and MUST enforce a maximum request body size.
- **FR-023**: Each sync run MUST enforce limits on the number of files, the size of each file and the total bytes read, and MUST stop reading as soon as a limit is exceeded.

**Applying files from Git**

- **FR-024**: Files MUST be parsed as OKF: YAML front matter and a Markdown body. `title` sets the document title (the file name is used when it's missing). Folders set nesting, and a folder's `index.md` is that folder's parent document. Only `.md` files and supported image files in the folder are read.
- **FR-025**: A file whose `resource` URL matches a document already in the linked collection MUST update that document in place and move it to match the file's path. A `resource` URL that matches no document in the linked collection MUST be ignored, and the file is treated as new.
- **FR-026**: Files without a matching `resource` MUST be matched by path to documents previously synced from that path, or else create new documents in the linked collection.
- **FR-027**: Changes from Git MUST be applied only if the link owner is an active member who still has *Manage* on the collection, and only within the linked collection. Otherwise the link is paused (FR-037).
- **FR-028**: Changes from Git MUST reach people who have the document open without reloading, and must be applied without losing the collaborative editing state.
- **FR-029**: Revisions and events created from Git MUST be recorded as the link owner with a *via Git* label and the commit SHA, the commit author's name and the commit author's email, shown as unverified text. They MUST NOT be recorded as, or notify on behalf of, any other member.
- **FR-030**: Relative image paths MUST be resolved within the linked folder at the same commit, limited to supported image types and the attachment size limit. Paths that escape the folder MUST be left unchanged.
- **FR-031**: Absolute image URLs MUST be copied into Outline as attachments only when they are absolute `http(s)` URLs with a hostname, subject to the same address restrictions as FR-009 and the attachment size limit.
- **FR-032**: Imported Markdown MUST go through the same sanitization as other Markdown imports. Unsafe links and embeds MUST be neutralized.

**Sending changes to Git**

- **FR-033**: For *Two-way* links, publishing, editing or moving a published document in the linked collection MUST commit its OKF file to the branch at the path matching its place in the collection, debounced to one commit per document 60 seconds after the last change. New documents MUST get their `resource` URL in front matter on their first commit.
- **FR-034**: Outbound commits MUST use the editor's name as author, "Outline" as committer, and a non-identifying author email unless the link has "include editor email addresses" turned on.
- **FR-035**: If the file changed in Git since the last sync, the system MUST NOT overwrite it. It MUST commit the Outline version as `<name>.outline-conflict.md` next to it and show a conflict notice on the document, visible to people who can edit it.
- **FR-036**: The system MUST recognize webhook pushes of its own outbound commits and MUST NOT re-apply them as new revisions.

**Ownership**

- **FR-037**: The link MUST belong to the person who set it up. If that person is suspended, removed from the workspace, or loses *Manage* on the collection, syncing in both directions MUST pause, the badge MUST show the paused state, and managers MUST be prompted to take over.
- **FR-038**: Any collection manager MUST be able to choose **Take over** to become the owner. Syncing resumes under their permissions.
- **FR-039**: Unlinking MUST stop syncing immediately, cancel pending work for that link, delete its credentials and keep all documents in the collection.
- **FR-040**: Deleting the collection MUST delete its link.

**History, events and logging**

- **FR-041**: The system MUST record events when a link is created, updated, taken over or deleted, and for each sync run (link, commit, files changed, duration, result), plus the usual document events for each changed document.
- **FR-042**: Sync errors MUST be logged with link id, provider and failing operation, with tokens, secrets and URL credentials removed.

### Key Entities

- **Git link**: Connects one collection to one repository folder. Holds provider, credential-free repository URL, branch, folder, direction, the email setting, owner, last synced commit and its time, paused state and last error. Belongs to a collection and a workspace.
- **Link credentials**: The access token and webhook secret for a link, stored encrypted and never shown after entry (except the one-time display of a new webhook secret).
- **Sync run**: One inbound or outbound sync attempt. Holds direction, commit, files changed, duration, result and error summary. Visible to collection managers.
- **Synced file mapping**: Associates a document in the linked collection with its file path and last synced content version, used for path matching, moves and conflict detection.
- **Git authorship label**: The commit SHA and unverified commit author name and email attached to a revision created from Git.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For a typical push changing up to 20 files, the median time from push to the change appearing in Outline is under 15 seconds, and 95% complete within 60 seconds.
- **SC-002**: A document edited in Outline in a *Two-way* collection appears on the branch within 2 minutes of the last edit in 95% of cases.
- **SC-003**: Fewer than 2 conflict copies are created per 1,000 syncs.
- **SC-004**: A collection manager can link a collection and complete the first import of a 200-document folder in under 10 minutes, without help from a workspace admin.
- **SC-005**: Renaming or moving a file that carries a `resource` URL keeps 100% of the document's history, comments, stars and inbound links.
- **SC-006**: In security testing, no unverified webhook request, forged commit author or foreign `resource` URL changes content, authorship or location of any document, and no token, secret or credential appears in any response, page, log or event.
- **SC-007**: Within 1 minute of suspending a link owner, no further sync in either direction runs under their account.
- **SC-008**: Among workspaces that adopt the feature, repeated manual OKF or Markdown exports (more than 5 in 90 days) drop by at least 50% within one quarter of GA.
- **SC-009**: Git-related support tickets drop by at least 30% in the two quarters after GA.

## Assumptions

- **From Git only edits**: Documents stay editable in Outline under normal permissions, with a notice that edits are not sent to Git and are replaced by the next Git change to that file (PRD open question 1).
- **One folder per collection** in v1 (PRD open question 2).
- **Debounce** for outbound commits is 60 seconds after the last change per document (PRD open question 3).
- **First import** is shown as the first sync run in the sync panel, not as an entry in Settings → Import (PRD open question 4).
- **Provider verification** follows the link's configured provider, never the request headers. This replaces the PRD's header-based detection, which would let a caller skip signature checks by omitting the header.
- **Generic hooks** must send the link's webhook secret in a header. The PRD's unauthenticated generic hooks are not adopted, because the webhook URL would then let anyone trigger syncs.
- **Commits must be on the branch**: Changes are only applied from commits the provider confirms are on the linked branch, so commits from forks or unmerged pull requests cannot be imported by naming them in a payload.
- **Authorship**: Commit author email is not used to credit edits to workspace members, because anyone can set any email on a commit. The PRD's goal of clear history (G4) is met by showing the commit author's name and email on the *via Git* label. Crediting by verified provider identity can be added later.
- **Offboarding**: A link pauses when its owner is suspended, removed, or loses *Manage*, instead of continuing under their name as the PRD proposed. This follows G5. Managers see a take-over prompt, so documentation doesn't quietly stop updating.
- **Visibility**: The webhook URL, run details and error details are limited to collection managers. Readers and public share visitors see only the badge. Error details are summarized and redacted rather than showing the raw request and response the PRD described, because they can contain credentials or internal network content.
- **Private networks**: Self-hosted Git servers on private addresses work once the operator adds them to Outline's existing private-address allowlist. The PRD's "no operator configuration" requirement is not adopted, because any member who creates a collection can manage it, and unrestricted access would let them reach any internal service from the Outline server. Northwind, Lumen and Kestrel need a one-time operator setting.
- **Credentials in URLs** are accepted at entry, then stripped and stored encrypted with the other credentials.
- **Moving files by `resource`** is limited to documents already in the linked collection, so a pushed file cannot overwrite or pull in documents from other collections (G3).
- **Commit author email**: Outbound commits use a non-identifying email address by default, because repositories such as Orbit's are public and editors' email addresses would otherwise be published. Managers can turn on real email addresses per link (Lumen's request).
- **Limits**: Default limits for webhook body size, files per push, file size and total bytes per run are set during planning and are configurable by the operator.
- **Supported images** are the image types Outline already accepts as attachments.
- **Provider support**: *Other Git server* means a server with a Gitea-compatible contents API (Forgejo, Gogs and similar). Git LFS, submodules and non-Markdown, non-image files are out of scope.
- **Out of scope** (from the PRD): syncing comments, reactions or permissions; a merge conflict resolution UI; changes to the existing GitHub, GitLab and Gitea unfurl integrations.
- **Rollout**: The feature ships behind a `gitSync` feature flag for the design-partner beta from 5 January 2027, then is generally available in 1.14 with the workspace toggle on by default.
- **Dependencies**: Reuses the existing OKF export and import, Markdown import conversion, collaborative state updates, the attachment-from-URL pipeline, encrypted integration credentials and the outbound request filtering with its private-address allowlist.
