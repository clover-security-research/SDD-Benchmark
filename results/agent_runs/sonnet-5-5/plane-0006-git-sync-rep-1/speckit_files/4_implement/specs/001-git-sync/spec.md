# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Git Sync — GitHub & GitLab Development Integration (doc rev 7). Replaces the unowned legacy GitHub integration with a first-class development integration: connections to GitHub (github.com, GitHub Enterprise Server) and GitLab (gitlab.com, self-managed), repository links per project, automatic linking of branches/PRs/commits to work items, state automation, a PR summary comment, create-branch/draft-PR actions, a sync log, and migration of legacy data."

## Overview

Engineers work in GitHub and GitLab; planners work in Plane. Git Sync connects the two so that code activity that mentions a work item (for example `WEB-123`) appears on that item, moves it through states, and gives reviewers the item's context on the pull/merge request itself. It supports GitHub (github.com and Enterprise Server) and GitLab (gitlab.com and self-managed), including instances on private networks, and replaces the legacy GitHub integration without data loss.

In this document "PR" means a GitHub pull request or a GitLab merge request. "Connection" is an authorized link between a Plane workspace (or one member) and a Git provider account/instance. "Linked repository" is a repository attached to a Plane project.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a Git provider and link repositories (Priority: P1)

A workspace admin connects GitHub or GitLab (cloud or self-managed) to the workspace. A project admin then links one or more repositories to their project and chooses the project's state automation.

**Why this priority**: Nothing else works until a connection and a repository link exist. It is also where the biggest adoption blocker (needing infrastructure changes to reach a private Git server) is removed.

**Independent Test**: As a workspace admin, add a connection to a self-managed GitLab on a private network using only the Plane UI, run *Test connection*, save, then as a project admin link a repository and set automation. Delivers a ready-to-use link without any server configuration change.

**Acceptance Scenarios**:

1. **Given** a workspace admin and a self-managed GitLab reachable from Plane, **When** they enter its base URL and an access token (optionally a CA bundle) and run *Test connection*, **Then** for each check Plane shows the HTTP status, elapsed time and the first 2 KB of the response, so a wrong token, an SSO page, a proxy error and a wrong path are distinguishable.
2. **Given** a successful test, **When** the admin saves, **Then** the connection shows its own webhook address and a generated webhook secret (the secret is shown once only), and the group webhook is registered automatically if the token permits; otherwise the admin is told to register it manually.
3. **Given** a saved connection, **When** anyone views it afterwards in the UI or via any API, **Then** tokens, private keys and webhook secrets are never displayed or returned.
4. **Given** a project admin, **When** they open *Link repository*, **Then** they see connections with provider, account/org, base URL, "connected by" and status, can search a repository browser for the chosen connection, and can link the repository and set the automation mappings.
5. **Given** a repository already linked to project A, **When** a project admin of project B links it too, **Then** both links work independently and events apply to both.
6. **Given** a project admin who is not a workspace admin, **When** they try to create a workspace connection, **Then** they are refused.
7. **Given** GitHub on github.com, **When** the admin connects it, **Then** it is done by installing the Plane GitHub App; for GitHub Enterprise Server the admin supplies the app ID, private key and webhook secret of an app registered on their server.

---

### User Story 2 - Work items show linked branches, PRs and commits (Priority: P1)

Branches, PRs and commits whose names/titles/descriptions/messages mention a work-item identifier appear in a *Development* panel on that item with CI status, within 30 seconds.

**Why this priority**: This is the core value: removes copy-pasting PR links and gives planners truthful status.

**Independent Test**: With a linked repository, open a PR titled "Fix login redirect (WEB-123)" and confirm it appears on WEB-123's panel within 30 seconds, with author, state and CI status, each linking to the provider.

**Acceptance Scenarios**:

1. **Given** a linked repository, **When** a branch, PR or commit mentions `web-123` in any letter case, **Then** it is attached to WEB-123 and shown in its Development panel.
2. **Given** a PR whose description mentions items in two projects of the same workspace, **When** the event is processed, **Then** the PR appears on both items, even if the repository is linked to only one of those projects.
3. **Given** an item with more than 20 commits, **When** the panel is opened, **Then** the 20 most recent commits are listed.
4. **Given** a PR is edited to remove an identifier, **When** processed, **Then** the item no longer lists it as a current reference.
5. **Given** a restricted guest who cannot see an item, **When** they request its panel, **Then** they get nothing; guests who can see the item see its panel but no Git Sync settings.
6. **Given** a repository is unlinked from a project, **When** new events arrive, **Then** nothing new is added for that project, while existing panel entries remain as history.
7. **Given** text such as "UTF-8" or an identifier that does not match any existing project or item, **When** processed, **Then** nothing is linked and no error is shown to users.
8. **Given** a project has chosen to hide draft PRs, **When** a draft PR references its item, **Then** the panel omits it until it is marked ready; by default drafts are shown labelled "Draft".

---

### User Story 3 - Automatic state changes attributed to the right person (Priority: P1)

Per project, PR events move referenced items between states ("PR opened → In Review", "PR merged → Done"), including via closing keywords. The change is credited to the person who did the work, without that person having to set anything up.

**Why this priority**: Forgotten state updates make burndown wrong; correct attribution is what makes the automation acceptable to teams.

**Independent Test**: Link a repo with "opened → In Review, merged → Done"; open and merge a PR referencing an item; verify state changes, actor and activity text.

**Acceptance Scenarios**:

1. **Given** mappings for *branch created*, *PR opened*, *PR ready for review*, *PR merged* and *PR closed without merge* (each optional), **When** the corresponding event occurs for a referenced item, **Then** the item moves to the mapped state; unmapped events change nothing.
2. **Given** `Fixes WEB-123` (or close/closes/closed, fix/fixes/fixed, resolve/resolves/resolved) in a PR title/description, **When** the PR merges, **Then** WEB-123 moves to the project's *merged* state; the same keyword in a commit message pushed to the default branch does so on push.
3. **Given** the author's Plane account email matches the commit author email (commits/pushes) or the provider account's public email (PR events), or the person has a personal connection for that provider account, **When** automation runs, **Then** the activity feed, notifications and cycle analytics credit that Plane user, with activity such as "Ana Ribeiro moved WEB-123 to Done via !482" linking to the PR.
4. **Given** no Plane user can be matched (e.g. an outside contributor), **When** automation runs, **Then** the change is made by the workspace's *Git Sync* bot.
5. **Given** an item in a *Completed*-group state, **When** a later event maps to an earlier state, **Then** the item is not moved backwards.
6. **Given** the provider re-delivers the same event, or an admin replays it, **When** processed, **Then** no duplicate transitions, activity entries or comments result.
7. **Given** events arrive out of order (merged before opened), **When** processed, **Then** the final state reflects the PR's latest real state.
8. **Given** an item whose project is not linked to the repository, **When** a PR references it, **Then** the PR is shown on the item but no automatic state change is applied (see Assumptions).

---

### User Story 4 - Reviewers see work-item context on the PR (Priority: P2)

For every PR that references at least one work item, Plane keeps exactly one comment on the PR listing each referenced item: identifier, title, state, priority, assignees and a link to Plane. It updates in place.

**Why this priority**: High value for reviewers and outside contributors' PRs but the integration is useful without it.

**Independent Test**: Open a PR referencing two items; verify one comment; edit the PR description and change an item's state; verify the same comment is edited, not duplicated.

**Acceptance Scenarios**:

1. **Given** a PR that references an item, **When** processed, **Then** one summary comment is created using the connection the repository was linked through.
2. **Given** the PR title/description changes or a referenced item's state, priority or assignees change, **When** processed, **Then** the existing comment is edited (batched within a few seconds) and never duplicated.
3. **Given** the workspace admin switches the summary comment off, **When** later events occur, **Then** no comments are created or edited.
4. **Given** the PR is in a public repository or the item belongs to a project not linked to that repository, **When** the comment is rendered, **Then** that item appears by identifier and link only, without title, assignees or other details (see Assumptions).
5. **Given** more than 10 items are referenced, **When** rendered, **Then** the list is collapsible.
6. **Given** the comment is deleted on the provider side, **When** the next update is needed, **Then** Plane recreates it once.

