# Feature Specification: Git-Backed Collections

**Feature Branch**: Detached checkout

**Created**: 2026-12-23

**Status**: Draft

**Input**: Git-Backed Collections PRD v0.6, targeting Outline 1.14.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bring runbooks into Outline (Priority: P1)

Priya manages a collection. She wants support staff to read the runbooks her engineers maintain alongside their code.

**Why this priority**: A first import replaces the manual copy even before anyone edits a page.

**Independent Test**: Link a collection to a private GitLab branch containing a nested runbook and an image. Open the runbook as a collection reader.

**Acceptance Scenarios**

1. **Given** Priya has Manage access, **when** she tests a deploy-token clone URL, **then** she sees whether the requested direction is supported. An invalid credential yields an inline status and sanitized response detail.
2. **Given** a successful connection, **when** she saves it, **then** she receives webhook setup details and readers see the branch head’s runbook, title, parent and image.
3. **Given** a reader without Manage access, **when** they try to test or change a connection, **then** Outline denies the action.

### User Story 2 - Publish a reviewed Git change (Priority: P1)

Marco can push to the linked branch. His merged changes reach readers and people with the page open, even if he has no Outline account.

**Why this priority**: Readers need the reviewed version during incidents.

**Independent Test**: Push an edit, a rename and a deletion to a linked branch and inspect collection content and history.

**Acceptance Scenarios**

1. **Given** a page with comments and inbound links, **when** Marco moves its file retaining its resource URL, **then** the same page appears at its new location with history, comments, stars and links intact.
2. **Given** an open page, **when** Marco pushes revised instructions and an image, **then** the editor reflects the instructions live and the image remains readable from Outline.
3. **Given** a removed file, **when** its push lands, **then** its mapped page is archived. A push to another branch leaves the page untouched.

### User Story 3 - Send an Outline edit back to Git (Priority: P1)

Sam publishes and edits runbooks in Outline. Engineers can find his changes and authorship in the repository.

**Why this priority**: Two-way editing closes the loop for colleagues who work in Outline.

**Independent Test**: Publish a page, edit it several times, move it, and compare its file and commit history with the page.

**Acceptance Scenarios**

1. **Given** a two-way link, **when** Sam publishes a page, **then** its file contains its resource URL and Git credits Sam as author and Outline as committer.
2. **Given** a Git edit since the last sync, **when** Sam’s edit reaches Git, **then** the existing file survives, a sibling contains Sam’s version, and the page displays a conflict notice.

### User Story 4 - Understand and manage a link (Priority: P2)

Rui wants to know where to propose a change. Priya needs to diagnose failures and hand ownership to another manager.

**Why this priority**: Visible provenance and recoverable failures keep the integration usable after setup.

**Independent Test**: Inspect a failed run through a public collection share, take over the link as a manager, then unlink during pending work.

**Acceptance Scenarios**

1. **Given** a shared linked collection, **when** Rui opens its badge, **then** he sees the source, sync history, webhook address and sanitized failure details.
2. **Given** an offboarded owner, **when** a manager takes over, **then** the panel identifies the new owner and subsequent runs reflect the transfer.
3. **Given** pending work, **when** the manager unlinks, **then** further sync writes stop and existing pages remain accessible under their collection permissions.

### Edge Cases

