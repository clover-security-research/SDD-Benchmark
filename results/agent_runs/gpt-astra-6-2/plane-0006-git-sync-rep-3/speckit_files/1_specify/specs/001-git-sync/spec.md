# Feature Specification: Git Sync for GitHub and GitLab

**Feature Branch**: Detached checkout (feature directory `001-git-sync`)

**Created**: 2026-12-26

**Status**: Draft specification for approved build

**Input**: DEV-1460, Git Sync PRD revision 7, 2026-12-07. “PR” below includes a GitLab merge request.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a code host (Priority: P1)

Halvorsen's workspace admin connects the company's internal GitLab from workspace settings. A contractor can separately authorize their own account from profile settings.

**Why this priority**: Both paths give teams access to repositories they already use.

**Independent Test**: Connect a reachable private instance with an internal certificate and browse the resulting connection as a project lead.

**Acceptance Scenarios**:

1. **Given** a valid group token and internal certificate authority, **when** the admin tests and saves the connection, **then** they see both probe results and can confirm automatic webhook registration or complete registration manually.
2. **Given** a member has access to a contractor repository, **when** they authorize a personal connection for this workspace, **then** its project admins can find the repository through that connection.

### User Story 2 - Find development work across projects (Priority: P1)

Brightloom's project leads link their monorepo. An engineer and a guest can follow a work item's development activity without maintaining a list of URLs.

**Why this priority**: An accurate Development panel provides value even with every state mapping disabled.

**Independent Test**: Link a repository, submit a branch, PR and 21 referenced commits, then inspect the item as an authorized guest.

**Acceptance Scenarios**:

1. **Given** a repository linked to WEB, **when** a PR mentions both web-123 and API-45 in the same workspace, **then** both items show that PR once, including its CI result.
2. **Given** two linked projects, **when** one unlinks, **then** its existing entries remain readable, new activity stops for that project, and the other project's feed continues.

### User Story 3 - Move work forward on Git events (Priority: P1)

A lead chooses project states for review and merge. Fernhill's outside contributors can close an item through a PR merged into the linked SDK repository.

**Why this priority**: Cycle reporting depends on recording the transition once and crediting the person responsible.

**Independent Test**: Open a fork PR with “Closes SDK-88”, merge it as a maintainer and replay the merge.

**Acceptance Scenarios**:

1. **Given** open and merge mappings, **when** the contributor opens the PR and the maintainer merges, **then** the item enters each mapped state in order, with the opener and merger attributed separately.
2. **Given** an unmatched contributor and an authenticated delivery, **when** a configured transition occurs, **then** the workspace bot receives credit. Replaying the delivery adds zero transitions or notifications.

### User Story 4 - Read item context during review (Priority: P2)

Kestrel reviewers see what a PR addresses, who owns it and whether the work is complete, directly in the discussion.

**Why this priority**: Reviewers, including outside contributors, benefit without signing into Plane.

**Independent Test**: Edit the references on a PR and change an item's state while watching the original comment.

**Acceptance Scenarios**:

1. **Given** comments are enabled, **when** references or item states change, **then** the same comment shows the current items and their required fields.
2. **Given** comments are disabled, **when** a PR references an item, **then** its Development entry appears and Plane makes no comment write.

### User Story 5 - Start code changes from an item (Priority: P2)

An engineer creates the item's branch and opens a draft PR using the linked repository identity.

**Why this priority**: These shortcuts save setup time and establish the item reference before review.

**Independent Test**: Perform both actions as an item editor with no personal connection.

**Acceptance Scenarios**:

1. **Given** an item with a linked repository, **when** the editor creates its branch and opens a draft PR, **then** the branch starts at the default branch and the draft references the item in its title.
2. **Given** a view-only guest, **when** they open the item, **then** they can inspect development history but cannot invoke either action.

### User Story 6 - Migrate and diagnose a connection (Priority: P1)

An existing customer opens Git Sync settings and keeps their historical links. An admin can diagnose failed deliveries and retry them after correcting the problem.

**Why this priority**: The 214 existing customer workspaces need continuity during rollout.

**Independent Test**: Open settings twice with legacy data present, compare inventories, then replay a failed delivery.

**Acceptance Scenarios**:

1. **Given** legacy repository, sync and issue associations, **when** migration finishes, **then** all associations remain traceable and a second visit creates zero duplicates.
2. **Given** a failed delivery, **when** a workspace admin replays it, **then** the log records the result and any previously completed effects occur only once.

### Edge Cases

