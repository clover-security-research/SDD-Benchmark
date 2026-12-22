# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync-integration`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Git Sync — GitHub & GitLab Development Integration' (doc rev 7, 2026-12-07): workspace and personal connections to GitHub (github.com App, GitHub Enterprise Server) and GitLab (gitlab.com, self-managed); repository links to one or more projects; automatic linking of branches, pull/merge requests and commits that mention work-item identifiers into a Development panel; per-project state automation and closing keywords; a PR summary comment kept up to date on the code host; Create branch / Open draft PR from a work item; a sync log; and migration of the legacy GitHub integration."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Workspace admin connects a Git provider (Priority: P1)

A workspace admin opens the workspace's Git Sync settings and adds a connection to GitHub (github.com through Plane's GitHub App, or a GitHub Enterprise Server instance through a GitHub App the customer registered) or GitLab (gitlab.com or a self-managed instance, with a group or personal access token). For self-managed providers the admin enters the instance's base URL and may upload a CA bundle for internal certificates. Before saving, the admin runs *Test connection*, which checks that the instance is reachable and the credential works, and reports each check's outcome in enough detail to tell a wrong token from a wrong URL, an SSO interstitial or a proxy error. After saving, the admin sees the connection's webhook address and its webhook secret (the secret only once) and, where the credential allows, Plane registers the webhook on the provider automatically.

**Why this priority**: Nothing else in Git Sync works without a connection. It is also the step that failed for Halvorsen Maritime in the legacy integration (three weeks waiting on infrastructure changes).

**Independent Test**: Can be fully tested by creating a connection to each provider type, running *Test connection* against a working and a misconfigured instance, saving, and confirming the connection is listed with its status and that its credential can never be read back.

**Acceptance Scenarios**:

1. **Given** a workspace admin with a valid self-managed GitLab base URL and a group access token, **When** they run *Test connection*, **Then** they see, for the version check and the group check, the outcome (status, elapsed time and a bounded excerpt of the response) and can save the connection.
2. **Given** a saved connection, **When** the admin views it later (in the UI or through any API), **Then** the token, private key and webhook secret are never shown; only a "set" indicator and the option to replace or rotate them.
3. **Given** the connection is saved and the token has permission to manage group webhooks, **When** the save completes, **Then** Plane registers the webhook on the provider and shows the webhook address; the webhook secret is displayed exactly once.
4. **Given** a base URL that points to a destination that is not permitted for this Plane instance (see FR-006), **When** the admin tests or saves the connection, **Then** the request is not sent, and the admin sees a clear message that the address is not allowed and how an instance administrator can permit private Git hosts.
5. **Given** a workspace member who is not a workspace admin, **When** they try to create, edit, test or delete a workspace connection, **Then** the action is refused.
6. **Given** a self-managed GitLab on a private network and a self-managed Plane instance whose instance administrator has allowed that network in the instance admin settings, **When** the workspace admin creates the connection, **Then** it works without any change to the Plane host's environment, files or deployment.

---

### User Story 2 - Project lead links repositories and configures automation (Priority: P1)

A project admin opens the project's Git Sync settings, chooses one of the connections they are allowed to use, browses or searches the repositories that connection can see, and links one or more repositories to the project. For each link they optionally map Git events (*branch created*, *PR opened*, *PR ready for review*, *PR merged*, *PR closed without merge*) to any of the project's states. One repository can be linked to several projects (monorepos).

**Why this priority**: Links decide which repositories' events reach which projects and are the prerequisite for references, automation and actions.

**Independent Test**: Can be tested by linking a repository to two projects, configuring different mappings on each, and verifying the link appears with the connection it was made through; unlinking one leaves the other working.

**Acceptance Scenarios**:

1. **Given** a project admin and a workspace connection, **When** they search the repository browser and pick a repository, **Then** a link is created recording the repository, the project and the connection used.
2. **Given** a repository already linked to project WEB, **When** the admin of project API links the same repository, **Then** both links coexist and events for that repository apply to both projects.
3. **Given** a request to link a repository identifier that the chosen connection cannot actually see, **When** the link is submitted, **Then** it is refused.
4. **Given** a linked repository, **When** the project admin unlinks it, **Then** no new events are applied to that project, and existing Development-panel entries remain visible as history.
5. **Given** a project member, guest, or a member of a different project, **When** they try to create, change or remove a link or its automation, **Then** the action is refused.
6. **Given** another member's personal connection, **When** a project admin who is not its owner opens the connection picker, **Then** that personal connection is shown (with "connected by") but cannot be used to browse repositories or create a link (see FR-012).

---

