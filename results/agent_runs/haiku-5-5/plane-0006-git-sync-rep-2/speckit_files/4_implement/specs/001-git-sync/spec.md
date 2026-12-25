# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync` (directory name only; no git branch was created, because no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Git Sync — GitHub & GitLab Development Integration' (doc rev 7, approved for build)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a code host and link repositories to a project (Priority: P1)

A workspace admin connects GitHub (github.com or GitHub Enterprise Server) or GitLab (gitlab.com or self-managed) to the workspace. The admin enters the host's address and a credential, tests the connection, and saves it. No change to the infrastructure that runs Plane is needed, even when the host sits on a private network. A project admin then links one or more repositories from that connection to their project and chooses how PR events map to the project's states.

**Why this priority**: Nothing else in Git Sync works until a connection and a repository link exist. Self-managed hosts on private networks are the main blocker for the enterprise segment, so connecting them without infrastructure changes is part of the first slice.

**Independent Test**: Can be fully tested by connecting a self-managed GitLab instance reachable only on a private network, running the connection test, linking one of its repositories to a project, and confirming the repository appears in that project's Git Sync settings with the chosen state mapping.

**Acceptance Scenarios**:

1. **Given** a workspace admin on the Git Sync settings page, **When** they add a self-managed GitLab connection with a private-network base URL and a valid token, and run the connection test, **Then** the test shows, for each provider call, the HTTP status, the elapsed time and the first 2 KB of the response, and the connection is saved only after the admin confirms it.
2. **Given** a connection test where the token is wrong, **When** the test runs, **Then** the result clearly distinguishes an authentication failure from a sign-in page, a proxy error page or an unreachable address, so the admin can see which one occurred.
3. **Given** a saved connection, **When** the admin views it again, **Then** the token, private key, and webhook secret are never displayed; only their configured/not-configured status is shown.
4. **Given** a project admin on a project's Git Sync settings, **When** they choose a connection and then a repository from that connection's repository list and confirm, **Then** the repository is linked to the project and events for it begin to be processed for that project.
5. **Given** a project admin linking a repository, **When** they set "PR opened → In Review" and "PR merged → Done", **Then** those mappings are saved for the project and apply only to that project's states.
6. **Given** a repository already linked to another project in the workspace, **When** a project admin links the same repository to a second project, **Then** both projects are linked, and the repository's data is stored once.

---

### User Story 2 - See branches, pull requests and commits on the work item (Priority: P1)

An engineer who mentions a work item identifier (for example `WEB-123`) in a branch name, PR/MR title or description, or commit message sees that branch, PR/MR or commit appear in the Development panel of the work item within 30 seconds of the provider event. Identifiers are recognized even when the item belongs to a different project than the repository's linked project.

**Why this priority**: This is the core value of Git Sync: the work item shows the code that serves it, with no copy-paste.

**Independent Test**: Can be fully tested by pushing a branch named after a work item, opening a PR whose title references a work item in a different project from the linked one, and checking the Development panel of that work item.

**Acceptance Scenarios**:

1. **Given** a repository linked to a project, **When** an engineer pushes a branch named `web-123-fix-login-redirect`, **Then** the branch appears in the Development panel of `WEB-123` within 30 seconds of the provider event.
2. **Given** a PR whose title references an item in project `API` while the repository is linked only to project `WEB`, **When** the PR is opened, **Then** the PR appears in the Development panel of the `API` item.
3. **Given** a work item with linked development activity, **When** the panel is viewed, **Then** it lists linked branches, PRs/MRs (with title, author, state and CI status) and the most recent 20 commits, each linking to the item on the code host.
4. **Given** a user who can view a work item but is a restricted guest, **When** they view that item, **Then** the Development panel is visible only if they could see the item itself under the workspace's existing guest rules.
5. **Given** a commit message that references `WEB-123`, **When** the commit is pushed, **Then** the commit appears in the Development panel of `WEB-123`.
6. **Given** a reference to an identifier that does not exist in the workspace, **When** the event is processed, **Then** nothing is linked and no error is shown to members.

---

### User Story 3 - Move work items through states as pull requests change (Priority: P1)

