# Feature Specification: Git Sync

**Feature Branch**: `001-git-sync`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved product requirements for Git Sync, a GitHub and GitLab development integration for Plane.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a Git provider and link a repository (Priority: P1)

A workspace admin connects a GitHub or GitLab account, including a self-managed installation, and a project admin links one or more repositories to a project. A repository may serve multiple Plane projects, and members can also make their own provider connections available to projects in their workspace.

**Why this priority**: Connections and repository links are the foundation for every other Git Sync workflow. Supporting self-managed providers without requiring Plane host changes is essential for enterprise adoption.

**Independent Test**: Connect a provider account, verify its connection, browse its repositories, and link a selected repository to a project. Confirm that the repository is available to more than one project and that an authorized member's personal connection can be selected.

**Acceptance Scenarios**:

1. **Given** a workspace admin with a GitHub.com account, **When** they connect the workspace to GitHub, **Then** the connection appears in workspace Git Sync settings and can be used to browse repositories.
2. **Given** a workspace admin with a self-managed GitHub Enterprise or GitLab server, **When** they enter its base address and valid credentials, **Then** Plane tests and saves the connection without requiring a Plane host configuration change.
3. **Given** a provider connection that uses an internal certificate, **When** the admin supplies its certificate bundle and tests the connection, **Then** Plane can validate the connection using that certificate.
4. **Given** a provider connection, **When** an authorized project admin links a repository, **Then** the repository is available to that project and may also be linked to other projects.
5. **Given** a member has added a personal provider connection, **When** a project admin opens the repository picker, **Then** the member's available connection and accessible repositories can be selected.
6. **Given** invalid credentials or an unreachable provider, **When** an admin tests the connection, **Then** the result identifies each check's status, elapsed time, and a limited response excerpt so the admin can diagnose the problem.

---

### User Story 2 - Find Git activity on a work item (Priority: P1)

An engineer or outside contributor references a Plane work-item identifier in a branch, pull/merge request, or commit. Plane associates the Git activity with the matching work item and displays its development context to people who can view that item.

**Why this priority**: Linking code changes to planned work removes manual copy-paste and makes progress visible to the whole team, including contributors who do not have Plane accounts.

**Independent Test**: Link a repository to a project, create branch, pull/merge request, and commit names or descriptions containing valid work-item identifiers, then verify the corresponding work items show those Git records and outgoing links.

**Acceptance Scenarios**:

1. **Given** a linked repository and an identifier in a branch name, pull/merge request title or description, or commit message, **When** the provider reports that activity, **Then** it appears in the matching work item's Development panel.
2. **Given** a repository linked to one project and a valid identifier from another project in the same workspace, **When** the provider reports the reference, **Then** the activity appears on that work item as well.
3. **Given** a work item with linked Git activity, **When** a user who can view the item opens it, **Then** they can see its branches, non-draft pull/merge requests, and up to the 20 most recent commits with relevant author, state, CI status, and provider links.
4. **Given** a user cannot view a work item, **When** they request or navigate to its Development panel, **Then** the panel does not expose the item's Git activity.
5. **Given** a repository is unlinked from a project, **When** new provider events arrive, **Then** they no longer add activity for that project while previously recorded Development-panel history remains visible.

---

### User Story 3 - Automate work-item state changes (Priority: P1)

A project admin chooses which provider events move work items to the project's states. When a matching pull/merge request or default-branch commit is opened, readied for review, merged, or closed without merging, Plane applies the configured transition and credits the person responsible for the Git activity when that person can be identified.

**Why this priority**: Timely and correctly attributed state changes keep project progress and cycle reporting accurate without relying on engineers to update Plane manually.

**Independent Test**: Configure state mappings for a project and deliver representative provider events, including a closing keyword. Verify the resulting state, activity attribution, and behavior for completed items and repeated event delivery.

**Acceptance Scenarios**:

1. **Given** a project admin has mapped an event to a project state, **When** that event occurs for a referenced work item, **Then** the item moves to the mapped state and the activity identifies the Git actor and provider link.
2. **Given** a pull/merge request title or description contains a supported closing keyword and work-item identifier, **When** the request is merged, **Then** the item moves to the project's configured merged state.
3. **Given** a commit message contains a supported closing keyword and identifier, **When** that commit is pushed to the repository's default branch, **Then** the referenced item moves to the project's configured merged state.
4. **Given** the Git actor has a matching personal connection or matching Plane email, **When** automation changes an item, **Then** the change is attributed to that Plane user; otherwise it is attributed to the workspace Git Sync identity.
5. **Given** an item is already in a completed state, **When** a Git event would move it to a non-completed state, **Then** it remains completed.
6. **Given** the provider reports the same event more than once, **When** Plane processes the repeated report, **Then** it does not duplicate activity or apply additional transitions.
7. **Given** a pull/merge request closes without merging, **When** its closing event is processed, **Then** the item's state remains as it was unless the project has explicitly mapped that event to a state.

