# Feature Specification: History Import

**Feature Branch**: `001-history-import`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "History Import — an organization that is already using Zulip can import the history of the Slack, Mattermost or Microsoft Teams workspace it is leaving (channels, direct messages, people and files) into the organization it already has, without starting over." (PRD dated 2026-12-04; PRD requirement numbers are cited below as "PRD FR-n".)

## User Scenarios & Testing *(mandatory)*

**Terms**

- **Owner**: an organization owner.
- **Import manager**: a person in the organization's **Who can import history** group. The **creator** is the import manager who started a given import.
- **Source**: the Slack, Mattermost or Microsoft Teams workspace being left.
- **Matched account**: an existing Zulip account whose real email address equals a source person's.
- **Approved plan**: the exact set of effects shown in the preview at the moment an owner approved it (or submitted it, for owner-started imports).

### User Story 1 - Import history into the existing organization (Priority: P1)

An owner whose organization has been on Zulip for weeks starts an import, provides the source export, reviews what it will do, and runs it. Afterwards, old and new conversations sit together in the same channels, topics and direct-message conversations, from the right people and at the original times.

**Why this priority**: This is the feature. Without it, customers must delete their organization to get their history.

**Independent Test**: Take an organization with existing channels, accounts and messages; import a small export as an owner; check channels, people, messages, order and existing content.

**Acceptance Scenarios**:

1. **Given** an organization with a public channel `#design` and a source public channel `Design`, **When** the import completes, **Then** the source messages are in `#design`, its settings are unchanged, and no second channel exists.
2. **Given** a source channel with no Zulip channel of that name, **When** the import completes, **Then** a channel exists with the source's name, description and privacy, and the source channel's current members are subscribed.
3. **Given** Zulip messages from this month and source messages from last year in one topic, **When** a member opens that topic, **Then** last year's messages appear before this month's.
4. **Given** two people with an existing Zulip direct-message conversation, **When** their source direct messages are imported, **Then** both histories appear in one conversation visible only to those two.
5. **Given** an import is running, **When** members use Zulip, **Then** they can read and send messages normally, and get no notifications, unread counts or mentions from imported messages.
6. **Given** a source thread, **When** it is imported, **Then** it becomes a topic; messages outside threads are in the topic `imported from <source>`.

---

### User Story 2 - Preview and owner approval (Priority: P1)

An administrator or migration-team member who is not an owner prepares the import. They review the preview, exclude channels, choose a start time and submit. Every owner is asked to approve and sees exactly which access the import will hand out before deciding.

**Why this priority**: The person doing the work is usually not an owner, and an import can create accounts, raise roles and open channels to more people.

**Independent Test**: Submit as a non-owner import manager; verify nothing changes until an owner approves, and that the preview matches what the run does.

**Acceptance Scenarios**:

1. **Given** a non-owner submits, **When** the submission succeeds, **Then** every active owner receives a Notification Bot direct message with a summary and a link, and nothing in the organization changes until approval.
2. **Given** an owner opens the link, **When** they have not pressed **Approve**, **Then** nothing is approved; opening a link alone never decides.
3. **Given** the export would make someone an owner, administrator or moderator, or raise an existing account's role, **When** the preview is shown, **Then** each such person is listed by name, email, current role and resulting role.
4. **Given** a non-owner, including the creator, **When** they try to approve through any route, **Then** they are refused.
5. **Given** an owner declines, **When** the creator returns to the page, **Then** the import is shown as declined, with who declined it, and cannot run.
6. **Given** a channel was excluded before submission, **When** the import runs, **Then** none of its messages, files or subscriptions are imported.

---

### User Story 3 - People keep access, and offboarding is respected (Priority: P1)

Source people are matched to existing accounts by email or get new accounts. Everyone keeps access to conversations they were part of. Nobody who was offboarded in Zulip comes back, and no one gains access that was not shown to the approver.

**Why this priority**: Restoring a former employee's access or silently granting administrator rights would be a security incident.

**Independent Test**: Import an export containing one person in each combination of source status, Zulip status and role; check the resulting accounts.

**Acceptance Scenarios**:

1. **Given** a person deactivated in Zulip but active in the source, **When** the import completes, **Then** their account is still deactivated, its role is unchanged, and their old messages are attributed to it.
2. **Given** a person active in Zulip but deactivated in the source, **When** the import completes, **Then** their Zulip account is still active and its role is unchanged.
3. **Given** an active Zulip member who was a Slack Workspace Admin, and the approver saw this role change, **When** the import completes, **Then** they are an administrator.
4. **Given** a Zulip administrator who was an ordinary source member, **When** the import completes, **Then** they are still an administrator.
5. **Given** an active source person with no Zulip account, **When** the import completes, **Then** they have an active account with no password, received no invitation email, and can sign in through the organization's existing methods.
6. **Given** a private Zulip channel `#legal` to which the import manager cannot add subscribers, and a source channel `#legal`, **When** the import completes, **Then** nobody has been added to the existing channel and the source history is in a separate private channel.
7. **Given** a private source channel `#hr` and a public Zulip channel `#hr`, **When** the import completes, **Then** the private history is in a separate private channel, not the public one.

---

### User Story 4 - Large exports by link, on a schedule (Priority: P2)

An import manager with an export too large to upload pastes an `https` link to it, gets a preview within minutes, and schedules the run for a weekend. If the link will expire first, they paste a fresh one without losing the preview, approval or schedule.

**Why this priority**: Design partners have 64 GB and 118 GB exports, and two pilot runs failed on expired links.

**Independent Test**: Import from a link, replace the link after approval with one to the same archive and then with one to a different archive, and compare the results.

**Acceptance Scenarios**:

1. **Given** a link to a large export, **When** the import is set up, **Then** a preview is produced without copying the whole archive.
2. **Given** an approved import, **When** the link is replaced by one to the same archive, **Then** preview, approval and schedule are kept.
3. **Given** an approved import, **When** the link is replaced by one to a different archive, **Then** the approval no longer applies, a new preview is built, and an owner must approve again.
4. **Given** the link has expired at the scheduled time, **When** the run would start, **Then** nothing is written, the import waits for a new link, and the creator and owners are told.
5. **Given** an approved import, **When** the scheduled time arrives, **Then** it runs without anyone being signed in.

---

### User Story 5 - Files survive the source shutdown (Priority: P2)

Files attached to source messages are copied into Zulip, including files on the customer's own domains, so that links work after the source is shut down.

**Why this priority**: Preserved conversations lose much of their value without attachments, but messages are useful even if some files fail.

**Independent Test**: Import messages referencing files on the source vendor's host, another public host, an internal host, and a missing file.

**Acceptance Scenarios**:

1. **Given** a file on a public customer-owned host, **When** the import completes, **Then** the message links to a Zulip copy.
2. **Given** a self-hosted server whose server administrator has allowed an internal file host, **When** a referenced file is on that host, **Then** it is imported.
3. **Given** a referenced file on an internal address that has not been allowed, **When** the run reaches it, **Then** no request reaches that address, the message keeps its original link, and the file is listed as not downloaded.
4. **Given** a file reference on a host not operated by the source vendor, **When** it is requested, **Then** the request carries no source credentials.
5. **Given** files that cannot be downloaded, **When** the run ends, **Then** the import completes and the summary lists them.

---

### User Story 6 - Follow progress and review results (Priority: P3)

The import manager watches progress by phase. On completion or failure, they and all owners get a summary, and the organization keeps a record of who started, approved and ran the import.

**Why this priority**: Runs take hours, and people must be able to tell whether the source can be shut down.

**Independent Test**: Run one successful and one interrupted import; check the page, messages and audit record.

**Acceptance Scenarios**:

1. **Given** a running import, **When** its page is open, **Then** it shows the current phase and counts.
2. **Given** a run completes, **When** the summary is sent, **Then** it covers channels created, merged and kept separate, accounts created and matched, role changes, messages, files, and anything skipped with the reason.
3. **Given** a run is interrupted and resumed, **When** it completes, **Then** no message, file or account is missing or duplicated.
4. **Given** a completed import, **When** an owner investigates a role change, subscription or imported message, **Then** they can find which import caused it, who created that import and who approved it.

### Edge Cases

**People**

- *Missing, malformed or duplicate source email*: a person without a usable email becomes a deactivated placeholder account. Source people sharing one email become one Zulip account and are flagged in the preview.
- *Bots and apps*: they never match a human account or receive a role; their messages are attributed to inactive placeholders.
- *External people from shared channels*: they become inactive placeholders unless they match an existing account.
- *Address not permitted by the organization's email rules*: the account is created deactivated and listed.
- *Not enough licenses*: the preview says so, and the run does not start until there are enough.

