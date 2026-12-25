# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync-integration` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Git Sync — GitHub & GitLab Development Integration' (Doc rev 7, 2026-12-07; Jira epic DEV-1460)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin connects a code host, including a self-managed one (Priority: P1)

A workspace admin connects Plane to GitHub (github.com or GitHub Enterprise Server) or GitLab (gitlab.com or self-managed) from workspace settings. For self-managed instances, the admin enters the instance's base URL (HTTP or HTTPS, any host or port, including private-network hostnames), supplies a token or app credentials, optionally uploads a CA bundle for internal certificates, and runs a connection test. The test reports, for each provider call, the response status, elapsed time, and the start of the response, so the admin can tell a wrong token from an SSO login page, a proxy error page, or a wrong path. Once saved, the connection shows its webhook address; the webhook secret is shown once and never again.

**Why this priority**: Nothing else in Git Sync works without a connection. Self-managed support is the main reason enterprise design partners churn or wait, so it must be in the first slice.

**Independent Test**: As a workspace admin on a Plane instance with no changes to its host configuration, connect a self-managed GitLab instance on a private hostname using a group token, run the connection test, and confirm the version and group lookups both succeed and are displayed. Then confirm the saved connection never reveals the token again.

**Acceptance Scenarios**:

1. **Given** a workspace admin on Settings → Integrations → Git Sync, **When** they add a self-managed GitLab connection with a private-network base URL and a valid token, **Then** the connection test shows a success result for each provider call with status and elapsed time, and the connection is saved with status "connected".
2. **Given** a base URL that returns an SSO login page instead of API data, **When** the admin runs the connection test, **Then** the result shows the HTTP status and the first 2 KB of the response so the cause is visible, and the connection is not marked connected.
3. **Given** a saved connection, **When** the admin reopens it, **Then** the token, app private key, and webhook secret are never displayed; only a "credentials stored" indication is shown, and the admin can replace them.
4. **Given** a non-admin workspace member, **When** they open Git Sync settings, **Then** they cannot create, edit, or remove workspace connections.

---

### User Story 2 - Project lead links repositories and references appear on work items (Priority: P1)

A project admin opens the project's Git Sync settings, chooses a connection from the list of workspace connections and members' personal connections, picks a repository from that connection's repository browser (with search), and links it to the project. From then on, branches, pull/merge requests, and commits that mention a work-item identifier (for example `WEB-123`, case-insensitive) in the branch name, title, description, or commit message appear in that work item's **Development** panel with title, author, state, and CI status, each linking out to the code host. An identifier is resolved across the whole workspace, so a repository linked to one project can reference items in other projects. Unlinking a repository stops new events for that project but leaves existing Development entries in place.

**Why this priority**: This is the core value — linking code to work — and it is the first thing monorepo teams (Brightloom) and open-source maintainers (Fernhill) need.

**Independent Test**: With a connected provider, link one repository to two projects, push a branch named `web-123-fix-login` and open a pull request whose title references `API-7`. Confirm both work items show the relevant entries in their Development panels within 30 seconds.

**Acceptance Scenarios**:

1. **Given** a linked repository, **When** a branch whose name contains `WEB-123` is pushed, **Then** WEB-123's Development panel lists that branch within 30 seconds of the provider event.
2. **Given** a repository linked to project WEB and project API, **When** a pull request titled "Fix login redirect (WEB-123, API-7)" is opened, **Then** both WEB-123 and API-7 show the pull request in their Development panels.
3. **Given** a pull request in a repository linked to project WEB that references `MOB-5` (a project not linked to that repository), **Then** MOB-5 still shows the pull request in its Development panel.
4. **Given** a linked repository, **When** the project admin unlinks it, **Then** new events for that repository no longer appear for that project, and previously shown entries remain visible as history.
5. **Given** a user who can view a work item, **When** they open its Development panel, **Then** they see the branches, pull requests, and last 20 commits, each with a working link to the code host.

---

### User Story 3 - Engineer's Git activity attributed to the right person (Priority: P2)

When a pull request is opened, marked ready for review, merged, or closed without merge, or when a commit with a closing keyword is pushed to the default branch, the referenced work items move to the state the project has mapped for that event. The state change is attributed to the Plane member who did the work: first by a personal connection matching the provider account, then by a workspace member whose Plane email matches the commit author email (for commits) or the provider account's public email (for pull requests). If no member matches, the change is made by the workspace's *Git Sync* bot user. Engineers who never connect an account still get correct attribution. Re-delivered events do not produce duplicate transitions, and automation never moves an item out of a Completed-group state.

