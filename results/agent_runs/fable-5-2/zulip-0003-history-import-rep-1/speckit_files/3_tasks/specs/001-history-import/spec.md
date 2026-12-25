# Feature Specification: History Import into an Existing Organization

**Feature Branch**: `001-history-import`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization" (PRD last updated 2026-12-04, approved for build; targets Zulip Cloud 2027-03-16 and Zulip Server 13.0)

## Overview

Today every Zulip data import creates a new organization. An organization that
piloted Zulip alongside Slack, Mattermost or Microsoft Teams has to choose
between its Zulip history and its legacy history. History Import lets such an
organization bring the legacy workspace's channels, direct messages, people and
files into the organization it already has, as a one-time import, with no new
organization, no downtime and no support ticket.

Goals carried from the PRD:

- **G1** Import into the organization you already have (Cloud and self-hosted).
- **G2** History reads as if it had always been in Zulip.
- **G3** People keep access to the conversations they were part of.
- **G4** Respect offboarding: people deactivated in Zulip stay deactivated.
- **G5** Owners stay in control: they see what an import will do before it
  happens and approve imports they did not start.

An export archive is a file the import manager supplies, and everything in it
(people, email addresses, roles, channel names, memberships, message authors,
timestamps, file links) is whatever that file says. This specification
therefore treats the archive as untrusted input and adds one principle that the
PRD implies through G4 and G5 but does not state:

> **An import never gives anyone access, a role or an account status that the
> approving owner has not explicitly seen and approved, and never reaches
> network locations or discloses credentials beyond what the server's
> operators have allowed.**

