# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Git Sync — GitHub & GitLab Development Integration (doc rev 7, 2026-12-07). Connect GitHub (github.com, GitHub Enterprise Server) and GitLab (gitlab.com, self-managed) to a workspace; link repositories to projects; show branches, pull/merge requests and commits that mention a work item in a Development panel; move work items through states on PR events; keep one summary comment on each PR; create branches and draft PRs from work items; provide a sync log; retire the legacy GitHub integration."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Workspace admin connects a code host (Priority: P1)

A workspace admin opens Settings → Integrations → Git Sync, chooses *Add connection*, and connects one of: github.com (by installing Plane's GitHub App), GitHub Enterprise Server (by entering the base URL and the details of a GitHub App registered on that server), gitlab.com, or self-managed GitLab (by entering the base URL and an access token, optionally with a certificate-authority bundle for internal certificates). The admin tests the connection, sees a per-call diagnostic, saves, and is shown the connection's webhook address and its secret exactly once. The admin also chooses which projects may link repositories through the connection.

**Why this priority**: Nothing else in Git Sync works without a connection. It is also the step where the legacy integration lost enterprise customers (weeks of waiting on host configuration changes).

**Independent Test**: An admin creates a connection to each supported provider type, runs *Test connection*, and sees the connection listed with provider, account, base URL, "connected by" and status — with no credential visible anywhere afterwards.

**Acceptance Scenarios**:

1. **Given** a workspace admin on the Git Sync settings page, **When** they add a self-managed GitLab connection with a valid base URL and token and click *Test connection*, **Then** they see, for each diagnostic call, the response status, the elapsed time and up to the first 2 KB of the response shown as plain text, with any credential removed.
2. **Given** a saved connection, **When** the admin (or anyone else) views or fetches it later by any means, **Then** the access token, app private key and webhook secret are never returned; the webhook secret was displayed only once, at creation or rotation.
3. **Given** a workspace member who is not a workspace admin, **When** they try to create, edit, test or remove a workspace connection, **Then** the action is refused.
4. **Given** a base URL that points at the Plane deployment itself, a loopback or link-local address, or a cloud-metadata address, **When** the admin tests or saves the connection, **Then** it is refused with a clear message and no request is sent.
5. **Given** a base URL on a private network, **When** the host has been approved by an instance administrator in instance settings, **Then** the connection works; **When** it has not, **Then** it is refused with a message telling the admin whom to ask — and on Plane Cloud private-network destinations are always refused.
6. **Given** an existing connection, **When** an admin changes its base URL, **Then** they must re-enter the credentials; stored credentials are never sent to the new address.
7. **Given** an admin starting the github.com installation from Plane, **When** the installation completes, **Then** it is attached to that workspace only if the same signed-in admin who started the flow completes it and the provider confirms they control the installation; an installation cannot be attached by supplying its identifier alone.

---

### User Story 2 - Project lead links repositories and the team sees development activity on work items (Priority: P1)

A project admin opens Project settings → Git Sync → *Link repository*, picks a connection they are allowed to use, picks a repository from that connection's repository browser, and links it. From then on, branches, pull/merge requests and commits in that repository that mention one of the project's work-item identifiers (for example `WEB-123`) appear in a **Development** panel on that work item, with title, author, state and CI status, each linking out to the code host. A monorepo is linked to each project it serves.

**Why this priority**: This is the core value — the end of copy-pasting PR links — and is usable on its own, without automation.

**Independent Test**: Link a repository to a project, open a PR whose title mentions an item in that project, and see the PR on the item's Development panel within 30 seconds.

**Acceptance Scenarios**:

1. **Given** a repository linked to project WEB, **When** a PR titled "Fix login redirect (WEB-123)" is opened, **Then** it appears on WEB-123's Development panel within 30 seconds with title, author, state and CI status.
2. **Given** a monorepo linked to projects WEB and API, **When** one merge request mentions `WEB-12` and `api-7`, **Then** it appears on both items (identifiers are matched case-insensitively).
3. **Given** a repository linked only to project WEB, **When** a PR mentions `SEC-9` from a project the repository is not linked to, **Then** nothing appears on SEC-9, SEC-9 is not changed, and nothing about SEC-9 is written to the PR.
4. **Given** a project member who is not a project admin, **When** they try to link, unlink or change a link, **Then** the action is refused.
5. **Given** a project admin, **When** they try to link through a connection from another workspace, a connection their project has not been allowed to use, or someone else's personal connection, **Then** the action is refused and no repository list is shown.
6. **Given** a link request naming a repository the chosen connection cannot actually access, **When** it is submitted (from the UI or the public API), **Then** it is refused; repository details are always taken from the code host, never from the request.
7. **Given** a guest who can only see work items they created, **When** they open an item they cannot see, **Then** its Development panel is not available to them either; on items they can see, the panel is read-only.
8. **Given** a linked repository, **When** the project admin unlinks it, **Then** new events no longer affect that project and existing Development-panel entries remain as history.
9. **Given** an infrastructure-as-code setup using a personal API token, **When** the token's user is a project admin, **Then** they can list and create repository links and read the Development data of work items under exactly the same rules as in the app.

---

### User Story 3 - Work items move automatically and credit the right person (Priority: P2)

A project admin maps code events to the project's states: *branch created*, *PR opened*, *PR ready for review*, *PR merged*, *PR closed without merge* (each optional). When those events happen for a PR that references an item in the project, the item moves to the mapped state. Closing keywords (`Closes`, `Fixes`, `Resolves` and their variants followed by an identifier) move the item to the project's *merged* state when the PR merges, or when a commit carrying them lands on the default branch. The change is credited to the Plane user who did the work when that person can be reliably identified; otherwise to the workspace's *Git Sync* bot.

**Why this priority**: Automation is what keeps boards and burndowns accurate, but it depends on Stories 1 and 2.

**Independent Test**: With "PR opened → In Review" and "PR merged → Done" configured, open and merge a PR mentioning an item and observe both transitions with correct attribution in the activity feed.

**Acceptance Scenarios**:

1. **Given** the mapping "PR merged → Done", **When** a PR referencing WEB-123 is merged by a person identified as a member of project WEB, **Then** WEB-123 moves to Done and the activity reads that this person moved it via the PR, marked as originating from Git Sync with a link to the PR.
2. **Given** the acting code-host account cannot be matched to a Plane user, or the matched user is not an active member of the item's project with permission to edit items, **When** automation runs, **Then** the change is made by the Git Sync bot and the activity shows the code-host login as plain text.
3. **Given** a commit whose author name and email were set to those of another Plane member, **When** it is pushed by a different account, **Then** that member is not credited: attribution follows the authenticated code-host account that performed the action, never self-declared commit metadata.
4. **Given** an item already in a Completed-group state, **When** a later event maps to a non-completed state, **Then** the item is not moved.
5. **Given** the code host re-delivers the same event, or an admin replays it, **When** it is processed again, **Then** no duplicate transition, activity entry or notification results.
6. **Given** a public repository and a PR from a person who is not identified as a member of the project, **When** the PR is opened, marked ready or closed without merge, **Then** it appears in the Development panel but no state changes; **When** a person with merge rights merges it, **Then** the merged mapping and closing keywords apply.
7. **Given** a mapping that names a state not belonging to the project, **When** it is saved, **Then** it is refused.

---

### User Story 4 - Reviewers see work-item context on the PR (Priority: P2)

For every PR/MR that references at least one work item in a project the repository is linked to, Plane posts one comment on the PR and keeps it up to date. For each referenced item the comment shows identifier, title, state, priority, assignee(s) and a link to the item.

**Why this priority**: High value for reviewers, but it publishes Plane data outside Plane, so it follows the core linking and needs careful scoping.

**Independent Test**: Open a PR referencing two items on a private repository; a single comment lists both; change one item's state and edit the PR title to drop the other; the same comment updates.

**Acceptance Scenarios**:

1. **Given** a private repository linked to WEB, **When** a PR references WEB-1 and WEB-2, **Then** exactly one comment exists listing both with identifier, title, state, priority, assignees and link, and it is edited in place (never duplicated) as references or item states change.
2. **Given** a repository the code host reports as public (or whose visibility is unknown), **When** the summary comment is written, **Then** by default it contains only each item's identifier and link; full details appear only if a project admin has explicitly opted in for that link after seeing a warning that the content becomes publicly readable.
3. **Given** a PR that mentions an item from a project the repository is not linked to, **When** the comment is written, **Then** that item is omitted entirely.
4. **Given** a work-item title containing code-host markup, mentions or links, **When** the comment is rendered, **Then** the text appears literally and triggers no mentions, links, images or formatting.
5. **Given** a workspace admin has switched the summary comment off, **When** PRs are opened or updated, **Then** no comments are created or edited.
6. **Given** a PR whose last reference is removed, **When** the comment updates, **Then** it states that no work items are referenced (or is removed) rather than showing stale details.

---

### User Story 5 - Engineer creates a branch or draft PR from a work item (Priority: P3)

On a work item in a project with a linked repository, a member who can edit the item clicks *Create branch* and gets a branch named from the identifier and title (for example `web-123-fix-login-redirect`) created from the repository's default branch. *Open draft PR* opens a draft PR from the item's branch with the identifier in the title.

**Why this priority**: A convenience on top of the core integration.

**Independent Test**: Click *Create branch* on an item; the branch exists on the code host and appears in the item's Development panel.

**Acceptance Scenarios**:

1. **Given** a member who can edit WEB-123, **When** they click *Create branch*, **Then** the branch `web-123-fix-login-redirect` is created from the default branch and shown on the panel.
2. **Given** a guest or a user who cannot edit the item, **When** they attempt either action, **Then** it is refused.
3. **Given** a project with several linked repositories, **When** the member starts either action, **Then** they choose among that project's linked repositories only.
4. **Given** an item title with unusual characters, path separators or extreme length, **When** a branch is created, **Then** the name is reduced to a safe, bounded, valid branch name beginning with the identifier.
5. **Given** either action completes, **When** an admin reviews the sync log, **Then** the entry records which Plane user requested it.

---

### User Story 6 - Member adds a personal connection (Priority: P3)

A workspace member connects their own github.com or gitlab.com account from Profile → Connections. Their Git activity is then attributed to them with certainty. If they are a project admin, they may also link a repository that only their account can reach; before doing so they are told that Plane will act on that repository as their account on behalf of the project's members, and must confirm.

**Why this priority**: Improves attribution and covers repositories a workspace connection cannot reach; most engineers will never need it.

**Independent Test**: Connect an account, merge a PR from that account, and see the automation credited to the member without any email match.

**Acceptance Scenarios**:

1. **Given** a member starts connecting an account, **When** the authorization returns to Plane, **Then** it completes only for the same signed-in user who started it, only once, and only within a short validity window; otherwise it is rejected and nothing is stored.
2. **Given** a personal connection, **When** any other member (including a project or workspace admin) tries to browse its repositories, link through it, edit it or test it, **Then** the action is refused.
3. **Given** a personal connection owner who is a project admin, **When** they link a repository through it, **Then** they must first confirm a notice explaining that branches, draft PRs and summary comments for this project will be created as their account.
4. **Given** the owner removes the connection, leaves the workspace or is deactivated, **When** this happens, **Then** the stored authorization is destroyed, every link made through it stops syncing and is shown as needing a new connection.
5. **Given** a workspace admin reviewing Git Sync settings, **When** they view connections, **Then** they see personal connections that have links in the workspace (provider, account login, owner, status) and can remove those links, but cannot use the connection.

---

### User Story 7 - Admin diagnoses problems with the sync log (Priority: P3)

A workspace admin opens Git Sync → Log and sees, for the last 30 days, every inbound delivery (event type, delivery id, repository, result, error) and every outbound call Plane made to the code host (method, address, status, duration, headers and the first 2 KB of the response), with all credentials removed. They can replay a delivery. Project admins see the entries for their own project's links.

**Why this priority**: Essential for supportability, but not needed to demonstrate the core value.

**Independent Test**: Trigger a delivery and an outbound call; both appear in the log with no secret values; replaying the delivery produces no duplicate effects.

**Acceptance Scenarios**:

1. **Given** any log entry, **When** it is stored or displayed, **Then** access tokens, authorization and cookie headers, signatures, webhook secrets and private keys never appear — they are removed before the entry is stored.
2. **Given** a project admin who is not a workspace admin, **When** they open the log, **Then** they see only entries for their project's links, without stored event payloads.
3. **Given** a workspace admin, **When** they replay a delivery, **Then** it is processed under the links and permissions in force now, produces no duplicate effects, and the replay is recorded with their identity.
4. **Given** a log entry older than 30 days, **When** retention runs, **Then** the entry and its stored payload are deleted.

---

### User Story 8 - Workspaces on the legacy GitHub integration are carried over (Priority: P4)

When a workspace admin first opens the Git Sync settings page in a workspace that used the legacy GitHub integration, its repositories and project associations are converted into Git Sync connections and links. The old page shows a read-only banner.

**Why this priority**: Affects 214 existing workspaces; required before the legacy integration is removed but not for new adopters.

**Independent Test**: In a workspace with legacy data, open the Git Sync page as an admin; every legacy repository association appears as a link, and re-opening changes nothing.

**Acceptance Scenarios**:

1. **Given** a workspace with legacy repository associations, **When** a workspace admin first opens Git Sync settings, **Then** each association becomes a repository link and no legacy data is lost.
2. **Given** the conversion has run, **When** the page is opened again by anyone, **Then** nothing is duplicated.
3. **Given** legacy authorization that is missing, expired or insufficient, **When** conversion runs, **Then** the connection is created in a "needs re-authorization" status rather than failing or guessing.
4. **Given** a non-admin member opens the page first, **When** it loads, **Then** no conversion is triggered.

---

### Edge Cases

- **Forged or misdirected events**: a delivery arriving on one connection that names a repository belonging to another connection or workspace must have no effect outside the receiving connection's own links. The repository's host is taken from the connection, never from the event body.
- **Same repository in several workspaces**: two unrelated workspaces link the same public repository. Each sees only activity delivered through its own connections and only references to its own work items; removing one workspace's connection does not affect the other.
- **Identifier collisions and false positives**: text such as `UTF-8` or `SHA-256` that does not match an existing item in a linked project is ignored silently.
- **Very large inputs**: a PR description referencing hundreds of items, a push with thousands of commits, or an oversized delivery are bounded (references and commits capped per event, oversize deliveries rejected) without blocking other deliveries. The summary comment collapses its list when it has more than 10 items.
- **Out-of-order delivery**: a "merged" event arriving before "opened" yields the correct final state.
- **Connection loses access**: revoked token, uninstalled app or expired authorization puts the connection in a "needs re-authorization" status visible in settings; events and actions fail with a clear message and are logged; nothing is retried indefinitely.
- **Redirects and paging**: when a code host redirects, or supplies a "next page" address, to a different host, Plane does not send the connection's credentials there and every hop is subject to the same destination rules as the base URL.
- **Invalid or oversized CA bundle**: refused at upload with a clear message.
- **Item moved or deleted**: references follow a work item moved to another project only if the repository is also linked there; deleted or archived items are not changed and are dropped from summary comments.
- **Mapped state deleted**: the mapping is cleared and shown to the project admin as needing attention; automation for that event is skipped.
- **Last link removed from a project**: the Git Sync bot loses its access to that project.
- **Feature switched off for a workspace**: settings, panel, actions and log are unavailable, and incoming events for that workspace are discarded.
- **Draft PRs**: shown in the Development panel, labelled as draft.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections

- **FR-001**: Workspace admins MUST be able to create, edit, test and remove workspace connections to github.com (through Plane's GitHub App), GitHub Enterprise Server (through a GitHub App registered by the customer), gitlab.com, and self-managed GitLab (through a group or personal access token). No other role may do so.
- **FR-002**: For GitHub Enterprise Server and self-managed GitLab, the admin MUST be able to enter a base URL with any host name and port, and optionally upload a CA bundle that adds trust for that connection only. Certificate verification MUST NOT be switchable off. Unencrypted (non-TLS) base URLs MUST be refused on Plane Cloud and MUST require an explicit acknowledged warning on self-managed Plane.
- **FR-003**: Every outbound request made for a connection — tests, repository browsing, write-back, webhook registration, redirect hops and "next page" addresses — MUST be subject to Plane's existing outbound-destination protections, evaluated against the address actually contacted at request time. Loopback, link-local, cloud-metadata and the Plane deployment's own internal services MUST always be refused. Private-network destinations MUST be refused unless the host has been approved by an instance administrator through instance settings (no host configuration change or restart), and MUST always be refused on Plane Cloud.
- **FR-004**: A connection's credentials MUST only ever be sent to that connection's own base address. Redirects or paging addresses that lead to a different host MUST NOT receive credentials.
- **FR-005**: Changing a connection's base URL MUST require re-entering its credentials.
- **FR-006**: *Test connection* MUST show, per diagnostic call, the response status, elapsed time and at most the first 2 KB of the response, rendered as inert plain text with credentials removed. It MUST be available only to those who may edit the connection.
- **FR-007**: Access tokens, app private keys, refresh authorizations and webhook secrets MUST be stored encrypted and MUST never be returned or displayed after saving, in any interface, export, log or error message. A webhook secret MUST be displayed exactly once, when generated or rotated. Admins MUST be able to rotate a webhook secret and replace credentials.
- **FR-008**: Attaching a github.com App installation to a workspace MUST require that the signed-in workspace admin who started the flow completes it and that the code host confirms that person controls the installation. Knowing an installation identifier MUST NOT be sufficient.
- **FR-009**: For each workspace connection, a workspace admin MUST choose which projects may link repositories through it (specific projects or all projects); there is no implicit default of "all".
- **FR-010**: The connection list MUST show provider, account/organization login, base URL, "connected by" and status. Workspace connections are listed to workspace members (not guests); personal connections are listed only to their owner and, when they have links in the workspace, to workspace admins. The list never includes secrets.
- **FR-011**: Removing a connection MUST destroy its stored credentials and stop all syncing and actions for links made through it, leaving existing Development-panel entries as history.

#### Personal connections

- **FR-012**: Any workspace member (not guests) MUST be able to connect their own github.com or gitlab.com account from their profile, requesting the minimum access needed, and to remove it at any time.
- **FR-013**: The authorization round-trip MUST be bound to the signed-in user who started it, be usable once, expire after a short period, and be rejected on any mismatch.
- **FR-014**: Only the owner may edit, test, browse repositories of, or link repositories through a personal connection. Linking through it MUST require the owner to be an admin of the target project and to confirm a disclosure that Plane will act on that repository as their account for the project's members.
- **FR-015**: When the owner removes the connection, leaves the workspace or is deactivated, the stored authorization MUST be destroyed and all links made through it MUST stop syncing and be flagged to project admins.

#### Repository links

- **FR-016**: Project admins MUST be able to link, configure and unlink repositories for their project by choosing a connection they are permitted to use (FR-009, FR-014) in the same workspace and a repository from that connection's searchable repository browser. The repository browser MUST be available only to users who may link through that connection.
- **FR-017**: At link time Plane MUST confirm with the code host that the chosen connection can access the repository, and MUST take the repository's identity and details from the code host rather than from the request.
- **FR-018**: A repository MAY be linked to any number of projects; an event for it applies to every project linked through the connection on which the event arrived.
- **FR-019**: Unlinking MUST stop new events for that project and keep existing Development-panel entries as history.
- **FR-020**: Listing and creating links and reading an item's Development data MUST also be available through the public API, under the same permission rules as the app for the user the API token belongs to.

#### Receiving events

- **FR-021**: Each GitHub Enterprise Server and GitLab connection MUST have its own inbound address and generated secret; github.com events arrive at a single shared address authenticated with Plane's GitHub App secret.
- **FR-022**: Every inbound delivery MUST be authenticated before anything is stored or acted on, using a comparison that does not leak the secret through timing. Unknown-connection and bad-secret failures MUST be indistinguishable to the caller. Inbound addresses MUST enforce a maximum delivery size and rate limits.
- **FR-023**: A delivery MUST only affect links made through the connection it arrived on (for github.com: connections holding the installation named by the authenticated delivery). The repository's host MUST be derived from the connection, not from the delivery body.
- **FR-024**: Deliveries MUST be acknowledged within 1 second and processed asynchronously; duplicates MUST be detected by the provider's delivery identifier, scoped to the connection, and processed at most once.
- **FR-025**: Git activity MUST be isolated per workspace: a workspace sees only branches, PRs/MRs and commits delivered through its own connections, regardless of whether other workspaces link the same repository.

#### References and the Development panel

- **FR-026**: Plane MUST recognize work-item identifiers (`<PROJECT IDENTIFIER>-<number>`, case-insensitive) in branch names, PR/MR titles and descriptions, and commit messages.
- **FR-027**: Identifiers MUST resolve only to work items in projects, within the connection's workspace, that the repository is linked to. Mentions of anything else MUST be ignored without revealing whether such an item exists.
- **FR-028**: The Development panel MUST list an item's linked branches, PRs/MRs (title, author, state, CI status, draft label) and its 20 most recent commits, each linking to the code host. Text originating from the code host MUST be displayed as inert text, and outbound links MUST point only to the connection's code host.
- **FR-029**: Development-panel visibility MUST equal work-item visibility, including the rule restricting guests to items they created, in the app and the public API.

#### State automation

- **FR-030**: Per repository link, project admins MUST be able to map each of *branch created*, *PR opened*, *PR ready for review*, *PR merged* and *PR closed without merge* to a state of that project; each is optional, and states of other projects MUST be refused. With no mapping for *closed without merge*, the item is left where it is.
- **FR-031**: Closing keywords (close/closes/closed, fix/fixes/fixed, resolve/resolves/resolved, followed by an identifier) in a PR title or description MUST move the item to the project's *merged* state when the PR merges; in a commit message they MUST do so when the commit reaches the repository's default branch.
- **FR-032**: Automation MUST apply only to items resolved under FR-027, using the mapping of the item's own project.
- **FR-033**: The actor of an automated change MUST be determined, in order, by: (1) a personal connection whose code-host account is the authenticated account that performed the action; (2) a workspace member whose verified Plane email equals an email the code host attests as belonging to that authenticated account; (3) otherwise the workspace's Git Sync bot. Self-declared commit author/committer names and emails MUST NOT be used to choose the actor. Workspace admins MUST be able to switch step (2) off per connection.
- **FR-034**: A matched user MUST be used as actor only if they are currently an active member of the item's project with permission to edit work items; otherwise the bot acts and the code-host login is shown as text.
- **FR-035**: Every automated change MUST be recorded in the item's activity as originating from Git Sync, with the PR or commit link, so it is distinguishable from a manual change by the same person.
- **FR-036**: The Git Sync bot MUST exist once per workspace, MUST NOT be able to sign in or hold credentials or API tokens, MUST have only the access needed to change work-item state in projects that currently have a linked repository, and MUST lose that access when a project's last link is removed.
- **FR-037**: Automation MUST never move an item out of a Completed-group state into a non-completed one, and MUST be idempotent across re-deliveries and replays.
- **FR-038**: On repositories reported as public, events caused by an account not identified as a member of the item's project MUST NOT change state, except on merge.

#### PR summary comment

- **FR-039**: For every PR/MR with at least one reference resolved under FR-027, Plane MUST maintain exactly one comment, edited in place as references, PR title/description or referenced items' states change, using the connection of the link. Updates for one PR MUST be batched over a few seconds.
- **FR-040**: On repositories reported as private or internal, the comment MUST show each item's identifier, title, state, priority, assignee(s) and link. On repositories reported as public or of unknown visibility, it MUST show only identifier and link unless a project admin has opted in to full details for that link after an explicit warning. Visibility MUST be re-checked when the code host reports a change.
- **FR-041**: All Plane-originated text in the comment MUST be neutralized so it cannot produce mentions, links, images or formatting on the code host. Lists longer than 10 items MUST be collapsed.
- **FR-042**: Workspace admins MUST be able to switch summary comments off for the workspace (default on).

#### Actions from Plane

- **FR-043**: Users who can edit a work item MUST be able to create a branch named `<identifier>-<slugified title>` from the default branch of a repository linked to the item's project, and to open a draft PR from the item's branch with the identifier in the title. Names MUST be sanitized, bounded in length and valid for the code host.
- **FR-044**: These actions MUST run through the connection of the chosen link, MUST be limited to repositories linked to the item's project, MUST be rate-limited per user, and MUST be recorded with the requesting Plane user's identity.

#### Sync log

- **FR-045**: Plane MUST record every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound code-host call (method, address, request and response headers, status, duration, first 2 KB of the response), and retain them for 30 days, after which they are deleted.
- **FR-046**: Credentials — authorization and cookie headers, tokens, signatures, webhook secrets, private keys, and credential-bearing parts of addresses and bodies — MUST be removed before a log entry is stored, and MUST NOT appear in application logs or error reports.
- **FR-047**: Workspace admins MUST see all entries for their workspace, including payloads. Project admins MUST see only entries for their own project's links, without payloads.
- **FR-048**: Workspace admins MUST be able to replay a stored delivery; a replay is processed under current links and permissions, is idempotent, and is recorded with the admin's identity.

#### Rollout, settings and migration

- **FR-049**: Git Sync MUST be controllable per workspace by a feature switch; when off, all Git Sync screens, actions and data are unavailable and inbound events for that workspace are discarded.
- **FR-050**: Instance administrators MUST be able to configure, in instance settings, the github.com App and the github.com / gitlab.com authorization applications used for personal connections, and the approved private-network code hosts (FR-003). These secrets follow FR-007.
- **FR-051**: Workspace admins MUST be able to set default state mappings applied to new links.
- **FR-052**: Legacy GitHub integration data MUST be converted to connections and links, without loss and idempotently, when a workspace admin first opens Git Sync settings; carried-over authorizations follow FR-007, and unusable ones yield a "needs re-authorization" connection. The legacy page MUST show a read-only banner.
- **FR-053**: Calls to a code host MUST be limited to 50 per second per connection, MUST time out, and MUST back off when the code host asks.
- **FR-054**: Commits, branches and PRs of a repository that no longer has any link in a workspace MUST be deleted from that workspace's data after 90 days.

### Key Entities *(include if feature involves data)*

- **Connection**: A workspace's authorized relationship with a code host. Has a provider type, kind (workspace or personal), owner (personal), base address, account login, status, the projects allowed to use it, protected credentials, a protected webhook secret and an optional CA bundle.
- **Repository**: A code-host repository known to a workspace: host, provider identity, path, default branch, visibility as reported by the code host, web address.
- **Repository link**: The association of a repository with a project through one specific connection, carrying the project's event-to-state mappings, the public-detail opt-in and who created it.
- **Branch / Pull request / Commit**: Git activity for a repository: provider identity, title or message, author login, state, CI status, web address.
- **Work-item reference**: The fact that a branch, PR or commit mentions a work item, where it was found (branch name, title, description, commit message) and whether it is a closing reference.
- **PR summary comment**: The single comment Plane maintains on a PR for a link, with what was last written.
- **Event delivery**: An authenticated inbound event: receiving connection, provider delivery id, type, payload, processing status and error.
- **Sync log entry**: A record of an inbound delivery or outbound call with credentials removed, retained 30 days.
- **Git Sync bot**: A per-workspace non-human actor used when no person can be credited.
- **Legacy integration records**: Existing GitHub repository and sync records converted into connections and links.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can connect any supported code host, test it and link a first repository in under 10 minutes, without anyone changing the Plane host's configuration files or environment or restarting it.
- **SC-002**: Branches, PRs/MRs and commits that mention a work item appear on it within 5 seconds for half of events and within 30 seconds for 95% of events.
- **SC-003**: Inbound deliveries are acknowledged within 1 second in 99% of cases.
- **SC-004**: In testing, 100% of automated state changes are credited either to the person whose authenticated code-host account performed the action or to the Git Sync bot; none is credited on the basis of self-declared commit metadata.
- **SC-005**: Re-delivering or replaying any event 10 times produces exactly the same work-item state, activity entries and notifications as delivering it once.
- **SC-006**: After saving, no stored credential or secret can be retrieved through any screen, API response, sync-log entry, export, application log or error report (verified by seeding known secret values and searching all outputs).
- **SC-007**: No event, however crafted, received on one connection changes or reveals data in a workspace or project that connection is not linked to (verified by cross-workspace and cross-project test cases).
- **SC-008**: No work-item detail beyond identifier and link is written to a publicly readable PR unless a project admin has opted in for that repository link; no detail at all is written for items in projects the repository is not linked to.
- **SC-009**: Every PR with at least one resolved reference has exactly one Plane summary comment, never more.
- **SC-010**: Members who can edit an item can create a branch or draft PR from it in one click plus confirmation, in under 10 seconds.
- **SC-011**: All 214 workspaces using the legacy integration retain every repository association after conversion, with zero data loss.
- **SC-012**: Support tickets about the GitHub/GitLab integration fall by at least 50% within two quarters of general availability.

## Assumptions

Decisions taken where the PRD left a question open:

- *PR closed without merge* leaves the item where it is unless the project admin maps it to a state (open question 1).
- Draft PRs are shown in the Development panel, labelled as draft (open question 2).
- Branch-name templates are out of scope for v1 (open question 3).
- Git activity for repositories with no remaining link is kept 90 days (open question 4).
- The summary comment collapses when it lists more than 10 items (open question 5).

Decisions that deliberately narrow the PRD, taken because nobody was available to consult; each should be confirmed with the PRD author and design partners before planning is finalized:

- **Reaching private-network code hosts (PRD FR-2, §11).** The PRD asks for connecting to any base URL as entered with no instance setting. This repository already blocks outbound requests to internal addresses for good reason, and a workspace admin (on Cloud, any customer) being able to point Plane at arbitrary internal addresses and read back responses would undo that. The spec keeps the "no change request to infra" goal by letting an instance administrator approve a private code host in instance settings — no host configuration or restart — while keeping loopback, link-local, metadata and Plane's own services blocked, and refusing private destinations on Plane Cloud (consistent with PRD §7.3, which already requires Cloud connections to be publicly reachable). Non-TLS base URLs are allowed only on self-managed Plane, with a warning.
- **Reference resolution scope (PRD FR-11).** The PRD resolves identifiers across the whole workspace. Combined with the summary comment and automation, that would let anyone able to open a PR on any linked repository (including outside contributors on public repositories) read the title, state and assignees of, and change the state of, items in projects that never linked the repository — including private projects. The spec resolves only to projects the repository is linked to; monorepo teams such as Brightloom link the repository to each project it serves.
- **Summary-comment content on public repositories (PRD FR-17).** Full item details on a public PR are readable by the whole internet, so the default there is identifier and link, with a per-link opt-in for project admins (expected to be used by Fernhill).
- **Attribution by email (PRD §7.4).** Commit author emails are self-declared and can be set to anyone's address, so they are not used to choose the actor. Email matching uses only addresses the code host attests for the authenticated account that pushed, opened or merged, matched against verified Plane emails; the matched person must also be a current project member able to edit items. This still requires no setup by individual engineers.
- **Events are scoped to the receiving connection; Git activity is isolated per workspace (PRD §7.2, §8).** The PRD identifies the repository from the event body and stores each repository once for the whole instance. Taken literally, an authenticated delivery on one workspace's connection could drive automation, or surface activity, in another workspace that links the same repository. The spec requires isolation as an outcome; whether storage is physically shared is left to planning.
- **Personal connections (PRD FR-5, FR-22).** The PRD makes a member's personal connection usable by any project lead. That would let other people browse the member's private repositories and create branches and PRs as that member without their knowledge. The spec limits browsing and linking to the owner, with an explicit disclosure at link time; after that, project members' branch/PR actions on that link do run as the owner's account, as the PRD intends. Personal connections are for github.com and gitlab.com only in v1.
- **Who may use a workspace connection (PRD §9).** Because any workspace member can create a project and become its admin, "project admins may browse any connection" would expose every repository a workspace connection can reach to every member. The spec has the workspace admin choose the projects allowed to use each connection.
- **Sync-log contents (PRD §12).** Request headers are logged as the PRD asks, but with credentials removed, since Goal 6 requires that credentials are never shown after saving. Project admins see entries for their links without payloads, because payloads for a shared repository can concern other projects.
- **Git Sync bot role (PRD §7.4).** The PRD makes the bot a project Admin. The spec gives it only what it needs — changing work-item state in linked projects — and no ability to sign in.
- **Public-repository automation by outsiders.** Pre-merge events from people not identified as project members do not change state on public repositories; merge does, which satisfies the Fernhill flow.
- **Legacy conversion trigger.** Conversion runs when a workspace admin (not any member) first opens the Git Sync settings page.

Other assumptions:

- Supported providers in v1 are GitHub and GitLab only; Bitbucket, Azure DevOps, Gitea, two-way issue sync, in-Plane code browsing/review and deployment tracking are out of scope.
- Removal of the legacy integration's data is a later release (1.17) and out of scope here.
- Plane's existing roles, work-item visibility rules, activity feed, notifications, encryption facility for stored secrets, outbound-request protections, instance settings and feature-switch mechanism are reused.
- Rollout: workspace-level feature switch for the Cloud beta (2027-03-15), general availability 2027-05-03, on by default in self-managed 1.16.
- Email addresses a code host attests for an account are trustworthy for hosts the workspace admin chose to connect; admins who do not trust a self-managed host's account data can switch email matching off for that connection (FR-033).
- Product metrics listed in the PRD (connections per workspace, linked repositories, share of PRs with a reference, weekly automation transitions, event-to-panel latency, comment edits per PR) are collected through the existing analytics pipeline without work-item or repository content.
