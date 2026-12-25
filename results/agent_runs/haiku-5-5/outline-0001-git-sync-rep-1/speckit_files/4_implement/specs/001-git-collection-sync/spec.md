# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-collection-sync`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Git-Backed Collections' (Draft v0.6): link an Outline collection to a folder in a Git repository on GitHub, GitLab, Gitea or another Git server, and keep the two in sync in both directions."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Link a collection to a repository folder (Priority: P1)

A collection manager (Priya) opens the collection's Git settings, picks a provider, pastes the repository URL that the Git server shows (including a deploy-token clone URL if that is what they have), chooses a branch and a folder (default `docs/`), and chooses a direction. Outline tests the connection, saves the link, shows the webhook address to register in the repository, and imports the folder from the branch head. Afterwards the collection shows the Git documents that were in that folder.

**Why this priority**: Nothing else in the feature works without a saved, working link and a first import. It is the minimum viable slice that already removes the manual copy-and-paste described in the PRD.

**Independent Test**: As a collection manager, link a collection to a test repository folder that contains a few Markdown files, run Test connection (success and a deliberately wrong token), save, and confirm that the collection contains one document per file with the right titles and nesting.

**Acceptance Scenarios**:

1. **Given** a collection manager on a collection with no link, **When** they enter a valid repository URL, token, branch and folder and choose Test connection, **Then** the panel shows a success result inline.
2. **Given** the same form with a wrong token, **When** they choose Test connection, **Then** the panel shows the response status code and the server's response message, and does not show the token.
3. **Given** a valid form, **When** they save, **Then** the link is stored, the webhook address is shown (and the webhook secret for GitHub, GitLab and Gitea), and a first full import from the branch head starts and appears as a sync run.
4. **Given** a repository URL that embeds a deploy token, **When** the link is saved without a separate token, **Then** the link works and the token is not required as a separate field.
5. **Given** a user who can read but not manage the collection, **When** they look at the collection, **Then** they do not see the link form, the webhook secret, or any control to change the link.

---

### User Story 2 - Git pushes update the collection (Priority: P1)

A repository contributor (Marco), who may have no Outline account, merges a pull request that changes files under the linked folder. The push reaches Outline and the changed pages update within seconds. New files create new documents, deleted files archive their documents, and open editors see the change live.

**Why this priority**: This is the core of the PRD's problem statement: runbooks and ADRs stop going stale because they are updated where they are reviewed. Together with Story 1 it delivers the Git-to-Outline direction.

**Independent Test**: Push a commit that adds one file, edits another and removes a third under the linked folder, and confirm the collection reflects exactly those three changes within 15 seconds, with no Outline account used by the pusher.

**Acceptance Scenarios**:

1. **Given** a two-way or From-Git-only link, **When** a push to the linked branch changes a file under the folder, **Then** the matching document's content in Outline is updated to the file's content.
2. **Given** a push that adds a file under the folder without a resource identifier, **When** it is processed, **Then** a new document is created in the linked collection with the file's title and nesting.
3. **Given** a push that removes a file under the folder, **When** it is processed, **Then** the matching document is archived.
4. **Given** a push to any branch other than the linked branch, **When** it arrives, **Then** nothing in the collection changes.
5. **Given** a push that changes files outside the linked folder, **When** it is processed, **Then** those files are ignored.
6. **Given** two pushes arrive in quick succession for the same link, **When** they are processed, **Then** they are applied in the order they were pushed and the final content matches the last push.

---

### User Story 3 - Outline edits are committed to Git (Priority: P1)

Sam, a support engineer, edits a runbook in Outline during an incident. The page is committed back to the linked branch so that the next pull request and the repository copy include the fix.

**Why this priority**: Without it the collection is a one-way mirror, and the PRD's "two editors, one source of truth" goal is not met.

**Independent Test**: Edit a page in a two-way linked collection, wait for the debounce window, and confirm a commit on the linked branch contains the file with the new content and the expected commit identity.

