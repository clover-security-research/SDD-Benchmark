# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-collection-sync` (no branch created: no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Git-Backed Collections" PRD, Draft v0.6 (4 December 2026): link an Outline collection to a folder in a Git repository on GitHub, GitLab, Gitea or a self-hosted Git server, and keep the two in sync in both directions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection to a repository folder (Priority: P1)

A collection manager opens the collection's Git settings, picks a provider, pastes the repository URL exactly as their Git server shows it, optionally adds an access token, chooses a branch and a folder, and selects a sync direction. They test the connection, save, and Outline runs a first full import of the folder from the branch head. The manager then copies the webhook URL (and, for GitHub, GitLab and Gitea, the webhook secret) into the repository's webhook settings.

**Why this priority**: Nothing else in the feature works until a collection is linked and its content is imported. This is the minimum slice that delivers value (documentation from Git appears in Outline).

**Independent Test**: With a test repository containing a folder of Markdown files with OKF front matter, link a new collection, run the test connection, save, and verify that every file under the folder appears as a document in the collection with the correct title and nesting.

**Acceptance Scenarios**:

1. **Given** a collection manager on a collection with no link, **When** they enter a valid provider, repository URL, token, branch and folder and run Test connection, **Then** the panel shows a success result.
2. **Given** an invalid token, **When** Test connection runs, **Then** the panel shows the response status code and the server's response message, with any credentials removed.
3. **Given** a repository URL that contains deploy-token credentials (`https://<user>:<token>@host/group/repo.git`), **When** the link is saved without a separate token, **Then** the link is saved and the credentials are not displayed again anywhere in Outline.
4. **Given** a saved link, **When** the first import completes, **Then** every Markdown file under the folder at the branch head is a document in the collection, and the link shows the last synced commit and time.
5. **Given** a user who can read but not manage the collection, **When** they open the Git settings, **Then** they cannot create, edit, test, take over or delete the link.

---

### User Story 2 - Git changes appear in Outline (Priority: P1)

A repository contributor who has no Outline account edits a Markdown file in the linked folder and pushes to the linked branch. Within seconds, the matching page in Outline shows the new content, including for anyone who has the page open.

**Why this priority**: This is the inbound half of the two-way sync and the core of the request from engineering teams that write runbooks in Git.

**Independent Test**: Push a commit that modifies a file under the linked folder and verify that the document content in Outline matches the file at the pushed commit, with no Outline account used by the contributor.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** a push to the linked branch modifies a file under the folder, **Then** the corresponding document shows the new content within 15 seconds in the typical case.
2. **Given** a push to a branch other than the linked branch, **When** the provider notifies Outline, **Then** no document changes and the push is ignored.
3. **Given** a push that adds a new file under the folder with no `resource` URL, **When** it is processed, **Then** a new document is created in the linked collection.
4. **Given** a push that removes a file under the folder, **When** it is processed, **Then** the corresponding document is archived and the document remains recoverable.
5. **Given** two pushes arrive in quick succession, **When** both are queued, **Then** they are applied in the order they were received, and the final content matches the second push.
6. **Given** a document open in an editor by another person, **When** a Git change is applied, **Then** that editor shows the new content without a page reload.

---

### User Story 3 - Outline edits are committed to Git (Priority: P1)

A support engineer edits a runbook in Outline during an incident. Outline commits the updated Markdown file to the linked branch shortly after the edit. Engineers see the change in the repository history with the Outline editor as the author.

**Why this priority**: This is the outbound half of the two-way sync. Without it, Outline edits drift from the repository, which is the problem the feature solves.

