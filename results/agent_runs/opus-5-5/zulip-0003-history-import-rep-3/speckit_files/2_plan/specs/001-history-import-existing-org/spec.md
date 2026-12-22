# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import-existing-org`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization" (PRD dated 2026-12-04, approved for build; target Zulip Cloud 2027-03-16, Zulip Server 13.0).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a workspace's history into the organization we already use (Priority: P1)

An import manager in an organization that has been piloting Zulip for weeks starts an import from the Slack, Mattermost or Microsoft Teams workspace the team is leaving. The import adds that workspace's channels, direct messages, people and files to the existing organization. Nothing that already exists in Zulip is deleted or recreated. Afterwards, members find their old conversations in the channels and direct-message conversations they already use. Each imported message shows its original author and original sent time, sits in the right topic, and turns up in search alongside newer Zulip messages.

**Why this priority**: This is the whole point of the feature (G1, G2). Without it, customers must delete their organization to import, which 212 support tickets in H1 2026 show they won't do. Every other story builds on it.

**Independent Test**: An owner creates an import of a small Slack export into an organization that already has channels, users and messages. One channel has the same name as an existing channel, and one person's email matches an existing account. The owner then confirms that the organization still exists with its earlier content unchanged, the same-named channel holds both old and new history in sent-time order, the matching person's messages are attributed to their existing account, other people have new accounts, and imported files open from Zulip.

**Acceptance Scenarios**:

1. **Given** an organization with existing channel `#design` and an export containing source channel `design`, **When** the import runs, **Then** the source messages appear in the existing `#design` channel. The channel's existing settings (privacy, history visibility, permissions, folder, description) are unchanged, and no `#design-imported` channel is created.
2. **Given** an export channel `roadmap` with no Zulip channel of that name (ignoring case), **When** the import runs, **Then** a new channel `#roadmap` is created with the source channel's name, description and privacy.
3. **Given** a source message without a thread, **When** it is imported, **Then** it appears in the topic `imported from <source>` (for example, `imported from Slack`) in its channel. A message in a Slack thread or Mattermost reply chain appears in the topic the existing converters' thread rules produce.
4. **Given** a source message sent 2025-06-01 and existing Zulip messages from 2026-10 in the same channel and topic, **When** the import completes, **Then** the imported message is listed before the Zulip messages, shows its original sent time, and is attributed to the account its author maps to.
5. **Given** two people who already have a Zulip direct-message conversation, and a source DM between the same two people, **When** the import completes, **Then** the imported messages appear in that same Zulip DM conversation in sent-time order, not in a second conversation. The same applies to group DMs with the same set of people.
6. **Given** a source member of channel `design`, **When** the import completes, **Then** that person is subscribed to the Zulip channel `design` was imported into. A person who had left `design` in the source is not subscribed.
7. **Given** imported messages that mention users or would otherwise notify them, **When** the import completes, **Then** no emails, push notifications or unread counts are generated for them, they don't appear in anyone's Mentions view, and they have no edit history.
8. **Given** imported messages, **When** a member views them, **Then** they look exactly like any other message, with no "imported" badge.

---

### User Story 2 - Preview what an import will do and exclude channels (Priority: P1)

After providing the archive, the import manager receives a preview showing what will happen. The preview lists how many channels will be created and which source channels will merge into existing Zulip channels, how many people match existing accounts and how many accounts will be created, which accounts will gain a higher role, the estimated message and file counts, and the date range. The import manager can exclude individual channels before submitting.

**Why this priority**: Owners must see what an import will do before it happens (G5). Owner approval (Story 3) depends on the preview, and the preview is how the import manager catches mistakes before an hours-long run.

**Independent Test**: Create an import from a test archive and wait for the preview notification. Check the preview counts against the archive's known contents. Exclude one channel, run the import, and confirm the excluded channel and its messages are absent.

**Acceptance Scenarios**:

1. **Given** an import whose archive has been provided, **When** the preview finishes (normally within 2 minutes), **Then** the import manager gets a notification and the import page shows channel, people, role-change, volume and date-range figures.
2. **Given** a source channel whose name matches an existing Zulip channel ignoring case, **When** the preview is shown, **Then** it appears in the merge list as "`#design` → existing channel `#design`".
3. **Given** a merge into an existing private Zulip channel, **When** the preview is shown, **Then** the preview lists the people who will gain access to that channel and its existing history.
4. **Given** a preview, **When** the import manager excludes channel `random` and submits, **Then** nothing from `random` is imported. Neither the channel, its messages, its files nor subscriptions based only on `random` membership are created.
5. **Given** an archive that cannot be read or is not a valid export for the chosen source, **When** the preview runs, **Then** the import is marked failed with a human-readable reason, and the import manager is notified.

---

### User Story 3 - Owner approval and scheduling (Priority: P1)

An import manager who isn't an organization owner submits an import. Every owner gets a Notification Bot direct message with the preview summary and a link to approve or decline. The import manager picks "Start as soon as approved" or a specific start time, such as a weekend. Once approved, the import starts on its own at that time. Imports started by an owner need no separate approval.

**Why this priority**: The person doing a migration is usually an administrator or IT staffer who isn't an owner. Approval lets owners stay in control (G5), and scheduling lets the run happen outside business hours, which every design partner requires.

**Independent Test**: As a non-owner import manager, submit an import with a start time in the future. Confirm each owner receives the DM, approve as an owner, and confirm the run starts at the scheduled time and not before. Repeat as an owner and confirm no approval step is needed.

**Acceptance Scenarios**:

1. **Given** a non-owner import manager submits an import, **When** submission succeeds, **Then** every active owner receives a Notification Bot DM with the preview summary and a link to the import's approval page, and the import is "awaiting approval".
2. **Given** an owner opens the approval link, **When** they are logged in as an owner of that organization, **Then** they see the preview summary and **Approve** / **Decline** buttons. Anyone who isn't an owner of that organization cannot approve or decline, even if they have the link.
3. **Given** an owner submits their own import, **When** submission succeeds, **Then** the import is approved without a separate approval step and waits for its start time.
4. **Given** an approved import scheduled for Saturday 02:00, **When** that time arrives, **Then** the run starts without anyone taking action.
5. **Given** an approved import that hasn't started, **When** the import manager changes the scheduled time, **Then** the new time applies and the approval still stands. **When** an owner cancels it, **Then** it never runs.
6. **Given** an owner declines an import, **When** the import manager views it, **Then** it shows as declined and cannot be run.

---

### User Story 4 - People and roles carry over safely (Priority: P2)

Each person in the export is matched to an existing account by email address. People with no match get a new account. That account has no password and gets no invitation email. Role mappings let people who administered the source workspace administer in Zulip, but nobody loses a role they already have. Accounts that have been deactivated in Zulip stay deactivated.

**Why this priority**: Correct attribution and access are needed for G2 and G3. G4 and the role rules prevent harm to the existing organization. This story is P2 only because Story 1 can be demonstrated with simple person matching.

**Independent Test**: Import an export containing: a person whose email matches an existing active Member (in mixed case), a source admin who matches an existing Moderator, a person matching a deactivated Zulip account, a source-deactivated person with no match, and a new active person. Check the resulting accounts, roles and active states.

**Acceptance Scenarios**:

1. **Given** a source person `Ana@Example.com` and an existing account with email `ana@example.com`, **When** the import runs, **Then** Ana's messages are attributed to the existing account. The account keeps its Zulip name, avatar, time zone and settings.
2. **Given** a source person with no matching account, **When** the import runs, **Then** a new account is created with the source name, avatar and time zone and no password. No invitation or welcome email is sent, and the person can sign in through the organization's existing sign-in methods, including password reset.
3. **Given** a matched account whose Zulip role is Moderator and whose mapped source role is Administrator, **When** the import runs, **Then** the account becomes Administrator. **Given** a matched Zulip Administrator whose source role maps to Member, **Then** they stay Administrator.
4. **Given** an account that is deactivated in Zulip, **When** an export lists that person as active, **Then** the account stays deactivated, and their imported messages are still attributed to it.
5. **Given** a person with no matching account who is deactivated or deleted in the source, **When** the import runs, **Then** their new account is created deactivated.
6. **Given** a person who matches an active Zulip account but is deactivated in the source, **When** the import runs, **Then** the Zulip account stays active.
7. **Given** a role mapping that would make an account an Organization owner, **When** the preview is shown, **Then** the change is listed explicitly. It takes effect only if an owner started or approved the import.

