# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Offboarding and Handover (Draft v0.7, 3 December 2026), target release Nextcloud 36. A planned, visible workflow for people leaving an organisation: a team lead or an HR system starts an offboarding plan with a successor and a last working day; the successor previews what is coming, the leaver sets aside personal folders; at cutoff the account is disabled, files, shares and team roles pass to the successor, an out-of-office reply is set and a handover report is sent."

References of the form "PRD FR-n / §n" point to the source PRD. Where this specification deliberately differs from the PRD, the difference and its reason are listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

**Terms**

- **Leaver**: the person leaving. **Successor**: the account that takes over.
- **Plan manager**: anyone allowed to start, edit or cancel a given plan (FR-001 to FR-004).
- **Cutoff**: the moment the handover is carried out. **Handover period**: from saving the plan to cutoff.
- **Privileged group**: the `admin` group, and any group that has been given delegated administration rights.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team lead plans an offboarding and the handover happens on time (Priority: P1)

Ana, group admin of *Sales-North*, opens **Accounts**, selects Ben and chooses **Start offboarding**. She picks the last working day and a successor (herself, offered first as *Me*), and may add a message. Ben and the successor are notified. At cutoff Ben's account is disabled and signed out everywhere, and his files and the shares he made continue under the successor.

**Why this priority**: This is the core value: accounts closed on time, nothing lost and no broken links. It is useful without the preview, personal folders or HR.

**Independent Test**: Create a plan for a test account holding files and one share of each kind, let cutoff pass, and verify the account is locked out, the files are in the dated handover folder and every link and recipient still works.

**Acceptance Scenarios**:

1. **Given** Ana is group admin of a group Ben belongs to, **When** she saves a plan for 15 February with a successor, **Then** the plan is visible with its status, date and successor, and Ben and the successor are notified.
2. **Given** a plan with cutoff at 18:00 on 15 February, **When** that time passes, **Then** Ben cannot log in, all his sessions and app passwords stop working, and his files are in the successor's Files under *Handover from Ben (2027-02-15)*.
3. **Given** Ben had password-protected public links with expiry dates, **When** cutoff completes, **Then** the same addresses work with the same passwords, permissions and expiry dates.
4. **Given** Ana does not administer any group Carl belongs to, or Carl is an instance admin, **When** she tries to start, edit or cancel a plan for Carl by any route, **Then** it is refused and nothing changes.
5. **Given** an open plan, **When** a plan manager changes the date or successor or cancels it before cutoff starts, **Then** the change applies, the affected people are notified and the change is audited.
6. **Given** Ana picks today or a past date, **When** she saves, **Then** she must first confirm that the account will be closed immediately, and on confirmation cutoff starts without waiting for 18:00.
7. **Given** the successor lacks enough free space, **When** the transfer step runs, **Then** the plan becomes `failed` at that step, Ben remains locked out, no files are lost, and an admin can fix the cause and retry from that step.

---

### User Story 2 - The leaver keeps personal things personal (Priority: P1)

Ben opens **My offboarding**, sees the date, the successor and a summary of what will be handed over, marks folders as **Personal**, downloads them as one ZIP and confirms he has finished. Nobody else sees those folders, before or after cutoff.

**Why this priority**: Without it the handover would expose payslips and medical notes to colleagues. It must ship with any form of preview.

**Independent Test**: Mark a top-level and a nested folder, then check as successor, team lead and offboarding admin that no name or content is visible anywhere, and that after cutoff no copy remains.

**Acceptance Scenarios**:

1. **Given** a new plan, **When** the successor opens the handover folder before Ben has finished his review and before the review window ends, **Then** they see that the preview is not yet open and see no names or contents.
2. **Given** Ben marked *Private* and *Projects/2019 personal review*, **When** the successor browses, searches, or looks at deleted files, versions, notes or activity, **Then** nothing reveals those names or contents.
3. **Given** the preview is open, **When** Ben marks another folder, **Then** it disappears from the preview immediately and any helper share within it ends.
4. **Given** marked folders exist, **When** Ana views the plan, **Then** she sees only their number and total size.
5. **Given** marked folders exist, **When** cutoff completes, **Then** they are permanently gone, including their earlier versions and items previously deleted from them.
6. **Given** a personal folder contains a folder Eva shared with Ben, **When** cutoff deletes the personal folder, **Then** Eva's data is untouched.
7. **Given** cutoff is 3 days away, **When** the reminder is due, **Then** Ben is reminded to download his personal folders and told they will be deleted permanently.

---

### User Story 3 - The successor previews what is coming (Priority: P2)

Once the preview opens, the successor browses Ben's files read-only under **Handover from Ben**, reads Ben's notes, sees recently deleted items and older versions, and shares items with colleagues helping with the handover.

**Why this priority**: Lets questions be asked while there is someone to ask. Depends on Stories 1 and 2.

**Independent Test**: Open the preview as successor on web and through a sync client, confirm live read-only content and notes, and confirm that access ends when the plan is cancelled.

