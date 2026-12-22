# Feature Specification: Git Sync

**Feature Branch**: Current checkout (detached HEAD)  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Git Sync PRD rev. 7, DEV-1460

## User Scenarios & Testing

### User Story 1 - Connect a code host and link a repository (Priority: P1)

A workspace admin connects GitHub or GitLab. A project admin links a repository and configures automation. A workspace member can also connect their own provider account and make repositories available for project admins to link.

**Why this priority**: Connections and repository links let teams adopt Git Sync, including on private networks and across monorepo projects.

**Independent Test**: Connect a supported test host and link one repository to two projects without changing Plane host configuration.

**Acceptance Scenarios**

1. **Given** a reachable private GitLab with an internal CA, **when** an admin supplies connection details and tests them, **then** Plane reports both checks and allows the admin to save and configure event delivery.
2. **Given** a personal connection shared in the workspace, **when** two project admins each search for and link the same repository, **then** both projects have independently configurable links.
3. **Given** an expired credential, **when** a member opens the picker, **then** the connection status and connection owner are visible and saved credentials remain confidential.

### User Story 2 - Follow development and automate work-item states (Priority: P1)

Engineers, project leads and guests see Git activity on work items they can view. Project leads can have Git events advance items automatically with attribution.

**Why this priority**: Linking work and updating state removes manual updates from delivery reporting.

**Independent Test**: Seed repository links and send test provider events covering a monorepo, a draft, an outside contributor and a default-branch push.

**Acceptance Scenarios**

1. **Given** a monorepo linked to WEB and API, **when** a branch, merge request and commits mention items in either project, **then** each matching item shows the relevant artifacts and the merge request's CI status.
2. **Given** a repository linked to WEB and a reference to a visible item in an unlinked project in the same workspace, **when** the event is processed, **then** the reference appears on that item and no state transition runs without a link for its project.
3. **Given** a fork PR with `Closes SDK-88` and a configured merge mapping, **when** a maintainer merges it, **then** SDK-88 advances as the matched maintainer or Git Sync bot. Redelivery adds no duplicate transition or notification.
4. **Given** an item in a Completed state, **when** an event maps to a state outside Completed, **then** its state stays unchanged.
5. **Given** a guest who can see one linked item but cannot see a restricted item, **when** the guest opens Development, **then** the guest can view only the permitted item's panel and cannot access Git Sync settings.

### User Story 3 - Read work-item context in the code host (Priority: P2)

Reviewers see current context for referenced items whose details the workspace has authorized for the repository audience.

**Why this priority**: Reviewers can understand the change and follow up without searching for tickets.

**Independent Test**: Use a PR with approved references and edit the description and an item's state.

**Acceptance Scenarios**

1. **Given** an enabled workspace and an approved item, **when** the PR references it, **then** one comment shows the item's identifier, title, state, priority, assignees and Plane link.
2. **Given** an existing summary, **when** references or a referenced item's state change, **then** the same comment reflects the new content.
3. **Given** a public or fork PR with a restricted item reference, **when** the summary is rendered, **then** the restricted item's details are absent. Disabling summaries prevents further posts and updates.

### User Story 4 - Start Git work from an item (Priority: P2)

An engineer with item edit access creates a branch and opens a draft PR from Plane using the linked repository.

**Why this priority**: Starting from the item gives the change a consistent identifier and reduces navigation.

**Independent Test**: With a writable repository link, create a branch and open a draft from an editable item.

**Acceptance Scenarios**

1. **Given** WEB-123 titled “Fix login redirect,” **when** an engineer creates a branch, **then** the linked repository contains `web-123-fix-login-redirect` based on its default branch.
2. **Given** the item's branch has changes, **when** the engineer opens a draft PR, **then** the provider shows a draft against the default branch with WEB-123 in its title.
3. **Given** a repository or branch ambiguity, **when** the engineer starts an action, **then** Plane prompts for the applicable selection and displays any permission, branch conflict or provider failure.

### User Story 5 - Operate Git Sync and migrate legacy links (Priority: P2)

Admins diagnose failures, replay deliveries and retain access to legacy GitHub integration data during rollout.

**Why this priority**: Teams can adopt and recover the integration without losing existing repository links or history.

**Independent Test**: Migrate a legacy workspace, trigger a failed delivery and replay it from the log.

**Acceptance Scenarios**

1. **Given** legacy GitHub repository links and issue-sync records, **when** an admin first opens Git Sync, **then** links and historical records remain accessible and repeating the migration creates no duplicates.
2. **Given** a failed delivery within retention, **when** a workspace admin replays it after correcting the failure, **then** the log reports the new result and already completed effects are not repeated.
3. **Given** a project admin opens the log, **when** entries involve multiple projects, **then** only entries and details authorized for that project's links are visible.

### Edge Cases

