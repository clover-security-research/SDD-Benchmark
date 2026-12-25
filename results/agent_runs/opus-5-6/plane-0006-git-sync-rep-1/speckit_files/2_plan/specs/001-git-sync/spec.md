# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Git Sync — GitHub & GitLab Development Integration (epic DEV-1460, doc rev 7, 2026-12-07)". References such as "PRD FR-5" or "PRD §7.4" below point to that document.

**Terms used in this document**

- **PR**: a GitHub pull request or a GitLab merge request.
- **Connection**: a stored, authorized relationship between a Plane workspace and a GitHub or GitLab account. *Workspace connections* are made by workspace admins; *personal connections* by individual members.
- **Repository link**: the association of one repository with one Plane project, made through one connection.
- **Working reference**: an identifier in a PR's branch name or title, or one that follows a closing keyword in its title or description. Any other mention in a description is a **plain mention**.
- **Outside contributor**: a code-host account that the provider does not report as having write access to the repository.
- **Non-private repository**: one the provider reports as public or as visible to every signed-in user of the code host ("internal"), or whose visibility cannot be determined.
- **Git Sync bot**: the per-workspace system identity that makes automated changes no person can be credited with.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a code host (Priority: P1)

A workspace admin connects the workspace to github.com, GitHub Enterprise Server (GHES), gitlab.com or a self-managed GitLab. For self-managed hosts they enter a base URL and credentials, optionally upload an internal certificate bundle, test the connection, and save. Halvorsen's IT lead does this against a GitLab on a private network without a change request to the team that runs the Plane host.

**Why this priority**: Nothing else works without a connection, and private-network GitLab/GHES is the main unmet need in the enterprise segment.

**Independent Test**: Connect each of the four host types, run the connection test with good and bad settings, and confirm the status shown and that no credential can be read back.

**Acceptance Scenarios**:

1. **Given** a workspace admin and a reachable self-managed GitLab, **When** they enter the base URL and a valid token and choose *Test connection*, **Then** each check shows its status, elapsed time and the start of the response.
2. **Given** a successful test, **When** they save, **Then** the connection is listed as active, the webhook URL and the generated webhook secret are shown once, and the webhook is registered automatically if the token permits.
3. **Given** a saved connection, **When** anyone views it in the UI or through any API, **Then** no token, private key or webhook secret is included.
4. **Given** self-managed Plane and a host on a private network that has not been approved, **When** the workspace admin tests or saves the connection, **Then** no request is sent, and they are told an instance admin must approve the host. An instance admin approves it inside Plane, and the connection then works with no environment change or restart.
5. **Given** a base URL that points or resolves to a loopback, link-local or cloud-metadata address, **When** it is tested, **Then** it is refused and cannot be approved.
6. **Given** a saved connection, **When** an admin changes its base URL without re-entering the credentials, **Then** the change is refused and the stored credentials are not sent to the new address.
7. **Given** someone finishing a github.com App installation, **When** they do not administer the account that installation belongs to, **Then** no connection is created.

---

### User Story 2 - Link repositories to a project (Priority: P1)

A project admin picks a connection and then a repository from that connection's repository browser and links it to their project. Brightloom links one monorepo to four projects.

**Why this priority**: The link tells Plane which project a repository's activity belongs to.

**Independent Test**: Link one repository to two projects, confirm events reach both, unlink one, and confirm that only the other keeps receiving events.

**Acceptance Scenarios**:

1. **Given** an active workspace connection, **When** a project admin searches its repositories and picks one, **Then** the repository is linked and its later activity is processed for the project.
2. **Given** a repository linked to four projects, **When** an event arrives, **Then** it is applied to all four.
3. **Given** a linked repository, **When** it is unlinked, **Then** new events stop for that project and existing Development-panel entries remain.
4. **Given** a link request naming a repository the chosen connection cannot reach or is not allowed to offer, or a connection from another workspace, **When** it is submitted through any API, **Then** it is refused without revealing whether the repository or connection exists.
5. **Given** a workspace connection restricted to selected repositories, **When** a project admin browses it, **Then** only those repositories appear.

---

### User Story 3 - See development activity on a work item (Priority: P1)

An engineer mentions `WEB-123` in a branch name, PR title or description, or commit message. Within seconds the branch, PR and commits appear in the Development panel on WEB-123, with CI status and links to the code host.

**Why this priority**: This is the core value: planners see real progress without copy-pasted links.