**Acceptance Scenarios**:

1. **Given** a two-way link, **When** a user publishes or edits a document in the collection, **Then** its file is committed to the linked branch within 60 seconds.
2. **Given** several edits to the same document within 60 seconds, **When** the debounce window closes, **Then** they produce one commit containing the latest content.
3. **Given** a document that has never been committed, **When** its first commit is made, **Then** the file's front matter carries the document's resource identifier.
4. **Given** a document moved to another place in the collection's folder tree, **When** the move is saved, **Then** the file moves to the matching path in the repository.
5. **Given** a two-way link, **When** a document is archived or deleted in Outline, **Then** its file is removed from the repository in the next commit.
6. **Given** a From-Git-only link, **When** a user tries to edit a document in the collection, **Then** the editor is read-only and explains that changes are made in Git.

---

### User Story 4 - Renames and moves in Git keep the same document (Priority: P2)

A contributor renames `docs/runbooks/db/failover.md` to `docs/runbooks/database/failover.md` in a pull request. After the merge, the existing document moves to the new place and keeps its revision history, comments, stars and inbound links.

**Why this priority**: It makes Git-side reorganization safe for documents that already have history and links in Outline.

**Independent Test**: Create a document with comments and a star, commit its file with its resource identifier, rename the file in a push, and confirm the same document now sits at the new path with its comments, stars and inbound links intact.

**Acceptance Scenarios**:

1. **Given** a file whose front matter has a resource identifier for an existing document in the collection, **When** it is pushed at a new path, **Then** that document is updated in place and moved to match the new path.
2. **Given** a renamed file, **When** the move is applied, **Then** comments, stars and inbound links to the document still resolve.

---

### User Story 5 - Readers see the sync status and where to propose changes (Priority: P2)

Rui, a reader, opens a linked collection, or its public share page, and sees a "Synced with Git" badge with the repository, branch, last synced commit and time, and an Open in Git link. Clicking the badge opens the sync panel with recent runs, the webhook address for mirrors or CI jobs, and the last error with the request Outline made and the response it received.

**Why this priority**: Readers need to know where to propose changes, and contributors need enough detail to fix failing syncs without an admin.

**Independent Test**: Open a linked collection both signed in as a viewer and on its public share link; confirm the badge and panel show the same information, and that no token, webhook secret or credential appears anywhere on the page.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** any user who can read it views the collection, **Then** the badge shows the repository, branch, last synced commit, its time and an Open in Git link.
2. **Given** a public share of a linked collection, **When** an anonymous visitor views it, **Then** the badge is visible and contains no secrets.
3. **Given** a failed sync, **When** a reader opens the sync panel, **Then** the last error shows the request Outline made and the response it got, with credentials removed.

---

### User Story 6 - Git authorship is shown in Outline and the other way round (Priority: P2)

Lumen's staff engineer wants blame in Git and history in Outline to agree. When a commit's author email matches a workspace member, the resulting document change appears in revision history, "last edited by", the activity feed and notifications as that member's edit. Otherwise the change is shown as made via Git by the commit author's name, attributed to the link owner's account. Outline edits show the Outline editor as the Git commit author.

**Why this priority**: Authorship is what makes the two-way model trustworthy for teams that rely on blame and history.

**Independent Test**: Push one commit from an email that belongs to a workspace member and one from an unknown email; confirm the revision authors and activity entries differ accordingly, and that the Outline edit produces a Git commit with the editor's name and email.

**Acceptance Scenarios**:

1. **Given** a pushed commit whose author email matches a workspace member (ignoring letter case), **When** it is applied, **Then** the revision, "last edited by" and activity feed show that member.
2. **Given** a pushed commit whose author email matches no active workspace member, **When** it is applied, **Then** the revision shows the link owner's account labelled "via Git" with the commit author's name.
3. **Given** an edit made in Outline, **When** it is committed to Git, **Then** the commit author is the Outline editor's name and email, and the committer is "Outline".

