# Feature Specification: Offboarding and Handover

**Feature Branch**: `N/A (no branch created by this step)`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Offboarding and Handover (PRD Draft v0.7, 3 December 2026, target Nextcloud 36)."

## User Scenarios & Testing *(mandatory)*

Stories are ordered by priority. P1 stories together form the minimum viable product: a planned leaver, a successor who can see the work before the last day, and an automatic cutoff that disables the account and moves files and shares. Each story can be tested on its own.

Terms used below: the **leaver** is the person leaving; the **successor** is the enabled account that takes over; a **plan** is the offboarding plan for one leaver; **cutoff** is the moment the plan executes; **preview** is the read-only *Handover from <leaver>* folder the successor sees before cutoff.

### User Story 1 - Team lead starts an offboarding plan (Priority: P1)

A team lead who administers the leaver's group picks the leaver, a successor, and the last working day, optionally adds a message, and saves the plan. The leaver is notified and sees the plan. The successor is notified that they have been named.

**Why this priority**: Every other part of the feature depends on a plan existing with a date, a successor and a visible status. It replaces the current ticket-and-email process that design partners run today.

**Independent Test**: As a team lead of group *Sales-North*, start a plan for a member of that group with a successor and a last working day. Verify that the plan is saved, the leaver and successor are notified, and the plan shows the right status and dates.

**Acceptance Scenarios**:

1. **Given** a team lead who administers group *Sales-North* and an enabled member *Ben* of that group, **When** the team lead starts offboarding for Ben with successor *Ana* and last working day 15 February, **Then** a plan is saved with status `scheduled`, cutoff at 18:00 instance time on 15 February, and Ben and Ana are notified.
2. **Given** an open plan for Ben, **When** the team lead starts another plan for Ben, **Then** the existing open plan is updated instead of a second plan being created.
3. **Given** a team lead of *Sales-North* and a leaver who is not a member of any group the team lead administers, **When** the team lead tries to start a plan for that leaver, **Then** the action is refused and no plan is created.
4. **Given** a successor picker, **When** the team lead opens it, **Then** it lists every enabled account on the instance, with the team lead first as "Me", and does not list the leaver.
5. **Given** a plan whose last working day is today or in the past, **When** it is saved, **Then** it is marked for cutoff immediately instead of waiting for the cutoff time.

---

### User Story 2 - Successor previews the leaver's work before the last day (Priority: P1)

From the moment a plan is saved, the successor finds a read-only folder *Handover from <leaver name>* in the root of their Files. It shows the leaver's current files, deleted files and older versions, so the successor can ask questions while the leaver is still there.

**Why this priority**: The main complaint from design partners is that the successor "cannot see anything" when the leaver is gone. Seeing the work early is the core value of a handover period.

**Independent Test**: Save a plan naming a successor. Log in as the successor and open Files. Verify the folder appears, shows the leaver's current files, and rejects any change attempted by the successor. Then change a file as the leaver and verify the change is visible in the preview without any sync step.

**Acceptance Scenarios**:

1. **Given** a saved plan naming Ana as successor, **When** Ana opens Files on the web, desktop client, mobile client or over WebDAV, **Then** she sees a folder *Handover from Ben* in her root.
2. **Given** the preview, **When** Ana tries to rename, move, edit or delete an item in it, **Then** the action is refused.
3. **Given** a file the leaver changed after the plan was saved, **When** Ana opens the preview, **Then** she sees the current version.
4. **Given** a file the leaver deleted yesterday, **When** Ana opens the preview's deleted-files area, **Then** she can see and restore a copy for download, but the restore is not performed on Ben's behalf.
5. **Given** a file in the preview, **When** Ana shares it with a colleague, **Then** the colleague receives a read-only share, and the share is carried over to the transferred file at cutoff.
6. **Given** a successor who is changed on the plan, **When** the change is saved, **Then** the previous successor loses the preview immediately and the new successor gains it.

---

### User Story 3 - Cutoff disables the leaver and hands over files and shares (Priority: P1)

At the cutoff time, the system disables the leaver's account, signs them out everywhere, and moves all of the leaver's files to the successor. Shares the leaver created keep working under the successor. Public links keep their existing addresses. Each step is recorded, and a failed step stops the run so an administrator can retry it from that step.

**Why this priority**: This is the step that removes the manual work and the broken links. Without it the plan is only a calendar entry.

**Independent Test**: Create a leaver with files, a public link and a user share, and a plan naming a successor with cutoff in the past. Run cutoff. Verify the leaver cannot log in, the files appear under *Handover from Ben (2027-02-15)* for the successor, and the public link and user share still resolve.

