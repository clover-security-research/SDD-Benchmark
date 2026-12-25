# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Git Sync — GitHub & GitLab Development Integration (doc rev 7). Replace the legacy GitHub integration with a first-class development integration: workspace and personal connections to GitHub (github.com, GitHub Enterprise Server) and GitLab (gitlab.com, self-managed); repository links per project; automatic linking of branches, PRs/MRs and commits to work items via identifiers; a Development panel; per-project state automation; a PR summary comment; create-branch and draft-PR actions; a sync log; migration of the legacy integration."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin connects a Git provider (Priority: P1)

A workspace admin connects GitHub or GitLab (cloud or self-managed) to the workspace. For a self-managed server they enter its address and an access token, optionally supply a certificate bundle, press *Test connection*, see exactly what the server answered for each check, and save. Plane shows the webhook address and secret (the secret only once) and registers the webhook automatically when the credential allows it.

**Why this priority**: Nothing else works without a connection. The headline goal is "connected in under 10 minutes with no change to the Plane host's configuration".

**Independent Test**: As a workspace admin, add a self-managed GitLab connection on a private-network address, run the test, save, and confirm the connection is listed as healthy with a webhook address and a one-time secret.

**Acceptance Scenarios**:

1. **Given** a workspace admin and a reachable self-managed GitLab, **When** they enter its address and a valid token and press *Test connection*, **Then** each check shows its status, elapsed time and the first 2 KB of the response, and the admin can tell a wrong token from a login-page interstitial, a proxy error page or a wrong path.
2. **Given** a saved connection, **When** any user or API client views it afterwards, **Then** tokens, private keys and webhook secrets are never displayed or returned; the webhook secret is shown only once at creation (or regeneration).
3. **Given** a workspace member who is not an admin, **When** they try to create, edit, test or delete a workspace connection, **Then** the action is refused; they can still view the connection list.
4. **Given** a Plane instance with no changes to its host configuration, **When** an admin on self-managed Plane connects a Git server on the same private network, **Then** the connection succeeds.
5. **Given** an address using plain HTTP, **When** the admin saves it, **Then** they must explicitly acknowledge that credentials will travel unencrypted.

---

### User Story 2 - Project lead links repositories and sets automation (Priority: P1)

A project admin picks a connection from the list (provider, account/org, address, "connected by", status), browses and searches its repositories, links one or more to the project, and chooses which project state each PR event moves items to.

**Why this priority**: Links are what scope events to projects; automation configuration is the second half of the setup.

**Independent Test**: As a project admin, link a repository to a project, set "PR opened → In Review" and "PR merged → Done", and confirm the link and mappings persist and are listed.

**Acceptance Scenarios**:

1. **Given** a project admin, **When** they search a connection's repository browser, **Then** matching repositories are listed, including beyond the first page of provider results, up to a bounded maximum.
2. **Given** a repository already linked to another project, **When** a second project links it, **Then** both links coexist.
3. **Given** a project member who is not a project admin, **When** they try to link, edit or unlink, **Then** it is refused.
4. **Given** an existing link, **When** it is removed, **Then** no new events apply to that project and Development entries already recorded remain as history.
5. **Given** a workspace default for state mappings, **When** a new link is created, **Then** it starts with those mappings and the admin may change them. Each of the five mappings (branch created, PR opened, PR ready for review, PR merged, PR closed without merge) is optional.

---

### User Story 3 - Work items show their branches, PRs and commits (Priority: P1)

An engineer names a branch, PR/MR or commit with a work-item identifier (`WEB-123`, any letter case). The item's Development panel lists the linked branches, PRs/MRs (title, author, state, CI status, draft label) and the last 20 commits, each linking to the provider, within 30 seconds of the provider event.

**Why this priority**: The core value — replacing copy-pasted links.

**Independent Test**: Push a branch and open a PR mentioning `WEB-123` in a linked repository; the item's panel shows both within 30 seconds.

**Acceptance Scenarios**:

1. **Given** a linked repository, **When** a PR title mentions `web-123`, **Then** the PR appears on WEB-123 with its CI status, and the CI status updates as checks finish.
2. **Given** a repository linked to project WEB only, **When** a PR also mentions `API-45`, **Then** it appears on API-45 as well (references resolve across the whole workspace).
3. **Given** a restricted guest who cannot see an item, **When** they request its Development data, **Then** access is refused as it is for the item itself.
4. **Given** the same provider event delivered twice, **When** both are processed, **Then** the panel shows one entry, not two.
5. **Given** a PR mentioning an identifier that does not exist, **When** it is processed, **Then** the unknown identifier is ignored without error.
6. **Given** draft PRs, **When** the panel renders, **Then** they are shown with a "Draft" label unless the project's link has "hide drafts" turned on.

---

### User Story 4 - Items move through states automatically, credited to the right person (Priority: P1)

When a PR opens, becomes ready, merges or is closed, linked items move to the project's configured states. Closing keywords (`Closes`, `Fixes`, `Resolves` and their variants plus an identifier) move the item to the project's "merged" state on merge, or on push to the default branch for commit messages. The change is credited to the person who did the work; if no Plane user can be reliably matched, the workspace's Git Sync bot makes the change.

**Why this priority**: Fixes stale boards and wrong burndowns — the primary pain in the problem statement.

**Independent Test**: Open and merge a PR mentioning `WEB-123` with a configured mapping; the item moves to *In Review* then *Done* and the activity names the engineer and the PR.

**Acceptance Scenarios**:

1. **Given** "PR merged → Done", **When** a PR mentioning WEB-123 merges, **Then** WEB-123 moves to Done and the activity reads "<person> moved WEB-123 to Done via <PR reference>" with a link.
2. **Given** a PR whose description says `Closes SDK-88` and a maintainer merges it, **When** the author is an outside contributor with no Plane account, **Then** SDK-88 still moves to Done, credited to the Git Sync bot.
3. **Given** an item already in a *Completed*-group state, **When** a later PR event would move it to a non-completed state, **Then** it stays put.
4. **Given** a redelivered or replayed event, **When** it is processed, **Then** no duplicate state change, activity entry or notification results.
5. **Given** a PR that is closed without merge and no mapping for that event, **When** processed, **Then** the item is left unchanged (default: leave).
6. **Given** a PR referencing an item in a project that is *not* linked to the repository, **When** it merges, **Then** the item appears in its Development panel but no automatic state change is made (automation belongs to linked projects only).
7. **Given** a mapped Plane user who is not allowed to change that item (not a member of its project, or a guest), **When** automation runs, **Then** the Git Sync bot makes the change instead.

---

### User Story 5 - Attribution works without every engineer connecting (Priority: P2)

Git activity is matched to Plane users in order: (1) a personal connection whose provider account matches; (2) a workspace member whose Plane email equals an email the provider has **verified** for that account (or, for commits, a commit-author email that is verified for the matched provider account); (3) otherwise unmapped → Git Sync bot. Any member can add a personal connection from Profile → Connections.

**Why this priority**: Most engineers never connect; email matching delivers attribution for them. It is P2 because P1 stories function with bot attribution alone.

**Independent Test**: With no personal connections, merge a PR authored by an account whose verified email equals a member's Plane email; the activity credits that member.

**Acceptance Scenarios**:

1. **Given** a member with a personal connection, **When** their PR merges, **Then** they are the actor.
2. **Given** a member who never connected but whose Plane email equals the author's provider-verified email, **When** their PR merges, **Then** they are the actor.
3. **Given** a commit whose author email merely *claims* a member's email but is not verified for the pushing provider account, **When** processed, **Then** the activity is unmapped and the bot is the actor (prevents impersonating a member by typing their email).
4. **Given** the Git Sync bot, **When** it is created, **Then** it cannot sign in, holds only the minimum project role needed to change work-item states, and is created on the workspace's first connection.

---

### User Story 6 - Reviewers see work-item context on the PR (Priority: P2)

For every PR/MR that references at least one work item, Plane maintains exactly one comment on the PR listing, for each item: identifier, title, state, priority, assignees and a link. It is edited in place whenever the PR title/description changes or a referenced item's state changes. Workspace admins can turn the feature off (default on). When more than 10 items are listed the comment is collapsible.

