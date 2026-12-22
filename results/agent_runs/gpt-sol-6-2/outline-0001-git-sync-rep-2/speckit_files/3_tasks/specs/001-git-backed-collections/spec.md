# Feature Specification: Git-Backed Collections

**Feature Branch**: Detached checkout  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Git-Backed Collections PRD v0.6

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish repository documentation in Outline (Priority: P1)

A collection manager connects a repository folder so teammates can read current documentation in Outline while contributors continue working in Git.

**Why this priority**: A managed link removes the recurring manual copy even for teams that publish only from Git.

**Independent Test**: Link a folder containing nested documentation, then push updates as a contributor without an Outline account.

**Acceptance Scenarios**:

1. **Given** an enabled workspace and a manager with valid read credentials, **When** the manager tests and saves the link, **Then** Outline shows the connection result, imports from the branch head, and shows initial import progress.
2. **Given** a linked folder, **When** an authenticated push adds, renames, updates, and removes supported files on the linked branch, **Then** Outline creates, moves, updates, and archives the corresponding documents and refreshes open editors.
3. **Given** the same collection, **When** a notification targets another branch or fails authentication, **Then** the collection and its sync cursor remain unchanged.

### User Story 2 - Send Outline edits to Git (Priority: P2)

An Outline editor publishes an incident update and expects repository readers to see it with the editor's attribution.

**Why this priority**: Bidirectional editing lets both audiences maintain the same documentation.

**Independent Test**: Edit and move a published document on a two-way link, then edit the same file independently on both sides.

**Acceptance Scenarios**:

1. **Given** a current two-way link, **When** an editor makes several edits within one debounce window and moves the document, **Then** Git receives the latest content at the new path with the editor as author and Outline as committer.
2. **Given** a file changed in Git since synchronization, **When** the corresponding Outline edit is sent, **Then** the Git version is preserved, a conflict copy contains the Outline version, and the document shows a conflict notice.

### User Story 3 - Inspect and manage a link (Priority: P3)

Readers can find the repository, and managers can diagnose failures, rotate credentials, and transfer ownership.

**Why this priority**: Readers can propose changes and managers can recover a link without server logs.

**Independent Test**: Compare a manager, a collection reader, and a public visitor viewing the same linked collection before and after a sync failure.

**Acceptance Scenarios**:

1. **Given** a publicly shared linked collection, **When** a visitor opens the collection, **Then** the badge and reader-safe sync summary show repository provenance without disclosing credentials or operational details.
2. **Given** an active sync owner is suspended or loses collection management access, **When** new sync work arrives, **Then** the link shows it is paused and a current manager can take over and resume.
3. **Given** a linked collection with queued work, **When** a manager unlinks it, **Then** pending work stops and existing documents remain in Outline.

### Edge Cases

