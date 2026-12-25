# Feature Specification: Git Sync for GitHub and GitLab

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft specification for approved build  
**Input**: DEV-1460, Git Sync PRD revision 7, 2026-12-07

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a code host and link repositories (Priority: P1)

Halvorsen's workspace admin connects its internal GitLab. A project lead chooses which repositories supply development activity to the project.

**Why this priority**: Teams need to connect the hosts where they already work without requesting changes to the Plane installation.

**Independent Test**: Connect a reachable private host with an internal certificate, test it, save it, then find and link a repository as a project admin.

**Acceptance Scenarios**

1. **Given** a valid base URL and an expired token, **when** the admin tests the connection, **then** the results distinguish a failed group lookup from a successful version lookup.
2. **Given** a member has connected their contractor account, **when** a lead searches that connection in the repository picker, **then** they can link a repository visible through the account.
3. **Given** two projects link the same repository, **when** one lead unlinks it, **then** that project's history stays visible and the other project continues receiving events.

### User Story 2 - See development work on an item (Priority: P1)

A Brightloom engineer references WEB-123 and API-41 in one merge request. Each item's readers can follow the change without searching the monorepo.

**Why this priority**: A shared development record removes manual link maintenance across teams.

**Independent Test**: Use a linked repository with a branch, a request and 21 referenced commits. Open each referenced item as an authorized reader.

**Acceptance Scenarios**

1. **Given** WEB is linked and API is in the same workspace, **when** a request mentions both items in mixed case, **then** both panels link to that request and show its CI result.
2. **Given** a restricted guest can view one item, **when** they open it, **then** they see its linked branch and newest 20 commits. Attempting to read the other item's development data is denied.

### User Story 3 - Credit the work and advance the item (Priority: P1)

Fernhill accepts a fork contribution containing “Closes SDK-88”. Its maintainer merges the change and the planning board reflects the result.

**Why this priority**: Accurate state and attribution make cycle reports useful even when contributors have no Plane account.

**Independent Test**: Configure open and merge mappings and deliver a contributor's open event followed by a mapped maintainer's merge event twice.

**Acceptance Scenarios**

1. **Given** the contributor has no matching member, **when** they open the request, **then** SDK-88 enters the review state with the workspace Git Sync bot credited.
2. **Given** the maintainer has a matching personal account, **when** they merge, **then** SDK-88 enters the configured merged state with one activity crediting that maintainer and linking the request. Redelivery adds no transition or notification.
3. **Given** a commit says “Fixed WEB-123”, **when** it reaches the default branch, **then** WEB-123 enters its project's mapped merged state. Pushing it only to a feature branch does not close the item.

### User Story 4 - Review work-item context in the code host (Priority: P2)

A reviewer can read the referenced items' current context directly in a pull request (PR) or merge request (MR).

**Why this priority**: This serves reviewers who may never open Plane.

**Independent Test**: Edit the references on a request and change a referenced item's state, inspecting the same comment after each change.

**Acceptance Scenarios**

1. **Given** summaries are enabled, **when** a reviewer opens a request referencing two items, **then** one Plane comment contains both items and the fields in FR-017.
2. **Given** a summary already exists, **when** one reference is replaced or its item changes state, **then** the original comment reflects the change without a duplicate.

### User Story 5 - Start a change from Plane (Priority: P2)

An engineer creates an item branch and later opens a draft request from the item.

**Why this priority**: These shortcuts save repetitive naming and linking work.

**Independent Test**: As an item editor without a personal connection, create a branch and open a draft in the selected linked repository.

**Acceptance Scenarios**

1. **Given** WEB-123 is titled “Fix login redirect”, **when** the editor creates a branch, **then** the provider shows web-123-fix-login-redirect based on the default branch.
2. **Given** the branch is ready, **when** the editor opens a draft, **then** the request uses that branch and includes WEB-123 in the title. A read-only guest cannot perform either action.

### User Story 6 - Diagnose sync and preserve legacy history (Priority: P1)

An admin moving from legacy GitHub sync can verify migrated links, investigate a missing event and replay it.

**Why this priority**: Existing customers need continuity and a way to recover deliveries.

**Independent Test**: Open settings twice in a legacy workspace, compare its records before and after, and replay a failed delivery after correcting the connection.

**Acceptance Scenarios**

1. **Given** existing GitHub sync records, **when** the admin opens Git Sync settings, **then** the connections and links appear once and historical issue associations remain traceable.
2. **Given** a failed delivery, **when** the workspace admin replays it, **then** its processing result is visible. A project lead sees only diagnostics for their project's links.

### Edge Cases