When a pull request is opened, marked ready for review, merged or closed without merge, the work items it references move to the state the project has mapped to that event. A PR whose title or description contains a closing keyword (for example `Fixes WEB-123`) moves the item to the project's merged state when it merges. Each change is credited to the person who did the work, so the activity feed, notifications and cycle analytics name that person. When no Plane user can be matched, the change is credited to the workspace's Git Sync bot user.

**Why this priority**: Automatic state changes remove the "forgot to move it to Done" problem and keep cycle burndown accurate.

**Independent Test**: Can be fully tested by opening a PR that says `Fixes WEB-123` from an engineer whose Plane email matches the PR author's public email, merging it, and confirming the item moves to Done with the activity attributed to that engineer.

**Acceptance Scenarios**:

1. **Given** a project with "PR opened → In Review" mapped, **When** a PR referencing `WEB-123` is opened, **Then** `WEB-123` moves to In Review and the activity names the PR author and links to the PR.
2. **Given** a PR whose description says `Closes SDK-88`, opened by a contributor with no Plane account, **When** the PR is merged, **Then** `SDK-88` moves to the project's merged state and the change is credited to the Git Sync bot user.
3. **Given** a work item already in a state of the *Completed* group, **When** a PR referencing it is reopened or its state event arrives, **Then** the item is not moved backwards out of the Completed group.
4. **Given** the same provider event delivered more than once, **When** it is processed again, **Then** the work item's state and activity history show one change, not two.
5. **Given** a PR referencing `WEB-123` is closed without merge, **When** the event is processed, **Then** `WEB-123` stays in its current state (unless the project mapped "PR closed without merge" to a state).
6. **Given** an engineer has a personal connection for the same provider account as the PR author, **When** the PR merges, **Then** the change is credited to that engineer before any email-based match is considered.

---

### User Story 4 - Reviewers see work item context on the pull request (Priority: P2)

For every PR/MR that references at least one work item, Plane keeps a single comment on the PR up to date. The comment lists, for each referenced item, its identifier, title, state, priority, assignee(s) and a link to the item in Plane. The comment is updated when the PR title or description changes and when a referenced item changes state. A workspace admin can turn this off for the whole workspace.

**Why this priority**: It gives reviewers context in the code host, which the Kestrel and Fernhill design partners asked for, but the panel and automation deliver value without it.

**Independent Test**: Can be fully tested by opening a PR that references two work items, confirming a single comment lists both, then changing one item's state in Plane and confirming the same comment is edited in place.

**Acceptance Scenarios**:

1. **Given** a PR referencing `SDK-88`, **When** the PR is opened, **Then** exactly one summary comment appears on the PR listing `SDK-88` with its title, state, priority, assignee(s) and a link.
2. **Given** a summary comment already exists, **When** the PR description gains a reference to another item, **Then** the same comment is edited to include the new item; no second comment is created.
3. **Given** a referenced item changes state in Plane, **When** the change is saved, **Then** the summary comment reflects the new state.
4. **Given** a summary comment listing more than 10 items, **When** it is rendered, **Then** the item list is collapsed behind a disclosure control, with the count visible.
5. **Given** a workspace admin has turned the summary comment off, **When** a PR referencing items is opened, **Then** no summary comment is created or edited.

---

### User Story 5 - Create a branch or a draft pull request from a work item (Priority: P2)

A member who can edit a work item clicks "Create branch" to create a branch named from the item's identifier and title on the linked repository's default branch. They can then click "Open draft PR" to open a draft PR from that branch, with the item's identifier in the title. Both actions are performed with a connection that has access to the repository, so the member does not need access to the code host themselves.

**Why this priority**: One-click branch and PR creation saves setup time and keeps naming consistent, but engineers can still work with the mentions-based flow without it.

**Independent Test**: Can be fully tested by clicking "Create branch" on a work item titled "Fix login redirect" in a linked repository, confirming the branch `web-123-fix-login-redirect` appears on the host, then clicking "Open draft PR" and confirming a draft PR with `WEB-123` in the title appears in the Development panel.

**Acceptance Scenarios**:

