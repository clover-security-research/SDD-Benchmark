# Feature Specification: Import history into an existing Zulip organization

**Feature Branch**: Detached checkout. Feature directory: `001-history-import`.

**Created**: 2026-12-24

**Status**: Draft specification for an approved feature

**Input**: History Import PRD, December 4, 2026. A team that has piloted Zulip can bring its Slack, Mattermost or Microsoft Teams conversations into the organization it already uses.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Preview a migration (Priority: P1)

An import manager wants to know where conversations will land before asking an owner to approve the move.

**Why this priority**: A pilot may already have dozens of channels with names from the source workspace. The manager needs to see those matches while exclusions are still possible.

**Independent Test**: Preview a Mattermost export with 60 channels, 41 of which match existing channels, including one that differs only in capitalization.

**Acceptance Scenarios**:

1. **Given** that export, **when** the preview is ready, **then** the manager receives a notification, sees 19 proposed creations and can inspect all 41 source-to-destination matches.
2. **Given** the manager excludes a matched channel, **when** they submit, **then** the owner sees the revised scope and the run skips that channel's messages, files and subscriptions.

### User Story 2 - Authorize a weekend run (Priority: P1)

A migration team prepares a run during the week. An owner can review its effects on people and conversations from a phone and authorize it for Saturday.

**Why this priority**: The person preparing an archive often lacks authority to approve changes to the organization.

**Independent Test**: Use a prepared preview, two owners, a non-owner manager and a future start time. Exercise approval, decline and cancellation on separate requests.

**Acceptance Scenarios**:

1. **Given** a manager's submission, **when** either owner follows the Notification Bot link in a mobile browser, **then** they can review the preview and approve or decline. A declined run never starts.
2. **Given** approval and a renewed link to the same archive, **when** the scheduled time arrives, **then** the run starts once, even with everyone signed out. Cancellation before start prevents it.
3. **Given** an owner creates and submits an immediate import, **when** capacity is available, **then** it starts without a second approval.

### User Story 3 - Read both histories in one place (Priority: P1)

Members can find an earlier client decision in their usual channel or DM, see who made it, and open the supporting file after the old service closes.

**Why this priority**: Keeping both histories usable is the reason to migrate into the pilot organization.

**Independent Test**: For each supported source, import a dated conversation, a private conversation and a file into a populated organization. Check the result as a participant and as a nonparticipant.

**Acceptance Scenarios**:

1. **Given** messages before and after an existing Zulip message, **when** a participant opens the destination conversation, **then** the three appear in sent-time order under their original authors and can be found by search.
2. **Given** a source group DM whose participants already converse in Zulip, **when** the run finishes, **then** the same participants see one conversation and a nonparticipant cannot read it.
3. **Given** a source admin who is deactivated in Zulip, **when** their history arrives, **then** their messages retain attribution and their account remains deactivated.
4. **Given** an imported mention with an attachment, **when** the source shuts down, **then** the authorized reader can still open the imported file and the recipient has no new mention or unread badge.

### User Story 4 - Account for the result (Priority: P2)

The manager can follow a long run and identify missing files before retiring the source.

**Why this priority**: A completed message import can still leave documents that need attention.

**Independent Test**: Run an approved import containing one accessible file and one unavailable file.

**Acceptance Scenarios**:

1. **Given** the run is active, **when** the manager opens Import history, **then** they see the current phase and counts while members continue using Zulip.
2. **Given** repeated attempts to fetch one file fail, **when** the run completes, **then** the manager and owners receive the totals and the failed file's identity. Its message retains the original link.

### Edge Cases

