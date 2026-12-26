# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Git Sync — GitHub & GitLab Development Integration (doc rev 7, 2026-12-07, Jira epic DEV-1460). Replace the legacy GitHub integration with a first-class development integration: connections to GitHub (github.com, GitHub Enterprise Server) and GitLab (gitlab.com, self-managed), repository links per project, automatic linking of branches / pull requests / commits to work items, state automation, a PR summary comment, 'Create branch' and 'Open draft PR' actions, personal connections, a sync log, and migration of the legacy integration."

## Overview

Engineers work in GitHub and GitLab; the people who plan their work use Plane. Today the two meet through copy-paste, and work items drift out of date. Git Sync connects a workspace to its code host so that branches, pull/merge requests ("PRs") and commits that mention a work item appear on that item, items move through states as the code moves, reviewers see work-item context on the PR, and members can start a branch or draft PR from a work item.

Personas: **workspace admin** (creates workspace connections, sees the sync log), **project lead** (project admin; links repositories, sets automation), **engineer** (project member; references items, uses the actions, may add a personal connection), **reviewer / outside contributor** (code-host user with no Plane account; reads the summary comment, opens PRs), **guest** (sees the Development panel on items they can see).

Terminology: "PR" covers GitHub pull requests and GitLab merge requests. "Self-managed provider" means GitHub Enterprise Server or self-managed GitLab. "Plane Cloud" is the hosted multi-tenant service; "self-managed Plane" is a customer-run instance.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Workspace admin connects a code host (Priority: P1)

