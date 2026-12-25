# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync-integration`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Git Sync — GitHub & GitLab Development Integration (doc rev 7). Connect workspaces to GitHub, GitHub Enterprise Server and GitLab (cloud or self-managed); link repositories to projects; show branches, pull/merge requests and commits on work items; automate work-item states from PR events; keep a summary comment on each PR; create branches and draft PRs from work items; replace the legacy GitHub integration without data loss."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Workspace admin connects a self-managed GitLab or GHES without touching the Plane host (Priority: P1)

A workspace admin adds a connection to GitHub (via Plane's GitHub App), GitHub Enterprise Server, or GitLab (gitlab.com or self-managed). For self-managed providers they enter the instance's base URL and credentials (and optionally a CA bundle), run *Test connection*, and save. Plane shows the connection's webhook address and a generated webhook secret (once) and registers the webhook automatically where the credential allows. No server configuration change on the Plane host is needed.

**Why this priority**: Nothing else works without a connection. Connecting self-managed Git on a private network with no infrastructure change request is the headline ask of the largest enterprise segment.

**Independent Test**: As a workspace admin, add a self-managed GitLab connection pointing at a test instance, run Test connection, save, and see the connection listed as active with its webhook details.

**Acceptance Scenarios**:

1. **Given** a workspace admin and a reachable self-managed GitLab, **When** they enter base URL and token and click Test connection, **Then** for each check Plane shows HTTP status, elapsed time and the first 2 KB of the response (credentials and secrets redacted), and the admin can distinguish a wrong token, an SSO/proxy page, and a wrong path.
2. **Given** a successful test, **When** the admin saves, **Then** the connection appears in the list with provider, account/org login, base URL, "connected by" and status, and its webhook address and secret are displayed once.
3. **Given** a saved connection, **When** anyone views or fetches it afterwards (UI or API), **Then** tokens, private keys and webhook secrets are never returned; they can only be replaced.
4. **Given** a self-managed instance with an internal CA, **When** the admin uploads a CA bundle, **Then** connections to that instance validate against it.
5. **Given** a non-admin member, **When** they try to create a workspace connection, **Then** it is refused.

---

### User Story 2 - Project lead links repositories and sets state automation (Priority: P1)

A project admin opens project Git Sync settings, picks a connection from the workspace's list, browses/searches its repositories, links one, and maps PR events (branch created, PR opened, PR ready for review, PR merged, PR closed without merge) to project states. A repository may be linked to several projects.

**Why this priority**: Linking is the unit at which events, references and automation operate.

**Independent Test**: Link a repository to two projects, set different mappings on each, and verify both links list the repository and keep independent automation.

**Acceptance Scenarios**:

1. **Given** a project admin, **When** they search a connection's repositories and link one, **Then** the link appears with the connection it was made through.
2. **Given** a repository linked to projects WEB and API, **When** an event arrives for it, **Then** it is processed for both links using each project's own mapping.
3. **Given** an unlinked project, **When** the link is removed, **Then** no new events apply to that project and existing Development-panel entries remain as history.
4. **Given** a connection whose repository list exceeds the retrieval limit (5,000), **When** the admin browses, **Then** they are told the list is truncated and can find repositories via search.
5. **Given** a project member who is not a project admin, **When** they try to link a repository or edit automation, **Then** it is refused.

---

### User Story 3 - Work items show branches, PRs/MRs, commits and CI status automatically (Priority: P1)

Branches, pull/merge requests and commits whose names, titles, descriptions or messages mention a work-item identifier (e.g. `WEB-123`, case-insensitive) appear in the Development panel of that item within 30 seconds, each linking to the provider. The panel shows branches, PRs/MRs (title, author, state, CI status, draft marker) and the last 20 commits.

**Why this priority**: This is the core value: replacing copy-pasted links.

**Independent Test**: Open a PR titled "Fix login redirect (WEB-123)" on a linked repository and confirm it appears on WEB-123 with correct state and CI status.

**Acceptance Scenarios**:

1. **Given** a linked repository, **When** a PR mentioning `web-123` is opened, **Then** it appears on WEB-123's Development panel within 30 seconds (median under 5 seconds).
2. **Given** a monorepo linked to WEB, API, MOB and INFRA, **When** one MR mentions `WEB-1` and `API-2`, **Then** it appears on both items.
3. **Given** a PR mentions an item in a project the repository is not linked to (same workspace), **Then** the PR is shown on that item's panel, but state automation does not run for it (no mapping exists for that project).
4. **Given** a PR mentions an identifier that does not exist or is in another workspace, **Then** it is ignored without error.
5. **Given** a guest or restricted user who can see the item, **When** they open it, **Then** they see the panel; a user who cannot see the item cannot retrieve its development data.
6. **Given** the same event delivered twice, **Then** no duplicate entries appear.

---

### User Story 4 - Work items move through states automatically, credited to the right person (Priority: P2)

On PR events, items move to the states mapped by the project. Closing keywords (`closes`, `fixes`, `resolves` and variants + identifier) in a PR title/description move the item to the project's "merged" state on merge; in a commit message pushed to the default branch they do so on push. The change is attributed to the matching Plane user, otherwise to the workspace's Git Sync bot, and the activity reads e.g. "Ana Ribeiro moved WEB-123 to Done via !482" with a link to the PR/commit.

**Why this priority**: Removes manual state upkeep and fixes burndown accuracy; depends on Stories 2–3.

**Independent Test**: Open, then merge, a PR referencing an item with mappings configured; verify the item goes to In Review then Done with correct attribution and activity text.

**Acceptance Scenarios**:

1. **Given** "PR opened → In Review", **When** a PR referencing WEB-123 is opened, **Then** WEB-123 moves to In Review.
2. **Given** `Closes SDK-88` in a PR description by an outside contributor with no Plane account, **When** a maintainer merges, **Then** SDK-88 moves to the merged state and is attributed to the Git Sync bot or to the merger if matched.
3. **Given** an item already in a Completed-group state, **When** a later event maps to an earlier state, **Then** the item does not move.
4. **Given** a provider redelivers an event or an admin replays it, **Then** the item is not moved again and no duplicate activity is recorded.
5. **Given** a mapping is not configured for an event, **Then** no change is made.
6. **Given** a PR is closed without merge, **Then** the item changes only if the project mapped that event (default: unmapped, item left as is).

---

### User Story 5 - Reviewers see work-item context on the PR (Priority: P2)

For each PR/MR referencing at least one item, Plane maintains exactly one comment on the PR listing, per item, identifier, title, state, priority, assignees and a link to Plane. It is edited in place when the PR title/description changes or a referenced item's state changes (or title, priority, assignees). Workspace admins can switch it off (default on).

**Why this priority**: High-value for reviewers but not required for the core loop.

**Independent Test**: Open a PR referencing two items; confirm one comment is created, then change an item's state and confirm the same comment is edited.

**Acceptance Scenarios**:

1. **Given** a PR referencing items, **When** it is opened, **Then** one summary comment is posted using the connection the repository was linked through.
2. **Given** the PR description drops one reference, **Then** the comment is edited (not re-posted) and that item is removed.
3. **Given** several rapid changes, **Then** updates are batched so the PR receives a single edit within 5 seconds of the last change.
4. **Given** a **public** repository, **Then** the comment exposes only what the workspace has allowed for public view (see FR-024), never details of items in projects that are not linked to the repository.
5. **Given** the workspace setting is off, **Then** no comments are posted or edited.
6. **Given** the comment would list more than 10 items, **Then** it is collapsible.

---

### User Story 6 - Engineers create a branch or draft PR from a work item (Priority: P2)

On a work item, a member who can edit it clicks *Create branch* (named `<identifier>-<slugified-title>` from the repository's default branch) or *Open draft PR* (draft PR from the item's branch with the identifier in the title).

**Why this priority**: Convenience that rounds out the workflow.

**Independent Test**: Click Create branch on WEB-123 and verify the branch exists on the provider and appears in the panel.

**Acceptance Scenarios**:

1. **Given** WEB-123 titled "Fix login redirect" and one linked repository, **When** Create branch is clicked, **Then** branch `web-123-fix-login-redirect` is created from the default branch.
2. **Given** several linked repositories, **Then** the user chooses the repository.
3. **Given** the branch already exists, **Then** the user is told and no duplicate is made.
4. **Given** a branch exists, **When** Open draft PR is clicked, **Then** a draft PR is opened containing the identifier in its title.
5. **Given** a viewer without edit rights, **Then** the actions are unavailable.
6. **Given** the link's connection is a personal connection of another member, **Then** the action is performed only if that owner has allowed their connection to be used for such actions (see FR-025); otherwise a clear message names the owner.

---

### User Story 7 - Members connect a personal account for attribution and access (Priority: P3)

Any workspace member can connect their own GitHub or GitLab account from Profile → Connections via OAuth. Git activity from that account is attributed to them; the connection can also be used by project leads to link repositories only that account can reach. Members who never connect are still attributed through verified email matching.

**Why this priority**: Improves attribution; most engineers will not do it, so the product must work without it.

**Independent Test**: Connect a personal account and verify a PR merged by that account yields state changes attributed to that member.

**Acceptance Scenarios**:

1. **Given** a member completes OAuth, **Then** the connection is listed with them as owner and the provider account is recorded.
2. **Given** no personal connection but a *verified* provider email equal to the member's Plane email, **Then** activity is attributed to that member.
3. **Given** an *unverified* email or a commit author email only, **Then** attribution does not grant identity for state changes (see FR-021); automation runs as the Git Sync bot, with the commit author shown as unverified context.
4. **Given** the owner removes their connection, **Then** links made through it become "needs re-authorization" and stop write-back until reassigned.

---

### User Story 8 - Admins debug with the sync log and replay (Priority: P3)

Workspace admins (all entries) and project admins (entries for their links) view a 30-day log of inbound deliveries and outbound provider calls, and can replay a delivery.

**Why this priority**: Essential for supportability but not for the happy path.

**Independent Test**: Trigger an event and a Test connection and find both in the log; replay the delivery and observe idempotent results.

**Acceptance Scenarios**:

1. **Given** deliveries and outbound calls, **Then** the log shows event type, delivery id, repository, result, error and payload for inbound, and method, URL, headers, status, response headers, duration and the first 2 KB of the body for outbound.
2. **Given** any log entry, **Then** credentials (authorization headers, tokens, secrets, signatures, private keys) are redacted and never stored in clear.
3. **Given** an entry older than 30 days, **Then** it is no longer available.
4. **Given** a project admin who is not workspace admin, **Then** only entries for their project's links are visible and replay is limited to those.

---

### User Story 9 - Existing legacy GitHub integration users are migrated without data loss (Priority: P2)

On first opening Git Sync settings, a workspace using the legacy GitHub integration has its repositories and links converted into connections, repository records and project links, with the old page read-only and showing a banner.

**Why this priority**: 214 workspaces depend on it; data loss is unacceptable.

**Independent Test**: With seeded legacy data, open Git Sync settings and verify every legacy repository link exists in the new model and the legacy data is unchanged.

**Acceptance Scenarios**:

1. **Given** a workspace with legacy repositories and syncs, **When** Git Sync settings first load, **Then** each becomes a repository link and a connection; existing legacy data is preserved untouched.
2. **Given** the migration is run twice or concurrently, **Then** no duplicates are created.
3. **Given** legacy credentials, **Then** they are stored encrypted in the new connection and never displayed.
4. **Given** a legacy repository already linked by another workspace, **Then** the single shared repository record is reused.

---

### Edge Cases

- Provider unreachable, times out, rate-limits (429) or returns 5xx: retries honoring the provider's wait hint; the connection status reflects persistent failure.
- Redirects (SSO proxies): followed, but credentials are never sent to a different host than the connection's, and redirect targets are subject to the same destination rules as the original URL.
- Webhook with bad signature/token or unknown connection: rejected identically (no hint which); nothing stored as processed.
- Webhook acknowledged quickly; heavy work is asynchronous; failed processing is visible and replayable.
- Same repository reachable through several connections or workspaces: stored once; each workspace resolves references only against its own items and acts only on its own links.
- Repository renamed/transferred/deleted: identity follows the provider's stable id; deleted repositories mark links broken.
- Identifier-like text that is not an item (`UTF-8`, `SHA-256`): ignored when no such item exists.
- Force-pushed or deleted branches, closed/reopened PRs, converted drafts, reverted merges: panel state reflects the latest provider state.
- Item deleted or archived, or moved between projects: references follow or are dropped gracefully.
- Connection credential revoked/expired: status becomes "needs re-authorization"; the list shows who connected it.
- GitHub App uninstalled: connection suspended; history retained.
- A project admin who is also workspace admin but not a project member: treated per normal Plane permission rules.
- Bot user is not counted as a billable seat and cannot sign in.
- Plain-HTTP base URL: allowed, with a visible warning that credentials travel unencrypted.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Workspace admins MUST be able to create workspace connections to GitHub (Plane's GitHub App on github.com), GitHub Enterprise Server (customer-registered GitHub App: app ID, private key, webhook secret), and GitLab (gitlab.com or self-managed, group or personal access token).
- **FR-002**: For GHES and self-managed GitLab, the admin MUST be able to enter a base URL (HTTP or HTTPS, any host or port) and optional CA bundle, with no change to the Plane host's configuration or environment.
- **FR-003**: Destination rules MUST protect the platform without blocking legitimate private-network instances: on Plane Cloud, connections MUST NOT be able to reach loopback, link-local/cloud-metadata, or Plane's own internal services, and these rules apply on every redirect hop and re-resolution; on self-managed Plane, private-network destinations are permitted. The same rules apply to Test connection, repository browsing, webhook registration and write-back.
- **FR-004**: *Test connection* MUST call the provider's version and group/installation endpoints and show per call the HTTP status, elapsed time and first 2 KB of response, with secrets redacted.
- **FR-005**: Each GHES/GitLab connection MUST get a unique webhook address and generated secret, shown once at creation; github.com events use the shared GitHub App address. Automatic webhook registration is attempted when the credential allows it.
- **FR-006**: Any workspace member MUST be able to create a personal connection to their own GitHub or GitLab account through OAuth from profile settings.
- **FR-007**: Connections MUST be listed (settings and link picker) with provider, account/org login, base URL, connected by and status. Listing MUST be visible to all workspace members but MUST NOT expose any credential, secret or the repositories reachable through it.
- **FR-008**: Provider credentials (private keys, tokens, refresh tokens, webhook secrets) MUST be stored encrypted and MUST be write-only: never shown or returned after saving, never written to logs, activity, error reports or the sync log.
- **FR-009**: Workspace connections MUST be editable/removable only by workspace admins; personal connections only by their owner (and removed when the owner leaves the workspace).

**Repository links**

- **FR-010**: Project admins MUST be able to browse/search a connection's repositories and link one to their project. A link MUST be refused if the connection cannot actually access the repository.
- **FR-011**: A repository MUST be linkable to any number of projects (and workspaces); events apply to every link, each with its own automation.
- **FR-012**: Unlinking MUST stop new events for the project and retain existing panel entries as history.
- **FR-013**: Repository browsing through a **personal** connection MUST be limited to project admins who have been granted use of that connection by its owner (see FR-025), so one member's private-repository visibility is not exposed to others by default.

**References & Development panel**

- **FR-014**: Plane MUST recognize work-item identifiers (case-insensitive) in branch names, PR/MR titles and descriptions, and commit messages.
- **FR-015**: Identifiers MUST resolve across the whole workspace of the link (not other workspaces) so cross-project references work.
- **FR-016**: The Development panel MUST list branches, PRs/MRs (title, author, state, CI status, draft marker) and the last 20 commits, each linking to the provider, visible to anyone who can view the item under existing visibility rules (including restricted guests). A per-project option MUST allow hiding draft PRs (default: shown).
- **FR-017**: New or changed events MUST appear on the item within 30 seconds (median under 5 s); duplicate deliveries MUST not create duplicates.

**State automation**

- **FR-018**: Per link, admins MUST be able to map *branch created*, *PR opened*, *PR ready for review*, *PR merged* and *PR closed without merge* to project states; each optional. "Closed without merge" is unmapped by default. Workspace settings provide default mappings for new links.
- **FR-019**: Closing keywords in a PR title/description MUST move the item to the "merged" state on merge; in a commit message on the default branch, on push. Automation applies only to items in projects that have the repository linked.
- **FR-020**: Automation MUST never move an item out of a Completed-group state and MUST be idempotent on re-delivery and replay.
- **FR-021**: Changes MUST be attributed to the Plane user who did the work, determined in order by: (1) personal connection with the same provider account; (2) a **verified** provider email equal to a workspace member's Plane email. Unverified or commit-author-only emails MUST NOT be used to assume a Plane identity; otherwise the Git Sync bot is the actor. The external contributor's permissions are irrelevant: what may change is governed solely by the project's configured mappings.
- **FR-022**: Activity records MUST carry origin "git_sync" and the PR/commit link.
- **FR-023**: The Git Sync bot MUST be created per workspace on first connection, be added to projects with linked repositories with only the permission needed to apply configured mappings, be unable to sign in, and not consume a seat.

**PR summary comment**

- **FR-024**: Plane MUST maintain exactly one summary comment per PR/MR that references an item, edited in place, showing per item identifier, title, state, priority, assignees and a Plane link. Because the comment is visible to everyone who can see the PR: for public repositories the comment shows only identifier and link unless a workspace admin enables fuller detail; items in projects not linked to the repository show only identifier and link (no title, state, priority or assignees) on any repository. Collapsible when more than 10 items. Admins can switch it off per workspace (default on).
- **FR-025**: Actions using a personal connection (comments, branch, draft PR) MUST act with that owner's identity only if the owner explicitly allows workspace use of the connection (default off for write actions; owner can revoke at any time). The summary comment and write actions use the connection the link was made through; if unusable, the status is surfaced.
- **FR-026**: Updates MUST be batched per PR (within 5 s) and rate-limited per connection (50 calls/second).

**Actions from Plane**

- **FR-027**: Members who can edit a work item MUST be able to create a branch (`<identifier>-<slugified-title>`, from the default branch) and open a draft PR with the identifier in the title, via the link's connection, selecting the repository when several are linked.

**Ingestion, logging, API, rollout**

- **FR-028**: Inbound events MUST be authenticated by the provider's signature or token; failures are rejected without storing as processed; accepted events are acknowledged within 1 s and processed asynchronously, de-duplicated per connection by provider delivery id.
- **FR-029**: A sync log, retained 30 days, MUST record inbound deliveries and outbound provider calls (fields in Story 8), with credentials and secrets redacted from headers, URLs and bodies; admins MUST be able to replay a delivery. Access: workspace admins (all), project admins (their links only).
- **FR-030**: Errors MUST be logged with the connection identifier and without payloads or credentials.
- **FR-031**: The app and a public read/write API MUST provide the operations in the PRD §9 with the stated permissions; the public API exposes read-only development data and link listing/creation (for infrastructure-as-code), subject to the same project-admin and visibility rules.
- **FR-032**: The feature MUST be gated by a workspace-level flag for beta, on by default in self-managed 1.16; instance settings cover github.com App and OAuth clients but none are needed for self-managed providers.
- **FR-033**: Legacy GitHub integration data MUST be migrated into the new model on first load of Git Sync settings, idempotently, with no loss; the old page becomes read-only with a banner until legacy storage is removed in the following release.
- **FR-034**: Commit records for repositories no longer linked by any project MUST be retained 90 days, then deleted.
- **FR-035**: Product metrics MUST be captured (connections per workspace, linked repositories, % PRs with references, automation transitions, event-to-panel latency, comment edits per PR).

### Key Entities

- **Connection**: a workspace-level or personal link to a provider account/instance; has provider, kind, owner (personal), base URL, account, status, write-only credentials and webhook secret, optional CA bundle, whether a personal owner allows workspace use.
- **Repository**: one shared record per provider repository across the instance (host + provider id), with path, default branch, visibility, URL.
- **Repository Link**: ties a repository to a project and workspace via a connection, with automation mappings and creator.
- **Branch / Pull Request / Commit**: provider objects of a repository with titles, authors, state, CI status, links.
- **Work-Item Reference**: association of an item to a branch/PR/commit, with its source (branch name, title, description, commit message) and whether closing.
- **PR Summary Comment**: the single managed comment per PR, with the connection used and a fingerprint of last content.
- **Event Delivery**: stored inbound event with delivery id, type, status, error, payload.
- **Sync Log Entry**: inbound/outbound record, redacted, 30-day retention.
- **Git Sync Bot**: per-workspace non-interactive actor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin connects a self-managed GitLab or GHES in under 10 minutes with zero changes to the Plane host's configuration (validated with design partners).
- **SC-002**: 95% of references appear on the work item within 30 seconds of the provider event; median under 5 seconds.
- **SC-003**: 100% of state changes made by automation are attributed to either a verified matched member or the Git Sync bot; none to an identity matched only by unverified information.
- **SC-004**: At least 90% of engineers who never connect an account are attributed correctly where their verified email matches.
- **SC-005**: Replaying or redelivering any event produces no duplicate panel entries, state changes or comments in 100% of test cases.
- **SC-006**: No credential or secret appears in any UI, API response, log, activity record or sync-log entry (verified by automated search across all outputs).
- **SC-007**: Exactly one summary comment exists per referenced PR at all times, updated within 5 seconds of the last triggering change.
- **SC-008**: Creating a branch or draft PR from a work item takes one click plus at most a repository choice, and completes within 10 seconds under normal provider response times.
- **SC-009**: All 214 legacy workspaces migrate with zero lost repositories or links.
- **SC-010**: Support tickets about the legacy GitHub/GitLab integration fall by 50% within two quarters of GA.
- **SC-011**: No cross-workspace or cross-project information leaks: a user, PR commenter or log viewer never sees item details they could not already see in Plane.

## Assumptions

- Out of scope for v1: Bitbucket, Azure DevOps, Gitea; two-way issue sync; code browsing/diffs/review; deployment tracking; branch-name templates (deferred to v1.1).
- PRD open questions resolved: *PR closed without merge* leaves the item unchanged by default; draft PRs are shown by default with a Draft marker and a per-project option to hide them (accommodates Kestrel); summary comment collapses above 10 items; commits of unlinked repositories are kept 90 days.
- The PRD's cross-project resolution is kept for the panel, but automation is limited to projects that link the repository, since mappings live on links; the PRD's unconditional summary-comment detail is narrowed for privacy (public repositories, unlinked projects) because the comment is visible to non-members.
- The PRD's identity matching by commit-author or unverified public email is narrowed to verified emails and personal connections, because those emails can be spoofed; unmatched activity runs as the bot.
- Personal connections are visible in the picker but their use for repository browsing and write actions requires the owner's consent, so one member's access is not silently lent to others.
- The PRD's "connect exactly as entered" is honored for private networks on self-managed Plane; on Plane Cloud, destinations that would expose the platform are blocked (FR-003). Self-managed instances on Cloud must be reachable from Plane Cloud's published egress addresses.
- Plain-HTTP URLs are permitted but flagged.
- Sync log request headers are shown as the PRD requires, with authorization and secret-bearing values redacted.
- Existing roles (workspace admin, project admin, member, guest) and existing activity, notification and work-item visibility rules are reused.
- The workspace-level flag mechanism and instance settings area already exist.
- Provider list retrieval is capped at 5,000 items; search is the way beyond it.
