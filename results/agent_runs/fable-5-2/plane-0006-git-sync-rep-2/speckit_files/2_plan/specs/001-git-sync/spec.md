# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Git Sync — GitHub & GitLab Development Integration' (doc rev 7, 2026-12-07, Jira epic DEV-1460): connections to GitHub (github.com, GitHub Enterprise Server) and GitLab (gitlab.com, self-managed), personal connections, repository links, automatic linking of branches / pull requests / commits to work items in a Development panel, state automation, a PR summary comment, 'Create branch' and 'Open draft PR' actions, a sync log, and retirement of the legacy GitHub integration."

## Overview

Engineers work in GitHub and GitLab; the people who plan their work use Plane. Today the two meet through copy-paste, so work items go stale and cycle reporting is wrong. Git Sync connects a workspace to its code hosts so that branches, pull/merge requests (called "PRs" below) and commits that mention a work item appear on that item, move it through its states automatically, and give reviewers the item's context on the PR itself. It replaces the legacy one-way GitHub integration.

In scope for v1: GitHub (github.com and GitHub Enterprise Server) and GitLab (gitlab.com and self-managed).

Out of scope for v1: Bitbucket, Azure DevOps, Gitea; two-way issue sync between work items and code-host issues; code browsing, diffs or code review inside Plane; deployment/environment tracking.

Where this specification departs from the PRD, the departure and the reason are listed under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Workspace admin connects a code host (Priority: P1)

A workspace admin opens Settings → Integrations → Git Sync, chooses *Add connection*, picks a provider (GitHub on github.com, GitHub Enterprise Server, GitLab on gitlab.com, or self-managed GitLab), supplies what that provider needs (installing the Plane GitHub App; or a base URL plus app credentials / access token, and optionally a certificate bundle for an internal certificate authority), tests the connection, and saves it. Plane shows the connection's webhook address and its webhook secret once, and registers the webhook on the provider automatically when the credentials allow it.

**Why this priority**: Nothing else in Git Sync works without a connection, and "it takes weeks and an infrastructure change request" is the reason the legacy integration failed in the enterprise segment.

**Independent Test**: An admin connects each of the four provider variants against a test code host and sees the connection listed as healthy; a non-admin is refused. Delivers value on its own as a verified, listed connection.

**Acceptance Scenarios**:

1. **Given** a workspace admin and a self-managed GitLab reachable from Plane at an allowed address, **When** they enter the base URL and a group access token and run *Test connection*, **Then** they see, for each check, the HTTP status, elapsed time and the start of the response, and can tell a bad token from a proxy/SSO page or a wrong path.
2. **Given** a successful test, **When** the admin saves, **Then** the connection appears in the list with provider, account/org, base URL, who connected it and status, and the webhook address and secret are displayed; the secret is never displayed again.
3. **Given** a saved connection, **When** anyone views it through the UI or any API, **Then** no token, private key or webhook secret is returned.
4. **Given** a workspace member who is not a workspace admin, **When** they try to create, edit or delete a workspace connection, **Then** the request is refused.
5. **Given** a base URL that points at a loopback, link-local or cloud-metadata address, or at a private address the instance has not been told to trust, **When** the admin tests or saves the connection, **Then** Plane refuses, makes no request to that address, and explains what an instance admin must do to trust the host.
6. **Given** a github.com installation of the Plane GitHub App, **When** a user tries to attach that installation to a workspace, **Then** it is attached only if that user has just demonstrated, through GitHub, that they are entitled to manage that installation.
7. **Given** an existing connection, **When** an admin changes its base URL, **Then** they must re-enter the credentials; stored credentials are never sent to a host other than the one they were saved for.

---

### User Story 2 - Project lead links repositories to a project (Priority: P1)

A project admin opens Project settings → Git Sync → *Link repository*, picks a connection available to them, searches that connection's repositories, links one or more to the project, and later unlinks them if needed. The same repository can be linked to several projects (monorepo).

**Why this priority**: Links tell Plane which repositories speak for which projects; references, automation and write-back all depend on them.

**Independent Test**: A project admin links a repository and sees it listed under the project; a second project links the same repository; a project member without admin rights is refused.

**Acceptance Scenarios**:

1. **Given** a project admin and a workspace connection, **When** they search the repository browser and link a repository, **Then** the link is listed for the project with the connection it was made through.
2. **Given** a repository already linked to project WEB, **When** the admin of project API links the same repository, **Then** both links exist and events for the repository apply to both projects.
3. **Given** a link request naming a repository the chosen connection cannot actually access, or a connection belonging to another workspace, **When** it is submitted (UI, app API or public API), **Then** it is refused and no link is created.
4. **Given** a linked repository, **When** the project admin unlinks it, **Then** new events stop affecting that project and existing Development-panel entries remain as history.
5. **Given** a project member or guest who is not a project admin, **When** they try to create, change or remove a link, **Then** the request is refused.

---

### User Story 3 - Git activity shows up on the work item (Priority: P1)

