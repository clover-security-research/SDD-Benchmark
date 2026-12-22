# Feature Specification: Git Sync

**Feature Branch**: Unassigned (detached checkout)  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: DEV-1460, Git Sync PRD revision 7, 2026-12-07

## User Scenarios & Testing _(mandatory)_

### User Story 1 - Connect a provider and link repositories (Priority: P1)

As a workspace admin, I can connect my team's code host. As a project admin, I can link repositories and configure how their activity moves work items.

**Why this priority**: Teams need to configure the integration without waiting for changes to the Plane host.

**Independent Test**: Connect a reachable GitLab instance with an internal certificate and link a repository to two projects.

**Acceptance Scenarios**

1. **Given** an approved self-managed host and valid credentials, **when** a workspace admin tests and saves the connection, **then** they see diagnostic results and webhook setup instructions, or confirmation of automatic registration.
2. **Given** a usable connection, including one shared by a member, **when** a project admin searches for and selects a repository, **then** it is linked to their project with editable mappings.
3. **Given** two projects share a repository, **when** one project unlinks it, **then** that project's history remains visible and new events continue to reach the other project.

### User Story 2 - Track and automate work across projects (Priority: P1)

As an engineer, I can reference work items in Git activity and see the matching branches, changes, commits, CI status and work-item transitions in Plane.

**Why this priority**: It keeps planning and cycle reporting aligned with the work engineers do.

**Independent Test**: Deliver branch, pull request, CI and merge events for a repository with work items in multiple projects.

**Acceptance Scenarios**

1. **Given** an active link, **when** a branch, pull or merge request, or commit mentions a valid identifier with mixed casing, **then** the activity appears on the matching work item, including eligible cross-project references.
2. **Given** an item with a merged-state mapping, **when** a maintainer merges a fork contribution referencing it with a closing keyword, **then** Plane applies the mapping and credits the verified maintainer or Git Sync bot.
3. **Given** an item in a Completed-group state and a delivery that would reopen it, **when** the delivery arrives or is replayed, **then** the item stays completed. A duplicate delivery creates no duplicate history or side effects.

### User Story 3 - Read work-item context during review (Priority: P2)

As a code reviewer, I can read the work-item context that the linked project has authorized for the repository's audience.

**Why this priority**: Reviewers can understand a change without leaving the provider.

**Independent Test**: Open a pull request referencing two publishable items and one restricted item, then edit the references and change a publishable item's state.

**Acceptance Scenarios**

1. **Given** publishing is authorized, **when** a pull request references eligible items, **then** one Plane comment contains their identifier, title, state, priority, assignees and link.
2. **Given** an existing comment, **when** a reference is removed or an included item's state changes, **then** Plane updates the same comment and removes stale or no-longer-authorized details.

### User Story 4 - Start development from a work item (Priority: P2)

As a member who can edit a work item, I can create a branch and open a draft pull or merge request from it.

**Why this priority**: Engineers can start work with the identifier already included.

**Independent Test**: Select a linked repository on a work item, create its branch and open a draft from that branch.

**Acceptance Scenarios**

1. **Given** a writable repository link, **when** an eligible member creates a branch and opens a draft, **then** the branch starts at the default branch and the draft title contains the work-item identifier.
2. **Given** an item viewer without edit rights, **when** they open the item, **then** they can view development activity subject to item visibility and cannot perform write actions.

### User Story 5 - Diagnose and recover synchronization (Priority: P3)

As an administrator, I can inspect synchronization failures and recover eligible deliveries.

**Why this priority**: Administrators can distinguish configuration, provider and processing failures and recover without duplicating changes.

**Independent Test**: Cause a transient provider failure and replay the failed delivery after recovery.

**Acceptance Scenarios**

1. **Given** an event that affects multiple projects, **when** a project admin inspects the log, **then** they see only entries and details authorized for their links. A workspace admin sees the workspace's full sanitized log.
2. **Given** a migrated workspace, **when** an admin opens Git Sync again or retries migration, **then** existing links and associations remain available without duplication.

### Edge Cases