### User Story 3 - Development panel shows Git activity on a work item (Priority: P1)

An engineer names a branch `web-123-fix-login-redirect`, opens a PR titled "Fix login redirect (WEB-123)" and pushes commits mentioning `WEB-123`. Within seconds, the work item WEB-123 shows a Development panel listing the branch, the PR (title, author, state, CI status, draft badge) and the latest commits, each linking to the provider. Identifiers are recognized case-insensitively and resolve to any project in the same workspace, so a monorepo PR that mentions `WEB-123` and `API-45` appears on both items.

**Why this priority**: Visibility of development work on the item is the core value and the most-requested capability; it is also usable without any automation.

**Independent Test**: Can be tested by sending provider events for a linked repository that reference one or more identifiers and verifying the entries appear on the right items within the latency target, with correct visibility for guests.

**Acceptance Scenarios**:

1. **Given** a repository linked to project WEB, **When** a PR referencing `web-123` is opened, **Then** it appears on WEB-123's Development panel within 30 seconds (typically within 5 seconds).
2. **Given** a monorepo linked to WEB and API, **When** an MR mentions WEB-123 and API-45, **Then** the MR appears on both items.
3. **Given** a PR mentioning `OPS-7`, where OPS is a project in the same workspace that has no link to the repository, **When** the event is processed, **Then** the PR appears on OPS-7's Development panel, but no state automation is applied to OPS-7 (see FR-029) and OPS-7 is not described in the PR summary comment (see FR-036).
4. **Given** an identifier that matches no work item in the link's workspace (or matches an item in a different workspace), **When** the event is processed, **Then** nothing is linked and no information about other workspaces is used or revealed.
5. **Given** a restricted guest who can only see items they created, **When** they open a work item, **Then** they see the Development panel only on items they are allowed to see, and the panel API refuses requests for other items.
6. **Given** the same delivery is received twice, **When** both are processed, **Then** the panel shows each branch, PR and commit once.

---

### User Story 4 - Work items move through states automatically, credited to the right person (Priority: P2)

When a PR referencing WEB-123 is opened, the item moves to the project's mapped *In Review* state; when it merges, the item moves to *Done*. Closing keywords (`Fixes WEB-123`, `Closes SDK-88`, `Resolves …`) in a PR's title or description move the item to the project's *merged* state when the PR merges; in a commit pushed to the default branch they do so on push. The activity record names the person who did the work ("Ana Ribeiro moved WEB-123 to Done via !482") whenever Plane can match them reliably; otherwise the change is made by the workspace's *Git Sync* bot and names the provider account.

**Why this priority**: Automation removes the manual status updates that make cycle burndowns wrong, but it depends on stories 1–3.

**Independent Test**: Can be tested by configuring mappings on a link and replaying PR open/ready/merge/close and push events, checking state transitions, actor attribution, idempotency and the Completed-group rule.

**Acceptance Scenarios**:

1. **Given** a link with *PR opened → In Review* and *PR merged → Done*, **When** a project member opens and later merges a PR referencing WEB-123, **Then** WEB-123 moves to In Review and then to Done, and each activity record shows the mapped member as actor, origin "Git Sync" and the PR link.
2. **Given** an item already in a Completed-group state, **When** an event would move it to a state in another group, **Then** the item is not moved.
3. **Given** a delivery that was already processed, **When** the provider re-delivers it or an admin replays it, **Then** no duplicate transition or activity record is produced.
4. **Given** an outside contributor (no matching Plane member) opens a PR on a public repository saying `Closes SDK-88`, **When** the PR is opened, **Then** SDK-88 shows the PR but is not moved; **When** a maintainer merges it, **Then** SDK-88 moves to the merged state, credited to the maintainer if mapped, otherwise to the Git Sync bot.
5. **Given** a commit whose author email is set to a Plane member's address by someone else, **When** it is pushed, **Then** the state change is not attributed to that member on the strength of the commit email alone (see FR-031).
6. **Given** a mapped Plane user who is not a member of the item's project with permission to edit the item, **When** automation runs, **Then** the change is made by the Git Sync bot (noting the provider account), not as that user.
7. **Given** *PR closed without merge* has no mapping, **When** a PR is closed without merge, **Then** the item's state is left unchanged.

---

### User Story 5 - Reviewers see work-item context on the PR (Priority: P2)

For every PR/MR that references at least one eligible work item, Plane posts one summary comment on the PR and edits it in place whenever references change, the PR's title/description changes, or a referenced item's state changes. For each eligible item it shows the identifier, title, state, priority, assignees and a link to the item in Plane. Workspace admins can switch the comment off for the workspace.

