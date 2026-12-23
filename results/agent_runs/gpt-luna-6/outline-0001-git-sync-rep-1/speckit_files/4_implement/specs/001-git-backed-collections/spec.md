# Feature Specification: Git-Backed Collections

**Feature Branch**: Not created by this step

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create a feature specification for Git-Backed Collections based on the supplied PRD."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection to a repository (Priority: P1)

A collection manager connects a collection to a folder on a Git repository, verifies the connection, chooses a branch and sync direction, and sees the repository's existing Markdown documents appear in the collection. A workspace admin can disable Git sync for the workspace.

**Why this priority**: Linking and the first import establish the shared collection that both Git contributors and Outline users need.

**Independent Test**: Connect a collection to a repository with existing Markdown documents, complete the first import, and verify the documents and their folder structure are visible to collection readers.

**Acceptance Scenarios**:

1. **Given** Git sync is enabled and a user manages a collection, **When** they provide a supported repository, branch, folder, direction, and valid credentials and test the connection, **Then** they receive a successful result and can save the link.
2. **Given** a self-hosted repository is reachable from the Outline service on a private network, **When** a collection manager connects it, **Then** the connection works without additional Outline operator configuration.
3. **Given** the saved link points to a repository containing Markdown documents, **When** its first import completes, **Then** the documents appear in the linked collection with titles, nesting, and parent documents corresponding to the repository's file and folder structure.
4. **Given** the connection test fails, **When** the result is shown, **Then** it identifies the failure status and provides useful response details without exposing credentials.
5. **Given** a user does not manage the collection, **When** they try to create or change its Git link, **Then** the action is denied.
6. **Given** a workspace admin disables Git sync, **When** anyone attempts to create a new link, **Then** linking is unavailable; existing links can still be inspected and disconnected.

---

### User Story 2 - Receive repository changes in Outline (Priority: P1)

A repository contributor pushes Markdown changes to the linked branch. Outline imports additions, edits, moves, and removals into the collection, preserving document identity and crediting the contributor when possible, even if that contributor has no Outline account.

**Why this priority**: Inbound sync brings Git-based documentation into Outline without requiring repository contributors to join the workspace.

**Independent Test**: Push a set of file additions, edits, a move, and a removal to the linked branch, then verify the collection reflects those changes and its document history attributes them as specified.

**Acceptance Scenarios**:

1. **Given** a valid notification for the linked branch, **When** the push is processed, **Then** changed Markdown files under the linked folder are applied and removed files are archived.
2. **Given** a push targets a different branch, **When** its notification is received, **Then** the collection is unchanged.
3. **Given** a document file contains its Outline resource reference, **When** its path or folder changes in Git, **Then** the existing document is moved or renamed while retaining its history, comments, stars, and inbound links.
4. **Given** a new Markdown file has no resource reference, **When** it is imported, **Then** a new document is created in the linked collection.
5. **Given** a commit author's email matches a workspace member, **When** their change is imported, **Then** the member is credited for the edit and related activity. **Given** there is no matching member, **Then** the link owner is credited and the commit author's name is identified as the Git author.
6. **Given** an imported document references a repository-relative image, **When** the document is applied, **Then** the image is available from the repository version being imported. **Given** it references an absolute external image, **Then** the image is copied into Outline.
7. **Given** multiple notifications arrive for one link, **When** they are processed, **Then** changes are applied in order and each successful run reports its resulting commit and completion time.

---

### User Story 3 - Send Outline changes to Git (Priority: P1)

An Outline editor changes or moves a document in a two-way linked collection. Outline publishes the change to the linked branch with the editor's identity, while preserving remote changes if the repository has changed since the last sync.

**Why this priority**: Outbound sync completes the two-way workflow and lets incident responders and other Outline users contribute to the same source of truth.

**Independent Test**: Edit, create, and move documents in a two-way linked collection, then verify corresponding repository files and commit attribution; separately introduce a concurrent Git edit and verify both versions are preserved.

**Acceptance Scenarios**:

1. **Given** a document changes in a two-way linked collection, **When** the outbound change is published, **Then** its Markdown file is committed to the linked branch with the Outline editor as author and Outline identified as committer.
2. **Given** a new document is published, **When** its first repository file is created, **Then** it includes a stable resource reference for future matching.
3. **Given** a document is moved in Outline, **When** the change is published, **Then** its repository file moves to match its new location.
4. **Given** repeated changes affect the same document within the debounce window, **When** they are published, **Then** they are combined into one commit per document within 60 seconds of the last change.
5. **Given** Git has changed the corresponding file since the last sync, **When** an Outline edit is published, **Then** the Git version is not overwritten, an Outline conflict copy is committed alongside it, and the document displays a conflict notice.
6. **Given** a collection is linked as From Git only, **When** an Outline user attempts to edit its documents, **Then** those documents are read-only in Outline.