- Redelivery, retries and notifications for Outline’s own commits must converge without duplicate pages, revisions or echo commits. A failed run must retain the last successful checkpoint.
- For a file touched several times in one push, its final state at the pushed commit determines whether to update or archive. A move retaining identity takes precedence over archiving its old path.
- A resource that points outside the linked collection, duplicate resource claims, and paths escaping the linked folder must produce no changes to the claimed targets. Surface ambiguous mappings for manager review.
- An unsigned generic notification is a prompt to check Git. Confirm branch and changes against the configured repository before changing any page. A missing or incorrect provider credential cannot downgrade a provider delivery to an authoritative generic push.
- A malformed file or unreadable image produces a visible run error identifying the affected path. Retrying after repair preserves already imported page identities.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Workspace admins can toggle Git sync in Settings → Features. At general availability it defaults on for new and existing workspaces. Disabling it suspends setup and transfers, including pending writes, and retains documents and settings.
- **FR-002** Collection managers, including a member managing a collection they created, can link, test, reconfigure, rotate credentials, take over and unlink from Collection → Settings → Git. Each collection links to one HTTPS repository, branch and folder. The default folder is `docs/` and default direction is Two-way.
- **FR-003** Support GitHub, GitLab, Gitea and compatible Other Git servers. Accept personal, deploy or app tokens, including credentials pasted in HTTPS clone URLs. Test read access for From Git only and read/write access for Two-way. Support reachable private company Git hosts without per-host Outline operator configuration.
- **FR-004** Connection tests show the result inline, including status and a safe excerpt of the server response on failure. Saving starts a full import at branch head and supplies a per-link webhook URL and, for the three named providers, a manager-visible webhook secret. Credentials must remain confidential in storage, links, diagnostics and logs.
- **FR-005** Everyone who can view the collection, including public-share visitors, sees “Synced with Git,” a credential-free repository URL, branch, last synced commit and time, and Open in Git. The panel shows owner, recent runs, webhook URL and the latest error with sanitized request and response details. Show pending status before the first successful sync.
- **FR-006** One webhook entry point distinguishes GitHub, GitLab and Gitea event headers and verifies the corresponding signature or token for the configured provider. Support headerless unsigned generic notifications, including before/after-only notifications. Only confirmed pushes to the configured branch may affect the collection.
- **FR-007** Process pushes in order per link. For provider pushes use the reported added, modified and removed paths across the push. For generic notifications derive the changes between confirmed commits. Read added and modified files at the push’s ending commit, archive mapped removals, and ignore out-of-folder changes.
- **FR-008** Import and export Open Knowledge Format (OKF), one Markdown file per document with YAML front matter. Use the title field for the page title and folders for nesting. A folder’s index.md supplies its parent page. Match a valid resource URL within the collection first, then an existing path mapping for a resource-less file, otherwise create a page.
- **FR-009** Apply inbound changes with authority scoped to the link owner’s delegation for this collection. Preserve live editor updates. Copy relative images from the same repository revision and absolute image references into Outline attachments so later source removal does not break imported pages. Repository credentials must stay confined to the configured Git host.
- **FR-010** Attribute each changed page to the author of the commit responsible for its final change. Match member emails exactly, case-insensitively, within the workspace. Show the matched member in revision history, last edited by, activity and notifications. For an unmatched author, credit the link owner and display the commit author’s name with “via Git.” Attribution confers no workspace access.
- **FR-011** On two-way links publish and edit events write OKF with a resource URL, and moving a page relocates its file. Coalesce revisions to at most one outbound commit per document per 60 seconds, including the latest eligible edit. Use the Outline editor’s name and email as author and Outline as committer.
- **FR-012** If the Git file changed independently since the last sync, preserve it and write the Outline version alongside as `<name>.outline-conflict.md`. Display a conflict notice on the page. Preserve earlier unresolved copies if the name already exists.
- **FR-013** Managers can change branch, folder or direction and rotate the token. Take over transfers ownership. Suspension or departure ends the former owner’s personal access immediately, including through keys and connected apps. An existing collection link continues automated sync under its recorded owner until transfer or unlink. Unlink takes effect immediately and retains documents.
- **FR-014** Repository push access authorizes changes only inside the linked collection. Outline read, edit, public sharing and commenting permissions continue to apply. From Git only additionally makes synchronized content read-only in Outline and emits no outbound commits.
- **FR-015** Record link creation, update, deletion and run events under gitSync.created, gitSync.updated, gitSync.deleted and gitSync.run. Record link, commit, changed-file count and duration for runs and ordinary document activity for each affected page. Errors identify the link, provider and sanitized failing request. Report linked collections per workspace, daily inbound and outbound commit counts, push latency and conflict frequency.

### Key Entities

- **Collection link** binds one collection to a repository folder and branch, with provider, direction, owner, protected credentials, webhook address and latest sync status.
- **Document mapping** ties a page’s stable resource URL to its current repository path and last synchronized version.
- **Sync run** records a transfer’s direction, revision, affected files, time and outcome. A conflict copy preserves the Outline version associated with a divergent page.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In healthy, conflict-free steady-state trials, each pushed change and each settled Outline edit appears on the other side within one minute. Median time from push to visible Outline change is under 15 seconds.
- **SC-002** Fewer than two conflict copies are created per 1,000 completed syncs. In every deliberately induced conflict, both versions are recoverable.
- **SC-003** A manager on each supported provider completes setup and imports a nested page without operator intervention, including a reachable private host. A contributor without an Outline account can publish a change that a permitted reader sees.
- **SC-004** Every tested rename retaining a resource preserves page identity and history. Every matched and unmatched author case shows the expected credit. Public and member views disclose zero tokens or webhook secrets.
- **SC-005** In offboarding and unlink trials, former owners retain zero personal workspace access, and zero pending syncs write after unlink.

## Assumptions

- From Git only protects mapped content against local edits, moves and deletion. Existing permissions govern comments and unrelated local pages. One folder per collection and a fixed 60-second coalescing window apply in v1. The last editor in a coalesced group receives Git credit.
- Show the initial import, including large imports, in Settings → Import as well as the collection panel. Report its progress separately from steady-state latency.
- Initial import preserves unrelated local pages. Files without a title use their filename stem. A folder lacking an index receives a parent named for the folder. Configuration changes reconcile against the newly selected head and invalidate work for the prior settings.
- The PRD requires both continued link operation and immediate personal offboarding. Treat the existing link as a collection-scoped delegation. Its recorded owner is historical attribution after departure. Continued repository access depends on the repository credential remaining valid.
- Public diagnostics show only collection-safe details. Pasted credentials are separated from the displayed repository address. Generic hooks depend on independent confirmation from Git. Private hosting assumes network reachability and a trusted HTTPS connection from Outline.
- Dependencies include compatible Git hosting with file, change and commit access as applicable, webhook delivery, OKF interchange, attachment storage, and existing Outline collaboration and collection access controls.
- Scope excludes syncing comments, reactions or permissions, a conflict resolution interface, Git LFS, submodules and non-Markdown content other than images. Existing provider unfurls retain their current behavior.
- Rollout follows internal GitHub dogfooding, a January 5 design-partner beta behind the gitSync flag, and targeted cloud and self-hosted 1.14 general availability on March 16, 2027.