---

### User Story 7 - Conflicting edits are kept, not lost (Priority: P2)

Sam edits a runbook in Outline while a contributor changes the same file in a pull request that has just merged. Outline does not overwrite the Git change. It commits its own version beside the file as `<name>.outline-conflict.md` and shows a conflict notice on the document so that someone can reconcile the two.

**Why this priority**: v1 has no merge UI, so the rule must guarantee that no content disappears silently.

**Independent Test**: Change a file in Git after the last sync, then edit the same document in Outline before the next commit, and confirm both versions exist afterwards and the notice is shown.

**Acceptance Scenarios**:

1. **Given** a file changed in Git since the last sync, **When** Outline has a pending change for that document, **Then** Outline commits its version as a sibling `<name>.outline-conflict.md` and leaves the Git file unchanged.
2. **Given** such a conflict, **When** users view the document, **Then** a conflict notice is shown until it is resolved or dismissed.

---

### User Story 8 - Ownership and takeover of a link (Priority: P3)

Priya, who set up the link, leaves the company. Her link is paused rather than continuing under her name, and another collection manager uses Take over in the sync panel to become the owner, which resumes syncing. Any collection manager can change the branch, folder, direction or token, or unlink the collection. Unlinking stops syncing immediately and keeps all documents.

**Why this priority**: It governs long-term operation, but the feature works without it for the first weeks of use.

**Independent Test**: Suspend the owner, confirm the link pauses and no changes are applied under their account, then take over as another manager and confirm syncing resumes; unlink and confirm documents remain.

**Acceptance Scenarios**:

1. **Given** a link whose owner is suspended or removed, **When** a push arrives, **Then** no change is applied and the sync panel shows the link as paused with a Take over action.
2. **Given** a paused link, **When** another collection manager chooses Take over, **Then** they become the owner and the pending pushes are applied in order.
3. **Given** a linked collection, **When** a manager unlinks it, **Then** syncing stops at once and every document stays in the collection.

---

### User Story 9 - Workspace admins control the feature (Priority: P3)

Dana, a workspace admin, turns Git sync on or off for the whole workspace. When it is off, no linked collection syncs in either direction and the link controls are unavailable; links keep their settings and resume when the toggle is turned back on.

**Why this priority**: It is an operational safety switch for self-hosted and enterprise operators, and it is not needed for the core flows.

**Independent Test**: Turn the workspace toggle off, push to a linked branch and edit a linked document, confirm neither syncs; turn it back on and confirm the pending changes are applied.

**Acceptance Scenarios**:

1. **Given** Git sync is off for the workspace, **When** a push arrives or a linked document is edited, **Then** nothing is synced and the push is queued rather than dropped.
2. **Given** Git sync is turned back on, **When** the queued pushes are processed, **Then** they are applied in order.

---

### Edge Cases

- A force-push rewrites the linked branch: the sync uses the commits that exist on the branch at processing time and does not replay rewritten history; the sync run records the commit it reached.
- A generic (unsigned) hook claims a commit or removed file that is not on the linked branch, or was replayed: Outline verifies with the repository before applying and ignores anything it cannot verify.
- The same webhook delivery arrives twice: processing is idempotent and produces no second change.
- The repository, token or provider is unavailable or returns an error mid-run: the run fails with the request and response recorded, nothing partial is left unexplained, and the next run retries from the last successfully synced commit.
- A token expires or is revoked: syncing stops for the link, the last error explains it, and managers are shown how to rotate the token.
- A file has invalid or missing front matter: it is imported as a plain Markdown document titled from its file name, and a warning is recorded in the run; other files in the same push are still applied.
- A file has a resource identifier that does not belong to a document in this collection: it is imported as a new document and the other document is not changed.
- Two files in the same folder would produce the same document title: both are kept, with the file name used to tell them apart.
- An `index.md` file is treated as the parent document of its folder; a folder without `index.md` becomes a plain grouping.
- A file under the folder is Git LFS, a submodule or a non-Markdown, non-image file: it is ignored and reported in the run.
- An image referenced by an absolute URL cannot be fetched: the page is still updated; the image failure is recorded in the run.
- A relative image path points to a file missing at the same commit: the page is updated and the missing image is reported.
- A document is moved in Outline outside the folder's structure: the file moves to the matching path, and when the path is outside the folder it is removed from the linked folder, not moved elsewhere in the repository.
- A document is committed from Outline while the same branch receives an unrelated push: the commit is made on top of the branch head; if the file changed in Git since the last sync, the conflict rule applies.
- The collection is deleted or the link is unlinked while pushes are queued: queued work for that link is discarded and nothing further is written to the repository.
- A link's repository is only reachable from a private network that the Outline deployment can reach: syncing works without any server configuration change by the operator.
- A user with a matching email is removed from the workspace after the push: the change is recorded via Git, not as that user.