1. **Given** a member who can edit `WEB-123` and a project with a linked repository, **When** they click "Create branch", **Then** the branch `web-123-fix-login-redirect` is created from the repository's default branch and appears in the Development panel.
2. **Given** a branch with that name already exists, **When** the member clicks "Create branch", **Then** the member sees a clear message that the branch already exists and no branch is overwritten.
3. **Given** a branch for the item exists, **When** the member clicks "Open draft PR", **Then** a draft PR is opened from that branch with the item's identifier in its title.
4. **Given** a member who can view but not edit a work item, **When** they look at the actions, **Then** "Create branch" and "Open draft PR" are not available to them.

---

### User Story 6 - Connect a personal account (Priority: P2)

Any workspace member can connect their own GitHub or GitLab account from their profile settings. A personal connection is listed with the workspace connections and can be used by project admins to link repositories that only that person can reach. It also identifies the member as the author of their Git activity, so their changes are credited to them without relying on a matching email address.

**Why this priority**: Personal connections attribute work for engineers who connect an account and make repositories reachable that the workspace connection cannot see. Most engineers will not connect one, so the email-based path (User Story 3) carries the rest.

**Independent Test**: Can be fully tested by a member connecting their personal GitHub account, a project admin linking a repository through that personal connection, and the member's PR merge then moving a work item with the change credited to that member.

**Acceptance Scenarios**:

1. **Given** a member on their profile's Connections page, **When** they complete the provider's authorization flow, **Then** a personal connection is created for them and listed with the account name and status.
2. **Given** a personal connection, **When** another member views the connection list, **Then** they can see the provider, the account name, who connected it and its status, but not its credentials.
3. **Given** a member who removes their personal connection, **When** repository links depend on it, **Then** those links are marked "connection removed", stop producing new events, and the project admin is told which links need a new connection.
4. **Given** a personal connection whose account is used as a PR author, **When** the PR merges, **Then** the state change is credited to that member.

---

### User Story 7 - Diagnose and replay integration activity (Priority: P2)

A workspace admin opens the Git Sync sync log to see every inbound provider delivery (event type, delivery identifier, repository, result, error and payload) and every outbound call Plane made to the provider (method, address, request headers, response status, response headers, duration and the first 2 KB of the response body). The admin can replay an inbound delivery. Project admins see the entries for their project's links.

**Why this priority**: Admins of self-managed and proxied instances need this to fix integrations, but the feature works without it.

**Independent Test**: Can be fully tested by triggering a provider event on a linked repository, finding its delivery in the sync log, replaying it, and confirming that the replay does not create duplicate activity.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they open the sync log, **Then** they see inbound deliveries and outbound provider calls for all connections, newest first.
2. **Given** a project admin, **When** they open the sync log, **Then** they see only entries relating to repositories linked to their projects.
3. **Given** an inbound delivery that failed, **When** an admin replays it, **Then** it is processed again and the outcome is recorded as a new log entry.
4. **Given** an outbound call whose request contained a credential, **When** it is shown in the log, **Then** the credential value is removed from the recorded request headers.
5. **Given** log entries older than 30 days, **When** the retention period passes, **Then** they are no longer shown.

---

### User Story 8 - Existing GitHub integration users move to Git Sync without losing data (Priority: P2)

Workspaces using the legacy GitHub integration are migrated to Git Sync when they first open the Git Sync settings page. Their existing repository mirrors and linked projects are preserved as Git Sync connections and repository links. The old settings page shows a read-only notice until the legacy integration is removed.

**Why this priority**: 214 workspaces depend on the legacy integration; losing their links would be a regression, but the number of affected workspaces is smaller than the new-user flows.

**Independent Test**: Can be fully tested by taking a workspace with a legacy GitHub integration and at least one linked repository, opening Git Sync settings, and confirming that the connection and the repository link exist with the same repository and project, and that the legacy page shows the read-only notice.

**Acceptance Scenarios**:

1. **Given** a workspace with a legacy GitHub integration, **When** a member with admin rights first opens Git Sync settings, **Then** a connection and repository links equivalent to the legacy ones are created, and no legacy repository link is lost.
2. **Given** a migrated workspace, **When** an admin opens the legacy integration page, **Then** it is read-only and shows a notice pointing to Git Sync.
3. **Given** a migration that fails for one repository, **When** it runs, **Then** the other repositories are still migrated and the failed one is reported in the sync log with the reason.

