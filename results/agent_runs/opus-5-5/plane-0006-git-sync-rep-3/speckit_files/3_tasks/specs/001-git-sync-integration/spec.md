# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync-integration`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Git Sync — GitHub & GitLab Development Integration' (doc rev 7, 2026-12-07): workspace and personal connections to GitHub (github.com, GitHub Enterprise Server) and GitLab (gitlab.com, self-managed); repository links per project; automatic linking of branches, PRs/MRs and commits that mention work-item identifiers into a Development panel; per-project state automation and closing keywords; a PR summary comment kept up to date by Plane; Create branch / Open draft PR actions; a sync log; migration of the legacy GitHub integration."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Workspace admin connects a Git provider (Priority: P1)

A workspace admin opens the workspace's Git Sync settings and adds a connection to GitHub (github.com through Plane's GitHub App, or a GitHub Enterprise Server instance through a GitHub App the customer registered there) or GitLab (gitlab.com or a self-managed instance, with a group or personal access token). For self-managed instances the admin enters the instance's base URL and may upload a CA bundle for internal certificates. Before saving, the admin runs *Test connection* and sees, per check, whether it succeeded, the HTTP status, how long it took and a short excerpt of the response, so they can tell a wrong token from a proxy or SSO page. After saving, Plane shows the connection's webhook address and webhook secret (the secret only once) and registers the webhook automatically when the credentials allow it. Saved credentials can be replaced but never viewed again.

**Why this priority**: Nothing else in Git Sync works without a connection. It is also the step where the enterprise design partner (Halvorsen) failed with the legacy integration.

**Independent Test**: In a workspace with no connections, an admin connects a self-managed GitLab instance on a network the Plane instance is allowed to reach. The connection test succeeds, the connection shows as *Connected*, and a test webhook delivery from the instance is accepted. The token, private key and webhook secret do not appear in any later screen or API response.

**Acceptance Scenarios**:

1. **Given** a workspace admin on Settings → Integrations → Git Sync, **When** they add a GitLab self-managed connection with base URL `https://git.halvorsen.local`, a group access token and an internal CA bundle, and run *Test connection*, **Then** Plane shows for each check (instance version, group access) the result, HTTP status, elapsed time and up to 2 KB of the response body, with credentials removed.
2. **Given** the test succeeded, **When** the admin saves, **Then** the connection is listed with provider, account/group login, base URL, "connected by" and status *Connected*. Plane shows the connection's webhook address and secret once, and if the token can do so, Plane registers the group webhook and says that it did.
3. **Given** a saved connection, **When** any user, including the admin who created it, views it in the UI or through any API, **Then** the access token, GitHub App private key, refresh token and webhook secret are not returned. Each is shown only as "set", with an option to replace it.
4. **Given** a workspace admin on Plane Cloud, **When** they enter a base URL whose host resolves to a loopback, link-local, cloud-metadata or other private/internal address, **Then** the connection test and save are refused with a clear message that the address is not reachable from Plane Cloud and must be publicly reachable from Plane Cloud's published egress IPs.
5. **Given** a self-managed Plane instance whose instance admin has allowed the private network `10.20.0.0/16` in the instance admin (god-mode) UI, **When** a workspace admin enters a base URL on `10.20.4.7`, **Then** the connection can be tested and saved with no change to the host's environment or configuration files.
6. **Given** a self-managed GitLab behind an SSO proxy that redirects `/api` paths, **When** Plane calls the instance and gets a redirect to another path on the same scheme, host and port, **Then** Plane follows it. **When** the redirect points to a different host, scheme or port, **Then** Plane does not follow it, does not send credentials to the new location, and the test shows the redirect target as the reason for failure.
7. **Given** a workspace member who is not a workspace admin, **When** they try to create, edit, test or delete a workspace connection, **Then** the action is refused.

---

### User Story 2 - Project lead links repositories and configures automation (Priority: P1)

A project admin opens their project's Git Sync settings, picks one of the workspace's connections, browses or searches that connection's repositories, and links one or more of them to the project. For each link they can map Git events (*branch created*, *PR opened*, *PR ready for review*, *PR merged*, *PR closed without merge*) to any of the project's states. Each mapping is optional. A repository can be linked to several projects, as in a monorepo.

**Why this priority**: Links decide which repositories' activity reaches which projects. Without them no reference, automation or comment happens.

**Independent Test**: With one workspace connection in place, a project admin links a repository to two projects and sets *PR opened → In Review* in one of them. Both links appear, and the mapping is saved and shown when the settings are reopened.

**Acceptance Scenarios**:

1. **Given** a project admin and a workspace connection, **When** they open *Link repository*, choose the connection and search "sdk", **Then** they see the matching repositories that the connection can access and can link one.
2. **Given** a repository already linked to project WEB, **When** the admin of project API links the same repository, **Then** both links exist, and later events for that repository apply to both projects.
3. **Given** a linked repository, **When** the project admin sets *PR opened → In Review* and *PR merged → Done* and leaves the other events unmapped, **Then** only those two events change states in that project.
4. **Given** a linked repository with existing Development-panel entries, **When** the project admin unlinks it, **Then** new events from the repository no longer affect that project, and the existing entries stay visible as history.
5. **Given** a project member who is not a project admin, **When** they try to link, edit or unlink a repository or view the repository browser, **Then** the action is refused.
6. **Given** a workspace with default state mappings set by a workspace admin, **When** a project admin creates a new link, **Then** the defaults whose target states exist in that project are pre-filled. The others are left unmapped.

---

### User Story 3 - Git activity appears on the work item (Priority: P1)

An engineer mentions a work-item identifier (for example `WEB-123`, matched case-insensitively) in a branch name, a PR/MR title or description, or a commit message, in a repository linked to that item's project. Within seconds the branch, PR/MR or commit appears in the work item's Development panel, with title, author, state and CI status, and links out to the provider.

**Why this priority**: This is the core value: it removes the copy-pasting of links. Automation and the summary comment depend on these references.

**Independent Test**: Push a branch named `web-123-fix-login` and open a PR titled "Fix login redirect (WEB-123)" in a repository linked to project WEB. Both appear in WEB-123's Development panel within 30 seconds, with the PR's state and CI status.

**Acceptance Scenarios**:

1. **Given** a repository linked to project WEB, **When** a PR titled "Fix login redirect (web-123)" is opened, **Then** WEB-123's Development panel shows the PR with title, author, state (open/draft/merged/closed), CI status and a link to the provider.
2. **Given** a monorepo linked to projects WEB, API, MOB and INFRA, **When** one MR's description mentions `API-7` and `MOB-12`, **Then** the MR appears on both items.
3. **Given** a repository linked only to project WEB, **When** a PR mentions `FIN-9` (a project in the same workspace that has not linked the repository), **Then** no reference is created on FIN-9, nothing about FIN-9 is shown or changed, and the PR summary comment does not mention FIN-9.
4. **Given** a work item with 35 referenced commits, **When** a user opens its Development panel, **Then** the 20 most recent commits are listed, along with all referenced branches and PRs/MRs.
5. **Given** a guest whose project does not let guests see all work items, **When** they open an item they are allowed to see, **Then** they see its Development panel. For items they may not see, neither the panel nor its data can be reached.
6. **Given** the provider re-sends the same event, **When** Plane receives it again, **Then** no duplicate entries are created.
7. **Given** a draft PR referencing WEB-123, **When** a user opens WEB-123, **Then** the PR is listed with a "Draft" label.

---

### User Story 4 - Work items move automatically, credited to the right person (Priority: P2)

When a PR that references an item is opened, marked ready, merged or closed, or a branch is created, the item moves to the state the project mapped for that event. Closing keywords (`closes`, `fixes`, `resolves` and their variants, followed by an identifier) in a PR title or description move the item to the project's *merged* state when the PR merges. In a commit pushed to the default branch, they do so on push. The change is recorded as made by the Plane user verified to be the person who did the work, or by the workspace's *Git Sync* bot when no verified match exists.

**Why this priority**: It keeps boards and cycle burndown accurate without manual updates. It depends on Stories 2 and 3.

**Independent Test**: With *PR opened → In Review* and *PR merged → Done* mapped, an engineer who has connected their personal GitHub account opens and then merges a PR titled "Fix login redirect (WEB-123)". WEB-123 moves to In Review, then Done, and the activity reads "<engineer> moved WEB-123 to Done via #482".

**Acceptance Scenarios**:

1. **Given** *PR opened → In Review* is mapped and WEB-123 is in *Todo*, **When** a referencing PR is opened, **Then** WEB-123 moves to *In Review* and the activity shows the actor, the event and a link to the PR.
2. **Given** a PR whose description says `Closes SDK-88`, opened by an outside contributor from a fork, **When** a maintainer merges it, **Then** SDK-88 moves to the project's *merged* state. The actor is the merger's verified Plane identity, or the *Git Sync* bot if there is none.
3. **Given** a commit "Fixes WEB-9" pushed directly to the default branch, **When** the push event arrives, **Then** WEB-9 moves to the *merged* state, attributed to the verified identity of the account that pushed.
4. **Given** WEB-123 is in a *Completed*-group state, **When** a referencing PR is opened or reopened, **Then** WEB-123's state does not change.
5. **Given** the same merge event delivered twice, **When** both deliveries are processed, **Then** the item changes state once and one activity entry is recorded.
6. **Given** a commit whose author email is set to a workspace admin's Plane email but whose pushing account is not verified as that admin, **When** automation runs, **Then** the change is attributed to the *Git Sync* bot (showing the Git author name as text), not to the admin.
7. **Given** *PR closed without merge* is not mapped, **When** a referencing PR is closed without merging, **Then** the item's state does not change.
8. **Given** a mapped state that has been deleted from the project, **When** the event arrives, **Then** no state change happens and the sync log records why.

