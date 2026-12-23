# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: “Link an Outline collection to a folder in a Git repository and keep its Markdown documents synchronized in both directions.”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection to Git (Priority: P1)

A collection manager links a collection to a repository folder so the team can read and manage those documents in Outline while repository contributors keep working in Git. The manager selects a supported Git host, supplies the repository address and access details, chooses a branch, folder and sync direction, tests the connection, and starts the initial import.

**Why this priority**: Linking and importing establishes the shared collection and delivers value to readers before any later edits occur.

**Independent Test**: A manager can link a collection to a repository, confirm access, and see the repository’s Markdown documents appear in the collection with their folder structure.

**Acceptance Scenarios**:

1. **Given** a manager with permission to manage a collection and a reachable repository, **When** they test and save a link, **Then** they see a successful connection result, the webhook details needed to notify Outline of pushes, and the initial import begins.
2. **Given** a repository URL or access token that cannot be used, **When** the manager tests the connection, **Then** the result identifies the failed request and the response from the Git service, and no link is saved as successfully connected.
3. **Given** a repository with Markdown files nested under the selected folder, **When** its initial import completes, **Then** the documents appear in the selected collection with folder nesting and `index.md` represented as the parent document for its folder.
4. **Given** a repository URL that already includes access credentials, **When** the manager tests and saves the connection, **Then** Outline can use those credentials without requiring them to be entered a second time.
5. **Given** a private Git server reachable from the Outline service, **When** a manager supplies its repository URL and valid access details, **Then** the connection can be tested and linked without a server administrator changing network configuration.

---

### User Story 2 - Keep Outline documents current from Git (Priority: P1)

A repository contributor pushes changes to the linked branch. Outline imports the changed Markdown and images into the collection, including pushes made by people who do not have Outline accounts. The collection manager can choose two-way sync or a read-only-in-Outline, Git-only direction.

**Why this priority**: Pulling Git changes into Outline serves the primary audience of readers and lets contributors participate without joining the workspace.

**Independent Test**: Push an added, changed, moved, and removed document to the selected branch and confirm Outline reflects each change while preserving the identity of documents that carry their Outline resource reference.

**Acceptance Scenarios**:

1. **Given** a linked collection and a push to its selected branch, **When** the push is processed, **Then** added and changed files are reflected in Outline and removed files are archived.
2. **Given** a push to a different branch, **When** Outline receives its notification, **Then** the linked collection is unchanged.
3. **Given** a document file with a recognized Outline resource reference is renamed or moved in Git, **When** the change is imported, **Then** the existing Outline document moves to match the file location and retains its history, comments, stars, and inbound links.
4. **Given** a Markdown file without an Outline resource reference, **When** it is imported, **Then** a new document is created in the linked collection.
5. **Given** a commit author whose email matches a workspace member, **When** their change is imported, **Then** that member is credited for the document revision and related activity.
6. **Given** a commit author whose email does not match a workspace member, **When** their change is imported, **Then** the link owner is recorded as the Outline editor and the Git author’s name is shown as the source of the change.
7. **Given** a document references an image by a relative path, **When** the document is imported, **Then** the image is taken from the same repository revision. **Given** it references an image by an absolute URL, **Then** the image is copied into Outline so the document does not depend on the external host.
8. **Given** a Git-only link, **When** a user views a linked document in Outline, **Then** they can read it but cannot change its content in Outline.
9. **Given** a generic repository notification that contains only commit identifiers, **When** Outline processes it, **Then** document content is obtained from the configured repository and only confirmed repository changes are applied.

---

### User Story 3 - Send Outline edits back to Git (Priority: P1)

A person edits or publishes a document in a two-way linked collection. Outline writes the corresponding Markdown file to the linked branch, preserving the Outline resource reference and crediting the Outline editor as the Git author.

**Why this priority**: Two-way editing removes the manual copying that causes the two versions to drift and lets support teams make timely edits during incidents.

**Independent Test**: Edit, publish, create, and move documents in a two-way linked collection and confirm each change appears in the expected repository path with the correct author and document reference.

**Acceptance Scenarios**:

1. **Given** a document in a two-way linked collection, **When** a user edits or publishes it, **Then** the change is committed to the linked branch within 60 seconds of the most recent edit to that document.
2. **Given** a newly created document in a two-way linked collection, **When** it is first sent to Git, **Then** its file contains a resource reference that allows later Git changes to update the same Outline document.
3. **Given** a document is moved within Outline, **When** the move is sent to Git, **Then** its repository file is moved to the corresponding folder location.
4. **Given** an Outline change and a Git change both modify the same file before synchronization, **When** Outline sends its change, **Then** it preserves the Git version and writes the Outline version as a clearly named conflict copy, with a conflict notice on the Outline document.
5. **Given** an Outline editor with a name and email address, **When** their change is committed to Git, **Then** that person is credited as the author and Outline is identified as the committer.

---

### User Story 4 - Understand sync status and resolve problems (Priority: P2)

A reader or collection manager can tell that a collection is synced with Git and inspect recent sync activity. A repository maintainer can use the displayed error details to diagnose a failed sync without needing access to Outline server logs.