---

### Edge Cases

- A PR references two work items in projects with different state mappings: each item moves according to its own project's mapping.
- A repository is linked to two projects that map the same event to different states: each project's item moves to its own mapping; there is no cross-project conflict.
- A repository is unlinked from a project: new events stop for that project, but its existing Development-panel entries remain as history.
- A provider event arrives for a repository that no project is linked to: it is recorded in the sync log and no work item is changed.
- A webhook arrives with a wrong secret or for an unknown connection: it is rejected and recorded as rejected, with no change to any work item.
- A PR is retitled to remove a work item reference: the reference is removed from the Development panel and from the summary comment; any state already applied is not reverted.
- A commit author's email matches more than one workspace member: no automatic match is made and the change is credited to the Git Sync bot user.
- A provider rate-limits Plane (HTTP 429 or 5xx): outbound calls are retried with waiting, and write-back to the PR summary comment is batched so that one PR receives at most one edit per 5 seconds.
- A list of repositories on a connection exceeds 5,000 entries: the repository picker shows the first 5,000 results and asks the admin to narrow the search.
- A self-managed host uses an internal certificate authority: the admin can upload a CA bundle; connections without it use the system's trusted certificates.
- A draft PR is opened: it appears in the Development panel, labelled as a draft, and does not trigger "PR opened" or "PR ready for review" mappings until it is marked ready for review.
- A PR is closed and reopened: the state mappings for each event apply once per event, and the item is not moved backwards out of a Completed-group state.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Workspace admins MUST be able to create connections to GitHub.com, GitHub Enterprise Server, gitlab.com and self-managed GitLab.
- **FR-002**: For GitHub Enterprise Server and self-managed GitLab, the admin MUST be able to enter a base address, which Plane MUST use exactly as entered (HTTP or HTTPS, any host name, IP address or port), so that instances on private networks work without any change to the infrastructure that runs Plane.
- **FR-003**: The admin MUST be able to upload an optional certificate authority bundle for a connection, used only for that connection's calls.
- **FR-004**: The admin MUST be able to run a connection test that reports, for each provider call made, the HTTP status, the elapsed time and the first 2 KB of the response, before the connection is saved.
- **FR-005**: Each GitHub Enterprise Server or self-managed GitLab connection MUST have its own webhook address and a generated webhook secret; the secret MUST be shown to the admin once, at creation time. GitHub.com events MUST be received through the single shared GitHub App address.
- **FR-006**: If the provider credential has permission to register webhooks, Plane MUST register the webhook automatically on save and report whether it succeeded; otherwise Plane MUST show the webhook address and secret so the admin can register it manually.
- **FR-007**: Credentials (access tokens, app private keys, refresh tokens), webhook secrets and any other provider secret MUST be stored encrypted and MUST NOT be displayed or returned after they are saved; only a configured/not-configured status may be shown. Replacing a credential MUST be possible without re-entering the other settings.
- **FR-008**: Any workspace member MUST be able to connect their own GitHub or GitLab account through the provider's authorization flow from their profile settings, creating a personal connection owned by that member.
- **FR-009**: Personal connections MUST be usable by project admins to link repositories, and MUST be removable by their owner.
- **FR-010**: The connection list (in Git Sync settings and in the repository-link picker) MUST show, for each connection: provider, account or organization name, base address, who connected it, and status. Credentials MUST NOT appear.
- **FR-011**: A connection that stops working (for example, a revoked token) MUST be marked with a status that tells members who connected it, so that they can re-authorize it.

**Repository links**

- **FR-012**: Project admins MUST be able to link repositories to their project by choosing a connection, then a repository from a searchable list of the repositories that connection can see.
- **FR-013**: A repository MUST be linkable to any number of projects, in any workspace on the same Plane instance, and its activity MUST be stored once regardless of how many links it has.
- **FR-014**: Unlinking a repository from a project MUST stop new events for that project. Development-panel entries already created for that project MUST remain.
- **FR-015**: Each repository link MUST record the connection it was made through. If that connection is removed, the link MUST be marked "connection removed" and stop producing events until a project admin links the repository again.