An engineer mentions a work-item identifier such as `WEB-123` in a branch name, a PR title or description, or a commit message. Within seconds the branch, PR or commit appears in the **Development** panel of that work item, with title, author, state and CI status for PRs, and a link out to the code host.

**Why this priority**: This is the core value: the work item shows the real state of the code without anyone pasting links.

**Independent Test**: With one linked repository, push a branch, open a PR and push a commit that mention an identifier; each appears on the work item within 30 seconds and links to the provider.

**Acceptance Scenarios**:

1. **Given** a repository linked to project WEB, **When** a PR titled "Fix login redirect (web-123)" is opened, **Then** the PR appears on WEB-123's Development panel within 30 seconds with title, author, state and CI status.
2. **Given** a monorepo linked to projects WEB and API, **When** one PR mentions `WEB-123` and `API-7`, **Then** it appears on both work items.
3. **Given** a repository linked only to project WEB, **When** a PR mentions `SEC-4` from a project that has not linked the repository, **Then** nothing is recorded on SEC-4, SEC-4 is not changed, and nothing about SEC-4 is revealed on the code host.
4. **Given** a work item with more than 20 referencing commits, **When** the panel is opened, **Then** the 20 most recent commits are shown.
5. **Given** a user who cannot view a work item (including a guest restricted to their own items), **When** they request its Development data, **Then** it is refused exactly as the work item itself would be.
6. **Given** the same provider event delivered twice, **When** both are received, **Then** the panel shows a single entry.

---

### User Story 4 - Work items move through states automatically (Priority: P2)

A project admin maps code events to the project's states — *branch created*, *PR opened*, *PR ready for review*, *PR merged*, *PR closed without merge* — each optional. When those events happen for a referenced work item, the item moves to the mapped state. Closing keywords (`Fixes WEB-123`, `Closes…`, `Resolves…`) move the item to the *merged* state when the PR merges or when the commit lands on the default branch. The change is credited to the person who did the work when Plane can establish who that is with confidence, and otherwise to the workspace's *Git Sync* bot.

**Why this priority**: Removes the manual "move it to Done" step that makes burndowns wrong; depends on Stories 1–3.

**Independent Test**: Configure "PR opened → In Review" and "PR merged → Done" on a test project, open and merge a PR mentioning an item, and verify the two state changes and their activity entries.

**Acceptance Scenarios**:

1. **Given** "PR opened → In Review" on project WEB, **When** a repository collaborator opens a PR mentioning WEB-123, **Then** WEB-123 moves to In Review and the activity entry names the actor, the origin (Git Sync) and links to the PR.
2. **Given** "PR merged → Done" and a PR whose description says `Closes SDK-88`, **When** a maintainer merges it, **Then** SDK-88 moves to Done, even if the PR was opened from a fork by an outside contributor.
3. **Given** a work item already in a Completed-group state, **When** a later "PR opened" event references it, **Then** the item is not moved.
4. **Given** a re-delivered or replayed event, **When** it is processed, **Then** no additional state change or duplicate activity entry is produced.
5. **Given** the person who merged is linked to a Plane user by a personal connection (same code host, same account) and that user can edit the item, **When** automation runs, **Then** that user is shown as the actor.
6. **Given** a commit whose author email was simply typed to match a Plane member's email, with no account-level proof, **When** automation runs, **Then** that member is **not** made the actor; the Git Sync bot is, and the commit's stated author is shown only as descriptive text.
7. **Given** an outside contributor with no write access to the repository, **When** they open or close PRs mentioning work items, **Then** the PRs appear on the Development panel but pre-merge automation does not move the items.
8. **Given** a mapping that names a state from another project, **When** the admin saves it, **Then** it is refused.

---

### User Story 5 - Reviewers see work-item context on the PR (Priority: P2)

For every PR that references at least one work item, Plane posts a single summary comment on the PR and keeps it up to date as the PR's references change and as the referenced items change state. Reviewers see what the change is for without leaving the code host. Workspace admins can turn the comment off for the workspace.

**Why this priority**: A top ask from design partners, but valuable only once references work.

**Independent Test**: Open a PR referencing two items on a private test repository; one comment appears listing both; edit the PR and change an item's state; the same comment updates in place.

**Acceptance Scenarios**:

1. **Given** a private repository linked to project WEB, **When** a PR mentions WEB-123, **Then** exactly one Plane comment appears showing identifier, title, state, priority, assignee names and a link to the item.
2. **Given** an existing summary comment, **When** the PR description is edited to add WEB-124 or WEB-123 changes state, **Then** the same comment is edited within the batching window rather than a new one posted.
3. **Given** a public repository whose link has not been opted in to full details, **When** a PR mentions SDK-88, **Then** the comment shows only the identifier and a link to the item in Plane.
4. **Given** a PR that mentions identifiers from projects that have not linked the repository, **When** the comment is rendered, **Then** those items are absent from it.
5. **Given** the workspace has the summary comment switched off, **When** PRs reference items, **Then** no comment is posted or edited.
6. **Given** a work-item title containing code-host markup or user mentions, **When** it is rendered in the comment, **Then** it appears as inert text and notifies nobody.

---