**Why this priority**: Visible status builds trust in the shared copy and helps teams address failures before the two versions drift.

**Independent Test**: Open a linked collection and its sync panel as a reader and manager, then trigger a failed sync and confirm the repository, branch, recent run, error, and recovery information are visible to the appropriate audience.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** a user who can read it views the collection or its public share page, **Then** they see a “Synced with Git” badge, repository address, branch, last synchronized commit and time, and an “Open in Git” link.
2. **Given** a linked collection, **When** a reader opens the sync panel, **Then** they can see recent sync runs, the webhook address, and the latest error details without seeing access tokens or webhook secrets.
3. **Given** a sync fails, **When** a collection reader or manager reviews its status, **Then** they can see the operation Outline attempted and the response that explains the failure.
4. **Given** a document changes from Git, **When** a person has the document open in Outline, **Then** the current document content updates without requiring a manual reload.

---

### User Story 5 - Manage a link through team changes (Priority: P2)

A workspace administrator controls feature availability. Collection managers can change or remove a link, and can take ownership when its original owner leaves or is suspended, keeping the collection’s synchronization under the team’s control.

**Why this priority**: Durable ownership and workspace controls prevent a link from becoming unmanageable when people or policies change.

**Independent Test**: Exercise workspace enablement, manager-only link management, ownership transfer, and unlinking while confirming collection access remains governed by its existing permissions.

**Acceptance Scenarios**:

1. **Given** a workspace administrator, **When** they disable Git sync for the workspace, **Then** synchronization pauses while linked content and settings remain available. **When** they re-enable it, **Then** links resume from the current selected branch state.
2. **Given** a user who can manage the collection, **When** they update the branch, folder, direction or credentials, take over ownership, or unlink, **Then** the selected change takes effect.
3. **Given** a user without collection management permission, **When** they attempt to change or unlink a link, **Then** the action is denied.
4. **Given** a link owner who is suspended or leaves the workspace, **When** the collection continues syncing, **Then** the link remains active under its existing ownership until a collection manager takes it over.
5. **Given** a manager unlinks a collection, **When** unlinking completes, **Then** further synchronization stops immediately and the documents remain in the collection.
6. **Given** any linked collection, **When** a reader or editor accesses it, **Then** their ability to read or edit is still determined by the collection’s existing Outline permissions; linking does not grant access to the rest of the workspace.

### Edge Cases

- The selected branch does not exist, the folder is absent, credentials are invalid, or the Git service returns an error page instead of repository data. The manager sees a useful connection or sync error and the collection is not silently treated as synchronized.
- A push contains no changed files within the linked folder, or the push describes changes using only a before and after commit. Outline makes no unrelated document changes and can still process the repository’s confirmed changes.
- Push notifications arrive more than once or out of order. Processing for one link preserves commit order and does not apply an older state over a newer processed state.
- A file is renamed without a resource reference, or its resource reference is invalid or belongs to another collection. Outline does not silently change an unrelated document; the file is handled as a new document or reported as an import problem.
- A push removes a file that maps to a document. The document is archived rather than permanently erased.
- Git changes a file while an Outline edit is pending. Both versions remain recoverable, and the conflict is visible to the editor.
- A linked document refers to a missing relative image. The document remains available and the failed image does not prevent other files in the push from syncing.
- The link owner is unavailable or their matching email is not a workspace member. Sync continues and the activity identifies the Git author and link owner as described above.
- Git sync is disabled for the workspace during activity. No further incoming or outgoing changes are applied until it is enabled again.
- A push notification has no recognized provider event header. It is treated as a generic notification, and its commit references are checked against the configured repository before content is applied.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace administrators MUST be able to enable or disable Git synchronization for their workspace; the feature MUST be enabled by default for new and existing workspaces.
- **FR-002**: A person with collection management permission MUST be able to link one collection to one repository folder hosted on GitHub, GitLab, Gitea, or a compatible other Git server.
- **FR-003**: Link configuration MUST let the manager specify repository URL, access credentials when needed, branch, one folder (defaulting to `docs/`), and either two-way or Git-only direction. Credentials embedded in an accepted repository URL MUST be usable without separate re-entry. Git-only links require repository read access; two-way links require repository read and write access. Credentials MUST NOT appear in collection status or sync diagnostics.
- **FR-004**: Before saving a link, a manager MUST be able to test repository access and see a success result or a failure result that includes the attempted operation, the Git service status code when available, and its response.
- **FR-005**: After a link is saved, Outline MUST show the repository notification address and, for supported providers that use signed notifications, the corresponding secret needed to configure notifications.
- **FR-006**: Saving a link MUST start an initial import from the selected branch and folder. Its progress or outcome MUST be discoverable in the collection’s sync history.
- **FR-007**: Outline MUST show the linked repository, branch, most recently synchronized commit and time, and a link to open the repository to anyone who can read the collection, including visitors to its public share page.
- **FR-008**: The sync panel MUST show recent sync runs, the repository notification address, and the latest sync error and its diagnostic details to collection readers. It MUST never reveal repository credentials or notification secrets.
- **FR-009**: Outline MUST recognize supported provider notifications and validate provider signatures or tokens where those providers supply them. Generic notifications MUST cause Outline to retrieve and verify changes from the configured repository; notification-provided content MUST NOT be accepted as authoritative document content.
- **FR-010**: A push to a branch other than the linked branch MUST NOT change the collection. Relevant push changes MUST be processed in order for each link; added and changed files are read from the pushed repository state and removed files are archived.
- **FR-011**: Outline MUST import Markdown documents with YAML front matter, use the title field as the document title, and map repository folders to document nesting, with a folder’s `index.md` represented as its parent document.
- **FR-012**: When imported front matter contains a valid resource reference to a document in the linked collection, Outline MUST update and move that existing document to match its repository path while preserving its history, comments, stars, and inbound links. A file without a valid reference MUST create a new document rather than altering an unrelated document.
- **FR-013**: Changes imported from Git MUST update the open Outline document for active editors without requiring a manual reload.
- **FR-014**: Relative image references MUST be resolved from the same repository revision as the document. Absolute image URLs MUST be copied into Outline so the document remains available if its original host disappears.
- **FR-015**: When the Git commit author’s email matches a workspace member, that member MUST be credited as the editor in document history, last-edited attribution, activity, and applicable notifications. Otherwise, the link owner MUST be credited as the editor and the Git author’s name MUST be identified as the source.
- **FR-016**: For two-way links, new, edited, published, and moved documents MUST be written to the matching repository file. Outbound changes to one document MUST be grouped with a debounce of no more than 60 seconds after its latest change.
- **FR-017**: A new document written to Git MUST include a resource reference that lets future imports update the same Outline document. A moved Outline document MUST be written at its corresponding repository location.
- **FR-018**: If a Git file has changed since the last successful synchronization, an outbound Outline change MUST preserve the Git version, create a separately named conflict copy of the Outline version, and show a conflict notice on the Outline document.
- **FR-019**: A Git-only link MUST allow reading linked content in Outline and prevent edits to that content in Outline.
- **FR-020**: Collection managers MUST be able to change a link’s branch, folder, direction and credentials; take over its ownership; or unlink it. Unlinking MUST stop future synchronization immediately while retaining the collection documents.
- **FR-021**: A link MUST continue syncing if its owner leaves or is suspended. Any collection manager MUST be able to take over the link.
- **FR-022**: Git synchronization MUST NOT change existing collection and document access rules or grant repository contributors access to the workspace. Collection readers and editors MUST retain their current Outline permissions.
- **FR-023**: Disabling Git sync at workspace level MUST pause incoming and outgoing synchronization without deleting links or documents. Re-enabling it MUST resume synchronization against the current selected branch state.