**Acceptance Scenarios**:

1. **Given** a plan whose cutoff time has passed, **When** the cutoff runs, **Then** the leaver's account is disabled, all sessions, app passwords and remembered logins are revoked, and remote wipe is requested for devices registered for it.
2. **Given** the leaver's files, **When** the transfer step completes, **Then** every file in the leaver's own storage is owned by the successor under a folder named *Handover from <leaver> (<cutoff date>)*, and the preview folder is removed.
3. **Given** a public link created by the leaver, **When** cutoff completes, **Then** the link still resolves at the same address with the same permissions, password and expiry date.
4. **Given** a user, group, email or federated share created by the leaver, **When** cutoff completes, **Then** the recipient still has access, and the share is now created by the successor.
5. **Given** a share from the leaver to the successor, **When** cutoff completes, **Then** no self-share is created and the report lists the share as skipped.
6. **Given** a step fails (for example, the transfer of one file is refused), **When** the run stops, **Then** the plan status is `failed`, the failed step is shown, and an administrator can retry from that step without repeating earlier completed steps.
7. **Given** a plan in `failed` state, **When** an instance admin or offboarding admin retries it, **Then** the run resumes at the failed step and completed steps are not executed again.

---

### User Story 4 - Leaver marks personal folders and prepares notes (Priority: P2)

The leaver opens **My offboarding**, sees the date, successor and a summary of what will be handed over, marks private folders as **Personal**, writes short notes for the successor on folders, and can download all personal folders as one ZIP. Personal folders leave with the leaver and are deleted permanently at cutoff without going to *Deleted files* and without keeping versions.

**Why this priority**: Personal data protection is a stated requirement from a law-firm design partner, but the cutoff works without it. It can ship after the P1 flow.

**Independent Test**: As the leaver, mark a folder and a nested folder as Personal, add a note to another folder, download the personal ZIP, then run cutoff. Verify the personal folders are gone from the leaver's account, do not appear in the successor's files, *Deleted files* or versions, and the note appears in the successor's preview.

**Acceptance Scenarios**:

1. **Given** an open plan, **When** the leaver marks a folder as Personal, **Then** the folder and its contents are counted as personal and are not visible in the successor's preview.
2. **Given** a folder marked Personal, **When** the leaver unmarks it before cutoff, **Then** it returns to normal handling and appears in the preview.
3. **Given** a folder nested inside a non-personal folder, **When** only the nested folder is marked Personal, **Then** only the nested folder is removed at cutoff and its parent is handed over.
4. **Given** a folder the leaver marked Personal, **When** cutoff runs, **Then** the folder is deleted permanently, with no entry in *Deleted files* and no versions retained.
5. **Given** the leaver's personal folders, **When** the leaver downloads them, **Then** they receive one ZIP containing all personal folders with their current content, at any time before cutoff.
6. **Given** a plan whose cutoff is 3 days away, **When** the reminder time is reached, **Then** the leaver receives a reminder to download personal folders.
7. **Given** a note on a folder, **When** the successor opens the preview, **Then** the note appears in the Files sidebar for that folder.
8. **Given** a note, **When** the team lead or an offboarding admin views the plan, **Then** the note text is not shown to them.
9. **Given** a team lead, offboarding admin or the successor viewing the plan, **When** they look at personal folders, **Then** they see only the count and total size, never folder names or contents.

---

### User Story 5 - Sharers keep control of incoming shares (Priority: P2)

Shares the leaver received from members of their own groups move to the successor at cutoff, so team work continues. Shares the leaver received from anyone else stay with the leaver's disabled account. For those, the person who shared the item is notified at cutoff and can re-share it with the successor in one click.

**Why this priority**: It keeps the sharer in charge (G5) and supports team continuity. It is a cutoff step, so it depends on US3.

**Independent Test**: Give the leaver one file from a group member and one file from a user outside the group. Run cutoff. Verify the group member's share now belongs to the successor, and the outside sharer receives the re-share notification, which creates a share with the successor when clicked.

**Acceptance Scenarios**:

1. **Given** a file shared with the leaver by a member of one of the leaver's groups, **When** cutoff completes, **Then** the share is now with the successor.
2. **Given** a file shared with the leaver by a user outside the leaver's groups, **When** cutoff completes, **Then** the sharer receives a *Re-share with successor* notification, and the share is not moved.
3. **Given** the *Re-share with successor* notification, **When** the sharer clicks it, **Then** a share of the same item to the successor is created with one action.
4. **Given** a share from a non-group member that is never acted on, **When** the notification remains unread, **Then** the notification stays available until the sharer acts on it or dismisses it.