**Why this priority**: Reviewer context (Kestrel, Fernhill) is a top design-partner ask but is not required for the in-Plane value of stories 1–4.

**Independent Test**: Can be tested by opening a PR that references items, checking a single comment is created, editing the PR and the items, and checking the same comment is updated (never a second one), with content limited according to the disclosure rules.

**Acceptance Scenarios**:

1. **Given** a private repository linked to WEB, **When** a PR referencing WEB-123 and WEB-124 is opened, **Then** one comment appears listing both items with identifier, title, state, priority, assignees and link.
2. **Given** that comment exists, **When** WEB-124 is removed from the PR description and WEB-123 changes state, **Then** the same comment is edited to list only WEB-123 with its new state, within 5 seconds of batching.
3. **Given** a public repository whose link has not opted in to showing details publicly, **When** a PR references SDK-88, **Then** the comment shows only the identifier and link (no title, state, priority or assignees).
4. **Given** the summary comment is switched off for the workspace, **When** PRs change, **Then** no comment is created or edited, and existing comments are left as-is.
5. **Given** a public repository linked by two different workspaces, **When** a PR references items in both, **Then** each workspace's comment contains only its own items and is posted with that workspace's connection.

---

### User Story 6 - Create a branch or open a draft PR from a work item (Priority: P2)

From a work item, a member who can edit it clicks *Create branch*; Plane creates `<identifier>-<slugified-title>` (e.g. `web-123-fix-login-redirect`) from the default branch of a repository linked to the item's project. Later, *Open draft PR* opens a draft PR from that branch with the identifier in the title.

**Why this priority**: Saves time and guarantees correct references, but the integration is valuable without it.

**Independent Test**: Can be tested by invoking both actions on an item in a project with a linked repository and checking the branch/PR exist on the provider and appear in the Development panel.

**Acceptance Scenarios**:

1. **Given** a project member who can edit WEB-123 and a repository linked to WEB, **When** they click *Create branch*, **Then** the branch is created from the default branch and appears in the Development panel.
2. **Given** the branch name already exists, **When** they click *Create branch*, **Then** they are told it exists and offered to use it rather than overwriting it.
3. **Given** a guest or a user who cannot edit the item, **When** they try either action, **Then** it is refused.
4. **Given** the project has several linked repositories, **When** the user creates a branch, **Then** they choose the target repository from the project's links only.
5. **Given** the provider rejects the action (permissions, protected branch, revoked credential), **When** the action runs, **Then** the user sees a clear error and the failure is recorded in the sync log.

---

### User Story 7 - Personal connections (Priority: P3)

Any workspace member connects their own GitHub or GitLab account via OAuth from Profile → Connections. The connection lets Plane attribute that member's Git activity reliably, and lets the member link repositories that are reachable only through their own account (e.g. a contractor's private organization) to projects they administer.

**Why this priority**: Improves attribution and covers edge-case repositories, but most attribution works without it (Brightloom: 11 of 140 engineers ever connected).

**Independent Test**: Can be tested by completing the OAuth flow, verifying the provider account is recorded, that activity from that account is attributed to the member, and that disconnecting revokes use.

**Acceptance Scenarios**:

1. **Given** a member completes the provider's OAuth consent, **When** they return to Plane, **Then** a personal connection owned by them is created, recording their provider account, with the token stored encrypted and never displayed.
2. **Given** an OAuth callback that was not started by the same signed-in user in the same browser session, **When** it arrives, **Then** it is rejected and no connection is created.
3. **Given** the owner disconnects their personal connection or leaves the workspace, **When** this happens, **Then** the connection stops being used for any provider call, links created through it are flagged as needing a new connection, and the owner's token is deleted (and revoked at the provider where supported).
4. **Given** a provider account already connected by one Plane user in the workspace, **When** another Plane user tries to connect the same provider account in that workspace, **Then** it is refused.

---

### User Story 8 - Admins troubleshoot with the sync log (Priority: P3)

Workspace admins open Settings → Integrations → Git Sync → Log to see every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound provider call (method, URL, request headers, response status, response headers, duration, first 2 KB of the response body), retained 30 days, and can *Replay* a delivery. Project admins see entries for their project's links. Secrets are always redacted.

**Why this priority**: Essential for supportability of self-managed setups but not for end-user value.

**Independent Test**: Can be tested by generating successful and failing deliveries and provider calls and checking entries, redaction, role-based visibility, retention and replay.

**Acceptance Scenarios**:

1. **Given** an outbound call that carried an access token, **When** an admin views the log entry, **Then** authorization/token/cookie/signature header values and token-bearing URL parameters are shown as redacted, while all other headers are shown.
2. **Given** a project admin who is not a workspace admin, **When** they open the sync log, **Then** they see only entries for their project's links.
3. **Given** a stored delivery, **When** a workspace admin clicks *Replay*, **Then** it is re-processed and idempotency rules (FR-033) prevent duplicate transitions.
4. **Given** an entry older than 30 days, **When** retention runs, **Then** it is removed.

---

### User Story 9 - Legacy GitHub integration is migrated (Priority: P3)

Workspaces that use the legacy GitHub integration (214 workspaces) get their repositories, project syncs and integration credentials converted into Git Sync connections and links when an admin first opens the Git Sync settings page, with no data loss. The old settings page becomes read-only with a banner until the legacy data is removed in release 1.17.

**Why this priority**: Required before legacy removal, but affects a small, known set of workspaces.

**Independent Test**: Can be tested by seeding legacy integration data, opening the Git Sync settings page, and verifying equivalent connections and links exist, the migration is repeat-safe, and the legacy page is read-only.

**Acceptance Scenarios**:

1. **Given** a workspace with legacy repository syncs, **When** a workspace admin first opens Git Sync settings, **Then** each legacy repository becomes a repository link on the same project through a migrated connection.
2. **Given** migration already ran, **When** the page is opened again, **Then** nothing is duplicated.
3. **Given** legacy credentials that cannot be used by Git Sync, **When** migration runs, **Then** the migrated connection is marked "Needs re-authorization" and the admin is told what to do.

---

### Edge Cases

- **Destination safety**: A base URL (or a redirect from it) that resolves to loopback, link-local/cloud-metadata, Plane's own internal services, or—unless the instance administrator allowed it—private network ranges is refused before any request is sent; this applies to *Test connection*, every provider call and redirects (each hop re-checked; redirects to a different host are not followed). DNS answers that change between check and connection must not bypass the check.
- **Forged events for another tenant**: An attacker who owns a connection (and therefore knows its webhook secret) sends payloads claiming to be about a repository linked in another workspace. Such deliveries must only ever affect links in the receiving connection's own workspace whose repository is on the connection's host.
- **Cross-connection delivery-id collisions**: A delivery id already seen on one connection must not cause a different connection's delivery to be dropped.
- **Shared public repository across workspaces**: The same public repository linked by several workspaces; identifiers like `WEB-1` exist in several of them. Resolution, automation and summary comments stay strictly per workspace.
- **Mass references**: A PR (possibly from an outsider) mentions hundreds of identifiers. Only the first 50 distinct identifiers per PR/commit are processed; the rest are ignored and noted in the sync log.
- **Identifiers inside words or URLs**: `XWEB-123`, `web-123abc` or a URL path segment are not matched; identifiers must be delimited by non-alphanumeric characters or string boundaries.
- **Archived, deleted, intake/triage-pending or draft items**: not linked or automated; deleted projects are skipped.
- **Repository renamed or moved**: events still match the stored repository by provider host and the provider's immutable repository id; the displayed path is updated.
- **Credential revoked or expired** at the provider: connection status becomes "Needs re-authorization", affected actions show a clear error, the connection list shows who connected it.
- **Personal-connection owner removed** from the workspace or demoted: their connection is disabled immediately (see User Story 7).
- **Provider rate limiting or outage**: calls retry with back-off honoring the provider's retry hint; deliveries are not lost; the sync log records each attempt.
- **Oversized payloads**: deliveries above the size limit are rejected and logged without storing the body.
- **Summary comment deleted** on the provider by a user: Plane recreates it at most once per PR change and does not loop.
- **Same PR referenced from two repositories' links**: entries are deduplicated by repository and PR number.
- **State mapping points to a deleted state**: the mapping is ignored and flagged on the link settings.
- **Feature flag off** for a workspace: Git Sync UI is hidden and incoming deliveries for its connections are acknowledged and logged but not processed.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections

- **FR-001**: The system MUST support four connection types: GitHub.com via Plane's GitHub App installation; GitHub Enterprise Server via a customer-registered GitHub App (app ID, private key, webhook secret); GitLab.com and self-managed GitLab via a group or personal access token.
- **FR-002**: Only workspace admins MUST be able to create, edit, test, rotate secrets of, and delete *workspace* connections; only the owner MUST be able to do so for a *personal* connection.
- **FR-003**: For GitHub Enterprise Server and self-managed GitLab, the admin MUST be able to enter a base URL (HTTP or HTTPS, any host and port) and optionally upload a CA bundle that is trusted for that connection only.
- **FR-004**: Credentials (tokens, app private keys, refresh tokens, webhook secrets, OAuth secrets) MUST be stored encrypted, MUST be write-only (never returned by any API, page, export, log, sync-log entry or error message after saving), and MUST be replaceable/rotatable. The webhook secret MUST be displayed exactly once, when generated or rotated.
- **FR-005**: *Test connection* MUST call the provider's version endpoint and the group/installation endpoint and display for each call the HTTP status, elapsed time and the first 2 KB of the response body, with any credential values echoed in the response redacted.
- **FR-006**: Every outbound request to a provider (including *Test connection*, webhook registration, repository browsing, write-back and actions) MUST be sent only to permitted destinations:
  - never to loopback, link-local (including cloud metadata addresses), unspecified/multicast/reserved addresses, or Plane's own internal service addresses;
  - to private-network addresses only when the instance administrator has allowed the corresponding hosts or networks in the instance admin (god-mode) settings — an in-product setting, not a host environment or deployment change;
  - the check MUST apply to the address actually connected to (not only to an earlier lookup), and redirects MUST be followed only to the same host and re-checked on every hop.
  On Plane Cloud, private-network destinations are never permitted.
- **FR-007**: Each GHES and GitLab connection MUST have its own webhook address and generated webhook secret; github.com events MUST arrive at one shared GitHub App address. Where the credential permits, Plane MUST register the webhook on the provider automatically on save.
- **FR-008**: Connections MUST be listed at Settings → Integrations → Git Sync and in the *Link repository* picker with provider, account/org login, base URL, "connected by", and status (Active, Needs re-authorization, Disabled, Error). Any workspace member MAY view this list; it MUST NOT include credentials.
- **FR-009**: Any workspace member MUST be able to add personal GitHub or GitLab connections via OAuth from Profile → Connections. The OAuth flow MUST be bound to the initiating signed-in user and workspace (anti-forgery state), and the callback MUST store the token encrypted and the provider account id.
- **FR-010**: A provider account MUST be connected by at most one Plane user per workspace.
- **FR-011**: When a personal connection's owner disconnects, leaves the workspace or is deactivated, the connection MUST be disabled immediately, its token deleted (revoked at the provider where supported), and links that depended on it flagged "needs a new connection".

#### Repository links

- **FR-012**: Project admins MUST be able to link repositories to their project by choosing a connection and a repository from that connection's repository browser (search supported). Workspace connections MAY be used by any project admin in the workspace; a personal connection MAY be used — for browsing repositories and for creating links — only by its owner, acting as a project admin of the target project. Workspace admins MAY restrict a workspace connection to selected repositories (default: all repositories the credential can see).
- **FR-013**: When a link is created, the system MUST verify with the provider that the chosen connection can access the chosen repository; submitted repository identifiers MUST NOT be trusted on their own.
- **FR-014**: A repository MUST be storable once per provider host and immutable provider repository id, and MAY be linked to any number of projects; events for a repository MUST apply to every eligible link (FR-017).
- **FR-015**: Unlinking MUST stop applying new events to that project, while existing Development-panel entries remain as history.
- **FR-016**: Only project admins of the project (including workspace admins who are members of the project) MUST be able to create, edit, or remove links and their automation settings.

#### Event ingestion

- **FR-017**: Every inbound delivery MUST be authenticated before it is stored or processed: github.com deliveries by the Plane GitHub App signature; GHES deliveries by the connection's signature; GitLab deliveries by the connection's secret token. Comparisons MUST be constant-time; unknown connections and failed verification MUST receive the same rejection response. A delivery MUST only be applied to links that (a) belong to the same workspace as the connection or GitHub App installation that authenticated it and (b) are for a repository on that connection's host (and, for GitHub App installations, a repository the installation covers).
- **FR-018**: The ingestion endpoint MUST acknowledge an authenticated delivery within 1 second and process it asynchronously; deliveries above a size limit MUST be rejected.
- **FR-019**: Deliveries MUST be de-duplicated by the provider's delivery id, scoped to the receiving connection (or installation).
- **FR-020**: Workspace admins MUST be able to *Replay* any stored delivery from the sync log; replays MUST obey FR-017 and FR-033.

#### References & Development panel