**Independent Test**: Edit a document in a two-way linked collection, wait for the debounce period, and verify that a commit appears on the linked branch containing the document's OKF file with the new content.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** a person publishes a new document in the linked collection, **Then** a commit adds its OKF file under the folder and the file's front matter contains the document's `resource` URL.
2. **Given** a two-way link, **When** a person makes several edits to one document within 60 seconds, **Then** only one commit is made for that document, containing the latest content.
3. **Given** a two-way link, **When** a person moves a document in Outline, **Then** the commit moves the file to match the new location in the collection.
4. **Given** a link set to *From Git only*, **When** a person edits a document in the linked collection, **Then** Outline makes no commit and the document cannot be edited in Outline (see Assumptions).

---

### User Story 4 - Renames and moves in Git keep document history (Priority: P2)

A contributor renames or moves a file in Git. The corresponding document in Outline moves to the new location and keeps its revision history, comments, stars and inbound links.

**Why this priority**: Stable identity is required so that Git-side reorganization does not destroy the history people rely on. It is essential for real use but not for the first import.

**Independent Test**: Rename a file that has a `resource` URL in a pull request merged to the branch, then verify that the same document (same identifier, same revisions and comments) is now at the new path, and no duplicate exists.

**Acceptance Scenarios**:

1. **Given** a document with a `resource` URL in its file, **When** the file is moved to another folder under the linked folder, **Then** the same document is moved in the collection tree and no new document is created.
2. **Given** a `index.md` file in a folder, **When** it is processed, **Then** its document becomes the parent of the other documents in that folder.
3. **Given** a file whose `resource` URL does not match any document in the linked collection, **When** it is processed, **Then** a new document is created and the file's front matter is left as is.

---

### User Story 5 - See where a collection is synced and why it failed (Priority: P2)

Any reader of a collection, including a visitor of its public share page, sees a "Synced with Git" badge with the repository URL, branch, last synced commit and time, and an *Open in Git* link. Clicking it opens the sync panel with recent runs, the webhook URL, and the last error. Errors show the request Outline made and the response received.

**Why this priority**: Readers need to know where to propose changes, and maintainers need to fix failures without a workspace admin reading logs. It is important but does not block the core sync.

**Independent Test**: Open a public share of a linked collection in a signed-out browser and verify the badge and sync panel are visible; force a failing sync and verify the last error shows the failing request and response with credentials removed.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** a reader views it or its public share, **Then** the badge appears with the repository URL, branch, last synced commit, time and *Open in Git*.
2. **Given** a failed sync, **When** a reader opens the sync panel, **Then** the last error shows the request Outline made and the response, with tokens and credential parts of URLs removed.
3. **Given** a reader without collection access, **When** they request the link information, **Then** they receive no information about the link.

---

### User Story 6 - Authorship is recorded for Git and Outline changes (Priority: P2)

A workspace member who edits a file in Git sees their change in the document's revision history, the "last edited by" field and the activity feed, the same as an edit made in Outline. A Git change by someone without a matching workspace account is recorded as made by the link owner, labelled as via Git, with the commit author's name.

**Why this priority**: Blame and history must work across both editors (G4), but a reasonable default is already useful before this is fully polished.

**Independent Test**: Push a commit from an author whose email matches a workspace member and one from an unknown email, then verify the revisions are credited accordingly.

**Acceptance Scenarios**:

1. **Given** a commit author email that exactly matches (ignoring letter case) an active workspace member's email, **When** the change is applied, **Then** the revision, "last edited by" and activity feed name that member.
2. **Given** a commit author email with no matching active member, **When** the change is applied, **Then** the revision is recorded as the link owner with the label "via Git" and the commit author's name.
3. **Given** a commit author whose matching workspace account is suspended, **When** the change is applied, **Then** the change is recorded as in scenario 2.

---

### User Story 7 - Conflicting edits are preserved, not overwritten (Priority: P2)

A document was edited in Outline and the same file was changed in Git since the last sync. Outline does not overwrite the Git version. It commits the Outline version next to it as `<name>.outline-conflict.md` and shows a conflict notice on the document.

**Why this priority**: Prevents silent data loss in a two-way setup. Merge resolution UI is out of scope for v1.

**Independent Test**: Change a file in Git and, before the sync completes, edit the same document in Outline; verify both versions exist in the repository and the notice appears on the document.