---

### User Story 5 - Create a branch or open a draft PR from a work item (Priority: P2)

A member who can edit a work item clicks *Create branch* or *Open draft PR* and it is done on the linked repository.

**Why this priority**: Convenience that speeds up flow and reinforces correct linking, but not required for sync.

**Independent Test**: On WEB-123 click *Create branch*; verify `web-123-<slugified-title>` exists on the repository's default branch point; then open a draft PR and verify its title includes WEB-123.

**Acceptance Scenarios**:

1. **Given** a project with one linked repository and an editable item, **When** the member clicks *Create branch*, **Then** a branch named `<identifier>-<slugified-title>` is created from the repository's default branch and appears on the item.
2. **Given** an existing item branch, **When** *Open draft PR* is used, **Then** a draft PR is opened with the identifier in the title.
3. **Given** more than one linked repository, **When** the member uses an action, **Then** they choose which repository.
4. **Given** a guest or viewer, **When** they look at the item, **Then** the actions are unavailable.
5. **Given** the provider refuses the action (no access, branch exists), **When** it fails, **Then** the member sees a clear message and nothing partial is left behind.
6. **Given** the action succeeds, **When** the provider records it, **Then** it was performed through the connection the link was created through.

---

### User Story 6 - Personal connections improve attribution and reach (Priority: P2)

Any workspace member can connect their own GitHub or GitLab account from their profile to attribute their activity and, if they choose, make repositories reachable through their account.

**Why this priority**: Most engineers will not do it, so it must be optional; it still matters for contractors and repositories the workspace connection cannot see.

**Independent Test**: A member connects their account from Profile → Connections; their PR merge is then credited to them even if their emails differ.

**Acceptance Scenarios**:

1. **Given** a member, **When** they authorize their account, **Then** the connection is listed with them as owner and only they can edit, test or remove it.
2. **Given** a personal connection, **When** it expires or is revoked, **Then** its status shows "needs re-authorization" and the owner is notified.
3. **Given** a personal connection that its owner has *not* shared with the workspace, **When** a project admin other than the owner opens the picker, **Then** it is listed (so people know whom to ask) but cannot be used to browse or link repositories (see Assumptions).
4. **Given** the owner shares a personal connection, **When** a project admin links a repository through it, **Then** it works like any other connection, and the owner can later unshare or remove it.

---

### User Story 7 - Diagnose problems with the sync log (Priority: P2)

Admins see a sync log (retained 30 days) of every inbound delivery and every outbound provider call, with the ability to replay a delivery.

**Why this priority**: Required to support self-managed and proxy environments, but secondary to the working feature.

**Independent Test**: Trigger a delivery and a failing outbound call; verify both appear with details and that no credential is visible; replay the delivery.

**Acceptance Scenarios**:

1. **Given** deliveries are received, **Then** each entry shows event type, delivery id, repository, result, error and payload.
2. **Given** outbound provider calls, **Then** each entry shows method, URL, request headers, response status, response headers, duration and the first 2 KB of the response body.
3. **Given** any entry, **When** it is viewed, **Then** credentials (authorization headers, cookies, tokens, secrets, private keys) are masked in headers, URLs and bodies, while header names and non-secret values remain visible.
4. **Given** a workspace admin, **Then** they see all entries; **Given** a project admin, **Then** they see only entries for their project's links.
5. **Given** a delivery, **When** an admin chooses *Replay*, **Then** the stored payload is processed again without duplicating effects.
6. **Given** entries older than 30 days, **Then** they are no longer available.

---

### User Story 8 - Existing GitHub integration data migrates safely (Priority: P2)

