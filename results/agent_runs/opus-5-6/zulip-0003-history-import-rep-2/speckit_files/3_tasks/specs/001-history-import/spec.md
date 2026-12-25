# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization" (PRD last updated 2026-12-04; approved for build; targets Zulip Cloud 2027-03-16 and Zulip Server 13.0)

**Summary**: An organization already using Zulip can import the channels, direct messages, people and files of the Slack, Mattermost or Microsoft Teams workspace it is leaving into the organization it already has, without starting over. Today every import creates a new organization, so teams that piloted Zulip must choose between their pilot and their history.

Where this specification narrows or resolves a conflict in the PRD, the change is listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

**Actors**

- **Organization owner**: can start imports; approves imports started by others.
- **Import manager**: a member of the organization's **Who can import history** group (default: Administrators). Usually not an owner.
- **Organization member**: finds their old conversations in Zulip after the run.
- **Server operator**: runs the Zulip server; controls whether the feature is available and which internal hosts it may contact.

### User Story 1 - Import history into the organization we already have (Priority: P1)

An owner whose team has been piloting Zulip uploads the export of the old workspace, reviews a preview, and starts the import. When it finishes, old channel conversations and direct messages appear in the existing organization, from the right people and with their original times, alongside everything already there.

**Why this priority**: This is the core value of the feature; nothing else matters without it.

**Independent Test**: In an organization with existing channels, messages and accounts, an owner uploads a small Slack export, reviews the preview and starts it. Verify imported content, and that all pre-existing content and settings are unchanged.

**Acceptance Scenarios**:

1. **Given** an organization with public channel `#design` and an export with public channel `#Design`, **When** the import completes, **Then** the source messages are in the existing `#design`, whose settings are unchanged, and no second channel was created.
2. **Given** an export channel with no Zulip counterpart, **When** the import completes, **Then** a channel exists with the source channel's name, description and privacy, and its current source members are subscribed.
3. **Given** two people with an existing Zulip direct-message conversation and older source direct messages, **When** the import completes, **Then** both appear in one conversation, in order of sent time.
4. **Given** a topic whose existing messages are newer than the imported ones, **When** a member reads it, **Then** the imported messages appear before the existing ones, and previously shared links to existing messages still work.
5. **Given** an imported message that mentions a member, **When** the import completes, **Then** that member received no email, push notification or unread count, and the message is not in their *Mentions*.
6. **Given** a source message with an attached file, **When** the source workspace is later shut down, **Then** people who can read the message can still open the file in Zulip, and people who cannot read the message cannot.

---

### User Story 2 - Understand and approve an import before it changes anything (Priority: P1)

An administrator on the migration team prepares an import. Every owner receives a direct message with the preview and a link. An owner reviews what will change, including who would gain a higher role and who would gain access to existing private conversations, and approves or declines.

**Why this priority**: An import can create accounts, raise roles and open conversations to new people. The person preparing it usually is not an owner, and an export can be edited before it is provided, so approval must be informed for the feature to be safe to ship.

**Independent Test**: A non-owner import manager submits an export that includes a source owner, a private channel and an unmatched person. Verify that nothing changes before approval, that the owner sees each of these effects, and that only approved effects occur.

**Acceptance Scenarios**:

1. **Given** a completed preview, **When** a non-owner import manager submits it, **Then** every owner gets a Notification Bot direct message with the summary and a link to the review page, and nothing in the organization changes.
2. **Given** an export that maps the import manager's own account to Organization owner, **When** an owner opens the review page, **Then** that person is listed by name with their current and proposed role.
3. **Given** the same export, **When** the owner approves the import without approving that role increase, **Then** the import proceeds and the person's role is unchanged.
4. **Given** an import awaiting approval, **When** an import manager who is not an owner tries to approve it by any means, **Then** the attempt is refused.
5. **Given** an owner who follows the link in the direct message, **When** the page opens, **Then** nothing is approved or declined until they are signed in and explicitly choose.
6. **Given** a declined import, **When** its scheduled time passes, **Then** it does not run and its stored credentials are gone.

---

### User Story 3 - Import a very large workspace from a link, on a schedule (Priority: P1)

A knowledge manager at a law firm has a 118 GB Slack export in cloud storage. They paste a link instead of uploading, schedule the run for a weekend, and replace the link when it expires.

