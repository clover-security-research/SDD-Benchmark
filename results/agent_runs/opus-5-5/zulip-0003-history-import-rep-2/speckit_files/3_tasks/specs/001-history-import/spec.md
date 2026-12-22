# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization" (PRD dated 2026-12-04, Approved for build; target Zulip Cloud 2027-03-16, Zulip Server 13.0). The full PRD was provided as the feature description. This spec restates its requirements as testable statements, and records how the security and consistency gaps found while writing it were resolved (see "Decisions that differ from or refine the PRD" under Assumptions).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a workspace's history into the organization already in use (Priority: P1)

An organization that has piloted Zulip for weeks wants the history of the Slack, Mattermost or Microsoft Teams workspace it is leaving. An import manager (a member of the organization's **Who can import history** group) opens **Organization settings → Import history**, starts an import, picks the source, provides the source credentials, and supplies the export archive as an upload or as an https archive link. After the run, the old channels, direct messages, people and files are in the existing organization. Nothing that already existed is deleted or reset, and nobody had to start a new organization.

**Why this priority**: This is the core value (PRD G1, G2). Without it there is no feature. 212 support tickets in H1 2026 asked for exactly this.

**Independent Test**: Take an organization with existing users, channels and messages. Import a small Slack export (and, separately, a Mattermost and a Teams export) that has people matching some existing accounts, channels matching some existing channels by name, direct messages, threads and file attachments. Check that every non-excluded channel's history, every DM and group DM, and every downloadable file appears with the right senders and original timestamps. Check that existing data is unchanged except where the rules in this spec say otherwise.

**Acceptance Scenarios**:

1. **Given** an organization with an existing channel `#design` and no channel `#ops`, **When** an import whose export contains public channels `design` and `ops` completes, **Then** the `design` history is in the existing `#design` channel with that channel's settings unchanged, and a new public channel `#ops` exists with the source name and description.
2. **Given** a source message sent 2025-06-01 10:00 UTC in a Slack thread, **When** the import completes, **Then** the message is in the Zulip topic the existing converter rules give that thread, its sent time is 2025-06-01 10:00 UTC, and it sorts before any Zulip message sent after that time in the same channel and topic.
3. **Given** a source message outside any thread, **When** the import completes, **Then** it is in the topic `imported from <source>` (for example, `imported from Slack`) of its channel.
4. **Given** two people who already have a Zulip DM conversation and also had a source DM conversation, **When** the import completes, **Then** both histories are in one Zulip DM conversation, ordered by sent time.
5. **Given** an imported message, **When** any user views it, **Then** it looks exactly like any other message, with no "imported" label.
6. **Given** an import is running, **When** users are online, **Then** they get no email, push notification, unread count or *Mentions* entry for imported messages, and no edit-history entry is created for them.
7. **Given** an archive larger than the server's upload limit, **When** the import manager provides it as an https archive link, **Then** the import can be set up and previewed within minutes, without Zulip storing a copy of the archive before the run.

---

### User Story 2 - Preview what the import will do, and exclude channels (Priority: P1)

Before anything is written, the import manager sees a preview: how many channels will be created, which source channels will be merged into which existing Zulip channels, how many people match existing accounts and how many accounts will be created, which accounts would gain a higher role, the estimated message count, the number of files, and the date range. The import manager can exclude individual channels before submitting.

**Why this priority**: Owners must be able to see what an import will do before it happens (PRD G5). Merging into existing channels and changing roles of existing accounts are the parts of this feature that change the existing organization, so they must be visible beforehand.

**Independent Test**: Set up an import from a known export. Check that the preview's counts and lists match the export and the organization's current state. Exclude one channel, run the import, and check that the excluded channel's messages, subscriptions and files were not imported.

**Acceptance Scenarios**:

1. **Given** an import whose archive has been provided, **When** setup finishes, **Then** a preview is built in the background (normally within 2 minutes) and the import manager is notified that it is ready.
2. **Given** a source channel `design` and an existing Zulip channel `#Design`, **When** the preview is shown, **Then** it lists "`#design` → existing channel `#Design`", along with how many people would be newly subscribed to `#Design`.
3. **Given** an export where 40 people match existing accounts and 10 don't, **When** the preview is shown, **Then** it shows 40 matched and 10 new accounts.
4. **Given** an export where an existing Member account maps to the source role Administrator, **When** the preview is shown, **Then** that account is listed by name with its current and resulting role.
5. **Given** the import manager excludes channel `random` before submitting, **When** the import runs, **Then** no messages, subscriptions, files or channel from `random` are created or changed.

---

### User Story 3 - Owner approval and scheduling (Priority: P1)

Most migrations are run by an administrator or a migration-team member who isn't an owner. When a non-owner submits an import, every organization owner gets a Notification Bot DM with the preview summary and an Approve / Decline link. The import manager chooses **Start as soon as approved** or a scheduled start time. An approved import starts at its scheduled time with nobody logged in. Imports submitted by an owner don't need separate approval.

**Why this priority**: An import creates accounts, can raise roles, subscribes people to channels and writes messages as other people. Owner approval is the control that makes it safe to let non-owners run imports (PRD G5).

**Independent Test**: As a non-owner import manager, submit an import with a scheduled start time. Check that every owner gets the DM, that the import doesn't run before approval or before its scheduled time, and that after an owner approves it starts at the scheduled time without further action. Repeat as an owner and check that no approval step happens.

**Acceptance Scenarios**:

1. **Given** a non-owner import manager submits an import, **When** submission succeeds, **Then** every active owner gets a Notification Bot DM with the preview summary and a link to the import's page, which has Approve and Decline buttons.
2. **Given** an import awaiting approval, **When** an owner declines it, **Then** it never runs, its status is "declined", and the import manager is notified.
3. **Given** an approved import scheduled for Saturday 2027-03-27 02:00 in the organization's time zone, **When** that time arrives, **Then** the run starts automatically.
4. **Given** an approved import that hasn't started, **When** the import manager changes its scheduled time, **Then** the new time is used and the approval stands.
5. **Given** an approved import that hasn't started, **When** an owner cancels it, **Then** it never runs and its status is "cancelled".
6. **Given** an owner submits an import, **When** submission succeeds, **Then** it is queued for its start time without an approval step.
7. **Given** an approved import, **When** someone changes its excluded channels, **Then** the change is refused, because the owner approved a specific set of channels. (To import a different set, the import is cancelled and a new one started.)

---

### User Story 4 - People and roles carry over safely (Priority: P2)

Each person in the export is matched to an existing account by email address (case-insensitive, against the account's real email). People with no match get a new account without a password and no invitation email. They sign in with the organization's existing methods (SSO or **Forgot password**). Matched accounts keep their Zulip name, avatar, time zone, settings and activation status. Roles carry over by the role table, never lowering anyone's existing role.

**Why this priority**: Correct authorship and access depend on this (PRD G2, G3), and offboarding must be respected (PRD G4). Note that User Story 1 can't be fully delivered without the account-matching part of this story. It is listed separately because the role and activation rules have their own security-sensitive tests.

**Independent Test**: Import an export containing: a person whose email matches an existing account with different capitalization; a person who matches a deactivated Zulip account; a source-deactivated person who matches an active Zulip account; a person with no match; and people in each source role. Check each resulting account's name, avatar, activation status and role against the rules below.

**Acceptance Scenarios**:

1. **Given** source person `Ana@Example.com` and existing account `ana@example.com`, **When** the import completes, **Then** Ana's messages are sent by the existing account, whose name, avatar, time zone and settings are unchanged.
2. **Given** a source person with no matching account, **When** the import completes, **Then** a new account exists with the source name, avatar and time zone, has no password, and no invitation or welcome email was sent.
3. **Given** a Zulip account that was deactivated before the import, **When** the export lists that person as active, **Then** the account is still deactivated after the import, and its imported messages are still attributed to it.
4. **Given** an active Zulip account, **When** the export lists that person as deactivated or deleted, **Then** the account stays active. An import never deactivates an existing account.
5. **Given** a source person with no match who is deactivated or deleted in the source, **When** the import completes, **Then** their new account is created deactivated.
6. **Given** an existing Administrator who maps to source role Member, **When** the import completes, **Then** they are still an Administrator.
7. **Given** an existing Member who maps to a Mattermost `team_admin`, **When** the import completes, **Then** they are a Moderator.
8. **Given** any person who maps to a source owner role (for example Slack Primary Owner), **When** the import completes, **Then** their resulting role is Administrator at most. Imports never grant the Organization owner role; owners can promote people afterwards.

---

### User Story 5 - Channel access is kept, and private conversations stay private (Priority: P2)

Members of a source channel are subscribed to the Zulip channel it's imported into, so everyone keeps access to conversations they were part of. Merging must never make private history visible to people who couldn't see it before, and must never be used to add people to a private Zulip channel that the import's creator couldn't add them to themselves.

**Why this priority**: Access to past conversations is PRD G3. Merging by name into channels that already have their own privacy settings could otherwise leak private conversations, and law and health partners can't accept that.

**Independent Test**: Import an export where: a public source channel matches a public Zulip channel; a private source channel matches a public Zulip channel; a source channel matches a private Zulip channel the import manager can't administer; a source channel member has left the channel. Check where each channel's history went and who was subscribed.

**Acceptance Scenarios**:

1. **Given** current members A and B of source channel `design`, and former member C, **When** the import completes, **Then** A and B are subscribed to the channel `design` was imported into, and C isn't subscribed because of this import.
2. **Given** a private source channel `legal` and an existing public Zulip channel `#legal`, **When** the preview is built, **Then** `legal` isn't merged into `#legal`. It's created as a new private channel with a name that doesn't clash (for example `legal (imported)`), and the preview shows this.
3. **Given** an existing private Zulip channel `#hr` that the import's creator isn't allowed to administer, **When** an export contains a channel `hr`, **Then** `hr` isn't merged into `#hr`. It's created as a new channel with a name that doesn't clash, and the preview shows this.
4. **Given** a source channel merged into an existing channel, **When** the import completes, **Then** that channel's privacy, history visibility, permissions, folder and description are unchanged.
5. **Given** an existing channel and a source channel whose names differ only in case, **When** the import runs, **Then** they're treated as the same channel (subject to scenarios 2 and 3).

---

### User Story 6 - Files keep working after the source workspace is shut down (Priority: P2)

Files attached to source messages are downloaded during the run and stored as Zulip uploads owned by the message's sender. Imported messages link to the Zulip copy. This includes files on the customer's own domains (Slack EKM, Mattermost file stores, SharePoint), not only the source vendor's file host. A file that can't be downloaded after retries doesn't fail the run. Its message keeps the original link, and the completion summary lists it.

**Why this priority**: Legal and clinical partners need attachments preserved before the source is shut down. In the October pilots, the file step was the most common reason runs failed.

**Independent Test**: Import an export whose messages reference files on the vendor host, on a public customer domain, on a host that returns errors, and on a private-network host. Check which files became Zulip uploads, which kept their original link, and that the summary lists each failure.

**Acceptance Scenarios**:

1. **Given** a Slack message with a file on Slack's file host, **When** the import completes, **Then** the message links to a Zulip upload owned by the sender, and the file was fetched with the Slack bot token.
2. **Given** a message referencing a file on a public customer domain, **When** the import completes, **Then** the file is a Zulip upload, and no source credentials were sent to that domain.
3. **Given** a file whose host returns errors on every retry, **When** the import completes, **Then** the run succeeds, the message keeps its original link, and the summary lists the file with its URL and the reason it failed.
4. **Given** a file on a private-network address (for example `files.northwind.internal`, or a cloud metadata address) that the server administrator hasn't allowed, **When** the import runs, **Then** Zulip doesn't connect to it, and the file is reported as not downloaded.
5. **Given** a self-hosted server whose administrator allowed the customer's private file host through the server's existing outgoing-request allowlist, **When** the import runs, **Then** files on that host are downloaded.

---

### User Story 7 - Keep a pending import valid until it runs (Priority: P3)

Pre-signed archive links expire, often within 7 days, and imports can wait days for approval or for a weekend start. Until the run starts, the import manager can **Update link** to paste a fresh link to the same archive. The import keeps its preview, approval and schedule, provided the new link points to the same archive that was previewed.

**Why this priority**: 2 of 6 pilot runs failed because a link expired before a scheduled weekend run. Approval is only meaningful if the archive that runs is the one that was previewed.

**Independent Test**: Approve an import, then update its link to a fresh link to the same archive, and check that approval and schedule are kept. Update it to a link to a different archive and check that approval is reset.

**Acceptance Scenarios**:

1. **Given** an approved import whose link has expired, **When** the import manager pastes a fresh link to the same archive, **Then** the import keeps its preview, approval and scheduled time.
2. **Given** an approved import, **When** the import manager pastes a link whose archive differs from the previewed one, **Then** the preview is rebuilt and the import goes back to needing approval. (If an owner submitted it, the owner has to submit it again.)
3. **Given** an import whose archive changed at the same link between preview and run, **When** the run starts, **Then** it stops before writing anything, its status becomes "failed" with a reason saying the archive no longer matches the preview, and the import manager and owners are notified.
4. **Given** an import that is running or finished, **When** anyone tries to update its link or schedule, **Then** the change is refused.

---

### User Story 8 - Follow progress and get a completion summary (Priority: P3)

While the run is going, the import page shows progress by phase (downloading archive, converting, downloading files, writing) with counts. When it finishes, the import manager and all owners get a Notification Bot DM with the summary: channels created and merged, accounts created and matched, roles raised, messages and files imported, and files that couldn't be downloaded.

**Why this priority**: Large runs take hours (about 11 hours for a 118 GB export), so people running them need to see that they're progressing and need a record of the result.

**Independent Test**: Run an import and check that the page's phase and counts update while it runs, and that the final DM's numbers match the data in the organization.

**Acceptance Scenarios**:

1. **Given** a running import, **When** the import manager opens its page, **Then** they see the current phase and its counts.
2. **Given** a finished import, **When** it ends, **Then** the import manager and every owner get one Notification Bot DM with the summary.
3. **Given** a run that fails, **When** it fails, **Then** the import manager and owners get a DM with the failure reason, and the import's status is "failed".

---

### Edge Cases

- **Archive link fails or isn't https**: links must be https. Setup shows a clear error if the link can't be reached, doesn't support range requests, or redirects to a non-https address. A link that has expired by run time fails the run before anything is written, and says to use **Update link**.
- **Archive isn't a valid export for the chosen source**: the preview fails with a clear message, and the import can't be submitted.
- **The import manager loses permission or is deactivated before the run**: a pending import created by someone who is no longer in **Who can import history** (and isn't an owner), or who is deactivated, doesn't start. It's cancelled, and the owners are notified.
- **Two imports for the same organization**: an organization can have only one import running at a time. A second approved import waits until the first finishes. Each server runs at most 2 imports at once, and later ones wait in a queue.
- **The run is interrupted** (worker restart, deploy): the run resumes from the last committed batch, without duplicating messages, accounts or subscriptions.
- **The same export, or overlapping exports, imported twice**: no attempt is made to detect duplicates (see Assumptions). The preview warns if the organization already has a completed import from the same source workspace.
- **A source person has no email address** (some bots, deleted Slack users): they can't be matched, so a new deactivated account is created to own their messages, like the existing new-organization importers do for mirror dummies.
- **Two source people have emails that differ only in case**: they map to the same Zulip account.
- **A source message's timestamp is after the import was submitted**: rejected as malformed. Imported messages can't be dated in the future relative to the import.
- **A custom emoji has the same name as an existing organization emoji**: the existing emoji is kept, and imported messages that use that name show the organization's emoji.
- **Source channel name that isn't valid in Zulip** (too long, or containing characters Zulip forbids): it's normalized the same way the existing converters do, and the preview shows the resulting name.
- **A matched person who is a guest in Zulip and a member of a source channel that's merged into an existing channel**: they're subscribed only if guests can be subscribed to that channel under the organization's current rules. Otherwise the preview lists them as not subscribed.
- **Feature disabled**: if the server setting is off, the Import history page and its endpoints aren't available. If it's turned off while an import is pending, that import doesn't start.
- **An owner approves after the scheduled time has passed**: the run starts as soon as it's approved.

## Requirements *(mandatory)*

### Functional Requirements

**Access and configuration**

- **FR-001**: The organization MUST have a group-based permission setting **Who can import history**. It defaults to Administrators, only owners can change it, and it's shown in **Organization settings → Organization permissions**.
- **FR-002**: Only owners and members of **Who can import history** MUST be able to see the Import history page and use any import action. The permissions summary (FR-033) governs who can do what.
- **FR-003**: The feature MUST be controlled by a server-level setting that is on by default on Zulip Cloud and off by default on self-hosted servers. While it is off, the page and all import actions MUST be unavailable.

**Starting an import**

- **FR-004**: The import manager MUST be able to choose Slack, Mattermost or Microsoft Teams as the source, and provide that source's credentials (a Slack bot token, Microsoft Graph credentials, or none for Mattermost).
- **FR-005**: The import manager MUST be able to provide the archive either as an upload, limited to the server's existing data-import upload size limit, or as an https archive link, which has no size limit.
- **FR-006**: For archive links, the system MUST NOT store a copy of the archive before the run starts. The preview MUST read only the parts of the archive it needs.
- **FR-007**: Source credentials MUST be stored encrypted, MUST never be shown again after they're entered (including to owners and in API responses), and MUST be deleted once the import reaches a final status (completed, failed, cancelled or declined).

**Preview**

- **FR-008**: After setup, the system MUST build a preview in the background and notify the import manager when it's ready, or when it fails.
- **FR-009**: The preview MUST show:
  - the number of channels to be created;
  - each merge, as "source channel → existing channel", with how many people will be newly subscribed;
  - each source channel that won't be merged because of a privacy rule (FR-020), with the name it will be created under;
  - the number of matched people and the number of new accounts;
  - every existing account whose role would be raised, with its current and resulting role, and the number of new accounts per role above Member;
  - the estimated message count, the number of files, and the date range.
- **FR-010**: Before submitting, the import manager MUST be able to exclude individual source channels. An excluded channel's messages, files, subscriptions and the channel itself MUST NOT be imported.
- **FR-011**: The system MUST record a fingerprint of the previewed archive (its table of contents and metadata), so that later changes to the archive can be detected.

**Approval and scheduling**

- **FR-012**: When the import manager isn't an owner, submitting MUST send every active owner a Notification Bot DM with the preview summary and a link to the import's page, where they can approve or decline. Submissions by owners MUST NOT need separate approval.
- **FR-013**: Only owners MUST be able to approve or decline. An import MUST NOT run unless an owner submitted or approved it, and the record MUST say who approved it and when.
- **FR-014**: The import manager MUST be able to choose "start as soon as approved" or a scheduled start time. An approved import MUST start at that time with no further action.
- **FR-015**: Until the run starts, the import's creator and owners MUST be able to change the scheduled time without affecting approval.
- **FR-016**: Until the run starts, the import's creator and owners MUST be able to replace the archive link. If the new link's archive matches the recorded fingerprint, the preview, approval and schedule MUST be kept. If it doesn't match, the preview MUST be rebuilt and the import MUST need approval (or owner submission) again.
- **FR-017**: After submission, the set of excluded channels MUST NOT change.
- **FR-018**: When the run starts, the system MUST check that the archive still matches the recorded fingerprint, and that the import's creator is still active and still allowed to import history (or is an owner). If either check fails, the run MUST stop before writing anything, and the import manager and owners MUST be notified.

**People**

- **FR-019**: Each person in the export MUST be matched to an existing account in the organization by email address, case-insensitively, against the account's real email address. Each person with no match MUST get a new account:
  - with no password;
  - with no invitation or welcome email sent during the run;
  - with the source full name, avatar and time zone;
  - active if they're active in the source, and deactivated if they're deactivated or deleted in the source.
- **FR-020**: Matched accounts MUST keep their name, avatar, time zone, settings and activation status. An import MUST NOT deactivate or reactivate any existing account.
- **FR-021**: Roles MUST be mapped using the role table (see Key Entities: Role mapping). A matched account's role MUST become the higher of its current role and the mapped role, so nobody loses a role. No import MUST assign the Organization owner role, so source owner roles map to Administrator.

**Channels, messages and direct messages**

- **FR-022**: Every non-excluded source channel MUST be imported into exactly one Zulip channel.
- **FR-023**: A source channel MUST be merged into an existing channel whose name matches case-insensitively only if all of these hold:
  - a private source channel is only merged into a private Zulip channel;
  - if the existing channel is private, the import's creator is allowed to administer it (or is an owner).

  Otherwise the source channel MUST be created as a new channel with a non-clashing name. A merged channel MUST keep all its existing settings. Unmerged channels MUST be created with the source name, description and privacy.
- **FR-024**: People who were members of a source channel at export time MUST be subscribed to its Zulip channel, subject to the organization's existing rules on who can be in that channel (for example, guest restrictions). Former members MUST NOT be subscribed because of the import.
- **FR-025**: Slack threads and Mattermost reply chains MUST become topics using the existing converters' rules. Other channel messages MUST go to the topic `imported from <source>`.
- **FR-026**: Source DMs and group DMs MUST be imported into the Zulip DM conversation between the same set of people. If that conversation already exists, the imported messages MUST join it.
- **FR-027**: Each imported message MUST be sent by the account its author maps to, MUST keep its original timestamp as its sent time, and MUST sort by sent time among existing messages in the same conversation.
- **FR-028**: Imported messages MUST NOT cause emails, push notifications, unread counts, *Mentions* entries or edit-history entries. They MUST look exactly like other messages.
- **FR-029**: Reactions, custom emoji used in imported messages, and pinned/starred state MUST carry over where the existing converters support them. A custom emoji whose name clashes with an existing organization emoji MUST NOT replace the existing one.
- **FR-030**: Owners MUST be able to tell which messages, channels and accounts each import created (for example, from the import's record and the audit log), even though imported messages have no visible label.

**Files and outbound requests**

- **FR-031**: Files attached to source messages, on any host the export references, MUST be downloaded during the run and stored as uploads owned by the message's sender, and the imported message MUST link to the Zulip copy. A file that fails after retries MUST leave its original link in the message, MUST be listed in the summary, and MUST NOT fail the run.
- **FR-032**: All outbound requests for an import, including archive links, file downloads and source APIs, MUST be subject to the server's existing outgoing-request protections. These protections block private, loopback, link-local and cloud metadata addresses unless the server administrator has explicitly allowed them through the server's existing outgoing-request allowlist. Organization users MUST NOT be able to widen what's reachable. Source credentials, such as the Slack bot token and Graph credentials, MUST be sent only to the source vendor's own API and file hosts, and never to customer-domain or other hosts.

**Permissions summary**

- **FR-033**: Permissions MUST be as follows:

  | Action | Owner | Import manager (not owner) | Other members |
  |--------|-------|----------------------------|---------------|
  | See the Import history page | ✓ | ✓ | — |
  | Start an import / upload or link an archive | ✓ | ✓ | — |
  | Exclude channels (before submission) | ✓ | ✓ (own imports) | — |
  | Change schedule, update link (before the run starts) | ✓ | ✓ (own imports) | — |
  | Approve / decline | ✓ | — | — |
  | Cancel | ✓ (until the run starts) | ✓ (own imports, before approval) | — |
  | Change **Who can import history** | ✓ | — | — |

**Progress, completion and audit**

- **FR-034**: The import page MUST list imports with status, started by, approved by and scheduled time. While an import runs, the page MUST show its phase (downloading archive, converting, downloading files, writing) with counts.
- **FR-035**: When an import ends, the import manager and all owners MUST get a Notification Bot DM with:
  - channels created and merged;
  - accounts created and matched;
  - roles raised;
  - messages and files imported;
  - files that couldn't be downloaded.

  If the run fails, the DM MUST give the failure reason instead.
- **FR-036**: The organization's audit log MUST record these events, each with the import's ID, the acting user (or the system for automatic steps), and summary counts:
  - created;
  - submitted;
  - approved or declined (with the approver);
  - link updated;
  - started;
  - completed, failed or cancelled.
- **FR-037**: An interrupted run MUST resume without duplicating data. Each server MUST run at most 2 imports at once, and each organization at most 1.
- **FR-038**: Imports MUST be available through both the web app and the API, with the same permissions.

### Key Entities *(include if feature involves data)*

- **History import**: one import attempt for an organization. It records:
  - the source (Slack, Mattermost or Teams);
  - how the archive was provided (upload or link), and the archive location;
  - the encrypted source credentials;
  - the archive fingerprint;
  - the excluded source channels;
  - the preview;
  - the status (setup, previewing, awaiting approval, approved, running, completed, failed, cancelled, declined);
  - who created it, who approved it and when;
  - the scheduled start time and completion time;
  - progress and the completion summary;
  - which channels, accounts and messages it created or merged into.
- **Person mapping**: how each source person becomes a Zulip account. Email is the match key. Name, avatar and time zone are applied only to new accounts. Source activation status is applied only to new accounts. Role is applied as described in FR-021.
- **Role mapping** (no mapping gives Organization owner; see FR-021):

  | Source role | Zulip role |
  |-------------|-----------|
  | Slack Primary Owner, Workspace Owner, Org Owner (Grid) | Administrator |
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

- **Channel mapping**: how each source channel becomes a Zulip channel. It's either a merge into an existing channel (allowed only under FR-023) or a new channel. Each mapping has a list of members to subscribe.
- **Imported message and imported file**: ordinary Zulip messages and uploads. They can be traced back to their import (FR-030), but users see nothing different about them.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 70% of "import into an existing organization" support requests no longer need support involvement within 60 days of launch.
- **SC-002**: The median time from starting an import to completion is under 4 hours for a workspace with 1 million messages.
- **SC-003**: At least 20 Cloud organizations complete an import in the first 30 days after general availability.
- **SC-004**: Fewer than 5% of approved imports fail after they start.
- **SC-005**: Setup and preview of an archive link to a 100 GB archive finish in under 10 minutes, with no copy of the archive stored before the run.
- **SC-006**: In acceptance testing, 100% of non-excluded source channel messages, DMs and group DMs appear in the right conversation, with the right sender and original timestamp.
- **SC-007**: In acceptance testing, zero imported messages produce a notification, unread count or *Mentions* entry.
- **SC-008**: In security testing, zero imports:
  - grant the Organization owner role;
  - deactivate or reactivate an existing account;
  - make a private source channel's history visible in a public Zulip channel;
  - run with an archive different from the approved preview;
  - reach a blocked private-network address;
  - send source credentials to a host other than the source vendor's.
- **SC-009**: At least 95% of files referenced by a typical partner export are available as Zulip uploads after the run. Every file that isn't is listed in the summary.

## Assumptions

**Decisions that differ from or refine the PRD.** These were made without stakeholder input, since nobody was available to answer questions. They should be confirmed with the PM, the engineering lead and security before planning is final.

- **Outbound requests stay behind the outgoing proxy** (PRD §7.3, FR-25). The PRD proposes a session that connects to file and archive hosts directly, bypassing the outgoing proxy. With archive links and file URLs coming from user-supplied input, that would let anyone who can import history make the server fetch internal addresses. On Zulip Cloud, that includes cloud metadata services and internal infrastructure.

  Decision: all import traffic uses the existing outgoing-request protections. Self-hosted administrators who need private file hosts (Northwind, Kestrel) allow them with the server's existing outgoing proxy allowlist (`[http_proxy] allow_addresses` / `allow_ranges`). On Zulip Cloud, files on private networks can't be downloaded. They're reported in the summary, and the message keeps the original link. The existing data-import session already goes through this proxy. The pilot failures happened because those hosts hadn't been allowed.
- **Credentials go only to the source vendor's hosts** (PRD FR-24 with FR-25). Downloading "from wherever the export references" combined with "file requests carry the bot token" would send the Slack token or Graph credentials to any host named in the export. Decision: bearer credentials are sent only to the vendor's own API and file hosts. Other hosts are fetched without credentials.
- **No import grants Organization owner** (PRD FR-13, role table). Under the PRD's mapping, a non-owner import manager could make themselves or anyone else an owner by supplying an export that lists them as a Slack owner. Owners can't be demoted by administrators, so this would be hard to undo. Decision: source owner roles map to Administrator at most. Every role elevation of an existing account is listed by name in the preview and in the approval DM.
- **An import never changes the activation status of existing accounts** (PRD §8.2 vs G4). Applying "account status" from the export to matched accounts would reactivate people deactivated in Zulip, which contradicts G4. It would also let an export deactivate active Zulip users, including owners. Decision: source status is used only for new accounts.
- **Privacy-safe channel merging** (PRD FR-16, FR-17). Merging purely by name could:
  - put a private source channel's history into a public Zulip channel;
  - let an import add people to a private Zulip channel that its creator couldn't add them to.

  Decision: FR-023's conditions apply, and channels that aren't merged are created under a non-clashing name, which the preview shows.
- **Approval covers a specific archive** (PRD FR-4). Because "Update link" after approval accepts any link, an approved import could have its archive swapped. Decision: the archive's fingerprint is checked when the link is updated and again when the run starts (FR-016, FR-018). Excluded channels are frozen once submitted.
- **Permission is re-checked when the run starts.** An import created by someone who has since been removed from **Who can import history**, or deactivated, doesn't run.
- **Imports are traceable** (PRD design note in §5.5). Imported messages have no visible label, as partners asked. But imported messages carry other people's names, so owners must be able to tell which messages each import created (FR-030), both for audit and for later cleanup or rollback. This is not shown to regular users.
- **Imported timestamps can't be in the future.** Messages dated after the import was submitted are rejected.

**Resolved PRD open questions**

- Dry run (§13 Q1): out of scope for this version. The preview is the pre-run check.
- Emoji name clashes (§13 Q2): Zulip's existing emoji is kept.
- Completion announcement (§13 Q3): the completion DM goes to the import manager and owners only. The import manager can announce it to the organization manually.
- Rocket.Chat merge support (§13 Q4): out of scope.

**Other assumptions and dependencies**

- Scope follows the PRD's non-goals: no ongoing sync; no Slack apps, workflows or Huddles recordings; no Mattermost plugin data; no Rocket.Chat; no rollback of a completed import; no change to the existing new-organization import flow.
- The existing Slack, Mattermost and Microsoft Teams converters are reused for conversion. Thread-to-topic rules, emoji, reaction and pin support, and channel-name normalization are whatever they already do.
- Times shown in the UI (such as the scheduled start) use the viewer's time zone. Times are stored unambiguously.
- An organization can have one running import at a time. Each server runs at most 2 imports at once, as the PRD's scale section says.
- Duplicate detection when the same export is imported twice isn't attempted. The preview warns when a completed import from the same source workspace already exists.
- Accounts created by an import count toward the organization's plan limits, like any other new account. On Zulip Cloud, if a plan's seat limit would be exceeded, the preview shows a warning, and submission is blocked until the plan allows it.
- Help center work: a new article, "Import history into an existing organization", and updates to the `import-from-*` articles to link to it instead of telling customers to email support to delete their organization.
- Rollout follows the PRD: design partners get it on 2027-02-01 through a per-organization flag on Cloud, Cloud general availability is 2027-03-16, and Zulip Server ships it in 13.0.