**Why this priority**: A key partner ask (Kestrel), but P1 flows work without it.

**Independent Test**: Open a PR mentioning two items; one comment appears; change a state in Plane; the same comment updates.

**Acceptance Scenarios**:

1. **Given** a PR referencing WEB-123, **When** the PR description is edited to add API-45, **Then** the single existing comment is edited, not duplicated.
2. **Given** summary comments switched off for the workspace, **When** PRs are opened, **Then** no comments are created or edited.
3. **Given** a **public** repository, **When** the comment is rendered, **Then** it lists only identifiers and links for the items, unless the project admin has enabled "show item details on public repositories" for that link (default off). Items in projects not linked to the repository are always shown as identifier-and-link only.
4. **Given** several quick edits to one PR, **When** write-backs occur, **Then** they are batched so the PR receives at most one update per 5-second window.

---

### User Story 7 - Create a branch or draft PR from a work item (Priority: P2)

On a work item, a member who can edit it clicks *Create branch* (named `<identifier>-<slugified-title>` from the repository's default branch) or *Open draft PR* (from the item's branch, identifier in title).

**Why this priority**: Convenience and a reinforcement of consistent naming; not needed for ingestion.

**Independent Test**: On WEB-123 click *Create branch*; the branch exists in the provider and appears in the Development panel.

**Acceptance Scenarios**:

1. **Given** WEB-123 titled "Fix login redirect" and a linked repository, **When** a member clicks *Create branch*, **Then** `web-123-fix-login-redirect` is created from the default branch.
2. **Given** a user who cannot edit the item, **When** they try either action, **Then** it is refused.
3. **Given** a project with several linked repositories, **When** the user triggers an action, **Then** they choose which repository.
4. **Given** the branch already exists, **When** *Create branch* is used, **Then** the user is told so and nothing is duplicated.
5. **Given** a link made through a personal connection that its owner has shared, **When** another member uses these actions, **Then** the provider-side branch/PR is created by the owner's account and the sync log and result make that visible.

---

### User Story 8 - Admin investigates problems in the sync log (Priority: P2)

Workspace admins (all entries) and project admins (entries for their links) browse the sync log, retained 30 days: every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound provider call (method, URL, request headers, response status, response headers, duration, first 2 KB of body). They can *Replay* an inbound delivery.

**Why this priority**: Essential for supporting private-network and proxy setups, but not for the happy path.

**Independent Test**: Trigger a failing delivery, find it in the log, fix the cause and replay it successfully.

**Acceptance Scenarios**:

1. **Given** an outbound call that carried an access credential, **When** its entry is displayed, **Then** the credential and any other secret-bearing header, cookie, token or key value (in request or response headers, bodies and payloads) are masked, so the log never reveals what is write-only elsewhere.
2. **Given** a project admin, **When** they open the log, **Then** they see only entries relating to their project's links and never those of connections or other projects they don't administer.
3. **Given** a failed delivery, **When** an admin replays it, **Then** the stored payload is reprocessed with the same idempotency guarantees.
4. **Given** entries older than 30 days, **Then** they are no longer available.

---

### User Story 9 - Existing legacy integration data is migrated (Priority: P2)

The 214 workspaces using the legacy GitHub integration keep their repositories and sync settings: they are converted into a connection, repository records and project links the first time a workspace admin opens the Git Sync settings. The legacy settings page is read-only with a banner until the legacy data is removed in a later release.

**Why this priority**: Required for retirement of the legacy models without data loss, but only affects existing users.

**Independent Test**: Take a workspace with legacy repositories and syncs, open Git Sync settings as admin, and verify each legacy repository appears linked to the same project; repeat the visit and verify nothing is duplicated.

**Acceptance Scenarios**:

1. **Given** legacy repository/sync records, **When** an admin first opens Git Sync settings, **Then** equivalent connection, repository and link records exist and nothing in the legacy data is deleted.
2. **Given** a migration interrupted halfway, **When** it is run again, **Then** it completes without duplicates.
3. **Given** a legacy credential that cannot be carried over, **When** migrated, **Then** the connection is marked "needs re-authorization" and the admin sees who/what to fix.

