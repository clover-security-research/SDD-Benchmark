# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Offboarding and Handover (Draft v0.7, 3 December 2026) — a planned, visible workflow for people leaving an organisation: an offboarding plan with a successor and a last working day, a handover preview for the successor, personal folders for the leaver, an automatic cutoff that disables the account and hands over files, shares and team roles, a handover report, and an HR connector that lets an HR system drive plans."

## Overview

When someone leaves an organisation, their account is handled by hand today: an administrator transfers files from the command line, colleagues are asked by email which shares still matter, the account is disabled too late or too early, and external partners find broken links.

Offboarding and Handover replaces this with a plan. A team lead, an administrator or the HR system starts an **offboarding plan** for a **leaver**, names a **successor** and sets the **last working day**. During the **handover period** the successor can look at what is coming and the leaver can set aside what is **personal**. At **cutoff** the account is disabled, files, shares and team roles pass to the successor, an out-of-office reply is switched on and a **handover report** is sent.

The feature gives people access to another person's data and roles and exposes an entry point for an external system. The requirements below therefore state, next to each capability, who may use it and what it must never do. Where this specification is deliberately stricter than the PRD, the difference is listed under *Assumptions → Decisions that differ from the PRD*.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start and manage an offboarding plan (Priority: P1)

Ana is the team lead of *Sales-North*. Ben, a member of her team, is leaving on 15 February. Ana opens Accounts, selects Ben, chooses **Start offboarding**, picks the last working day and a successor (any enabled account; she is offered herself first as *Me*), and can add a message for Ben. Ben is notified in the app and by email and sees the plan under **My offboarding** in his personal settings. The successor is notified that they have been named. Until cutoff starts, Ana can change the successor, the date or the cutoff time, or cancel the plan.

**Why this priority**: The plan is the object everything else hangs off. Without it there is no handover period, no cutoff and nothing for HR to drive.

**Independent Test**: As a team lead, start a plan for a member of an administered group, check that leaver and successor are notified and can see it, change the date, then cancel it and confirm nothing happened to the leaver's account.

**Acceptance Scenarios**:

1. **Given** Ana administers a group Ben belongs to, **When** she starts a plan with a future last working day and a successor, **Then** a plan exists with status "in handover", a cutoff time of 18:00 instance time on that day, source "manual" and Ana as creator, and Ben and the successor are notified.
2. **Given** Ana does not administer any group Carla belongs to, **When** she tries to start, view, change or cancel a plan for Carla, **Then** the request is refused and Carla's account and any existing plan are unchanged.
3. **Given** the leaver is an instance administrator, **When** anyone who is not an instance administrator tries to start or change a plan for them, **Then** the request is refused.
4. **Given** an open plan exists for Ben, **When** an authorised person starts another plan for Ben, **Then** the open plan is updated instead of a second one being created, and the leaver, the plan's creator and the previous and new successor are notified of what changed.
5. **Given** a plan whose cutoff has not started, **When** an authorised person cancels it, **Then** the plan is "cancelled", the leaver's account, files, shares and roles are untouched, and everything the successor could see or had shared because of the plan is withdrawn.
6. **Given** a plan whose cutoff has started, **When** anyone tries to change or cancel it, **Then** the request is refused.
7. **Given** someone picks the leaver, a disabled account or a non-existent account as successor, **When** they save, **Then** the plan is not saved and they are told why.
8. **Given** the setting *Team leads can start offboarding* is off, **When** a team lead who is not an administrator tries to start a plan, **Then** the option is not offered and the request is refused.
9. **Given** any signed-in person, **When** they try to start a plan for themselves, **Then** the request is refused.

---

### User Story 2 - Cutoff hands the account over (Priority: P1)

On the last working day at the cutoff time, the system runs the cutoff on its own. Ben can no longer sign in and his devices are signed out. His files are in the successor's Files under *Handover from Ben (2027-02-15)*. The shares Ben made, including public links, keep working under the successor. An out-of-office reply names the successor. The plan shows which step it has reached; if a step fails the run stops and an administrator can retry from that step.

**Why this priority**: This is the outcome the organisation needs: nothing is lost and work continues on day one. Stories 1 and 2 together are the minimum viable feature.

**Independent Test**: Create a plan with a cutoff a few minutes ahead for an account that owns files, a public link and a share with a colleague; after cutoff check the account is disabled, sessions are gone, files are with the successor, the link and the colleague's access still work, and the plan is "completed".

**Acceptance Scenarios**:

1. **Given** a plan whose cutoff time has passed, **When** the cutoff runs, **Then** the steps run in this order and each is recorded on the plan: disable and sign out; delete personal folders; transfer files; transfer shares the leaver made; handle shares the leaver received; role handover; out of office; handover report.
2. **Given** the cutoff completed, **When** Ben tries to sign in, use an existing session, an app password or a remembered login, **Then** access is refused, and devices registered for remote wipe have been told to wipe.
3. **Given** Ben had a public link, a share with a user, a group, an email recipient and a federated recipient, **When** the cutoff completed, **Then** each recipient reaches the same item through the same link or share, with the same permissions, password protection and expiry as before, now shared by the successor.
4. **Given** a step fails, **When** the run stops, **Then** the plan is "failed" with the failing step recorded, administrators are told, later steps have not run, and a retry by an instance or offboarding administrator continues from the failed step without repeating or duplicating completed steps.
5. **Given** a plan is saved with a last working day of today or earlier, **When** it is saved, **Then** the cutoff starts immediately.
6. **Given** the cutoff is due but the successor has been disabled or deleted, or the leaver's account no longer exists, **When** the cutoff would start, **Then** it does not start, the leaver's account is not disabled by the plan, and the plan's creator and the offboarding administrators are asked to fix the plan.
7. **Given** a manual plan whose creator no longer has the right to offboard this leaver (role removed or account disabled), **When** the cutoff is due, **Then** it does not start until an instance or offboarding administrator confirms the plan.
8. **Given** the cutoff completed, **When** an administrator looks at the leaver's account, **Then** the account is disabled, not deleted, and still has its group memberships.

---

### User Story 3 - Leaver keeps personal things personal (Priority: P1)

Ben opens **My offboarding**, sees the date, the successor and a summary of what will be handed over. He marks his folder *Private* and the nested folder *Projects/2019 personal review* as **Personal**, and downloads all personal folders as one ZIP. Three days before cutoff he gets a reminder. At cutoff the personal folders are deleted for good and never reach the successor. Nobody else ever learns their names or contents.

**Why this priority**: Without this, the feature hands private data (payslips, medical notes, photos) to a colleague. Design partners and data-protection officers treat this as a precondition for switching the feature on.

**Independent Test**: As a leaver, mark two folders personal, confirm the successor and team lead see only a count and a total size, download the ZIP, run the cutoff and confirm the folders are in neither the successor's files nor any trash or version history.

**Acceptance Scenarios**:

1. **Given** an open plan, **When** the leaver marks or unmarks a folder they own, **Then** the marking takes effect immediately and can be changed until cutoff starts.
2. **Given** personal folders exist, **When** a team lead, an offboarding administrator, an instance administrator or the successor views the plan, the preview, the report, the activity stream or the audit log, **Then** they can learn the number and total size of personal folders and nothing else about them.
3. **Given** personal folders exist, **When** the cutoff runs, **Then** they and everything in them are permanently deleted, with nothing left in deleted files or version history, and are not transferred.
4. **Given** an open plan, **When** the leaver requests the personal ZIP before cutoff, **Then** they receive one archive of all personal folders; nobody else can request it.
5. **Given** the leaver tries to mark something they do not own (an item shared with them, a team folder, external storage), **When** they save, **Then** the marking is refused.
6. **Given** a plan was just created with a future last working day, **When** the leaver has not yet confirmed their personal folders and the head-start period (default 24 hours) has not passed, **Then** the successor does not yet see the leaver's files.
7. **Given** a personal folder contains items the leaver shared with others, **When** the leaver marks it, **Then** they are warned that those shares end at cutoff.

---

### User Story 4 - Successor previews the handover (Priority: P2)

Once the handover period is under way, the successor sees a folder **Handover from Ben** in the root of their Files, on the web and in the desktop and mobile clients. It shows Ben's files as they are right now, plus his deleted files and older versions, so the successor can ask questions while Ben is still there. The successor cannot change anything in it. They can share items from it with colleagues who help with the handover. Ben's notes show next to the matching folders. At cutoff the preview is replaced by the transferred files.

**Why this priority**: It makes the handover period useful, but the organisation's core need (stories 1–3) is met without it.

**Independent Test**: As a successor of an open plan, open the preview, confirm a file the leaver just edited or deleted is visible, confirm editing and deleting are refused, share a folder with a colleague, then confirm the preview disappears when the plan is cancelled.

**Acceptance Scenarios**:

1. **Given** an open plan whose preview has begun, **When** the successor opens their Files through any client, **Then** they see *Handover from <leaver name>* with the leaver's current files, deleted files and earlier versions.
2. **Given** the preview, **When** the successor tries to edit, rename, move, delete, restore or upload anything in it, **Then** the action is refused.
3. **Given** the preview, **When** anyone other than the current successor (including the team lead and administrators who are not the successor) looks for it, **Then** they have no access through it.
4. **Given** the preview, **When** the successor looks for personal folders, their deleted items or versions, items other people shared with the leaver, or any account data that is not files, deleted files or versions, **Then** none of it is visible.
5. **Given** the preview, **When** the successor shares an item with another account on the instance, **Then** that account gets read-only access; public links, email shares and federated shares cannot be created from the preview.
6. **Given** shares made from the preview, **When** the cutoff completes, **Then** the same people have the same access to the transferred item.
7. **Given** shares made from the preview, **When** the plan is cancelled or the successor is replaced, **Then** the preview and every share made from it end at once for the former successor and their recipients.
8. **Given** the leaver wrote a note on a folder, **When** the successor opens that folder's details in the preview, **Then** the note is shown as plain text.

---

### User Story 5 - Team roles and incoming shares pass on (Priority: P2)

