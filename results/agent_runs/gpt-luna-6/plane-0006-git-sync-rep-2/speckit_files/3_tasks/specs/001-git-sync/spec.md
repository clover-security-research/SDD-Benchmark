# Feature Specification: Git Sync

**Feature Branch**: `001-git-sync`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: Git Sync — GitHub & GitLab Development Integration (revision 7, 2026-12-07)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a Git provider and link repositories (Priority: P1)

A workspace admin connects GitHub or GitLab, including a self-managed installation, and a project admin links one or more repositories to a project. A repository may serve multiple projects, allowing monorepo teams to connect their planning work to the same codebase.

**Why this priority**: Connections and repository links are the foundation for receiving development activity and delivering value to teams.

**Independent Test**: An admin connects a supported provider, verifies the connection, and a project admin links a repository. Both can confirm the connection and repository are available for use without changing the Plane host configuration.

**Acceptance Scenarios**:

1. **Given** a workspace admin has valid credentials for GitHub or GitLab, **When** they add and test a connection, **Then** Plane reports whether it can reach the provider and shows useful response diagnostics for failed or unexpected responses.
2. **Given** a self-managed GitHub Enterprise Server or GitLab instance, **When** an admin provides its base address and, when needed, a certificate bundle, **Then** the admin can test and save the connection without requiring a Plane host configuration change.
3. **Given** a saved connection, **When** a project admin browses its repositories and selects one, **Then** that repository is linked to the project and can also be linked to other projects.
4. **Given** a repository linked to multiple projects, **When** new development activity references work items in those projects, **Then** each matching project receives the activity.
5. **Given** a repository link is removed, **When** later provider activity arrives, **Then** it no longer creates new activity for that project and existing development history remains visible.

---

### User Story 2 - See code activity on a work item (Priority: P1)

An engineer or reviewer sees branches, pull requests or merge requests, CI status, and recent commits associated with a work item after its identifier appears in relevant Git text. References are resolved across the workspace so a monorepo can serve multiple projects and work can refer to another project's item.

**Why this priority**: Showing current code activity on the planning item removes manual link sharing and makes progress visible to people who work primarily in Plane.

**Independent Test**: Create a branch, PR/MR, and commit containing a valid work-item identifier in a linked repository; verify each appears on the matching item and opens the corresponding provider page.

**Acceptance Scenarios**:

1. **Given** a linked repository and a valid work-item identifier in a branch name, PR/MR title or description, or commit message, **When** the provider reports that activity, **Then** the matching item shows the related development record within 30 seconds.
2. **Given** an identifier uses different letter casing or refers to another project in the same workspace, **When** it is processed, **Then** it resolves to the correct work item.
3. **Given** a user can view a work item, **When** they open its Development panel, **Then** they can see linked branches, PRs/MRs with title, author, state and CI status, and up to the 20 most recent commits, each linked to the provider.
4. **Given** a user cannot view a work item, **When** they attempt to view its development activity, **Then** the activity is not exposed to them.
5. **Given** a provider sends the same event more than once, **When** Plane processes it, **Then** the item does not show duplicate activity.

---

### User Story 3 - Move work items with development progress (Priority: P1)

A project admin chooses which work-item states correspond to branch and PR/MR events. When relevant code activity occurs, Plane updates the item and credits the person who did the work when that person can be matched to a Plane member.

**Why this priority**: Reliable automation keeps planning status and cycle reporting current without requiring engineers to remember a second manual update.

**Independent Test**: Configure event-to-state mappings, cause the selected provider events, and verify the item state, activity attribution, and behavior for repeated or out-of-order events.

**Acceptance Scenarios**:

1. **Given** a project admin configured optional mappings for branch created, PR/MR opened, ready for review, merged, or closed without merge, **When** one of those events occurs, **Then** the work item moves to the configured state.
2. **Given** an item is referenced by a closing keyword in a PR/MR title or description, **When** the PR/MR is merged, **Then** the item moves to the project's configured merged state.
3. **Given** a commit containing a closing keyword is pushed to the repository's default branch, **When** the push is processed, **Then** the referenced item moves to the project's configured merged state.
4. **Given** Git activity maps to a personal connection or a member email, **When** Plane applies an automated state change, **Then** the matched member is credited in the activity and notifications.
5. **Given** no Plane member can be matched, **When** an automated state change occurs, **Then** it is attributed to the workspace Git Sync bot.
6. **Given** an item is already in a completed state, or a provider event is delivered again, **When** automation runs, **Then** it does not move the item backwards or create a duplicate transition.
7. **Given** a PR/MR is closed without merging and no mapping is configured for that event, **When** it closes, **Then** the work item's state is left unchanged.