- A repeated identifier across title and description contributes one item to the summary. Removing the last reference clears obsolete item details from the existing comment.
- A fork PR is associated through its target repository. An unknown identifier has no effect. Identical project keys in different workspaces resolve independently.
- A mapping pointing to a removed state leaves the item unchanged and records the problem. A late open event cannot reopen a completed item.
- A revoked connection shows that reauthorization is needed. Failed branch or draft creation reports the provider outcome without claiming success. A branch-name collision preserves the existing branch.
- A shared repository record confers no access to another workspace's deliveries, settings or item data. An event must belong to the authenticated connection or installation and its authorized repository.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Workspace admins can create, test, edit and remove workspace connections for github.com through Plane's GitHub App, GHES through a customer-registered app with its ID, key and webhook secret, and hosted or self-managed GitLab through group or personal access tokens with the required access.
- **FR-002** Self-managed setup accepts the entered HTTP or HTTPS base URL, including private names, paths and custom ports, and an optional internal CA bundle. Reachable instances require no Plane host configuration change.
- **FR-003** A connection test reports each version and group or installation lookup separately with status, elapsed time and a safely displayed preview of the first 2 KB of the response. Credentials remain encrypted at rest and write-only after saving, including in test results, logs and programmatic responses.
- **FR-004** Hosted GitHub uses a shared event address and identifies the installation. GHES and GitLab get distinct connection-specific addresses and secrets. Plane offers automatic GitLab group webhook registration when permitted and displays setup details for manual registration.
- **FR-005** Any workspace member can authorize their own GitHub or GitLab account from Profile → Connections. The owner manages the personal connection. Its repositories are available to project leads in that workspace and its provider account identity supports attribution.
- **FR-006** Settings → Integrations → Git Sync and the link picker identify connections by provider, account or organization, base URL, connecting member and status. Workspace members can list connection metadata. Project guests have no Git Sync settings.
- **FR-007** A project's admins can search a selected workspace or personal connection's repositories, link one or more, and manage links and automation. Workspace admins exercise project rights under Plane's existing project membership rules.
- **FR-008** A repository can serve multiple projects. Each verified delivery serves every applicable active link exactly once, regardless of delivery retries or overlapping links.
- **FR-009** Unlinking ends new processing for that project and preserves its existing Development entries.
- **FR-010** Recognize whole project identifier and sequence pairs case-insensitively in branch names, PR/MR titles and descriptions, and commit messages.
- **FR-011** Resolve references anywhere within the receiving workspace, including projects without a direct repository link. Use the referenced item's own project for state decisions.
- **FR-012** Readers with work-item access, including eligible guests, can follow provider links from the Development panel to branches, requests and the newest 20 commits. Requests show title, author, state and CI status.
- **FR-013** Project admins can independently map branch creation, request opening, ready for review, merge and closure without merge to any state in their project. Unmapped events leave state unchanged. Workspace admins can supply defaults for new links.
- **FR-014** Recognize closes, closed, fixes, fixed, resolves and resolved followed by an item identifier in a request title or description on merge, or in a commit message on default-branch push. Apply the item's project merged mapping once.
- **FR-015** Attribute each action to its relevant author, pusher or merger. First match the workspace member's personal account by provider instance and account ID, then match member email using commit author email for commits/pushes or public provider email for requests. Use the workspace Git Sync bot when unmatched. Activity, notifications and cycle analytics credit the resolved actor. Record the Git Sync origin and source request or commit link where applicable.
- **FR-016** Automation preserves items already in the Completed group against backward moves. Retries and manual replay produce no duplicate transitions, activities or comments. Create one bot on first workspace connection and grant it project admin access in linked projects for configured automation.
- **FR-017** Maintain one summary per referenced PR/MR with each item's identifier, title, state, priority, assignees and Plane link. Readers on the code host can see the summary, including on public contributor requests.
- **FR-018** Create and edit the summary through the repository link's connection. Refresh on every request title or description edit and every referenced-item state change. Coalesce updates to the same request within five seconds.
- **FR-019** Summary comments default on. Workspace admins can disable them to stop new posts and edits.
- **FR-020** Members able to edit the item can create a branch from the selected linked repository's default branch using the lowercase identifier and slugified title.
- **FR-021** The same editors can open a draft request from the item's branch targeting the default branch, with the identifier in its title.
- **FR-022** Both actions use the selected link's connection. When the target repository is unambiguous each action requires one click.
- **FR-023** Authenticate incoming GitHub and GHES deliveries by provider signature and GitLab deliveries by connection token. Reject unknown connections and invalid credentials as unauthorized. Acknowledge verified, durably accepted deliveries within one second and deduplicate by provider delivery ID within its source.
- **FR-024** Workspace admins can inspect and replay deliveries in a 30-day sync log. Inbound entries show event type, delivery ID, repository, result, error and payload. Outbound entries show method, URL, request and response headers, response status, duration and the first 2 KB of response body. Redact credential values throughout. Project admins see only entries attributable to their links. Operational errors identify the connection and error-reporting breadcrumbs omit payloads.
- **FR-025** Repository browsing follows provider pagination through 5,000 results. Support provider redirects, connection-specific certificate trust, 15-second connection and 30-second read timeouts, and retries for rate limits and server errors honoring provider retry delays. Limit calls to 50 per second per connection. Keep credentials scoped to their provider destination.
- **FR-026** Plane's public v1 interface permits authorized key holders to read item development data and list or create project links for infrastructure as code. Apply the same item visibility and project administration rules as the signed-in experience.
- **FR-027** On first opening Git Sync settings, migrate legacy GitHub repository and sync records using the workspace integration, preserving issue associations. Reopening or retrying is safe. Display a read-only banner on the legacy page and retain legacy records through 1.16 before retirement in 1.17.
- **FR-028** Gate Cloud beta per workspace with GIT_SYNC from 2027-03-15, target GA on 2027-05-03, and enable by default on self-managed 1.16. Instance admins configure the hosted GitHub App and personal OAuth applications.
- **FR-029** Report connections per workspace, linked repositories, share of requests referencing items, weekly automation transitions, median and 95th-percentile event-to-panel latency, and summary edits per request.