- **FR-021**: The system MUST recognize work-item identifiers of the form `<PROJECT_IDENTIFIER>-<sequence>` (case-insensitive, delimited by non-alphanumeric characters or string boundaries) in branch names, PR/MR titles and descriptions, and commit messages, processing at most 50 distinct identifiers per object.
- **FR-022**: Identifiers MUST be resolved across all projects of the link's workspace (not only projects linked to the repository), and never across workspaces. Archived, deleted and pending-intake items MUST NOT be resolved.
- **FR-023**: Each work item MUST have a Development panel listing linked branches, PRs/MRs (title, author, state, draft badge, CI status) and its 20 most recent commits, each linking to the provider. References MUST be updated when the PR title/description or branch changes (references removed from text are removed from the panel for open PRs).
- **FR-024**: The Development panel MUST have the same visibility as the work item, including the restricted-guest rule, in the UI, the app API and the public API.
- **FR-025**: Draft PRs MUST be shown with a "Draft" badge; project admins MAY hide draft PRs from the panel per project (default: shown).
- **FR-026**: Commit author names/emails from Git metadata MAY be displayed in the panel but MUST be labeled as reported by Git (not as a verified Plane identity).

#### State automation

- **FR-027**: Per link, project admins MUST be able to map *branch created*, *PR opened*, *PR ready for review*, *PR merged* and *PR closed without merge* to any of the project's states; each mapping is optional. Workspace admins MAY set default mappings applied to new links.
- **FR-028**: Closing keywords (`close`, `closes`, `closed`, `fix`, `fixes`, `fixed`, `resolve`, `resolves`, `resolved`, case-insensitive, followed by an identifier) in a PR title/description MUST move the item to its project's *PR merged* state when the PR merges; in a commit message pushed to the repository's default branch they MUST do so on push. If no *PR merged* state is mapped, closing keywords do nothing.
- **FR-029**: Automation MUST only change items in projects that have an active link to the repository (mappings live on links). Items in other projects of the workspace are referenced (FR-022) but not moved.
- **FR-030**: Transitions triggered by PR open, ready-for-review and close-without-merge MUST only apply when the PR author is mapped (FR-031) to a member of the item's project; transitions on merge and on default-branch push apply regardless of the PR author, since they are performed by someone with write access to the repository.
- **FR-031**: Each change MUST be attributed to a Plane user determined from the authenticated provider account that performed the action (PR author, merger, pusher, branch creator), in this order: (1) the owner of a personal connection for that provider account; (2) a workspace member whose Plane email equals an email the provider reports as verified and public for that account; (3) otherwise the workspace's Git Sync bot. Unverified Git commit author/committer emails MUST NOT be used for attribution.
- **FR-032**: A matched user MUST be used as the actor only if they can edit the item in its project; otherwise the Git Sync bot is the actor. Activity records MUST carry origin "Git Sync", the PR/commit link, and the provider account login.
- **FR-033**: Automation MUST never move an item out of a Completed-group state into another group, MUST NOT re-apply a transition already applied for the same delivery, PR event and item, and MUST be idempotent on re-deliveries and replays.
- **FR-034**: The Git Sync bot MUST be created per workspace on its first connection, MUST NOT be able to sign in or hold API tokens, MUST NOT count as a seat or appear in assignee/mention pickers, and MUST be added to projects with a linked repository with the least role that can change work-item state (project Member), and removed when the project's last link is removed.

#### PR summary comment

- **FR-035**: For every PR/MR that references at least one eligible item, the system MUST maintain exactly one summary comment per workspace on that PR, created and edited through the connection of the link it comes from, updated on PR title/description edits and on state, title, priority or assignee changes of listed items, batched within 5 seconds per PR, and skipped when the rendered content is unchanged.
- **FR-036**: The comment MUST list only items in projects that have the repository linked (eligible items). For each: identifier, title, state, priority, assignees and link. For repositories the provider reports as public (or GitLab "internal"), only identifier and link MUST be shown unless the project admin has explicitly opted in on that link to show details publicly (with a warning that details become publicly visible). The comment MUST be collapsed when it lists more than 10 items.
- **FR-037**: Workspace admins MUST be able to switch the summary comment off for the workspace (default on).

#### Actions from Plane

- **FR-038**: Users who can edit a work item MUST be able to *Create branch* named `<identifier>-<slugified-title>` (lowercase, ASCII, provider-safe, max 100 characters) from the default branch of a repository linked to the item's project, and *Open draft PR* from that branch with the identifier in the title. The target repository MUST be one of the project's active links.
- **FR-039**: Both actions MUST use the connection the link was created through. When that is a personal connection, the UI MUST show that the action will be performed as that connection's provider account.
- **FR-040**: Existing branches MUST never be overwritten; actions MUST be rate-limited per user and per connection.

#### Sync log & observability

