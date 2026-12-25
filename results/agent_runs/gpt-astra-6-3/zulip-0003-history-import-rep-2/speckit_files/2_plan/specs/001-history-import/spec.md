# Feature Specification: History Import

**Feature Branch**: Detached checkout, feature identifier `001-history-import`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved History Import PRD dated 2026-12-04

Organizations that piloted Zulip alongside Slack, Mattermost or Microsoft Teams can bring their earlier conversations into their current organization without downtime, deletion or a support request.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Review a migration before making changes (Priority: P1)

A migration lead wants to see which conversations and people will join the pilot and exclude channels that should stay behind.

**Why this priority**: Owners need to understand the scope before anyone changes the organization.

**Independent Test**: Preview each supported source against a pilot with matching and unmatched people and channels. Compare the preview with the export and verify that conversations and accounts remain unchanged.

**Acceptance Scenarios**:

1. **Given** 60 Mattermost channels with 41 name matches, **when** preview finishes, **then** the lead sees 19 creations and 41 named destinations alongside people, dates and volume.
2. **Given** a Slack archive larger than the upload limit, **when** the lead supplies a supported direct link and bot token, **then** preview succeeds without transferring the whole archive.
3. **Given** an excluded channel, **when** the lead submits, **then** the reviewed totals omit that channel and its content, and the run creates no subscriptions or files solely from it.

### User Story 2 - Authorize a scheduled cutover (Priority: P1)

An owner wants to delegate preparation while retaining the decision to proceed.

**Why this priority**: A migration can change roles and access to private conversations.

**Independent Test**: Use a prepared preview, two owners, two managers and an ordinary member to exercise each decision before and after the scheduled time.

**Acceptance Scenarios**:

1. **Given** a manager submission, **when** one owner approves from a mobile browser via Notification Bot, **then** both owners can see the decision and one run starts when due without anyone signed in.
2. **Given** an approved weekend run, **when** its creator renews the same archive link, **then** the preview, decision and time remain intact. **When** an owner cancels before start, **then** no run starts.
3. **Given** an owner-created import, **when** that owner submits for immediate start, **then** no second decision is required.
4. **Given** another manager's import, **when** a non-owner manager attempts to submit or change it, **then** the action is denied. Ordinary members cannot view it.

### User Story 3 - Find old conversations alongside new ones (Priority: P1)

Members want to search across the transition and continue conversations with the same people.

**Why this priority**: Keeping both histories usable is the reason to migrate.

**Independent Test**: Import a known set of interleaved messages, a thread, a group DM and a private channel into an active pilot. Compare results as participants and outsiders.

**Acceptance Scenarios**:

1. **Given** an existing private channel with a case-only name difference, **when** merged, **then** its settings survive, current source members gain subscriptions and former members gain none.
2. **Given** an active source administrator matching a deactivated Zulip member, **when** imported, **then** historical authorship resolves to that account and sign-in remains disabled.
3. **Given** an existing group DM, **when** the same participants appear in a different order, **then** one conversation shows both histories in sent-time order, with no new unread counts or access for outsiders.
4. **Given** a message sent in Zulip during import, **when** the run finishes, **then** it remains searchable alongside the imported thread with its original author and time.

### User Story 4 - Verify files and reconcile results (Priority: P2)

The migration lead needs to know what survived before retiring the old service.

**Why this priority**: Missing files need follow-up even when conversations transferred successfully.

**Independent Test**: Run an approved import with one accessible customer-hosted attachment and one unavailable attachment, then disconnect the source.

**Acceptance Scenarios**:

1. **Given** a successful download, **when** the source closes, **then** authorized readers can open the sender-owned Zulip copy.
2. **Given** a failed download after retries, **when** writing finishes, **then** the message retains its original link, the summary identifies the failure and owners and the lead receive matching counts.

### Edge Cases

- An unreadable archive, missing credentials or a link without selective access must produce an actionable setup error. Never silently download a large archive for preview.
- A link that expires before execution must stop the run before changes and identify the need for fresh access. A different or unverifiable archive cannot inherit approval.
- A decline prevents execution. Concurrent decisions accept only the first valid transition. Repeated starts or recovery after interruption must never duplicate committed work.
- Missing or ambiguous real emails must be flagged before submission. Never guess authorship from display names. Block changes that would leave no active owner.
- If a private source would merge into a public destination, explicitly show the audience change before approval. Existing destination visibility applies to imported history.
- Multiple workspaces may enter the same organization in separate runs. Reevaluate matches against the current organization for each preview.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and setup