At cutoff the successor joins the groups Ben was in and takes over the groups Ben administered, so group folders, shared calendars and approvals keep working. Items colleagues from Ben's teams had shared with him are now shared with the successor; other people who had shared something with Ben are asked whether to re-share it with the successor and can do so in one click.

**Why this priority**: Needed for "work continues on day one" in team-based organisations, but files and shares are already safe without it.

**Independent Test**: Offboard an account that is a member of two groups, administers one, and has received one share from a team-mate and one from an unrelated person; check memberships, the group-admin assignment, both incoming shares and the notifications afterwards.

**Acceptance Scenarios**:

1. **Given** a plan created or confirmed by an instance administrator, **When** role handover runs, **Then** the successor is a member of every group the leaver was in and holds every group-admin assignment the leaver held, except groups that carry administrative rights.
2. **Given** the leaver is in the administrators group or in a group that has been given delegated administration rights, **When** role handover runs, **Then** the successor is not added to it and the report lists it for an instance administrator to decide.
3. **Given** a plan created by a team lead, **When** role handover runs, **Then** the successor receives only memberships and group-admin assignments for groups that team lead administers; the others are listed in the report for an administrator to decide.
4. **Given** role handover ran, **When** someone looks at the leaver's disabled account, **Then** its memberships and group-admin assignments are unchanged.
5. **Given** a person shared an item directly with the leaver and that person and the leaver are members of a group that was handed over to the successor, **When** the cutoff runs, **Then** the successor has that share with the same permissions (never more), and the sharer is told and can undo it in one click.
6. **Given** any other share received by the leaver, **When** the cutoff runs, **Then** it is not passed on, and the sharer receives a *Re-share with successor* notification that creates the share in one click.

---

### User Story 6 - HR system drives the plan (Priority: P2)

An offboarding administrator creates an **HR connector**, receives its secret once, and gives the event address and secret to the HR team. When a termination is approved, the HR system sends a "leaver created" event with the employee's email, the last working day and the successor's email. A plan appears, labelled *From HR (<product>)*, and behaves like a manual plan. A later "leaver updated" event moves it; "leaver cancelled" cancels it. The HR system learns of every status change through a callback or by polling.

**Why this priority**: The main ask of the largest design partner and what removes re-typing, but only for organisations with an HR system; the manual flow stands on its own.

**Independent Test**: Create a connector, send signed created, updated and cancelled events for a test account and confirm the plan follows; send unsigned, wrongly signed, stale and duplicate events and confirm none of them changes anything.

**Acceptance Scenarios**:

1. **Given** a connector that is Live, **When** a correctly signed, fresh "leaver created" event arrives whose two addresses each match exactly one eligible account, **Then** it is accepted, a plan is created with the connector as source and creator, and the plan follows all rules of manual plans.
2. **Given** a Live connector, **When** an event arrives with no signature, a wrong signature, or a timestamp more than 5 minutes old or in the future, **Then** it is rejected as unauthorised and nothing changes.
3. **Given** an event ID that has already been handled for this connector, **When** it arrives again, **Then** it is acknowledged as a duplicate and nothing changes.
4. **Given** a connector in Setup, **When** an unsigned event arrives, **Then** it is recorded in the delivery log with a preview of what it would do, and no plan is created, changed or cancelled and no account is touched.
5. **Given** a connector in Setup, **When** an instance or offboarding administrator chooses to apply a recorded event, or a correctly signed event arrives, **Then** it is processed normally, and the first correctly signed event moves the connector to Live.
6. **Given** an event whose leaver or successor address matches no account, more than one account, or only an address the account holder set themselves without verification, **When** it is processed, **Then** it is stored as "unmatched", shown in the delivery log and reported back to HR, and no plan changes.
7. **Given** an event whose leaver is an instance administrator, **When** it is processed, **Then** no plan takes effect until an instance administrator confirms it.
8. **Given** a paused or deleted connector, or an unknown connector address, **When** any event or poll arrives, **Then** it is refused, with the same answer in each case.
9. **Given** a plan created by a connector, **When** its status changes, **Then** the HR system receives the event ID, plan ID, status, step and a message at an approved callback destination, and failed deliveries are retried for 24 hours.
10. **Given** an event carries a callback address that is not among the destinations an administrator approved for the connector, **When** a status change is reported, **Then** that address is never contacted, the connector's default destination is used instead, and the delivery log records it.
11. **Given** an HR system that cannot receive callbacks, **When** it polls for an event of its own connector with valid proof of the secret, **Then** it receives the current status and the outcome of the last callback attempt; without valid proof it receives nothing.

---

### User Story 7 - Handover report and traceability (Priority: P3)

After cutoff, the plan's creator and the successor receive the handover report in the app and by email and can download it as a PDF. Administrators find every plan, change, cutoff step and connector change in the audit log, can list plans and connectors and retry failed cutoffs (also from the server command line), and configure the feature in **Administration settings → Offboarding**, which can be delegated to a group such as HR-IT.

**Why this priority**: Makes the outcome verifiable and the feature operable; the handover works without it.