---

### User Story 4 - See sync status and manage a link (Priority: P2)

Collection readers can tell that content is synchronized with Git and see where it comes from. Collection managers can inspect recent activity and errors, update link settings or credentials, take over an inactive owner's link, or stop syncing without removing the collection's documents.

**Why this priority**: Visible status and manager controls make sync understandable and maintainable after setup.

**Independent Test**: As a reader, inspect the collection badge and sync details; as a manager, update and take over a link, then unlink it and verify documents remain available.

**Acceptance Scenarios**:

1. **Given** a collection has a Git link, **When** a user who can read the collection views it, including through a public share, **Then** they see the repository, branch, last synced commit and time, and an Open in Git link.
2. **Given** a reader opens the sync panel, **When** sync details are available, **Then** they can see recent runs, the webhook URL, and the last error with useful request and response details that do not disclose credentials.
3. **Given** the link owner is suspended or has left the workspace, **When** a manager takes over, **Then** syncing continues under the new owner.
4. **Given** any collection manager changes the branch, folder, direction, or token, **When** they save the change, **Then** the link uses the updated settings.
5. **Given** a collection manager unlinks the repository, **When** unlinking completes, **Then** further syncing stops and existing collection documents remain.

---

### Edge Cases

- A notification is missing the provider event header or targets a different branch; generic notifications are accepted only for links configured for Other Git server, and other-branch changes are ignored.
- A provider signature or configured credential is invalid; the run fails with actionable diagnostics and no repository changes are applied.
- A repository file is malformed, unsupported, or references a missing relative image; the failure is reported without silently overwriting an existing document. Non-Markdown files other than images are ignored.
- A file is renamed without a resource reference; it is treated as a new file, and the old path is handled as removed if the push reports it as such.
- Two files claim the same resource reference; the ambiguous update is not applied and is reported as an error.
- A push removes a document that has Outline-only edits not yet committed; the removal is reported as a conflict and does not silently discard those edits.
- A repository URL or diagnostic response contains credentials; credentials are never shown to collection readers or included in visible error details.
- A link owner is suspended or leaves the workspace; the link remains active until a collection manager takes it over or unlinks it.
- A Git operation fails temporarily or the provider is unavailable; the run remains visibly failed and can be retried without applying changes out of order.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins MUST be able to turn Git sync on or off for a workspace. Git sync MUST be on by default for new and existing workspaces.
- **FR-002**: A user with collection management permission MUST be able to link one Git repository folder to a collection, test its connection, update its settings, take over its ownership, and unlink it.
- **FR-003**: A link MUST support GitHub, GitLab, Gitea, and Other Git server, with a repository HTTPS URL, branch, one folder, and a choice between Two-way and From Git only. The default folder MUST be `docs/` and the default direction MUST be Two-way. Reachable self-hosted repositories on private networks MUST work without additional Outline operator configuration.
- **FR-004**: Connection testing MUST report success or a failure status and useful server response details. Displayed diagnostics MUST omit credentials and other secrets.
- **FR-005**: A link MUST accept an access token separately or as part of the repository URL. Stored or displayed link information MUST protect that token and any webhook secret from disclosure.
- **FR-006**: Saving a link MUST start a full import from the selected branch's current head.
- **FR-007**: Imported Markdown MUST use the supported Open Knowledge Format: front matter title supplies the document title, folders supply nesting, and a folder's `index.md` supplies its parent document.
- **FR-008**: A file with a valid Outline resource reference MUST update and relocate the associated document while preserving its identity and related history and links. A file without a resource reference MUST create a document in the linked collection.
- **FR-009**: Repository push notifications MUST be validated according to the selected provider. Other Git server links MUST accept generic post-receive notifications without a provider event header. Notifications for branches other than the linked branch MUST be ignored.
- **FR-010**: Inbound processing MUST apply added and modified Markdown files from the notified commit and archive removed documents. Generic notifications containing before and after commits MUST use the changes between those commits.
- **FR-011**: Inbound changes MUST be applied using the link owner's authority. A commit author matching a workspace member MUST receive authorship and activity credit; otherwise the link owner MUST be credited with the commit author's name labeled as the Git author.
- **FR-012**: Imported documents MUST resolve repository-relative images from the same repository commit. Absolute external image references MUST be copied into Outline as attachments. Non-Markdown files other than images MUST NOT be synchronized.
- **FR-013**: Applying an inbound change MUST update open Outline views and create the expected document revision, activity, and notifications.
- **FR-014**: For Two-way links, published, edited, or moved documents MUST be committed to the linked branch in Open Knowledge Format. The commit author MUST be the Outline editor and the committer MUST be identified as Outline.
- **FR-015**: New documents sent to Git MUST receive a stable resource reference. Repository file locations MUST follow document moves in Outline.
- **FR-016**: Outbound updates to the same document MUST be debounced and combined into no more than one commit per document within a 60-second window after its latest change.
- **FR-017**: If a repository file changed since its last sync, an outbound Outline edit MUST preserve both versions by committing an adjacent `<name>.outline-conflict.md` copy and displaying a conflict notice on the Outline document.
- **FR-018**: Documents in From Git only links MUST be read-only in Outline.
- **FR-019**: A linked collection MUST show readers its Git repository URL, branch, last synced commit and time, and an Open in Git link. This status MUST also appear on public collection shares.
- **FR-020**: The sync panel MUST show recent runs, the link's unique webhook URL, and the latest error with enough request and response detail to diagnose it without disclosing secrets.
- **FR-021**: A link MUST remain active if its owner is suspended or leaves the workspace. Any collection manager MUST be able to take over ownership or unlink it.
- **FR-022**: Unlinking MUST stop subsequent synchronization immediately while leaving documents in the collection.
- **FR-023**: Changes within each link MUST be processed in order. Failed runs MUST be reported with enough context to identify the repository, provider, attempted operation, and response while keeping credentials private.
- **FR-024**: The feature MUST NOT synchronize comments, reactions, or document permissions; support Git LFS, submodules, or non-Markdown files other than images; or replace existing provider unfurl behavior.