---

### User Story 5 - Files keep working after the source is shut down (Priority: P2)

Files attached to source messages are downloaded during the run and stored as Zulip uploads owned by the message's sender. Imported messages link to the Zulip copies, so links keep working after the source workspace is shut down. A file that can't be downloaded doesn't fail the run. Its message keeps the original link, and the completion summary lists the file.

**Why this priority**: Many partners need history preserved for legal or clinical reasons, and links that stop working when the source shuts down defeat that. It is P2 because messages without files already deliver most of the value.

**Independent Test**: Import an export whose messages reference files on the source's own file host, on an extra host the server administrator has allowed, and on a host that returns errors. Confirm the first two are stored in Zulip and linked, and the third keeps its original link and appears in the summary.

**Acceptance Scenarios**:

1. **Given** a Slack message with a file on Slack's file host, **When** the import runs, **Then** the file is downloaded with the source credentials, stored as an upload owned by the sender, and the message links to the Zulip copy.
2. **Given** a message referencing a file on a host other than the source's own file host that outgoing requests are allowed to reach, **When** the import runs, **Then** the file is downloaded without the source credentials and stored in Zulip.
3. **Given** a file that still fails after retries, or whose host outgoing requests may not reach, **When** the import runs, **Then** the run continues, the message keeps the original link, and the completion summary lists the file and the reason.
4. **Given** the organization's upload quota would be exceeded, **When** the preview is shown, **Then** it warns about this. During the run, files that would go over the quota keep their original links and are listed in the summary.

---

### User Story 6 - Use an archive link for very large exports and refresh expired links (Priority: P2)

An import manager with a 118 GB export gives an `https` link to the file on their own storage instead of uploading it. Zulip builds the preview from that link without copying the whole archive, and reads the full archive from the link when the run starts. If a pre-signed link will expire before the scheduled start, the import manager pastes a fresh link to the same archive. The import keeps its preview, approval and schedule.

**Why this priority**: Large customers can't use uploads, and in the pilot, 2 of 6 runs failed because pre-signed links expired. Small imports can use uploads, so this is P2.

**Independent Test**: Create an import from an `https` link to a test archive and confirm the preview is built without storing the full archive. Replace the link with a new link to the same file and confirm the approval and schedule still stand. Replace it with a link to a different file and confirm the import needs a new preview and approval.

**Acceptance Scenarios**:

1. **Given** an `https` archive link, **When** the import is created, **Then** setup and preview finish within minutes, without Zulip storing a full copy of the archive.
2. **Given** an approved import that hasn't started, **When** the import manager updates the link to a fresh link for the same archive, **Then** the preview, approval and schedule stay in place.
3. **Given** an approved import, **When** the updated link points to an archive that differs from the one that was previewed, whether found when the link is updated or when the run starts, **Then** the import goes back to needing a new preview and owner approval, and does not run.
4. **Given** a link with a non-`https` scheme, or a host that outgoing requests may not reach, **When** the import manager provides it, **Then** it is rejected with a clear error.
5. **Given** an upload larger than the server's maximum data-import upload size, **When** it is provided, **Then** it is rejected with a message suggesting an archive link instead.

---

### User Story 7 - Follow progress and receive a completion summary (Priority: P3)

While the run is in progress, the import page shows which phase it is in (downloading archive, converting, downloading files, writing) with counts. When it finishes, the import manager and all owners get a Notification Bot DM summarizing the channels created and merged, the accounts created and matched, the messages and files imported, and the files that couldn't be downloaded.

**Why this priority**: Runs take hours, and this keeps people informed. The import itself works without it.