**Independent Test**: Complete a cutoff and compare the report with what actually moved; check the audit log for the plan's lifecycle; delegate the Offboarding section to a group and confirm its members can manage plans and connectors.

**Acceptance Scenarios**:

1. **Given** a completed cutoff, **When** the report is produced, **Then** it states files moved (count and size), shares re-created, incoming shares passed on and those left to sharers, groups and group-admin assignments handed over and those left for an administrator, personal folders deleted (count and size only) and any step that needed a retry.
2. **Given** a report exists, **When** someone who is not allowed to see the plan requests it or its PDF, **Then** the request is refused.
3. **Given** any plan creation, change, cancellation, cutoff start, cutoff step result, or connector creation, pause, deletion, secret rotation or state change, **When** it happens, **Then** an audit entry names the actor or connector, the plan or connector and the time.
4. **Given** a group has been given the Offboarding section, **When** one of its members signs in, **Then** they can manage plans for non-administrator leavers, manage connectors and read the delivery log, and cannot use any other administration section because of it.

---

### Edge Cases

- **Successor is also leaving**: someone with an open plan of their own can be named successor only if their own cutoff is later; if it becomes earlier, the creator is asked to pick another successor before cutoff.
- **Leaver is a successor elsewhere**: plans that name the leaver as successor are flagged to their creators when the leaver's plan is created; they do not proceed to cutoff with a disabled successor (Story 2, scenario 6).
- **Successor is replaced during handover**: the former successor loses the preview and the shares made from it at once and is told; the new successor's preview starts under the same head-start rule only if the leaver has not yet confirmed their personal folders.
- **Leaver's account is disabled or deleted by an administrator before cutoff**: a disabled leaver stays on plan and the cutoff still runs; a deleted leaver cancels the plan and the creator is told.
- **Leaver's team changes during handover**: a team lead who no longer administers any of the leaver's groups loses the ability to change the plan; the cutoff waits for administrator confirmation (Story 2, scenario 7).
- **Everything marked personal**: allowed; the plan shows the count and size so the team lead can talk to the leaver, and the report states that nothing was transferred.
- **Personal folder nested in a personal folder, or renamed or moved after marking**: the marking follows the folder; nested markings do not double-count size.
- **Personal folder deleted by the leaver before cutoff**: its remains in deleted files and version history are still permanently removed at cutoff.
- **Immediate termination**: there is no handover period, no preview, no head start and no chance to mark personal folders; the leaver is told by email that the cutoff has run. This is accepted product behaviour (see Assumptions).
- **Name clash in the successor's Files**: if *Handover from <name>* or *Handover from <name> (<date>)* already exists, a distinguishing suffix is added; existing content is never merged into or overwritten.
- **Two leavers, one successor**: each plan has its own preview folder and its own transferred folder.
- **Very large accounts**: the cutoff may take hours; the account is disabled first, progress is visible on the plan, and an interruption resumes rather than restarts.
- **End-to-end encrypted folders**: handed over as they are; the report notes that the successor cannot read them.
- **Leaver has no email address, or the successor has none**: in-app notifications still go out; HR events naming them are "unmatched".
- **HR event for a leaver who already has a manual plan**: the open plan is updated, the change is audited and the manual creator is told.
- **HR "updated" or "cancelled" event with no open plan, or after cutoff started**: acknowledged, recorded with the reason, no change.
- **HR event with a missing or malformed field, an unknown type, or an oversized body**: refused or recorded as invalid; no plan changes.
- **Flood of events or polls**: requests per connector and per sender are limited; legitimate plans already saved are unaffected.
- **Callback destination unreachable for 24 hours**: retries stop, the last attempt stays visible in the delivery log and through polling.
- **Secret rotated while events are in flight**: events signed with the old secret are rejected after rotation; the connector stays Live.
- **Retry after partial transfer**: items already moved are not moved or shared twice; the report counts each item once.

## Requirements *(mandatory)*

### Functional Requirements

#### Plans

- **FR-001**: A plan MUST record the leaver, the successor, the last working day, the cutoff time, a status (scheduled, in handover, executing, completed, cancelled, failed), its source (manual or a named HR connector), who or which connector created it, and how far the cutoff has progressed.
- **FR-002**: The cutoff time MUST default to the instance's configured default cutoff time (18:00 unless changed) on the last working day, in the instance's time zone.
- **FR-003**: There MUST be at most one open plan per leaver; creating a plan for a leaver who has one MUST update the open plan, subject to the same permission checks as any change.
- **FR-004**: The handover period MUST start when the plan is saved and end at cutoff. A plan saved with a last working day of today or earlier MUST go to cutoff immediately.
- **FR-005**: Successor, last working day and cutoff time MUST be changeable, and the plan cancellable, until the cutoff starts and not afterwards.
- **FR-006**: The successor MUST be an existing, enabled account other than the leaver. The successor's acceptance is not required; they MUST be notified when named and when replaced.
- **FR-007**: The leaver MUST be notified in the app and by email when a plan is created, changed or cancelled, and MUST see the plan, the optional message from its creator, and a summary of what will be handed over under *My offboarding*.
- **FR-008**: Every change to a plan MUST be notified to the plan's creator (if a person), the leaver, and the previous and new successor.