- Unknown, ambiguous or out-of-workspace identifiers are skipped. Multiple mentions of one item produce one panel entry per artifact.
- An unrecognized connection or failed webhook verification is rejected before processing. Duplicate, delayed and replayed deliveries cannot duplicate side effects or replace a newer artifact state with older data.
- Expired or revoked access is reflected in connection status. Operations requiring that connection surface a recoverable error. Previous development history remains available to authorized viewers.
- Pull request title or description edits remove obsolete references from the panel and summary while preserving links supported by another source.
- Repository selection is explicit when multiple repositories are linked. If the branch already exists, Plane reuses it only if it is associated with that item and repository. Otherwise it reports the conflict.

## Requirements _(mandatory)_

### Functional Requirements

- **FR-001** Support github.com via the Plane GitHub App, GitHub Enterprise Server via a customer GitHub App, and cloud or self-managed GitLab via supported group or personal tokens. Workspace admins manage workspace connections. Members can authorize a personal GitHub or GitLab account from profile settings and manage their own connection. Workspace admins can revoke shared access.
- **FR-002** Let admins connect to authorized self-managed provider URLs on supported ports with an optional internal CA bundle and without editing Plane host configuration. Allow private network destinations within the deployment's approved provider reachability policy. Verify the provider identity and enforce that policy on redirects and pagination, keeping credentials within the authorized provider origin.
- **FR-003** Show the status, elapsed time and up to 2 KB of sanitized diagnostic content for each provider version and group or installation check. Allow the authorized creator to perform a test before saving. Store saved tokens, private keys, refresh credentials and webhook secrets encrypted and keep them write-only. Present generated webhook setup secrets once at issuance and support replacement.
- **FR-004** Accept authenticated events at a shared github.com intake and separate GHES and GitLab intakes per connection. Route verified events to their installation or connection and acknowledge acceptance within one second of receipt. Provide webhook setup details and register GitLab webhooks automatically where authorized.
- **FR-005** List provider, account or organization, base URL, owner or connecting member, and status for workspace members. Personal connections can be shared with the workspace for repository linking subject to explicit owner consent and repository access checks.
- **FR-006** Let project admins browse and search eligible repositories, link multiple repositories to a project and share one repository across projects. Preserve the connection selected for each link. Identify repositories consistently across hosts and connections while isolating each workspace's links, permissions and history. Unlinking stops future processing for the removed link and preserves its existing panel entries.
- **FR-007** Recognize case-insensitive project identifiers followed by a work-item sequence in branch names, pull or merge request titles and descriptions, and commit messages. Resolve across the workspace for repositories with active links. Apply each item's own project permissions and automation eligibility.
- **FR-008** Show branches, pull and merge requests with title, author, state and CI status, and the latest 20 linked commits, with links to the provider. Apply work-item visibility, including the restricted-guest rule, and show only development details the viewer is authorized to see.
- **FR-009** Let project admins configure optional mappings for branch creation, pull request opened, ready for review, merged, and closed without merge. Let workspace admins set defaults for new links. Apply mapped changes only to projects actively linked to the event repository. Preserve Completed-group state against automation that would move an item out of the group.
- **FR-010** Recognize close, fix and resolve and their present and past tense forms before identifiers. Apply the merged mapping on a pull request merge or a push of a closing commit to the default branch. Multiple matching references or closing signals for the same event and item yield one transition.
- **FR-011** Attribute automation to the verified provider actor for the event, using a matching personal connection first and reliable provider-confirmed email evidence for a current workspace member second. Use a workspace Git Sync bot when the actor cannot be verified or cannot perform the change. Run bot actions only within configured, eligible project mappings. Include the Git Sync origin and relevant provider URL in activity and use existing notification and analytics behavior.
- **FR-012** Maintain at most one managed comment per pull or merge request. Show authorized item identifiers, titles, states, priorities, assignees and links. Reconcile on title and description edits, referenced item state changes and publication eligibility changes. Use an eligible repository link's connection and batch bursts of updates for the same request within five seconds. Workspace admins can turn summaries off, with the workspace feature enabled by default.
- **FR-013** Let members who can edit an item create a branch named from its lowercased identifier and slugified title from the selected linked repository's default branch. Let them open a draft pull or merge request from that branch against the default branch with the identifier in its title. Both actions require authorization for the selected repository and use its link's connection.
- **FR-014** Expose read-only development details and listing and creation of repository links to public integration clients subject to the equivalent workspace, project and work-item permissions.
- **FR-015** Retain sync diagnostics for 30 days. Show inbound event type, delivery ID, repository, outcome, errors and sanitized payload. Show outbound method, sanitized URL and allowlisted headers, status, duration and up to 2 KB of sanitized response. Keep credentials and unauthorized content out of diagnostics and omit payloads from error monitoring. Workspace admins can replay retained verified deliveries within their workspace, subject to current eligibility and idempotency. Project admins can view diagnostics scoped to their links.
- **FR-016** Support provider pagination up to 5,000 results per listing. Bound provider waits, honor provider retry guidance on throttling and transient failures, and cap traffic at 50 calls per second per connection. Preserve consistent results during partial failures and retries.
- **FR-017** Migrate legacy connections, links and existing issue associations without data loss on the first visit to Git Sync settings. Support safe retry and validation. Keep the legacy page read-only with a migration banner through 1.16 and retire legacy storage in 1.17 after validating migration.
- **FR-018** Support workspace-level Cloud beta access from 2027-03-15, Cloud GA targeted for 2027-05-03 and default availability in self-managed Plane 1.16. Instance administrators configure shared Cloud provider app and personal authorization settings where required.
- **FR-019** Measure connections per workspace, linked repositories, percentage of pull requests with references, weekly automation transitions, event-to-panel latency and summary edits per pull request.