### Key Entities

- **Connection** represents workspace or personal authorization at a particular provider instance, with owner where personal, account identity, credentials, trust settings, status and last sync.
- **Repository and repository link** distinguish the shared code repository (unique provider host and external ID, path, visibility, default branch and URL) from each workspace project's authorization through a particular connection.
- **Branch, pull/merge request and commit** identify provider artifacts within a repository and carry the relevant authorship, status and outbound links.
- **Work-item reference** relates one artifact to one item, recording where the identifier appeared and whether it used a closing keyword.
- **Summary comment** identifies the provider comment, associated request, writing connection and last published content.
- **Delivery and sync log** distinguish replayable inbound event evidence from the time-limited diagnostic history of inbound and outbound traffic.
- **Project automation and workspace bot** represent a project's transition choices and the attributable actor available for unmatched contributors.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A workspace admin completes setup on each supported host type in under ten minutes with the required credentials and network reachability. Private-host setup requires zero Plane host configuration changes.
- **SC-002** From provider event to visible panel entry, median latency is under five seconds and the 95th percentile is under 30 seconds, measured across beta traffic.
- **SC-003** In the contributor and monorepo acceptance journeys, every referenced item shows the correct request and each eligible transition occurs once with the expected actor, including after replay.
- **SC-004** A reviewer can identify the title, state, priority and owners of every referenced item from a single current comment without opening Plane.
- **SC-005** An editor with one linked repository and no personal connection completes each supported creation action in one click and sees the corresponding artifact on the provider.
- **SC-006** All 214 legacy workspaces can account for every pre-migration repository link and issue association following migration, with zero losses or duplicate links.

## Assumptions

- Closing without merge leaves state unchanged by default. Drafts are tracked immediately and hidden by default behind a “Show drafts” control. Custom branch templates are deferred to v1.1.
- After the last link is removed, retain commits referenced in item history indefinitely. Retain other commits for 90 days, then expire them if the repository is still unlinked.
- Summaries with more than ten items use a collapsible list with a visible count. Removing all references leaves a neutral message in the original comment.
- Project mappings are consistent across its links. New links inherit workspace defaults where the project has no overrides. Workspace-wide discovery can show a reference in an unlinked project. Automation there requires that project's configured mapping and an authorized transition. An explicitly removed link stops future updates for that project from that repository.
- A generated webhook secret is displayed once during setup before saving. For a customer-registered GHES app the admin can supply its existing secret or register the newly generated one. Saved secrets can be replaced but never retrieved.
- Email matches must identify a single workspace member. An ambiguous match falls back to the bot. Attribution alone grants no additional permissions.
- Summary publication makes the listed item fields visible to the repository audience. The workspace setting governs this publication. Where several workspaces share a provider request, each workspace controls only its own summary and its own item context.
- Hosted Plane requires network reachability from its published egress addresses. Self-managed Plane requires reachability from its own network. Provider credentials, app registration, certificate trust and provider permission to write are external dependencies.
- V1 covers GitHub and GitLab development activity. Other code hosts, two-way issue sync, browsing code or diffs, in-Plane code review and deployment tracking are outside scope.
