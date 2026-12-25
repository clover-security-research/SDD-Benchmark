# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization" (PRD, last updated 2026-12-04). An organization that already uses Zulip can import the channels, direct messages, people and files of the workspace it is leaving, without starting over.

References such as "PRD FR-16" point to the numbering in the source PRD. Unprefixed numbers such as FR-016 are this specification's own.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a workspace's history into the organization we already have (Priority: P1)

An organization owner has a Zulip organization with weeks of real conversation and an export of the old workspace. They open **Organization settings → Import history**, choose the source, provide the archive, review the preview and start the import. Afterwards the old channels, messages, direct messages and people are in the same organization, alongside everything that was already there.

**Why this priority**: This is the feature. Without it, organizations must delete what they have in order to import.

**Independent Test**: As an owner, import a small uploaded export into an organization with existing channels, messages and accounts. Verify that the history appears with the right authors, times and conversations, and that nothing that existed before was lost or altered.

**Acceptance Scenarios**:

1. **Given** an organization with a public `#design` channel and a source with a public `#Design` channel, **When** the import completes, **Then** the source messages are in the existing `#design`, whose settings are unchanged.
2. **Given** a source channel with no matching Zulip channel, **When** the import completes, **Then** a channel exists with the source's name, description and privacy, and its current source members are subscribed.
3. **Given** two people with both a source DM history and a Zulip DM conversation, **When** the import completes, **Then** both histories are in one conversation, in sent-time order, visible only to its participants.
4. **Given** a source message sent on 3 March 2026 by a person who has a Zulip account, **When** it is imported, **Then** it shows that account as sender and 3 March 2026 as its sent time.
5. **Given** an import is running, **When** members use Zulip, **Then** they can keep working normally and receive no notifications, unread counts or mentions from imported messages.

---

### User Story 2 - An owner reviews and approves an import started by someone else (Priority: P1)

An administrator or member of the migration team prepares the import. Because they are not an owner, submitting it asks every owner for approval. An owner opens the link, sees exactly what the import will do, including who will gain a higher role and who will gain access to private channels, and approves or declines.

**Why this priority**: The people doing migrations are usually not owners, and an import can create accounts, raise roles and grant access. Approval is only meaningful if it covers those effects and what runs is what was approved.

**Independent Test**: As a non-owner import manager, submit an import containing a role increase. Verify that it cannot run without approval, that the owner sees the named role increase, and that approving allows exactly that import to run.

**Acceptance Scenarios**:

1. **Given** a non-owner import manager submits an import, **When** submission succeeds, **Then** every active owner receives a Notification Bot direct message with the preview summary and a link to approve or decline.
2. **Given** a preview in which three existing members would become administrators, **When** an owner opens it, **Then** those three people are listed by name with their current and resulting roles.
3. **Given** a non-owner opens the approval link, **When** they try to approve, **Then** they are refused.
4. **Given** an approved import, **When** its link is replaced with one to an archive that is not the one previewed, **Then** the approval no longer applies, a new preview is built, and the import cannot run until it is approved again.
5. **Given** an owner declines, **When** the scheduled time arrives, **Then** nothing runs and the import manager has been told.

---

### User Story 3 - People and access are carried over without surprises (Priority: P1)

People keep access to the conversations they were part of, and people who ran the old workspace can keep doing so. People who were offboarded in Zulip stay offboarded, and nobody gains access to a private conversation because two channels happened to share a name.

**Why this priority**: Wrongly restoring an account, raising a role or exposing a private channel is a security incident that cannot be undone by deleting messages.

**Independent Test**: Import a source containing a person deactivated in Zulip, a person deactivated only in the source, an administrator, and private channels whose names match public and private Zulip channels. Verify each resulting account and channel audience.

**Acceptance Scenarios**:

1. **Given** a person deactivated in Zulip but active in the source, **When** the import completes, **Then** their account is still deactivated with an unchanged role, and their imported messages are attributed to it.
2. **Given** a person active in Zulip but deactivated in the source, **When** the import completes, **Then** their Zulip account is still active.
3. **Given** a Zulip moderator who was an ordinary source member, **When** the import completes, **Then** they are still a moderator.
4. **Given** a private source channel `#layoffs` and a public Zulip channel `#layoffs`, **When** the import completes, **Then** the private messages are in a separate private channel that only the source channel's current members can read.
5. **Given** a source channel `#leadership` and an existing private Zulip channel `#leadership`, **When** nobody with permission to add subscribers to the Zulip channel has confirmed the merge, **Then** no one is added to it and the source history goes to a separate channel.