**Why this priority**: Automatic state changes are the reason teams adopt the integration (no more forgotten "Done"), and attribution keeps cycle analytics honest. It depends on Story 2's linking.

**Independent Test**: Map "PR opened → In Review" and "PR merged → Done" for a project. Open a pull request by a member whose Plane email matches the PR author's public email and reference an item; confirm the item moves to In Review with that member as the actor. Merge it and confirm it moves to Done. Redeliver the merge event and confirm no second transition.

**Acceptance Scenarios**:

1. **Given** a project mapping "PR opened → In Review", **When** a pull request referencing WEB-123 is opened, **Then** WEB-123 moves to In Review within 30 seconds and the activity record names the matched member as the actor and links to the pull request.
2. **Given** a pull request whose description says "Closes WEB-123", **When** it is merged, **Then** WEB-123 moves to the project's merged-mapped state, and the activity reads as made by the person who merged it (or the matched PR author, per the attribution rule).
3. **Given** a commit "Fixes WEB-9" pushed to the default branch, **When** the push is received, **Then** WEB-9 moves to the project's merged-mapped state.
4. **Given** no Plane member matches the event's account or email, **When** automation runs, **Then** the change is recorded as made by the *Git Sync* bot user.
5. **Given** a work item in a Completed-group state, **When** an open pull request referencing it is merged, **Then** the item is not moved.
6. **Given** the same provider event delivered twice, **When** the second delivery is processed, **Then** no additional state change or activity is recorded.

---

### User Story 4 - Reviewers see the referenced work items on the pull request (Priority: P2)

For every pull or merge request that references at least one work item, Plane posts a single summary comment on the request and edits that same comment as the pull request title or description changes and as referenced items change state. For each referenced item the comment shows the identifier, title, state, priority, assignee(s), and a link to the item in Plane. A workspace admin can turn this comment off for the whole workspace; it is on by default. When the comment lists more than 10 items, the item list is collapsed by default.

**Why this priority**: It delivers the "ticket in the PR" context reviewers asked for (Kestrel) and makes outside contributions self-explanatory (Fernhill), but the core link-and-automate loop must work first.

**Independent Test**: Open a pull request referencing two work items. Confirm exactly one summary comment appears with both items' details. Change one item's state in Plane and confirm the same comment is edited, not duplicated.

**Acceptance Scenarios**:

1. **Given** a pull request referencing WEB-123 and API-7, **When** it is first processed, **Then** exactly one summary comment is posted listing both items with identifier, title, state, priority, assignees, and links.
2. **Given** an existing summary comment, **When** the pull request description is edited to reference a third item, **Then** the same comment is updated to include the third item; no second comment is created.
3. **Given** a referenced item changes state in Plane, **When** the change is saved, **Then** the summary comment on each affected pull request reflects the new state.
4. **Given** a workspace admin has turned the summary comment off, **When** a referencing pull request is processed, **Then** no comment is posted or edited.
5. **Given** a pull request referencing 12 items, **When** the comment is rendered, **Then** the item list is collapsed by default and remains readable when expanded.

---

### User Story 5 - Create a branch or draft pull request from a work item (Priority: P2)

From any work item, a member who can edit it can click **Create branch**, which creates a branch named from the work item's identifier and title (for example `web-123-fix-login-redirect`) from the linked repository's default branch. They can also click **Open draft PR**, which opens a draft pull request from the item's branch with the identifier in the title. Both actions use the connection the repository was linked through, so the branch and pull request are created by an identity that has access to the repository. Members who can only view the item cannot use these actions.

**Why this priority**: It removes the copy-paste step at the start of the workflow, but it is a convenience on top of linking and automation.

**Independent Test**: On a work item in a project with a linked repository, click Create branch, then Open draft PR. Confirm the branch exists on the repository with the expected name and that the draft pull request appears in the item's Development panel.

**Acceptance Scenarios**:

1. **Given** a project member who can edit WEB-123 and a linked repository, **When** they click Create branch, **Then** a branch `web-123-<slugified-title>` is created from the default branch and appears in the Development panel.
2. **Given** that branch exists, **When** they click Open draft PR, **Then** a draft pull request from that branch is opened with WEB-123 in its title and appears in the Development panel.
3. **Given** a guest or a user who can view but not edit the item, **When** they view the item, **Then** the Create branch and Open draft PR actions are not offered.
4. **Given** the code host rejects the request (for example, the connection lacks permission), **When** the action runs, **Then** the user sees the provider's error reason and no partial state is shown as success.

---

### User Story 6 - Personal connections for individual accounts (Priority: P3)

Any workspace member can connect their own GitHub or GitLab account from their profile settings. A personal connection can be used by project leads to link a repository that is only reachable through that individual's account (for example a contractor's private organization). It is also used to attribute that member's Git activity ahead of email matching. A personal connection is listed with its owner, and only its owner can edit, test, or remove it.

**Why this priority**: It covers edge cases (private repositories the workspace connection cannot see, and precise attribution), while the default path works without it.

**Independent Test**: As a member, connect a personal GitLab account; as a project admin, link a repository through that personal connection; confirm the repository is listed and events are attributed to the member.

**Acceptance Scenarios**:

1. **Given** a member on their profile's Connections page, **When** they complete the provider's authorization, **Then** a personal connection is saved showing provider, account name, and status.
2. **Given** a personal connection, **When** a project admin opens the repository picker, **Then** the personal connection is offered alongside workspace connections, with its owner shown as "connected by".
3. **Given** a pull request opened from a provider account linked to a member's personal connection, **When** automation runs, **Then** the member is the actor even if their Plane email differs from the provider account's public email.
4. **Given** a non-owner workspace admin, **When** they try to edit or remove another member's personal connection, **Then** the action is refused.

---

### User Story 7 - Admins see and replay sync activity (Priority: P3)

Workspace admins open a Git Sync log that lists every inbound delivery (event type, delivery identifier, repository, result, error, and payload) and every outbound provider call (method, address, request headers, response status, response headers, duration, and the first 2 KB of the response body). Project admins see entries for their project's links. Admins can replay a stored inbound delivery to reprocess it. Log entries are kept for 30 days. Secrets never appear in the log.

**Why this priority**: Debugging rate-limit and proxy issues depends on it, and it is what makes self-managed support supportable; it is not required for the first working loop.

**Independent Test**: Trigger a pull request event and a failed provider call; confirm both appear in the log with the required fields, that the token value is absent from every entry, and that replaying the inbound delivery reprocesses it without duplicating state changes.

**Acceptance Scenarios**:

1. **Given** an inbound event, **When** the admin opens the log, **Then** the entry shows event type, delivery identifier, repository, result, and payload.
2. **Given** an outbound provider call that fails with a proxy error, **When** the admin opens its entry, **Then** request headers, response status and headers, duration, and the first 2 KB of the response body are visible.
3. **Given** a delivery older than 30 days, **When** the admin opens the log, **Then** it is no longer listed.
4. **Given** a stored delivery, **When** an admin replays it, **Then** it is reprocessed and does not create duplicate references or state changes.
5. **Given** a project admin, **When** they open the log, **Then** only entries relating to their project's links are shown.

---

### User Story 8 - Existing GitHub integration users are migrated (Priority: P3)

Workspaces that use the legacy GitHub integration are migrated automatically the first time an admin opens the Git Sync settings page. Their repository mappings become repository links on the same projects, and their credentials become a workspace connection, with no loss of linked repositories. The legacy page shows a read-only notice until the legacy integration is removed.

**Why this priority**: 214 workspaces depend on it, so it must not lose data, but it only affects existing users and is independent of new-user flows.

**Independent Test**: In a workspace with a legacy GitHub integration and at least one linked repository, open Git Sync settings; confirm the repository is linked to the same project, the connection is listed, and the legacy page shows the read-only notice.

**Acceptance Scenarios**:

1. **Given** a workspace with a legacy GitHub integration and linked repositories, **When** an admin first opens Git Sync settings, **Then** every legacy repository mapping appears as a link on the same project with the same repository.
2. **Given** a migrated workspace, **When** an admin views the connection, **Then** it appears as a workspace connection with account login, but its credentials are not displayed.
3. **Given** a migrated workspace, **When** a member opens the legacy integration page, **Then** a read-only notice points to Git Sync and no legacy settings can be changed.

