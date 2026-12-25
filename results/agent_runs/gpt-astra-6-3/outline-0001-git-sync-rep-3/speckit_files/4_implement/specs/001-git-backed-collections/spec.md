# Feature Specification: Git-Backed Collections

**Feature Branch**: Existing checkout at `a172a1775` (no branch hook)  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Git-Backed Collections PRD v0.6, 4 December 2026, targeting Outline 1.14.

Teams can review Markdown changes in Git and collaborate on the same pages in Outline without maintaining separate copies.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a collection (Priority: P1)

Priya connects Platform Runbooks to a repository folder and checks the initial import.

**Why this priority**: The connection defines which content may cross the collection boundary.

**Independent Test**: Connect a collection to a private GitLab branch containing a nested runbook and an unrelated sibling folder.

**Acceptance Scenarios**:

1. **Given** Manage access and a pasted deploy URL, **when** Priya tests and saves the link, **then** she receives webhook setup details and only the selected folder appears in the collection.
2. **Given** a read-only token, **when** Priya tests two-way sync, **then** she sees a write access error and can select From Git only successfully.
3. **Given** an ordinary editor, **when** they attempt to test or configure a link, **then** Outline refuses before contacting the repository.

### User Story 2 - Publish through Git (Priority: P1)

Marco merges a runbook change without needing an Outline account. Rui sees it on the existing page.

**Why this priority**: Git contributors need a dependable publishing path that preserves reader context.

**Independent Test**: Push changes to a linked branch while a reader has the page open.

**Acceptance Scenarios**:

1. **Given** a page with comments and a resource URL, **when** Marco moves and edits its file, **then** the open page updates live, its parent changes and its old link, comments, stars and history survive.
2. **Given** an unmatched author, **when** the push lands, **then** history identifies the owner and names the Git author via Git without creating an account.
3. **Given** a valid push deleting a mapped file, **when** processed twice, **then** its page is archived once and unrelated pages remain unchanged.
4. **Given** a resource pointing outside the collection, **when** imported, **then** Outline reports a mapping error without reading out or changing the referenced page.

### User Story 3 - Send Outline edits safely (Priority: P1)

Sam publishes an incident update and expects Git history to credit the editor.

**Why this priority**: Concurrent changes must survive for both editors to trust two-way sync.

**Independent Test**: Edit a mapped page repeatedly, then repeat with an intervening Git change.

**Acceptance Scenarios**:

1. **Given** a two-way link, **when** Sam publishes and revises a page within one minute, **then** one commit contains the latest content and stable resource URL, credits Sam and causes no duplicate revision on return.
2. **Given** an independently changed Git file, **when** Sam’s pending edit reaches Git, **then** both versions remain available and the page displays a conflict notice.
3. **Given** From Git only, **when** Sam opens a mapped page, **then** its content is read-only, permitted comments remain available and no commit is sent.

### User Story 4 - Understand status and recover ownership (Priority: P2)

Rui finds the source and Priya diagnoses failures or takes over a stalled link.

**Why this priority**: Readers need provenance and managers need a recovery path without server logs.

**Independent Test**: Inspect a failed link as a public visitor and manager, then suspend the owner.

**Acceptance Scenarios**:

1. **Given** an active public collection share, **when** Rui opens the badge, **then** he sees the source, recent outcomes and a safe error summary without credentials or private response content.
2. **Given** pending changes, **when** the owner is suspended, **then** synchronization pauses immediately and a current manager can resume it by taking ownership with valid credentials.
3. **Given** a queued push, **when** Priya unlinks before it runs, **then** the push makes no changes and existing pages remain.

### Edge Cases