**Acceptance Scenarios**:

1. **Given** an open preview, **When** Ben adds or edits a file, **Then** the successor sees the current state without a copy or manual refresh step by Ben.
2. **Given** an open preview, **When** the successor tries to edit, rename, move, upload, delete, restore or purge anything through any client, **Then** it is refused.
3. **Given** Ben deleted a non-personal file after the plan was saved, **When** the successor opens the preview's deleted items, **Then** the file is listed and readable.
4. **Given** Ben has folders shared with him by others, **When** the successor browses the preview, **Then** those folders do not appear.
5. **Given** the successor shared a folder with Dana to help, **When** cutoff completes, **Then** Dana still has access, now to the transferred folder.
6. **Given** the plan is cancelled or a different successor is named, **When** the former successor or Dana next tries to access the content, **Then** access is refused.

---

### User Story 4 - Team roles and incoming shares pass on without surprises (Priority: P2)

At cutoff the successor receives Ben's team roles. Roles that the person who chose the successor could not have granted by hand are listed for an authorised admin to complete. People who shared items directly with Ben are told and can re-share with the successor in one click.

**Why this priority**: Needed to work on day one, and the step with the greatest potential to grant access nobody approved.

**Independent Test**: Run cutoff for a leaver in several groups, once with a plan by a team lead and once by an instance admin, and compare granted and outstanding roles.

**Acceptance Scenarios**:

1. **Given** an instance admin chose the successor and Ben is in *Sales-North* and *Finance* and is group admin of *Sales-North*, **When** cutoff completes, **Then** the successor has the same memberships and group-admin role.
2. **Given** Ana, who administers only *Sales-North*, chose herself as successor, **When** cutoff completes, **Then** she gains no access to *Finance*, and the report lists *Finance* as waiting for an authorised admin.
3. **Given** Ben is in `admin` or another privileged group, **When** cutoff completes, **Then** that membership is not passed on, whoever made the plan, and is listed in the report.
4. **Given** Eva shared a file directly with Ben, **When** cutoff completes, **Then** the successor has no access until Eva accepts *Re-share with successor*, which grants no more than Ben had.
5. **Given** a completed cutoff, **When** an admin checks Ben's disabled account, **Then** his memberships are unchanged.

---

### User Story 5 - The HR system drives plans (Priority: P2)

An offboarding admin creates an HR connector. The HR system sends signed leaver events that create, move and cancel plans, and receives status changes back or polls for them.

**Why this priority**: Primary request of the largest public-sector partner, but builds on Stories 1 to 4.

**Independent Test**: With a test sender, send signed created, updated and cancelled events and verify the plan and status reports; send unsigned, altered, stale and repeated events and verify no plan changes.

**Acceptance Scenarios**:

1. **Given** a connector and its secret, **When** a correctly signed `leaver.created` event arrives with reliably matched accounts, **Then** a plan appears labelled *From HR (SuccessFactors)* and behaves as a manual plan.
2. **Given** a connector in **Setup** with sample capture on, **When** an unsigned event arrives, **Then** it is shown as a sample for field mapping and no plan, account, notification or outbound request results.
3. **Given** a connector in any state, **When** an event with a missing, wrong or expired signature, or a changed body or timestamp, arrives outside sample capture, **Then** it is rejected with `401` and has no effect.
4. **Given** a processed event, **When** the same event ID arrives again, **Then** it is answered `200` and nothing changes.
5. **Given** an employee address that matches no account, several accounts, or an address the account holder could have set unverified, **When** the event is processed, **Then** no plan is created or changed until an authorised admin resolves it, and offboarding admins are alerted.
6. **Given** an event naming a callback address that is not among the connector's approved destinations, **When** the plan's status changes, **Then** no request is sent there and the delivery log says why.
7. **Given** a callback failed, **When** the HR system polls with a valid signature, **Then** it gets the current status and the last delivery attempt.

---

### User Story 6 - Everyone can see what happened (Priority: P3)

The plan creator and the successor receive a handover report, and admins can follow every plan and step in the audit log.

**Why this priority**: Provides trust and evidence, but the handover is useful without it.

**Independent Test**: Complete one clean cutoff and one with a forced failure and retry, and compare report and audit log with what actually happened.

**Acceptance Scenarios**:

1. **Given** a completed cutoff, **When** the report arrives, **Then** it contains every item in FR-058 and can be downloaded as PDF.
2. **Given** some shares could not be handed over, **When** the report arrives, **Then** each is listed with a reason; they are not counted as done.
3. **Given** a person who is not entitled to a report, **When** they request it directly, **Then** it is refused.

---

### User Story 7 - Admins configure and operate the feature (Priority: P3)

Instance admins delegate the **Offboarding** section to an HR-IT group, set defaults and approve callback destinations. Offboarding admins manage plans, connectors and the delivery log, and retry failed cutoffs.