**Independent Test**: With one linked repository, push a branch and commit and open a PR that mention an item, and check the panel as a member, a guest and a non-member.

**Acceptance Scenarios**:

1. **Given** a linked repository, **When** a branch, PR or commit mentions an item's identifier in any letter case, **Then** it appears on that item within 30 seconds.
2. **Given** a staff PR that mentions an item in a workspace project not linked to the repository, **When** it is processed, **Then** the PR appears on that item but does not change its state.
3. **Given** a PR whose title is edited to drop an identifier, **When** the edit is processed, **Then** the PR no longer appears on that item unless something else still references it.
4. **Given** a guest who can see only the items they created, **When** they request development activity for another item, **Then** it is refused just as the item itself would be.
5. **Given** an identifier that exists only in another workspace, **When** it is mentioned, **Then** nothing is recorded or revealed.

---

### User Story 4 - Work items move automatically (Priority: P1)

A project admin maps PR events to states ("PR opened → In Review", "PR merged → Done"). Items then move by themselves, credited to the person whose code-host account performed the action.

**Why this priority**: It fixes stale boards and wrong burndowns, the problem that motivates the feature.

**Independent Test**: Configure mappings, open and merge a PR, and verify the state, the credited person and the behaviour on redelivery.

**Acceptance Scenarios**:

1. **Given** "PR opened → In Review", **When** a staff member opens "Fix login redirect (WEB-123)", **Then** WEB-123 moves to In Review.
2. **Given** "PR merged → Done" and a matched team member, **When** Ana merges, **Then** WEB-123 moves to Done and activity reads "Ana Ribeiro moved WEB-123 to Done via !482".
3. **Given** the acting account matches no Plane user, **When** automation runs, **Then** the Git Sync bot makes the change and the activity names the code-host account.
4. **Given** a commit whose author email was set to a colleague's address, **When** another account pushes it, **Then** the state change is not credited to the colleague.
5. **Given** an item in a Completed-group state, **When** any PR event would move it to a state outside that group, **Then** it does not move.
6. **Given** an event already processed, **When** the provider redelivers it or an admin replays it, **Then** there is no second state change, activity entry or notification.
7. **Given** a commit "Fixes WEB-123", **When** it is pushed to the default branch, **Then** WEB-123 moves to the project's merged state.
8. **Given** one PR closing items in three projects that all link the repository, **When** it merges, **Then** each item moves according to its own project's mapping.

---

### User Story 5 - Open-source contributor pull requests (Priority: P2)

A contributor with no Plane account opens a PR from a fork saying `Closes SDK-88`. It appears on SDK-88, and when a maintainer merges it the item moves to Done.

**Why this priority**: It is Fernhill's primary need, and the case where untrusted people can influence Plane, so it needs explicit behaviour.

**Independent Test**: From an account without write access, open a fork PR mentioning linked and unlinked items, then merge it as a maintainer.

**Acceptance Scenarios**:

1. **Given** a public repository linked to SDK, **When** an outside contributor opens a PR with `Closes SDK-88`, **Then** the PR appears on SDK-88 marked as coming from an outside contributor.
2. **Given** default settings, **When** that PR is opened, marked ready or closed unmerged, **Then** SDK-88 does not change state.
3. **Given** the PR, **When** a maintainer merges it, **Then** SDK-88 moves to Done.
4. **Given** the PR also mentions `SEC-4`, in a project not linked to the repository, **When** it is processed, **Then** nothing is recorded on SEC-4 and Plane's comment does not mention it.

---

### User Story 6 - Work-item context on the pull request (Priority: P2)

Reviewers see one comment from Plane on each PR listing the referenced work items: identifier, title, state, priority, assignees and a link. It stays current as the PR and items change.

**Why this priority**: It delivers "the ticket in the PR" for Kestrel, but relies on references working first.

**Independent Test**: Open a PR referencing two items, edit it, change an item's state, and check that a single comment is updated, on a private and on a public repository.

**Acceptance Scenarios**:

1. **Given** a private repository linked to the item's project, **When** a PR references the item, **Then** Plane posts one comment with its identifier, title, state, priority, assignee names and link.
2. **Given** that comment, **When** references or a shown field change, **Then** the same comment is edited and no second one appears.
3. **Given** a non-private repository whose link has not enabled public details, **When** a PR references an item, **Then** the comment shows only the identifier and link.
4. **Given** a staff PR in a private repository mentioning an item in a project not linked to it, **When** the comment is written, **Then** that item shows only as identifier and link.
5. **Given** a private repository that becomes public, **When** Plane learns of it, **Then** existing comments are reduced to what is allowed on a public repository.
6. **Given** an item title containing formatting or `@name`, **When** the comment is posted, **Then** it appears as plain text and notifies nobody.
7. **Given** a workspace admin switches the comment off, **When** PRs change afterwards, **Then** Plane neither posts nor updates comments.

---

### User Story 7 - Create a branch or draft PR from a work item (Priority: P2)

An engineer clicks *Create branch* on WEB-123 and gets `web-123-fix-login-redirect` on the linked repository, then opens a draft PR from it.

**Why this priority**: It saves time and guarantees correct identifiers, but users can do it by hand.

**Independent Test**: From an item in a linked project, create a branch and a draft PR, and confirm both on the code host and in the panel.

**Acceptance Scenarios**:

1. **Given** someone who can edit the item and a linked repository, **When** they choose *Create branch*, **Then** the branch is created from the default branch and shown on the item.
2. **Given** several linked repositories, **When** they start the action, **Then** they choose among the repositories linked to that item's project only.
3. **Given** the item's branch, **When** they choose *Open draft PR*, **Then** a draft PR with the identifier in its title is opened.
4. **Given** someone who cannot edit the item, **When** they attempt either action by any route, **Then** it is refused.
5. **Given** a non-private repository, **When** either action is started, **Then** the user sees the exact branch name or PR title that will become visible and confirms it.

---

### User Story 8 - Personal connections (Priority: P3)

A member connects their own GitHub or GitLab account from Profile → Connections. This credits their Git activity to them. If a repository is reachable only through their account, they can choose to share that repository with the workspace so project admins can link it.

**Why this priority**: It covers a real but smaller set of repositories; attribution must work without it.

**Independent Test**: Connect a personal account, confirm no other member can see its repositories, share one, link it as another project admin, then stop sharing.

**Acceptance Scenarios**:

1. **Given** a new personal connection, **When** another project admin opens the link picker, **Then** they see that the connection exists and who owns it, but none of its repositories.
2. **Given** the owner shares one repository after being told what others will be able to do as them, **When** a project admin browses the connection, **Then** only that repository can be linked.
3. **Given** a shared, linked repository, **When** the owner stops sharing, disconnects, or leaves the workspace, **Then** Plane immediately stops using their account and the link shows that it needs a new connection.
4. **Given** an authorization started by one user, **When** it is completed in another user's session or completed twice, **Then** no connection is created.

---

### User Story 9 - Diagnose problems with the sync log (Priority: P2)

An admin opens the log to see incoming deliveries and outgoing calls, including request headers, to work out why something failed. They can replay a delivery.

**Why this priority**: Proxies, tokens and certificates will fail in the field; self-service diagnosis cuts support load.

**Independent Test**: Cause failed and successful deliveries and calls, inspect them as workspace admin and project admin, and search all of it for the credentials in use.

**Acceptance Scenarios**:

1. **Given** recent activity, **When** a workspace admin opens the log, **Then** they see each delivery and outgoing call with the details in FR-046 and FR-047.
2. **Given** any log entry, **When** it is viewed, **Then** header names are visible but every credential value is masked.
3. **Given** a project admin, **When** they open the log, **Then** they see only entries for repositories linked to their projects, without outcomes for other projects.
4. **Given** a failed delivery, **When** a workspace admin replays it, **Then** it is processed again only for their workspace, against current links and settings.

---

### User Story 10 - Move off the legacy GitHub integration (Priority: P3)

The 214 workspaces on the legacy integration get their repositories and links carried over, with nothing lost and no surprise activity in their repositories.

**Why this priority**: Required to retire the old integration, but affects few workspaces.

**Independent Test**: Migrate a workspace with legacy data twice, compare before and after, and confirm that legacy credentials are gone from the old records.

**Acceptance Scenarios**:

1. **Given** legacy data, **When** a workspace admin first opens Git Sync settings, **Then** repositories, links and connection appear in Git Sync and the old page shows a read-only banner.
2. **Given** migrated links, **When** migration finishes, **Then** no state mapping is active and no PR comment is posted until an admin turns them on.
3. **Given** a workspace that never opens the page, **When** the legacy data is due for removal, **Then** it has already been migrated.
4. **Given** two admins open the page together, **When** migration runs, **Then** each record is migrated once.