---

### User Story 4 - Give reviewers work-item context on the pull/merge request (Priority: P2)

Reviewers see a single Plane summary on each pull/merge request that references work items. The summary helps reviewers understand the work item's status and ownership without leaving their code host.

**Why this priority**: Showing planning context where code is reviewed reduces tab switching and helps reviewers understand the purpose and status of a change.

**Independent Test**: Enable summaries, open a pull/merge request referencing one or more items, and verify that one summary is created and updated when references or item details change. Disable summaries and verify further updates stop.

**Acceptance Scenarios**:

1. **Given** a pull/merge request references one or more work items and summaries are enabled, **When** Plane processes the references, **Then** one summary appears on the request with each item's identifier, title, state, priority, assignees, and Plane link.
2. **Given** a summary already exists, **When** the request's references or a referenced item's state changes, **Then** the existing summary is updated rather than a second summary being added.
3. **Given** summaries are disabled for a workspace, **When** a request or referenced item changes, **Then** Plane does not create or update a summary.
4. **Given** a summary includes more than 10 work items, **When** reviewers view it, **Then** the list can be collapsed to keep the request readable.

---

### User Story 5 - Start code work from Plane (Priority: P2)

A project member who can edit a work item starts a branch or opens a draft pull request directly from that item, using a repository linked to its project.

**Why this priority**: Starting code work from the planning context makes it easier to preserve the work-item reference and reduces setup steps.

**Independent Test**: From an editable work item with a linked repository, create a branch and open a draft pull request. Confirm the selected repository is used and the work-item identifier appears in the resulting names or title.

**Acceptance Scenarios**:

1. **Given** an editable work item and a linked repository, **When** a member chooses Create branch, **Then** a branch is created from the repository's default branch with the work-item identifier and a readable title-based name.
2. **Given** an editable work item with a branch in a linked repository, **When** a member chooses Open draft pull request, **Then** a draft pull request is opened from that branch and its title includes the work-item identifier.
3. **Given** a user cannot edit a work item or the repository connection lacks access, **When** they attempt a branch or pull request action, **Then** Plane denies the action or explains that the repository action could not be completed without exposing credentials.

---

### User Story 6 - Diagnose and maintain Git Sync (Priority: P3)

Workspace and project admins review recent synchronization activity, replay a failed inbound event, manage connections, and migrate from the legacy GitHub integration without losing existing repository links.

**Why this priority**: Clear diagnostics and a safe transition let admins operate the integration and recover from provider or network issues.

**Independent Test**: Review the sync log as a workspace admin and as a project admin, inspect an event and provider-call result, replay an event, and verify migrated legacy links remain available.

**Acceptance Scenarios**:

1. **Given** a workspace admin opens the sync log, **When** they review the previous 30 days, **Then** they can inspect inbound event results and outbound provider-call method, address, non-secret request headers, response status and headers, duration, and limited response excerpt.
2. **Given** a project admin opens the sync log, **When** they review activity, **Then** they see entries only for repository links in their project.
3. **Given** an authorized admin selects a stored inbound event for replay, **When** replay is requested, **Then** Plane processes the stored event again without creating duplicate records or transitions.
4. **Given** a workspace uses the legacy GitHub integration, **When** it is migrated to Git Sync, **Then** its existing repositories and project links remain usable and the legacy settings page explains the replacement.
5. **Given** a connection credential or webhook secret has been saved, **When** a user views the connection or requests its details, **Then** secret values are never displayed or returned.
6. **Given** a workspace admin sets default state mappings, **When** a new repository link is created, **Then** the new link starts with those defaults and its project admin can adjust them.
7. **Given** a user with access to a work item uses Plane's supported programmatic interface, **When** they read the item's development information, **Then** they receive the same permitted development details shown in Plane; a project admin can also create or read repository links through that interface.
8. **Given** Git Sync is disabled for a workspace, **When** a workspace member attempts to use Git Sync, **Then** the feature is unavailable until enabled for that workspace.