---

### User Story 6 - Role handover, out-of-office reply and handover report (Priority: P2)

At cutoff, the successor joins every group the leaver belonged to, except the `admin` group, and takes over every group-admin role the leaver held. The leaver's account gets an out-of-office reply with no end date that names the successor. The creator of the plan and the successor receive a handover report by in-app notification and email, also downloadable as PDF.

**Why this priority**: Gives the successor the team context needed on day one (G3) and gives the organisation a record of the handover (G7).

**Independent Test**: Give the leaver two groups, one of which they administer. Run cutoff. Verify the successor has both memberships and the admin role on the group, the leaver's out-of-office reply names the successor, and the creator and successor both receive the report with correct counts.

**Acceptance Scenarios**:

1. **Given** a leaver who is a member of groups *Sales-North* and *Projects*, **When** cutoff completes, **Then** the successor is a member of both groups and the leaver remains a member of both.
2. **Given** a leaver who is group admin of *Sales-North*, **When** cutoff completes, **Then** the successor is group admin of *Sales-North* and the leaver's assignment is kept on the disabled account.
3. **Given** a leaver who is a member of the `admin` group, **When** cutoff completes, **Then** the successor is not added to `admin`, and the report lists the `admin` group as not handed over.
4. **Given** cutoff completes, **When** a sender emails the leaver's address, **Then** the sender receives the out-of-office reply with the message template, with the leaver's name, the organisation and the successor's name filled in.
5. **Given** a completed cutoff, **When** the report is generated, **Then** the creator of the plan and the successor receive it by in-app notification and email, and it can be downloaded as PDF.
6. **Given** a report, **When** it is read, **Then** it states the number and total size of files moved, shares re-created, incoming shares handled, groups and group-admin roles handed over, personal folders deleted (count and size), and every step that needed a retry.

---

### User Story 7 - HR system creates, moves and cancels plans (Priority: P2)

An HR platform sends signed events to a connector in Nextcloud. A `leaver.created` event produces a plan exactly as a team lead would, labelled *From HR (<product>)*. `leaver.updated` moves the date or successor, and `leaver.cancelled` cancels the plan. Events are idempotent by event ID.

**Why this priority**: HR as source of truth (G6) removes re-typing for the design partners who run this from a spreadsheet, but manual plans deliver value without it.

**Independent Test**: Configure a live connector. Send a signed `leaver.created` event with a real leaver and successor email. Verify a plan appears with the HR label. Send the same event again and verify it is acknowledged without a second plan. Send `leaver.updated` with a new date and `leaver.cancelled`, and verify each change.

**Acceptance Scenarios**:

1. **Given** a live connector, **When** a correctly signed `leaver.created` event arrives with a matching leaver and successor, **Then** a plan is saved labelled with the connector's source and the endpoint replies `202` with the plan identifier.
2. **Given** an event ID already processed, **When** the same event arrives again, **Then** it is acknowledged with `200` and no change is made.
3. **Given** an event whose leaver or successor email matches no account or more than one account, **When** it arrives, **Then** it is stored as `unmatched`, shown in the delivery log, and no plan is changed.
4. **Given** a `leaver.updated` event for a leaver with an open plan, **When** it arrives, **Then** the plan's date or successor is updated, and the handover rules for immediate effect apply if the new date is today or earlier.
5. **Given** a `leaver.cancelled` event for a leaver with an open plan that has not reached cutoff, **When** it arrives, **Then** the plan is cancelled and the preview disappears.
6. **Given** a `leaver.cancelled` or `leaver.updated` event for a plan whose cutoff has started, **When** it arrives, **Then** the change is refused, and the event is recorded with that reason.
7. **Given** an event with a timestamp more than 5 minutes old, **When** it arrives, **Then** it is rejected and not processed.

---

### User Story 8 - HR connector setup, signing and status callbacks (Priority: P3)

An admin creates a connector with a name, HR product, field mapping and default callback address, and receives a secret once. A new connector is in **Setup**, where unsigned events are accepted so the HR side can be mapped with a real sample. The first correctly signed event makes it **Live**, after which unsigned events are refused. Each status change of an HR-created plan is posted back to the HR system. HR systems that cannot receive callbacks can instead poll for the status and the last callback result.

**Why this priority**: Required for the HR scenario in US7 to work in practice, including the pilot with the first design partner; it is lower priority than the core flow.

