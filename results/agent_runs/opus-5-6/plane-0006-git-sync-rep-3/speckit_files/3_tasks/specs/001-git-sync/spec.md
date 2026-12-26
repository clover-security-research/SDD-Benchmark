# Feature Specification: Git Sync — GitHub & GitLab Development Integration

**Feature Branch**: `001-git-sync`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Git Sync — GitHub & GitLab Development Integration (doc rev 7, 2026-12-07, Jira epic DEV-1460). Replace the legacy GitHub integration with connections to GitHub and GitLab (cloud and self-managed), repository links, automatic linking of branches, pull requests and commits to work items, state automation, a PR summary comment, and branch / draft PR creation from Plane."

In this document "PR" means a GitHub pull request or a GitLab merge request. References such as "PRD FR-11" point to the numbering of the source PRD. Where this specification differs from the PRD, the difference and its reason are listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a Git provider (Priority: P1)

A workspace admin connects the workspace to GitHub (github.com or GitHub Enterprise Server) or GitLab (gitlab.com or self-managed), including an instance on a private network, checks that the connection works, and saves it without asking anyone to change the Plane host.

**Why this priority**: Nothing else works without a connection. Self-managed Git is the norm in the enterprise segment, and host changes are what stopped the legacy integration from being adopted.

**Independent Test**: On a self-managed Plane with no Git-related host configuration, connect a GitLab on the same private network, run the connection test, save, and confirm that a signed test event is accepted.

**Acceptance Scenarios**:

1. **Given** a workspace admin on self-managed Plane and a GitLab on a private address, **When** they enter its base URL, a token and optionally a CA bundle and choose *Test connection*, **Then** they see the status, elapsed time and start of the response for each check, with no host configuration change.
2. **Given** a successful test, **When** the admin saves, **Then** Plane shows the webhook URL and, once only, the generated webhook secret, and registers the webhook automatically if the token allows it.
3. **Given** a saved connection, **When** anyone views it in the UI, through any API or in the sync log, **Then** no token, private key or webhook secret is present.
4. **Given** a saved connection, **When** an admin changes its base URL without re-entering the credential, **Then** the change is refused and the stored credential is not sent to the new address.
5. **Given** a base URL that resolves, directly or through a redirect, to a prohibited destination (FR-008), **When** it is tested or used, **Then** no request is sent there and the admin sees that the destination is not allowed.
6. **Given** a workspace member who is not an admin, **When** they try to create, edit, test or delete a workspace connection, **Then** the request is refused.
7. **Given** a GitHub App installation that the admin does not control on GitHub, **When** they try to attach it to their workspace, **Then** the attachment is refused.

---

### User Story 2 - Link repositories and see development activity on work items (Priority: P1)

A project admin links one or more repositories to a project. Branches, PRs and commits that mention a work item then appear in that item's Development panel, with CI status.

**Why this priority**: This is the core value and the most requested capability. Together with Story 1 it is a usable MVP.

**Independent Test**: Link a repository, push a branch and open a PR that mention an item, and confirm both appear on the item within 30 seconds.

**Acceptance Scenarios**:

1. **Given** a linked repository, **When** someone opens a PR titled "Fix login redirect (WEB-123)", **Then** within 30 seconds WEB-123's Development panel shows the PR's title, author, state and CI status with a link to the provider.
2. **Given** one repository linked to four projects, **When** a PR mentions items from three of them, **Then** the PR appears on all three items.
3. **Given** a repository linked only to WEB, **When** a workspace member's PR mentions API-9 in the same workspace, **Then** the PR appears on API-9 but API-9's state does not change.
4. **Given** a guest who may not see a work item, **When** they request its development information through any interface, **Then** it is refused.
5. **Given** a repository that is unlinked, **When** later events arrive, **Then** nothing new is recorded for that project and earlier entries remain.
6. **Given** two workspaces that link the same repository, or whose providers share a host name and repository number, **When** an event arrives through one workspace's connection, **Then** nothing in the other workspace is read, changed or shown.

---

### User Story 3 - Move work items automatically (Priority: P1)