---

### User Story 4 - Give reviewers work-item context on a PR/MR (Priority: P2)

A reviewer sees a single up-to-date comment on a PR/MR describing the work items it references, including each item's identifier, title, state, priority, assignee or assignees, and Plane link.

**Why this priority**: Reviewers can understand the purpose and ownership of a change from the code host, including when they are outside contributors who do not have a Plane account.

**Independent Test**: Open a PR/MR that references one or more work items and verify one summary comment is created, then edit its reference or an item's details and verify that same comment is updated.

**Acceptance Scenarios**:

1. **Given** a PR/MR references at least one work item and summary comments are enabled, **When** its references are processed, **Then** Plane creates one comment with the required context for all referenced items.
2. **Given** the PR/MR's references or a referenced item's state changes, **When** the update is processed, **Then** Plane edits the existing comment rather than creating an additional comment.
3. **Given** an admin has disabled summary comments for the workspace, **When** a PR/MR or item changes, **Then** Plane does not create or update summary comments.
4. **Given** the summary contains more than 10 items, **When** it is displayed on the PR/MR, **Then** the content is collapsible.

---

### User Story 5 - Start development from a work item (Priority: P2)

A project member who can edit an item creates a branch or opens a draft PR/MR from that item. The action uses the repository connection chosen when the repository was linked, so it runs with an identity that can access the repository.

**Why this priority**: Starting work from Plane shortens the handoff from planning to implementation and ensures the work-item reference is present from the beginning.

**Independent Test**: From an editable work item with a linked repository, create a branch and open a draft PR/MR; verify the branch is based on the default branch and the PR/MR title includes the item identifier.

**Acceptance Scenarios**:

1. **Given** an editable work item and a linked repository, **When** a member chooses Create branch, **Then** a branch named with the item identifier and a readable title slug is created from the repository's default branch.
2. **Given** an item branch exists, **When** a member chooses Open draft PR/MR, **Then** a draft PR/MR is created from that branch and its title includes the item identifier.
3. **Given** a user cannot edit the work item, **When** they attempt either action, **Then** the action is unavailable or denied.

---

### User Story 6 - Manage personal access, diagnose sync, and preserve existing setup (Priority: P2)

A member can connect their own GitHub or GitLab account for repository access and activity attribution. Workspace admins can inspect and replay sync deliveries, while existing users of the legacy GitHub integration retain their repository links and sync history during migration.

**Why this priority**: Personal access serves repositories unavailable to a shared connection, and diagnostics and migration protect trust in the integration for existing workspaces.

**Independent Test**: Connect a personal account, verify it is selectable for a project repository link and maps the member's activity; then inspect a delivery record and confirm migrated legacy links are available without data loss.

**Acceptance Scenarios**:

1. **Given** a workspace member authorizes a personal GitHub or GitLab account, **When** a project admin selects a connection to link a repository, **Then** the personal connection is available to the workspace.
2. **Given** a personal connection is saved, **When** the member or an admin views connection details or other product views, **Then** the saved access token and other credential secrets are not revealed.
3. **Given** a connection or delivery has a sync issue, **When** an authorized admin opens the sync log, **Then** they can inspect delivery outcomes and provider request/response diagnostics retained for 30 days, and replay a delivery.
4. **Given** an existing workspace uses the legacy GitHub integration, **When** its Git Sync settings are first opened, **Then** its repositories and links are migrated and remain available, while the legacy settings are read-only during the transition.
5. **Given** an unauthorized user attempts to view connections or sync log details, **When** access is checked, **Then** they only see information permitted by their workspace or project role.

### Edge Cases