### Key Entities *(include if feature involves data)*

- **Git link**: The relationship between one collection and a repository folder, including provider, repository location, branch, sync direction, link owner, credential references, and current sync status.
- **Sync run**: A record of an inbound or outbound synchronization attempt, including its commit, changed files, time, outcome, and safe-to-display error details.
- **Linked document**: A collection document associated with a repository file and its stable resource reference, including its current path and revision history.
- **Repository commit**: A set of changes on a branch, including changed files and author identity used for import attribution and sync status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For successful routine changes on a linked branch, 95% are visible on the other side within 60 seconds of the change being accepted.
- **SC-002**: Median time from a repository push to the corresponding change appearing in Outline is under 15 seconds.
- **SC-003**: At least 95% of collection managers can complete a repository connection and initial import without administrator or support assistance.
- **SC-004**: Fewer than 2 conflict copies are created per 1,000 successful sync runs.
- **SC-005**: 100% of successful imports attribute changes to the matching workspace member when the commit author email matches; otherwise the displayed record identifies the Git author and link owner.
- **SC-006**: Collection readers can identify the linked repository, branch, and latest sync status from the collection or its public share without asking an administrator.
- **SC-007**: Unlinking stops subsequent synchronization while retaining all documents already in the collection.

## Assumptions

- A collection can be linked to one repository folder at a time; multiple folders per collection are outside the first release.
- From Git only collections are read-only in Outline. This prevents edits from being silently overwritten by the next Git push.
- Outbound changes are debounced for 60 seconds after the latest change to each document.
- The first import is visible through the Git sync status and run history; it does not create a separate entry in the general import history.
- Email matching for author attribution is an exact, case-insensitive match to a workspace member's email.
- Existing collection and document permissions continue to determine who can read or edit in Outline. Git access controls who can push repository changes.
- A link owner's identity is used for ownership and unmatched Git author attribution. A suspended or departed owner's access is not restored; the active link operates through its saved repository connection until a collection manager takes it over or unlinks it.
- Git sync is enabled by default for existing and new workspaces, as well as being controllable by workspace admins.
- Only Markdown documents and referenced images are in scope. Comments, reactions, permissions, Git LFS, submodules, and other file types remain outside the feature.
- Repository URLs, webhook payloads, response bodies, and commit metadata may contain untrusted or sensitive content; visible diagnostics and public status must not expose credentials.