**Independent Test**: Run an import and check the import page while it runs and after it finishes. Confirm the counts in the completion DM match what was imported.

**Acceptance Scenarios**:

1. **Given** a running import, **When** the import manager opens its page, **Then** they see the current phase and counts for that phase.
2. **Given** a completed import, **When** it finishes, **Then** the import manager and every owner receive the summary DM, and the import page shows the same summary.
3. **Given** a failed import, **When** it fails, **Then** the import manager and owners are notified with a human-readable reason. Restarting the import continues from the last fully written batch, without duplicating messages.

---

### User Story 8 - Control who can import history (Priority: P3)

Owners choose which group can manage history imports from the **Organization permissions** settings. The default is Administrators, and owners can choose any group, such as a "Migration team". Only owners can change this setting.

**Why this priority**: Most organizations keep the default, but the people doing migrations are often not administrators.

**Independent Test**: As an owner, set the permission to a custom group. Confirm a member of that group can open the Import history page and start an import, and that other members and administrators outside the group cannot. Confirm an administrator who isn't an owner cannot change the setting.

**Acceptance Scenarios**:

1. **Given** a new organization, **When** nobody has changed the setting, **Then** only Administrators and owners can manage history imports.
2. **Given** an owner sets the permission to a "Migration team" group, **When** a member of that group opens Organization settings, **Then** they see the Import history page and can start an import.
3. **Given** a user who is neither an owner nor in the permission group, **When** they try to see or manage imports, **Then** they are refused.
4. **Given** the server has History Import turned off, **When** anyone tries to use it, **Then** the Import history page and the permission setting are not shown, and requests are refused.

---

### Edge Cases

- **Archive changed after approval**: The run checks that the archive matches the previewed one, using size and a fingerprint of its table of contents and metadata. If it doesn't match, the run does not start, and the import returns to needing a preview and owner approval (FR-012).
- **Link expired at run time**: The run fails before writing anything, with a reason saying the link has expired. The import manager can update the link and have the import scheduled again, without a new approval as long as the archive is unchanged.
- **Run interrupted midway** (worker restart, transient error): Messages are written in batches. Restarting continues after the last fully written batch, and messages are never duplicated.
- **Two imports at once**: At most 2 imports run at the same time per server. Others wait in order. Two imports of the same source workspace into one organization would duplicate messages. The preview warns when an earlier completed import in the organization covers the same source workspace.
- **Source private channel matching a public Zulip channel**: It is not merged, because merging would expose private history to everyone. It is imported as a new private channel with a distinguishing name. The preview shows it under name conflicts, and the import manager can exclude it.
- **Merge into a private Zulip channel**: Source members who aren't already subscribed gain access to the channel and, depending on its history settings, its existing history. The preview lists these people for owner review.
- **Email shared by several source people, or a source person with no email**: People without a usable email always get new accounts with a placeholder address that can't receive mail. If several source people share an email, the first one in the export is matched and the rest get new accounts. The preview reports both cases.
- **Email matches a bot or a system account**: Bots and system accounts are never matched. The person gets a new account.
- **Email matches an account in a different organization on the same server**: Only accounts in this organization are considered.
- **Custom emoji name conflict**: The existing Zulip emoji is kept, and imported messages using that name show the Zulip emoji (PRD open question 2, current plan).
- **Upload quota reached**: See User Story 5, scenario 4.
- **File links pointing to internal or private network hosts**: These are fetched only if the server administrator has allowed those hosts for outgoing requests (FR-031). Otherwise the original link is kept and listed in the summary.
- **Very large or malformed archives** (decompression bombs, path traversal entries, malformed metadata): The preview or run fails safely with a clear reason. Nothing is written outside the import's own working space.
- **Owner leaves or is deactivated after approving**: The approval still stands. The completion DM goes to the owners who are active at that time.
- **Import manager loses permission before the run**: An approved import still runs. A not-yet-submitted import can no longer be edited by that person, but owners can still manage or cancel it.
- **Message content containing markup or HTML**: Imported content is rendered by Zulip's standard sanitizing message renderer. Pre-rendered HTML from the archive is never trusted.