**Why this priority**: Design partners' exports (64 GB and 118 GB) cannot be uploaded, and two pilot runs failed on expired links.

**Independent Test**: Provide a link to an export, confirm the preview appears without a full copy being stored, schedule and approve it, replace the link with a fresh one for the same file, and verify it runs on time.

**Acceptance Scenarios**:

1. **Given** a valid `https` link to a large export, **When** the import manager provides it, **Then** a preview is produced without storing the full archive.
2. **Given** an approved, scheduled import whose link has expired, **When** the import manager provides a fresh link to the same archive, **Then** preview, approval and schedule are kept.
3. **Given** an approved import, **When** the import manager provides a link to a *different* archive, **Then** approval is withdrawn, a new preview is built and the import must be submitted again.
4. **Given** an approved import whose file has been replaced behind an unchanged link, **When** the run starts, **Then** it stops before changing anything and the import manager and owners are told.
5. **Given** an archive link that leads, directly or by redirect, to an address on the server's internal network that the server operator has not allowed, **When** Zulip tries to fetch it, **Then** the request is refused with an error that reveals nothing about the internal service.

---

### User Story 4 - Keep people, roles and offboarding correct (Priority: P1)

After the import, people who used both tools have one account with both histories. New people can sign in the usual way. Anyone deactivated in Zulip is still deactivated, and nobody active in Zulip has lost access.

**Why this priority**: Reactivating a departed employee or locking out a current one is a serious failure that a completed import cannot undo.

**Independent Test**: Import an export with a person in each combination of source status (active, deactivated) and Zulip status (active, deactivated, absent) and verify the resulting accounts.

**Acceptance Scenarios**:

1. **Given** a person deactivated in Zulip but active in the source, **When** the import completes, **Then** they remain deactivated, with role and subscriptions unchanged, and their old messages are attributed to them.
2. **Given** a person active in Zulip but deactivated in the source, **When** the import completes, **Then** they remain active.
3. **Given** a person with no Zulip account who is active in the source, **When** the import completes, **Then** they have an account with no password, received no invitation email, and can sign in through the organization's normal methods.
4. **Given** a person with no Zulip account who is deactivated in the source, **When** the import completes, **Then** a deactivated account exists and their messages are attributed to it.
5. **Given** a Zulip administrator who was an ordinary source member, **When** the import completes, **Then** they are still an administrator, with their name, avatar, time zone and settings unchanged.

---

### User Story 5 - Keep private conversations private when channels merge (Priority: P1)

An import manager's export contains a channel whose name matches a private Zulip channel, or a private source channel whose name matches a public Zulip channel. The import does not expose either side's history to people who could not already read it unless someone with the authority to do so agrees.

**Why this priority**: 58% of partner channels match by name. A name match alone must not open private conversations, especially for law firms and clinics.

**Independent Test**: Import channels in each combination of source and Zulip privacy with different memberships; compare who can read each message before and after.

**Acceptance Scenarios**:

1. **Given** a private source channel `#deals` and a public Zulip channel `#deals`, **When** the import runs without an explicit merge decision, **Then** the history goes to a separate private channel readable only by the source channel's members and those who normally have access to such a channel.
2. **Given** a source channel `#board` and a private Zulip channel `#board`, **When** no authorized person approves the merge, **Then** nobody is added to the existing `#board` and its content is unchanged.
3. **Given** the same channels, **When** an authorized person approves the merge after seeing who gains access to what, **Then** the merge happens as shown.
4. **Given** a person previously removed from, or who left, an existing Zulip channel, **When** a source channel they belong to merges into it, **Then** they are not subscribed again.

---

### User Story 6 - Bring files across, including from the customer's own storage (Priority: P2)

Files stored by the source tool or on the customer's own domains are copied into Zulip. On self-hosted servers this includes file stores on the internal network, once the server operator has allowed them.

**Why this priority**: Files are essential to partners, and 4 of 6 pilot runs failed here, but messages alone already deliver value.

**Independent Test**: Import an export that references files on the source vendor's host, a customer's public domain, an allowed internal host and an internal host that is not allowed.

**Acceptance Scenarios**:

1. **Given** files on the source vendor's host and on a customer's public domain, **When** the import completes, **Then** both are stored in Zulip, and the source credentials were sent only to the source vendor.
2. **Given** a self-hosted server whose operator has allowed `files.northwind.internal`, **When** the import runs, **Then** files there are downloaded.
3. **Given** a file on an internal host that is not allowed, **When** the import runs, **Then** the file is not fetched, the run continues, and the file is listed in the summary as blocked.
4. **Given** a file that still fails after retries, **When** the import completes, **Then** its message keeps the original link and the summary lists the file.

---

### User Story 7 - Follow progress and see the outcome (Priority: P2)

The import manager follows each phase on the Import history page. On completion or failure, they and all owners receive a summary.

**Why this priority**: Runs can last many hours, often on a weekend; people need to know the outcome without contacting support.

**Independent Test**: Run an import with a few deliberately broken files, and interrupt it once during writing.

**Acceptance Scenarios**:

1. **Given** a running import, **When** the import manager opens the page, **Then** they see the current phase and counts.
2. **Given** a completed import, **When** it finishes, **Then** the import manager and all owners receive the summary by direct message.
3. **Given** a run interrupted while writing messages, **When** it resumes, **Then** it completes with no message missing or duplicated.
4. **Given** a run that fails permanently, **When** it stops, **Then** the import manager and owners are told what was already imported and why it stopped.

---

### User Story 8 - Control who can import history (Priority: P3)

An owner lets a "Migration team" group prepare imports instead of all administrators.

**Why this priority**: The default suits most organizations.

**Independent Test**: Change the setting as an owner, then confirm who can see the page; attempt the change as an administrator.

**Acceptance Scenarios**:

1. **Given** the setting is "Migration team", **When** a member of that group opens organization settings, **Then** they can see Import history and start an import.
2. **Given** an administrator who is not an owner, **When** they try to change the setting, **Then** they are refused.
3. **Given** an ordinary member, **When** they try to list or read imports, **Then** they are refused.

### Edge Cases

**Archive and links**

- Archive is corrupt, of the wrong type, encrypted, or from a different source than selected: setup fails with a clear message and nothing changes.
- Archive contents expand far beyond their declared size, or contain entries that would be placed outside the working area: the import is rejected.
- The storage host does not support reading part of a file: the import manager is told the link cannot be used and why.
- The link expires during the run: the run pauses or fails without corrupting data, and can resume after **Update link**.
- An import is never submitted or approved: it expires, and its credentials and uploaded archive are deleted.

**People**

- A person has no email address, or two source people share one: they are not merged into one account by guesswork; those without a usable address get deactivated placeholder accounts so their messages stay attributed.
- A source email matches a Zulip bot: it is not matched to the bot.
- A new account's email is not allowed by the organization's sign-up restrictions: the account is created deactivated and listed.
- New active accounts would exceed the organization's purchased licenses: the import cannot start until this is resolved.
- A current Zulip guest was a full member in the source: this is a role increase and needs the same approval as any other.

**Channels and messages**

- Two source channels have names that differ only by case, or a source name is not valid in Zulip: both are imported to distinct channels, with the resulting names shown in the preview.
- A matching channel is archived in Zulip: it is not reopened; a separate channel is created.
- A matching channel is visible to the public internet: treated as widening access, so it needs an explicit decision.
- A private channel's name matches one the import manager cannot see: its details are shown only to people entitled to them.
- The organization's message retention policy would soon delete imported messages: the preview warns, with the policy and estimated number affected.
- The organization restricts who may send direct messages: existing direct-message history is still imported; the restriction still applies to new messages.
- The same source workspace has been imported before: the preview warns about duplicate history.

**Changes between approval and run**

- A new channel, account or role change makes the approved plan out of date: the run does not go beyond what was approved; anything skipped is in the summary.
- The import manager is deactivated or loses permission, or the approving owner is no longer an owner: the import does not run until a current owner approves it again.
- The scheduled time passes while awaiting approval: the import starts once approved, and the review page says so.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and settings

