# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Offboarding and Handover (Draft v0.7, 3 December 2026). A planned, visible workflow for people leaving an organisation: an offboarding plan with a successor and a last working day, a handover preview for the successor, personal folders for the leaver, an automatic cutoff that disables the account and hands over files, shares and team roles, a handover report, and an HR connector that lets an HR system drive plans."

## User Scenarios & Testing *(mandatory)*

Terms used throughout: the **leaver** is the person leaving; the **successor** takes over their work; a **plan** is the offboarding plan for one leaver; the **handover period** runs from the moment a plan is saved until **cutoff**, the moment the account is disabled and the handover is carried out. A **plan manager** is anyone allowed to start, edit or cancel a given plan. An **administrative group** is the instance administrators' group or any group that has been delegated administration rights.

### User Story 1 - Start and manage an offboarding plan (Priority: P1)

Ana is the team lead of *Sales-North*. Ben, a member of her team, is leaving on 15 February. From the Accounts page she selects Ben, chooses **Start offboarding**, picks the last working day and a successor (herself, offered at the top as *Me*, or any other enabled account), and optionally writes a message for Ben. Ben and the successor are told straight away. Until cutoff starts Ana can change the date, the cutoff time or the successor, or cancel the plan.

**Why this priority**: The plan is the object everything else hangs off. Without it there is no date, no successor and nothing to execute. It also delivers value on its own: one visible, agreed record instead of a checklist in a spreadsheet.

**Independent Test**: Sign in as a team lead, start a plan for a member of an administered group, and confirm that the plan appears with the right date, successor and status for the team lead, the leaver and the successor, that both are notified, and that it can be edited and cancelled.

**Acceptance Scenarios**:

1. **Given** Ana administers a group Ben belongs to and team leads are allowed to start offboarding, **When** she starts a plan for Ben with a future last working day and a successor, **Then** a plan is saved with the default cutoff time on that day, Ben receives a notification and an email, the successor is notified, and Ben sees the plan under **My offboarding**.
2. **Given** Ana does not administer any group Ben belongs to, **When** she tries to start, view, edit or cancel a plan for Ben, **Then** the action is refused and no plan data is shown to her.
3. **Given** an open plan exists for Ben, **When** an authorised person starts another plan for Ben, **Then** the existing plan is updated with the new details and no second plan is created.
4. **Given** an open plan before cutoff has started, **When** a plan manager changes the successor, **Then** the previous successor loses all access the plan gave them, the new successor is notified, and the leaver is told about the change.
5. **Given** an open plan before cutoff has started, **When** a plan manager cancels it, **Then** the plan ends, the leaver's account and files are untouched, the successor loses the handover preview, and leaver and successor are told.
6. **Given** a plan manager enters a last working day that is today or in the past, **When** they confirm that the offboarding takes effect immediately, **Then** the plan goes straight to cutoff.
7. **Given** a plan manager picks the leaver themselves or a disabled account as successor, **When** they try to save, **Then** the plan is not saved and the reason is shown.
8. **Given** cutoff has started for a plan, **When** anyone tries to edit or cancel it, **Then** the change is refused.

---

### User Story 2 - Cutoff hands everything over on the last working day (Priority: P1)

On 15 February at 18:00 instance time, Ben's cutoff runs without anyone having to be online. Ben can no longer sign in and his devices are signed out. His files are in the successor's Files under *Handover from Ben (2027-02-15)*. The shares he made, including public links, keep working. People who email Ben get an out-of-office reply naming the successor. Ana and the successor receive a handover report.

**Why this priority**: This is the outcome the feature exists for: the account is closed on time and nothing is lost. Together with User Story 1 it forms the minimum viable product.

**Independent Test**: Create a plan for a test account that owns files and has made user, group and public-link shares, let the cutoff time pass, and verify the account is disabled, the files and shares live on under the successor, the out-of-office reply is active and the report arrives.

**Acceptance Scenarios**:

1. **Given** a plan whose cutoff time has passed, **When** the cutoff runs, **Then** the leaver's account is disabled, every session, app password and remembered login is revoked, and devices registered for remote wipe are told to wipe.
2. **Given** the leaver owned files and folders, **When** the cutoff completes, **Then** all of them except personal folders are in the successor's Files under *Handover from <leaver> (<date>)* and none remain reachable through the leaver's account.
3. **Given** the leaver had shared items with users, groups, email recipients, federated users and through public links, **When** the cutoff completes, **Then** each share works as before for its recipients (same link address, same permissions, same password and expiry) and is now managed by the successor.
4. **Given** the leaver had received shares, **When** the cutoff completes, **Then** shares from members of the leaver's own groups have moved to the successor with the same permissions and the sharer has been told, and for every other incoming share the sharer has received a *Re-share with successor* notification that re-shares in one action.
5. **Given** the cutoff has completed, **When** someone emails the leaver, **Then** they receive the out-of-office reply naming the successor, with no end date.
6. **Given** the cutoff has completed, **When** the plan creator and the successor check their notifications and email, **Then** each has the handover report and can download it as a PDF.
7. **Given** one cutoff step fails, **When** the run stops, **Then** the plan shows `failed` with the step that failed, earlier steps are not repeated, and an instance admin or offboarding admin can retry from the failed step.
8. **Given** the successor's account is disabled or no longer exists when the cutoff time arrives, **When** the cutoff runs, **Then** the leaver's account is still disabled on time, nothing is transferred, the plan shows `failed`, and an instance admin or offboarding admin can name another successor and retry.