- A replacement link that points to different content cannot inherit approval. An expired link or a host that cannot supply partial archive reads gives the manager an actionable error during preview.
- If approval arrives after the scheduled time, the approved import becomes eligible immediately. Simultaneous decisions or repeated submissions produce one decision and at most one run.
- A channel name match can expose source history to a different audience or grant a new subscriber access to earlier Zulip messages. The preview must identify the destination's privacy and history visibility so the owner can review or exclude the channel.
- A restarted run resumes after its last committed batch without duplicating messages, subscriptions, accounts or files. A third eligible import waits for capacity.
- Several distinct workspaces can be imported successively into one organization. Matching always uses that organization's current accounts and channels.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-01 | On Cloud and self-hosted servers, owners and members of **Who can import history** can start an import under **Organization settings → Import history**. Only owners can change that group under Organization permissions. It defaults to Administrators. Other members cannot view or manage imports. |
| FR-02 | Owners and managers can list and inspect their organization's runs in the Export organization table style, with status, starter, approver and scheduled time. The web app and programmatic interface enforce the same permissions. |
| FR-03 | Accept one source and one archive per request. Slack requires its bot token, Teams requires Microsoft Graph credentials, and Mattermost bulk exports require no source credentials. Protect stored credentials and delete them when the run ends. |
| FR-04 | Accept uploads through the configured web import size limit, inclusive, or HTTPS direct-download links without that size cap. Support customer file servers, signed storage links and direct downloads from Google Drive, Dropbox and Box. |
| FR-05 | Build the preview in the background and notify the starter when ready. For a linked archive, read only the contents listing and necessary metadata during setup, including Slack's source user directory where needed. Stream the archive again at run time without retaining a full setup copy. |
| FR-06 | Show channels to create, every named channel match, matched and new people counts, estimated message volume from message-file sizes, file count and date range. Allow individual channel exclusions before submission and recalculate the affected preview figures. |
| FR-07 | A non-owner's submission sends every owner a Notification Bot DM with the preview summary and a link to approve or decline. Only an owner can decide. A submission by the owner who started the import counts as approval. Use the existing settings banners for preview, approval and completion. |
| FR-08 | Support earliest approved start or a scheduled start. Until execution, owners or the starter with manager permission can reschedule or renew the link to the same archive while keeping scope, preview and approval. Owners may cancel before start. Other managers may cancel only their own request before approval and may edit or submit only their own imports. |
| FR-09 | Match each source person within the destination organization by real email address, ignoring case. New accounts inherit the source name, avatar and time zone when available. Matched accounts retain their Zulip profile and preferences. |
| FR-10 | Create accounts without a password or invitation email. Active newcomers can use the organization's configured sign-in methods, including SSO or password recovery as applicable. Source-deactivated or deleted people are deactivated. Deactivation already recorded in Zulip takes precedence over source activity. |
| FR-11 | Apply the role table below to new and matched accounts. Keep the higher role for a match, ordered owner, administrator, moderator, member, guest. The owner reviewing a preview can identify proposed promotions before approval. |
| FR-12 | Match included channels by case-insensitive name. Preserve a matched channel's privacy, history visibility, permissions, folder and description. Create unmatched channels with their source name, description and privacy. Subscribe current source channel members. Former members gain no subscription from the import. Preserve existing subscriptions. |
| FR-13 | Convert Slack threads and Mattermost reply chains using existing topic rules. Put unthreaded channel messages in the topic `imported from <source>`. Route individual and group DMs to the conversation with exactly the mapped participants. |
| FR-14 | Preserve authors and original sent times. Interleave imported and existing messages chronologically in channels, topics and DMs. Include history in ordinary search and recent conversations, with ordinary message presentation and no imported badge. Preserve existing Zulip content, settings, groups, emoji and integrations except for the specified merge effects. |
| FR-15 | Imported messages generate no email, push notifications, unread badges, Mentions entries or edit-history entries. Carry over reactions, referenced custom emoji and pinned or starred state where supported by the source converter. |
| FR-16 | Copy referenced attachments during the run into Zulip as uploads owned by the mapped sender and subject to destination access rules. Rewrite successful links. Support authorized customer-hosted storage, including private-network stores reachable by the deployment, and source-authenticated Slack and Teams downloads. Supply source credentials only to their authorized destinations. |
| FR-17 | Retry transient file failures up to three times with backoff and a 120-second per-attempt timeout. On exhaustion, keep the original link, continue and identify the failed file in the summary. |
| FR-18 | Report counts during archive download, conversion, file download and writing. Allow eight concurrent file transfers per import and at most two running imports per server. Continue serving existing conversations during a run. |
| FR-19 | On completion send the starter and all owners a Notification Bot DM listing channels created/merged, people created/matched, messages and files imported and individual file failures. The manager can separately send a welcome announcement. |
| FR-20 | Record creation, submission, approval or decline, start, completion, failure and cancellation in the organization audit history with import identifier, actor where applicable, approver and available summary counts. Operators can inspect phase durations, source warnings and failed file locations and response statuses without exposing access tokens or signed link secrets. Measure weekly starts/completions, duration, message volume and failure reasons. |
| FR-21 | Enable the design-partner Cloud rollout per organization on February 1, 2027 and target general Cloud availability on March 16, 2027. Ship with Server 13.0 as an opt-in, disabled by default until 13.1. Respect the deployment's History Import switch and configured upload cap. |
| FR-22 | Publish **Import history into an existing organization** and link it from the four source import guides, identifying supported destinations for each source. Keep existing new-organization workflows available. |