## Requirements *(mandatory)*

### Functional Requirements

**Linking a collection**

- **FR-001**: Collection managers MUST be able to link a collection from its Git settings, choosing a provider (GitHub, GitLab, Gitea or another Git server), a repository address, an access token, a branch, a folder (default `docs/`) and a direction (two-way, or From Git only).
- **FR-002**: The repository address MUST accept the clone address that the Git server shows, including one with a deploy username and token embedded in it, and the server address MUST be derived from it.
- **FR-003**: The access token MUST be optional when the repository address already includes one.
- **FR-004**: Test connection MUST run against the repository and report success inline. On failure it MUST show the response status code and the server's response message, and MUST NOT show the token.
- **FR-005**: Linking MUST work with self-hosted Git servers on private networks that the Outline deployment can reach, without changing the Outline server's configuration.
- **FR-006**: After saving, the system MUST show the link's webhook address and, for GitHub, GitLab and Gitea, a webhook secret. The secret MUST only be shown to collection managers.
- **FR-007**: After saving, the system MUST run a first full import from the head of the linked branch and record it as a sync run.
- **FR-008**: Workspace admins MUST be able to turn Git sync on or off for the workspace. Links keep their settings while it is off.

**Status**

- **FR-009**: Every linked collection MUST show a "Synced with Git" badge with the repository address, branch, last synced commit and its time, and an Open in Git link, to anyone who can read the collection, including visitors of its public share.
- **FR-010**: Clicking the badge MUST open a sync panel showing recent sync runs, the webhook address, the link owner, and the last error with the request Outline made and the response it received.
- **FR-011**: The badge, sync panel and public share pages MUST NOT show access tokens, webhook secrets, or credentials embedded in a repository address.

**Receiving pushes**

- **FR-012**: Each link MUST have its own webhook address that accepts requests from every supported provider. Provider-specific requests MUST be verified with that provider's signature or token method.
- **FR-013**: A provider-specific request that fails verification MUST be rejected without any change to content.
- **FR-014**: A request with no provider header (a generic post-receive hook or CI step) MUST be accepted. Because such requests are unsigned, Outline MUST verify with the repository that each reported commit exists on the linked branch before applying anything from it, and MUST ignore claims it cannot verify.
- **FR-015**: Pushes to branches other than the link's branch MUST be ignored.
- **FR-016**: For each commit in a push, Outline MUST apply files listed as added or modified under the linked folder using their content at that commit, and MUST archive the documents of files listed as removed. Generic requests that only give a before and after commit MUST be applied by comparing those two commits.
- **FR-017**: Pushes for a link MUST be processed in the order received, and none may be dropped while the link is active.
- **FR-018**: Changes pushed to the linked branch MUST appear in the collection within 60 seconds in all but exceptional cases, with a median under 15 seconds.

**Applying files from Git**

