# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Git Sync — GitHub & GitLab Development Integration" (doc rev 7, 2026-12-07, epic DEV-1460). Replace Plane's unowned, one-way GitHub integration with a development integration for GitHub (github.com and GitHub Enterprise Server) and GitLab (gitlab.com and self-managed): workspace and personal connections, repository links, automatic linking of branches, pull/merge requests and commits to work items, state automation, a PR summary comment, "Create branch" and "Open draft PR" actions, and a sync log.

**Terms**: "PR" means a GitHub pull request or a GitLab merge request. "Work item" and "item" mean a Plane issue. "Linked project" means a Plane project that has linked the repository in question. "Outside contributor" means a PR author who does not have write access to the repository, as reported by the provider. PRD references (for example "PRD FR-11") point to the source document; where this specification departs from it, the change is listed under [Departures from the PRD](#departures-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See development work on the work item (Priority: P1)

A workspace admin connects GitHub or GitLab, a project lead links a repository to their project, and from then on every branch, PR and commit that mentions a work-item identifier such as `WEB-123` appears in the Development panel of that item, with its state and CI status.

**Why this priority**: This is the foundation of every other story, and it alone removes the copy-paste of PR links that the feature exists to replace.

**Independent Test**: Connect a gitlab.com group, link one repository to a project, open a merge request titled "Fix login redirect (WEB-123)", and confirm it appears on `WEB-123` within 30 seconds.

**Acceptance Scenarios**:

1. **Given** a workspace admin with a valid GitLab group token, **When** they add the connection, test it and save it, **Then** the connection is listed as active, the webhook secret is shown once, and the group webhook is registered automatically if the token allows it (otherwise manual instructions are shown).
2. **Given** an active connection that makes a repository available, **When** a project admin links that repository, **Then** new branches, PRs and commits that mention an identifier appear on the matching items.
3. **Given** a repository linked to projects `WEB` and `API`, **When** one PR mentions `WEB-1` and `API-2`, **Then** the PR appears on both items.
4. **Given** a PR on a linked item, **When** its state or CI status changes at the provider, **Then** the Development panel shows the new value.
5. **Given** a guest who may only see items they created, **When** they request the Development panel of another item, **Then** access is refused exactly as it is for the item itself.
6. **Given** a saved connection, **When** any user views or fetches it, **Then** no token, private key or webhook secret is included.

---

### User Story 2 - Connect a Git server on a private network (Priority: P1)

The IT lead of a company running self-managed Plane adds their internal GitLab or GitHub Enterprise Server by entering its base URL and credentials, with no change to the Plane host. If something is wrong, the test result tells them what.

**Why this priority**: 62% of surveyed self-managed instances run a self-managed Git server, and needing an infrastructure change is the stated reason such customers would not adopt.

**Independent Test**: On a self-managed Plane with default configuration, connect a GitLab server on a private address that uses an internal certificate authority, and link a repository.

**Acceptance Scenarios**:

1. **Given** self-managed Plane with default configuration, **When** a workspace admin enters `https://git.halvorsen.local`, which resolves to a private address, **Then** the test succeeds and the connection can be saved.
2. **Given** a server with an internally issued certificate, **When** the admin uploads the matching CA bundle, **Then** the connection succeeds with certificate verification still on.
3. **Given** a wrong token, a wrong path, a proxy error page or an SSO sign-in redirect, **When** the admin tests the connection, **Then** each case gives a distinguishable result.
4. **Given** a base URL that resolves to the Plane host itself, a cloud metadata address or one of Plane's own backing services, **When** the admin tests or saves it, **Then** it is refused without a request being sent.
5. **Given** Plane Cloud, **When** an admin enters a base URL that resolves to any non-public address, **Then** it is refused.
6. **Given** a saved connection, **When** an admin changes its base URL to another server without entering credentials again, **Then** the change is refused and the stored credentials are not sent anywhere.

---

### User Story 3 - Work items move by themselves, credited to the right person (Priority: P1)

A project lead maps PR events to states. When an engineer opens a PR the item moves to *In Review*, and when it is merged the item moves to *Done*, with the activity feed crediting the person who did it.

**Why this priority**: Accurate state is what makes cycle burndown trustworthy; it is the main outcome planners are asking for.

**Independent Test**: Map *PR opened → In Review* and *PR merged → Done*, open and merge a PR that names an item, and check the item's state and activity after each step.

**Acceptance Scenarios**:

1. **Given** those mappings and an engineer matched to a Plane member, **When** they open and then merge a PR titled "Fix login redirect (WEB-123)", **Then** `WEB-123` moves to *In Review* and then *Done*, and the activity reads "Ana Ribeiro moved WEB-123 to Done via !482".
2. **Given** a provider account matched to nobody, **When** its PR is merged, **Then** the item still moves, the actor is the *Git Sync* bot, and the activity names the provider account.
3. **Given** a commit whose author email was set to a colleague's address, **When** it is pushed with `Fixes WEB-123`, **Then** the change is credited to the account that pushed, never to the colleague.
4. **Given** an item in a *Completed*-group state, **When** any mapped event occurs, **Then** its state does not change.
5. **Given** an event already processed, **When** the provider delivers it again or an admin replays it, **Then** no second state change, activity or notification is produced.
6. **Given** a PR that mentions an item of a project that has not linked the repository, **When** it is merged, **Then** that item's state does not change.

---

### User Story 4 - Ticket context on the PR (Priority: P2)

A reviewer opens a PR and sees one Plane comment listing the referenced items, kept current, so they know what the change is for without leaving the code host. Nothing from the workspace is published to people it was not meant for.

**Why this priority**: Requested by design partners and valuable to reviewers, but dependent on linking being in place.

**Independent Test**: Open a PR in a private linked repository referencing two items, then edit the PR and change an item's state; confirm a single comment is edited in place. Repeat in a public repository and confirm item details are absent.

**Acceptance Scenarios**:

1. **Given** a private repository linked to `WEB`, **When** a PR references `WEB-123`, **Then** one comment shows its identifier, title, state, priority, assignees and link.
2. **Given** that comment, **When** the PR's references or the item's state change, **Then** the same comment is edited.
3. **Given** a public repository with default settings, **When** a PR references `SDK-88`, **Then** the comment shows only the identifier and link.
4. **Given** the `SDK` project admin has allowed item details in this public repository, **When** a PR references `SDK-88`, **Then** title, state and priority are also shown.
5. **Given** a PR in a private repository that references an item of a project that has not linked it, **Then** the comment shows only that item's identifier and link; in a public repository the item is not mentioned at all.
6. **Given** the workspace has switched the comment off, **When** a PR references an item, **Then** no comment is posted or edited.

---

### User Story 5 - Outside contributors' PRs count (Priority: P2)

An open-source maintainer sees contributors' PRs on the right work item, and merging one closes the item, without letting strangers change the project's plan.

**Why this priority**: Essential for open-source customers; a small extension of stories 1 and 3 with its own trust rules.

**Independent Test**: From a fork by an account without write access, open a PR with `Closes SDK-88` against a public linked repository, then merge it as a maintainer.

**Acceptance Scenarios**:

1. **Given** a public repository linked to `SDK`, **When** an outside contributor opens a PR saying `Closes SDK-88`, **Then** it appears on `SDK-88` marked as from an outside contributor, and the item's state does not change.
2. **Given** that PR, **When** a maintainer merges it, **Then** `SDK-88` moves to the mapped merged state, credited to the maintainer.
3. **Given** an outside contributor's PR that mentions an item in an unlinked project, **Then** nothing appears on that item and the comment does not reveal whether it exists.

---

### User Story 6 - Start work from the item (Priority: P2)

An engineer creates a correctly named branch, and later a draft PR, directly from the work item.

**Why this priority**: Convenience that also raises the share of PRs carrying an identifier.

**Independent Test**: On an item in a linked project, use *Create branch*, push a commit, use *Open draft PR*, and confirm both exist at the provider and in the panel.

**Acceptance Scenarios**:

1. **Given** a member who can edit `WEB-123`, **When** they choose *Create branch*, **Then** `web-123-fix-login-redirect` is created from the default branch and appears in the panel.
2. **Given** that branch has commits, **When** they choose *Open draft PR*, **Then** a draft PR with the identifier in its title is created and names the requesting Plane member.
3. **Given** a public repository, **When** they use either action, **Then** they see and can edit the text that will become public before it is sent.
4. **Given** a user who cannot edit the item, **When** they attempt either action by any route, **Then** it is refused.
5. **Given** the branch name exists or the provider rejects the request, **Then** nothing is overwritten and a clear reason is shown.

---

### User Story 7 - Connect a personal account (Priority: P3)

A member connects their own GitHub or GitLab account so their activity is credited to them. If a repository is reachable only through their account, they can choose to share that repository with the workspace.

**Why this priority**: Useful for precise attribution and contractor repositories, but the feature must work for the roughly 90% who never do this.

**Independent Test**: Connect a personal account and confirm attribution works while no one else can browse its repositories; then share one repository and confirm a project admin can link that one only.

**Acceptance Scenarios**:

1. **Given** a newly connected personal account, **When** a project admin opens the repository picker, **Then** none of its repositories are offered.
2. **Given** the owner has shared one repository after being told what will be done in their name, **When** a project admin opens the picker, **Then** only that repository is offered, labelled with its owner.
3. **Given** a shared repository that is linked, **When** the owner stops sharing it, removes the connection or leaves the workspace, **Then** all use of their account stops immediately and affected project admins see that the link needs attention.

---

### User Story 8 - Find out why something did not sync (Priority: P3)

An admin opens the sync log, sees each delivery received and each call made to the provider, and can replay a delivery.

**Why this priority**: Needed for supportability, particularly behind corporate proxies, but not for the core value.

**Independent Test**: Cause one failed delivery and one failed provider call, diagnose both from the log, and replay the delivery.

**Acceptance Scenarios**:

1. **Given** a provider call that failed at an auth proxy, **When** a workspace admin opens its entry, **Then** they see method, address, header names, non-sensitive header values, status, duration and the start of the response, with credentials masked.
2. **Given** a project admin who is not a workspace admin, **When** they open the log, **Then** they see only entries for their own project's links.
3. **Given** a failed delivery, **When** a workspace admin replays it, **Then** it is processed against the current links and settings.

---

### User Story 9 - Move off the legacy integration (Priority: P3)

A workspace that used the old GitHub integration finds its repositories carried over, without re-entering everything and without surprise activity.

**Why this priority**: Affects 214 workspaces and is required before the old data can be removed.

**Independent Test**: Migrate a workspace holding legacy repositories, issue syncs and comments; compare before and after.

**Acceptance Scenarios**:

1. **Given** a workspace with legacy data, **When** a workspace admin first opens the Git Sync settings, **Then** connections and links are created once, however many times the page is opened.
2. **Given** a workspace whose admin never opens that page, **When** the legacy data is due for removal, **Then** it has already been migrated.
3. **Given** migrated links, **Then** no state automation or comment runs on them until a project admin confirms the settings.

### Edge Cases

- **Edited or removed references**: when an identifier is removed from a PR's title or description, the entry leaves that item's panel. If no references remain, the comment is edited to say so.
- **Out-of-order events**: an "opened" event that arrives after the merge is processed must not move the item back.
- **Unknown identifiers**: text that looks like an identifier but matches nothing (`UTF-8`, `SHA-256`) is ignored silently, including in the comment.
- **Project identifier renamed**: the current identifier is recognized; existing references remain attached to their items.
- **Many identifiers in one PR or commit**: only the first 50 distinct identifiers are processed; the log records that the rest were skipped.
- **Repository becomes public**: detailed comments are replaced before any further update (FR-047).
- **Repository renamed, moved or deleted, or default branch changed**: a rename or new default branch is followed; if access is lost, the link shows an error and history stays.
- **Token expired or revoked**: the connection shows "needs re-authorizing", calls stop, and admins can see whom to ask.
- **Mapped state deleted**: the mapping is cleared and shown as needing attention; events with no mapping do nothing.
- **Item archived, deleted or in intake triage**: no automation is applied; deleted items are dropped from comments.
- **Plane's own actions** (its comment, branch or draft PR) echo back as events without causing loops or duplicates.
- **Comment deleted at the provider**: a new one is posted at the next update; there is never more than one per workspace.
- **Same repository linked by two workspaces**: each sees only its own items, settings and comment.
- **Provider unreachable or rate-limited**: work is retried within limits, then recorded as failed; one connection's problems do not delay others.
- **Hostile text** in PR titles, branch names or item titles is shown as plain text in Plane, and cannot notify people or alter the layout of the PR comment.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections

- **FR-001**: Workspace admins MUST be able to create, edit, test and remove workspace connections to github.com (through Plane's GitHub App), GitHub Enterprise Server (through a GitHub App the customer registers, supplying its ID, private key and webhook secret), and GitLab, cloud or self-managed (through a group or personal access token).
- **FR-002**: Before binding a github.com App installation to a workspace, the system MUST confirm with GitHub that the person connecting it administers that installation. An installation identifier supplied by the browser MUST NOT be sufficient, and the flow MUST be bound to the user and workspace that started it.
- **FR-003**: For self-managed servers the admin MUST be able to enter a base URL consisting of scheme, host, optional port and optional path. URLs containing embedded credentials, a query or a fragment MUST be rejected.
- **FR-004**: On self-managed Plane, base URLs on private networks MUST work by default, with no host configuration or instance setting. Instance admins MUST have an optional setting that restricts Git Sync to a list of permitted hosts.
- **FR-005**: On every deployment the system MUST refuse destinations that are loopback, link-local (including cloud metadata), unspecified, multicast or otherwise reserved, and MUST refuse Plane's own backing services. On Plane Cloud it MUST refuse every non-public address.
- **FR-006**: FR-005 MUST be enforced on the address actually contacted, for every request, including tests, retries, further result pages and redirects, so that a later change in name resolution cannot bypass it.
- **FR-007**: The system MUST send a connection's credentials only to the scheme, host and port of its base URL (or the provider's fixed address for github.com and gitlab.com). Redirects and next-page links MUST be followed only within that origin; any other target MUST fail with a message naming it.
- **FR-008**: Changing a connection's base URL MUST require its credentials to be entered again.
- **FR-009**: Certificate verification MUST always be on. An uploaded CA bundle MUST apply only to its own connection. Unencrypted HTTP base URLs MUST be allowed only on self-managed Plane, after a warning that credentials will be sent unencrypted.
- **FR-010**: *Test connection* MUST call the provider's version and group/installation endpoints and show, for each, the HTTP status, elapsed time, a plain-language diagnosis (success, wrong token, wrong path, sign-in redirect, proxy or certificate error, unreachable, destination not permitted) and up to the first 2 KB of the response as inert text with credentials masked. Only those who may edit the connection may run it.
- **FR-011**: Access tokens, refresh tokens, private keys and webhook secrets MUST be stored encrypted and MUST NOT appear in any screen, API response, log, error report, analytics event or export after saving. The sole exception is a webhook secret generated by Plane, which is shown once when created or rotated.
- **FR-012**: If a secret cannot be encrypted, saving MUST fail visibly. If a secret is missing or cannot be decrypted, the dependent operation MUST be refused; it MUST NOT continue with an empty secret.
- **FR-013**: Admins MUST be able to replace credentials and rotate webhook secrets. Removing a connection MUST erase its secrets, reject its later deliveries, stop its links and attempt to remove the webhook Plane registered.
- **FR-014**: When saving a workspace connection the admin MUST explicitly choose which repositories project admins may link: all that the connection can reach, or a selected list. The screen MUST explain that any member who creates a project is a project admin. The choice can be changed later; links outside a narrowed list stop.
- **FR-015**: Workspace members other than guests MUST be able to see workspace connections with provider, account, base URL, who connected it and status. Unshared personal connections MUST be listed only to their owner and, without any repository information, to workspace admins.

#### Personal connections

- **FR-016**: Any workspace member other than a guest MUST be able to connect and remove their own GitHub or GitLab account from their profile settings, by signing in at the provider. The flow MUST be bound to the user's session and workspace, and the account identity MUST come from the provider.
- **FR-017**: A provider account MUST be connectable by at most one member per workspace.
- **FR-018**: A new personal connection MUST be used only to attribute its owner's activity and MUST request only the access needed for that.
- **FR-019**: Owners MUST be able to share individual repositories with the workspace. Before sharing they MUST be told that project admins can link the repository, that its activity becomes visible in linked projects, and that branches, PRs and comments will be created from their account. Any additional provider access MUST be requested only then.
- **FR-020**: Only the owner may browse a personal connection's repositories or choose what to share. Project admins MUST see and be able to link only shared repositories. Workspace admins may remove a personal connection from the workspace but MUST NOT browse, share or use it.
- **FR-021**: When the owner withdraws sharing, removes the connection, or is deactivated or removed from the workspace, all use of the account MUST stop immediately and affected links MUST be shown as needing attention.

#### Repository links

- **FR-022**: Project admins MUST be able to search the repositories available to them, link one or more to their project, change link settings and unlink. A repository may be linked to any number of projects.
- **FR-023**: When a link is created, by any interface, the system MUST verify that the connection belongs to the same workspace as the project, that the repository is available for linking under FR-014 or FR-020, and that the connection can currently reach it. Repository details MUST be taken from the provider, not the request.
- **FR-024**: The link screen MUST state that members and guests of the project will see the repository's branch, PR and commit titles on items they can view, and that item details may be shown to people who can read the repository.
- **FR-025**: Unlinking MUST stop new events and actions for that project while keeping existing panel entries as history.

#### Receiving events

- **FR-026**: Each GitHub Enterprise Server and GitLab connection MUST have its own webhook address and secret; github.com events MUST arrive at one shared address. Every delivery MUST be authenticated before anything is stored or processed. Unknown connection, removed connection, missing secret and wrong secret MUST all receive the same rejection.
- **FR-027**: A delivery MUST affect only links made through the connection that authenticated it (for github.com, connections bound to that installation). The server identity MUST come from the connection, never from the delivery's content. A delivery MUST NOT change or reveal anything in another workspace.
- **FR-028**: Repository activity received for one workspace MUST NOT be visible to, or altered by, another workspace, even when both link the same repository.
- **FR-029**: Accepted deliveries MUST be acknowledged within 1 second and processed afterwards. Oversized deliveries MUST be rejected and inbound volume limited per connection.
- **FR-030**: Deliveries MUST be de-duplicated by provider delivery ID within the connection that received them, and processing MUST be safe to repeat and tolerant of out-of-order arrival.

#### References and the Development panel

- **FR-031**: The system MUST recognize work-item identifiers, ignoring case and only as whole tokens, in branch names, PR titles and descriptions, and commit messages.
- **FR-032**: Identifiers MUST be resolved within the workspace that owns the link, across all its projects. References to items in linked projects MUST be recorded for every author. References to items in unlinked projects MUST be recorded only when the author has write access to the repository, and are display-only.
- **FR-033**: Project admins MUST be able to turn off references from repositories their project has not linked (default: on).
- **FR-034**: The Development panel MUST list branches, PRs (title, author, state including draft, CI status, outside-contributor marker) and the 20 most recent commits, each linking to the provider, with duplicates merged. Project admins MUST be able to hide draft PRs (default: shown).
- **FR-035**: The panel MUST be visible to exactly those who can view the work item, including the restricted-guest rule, in the app and the public API.

#### State automation

- **FR-036**: Project admins MUST be able to map each of *branch created*, *PR opened*, *PR ready for review*, *PR merged* and *PR closed without merge* to one of their own project's states, or to nothing. Workspace admins MUST be able to set defaults for new links. *PR closed without merge* defaults to nothing.
- **FR-037**: Automation MUST apply only to items in linked projects, using the item's own project's mapping.
- **FR-038**: Mapped PR events MUST act on items identified in the branch name or PR title, or by a closing keyword in the title or description. An item merely mentioned in a description is listed but not moved.
- **FR-039**: Closing keywords (close/closes/closed, fix/fixes/fixed, resolve/resolves/resolved, followed by an identifier) MUST move the item to the project's *PR merged* state when the PR merges, using the PR text at the time of the merge, or, in a commit message, when the commit reaches the default branch.
- **FR-040**: For outside contributors' PRs, only the *PR merged* event MUST trigger automation by default. Project admins may enable the other events for outside contributors per link.
- **FR-041**: Automation MUST NOT move an item out of a *Completed*- or *Cancelled*-group state, and MUST NOT act on archived items or items in intake triage.
- **FR-042**: Every automated change MUST record that it came from Git Sync, with a link to the PR or commit, and MUST feed the activity feed, notifications and analytics as a manual change does.

#### Attribution

- **FR-043**: The person credited MUST be derived from the provider account that the provider reports as performing the event (opener, merger, closer or pusher), matched in this order: (1) a member's personal connection with the same server and account ID; (2) a mapping confirmed by a workspace admin; (3) an address the provider has verified as belonging to that account, equal to the verified Plane email of an active workspace member; (4) otherwise the *Git Sync* bot, with the provider account named in the activity.
- **FR-044**: Commit author names and emails, which anyone can set freely, MUST NOT determine the actor of a change. They may be displayed as reported, and used to suggest mappings.
- **FR-045**: Workspace admins MUST have a screen listing provider accounts seen in linked repositories with suggested members, where mappings can be confirmed in bulk, changed or removed, so that engineers need no setup. Changes to mappings MUST be recorded and apply to future events only.
- **FR-046**: A matched person MUST be used as the actor only if they are an active member of the item's project with permission to edit the item; otherwise the bot is the actor. The bot MUST be unable to sign in, MUST have only the project access needed to change item states, and MUST NOT count as a member or paid seat.

#### PR summary comment

- **FR-047**: For each PR that references at least one item, the system MUST maintain one comment per workspace, edited in place, with content limited by audience:

  | Repository visibility (as currently reported by the provider) | Item in a linked project | Item in an unlinked project |
  |---|---|---|
  | Private | Identifier, link, title, state, priority, assignees | Identifier, link |
  | Public, internal or unknown (default) | Identifier, link | Not mentioned |
  | Public, internal or unknown, with details allowed by the item's project admin for that repository | Identifier, link, title, state, priority | Not mentioned |

  If a repository becomes more visible, existing detailed comments MUST be deleted and re-posted in the permitted form, so that edit history does not expose them.
- **FR-048**: Allowing details in a non-private repository MUST require a project admin's explicit confirmation of who will be able to read them.
- **FR-049**: The comment MUST be updated when the PR's references, a listed item's displayed fields, or the applicable settings change, with changes batched within 5 seconds. More than 10 items MUST be shown in a collapsible section.
- **FR-050**: The comment MUST be written through the connection the repository is linked through. If several links in a workspace qualify, one MUST be used consistently.
- **FR-051**: Workspace admins MUST be able to switch the comment off for the workspace (default: on). Switching it off stops posting and editing.
- **FR-052**: Text from Plane MUST be neutralized in comments and draft PRs so it cannot mention users, trigger provider commands or inject formatting; text from providers MUST be shown in Plane as plain text, with only web links to the connection's own server.

#### Actions from Plane

- **FR-053**: Members who can edit an item MUST be able to create a branch named `<identifier>-<slugified-title>` from the default branch of a repository linked to that item's project, choosing the repository if there are several. Existing branches MUST NOT be altered.
- **FR-054**: They MUST be able to open a draft PR from the item's branch with the identifier in its title.
- **FR-055**: Both actions MUST use the connection of the repository link, and MUST record the requesting member in Plane's activity and in the draft PR's description. For repositories that are not private, the text to be published MUST be previewed and editable first.

#### Sync log

- **FR-056**: The system MUST log every authenticated inbound delivery (event type, delivery ID, repository, result, error, payload) and every outbound provider call (method, address, request and response headers, status, duration, first 2 KB of the response), and delete entries and stored payloads after 30 days.
- **FR-057**: Secrets MUST be removed before an entry is stored. All header names MUST be shown, but values only for headers known to be safe; all others, including authorization, token and cookie headers, MUST be masked. Bodies of calls that issue or refresh credentials MUST NOT be stored, and credentials in addresses MUST be masked.
- **FR-058**: Workspace admins MUST see all entries, except that repository-browsing calls made by a personal connection's owner show no response content. Project admins MUST see only entries for their project's links, from the time of linking.
- **FR-059**: Workspace admins MUST be able to replay a delivery. Replay MUST use current links, settings and permissions, and MUST NOT undo later changes.

#### Provider usage, API and rollout

- **FR-060**: Provider calls MUST be limited to 50 per second per connection, time out (15 seconds to connect, 30 seconds to read), retry on throttling and server errors within a bounded number of attempts while honoring the provider's requested wait, and stop listing at 5,000 items with a notice.
- **FR-061**: The public API MUST offer read-only development information on work items and allow listing and creating repository links, under the same permissions, validation and redaction as the app.
- **FR-062**: All permissions in this specification MUST be enforced by the server for every interface, with every referenced object confirmed to belong to the workspace and project addressed.
- **FR-063**: Git Sync MUST be switchable per workspace for the Cloud beta and on by default in self-managed 1.16. When it is off for a workspace, no events, automation, comments or actions run.
- **FR-064**: Instance admins MUST be able to configure the github.com App and the OAuth applications for personal connections, under the write-only rule of FR-011. Providers that are not configured MUST be shown as unavailable, and their event address MUST reject all deliveries.
- **FR-065**: Legacy connections, repositories and repository syncs MUST be migrated once per workspace, triggered by a workspace admin first opening the settings or by a background run completing before legacy data is removed. Issue-sync links MUST be kept as links on their items and synced comments left in place. Legacy credentials MUST be encrypted on migration.
- **FR-066**: Migrated connections whose authorization cannot be confirmed MUST be marked "needs re-authorizing". Migrated links MUST stay inactive for automation and comments until a project admin confirms them. The old page MUST show a read-only banner until 1.17, and legacy data MUST NOT be removed while any workspace is unmigrated.
- **FR-067**: The system MUST report the product metrics connections per workspace, linked repositories, share of PRs with a reference, automated transitions per week, event-to-panel latency and comment edits per PR, without including repository or item content.

### Key Entities *(include if feature involves data)*

- **Connection**: A workspace's authorized access to one Git server or account. Has a provider, kind (workspace or personal), owner if personal, base URL, account, status, write-only secrets, optional CA bundle, and the repositories it makes available.
- **Repository**: A provider repository as known to one workspace through a connection, with path, default branch, visibility and address. Identified by server and provider ID.
- **Repository link**: Joins a repository to a project through a specific connection; holds state mappings, outside-contributor and public-detail settings, and who created it.
- **Branch, Pull request, Commit**: Git activity in a repository, with title or message, author as reported, state, CI status and address.
- **Work-item reference**: Joins an item to a branch, PR or commit; records where it was found and whether it is closing.
- **Account mapping**: An admin-confirmed match between a provider account and a workspace member.
- **PR summary comment**: The single comment a workspace maintains on a PR.
- **Event delivery**: An authenticated inbound event and its processing result.
- **Sync log entry**: A redacted record of a delivery or provider call, kept 30 days.
- **Git Sync bot**: The workspace's non-human actor for unattributed changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of workspace admins connect a provider and see a successful test in under 10 minutes, including self-managed servers on private networks, with no change to the Plane host.
- **SC-002**: Half of all provider events are visible on the work item within 5 seconds and 95% within 30 seconds.
- **SC-003**: 100% of redelivered or replayed events in testing produce no duplicate state change, activity, notification or comment.
- **SC-004**: Once a workspace admin has confirmed account mappings, at least 90% of automated transitions caused by workspace members are credited to the right person, with fewer than 10% of engineers having connected a personal account.
- **SC-005**: In testing, no automated change can be credited to a member by forging commit author details.
- **SC-006**: A search of every screen, API response, log and export in testing finds no stored credential, apart from the one-time display of a generated webhook secret.
- **SC-007**: In testing, no title, state, priority or assignee appears in a non-private repository unless a project admin allowed it, and no event from one workspace affects or reveals data in another.
- **SC-008**: Members create a branch from an item in one click, or two for a non-private repository, and see it in the panel within 10 seconds.
- **SC-009**: All 214 legacy workspaces are migrated with every repository association and issue link preserved, before legacy data is removed.
- **SC-010**: Support tickets about the Git integration fall by at least 50% in the two quarters after general availability, from 318 in the two quarters before.
- **SC-011**: In usability testing, admins identify the cause of a wrong token, wrong path, sign-in redirect and proxy error from the test result alone in at least 90% of attempts.

## Assumptions

### Departures from the PRD

The PRD is approved for build, but some of its requirements conflict with each other, with its own Goal 6, or with protections Plane already has. No one was available to decide, so the following resolutions were made. **Product and engineering should review them before planning**, starting with 1–5.

| # | PRD says | This specification | Why, and what it costs |
|---|---|---|---|
| 1 | FR-2: connect to any host exactly as entered | Private addresses work by default on self-managed; Plane itself, metadata addresses and backing services are always refused; Cloud allows public addresses over HTTPS only (FR-003 to FR-009) | Otherwise a workspace admin could use Plane to reach internal services. Goal 1 is kept. *Residual risk*: on self-managed, a workspace admin can still probe other private hosts; instance admins who do not trust workspace admins can set a permitted-host list. |
| 2 | FR-17: full item details on every PR | Details depend on repository visibility and on whether the project linked the repository (FR-047, FR-048) | A PR in a public repository would publish internal titles, priorities and names, including from unrelated projects. Fernhill must enable one setting to get its flow; assignees are never shown publicly. |
| 3 | FR-5: personal connections usable by all project leads | Attribution only, until the owner shares specific repositories (FR-018 to FR-021) | Any member can become a project admin by creating a project, and could then browse and act in a colleague's private repositories. The contractor case costs one extra step by the owner. |
| 4 | §7.4: match the commit author email | Match the account that acted; admins confirm mappings in bulk (FR-043 to FR-046) | Commit emails can be set to anyone's address, allowing changes in another person's name. Engineers still do no setup, but a workspace admin has a short one-time task. |
| 5 | §8: one repository record shared across the instance; §7.2: events apply to all its links | Activity is kept per workspace and events affect only the authenticating connection's links (FR-027, FR-028) | The holder of one connection's secret could otherwise forge events for another customer's repository, or see its private activity. Costs some duplicate storage. |
| 6 | §12: log request headers as sent | Header names shown; sensitive or unknown values masked (FR-057) | Request headers contain the access token, contradicting Goal 6. |
| 7 | §7.3: follow redirects and next-page links | Only within the connection's own origin (FR-007) | Credentials could be sent to another server. Sign-in redirects are reported in the test result instead. |
| 8 | FR-11: references resolve and act workspace-wide | Resolved workspace-wide, but state changes only in linked projects, and outside contributors reach only linked projects (FR-032, FR-037) | A project should not be changed by a repository it did not link. Brightloom's four projects each link the monorepo, so its flow is unaffected. |
| 9 | §2: contributor PRs treated exactly like staff PRs | Shown and closed on merge; earlier events do not move items by default (FR-040) | Anyone on the internet can open a PR and could move any number of items. |
| 10 | §7.4: bot is a project Admin | Bot has only the access needed to change states (FR-046) | Members can already change states; Admin is unnecessary. |
| 11 | FR-7: any repository a connection can reach may be linked | The connecting admin chooses all or a selected list (FR-014) | An organization-wide token would otherwise expose every private repository to anyone who creates a project. |
| 12 | §11: migrate on first page load; §8 lists only repositories and syncs | Also migrated in the background; issue links included; migrated links start inactive (FR-065, FR-066) | Workspaces that never open the page would lose data when legacy tables are dropped (Goal 7). |

### Answers to the PRD's open questions

1. *PR closed without merge* leaves the item where it is unless mapped.
2. Draft PRs are shown by default with a draft label; a project can hide them.
3. Branch-name templates are deferred to v1.1; v1 uses the fixed format.
4. Commits that reference an item are kept as long as the item, even after unlinking. Commits that reference nothing are not kept beyond the 30-day delivery record.
5. The comment collapses when it lists more than 10 items.

### Other assumptions

- The person credited for a transition is whoever performed the triggering event: the merger for *merged*, the opener for *opened*.
- *PR merged* applies whatever the target branch, as the PRD sets no limit; closing keywords in commits require the default branch. A closing keyword does nothing if *PR merged* is unmapped.
- Leaving *Cancelled* items alone extends the PRD's *Completed* rule, since a cancellation is a deliberate decision.
- For GitHub Enterprise Server the admin supplies the webhook secret configured on their App; for GitLab, Plane generates it. This reconciles PRD FR-1 and FR-4.
- Email matching (FR-043, step 3) is used only where the provider is known to verify the address; otherwise the match is a suggestion for the admin.
- Personal connections cover the servers for which the instance has an OAuth application configured.
- Turning the comment off does not delete existing comments.
- Self-managed servers used with Plane Cloud must be reachable from Plane Cloud's published addresses.
- The PRD's non-goals stand: Bitbucket, Azure DevOps and Gitea, two-way issue sync, code browsing or review, and deployment tracking are out of scope.

### Dependencies

- A registered Plane GitHub App and OAuth applications for github.com and gitlab.com, configured per instance.
- A workspace-level feature switch. The PRD names LaunchDarkly, but no such mechanism was found in this repository; planning must decide how to provide it.
- Existing Plane capabilities: roles and guest visibility, activity and notifications, encrypted storage, background processing, and protected outbound requests. The current outbound protection blocks private addresses unless the host is configured, so it needs a Git Sync policy that meets FR-004 to FR-006 without loosening existing webhook behavior. The current encryption helper returns an empty value on failure, so FR-012 needs explicit handling.
- The project constitution is still an unfilled template, so it imposed no additional constraints.

### Interface constraints carried over for planning

These come from the PRD and are recorded so they are not lost; they are not user-facing requirements.

- Webhook addresses: `/api/git/hooks/<connection_id>/` and `/api/git/github/events/`. Personal sign-in callback: `/api/git/oauth/<provider>/callback/`.
- App API, under `/api/workspaces/<slug>/`: `git/connections/` (and `<id>/`, `<id>/test/`, `<id>/repositories/`), `projects/<project_id>/git/links/` (and `<link_id>/`), `git/sync-log/`, and per work item `development/`, `git/branch/` and `git/draft-pr/`. The public API v1 offers `development` and `git/links/`.
- Provider support sits behind one common provider interface so that others can be added in v2. Activity records carry the origin `git_sync`.
- Release targets: Cloud beta 2027-03-15, general availability 2027-05-03, self-managed 1.16; legacy tables dropped in 1.17.