- **FR-041**: The sync log MUST record every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound provider call (method, URL, request headers, response status, response headers, duration, first 2 KB of response body), retained 30 days.
- **FR-042**: Before storage, the sync log MUST redact credential-bearing values: authorization, token, cookie and signature headers (in both directions), token-bearing URL query parameters, and any stored credential value appearing in bodies.
- **FR-043**: Workspace admins MUST see all sync-log entries; project admins MUST see only entries for their project's links; others MUST see none.
- **FR-044**: Errors MUST be logged with the connection id; error-tracking breadcrumbs MUST exclude payloads and credentials.

#### Public API, rollout & migration

- **FR-045**: The public API MUST expose a read-only `development` view of work items (same visibility as FR-024) and list/create repository links, authorized as the API key's user under the same rules as FR-012, FR-013 and FR-016.
- **FR-046**: Git Sync MUST be gated by a workspace-level feature flag for the Cloud beta and on by default for self-managed release 1.16.
- **FR-047**: Instance administrators MUST be able to configure, in the instance admin settings, the github.com GitHub App and OAuth client, the GitLab OAuth application for personal connections, and the allowed private Git hosts/networks (FR-006). No instance setting is required to add a publicly reachable self-managed connection.
- **FR-048**: Legacy GitHub integration data MUST be migrated idempotently into connections and links on first load of the Git Sync settings page, with no data loss, migrated credentials encrypted, and unusable credentials flagged "Needs re-authorization"; the legacy page MUST be read-only with a banner until release 1.17.
- **FR-049**: Provider calls MUST be limited to 50 per second per connection, with retry and back-off on rate-limit and server errors honoring the provider's retry hint.
- **FR-050**: Repository lists MUST be retrieved by following provider pagination up to 5,000 items.
- **FR-051**: Git commit records for repositories with no remaining links that are not referenced by any work item MUST be purged after 90 days; referenced records are kept as history.

### Key Entities *(include if feature involves data)*

- **Git Connection**: A workspace's or member's authorized access to a provider. Attributes: workspace, provider (GitHub, GitHub Enterprise Server, GitLab), kind (workspace / personal), owner (personal only), base URL, CA bundle, account login, provider account id, installation id (GitHub App), encrypted credentials, encrypted webhook secret, status, last synced time, "connected by".
- **Git Repository**: A repository on a provider host, stored once per (provider host, provider repository id) across the instance. Attributes: full path, default branch, visibility as reported by the provider, web URL.
- **Repository Link**: Connects a repository to a project in a workspace through a specific connection. Attributes: automation mappings, show-details-on-public-repo opt-in, hide-draft-PRs preference, status, created by.
- **Branch / Pull Request / Commit**: Git objects of a repository. Attributes: provider ids, names/titles, author provider login, Git-reported author name/email (commits), state, draft flag, CI status, URLs.
- **Work Item Reference**: Links a work item to exactly one branch, PR or commit, with the source (branch name, title, description, commit message), whether it is a closing reference, and the link/workspace through which it was resolved.
- **PR Summary Comment**: The one comment per (PR, workspace) on the provider. Attributes: PR, connection, provider comment id, hash of last rendered content.
- **Event Delivery**: An authenticated inbound delivery. Attributes: receiving connection (or GitHub App installation), provider delivery id, event type, payload, status, error.
- **Sync Log Entry**: A redacted record of an inbound delivery or outbound provider call, scoped to workspace and (where applicable) link, retained 30 days.
- **Git Sync Bot**: Per-workspace non-login system user used as the actor when no eligible Plane user can be matched.
- **Workspace Git Sync Settings**: summary comment on/off, default state mappings for new links.
- **Instance Git Sync Settings**: github.com App and OAuth client, GitLab OAuth application, allowed private Git hosts/networks.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin connects GitHub or GitLab (cloud or self-managed) in under 10 minutes, with no change to the Plane host's environment, files or deployment (for private-network hosts on self-managed Plane, at most one in-product instance-admin setting).
- **SC-002**: Branches, PRs/MRs and commits that mention a work item appear on it within 5 seconds at the median and within 30 seconds at the 95th percentile of the provider event.
- **SC-003**: 100% of re-delivered or replayed events produce no duplicate Development-panel entries, state transitions or activity records.
- **SC-004**: At least 85% of automated state changes in design-partner workspaces are attributed to a named person rather than the Git Sync bot, without requiring engineers to connect personal accounts.
- **SC-005**: Zero credentials (tokens, private keys, webhook secrets) are retrievable through any UI, API response, export or sync-log entry after being saved, verified by security testing.
- **SC-006**: Zero cases in security testing where a delivery authenticated for one workspace changes data in another workspace, or where a provider request reaches a non-permitted destination.
- **SC-007**: Reviewers on design-partner repositories see referenced work-item context on 100% of PRs that reference eligible items, with exactly one Plane comment per PR per workspace.
- **SC-008**: Members can create a branch or a draft PR from a work item in one click (plus repository choice when several are linked), succeeding on the first attempt in at least 95% of attempts where the connection is healthy.
- **SC-009**: 100% of the 214 workspaces using the legacy integration are migrated without loss of repository/project associations.
- **SC-010**: Support tickets about Git integration drop by 50% within two quarters after GA, and "GitLab isn't supported" tickets drop to zero.