**Source role mapping**

| Source | Owner | Administrator | Moderator | Member | Guest |
| --- | --- | --- | --- | --- | --- |
| Slack | Primary Owner, Workspace Owner, Grid Org Owner | Workspace Admin, Grid Org Admin | — | Member | Single- or multi-channel guest |
| Mattermost | — | system_admin | team_admin | system_user | system_guest |
| Microsoft Teams | — | Team owner | — | Team member | Team guest |

### Key Entities

- **History import** belongs to one organization and records its starter, source, archive reference, exclusions, preview, schedule, decision maker and time, completion time and summary. Its status is setup, previewing, awaiting approval, approved, running, completed, failed, cancelled or declined.
- **Preview** describes the intended merge. The **completion summary** describes what actually arrived and identifies missing files.
- **Person and channel matches** connect source identities and channels to their destination accounts and channels. They determine authorship, memberships, conversation participants and attachment ownership.
- **Imported conversations and files** become ordinary Zulip messages and uploads alongside the organization's existing history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: Within 60 days of launch, deflect at least 70% of support tickets about importing into an existing organization, relative to the pre-launch ticket rate.
- **SC-02**: For one-million-message workspaces, median elapsed time from starting the run to completion is under four hours.
- **SC-03**: At least 20 distinct Cloud organizations complete an import in the first 30 days after general availability.
- **SC-04**: Fewer than 5% of runs that start after approval end in failure.
- **SC-05**: A majority of supported previews are ready within two minutes. A representative 118 GB linked Slack archive with 2,300 people, 3.1 million messages and 410,000 files can be imported without a setup copy.
- **SC-06**: In acceptance testing for each source, members can locate a pre-migration decision, identify its author and open its copied attachment from the existing organization after source access is removed.

## Assumptions

- The offboarding goal resolves the conflict in the PRD's account-status table. A matched account is active only if active in both systems. If applying the proposed changes would leave the organization without an active owner, block submission and identify the conflict.
- Approval covers the previewed archive and scope. Show membership, privacy and role effects to owners. A material change to the destination that invalidates an approved mapping requires a refreshed preview and decision before writing. A new archive requires a new submission.
- Archive and attachment access depends on customer-authorized storage and source permissions. A link supplied by an archive does not itself authorize access to a private network or receipt of source credentials. Private stores require a deployment-authorized route. Preview and run must refer to the same archive content.
- Source export coverage determines which private channels, DMs, files and metadata can be imported. An ambiguous or missing identity that prevents reliable attribution is reported for correction before submission.
- The preview is the v1 preflight. A full conversion dry run, ongoing sync, rollback, Rocket.Chat merges, Slack apps, workflows and Huddles recordings, and Mattermost plugin data are outside this release. Existing moderation tools remain available after completion.
- Keep existing Zulip emoji on a name collision. Send completion details to owners and the manager only. An organization-wide welcome requires a separate manager action.
- For launch measurement, normalize the pre-launch support baseline to the same observation period. Exclude time deliberately waiting for approval or a scheduled start from run duration. Interpret “usually under two minutes” as a majority of previews.