**Channels and messages**

- *Existing Zulip channel of the same name is archived*: it stays archived; the source channel is imported separately.
- *Two source channels differ only by case, or a name is invalid in Zulip*: the preview shows the resulting names.
- *A channel is created, renamed or made private between approval and run*: only merges in the approved plan are performed; others are imported separately and reported.
- *Retention policy or plan history limit would delete or hide old messages*: the preview warns before submission.
- *Message with no valid timestamp, or one in the future*: it is skipped and reported.

**Runs**

- *The creator loses permission or is deactivated, or the approver stops being an active owner, before the run*: the import returns to awaiting approval.
- *Every owner is the import's creator*: an owner's own submission is sufficient.
- *The same source workspace was already imported*: the preview warns about duplicates and requires explicit confirmation.
- *Scheduled time is in the past*: rejected.
- *Another import is running in the organization, or the server limit is reached*: the import waits and shows that it is waiting.
- *The archive is corrupt, of the wrong type, encrypted, or designed to expand excessively*: it is rejected with a clear message and no changes.
- *The host cannot serve parts of a file*: setup fails with an explanation and alternatives.
- *Insufficient disk space or file quota*: detected before writing where it can be estimated; files that do not fit are listed as not imported.
- *Cancel pressed as the run starts*: exactly one wins, and the page shows which.

## Requirements *(mandatory)*

### Functional Requirements

**Access and control**

- **FR-001**: The organization MUST have a **Who can import history** permission, set to a group, defaulting to administrators and changeable only by owners. Owners always have the permission. Guests and bots MUST never have it.
- **FR-002**: Only owners and import managers MUST be able to see the **Import history** page or use any part of the feature, by any route. Every action MUST re-check the person's current permission and that the import belongs to their organization.
- **FR-003**: A non-owner MUST only be able to change, submit or cancel imports they created. They MAY see other imports' status, but not their preview details, failed-file lists or archive information. Owners may act on all imports.
- **FR-004**: Permissions MUST be as follows:

  | Action | Owner | Creator (not owner) | Other import manager |
  |--------|-------|---------------------|----------------------|
  | Start an import | Yes | Yes | Yes |
  | Exclude channels (before submission) | Yes | Yes | No |
  | Change schedule or link (before the run) | Yes | Yes | No |
  | Submit | Yes | Yes | No |
  | Approve or decline | Yes | No | No |
  | Cancel | Until the run starts | Before approval | No |

- **FR-005**: A server-wide setting MUST control whether the feature is available: on by default on Zulip Cloud, off by default for self-hosted servers in 13.0. During rollout it MUST be possible to enable it for individual organizations.

**Starting an import** (PRD FR-1 to FR-4)

- **FR-006**: Import managers MUST be able to choose Slack, Mattermost or Microsoft Teams and supply the credentials that source needs (none for Mattermost).
- **FR-007**: The archive MUST be accepted as an upload, within the server's import upload limit, or as an `https` link, which is not subject to that limit. Links using any other scheme MUST be rejected, including after redirects.
- **FR-008**: For links, setup MUST read only the parts needed for the preview and MUST NOT store a copy of the whole archive.
- **FR-009**: The creator or an owner MUST be able to replace the link until the run starts. Preview, approval and schedule are kept only if the replacement is verified as the same archive: identical people, roles, channels, memberships and conversation metadata, and an identical list of contents and sizes. Otherwise the approval MUST be withdrawn, a new preview built and approval sought again.
- **FR-010**: The run MUST repeat the FR-009 comparison against what was approved before changing anything, because the content behind an unchanged link can also change.
- **FR-011**: Archives MUST be treated as untrusted: contents MUST NOT be able to read or write outside the import's own working area, and expansion beyond safe limits MUST stop the import before any changes.

**Preview** (PRD FR-5 to FR-7)

- **FR-012**: The preview MUST be built in the background, and the creator notified when it is ready or has failed.
- **FR-013**: The preview MUST show channels to be created; channels to be merged, with their target; channels kept separate despite a matching name, with the reason; matched and new account counts; estimated messages; number of files; and date range.
- **FR-014**: The preview MUST also list the access the import would grant: each role increase and each new account above member level (name, email, old and new role), and, for each merge into an existing private channel, the people who would be added. It MUST show how many active accounts will be added and the effect on licenses.
- **FR-015**: Where a name conflicts with an existing channel the creator cannot see, the preview MUST say only that the name is unavailable.
- **FR-016**: The creator MUST be able to exclude individual channels before submission. Excluded channels are skipped entirely.

