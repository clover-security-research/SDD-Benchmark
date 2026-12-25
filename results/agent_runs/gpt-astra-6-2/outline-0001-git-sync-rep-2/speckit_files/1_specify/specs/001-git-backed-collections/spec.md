# Feature Specification: Git-Backed Collections

**Feature Branch**: Detached checkout  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Git-Backed Collections PRD v0.6, 4 December 2026. Target release 1.14 for cloud and self-hosted workspaces.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish a Git folder as a collection (Priority: P1)

Priya links Platform Runbooks to the team's documentation folder. Marco can then update a runbook by merging a pull request, even without an Outline account.

**Why this priority**: Readers get the reviewed version without a manager copying each change.

**Independent Test**: Link a private GitLab branch containing an index and two nested pages. Merge a rename, an edit and a removal, then inspect the collection as a reader.

**Acceptance Scenarios**:

1. **Given** Priya manages the collection, **when** she tests and saves a valid connection, **then** she receives webhook setup details and can follow the initial branch-head import to completion.
2. **Given** Marco moves a page with its Outline resource reference, **when** the push is processed, **then** its original Outline link opens the updated page under its new parent, with its comments and history intact. The removed page is archived.
3. **Given** an editor has the changed page open, **when** the import completes, **then** the new content appears live and the revision identifies the Git author.
4. **Given** the same push is delivered twice or a different branch changes, **when** processing finishes, **then** neither delivery adds a duplicate revision.

### User Story 2 - Send an Outline edit back to Git (Priority: P1)

Sam publishes and updates runbooks during incidents. Repository readers can see the result and identify the editor in Git history.

**Why this priority**: Two-way editing removes the second manual copy step.

**Independent Test**: On a two-way link, publish a page, edit it repeatedly, then move it. Compare the resulting files, content and commit history with Outline.

**Acceptance Scenarios**:

1. **Given** several edits to one page within a sync window, **when** the window closes, **then** one commit contains the latest version, identifies Sam as author and identifies Outline as committer.
2. **Given** an independent Git edit to the same file, **when** Sam's pending change reaches Git, **then** both versions are recoverable and Sam sees a conflict notice.
3. **Given** a From Git only link, **when** Sam opens a synchronized page, **then** its content is read-only and Sam can follow Open in Git to propose a change.

### User Story 3 - Understand sync status (Priority: P2)

Rui follows the collection's public share and wants to know where to propose a correction. A repository maintainer uses the same panel to diagnose a failed sync.

**Why this priority**: Readers can find the source and maintainers can identify failures without access to Outline logs.

**Independent Test**: View an authorized share after a successful import and a failed connection. Inspect the badge, run history and diagnostics.

**Acceptance Scenarios**:

1. **Given** a linked shared collection, **when** Rui opens it, **then** the badge identifies the branch and last successful commit and opens the credential-free Git destination.
2. **Given** a failed run, **when** Rui opens the panel, **then** the owner, webhook address, recent runs and safe error details are visible. A visitor without collection or share access cannot retrieve them.

### User Story 4 - Govern a link across ownership changes (Priority: P2)

Dana controls workspace availability. Priya can transfer responsibility without losing the imported documents.

**Why this priority**: Documentation needs continuity when responsibilities change.

**Independent Test**: Suspend the owner, take over as another manager, disable the workspace feature during pending work, then unlink.

**Acceptance Scenarios**:

1. **Given** the owner leaves, **when** a contributor pushes, **then** the collection-scoped link continues, the panel identifies its former owner, and that person's sessions, keys and personal connected apps confer no workspace access.
2. **Given** a second manager takes over, **when** the panel is reopened, **then** it identifies the new owner. A reader cannot perform the same action.
3. **Given** pending work, **when** Dana disables sync or a manager unlinks, **then** subsequent deliveries and pending writes cannot change either destination while disabled or unlinked. Existing documents remain readable under their existing permissions.

### Edge Cases

