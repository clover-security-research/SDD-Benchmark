# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Enable Slack, Mattermost, and Microsoft Teams history imports into existing Zulip organizations."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import history into the current organization (Priority: P1)

An organization owner or authorized import manager brings a Slack, Mattermost, or Microsoft Teams archive into the Zulip organization that people already use. They can review the expected changes, exclude channels, submit the import, and follow it through completion without creating a new organization.

**Why this priority**: This is the core migration outcome. It preserves both the existing Zulip pilot and the useful history from the source workspace.

**Independent Test**: Set up and complete an import from each supported source into a test organization that already has channels, accounts, and messages. Confirm that the import updates that organization and creates no second organization.

**Acceptance Scenarios**:

1. **Given** an owner or import manager and a supported source archive, **When** they provide the source and archive, **Then** an import is prepared for their existing organization.
2. **Given** the archive is prepared, **When** the preview is ready, **Then** the manager sees the channel, people, message, file, and date-range estimates and can exclude individual channels.
3. **Given** a submitted import is approved and its start time arrives, **When** the import finishes, **Then** its included history appears in the same organization and its status and summary are available to authorized users.
4. **Given** an archive is uploaded, **When** its size exceeds the server's configured upload limit, **Then** the user is told that the upload cannot be accepted and can use an archive link instead.
5. **Given** an archive is supplied by a link that expires before the import starts, **When** the manager replaces it with a fresh link to the same archive, **Then** the existing preview, approval, and scheduled time remain in place.

---

### User Story 2 - Control who can import and approve a migration (Priority: P1)

An owner chooses which organization group can manage history imports. A manager can run the preparation work, while owners retain approval control over imports they did not start.

**Why this priority**: Imports affect a large amount of organization data and can create accounts and change channel membership, so owners need clear control without having to perform every migration task themselves.

**Independent Test**: Configure an import manager group, verify that its members can prepare and submit an import, and verify that owners can approve or decline it while ordinary members cannot manage it.

**Acceptance Scenarios**:

1. **Given** an owner opens organization permissions, **When** they change the history import group, **Then** members of the selected group can manage imports and other members cannot.
2. **Given** a non-owner import manager submits an import, **When** submission completes, **Then** each owner receives a direct approval request with the preview summary and approve and decline actions.
3. **Given** an owner starts an import, **When** they submit it, **Then** no separate owner approval is required.
4. **Given** an import is awaiting approval, **When** an owner declines it, **Then** it is marked declined and does not run.
5. **Given** an import is approved but has not started, **When** an owner cancels it, **Then** it does not run.
6. **Given** an import manager schedules their import, **When** they change its start time or update its archive link before it starts, **Then** the updated details are shown to authorized users and the import remains scheduled.

---

### User Story 3 - Preserve people's identities and access (Priority: P1)

The import manager brings source members into the existing organization. People who already have an account retain their Zulip profile and established access; new people receive accounts that they can access using the organization's normal sign-in methods.

**Why this priority**: History is useful only when it is associated with the right people and remains available to the people who participated in it. Existing account settings and offboarding decisions must also be respected.

**Independent Test**: Import users with matching and non-matching email addresses, different source roles and account states, and different channel memberships. Check account mapping, roles, profile data, activation state, and subscriptions.

**Acceptance Scenarios**:

1. **Given** a source user whose email matches an organization's real email address regardless of case, **When** the import is applied, **Then** that user's history maps to the existing account.
2. **Given** a source user with no matching account, **When** the import is applied, **Then** an account is created with the source user's supported name, avatar, time zone, role, and account state, without sending an invitation email.
3. **Given** a source user maps to an existing account, **When** the import is applied, **Then** the account keeps its Zulip name, avatar, time zone, and settings, and its role is raised only when the mapped source role is higher.
4. **Given** a Zulip account is deactivated before the import, **When** that person appears as active in the source, **Then** the import does not reactivate the Zulip account.
5. **Given** a source account is deactivated or deleted, **When** it is imported, **Then** its corresponding account is deactivated and is not granted active access.
6. **Given** a person belongs to an included source channel, **When** that channel's history is imported, **Then** that person is subscribed to its destination channel; people who had left the source channel are not subscribed.