- **FR-001**: Offer History Import on Cloud and self-hosted servers. Enable selected Cloud partners on 2027-02-01 and default Cloud access on 2027-03-16. Server 13.0 requires operator opt-in until 13.1. When disabled, prevent new submissions and starts.
- **FR-002**: Only owners may change **Organization settings → Organization permissions → Who can import history** from Administrators to any group. Owners always have access. Apply the same organization boundaries and permissions to every access method.
- **FR-003**: Only owners and current import managers may list and inspect their organization's imports under **Organization settings → Import history**. Follow the Export organization table layout with status, initiator, approver, scheduled time and **Start import**. Show preview, decision and completion banners.
- **FR-004**: Accept Slack with a bot token, Mattermost bulk exports without credentials or Microsoft Teams with Microsoft Graph credentials. Require exactly one archive, either an upload within the server's web import limit or an HTTPS direct-download link without that size cap.
- **FR-005**: For links, read only the contents listing and necessary metadata during setup. Do not retain an archive copy while waiting. Read the full archive from the current link at run time. Support signed storage links and direct downloads from customer file services.
- **FR-006**: Build the preview in the background and notify the creator when ready. Show new channel count, each source-to-existing channel pair, matched and new people counts, estimated message count based on daily file sizes where available, file count and date range. Use Slack's workspace user list for Slack identities.
- **FR-007**: Owners and the creating manager may exclude individual source channels only before submission. Refresh affected totals and omit excluded channels, messages, memberships and associated content entirely. Still map all exported people and independent DMs.

#### Decisions and timing

- **FR-008**: Owners may manage any import. Other managers may submit, edit or cancel only their own, and cancel only before approval. Require a ready preview. For a non-owner creator, send every owner a Notification Bot DM with the summary and an **Approve / Decline** link opening the preview and decision buttons in desktop or mobile browsers. Only an owner can decide. Owner-initiated submissions are automatically approved.
- **FR-009**: Allow immediate start upon approval or a scheduled instant with visible time zone. Start automatically once both approval and time requirements are met and capacity is available. Until start, allow rescheduling and **Update link** for the same archive without losing review or approval. Only owners can cancel after approval and before start.
- **FR-010**: Distinguish setup, previewing, awaiting approval, approved, running, completed, failed, cancelled and declined. Show a ready preview within setup. Reject invalid transitions and prevent cancelled or declined imports from running.

#### People and access

- **FR-011**: Match every exported person within the destination organization by case-insensitive real email. Preserve matched names, avatars, time zones and preferences. For new accounts use source full or display name, avatar and time zone where available.
- **FR-012**: Create accounts without passwords or invitation emails. Active users may use existing organization sign-in methods, including single sign-on or password recovery where enabled. Deactivate deleted or inactive source users and never reactivate a deactivated Zulip account.
- **FR-013**: Assign new users the mapped role below. Matched users retain the higher of their existing and mapped roles, ranked from top to bottom. Show proposed promotions and deactivations for review before submission.

| Zulip role | Slack | Mattermost | Teams |
|---|---|---|---|
| Organization owner | Primary Owner, Workspace Owner, Grid Org Owner | — | — |
| Administrator | Workspace Admin, Grid Org Admin | system_admin | Owner |
| Moderator | — | team_admin | — |
| Member | Member | system_user | Member |
| Guest | Single-channel or multi-channel guest | system_guest | Guest |

#### Conversations and files

- **FR-014**: Match included channels by case-insensitive name. Preserve existing privacy, history visibility, permissions, folder and description. Create other channels with source name, description and privacy. Subscribe current source members, retaining existing Zulip subscriptions even for former source members.
- **FR-015**: Convert Slack threads and Mattermost reply chains using established import topic rules. Place unthreaded messages in `imported from <source>` using the source name. Preserve supported Teams thread grouping.
- **FR-016**: Combine one-to-one and group direct messages by exact mapped participant set. Only participants may read the conversation. Give import operators no additional DM access.
- **FR-017**: Preserve mapped sender and original sent time. Interleave history chronologically in channels, topics and DMs. Apply ordinary access rules in search and recent conversations. Display messages without import labels, email, push alerts, unread badges, Mentions entries or edit-history entries.
- **FR-018**: Preserve supported reactions, used custom emoji, pins and stars. Keep existing Zulip emoji on name collisions. Leave unrelated settings, groups, integrations and conversations intact.
- **FR-019**: During execution copy referenced attachments from source and customer-managed domains, including authorized private stores, into sender-owned Zulip uploads. Replace attachment links with the copies and preserve conversation access restrictions. Use Slack bot authorization for private Slack files and Graph authorization for protected Teams files only at authorized destinations.
- **FR-020**: Allow 120 seconds per file attempt and three retries with increasing delays. On exhaustion retain the original link, list the failure and continue. Support eight simultaneous file transfers per run and at most two running imports per server.

