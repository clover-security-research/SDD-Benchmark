# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization" (product requirements document, last updated 2026-12-04)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a leaving workspace's channels and messages into the existing organization (Priority: P1)

An import manager (an administrator, or a member of the group allowed to import history) starts a history import from Slack, Mattermost or Microsoft Teams into the Zulip organization they already use. They provide the source credentials and the archive (an upload or an archive link), wait for the preview, optionally exclude channels, and submit. Once the import runs, the source channels' messages appear in the matching Zulip channels, or in newly created channels, under their original sent times and authors.

**Why this priority**: This is the core value of the feature. Without channel and message import into the existing organization, no other part of the feature is useful, and it removes the need to delete the organization to import history.

**Independent Test**: Start an import of a small test export into an organization that already has a channel with the same name as one source channel and no channel for another. After the run, confirm that the existing channel contains the imported messages with their original timestamps and authors, that the other channel was created, and that no existing message was altered or removed.

**Acceptance Scenarios**:

1. **Given** an organization with an existing channel `#design` and a source export containing `#design` and `#marketing`, **When** the import completes, **Then** the source `#design` messages appear in the existing `#design` channel and `#marketing` is a new channel with the source name, description and privacy.
2. **Given** an organization with existing messages in `#design`, **When** an import adds older and newer messages to `#design`, **Then** all messages are ordered by their original sent time, and the pre-existing messages are unchanged.
3. **Given** a source channel is excluded in the preview, **When** the import runs, **Then** no channel, message, file or subscription for that source channel is created.
4. **Given** a source channel name differs from an existing Zulip channel only by letter case, **When** the preview is built, **Then** the source channel is shown as merged into the existing channel.

---

### User Story 2 - Owners see and approve imports before they run (Priority: P1)

Organization owners see what an import will do before it runs, and approve or decline imports that someone else started. An import started by an owner runs without a separate approval. Approved imports run at the scheduled time without anyone needing to be logged in.

**Why this priority**: Owner control over a bulk write to the whole organization is a governance requirement (G5). Without it, the feature cannot be offered to organizations with a separate owner and administrator.

**Independent Test**: As a non-owner import manager, submit an import and confirm every owner receives a notification with the preview summary and an Approve/Decline link. Approve it, schedule it for a later time, and confirm it does not start before that time and runs without further action.

**Acceptance Scenarios**:

1. **Given** an import manager who is not an owner, **When** they submit an import, **Then** every organization owner receives a direct message from Notification Bot with the preview summary and an Approve/Decline link, and the import is shown as awaiting approval.
2. **Given** an owner who starts an import, **When** they submit it, **Then** it does not wait for approval and proceeds to its scheduled start.
3. **Given** an approved import with a scheduled start time in the future, **When** that time has not yet arrived, **Then** the import has not started, and once the time arrives it runs with no further user action.
4. **Given** an import awaiting approval, **When** an owner declines it, **Then** it ends with status declined and never runs.
5. **Given** an approved import that has not started, **When** an owner cancels it, **Then** it ends with status cancelled and never runs.

---

### User Story 3 - People in the export are matched or created, with their roles and offboarding status respected (Priority: P2)

Each person in the source export is matched to an existing account in the organization by email address, or gets a new account if none exists. Their messages and channel memberships are attributed to that account. Roles and deactivation status follow the rules in the role table, so people who administered the source workspace can administer in Zulip, and people deactivated in Zulip stay deactivated.

**Why this priority**: Correct attribution and access are required for imported history to read as if it had always been in Zulip (G2), and offboarding must not be undone by an import (G4). It depends on User Story 1 but can be validated separately with a people-only preview.

**Independent Test**: Use an export with one person whose email matches an existing active member, one whose email matches a deactivated Zulip account, one whose email matches nobody, and one deactivated in the source. After the import, confirm the matched active member keeps their account and gains the mapped role only if it is higher, the deactivated Zulip account is still deactivated, the new person has an account without a password, and the source-deactivated new person's account is deactivated.

**Acceptance Scenarios**:

1. **Given** an existing active account whose email matches a source person (ignoring letter case), **When** the import runs, **Then** messages by that person are attributed to the existing account, and its name, avatar, time zone and settings are unchanged.
2. **Given** a source person with no matching account, **When** the import runs, **Then** a new account is created without a password, no invitation email is sent, and the person can sign in using the organization's existing sign-in methods.
3. **Given** an existing account with role Member and a source Slack Workspace Admin, **When** the import runs, **Then** the account becomes Administrator. **Given** an existing account with role Administrator and a source Slack Member, **When** the import runs, **Then** the account keeps Administrator.
4. **Given** an existing deactivated Zulip account whose email matches a source person, **When** the import runs, **Then** that account remains deactivated, and its authored messages from the export are still imported under it.
5. **Given** a source person deactivated or deleted in the source workspace with no matching account, **When** the import runs, **Then** the new account is created deactivated.