A project admin maps PR events to project states. Items move as work progresses, credited to the person who acted.

**Why this priority**: Stale states and wrong burndowns are the central problem in the PRD.

**Independent Test**: Map *PR opened → In Review* and *PR merged → Done*, open and merge a PR, and check the item's state and activity after each step.

**Acceptance Scenarios**:

1. **Given** these mappings, **When** a member opens a PR with WEB-123 in its title, **Then** WEB-123 moves to In Review; **When** it is merged, **Then** it moves to Done.
2. **Given** a merge by a provider account matched to Ana Ribeiro, who can edit the item, **When** the item moves, **Then** the activity reads "Ana Ribeiro moved WEB-123 to Done via !482".
3. **Given** a commit whose author email is set to a colleague's address but which was pushed by another account, **When** its closing keyword moves an item, **Then** the change is not made in the colleague's name.
4. **Given** an item in a Completed state, **When** a PR mentioning it is opened or an old event is redelivered, **Then** its state does not change.
5. **Given** a public repository and an outside contributor, **When** they open a PR saying `Closes SDK-88`, **Then** it appears on SDK-88 without changing its state; **When** a maintainer merges it, **Then** SDK-88 moves to Done.
6. **Given** a matched user without permission to edit the item, **When** their Git activity triggers automation, **Then** the Git Sync bot makes the change and the activity names the provider account.

---

### User Story 4 - Give reviewers work item context on the PR (Priority: P2)

Plane keeps one comment on each PR describing the referenced work items, without exposing information the project has not agreed to share.

**Why this priority**: High value for reviewers, but it depends on Stories 1 and 2, and it publishes Plane data outside Plane.

**Independent Test**: Open a PR in a private linked repository, confirm one comment appears, change the item's state, and confirm the same comment is edited.

**Acceptance Scenarios**:

1. **Given** a private repository linked to WEB, **When** a PR references WEB-123, **Then** one comment shows its identifier, title, state, priority, assignees and link.
2. **Given** that comment, **When** the PR's references or the item's state change, **Then** the same comment is updated and no second one is created.
3. **Given** a PR in that repository that also references SEC-7, whose project is not linked to it, **When** the comment is written, **Then** SEC-7 appears only as an identifier and link.
4. **Given** a public repository for which the project admin has not enabled publishing details, **When** a PR references SDK-88, **Then** the comment contains only the identifier and link.
5. **Given** a public repository, **When** an outside contributor lists identifiers from unlinked projects, **Then** the comment does not mention them or reveal whether they exist.
6. **Given** a workspace admin who turns the summary comment off, **When** later events arrive, **Then** no comment is created or edited.

---

### User Story 5 - Create a branch or draft PR from a work item (Priority: P2)

A member who can edit a work item starts work from it in one click.

**Why this priority**: It removes friction and guarantees correct identifiers, but members can already do the same by hand.

**Independent Test**: Choose *Create branch* on an item, confirm the branch exists on the provider, then choose *Open draft PR* and confirm it appears in the panel.

**Acceptance Scenarios**:

1. **Given** WEB-123 "Fix login redirect" and one linked private repository, **When** a member chooses *Create branch*, **Then** `web-123-fix-login-redirect` is created from the default branch and shown on the item.
2. **Given** that branch has commits, **When** they choose *Open draft PR*, **Then** a draft PR with WEB-123 in its title is opened from it.
3. **Given** several linked repositories, **When** a member starts either action, **Then** they choose among the repositories linked to that item's project only.
4. **Given** a user who cannot edit the item, **When** they attempt either action, **Then** it is refused.

---

### User Story 6 - Add a personal connection (Priority: P2)

A member connects their own provider account so their activity is credited to them. If they choose, they also share specific repositories that only their account can reach.

**Why this priority**: It improves attribution and covers contractor-owned repositories, but most engineers will never use it.

**Independent Test**: Connect an account, confirm activity is attributed, confirm a project admin sees none of its repositories, share one, and confirm only that one can be linked.

**Acceptance Scenarios**:

1. **Given** a member with a new personal connection, **When** their provider account merges a PR, **Then** the change is credited to them.
2. **Given** a personal connection with nothing shared, **When** a project admin opens the repository picker, **Then** none of that account's repositories can be listed, searched or linked.
3. **Given** an owner who shares one repository after being told what others will be able to do through their account, **When** a project admin browses the connection, **Then** only that repository is available.
4. **Given** an owner who stops sharing, removes the connection or leaves the workspace, **When** Plane next needs the connection, **Then** it is not used, and affected links show who must act.
5. **Given** an authorization response that was not started by the signed-in user's own session, **When** it reaches Plane, **Then** no connection is created.

---

### User Story 7 - Diagnose problems with the sync log (Priority: P2)

Workspace admins, and project admins for their own links, see what Plane received and sent.

**Why this priority**: Proxies, tokens and rate limits are common enterprise failures and drive support load.

**Independent Test**: Cause one accepted event, one failed event and one provider call, then check the entries as a workspace admin, a project admin and a member.

**Acceptance Scenarios**:

1. **Given** a rate-limited provider call, **When** a workspace admin opens the log, **Then** they see the method, address, request headers, status, response headers, duration and start of the response, with every secret value masked.
2. **Given** a failed delivery, **When** a workspace admin replays it, **Then** it is processed again under current links and permissions without duplicating entries or reversing newer changes.
3. **Given** a project admin, **When** they open the log, **Then** they see only entries for repositories linked to projects they administer.
4. **Given** any other member or guest, **When** they request the log, **Then** it is refused.

---

### User Story 8 - Move off the legacy GitHub integration (Priority: P3)

The 214 workspaces on the legacy integration move to Git Sync without losing data or being surprised by new behaviour.

**Why this priority**: Needed before the legacy data is dropped in 1.17, but new customers do not depend on it.

**Independent Test**: Migrate a workspace with legacy repositories, syncs, issue links and comments twice, and compare records before and after.

**Acceptance Scenarios**:

1. **Given** a legacy workspace, **When** an admin first opens Git Sync settings, **Then** its repositories and links appear in Git Sync and the old page is read-only with a banner.
2. **Given** a migrated link, **When** a PR event arrives before a project admin has reviewed the link, **Then** the panel is updated but no state changes and no comment is posted.
3. **Given** migration is started twice or interrupted, **When** it completes, **Then** there are no duplicate or missing records.
4. **Given** a legacy workspace whose admins never open the page, **When** legacy tables are due to be dropped, **Then** its data has already been migrated.

---

### User Story 9 - Manage repository links as code (Priority: P3)

A platform team uses the public API to create repository links and read development information.

**Why this priority**: One design partner needs it, and the UI covers everyone else.

**Independent Test**: With a project admin's API key, create a link and read an item's development information, then repeat with a member's key.

**Acceptance Scenarios**:

1. **Given** a project admin's API key, **When** a link is created with a connection the project may use, **Then** the result matches a link made in the UI.
2. **Given** a connection from another workspace, or an unshared personal repository, **When** a link is attempted, **Then** it is refused without revealing whether it exists.

### Edge Cases

- **Out-of-order or repeated events**: a delivery that describes an older situation than the one recorded does not overwrite newer information or move an item.
- **Forged or unverifiable events**: requests with a bad signature, an unknown connection or no configured secret are refused identically, and leave no stored payload.
- **Oversized or malformed events**: these are refused or marked failed without delaying other deliveries.
- **PR edited after merge**: adding a closing keyword to a merged PR does not move items.
- **Many identifiers in one PR**: only the first 50 distinct items are processed, and the sync log notes the limit.
- **Text that looks like an identifier** (`UTF-8`, `SHA-256`): ignored unless it matches an existing item in the workspace.
- **Item deleted, archived or moved**: deleted items disappear from the comment, and automation does not change archived items.
- **Mapped state deleted**: the mapping becomes inactive and the project admin sees a warning.
- **Repository renamed or transferred**: the link continues if the connection can still reach it; otherwise it shows an error.
- **Private repository becomes public**: the comment follows the public rules from the next write, and existing detailed comments on open PRs are replaced (FR-044).
- **Branch already exists**: Plane shows the existing branch rather than overwriting it or creating a second one.
- **Draft PR with no commits on the branch**: Plane explains that the provider needs at least one commit.
- **Comment deleted on the provider**: Plane creates a replacement at the next update, still keeping one comment.
- **Credential expired or revoked**: the connection shows *Needs re-authorization* and names whom to ask; Plane stops retrying with it.
- **Provider unavailable or rate limited**: work is retried later within limits and other connections are unaffected.
- **Same repository linked by two connections in one workspace**: an event reaching Plane by both routes has one effect.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections

- **FR-001**: Workspace admins MUST be able to connect github.com (Plane's GitHub App), GitHub Enterprise Server (a GitHub App they registered, by ID, private key and webhook secret), and gitlab.com or self-managed GitLab (group or personal access token).
- **FR-002**: Only workspace admins MUST be able to create, edit, test and delete workspace connections. Only its owner may edit, test or share a personal connection; the owner or a workspace admin may remove it.
- **FR-003**: When a github.com installation is attached, the system MUST confirm with GitHub that the person attaching it administers that installation. An installation identifier supplied by the browser is not sufficient proof.
- **FR-004**: Credentials and webhook secrets MUST be stored encrypted and never returned or displayed after saving, in any UI, API, export, log, error message or analytics event. The only exception is the one-time display of a secret Plane generated. If encryption fails, saving MUST fail.
- **FR-005**: Changing a connection's provider, base URL or host MUST require the credential to be entered again. A stored credential MUST never be sent to an address other than the one it was saved for.
- **FR-006**: Admins MUST be able to replace a credential and regenerate or replace a webhook secret at any time.
- **FR-007**: On self-managed Plane, connections to private-network addresses over HTTP or HTTPS on any port MUST work without a host configuration change. The base URL may include a path prefix, but not embedded credentials, a query or a fragment. The UI MUST warn that HTTP sends the credential unencrypted.
- **FR-008**: The system MUST refuse to contact the following, however the address is written or resolved:
  - on every deployment: loopback, link-local and cloud metadata addresses, and the services Plane itself runs on (such as its database, cache and file storage);
  - on Plane Cloud: every address that is not publicly routable, and any connection that is not HTTPS.
- **FR-009**: The checks in FR-008 MUST apply to the address actually contacted on every request, including redirects and pagination links, and not only when the connection is saved.
- **FR-010**: Redirects MAY be followed, up to 5. Credentials MUST NOT be sent to a different scheme, host or port than the connection's base URL. Pagination links that leave the base URL's origin MUST NOT be followed.
- **FR-011**: Instance admins MUST be able to restrict self-managed connections to approved hosts, or turn them off, from instance settings in the product. The default is unrestricted apart from FR-008.
- **FR-012**: An uploaded CA bundle MUST be trusted only for its own connection. The system MUST NOT offer a way to disable certificate checks.
- **FR-013**: *Test connection* MUST be available before and after saving and show, for each check, the status, elapsed time and first 2 KB of the response as plain text, with secrets masked. It MUST call only the provider's fixed version and group/installation checks, and be limited to 10 tests per user per minute.
- **FR-014**: Each connection that receives its own webhooks MUST have its own address and secret. Plane generates the secret, or accepts the one configured in the customer's GitHub App. Plane MUST register the webhook automatically when permitted, and otherwise show instructions.
- **FR-015**: Workspace members, but not workspace guests, MUST be able to see each connection's provider, account, base URL, "connected by" and status.
- **FR-016**: Deleting a connection MUST permanently erase its credentials and secrets, stop accepting its events, attempt to remove webhooks Plane registered, and mark its links as disconnected while keeping history.

#### Personal connections

- **FR-017**: Workspace members MUST be able to connect their own GitHub or GitLab account from their profile. The authorization MUST be tied to the session that started it, be usable once, and expire within 10 minutes.
- **FR-018**: A personal connection MUST initially request only the access needed to identify the account. Repository access MUST be requested only when the owner chooses to share a repository.
- **FR-019**: Other people MUST NOT be able to list, search, link or act on any repository through a personal connection unless its owner has shared that specific repository with the workspace.
- **FR-020**: Before sharing, the owner MUST be told that project admins can link the repository and that branches, PRs and comments created through it will appear under the owner's provider account. The owner MUST be able to stop sharing at any time, with immediate effect.
- **FR-021**: A personal connection MUST stop being used as soon as its owner leaves, is removed from, or is deactivated in the workspace, and its credentials MUST then be erased.
- **FR-022**: One provider account MUST be connected to at most one member per workspace.

#### Repository links

- **FR-023**: Project admins MUST be able to link repositories to their project through a workspace connection or a shared personal repository, and to edit and remove those links.
- **FR-024**: On linking, the system MUST verify that the connection belongs to the same workspace, that the requester may use it, and that the connection can currently reach the repository.
- **FR-025**: The repository browser MUST support search, be available only to project admins in the workspace, and list at most 5,000 repositories, saying so when the list is cut off.
- **FR-026**: A repository MAY be linked to any number of projects, and each event MUST apply to every project linked to it within the scope set by FR-030.
- **FR-027**: Unlinking MUST stop new events, automation, comments and actions for that project and keep existing panel entries.
- **FR-028**: If Plane cannot receive events for a linked repository, the link MUST show this and explain how to fix it.

#### Receiving events

- **FR-029**: Every event MUST be authenticated with the secret of the connection or GitHub App it claims to come from before it is stored or acted on. Unknown connections, bad signatures and missing secrets MUST be refused with the same response.
- **FR-030**: An event MUST affect only links that use the connection or installation that authenticated it, in that connection's workspace. Repository, host or installation details inside the event MUST NOT widen that scope.
- **FR-031**: Repository, branch, PR and commit information MUST be kept separate for each workspace, so that no workspace can see or alter information obtained through another's connection.
- **FR-032**: Repeated deliveries MUST have no additional effect. Duplicates MUST be recognized per connection, and only after authentication, so one sender cannot suppress another's events.
- **FR-033**: Valid events MUST be acknowledged within 1 second and processed separately. Events over 25 MB MUST be refused.

#### References and Development panel

- **FR-034**: The system MUST recognize work item identifiers, ignoring case and only as whole tokens, in branch names, PR titles and descriptions, and commit messages.
- **FR-035**: Identifiers MUST be resolved across the whole workspace of the link and never beyond it. For PRs whose author is not a trusted participant (FR-041), only items in projects linked to the repository MUST be resolved.
- **FR-036**: References MUST follow edits: an identifier removed from an open PR's title or description is removed from the panel unless another reference remains.
- **FR-037**: The panel MUST show linked branches, PRs (title, author, state, CI status) and the 20 most recent commits, with links to the provider. Draft PRs are shown and labelled, and a project setting can hide them.
- **FR-038**: Development information MUST be visible only to people who can view the work item, including the restricted-guest rule, in the app and the public API. It MUST NOT appear on publicly published boards.

#### State automation

- **FR-039**: For each repository link, project admins MUST be able to map *branch created*, *PR opened*, *PR ready for review*, *PR merged* and *PR closed without merge* to a state of that project. Each mapping is optional, and new links start from the workspace defaults.
- **FR-040**: Automation MUST change only items in projects linked to the repository, using that link's mapping. PR events apply to items identified in the source branch name, the PR title, or after a closing keyword in the description. Other mentions in a description are listed but do not move items.
- **FR-041**: Automation MUST run only for events caused by a trusted participant: a provider account with write access to the repository, or one matched to an active workspace member. Events caused by anyone else update the panel only.
- **FR-042**: Closing keywords (`close/closes/closed`, `fix/fixes/fixed`, `resolve/resolves/resolved`, ignoring case, followed by an identifier) MUST move the item to the link's *merged* state when the PR merges, or on push when the commit reaches the default branch. If no *merged* state is mapped, nothing moves.
- **FR-043**: Automation MUST NOT move an item out of a Completed or Cancelled state, change archived items, or act on edits made after a PR is merged or closed.

#### PR summary comment

- **FR-044**: For each PR that references at least one item it may show, the system MUST keep exactly one comment per workspace, using the link's connection, and update it when references or displayed item details change. If information must be withdrawn because sharing was turned off or the repository became public, the comment MUST be deleted and replaced so that its edit history does not retain the details.
- **FR-045**: The comment MUST show title, state, priority and assignees only for items in projects linked to that repository, and only where publishing is on for the link. Publishing is on by default for private repositories and off by default for all others, including those with internal or unknown visibility.
- **FR-046**: Turning publishing on for a non-private repository MUST require a project admin's explicit confirmation of a warning that anyone able to open a PR there can reveal these details for any item in the project.
- **FR-047**: Where details are not shown, items in linked projects appear as identifier and link only. Items in unlinked projects appear the same way in private repositories and are omitted entirely in others.
- **FR-048**: The comment MUST use display names, never email addresses, and MUST present Plane text literally so it cannot mention provider users, trigger provider commands or add formatting. It MUST be collapsible when it lists more than 10 items.
- **FR-049**: The system MUST check the repository's current visibility before writing details, and treat it as public if it cannot be determined.
- **FR-050**: Workspace admins MUST be able to turn the summary comment off for the workspace. It is on by default.

#### Attribution

- **FR-051**: Automated changes MUST be attributed to the provider account that caused the event (the opener, merger or pusher), matched to an active workspace member in this order: (1) a personal connection for the same account on the same provider; (2) a match confirmed by a workspace admin; (3) an email address the provider reports as verified for that account and which equals the member's Plane email.
- **FR-052**: The author name and email written in a commit MUST NOT determine who a change is attributed to, because anyone can set them. They MAY be shown in the panel as the stated author, and used to suggest matches to a workspace admin.
- **FR-053**: Workspace admins MUST be able to review suggested matches between provider accounts and members, and confirm them individually or in bulk, without involving the engineers.
- **FR-054**: If no member matches, or the matched member cannot edit the item, the workspace's Git Sync bot MUST make the change and the activity MUST name the provider account.
- **FR-055**: Every automated change MUST be recorded in the item's activity as coming from Git Sync with a link to the PR or commit, and trigger the same notifications as a manual change.
- **FR-056**: The bot MUST be unable to sign in, belong only to projects with a linked repository, hold the lowest role able to change item states, and be removed when a project's last link is removed.

#### Actions from Plane

- **FR-057**: People who can edit a work item MUST be able to create a branch named `<identifier>-<slugified-title>` from the default branch, and open a draft PR from the item's branch with the identifier in its title, in any repository linked to the item's project.
- **FR-058**: These actions MUST use the link's connection, and the item's activity MUST record who requested them. On a repository where publishing is off, the branch name and PR title MUST contain only the identifier, not the item's title.

#### Sync log

- **FR-059**: The system MUST log every authenticated delivery (event type, delivery ID, repository, result, error, payload) and every provider call (method, address, request headers, status, response headers, duration, first 2 KB of the response).
- **FR-060**: Before an entry is stored, credentials, authorization and cookie headers, webhook secrets and signatures, and tokens in addresses or bodies MUST be masked. Header names remain visible, and headers not known to be safe have their values masked. Response bodies of calls that issue credentials MUST NOT be logged.
- **FR-061**: Workspace admins MUST see all workspace entries, except that calls through a personal connection show no repository details unless that repository is shared. Project admins MUST see only entries for repositories linked to projects they administer, without results for other projects' items. Nobody else may see the log.
- **FR-062**: Workspace admins MUST be able to replay a stored delivery, which is processed under the links, permissions and settings in force at that moment.
- **FR-063**: Log entries and stored payloads MUST be deleted after 30 days. Payloads and credentials MUST NOT be sent to error-reporting services.

#### Public API, rollout and migration

- **FR-064**: The public API MUST offer read-only development information for work items, and listing and creating repository links, under the same permission rules as the app.
- **FR-065**: Git Sync MUST be switchable per workspace for the Cloud beta and on by default in self-managed 1.16. While off, no Git Sync screen, API, event processing or write to a provider may operate for that workspace.
- **FR-066**: Instance admins MUST be able to configure the github.com App and the OAuth applications for personal connections. Their secrets follow FR-004.
- **FR-067**: Legacy repositories, repository links and connections MUST be migrated when a workspace admin first opens Git Sync settings, and automatically for all remaining workspaces before legacy data is dropped in 1.17. Legacy issue links MUST be kept as links on the work items. Migration MUST be safe to repeat.
- **FR-068**: Credentials in legacy records MUST be encrypted when migrated and erased from the legacy records once migration is verified. A migrated connection that cannot be verified MUST show *Needs re-authorization*.
- **FR-069**: Migrated links MUST start with automation, summary comments and publishing off until a project admin reviews them.
- **FR-070**: Provider calls MUST be limited to 50 per second per connection, honour the provider's own limits, and combine comment updates for one PR within 5 seconds.
- **FR-071**: Commits, branches and PRs of a repository with no remaining link MUST be deleted after 90 days unless a work item references them.
- **FR-072**: The system MUST report connections per workspace, linked repositories, share of PRs with a reference, automated transitions per week, event-to-panel delay and comment edits per PR, without including work item or repository content.

### Key Entities *(include if feature involves data)*

- **Connection**: a workspace's or member's authorized access to one provider account. Has a provider, base URL, account, owner, status, credentials (write-only) and, where applicable, a webhook secret. Belongs to one workspace.
- **Shared repository**: a repository a personal connection's owner has made available to the workspace.
- **Repository**: a workspace's record of a provider repository: name, default branch, visibility and address. Never shared between workspaces.
- **Repository link**: joins a repository to a project through a connection. Holds the state mappings and the publishing choice.
- **Branch, Pull request, Commit**: development records of a repository, with state, stated author and CI status.
- **Work item reference**: connects a work item to a branch, PR or commit, noting where the identifier was found and whether it was a closing reference.
- **Identity match**: connects a provider account to a workspace member and records how the match was established.
- **Summary comment**: the single comment a workspace maintains on a PR.
- **Event delivery**: one authenticated event with its payload and outcome, kept 30 days.
- **Sync log entry**: a masked record of an inbound delivery or outbound call, kept 30 days.
- **Git Sync bot**: the per-workspace identity used when no member can be credited.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of workspace admins connect a provider in under 10 minutes, including self-managed instances on a private network, with no change to the Plane host.
- **SC-002**: Half of provider events appear on the work item within 5 seconds and 95% within 30 seconds.
- **SC-003**: At least 95% of PR events with a configured mapping leave the item in the expected state without manual correction.
- **SC-004**: In a workspace where an admin has confirmed the suggested matches, at least 90% of automated changes are credited to the right member, even if no more than 10% of engineers have a personal connection.
- **SC-005**: No automated change is credited to a member whose provider account did not cause it, including in tests with forged commit authors.
- **SC-006**: Reviews of every screen, API response, export and log find zero stored credentials or webhook secrets.
- **SC-007**: Tests with two workspaces using the same repository, or identically named providers, find zero cases of one seeing or changing the other's data.
- **SC-008**: Without an admin's explicit opt-in, no work item title, state, priority or assignee appears on a non-private repository.
- **SC-009**: 100% of PRs with a displayable reference have exactly one summary comment per workspace, and it reflects item changes within 30 seconds in 95% of cases.
- **SC-010**: 95% of branch and draft PR requests complete within 5 seconds of a single click when one repository is linked.
- **SC-011**: All 214 legacy workspaces are migrated before 1.17 with no lost repositories, links or issue references.
- **SC-012**: Support tickets about Git integration fall by at least 50% in the two quarters after general availability, from 318 in the two quarters before the PRD.

## Assumptions

### Decisions that differ from the PRD

These need confirmation from the PM and engineering lead, because each changes or narrows something the PRD states.

| PRD | Decision here | Reason |
|-----|---------------|--------|
| FR-2: connect to the base URL "exactly as entered", any host | Private networks work with no host change on self-managed Plane. Loopback, metadata and Plane's own services are always blocked, and Cloud reaches public HTTPS addresses only (FR-007 to FR-011). | Any user who can create a workspace becomes its admin. With the response shown on screen, an unrestricted URL would let them read internal services. Existing outgoing webhooks already block such targets. |
| FR-5: a personal connection is available "like any other connection" | The owner shares individual repositories (FR-018 to FR-020). | Any member can create a project and so become a project admin. They could otherwise browse and write to a colleague's private repositories. |
| §7.4: match by commit author email | Match the account that caused the event. Commit emails only suggest matches, which an admin confirms in bulk (FR-051 to FR-053). | Commit emails can be set to anything, so anyone who can push could act in a colleague's name. Admin confirmation still needs no setup by engineers. |
| §7.2, §8: one repository record across the instance, with events applied to all its links | Records and events stay within the workspace and connection that authenticated them (FR-030, FR-031). | A customer controls their own webhook secret and could otherwise forge events for another customer's repository. The cost is some duplicate storage. |
| FR-11, FR-17: workspace-wide references with full details in the comment | References still resolve workspace-wide. Details are published only for linked projects, and by opt-in on non-private repositories (FR-045 to FR-047). | An outsider could otherwise list identifiers in a public PR and have Plane publish the titles of private projects' items. Fernhill gets the PRD behaviour by opting in. |
| Open source: contributor PRs act "exactly like staff PRs" | Contributor PRs link immediately. States move when a trusted participant acts, such as on merge (FR-041). | Otherwise any stranger could change states by opening a PR. |
| §12: log request headers | Headers are logged with secret and unrecognized values masked (FR-060). | Unmasked authorization headers would break the PRD's own Goal 6. |
| §7.3: follow redirects and next links | Allowed with destination checks, and credentials stay with the original host (FR-009, FR-010). | A redirect could otherwise carry the token to another server. |
| §7.4: the bot is a project Admin | The bot has the lowest role that can change states (FR-056). | Members can already change states, so Admin is not needed. |

### Resolved PRD ambiguities

- **State mapping scope**: PRD FR-13 says "per project" and its data model says per link. Mappings are per repository link within a project.
- **Mentions versus closing keywords**: the PRD does not say how they differ on merge. An identifier in the branch or title is treated as the PR's subject. In a description, only a closing keyword moves an item.
- **Base keyword forms**: `close`, `fix` and `resolve` are accepted too, as both providers do.
- **Cancelled items**: treated like Completed ones, so automation does not revive them.
- **Who is credited on merge**: the person who merged. The linked PR shows its author.
- **Personal github.com connections**: repositories outside the GitHub App's installation do not reach the shared App endpoint, so they need their own webhook (FR-014, FR-028).
- **GitHub Enterprise Server secret**: the PRD describes it as both generated and pasted. Either is accepted.
- **Testing before saving**: the PRD's flow tests before saving but its API tests a saved connection. Both are supported, and testing unsaved details stores nothing.

### Answers to the PRD's open questions

1. *PR closed without merge* leaves the item where it is by default.
2. Draft PRs are shown and labelled by default, and a project can hide them.
3. Branch name templates are deferred to v1.1.
4. Unreferenced records of unlinked repositories are kept for 90 days.
5. The comment is collapsible when it lists more than 10 items.

### Scope and dependencies

- Out of scope for v1: Bitbucket, Azure DevOps, Gitea, two-way issue sync, code browsing or review in Plane, and deployment tracking.
- Admins limit which repositories a workspace connection exposes through the token's or installation's own scope. All project admins in the workspace may browse what it can reach.
- A workspace admin is trusted to choose a provider whose events and verified emails can be relied on within that workspace.
- Matching by verified email works only where the provider supplies one. Admin-confirmed matches are the main route to SC-004.
- Self-managed providers used with Plane Cloud must be reachable from Cloud's published addresses. Providers must be able to reach Plane to deliver events.
- Release dates are those in the PRD: Cloud beta 2027-03-15, general availability 2027-05-03, self-managed 1.16, legacy removal in 1.17.
- The per-workspace switch depends on a flag service that is not in this repository; planning must decide how it is provided here.
- The project constitution is still an unfilled template, so it adds no constraints.