A workspace admin opens Settings → Integrations → Git Sync, chooses a provider (GitHub via the Plane GitHub App, GitHub Enterprise Server via the customer's own GitHub App, gitlab.com, or self-managed GitLab), supplies what that provider needs (app installation, or base URL + credentials + optional CA bundle), tests the connection, and saves. Plane then shows the connection's webhook address and, once only, its webhook secret; where the credentials allow, Plane registers the webhook itself.

**Why this priority**: Nothing else works without a connection. Self-managed code hosts on private networks are the norm in the enterprise segment and were the main failure of the legacy integration.

**Independent Test**: An admin connects a self-managed GitLab with a group token, sees a successful test result, saves, and sees the connection listed as active with a webhook address — with no change to the Plane host's deployment configuration.

**Acceptance Scenarios**:

1. **Given** a workspace admin on the Git Sync settings page, **When** they add a self-managed GitLab connection with a valid base URL and group token and click *Test connection*, **Then** they see, for each check, the HTTP status, elapsed time and the start of the response, and can save.
2. **Given** a saved connection, **When** the admin (or anyone) later views or fetches it, **Then** the token, app private key and webhook secret are never shown or returned; only non-secret details (provider, account/org, base URL, connected by, status) are.
3. **Given** a connection has just been saved, **When** the confirmation is shown, **Then** the webhook secret is displayed exactly once and cannot be retrieved afterwards (only regenerated).
4. **Given** a non-admin workspace member, **When** they try to create, edit, test or remove a workspace connection, **Then** the action is refused.
5. **Given** an admin enters a base URL that points at the Plane deployment's own internal network (loopback, cloud metadata, private ranges) and no instance administrator has approved that destination, **When** they test or save, **Then** Plane refuses with a clear message naming the reason and how approval is obtained, and makes no request to that destination.
6. **Given** a self-managed Plane instance whose instance administrator has approved the host `git.halvorsen.local` in the instance admin UI, **When** a workspace admin connects that host, **Then** the connection works without any restart or host configuration change.
7. **Given** an admin edits a connection's base URL, **When** they save, **Then** they must re-enter the credentials; previously stored credentials are never sent to the new address.

---

### User Story 2 - Project lead links repositories and sees development activity on work items (Priority: P1)

A project admin opens Project settings → Git Sync → *Link repository*, picks a connection, picks a repository from that connection's browser, and links it. From then on, branches, PRs and commits in that repository that mention one of the project's work-item identifiers (e.g. `WEB-123`) appear in a **Development** panel on that item with title, author, state and CI status, each linking out to the code host. One repository can be linked to several projects (monorepos).

**Why this priority**: This is the core value — code activity visible where work is planned — and is the foundation for automation and the summary comment.

**Independent Test**: Link a repository to a project, open a PR titled "Fix login redirect (WEB-123)", and see it on WEB-123's Development panel within 30 seconds.

**Acceptance Scenarios**:

1. **Given** a repository linked to project WEB, **When** a PR whose title, description or branch name mentions `web-123` (any letter case) is opened, **Then** WEB-123's Development panel shows that PR within 30 seconds with its title, author, state and CI status.
2. **Given** a monorepo linked to projects WEB, API and MOB, **When** one PR mentions `WEB-12` and `API-40`, **Then** the PR appears on both items.
3. **Given** a repository linked only to WEB, **When** a PR mentions `FIN-7` from a project that has not linked that repository, **Then** nothing is recorded, changed or disclosed for FIN-7.
4. **Given** a user who cannot view a work item (including a guest restricted to items they created), **When** they request its development information by any route, **Then** they receive nothing.
5. **Given** a linked repository, **When** the project admin unlinks it, **Then** new events no longer affect that project while existing Development-panel entries remain as history.
6. **Given** a workspace member who is not an admin of the project, **When** they try to link, unlink or change automation, **Then** the action is refused.
7. **Given** a project admin tries to link a repository that the chosen connection cannot administer (or cannot see), **When** they submit, **Then** the link is refused.
8. **Given** the same repository is linked by two different workspaces, **When** events arrive through workspace A's connection, **Then** only workspace A's projects are affected and workspace B sees nothing it did not receive through its own connection.

---

### User Story 3 - Work items move automatically, credited to the person who did the work (Priority: P2)

A project admin maps code events to the project's states (*branch created*, *PR opened*, *PR ready for review*, *PR merged*, *PR closed without merge*; each optional). When those events happen for a referenced item, the item moves. Closing keywords (`Closes`, `Fixes`, `Resolves` and their variants followed by an identifier) move the item to the project's *merged* state when the PR merges, or on push when in a commit on the default branch. The change is credited to the Plane user who did the work when Plane can reliably identify them; otherwise to the workspace's *Git Sync* bot.

**Why this priority**: Removes the manual "move it to Done" step that makes boards and burndowns wrong; depends on Story 2.

**Independent Test**: Map *PR opened → In Review* and *PR merged → Done*; open and merge a PR mentioning an item; the item moves twice, and its activity shows who did it and the PR it came from.

**Acceptance Scenarios**:

1. **Given** *PR merged → Done* is mapped, **When** a PR mentioning WEB-123 merges, **Then** WEB-123 moves to Done and its activity names the credited user (or the Git Sync bot), marks the change as coming from Git Sync and links to the PR.
2. **Given** an item already in a Completed-group state, **When** a later event maps to a non-completed state, **Then** the item is not moved.
3. **Given** the provider delivers the same event twice, **When** both are processed, **Then** the item changes and the activity is recorded only once.
4. **Given** a commit whose author email was typed to match a workspace admin's Plane email but was pushed by a different, unconnected provider account, **When** the event is processed, **Then** the admin is not credited and the change is made by the Git Sync bot.
5. **Given** the provider account that merged a PR belongs to a member with a personal connection, **When** the PR merges, **Then** that member is credited.
6. **Given** the identified Plane user is not (or no longer) allowed to edit the item, **When** automation runs, **Then** the change is made by the Git Sync bot and the provider account's name is noted in the activity.
7. **Given** a public repository and a PR opened by someone without write access to it (e.g. a fork contributor), **When** the PR is opened or closed without merge, **Then** it appears on the referenced items but does not change their state; **When** a maintainer merges it, **Then** the merge automation applies.
8. **Given** a single PR referencing more items than the per-PR limit, **When** processed, **Then** only the first items up to the limit are linked and automated, and the sync log records that the rest were skipped.

---

### User Story 4 - Reviewers see work-item context on the PR (Priority: P2)

For each PR that references at least one work item, Plane keeps a single comment on the PR listing each referenced item's identifier, title, state, priority, assignee(s) and a link to it in Plane, and edits that comment in place as the PR or the items change.

**Why this priority**: Directly requested by design partners; depends on Story 2.

**Independent Test**: Open a PR referencing two items in a private linked repository; one Plane comment appears listing both; edit the PR title to drop one reference; the same comment updates.

**Acceptance Scenarios**:

1. **Given** a PR referencing WEB-123 in a private linked repository, **When** processed, **Then** exactly one Plane comment exists on the PR with the item's details, and it is edited (not duplicated) on later changes within about a minute.
2. **Given** a workspace admin has switched the summary comment off, **When** PRs reference items, **Then** no comment is posted or updated.
3. **Given** a publicly visible repository, **When** a project admin links it, **Then** the summary comment is off for that link until the admin explicitly turns it on after a warning that work-item titles, states, priorities and assignee names will be publicly readable.
4. **Given** a PR references items from a project that has not linked the repository, **When** the comment is rendered, **Then** those items do not appear in it.
5. **Given** a work-item title containing markup, mentions or links, **When** rendered into the comment, **Then** it appears as plain text and triggers no mentions or active content on the code host.
6. **Given** more than 10 referenced items, **When** rendered, **Then** the list is collapsed by default.

---

### User Story 5 - Engineer starts work from a work item (Priority: P3)

On a work item in a project with a linked repository, a member who can edit the item clicks *Create branch* (branch named `<identifier>-<slugified-title>` from the repository's default branch) or *Open draft PR* (from the item's branch, with the identifier in the title).

**Why this priority**: Convenience that reinforces correct referencing; the feature is valuable without it.

**Independent Test**: Click *Create branch* on WEB-123; branch `web-123-fix-login-redirect` exists on the linked repository and appears in the item's Development panel.

**Acceptance Scenarios**:

1. **Given** an editable item in a project with one linked repository, **When** the member clicks *Create branch*, **Then** the branch is created from the default branch with the expected name and shown on the item.
2. **Given** several linked repositories, **When** the member uses either action, **Then** they choose the repository first.
3. **Given** a user who cannot edit the item (guest, viewer, non-member), **When** they attempt either action by any route, **Then** it is refused.
4. **Given** the branch already exists or the provider refuses, **When** the action runs, **Then** the user sees a clear, non-secret error and nothing is half-created in Plane.

---

### User Story 6 - Member adds a personal connection (Priority: P3)

A workspace member connects their own GitHub or GitLab account from Profile → Connections. Plane then credits that account's Git activity to them, and the member — and only the member — may link repositories through it to projects they administer.

**Why this priority**: Improves attribution and unlocks repositories reachable only via an individual's account; optional for most users.

**Independent Test**: A member connects their account, merges a PR, and is credited on the item; another project admin cannot browse or link repositories through that member's connection.

**Acceptance Scenarios**:

1. **Given** a member starts connecting their account, **When** authorization completes, **Then** the connection is attached only to the signed-in user who started it; a completion arriving in a different user's session, or without a matching start, is rejected.
2. **Given** member A's personal connection, **When** member B (any role, including project admin) tries to browse its repositories or create a link through it, **Then** the request is refused; B can see only that the connection exists, its provider, account login, owner and status.
3. **Given** member A links a repository through their personal connection, **When** they confirm, **Then** they are told that branches, draft PRs and summary comments for that link will be made under their code-host identity by project members.
4. **Given** the owner removes their personal connection, leaves the workspace or is deactivated, **When** that happens, **Then** the stored authorization is destroyed, links made through it stop syncing and are shown as needing a new connection.
5. **Given** a provider account already attached to one Plane user in the workspace, **When** another user tries to connect the same account, **Then** it is refused.

---

### User Story 7 - Admin diagnoses problems in the sync log (Priority: P3)

A workspace admin opens Settings → Integrations → Git Sync → Log and sees, for the last 30 days, every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound provider call (method, address, request headers, response status and headers, duration, start of the response body). They can replay a delivery. Project admins see the entries that relate to their own project's links.

**Why this priority**: Essential for supportability, not for the primary flow.

**Independent Test**: Trigger an event and a provider call; both appear in the log with secrets masked; replay the delivery and observe no duplicate state change.

**Acceptance Scenarios**:

1. **Given** an outbound call that carried a token, **When** an admin views it in the log (UI or API), **Then** every credential-bearing header and value is masked and cannot be recovered from the log.
2. **Given** a project admin who is not a workspace admin, **When** they open the log, **Then** they see only entries for their project's links and no payload content relating to other projects.
3. **Given** a stored delivery, **When** a workspace admin replays it, **Then** it is reprocessed under current links and permissions, without duplicating earlier effects.
4. **Given** a workspace member who is neither, **When** they request the log, **Then** it is refused.

---

### User Story 8 - Workspaces on the legacy GitHub integration are migrated (Priority: P3)

When a workspace admin first opens the Git Sync settings page in a workspace that used the legacy GitHub integration, its repositories and project links are carried over to Git Sync. The old page shows a read-only banner until the legacy data is removed in the following release.

**Why this priority**: Required to retire the legacy integration for the 214 workspaces still on it, but independent of new adoption.

**Independent Test**: In a workspace with legacy repository syncs, open Git Sync settings as an admin; the same repositories appear linked to the same projects; reopening does not duplicate them.

**Acceptance Scenarios**:

1. **Given** legacy repository links, **When** migration runs, **Then** each appears as a Git Sync link on the same project, and running it again creates no duplicates.
2. **Given** a legacy authorization that no longer works, **When** migrated, **Then** the connection is shown as needing re-authorization and nothing is lost.
3. **Given** a non-admin member opens the page first, **When** it loads, **Then** migration is not triggered by them.

---

### Edge Cases

- **Identifier look-alikes**: text such as `UTF-8` or `SHA-256` only becomes a reference when it matches an existing item in a project linked to that repository.
- **Reference removed** from a PR title/description: the panel entry and summary-comment row are removed; state changes already made are not undone.
- **PR closed without merge** with no mapping: the item is left where it is (no automatic revert).
- **Draft PRs**: shown in the Development panel, labelled as draft; *PR opened* automation fires for drafts, *ready for review* when the draft is marked ready.
- **Repository renamed or transferred** on the provider: the link follows the repository's stable provider id.
- **Repository becomes public** after linking: the summary comment for that link is paused until the project admin re-confirms.
- **Connection loses access** (token revoked/expired, app uninstalled, repository removed from the installation): the connection or link is marked as needing attention, sync stops, history remains.
- **Connection deleted**: its credentials and webhook secret are destroyed, its webhook is removed from the provider where possible, and its links stop syncing.
- **Delivery with a bad or missing signature, unknown connection, or oversized body**: rejected with the same generic response, not processed, and never stored as a valid delivery.
- **Delivery claims a repository the receiving connection does not serve**: ignored and logged as rejected.
- **Same delivery id arriving on two different connections**: treated as two unrelated deliveries.
- **Provider redirects or "next page" pointers leading to a different host**: not followed with credentials; if the new destination is not permitted, the call fails with a clear error.
- **Provider slow, rate-limiting or down**: calls are retried with back-off; events are not lost; the log shows the failures.
- **Work item moved to another project or deleted**: its old identifier stops matching new activity; existing entries follow the item or disappear with it.
- **Git Sync disabled for the workspace** (feature not enabled): settings, panel, actions and inbound events for that workspace are inactive.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections

- **FR-001**: Workspace admins MUST be able to create, edit, test and remove workspace connections to: github.com (via the Plane GitHub App), GitHub Enterprise Server (via a GitHub App the customer registers and whose id, private key and webhook secret they enter), gitlab.com, and self-managed GitLab (group or personal access token). No other role may do so.
- **FR-002**: For self-managed providers the admin MUST be able to enter a base URL (HTTP or HTTPS, any port) and optionally a CA bundle for internal certificates. Certificate verification MUST NOT be disableable. Plain-HTTP base URLs MUST require an explicit acknowledgement that credentials will travel unencrypted, and MUST be refused on Plane Cloud.
- **FR-003**: Plane MUST NOT make any request for a connection to a destination inside the Plane deployment's own network (loopback, link-local and cloud-metadata addresses, private and other non-public ranges) unless an instance administrator has approved that host or network. Approval MUST be possible from the instance admin UI and take effect without restart or host configuration change. On Plane Cloud no such approval exists. The check MUST apply to the address actually contacted on every request, including test calls, redirects and paginated follow-ups.
- **FR-004**: A connection's credentials MUST only ever be sent to that connection's own provider host. Redirects and "next page" pointers to another host MUST NOT receive credentials.
- **FR-005**: *Test connection* MUST call the provider's version and group/installation checks and show, per call, HTTP status, elapsed time and the first 2 KB of the response, with any credential values masked. It MUST be available before and after saving, to workspace admins (workspace connections) and owners (personal connections) only.
- **FR-006**: Provider credentials (tokens, app private keys, OAuth authorizations) and webhook secrets MUST be stored encrypted and MUST be write-only: never displayed, returned by any interface, exported, or written to logs, error messages or the sync log after saving. The generated webhook secret is shown once at creation or regeneration.
- **FR-007**: Changing a connection's base URL or provider account MUST require re-entering its credentials.
- **FR-008**: Each self-managed and GitLab connection MUST get its own inbound webhook address and its own generated secret; github.com events arrive at a single shared address authenticated with the Plane GitHub App's secret. Where credentials allow, Plane SHOULD register the webhook automatically.
- **FR-009**: Connections MUST be listed in workspace Git Sync settings and in the *Link repository* picker with provider, account/org login, base URL, "connected by" and status, visible to workspace members; guests MUST NOT see the list.
- **FR-010**: Removing a connection MUST destroy its stored credentials and secret and stop all syncing through it.

#### Personal connections

- **FR-011**: Any workspace member MUST be able to connect and disconnect their own GitHub or GitLab account from their profile settings using the provider's standard authorization flow.
- **FR-012**: A personal-connection authorization MUST be completed only for the signed-in user who initiated it, and each initiation MUST be single-use and short-lived.
- **FR-013**: Only the owner of a personal connection may browse its repositories, test it, or create repository links through it. Other members MUST NOT be able to cause Plane to read from or act on the code host with someone else's personal authorization, except through the actions on a link that the owner created (FR-034), about which the owner is informed at link time.
- **FR-014**: A provider account MUST map to at most one Plane user per workspace. When the owner leaves the workspace or is deactivated, the personal connection MUST be disabled and its authorization destroyed.

#### Repository links

- **FR-015**: Project admins MUST be able to link a repository to their project by choosing a connection they are allowed to use (any workspace connection of that workspace, or their own personal connection) and a repository from that connection's searchable repository browser; and to unlink it or change its automation. No other role may do so.
- **FR-016**: Browsing a workspace connection's repositories MUST be limited to users who are admin of at least one project in that connection's workspace.
- **FR-017**: At link time Plane MUST verify with the provider that the chosen connection can currently access the repository with sufficient rights to receive its events and comment on its PRs. A repository identifier supplied by the caller MUST NOT be trusted on its own, and a connection from another workspace MUST NOT be usable.
- **FR-018**: A repository MAY be linked to any number of projects; a project MAY link any number of repositories. An event applies to every project linked to the repository **through the connection that authenticated the event** (FR-021).
- **FR-019**: Unlinking MUST stop new events for that project and keep existing Development-panel entries as history.
- **FR-020**: Repository activity (branches, PRs, commits, titles, authors) MUST be visible in a workspace only if that workspace received it through its own active link. Linking the same repository in another workspace MUST NOT expose activity that workspace's connection could not itself have obtained, and losing access MUST stop further activity from appearing.

#### Event intake

- **FR-021**: Every inbound delivery MUST be authenticated with the secret of the connection (or the shared GitHub App) it is addressed to before anything is stored or processed. Its effects MUST be limited to repositories that connection serves and to links made through it; repository identity claimed in the payload MUST NOT extend its reach to other connections or workspaces.
- **FR-022**: Unauthenticated, unknown-connection and oversized deliveries MUST receive the same generic rejection and MUST NOT reveal whether a connection exists. Inbound endpoints MUST enforce a body-size limit and per-connection rate limits.
- **FR-023**: Valid deliveries MUST be acknowledged within 1 second and processed asynchronously; processing failures MUST be retried and recorded.
- **FR-024**: Deliveries MUST be de-duplicated by the provider's delivery id **within the receiving connection**, so that re-deliveries have no additional effect and one connection cannot suppress another's deliveries.
- **FR-025**: Workspace admins MUST be able to replay a stored delivery; a replay is evaluated against current links, mappings and permissions and is idempotent.

#### References & Development panel

- **FR-026**: Plane MUST recognise work-item identifiers (`<project identifier>-<sequence>`, case-insensitive) in branch names, PR titles and descriptions, and commit messages.
- **FR-027**: An identifier MUST resolve only to a work item in a project that has an active link to the repository the activity came from (same workspace, same connection scope as FR-018). References to items in other projects MUST have no effect and disclose nothing.
- **FR-028**: Plane MUST cap the number of work items a single PR, branch or commit can reference (default 50) and record skipped references in the sync log.
- **FR-029**: Each work item MUST show a Development panel listing linked branches, PRs (title, author, state incl. draft, CI status) and the 20 most recent commits, each linking out to the provider. Author display uses provider login/name; email addresses are not shown. Provider-supplied text MUST be shown as inert text and links MUST only lead to the provider's web address.
- **FR-030**: Development information MUST have exactly the same visibility as its work item on every surface (app, public API), including the rule restricting guests to items they created.

#### State automation

- **FR-031**: Per repository link, project admins MUST be able to map each of *branch created*, *PR opened*, *PR ready for review*, *PR merged*, *PR closed without merge* to any state of that project, or leave it unmapped. Workspace admins MAY set default mappings applied to new links.
- **FR-032**: Closing keywords (`close`/`closes`/`closed`, `fix`/`fixes`/`fixed`, `resolve`/`resolves`/`resolved` followed by an identifier) in a PR title or description MUST move the item to the link's *merged* state when the PR merges; in a commit message they MUST do so when the commit reaches the default branch. With no *merged* mapping, nothing happens.
- **FR-033**: On publicly visible repositories, events triggered by a provider account without write access to the repository MUST NOT change work-item state; such PRs still appear in the Development panel, and merge-time automation applies when someone with write access merges.
- **FR-034**: Automation MUST never move an item out of a Completed-group state into a non-completed state, MUST only target states of the item's own project, and MUST be idempotent across re-deliveries and replays.
- **FR-035**: Each automated change MUST be credited as follows, in order: (1) the Plane user whose personal connection matches the provider account that performed the action (PR author, merger, pusher); (2) the workspace member whose Plane email equals an email the provider attests as verified for that same acting account; (3) otherwise the workspace's Git Sync bot. Free-text commit metadata (author name/email typed into a commit) MUST NOT by itself identify a Plane user.
- **FR-036**: A matched user is credited only if they are currently an active member of the item's project with permission to edit the item; otherwise the Git Sync bot makes the change and the activity records the provider account name.
- **FR-037**: Every automated change MUST produce a normal activity entry and notifications, marked as originating from Git Sync and carrying the PR or commit link, so that it is always distinguishable from a change the user made by hand.
- **FR-038**: The Git Sync bot MUST be a non-interactive account (cannot sign in, holds no usable credentials), created per workspace on first connection, added to a project when its first repository link is created with the minimum role needed to change work-item state, and removed when the project's last link is removed.

#### PR summary comment

- **FR-039**: For every PR that references at least one eligible work item, Plane MUST maintain exactly one comment per workspace on that PR, edited in place, showing for each item: identifier, title, state, priority, assignee display name(s) and a link to the item. It MUST be updated when the PR's title/description changes and when a referenced item's state changes, and removed or emptied when no references remain.
- **FR-040**: The comment MUST contain only items from projects linked to that repository (FR-027). Work-item text MUST be rendered so it cannot inject markup, mentions or links.
- **FR-041**: Workspace admins MUST be able to turn the summary comment off for the workspace (default on). For repositories the provider reports as publicly visible, the comment MUST be off per link until a project admin explicitly enables it after a disclosure warning, and MUST pause if a private repository later becomes public.
- **FR-042**: The comment is written using the connection of the link that produced the reference. Lists longer than 10 items are collapsed by default.

#### Actions from Plane

- **FR-043**: Users who can edit a work item MUST be able to *Create branch* — `<identifier>-<slugified-title>`, lower-case, limited to characters valid in branch names and to a reasonable length — from the default branch of a repository linked to the item's project.
- **FR-044**: Users who can edit a work item MUST be able to *Open draft PR* from the item's branch into the default branch, with the item's identifier in the title.
- **FR-045**: Both actions MUST be performed with the connection the repository link was created through, MUST target only a repository linked to the item's own project, and MUST be recorded on the item's activity with the Plane user who triggered them.

#### Sync log & observability

- **FR-046**: Plane MUST keep a sync log for 30 days containing every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound provider call (method, address, request headers, response status, response headers, duration, first 2 KB of response body).
- **FR-047**: Before anything is written to the sync log, credential-bearing material MUST be masked: authorization and token headers, cookies, proxy credentials, webhook secrets/signature secrets, and credential values appearing in addresses or bodies. Non-secret headers remain visible for diagnosis.
- **FR-048**: Workspace admins see the whole workspace's sync log; project admins see only entries attributable to their own project's links, without payload content relating to other projects; nobody else has access.
- **FR-049**: Operational error reports MUST identify the connection and MUST NOT include payloads or credentials.
- **FR-050**: Plane MUST measure: connections per workspace, linked repositories, share of PRs with a reference, automation transitions per week, event-to-panel latency, and summary-comment edits per PR.

#### Public API, rollout & migration

- **FR-051**: The public (API-key) interface MUST offer read-only development information on work items and listing/creating repository links, enforcing exactly the same permission, ownership and verification rules as the app (FR-013, FR-015, FR-017, FR-030) for the key's user.
- **FR-052**: Git Sync MUST be switchable per workspace (off by default during the Cloud beta, on by default in self-managed 1.16). When off, all Git Sync surfaces and inbound processing for that workspace are inactive.
- **FR-053**: Instance administrators MUST be able to configure the github.com GitHub App and the OAuth applications used for personal connections, and the approved internal destinations of FR-003; these values follow the same write-only rule as FR-006.
- **FR-054**: Outbound calls MUST be rate-limited per connection (50 calls/second), time-bounded, retried on throttling and transient provider errors honouring the provider's back-off hints, and summary-comment updates MUST be batched per PR within 5 seconds. Repository listings stop at 5,000 items.
- **FR-055**: Legacy GitHub integration data MUST be migrated to Git Sync connections and links when a workspace admin first opens the Git Sync settings page: idempotently, without data loss, with unusable legacy authorizations marked as needing re-authorization. The legacy page shows a read-only banner until legacy data is removed in the following release.

### Key Entities *(include if feature involves data)*

- **Connection**: A workspace's authorization to a code host. Kind (workspace or personal), provider, base address, account/org, owner (personal), who connected it, status, last sync; holds write-only credentials, a write-only webhook secret and an optional CA bundle.
- **Repository**: A code-host repository identified by provider host and stable provider id; path, default branch, visibility as reported by the provider, web address.
- **Repository Link**: Joins one repository to one project through one connection; holds the automation mappings and summary-comment setting; records who created it.
- **Branch / Pull Request / Commit**: Code activity of a repository: provider id, title or message, author login, state, CI status, web address. Visible to a workspace only as received through its own links.
- **Work-Item Reference**: Connects a work item to a branch, PR or commit; records where the identifier was found (branch name, title, description, commit message) and whether it was a closing reference.
- **PR Summary Comment**: The single Plane comment on a PR for a workspace: which connection wrote it, its provider id, and a fingerprint of what was last rendered.
- **Event Delivery**: One authenticated inbound provider event: receiving connection, delivery id, type, payload, processing status, error.
- **Sync Log Entry**: A 30-day diagnostic record of an inbound delivery or outbound provider call, with secrets masked.
- **Git Sync Bot**: The per-workspace non-interactive account that makes automated changes when no person can be credited.
- **Approved Internal Destination**: An instance-level entry naming a host or network that connections may reach despite being inside the deployment's network.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can connect GitHub or GitLab (cloud or self-managed) in under 10 minutes; on self-managed Plane with a private-network code host this needs no restart and no change to the host's deployment configuration (at most a one-time in-app approval by the instance administrator).
- **SC-002**: Referenced branches, PRs and commits appear on the work item within 5 seconds for half of events and within 30 seconds for 95%.
- **SC-003**: 100% of automated state changes are attributed either to a provider-verified Plane user or to the Git Sync bot; zero are attributed on the basis of unverified commit metadata.
- **SC-004**: After saving, no credential or webhook secret can be retrieved through any screen, interface, export, log or sync-log entry (verified by inspection of every surface and by seeded-secret scanning of logs).
- **SC-005**: No event, link request or reference can read or change data in a workspace or project other than those linked through the authenticating connection (verified by cross-workspace and cross-project abuse tests, all of which must fail).
- **SC-006**: No request made on behalf of a connection reaches an unapproved internal destination, directly or via redirect (verified by destination-abuse tests on Cloud and self-managed configurations).
- **SC-007**: On private repositories with the summary comment enabled, at least 99% of referencing PRs carry exactly one up-to-date Plane comment within 1 minute of the last relevant change.
- **SC-008**: Members can create a branch or draft PR from a work item with one click (plus a repository choice when several are linked) in under 5 seconds.
- **SC-009**: All 214 workspaces on the legacy integration are migrated with every legacy repository link present in Git Sync and no duplicates.
- **SC-010**: Re-delivered and replayed events cause zero duplicate state changes, activity entries or comments.
- **SC-011**: Within two quarters of GA, support tickets about code-host integration fall by at least 50% from the 318 recorded for the legacy integration.

## Assumptions

### Decisions on the PRD's open questions

- *PR closed without merge* leaves the item where it is unless the project admin maps that event (PRD leaning).
- Draft PRs are shown in the Development panel, labelled as draft; a "hide drafts" preference is deferred.
- Branch-name template customisation is out of scope for v1 (candidate for v1.1).
- Only commits that reference a work item are kept. Entries attached to work items remain as history after unlinking; activity for repositories with no remaining link in a workspace that is not attached to any work item is removed after 90 days.
- The summary comment collapses its list when it shows more than 10 items.

### Deliberate departures from the PRD (need product/eng-lead sign-off at design-partner review)

Each was decided here because nobody was available to ask and the PRD text, taken literally, would let one user or tenant reach data or systems that are not theirs. The repository already enforces the same kinds of rules for webhooks and link previews.

1. **Base URL reachability (PRD FR-2, §11 "no instance setting")** — The PRD says Plane connects to any host exactly as entered, with no instance setting. This spec requires internal destinations to be approved by an instance administrator, in-app (FR-003). Otherwise any workspace admin could make the Plane server call internal services and read the first 2 KB of the answer via *Test connection*. Goal 1's intent ("no change request to infra") is kept: no environment variables, no restart. On Plane Cloud this costs nothing, since the PRD already requires self-managed providers to be publicly reachable.
2. **Credentials stay on the connection's host (PRD §7.3)** — Redirects and pagination links are followed only where the destination passes FR-003, and credentials are never sent to a different host (FR-004). SSO-proxy redirects on the same host still work.
3. **Personal connections are usable only by their owner (PRD FR-5, FR-6, §5.2)** — The PRD makes a member's personal connection available to every project lead. This spec lets only the owner browse and link through it (FR-013); otherwise any member who creates a project could browse a colleague's private repositories and act on the code host as them. The contractor use case still works: the contractor links the repository themselves.
4. **References resolve only within projects linked to the repository (PRD FR-11)** — The PRD resolves identifiers across the whole workspace. That would let anyone who can open a PR in any linked repository (on a public repository, anyone on the internet) change the state of, and — via the summary comment — read the title, state, priority and assignees of, any work item in the workspace. Monorepos are covered by linking the repository to each project it serves (FR-027).
5. **Events are scoped to the authenticating connection (PRD §7.2 step 3, §8 instance-wide `GitRepository`)** — The PRD routes an event to every project linked to the repository named in the payload, instance-wide. Since each self-managed/GitLab connection holds its own secret, a tenant could forge events for a repository linked by another tenant. FR-018, FR-020, FR-021 and FR-024 bind effects, visibility and de-duplication to the receiving connection. Whether repository records are physically shared is left to planning, provided these rules hold.
6. **Identity by verified account, not commit email (PRD §7.4 step 2)** — A commit's author email is whatever the committer typed. Matching it to a Plane user would let anyone with push access make changes in an admin's name. FR-035 credits a user only via a personal connection or an email the provider attests as verified for the acting account; FR-036 additionally requires that user to be allowed to edit the item. Expect a lower automatic-attribution rate than the PRD's "~90%" where accounts have no verified public email; the rest is credited to the Git Sync bot with the provider login shown.
7. **Git Sync bot has least privilege (PRD §7.4)** — The PRD makes the bot a project Admin in every linked project. Changing state does not need admin rights, so FR-038 grants the minimum role.
8. **Sync log masks secrets (PRD §12)** — The PRD logs outbound request headers verbatim, which would display tokens to every log reader and contradict Goal 6. FR-047 masks them; all other headers remain visible for proxy/rate-limit debugging.
9. **Public repositories (PRD §5.4)** — Summary comments on public repositories are opt-in per link (FR-041), and non-merge automation ignores accounts without write access (FR-033), so an outside contributor cannot enumerate a project's work items or shuffle its board by opening a PR. Fernhill's flow (contributor PR appears on SDK-88, comment explains it once enabled, maintainer merge closes it) still works.
10. **Linking requires verified repository rights (PRD §9 link body)** — FR-017; prevents linking repositories a connection does not control and posting comments on other people's PRs.

### Other assumptions

- Existing Plane roles apply unchanged: workspace Admin, project Admin / Member / Guest; a workspace admin must be a project member to administer its links.
- Personal connections are offered for github.com and gitlab.com via instance-configured OAuth applications; personal connections to self-managed providers are out of scope for v1.
- Automation mappings are stored per repository link; when several links for one project give different mappings for the same event, the oldest link's mapping wins.
- The default per-PR reference cap is 50 and may be tuned.
- CA bundles are limited to certificate material of a modest size (≤ 256 KB) and apply only to their own connection.
- Outside contributors and reviewers need no Plane account.
- Out of scope for v1: Bitbucket, Azure DevOps, Gitea; two-way issue sync; code browsing, diffs or review inside Plane; deployment tracking; removal of the legacy data (next release).
- Dependencies: provider availability and webhook delivery; the Plane GitHub App and OAuth applications registered by Plane (Cloud) or the instance administrator (self-managed); the existing work-item activity, notification, permission, encryption-at-rest and feature-flag capabilities; Plane Cloud's published egress addresses.
- Timeline: Cloud beta 2027-03-15, GA 2027-05-03, self-managed 1.16; design-partner review 2027-01-19.