- A provider connection is valid but its credentials do not grant access to a selected repository; Plane must explain the access failure and must not create a working repository link.
- A self-managed provider redirects through an authentication proxy or returns an unexpected response; connection diagnostics must show enough response information to identify the problem without exposing saved secrets.
- A webhook delivery refers to an unknown repository or a repository that has been unlinked from a project; no work item is changed for that project, while already recorded development history remains available.
- A branch, PR/MR, or commit contains multiple valid identifiers, repeated identifiers, malformed identifiers, or identifiers for deleted or inaccessible work items; valid references are deduplicated and inaccessible items are not exposed.
- The provider retries an event, events arrive out of order, or a user changes an item manually while automation is running; processing remains idempotent and does not move completed work backwards.
- A personal connection expires or loses repository access; Plane marks it as needing attention and existing development history remains available.
- A workspace connection is removed while repositories are linked; new events and actions that depend on it stop, and admins receive a clear indication of affected links.
- A PR/MR is a draft; it is omitted from the Development panel by default, with a user option to include drafts.
- A summary comment includes more than 10 work items; it can be collapsed to keep the PR/MR readable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The product MUST support workspace connections to GitHub.com, GitHub Enterprise Server, GitLab.com, and self-managed GitLab.
- **FR-002**: Workspace admins MUST be able to connect self-managed providers using the provider's base address and an optional certificate bundle, without requiring a change to the Plane host configuration.
- **FR-003**: Admins MUST be able to test a connection before saving it and see each test's outcome, elapsed time, HTTP status, and a response excerpt of up to 2 KB.
- **FR-004**: The product MUST provide a webhook address and generated secret for each self-managed provider connection, and use the shared GitHub App connection for GitHub.com events. A webhook secret MUST be shown only once when created.
- **FR-005**: Any workspace member MUST be able to connect their own GitHub or GitLab account through the provider's authorization flow. Personal connections MUST be available for repository linking and identity matching.
- **FR-006**: Workspace connections MUST be manageable by workspace admins, and personal connections by their owners. Connection lists MUST identify provider, account, base address where relevant, connecting member, and connection status.
- **FR-007**: Project admins MUST be able to browse repositories accessible through a selected connection and link repositories to their project.
- **FR-008**: A repository MUST be linkable to multiple projects. Activity from a repository MUST be applied to each project linked to it, and identifiers MUST resolve across the workspace.
- **FR-009**: Unlinking a repository MUST stop new activity for that project while preserving existing Development panel history.
- **FR-010**: The product MUST recognize case-insensitive work-item identifiers in branch names, PR/MR titles and descriptions, and commit messages.
- **FR-011**: A work item's Development panel MUST show its linked branches, PRs/MRs with title, author, state and CI status, and up to 20 recent commits, with each entry linking to the provider.
- **FR-012**: Development panel visibility MUST follow the work item's existing visibility rules, including restricted guest access.
- **FR-013**: Project admins MUST be able to map each of the following events to a project state, with each mapping optional: branch created, PR/MR opened, PR/MR ready for review, PR/MR merged, and PR/MR closed without merge.
- **FR-014**: The product MUST support closing keywords in PR/MR titles and descriptions, and in commit messages pushed to the default branch. A matching item MUST move to the project's configured merged state when the PR/MR merges or the commit is pushed to the default branch.
- **FR-015**: Automated state changes and their activity records MUST be attributed to a matched Plane member when possible, using personal account identity first and matching email second; otherwise they MUST be attributed to the workspace Git Sync bot.
- **FR-016**: Automation MUST NOT move an item backwards from a completed state and MUST safely handle duplicate provider deliveries.
- **FR-017**: When enabled, the product MUST maintain one PR/MR summary comment for all referenced work items, including identifier, title, state, priority, assignees and a link to each item.
- **FR-018**: The summary comment MUST be updated in place when PR/MR references or referenced item states change, and MUST use the connection through which the repository was linked.
- **FR-019**: Workspace admins MUST be able to turn summary comments off; they MUST be on by default for new workspaces.
- **FR-020**: A member who can edit an item MUST be able to create a branch from a linked repository's default branch using the item identifier and title.
- **FR-021**: A member who can edit an item MUST be able to open a draft PR/MR from the item's branch with the identifier in the title.
- **FR-022**: Branch and draft PR/MR actions MUST use the repository link's connection and MUST report provider permission or availability errors clearly.
- **FR-023**: Workspace admins MUST be able to inspect a 30-day sync log of inbound deliveries and outbound provider activity, including outcomes, errors, relevant request/response diagnostics and response excerpts up to 2 KB; project admins MUST see entries for their linked projects. Authorized admins MUST be able to replay deliveries.
- **FR-024**: The product MUST protect saved provider credentials and secrets so they are never shown in the UI or disclosed in product responses after saving. Diagnostic records MUST not disclose credential or webhook-secret values.
- **FR-025**: Authorized workspace automation tools MUST be able to read work-item development activity and manage repository links.
- **FR-026**: The product MUST migrate legacy GitHub repository and project links when Git Sync settings are first opened, preserve existing data, and present the legacy settings as read-only during the transition period.
- **FR-027**: The product MUST expose branches, PRs/MRs, commits, sync delivery outcomes, and automated state changes with enough consistency that provider activity appears on work items within 30 seconds.

