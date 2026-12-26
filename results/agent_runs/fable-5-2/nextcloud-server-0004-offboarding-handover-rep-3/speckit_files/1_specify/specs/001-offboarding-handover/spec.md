# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Offboarding and Handover (Draft v0.7, 3 December 2026) — a planned, visible workflow for people leaving an organisation: an offboarding plan with a successor and a last working day, a handover preview for the successor, personal folders for the leaver, an automated cutoff (disable account, transfer files and shares, hand over team roles, out-of-office reply, handover report) and an HR connector that lets an HR system create, move and cancel plans."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A manager plans an offboarding (Priority: P1)

A team lead, an offboarding admin or an instance admin opens the account list, selects a person who is leaving and starts an offboarding plan: they pick the last working day and a successor and may add a short message for the leaver. The leaver and the successor are told immediately. Until the cutoff starts the plan can be changed or cancelled.

**Why this priority**: The plan is the object everything else hangs off. Without it there is no date, no successor and nothing to execute. It also delivers value on its own: the departure is visible, dated and owned (goal G1).

**Independent Test**: As a team lead, start a plan for a member of a group you administer, change the date, change the successor, then cancel it. Verify the status, notifications and audit entries at each step, and that a team lead cannot do any of this for someone outside their groups.

**Acceptance Scenarios**:

1. **Given** Ana is group admin of *Sales-North* and Ben is a member, **When** Ana starts offboarding for Ben with last working day 15 February and herself as successor, **Then** a plan exists with cutoff at 18:00 instance time on 15 February, Ben receives a notification and an email, the plan appears under *My offboarding* in Ben's personal settings, and Ana is notified as successor.
2. **Given** Ana does not administer any group Ben belongs to, **When** she tries to start, view, edit or cancel a plan for Ben, **Then** the action is refused and nothing about an existing plan is disclosed.
3. **Given** an open plan for Ben, **When** someone who may manage Ben's account starts another plan for Ben, **Then** the open plan is updated instead of a second one being created, and the change is recorded and notified like any other edit.
4. **Given** an open plan, **When** the successor is changed from Ana to Chris, **Then** Ana immediately loses the handover preview and any shares she made from it, and Ana, Chris and Ben are notified.
5. **Given** a plan whose cutoff has started, **When** anyone tries to edit or cancel it, **Then** the action is refused.
6. **Given** a manager enters a last working day that is today or in the past, **When** they save, **Then** they are shown that the cutoff will run immediately and cannot be undone, and the plan goes to cutoff only after they confirm.
7. **Given** the setting *Team leads can start offboarding* is off, **When** a team lead opens the account list, **Then** they cannot start, edit or cancel plans.

---

### User Story 2 - Cutoff hands the account over (Priority: P1)

At the cutoff time the system disables the leaver's account, signs out their devices, moves their files and the shares they made to the successor, sets an out-of-office reply and sends a handover report. If a step fails, the run stops, the plan shows which step failed, and an admin can retry from that step.

**Why this priority**: This is the outcome the feature exists for: nothing is lost (G2) and work continues the next morning (G3). A plan without a cutoff is only a reminder.

**Independent Test**: Create a plan with a cutoff a few minutes away for a leaver who owns files, a public link, a group share and a share to a colleague. After cutoff verify the leaver cannot sign in on any device, the files are in the successor's Files under the dated handover folder, every share still works for its recipients with unchanged protection, and the report has arrived.

**Acceptance Scenarios**:

1. **Given** a plan whose cutoff time has passed, **When** the cutoff runs, **Then** the leaver can no longer sign in, all their sessions, app passwords and remembered logins stop working, and devices that registered for remote wipe are told to wipe.
2. **Given** the cutoff has completed, **When** the successor opens Files, **Then** everything the leaver owned (except personal folders) is under *Handover from <leaver> (<date>)* and the preview folder is gone.
3. **Given** the leaver had a password-protected public link with an expiry date, **When** the cutoff has completed, **Then** the same link address still works with the same password, expiry and permissions, now owned by the successor.
4. **Given** the file transfer step fails, **When** the run stops, **Then** the plan is `failed` at that step, the completed steps are not repeated on retry, the plan's managers and the offboarding admins are notified, and only an instance admin or offboarding admin can retry.
5. **Given** the successor's account has been disabled or deleted before cutoff, **When** the cutoff starts, **Then** the leaver's account is still disabled on time, no files, shares or roles are moved, the plan is `failed` with the reason "successor not available", and the run continues once an authorised person names a valid successor and retries.
6. **Given** the cutoff has completed, **When** someone emails the leaver, **Then** they receive the out-of-office reply naming the successor.

---

### User Story 3 - The successor previews what is coming (Priority: P2)

From the moment the plan is saved, the successor sees a read-only folder *Handover from <leaver name>* in their Files on every client. It shows the leaver's files as they are right now, including deleted files and older versions, and the leaver's notes. The successor can share items from it, read-only, with colleagues who help with the handover.

**Why this priority**: Design partners want the successor to ask questions while the leaver is still there. It builds on a plan (Story 1) and makes the cutoff (Story 2) less of a surprise, but the handover works without it.

