# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import` (no git branch was created; the spec directory name is independent of branches)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "History Import — bring Slack, Mattermost and Microsoft Teams history (channels, direct messages, people and files) into an existing Zulip organization without starting over. Source: approved PRD dated 2026-12-04 (targets Zulip Cloud 2027-03-16 and Zulip Server 13.0)."

## Background

Today every data import creates a *new* organization, so a team that has piloted Zulip for weeks, with real conversations, configured channels, groups, custom emoji and integrations, must have its organization deleted by support before it can import its old workspace. About 212 support tickets in H1 2026 asked to import into an existing organization, and "we'd lose our Slack history" is the most common reason a pilot stalls. Design partners (a manufacturer migrating from Mattermost, a law firm migrating from Slack Enterprise Grid, a clinic network migrating from Microsoft Teams, and a university merging three Slack workspaces) all need the same thing: keep the Zulip organization they have and add the legacy history to it, then shut the legacy workspace down.

Non-goals: ongoing sync; importing Slack apps, workflows, Huddles recordings or Mattermost plugin data; Rocket.Chat merge support; rolling back a completed import; changing the existing new-organization import flow; a "dry run" mode; automatically announcing completion to the whole organization.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a legacy workspace's history into my existing organization (Priority: P1)

An organization owner (or import manager) chooses a source (Slack, Mattermost or Microsoft Teams), provides the export archive and any source credentials, reviews what will happen, and starts the import. When it finishes, the legacy channels, direct messages, people and files are part of the existing organization, shown in the right places, from the right people, at their original times.

**Why this priority**: This is the whole feature; without it nothing else has value. It removes the "delete your organization first" blocker.

**Independent Test**: With an organization that already has channels, members and messages, import a small Slack, Mattermost and Teams export (separately) as an owner and verify that history appears in matching/new channels and DM conversations, attributed correctly, in chronological order with existing messages, with no notifications, and that existing content is untouched.

**Acceptance Scenarios**:

1. **Given** an organization with existing channels and messages and a valid export, **When** an owner creates, submits and runs an import, **Then** no new organization is created, the organization stays usable throughout, and the imported history is present when the run completes.
2. **Given** a source channel `#Design` and an existing Zulip channel `#design`, **When** the import runs, **Then** the source messages are added to the existing `#design` channel and its privacy, history visibility, permissions, folder and description are unchanged.
3. **Given** a source channel with no same-named Zulip channel, **When** the import runs, **Then** a channel is created with the source name, description and privacy.
4. **Given** imported and existing messages in the same channel and topic, **When** a member views or searches that topic, **Then** messages appear in order of original sent time and imported messages look exactly like any other message (no "Imported" badge or label).
5. **Given** a source thread or reply chain, **When** imported, **Then** it becomes a topic using the existing converters' thread rules; messages outside a thread go to the topic `imported from <source>`.
6. **Given** a source direct message or group direct message between people who already have a Zulip conversation, **When** imported, **Then** the messages join that existing conversation so each pair or group has one history.
7. **Given** imported messages that contain mentions (including group and everyone-style mentions), **When** the run completes, **Then** no emails, push notifications or unread indicators are produced, nothing appears in anyone's *Mentions*, and no edit-history entries exist.
8. **Given** reactions, custom emoji used in imported messages, and pinned/starred state that the existing converters support, **When** imported, **Then** they carry over; a custom emoji whose name matches an existing realm emoji keeps the existing Zulip emoji.

---

### User Story 2 - Preview the import and exclude channels before committing (Priority: P1)

After setup, the import manager sees a preview summarizing what the import will do so they and the owners can decide before anything is written, and can exclude channels they don't want.

**Why this priority**: Owner control (G5) depends on an accurate preview; it also catches wrong-archive mistakes cheaply.

**Independent Test**: Create an import from a known archive and verify the preview numbers and merge list against the archive and the organization's actual state; exclude a channel and verify it is skipped by the run.

**Acceptance Scenarios**:

1. **Given** a newly created import, **When** setup finishes, **Then** a preview is built in the background (usually under two minutes) and the import manager is notified.
2. **Given** a preview, **Then** it shows: channels to be created; source channels to be merged, each shown as "`#design` → existing channel `#design`"; people matching existing accounts and new accounts to be created (distinguishing new *active* accounts from new deactivated ones); the estimated message count, number of files to download and date range; and every role promotion and new owner/administrator it will cause.
3. **Given** a source private channel that would merge into an existing non-private Zulip channel, **Then** the preview shows it is *not* merged but created as a separate private channel (see FR-018).
4. **Given** the import manager excludes channels before submitting, **When** the import runs, **Then** excluded channels' messages, memberships and files are skipped entirely.
5. **Given** an archive that is unreadable, not the selected source's format, or has invalid credentials, **When** setup or preview runs, **Then** the import manager sees a clear, actionable error and can correct the link, upload or credentials without creating a new import.

---

### User Story 3 - Owner approval and scheduled start (Priority: P1)

When an import manager who isn't an owner submits an import, every owner is asked to approve or decline it. The manager chooses to start as soon as approved or at a scheduled time (for example, a weekend night). An approved import runs on schedule with nobody logged in.

**Why this priority**: In every design partner the work is done by non-owners, so approval is what makes delegating the permission safe.

**Independent Test**: As an administrator in the import-manager group, submit an import; verify owners receive the DM, that approve/decline works for owners only, and that the run starts at the scheduled time without interaction.

**Acceptance Scenarios**:

1. **Given** a non-owner import manager submits an import, **Then** every active owner receives a Notification Bot direct message with the preview summary and an Approve / Decline link; the link opens the import's page where an authenticated owner decides (the link itself changes nothing).
2. **Given** an import started by an owner, **When** submitted, **Then** it needs no separate approval.
3. **Given** several owners, **When** one approves or declines, **Then** later decisions by other owners are rejected with a message showing the existing decision, and approver and time are recorded.
4. **Given** an approved import with a scheduled start, **When** that time arrives, **Then** it runs without further action; with "start as soon as approved" it starts once approved (subject to capacity).
5. **Given** an approved, not-yet-running import, **When** the manager changes the scheduled time or updates the archive link, **Then** the preview, approval and schedule are kept — except that if the new link's archive does not match the previewed archive, the import returns to preview and needs approval again.
6. **Given** a pre-signed archive link that expired, **When** the manager uses **Update link** with a fresh link to the same archive, **Then** the import proceeds without a new preview or approval.
7. **Given** a scheduled time that has already passed when approval arrives, **Then** the import does not silently start outside the intended window: the manager is notified and must choose a new time or an immediate start.
8. **Given** an import not yet started, **Then** owners can cancel it (until the run starts) and the manager can cancel their own import before approval.

---

### User Story 4 - People are matched safely and keep their access (Priority: P2)

Each person in the export is matched to an existing account by email or gets a new account, so that history is attributed correctly, people keep access to the conversations they had, and source-workspace administrators can keep administering where appropriate — without reactivating offboarded people or exposing existing private content.

**Why this priority**: Attribution and access are core to history that "reads as if it had always been in Zulip", and mistakes here are security-relevant.

**Independent Test**: Run an import whose export contains a mix of matching/new/deactivated people and roles against an organization with deactivated users, guests and a private channel; verify results against the rules below.

**Acceptance Scenarios**:

1. **Given** a person whose email matches an existing account (case-insensitively, against the real email address even when emails are hidden from other users), **Then** messages are attributed to that account and its name, avatar, time zone and settings are unchanged.
2. **Given** a person with no matching account, **Then** an account is created without a password and no invitation email is sent; the person can sign in via the organization's existing methods (SSO or Forgot password); name, avatar, time zone and role come from the source.
3. **Given** a matched account that is currently deactivated in Zulip, **Then** it stays deactivated even if active in the source, its role is unchanged, and it is not subscribed to channels; its messages are still attributed to it.
4. **Given** a person deactivated or deleted in the source with no matching account, **Then** a deactivated account is created so their messages keep an author; a deactivated source account never promotes anyone.
5. **Given** a matched active account, **Then** its role becomes the higher of its current role and the mapped source role (owner > administrator > moderator > member > guest), never lower, using the role table in Assumptions.
6. **Given** an import started by a non-owner that would create or promote any owner, **Then** the preview and approval DM list those promotions explicitly so the approving owner sees them.
7. **Given** members of a source channel merged into an existing public channel, **Then** active members are subscribed; members who left the source channel are not.
8. **Given** a source channel merged into an existing *private* Zulip channel, **Then** nobody gains access to that channel's existing content: only people already subscribed see the imported messages, and the preview reports how many source members were therefore not subscribed.
9. **Given** an export person with no usable email, or whose email the organization's email restrictions disallow, **Then** their messages keep an author through a deactivated placeholder account and the preview counts these people.