---

### User Story 5 - Reviewers see work-item context on the PR (Priority: P2)

For every PR/MR that references at least one work item, Plane posts one comment on the PR and edits it in place as things change. For each referenced item the comment shows the identifier, title, state, priority, assignee(s) and a link to the item. It is updated when the PR title or description changes and when a referenced item's state changes.

**Why this priority**: Reviewers asked for this context in the code host (Kestrel, Fernhill). It is visible outside Plane, so it must respect what may be shown there.

**Independent Test**: Open a PR in a private repository that mentions WEB-123 and API-7. One comment appears listing both items. Moving API-7 to *Done* in Plane updates the same comment in place within about 5 seconds; no second comment is posted.

**Acceptance Scenarios**:

1. **Given** a PR referencing two items in a private repository, **When** the PR is opened, **Then** exactly one Plane comment is posted, showing identifier, title, state, priority, assignee(s) and link for both items.
2. **Given** the PR description is edited to drop one reference and add another, **When** the edit event arrives, **Then** the same comment is edited to match the current references.
3. **Given** a repository the provider reports as public, **When** a summary comment is posted, **Then** by default it shows only each item's identifier, state and link. Title, priority and assignees appear only if a project admin has turned on "full details in public repositories" for that link.
4. **Given** the workspace admin has turned the summary comment off, **When** references change, **Then** no comment is created or edited.
5. **Given** a PR referencing more than 10 items, **When** the comment is rendered, **Then** the item list is collapsed behind a summary line that can be expanded.
6. **Given** several changes to one PR within 5 seconds, **When** write-back runs, **Then** the comment is edited at most once for that batch, and not at all if the rendered content did not change.

---

### User Story 6 - Create a branch or a draft PR from a work item (Priority: P3)

From a work item, a member who can edit it clicks *Create branch*. Plane creates `<identifier>-<slugified-title>` (for example `web-123-fix-login-redirect`) from the default branch of a repository linked to the item's project. *Open draft PR* opens a draft PR from that branch with the identifier in the title.

**Why this priority**: It is convenient but not essential. Engineers can create branches themselves and still get Stories 3–5.

**Independent Test**: On WEB-123 "Fix login redirect" in a project with one linked repository, click *Create branch*, then *Open draft PR*. The branch `web-123-fix-login-redirect` and a draft PR whose title contains "WEB-123" exist on the provider, and both appear in the Development panel.

**Acceptance Scenarios**:

1. **Given** a project with one linked repository, **When** a member who can edit WEB-123 clicks *Create branch*, **Then** the branch is created from the repository's default branch and appears in the Development panel.
2. **Given** a project with several linked repositories, **When** the member clicks *Create branch*, **Then** they choose the target repository first.
3. **Given** the branch name already exists on the provider, **When** *Create branch* is used, **Then** Plane does not overwrite it. It reports that the branch exists and links it to the item.
4. **Given** a guest or a member without edit permission on the item, **When** they try either action, **Then** the action is refused.
5. **Given** the provider rejects the request (insufficient permission, protected branch, rate limit), **When** the action fails, **Then** the user sees a clear error and the sync log records the failed call.

---

### User Story 7 - Personal connections (Priority: P3)

Any workspace member can connect their own GitHub or GitLab account from Profile → Connections. Their Git activity is then credited to them, even when it can't be matched any other way. A member who is a project admin can also link repositories that only their own account can reach, such as a contractor's private org.

**Why this priority**: Most attribution works without it (Story 4), so it is an optional improvement. It must not let one member act through another member's account.

**Independent Test**: A member connects their GitHub account through OAuth. A PR they merge in a linked repository moves the item with them as the actor. Another project admin in the workspace cannot browse or link repositories through that member's connection.

**Acceptance Scenarios**:

1. **Given** a workspace member, **When** they complete the OAuth flow from Profile → Connections, **Then** a personal connection owned by them is created, showing their provider login. The token is stored write-only.
2. **Given** an OAuth callback that the current user did not start (missing, reused or mismatched state), **When** it arrives, **Then** it is rejected and no connection is created or changed.
3. **Given** member A's personal connection, **When** project admin B (not A) opens the *Link repository* picker, **Then** A's connection is not offered for browsing or linking, and the repository browser refuses B's request for it.
4. **Given** member A is admin of project P, **When** A links a repository through their own personal connection, **Then** the link is created, and A is shown on the link as the account whose access it uses.
5. **Given** member A leaves the workspace or deletes their personal connection, **When** later events or actions use links made through it, **Then** those links show *Needs re-authorization*, no further calls are made with A's credentials, and project admins are told.
6. **Given** any workspace member, **When** they view the workspace's connection list, **Then** personal connections show only provider, login, owner and status. No credentials and no repository lists are shown.