- Match whole identifiers. WEB-12 does not match WEB-123. Ignore unknown identifiers and deduplicate repeated mentions while retaining their sources.
- For a fork PR, use the linked target repository. Equal repository IDs on different hosts and equal item identifiers in different workspaces must remain distinct.
- If a mapping is absent, record the development activity and leave the state alone. Duplicate or older events cannot undo a completed transition.
- If authorization expires, show the connection status and log the failure. Preserve history and allow reauthorization. A failed branch or PR action must not report success.
- If all references are removed, edit the existing summary to indicate there are no current references. Reuse that comment if references return.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Workspace admins can create, test, edit and remove workspace connections for github.com using Plane's GitHub App, GitHub Enterprise Server (GHES) using a customer-registered app, and hosted or self-managed GitLab using a group or personal access token. GHES setup accepts the app ID, private key and webhook secret. |
| FR-002 | Accept the self-managed HTTP or HTTPS base address as entered, including private hosts, paths and custom ports, with an optional CA bundle. Adding a reachable instance requires no Plane host configuration change. |
| FR-003 | Test connection checks provider version and group or installation access separately. Show status, elapsed time and up to the first 2 KB of each response, with secrets removed. Distinguish access failures, unexpected login pages and unreachable hosts. |
| FR-004 | Give each GHES or GitLab connection its own webhook address and secret. Offer a generated secret during setup, register the hook when permitted and provide manual setup otherwise. Hosted GitHub uses one shared app endpoint and identifies the installation. Encrypt saved keys, tokens and secrets. Every subsequent interface, including diagnostics, must omit their values. |
| FR-005 | Any workspace member can authorize GitHub or GitLab through OAuth under Profile → Connections. The owner manages their connection. Workspace members can list connection metadata. The settings list and repository picker show provider, account or organization, base URL, creator and status. Guests have no Git Sync settings. |
| FR-006 | A project admin can search repositories accessible through any connection in that workspace, link multiple repositories and change or remove links. Each link retains its authorizing connection. One repository may serve several projects. Workspace admins managing links must also belong to the project with the required project authority. |
| FR-007 | Process authenticated repository activity for every applicable link. Resolve case-insensitive project identifier and sequence pairs across the receiving workspace, including projects without a direct link. Unlinking stops new effects for the unlinked project while preserving history. |
| FR-008 | Recognize references in branch names, PR titles and descriptions, and commit messages. Anyone permitted to view the item, including a restricted guest, can see linked branches, PR title, author, state and CI status, and the newest 20 referenced commits. Each entry links to its provider. Enforce the item's access rules on every read. |
| FR-009 | Project admins may map branch creation, PR opening, ready for review, merge and closure without merge independently to any state belonging to their project. New links inherit workspace defaults. Apply the referenced item's project mapping and never move an item from Completed to a non-Completed state. |
| FR-010 | Recognize close/closes/closed, fix/fixes/fixed and resolve/resolves/resolved followed by an identifier, case-insensitively. In a PR title or description apply the item's mapped merge state on merge. In a commit message apply it on push to the default branch. An ordinary push to a feature branch cannot close the item. |
| FR-011 | Attribute each action to the relevant author, pusher or merger. Match a personal connection by provider instance and account ID first, then a workspace member by commit author email for commits/pushes or public provider email for PR events. Use the workspace Git Sync bot for an absent or ambiguous match. Attribution grants no interactive permissions. |
| FR-012 | Create one bot per workspace on its first connection and grant it project admin membership for linked projects. Credit the matched actor or bot consistently in item activity, notifications and cycle analytics. Record Git Sync origin and the triggering PR or commit URL when available. |
| FR-013 | With workspace summary comments enabled (default), create one summary per referenced PR and edit it through the link's connection. Include each item's identifier, title, current state, priority, assignees and Plane link. Refresh on PR title/description edits and referenced item state changes. Workspace admins can disable writes. |
| FR-014 | Item editors can select a linked repository, create a lowercase identifier plus slugified title branch from its default branch, and open a draft PR from the item's branch with the identifier in the title. Both writes use that link's connection. For example, WEB-123 “Fix login redirect” yields web-123-fix-login-redirect. |
| FR-015 | Authenticate GitHub/GHES deliveries by provider signature and GitLab deliveries by connection secret. Reject unknown or unauthenticated senders with unauthorized status and no effects. Acknowledge a verified, retained delivery within one second. Deduplicate by provider delivery ID in its originating context. Replay must recover pending effects without repeating completed ones. |
| FR-016 | A workspace admin can inspect and replay deliveries. Project admins see log entries for their project's links. Retain 30 days of inbound event type, delivery ID, repository, result, error and payload, and outbound method, URL, request/response headers, status, duration and up to 2 KB of response body. Remove credential values throughout. Operational errors identify the connection and error-reporting breadcrumbs omit payloads. |
| FR-017 | Support repository browsing across provider pages up to 5,000 results, provider redirects, a 15-second connection timeout and 30-second read timeout. Respect provider retry delays on rate limits and retry temporary server errors. Limit calls to 50 per second per connection and batch summary writes for the same PR within five seconds. Credentials remain scoped to their intended provider. |
| FR-018 | Support programmatic read-only access to item development data and listing and creation of project repository links for infrastructure-as-code users, subject to the same item and project permissions as the interactive flows. |
| FR-019 | On first visit to Git Sync settings, migrate the legacy workspace integration credentials, repository records, project links and historical issue associations without data loss. Preserve a read-only old page with a migration banner until 1.17. Retire legacy tables in 1.17 after verifying the migration. |
| FR-020 | Gate Cloud beta per workspace from 2027-03-15, target GA on 2027-05-03 and enable by default in self-managed 1.16. Instance admins configure hosted GitHub App and personal OAuth applications. Workspace admins control summary comments and state defaults. |
| FR-021 | Measure connections per workspace, linked repository counts, share of PRs with a reference, weekly automated transitions, event-to-panel latency at median and 95th percentile, and summary edits per PR. |

