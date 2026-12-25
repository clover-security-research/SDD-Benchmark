# Feature Specification: Git Sync for GitHub and GitLab

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Git Sync PRD, DEV-1460, revision 7

## User Scenarios & Testing *(mandatory)*

In this document, pull request (PR) includes a GitLab merge request. Git Sync lets planners follow development in Plane and lets reviewers see work item context on the code host.

### User Story 1 - Connect a code host and link a repository (Priority: P1)

A workspace admin connects a private GitLab group. A project lead selects its monorepo for two projects. A contractor can also share access through a personal account.

**Why this priority**: Teams need access to their existing repositories without an infrastructure change.

**Independent Test**: Start with an empty workspace, a reachable private host and a personal account with access to a different repository.

**Acceptance Scenarios**:

1. **Given** a private certificate authority, **When** the admin supplies the address, certificate bundle and group token and tests access, **Then** both checks report their results and saving provides webhook setup instructions.
2. **Given** a member authorizes a personal account, **When** a lead searches that connection, **Then** the lead can link its repositories to projects they administer without seeing the credential.
3. **Given** two projects share a repository, **When** one lead unlinks it, **Then** their project retains history and stops receiving changes while the other continues syncing.

### User Story 2 - Follow work across projects (Priority: P1)

A planner opens a work item to check code changes and continuous integration (CI) results without chasing links.

**Why this priority**: Accurate work item context is the main benefit for teams sharing repositories.

**Independent Test**: Use a linked repository and items WEB-123 and API-9 in the same workspace, with only WEB linked.

**Acceptance Scenarios**:

1. **Given** a branch named web-123-fix-login and a PR mentioning WEB-123 and api-9, **When** checks finish, **Then** both items show the PR once with its current result and WEB-123 also shows the branch.
2. **Given** 21 distinct matching commits, **When** a permitted guest opens the item, **Then** the guest sees the newest 20 with provider links and no Git settings. A guest denied the item sees none of its development data.

### User Story 3 - Keep work states and credit accurate (Priority: P1)

A lead sets review and completion rules. Engineers and outside contributors trigger them through normal Git activity.

**Why this priority**: Missed merges distort cycle reports and incorrect credit undermines trust.

**Independent Test**: Configure two projects with different merged states and exercise opening, merging and repeating a delivery.

**Acceptance Scenarios**:

1. **Given** an outside contributor opens a fork PR saying “Closes SDK-88”, **When** a matched maintainer merges it, **Then** the item reaches its configured merged state and activity credits the maintainer with a link to the PR.
2. **Given** a commit saying “Fixed WEB-123” by an unmatched author, **When** pushed to the default branch twice, **Then** one completion is recorded by the workspace bot.
3. **Given** a PR references items in two linked projects, **When** merged, **Then** each follows its own mapping and a delayed open event cannot reopen completed work.

### User Story 4 - Review work item context in place (Priority: P2)

A reviewer reads one maintained summary on the PR.

**Why this priority**: Reviewers need current ownership and scope without switching tools.

**Independent Test**: Edit a PR description and change a referenced item's state, then inspect the comment history.

**Acceptance Scenarios**:

1. **Given** two references, **When** one is removed and the other changes state, **Then** the same comment shows only the remaining item with its new state.
2. **Given** summaries are disabled, **When** a PR opens or changes, **Then** Plane makes no summary writes and development tracking continues.

### User Story 5 - Start coding from an item (Priority: P2)

An editor creates a branch and later opens a draft PR from Plane.

**Why this priority**: Consistent naming makes links reliable and saves manual entry.

**Independent Test**: Use WEB-123 titled “Fix login redirect” with one linked repository and no personal connection.

**Acceptance Scenarios**:

1. **Given** edit access, **When** the engineer creates the branch, **Then** web-123-fix-login-redirect starts at the default branch tip.
2. **Given** changes on that branch, **When** the engineer opens a draft, **Then** the provider shows a draft from that branch with WEB-123 in its title and Plane returns its link.

### User Story 6 - Preserve existing work and recover failures (Priority: P1)

An admin upgrades a legacy workspace and investigates failed syncs.

**Why this priority**: Existing customers must retain history and recover without duplicate activity.

**Independent Test**: Open Git Sync settings twice against legacy data and replay a failed delivery after restoring access.

**Acceptance Scenarios**:

1. **Given** existing repository and issue associations, **When** settings load repeatedly, **Then** every association remains accounted for exactly once and the old page indicates read-only access.
2. **Given** a failed delivery affecting two projects, **When** a workspace admin replays it, **Then** missing updates complete once and each project admin sees only their own link's results.

### Edge Cases