**Why this priority**: Sensible defaults make the feature usable before anything is configured.

**Independent Test**: Delegate the section to a group, and verify what a member can and cannot do.

**Acceptance Scenarios**:

1. **Given** *Team leads can start offboarding* is off, **When** a team lead tries to start or change a plan by any route, **Then** it is refused, and existing plans still run.
2. **Given** an offboarding admin who is not an instance admin, **When** they try to manage a plan whose leaver is an instance admin, or approve an internal callback destination, **Then** it is refused.
3. **Given** a failed plan, **When** an instance or offboarding admin retries it, **Then** it resumes at the failed step without repeating completed work.

### Edge Cases

**Plans**

- A second plan is started for a leaver with an open plan: the user is shown the existing plan and must confirm changing it; the previous manager and both successors are notified.
- Two managers, or a manager and an HR event, change a plan at once: one consistent plan results, both changes are audited, and the later writer is told if their view was out of date.
- An edit or cancellation arrives as cutoff starts: it either fully applies before cutoff or is refused.
- The successor is disabled, deleted or gets an offboarding plan of their own before cutoff: managers are alerted. If unresolved at cutoff, the leaver is still disabled on time, and the plan fails before the transfer (FR-044).
- The leaver's account is disabled or deleted by hand before cutoff: a disabled leaver's plan continues; a deleted leaver's plan is cancelled with a recorded reason.
- The plan creator loses their role or leaves: the plan still runs; roles are checked against authority at cutoff (FR-050).
- The leaver becomes an instance admin after a team lead made the plan: it is held for an instance admin.
- Cutoff falls in a daylight-saving change or while background processing is down: it runs once, at the first opportunity after the planned time.

**Files and personal folders**

- The cutoff is immediate, so the leaver never had a chance to mark anything: files are transferred and the report tells the successor that no personal review took place.
- The leaver marks a parent of an already marked folder, or renames, moves or deletes a marked folder: the content stays personal and is counted once.
- The leaver tries to mark their whole Files root or something shared with them: refused with an explanation.
- A personal folder contains items the leaver shared with others: the leaver is warned that those recipients will lose access.
- The leaver has end-to-end encrypted content, or the successor's account is not ready to receive encrypted files: flagged on the plan beforehand; at cutoff the transfer step fails with a clear reason and nothing is lost.
- A folder with the handover name already exists, or two leavers have the same name: a distinguishing suffix is added; existing content is never merged or overwritten.
- The leaver's display name contains path separators, control characters or is empty: a safe folder name is used.

**Shares and roles**

- A share's recipient is the successor: it is dropped, since the successor now owns the item.
- The leaver re-shared an item owned by someone else: see FR-047.
- The person who shared with the leaver is disabled or on another server: no one-click action is possible; the report counts it.
- A group is managed by an external directory and cannot be changed here: listed as outstanding.

**HR**

- `leaver.updated` or `leaver.cancelled` arrives for a leaver with no plan from this connector: recorded as needing attention; nothing changes.
- An event arrives after cutoff started: recorded as too late, and offboarding admins are alerted.
- The event has no successor, an unusable one, or the leaver named as successor: recorded as needing attention.
- An event for an open manual plan, or a plan from another connector: see FR-066.

## Requirements *(mandatory)*

### Functional Requirements

#### Who may do what

- **FR-001**: Starting, editing and cancelling a plan MUST be limited to: instance admins; offboarding admins and delegated user admins, except where the leaver is an instance admin; and team leads for people whose accounts they can disable today. Team leads MUST never reach instance admins or delegated user admins this way.
- **FR-002**: The system MUST prevent anyone from starting or managing a plan in which they are the leaver.
- **FR-003**: Plans for instance admins, whether made by hand or by HR, MUST only take effect if made or confirmed by a different instance admin. The last enabled instance admin MUST NOT be offboarded.
- **FR-004**: Every permission MUST be checked by the system for each action and each plan, before the action, on every route (web, programmatic, command line where a user context applies), not only by hiding controls. Refusals MUST NOT reveal whether a plan exists.
- **FR-005**: Starting a plan, changing its successor or date, and connector secret operations MUST require the same re-confirmation of identity that disabling an account requires today.
- **FR-006**: A plan MUST be visible only to its leaver, successor, creator, team leads who can access the leaver, offboarding admins and instance admins. A creator who no longer has authority over the leaver, or a former successor, MUST lose this access. The message to the leaver MUST be visible only to the leaver and plan managers.
- **FR-007**: Marking personal, writing notes and downloading personal folders MUST be possible only for the leaver, for their own files.
- **FR-008**: Retrying a failed cutoff MUST be limited to instance admins and offboarding admins, subject to FR-003.

#### Plans