---

### User Story 4 - Import a very large archive from our own storage, on our schedule (Priority: P2)

An import manager with a 118 GB export pastes an `https` link instead of uploading, gets a preview in minutes, and schedules the run for a weekend. When the link is due to expire before then, they replace it with a fresh link to the same archive and keep the preview, approval and schedule.

**Why this priority**: The largest partners cannot use the feature through uploads, but smaller organizations can already benefit without it.

**Independent Test**: Provide a link, confirm a preview is produced without copying the whole archive, schedule a run, replace the link with another to the same archive, and verify that the run starts on time without re-approval.

**Acceptance Scenarios**:

1. **Given** a valid archive link, **When** setup finishes, **Then** a preview is available without a full copy of the archive having been stored.
2. **Given** an approved, scheduled import, **When** the link is updated to the same archive, **Then** its preview, approval and schedule are kept.
3. **Given** the link has expired at the scheduled time, **When** the run is due, **Then** nothing is changed in the organization, the import manager and owners are notified, and the import can start once a fresh link is supplied.
4. **Given** a link that resolves or redirects to an internal address the server administrator has not allowed, **When** it is submitted or used, **Then** Zulip does not connect to it and shows a clear error.

---

### User Story 5 - Files keep working after the old workspace is shut down (Priority: P2)

Members open an imported message months after the old workspace is gone and its attachments still open, because Zulip has its own copies.

**Why this priority**: Links to the old workspace stop working at shutdown, often the reason for the import. Message history is still valuable without files.

**Independent Test**: Import messages with files on the source's own servers, on another public host, on an allowed internal host and on a disallowed internal host. Verify which are copied, which are reported, and which requests carried credentials.

**Acceptance Scenarios**:

1. **Given** a file hosted by the source service, **When** the import completes, **Then** the message links to a Zulip copy accessible to exactly the people who can read the message.
2. **Given** a self-hosted server whose administrator has allowed the internal file host, **When** the import runs, **Then** files on it are downloaded.
3. **Given** a file on a host that is neither public nor allowed, **When** the import runs, **Then** no connection is made, the message keeps its original link, and the file is reported as not imported.
4. **Given** a Slack export referencing a file on a non-Slack host, **When** the file is requested, **Then** the Slack token is not sent to that host.

---

### User Story 6 - Follow progress and see the outcome (Priority: P3)

The import manager watches progress by phase. When the import finishes, they and the owners receive a summary of what was created, merged, matched and not imported. Owners can later establish what an import did and who approved it.

**Why this priority**: Long runs need visibility, but the import delivers its value without detailed progress.

**Independent Test**: Run one import to completion and one to failure. Verify progress counts, notifications, the summary and the audit records.

**Acceptance Scenarios**:

1. **Given** a running import, **When** the import manager opens its page, **Then** they see the current phase and counts.
2. **Given** some files could not be downloaded, **When** the import completes, **Then** the summary counts them and the import's page lists them.
3. **Given** a run is interrupted, **When** it resumes, **Then** it continues without duplicating accounts, channels, messages or files.
4. **Given** a completed import, **When** an owner asks whether a particular message was imported, **Then** they can determine that and identify the import.

---

### User Story 7 - Owners choose who can import history (Priority: P3)

An owner opens **Organization permissions** and sets **Who can import history** to a "Migration team" group. Its members can prepare imports; people outside it cannot see the page.

**Why this priority**: The default of administrators works for many organizations.

**Independent Test**: Change the setting to a custom group and check access for a member of the group, an administrator outside it, and an owner.

**Acceptance Scenarios**:

1. **Given** the default setting, **When** an administrator opens organization settings, **Then** they can start an import.
2. **Given** the setting names a custom group, **When** an administrator who is neither in it nor an owner opens organization settings, **Then** they cannot see or start imports.
3. **Given** an administrator who is not an owner, **When** they try to change the setting, **Then** they are refused.