Where individual PRD statements conflict with this principle, this
specification resolves the conflict and records the decision in
[Assumptions](#assumptions) under "Decisions that depart from the PRD".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set up an import and review its preview (Priority: P1)

An import manager (a member of the organization's **Who can import history**
group, or an owner) opens **Organization settings → Import history**, clicks
**Start import**, picks Slack, Mattermost or Microsoft Teams, supplies the
source credentials that source needs, and provides the export archive either as
an upload or as an `https` archive link. Within a couple of minutes they are
notified that a preview is ready. The preview tells them what the import will
do to the organization: channels to be created and merged, people matched and
created, every proposed change to roles and channel access, and the expected
volume. They exclude channels they do not want, then pick "start as soon as
approved" or a scheduled start time and submit.

**Why this priority**: Nothing else can happen without setup and a truthful
preview; the preview is also the basis of owner control (G5).

**Independent Test**: With a sample export for each source, create an import,
wait for the preview, and compare every number and list in the preview with the
known contents of the export and of the test organization. No change is made to
the organization's channels, people or messages.

**Acceptance Scenarios**:

1. **Given** a user in the Who can import history group, **When** they open
   Organization settings, **Then** they see an Import history page listing past
   and in-progress imports with status, started by, approved by and scheduled
   time, and a Start import button.
2. **Given** a user who is neither an owner nor in that group, **When** they
   try to open the page or call any History Import operation, **Then** they are
   refused and learn nothing about existing imports.
3. **Given** a Slack export uploaded within the server's upload size limit and
   a valid bot token, **When** setup completes, **Then** a preview appears
   (normally within two minutes) and the import manager is notified.
4. **Given** an archive link to a 100 GB export on public cloud storage,
   **When** setup completes, **Then** the preview is produced in minutes
   without the server storing a copy of the archive.
5. **Given** a preview, **When** the import manager excludes three channels,
   **Then** the preview's counts update and those channels are skipped
   entirely by the run.
6. **Given** an archive link that points at the server itself, at a private or
   link-local address, or at a host that redirects to one, **When** setup is
   attempted on a server whose operators have not allowed that destination,
   **Then** the link is rejected with a clear message and no request content
   from that destination is shown, stored or timed in a way the user can
   observe.
7. **Given** an invalid archive (not an export of the chosen source, corrupt,
   or wrong credentials), **When** the preview job runs, **Then** the import
   shows a clear failure reason and can be discarded.

---

### User Story 2 - Owners approve, schedule and control imports (Priority: P1)

When an import manager who is not an owner submits an import, every owner gets
a Notification Bot direct message with the preview summary and a link. The link
opens the import's page, where the owner sees the full preview, including each
sensitive change that needs their explicit decision (role elevations,
privacy-sensitive channel merges), and chooses **Approve** or **Decline**. Once
approved, the import starts immediately or at its scheduled time with no
further action. Until the run starts, the import manager can change the
scheduled time or replace an expired archive link; owners can cancel.

**Why this priority**: An import changes accounts, roles, channel membership
and message history across the whole organization. Owner approval is the only
human control over an unattended job, so it must be meaningful: what runs must
be what was approved.

**Independent Test**: Submit an import as a non-owner import manager, verify
all owners are messaged, approve as one owner, and verify the run starts at the
scheduled time. Separately verify each refusal path (non-owner approval,
changed archive, changed permissions) without running a full import.

**Acceptance Scenarios**:

1. **Given** an import submitted by a non-owner, **When** it is submitted,
   **Then** every active owner receives a Notification Bot direct message with
   the preview summary and a link to the import's page, and the import waits
   for approval.
2. **Given** an import submitted by an owner, **When** they submit it after
   making their decisions on the sensitive changes in the preview, **Then** it
   is approved by that submission and no separate approval is requested.
3. **Given** an import awaiting approval, **When** a non-owner (including the
   import manager who created it) attempts to approve or decline it, **Then**
   the attempt is refused.
4. **Given** an approval link opened by an owner, **When** the page loads,
   **Then** nothing is approved until the owner presses Approve; opening or
   previewing the link never changes the import's state.
5. **Given** an approved import with a scheduled start, **When** that time
   arrives, **Then** the run starts without anyone being signed in.
6. **Given** an approved import that has not started, **When** the import
   manager changes the scheduled time, **Then** the approval is kept.
7. **Given** an approved import with an expired archive link, **When** the
   import manager uses Update link with a fresh link to the same archive,
   **Then** the import keeps its preview, approval and schedule.
8. **Given** an approved import whose archive link now leads to an archive
   whose effects differ from the approved preview (different people, roles,
   channels, memberships, conversations or volume beyond estimation
   tolerance), **When** the run starts, **Then** nothing is written to the
   organization, the import returns to awaiting approval with a fresh preview,
   and the import manager and owners are told why.
9. **Given** an approved import, **When** before the run starts the approving
   owner stops being an active owner, or the import's creator is deactivated
   or loses permission to import history, **Then** the run does not start
   until a current owner approves it again.
10. **Given** an import in any state before running, **When** an owner cancels
    it (or its creator cancels it before approval), **Then** it never runs and
    its stored credentials and uploaded archive are removed.

---

### User Story 3 - History appears in the right places (Priority: P1)

After the run, members find their legacy conversations in Zulip: channel
history in channels, threads as topics, direct messages in the matching
direct-message conversations, each message from the right person at its
original time, with reactions and files. Nobody is notified about old messages.

**Why this priority**: This is the product value (G2). Without it the feature
does not exist.

**Independent Test**: Run an approved import of a small known export into a
test organization that already has messages, and compare channels, topics,
direct-message conversations, senders, timestamps, reactions and attachments
with the export; verify no notifications, unreads or mentions result.

**Acceptance Scenarios**:

1. **Given** a source channel with no Zulip channel of the same name, **When**
   the run completes, **Then** a channel exists with the source's name,
   description and privacy, containing the source channel's messages.
2. **Given** a public source channel and an existing public (not web-public)
   Zulip channel with the same name ignoring case, **When** the run completes,
   **Then** the messages are in the existing channel and its settings
   (privacy, history visibility, permissions, folder, description) are
   unchanged.
3. **Given** threaded and unthreaded source messages, **When** imported,
   **Then** threads become topics following the existing converters' rules
   and unthreaded messages are in the topic `imported from <source>`.
4. **Given** a source direct-message or group direct-message conversation,
   **When** imported, **Then** its messages are in the Zulip direct-message
   conversation between the same people, joined with any messages those
   people already exchanged in Zulip, ordered by sent time.
5. **Given** any imported message, **When** viewed, **Then** it shows the
   mapped sender and the original sent time, appears in the feed like any
   other message (no "imported" label), and sorts by sent time among existing
   messages.
6. **Given** a completed run, **When** any member checks their notifications,
   unread counts, Mentions view and message edit history, **Then** none of
   them contain anything caused by imported messages.
7. **Given** an imported message, **When** an administrator needs to know
   where it came from, **Then** they can determine that it was imported, and
   by which import, even though the message carries no visible label.
8. **Given** the run is in progress, **When** members use the organization,
   **Then** it remains fully usable.

---

### User Story 4 - People are matched or created without changing who can do what (Priority: P1)

Each person in the export with a real email address is matched to an existing
account by that address, or gets a new account. Matched accounts keep
everything they have in Zulip. New accounts can sign in with the
organization's existing sign-in methods. Roles from the source workspace are
carried over only as far as the approving owner has explicitly agreed, and
nobody's activation status in Zulip is changed by an import.

**Why this priority**: Accounts, roles and activation status are the
organization's access-control state. Getting this wrong hands out
administrator or owner rights, or re-admits people who were offboarded.

**Independent Test**: Import an export whose people include matches, new
people, deactivated people, people with higher and lower source roles, and
people without an email; compare every affected account before and after.

**Acceptance Scenarios**:

1. **Given** an export person whose email equals (ignoring case) the real
   email of an existing human account, **When** imported, **Then** their
   messages and memberships map to that account and its name, avatar, time
   zone and settings are unchanged.
2. **Given** a matched account that is deactivated in Zulip and active in the
   source, **When** the run completes, **Then** the account is still
   deactivated, has gained no role and no channel subscriptions, and its
   historical messages are attributed to it.
3. **Given** a matched account that is active in Zulip and deactivated or
   deleted in the source, **When** the run completes, **Then** the account is
   still active.
4. **Given** a matched account whose mapped source role is higher than its
   Zulip role, **When** the preview is built, **Then** the proposed elevation
   is listed by person, with current and proposed role, and is off by default.
5. **Given** a listed elevation that the approving owner did not explicitly
   select, **When** the run completes, **Then** that account's role is
   unchanged.
6. **Given** a listed elevation the approving owner selected, **When** the run
   completes, **Then** the account has the higher role and the change is
   recorded in the audit log, attributed to the import and its approver.
7. **Given** a matched account whose mapped source role is lower than its
   Zulip role, **When** the run completes, **Then** its role is unchanged.
8. **Given** an export person with no matching account, an email address the
   organization would accept for a new member, and active status in the
   source, **When** the run completes, **Then** an active account without a
   password exists, with the source name, avatar and time zone, the Member
   role (or Guest if the source says guest) unless a higher role was
   explicitly approved, and no invitation email was sent.
9. **Given** an export person with no matching account who is deactivated or
   deleted in the source, or whose email the organization's sign-up
   restrictions would not accept, **When** the run completes, **Then** their
   account exists for attribution but is deactivated.
10. **Given** an export person with no real email address (for example a
    source bot or integration), **When** imported, **Then** they are never
    matched to an existing account and the account created for attribution
    cannot be signed into.
11. **Given** an export person whose email belongs to a Zulip bot or system
    account, **When** imported, **Then** they are not matched to it and no
    imported message is attributed to a bot or system account that already
    exists.

---

### User Story 5 - Channel access is preserved, not widened (Priority: P1)

Members of a source channel keep access to its history in Zulip. An import
does not let anyone into existing Zulip content they could not already reach,
and does not show formerly private source history to a wider audience, unless
an owner who is entitled to make that change has explicitly approved it for
that channel.

**Why this priority**: Channels are matched by name alone. Without these rules
a source channel that happens to be (or is made to be) called `#leadership`
or `#hr` would subscribe its members to the organization's private channel of
that name, and a private source channel could be poured into a public or
web-public one.

**Independent Test**: Import an export containing channels whose names collide
with public, web-public, private and archived Zulip channels, with members who
are and are not already subscribed and who are guests; compare each channel's
subscribers and visible history before and after.

**Acceptance Scenarios**:

1. **Given** a newly created channel, **When** the run completes, **Then**
   its subscribers are exactly the current members of the source channel
   whose mapped accounts are active; people who had left the source channel
   are not subscribed.
2. **Given** a public source channel merged into an existing public Zulip
   channel, **When** the run completes, **Then** current source members who
   are active non-guest accounts are subscribed, and existing subscribers and
   settings are unchanged.
3. **Given** a source member who maps to a Zulip guest and a merge into an
   existing channel the guest is not subscribed to, **When** the run
   completes, **Then** the guest is not subscribed and the completion summary
   lists them so someone with permission can add them.
4. **Given** a source channel whose name matches an existing **private**
   Zulip channel, **When** the preview is built, **Then** the merge is not
   proposed by default: the source channel is planned as a separate new
   channel with a distinguishable name, and the preview reveals nothing about
   the private channel other than that the name is taken.
5. **Given** the same collision, **When** an owner who can already read that
   private channel and is permitted to add subscribers to it explicitly
   approves the merge for that channel after seeing how many people would
   gain access, **Then** the merge happens and those members are subscribed.
6. **Given** the same collision, **When** the approving owner cannot read
   that private channel or cannot add subscribers to it, **Then** the merge
   option is unavailable to them.
7. **Given** a **private** source channel whose name matches an existing
   public Zulip channel, or any source channel whose name matches a
   **web-public** Zulip channel, **When** the preview is built, **Then** the
   merge is off by default (separate new channel) and can be enabled only by
   an owner's explicit per-channel approval that states who will be able to
   read the imported history afterwards.
8. **Given** a source channel whose name matches an archived Zulip channel,
   **When** imported, **Then** it is not merged into the archived channel.
9. **Given** imported direct messages, **When** the run completes, **Then**
   only the participants of each conversation can read them; the import
   manager and owners gain no access to other people's direct messages, in
   the preview, the progress view, the summary or afterwards.

---

### User Story 6 - Files come along safely (Priority: P2)

Files attached to source messages are downloaded during the run, stored as
Zulip uploads owned by the message's sender, and linked from the imported
message, so links survive the shutdown of the source workspace. Files that
cannot be fetched do not fail the run.

**Why this priority**: Partners need files, but message history is valuable
without them, and file fetching is where the server makes requests to
addresses named by untrusted data.

**Independent Test**: Import an export referencing files on the source
vendor's hosts, on an operator-allowed internal host, on a non-allowed internal
address, and on a dead link; verify which become Zulip uploads, which remain
links, what the summary lists, and which hosts received credentials.

**Acceptance Scenarios**:

1. **Given** a Slack message with a file on Slack's file host, **When**
   imported, **Then** the file is a Zulip upload owned by the message's sender
   and the message links to it.
2. **Given** a file link on a public host other than the source vendor's
   (for example a customer-domain file store reachable from the server),
   **When** imported, **Then** the file is downloaded and stored the same way,
   and the request carried no source credentials.
3. **Given** a file link that resolves to the server itself, or to a private,
   loopback, link-local or otherwise non-public address the server's operators
   have not allowed, including via redirect, **When** the run reaches it,
   **Then** it is not fetched, the message keeps its original link, and the
   summary lists it as not downloaded.
4. **Given** a self-hosted server whose operators have allowed their internal
   file store for outgoing requests, **When** an import references files
   there, **Then** those files are downloaded.
5. **Given** a file that fails after retries, exceeds the size the
   organization could upload, or would exceed the organization's storage
   quota, **When** the run completes, **Then** the run still completes, the
   message keeps the original link and the summary lists the file.
6. **Given** any file request, **When** its destination is not a host
   operated by the source vendor for serving that workspace's files, **Then**
   the request does not carry the Slack token or Microsoft Graph credentials,
   and credentials are never forwarded across a redirect to another host.

---

### User Story 7 - Follow progress and get a completion summary (Priority: P2)

The import manager and owners watch the run by phase and receive a summary
when it ends, including what was skipped and why.

**Why this priority**: Runs take hours; people need to know the state and what
to follow up on, but the import itself works without it.

**Independent Test**: Run an import and observe the page through each phase;
verify the final direct message and the stored summary against the result.

**Acceptance Scenarios**:

1. **Given** a running import, **When** the import manager or an owner views
   it, **Then** they see the current phase (downloading archive, converting,
   downloading files, writing) with counts.
2. **Given** a completed import, **When** it finishes, **Then** the import
   manager and all owners receive a Notification Bot direct message
   summarising channels created and merged, accounts created and matched,
   roles changed, messages and files imported, files not downloaded, and
   people not subscribed because of the access rules.
3. **Given** a run that fails part-way, **When** it stops, **Then** the import
   manager and owners are told the phase and reason, what was already written
   is stated, and retrying resumes without duplicating messages, accounts,
   channels or files.
4. **Given** channel names, people's names or file names taken from the
   archive, **When** they appear in the preview, notifications or summary,
   **Then** they are shown as plain text and cannot produce mentions, links,
   formatting or active content.

---

### User Story 8 - Owners decide who can import history (Priority: P3)

Owners choose which group may start imports through a **Who can import
history** setting in Organization permissions, defaulting to Administrators.
Server operators decide whether the feature is available at all.

**Why this priority**: The default (administrators) is enough for a first
release; delegation to a migration team is a refinement.

**Independent Test**: Change the setting to a custom group and verify that
members of the group, and only they and owners, can start imports.

**Acceptance Scenarios**:

1. **Given** a new or existing organization, **When** the feature becomes
   available, **Then** Who can import history is set to Administrators.
2. **Given** an owner, **When** they set it to a custom group, **Then**
   members of that group can start imports; a non-owner cannot change the
   setting.
3. **Given** the setting, **When** someone tries to set it to a group that
   includes guests or everyone on the internet, **Then** that choice is not
   offered; guests and bots can never start, view or manage imports.
4. **Given** a server where History Import is disabled, **When** any user
   opens Organization settings or calls any History Import operation, **Then**
   the page is absent and every operation is refused.

---

### Edge Cases

- **Archive changes or link swap after approval**: covered by Story 2
  scenario 8; the run compares what it is about to do with what was approved
  before writing anything.
- **Archive link expires mid-run**: the run fails cleanly at the download
  phase with a reason that tells the import manager to update the link and
  retry; nothing is half-written from a truncated archive.
- **Archive link host does not support range requests**: setup reports that
  the link cannot be previewed and suggests upload or different storage.
- **Malformed or hostile archive**: entries that would be written outside the
  working area, links inside the archive, extreme compression ratios, absurd
  entry counts or metadata sizes are rejected; the import fails with a reason
  and the server's disk and memory stay within configured limits.
- **Archive larger than free working space**: the run refuses to start (or
  stops) with a clear reason rather than filling the disk.
- **Two export people with the same email**, or an export person whose email
  matches more than one account: treated as one person where unambiguous;
  otherwise the preview flags it and the import cannot be submitted until the
  channel or person data is excluded or the archive is fixed.
- **Export person email equals a reserved or system address**: not matched,
  and no sign-in-capable account is created for it.
- **Source channel names that are not valid Zulip channel names, or two source
  channels whose names differ only by case**: the preview shows the adjusted
  names that will be used.
- **Thread topic name equals an existing topic in a merged channel**: imported
  messages join that topic in sent-time order (G2).
- **Imported messages dated in the future**: rejected as invalid data; the
  preview's date range makes this visible beforehand.
- **Merged private channel with protected history**: who can read the
  imported messages follows that channel's existing history rules.
- **Custom emoji whose name already exists in Zulip**: Zulip's emoji is kept;
  imported messages and reactions using that name show Zulip's emoji.
- **Same workspace imported twice** (for example one import per semester from
  a fresh export, or an accidental repeat): the preview warns when the archive
  matches or overlaps a previously completed import, so the import manager can
  avoid duplicate history.
- **New accounts would exceed the organization's plan or licence limits**: the
  preview shows the shortfall and the import cannot be approved until it is
  resolved.
- **Owners change between submission and approval**: any current active owner
  can approve; newly added owners can see the pending import.
- **Import manager removed from the group while their import is in setup**:
  they lose access to it; owners can still cancel it.
- **An organization already has an import in progress**: a second import can
  be prepared but not run until the first reaches a final state.
- **Server restart during a run**: the run resumes or fails cleanly; it is
  never left "running" forever.
- **Credentials rejected by the source at run time** (token revoked after
  preview): the run fails before writing, with a reason.

## Requirements *(mandatory)*

Each requirement notes the PRD item it derives from. Requirements marked
**[departs from PRD]** or **[adds to PRD]** are explained in Assumptions.

### Functional Requirements

**Access and availability**

- **FR-001**: The system MUST provide an Import history page in Organization
  settings, listing the organization's imports with status, who started each,
  who approved it and its scheduled time, with a control to start an import.
  (PRD §5.1, §6)
- **FR-002**: The system MUST provide an organization setting, Who can import
  history, that names a group; it MUST default to Administrators, be editable
  only by owners, and be shown with the other organization permissions.
  (PRD §4, §11)
- **FR-003**: Only owners and members of that group ("import managers") MAY
  view the Import history page or create imports. Guests and bots MUST never
  be able to, and the setting MUST NOT accept a group that includes guests or
  unauthenticated users. **[adds to PRD]**
- **FR-004**: A non-owner import manager MUST be able to modify, submit or
  cancel only imports they created; every operation MUST be limited to
  imports belonging to the caller's own organization and MUST be refused
  identically for imports that do not exist and imports in another
  organization. (PRD §10)
- **FR-005**: Every History Import operation MUST enforce the permissions in
  the table below on the server, for both the web app and the API, and MUST
  enforce that the operation is valid for the import's current state (for
  example, only an import awaiting approval can be approved, and only once).
  (PRD §9.1, §10)

  | Action | Owner | Import manager (not owner) | Others |
  |--------|-------|----------------------------|--------|
  | See the Import history page and imports | Yes | Yes | No |
  | Start an import; upload or link an archive | Yes | Yes | No |
  | Exclude channels (before submitting) | Yes | Own imports | No |
  | Change scheduled time; update link (until the run starts) | Yes | Own imports | No |
  | Submit | Yes | Own imports | No |
  | Approve or decline; decide on sensitive changes | Yes | No | No |
  | Cancel | Until the run starts | Own imports, before approval | No |
  | Change Who can import history | Yes | No | No |

