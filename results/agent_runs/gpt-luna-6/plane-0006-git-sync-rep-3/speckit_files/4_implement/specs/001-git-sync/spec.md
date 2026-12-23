# Feature Specification: Git Sync

**Feature Branch**: Not specified

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create a first-class GitHub and GitLab development integration for Plane, including workspace and personal connections, repository links, work-item references, state automation, PR summaries, and actions from work items."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a code host and link a repository (Priority: P1)

A workspace admin connects GitHub or GitLab, including a self-managed instance, and a project admin links one or more repositories to a project. A repository may serve several projects. People setting up a connection can test it and see useful diagnostics before relying on it.

**Why this priority**: Connections and repository links are the foundation for every other Git Sync capability. Self-managed customers must be able to connect without asking their Plane host operator to change its configuration.

**Independent Test**: Connect a GitHub or GitLab account, test the connection, and link a repository to a project. Confirm that an authorized project admin can select it and that the connection and linked repository are shown with their status.

**Acceptance Scenarios**:

1. **Given** a workspace admin with a valid GitHub or GitLab account, **When** they add a connection, **Then** Plane records the provider, account, connection owner, and connection status and makes the connection available in the repository picker.
2. **Given** a workspace admin connecting a self-managed GitHub Enterprise Server or GitLab instance, **When** they enter its base address, credentials, and any required certificate bundle and test the connection, **Then** Plane reports the status, elapsed time, and a limited response sample for each diagnostic request without requiring a change to the Plane host configuration.
3. **Given** a project admin and an available connection, **When** they link a repository, **Then** the repository appears in that project's settings and may also be linked to other projects.
4. **Given** a repository linked to a project, **When** a project admin unlinks it, **Then** future activity stops being associated with that project while previously collected development history remains visible.
5. **Given** saved connection credentials, **When** a member views connection details or requests connection data, **Then** saved tokens, private keys, and webhook secrets are not displayed or returned; a newly generated webhook secret is shown only once when first created.
6. **Given** a provider delivery or outgoing operation, **When** a workspace admin opens the sync log, **Then** they can inspect its result and diagnostic details and replay an inbound delivery; a project admin sees only entries for their project's linked repositories.
7. **Given** a workspace still using the legacy GitHub integration, **When** an admin opens Git Sync settings, **Then** the existing repositories and links are migrated without data loss and the old settings page explains that it is read-only until retirement.

---

### User Story 2 - See code activity and automate work-item states (Priority: P1)

An engineer mentions a Plane work-item identifier in a branch, pull/merge request, or commit. Plane associates the code activity with the item, displays it in the Development panel, and moves the item according to the project's configured state rules. Work across repositories and projects can be understood without asking every engineer to connect an account.

**Why this priority**: This replaces copy-paste tracking and stale cycle data, the core problem Git Sync is intended to solve.

**Independent Test**: Link a repository, create branch and pull/merge request activity that references an item, and deliver a merge event. Confirm that the activity appears on the item, configured state transitions occur, and the activity is attributed to the person who did the work when identity can be matched.

**Acceptance Scenarios**:

1. **Given** a repository linked to one or more projects, **When** an identifier appears in a branch name, pull/merge request title or description, or commit message, **Then** the matching item is linked even when it belongs to a different project in the same workspace.
2. **Given** a referenced work item, **When** a member opens its Development panel, **Then** they can see its linked branches, pull/merge requests with author, state and CI status, and its 20 most recent commits, with links to the code host.
3. **Given** project state mappings are configured, **When** a branch or pull/merge request event occurs, **Then** the referenced item moves to the mapped state and its activity records identify the work actor or the Git Sync bot when no Plane user can be matched.
4. **Given** a pull/merge request contains a supported closing keyword and item identifier, **When** the request is merged, **Then** the item moves to the project's configured merged state; a closing keyword in a commit message has the same effect when that commit reaches the default branch.
5. **Given** a work item is already in a Completed-group state, **When** a later or repeated provider event would move it to a state outside that group, **Then** the item remains completed and repeated event delivery does not create duplicate effects.
6. **Given** a code-host user has no matching Plane identity, **When** their activity triggers state automation, **Then** Plane applies the transition as the workspace's Git Sync bot and still shows the code activity.