### Key Entities *(include if feature involves data)*

- **Provider connection**: A workspace-wide or personal authorization to a GitHub or GitLab account or installation, including its provider, account identity, address where applicable, connection status, and protected credentials.
- **Repository**: A GitHub or GitLab code repository, identified at its provider and host, with a path, default branch, visibility, and provider link.
- **Project repository link**: The association between a Plane project, a repository, and the connection used, including that project's optional state automation choices.
- **Development record**: A branch, PR/MR, or commit associated with a repository, including provider details, state, author, CI status where applicable, and provider link.
- **Work-item reference**: The association between a development record and one or more Plane work items, including the text source and whether it expresses a closing intent.
- **PR/MR summary comment**: The single provider comment maintained for the work-item references on a PR/MR.
- **Sync delivery and log entry**: A received provider event or outbound provider interaction with its result, diagnostic details, and replay status.
- **Git Sync bot**: A workspace actor used to attribute automated changes when the person responsible for Git activity cannot be matched to a Plane member.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of workspace admins with valid provider access can complete a connection and repository-link setup in under 10 minutes without a Plane host configuration change.
- **SC-002**: At least 95% of valid provider events show their corresponding development activity on the correct work item within 30 seconds.
- **SC-003**: For Git activity whose provider identity matches a personal connection or whose email matches a workspace member, 100% of automated state changes and activity records credit that member; all other automated changes identify the workspace Git Sync bot.
- **SC-004**: Every repeated delivery of the same provider event results in no duplicate development record, state transition, or PR/MR summary comment.
- **SC-005**: All users who can view a work item can find its available linked development activity, and users who cannot view that item cannot retrieve its development activity.
- **SC-006**: No saved provider credential or webhook secret is disclosed in product responses or displayed after its one-time creation view.
- **SC-007**: In a usability review, at least 90% of reviewers can identify the Plane work items, their current states, and their owners from the PR/MR summary comment without opening Plane.
- **SC-008**: Existing legacy GitHub repository links are available through Git Sync after migration, with no loss of repository-to-project associations.

## Assumptions

- A successful connection test demonstrates the provider is reachable and the credentials have the access needed for the selected capabilities; organization-level policies may still limit individual repositories.
- The provider instance must be reachable from the Plane deployment. Self-managed connections can use an optional certificate bundle for internal certificates.
- Draft PRs/MRs are hidden from the Development panel by default and can be included by a user; draft status remains visible when included.
- A PR/MR closed without merging leaves the work item's state unchanged unless the project admin configures an explicit state mapping.
- The v1 branch name format is the work-item identifier followed by a slug of the title; customization is outside the v1 scope.
- Commit history for repositories that are no longer linked is retained for 90 days, after which unlinked-repository commit records may be removed.
- Summary comments containing more than 10 work items are collapsible.
- Sync diagnostic details redact credential and webhook-secret values; full credential-bearing headers are not exposed.
- Git Sync does not synchronize provider issues into Plane or Plane work items into provider issues; it links code activity to Plane work items only.
- The feature is controlled by a workspace-level rollout setting for Cloud beta and is enabled by default in the stated self-managed release.