**References and the Development panel**

- **FR-016**: Plane MUST recognize work item identifiers in the form `<PROJECT IDENTIFIER>-<number>` (case-insensitive) in branch names, PR/MR titles and descriptions, and commit messages.
- **FR-017**: Identifiers MUST be resolved against all projects in the workspace, not only the projects linked to the repository.
- **FR-018**: Plane MUST ignore identifiers that do not match an existing work item in the workspace, without showing an error to members.
- **FR-019**: Each work item MUST have a Development panel listing its linked branches, PRs/MRs (title, author, state, CI status), and its most recent 20 commits, each linking to the code host.
- **FR-020**: Draft PRs MUST appear in the Development panel, labelled as drafts. Each project MUST be able to hide draft PRs from its work items' Development panels.
- **FR-021**: The Development panel MUST be visible to exactly the users who can view the work item, including the restricted-guest rule.
- **FR-022**: Links from a reference MUST be shown within 30 seconds of the provider event for at least 95% of events; the median MUST be under 5 seconds.

**State automation**

- **FR-023**: Each project's admin MUST be able to map each of these PR events to a state of that project, each mapping being optional: branch created, PR opened, PR ready for review, PR merged, PR closed without merge.
- **FR-024**: A closing keyword (`close`, `closes`, `closed`, `fix`, `fixes`, `fixed`, `resolve`, `resolves`, `resolved`) followed by a work item identifier in a PR title or description MUST move that item to the project's merged state when the PR merges. A commit message pushed to the repository's default branch containing such a keyword MUST do the same on push.
- **FR-025**: Automation MUST NOT move a work item out of a state in the Completed group.
- **FR-026**: Automation MUST be idempotent: the same provider event processed more than once MUST produce no additional state change or activity.
- **FR-027**: Each automated state change MUST be credited to the matched Plane user (see FR-030 to FR-032) and MUST appear in the work item's activity with a link to the PR or commit.
- **FR-028**: Closing a PR without merging MUST leave referenced work items in their current state unless the project has mapped "PR closed without merge" to a state.
- **FR-029**: Automation MUST apply each project's own state mappings when a PR references work items in several projects.

**Identity mapping**

- **FR-030**: For each Git activity (PR author, merger, commit author, pusher), Plane MUST first look for a member whose personal connection matches the provider account.
- **FR-031**: If no personal connection matches, Plane MUST look for a workspace member whose Plane email equals the commit author's email (for commits and pushes) or the provider account's public email (for PR events). If more than one member matches, no match is made.
- **FR-032**: If no member matches, the activity MUST be credited to the workspace's Git Sync bot user. The bot user MUST be created when the first connection is made and MUST be able to apply any state mapping the project configures.

**PR summary comment**

- **FR-033**: For each PR/MR that references at least one work item, Plane MUST keep exactly one summary comment on the PR and edit it in place as references change.
- **FR-034**: The summary comment MUST show, for each referenced item: identifier, title, state, priority, assignee(s) and a link to the item in Plane. When more than 10 items are listed, the list MUST be collapsed behind a disclosure control with the item count visible.
- **FR-035**: The summary comment MUST be updated after each PR title or description change and after each state change of a referenced item.
- **FR-036**: The summary comment MUST be created and edited through the connection the repository is linked through.
- **FR-037**: Workspace admins MUST be able to turn the summary comment off for the whole workspace. It is on by default.

**Actions from Plane**

- **FR-038**: Members who can edit a work item MUST be able to create a branch named `<identifier>-<slugified title>` from the linked repository's default branch. If the name is taken, Plane MUST report it and MUST NOT overwrite the existing branch.
- **FR-039**: Members who can edit a work item MUST be able to open a draft PR from the work item's branch, with the item's identifier in the title.
- **FR-040**: Both actions MUST be performed through the connection the repository link was made through, and MUST NOT require the member to have access to the code host.

**Event processing and reliability**