---

### User Story 4 - Direct messages join the existing direct-message conversations (Priority: P2)

Direct messages and group direct messages in the export are imported into the Zulip direct-message conversation between the same people. If that conversation already exists in Zulip, the imported messages join it, so each set of people has one continuous history.

**Why this priority**: Direct-message history is the most sensitive part of a migration for clinical and legal customers, and splitting it into duplicate conversations is the main way imported history would look second-class.

**Independent Test**: Use an export with a one-to-one direct message between two people who already have a direct-message conversation in Zulip, and a group direct message among three people with no existing conversation. After the import, confirm the one-to-one messages appear in the existing conversation in sent-time order, and the group conversation exists with its messages.

**Acceptance Scenarios**:

1. **Given** two people who already have a Zulip direct-message conversation, **When** the import runs with direct messages between them, **Then** the imported messages appear in that same conversation, ordered by sent time with the existing messages.
2. **Given** a group direct message with no existing Zulip conversation among the same people, **When** the import runs, **Then** a group conversation is created containing the imported messages.

---

### User Story 5 - Files attached to imported messages keep working (Priority: P2)

Files attached to imported messages are copied into Zulip and attached to the imported message, so links keep working after the source workspace is shut down. Files that cannot be downloaded do not stop the import; the message keeps the original link and the completion summary lists the file.

**Why this priority**: Legal and clinical customers need the files, not just the text, and the source workspace will be shut down soon after the import. Partial failures must not block the whole run.

**Independent Test**: Use an export where one message attaches a file hosted on the source workspace's domain, one on a private host reachable only from inside the customer's network, and one on a host that returns not found. After the import, confirm the first two files are stored in Zulip, owned by the message sender and linked from the message, and the third message keeps its original link and is listed in the summary.

**Acceptance Scenarios**:

1. **Given** a message with a file hosted on any host referenced by the export, **When** the import runs, **Then** the file is stored in Zulip and the imported message links to the Zulip copy.
2. **Given** a file that fails to download after retries, **When** the import runs, **Then** the run continues, the message keeps the original link, and the completion summary lists the file with the reason.

---

### User Story 6 - Large archives and expired links are handled without a second copy (Priority: P3)

For archives that are too large to upload, the import manager provides an https archive link. Zulip reads only what it needs to show the preview and streams the archive when the import runs, without storing a second full copy during setup. If a link expires before the run starts, the import manager can replace it without losing the preview, approval or schedule.

**Why this priority**: Real exports are 64 GB to 118 GB, far above upload limits, and imports often wait days for approval or a weekend window. This story makes large migrations possible, but smaller uploads can deliver value without it.

**Independent Test**: Provide a multi-gigabyte archive as an archive link, confirm the preview appears in minutes without copying the archive into Zulip storage, let the link expire, replace it with a fresh link to the same archive before the scheduled start, and confirm the import keeps its preview, approval and schedule and completes.

**Acceptance Scenarios**:

1. **Given** an archive link to a 100 GB export, **When** the import is set up, **Then** the preview is available without a full copy of the archive being stored by Zulip.
2. **Given** an approved import whose link has expired and has not started, **When** the import manager updates the link, **Then** the preview, approval and schedule are unchanged.
3. **Given** an import that has already started running, **When** the import manager tries to update its link, **Then** the change is refused.

---

### Edge Cases

- A source person's email matches two existing Zulip accounts, or two source accounts share one email address: the import must not guess; it must report the conflict in the preview and not attribute messages to an arbitrary account.
- A source person has no email address in the export: a new account cannot be created for them; their messages are attributed to a placeholder that the completion summary lists, and the import does not fail.
- An existing Zulip channel with the same name (ignoring case) is private while the source channel is public: the preview shows the target's privacy, and the merged channel keeps its private setting.
- A source channel has no messages, or only messages from deactivated source accounts: the channel is still created or merged, and the summary lists it with zero messages.
- An archive link expires while the run is in progress: the run stops, the import is marked failed, and it does not leave partially duplicated messages.
- A source export references the same file from several messages: the file is downloaded once and linked from each message.
- An import is submitted while two other imports already run on the server: the new import waits in a queued state without consuming run capacity.
- An owner tries to cancel an import that is already running: the cancel is refused, because cancelling is only allowed before the run starts.
- An import manager tries to change the excluded channels or the schedule after an import is approved: the change is refused, because the approved preview must describe what runs.
- A message was sent in the source after the archive's last day, or a timestamp is missing: the message is imported with the best available timestamp and the summary reports it.
- The same source workspace is imported a second time into the same organization: the preview flags that a previous import from that source exists, and the import does not silently duplicate its messages.