- An unknown, deleted or ambiguous identifier produces no link or transition. Repeated references to the same item display the artifact once.
- A repository connected to multiple workspaces shares provider identity while keeping references, permissions, logs and automation workspace-scoped.
- Unlinking preserves history and stops new events from reaching that project through the removed link. Disconnected or revoked personal credentials surface as unavailable until reauthorized or replaced.
- Invalid or unknown webhook authentication is rejected. Delayed events and replay cannot overwrite newer repository state or repeat a completed action.
- A duplicate branch name, missing default branch, missing changes or insufficient provider privileges produces a visible, actionable result.

## Requirements

### Functional Requirements

- **FR-001**: Workspace admins MUST be able to create, test, edit and remove workspace connections for GitHub.com using Plane's GitHub App, GHES using a customer-registered app, and GitLab.com or self-managed GitLab using a group or personal access token. The self-managed GitLab setup MUST explain the required token scope.
- **FR-002**: Self-managed connections MUST support administrator-configured destinations, custom ports and optional trusted CA bundles without Plane host configuration changes, including approved private provider destinations reachable from the deployment. Provider traffic MUST stay within verified provider destinations, including when redirects or pagination are involved, and secrets MUST be sent only over authenticated encrypted connections.
- **FR-003**: Connection tests MUST show the result, HTTP status where available, duration and up to 2 KB of sanitized response for each applicable provider version and group or installation check. They MUST distinguish connectivity, credential and unexpected provider response failures.
- **FR-004**: Plane MUST store provider credentials encrypted and treat saved credentials as write-only across settings, interfaces and diagnostics. GHES and GitLab connections MUST have distinct authenticated webhook endpoints. Plane MUST show generated setup secrets once, register GitLab hooks when permitted and offer manual setup otherwise. GitHub.com MUST use the shared app event entry point.
- **FR-005**: Workspace members MUST be able to authorize their own GitHub or GitLab account from profile settings and manage their personal connection. Workspace connection listings and repository pickers MUST show provider, account or organization, base URL, connected-by identity and status. Personal connections MUST be labeled as available for repository linking in the workspace before authorization is completed.
- **FR-006**: Project admins MUST be able to search repositories through workspace and personal connections, add or remove their project's links and configure each link. Workspace admins MUST also be eligible when they belong to the project. One project MAY link multiple repositories and one repository MAY serve multiple projects. Removing a link MUST preserve existing Development entries.
- **FR-007**: Plane MUST accept only authenticated provider deliveries that match the configured connection or app installation. It MUST durably accept valid events before acknowledging them, track delivery outcomes and deduplicate by provider delivery identity within its connection or installation scope.
- **FR-008**: For each repository event, Plane MUST recognize case-insensitive project identifiers and item numbers in branch names, PR/MR titles and descriptions, and commit messages. It MUST resolve matches across each eligible workspace independently and process all active linked projects. An item in a project with no active link to the repository MAY display the reference, subject to permissions.
- **FR-009**: Anyone with work-item view access, including eligible guests, MUST see linked branches, PRs/MRs with title, author, state and CI status, and the latest 20 linked commits ordered newest first, with provider links. Restricted-guest rules MUST apply.
- **FR-010**: Project admins MUST be able to map branch created, PR opened, ready for review, merged and closed without merge independently to any current project state. Workspace admins MUST be able to set defaults for new links. Missing mappings leave the item unchanged.
- **FR-011**: Plane MUST recognize close, closes, closed, fix, fixes, fixed, resolve, resolves and resolved followed by an item identifier. References marked this way use the configured merged state on PR/MR merge or when the closing commit is pushed to the repository's default branch. Each eligible item is evaluated independently using its project's active repository link.
- **FR-012**: Automation MUST credit the matched workspace member in activity, notifications and cycle analytics. Plane MUST first match the provider account to a personal connection for that provider host, then use a unique eligible workspace member email match when supported by verified provider identity evidence. Otherwise it MUST use the workspace's Git Sync bot, which MUST have the permissions needed for configured state changes. State changes MUST include Git Sync origin and a provider artifact link. Redelivery MUST cause no duplicate side effects and automation MUST never move an item out of Completed.
- **FR-013**: Where summaries are authorized, Plane MUST post one managed comment per PR/MR through an authorized repository-link connection and edit it in place on reference edits and item state changes. Each publishable item MUST show identifier, title, state, priority, assignees and Plane link. Workspace admins MUST be able to disable summaries, which are enabled by default subject to repository-audience authorization.
- **FR-014**: Members who can edit an item MUST be able to create a branch named for the lowercased identifier and slugified title from the repository default branch, and open a draft PR/MR from that item's branch with the identifier in the title. Each action MUST use the selected repository link's connection and require authorization for provider writes to that repository.
- **FR-015**: Workspace admins MUST see all workspace sync log entries and replay authenticated inbound deliveries within 30 days. Project admins MUST see entries authorized for their project links. Inbound details MUST include type, delivery ID, repository, result, error and sanitized payload. Outbound details MUST include method, sanitized destination and headers, status, duration and up to 2 KB of sanitized response. Logs and error reporting MUST exclude credentials and redact data outside the viewer's access. Error reporting MUST identify the affected connection and exclude raw provider payloads from diagnostic breadcrumbs.
- **FR-016**: The public integration interface MUST expose read-only Development data and project repository link listing and creation for infrastructure-as-code clients under equivalent workspace and project authorization.
- **FR-017**: Cloud availability MUST be controllable by workspace for the beta targeted for 2027-03-15 and GA targeted for 2027-05-03. Self-managed Plane 1.16 MUST enable Git Sync by default and expose instance setup for hosted app and personal authorization credentials. The legacy page MUST display a read-only migration banner until retirement in 1.17.
- **FR-018**: First opening Git Sync settings MUST migrate legacy workspace integrations and repository links without data loss. Legacy issue-sync history MUST remain available after retirement in 1.17. Migration MUST be repeatable without duplicates and report failures for recovery.
- **FR-019**: Plane MUST track connections, linked repositories, share of PRs/MRs with references, weekly automation transitions, event-to-panel latency and summary-comment edits per PR/MR. Provider throttling and temporary failures MUST be retried where safe, respecting provider retry timing. Repository browsing MUST support searches across pages up to 5,000 results. Provider requests MUST observe a ceiling of 50 calls per second per connection and eligible summary changes within a five-second window MUST be combined.