- **FR-001**: The organization MUST have a **Who can import history** permission, set to a group, defaulting to Administrators, changeable only by owners, and not grantable to guests.
- **FR-002**: Only owners and import managers MUST be able to see the Import history page or any import information. All permission rules MUST be enforced for every way of performing an action, not only in the interface.
- **FR-003**: Non-owner import managers MUST be able to list all of the organization's imports, but change, submit or cancel only imports they created. Owners MUST be able to do so for any import.
- **FR-004**: Imports MUST be visible and usable only within the organization in which they were created.
- **FR-005**: Server operators MUST be able to turn the feature on or off for their server. It is on by default on Zulip Cloud, and off by default on self-hosted servers until 13.1. During rollout on Zulip Cloud it MUST be possible to enable it per organization.

#### Starting an import

- **FR-006**: Import managers MUST be able to start an import from Slack, Mattermost or Microsoft Teams, supplying the credentials each source requires (a Slack bot token; Microsoft Graph credentials; none for Mattermost).
- **FR-007**: The archive MUST be provided as an upload, up to the server's import upload limit, or as an `https` archive link, which is not subject to that limit.
- **FR-008**: For archive links, Zulip MUST NOT store a full copy during setup; it reads only what the preview needs, then reads the archive again when the run starts.
- **FR-009**: The import manager MUST be able to replace the archive link, and any expired source credentials, until the run starts.
- **FR-010**: The system MUST record an identity for the archive at preview time and check it whenever the link is replaced and when the run starts. If the archive is the same, preview, approval and schedule are kept. If it differs or cannot be confirmed, approval MUST be withdrawn, a new preview built and submission required again, before anything changes.
- **FR-011**: The system MUST treat archives as untrusted: it MUST reject malformed archives, entries that would be written outside the import's working area, and content that expands beyond safe limits, and MUST check for enough working space before running.

#### Preview

- **FR-012**: The system MUST build the preview in the background, change nothing in the organization while doing so, and notify the import manager when it is ready or has failed.
- **FR-013**: The preview MUST show the number of channels to be created; each source channel to be merged and its target; the number of people matched and accounts to be created (active and deactivated); and the estimated message count, number of files and date range.
- **FR-014**: The preview MUST list by name every person who would receive a role above Member or a role higher than they now hold, with current role (or "new account") and proposed role.
- **FR-015**: The preview MUST list every channel merge that needs a decision under FR-035, showing who would gain access to which side's history.
- **FR-016**: The preview MUST list the outside hosts from which files would be fetched, to the extent the preview can determine them, and any that the server will not contact.
- **FR-017**: The preview MUST warn about license shortfalls, new accounts outside sign-up restrictions, message retention effects and a previous import of the same source workspace.
- **FR-018**: The import manager MUST be able to exclude individual channels before submitting. Nothing from an excluded channel is imported: no channel, messages, files or subscriptions.
- **FR-019**: The preview MUST NOT disclose private channels, email addresses or other information the viewer is not otherwise entitled to see in Zulip.

#### Approval and scheduling

- **FR-020**: When a non-owner submits an import, every owner MUST receive a Notification Bot direct message with the preview summary and a link to the review page. Only a current owner can approve or decline.
- **FR-021**: Opening the link MUST NOT itself approve or decline. The owner MUST be signed in and make an explicit choice; this MUST work in a mobile browser.
- **FR-022**: Imports started by an owner need no second approval, but that owner MUST be shown the same preview and make the same decisions (FR-023) before submitting.
- **FR-023**: Role increases (FR-014) MUST be approved explicitly by an owner, separately from the import as a whole, and individually removable. Any not approved MUST NOT be applied: matched accounts keep their role, and new accounts are created as Member, or Guest if the source role is guest.
- **FR-024**: Approval MUST apply to the specific archive, exclusions and decisions reviewed. Changing any of these withdraws approval; changing only the schedule, or the link to the same archive, does not.
- **FR-025**: The import manager MUST be able to choose **Start as soon as approved** or a scheduled time, and change it until the run starts.
- **FR-026**: An approved import MUST start at its scheduled time without further action, provided its creator is still active and permitted to import and its approver is still an active owner. Otherwise it returns to awaiting approval and owners are notified.
- **FR-027**: Owners MUST be able to cancel any import until its run starts; import managers can cancel their own before approval.
- **FR-060**: The review page MUST state, before approval, that a running import cannot be cancelled and a completed one cannot be rolled back.
- **FR-028**: The run MUST NOT raise a role, add a person to an existing private channel, or widen access to a conversation beyond what was approved, even if the source or the organization has since changed. Skipped effects MUST appear in the summary.