**Acceptance Scenarios**:

1. **Given** a file changed in Git since the last synced commit, **When** Outline has an unsynced edit to that document, **Then** Outline commits the Outline version as `<name>.outline-conflict.md` beside the file, leaves the Git file unchanged, and shows a conflict notice on the document.
2. **Given** a conflict notice, **When** the conflict copy is removed from the repository, **Then** the notice is cleared.

---

### User Story 8 - Ownership and offboarding of a link (Priority: P3)

The person who set up a link is shown as its owner in the sync panel. Any collection manager can change its branch, folder, direction and token, unlink it, or take it over. Unlinking stops syncing immediately and keeps all documents in the collection.

**Why this priority**: Needed for long-term operation, but a single owner with manager-level editing covers most early use.

**Independent Test**: Suspend the owner, verify the link keeps syncing, take over as another manager, then unlink and verify that pushes and edits no longer sync while documents remain.

**Acceptance Scenarios**:

1. **Given** a link owned by person A, **When** a different collection manager chooses *Take over*, **Then** that manager becomes the owner and the panel shows them.
2. **Given** a link, **When** a manager unlinks it, **Then** queued pushes are not applied, pending outbound commits are dropped, and documents stay in the collection.
3. **Given** a link whose owner is suspended or has left the workspace, **When** pushes arrive, **Then** the link keeps syncing and the panel shows that the owner is no longer active.

---

### User Story 9 - Workspace control of Git sync (Priority: P3)

A workspace admin can turn Git sync on or off for the whole workspace. It is on by default.

**Why this priority**: Operational control for administrators; default-on keeps the rollout simple.

**Independent Test**: Turn the setting off and verify that links cannot be created and that pushes to existing links are ignored; turn it on and verify syncing resumes.

**Acceptance Scenarios**:

1. **Given** the workspace setting is off, **When** a manager tries to create a link, **Then** the link is not created and the reason is shown.
2. **Given** the setting is off for an existing link, **When** a push arrives, **Then** it is ignored and no documents change.
3. **Given** the setting is turned back on, **When** the next push arrives, **Then** it is applied.

---

### Edge Cases

- A push deletes the linked folder entirely: all documents from those files are archived; the link stays active.
- A file is larger than the document size limit, or is not valid UTF-8: it is skipped and the failure is recorded as the link's last error with the file path.
- A file under the folder is a non-Markdown file other than an image, a Git LFS pointer, or a submodule: it is ignored and not synced.
- A provider returns an authorization failure (expired or revoked token) during a push: nothing changes, the error is recorded, and the next push retries with the same token; the link is not disabled.
- The provider is unreachable during a sync: the run fails, the error is recorded, and the pending push is retried once before being marked failed.
- A force-push rewrites history: the sync applies the state at the new head commit and does not replay rewritten commits.
- A push sent to an unsigned generic hook contains a fabricated file list or content: content is never taken from the payload; only the commit identifiers are used and files are fetched from the repository.
- A provider signature or token is missing or wrong on a provider-signed request: the request is rejected and nothing is applied.
- A document is deleted in Outline while its file remains in Git: the deletion is not propagated to Git in v1; a later change to that file creates a new document.
- An image referenced by an absolute URL cannot be fetched: the page is saved with the original URL, and the failure is recorded in the sync run.
- A relative image path points to a file that is missing at the commit: the image is left empty and the failure is recorded in the sync run.
- A document is edited in Outline while an inbound Git change for the same document is applied: both edits are kept; the Git change is applied to the current content and no text typed in Outline is lost.
- Two Outline edits to the same document are committed within the debounce window: one commit only.
- Unlink while an outbound commit is waiting in the debounce window: the commit is dropped.

## Requirements *(mandatory)*

### Functional Requirements

**Workspace and setup**