## Requirements *(mandatory)*

### Functional Requirements

**Access and configuration**

- **FR-001**: The server MUST provide a setting that turns History Import on or off for the whole server. It defaults to on for Zulip Cloud and off for self-hosted servers. Zulip Cloud MUST also support turning the feature on for individual organizations during the design-partner phase.
- **FR-002**: Each organization MUST have a group-based permission, "Who can import history", that defaults to Administrators. Only organization owners MAY change it. It is shown in Organization permissions settings.
- **FR-003**: Only organization owners and members of the "Who can import history" group ("import managers") MAY see the Import history page or use history imports. Guests MUST NOT be import managers, even if they are in the group.
- **FR-004**: The permissions MUST match this table:

  | Action | Owner | Import manager (not owner) | Others |
  |--------|-------|----------------------------|--------|
  | See the Import history page and import list | Yes | Yes | No |
  | Create an import | Yes | Yes | No |
  | Exclude channels (before submit) | Yes | Own imports | No |
  | Change scheduled time, update archive link (before run starts) | Yes | Own imports | No |
  | Approve / decline | Yes | No | No |
  | Cancel | Yes, until the run starts | Own imports, before approval | No |
  | Change "Who can import history" | Yes | No | No |

**Starting an import**

- **FR-005**: An import manager MUST be able to start an import by choosing a source (Slack, Mattermost or Microsoft Teams) and entering the credentials the source needs: a Slack bot token for Slack, Microsoft Graph credentials for Teams, and none for Mattermost bulk exports.
- **FR-006**: The archive MUST be accepted either as an upload, up to the server's maximum data-import upload size, or as an `https` archive link with no size cap. Any other scheme MUST be rejected.
- **FR-007**: For archive links, Zulip MUST NOT store a full copy of the archive during setup or while waiting for approval or the start time. The preview MUST read only the archive's table of contents and the metadata it needs. The run MUST read the archive from the link when it starts.
- **FR-008**: Source credentials MUST be stored encrypted, MUST never be shown in the UI, returned by the API, included in notifications or written to logs, and MUST be deleted once the import reaches any final state (completed, failed, cancelled or declined).
- **FR-009**: Archive links MUST be treated as secrets. They MUST NOT appear in notification DMs or audit entries. In logs and in the UI they MUST appear only in redacted form, without the query string. Only the import's creator and owners MAY see the full link.

**Preview**

- **FR-010**: After setup, the system MUST build a preview in the background, normally within 2 minutes, and notify the import manager when it is ready or has failed.
- **FR-011**: The preview MUST show:
  - Channels: the number of channels to be created; the list of source channels that will merge into existing channels ("`#design` → existing channel `#design`"); name conflicts that won't be merged (see FR-020); and, for merges into private channels, the people who will gain access.
  - People: the number matched to existing accounts and the number of new accounts, including how many will be created deactivated.
  - Role changes: every existing account whose role will go up, and every new account that will get a role above Member, with the resulting role.
  - Volume: estimated message count, number of files to download and their estimated total size (with a warning if this would exceed the upload quota), and the date range.
  - Warnings: people sharing an email or missing one, and earlier completed imports in this organization that came from the same source workspace.
- **FR-012**: The system MUST record a fingerprint of the previewed archive, based on its size and the contents of its table of contents and metadata. When the archive link is updated, and again when the run starts, the system MUST check that the archive still matches. If it doesn't, the import MUST NOT run and MUST return to needing a new preview and, where FR-014 requires it, new owner approval.
- **FR-013**: Before submitting, the import manager MUST be able to exclude individual source channels. Excluded channels and everything only in them (messages, files, subscriptions) MUST be skipped. Exclusions MUST NOT change after submission.

**Approval and scheduling**

