# Feature Specification: Git-Backed Collections

**Feature Branch**: `001-git-backed-collections`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD “Git-Backed Collections” (Draft v0.6, last updated 4 December 2026).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection and receive Git updates (Priority: P1)

A collection manager connects one Outline collection to a folder in a Git repository. Outline imports the current documents and keeps them current when repository contributors push changes, including contributors who do not have Outline accounts.

**Why this priority**: This is the core value for teams whose documents already live in Git, and enables the collection to become useful to Outline readers without manual copying.

**Independent Test**: Connect a collection to a repository folder, complete its initial import, then push an added, edited, moved, and removed document. Verify the collection reflects each change while preserving existing document identity when a resource URL is present.

**Acceptance Scenarios**:

1. **Given** a collection manager and a repository the manager can access, **When** they enter the provider, repository URL, access token if needed, branch, folder, and sync direction and test the connection, **Then** they see whether the connection works and can distinguish an invalid URL or token from a server response without exposing stored credentials.
2. **Given** a valid new link, **When** the manager saves it, **Then** Outline shows a link-specific webhook URL and supported-provider webhook secret and starts importing the branch’s current documents.
3. **Given** a linked collection, **When** a push changes files under the configured folder on the linked branch, **Then** the matching Outline documents are created or updated and readers see the changes within one minute.
4. **Given** an imported document has a resource URL in its front matter, **When** its Git file is moved or renamed, **Then** the same Outline document is moved or renamed and retains its history, comments, stars, and inbound links.
5. **Given** a push targets another branch, **When** Outline receives its notification, **Then** the linked collection is not changed.

---

### User Story 2 - Send Outline edits back to Git (Priority: P2)

An Outline editor updates a document in a two-way linked collection and expects the change to reach the linked branch with their authorship. If Git has changed the same file since the last synchronization, both versions remain available.

**Why this priority**: Two-way editing closes the manual copy loop and lets incident responders and other Outline users contribute back to the repository.

**Independent Test**: Edit, publish, create, and move documents in a two-way linked collection. Verify the branch receives the corresponding OKF files and commit authorship. Change a file in Git before an Outline edit is sent and verify the Outline version is preserved as a conflict copy.

**Acceptance Scenarios**:

1. **Given** a document in a two-way linked collection, **When** an Outline user publishes or edits it, **Then** its Markdown and YAML front matter are committed to the linked branch with the editor as author and Outline as committer.
2. **Given** multiple edits to one document, **When** they occur within the configured debounce interval, **Then** they are grouped into at most one outbound commit for that document during that interval.
3. **Given** a newly created document or a document moved within the collection, **When** its change is committed, **Then** its file appears at the matching folder location and has the resource URL needed to identify it on later imports.
4. **Given** Git changed the corresponding file after the last synchronization, **When** an Outline edit is sent, **Then** the Git version remains intact, the Outline version is committed beside it as a conflict copy, and the document displays a conflict notice.
5. **Given** a collection linked as “From Git only,” **When** a user opens a synchronized document in Outline, **Then** the document’s content cannot be edited there and Git pushes remain its source of changes.

---

### User Story 3 - See synchronization status and manage a link (Priority: P3)

Readers can tell that a collection is connected to Git and where its content is maintained. Collection managers can review sync activity, change link settings, take over ownership, or stop synchronization without losing the collection’s documents.

**Why this priority**: Visible status builds trust in the content, while collection-level management and ownership continuity keep synchronization understandable and maintainable.

**Independent Test**: As a reader, inspect the linked collection and its public share page. As a manager, inspect sync runs and errors, change settings, take over an inactive owner’s link, and unlink it. Verify permissions and collection documents remain correct.

**Acceptance Scenarios**:

1. **Given** a linked collection, **When** a reader views it, including through its public share page, **Then** they can see its Git repository, branch, last successful commit and time, and an “Open in Git” link.
2. **Given** a linked collection, **When** a reader opens its sync panel, **Then** they can see recent runs, the webhook URL, and the latest error with the request and response details needed to diagnose it, with secrets redacted.
3. **Given** a user without collection management permission, **When** they attempt to change, take over, or remove the link, **Then** the action is denied and the link remains unchanged.
4. **Given** the link owner is suspended or leaves the workspace, **When** a collection manager takes over, **Then** synchronization continues, the new manager becomes the owner, and the former owner cannot use the link to regain access to the workspace.
5. **Given** any collection manager, **When** they edit the branch, folder, or direction, rotate the access token, or unlink, **Then** the change takes effect and unlinking immediately stops further synchronization while keeping documents in the collection.
6. **Given** a workspace administrator disables Git synchronization, **When** the setting is applied, **Then** no new links or synchronization runs are allowed until the administrator re-enables the feature.