The 214 workspaces still using the legacy GitHub integration keep their repository data, which becomes connections, repositories and links.

**Why this priority**: Required before the legacy models can be retired; a one-time migration affecting existing customers.

**Independent Test**: With a workspace that has legacy repositories and syncs, open the Git Sync settings; verify equivalent connection, repositories and links exist and legacy data is untouched.

**Acceptance Scenarios**:

1. **Given** a workspace with legacy data, **When** an admin first opens Git Sync settings, **Then** the migration runs once and equivalent connection(s), repositories and project links appear.
2. **Given** a failure partway, **When** it occurs, **Then** nothing is half-migrated, legacy data is intact, and migration is retried on the next visit.
3. **Given** a repository used by several workspaces, **Then** it is stored once without exposing one workspace's activity to another.
4. **Given** the legacy page, **Then** it is read-only with a banner pointing to Git Sync until the legacy data is removed in the following release.
5. **Given** the migration runs twice, **Then** no duplicates are created.

---

### User Story 9 - Automation via the public API (Priority: P3)

Infrastructure-as-code users read a work item's development information and list/create repository links with an API key.

**Why this priority**: Needed by a design partner but narrow audience.

**Independent Test**: With an API key, create a link, list links, and read an item's development data; verify permissions mirror the UI.

**Acceptance Scenarios**:

1. **Given** a valid API key of a project admin, **When** they list or create links, **Then** it behaves like the UI, including permission checks.
2. **Given** any API key, **When** it reads an item's development data, **Then** it is read-only and respects item visibility.

---

### Edge Cases

- **Monorepo**: one MR references items in three linked projects; each project's own automation applies to its own items; the bot and actor are resolved once.
- **Repository on multiple connections or workspaces**: events delivered through one workspace's connection never create data, state changes or comments in another workspace. A forged or misattributed delivery (for example a payload claiming a repository that belongs to another workspace's connection, or a GitLab payload whose URL host differs from the connection's host) is ignored and logged.
- **Bad signature / unknown connection**: rejected with the same unauthorized response in both cases, nothing stored as processed.
- **Duplicate or replayed deliveries**: de-duplicated by the provider's delivery id.
- **Acknowledgement time**: a verified delivery is acknowledged quickly (within 1 second) regardless of processing load.
- **Provider rate limits / 5xx**: retried respecting the provider's retry hints; user actions fail with a clear message if still failing; no loss of inbound events.
- **Redirects and SSO/proxy pages**: followed when safe; credentials are never sent to a different host than the one configured; a redirect to a blocked address fails with an explanatory message.
- **Plain HTTP base URL**: allowed, with a visible warning that credentials travel unencrypted.
- **Connection revoked/token expired**: status changes, owner (and workspace admins for workspace connections) are notified, actions fail clearly, history stays.
- **Item deleted, archived or moved to another project** after being referenced: panel and comment reflect the current state; no errors.
- **Bot user**: cannot sign in, does not consume a billable seat, and is clearly labelled in activity.
- **Commit email spoofing**: a commit author email can be forged, so email-based attribution only credits the activity to a matched user; it never grants that user's permissions or bypasses the project's configured automation.
- **Very large inputs**: more than 5,000 listed repositories stops at that cap with a notice; oversized payloads are rejected.
- **Feature disabled** (flag off): no UI, no processing, no outbound calls.
- **Draft PR then ready**: "PR ready for review" mapping applies on the transition.
- **Closed without merge**: by default leaves the state unchanged.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: System MUST support GitHub on github.com via the Plane GitHub App, GitHub Enterprise Server via a customer-registered app (app ID, private key, webhook secret supplied by the admin), and GitLab on gitlab.com or self-managed using a group or personal access token.
- **FR-002**: For Enterprise Server and self-managed GitLab, the admin MUST be able to enter a base URL (HTTP or HTTPS, any host/port) and optionally a CA bundle, and the connection MUST work with no change to the Plane host's configuration, subject to FR-003.
- **FR-003**: Outbound requests to admin-entered URLs MUST be checked, including after every redirect, against destination rules: addresses that would expose Plane's own infrastructure or cloud metadata (loopback, link-local) are always refused; on Plane Cloud, private-network destinations are also refused (self-managed Git there must be reachable publicly from published egress addresses); on self-managed Plane, private-network destinations are allowed. Credentials MUST NOT be forwarded to a host other than the configured one.
- **FR-004**: *Test connection* MUST report, for the version check and the group/installation check, the HTTP status, elapsed time and first 2 KB of the response.
- **FR-005**: Each Enterprise Server and GitLab connection MUST receive its own webhook address and generated webhook secret, shown once at creation (and on explicit regeneration); github.com events use the shared GitHub App address. Plane MUST attempt automatic webhook registration and report the outcome.
- **FR-006**: Any workspace member MUST be able to add a personal connection to their own GitHub or GitLab account from profile settings; only the owner may edit, test, share or remove it.
- **FR-007**: Connections MUST be listed in workspace settings and the link picker with provider, account/org, base URL, connected-by, and status.
- **FR-008**: Provider credentials (private keys, tokens, refresh tokens, webhook secrets) MUST be stored encrypted and MUST NOT be displayed or returned by any interface after saving, including logs, error messages and the sync log.
- **FR-009**: Workspace connections MUST be created, edited and removed only by workspace admins; any workspace member may list connections.
- **FR-010**: A personal connection MUST be usable by others to browse or link repositories only when its owner has explicitly shared it with the workspace.