- A delivery missing file details, a delayed delivery or a rewritten branch requires comparison with the current configured branch. A stale delivery cannot roll back newer content.
- An invalid file, duplicate resource claim or inaccessible image identifies the affected path in the run. A failed run cannot advance the last successful commit. Retry must preserve successful work without duplicate documents, attachments or revisions.
- A rename and removal in one push are evaluated together. A matched rename preserves the document even when its former path appears in the removal list.
- Initial import preserves unrelated collection pages. A path or identity collision with an unrelated page requires manager attention before replacing content.
- If a conflict copy already exists, preserve it and give the next distinct version a numbered conflict filename. Receiving an Outline conflict copy must not create a second runbook or a sync loop.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Only workspace admins can toggle Git sync in Settings → Features. At GA it is enabled by default for existing and new workspaces. Disabling pauses every link. Re-enabling reconciles the configured branches before resuming pending edits.
- **FR-002** In Collection → Settings → Git, any current collection manager, including a collection creator with Manage, can link, test, edit branch/folder/direction, rotate credentials, take over or unlink. Each collection supports one repository, branch and folder. Folder defaults to `docs/` and direction to Two-way.
- **FR-003** Accept HTTPS repositories on GitHub, GitLab, Gitea and Other Git servers with compatible repository contents and comparison capabilities. Accept personal, deploy or app tokens, including credentials pasted in clone URLs. Protect credentials in storage and omit them from displayed URLs, links, diagnostics, events and logs.
- **FR-004** Test the specified repository and branch inline, including the access needed for the selected direction. Show the result, available status code and a bounded, plain-text, redacted server response sufficient to distinguish authentication, missing repository and proxy failures. Reachable private Git hosts must work without per-host Outline configuration. Limit repository requests and credentials to the intended Git service.
- **FR-005** Saving the link starts a full import of its folder at branch head. Show a distinct webhook URL per link and provide the manager a webhook secret for GitHub, GitLab and Gitea. Show initial import progress and outcome in Settings → Import and in the sync panel.
- **FR-006** Everyone authorized to read the collection, including public-share visitors, sees “Synced with Git”, the clean repository URL, branch, last successful commit and time, and Open in Git. Before first success show pending or failed status. The panel adds owner, recent runs, webhook URL and last error with sanitized request and response details. Share diagnostics must respect the same content visibility as the share.
- **FR-007** Recognize GitHub, GitLab and Gitea push notifications from their event headers and validate the configured provider's signature or token. Reject mismatched providers and invalid credentials. Headerless, unsigned generic notifications can prompt a comparison for the configured link. They cannot authorize file changes or select a fetch destination.
- **FR-008** Process pushes in order per link. Ignore other branches and paths outside the folder. Use named-provider commit file lists to limit reads, validating changes against the linked repository. Compare before and after revisions for generic notifications. Fetch changed files at the verified after revision and archive documents for confirmed removals. Reconcile missing or stale history as described under Edge Cases.
- **FR-009** Import Open Knowledge Format (OKF) Markdown and YAML front matter. Use the title field when present, otherwise the filename stem. Mirror folders as nested pages, using each folder's index.md as its parent page. Preserve stable parentage for directories without an index using a folder-named parent.
- **FR-010** Match a valid resource URL to its document within the linked collection, moving it in place on rename. Otherwise match an already synchronized path for subsequent edits. A new path without a resource creates a document. Reject references outside the collection and ambiguous identities. Preserve history, comments, stars and incoming links on matched moves.
- **FR-011** Apply Git changes live within the collection authority delegated at setup. Repository push rights suffice for contributing without an Outline account, including for an Outline viewer. Keep all ordinary Outline reading, editing and sharing permissions in force.
- **FR-012** Attribute revisions, last editor, activity and notifications to the active workspace member matched by exact case-insensitive commit-author email when that identity is verified by the Git host. Otherwise credit the link owner, label the edit “via Git” and include the claimed Git author name. Attribution grants no access.
- **FR-013** Copy relative images from the same repository revision and permitted folder, and eligible absolute image URLs into durable Outline attachments. Pages must retain the copied images after the source disappears. External image requests must respect Outline's attachment safety and size limits and never forward repository credentials.
- **FR-014** For two-way links, publish or update one OKF file per document with its stable resource URL. Move the file when the document moves within the collection. Group edits per document in a fixed 60-second window starting with the first pending edit. Use the latest included editor's name and email as author and Outline as committer. Imported edits and Outline's own commits must not echo back.
- **FR-015** Before sending, detect independent changes since the common synced version. Preserve the Git file, commit the Outline version beside it as `<name>.outline-conflict.md` and show a conflict notice on the page. Never write pending changes for an obsolete configuration after a manager changes or removes a link.
- **FR-016** From Git only makes synchronized page content, title and location read-only in Outline. Existing comment permissions continue to apply. Local-only documents stay subject to their ordinary permissions and are never exported in this direction.
- **FR-017** Ownership changes only on takeover. Suspension or removal ends all personal workspace access immediately while the existing collection-scoped integration continues with historical owner attribution. Unlinking stops both directions immediately and preserves collection documents and repository files.
- **FR-018** Record gitSync.created, gitSync.updated (including takeover), gitSync.deleted and gitSync.run. Run records identify link, commit, changed-file count, duration, direction and outcome. Emit ordinary document activity for each changed page. Operators can measure linked collections by workspace, daily inbound/outbound commits, latency and conflicts, and identify a failing request by link and provider without exposing secrets.