- **FR-014**: When an import manager who isn't an owner submits an import, every active owner MUST receive a Notification Bot DM with the preview summary and a link to the import's approval page. Imports submitted by an owner MUST be treated as approved by that owner.
- **FR-015**: Approving or declining MUST require a logged-in owner of the import's organization. The link alone MUST NOT authorize anything. Approval and decline MUST record who did it and when.
- **FR-016**: When submitting, the import manager MUST choose either "Start as soon as approved" or a scheduled start time. Until the run starts, they MAY change the scheduled time or update the archive link (FR-012 applies to link updates).
- **FR-017**: An approved import MUST start at its scheduled time, or right after approval if no time is set, without further action. At most 2 imports MAY run at once per server, and others MUST wait in order.
- **FR-018**: Owners MUST be able to cancel any import until its run starts. Import managers MUST be able to cancel their own imports before approval. Cancelled and declined imports MUST never run.

**People**

- **FR-019**: Each source person MUST be matched to an existing human account in the same organization by real email address, ignoring case. Bots, system accounts and accounts in other organizations MUST NOT be matched. Unmatched people MUST get new accounts with the source name, avatar and time zone and no password. No invitation or welcome emails MUST be sent during the run.
- **FR-020**: Roles MUST map as follows. Slack Primary Owner, Workspace Owner and Org Owner (Grid) map to Organization owner. Slack Workspace Admin and Org Admin (Grid) map to Administrator. Slack Member maps to Member. Slack multi-channel and single-channel guests map to Guest. Mattermost `system_admin` maps to Administrator, `team_admin` to Moderator, `system_user` to Member and `system_guest` to Guest. Teams owner maps to Administrator, Teams member to Member and Teams guest to Guest.
  - A matched account's role MUST become the higher of its current role and the mapped role. An import MUST NOT lower any role.
  - An import MUST NOT give anyone the Organization owner role unless an owner started or approved it. If that condition isn't met, the account gets Administrator instead.
  - Role changes for deactivated accounts MUST NOT be applied.
- **FR-021**: Matched accounts MUST keep their Zulip name, avatar, time zone, settings and active state. Accounts deactivated in Zulip MUST stay deactivated, and active accounts MUST NOT be deactivated because of their status in the source. New accounts for people deactivated or deleted in the source MUST be created deactivated.

**Channels, messages and direct messages**

- **FR-022**: Every source channel that isn't excluded MUST be imported into exactly one Zulip channel.
- **FR-023**: A source channel MUST be merged into an existing Zulip channel with the same name, ignoring case, unless the source channel is private and the Zulip channel is not. In that case it MUST be created as a new private channel with a distinguishing name instead. A merged channel MUST keep all its existing Zulip settings. Unmatched channels MUST be created with the source name, description and privacy.
- **FR-024**: Current members of each source channel MUST be subscribed to the Zulip channel it is imported into. People who had left the source channel MUST NOT be subscribed.
- **FR-025**: Threaded messages MUST be placed in topics using the existing converters' thread rules. Messages outside a thread MUST go to the topic `imported from <source>`.
- **FR-026**: Source DMs and group DMs MUST be imported into the Zulip DM conversation between the same set of people, joining any existing conversation instead of creating a duplicate.
- **FR-027**: Each imported message MUST be attributed to the account its author maps to, MUST keep its original sent time, and MUST be ordered by sent time among existing messages in the same conversation.
- **FR-028**: Imported messages MUST NOT trigger emails, push notifications or unread counts, MUST NOT appear in anyone's Mentions, MUST NOT have edit history, and MUST look exactly like other messages.
- **FR-029**: Reactions, custom emoji used in imported messages, and pinned or starred state MUST carry over where the existing converters support them. If an imported custom emoji has the same name as an existing one, the existing Zulip emoji MUST be kept.
- **FR-030**: Imported message content MUST be rendered by Zulip's standard message renderer. Pre-rendered markup from the archive MUST NOT be trusted.

**Files and outgoing requests**