### User Story 6 - Create a branch or draft PR from a work item (Priority: P3)

From a work item, a member who can edit it clicks *Create branch* and gets a branch named `<identifier>-<slugified-title>` created from the default branch of a linked repository; *Open draft PR* opens a draft PR from that branch with the identifier in the title.

**Why this priority**: A convenience that reinforces the naming convention; the integration is useful without it.

**Independent Test**: On an item in a project with one linked repository, click *Create branch* and confirm the branch exists on the provider and appears in the Development panel; then *Open draft PR*.

**Acceptance Scenarios**:

1. **Given** WEB-123 "Fix login redirect" and one linked repository, **When** an editor clicks *Create branch*, **Then** `web-123-fix-login-redirect` is created from the default branch and shown in the panel.
2. **Given** a project with several linked repositories, **When** the user starts either action, **Then** they choose the repository first.
3. **Given** a user who can view but not edit the item, **When** they attempt either action, **Then** it is refused.
4. **Given** a branch of that name already exists or the provider rejects the request, **When** the action runs, **Then** the user gets a clear message and nothing is partially created.
5. **Given** a title with characters that are not valid in a branch name, or a very long title, **When** the branch name is generated, **Then** it is a valid, length-limited branch name.

---

### User Story 7 - Member adds a personal connection (Priority: P3)

Any workspace member connects their own GitHub or GitLab account from Profile → Connections by authorizing Plane on the code host. Plane then knows which code-host account is theirs and credits their Git activity to them. The owner may additionally choose to share the connection with the workspace so that project admins can link repositories that are reachable only through that account.

**Why this priority**: Improves attribution accuracy and unlocks hard-to-reach repositories, but most engineers never connect an account, so the feature must work without it.

**Independent Test**: A member connects an account, merges a PR, and is shown as the actor of the resulting state change; another member cannot see or use that connection's repositories until the owner shares it.

**Acceptance Scenarios**:

1. **Given** a signed-in member, **When** they complete authorization on the code host, **Then** a personal connection appears in their profile showing the code-host account.
2. **Given** an authorization response that was not started from the same signed-in session, or is replayed or expired, **When** it reaches Plane, **Then** no connection is created.
3. **Given** a personal connection that its owner has not shared, **When** another member (including a project or workspace admin) tries to browse its repositories or link through it, **Then** it is refused.
4. **Given** an owner who shares their connection after seeing what sharing permits, **When** a project admin links a repository through it, **Then** the link works and shows whose connection it uses.
5. **Given** a member who leaves or is removed from the workspace, **When** that takes effect, **Then** their personal connection is revoked, its credentials are erased and any links through it are flagged as needing a new connection.
6. **Given** a code-host account already connected by one member of a workspace, **When** another member of that workspace tries to connect the same account, **Then** it is refused.

---

### User Story 8 - Admin diagnoses problems with the sync log (Priority: P3)

A workspace admin opens Settings → Integrations → Git Sync → Log to see every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound call to the provider (method, address, request and response headers, status, duration, start of the response body), and can replay a delivery. Project admins see the outcome of deliveries for the repositories linked to their project.

**Why this priority**: Essential for supportability with proxies and rate limits, but not part of the happy path.

**Independent Test**: Trigger a failing delivery, find it in the log with its error, fix the cause, replay it, and see it succeed.

**Acceptance Scenarios**:

1. **Given** a processed delivery, **When** a workspace admin opens the log, **Then** they see its type, id, repository, result, any error and its payload.
2. **Given** an outbound provider call, **When** it is shown in the log, **Then** credential-bearing header values and any credentials in the address or body appear redacted, and no stored record contains them.
3. **Given** a failed delivery, **When** a workspace admin replays it, **Then** it is processed again under the connection it originally arrived on and against the links that exist now, without duplicating state changes.
4. **Given** a project admin who is not a workspace admin, **When** they open the log, **Then** they see only entries for their project's links, without payloads or outbound call details.
5. **Given** a log entry older than 30 days, **When** retention runs, **Then** the entry and its stored payload are removed.

---

### User Story 9 - Legacy GitHub integration is migrated (Priority: P3)

A workspace still using the legacy GitHub integration opens the Git Sync settings page as an admin. Its legacy repositories and project associations are carried over to Git Sync connections and links; the old page shows a read-only banner until the legacy data is removed in a later release.

**Why this priority**: Required to retire the old models safely, but affects a bounded set of workspaces (214).

**Independent Test**: On a workspace seeded with legacy data, an admin opens the settings page and finds equivalent connections and links; running it again changes nothing.

**Acceptance Scenarios**:

1. **Given** a workspace with legacy repository syncs, **When** a workspace admin first opens Git Sync settings, **Then** each legacy repository/project association exists as a Git Sync link with a connection.
2. **Given** migration has already run, **When** the page is opened again or by two admins at once, **Then** nothing is duplicated.
3. **Given** a legacy credential that no longer works, **When** migration runs, **Then** the connection is created in a "needs re-authorization" status rather than dropped.
4. **Given** a non-admin member, **When** they open the page, **Then** migration is not triggered.