#### Who may do what

- **FR-009**: Starting, changing or cancelling a plan MUST be allowed only to: instance administrators (any leaver); offboarding administrators and delegated account administrators (any leaver who is not an instance administrator); team leads (leavers they may disable today: members of a group they administer who hold no instance-wide or delegated administration rights), and only while *Team leads can start offboarding* is on.
- **FR-010**: Nobody MUST be able to start a plan for themselves.
- **FR-011**: Permission MUST be checked on the server for every request and against the actor's rights at that moment, before anything is read or changed; hiding an option in the interface is not sufficient. A refused request MUST NOT reveal whether a plan exists for the named account.
- **FR-012**: A plan MUST be visible only to the leaver, the successor, its creator, team leads who currently administer a group of the leaver, offboarding administrators and instance administrators.
- **FR-013**: Marking personal folders, writing notes and downloading the personal ZIP MUST be possible only for the leaver. Viewing the preview MUST be possible only for the current successor. Managing connectors, reading the delivery log and retrying a failed cutoff MUST be possible only for instance and offboarding administrators.
- **FR-014**: The successor picker MUST offer enabled accounts with the acting person first as *Me*, and MUST NOT reveal accounts or account details the acting person could not otherwise look up.

#### Handover preview

- **FR-015**: While a plan is open and its preview has begun, the successor MUST see a folder *Handover from <leaver name>* in the root of their Files in every client.
- **FR-016**: The preview MUST begin when the leaver confirms their personal folders or when the head-start period after plan creation has passed (default 24 hours, configurable by administrators, zero allowed), whichever is first. The head start MUST NOT delay the cutoff.
- **FR-017**: The preview MUST show the current state of the files the leaver owns, including their deleted files and earlier versions, without a copy that can go stale.
- **FR-018**: The preview MUST NOT show personal folders or anything derived from them (deleted items, versions, thumbnails, search results, counts beyond FR-027), items other people shared with the leaver, or any other data of the leaver's account.
- **FR-019**: Nothing in the preview MUST be changeable through it: no editing, renaming, moving, deleting, restoring, uploading or version rollback.
- **FR-020**: The successor MUST be able to share items from the preview with other accounts on the instance, read-only. Public links, email shares and federated shares MUST NOT be possible from the preview, and recipients MUST NOT be able to re-share.
- **FR-021**: Shares made from the preview MUST continue on the transferred items after cutoff, and MUST end immediately when the plan is cancelled or the successor is replaced.
- **FR-022**: The preview MUST disappear at cutoff, on cancellation and when the successor is replaced.
- **FR-023**: The leaver MUST be able to write a short plain-text note on any folder they own; notes on folders visible in the preview MUST appear in that folder's details for the successor. Notes MUST be treated as untrusted text wherever they are displayed.

#### Personal folders

- **FR-024**: The leaver MUST be able to mark and unmark as Personal any folder that they own in their own Files, until cutoff starts. Items owned by others (received shares, team folders, external storage) MUST NOT be markable, and MUST never be deleted by the cutoff.
- **FR-025**: Personal folders MUST NOT be handed over. At cutoff they MUST be permanently deleted with their deleted-files entries and versions, leaving nothing recoverable in the disabled account or with the successor.
- **FR-026**: Shares the leaver made of items inside a personal folder MUST end at cutoff; the leaver MUST be warned of this when marking.
- **FR-027**: Team leads, offboarding administrators, instance administrators and the successor MUST be able to see the number and total size of personal folders on a plan and MUST NOT be able to learn their names, locations or contents through the plan, the preview, the report, notifications, activity or the audit log.
- **FR-028**: The leaver MUST be able to download all personal folders as one archive at any time before cutoff and MUST be reminded 3 days before cutoff.

#### Cutoff

- **FR-029**: The system MUST start the cutoff of each plan by itself within 5 minutes of its cutoff time, without anyone being signed in.
- **FR-030**: Before disabling the leaver, the cutoff MUST verify that the leaver exists, the successor exists and is enabled, and, for manual plans, that the creator still has the right to offboard the leaver or an instance or offboarding administrator has confirmed the plan. If not, the cutoff MUST NOT start and the plan MUST be flagged to its creator and the offboarding administrators.
- **FR-031**: The cutoff MUST run these steps in order, recording each: (1) disable the account, end all sessions, app passwords and remembered logins, and request remote wipe for registered devices; (2) delete personal folders; (3) move all the leaver's files to the successor under *Handover from <leaver> (<date>)*; (4) continue the shares the leaver made under the successor; (5) handle shares the leaver received; (6) role handover; (7) out of office; (8) handover report.
- **FR-032**: Shares the leaver made (to users, groups, email recipients, federated recipients and public links) MUST keep working for their recipients with the same address, permissions, password protection and expiry, with the successor as sharer.
- **FR-033**: A share made directly to the leaver MUST pass to the successor only if the sharer and the leaver share a group that is handed over to the successor in this cutoff; permissions MUST NOT increase, and the sharer MUST be notified and able to undo it in one action. For every other share made directly to the leaver, the share MUST NOT pass on and the sharer MUST receive a notification from which they can re-share with the successor in one action.
- **FR-034**: An out-of-office period MUST be set on the leaver's account from cutoff with no end, naming the successor as replacement, using the configured message template.
- **FR-035**: A failed step MUST stop the run and set the plan to failed. A retry MUST continue from the failed step, and repeating a step MUST NOT duplicate or lose files, shares, memberships or notifications.
- **FR-036**: The cutoff MUST never delete the leaver's account, and MUST leave it disabled even if a later step fails.

