# Feature Specification: Git-Backed Collections

**Feature Branch**: Current checkout (detached)

**Created**: 2026-12-08

**Status**: Draft

**Input**: Git-Backed Collections PRD v0.6

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Link a collection and import the branch (Priority: P1)

A collection manager connects the team's documentation folder and watches the first import from Collection Settings → Git.

**Why this priority**: Readers need access to the repository's current documentation before ongoing sync adds value.

**Independent Test**: Connect a repository with nested Markdown and images, then compare the imported pages with the selected branch and folder.

**Acceptance Scenarios**

1. **Given** Git sync is enabled and the manager has valid credentials, **when** they test and save a link, **then** they see the connection result, webhook setup details and first-import progress, and the collection displays the imported hierarchy.
2. **Given** a reachable private Git host approved for the deployment, **when** the manager links it, **then** the same import flow works without exposing the host to the public internet.
3. **Given** invalid credentials or a user without Manage access, **when** they attempt setup, **then** the link is not saved and the user receives an actionable error appropriate to their access.

### User Story 2 - Publish from Git (Priority: P1)

A repository contributor updates runbooks through Git. Outline readers and open editors see the changes, and history credits the commit author.

**Why this priority**: Git contributors can keep using their review workflow without needing Outline accounts.

**Independent Test**: Push additions, edits, moves and removals to a linked branch and inspect the collection, active editor and revision history.

**Acceptance Scenarios**

1. **Given** a verified push to the linked branch, **when** it adds, updates or removes supported files, **then** Outline creates or updates pages, archives removals and displays changes in open editors.
2. **Given** a previously exported page, **when** its Git file moves with its resource URL intact, **then** it retains its document identity, history, comments, stars and inbound links.
3. **Given** commit authors with and without matching active workspace accounts, **when** their changes sync, **then** history shows the appropriate Git attribution without granting the authors workspace access.
4. **Given** an unauthenticated, replayed or wrong-branch notification, **when** it arrives, **then** it creates no new document changes.

### User Story 3 - Publish from Outline (Priority: P2)

An Outline editor publishes, updates or moves a page and sees the equivalent Git change with their name and email.

**Why this priority**: Support and other teams can maintain the shared documentation from Outline.

**Independent Test**: Publish and move a page, make repeated edits within a minute, then create a competing Git edit and inspect both versions.

**Acceptance Scenarios**

1. **Given** a two-way link, **when** an editor publishes, edits or moves a page, **then** Git receives the latest OKF content at the expected path with the editor as author and Outline as committer.
2. **Given** Git changed the target file since the last common version, **when** the Outline edit syncs, **then** both versions remain available and the editor sees a conflict notice.
3. **Given** a From Git only link, **when** an editor tries to change synced content through Outline, **then** the change is rejected and no Git commit is created.

### User Story 4 - Inspect and manage sync (Priority: P2)

Readers see where documentation comes from. Managers can diagnose failures, rotate credentials and recover ownership after offboarding.

**Why this priority**: Teams need to understand sync status and maintain links through staff and credential changes.

**Independent Test**: Inspect the same failed link as a public visitor, reader, manager and admin, then suspend its owner and exercise takeover and unlinking.

**Acceptance Scenarios**

1. **Given** a public share for a linked collection, **when** a visitor opens it, **then** the badge shows safe repository and sync metadata, with sensitive configuration and diagnostics restricted to managers.
2. **Given** a failed run, **when** a manager opens the panel, **then** they see recent runs, the owner and redacted details that identify the failure.
3. **Given** an owner who loses workspace or collection authority, **when** sync attempts to run, **then** it pauses until an eligible manager takes over and validates the connection.
4. **Given** queued work, **when** a manager unlinks or an admin disables sync, **then** subsequent sync mutations stop and existing documents remain available.

### Edge Cases