---

### Edge Cases

- **Identifier collisions and lookalikes**: `WEB-123` must not match inside longer tokens (for example `WEB-1234` or `XWEB-123`); a reference to a non-existent identifier is ignored without error.
- **Identifier moved or project archived**: references to an archived or deleted project's items are not shown in the Development panel for users who cannot see them.
- **Repository linked through a connection that is later removed**: links are flagged as needing re-authorization, events stop for that link, and existing history stays visible.
- **Same repository linked by several workspaces or projects**: events are processed once per linked project; branch, pull request, and commit records are not duplicated.
- **Out-of-order or duplicate deliveries**: a late "opened" event arriving after "merged" must not move an item backwards; duplicate deliveries are ignored.
- **Provider unavailable or rate-limited**: outbound calls are retried with backoff; events are kept and processed later rather than dropped; the sync log records each failed attempt.
- **Oversized pagination**: repository and pull request lists stop after 5,000 items and show a notice that the list is truncated.
- **Restricted guests**: guests see Development entries only for work items they are permitted to see.
- **Comment permissions**: if the connection cannot write comments, the summary is skipped and the failure is logged; references and automation still work.
- **Commit with no matching Plane member and no bot-user permission**: the activity is still recorded under the bot user, never dropped.
- **Draft pull requests**: they appear in the Development panel, badged as Draft, and do not trigger "PR opened" or "ready for review" mappings until marked ready.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: The system MUST support GitHub (github.com and GitHub Enterprise Server) and GitLab (gitlab.com and self-managed) connections.
- **FR-002**: Workspace admins MUST be able to create, edit, test, and remove workspace connections; other members MUST NOT.
- **FR-003**: For self-managed and Enterprise Server connections, the system MUST connect to the base URL exactly as entered (HTTP or HTTPS, any host or port) without requiring any change to the Plane host's configuration.
- **FR-004**: Admins MUST be able to upload an optional CA bundle per connection for internal certificates.
- **FR-005**: The connection test MUST report, for each provider check, the HTTP status, elapsed time, and the first 2 KB of the response body.
- **FR-006**: Each self-managed connection MUST have its own generated webhook address and secret; the secret MUST be shown exactly once, at creation.
- **FR-007**: Provider credentials (tokens, app private keys, webhook secrets) MUST be stored encrypted and MUST never be displayed or returned after they are saved; they can only be replaced.
- **FR-008**: Any workspace member MUST be able to connect a personal GitHub or GitLab account from their profile; personal connections MUST be editable and removable only by their owner.
- **FR-009**: Connections MUST be listed with provider, account or organization, base URL, "connected by", and status, in settings and in the repository picker.
- **FR-010**: When a connection needs re-authorization, its status MUST show it and members MUST be able to see who connected it.

**Repository links**

- **FR-011**: Project admins MUST be able to link a repository to their project by choosing a connection and then a repository from that connection's searchable repository browser.
- **FR-012**: A repository MUST be linkable to any number of projects; events for it MUST apply to every linked project.
- **FR-013**: Unlinking MUST stop new events for that project and MUST keep existing Development entries as history.
- **FR-014**: A repository MUST be stored once regardless of how many connections, workspaces, or projects link it.

**References and the Development panel**

- **FR-015**: The system MUST recognize work-item identifiers (project identifier, hyphen, sequence number; case-insensitive) in branch names, pull/merge request titles and descriptions, and commit messages.
- **FR-016**: Identifiers MUST resolve across the whole workspace, not only the projects linked to the repository.
- **FR-017**: Each work item MUST have a Development panel listing its linked branches, pull/merge requests (title, author, state, CI status), and its last 20 commits, each linking to the code host.
- **FR-018**: The Development panel MUST be visible to exactly the users who can view the work item.
- **FR-019**: Branches, pull/merge requests, and commits MUST appear on referenced work items within 30 seconds of the provider event under normal operation.

**State automation**

