# Feature Specification: History Import into an existing Zulip organization

**Feature Branch**: Detached checkout, feature directory `001-history-import`  
**Created**: 2026-12-24  
**Status**: Draft based on approved product requirements  
**Input**: History Import PRD dated 2026-12-04. Teams that ran Zulip alongside Slack, Mattermost or Microsoft Teams need both histories in the organization they already use.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Review a migration before committing (Priority: P1)

As a migration lead, I want to see where conversations will go and exclude channels while my colleagues continue using Zulip.

**Why this priority**: A mistaken merge can change access and cannot be undone as a unit.

**Independent Test**: Prepare a pilot with 41 matching channels and a 60-channel Mattermost export. Review the preview without submitting.

**Acceptance Scenarios**:

1. **Given** a manager in the designated group, **When** they link the export, **Then** they receive a preview with 19 new channels, 41 named matches, people counts, dates and volume estimates, with no changes to pilot conversations or accounts.
2. **Given** that preview, **When** they exclude one matching and one new channel, **Then** the proposed totals become 40 merges and 18 creations and neither excluded channel contributes content or subscriptions.
3. **Given** an ordinary member outside the group, **When** they follow a shared import link, **Then** they cannot see the preview or perform any import action.

### User Story 2 - Authorize a weekend migration (Priority: P1)

As an owner, I want to review the exact work delegated to IT and decide whether it may proceed.

**Why this priority**: Delegating preparation must preserve owner control over access and account changes.

**Independent Test**: Submit a scheduled Slack import as a manager and open the owner's notification on a phone.

**Acceptance Scenarios**:

1. **Given** a submitted request, **When** one owner approves in a mobile browser, **Then** the decision is visible to all owners and the run waits until the selected time.
2. **Given** an approved request, **When** the creator refreshes an expiring link to the same archive, **Then** the preview, approval and schedule survive and the run starts unattended.
3. **Given** a pending or approved request, **When** an owner declines the pending request or cancels the approved one, **Then** no scheduled work changes the organization.
4. **Given** an owner preparing their own import, **When** they submit for immediate start, **Then** it becomes eligible without a second decision.

### User Story 3 - Find both histories together (Priority: P1)

As a member, I want to search for a decision, read the surrounding discussion and open its files after the old service closes.

**Why this priority**: Retaining context and authorship is the purpose of the migration.

**Independent Test**: Import overlapping conversations from each supported source into separate populated pilots, then disconnect the sources.

**Acceptance Scenarios**:

1. **Given** an existing topic and messages dated before and between its posts, **When** a member searches and opens the topic, **Then** both histories appear in sent-time order with correct authors, ordinary presentation and no new alerts.
2. **Given** an existing Teams group chat with the same mapped participants as a Zulip conversation, **When** imported, **Then** participants see one conversation and can open copied attachments while outsiders cannot.
3. **Given** a deactivated Zulip account matching an active source administrator, **When** the import finishes, **Then** past messages identify that account and it remains unable to sign in.
4. **Given** a current and a former source channel member, **When** a same-name channel merges, **Then** only the current member gains a subscription and existing Zulip settings and subscriptions remain intact.

### User Story 4 - Account for the results (Priority: P2)

As a manager, I want to track progress and know which files still need attention before retiring the source.

**Why this priority**: A complete accounting helps teams decide when to shut down the old service.

**Independent Test**: Run an approved export containing one available file and one permanently unavailable file.

**Acceptance Scenarios**:

1. **Given** a running import, **When** the manager returns to settings, **Then** the current phase and counts are visible.
2. **Given** exhausted retries, **When** the run completes, **Then** the manager and owners receive totals and the failed file reference, its message retains the original link and the other file opens in Zulip.

### Edge Cases

- A malformed archive, invalid credentials or a link lacking partial reads must produce an actionable setup error without starting a merge or silently downloading the whole linked archive.
- If a link expires before execution, allow renewal until start. If inaccessible at start, report failure before writing. A different archive requires fresh review and authorization.
- If approval arrives after the scheduled time, start at the next available opportunity. Concurrent decisions must produce one recorded outcome and at most one run.
- If a new match, changed privacy setting or role change materially alters the reviewed impact before start, require renewed review. Flag private-to-public merges explicitly.
- Missing or ambiguous email matches must be resolved in the source before submission. Never guess identity from display names. Block changes that would leave no active owner.
- After interruption, report partial progress and resume from confirmed work without duplicating messages, accounts, files or subscriptions. Preserve live messages posted during the run.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and setup