- **FR-006**: Server operators MUST be able to enable or disable History
  Import for the whole server; it is enabled by default on Zulip Cloud and
  disabled by default on self-hosted servers in the first release. During the
  phased rollout it MUST be possible to enable it for individual
  organizations. When disabled, the page is hidden and all operations are
  refused. (PRD §11)

**Setup**

- **FR-007**: The import manager MUST choose a source (Slack, Mattermost or
  Microsoft Teams) and supply the credentials that source's existing converter
  needs (Slack bot token; Microsoft Graph credentials; none for Mattermost).
  (PRD FR-1)
- **FR-008**: The archive MUST be accepted either as an upload, limited by the
  server's existing web import size limit, or as an `https` archive link.
  Links using any other scheme, or containing embedded credentials in the
  user-info part, MUST be rejected. (PRD FR-2)
- **FR-009**: For archive links, the system MUST NOT store a copy of the
  archive during setup; the preview reads only the archive's table of contents
  and the metadata it needs, and the run reads the archive from the link when
  it starts. (PRD FR-3)
- **FR-010**: Until the run starts, the import's creator or an owner MUST be
  able to replace the archive link with a fresh link to the same archive
  without losing the preview, approval or schedule, subject to FR-026.
  (PRD FR-4)
- **FR-011**: Source credentials and archive links are secrets. The system
  MUST protect stored credentials at rest; MUST never return credentials to
  any user after they are submitted; MUST show an archive link only to its
  creator and to owners, and to others only as a host name; MUST keep
  credentials and the secret parts of links (query strings, tokens) out of
  logs, error messages, notifications and audit records; and MUST delete
  stored credentials and any uploaded archive when the import reaches any
  final state (completed, failed without retry pending, cancelled, declined)
  or after 30 days without progress. (PRD §8.1) **[adds to PRD]**