### Edge Cases

- Provider credentials are invalid, expired, revoked, or lack access to a selected repository.
- A self-managed provider is reachable only on a private network, uses a non-public certificate, or redirects a request through a proxy or sign-on page.
- A repository is linked to multiple projects, and an event references items in several projects or elsewhere in the workspace.
- An identifier is malformed, has different letter casing, does not exist, or refers to a work item the viewer cannot access.
- A pull/merge request has no references, is a draft, changes its title or description, or closes without merging.
- A provider sends an event again, sends events out of order, or Plane cannot reach the provider during processing.
- A Git actor has no matching Plane account, or multiple potential Plane accounts have the same matching email.
- A project has no configured state for an event, or an automated transition would move a completed work item backwards.
- A repository is unlinked while provider activity is still arriving; historical activity remains, but new activity stops for that project.
- A legacy connection or link cannot be migrated because its former credentials are no longer valid; admins are told which reconnection step is required, and existing recorded history is retained.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins MUST be able to connect GitHub.com through Plane's GitHub App, GitHub Enterprise Server through an app registered on that server, and GitLab.com or self-managed GitLab through an access token.
- **FR-002**: For self-managed GitHub Enterprise Server and GitLab connections, admins MUST be able to supply the provider's base address, including private host names and ports, and optionally provide a certificate bundle for internal certificates. Connecting MUST NOT require a change to the Plane host configuration.
- **FR-003**: Admins MUST be able to test a connection before saving it. The result MUST show the status, elapsed time, and first 2 KB of response for each provider identity/version check.
- **FR-004**: Each self-managed connection MUST have its own provider event address and generated shared secret. GitHub.com events MUST use Plane's shared GitHub App event address. Plane MUST reject events that fail provider authentication.
- **FR-005**: Any workspace member MUST be able to connect their own GitHub or GitLab account from profile settings. Personal connections MUST be selectable for repository linking and Git-activity attribution within that workspace.
- **FR-006**: Connection listings MUST show the provider, connected account or organization, base address when applicable, connecting member, and connection status. Saved access tokens, private keys, OAuth tokens, and webhook secrets MUST never be shown or returned after saving.
- **FR-007**: Project admins MUST be able to browse repositories available through a workspace or personal connection and link selected repositories to their project.
- **FR-008**: A repository MUST be linkable to multiple projects. Provider activity for that repository MUST be considered for each linked project and matching work item across the workspace.
- **FR-009**: Unlinking a repository MUST stop new activity from being associated through that project link while preserving already recorded development history.
- **FR-010**: Plane MUST recognize case-insensitive work-item identifiers in branch names, pull/merge request titles and descriptions, and commit messages.
- **FR-011**: A work item's Development panel MUST show its linked branches, non-draft pull/merge requests with title, author, state and CI status, and up to the 20 most recent commits. Each entry MUST link to its provider page.
- **FR-012**: Development-panel visibility MUST follow the same access rules as the work item, including restricted guest access.
- **FR-013**: Project admins MUST be able to optionally map branch-created, pull/merge-request-opened, ready-for-review, merged, and closed-without-merge events to any state in their project.
- **FR-014**: Supported closing keywords followed by a work-item identifier in a pull/merge request title or description MUST move the referenced item to the project's configured merged state when that request is merged. The same keywords in a commit message MUST do so when the commit is pushed to the repository's default branch.
- **FR-015**: Automated state changes and related activity MUST be attributed to the matching personal connection first, then to a workspace member with a matching provider public or commit-author email, and otherwise to the workspace Git Sync identity.
- **FR-016**: Automation MUST NOT move a work item from a completed state to a non-completed state. Repeated provider events MUST NOT create duplicate activity or repeated effects.
- **FR-017**: When a pull/merge request references work items and workspace summaries are enabled, Plane MUST maintain a single summary on that request listing each item's identifier, title, state, priority, assignees, and Plane link.
- **FR-018**: The summary MUST be updated when request references or referenced-item states change, and MUST be created or edited through the connection used to link the repository.
- **FR-019**: Workspace admins MUST be able to turn summaries off; summaries MUST be on by default.
- **FR-020**: Members who can edit a work item MUST be able to create a branch from a linked repository's default branch. The branch name MUST include the work-item identifier and a readable form of its title.
- **FR-021**: Members who can edit a work item MUST be able to open a draft pull/merge request from its branch, with the work-item identifier in the request title.
- **FR-022**: Branch and draft pull/merge request actions MUST use the connection associated with the repository link.
- **FR-023**: Workspace admins MUST be able to inspect the previous 30 days of Git Sync activity, including each inbound event's type, identifier, repository, result, error, and event details, and each outbound provider call's method, address, non-secret request headers, response status and headers, duration, and first 2 KB of response.
- **FR-024**: Project admins MUST be able to view sync-log entries only for repository links in their project. Workspace admins MUST be able to view all workspace entries.
- **FR-025**: Workspace admins MUST be able to replay a stored inbound event. Replaying MUST preserve the event's normal de-duplication and idempotency behavior.
- **FR-026**: Plane MUST migrate existing legacy GitHub repository connections and project links into Git Sync without losing those links or their recorded development history. The legacy settings page MUST identify Git Sync as the replacement while the transition is in progress.
- **FR-027**: Users with access to a work item's representation through Plane's supported programmatic interface MUST be able to read its development information there. Project admins MUST be able to manage repository links through that interface.
- **FR-028**: The Git Sync feature MUST be controllable per workspace so it can be enabled for the cloud beta and enabled by default for self-managed installations in the stated release.
- **FR-029**: Workspace admins MUST be able to configure default state mappings that are applied when a new repository link is created; project admins MUST be able to adjust those mappings for their project.