- **FR-001** Support one-time imports into the selected existing organization on Cloud and self-hosted Zulip without deletion, downtime or support intervention. Preserve unrelated history, groups, integrations, emoji and configuration. Allow successive workspace imports.
- **FR-002** Owners always have access. Only owners may set **Who can import history** under Organization permissions to any group, initially Administrators. Enforce current organization and permissions for every action across the web app and programmatic access.
- **FR-003** Owners and authorized managers can list and inspect past and current imports under **Organization settings → Import history**. Follow Export organization's table layout with status, creator, approver, scheduled time and **Start import**. Show setup, previewing, ready for submission, awaiting approval, approved, running, completed, failed, cancelled and declined distinctly.
- **FR-004** Accept Slack exports with a Slack bot token, Mattermost bulk exports without credentials and Microsoft Teams exports with Microsoft Graph credentials. Use the authorized Slack workspace directory for people. Require exactly one upload or HTTPS direct-download link.
- **FR-005** Accept uploads through the server's configured web import limit inclusive. Allow larger linked archives, including signed storage and direct file-sharing links. Read only the contents listing and necessary metadata remotely during preview, retain no setup copy and stream the linked archive anew at execution.
- **FR-006** Prepare previews in the background and notify the creator when ready. Show new channel count, each source-to-existing channel match, matched and new account counts, estimated message volume based on daily file sizes where available, file count and date range. Identify proposed role increases, deactivations and changes in access for owner review.
- **FR-007** Owners may manage any request and other managers may modify or submit only their own. Before submission allow individual channel exclusions, refresh affected totals and omit excluded channels, their memberships, messages and associated files entirely. Keep independent direct messages and workspace people in scope.

#### Decisions and timing

- **FR-008** On non-owner submission send every owner a Notification Bot direct message with the reviewed summary and an **Approve / Decline** link. Show the summary and both actions in desktop and mobile browsers. Only a current owner may decide. Record who decided and when. Owner-originated submissions by that owner count as approved.
- **FR-009** Offer earliest start after approval or a specified date and time with visible time zone. Start automatically once approved and due, subject to available capacity. Allow rescheduling and same-archive link renewal until start, preserving all unaffected choices and approval. Verify the archive still corresponds to the reviewed content before applying changes.
- **FR-010** Allow owners to cancel until execution begins and non-owner creators only before approval. Freeze exclusions at submission and all edits at start. Declined and cancelled requests cannot run.

#### People and access

- **FR-011** Match every exported person within the destination by real email ignoring case. Preserve matched names, avatars, time zones and preferences. Use source names, avatars and time zones for new accounts where supplied.
- **FR-012** Create passwordless accounts without invitations. Active users can use existing organization sign-in methods, including single sign-on or password reset where available. Deleted or inactive source users become deactivated. Never reactivate a deactivated Zulip account.
- **FR-013** Apply the following role mapping to new and matched accounts. Retain the higher of current and mapped roles for matches, using the table from highest to lowest. Deactivation overrides sign-in rights regardless of role.

| Zulip role | Slack | Mattermost | Teams |
| --- | --- | --- | --- |
| Organization owner | Primary Owner, Workspace Owner, Grid Org Owner | — | — |
| Administrator | Workspace Admin, Grid Org Admin | system_admin | Owner |
| Moderator | — | team_admin | — |
| Member | Member | system_user | Member |
| Guest | Single-channel or multi-channel guest | system_guest | Guest |

- **FR-014** Match included channels by case-insensitive name. Preserve existing privacy, history visibility, permissions, folder and description. Create unmatched channels with source name, description and privacy. Subscribe current source members, grant no subscription based solely on former membership and retain existing subscriptions.
- **FR-015** Apply destination channel visibility rules to merged history. Show owners which new subscribers can see existing private history and which source conversations will reach a wider audience before they authorize the merge.

#### Conversations and files