### Edge Cases

**People**

- Two source people share an email, or several source people match one account: they map to that one account, and the preview reports it.
- A source person has no usable email: a deactivated placeholder account is created for attribution. It is never matched to an existing account by a made-up address.
- A source bot or integration: it is never matched to a human account and never receives a role above Member.
- A new person's email is not permitted by the organization's joining rules (such as allowed domains): the account is created deactivated and listed in the preview.
- The organization does not have enough paid licenses for the new active accounts: the preview says so and the import cannot start until this is resolved.

**Channels**

- Two source channels differ only by case or come from different Mattermost teams: each source channel stays distinguishable, and the preview shows the resulting names.
- The matching Zulip channel is archived: it is not unarchived; the source channel goes to a separate channel.
- A channel is created, renamed or has its privacy changed between approval and run: see FR-033.
- A retention policy would delete old messages soon after import: the preview warns with the affected channels and cutoff.
- An excluded channel: no messages, files or subscriptions from it are imported.

**Archive and run**

- The archive is corrupt, password-protected, not of the chosen source, expands to far more than its declared size, or contains entries that point outside the archive: the import fails with a clear reason before changing the organization.
- The link's host does not support partial reads: setup fails and explains the requirement.
- The archive changes at the same link after approval: treated as a different archive (FR-029).
- The import manager is deactivated or loses permission, or the approving owner stops being an active owner, before the run: the import waits for approval by a current owner.
- Two owners act at the same time, or a decision is submitted twice: the first valid decision stands and the second person is told the outcome.
- The scheduled time passes before approval: the import starts once approved, and the approver is told this before confirming.
- The server is already running its maximum number of imports: the import waits and shows as waiting.
- The organization's file storage quota would be exceeded: the preview warns; files over quota are reported as not imported without failing the run.
- The same archive has already been imported: the preview warns, and messages already imported from it are not duplicated.

## Requirements *(mandatory)*

### Functional Requirements

#### Access

- **FR-001**: The organization MUST have a **Who can import history** permission that can be set to a role-based or custom group, defaults to administrators, and can be changed only by owners. Guests MUST NOT be able to import, even if they belong to the chosen group.
- **FR-002**: Owners and people in that group ("import managers") MUST be able to see the Import history page and start imports. Nobody else may view, create or act on imports by any route, including the API.
- **FR-003**: A non-owner import manager MUST be able to change, submit or cancel only imports they started. They may view the status of others' imports, but not details they could not otherwise see (FR-024). Owners may act on any import.
- **FR-004**: Permissions MUST be checked at the time of every action, not only when an import was created.
- **FR-005**: The feature MUST be controllable by a server-wide setting, on by default on Zulip Cloud and off by default on self-hosted servers until 13.1, and per organization during the phased rollout. When it is off, no import can be created or started.

#### Setup

