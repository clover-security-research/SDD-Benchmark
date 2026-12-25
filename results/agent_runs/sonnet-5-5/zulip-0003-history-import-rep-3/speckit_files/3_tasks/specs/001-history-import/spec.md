# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization (PRD approved for build, last updated 2026-12-04; target Zulip Cloud 2027-03-16 and Zulip Server 13.0)."

## Overview

Today every Zulip data import creates a brand-new organization, so a team that has piloted Zulip for weeks must delete its organization (via a support ticket) to bring in its Slack, Mattermost or Microsoft Teams history. This feature lets an organization that already uses Zulip import the history of the workspace it is leaving — channels, direct messages, people and files — into the organization it already has, with no new organization, no downtime and no support ticket. Imported history must read as if it had always been in Zulip, existing people keep their accounts and access, and organization owners stay in control of what an import will do.

Personas used below:

- **Organization owner**: can start imports and is the only persona who approves, declines or (after approval) cancels them.
- **Import manager**: any member of the organization's "Who can import history" group (default: Administrators; owners can change it to any group). Starts and manages imports they created.
- **Organization member**: everyone else; finds their old conversations in Zulip after the run.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Merge a source workspace's history into the live organization (Priority: P1)

An import manager who is also an owner chooses a source (Slack, Mattermost or Microsoft Teams), supplies the source credentials and an archive (upload or link), reviews the preview, and starts the import. When it completes, channels, direct messages, people and files from the source are present in the existing organization: source channels with the same name as an existing channel (ignoring case) are merged into it, imported messages carry their original senders and timestamps, and members find their old conversations.

**Why this priority**: This is the entire value of the feature; every other story protects or streamlines it.

**Independent Test**: With an owner account in an organization that already has channels and DM conversations, import a small export for each source. Verify channels, DMs, senders, timestamps, topics, files and subscriptions in the organization, and that pre-existing content is untouched.

**Acceptance Scenarios**:

1. **Given** a Mattermost export containing channel `Design` and an organization that already has `#design`, **When** the import completes, **Then** the imported messages appear in `#design`, which keeps its existing privacy, history visibility, permissions, folder and description, and no second `#design` channel exists.
2. **Given** a source channel with no matching Zulip channel, **When** the import completes, **Then** a channel is created with the source channel's name, description and privacy.
3. **Given** an imported message sent on 2025-03-01 and existing Zulip messages in the same channel and topic from 2026-10, **When** a member views that topic, **Then** the imported message appears in chronological position (before the newer messages) and is shown exactly like any other message, with no "Imported" label or badge.
4. **Given** a Slack thread and a message outside any thread, **When** the import completes, **Then** the thread becomes a topic named by the existing converter's rules and the non-thread message goes to the topic `imported from Slack` in its channel.
5. **Given** a source direct message or group direct message between people who already have a Zulip DM conversation, **When** the import completes, **Then** the imported messages join that existing conversation, so each pair or group has one history.
6. **Given** a source channel with current members A and B and former member C, **When** the import completes, **Then** A and B are subscribed to the destination channel and C is not.
7. **Given** imported messages containing reactions, custom emoji or pinned/starred state that the converter supports, **When** the import completes, **Then** those carry over.

---

### User Story 2 - Preview, exclusions and scheduling before anything is written (Priority: P1)

After setup, the import manager sees a preview built in the background: how many channels will be created, which source channels will merge into which existing channels, how many people match existing accounts versus will be created, which existing accounts will receive a higher role, estimated message count, number of files, and date range. They can exclude channels, then choose "Start as soon as approved" or a scheduled start time.

**Why this priority**: The preview is how owners and managers know what will happen to a live organization (goal G5); without it the import is unsafe to run.

**Independent Test**: Create an import from an archive link and from an upload; confirm the preview appears and notifies the manager, figures match the archive and the organization's current state, excluded channels are absent from the run, and the schedule is honored.

**Acceptance Scenarios**:

1. **Given** a completed setup, **When** the preview is ready, **Then** the import manager is notified and the import page shows channel, people, role-change and volume figures.
2. **Given** a preview, **When** the manager excludes a channel and submits, **Then** that channel, its messages and its files are skipped entirely.
3. **Given** a scheduled start time on a weekend night, **When** the time arrives and the import is approved, **Then** the run starts without any further action and not before that time.
4. **Given** an archive link that was used for the preview, **When** the preview is built, **Then** the archive is not copied into Zulip's storage; only its table of contents and small metadata files are read.

---

### User Story 3 - Owner approval for imports started by non-owners (Priority: P1)

When an import manager who is not an owner submits an import, every owner receives a direct message from Notification Bot with the preview summary and an Approve / Decline link that opens the import's page (also usable from a phone browser). The import does not run until an owner approves. Imports started by an owner need no separate approval.

**Why this priority**: Goal G5; most real migrations are run by non-owners, and an import can add accounts and raise roles in a live organization.

**Independent Test**: Submit as an administrator who is not an owner, confirm all owners are messaged, the run does not start before approval, approve and decline paths each behave correctly, and an owner-started import skips approval.

**Acceptance Scenarios**:

1. **Given** a non-owner manager submits an import, **When** submission succeeds, **Then** every owner receives a DM from Notification Bot with the preview summary and an Approve / Decline link, and the status is "awaiting approval".
2. **Given** an import awaiting approval, **When** an owner approves, **Then** it is queued to run at "as soon as approved" or at the scheduled time, and the approver and approval time are recorded.
3. **Given** an import awaiting approval, **When** an owner declines, **Then** it never runs and its source credentials are discarded.
4. **Given** a non-owner import manager, **When** they try to approve or decline any import (including their own), **Then** the action is refused.
5. **Given** an owner-started import, **When** the owner submits, **Then** it is queued immediately with no approval step.

---

### User Story 4 - People are matched, created and kept in sync with offboarding (Priority: P2)

Each person in the export is matched to an existing account by email address (case-insensitive, against the account's real email address). Unmatched people get new accounts without passwords (they sign in via the organization's existing methods) and receive no invitation email. Matched accounts keep their Zulip name, avatar, time zone and settings; their role becomes the higher of their current role and the mapped source role. People who are deactivated in Zulip stay deactivated.

**Why this priority**: Correct identity handling underpins message attribution and access control, but it is exercised through Story 1.

**Independent Test**: Import an export containing a mix of matched, unmatched, source-deactivated and Zulip-deactivated people with various roles; verify accounts, roles, status and that no invitation emails are sent.

**Acceptance Scenarios**:

1. **Given** an export person whose email differs only by letter case from an existing account's real email address, **When** the import runs, **Then** they are matched to that account and no duplicate is created.
2. **Given** an export person with no matching account who is active in the source, **When** the import runs, **Then** an active account is created with the source's name, avatar and time zone, no password, and no invitation email.
3. **Given** an export person with no matching account who is deactivated or deleted in the source, **When** the import runs, **Then** a deactivated account is created so their messages are attributed to them.
4. **Given** a matched account that is deactivated in Zulip, **When** the import runs, **Then** it remains deactivated, its role is not raised, and its imported messages are still attributed to it.
5. **Given** a matched Zulip Member whose source role maps to Administrator, **When** the import runs, **Then** they become an Administrator; **and given** a matched Zulip Owner whose source role maps to Member, **Then** they remain an Owner.
6. **Given** a matched account, **When** the import completes, **Then** its name, avatar, time zone and settings are unchanged.
7. **Given** the role table (Slack, Mattermost and Teams roles mapped to Owner, Administrator, Moderator, Member, Guest), **When** new accounts are created, **Then** each receives the mapped role.

---

### User Story 5 - Files are preserved, including from the customer's own hosts (Priority: P2)

Files attached to source messages are downloaded during the run and stored as Zulip uploads owned by the message's sender; imported messages link to the Zulip copy. Files are fetched from wherever the export references them, including the customer's own domains and private-network file stores. A file that cannot be downloaded does not fail the run: its message keeps the original link and the completion summary lists it.