## Requirements *(mandatory)*

### Functional Requirements

**Access and setup**

- **FR-001**: The Import history page and all import actions MUST be available only to organization owners and to members of the organization's "Who can import history" group.
- **FR-002**: The "Who can import history" group MUST default to the Administrators group, and organization owners MUST be able to change it to any user group. Import managers who are not owners MUST NOT be able to change it.
- **FR-003**: An import manager MUST be able to choose a source (Slack, Mattermost or Microsoft Teams) and provide that source's credentials, as the existing converters require.
- **FR-004**: The archive MUST be provided either as an upload no larger than the server's configured web import limit, or as an https archive link. Archive links MUST NOT be subject to that upload limit.
- **FR-005**: For archive links, Zulip MUST NOT store a full copy of the archive during setup or while the import waits for approval or its scheduled time. Zulip MUST read only the parts of the archive needed for the preview, and MUST read the full archive when the run starts.
- **FR-006**: Before an import starts running, the import manager MUST be able to replace its archive link with a new link to the same archive, and the import MUST keep its preview, approval and schedule.
- **FR-007**: Source credentials MUST be stored encrypted, MUST be used only for the import, and MUST be deleted when the run completes, fails or is cancelled.
- **FR-008**: Zulip MUST build the preview in the background, usually within two minutes, and notify the import manager when it is ready.

**Preview and channel selection**

- **FR-009**: The preview MUST show: the number of channels to create; each source channel to be merged into an existing channel, with the target channel and its privacy; the number of people matched to existing accounts and the number of new accounts; the estimated message count; the number of files to download; and the date range.
- **FR-010**: The import manager MUST be able to exclude individual source channels before submitting. Excluded channels MUST be skipped entirely, including their messages, files and memberships.
- **FR-011**: The preview MUST flag when the source workspace has already been imported into this organization by an earlier import.

**Approval and scheduling**

- **FR-012**: When an import manager who is not an owner submits an import, every organization owner MUST receive a direct message from Notification Bot containing the preview summary and an Approve and a Decline link.
- **FR-013**: An import started by an organization owner MUST NOT require a separate approval.
- **FR-014**: The import manager MUST be able to choose either "start as soon as approved" or a specific scheduled start time.
- **FR-015**: An approved import MUST start at its scheduled time, or as soon as approved if none is set, without any further user action.
- **FR-016**: Until an import starts running, the import manager MUST be able to change its schedule and archive link, and owners MUST be able to cancel an approved import. An import manager MUST be able to cancel their own import before it is approved. Excluded channels MUST NOT change after approval.
- **FR-017**: A declined or cancelled import MUST NOT run.
- **FR-018**: Only organization owners MUST be able to approve or decline an import. Once one owner approves or declines, the decision is final.

**People**

- **FR-019**: Each person in the export MUST be matched to an existing account by email address, ignoring letter case, against the account's real email address. Each person MUST be mapped, whether a new account is created or an existing one is matched.
- **FR-020**: A person with no matching account MUST receive a new account created without a password. The account MUST be able to sign in with the organization's existing sign-in methods, and no invitation email MUST be sent during the run.
- **FR-021**: The role of a new account MUST be the role mapped from the source role. The role of a matched account MUST become the higher of its current role and the mapped role, and MUST never be lowered.
- **FR-022**: A matched account MUST keep its name, avatar, time zone and other settings.
- **FR-023**: A new account for a person who is deactivated or deleted in the source MUST be created deactivated. An import MUST NOT reactivate an existing deactivated account, and MUST NOT deactivate an existing active account.
- **FR-024**: Source roles MUST map to Zulip roles as set out in the role table in Key Entities.

**Channels, messages and direct messages**