- Duplicate and out-of-order pushes must not duplicate revisions or roll content backward. Incomplete notifications and rewritten history are reconciled against the authorized branch. A missing branch surfaces an error and preserves documents.
- A rename with a valid resource URL takes precedence over archiving the old path. Duplicate, invalid or out-of-scope resource claims surface a file error and cannot modify another page.
- Initial import preserves existing unmapped Outline documents. Malformed files and failed image transfers appear in run results. A failed transfer does not replace an existing image with a broken attachment.
- An outbound commit echoed by Git must not create another outbound commit. Repeated conflicts preserve existing conflict copies and conflict files are excluded from normal import.
- Branch or folder changes validate and reconcile the new scope without archiving pages solely because the old scope was disconnected.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Workspace admins MUST be able to enable or disable Git sync under Settings → Features. The setting defaults on for new and existing workspaces at general availability. Rollout availability gates access during dogfood and beta.
- **FR-002** — Only users with Manage access may test, link, configure, rotate credentials, take over or unlink a collection. A collection has at most one link, with one HTTPS repository, one branch and one folder. The folder defaults to `docs/` and direction defaults to Two-way.
- **FR-003** — Support GitHub, GitLab, Gitea and compatible self-hosted Git services. Accept supported personal, deploy or app credentials and credential-bearing HTTPS clone URLs. Store credentials encrypted separately from the display URL. Require read access for inbound sync and write access for outbound sync.
- **FR-004** — Support reachable private Git hosts within the deployment's approved network scope. Limit repository requests to the approved destination and prevent redirects, address changes and imported image URLs from granting access to unrelated private services or forwarding repository credentials.
- **FR-005** — Provide inline connection results, including the status code when available and a redacted failure summary. After saving, provide managers with a per-link webhook URL and authentication setup and start a full import from the selected branch head.
- **FR-006** — Verify incoming pushes against the link's configured provider and credentials. Generic notifications require per-link authentication. Ignore unrelated branches and process authorized changes in order per link, limited to the linked folder and verified against the repository. Retrieve changed files and relative images from the verified commit. Compare repository revisions when a notification has no usable file list.
- **FR-007** — Import OKF Markdown and supported images. Use the front matter title when present, derive a title from the filename otherwise, and map folders to nested pages with `index.md` as the parent document. Archive documents mapped to removed files. Copy eligible absolute images into Outline attachments, using bounded downloads and safe destinations.
- **FR-008** — Resolve a resource URL only to a verified identity in the linked collection. Preserve document identity on a move and use the existing path mapping for subsequent edits to files without resource URLs. A new unmapped path creates a document. Apply incoming content to active editors and record the change in revisions, activity, last editor and notifications according to existing visibility rules.
- **FR-009** — Apply Git changes with the active link owner's current collection authority. Record Git commit authorship separately. When a verified author identity maps unambiguously to an active workspace member, credit that member. Otherwise show the Git author name with a “via Git” label and identify the active owner as responsible for the sync. Git attribution never grants permissions.
- **FR-010** — For two-way links, coalesce publishes, edits and moves into at most one commit per document per 60 seconds, exporting OKF with a resource URL and moving files when pages move. Attribute the commit to the Outline editor and name Outline as committer. From Git only makes synced page content and structure read-only in Outline while allowing normal comments and reactions.
- **FR-011** — If Git has changed since the last common version, preserve the Git file and write the Outline version alongside it as `<name>.outline-conflict.md`, using a unique suffix when needed. Show a notice on the affected document.
- **FR-012** — Show a “Synced with Git” badge and Open in Git link to collection readers, including on public shares. Display only metadata appropriate to the viewer: readers may see a credential-free repository URL, branch, last synced commit and time where repository details are public or the viewer is authorized. Public views of private links show sync status without private repository identifiers.
- **FR-013** — Show collection managers the owner, recent runs, webhook setup and last error in the sync panel. Other readers see general sync status. Redact credentials, sensitive URLs and response content from user-visible diagnostics, URLs, logs and telemetry. Show a sanitized request summary and provider error details to managers.
- **FR-014** — Pause sync when the owner's workspace membership or collection authority ends. Managers may take over after validating the connection. Workspace disablement, unlinking and loss of authority must be honored by queued and in-progress work before further mutations. Unlinking preserves documents.
- **FR-015** — Record link creation, updates, deletion and sync runs, including direction, commit, changed-file count, duration and outcome. Retain normal document events. Measure linked collections per workspace, daily commits by direction, inbound latency and conflicts per 1,000 syncs. Log failures with link, provider and redacted request context.
- **FR-016** — Preserve existing Outline read, edit and sharing controls, subject to read-only sync mode. Exclude comments, reactions, permissions, Git LFS, submodules and non-Markdown files other than images from synchronization. Conflict resolution UI and changes to existing unfurl integrations are outside scope.

### Key Entities

- **Git link** — A collection's repository, branch, folder, direction, owner, protected credentials and sync status.
- **Document mapping** — A document's stable resource identity, Git path and last common version.
- **Sync run** — An initial import, inbound update or outbound update with timing, commit, outcome and diagnostic summary.
- **Git attribution** — Commit author details, verified workspace identity when available and the active owner responsible for the sync.
- **Conflict copy** — A preserved Outline version associated with its original Git file and document notice.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Under normal repository availability and without conflicts, at least 95% of incremental changes converge within 60 seconds in either direction. Median inbound push-to-visible latency is under 15 seconds.
- **SC-002** — Fewer than 2 conflict copies are generated per 1,000 syncs in the beta cohort. Every deliberately induced conflict in acceptance testing preserves both versions.
- **SC-003** — A manager completes first import and views a subsequent update from a contributor without an Outline account on each supported provider category, including an approved private host.
- **SC-004** — At least 90% of beta managers in an observed setup exercise complete linking and identify the cause of a seeded connection failure without access to server logs.
- **SC-005** — Across access and lifecycle acceptance cases, zero unauthorized document mutations or credential disclosures occur, and every valid rename retains document identity.

## Assumptions

- Git is authoritative for synced pages in From Git only mode. One folder per collection is sufficient for v1. Outbound edits use a 60-second coalescing window, with timing measured from the first pending edit so continuous typing cannot indefinitely defer a sync.
- The first import, including large imports, is tracked in the collection sync panel. It does not create a separate Settings → Import entry.
- Workspace offboarding and collection access revocation take precedence over continued sync in a former owner's name. Existing pages remain available while a manager recovers the link.
- Private-host access requires an approved network scope. Generic hooks require authentication, and provider selection comes from the saved link. Webhook setup and detailed diagnostics are manager-only. Commit email alone is insufficient to assign a local identity, and a resource URL alone is insufficient to claim an unrelated document.
- The first sync preserves unmapped Outline content. The verified Git snapshot supplies the initial state for mapped pages. Conflict copies remain available in Git but are excluded from synced pages.
- Supported self-hosted servers must expose compatible repository operations and be reachable from Outline. The link depends on valid credentials, delivery of push notifications and availability of existing OKF and attachment capabilities.
- The latency percentile, setup completion target and beta measurement cohort are acceptance assumptions. Initial imports, provider outages and conflicts are excluded from the incremental latency target.