- **FR-031**: All outgoing requests made for History Import (archive links, file downloads and source APIs) MUST go through the server's standard outgoing-request protections, which block internal and private network addresses. Self-hosted administrators MUST be able to allow specific internal hosts or address ranges, such as an internal Mattermost file store, through the server's existing outgoing-proxy allowlist configuration. The import manager MUST NOT be able to bypass these protections.
- **FR-032**: Files attached to source messages MUST be downloaded during the run, stored as uploads owned by the message sender, and linked from the imported message, counting toward the organization's upload quota. Files referenced on any host that outgoing requests may reach MUST be downloaded, not only those on the source's main file host.
- **FR-033**: Source credentials MUST be sent only to the source's own official service hosts: Slack's file and API hosts for the Slack token, and Microsoft's Graph and SharePoint hosts for Teams credentials. Files on any other host MUST be fetched without credentials.
- **FR-034**: Each file download MUST be retried with backoff. A file that still fails, can't be reached under FR-031, or would exceed the upload quota MUST NOT fail the run. Its message MUST keep the original link, and the file MUST be listed in the completion summary.

**Progress, completion and auditing**

- **FR-035**: While running, the import page MUST show the current phase (downloading archive, converting, downloading files, writing) with counts.
- **FR-036**: The run MUST write messages in batches, so that a restarted run continues after the last fully written batch without duplicating or losing messages.
- **FR-037**: When the import completes or fails, the import manager and all active owners MUST receive a Notification Bot DM. For a completed import, it contains the summary: channels created and merged, accounts created and matched, role changes, messages and files imported, and files not downloaded. For a failed import, it contains the reason.
- **FR-038**: The organization's audit log MUST record when each history import is created, submitted, approved or declined (with who did it), started, and completed, failed or cancelled, with the import's identifier and summary counts. Role changes and account creations made by the import MUST be recorded the same way the organization records them today.
- **FR-039**: The Import history page MUST list past and current imports with status, who started each, who approved it, and its scheduled time, following the layout of the Export organization page.
- **FR-040**: The help center MUST gain an article on importing history into an existing organization. The four existing import-from-* articles MUST link to it instead of telling customers to email support to delete their organization.

### Key Entities *(include if feature involves data)*

- **History import**: One import into an organization. Records the organization, who created it, the source (Slack, Mattermost or Teams), how the archive was provided (upload or link) and where it is, the encrypted source credentials (until a final state is reached), excluded channels, the preview and archive fingerprint, the status (setup, previewing, awaiting approval, approved, running, completed, failed, cancelled, declined), who approved or declined it and when, the scheduled start, progress by phase, when it completed, and the completion summary.
- **Preview**: The figures and lists shown before approval: channels to create, merges, name conflicts, people gaining access to private channels, matched and new people, role changes, volume, date range and warnings.
- **Person mapping**: Links each source person to a Zulip account, either matched or newly created, with the resulting role and active state.
- **Channel mapping**: Links each source channel to a Zulip channel, either merged, created, created under a distinguishing name, or excluded.
- **Completion summary**: Counts of channels created and merged, accounts created and matched, role changes, messages and files imported, and the list of files not downloaded with the reason for each.
- Imported messages, uploads, subscriptions, reactions and accounts are ordinary organization data. No per-message "imported" marker is added.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days of launch, 70% of support requests to import into an existing organization are resolved by the self-serve feature without support staff doing the import.
- **SC-002**: For a workspace with 1 million messages, the median time from starting an import to its completion, excluding time spent waiting for approval or a scheduled start, is under 4 hours.
- **SC-003**: At least 20 Zulip Cloud organizations complete a History Import in the first 30 days after general availability.
- **SC-004**: Fewer than 5% of approved imports fail after their run starts.
- **SC-005**: For an archive link of any size, the preview is available to the import manager within 5 minutes of creating the import, and normally within 2 minutes.
- **SC-006**: In acceptance testing, all imported messages appear in the expected channel, topic or DM conversation, with the correct author and original sent time. No content that existed before the import is deleted or changed, apart from the documented additions: new messages, subscriptions and raised roles.
- **SC-007**: Imported messages produce no notifications: no emails, push notifications or unread counts.
- **SC-008**: No account that was deactivated in Zulip before an import is active afterwards, and no account's role is lower afterwards.
- **SC-009**: No import with an approval requirement starts without owner approval, and no import runs on an archive that differs from the previewed one.
- **SC-010**: In security review, no History Import outgoing request reaches an internal address the server administrator has not allowed, and no source credential is sent to a host outside the source's official service.

