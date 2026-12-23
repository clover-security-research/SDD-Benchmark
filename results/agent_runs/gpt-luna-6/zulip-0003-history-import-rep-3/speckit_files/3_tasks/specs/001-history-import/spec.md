# Feature Specification: Import History into an Existing Organization

**Feature Branch**: `[001-history-import]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization.”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set up and preview a history import (Priority: P1)

An organization owner or authorized import manager selects Slack, Mattermost, or Microsoft Teams, provides the source access details when required, and supplies the export as an upload or secure archive link. Before committing to the import, they review a preview of the channels, people, message volume, files, and time range, and can exclude channels they do not want.

**Why this priority**: A clear, reviewable preview lets an organization bring history into its established workspace without deleting or replacing the workspace, and helps prevent unwanted data from being imported.

**Independent Test**: Set up an import from a representative supported export and verify the manager can inspect the preview, identify channel merges and account matches, exclude a channel, and submit the reviewed selection.

**Acceptance Scenarios**:

1. **Given** an owner or import manager with a valid source export, **When** they provide the source and archive, **Then** the import is prepared for that existing organization and a preview becomes available without creating a second organization.
2. **Given** an archive larger than the upload limit, **When** the manager provides a secure archive link, **Then** they can prepare and preview the import without uploading the full archive to Zulip.
3. **Given** a preview containing channels with names matching existing Zulip channels regardless of letter case, **When** the manager reviews it, **Then** each proposed merge is clearly shown alongside the channel and volume summaries.
4. **Given** a preview with channels the organization does not want, **When** the manager excludes selected channels and submits, **Then** those channels and their contents are omitted from the import.
5. **Given** an archive link that expires before the import begins, **When** the manager supplies a fresh link to the same archive, **Then** the preview and any approval or schedule remain attached to the import.
6. **Given** a member who is not an owner or in the configured import permission group, **When** they try to access or manage history imports, **Then** they cannot view or change them.
7. **Given** History Import is enabled on Zulip Cloud or enabled by an administrator on a self-hosted server, **When** an authorized user opens organization settings, **Then** the import history page is available.
8. **Given** an import is running, **When** organization members use Zulip, **Then** the existing organization remains available for normal use.
9. **Given** an owner changes the history-import permission group, **When** a member is added to or removed from that group, **Then** that member gains or loses access to start and manage imports accordingly.

---

### User Story 2 - Approve and schedule an import (Priority: P1)

An import manager submits a reviewed import to run as soon as it is approved or at a chosen time. If the manager is not an owner, every organization owner receives a request with the preview summary and can approve or decline it. Owners can adjust or cancel an approved import before it starts.

**Why this priority**: Importing large amounts of history changes the organization substantially. Owner approval keeps organizational control while allowing a migration team to do the day-to-day preparation.

**Independent Test**: Have a non-owner import manager submit a preview, verify owners receive the decision request, exercise approval and decline, and verify scheduling and cancellation rules before a run starts.

**Acceptance Scenarios**:

1. **Given** an import manager who is not an owner, **When** they submit a preview, **Then** each owner receives a Notification Bot direct message with a link to the import summary and options to approve or decline.
2. **Given** an owner-started import, **When** the owner submits it, **Then** it can be scheduled without a separate approval.
3. **Given** an import awaiting approval, **When** an owner approves or declines it, **Then** the import proceeds according to its schedule or is marked declined, respectively, and the decision is recorded.
4. **Given** an approved import with a future start time, **When** an authorized person changes its schedule or the owner cancels it before it begins, **Then** the revised schedule or cancellation is reflected in its status.
5. **Given** an import that has begun running, **When** an owner attempts to cancel it, **Then** the import is not represented as cancelled after work has started.

---

### User Story 3 - Find imported history in the existing organization (Priority: P1)

After an import completes, members find source conversations in the channels and direct-message conversations where they already talk. Existing channels retain their Zulip configuration, while unmatched source channels are created with the source's name, description, and privacy. People retain the history they had access to in the source workspace.

**Why this priority**: The central benefit is preserving both the pilot organization's existing conversations and the history from the workspace it is leaving, with history available in familiar places.

**Independent Test**: Import a sample containing matched and unmatched channels, existing and new people, threaded messages, direct messages, and reactions; verify their placement, attribution, access, and timestamps in the existing organization.

**Acceptance Scenarios**:

1. **Given** a source channel whose name matches a Zulip channel without regard to case, **When** its history is imported, **Then** the history is added to that Zulip channel and the channel's existing settings are retained.
2. **Given** a source channel with no matching Zulip channel, **When** it is imported, **Then** a channel is created with the source channel's name, description, and privacy.
3. **Given** a person whose source email matches a Zulip account's real email without regard to case, **When** the import is applied, **Then** their messages are attributed to that account, its existing profile details are retained, and its role is not lowered.
4. **Given** a person with no matching Zulip account, **When** the import is applied, **Then** an account is created without a password or an invitation email, using the organization's existing sign-in options.
5. **Given** a person deactivated in Zulip or inactive in the source, **When** the import is applied, **Then** the person is not activated as a result of the import.
6. **Given** an active source person with no matching Zulip account, **When** the import creates their account, **Then** that account is active.
7. **Given** source channel members who are not already subscribed to the corresponding Zulip channel, **When** history is imported, **Then** current source members are subscribed and former source members are not newly subscribed.
8. **Given** source messages in channels, threads, or direct-message conversations, **When** the import is applied, **Then** messages appear in the corresponding Zulip locations, retain their source authors and original sent times, and join any existing conversation between the same participants.
9. **Given** imported messages are added, **When** members use Zulip, **Then** imported messages do not trigger notifications, mentions, unread indicators, or edit-history entries, and are displayed without a per-message imported label.
10. **Given** the source contains supported reactions, custom emoji, or pinned/starred state, **When** the history is imported, **Then** supported state is retained and an existing organization emoji takes precedence over a source emoji with the same name.

---

### User Story 4 - Keep attached files and understand the outcome (Priority: P2)

The import manager follows the run's progress and, after completion, receives a summary. Files that can be downloaded are retained in Zulip and linked from their messages. A file that cannot be retrieved after retries is reported while its original link remains available.

**Why this priority**: Attachments are part of useful conversation history, and clear progress and completion reporting help managers understand what transferred and what needs follow-up.

**Independent Test**: Run an import containing downloadable files and a file that cannot be retrieved, then verify progress, working Zulip copies for successful downloads, retained source links for failed downloads, and the completion summary delivered to the manager and owners.

**Acceptance Scenarios**:

1. **Given** a source message with an attachment that can be retrieved, **When** the import completes, **Then** the message links to a Zulip copy attributed to its sender.
2. **Given** an attachment that remains unavailable after retries, **When** the import completes, **Then** the import continues, the source link remains on the message, and the file is listed in the completion summary.
3. **Given** an import in progress, **When** the manager views its status, **Then** they can see the current phase and relevant progress counts.
4. **Given** an import completes or fails, **When** the outcome is recorded, **Then** the manager and all owners receive a summary of channels created and merged, people created and matched, messages and files imported, and files that could not be downloaded.
5. **Given** an import reaches a significant lifecycle event, **When** its status changes, **Then** the event, actor, import identity, and available summary counts are recorded for organization audit.
6. **Given** an import completes, **When** the completion summary is sent, **Then** it is sent to the manager and owners without automatically announcing the import to the whole organization.

### Edge Cases

- If an archive link expires before preview or run, the manager can replace it with a fresh link to the same archive; if it cannot be accessed, the import reports that it cannot continue and does not silently complete with missing history.
- If a source person has no usable email for identity matching, the preview identifies the unresolved person and the import cannot be submitted until the source data is corrected. Messages are not silently assigned to a different person.
- If an individual attachment cannot be downloaded after retries, the rest of the import continues and the original link and failure are reported.
- If an existing Zulip account is deactivated, importing an active source identity does not reactivate it. A source identity marked inactive is also kept deactivated in Zulip.
- If source and Zulip channel names differ only by letter case, the existing channel is used and its settings are preserved.
- If a source channel is excluded, none of its messages, attachments, or membership changes are imported.
- If an import fails after it has started, its status and failure outcome are visible to the manager and owners; it is not reported as completed.
- If an imported source emoji conflicts by name with an existing organization emoji, the existing organization emoji remains in use.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Owners and members of the organization’s configured history-import permission group MUST be able to access the organization’s import history and start an import. Other members MUST NOT be able to view or manage imports.
- **FR-002**: An import manager MUST be able to select Slack, Mattermost, or Microsoft Teams and provide the source access details required for that source.
- **FR-003**: An import manager MUST be able to provide an export as an upload within the server’s existing upload limit or as an HTTPS archive link without that upload-size limit.
- **FR-004**: A manager MUST be able to replace an archive link for an import that has not started, while retaining that import’s preview, approval, and schedule.
- **FR-005**: The system MUST prepare a preview of the expected import and make it available to the manager before submission.
- **FR-006**: The preview MUST show the source channels that will merge into existing channels, the number of channels to create, matched and new people counts, estimated message count, number of files, and date range.
- **FR-007**: An import manager MUST be able to exclude individual source channels before submitting the import; excluded channels MUST have no imported messages, attachments, or membership changes.
- **FR-008**: An import manager MUST be able to submit an import for immediate start after approval or choose a scheduled start time.
- **FR-009**: Every owner MUST receive a Notification Bot direct message with an approval link for an import submitted by a non-owner. An owner-started import MUST NOT require a separate owner approval.
- **FR-010**: Owners MUST be able to approve or decline a pending import. The system MUST record who made the decision and when.
- **FR-011**: After approval, an import MUST begin at its scheduled time without further user action. Authorized managers MUST be able to change the schedule before it starts, and owners MUST be able to cancel it before it starts.
- **FR-012**: Import managers MUST be able to view past and current imports, their status, the person who started them, their approver, and any scheduled start time.
- **FR-013**: The system MUST match source people to organization accounts by case-insensitive comparison with the account’s real email address. People without a usable email MUST be identified as unresolved before submission.
- **FR-014**: People without a matching account MUST receive a new account without a password or an invitation email, populated with the source name, avatar, and time zone, and MUST be able to sign in using the organization’s existing authentication options.
- **FR-015**: Source roles MUST map as follows: Slack primary owner, workspace owner, and organization owner to organization owner; Slack workspace admin and organization admin to administrator; Slack member to member; Slack multi-channel and single-channel guest to guest; Mattermost system admin to administrator, team admin to moderator, system user to member, and system guest to guest; Teams owner to administrator, member to member, and guest to guest. A matched account’s role MUST be raised when the mapped source role is higher and MUST NOT be lowered when its current role is higher.
- **FR-016**: Matched accounts MUST retain their Zulip name, avatar, time zone, and settings. An account deactivated in Zulip MUST remain deactivated after import. Source identities marked inactive MUST be deactivated in Zulip, while active source identities MUST be active unless their matching Zulip account is already deactivated.
- **FR-017**: Every non-excluded source channel MUST be imported to a Zulip channel. Channel matching MUST ignore letter case. A merged channel MUST keep its Zulip settings; a new channel MUST use the source name, description, and privacy.
- **FR-018**: Current members of each source channel MUST be subscribed to its destination Zulip channel. Former source channel members MUST NOT be newly subscribed.
- **FR-019**: Source threads and reply chains MUST be represented as Zulip topics according to the source conversation structure. Messages outside threads MUST use a topic named “imported from [source]”.
- **FR-020**: Source direct and group direct messages MUST be added to the conversation between the same participants, including an existing Zulip conversation when one exists.
- **FR-021**: Imported messages MUST be attributed to their mapped authors and retain their original sent times. They MUST be displayed as ordinary messages without an imported label.
- **FR-022**: Importing messages MUST NOT send notifications, create mentions or unread indicators, or create message edit-history entries.
- **FR-023**: Reactions, custom emoji, and pinned or starred state MUST be retained where supported by the source import. When an imported emoji name conflicts with an existing organization emoji, the organization’s emoji MUST take precedence.
- **FR-024**: Files attached to source messages MUST be downloaded and stored in Zulip when retrievable, and the imported message MUST link to the Zulip copy attributed to its sender.
- **FR-025**: File retrieval MUST support the authentication required by Slack and Microsoft Teams and MUST attempt to retrieve files from the locations referenced by the source export, including customer-hosted file stores.
- **FR-026**: Failure to retrieve an individual file after retries MUST NOT fail the whole import. The original link MUST remain on the message and the failed file MUST appear in the completion summary.
- **FR-027**: Import managers MUST be able to follow progress by phase, including archive transfer, conversion, file retrieval, and writing imported history, with relevant counts.
- **FR-028**: On completion, the import manager and all owners MUST receive a summary of channels created and merged, accounts created and matched, messages and files imported, and files that could not be downloaded.
- **FR-029**: Import completion MUST NOT automatically send an announcement to all organization members. The import manager MAY send a separate welcome announcement after completion.
- **FR-030**: The system MUST record import creation, submission, approval or decline, start, completion, failure, and cancellation in an organization-visible audit history, including the actor and summary counts where available.
- **FR-031**: History Import MUST be available on Zulip Cloud when enabled and on self-hosted servers only when an administrator enables it.
- **FR-032**: History Import MUST import data into the organization where it was started; it MUST NOT create a new organization.
- **FR-033**: Members MUST be able to continue using their existing organization while a history import is running.
- **FR-034**: Owners MUST be able to choose the group that can import history. The default group MUST be Administrators.
- **FR-035**: An import manager MUST be able to cancel their own import before it is approved. Owners MUST be able to cancel an approved import before it starts.

### Key Entities *(include if feature involves data)*

- **History import**: A one-time import belonging to an existing organization, with a source, archive, creator, preview, channel exclusions, approval decision, schedule, status, and outcome summary.
- **Source archive**: The uploaded export or linked export and any source credentials needed to interpret it and retrieve referenced files.
- **Import preview**: The expected channel merges and creations, people matches and creations, estimated history volume, files, and date range shown before submission.
- **Source person mapping**: The relationship between a person in the source workspace and either an existing Zulip account or a newly created account, including the mapped role and active status.
- **Imported conversation history**: Source channels, messages, direct-message conversations, memberships, reactions, and attachments as they appear in the existing organization.
- **Import outcome summary**: The final counts and file retrieval issues sent to the import manager and organization owners.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days of launch, at least 70% of support requests asking to import history into an existing organization are resolved through self-service rather than support intervention.
- **SC-002**: For a one-million-message workspace, the median elapsed time from starting an import to completion is under four hours, excluding any time spent awaiting owner approval or a scheduled start.
- **SC-003**: At least 20 Zulip Cloud organizations complete a history import during the first 30 days after general availability.
- **SC-004**: Fewer than 5% of approved import runs fail after they begin.
- **SC-005**: At least 90% of representative import managers reviewing a preview can correctly identify which channels will merge, how many people will match existing accounts, and whether owner approval is required, without help from support.
- **SC-006**: In a completed import, members can find source messages in the expected channels or direct-message conversations with the source author and original sent time, and can open every successfully transferred attachment from its imported message.

## Assumptions

- History Import is a one-time import; ongoing synchronization, rollback, Rocket.Chat merge support, and import of source apps, workflows, plugins, or Huddles recordings are outside this release.
- The existing new-organization import experience remains unchanged.
- Existing organization owners can configure the group allowed to import history; the default is the Administrators group.
- All source identities that are to be imported have a usable email address. If an identity lacks one, the manager must correct the source data and prepare the import again; the system does not guess an account match.
- Deactivation is preserved monotonically: an already-deactivated Zulip account is never reactivated by import, active source identities are active unless matched to an already-deactivated account, and a source person marked deactivated or deleted remains deactivated in Zulip.
- Existing Zulip identity details and settings take precedence for matched accounts. The source role may increase, but never reduce, the account’s current role.
- Organization emoji take precedence over imported emoji with a matching name. This resolves the PRD’s open question in favor of keeping the organization’s existing emoji.
- Completion messages go only to the import manager and owners. A welcome announcement to the whole organization is optional and initiated separately by the import manager; it is not automatic.
- Temporary archive and credential data is retained only as long as needed to prepare and run the import, then removed. Credentials are not included in owner messages or completion summaries.
- Archive and file links are used only for the authorized import and must use HTTPS. Access to private customer file stores is required when those locations are referenced by the supplied export.
- The import preview and run use the same channel exclusions and approved import selection. Any source data that cannot be read prevents an accurate preview or is reported as a run failure rather than silently omitted.
- The 90% preview-comprehension threshold in Success Criterion SC-005 is a proposed usability-validation target because the PRD does not define a specific usability threshold.
- Upload size limits apply to uploaded archives; linked archives may exceed that limit.
- The feature is enabled by default on Zulip Cloud and is administrator opt-in on self-hosted servers for the initial release.