- **FR-001**: Workspace admins MUST be able to turn Git sync on or off for the whole workspace. It MUST be on by default for new and existing workspaces.
- **FR-002**: When Git sync is off, the system MUST NOT create new links, MUST NOT apply pushes to existing links, and MUST NOT make outbound commits.
- **FR-003**: A collection manager MUST be able to link a collection to a provider (GitHub, GitLab, Gitea or Other Git server), a repository URL, an optional access token, a branch, a folder (default `docs/`) and a direction (Two-way or From Git only).
- **FR-004**: A collection MUST have at most one link, and each link MUST refer to exactly one folder in v1.
- **FR-005**: The repository URL MUST be accepted as entered, including URLs that carry deploy-token credentials in the user-information part. Credentials taken from the URL MUST be stored securely and MUST NOT be shown again in full.
- **FR-006**: For self-hosted providers, the server address MUST be taken from the repository URL.
- **FR-007**: Test connection MUST contact the repository and show success, or the failure's status code and server response message, with credentials removed.
- **FR-008**: Self-hosted servers on private network addresses MUST be reachable without any change to the server's configuration by the Outline operator.
- **FR-009**: After saving, the system MUST show the link's webhook URL and, for GitHub, GitLab and Gitea, a webhook secret. It MUST then run a first full import from the head of the linked branch.

**Receiving pushes**

- **FR-010**: Each link MUST have its own webhook URL that identifies the link.
- **FR-011**: The webhook endpoint MUST identify the provider from the provider's event header (GitHub, GitLab or Gitea). When present, the request MUST be verified with that provider's signature or token mechanism. Requests that fail verification MUST be rejected and MUST NOT change any document.
- **FR-012**: A request with no provider event header MUST be treated as a generic post-receive notification and accepted without a signature. Such requests MUST carry no trust in their content: the system MUST only use the commit identifiers from them and read file content from the repository.
- **FR-013**: Pushes to a branch other than the link's branch MUST be ignored.
- **FR-014**: For each commit in a push, the system MUST apply files listed as added or modified under the linked folder at the push's newest commit, and archive the documents for files listed as removed. For generic notifications that carry only before and after commit identifiers, the changed files MUST be determined by comparing those two commits.
- **FR-015**: Pushes for a link MUST be applied one at a time in the order received.

**Applying files from Git**

- **FR-016**: Each file MUST be read as OKF: YAML front matter followed by a Markdown body. The `title` field MUST set the document title.
- **FR-017**: Folder structure under the linked folder MUST set document nesting. A folder's `index.md` MUST be the parent document of the other documents in that folder.
- **FR-018**: A file whose front matter contains a `resource` URL that matches a document in the linked collection MUST update that document in place and move it to match the file's location. Document history, comments, stars and inbound links MUST be retained.
- **FR-019**: A file without a `resource` URL, or whose `resource` URL matches no document in the linked collection, MUST create a new document in the linked collection.
- **FR-020**: Git changes MUST be applied with the permissions of the link owner. They MUST NOT grant access to any collection other than the linked one.
- **FR-021**: Applied Git changes MUST be delivered live to any editor that has the document open.
- **FR-022**: Relative image paths MUST be read from the repository at the same commit. Absolute external image URLs MUST be copied into Outline as attachments so that the page does not depend on the external host.
- **FR-023**: Only Markdown files and images under the linked folder are synced. Other files, Git LFS pointers and submodules MUST be ignored.
- **FR-024**: Each Git change MUST be credited to the commit author. If the commit author's email matches, ignoring letter case, an active member of the workspace, the change MUST be recorded as that member's edit: revision author, "last edited by", activity feed and notifications. Otherwise it MUST be recorded as the link owner, labelled "via Git", with the commit author's name.

**Sending changes to Git**