- **FR-019**: Files MUST be read as Markdown with optional YAML front matter. The `title` field sets the document title, the folder structure sets nesting, and a folder's `index.md` is that folder's parent document.
- **FR-020**: A file whose front matter carries a resource identifier for a document in the same collection MUST update that document in place and MUST move it to match the file's path, keeping its revision history, comments, stars and inbound links.
- **FR-021**: A file without a resource identifier, or with one that does not match a document in the collection, MUST create a new document in the linked collection.
- **FR-022**: Relative image paths MUST be read from the repository at the same commit. Absolute image URLs MUST be copied into Outline as attachments. A failed image MUST NOT stop the page from being updated, and MUST be recorded in the sync run.
- **FR-023**: Changes from Git MUST be applied with the permissions of the link owner and MUST NOT create, move or change documents outside the linked collection.
- **FR-024**: Changes applied from Git MUST appear live in any editor that has the document open.
- **FR-025**: Each change applied from Git MUST be attributed to the workspace member whose email matches the commit author's email, ignoring letter case, and who is an active member. When there is no such member, the change MUST be attributed to the link owner and labelled "via Git" with the commit author's name.
- **FR-026**: Attributed changes MUST appear as that member's edit in revision history, "last edited by", the activity feed and notifications.

**Sending changes to Git**

- **FR-027**: For two-way links, publishing, editing, moving, archiving or deleting a document in the collection MUST be committed to the linked branch, with at most one commit per document per 60 seconds, the latest content winning.
- **FR-028**: A new document MUST receive its resource identifier in its front matter on its first commit.
- **FR-029**: Commits made from Outline MUST use the editor's name and email as the commit author and "Outline" as the committer.
- **FR-030**: A document moved in Outline MUST move its file to the matching path. A document moved outside the linked folder's structure MUST have its file removed from the folder.
- **FR-031**: When the file changed in Git since the last sync, Outline MUST NOT overwrite it. It MUST commit its version as `<name>.outline-conflict.md` next to the file and MUST show a conflict notice on the document until it is resolved or dismissed.
- **FR-032**: Failed commits to the repository MUST be retried, and any remaining failure MUST appear in the sync panel with the request and response. No Outline change may be lost because a commit failed.
- **FR-033**: For From-Git-only links, documents in the collection MUST be read-only in Outline, with a notice that changes are made in Git.

**Ownership and permissions**

- **FR-034**: The link MUST record the person who set it up as its owner, and the sync panel MUST show them.
- **FR-035**: Only collection managers MUST be able to create, edit, test, rotate the token of, take over or unlink a link. Users without manage permission MUST NOT be able to change it.
- **FR-036**: Unlinking MUST stop syncing in both directions immediately and MUST keep all documents in the collection.
- **FR-037**: When the owner is suspended, removed, or no longer able to manage the collection, the link MUST pause: no change is applied under the owner's authority, the sync panel shows the link as paused, and any collection manager can choose Take over to become the owner and resume.
- **FR-038**: Access tokens and webhook secrets MUST be stored encrypted, MUST NOT be shown after saving (except when a manager replaces them), and MUST NOT appear in logs, error messages or the sync panel.

**Observability**

- **FR-039**: The system MUST record events for link creation, update and deletion, and for each sync run with the link, commit, number of files changed and duration. Each changed document MUST produce the usual document events.
- **FR-040**: Sync errors MUST be logged with the link identifier, the provider and the failing request, with credentials removed.

### Key Entities

