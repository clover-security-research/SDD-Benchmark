# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: Unassigned (existing detached checkout)

**Created**: 2026-12-08

**Status**: Draft

**Input**: Git Sync PRD rev 7, DEV-1460

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a code host and link repositories (Priority: P1)

Workspace admins connect GitHub or GitLab, and project admins link repositories so teams can see development activity in Plane. Members can authorize their own account to make repositories available to project admins.

**Why this priority**: Teams need access to cloud and private code hosts before they can synchronize development work.

**Independent Test**: Connect a reachable self-managed GitLab instance with an internal CA, test the connection, save it, and link one repository to two projects.

**Acceptance Scenarios**:

1. **Given** an authorized workspace admin and reachable private GitLab host, **when** the admin tests and saves valid settings, **then** the test reports the outcome of both provider checks and Plane supplies webhook setup details without a Plane host configuration change.
2. **Given** a personal connection, **when** an admin links a repository accessible through it, **then** the project shows the link and who authorized the connection. The owner can revoke it and the project sees that reauthorization is required.
3. **Given** a repository linked to two projects, **when** one project unlinks it, **then** that project retains existing history and new activity still reaches the other eligible project.

### User Story 2 - See development and automate work item states (Priority: P1)

Work item viewers see related branches, pull and merge requests, and recent commits. Project admins can use those events to advance work automatically.

**Why this priority**: Teams need accurate progress and cycle reporting without manual ticket updates.

**Independent Test**: Send a branch, PR, CI result, and merge event for a linked repository referencing two projects in one workspace.

**Acceptance Scenarios**:

1. **Given** an authenticated delivery for a linked repository, **when** a PR mentions identifiers across projects using mixed case, **then** the Development panels show the PR and subsequent CI status to entitled viewers, including guests who can view the items.
2. **Given** an outside contributor whose fork PR says “Closes SDK-88,” **when** a maintainer merges it, **then** the configured merged state applies and the activity credits the matched merger or Git Sync bot.
3. **Given** a completed item and an already processed delivery, **when** a late open event and a duplicate merge arrive, **then** the item stays completed and no duplicate transition or notification appears.

### User Story 3 - Read work item context in a code review (Priority: P2)

Reviewers see the relevant work items in a single summary on the PR or MR.

**Why this priority**: Reviewers need context while reviewing changes, including contributions from people outside Plane.

**Independent Test**: Open a PR with shareable references, edit its description, and change a referenced item's state.

**Acceptance Scenarios**:

1. **Given** eligible work items and enabled summaries, **when** references or item state change, **then** Plane updates the same comment with current details and removes obsolete references.
2. **Given** a restricted item or a workspace with summaries switched off, **when** a PR references the item, **then** Plane publishes no restricted work item details.

### User Story 4 - Start work from Plane (Priority: P2)

A member with work item edit access can create a branch and open a draft PR without leaving the item.

**Why this priority**: Starting from an item gives work a consistent reference and reduces manual context switching.

**Independent Test**: Select a linked repository, create an item branch, and open a draft PR from it.

**Acceptance Scenarios**:

1. **Given** an editable item and a usable repository link, **when** the member creates a branch, **then** the branch starts at the repository default branch and its name contains the identifier and title slug.
2. **Given** an item branch with changes, **when** the member opens a draft PR, **then** the provider shows a draft targeting the default branch with the identifier in its title.

### User Story 5 - Diagnose synchronization and preserve legacy history (Priority: P2)

Admins inspect failures, replay deliveries, and transition existing GitHub integrations to Git Sync.

**Why this priority**: Teams need to recover from delivery failures and retain existing integration data through rollout.

**Independent Test**: Migrate a legacy workspace, inspect a failed delivery, correct its cause, and replay it.

**Acceptance Scenarios**:

1. **Given** legacy configuration and issue associations, **when** an admin first opens Git Sync settings, **then** the migrated connections and links appear and legacy associations remain available. Reopening settings creates no duplicates.
2. **Given** a failed delivery from an admin's project, **when** that admin opens the log and replays it, **then** they can inspect the sanitized failure and see the replay outcome within their project scope.

### Edge Cases