### Edge Cases

- A push includes only `before` and `after` commit identifiers; Outline identifies changed files between those commits.
- A push contains removals, files outside the linked folder, or no changes to the configured branch; only applicable changes within the folder are applied, and removed documents are archived rather than permanently deleted.
- Two inbound pushes arrive close together for one link; they are applied in branch order so an older push cannot overwrite a newer result.
- A file has no resource URL; it creates a new document. A file with a resource URL that does not identify an existing document is handled as a new document without changing another document.
- A folder contains `index.md`; it is represented as the parent document for that folder, with other Markdown files nested beneath it.
- An image uses a relative path; the image is read from the same repository revision as its document. An image uses an absolute URL; it is copied into Outline so the document does not depend on the external host remaining available.
- A commit author email matches a workspace member; that member is credited. If it matches nobody, the link owner is credited with the Git author’s name shown as the source of the change.
- The repository cannot be reached, rejects credentials, or returns an unexpected response; the sync run reports a useful error and does not apply an incomplete change set.
- Git and Outline both change the same file before synchronization; both versions are kept and the Outline version is clearly identified as a conflict copy.
- A link owner is offboarded before a replacement takes over; the link continues operating under its recorded ownership and available link credentials, while the offboarded person loses workspace access and cannot manage the link.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace administrators MUST be able to enable or disable Git synchronization for the workspace. It MUST be enabled by default for new and existing workspaces.
- **FR-002**: A collection manager MUST be able to link a collection to one Git repository folder by selecting GitHub, GitLab, Gitea, or another compatible Git server; providing its HTTPS repository URL; selecting a branch; and selecting a folder, defaulting to `docs/`.
- **FR-003**: The link MUST support a repository access token entered separately or included in the repository URL. Credentials MUST be stored securely and MUST NOT be shown in the link status, errors, or activity visible to readers.
- **FR-004**: A collection manager MUST be able to test a repository connection before saving it. The result MUST show whether it succeeded and provide useful response details on failure while redacting credentials.
- **FR-005**: A link MUST support two-way and From Git only directions, with two-way selected by default. From Git only documents MUST be read-only in Outline.
- **FR-006**: After a link is saved, its manager MUST be given a webhook URL and, for GitHub, GitLab, and Gitea, a webhook secret. Repository notifications MUST be attributable to the supported provider or treated as a generic post-receive notification.
- **FR-007**: Outline MUST ignore notifications for branches other than the link’s configured branch and MUST apply changes only to files under its configured folder.
- **FR-008**: Outline MUST process changed Git files in commit order and reflect the latest applicable branch state in the collection within one minute of a successful push notification.
- **FR-009**: Generic notifications containing only the prior and resulting commit identifiers MUST result in the changed files being determined from those revisions.
- **FR-010**: Git documents MUST be interpreted as Open Knowledge Format: YAML front matter supplies document metadata, Markdown supplies the body, and repository folder paths supply document nesting. A folder’s `index.md` MUST be represented as its parent document.
- **FR-011**: A Git file with a resource URL matching an Outline document MUST update that document in place and follow the file’s new path when renamed or moved. A file without a matching resource URL MUST create a document in the linked collection.
- **FR-012**: A Git removal MUST archive its corresponding Outline document without permanently deleting its history or dependent references.
- **FR-013**: Git changes MUST update open Outline documents live. Document history, last-edited attribution, activity, and notifications MUST identify the commit author when their email matches a workspace member. Otherwise, they MUST identify the link owner as the editor and label the change as made via Git with the commit author’s name.
- **FR-014**: Relative image references MUST resolve against the same repository revision as the document. Images referenced by absolute URLs MUST be copied into Outline so they remain available if the original host is unavailable.
- **FR-015**: For two-way links, document creation, publication, editing, and moves in Outline MUST be reflected in the linked branch in OKF form. A document’s first Git file MUST include its resource URL.
- **FR-016**: Outbound changes to one document MUST be debounced and committed together, with a default interval of 60 seconds. The Git author MUST be the Outline editor, and the committer MUST be identified as Outline.
- **FR-017**: If Git changed a file after its last synchronization and before an Outline change is sent, Outline MUST preserve the Git version, commit the Outline version as a sibling conflict copy, and display a conflict notice.
- **FR-018**: Every linked collection MUST display a Git sync badge visible to all collection readers, including public-share visitors. It MUST show the repository URL, branch, last synchronized commit and time, and a link to open the repository.
- **FR-019**: The sync panel MUST show recent sync runs, the webhook URL, and the latest error including the request and response details needed to resolve it. Sensitive credentials and webhook secrets MUST be redacted.
- **FR-020**: Collection managers MUST be able to update the branch, folder, and direction; rotate the access token; take over link ownership; and unlink the collection. Unlinking MUST stop synchronization immediately and retain the documents in Outline.
- **FR-021**: A person MUST have collection management permission to create, test, update, take over, or unlink a collection’s Git link. All other collection access and content permissions MUST remain governed by Outline’s existing collection and document permissions.
- **FR-022**: A link MUST continue synchronizing if its owner is suspended or leaves the workspace. Offboarding MUST revoke that person’s workspace access, while a collection manager can take over link ownership.
- **FR-023**: Disabling Git synchronization for a workspace MUST block creation of links and new synchronization activity. Existing links and documents MUST be retained.
- **FR-024**: Initial import progress and failures MUST be visible in the collection’s sync panel, along with subsequent synchronization runs and errors.
- **FR-025**: Sync activity MUST be measurable by linked collections, inbound and outbound commits, push-to-Outline latency, conflict copies, run duration, provider, and files changed.