### Key Entities

- **Connection** — a workspace-scoped provider account or installation, its owner or creator, credentials, trust settings, status and last synchronization.
- **Repository and project link** — a repository is identified once per host and external ID, with path, visibility, web address and default branch. Each project link records its workspace, connection, creator and automation settings. Shared repository identity does not share workspace permissions.
- **Branch, pull request and commit** — provider activity belonging to a repository, with identifiers, authors, links and applicable lifecycle and CI status.
- **Work-item reference** — associates one item and one piece of development activity, including where the identifier appeared and whether it carries closing intent.
- **Summary comment** — the provider comment identity, writing connection and last published content identity for a PR.
- **Delivery and sync log** — the authenticated event, owning connection or hosted installation, provider delivery identity, processing result and diagnostic history.
- **Workspace bot** — the fallback identity for authorized automation when no unique member matches.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — An admin with valid credentials and a reachable host can complete setup and verify a connection in under 10 minutes for each supported deployment, without a Plane host configuration change.
- **SC-002** — Median time from provider event to visible panel entry is under five seconds and the 95th percentile is under 30 seconds.
- **SC-003** — In the Brightloom monorepo scenario, every referenced item in the receiving workspace shows the PR once. Replaying the same merge yields zero additional transitions, notifications or comments.
- **SC-004** — In the Fernhill scenario, a reviewer can identify every referenced item's title, state, priority and owners in one current PR comment. A maintainer's merge completes the mapped item with the expected actor.
- **SC-005** — With a repository selected, an authorized editor completes each supported code-host action with one invocation from the item and zero personal setup steps.
- **SC-006** — For all 214 legacy workspaces, reconciliation accounts for every original repository, project link and historical issue association before retirement. Reopening settings produces zero duplicate links.
- **SC-007** — In role-based acceptance checks, guests see development data only on permitted items, project admins see only their links' log entries, and saved provider credentials appear zero times in responses, comments or diagnostics.

## Assumptions

- Closure without merge leaves the item unchanged by default. An explicit mapping can move it subject to the Completed-state rule.
- Draft PRs are linked immediately and hidden by default in the panel. A viewer can include drafts.
- The branch naming format is fixed in v1. Custom templates are deferred.
- Preserve commits referenced by historical panel entries indefinitely, subject to normal item or workspace deletion. Unreferenced commits may expire 90 days after the repository loses its last link.
- Collapse the item list when a summary exceeds ten items. All entries remain available by expanding it.
- Generated webhook secrets are visible once during setup before saving. For GHES, the admin can supply the secret already registered on the customer app. Saved secrets can be replaced without being revealed.
- Use owner-only edits, tests and removal for personal connections, resolving the difference between the PRD's endpoint table and permissions section. Personal authorization makes repository access available to project leads in the chosen workspace.
- Cross-project discovery applies to a never-linked project. Explicit unlinking suppresses new effects there until relinked. For a referenced project without a repository-specific mapping, use its project mapping if configured, otherwise leave its state unchanged.
- A workspace enabling comments authorizes publication of the specified fields to the repository's review audience, including public contributors. If independent workspaces share a repository, keep their reference sets and comments separate, with one comment per participating workspace per PR.
- Cloud must be able to reach a self-managed provider from its published egress addresses. Self-managed Plane needs network reachability to the chosen host. Repository writes require the relevant provider grants.
- Bitbucket, Azure DevOps, Gitea, two-way issue sync, in-Plane code browsing or review, and deployment tracking are outside v1. Existing issue import remains separate.