**Independent Test**: Create a connector. Send an unsigned event and verify it is processed. Send a signed event and verify the connector becomes Live. Send an unsigned event and verify it is refused. Trigger a status change and verify the callback arrives at the event's callback address, or at the connector default if the event has none. Make the callback address fail and verify retries, then poll the event and verify the last callback result is shown.

**Acceptance Scenarios**:

1. **Given** a new connector in Setup, **When** an event with no signature arrives, **Then** it is processed normally.
2. **Given** a connector in Setup, **When** the first event with a valid signature arrives, **Then** the connector becomes Live.
3. **Given** a Live connector, **When** an event without a valid signature arrives, **Then** it is refused with status `401` and not stored as processed.
4. **Given** a Live connector, **When** an event with an invalid or missing signature arrives, **Then** it is refused with `401`.
5. **Given** a paused connector, **When** an event arrives, **Then** it is refused with a retryable status and not processed; callbacks for existing plans continue.
6. **Given** a status change on a plan created from an event, **When** the event carried its own callback address, **Then** the status is posted there, otherwise to the connector's default address.
7. **Given** a callback that fails, **When** retries run, **Then** they occur at 1, 5, 15 and 60 minutes, then hourly, and stop after 24 hours from the first attempt.
8. **Given** an HR system that polls, **When** it requests the status of one event, **Then** it receives the same content as a callback plus the time, HTTP status and first 2 KB of the response body of the last callback attempt.
9. **Given** a connector, **When** its secret is rotated, **Then** the new secret is shown once, the connector stays Live, and old signatures are refused.

---

### User Story 9 - Administration, delegation, audit and command-line tools (Priority: P3)

Instance admins configure the feature in **Administration settings → Offboarding**. They can give that section to an HR-IT group as a delegated section, so offboarding admins can manage connectors and read the delivery log without full administrator rights. Every plan change, cutoff step and connector change is recorded in the admin audit log. Administrators can list plans and connectors and retry failed cutoffs from the command line.

**Why this priority**: Needed for organisations that split responsibilities, and for operations, but the core flows can be exercised by an instance admin first.

**Independent Test**: As an instance admin, configure the settings, delegate the section to a group, and log in as a member of that group to verify access. Run a plan through cutoff and verify each change appears in the audit log. Run the command-line list and retry commands.

**Acceptance Scenarios**:

1. **Given** the Offboarding section is delegated to group *HR-IT*, **When** a member of *HR-IT* opens Administration settings, **Then** they can manage connectors and read the delivery log, and they can change the section settings.
2. **Given** a plan is created, updated, cancelled or executed, **When** the audit log is viewed, **Then** each change shows the actor or connector, the plan and the step.
3. **Given** a connector is created, paused, deleted, has its secret rotated or changes state, **When** the audit log is viewed, **Then** the change is recorded with the actor.
4. **Given** the settings page, **When** an admin changes *Team leads can start offboarding* to off, **Then** team leads can no longer start or edit plans, and existing plans stay visible to them.
5. **Given** the connector list, **When** it is viewed, **Then** each connector shows its state (Setup, Live, Paused) and its event address, and *Send test event* sends a test event through the connector.
6. **Given** a connector, **When** the delivery log is opened, **Then** the last 500 events for that connector are shown with payload, status and last callback result.
7. **Given** the command line, **When** an administrator runs the plan list, the connector list or a retry for a plan ID, **Then** the result is printed, and the retry behaves as in User Story 3.

### Edge Cases

- **Successor disabled or deleted before cutoff**: the plan stays in its state, cutoff does not start, the creator and instance admins are notified, and cutoff starts once a valid enabled successor is set.
- **Leaver disabled by an admin before cutoff**: the plan continues; steps already done are skipped, so the cutoff still completes.
- **Leaver is also the successor of another open plan**: allowed; the other plan's preview is still shown to this leaver until cutoff, and the handover chain is not followed further.
- **Successor already has a folder named *Handover from <leaver>***: the new folder gets a numeric suffix so no existing content is overwritten.
- **Two leavers with the same display name**: folder names include the leaver's account name to stay unique.
- **Leaver has files in external storage mounted in their home**: these are not owned by the leaver and are not moved; the report states how many external mounts were skipped.
- **Leaver's files shared with the leaver by others** (incoming shares): handled only by US5, not by the file transfer.
- **Personal folder shared with others**: it is deleted at cutoff, so the recipients lose access; the leaver is warned when marking a shared folder as Personal.
- **A file is still being written or locked during transfer**: the transfer step retries that item; if it still fails, the step fails and the plan is `failed`.
- **Leaver's plan cancelled after personal folders were marked**: personal marks and notes are discarded at cancellation.
- **Re-running a completed plan**: a completed plan cannot be re-run. A new plan for the same leaver can be started only after an admin re-enables the account, which matches the rehiring non-goal.
- **Out-of-office feature unavailable on the instance**: the step is recorded as skipped (not failed) and the report says so.
- **Remote wipe**: wipe requests are best-effort; the report counts wipe requests sent and not devices confirmed wiped.
- **Unmatched HR event**: not retried automatically; the sender must send a new event with a new event ID after the data is corrected.
- **Duplicate event ID with different content**: the first processed content wins and the duplicate is acknowledged without change.
- **Cancellation after cutoff started**: refused in all channels (UI, HR event, command line).
- **Callback never succeeds**: after 24 hours the callback is marked failed in the delivery log; the HR system can still poll.