#### People

- **FR-029**: People MUST be matched to existing human accounts by email, ignoring case, using the account's real email address.
- **FR-030**: A matched account's status MUST NOT change: deactivated accounts stay deactivated, and active accounts stay active whatever their source status. Deactivated matched accounts MUST NOT gain roles or subscriptions.
- **FR-031**: An unmatched person MUST get a new account with the source name, avatar and time zone. It is active if they are active in the source, and deactivated otherwise. It has no password and no invitation email is sent.
- **FR-032**: New accounts MUST respect the organization's email sign-up restrictions and license limits. Accounts outside sign-up restrictions are created deactivated; an import that would exceed the license limit MUST NOT start.
- **FR-033**: Proposed roles MUST follow the role table below. For active matched accounts the result is the higher of the current and mapped roles, subject to FR-023; no account's role is ever lowered. Matched accounts keep their name, avatar, time zone and settings.

| Source role | Zulip role |
|-------------|------------|
| Slack Primary Owner, Workspace Owner, Org Owner | Organization owner |
| Slack Workspace Admin, Org Admin | Administrator |
| Slack Member | Member |
| Slack multi-channel or single-channel guest | Guest |
| Mattermost `system_admin` | Administrator |
| Mattermost `team_admin` | Moderator |
| Mattermost `system_user` | Member |
| Mattermost `system_guest` | Guest |
| Teams owner | Administrator |
| Teams member | Member |
| Teams guest | Guest |

#### Channels and access

- **FR-034**: Every source channel that is not excluded MUST be imported into a Zulip channel. A public source channel whose name matches an active public Zulip channel, ignoring case, MUST be merged into it. Unmatched channels are created with the source name, description and privacy.
- **FR-035**: Any other name match (where the source or the Zulip channel is private, or the Zulip channel is visible to the public internet) MUST be merged only after an explicit decision made with the information in FR-015. Without it, the source channel MUST be imported as a separate channel with the source's privacy and a distinguishing name.
- **FR-036**: The decision to merge into an existing private channel MUST be made by the import manager or approving owner only if they themselves have permission to add subscribers to that channel. An owner's approval of the import as a whole does not replace this.
- **FR-037**: A merged channel MUST keep all its existing settings. Where its settings limit new subscribers to messages sent after they joined, existing Zulip messages remain hidden from people the import adds, and imported messages are readable only by members of the source channel.
- **FR-038**: Current members of a source channel MUST be subscribed to the resulting Zulip channel. People who left the source channel, deactivated accounts, and people who previously left or were removed from the existing Zulip channel MUST NOT be.

#### Messages

- **FR-039**: Slack threads and Mattermost reply chains MUST become topics under the same rules as today's imports. Other messages go to the topic `imported from <source>`.
- **FR-040**: Source direct and group direct messages MUST be imported into the Zulip conversation between exactly the same people, joining any existing one, and be readable only by them.
- **FR-041**: Each message MUST be attributed to the account its source author maps to and keep its original sent time. Everywhere messages are read, imported and existing messages in a conversation MUST appear in sent-time order. Existing messages, links to them, and people's read state MUST be unaffected.
- **FR-042**: Imported messages MUST NOT cause emails, push notifications, unread counts, *Mentions* entries, edit history or actions by integrations and bots.
- **FR-043**: Reactions, custom emoji and pinned or starred state MUST carry over where today's imports support them. If a custom emoji name already exists, the organization's emoji is kept.
- **FR-044**: Imported messages MUST look like any other message, with no label or badge in the message feed. The system MUST nevertheless keep a record from which owners can determine whether a given message was imported, by which import, who started it and who approved it.

#### Files and outbound requests