#### Role handover

- **FR-037**: At cutoff the successor MUST be added to the groups the leaver was a member of and MUST receive the group-admin assignments the leaver held, within the limits of FR-038 and FR-039.
- **FR-038**: The administrators group and any group that has been given delegated administration rights MUST NOT be handed over automatically; the report MUST list them.
- **FR-039**: For a plan created by a team lead and not confirmed by an instance or offboarding administrator, only memberships and group-admin assignments of groups that team lead administers at cutoff MUST be handed over; the rest MUST be listed in the report for an administrator, who can hand them over from the plan.
- **FR-040**: The leaver MUST keep their memberships and group-admin assignments while disabled.

#### Handover report

- **FR-041**: After cutoff, the plan's creator (if a person) and the successor MUST receive a report in the app and by email, downloadable as PDF by anyone allowed to see the plan, stating: files moved (count and size); shares continued; incoming shares passed on and left to sharers; groups and group-admin assignments handed over and left for an administrator; personal folders deleted (count and size); steps that needed a retry. For plans created by a connector, offboarding administrators MUST be able to open the report from the plan.

#### HR connector

- **FR-042**: Instance and offboarding administrators MUST be able to create connectors with a name, an HR product (for field-mapping presets), a field mapping, a default callback destination and a list of approved callback destinations. Each connector MUST have its own event address that cannot be guessed or enumerated.
- **FR-043**: A secret MUST be generated when a connector is created, shown once, never shown again or written to logs, and stored protected. It MUST be possible to rotate it; rotation keeps the connector's state and invalidates the old secret immediately.
- **FR-044**: A connector MUST accept events of type leaver created, leaver updated and leaver cancelled, each with an event ID, the employee's email, the last working day, the successor's email and an optional callback address, mapped from the HR product's field names.
- **FR-045**: Each event and each poll MUST prove knowledge of the connector's secret in a way that covers the request content, the specific request and a timestamp. Requests older than 5 minutes or dated in the future beyond a small clock tolerance MUST be rejected, and signatures MUST be compared in a way that does not leak the secret through timing.
- **FR-046**: Event handling MUST be idempotent per connector: an event ID already handled MUST be acknowledged as a duplicate and ignored.
- **FR-047**: A new connector MUST start in Setup. In Setup, events without a valid signature MUST be accepted for field mapping only: they are recorded in the delivery log with a preview of their effect and MUST NOT create, change or cancel a plan, touch any account, or cause any outbound request. An instance or offboarding administrator MUST be able to apply such a recorded event explicitly, which processes it normally under that administrator's name.
- **FR-048**: The first event with a valid signature MUST move the connector to Live. In Live, every event and poll without a valid signature MUST be rejected as unauthorised. A connector MUST NOT return from Live to Setup.
- **FR-049**: Connectors MUST be pausable and deletable. Paused, deleted and unknown connectors MUST refuse all events and polls with one indistinguishable answer.
- **FR-050**: Leaver and successor MUST be matched by email address against exactly one account each, using only addresses the account holder could not have set on their own without verification (set by an administrator or directory, or verified). No match, several matches or an unverified self-set address MUST store the event as unmatched, show it in the delivery log and report it to HR, without changing any plan.
- **FR-051**: Plans created from events MUST follow every rule for manual plans, including immediate cutoff for a last working day of today or earlier, with one exception: an event whose leaver is an instance administrator MUST NOT take effect until an instance administrator confirms it.
- **FR-052**: Answers to event submissions MUST acknowledge acceptance or duplication and MUST NOT disclose whether an email address belongs to an account, or any account or plan detail, to a sender without a valid signature.
- **FR-053**: On every status change of a plan created by a connector, the system MUST send the event ID, plan ID, status, step and a message to the event's callback address if that address is among the connector's approved destinations, otherwise to the connector's default destination. It MUST NOT contact any other address, and MUST NOT follow a redirect to a destination that is not approved.
- **FR-054**: Callback destinations inside the organisation's own network MUST be reachable only when an administrator has approved that destination for the connector; an address supplied in an event MUST never by itself cause a request into the internal network.
- **FR-055**: Callbacks MUST carry proof of origin that the HR system can verify with the connector's secret, and MUST contain nothing beyond the fields in FR-053.
- **FR-056**: Failed callbacks MUST be retried after 1, 5, 15 and 60 minutes and then hourly, for 24 hours in total.
- **FR-057**: An HR system MUST be able to poll the status of an event of its own connector and receive the same content as the callback plus the last callback attempt (time, response status and at most the first 2 KB of the response). Polling MUST always require a valid signature, in every connector state, and MUST NOT return events of other connectors.
- **FR-058**: Requests to the event and polling addresses MUST be limited in size and in rate per connector and per sender.
- **FR-059**: Administrators MUST see, per connector: its state (Setup, Live, Paused), its event address, a *Send test event* action that changes no plan, and a delivery log of the last 500 events with content, signature result, status and last callback result. Older log entries MUST be removed.

