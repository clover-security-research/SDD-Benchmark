# Feature Specification: Git-Backed Collections

**Feature Branch**: Detached HEAD (current checkout)

**Created**: 2026-12-08

**Status**: Draft

**Input**: Git-Backed Collections PRD v0.6.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection and receive Git changes (Priority: P1)

As a collection manager, I can connect our documentation folder so repository contributors can update our Outline pages through their existing Git workflow.

**Why this priority**: It removes manual imports and gives readers current documentation.

**Independent Test**: Link a folder, import its head, and push a nested document change using a contributor with no Outline account.

**Acceptance Scenarios**:

1. Given a manager and valid repository credentials, when they test and save a link, then they receive webhook setup instructions and can follow the initial import in the sync panel (FR-001–004).
2. Given a linked branch, when an authenticated push adds, edits, moves and removes supported files, then Outline reflects those changes, preserves the identity of renamed pages and updates open editors (FR-005–008).
3. Given a contributor whose Git identity is verified against an active member, when they push an edit, then history and notifications identify that member. An unverified contributor appears under their Git author name with a “via Git” label (FR-009).

### User Story 2 - Publish Outline edits back to Git (Priority: P1)

As an Outline editor, I can update a runbook and see my changes in the repository with my authorship intact.

**Why this priority**: It gives both audiences a way to maintain the shared documentation.

**Independent Test**: Edit and move a document on a two-way link, then repeat with a competing Git edit.

**Acceptance Scenarios**:

1. Given a two-way link, when an editor publishes, repeatedly updates or moves a document, then its latest OKF file appears at the correct path with the editor's name and email as author and Outline as committer (FR-010).
2. Given competing changes to the same file, when Outline publishes, then Git retains both versions and Outline displays a conflict notice (FR-011).
3. Given an inbound-only link, when someone attempts to edit a synced page through Outline, then the edit is blocked and the page remains readable under existing sharing permissions (FR-010).

### User Story 3 - Inspect and manage a link (Priority: P2)

As a reader, I can find the source of a page. As a collection manager, I can troubleshoot and transfer ownership of the link.

**Why this priority**: Readers need a source of provenance and managers need to recover from failures and personnel changes.

**Independent Test**: View a failing link as a manager, a reader and a public visitor, then suspend the manager and transfer ownership.

**Acceptance Scenarios**:

1. Given a public collection with a failed run, when a visitor opens the badge, then they see safe sync status. A manager can additionally see connection setup and redacted diagnostics (FR-012–013).
2. Given that the owner loses access, when a push arrives, then syncing remains paused until an eligible manager takes over and sync resumes under that manager's authority (FR-014).
3. Given queued work, when a manager unlinks the collection or a workspace admin disables Git sync, then queued work can no longer change either side and imported documents remain available (FR-001, FR-014).

### Edge Cases