---

### User Story 3 - Give reviewers Plane context on the pull/merge request (Priority: P2)

Reviewers see a single Plane-authored summary on each pull/merge request that references work items. The summary gives them enough information to understand the work without leaving the code host.

**Why this priority**: Reviewers asked for item context where they review code; this reduces context switching and helps outside contributors' changes reach the right work.

**Independent Test**: Open a pull/merge request that references one or more items. Confirm that one summary is created, contains each item's identifier, title, state, priority, assignees, and Plane link, and is updated when references or item state change.

**Acceptance Scenarios**:

1. **Given** a pull/merge request references at least one work item, **When** Plane processes it and summaries are enabled, **Then** one summary comment lists the referenced items and their current context.
2. **Given** the pull/merge request's title, description, or item state changes, **When** Plane refreshes its summary, **Then** it edits the existing comment rather than adding another summary comment.
3. **Given** an administrator turns summaries off for the workspace, **When** a referenced pull/merge request is processed, **Then** Plane does not create or update a summary comment.
4. **Given** an enabled summary lists more than ten items, **When** it is displayed on the code host, **Then** the item list is collapsible.

---

### User Story 4 - Start code work from a Plane item (Priority: P2)

A project member with permission to edit an item creates a branch or opens a draft pull request from that item, using a repository linked to its project.

**Why this priority**: These actions remove manual setup and make the identifier available early in the development workflow.

**Independent Test**: From an editable work item in a project with a linked repository, create a branch and then open a draft pull request. Confirm each is created in the selected repository with the item identifier included and appears in the Development panel.

**Acceptance Scenarios**:

1. **Given** an editable work item and a linked repository, **When** a project member chooses Create branch, **Then** a branch named from the work-item identifier and a slug of its title is created from the repository's default branch.
2. **Given** an item branch and a linked repository, **When** a project member chooses Open draft PR, **Then** a draft pull/merge request is created with the item identifier in its title.
3. **Given** several repositories are linked, **When** a member chooses either action, **Then** the action is performed using the connection through which the chosen repository was linked.
4. **Given** a user cannot edit the work item, **When** they view it, **Then** they cannot create a branch or draft pull/merge request from it.

---

### User Story 5 - Connect a personal code-host account for attribution (Priority: P2)

Any workspace member can connect their own GitHub or GitLab account in profile settings. Project admins may use repositories visible through those connections, and Git activity from the matching account is attributed to that member.

**Why this priority**: Personal connections cover repositories unavailable to workspace credentials and provide a reliable identity match, while remaining optional for engineers.

**Independent Test**: Connect a personal account, link one of its repositories to a project, and produce activity from that provider identity. Confirm the activity is attributed to the connected Plane member and that the connection owner can manage their own connection.

**Acceptance Scenarios**:

1. **Given** a workspace member, **When** they connect GitHub or GitLab from profile settings, **Then** their personal connection is available to project admins in the repository picker.
2. **Given** provider activity matches a member's personal connection, **When** Plane records the activity or runs automation, **Then** the connected member is identified as the actor.
3. **Given** a personal connection, **When** a different member attempts to edit or remove it, **Then** the action is denied; the owner can manage it.

### Edge Cases

