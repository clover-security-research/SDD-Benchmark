# Feature Specification: Git Sync for GitHub and GitLab

**Feature Branch**: Detached checkout (feature directory `001-git-sync`)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Git Sync PRD revision 7, DEV-1460

Teams need to see which code changes deliver a work item and keep cycle reporting accurate without copying links or moving items by hand. Throughout this specification, PR includes GitLab merge requests.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a code host and link projects (Priority: P1)

A workspace admin connects the company’s private GitLab. A project lead chooses a repository that several teams share. A member can also share access through a personal account.

**Why this priority**: Teams need working access before development activity can reach Plane.

**Independent Test**: Connect a reachable private host with an internal certificate and link one repository to two projects without changing Plane host settings.

**Acceptance Scenarios**:

1. **Given** a wrong token, **When** the admin tests access, **Then** each check shows timing, status and a safe response excerpt that distinguishes authentication failure from a proxy page.
2. **Given** successful checks but insufficient registration rights, **When** the admin saves, **Then** Plane provides the webhook address and one-time setup secret for manual registration.
3. **Given** a member authorizes a personal account, **When** a project admin searches that connection, **Then** they can link a repository available only through that account without seeing its credentials.

### User Story 2 - Follow development across projects (Priority: P1)

An engineer mentions work items in code changes. A planner sees progress and build results directly on each item.

**Why this priority**: Automatic discovery removes manual linking even for teams without automation.

**Independent Test**: With automation disabled, submit a branch, a PR and 21 commits referencing two projects and inspect both panels.

**Acceptance Scenarios**:

1. **Given** a repository linked only to WEB, **When** a PR mentions web-123 and API-7 in the same workspace, **Then** both items show the PR once and reflect subsequent build changes.
2. **Given** a restricted guest, **When** they inspect development activity, **Then** only accessible items expose their panel and each shows at most the 20 newest commits.
3. **Given** two linked projects, **When** one unlinks, **Then** its history remains frozen while the other continues receiving updates.

### User Story 3 - Keep states and attribution accurate (Priority: P1)

A lead maps review and merge events to project states. Staff and outside contributors can advance work without setting up personal accounts.

**Why this priority**: Cycle reports depend on timely completion and accurate credit.

**Independent Test**: Open and merge a fork PR containing “Closes SDK-88” and repeat the delivery.

**Acceptance Scenarios**:

1. **Given** an unmatched contributor and a mapped maintainer, **When** they respectively open and merge the PR, **Then** Git Sync records the review transition and the maintainer receives credit for completion.
2. **Given** a commit saying “Fixes WEB-123”, **When** pushed to a feature branch and later to the default branch, **Then** only the default push triggers keyword completion.
3. **Given** a completed item, **When** a late opening event or repeated merge arrives, **Then** the item stays completed without duplicate activity or notifications.

### User Story 4 - Review work in the code host (Priority: P2)

Reviewers read current ticket context in one comment.

**Why this priority**: Reviewers can understand the change without a Plane account.

**Independent Test**: Edit PR references and change a referenced item’s state manually.

**Acceptance Scenarios**:

1. **Given** multiple references, **When** one is replaced and another changes state, **Then** the same comment shows each current item once with updated context.
2. **Given** comments disabled, **When** a PR opens or changes, **Then** Plane continues linking without posting or editing comments.

### User Story 5 - Start work from Plane (Priority: P2)

An editor creates a branch and opens a draft PR from the work item.

**Why this priority**: Consistent naming helps engineers link work from the start.

**Independent Test**: Use both actions on WEB-123, titled “Fix login redirect”, with a single linked repository.

**Acceptance Scenarios**:

1. **Given** an editor, **When** they create the branch and open a draft, **Then** the repository contains web-123-fix-login-redirect based on its default branch and a draft from that branch titled with WEB-123.
2. **Given** a view-only guest, **When** they attempt either action, **Then** Plane denies it without changing the repository.

### User Story 6 - Preserve and troubleshoot integrations (Priority: P1)

Admins recover existing links and diagnose failures without exposing credentials.

**Why this priority**: Existing customers need continuity during rollout.

**Independent Test**: Load settings twice for a legacy workspace and replay a failed delivery after restoring access.

**Acceptance Scenarios**:

1. **Given** legacy links and issue associations, **When** settings load twice, **Then** all associations remain recoverable, links appear once and the old page explains its read-only status.
2. **Given** a failed event, **When** a workspace admin replays it, **Then** the log shows the outcome and previously successful effects occur only once.
3. **Given** a project admin, **When** they inspect the log, **Then** entries and details unrelated to their project links are inaccessible.

### Edge Cases

- Unknown identifiers and partial matches such as WEB-123abc produce no reference. Repeated mentions preserve closing intent without duplicating items.
- Shared repositories and identical item identifiers in separate workspaces must never mix workspace data, credentials or automation. A fork PR uses the linked target repository.
- If a connection expires, mark it as needing authorization, retain history and identify who can restore access. Never silently switch accounts.
- If a branch already exists, offer its link without overwriting it. Missing source branches, deleted target states and denied writes must produce actionable errors without false success.
- Removing the last reference clears stale ticket details from the existing comment while comments are enabled. Restoring a reference reuses that comment.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Workspace admins must be able to create, test, edit and remove workspace connections from Settings → Integrations → Git Sync. Support the Plane GitHub App on github.com, customer app ID, private key and webhook secret on GitHub Enterprise Server, and group or personal access tokens on hosted and self-managed GitLab.
- **FR-002** Accept the supplied self-managed HTTP or HTTPS base address including path, private hostname and custom port, with optional internal certificate bundle. Support provider redirects without forwarding credentials to unrelated destinations. Require no per-host Plane configuration.
- **FR-003** Test version and group or installation access separately. Show each result’s HTTP status, elapsed time and first 2 KB of response with sensitive values removed, or a connection error when no response arrives.
- **FR-004** Provide a dedicated webhook address and generated secret per enterprise GitHub or GitLab connection, registering automatically where permitted. Show generated secrets only at initial handoff. Route github.com events through the shared app installation.
- **FR-005** Encrypt all stored provider credentials and secrets. Saved values must never be retrievable through settings, programmatic access, diagnostics, errors or logs. Allow replacement without revealing previous values.
- **FR-006** Any workspace member may authorize their own GitHub or GitLab account via OAuth under Profile → Connections. Explain workspace sharing before authorization. Only the owner may change or remove it. Owners and workspace admins may test it.
- **FR-007** List workspace and personal connections for members in integration settings and for project admins in the picker. Show provider, account or organization, base address, connected-by member and status. Guests have no settings access.
- **FR-008** Project admins, including workspace admins belonging to the project, may search repositories through a selected workspace or personal connection, link multiple repositories, configure links and unlink them. Verify repository availability through that connection. Support multiple projects per repository and stop new effects for an unlinked project while retaining its history.
- **FR-009** Authenticate each delivery against its provider and installation or connection. Reject unknown connections and invalid authentication as unauthorized. Record accepted deliveries for processing within one second. Identify repositories by provider host and stable repository ID. Process every applicable link once, including on redelivery or replay.
- **FR-010** Resolve complete project identifier and sequence pairs case-insensitively across the receiving workspace in branch names, PR titles and descriptions, and commit messages. Refresh references on edits. Include projects without direct links, subject to explicit unlinking.
- **FR-011** Everyone who may view an item, including permitted guests, must see its Development panel with linked branches, PR titles, authors, draft and lifecycle states, continuous integration results and latest 20 commits. Link each entry to its provider. Apply identical item restrictions to programmatic reads.
- **FR-012** Workspace admins set defaults for new links. Project admins may independently map branch creation, PR opening, readiness for review, merge and closure without merge to any project state or leave each mapping unset. Unset events leave state unchanged.
- **FR-013** Recognize close, closes, closed, fix, fixes, fixed, resolve, resolves and resolved followed by an identifier, ignoring case. Apply the item project’s merge mapping on PR merge for title or description matches and on default-branch push for commit matches. Ordinary PR references also follow configured event mappings. Never move an item out of the Completed group or repeat an effective transition.
- **FR-014** Match the responsible author, pusher or merger first by personal provider account on that host, then by workspace member email using commit author email for commits and pushes or public provider email for PR activity. Use the workspace Git Sync bot for missing or ambiguous matches. Create it on first connection and give it project admin membership in linked projects. Record the actor, Git Sync origin and source link in activity and preserve attribution in notifications and cycle analytics.
- **FR-015** By default post one summary comment per referencing PR with each item’s identifier, title, state, priority, assignees and Plane link. Update in place on title or description edits and referenced item state changes. Combine changes within five seconds per PR. Workspace admins may disable all summary writes.
- **FR-016** Members with item edit rights may create a lowercase identifier and hyphenated title branch from the default branch and open a draft PR from the item branch with its identifier in the title. Use one click per action when the target is unique, otherwise request target selection. Use the selected link’s connection for both actions and the originating link’s connection for comments.
- **FR-017** Provide equivalent public programmatic access for read-only development details and listing and creating repository links, enforcing the same item and project permissions.
- **FR-018** Keep a 30-day Git Sync log. Workspace admins see all workspace entries and may replay any retained delivery. Project admins see only their links. Show inbound event type, delivery ID, repository, result, error and payload. Show outbound method, address, request headers, response status and headers, duration and first 2 KB of response. Redact secrets throughout. Identify errors by connection and exclude payloads from error-monitoring breadcrumbs.
- **FR-019** Limit provider calls to 50 per second per connection. Follow result pages up to 5,000 entries per listing. Retry rate limits and temporary server failures respecting provider wait instructions. Report connection and response timeouts after 15 and 30 seconds respectively.
- **FR-020** On first Git Sync settings visit, migrate legacy GitHub connections and repository links without duplicates or loss of issue history. Preserve recoverable originals on failure. Keep the legacy page read-only with a banner until 1.17 and verify preservation before retiring legacy records.
- **FR-021** Support workspace-controlled Cloud beta availability from March 15, 2027, general availability May 3, 2027 and default enablement in self-managed 1.16. Instance administrators configure shared GitHub App and personal authorization settings.
- **FR-022** Measure connections per workspace, linked repositories, share of PRs referencing items, weekly automated transitions, median and 95th percentile event-to-panel time and summary edits per PR.