- **FR-045**: Files attached to imported messages MUST be downloaded from wherever the export references them, stored as Zulip uploads owned by the message's sender, and linked from the message. Access to them follows access to the message. Ordinary links in message text MUST NOT be fetched.
- **FR-046**: Every address an import contacts (archive links, files, avatars and emoji, including each redirect) MUST be subject to the server's existing outbound protections. Private, loopback, link-local and other internal addresses MUST be refused by default.
- **FR-047**: Operators of self-hosted servers MUST be able to allow specific internal hosts or address ranges for this purpose. Organization owners and import managers MUST NOT be able to do so. On Zulip Cloud, internal addresses are never allowed.
- **FR-048**: Source credentials MUST be sent only over encrypted connections to hosts belonging to the source service: Slack's own hosts for Slack tokens; Microsoft Graph and the customer's own verified Microsoft 365 tenant for Teams credentials. They MUST NOT be sent to other hosts named in an export, to archive links, or onward through a redirect to another host.
- **FR-049**: Downloads MUST have time limits, limited retries and the server's normal limits on file size and storage. A response that is clearly not the file, such as a sign-in page, counts as a failure.
- **FR-050**: A file that cannot be downloaded MUST NOT fail the run. Its message keeps the original link, with any embedded access token removed, and the summary lists it with a general reason.

#### Progress, completion and reliability

- **FR-051**: The Import history page MUST list past and current imports with status, who started and approved each, and scheduled time, and show progress by phase (downloading archive, converting, downloading files, writing) with counts.
- **FR-052**: On completion, the import manager and all owners MUST receive a Notification Bot direct message with: channels created and merged, accounts created and matched, roles raised, messages and files imported, files not downloaded, and effects skipped. On failure they MUST be told the reason and what had already been imported.
- **FR-053**: An interrupted run MUST be able to resume without losing or duplicating messages, accounts, subscriptions or files.
- **FR-054**: The organization MUST remain usable during a run. At most one import per organization and two per server run at once; others wait and show that they are queued.

#### Secrets, audit and measurement

- **FR-055**: Source credentials and archive links MUST be stored encrypted and never shown again after entry, to anyone. They MUST be deleted, along with uploaded archives and temporary data, when an import completes, fails permanently, is cancelled or declined, or expires. Unstarted imports without an approved future start expire after 30 days without activity.
- **FR-056**: Logs, error messages, summaries and analytics MUST NOT contain credentials, archive links, access tokens embedded in file links, or message content.
- **FR-057**: The organization's audit log MUST record creation, link or credential replacement, submission, approval or decline, cancellation, start, completion and failure, with who acted. Every role change, account creation, and channel or subscription change made by a run MUST be traceable to the import, its creator and its approver, including those applied while nobody is signed in.
- **FR-058**: The system MUST measure imports started and completed per week, run duration, messages imported and failure reasons.

#### Documentation

- **FR-059**: The help center MUST have an article **Import history into an existing organization**, and the existing import articles MUST link to it instead of advising people to have their organization deleted. Server documentation MUST explain how to enable the feature and allow internal file hosts.

### Key Entities

- **History import**: one attempt to bring one source workspace into one organization. Has a source, archive (upload or link) and its identity, creator, exclusions, decisions, preview, schedule, status, approver and summary. Statuses: setup, previewing, ready to submit, awaiting approval, approved, running, completed, failed, cancelled, declined, expired.
- **Preview**: what the import would do, computed from a specific archive and the organization at that time; the basis for approval.
- **Import decisions**: the role increases and channel merges that were explicitly approved, and by whom.
- **Source credentials**: short-lived secrets used only to contact the source service.
- **Person mapping**: links each source person to a matched or new Zulip account.
- **Channel mapping**: links each source channel to a merged, new or excluded Zulip channel.
- **Completion summary**: counts, undownloaded files and skipped effects.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 70% of support requests to import into an existing organization are resolved without support staff within 60 days of launch.
- **SC-002**: Median time from starting an import to completion is under 4 hours for a 1-million-message workspace, excluding time spent awaiting approval or a scheduled start.
- **SC-003**: At least 20 Zulip Cloud organizations complete an import in the first 30 days.
- **SC-004**: Fewer than 5% of runs fail after approval.
- **SC-005**: 95% of previews are ready within 2 minutes of setup, including for archives over 100 GB provided by link.
- **SC-006**: An export of 118 GB, 2,300 people, 3.1 million messages and 410,000 files completes within a single weekend (48 hours).
- **SC-007**: In acceptance testing, 100% of accounts deactivated before an import are still deactivated after it, and no active account is deactivated or has its role lowered.
- **SC-008**: In acceptance testing across all privacy combinations, no person can read a message after an import that they could read in neither tool before, except where the merge was explicitly approved or the organization's normal public-channel access applies.
- **SC-009**: 100% of role increases made by imports correspond to an owner's recorded approval.
- **SC-010**: In security testing, no import causes a request to a disallowed internal address or sends a source credential to a host outside the source service.
- **SC-011**: No imported message generates a notification, and no pre-existing message, setting or message link is altered.
- **SC-012**: An interrupted and resumed run produces the same result as an uninterrupted one.