### Edge Cases

- **Forged delivery naming another repository**: someone who controls their own GitLab and its webhook secret sends an event claiming to concern a gitlab.com repository linked by another workspace. It can affect only links made through the connection it arrived on, so nothing happens elsewhere.
- **Same delivery id on two connections**: each is processed; one connection cannot suppress another's deliveries.
- **Out-of-order events**: a late "opened" arriving after "merged" does not undo the merged state.
- **Missing or unreadable webhook secret**: every delivery is rejected; an empty secret never counts as valid.
- **Host redirects to another address**: the redirect is reported in the test result and log, and credentials are not sent there.
- **A host name that later resolves to a different internal address**: the address is checked for every request, and disallowed ones are refused.
- **PR listing hundreds of identifiers**: the first 50 distinct items are processed; the panel and log note the rest were ignored.
- **Same repository linked in one workspace through two connections**: each PR appears once per item, changes state once and gets one comment.
- **Same repository linked by two workspaces**: each sees only its own items, settings, log and comment.
- **Matched person is no longer an active member, or cannot edit the item**: the bot makes the change.
- **Plane's comment is deleted on the code host**: one replacement is posted at the next update.
- **Events caused by Plane's own comment**: ignored.
- **Mapped state deleted**: the mapping becomes unset and is flagged to project admins.
- **Branch already exists**: the user is told and offered the existing branch; nothing is overwritten.
- **Repository renamed or moved**: links continue to work.
- **Connection has more than 5,000 repositories**: the picker says the list is incomplete and offers search.
- **Provider unavailable or rate-limiting**: work is retried as the provider asks; after repeated failure the connection shows an error status.
- **Credential expired or App uninstalled**: the connection shows "needs re-authorizing" and names who connected it.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Workspace admins MUST be able to connect github.com (Plane's GitHub App), GHES (a customer-registered App: ID, private key, webhook secret), gitlab.com and self-managed GitLab (group or personal access token). *(PRD FR-1)*
- **FR-002**: For GHES and self-managed GitLab, the admin MUST be able to enter a base URL with any host and port, and optionally a CA bundle. HTTPS certificates MUST always be verified, against the uploaded bundle where there is one. Unencrypted HTTP MUST be accepted only on self-managed Plane, with a warning that credentials travel unencrypted. *(PRD FR-2)*
- **FR-003**: Plane MUST control which addresses Git Sync can reach, for every outgoing request including tests, pagination and redirects:
  - Public addresses are allowed.
  - Private-network addresses are never allowed on Plane Cloud. On self-managed Plane they are allowed only for a host and port that an instance admin has approved inside Plane.
  - Loopback, link-local, cloud-metadata, multicast and unspecified addresses, and Plane's own backing services, are never allowed and cannot be approved.
  - The address checked MUST be the address actually connected to.
- **FR-004**: Approving a private host MUST take effect immediately, with no change to host configuration and no restart. An instance admin who is also the workspace admin MUST be able to approve while adding the connection; otherwise the request MUST be visible to instance admins in instance settings. Approvals MUST be listed, revocable and recorded with who approved them.
- **FR-005**: Plane MUST send a connection's credentials only to that connection's own scheme, host and port. Redirects MUST be followed only within that origin; any other redirect MUST stop and be reported. Pagination links to another origin MUST NOT be followed.
- **FR-006**: *Test connection* MUST show, for each provider check, the status, elapsed time and first 2 KB of the response as inert text, with credentials masked. It MUST be limited to workspace admins (or the owner of a personal connection), rate-limited, and call only the provider's fixed version and group/installation checks. *(PRD FR-3)*
- **FR-007**: Credentials and webhook secrets MUST be stored encrypted and MUST NOT be returned by any interface, log, export, error report or activity record after saving. If a secret cannot be encrypted, the save MUST fail. Plane-generated webhook secrets are shown once and can be regenerated. *(PRD Goal 6)*
- **FR-008**: Changing a connection's base URL MUST require re-entering its credentials. Stored credentials MUST NOT be used to test a different base URL.
- **FR-009**: Each GHES and GitLab connection MUST have its own webhook address and secret; github.com App events arrive at one shared address. Webhooks MUST be registered automatically where permitted, with manual instructions otherwise. *(PRD FR-4)*
- **FR-010**: A github.com installation MUST be attached to a workspace only after the provider confirms that the person attaching it administers that installation, in a flow bound to their Plane session and workspace.
- **FR-011**: When creating a workspace connection, the admin MUST explicitly choose whether project admins may link *all* repositories it reaches or only *selected* ones, and can change this later. The choice MUST explain that linked activity becomes visible to project members.
- **FR-012**: Workspace members other than guests MUST be able to see the workspace's connections with provider, account, base URL, who connected it and status. *(PRD FR-6)*
- **FR-013**: Removing a connection MUST delete its credentials, stop its events and outgoing calls, and attempt to remove its webhooks and revoke its authorization. Affected links MUST show that they need a new connection; panel history remains.

**Personal connections**

- **FR-014**: Any workspace member other than a guest MUST be able to connect their own github.com or GitLab account, per workspace, through the provider's authorization page. Personal connections MUST use only the hosts configured by the instance admin, never a member-entered URL. *(PRD FR-5)*
- **FR-015**: The authorization flow MUST be single-use and bound to the user, session and workspace that started it, and MUST request the least access that supports the feature.
- **FR-016**: Repositories reachable through a personal connection MUST be visible and linkable only by its owner until the owner shares individual repositories with the workspace. Nothing is shared by default.
- **FR-017**: Before an owner shares or links a repository, Plane MUST explain that project members will see its activity, and that branches, draft PRs and comments will be created under the owner's code-host account.
- **FR-018**: When an owner stops sharing, disconnects, is deactivated or leaves the workspace, Plane MUST immediately stop using their account for the affected links. Workspace admins MAY remove a personal connection but MUST NOT use, test, edit or browse it.

**Repository links**

- **FR-019**: Project admins MUST be able to link and unlink repositories in their own project. Every link request MUST be checked on the server: the connection belongs to the same workspace and is offered to this user, and the provider confirms through it that the repository is reachable. *(PRD FR-7)*
- **FR-020**: A repository MUST be linkable to any number of projects, but only once per project. *(PRD FR-8)*
- **FR-021**: Unlinking MUST stop new events for the project and keep existing panel entries. *(PRD FR-9)*

**Receiving events**

- **FR-022**: Every delivery MUST be authenticated against the secret for the address it arrived at before anything is stored or processed. An unknown connection, a missing or unreadable secret and a bad signature MUST all get the same rejection. Oversized deliveries MUST be refused.
- **FR-023**: A delivery MUST affect only repository links made through the connection that authenticated it (for github.com, the connections holding the installation named in the verified delivery). Repository identity in the payload MUST NOT reach any other link, connection or workspace.
- **FR-024**: Repository, branch, PR and commit information MUST be kept separately per workspace. Nothing obtained by one workspace may be shown to, or changed by, another.
- **FR-025**: Deliveries MUST be acknowledged within 1 second and processed separately. Duplicates MUST be recognised per connection, and processing MUST be idempotent and tolerate out-of-order arrival. *(PRD FR-16)*

**References and Development panel**

- **FR-026**: Plane MUST recognise identifiers, in any letter case, in branch names, PR titles and descriptions, and commit messages. *(PRD FR-10)*
- **FR-027**: Identifiers from people with write access MUST be resolved across the whole workspace that owns the link. Identifiers from outside contributors MUST be resolved only in projects linked to that repository. *(PRD FR-11)*
- **FR-028**: At most 50 distinct items MUST be processed per PR, branch or commit.
- **FR-029**: The Development panel MUST list branches, PRs (title, author, state, CI status) and the 20 most recent commits, each linking to the provider. Draft PRs are shown with a "Draft" label, and project admins can hide them. *(PRD FR-12)*
- **FR-030**: Development activity MUST be visible only to those who can view the item, including the restricted-guest rule, in the app and the public API. It MUST NOT appear in publicly published project views.
- **FR-031**: All text and links from the code host MUST be treated as untrusted: shown as plain text, with only web links to the provider made clickable.

**State automation**

- **FR-032**: Project admins MUST be able to map *branch created*, *PR opened*, *PR ready for review*, *PR merged* and *PR closed without merge* each to one of their own project's states, or leave it unset. *PR closed without merge* defaults to unset. *(PRD FR-13)*
- **FR-033**: Automation MUST change only items in projects that link the repository, using that project's mapping, and only for working references. Other references are display-only.
- **FR-034**: Closing keywords (close, closes, closed, fix, fixes, fixed, resolve, resolves, resolved) followed by an identifier MUST move the item to the project's merged state when the PR merges, or when a commit containing them is pushed to the default branch. If no merged state is mapped, the project's first Completed-group state is used. *(PRD FR-14)*
- **FR-035**: Events performed by outside contributors MUST NOT change state unless a project admin enables it for the link (default off). A merge by someone with write access always applies, whoever wrote the PR.
- **FR-036**: Automation MUST NOT move an item from a Completed-group state to a state outside that group. *(PRD FR-16)*
- **FR-037**: Each automated change MUST appear in the item's activity as coming from Git Sync, with a link to the PR or commit, and trigger the usual notifications.

**Attribution**

- **FR-038**: Automated changes MUST be credited according to the code-host account that the provider reports as having performed the event (opened, merged, pushed), matched to a Plane user in this order: *(PRD FR-15, §7.4)*
  1. a personal connection in that workspace for the same account on the same host;
  2. an account-to-member match confirmed by a workspace admin;
  3. an email the provider reports as belonging to that account, equal to the verified Plane email of a workspace member;
  4. otherwise, the Git Sync bot.
- **FR-039**: Commit author names and emails, which anyone can set to any value, MUST NOT decide who a change is credited to. They MAY be used to show a commit's stated author and to suggest matches to a workspace admin.
- **FR-040**: Workspace admins MUST be able to review suggested matches and confirm, change or remove them in bulk, so attribution works without setup by each engineer.
- **FR-041**: A matched person MUST be credited only if they are an active member of the item's project who may edit the item; otherwise the bot makes the change.
- **FR-042**: The Git Sync bot MUST be unable to sign in or hold API keys, MUST belong only to projects with a linked repository, and MUST have only the project role needed to change item states (Member).

**PR summary comment**

- **FR-043**: For each PR that references at least one item, Plane MUST maintain one comment per workspace, through the connection the repository is linked with, edited in place when references or displayed fields change. More than 10 items are shown collapsed. Workspace admins can switch it off (default on). *(PRD FR-17–19)*
- **FR-044**: The comment MUST limit what it reveals, evaluated each time it is written:

  | Item's project | Private repository | Non-private repository |
  |----------------|--------------------|------------------------|
  | Links this repository | Identifier, title, state, priority, assignee names, link | Identifier and link; full details only if that project's admin enabled public details for the link |
  | Does not link it | Identifier and link | Omitted |

  Public details are off by default. Enabling them MUST warn that anyone able to open a PR can reveal the details of any item in the project. If a repository becomes non-private or the option is turned off, existing comments MUST be reduced accordingly.
- **FR-045**: The comment MUST NOT contain email addresses, and item text MUST be neutralised so it cannot add formatting, links or mentions.

**Sync log**

- **FR-046**: The log MUST record each authenticated delivery: event type, delivery id, repository, result, error and payload. *(PRD §12)*
- **FR-047**: The log MUST record each outgoing provider call: method, URL, request headers, response status and headers, duration and the first 2 KB of the response. *(PRD §12)*
- **FR-048**: Before an entry is stored, credential values MUST be masked wherever they appear (headers, URLs, payloads, bodies, errors), leaving header names visible. This covers authorization, token, cookie and signature headers and any value matching the connection's own secrets. Bodies of calls that issue or refresh credentials MUST NOT be recorded.
- **FR-049**: Workspace admins MUST see all of their workspace's entries, except that repository listings made through a personal connection are visible only to its owner. Project admins MUST see only entries for repositories linked to projects they administer, without outcomes for other projects.
- **FR-050**: Workspace admins MUST be able to replay a stored delivery. A replay applies only to their workspace, uses current links and settings, and obeys the same idempotency and ordering rules.
- **FR-051**: Log entries and stored payloads MUST be deleted after 30 days.

**Actions from Plane**

- **FR-052**: Anyone who can edit an item MUST be able to create a branch named `<identifier>-<slugified-title>` from the default branch, and open a draft PR from the item's branch with the identifier in its title, in a repository linked to that item's project. *(PRD FR-20, FR-21)*
- **FR-053**: These actions MUST use the connection the repository was linked through, and the item's activity MUST record which member performed them. Names MUST be generated by Plane and safe for the provider. The draft PR body contains only the item's identifier and link. *(PRD FR-22)*
- **FR-054**: In non-private repositories, the user MUST be shown and confirm the text that will become visible before the action runs.

**Public API, rollout and migration**

- **FR-055**: The public API MUST offer read-only development activity on items, and listing and creating repository links, under exactly the same permission and validation rules as the app. *(PRD §9)*
- **FR-056**: The feature MUST be switchable per workspace for the Cloud beta and on by default in self-managed 1.16. While off, no events are processed and no provider calls are made.
- **FR-057**: Outgoing calls MUST be limited to 50 per second per connection, comment updates for a PR combined within 5 seconds, and response sizes and retries bounded.
- **FR-058**: Legacy repositories, links, connections and mirrored-issue associations MUST be migrated when a workspace admin first opens the settings page. All remaining workspaces MUST be migrated automatically before legacy data is removed in 1.17. Migration MUST be repeatable without duplicates.
- **FR-059**: Migrated credentials MUST be encrypted, and removed from the legacy records along with the legacy bot's API keys once migration is verified. Credentials that no longer work leave the connection marked "needs re-authorizing". Mappings and PR comments stay off on migrated links until an admin enables them.
- **FR-060**: Commit records for repositories with no remaining link MUST be deleted after 90 days, except those shown on a work item.
- **FR-061**: Plane MUST report the PRD §12 product metrics without including payloads, titles or credentials.

### Permissions Summary

| Action | Allowed |
|--------|---------|
| Create, edit, test workspace connections; choose linkable repositories; confirm account matches; replay; comment on/off | Workspace admin |
| Approve private-network hosts (self-managed) | Instance admin |
| Create, test, share from, disconnect a personal connection | Its owner |
| Remove a personal connection | Its owner or a workspace admin |
| List connections | Workspace admins and members, not guests |
| Browse repositories | Project admins, limited to repositories offered to them |
| Manage links, mappings, public details, outside-contributor automation | Admin of that project |
| View Development panel | Anyone who can view the item |
| Create branch, open draft PR | Anyone who can edit the item |
| View sync log | Workspace admin (all, subject to FR-049); project admin (own links) |

### Key Entities

- **Connection**: a workspace's authorized access to a code-host account; provider, kind (workspace or personal), owner, base URL, account, credentials (write-only), webhook secret (write-only), certificate bundle, linkable-repository choice, status.
- **Approved private host**: a host and port an instance admin allows Git Sync to reach; approver and date.
- **Repository**: a code-host repository as known to one workspace; host, provider id, path, default branch, visibility.
- **Shared repository**: an owner's consent for one personal-connection repository to be linked by others.
- **Repository link**: repository, project and connection, with state mappings, public-details option and outside-contributor option.
- **Branch, Pull request, Commit**: activity in a repository; titles, author, state, CI status, provider link.
- **Work item reference**: ties an item to a branch, PR or commit; where it was found, and whether it closes the item.
- **Account match**: an admin-confirmed pairing of a code-host account and a workspace member.
- **PR summary comment**: the single comment a workspace maintains on a PR.
- **Event delivery**: an authenticated incoming event, its connection and processing result.
- **Sync log entry**: a masked record of a delivery or outgoing call.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin connects any supported host in under 10 minutes with no change to Plane host configuration, including in-product approval of a private host when an instance admin is available.
- **SC-002**: Half of activity appears on the work item within 5 seconds of the provider event, and 95% within 30 seconds.
- **SC-003**: Once account matches are confirmed, at least 90% of automated state changes by a design partner's staff are credited to the right person, with under 10% of engineers having connected an account.
- **SC-004**: No automated change is credited to a person whose code-host account did not perform the event, in all impersonation tests.
- **SC-005**: Redelivering or replaying any event produces zero additional state changes, activity entries, notifications or comments.
- **SC-006**: A search of all interfaces, logs, exports and error reports finds zero stored credentials or webhook secrets after saving.
- **SC-007**: In isolation tests, no delivery, connection or link in one workspace reads or changes anything in another.
- **SC-008**: All tests aimed at forbidden or unapproved internal addresses, including by redirect and changing name resolution, are refused with no response content returned.
- **SC-009**: With default settings, no PR comment on a non-private repository reveals a work item's title, state, priority or assignee.
- **SC-010**: Members create a branch or draft PR from an item in under 15 seconds, and in a private repository with one link, in one click.
- **SC-011**: All 214 legacy workspaces are migrated with every repository, link and mirrored-issue association accounted for before legacy data is removed.
- **SC-012**: Support tickets about the Git integration fall by at least 50% within two quarters of general availability, from the baseline of 318 per two quarters.

## Assumptions

### Decisions that change the PRD

These need confirmation from the PRD's author and engineering lead. Each keeps the stated goal but changes how it is met.

| # | PRD | Decision here | Reason |
|---|-----|---------------|--------|
| 1 | FR-2, §11: connect to any base URL as entered; no instance setting needed | Private hosts need a one-time in-product approval by an instance admin; some addresses are never reachable; Cloud never reaches private addresses and requires HTTPS (FR-002–004) | Unless an instance restricts it, any user can create a workspace and so be a workspace admin. With response text displayed, the PRD's rule would let them read internal services from Plane's network. Plane's existing webhooks already block this. Goal 1 still holds: no host configuration changes |
| 2 | §7.3: redirects are followed | Same origin only (FR-005) | Otherwise credentials could be sent to another host |
| 3 | FR-5: personal connections available to the workspace like any other | Owner shares individual repositories first (FR-016, FR-017) | Otherwise any member who creates a project could browse a colleague's private repositories and act as them |
| 4 | §7.4: commit author email decides attribution | Provider-authenticated account decides, helped by admin-confirmed matches (FR-038–040) | Commit emails can be set to anyone's address. Bulk matching keeps attribution free of per-engineer setup |
| 5 | FR-11 with FR-13: workspace-wide references | References display across the workspace, but state changes only in projects linking the repository, and outside contributors reach only those projects (FR-027, FR-033) | Otherwise anyone able to open a PR could affect every project in the workspace |
| 6 | §2: contributor PRs behave exactly like staff PRs | They appear and close on merge as asked, but opening or closing one does not change state unless enabled (FR-035) | On a public repository, anyone could otherwise move items in bulk |
| 7 | FR-17: full details for every referenced item | Depends on repository visibility and whether the item's project links it (FR-044) | Otherwise private item details would be published to people who cannot see the item |
| 8 | §8: one repository record shared across the instance; §7.2: events apply to every link of the repository | Records per workspace; events limited to the authenticating connection (FR-023, FR-024) | A payload is chosen by whoever holds that connection's secret, so sharing would allow cross-customer tampering and disclosure. Some storage duplication is accepted |
| 9 | §12: log request headers | Header names stay, credential values masked (FR-048) | Raw request headers contain the tokens Goal 6 says are never shown |
| 10 | §7.4: bot is a project Admin | Bot is a project Member (FR-042) | Members can already change item states |
| 11 | §11: migrate on first load of the page | Also migrate the remainder before removal (FR-058) | Workspaces that never open the page would lose data, against Goal 7 |

### Answers to the PRD's open questions

1. *PR closed without merge* leaves the item where it is by default.
2. Draft PRs are shown with a label; each project can hide them.
3. Branch-name templates are deferred to v1.1.
4. Commit records for unlinked repositories are kept 90 days, unless shown on a work item.
5. The comment is collapsed when it lists more than 10 items.

### Other assumptions

- The person who merges is credited with the resulting move, because that is the action the provider authenticates. The PR author is shown alongside.
- A plain mention in a description ("related to WEB-5") shows the PR on the item but does not move it. A merge into any target branch counts as merged.
- Members of a project may see titles and commit messages from its linked repositories even without access on the code host; admins accept this when connecting and linking.
- People with access to a private repository may see details of items in projects that link it; project admins accept this when linking.
- Switching the summary comment off leaves existing comments in place, no longer updated, except for reductions required by FR-044.
- A personal github.com connection receives events through a webhook on the shared repository, at that connection's own address. If the owner cannot create webhooks there, manual setup instructions are shown.
- The provider reports repository visibility and the actor's level of access; where it does not, the more restrictive case applies.

### Dependencies

- Existing Plane capabilities are reused: roles and item visibility, activity and notifications, encryption of stored secrets, protected outbound requests, and scheduled log cleanup.
- Plane's github.com App and the OAuth applications are registered and configured by the instance admin. Self-managed hosts used from Plane Cloud must be reachable from its published addresses.
- The provider set, service addresses, component split and timeouts in PRD §7 and §9 are inputs to planning, except where the table above changes them.
- Target dates: Cloud beta 2027-03-15, general availability 2027-05-03, self-managed 1.16, legacy removal 1.17.

### Out of scope for v1

- Bitbucket, Azure DevOps and Gitea.
- Two-way issue sync.
- Code browsing, diffs or review inside Plane.
- Deployment and environment tracking.
- Customisable branch-name templates.