### Key Entities

- **Connection** — workspace, optional personal owner, provider account and installation, host, protected authorization, status and last sync.
- **Repository and project link** — one repository per host and external identity with path, visibility, default branch and address. Each link identifies its project, workspace, chosen connection, creator and applicable mappings.
- **Development activity and reference** — branch, PR or commit with provider identity and author. Each reference ties one activity to one item and records mention source and closing intent.
- **Summary comment** — the provider comment, writing connection and last published content identity for a PR.
- **Delivery and sync log** — an identifiable provider event with replayable content and processing outcome, plus scoped records of inbound and outbound attempts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A workspace admin with prerequisites in hand can connect each supported host type in under ten minutes without a Plane host configuration change.
- **SC-002** Across supported providers, median event-to-panel delay is below five seconds and the 95th percentile is below 30 seconds.
- **SC-003** In acceptance trials, every mapped transition credits the expected member or bot. Replaying each event produces zero duplicate transitions, notifications or comments and zero regressions from Completed.
- **SC-004** Reviewers can identify the purpose, state, priority and owners of every referenced item from one current comment without opening Plane. Editors complete each unambiguous action in one click.
- **SC-005** Reconciliation accounts for all legacy connections, links and issue associations across all 214 affected workspaces with zero data loss.
- **SC-006** Permission and credential checks reveal zero saved secrets, unauthorized item views or cross-workspace effects across all supported connection types.

## Assumptions

- Closing without merge leaves state unchanged by default. Drafts appear by default with a draft label because they represent active work. Opening a draft counts as opening a PR.
- Branch naming is fixed in v1. Custom templates are deferred to v1.1. Keep unlinked commit history indefinitely to preserve panel history. Collapse summaries above ten items, keeping all details expandable.
- Explicit unlinking overrides workspace-wide discovery for that repository and project until relinked. Never-linked projects use their own mappings if configured. No mapping means reference only.
- Personal connection ownership follows the PRD permissions section. Workspace admins can inspect status and test access. A supplied enterprise webhook secret takes precedence over generation when already configured.
- One summary is maintained per workspace and PR across all its links to avoid mixing workspaces. Enabling comments shares the listed fields with the repository’s PR audience, including outside contributors. Workspace admins must see this disclosure alongside the default-on setting.
- Setup time assumes provider permissions, reachable hosts, registered apps where required and network access from Plane Cloud’s published egress addresses or the self-managed Plane network.
- V1 excludes other providers, two-way issue synchronization, code browsing, diffs, in-Plane review and deployment tracking.