---

### Edge Cases

- **Forged or misdirected events**: a delivery with a missing or wrong signature/token, or for an unknown connection, is rejected with the same response in both cases and changes nothing. A correctly signed delivery on one connection that names a repository linked through a different connection or workspace affects only the first connection's own links.
- **Delivery-id collisions**: two connections that happen to (or are made to) send the same delivery id do not suppress each other.
- **Oversized or malformed payloads, bursts**: rejected or rate-limited without affecting other connections; the provider gets a prompt response either way.
- **References to things that do not exist**: unknown project identifiers, sequences that do not exist, deleted or archived work items — ignored silently, with no signal visible on the code host.
- **Very many references**: a PR or commit that lists hundreds of identifiers is capped (see FR-021) so it cannot flood panels, activity or the summary comment.
- **Redirects and pagination**: a provider response that redirects or points its "next page" to a different host, or to an address that is not allowed, is not followed and credentials are not sent there.
- **Provider unavailable / rate-limited**: calls are retried with back-off; the connection shows a degraded status; events are not lost and are processed when the provider recovers.
- **Credentials revoked or expired**: the connection moves to "needs re-authorization", listings show whom to ask, and actions fail with a clear message.
- **Repository renamed, transferred, made public or deleted**: links follow renames; a visibility change to public takes effect for the summary comment's level of detail on the next update; a deleted repository's link is flagged.
- **Force-pushes and deleted branches**: panel entries reflect the latest known state; history entries for merged PRs remain.
- **State mapping points to a deleted state**: that mapping is skipped and flagged to the project admin.
- **Unlink and relink**: history from before the unlink stays; no events from the unlinked period are back-filled.
- **Connection deleted**: its credentials are erased immediately, its webhook stops being accepted, and its links are flagged; panel history remains.
- **Feature flag off for a workspace**: no Git Sync UI or API is available and inbound events for that workspace are not processed.
- **Publicly published project views**: Development data never appears there.

## Requirements *(mandatory)*

Requirement numbers are this specification's own; the PRD's requirement or section is given in brackets where one exists.

### Functional Requirements

#### Connections

- **FR-001** [PRD FR-1]: Workspace admins MUST be able to create workspace connections to: GitHub on github.com (via the Plane GitHub App), GitHub Enterprise Server (via an app the customer registers there, by entering its ID, private key and webhook secret), and GitLab on gitlab.com or self-managed (with a group or personal access token).
- **FR-002** [PRD §10]: Only workspace admins MUST be able to create, edit or delete workspace connections.
- **FR-003** [PRD FR-2]: For GitHub Enterprise Server and self-managed GitLab, the admin MUST be able to enter a base URL with any host name and port, and optionally upload a certificate bundle used only for that connection. The bundle MUST be validated as certificates and size-limited; certificate verification MUST never be switched off.
- **FR-004** [PRD FR-2, Goal 1 — modified, see D1]: Every outbound request Git Sync makes (testing, browsing, write-back, webhook registration, redirects, next-page links) MUST go only to destinations permitted by the instance's outbound-destination policy, checked against the address actually connected to:
  - Loopback, link-local and cloud-metadata addresses MUST always be refused.
  - Other private or internal addresses MUST be refused unless an instance admin has trusted that host or network, which they MUST be able to do from the instance admin settings without changing the Plane host's configuration or restarting it.
  - On Plane Cloud, private and internal destinations MUST always be refused.
  - When a destination is refused, the admin MUST be told why and what to do.
- **FR-005** [PRD FR-2 — modified, see D2]: Plain-HTTP base URLs MUST be accepted only after the admin acknowledges a warning that credentials and data will travel unencrypted, and such connections MUST be visibly marked in connection listings.
- **FR-006** [PRD FR-3]: *Test connection* MUST call the provider's version and group/installation checks and show, per call, the HTTP status, elapsed time and at most the first 2 KB of the response. It MUST be subject to FR-004, MUST NOT echo any credential, and MUST be rate-limited per user.
- **FR-007** [PRD FR-4]: Each GitHub Enterprise Server and GitLab connection MUST get its own webhook address and a generated, high-entropy webhook secret that is displayed exactly once. github.com events MUST arrive at one shared address for the Plane GitHub App.
- **FR-008** [PRD 5.1]: After saving, Plane MUST try to register the webhook on the provider when the credentials allow it, and otherwise show the admin how to add it manually.
- **FR-009** [PRD Goal 6]: Tokens, private keys, refresh tokens and webhook secrets MUST be stored encrypted and MUST NOT be returned by any UI, API, export, log or error message after they are saved (the one-time webhook-secret display in FR-007 excepted).
- **FR-010**: Changing a connection's base URL MUST require the credentials to be entered again; stored credentials MUST only ever be sent to the host they were saved for.
- **FR-011**: Attaching a github.com installation to a workspace MUST require proof, obtained from GitHub during the flow, that the connecting user is entitled to manage that installation; an installation identifier supplied by the browser alone MUST NOT be trusted.
- **FR-012** [PRD FR-6]: Connections MUST be listed in workspace settings and in the *Link repository* picker with provider, account/org, base URL, "connected by" and status. The listing MUST be available to workspace members (not guests) and MUST show a member only the connections they are able to use, plus their own.
- **FR-013**: Deleting a connection MUST erase its credentials and webhook secret immediately, stop its webhook address from accepting events, attempt to remove the webhook on the provider, and flag its links as needing a new connection.