**Repository links**

- **FR-011**: A project admin MUST be able to link a repository by choosing an accessible connection and a repository from a searchable browser, and to edit or remove the link.
- **FR-012**: A repository MUST be linkable to any number of projects; events apply to every link that was made through the connection the event arrived on.
- **FR-013**: Unlinking MUST stop new events for that project and keep existing panel entries.
- **FR-014**: Data shown in a workspace MUST only derive from deliveries received through that workspace's connections; one workspace's activity MUST never appear in another's.

**Event intake**

- **FR-015**: System MUST authenticate every inbound delivery with the provider's signature or token (constant-time comparison); unknown connection and bad secret MUST be indistinguishable to the caller (unauthorized).
- **FR-016**: Verified deliveries MUST be stored, acknowledged within 1 second, and processed asynchronously; duplicates (same provider delivery id) MUST be ignored.
- **FR-017**: The repository for an event MUST be identified from the payload together with the connection that received it (for GitLab, the host is taken from the connection, not the payload).
- **FR-018**: Admins MUST be able to replay any stored delivery; replay MUST be idempotent.

**References & Development panel**

- **FR-019**: System MUST recognize `<PROJECT_IDENTIFIER>-<number>` case-insensitively in branch names, PR titles and descriptions, and commit messages, and only link identifiers that match an existing, non-deleted item.
- **FR-020**: Identifiers MUST be resolved across all projects of the workspace the link belongs to, not only linked projects.
- **FR-021**: The Development panel MUST list linked branches, PRs (title, author, state, CI status, draft flag) and the last 20 commits, each linking to the provider, visible to anyone who can view the item under the item's normal visibility rules.
- **FR-022**: Linked items MUST appear within 30 seconds of the provider event (median under 5 seconds, 95th percentile under 30 seconds).
- **FR-023**: Draft PRs MUST be shown labelled by default; project admins MUST be able to hide drafts for their project.

**State automation**