- **FR-016** Use existing topic rules for Slack threads and Mattermost reply chains. Place unthreaded channel messages in `imported from <source>` using the source name. Preserve supported Teams conversation grouping.
- **FR-017** Combine one-to-one and group direct messages by exact mapped participant set, reusing existing conversations. Restrict direct messages and their files to authorized participants.
- **FR-018** Preserve mapped sender and original sent time. Interleave history chronologically in channels, topics and direct conversations. Search and recent conversations must reflect original dates. Display ordinary messages without import labels, edit entries, mention listings, unread badges, email, push or other message alerts.
- **FR-019** Preserve supported reactions, custom emoji used in messages, pins and stars. Existing Zulip emoji win name conflicts.
- **FR-020** During execution copy referenced attachments to Zulip under the mapped sender's ownership and link messages to those copies. Support provider and customer domains, including authorized private Mattermost and SharePoint stores. Use Slack bot authorization for Slack private files and Graph authorization for applicable Teams resources. Keep credentials confined to their intended services, including across redirects.
- **FR-021** Allow 120 seconds per file attempt and three retries with increasing delays. On exhaustion preserve the original link, list the failure and continue. Support eight simultaneous file transfers per import and at most two running imports per server. Queue excess work.

#### Operations and release

- **FR-022** Show counts for archive download, conversion, file download and writing. Distinguish failures requiring intervention from completed runs with missing files. Support interruption recovery as described under Edge Cases.
- **FR-023** Show preview, decision and completion banners. On completion send the creator and every owner a Notification Bot direct message with channels created and merged, accounts created and matched, messages and files imported and individual failed files. Offer the manager an optional “Welcome to your history” announcement.
- **FR-024** Audit creation, submission, approval, decline, start, completion, failure and cancellation with import identifier, time, responsible actor where applicable and available counts. Record phase durations, conversion warnings and failed file locations and response statuses where available. Report weekly starts and completions, durations, message volumes and failure reasons.
- **FR-025** Protect stored credentials with encryption, remove them when the request ends and omit secrets and signed access parameters from reports and logs. Limit private network access to destinations authorized by the server operator.
- **FR-026** Support organization-specific Cloud pilots from 2027-02-01 and default Cloud availability from 2027-03-16. Provide server opt-in for 13.0, disabled by default until 13.1. When disabled, prevent setup and execution.
- **FR-027** Publish **Import history into an existing organization** and link it from all four source import articles, replacing deletion advice where present. Clearly distinguish Rocket.Chat's new-organization-only support. Keep existing new-organization import flows unchanged.

### Key Entities *(include if feature involves data)*

- **Import request** — one organization's source, creator, archive reference, temporary credentials, exclusions, schedule, status, decision history and outcome.
- **Preview** — the proposed mappings, access changes, estimates and scope attached to a request for review.
- **Person and channel matches** — relationships between source identities or channels and destination accounts or channels, determining authorship, roles and subscriptions.
- **Conversation history** — ordinary messages, topics, direct conversation participants, reactions and sender-owned files.
- **Run summary** — actual counts, timing, failures and outstanding file references for reconciliation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 60 days of launch, reduce existing-organization import support tickets by at least 70% against the equivalent pre-launch period.
- **SC-002** Median elapsed time from starting an import to completion is under four hours for one million messages. Report deliberate scheduling and approval waits separately.
- **SC-003** At least 20 distinct Cloud organizations complete an import in the first 30 days of general availability.
- **SC-004** Fewer than 5% of approved runs that start end in failure. Count completed runs with missing files separately as completions.
- **SC-005** Median preview time is under two minutes for representative supported exports. Demonstrate a linked 118 GB workspace with 3.1 million messages and 410,000 files while members continue sending and reading messages.
- **SC-006** In acceptance trials for all three sources, members can find a known decision across both histories and open a copied file after source shutdown without assistance. Verify zero reactivated accounts, unauthorized direct-message readers or historical message alerts.

## Assumptions

- Existing Zulip offboarding takes precedence over active source status. An inactive source also deactivates an active match under the PRD's person mapping. The last active owner safeguard blocks submission until corrected.
- One owner decision suffices. A ready preview is part of setup. A changed archive or materially different access impact requires new consent. Access disclosures, ambiguous identity handling and authorized private destinations are safeguards assumed for delegated imports.
- The source must provide a supported export, usable identity data, required service access and reachable file stores. Linked storage must support partial reads and remain available through execution. Estimates can differ from final counts.
- Use equal 60-day ticket windows as the proxy for deflection. Measure the four-hour target from **Start import** through completion for immediate-start migrations, including setup and approval. Track scheduled migrations separately.
- Defer full conversion dry runs and Rocket.Chat merges. Keep existing emoji on collisions and leave organization-wide announcements optional. Exclude ongoing sync, Slack apps, workflows, Huddles recordings, Mattermost plugin data and completed-import rollback. Existing moderation tools remain available.