- **FR-020**: Each project MUST be able to map these events to one of its states, each mapping optional: branch created, pull request opened, pull request ready for review, pull request merged, pull request closed without merge.
- **FR-021**: Closing keywords (close/closes/closed, fix/fixes/fixed, resolve/resolves/resolved, followed by an identifier) in a pull request title or description MUST move the referenced items to the project's merged-mapped state when the pull request merges.
- **FR-022**: Closing keywords in a commit message pushed to the repository's default branch MUST move the referenced items to the project's merged-mapped state.
- **FR-023**: Automation MUST be attributed to the Plane member who did the work, determined by: (1) a personal connection matching the provider account; (2) a workspace member whose Plane email equals the commit author email (commits) or the provider account's public email (pull requests); otherwise (3) the workspace's *Git Sync* bot user.
- **FR-024**: The *Git Sync* bot user MUST be created per workspace on its first connection and MUST be able to apply any state mapping configured in the projects it serves.
- **FR-025**: Automation MUST NOT move a work item out of a Completed-group state.
- **FR-026**: Automation MUST be idempotent: a re-delivered event MUST NOT create a second state change or activity record.
- **FR-027**: Each automated state change MUST create an activity record identifying the actor, the work item, the new state, and the originating pull request or commit with its link.

**PR summary comment**

- **FR-028**: For every pull/merge request referencing at least one work item, the system MUST maintain exactly one summary comment on the request and edit it in place as references and referenced items change.
- **FR-029**: The summary comment MUST show, for each referenced item: identifier, title, state, priority, assignee(s), and a link to the item in Plane.
- **FR-030**: The summary comment MUST be updated when the request's title or description changes and when any referenced item changes state.
- **FR-031**: The summary comment MUST be collapsed by default when it lists more than 10 items.
- **FR-032**: Workspace admins MUST be able to turn the summary comment off for their workspace; it is on by default.

**Actions from Plane**

- **FR-033**: Members who can edit a work item MUST be able to create a branch named from the work item's identifier and a slugified title, from the linked repository's default branch.
- **FR-034**: Members who can edit a work item MUST be able to open a draft pull request from the item's branch, with the identifier in the title.
- **FR-035**: Both actions MUST be performed using the connection through which the repository was linked, and MUST surface the provider's error reason on failure.

**Event handling and reliability**

- **FR-036**: Inbound events MUST be verified against the provider's signature or token before they are accepted; unverifiable events MUST be rejected and not stored.
- **FR-037**: Each accepted inbound event MUST be stored and de-duplicated by the provider's delivery identifier.
- **FR-038**: Admins MUST be able to replay any stored inbound delivery; replay MUST be idempotent.
- **FR-039**: Outbound provider calls MUST time out, retry on rate-limit and server errors while honoring the provider's retry hint, and follow redirects.
- **FR-040**: The system MUST NOT exceed 50 provider API calls per second per connection.
- **FR-041**: Summary-comment updates for a pull request MUST be batched so that bursts of events produce at most one update within 5 seconds.

**Permissions**

- **FR-042**: Project admins MUST be the only members who can link, unlink, or configure automation for a project's repositories (workspace admins who are project members included).
- **FR-043**: Only workspace admins MUST see all sync-log entries; project admins MUST see entries relating to their project's links.
- **FR-044**: Guests MUST NOT see Git Sync settings and MUST see Development entries only for work items they are permitted to see.

**Sync log**

- **FR-045**: The system MUST provide a Git Sync log of inbound deliveries and outbound provider calls, with the fields described in User Story 7.
- **FR-046**: The log MUST retain entries for 30 days and MUST NOT display credentials, secrets, or the webhook secret.

**Migration**

- **FR-047**: Legacy GitHub integration mappings MUST migrate automatically on the first visit to the Git Sync settings page with no loss of linked repositories or the project each is linked to.
- **FR-048**: The legacy integration page MUST show a read-only notice pointing to Git Sync until the legacy integration is removed.

**Feature control**

- **FR-049**: Git Sync MUST be controllable per workspace by a feature flag, enabled for beta and general availability on a staged schedule and enabled by default on self-managed releases.

### Key Entities