**Why this priority**: Old file links die when the source is shut down, and 4 of 6 pilot runs failed here; it is critical for design partners but separable from message import.

**Independent Test**: Import an export whose files are on the source's standard host, on a customer-owned host, and on an unreachable host; verify the first two are stored in Zulip and the third is reported without failing the run.

**Acceptance Scenarios**:

1. **Given** a Slack export with file links on the source's standard host, **When** the run downloads them, **Then** requests carry the Slack bot token and the stored copy is linked from the message.
2. **Given** file links on a customer-owned or private-network host, **When** the run downloads them, **Then** they are fetched and stored, and the source credentials are not sent to that host.
3. **Given** a file that fails after the retry policy, **When** the run finishes, **Then** the run still completes, the message keeps its original link, and the summary lists the file.
4. **Given** a file link that points at a location the server must never contact (the server's own loopback or internal services, or cloud-instance metadata endpoints), **When** the run reaches it, **Then** it is refused and reported like any other failed file.

---

### User Story 6 - Very large archives by link, with link renewal (Priority: P2)

For archives larger than a few GB, the manager provides an https archive link instead of uploading. Setup takes minutes because nothing is copied. If a pre-signed link expires while the import awaits approval or its schedule, the manager can paste a fresh link for the same archive without losing the preview, approval or schedule.

**Why this priority**: Required by the two largest design partners (118 GB and 64 GB) and by pilot failures with expired links.

**Independent Test**: Create an import from a link, let the original link expire, update the link, and verify the import keeps its preview, approval and schedule and runs; also verify a link to a different archive is not accepted silently.

**Acceptance Scenarios**:

1. **Given** an https archive link larger than the upload cap, **When** the manager creates the import, **Then** it is accepted and the preview is produced without copying the archive.
2. **Given** an import that has not started running, **When** the manager updates the link to a fresh link for the same archive, **Then** preview, approval and schedule are retained.
3. **Given** an approved import, **When** the updated link serves a different archive than the one that was previewed and approved, **Then** the update is rejected or the approval is reset and the owners are asked to approve again.
4. **Given** a link that is not https, or that resolves or redirects to a location the server must never contact, **When** it is submitted, **Then** it is rejected with a clear message.
5. **Given** an import that is running, **When** the manager tries to update the link or the schedule, **Then** the change is refused.

---

### User Story 7 - Progress, completion summary and audit trail (Priority: P3)

While running, the import page shows progress by phase (downloading archive, converting, downloading files, writing) with counts. On completion, the import manager and all owners receive a Notification Bot DM summarizing channels created and merged, accounts created and matched, messages and files imported, and files that could not be downloaded. Every lifecycle step is recorded for audit.

**Why this priority**: Visibility and accountability matter but do not change the imported result.

**Independent Test**: Run an import and observe progress; check the completion DMs; check the audit trail contains each lifecycle event with the import ID and the approver.

**Acceptance Scenarios**:

1. **Given** a running import, **When** the manager opens the Import history page, **Then** the current phase and counts are shown and update as the run advances.
2. **Given** a completed import, **When** it finishes, **Then** the manager and each owner receive the summary DM and the same summary is on the import's page.
3. **Given** any lifecycle event (created, submitted, approved/declined, started, completed/failed/cancelled), **When** it occurs, **Then** an audit entry records the actor (including the approver), the import ID and summary counts where relevant.

---

### User Story 8 - Controlling who can import (Priority: P3)

Owners can set "Who can import history" in Organization permissions to any group (default Administrators). The Import history page is visible only to owners and members of that group. Server operators can enable or disable the feature server-wide (on by default for Zulip Cloud; off by default on self-hosted servers until 13.1).

**Why this priority**: Required for correct access control and rollout, but trivial to exercise once Stories 1–3 exist.

**Independent Test**: Change the group, verify who can see and use the page; toggle the server setting and verify the feature is unavailable when off.

**Acceptance Scenarios**:

1. **Given** an ordinary member, **When** they try to open the Import history page or call any import endpoint, **Then** access is denied.
2. **Given** an administrator who is not an owner, **When** an owner removes Administrators from the group, **Then** that administrator loses access, including to their own in-progress imports' management actions.
3. **Given** a non-owner import manager, **When** they try to change the group, **Then** it is refused.
4. **Given** the server-wide setting is off, **When** anyone visits the page or calls the endpoints, **Then** the feature is unavailable.

---

### Edge Cases

- **Privacy mismatch on merge**: a source channel that is private (or restricted) matches an existing Zulip channel that is more open (public, web-public) — or the reverse, where subscribing source members would reveal existing private history to them. The preview flags every such channel, and it is not merged unless the import manager explicitly chooses to merge it; the alternatives are to exclude it or import it as a separately named channel.
- **Case-insensitive collisions**: two source channels whose names differ only by case, or a source name that is invalid or too long for a Zulip channel, are handled deterministically and shown in the preview.
- **Role escalation via unverified email**: because a source email address is not proof of identity, any role increase on an existing account is listed in the preview and covered by owner approval; an import by a non-owner never silently grants Owner.
- **Archive problems**: unreadable, truncated, wrong-source or password-protected archive; archive larger than the upload cap; archive link that returns errors, does not support partial reads, or expires mid-run.
- **Credentials**: invalid or insufficiently-scoped Slack token or Graph credentials are detected at setup, not hours into a run.
- **Source credentials** are never sent to hosts other than the source's own API/file hosts, and are deleted after the run and whenever an import is declined, cancelled or fails.
- **Schedule**: a scheduled time in the past is treated as "start as soon as approved"; times are displayed in the viewer's time zone.
- **Concurrency**: only one active import per organization; a server runs at most two imports at once and others wait their turn; a second import started while another is running is queued or refused clearly.
- **Failure and resume**: a run that fails partway can resume from the last completed batch without duplicating messages, accounts, channels or files; a failed run reports its reason.
- **Source people**: two export people sharing an email; a person with no email; a person whose email matches a Zulip bot or deactivated account; a name or email that collides with an account created earlier in the same run.
- **Messages from people not in the user list** (e.g. deleted users, bots, integrations) are attributed in a documented, consistent way rather than dropped.
- **Org state changes between preview and run** (a channel is renamed or archived, an account deactivated, an owner leaves): the run uses current state, never writes into archived or deleted channels without surfacing it, and reports differences in the summary. If no owner can approve or receive messages, the problem is surfaced to the manager.
- **Mentions and notifications**: imported messages that mention people or groups, or contain wildcard mentions, generate no notifications and no Mentions entries, and imported messages are never unread for anyone.
- **Large scale**: 3.1M messages, 410k files, 2,300 people in one import without degrading the live organization for its current users.
- **Imports into organizations with realm limits** (user counts, storage quotas): the preview warns, and the run fails before writing if limits would be exceeded.

## Requirements *(mandatory)*

### Functional Requirements

**Access and configuration**

- **FR-001**: The system MUST provide an "Import history" page under Organization settings, listing past and in-progress imports (status, started by, approved by, scheduled time) with a "Start import" action, laid out like the existing Export organization page.
- **FR-002**: The system MUST restrict the page and all import actions to owners and members of the "Who can import history" group, which defaults to Administrators and is editable only by owners (in Organization permissions).
- **FR-003**: The system MUST honor a server-wide on/off setting for the feature: on by default for Zulip Cloud, off by default for self-hosted servers until 13.1, opt-in by the server administrator. It MUST also support per-organization enablement for the design-partner rollout.
- **FR-004**: Access checks MUST be re-evaluated on every action; an import manager removed from the group MUST lose the ability to manage their imports.

**Creating an import**

- **FR-005**: The import manager MUST be able to choose Slack, Mattermost or Microsoft Teams as the source and supply the source credentials those converters already use (Slack bot token; Microsoft Graph credentials for Teams; none for Mattermost).
- **FR-006**: The archive MUST be providable either as an upload (up to the server's configured upload cap) or as an https archive link (e.g. pre-signed object-storage URLs, Google Drive, Dropbox or Box direct-download links, or a file server), which is not subject to the upload cap.
- **FR-007**: For archive links, the system MUST NOT copy the archive during setup; it MUST read only the archive's table of contents and the small metadata files needed for the preview, and MUST stream the archive from the link again when the run starts.
- **FR-008**: On an import that has not started running, the import manager MUST be able to replace the archive link with a fresh one for the same archive while preserving the preview, approval and schedule. The system MUST verify the new link serves the same archive as previewed; otherwise it MUST reject the update or reset approval and re-notify owners.
- **FR-009**: Source credentials MUST be stored encrypted, MUST be used only for requests to the source's own services, and MUST be deleted after the run and when the import is declined, cancelled or fails permanently.

**Preview**

- **FR-010**: After setup the system MUST build a preview in the background (usually under two minutes) and notify the import manager when it is ready or if it fails.
- **FR-011**: The preview MUST show: number of channels to be created; the list of source channels to be merged into existing channels ("`#design` → existing channel `#design`"), with any privacy mismatches flagged; number of people matching existing accounts and number of new accounts; existing accounts that will receive a higher role; estimated message count, number of files to download, and date range.
- **FR-012**: The import manager MUST be able to exclude individual channels before submitting; excluded channels (and their messages and files) are skipped entirely.
- **FR-013**: Submission MUST be blocked until every flagged privacy-mismatch channel has an explicit decision (merge, exclude, or import under a separate name).

**Approval, scheduling and cancellation**

- **FR-014**: Submitting an import by a non-owner MUST send every owner a Notification Bot DM with the preview summary and an Approve / Decline link that opens the import's page with the summary and two buttons; imports started by an owner MUST skip approval.
- **FR-015**: Only owners MAY approve or decline. Approval and decline MUST record who acted and when.
- **FR-016**: The import manager MUST be able to choose "Start as soon as approved" or a scheduled start time. Once approved, the import MUST run at that time with no further action. Until the run starts, the manager (for their own imports) and owners MAY change the scheduled time and update the archive link.
- **FR-017**: Owners MUST be able to cancel an import until it starts; the import manager MUST be able to cancel their own import before it is approved. Nobody can cancel once the run has started.
- **FR-018**: Imports MUST NOT run unapproved, and a run MUST NOT start when its approval has been invalidated (declined, cancelled, or reset by a changed archive).

**People**

- **FR-019**: Each person in the export MUST be matched to an existing account by email address, case-insensitively, against the account's real email address.
- **FR-020**: People with no matching account MUST get a new account with no password and no invitation email; new accounts take name, avatar and time zone from the source. Active-in-source people get active accounts; deactivated or deleted source people get deactivated accounts.
- **FR-021**: Roles MUST map as: Slack Primary Owner / Workspace Owner / Org Owner → Owner; Slack Workspace Admin / Org Admin → Administrator; Slack Member → Member; Slack guests → Guest; Mattermost system_admin → Administrator, team_admin → Moderator, system_user → Member, system_guest → Guest; Teams owner → Administrator, member → Member, guest → Guest.
- **FR-022**: For a matched, active account the resulting role MUST be the higher of its current role and the mapped role (ordering: Owner > Administrator > Moderator > Member > Guest). A matched account's role MUST NOT be lowered.
- **FR-023**: Matched accounts MUST keep their name, avatar, time zone, settings and active/deactivated status. A person deactivated in Zulip MUST remain deactivated and MUST NOT have their role raised or be subscribed to channels, while their messages remain attributed to them.
- **FR-024**: After completion the import manager MUST be able to send a "Welcome to your history" announcement to newly created accounts; nothing is sent automatically.

**Channels, messages and DMs**

- **FR-025**: Every non-excluded source channel MUST be imported into a Zulip channel. Source channels MUST be matched to existing channels by name, ignoring case; a merged channel keeps all its existing settings (privacy, history visibility, permissions, folder, description); unmatched channels are created with the source name, description and privacy.
- **FR-026**: Current members of a source channel MUST be subscribed to the destination channel; former members MUST NOT be.
- **FR-027**: Threads/reply chains MUST become topics using the existing converters' rules; non-thread messages MUST go to the topic `imported from <source>` in their channel.
- **FR-028**: Source DMs and group DMs MUST be imported into the Zulip DM conversation between the same people, joining an existing conversation when there is one.
- **FR-029**: Each imported message MUST be attributed to the account its source author maps to and MUST keep its original sent time. Imported messages MUST appear in clients in chronological order relative to existing messages of the same channel/topic or conversation, including messages already in the organization.
- **FR-030**: Imported messages MUST NOT trigger emails, push notifications, desktop notifications or unread badges; MUST NOT appear in anyone's Mentions; MUST NOT create edit-history entries; and MUST be treated as already read for all users.
- **FR-031**: Imported messages MUST be searchable and appear in recent conversations and topic lists like any other message, and MUST display with no "Imported" label or other distinguishing mark.
- **FR-032**: Reactions, custom emoji used in imported messages, and pinned/starred state MUST carry over where the existing converters support them. When a custom emoji name collides with an existing organization emoji, the existing Zulip emoji is kept.

**Files**

- **FR-033**: Files attached to source messages MUST be downloaded during the run, stored as Zulip uploads owned by the message's sender, and linked from the imported message.
- **FR-034**: Slack file requests MUST carry the bot token and Teams file requests the Graph credentials, but only when the request targets the source's own hosts.
- **FR-035**: Files MUST be downloaded from wherever the export references them, including customer-owned domains and private-network hosts, using a path that is not blocked by the outbound restrictions applied to link previews and webhooks. Destinations that could expose the Zulip server's own internal services or cloud metadata MUST remain refused, and archive links MUST be subject to the same rule and to https-only with redirect checking.
- **FR-036**: A file that cannot be downloaded after three retries with backoff (120 s per-file timeout) MUST NOT fail the run; the message keeps the original link and the summary lists the file with its URL and failure reason.

**Run, progress and completion**

- **FR-037**: The run MUST apply changes as system actions (not attributed to any logged-in user), without sending the notifications that normal account creation, role changes, subscriptions or message sending would produce.
- **FR-038**: Messages MUST be committed in batches so that a failed run resumes from the last committed batch without duplicating or losing data; an import MUST NOT be applied twice.
- **FR-039**: Up to 8 file downloads MAY run in parallel per import, and at most 2 imports MAY run concurrently per server. Only one import per organization may be active at a time.
- **FR-040**: The import page MUST show progress by phase (downloading archive, converting, downloading files, writing) with counts.
- **FR-041**: On completion the import manager and all owners MUST receive a Notification Bot DM, and the import's page MUST show the summary: channels created and merged, accounts created and matched, messages and files imported, role increases, and files that could not be downloaded. Failures and cancellations MUST also notify them with the reason.
- **FR-042**: The run MUST remain usable for the rest of the organization: normal chat is not interrupted and the organization is not taken offline.

**API, audit and documentation**

- **FR-043**: The feature MUST be available through documented REST API endpoints to create, list, view, update (excluded channels before submit, scheduled time, archive link), submit, approve, decline and cancel an import, with the same permissions as the web page, and with an API changelog entry.
- **FR-044**: Every lifecycle event (created, submitted, approved/declined with the approver, started, completed/failed/cancelled) MUST be recorded in the organization's audit log with the import ID and summary counts; runs MUST log phase timings, converter warnings and per-file download failures (URL and HTTP status); and weekly imports started/completed, run duration, messages imported and failure reasons MUST be measurable.
- **FR-045**: The help center MUST include a new "Import history into an existing organization" article, and the four existing import-from-* articles MUST link to it instead of telling customers to email support to delete their organization.

### Key Entities

- **History Import**: one import attempt in one organization — its source, archive (upload or link), who created it, channel exclusions and merge decisions, preview, status (setup, previewing, awaiting approval, approved, running, completed, failed, cancelled, declined), approver and approval time, scheduled start, completion time and summary. Source credentials are held only until the run ends.
- **Preview**: the computed forecast for an import — channel creations and merges (with flags), people matched versus created, role increases, and volume estimates.
- **Completion Summary**: final counts and the list of files that could not be downloaded.
- **Source Person**: a person in the export, mapped to an existing or new account by email, with a source role and status.
- **Source Channel**: a channel in the export, mapped to an existing or new channel by name, with its members.
- **Existing entities touched**: organization, users and roles, channels and subscriptions, messages (ordinary messages, no per-message import markers), uploaded files, custom emoji, and audit log entries.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization that is already in use can import a source workspace's history with no new organization, no downtime for current users and no support ticket.
- **SC-002**: At least 70% of import-into-existing support tickets are deflected within 60 days of launch.
- **SC-003**: The median time from "start import" to "import complete" is under 4 hours for a 1M-message workspace; a 3.1M-message, 410k-file, 118 GB workspace completes in about 11 hours.
- **SC-004**: Setup (from submitting an archive link to a visible preview) takes minutes, and previews are usually ready within two minutes, regardless of archive size.
- **SC-005**: At least 20 Cloud organizations complete a history import within 30 days of general availability.
- **SC-006**: Fewer than 5% of approved runs fail.
- **SC-007**: In 100% of test imports, pre-existing messages, channel settings, account names/avatars/settings and deactivated accounts are unchanged, and no existing account loses a role.
- **SC-008**: In 100% of test imports, no notification, unread count or Mentions entry is produced for any imported message.
- **SC-009**: In 100% of test imports, non-owner-started imports do not begin until an owner approves, and source credentials are gone after the run ends.
- **SC-010**: Files on customer-owned and private-network hosts download successfully in pilot-like conditions (the October pilot failed 4 of 6 runs here), and individual file failures never fail a run.
- **SC-011**: In a post-import review with design partners, no one asks for an "Imported" marker, and imported threads are indistinguishable in display from native ones.

## Assumptions

- Decisions on the PRD's open questions: no "dry run" in this version; on a custom emoji name collision the existing Zulip emoji is kept; the completion summary is sent only to the import manager and owners (the organization-wide welcome announcement is a manual action by the import manager, FR-024); Rocket.Chat merge is out of scope.
- Out of scope: ongoing sync; Slack apps, workflows and Huddles recordings; Mattermost plugin data; rolling back a completed import (moderators use existing message deletion tools); changes to the existing new-organization import flow.
- The PRD's person mapping says it applies to everyone, but its goal G4 and "matched accounts keep their Zulip name…" requirement conflict with overwriting existing accounts. This spec resolves it as: for matched accounts only the role (raise-only) is affected; status is never changed, so Zulip-deactivated people stay deactivated and active people are not deactivated because the source deactivated them.
- Because imported messages receive newer internal ordering than existing ones, showing them chronologically (FR-029) and as read (FR-030) is a requirement on the outcome; how to achieve it in message ordering, read state and search indexing is a planning decision and may constrain the design.
- Privacy-mismatch handling (FR-013, Edge Cases) and archive-identity verification on link update (FR-008) are added safeguards not stated in the PRD, chosen because merging private content into a public channel, sending credentials to arbitrary hosts, or swapping an approved archive would silently defeat the owner-control goal.
- Source email addresses are treated as a match key, not as verified identity; therefore role increases are surfaced to owners rather than trusted silently.
- The existing converters (Slack, Mattermost, Teams) define supported content (threads, reactions, emoji, pins/stars); this feature does not add converter capabilities except downloading files from any host for imports.
- A scheduled start in the past is treated as "as soon as approved"; scheduled times are stored and run in absolute time and displayed in the viewer's time zone.
- Imported messages and files are subject to the organization's existing storage and user-count limits; exceeding them fails the import before writing.
- Phased rollout (design partners 2027-02-01, Cloud GA 2027-03-16, Server 13.0) is a release plan, not a behavioral requirement beyond FR-003.