---

### User Story 5 - Files are preserved in Zulip (Priority: P2)

Files attached to source messages are copied into Zulip so links keep working after the legacy workspace shuts down, including files on the customer's own domains or private network.

**Why this priority**: Legal/business preservation is the main driver; 4 of 6 pilot runs failed at this step.

**Independent Test**: Import an export whose files are on the source's own host and on a customer-hosted domain; verify they become Zulip uploads owned by the sender and message links point to them. Make some files unavailable and verify the run still completes.

**Acceptance Scenarios**:

1. **Given** a file attached to a source message, **Then** it is stored as a Zulip upload owned by the message sender and the message links to the Zulip copy, with normal visibility rules for that channel or conversation.
2. **Given** Slack files that require the bot token, or Teams files that require Microsoft credentials, **Then** those credentials are sent only to the matching source provider's hosts, never to other hosts referenced in the export.
3. **Given** files on customer-owned domains (Slack EKM, Mattermost's own file store, SharePoint), **Then** they are downloaded as well, not left as plain links.
4. **Given** a file that cannot be downloaded after retries, exceeds the maximum upload size, or would exceed the organization's storage limit, **Then** the run does not fail, the message keeps the original link, and the completion summary lists the file.
5. **Given** a file or archive host on a private network, **Then** it is reachable only when the server administrator has explicitly allowed that host; hosts that are never allowed include loopback, link-local/cloud-metadata addresses and the server's own internal services. Redirects are subject to the same rules.

---

### User Story 6 - Follow progress and receive a summary (Priority: P3)

The import manager and owners can see which phase an import is in, and receive a summary on completion (or a failure notice).

**Why this priority**: Runs take hours; without visibility, partners will file support tickets.

**Independent Test**: Run an import and verify phase progress with counts on the Import history page, the completion DM contents, and the failure DM when a run is forced to fail.

**Acceptance Scenarios**:

1. **Given** a running import, **Then** the page shows progress by phase (downloading archive, converting, downloading files, writing) with counts, and its queue position if waiting for capacity.
2. **Given** completion, **Then** the manager and all owners receive a Notification Bot DM with channels created and merged, accounts created and matched, messages and files imported, and files that couldn't be downloaded.
3. **Given** a failed run, **Then** the manager and owners are notified with the failure reason and what was already written; retrying or resuming never duplicates already-imported messages.
4. **Given** a completed import, **Then** the manager can send a "Welcome to your history" announcement; nothing is announced automatically.

---

### User Story 7 - Configuration and permissions (Priority: P3)

Owners decide who may import via the **Who can import history** group setting (default: Administrators) in Organization permissions; server operators can turn the feature on or off.

**Why this priority**: Required for rollout and safe delegation, but small in scope.

**Independent Test**: Change the group as owner and as administrator; verify access to the Import history page and each action for owner, group member, non-member, and when the feature is disabled.

**Acceptance Scenarios**:

1. **Given** the permission matrix below, **Then** each persona can do exactly the allowed actions and nothing else; owners can always import regardless of group membership; only owners change the group setting.
2. **Given** a member who isn't an owner or group member, **Then** the Import history page and all history-import actions are unavailable.
3. **Given** the feature is disabled for the server (off by default on self-hosted until 13.1; on for Cloud, with per-organization enablement during partner rollout), **Then** the page and actions are unavailable.
4. **Given** the existing help articles that tell customers to email support to delete their organization, **Then** they link to the new article "Import history into an existing organization" instead.

### Edge Cases

- **Offboarding vs. source state**: a person active in the source but deactivated in Zulip stays deactivated (G4); an active Zulip account deactivated in the source is *not* deactivated by the import.
- **State changes between preview and run**: matching of people and channels, privacy rules and G4 are re-evaluated against the live organization when the run starts; the summary reports what actually happened. An owner who loses the owner role, or a manager removed from the group, after approval does not invalidate the approval.
- **Duplicate imports**: importing the same source workspace again warns and requires explicit confirmation (Openfield legitimately merges several workspaces into one organization).
- **Source channel whose name matches a Zulip channel in a different privacy class**: see FR-018; never makes private content more visible.
- **Messages with invalid or future timestamps**, or authors that can't be resolved: not silently dropped; listed in the summary.
- **Archive link problems**: expired or unreachable at preview, at run start, or mid-run; non-https links; redirects; hosts that don't support partial reads (preview falls back to a temporary stream that is not kept).
- **Failure mid-run**: already-written batches remain (no rollback in v1); a retry continues without duplicates; credentials and temporary data are cleaned up on every terminal state.
- **Capacity**: at most two imports run at once per server and one per organization; others wait in a visible queue; a server restart doesn't lose approved imports.
- **Realm policies**: message retention or plan history limits apply to imported messages and are shown in the preview when they would hide or delete imported history.
- **Open sessions**: clients already open may need a reload to show imported history in its chronological position.
- **Bots/integration users in the source**: imported as bot accounts and never matched to human accounts by email.
- **Multiple imports concurrently in setup** by different managers: allowed; only one may run at a time per organization.

## Requirements *(mandatory)*

### Functional Requirements

**Starting an import**
- **FR-001**: The system MUST provide an **Organization settings → Import history** page listing past and in-progress imports (status, started by, approved by, scheduled time) with a **Start import** action, following the layout of the Export organization page.
- **FR-002**: The import manager MUST be able to choose Slack, Mattermost or Microsoft Teams and supply the credentials the existing converters need (Slack bot token; Microsoft Graph credentials; none for Mattermost). Credentials MUST be validated during setup, stored protected, never returned to any user or written to logs, and deleted when the import reaches any terminal state.
- **FR-003**: The archive MUST be provided as an upload (limited to the server's `MAX_WEB_DATA_IMPORT_SIZE_MB`) or as an `https` archive link (not subject to that cap).
- **FR-004**: For archive links, setup MUST NOT copy the whole archive into Zulip storage; the preview reads only what it needs and the run streams the archive when it starts.
- **FR-005**: Before the run starts, the manager MUST be able to **Update link**; the update keeps preview, approval and schedule only if the new archive matches the previewed archive, otherwise the import returns to preview and needs approval again.
- **FR-006**: Archive links (which may embed credentials) MUST be masked in the UI and omit query strings in logs and audit entries.

**Preview**
- **FR-007**: The system MUST build the preview in the background, notify the manager when ready, and show the content listed in User Story 2.
- **FR-008**: The manager MUST be able to exclude channels before submitting; excluded channels are skipped entirely.

**Approval and scheduling**
- **FR-009**: Submission by a non-owner MUST send every active owner a Notification Bot DM with the preview summary, role promotions and an Approve / Decline link; approval and decline MUST be restricted to owners and the first decision wins.
- **FR-010**: Owner-started imports MUST NOT need separate approval.
- **FR-011**: The manager MUST choose "Start as soon as approved" or a future scheduled time (shown in the viewer's time zone). Approved imports MUST run at their scheduled time without further action, subject to capacity.
- **FR-012**: Until the run starts, the manager MUST be able to change the scheduled time or update the link on their own imports, and owners MUST be able to cancel; managers can cancel their own imports before approval. A running import cannot be cancelled by users.
- **FR-013**: Imports that sit unsubmitted or awaiting approval for 30 days MUST be cancelled with their stored archive and credentials deleted.

**People**
- **FR-014**: People MUST be matched to existing accounts by real email address, case-insensitively, including accounts whose email is hidden from other members.
- **FR-015**: Matched accounts MUST keep their name, avatar, time zone and settings. New accounts MUST take name, avatar, time zone and status from the source, be created without a password, and receive no invitation email.
- **FR-016**: Deactivated Zulip accounts MUST stay deactivated and unchanged; roles MUST follow the higher-of rule using the role table; source-deactivated people never promote or change existing accounts; deactivated and placeholder accounts per User Story 4 MUST be used where needed.
- **FR-017**: Account creation, role changes and subscriptions made by the run MUST be recorded in the organization's audit log as system actions attributable to the specific import.

**Channels and messages**
- **FR-018**: Source channels MUST be matched to existing channels by name ignoring case, except that a source private channel MUST NOT be merged into an existing non-private channel (it is created as a separate private channel with a distinguishable name). Merged channels keep their existing settings; unmatched channels are created with the source name, description and privacy.
- **FR-019**: Active members of a source channel MUST be subscribed to the channel it is imported into, except that importing MUST NOT grant anyone access to an existing private channel's content (User Story 4, scenario 8). Members who left the source channel are not subscribed.
- **FR-020**: Threads/reply chains MUST become topics by the existing converters' rules; non-thread messages go to `imported from <source>`.
- **FR-021**: Direct and group direct messages MUST join the existing Zulip conversation between the same people if one exists.
- **FR-022**: Each message MUST be sent by its mapped author at its original timestamp and be ordered chronologically with existing messages in the same channel/topic or conversation; imported messages MUST be searchable, appear in topic and conversation lists, and be displayed with no "Imported" marker.
- **FR-023**: Imported messages MUST NOT generate notifications of any kind, unread indicators, *Mentions* entries or edit history.
- **FR-024**: Reactions, custom emoji and pinned/starred state MUST carry over where the converters support them; existing realm emoji win name conflicts.
- **FR-025**: Writing MUST proceed in batches (5,000 messages each) so a failed run can be retried from the last completed batch without duplicating messages.

**Files**
- **FR-026**: Attached files MUST be downloaded during the run, stored as uploads owned by the message sender, and linked from the message in place of the source link.
- **FR-027**: Source credentials MUST be sent only to that source provider's own hosts.
- **FR-028**: Files MUST be downloaded from whatever host the export references, subject to FR-029; each file uses a 120-second timeout and three retries with backoff, and 8 files download in parallel per import.
- **FR-029**: Archive and file requests MUST be limited to public hosts, plus private-network hosts the server administrator has explicitly allowed; loopback, link-local/cloud-metadata and Zulip-internal addresses MUST always be refused, including after redirects. Cloud supports only public hosts.
- **FR-030**: A file that fails, is too large, or exceeds storage limits MUST NOT fail the run; the message keeps the original link and the summary lists the file (URL without query string, and reason).

**Progress, completion, observability**
- **FR-031**: The page MUST show progress by phase with counts and queue position.
- **FR-032**: On completion or failure, the manager and all owners MUST get a Notification Bot DM (summary or failure reason); after completion the manager MAY send a "Welcome to your history" announcement.
- **FR-033**: The audit log MUST record created, submitted, approved/declined (with approver), started, completed/failed/cancelled, each with the import identifier and summary counts; run logs MUST record phase timings, converter warnings and per-file failures, never secrets.
- **FR-034**: Analytics MUST cover imports started/completed per week, run duration, messages imported and failure reasons.

**Access, configuration, documentation**
- **FR-035**: Permissions MUST follow the matrix below. The **Who can import history** group setting (default Administrators) MUST appear under Organization permissions, editable only by owners.
- **FR-036**: The feature MUST be controllable by a server setting (on by default for Cloud, off by default for self-hosted until 13.1) and per-organization enablement during the partner rollout.
- **FR-037**: The existing new-organization import flow MUST be unchanged.
- **FR-038**: The help center MUST gain "Import history into an existing organization", and the four `import-from-*` articles MUST link to it instead of advising emailing support to delete the organization; the new settings and endpoints MUST be documented per project conventions.

**Permission matrix**

| Action | Owner | Import manager (not owner) | Other members |
|---|---|---|---|
| See Import history page | Yes | Yes | No |
| Start import / provide archive | Yes | Yes | No |
| Exclude channels, schedule, update link | Yes | Own imports, until run starts | No |
| Approve / decline | Yes | No | No |
| Cancel | Until run starts | Own imports, before approval | No |
| Change **Who can import history** | Yes | No | No |

### Key Entities

- **History import**: one import of one source archive into one organization — source type, archive reference (upload or link), protected credentials, excluded channels, preview, status (setup, previewing, awaiting approval, approved, running, completed, failed, cancelled, declined), who started/approved and when, scheduled start, completion time, summary.
- **Import manager / Owner / Member**: personas defined by the permission matrix.
- **Preview**: counts and lists shown before approval (channels, merges, people, role promotions, volume, conflicts).
- **Person mapping**: relation between a source person and an existing or new account, with the role and status rules above.
- **Channel mapping**: relation between a source channel and an existing or newly created channel, subject to the privacy rules.
- **Completion summary**: channels created/merged, accounts created/matched, messages and files imported, undownloadable files, skipped items.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 70% of "import into existing organization" support requests are deflected within 60 days of launch.
- **SC-002**: The median time from starting an import to completion is under 4 hours for a 1-million-message workspace.
- **SC-003**: At least 20 Cloud organizations complete a history import within 30 days of general availability.
- **SC-004**: Fewer than 5% of approved runs fail.
- **SC-005**: The preview is ready in under 2 minutes for typical archives, and setup of a link-based import of a 100 GB archive completes in minutes.
- **SC-006**: In acceptance testing across all three sources, 100% of matched people, merged channels and merged DM conversations are attributed and placed as the preview stated; zero deactivated accounts are reactivated and zero members gain access to existing private channel content.
- **SC-007**: A run with unreachable files still completes, and 100% of unreachable files are listed in the summary.
- **SC-008**: Design partners can complete the workflow (including the weekend scheduled run) without contacting support, and report imported messages as indistinguishable in display from native ones.

## Assumptions

- **Role table** (source → Zulip): Slack Primary Owner / Workspace Owner / Org Owner → Organization owner; Slack Workspace Admin / Org Admin → Administrator; Slack Member → Member; Slack guests → Guest; Mattermost `system_admin` → Administrator, `team_admin` → Moderator, `system_user` → Member, `system_guest` → Guest; Teams owner → Administrator, member → Member, guest → Guest.
- **Resolved decisions where the PRD was silent or self-conflicting** (no clarification was available):
  - G4 takes precedence over the PRD's account-status mapping for matched accounts: the source status applies only to *new* accounts.
  - Role promotion by email match is kept (per the PRD) but made visible to owners; deactivated source accounts never promote.
  - Merging never widens access to private content: privacy-mismatched channels are not merged and existing private channels gain no new subscribers. This departs from the PRD's unconditional merge/subscribe rules to protect confidentiality.
  - Credentials are sent only to the source provider's hosts, and archive/file fetches may reach private hosts only via an explicit server-administrator allowlist (self-hosted only). This replaces the PRD's "connect to file hosts directly" with a guarded variant, so crafted archives can't reach internal services; Cloud runs therefore support public hosts only.
  - Changing the archive link after approval keeps approval only if the archive matches the one previewed.
  - A scheduled time passed before approval does not auto-start the import.
  - Custom emoji name conflicts keep Zulip's emoji (PRD open question 2); the completion announcement is manual (open question 3); dry run is out of scope (open question 1); Rocket.Chat is out of scope (open question 4).
  - Unsubmitted or unapproved imports expire after 30 days to limit retention of archives and credentials.
  - Import managers can see all imports on the page but change only their own.
- Plan limits (user seats and billing, storage, message-history limits) and retention policies apply to imported data as to any other; the preview surfaces the expected effect, including the count of new active accounts.
- The 4-hour/1M-message target is a stretch relative to pilot results (about 3 h 40 min for 900k messages), so performance work is expected.
- Achieving chronological placement of messages whose original times precede existing ones, without notifications, is a design problem to resolve in planning.
- Existing converters and their rules (including thread conversion) are reused; the Slack converter's "download from any host" behavior is used only by History Import.
- Users have the source export in hand; producing the export is covered by existing help articles.
- Partner dates (design partners 2027-02-01, Cloud GA 2027-03-16, Server 13.0) are release targets, not requirements of this spec.