### Key Entities *(include if feature involves data)*

- **Git link**: The association between one collection and one repository folder, including provider, repository address, branch, folder, direction, owner, synchronization status, and protected credentials.
- **Synchronization run**: A record of an inbound or outbound attempt, its commit, changed files, duration, result, and any actionable error details.
- **Git document file**: A Markdown file with YAML metadata, content, repository path, and an optional resource URL that associates it with a stable Outline document.
- **Conflict copy**: An additional Git file containing the Outline version when the corresponding Git file changed before the Outline edit could be sent.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of successful push notifications for a linked branch are reflected in the Outline collection within 60 seconds.
- **SC-002**: The median time from a successful push notification to visible Outline updates is under 15 seconds.
- **SC-003**: At least 95% of collection managers can complete connection testing and create a valid link without administrator assistance.
- **SC-004**: At least 99% of document moves or renames carrying a valid resource URL preserve the same Outline document identity and its existing history and references.
- **SC-005**: Fewer than 2 conflict copies are created per 1,000 synchronization runs where both Git and Outline edits occur.
- **SC-006**: 100% of tested offboarding cases revoke the former owner’s access while keeping synchronization available to remaining collection managers.
- **SC-007**: At least 90% of readers viewing a linked collection can identify its repository and latest successful synchronization from the collection status display.

## Assumptions

- “From Git only” is interpreted as read-only synchronized document content in Outline to avoid edits that cannot be sent back to Git.
- A collection can link to one repository folder in this release; multiple folders or repositories per collection are out of scope.
- Outbound edits are grouped for up to 60 seconds per document by default.
- Initial imports and their errors are presented in the Git sync panel, not as general user-initiated imports.
- Disabling the workspace feature blocks new links and pauses activity on existing links; the link configuration and collection documents remain available if the feature is re-enabled.
- A generic post-receive notification only requests that Outline inspect the linked repository’s configured branch; repository contents and credentials remain the basis for any applied changes.
- The supported repository interface is HTTPS, including self-hosted Git servers reachable from the Outline service. For the “Other Git server” option, compatibility means a Gitea-compatible contents interface.
- Git comments, reactions, permissions, Git LFS, submodules, and non-Markdown files other than images are outside this feature.
- The existing Outline collection and document access rules continue to apply to all content, including content introduced by Git.