**Approval and scheduling** (PRD FR-8 to FR-10)

- **FR-017**: Submission by a non-owner MUST send every active owner a Notification Bot direct message with the preview summary, highlighting access granted under FR-014, and a link. Submission by an owner needs no separate approval.
- **FR-018**: Approving or declining MUST require a signed-in owner's explicit action on a page showing the full preview, and MUST apply to the exact preview shown; if it has changed, the owner must review it again.
- **FR-019**: The creator MUST be able to choose to start as soon as approved or at a future time, and to change that until the run starts.
- **FR-020**: An approved import MUST start without further action if, at that moment, the creator is still permitted, the approver is still an active owner, and the archive is reachable and unchanged. Otherwise nothing is written, the import waits for the missing step, and the creator and owners are told why.
- **FR-021**: The run MUST NOT grant any role, channel access or active account that is not in the approved plan. Differences found at run time MUST be resolved by granting less, and reported in the summary.

**People** (PRD FR-11 to FR-14)

- **FR-022**: People MUST be matched by real email address, ignoring case, within the organization only.
- **FR-023**: An import MUST NOT change whether an existing account is active: accounts deactivated in Zulip stay deactivated, and accounts active in Zulip stay active.
- **FR-024**: Accounts deactivated in Zulip MUST NOT receive role changes or new subscriptions; their history is still attributed to them.
- **FR-025**: People without a match MUST get a new account with the source's name, avatar and time zone, no password and no invitation email. It is active only if the person is active in the source and the organization's email rules permit the address; otherwise it is created deactivated.
- **FR-026**: Roles MUST map as follows. An active matched account gets the higher of its current role and the mapped role; the mapped role is ignored if the person is deactivated in the source.

  | Source role | Zulip role |
  |-------------|------------|
  | Slack Primary Owner, Workspace Owner, Org Owner | Owner |
  | Slack Workspace Admin, Org Admin | Administrator |
  | Slack member | Member |
  | Slack multi-channel or single-channel guest | Guest |
  | Mattermost `system_admin` | Administrator |
  | Mattermost `team_admin` | Moderator |
  | Mattermost `system_user` | Member |
  | Mattermost `system_guest` | Guest |
  | Teams organization-wide administrator | Administrator |
  | Teams member (including owners of individual teams) | Member |
  | Teams guest | Guest |

- **FR-027**: Matched accounts MUST keep their Zulip name, avatar, time zone and settings.

**Channels and conversations** (PRD FR-15 to FR-22)

- **FR-028**: Every source channel not excluded MUST be imported, and merged into the active Zulip channel of the same name (ignoring case) when FR-029 permits. A merged channel keeps all its settings.
- **FR-029**: A merge MUST happen only if both hold; otherwise the source channel is imported into a separate, clearly named channel with the source's privacy:
  1. the creator would themselves be allowed to add subscribers to the existing channel, both at preview and at run time; and
  2. the existing channel is not visible to a wider audience than the source channel (a private source channel never merges into a public or web-public one).
- **FR-030**: Active accounts of a source channel's current members MUST be subscribed to the resulting channel. People who had left MUST NOT be subscribed or gain access to a private channel's history.
- **FR-031**: Imported channels MUST never be made web-public.
- **FR-032**: Source threads and reply chains MUST become topics using the existing importers' rules; other channel messages go to the topic `imported from <source>`.
- **FR-033**: Direct and group direct messages MUST join the Zulip conversation between exactly the same people, creating it if needed, and MUST be visible only to them.
- **FR-034**: Each imported message MUST be attributed to the mapped author and keep its original time. In every message view, imported and existing messages MUST appear together in order of sent time.
- **FR-035**: Imported messages MUST NOT cause notifications, unread counts, entries in Mentions, or edit history, and MUST NOT trigger bots or integrations.
- **FR-036**: Reactions, custom emoji, and pinned and starred state MUST carry over where existing importers support them. If an emoji name is already used in the organization, the existing emoji is kept.
- **FR-037**: Imported content MUST go through the same sanitization as any other Zulip message.
- **FR-038**: Imported messages MUST be displayed like any other, with no badge or label. The system MUST nevertheless record which import each came from, so that owners can determine whether a given message was imported, by which import, and who created and approved it.