---

### User Story 3 - Successor previews what is coming (Priority: P2)

From the moment the plan is saved, the successor sees a read-only folder **Handover from Ben** in the root of their Files, on the web, in the desktop and mobile clients and over WebDAV. It shows Ben's files as they are right now, including his deleted files and older versions, so the successor can ask questions while Ben is still around. The successor can share items from the preview with colleagues who will help.

**Why this priority**: Design partners asked for it explicitly so that questions can be asked before the last day. The handover still works without it, which is why it follows the P1 stories.

**Independent Test**: Create a plan, sign in as the successor, and check that the preview folder shows the leaver's current files, deleted files and versions, that nothing in it can be changed, and that it disappears when the plan is cancelled or reaches cutoff.

**Acceptance Scenarios**:

1. **Given** an open plan, **When** the successor opens their Files, **Then** they see **Handover from <leaver name>** containing the leaver's own files, deleted files and file versions as they currently are.
2. **Given** the leaver adds, changes or deletes a file, **When** the successor looks at the preview again, **Then** the change is visible without anyone triggering a copy or sync.
3. **Given** the successor is in the preview, **When** they try to upload, edit, rename, move, restore or delete anything, **Then** the action is refused and the leaver's data is unchanged.
4. **Given** the successor shares a preview item with a colleague's account or a group, **When** the colleague opens it, **Then** they have read-only access, and after cutoff the same colleague has the same access to the transferred item.
5. **Given** a folder is marked personal, **When** the successor or anyone they shared with browses the preview, **Then** neither the folder, its contents, its deleted items nor its versions are visible, and its name does not appear anywhere.
6. **Given** the plan is cancelled or the successor is replaced, **When** the former successor opens their Files, **Then** the preview folder is gone and every share they made from it has ended.
7. **Given** the leaver wrote a note on a folder, **When** the successor opens that folder's sidebar in the preview, **Then** the note is shown.
8. **Given** a user who is not the successor of a plan, **When** they try to reach the preview by any route, **Then** access is refused.

---

### User Story 4 - Leaver keeps personal things personal and leaves notes (Priority: P2)

Ben opens **My offboarding** and sees the date, the successor and a summary of what will be handed over. He marks his *Private* folder and a nested folder as **Personal**, downloads them as one ZIP, and writes short notes on work folders for the successor. Three days before cutoff he is reminded to download his personal folders. At cutoff the personal folders are deleted permanently and are never handed to anyone.

**Why this priority**: Protecting private data was a condition for one design partner and is a data-protection expectation in general, but the core handover works without it.

**Independent Test**: As a leaver with an open plan, mark folders as personal, download the ZIP, add notes, then verify that plan managers and the successor see only a count and a total size, and that after cutoff the personal folders exist nowhere on the instance.

**Acceptance Scenarios**:

1. **Given** an open plan before cutoff has started, **When** the leaver marks or unmarks a folder they own as personal, **Then** the change takes effect immediately, including in the successor's preview.
2. **Given** personal folders exist, **When** a team lead, an offboarding admin, an instance admin or the successor views the plan, **Then** they see the number of personal folders and their total size and never their names, locations or contents.
3. **Given** personal folders exist, **When** the leaver chooses to download them from **My offboarding** before cutoff, **Then** they receive a single ZIP containing all of them.
4. **Given** three days remain before cutoff, **When** the leaver has personal folders, **Then** they receive a reminder to download them.
5. **Given** the cutoff runs, **When** the personal-folders step completes, **Then** every personal folder, including its earlier versions and items previously deleted from it, is gone permanently and is not in any *Deleted files* view.
6. **Given** a personal folder was shared with other people, **When** the leaver marks it, **Then** they are warned that those shares will end at cutoff, and at cutoff they end.
7. **Given** a folder the leaver does not own (received through a share, a team folder or external storage), **When** the leaver tries to mark it personal, **Then** the action is refused.
8. **Given** the plan is cancelled, **When** the leaver looks at their files, **Then** nothing has been deleted and the personal markings and notes are discarded.
9. **Given** someone other than the leaver, **When** they try to mark folders personal, write notes or download the personal ZIP for that leaver, **Then** the action is refused.

---

### User Story 5 - Successor takes over team roles (Priority: P2)

At cutoff the successor joins the groups Ben was a member of and takes over the groups Ben administered, so team folders, shared calendars and approvals that depend on group membership keep working the next morning. Administrative access is never passed on automatically.