- Invalid or unknown webhook authentication is rejected before processing. Duplicate deliveries, concurrent replays, and delayed events do not duplicate history, state changes, notifications, or summary comments.
- Unknown or malformed identifiers are ignored. An identifier that exists in another workspace resolves only in an eligible workspace's own context.
- An expired connection or lost repository access shows a repairable status. Actions report the failure, and existing development history remains visible to entitled viewers.
- A branch name collision never overwrites an existing branch. Retrying an already successful action returns the existing result where identifiable.
- A draft cannot be opened until the source branch is eligible at the provider. Multiple linked repositories require a selection.
- When an edit removes the last shareable reference, Plane removes the work item details from its existing summary.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Workspace admins MUST be able to create and manage workspace connections for GitHub.com via Plane's GitHub App, GitHub Enterprise Server via a customer-registered App, and GitLab.com or self-managed GitLab via group or personal access tokens.
- **FR-002** Self-managed connections MUST accept provider base URLs with custom ports and optional trusted CA bundles. They MUST support reachable private code hosts without Plane host configuration changes, subject to deployment network boundaries. Provider traffic MUST stay within the authorized provider destination boundary, including redirects and pagination.
- **FR-003** Connection testing MUST report the status, elapsed time and a sanitized response preview up to 2 KB for each version and group or installation check, or a diagnostic when no response arrives.
- **FR-004** Plane MUST provide per-connection webhook setup for self-managed GitHub and GitLab connections and GitLab.com, and shared GitHub App ingress for GitHub.com. It MUST attempt automatic GitLab group webhook registration when authorized and offer manual setup otherwise.
- **FR-005** Workspace members MUST be able to authorize personal GitHub and GitLab connections from their profile and manage their own connections. Project admins can browse and link repositories available through these connections.
- **FR-006** Workspace members MUST see provider, account or organization, base URL, connected-by identity and health in the connection list and where relevant in the picker. Saved credentials MUST be encrypted and write-only. A Plane-generated webhook secret may be shown once at creation or rotation.
- **FR-007** Project admins MUST be able to search available repositories, link one or more to their project and unlink them. A repository can serve multiple projects and workspaces. Unlinking removes future eligibility for that project and preserves existing panel history.
- **FR-008** Plane MUST authenticate incoming deliveries and scope them to the provider connection and repository. Valid deliveries MUST be acknowledged within one second, tracked for processing and deduplicated in provider context.
- **FR-009** Plane MUST identify case-insensitive work item identifiers in branch names, PR/MR titles and descriptions, and commit messages. For a linked repository, it MUST resolve references across each eligible workspace while keeping workspace data isolated.
- **FR-010** The Development panel MUST show linked branches, PRs/MRs including drafts, titles, authors, state and CI status, and the latest 20 linked commits. Entries MUST link to their provider and follow work item visibility, including restricted guest access.
- **FR-011** Project admins MUST be able to configure optional targets from their project's states for branch creation, PR open, readiness for review, merge and close without merge. Workspace defaults MUST be available for new links and may be overridden.
- **FR-012** On merge, closing keywords (closes, closed, fixes, fixed, resolves, resolved and their base forms) preceding an identifier MUST apply the referenced item's configured merged state. The same rule applies to commit messages pushed to the default branch.
- **FR-013** Automation MUST credit the matching personal connection account first, then an unambiguous workspace member email match supported by trusted provider identity evidence, then the workspace Git Sync bot. Attribution MUST preserve the scope of the configured automation. Activity and notifications MUST identify the actor and record Git Sync as the origin with a source link. Cycle reporting MUST reflect the resulting transition.
- **FR-014** Automation MUST preserve completed items against transitions out of the Completed group and produce at most one transition and associated activity and notification per item for the same event.
- **FR-015** With workspace summaries enabled by default, Plane MUST maintain one summary per eligible PR/MR. Each shareable item entry MUST include identifier, title, state, priority, assignees and a Plane link. Plane MUST refresh affected summaries after reference edits and item state changes, using the authorized repository-link connection, and enforce the sharing boundary for the PR audience.
- **FR-016** Editors of a work item MUST be able to create an identifier-and-title branch from the default branch and open a draft from that branch to the default branch. Both actions MUST use the selected repository link's connection. The draft title MUST include the identifier.
- **FR-017** The 30-day sync log MUST show inbound delivery ID, event type, repository, outcome, error and sanitized payload, and outbound method, sanitized destination and diagnostic headers, status, duration and up to 2 KB of sanitized response. Workspace admins MUST see their workspace log and project admins the entries for their project's links. Authorized admins MUST be able to replay retained deliveries within their scope. Credentials and sensitive request or response content MUST be excluded from diagnostics and error reporting.
- **FR-018** Public API v1 consumers MUST be able to read work item development and list and create repository links under the applicable workspace and project permissions.
- **FR-019** The first opening of Git Sync settings MUST migrate legacy GitHub connections, repository links and associated issue history without data loss or duplicate migration. The legacy settings page MUST remain read-only through self-managed 1.16, with legacy storage retirement scheduled for 1.17.
- **FR-020** Git Sync MUST support workspace-level Cloud beta access from 2027-03-15, GA targeted for 2027-05-03, and default availability in self-managed 1.16. Instance admins MUST be able to configure shared GitHub App and personal-account authorization settings.
- **FR-021** Repository discovery MUST search across paginated results within a 5,000-item retrieval limit and communicate when refinement is needed. Provider access MUST respect a 50-call-per-second ceiling per connection and provider retry guidance. Summary updates for the same PR MUST be coalesced within five seconds.
- **FR-022** Product reporting MUST track connections per workspace, linked repositories, percentage of PRs with a reference, weekly automation transitions, event-to-panel latency and summary edits per PR.