## Requirements *(mandatory)*

### Functional Requirements

**Plans**

- **FR-001**: A plan MUST hold the leaver, successor, last working day, cutoff time, status, source (manual or a named HR connector), and the person or connector that created it.
- **FR-002**: The cutoff time MUST default to 18:00 on the last working day, in the instance's configured time zone.
- **FR-003**: Plan status MUST be one of `scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed`.
- **FR-004**: There MUST be at most one open plan (not `completed`, `cancelled`) per leaver. Saving a plan for a leaver with an open plan MUST update that plan.
- **FR-005**: The handover period MUST start when a plan is saved and MUST end when cutoff starts. A plan whose last working day is today or earlier MUST go to cutoff immediately.
- **FR-006**: The successor, last working day and cutoff time MUST be editable until cutoff starts. A plan MUST be cancellable until cutoff starts.
- **FR-007**: The successor MUST be an enabled account other than the leaver. The successor MUST be notified when named or changed; no acceptance step is required.

**Permissions**

- **FR-008**: Starting, editing and cancelling a plan MUST be allowed only to instance admins, offboarding admins, delegated user admins (for non-admin leavers), and team leads (for leavers they could already disable). The check MUST run on the server before any change is made, not only in the interface.
- **FR-009**: The leaver, successor, plan creator, team leads of the leaver, offboarding admins and instance admins MUST be able to see the plan.
- **FR-010**: Team leads, offboarding admins and the successor MUST see only the number and total size of personal folders, never their names or contents.
- **FR-011**: Only the leaver MUST be able to mark folders personal, unmark them, add notes, and download the personal folders ZIP.
- **FR-012**: Only the successor MUST see the handover preview.
- **FR-013**: Managing HR connectors and reading their delivery logs MUST be limited to instance admins and offboarding admins.
- **FR-014**: Retrying a failed cutoff MUST be limited to instance admins and offboarding admins.

**Handover preview**

- **FR-015**: From the moment a plan is saved, the successor MUST see a folder named *Handover from <leaver name>* in the root of their Files, in web, desktop, mobile and WebDAV access.
- **FR-016**: The preview MUST show the leaver's current files, deleted files and older versions, live, with no copy and no delay beyond the normal file-listing time.
- **FR-017**: The successor MUST NOT be able to change, rename, move or delete anything in the preview.
- **FR-018**: The successor MUST be able to share items from the preview with others. These shares MUST be read-only and MUST carry over to the transferred files at cutoff.
- **FR-019**: The leaver's notes MUST appear in the Files sidebar of the matching folder in the preview.
- **FR-020**: The preview MUST NOT show folders or files marked Personal, including their deleted files and versions.
- **FR-021**: The preview MUST disappear at cutoff and be replaced by the transferred files.

**Personal folders**

- **FR-022**: The leaver MUST be able to mark any folder in their own Files as Personal, and unmark it, until cutoff starts.
- **FR-023**: Personal folders MUST NOT be handed over. At cutoff they MUST be deleted permanently, without entering *Deleted files* and without retaining versions.
- **FR-024**: The leaver MUST be able to download all personal folders as one ZIP at any time before cutoff, and MUST receive a reminder 3 days before cutoff.
- **FR-025**: Notes MUST NOT be attached to personal folders.

**Cutoff**

