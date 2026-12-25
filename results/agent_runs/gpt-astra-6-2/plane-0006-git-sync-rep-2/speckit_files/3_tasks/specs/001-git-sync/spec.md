# Feature Specification: Git Sync for GitHub and GitLab

**Feature Branch**: None (detached checkout)

**Created**: 2026-12-25

**Status**: Draft for planning

**Input**: Approved Git Sync PRD, revision 7, epic DEV-1460. Engineers should be able to work in Git while planners see current development activity and reviewers understand the work behind a change.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a code host and choose repositories (Priority: P1)

Halvorsen’s workspace admin connects its internal GitLab from workspace settings. A project lead can then choose the repositories their team uses.

**Why this priority**: Private-network setup and project-level delegation determine whether enterprise teams can adopt Git Sync.

**Independent Test**: Starting with a reachable private GitLab and a scoped group token, connect it and link a repository from project settings.

**Acceptance Scenarios**:

1. **Given** an internal host and its CA bundle, **when** the admin tests the connection, **then** both provider checks report their results separately and the admin can distinguish an authentication failure from a proxy login page.
2. **Given** a successful test, **when** the admin saves, **then** they receive webhook setup details and Plane registers the webhook if authorized.
3. **Given** a contractor has connected a personal account, **when** a project admin searches that connection and selects a repository, **then** the repository is linked through the contractor’s connection and its credentials remain private.

### User Story 2 - See development progress on a work item (Priority: P1)

Brightloom’s planners follow work across projects that share a monorepo. Engineers identify the work once, in Git.

**Why this priority**: Automatic linking replaces copying URLs and gives planners current evidence of progress.

**Independent Test**: Open an MR mentioning WEB-123 and API-45 and inspect both items as an authorized viewer.

**Acceptance Scenarios**:

1. **Given** a repository linked from WEB, **when** an MR references both items, **then** each item shows that MR and its CI status, including the item in API.
2. **Given** a restricted guest, **when** they open a visible item, **then** they can follow its development links. Access to another item’s panel requires permission to view that item.
3. **Given** a link with existing history, **when** its project unlinks the repository, **then** past entries remain visible and later deliveries add no entries to that project.

### User Story 3 - Move work forward from Git (Priority: P1)

A project lead selects state mappings. Engineers and outside contributors can follow their usual review process while Plane credits the person responsible for each transition.

**Why this priority**: Correct states and attribution keep cycle reporting accurate without requiring every contributor to register.

**Independent Test**: Open a fork PR containing “Closes SDK-88”, merge it as a matched maintainer, and replay the delivery.

**Acceptance Scenarios**:

1. **Given** an open-event mapping, **when** an unmatched outside contributor opens the PR against the linked repository, **then** the item shows the PR and the workspace bot performs the mapped transition.
2. **Given** a merge mapping to Done, **when** the maintainer merges, **then** the item moves to Done with the maintainer and PR link in activity. Replay produces no duplicate transition or notification.
3. **Given** a closing commit on a feature branch, **when** pushed there, **then** the push does not close the item. Pushing it to the default branch applies the configured merged state.

### User Story 4 - Read the work-item context during review (Priority: P2)

A reviewer sees the purpose, owner and current status of a change on the PR.

**Why this priority**: Reviewers, including outside contributors, can use this context without a Plane account.

**Independent Test**: Edit a PR’s references and change a referenced item’s state, then inspect its summary comment.

**Acceptance Scenarios**:

1. **Given** summary comments are enabled, **when** references are added or removed, **then** one comment reflects the current items, with repeated mentions listed once.
2. **Given** a referenced item changes state, **when** the reviewer revisits the PR, **then** the same comment shows the new state.

### User Story 5 - Start a branch or draft PR from Plane (Priority: P2)

An engineer starts work from the item that describes it.

**Why this priority**: Starting in Plane saves a context switch and establishes the reference before the first commit.

**Independent Test**: From an editable item select a repository, create its branch and open a draft PR.

**Acceptance Scenarios**:

1. **Given** WEB-123 titled “Fix login redirect”, **when** the engineer creates a branch, **then** the chosen repository contains web-123-fix-login-redirect at its default branch tip.
2. **Given** the item’s branch exists, **when** the engineer opens a draft PR, **then** the provider shows a draft from that branch with WEB-123 in its title.

### User Story 6 - Migrate and diagnose an integration (Priority: P1)

An existing customer can switch to Git Sync without losing history. Admins can investigate missing activity and retry a delivery after correcting a problem.

**Why this priority**: Existing customers depend on continuity, and a failed sync otherwise leaves planners with stale work items.

**Independent Test**: Open settings twice for a legacy workspace, inspect its links, then replay a retained delivery.

**Acceptance Scenarios**:

1. **Given** legacy repositories, links and issue associations, **when** settings first opens, **then** the workspace retains those records and relationships. A second visit creates no duplicates.
2. **Given** a failed delivery, **when** an authorized admin inspects it, **then** the log identifies the affected repository and cause. Replay after recovery produces the same result as one successful delivery.

### Edge Cases

- Unknown identifiers produce no item association. A shared repository and identical project identifiers in two workspaces never authorize a delivery in one workspace to modify the other.
- A missing mapping leaves state unchanged. Redelivery and replay preserve completed work and do not create a second summary comment.
- A revoked connection shows that reauthorization is needed. Actions report failure without claiming a branch or PR was created.
- If the last reference disappears, clear the item details from the existing comment. Reuse that comment if references return.
- When several repositories are linked, the engineer selects the destination before invoking an action. If the target branch already exists, identify the conflict and preserve its contents.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Workspace admins can connect github.com through Plane’s GitHub App, GHES through a customer-registered app with ID, private key and webhook secret, and hosted or self-managed GitLab through a group or personal access token with the required access.
- **FR-002** For self-managed providers, accept the entered base URL including HTTP or HTTPS, private hostname, path and custom port, with an optional CA bundle. A reachable instance can be connected entirely from settings.
- **FR-003** Before saving, admins can test version and group or installation access. Each result shows HTTP status, elapsed time and the first 2 KB of response content with credentials redacted. Support provider redirects and pagination up to 5,000 repository results per listing.
- **FR-004** Give each GHES/GitLab connection its own webhook address and secret. Offer a generated secret once at setup and register the webhook where permitted. Route github.com deliveries through the shared app installation. Encrypt tokens, refresh tokens, keys and secrets at rest. Saved credentials must never be retrievable from screens, interfaces or logs.
- **FR-005** Workspace members can authorize a personal GitHub or GitLab account from Profile → Connections. Its provider identity supports attribution and its accessible repositories are available to project leads in that workspace.
- **FR-006** Workspace integration settings and the repository picker identify connections by provider, login, base URL, connecting member and status. Members can list connections. Workspace admins manage workspace connections. Personal owners manage their connections. Admins and personal owners can test connections within their respective scopes.
- **FR-007** Project admins can search a connection’s repositories and create, edit or remove links in their project. A workspace admin managing links must belong to the project. Guests have no Git Sync settings.
- **FR-008** Support multiple repositories per project and multiple projects per repository. Process verified events for every applicable link in the receiving workspace.
- **FR-009** Unlinking stops new activity for that project while preserving its Development history.
- **FR-010** Recognize complete project identifier and numeric sequence pairs case-insensitively in branch names, PR/MR titles and descriptions, and commit messages. Retain the source of each reference and whether it closes the item.
- **FR-011** Resolve references throughout the receiving workspace, including projects without a direct repository link. Repeated references to one item display the artifact once.
- **FR-012** Anyone who can view an item can see its branches, PRs/MRs with title, author, state and CI status, and latest 20 commits in descending time order. Each entry links to the provider. Apply item visibility equally to the public read-only development interface.
- **FR-013** Project admins can independently map branch creation, PR opening, readiness for review, merge and closure without merge to any project state. Each mapping is optional. Workspace defaults initialize new links.
- **FR-014** Recognize close/closes/closed, fix/fixes/fixed and resolve/resolves/resolved followed by an identifier. Apply the item project’s merged state on merge for a closing PR title or description, or on a default-branch push for a closing commit.
- **FR-015** Match the relevant Git actor first by personal connection’s provider account ID on that host, then by workspace membership email matching commit author email for commit/push events or provider public email for PR events. Otherwise use the workspace Git Sync bot. Create the bot on first connection and grant it project admin access in linked projects. Activity, notifications and cycle reporting credit the selected actor and record Git Sync origin and the source PR or commit URL where applicable.
- **FR-016** Never move an item out of a Completed-group state into an earlier group. Apply a given event’s effects once, including on replay and when multiple links or references reach the same item.
- **FR-017** For a referenced PR/MR, maintain one provider comment listing each item’s identifier, title, state, priority, assignees and Plane link, including on contributor PRs targeting the repository.
- **FR-018** Create and edit the comment through the repository link’s connection. Refresh it when the title, description or a referenced item’s state changes. Batch changes to the same PR within five seconds.
- **FR-019** Workspace admins can disable summary creation and updates workspace-wide. Comments are enabled by default.
- **FR-020** Item editors can create a branch named from the lowercase identifier and slugified title, starting from the selected linked repository’s default branch.
- **FR-021** Item editors can open a draft PR/MR from the item’s branch to the repository’s default branch with the identifier in its title.
- **FR-022** Both actions use the selected link’s connection, including a personal connection. An engineer need not separately authorize a provider account.
- **FR-023** Authenticate deliveries against their installation or connection, reject unknown connections and invalid credentials as unauthorized, and acknowledge verified, retained deliveries within one second. Deduplicate by provider delivery identifier within the authenticated source. Admins can replay retained deliveries within their log access scope.
- **FR-024** Retain a 30-day sync log. Inbound entries show event type, delivery ID, repository, result, error and payload. Outbound entries show method, URL, request and response headers, status, duration and the first 2 KB of response content. Redact credentials throughout. Workspace admins see workspace entries and project admins see only entries for their links. Operational errors identify the connection and error-monitoring breadcrumbs exclude payloads.
- **FR-025** Limit provider traffic to 50 calls per second per connection. Bound connection attempts to 15 seconds and reads to 30 seconds. Retry throttling and temporary server failures, honoring the provider’s requested delay.
- **FR-026** Support public API key access for reading development information and listing or creating repository links for infrastructure-as-code, subject to the same item and project permissions.
- **FR-027** Migrate legacy workspace integration credentials, repositories and project links on first opening Git Sync settings. Preserve issue-sync history. Show a read-only banner on the legacy page until retirement in 1.17.
- **FR-028** Gate the Cloud beta per workspace from March 15, 2027, target GA May 3, 2027, and enable Git Sync by default in self-managed 1.16. Instance admins configure the hosted GitHub App and personal authorization applications.
- **FR-029** Measure connections per workspace, linked repositories, share of PRs referencing items, weekly automation transitions, event-to-panel latency and comment edits per PR.