**Files and outbound requests** (PRD FR-23 to FR-26)

- **FR-039**: Files attached to imported messages MUST be copied into Zulip, owned by the message's sender, linked from the message, and accessible only to those who can access the message.
- **FR-040**: Files MUST be downloaded from any host the export references, subject to FR-041 and FR-042.
- **FR-041**: Requests for archives and files MUST NOT reach internal, private, loopback or cloud-infrastructure addresses, whether given directly, through name resolution or through a redirect. On self-hosted servers only, the server administrator (not an organization owner or import manager) MUST be able to allow specific internal destinations in server configuration. No such exception is available to customers on Zulip Cloud.
- **FR-042**: Source credentials MUST be sent only over encrypted connections to hosts operated by the source vendor (Slack for Slack tokens, Microsoft for Teams credentials), never to other hosts referenced by an export and never forwarded across a redirect to another host.
- **FR-043**: Failed downloads MUST be retried, then skipped without failing the run. The message keeps its original link, with any embedded access token removed, and the file is listed in the summary.
- **FR-044**: Downloads MUST respect limits on time and size and the organization's file storage quota. Failure messages MUST NOT disclose a remote host's response content.

**Running, progress and records** (PRD FR-27, FR-28)

- **FR-045**: The page MUST list imports with status, creator, approver and scheduled time, and show progress by phase (downloading archive, converting, downloading files, writing) with counts.
- **FR-046**: Members MUST be able to use the organization normally during a run. At most one import runs at a time per organization and two per server; others wait.
- **FR-047**: An interrupted run MUST be resumable without losing or duplicating anything. A failed run MUST notify the creator and owners of the reason and what was already written, and be resumable for 7 days under the same approved plan.
- **FR-048**: On completion, the creator and all owners MUST get a Notification Bot direct message with the summary described in User Story 6.
- **FR-049**: The organization's audit record MUST include each import being created, submitted, approved, declined, started, completed, failed and cancelled, plus link replacements, with who acted. Every account, role, channel and subscription change made by a run MUST be traceable to the import, its creator and its approver.
- **FR-050**: Credentials and archive links MUST be stored protected, never shown again after entry, and never written to logs. Logged or displayed file addresses MUST have embedded access tokens removed.
- **FR-051**: Credentials, uploaded archives, links and temporary data MUST be deleted when an import completes, is declined or cancelled, or when a failed import's resume period ends. Imports left unsubmitted or unapproved for 30 days MUST be cancelled and cleaned up.
- **FR-052**: Operators MUST be able to measure imports started and completed, run duration, messages imported and failure reasons.

**Documentation**

- **FR-053**: The help center MUST have an article on importing history into an existing organization, covering owner review of access changes, separate channels and link replacement. The existing import articles MUST link to it instead of telling customers to have their organization deleted. Server documentation MUST explain how to enable the feature and allow internal file hosts.

### Key Entities

- **History import**: one attempt to bring in a source's history. Has a creator, source, archive, credentials, excluded channels, preview, status, approver, schedule, progress and summary; belongs to one organization.
- **Preview / approved plan**: the import's expected effects (channels, people, access granted, volume), tied to a specific archive. Approval applies to this, not to the import in general.
- **Archive**: the export file, uploaded or linked, with an identity that lets a replacement be recognized as the same or different.
- **Person mapping**: how a source person corresponds to a matched, new or placeholder account, and the resulting role.
- **Channel mapping**: how a source channel corresponds to a merged, new or separate channel, or is excluded, with the reason.
- **Import provenance**: the link from an imported message or a resulting change back to its import.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 70% of support requests to import into an existing organization are deflected within 60 days of launch.
- **SC-002**: Median time from starting an import to completion is under 4 hours for a 1-million-message workspace, excluding time spent waiting for approval or a scheduled start.
- **SC-003**: At least 20 Cloud organizations complete an import in the first 30 days.
- **SC-004**: Fewer than 5% of approved runs fail.
- **SC-005**: 90% of previews are ready within 2 minutes, including for linked archives over 100 GB.
- **SC-006**: A workspace with 2,300 people, 3.1 million messages and 410,000 files completes within a single weekend.
- **SC-007**: Across all acceptance tests and design-partner runs, no account deactivated in Zulip becomes active, and no one gains a role or private-channel access that was not in the approved plan.
- **SC-008**: In security testing, no archive or file reference reaches a disallowed internal address, and no source credential reaches a host outside the source vendor.
- **SC-009**: Every message in non-excluded conversations is either imported exactly once or counted in the summary with a reason, including after an interrupted run.
- **SC-010**: In sampled topics and conversations with both old and new messages, 100% are shown in sent-time order.

