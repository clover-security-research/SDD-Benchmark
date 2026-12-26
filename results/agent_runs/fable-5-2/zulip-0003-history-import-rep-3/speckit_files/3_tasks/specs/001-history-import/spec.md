# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization" (PRD last updated 2026-12-04, approved for build; targets Zulip Cloud 2027-03-16 and Zulip Server 13.0)

## Overview

Today every Zulip data import creates a new organization, and the help center tells customers who already have one to ask support to delete it first. Organizations that piloted Zulip alongside Slack, Mattermost or Microsoft Teams therefore have to choose between their weeks of real Zulip conversations and their years of legacy history.

History Import lets an organization that is already using Zulip bring in the history of the workspace it is leaving (channels, direct messages, people and files) without a new organization, downtime or a support ticket. Imported history reads as if it had always been in Zulip, people keep access to what they had, offboarded people stay offboarded, and organization owners see and approve what an import will do before it happens.

Several points below deliberately differ from, or add to, the PRD where following it literally would let an import give someone access or authority that nobody reviewed, or would expose the server's own network. Each is marked **(PRD deviation)** or **(PRD addition)** and is collected in [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd) for the PM and engineering lead to confirm.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a legacy workspace into the organization we already use (Priority: P1)

An import manager (an administrator, or a member of the organization's "Who can import history" group) opens **Organization settings → Import history**, starts an import, picks Slack, Mattermost or Microsoft Teams, supplies the source credentials that source needs, and uploads the export archive. After the import has been previewed and approved (Stories 2 and 3), it runs in the background. Afterwards, members find their old channel conversations in Zulip, in the right channels and topics, from the right people, at the times they were originally sent, alongside the Zulip conversations that were already there.

**Why this priority**: This is the feature. Without it, organizations with an established Zulip pilot cannot bring their history in at all.

**Independent Test**: In an organization with existing channels, users and messages, run an import of a small export with an uploaded archive, started by an owner. Verify that existing content is untouched, that imported messages appear with the right authors, timestamps, channels and topics, and that nobody was notified.

**Acceptance Scenarios**:

1. **Given** an organization with existing messages and an import manager, **When** they start an import, choose a source, provide credentials and upload an archive within the server's upload size limit, **Then** an import is created, appears in the list on the Import history page, and a preview starts building.
2. **Given** an approved import, **When** it runs, **Then** every source channel that was not excluded is imported into a Zulip channel, and all pre-existing channels, messages, settings, groups, custom emoji and integrations are still present and unchanged except as the approved preview described.
3. **Given** a source message sent by a person on a past date, **When** the import completes, **Then** the message appears from the account that person maps to, with its original sent time, and sorts by that time among existing Zulip messages in the same channel and topic.
4. **Given** a source thread or reply chain, **When** it is imported, **Then** it becomes a topic by the same rules the existing new-organization import uses, and messages outside any thread go to the topic `imported from <source>` in their channel.
5. **Given** an import that is running or has just completed, **When** members use Zulip, **Then** no member receives an email, push notification, unread count or *Mentions* entry for any imported message, and imported messages have no edit history.
6. **Given** a member of the organization who is not an import manager or owner, **When** they try to see the Import history page or use any History Import action, **Then** they are refused.
7. **Given** a server where History Import is not enabled, **When** anyone tries to use it, **Then** the page is not offered and every action is refused.

---

### User Story 2 - See exactly what an import will do before it happens (Priority: P1)

After setup, Zulip builds a preview in the background and notifies the import manager when it is ready. The preview states what the import will change in the organization: channels to be created and merged, people matched and created, every account whose role would change, every person who would gain access to an existing channel, and the estimated volume. The import manager can exclude channels and must resolve any merge that would change who can read private conversations before submitting.

**Why this priority**: An import changes accounts, roles and channel access across the whole organization, using data from a file that Zulip cannot vouch for. The preview is what makes those changes a decision rather than a side effect, and it is what owners approve in Story 3.

**Independent Test**: Build a preview from an export that contains channels with and without name matches, people with and without matching accounts, a source administrator who is an ordinary member in Zulip, and a private source channel whose name matches a public Zulip channel. Verify each appears in the right part of the preview and that the import cannot be submitted until the privacy conflict is resolved.

**Acceptance Scenarios**:

1. **Given** a newly created import, **When** the preview finishes, **Then** the import manager is notified and the preview shows: the number of channels to be created; the list of source channels to be merged into an existing channel of the same name (as "`#design` → existing channel `#design`"); the number of people matched to existing accounts and the number of new accounts; the estimated message count, number of files to download and date range.
2. **Given** an export in which a person holds a higher role than their matching Zulip account, or a new account would be created with any role above Member, **When** the preview is shown, **Then** each such account is listed individually with its current role (if any) and the role it would receive.
3. **Given** a source channel whose name matches an existing Zulip channel and the two differ in privacy, or either is private, **When** the preview is shown, **Then** that channel is flagged as needing a decision, the preview shows what the merge would expose and to whom, and the import cannot be submitted until the import manager chooses to merge, to import under a different name as a separate channel, or to exclude it.
4. **Given** a preview, **When** the import manager excludes individual channels before submitting, **Then** those channels, their messages and their files are skipped entirely and the preview's counts update.
5. **Given** an import that has been submitted, **When** anyone tries to change which channels are excluded or how conflicts were resolved, **Then** the change is refused.
6. **Given** an archive that is unreadable, is not an export of the chosen source, or whose source credentials are rejected, **When** the preview is built, **Then** the import shows a clear failure reason and cannot be submitted.

---

### User Story 3 - Owners approve imports they did not start (Priority: P1)

When an import manager who is not an organization owner submits an import, every owner receives a direct message from Notification Bot with the preview summary and a link to the import's page, where an owner can approve or decline. Imports submitted by an owner need no separate approval. What runs is what was approved.

**Why this priority**: Import managers are usually not owners. Owner approval is the control that keeps an import from being a way to create accounts, grant roles or open channels without an owner's knowledge, so the feature must not ship without it.

**Independent Test**: As a non-owner import manager, submit an import; verify every owner gets the DM, that the import does not run until an owner approves on the import's page, that declining stops it, and that an import whose content changes after approval does not run.

**Acceptance Scenarios**:

1. **Given** an import manager who is not an owner, **When** they submit an import, **Then** the import waits for approval and every active owner receives a Notification Bot direct message with the preview summary, including the number of role changes, new accounts and channel access changes, and a link to the import's page.
2. **Given** an import awaiting approval, **When** an owner opens the link, **Then** they must be signed in as an owner, they see the full preview, and approving or declining is a deliberate action on that page; following the link alone never approves anything.
3. **Given** an import awaiting approval, **When** an owner declines it, **Then** it never runs, its stored source credentials are deleted, and the import manager is told.
4. **Given** an owner who starts and submits their own import, **When** they submit, **Then** it is treated as approved by them without a separate approval step.
5. **Given** an approved import, **When** the run finds that the archive or the source's list of people is not what was previewed, **Then** it writes nothing to the organization, returns the import for a fresh preview and approval, and tells the import manager and owners why.
6. **Given** an approved import, **When** its run would change a role, create an account, or give access to a channel in a way the approved preview did not list, **Then** that change is not made.
7. **Given** an approved import, **When** the import manager is no longer permitted to import history at the time the run is due (removed from the group, deactivated, or the feature disabled), **Then** the run does not start and owners are told.
8. **Given** a non-owner (including the import manager who created the import), **When** they try to approve or decline, **Then** they are refused.

---

### User Story 4 - People are matched, created and given roles predictably (Priority: P2)

Each person in the export is matched to an existing account by email address. People without an account get one. Roles carry over from the source using a fixed table, never lowering a role someone already has in Zulip. People who were deactivated in Zulip stay deactivated.

**Why this priority**: Correct authorship and access depend on it, and it is where an import touches the organization's most sensitive state: who has an account and what they can do.

**Independent Test**: Import an export containing a person matching an active account, a person matching a deactivated account, a person with no account who is active in the source, a person with no account who is deactivated in the source, and a source administrator; verify the resulting accounts, statuses and roles.

**Acceptance Scenarios**:

1. **Given** a person in the export whose email matches (ignoring case) the real email address of a human account in the organization, **When** the import runs, **Then** their messages are attributed to that account, and the account keeps its Zulip name, avatar, time zone, settings and active/deactivated status.
2. **Given** a matched account that is deactivated in Zulip, **When** the import runs, **Then** it remains deactivated, is not subscribed to any channel, and its role is not changed, even if the person is active in the source.
3. **Given** a matched account that is active in Zulip and deactivated or deleted in the source, **When** the import runs, **Then** it remains active.
4. **Given** a person with no matching account, **When** the import runs, **Then** a new account is created with the source name, avatar and time zone, with no password, and no invitation or welcome email is sent; it is active if the person was active in the source and deactivated otherwise.
5. **Given** a new account, **When** its owner wants to sign in, **Then** they do so through the organization's existing sign-in methods, which prove control of the email address (single sign-on or password reset).
6. **Given** an active matched account and an approved preview that listed its role change, **When** the import runs, **Then** its role becomes the higher of its current role and the mapped source role; a role is never lowered.
7. **Given** a person whose email address the organization's rules would not allow to join (restricted or disallowed domains), **When** the import runs, **Then** their account is created deactivated so authorship is preserved without granting sign-in.
8. **Given** a person in the export whose email matches a bot or system account, **When** the import runs, **Then** they are not matched to it.

---

### User Story 5 - Channels merge by name and people keep the access they had (Priority: P2)

Source channels are matched to existing Zulip channels by name, ignoring case, so `#design` history lands in the existing `#design` instead of a duplicate. A merged channel keeps its Zulip settings. Unmatched channels are created with the source name, description and privacy. Current members of a source channel are subscribed to the Zulip channel it is imported into, within the limits the preview showed.

**Why this priority**: Design partners were unanimous that merged channels are what makes the history usable, and more than half the channels in partner exports match by name. It ranks below Stories 1–3 because an import with every channel newly created is still valuable.

**Independent Test**: Import an export with a public channel matching an existing public channel, an unmatched channel, and a channel matching an existing private channel; verify the merges, the created channel, subscriptions, and that no one gained access to the private channel beyond what was approved.

**Acceptance Scenarios**:

1. **Given** a public source channel whose name matches an existing public Zulip channel ignoring case, **When** the import runs, **Then** its messages are added to that channel, the channel's privacy, history visibility, permissions, folder and description are unchanged, and current source members are subscribed.
2. **Given** a source channel with no name match, **When** the import runs, **Then** a channel is created with the source channel's name, description and privacy, and its current source members are subscribed.
3. **Given** a person who had left a source channel, or whose account is deactivated, **When** the import runs, **Then** they are not subscribed.
4. **Given** a merge into an existing private channel that the import manager chose and, where required, an owner approved, **When** the import runs, **Then** only the people the preview listed as gaining access are subscribed.
5. **Given** a private source channel that was merged into an existing public channel only after the import manager explicitly chose that, **When** the import runs, **Then** the merge happens; if the conflict was resolved as "separate channel", a private channel with the chosen name is created instead.
6. **Given** a guest in the organization, **When** the import runs, **Then** they are subscribed only to channels the preview listed for them, and never gain access to channels by any other route.

---

### User Story 6 - Direct-message history comes along (Priority: P2)

Source direct messages and group direct messages are imported into the Zulip direct-message conversation between the same people. If those people already have a Zulip conversation, the imported messages join it, so each pair or group has one history.

**Why this priority**: DM history is the primary ask for at least one design partner and part of "people keep what they had", but it builds on the people matching in Story 4.

**Independent Test**: Import an export containing a 1:1 DM between two people who already have a Zulip DM conversation and a group DM among three people who do not; verify one merged conversation for the pair and a new conversation for the group, visible only to participants.

**Acceptance Scenarios**:

1. **Given** two people who have exchanged DMs in both the source and Zulip, **When** the import runs, **Then** both see a single conversation with imported and existing messages ordered by sent time.
2. **Given** a source group DM among people with no Zulip group conversation, **When** the import runs, **Then** a conversation among exactly the corresponding accounts contains the imported messages.
3. **Given** any imported DM, **When** anyone who was not a participant looks for it, **Then** they cannot see it, regardless of their role.

---

### User Story 7 - Files survive the source being shut down (Priority: P2)

Files attached to source messages are downloaded during the run and stored as Zulip uploads owned by the message's sender. The imported message links to the Zulip copy. A file that cannot be downloaded does not fail the run; its message keeps the original link and the file is listed in the completion summary.

**Why this priority**: Links to the source stop working when the contract ends, so files matter to every partner; but an import without files still delivers the message history.

**Independent Test**: Import an export whose messages reference a file on the source vendor's file host, a file on another public host, a file at an address inside the Zulip server's own network, and a file that returns an error; verify the first two are stored and linked, and the last two are left as links and listed, with nothing fetched from the internal address.

**Acceptance Scenarios**:

1. **Given** a message with a file hosted by the source vendor, **When** the import runs, **Then** the file is stored as an upload owned by the sender and the message links to the Zulip copy, with the same access rules as any other upload in that conversation.
2. **Given** a message with a file hosted on another publicly reachable host, **When** the import runs, **Then** the file is downloaded and stored the same way, and the request to that host carries no source credentials.
3. **Given** a file link that points at a loopback, link-local or private-network address, or a hostname that resolves to one, or that redirects to one, **When** the import runs, **Then** nothing is requested from that address unless the server's administrator has explicitly permitted that destination for History Import, and the file is treated as not downloadable.
4. **Given** a self-hosted server whose administrator has permitted a specific internal file host for History Import, **When** an import references files there, **Then** they are downloaded.
5. **Given** a file that fails to download after retries, exceeds the size the server accepts for uploads, or would exceed the organization's storage allowance, **When** the import runs, **Then** the run continues, the message keeps the original link, and the completion summary lists the file.

---

### User Story 8 - Large archives by link, scheduled runs, progress and completion (Priority: P3)

For archives too large to upload, the import manager provides an `https` link to the export on the customer's own storage. Zulip reads only what the preview needs from the link and fetches the full archive when the run starts. The import manager chooses to start as soon as approved or at a scheduled time, can change the schedule or replace an expiring link until the run starts, and follows progress by phase. On completion, the import manager and all owners receive a summary.

**Why this priority**: The largest customers need links and weekend scheduling, but the core import works end to end with uploads and immediate starts.

**Independent Test**: Create an import from an archive link with a scheduled start; replace the link with a fresh one for the same archive and verify preview, approval and schedule are kept; replace it with a link to a different archive and verify the import does not run without a new preview and approval; let a run complete and verify progress and the completion message.

**Acceptance Scenarios**:

1. **Given** an archive link, **When** the import is set up, **Then** the preview is built without Zulip keeping its own copy of the archive, and setup completes in minutes even for archives over 100 GB.
2. **Given** an archive link that is not `https`, or that points to or redirects to a destination History Import is not permitted to reach (see Story 7, scenario 3), **When** it is submitted or updated, **Then** it is rejected with a clear message and nothing is fetched from that destination.
3. **Given** an import that has not started running, **When** its creator (or an owner) updates the link to a fresh link for the same archive, **Then** the import keeps its preview, approval and schedule.
4. **Given** an approved import whose link is updated to an archive that is not the one that was previewed, **When** the run starts, **Then** the difference is detected, nothing is written, and the import returns for a new preview and approval.
5. **Given** an approved import with a scheduled start, **When** that time arrives, **Then** it runs with no further action; until then its creator can change the time and an owner can cancel it.
6. **Given** an import whose link has expired when the run starts, **When** the archive cannot be fetched, **Then** nothing is written, the import manager and owners are told, and the import can be given a fresh link and rescheduled without losing its approval.
7. **Given** a running import, **When** an import manager or owner views it, **Then** they see the current phase (downloading archive, converting, downloading files, writing) with counts.
8. **Given** a completed import, **When** it finishes, **Then** the import manager and all owners receive a Notification Bot direct message summarizing channels created and merged, accounts created and matched, roles changed, messages and files imported, and files that could not be downloaded.
9. **Given** a run that fails partway, **When** it is resumed, **Then** it continues from where it stopped without duplicating messages, accounts, channels or files, and the summary reflects what was written.

---

### Edge Cases

- **Same export imported twice** (for example, a retry after cancelling, or a university merging the same course workspace again): the preview warns when the archive matches one already imported into this organization. Duplicate detection of individual messages across separate imports is not provided in this version.
- **Two source channels whose names differ only by case**, or a source channel name that is not a valid Zulip channel name: the preview flags them and they are imported under an adjusted, unique name shown in the preview.
- **A source channel that matches a deactivated (archived) Zulip channel**: it is not merged; it is flagged as a naming conflict to resolve as "separate channel" or "exclude".
- **Two people in the export with the same email address**, or a person with no email address: the first is matched or created; others are created as deactivated accounts with placeholder addresses, as the existing import does, and counted in the preview.
- **The only source owner is someone the organization would not want as an owner**: the role change is listed in the preview; the import manager cannot edit individual roles in this version, so the remedy is for an owner to decline, or to change the role afterwards.
- **An owner is demoted or deactivated after approving**: the approval stands only if the approver is still an owner when the run is due; otherwise the import returns to awaiting approval.
- **The import manager who created the import leaves**: see Story 3, scenario 7. An owner can cancel the import.
- **Custom emoji in the export with the same name as an existing organization emoji**: Zulip's existing emoji is kept; imported messages using that name show Zulip's.
- **Archive contents designed to cause harm** (entries that would be written outside the working area, or that expand to an implausible size): the run fails cleanly without affecting the organization or the server.
- **The server is restarted or upgraded during a run**: the run resumes or is marked failed and resumable; it never restarts from the beginning in a way that duplicates content.
- **More imports are due than the server runs at once**: later ones wait in order, and their page shows they are queued.
- **A second import is submitted while one is running in the same organization**: it waits until the first finishes.
- **The organization lacks the licenses or plan allowance for the new active accounts**: the preview says so and the import cannot be submitted until that is resolved.
- **An imported message mentions people or groups**: the mention is rendered, but nobody is notified and it does not appear in *Mentions*.
- **Starred or pinned state in the export**: carried over only where the existing converters already support it.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and permissions

- **FR-001**: History Import MUST be available only on servers where the server administrator has enabled it; it is enabled by default on Zulip Cloud and off by default on self-hosted servers in this release. When it is off, it MUST be neither offered nor usable by any route.
- **FR-002**: Each organization MUST have a "Who can import history" permission, set to a group, defaulting to administrators, shown with the other organization permissions, and changeable only by organization owners. It MUST NOT be possible to grant it to guests or to everyone including guests.
- **FR-003**: Only import managers (members of that group) and organization owners MUST be able to see the Import history page or any import's details, and to start an import.
- **FR-004**: A non-owner import manager MUST be able to change (exclude channels, resolve conflicts, schedule, update link) only imports they created, and only until the run starts; owners MAY do so for any import.
- **FR-005**: Only organization owners MUST be able to approve or decline an import. Owners MUST be able to cancel any import until its run starts; a non-owner import manager MUST be able to cancel only their own import and only before it is approved.
- **FR-006**: Every History Import action MUST be checked against the acting person's current permissions at the time of the action, in the web app and in the API alike, and MUST be confined to the person's own organization.

#### Starting an import

- **FR-007**: An import manager MUST be able to start an import by choosing a source (Slack, Mattermost or Microsoft Teams) and supplying the credentials that source's existing converter requires (a Slack bot token; Microsoft Graph credentials for Teams; none for Mattermost).
- **FR-008**: The archive MUST be providable as an upload, limited to the server's configured size limit for web-uploaded imports, or as an `https` archive link to a file on the customer's own storage.
- **FR-009**: For archive links, the system MUST NOT keep its own copy of the archive while the import is being set up, previewed, approved or waiting for its start time; it reads only what the preview needs and fetches the full archive when the run starts.
- **FR-010**: Until the run starts, the import's creator or an owner MUST be able to replace the archive link with a fresh link for the same archive, keeping the preview, approval and schedule (subject to FR-026).
- **FR-011**: Source credentials and archive links MUST be treated as secrets: stored protected, never shown back to anyone after entry (including to the person who entered them and to other import managers), never written to logs, audit records or notifications, and credentials MUST be deleted as soon as the import completes, fails without being resumable, is declined or is cancelled.

#### Preview

- **FR-012**: After setup the system MUST build a preview in the background and notify the import manager when it is ready or has failed.
- **FR-013**: The preview MUST show: the number of channels to be created; each source channel to be merged into an existing channel; the number of people matched to existing accounts and the number of new accounts (active and deactivated); the estimated message count; the number of files to download; and the date range.
- **FR-014**: **(PRD addition)** The preview MUST individually list every account whose role would be raised and every new account that would receive a role above Member, with current and resulting roles.
- **FR-015**: **(PRD addition)** The preview MUST show, for each merge into an existing channel, how many people would be newly subscribed, and for any existing private channel, who they are.
- **FR-016**: The import manager MUST be able to exclude individual source channels before submitting; excluded channels, their messages and their files MUST be skipped entirely.
- **FR-017**: After submission, exclusions and conflict resolutions MUST NOT be changeable without returning the import to setup, which discards any approval.
- **FR-018**: The preview MUST NOT reveal anything about an existing channel the viewer cannot otherwise see beyond the fact that a channel of that name exists.

#### Approval and scheduling

- **FR-019**: When a non-owner submits an import, the system MUST send every active owner a Notification Bot direct message containing the preview summary (including counts of role changes, new accounts and channel access changes) and a link to the import's page, and the import MUST NOT run until an owner approves it.
- **FR-020**: Approving or declining MUST be an explicit action by a signed-in owner on the import's page; opening the link MUST NOT change the import.
- **FR-021**: An import submitted by an owner MUST be recorded as approved by that owner without a separate step.
- **FR-022**: The import manager MUST be able to choose "start as soon as approved" or a scheduled start time, and to change the time until the run starts.
- **FR-023**: An approved import MUST run at its scheduled time with no further action, provided that at that time the feature is enabled, the creator is still permitted to import history and the approver is still an owner; otherwise it MUST NOT start and owners MUST be told.
- **FR-024**: The system MUST record who created, submitted, approved, declined and cancelled each import and when.

#### Integrity between approval and run

- **FR-025**: **(PRD addition)** At preview time the system MUST record enough about the archive and the source's people list to recognise at run time whether they are the ones that were previewed.
- **FR-026**: **(PRD addition)** If at run time the archive or people list is not what was previewed, the run MUST write nothing to the organization and MUST return the import for a new preview and approval, notifying the import manager and owners.
- **FR-027**: **(PRD addition)** A run MUST NOT make any change in the categories the preview enumerates (accounts created, roles raised, people subscribed to existing channels, channels merged) beyond what the approved preview listed.

#### People

- **FR-028**: Each person in the export MUST be matched to an existing human account in the same organization whose real email address equals theirs ignoring case. Bots and system accounts MUST never be matched.
- **FR-029**: A matched account MUST keep its Zulip name, avatar, time zone and settings.
- **FR-030**: **(PRD deviation)** A matched account MUST keep its Zulip active/deactivated status. In particular, an account that is deactivated in Zulip MUST remain deactivated after an import, MUST NOT be subscribed to channels and MUST NOT have its role changed.
- **FR-031**: A person with no matching account MUST get a new account with the source's name, avatar and time zone, active if they were active in the source and deactivated if they were deactivated or deleted there.
- **FR-032**: New accounts MUST be created without a password and without any usable sign-in credential; signing in MUST require proving control of the email address through the organization's existing authentication methods. No invitation or welcome email is sent during the run.
- **FR-033**: **(PRD addition)** A person whose email address the organization's own rules would not permit to join MUST get a deactivated account. New active accounts MUST respect the organization's license and plan limits; if they cannot be accommodated the import MUST NOT be submittable.
- **FR-034**: Source roles MUST map to Zulip roles as follows: Slack Primary Owner, Workspace Owner and Org Owner → Owner; Slack Workspace Admin and Org Admin → Administrator; Slack Member → Member; Slack multi- or single-channel guest → Guest; Mattermost `system_admin` → Administrator; `team_admin` → Moderator; `system_user` → Member; `system_guest` → Guest; Teams owner → Administrator; Teams member → Member; Teams guest → Guest.
- **FR-035**: For an active matched account, the role MUST become the higher of its current Zulip role and the mapped source role, and MUST never be lowered. Role changes MUST produce the same records and notifications to other clients as a role change made by an administrator.

#### Channels and subscriptions

- **FR-036**: Every source channel that is not excluded MUST be imported into a Zulip channel.
- **FR-037**: A source channel MUST be matched to an existing, non-archived Zulip channel whose name equals its name ignoring case. A merged channel MUST keep its existing privacy, history visibility, permissions, folder and description.
- **FR-038**: An unmatched source channel MUST be created with the source channel's name, description and privacy.
- **FR-039**: **(PRD deviation)** When a name match would join channels of different privacy, or involves a private channel on either side, the merge MUST NOT happen automatically. The import manager MUST resolve it before submitting as: merge (with the access consequences shown and included in what owners approve), import as a separate channel under a different name, or exclude.
- **FR-040**: Current members of a source channel who map to active accounts MUST be subscribed to the Zulip channel it is imported into. People who had left the source channel MUST NOT be subscribed.
- **FR-041**: **(PRD deviation)** Subscribing people to an existing private channel through an import MUST be limited to the people the approved preview listed. A merge that would subscribe the import's own creator to a private channel they cannot currently read MUST always be approved by an owner other than the creator, even when the creator is an owner.
- **FR-042**: Subscriptions added by an import MUST NOT send "you were subscribed" notifications.

#### Messages and direct messages

- **FR-043**: Threads and reply chains MUST become topics by the same rules as the existing converters; messages outside a thread MUST go to the topic `imported from <source>` in their channel.
- **FR-044**: Source direct messages and group direct messages MUST be imported into the Zulip direct-message conversation among the corresponding accounts, joining an existing conversation among those same people when there is one. Imported direct messages MUST be visible only to their participants.
- **FR-045**: Each imported message MUST be attributed to the account its source author maps to and MUST keep its original sent time, and MUST be ordered by sent time among existing messages in the same conversation.
- **FR-046**: Imported messages MUST NOT cause emails, push notifications, unread counts or *Mentions* entries, and MUST NOT have edit history.
- **FR-047**: Imported messages MUST be displayed exactly like other messages, with no "imported" label.
- **FR-048**: **(PRD addition)** The system MUST keep a durable record, available to administrators, of which messages and files each import added, without marking the messages visibly.
- **FR-049**: Reactions, custom emoji used in imported messages, and pinned or starred state MUST carry over where the existing converters support them. Where an imported custom emoji has the same name as an existing organization emoji, the existing one MUST be kept.
- **FR-050**: Imported content MUST be treated as untrusted input and rendered and sanitized by the same rules as messages sent by users.

#### Files and outbound requests

- **FR-051**: Files attached to source messages MUST be downloaded during the run and stored as Zulip uploads owned by the message's sender, with the imported message linking to the Zulip copy, and with access governed by the same rules as any other upload.
- **FR-052**: Files MUST be downloaded from the hosts the export references, not only from the source vendor's own file host, subject to FR-053 to FR-056.
- **FR-053**: **(PRD deviation)** Every outbound request History Import makes on the basis of user-supplied or archive-supplied addresses (archive links, during preview and run, and file downloads) MUST be subject to the same protection against reaching internal destinations that applies to the server's other user-influenced outbound requests: loopback, link-local, private-network and other non-public addresses MUST be refused, judged on the address actually connected to, and re-checked on every redirect.
- **FR-054**: **(PRD deviation)** A server administrator MUST be able to permit specific internal hosts or networks as History Import destinations through server configuration, so that self-hosted organizations can import from file stores on their own network. No such exception MUST be configurable by organization owners or import managers, and none applies on Zulip Cloud.
- **FR-055**: **(PRD deviation)** Source credentials MUST be sent only to the source vendor's own service hosts (Slack's for a Slack bot token; Microsoft's for Graph credentials). They MUST NOT be sent to any other host named in an export, and MUST NOT follow a redirect to a different host.
- **FR-056**: Only `https` archive links MUST be accepted. File downloads MUST be limited to web addresses (`http` or `https`).
- **FR-057**: A file that cannot be downloaded after retries, that History Import is not permitted to reach, that exceeds the server's per-file upload limit, or that would exceed the organization's storage allowance MUST NOT fail the run; its message MUST keep the original link and the file MUST be listed in the completion summary.
- **FR-058**: **(PRD addition)** Archives MUST be treated as untrusted: unpacking MUST NOT write outside the import's working area, and the server administrator MUST be able to bound the space a single import may use, with the import failing cleanly when the bound is exceeded.

#### Progress, completion, failure

- **FR-059**: The Import history page MUST list past and in-progress imports with status, who started and who approved each, and scheduled time, following the layout of the existing Export organization page.
- **FR-060**: A running import MUST show progress by phase (downloading archive, converting, downloading files, writing) with counts.
- **FR-061**: On completion the import manager and all active owners MUST receive a Notification Bot direct message with the summary: channels created and merged, accounts created and matched, roles changed, people given access to existing private channels, messages and files imported, and files that could not be downloaded.
- **FR-062**: A failed run MUST be resumable without duplicating anything already written, and MUST report what was and was not written. Changes already written by a failed or interrupted run MUST leave the organization in a consistent, usable state.
- **FR-063**: An import MUST be processed while the organization stays fully usable, with no downtime.
- **FR-064**: A server MUST limit how many imports run at once and MUST run at most one import per organization at a time; others wait in order.

#### Audit, logging and documentation

- **FR-065**: The organization's audit log MUST record each import being created, submitted, approved or declined (with the approver), started, completed, failed and cancelled, with the import's identity and summary counts.
- **FR-066**: **(PRD addition)** Changes made by a run (accounts created, roles changed, subscriptions added, channels created) MUST be attributable in the audit log to the import, its creator and its approver, not recorded as anonymous system changes.
- **FR-067**: Operational logs MUST record phase timings, converter warnings and per-file download failures. Logged and displayed addresses MUST omit query strings and any embedded credentials.
- **FR-068**: The help center MUST gain an article "Import history into an existing organization", and the existing import articles MUST link to it in place of advising customers to ask support to delete their organization.
- **FR-069**: The existing new-organization import flows MUST behave exactly as before.

### Key Entities *(include if feature involves data)*

- **History import**: One attempt to bring a source workspace's history into one organization. Has a source (Slack, Mattermost, Teams), who created it, how the archive is provided (upload or link), protected source credentials, the excluded channels and conflict resolutions, the preview, a record of the archive and people list the preview was built from, a status (setup, previewing, awaiting approval, approved, running, completed, failed, cancelled, declined), who approved it and when, the scheduled start, progress, completion time and summary.
- **Preview**: What the import will do, as shown to the import manager and approved by an owner: channels created and merged, conflicts and their resolutions, people matched and created, role changes, channel access changes, volume estimates and date range. It is the boundary of what the run may change.
- **Completion summary**: What the run actually did, including files that could not be downloaded.
- **Import provenance**: The record tying each imported message, file, account and channel to the import that created it.
- **"Who can import history" permission**: The organization's group-based setting naming its import managers.
- **Existing entities touched**: accounts (created; roles raised), channels (created; merged into), subscriptions (added), messages, direct-message conversations, uploads, reactions, custom emoji, audit log entries.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization with existing history can complete an import without creating a new organization, without any period in which members cannot use Zulip, and without contacting support.
- **SC-002**: 70% of "import into an existing organization" support tickets are deflected within 60 days of launch.
- **SC-003**: Median time from starting a run to completion is under 4 hours for a workspace of one million messages.
- **SC-004**: At least 20 Zulip Cloud organizations complete a History Import in the first 30 days after general availability.
- **SC-005**: Fewer than 5% of runs fail after approval.
- **SC-006**: The preview for a typical export is ready within two minutes of setup, and setup with a link to an archive over 100 GB takes minutes, not hours.
- **SC-007**: In testing with sample exports from each source, 100% of imported messages have the correct author, sent time and conversation, and zero notifications (email, push, unread, mention) are generated by imported messages.
- **SC-008**: In every tested import, the accounts created, roles raised and people given access to existing channels are exactly those listed in the approved preview; zero unlisted changes.
- **SC-009**: Zero accounts that were deactivated in Zulip before an import are active after it.
- **SC-010**: In testing, zero requests reach a loopback, link-local or private-network destination that the server administrator has not explicitly permitted, across archive links and file links, including via redirects and name resolution; and zero requests to hosts other than the source vendor's carry source credentials.
- **SC-011**: After an import, 100% of successfully downloaded files open from their Zulip links with the source workspace unreachable, and every file that could not be downloaded is named in the completion summary.
- **SC-012**: A pilot import that references files on a customer's internal file store succeeds on a self-hosted server once that store has been permitted by the server administrator.

## Assumptions

### Decisions that differ from the PRD

These resolve places where the PRD, taken literally, conflicts with its own goals or would create a security exposure. Nobody was available to confirm them, so each is the more conservative reading and should be confirmed by the PM and engineering lead before planning is finalised.

1. **Outbound requests keep the server's internal-network protection (FR-053, FR-054).** PRD §7.3 has History Import connect to archive links and file hosts directly, outside the protection applied to other outbound requests, because partners' file stores are on internal networks. Addresses come from the import manager and from the export itself, and fetched files become uploads the import manager can read; on Zulip Cloud, anyone can create an organization and be its owner. Unrestricted, that lets any user make the server fetch from its own internal network and read the result. This spec instead keeps the protection by default and lets a self-hosted server administrator permit named internal hosts or networks. That covers Northwind and Kestrel (both self-hosted, both with identifiable file hosts). Halden & Rowe is on Cloud; its files are assumed to be on publicly reachable hosts, which needs confirming.
2. **Source credentials go only to the source vendor (FR-055).** PRD FR-24 and FR-25 together would send the Slack bot token or Graph credentials to whatever host an export names. Files on other hosts are requested without credentials; if such a host requires authentication, the file is reported as not downloadable (FR-057). Whether partners' own-domain file stores need authentication is unverified.
3. **An import never changes whether an existing account is active (FR-030).** PRD FR-11 and §8.2 apply "active in the source → active account" to matched accounts, which would reactivate people offboarded in Zulip and contradicts goal G4. The reverse case (deactivating an active Zulip account because the person is deactivated in the source) is also not done: pilot users have often already been removed from the old tool.
4. **Merges involving private channels need an explicit decision and are bounded by the preview (FR-039, FR-041).** PRD FR-16 and FR-17 merge by name alone and subscribe all source members. A name coincidence would then give source members access to an existing private channel's history, or publish a private source channel's history into a public channel, and an import manager could gain access to a private channel by importing a channel of the same name. Public-to-public merges remain automatic, which is the bulk of the partner cases.
5. **Role changes and new privileged accounts are listed individually and approved (FR-014, FR-027).** PRD FR-13 raises roles from export data, up to organization owner, while the PRD's preview shows only counts of people. Export data is not verified by Zulip, so without this an import manager could make themselves or a new address an owner through an import. The role mapping itself is unchanged.
6. **What runs must be what was approved (FR-025 to FR-027).** PRD FR-4 lets the link be replaced after approval while keeping the approval, and a link's contents can change without the link changing. The import therefore checks at run time that the archive and people list are the ones previewed.
7. **Imports are traceable without a visible label (FR-048, FR-066).** The PRD removes the "Imported" label and adds no per-message fields, and applies changes as system actions with no acting user. Because imported messages are attributed to real accounts at past dates and are indistinguishable on screen, administrators need a record of what each import added and on whose authority. How this is stored is a planning decision; if it requires per-message data, that departs from PRD §8.1.
8. **Archive links and file addresses are not logged or shown in full (FR-011, FR-067).** PRD §12 logs failing file URLs; pre-signed addresses grant access to the data they name, so query strings are omitted.
9. **Archive links are bounded by a server-configurable space limit (FR-058).** The PRD exempts links from the upload size cap; this keeps that exemption but lets the server administrator set a separate bound.

### Other assumptions

- PRD open questions are resolved as: no "dry run" in this version; on an emoji name clash Zulip's existing emoji is kept; the completion message goes only to the import manager and owners, who can post their own announcement; Rocket.Chat is out of scope.
- Out of scope, per the PRD: ongoing sync with the source; Slack apps, workflows and Huddles recordings; Mattermost plugin data; rolling back a completed import (moderators use existing deletion tools; FR-048 makes a later rollback possible); changes to the new-organization import.
- "Owners" and notification recipients mean active human owners of the organization.
- The "Who can import history" permission follows the conventions of the organization's other group-based permissions, and membership in the group is evaluated when an action is taken, not when the import was created.
- An approval does not expire by time alone; it lapses under the conditions in FR-017, FR-023 and FR-026, or if the approver is no longer an owner when the run is due.
- A merge into a private channel that would subscribe the import's creator requires a second owner (FR-041) even when the creator is an owner; an organization with a single owner resolves such a channel as "separate channel" or "exclude".
- Files imported count toward the organization's storage allowance like any other upload.
- Individual people cannot be excluded or have their mapped role edited in the preview in this version; channel exclusion and conflict resolution are the only adjustments.
- Message-level de-duplication across separate imports is not provided; re-importing the same archive is warned about, not prevented.
- The existing converters for Slack, Mattermost and Microsoft Teams define which content types (threads, reactions, emoji, pinned or starred state, attachments) are understood; this feature does not extend them beyond downloading files from additional hosts.
- Concurrency and retry figures from the PRD (two imports at once per server, eight file downloads in parallel, three retries, 120-second per-file timeout, 5,000-message write batches) are starting defaults for planning, not user-visible commitments.
- During the design-partner phase on Zulip Cloud the feature is offered only to selected organizations; this uses whatever per-organization availability control planning selects and is invisible to other organizations.
- On mobile, owners approve by opening the link from the Notification Bot message in a browser; no mobile-app work is included.
- The project constitution is still an unfilled template, so no constitution principles were applied; the repository's contribution guidelines govern planning and implementation.