---

### User Story 8 - Sync log and replay (Priority: P3)

Workspace admins see a log of inbound deliveries and outbound provider calls for the last 30 days, laid out like the existing webhook delivery log. Project admins see only the entries for their project's links. Admins can replay a stored delivery.

**Why this priority**: It is needed to support and debug the integration, but not for day-to-day use.

**Independent Test**: Send a delivery with a bad signature and one valid delivery. Only the valid one is logged as received. The log shows its event type, delivery id, repository and result, and replaying it changes nothing because it was already processed.

**Acceptance Scenarios**:

1. **Given** inbound deliveries and outbound calls in the last 30 days, **When** a workspace admin opens the log, **Then** each inbound delivery shows event type, delivery id, repository, result, error and payload. Each outbound call shows method, URL, request headers, response status, response headers, duration and up to 2 KB of the response body.
2. **Given** any logged outbound call, **When** it is displayed or exported, **Then** credential-bearing values (authorization headers, provider token headers, cookies, set-cookie headers, signature headers, tokens or secrets in URLs or bodies) are replaced with a redaction marker. Other headers are shown as sent and received.
3. **Given** a project admin who is not a workspace admin, **When** they open the log, **Then** they see only entries for repositories linked to projects they administer, and never entries from another workspace.
4. **Given** a stored delivery, **When** a workspace admin clicks *Replay*, **Then** it is processed again against the current links and mappings, and the usual idempotency rules apply.
5. **Given** entries older than 30 days, **When** the retention job runs, **Then** they are deleted.

---

### User Story 9 - Legacy GitHub integration is migrated (Priority: P3)

Workspaces still using the legacy GitHub integration (214 workspaces) are moved to Git Sync without losing data. Their existing repository syncs become a Git Sync connection and repository links, and the old page shows a read-only banner until the legacy data is removed in release 1.17.

**Why this priority**: It has to happen before the legacy integration is retired, but it affects a small group and can follow the core features.

**Independent Test**: In a workspace with one legacy GitHub integration syncing two repositories to two projects, open the Git Sync settings page. One connection and two links exist, the legacy page shows the read-only banner, and the legacy records are unchanged.

**Acceptance Scenarios**:

1. **Given** a workspace with legacy repository syncs, **When** a workspace admin first opens Git Sync settings, **Then** an equivalent connection and links are created, marked "migrated", and the legacy records are kept.
2. **Given** the migration has run, **When** the page is opened again, **Then** nothing is created twice.
3. **Given** a legacy credential that can no longer be used, **When** it is migrated, **Then** the connection shows *Needs re-authorization* instead of failing silently.

---

### Edge Cases