- **FR-009**: A plan MUST record leaver, successor, last working day, cutoff time, status, source (manual or a named HR connector), creator, the person or connector that last chose the successor, and progress per cutoff step.
- **FR-010**: Status MUST be one of: `scheduled` (saved, preview not yet open), `in_handover` (preview open), `executing`, `completed`, `cancelled`, `failed`.
- **FR-011**: There MUST be at most one open plan per leaver, also under concurrent requests. A `failed` plan counts as open. Creating another MUST update the open plan, only if the requester may edit it, and after showing them the existing one and obtaining confirmation (HR events: FR-066).
- **FR-012**: The default cutoff MUST be 18:00 instance time on the last working day; a manager can choose another time.
- **FR-013**: A plan whose last working day is today or earlier, when created or changed, MUST go to cutoff immediately. A person saving such a plan MUST first be told that the account closes at once and that marked personal folders are permanently deleted, and MUST confirm.
- **FR-014**: Successor, date and cutoff time MUST be changeable, and the plan cancellable, until cutoff starts and not after, except as in FR-044.
- **FR-015**: The successor MUST be an enabled account other than the leaver, checked on saving and again at cutoff. The successor need not accept.
- **FR-016**: The successor picker MUST offer the user themself first as *Me* (unless they are the leaver) and any enabled account. For people who are not admins it MUST respect the instance's existing rules on who may look up accounts, and MUST show no more than sharing already shows.
- **FR-017**: The leaver MUST be notified in-app and by email when a plan is created, when its date or successor changes, and when it is cancelled. Current and former successors MUST be notified when named or replaced.
- **FR-018**: While a plan is open, managers MUST be warned about foreseeable obstacles: insufficient space, an unavailable successor, or content that cannot be transferred. Warnings MUST NOT reveal names of personal folders.

#### Personal folders

- **FR-019**: The leaver MUST be able to mark and unmark any folder they own in their Files, at any depth, until cutoff starts. The Files root and folders shared with or mounted for the leaver MUST NOT be markable.
- **FR-020**: Everything inside a marked folder is personal, including notes, earlier versions and items deleted from it, and MUST stay so if the folder is renamed, moved or deleted.
- **FR-021**: Names, contents and metadata of personal items MUST NOT be disclosed by this feature to anyone but the leaver: not in the preview, search, notes, notifications, activity, audit log, report, error messages, or HR callbacks.
- **FR-022**: Plan managers and the successor MUST see only the number and total size of personal folders.
- **FR-023**: The preview MUST stay closed until the leaver confirms their personal review is finished or a review window has passed, whichever comes first. The window defaults to 48 hours and an instance admin can set 24 hours to 7 days. Marked folders MUST vanish from an open preview at once.
- **FR-024**: The leaver MUST be told when the preview will open, what the successor will be able to see, including items deleted since the plan was saved, and that unmarked content is handed over.
- **FR-025**: When marking, the leaver MUST be told that the folder will be deleted permanently at cutoff, that other people lose any access they had through it, and that managers see the number and size.
- **FR-026**: The leaver MUST be able to download all personal folders as one ZIP at any time before cutoff, and MUST be reminded 3 days before cutoff. If less than 3 days remain when the plan is saved or moved, the reminder MUST be part of that notification.
- **FR-027**: At cutoff personal folders MUST be deleted permanently with their versions and previously deleted items, leaving nothing in *Deleted files*. Only data owned by the leaver may be deleted: content reached through incoming shares, team folders or external storage MUST remain intact for its owners.

#### Handover preview

- **FR-028**: From saving the plan until cutoff starts, the successor MUST see a folder **Handover from \<leaver name\>** in the root of their Files on web, desktop, mobile and WebDAV. Until the preview opens it shows only that it is waiting and when it will open.
- **FR-029**: Once open, the preview MUST show the current state of the files the leaver owns, with their older versions, and items deleted since the plan was saved, all excluding personal content.
- **FR-030**: The preview MUST NOT show items shared with the leaver by others, team folders, external storage, items deleted before the plan was saved, or any other account data such as encryption keys, unfinished uploads or app data.
- **FR-031**: The preview MUST be read-only on every route, including restoring versions or deleted items. The successor's access MUST NOT consume their storage quota.
- **FR-032**: The successor MUST be able to share previewed items with accounts and groups on the same instance, read-only and without permission to share further. Public links, email shares and federated shares from the preview MUST NOT be possible. The instance's sharing restrictions apply, and the leaver MUST be able to see that such shares exist.
- **FR-033**: Helper shares MUST carry over to the transferred files at cutoff, and MUST end when the plan is cancelled, the successor changes, the item becomes personal, or the successor revokes them.
- **FR-034**: Preview access MUST end immediately when the plan is cancelled, the successor is changed or disabled, or cutoff starts.
- **FR-035**: The leaver MUST be able to write, edit and remove a short plain-text note on any folder they own. Notes on non-personal folders MUST appear to the successor in the Files sidebar, during the preview and on the transferred folder after cutoff.

#### Cutoff