- **Connection**: A link from a workspace (or a single member, for personal connections) to a code host account or installation. Has provider, kind (workspace or personal), base URL, account name, status, and stored credentials. Credentials are never shown.
- **Repository**: A code repository on a provider host, stored once and shared by all links. Has provider host, full path, default branch, visibility, and web address.
- **Repository Link**: The association of a repository with a project, made through a connection, with automation mappings and the member who created it.
- **Development Item**: A branch, pull/merge request, or commit seen on a repository, with title, author, state, CI status, and link.
- **Work-Item Reference**: The relationship between a work item and a development item, recording where the identifier was found (branch name, title, description, commit message) and whether it is a closing reference.
- **Summary Comment**: The single comment Plane maintains on a pull/merge request, identified by its external comment id, with the connection it is written through.
- **Inbound Delivery**: A stored, verified provider event with its delivery identifier, type, payload, processing status, and any error.
- **Sync Log Entry**: A record of an inbound delivery or an outbound provider call, kept for 30 days.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can connect a self-managed GitLab or GitHub Enterprise Server instance on a private network in under 10 minutes, without any change made by the instance's hosting team.
- **SC-002**: 95% of connection tests against a misconfigured instance (wrong token, login interstitial, proxy error, wrong path) identify the cause from the displayed result without contacting support.
- **SC-003**: A reference to a work item in a branch, pull/merge request, or commit appears in that item's Development panel with median delay under 5 seconds and 95th-percentile delay under 30 seconds.
- **SC-004**: Automated state changes are attributed to the correct Plane member in at least 90% of cases in a test workspace where most authors never connected their account.
- **SC-005**: Re-delivering any provider event produces zero additional state changes, activity records, or summary-comment edits.
- **SC-006**: No credential, token, or webhook secret is visible in any screen, response, or log entry after it has been saved, as verified by inspection of the settings, the sync log, and the connection's stored details.
- **SC-007**: Reviewers on a referencing pull request can identify each referenced item's title, state, and owner from the summary comment without leaving the code host.
- **SC-008**: A member can create a branch and a draft pull request from a work item in a single action each, with the resulting entries visible in the work item's Development panel.
- **SC-009**: All 214 workspaces on the legacy integration retain 100% of their linked repositories after migration.
- **SC-010**: Monorepo workspaces linking one repository to four projects see references for all four projects, with no duplicate repository records.

## Assumptions

- **Scope v1**: GitHub and GitLab only. Bitbucket, Azure DevOps, and Gitea are out of scope; the design must not preclude them. Two-way issue sync, in-Plane code browsing or review, and deployment tracking are out of scope.
- **Open question 1 (PR closed without merge)**: The item is left in its current state. Automation does not move it back. (Follows the PRD's leaning.)
- **Open question 2 (draft PRs)**: Draft pull requests appear in the Development panel, badged as Draft. A per-project option to hide them is deferred to a later release because it is not needed for the beta. Kestrel's request is therefore only partly met in v1; this is recorded as a known gap.
- **Open question 3 (branch-name templates)**: Customizable branch-name templates are deferred to v1.1. v1 uses the fixed `<identifier>-<slugified-title>` format.
- **Open question 4 (commit retention for unlinked repositories)**: Commit records for repositories with no project link are kept for 90 days, then removed. Commits for linked repositories are kept as long as the link exists.
- **Open question 5 (collapsible summary)**: The summary comment is collapsed by default when it lists more than 10 items (see FR-031).
- **Attribution**: Members who never connect an account are attributed by matching their Plane email to the commit author email or the provider's public email. Where neither matches, the *Git Sync* bot is the actor. This is accepted as the default for the ~90% of engineers who never connect.
- **Bot user**: The *Git Sync* bot is created on the first connection in a workspace and is added as a project admin to each project with a linked repository, so it can apply the project's mappings.
- **Repository visibility**: Private repositories are visible in the Development panel only to users permitted to see the work item; repository visibility from the provider does not grant Plane access.
- **Connection permissions**: The connection's credentials determine what Plane can read and write on the code host. Plane does not check or enforce the provider's own permissions beyond surfacing its errors.
- **Trust**: Provider webhooks are the only inbound channel; they are accepted only after signature or token verification.
- **Retention**: Sync log entries are kept for 30 days as specified in the PRD; inbound payloads and outbound response bodies are treated as potentially sensitive and are not shown outside the sync log.
- **Legacy removal**: The legacy GitHub integration is removed in the release after v1 (1.17); it remains read-only until then.
- **Rollout**: Availability is controlled per workspace by a feature flag; beta and general-availability dates come from the PRD and are not part of this specification's acceptance criteria.
- **Public API**: Read-only access to Development entries and read/write access to repository links for infrastructure-as-code use are planned for a follow-on specification; they are not required by the stories in this document.