---

### User Story 4 - Find old conversations alongside current ones (Priority: P1)

Organization members find source channels, direct conversations, and group conversations in Zulip. Imported messages appear under the people who sent them and at their original times, so old history fits naturally with conversations already in Zulip.

**Why this priority**: The migration must preserve continuity: members need to find and understand the same conversations without losing their current Zulip history or receiving a parallel set of duplicate channels and conversations.

**Independent Test**: Import threaded and unthreaded channel messages plus one-to-one and group direct conversations into an organization with both matching channels and existing direct conversations. Inspect names, membership, topics, authors, timestamps, and ordering.

**Acceptance Scenarios**:

1. **Given** a source channel has the same name as an existing Zulip channel ignoring letter case, **When** it is imported, **Then** its messages join that channel while the channel's existing settings remain unchanged.
2. **Given** a source channel has no matching Zulip channel, **When** it is imported, **Then** a channel is created with the source name, description, and supported privacy setting.
3. **Given** an included source thread or reply chain, **When** its messages are imported, **Then** the replies appear together under the topic produced by the source's established thread conversion rules; unthreaded channel messages use a topic identifying the source.
4. **Given** a source direct or group conversation maps to people who already have a Zulip conversation, **When** it is imported, **Then** the imported messages join that conversation; otherwise, the corresponding conversation is available to those people.
5. **Given** imported and existing messages share a destination conversation, **When** members view the history, **Then** messages are shown in sent-time order and imported messages retain their original sent times and mapped authors.
6. **Given** messages are imported, **When** members use Zulip, **Then** those messages do not trigger notifications, unread badges, or Mentions entries and do not create edit-history entries.
7. **Given** reactions, custom emoji, or pinned or starred state are supported by the source conversion, **When** the related messages are imported, **Then** the supported state is retained; a source emoji that conflicts by name with an existing organization emoji does not replace the organization's emoji.

---

### User Story 5 - Track files and import progress (Priority: P2)

The import manager can see the import's progress and outcome, including which files could not be brought over. Members can use imported file attachments after the source workspace is shut down when those files were accessible during the import.

**Why this priority**: File links and a clear completion report make a migration dependable and help managers identify the small amount of work that may need follow-up.

**Independent Test**: Import messages with downloadable files, files on an external source host, and a file that remains unavailable after retries. Confirm progress reporting, working Zulip copies for downloaded files, preserved original links for failures, and completion notifications.

**Acceptance Scenarios**:

1. **Given** a message has an attachment that can be downloaded from the source, **When** it is imported, **Then** a Zulip copy is attached to the message and is owned by its mapped sender.
2. **Given** an attachment cannot be downloaded after retrying, **When** the import completes, **Then** its message retains the source link, the import continues, and the failed file is listed in the completion summary.
3. **Given** an import is running, **When** the manager views its status, **Then** progress is shown for archive retrieval, conversion, file retrieval, and message writing, with counts where available.
4. **Given** an import completes, **When** the completion notice is sent, **Then** the manager and all owners receive a summary of channels created and merged, accounts created and matched, messages and files imported, and files that could not be downloaded.
5. **Given** new accounts were created, **When** the manager chooses to welcome them after completion, **Then** the manager can send a welcome announcement; no organization-wide announcement is sent automatically.

### Edge Cases