#### Configuration, operations and traceability

- **FR-060**: The feature MUST be available by default. An *Offboarding* administration section MUST exist and be delegable to groups; delegation MUST grant only the offboarding rights described here.
- **FR-061**: Administrators MUST be able to configure: *Team leads can start offboarding* (default on); default cutoff time (default 18:00); preview head start (default 24 hours); out-of-office message template (default "<name> has left <organisation>. Please contact <successor>.").
- **FR-062**: Administrators MUST be able to list plans, retry a failed plan and list connectors from the server command line.
- **FR-063**: The audit log MUST record, with actor or connector and time: plan created, changed, cancelled, confirmed; cutoff started; each cutoff step completed or failed; connector created, paused, resumed, deleted, secret rotated, state changed, recorded event applied by an administrator; rejected events (without their content).
- **FR-064**: The activity stream MUST show the leaver that a plan was created or changed, and the successor that they were named and that the cutoff completed.
- **FR-065**: Other apps MUST be able to react when a plan is created, updated or cancelled and when a cutoff starts or completes, receiving the plan, the leaver and the successor.
- **FR-066**: Where usage statistics are enabled, the system MUST contribute only aggregate figures (plans per month, share from HR, median days from creation to cutoff, failure rate per step, share of successors who opened the preview) and no personal data.
- **FR-067**: Existing ways to transfer ownership (command line and personal settings) MUST behave as before.

### Key Entities *(include if feature involves data)*

- **Offboarding plan**: one leaver's departure; holds leaver, successor, last working day, cutoff time, status, source, creator, cutoff progress, optional message to the leaver, timestamps. At most one open plan per leaver.
- **Personal folder marking**: links a plan to a folder owned by the leaver that must be deleted, not handed over. Visible to others only as a count and total size.
- **Handover note**: short plain text by the leaver on one of their folders, for the successor.
- **Handover preview**: the successor's temporary read-only view of the leaver's files, deleted files and versions; exists only while the plan is open.
- **Cutoff step record**: outcome and time of each cutoff step of a plan, including retries; feeds the report and the audit log.
- **Handover report**: summary of a completed cutoff for the creator and successor.
- **HR connector**: a configured link to one HR system; holds name, product, field mapping, protected secret, state (setup, live, paused), default and approved callback destinations, creator.
- **HR event**: one message from an HR system; holds connector, event ID, content as received, signature result, processing status (received, processed, unmatched, duplicate, invalid, awaiting confirmation), resulting plan, callback destination used and last callback attempt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An authorised person can start a plan for a leaver in under 2 minutes without help from IT.
- **SC-002**: 100% of files the leaver owned and did not mark personal are in the successor's Files after a completed cutoff, and 100% of the shares the leaver made on them still work for their recipients with unchanged addresses.
- **SC-003**: After cutoff starts, the leaver cannot sign in or sync from any device within 5 minutes.
- **SC-004**: 95% of cutoffs start within 5 minutes of their cutoff time and complete without manual intervention; every failed cutoff can be completed by a retry without duplicated or lost items.
- **SC-005**: In testing, no person other than the leaver can obtain the name or content of a personal folder by any route, before or after cutoff, and no personal folder data is recoverable after cutoff.
- **SC-006**: In testing, no request to the HR entry point without valid proof of the connector secret changes any plan or account, causes any outbound request, or reveals whether an address belongs to an account.
- **SC-007**: In testing, no one gains group memberships, group-admin assignments or file access through a plan beyond what this specification grants to their role.
- **SC-008**: A plan created by an HR event is visible to the leaver and successor within 5 minutes of the event being accepted, with no data re-typed.
- **SC-009**: Every plan, plan change and cutoff step can be found in the audit log, and the figures in the handover report match what was actually moved.
- **SC-010**: Within two releases of launch, support tickets about leavers (lost files, broken links, successor cannot see files, disabled account still syncing) fall by at least 50% from the Q3 2026 baseline of 15% of admin-related tickets.
- **SC-011**: Repeated ownership transfers for the same source account fall from one in five to fewer than one in twenty among instances using offboarding plans.

## Assumptions

### Decisions that differ from the PRD

Nobody was available for questions. The following points are stricter than PRD v0.7 because the PRD text, taken literally, would let people or outside parties obtain data or rights the PRD's own goals say they should not have. Each should be reviewed by the PRD author and the engineering lead.