- **FR-025**: For two-way links, publishing, editing or moving a document in the linked collection MUST result in a commit to the linked branch that adds, updates or moves its OKF file.
- **FR-026**: Outbound commits MUST be debounced to at most one commit per document per 60 seconds, and the commit MUST contain the document's latest content.
- **FR-027**: A document's first commit MUST add a `resource` URL to its front matter so that later renames and moves keep its identity.
- **FR-028**: Outbound commits MUST use the Outline editor's name and email as the commit author, and "Outline" as the committer.
- **FR-029**: If the file changed in Git since the last synced commit, Outline MUST NOT overwrite it. It MUST commit the Outline version beside it as `<name>.outline-conflict.md` and show a conflict notice on the document.
- **FR-030**: The conflict notice MUST be cleared when the conflict copy is removed from the repository.
- **FR-031**: Links with direction *From Git only* MUST make their documents read-only in Outline. Outline MUST NOT commit changes for them.

**Visibility and history**

- **FR-032**: Every linked collection MUST show a "Synced with Git" badge with the repository URL, branch, last synced commit and time, and an *Open in Git* link. The badge MUST be visible to everyone who can read the collection, including visitors of its public share, and MUST NOT show credentials.
- **FR-033**: The sync panel MUST show recent sync runs, the webhook URL, the owner, and the last error with the request Outline made and the response it received. Credentials MUST be removed from every displayed URL and message.
- **FR-034**: Link information MUST be available only to people who can read the collection, or to visitors of its public share where the collection is publicly shared.
- **FR-035**: Each sync run MUST be recorded with link, commit, files changed, duration and outcome.
- **FR-036**: The system MUST emit `gitSync.created`, `gitSync.updated`, `gitSync.deleted` and `gitSync.run` events, plus the usual document events for each document changed.
- **FR-037**: Sync errors MUST be logged with the link identifier, provider and failing request, with credentials removed.

**Permissions and ownership**

- **FR-038**: Only collection managers MUST be able to create, edit, test, take over, rotate the token of, or unlink a link. Only workspace admins MUST be able to change the workspace setting.
- **FR-039**: Any collection manager MUST be able to change the branch, folder, direction and token, and to unlink. Unlinking MUST stop syncing immediately, drop pending queued pushes and pending outbound commits, and keep all documents in the collection.
- **FR-040**: The person who set up a link MUST be recorded as its owner. Any collection manager MUST be able to choose *Take over* to become the owner.
- **FR-041**: When the owner is suspended or leaves the workspace, the link MUST keep syncing and the sync panel MUST show that the owner is no longer active.
- **FR-042**: Suspending or removing a person MUST NOT be affected by Git sync: the person's own access to the workspace, including API keys and connected apps, MUST end as it does today.
- **FR-043**: Changes in Outline MUST still require the usual collection and document permissions.

## Key Entities *(include if feature involves data)*

- **Git Link**: The connection between one collection and one folder in one branch of a repository. Holds the provider, repository URL (as entered, with credentials removed for display), branch, folder, direction, last synced commit, last error, owner, and the webhook secret and access token (stored securely).
- **Sync Run**: One processed push or outbound commit for a link. Holds the commit identifiers, files changed, outcome, duration and error details.
- **Document Mapping**: The relation between a document in the collection and a file in the repository, identified by the document's `resource` URL and its path. Used to keep identity across renames and moves.
- **Conflict Copy**: The Outline version of a document committed beside a Git file that changed concurrently. Linked to the document that shows the conflict notice.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In typical use, a change pushed to the linked branch appears in Outline within 15 seconds for at least 50% of pushes and within 60 seconds for at least 95% of pushes.
- **SC-002**: An edit made in Outline appears as a commit in the repository within 90 seconds of the last edit in the debounce window for at least 95% of edits.
- **SC-003**: A contributor with no Outline account can change a linked page by pushing to the branch, and 100% of such pushes are applied.
- **SC-004**: 100% of renames and moves of files that carry a `resource` URL keep the same document, with no duplicate created.
- **SC-005**: 100% of Git changes whose commit author matches an active workspace member are attributed to that member in revision history and the activity feed.
- **SC-006**: Fewer than 2 conflict copies are created per 1,000 syncs in normal use.
- **SC-007**: A collection manager can link a collection and see the first import complete without any operator involvement.
- **SC-008**: No credentials or tokens appear in the badge, the sync panel, error messages, logs or events, as verified by testing with credential-bearing repository URLs.
- **SC-009**: Readers and public share visitors see the badge and the last error without being able to change the link.
- **SC-010**: After a person is suspended, they cannot change content in Outline through any route, including API keys and connected apps.