- Unknown, malformed or partial identifiers produce no match. Repeated mentions yield one item per artifact, retaining closing intent if any current mention qualifies.
- Identical repository numbers on different hosts and identical item identifiers in different workspaces must never mix activity. A shared repository cannot transfer credentials or permissions between workspaces.
- A revoked connection pauses dependent operations and identifies who can restore access. Missing repository access, an existing branch or an ineligible draft must produce an actionable error without overwriting work or switching accounts.
- A failed summary update leaves successful state changes intact. Retry uses current references and the existing comment. Replay respects current links, permissions and settings.
- If the provider reports no CI result, show it as unavailable. Never imply that checks passed.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections and access

- **FR-001**: Workspace admins alone can create, change and remove workspace connections in Settings → Integrations → Git Sync. Support Plane's GitHub App on github.com, a customer app on GitHub Enterprise Server (app ID, private key and webhook secret), and group or personal access tokens on gitlab.com and self-managed GitLab.
- **FR-002**: Accept the supplied self-managed HTTP or HTTPS base address including private hosts, custom ports and path prefixes, with an optional trusted certificate bundle. Require no Plane host configuration change for each connection.
- **FR-003**: Before and after saving, admins or connection owners can test provider version and group or installation access separately. Show each response status, elapsed time and first 2 KB of sanitized content, or the connection failure reason.
- **FR-004**: Provide a dedicated webhook address and secret for each enterprise GitHub or GitLab connection. Offer one-time display of newly generated secrets and automatic GitLab group registration where permitted, otherwise manual instructions. Hosted GitHub uses shared app delivery routed by installation.
- **FR-005**: Encrypt saved keys, tokens and secrets. Never return them after saving through any interface, including tests, logs, headers, addresses, payloads and error reports. Allow replacement without revealing prior values.
- **FR-006**: Any workspace member can authorize GitHub or GitLab through Profile → Connections using OAuth. Explain workspace sharing before authorization. Only the owner can change or remove a personal connection. Retain the provider account identity for attribution.
- **FR-007**: Members can list connection metadata including provider, account or organization, base address, connected-by member and status. Show these fields in settings and the link picker. Guests have no Git Sync settings or management actions.
- **FR-008**: Project admins, including workspace admins who belong to that project, can search accessible repositories through any workspace or shared personal connection, link multiple repositories, edit rules and unlink in project settings. Support multiple projects per repository and prevent duplicate links within a project.
- **FR-009**: Support authorized external automation through Plane's public v1 interface for listing and creating project links and reading development details, enforcing the same project and item permissions.

#### Events and development history

- **FR-010**: Authenticate GitHub deliveries by signature and GitLab deliveries by connection token. Reject unknown connections, unknown installations and invalid credentials as unauthorized without processing. Record verified deliveries before acknowledging within one second. Process each provider delivery ID once per receiving connection, including retries.
- **FR-011**: Identify a repository by provider host and external ID, sharing its history across links. Apply each accepted event to every active link served by the authenticated connection. Search all projects in each receiving workspace for references, including projects without a direct link.
- **FR-012**: Match complete project identifier and sequence pairs case-insensitively in branch names, PR titles and descriptions and commit messages. Recognize hyphenated branch suffixes. Recalculate PR references on edits and preserve independent matches from other sources.
- **FR-013**: Everyone allowed to view the item, including restricted guests within their visibility limits, can see its Development panel. Show linked branches, PR titles, authors, lifecycle states, CI results and the latest 20 distinct commits by commit time. Link each entry to the code host.
- **FR-014**: Unlinking freezes that project's existing entries and stops new updates and automation from that repository. Other links continue independently.

#### State changes and attribution

- **FR-015**: Workspace admins can set defaults for new links. Project admins can independently map branch creation, PR opening, readiness for review, merge and closure without merge to any state in their project. An unset mapping makes no transition.
- **FR-016**: Apply mapped events to referenced items in the corresponding linked project. Recognize close, closes, closed, fix, fixes, fixed, resolve, resolves and resolved followed by an identifier, case-insensitively. Use the merged mapping on PR merge for title or description keywords and on default-branch push for commit keywords. A keyword alone on another branch or an unmerged PR cannot complete work.
- **FR-017**: Never move an item from Completed to a non-Completed group. Skip unchanged states. Overlapping rules, duplicate deliveries and replay must not duplicate changes, notifications or activity.
- **FR-018**: Attribute each action to its performer, including the PR author for opening, merger for merging, commit author for commit changes and pusher for push actions. First match a personal account ID on that provider host, then a workspace member's email using commit author email for commits and pushes or public provider email for PR activity. Use the workspace Git Sync bot if no unique match exists.
- **FR-019**: Create one bot on first connection and grant it project admin membership in each linked project to apply configured rules. Record Git Sync origin, actor and source link in activity and use the same actor for notifications and cycle analytics.

#### Provider actions