- **FR-041**: Plane MUST verify every inbound provider event against the secret or token of its connection (or the GitHub App secret for GitHub.com) and MUST reject unverifiable events without changing any data.
- **FR-042**: Plane MUST store each verified inbound event and de-duplicate deliveries by the provider's delivery identifier.
- **FR-043**: Events for a repository MUST be applied to every project the repository is linked to.
- **FR-044**: Plane MUST respond to a verified inbound event before it processes the event, so that the provider does not time out.
- **FR-045**: Plane MUST retry outbound provider calls on rate limiting and server errors, waiting as the provider instructs, and MUST keep the total outbound rate for one connection at or below 50 calls per second.
- **FR-046**: Plane MUST follow redirects returned by the provider and MUST follow pagination of list results until there is no further page or 5,000 items have been read.

**Sync log**

- **FR-047**: Workspace admins MUST be able to view a sync log of every inbound delivery (event type, delivery identifier, repository, result, error, payload) and every outbound provider call (method, address, request headers, response status, response headers, duration, first 2 KB of the response body).
- **FR-048**: Project admins MUST see sync log entries for the repositories linked to their projects.
- **FR-049**: Before storing a recorded request or response in the sync log, Plane MUST remove credential values from it, and MUST NOT record payloads in error reports.
- **FR-050**: Admins MUST be able to replay a stored inbound delivery; the replay MUST NOT create duplicate state changes or activity (FR-026).
- **FR-051**: Sync log entries MUST be kept for 30 days.

**Permissions and access**

- **FR-052**: Workspace connections MUST be created, edited and removed only by workspace admins. Personal connections MUST be edited and removed only by their owner.
- **FR-053**: Repository links and state mappings MUST be managed only by project admins of that project.
- **FR-054**: Creating a branch or draft PR MUST be available only to members who can edit the work item.
- **FR-055**: Guests MUST NOT see or change any Git Sync settings; they see only the Development panel of items they can view.

**Public API**

- **FR-056**: The public API (authenticated by API key) MUST expose the Development information of a work item as read-only, and MUST allow listing and creating repository links for a project, so that repository setup can be managed as code.

**Legacy migration**

- **FR-057**: The legacy GitHub integration's workspaces MUST be migrated to Git Sync, creating equivalent connections and repository links, when the Git Sync settings page is first opened by an admin, without losing any existing link.
- **FR-058**: The legacy integration's settings page MUST show a read-only notice pointing to Git Sync until the legacy integration is removed in release 1.17.

**Rollout and configuration**

- **FR-059**: Git Sync MUST be controlled by a workspace-level feature flag for Cloud beta. Self-managed releases MUST have it on by default.
- **FR-060**: The instance administrator MUST be able to configure the Plane GitHub App and the OAuth applications used for personal connections. No instance setting MUST be required to add a self-managed connection.
- **FR-061**: Workspace settings MUST include the summary comment switch (FR-037) and default state mappings for new links.

**Notifications and activity**

- **FR-062**: Automated state changes MUST be recorded in the activity feed with an origin marking them as coming from Git Sync and with the PR or commit URL.
- **FR-063**: Errors MUST be logged with the connection identifier so admins can correlate them with the sync log.

### Key Entities *(include if feature involves data)*