### Key Entities _(include if feature involves data)_

- **Connection** — Provider account or installation, ownership, workspace, authorized host, credential status and synchronization status.
- **Repository and project link** — Provider repository identity, visibility and default branch, paired with workspace/project access, connection and state mappings.
- **Development artifact and reference** — Branch, pull or merge request, or commit and its matching item, source and closing intent.
- **Managed summary** — Provider comment identity, publishing connection and last published content state.
- **Delivery and sync log** — Verified event identity, processing result, scoped diagnostic history and replay eligibility.

## Success Criteria _(mandatory)_

### Measurable Outcomes

- **SC-001** In a guided acceptance test on each supported provider variant, a workspace admin with valid credentials and network reachability connects successfully in under 10 minutes without changing Plane host configuration.
- **SC-002** Across valid provider events that produce visible changes, median event-to-panel latency is under 5 seconds and the 95th percentile is under 30 seconds.
- **SC-003** In tests covering multi-project references, fork merges, default-branch closing commits and replay, each eligible item transitions once and every transition credits the verified actor or bot as expected.
- **SC-004** In reviewer acceptance tests, each eligible pull or merge request has one summary with all six required fields per publishable item. Reference and state changes update that same comment and restricted items are absent.
- **SC-005** From an editable item with a single eligible repository and a ready branch for the draft action, each action can be initiated in one click and generates the expected provider artifact.
- **SC-006** Migration reconciliation accounts for all existing legacy links and item associations across the 214 workspaces identified in the PRD, including after retry.

## Assumptions

- Closing without merge leaves the item in its current state by default. Ready for review is separately configurable. Drafts appear in the Development panel by default with their draft status.
- V1 uses fixed branch naming. Commit history already attached to items stays visible after unlinking under normal work-item retention. Unreferenced commit records for fully unlinked repositories are eligible for cleanup after 90 days.
- Summaries listing more than 10 items use a collapsible section where the provider supports it. The workspace setting enables the feature and publishing item details also requires explicit project authorization for the repository audience, including public and fork pull requests. If multiple workspaces link a repository, one authorized publishing link owns the provider comment. Its workspace supplies the content.
- Cross-project links can display references anywhere in the workspace where authorized. Automation requires an active link for the item's own project, and unlinking that project stops new panel entries for that repository there until relinked.
- Credential protection takes precedence over raw diagnostics. Untrusted provider bodies are shown only when they can be safely sanitized. Commit author metadata alone is insufficient evidence for user impersonation. The bot has scoped automation permissions.
- Self-managed provider setup depends on existing network reachability. Cloud destinations must be reachable from published Plane Cloud egress, and private network providers must be reachable in the deployment's authorized integration network.
- Bitbucket, Azure DevOps, Gitea, two-way issue synchronization, in-Plane code browsing and review, and deployment tracking are outside v1.