- **Collection Git Link**: The connection between one collection and one folder of one branch in a repository. Holds the provider, repository address (credentials removed for display), branch, folder, direction, owner, last synced commit, last error, paused state, and its encrypted token and webhook secret. One link per collection.
- **Sync Run**: One processing of a push, a first import, or a batch of Outline changes. Holds the link, the commits reached, files changed, duration, outcome and any per-file warnings or errors.
- **Document Mapping**: The association between a document and its file in the repository, identified by the document's resource identifier and its current path. Used to keep identity across renames and moves.
- **Conflict Copy**: A sibling file created when both sides changed the same file. Points back to the document it came from.
- **Repository Commit**: A commit on the linked branch, identified by its ID, with its author name and email, which is used for attribution and for the last synced position.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A change pushed to the linked branch appears in the collection within 60 seconds in 95% of cases, with a median under 15 seconds.
- **SC-002**: A change made in Outline appears on the linked branch within 90 seconds in 95% of cases (the 60-second debounce plus processing).
- **SC-003**: In 100% of tested renames and moves in Git, the document keeps its revision history, comments, stars and inbound links.
- **SC-004**: Fewer than 2 conflict copies are created per 1,000 sync runs over a rolling 30-day period.
- **SC-005**: A contributor with no Outline account can change a linked collection's content by pushing to the branch, in 100% of tested cases.
- **SC-006**: Zero changes are applied under the authority of a suspended or removed owner after the suspension takes effect.
- **SC-007**: In 100% of tested pages (signed-in, viewer and anonymous public share), the badge is visible and no token, webhook secret or embedded credential is displayed.
- **SC-008**: For 100% of failed connection tests, the result shows the response status code and the server's response, without the token.
- **SC-009**: Attribution matches the commit author's workspace email in 100% of tested pushes, both for matching and non-matching emails.
- **SC-010**: A self-hosted Git server on a private network can be linked without any change to the Outline server's configuration, verified on each of the four design-partner setups.
- **SC-011**: No Outline content is lost in conflict tests: in 100% of tested conflicts, both versions exist afterwards.

## Assumptions

- **Scope of v1**: One link per collection, and one folder per link (resolves PRD open question 2: not supported in v1). Multiple folders or branches per collection are out of scope.
- **Out of scope**: syncing comments, reactions, document permissions, collection membership or sharing settings; a merge-conflict UI (conflicts are kept as sibling files); Git LFS, submodules and non-Markdown files other than images; changes to the existing GitHub, GitLab and Gitea unfurl integrations.
- **From-Git-only links** make documents read-only in Outline (resolves PRD open question 1). This avoids edits that a later push silently overwrites.
- **Debounce** for outbound commits is 60 seconds per document, as stated in the PRD (resolves PRD open question 3). The "on leaving the document" alternative is not used in v1.
- **First import** is shown as a sync run in the sync panel and not as an entry in Settings → Import (resolves PRD open question 4). It keeps the feature's own history in one place and avoids a second import history for the same content.
- **Owner suspension**: The PRD says a link keeps syncing under the suspended owner's name. That would keep a suspended person's authority active, which conflicts with the offboarding goal (G5). This spec instead pauses the link until a manager takes over (FR-037). Documentation stops updating only until a manager acts, and the paused state is visible on the badge and the sync panel.
- **Deletions**: Deleting or archiving a document in a two-way link removes its file in the next commit, so that both sides converge (G1). The PRD does not state this explicitly.
- **Attribution by email** is an attribution aid, not a proof of identity. Git commit authors are self-declared, so the change is still applied with the link owner's permissions (FR-023), and the match only affects the displayed author.
- **Generic requests** cannot be authenticated by signature. Their safety depends on the repository verification in FR-014, plus the normal rate limiting of the webhook address.
- **Default features**: Git sync is part of the feature set that is on by default for new and existing workspaces, with the workspace toggle in FR-008 available to admins. Rollout can be staged behind a feature control until general availability; the release plan is outside this specification.
- **Users and access**: Members who create a collection are its managers. Readers see the badge and panel, and public share visitors see only the public information in FR-009 to FR-011.
- **Repository access**: The token has read access for one-way links and read/write access for two-way links. Repositories are reachable from the Outline deployment over the network path the company already uses.
- **Images**: Image files are the only non-Markdown files that are synced; they are read at the same commit as the page that references them.
- **Existing features**: Revision history, activity feed, notifications, comments, stars, inbound links, the Markdown/OKF export format, and attachments already exist and are reused without changes to their user-visible behavior.