## Assumptions

### Decisions that differ from the PRD

These resolve conflicts or gaps in the PRD without anyone available to consult. Product, engineering and security owners should confirm them before build.

1. **Outbound requests keep the server's protections (PRD §7.3).** The PRD has the import connect directly, bypassing the outgoing proxy. Import managers control both the link and the file addresses in the export, and fetched content becomes readable in Zulip, so this would let them read internal services, including Zulip Cloud's own. Zulip's outgoing proxy already lets operators allow specific internal addresses, which covers Northwind and Kestrel (both self-hosted) at the cost of a documented setup step. (FR-046, FR-047)
2. **Credentials go only to the source service (PRD FR-24, FR-25).** Sending the token with every download would hand it to any host named in the export. Files on other hosts are fetched without credentials; those that require sign-in are listed as not downloaded. This may affect Halden & Rowe if their EKM file host requires authentication; confirm in a trial run. (FR-048)
3. **Offboarding wins over status mapping (PRD G4 against FR-11, §8.2).** The PRD applies source account status to matched accounts, which would reactivate people offboarded in Zulip and deactivate current users whose old account was closed. Status is applied only to new accounts. (FR-030)
4. **Role increases need explicit owner approval (PRD FR-6, FR-13).** The PRD's preview does not mention roles, so an import manager could supply an edited export that makes them an owner without the approver knowing. Role carry-over is retained but shown by name and approved. (FR-014, FR-023)
5. **Private channels do not merge on name alone (PRD FR-16, FR-17).** Automatic merging is kept for public channels. Other matches need a decision, since they can expose private history in either direction. (FR-035 to FR-037)
6. **Approval is tied to the archive reviewed (PRD FR-4).** The PRD keeps approval when a link is replaced; that holds only if the archive is the same. (FR-010, FR-024)
7. **Imported messages are traceable (PRD §5.5 design note).** Partners' request for no label is honored. Because an export can be edited to put words in someone's name, owners can still determine a message's origin from a stored record. How this is stored is for planning. (FR-044)
8. **Changes are attributed (PRD §7.2).** Applying changes as anonymous system actions would leave no link to the responsible people and would skip permission checks; both are required here. (FR-028, FR-057)
9. **Secrets are write-only and removed from logs (PRD §8.1, §12).** The PRD deletes credentials only after a run and logs full file URLs, which can contain access tokens. (FR-055, FR-056)
10. **A "ready to submit" and an "expired" status are added** to the PRD's list, to cover reviewed but unsubmitted and abandoned imports.

### PRD open questions

- **Dry run**: out of scope for this version.
- **Custom emoji name conflicts**: the organization's emoji is kept.
- **Announcing completion to everyone**: not automatic; the import manager can post an announcement.
- **Rocket.Chat**: out of scope.

### Scope boundaries

- One-time import only; no ongoing sync. Source apps, workflows, call recordings and plugin data are not imported.
- Completed imports cannot be rolled back, and running imports cannot be cancelled. The review page says so before approval (FR-060).
- The existing flow for importing into a new organization is unchanged.
- An organization may run several imports one after another, such as Openfield's three workspaces. Repeat imports of the same workspace are allowed after a warning and are not deduplicated.

### Dependencies and risks

- **Message ordering**: Zulip currently orders conversations by the order in which messages were stored, not by sent time, so newly imported history would appear *after* existing messages. FR-041 is therefore the largest technical risk and must be resolved first in planning, without breaking existing message links.
- **Microsoft Teams coverage**: today's Teams import excludes direct messages and private channels. Kestrel's main request is direct-message history, so FR-040 requires new conversion work rather than reuse.
- **Role mapping**: the role table differs from today's new-organization importers (for example, for Mattermost team administrators), so it applies to History Import only.
- **Message estimates** in the preview are approximate and labelled as such.
- Exports are obtained by people authorized to do so in the source tool; the organization is responsible for its legal right to import them, including direct messages.
- Source services remain available, with valid credentials, until the run completes.