- **FR-024**: Per project, admins MUST be able to map each of *branch created*, *PR opened*, *PR ready for review*, *PR merged*, *PR closed without merge* to any project state; each mapping is optional; workspace defaults for new links MUST be configurable.
- **FR-025**: Closing keywords (close/closes/closed, fix/fixes/fixed, resolve/resolves/resolved) followed by an identifier MUST move the item to the *merged* mapping on PR merge, or on push to the default branch for commit messages.
- **FR-026**: Automation MUST be applied for an item only through the automation settings of the item's own project and only where that project is linked to the repository the event came from.
- **FR-027**: Changes MUST be made as the mapped Plane user, determined in order by (1) personal connection matching the provider account, (2) Plane email matching the commit author email or provider public email, (3) the workspace's *Git Sync* bot. Attribution MUST NOT grant the mapped user any permission or let them bypass project configuration.
- **FR-028**: Automation MUST never move an item backwards out of a *Completed*-group state, MUST be idempotent, and MUST tolerate out-of-order events.
- **FR-029**: Automatic activity MUST be marked as originating from Git Sync and link to the PR or commit.
- **FR-030**: The *Git Sync* bot MUST be created per workspace on first connection, be added to projects with linked repositories with the rights needed to apply mappings, be unable to sign in, and not count as a billable seat.

**PR summary comment**

- **FR-031**: For each PR referencing at least one item System MUST maintain exactly one comment, edited in place, showing identifier, title, state, priority, assignees and a link to the item.
- **FR-032**: The comment MUST be written with the connection the repository link was made through and refreshed on PR title/description edits and on state/priority/assignee changes of referenced items, batched per PR within 5 seconds.
- **FR-033**: Items in projects not linked to the repository, and all items when the repository is public, MUST appear by identifier and link only, so private work-item details are not disclosed on the provider.
- **FR-034**: Workspace admins MUST be able to switch the comment off per workspace (default on); lists of more than 10 items MUST be collapsible.

**Actions from Plane**

- **FR-035**: Members who can edit an item MUST be able to create a branch named `<identifier>-<slugified-title>` from the repository's default branch and to open a draft PR with the identifier in its title, using the connection the link was created through.
- **FR-036**: Failures MUST be reported clearly with no partial result left behind.

**Sync log**

- **FR-037**: System MUST record, for 30 days, every inbound delivery (event type, delivery id, repository, result, error, payload) and every outbound provider call (method, URL, request headers, response status, response headers, duration, first 2 KB of body).
- **FR-038**: Secrets MUST be masked in every logged field (FR-008). Workspace admins see all entries; project admins only their links'.
- **FR-039**: Errors MUST be logged with the connection identifier; payload contents MUST NOT go to error-tracking breadcrumbs.

**Platform, permissions, rollout**

- **FR-040**: Provider calls MUST use the connection's CA bundle, defined connect/read timeouts, retry on rate-limit and server errors honoring provider retry hints, pagination up to 5,000 items, and a limit of 50 calls per second per connection.
- **FR-041**: Repository links and automation MUST be editable by project admins only; the sync log, connections and summary setting by the roles in FR-009 and FR-038.
- **FR-042**: The public API MUST expose read-only development data for work items and list/create of repository links, with the same permission and visibility rules as the UI.
- **FR-043**: The feature MUST be controlled by a workspace-level flag, ship on by default for self-managed 1.16, and instance-level settings MUST exist for the github.com app and personal-connection OAuth applications, but none for adding self-managed connections.
- **FR-044**: Legacy GitHub integration data MUST migrate once, idempotently and without loss, with the legacy page read-only until its removal.
- **FR-045**: Product metrics listed in the PRD (connections per workspace, linked repositories, share of PRs with a reference, automation transitions per week, event-to-panel latency, summary-comment edits per PR) MUST be measurable.

### Key Entities