- A provider event references an unknown or malformed work-item identifier; Plane leaves unrelated items unchanged and records a useful diagnostic.
- One pull/merge request mentions several items across several projects; all valid workspace items are linked and represented in the summary.
- The same repository is linked to multiple projects; each project receives applicable activity, while each matching item is resolved across the workspace.
- An outside contributor has no Plane account; their activity is still shown and unmatched automation is attributed to the workspace Git Sync bot.
- A provider delivers the same event more than once; Plane does not duplicate activity or repeat a state transition.
- A connection is revoked, unavailable, rate-limited, or returns an unexpected redirect or proxy response; Plane shows actionable status in connection diagnostics and the sync log, and does not treat the failed operation as successful.
- A linked repository is removed from a project; existing development entries remain as history, but new events no longer apply to that project.
- A pull/merge request is closed without merging; the item remains in its current state unless another explicitly configured event applies.
- A branch, pull/merge request, or commit contains several identifiers or an identifier with different letter casing; each valid identifier is resolved case-insensitively.
- A member can view a work item only under restricted guest permissions; the Development panel follows the same visibility rules as the item and reveals no inaccessible item details.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins MUST be able to connect GitHub.com through Plane's GitHub App, GitHub Enterprise Server through a customer-registered GitHub App, and GitLab.com or self-managed GitLab using a group or personal access token. Self-managed connections MUST use the base address exactly as entered, accept an optional certificate bundle, and work without a change to the Plane host configuration. Plane MUST provide a connection-specific callback address and generated secret and register a group webhook automatically when the credentials allow it; administrators MUST be able to configure the webhook themselves otherwise. Plane MUST verify the source of provider events before processing them.
- **FR-002**: Members MUST be able to create and manage their own personal GitHub or GitLab connections from profile settings through an account authorization flow. Personal connections MUST be available to project admins for repository selection and used to match provider identities to Plane members.
- **FR-003**: Connection testing MUST display the result, HTTP status, elapsed time, and up to the first 2 KB of response content for each diagnostic request, so admins can distinguish credential, access, proxy, and address problems.
- **FR-004**: Connection listings MUST show provider, account or organization, base address when applicable, connection owner, and connection status. Only workspace admins may manage workspace connections; only the owner may manage a personal connection.
- **FR-005**: Saved access tokens, private keys, refresh tokens, and webhook secrets MUST be stored protected and MUST NOT be displayed or returned after saving. A newly generated webhook secret MAY be shown once at initial setup and MUST not be revealed again.
- **FR-006**: Project admins MUST be able to browse repositories available through workspace or personal connections and link them to a project. A repository MUST be linkable to multiple projects.
- **FR-007**: Unlinking a repository MUST stop new activity from being associated with that project while preserving existing Development-panel history.
- **FR-008**: Plane MUST recognize case-insensitive work-item identifiers in branch names, pull/merge request titles and descriptions, and commit messages. It MUST resolve identifiers across the workspace, including items in projects other than the repository's linked project.
- **FR-009**: The Development panel MUST show linked branches, pull/merge requests, and the 20 most recent commits. Pull/merge request details MUST include title, author, state, and CI status, and each entry MUST link to the code host.
- **FR-010**: Project admins MUST be able to map each of these events independently to a project state: branch created, pull/merge request opened, pull/merge request ready for review, pull/merge request merged, and pull/merge request closed without merge. Any mapping MAY be left unset.
- **FR-011**: Supported closing keywords (`close`, `closes`, `closed`, `fix`, `fixes`, `fixed`, `resolve`, `resolves`, `resolved`) followed by an item identifier in a pull/merge request title or description MUST move the item to the configured merged state when the request merges. Such a keyword in a commit message MUST move the item when the commit reaches the default branch.
- **FR-012**: Plane MUST attribute code activity and automation to a matching personal connection first, then to a workspace member matched by email where available, and otherwise to the workspace Git Sync bot. The bot MUST be able to apply project state mappings.
- **FR-013**: Automation MUST NOT move an item out of a Completed-group state and MUST produce no duplicate effect when the same provider event is delivered again.
- **FR-014**: When enabled, Plane MUST maintain one summary comment per referenced pull/merge request. It MUST show each item's identifier, title, state, priority, assignees, and Plane link, and update that comment when the request's references or a referenced item's state changes.
- **FR-015**: Workspace admins MUST be able to disable summary comments for the workspace; they MUST be enabled by default. Lists longer than ten items MUST be collapsible.
- **FR-016**: Members with permission to edit an item MUST be able to create a branch named from its identifier and slugified title from the selected repository's default branch, and open a draft pull/merge request from the item's branch with its identifier in the title.
- **FR-017**: Branch and draft pull/merge request actions MUST use the connection associated with the selected repository link. Users without edit permission MUST NOT be able to perform these actions.
- **FR-018**: The sync log MUST be available for 30 days. Workspace admins MUST be able to view all workspace entries and replay an inbound delivery; project admins MUST see entries related to their linked repositories. Entries MUST include inbound event type, delivery identifier, repository, result, error, and payload, plus outbound request method, URL, redacted headers, response status and headers, duration, and up to the first 2 KB of response body.
- **FR-019**: The sync log and connection diagnostics MUST expose enough information to diagnose provider, rate-limit, and proxy failures without exposing saved credentials. Detailed event payloads MUST be excluded from error-reporting breadcrumbs.
- **FR-020**: The Development panel MUST follow the same access and restricted-guest visibility rules as its work item. Workspace and project settings MUST be available only to the roles defined for those settings.
- **FR-021**: The feature MUST be controlled by a workspace-level availability setting during the Cloud beta beginning 2027-03-15, reach Cloud general availability on 2027-05-03, and be enabled by default in self-managed release 1.16.
- **FR-022**: Existing legacy GitHub repository and synchronization data MUST be migrated into the new connection and repository-link experience without data loss. The legacy settings page MUST identify the replacement as read-only until the legacy models are retired.
- **FR-023**: The v1 feature MUST support GitHub and GitLab only. It MUST NOT provide two-way issue synchronization, code browsing or review inside Plane, or deployment tracking.