- **Unknown connection or bad signature/token on a webhook**: the response is an identical 401 for both, nothing is stored or processed, and signatures/tokens are compared in constant time.
- **Forged events for a repository in another workspace**: a delivery that arrives through a connection only affects that connection's workspace. A self-managed or GHES delivery is accepted only for repositories on the connection's own host. A github.com delivery only affects workspaces whose connection holds that App installation.
- **Oversized or malformed payloads**: they are rejected without being processed, and the sync log records the rejection with the event type and delivery id.
- **Base URL resolving to different addresses over time (DNS rebinding)**: the address is checked again on every outbound connection, not only when the URL is saved.
- **Identifier collisions**: `WEB-123` in a URL fragment, a hash or text like `NOT-A-WEB-123` is matched only at word boundaries. A project identifier that does not exist in the workspace is ignored.
- **Identifier for a deleted or archived item**: no reference is created and no automation runs.
- **Item moved to another project**: existing references follow the item. New mentions of the old identifier resolve the way Plane already resolves moved items.
- **Provider rate limiting or outage**: calls are retried with back-off and honor the provider's retry hint. After retries are used up, the delivery is marked failed and can be replayed. Users see a status, not an error page.
- **Repository renamed, transferred or deleted on the provider**: the link keeps working by the provider's stable repository id. A repository that no longer exists marks its links as *Repository not found*.
- **Connection credentials revoked or expired**: the connection status becomes *Needs re-authorization*, write-back and actions stop, inbound events are still accepted, and "connected by" shows whom to ask.
- **Repository listings with more than 5,000 repositories**: the browser stops at 5,000 results and asks the user to narrow the search.
- **Mapped user without permission in the item's project**: the change is made by the *Git Sync* bot, and the activity names the Git author.
- **A PR referencing items in several projects with different mappings**: each project's own mapping applies to its own items.
- **The summary comment is deleted by someone on the provider**: Plane creates a new one at the next update and records the new comment.
- **Git Sync disabled for a workspace (feature flag off)**: webhooks are acknowledged but not processed, and the UI hides Git Sync.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Workspace admins MUST be able to create workspace connections to: github.com (via Plane's GitHub App installation), GitHub Enterprise Server (via a customer-registered GitHub App: App ID, private key, webhook secret), gitlab.com and self-managed GitLab (via a group or personal access token).
- **FR-002**: For GitHub Enterprise Server and self-managed GitLab, the admin MUST enter a base URL (HTTP or HTTPS, any host and port) and MAY upload a CA bundle that is used only for that connection.
- **FR-003**: Every outbound request to a connection's base URL MUST go through Plane's outbound-request safety policy, checked on every connection attempt and every redirect hop:
  - Requests to loopback, link-local (including cloud metadata endpoints), unspecified, multicast and broadcast addresses, and to Plane's own internal services, MUST always be refused.
  - On Plane Cloud, requests to private, reserved and internal address ranges MUST be refused.
  - On self-managed Plane, requests to private ranges MUST be refused unless an instance admin has allowed that host or network range in the instance admin UI. This is an in-app setting that takes effect without changing environment variables, configuration files or restarting the host, and it also accepts allowances already configured for outbound webhooks.
- **FR-004**: *Test connection* MUST call the provider's version endpoint and its group or installation endpoint, and show for each call: success/failure, HTTP status, elapsed time and at most the first 2 KB of the response body, with credentials redacted. It MUST be available to workspace admins for workspace connections and to the owner for personal connections.
- **FR-005**: Redirects from a connection's base URL MUST be followed only when they stay on the same scheme, host and port. Other redirects MUST NOT be followed, MUST NOT receive credentials, and MUST be reported as the reason for failure.
- **FR-006**: Provider credentials (access tokens, App private keys, OAuth refresh tokens, webhook secrets) MUST be stored encrypted. After they are saved, they MUST NOT be returned by any API, shown in any UI, written to the sync log, application logs or error-reporting breadcrumbs, or included in exports. They can be replaced or deleted. The webhook secret Plane generates is shown exactly once, when the connection is created or when the secret is regenerated.
- **FR-007**: Every GitHub Enterprise Server and GitLab connection MUST get its own webhook address and a generated webhook secret. github.com events MUST arrive at one shared Plane GitHub App endpoint.
- **FR-008**: Where the supplied credentials allow it, Plane MUST register the provider webhook automatically when the connection is saved and say whether it did.
- **FR-009**: The connection list (workspace settings and the *Link repository* picker) MUST show provider, account/organization login, base URL, "connected by"/owner and status (*Connected*, *Needs re-authorization*, *Error*, *Disabled*) to any workspace member. It MUST NOT show credentials.
- **FR-010**: Deleting a connection MUST erase its stored credentials immediately, stop all calls made with it, mark the links made through it as *Needs re-authorization*, and keep existing references as history.

**Personal connections**

- **FR-011**: Any workspace member MUST be able to connect their own GitHub or GitLab account through the provider's OAuth flow from Profile → Connections. The OAuth flow MUST be bound to the user and session that started it (a single-use state value). Callbacks that don't match MUST be rejected.
- **FR-012**: A personal connection MUST be usable for browsing repositories, creating repository links and calling the provider only by its owner. A link that the owner creates through their own personal connection uses their access for that link's write-back and actions; the owner is shown on the link as the account whose access is used. Other members, including project and workspace admins, MUST NOT be able to browse, link or call the provider through someone else's personal connection.
- **FR-013**: When a member leaves the workspace or is deactivated, their personal connections MUST stop being used in that workspace and the links made through them MUST show *Needs re-authorization*.
- **FR-014**: Personal connections MUST be used for identity mapping (FR-030) of their owner's provider account.

**Repository links**

- **FR-015**: Project admins MUST be able to link a repository to their project by choosing a connection they are allowed to use (any workspace connection, or their own personal connection) and a repository from that connection's searchable repository browser. Repository listings MUST follow the provider's pagination up to 5,000 repositories.
- **FR-016**: A repository MAY be linked to any number of projects in the same workspace. An event for that repository MUST apply to every project in the receiving connection's workspace that has linked it.
- **FR-017**: Repository data received or fetched in one workspace (branches, PRs/MRs, commits, CI status, references) MUST only ever be readable or changeable in that workspace. An event that arrives through one workspace's connection MUST NOT create, change or show data in another workspace, even when both link the same provider repository.
- **FR-018**: A self-managed/GHES connection MUST accept events only for repositories on its own base URL's host. A github.com event MUST be routed only to workspaces whose connection holds the event's App installation.
- **FR-019**: Unlinking MUST stop new events from affecting that project and MUST keep existing references as history.
- **FR-020**: Workspace admins MUST be able to set default state mappings, which pre-fill new links where the target states exist.

**References and the Development panel**

- **FR-021**: Plane MUST recognize work-item identifiers (`<PROJECT_IDENTIFIER>-<sequence>`, case-insensitive, at word boundaries) in branch names, PR/MR titles and descriptions, and commit messages.
- **FR-022**: Identifiers MUST be resolved against every project in the workspace that has linked the repository the activity came from. Identifiers for projects that have not linked the repository MUST be ignored: no reference, no automation, no mention in the summary comment.
- **FR-023**: Each work item MUST have a Development panel listing referenced branches, PRs/MRs (title, author, state including a Draft label, CI status) and the 20 most recent referenced commits, each linking to the provider. Unlinked repositories' entries stay visible as history.
- **FR-024**: The Development panel and its data MUST have exactly the same visibility as the work item, including the rule for restricted guests. Data from any API that returns development information (app or public API) MUST follow the same rule.
- **FR-025**: References from a new event MUST appear on the work item within 30 seconds of the provider event under normal operation (median under 5 seconds).

**State automation**

- **FR-026**: Per link, project admins MUST be able to map each of these events to one of the project's states, or leave it unmapped: *branch created*, *PR opened*, *PR ready for review*, *PR merged*, *PR closed without merge*.
- **FR-027**: Closing keywords (close/closes/closed, fix/fixes/fixed, resolve/resolves/resolved followed by an identifier, case-insensitive) in a PR title or description MUST move the item to the project's *PR merged* state when the PR merges. In a commit message on a push to the repository's default branch, they MUST do so on push. If *PR merged* is unmapped, closing keywords have no effect.
- **FR-028**: Automation MUST NOT move an item out of a *Completed*-group state, MUST NOT change the state of deleted or archived items, and MUST be idempotent: the same provider delivery (by provider delivery id) or replay causes at most one state change and one activity entry.
- **FR-029**: Every automated change MUST be recorded in the work item's activity with origin "Git Sync", the actor, the triggering event and a link to the PR/commit. It MUST trigger the same notifications as a manual change by that actor.
- **FR-030**: Identity mapping MUST credit a Plane user only on verified evidence, in this order:
  1. A personal connection whose provider account matches the acting provider account (PR author, merger or pusher).
  2. A workspace member whose Plane email equals an email the provider reports as verified for the acting provider account (for example the account's verified public email).

  Free-form commit author/committer emails are unverified. They MUST NOT be used to act as a Plane user, and are shown only as text. Pushes are attributed through the pushing account, not the commit author.
- **FR-031**: The mapped user is the actor only if they have permission to change the item in its project. Otherwise, and when no verified match exists, the change MUST be made by the workspace's *Git Sync* bot, with the Git account name shown in the activity.
- **FR-032**: The *Git Sync* bot MUST be created per workspace when the first connection is made. It MUST be added only to projects with a linked repository, with the lowest project role that can change work-item states (Member, not Admin). It MUST NOT be able to sign in, hold API tokens or count as a billable seat.

**PR summary comment**

- **FR-033**: For each PR/MR that references at least one work item, Plane MUST keep exactly one comment on the PR, created and edited in place, through the connection of the link that produced the references. It MUST be updated when the PR title/description changes and when a referenced item's state, title, priority or assignees change.
- **FR-034**: In private or internal repositories, the comment MUST show for each referenced item: identifier, title, state, priority, assignee(s) and a link to the item. In repositories the provider reports as public, it MUST by default show only identifier, state and link. A project admin can opt in, per link and with a warning, to full details.
- **FR-035**: When a PR references more than 10 items, the comment MUST collapse the item list behind an expandable summary.
- **FR-036**: Write-back MUST batch the changes for one PR within 5 seconds, MUST skip edits whose rendered content has not changed, and MUST recreate the comment if it was deleted on the provider.
- **FR-037**: Workspace admins MUST be able to turn the summary comment on or off for the workspace (default on).

**Actions from Plane**

- **FR-038**: Users who can edit a work item MUST be able to *Create branch* named `<identifier>-<slugified-title>` (lower case, at most 100 characters) from the default branch of a repository linked to the item's project. They choose the repository when there is more than one. An existing branch with that name MUST NOT be overwritten; it is linked instead.
- **FR-039**: Users who can edit a work item MUST be able to *Open draft PR* from the item's branch into the default branch, with the identifier in the title.
- **FR-040**: Both actions MUST call the provider through the connection of the repository link. They MUST be refused for users who cannot edit the item, and when the link's connection needs re-authorization.

**Event ingestion**

- **FR-041**: Webhook requests MUST be verified before anything is stored: the HMAC signature with the GitHub App's secret (github.com) or the connection's secret (GHES), or the secret token (GitLab), compared in constant time. Unknown connections and failed verification MUST both get the same 401 response.
- **FR-042**: A verified delivery MUST be stored and acknowledged within 1 second. It is processed asynchronously and de-duplicated by the provider's delivery id per connection.
- **FR-043**: Workspace admins MUST be able to replay a stored delivery. Replay reprocesses it against the current links and mappings and follows FR-028.

**Sync log**

- **FR-044**: Plane MUST keep a sync log for 30 days. It records every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound provider call (method, URL, request headers, response status, response headers, duration, first 2 KB of the response body). The view MUST be consistent with the existing webhook delivery log.
- **FR-045**: Before anything is stored in the sync log, credential-bearing values MUST be redacted. This covers `Authorization` and provider token headers, cookies and set-cookie headers, signature/secret headers, and tokens/secrets in URLs, payloads and response bodies. Other request and response headers are kept as sent and received.
- **FR-046**: Workspace admins MUST see their workspace's whole sync log. Project admins MUST see only entries for repositories linked to projects they administer. No user MUST see entries from another workspace.

**Access control (summary)**

- **FR-047**: Permissions MUST be enforced the same way in the UI, the app API and the public API:
  - Workspace connections can be created, edited, deleted and tested by workspace admins.
  - A personal connection can be edited, deleted and tested by its owner.
  - Links and automation can be managed by admins of that project.
  - The repository browser is available to project admins, for connections they are allowed to use (FR-012).
  - The Development panel follows work-item visibility.
  - Create branch and draft PR are available to users who can edit the item.
  - The sync log follows FR-046.
  - Webhooks are authenticated by provider signature only (FR-041).
- **FR-048**: The public API MUST expose read-only development information on work items, and listing/creating repository links. Link creation through the public API MUST be held to the same project-admin and connection-use rules (FR-012, FR-015) for the user the API key belongs to.

**Rollout and migration**

- **FR-049**: Git Sync MUST be behind a workspace-level feature flag for the Cloud beta and on by default for self-managed release 1.16.
- **FR-050**: Instance admins MUST be able to configure Plane's github.com GitHub App credentials and the OAuth applications for personal connections, under FR-006. No instance setting may be required to add a connection to a publicly reachable self-managed instance.
- **FR-051**: Legacy GitHub integration data MUST be migrated into one connection plus repository links per workspace the first time a workspace admin opens Git Sync settings. The migration MUST be idempotent and MUST keep the legacy records. The legacy page MUST show a read-only banner until the legacy data is removed in 1.17.
- **FR-052**: Outbound provider calls MUST be limited to 50 per second per connection and MUST retry on rate-limit/server errors with back-off, honoring the provider's retry hint.

### Key Entities *(include if feature involves data)*

- **Git Connection**: an authorized link between a workspace and a provider account. It has a provider (github.com, GHES, GitLab), a kind (workspace or personal), an owner (personal only), a base URL, an account login and provider account id, the App installation (GitHub), encrypted credentials, an encrypted webhook secret, an optional CA bundle, a status and the last sync time. It belongs to one workspace.
- **Git Repository**: a provider repository as seen by one workspace. It has the provider host, the provider's stable repository id, path, default branch, visibility (as reported by the provider) and web URL. It is unique per workspace by (provider host, provider id).
- **Repository Link**: connects a Git Repository to a project through a specific connection. It holds the event-to-state mapping, the "full details in public repositories" choice and the creator.
- **Branch / Pull Request / Commit**: provider activity in a Git Repository. Each has provider ids, title or message, the provider author account, the Git author name/email as text, state (including draft), CI status and URLs.
- **Work-Item Reference**: ties a work item to one branch, PR or commit. It records where the identifier was found (branch name, title, description, commit message) and whether it used a closing keyword.
- **PR Summary Comment**: Plane's single comment on a PR. It holds the connection used, the provider comment id and a fingerprint of the last rendered content.
- **Event Delivery**: a verified inbound webhook delivery. It has the receiving connection or App installation, the provider delivery id, event type, payload, processing status and error.
- **Sync Log Entry**: a redacted record of an inbound delivery or outbound provider call, scoped to a workspace and, where applicable, a repository link. It is kept for 30 days.
- **Git Sync Bot**: a non-login user per workspace that is the actor for automation when no verified Plane user can be credited.
- **Outbound Network Allowance**: an instance-level, instance-admin-managed list of private hosts or network ranges that connections may reach on self-managed Plane.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can connect GitHub or GitLab, cloud or self-managed, and see the first event arrive in under 10 minutes, without any change to the Plane host's environment or configuration files.
- **SC-002**: 95% of branches, PRs/MRs and commits that mention a work item appear on it within 30 seconds of the provider event, and 50% within 5 seconds.
- **SC-003**: In design-partner workspaces, at least 80% of automated state changes triggered by staff PRs are credited to a named Plane user rather than the bot, while 0 changes are credited to a user on unverified evidence.
- **SC-004**: 100% of redelivered or replayed events cause no duplicate state change, activity entry or summary comment.
- **SC-005**: Each PR has at most one Plane summary comment, and it reflects a referenced item's state change within 30 seconds.
- **SC-006**: Security review and automated tests find 0 places where a stored credential is returned by an API, shown in the UI, or written to the sync log, logs or error reports.
- **SC-007**: Automated tests find 0 cases where a delivery through one workspace's connection creates, changes or reveals data in another workspace, and 0 cases where a project that has not linked the repository has an item referenced or changed.
- **SC-008**: 0 outbound connection attempts reach a blocked address (loopback, link-local/metadata, Plane internal services, or private ranges not allowed by the instance admin), including through redirects and DNS changes.
- **SC-009**: All 214 workspaces on the legacy integration are migrated with 0 lost repository syncs.
- **SC-010**: Within one quarter of GA, support tickets about GitHub/GitLab integration drop by 50% from the 318 tickets of the previous two quarters, and at least 3 of the 4 design partners use Git Sync weekly.

## Assumptions

Decisions made without stakeholder input. Where the spec departs from the PRD, the reason is given.

- **Safe reachability of self-managed instances (departs from PRD FR-2/§7.3).** The PRD says to connect to the base URL "exactly as entered" and to follow redirects. Plane already blocks private and internal targets for outbound webhooks, and Test connection plus the sync log show response bodies. Together these would let any workspace admin read internal services and cloud metadata from Plane's network.
  - The decision keeps Goal 1 ("no change to the Plane host's configuration") by using an **in-app, instance-admin-managed allowance** for private networks on self-managed Plane, instead of environment variables. Plane Cloud reaches only public addresses, which matches the PRD's note that Cloud reaches self-managed instances through published egress IPs.
  - Loopback, link-local/metadata and Plane's own services are never reachable.
  - Redirects are followed only within the same origin.
- **Personal connections are usable only by their owner (departs from PRD FR-5/§9).** The PRD makes personal connections usable by any project lead. Any member who creates a project becomes its admin, so in practice any member could have browsed another member's private repositories and written to the provider under that member's identity. Only the owner may link through their personal connection. The contractor-org use case still works when the contractor (or the account owner) is admin of the project.
- **Workspace isolation of repository data (departs from PRD §8 and §7.2 step 3).** The PRD stores each repository once for the whole instance and applies events to every link across workspaces. A workspace admin could then create a connection with a self-chosen secret and send forged events for a repository another workspace uses. Repository data is therefore stored and processed per workspace; events only affect the receiving connection's workspace; and self-managed connections only accept their own host. The extra storage for heavily shared public repositories is accepted.
- **References limited to projects that linked the repository (departs from PRD FR-11).** Resolving any identifier in the workspace would let anyone who can open a PR (including outside contributors to a public repository) change states in unrelated, possibly private projects and copy their titles and assignees into a public comment. Brightloom's monorepo case is kept by linking the monorepo to each project it serves, which FR-016 supports.
- **Attribution uses verified identities only (departs from PRD §7.4 step 2).** Git commit author emails can be set to anything, so matching them would let anyone make automation look like another person's work. Attribution uses personal connections and emails the provider verifies for the acting account. Pushes are credited to the pushing account. The success target for named attribution is set at 80% to reflect this.
- **Git Sync bot is a project Member, not Admin (departs from PRD §7.4).** Changing states needs only Member rights. The bot cannot sign in and holds no tokens.
- **Sync log redaction (clarifies PRD §12).** Request headers stay in the log as customers asked, but credential-bearing headers and values are redacted before they are stored, as Goal 6 requires.
- **Public-repository summary comments are minimal by default (clarifies PRD FR-17).** Comments on public repositories can be read by anyone, so titles, priorities and assignees are published only when a project admin opts in for that link.
- **Open question 1 (PR closed without merge):** By default the item stays where it is. Projects can map the event to a state.
- **Open question 2 (draft PRs):** Draft PRs are shown in the Development panel with a "Draft" label. A per-project option to hide them is deferred to v1.1.
- **Open question 3 (branch-name template):** v1 uses the fixed format `<identifier>-<slugified-title>`. Templates are deferred to v1.1.
- **Open question 4 (commit retention for unlinked repositories):** Commits referenced by a work item are kept as long as the reference exists (FR-019 history). Repository data with no link and no reference is deleted 90 days after the last link is removed.
- **Open question 5 (collapsible comment):** Yes. The list collapses when there are more than 10 items.
- **Webhooks for personal-connection links:** When the owner's access allows it, a repository-level webhook is registered at link time, delivered to that connection's endpoint.
- **Product, feature flag and release dates** are as in the PRD: Cloud beta 2027-03-15, GA 2027-05-03, self-managed 1.16, legacy data removed in 1.17.
- **Out of scope for v1:** Bitbucket, Azure DevOps, Gitea; two-way issue sync; code browsing, diffs and review in Plane; deployment and environment tracking.
- **Dependencies:** Plane's existing role model (workspace/project Admin, Member, Guest, and the restricted-guest rule), the work-item activity and notification pipeline, the existing credential encryption used for license data, the existing outbound-request safety checks for webhooks, the webhook delivery log's presentation, and the workspace feature-flag service.