**Why this priority**: Needed for "work continues on day one" where access depends on groups, but files and shares already hand over without it.

**Independent Test**: Offboard a test account that is a member of several groups, administers one group and belongs to an administrative group; verify the successor's memberships afterwards and the entries in the report.

**Acceptance Scenarios**:

1. **Given** a plan whose successor was set by an instance admin, an offboarding admin, a delegated user admin or an HR connector, **When** the cutoff completes, **Then** the successor is a member of every non-administrative group the leaver was in and group admin of every non-administrative group the leaver administered.
2. **Given** a plan whose successor was set by a team lead, **When** the cutoff completes, **Then** the successor has been given membership and group-admin assignments only for groups that team lead administers; all other groups the leaver held are listed in the report as waiting for an instance admin or offboarding admin, who can complete them from the plan.
3. **Given** the leaver was a member of an administrative group, **When** the cutoff completes, **Then** the successor has not been added to it and the report lists it for manual handling by an instance admin.
4. **Given** the cutoff has completed, **When** an admin looks at the leaver's disabled account, **Then** it still holds all its memberships and group-admin assignments.

---

### User Story 6 - HR system drives the plan (Priority: P3)

The organisation's HR system sends an event when a termination is approved, with the employee's email, the last working day and the successor's email. A plan appears exactly as if a team lead had created it, labelled *From HR (<product>)*. If HR moves the date the plan moves; if the termination is withdrawn the plan is cancelled. HR learns about every status change through a callback or by polling.

**Why this priority**: It removes re-typing and late notice for organisations with an HR system, but it depends on plans and cutoff existing first and only some organisations will use it.

**Independent Test**: Create a connector, send signed created, updated and cancelled events for test accounts, and verify the plan appears, moves and is cancelled, duplicates are ignored, events that are unsigned or badly signed change nothing, and status changes reach the HR side.

**Acceptance Scenarios**:

1. **Given** a connector and a correctly signed `leaver.created` event whose two email addresses each match exactly one account, **When** the event is received, **Then** it is acknowledged as accepted and a plan is created with the connector as its source.
2. **Given** an HR-driven plan, **When** a correctly signed `leaver.updated` event arrives with a new date or successor, **Then** the plan is updated; **When** a correctly signed `leaver.cancelled` event arrives before cutoff has started, **Then** the plan is cancelled.
3. **Given** an event ID that was already received by the connector, **When** it is delivered again, **Then** it is acknowledged as a duplicate and nothing changes.
4. **Given** an address in an event matches no account, more than one account, or only an address the account holder set themselves without it being confirmed, **When** the event is processed, **Then** no plan is created or changed, the event is stored as `unmatched` and shown in the delivery log, where an instance admin or offboarding admin can resolve it by choosing the accounts.
5. **Given** a connector in Setup, **When** an event arrives without a valid signature, **Then** it is recorded in the delivery log for field mapping, the sender learns nothing about accounts or plans, and no plan is created, changed or cancelled unless an instance admin or offboarding admin applies the recorded event from the delivery log.
6. **Given** a connector in Setup, **When** the first event with a valid signature arrives, **Then** it is processed and the connector becomes Live; from then on any event without a valid signature is rejected as unauthorised and is not recorded as an event.
7. **Given** an event whose timestamp is more than 5 minutes old or more than 5 minutes in the future, **When** it is received, **Then** it is rejected.
8. **Given** a paused or deleted connector, **When** an event arrives, **Then** it is rejected and nothing changes.
9. **Given** a signed event names an instance administrator as the leaver, **When** it is processed, **Then** no plan is created automatically; the event waits in the delivery log for an instance admin to confirm it.
10. **Given** an HR-driven plan changes status, **When** the change happens, **Then** a signed status message is sent to an approved callback address for that connector, and failed deliveries are retried for 24 hours.
11. **Given** an HR system that cannot receive callbacks, **When** it polls for an event with a valid signed request, **Then** it receives the current status and the result of the last callback attempt; a poll without a valid signature receives nothing.

---

### User Story 7 - Administrators configure, supervise and audit (Priority: P3)

Instance admins hand the **Offboarding** administration section to an HR-IT group. Members of that group set whether team leads may start offboarding, the default cutoff time and the out-of-office text; create, pause and delete HR connectors and rotate their secrets; read the delivery log; list plans; and retry failed cutoffs. Every plan change and every cutoff step is in the audit log.

**Why this priority**: Sensible defaults let the earlier stories work without any configuration. Supervision and audit are required for release but are not the first thing to build.

**Independent Test**: Delegate the section to a group, sign in as a member, change each setting, manage a connector, retry a failed plan, and check that each action is in the audit log and that a user outside the group can do none of it.

**Acceptance Scenarios**:

1. **Given** the Offboarding section is delegated to a group, **When** a member of that group opens Administration settings, **Then** they can manage the Offboarding settings and connectors and nothing outside that section.
2. **Given** *Team leads can start offboarding* is switched off, **When** a team lead opens the Accounts page, **Then** they cannot start, edit or cancel plans.
3. **Given** a new connector is created, **When** the creation is confirmed, **Then** its secret is shown once and cannot be displayed again.
4. **Given** a connector's secret is rotated, **When** an event signed with the old secret arrives, **Then** it is rejected, and the connector stays Live.
5. **Given** a plan in `failed`, **When** an instance admin or offboarding admin retries it from the settings page or the command line, **Then** the cutoff resumes at the failed step.
6. **Given** any plan is created, updated or cancelled, any cutoff step completes or fails, or any connector is created, paused, deleted, changes state or has its secret rotated, **When** the audit log is read, **Then** there is an entry naming the actor or connector.

---

### Edge Cases

- **Nobody to hand over to**: the successor is disabled or deleted before cutoff. Plan managers are warned as soon as this happens; if it is not fixed by cutoff, the account is still disabled on time and the rest waits for an admin (User Story 2, scenario 8).
- **Chained plans**: a person with an open plan as leaver cannot be named successor of another plan. If a plan is started for someone who is currently a successor elsewhere, the managers of those other plans are told to pick someone else.
- **Successor out of space**: the leaver's files do not fit in the successor's quota. The file-transfer step fails without moving anything, the plan shows why, and an admin can retry after making room.
- **Immediate cutoff**: the leaver gets no handover period, so no chance to mark or download personal folders, and the successor gets no preview. The person creating the plan is told this before confirming.
- **Folder marked personal after it was already seen**: the successor may have seen or shared a folder before the leaver marked it. From the moment of marking it disappears from the preview and from shares made from the preview; what was already seen cannot be undone.
- **Folders nested in personal folders**: marking a parent covers everything inside it. Content that only appears inside a personal folder but belongs to someone else (a received share moved there) is never deleted at its origin; only the leaver's access to it ends.
- **Shares of things the leaver did not own**: if the leaver re-shared an item they had only received, the re-share continues only if the underlying incoming share reaches the successor; otherwise it ends and its recipients' access is listed in the report.
- **Content that cannot be previewed or moved**: end-to-end encrypted folders cannot be read by the successor; external storage and team folders are not the leaver's own files and are not transferred. The report lists anything that was skipped.
- **Leaver is an administrator**: only an instance admin can offboard an instance admin; the last enabled instance admin cannot be offboarded; administrative group membership is never handed over.
- **Plan manager loses authority**: a team lead who no longer administers the leaver's group can no longer see or change the plan; the plan itself continues.
- **Leaver or successor deleted during the handover period**: a plan whose leaver account is deleted is cancelled automatically; a deleted successor is handled like a disabled one.
- **Conflicting sources**: an HR `leaver.created` event for a leaver who already has a manual plan updates that plan and makes it HR-driven; `leaver.updated` and `leaver.cancelled` only affect plans driven by the same connector; events for a plan whose cutoff has started are recorded and refused.
- **HR event with missing or invalid data**: an unknown type, an invalid date or a missing successor on `leaver.created` leaves the event in the delivery log for an admin to resolve; no plan is guessed.
- **Callback destination not approved**: a status callback whose address is not on the connector's approved list is not sent; the default callback address is used instead and the delivery log records the refusal.
- **Cutoff run interrupted or started twice**: a plan is never executed by two runs at once, and a step that already completed is not repeated.
- **Cutoff time changes after reminders went out**: moving the date re-schedules the three-day reminder.

## Requirements *(mandatory)*

### Functional Requirements

#### Plans

- **FR-001**: A plan MUST record the leaver, the successor, the last working day, the cutoff time, a status (`scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed`), its source (manual or a named HR connector), who created it, who last set the successor, and the progress of the cutoff steps.
- **FR-002**: The cutoff time MUST default to the configured default time (18:00 unless changed) on the last working day, in the instance's time zone.
- **FR-003**: There MUST be at most one open plan per leaver. Starting a plan for a leaver who already has an open one MUST update that plan, subject to the same permission checks as an edit.
- **FR-004**: The handover period MUST start when the plan is saved and end at cutoff. A plan whose last working day is today or in the past MUST go to cutoff immediately; in the user interface this MUST require an explicit confirmation that states the consequences.
- **FR-005**: Successor, last working day and cutoff time MUST be changeable, and the plan cancellable, until cutoff starts and not afterwards. The only exception is naming a new successor while retrying a plan that failed because its successor was unavailable (FR-027).
- **FR-006**: The successor MUST be an enabled account other than the leaver and MUST NOT have an open plan as a leaver. The successor does not need to accept and MUST be notified when named and when replaced.
- **FR-007**: The leaver MUST be notified in the app and by email when a plan is created or changed, including any message the plan manager wrote, and MUST be able to see the plan under **My offboarding** in their personal settings.
- **FR-008**: When a plan is cancelled or its successor is replaced, every access the plan gave the former successor, and every share made from the preview, MUST end at once.