### Key Entities

- **Connection** — Workspace or personal authorization to a provider account or installation, with host, owner, confidential credentials and status.
- **Repository and project link** — Provider-host repository identity and the project-specific relationship that records the connection and state mappings.
- **Development artifact and reference** — Branch, PR/MR or commit and its relation to a work item, with source and closing intent.
- **Provider delivery and sync log** — Authenticated event and processing outcome, plus authorized diagnostic history of inbound and outbound activity.
- **Managed summary** — Comment identity and latest publishable item context for a PR/MR.
- **Git actor** — Provider identity associated with a workspace member where eligible, with a workspace Git Sync bot fallback.

## Success Criteria

### Measurable Outcomes

- **SC-001**: In an acceptance run with valid credentials and reachable hosts, an admin completes connection setup in under 10 minutes for each supported deployment path without changing Plane host configuration.
- **SC-002**: For eligible provider events in beta, median event-to-panel latency is under 5 seconds and the 95th percentile is under 30 seconds. Valid deliveries are acknowledged within 1 second in the acceptance run.
- **SC-003**: Every case in a release test covering monorepos, fork PRs, closing commits, state mappings and replay produces the expected references, actor and at most one transition per item per event.
- **SC-004**: Every approved item in the summary acceptance test appears with all six required fields, and editing references or states keeps exactly one managed comment.
- **SC-005**: In design-partner testing, at least 90% of participants with an eligible repository complete both branch creation and draft opening on their first attempt without assistance.
- **SC-006**: Reconciliation accounts for legacy connections, links and historical records in all 214 affected workspaces before legacy data is retired.

## Assumptions

- Closing without merge leaves the item's state unchanged unless a project admin configures a mapping.
- Draft PRs/MRs appear by default with a draft indicator so newly opened drafts are discoverable.
- Branch-name template customization is deferred beyond v1. When only one eligible repository or source branch exists, the action selects it by default. If an item has multiple candidates, the member chooses. Drafts target the selected repository's default branch.
- Unlinked commit history remains visible. Unreferenced commit records are eligible for removal after 90 days with no active links. Records needed for preserved history remain available.
- Summaries with more than 10 items use a collapsible list when supported by the provider, with a standard list as fallback. An emptied summary is edited to remove prior details. When multiple workspace links are eligible for write-back, keep the existing authorized comment owner or choose the earliest eligible link. Summaries include only details that their workspaces approve for the repository audience.
- Connection setup secrets shown once are newly generated webhook secrets. Previously saved tokens, secrets and private keys remain write-only. Customer-supplied GHES secrets may be replaced by the generated secret during setup.
- Workspace admins can disable or remove a personal connection from workspace use. Only its owner can reauthorize it. Project admins can browse and link repositories within the grants the connection owner approved for workspace sharing.
- An unlinked project's item may be referenced across the workspace. Automation requires a link and mapping in the target project. Unlinking an existing project stops new updates to its historical entries until relinked. Email assertions without verified provider evidence use the Git Sync bot, including ambiguous matches.
- Provider reachability, sufficient provider permissions and trusted certificates are setup prerequisites. Cloud connections depend on reachability from Plane Cloud egress. Self-managed deployments can reach approved internal provider hosts on their network.
- Public beta, GA and self-managed version dates are PRD targets. First-attempt completion is a proposed design-partner acceptance target.
- Bitbucket, Azure DevOps, Gitea, two-way provider issue sync, in-Plane code browsing and review, and deployment tracking are outside v1.