## Assumptions

### Decisions that change or narrow the PRD

These were made without the product team and should be confirmed by the PM and engineering lead.

1. **Account status never changes on matched accounts** (FR-023, FR-024). PRD FR-11 and §8.2 apply source status to matched accounts, which would reactivate people offboarded in Zulip, contradicting goal G4. The reverse would also deactivate people simply because they had already left the source for Zulip. Source status therefore applies only to new accounts.
2. **Role increases are kept, but must be seen and approved by name** (FR-014, FR-021). Roles come from an export the import manager supplies, so they could otherwise make themselves an owner. The PRD's preview did not show role changes.
3. **"Teams owner" means an organization-wide administrator** (FR-026). Ordinary staff can own an individual team, so mapping that to Zulip administrator would grant broad rights by accident. The PRD's role table otherwise takes precedence over the existing importers, which map some roles higher.
4. **Name matching alone does not open a channel** (FR-029). PRD FR-16 and FR-17 would let anyone who can supply an export add people to a private Zulip channel by naming a source channel after it, and would publish private source history into a same-named public channel. Import managers who want a private-channel merge can first be given permission to add subscribers there.
5. **Direct connections to any host are not adopted** (FR-041). PRD §7.3 bypasses the outgoing-request protections, letting an export or link probe the server's internal network, including Zulip Cloud's. The two partners with internal file hosts, Northwind and Kestrel, are self-hosted, and Zulip's existing outgoing proxy already lets server administrators allow specific addresses, so their need is still met.
6. **Credentials go only to the source vendor** (FR-042). PRD FR-24 and FR-25 combined would send the Slack token to any host named in an export. Consequence: files on customer hosts that require sign-in will not download and will be listed. Halden & Rowe's EKM files and Kestrel's SharePoint files should be tested early for this.
7. **Update link is tied to the approved archive** (FR-009, FR-010). Otherwise an approved import could be pointed at a different export. File bodies in a large linked archive cannot be fully compared without downloading it, so the comparison covers everything that determines people, roles and access, plus the list of contents.
8. **Provenance is recorded but not displayed inline** (FR-038). The partners' request for no badge is respected. The PRD's "no new per-message fields" is not adopted as a constraint, because an export can attribute any words to any person, and organizations such as Halden & Rowe rely on messages as records. How provenance is stored is left to planning.
9. **System-applied changes stay attributable** (FR-049). PRD §7.2 applies changes with no acting person; the import, creator and approver must still be traceable.
10. **Import details are limited to the creator and owners** (FR-003), since previews can name private channels.
11. **Credentials are also deleted for cancelled, declined, failed and abandoned imports** (FR-051); the PRD covered only completed runs. The 7-day and 30-day periods are chosen defaults.

### PRD open questions

- A dry run is out of scope for this version.
- Existing custom emoji win on name conflicts.
- The completion message goes only to the creator and owners; the creator can post an announcement manually.
- Rocket.Chat is out of scope.

### Scope boundaries

- Not included: ongoing sync; source apps, workflows, call recordings and plugin data; rolling back a completed import; removing duplicates between separate imports; changes to the new-organization import flow.
- Organizations merging several workspaces, such as Openfield, run one import per workspace, one after another.

### Dependencies and risks for planning

- **Message order is the largest technical risk.** Zulip's message views currently order by the order in which messages were stored, not by sent time, so adding old messages to an existing organization does not by itself satisfy FR-034. Planning must resolve this before other message work.
- The existing Slack, Mattermost and Teams importers are reused, and their format support bounds this feature's.
- Customers obtain the export themselves; private channels and direct messages are imported only if the export contains them.
- Links must point to hosts that allow partial downloads; otherwise the customer uploads the file or uses another host.
- Notification Bot, group-based permissions, audit records, licensing and file quotas already exist and are reused.
- Target dates: design partners 2027-02-01, Zulip Cloud 2027-03-16, Zulip Server 13.0. Halden & Rowe need their run on the weekend of 2027-03-27, before their Slack contract ends 2027-03-31.