- **FR-026**: At cutoff, the following steps MUST run in this order, each recorded on the plan: (1) disable the leaver's account and revoke sessions, app passwords and remembered logins, and request remote wipe for registered devices; (2) delete personal folders; (3) transfer files to the successor; (4) re-create the leaver's shares as the successor's; (5) handle incoming shares; (6) hand over roles; (7) set the out-of-office reply; (8) send the handover report.
- **FR-027**: A failed step MUST stop the run, set the plan to `failed`, and record which step failed. A retry MUST resume at that step and MUST NOT repeat completed steps.
- **FR-028**: Steps MUST be safe to repeat. A step that already took effect MUST NOT create a duplicate share, duplicate membership or duplicate folder.
- **FR-029**: The cutoff MUST be started by a scheduled process that checks at least every 5 minutes and starts each plan whose cutoff time has passed. Cutoff MUST start within 10 minutes of the cutoff time.
- **FR-030**: Public links created by the leaver MUST keep their existing address, permissions, password and expiry date after cutoff.
- **FR-031**: A share from the leaver to the successor MUST NOT be re-created; the report MUST list it as skipped.
- **FR-032**: File transfer MUST cover everything in the leaver's own home storage, as the existing ownership transfer does. The transferred folder MUST be named *Handover from <leaver> (<cutoff date>)*, with a numeric suffix if the name already exists.
- **FR-033**: Incoming shares from members of any group the leaver belongs to MUST move to the successor. All other incoming shares MUST stay with the leaver, and the sharer MUST receive a *Re-share with successor* notification that creates a share to the successor when acted on.

**Roles and out-of-office**

- **FR-034**: At cutoff, the successor MUST be added to every group the leaver was a member of, except the `admin` group.
- **FR-035**: At cutoff, the successor MUST take over every group-admin role the leaver held. The leaver's role MUST remain on the disabled account.
- **FR-036**: The `admin` group MUST NOT be handed over. If the leaver was an instance admin, the report MUST say so.
- **FR-037**: The leaver MUST keep their group memberships and roles while disabled, so a mistaken plan can be reversed by an admin.
- **FR-038**: At cutoff, an out-of-office period MUST be set on the leaver's account with no end date, using the configured message template with the leaver's name, the organisation name and the successor's name.

**Handover report**

- **FR-039**: At cutoff completion, the creator of the plan and the successor MUST receive the handover report by in-app notification and email. When the creator is a connector, the report MUST go to the successor and to all offboarding admins instead.
- **FR-040**: The report MUST be downloadable as PDF and MUST state: files moved (count and size), shares re-created, shares skipped, incoming shares handled, groups and group-admin roles handed over, personal folders deleted (count and size), and every step that needed a retry.

**HR connector: events**

- **FR-041**: An HR connector MUST receive events at `POST /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events` with a JSON body containing an event ID, the event type (`leaver.created`, `leaver.updated`, `leaver.cancelled`), the leaver's email, the last working day, the successor's email, and an optional callback address.
- **FR-042**: An event ID already processed for a connector MUST be acknowledged with `200` and ignored.
- **FR-043**: Leaver and successor MUST be matched by primary email address, case-insensitively, against all accounts including disabled ones. A match to no account, or to more than one account, MUST store the event as `unmatched` with the reason, and it MUST be shown in the delivery log.
- **FR-044**: A `leaver.updated` event with no open plan for the leaver MUST be stored as `unmatched`.
- **FR-045**: Plans created or changed by events MUST follow the same rules as manual plans (FR-001 to FR-007, FR-005 in particular).
- **FR-046**: The endpoint MUST answer `202` with the plan identifier when the event was matched to a plan, and `202` without a plan identifier for unmatched events. Duplicates MUST be answered `200`.

**HR connector: signatures and lifecycle**

- **FR-047**: Each event MUST carry a signature header `X-Nextcloud-HR-Signature: sha256=<hex>`, an HMAC-SHA256 over the exact request body with the connector's secret, and a timestamp header `X-Nextcloud-HR-Timestamp`. Events with a timestamp older than 5 minutes MUST be rejected.
- **FR-048**: Signature comparison MUST NOT reveal the expected value through response timing.
- **FR-049**: Connectors MUST be created by instance admins or offboarding admins with a name, HR product, field mapping and default callback address. The secret MUST be generated at creation and shown once.
- **FR-050**: A new connector MUST start in Setup. In Setup, events with or without a valid signature MUST be processed normally, and the delivery log MUST mark unsigned events as unverified.
- **FR-051**: The first event with a valid signature MUST move the connector to Live. In Live, events without a valid signature MUST be refused with `401`.
- **FR-052**: A paused connector MUST refuse new events with a retryable status (`503`). Callbacks for existing plans MUST continue.
- **FR-053**: Connectors MUST be pausable and deletable. Rotating the secret MUST show the new secret once and MUST keep the connector Live.
- **FR-054**: Deleting a connector MUST NOT delete its existing plans; those plans keep their source label.