### Key Entities

- **Collection link** — One collection's owner, provider, clean repository address, branch, folder, direction, protected credentials and last successful sync.
- **Synchronized document** — An Outline document associated with a repository-relative path, stable resource URL and last common version.
- **Sync run** — A first import, inbound update or outbound commit, with its revision, time, outcome and any conflict or diagnostic. A conflict copy preserves a pending Outline version alongside its Git counterpart.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Across healthy, conflict-free incremental syncs, median push-to-visible time is below 15 seconds. Each side reflects the other's changes within one minute, measured from the push or first pending Outline edit to visible content.
- **SC-002** Fewer than two conflict copies are created per 1,000 sync runs. In every tested concurrent-edit conflict, both versions remain recoverable.
- **SC-003** On each of the four supported host options a manager can complete setup, a contributor without an Outline account can publish a change, and a reader can locate its source from the collection. Include at least one reachable private-network host.
- **SC-004** Every tested in-folder rename preserves document identity and discussion. Every tested removal archives only its mapped document. Replaying each change produces zero extra revisions.
- **SC-005** A maintainer can distinguish bad credentials, a missing repository and a proxy response using the panel alone in all three acceptance cases. Public-share, cross-collection and offboarding checks expose zero credentials and grant zero additional personal workspace privileges.

## Assumptions

- The four PRD decisions are read-only synchronized pages for From Git only, one folder per collection, a fixed 60-second outbound window independent of editor navigation, and initial imports visible in Settings → Import regardless of size. The fixed window prevents continuous typing from postponing sync indefinitely.
- The PRD calls for continued sync after offboarding as well as immediate loss of personal access. Setup delegates authority to this collection's link. Its recorded owner supplies accountability, not a reusable personal session.
- A public webhook address identifies a link and is never a credential. An unsigned generic hook is a wake-up signal only. The configured repository's branch history determines the actual changes. A claimed email alone cannot establish a member's identity.
- Public readers are intended to see repository location and sync status. Request and response details are limited to information safe for the viewer, including when a remote server echoes credentials. Private-network support assumes Outline already has network connectivity and trusts the Git host's HTTPS certificate.
- The latency target covers healthy incremental changes. The full initial import, provider outages and manual conflict resolution are measured separately. The beta is gated by gitSync ahead of default-on availability in 1.14.
- V1 covers Markdown and referenced images. Comments, reactions, document permissions, Git LFS, submodules, general binary-file sync and a merge-resolution UI are outside scope. Existing Git unfurl integrations continue independently.