### Key Entities *(include if feature involves data)*

| Entity | Meaning and relationships |
| --- | --- |
| Connection | Workspace-scoped authorization, provider host, organization or account, installation or personal owner, credential material, trust bundle, health and last sync time. |
| Repository and project link | One repository per provider host and external ID across the instance, with path, visibility, URL and default branch. Each link records the workspace, project, chosen connection, creator and applicable mappings. |
| Branch, pull/merge request and commit | Provider artifacts belonging to a repository, identified independently of how many projects link it. Carry the relevant authorship, state, CI and provider links. |
| Work-item reference | Associates an item with exactly one artifact and records the matching field and closing intent. |
| Summary comment | Identifies the existing provider comment, its PR, writing connection and last published content for repeat updates. |
| Delivery and sync log | A delivery retains authenticated source context, event identity, payload and processing outcome for replay. The log records inbound and outbound activity for diagnosis. |

Git Sync records retain creation and modification audit information and support soft deletion.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In setup acceptance tests for each supported host type, a workspace admin connects a reachable host in under ten minutes with zero Plane host configuration changes.
- **SC-002** From provider event to visible development entry, median latency is under five seconds and the 95th percentile is under 30 seconds.
- **SC-003** In the monorepo and contributor scenarios, every referenced item appears in the intended workspace and every configured eligible transition occurs once with the expected actor, including after replay.
- **SC-004** A reviewer can identify the purpose, assignees, priority and state of every referenced item from one up-to-date comment without opening Plane.
- **SC-005** With a repository selected and prerequisites met, an item editor can create a branch or open a draft with one action each and zero provider setup steps of their own.
- **SC-006** Migration reconciliation accounts for all legacy repositories, project links and issue associations across the 214 existing customer workspaces, with zero lost records or duplicate links on repeat visits.
- **SC-007** Saved test credentials appear zero times in member-visible settings, responses, diagnostic excerpts and retained logs.

## Assumptions

- Closing a PR without merging leaves state unchanged by default. Leads may opt into a mapping.
- Draft PRs are hidden initially. A panel control includes drafts on demand. Drafts remain eligible for reference tracking and summaries.
- The fixed branch naming pattern ships in v1. Custom templates are deferred to v1.1.
- Retain commits for unlinked repositories indefinitely to preserve history. The 20-entry panel limit and 30-day diagnostic retention are independent.
- For more than ten referenced items, collapse the item list in the comment and show its count. Ten or fewer items remain expanded.
- Resolve the PRD’s personal-connection management ambiguity in favor of owner-only changes under its Permissions section. Workspace admins retain diagnostic access.
- An unlinked project can receive a cross-project reference, but state automation requires a mapping authorized by the item’s own project. Explicit unlinking suppresses future entries from that repository for that project until relinked.
- If multiple members match an email ambiguously, use the bot. Treat attribution as credit for an event, independent of permission to configure automation.
- In workspaces sharing a repository, keep published item sets and comment ownership workspace-scoped. Interpret the single-comment rule as one per participating workspace per PR. Within one workspace, retain the original authorized writing connection across edits.
- The one-time webhook secret handoff occurs at provisioning. Later reads expose only connection metadata. The configured provider network must be reachable from Plane, including from published Cloud egress addresses for Cloud customers.
- Scope excludes other providers, two-way issue synchronization, code browsing, diffs, in-app review, deployments and environment tracking.