**HR connector: callbacks and polling**

- **FR-055**: On every status change of a plan created by a connector, the system MUST post `event_id`, `plan_id`, `status`, `step` and `message` to the event's callback address, or to the connector's default address if the event has none.
- **FR-056**: Failed callbacks MUST be retried at 1, 5, 15 and 60 minutes, then hourly, and stop after 24 hours from the first attempt.
- **FR-057**: Callbacks MUST be allowed to reach addresses on the local network and MUST follow redirects, because several HR systems run on-premises.
- **FR-058**: An HR system MUST be able to poll `GET /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events/{eventId}` and receive the current plan status, plus the time, HTTP status and first 2 KB of the response body of the last callback attempt. Polling MUST be authenticated with the same signature rules as event submission.

**Administration, audit and command line**

- **FR-059**: Administration settings MUST have an Offboarding section with: *Team leads can start offboarding* (default on), *Default cutoff time* (default 18:00), *Out-of-office message template* (default: "<name> has left <organisation>. Please contact <successor>."), and the HR connector list.
- **FR-060**: The Offboarding section MUST be registrable as a delegated settings section, so instance admins can give it to a group.
- **FR-061**: The connector list MUST show each connector's state, its event address, a *Send test event* action, and the delivery log of its last 500 events with payload, status and last callback result.
- **FR-062**: The admin audit log MUST record: plan created, updated, cancelled (with actor or connector); cutoff started; each cutoff step completed or failed; connector created, paused, deleted, secret rotated, or state changed.
- **FR-063**: The leaver MUST see an activity entry when a plan is created or changed, and the successor MUST see entries when named and when cutoff completes.
- **FR-064**: Command-line tools MUST list plans, list connectors, and retry a failed plan by plan ID.
- **FR-065**: The system MUST report opt-in telemetry for: plans per month, share of plans from HR connectors, median days from plan creation to cutoff, cutoff failure rate per step, and share of successors who opened the preview. Telemetry MUST respect the instance's telemetry opt-in.

**Notifications**

- **FR-066**: When a plan is saved, the leaver MUST receive a notification and an email, including the optional message from the team lead.
- **FR-067**: When a successor is named or replaced, the new successor MUST be notified; the replaced successor MUST be notified that they no longer are.

### Key Entities *(include if feature involves data)*

- **Offboarding plan**: one leaver's handover. Holds leaver, successor, last working day, cutoff time, status, source, creator, and the current cutoff step.
- **Personal folder mark**: a leaver's marking of one folder as Personal, with the time it was marked.
- **Handover note**: a short text the leaver attaches to a folder for the successor, with the last update time.
- **HR connector**: a named link to one HR system. Holds the HR product, field mapping, default callback address, state (Setup, Live, Paused), and the secret (stored encrypted, shown once).
- **HR event**: a received event from a connector. Holds the raw payload, whether the signature was valid, processing status, the plan it produced (if any), its callback address, and the last callback attempt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can start a complete plan (leaver, successor, date) in under 2 minutes without asking an administrator.
- **SC-002**: A successor named on a plan can see the leaver's current files in the preview within 1 minute of any change the leaver makes.
- **SC-003**: At cutoff, 100% of the leaver's files that were not marked Personal are available to the successor, and no Personal folder content remains in the leaver's files, *Deleted files* or versions.
- **SC-004**: Cutoff starts within 10 minutes of the planned cutoff time for at least 99% of plans.
- **SC-005**: 100% of public links and shares created by the leaver still resolve with the same permissions after cutoff.
- **SC-006**: A failed cutoff can be retried from the failed step, and no completed step is repeated in any test run.
- **SC-007**: 100% of events with a missing or invalid signature are refused after the connector has gone Live.
- **SC-008**: The handover report reaches the creator and successor within 15 minutes of cutoff completing.
- **SC-009**: Within two quarters of release, support tickets about leavers (lost files, broken public links, successor cannot see anything) fall by at least half compared with Q3 2026 (287 tickets).
- **SC-010**: At least 90% of plans are created by team leads or HR connectors, not by instance admins, measured through the telemetry in FR-065.

## Assumptions

Decisions made without stakeholder answers. Each one is a reasonable default taken from the PRD and its open questions (PRD §14); each can be reversed later without changing the user-facing promises above.