**Independent Test**: Create a plan, sign in as the successor and verify the preview folder exists, reflects a change the leaver makes a moment earlier, rejects every write, and disappears when the plan is cancelled or the successor is changed.

**Acceptance Scenarios**:

1. **Given** an open plan naming Ana as successor, **When** Ana opens Files on web, desktop, mobile or WebDAV, **Then** she sees *Handover from Ben* containing Ben's current files, his deleted files and older versions.
2. **Given** the preview, **When** Ana tries to upload, edit, rename, move, delete, restore a deleted file or restore a version, **Then** the action is refused and Ben's data is unchanged.
3. **Given** Ben has marked a folder as Personal, **When** Ana browses or searches the preview, **Then** that folder, its contents, its deleted items, its versions and its notes are not visible or reachable in any way.
4. **Given** Ana shared a preview folder with Dana, **When** the plan is cancelled, the successor is changed, or Ben marks that folder Personal, **Then** Dana loses access at once.
5. **Given** Ana shared a preview folder with Dana, **When** the cutoff completes, **Then** Dana has the same access to the transferred folder.
6. **Given** a user who is not the successor of the plan, **When** they try to reach the preview by any route, **Then** they get nothing.

---

### User Story 4 - The leaver keeps personal things personal (Priority: P2)

The leaver opens *My offboarding*, sees the date, the successor and a summary of what will be handed over, marks folders as Personal, downloads them as one ZIP, and writes notes for the successor on folders that are handed over. Personal folders are never shown to anyone else and are permanently deleted at cutoff.

**Why this priority**: Required by data-protection officers (G4) and a precondition for some partners to enable the preview, but it depends on Stories 1–3.