- **Unsigned events in Setup do not take effect (PRD FR-26).** The PRD has Setup connectors process unsigned events normally. Combined with immediate cutoff, anyone who can reach the event address could disable any account, administrators included, and move its files to an account of their choice, and a connector can stay in Setup indefinitely. Unsigned events are therefore recorded for field mapping only; an end-to-end pilot uses a signed event or an administrator applying a recorded event (FR-047). Polling always needs a signature (FR-057).
- **Connector addresses are not guessable (PRD §10, §12).** The PRD numbers connectors sequentially. FR-042 requires an address that cannot be enumerated.
- **The signature covers the timestamp and the specific request (PRD FR-24).** The PRD signs the body only, so the timestamp could be refreshed on a captured event and a poll, having no body, would carry the same signature every time (FR-045).
- **Callbacks go only to approved destinations (PRD FR-29, §9.5).** The PRD sends callbacks to whatever address an event carries, into the internal network, following redirects, and returns the start of the response through polling; this would let an event sender read internal services. Per-event addresses are honoured only within destinations an administrator approved for the connector; internal destinations need that approval; redirects are not followed outside it (FR-053, FR-054). Callbacks are signed (FR-055).
- **Email matching uses only trustworthy addresses (PRD FR-21).** Accounts can usually change their own email address. Matching on any primary address would let someone claim a successor's address and receive a leaver's files (FR-050).
- **Instance administrators as leavers need an instance administrator (PRD §5, §11, FR-21).** The PRD lets offboarding administrators and HR events offboard any account. Offboarding administrators are limited to non-administrator leavers, as delegated account administrators are today, and HR events for administrators wait for confirmation (FR-009, FR-051).
- **Role handover is bounded (PRD FR-15, FR-16).** The PRD excludes only the administrators group. Groups with delegated administration rights are also excluded, and a team lead's plan hands over only groups that team lead administers; the rest are listed for an administrator (FR-038, FR-039). Otherwise a team lead could name themselves successor and gain memberships and group-admin roles outside their own authority.
- **Automatic passing-on of received shares is narrower (PRD §7.4 step 5).** The PRD passes on shares from any member of any of the leaver's groups, which in organisations with an all-staff group is everyone, and conflicts with goal G5. It is limited to groups actually handed over, never widens permissions, and the sharer is told and can undo it (FR-033). The existing transfer mechanism has no such filter, so this needs its own handling.
- **The preview has a head start for the leaver and excludes personal folders (PRD FR-6, §9.2).** The PRD shows the whole account storage to the successor the moment the plan is saved, before the leaver can mark anything, which conflicts with goal G4 and PRD FR-13. Administrators can set the head start to zero (FR-016, FR-018).
- **Preview sharing is internal and read-only, and ends with the plan (PRD FR-8).** The PRD does not say what kind of shares or what happens on cancellation (FR-020, FR-021, FR-022).
- **Personal marking is limited to what the leaver owns (PRD FR-11).** Otherwise a leaver could have other people's shared or team data permanently deleted at cutoff (FR-024).
- **The cutoff re-checks the plan before it disables anyone (PRD §9.3).** The PRD runs the cutoff without re-checking the successor or the creator's rights (FR-030).

### Accepted behaviour that carries risk

- A team lead can, alone and without approval, start a plan with immediate effect for a member of their team and name themselves successor: the member is disabled and the team lead receives their files with no chance for the member to mark anything personal. This is the PRD's stated intent (team leads act without tickets; immediate terminations; no multi-step approval) and is kept. It is bounded by FR-009, FR-038 and FR-039, audited, notified to the leaver by email, and can be switched off with *Team leads can start offboarding*. Organisations handling sensitive personal data should consider that setting.
- Automatic remote wipe at cutoff is kept as specified; it affects only data synced from this instance on devices that registered for it.

### Other assumptions

- Open question 1: the cutoff time follows the instance's time zone, not the leaver's.
- Open question 2: per-group handover checklists are out of scope.
- Open question 3: the report is not sent to a leaver's private email address.
- Open question 4: the term "Successor" is used throughout.
- Statuses: a plan is "in handover" from saving until cutoff; "scheduled" is used only for a plan that exists but whose handover has not begun, such as an HR event awaiting administrator confirmation.
- "Team lead" means a group administrator; "offboarding administrator" means a member of a group that was given the Offboarding administration section.
- Team leads may change plans for leavers they manage regardless of who created the plan, as in PRD §11; every such change is audited and notified to the creator (FR-008).
- Out of scope: deleting accounts; mail, calendar, contacts, boards and chat data beyond the out-of-office reply; rehiring flows; multi-step approval; changes to existing ownership transfer.
- The feature is delivered as a bundled part of the server, enabled by default, and builds on existing account management, session and device management, ownership transfer, sharing, groups, out-of-office, notifications, email, activity and audit facilities.
- The exact event address, header names and field names proposed in the PRD are kept where they do not conflict with the requirements above; they are fixed during planning.
- Background processing runs at least every 5 minutes on the instance, and outbound email is configured.
- The successor's storage quota does not block the transfer; if the instance enforces it, the step fails visibly and an administrator can raise the quota and retry.
- Dates follow the PRD: design-partner beta 21 January 2027, feature freeze 18 February 2027, release with Nextcloud 36.