**Outbound requests**

- **FR-012**: Every outbound request made for an import (archive links, file
  downloads, source APIs) MUST be subject to the server's existing protections
  for outgoing requests: by default it MUST NOT reach the server itself or
  loopback, private, link-local, cloud-metadata or other non-public addresses,
  and this MUST hold after DNS resolution and after every redirect.
  **[departs from PRD §7.3]**
- **FR-013**: Server operators (not organization users) MUST be able to allow
  specific internal hosts or networks for outgoing requests, using the
  server's existing mechanism for such exceptions, so that self-hosted
  organizations can import files from their own file stores. Zulip Cloud MUST
  NOT allow non-public destinations. **[departs from PRD §7.3]**
- **FR-014**: Source credentials MUST be sent only to hosts operated by the
  source vendor for that purpose (Slack's API and file hosts for the Slack
  token; Microsoft's Graph and tenant file endpoints for Graph credentials)
  and MUST NOT be sent to any other host named in the archive or reached by
  redirect. Server operators MAY add specific additional hosts that should
  receive source credentials. **[departs from PRD FR-24/FR-25]**
- **FR-015**: Outbound requests MUST have time, size and retry limits, so that
  a slow or endless response cannot stall a run or exhaust storage. Responses
  to archive-link and file requests MUST NOT be exposed to users except as
  the imported files themselves and coarse success/failure reasons.
  (PRD §7.3) **[adds to PRD]**

**Preview**

- **FR-016**: After setup the system MUST build a preview in the background
  without changing anything in the organization, and notify the import
  manager when it is ready or has failed. (PRD FR-5)
- **FR-017**: The preview MUST show: channels to be created; source channels
  to be merged into an existing channel, each shown as source → existing;
  people matched to existing accounts and new accounts to be created;
  estimated message count; number of files to download; and the date range.
  (PRD FR-6)
- **FR-018**: The preview MUST additionally list every change that affects
  access, each as an individual item: **[adds to PRD]**
  - each existing account whose role would rise, with current and proposed
    role;
  - each new account that would receive a role above Member;
  - new accounts that will be created deactivated, with the reason, as counts;
  - each channel-name collision that is privacy-sensitive under FR-036, with
    the default outcome and, where an owner may override it, how many people
    would gain access or who would be able to read the imported history;
  - the number of new active accounts against any plan or licence limit;
  - a warning if the archive matches or overlaps a previous completed import.
- **FR-019**: The preview MUST NOT disclose message content, direct-message
  participants, or anything about existing private channels beyond the fact
  that a name is taken; it MUST NOT disclose existing accounts' email
  addresses to a viewer who could not otherwise see them. **[adds to PRD]**
- **FR-020**: Before submitting, the import manager MUST be able to exclude
  individual source channels; excluded channels are skipped entirely
  (messages, files and subscriptions). Exclusions MUST NOT be changeable
  after submission. (PRD FR-7)

**Approval and scheduling**

- **FR-021**: Submitting an import created by a non-owner MUST send every
  active owner a Notification Bot direct message containing the preview
  summary, including the count of sensitive changes awaiting a decision, and
  a link to the import's page. (PRD FR-8)
- **FR-022**: Only an owner MAY approve or decline. Approval and decline MUST
  be explicit actions on the import's page by a signed-in owner; following
  the link alone MUST NOT change anything. An import submitted by an owner is
  approved by that owner's submission. (PRD FR-8)
- **FR-023**: Each sensitive change listed under FR-018 (role elevations,
  elevated new accounts, overridable channel merges) MUST default to "not
  applied" and take effect only if the approving owner explicitly selects it.
  Approving an import without selecting any still imports the history.
  **[departs from PRD FR-13/FR-16]**
- **FR-024**: The import manager MUST choose between starting as soon as
  approved and a scheduled start time, and MUST be able to change the
  scheduled time until the run starts. Once approved, the import MUST start
  at that time with no further action. (PRD FR-9, FR-10)
- **FR-025**: Owners MUST be able to cancel any import until its run starts;
  the creator MUST be able to cancel their own import before approval.
  (PRD FR-10, §10)
- **FR-026**: Approval applies to the previewed effects, not to a link. Before
  writing anything, the run MUST verify that the archive it has obtained
  produces the people, roles, statuses, channels, merges, memberships and
  direct-message conversations that were previewed and approved, with message
  and file counts within estimation tolerance. If not, the run MUST stop
  without changes, return the import to awaiting approval with a new preview,
  and notify the import manager and owners. This applies whether or not the
  link was updated. **[adds to PRD FR-4/FR-10]**
- **FR-027**: When the run is about to start, the system MUST confirm that the
  approver is still an active owner and that the creator is still active and
  still permitted to import history; otherwise the import MUST wait for a
  fresh approval by a current owner. **[adds to PRD]**

**People**

- **FR-028**: Each export person with a real email address MUST be matched to
  an existing human account in the organization whose real email address is
  equal ignoring case. Bots and system accounts MUST never be matched, and
  export people without a real, source-provided email address MUST never be
  matched. (PRD FR-11)
- **FR-029**: A matched account MUST keep its name, avatar, time zone,
  settings and **activation status**. An import MUST NOT reactivate a
  deactivated account or deactivate an active one, and a deactivated matched
  account MUST NOT gain subscriptions, group memberships or roles. (PRD FR-14,
  G4) **[departs from PRD §8.2 "Account status"]**
- **FR-030**: A matched account's role MUST never be lowered by an import. It
  is raised to the mapped source role only where the approving owner selected
  that elevation (FR-023). The mapping from source roles is the PRD's role
  table: (PRD FR-13, §8.2) **[departs from PRD FR-13]**

  | Source role | Mapped Zulip role |
  |-------------|-------------------|
  | Slack Primary Owner, Workspace Owner, Org Owner (Grid) | Organization owner |
  | Slack Workspace Admin, Org Admin (Grid) | Administrator |
  | Slack Member | Member |
  | Slack multi-channel or single-channel guest | Guest |
  | Mattermost `system_admin` | Administrator |
  | Mattermost `team_admin` | Moderator |
  | Mattermost `system_user` | Member |
  | Mattermost `system_guest` | Guest |
  | Teams owner | Administrator |
  | Teams member | Member |
  | Teams guest | Guest |

- **FR-031**: An export person with no matching account MUST get a new
  account with the source name, avatar and time zone and no password, to be
  signed into through the organization's existing sign-in methods. No
  invitation or welcome email is sent during the run. Its role is the mapped
  role capped at Member, unless the approving owner selected a higher mapped
  role for that person. (PRD FR-12) **[departs from PRD FR-13]**
- **FR-032**: A new account MUST be created deactivated (present for
  attribution, unable to sign in) when the person is deactivated or deleted
  in the source, has no real email address, has a reserved or system email
  address, or has an email address that the organization's own restrictions
  on who may join (for example allowed email domains) would not accept.
  (PRD §8.2) **[adds to PRD]**
- **FR-033**: An import MUST NOT take the organization over any plan or
  licence limit on active accounts; if it would, it cannot be approved.
  **[adds to PRD]**

**Channels and subscriptions**

- **FR-034**: Every source channel that is not excluded MUST be imported into
  exactly one Zulip channel. (PRD FR-15)
- **FR-035**: A source channel with no active Zulip channel of the same name
  (ignoring case) MUST be created with the source name, description and
  privacy. (PRD FR-16)
- **FR-036**: A source channel whose name matches an existing active channel
  ignoring case is merged into it as follows: **[departs from PRD FR-16]**

  | Source channel | Existing Zulip channel | Outcome |
  |----------------|------------------------|---------|
  | Public | Public (not web-public) | Merged. |
  | Private | Public (not web-public) | Not merged by default; an owner may select the merge after being shown that the history becomes readable by everyone who can read the public channel. |
  | Any | Web-public | Not merged by default; an owner may select the merge after being shown that the history becomes readable by anyone on the internet. |
  | Any | Private | Not merged by default; the merge may be selected only by an approving owner who can already read that channel and is permitted to add subscribers to it, after being shown how many people gain access. |

  A source channel that is not merged is created as a new channel with a
  distinguishable name shown in the preview, and the source's privacy.
- **FR-037**: A merged channel MUST keep all its existing settings (privacy,
  history visibility, permissions, folder, description) and existing
  subscribers. (PRD FR-16)
- **FR-038**: Current members of a source channel whose mapped accounts are
  active MUST be subscribed to the channel it is imported into, except that
  in a merge, a person who could not join the existing channel under its
  current rules (guests; anyone, for a private channel) is subscribed only
  where the owner selected that merge under FR-036. People not subscribed for
  this reason MUST be listed in the completion summary. People who have left
  the source channel are not subscribed. (PRD FR-17) **[departs from PRD
  FR-17]**

**Messages**

- **FR-039**: Threads and reply chains MUST become topics by the existing
  converters' rules; other channel messages go to the topic
  `imported from <source>`. (PRD FR-18)
- **FR-040**: Source direct messages and group direct messages MUST be
  imported into the Zulip direct-message conversation between the mapped
  accounts, joining any existing conversation between them. Their content
  MUST be readable only by those participants. (PRD FR-19)
- **FR-041**: Each imported message MUST be attributed to its author's mapped
  account, keep its original time as its sent time, and be ordered by sent
  time among existing messages. Messages with a sent time in the future MUST
  be rejected. (PRD FR-20)
- **FR-042**: Imported messages MUST NOT send email or push notifications,
  create unread counts, appear in anyone's Mentions, or create edit-history
  entries, and MUST NOT trigger bots, outgoing webhooks or other automations.
  (PRD FR-21)
- **FR-043**: Reactions, custom emoji used in imported messages, and pinned or
  starred state MUST carry over where the existing converters support them.
  Where a custom emoji name already exists in the organization, Zulip's emoji
  is kept. (PRD FR-22, open question 2)
- **FR-044**: Imported messages MUST be displayed like any other message, with
  no label in the message feed. (PRD §5.5 design note)
- **FR-045**: The system MUST keep a durable record of which messages,
  accounts, channels, subscriptions and files each import created, so that
  administrators can establish for any message whether it was imported and by
  which import, and so that a later rollback feature is possible. This record
  is not shown in the message feed. **[departs from PRD §8.1 "no new
  per-message fields"]**

**Files**

- **FR-046**: Files attached to imported messages MUST be downloaded during
  the run, stored as Zulip uploads owned by the message's sender, and linked
  from the imported message; access to each file follows access to its
  message. (PRD FR-23)
- **FR-047**: Files MUST be downloaded from wherever the export references
  them, including hosts other than the source vendor's, within the limits of
  FR-012 to FR-015. (PRD FR-25)
- **FR-048**: A file that cannot be downloaded (unreachable, not allowed,
  failed after retries, too large, or over the organization's storage quota)
  MUST NOT fail the run; its message keeps the original link and the
  completion summary lists it with a coarse reason. (PRD FR-26)

**Run, progress and completion**

- **FR-049**: The run MUST treat the archive as untrusted: it MUST refuse
  entries that would be written outside its working area, MUST bound
  decompressed size, entry counts and metadata sizes, and MUST fail cleanly
  rather than exhaust disk or memory. Archive links are not subject to the
  upload size limit but MUST be subject to an operator-configurable maximum
  and to available working space. (PRD §11) **[adds to PRD]**
- **FR-050**: The organization MUST remain available throughout a run, and
  people already using it MUST see imported channels, people and history
  without manual steps beyond what the product normally requires. (PRD G1)
- **FR-051**: A run that fails MUST leave the organization consistent, report
  what was written, and be retryable without creating duplicates. (PRD §7.2)
- **FR-052**: The system MUST limit concurrent runs per server and MUST run at
  most one import per organization at a time, so one organization cannot
  starve others. (PRD §7.4) **[adds to PRD]**
- **FR-053**: The import's page MUST show progress by phase (downloading
  archive, converting, downloading files, writing) with counts. (PRD FR-27)
- **FR-054**: On completion or failure, the import manager and all owners
  MUST receive a Notification Bot direct message with the summary: channels
  created and merged, accounts created and matched, roles changed, messages
  and files imported, files not downloaded, and people not subscribed under
  FR-038. (PRD FR-28)
- **FR-055**: All text taken from the archive (channel, person, file and
  workspace names) MUST be shown as inert plain text wherever it appears in
  the preview, notifications, summaries and logs. **[adds to PRD]**

**Audit and documentation**

- **FR-056**: The audit log MUST record each import's creation, submission,
  approval or decline (with the approver and the sensitive changes they
  selected), link updates, schedule changes, start, completion, failure and
  cancellation, with the import's identifier and summary counts. Every
  account creation, role change and subscription made by a run MUST be
  attributable to that import and its approver. (PRD §12) **[adds to PRD]**
- **FR-057**: Operators MUST have run logs with phase timings, converter
  warnings and per-file download failures (host and status, without secret
  parts of links), and usage figures: imports started and completed per week,
  run duration, messages imported, failure reasons. (PRD §12)
- **FR-058**: The help center MUST gain an article, "Import history into an
  existing organization", and the existing import articles MUST link to it
  instead of telling people to ask support to delete their organization. The
  article MUST explain the default-off sensitive changes and the outgoing
  request limits. (PRD §11)

### Key Entities *(include if feature involves data)*

- **History import**: one attempt to bring a source workspace into one
  organization. Has a source (Slack, Mattermost, Teams); how the archive is
  provided (upload or link) and where it is; protected source credentials
  (removed when the import ends); excluded source channels; a preview; the
  owner's decisions on sensitive changes; a status (setup, previewing,
  awaiting approval, approved, running, completed, failed, cancelled,
  declined); creator; approver and approval time; scheduled start;
  completion time; progress; and a completion summary.
- **Preview**: what an import will do: channels created and merged, people
  matched and created, the itemised sensitive changes, volume estimates and
  date range, plus the identifying facts about the archive that the run later
  checks against (FR-026).
- **Sensitive-change decision**: an owner's explicit yes for one role
  elevation, one elevated new account, or one overridable channel merge.
- **Import provenance record**: which messages, accounts, channels,
  subscriptions and files an import created.
- **Who can import history**: organization-level group permission.
- **Person mapping**: the link between an export person and a Zulip account
  (matched or new), with source role, mapped role and source status.
- **Channel mapping**: the link between a source channel and the Zulip
  channel it is imported into (created, merged, or created separately
  because a merge was not allowed or not selected).
- Imported messages, direct-message conversations, reactions, uploads,
  accounts, channels and subscriptions are ordinary Zulip objects.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An import manager can go from Start import to a submitted import
  in under 15 minutes for an archive of any supported size provided by link,
  with the preview ready in under 2 minutes in typical cases.
- **SC-002**: Median time from start of run to completion is under 4 hours
  for a workspace of 1 million messages; a 3 million message, 400,000 file
  workspace completes within one weekend.
- **SC-003**: Fewer than 5% of runs fail after approval.
- **SC-004**: 70% of support requests to import into an existing organization
  are deflected within 60 days of launch.
- **SC-005**: At least 20 Zulip Cloud organizations complete a History Import
  in the first 30 days after general availability.
- **SC-006**: In verification against known exports, 100% of imported messages
  are in the expected channel or conversation, from the expected account, at
  the original time, and no member receives a notification, unread or mention
  from an import.
- **SC-007**: In verification, no account's activation status changes, and no
  account's role and no existing channel's readership changes, other than
  through changes an owner individually selected; every such change appears
  in the audit log with the import and approver.
- **SC-008**: In verification, zero requests from an import reach a
  destination the server's operators have not allowed, and zero requests to a
  host outside the source vendor's carry source credentials.
- **SC-009**: In verification, an archive whose effects differ from the
  approved preview is refused before any change in 100% of attempts.
- **SC-010**: Organization members can keep using Zulip normally during a
  run, with no scheduled downtime.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to answer questions, so these were decided here. Each
should be confirmed by the PM and engineering lead before planning is treated
as final; each is written so that it can be revisited on its own.

1. **Outgoing requests keep the server's existing protections (PRD §7.3,
   FR-25).** The PRD has the import connect to archive links and file hosts
   directly, bypassing the outgoing proxy that blocks non-public addresses.
   Both the archive link and every file link inside the archive are chosen by
   whoever prepares the import, so that design would let an import manager
   make the server fetch from its own internal network (including cloud
   metadata endpoints) and read the results back as "imported files". The
   existing importer's file downloads already go through that proxy. Decision:
   imports use the same protections (FR-012); operators of self-hosted servers
   allow their internal file stores with the existing server-level mechanism
   (FR-013). This still serves Northwind and Kestrel, both self-hosted, at the
   cost of a one-time operator step; the help article must document it. On
   Zulip Cloud, private customer networks are not reachable in any case.