#### Personal connections

- **FR-014** [PRD FR-5]: Any workspace member MUST be able to connect their own GitHub or GitLab account from their profile by authorizing Plane on the code host, and to disconnect it at any time.
- **FR-015**: The authorization flow MUST be bound to the signed-in session that started it, single-use and time-limited, and MUST only return the user to fixed locations inside Plane.
- **FR-016** [PRD FR-5 — modified, see D3]: A personal connection MUST by default be used only to identify its owner's Git activity. Its repositories MUST be browsable and linkable by other people only after the owner explicitly shares it with the workspace, having been shown what sharing permits (others can list the repositories the account can see, link them, and cause branches, PRs and comments to be created under the owner's code-host identity). The owner MUST be able to withdraw sharing at any time.
- **FR-017** [PRD §9, §10 — modified, see D3]: Only the owner MUST be able to edit, test or share a personal connection. Workspace admins MUST be able to remove a personal connection from the workspace but not to edit, test or use it.
- **FR-018**: A code-host account (identified by host and account) MUST be connected to at most one member per workspace.
- **FR-019**: When a member leaves, is removed from or is deactivated in a workspace, their personal connection for that workspace MUST be revoked and treated as deleted (FR-013).

#### Repository links

- **FR-020** [PRD FR-7, FR-8, FR-9, §10]: Project admins MUST be able to link repositories to their project by choosing a connection they may use and a repository from its searchable repository browser, and to unlink them. A repository MAY be linked to any number of projects. Unlinking MUST stop new events from affecting that project and MUST keep existing Development entries.
- **FR-021**: When a link is created by any route (UI, app API, public API), Plane MUST verify server-side that the connection belongs to the same workspace, that the requester may use it (FR-016), and that the repository is currently accessible through that connection. The repository browser MUST be available only to project admins for connections they may use.
- **FR-022** [PRD §9]: The public API MUST offer read access to a work item's Development data and list/create for repository links, with exactly the same permission and validation rules as the app.

#### Event intake

- **FR-023** [PRD §7.2]: Every inbound event MUST be authenticated before anything is stored or processed: github.com events with the Plane GitHub App's secret, per-connection events with that connection's secret, using comparisons that do not leak timing. Unknown connection and bad secret MUST produce the same refusal.
- **FR-024** [PRD §7.2 — modified, see D4]: An authenticated event MUST affect only repository links made through the connection (or, for github.com, the installation) that authenticated it, and only a repository on that connection's own code host. Repository identity claimed inside the event body MUST NOT be able to select links, data or work items belonging to another connection or workspace.
- **FR-025** [PRD §8 — modified, see D4]: No workspace MUST be able to read, alter or influence another workspace's Git Sync data. Git activity shown in a workspace MUST come only from events authenticated for that workspace's connections or from calls made with them.
- **FR-026** [PRD §7.2]: Deliveries MUST be acknowledged within 1 second and processed asynchronously. Duplicates MUST be detected by the provider's delivery id within the scope of the connection/installation they arrived on.
- **FR-027**: Inbound endpoints MUST enforce a payload size limit and rate limits per connection so one connection cannot degrade others.

#### References and the Development panel

- **FR-028** [PRD FR-10]: Plane MUST recognize work-item identifiers (`<PROJECT_IDENTIFIER>-<sequence>`, case-insensitive, on word boundaries) in branch names, PR titles and descriptions, and commit messages.
- **FR-029** [PRD FR-11 — modified, see D5]: An identifier MUST resolve only to a work item in a project that has linked the repository the event came from. Mentions of items in other projects MUST have no effect in Plane and produce no output on the code host. Cross-project references are supported by linking the repository to each project concerned (FR-020).
- **FR-030**: At most 50 distinct work items MUST be linked from a single PR or commit; further mentions are ignored and the truncation is recorded in the sync log.
- **FR-031** [PRD FR-12]: A work item's Development panel MUST list its linked branches, its PRs (title, author, state, CI status) and its 20 most recent commits, each linking out to the provider. Draft PRs MUST be shown and labelled as drafts.
- **FR-032** [PRD §10]: Development data MUST be visible to exactly the people who can view the work item, including the rule that restricts guests to their own items, and MUST NOT appear on publicly published views.
- **FR-033**: Text and links that originate on the code host (titles, branch names, author names, URLs) MUST be treated as untrusted: shown as plain text, with outbound links limited to web addresses on the connection's own code host.
- **FR-034** [PRD Goal 2]: A reference MUST appear on the work item within 30 seconds of the provider event under normal conditions.

#### State automation