## Assumptions

- **Base URL reachability vs. server-side request safety (PRD FR-2)**: The PRD asks Plane to connect to any base URL exactly as entered. Doing so unconditionally would let any workspace admin (on Cloud, any customer) make Plane — with *Test connection* returning 2 KB of the response — read internal services and cloud metadata. Decision: public destinations work with no configuration; loopback, link-local/metadata and Plane-internal addresses are always blocked; private networks are allowed per instance through an in-product instance-admin setting (FR-006, FR-047). This keeps Goal 1 ("no change to the Plane host's configuration") because it is a UI setting, not an environment-variable or infrastructure change. Redirects are followed only within the same host and re-checked.
- **Sync log request headers (PRD §12)**: Showing request headers verbatim would expose the access tokens Goal 6 requires to be write-only. Decision: headers are shown with credential-bearing values redacted (FR-042).
- **Personal connections (PRD FR-5)**: The PRD makes personal connections usable by any project lead. Because any member can become a project admin by creating a project, that would let any member browse and act on another member's private repositories with that member's identity. Decision: only the owner may browse or link through their personal connection (FR-012); other members' actions on such a link are performed as the owner's account, which the owner consented to by linking, and this is shown in the UI.
- **Event-to-workspace scoping (PRD §7.2)**: Repositories are stored once per instance, so the receiving connection's workspace and host bound which links a delivery can affect (FR-017); delivery ids are de-duplicated per connection (FR-019).
- **Identity mapping (PRD §7.4)**: Git commit author emails are self-declared and can be set to anyone's address. Decision: attribution uses the authenticated provider account (PR author, merger, pusher) and only emails the provider reports as verified for that account (FR-031); the matched user must be able to edit the item (FR-032). Plane account emails are assumed verified.
- **Cross-project references (PRD FR-11)**: References resolve workspace-wide for the Development panel, but automation and summary-comment details are limited to projects that linked the repository (FR-029, FR-036), since mappings are configured per link and because public PRs could otherwise expose or alter any project's items. Brightloom's monorepo is expected to be linked to all four projects it serves.
- **Outside contributors (Fernhill)**: Unmapped PR authors' PRs appear on items and close them on merge (the merger has write access), but their open/ready/close events do not move items (FR-030), preventing state spam from anyone who can open a PR.
- **Public repositories**: Summary comments on public repositories show only identifiers and links unless a project admin opts in per link (FR-036); Fernhill is expected to opt in for its public SDK project.
- **Git Sync bot role (PRD §7.4)**: The PRD adds the bot as project Admin; project Member is sufficient to change state, so the bot gets Member (FR-034).
- **Summary comment per workspace**: The PRD says "one comment per PR"; when several workspaces link the same repository, each workspace gets its own comment so no workspace's data appears in another's comment (FR-035).
- **Open question 1** (PR closed without merge): leave the item unchanged unless a mapping is configured.
- **Open question 2** (draft PRs): shown by default with a "Draft" badge; project admins can hide them per project (FR-025).
- **Open question 3** (branch-name template customization): deferred to v1.1; v1 uses `<identifier>-<slugified-title>`.
- **Open question 4** (commit retention for unlinked repositories): 90 days for unreferenced commits; commits referenced by work items are kept (FR-051).
- **Open question 5** (collapsible comment): collapsed when more than 10 items (FR-036).
- **Reference cap**: 50 distinct identifiers per object is an assumed abuse limit; real PRs rarely reference more than a handful.
- **Replay permission**: Replay is limited to workspace admins (PRD says "Admins").
- **Out of scope (v1)**: Bitbucket, Azure DevOps, Gitea; two-way issue sync; code browsing/diffs/review in Plane; deployment tracking.
- **Dependencies**: existing work-item activity pipeline (origin "Git Sync"), existing encryption helper for secrets, existing project/workspace role model and restricted-guest rule, the existing outbound-request safety utilities, the workspace feature-flag service (Cloud), and the instance admin (god-mode) app.
- **Network**: self-managed providers used from Plane Cloud must be reachable from Plane Cloud's published egress IPs.
