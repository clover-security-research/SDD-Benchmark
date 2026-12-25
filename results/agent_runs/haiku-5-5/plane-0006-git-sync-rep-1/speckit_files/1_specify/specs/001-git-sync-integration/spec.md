# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync-integration` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Source**: Product requirements document "Git Sync — GitHub & GitLab Development Integration", doc rev 7 (2026-12-07), Jira epic DEV-1460

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD)" — Git Sync replaces the legacy GitHub integration with connections to GitHub (github.com and GitHub Enterprise Server) and GitLab (gitlab.com and self-managed), repository links per project, automatic linking of branches, pull/merge requests and commits to work items, state automation, a PR summary comment, create-branch and draft-PR actions from Plane, personal connections, and a sync log.

## User Scenarios & Testing *(mandatory)*

<!--
  User stories are ordered by priority. Each story is an independently testable slice of value.
-->

### User Story 1 - Workspace admin connects a Git host, including a self-managed one on a private network (Priority: P1)

A workspace admin adds a connection to GitHub or GitLab — either the hosted service (github.com, gitlab.com) or a self-managed instance (GitHub Enterprise Server, self-managed GitLab) reachable only from the company network. The admin supplies the instance's address and a credential, tests the connection, and saves it. Once saved, Plane shows the webhook address and webhook secret for the connection, and the secret is shown only once. No change to the Plane host's configuration is needed.

**Why this priority**: Nothing else in Git Sync works without a connection. Self-managed support is the gate for the enterprise segment (62% of self-managed Plane instances surveyed also run self-managed Git hosts), and a legacy attempt failed because it required infrastructure change requests.

**Independent Test**: As a workspace admin, add a self-managed GitLab connection pointing to an internal address that is reachable only from the company network. Run the test, save, and confirm the connection appears as active and that the webhook address and secret are displayed once.

**Acceptance Scenarios**:

1. **Given** a workspace admin on the Git Sync settings page, **When** they add a self-managed GitLab connection with an internal base address (HTTP or HTTPS, any host or port) and a valid token, **Then** the connection can be tested and saved without any change to the Plane host.
2. **Given** a connection under test, **When** the admin runs "Test connection", **Then** Plane shows, for each check performed, the HTTP status, the elapsed time, and the first 2 KB of the response, so an invalid token, an SSO sign-in page, a proxy error page and a wrong path can be told apart.
3. **Given** a saved connection, **When** the admin views it again, **Then** the token, private key, webhook secret and any other credential are never displayed; only a "credential set" state and the ability to replace them are shown.
4. **Given** a self-managed connection with a private certificate authority, **When** the admin uploads a CA bundle, **Then** subsequent calls to that instance succeed using that bundle.
5. **Given** a token that permits it, **When** the connection is saved, **Then** Plane registers the webhook on the instance automatically; otherwise Plane shows the admin the webhook address and secret to register manually.

---

### User Story 2 - Project admin links repositories to a project (Priority: P1)

A project admin opens the project's Git Sync settings, chooses a connection (a workspace connection or a member's personal connection), browses that connection's repositories with a search, and links one or more of them to the project. A repository can be linked to several projects, so a monorepo can serve multiple projects. The project admin can change or remove links; removing a link stops new activity for that project but keeps existing history.

**Why this priority**: Links define which repository activity reaches which project. Without them, no branch, pull request or commit appears anywhere.

**Independent Test**: Link one repository to two projects through one connection; confirm both projects list it; unlink it from one project and confirm that project stops receiving new activity while previously linked items keep their history.

**Acceptance Scenarios**:

1. **Given** a project admin with a workspace connection, **When** they search the connection's repositories and link one, **Then** the repository appears in the project's linked repositories.
2. **Given** a repository already linked to project A, **When** a project admin of project B links the same repository, **Then** both projects receive its activity, and the repository's branches, pull requests and commits are stored once.
3. **Given** a link, **When** a project admin removes it, **Then** new activity from that repository no longer reaches that project, and existing Development-panel entries remain visible as history.
4. **Given** a project member who is not a project admin, **When** they open Git Sync settings, **Then** they cannot create, change or remove links.
5. **Given** a member's personal connection, **When** a project admin chooses it in the link picker, **Then** the repositories it can reach are listed and can be linked, and the picker identifies the connection's owner.

---

### User Story 3 - Work items show their branches, pull requests and commits (Priority: P1)

When a branch name, pull/merge request title or description, or commit message contains a work-item identifier (for example `WEB-123`, case-insensitive), that activity appears in the Development panel of the referenced work item within 30 seconds of the provider event. The identifier is resolved across the whole workspace, so a pull request in a repository linked to project WEB can reference an item in project API. The panel lists branches, pull/merge requests (title, author, state and CI status) and the last 20 commits, each linking out to the provider.

**Why this priority**: This is the core visible value — the copy-paste between code host and planning tool disappears.

**Independent Test**: Push a branch named `web-123-something` in a linked repository, open a pull request that mentions `API-45` in its description, and confirm both work items show the activity with correct details and links within 30 seconds.

**Acceptance Scenarios**:

1. **Given** a linked repository and a work item `WEB-123`, **When** a branch named `web-123-fix-login` is pushed, **Then** `WEB-123`'s Development panel lists the branch within 30 seconds.
2. **Given** a pull request in a repository linked only to project WEB whose description mentions `API-45`, **When** the pull request is opened, **Then** work item `API-45` in project API lists it, even though project API has no link to that repository.
3. **Given** a pull request that mentions the same item in several places, **When** it is viewed in that item's panel, **Then** it appears once, with the references listed by their source (branch name, title, description, commit message).
4. **Given** a commit whose message mentions `WEB-123`, **When** the commit is pushed, **Then** it appears among the last 20 commits in the panel, linking to the provider.
5. **Given** a work item viewed by a user who can see it, **When** they open its Development panel, **Then** every linked branch, pull request and commit is listed with its state and CI status; a user who cannot see the item cannot see the panel.
6. **Given** a message that mentions an identifier that matches no work item in the workspace, **When** the event is processed, **Then** no reference is created and nothing else changes.

---

### User Story 4 - Work items move through states automatically, credited to the right person (Priority: P1)

A project admin maps pull-request events to states for the project: branch created, pull request opened, pull request ready for review, pull request merged, pull request closed without merge. Each mapping is optional. When a matching event happens, the referenced work item moves to the mapped state. Closing keywords (`Closes`, `Fixes`, `Resolves` and their variants, followed by an identifier) in a pull request title or description move the item to the project's merged state when the pull request merges; in a commit message pushed to the default branch they do so on push. The change is recorded as made by the person who did the work, so the activity feed, notifications and cycle analytics credit them. If no Plane user can be matched, the change is recorded under the workspace's Git Sync bot user. Automation never moves an item backwards out of a completed-group state, and repeated deliveries of the same event do not produce duplicate changes.

**Why this priority**: Stale states make cycle burndown wrong. Attribution to the right engineer is what makes the automation trustworthy to teams.

**Independent Test**: Map "pull request opened" to In Review and "pull request merged" to Done for a project. Open a pull request whose description says `Closes WEB-123`, then merge it. Confirm WEB-123 moves to In Review on open and to Done on merge, and that the activity names the pull request author as the actor.

**Acceptance Scenarios**:

1. **Given** a project mapping "pull request opened" to In Review, **When** a pull request referencing an item in that project is opened, **Then** the item moves to In Review, and the activity names the pull request's author.
2. **Given** a pull request whose description says `Closes WEB-123`, **When** it is merged, **Then** WEB-123 moves to the project's merged state, and the activity reads as made by the merger (or author, as mapped) via the pull request.
3. **Given** a commit pushed to the default branch with `Fixes WEB-123` in its message, **When** the push is processed, **Then** WEB-123 moves to the project's merged state.
4. **Given** a provider event whose author has a personal connection matching their provider account, **When** automation runs, **Then** the change is attributed to that member.
5. **Given** a provider event whose commit author email equals a workspace member's Plane email, **When** automation runs, **Then** the change is attributed to that member even if they never connected an account.
6. **Given** a provider event that matches no Plane user, **When** automation runs, **Then** the change is attributed to the Git Sync bot user.
7. **Given** a work item in a Completed-group state, **When** an earlier pull request event arrives or is re-delivered, **Then** the item is not moved backwards and no duplicate activity is recorded.
8. **Given** the same provider event delivered twice, **When** both deliveries are processed, **Then** the item's state and activity history reflect one change only.
9. **Given** a pull request closed without merge, **When** the event is processed and the project has mapped that event, **Then** the mapped state applies; when it has not, the item is left unchanged.

---

### User Story 5 - Reviewers see the referenced work items on the pull request (Priority: P2)

For each pull or merge request that references at least one work item, Plane keeps exactly one comment on the request and edits it in place as references change. The comment lists, for each referenced item: identifier, title, state, priority, assignees, and a link to the item in Plane. The comment is refreshed whenever the request's title or description changes and whenever the state of a referenced item changes. A workspace admin can turn this off for the whole workspace; it is on by default.

**Why this priority**: Reviewer context on the code host is a strong request from design partners, but the core linking and state work comes first.

**Independent Test**: Open a pull request referencing two items. Confirm exactly one summary comment appears listing both. Change one item's state in Plane and confirm the comment updates in place without a second comment being created.

**Acceptance Scenarios**:

1. **Given** a pull request referencing WEB-123, **When** it is opened, **Then** exactly one summary comment is posted listing WEB-123's identifier, title, state, priority, assignees and link.
2. **Given** an existing summary comment, **When** a referenced item's state changes in Plane, **Then** the same comment is edited to show the new state, and no second comment is created.
3. **Given** a pull request whose description removes a reference, **When** the change is processed, **Then** the removed item no longer appears in the comment.
4. **Given** a workspace admin who has switched the summary comment off, **When** pull requests reference items, **Then** no summary comments are posted or edited for that workspace.
5. **Given** a pull request with more than 10 referenced items, **When** the comment is rendered, **Then** the list is collapsed by default and can be expanded on the code host.

---

### User Story 6 - Create a branch or a draft pull request from a work item (Priority: P2)

A member who can edit a work item clicks "Create branch" on it. Plane creates a branch named from the item's identifier and a slug of its title, from the default branch of a repository linked to the item's project. A member can also click "Open draft PR", which opens a draft pull request from that branch with the item's identifier in the title. Both actions use the connection through which the repository was linked, so the branch and pull request are created by an identity that has access to the repository.

**Why this priority**: One-click branch creation saves time and produces correctly linked activity from the start, but engineers can already work with branches created in the code host.

**Independent Test**: On a work item in a project with a linked repository, click "Create branch", then "Open draft PR". Confirm the branch name follows the pattern, the draft pull request exists on the provider with the identifier in its title, and both appear in the Development panel.

**Acceptance Scenarios**:

1. **Given** work item WEB-123 titled "Fix login redirect" in a project with a linked repository, **When** a member clicks "Create branch", **Then** the branch `web-123-fix-login-redirect` is created from the repository's default branch and appears in the Development panel.
2. **Given** that branch, **When** a member clicks "Open draft PR", **Then** a draft pull request from the branch is opened with WEB-123 in its title and appears in the panel.
3. **Given** a user who can view but not edit a work item, **When** they look for these actions, **Then** neither is offered or succeeds.
4. **Given** a branch with that name already exists, **When** "Create branch" is clicked, **Then** the user is told the branch exists and no duplicate is created.
5. **Given** a provider that rejects the action because the connection lacks permission, **When** the action is attempted, **Then** the user sees the reason and no partial result is recorded as success.

