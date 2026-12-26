# Feature Specification: Git Sync for GitHub and GitLab

**Feature Branch**: Detached checkout, no feature branch assigned  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Git Sync PRD revision 7, DEV-1460

Git Sync brings development activity into Plane and work item context into code review. Throughout this specification, pull request (PR) includes GitLab merge requests.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a code host (Priority: P1)

A workspace admin connects a cloud or private host. A member can also share access through their personal account.

**Why this priority**: Teams need reliable access without a Plane host configuration change.

**Independent Test**: Connect a private GitLab group using an internal certificate and compare a successful test with an expired token.

**Acceptance Scenarios**:

1. **Given** a reachable private host, **When** the admin tests and saves valid credentials, **Then** they see individual test results, connection status and automatic or manual webhook setup instructions.
2. **Given** a member authorizes a personal account, **When** a project lead opens the picker, **Then** they can browse shared repositories and identify the owner without seeing credentials.

### User Story 2 - Follow work across projects (Priority: P1)

A project lead links a monorepo and contributors mention work items in their normal workflow.

**Why this priority**: This replaces manual link sharing and gives planners current progress.

**Independent Test**: Link a repository to two projects and reference items in both plus a third workspace project.

**Acceptance Scenarios**:

1. **Given** those references, **When** a branch, PR and 21 commits arrive, **Then** each referenced item shows the relevant branch, PR with checks and newest 20 relevant commits.
2. **Given** a restricted guest, **When** they view an accessible item, **Then** they see its panel without settings and cannot retrieve development details for hidden items.
3. **Given** two links, **When** one project unlinks, **Then** its history remains, new events stop there and the other project continues syncing.

### User Story 3 - Keep states and credit accurate (Priority: P1)

A lead selects states for review and completion. Engineers and outside contributors trigger those rules through Git activity.

**Why this priority**: Automated completion keeps cycle reporting accurate.

**Independent Test**: Open and merge a fork PR containing “Closes SDK-88” and replay both events.

**Acceptance Scenarios**:

1. **Given** opening maps to In Review and merging to Done, **When** an unmatched contributor opens and a matched maintainer merges, **Then** the bot receives opening credit and the maintainer receives merge credit with a PR link.
2. **Given** a completed item, **When** the opening event arrives again, **Then** neither state nor activity changes.
3. **Given** a commit saying “Fixes WEB-123”, **When** pushed to a feature branch, **Then** it links without closing and closes only upon reaching the default branch with a merged mapping.

### User Story 4 - Review with context (Priority: P2)

Reviewers see current work item context on the code host.

**Why this priority**: Reviewers can understand a change without switching tools.

**Independent Test**: Edit a PR description and change a referenced item's state.

**Acceptance Scenarios**:

1. **Given** summaries are enabled, **When** references or states change, **Then** the original comment reflects the current items once each.
2. **Given** summaries are disabled, **When** a PR references an item, **Then** the panel updates without a comment write.

### User Story 5 - Start development from Plane (Priority: P2)

An editor creates a branch and later opens a draft PR from the item.

**Why this priority**: Consistent naming makes new work discoverable immediately.

**Independent Test**: Use WEB-123, titled “Fix login redirect”, with one linked repository.

**Acceptance Scenarios**:

1. **Given** an editor, **When** they create the branch and then request a draft after pushing changes, **Then** the host shows web-123-fix-login-redirect and a draft from it titled with WEB-123.
2. **Given** a viewer, **When** they attempt either action, **Then** access is denied with no provider change.

### User Story 6 - Upgrade and recover sync (Priority: P1)

Admins preserve legacy associations and diagnose failed deliveries.

**Why this priority**: Existing customers depend on continuity and recoverable failures.

**Independent Test**: Open settings twice for a legacy workspace and replay a failed delivery after restoring access.

**Acceptance Scenarios**:

1. **Given** existing GitHub links and issue associations, **When** settings reopen, **Then** all associations remain available without duplicate links.
2. **Given** a failed delivery, **When** an admin replays it, **Then** the log shows the outcome and only missing effects occur. A project lead sees only their links' diagnostics.

### Edge Cases

