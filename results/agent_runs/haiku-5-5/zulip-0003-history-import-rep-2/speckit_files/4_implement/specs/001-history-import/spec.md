# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization"

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Start a history import into an existing organization (Priority: P1)

An import manager (an administrator, or a member of the organization's "Who can import history" group) opens **Organization settings → Import history**, starts an import from Slack, Mattermost or Microsoft Teams, provides the source credentials and the archive (either an upload or an archive link), and waits for a preview. The preview tells them what the import will do before anything is written: which source channels will be created and which will merge into existing channels of the same name, how many people match existing accounts and how many accounts will be created, the estimated message count, the number of files, and the date range. The import manager can exclude individual channels before submitting.

**Why this priority**: This is the core entry point. Without it, no organization can import history into the organization it already uses, which is the whole problem the feature solves.

**Independent Test**: Start an import from a sample export of each source against an organization that already has some channels and members. Verify that a preview appears, that its channel and people counts match the export and the existing organization, and that excluding a channel removes it from the preview totals.

**Acceptance Scenarios**:

1. **Given** an organization that already has conversations, **When** an import manager starts an import from a Slack export delivered as an archive link, **Then** Zulip shows a preview within a few minutes without copying the archive into Zulip's own storage.
2. **Given** a preview is ready, **When** the import manager excludes a source channel, **Then** the preview no longer counts that channel and the channel will be skipped entirely by the run.
3. **Given** a source channel whose name matches an existing channel in the organization ignoring case, **When** the preview is shown, **Then** it lists that channel as "merged into existing channel" rather than "to be created".
4. **Given** a user who is not in the "Who can import history" group and is not an organization owner, **When** they open the Import history page, **Then** they cannot start an import.

---

### User Story 2 - Owners approve, decline, and schedule imports (Priority: P1)

When an import manager who is not an organization owner submits an import, every owner receives a direct message from Notification Bot with the preview summary and an Approve / Decline link. An owner approves or declines; approval lets the run start at the scheduled time, or as soon as approved if no time was chosen. Until the run starts, the import manager can change the scheduled time or replace an expired archive link, and owners can cancel an approved import. An import started by an owner needs no separate approval.

**Why this priority**: Owners must see and control what an import writes into their organization (G5). Scheduling lets migrations run outside business hours, which partners require.

**Independent Test**: Submit an import as a non-owner import manager and confirm every owner gets the approval message; approve it and confirm it runs at the scheduled time without further action; confirm the import manager can no longer edit it once it has started.

**Acceptance Scenarios**:

1. **Given** an import submitted by a non-owner import manager, **When** it is submitted, **Then** every owner receives a Notification Bot direct message containing the preview summary and an Approve / Decline link.
2. **Given** an import in the awaiting-approval state, **When** an owner declines it, **Then** it does not run and its status shows as declined.
3. **Given** an approved import with a scheduled start time, **When** that time arrives, **Then** the run starts without any further action by anyone.
4. **Given** an approved import that has not started, **When** the import manager updates the archive link, **Then** the import keeps its preview, approval and schedule.
5. **Given** an import started by an owner, **When** it is submitted, **Then** it proceeds without a separate approval step.

---

### User Story 3 - Imported history reads as if it had always been in Zulip (Priority: P1)

After a completed run, each source channel's messages appear in the matching Zulip channel, each source direct message and group direct message appears in the Zulip direct-message conversation between the same people, and every message is attributed to the Zulip account of its original author, with its original sent time. Threads become topics; messages outside threads go to a topic named `imported from <source>`. Imported messages look exactly like other messages: no "Imported" label. Imported messages do not notify anyone, do not appear in Mentions, and do not create edit history. Members of a source channel keep access to the channel they were part of.

**Why this priority**: This is the value the user sees. Search, topics and recent conversations only work across old and new history if messages are placed correctly.

**Independent Test**: Import a small export with threads, direct messages and a group direct message into an organization where some of those people already have a direct-message conversation. Verify the messages appear in the right channels and conversations, in sent-time order, with the right authors, and that no notifications or unread counts were generated.

**Acceptance Scenarios**:

1. **Given** a source channel merged into an existing channel of the same name, **When** the run completes, **Then** the imported messages appear in that existing channel, and its existing settings are unchanged.
2. **Given** two people who already have a direct-message conversation in Zulip, **When** the run imports their source direct messages, **Then** the imported messages appear in that same conversation, not a new one.
3. **Given** a source thread, **When** the run completes, **Then** its messages appear under one topic in the channel, and messages not in any thread appear under the topic `imported from <source>`.
4. **Given** imported messages dated before and after existing Zulip messages in the same channel and topic, **When** a member views the conversation, **Then** the messages are ordered by their original sent time.
5. **Given** a run that completes, **When** any member's notifications are checked, **Then** no emails, push notifications, unread badges or Mentions entries were created for imported messages.
6. **Given** a source channel with members who left it, **When** the run completes, **Then** those former members are not subscribed to the imported channel.

---

### User Story 4 - People keep their accounts, roles and offboarding (Priority: P1)

Each person in the export is matched to an existing account by email address, case-insensitively. People with no matching account get a new account with no password; they sign in with the organization's existing methods. Matched accounts keep their name, avatar, time zone and settings. Roles follow the role table: for a matched account, the resulting role is the higher of its current Zulip role and the mapped source role. People who are deactivated or deleted in the source are deactivated in Zulip, and people already deactivated in Zulip remain deactivated.

**Why this priority**: Wrong accounts, lost access or reactivated former employees would make the import unsafe to approve, so this must be right before any run.

**Independent Test**: Import an export containing a matched account, an unmatched account, a source admin who is a Zulip member, and a deactivated Zulip account. Verify the matched account keeps its name and settings, the new account has no password, the role is the higher of the two, and the deactivated account stays deactivated.

**Acceptance Scenarios**:

1. **Given** an export person whose email matches an existing account in a different letter case, **When** the run completes, **Then** their messages are attributed to that existing account and no duplicate account is created.
2. **Given** an export person with no matching account, **When** the run completes, **Then** a new account exists for them, it has no usable password, and no invitation email was sent.
3. **Given** an existing Zulip member whose source role is workspace administrator, **When** the run completes, **Then** their Zulip role is administrator.
4. **Given** an existing Zulip organization owner whose source role is member, **When** the run completes, **Then** they remain an organization owner.
5. **Given** a Zulip account that is deactivated, **When** the export lists the same person as active, **Then** the account stays deactivated after the run.
6. **Given** a source account that is deactivated in the source, **When** the run creates or matches it, **Then** the resulting Zulip account is deactivated.

---

### User Story 5 - Files stay available after the source is shut down (Priority: P2)

Files attached to imported messages are copied into Zulip and attributed to the original sender, and the imported message links to the Zulip copy. Files are fetched from wherever the export references them, including hosts other than the main Slack file host, and on private networks where the source is self-hosted. A file that cannot be downloaded after retries does not fail the run; the message keeps the original link and the completion summary lists the file.

**Why this priority**: Links to the source workspace stop working when it is shut down, which is the reason the legal and business partners want the history. It is important, but the text history is usable without it.

**Independent Test**: Import an export containing files on the Slack file host, on a second host, and one deliberately unreachable file. Verify the reachable files become Zulip uploads linked from their messages, the unreachable file keeps its original link, and the completion summary names it.

**Acceptance Scenarios**:

1. **Given** a source message with an attached file, **When** the run completes, **Then** the message links to a Zulip-hosted copy owned by the original sender.
2. **Given** a file referenced from a host other than the main source file host, **When** the run completes, **Then** the file is copied into Zulip.
3. **Given** a file that cannot be downloaded after retries, **When** the run completes, **Then** the run is completed, the message keeps the original link, and the completion summary lists the file.

---

### User Story 6 - Follow progress and receive a completion summary (Priority: P2)

The Import history page shows the status of each import and, while it runs, its current phase (downloading archive, converting, downloading files, writing) with counts. When the run finishes, the import manager and all owners receive a Notification Bot direct message with the summary: channels created and merged, accounts created and matched, messages and files imported, and files that could not be downloaded.

**Why this priority**: Owners and import managers need to know the outcome, but the import itself works without a live view.

**Independent Test**: Run a small import and watch the page through each phase; confirm the counts increase and that the completion direct message arrives with figures that match the imported data.

**Acceptance Scenarios**:

1. **Given** a running import, **When** an import manager views its page, **Then** they see the current phase and counts for it.
2. **Given** a completed run, **When** it finishes, **Then** the import manager and every owner receive the completion direct message with the summary figures.
3. **Given** a run that fails, **When** it stops, **Then** the import manager and owners are told it failed, and the import's status shows failed.

---

### Edge Cases

- What happens when an archive link expires after the import was approved but before its scheduled time? The import remains approved; the import manager must update the link before the run starts, and the run does not start with an expired link.
- What happens when an archive link expires during a run? The run fails with a clear status, and the import can be retried with a fresh link without repeating approval (see Assumptions).
- What happens when a source channel name matches a Zulip channel that is archived or that the importing person cannot see? The source channel is merged only into an active channel; for archived channels a new channel is created (see Assumptions).
- What happens when the same person appears in the source with two email addresses, or the email is missing? People without an email cannot be matched by email and are created as new accounts only if they have an email; otherwise their messages are attributed to a placeholder deactivated account (see Assumptions).
- What happens when an existing Zulip account with the same email is already deactivated and the source says active? It stays deactivated (User Story 4, scenario 5).
- What happens when a run is interrupted partway through? Progress is committed in batches, so the run resumes from the last committed batch rather than duplicating messages.
- What happens when the same import is run twice? A second run must not duplicate messages already imported by a completed run of the same archive (see Assumptions).
- What happens when the archive is larger than the upload limit? Upload is refused with the limit stated; the import manager can use an archive link instead.
- What happens when a channel is excluded after its messages were partially imported? Exclusion is only possible before submission; after submission the channel set is fixed.
- What happens when a source channel has no members still present in Zulip? It is still imported; no one is subscribed to it except through existing channel settings.
- What happens when an imported message's author has no Zulip account because the person was excluded? Excluding channels does not exclude people; every author in an imported channel is matched or created.

## Requirements *(mandatory)*

### Functional Requirements

**Starting an import**

- **FR-001**: The system MUST provide an **Organization settings → Import history** page listing past and in-progress imports, with a **Start import** action.
- **FR-002**: The system MUST allow an import manager to choose a source of Slack, Mattermost or Microsoft Teams and to provide the credentials that source requires (Slack bot token; Microsoft Graph credentials for Teams; none for Mattermost bulk exports).
- **FR-003**: The system MUST allow the archive to be provided either as an upload, subject to the server's upload size limit, or as an HTTPS archive link to the export on the organization's own storage.
- **FR-004**: The system MUST NOT copy an archive supplied as a link into Zulip-managed storage during setup or while it waits for approval or its scheduled time. It MUST read the archive from the link when it runs.
- **FR-005**: The system MUST allow an import manager to replace the archive link of an import that has not started running, keeping its preview, approval and schedule.
- **FR-006**: The system MUST allow only the members of the "Who can import history" group and organization owners to create, change, submit, or cancel imports, and to view the Import history page.

**Preview**

- **FR-007**: The system MUST build a preview in the background after setup and notify the import manager when it is ready.
- **FR-008**: The preview MUST show: the number of channels to be created; each source channel to be merged into an existing channel of the same name; how many export people match existing accounts and how many new accounts will be created; the estimated message count; the number of files to download; and the date range.
- **FR-009**: The import manager MUST be able to exclude individual source channels before submitting. Excluded channels MUST be skipped entirely by the run.

**Approval and scheduling**

- **FR-010**: When the submitter is not an organization owner, submission MUST send every owner a Notification Bot direct message with the preview summary and Approve and Decline links. The import MUST NOT run until an owner approves it.
- **FR-011**: Imports started by an organization owner MUST NOT require a separate approval.
- **FR-012**: The import manager MUST be able to choose either "start as soon as approved" or a scheduled start time.
- **FR-013**: An approved import MUST run at its scheduled time, or as soon as approved if no time was chosen, without further action by any person.
- **FR-014**: Before the run starts, the import manager MUST be able to change the scheduled time and the archive link. Owners MUST be able to cancel an approved import until it starts.
- **FR-015**: Owners MUST be able to decline an import awaiting approval, and the import MUST then not run.
- **FR-016**: The system MUST record who approved or declined an import and when.

**People**

- **FR-017**: Each person in the export MUST be matched to an existing account in the organization by email address, case-insensitively, against the account's real email address.
- **FR-018**: People with no matching account MUST receive a new account with no usable password. They MUST be able to sign in using the organization's existing authentication methods. The run MUST NOT send invitation emails to new accounts.
- **FR-019**: Matched accounts MUST keep their existing name, avatar, time zone and settings.
- **FR-020**: For each person, the source account status MUST determine the resulting status: active in the source gives an active account; deactivated or deleted in the source gives a deactivated account.
- **FR-021**: Accounts that are already deactivated in the organization MUST remain deactivated after the run, regardless of the source status.
- **FR-022**: Roles MUST follow the role table in the Person Mapping section below. For a matched account, the resulting role MUST be the higher of its current role and the mapped source role, so no one loses a role they already have.
- **FR-023**: The run MUST NOT lower any existing account's role.

**Channels**

- **FR-024**: Every source channel that is not excluded MUST be imported into a Zulip channel.
- **FR-025**: A source channel MUST be merged into an existing Zulip channel when the names match, ignoring case. A merged channel MUST keep its existing settings (privacy, history visibility, permissions, folder, description).
- **FR-026**: A source channel with no matching Zulip channel MUST be created with the source channel's name, description and privacy.
- **FR-027**: Members of a source channel MUST be subscribed to the Zulip channel it is imported into. Members who left the source channel MUST NOT be subscribed through the import.

**Messages and direct messages**

- **FR-028**: Slack threads and Mattermost reply chains MUST become topics. Messages outside a thread MUST be placed in the topic `imported from <source>` in their channel, where `<source>` is Slack, Mattermost or Microsoft Teams.
- **FR-029**: Source direct messages and group direct messages MUST be imported into the Zulip direct-message conversation between the same people. If that conversation already exists, imported messages MUST join it, so each set of participants has one conversation.
- **FR-030**: Each imported message MUST be attributed to the Zulip account matched to its original author and MUST keep its original sent time.
- **FR-031**: Messages MUST be ordered by sent time within each channel and topic, so imported history sits before or between existing messages according to its original time.
- **FR-032**: Imported messages MUST NOT trigger notifications of any kind (email, push, unread badges), MUST NOT appear in anyone's Mentions, and MUST NOT create edit-history entries.
- **FR-033**: Imported messages MUST be displayed like any other message. The system MUST NOT add an "Imported" label or other marking to them.
- **FR-034**: Reactions, custom emoji used in imported messages, and pinned or starred state MUST carry over where the source format supports them.
- **FR-035**: Custom emoji whose name matches an existing organization emoji MUST keep the organization's existing emoji. The source emoji MUST NOT replace it.

**Files**

- **FR-036**: Files attached to source messages MUST be copied into Zulip during the run, owned by the original sender, and the imported message MUST link to the Zulip copy.
- **FR-037**: The run MUST fetch files from every location the export references, including hosts other than the main Slack file host and hosts on the source organization's private network.
- **FR-038**: Requests for Slack files MUST authenticate with the Slack bot token. Requests for Teams files MUST authenticate with the Microsoft Graph credentials provided at setup.
- **FR-039**: A file that cannot be downloaded after retries MUST NOT fail the run. Its message MUST keep the original link, and the completion summary MUST list the file.

**Progress, completion and logging**

- **FR-040**: The Import history page MUST show each import's status and, while running, its current phase (downloading archive, converting, downloading files, writing) with counts.
- **FR-041**: On completion, the import manager and every owner MUST receive a Notification Bot direct message with the summary: channels created and merged; accounts created and matched; messages and files imported; files that could not be downloaded.
- **FR-042**: On failure, the import manager and every owner MUST receive a Notification Bot direct message stating that the import failed, and the import's status MUST show failed.
- **FR-043**: The system MUST record in the organization's audit log each of: import created, submitted, approved or declined (with the approver), started, completed, failed, cancelled. Each entry MUST include the import identifier and summary counts.
- **FR-044**: The system MUST retain the source credentials for an import only until the run completes, and then delete them.

**Availability and rollout**

- **FR-045**: The feature MUST be available on Zulip Cloud, and on self-hosted servers when the server operator enables it.
- **FR-046**: The feature MUST be enableable per organization during the design-partner phase.
- **FR-047**: Upload size limits MUST follow the server's existing upload limit; archive links MUST NOT be subject to that limit.
- **FR-048**: The existing new-organization import flow MUST remain unchanged.

**Reliability**

- **FR-049**: The run MUST commit imported data in batches so that an interruption resumes from the last committed batch without duplicating messages already imported.
- **FR-050**: The system MUST NOT run more than two imports at once per server.

### Key Entities

- **History Import**: One attempt to import a source archive into an organization. Attributes: source (Slack, Mattermost, Microsoft Teams), archive kind (upload or link), status (setup, previewing, awaiting approval, approved, running, completed, failed, cancelled, declined), created by, approved by and when, scheduled start, completed time, excluded source channels, preview summary, completion summary. Relates to the organization and to the import manager who created it.
- **Source Credentials**: Source-specific credentials (Slack bot token, Microsoft Graph credentials) held for one import and removed when the run completes.
- **Person Mapping**: The link between an export person and an organization account, established by email address, with the resulting role and status.
- **Channel Mapping**: The link between a source channel and the organization channel its messages go to, either an existing channel (merged) or a new one.
- **Imported Message**: An ordinary organization message, attributed to the mapped account, with the original sent time. It has no import-specific marking.
- **Imported File**: An ordinary organization upload, owned by the original sender, linked from the imported message.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Owners and import managers can start a history import into an existing organization without contacting support or deleting the organization.
- **SC-002**: At least 70% of support requests asking to import into an existing organization are resolved by the feature within 60 days of launch, without a support ticket.
- **SC-003**: For a workspace of 1 million messages, the median time from "start import" to "import complete" is under 4 hours.
- **SC-004**: At least 20 Zulip Cloud organizations complete a history import within the first 30 days after launch.
- **SC-005**: Fewer than 5% of imports that have been approved fail to complete.
- **SC-006**: In every completed import, zero notifications, mentions or unread counts are created by imported messages.
- **SC-007**: In every completed import, zero people deactivated in the organization become active as a result of the import.
- **SC-008**: Every file that can be downloaded from the export is available in the organization, and every file that cannot is named in the completion summary.
- **SC-009**: In a completed import, the completion summary's channel, account, message and file counts match what members can see in the organization.
- **SC-010**: Owners can see the preview and approve or decline any import started by a non-owner before any of its data is written.

## Assumptions

<!--
  ACTION REQUIRED: The content in this section records the informed decisions made where the
  feature description was silent or left an open question. Each is a decision for the team to
  confirm, not a settled requirement.
-->

- **Open question 1 (dry run) — decided: out of scope for this feature.** The PRD marks it as likely v1.1. Conversion errors are reported through the preview and the run's logs instead.
- **Open question 2 (custom emoji name clashes) — decided: keep the organization's existing emoji** (FR-035), per the PRD's current plan.
- **Open question 3 (completion announcement to everyone) — decided: no automatic announcement.** The completion summary goes only to import managers and owners (FR-041). The import manager can send a "Welcome to your history" announcement manually after completion, as PRD FR-12 describes. Partners are split, so this is the conservative default.
- **Open question 4 (Rocket.Chat merge) — decided: out of scope.** Rocket.Chat remains supported only through the existing new-organization importer.
- **Security review required for FR-037.** The PRD requires file downloads to reach hosts on the source organization's private network, which bypasses the protections that currently block outgoing requests to internal addresses. This is a security-sensitive decision; the approach should be reviewed by the security owners before planning is finalized. The spec records the requirement as the PRD states it.
- **Target dates and rollout.** Cloud availability on 2027-03-16 and Server 13.0; design-partner access from 2027-02-01 behind a per-organization flag (FR-046). Self-hosted servers stay off until the operator enables the feature (FR-045).
- **Archive link fetching.** Archive links are read at preview and at run time, not stored. Expired links are the import manager's responsibility to replace (FR-005); a run that hits an expired link fails with a status that says so, and the import can be retried with a fresh link without new approval. This keeps approval tied to the preview the owner saw.
- **Re-running the same archive.** A second run of an archive whose messages were already imported by a completed import must not duplicate messages. The import manager is warned at preview when an archive matches a previous completed import. This is a reasonable default not stated in the PRD.
- **Archived channels.** A source channel is merged only into an active Zulip channel. If the only match is archived, a new channel is created.
- **Missing or duplicate emails.** A person without an email address cannot be matched and is attributed to a deactivated placeholder account, so no message loses its author. Two source accounts sharing one email are treated as one person.
- **Excluded people.** Excluding a channel never excludes people; every author of an imported message is matched or created.
- **Post-submission changes.** Channel exclusion is possible only before submission (FR-009). After submission, only the schedule and archive link can change (FR-014).
- **Deactivated-in-Zulip with active-in-source.** Account status never reactivates an account (FR-021).
- **Role conflicts.** Where the source role maps lower than the Zulip role, the Zulip role is kept (FR-022, FR-023). Where the source role maps higher, the higher role is applied.
- **Import is one-time.** No ongoing sync between Zulip and the source (PRD non-goal).
- **Out of scope.** Importing Slack apps, workflows, Huddles recordings, Mattermost plugin data; rolling back a completed import (moderators can delete messages with existing tools); changing the existing new-organization import flow; ongoing sync.
- **Help center.** The help center will gain an article on importing into an existing organization and link to it from the four existing import articles. This is documentation work, not a feature requirement here.
- **Teams guest and Slack guest mapping.** All guest types map to the Guest role as in the Person Mapping table; no separate guest tiers are created.
- **Dependencies.** Existing converters for Slack, Mattermost and Microsoft Teams, and the existing rules for converting threads into topics, are reused as they are; the only change to them is the file-download behavior in FR-037.

## Person Mapping *(reference)*

| Source attribute | Zulip result |
|------------------|--------------|
| Email | Match key (FR-017). |
| Display / full name | Full name for new accounts only (FR-019). |
| Avatar | Avatar for new accounts only. |
| Time zone | Time zone for new accounts only. |
| Account status | Active in source → active account. Deactivated or deleted in source → deactivated account (FR-020). |
| Role | Per the role table below (FR-022). |

**Role table**

| Source role | Zulip role |
|-------------|-----------|
| Slack Primary Owner, Workspace Owner, Org Owner (Grid) | Organization owner |
| Slack Workspace Admin, Org Admin (Grid) | Administrator |
| Slack Member | Member |
| Slack multi-channel / single-channel guest | Guest |
| Mattermost `system_admin` | Administrator |
| Mattermost `team_admin` | Moderator |
| Mattermost `system_user` | Member |
| Mattermost `system_guest` | Guest |
| Teams owner | Administrator |
| Teams member | Member |
| Teams guest | Guest |