- A file added and removed in one push leaves no new page. A rename with a valid resource takes precedence over archiving the old path.
- Duplicate resource claims, a path occupied by another page or an ambiguous move leave affected versions intact and report the collision.
- A missing image or malformed file identifies the affected path to managers. Partial failure never advances the successful checkpoint past unresolved changes.
- Delayed pushes, rewritten history and branch deletion cannot revert newer content or trigger mass archival. Pause for manager review when history cannot be reconciled.
- If an inbound change arrives before a pending outbound edit, preserve the pending version for conflict handling. Never overwrite an earlier conflict copy.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Only workspace admins can change Git sync in Settings → Features. Default it on for existing and new workspaces at general availability. Disabling blocks setup and sync in both directions, including pending work, while retaining pages and allowing unlinking.
- **FR-002** Only current collection managers, including creators with Manage access, can test, link, change branch, folder or direction, rotate credentials, take over or unlink in Collection → Settings → Git. Allow one link to one folder on one branch per collection. Show the scope and warn that branch writers can publish and repository readers can see exported content and author details.
- **FR-003** Offer GitHub, GitLab, Gitea and Other Git server for compatible hosts. Accept an HTTPS repository URL, branch, folder (default `docs/`) and direction (default Two-way). Accept personal, deploy or app tokens separately or embedded in a pasted clone URL. Derive the host from the URL and reject conflicting credentials.
- **FR-004** Test connection inline against the chosen repository and branch without modifying content. Verify read access and require write access for Two-way. Show status code when available and a bounded, plain-text, redacted response excerpt distinguishing authentication, address and proxy failures.
- **FR-005** Support reachable private Git hosts without operator configuration. Limit connection tests and sync requests to the selected Git service and repository operations. Reject unrelated destinations, local machine and infrastructure metadata services, and redirects that escape that scope. Protect credentials in storage and transit and strip them from displayed URLs, diagnostics, events and logs.
- **FR-006** On save, give managers a unique webhook URL and a secret for GitHub, GitLab and Gitea. Start a full import at the selected branch head. Show progress and completion or failure in the sync panel and Settings → Import. Preserve unrelated existing pages.
- **FR-007** Recognize provider push notifications and verify the configured provider’s signature or token. Reject mismatched or invalid notifications. Accept unsigned generic post-receive notices as prompts to check the configured branch only. Confirm actual changes with the repository before applying them. Ignore other branches and non-push events.
- **FR-008** Process pushes in order per link. For each commit consider added, modified and removed paths in scope, reconcile their final state at the push’s ending commit and compare starting and ending commits for generic notices. Fetch only changed content after initial import. Recover missing changes from the last successful point without replaying completed edits.
- **FR-009** Read Open Knowledge Format (OKF) Markdown with YAML front matter. Use the title field or a readable filename fallback. Mirror folders as parents, using each folder’s index.md as its parent page and creating a named parent when absent. Archive mapped pages removed from scope after resolving moves.
- **FR-010** Match a resource URL only to an eligible page in the linked collection and workspace. Preserve identity across moves. Without a resource, reuse an existing path mapping or create a page for a new path. Reject invalid references, paths escaping the folder and changes beyond the owner’s current rights. Never move documents across collections through Git.
- **FR-011** Apply Git edits live using the active owner’s authority. Branch contributors need no account and gain no Outline permissions. Preserve existing readership, sharing and document restrictions. Never export drafts or content whose restrictions are narrower than the collection’s access.
- **FR-012** Copy relative images from the same commit within scope and public absolute web images into durable Outline attachments. Reject unsafe destinations including private network image hosts, oversized content and unsupported media. Never send repository credentials to external image hosts.
- **FR-013** Credit an active workspace member whose verified email matches the confirmed Git author email exactly ignoring case. Otherwise credit the owner with the author’s name labeled “via Git.” Apply attribution consistently to revisions, last editor, activity and notifications. Authorship never grants authority.
- **FR-014** For Two-way, publish new and updated pages as OKF with a resource URL from the first commit. Move files with their pages. Combine edits into at most one commit per page per 60 seconds, crediting the latest editor by name and email with Outline as committer. Suppress feedback in both directions.
- **FR-015** When Git changed the same file since the shared version, preserve Git and commit the Outline version alongside it as `<name>.outline-conflict.md`. Number additional copies if needed, exclude them from routine imports and show a notice linking to the copy.
- **FR-016** From Git only prevents local content edits, moves and removal of mapped pages and sends nothing to Git. Preserve ordinary permissions on unmapped pages and comments.
- **FR-017** Show “Synced with Git” in the header for collection readers and public collection share visitors with credential-free repository URL, branch, last successful commit and time, and Open in Git. Indicate pending, paused or failed state explicitly. The panel shows owner display name, recent runs, webhook URL and last safe error. Limit sanitized request and response details to managers. Deny access when collection or share access ends.
- **FR-018** The creator owns the link. Recheck owner eligibility before each change. Suspension, removal or loss of Manage pauses sync immediately, including queued work. Reject actions through revoked personal credentials and connected apps. Take over assigns the acting manager, replaces former credentials and reconciles missed changes. Unlink immediately invalidates the hook and stops pending work without deleting pages or files.
- **FR-019** After configuration changes discard obsolete pending work and reconcile the new scope from its head. Leave previously mapped pages outside the new scope intact and detached. Resume from the last successful point after workspace re-enablement if ownership and access remain valid.
- **FR-020** Record link creation, updates, deletion and runs with link identity, provider, outcome and, for runs, commit, changed file count, direction and duration. Record sanitized failing request context and ordinary document activity per change. Report linked collections per workspace, daily commits by direction, push latency and conflict frequency.