### Key Entities *(include if feature involves data)*

- **Git connection**: A workspace or a member's authorized connection to a Git provider, including provider identity, access status, and protected credentials.
- **Repository**: A Git repository made available through a connection, including its provider address, path, default branch, visibility, and web link.
- **Repository link**: The relationship between a repository and a Plane project, including the connection used and that project's optional state automation choices.
- **Git activity**: A branch, pull/merge request, or commit associated with a repository, including its provider identity, author, status, and provider link.
- **Work-item reference**: The relationship between a Git activity and one or more Plane work items, including where the identifier was found and whether it is a closing reference.
- **Summary comment**: The single provider-side comment maintained for a pull/merge request that references Plane work items.
- **Event delivery and sync-log entry**: A recorded inbound provider event or outbound provider interaction, its processing outcome, diagnostics, and replay status where applicable.
- **Git Sync identity**: The workspace actor used for automated changes when the provider actor cannot be matched to a Plane member.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can connect a supported cloud or self-managed provider and link its first repository in under 10 minutes without changing Plane host configuration.
- **SC-002**: At least 95% of valid provider events appear in the relevant Development panel within 30 seconds of provider delivery; median event-to-panel time is under 5 seconds.
- **SC-003**: At least 95% of supported merge events with valid closing references move the intended work item to its configured merged state without manual intervention.
- **SC-004**: At least 95% of pull/merge requests that reference a work item and have summaries enabled display an accurate summary of all resolved references.
- **SC-005**: All saved provider credentials and webhook secrets remain unavailable in connection details and member-facing diagnostic views after they are saved.
- **SC-006**: Existing legacy repository links in the 214 workspaces identified for migration remain available after migration, with no loss of recorded development history.
- **SC-007**: At least 90% of admins completing a connection test can distinguish invalid credentials from an unreachable host, proxy response, or unexpected provider page using the displayed diagnostic information.

## Assumptions

- A pull/merge request closed without merging leaves work-item state unchanged by default; a project may choose an explicit mapping if a team wants a transition.
- Draft pull/merge requests are hidden from the Development panel until they are ready for review. They can still trigger the project's configured opened-event automation.
- Branch naming uses the fixed `<identifier>-<slugified-title>` format in this release; project-specific templates are deferred.
- Git activity retained for repositories after they are unlinked is kept as history. For activity belonging to a repository that is no longer linked anywhere, commit records are retained for 90 days before cleanup.
- A summary containing more than 10 work items is collapsible.
- For diagnostic logs, authorization secrets and other credential values are removed from request headers and response excerpts before display; non-secret diagnostic details remain visible to authorized admins.
- Self-managed providers must be reachable from the applicable Plane environment. Plane Cloud connections use Plane Cloud's published egress addresses; self-managed installations may use their local network.
- A personal connection is visible as a repository-link option to workspace project admins and is used to identify its owner when that provider account performs Git activity.
- Provider-delivery processing is expected to be asynchronous; an accepted provider event is reflected in the panel within the success criteria above under normal provider availability.
- Cloud beta and general availability dates and self-managed release version follow the approved PRD rollout plan.