- **FR-035** [PRD FR-13]: Per project, admins MUST be able to map each of *branch created*, *PR opened*, *PR ready for review*, *PR merged* and *PR closed without merge* to a state of that same project; each mapping is optional. Mappings naming a state of another project MUST be refused. Workspace admins MUST be able to set default mappings applied to new links.
- **FR-036** [PRD FR-14]: Closing keywords (close/closes/closed, fix/fixes/fixed, resolve/resolves/resolved, followed by an identifier) in a PR title or description MUST move the item to the project's *merged* state when the PR merges; in a commit message they MUST do so when the commit reaches the repository's default branch.
- **FR-037** [PRD FR-16]: Automation MUST never move an item out of a Completed-group state and MUST produce no additional change when an event is re-delivered or replayed.
- **FR-038** (see D6): Automation triggered before merge (*branch created*, *PR opened*, *PR ready for review*, *PR closed without merge*) MUST apply only when the code host reports that the acting account has write access to the repository. Merge-time and default-branch-push automation applies regardless of who authored the PR or commit.
- **FR-039** [PRD FR-15, §7.4 — modified, see D7]: Each automated change MUST be credited to a Plane user only when the identity is established by one of, in order:
  1. a personal connection whose code host and account match the account that performed the action (PR author, merger, pusher);
  2. a verified email address that the code host itself attests for that acting account and that equals the verified email of a workspace member — available only on connections where the code host verifies email ownership, or where the workspace admin has explicitly chosen to trust that connection's emails.

  Free-text author/committer details inside a commit MUST never by themselves make a Plane user the actor.
- **FR-040**: A matched user MUST be made the actor only if they are an active member of the item's project who could make that state change themselves. Otherwise, and whenever no user is matched, the change MUST be made by the workspace's Git Sync bot, with the code-host account name shown as descriptive text.
- **FR-041** [PRD §7.4 — modified, see D8]: The Git Sync bot MUST be one per workspace, clearly identified as a bot, unable to sign in or hold API tokens, not counted as a paid seat, and present in a project only while it has a linked repository, with no more access than is needed to change work-item states there.
- **FR-042** [PRD §12]: Activity entries for automated changes MUST state that they came from Git Sync and link to the PR or commit, and MUST feed notifications and analytics like any other state change.

#### PR summary comment

- **FR-043** [PRD FR-17, FR-18]: For each PR that references at least one resolvable work item (FR-029), Plane MUST maintain exactly one comment on the PR, posted through the connection the repository is linked through, and edit it in place when the PR's title/description changes or a referenced item changes state. Updates MUST be batched per PR within 5 seconds and skipped when nothing has changed.
- **FR-044** [PRD FR-17 — modified, see D9]: On repositories the code host reports as private or internal, the comment MUST show for each item: identifier, title, state, priority, assignee display names and a link to the item. On public repositories (or when visibility is unknown) it MUST show only the identifier and the link, unless a project admin has explicitly opted that link in to full details after being warned that they will be publicly visible. Email addresses MUST never be included.
- **FR-045**: Work-item content placed in the comment MUST be neutralized so it cannot inject markup, links or user mentions on the code host.
- **FR-046** [PRD FR-19]: Workspace admins MUST be able to switch the summary comment off for the workspace (default on). When a repository is linked to several projects, a comment lists items only from those projects.
- **FR-047**: When more than 10 items are listed the comment MUST be collapsed by default.

#### Actions from Plane

- **FR-048** [PRD FR-20, FR-21]: Users who can edit a work item MUST be able to create a branch named `<identifier>-<slugified-title>` (valid characters only, length-limited) from the default branch of a repository linked to the item's project, and to open a draft PR from the item's branch with the identifier in the title. With several linked repositories, the user chooses one.
- **FR-049** [PRD FR-22]: Both actions MUST be performed through the connection the link was created with and MUST be available through a personal connection only while its owner is sharing it (FR-016). They MUST be rate-limited per user and recorded in the sync log with the requesting user.

#### Sync log

- **FR-050** [PRD §12]: Plane MUST keep a sync log, retained for 30 days, of every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound provider call (method, address, request headers, response status, response headers, duration, first 2 KB of the response body). Stored payloads MUST follow the same 30-day retention.
- **FR-051** [PRD §12 — modified, see D10]: Before a log entry is stored, credential material MUST be removed: authorization and token headers, cookies, proxy credentials, credentials embedded in addresses, and the bodies of calls that issue or exchange tokens. Header names MUST remain visible so that proxy rewriting can still be diagnosed.
- **FR-052** [PRD §10 — modified, see D10]: Workspace admins MUST see the whole log for their workspace. Project admins MUST see, for links of their own projects, each delivery's type, time, repository, result and error — not payloads or outbound call details.
- **FR-053** [PRD §7.2]: Workspace admins MUST be able to replay a stored delivery. A replay MUST be processed under the connection it originally arrived on, against current links, with FR-037 applying.
- **FR-054** [PRD §12]: Operational error logs MUST identify the connection and MUST NOT contain payloads or credentials.

#### Rollout, configuration and migration