- **FR-036**: Cutoff MUST start within 10 minutes of the planned time, once per plan, and without the leaver or creator being signed in. Permissions and plan state MUST be re-read when it starts.
- **FR-037**: Cutoff MUST run these steps in order and record each: (1) disable account, (2) delete personal folders, (3) transfer files, (4) hand over outgoing shares, (5) handle incoming shares, (6) hand over roles, (7) set out of office, (8) send report.
- **FR-038**: A failed step MUST stop the run and set the plan to `failed`; offboarding admins and the creator MUST be alerted. Retrying MUST resume at that step and MUST NOT duplicate or lose files, shares, roles or notifications already handled. A step that completes only in part MUST NOT be reported as fully successful.
- **FR-039**: If a later step fails, the leaver MUST remain locked out.
- **FR-040**: Step 1 MUST disable the account and end all sessions, app passwords, other access tokens and remembered logins. Devices registered for remote wipe MUST still receive the wipe instruction afterwards, without regaining any other access.
- **FR-041**: Step 3 MUST move everything the leaver owns in Files, except personal folders, to one new folder **Handover from \<leaver\> (\<last working day\>)** in the successor's Files, keeping structure and versions. It MUST work when the successor already has files and MUST never overwrite or merge with them.
- **FR-042**: The files transfer MUST NOT move data that belongs to others, nor external storage or team folders. What was skipped MUST be reported by kind and number.
- **FR-043**: Remaining *Deleted files* of the leaver are not transferred; they stay in the disabled account under the instance's normal retention.
- **FR-044**: If the successor is unusable when files are to be transferred, the plan MUST fail before any file moves. When retrying, an instance or offboarding admin MUST then be able to name another successor. Once files have moved, the successor MUST NOT be changeable.

#### Shares

- **FR-045**: All outgoing shares on transferred items (user, group, team, email, federated, public link and those of other installed share types) MUST continue under the successor with the same address, recipients, permissions, password, expiry and note.
- **FR-046**: Every share that could not be continued MUST be listed in the report with its reason. The report MUST also list public, email and federated shares, highlighting those created during the handover period, so the successor can spot access the leaver may have kept for themselves.
- **FR-047**: Shares the leaver made of items owned by someone else MUST keep working for their recipients, under the control of the item's owner. They MUST NOT give the successor access to the item.
- **FR-048**: Items shared directly with the leaver MUST NOT pass to the successor automatically. Each person who shared MUST be notified at cutoff and be able to re-share with the successor in one click, with at most the leaver's permissions, and only if they may still share the item. Items received through a group follow group membership (FR-049).

#### Roles

- **FR-049**: The successor MUST be added to the leaver's groups and given the leaver's group-admin assignments, subject to FR-050 and FR-051. Roles the successor already has are unchanged.
- **FR-050**: A role MUST be passed on automatically only if the person who last chose the successor would be allowed, at cutoff, to grant that role in that group by hand. For this purpose offboarding admins and HR connectors may pass on any role except in privileged groups; a team lead may pass on membership of groups they administer (including to a successor from outside those groups) but not group-admin assignments. If that person's account is no longer enabled, all roles are treated as not grantable.
- **FR-051**: Membership of privileged groups, and group-admin assignments for them, MUST never be passed on automatically.
- **FR-052**: Roles not passed on MUST be listed in the report with the reason and offered to people who are entitled to grant them, as a one-click follow-up. This does not hold up completion of the plan.
- **FR-053**: The leaver MUST keep their own memberships and assignments while disabled.

#### Out of office

- **FR-054**: At cutoff an out-of-office period without a practical end MUST be set on the leaver's account, naming the successor as replacement and replacing any existing one. It MUST stay in effect while the account is disabled.
- **FR-055**: The message MUST come from an admin-configurable template with placeholders for leaver, organisation and successor (default: "\<name\> has left \<organisation\>. Please contact \<successor\>."). Names MUST be inserted as plain text.

#### Report, audit and activity

- **FR-056**: The successor and the plan's creator MUST receive the report in-app and by email, with a PDF download. If the creator is a connector, or no longer has authority over the leaver, offboarding admins receive it instead.
- **FR-057**: Report access MUST be limited to the successor, the creator while they still have authority over the leaver, offboarding admins and instance admins, and checked on each download. Emails MUST link to the report and not carry the list of shares.
- **FR-058**: The report MUST state: files moved (count, size); shares continued and not continued; incoming shares by outcome (counts, without names of items not passed on); roles passed on and outstanding; personal folders deleted (count, size); whether the leaver had the chance to review; items skipped; and steps that needed a retry.
- **FR-059**: The admin audit log MUST record, with actor or connector: plan created, updated (old and new values), cancelled; preview opened for the successor; cutoff started; each step completed, failed or retried; roles granted; HR events rejected, held or confirmed; connector created, changed, paused, resumed, deleted, secret rotated, state changed; and callback destinations approved or removed. Secrets MUST never be logged.
- **FR-060**: The leaver MUST see activity for plan created and changed; the successor for being named and cutoff completed.
- **FR-061**: Other apps MUST be able to react to plan created, updated, cancelled, cutoff started and cutoff completed, receiving only plan, leaver and successor identifiers.