## Assumptions

- **Outgoing requests and internal file hosts (decision)**: The PRD (§7.3) proposes a dedicated download session that connects to file hosts directly, bypassing Zulip's outgoing proxy. The spec does not adopt this. Archive links and file URLs come from import managers, who may not be administrators, and from archive contents they control. Connecting directly would let them make the server fetch internal services, including cloud metadata endpoints. The existing data-import download session already goes through the proxy. The pilot failures caused by internal file hosts are instead addressed by the existing self-hosted outgoing-proxy allowlist (FR-031). Zulip Cloud doesn't reach customer private networks, so files there keep their original links and are listed in the summary.
- **Credentials sent only to official hosts (decision)**: The PRD (FR-24/FR-25) sends the Slack bot token with file requests and downloads files from any host. Combining the two would send the token to any host named in the export. The spec sends credentials only to the source's official hosts (FR-033).
- **Archive changes after approval (decision)**: The PRD lets an import manager update the archive link after approval. The spec keeps this but requires the new link to point to the same archive (FR-012). Otherwise owners would be approving one archive and running another.
- **Owner role (decision)**: The PRD maps Slack owners to Organization owner. The spec allows this only when an owner started or approved the import, and lists every role increase in the preview (FR-011, FR-020). This way, an import manager can't use a crafted export to make themselves an owner.
- **Source deactivation (decision)**: §8.2 says source deactivation leads to a deactivated account, and FR-11 says the mapping applies to matched accounts too. Deactivating active Zulip accounts based on source status could lock out owners and people who still use Zulip. So the spec applies source deactivation only to new accounts and never changes a matched account's active state (FR-021). This keeps G4 and avoids the reverse harm.
- **Private channel merges (decision)**: Merging a private source channel into a public Zulip channel would expose private history to the whole organization. That pairing is not merged (FR-023). Merges into private Zulip channels are allowed, and the people who gain access are listed for owner review.
- **Who can be an import manager**: Guests can't manage imports, even if they are in the group, matching how Zulip limits administrative permissions for guests.
- **Visibility of imports**: All import managers and owners can see the list and status of all imports in the organization. Editing is limited as shown in FR-004, and full archive links are visible only to the import's creator and owners.
- **Approval on resubmission**: Approval is tied to the preview and archive fingerprint. Changing the scheduled time, or updating the link to the same archive, doesn't need re-approval. A different archive does.
- **Emoji name conflicts**: Zulip's existing emoji is kept (PRD open question 2, current plan).
- **Dry run**: Out of scope for v1 (PRD open question 1, likely v1.1).
- **Completion announcement**: The completion DM goes only to the import manager and owners, not automatically to the whole organization (PRD open question 3; partners are split). The import manager can send their own "Welcome to your history" announcement.
- **Rocket.Chat**: Out of scope, as are rolling back a completed import, ongoing sync, Slack apps and workflows, Huddles recordings and Mattermost plugin data, and changes to the existing new-organization import flow.
- **Upload quota**: Imported files count toward the organization's upload quota like other uploads.
- **Duplicate imports**: The system doesn't prevent importing the same source workspace twice. It warns in the preview instead, because people may deliberately import in several stages, such as Openfield University's three workspaces.
- **Restarting a failed run**: A failed run can be restarted by an owner and continues from the last written batch. Restarting doesn't need new approval if the archive fingerprint is unchanged.
- **Dependencies**: This feature reuses the existing Slack, Mattermost and Microsoft Teams converters, the existing outgoing-proxy protections and their allowlist configuration, Notification Bot DMs, the organization audit log, group-based permission settings, and the existing sign-in methods (SSO and password reset) for new accounts.
- **Scale targets**: Up to about 120 GB archives, 3 million messages, 400,000 files and 2,300 people per import (from the Halden & Rowe design partner). Up to 8 parallel file downloads per import and 2 concurrent imports per server.
