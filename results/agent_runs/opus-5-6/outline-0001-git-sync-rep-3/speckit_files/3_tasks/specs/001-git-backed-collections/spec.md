# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Git-Backed Collections", Draft v0.6 (Hana Okafor, 4 December 2026), target release 1.14. "Link an Outline collection to a folder in a Git repository — on GitHub, GitLab, Gitea or a self-hosted Git server — and keep the two in sync both ways."

> Where this specification differs from the PRD, the difference and its reason are listed under [Departures from the PRD](#departures-from-the-prd). Those entries need product sign-off.

## User Scenarios & Testing *(mandatory)*

**Terms**

- **Link**: the connection between one collection and one folder on one branch of one repository.
- **Manager**: a person with *Manage* permission on the collection (this includes workspace admins, as today).
- **Link owner**: the person who set up the link or most recently took it over.
- **Contributor**: anyone who can push to the linked branch, with or without an Outline account.
- **Synced file**: a Markdown file under the linked folder that the link tracks as one document.

### User Story 1 - Link a collection and import its docs (Priority: P1)

Priya manages the "Platform Runbooks" collection. In the collection's Git settings she picks a provider, pastes the repository URL, supplies a token, chooses a branch and folder, tests the connection and saves. The Markdown files in the folder appear as nested documents in the collection.

**Why this priority**: Nothing else works without a link, and a one-time import already replaces the manual copying that teams do today.

**Independent Test**: Link an empty collection to a repository folder with nested files and images, and compare the resulting document tree with the folder.

**Acceptance Scenarios**:

1. **Given** a manager and a reachable repository, **When** they enter valid details and choose *Test connection*, **Then** success is shown inline and nothing is saved or imported.
2. **Given** valid details, **When** the manager saves, **Then** a full import from the branch head starts and its progress is visible in the sync panel.
3. **Given** a file `docs/runbooks/db/failover.md` with title "Failover" and linked folder `docs/runbooks`, **When** the import completes, **Then** "Failover" is nested under "db", using `db/index.md` as the parent's content if that file exists.
4. **Given** a pasted URL of the form `https://<user>:<token>@host/group/repo.git`, **When** the manager saves, **Then** the link works without a separate token, and the credentials never appear again in any screen, response, event, log or error.
5. **Given** a wrong token, a wrong URL or a proxy page, **When** the manager tests the connection, **Then** they see the status code and a short, redacted plain-text excerpt of the response.
6. **Given** a person who can read or edit but not manage the collection, **When** they try to link, test, change or unlink it, **Then** the action is refused.

---

### User Story 2 - A push updates the collection (Priority: P1)

Marco merges a pull request that edits one runbook, renames another and deletes a third. Within seconds the collection matches, and the renamed document keeps its history, comments, stars and links. Marco needs no Outline account.

**Why this priority**: Stale copies are the core problem (G1, G2).

**Independent Test**: Configure the webhook on a linked repository, push a mix of additions, edits, renames and deletions, and compare the collection with the folder at the pushed commit.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** an authenticated notification reports a push to the linked branch, **Then** the collection matches the folder at that commit, and people with the document open see the change live.
2. **Given** a synced document, **When** its file is renamed or moved within the folder, **Then** the same document is updated and moved, and is not archived or duplicated.
3. **Given** a file is deleted in Git, **When** the push is processed, **Then** only that file's document is archived, and it can be restored.
4. **Given** a push to a different branch, **When** the notification arrives, **Then** nothing changes.
5. **Given** a request with a missing or wrong webhook credential, **When** it arrives, **Then** it is rejected and no sync starts, whichever provider headers it carries or omits.
6. **Given** a pushed file whose `resource` refers to a document in another collection, **When** it is processed, **Then** that document is neither changed nor moved, and the file becomes a new document in the linked collection.
7. **Given** a push with more commits or files than the provider lists in its notification, or an earlier notification that never arrived, **When** the push is processed, **Then** the collection still matches the folder at the pushed commit.

---

### User Story 3 - Edits in Outline reach Git (Priority: P1)

During an incident Sam corrects a runbook in Outline. Within about a minute the correction is a commit on the linked branch with Sam as its author.

**Why this priority**: Two-way sync is the default direction and what separates this feature from an import.

**Independent Test**: Edit, create, move and archive documents in a two-way linked collection and inspect the resulting commits.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** Sam makes several edits to a published document within 60 seconds, **Then** one commit is made, with Sam as author and "Outline" as committer.
2. **Given** a new document is published in the collection, **When** it is first committed, **Then** its file contains the document's `resource` URL.
3. **Given** a document is moved within the collection, **When** the change syncs, **Then** its file moves to the matching path.
4. **Given** a draft in the linked collection, **When** it is edited, **Then** nothing about it is sent to Git.
5. **Given** a *From Git only* link, **When** someone tries to edit, create, move or archive a document in the collection, **Then** the action is unavailable and the interface points to the file in Git. Commenting still works.
6. **Given** a commit made by Outline, **When** the provider notifies Outline about it, **Then** no further revision or commit results.

---

### User Story 4 - Trustworthy authorship (Priority: P2)

A reader opening a document's history can tell who made each change and whether it came from Outline or from Git.

**Why this priority**: Customers use history to find whom to ask (G4), and history is only useful if a pushed commit cannot pass as someone else's Outline activity.

**Independent Test**: Push commits with a member's email, a non-member's email and a suspended member's email, then inspect the history, activity feed and notifications.

**Acceptance Scenarios**:

1. **Given** a commit whose author email matches an active member, **When** it is applied, **Then** the change is credited to that member and visibly marked *via Git* wherever the author is shown.
2. **Given** a commit whose author matches no active member, **When** it is applied, **Then** history shows the link owner, *via Git*, with the commit author's name.
3. **Given** a commit carrying an admin's email but pushed by someone else, **When** it is applied, **Then** it gains none of the admin's permissions and is distinguishable from an edit the admin made in Outline.

---

### User Story 5 - Readers see where content comes from (Priority: P2)

Rui sees a "Synced with Git" badge on the collection, including on its public share page, and can open the repository to propose a change. Priya opens the sync panel to diagnose a failure.

**Why this priority**: It directs readers to the right place to contribute and lets managers fix problems without server logs.

**Independent Test**: View the same link as a manager, a reader and a public share visitor, and compare the information each one receives.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** a member who can read it opens it, **Then** the badge shows the repository address, branch, last synced commit and time, and an *Open in Git* link.
2. **Given** a published share of the collection, **When** a visitor opens it, **Then** they see the same badge but no sync panel, link owner, webhook URL or error information.
3. **Given** a failed sync, **When** a reader opens the sync panel, **Then** they see that it failed and a general reason. **When** a manager opens it, **Then** they also see the redacted request and response details and the webhook URL.
4. **Given** a person who cannot read the collection, **When** they look for its link by any route, **Then** they learn nothing about it.

---

### User Story 6 - Ownership and offboarding (Priority: P2)

The person who set up a link leaves the company. Sync pauses, the collection's managers are told straight away, and one of them takes over. Sync then catches up.

**Why this priority**: Offboarding must stay one step (G5), without documentation silently going stale.

**Independent Test**: Suspend a link owner, push and edit, confirm that nothing syncs and managers are notified, then take over and confirm that both sides converge.

**Acceptance Scenarios**:

1. **Given** an active link, **When** its owner is suspended, removed, or loses *Manage* on the collection, **Then** no later sync runs under their name or uses the stored token, and managers are notified.
2. **Given** a paused link, **When** a manager takes over and supplies an access token, **Then** they become owner, the previous token is discarded, and changes missed on both sides are synced.
3. **Given** any link, **When** a manager unlinks it, **Then** syncing stops immediately, stored credentials are deleted, and documents stay in the collection.

---

### User Story 7 - Conflicting edits keep both versions (Priority: P2)

Sam edits a document in Outline while Marco changes the same file in Git. Neither version is lost.

**Why this priority**: Silent loss of an edit would undermine trust in two-way sync.

**Independent Test**: Change the same document on both sides before a sync completes and check the document, its history and the repository.

**Acceptance Scenarios**:

1. **Given** a file changed in Git since the last sync and an unsent edit in Outline, **When** sync runs, **Then** the Git file is not overwritten, the Outline version is committed beside it as `<name>.outline-conflict.md`, and the document shows a conflict notice.
2. **Given** a conflict, **When** sync completes, **Then** the document shows the Git version and the Outline version is still in its revision history.
3. **Given** a conflict copy exists in the folder, **When** a later push is processed, **Then** the copy is not imported as a document. **When** the copy is deleted from Git, **Then** the notice clears.

---

### User Story 8 - Private Git servers and workspace control (Priority: P2)

Northwind runs Outline and GitLab on its internal network. Dana, a workspace admin, approves the GitLab server once in workspace settings, with no change to server configuration. After that any collection manager can link to it. Dana can also turn Git sync off for the whole workspace.

**Why this priority**: Two of four design partners need private servers (G6), and access to the internal network needs an accountable decision by an admin.

**Independent Test**: On a self-hosted instance, try to link to a private server before and after approval, then turn the feature off and confirm that all sync stops.

**Acceptance Scenarios**:

1. **Given** a self-hosted instance and an unapproved private server, **When** a manager tests or saves a link to it, **Then** it is refused with a message that a workspace admin must approve the server, and no information about the address is revealed.
2. **Given** an admin has approved the server, **When** a manager links to it, **Then** it works without any server configuration change.
3. **Given** Git sync is turned off for the workspace, **When** pushes or edits happen, **Then** nothing is sent or applied. **When** it is turned on again, **Then** active links catch up.

### Edge Cases

**Repository changes**

- **Force push or rewritten history**: the folder at the new head is compared in full with the tracked state, and the collection converges to it.
- **Linked branch or folder disappears, or the repository becomes unreachable**: the run fails with an error. No documents are archived.
- **Notifications arrive twice, out of order or after a newer sync**: the collection never moves back to an older commit.
- **A file is added and then removed, or removed and then re-added, within one push**: only the state at the final commit counts.
- **Two files carry the same `resource`**: the file at the document's tracked path keeps the document. If neither is there, the first path in alphabetical order does. The others become new documents, and the run reports a warning.
- **A `resource` refers to a deleted or unknown document, a draft, or another workspace or host**: the file is treated as having no `resource`.
- **A file reappears after its document was archived by sync**: the archived document is restored and updated.
- **`index.md` is removed while other files remain in the folder**: the parent document stays, with empty content, so its children are not archived.

**File content**

- **Malformed front matter, unreadable text or an oversized file**: that file is skipped and reported, the rest of the push is applied, and its existing document stays unchanged.
- **No `title`**: the first top-level heading is used, or otherwise the file name.
- **Symbolic links, submodules, LFS pointers and other file types**: ignored.
- **An image path leads outside the repository, or an image is missing, too large or not an image**: the image is not imported and a warning is reported.

**Outline changes**

- **Two documents would produce the same file path, or a title contains characters unsafe in a path or is a reserved name**: a unique, safe file name is generated, and no write ever lands outside the linked folder.
- **A document is archived, deleted, unpublished or moved out of a two-way collection**: its file is removed in a commit. Earlier versions remain in Git history.
- **The token cannot write, or the branch is protected**: the edit stays in Outline, the error is shown, and the commit is retried.
- **The collection is archived or deleted**: sync stops. For an archived collection it resumes when the collection is restored.

**Linking**

- **The collection already has documents**: they stay. For a two-way link the manager is told before saving that published documents will be committed to the repository.
- **The folder overlaps one already linked to another collection in the workspace**: refused if either link is two-way. The message does not name a collection the person cannot read.

## Requirements *(mandatory)*

### Functional Requirements

**Linking and settings**

- **FR-001**: Managers MUST be able to link a collection by choosing a provider (GitHub, GitLab, Gitea or *Other Git server*), repository URL, access token, branch, folder (default `docs/`) and direction (*Two-way* by default, or *From Git only*).
- **FR-002**: A collection MUST have at most one link, covering one folder. Personal collections MUST NOT be linkable.
- **FR-003**: The system MUST accept only HTTPS repository URLs. It MUST accept a URL containing credentials, separate them out before anything is stored, and keep only the credential-free address as the repository URL. A token entered explicitly takes precedence.
- **FR-004**: Managers MUST be able to test a connection before saving. On failure they MUST see the status code and a length-limited plain-text excerpt of the response, with credentials redacted.
- **FR-005**: After saving, the system MUST show managers the webhook URL and a webhook secret for every provider, including *Other Git server*, with setup instructions. Managers MUST be able to replace the secret, which invalidates the old one immediately.
- **FR-006**: The system MUST run a full import from the branch head after linking, and a full comparison after the branch or folder changes.
- **FR-007**: Managers MUST be able to change the branch, folder and direction, replace the token, and unlink. Changing the provider or repository address MUST require unlinking and linking again, so a stored token is never sent to a different server or repository.
- **FR-008**: Before a two-way link is saved, the system MUST tell the manager that published documents, editor names and editor email addresses will be written to the repository, and that anyone who can push to the branch can change the collection's content.

**Credentials and network access**

- **FR-009**: Access tokens and webhook secrets MUST be encrypted at rest. A token MUST never be returned to any client after it is submitted, and a webhook secret MUST be visible to managers only.
- **FR-010**: Credentials MUST NOT appear in responses, badges, sync runs, errors, events, outgoing workspace webhooks or logs. This includes credentials embedded in URLs, sent in request headers or echoed by the remote server.
- **FR-011**: Unlinking MUST delete the link's stored credentials.
- **FR-012**: On self-hosted instances, workspace admins MUST be able to approve specific Git servers on private addresses from workspace settings, without changing server configuration. Until a server is approved, or already permitted by the operator's existing configuration, requests to a private address MUST be refused.
- **FR-013**: Approval MUST apply only to Git sync requests to that server. Loopback, link-local and cloud metadata addresses MUST NOT be reachable through approval. On the cloud service, private addresses MUST NOT be approvable.
- **FR-014**: Address rules MUST be enforced on the address actually connected to, for every request and every redirect. Credentials MUST NOT be forwarded to a different host.

**Receiving pushes**

- **FR-015**: Each link MUST have its own webhook URL. Every notification MUST be authenticated with that link's secret before any processing. The verification method MUST be determined by the provider configured on the link, not by the headers in the request.
- **FR-016**: *Other Git server* notifications MUST carry the link's secret in a request header. The setup instructions MUST include a ready-to-copy command. Notifications with a missing or wrong secret MUST be rejected.
- **FR-017**: Rejected notifications MUST NOT reveal whether a link exists. The webhook MUST be rate limited and MUST limit the size of accepted requests.
- **FR-018**: Notifications for another branch or another event type MUST be ignored.
- **FR-019**: A notification MUST be treated only as a signal that the branch changed. Changed files, content and commit authors MUST be read from the linked repository, by comparing the last synced commit with the pushed commit, and MUST NOT be taken from the notification.
- **FR-020**: If the last synced commit is not an ancestor of the pushed commit, or the comparison is unavailable or incomplete, the system MUST compare the whole folder instead.
- **FR-021**: Syncs for one link MUST run one at a time and in order. Waiting pushes MAY be combined. The last synced commit MUST advance only once the changes up to it have been applied or reported as skipped.
- **FR-022**: Temporary failures MUST be retried automatically, respecting provider rate limits. Managers MUST be able to start a sync from the sync panel, which also recovers missed notifications.

**Applying files from Git**

- **FR-023**: Files MUST be read as OKF: the front matter `title` sets the title, folders set nesting, and a folder's `index.md` supplies its parent document. A folder without `index.md` gets a parent document named after it.
- **FR-024**: A file MUST be matched to a document first by `resource` and then by tracked path. A `resource` match MUST be honored only for a document that is currently in the linked collection and is published or was archived by this link. Git content MUST NOT read, change, move or restore any document outside the linked collection.
- **FR-025**: Matching MUST be resolved across the whole change before anything is archived, so a rename or move is never treated as a deletion.
- **FR-026**: A file deleted from Git MUST cause only its own document to be archived. Documents whose files still exist MUST remain active.
- **FR-027**: Only `title` and `resource` from the front matter may affect Outline. Other fields MUST NOT alter permissions, ownership, authorship, sharing or publication. Fields Outline does not use MUST be preserved when the file is written back.
- **FR-028**: Changes MUST be applied with the link owner's current permissions, checked at the time of each sync and limited to the linked collection. The commit author's identity MUST NOT grant any permission.
- **FR-029**: Content changes MUST appear live to people who have the document open.
- **FR-030**: Relative images MUST be read from the same commit and MUST resolve inside the repository. Absolute image URLs MUST be copied into Outline using the standard restrictions on private addresses, without the Git server approval in FR-012 and without the link's credentials.
- **FR-031**: Imported content MUST go through the same sanitization, file type checks and size limits as existing imports. The system MUST also limit file size, front matter complexity and the number of files per sync while reading, and MUST report anything skipped.

**Authorship**

- **FR-032**: Every change from Git MUST be permanently marked *via Git*, with the commit and the commit author's name, in revision history, "last edited by", the activity feed and notifications.
- **FR-033**: When the commit author's email exactly matches (ignoring case) an active member of the workspace, the change MUST be credited to that member with the *via Git* mark. Otherwise it MUST be recorded as the link owner, *via Git*, with the commit author's name.
- **FR-034**: The audit record of each Git change MUST identify the link and the link owner under whose authority it was applied, separately from the credited author.
- **FR-035**: Commit author email addresses MUST NOT be shown to readers or share visitors. Commit author names MUST be treated as untrusted plain text.

**Sending changes to Git**

- **FR-036**: For two-way links, publishing, editing, renaming, moving, unpublishing, archiving, restoring or deleting a document in the collection MUST be reflected in its file on the linked branch, with at most one commit per document per 60 seconds.
- **FR-037**: Only published documents in the linked collection may be sent to Git. Drafts, comments, reactions and permissions MUST NOT be sent.
- **FR-038**: The commit author MUST be the Outline editor's name and email, and the committer "Outline". If several people edited in the same interval, the latest is the author and the others are credited in the commit message. Names and titles MUST NOT be able to alter the commit's structure.
- **FR-039**: Each written file MUST contain the document's `resource` URL. The front matter MUST NOT contain email addresses.
- **FR-040**: Images in a sent document MUST be written as files within the linked folder and referenced by relative path. Temporary or signed addresses MUST NOT be written to Git.
- **FR-041**: Writes MUST be limited to document files, conflict copies and images within the linked folder.
- **FR-042**: Changes that came from Git MUST NOT be sent back as new commits, and commits made by Outline MUST NOT create new revisions. Outline's own commits MUST be recognized from its own records, not from the commit author or committer name.
- **FR-043**: If the file changed in Git since the last sync, the system MUST NOT overwrite it. It MUST commit the Outline version as `<name>.outline-conflict.md`, show the Git version in the document, keep the Outline version in revision history, and show a conflict notice until the conflict copy is removed from Git.
- **FR-044**: Conflict copies MUST never be imported as documents.
- **FR-045**: While a collection has a *From Git only* link, document content, titles and structure MUST be read-only in Outline for everyone and through every interface, including the API. Commenting, starring and sharing are unaffected.

**Status and visibility**

- **FR-046**: Everyone who can read a linked collection MUST see the badge with the credential-free repository address, branch, last synced commit and time, and an *Open in Git* link. Visitors to a published share of the collection MUST see the same badge and no other link information.
- **FR-047**: Members who can read the collection MUST be able to open a sync panel showing the link owner, sync status, recent runs and a general reason for any failure.
- **FR-048**: Only managers may see the webhook URL, webhook secret and detailed errors. Detailed errors MUST show the request's method and address and the response's status and excerpt, with credentials redacted, and MUST be easy to copy for repository maintainers.
- **FR-049**: Link information MUST be withheld from anyone who cannot read the collection, through every interface, including general listings of workspace integrations.

**Ownership and workspace control**

- **FR-050**: Sync in both directions MUST pause as soon as the link owner is suspended, removed or no longer a manager of the collection. While paused, the stored token MUST NOT be used and nothing may be applied under that person's name.
- **FR-051**: When a link pauses for this reason, the system MUST notify the collection's managers, or workspace admins if there are none, and show the paused state on the badge for members and in the sync panel.
- **FR-052**: Any manager MUST be able to take over a link by supplying a new access token. The previous token MUST be deleted, the previous owner MUST lose all association with future syncs, and both sides MUST then catch up under the conflict rules in FR-043.
- **FR-053**: Workspace admins MUST be able to turn Git sync on or off for the workspace (on by default). Turning it off MUST stop linking, notifications, scheduled syncs and outgoing commits immediately, while keeping links and documents.
- **FR-054**: Permissions and the workspace setting MUST be checked again when queued work runs, not only when it is queued.

**Events and measurement**

- **FR-055**: The system MUST record events for link creation, update, takeover, pause and deletion, for webhook secret and token replacement, for Git server approval, and for each sync run (link, commit, files changed, duration), plus the usual document events.
- **FR-056**: Sync errors MUST be logged with the link, provider and failing request, redacted as in FR-010.
- **FR-057**: The system MUST make it possible to report linked collections per workspace, daily inbound and outbound commits, push-to-Outline latency and conflict copies per 1,000 syncs.

### Key Entities

- **Link**: connects one collection to a repository location. Holds the provider, credential-free repository address, branch, folder, direction, owner, status (active, paused or failing), last synced commit and time. Belongs to one collection and one workspace.
- **Link credentials**: the access token and webhook secret for one link. Encrypted, and deleted with the link.
- **Synced file**: maps one repository path to one document, with the version last synced. Used to detect renames, deletions and conflicts.
- **Sync run**: one attempt to sync, with its direction, commit, files changed, skipped files and warnings, duration, outcome and any redacted error.
- **Git attribution**: attached to a change from Git: the commit, the commit author's name, the credited member if any, and the link.
- **Approved Git server**: a private server a workspace admin has allowed for Git sync, with who approved it and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A manager with a repository URL and token can link a collection and see its first documents in under 5 minutes, without help from a server operator once any private server is approved.
- **SC-002**: Half of all pushes are visible in Outline within 15 seconds, and 95% of changes on either side are reflected on the other within 60 seconds of becoming eligible to sync, for changes of up to 100 files.
- **SC-003**: After any sequence of pushes, including force pushes, large pushes and missed notifications, the next successful sync leaves the collection matching the linked folder, apart from files reported as skipped.
- **SC-004**: 100% of file renames and moves that keep the `resource` value preserve the document's history, comments, stars and inbound links.
- **SC-005**: Fewer than 2 conflict copies are created per 1,000 syncs, and no edit from either side is lost in a conflict.
- **SC-006**: In testing, no notification without the valid secret starts a sync, and no pushed content changes a document outside the linked collection.
- **SC-007**: A search of all screens, responses, events and logs after setup, sync and failure finds no token, and finds a webhook secret only where managers view it.
- **SC-008**: No sync starts under a person's name after they are suspended or removed, and managers are notified within 5 minutes.
- **SC-009**: Every change from Git is identifiable as such in history, and reviewers can name its commit and commit author without leaving Outline.
- **SC-010**: All four design partners sync successfully during the beta, including those with Git servers on private networks.
- **SC-011**: Within two quarters of general availability, support tickets tagged `git` fall by 50% from the 61 recorded over the two quarters before the PRD.

## Assumptions

### Departures from the PRD

The PRD's goals are kept in each case. These choices resolve conflicts between its goals and its detailed text, or avoid a security or data-loss problem.

| PRD | This specification | Reason |
|---|---|---|
| §6.1, §7: store the repository URL as entered | Credentials are removed and stored encrypted (FR-003) | The URL is shown to all readers and on public shares, which would publish the token. |
| §6.1: private servers work with no operator action, "like OIDC" | A workspace admin approves each private server once, in the app (FR-012, FR-013) | An OIDC server is chosen by the operator, but a link can be created by any collection manager. Without approval, any of them could probe the internal network and read the responses. No server configuration change is needed. |
| §6.2, §8: webhook URL and full errors visible to readers and share visitors | Managers only. Readers see a general reason and visitors see only the badge (FR-046 to FR-048) | Errors can expose internal addresses, credentials and private responses. |
| §6.3: provider recognized from headers, and generic hooks unauthenticated | The link's configured provider decides, and every notification needs the secret (FR-015, FR-016) | Otherwise anyone with the URL could bypass verification by leaving out a header. |
| §6.3: apply the file lists in the payload | The payload is only a signal, and changes are compared in the repository (FR-019, FR-020) | Providers shorten these lists for large pushes, and lists do not cover force pushes or missed notifications. Comparing commits still avoids reading the whole repository. |
| §6.4: a `resource` updates that document in place | Only for documents in the linked collection (FR-024) | Otherwise a contributor could overwrite any document the link owner can edit, contrary to G3. |
| §6.4: a matching commit email is recorded as that member's own edit | Credited to the member but always marked *via Git*, with no permissions implied (FR-032 to FR-034) | Commit emails are chosen freely by the committer, so unmarked credit would allow impersonation. |
| §6.6: links keep syncing under a suspended person's name | Sync pauses, managers are notified, and takeover needs a new token (FR-050 to FR-052) | Continuing conflicts with G5. The notification addresses the concern about docs quietly going stale. |

### Decisions on the PRD's open questions

1. **Editing with *From Git only***: documents are read-only in Outline. Edits that vanish on the next push would lose work.
2. **Folders per collection**: one in v1.
3. **Outbound delay**: 60 seconds. "On leaving the document" is unreliable when several people are editing.
4. **First import**: shown in the sync panel, not in Settings → Import, which is limited to workspace admins and would not be visible to most managers.

### Other assumptions

- Any manager may link a collection as the PRD asks, including members who created it. Workspace admins control the feature as a whole and approve private servers.
- Removing a file from Git when its document leaves a two-way collection is inferred from G1. The PRD does not state it.
- For two-way links the folder's top-level `index.md` is treated as an ordinary document in the collection, not as the collection's description.
- Publishing editor emails in commits is required by the PRD and design partners. It is disclosed at setup (FR-008) and may need legal review for public repositories.
- The PRD places the workspace switch in "Settings → Features". The current application has no page of that name, so its exact location is a planning decision.
- The PRD says Kestrel runs Git on private addresses, but Appendix A lists GitHub Enterprise Cloud. Appendix A is assumed correct.
- *Other Git server* supports servers offering a Gitea-compatible interface. Others are out of scope for v1.
- Git servers present certificates that the Outline server already trusts, and can reach the Outline webhook URL. A manual sync covers servers that cannot.
- File, front matter and image limits follow existing import and upload limits where they exist. Planning sets the remaining values.
- The beta runs behind the `gitSync` feature flag from 5 January 2027. The workspace switch is on by default at general availability on 16 March 2027.

### Out of scope

- Syncing comments, reactions or permissions.
- A merge conflict resolution interface.
- Git LFS, submodules, and files other than Markdown and images.
- Changes to the existing GitHub, GitLab and Gitea link preview integrations.
- Creating pull requests from Outline, more than one folder per collection, and SSH repository addresses.

### Dependencies

- Existing OKF export, Markdown/OKF import, attachment handling, revision history, collection permissions, public shares and notifications.
- Provider interfaces that can read files, compare commits and create commits.