- **FR-055** [PRD §11]: Git Sync MUST be controlled by a workspace-level feature flag enforced on the server for every Git Sync screen, API and inbound event; self-managed releases ship with it on.
- **FR-056** [PRD §11]: Instance admins MUST be able to configure, in instance settings, the github.com app and the sign-in applications used for personal connections, and the trusted private Git hosts of FR-004. These values are credentials under FR-009.
- **FR-057** [PRD §11]: Outbound provider calls MUST be limited to 50 per second per connection, with retry and back-off when the provider signals overload.
- **FR-058** [PRD Goal 7, §8, §11]: When a workspace admin first opens the Git Sync settings page, the workspace's legacy GitHub integration data MUST be migrated to connections and links, exactly once, with no loss of repository/project associations; unusable legacy credentials produce a connection needing re-authorization. The legacy page MUST show a read-only banner until the legacy data is removed in a later release.
- **FR-059** [PRD §12]: Plane MUST measure: connections per workspace, linked repositories, share of PRs with a reference, automated transitions per week, event-to-panel latency, and summary-comment edits per PR.

### Key Entities *(include if feature involves data)*

- **Connection**: A workspace's authorized relationship with one code-host account, organization or installation. Has a provider, a kind (workspace or personal), an owner (personal only), a base URL, the account it represents, a sharing setting (personal only), a status, secret credentials and a webhook secret that can be written but never read back, and an optional certificate bundle.
- **Repository**: A repository on a code host as seen by a workspace: its host, the provider's identifier, path, default branch, visibility as reported by the provider, and web address.
- **Repository Link**: The association of a repository with a project, made through a specific connection, carrying that project's automation mappings and summary-comment detail setting, and who created it.
- **Branch / Pull Request / Commit**: Git activity recorded for a repository: provider identifiers, title or message, author as stated by the code host, state, CI status and web address.
- **Work-Item Reference**: The fact that a branch, PR or commit mentions a work item, where it was mentioned (branch name, title, description, commit message) and whether a closing keyword was used.
- **PR Summary Comment**: Plane's single comment on a PR: which PR, which connection posted it, and what was last rendered.
- **Event Delivery**: An authenticated inbound event: the connection or installation it arrived on, the provider's delivery id, type, payload, processing status and error.
- **Sync Log Entry**: A record of an inbound delivery or an outbound provider call, with credentials removed, kept for 30 days.
- **Git Sync Bot**: The per-workspace non-human actor used when no person can be credited.
- **Legacy integration records**: The existing GitHub repository / repository-sync / issue-sync data, read once for migration and later removed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can connect a cloud or self-managed code host, from opening the settings page to a healthy listed connection, in under 10 minutes; for hosts on a private network the only extra step is a one-time approval of the host by the instance admin in the admin settings, with no change to the Plane host's configuration.
- **SC-002**: Branches, PRs and commits that mention a work item appear on it within 5 seconds for half of events and within 30 seconds for 95% of events.
- **SC-003**: At least 95% of automated state changes triggered by people who have a matching personal connection or attested verified email are credited to the right person; 0% are credited to a person on the basis of unverified commit metadata.
- **SC-004**: For 100% of PRs with at least one resolvable reference in workspaces with the comment enabled, exactly one summary comment exists and reflects current item state within 1 minute of a change.
- **SC-005**: A member can create a branch or a draft PR from a work item with a single click when one repository is linked (one extra choice when several are).
- **SC-006**: In a review of every Git Sync screen, API response, export, log and sync-log entry, no stored credential or webhook secret is retrievable after it is saved.
- **SC-007**: In testing, no event, link request or connection setting submitted from one workspace changes or reveals work items, Git activity or connections of another workspace, and no reference from a repository changes or reveals items in a project that has not linked it.
- **SC-008**: All 214 workspaces using the legacy integration keep 100% of their repository/project associations after migration.
- **SC-009**: Support tickets about the code-host integration fall by at least 50% within two quarters of general availability (baseline: 318 in the two quarters before).
- **SC-010**: Re-delivering or replaying any event produces zero duplicate panel entries, state changes or activity entries.

## Assumptions

### Decisions on the PRD's open questions

- **PR closed without merge**: there is no built-in default; the item is left where it is unless the project admin maps this event to a state. Plane does not try to restore the "previous" state.
- **Draft PRs**: shown in the Development panel and labelled as drafts. A per-project "hide drafts" option is deferred.
- **Branch-name templates**: not in v1; the fixed `<identifier>-<slugified-title>` format is used.
- **Commit retention after a repository is unlinked from all projects**: commits that are referenced by a work item are kept as history; other Git activity for a repository with no remaining links is removed after 90 days.
- **Collapsible summary comment**: yes, collapsed by default above 10 items (FR-047).

### Decisions that depart from the PRD

Nobody was available to confirm these; each keeps the PRD's goal while closing a gap the PRD's wording would open. They should be reviewed with the PM and eng lead before planning.