- **FR-025**: Every source channel that is not excluded MUST be imported into a Zulip channel.
- **FR-026**: A source channel MUST be merged into an existing Zulip channel when the names match ignoring letter case. A merged channel MUST keep its existing settings (privacy, history visibility, permissions, folder and description). A source channel with no match MUST be created with its name, description and privacy.
- **FR-027**: Each member of a source channel MUST be subscribed to the Zulip channel it is imported into. Members who had left the source channel MUST NOT be subscribed.
- **FR-028**: Threaded replies in the source MUST become topics following the existing converters' rules. Messages outside a thread MUST go to a topic named `imported from <source>`, where `<source>` is Slack, Mattermost or Microsoft Teams.
- **FR-029**: Direct messages and group direct messages MUST be imported into the Zulip direct-message conversation between the same people. If that conversation already exists, the imported messages MUST join it.
- **FR-030**: Each imported message MUST be sent by the account its source author maps to, and MUST keep its original sent time.
- **FR-031**: Imported messages MUST be ordered by sent time within their channel and topic, so they fall before or between existing messages in that channel and topic.
- **FR-032**: Imported messages MUST NOT send notifications of any kind (email, push or unread badges), MUST NOT appear in any user's mentions, and MUST NOT create edit-history entries.
- **FR-033**: Imported messages MUST be displayed exactly like other messages in Zulip, with no label that marks them as imported.
- **FR-034**: Reactions, custom emoji used in imported messages, and pinned or starred state MUST carry over wherever the existing converters support them.
- **FR-035**: When an imported custom emoji has the same name as an existing emoji in the organization, the existing emoji MUST be kept and used.

**Files**

- **FR-036**: Files attached to source messages MUST be downloaded during the run and stored in Zulip as uploads owned by the message's sender. The imported message MUST link to the Zulip copy.
- **FR-037**: File downloads MUST use the source credentials where the source requires them, including the Slack bot token for Slack files and the Microsoft Graph credentials for Teams files.
- **FR-038**: Files MUST be downloaded from any host referenced by the export, including hosts on the customer's private network, and not only from the source's own file domain.
- **FR-039**: A file that cannot be downloaded after retries MUST NOT fail the run. Its message MUST keep the original link, and the completion summary MUST list the file and the reason.

**Progress and completion**

- **FR-040**: The import page MUST show progress by phase (downloading the archive, converting, downloading files, writing) with counts for each phase.
- **FR-041**: On completion, the import manager and all owners MUST receive a Notification Bot direct message with the summary: channels created and merged, accounts created and matched, messages and files imported, and files that could not be downloaded.
- **FR-042**: If a run fails, the import manager and all owners MUST receive a Notification Bot direct message stating the failure and the phase where it occurred.
- **FR-043**: Zulip MUST NOT automatically announce the completed import to the whole organization. The import manager MUST be able to send a "Welcome to your history" announcement on their own initiative.
- **FR-044**: A failed run MUST NOT leave duplicate messages when restarted. An owner MUST be able to restart a failed run, which resumes from the last committed batch without requiring a new approval.

**Operation and audit**

- **FR-045**: The feature MUST be available on Zulip Cloud by default and MUST be disabled by default on self-hosted servers until it is explicitly enabled in the server configuration.
- **FR-046**: At most two imports MUST run at the same time on a server. Other approved imports MUST wait in a queued state.
- **FR-047**: Each lifecycle event (created, submitted, approved or declined, started, completed, failed, cancelled) MUST be recorded in the organization's audit log, with the import identifier and summary counts, and with the approving owner's identity for approve or decline events.
- **FR-048**: Run logs MUST record phase timings, converter warnings, and each file download failure with its address and HTTP status.

### Key Entities

- **History Import**: One import job for one source workspace into one organization. Key attributes: source (Slack, Mattermost, Microsoft Teams), archive (upload or link), source credentials (temporary), excluded channels, preview, status, the import manager who created it, the approving owner and approval time, scheduled start, completion time, and completion summary. Statuses: setup, previewing, awaiting approval, approved, running, completed, failed, cancelled, declined.
- **Person Mapping**: The link between one person in the source export and one account in the organization, created by matching email address or by creating a new account. Carries the mapped role and deactivation status.
- **Channel Mapping**: The link between one source channel and the Zulip channel that receives its messages, either an existing channel with the same name or a newly created one.
- **Imported Message and File**: Ordinary messages and file attachments in the organization, carrying their original sent time and author. They have no additional imported-only attributes.

**Role table (source role to Zulip role, FR-024)**