#### Operations and communication

- **FR-021**: Show counts for archive download, conversion, file download and writing. Keep the organization usable throughout. Resume interrupted writing from the last completed batch of 5,000 messages without duplicate records. Report failures and partial progress.
- **FR-022**: On completion send the creator and every owner a Notification Bot DM reporting created and merged channels, created and matched accounts, imported messages and files, and an itemized list of failed files. Allow the manager to send a separate “Welcome to your history” announcement.
- **FR-023**: Audit creation, submission, approval, decline, start, completion, failure and cancellation with import identity, time, actor or automatic action and available counts. Record phase durations, conversion warnings and failed file locations and response status when available. Report weekly starts and completions, durations, message totals and failure reasons.
- **FR-024**: Protect stored credentials with encryption, remove them on terminal outcomes and omit secrets, signed link parameters and message content from diagnostics and summaries. Restrict archive and file retrieval to permitted destinations, including after redirects.
- **FR-025**: Publish **Import history into an existing organization** and link it from the Slack, Mattermost, Microsoft Teams and Rocket.Chat import guides. Replace deletion guidance for supported sources and clearly distinguish Rocket.Chat's new-organization support.

### Key Entities *(include if feature involves data)*

- **History import** connects one destination organization, creator, source, archive, temporary credentials, exclusions, preview, decision, schedule, progress and dated outcome.
- **Preview and decision** capture the reviewed scope, projected matches and access changes, deciding owner and decision time.
- **Person and channel mappings** relate source identities and memberships to new or existing accounts and channels within one organization.
- **Conversation history** consists of ordinary messages, topics, participant sets, reactions and sender-owned attachments.
- **Completion summary** reconciles actual counts and outstanding file failures for one run.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days of launch, deflect at least 70% of requests for help importing into existing organizations relative to the H1 2026 ticket rate normalized to 60 days.
- **SC-002**: Median elapsed time from actual start to completion for one million messages is under four hours, excluding scheduled and approval waits.
- **SC-003**: At least 20 distinct Cloud organizations complete an import in the first 30 days after general availability.
- **SC-004**: Fewer than 5% of approved runs that start end in failure.
- **SC-005**: Median preview time is under two minutes for representative supported exports. Demonstrate linked imports at 64 GB and 118 GB, including a 3.1 million message, 410,000 file workspace.
- **SC-006**: In acceptance trials for all three sources, participants can find and continue a known historical conversation without assistance. Every sampled message has the expected author, time and audience, with zero reactivated accounts or historical alerts.

## Assumptions

- Offboarding takes precedence over source activity. Either system's inactive status prevents sign-in. Ambiguous identities and loss of the last active owner require correction before proceeding.
- The stricter pre-submission exclusion rule governs. One current owner decision suffices. Late approval releases an overdue run immediately subject to capacity. Material changes to reviewed identities, privileges or audiences require a fresh preview and decision.
- Link providers must support selective reads and reliable confirmation of archive identity. Unverifiable replacements require a new submission. Private stores depend on operator-authorized connectivity. Customer-hosted files do not automatically inherit source credentials.
- Existing source import capabilities determine available metadata, threaded Teams behavior and optional message state. Repeated independent exports may overlap. Automatic deduplication across separate runs is outside this release.
- Preview is the only preflight review. Full conversion dry runs, completed-run rollback, continuous sync, Rocket.Chat merges, Slack apps, workflows, Huddles recordings and Mattermost plugin data are excluded. Existing new-organization imports and ordinary moderation tools remain unchanged.
- Existing emoji win naming conflicts. Organization-wide announcements are opt-in. The ticket-rate comparison assumes comparable migration demand. Median preview time interprets “usually under two minutes.”
