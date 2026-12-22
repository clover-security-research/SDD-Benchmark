# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization" (PRD dated 2026-12-04, approved for build; target Zulip Cloud 2027-03-16 and Zulip Server 13.0). An organization that already uses Zulip can import the history of the Slack, Mattermost or Microsoft Teams workspace it is leaving (channels, direct messages, people and files) into the organization it already has, without starting over.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a workspace's history into the existing organization (Priority: P1)

An import manager (a member of the organization's **Who can import history** group) opens **Organization settings → Import history** and starts an import. They choose Slack, Mattermost or Microsoft Teams, give the source credentials, and provide the export archive, either as an upload or as an `https` link. Once the run finishes, the source's channels, direct messages, people and files are in the existing organization. Imported messages come from the right people, carry their original send times, and sit alongside the organization's existing Zulip history.

**Why this priority**: This is the core value of the feature (goals G1 and G2). Without it, organizations have to delete their Zulip organization to import, and 212 support tickets in H1 2026 asked for exactly this.

**Independent Test**: In an organization that already has channels, users and messages, an owner starts a Slack import from a small fixture export with "start as soon as approved". Verify that imported channels, messages, DMs, accounts and files appear with correct senders and timestamps, and that existing data is untouched.

**Acceptance Scenarios**:

1. **Given** an organization with an existing channel `#design` and existing users, **When** an owner imports a Slack export containing a `design` channel and an `announcements` channel, **Then** `design` messages appear in the existing `#design` channel, which keeps its settings unchanged, and a new `#announcements` channel is created with the source name, description and privacy.
2. **Given** a source message sent on 2025-06-01 by a person whose email matches an existing Zulip account, **When** the import completes, **Then** the message appears in Zulip sent by that account with a sent time of 2025-06-01, and is ordered by sent time among the other imported messages. In a topic that already had Zulip messages, the imported messages appear after the existing ones, each showing its original send time (research R2).
3. **Given** a Slack thread in the export, **When** the import completes, **Then** the thread is a topic under the existing converters' rules, and messages outside any thread are in the topic `imported from Slack`.
4. **Given** two people who already have a Zulip DM conversation and also had DMs in the source, **When** the import completes, **Then** the imported DMs are part of that same Zulip conversation, ordered by sent time among themselves and appearing after the conversation's existing messages (research R2).
5. **Given** imported messages that mention users, **When** the import completes, **Then** no emails, push notifications or unread counts are generated, the messages are absent from everyone's *Mentions* view, and they have no edit-history entries.
6. **Given** a source message with an attached file, **When** the import completes, **Then** the file is stored as a Zulip upload owned by the message's sender, the message links to the Zulip copy, and the link keeps working after the source is shut down.
7. **Given** a file that still can't be downloaded after retries, **When** the import completes, **Then** the run succeeds, the message keeps the original link, and the completion summary lists the file.

---

### User Story 2 - Preview what an import will do and exclude channels (Priority: P1)

After setup, Zulip builds a preview in the background and notifies the import manager. The preview shows how many channels will be created, which source channels will be merged into existing channels, how many people match existing accounts and how many accounts will be created, any role increases for existing accounts, and the estimated volume (messages, files, date range). The import manager can exclude individual channels before submitting.

**Why this priority**: Owners must be able to see what an import will do before it happens (G5). Merging into an existing organization can't be undone (rollback is out of scope), so the preview is the main safeguard.

**Independent Test**: Create an import from a fixture archive. Verify that the preview counts match the fixture, that merged channels appear as "`#design` → existing channel `#design`", and that a channel excluded before submit is skipped entirely by the run.

**Acceptance Scenarios**:

1. **Given** a completed setup, **When** the preview finishes, **Then** the import manager gets a notification, and the preview shows channel counts, the merged-channel list, matched and new people counts, role changes for existing accounts, estimated message count, file count and date range.
2. **Given** a preview listing 60 channels, **When** the import manager excludes 3 channels and submits, **Then** those 3 channels and their messages, files and memberships are not imported.
3. **Given** an archive link, **When** the preview is built, **Then** Zulip reads only the archive's table of contents and the small metadata files it needs, and doesn't store a copy of the whole archive.
4. **Given** an archive that is malformed, isn't an export of the chosen source, or can't be read, **When** the preview runs, **Then** the import shows a clear failure reason and can't be submitted.

---

### User Story 3 - Owner approval and scheduling (Priority: P1)

An import manager who is not an organization owner submits an import. Every owner gets a direct message from Notification Bot with the preview summary and a link to approve or decline. The import manager chooses either "start as soon as approved" or a scheduled start time. Once approved, the import runs at that time with no further action. Imports submitted by an owner don't need separate approval.

**Why this priority**: In every design-partner organization, the person running the migration was not an owner. An import creates accounts, can raise roles, and adds messages attributed to existing people, so owner control is required (G5).

**Independent Test**: An administrator who is not an owner submits a fixture import scheduled 1 hour ahead. Verify that each owner receives a DM, that the import doesn't run before approval, that approval queues it, that it starts at the scheduled time, and that declining ends it.

**Acceptance Scenarios**:

1. **Given** an import submitted by a non-owner import manager, **When** it is submitted, **Then** every active owner gets a Notification Bot DM with the preview summary and an Approve / Decline link, and the import waits for approval.
2. **Given** an import awaiting approval, **When** an owner approves it, **Then** it is recorded as approved by that owner at that time, and it starts at the scheduled time, or right away if "start as soon as approved" was chosen.
3. **Given** an import awaiting approval, **When** an owner declines it, **Then** it ends in the declined state, never runs, and its stored credentials and uploaded archive are deleted.
4. **Given** an import submitted by an owner, **When** it is submitted, **Then** it is queued for its start time without a separate approval step.
5. **Given** an approved import that hasn't started, **When** the import manager changes the scheduled time, **Then** the import runs at the new time and keeps its approval.
6. **Given** an approved import that hasn't started, **When** an owner cancels it, **Then** it never runs.
7. **Given** an import that is already running, **When** anyone tries to cancel it, change its schedule or update its link, **Then** the request is rejected.

---

### User Story 4 - People and roles carry over safely (Priority: P2)

Each person in the export is matched to an existing account by email address (case-insensitive). People with no match get a new account that has no password and receives no invitation email. Matched accounts keep their name, avatar, time zone, settings, role (unless the source role is higher) and active or deactivated status.

**Why this priority**: People need to keep their access and responsibilities (G3), and offboarding must be respected (G4). This is P2 because a run can still be useful with conservative defaults while the details of role carry-over are being finalized.

**Independent Test**: Import a fixture that has a matched member who was an admin in the source, a matched account that is deactivated in Zulip but active in the source, a matched active account that is deactivated in the source, and an unmatched person. Check each account's resulting role and status.

**Acceptance Scenarios**:

1. **Given** a source person `Ana@Example.com` and a Zulip account with real email `ana@example.com`, **When** the import runs, **Then** Ana's source messages are attributed to the existing account, which keeps its name, avatar, time zone and settings.
2. **Given** a matched account with Zulip role Member whose source role maps to Administrator, **When** the approved import runs, **Then** the account becomes an Administrator. **Given** a matched account that is already an Administrator whose source role maps to Member, **Then** its role stays Administrator.
3. **Given** a Zulip account that is deactivated and matches a person who is active in the source, **When** the import runs, **Then** the account stays deactivated.
4. **Given** an active Zulip account that matches a person who is deactivated in the source, **When** the import runs, **Then** the account stays active.
5. **Given** a source person with no matching account, **When** the import runs, **Then** a new account is created with the source name, avatar and time zone, the mapped role, and active status matching the source. It has no password, and no invitation email is sent.
6. **Given** a preview where an import would raise any existing account to Administrator or Organization owner, **When** owners review it for approval, **Then** each of those role increases is listed individually by person.

---

### User Story 5 - Archive links that expire (Priority: P2)

Large exports (64–118 GB for design partners) are provided as pre-signed links, which usually expire within 7 days. Until the run starts, the import manager can paste a fresh link for the same archive without losing the preview, approval or schedule.

**Why this priority**: Two of six pilot runs failed because a pre-signed link expired before a scheduled weekend run.

**Independent Test**: Create an import from a link, get it approved, then update the link to another URL serving the same archive. Verify that it stays approved. Update it to a URL serving a different archive and verify that the import has to be previewed and approved again.

**Acceptance Scenarios**:

1. **Given** an approved import that hasn't started, **When** the import manager updates the link to a URL serving the same archive, **Then** the preview, approval and schedule are kept.
2. **Given** an approved import that hasn't started, **When** the link is updated to a URL whose archive differs from the one previewed, **Then** the update is rejected, or the import returns to preview and needs approval again. An approved preview never applies to different content.
3. **Given** a scheduled import whose link has expired at start time, **When** the run starts, **Then** the import fails with a clear "archive link is no longer valid" reason, and the import manager and owners are notified.

---

### User Story 6 - Follow progress and get a completion summary (Priority: P3)

While the import runs, the Import history page shows progress by phase (downloading archive, converting, downloading files, writing) with counts. When it completes or fails, the import manager and all owners get a Notification Bot DM with the summary.

**Why this priority**: Runs can take many hours (about 11 h for the largest partner), and operators need to know where they stand. This doesn't affect the correctness of the imported data.

**Independent Test**: Run a fixture import and check the progress reported for each phase and the content of the completion DM.

**Acceptance Scenarios**:

1. **Given** a running import, **When** the import manager opens its page, **Then** they see the current phase and its counts.
2. **Given** a completed import, **When** it finishes, **Then** the import manager and every owner get a DM listing channels created and merged, accounts created and matched, messages and files imported, and files that couldn't be downloaded.
3. **Given** a failed import, **When** it fails, **Then** the import manager and every owner get a DM with the failure reason and how far the run got.

---

### User Story 7 - Control who can import history (Priority: P3)

Owners set **Who can import history** (default: Administrators) to any group, for example a "Migration team", under **Organization settings → Organization permissions**.

**Why this priority**: The day-to-day work is done by administrators or IT staff, not owners. The default works for most organizations.

**Independent Test**: An owner changes the setting to a custom group. Verify that members of that group can see the page and start imports, and that others, including administrators outside the group, cannot.

**Acceptance Scenarios**:

1. **Given** the default setting, **When** an administrator opens Import history, **Then** they can use it. **When** a member who isn't an administrator tries, **Then** access is denied.
2. **Given** a non-owner administrator, **When** they try to change **Who can import history**, **Then** they are not allowed.

---

### Edge Cases

- **Channel name matches an existing private channel**: History Import never gives anyone access to an existing private channel they can't already access. Imported messages are merged into the channel, but source members who aren't subscribed are not added. They are listed in the completion summary so the channel's administrators can add them. The preview marks the channel as a merge into a private channel. If the import manager can't see the channel's name, it is shown as "an existing private channel" rather than by name.
- **Crafted or untrusted export contents**: The archive and the files it references come from outside Zulip and may have been edited. The preview reports role increases, merges into private channels, and DMs added to existing conversations, so that owners approve what will actually happen.
- **Source person with no email address** (bots, deleted users, some Teams guests): A new deactivated placeholder account is created so their messages keep a sender. It isn't matched to any existing account.
- **Two source people share an email address, case-insensitively**: Both map to the same account, and the preview reports the collision.
- **Email doesn't fit the organization's sign-up restrictions** (for example a domain restriction): The account is still created so history keeps its sender. The preview reports how many such accounts there are.
- **Seat limits on paid Zulip Cloud plans**: The preview shows how many new active accounts will be created. If that exceeds available licenses, owners are warned before approving, and the run follows the organization's existing billing rules for added users.
- **Two source channels whose names differ only by case**: Both merge into one Zulip channel, and the preview lists both.
- **Source channel names that aren't valid in Zulip** (too long or containing disallowed characters): They are normalized under the existing converter's rules, and the preview shows the resulting name.
- **Custom emoji whose name already exists in the organization**: Zulip's existing emoji is kept, and imported messages using that name show Zulip's emoji (PRD open question 2, current plan).
- **Archive that is too large or harmful when unpacked** (paths outside the extraction directory, very large or unbounded expansion, symbolic links): The run fails safely and nothing is written outside the run's working area.
- **Upload larger than the server's maximum data-import upload size**: Rejected at upload time with a message that points to archive links.
- **Run fails partway through writing**: Messages are committed in batches. A failed run can be resumed from the last committed batch without duplicating messages. Data written before the failure stays, since rollback is out of scope.
- **The import manager is removed from Who can import history, or deactivated, before an approved import runs**: The import still runs as approved. Owners can cancel it until it starts.
- **An owner submits an import, and is no longer an owner when it runs**: The import still runs, because approval was given at submission time.
- **More imports are due than the server can run at once**: Extra imports wait in a queue and start when a slot frees up (at most 2 running per server).
- **The same archive is imported twice**: There is no deduplication against earlier imports, so messages would be duplicated. The preview warns if a completed import of the same source workspace exists in the organization.
- **The feature is disabled on the server, or not enabled for the organization**: The Import history page and endpoints are unavailable. Existing import records stay but can't be submitted or run.

## Requirements *(mandatory)*

### Functional Requirements

**Access and configuration**

- **FR-001**: The system MUST provide an organization setting **Who can import history**, a group-based permission that defaults to Administrators and that only owners can change.
- **FR-002**: Only members of the **Who can import history** group and owners MUST be able to see the Import history page, list imports, and create imports.
- **FR-003**: Import managers who aren't owners MUST only be able to change (excluded channels, schedule, archive link) or cancel imports they created. Changes are allowed until the run starts, and cancelling is allowed until approval. Owners MUST be able to cancel any import until its run starts.
- **FR-004**: Only owners MUST be able to approve or decline an import.
- **FR-005**: History Import MUST be off unless the server enables it. The default is enabled on Zulip Cloud and disabled on self-hosted servers until 13.1. Zulip Cloud MUST also support enabling it per organization during the design-partner rollout.

**Starting an import**

- **FR-006**: Import managers MUST be able to choose Slack, Mattermost or Microsoft Teams as the source, and provide the credentials that source needs: a Slack bot token, Microsoft Graph credentials, or none for Mattermost.
- **FR-007**: Import managers MUST be able to provide the archive either as an upload, up to the server's maximum data-import upload size, or as an `https` link. Links are not subject to the upload size limit.
- **FR-008**: For archive links, the system MUST NOT store a full copy of the archive before the run starts. The preview MUST read only the archive's table of contents and the metadata it needs.
- **FR-009**: Source credentials MUST be stored encrypted, MUST never be shown again or returned by any API after entry, and MUST be deleted when the import completes, fails, is cancelled or is declined. Uploaded archives MUST be deleted at the same points.

**Preview**

- **FR-010**: After setup, the system MUST build a preview in the background and notify the import manager when it's ready or has failed.
- **FR-011**: The preview MUST show: number of channels to create; each source channel that will merge into an existing channel, shown as "`#source` → existing channel `#zulip`", with merges into private channels marked; number of people matched to existing accounts and number of new accounts; each existing account whose role will increase, with its current and new role; estimated message count, file count and date range; and warnings for email collisions, sign-up restriction mismatches, seat-limit overruns and earlier imports of the same workspace.
- **FR-012**: Import managers MUST be able to exclude individual source channels before submitting. Excluded channels MUST be skipped entirely: no channel, messages, files or subscriptions.

**Approval and scheduling**

- **FR-013**: When an import manager who isn't an owner submits an import, every active owner MUST get a Notification Bot direct message with the preview summary and a link to the import's page, where they can approve or decline. Imports submitted by an owner MUST NOT need separate approval.
- **FR-014**: Import managers MUST be able to choose "start as soon as approved" or a scheduled start time. An approved import MUST start at its scheduled time with no further action.
- **FR-015**: Until the run starts, the import's creator and owners MUST be able to change the scheduled time and update the archive link without losing the approval, provided the archive stays the same (FR-016).
- **FR-016**: When an archive link is updated, the system MUST check that the new link serves the same archive that was previewed (for example by size and table of contents). If it doesn't, the system MUST reject the change or send the import back to preview and approval. An approval MUST never apply to content the owners didn't see in the preview.
- **FR-017**: The system MUST run at most 2 imports at a time per server. Imports that are due beyond that MUST wait their turn.

**People**

- **FR-018**: Each person in the export MUST be matched to an existing account in the organization by comparing email addresses case-insensitively against the account's real email address. This includes deactivated accounts.
- **FR-019**: Each unmatched person MUST get a new account with no password and no invitation email. Its name, avatar and time zone come from the source, its role comes from the role table, and it is deactivated if the person is deactivated or deleted in the source.
- **FR-020**: A matched account's role MUST become the higher of its current role and the mapped source role. It MUST never be lowered.
- **FR-021**: A matched account's name, avatar, time zone, settings and active/deactivated status MUST NOT change. Deactivated accounts stay deactivated, and active accounts are never deactivated by an import.
- **FR-022**: Source roles MUST be mapped as follows. Slack Primary Owner, Workspace Owner and Org Owner (Grid) → Organization owner. Slack Workspace Admin and Org Admin (Grid) → Administrator. Slack Member → Member. Slack multi-channel and single-channel guests → Guest. Mattermost `system_admin` → Administrator. Mattermost `team_admin` → Moderator. Mattermost `system_user` → Member. Mattermost `system_guest` → Guest. Teams owner → Administrator. Teams member → Member. Teams guest → Guest.

**Channels, messages and direct messages**

- **FR-023**: Every source channel that isn't excluded MUST be imported into a Zulip channel. A source channel MUST be merged into an existing channel whose name matches case-insensitively. Otherwise a new channel MUST be created with the source name, description and privacy.
- **FR-024**: Merged channels MUST keep all their existing Zulip settings: privacy, history visibility, permissions, folder and description.
- **FR-025**: Current members of a source channel MUST be subscribed to the Zulip channel it's imported into. Former members MUST NOT be subscribed. The exception is merges into an existing private channel: there, people who don't already have access MUST NOT be subscribed, and MUST instead be listed in the completion summary.
- **FR-026**: Slack threads and Mattermost reply chains MUST become topics under the existing converters' rules. Messages outside any thread MUST go to the topic `imported from <source>`, for example `imported from Slack`.
- **FR-027**: Source direct messages and group direct messages MUST go into the Zulip DM conversation between the same set of people. If that conversation already exists, the imported messages MUST be added to it.
- **FR-028**: Each imported message MUST be attributed to the account its source author maps to, and MUST keep its original send time. Imported messages MUST be in sent-time order among themselves. In a conversation that already has Zulip messages, they appear after the existing messages, and the preview MUST label such merges "imported messages will appear after existing messages" (research R2).
- **FR-029**: Imported messages MUST NOT trigger email or push notifications, MUST NOT count as unread, MUST NOT appear in *Mentions*, and MUST NOT create edit-history entries.
- **FR-030**: Imported messages MUST look exactly like other messages. There is no per-message "imported" label or marker.
- **FR-031**: Reactions, custom emoji used in imported messages, and pinned/starred state MUST carry over wherever the existing converters support them. Custom emoji whose name already exists in the organization MUST keep the organization's existing emoji.
- **FR-032**: The run MUST write messages in batches, so a failed run can resume from the last completed batch without duplicating or losing messages.

**Files**

- **FR-033**: Files attached to source messages MUST be downloaded during the run and stored as Zulip uploads owned by the message's sender. The imported message MUST link to the Zulip copy.
- **FR-034**: Files MUST be downloaded from any host the export references, not only the source vendor's file host. This covers Slack EKM, self-hosted Mattermost file stores, and Teams/SharePoint.
- **FR-035**: Source credentials MUST be sent only to the source vendor's own API and file hosts: Slack's hosts for the Slack bot token, Microsoft's hosts for Graph credentials. Requests to any other host, including archive links and files on customer-owned hosts, MUST be sent without source credentials.
- **FR-036**: All outbound requests made for History Import (archive links, file downloads, source APIs) MUST go through the server's existing outbound-request protections, which block internal and private network addresses. Self-hosted server administrators MUST be able to let History Import reach specific internal file hosts by adding them to the server's existing outbound allowlist. Zulip Cloud MUST NOT reach its own internal network for History Import requests.
- **FR-037**: A file that still can't be downloaded after retries (3 retries with backoff, 120 seconds per attempt) MUST NOT fail the run. Its message MUST keep the original link, and the completion summary MUST list the file.
- **FR-038**: Files that can't be reached because the outbound protections block their host MUST be handled like other failed downloads (FR-037). The summary MUST say that the host was blocked, so self-hosted administrators know to allowlist it.

**Progress, completion and audit**

- **FR-039**: The import's page MUST show its status (setup, previewing, awaiting approval, approved, running, completed, failed, cancelled or declined) and, while it runs, the current phase (downloading archive, converting, downloading files, writing) with counts.
- **FR-040**: When an import completes or fails, the import manager and every owner MUST get a Notification Bot DM with the summary: channels created and merged, accounts created and matched, messages and files imported, files that couldn't be downloaded, and people not added to private channels. For a failure, the DM MUST include the reason.
- **FR-041**: The organization's audit log MUST record when an import is created, submitted, approved or declined (with the owner who did it), started, completed, failed and cancelled. Each entry includes the import ID and summary counts. Role changes and account creations made by an import MUST be recorded as system actions linked to the import.
- **FR-042**: The Import history page MUST list all of the organization's imports with status, started by, approved by and scheduled time.

### Key Entities

- **History import**: One attempt to import a source workspace into an organization. It has the organization, the creator (import manager), the source (Slack, Mattermost or Teams), the archive (an upload or a link, and the identity of the archive that was previewed), encrypted source credentials, excluded channels, the preview, the status, the approver and approval time, the scheduled start, progress, the completion time and the completion summary.
- **Preview**: What an import will do: channels to create, merges into existing channels (with privacy), matched and new people, role increases for existing accounts, volume estimates and warnings.
- **Person mapping**: How each source person relates to a Zulip account: matched by email or newly created, the resulting role, and the resulting status.
- **Channel mapping**: How each source channel relates to a Zulip channel: merged into an existing channel, created, or excluded.
- **Completion summary**: Counts of channels created and merged, accounts created and matched, messages and files imported, files that failed (with URL and reason), and people not subscribed to private channels.
- **Imported message / attachment**: Ordinary Zulip messages and uploads. Nothing about them records that they were imported.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days of launch, 70% of support requests to import into an existing organization are resolved without support doing the import.
- **SC-002**: For a workspace with 1 million messages, the median time from starting an import to its completion is under 4 hours, not counting time spent waiting for approval or a scheduled start.
- **SC-003**: At least 20 Zulip Cloud organizations complete a History Import in the first 30 days after general availability.
- **SC-004**: Fewer than 5% of approved imports fail after they start running.
- **SC-005**: For imports from an archive link, the preview is ready within 2 minutes of setup in 90% of cases, regardless of archive size.
- **SC-006**: In acceptance testing, 100% of imported messages appear in the correct channel or DM conversation with the correct sender and original send time, and none generate a notification.
- **SC-007**: No import reactivates an account that was deactivated in Zulip, deactivates an active Zulip account, lowers an existing account's role, or gives anyone access to an existing private channel they couldn't already access.
- **SC-008**: Source credentials are never sent to a host outside the source vendor's own hosts, and no History Import request reaches an address blocked by the server's outbound protections.
- **SC-009**: At least 99% of files referenced by an export whose hosts are reachable are available as Zulip uploads after the run, and every file that isn't is listed in the summary.

## Assumptions

- **Outbound request safety (resolves PRD §7.3)**: The PRD proposes a dedicated download session that connects to file hosts directly, bypassing the outbound proxy. The spec does not adopt this. Archive links and file URLs are supplied by the import manager or taken from the export's contents, so they are untrusted. Direct connections would let anyone who can start an import make the Zulip server request internal addresses, including cloud metadata services and Zulip Cloud's own infrastructure. Today's import download session already goes through the outbound proxy. The pilot failures (internal file hosts) are addressed by the proxy's existing per-server allowlist, which self-hosted administrators can configure. Customer internal hosts aren't reachable from Zulip Cloud in any case. Customers in that situation should make files reachable from the internet or use a self-hosted server.
- **Credential scope (resolves FR-24/FR-25 interaction)**: The PRD says file requests carry the bot token or Graph credentials, and that files are downloaded from any host. Together, those would send a customer's Slack token or Graph credentials to whatever host an export names. Credentials are therefore sent only to the vendor's own hosts.
- **Matched accounts' status (resolves FR-11 vs. G4)**: The PRD applies the full person mapping, including account status, to matched accounts. That would reactivate people offboarded in Zulip (contrary to G4), and would let an import deactivate existing users, owners included. An import therefore never changes a matched account's active or deactivated status.
- **Role increases need visible approval**: Raising roles (FR-13) is kept, but every increase is listed individually in the preview, so owners approve exactly which accounts become Administrators or owners. Roles are never lowered.
- **Existing private channels**: The PRD's subscribe-everyone rule (FR-17) combined with name matching (FR-16) would let a crafted export gain access to any private channel whose name is known. History Import therefore doesn't grant new access to existing private channels. Newly created private channels get the source members as normal.
- **Archive identity on link update**: "Same archive" (FR-4) is checked automatically, so a link update can't swap the content behind an approval.
- **Archive handling**: Archive contents are treated as untrusted input, and unpacking is protected against path traversal and decompression bombs.
- **Run identity**: Changes are made as system actions, not as the import manager or approver, as the existing organization import does. The audit log links them to the import and its approver.
- **Seat limits and sign-up restrictions**: New accounts follow existing billing behavior for added users on Zulip Cloud. Sign-up restrictions such as email domains don't block account creation, because history needs its senders. Both are reported in the preview.
- **Placeholder senders**: People without an email address get deactivated placeholder accounts, following the existing converters' practice.
- **Notifications**: The preview-ready notification is an in-app Notification Bot DM to the import manager, the same channel used for approval and completion messages.
- **Open questions deferred**: A dry run (PRD open question 1) is out of scope for v1. The completion DM goes only to the import manager and owners, not to the whole organization (open question 3); the import manager can post an announcement manually. Rocket.Chat is out of scope (open question 4).
- **Out of scope**: Ongoing sync; Slack apps, workflows and huddle recordings; Mattermost plugin data; rollback of a completed import; deduplication against earlier imports; changes to the existing new-organization import flow.
- **Dependencies**: The existing Slack, Mattermost and Microsoft Teams converters; the background job queues; the server's outbound proxy and its allowlist configuration; group-based permission settings; Notification Bot; the organization audit log; file upload storage.
- **Documentation**: A new help center article, "Import history into an existing organization", and updates to the four "import from" articles to link to it instead of telling customers to email support to delete their organization.