| Source role | Zulip role |
|-------------|-----------|
| Slack Primary Owner, Workspace Owner, Org Owner (Enterprise Grid) | Organization owner |
| Slack Workspace Admin, Org Admin (Enterprise Grid) | Administrator |
| Slack Member | Member |
| Slack multi-channel or single-channel guest | Guest |
| Mattermost system admin | Administrator |
| Mattermost team admin | Moderator |
| Mattermost system user | Member |
| Mattermost system guest | Guest |
| Microsoft Teams owner | Administrator |
| Microsoft Teams member | Member |
| Microsoft Teams guest | Guest |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 20 Zulip Cloud organizations complete a history import into an existing organization within the first 30 days after launch.
- **SC-002**: 70% of support requests asking to import history into an existing organization are resolved without a support ticket within 60 days of launch.
- **SC-003**: For a workspace with about one million messages, the time from an approved import starting to completion is a median of under 4 hours.
- **SC-004**: Fewer than 5% of imports that have been approved fail to complete.
- **SC-005**: In every completed import, zero notifications (email, push or unread badge) are sent for imported messages, and zero imported messages appear in any user's mentions.
- **SC-006**: In every completed import, zero accounts that were deactivated before the import are reactivated by it.
- **SC-007**: In every completed import, no message or channel that already existed in the organization before the import is changed or removed.
- **SC-008**: Owners are able to see the full preview and act on an approval request, and no import runs without an approval when one is required.

## Assumptions

- **Scope (from the requirements document's non-goals)**: this is a one-time import; it does not sync with the source tool afterward. Slack apps and workflows, Huddles recordings, and Mattermost plugin data are not imported. Rocket.Chat is not supported by this feature. Rolling back a completed import is out of scope; moderators use existing message deletion tools. The existing new-organization import flow is unchanged.
- **Open question 1 (dry run)**: not included in this version. Conversion errors are surfaced through the preview and run logs.
- **Open question 2 (custom emoji conflicts)**: the existing organization emoji is kept, as the requirements document's current plan states (FR-035).
- **Open question 3 (completion announcement)**: partners are split, so the completion summary goes only to the import manager and owners (FR-041). The import manager can send a welcome announcement manually (FR-043).
- **Open question 4 (Rocket.Chat)**: out of scope.
- **Email matching**: "real email address" means the address recorded on the account, not a hidden or delivery-only alias. Ambiguous matches are reported in the preview and not auto-resolved (see Edge Cases).
- **Deactivation (FR-023)**: the requirements document's person mapping table says a deactivated source account yields a deactivated account. Applied literally to matched accounts, that would deactivate active Zulip members. This spec applies it only to new accounts and never changes an existing account's status, which satisfies the offboarding goal G4.
- **Owner role mapping (FR-021)**: a source workspace owner who matches an existing account becomes a Zulip organization owner, as the requirements document specifies. This grants significant access and should be reviewed by the security owner before launch.
- **Approval after link update (FR-006)**: the requirements document says that replacing an archive link keeps the approval. This spec follows that. Because the replacement link is not verified against the approved preview, the import manager is responsible for supplying the same archive; this should be reviewed before launch.
- **Changes after approval (FR-016)**: schedule and archive link may still change before the run starts, but excluded channels may not, so the approved preview always describes what runs.
- **Owners and the import permission**: owners can always start imports, regardless of membership in the "Who can import history" group, as the requirements document's permission table indicates.
- **Read state**: imported messages are not treated as unread for any user, which is how "no unread badges" is satisfied.
- **Failed runs (FR-044)**: a failed run keeps the data already committed, is not automatically retried, and can be restarted by an owner from the last committed batch without a new approval.
- **Duplicate imports**: an earlier import of the same source is flagged in the preview (FR-011), but the import is not blocked, because a legitimate second import (for example, a later export) is possible.
- **Notifications on failure (FR-042)**: the requirements document defines completion notifications only; failure notifications are added here because owners need to know a run stopped.
- **Long-running imports**: the run executes in the background without anyone logged in, with the import manager able to check progress at any time.
- **Channel privacy in merges**: a merged channel keeps its existing privacy (FR-026), and the preview shows that privacy so owners can see what a public source channel's history will be placed into.
- **Feature availability**: Zulip Cloud enables the feature by default. Self-hosted servers keep it off until it is explicitly enabled in the server configuration, targeted for the 13.1 release line per the requirements document.
- **Upload limit**: uploads are capped by the server's existing web import size setting; archive links are not.
- **Target dates**: launch is targeted for Zulip Cloud on 2027-03-16 and Zulip Server 13.0. The design partner rollout (feature flag per organization) begins 2027-02-01, and Halden & Rowe's weekend cut-over is 2027-03-27.
