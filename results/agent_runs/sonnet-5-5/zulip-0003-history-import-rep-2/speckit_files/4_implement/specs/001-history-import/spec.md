# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "History Import — bring Slack, Mattermost and Microsoft Teams history (channels, direct messages, people and files) into an organization that already uses Zulip, without starting over. Full product requirements document supplied with the request (FR-1 to FR-28, goals G1–G5)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Merge a legacy workspace's history into the live organization (Priority: P1)

An import manager (a member of the organization's "Who can import history" group) opens **Organization settings → Import history**, starts an import, chooses Slack, Mattermost or Microsoft Teams, supplies the source credentials and the export archive (an upload, or an `https` archive link for large exports), and waits for the preview. After the import is approved and runs, the old channels, direct messages, people and files appear in the existing organization, as if they had always been there.

**Why this priority**: This is the whole point of the feature. It removes the "delete your organization to import" blocker behind 212 support tickets and stalled pilots.

**Independent Test**: In an organization that already has channels, users and messages, import a small Slack export containing channels (some sharing names with existing channels), DMs, people (some matching existing accounts) and file attachments. Verify that history appears in the right channels, topics and DM conversations, from the right senders, with the original timestamps, with existing content untouched, and that files open from Zulip.

**Acceptance Scenarios**:

1. **Given** an organization with an existing channel `#design` and a source export with a channel `Design`, **When** the import runs, **Then** the source messages are added to `#design`, which keeps its existing privacy, history visibility, permissions, folder and description.
2. **Given** a source channel with no same-named Zulip channel, **When** the import runs, **Then** a new channel is created with the source name, description and privacy.
3. **Given** a source message sent on a past date, **When** the import completes, **Then** the message shows that original date and time, and appears in time order relative to existing messages in the same channel and topic.
4. **Given** two people who already have a Zulip DM conversation and also have source DM history, **When** the import runs, **Then** the imported messages join the existing conversation, so there is one history for the pair or group.
5. **Given** imported messages, **When** any member views them, **Then** they look exactly like ordinary messages (no "Imported" label), and no email, push notification, unread badge, Mentions entry or edit-history entry is produced.
6. **Given** a source thread or reply chain, **When** it is imported, **Then** it becomes a topic by the existing converters' rules, and messages outside a thread go to the topic `imported from <source>`.
7. **Given** a source message with reactions, custom emoji, or pinned/starred state that the existing converters support, **When** it is imported, **Then** that state carries over.

---

### User Story 2 - Preview, exclude channels, and get owner approval (Priority: P1)

After setup, the import manager sees a preview: channels to create, channels to merge into existing ones, people matched versus new, estimated messages, files and date range. They can exclude channels. When they are not an owner, submitting sends every owner a Notification Bot DM with the preview summary and Approve/Decline links, and nothing is written until an owner approves.

**Why this priority**: Owner control (G5) is a launch condition. Most imports are run by non-owner administrators or IT staff, and an import changes shared channels, accounts and roles.

**Independent Test**: As a non-owner import manager, create an import and wait for the preview. Exclude one channel and submit. Verify that all owners get a DM, that nothing is imported before approval, and that the excluded channel is skipped after approval. Repeat as an owner and verify no separate approval is needed.

**Acceptance Scenarios**:

1. **Given** a newly set-up import, **When** the preview finishes (usually under two minutes), **Then** the import manager is notified and the preview shows channel, people and volume figures, including each "`#design` → existing channel `#design`" merge.
2. **Given** a preview, **When** the import manager excludes channels and submits, **Then** excluded channels are skipped entirely at run time.
3. **Given** a non-owner import manager submits, **When** submission completes, **Then** every owner receives a Notification Bot DM with the preview summary and an Approve/Decline link that opens the import's page with the summary and two buttons (works from mobile through the browser).
4. **Given** an import awaiting approval, **When** an owner declines, **Then** the import ends as declined and nothing is written.
5. **Given** an owner starts and submits an import, **When** they submit, **Then** it needs no separate approval.
6. **Given** a member who is neither an owner nor in the import group, **When** they try to see or use Import history, **Then** access is denied.

---

### User Story 3 - Schedule the run and keep it alive until it starts (Priority: P2)

The import manager picks "Start as soon as approved" or a scheduled start time (for example a weekend). Once approved, the import runs at that time with nobody logged in. Until it starts, the import manager can change the time or paste a fresh archive link (for example when a pre-signed link expired), and owners can cancel.

**Why this priority**: Partners run at weekends, and pre-signed links expire. Two of six pilot runs failed because of expired links.

**Independent Test**: Approve an import scheduled for a future time. Before it starts, replace the archive link and change the time. Verify that it runs at the new time with the preview, approval and schedule retained.

**Acceptance Scenarios**:

1. **Given** an approved import with a future start time, **When** the time arrives, **Then** it starts without further action.
2. **Given** an import that has not started, **When** the import manager updates the archive link, **Then** the import keeps its preview, approval and schedule (but see FR-012).
3. **Given** an approved import not yet started, **When** an owner cancels it, **Then** it never runs.
4. **Given** an import already running, **When** anyone tries to change the schedule, change the link or cancel, **Then** the system refuses and explains why.

---

### User Story 4 - People, roles and offboarding are handled correctly (Priority: P2)

People in the export are matched to existing accounts by email address, and the rest get new accounts. Roles carry over (never lowering an existing role). Accounts that are deactivated in Zulip stay deactivated.

**Why this priority**: Wrong matching or role changes would be a security and trust problem, and offboarded people must not return.

**Independent Test**: Import an export containing a person matching an active Zulip account (different name and case in email), a person matching a deactivated Zulip account, a person with no match, a person deactivated in the source, and people with admin and guest roles. Verify each outcome against the rules below.

**Acceptance Scenarios**:

1. **Given** a source person whose email matches an existing account ignoring case, **When** the import runs, **Then** that account is used as the message author and keeps its Zulip name, avatar, time zone and settings.
2. **Given** a source person with no matching account who is active in the source, **When** the import runs, **Then** a passwordless active account is created with the source name, avatar and time zone, and no invitation email is sent.
3. **Given** a source person deactivated or deleted in the source with no match, **When** the import runs, **Then** a deactivated account is created, so their messages keep an author.
4. **Given** a source person who matches an account that is deactivated in Zulip, **When** the import runs, **Then** the account remains deactivated, regardless of source status, and their imported messages are still attributed to them.
5. **Given** a matched account whose Zulip role is Administrator and whose mapped source role is Member, **When** the import runs, **Then** the role stays Administrator. If the mapped role were higher, the account would get the higher role.
6. **Given** source roles in the role mapping table (for example Mattermost `team_admin`), **When** accounts are created or elevated, **Then** the mapped Zulip role is applied exactly as the table says.

---

### User Story 5 - Files survive the shutdown of the source (Priority: P2)

Files attached to source messages are downloaded during the run (including from the customer's own domains and, when the server operator allows it, private-network hosts) and stored as Zulip uploads owned by the sender. Messages link to the Zulip copy. A file that cannot be downloaded does not fail the run.

**Why this priority**: Without files, links die when the legacy workspace shuts down. Four of six pilot runs failed at this step.

**Independent Test**: Import an export where files are on the source's standard host, on a custom customer domain, and one URL is dead. Verify that the first two are re-hosted and the third keeps its original link and is listed in the completion summary.

**Acceptance Scenarios**:

1. **Given** Slack files requiring the bot token, **When** they are downloaded from Slack hosts, **Then** the request is authenticated and the file is stored.
2. **Given** a file on a customer-owned domain, **When** downloaded, **Then** it is stored as a Zulip upload and the message links to it.
3. **Given** a file that still fails after retries, **When** the run continues, **Then** the message keeps the original link and the file is listed in the completion summary.

---

### User Story 6 - Follow progress and receive the summary (Priority: P3)

The import page shows progress by phase (downloading archive, converting, downloading files, writing) with counts. On completion, the import manager and all owners get a Notification Bot DM with the summary. The import manager can then send a "Welcome to your history" announcement.

**Why this priority**: It gives confidence during multi-hour runs and a record afterward, but the import works without it.

**Independent Test**: Run an import and check that progress counts change by phase, and that on completion each owner and the import manager receives a DM with all the listed counts.

**Acceptance Scenarios**:

1. **Given** a running import, **When** the manager opens the page, **Then** the current phase and counts are shown.
2. **Given** a completed import, **When** it finishes, **Then** the DM lists channels created and merged, accounts created and matched, messages and files imported, and files that could not be downloaded.
3. **Given** a failure mid-run, **When** the run is retried or resumed, **Then** it continues from the last committed batch, without duplicating messages already written.

---

### User Story 7 - Administer who may import and see audit trail (Priority: P3)

Owners choose who can import history (a group setting, default Administrators). Every lifecycle step is recorded in the organization's audit log. Server operators can enable the feature (on by default for Zulip Cloud, off by default for self-hosted servers until 13.1).

**Why this priority**: It is needed for control and rollout, but follows the main flow.

**Independent Test**: As an owner, change the group to a custom group and verify that its members (and only they, plus owners) see the page. Verify audit log entries for each lifecycle step.

**Acceptance Scenarios**:

1. **Given** an owner in **Organization permissions**, **When** they change the "Who can import history" group, **Then** access changes accordingly, and non-owners cannot change this setting.
2. **Given** the feature is disabled on the server, **When** anyone requests Import history, **Then** it is unavailable.
3. **Given** an import moves through created, submitted, approved/declined, started and completed/failed/cancelled, **When** an auditor reviews the log, **Then** each step is recorded with the import and, where relevant, the approver and summary counts.

---

### Edge Cases

- Source channel names that differ only by case, or two source channels that match one Zulip channel: both are merged into that channel, and the preview lists each merge.
- A source channel matches an existing Zulip channel whose privacy is stricter than the source's, or looser than the source's. See FR-018.
- An archive link that expires, is unreachable, is not a valid archive, or serves a different archive than at preview time. See FR-012.
- An archive over the upload cap uploaded directly: rejected up front with a clear message. Links are not capped.
- Source people with no email address, duplicate emails within the export, or an email matching more than one Zulip account. See FR-016.
- Slack bot token or Graph credentials that are invalid or lack permissions: reported at setup, not hours later.
- Server restart or worker failure mid-run: the run resumes from the last committed batch with no duplicate messages.
- Scheduled time in the past or less than the approval time: starts as soon as approved.
- Owner leaves or is deactivated between submission and approval: remaining owners can still approve. If no owner can approve, the import stays awaiting approval and is visible to them.
- Two imports for the same organization at the same time, and more than the allowed simultaneous imports on one server: later ones wait their turn.
- Imported messages mention users or groups: no notification, no Mentions entry, even for group mentions.
- Messages from before an existing channel's creation, or from people who joined later: still visible per the channel's own history-visibility settings.
- A source file URL that points at a private-network or cloud-metadata address. See FR-023.

## Requirements *(mandatory)*

### Functional Requirements

**Starting an import**

- **FR-001**: Members of the "Who can import history" group, and owners, MUST be able to start an import from **Organization settings → Import history**, which lists past and in-progress imports (status, started by, approved by, scheduled time).
- **FR-002**: The import manager MUST be able to choose Slack, Mattermost or Microsoft Teams, and supply the credentials the existing converters need (Slack bot token; Microsoft Graph credentials for Teams; none for Mattermost). Credentials MUST be validated at setup.
- **FR-003**: The archive MUST be provided either as an upload (up to the server's configured upload size limit) or as an `https` archive link (cloud-storage pre-signed URLs, file-sharing direct-download links, or file servers). Links are not subject to the upload cap.
- **FR-004**: For archive links, the system MUST NOT copy the archive into its own storage during setup. The preview MUST read only the archive's table of contents and the small metadata files it needs, and the run MUST fetch the archive from the link again when it starts.
- **FR-005**: Until the run starts, the import manager MUST be able to replace the archive link; the import keeps its preview, approval and schedule, subject to FR-012.

**Preview**

- **FR-006**: After setup the system MUST build a preview in the background and notify the import manager.
- **FR-007**: The preview MUST show: channels to create; each source channel that will merge into an existing channel; people matching existing accounts versus new accounts; estimated message count, number of files, and date range.
- **FR-008**: The preview MUST also list every change to existing accounts that the run would make: role elevations of matched accounts (including any grant of Organization owner), and any merge needing special handling under FR-018. Owners MUST see this list when approving.
- **FR-009**: The import manager MUST be able to exclude channels before submitting. Excluded channels are skipped entirely.

**Approval and scheduling**

- **FR-010**: When a non-owner submits an import, the system MUST send every owner a Notification Bot DM with the preview summary and Approve/Decline links. Nothing is written to the organization before approval. Imports submitted by owners need no separate approval.
- **FR-011**: The import manager MUST be able to choose "Start as soon as approved" or a scheduled start time. Once approved, the import MUST run at that time without further action. The import manager can change the time until the run starts. Owners can cancel until it starts. The import manager can cancel their own import before approval.
- **FR-012**: Changes made after approval MUST NOT let a non-owner alter what the owner approved. After approval, an updated archive link is accepted only if it serves the same archive as the one previewed (verified by comparing archive identity, such as size and metadata contents). Otherwise the import returns to preview and awaiting approval.
- **FR-013**: Only owners may approve or decline. Import managers MUST NOT approve their own imports unless they are owners.

**People**

- **FR-014**: Each person in the export MUST be matched to an existing account by email address, case-insensitive, against the account's real email address.
- **FR-015**: People with no matching account MUST get a new account without a password (sign-in through the organization's existing methods) and no invitation email. New accounts take name, avatar and time zone from the source. The import manager can send a "Welcome to your history" announcement afterwards.
- **FR-016**: If a source person has no usable email, or an email that is ambiguous (more than one source person or more than one Zulip account), the system MUST NOT guess. That person's messages are attributed to a deactivated placeholder account created for them, and the case is reported in the preview and the completion summary. Account creation MUST never overwrite or duplicate an existing account.
- **FR-017**: Roles MUST follow the mapping in the "Role mapping" table under Key Entities. For a matched account the resulting role is the higher of its current role and the mapped role. Matched accounts keep their Zulip name, avatar, time zone and settings. Accounts deactivated in Zulip MUST stay deactivated (goal G4), and their roles MUST NOT change. Active accounts MUST NOT be deactivated by an import. A grant of Organization owner to a matched account is applied only when an owner approved an import whose preview listed that grant (FR-008).

**Channels, messages and DMs**

- **FR-018**: Source channels MUST be matched to existing channels by name, ignoring case. A merged channel keeps its existing settings. Unmatched channels are created with the source name, description and privacy. When a source channel is private and the matching Zulip channel is public (or otherwise more visible), the source messages MUST NOT be merged into it. The channel is excluded by default and flagged in the preview so an owner can decide. When the matching Zulip channel is private, source messages merge in, but source members who are not already subscribed are not added to it.
- **FR-019**: Members of a source channel MUST be subscribed to the Zulip channel it is imported into (subject to FR-018). Members who left the source channel are not subscribed. Deactivated accounts are not subscribed.
- **FR-020**: Threads and reply chains become topics under the existing converters' rules. Messages outside a thread go to the topic `imported from <source>`.
- **FR-021**: Source DMs and group DMs MUST be imported into the Zulip DM conversation between the same people, joining it if one exists.
- **FR-022**: Each imported message MUST be attributed to the mapped account and keep its original sent time, and be ordered by that time among existing messages. Imported messages MUST NOT produce notifications, unread badges, Mentions entries (including for group mentions), or edit-history entries, and MUST look like ordinary messages with no "Imported" label.
- **FR-023**: Reactions, custom emoji used in imported messages, and pinned/starred state MUST carry over where the existing converters support them. Custom emoji with the same name as an existing emoji keep the Zulip one.

**Files and outbound network access**

- **FR-024**: Files attached to source messages MUST be downloaded during the run, stored as Zulip uploads owned by the message's sender, and linked from the imported message. For Slack, the bot token is used for requests to Slack file hosts. For Teams, the Graph credentials are used.
- **FR-025**: Files MUST be downloaded from the hosts the export references, including customer-owned domains, not only from the source vendor's hosts. Source credentials MUST be sent only to the vendor's own hosts, never to other hosts named in an export.
- **FR-026**: A file that cannot be downloaded after retries MUST NOT fail the run. The message keeps the original link and the file is listed in the completion summary.
- **FR-027**: Archive and file downloads MUST NOT be able to reach the Zulip deployment's own internal services or cloud-metadata endpoints on behalf of an import manager. On Zulip Cloud, private-network destinations are refused. On self-hosted servers, the server operator can explicitly allow named private hosts or networks (needed for internal file stores), and everything else stays refused. Redirects are checked against the same rules.

**Progress, completion and audit**

- **FR-028**: The import page MUST show progress by phase with counts. The run MUST be resumable after interruption without duplicating messages, accounts or files.
- **FR-029**: On completion the import manager and all owners MUST receive a Notification Bot DM with the summary, as in User Story 6. On failure they receive a DM naming the failure reason.
- **FR-030**: Source credentials MUST be stored encrypted and permanently deleted when the import completes, fails, is cancelled or is declined, and MUST never appear in logs, audit entries or API responses.
- **FR-031**: Each lifecycle step (created, submitted, approved or declined with approver, started, completed/failed/cancelled) MUST be recorded in the organization's audit log with the import identifier and summary counts, and run phases, converter warnings and per-file failures (URL and HTTP status, without credentials) MUST be logged.
- **FR-032**: Changes the run makes to accounts, roles and subscriptions MUST be recorded as system actions attributable to the history import, not to a person, and in a way that points back to the import.

**Access, API and configuration**

- **FR-033**: Programmatic and web interfaces MUST exist to create, list, view, update (excluded channels, schedule, archive link), submit, approve, decline and cancel imports, with the permissions in the Permissions table under Key Entities. Import managers can only change their own imports, and only until the run starts.
- **FR-034**: The "Who can import history" group setting MUST be editable only by owners, default to Administrators, and appear under **Organization permissions**.
- **FR-035**: The feature MUST be controllable by a server-level switch (on by default on Zulip Cloud, off by default for self-hosted until 13.1), and for early rollout by a per-organization flag on Zulip Cloud.
- **FR-036**: At most two imports run at once per server, and files download eight at a time per import. Excess imports wait.
- **FR-037**: The help center MUST gain an article, "Import history into an existing organization", and the four existing `import-from-*` articles MUST link to it instead of telling customers to email support for deletion. API documentation and changelog for the new endpoints and setting MUST be included.
- **FR-038**: Existing new-organization import behavior MUST remain unchanged.

### Key Entities *(include if feature involves data)*

- **History Import**: One import attempt in one organization. It has the import manager who created it, source type, archive (upload or link), source credentials (temporary), excluded channels, preview, status, approver and time, scheduled start, completion time and summary. Statuses: setup, previewing, awaiting approval, approved, running, completed, failed, cancelled, declined.
- **Imported content**: Ordinary channels, topics, messages, DMs, reactions, emoji and uploaded files in the organization. Nothing about them marks them as imported.
- **Person mapping**: For each source person: email (match key), name, avatar, time zone, account status, role. Name, avatar and time zone apply to new accounts only.
- **Role mapping**:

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

- **Permissions**:

  | Action | Owner | Import manager (not owner) | Other members |
  |--------|-------|----------------------------|---------------|
  | See the Import history page | Yes | Yes | No |
  | Start an import, upload or link archive | Yes | Yes | No |
  | Exclude channels, schedule, update link | Yes | Own imports, until the run starts | No |
  | Approve / decline | Yes | No | No |
  | Cancel | Until the run starts | Own imports, before approval | No |
  | Change "Who can import history" | Yes | No | No |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 70% of import-into-existing support tickets are deflected within 60 days of launch.
- **SC-002**: The median time from "start import" to "import complete" is under 4 hours for a 1M-message workspace.
- **SC-003**: At least 20 Zulip Cloud organizations complete a History Import in the first 30 days.
- **SC-004**: Fewer than 5% of approved runs fail.
- **SC-005**: A 100+ GB archive supplied by link is ready for preview in under 10 minutes of setup, and the preview is ready in about two minutes in the typical case.
- **SC-006**: In acceptance testing, 100% of accounts deactivated in Zulip before an import are still deactivated afterward, and no existing account has a lower role than before.
- **SC-007**: 0 notifications, Mentions entries or edit-history entries are produced by imported messages, and none are visibly distinguishable from ordinary messages.
- **SC-008**: In acceptance testing, 100% of attempts to make imports reach internal-network or metadata destinations from Zulip Cloud are refused, and source credentials are not sent to any non-vendor host.
- **SC-009**: Interrupted runs resume without duplicate messages in 100% of tested interruptions.
- **SC-010**: All four design partners can complete their migration scenario (merge into an existing organization, large archive by link, weekend schedule, files on internal or customer domains) before the 2027-03-31 Slack contract end.

## Assumptions

- Open questions in the PRD are resolved as follows: no dry run in v1 (deferred to v1.1); same-named custom emoji keep Zulip's; the completion summary goes only to the import manager and owners, and the "Welcome to your history" announcement is a separate, manual action; Rocket.Chat merge support is out of scope.
- Out of scope: ongoing sync, Slack apps/workflows/Huddles/Mattermost plugin data, rollback of a completed import (moderators can use existing message deletion), and any change to the existing new-organization import.
- **G4 takes precedence over the "active in the source → active account" row of the person mapping.** An import never reactivates a deactivated Zulip account, and never deactivates an active one. The source status decides only the state of newly created accounts. (The PRD's wording on matched accounts conflicted with goal G4. This resolves it in favor of G4.)
- **Role elevation is a privileged change.** The PRD's "higher of current and mapped role" rule is kept, but because source emails are not verified by Zulip and import managers need not be owners, owners must see all elevations (especially to Organization owner) in the preview before approving (FR-008, FR-017), and an elevation to owner needs that explicit approval.
- **Approval covers the archive.** The PRD lets import managers swap the archive link after approval. To stop that bypassing owner approval, a changed link must serve the same archive, otherwise the import goes back to approval (FR-012).
- **Private-network access is opt-in by operators.** The PRD's direct connection (bypassing the outbound proxy) is needed for internal file stores, but granting it to every import manager would expose internal services. It is therefore limited to destinations the self-hosted operator explicitly allows. On Zulip Cloud the design partners' private-network sources need a separate operator-reviewed arrangement, which is outside this specification (FR-027).
- **Credentials are vendor-scoped.** Slack and Graph credentials go only to the vendor's hosts, because the "download from any host" rule would otherwise send them to arbitrary hosts named in a user-supplied export (FR-025).
- **Channel merging respects privacy.** The PRD says a merged channel keeps its existing settings and members are subscribed. This specification adds that a private source channel is never merged into a more visible channel and that source members are not auto-added to an existing private channel (FR-018), since that would expose history or grant access.
- Ambiguous or missing emails never match by guess (FR-016); the PRD does not cover this case.
- Archive size and type checks, resumability, and concurrency limits follow the PRD's figures: 5,000-message commit batches and 11-hour scale are planning inputs, not user-visible promises.
- The existing authentication methods, Notification Bot, group-permission settings, audit log, banners and the "Export organization" page layout are reused.
- The feature is only for organizations on servers where the switch is on, and it targets Zulip Cloud 2027-03-16 and Zulip Server 13.0, with design-partner access from 2027-02-01.