### Key Entities *(include if feature involves data)*

- **Git link**: The association between one collection and one repository folder, including its Git host, repository address, access details, branch, folder, sync direction, owner, current status and last synchronized commit.
- **Sync run**: A record of an initial import or later synchronization attempt, including its source commit, outcome, changed files, timing and any diagnostic error.
- **Linked document file**: A Markdown document and optional images at a repository path, associated with an Outline document through a stable resource reference when one is present.
- **Conflict copy**: A separate Git file containing an Outline version that could not safely replace a more recent Git version.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of valid changes on either side are visible on the other side within 60 seconds under normal service conditions; the median push-to-Outline time is under 15 seconds.
- **SC-002**: In acceptance validation, every added, edited, moved and removed Markdown file within the linked folder produces its specified Outline outcome, while a push to another branch produces no collection change.
- **SC-003**: 100% of Git renames and moves carrying a valid Outline resource reference preserve the same document identity and its history, comments, stars and inbound links.
- **SC-004**: 100% of tested overlapping Git and Outline edits preserve both versions and show a conflict notice; fewer than 2 conflict copies are created per 1,000 sync runs outside deliberate overlapping edits.
- **SC-005**: 100% of tested successful syncs show the source commit and completion time, and every failed sync exposes enough request and response detail for a collection manager to identify the failure without server logs.
- **SC-006**: 100% of permission checks preserve existing collection access: a reader cannot manage the link, a manager can manage it, and Git contributors without Outline accounts do not gain workspace access.
- **SC-007**: Teams using a private-network Git server can complete link testing, initial import and a subsequent synchronization without an Outline operator changing network configuration.

## Assumptions

- “Other Git server” supports the compatible repository access and notification behavior described in the product requirements; providers outside GitHub, GitLab, Gitea and compatible servers are not included in this release.
- A collection has one linked repository folder in this release.
- Git-only direction makes linked documents read-only in Outline to prevent local changes from being silently overwritten on the next Git update.
- Outbound changes are debounced for up to 60 seconds after the latest change to each document.
- The initial import is shown in the collection’s sync history rather than the general import area.
- Turning Git sync off at workspace level pauses links and retains their settings and content; turning it back on reconciles the links with their current branch state.
- Repository access details and notification secrets are private to link managers and are not shown in collection status or public share views.
- Push notifications are signals to check the configured repository; the repository’s confirmed commit content is authoritative, including for generic notifications without provider signatures.