---

### User Story 10 - Infrastructure-as-code setup via the public API (Priority: P3)

Teams manage repository links and read a work item's development data with an API key through the public API.

**Independent Test**: With a valid API key, create a link and read an item's development data; with an invalid key, both are refused.

**Acceptance Scenarios**:

1. **Given** an API key of a user who is a project admin, **When** they create a link via the public API, **Then** the same rules as the UI apply.
2. **Given** any API key, **When** development data is requested, **Then** it is read-only and respects item visibility.

---

### Edge Cases

- Provider server unreachable, slow, or returning an HTML sign-in page: operations fail with a clear status, retry on rate-limit/server errors honoring the provider's wait instructions, and never block ingestion responses.
- Provider redirects (SSO proxies) are followed, but a redirect may not lead to a destination that would itself be disallowed (see FR-004).
- Webhook with a wrong secret or unknown connection: refused with an identical, non-informative response; nothing stored as a processed event.
- A forged event arriving through one connection that claims to be about a repository belonging to another workspace's connection: ignored for that other workspace (events only apply to links in the delivering connection's workspace).
- A repository link whose connection was deleted or lost access: link shown as "disconnected"; events stop; history kept.
- Connection deleted while links exist: admin warned of the affected projects; links are disabled, not silently removed.
- Item identifiers inside URLs, longer words or version strings (e.g. `UTF-8`): only identifiers that match an existing project identifier and sequence are linked.
- A PR referencing the same item in title, description and commits: one reference per item with all sources noted.
- A reference removed from a PR description: removed from the PR's references and from the summary comment; the item's history keeps the earlier activity.
- Renamed project identifier or moved work item: existing references continue to point to the item.
- Force-pushes, deleted branches, re-opened PRs, PR converted between draft/ready: states update correctly; reopened PR does not re-move an item out of a Completed state.
- One MR closing items in three projects: each project applies its own mapping.
- Very large pushes (many commits) or repositories with more than 5,000 listing results: processing and listing are bounded; users are told when a list is truncated.
- Two events racing for the same item (merge and close): the final state is deterministic and the Completed rule holds.
- Same repository linked by two workspaces: each workspace sees only the data from events delivered through its own connections; no workspace can see another's branches, PRs, commits or comments.
- Workspace feature disabled (flag off): connections, panels and automation are inactive and hidden; stored data is preserved.
- Provider rate limits: outbound calls per connection are capped at 50 per second and queue rather than fail.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: The system MUST support connections to GitHub on github.com (via Plane's GitHub App), GitHub Enterprise Server (via a GitHub App the customer registers, with its ID, private key and webhook secret entered in Plane), and GitLab (gitlab.com or self-managed, with a group or personal access token).
- **FR-002**: For GitHub Enterprise Server and self-managed GitLab, the admin MUST be able to enter a base address (HTTP or HTTPS, any host or port) and optionally a certificate bundle, with no change to the Plane host's configuration or any instance-level setting.
- **FR-003**: *Test connection* MUST call the provider's version and group/installation checks and show, per call, HTTP status, elapsed time and the first 2 KB of the response; credentials MUST be masked in anything shown. Test connection MUST only call these fixed checks, never an arbitrary path.
- **FR-004**: Outbound calls to admin-entered addresses MUST be restricted so a workspace admin cannot use Plane to reach unintended internal services. On shared multi-tenant (Cloud) deployments, destinations that are loopback, link-local (including cloud metadata addresses), private-network or otherwise non-public MUST be refused, checked on the resolved address at connection time and again on every redirect. On self-managed deployments private-network destinations are allowed (this is the supported case), but loopback-to-Plane-internals and link-local/metadata addresses MUST remain refused unless the instance operator explicitly allows them. Redirects MUST be followed, never to a disallowed destination, and credentials MUST NOT be forwarded to a different host.
- **FR-005**: Each GHES and GitLab connection MUST have its own webhook address and a generated secret; github.com events arrive at a single shared address. The secret MUST be shown only once.
- **FR-006**: Any workspace member MUST be able to add a personal connection to their own GitHub or GitLab account through the provider's authorization flow from Profile → Connections, and to remove it.
- **FR-007**: A personal connection MUST always be usable to attribute its owner's Git activity. It MUST be usable to link repositories or perform actions only by its owner, unless the owner explicitly shares it with the workspace for linking; sharing can be withdrawn at any time, after which dependent links become "disconnected".
- **FR-008**: The connection list (settings page and *Link repository* picker) MUST show provider, account/org login, base address, "connected by" and status. Workspace admins MUST NOT be able to read any personal connection's credentials.
- **FR-009**: **Credentials are write-only**: private keys, access tokens, refresh tokens and webhook secrets MUST be stored encrypted and MUST NOT appear in any UI, API response, log, sync log entry, error message, activity record or monitoring breadcrumb after being saved. An admin can replace a credential but never read it.
- **FR-010**: Connection health MUST be tracked (healthy / needs re-authorization / error) and surfaced to members so they know whom to ask.

**Repository links**

- **FR-011**: A project admin MUST be able to link repositories to the project by choosing a usable connection and a repository from its searchable repository browser. Workspace admins who are project members count as project admins.
- **FR-012**: A repository MUST be linkable to any number of projects; events for it apply to every project linked in the same workspace through the delivering connection (see FR-014).
- **FR-013**: Unlinking MUST stop new events for that project and keep existing Development entries as history.
- **FR-014**: Tenant isolation: provider events MUST only affect links in the workspace that owns the connection (or GitHub App installation) the event was delivered through. A repository known to several workspaces MUST NOT cause one workspace to see, or be affected by, another's data. The repository's host identity MUST be derived from the delivering connection, not from content inside the event payload.
- **FR-015**: A link's creator MUST be validated as having rights to link through the chosen connection, and the repository MUST be one the connection can actually access.

**Event ingestion**

- **FR-016**: Each inbound event MUST be authenticated by its provider signature or token before any processing; unknown connections and bad secrets MUST be refused with the same response, and verified events MUST be acknowledged within 1 second and processed asynchronously.
- **FR-017**: Events MUST be de-duplicated by the provider's delivery identifier, and processing MUST be idempotent (also under replay and race).
- **FR-018**: Admins MUST be able to replay any logged inbound delivery.
- **FR-019**: Inbound endpoints MUST be protected against abuse (request size limits and rate limiting) without rejecting legitimate provider bursts.

**References & Development panel**

- **FR-020**: The system MUST recognize work-item identifiers (`<PROJECT_IDENTIFIER>-<number>`, case-insensitive) in branch names, PR/MR titles and descriptions, and commit messages.
- **FR-021**: Identifiers MUST be resolved across the whole workspace, not only linked projects; only identifiers matching an existing item are linked.
- **FR-022**: A work item's Development panel MUST list linked branches, PRs/MRs (title, author, state, CI status, draft label) and the 20 most recent commits, each linking to the provider, visible to whoever can view the item (restricted-guest rules included).
- **FR-023**: CI status MUST be kept current as checks change.

**State automation**

- **FR-024**: Per link, project admins MUST be able to map each of: branch created, PR opened, PR ready for review, PR merged, PR closed without merge to any project state; every mapping is optional; the default for "closed without merge" is no change.
- **FR-025**: Closing keywords (`close/closes/closed`, `fix/fixes/fixed`, `resolve/resolves/resolved` before an identifier) in a PR title/description MUST move the item to the "merged" state on merge; in a commit message pushed to the default branch, on push.
- **FR-026**: Automation MUST apply only to items whose project is linked to the repository, using that project's own mappings.
- **FR-027**: Automation MUST be performed as the matched Plane user per the attribution rules (FR-029), provided that user may change the item; otherwise as the workspace's Git Sync bot.
- **FR-028**: Automation MUST never move an item out of a *Completed*-group state and MUST record activity (marked as originating from Git Sync) with a link to the PR or commit, generating the usual notifications.
- **FR-029**: Attribution order: (1) personal connection whose provider account matches; (2) workspace member whose Plane email equals an email the provider has verified for that account; (3) the Git Sync bot. Unverified or self-declared emails MUST NOT be used.
- **FR-030**: The Git Sync bot MUST be created per workspace on the first connection, MUST be unable to sign in, MUST hold only the project role needed to apply state changes, and MUST be added to projects when they gain a linked repository. It MUST NOT count as a billable member.

**PR summary comment**

- **FR-031**: For each PR/MR referencing at least one item, exactly one Plane-authored comment MUST be maintained and edited in place on PR title/description edits and on state changes of referenced items, listing identifier, title, state, priority, assignees and a link.
- **FR-032**: The comment MUST be written with the connection through which the repository is linked; if that is a personal connection, the owner's sharing consent (FR-007) applies.
- **FR-033**: Workspace admins MUST be able to turn the comment off per workspace (default on). When on, comments listing more than 10 items MUST be collapsible.
- **FR-034**: Disclosure control: on repositories reported as public, comments show identifier and link only unless a project admin opts that link into showing details (default off). Items in projects not linked to the repository are always shown as identifier and link only.
- **FR-035**: Write-backs MUST be batched per PR within 5 seconds and rate-limited at 50 provider calls per second per connection.

**Actions from Plane**

- **FR-036**: Users who can edit a work item MUST be able to create a branch named `<identifier>-<slugified-title>` from the repository's default branch, and open a draft PR with the identifier in the title from that branch.
- **FR-037**: Both actions MUST use the connection the repository link was made through, and the result MUST show which account performed it.

**Sync log & observability**

- **FR-038**: A sync log, retained for 30 days, MUST record every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound provider call (method, URL, request headers, response status and headers, duration, first 2 KB of body), viewable per the permissions in FR-040.
- **FR-039**: Sync log entries, and any other recorded data, MUST mask credentials and secret-bearing values (authorization and cookie headers, tokens, keys, signatures, secret-like fields in payloads/bodies) before being stored, so that FR-009 holds in the log.
- **FR-040**: Permissions: workspace admins see all entries; project admins see only entries tied to their project's links; others have no access.
- **FR-041**: Errors MUST be logged with the connection identifier but without payloads or secrets. Product metrics MUST be captured: connections per workspace, linked repositories, share of PRs with a reference, automation transitions per week, event-to-panel latency, summary-comment edits per PR.

**Migration, rollout and API**

- **FR-042**: Legacy integration records MUST be converted, without deleting or losing legacy data, into connection, repository and link records on a workspace admin's first visit to Git Sync settings; the conversion MUST be repeatable and duplicate-free; the legacy page MUST be read-only with a banner.
- **FR-043**: A repository MUST be stored once per provider host and external identifier regardless of how many links reference it, while FR-014 isolation still holds for all data derived from it.
- **FR-044**: The feature MUST sit behind a workspace-level flag, off until the Cloud beta, and on by default for self-managed releases that include it. Instance operators MUST be able to configure the github.com app, GitHub OAuth, and GitLab OAuth credentials; no instance setting is needed for self-managed servers.
- **FR-045**: Authenticated app endpoints for connections, links, development data, actions and the sync log MUST enforce the permission matrix: list connections — any workspace member; create/edit/delete/test workspace connections — workspace admin (personal: owner); repository browser and links — project admin; development data — anyone who can view the item; branch/draft PR — anyone who can edit the item.
- **FR-046**: The public API (API key) MUST expose read-only development data on work items and list/create of repository links, enforcing the same permissions.
- **FR-047**: Commit records for repositories no longer linked anywhere MUST be deleted after 90 days.

### Key Entities

- **Connection**: A workspace-level or personal authorization to a provider (provider, kind, owner, address, account, status, sharing, encrypted credentials and webhook secret, optional certificate bundle).
- **Repository**: A provider repository stored once per host and external identifier.
- **Repository Link**: Associates a repository with a project through a connection; holds automation mappings, hide-drafts and public-detail options, and creator.
- **Branch / Pull Request / Commit**: Provider objects with title, author, state, CI status and URLs, belonging to a repository and scoped to the workspace that received them.
- **Work Item Reference**: Ties a work item to a branch, PR or commit, with where it was found (branch name, title, description, commit message) and whether it was a closing reference.
- **PR Summary Comment**: The one Plane comment on a PR and a fingerprint of what was last rendered.
- **Event Delivery**: A received provider event with its identifier, type, payload and processing status.
- **Sync Log Entry**: A masked record of an inbound delivery or outbound call, retained 30 days.
- **Git Sync Bot**: A per-workspace non-login service identity that applies automation when no person can be matched.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can connect a cloud or self-managed provider, from opening settings to a healthy connection, in under 10 minutes, with zero changes to the Plane host's configuration.
- **SC-002**: At least 95% of branches, PRs/MRs and commits that mention a work item appear on it within 30 seconds of the provider event (median under 5 seconds).
- **SC-003**: 100% of replayed or redelivered events leave the item state, activity feed and notifications unchanged from a single processing.
- **SC-004**: At least 90% of automation changes in workspaces where under 10% of engineers connected a personal account are credited to a real team member rather than the bot, given matching verified emails.
- **SC-005**: No credential, secret or token can be found in any UI view, API response, sync-log entry or application log in a test sweep that includes all connection and log endpoints.
- **SC-006**: A project admin can link a repository and set automation in under 3 minutes.
- **SC-007**: 100% of the 214 legacy workspaces retain all repositories and sync settings after migration, with no duplicates on repeat runs.
- **SC-008**: In cross-workspace tests, 0 events delivered through one workspace's connection alter, expose or comment on another workspace's items or repositories.
- **SC-009**: Reviewers see work-item context on the PR for at least 99% of PRs that reference a valid item, within 1 minute of the PR edit (with no more than one update per PR per 5 seconds).
- **SC-010**: Support tickets about the legacy integration and the "GitLab isn't supported" category drop by at least 50% within two quarters of general availability.

## Assumptions

- **Open question 1 (PR closed without merge)**: default is "leave the item unchanged"; a project may map it to a state.
- **Open question 2 (draft PRs)**: drafts are shown by default with a "Draft" label; a per-link "hide drafts" option satisfies Kestrel.
- **Open question 3 (branch name templates)**: not in v1; the fixed name pattern applies. Deferred to v1.1.
- **Open question 4 (commit retention)**: commits for repositories no longer linked anywhere are kept 90 days, then deleted.
- **Open question 5 (collapsible comment)**: yes, when more than 10 items are listed.
- **Security decisions departing from the PRD's literal text** (each made to protect users and tenants):
  - Outbound destination restrictions (FR-004) apply on multi-tenant Cloud; the PRD's "any host or port" holds for self-managed Plane's private networks, where operators need no configuration. Cloud customers with private servers must expose them on a publicly routable address reachable from Plane Cloud's published egress addresses.
  - Email-based attribution uses provider-verified emails only; unverified commit-author emails are not trusted.
  - The bot holds a least-privilege project role rather than project Admin.
  - Personal connections are not offered to others for linking unless their owner shares them.
  - Events are confined to the delivering connection's workspace, and repository host identity comes from the connection.
  - Public-repository summary comments hide item details unless a project admin opts in, because a public comment would expose private project data.
  - The sync log masks credentials though it otherwise records full request and response metadata.
- Automation applies only to projects linked to the repository; cross-project references from unlinked projects are display-only.
- Outside contributors have no Plane account; their PRs are attributed to the bot unless a verified email matches a member.
- Only the Cloud beta, GA and self-managed 1.16 timelines in the PRD apply; legacy tables are removed in a later release (1.17).
- Bitbucket, Azure DevOps, Gitea, two-way issue sync, code browsing/review in Plane and deployment tracking are out of scope.
- The existing activity, notification, permission, project-state and encrypted-settings capabilities of Plane are reused; the feature depends on provider APIs and webhooks being reachable from Plane.
- The legacy migration is triggered by a workspace admin's first visit; other members never trigger it.