2. **Source credentials go only to the source vendor (PRD FR-24 with
   FR-25).** Sending the Slack token or Graph credentials with requests to
   "wherever the export references" would hand them to any host named in the
   archive. Decision: FR-014. Files on other hosts are fetched without
   credentials; operators may list extra hosts that need them.
3. **An import never changes activation status of existing accounts (PRD
   §8.2 "Account status" with FR-11 vs G4).** The PRD applies "active in the
   source → active account" to matched accounts, which would reactivate
   people offboarded from Zulip, and the reverse mapping would let an archive
   deactivate active accounts, owners included. Decision: G4 wins; FR-029.
4. **Role elevations are opt-in per person by the approving owner (PRD
   FR-13).** The PRD raises a matched account to the higher of its Zulip role
   and the source role automatically. Roles in the archive are unverified, the
   source workspace may be a small one (a course or department workspace whose
   owner would become owner of the whole organization), and a guest in Zulip
   may deliberately be a guest. Decision: nobody is lowered; elevations and
   above-Member new accounts are itemised and off by default (FR-018, FR-023,
   FR-030, FR-031). An owner can still carry every role over by selecting
   all.
5. **Merging by name does not widen access by default (PRD FR-16, FR-17).**
   Name-only merging with automatic subscription would subscribe source
   members to an existing private channel of the same name, and could publish
   private source history into a public or web-public channel. Decision:
   FR-036 and FR-038. Public-into-public merges, the common partner case, are
   unchanged. Owners cannot ordinarily read private channels they are not in,
   so an owner may approve a merge into a private channel only if they already
   have that access.