- Duplicate, delayed, and incomplete notifications must not roll back the recorded commit or repeat document changes. Recover from missing history using the current linked head.
- Invalid files and inaccessible images surface a scoped error. An unavailable image keeps its original reference when the document can otherwise be imported safely.
- A file claiming a foreign, unknown, or already claimed document identity produces a visible error. The referenced document is left untouched.
- An initial import keeps existing unmatched Outline documents. Overlapping content uses the identity and conflict rules below.
- Credential expiration, lost write access, and protected branches surface actionable failures and preserve Outline edits for retry.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Workspace admins MUST be able to enable or disable sync. The workspace setting defaults to enabled at general availability for new and existing workspaces. Disabling it stops inbound and outbound work, including queued work, and preserves documents.
- **FR-002** A collection manager MUST be able to test and configure one HTTPS repository link per collection with provider, repository, branch, folder (default `docs/`), credentials, and direction (default two-way). GitHub, GitLab, Gitea, and compatible self-hosted servers are supported. Accept embedded deploy credentials or a separate personal, deploy, or app token. Require the access needed for the chosen direction.
- **FR-003** Outline MUST provide an inline connection result with status and a sanitized diagnostic summary. Private hosts MUST be supported through workspace-approved destinations reachable from the Outline deployment. Apply destination restrictions to connection tests, content and image fetches, and redirects. Only credentials for the approved repository origin may accompany its requests.
- **FR-004** Managers MUST be able to obtain webhook setup details and rotate credentials, edit branch, folder and direction, take over, or unlink. Authenticate provider notifications according to the configured provider and require a link-specific credential for generic notifications. Reject unauthenticated requests before they trigger sync.
- **FR-005** Outline MUST import from the linked branch head on save, show progress in the sync panel, and serialize inbound changes per link. Reconcile push notifications against the configured branch and trusted repository state, apply supported changes under the linked folder at the verified commit, and archive tracked documents whose files were removed. Use incremental changes when history permits.
- **FR-006** Sync MUST read and write Open Knowledge Format Markdown with YAML front matter, titles, and stable resource URLs on export. Folders define nesting and `index.md` supplies the folder's parent document. Match verified resource identities only within the linked collection, falling back to tracked paths for files without a resource URL. New untracked paths create documents. Renames with a verified identity retain history, comments, stars, and links.
- **FR-007** Imported changes MUST honor the link owner's current authority, appear in open editors, and show consistent attribution across revisions, last editor, activity, and notifications. Display Git authorship as source attribution. Credit an active member as the editing actor only when their identity is independently verified and they have edit rights. Otherwise record the authorized sync actor and display the commit author's name with a “via Git” label.
- **FR-008** Outline MUST import relative images from the same repository commit and copy eligible absolute images into attachments. Image processing follows destination restrictions and uses no repository credentials for external origins.
- **FR-009** On two-way links, Outline MUST export publishes, edits, and moves from authorized editors, coalescing changes per document in a 60-second window starting with the first pending edit. Commit with the Outline editor's name and email and Outline as committer. Move the corresponding file when the document moves. Suppress export of inbound changes and reprocessing of Outline's own commits.
- **FR-010** If Git changed the corresponding file since the last common version, preserve both versions by writing the Outline edit alongside it as `<name>.outline-conflict.md` and showing a document notice. An existing conflict copy MUST be preserved using a distinct path. Conflict copies MUST be excluded from normal import.
- **FR-011** For From Git only links, synced documents MUST be read-only for content and placement in Outline. Existing Outline permissions continue to govern read access, comments, and sharing. Git sync MUST preserve collection and document access rules in both modes.
- **FR-012** All collection readers, including public share visitors, MUST see the “Synced with Git” badge with a credential-free repository URL, branch, last successful commit and time, and Open in Git link. The sync panel shows recent run status and a sanitized error summary. Managers can see the owner, webhook setup details and sanitized diagnostics. Raw requests and upstream responses, secrets, and credentials MUST be excluded from reader views and logs. Store credentials encrypted and keep them out of the display URL.
- **FR-013** If an owner is suspended, removed or loses collection management authority, Outline MUST pause the link and revoke the former owner's ability to use it, including work queued under that identity. A current manager can take over, confirm credentials, and reconcile changes from the last successful sync. Unlinking or disabling sync MUST prevent further changes from stale work.
- **FR-014** Outline MUST track linked collections, inbound and outbound commits, push-to-Outline latency, and conflict frequency. Record link creation, update, removal and sync runs with link, provider, commit, changed-file count, duration and sanitized failure details as applicable. Document changes appear in existing document activity.
- **FR-015** The beta MUST be limited to enabled design partners. General availability MUST support cloud and self-hosted deployments. Sync scope excludes comments, reactions and permissions, conflict-resolution editing, LFS, submodules, and non-Markdown content other than images. Existing Git unfurl integrations retain their behavior.

### Key Entities *(include if feature involves data)*

- **Git link** — A collection's repository, branch, folder, direction, current owner, credentials and sync state.
- **Document mapping** — A stable collection document identity associated with a repository path and last shared version.
- **Sync run** — An initial, inbound or outbound attempt with a commit, progress, outcome and diagnostic summary.
- **Conflict copy** — A repository file holding the Outline version for manual reconciliation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Median time from a qualifying push notification to visible Outline changes is under 15 seconds. Ordinary conflict-free changes converge within 60 seconds on a healthy link, with outbound batching measured separately from delivery after the batch closes.
- **SC-002** Fewer than two conflict copies are created per 1,000 completed syncs during the beta. In every tested simultaneous-edit case, both versions remain recoverable.
- **SC-003** At least 90% of design-partner managers complete setup and see the first imported document on their first attempt with valid credentials and a reachable host, without operator help.
- **SC-004** Every test rename with a verified resource identity preserves document identity, history, comments, stars and inbound links.
- **SC-005** Every authorization test for a public visitor, revoked owner, or invalid notification preserves its access boundary, with zero credential disclosures or unauthorized mutations.

## Assumptions

- V1 supports one folder per collection. From Git only makes synced pages read-only for content and placement while preserving normal reader interactions.
- Use a 60-second outbound batching window and report first-import progress in the collection's sync panel.
- Workspace admins approve specific private Git destinations using workspace settings. The Outline deployment must already have network reachability. Other Git server requires a compatible repository interface.
- Embedded credentials are extracted from the pasted URL. A separately supplied token takes precedence if both are present.
- Generic hooks require authentication. Reader and public diagnostics are limited to sanitized summaries, and webhook setup details are manager-only. These choices preserve public provenance while protecting credentials and write access.
- Owner offboarding pauses sync until takeover. A matching commit email is a hint for attribution and requires independent verification before member credit. This preserves workspace revocation and keeps Git contributions possible without Outline accounts.
- The 60-second convergence goal applies to healthy, conflict-free operation. Outbound delivery is measured from the close of the required debounce window, and first imports and recovery runs are tracked separately.
- Beta target is 5 January 2027 and general availability target is 16 March 2027 for release 1.14. An independently testable setup target of 90% is assumed for the beta.