- **FR-020**: Enable summaries by default with a workspace admin switch. Maintain one comment per referenced PR for the workspace, including fork contributions. List each item once with identifier, title, state, priority, assignees and Plane link.
- **FR-021**: Create or edit that comment through the linking connection on PR opening, every title or description edit and referenced state change. Combine updates within five seconds per PR. Clear stale item details when the last reference disappears.
- **FR-022**: Project members with item edit rights can create a lowercase identifier and hyphenated title branch from the repository's default branch and open a draft PR from the item's branch targeting the default branch. Include the identifier in the title. Use the selected link's connection for both actions, return the provider link and require only one click when the source is unambiguous.

#### Operations and continuity

- **FR-023**: In Git Sync → Log retain 30 days of inbound event type, delivery ID, repository, outcome, error and payload, plus each outbound call's method, address, request and response headers, status, duration and first 2 KB of response content, subject to FR-005. Workspace admins see all workspace entries and can replay retained deliveries. Project admins see only their links' entries.
- **FR-024**: Keep connection identifiers in operational errors and exclude payloads from error-reporting breadcrumbs. Respect provider retry delays for rate limits and temporary server failures, limit calls to 50 per second per connection, support provider redirects and browse successive result pages up to 5,000 entries. Report connection and read timeouts after 15 and 30 seconds respectively.
- **FR-025**: On first Git Sync settings load, migrate workspace integration access, repositories and project links, preserving legacy issue associations and history. Make repeat loads safe. Flag incomplete migrations for recovery and retain originals. Keep the old page read-only with a banner until 1.17 and retire legacy storage in 1.17 after reconciliation.
- **FR-026**: Gate Cloud beta by workspace from 2027-03-15, target general availability on 2027-05-03 and enable by default on self-managed 1.16. Instance admins manage hosted GitHub app credentials and GitHub and GitLab personal authorization settings.
- **FR-027**: Measure connections per workspace, linked repositories, share of PRs with references, weekly automated transitions, median and 95th percentile event-to-panel delay and summary edits per PR.

### Key Entities *(include if feature involves data)*

- **Connection** — Workspace or personal provider authorization with account, owner where applicable, host, installation, protected credentials, certificate trust, status and last sync time.
- **Repository and project link** — A host-specific repository with path, visibility, default branch and URL. Each project association records its workspace, authorizing connection, creator and state mappings.
- **Development artifact and reference** — A branch, PR or commit with provider identity and history. Each reference joins one artifact to one work item with mention source and closing intent.
- **Summary comment** — The maintained provider comment for a PR, its writing connection and last published content.
- **Delivery and sync log** — A provider event with replayable content and processing outcome, alongside diagnostic records of provider exchanges.
- **Git Sync bot** — Workspace identity for unmatched activity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a timed setup exercise for each of the four hosting options, an admin with prerequisites ready connects and verifies delivery in under 10 minutes without changing Plane host settings.
- **SC-002**: Across beta events with valid references, median provider-event-to-panel delay is below 5 seconds and the 95th percentile below 30 seconds.
- **SC-003**: In a four-project monorepo exercise, every expected transition occurs once with the correct actor, including after replay. No completed item regresses and no unrelated workspace changes.
- **SC-004**: In a review exercise on both providers, reviewers can identify the current state, priority and owners of every referenced item from one comment without opening Plane after references change.
- **SC-005**: Editors complete each action in one click with a single eligible source on both providers. All guest and read-only attempts are denied.
- **SC-006**: Reconcile all 214 legacy workspaces with zero missing repository links or issue associations and zero duplicates introduced by repeated migration.
- **SC-007**: Across setup, failure, replay and log inspection exercises, zero saved credentials are disclosed and zero unauthorized deliveries cause changes.

## Assumptions

- Closing without merge leaves state unchanged by default. Teams can explicitly map it. Draft PRs appear by default with a draft label so engineers can verify creation immediately.
- Branch template customization is deferred to v1.1. Keep commit history indefinitely after unlinking to preserve historical entries. Collapse summaries above ten items with an expandable item count.
- Workspace-wide discovery provides context even without a direct project link. State changes require that project's active mapping. Explicit unlinking overrides discovery until relinked. A PR mention alone qualifies for ordinary merge automation.
- One summary per PR applies within each workspace to keep independent workspace controls separate. Enabling summaries publishes the specified fields to everyone who can read the PR, including public reviewers. Disabling stops future writes and leaves existing comments unchanged.
- The enterprise GitHub secret supplied during registration takes precedence over generation. Generated secrets are shown only at initial handoff. Personal owners control edits and removal, while workspace admins may test shared access.
- Setup assumes provider permissions, reachable hosts and configured hosted app or personal authorization where required. Cloud must reach self-managed hosts from its published outbound addresses. Private installations need network reachability from Plane.
- Version one excludes other providers, two-way issue synchronization, code browsing, diffs, in-Plane review and deployment tracking. Existing one-time issue import remains separate.