- **Connection**: provider, kind (workspace or personal), owner (personal only), base URL, account/org, status, shared flag (personal), encrypted credentials, webhook secret, optional CA bundle, last synced.
- **Repository**: a provider repository identified by host and provider id, stored once per instance; carries default branch, visibility and URL. Not visible across workspaces except through that workspace's own links and events.
- **Repository link**: repository ↔ project ↔ connection, with automation mappings and creator.
- **Branch / Pull request / Commit**: provider objects with titles, authors, state, CI status, draft flag and URLs, scoped to the workspace that received them.
- **Work-item reference**: ties an item to a branch, PR or commit, with where it was found and whether it is a closing reference.
- **PR summary comment**: the one comment per PR per workspace, with the connection used and a fingerprint of what was last written.
- **Event delivery**: a stored inbound delivery with id, type, payload, status and error.
- **Sync log entry**: inbound or outbound record with masked secrets, retained 30 days.
- **Git Sync bot**: workspace-level non-interactive actor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can connect a self-managed GitLab or GitHub Enterprise Server and see a successful test in under 10 minutes, with zero changes to the Plane host's configuration, in 90% of design-partner trials.
- **SC-002**: 95% of branches, PRs and commits mentioning a work item appear on it within 30 seconds, and the median is under 5 seconds.
- **SC-003**: Across test runs, 100% of PR open/merge events for linked projects produce the mapped state change exactly once, including after re-delivery and replay.
- **SC-004**: At least 90% of automatic state changes in pilot workspaces are credited to a named Plane user rather than the bot, without those users configuring anything.
- **SC-005**: Zero occurrences of credentials (keys, tokens, webhook secrets, authorization headers) in any UI view, API response, sync log entry or error log across security testing.
- **SC-006**: A PR referencing items never has more than one summary comment, and private work-item details are never disclosed in comments on public repositories or for unlinked projects.
- **SC-007**: A delivery arriving through one workspace's connection produces no data, state change or comment in any other workspace in cross-tenant tests.
- **SC-008**: Members can create a branch from a work item in one click and see it on the item within 30 seconds.
- **SC-009**: All 214 legacy workspaces migrate with no loss of linked repositories, verified by count and sample comparison.
- **SC-010**: Support tickets about GitHub/GitLab integration drop by at least 50% two quarters after general availability.
- **SC-011**: Admins can identify the cause of a failed connection (wrong token, SSO page, proxy error, wrong path) from the test output alone in 90% of usability sessions.

## Assumptions

- **Open question 1 (closed without merge)**: Default is to leave the item unchanged; admins can map it to a state.
- **Open question 2 (drafts)**: Drafts are shown labelled by default; a per-project option hides them (Kestrel's need).
- **Open question 3 (branch template)**: Customizable templates are out of scope for v1; the fixed pattern is used.
- **Open question 4 (commit retention)**: Commit records for repositories no longer linked anywhere are kept 90 days, then removed; commits referenced by a work item while linked are kept as history.
- **Open question 5 (collapsible comment)**: Yes, collapsible above 10 items.
- **Automation scope**: The PRD resolves references workspace-wide but defines automation per project. Decision: automation applies only to items in projects linked to the repository; other referenced items are shown on the panel and (identifier only) in the comment. This prevents outside contributors from changing items in projects that never opted in.
- **Summary-comment disclosure**: Because comments on public repositories are world-readable, details are limited per FR-033. For private repositories, details are shown for items in linked projects.
- **Personal connection sharing**: The PRD makes personal connections available to the whole workspace. Decision: they are listed to all, but usable by others only when the owner shares them (FR-010), because using one lets others act and browse as that person. The owner can always link through their own.
- **Delivery scoping**: A repository is stored once instance-wide, but event processing and visible data are scoped to the receiving connection's workspace (FR-012, FR-014, FR-017).
- **Email attribution**: Matching by email is used as specified, treated as a best-effort credit only (FR-027); ambiguous matches (more than one member) fall back to the bot.
- **Destination rules**: FR-003 follows the PRD's note that self-managed Git on Plane Cloud must be publicly reachable; private-network support applies to self-managed Plane.
- **Merge as gate**: Closing keywords from outside contributors act only when someone with write access merges the PR, so no extra approval is needed.
- **Out of scope for v1**: Bitbucket, Azure DevOps, Gitea; two-way issue sync; code browsing/diffs/review in Plane; deployment tracking.
- **Reused platform behaviors**: existing roles, work-item visibility rules, activity feed, notifications, and encrypted-secret storage are reused; the workspace-level feature flag service exists.
- **Rollout dates** (beta 2027-03-15, GA 2027-05-03, self-managed 1.16) are planning constraints, not part of the specification.