- **Git Connection**: A link between a workspace (or a single member, for a personal connection) and one code host account or installation. Holds the provider, the base address, the account name, the status, who connected it, and its encrypted credentials and secrets.
- **Git Repository**: A repository on a code host, stored once per host regardless of how many connections, workspaces or projects link it. Holds its name, default branch, visibility and web address.
- **Repository Link**: The association of a Git Repository with a project, made through a specific Git Connection, with the project's state mappings.
- **Git Branch, Pull Request and Commit**: Development records of a Git Repository, each with the provider's identifier, title or message, author, state, CI status and web address.
- **Work Item Reference**: The record that a branch, PR or commit mentions a work item, with the place it was mentioned (branch name, title, description or commit message) and whether it is a closing reference.
- **PR Summary Comment**: The one comment Plane keeps on a PR, linked to the PR and to the connection it is maintained through.
- **Inbound Delivery**: A stored provider event with its identifier, type, payload, processing result and any error; the basis for the sync log and for replay.
- **Sync Log Entry**: A recorded inbound delivery or outbound provider call, kept for 30 days.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can connect a self-managed Git host on a private network and link a repository to a project in under 10 minutes, without any change to the infrastructure that runs Plane.
- **SC-002**: At least 95% of provider events that reference a work item are visible on that work item within 30 seconds; the median is under 5 seconds.
- **SC-003**: 100% of saved credentials, private keys and webhook secrets are absent from every screen and every response after saving, as verified by test.
- **SC-004**: For PRs that reference a work item and whose author has a matching member email or personal connection, 95% of automated state changes and activity entries name that member as the actor.
- **SC-005**: Each pull request that references work items has exactly one summary comment, and the comment reflects the current state of every referenced item within 30 seconds of the change, in at least 95% of cases.
- **SC-006**: Replaying or re-delivering any provider event produces zero duplicate state changes or activity entries.
- **SC-007**: Engineers in the design-partner workspaces stop needing to paste PR links into work items; the share of PRs that reference a work item rises by at least 30% within 60 days of a workspace enabling Git Sync.
- **SC-008**: All 214 legacy GitHub integration workspaces keep every existing repository link after migration; zero links are lost in the migration check.
- **SC-009**: Members can create a branch or draft PR from a work item in one action, and the action completes within 10 seconds for at least 95% of attempts.

## Assumptions

Decisions below were taken in place of clarification questions, because nobody was available to answer them. Each is a reasonable default that can be changed later.

- **Scope of v1**: The feature covers every functional requirement of PRD rev 7 for GitHub.com, GitHub Enterprise Server, gitlab.com and self-managed GitLab. Bitbucket, Azure DevOps and Gitea, two-way issue sync, code browsing or review inside Plane, and deployment tracking are out of scope.
- **Open question 1 (PR closed without merge)**: Decided to leave the work item in its current state. The mapping is available for projects that want a different state.
- **Open question 2 (draft PRs)**: Decided to show draft PRs in the Development panel, labelled as drafts, with a per-project option to hide them (FR-020). This meets Kestrel's need without removing visibility for teams that want it.
- **Open question 3 (branch-name template)**: Decided that customization of the branch-name template is out of v1 and planned for v1.1. v1 uses the fixed `<identifier>-<slugified title>` format.
- **Open question 4 (retention of commit records for unlinked repositories)**: Decided to keep commit records for repositories that have no project link for 90 days, then remove them. Commits linked to a work item are kept with that item's history.
- **Open question 5 (collapsible summary comment)**: Decided that the summary comment is collapsed when it lists more than 10 items (FR-034).
- **Connection removed while links depend on it**: Links are marked "connection removed" and stop producing events (FR-015). Links are not deleted automatically, so no Development-panel history is lost.
- **Identity matching by email**: Matching uses the Plane email and the provider's public email only; a provider account without a public email is not matched by email and is credited to the bot user. Ambiguous matches are never resolved automatically (FR-031).
- **Retained history**: Development-panel history and activity are kept as long as the work item; only the sync log and unlinked-repository commit records have time limits (FR-051 and the open-question 4 decision).
- **Users and roles**: Workspace admin, project admin, project member, project guest and workspace members follow Plane's existing role model. "Project admin" includes workspace admins who are project members, as elsewhere in Plane.
- **Git Sync bot**: One bot user per workspace, created on the first connection and added as project admin to each project with a linked repository, so it can apply any mapping the project configures.
- **Migration**: Legacy repository links are carried across; any legacy link that cannot be migrated is reported in the sync log rather than dropped silently.
- **Event timing**: The 30-second target assumes Plane Cloud or a self-managed host can reach the code host. Self-managed Plane needs no special network configuration beyond what the code host itself requires for its webhooks to reach Plane.
- **Rate limits**: 50 provider calls per second per connection and at most one summary-comment edit per PR every 5 seconds, as stated in the PRD.
- **Feature flag**: Cloud beta is behind a workspace-level flag; general availability and self-managed release 1.16 enable it by default.
- **Release dates**: Cloud beta 2027-03-15, general availability 2027-05-03 and self-managed 1.16 are planning dates from the PRD, not requirements of this specification.
- **Constitution**: `.specify/memory/constitution.md` is still an unfilled template with no ratified principles, so no governance constraints were applied.