- An archive link may expire after preview or approval but before the scheduled start; the manager can replace it with a fresh link to the same archive without repeating those steps.
- A channel excluded by the manager is skipped entirely, including its messages and related channel membership changes.
- Two source channels may differ from existing Zulip channels only by letter case; they are treated as a name match and are not used to create a duplicate destination channel.
- A matching Zulip account may already be deactivated; import must preserve that deactivation even if the source account is active.
- Source history may include users marked deactivated or deleted; their corresponding accounts remain inactive.
- A file may be unavailable even when its message and archive can be imported; this is reported without failing the whole run.
- A run may fail after it has started; authorized users can see that it failed and receive a failure summary of the work completed so far. Completed imports cannot be rolled back as part of this feature.
- An owner may need to approve from a mobile device; the approval link must open a usable approval view in a browser.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Owners and members of the configured history import group MUST be able to open an organization history import page that lists past and in-progress imports and provides a way to start one.
- **FR-002**: Owners MUST be able to choose the organization group allowed to manage history imports. The default group MUST be Administrators.
- **FR-003**: An import manager MUST be able to select Slack, Mattermost, or Microsoft Teams and provide the credentials required by the selected source. Mattermost bulk exports MUST NOT require source credentials.
- **FR-004**: An import manager MUST be able to provide an archive by upload, subject to the server's configured upload size limit, or by an HTTPS link to the archive. Archive links MUST NOT be subject to the upload size limit.
- **FR-005**: The archive link path MUST allow setup and preview without first copying the complete archive into Zulip storage. The manager MUST be able to refresh an expired link before a run starts while retaining the preview, approval, and schedule for the same archive.
- **FR-006**: After archive setup, the import MUST produce a preview and notify the manager when it is ready.
- **FR-007**: The preview MUST show how many channels will be created, identify channels that will merge into existing channels by case-insensitive name, show matching and new-account counts, and estimate message count, file count, and date range.
- **FR-008**: Before submission, the manager MUST be able to exclude individual source channels; excluded channels MUST be skipped.
- **FR-009**: A non-owner manager's submission MUST request approval from every organization owner and include the preview summary. An owner-started import MUST NOT require separate approval.
- **FR-010**: The manager MUST be able to choose to start an import as soon as it is approved or at a scheduled time. An approved import MUST start without further action at the selected time.
- **FR-011**: Before an import starts, its manager MUST be able to change the scheduled time or archive link for their own import, and owners MUST be able to change these details for any import. Owners MUST be able to cancel an approved import before it starts; a manager MUST be able to cancel their own import before approval.
- **FR-012**: Owners MUST be able to approve or decline a submitted import, including through an approval view usable from a mobile browser.
- **FR-013**: Each source person MUST be matched by case-insensitive email to an existing account's real email address. A person with no match MUST receive a new account without a password or an invitation email.
- **FR-014**: New accounts MUST use the supported source name, avatar, time zone, account state, and mapped role. Existing matched accounts MUST retain their Zulip name, avatar, time zone, and settings.
- **FR-015**: A matched account's role MUST become the higher of its current Zulip role and the mapped source role. Source roles MUST map as follows: Slack primary owner, workspace owner, or organization owner to owner; Slack workspace or organization admin to administrator; Slack member to member; Slack guest to guest; Mattermost system admin to administrator; Mattermost team admin to moderator; Mattermost system user to member; Mattermost system guest to guest; Teams owner to administrator; Teams member to member; and Teams guest to guest.
- **FR-016**: A Zulip account deactivated before an import MUST remain deactivated. A source account marked deactivated or deleted MUST map to a deactivated account.
- **FR-017**: Each included source channel MUST be imported to a Zulip channel. Channels MUST match existing channels by case-insensitive name. A matched channel MUST retain its existing Zulip settings; a new channel MUST use the source name, description, and supported privacy setting.
- **FR-018**: Members of each included source channel MUST be subscribed to the destination channel, except members who had left that source channel.
- **FR-019**: Source threads and reply chains MUST be represented as topics using the established conversion behavior for that source. Unthreaded messages MUST be placed in a topic identifying their source.
- **FR-020**: Source one-to-one and group direct conversations MUST map to a Zulip conversation among the same people. Imported history MUST join an existing conversation when one is present.
- **FR-021**: Imported messages MUST use the mapped source author and original sent time. They MUST be ordered by sent time alongside existing messages in their destination conversation.
- **FR-022**: Importing messages MUST NOT send email or push notifications, create unread badges or Mentions entries, or create message edit-history entries. Imported messages MUST have no special imported label.
- **FR-023**: The import MUST retain source reactions, custom emoji, and pinned or starred state when supported by the selected source. A same-name source custom emoji MUST NOT replace an existing organization emoji.
- **FR-024**: Attachments that are accessible during import MUST be downloaded and attached to the imported message as Zulip files owned by its mapped sender, including files referenced from supported external source hosts.
- **FR-025**: If an attachment remains unavailable after retries, the import MUST continue, preserve the original message link, and include the file in its completion summary.
- **FR-026**: The import page MUST show status and progress by phase, with counts where available, and MUST provide the preview and final summary to authorized users.
- **FR-027**: On completion, the manager and all owners MUST receive a direct completion notice summarizing channels created and merged, accounts created and matched, messages and files imported, and files that failed to download. A welcome announcement MUST be an explicit manager action, not an automatic organization-wide message.
- **FR-028**: Source credentials MUST be protected while needed for the import and removed after the run completes.
- **FR-029**: The feature MUST be available on Zulip Cloud by default. Self-hosted servers MUST be able to opt in for 13.0, and it MUST remain disabled by default on self-hosted servers until 13.1.