- Ignore unknown item identifiers and duplicates without dropping other valid references. Identical identifiers in another workspace never resolve through this workspace.
- A stale event cannot overwrite a newer PR state. Replaying after unlink respects current access and link status.
- If repository access expires, show who must reconnect. Never silently substitute another connection for a failed action.
- If a branch already exists, offer its link without overwriting it. If several repositories or branches qualify, require a selection before acting.
- When the last reference disappears, clear item details from the existing summary and reuse it if references return.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections and access

- **FR-001** Workspace admins alone can create, change and remove workspace connections under Settings → Integrations → Git Sync. Support the Plane GitHub App on github.com, customer GitHub Enterprise Server apps with ID, private key and webhook secret, and GitLab.com or self-managed GitLab group or personal access tokens with required permissions.
- **FR-002** Accept the supplied self-managed HTTP or HTTPS base address including custom ports, paths, private names and optional internal certificate bundle. Support provider redirects and pagination up to 5,000 results. Keep credentials confined to the authorized host. No per-connection Plane host changes are required.
- **FR-003** Admins and personal owners can test version and group or installation access separately, seeing status, elapsed time and the first 2 KB of each response with sensitive values removed. Distinguish unreachable hosts, certificate failures, sign-in pages and rejected credentials.
- **FR-004** Give each enterprise GitHub or GitLab connection a distinct webhook address and secret. Offer a generated secret once at setup and register GitLab group hooks automatically when permitted, otherwise show manual instructions. Route shared github.com events by installation.
- **FR-005** Encrypt saved secrets, keys and tokens. Never reveal them after saving through any interface, including diagnostics, response excerpts, logs and exports. Allow replacement without retrieval.
- **FR-006** Any workspace member can authorize GitHub or GitLab from Profile → Connections through provider consent. Only the owner manages that personal authorization. Explain before consent that workspace project leads can browse and link accessible repositories and use the account for linked actions.
- **FR-007** List both connection kinds to workspace members with provider, account or organization, base address, connecting member and status. Show the same details in the repository picker.

#### Linking and visibility

- **FR-008** Project admins, including workspace admins belonging to the project, can search a connection's repositories and add, change or remove links for that project. Allow multiple repositories per project and multiple projects per repository. Preserve history on unlink and stop new effects for that project.
- **FR-009** Authenticate deliveries against the appropriate installation or connection. Reject unknown or invalid senders as unauthorized. Record verified events before acknowledging within one second. Deduplicate by provider delivery identity and prevent repeated effects across links, retries and replay.
- **FR-010** Identify repositories by provider host and stable repository identity. Process all applicable links independently, keeping each workspace's references, credentials, permissions and automation separate even for shared repositories.
- **FR-011** Recognize case-insensitive project identifier, hyphen and sequence number in branch names, PR titles and descriptions and commit messages. Resolve across the entire receiving workspace, including projects without a direct link. Track each source and closing intent. Reconcile edited references.
- **FR-012** Match Development visibility to item visibility including restricted guests. Link each branch, PR and latest 20 commits to the host. Include PR title, author, draft or lifecycle state and continuous integration status, distinguishing missing checks from failures.
- **FR-013** Support external automation for listing and creating project links and reading item development details under the same permissions. Development details remain read-only through this public access.

#### Automation and attribution

- **FR-014** Workspace admins set defaults for new links. Project admins can independently map branch creation, PR opening, readiness for review, merge and unmerged closure to any state in their project or leave each unmapped. Defaults never retroactively overwrite project choices.
- **FR-015** Recognize close, closes, closed, fix, fixes, fixed, resolve, resolves and resolved followed by an identifier. Apply the referenced project's merged mapping on PR merge for title or description keywords and on default-branch push for commit keywords. Missing mappings leave state unchanged.
- **FR-016** Never move an item out of the Completed group through automation. Record a single transition for overlapping triggers, with Git Sync origin and source link in activity. Use the same actor for notifications and cycle reporting.
- **FR-017** Match the relevant author, merger or pusher first by personal account identity on the same provider host, then by workspace member email using commit author email for commits or pushes and public account email for PRs. Use the workspace Git Sync bot for unmatched or ambiguous identities. Attribution grants no additional user permissions.
- **FR-018** Create one bot on first connection and grant it project admin access in each linked project to carry out configured rules. Accept contributor PRs against linked targets even when the fork owner has no Plane account.

#### Review and actions