- **Open question 1 (time zone)**: Cutoff uses the instance time zone for Nextcloud 36. Per-leaver time zones are deferred; plans show the time zone name next to the cutoff time.
- **Open question 2 (checklist template per group)**: Out of scope for Nextcloud 36, as the PRD suggests.
- **Open question 3 (report to leaver's personal email)**: Not done. The report goes only to the creator and successor (FR-039), and the leaver is disabled when it is sent.
- **Open question 4 (naming)**: The user-facing term is "Successor", matching the majority of design-partner testing. Translators may localise it.
- **Status meaning**: `scheduled` applies while the last working day is in the future; `in_handover` applies from the start of the last working day until cutoff starts; `executing` while the cutoff runs; `completed` when all steps succeed; `failed` when a step fails. A plan whose last working day is today or earlier skips `scheduled` and `in_handover`.
- **Immediate terminations**: FR-005 overrides the default cutoff time. The cutoff for such a plan starts at the next scheduled check (within 5 minutes), not at 18:00.
- **Successor unavailable at cutoff**: If the successor becomes disabled or is removed before cutoff, the plan stays in its state, cutoff does not start, and the creator and instance admins are notified. Cutoff resumes when a valid successor is set.
- **Leaver already disabled at cutoff**: The plan continues. Steps that already took effect are skipped.
- **Personal folders are hidden from the successor**: The PRD states that the successor sees the preview but does not say whether personal folders appear in it. They are excluded (FR-020), because the PRD requires that private content is never seen by others and that the successor sees only a count (FR-010).
- **Deleted files and versions of personal folders are hidden too**: Same reasoning as above.
- **Notes visibility**: Notes are visible to the leaver and the successor only, not to team leads or admins (FR-010 keeps team leads to counts). Notes are one per folder, up to 2,000 characters each.
- **Notes and personal marks on cancellation**: Discarded when a plan is cancelled, so a leaver's private marks never outlive the plan they were made for.
- **Shares from the preview are read-only**: Keeps the preview unchanged until cutoff. The product owner may relax this later.
- **Shares of personal folders**: The recipients lose access at cutoff, since the folder is deleted. The leaver is warned when marking a shared folder as Personal.
- **Share types**: "Shares the leaver made" cover user, group, email, federated and public-link shares. Permissions, passwords and expiry dates carry over unchanged.
- **Incoming share notifications**: Remain until the sharer acts on them or dismisses them.
- **Out-of-office unavailable**: If the instance has no out-of-office capability, the step is recorded as skipped, not failed, and the report says so.
- **Organisation name**: The out-of-office template uses the organisation name from instance settings. If none is set, the placeholder is replaced by the instance name.
- **Remote wipe**: Best-effort. The report counts requests sent; it does not claim devices were wiped.
- **HR event processing**: Matching is case-insensitive on the primary email. An event that updates an existing plan changes its recorded source to the connector that sent it. An unmatched `leaver.updated` is not retried automatically.
- **Duplicate event IDs with different bodies**: The first processed content wins; the duplicate is acknowledged.
- **Cancel or update after cutoff started**: Refused with a reason in the event record and a callback message.
- **Callback address validity**: Callbacks follow redirects and may target local network addresses (FR-057). Every callback address is an HR-supplied value, so the system treats it as untrusted input and only sends the documented payload.
- **Polling authentication**: The signature for a poll request is computed over an empty body with the same timestamp rule (FR-058).
- **Unsigned events in Setup (security trade-off)**: FR-050 follows the PRD so HR admins can test with a real payload. Anyone who knows a Setup connector's event address can create or cancel plans, which can disable accounts. This is limited by marking unverified events in the delivery log and audit log, the warning shown on the connector, and the rate limiting that applies to all public endpoints. The owners should confirm this trade-off or restrict Setup further before the design-partner beta.
- **Plan creation from HR**: The report for an HR-created plan goes to the successor and offboarding admins, because no user created it (FR-039).
- **Team-lead toggle**: When off, team leads cannot start or edit plans. They can still see plans for their people (FR-009).
- **Delegated section**: Offboarding admins can view and change all settings in the Offboarding section, including the team-lead toggle and the cutoff default.
- **Dependencies**: Existing capabilities are reused as-is: user enable/disable and session revocation, device remote wipe, file ownership transfer, share and group management, group-admin management, out-of-office replies, notifications, email, activity, admin audit log, and the public-endpoint rate limiting.
- **Out of scope for Nextcloud 36**: Account deletion, groupware data (Mail, Calendar, Contacts, Deck, Talk) beyond out-of-office, rehiring flows, multi-step approval, and changes to `occ files:transfer-ownership` and the personal *Transfer ownership* setting.
- **External interface**: The HTTP paths and header names in FR-041, FR-047 and FR-058 are kept because HR systems integrate against them. They are external contract details, not internal design choices.