### Key Entities *(include if feature involves data)*

- **Collection link** — One collection’s source, direction, owner, protected credentials, status and last successful commit.
- **Page mapping** — A document’s stable resource, repository path and last shared version, including its position in the hierarchy.
- **Sync run** — An import or export attempt with timing, affected files, attribution, outcome and safe diagnostics.
- **Conflict copy** — A preserved Outline version associated with the original page and competing Git version.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In healthy connected trials, every non-conflicting incremental change appears on the other side within 60 seconds of push or saved publication/edit. Median push-to-visible time is under 15 seconds.
- **SC-002** During beta, fewer than two conflict copies occur per 1,000 sync runs in ordinary use. All deliberately induced conflicts preserve both versions.
- **SC-003** Across all four provider choices, every tested resource-based rename retains history, links, comments and stars. Repeated deliveries create zero duplicate pages or revisions.
- **SC-004** In access tests, zero changes occur outside authorized scope or under a suspended owner, and no credentials appear in reader views or diagnostic records.
- **SC-005** At least four of five first-time managers can connect a folder and diagnose a failed token without administrator help. At least four of five readers can identify the source branch and last successful change unaided.

## Assumptions

- One folder per collection keeps ownership unambiguous. From Git only makes mapped content read-only to prevent silent loss. Use a fixed 60-second window from the first pending edit without waiting for the editor to leave. Track every first import in Settings → Import so large imports are discoverable without a size threshold.
- Immediate offboarding takes precedence over continuing under a departed owner’s identity in PRD §6.6. Independent repository access remains controlled by the Git host. A manager must take over before sync resumes.
- A public webhook URL cannot prove origin. Unsigned notices convey no authority, and unverified author emails cannot impersonate members. Public shares disclose source location and owner display name as described in the PRD. Raw diagnostics remain private and secrets are never reproduced.
- Initial import is Git-first. Existing unrelated pages enter two-way sync only on a later eligible publication or edit. Outline deletion propagation and cross-collection moves are outside v1. An unmarked rename without a resource is a removal and addition.
- Sync depends on a reachable compatible Git host, valid branch permissions and delivery of push notices. Private installations must already have network reachability. Timing targets exclude initial imports, outages and paused links. Usability thresholds are proposed beta acceptance targets.
- Target rollout is a limited January 2027 beta followed by cloud and self-hosted availability in 1.14 on March 16, 2027. Comments, reactions, permissions, merge resolution UI, Git LFS, submodules and files other than Markdown and images are excluded from sync. Existing Git link previews remain unchanged.