### Key Entities *(include if feature involves data)*

- **Connection** — Workspace-owned or personally authorized provider account, destination, credential status and webhook setup.
- **Repository and project link** — Provider repository identity and default branch, with workspace-specific project, connection and automation settings.
- **Development activity and work item reference** — Branch, PR/MR or commit with provider identity, source location, CI and review details where applicable, and whether the reference requests closure.
- **Summary comment** — Existing provider comment and the connection authorized to update it.
- **Delivery and sync log entry** — Authenticated inbound event and processing history, or sanitized outbound diagnostic.
- **Git Sync bot** — Workspace automation identity authorized to apply configured transitions on linked projects.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Admins in design-partner acceptance trials connect each supported provider configuration in under 10 minutes with valid credentials and a reachable host, with zero Plane host configuration changes for self-managed connections.
- **SC-002** Eligible activity appears on work items at p50 under 5 seconds and p95 under 30 seconds from the provider event during beta measurement.
- **SC-003** Acceptance runs across linked monorepo projects yield the expected state and attribution in every configured scenario, with zero duplicate transitions on replay.
- **SC-004** Reviewers can identify each shareable item's title, state and assignee from one summary after PR and item changes. Acceptance tests record zero restricted item disclosures.
- **SC-005** Editors complete branch creation and draft PR creation with one submit action each after selecting a repository and meeting the provider's branch requirements.
- **SC-006** All 214 legacy workspaces retain their GitHub integration associations and history through migration. A repeated migration yields zero duplicate connections or links.

## Assumptions

- Closing a PR without merge leaves the item in its current state by default. An explicit project mapping can change it.
- Draft PRs appear by default with a draft indicator. Custom branch templates are deferred beyond v1.
- Unreferenced commit records for fully unlinked repositories expire after 90 days. Records needed for historical Development entries are retained.
- Summaries listing more than 10 items use collapsible details when the host supports them and a plain list otherwise.
- A never-linked project can receive references across the workspace. Explicitly unlinking a project suppresses future updates from that repository for that project until relinking. Cross-project state changes use the target project's mapping when available.
- For a repository shared across workspaces, summary publishing uses one eligible workspace context. When the authorized publishing context or audience entitlement is ambiguous, Plane withholds work item details. Public and fork PRs can show details explicitly approved for that audience.
- Private hosts must already be reachable from the deployment. Cloud connections use supported provider destinations reachable from published Cloud egress. Self-managed Plane supports authorized private Git destinations. Credentials require a verified encrypted transport, and log previews are sanitized. These safeguards qualify the PRD's unrestricted URL, redirect and diagnostic behavior.
- Email-based attribution requires provider evidence that binds the email to the actor. Ambiguous or unverifiable matches use the bot.
- Bitbucket, Azure DevOps, Gitea, two-way issue sync, in-Plane code browsing and review, and deployment tracking are outside v1.