---

### User Story 7 - Members connect their own accounts (personal connections) (Priority: P2)

Any workspace member can connect their own GitHub or GitLab account from their profile settings through the provider's sign-in flow. A personal connection is listed with the workspace's connections, can be used by project admins to link repositories (for example, a contractor's private organization), and identifies the member's account so that their Git activity is attributed to them. Only the owner can edit or remove a personal connection.

**Why this priority**: Attribution already works for most engineers through matching email addresses; personal connections cover private repositories and exact account matching for the remaining cases.

**Independent Test**: As a member, connect a personal GitHub account from profile settings. Confirm the connection is listed, a project admin can link a repository through it, and a pull request opened from that account is attributed to the member.

**Acceptance Scenarios**:

1. **Given** a member on their profile's Connections page, **When** they complete the provider sign-in and approve access, **Then** a personal connection appears showing the provider, their account login, and status.
2. **Given** a personal connection, **When** a project admin links a repository through it, **Then** the repository is listed in the picker with the owner identified.
3. **Given** a member who cancels or denies the provider sign-in, **When** they return to Plane, **Then** no connection is created and they see a clear message.
4. **Given** a personal connection, **When** another member (not the owner and not a workspace admin) tries to edit or remove it, **Then** the action is refused.
5. **Given** a personal connection whose provider account matches a pull request's author, **When** automation or the summary comment acts on that pull request, **Then** the member is the actor for the state change.

---

### User Story 8 - Admins see a sync log and can replay deliveries (Priority: P2)

Workspace admins see a Git Sync log that shows every inbound provider delivery (event type, delivery identifier, repository, result, error, payload) and every outbound call Plane made to a provider (method, address, request headers, response status, response headers, duration, and the first 2 KB of the response body). Project admins see the entries relevant to their project's links. Admins can replay a stored inbound delivery to re-run its processing. Log entries are kept for 30 days. Credentials are never shown in the log.

**Why this priority**: Admins debugging a self-managed integration need this to diagnose proxy and header problems, but the integration works without it.

**Independent Test**: Trigger a push event and a failing outbound call. Confirm both appear in the log with the required fields, that a token value does not appear anywhere in it, and that replaying the push re-runs its processing.

**Acceptance Scenarios**:

1. **Given** an inbound provider delivery, **When** the workspace admin opens the log, **Then** the entry shows event type, delivery identifier, repository, result, error and payload.
2. **Given** an outbound provider call that fails, **When** the admin opens its entry, **Then** the request headers, response status, response headers, duration and first 2 KB of the response body are shown, with credential-bearing headers removed or masked.
3. **Given** a project admin, **When** they open the log, **Then** they see only entries for repositories linked to their projects.
4. **Given** a stored inbound delivery, **When** an admin replays it, **Then** it is processed again and the log records the replay.
5. **Given** a log entry older than 30 days, **When** the retention period passes, **Then** it is no longer shown.

---

### User Story 9 - Existing GitHub integration users move over without losing data (Priority: P2)

Workspaces that use the legacy GitHub integration are migrated to Git Sync the first time an admin opens the Git Sync settings page. Their existing repository mappings become repository links and their existing connection becomes a workspace connection, with no data loss. The legacy settings page shows a read-only banner pointing to Git Sync until the legacy integration is retired in the release after 1.16.

**Why this priority**: 214 workspaces depend on the legacy integration; losing their mappings would break them, but the migration can be staged after the core experience.

**Independent Test**: In a workspace with legacy repository mappings, open Git Sync settings. Confirm the mappings appear as links with their projects, the connection is listed, and the legacy page shows the read-only banner.

**Acceptance Scenarios**:

1. **Given** a workspace with legacy repository mappings, **When** an admin first opens Git Sync settings, **Then** each mapping appears as a repository link for its project and the migration is recorded as complete.
2. **Given** a migrated workspace, **When** a member opens the legacy settings page, **Then** it is read-only and shows a banner linking to Git Sync.
3. **Given** a legacy workspace whose migration fails partway, **When** the admin reopens settings, **Then** the migration resumes without duplicating links and no legacy record is deleted.

---

### User Story 10 - Read-only API access and infrastructure-as-code links (Priority: P3)

Integrators using the public API with an API key can read a work item's development information and list or create repository links for a project, so that links can be managed as code. Credentials and provider secrets are never returned.

**Why this priority**: Needed by one design partner for infrastructure-as-code, but not by the general user base.

**Independent Test**: Using an API key with project access, read a work item's development information and create a repository link; confirm the link appears in the UI and that no credentials are returned.

**Acceptance Scenarios**:

1. **Given** an API key with access to a project, **When** the integrator reads a work item's development information, **Then** branches, pull requests and commits are returned and no credential is included.
2. **Given** an API key with access to a project, **When** the integrator creates a repository link, **Then** the link appears in the project's settings and is reflected in the sync log.
3. **Given** an API key without edit access to the project, **When** it attempts to create a link, **Then** the request is refused.

---

### Edge Cases

- A pull request is opened before its branch is pushed, or the branch is pushed after the pull request: references are created once the source is known, and the panel reflects both.
- A provider delivers events out of order (for example "merged" before "opened"): the state never moves backwards from a completed-group state, and the final state reflects the latest valid event.
- A provider delivers the same event more than once within minutes, or Plane replays it manually: effects are applied once.
- An identifier references an item that has been deleted or archived: no new reference is created for it; existing references remain as history.
- A repository is linked to a project, then the project is deleted: its links stop producing activity; history is handled by the project's deletion.
- A personal connection's owner leaves the workspace: the connection stops working and is shown as needing re-authorization; workspace links made through it are flagged, not silently removed.
- A connection's token expires or is revoked: the connection shows a failed status, outbound calls stop, inbound events are still stored and can be replayed once the connection is fixed.
- A self-managed instance is unreachable, times out, or returns a proxy page: the admin sees the failure in Test connection and in the log; Plane retries transient failures and does not lose inbound events.
- Provider rate limits are hit: outbound calls are retried after the time the provider requests; summary-comment updates for a pull request are batched rather than sent per edit.
- A commit author email matches several workspace members: attribution falls through to the Git Sync bot rather than guessing.
- A pull request title or description contains an identifier in a fenced code block or inside a URL of another item: it is not treated as a reference unless it appears as plain text. (Assumption; see Assumptions.)
- A draft pull request is opened: it appears in the panel marked as a draft; project-level hiding is available (see Assumptions).
- A repository's visibility changes at the provider: the Plane view reflects the provider's reported visibility at the next sync.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: The system MUST support connections to GitHub (github.com and GitHub Enterprise Server) and GitLab (gitlab.com and self-managed), and MUST allow a workspace admin to create a workspace connection for any of them.
- **FR-002**: For GitHub Enterprise Server and self-managed GitLab, the system MUST accept a base address exactly as entered by the admin, over HTTP or HTTPS and on any host or port, and MUST connect to it without any change to the Plane host's configuration.
- **FR-003**: The system MUST allow an optional CA bundle to be provided per self-managed connection and MUST use it for all calls to that instance.
- **FR-004**: The "Test connection" action MUST report, for each provider check, the HTTP status, the elapsed time, and the first 2 KB of the response, and MUST distinguish failure categories sufficiently for the admin to identify a wrong token, a sign-in interstitial, a proxy error, or a wrong path.
- **FR-005**: Each self-managed connection MUST have its own webhook address and a generated webhook secret; the secret MUST be displayed once at creation or regeneration and MUST NOT be retrievable afterward.
- **FR-006**: github.com activity MUST arrive through one shared GitHub App delivery address for the whole instance; deliveries MUST be rejected when their authenticity cannot be verified.
- **FR-007**: The system MUST register the webhook on the provider automatically when the connection's token permits it, and otherwise MUST show the admin what to register manually.
- **FR-008**: Any workspace member MUST be able to create a personal connection to GitHub or GitLab through the provider's sign-in flow from their profile settings. Only the owner MUST be able to edit, test or remove it.
- **FR-009**: Connections MUST be listed with provider, account or organization login, base address, "connected by" and status, both in Git Sync settings and in the repository link picker.
- **FR-010**: Credentials (tokens, app private keys, refresh tokens, webhook secrets, OAuth client secrets) MUST be stored encrypted and MUST NEVER be displayed, returned by any interface or API, or written to logs after they are saved. Admins MUST be able to replace them but not read them.

**Repository links**

- **FR-011**: A project admin MUST be able to link a repository to their project by choosing a connection and then a repository from that connection's repositories, with search.
- **FR-012**: A repository MUST be stored once per provider host regardless of how many connections, workspaces or projects link it.
- **FR-013**: A repository MUST be linkable to any number of projects; each event for it MUST apply to every project it is linked to.
- **FR-014**: Removing a link MUST stop new activity from reaching that project and MUST keep existing Development-panel entries as history.
- **FR-015**: Project admins, and workspace admins who are members of the project, MUST be the only roles that can create, change or remove links and automation settings.

**References and the Development panel**

- **FR-016**: The system MUST recognize work-item identifiers (project identifier, a hyphen, and a sequence number; case-insensitive) in branch names, pull/merge request titles and descriptions, and commit messages.
- **FR-017**: Identifiers MUST be resolved against all work items in the workspace, not only items in projects linked to the repository.
- **FR-018**: Activity MUST appear in the referenced work item's Development panel within 30 seconds of the provider event for at least 95% of events under normal load, and the panel MUST show branches, pull/merge requests (title, author, state, CI status), and the last 20 commits, each linking to the provider.
- **FR-019**: The Development panel MUST be visible to exactly the users who can see the work item, including the restricted-guest rule.
- **FR-020**: Each reference MUST record which part of the Git activity it came from (branch name, title, description, or commit message) and whether it is a closing reference.

**State automation**

- **FR-021**: A project admin MUST be able to map each of these pull/merge request events to a state, independently and optionally: branch created, pull request opened, pull request ready for review, pull request merged, pull request closed without merge.
- **FR-022**: Closing keywords (variants of "close", "fix", "resolve" followed by an identifier) in a pull request title or description MUST move the referenced item to the project's merged state when that pull request merges. In a commit message on the default branch, they MUST do so when the push is processed.
- **FR-023**: Automation MUST be recorded as made by the mapped Plane user, determined in this order: (1) a personal connection whose account matches the provider account; (2) a workspace member whose Plane email equals the commit author email (for commits and pushes) or the provider account's public email (for pull request events); (3) otherwise the workspace's Git Sync bot user.
- **FR-024**: The Git Sync bot user MUST be created per workspace on its first connection and MUST act as a project admin on every project with a linked repository so that any configured mapping can be applied.
- **FR-025**: Automation MUST NEVER move a work item out of a completed-group state.
- **FR-026**: Automation MUST be idempotent: processing the same provider event more than once MUST produce the same state and no duplicate activity.
- **FR-027**: Each automated change MUST create an activity record marked as originating from Git Sync and carrying the pull request or commit link.

**Summary comment**

- **FR-028**: For each pull/merge request that references at least one work item, the system MUST keep exactly one summary comment on the request, created on first reference and edited in place thereafter.
- **FR-029**: The summary comment MUST show, per referenced item, identifier, title, state, priority, assignees and a link to the item in Plane.
- **FR-030**: The summary comment MUST be refreshed on every change to the request's title or description and on every state change of a referenced item, and updates MUST be batched so that a single pull request is not updated more than once per 5 seconds.
- **FR-031**: The summary comment MUST be written with the connection through which the repository is linked.
- **FR-032**: A workspace admin MUST be able to turn the summary comment off for the workspace; it is on by default.
- **FR-033**: When more than 10 items are referenced, the summary comment MUST present the list in a collapsed form.

**Actions from Plane**

- **FR-034**: A member who can edit a work item MUST be able to create a branch named `<identifier>-<slug of title>` (lowercase, words joined by hyphens) from the default branch of a repository linked to the item's project.
- **FR-035**: A member who can edit a work item MUST be able to open a draft pull request from the item's branch, with the item's identifier in the title.
- **FR-036**: Both actions MUST be performed with the connection through which the repository was linked, and MUST report provider failures to the user without recording a false success.

**Event processing and reliability**

- **FR-037**: Every verified inbound provider delivery MUST be stored before processing, MUST be acknowledged to the provider quickly, and MUST be processed asynchronously.
- **FR-038**: Deliveries MUST be de-duplicated by the provider's delivery identifier.
- **FR-039**: Outbound provider calls MUST time out after a bounded wait, MUST retry transient failures (rate limits and server errors) honoring the provider's requested wait, and MUST be limited to 50 calls per second per connection.
- **FR-040**: List results from a provider MUST be retrieved across all pages up to 5,000 items.
- **FR-041**: Redirects from providers MUST be followed.

**Sync log and rollout**

- **FR-042**: Workspace admins MUST see a log of every inbound delivery and every outbound provider call, with the fields listed in User Story 8. Project admins MUST see entries for their projects' links only.
- **FR-043**: Credential-bearing headers and all secret values MUST be removed or masked in the log, and payloads MUST be excluded from error reports sent to external monitoring.
- **FR-044**: Admins MUST be able to replay a stored inbound delivery, and each replay MUST be logged.
- **FR-045**: Log entries MUST be retained for 30 days.
- **FR-046**: Git Sync MUST be controlled by a workspace-level feature flag so it can be enabled per workspace during the beta; in self-managed releases it MUST be on by default.
- **FR-047**: Existing legacy GitHub integration mappings MUST be migrated to Git Sync with no data loss when a workspace admin first opens Git Sync settings; the migration MUST be resumable and MUST NOT duplicate links.
- **FR-048**: The legacy integration page MUST be read-only and show a banner pointing to Git Sync for migrated workspaces until the legacy integration is retired in the release after 1.16.

**Public API**

- **FR-049**: The public API MUST expose, read-only, a work item's development information, and MUST allow listing and creating repository links for a project, using the same permission rules as the application.
- **FR-050**: No public API response MUST include any credential or secret.

### Key Entities *(include if feature involves data)*

- **Connection**: A link between a workspace (workspace connection) or a member (personal connection) and one provider host. Holds the provider, base address, account login, status, and the time it last synced. Its credentials are write-only.
- **Repository**: A code repository as reported by its provider host. Stored once per host; holds its full path, default branch, reported visibility, and web address.
- **Repository link**: The association of one repository with one project, recording the connection it was made through, the project's state automation settings, and who created it.
- **Branch, Pull/merge request, Commit**: Git activity belonging to a repository, with provider identifiers, titles, author login and email, state, CI status and web address.
- **Work item reference**: The association of a work item with a branch, pull request or commit, with the source (branch name, title, description, commit message) and whether it is a closing reference.
- **Summary comment record**: The single summary comment kept on a pull request, with its provider comment identifier and a fingerprint of its last content, so unchanged content is not re-sent.
- **Inbound delivery**: A verified provider event, stored with its delivery identifier, event type, payload, processing status and any error.
- **Sync log entry**: A record of an inbound delivery or an outbound provider call, retained for 30 days.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can add and test a self-managed connection, including one on a private network, in under 10 minutes without involving infrastructure staff, in at least 9 out of 10 attempts during usability testing.
- **SC-002**: 95% of provider events that reference a work item are visible in that item's Development panel within 30 seconds; the median is under 5 seconds.
- **SC-003**: For pull requests that reference an item in a project other than the repository's linked project, the reference resolves correctly in at least 99% of cases.
- **SC-004**: Automated state changes are attributed to the correct Plane person in at least 90% of cases, and to the Git Sync bot in all cases where no person can be matched.
- **SC-005**: Repeated delivery of the same event produces zero duplicate state changes or duplicate activity entries in testing.
- **SC-006**: Each pull request that references work items has exactly one summary comment, and no more than one edit per 5 seconds, under normal load.
- **SC-007**: No credential or webhook secret appears in any interface, API response, log entry or error report after it is saved, verified by an audit of all these surfaces.
- **SC-008**: All 214 workspaces with legacy integration data complete migration with every legacy mapping present as a link and no legacy records lost.
- **SC-009**: A member can create a branch and a draft pull request from a work item in two clicks or fewer, and both appear in the Development panel.
- **SC-010**: Support tickets about the legacy integration's lack of GitLab support fall to zero for workspaces that use Git Sync within one quarter of general availability.

## Assumptions

These decisions were made without a stakeholder answer. Each one resolves an open question from the PRD (§13) or fills a gap, and can be revisited in `/speckit-clarify`.

- **Q1 — PR closed without merge (PRD §13.1)**: The item is left in its current state; the project may map a state for this event explicitly, but Plane never auto-reverts. This follows the PRD's leaning.
- **Q2 — Draft PRs in the Development panel (PRD §13.2)**: Draft pull requests are shown by default, marked as drafts. Each project can switch on hiding of draft pull requests in its Git Sync settings, which is how Kestrel's preference is met without hiding drafts for everyone else.
- **Q3 — Branch-name templates (PRD §13.3)**: Custom branch-name templates are out of scope for v1 and planned for v1.1. v1 always uses `<identifier>-<slug of title>`.
- **Q4 — Commit retention for unlinked repositories (PRD §13.4)**: Commits that are not referenced by any work item are kept for 90 days, then removed. Commits referenced by a work item are kept for as long as the referencing item exists.
- **Q5 — Collapsible summary comment (PRD §13.5)**: The summary comment is collapsed when it lists more than 10 items, as stated in FR-033.
- **Reference rules**: An identifier counts as a reference when it appears as plain text in a branch name, title, description or commit message; identifiers inside code blocks are ignored. Identifiers that match no work item are ignored.
- **Bot user**: The Git Sync bot user is a non-human workspace account created automatically on the workspace's first connection (PRD §7.4).
- **Trigger for state automation**: Automation runs only for projects that have explicitly mapped the event or, for closing keywords, that have a merged state configured. Unmapped events create references and activity only.
- **Scope**: Bitbucket, Azure DevOps and Gitea, two-way issue sync, code browsing and review inside Plane, and deployment tracking are out of scope for v1, as the PRD states.
- **Provider availability**: Self-managed instances are reachable from the Plane deployment that needs them; for Plane Cloud, the required network paths are a Cloud operations concern and do not change the admin's steps.
- **Identity matching by email**: Matching a commit author email to a workspace member's Plane email is considered sufficient attribution when the email matches exactly one member; otherwise the Git Sync bot is used.
- **Legacy retirement**: The legacy integration tables are retired in the release after 1.16 (1.17), per the PRD.
- **Personal connection on departure**: When a member who owns a personal connection leaves the workspace, the connection is disabled and flagged; it is not deleted automatically.
- **Feature flag**: Cloud beta is gated by the workspace-level flag; general availability on Cloud is 2027-05-03 and self-managed availability ships in 1.16 on by default.