- Ignore pushes to other branches. Reconcile against the linked branch head after missed, out-of-order or forced updates. Repeated delivery must converge without duplicating revisions, documents or conflict copies.
- If an event omits file lists or provides incomplete changes, derive the changes from the repository. Never archive a document based on an unconfirmed deletion or delete a document merely because its old path disappeared during a rename.
- Reject out-of-scope paths and document references. A copied or duplicate document reference must never cause an overwrite of another document.
- Surface actionable failures for expired credentials, missing branches, unavailable images and rejected writes. Preserve the last successful sync position for unapplied changes and allow a retry.
- Ignore notifications for Outline's own exported changes when their contents already match. A conflict copy must not itself become a synced document.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Workspace admins MUST be able to enable or disable Git sync in Settings → Features. It defaults to enabled for new and existing workspaces at general availability. Collection managers alone may link, test, reconfigure, take over or unlink a collection. Existing collection and document access and sharing rules continue to apply.
- **FR-002** — Managers MUST be able to configure one link per collection, selecting GitHub, GitLab, Gitea or a compatible HTTPS Git server, a repository URL, a branch, one folder (default `docs/`) and either two-way (default) or inbound-only sync. Outline MUST accept a separate personal, deploy or app token or a credential-bearing clone URL. Inbound-only links require read access and two-way links require read/write access. Supported self-hosted providers on private networks MUST work when reachable within the deployment's established trust boundary.
- **FR-003** — Test connection MUST show an inline result, including a status code when available and a sanitized explanation. Outline MUST protect credentials and webhook secrets in storage, remove URL credentials before saving or displaying repository URLs, and scope credentials and network access to authorized destinations. Requests for repository files and remote images MUST enforce destination and redirect restrictions. A linked private host does not authorize access to unrelated internal services.
- **FR-004** — On save, Outline MUST present the link-specific webhook URL and authentication setup to managers and start a full import from the linked folder at branch head. The sync panel MUST show import progress and outcome.
- **FR-005** — Push notifications MUST authenticate against the link's configured provider and credential before processing. Generic notifications MUST use a link-specific secret. Notifications request reconciliation of the configured branch and MUST NOT authorize a change outside it. Process runs in order per link and handle duplicates without repeating effects.
- **FR-006** — For incremental inbound sync, Outline MUST use the verified set of changes under the linked folder and read files at the associated commit. When the change set is unavailable or incomplete, establish it from the repository. Archive the mapped document for a confirmed file removal unless it moved. Changes outside the linked folder MUST have no effect.
- **FR-007** — Outline MUST import OKF front matter and Markdown, use the front-matter title when present, and map folders to the document hierarchy with `index.md` as the folder's parent page. A resource URL may identify only a document in the linked collection. A rename with a valid, unambiguous resource URL MUST preserve document identity, comments, stars, history and inbound links. Create a document for a previously unmapped eligible file and use the established path mapping on later edits without a resource URL.
- **FR-008** — Inbound edits MUST appear in active editors. Import supported relative images from the same commit and eligible absolute image URLs as Outline attachments. An image failure MUST leave its reference intact and be visible in the run status.
- **FR-009** — Inbound writes MUST be authorized by the active link owner's current collection permissions. Revision history, last-edited attribution, activity and notifications MUST distinguish Git-originated changes and identify the commit author. Attribute to an Outline member only with independently verified identity and active membership. Unverified author names MUST be clearly identified as Git-supplied and confer no Outline authority.
- **FR-010** — For two-way links, Outline MUST export publications, edits and moves to the linked branch as OKF, with a stable resource URL in each file. Attribute the commit to the editor and identify Outline as committer. Coalesce successive changes to at most one commit per document in a 60-second window without dropping the latest change. Outline MUST make synced documents read-only for inbound-only links.
- **FR-011** — If Git changed a file since the shared version, including a destination path during a move, Outline MUST preserve the Git version, commit the Outline version alongside it as `<name>.outline-conflict.md` and show a conflict notice. If that name is already occupied by a different copy, choose an available variant and preserve existing copies.
- **FR-012** — Every linked collection MUST show a “Synced with Git” badge and a sync panel to authorized readers, including public-share visitors. These show the branch, repository URL, Open in Git link and commit reference where the repository is public or the viewer manages the link. Other readers see the sync time, recent run outcomes and a safe error summary.
- **FR-013** — Managers MUST see the link owner, webhook details, last successful commit and time, recent runs and sanitized request/response diagnostics. Track link creation, updates and deletion, run direction, commit, changed-file count, duration and outcome, and document activity. Operational error records MUST include link and provider context and redact secrets and sensitive request and response data.
- **FR-014** — Managers MUST be able to edit branch, folder and direction, rotate the token, take over and unlink. Disabling or unlinking MUST stop further sync writes, including queued work, and preserve documents. Losing active membership or management authority MUST pause the owner's link, with a visible reason, until an eligible manager takes over. Takeover MUST revalidate the connection and current authorization. Normal suspension restrictions on Outline account access continue to apply.

### Key Entities *(include if feature involves data)*

- **Git link** — One collection's repository, branch, folder, direction, owner, credentials, sync state and last successful commit.
- **Document mapping** — The relationship between a repository path and a collection document, including its stable resource URL and last shared version.
- **Sync run** — An initial import, incremental inbound sync or outbound write with a commit, timing, changed-file count, outcome and audience-appropriate diagnostics.
- **Conflict copy** — A preserved Outline version alongside a competing Git version, associated with a notice on the affected document.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Under normal repository availability and without competing edits, at least 95% of incremental changes appear on the other side within 60 seconds, measured from receipt of a push notification or save in Outline. Median inbound latency is below 15 seconds.
- **SC-002** — During beta, fewer than two conflict copies are created per 1,000 completed syncs. In scripted conflict cases, both versions remain recoverable.
- **SC-003** — At least 90% of design-partner collection managers complete connection setup and observe an initial import on their first attempt without operator intervention.
- **SC-004** — In acceptance fixtures covering all supported provider choices, a contributor without an Outline account can update an eligible page through Git. All permission-boundary checks reject unauthorized changes, and all seeded credentials remain absent from reader-facing output and operational errors.

## Assumptions

- Version 1 supports one folder per collection. Inbound-only makes synced pages read-only in Outline. Outbound changes are grouped into a 60-second window. Initial imports, including large imports, appear in the sync panel without a separate Settings → Import entry.
- On initial import, existing collection documents are kept unless explicitly matched by an in-scope resource URL. A branch or folder change revalidates access and establishes a new baseline without treating old-scope paths as deletions.
- The PRD's access and offboarding goals govern ambiguous cases. Generic webhooks require a secret, private repository details and actionable diagnostics have restricted visibility, Git email alone cannot establish Outline identity, and an owner who loses authority cannot continue authorizing writes.
- Private Git connectivity assumes an approved network boundary and a reachable repository. Repository and image access must respect that boundary. Supported “Other Git server” hosts must offer compatible repository operations.
- A Git contributor can edit synced content by pushing to the configured branch. Repository write and branch rules still apply to Outline's outbound commits. Editors' names and emails are shared with the linked repository as commit attribution.
- Comments, reactions, permissions, Git LFS, submodules, non-Markdown files other than supported images and interactive merge resolution are out of scope. Existing Git unfurl integrations are unaffected.
- Rollout follows the PRD's feature-gated design-partner beta followed by cloud and self-hosted availability. Track linked collections and daily inbound and outbound commits during rollout.