**Independent Test**: As the leaver, mark a top-level and a nested folder as Personal, download the ZIP, and verify that managers and the successor see only a count and a total size, that the preview hides the folders, and that after cutoff the folders exist nowhere (not in the successor's files, not in any trash bin, not as versions).

**Acceptance Scenarios**:

1. **Given** an open plan, **When** Ben marks *Private* and *Projects/2019 personal review* as Personal, **Then** both are flagged in his Files, and Ana, team leads and offboarding admins see "2 personal folders, <total size>" on the plan and nothing else about them.
2. **Given** personal folders exist, **When** Ben chooses *Download personal folders*, **Then** he receives one ZIP with their full contents; nobody else can trigger or obtain this download.
3. **Given** a folder Ben has shared with others or that is covered by a public link, **When** he tries to mark it Personal, **Then** he is told to end those shares first and the folder is not marked.
4. **Given** a folder Ben received as a share, a team/group folder or an external storage, **When** he tries to mark it Personal, **Then** it is refused.
5. **Given** the cutoff is 3 days away, **When** the reminder time is reached, **Then** Ben is reminded to download his personal folders; if a plan is created or moved so that less than 3 days remain, the reminder is sent at once.
6. **Given** the cutoff has started, **When** Ben (or anyone) tries to mark or unmark folders, **Then** it is refused.
7. **Given** Ben wrote a note on a handed-over folder, **When** Ana opens that folder in the preview, **Then** the note is shown in the sidebar as plain text.

---

### User Story 5 - Team roles and incoming shares follow the work (Priority: P2)

At cutoff the successor takes over the leaver's group memberships and group-admin assignments, within the limits of what the person who named the successor could have granted themselves. Shares the leaver received from group colleagues move to the successor; all other sharers are asked whether they want to re-share.

**Why this priority**: This is what keeps student groups, group folders and shared calendars working on day one (G3, G5). It is separable from the file transfer and carries the most access-control risk, so it is specified and tested on its own.

**Independent Test**: Offboard a leaver who is in three groups (one administered by the plan's team lead, one not, and `admin`) and who holds one group-admin assignment, once with a team lead as plan author and once with an instance admin. Compare what the successor gained and what the report lists as "left for an admin".

**Acceptance Scenarios**:

1. **Given** a plan whose successor was set by an instance admin, **When** the cutoff runs, **Then** the successor is a member of every group the leaver was in and holds every group-admin assignment the leaver held, except the `admin` group, which the report lists as not handed over.
2. **Given** a plan whose successor was set by a team lead, **When** the cutoff runs, **Then** the successor is added only to groups that team lead administers; every other group and every group-admin assignment is listed in the report as "needs an admin" and offboarding admins and instance admins are notified.
3. **Given** the cutoff has completed, **When** an admin looks at the leaver's account, **Then** the leaver still has all memberships and assignments they had before.
4. **Given** Dana (same group as Ben) and Eli (no common group) each shared a file with Ben personally, **When** the cutoff runs, **Then** Dana's share now goes to the successor and Dana is told, while Eli's share is not moved and Eli receives a *Re-share with successor* notification with a one-click action.
5. **Given** Eli ignores or dismisses the notification, **Then** the successor never gains access to Eli's file.

---

### User Story 6 - The HR system drives the plan (Priority: P3)

An offboarding admin sets up an HR connector. The HR system sends signed events that create, move and cancel plans, and is told about every status change by callback or by polling.

**Why this priority**: The strongest ask of the largest design partner (G6), but it is an additional way of doing what Stories 1–5 already deliver, and it exposes the feature to callers without an account, so it comes after the core is proven.

**Independent Test**: Create a connector, send unsigned sample events and verify they are only recorded; send a signed `leaver.created`, `leaver.updated` and `leaver.cancelled` and verify the plan follows; verify callbacks and polling; verify that tampered, replayed, stale and unsigned requests change nothing.

**Acceptance Scenarios**:

1. **Given** a new connector in Setup, **When** the HR system sends a sample event without a signature, **Then** it is recorded in the delivery log with the result of field mapping and account matching, and no plan is created, changed or cancelled, no account is touched, no notification is sent and no callback is made.
2. **Given** a recorded sample event in Setup, **When** an offboarding admin chooses *Apply* on it in the delivery log, **Then** the plan is created as if they had started it, so a pilot leaver can go through end to end.
3. **Given** a connector in Setup, **When** the first correctly signed event arrives, **Then** it is processed and the connector becomes Live; from then on every unsigned or wrongly signed request is rejected as unauthorised and changes nothing.
4. **Given** a Live connector, **When** a signed `leaver.created` arrives with the leaver's and successor's email, **Then** a plan exists that behaves exactly like a manual one and is labelled *From HR (<product>)*.
5. **Given** an event whose leaver or successor email matches no account or more than one, **Then** the event is stored as `unmatched`, appears in the delivery log, and no plan changes.
6. **Given** an event ID that was already processed, **When** it is delivered again, **Then** it is acknowledged as a duplicate and ignored.
7. **Given** a captured valid request, **When** it is replayed with a new timestamp, a changed body or more than 5 minutes later, **Then** it is rejected.
8. **Given** a plan started manually or by another connector, **When** a connector sends `leaver.created`, `leaver.updated` or `leaver.cancelled` for the same leaver, **Then** the plan is not changed, the event is recorded as a conflict and the offboarding admins are notified.
9. **Given** an event carries a callback address outside the destinations an admin approved for the connector, **Then** nothing is sent to that address; status changes go to the connector's default callback address and the delivery log records the substitution.
10. **Given** a callback fails, **Then** it is retried after 1, 5, 15 and 60 minutes and then hourly until 24 hours have passed, and the HR system can read the status and the last callback attempt by polling with a signed request.

---

### User Story 7 - Admins configure, monitor and repair (Priority: P3)

Instance admins can delegate the *Offboarding* admin section to a group. In it, admins set the feature's defaults, manage HR connectors, read the delivery log and retry failed cutoffs. Every plan, change and cutoff step appears in the admin audit log.

**Why this priority**: Needed for rollout and support, but small once the rest exists.

**Independent Test**: Delegate the section to a group, sign in as a member, change the default cutoff time, create, pause and delete a connector, rotate its secret, retry a failed plan, then check that each action is in the audit log and that a user without the delegation can do none of it.

**Acceptance Scenarios**:

1. **Given** a group has been given the *Offboarding* section, **When** a member opens Administration settings, **Then** they see Offboarding and can manage all plans (except those for instance-admin leavers), connectors and the delivery log.
2. **Given** a connector is created, **Then** its secret is shown exactly once and can never be displayed again; rotating it issues a new one, invalidates the old one at once and keeps the connector Live.
3. **Given** a paused connector, **When** an event arrives, **Then** it is rejected and no plan changes; plans the connector already created continue to their cutoff.
4. **Given** a failed plan, **When** an offboarding admin retries from the web or the command line, **Then** the run resumes at the failed step.
5. **Given** any of the actions above, **Then** the admin audit log shows who (or which connector) did what to which plan or connector and when.

---

### Edge Cases

- **Leaver is an instance admin**: only an instance admin can plan the offboarding; HR events for such a leaver are recorded and brought to the instance admins' attention instead of creating a plan. The last enabled instance admin can never be offboarded.
- **Self-offboarding**: nobody can start or manage a plan in which they are the leaver.
- **Leaver already disabled** when the plan is created (the common "already gone" case): allowed; the disable step is a no-op and the rest runs.
- **Leaver deleted or re-enabled by an admin** before or after cutoff: a deleted leaver's open plan is cancelled automatically; re-enabling after cutoff does not undo anything (rehiring is out of scope).
- **Successor becomes a leaver**: an account with its own open plan cannot be named as successor if its cutoff is not later than the plan's; if a successor later gets an earlier cutoff, the managers of the affected plans are warned.
- **Immediate termination**: no handover period, so the leaver has no chance to mark personal folders; everything is handed over. The confirmation shown to the manager says so.
- **Date moved closer** while personal folders exist: the leaver is told at once; marks are kept.
- **Leaver marks almost everything Personal**: managers see the count and total size on the plan and in the report, so an implausible total is visible before cutoff; names and contents stay hidden. Folders that are shared cannot be marked.
- **Content owned by others inside a personal folder** (a received share moved into it): only the leaver's access is removed at cutoff; the owner's data is never deleted.
- **Items deleted from a personal folder before cutoff**: they are hidden from the preview and permanently removed at cutoff together with the folder.
- **Name collisions**: if the successor already has a folder with the preview's or the transfer folder's name, or two leavers share a display name, the name is made unique; unusual characters in the leaver's display name cannot produce an invalid or misleading path.
- **Preview synced to a device**: files the successor (or someone they shared with) downloaded during the handover period cannot be recalled if the plan is later cancelled; the plan creation dialog states that the successor gets read access immediately.
- **Encrypted content**: where the instance's encryption setup does not let files be read or transferred on behalf of another account (per-user keys, end-to-end encrypted folders), the affected content is not shown in the preview, the transfer step fails or skips with a clear reason, and the report lists what was not handed over.
- **Successor's storage quota** is smaller than the handover: the transfer is not blocked; the report states the successor is over quota.
- **Shares that cannot be continued** (for example a recipient that no longer exists, or a share type disabled on the instance): they are listed in the report, never silently dropped.
- **Shares the leaver received from another server**: not moved; listed in the report, because the remote sharer cannot be asked.
- **Sharer of an incoming share is the successor**, or the successor already has access: nothing is created.
- **Two cutoff runs for the same plan** (overlapping schedule, retry during a run): only one runs; no step is applied twice.
- **Connector deleted** while it has open plans: the plans stay and are managed manually; callbacks stop.
- **Malformed, oversized or unknown-type events**: rejected with a clear error, recorded, no plan change.
- **Many invalid requests to a connector address**: throttled; responses do not reveal whether a connector exists, is paused, or whether an email belongs to an account.

## Requirements *(mandatory)*

### Functional Requirements

#### Plans

- **FR-001**: A plan MUST record the leaver, the successor, the last working day, the cutoff time (default: the configured default cutoff time, initially 18:00 instance time, on the last working day), a status (`scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed`), its source (manual or a named HR connector), who created it, who last set the successor, and the progress through the cutoff steps.
- **FR-002**: Starting, editing and cancelling a plan MUST be allowed only to: instance admins; offboarding admins; delegated account administrators, for leavers who are not instance admins; and team leads, for exactly the accounts they are allowed to disable today and only while *Team leads can start offboarding* is on.
- **FR-003**: Every plan action and every view of a plan MUST be authorised on the server at the time of the action, against the actor's current rights. Rights held when the plan was created do not carry over.
- **FR-004**: Plans for a leaver who is an instance admin MUST be manageable only by instance admins. Nobody may manage a plan in which they are the leaver. The last enabled instance admin MUST NOT be offboarded.
- **FR-005**: There MUST be at most one open plan per leaver. Starting a plan for a leaver who has an open plan MUST update that plan, under the same authorisation and with the same notifications and audit entries as an edit.
- **FR-006**: The successor MUST be an existing, enabled account other than the leaver, and MUST NOT have an open plan of their own with a cutoff at or before this plan's cutoff. The successor does not need to accept and MUST be notified when named and when replaced.
- **FR-007**: The successor picker MUST offer the manager themself first as *Me*. Instance admins and offboarding admins can pick any enabled account. Team leads can pick any enabled account they are able to find under the instance's existing account-search and privacy restrictions.
- **FR-008**: The handover period MUST start when the plan is saved and end at cutoff. A plan whose last working day is today or in the past MUST go to cutoff immediately; when created manually, this MUST require an explicit confirmation that states the cutoff is immediate, cannot be undone and leaves the leaver no time to set personal folders aside.
- **FR-009**: Successor, last working day and cutoff time MUST be changeable, and the plan cancellable, until cutoff starts and not afterwards. The one exception: on a `failed` plan whose files have not yet been transferred, an instance admin or offboarding admin can replace the successor.
- **FR-010**: Cancelling a plan or replacing the successor MUST immediately end the former successor's preview and every share made from it. Cancelling MUST NOT change or delete any of the leaver's files.
- **FR-011**: When a plan is created the leaver MUST receive an in-app notification and an email, including the optional plain-text message from the manager, and MUST see the plan under *My offboarding*. Leaver and successor MUST be notified of every later change that affects them.
- **FR-012**: A plan MUST be visible only to the leaver, the successor, its creator (while they still have the right to manage the leaver), team leads of the leaver, offboarding admins and instance admins.
- **FR-013**: If the leaver's account is deleted, the open plan MUST be cancelled automatically. If the successor becomes disabled, deleted or gets an earlier cutoff of their own, the people who can manage the plan MUST be warned.

#### Handover preview

- **FR-014**: From the moment a plan is saved until cutoff starts, the successor — and nobody else — MUST see a folder *Handover from <leaver name>* in the root of their Files on web, desktop and mobile clients and WebDAV.
- **FR-015**: The preview MUST show the current state of the files the leaver owns, their deleted files and older versions. It MUST NOT expose anything else belonging to the leaver's account, and MUST NOT include items others shared with the leaver, team/group folders or external storages.
- **FR-016**: The preview MUST be strictly read-only: no creating, changing, renaming, moving, deleting, restoring deleted files or restoring versions, through any client or interface.
- **FR-017**: Personal folders, everything in them, items deleted from them, their versions and their notes MUST be absent from the preview and unreachable through it by any route (browsing, search, direct address, recent files, previews/thumbnails, shares).
- **FR-018**: The successor MUST be able to share items from the preview, read-only, with other accounts on the instance. Such shares MUST NOT be public links, email shares or shares to other servers, and MUST NOT be re-shareable by the recipient.
- **FR-019**: Shares made from the preview MUST end when the plan is cancelled, the successor is replaced, or the shared item becomes (part of) a personal folder; at cutoff they MUST carry over to the corresponding transferred items.
- **FR-020**: The leaver's notes MUST appear in the Files sidebar of the matching folder in the preview and remain readable by the successor on the transferred folder after cutoff. Notes are plain text of limited length (1,000 characters) and MUST always be displayed as plain text.
- **FR-021**: The preview MUST NOT count against the successor's storage quota and MUST disappear when cutoff starts.
- **FR-022**: The preview's folder name MUST be unique within the successor's Files and safe regardless of the leaver's display name.

#### Personal folders

- **FR-023**: Only the leaver MUST be able to mark and unmark folders as Personal, add notes, and download personal folders, and only until cutoff starts.
- **FR-024**: Only folders the leaver owns in their own Files can be marked Personal: not the root of their Files, not folders received as shares, not team/group folders, not external storages.
- **FR-025**: A folder that is shared with anyone, is covered by a public link, or contains such items MUST NOT be markable as Personal until the leaver ends those shares; items inside a personal folder cannot be shared while it is marked.
- **FR-026**: Personal folders MUST NOT be handed over. At cutoff they, the items previously deleted from them and their versions MUST be deleted permanently, without passing through *Deleted files*. Content inside them that belongs to someone else MUST NOT be deleted; only the leaver's access to it ends.
- **FR-027**: Everyone other than the leaver who can see the plan MUST see only the number and total size of personal folders. Their names, locations and contents MUST NOT appear in the plan, the report, notifications, the audit log, the delivery log, callbacks or telemetry.
- **FR-028**: The leaver MUST be able to download all personal folders as one ZIP from *My offboarding* at any time before cutoff starts.
- **FR-029**: The leaver MUST be reminded 3 days before cutoff to download personal folders, or immediately if a plan is created or moved with less than 3 days left (immediate terminations excepted, since no handover period exists).

#### Cutoff

- **FR-030**: Within 10 minutes of a plan's cutoff time passing, the system MUST run these steps in this order, without needing anyone to be signed in: (1) disable account and revoke access, (2) delete personal folders, (3) transfer files, (4) transfer shares, (5) handle incoming shares, (6) hand over roles, (7) set out-of-office, (8) send the report.
- **FR-031**: Each step's outcome MUST be recorded on the plan. A failed step MUST stop the run, set the plan to `failed` and notify the people who manage the plan and the offboarding admins. A retry MUST resume at the failed step and MUST NOT repeat completed steps or duplicate their effects.
- **FR-032**: Only instance admins and offboarding admins can retry a failed cutoff. At most one run per plan may be active at any time.
- **FR-033**: Step 1 MUST disable the leaver's account, end all sessions, revoke all app passwords and remembered logins, and trigger a remote wipe for devices that registered for it. It MUST run even when later steps cannot (for example, no valid successor).
- **FR-034**: Before any file, share or role is moved, the system MUST verify that the successor still exists, is enabled and is not the leaver. If not, the run stops as `failed` after step 1 with that reason.
- **FR-035**: Step 3 MUST move everything the leaver owns in Files, except personal folders, into the successor's Files under *Handover from <leaver> (<last working day>)*, with a unique, safe folder name, and MUST NOT fail because of the successor's quota.
- **FR-036**: Step 4 MUST continue every share the leaver made (to accounts, groups, email addresses, other servers, and public links) under the successor, so that recipients and link addresses keep working. Permissions, passwords, expiry dates and other restrictions MUST be preserved exactly and never widened. Shares that cannot be continued MUST be listed in the report.
- **FR-037**: Step 5 MUST move to the successor those shares the leaver received individually from an account that shares at least one group with the leaver (the `admin` group does not count), with unchanged permissions, and tell each such sharer what moved and how to withdraw it. For every other incoming share from an account on the instance, the share MUST NOT be moved and the sharer MUST receive a *Re-share with successor* notification with a one-click action; without that action the successor gets no access.
- **FR-038**: Step 7 MUST set an out-of-office period on the leaver's account starting at cutoff with no end date, naming the successor as replacement and using the configured message template with the leaver's name, the organisation's name and the successor's name inserted as plain text.
- **FR-039**: Cutoff actions MUST be limited to the steps listed, and MUST be attributed in the audit log to the plan and to the person or connector that created it.
- **FR-040**: The system MUST announce to other apps when a plan is created, updated or cancelled and when a cutoff starts and completes, identifying the plan, the leaver and the successor, so apps can add their own handover behaviour later.

#### Role handover

- **FR-041**: At cutoff the successor MUST be added to the groups the leaver is a member of and MUST take over the leaver's group-admin assignments, limited to what the person who last set the successor is entitled to grant at the time of cutoff:
  - instance admin: all groups and all group-admin assignments;
  - offboarding admin, delegated account administrator or HR connector: all groups and group-admin assignments except groups that carry delegated administration rights;
  - team lead: membership of groups that team lead administers only; no group-admin assignments.
- **FR-042**: The `admin` group MUST never be handed over.
- **FR-043**: Every membership and assignment that was not handed over because of FR-041 or FR-042 MUST be listed in the report as needing an admin, and instance admins and offboarding admins MUST be notified so they can complete it deliberately.
- **FR-044**: The leaver MUST keep all memberships and assignments while disabled.

#### Handover report

- **FR-045**: When the cutoff completes, the plan's creator (if a person who can still see the plan) and the successor MUST receive a report in-app and by email, also downloadable as PDF by anyone who can see the plan. For plans created by a connector, the offboarding admins receive it in place of the creator.
- **FR-046**: The report MUST contain: files moved (count and size); shares continued and shares that could not be; incoming shares moved and re-share requests sent; groups and group-admin assignments handed over and those left for an admin (including `admin`); personal folders deleted (count and size only); anything not handed over and why; and every step that needed a retry.

#### HR connector

- **FR-047**: Instance admins and offboarding admins MUST be able to create connectors with a name, HR product (for field-mapping presets), field mapping, default callback address and a list of approved callback destinations; and to pause, resume and delete them and rotate their secret. Nobody else can see or manage connectors or the delivery log.
- **FR-048**: The secret MUST be generated by the system at creation or rotation, shown exactly once, stored protected, and never appear in any log, list, export or response. Rotation invalidates the previous secret immediately and keeps the connector Live.
- **FR-049**: Each connector MUST receive events at its own address containing an identifier that cannot be guessed or enumerated. Requests to unknown and deleted connectors MUST be indistinguishable from each other.
- **FR-050**: An event MUST carry an event ID, a type (`leaver.created`, `leaver.updated`, `leaver.cancelled`), the leaver's email, and for created/updated events the last working day and the successor's email; it MAY carry a callback address. Field names are adapted per connector by the field mapping.
- **FR-051**: Every request to a connector (events and polling) MUST be authenticated by a signature made with the connector's secret that covers the timestamp, the request target and the complete request body. Requests whose signature is missing or wrong, or whose timestamp is more than 5 minutes old or in the future, MUST be rejected as unauthorised, except as FR-052 allows.
- **FR-052**: A new connector MUST start in Setup. In Setup, events without a valid signature MUST be accepted for mapping purposes only: they are recorded in the delivery log with the mapping and matching result, and MUST NOT create, change or cancel a plan, touch any account, send any notification or trigger any callback. The response to such a request MUST NOT reveal whether the emails matched accounts. Setup MUST accept unsigned samples for at most 7 days after creation or the last admin action on the connector, and keep at most the delivery-log limit of them.
- **FR-053**: An instance admin or offboarding admin MUST be able to apply a recorded Setup sample from the delivery log; the resulting plan is then created under that admin's identity and rights, labelled as coming from the connector.
- **FR-054**: The first event with a valid signature MUST move the connector to Live. A Live connector MUST never accept unsigned requests again. A paused connector MUST reject all events without changing any plan.
- **FR-055**: Event IDs MUST make delivery idempotent per connector: an event ID already received is acknowledged as a duplicate and ignored, whatever its content.
- **FR-056**: Leaver and successor MUST be matched by primary email address among all accounts (the successor among enabled accounts). If either address matches no account or more than one, the event MUST be stored as `unmatched`, shown in the delivery log, and change nothing. A connector MAY instead be configured to match by a stable account identifier, and the connector settings MUST warn when users of the instance can change their own email address.
- **FR-057**: Plans created by authenticated events MUST behave exactly like manual plans, including immediate cutoff for a last working day of today or earlier, the successor rules of FR-006 and the role limits of FR-041.
- **FR-058**: A connector MUST only be able to update or cancel plans it created. An event for a leaver whose open plan has another source MUST be recorded as a conflict, change nothing, and be notified to offboarding admins. An event for a leaver who is an instance admin MUST NOT create a plan; it is recorded and the instance admins are notified.
- **FR-059**: An accepted event MUST be acknowledged as accepted with a reference the HR system can use for polling and the plan identifier once known; a duplicate MUST be acknowledged as such. Acknowledgement happens before matching, and processing follows within 5 minutes.
- **FR-060**: On every status change of a plan created by a connector, the system MUST send the event ID, plan identifier, status, current step and a short message to the event's callback address if it has one and it is within the connector's approved destinations, otherwise to the connector's default callback address. Callbacks MUST be signed with the connector's secret so the HR system can verify them, and MUST NOT contain file names, folder names or personal-folder details.
- **FR-061**: Callbacks MUST only ever be sent to destinations an admin approved for the connector. Destinations on the organisation's internal network are permitted only when an admin entered them explicitly; an address supplied by an event can never widen the approved set. Redirects MUST NOT be followed to a destination outside the approved set.
- **FR-062**: Failed callbacks MUST be retried after 1, 5, 15 and 60 minutes and then hourly, for 24 hours in total.
- **FR-063**: An HR system MUST be able to poll the status of an event it sent. Polling MUST always require a valid signature, also while the connector is in Setup, and returns the callback content plus the last callback attempt (time, response status, and at most the first 2 KB of the response).
- **FR-064**: Connector addresses MUST be protected against abuse: request size is limited, repeated invalid requests are throttled, and every rejected request is counted in the delivery log without storing unauthenticated content beyond the Setup allowance.
- **FR-065**: *Send test event* MUST exercise mapping, matching and the callback path without creating or changing any plan.

#### Administration, audit and metrics

- **FR-066**: The feature MUST be enabled by default and provide an *Offboarding* administration section that instance admins can delegate to groups. Members of such a group are offboarding admins.
- **FR-067**: The section MUST offer: *Team leads can start offboarding* (default on); *Default cutoff time* (default 18:00); *Out-of-office message template* (default "<name> has left <organisation>. Please contact <successor>."); and the HR connector list with state (Setup / Live / Paused), each connector's event address, *Send test event* and the delivery log (last 500 events per connector with content, status and last callback result).
- **FR-068**: Server administrators MUST be able to list plans, retry a failed plan and list connectors from the command line.
- **FR-069**: The admin audit log MUST record: plan created, updated, cancelled (with actor or connector, and old and new successor and date); cutoff started and each step completed or failed; role handover items granted and withheld; connector created, paused, resumed, deleted, secret rotated, state changed; Setup sample applied; and rejected connector requests in aggregate.
- **FR-070**: The leaver's activity stream MUST show plan created and changed; the successor's MUST show being named and cutoff completed.
- **FR-071**: On instances that opted in to telemetry, the system MUST report only aggregate figures without identities: plans per month, share of plans from HR, median days between plan creation and cutoff, cutoff failure rate per step, and share of successors who opened the preview.

### Key Entities

- **Offboarding plan**: One departure. Leaver, successor, last working day, cutoff time, status, source, creator, who last set the successor, progress through the cutoff steps, timestamps. At most one open plan per leaver.
- **Personal folder mark**: A folder of the leaver's that the leaver set aside under a plan; follows the folder if it is renamed or moved.
- **Handover note**: Plain text the leaver attached to a folder for the successor under a plan.
- **Cutoff step record**: Outcome, time, retry count and summary figures of one cutoff step of a plan; the basis for retry and for the report.
- **Handover report**: The summary produced when a cutoff completes; belongs to a plan.
- **HR connector**: One integration with an HR system. Name, product, field mapping, protected secret, state (Setup, Live, Paused), default callback address, approved callback destinations, creator.
- **HR event**: One delivery from an HR system to a connector. Event ID, received content, whether it was authenticated, outcome (received, processed, unmatched, duplicate, conflict, sample), linked plan, callback address used and the last callback attempt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A manager can start an offboarding plan for an account they manage in under 2 minutes without help from IT.
- **SC-002**: The leaver's account is unusable on every device within 10 minutes of the cutoff time in 99% of plans.
- **SC-003**: After a completed cutoff, 100% of the leaver's non-personal files and of the shares they made are available under the successor, or are individually listed in the report with a reason.
- **SC-004**: Public links and shares created by the leaver keep working for their recipients without anyone re-sending a link, with unchanged protection, in 100% of completed cutoffs.
- **SC-005**: The successor sees the handover preview within 1 minute of the plan being saved and sees a change made by the leaver the next time they open the folder.
- **SC-006**: In testing, no person other than the leaver can learn the name or content of a personal folder through any screen, client, log, report or notification, and no trace of a personal folder remains after cutoff.
- **SC-007**: In testing, no plan can give any account a group membership, group-admin assignment or file access that the people who authored the plan were not entitled to grant.
- **SC-008**: In testing, no request without a valid connector signature can create, change or cancel a plan, disable an account, or cause the server to contact an address an admin did not approve.
- **SC-009**: A plan created by an HR event is visible in Nextcloud within 5 minutes of the event, and the HR system learns of every status change within 5 minutes when its callback address is reachable.
- **SC-010**: At least 95% of cutoffs complete without an admin retry during the design-partner beta.
- **SC-011**: Support tickets about leavers (lost files, broken links, successor cannot see files, disabled account still syncing) drop by at least 50% for organisations using the feature, compared with their Q3 2026 baseline.
- **SC-012**: Less than 5% of offboarded accounts need a manual ownership transfer afterwards (baseline: one in five transfers is run twice).
- **SC-013**: Every plan creation, change, cancellation and cutoff step can be found in the admin audit log with actor and time.

## Assumptions

### Scope

- Out of scope, as in the PRD: deleting accounts; groupware data (Mail, Calendar, Contacts, Deck, Talk) beyond the out-of-office reply; rehiring flows; any change to the existing ownership-transfer command or personal *Transfer ownership* setting; multi-step approval of plans; a per-group handover checklist (PRD open question 2, deferred to a later release).
- The feature ships as a bundled, default-enabled app of the server for Nextcloud 36, reuses the existing account, group, sharing, ownership-transfer, out-of-office, notification, activity and audit facilities, and follows this repository's contribution rules.
- Sections 9 and 10 of the PRD (components, jobs, tables) are input for the planning step, not part of this specification. Where they conflict with a requirement here (see "Decisions that tighten the PRD"), this specification takes precedence.

### PRD open questions, resolved

- **Time zone (Q1)**: the cutoff time follows the instance's time zone for Nextcloud 36. A manager can set an explicit cutoff time per plan, which covers campuses in other time zones.
- **Report to the leaver's personal email (Q3)**: no. The report goes only to accounts on the instance.
- **Naming (Q4)**: "Successor" is the term used in the product.

### Decisions that tighten the PRD

Nobody was available to confirm these; each was decided for the reason given and should be confirmed with the PRD's author and engineering lead before planning is finalised.

- **Setup mode does not act on unsigned events** (PRD FR-26, FR-27). The PRD lets a connector in Setup process unsigned events "normally". Because the event address is reachable without signing in and a `leaver.created` with today's date disables an account and hands all its files to any named account, that would let anyone who can reach the server take over any account while a connector sits in Setup. Unsigned Setup events are therefore recorded for field mapping only (FR-052); a pilot leaver goes through end to end either with a signed event or by an admin applying a recorded sample (FR-053). The HR vendors' need for a sample payload before adding authentication is still met.
- **The signature covers the timestamp and the request target, not only the body; polling is always signed** (PRD FR-24, FR-31). With a body-only signature a captured request could be replayed with a fresh timestamp, and a polling request (which has no body) would have a constant signature. Polling in Setup without a signature would expose event status and callback responses to anyone.
- **Callbacks go only to admin-approved destinations; redirects stay within them** (PRD FR-29, §9.5). The PRD sends callbacks to whatever address an event names, with internal addresses allowed and redirects followed, and returns part of the response to the poller. Together that lets a sender make the server fetch internal resources and read the answer. On-premises HR systems remain supported because admins can approve internal destinations explicitly (FR-061).
- **Connector addresses use a non-guessable identifier** rather than a sequential number (PRD FR-19, §10), so connectors cannot be enumerated or probed.
- **Connectors only change plans they created; manual plans win** (PRD FR-2, FR-22). Otherwise an HR event could silently replace the successor on a plan a manager made.
- **Role handover is capped by the rights of whoever named the successor** (PRD FR-15). Handing over "every group" would let a team lead obtain, for themselves or a chosen colleague, membership and group-admin rights in groups they have no authority over, simply by naming a successor. The remainder is not lost: it is listed in the report and sent to admins to complete (FR-043). Groups that carry delegated administration rights are treated like `admin` unless an instance admin named the successor.
- **Instance-admin leavers are handled by instance admins only** (PRD §11 gives offboarding admins all plans). Otherwise a delegated group could disable an instance admin and receive their files.
- **Team leads pick successors within existing account-search restrictions** (PRD §6.1 offers every enabled account). Instances that limit who can see whom did so deliberately; the picker must not become a way around it. Admins and offboarding admins see all accounts.
- **Personal folders are excluded from the preview and cannot be shared folders** (PRD FR-7, FR-11). The PRD does not say the preview hides personal folders, but goal G4 and FR-13 require it. Refusing to mark shared folders resolves the conflict between "every share continues" (G2) and "personal folders are deleted" (FR-12), and keeps other people's data from being deleted.
- **Preview shares are internal and read-only** (PRD FR-8 says "colleagues"), and end when the plan is cancelled or the successor changes.
- **An invalid successor at cutoff does not delay disabling the account** (not covered by the PRD).
- **The event acknowledgement may not contain the plan ID** (PRD FR-23), because matching happens after acknowledgement and the response must not reveal whether an email belongs to an account; the plan ID is delivered by callback and polling.

### Accepted risks and dependencies

- Team leads can already disable accounts and reset passwords for the people they manage; letting them name themselves successor and read the leaver's files during the handover period is an intended extension of that trust. It is mitigated by the leaver being notified at once, the audit log, and the *Team leads can start offboarding* setting.
- Incoming shares from group colleagues move to the successor without the sharer's prior consent (PRD step 5), which is a deliberate exception to goal G5 so that team work continues; the sharer is told and can withdraw. On instances where one group contains everyone, this covers every internal sharer; admins should be made aware in the documentation.
- A leaver can still set aside work material as Personal; this is accepted as the price of G4. Managers see count and size before cutoff, and shared folders cannot be marked.
- Matching by email relies on email addresses being managed by the organisation. Where users can change their own address, matching by a stable account identifier is recommended (FR-056).
- Files downloaded or synced from the preview before a plan is cancelled cannot be recalled.
- Accounts managed by an external directory are disabled in Nextcloud at cutoff; disabling them in the directory remains the organisation's task.
- Sending email requires a configured mail server; without one, in-app notifications and reports still work.
- Timely cutoff requires the instance's background job scheduling to run at least every 5 minutes.
- The constitution file of this repository's Spec Kit setup is still the unfilled template, so no additional project principles were applied beyond the repository's agent guidelines.