#### Who may do what

- **FR-009**: Permission to start, edit or cancel a plan MUST follow the existing rule for disabling that person's account: instance admins for anyone; offboarding admins and delegated user admins for any leaver who is not an instance admin; team leads for members of groups they administer who are neither instance admins nor delegated admins, and only while *Team leads can start offboarding* is on. Nobody may start a plan for themselves, and the last enabled instance admin cannot be offboarded.
- **FR-010**: Every permission check MUST be made at the moment of each action, before the action has any effect, and MUST NOT depend on what the user interface shows or hides. Starting, editing and cancelling a plan MUST require the same recent re-confirmation of identity that disabling an account requires.
- **FR-011**: A plan MUST be visible only to its leaver, its successor, its creator, team leads who currently administer a group of the leaver, offboarding admins and instance admins. To everyone else the plan MUST be indistinguishable from one that does not exist.
- **FR-012**: Only the leaver may mark folders personal, write notes or download the personal ZIP. Only the successor, and people the successor shared preview items with, may see the preview. Only instance admins and offboarding admins may manage HR connectors, read the delivery log, resolve held events or retry a failed cutoff.
- **FR-013**: The successor picker MUST offer every enabled account, with the acting person first as *Me*, and MUST show no more about an account than its display name and what is needed to tell accounts apart.

#### Handover preview

- **FR-014**: While a plan is open, the successor MUST see a folder **Handover from <leaver name>** in the root of their Files in every place Files are reachable (web, desktop and mobile clients, WebDAV).
- **FR-015**: The preview MUST show the current state of the files the leaver owns, their deleted files and their older file versions, without a copy or a scheduled sync. It MUST NOT show anything else from the leaver's account: not items shared with the leaver, not app data, settings or credentials.
- **FR-016**: The preview MUST be strictly read-only for the successor and for anyone they share with: no adding, changing, renaming, moving, restoring or deleting.
- **FR-017**: The successor MUST be able to share items from the preview with accounts and groups on the same instance, read-only. Sharing from the preview by public link, email or federation MUST NOT be possible. At cutoff these shares MUST continue on the transferred items for the same people.
- **FR-018**: Folders marked personal, everything inside them, items previously deleted from them and their versions MUST be absent from the preview and from shares made from the preview from the moment of marking, without revealing their names or that they exist at a particular place.
- **FR-019**: The leaver's notes MUST be shown in the Files sidebar of the matching folder in the preview. Notes are plain text of limited length and MUST be displayed as text only.
- **FR-020**: The preview MUST disappear when cutoff completes the file transfer, when the plan is cancelled, or when the successor is replaced.

#### Personal folders

- **FR-021**: Until cutoff starts, the leaver MUST be able to mark and unmark as personal any folder they own in their Files. Folders they do not own (received shares, team folders, external storage) MUST NOT be markable.
- **FR-022**: Personal folders MUST NOT be handed over. At cutoff they MUST be deleted permanently together with their versions and any items previously deleted from them, without passing through *Deleted files*. Deletion MUST only ever remove the leaver's own data; content that belongs to others is left intact at its origin.
- **FR-023**: Plan managers and the successor MUST see the number and total size of personal folders on the plan and in the report, and MUST never see their names, locations or contents, in any view, notification, report, log or callback.
- **FR-024**: The leaver MUST be able to download all personal folders as one ZIP from **My offboarding** at any time before cutoff starts, and MUST receive a reminder 3 days before cutoff if they have personal folders.
- **FR-025**: The leaver MUST be warned when marking a folder that is shared with others that those shares end at cutoff.

#### Cutoff

- **FR-026**: Cutoff MUST start automatically within 5 minutes of the cutoff time without any person being signed in, and MUST run the following steps in this order, recording the outcome of each on the plan:
  1. **Disable** the leaver's account; revoke all sessions, app passwords and remembered logins; trigger remote wipe for devices registered for it.
  2. **Delete personal folders** (FR-022).
  3. **Transfer files**: move everything else the leaver owns in Files to the successor under *Handover from <leaver> (<date>)*.
  4. **Transfer shares**: every share the leaver made (user, group, email, federated, public link) continues as a share by the successor with the same recipients, link addresses, permissions, passwords and expiry dates.
  5. **Incoming shares**: shares the leaver received from members of the leaver's own groups move to the successor with the same permissions, never more, and the sharer is told and can withdraw the share; for every other incoming share the sharer receives a *Re-share with successor* notification that re-shares with the leaver's permissions in one action.
  6. **Role handover** (FR-029 to FR-032).
  7. **Out of office**: set an out-of-office period on the leaver's account from cutoff with no end date, naming the successor as replacement and using the configured message template.
  8. **Handover report** (FR-033, FR-034).