### Key Entities *(include if feature involves data)*

- **Connection**: A workspace-owned or member-owned authorization to a GitHub or GitLab account or instance, with provider, account, address, status, and protected credentials.
- **Repository**: A code-host repository identifiable across links, with its host, path, default branch, visibility, and web address.
- **Repository link**: The relationship between a repository and a Plane project, including the connection used and that project's event-to-state mappings.
- **Development activity**: A branch, pull/merge request, or commit associated with a repository, with its provider details, author, state, CI status when applicable, and code-host link.
- **Work-item reference**: The association between a work item and a branch, pull/merge request, or commit, including where the identifier was found and whether it is a closing reference.
- **Summary comment**: The single code-host comment associated with a pull/merge request and refreshed with the current state of referenced work items.
- **Sync log entry**: A retained record of an incoming provider delivery or outgoing provider request, its result, diagnostics, and associated repository or connection.
- **Git Sync bot**: A workspace identity used as the actor when provider activity cannot be matched to a Plane member.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can complete a GitHub or GitLab connection and link a repository to a project in under 10 minutes without requesting a Plane host configuration change.
- **SC-002**: At least 95% of valid provider events for linked repositories appear on the relevant work items within 30 seconds; median event-to-panel time is under 5 seconds.
- **SC-003**: At least 95% of work-item state changes caused by provider events are attributed to the matching Plane member when identity information matches an existing personal connection or member email; otherwise the Git Sync bot is recorded as actor.
- **SC-004**: For every eligible pull/merge request with summaries enabled, reviewers can find one current summary containing all recognized referenced work items, with no duplicate summary comments.
- **SC-005**: At least 95% of eligible branch-creation and draft pull/merge request actions initiated by users with edit permission complete successfully on the selected linked repository.
- **SC-006**: A workspace admin can identify whether a failed connection or provider operation relates to credentials, permissions, address/proxy behavior, or rate limits from the displayed diagnostics and sync log, without seeing saved credential values.
- **SC-007**: Migration preserves all legacy repository links and synchronization records for the 214 workspaces using the existing integration at launch.

## Assumptions

- Pull/merge requests in draft state are included in the Development panel and labeled with their draft status.
- Closing a pull/merge request without merging does not automatically restore an earlier item state. Any explicit project mapping for the closed-without-merge event takes precedence.
- Branch names use the fixed `<identifier>-<slugified-title>` format in v1; administrators cannot customize the template.
- Activity for repositories that are no longer linked is retained for 90 days when no project link remains, after which unlinked activity may be removed.
- A summary with more than ten referenced items is rendered as a collapsible list.
- The workspace feature availability setting gates Git Sync during the beta; the dates in the PRD define the intended rollout sequence.
- Where connection providers expose status and identity data differently, Plane presents the available account, status, and diagnostic details without changing the permission rules in this specification.
- The v1 scope excludes Bitbucket, Azure DevOps, Gitea, two-way issue synchronization, in-Plane code review, code browsing, and deployment tracking.