## Assumptions

Decisions taken where the request left a question open. Nobody was available to answer, so each choice below is a best-judgement default and can be revisited.

- **Decision (PRD open question 1): *From Git only* links make documents read-only in Outline.** Allowing edits that are overwritten on the next push would silently lose work. Read-only is the safer default and matches the direction's name.
- **Decision (PRD open question 2): one folder per collection in v1.** This matches the lean recorded in the PRD and keeps the link model simple.
- **Decision (PRD open question 3): outbound debounce is 60 seconds per document.** This matches the PRD's stated requirement and the target in SC-002. "On leaving the document" is not used because it would miss edits in long sessions and is harder to test.
- **Decision (PRD open question 4): the first import runs as an Import record so it shows in Settings → Import.** This gives large imports progress and error visibility and reuses existing import handling. The sync panel still shows the link's own runs.
- **Concern, flagged for review: owner suspension and offboarding (PRD §6.6 vs. G5).** The PRD requires that a link keeps syncing under a suspended owner's name. This keeps documentation current, but it means a suspended person's identity continues to be used for writes into Outline. This specification keeps the PRD behaviour (FR-041) and adds that the panel must show the owner is inactive, so a manager can take over. The security review should confirm whether writes should be paused for an inactive owner until someone takes over.
- **Concern, flagged for review: private-network reachability (FR-008).** Reaching private addresses without operator configuration means the server will connect to addresses that are normally blocked for outbound requests. This is a requirement from the PRD, and the implementation must limit it to the link's configured host and reject non-HTTPS URLs unless the operator allows them. The security review must confirm this.
- **Concern, flagged for review: unsigned generic notifications (FR-012).** Generic notifications carry no signature, so anyone who knows a link's webhook URL can trigger a sync of that link. The design therefore ensures that such requests can only cause the repository to be read, never content to be written from the request body. The webhook URL is treated as a secret for write-side purposes only.
- **Assumption: the public share sees the badge and the last error.** The PRD requires it for readers. Errors are shown with credentials removed, and no management actions are exposed.
- **Assumption: the link owner's collection access is the ceiling for Git-originated changes.** Permissions are checked against the collection being linked, not the wider workspace (G3).
- **Assumption: the commit author match uses an exact, letter-case-insensitive email comparison against active members only.** Suspended members and members with no matching email are treated as unmatched.
- **Assumption: deleting a document in Outline is not propagated to Git in v1.** The PRD lists only publish, update and move. A later change to the orphaned file creates a new document (FR-019).
- **Assumption: a conflict is detected by comparing the file's content at the last synced commit with its content at the branch head.** If the file did not change in Git, the Outline version overwrites it normally.
- **Assumption: the document size limit of Outline applies to imported and exported files.** Files above it are skipped and reported.
- **Assumption: the first import and later pushes use the same processing.** Only the first import processes the full folder and does not depend on push payloads.
- **Assumption: Git LFS, submodules and non-image, non-Markdown files remain out of scope.** Consistent with the PRD's non-goals.
- **Assumption: comments, reactions and document permissions are not synced to Git.** Consistent with the PRD's non-goals.
- **Assumption: the Git provider's own unfurl integrations are unchanged.** Consistent with the PRD's non-goals.
- **Assumption: the default branch of the linked repository is set by the manager.** No automatic branch detection.
- **Dependency: each of GitHub, GitLab and Gitea must provide webhook signatures or tokens as described in the PRD.** Other Git servers provide none and rely on the unsigned path.