- **FR-027**: A failed step MUST stop the run and set the plan to `failed`, showing the step and reason. An instance admin or offboarding admin MUST be able to retry; a retry MUST continue from the failed step and MUST NOT repeat completed steps. If the successor is not an enabled account when cutoff starts, step 1 MUST still run on time and the run MUST then stop as `failed`; the admin retrying MUST be able to name a new successor.
- **FR-028**: A plan MUST never be executed by more than one run at a time, and its status MUST move to `executing` when cutoff starts and to `completed` when the last step succeeds.

#### Role handover

- **FR-029**: At cutoff the successor MUST be added to the groups the leaver was a member of and MUST take over the leaver's group-admin assignments, within the limits of FR-030 and FR-031.
- **FR-030**: Administrative groups (the instance administrators' group and any group holding delegated administration rights) MUST NOT be handed over. The report MUST list them so that instance admins can decide manually.
- **FR-031**: A handover MUST NOT give the successor any group membership or group-admin assignment that the person who last set the successor could not have granted themselves. For a successor set by a team lead, only groups that team lead administers are handed over automatically; the remaining groups MUST be listed on the plan and in the report as pending, and an instance admin or offboarding admin MUST be able to complete them in one action.
- **FR-032**: The leaver MUST keep their memberships and group-admin assignments while disabled.

#### Handover report

- **FR-033**: When cutoff completes, the plan creator and the successor MUST receive a report in the app and by email, downloadable as PDF. For HR-driven plans, which have no creating person, the report goes to the successor and is available to offboarding admins and instance admins.
- **FR-034**: The report MUST state: files moved (count and size); shares continued; incoming shares moved and incoming shares left to their sharers; groups and group-admin assignments handed over, pending or withheld; whether the leaver was an instance admin; personal folders deleted (count and size only); anything skipped; and any step that needed a retry.

#### HR connector: events

- **FR-035**: An HR system MUST be able to deliver events to a connector-specific address without a Nextcloud sign-in. An event carries an event ID, a type (`leaver.created`, `leaver.updated`, `leaver.cancelled`), the employee's email, the last working day, the successor's email and optionally a callback address.
- **FR-036**: An event ID a connector has already received MUST be acknowledged as a duplicate and otherwise ignored. Duplicate detection MUST last at least as long as the plan it belongs to is open and at least 30 days.
- **FR-037**: Leaver and successor MUST be found by primary email address among all accounts. An address counts only if it is managed by an administrator or the organisation's directory, or has been confirmed by its owner. If an address matches no account, more than one, or only unconfirmed self-set addresses, the event MUST be stored as `unmatched`, MUST change nothing, and MUST be shown in the delivery log, where an instance admin or offboarding admin can resolve it by choosing the accounts.
- **FR-038**: Plans created from events MUST behave exactly like manual plans, including immediate cutoff for a last working day of today or earlier (FR-004), with the connector treated as acting with offboarding-admin authority and with the following limit: an event naming an instance admin as leaver MUST be held in the delivery log until an instance admin confirms it.
- **FR-039**: An accepted event MUST be acknowledged as accepted with a reference HR can use to follow it (the plan ID once a plan exists); a duplicate MUST be acknowledged as such. Acknowledgements MUST NOT reveal whether an email address belongs to an account.

#### HR connector: authentication

- **FR-040**: Every event and every polling request MUST carry a timestamp and a signature computed with the connector's secret over the timestamp and the full request (for polling, including which event is asked for), so that a captured signature cannot be reused for a different request or at a later time. Requests whose timestamp is more than 5 minutes old or more than 5 minutes ahead MUST be rejected.
- **FR-041**: Only requests with a valid signature may create, change or cancel plans, read event or plan status, or cause callbacks to be sent. This holds in every connector state.
- **FR-042**: A new connector MUST start in **Setup**. In Setup, events without a valid signature MUST be accepted only for recording: the payload is stored and shown in the delivery log, with an indication of how its fields map and whether the addresses would match, so HR admins can build and test their integration before the secret is entered on the HR side. Such events MUST NOT create, change or cancel plans, MUST NOT trigger callbacks, and their per-event callback address MUST be ignored. An instance admin or offboarding admin MAY apply a recorded Setup event from the delivery log, which then proceeds as if that admin had created the plan, so a pilot leaver can go through end to end.
- **FR-043**: Recording of unsigned events in Setup MUST be limited in number, size and rate, and MUST stop automatically 14 days after the connector was created or when the connector becomes Live, whichever comes first.
- **FR-044**: The first event with a valid signature MUST move the connector to **Live**. A Live connector MUST reject every request without a valid signature as unauthorised, MUST NOT record it as an event, and MUST never return to Setup.
- **FR-045**: Repeated requests with invalid signatures MUST be slowed down, and the connector address MUST contain an identifier that cannot be guessed or enumerated.

#### HR connector: lifecycle

- **FR-046**: Instance admins and offboarding admins MUST be able to create connectors in **Administration settings → Offboarding → HR connectors** with a name, the HR product (for field-mapping presets), a field mapping, a default callback address and a list of approved callback destinations. The secret MUST be generated by the system, shown once at creation and never retrievable afterwards.
- **FR-047**: Connectors MUST be pausable and deletable; a paused or deleted connector MUST reject all events and polls. Rotating the secret MUST keep the connector Live, show the new secret once and invalidate the old secret immediately.
- **FR-048**: The settings page MUST show each connector's state (Setup, Live, Paused), its event address, a *Send test event* action that never creates or changes a plan, and a delivery log with the last 500 events per connector: payload, signature result, status and last callback result.

#### HR connector: status callbacks and polling

- **FR-049**: On every status change of an HR-driven plan, a status message (event ID, plan ID, status, step, message) MUST be sent to the callback address of the signed event if it has one and that address is an approved destination for the connector, otherwise to the connector's default callback address. The message MUST be signed with the connector's secret so the HR system can verify its origin, and MUST NOT contain personal-folder details or file names.
- **FR-050**: Callbacks MUST only ever be sent to destinations an instance admin or offboarding admin approved for that connector. Destinations on the organisation's internal network MUST be reachable only when explicitly approved for that connector. A redirect MUST be followed only if it leads to an approved destination. No other party, including the HR system through event content, may cause the instance to contact an arbitrary address.
- **FR-051**: Failed callbacks MUST be retried for 24 hours after 1, 5, 15 and 60 minutes and then hourly.
- **FR-052**: An HR system MUST be able to poll the status of an event it sent, using a signed request (FR-040) in every connector state. The answer contains the callback payload plus the last callback attempt (time, result code and at most the first 2 KB of the response). A connector MUST only be able to read events it received itself.

#### Configuration, administration and traceability

- **FR-053**: The feature MUST be active by default and MUST provide an **Offboarding** administration section that instance admins can delegate to a group.
- **FR-054**: The section MUST offer: *Team leads can start offboarding* (default on), *Default cutoff time* (default 18:00) and *Out-of-office message template* (default "<name> has left <organisation>. Please contact <successor>.").
- **FR-055**: Server administrators MUST be able to list plans, retry a failed plan and list connectors from the command line.
- **FR-056**: The admin audit log MUST record: plan created, updated and cancelled with the acting person or connector; cutoff started and each step completed or failed; held or unmatched events resolved and by whom; connector created, paused, deleted, secret rotated and state changed. Secrets and personal-folder names MUST never appear in logs.
- **FR-057**: Activity entries MUST be created for the leaver (plan created, plan changed) and for the successor (named as successor, cutoff completed).
- **FR-058**: Other apps MUST be able to react to: plan created, plan updated, plan cancelled, cutoff started and cutoff completed, each identifying the plan, the leaver and the successor.
- **FR-059**: Where telemetry is opted in, the feature MUST report: plans per month, share of plans from HR, median days between plan creation and cutoff, cutoff failure rate per step, and share of successors who opened the preview.

#### Unchanged behaviour

- **FR-060**: Offboarding MUST NOT delete accounts, and MUST NOT change the behaviour of the existing command-line ownership transfer or of the personal *Transfer ownership* setting.

### Key Entities *(include if feature involves data)*

- **Offboarding plan**: the agreed handover for one leaver. Holds leaver, successor, last working day, cutoff time, status, source, creator, who last set the successor, progress through the cutoff steps and the outcome of each step. At most one open plan per leaver.
- **Personal folder marking**: a leaver's declaration that one of their own folders is private. Belongs to a plan; refers to a folder; known by name only to the leaver.
- **Handover note**: a short plain-text note by the leaver on one of their folders, for the successor. Belongs to a plan.
- **Handover report**: the record of what a completed cutoff did, in counts and sizes, for the plan creator, the successor and administrators.
- **HR connector**: a configured link to one HR system. Holds name, HR product, field mapping, secret (never readable after creation), state (Setup, Live, Paused), default callback address, approved callback destinations and who created it.
- **HR event**: one message received by a connector. Holds the event ID, the received payload, whether its signature was valid, its processing status (received, processed, unmatched, duplicate, held for confirmation, recorded only), the plan it led to, its callback address and the last callback attempt.
- **Pending role handover**: a group membership or group-admin assignment of the leaver that was not handed over automatically and waits for an administrator's decision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can start an offboarding plan for a team member in under 2 minutes without help from IT.
- **SC-002**: In 99% of plans the leaver's account is disabled within 10 minutes of the cutoff time.
- **SC-003**: After a completed cutoff, 100% of the leaver's non-personal files and 100% of the shares they made are available under the successor; public links opened the next morning still work without any new link being sent out.
- **SC-004**: After a completed cutoff, no personal folder content can be found anywhere on the instance, and at no point did any person other than the leaver see the name or contents of a folder while it was marked personal.
- **SC-005**: At least 95% of cutoffs complete without an administrator having to step in; every failed cutoff can be resumed without repeating completed steps.
- **SC-006**: Support tickets about leavers (lost files, broken links, successor cannot see anything, disabled account still syncing) fall by at least 50% among organisations using the feature, within two quarters of release.
- **SC-007**: The share of ownership transfers that have to be run a second time drops from one in five to below one in twenty among organisations using the feature.
- **SC-008**: For organisations with an HR connector, at least 90% of plans are created without anyone re-typing data, and a plan exists within 10 minutes of the HR system sending the event.
- **SC-009**: No request without a valid signature ever results in a plan being created, changed or cancelled, an account being disabled, files being moved, or information about accounts or plans being returned.
- **SC-010**: No handover ever gives a successor administrative access, or a group role that the person who named them could not have granted.
- **SC-011**: Every plan change and every cutoff step can be found in the audit log and attributed to a person or connector.
- **SC-012**: At least 60% of successors open the handover preview before cutoff.

## Assumptions

### Resolved open questions from the PRD

- **Time zone**: the cutoff time follows the instance's time zone. Following the leaver's own time zone is left for a later release.
- **Handover checklist templates per group**: out of scope for this release.
- **Report to the leaver's private email address**: not sent. The report describes organisational data and goes only to the plan creator, the successor and administrators.
- **Naming**: the role is called "Successor".

### Decisions that tighten the PRD

Each of these replaces a PRD statement that would otherwise have let someone gain access they are not meant to have. Each keeps the business need the PRD gives for it.

- **Unsigned events in Setup are recorded, not acted on** (PRD FR-26, FR-22). As written, anyone who can reach the instance and guess a connector number could disable any account immediately and have its files and groups handed to an account of their choice, for as long as a connector sits in Setup. Field mapping with a real payload still works because unsigned payloads are stored and shown; the end-to-end pilot still works through signed events or through an administrator applying a recorded event (FR-042 to FR-044).
- **Polling always needs a valid signature** (PRD FR-31), for the same reason: otherwise event contents and callback responses are readable by anyone during Setup.
- **The signature covers the timestamp and the whole request** (PRD FR-24). A signature over the body alone leaves the timestamp unprotected and, for polling, is identical for every request, so one captured signature would work forever (FR-040).
- **Callbacks go only to approved destinations** (PRD §9.5, FR-29). Sending callbacks to any address named in an event, with internal addresses allowed and redirects followed, and then returning the response through polling, would let a sender read services inside the organisation's network. On-premises HR systems remain supported by approving their address on the connector (FR-049, FR-050).
- **Role handover is bounded by the authority of whoever named the successor, and never includes administrative groups** (PRD FR-15, FR-16). Otherwise a team lead could name themselves successor and receive membership and group-admin rights in groups they do not administer, and groups with delegated administration rights would be passed on like ordinary groups. Groups outside the limit are listed for an administrator, who completes them in one action (FR-030, FR-031).
- **Offboarding admins and HR connectors cannot offboard instance admins on their own** (PRD §5 "manage all plans"). This matches the existing rule for disabling accounts, which the PRD names as the model (FR-009, FR-038).
- **Email matching only trusts confirmed or centrally managed addresses** (PRD FR-21). Where people can change their own address, someone could otherwise claim the address HR uses for a successor and receive the leaver's files (FR-037).
- **Sharing from the preview is limited to read-only shares with accounts and groups on the instance** (PRD FR-8, which speaks of "colleagues"), and those shares end if the plan is cancelled or the successor is replaced (FR-008, FR-017).
- **The preview shows only the leaver's own files, deleted files and versions** (PRD §9.2), not everything stored for the account, and excludes personal folders including their deleted items and versions (FR-015, FR-018).
- **Only folders the leaver owns can be marked personal**, so permanent deletion can never destroy other people's data (FR-021, FR-022).

### Known limitations kept as the PRD describes them

- The preview opens as soon as the plan is saved, so the successor may see private folders before the leaver has marked them. With immediate cutoff the leaver has no opportunity to mark anything. Plan managers should be advised to give leavers notice where they can.
- Incoming shares from members of the leaver's own groups move to the successor without the sharer's prior consent. On instances where everyone is in one common group this covers most incoming shares. The sharer is told and can withdraw.
- A team lead who names themselves successor receives the leaver's files. This is intended; team leads can already take over an account in their group by other means.

### Other assumptions

- `scheduled` is the status of a plan that is saved but whose handover period is not running (waiting for immediate cutoff to begin); `in_handover` is the status during the handover period.
- "Files the leaver owns" means the contents of their own Files. External storage, team folders and items shared with them are not transferred as files.
- The transferred files count against the successor's storage quota.
- Notifications, email delivery, out-of-office replies, remote wipe, activity and audit logging are existing capabilities of the platform and are reused. Out-of-office replies depend on the organisation's mail setup honouring them.
- Deleting accounts, handing over groupware data (mail, calendar, contacts, boards, chat), rehiring flows and multi-step approval of plans are out of scope.
- The feature targets Nextcloud 36 and is developed as a bundled app of the server.