- **FR-019** Enable summaries by default with a workspace admin switch. Maintain one comment per referencing PR for the workspace through the linked connection. Include each item's identifier, title, state, priority, assignees and Plane link. Inform admins that repository readers including outsiders can see published details.
- **FR-020** Refresh in place on PR title or description edits and referenced state changes. Combine updates within five seconds per PR and skip unchanged content. Disabling summaries stops creation and edits.
- **FR-021** Allow only project members with item edit rights to create a lowercase identifier and hyphenated title branch from the repository default or open a draft PR from the item's branch with the identifier in its title. Each takes one action when the target is unambiguous. Use the selected link's connection and return the provider link or an actionable failure.

#### Operations and rollout

- **FR-022** Retain a 30-day sync log. Workspace admins see all entries and can replay stored deliveries. Project admins see only entries for their links. Show inbound event type, delivery identity, repository, result, error and sanitized payload. Show outbound method, address, sanitized request and response headers, status, duration and first 2 KB of sanitized response. Exclude unrelated project data from scoped views.
- **FR-023** Limit provider calls to 50 per second per connection. Respect provider retry delays for throttling and temporary service failures. Report connection-specific failures without including payloads in error monitoring.
- **FR-024** Report connections per workspace, linked repositories, share of PRs referencing items, weekly automated transitions, median and 95th percentile event-to-panel time and summary edits per PR.
- **FR-025** On first Git Sync settings visit migrate legacy workspace authorizations, repositories and project links without losing issue associations. Keep the old page read-only with a migration banner until 1.17. Verify preservation for unvisited workspaces before retiring legacy records in 1.17.
- **FR-026** Gate Cloud beta by workspace from 2027-03-15, target general availability on 2027-05-03 and enable by default in self-managed 1.16. Instance admins configure shared GitHub App and personal sign-in credentials for GitHub and GitLab.

### Key Entities

- **Connection** belongs to a workspace and optionally a personal owner. It describes a provider account, authorization, health and last synchronization.
- **Repository** represents a single host repository with path, visibility, default branch and link. A **repository link** associates it with a project, workspace, connection and applicable automation.
- **Branch, pull request and commit** represent provider activity. A **work item reference** ties one activity to one item with source and closing intent.
- **Summary comment** identifies the editable provider comment and its last published content for a PR and connection.
- **Delivery** records an authenticated event and processing outcome. **Sync log entries** describe inbound deliveries and outbound interactions. **Activity** records the credited actor and source of a state change.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In each of the four provider environments an admin with prerequisites ready connects in under ten minutes without changing Plane host settings.
- **SC-002** Across beta events the median time from provider event to visible panel update is under five seconds and the 95th percentile under 30 seconds.
- **SC-003** In the multi-project, fork and replay scenarios every expected transition occurs exactly once with the expected actor, with zero unintended completed-item regressions.
- **SC-004** Reviewers can identify the current state, priority and owners of every referenced item from one comment without opening Plane in all review scenarios.
- **SC-005** In the single-target editor scenario each action succeeds in one click. No viewer action changes the repository and no saved credential appears in any tested user-facing result or diagnostic.
- **SC-006** Reconciliation accounts for all legacy associations across the 214 affected workspaces with zero missing or duplicated links.

## Assumptions

- Unmerged closure leaves state unchanged by default. Draft PRs appear immediately with a draft label and count as opened. Marking ready is a separate event.
- Custom branch templates are deferred beyond v1. Keep referenced commit history indefinitely after unlink to preserve panel history. Collapse summaries above ten items with an expandable item count.
- A never-linked project can receive workspace references and its configured rules apply. Explicit unlink takes precedence until relink. Apply defaults on first link and retain a single mapping set per project.
- For multiple links in one workspace use the earliest active link for the shared comment. Separate workspaces maintain independent comments. Personal connection management follows the owner-only permissions section. Workspace admins can test and inspect status.
- A customer-supplied enterprise webhook secret can be used instead of generating one. Generated values are shown only during initial setup. Redaction takes precedence over diagnostic completeness.
- Cloud must be able to reach the host from its published outbound addresses. Self-managed Plane needs network reachability. Provider permissions, shared app registration and personal sign-in configuration are prerequisites where applicable.
- V1 excludes other providers, two-way issue synchronization, code browsing, diffs, in-Plane code review and deployment tracking.
