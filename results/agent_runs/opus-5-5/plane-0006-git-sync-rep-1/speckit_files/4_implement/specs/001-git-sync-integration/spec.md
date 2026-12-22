# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync-integration`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Git Sync — GitHub & GitLab Development Integration' (rev 7, 2026-12-07, Jira epic DEV-1460): connections to GitHub (github.com App, GitHub Enterprise Server) and GitLab (gitlab.com, self-managed) made by workspace admins plus personal connections; repository links per project (one repository → many projects); automatic linking of branches, PRs/MRs and commits that mention work-item identifiers into a Development panel; per-project state automation and closing keywords; a PR summary comment kept up to date; Create branch / Open draft PR from a work item; a sync log; migration of the legacy GitHub integration."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Workspace admin connects a code host (Priority: P1)

A workspace admin opens Settings → Integrations → Git Sync and adds a connection to GitHub (github.com through Plane's GitHub App, or GitHub Enterprise Server through an App the customer registered) or GitLab (gitlab.com or self-managed, with a group or personal access token). For self-managed hosts the admin enters the base URL and may upload a CA bundle for internal certificates. *Test connection* shows, for each check, the status, elapsed time and a short diagnostic excerpt so a wrong token can be told apart from a proxy or SSO page. On save, Plane shows the connection's webhook URL and webhook secret (secret shown once) and registers the webhook automatically when the credentials allow it.

**Why this priority**: Nothing else in Git Sync works without a connection. It is also where the two biggest risks of the feature sit: Plane making outbound calls to admin-supplied addresses, and Plane holding code-host credentials.

**Independent Test**: An admin connects a self-managed GitLab test instance on a private network, runs *Test connection*, saves, and sees the connection listed with status "connected" and the webhook URL. Re-opening the connection, calling any API or reading the sync log never shows the token or secret again.

**Acceptance Scenarios**:

1. **Given** a workspace admin with a valid GitLab group token for `https://git.halvorsen.local`, **When** they enter the base URL and token and click *Test connection*, **Then** Plane runs the version and group checks and shows each check's status, elapsed time and a diagnostic excerpt of at most 2 KB, without anyone changing the Plane host's configuration.
2. **Given** a saved connection, **When** any user (including the admin who created it) opens it in the UI or fetches it through any API, **Then** the token, private key, refresh token and webhook secret are never returned; only whether each credential is set, and when it was last changed.
3. **Given** a base URL that resolves to a forbidden address (see FR-006, e.g. a cloud metadata address, loopback, or Plane's own internal services), **When** the admin tests or saves the connection, **Then** Plane refuses to connect and explains that the address is not allowed, without showing any content from that address.
4. **Given** a self-managed host whose `/api` path redirects, **When** Plane follows the redirect, **Then** each hop is re-checked against the same address rules, and credentials are only sent to the origin of the configured base URL.
5. **Given** a workspace member who is not a workspace admin, **When** they try to create, edit, test or remove a workspace connection, **Then** they are refused.

---

### User Story 2 - Project lead links repositories and sets automation (Priority: P1)

A project admin opens Project settings → Git Sync → *Link repository*, chooses one of the workspace's connections and picks a repository from that connection's repository browser. They configure optional state mappings for the project: *branch created*, *PR opened*, *PR ready for review*, *PR merged*, *PR closed without merge*. The same repository can be linked to several projects (a monorepo serving `WEB`, `API`, `MOB`, `INFRA`).

**Why this priority**: Repository links decide which code-host events reach which projects; without them nothing appears on work items.

**Independent Test**: Link one repository to two projects with different mappings; an event in that repository is processed for both projects with each project's own mappings.

**Acceptance Scenarios**:

1. **Given** a project admin and a workspace connection, **When** they search the connection's repository browser and link a repository, **Then** the link appears in project settings with the connection it was linked through.
2. **Given** a repository that the chosen connection cannot access, **When** someone submits a link for it (for example through the API with a guessed repository id), **Then** the link is refused.
3. **Given** a repository linked to four projects, **When** a PR event arrives for it, **Then** it is processed for each of the four projects.
4. **Given** a linked repository, **When** the project admin unlinks it, **Then** new events no longer affect that project and existing Development-panel entries remain as history.
5. **Given** a project member who is not a project admin, **When** they try to link, edit or unlink a repository, **Then** they are refused.

---

### User Story 3 - Work items show their branches, PRs and commits (Priority: P1)

An engineer pushes a branch `web-123-fix-login-redirect` and opens a PR titled "Fix login redirect (WEB-123)". Within seconds, the work item's Development panel lists the branch, the PR (title, author, state, CI status) and recent commits, each linking out to the code host.

**Why this priority**: This is the core value: no more pasting PR links into work items.

**Independent Test**: With a linked repository, send branch, PR and push events mentioning `WEB-123` in different places (branch name, title, description, commit message, any letter case) and check that the Development panel shows them, and that people who cannot see `WEB-123` see nothing.

**Acceptance Scenarios**:

1. **Given** a repository linked to project `WEB`, **When** a PR whose title contains `web-123` is opened, **Then** the PR appears on `WEB-123` within 30 seconds (p95).
2. **Given** a PR in a repository linked to projects `WEB` and `API` that mentions `WEB-12` and `API-7`, **When** the event is processed, **Then** the PR appears on both items.
3. **Given** a PR that mentions `HR-5` where project `HR` exists in the workspace but the repository is not linked to it, **When** the event is processed, **Then** nothing is recorded on `HR-5` and no information about `HR-5` is exposed anywhere (see FR-020).
4. **Given** a restricted guest who can only see items they created, **When** they open an item they cannot see, **Then** they cannot see its Development panel either; on items they can see, they see the panel.
5. **Given** the same delivery arriving twice, **When** both are processed, **Then** the panel shows the entries once.

---

### User Story 4 - States move automatically and credit the right person (Priority: P2)

When a PR referencing `WEB-123` is opened, the item moves to *In Review*; when it merges, the item moves to *Done*. Closing keywords (`Fixes WEB-123`) in a PR title or description close the item on merge; in a commit pushed to the default branch they close it on push. The activity reads "Ana Ribeiro moved WEB-123 to Done via !482" when Ana is reliably identified, and the change is made by the workspace's *Git Sync* bot otherwise.

**Why this priority**: Saves the manual status-moving that makes burndowns wrong, but depends on Stories 1–3.

**Independent Test**: Configure mappings on a project; drive PR opened/merged/closed events and pushes with closing keywords; check the resulting states, the recorded actor and the activity entries, including re-deliveries and items already in a *Completed* state.

**Acceptance Scenarios**:

1. **Given** mapping *PR opened → In Review* on project `WEB`, **When** a PR referencing `WEB-123` opens, **Then** `WEB-123` moves to *In Review* and the activity records the Git Sync origin and the PR link.
2. **Given** `WEB-123` in a *Completed*-group state, **When** a later PR event maps to a non-completed state, **Then** the item does not move.
3. **Given** a PR author who has a personal connection for that code-host account, **When** their PR merges, **Then** the state change is credited to them.
4. **Given** a commit whose author email is set to a workspace member's email, but the commit's author is not verified by the code host as that person, **When** it is pushed with `Fixes WEB-123`, **Then** the change is made by the *Git Sync* bot, not credited to that member (see FR-030).
5. **Given** an outside contributor's PR containing `Closes SDK-88` in a repository linked to project `SDK`, **When** a maintainer merges it, **Then** `SDK-88` moves to the project's merged state.
6. **Given** a re-delivered merge event, **When** it is processed again, **Then** no second state change or duplicate activity is recorded.

---

### User Story 5 - Reviewers see work-item context on the PR (Priority: P2)

For each PR that references at least one work item, Plane posts one comment on the PR and edits it in place as references or item states change. For each referenced item it shows identifier, title, state, priority, assignee(s) and a link to the item.

**Why this priority**: Requested by reviewers (Kestrel) and open-source maintainers (Fernhill); valuable but not required for the in-Plane experience.

**Independent Test**: Open a PR referencing two items, check one comment appears; edit the PR description and change an item's state; check the same comment is updated, never duplicated.

**Acceptance Scenarios**:

1. **Given** a PR referencing `WEB-123` in a private repository, **When** the event is processed, **Then** one comment is posted listing `WEB-123` with identifier, title, state, priority, assignees and a link.
2. **Given** that comment, **When** the PR description changes or the state of `WEB-123` changes, **Then** the same comment is edited (batched within 5 s), not a new one posted.
3. **Given** a PR in a **public** repository, **When** it references items, **Then** the comment only includes details that the workspace has chosen to publish for public repositories (default: identifier and link only, see FR-037).
4. **Given** a workspace admin has turned the summary comment off, **When** PRs are opened, **Then** no comment is posted or edited.

---

### User Story 6 - Create a branch or draft PR from a work item (Priority: P3)

From `WEB-123`, a member who can edit the item clicks *Create branch* and gets `web-123-fix-login-redirect` from the repository's default branch; *Open draft PR* opens a draft PR from that branch with the identifier in the title.

**Why this priority**: Convenience; engineers can already do this by hand.

**Independent Test**: With a repository linked through a workspace connection, create a branch and a draft PR from an item; both appear in the Development panel.

**Acceptance Scenarios**:

1. **Given** a member who can edit `WEB-123` and one linked repository, **When** they click *Create branch*, **Then** a branch named `<identifier>-<slugified-title>` is created from the default branch and shown in the panel.
2. **Given** a branch already exists with that name, **When** the action is repeated, **Then** the existing branch is reused and the user is told so.
3. **Given** a project with several linked repositories, **When** the user clicks *Create branch*, **Then** they choose the repository first.
4. **Given** a repository linked through another member's personal connection, **When** a different member clicks *Create branch*, **Then** the action is refused with an explanation (see FR-012).
5. **Given** a guest or a user who cannot edit the item, **Then** the actions are not available and direct requests are refused.

---

### User Story 7 - Members add a personal connection (Priority: P3)

A workspace member connects their own GitHub or GitLab account from Profile → Connections via the provider's authorization flow. The personal connection is used to attribute that member's Git activity reliably, and the member may link repositories through it to projects they administer.

**Why this priority**: Improves attribution and covers repositories only an individual can reach; most engineers will never do it.

**Independent Test**: A member connects their account, opens a PR, and the resulting automation is credited to them; another member cannot use the personal connection.

**Acceptance Scenarios**:

1. **Given** a member, **When** they complete the authorization flow, **Then** a personal connection owned by them appears in their profile with the code-host login.
2. **Given** an authorization callback that was not started by the current signed-in user's session, **When** it arrives, **Then** it is rejected and no connection is created.
3. **Given** a personal connection owned by Ana, **When** another member (even a project or workspace admin) tries to browse its repositories, link repositories through it or act through it, **Then** they are refused.
4. **Given** Ana removes her personal connection or leaves the workspace, **Then** links made through it stop receiving events and are shown as needing a new connection; nothing further is done with her credentials.

---

### User Story 8 - Admins debug with the sync log (Priority: P3)

Workspace admins see every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound call Plane made to the code host (method, URL, response status, duration, selected headers and a response excerpt), retained 30 days, and can *Replay* a stored delivery. Project admins see entries for their project's links.

**Why this priority**: Needed to support enterprise customers with proxies and rate limits; not needed for the happy path.

**Independent Test**: Make outbound calls and deliveries, including failing ones; check the log shows them, that replay re-processes a delivery idempotently, and that no secret appears anywhere in the log.

**Acceptance Scenarios**:

1. **Given** outbound calls made with a token, **When** an admin views them in the log, **Then** authorization headers, cookies, tokens and any credential returned in a response body (for example a newly issued installation token) are redacted.
2. **Given** a project admin, **When** they open the sync log, **Then** they only see entries for repositories linked to their projects.
3. **Given** a failed delivery, **When** a workspace admin clicks *Replay*, **Then** the stored payload is re-processed with the same idempotency guarantees.

---

### User Story 9 - Legacy GitHub integration is migrated (Priority: P3)

The 214 workspaces still using the legacy GitHub integration get their repositories and project syncs carried over to Git Sync on first load of the Git Sync settings page, and see a read-only banner on the old page until the legacy tables are removed in 1.17.

**Why this priority**: Required before retiring the old models, but small.

**Independent Test**: Run the migration on a workspace with legacy data; every legacy repository/project pair becomes a repository link with the same project, nothing is lost, and running it twice changes nothing.

**Acceptance Scenarios**:

1. **Given** legacy repository syncs, **When** an admin first opens Git Sync settings, **Then** each becomes a repository link through a migrated workspace connection, and the connection is marked "needs re-authorization" if its credentials cannot be carried over.
2. **Given** the migration ran, **When** it runs again, **Then** no duplicates are created.

---

### Edge Cases

- **Forged or misrouted events**: a delivery received on connection A's endpoint names a repository that is linked in another workspace or through another connection. It must only affect links whose connection is A (or, for github.com, links through the installation that sent it). A workspace admin who controls a self-managed host must not be able to inject events into another workspace by claiming a gitlab.com or github.com repository.
- **Same repository in several workspaces**: repository records may be shared, but Development-panel data, references, automation and the sync log are only ever shown to the workspace whose link the event was processed for.
- **Unknown connection or bad signature/token** on a webhook endpoint → refused (401) without revealing whether the connection exists; comparison is constant-time.
- **Unverifiable delivery id**: de-duplication is scoped per connection (or per installation for github.com) so one tenant cannot suppress another's deliveries.
- **Address changes after save**: a host whose DNS later resolves to a forbidden address is refused at request time (rules re-applied on every request and redirect, not just on save).
- **Redirect to another host** (SSO login page): followed only after re-checking the address; credentials are not sent to the new host; the call is reported as an SSO/redirect problem in *Test connection*.
- **Provider rate limiting / outages**: retries honor `Retry-After`; repeated failures mark the connection "degraded" and are visible in the sync log; events are not lost.
- **Revoked token / uninstalled App**: connection status becomes "needs re-authorization"; links remain; nothing is deleted.
- **Identifier in an unknown or non-linked project**, or a sequence that does not exist → ignored silently.
- **Identifier-like strings** in URLs, code blocks or words (e.g. `UTF-8`, `SHA-256`) → only matched when a project with that identifier exists in a linked project; `UTF-8` is ignored unless such a project is linked.
- **One PR referencing 50+ items**: all are linked; the summary comment collapses the list after 10 items.
- **Item moved to another project or deleted**: references to deleted items are dropped from the panel and the comment; moved items keep their references.
- **Draft PRs**: shown in the panel with a "draft" badge; *PR opened* mapping fires on *ready for review* instead of on draft open when a *ready for review* mapping exists.
- **PR closed without merge**: no state change unless the project explicitly configured that mapping.
- **Repository renamed or transferred**: matched by provider id, so links keep working and paths update.
- **Bot user**: created once per workspace; cannot sign in; is never counted as a billable seat.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: The system MUST support connections to GitHub (github.com via Plane's GitHub App; GitHub Enterprise Server via a customer-registered GitHub App whose ID, private key and webhook secret the admin enters) and GitLab (gitlab.com or self-managed, using a group or personal access token).
- **FR-002**: Only workspace admins MUST be able to create, edit, test and remove workspace connections; only the owner MUST be able to edit, test and remove a personal connection (workspace admins MAY remove, but never use, a personal connection in their workspace).
- **FR-003**: For GitHub Enterprise Server and self-managed GitLab, the admin MUST be able to enter a base URL using HTTP or HTTPS and any host name or port, and optionally upload a CA bundle; connecting a host on the customer's private network MUST NOT require any change to the Plane host's configuration on self-managed Plane.
- **FR-004**: Provider credentials (tokens, App private keys, refresh tokens, webhook secrets) MUST be stored encrypted and MUST be write-only: after save they are never displayed in the UI, returned by any API (including the public API and sync log), included in logs, error reports or activity records. The webhook secret is shown exactly once, at creation, and can be regenerated.
- **FR-005**: *Test connection* MUST run the provider's version check and group/installation check and show, per check, the HTTP status, elapsed time and an excerpt of at most 2 KB of the response, with credentials and credential-like values redacted.
- **FR-006**: Every outbound call to a code host (test, repository browsing, write-back, webhook registration, actions, OAuth) MUST be checked against address rules at request time and on every redirect hop:
  - always refused: loopback, link-local (including cloud metadata addresses), unspecified/broadcast/multicast, and the addresses of Plane's own services;
  - on Plane Cloud: additionally all private, shared and reserved ranges (cloud customers' hosts must be reachable on public addresses, from Plane Cloud's published egress IPs);
  - on self-managed Plane: private ranges allowed by default (so FR-003 holds), with an instance-admin setting to restrict outbound Git Sync targets to an allow-list.
  Refused calls MUST NOT return any content from the target.
- **FR-007**: Credentials MUST only be sent to the origin (scheme, host, port) of the connection's base URL (or the provider's fixed API host for github.com/gitlab.com); if a redirect leads elsewhere, the request continues without credentials or stops.
- **FR-008**: Each GitHub Enterprise Server and GitLab connection MUST get its own webhook endpoint and generated secret; github.com events MUST arrive at one shared GitHub App endpoint. Plane MUST register the webhook automatically when the credentials permit and otherwise show the URL and secret for manual setup.
- **FR-009**: Connections MUST be listed (provider, account/org login, base URL, connected by, status, last sync) to workspace members in settings and in the link picker; personal connections MUST only appear in the link picker of their owner.
- **FR-010**: Connection status MUST reflect reality: connected, degraded (repeated failures), needs re-authorization (revoked/expired credentials), disconnected.

**Personal connections**

- **FR-011**: Any workspace member MUST be able to connect their own GitHub or GitLab account via the provider's authorization flow from Profile → Connections; the flow MUST be bound to the initiating user's session (state check) and store the provider account id.
- **FR-012**: A personal connection MUST only be usable by its owner: only the owner can browse its repositories, link repositories through it (to projects where the owner is a project admin), and trigger actions through it. Other users' actions on repositories linked through a personal connection (Create branch / Open draft PR) MUST be refused with an explanation; automation and the summary comment on such links MAY run, attributed to Plane, using only the scopes the owner granted.
- **FR-013**: When a personal connection is removed, or its owner leaves the workspace, it MUST stop being used immediately; links made through it MUST be shown as "needs connection" and can be re-pointed by a project admin to another connection that can access the repository.

**Repository links**

- **FR-014**: Project admins MUST be able to link repositories to their project by choosing a connection they are allowed to use and a repository from that connection's repository browser (searchable, paginated, capped at 5,000 results).
- **FR-015**: When a link is created (UI or API), the system MUST verify with the provider that the chosen connection can access the repository; otherwise the link is refused.
- **FR-016**: A repository MUST be linkable to any number of projects; an event for a repository MUST be applied to every project linked to it **through the connection or installation that delivered the event**, and to no other link.
- **FR-017**: Unlinking MUST stop new events for that project and keep existing Development-panel entries as history.
- **FR-018**: Project admins MUST be able to edit and remove links and automation; workspace admins have the same rights on projects they are members of.

**References & Development panel**

- **FR-019**: The system MUST recognize work-item identifiers (`<PROJECT_IDENTIFIER>-<sequence>`, case-insensitive) in branch names, PR/MR titles and descriptions, and commit messages.
- **FR-020**: Identifiers MUST be resolved against **all projects the repository is linked to in that workspace** (the monorepo case: a repository linked to `WEB`, `API`, `MOB`, `INFRA` resolves references to all four). References to projects the repository is not linked to MUST be ignored, so that text written by anyone able to open a PR (including outside contributors) cannot attach to, change, or reveal items in unrelated or private projects.
- **FR-021**: The Development panel on a work item MUST list linked branches, PRs/MRs (title, author, state incl. draft, CI status) and the last 20 commits, each linking to the provider.
- **FR-022**: The Development panel MUST follow the work item's visibility, including the restricted-guest rule; the same applies to the public API's read-only `development` field.
- **FR-023**: New branch/PR/commit activity MUST appear on referenced items within 30 seconds of the provider event (p95), 5 seconds (p50).

**State automation**

- **FR-024**: Per link, project admins MUST be able to map events to any state of the project: branch created, PR opened, PR ready for review, PR merged, PR closed without merge; each mapping is optional and the default is none (workspace admins may set defaults for new links).
- **FR-025**: Closing keywords (`close`, `closes`, `closed`, `fix`, `fixes`, `fixed`, `resolve`, `resolves`, `resolved`, followed by an identifier) in a PR title/description MUST move the item to the project's merged-mapped state when the PR merges; in a commit message pushed to the repository's default branch they MUST do so on push. If no merged mapping exists, the project's default completed state is used.
- **FR-026**: Automation MUST never move an item out of a *Completed*-group (or *Cancelled*-group) state, and MUST be idempotent on re-deliveries and replays.
- **FR-027**: Automation changes MUST be recorded in the activity feed with the Git Sync origin and the PR/commit link, and trigger the usual notifications.

**Identity mapping**

- **FR-028**: For each piece of Git activity (PR author, merger, commit author, pusher), the system MUST map to a Plane user in this order: (1) a personal connection whose provider account id matches the provider account; (2) a workspace member whose Plane email matches an email that the code host has **verified** for that account (the account's verified public email for PR events, or a commit the provider reports as verified/signed by that account); (3) otherwise unmapped.
- **FR-029**: A mapped user MUST only be recorded as the actor of a change if they are an active member of the project with permission to edit the item; otherwise the change is made by the *Git Sync* bot with the Git identity shown in the activity ("via !482 by @login").
- **FR-030**: Unverified data supplied by whoever creates a commit or PR (commit author/committer email and name) MUST NOT be used to attribute a change to, or act as, a Plane user; it MAY be displayed as Git metadata in the panel.
- **FR-031**: The workspace's *Git Sync* bot MUST be created on first connection, cannot sign in, is not a billable seat, and MUST only be able to change state and record activity on work items in projects with a linked repository (it is not given project-admin rights).

**Event ingestion**

- **FR-032**: Webhook deliveries MUST be authenticated before anything is stored: the GitHub App signature for github.com, the per-connection signature (GHES) or token (GitLab) for other connections, using constant-time comparison; failures return 401 without revealing whether the connection exists.
- **FR-033**: Verified deliveries MUST be acknowledged quickly (within 1 second), stored and processed asynchronously, de-duplicated by provider delivery id scoped to the receiving connection/installation, and never lost on transient failures.
- **FR-034**: The repository in a delivery MUST be matched only among repositories reachable through the receiving connection/installation (for self-managed connections, only on the connection's own host).

**PR summary comment**

- **FR-035**: For every PR/MR that references at least one item (per FR-020), the system MUST keep exactly one Plane comment on the PR, created and edited through the connection the repository is linked through, updated on PR title/description changes and on state changes of referenced items (batched within 5 seconds).
- **FR-036**: For private and internal repositories the comment MUST show for each referenced item: identifier, title, state, priority, assignee(s) and a link to the item; the list collapses after 10 items.
- **FR-037**: For repositories the provider reports as **public**, the comment MUST by default show only identifiers and links (which require Plane sign-in); a workspace admin can opt in per link to show titles, states, priority and assignees publicly, with a warning that this publishes them.
- **FR-038**: Workspace admins MUST be able to turn the summary comment off for the workspace (default on). When a referenced item is deleted or a link removed, the item is dropped from the comment; if no items remain the comment is replaced with a neutral note.

**Actions from Plane**

- **FR-039**: Users who can edit a work item MUST be able to create a branch named `<identifier>-<slugified-title>` from the repository's default branch, choosing the repository when the project has several.
- **FR-040**: Users who can edit a work item MUST be able to open a draft PR from the item's branch with the identifier in the title.
- **FR-041**: Both actions MUST use the connection the repository link was created through, subject to FR-012, and report provider errors in plain language.

**Sync log**

- **FR-042**: The sync log MUST record every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound provider call (method, URL with query credentials redacted, request and response headers with credential headers — `Authorization`, `PRIVATE-TOKEN`, `Cookie`, `Set-Cookie`, proxy auth and any header whose value matches a stored credential — redacted, response status, duration, first 2 KB of the response body with credential values redacted). Responses of credential-issuing endpoints (token exchange, installation tokens) MUST NOT have their body logged.
- **FR-043**: Workspace admins MUST see all log entries; project admins only entries for repositories linked to their projects. Entries are retained 30 days.
- **FR-044**: Workspace admins MUST be able to replay a stored delivery; replays follow FR-016, FR-026 and FR-034.

**Public API & rollout**

- **FR-045**: The public API (API key) MUST expose a read-only `development` field on work items and list/create repository links, with the same permissions and verifications as the app (FR-012, FR-015, FR-022).
- **FR-046**: Git Sync MUST be behind a workspace-level feature flag on Cloud (beta 2027-03-15, GA 2027-05-03) and on by default in self-managed 1.16; instance admins configure the github.com App and OAuth clients in instance settings.
- **FR-047**: Legacy GitHub integration repositories and project syncs MUST be migrated to Git Sync links without data loss, idempotently, on first load of the Git Sync settings page; the legacy page becomes read-only with a banner until the legacy models are removed in 1.17.
- **FR-048**: Outbound provider calls MUST be limited to 50 per second per connection; errors MUST be logged with the connection id, and error-reporting breadcrumbs MUST exclude payloads and credentials.

### Key Entities *(include if feature involves data)*

- **Git Connection**: a workspace's (or a member's personal) authenticated access to one code host account/org/installation. Provider, kind (workspace/personal), owner (personal only), base URL, account login, provider account id, installation id, encrypted credentials, encrypted webhook secret, CA bundle, status, last sync.
- **Git Repository**: a repository on a code host, identified by host + provider id; path, default branch, visibility (public/internal/private as reported), web URL. May be shared between workspaces at storage level, but never exposed across workspaces.
- **Repository Link**: connects a repository to a project through a specific connection; holds the project's state mappings and comment-publication setting for public repositories.
- **Branch / Pull Request / Commit**: Git objects of a repository with titles/messages, author (login, displayed email), state, draft flag, CI status and URLs.
- **Work Item Reference**: relates a work item to a branch, PR or commit, with where the identifier was found and whether it was a closing keyword; scoped to the link it was created for.
- **PR Summary Comment**: the one comment Plane maintains on a PR, the connection it is written through, its provider id and a hash of the last rendered content.
- **Event Delivery**: a verified inbound delivery: receiving connection/installation, delivery id, event type, payload, processing status and error.
- **Sync Log Entry**: redacted record of an inbound delivery or outbound provider call, retained 30 days.
- **Git Sync Bot**: per-workspace non-login user that performs unattributed automation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin connects GitHub or GitLab (cloud or self-managed on a private network) in under 10 minutes without any change to the Plane host's configuration, in 90% of design-partner trials.
- **SC-002**: Branches, PRs and commits that mention an item appear on it within 5 seconds (median) and 30 seconds (95th percentile) of the provider event.
- **SC-003**: 100% of re-delivered or replayed events produce no duplicate panel entries, state changes or activity records.
- **SC-004**: 0 occurrences, in security testing and in production log sampling, of a stored credential appearing in the UI, any API response, the sync log, application logs or error reports.
- **SC-005**: 0 successful outbound requests to forbidden addresses (loopback, link-local/metadata, Plane's own services, and private ranges on Cloud) in security testing, including via redirects and DNS changes.
- **SC-006**: 0 cases in security testing where a delivery received through one connection affects, or reveals data to, another workspace, a non-linked project, or a link made through a different connection.
- **SC-007**: At least 80% of automated state changes in design-partner workspaces are credited to a person (not the bot) within the first month, without requiring engineers to add personal connections — and 0 changes are credited to a person based on unverified commit data.
- **SC-008**: Support tickets about the Git integration drop by 50% in the two quarters after GA compared with the two quarters before.
- **SC-009**: 100% of the 214 legacy workspaces are migrated with all repository/project pairs preserved.

## Assumptions

Decisions taken without stakeholder input (no one was available to answer questions). Items marked **⚠ deviates from PRD** change what the PRD says for security reasons and should be confirmed by the PM, eng lead and security before planning is finalized.

- **⚠ Outbound address rules (PRD FR-2, §7.3)** — The PRD says Plane connects to any base URL "exactly as entered" and follows redirects, while *Test connection* shows 2 KB of the response. Combined, any workspace admin (on Cloud, any customer) could make Plane fetch and display internal addresses such as the cloud metadata endpoint or Plane's own database/cache services. The spec keeps the PRD's goal (private-network hosts on self-managed Plane work without host configuration changes) but always blocks loopback/link-local/metadata/Plane-internal addresses, blocks private ranges on Cloud (consistent with PRD §7.3: Cloud must reach hosts via public egress), re-checks every redirect, and never forwards credentials to another origin (FR-006, FR-007). The existing outbound-address guard used for webhooks and link previews is assumed to be reused.
- **⚠ Reference resolution scope (PRD FR-11)** — The PRD resolves identifiers across the whole workspace. Since anyone who can open a PR (including Fernhill's outside contributors) controls PR text, that would let strangers attach PRs to, change states of, and — via the summary comment on a public PR — reveal title, state and assignees of items in any project, including private ones. The spec resolves only against projects the repository is linked to (FR-020). Brightloom's monorepo case is met by linking the repository to all four projects. Cross-project references to non-linked projects can be reconsidered later with an explicit per-project opt-in.
- **⚠ Identity mapping (PRD §7.4 step 2)** — Commit author email is free text set by whoever makes the commit. Matching it to Plane emails would let anyone attribute changes to (and act as) any member. The spec only uses provider-verified emails and personal connections (FR-028–FR-030), and the actor must be allowed to edit the item; otherwise the bot acts and the Git identity is shown. SC-007 targets the attribution rate the PRD wanted.
- **⚠ Personal connections usable by others (PRD FR-5, FR-22, §9)** — The PRD lets any project admin (any member who creates a project) link repositories through, and browse repositories of, another member's personal connection, and lets any item editor create branches/PRs through it. That would let others act on the code host as that member and see their private repositories. The spec makes personal connections usable only by their owner (FR-012), with automation/comment write-back on such links still allowed.
- **⚠ Event routing across tenants (PRD §7.2 step 3, §8 GitRepository)** — Repositories are stored once per instance and the PRD processes an event for every link of the repository. Because a self-managed connection's admin controls both the host and the webhook secret, they could send a delivery naming a gitlab.com/github.com repository linked in another workspace. The spec only applies an event to links made through the receiving connection/installation and only matches repositories on that connection's host (FR-016, FR-034), and requires link creation to be verified with the provider (FR-015).
- **⚠ Sync log contents (PRD §12)** — The PRD logs full request headers and response bodies, which would contain tokens (`Authorization`, `PRIVATE-TOKEN`) and newly issued installation tokens, contradicting PRD Goal 6 (credentials write-only), and would show them to project admins. The spec keeps the log but redacts credentials and skips bodies of token-issuing calls (FR-042).
- **⚠ Bot privileges (PRD §7.4)** — The PRD adds the bot as project Admin everywhere. The spec gives it only the ability to change state and record activity (FR-031).
- **⚠ Summary comment on public repositories (PRD FR-17)** — Comments on public PRs are world-readable; by default only identifiers and links are published, with a per-link opt-in for details (FR-037).
- **Open question 1 (PR closed without merge)**: no default mapping; nothing changes unless configured (PRD leaning).
- **Open question 2 (draft PRs)**: shown in the panel with a "draft" badge; a per-project filter to hide drafts is a v1.1 candidate.
- **Open question 3 (branch-name template)**: v1 uses the fixed `<identifier>-<slugified-title>` format; customization is v1.1.
- **Open question 4 (commit retention for unlinked repositories)**: kept 90 days after the last link to the repository is removed, then purged; references on items remain as history for linked repositories.
- **Open question 5 (collapsible comment)**: the list collapses when more than 10 items are referenced.
- Slugified titles are lower-case ASCII, hyphen-separated and the branch name is capped at 60 characters.
- Sync log retention is 30 days; event deliveries are retained with the log.
- Webhook secret regeneration and connection re-authorization are in scope because revocation/rotation is required for write-only credentials.
- Plane's existing activity, notification, permission (including restricted guests) and encryption facilities are reused.
- Non-goals from the PRD remain out of scope: Bitbucket, Azure DevOps, Gitea; two-way issue sync; code browsing/review in Plane; deployment tracking.
- Instance admins on Plane Cloud publish egress IPs; customers are responsible for allowing them on their self-managed hosts.