- **FR-006**: The import manager MUST be able to choose Slack, Mattermost or Microsoft Teams, and supply the credentials that source needs (Slack bot token; Microsoft Graph credentials; none for Mattermost).
- **FR-007**: The archive MUST be accepted as an upload, up to the server's configured data import limit, or as an `https` link, which is not subject to that limit.
- **FR-008**: For links, setup and preview MUST NOT store a full copy of the archive. The preview reads only the contents listing and metadata it needs; the full archive is read when the run starts.
- **FR-009**: Until the run starts, the import manager or an owner MUST be able to replace the link. If the new link provides the same archive, the preview, approval and schedule are kept; otherwise FR-029 applies.
- **FR-010**: Source credentials and archive links MUST be treated as secrets: encrypted at rest; never returned after entry by the page or API (at most the link's host is shown); and never included in messages, audit entries or logs. Secret-bearing parts of any URL MUST be removed before it is logged, displayed or left in an imported message.
- **FR-011**: Source credentials, archive links, stored uploads and temporary working data MUST be deleted when an import completes, is cancelled or declined, or fails without being resumable, and at the latest 30 days after an unapproved or failed import was last changed.

#### Outbound connections

- **FR-012**: Every connection to an address supplied by a user or found in an archive, including archive links, file downloads and every redirect, MUST be subject to the server's outbound network protections. Private, loopback, link-local and cloud-metadata addresses MUST be refused by default, judged on the address actually connected to.
- **FR-013**: On self-hosted servers, the server administrator (not an organization owner or import manager) MUST be able to allow specific internal hosts, so that files and archives on internal stores can be imported. Zulip Cloud MUST NOT allow internal destinations.
- **FR-014**: Source credentials MUST be sent only over encrypted connections and only to hosts operated by that source service: Slack's for the Slack token, Microsoft's for Graph credentials. They MUST NOT be sent to other hosts named in the archive or reached by redirect. On self-hosted servers, the server administrator may additionally designate a specific internal host to receive Teams credentials.
- **FR-015**: When a destination is refused, the person affected MUST see that the host is not allowed and, on self-hosted servers, that the server administrator can allow it. Errors MUST NOT expose the content of the refused destination's response.

#### Preview

- **FR-016**: After setup, the system MUST build a preview in the background and notify the import manager when it is ready or has failed.
- **FR-017**: The preview MUST show channels to be created; source channels to be merged, with their destination; channels kept separate, and why; people matched; accounts to be created, active and deactivated; estimated message count; number and, where known, total size of files; and the date range.
- **FR-018**: The preview MUST list by name, with current and resulting role, every existing account whose role would rise, and every new account that would be a moderator, administrator or owner.
- **FR-019**: The preview MUST list each existing private channel proposed for merging, with the people who would gain access and whether they would see its existing history, and MUST state how many guests would gain access to existing channels.
- **FR-020**: The preview MUST warn about insufficient licenses or storage, accounts the organization's joining rules do not permit, retention policies that would delete imported messages, file hosts that are not allowed (where known), a link known to expire before the scheduled time, and an archive that was already imported.
- **FR-021**: The import manager MUST be able to exclude individual source channels before submitting, and the preview MUST reflect the exclusions.
- **FR-022**: The preview MUST NOT include message content.

#### Approval and scheduling

- **FR-023**: When a non-owner submits an import, every active owner MUST receive a Notification Bot direct message with the preview summary, including the number of role increases and private-channel merges, and a link to the import's page. Opening the link MUST NOT itself approve or decline; the decision requires a signed-in owner's explicit action.
- **FR-024**: Private Zulip channels MUST NOT be described to a viewer who cannot already see them. For such a viewer, the preview says only that the name is unavailable and the source channel will be kept separate.
- **FR-025**: An import submitted by an owner needs no separate approval. The owner MUST be shown the same preview and explicitly confirm it.
- **FR-026**: The import manager MUST be able to choose to start as soon as approved or at a scheduled time, and to change this until the run starts. The approving owner MUST see the chosen time, and owners MUST be notified when it changes after approval.
- **FR-027**: An approved import MUST start at its scheduled time without further action, subject to available capacity.
- **FR-028**: Owners MUST be able to cancel any import until its run starts. Non-owner import managers may cancel their own imports until approval.
- **FR-029**: Approval MUST apply to one specific archive, set of excluded channels and preview. If any of these change, or the archive read at run time is not the previewed one, the approval MUST be void, nothing may be imported, and a new preview and approval are required.
- **FR-030**: Before a run changes anything, the system MUST confirm that the approving owner (or submitting owner) is still an active owner and that the import manager is still active and permitted. Otherwise the import waits for approval by a current owner.
- **FR-031**: If the archive cannot be reached when a run is due, the import MUST NOT be permanently failed. It keeps its approval, notifies the import manager and owners, and can start once the link works or is replaced by one to the same archive.

#### What a run may change

- **FR-032**: A run MUST NOT exceed what was approved: no role increase, access to an existing private channel or merge that the approved preview did not list. This applies even if source data fetched at run time differs from the preview.
- **FR-033**: If Zulip has changed since approval so that an approved effect is no longer valid or a new sensitive effect would arise, the run MUST take the less permissive outcome (no role increase; separate channel; no access granted) and report it in the summary.
- **FR-034**: Changes made by a run MUST be attributed in the organization's audit log to the import, its import manager and its approver, including each account created, role changed, channel created and subscription added.

#### People

- **FR-035**: Source people MUST be matched to existing human accounts in the same organization by real email address, ignoring case, whatever the account's email visibility.
- **FR-036**: An import MUST NOT change whether an existing account is active. Accounts deactivated in Zulip stay deactivated, keep their role and gain no subscriptions; accounts active in Zulip stay active even if deactivated in the source.
- **FR-037**: For a matched active account, the role MUST become the higher of its current role and the mapped source role, as listed in the approved preview. An import MUST never lower a role.
- **FR-038**: Matched accounts MUST keep their Zulip name, avatar, time zone and settings.
- **FR-039**: People with no matching account MUST get a new account without a password, with the source name, avatar and time zone and the mapped role. It is active only if the person is active in the source and permitted by the organization's joining rules.
- **FR-040**: New accounts MUST be usable only through the organization's existing sign-in methods or a password reset sent to the account's email. No invitation or welcome emails are sent during the run.
- **FR-041**: After completion, the import manager MUST be offered a prefilled "Welcome to your history" announcement, which they may edit and send to a channel where they are allowed to post. Nothing is announced automatically.
- **FR-042**: Roles MUST be mapped as follows:

| Source role | Zulip role |
|-------------|------------|
| Slack Primary Owner, Workspace Owner, Org Owner | Organization owner |
| Slack Workspace Admin, Org Admin | Administrator |
| Slack Member | Member |
| Slack multi-channel or single-channel guest | Guest |
| Mattermost system admin | Administrator |
| Mattermost team admin | Moderator |
| Mattermost user | Member |
| Mattermost guest | Guest |
| Teams owner (organization-wide administrator) | Administrator |
| Teams member | Member |
| Teams guest | Guest |

#### Channels and subscriptions

- **FR-043**: Every source channel that is not excluded MUST be imported into a Zulip channel. Unmatched channels are created with the source name, description and privacy.
- **FR-044**: Source channels MUST be matched to existing active Zulip channels by name, ignoring case. A merged channel keeps all its existing settings.
- **FR-045**: A private source channel MUST NOT be merged into a Zulip channel that is public or web-public. It is imported into a separate private channel.
- **FR-046**: A source channel MUST be merged into an existing private Zulip channel only when the submitting import manager or the approving owner currently has permission to add subscribers to that channel and explicitly confirms the merge. Otherwise it is imported into a separate channel with the source's privacy. An owner's confirmation is part of their approval and does not require a new preview.
- **FR-047**: Channels kept separate because of a name match MUST get a distinct, predictable name identifying the source, shown in the preview.
- **FR-048**: Current members of a source channel MUST be subscribed to its Zulip channel, except accounts deactivated in Zulip (FR-036); people who have left MUST NOT be. Existing subscriptions and personal channel settings are unchanged.
- **FR-049**: Existing history-visibility settings MUST keep working. In a channel whose history is hidden from new subscribers, newly subscribed people MUST NOT gain access to earlier Zulip messages, and imported messages MUST be visible only to people who were current members of the source channel.

#### Messages and direct messages

- **FR-050**: Threads and reply chains MUST become topics using the existing import rules. Channel messages outside a thread go to the topic `imported from <source>`.
- **FR-051**: Direct and group direct messages MUST be imported into the Zulip conversation between the same set of people, joining an existing conversation if there is one. Only participants may read them; owners and import managers gain no access.
- **FR-052**: Each imported message MUST show the mapped author as sender and the original time as its sent time.
- **FR-053**: Imported and existing messages in a conversation MUST be read in sent-time order, consistently across channel, topic, direct message and search views.
- **FR-054**: Importing MUST NOT generate emails, push or desktop notifications, unread messages, entries in *Mentions*, edit history, or automated notices about roles or subscriptions.
- **FR-055**: Reactions, custom emoji and pinned or starred state MUST be carried over where the existing converters support them. If a custom emoji name is already used in the organization, the existing emoji is kept.
- **FR-056**: Imported messages MUST be displayed exactly like any other message, with no "Imported" label.
- **FR-057**: The system MUST keep a durable record of which messages each import created. Owners MUST be able to determine whether a given message was imported, by which import, who started it and who approved it, without gaining access to messages they cannot read.
- **FR-058**: Imported content, names and files MUST get the same sanitization and safe-display treatment as content created in Zulip.

#### Files

- **FR-059**: Files attached to imported messages MUST be copied into Zulip during the run, owned by the message's sender and accessible only to people who can read a message containing them; the message links to the Zulip copy.
- **FR-060**: Files MUST be downloaded from any host the export references, not only the source service's own, subject to FR-012 to FR-014.
- **FR-061**: A file that is refused, over quota or cannot be downloaded after retries MUST NOT fail the run. Its message keeps the original link, without embedded credentials, and the file is reported.

#### Running, progress and completion

- **FR-062**: Archives MUST be treated as untrusted. Malformed archives, entries pointing outside the archive and excessive expansion MUST be rejected. The run MUST confirm the archive is readable and enough working space exists before changing the organization.
- **FR-063**: The import's page MUST show progress by phase (downloading archive, converting, downloading files, writing) with counts.
- **FR-064**: An interrupted run MUST resume without duplicating or losing data. If a run ultimately fails, the import manager and owners MUST be told why and what was already written, and MUST be able to resume it with the same archive under the same approval, re-entering credentials if needed.
- **FR-065**: On completion, the import manager and all owners MUST receive a Notification Bot direct message summarizing channels created, merged and kept separate; accounts created and matched; roles raised; messages and files imported; and anything not applied or not downloaded.
- **FR-066**: Summaries and file reports MUST NOT reveal file names or content from direct messages or private channels to someone who cannot read them; such items are counted only.
- **FR-067**: At most two imports may run at once per server, and one per organization. Others wait. Imports MUST NOT noticeably degrade normal use for any organization on the server.
- **FR-068**: The audit log MUST record each import being created, changed (including link and schedule changes), submitted, approved or declined, started, completed, failed or cancelled, with who acted and summary counts.
- **FR-069**: Operators MUST be able to see phase timings, converter warnings, per-file failures, imports started and completed per week, run duration, messages imported and failure reasons, subject to FR-010.

#### Documentation

- **FR-070**: The help center MUST have an article on importing into an existing organization, covering previews, role and access effects, link requirements and allowing internal hosts. The four existing import articles MUST link to it where relevant and no longer tell people to have their organization deleted. The Rocket.Chat article MUST say that importing into an existing organization is not supported for it.

### Key Entities

- **History import**: One attempt to bring a source workspace into an organization. Has a source, import manager, archive (upload or link), credentials, excluded channels, preview, schedule, status, approver, and completion summary. Statuses: setup, previewing, awaiting approval, approved, running, completed, failed, cancelled, declined.
- **Archive**: The exported data, with an identity that allows a replacement link to be recognized as the same or a different archive.
- **Preview**: The counts, warnings and named sensitive effects an owner approves. It is the upper limit on what the run may do to roles and access.
- **Approval**: An owner's decision on a specific archive, exclusions and preview, with who and when.
- **Person mapping**: The link from a source person to a matched or new account, and the resulting role.
- **Channel mapping**: The link from a source channel to a merged, new or separate Zulip channel, and the reason.
- **Import record**: The durable association between an import and the messages it created.
- **Who can import history**: The organization permission naming the group of import managers.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 70% of support requests to import into an existing organization are deflected within 60 days of launch.
- **SC-002**: The median time from starting to completing an import is under 4 hours for a workspace of 1 million messages, excluding time awaiting approval or a scheduled start.
- **SC-003**: At least 20 Zulip Cloud organizations complete an import in the first 30 days.
- **SC-004**: Fewer than 5% of runs fail after approval.
- **SC-005**: Previews are ready within 2 minutes for at least 90% of imports, including those using links to archives over 100 GB.
- **SC-006**: A workspace of 3.1 million messages, 2,300 people and 410,000 files can be imported within a single weekend (48 hours).
- **SC-007**: In acceptance testing, no import reactivates or deactivates an existing account, lowers a role, or raises a role or grants private-channel access not listed in the approved preview.
- **SC-008**: In acceptance testing, no source credential reaches a host outside the permitted set, and no connection reaches an internal address that is not allowed.
- **SC-009**: Every message and file in the included channels and conversations is either imported or accounted for in the completion report.
- **SC-010**: Members of an organization can send and read messages throughout an import with no planned downtime and no noticeable slowdown.

## Assumptions

### Decisions that narrow or differ from the PRD

These were made without a stakeholder available and should be confirmed by the product and engineering leads.

- **Account status applies to new accounts only.** PRD FR-11 and §8.2 apply source status to matched accounts too, which contradicts goal G4 and could deactivate active people, even the last owner. Existing accounts keep their status (FR-036).
- **Role increases are kept, but named and capped.** PRD FR-13 is retained. Because the archive is supplied by someone who may not be an owner, increases must be visible in the preview and cannot exceed it (FR-018, FR-032).
- **"Same archive" is verified.** PRD FR-4 lets the link change after approval without saying how sameness is established. Unverified, a different archive could run under an existing approval (FR-029).
- **Same-name merging has two privacy exceptions.** PRD FR-16 and FR-17 would publish private source messages in a public channel, and admit source members to an existing private channel based only on its name. FR-045 and FR-046 prevent this; other same-name channels merge as the PRD describes.
- **Downloads do not bypass outbound protections.** PRD §7.3 proposes connecting directly to any host. Hosts come from user-supplied data, and downloaded content becomes readable in Zulip, so this would let an import read internal services, especially on Zulip Cloud. An allowlist managed by the server administrator serves the partners with internal file stores (Northwind and Kestrel, both self-hosted). The server's outbound proxy already supports allowing specific internal addresses.
- **Credentials go only to the source service.** PRD FR-24 combined with FR-25 would send Slack or Microsoft credentials to any host named in an export (FR-014). Files on other hosts that require sign-in may therefore be reported as not imported.
- **Audit entries name the people responsible.** PRD §7.2 runs changes as anonymous system actions; the outcome must still be traceable to an import, its manager and its approver (FR-034).
- **No label, but a record.** The partner decision against an "Imported" label is respected. Since imported messages are attributed to colleagues with past dates from a customer-supplied file, provenance is recorded per import instead (FR-057), without new per-message fields.
- **Exclusions are fixed at submission.** PRD FR-7 says before submitting; §10 suggests until the run starts. The former is used because exclusions are part of what is approved.
- **"Teams owner" means an organization-wide administrator.** The existing converter recognizes tenant-wide administrators, not owners of individual teams. Making every individual team's owner a Zulip administrator would be excessive, so they become Members.

### Answers to the PRD's open questions

- A dry run is out of scope for this version.
- Existing custom emoji win over imported emoji with the same name.
- Completion is not announced to the organization automatically; the import manager may send the announcement.
- Rocket.Chat is out of scope.

### Scope and defaults

- Out of scope: ongoing sync; apps, workflows, Huddles recordings and plugin data; rolling back a completed import; changes to the existing new-organization import.
- Several workspaces are brought in as separate, consecutive imports. A Mattermost export with several teams is imported as one combined source.
- New accounts created for people whose channels are all excluded are still created, since the PRD maps everyone in the export.
- Unapproved and resumable failed imports expire after 30 days.
- The preview's message count is an estimate; the completion summary is exact.
- Source exports may themselves be incomplete (for example, Slack free-plan limits); the import covers only what the export contains.

### Dependencies and risks for planning

- **Message order**: Zulip currently orders message views by the order messages were stored, not by sent time, and the PRD assumes the latter. Imported messages stored later would appear after existing ones. FR-053 is a product requirement (G2), and planning must resolve how to meet it before other message work begins.
- **Retention**: Existing retention policies act on sent time, so old imported messages may be eligible for deletion immediately. This version warns; it does not change policies.
- **Host requirements**: Archive links need hosts that support partial reads. Some file-sharing services may not support this for very large files.
- The existing converters, Notification Bot, group-based permissions, audit log and upload storage are reused.
- Uploading requires the server's data import limit to be configured, which is not the case by default on self-hosted servers; links work regardless.
- Partner dates: design partners 2027-02-01, Zulip Cloud 2027-03-16, with Halden & Rowe's import on the weekend of 2027-03-27.