#### HR connector: receiving events

- **FR-062**: Each connector MUST have its own event address, `POST /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events`, whose connector identifier cannot be guessed or enumerated. An unknown connector and an invalid signature MUST be indistinguishable to the sender.
- **FR-063**: An event MUST carry an event ID, a type (`leaver.created`, `leaver.updated`, `leaver.cancelled`) and the employee; created events also the last working day and successor; updated events whichever changed. A callback address is optional. Malformed events MUST be rejected with a reason and no effect.
- **FR-064**: Every event that can create, change or cancel a plan MUST carry a valid signature, **in every connector state**. The signature (`X-Nextcloud-HR-Signature`, HMAC-SHA256 with the connector's secret) MUST cover both the exact body and the timestamp (`X-Nextcloud-HR-Timestamp`). Events more than 5 minutes old, or more than 5 minutes in the future, MUST be rejected.
- **FR-065**: Event IDs MUST be unique per connector. A repeat of an accepted event MUST be answered `200` without effect, even after the original has left the delivery log. New events MUST be answered `202` with the event's status and, if already known, the plan ID; otherwise the plan ID follows by callback or polling. Events for the same leaver MUST be applied in order of receipt.
- **FR-066**: A connector MUST only change or cancel plans that it created or took over. A `leaver.created` event for an open manual plan updates it and makes the connector its source; the previous manager is notified. An event for another connector's plan MUST be held for an admin. People who may manage a plan may still edit or cancel an HR plan, and are told that HR may change it again.
- **FR-067**: Leaver and successor MUST each match exactly one account, by account identifier if the mapping provides one, otherwise by primary email address ignoring case. No match or several matches MUST be recorded as `unmatched`.
- **FR-068**: An email match MUST be applied automatically only if the address is managed by an administrator or directory and the account holder cannot change it. Otherwise the event MUST be held until an instance or offboarding admin confirms the account. The confirmation MUST be remembered for that connector until the account's address changes.
- **FR-069**: `unmatched` and held events MUST appear in the delivery log and alert offboarding admins at once, highlighting those with an immediate cutoff. An admin MUST be able to resolve or dismiss them. Resolving applies the permissions of FR-001 and FR-003.
- **FR-070**: Plans from HR MUST otherwise behave like manual ones, including immediate cutoff, and be labelled *From HR (\<product\>)*.
- **FR-071**: The system MUST limit the size and rate of incoming requests per connector and slow down repeated failed signatures, without letting unauthenticated traffic block validly signed events.

#### HR connector: lifecycle

- **FR-072**: Instance and offboarding admins MUST be able to create connectors with name, HR product (mapping presets), field mapping and default callback address. The secret MUST be generated by the system, shown once and stored protected.
- **FR-073**: A new connector starts in **Setup**. An admin can turn on sample capture there, which ends after 24 hours, when turned off, or when the connector goes Live. During capture, unsigned events MUST be kept only as samples (the latest 10) for field mapping. They MUST NOT create or change plans, look up or reveal accounts, notify anyone, cause outbound requests, or change connector state. Sample content MUST be treated as untrusted when displayed.
- **FR-074**: The first validly signed event MUST move the connector to **Live** and be processed, so a pilot leaver can run end to end. A connector never returns to Setup.
- **FR-075**: Connectors MUST be pausable, resumable and deletable. Paused connectors reject events and polling, and hold callbacks. Rotating the secret MUST invalidate the old one at once and leave the state unchanged. Open plans of a paused or deleted connector continue and can be managed by hand; deleting a connector removes its secret, samples and stored payloads.
- **FR-076**: *Send test event* MUST exercise signature, mapping and matching without creating a plan or contacting anyone.

#### HR connector: status callbacks and polling

- **FR-077**: On each status change of a plan linked to a connector, the system MUST send event ID, plan ID, status, step and a message to the event's callback address, or the connector's default if it has none. Messages MUST NOT contain file, folder, share or group names, or internal error details.
- **FR-078**: Callbacks MUST only go to destinations (scheme, host and port) approved for that connector. An address inside an event MUST never extend that list. Encrypted connections are required. Redirects MUST be followed only to approved destinations, checked at every hop, up to 3 hops.
- **FR-079**: Offboarding admins can approve public destinations. Destinations on internal networks MUST be approved individually by an instance admin; this MUST NOT open internal addresses for other connectors or features. The server itself and link-local addresses (including cloud metadata services) MUST never be reachable, and the check MUST apply to the address actually contacted.
- **FR-080**: A callback to an unapproved destination MUST be recorded as blocked and not retried until the destination is approved. Failed callbacks MUST be retried after 1, 5, 15 and 60 minutes, then hourly, for up to 24 hours. Callback failure MUST NOT affect the plan.
- **FR-081**: HR systems MUST be able to poll `GET /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events/{eventId}` for the callback content and the last attempt: time, HTTP status and the first 2 KB of the response. Only responses from approved destinations are kept.
- **FR-082**: Polling MUST require a valid, recent signature in every connector state, covering the timestamp and the specific event requested, so a signature for one request cannot be used for another. A connector MUST only see its own events.

#### Administration

- **FR-083**: The feature MUST ship enabled, with an **Offboarding** administration section that instance admins can delegate to groups. It contains: *Team leads can start offboarding* (default on), default cutoff time (18:00), out-of-office template, review window, connectors with state, address and test function, and the delivery log.
- **FR-084**: Delegating the section MUST NOT give any rights beyond those in this specification. The review window and approval of internal destinations are reserved for instance admins.
- **FR-085**: The delivery log MUST show the last 500 events per connector with payload, status and last callback result, only to instance and offboarding admins.
- **FR-086**: Server operators MUST be able to list plans, retry a plan and list connectors from the command line (`offboarding:list`, `offboarding:retry <planId>`, `offboarding:connector:list`), without secrets being shown.
- **FR-087**: Where telemetry is opted in, the system MUST provide aggregate figures only: plans per month, share from HR, median days from creation to cutoff, failure rate per step, and share of successors who opened the preview.
- **FR-088**: Existing ways to transfer ownership (command line and personal setting) MUST keep behaving as they do today.

### Key Entities *(include if feature involves data)*

- **Offboarding plan**: One leaver's handover. Leaver, successor, last working day, cutoff time, status, source, creator, who last chose the successor, review state, step progress and optional message. At most one open per leaver.
- **Cutoff step result**: Outcome of one step of a plan: state, attempts, counts, and items needing attention. Basis of the report.
- **Personal mark**: A leaver-owned folder excluded from handover. Belongs to a plan; readable only by the leaver.
- **Handover note**: The leaver's short text on one folder. Belongs to a plan; passes to the successor unless the folder is personal.
- **Outstanding role**: A group membership or group-admin assignment not passed on, with reason and who can complete it.
- **Handover report**: Record of the result, for restricted readers.
- **HR connector**: Connection to one HR system: unguessable identifier, name, product, mapping, secret, state (`setup`, `live`, `paused`), default callback address, approved destinations, creator.
- **Approved destination**: A place callbacks may go: scheme, host, port, internal or public, approver. Belongs to one connector.
- **HR event**: A received, signed event: event ID, payload, status (`received`, `processed`, `unmatched`, `held`, `dismissed`), linked plan, callback address, last callback result. Repeats do not create a new event.
- **Sample event**: Unsigned payload captured in Setup, for mapping only. Never linked to a plan.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can start a complete offboarding plan in under 2 minutes without help from IT.
- **SC-002**: 99% of leavers are locked out within 15 minutes of the planned cutoff.
- **SC-003**: At least 95% of cutoffs complete without a retry, and every failed one can be resumed without losing files.
- **SC-004**: 100% of the leaver's non-personal files, and of outgoing shares on them, are available after cutoff or individually listed as exceptions in the report.
- **SC-005**: In acceptance testing, no name or content of a personal folder is visible to anyone but the leaver at any stage, and none remains after cutoff.
- **SC-006**: In acceptance testing across all kinds of plan creator, no successor gains a role the person choosing them could not have granted, and none gains administrator rights.
- **SC-007**: In acceptance testing, no unsigned, altered, stale or replayed HR message changes a plan or account, and no callback reaches an unapproved destination.
- **SC-008**: 95% of correctly signed HR events with reliably matched accounts result in the right plan within 10 minutes.
- **SC-009**: At least 70% of successors open the preview before cutoff on plans with a handover period of a week or longer.
- **SC-010**: Leaver-related support tickets fall from 15% to below 8% of admin-related tickets within two quarters of release.
- **SC-011**: Every plan change and cutoff step in an acceptance run can be traced to an actor and time in the audit log.
- **SC-012**: Accounts with 100,000 files and 1,000 shares can be handed over without manual intervention.

## Assumptions

### Decisions that differ from the PRD

The PRD contains requirements that conflict with its own goals or with existing access rules. Nobody was available to decide, so the following was chosen. Product (Ines Carvalho) and Engineering (Henrik Dahl) should confirm these before implementation.

| # | PRD | Decision here | Reason |
|---|-----|---------------|--------|
| D1 | FR-26: unsigned events in Setup are processed normally | Unsigned events are samples only; a pilot leaver uses signed events (FR-064, FR-073) | Anyone who reached the address could disable any account at once and have its files moved to an account of their choice. The mapping need is still met. |
| D2 | FR-24: signature covers the body only | It covers the timestamp too (FR-064) | Otherwise an old event can be replayed with a fresh timestamp, and the 5-minute limit protects nothing. |
| D3 | FR-31: polling authenticated like submission | Signature always required and bound to the requested event (FR-082) | In Setup polling would be open to anyone, and with an empty body one signature would fit every event. |
| D4 | FR-29, §9.5: event chooses the callback address; local addresses allowed; redirects followed | Approved destinations per connector, internal ones by an instance admin, each redirect checked (FR-078, FR-079) | Combined with returning the response, this would let a sender read internal services through Nextcloud. On-premises HR systems still work once approved. |
| D5 | FR-21: match on primary email | Automatic only for addresses users cannot change; otherwise confirmed once (FR-068) | Users can normally change their own address, so someone could pose as successor or have another account closed. |
| D6 | FR-15: every group and group-admin role passes on | Only what the person choosing the successor could grant; the rest is a one-click follow-up (FR-050 to FR-052) | A team lead could otherwise name themself successor and enter any group the leaver belongs to. |
| D7 | FR-16: only `admin` excluded | All groups with delegated administration rights excluded (FR-051) | These groups also carry administrative power. |
| D8 | §5, §11: offboarding admins manage all plans | Not those of instance admins (FR-003) | Matches the limit on delegated user admins, and prevents taking over or locking out admins. |
| D9 | FR-6, FR-7: contents visible from saving, whole home live | Folder appears at once, contents after the leaver's review or 48 hours; personal content always hidden (FR-023, FR-029) | Otherwise the successor sees personal files before the leaver can mark them (contradicts G4, FR-13). |
| D10 | FR-7, §9.2: all deleted files; whole home storage | Only items deleted since the plan was saved; only files and versions (FR-029, FR-030) | Serves the stated purpose (last-day deletions) without exposing long-deleted private items, encryption keys or app data. |
| D11 | §7.4 step 5: shares from members of the leaver's groups move automatically | All direct sharers decide (FR-048) | G5 says the sharer decides. Shared-group members may be the whole organisation. Group shares still continue through membership. |
| D12 | FR-8: successor can share from the preview | Internal, read-only, no re-sharing (FR-032) | The files still belong to the leaver; "colleagues who will help" does not need public links. |
| D13 | FR-23: `202` always with the plan ID | Plan ID if already known (FR-065) | Events are processed after acknowledgement, and unmatched events have no plan. |
| D14 | FR-2: a second plan silently updates the first | Confirmation, permission check and notification; connectors limited to their own plans (FR-011, FR-066) | Prevents unnoticed takeover by another team lead or connector. |

### PRD open questions

- Cutoff uses instance time, not the leaver's time zone; a manager can set another time per plan.
- Handover checklist templates are out of scope for Nextcloud 36.
- The report does not go to the leaver's personal email address.
- The interface says "Successor".

### Other assumptions

- Out of scope: deleting accounts, rehiring, multi-step approval, and Mail, Calendar, Contacts, Deck and Talk data beyond the out-of-office reply. The confirmations in FR-003 and FR-068 are identity and privilege checks, not plan approval.
- A plan saved by HR means the leaver may be told. HR systems must send the event only once the person has been informed; the connector setup page says so.
- A team lead's access to the files of a leaver they manage is accepted as intended by the PRD. The safeguards are the leaver's notification, the review window and the audit log.
- The leaver decides alone what is personal. Managers can question the number and size, but cannot see or override the choice.
- Files the successor already downloaded or synced from the preview cannot be recalled if a plan is cancelled or a folder is later marked personal.
- Restoring a leaver after a mistaken cutoff is a manual admin task. Personal folders cannot be recovered, except from instance backups, which follow the organisation's own retention.
- Plans, notes and reports are kept until the leaver's account is deleted, then removed; audit entries follow the audit log's retention.
- The project constitution is still an unfilled template, so only the repository's contribution rules were applied.

### Dependencies and constraints for planning

Checked against the repository on 2026-12-25. The PRD's proposed technical design (§9, §10) is input for planning, not a requirement; these points show where direct reuse does not meet this specification:

- The existing ownership transfer in its "move" mode (PRD §9.1) targets the *root* of the recipient's Files and normally refuses if it is not empty. That fails FR-041 for nearly every successor.
- It passes on *all* direct incoming shares and offers no way to opt out (conflicts with FR-048), and logs individual share failures without reporting them to the caller (conflicts with FR-038 and FR-046). Its present behaviour must stay the same for existing callers (FR-088).
- The existing rule for which accounts a team lead can access also returns "yes" for the person themself; disabling an account excludes this separately, and so must plans (FR-002).
- Remote wipe relies on the device's existing access token. Revoking all tokens first would prevent the wipe (FR-040).
- An out-of-office period currently requires an end date (FR-054).
- Users can change their own primary email address by default; an instance setting can prevent it (FR-068).
- The option to allow internal addresses on outbound requests applies to the whole request, including redirects, so FR-078 and FR-079 need additional checks.
- An instance may hide shares belonging to disabled accounts, so outgoing shares may be briefly unavailable between steps 1 and 4.