### Key Entities *(include if feature involves data)*

- **History import**: A one-time migration into an existing organization, with a source, archive, manager, preview, optional exclusions, approval and schedule, status, and completion summary.
- **Source person**: A person and role in the imported workspace, matched to a Zulip account by email or represented by a new account.
- **Source channel**: A channel with a name, description, privacy, members, and history; it may be excluded, merged into a same-name Zulip channel, or create a channel.
- **Imported conversation**: A channel, one-to-one direct conversation, or group direct conversation that contains source history in Zulip.
- **Imported message and attachment**: A source-authored message with its original time, supported topic and reaction state, and any file attachments that can be brought into Zulip.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The median time from import start to completion is under four hours for a workspace containing one million messages.
- **SC-002**: Fewer than 5% of imports fail after approval.
- **SC-003**: At least 70% of support requests about importing history into an existing organization are deflected within 60 days of launch.
- **SC-004**: At least 20 Cloud organizations complete a history import in the first 30 days after general availability.
- **SC-005**: In usability evaluation, at least 90% of first-time import managers can prepare an import, understand its preview, and submit it without assistance.
- **SC-006**: In an imported sample, all successfully imported messages retain their mapped authors and original timestamps, and none generate notifications or unread indicators.

## Assumptions

- The initial release supports one-time imports from Slack, Mattermost, and Microsoft Teams into an existing Zulip organization. It does not add ongoing synchronization or alter the current new-organization import process.
- Rocket.Chat remains supported only by the existing new-organization importer and is not included in merge imports.
- Importing Slack apps, workflows, Huddles recordings, Mattermost plugin data, rollback of completed imports, and a conversion-only dry run are outside this release.
- A matched person's Zulip identity and profile settings take precedence over source profile details. Existing Zulip deactivation is an owner-controlled offboarding decision and takes precedence over an active source status. Source-deactivated or source-deleted people are not made active by import.
- Existing Zulip channel settings take precedence when a source channel is merged into it. For new channels, the source's supported privacy state is carried over.
- If a source custom emoji has the same name as one already in the organization, the existing Zulip emoji is kept.
- Completion messages go to the manager and owners. A welcome announcement to new accounts is optional and initiated by the manager; the import does not announce to the whole organization automatically.
- The feature is targeted for Zulip Cloud general availability on 2027-03-16 and Zulip Server 13.0. Cloud enables it by default; self-hosted installations can opt in before the default changes for the 13.1 release.
- Archive uploads use the server's configured import upload limit. Archive links are expected for files larger than that limit and must remain accessible when preview and import jobs need them.