- **D1 — Base URLs are not reachable "exactly as entered" without limits (PRD FR-2, Goal 1, §11).** The repository already refuses outbound calls to private and internal addresses and today lifts that only through host environment variables — the very friction Halvorsen described. Letting any workspace admin point Plane at any address, combined with *Test connection* echoing the response, would let them read internal services (on Plane Cloud, the platform's own). Decision: keep the protection; replace the environment-variable step with a trusted-hosts list in instance admin settings (a UI action by the instance admin, no host change or restart); never allow loopback, link-local or metadata addresses; never allow private destinations on Plane Cloud. This contradicts the PRD's "no instance setting is needed" for private-network hosts only; public self-managed hosts need none. The same policy applies to redirects and next-page links, which are followed only on the connection's own host.
- **D2 — Plain HTTP needs an explicit acknowledgement** (PRD FR-2), because tokens would travel unencrypted.
- **D3 — Personal connections are private until their owner shares them (PRD FR-5, FR-6, 5.2, §9).** As written, any member who creates a project becomes a project admin and could then list a colleague's private repositories, link them, and create branches, PRs and comments under that colleague's code-host identity, without their knowledge. Decision: attribution-only by default; owner-initiated, revocable sharing enables the "repository only reachable through an individual's account" case. Workspace admins may remove but not edit, test or use someone else's personal connection.
- **D4 — Events act only within the connection that authenticated them, and workspaces are isolated (PRD §7.2 step 3, §8).** The PRD selects the repository from fields in the event body and applies the event to every link of an instance-wide repository record. Anyone can create a workspace and a connection with a secret they know, so they could send correctly signed events naming another customer's repository and move that customer's work items or plant entries on them. Decision: isolation is a hard requirement (FR-024, FR-025); avoiding duplicate storage of popular repositories is an optimization the plan may pursue only if isolation holds. Delivery de-duplication is likewise per connection.
- **D5 — Identifiers resolve only to projects that linked the repository (PRD FR-11).** Workspace-wide resolution would let anyone able to open a PR or push a commit to any linked repository — including anonymous contributors to a public repository — change the state of items in projects that never opted in, and have Plane publish those items' titles, states and assignees in the PR comment, allowing a workspace's private work items to be enumerated from outside. Decision: each project opts in by linking the repository; Brightloom's monorepo is covered by linking it to all four projects. If workspace-wide display is still wanted, it should be a later, explicit workspace-admin option limited to showing entries in Plane (no automation, no comment).
- **D6 — Pre-merge automation requires write access to the repository (PRD FR-13, 5.4).** Otherwise outside contributors to a public repository could move any item of a linked project by opening and closing PRs. Fernhill's requirement — contributor PRs appear on the item and close it on merge — is unaffected, since merging is done by a maintainer.
- **D7 — Attribution uses authenticated identity, not typed-in emails (PRD §7.4 step 2).** A commit's author email is whatever the committer typed; matching it to a Plane user would let anyone with push access make state changes appear to come from, and notify as, any colleague. Decision: match on the code-host account that performed the action, via personal connection or an email the code host attests as verified for that account; a matched user becomes the actor only if they could make the change themselves; otherwise the bot acts and the stated author is shown as text. Engineers still need no setup on hosts that verify emails (github.com, gitlab.com) and on self-managed hosts whose emails the workspace admin has chosen to trust. Coverage may be somewhat below the PRD's expectation for commit-only workflows.
- **D8 — The Git Sync bot is not a project admin (PRD §7.4).** Changing a work item's state does not need admin rights; the bot gets only what state changes require, cannot sign in, and is removed from a project when its last link is removed.
- **D9 — Summary-comment detail depends on repository visibility (PRD FR-17).** On a public repository the comment is world-readable; identifier and link are the default there, with full details an informed per-link opt-in by the project admin (Fernhill can enable it for its SDK). Assignees are shown by display name only.
- **D10 — The sync log never stores credentials and limits who sees raw traffic (PRD §12, §10).** Recording outbound request headers verbatim would store access tokens in a log readable in the UI, contradicting the PRD's own Goal 6. Decision: header names stay, secret values are redacted before storage; token-issuing responses are not stored. Project admins see delivery outcomes for their links; payloads and outbound call details are for workspace admins.

### Other assumptions

- Existing Plane roles and work-item visibility rules are reused unchanged; "can edit the item" and "can view the item" mean what they mean elsewhere in Plane.
- "Workspace member" in connection listings excludes workspace guests.
- github.com and gitlab.com verify email ownership; GitHub Enterprise Server and self-managed GitLab are treated as not verifying it unless the workspace admin marks the connection's emails as trusted.
- CI status is whatever the provider reports for the PR's latest commit.
- The summary comment's link to a work item requires the reader to sign in to Plane; no content is exposed through the link itself.
- Self-managed code hosts connected from Plane Cloud are publicly reachable from Plane Cloud's published egress addresses.
- Rollout follows the PRD: Cloud beta 2027-03-15 behind the workspace flag, general availability 2027-05-03, self-managed 1.16 on by default; legacy data is removed in 1.17.
- Existing platform capabilities — encrypted secret storage, background processing, activity/notification pipeline, the outbound-request safety layer, feature flags and instance settings — are available and reused.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so no constitution principles constrain this specification.