6. **Approval is bound to the archive's effects (PRD FR-4, FR-10).** "Update
   link keeps the approval" and re-reading the archive at run time would let
   the approved archive be replaced. Decision: FR-026 and FR-027.
7. **Imports are traceable without a visible label (PRD §5.5 design note,
   §8.1).** The feature lets an archive place messages under existing
   people's names at past times in live conversations. The PRD's choice of no
   label in the feed is kept (FR-044), but "no new per-message information"
   is not: FR-045 requires provenance that administrators can consult. Whether
   ordinary members should also be able to see provenance on request (for
   example in a message's details) is left for product review; it is not
   included.
8. **New accounts respect the organization's joining restrictions and limits
   (PRD FR-12).** Decision: FR-032, FR-033.

### Other assumptions

- The existing converters for Slack, Mattermost and Microsoft Teams are
  reused, and define what content is supported (threads to topics, reactions,
  emoji, pinned/starred state). Slack apps, workflows, Huddles recordings and
  Mattermost plugin data are out of scope.
- Out of scope: ongoing sync; Rocket.Chat; rolling back a completed import
  (moderators use existing deletion tools; FR-045 keeps rollback possible);
  a dry run; any change to the existing new-organization import flow;
  automatically announcing completion to the whole organization (the import
  manager may post an announcement themselves).
- "Real email address" means the address the account actually receives mail
  at, regardless of the organization's email visibility setting.
- Role order for "higher" is Owner, Administrator, Moderator, Member, Guest.
- Notifications to the import manager about preview readiness use a
  Notification Bot direct message, as for owners.
- The Import history page follows the existing Export organization page's
  layout and uses existing banner components; owners on mobile approve
  through the browser.
- Estimated message counts come from the sizes of the archive's message
  files, so they are approximate; FR-026's tolerance for volume is a
  planning detail, while people, roles, channels, memberships and
  conversations must match exactly.
- Imported files count toward the organization's storage quota and are
  subject to the server's per-file size limit.
- The 30-day limit in FR-011 for imports that make no progress, the
  per-server concurrency (2 runs, 8 parallel file downloads per run in the
  PRD) and the maximum linked-archive size are operator-tunable defaults.
- Scale targets come from the design partners: up to about 120 GB archives,
  2,300 people, 3.1 million messages and 410,000 files in one import.
- Database changes, the new organization setting, and API additions will go
  through the project's usual review for migrations, security-sensitive code
  and API design during planning.
