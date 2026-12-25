# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization" (PRD last updated 2026-12-04, approved for build; target Zulip Cloud 2027-03-16 and Zulip Server 13.0)

## Overview

Today every Zulip data import creates a new organization, and the help center tells customers who already have one to ask support to delete it first. Teams that piloted Zulip alongside Slack, Mattermost or Microsoft Teams therefore have to choose between their Zulip history and their legacy history.

History Import lets an organization that is already using Zulip bring the channels, direct messages, people and files of the workspace it is leaving into the organization it already has, as a one-time import, with no new organization, no downtime and no support ticket.

Goals carried from the PRD:

- **G1** Import into the organization you already have, on Zulip Cloud and self-hosted servers.
- **G2** Imported history reads as if it had always been in Zulip.
- **G3** People keep access to the conversations they were part of, and people who looked after the old workspace can look after the same things in Zulip.
- **G4** People who have been deactivated in Zulip stay deactivated after an import.
- **G5** Owners see what an import will do before it happens, and approve imports they didn't start themselves.

Requirement numbers in this document (FR-0xx) are this specification's own. Where a requirement comes from a numbered PRD requirement, the PRD number is given in parentheses as "PRD FR-n".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set up an import and review its preview (Priority: P1)

An import manager (an owner, or anyone in the organization's **Who can import history** group) opens **Organization settings → Import history**, starts an import, picks the source (Slack, Mattermost or Microsoft Teams), enters the credentials that source needs, and provides the export archive either as an upload or as an `https` link to the file on the organization's own storage. Within a couple of minutes they are notified that a preview is ready. The preview tells them exactly what the import will do to the organization: which channels will be created and which merged, which people match existing accounts and which accounts will be created, whose role will change, who will gain access to existing channels, and how much history and how many files are involved. They can exclude individual channels before submitting.

**Why this priority**: Nothing else can happen without setup, and the preview is the basis of every later decision (exclusion, approval, scheduling). It is also independently valuable: it tells an organization what a migration would involve before anything is changed.

**Independent Test**: Create an import from a sample export of each source, wait for the preview, and compare the preview's channel, people, role, access and volume figures against the known contents of the export and the organization. Nothing in the organization changes.

**Acceptance Scenarios**:

1. **Given** a member of the Who can import history group, **When** they start an import with a Slack export upload and a valid bot token, **Then** the import appears in the Import history list and a preview becomes available without any change to the organization's channels, accounts or messages.
2. **Given** an import set up with an archive link to a very large export, **When** the preview is built, **Then** setup completes in minutes, and the archive is not copied into Zulip's storage.
3. **Given** an export with a channel named `Design` and an existing Zulip channel `design`, **When** the preview is shown, **Then** it lists "`#Design` → existing channel `#design`" as a merge, together with the privacy of both channels and how many people would newly gain access to the existing channel.
4. **Given** an export in which a person's email matches an existing account and their source role maps to a higher Zulip role, **When** the preview is shown, **Then** that person is listed by name with their current and resulting role.
5. **Given** a ready preview, **When** the import manager excludes three channels, **Then** the preview's totals update and those channels are not imported by the run.
6. **Given** a user who is neither an owner nor in the Who can import history group, **When** they try to open the Import history page or call any History Import action, **Then** they are refused and learn nothing about existing imports.
7. **Given** an archive link that is not `https`, or that points at an address the server is not permitted to contact, **When** the import manager submits the setup form, **Then** it is rejected with an explanation and nothing is fetched.

---

### User Story 2 - Owner approval and scheduling (Priority: P1)

The import manager chooses whether the run starts as soon as it is approved or at a scheduled time, and submits the import. If they are not an owner, every owner receives a Notification Bot direct message with the preview summary and a link to the import's page, where an owner can approve or decline. Once approved, the import runs at its scheduled time with nobody needing to be online. What runs is what was approved: if the archive or the organization has changed so that the run would do more than the approved preview showed, the run stops and asks for approval again.

**Why this priority**: The run rewrites who has which role, who can see which channel and who is recorded as having said what. Owner control (G5) is the safeguard that makes it acceptable to delegate imports to administrators or a migration team, so no run can ship without it.

**Independent Test**: Submit an import as a non-owner import manager and verify that it does not run until an owner approves, that a decline prevents it permanently, and that an owner-started import proceeds without a separate approval.

**Acceptance Scenarios**:

1. **Given** a non-owner import manager with a ready preview, **When** they submit, **Then** every active owner receives a Notification Bot direct message with the preview summary and a link, and the import waits for approval.
2. **Given** an import awaiting approval, **When** an owner opens the link, **Then** they see the full preview, including role changes and access changes, and Approve and Decline buttons; opening the link does not by itself approve anything.
3. **Given** an import awaiting approval, **When** an import manager who is not an owner tries to approve it, **Then** they are refused.
4. **Given** an import started by an owner, **When** the owner submits it, **Then** it is recorded as approved by that owner and no approval request is sent.
5. **Given** an approved import scheduled for a weekend, **When** the scheduled time arrives, **Then** the run starts without further action.
6. **Given** an approved import that has not started, **When** the import manager changes the scheduled time, **Then** the approval is kept and the run starts at the new time.
7. **Given** an approved import that has not started, **When** an owner cancels it, **Then** it never runs and the import manager is notified.
8. **Given** an import awaiting approval, **When** an owner declines it, **Then** it never runs, the import manager is notified, and the stored source credentials are deleted.
9. **Given** an approved import whose archive now yields a different plan from the approved preview (for example an additional role elevation, an additional merge into an existing channel, or additional matched people), **When** the run starts, **Then** nothing is written to the organization, the import returns to awaiting approval with an updated preview, and the owners and the import manager are notified.

---

### User Story 3 - The run brings history into the right places (Priority: P1)

When the run completes, members find their old conversations in Zulip: channel history in the matching Zulip channel (existing or newly created), threads as topics, direct messages in the conversation between the same people, each message from the right person at the time it was originally sent, with files, reactions and custom emoji. Nobody is notified about imported messages.

**Why this priority**: This is the product. Setup, preview and approval exist to make this step safe.

**Independent Test**: Run an approved import of a small export of each source into an organization that already has channels, accounts and messages, and verify channel placement, authorship, timestamps, ordering, topics, direct messages, reactions and the absence of notifications.

**Acceptance Scenarios**:

1. **Given** an approved import, **When** the run completes, **Then** every source channel that was not excluded has its messages in a Zulip channel: an existing one where the name matches ignoring case, otherwise a new one with the source channel's name, description and privacy.
2. **Given** a merged channel, **When** the run completes, **Then** the existing channel's privacy, history visibility, permissions, folder and description are unchanged.
3. **Given** a source thread, **When** it is imported, **Then** it becomes a topic following the existing converters' thread rules; messages outside any thread are in the topic `imported from <source>` of their channel.
4. **Given** two people who already have a Zulip direct-message conversation and also a source direct-message conversation, **When** the run completes, **Then** there is one conversation containing both histories.
5. **Given** imported messages older than existing Zulip messages in the same channel and topic or direct-message conversation, **When** a member reads that conversation, **Then** messages appear in order of the time they were originally sent, with imported messages before or between existing ones.
6. **Given** imported messages that mention people, **When** the run completes, **Then** nobody receives an email or push notification, nobody's unread counts change, and the messages do not appear in anyone's Mentions view.
7. **Given** a completed import, **When** a member views an imported message, **Then** it is displayed like any other message with no "imported" label and no edit history.
8. **Given** a source message with reactions, custom emoji or pinned/starred state that the existing converter for that source supports, **When** it is imported, **Then** these carry over.
9. **Given** a run that fails part-way, **When** the import manager and owners look at the import, **Then** it is marked failed with a summary of what was and was not written, they are notified, and the organization remains fully usable.

---

### User Story 4 - People, roles and access carry over safely (Priority: P1)

People in the export are matched to existing accounts by email. People with no account get one, without a password and without an invitation email. Roles from the source carry over, never lowering a role someone already has in Zulip. Members of a source channel are subscribed to the Zulip channel it lands in. None of this undoes offboarding, and none of it happens without having been shown in the approved preview.

**Why this priority**: Without the people mapping, messages cannot be attributed and nobody keeps their access (G3). It is the part of the import with the most potential for harm (account creation, role elevation, access to private channels), so it must be specified together with its limits.

**Independent Test**: Import an export containing matched people, new people, people with higher and lower source roles, people deactivated in the source, and people deactivated in Zulip, and verify the resulting accounts, roles, activation status and subscriptions against the approved preview.

**Acceptance Scenarios**:

1. **Given** an export person whose email matches an existing human account's real email address in a different letter case, **When** the run completes, **Then** their messages are attributed to that account and no new account is created.
2. **Given** a matched account, **When** the run completes, **Then** its name, avatar, time zone and settings are unchanged.
3. **Given** a matched active account that is a Member in Zulip and whose source role maps to Administrator, **When** the run completes after an approval whose preview listed this change, **Then** the account is an Administrator and the change is recorded in the audit log as made by this import, with the import manager and the approver.
4. **Given** a matched account that is an Administrator in Zulip and whose source role maps to Member, **When** the run completes, **Then** the account is still an Administrator.
5. **Given** a matched account that is deactivated in Zulip and active in the source, **When** the run completes, **Then** the account is still deactivated, its role is unchanged, it has no new channel subscriptions, and its source messages are imported under its name.
6. **Given** a matched account that is active in Zulip and deactivated or deleted in the source, **When** the run completes, **Then** the account is still active.
7. **Given** an export person with no matching account who is active in the source, **When** the run completes, **Then** an active account exists with the source name, avatar, time zone and mapped role, with no password, and no invitation email was sent.
8. **Given** an export person with no matching account who is deactivated or deleted in the source, **When** the run completes, **Then** a deactivated account exists and its messages are attributed to it.
9. **Given** a source channel with current members and people who have left, **When** the run completes, **Then** current members with active accounts are subscribed to the Zulip channel and people who had left are not.
10. **Given** a merge that would give people access to an existing private channel they cannot see today, **When** the preview is shown and the approval is requested, **Then** that merge is highlighted with the number of people gaining access, and the run only subscribes them if an owner approved the preview with that merge in it.

---

### User Story 5 - Files stay reachable after the source is shut down (Priority: P2)

Files attached to source messages are downloaded during the run and stored as Zulip uploads owned by the message's sender, and the imported message links to the Zulip copy. Files are fetched from wherever the export references them, including file stores on the customer's own domains, within the limits the server administrator allows. A file that cannot be downloaded does not fail the run.

**Why this priority**: Links in imported messages stop working when the source workspace is shut down, which is the event most partners are migrating ahead of. Message history without files is still useful, so this ranks below the core run.

**Independent Test**: Import an export whose messages reference files on the source's own file host, on a customer-controlled public host, on an unreachable host and on a host the server is not permitted to contact, and verify which files became Zulip uploads, which messages kept their original link, and what the completion summary lists.

**Acceptance Scenarios**:

1. **Given** a source message with an attached file that can be downloaded, **When** the run completes, **Then** the file is a Zulip upload owned by the message's sender, the message links to it, and it is visible to exactly the people who can see the message.
2. **Given** a Slack import, **When** files hosted by Slack are requested, **Then** the request carries the bot token; **When** a file referenced on any other host is requested, **Then** the request carries no Slack token.
3. **Given** a file on a customer-controlled host that the server is permitted to contact, **When** the run completes, **Then** the file is stored in Zulip rather than left as an external link.
4. **Given** a file that still fails after the retries, **When** the run completes, **Then** the run has not failed, the message keeps its original link, and the completion summary lists the file.
5. **Given** a file reference that points at an address the server is not permitted to contact (for example the server's own machine or its hosting provider's internal services), **When** the run processes it, **Then** no request is made to that address, the message keeps its original link, and the file is listed as not downloaded.

---

### User Story 6 - Follow progress and get a completion summary (Priority: P2)

The Import history page lists past and in-progress imports with status, who started them, who approved them and the scheduled time. A running import shows its progress by phase with counts. On completion, the import manager and all owners get a Notification Bot direct message with the summary.

**Why this priority**: Runs take hours and usually happen with nobody watching. Progress and the summary are how the organization learns the outcome, but the import is still useful without polished progress reporting.

**Independent Test**: Start a run and observe the phases and counts on the import's page, then verify the completion message's recipients and figures against the organization's state.

**Acceptance Scenarios**:

1. **Given** a running import, **When** an import manager or owner opens its page, **Then** they see the current phase (downloading archive, converting, downloading files, writing) with counts.
2. **Given** a completed import, **When** the run finishes, **Then** the import manager and every owner receive a Notification Bot direct message listing channels created and merged, accounts created and matched, role changes applied, messages and files imported, and files that could not be downloaded.
3. **Given** several imports in the organization, **When** an import manager opens the Import history page, **Then** they see a table of imports with status, started by, approved by and scheduled time, laid out like the Export organization page.
4. **Given** any import, **When** anyone views it, **Then** the source credentials are never displayed.

---

### User Story 7 - Replace an expired archive link (Priority: P2)

Pre-signed links expire, often before a weekend run. On an import that has not started, the import manager can use **Update link** to paste a fresh link for the same archive. The import keeps its preview, approval and schedule, provided the new link really is the same archive.

**Why this priority**: Two of six pilot runs failed on expired links. It is needed for large scheduled imports but not for uploads or prompt runs.

**Independent Test**: Approve a link-based import, update the link to a fresh link to the same file and verify the approval is kept; update it to a link to a different file and verify the approval is not carried over.

**Acceptance Scenarios**:

1. **Given** an approved link import that has not started, **When** the import manager updates the link to a new link to the same archive, **Then** the preview, approval and schedule are kept and the run uses the new link.
2. **Given** an approved link import, **When** the link is updated to an archive that differs from the one previewed, **Then** the approval does not carry over: a new preview is built and owner approval is required again.
3. **Given** an import that is running or finished, **When** someone tries to update its link, **Then** the change is refused.
4. **Given** an approved import whose link has expired when the run starts, **When** the archive cannot be fetched, **Then** the import manager and owners are notified, nothing is written, and the import can be given a fresh link and rescheduled without a new approval if the archive is unchanged.

---

### User Story 8 - Control who can import and whether the feature is available (Priority: P3)

Owners choose who can import history through a **Who can import history** setting in Organization permissions, which defaults to Administrators. Server administrators decide whether History Import is available on their server.

**Why this priority**: The default (Administrators, plus owner approval) is workable for most organizations, so customizing it is a refinement.

**Independent Test**: Change the setting to a custom group and verify that its members, and only they and owners, can start imports; turn the server setting off and verify the feature disappears.

**Acceptance Scenarios**:

1. **Given** an owner, **When** they set Who can import history to a "Migration team" group, **Then** members of that group can start imports and administrators who are not in it cannot.
2. **Given** an administrator who is not an owner, **When** they try to change Who can import history, **Then** they are refused.
3. **Given** a server where History Import is not enabled, **When** any user looks at Organization settings, **Then** the Import history page and the Who can import history setting are not offered, and History Import actions are refused.

---

### Edge Cases

- **Archive changes between preview and run.** An archive link is fetched twice (preview and run) from a location Zulip does not control, so its contents can differ. The run compares against the approved plan and does not exceed it (FR-021).
- **Link expired at run time.** See User Story 7, scenario 4.
- **Link redirects.** A link that redirects to a non-`https` location, or to an address the server is not permitted to contact, is treated as not permitted.
- **Malformed or hostile archive.** Archives with entries that would unpack outside the working area, that expand to an implausible size, or that are not a valid export of the selected source are rejected with an explanation; the run needs enough free working space and fails cleanly before writing if it does not have it.
- **Export person without an email, or two export people with the same email.** A person without an email cannot be matched; they are handled as the existing converter for that source handles them and are counted separately in the preview. Duplicate emails are attributed to one account.
- **Email matches a bot or system account.** Only human accounts are matched; an export person whose email belongs to a bot or system account is listed in the preview as a conflict, and the import cannot be submitted until the conflict is resolved (for example by excluding the channels that person wrote in).
- **New account's email would not be allowed to join.** If the organization restricts which email addresses may join, people who would get new accounts outside those restrictions are listed in the preview so the approver sees them.
- **Not enough licenses.** On plans with a fixed number of licenses, an import that would create more active accounts than there are licenses cannot be submitted, and the preview says so.
- **Source role maps to Organization owner.** Shown individually in the preview like any elevation; applied only after owner approval.
- **Import manager loses their permission, or is deactivated, before the run.** An import that has not started is cancelled and owners are notified.
- **Approver is no longer an owner at run time.** The approval stands; it was valid when given.
- **Source channel name matches an archived Zulip channel.** The preview flags it; the channel is not imported unless the Zulip channel is unarchived before submission.
- **Source channel name is not valid as a Zulip channel name**, or two source channels have names that differ only by case. The existing converter's naming rules apply; channels that collide after normalization are imported into the same Zulip channel and the preview shows this.
- **Privacy differs between a source channel and the existing channel it merges into.** The existing channel's privacy wins (PRD FR-16). The preview highlights both directions: private source history that would become visible to more people, and people who would gain access to an existing private channel.
- **Guests.** A person whose resulting role is Guest is subscribed only to the channels they were a member of in the source.
- **Direct messages involving a person deactivated in Zulip.** Imported as history; the deactivated account gains nothing else.
- **Custom emoji with the same name as an existing custom emoji.** The organization's existing emoji is kept.
- **Same archive imported twice.** The preview warns when an archive matching a previously completed import in the organization is submitted; it does not block (a university merges a different workspace each semester, but re-importing the same one would duplicate messages).
- **Two imports at once.** An organization has at most one import between submission and completion at a time; the server runs a limited number of imports at once and others wait in turn, shown as waiting.
- **Files larger than the server's upload limit, or beyond the organization's storage quota.** Treated like a file that could not be downloaded: original link kept, listed in the summary.
- **An owner starts an import in an organization with other owners.** No separate approval is needed; other owners still receive the completion summary.
- **Messages already in the organization are being sent during the run.** The organization stays usable; live messages are unaffected.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and permissions

- **FR-001**: Server administrators MUST be able to enable or disable History Import for their server. It is enabled by default on Zulip Cloud and disabled by default on self-hosted servers until 13.1. During the design-partner phase on Zulip Cloud it MUST be possible to enable it for individual organizations only.
- **FR-002**: Each organization MUST have a **Who can import history** permission, set to a group, defaulting to Administrators, shown in Organization permissions and changeable only by owners. People in that group, and owners, are import managers.
- **FR-003**: Only import managers MUST be able to see the Import history page, list imports, and start an import. A non-owner import manager MUST be able to change (exclude channels, schedule, update link) only imports they created, until the run starts, and cancel only imports they created, before approval. Owners MUST be able to do these things for any import, and cancel any import until its run starts.
- **FR-004**: Only owners MUST be able to approve or decline an import. Every permission MUST be checked at the time of each action, including when the action is reached from a notification link, and everyone else MUST be refused without learning whether an import exists.
- **FR-005**: When a run is due to start, the system MUST confirm that the import manager who created it is still active and still an import manager; otherwise the import MUST be cancelled and the owners notified.

#### Setting up an import (PRD FR-1 to FR-4)

- **FR-006**: An import manager MUST be able to start an import by choosing a source (Slack, Mattermost or Microsoft Teams) and providing the credentials that source's existing import already requires: a Slack bot token, Microsoft Graph credentials for Teams, none for Mattermost.
- **FR-007**: The archive MUST be providable as an upload, up to the server's existing web import size limit, or as an `https` archive link to the export file on the customer's storage. Archive links are not subject to the upload size limit.
- **FR-008**: For archive links, the system MUST NOT copy the archive into its own storage during setup; the preview reads only the archive's listing and the small metadata entries it needs, and the run fetches the archive again when it starts.
- **FR-009**: On an import that has not started running, the import manager MUST be able to replace the archive link. The preview, approval and schedule are kept only if the new link is verified to be the same archive that was previewed; otherwise the import MUST go back through preview and, where it applies, approval.
- **FR-010**: Source credentials MUST be stored protected, MUST never be shown again or included in any list, status, notification, log or audit entry, and MUST be deleted as soon as the import is completed, failed, cancelled or declined.

#### Preview (PRD FR-5 to FR-7)

- **FR-011**: After setup, the system MUST build a preview in the background without changing the organization, and notify the import manager when it is ready or when it could not be built, with the reason.
- **FR-012**: The preview MUST show channels: how many will be created, and each source channel that will be merged into an existing channel (as "`#design` → existing channel `#design`"), with the privacy of each side.
- **FR-013**: The preview MUST show people: how many, and which, export people match an existing account, and how many new accounts will be created, including how many will be created deactivated.
- **FR-014**: The preview MUST list individually every existing account whose role would be raised, with current and resulting role, and every new account that would be created with a role above Member.
- **FR-015**: The preview MUST show access changes: for each merge, how many people would be newly subscribed to the existing channel, highlighting merges that give people access to an existing private channel and merges that place private source history in a channel more people can see.
- **FR-016**: The preview MUST show volume: estimated message count, number of files to download, and the date range of the history.
- **FR-017**: The import manager MUST be able to exclude individual channels before submitting. Excluded channels are skipped entirely: no channel is created or merged, no messages or files are imported and nobody is subscribed on their account.

#### Approval and scheduling (PRD FR-8 to FR-10)

- **FR-018**: The import manager MUST choose between starting as soon as approved and a scheduled start time, and MUST be able to change that choice until the run starts without losing an approval.
- **FR-019**: When an import manager who is not an owner submits an import, every owner MUST receive a Notification Bot direct message with the preview summary and a link to the import's page, where owners can approve or decline. Following the link MUST NOT by itself approve or decline. The link MUST work from mobile by opening in the browser.
- **FR-020**: An import submitted by an owner MUST be treated as approved by that owner. No import MUST ever run without an approval recorded against a specific owner.
- **FR-021**: A run MUST NOT make changes beyond the approved preview. If, at run time, the archive or the organization would lead to any additional or higher role elevation, additional matched account, additional merge into an existing channel, additional access to an existing private channel, or materially more new accounts than approved, the run MUST stop before writing anything, return to awaiting approval with an updated preview, and notify the owners and the import manager.
- **FR-022**: An approved import MUST start at its scheduled time (or immediately, if so chosen) with nobody signed in. Declined and cancelled imports MUST never run. The import manager MUST be notified when their import is approved, declined or cancelled.

#### People (PRD FR-11 to FR-14, PRD §8.2)

- **FR-023**: Each export person MUST be matched to an existing human account in the organization by email address, ignoring case, against the account's real email address regardless of email visibility settings. Bots and system accounts are never matched.
- **FR-024**: A person with no matching account MUST get a new account with the source name, avatar and time zone, the mapped role, and no password, signing in through the organization's existing methods. It is created active if the person is active in the source and deactivated if they are deactivated or deleted there. No invitation or welcome email is sent during the run.
- **FR-025**: Source roles MUST map to Zulip roles as follows:

  | Source role | Zulip role |
  |-------------|------------|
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

- **FR-026**: For a matched active account, the role MUST become the higher of its current Zulip role and the mapped source role. An import MUST never lower a role.
- **FR-027**: A matched account MUST keep its Zulip name, avatar, time zone, settings and activation status. An import MUST never reactivate an account that is deactivated in Zulip and MUST never deactivate an account that is active in Zulip.
- **FR-028**: An account that is deactivated in Zulip MUST NOT have its role changed and MUST NOT gain channel subscriptions through an import. Its source messages are still imported under its name.

#### Channels, messages and direct messages (PRD FR-15 to FR-22)

- **FR-029**: Every source channel that is not excluded MUST be imported into a Zulip channel: the existing channel whose name matches ignoring case, or otherwise a new channel with the source channel's name, description and privacy.
- **FR-030**: A merged channel MUST keep its existing Zulip settings: privacy, history visibility, permissions, folder and description.
- **FR-031**: Current members of a source channel who have an active Zulip account after the people mapping MUST be subscribed to the Zulip channel it is imported into. People who had left the source channel MUST NOT be subscribed. Existing subscriptions are never removed.
- **FR-032**: Source threads and reply chains MUST become topics using the existing converters' rules. Messages outside a thread MUST go to the topic `imported from <source>` in their channel.
- **FR-033**: Source direct messages and group direct messages MUST be imported into the Zulip direct-message conversation between the same people, joining an existing conversation if there is one.
- **FR-034**: Each imported message MUST be attributed to the account its source author maps to and MUST keep its original time as its sent time. Within a channel topic or direct-message conversation, readers MUST see messages in order of sent time, with imported history before or between existing messages; search and recent conversations MUST treat imported and existing messages alike.
- **FR-035**: Imported messages MUST NOT cause email or push notifications, MUST NOT change anyone's unread counts, MUST NOT appear in anyone's Mentions view, and MUST NOT have edit history.
- **FR-036**: Imported messages MUST be displayed exactly like other messages, with no per-message "imported" marking.
- **FR-037**: Reactions, custom emoji used in imported messages, and pinned/starred state MUST carry over wherever the existing converter for that source supports them. Where a custom emoji's name is already used in the organization, the existing emoji is kept.
- **FR-038**: Imported content MUST be visible to exactly the people Zulip's normal rules allow, given the channel or conversation it lands in.

#### Files (PRD FR-23 to FR-26)

- **FR-039**: Files attached to source messages MUST be downloaded during the run and stored as Zulip uploads owned by the message's sender, with the imported message linking to the Zulip copy and the file visible to the people who can see the message.
- **FR-040**: Files MUST be downloaded from wherever the export references them, including hosts other than the source service's own file host, subject to FR-042.
- **FR-041**: Source credentials MUST be sent only to the source service they belong to: the Slack bot token only to Slack's own hosts, and Microsoft Graph credentials only to Microsoft's own service hosts. They MUST NOT be sent to any other host named in an export or an archive link, and MUST NOT follow a redirect to another host.
- **FR-042**: Requests for archive links and for files MUST NOT be usable to reach the Zulip server's own machine, its internal network, or its hosting provider's internal services. By default only publicly routable destinations are contacted, and this holds after redirects and name resolution. A self-hosted server administrator MUST be able to name specific internal hosts or networks (for example an internal file store) that History Import may contact; organization-level users cannot change this.
- **FR-043**: A file that cannot be downloaded after retries, is not permitted by FR-042, or exceeds the server's file size limit or the organization's storage quota MUST NOT fail the run. Its message keeps the original link and the completion summary lists it.
- **FR-044**: Responses fetched from archive links and file hosts MUST NOT be shown to users except as the resulting imported file; error details shown to users MUST be limited to the file's name, its location in the history and a general reason.

#### Progress, completion and records (PRD FR-27, FR-28, PRD §12)

- **FR-045**: The Import history page MUST list the organization's past and in-progress imports with status, started by, approved by and scheduled time, following the layout of the Export organization page.
- **FR-046**: A running import MUST show progress by phase (downloading archive, converting, downloading files, writing) with counts.
- **FR-047**: On completion, the import manager and all owners MUST receive a Notification Bot direct message with the summary: channels created and merged, accounts created and matched, role changes applied, messages and files imported, and files that could not be downloaded. On failure they MUST be notified with the phase reached and what was written.
- **FR-048**: The organization MUST remain available and usable throughout a run, and a failed run MUST leave it in a consistent, usable state.
- **FR-049**: The audit log MUST record each import being created, submitted, approved or declined (with the owner who did so), started, completed, failed and cancelled, with the import's identifier and summary counts. Every account creation, role change and subscription made by a run MUST be traceable in the audit log to the import, its import manager and its approver.
- **FR-050**: Operational logs MUST record phase timings, converter warnings and per-file download failures, without recording source credentials or the secret parts of archive or file links.
- **FR-051**: The system MUST record enough to report imports started and completed per week, run duration, messages imported and failure reasons.

#### Documentation and scope

- **FR-052**: The help center MUST gain an article "Import history into an existing organization", and the existing import articles MUST link to it in place of telling customers to ask support to delete their organization.
- **FR-053**: The existing flow for importing into a new organization MUST be unchanged, including which hosts it downloads files from.
- **FR-054**: Out of scope: ongoing sync with the source tool; Slack apps, workflows and Huddles recordings; Mattermost plugin data; Rocket.Chat; undoing a completed import; a conversion-only "dry run"; automatically announcing completion to the whole organization.

### Key Entities *(include if data involved)*

- **History import**: One attempt to bring a source workspace's history into an organization. Belongs to one organization; records who created it, the source, how the archive is provided (upload or link) and where it is, the protected source credentials (until it ends), the excluded channels, the preview, the status, the approving owner and time, the scheduled start, the completion time and the completion summary.
- **Import status**: Setup → previewing → awaiting approval → approved → running → completed or failed; cancelled and declined are terminal. An approved import returns to awaiting approval if what it would do no longer matches the approved preview.
- **Preview / approved plan**: What the import will do: channels to create and merge, people matched and to be created, role changes, access changes, volume, plus an identity for the archive it was built from. The preview that was approved is the limit of what the run may do.
- **Completion summary**: What the run did: channels created and merged, accounts created and matched, role changes applied, messages and files imported, files not downloaded.
- **Who can import history**: Organization permission naming the group whose members are import managers.
- **Imported person**: A person in the export, resolved either to an existing account (matched by email) or to a new account.
- **Imported channel**: A source channel, resolved to an existing Zulip channel (merged by name) or a new one, or excluded.
- **Imported message and file**: Ordinary Zulip messages and uploads once written, indistinguishable in display from any other; the link to the import that created them lives in the import's records and the audit log, not on the message.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 70% of support tickets asking to import into an existing organization are deflected within 60 days of launch.
- **SC-002**: Median time from an import starting to it completing is under 4 hours for a workspace of one million messages.
- **SC-003**: At least 20 Zulip Cloud organizations complete a History Import in the first 30 days after general availability.
- **SC-004**: Fewer than 5% of runs fail after approval.
- **SC-005**: For 90% of imports, the preview is ready within 2 minutes of setup, including for archives of over 100 GB provided by link.
- **SC-006**: In acceptance testing with each source, 100% of imported messages are in the expected channel or direct-message conversation, attributed to the expected account, at their original time.
- **SC-007**: No imported message produces a notification, an unread count or a Mentions entry for anyone.
- **SC-008**: In every run, zero accounts deactivated in Zulip are reactivated, zero roles are lowered, and zero role elevations, account matches or merges into existing channels occur that were not in the approved preview.
- **SC-009**: Zero imports run without a recorded owner approval.
- **SC-010**: No request made on behalf of an import reaches a destination the server is not permitted to contact, and no source credential is sent to a host outside its source service, verified by testing with exports and links crafted to attempt both.
- **SC-011**: The organization stays available to its members for the whole duration of every run.
- **SC-012**: The help center no longer tells customers with an existing organization to have it deleted in order to import.

## Assumptions

Nobody was available to answer questions while this specification was written, so the decisions below were made on the PRD's stated goals and recorded here. Items 1 to 6 change or constrain something the PRD states, and should be confirmed with the PM and engineering lead before planning is finalized.

1. **Outbound requests are restricted, with an administrator allowlist, rather than unrestricted direct connections (PRD §7.3, FR-25).** The PRD has the import fetch archive links and every file URL in an export by connecting directly, bypassing the outgoing proxy that protects the server's internal network, because customer file stores are often internal. Both inputs are chosen by the import manager or by whoever produced the export, so unrestricted direct connections would let any import manager make the server (including Zulip Cloud) request arbitrary internal addresses. The decision in FR-042 keeps the partner need: public customer-controlled hosts work by default, and self-hosted administrators (Northwind and Kestrel are both self-hosted) can allow their internal file hosts. Internal hosts are not reachable from Zulip Cloud in any case.
2. **Source credentials go only to their own service (PRD FR-24 with FR-25).** Read together, the PRD would send the Slack bot token as a bearer token with every file request, including to hosts outside Slack named in the export. FR-041 limits it to Slack's hosts, and Graph credentials to Microsoft's. Files on other hosts are requested without credentials; if a customer file store needs its own credentials, that is not supported in this version and the file is listed as not downloaded.
3. **Account status maps for new accounts only (PRD FR-11 and §8.2 versus G4).** The PRD says the person mapping, including "active in the source → active account", applies to matched accounts as well, which would reactivate people offboarded in Zulip and contradicts G4. G4 wins. In the other direction, deactivating active Zulip accounts because an old workspace had them deactivated could lock people (including owners) out of a live organization, so that is not done either (FR-027). Deactivated matched accounts also get no role change and no new subscriptions (FR-028).
4. **The preview shows role and access changes, and the run is bound to the approved preview (PRD FR-6, FR-13, FR-17 versus G5).** The PRD's preview shows only counts and merged channel names, while the run can raise people to Administrator or Organization owner and subscribe people to existing private channels, based on an export supplied by a non-owner. For owners to "see what an import will do", FR-013 to FR-015 add these to the preview and FR-021 stops a run that would exceed what was approved. Role elevation up to Organization owner (PRD role table) is kept as specified, gated by this approval.
5. **Update link keeps the approval only for the same archive (PRD FR-4, FR-10).** The PRD lets the import manager replace the link after approval "for the same archive" without saying how that is ensured. FR-009 requires verification and otherwise a new preview and approval.
6. **Changes made by a run are attributed to the import in the audit log (PRD §7.2).** The PRD has role changes and subscriptions made as system actions with no acting user. FR-049 requires that they can be traced to the import, its import manager and its approver. How this is recorded is a planning matter.
7. **Merges into existing private channels are allowed with highlighted owner approval** rather than blocked or imported under a different name, because partners were unanimous that merged channels are wanted (PRD FR-16). Note that this lets an approving owner grant access to a private channel's existing content, which owners cannot otherwise read; this is highlighted in the preview for that reason.
8. **Message ordering (PRD FR-20) is a user-visible requirement.** Zulip currently orders messages in a conversation by when they were added to the server rather than by sent time, so newly written history would naturally appear after existing messages. Planning must address how FR-034 is met; if it cannot be met for merged conversations in this version, that needs a product decision.
9. **Email matching trusts the export.** For Slack the people list comes from Slack with the bot token; for Mattermost and Teams it comes from the archive. Attribution of imported messages to existing accounts therefore rests on owner approval of the listed matches (FR-013), since imported messages carry no label (PRD design note).
10. **Who can import history** follows the conventions of other organization-level group permissions; it cannot be set to include guests or everyone on the internet.
11. **PRD open questions** are resolved as: no dry run in this version; existing custom emoji win on name conflict; the completion message goes to the import manager and owners only; no Rocket.Chat.
12. **No retry of a failed run in this version.** A failed run reports what was written; credentials are deleted on failure, so trying again means starting a new import. Avoiding duplicate messages when re-importing after a partial failure is to be settled in planning.
13. **One import per organization at a time** between submission and completion; the server-wide limit on simultaneous runs and on parallel file downloads (PRD §7.4: 2 and 8) are operating parameters for planning.
14. **Preview notification** to the import manager is a Notification Bot direct message, like the approval and completion messages.
15. **The "Welcome to your history" announcement** (PRD FR-12) is something the import manager sends themselves using existing messaging; no new announcement feature is specified.
16. **Declined is final.** A declined import cannot be resubmitted; the import manager starts a new one.
17. **Uploaded archives** are deleted from Zulip's storage when the import is completed, failed, cancelled or declined.
18. **Dependencies**: the existing Slack, Mattermost and Microsoft Teams converters (including their thread-to-topic rules and their support for reactions, emoji and pinned/starred state), the existing upload storage and quotas, Notification Bot, group-based permissions, and the audit log.
