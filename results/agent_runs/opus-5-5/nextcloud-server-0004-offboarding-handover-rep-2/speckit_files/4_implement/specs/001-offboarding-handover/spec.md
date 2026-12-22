# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Offboarding and Handover' (Draft v0.7, target Nextcloud 36): planned offboarding of a leaver with a successor, a handover preview, personal folders, an automated cutoff (disable, transfer files and shares, role handover, out of office, handover report) and HR connectors that drive plans from an HR system."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team lead plans an offboarding and cutoff hands everything over (Priority: P1)

Ana is group admin of *Sales-North*. Ben, a member of that group, leaves on 15 February. Ana opens the account list, chooses **Start offboarding** for Ben, picks the last working day and a successor (herself, offered at the top as *Me*), and optionally writes a message for Ben. Ben is notified in-app and by email and sees the plan under **My offboarding** in his personal settings. On 15 February at the cutoff time, Ben's account is disabled and signed out everywhere, his files appear in the successor's Files under *Handover from Ben (2027-02-15)*, the links and shares he made keep working with the successor as owner, the successor joins Ben's teams, an out-of-office reply names the successor, and Ana and the successor receive a handover report.

**Why this priority**: This is the core value of the feature (goals G1, G2, G3, G7). Without plans and the cutoff, no other story has anything to act on. On its own it already replaces the manual checklist that every design partner runs today.

**Independent Test**: Create a plan for a test account that owns files, user shares and a public link and belongs to two groups, with a cutoff a few minutes ahead. After cutoff, verify the account cannot log in, the files are in the successor's Files, the public link still opens, the successor is in both groups, the out-of-office reply is set and both the creator and the successor received the report.

**Acceptance Scenarios**:

1. **Given** Ana is group admin of a group Ben belongs to, **When** she opens Ben's account actions, **Then** she can start an offboarding plan for Ben; **and given** Carla is not in any group Ana administers, **then** Ana cannot start a plan for Carla.
2. **Given** Ana starts a plan, **When** she picks the successor, **Then** she can choose any enabled account except Ben, with herself listed first as *Me*.
3. **Given** a plan is saved with last working day 15 February, **When** no cutoff time is set, **Then** the cutoff is 18:00 instance time on 15 February and the plan shows status *in handover*.
4. **Given** a plan is saved, **When** the save completes, **Then** Ben and the successor each receive a notification and an email, and Ben sees the plan under **My offboarding**.
5. **Given** a plan in handover, **When** Ana changes the successor, the date or the cutoff time, **Then** the plan is updated, the new and former successors are notified, and the change is recorded in the audit log.
6. **Given** a plan in handover, **When** Ana cancels it, **Then** the plan becomes *cancelled*, nothing at cutoff happens, and Ben and the successor are notified.
7. **Given** the cutoff time has passed, **When** the cutoff runs, **Then** Ben cannot log in, all his sessions, app passwords and remembered logins stop working, and devices registered for remote wipe receive a wipe.
8. **Given** the cutoff has run, **When** the successor opens Files, **Then** all of Ben's non-personal files are in a folder *Handover from Ben (2027-02-15)* owned by the successor.
9. **Given** Ben had shared files with users, groups, email recipients, federated recipients and via public links, **When** the cutoff has run, **Then** every recipient keeps access, every public link keeps working at the same address with the same settings, and the successor is the owner of each share.
10. **Given** the cutoff has run, **When** someone emails Ben, **Then** they receive an out-of-office reply naming the successor, open-ended from the cutoff.
11. **Given** the cutoff has completed, **When** Ana and the successor check their notifications and email, **Then** they find the handover report with files moved (count and size), shares re-created, incoming shares handled, groups and group-admin assignments handed over, personal folders deleted (count and size) and any step that needed a retry; the report can be downloaded as PDF.
12. **Given** a plan's last working day is today or in the past, **When** the creator saves it after confirming the immediate-effect warning, **Then** the cutoff starts at the next cutoff check rather than waiting for a future date.

---

### User Story 2 - Successor previews the handover before the last day (Priority: P1)

As soon as a plan is saved, the successor finds a read-only folder **Handover from Ben** at the root of their Files, on the web, in desktop and mobile clients and over WebDAV. It shows Ben's current files, including recently deleted files and older versions, so the successor can ask questions while Ben is still there. Ben's notes appear in the sidebar of the matching folders. The successor can share items from the preview with colleagues who help with the handover.

**Why this priority**: Explicit ask from Valmont and a direct answer to support tickets about successors who "cannot see anything" (G3). It is valuable even before the cutoff exists, because it lets successor and leaver talk through the material.

**Independent Test**: Create a plan, log in as the successor, and verify the preview folder exists, mirrors changes the leaver makes within seconds, refuses any modification, shows the leaver's notes, hides personal folders, and disappears when the plan is cancelled.

**Acceptance Scenarios**:

1. **Given** a plan in handover, **When** the successor opens Files on any client, **Then** a folder *Handover from <leaver display name>* is at the root.
2. **Given** the leaver adds, changes or deletes a file, **When** the successor refreshes the preview, **Then** the change is visible without any copy or sync delay beyond normal client refresh.
3. **Given** the leaver deleted a file yesterday, **When** the successor opens the preview's deleted files, **Then** the file is listed and can be viewed; **and when** the successor opens a file's versions, **then** the older versions are listed and can be viewed.
4. **Given** the successor is in the preview, **When** they try to create, rename, move, edit, delete or restore anything, **Then** the action is refused.
5. **Given** the successor shares a preview item with a colleague, **When** the cutoff runs, **Then** the colleague keeps access to the same item in its transferred location.
6. **Given** the leaver wrote a note on folder *Q1 pipeline*, **When** the successor opens that folder's sidebar in the preview, **Then** the note is shown.
7. **Given** the leaver marked a folder as Personal, **When** the successor browses the preview, its deleted files or its versions, **Then** neither the folder, its contents, nor deleted items that came from it are visible or reachable.
8. **Given** the plan is cancelled or the cutoff completes, **When** the successor opens Files, **Then** the preview folder is gone (after cutoff, replaced by the transferred folder), and shares the successor made from it during a cancelled plan stop working.
9. **Given** an account that is not the successor of an open plan, **When** it opens Files or WebDAV, **Then** it sees no preview folder and cannot reach one by path.

---

### User Story 3 - Leaver keeps personal things personal and leaves notes (Priority: P2)

Ben opens **My offboarding** and sees the date, the successor and a summary of what will be handed over. He marks *Private* and *Projects/2019 personal review* as **Personal**, downloads all personal folders as one ZIP, and writes notes on work folders for his successor. Three days before cutoff he gets a reminder to download his personal data. At cutoff his personal folders are deleted permanently and never reach the successor.

**Why this priority**: Required by Valmont's data protection officer (G4) and needed to make the preview acceptable to leavers. It depends on Story 1 for the plan and the cutoff.

**Independent Test**: As the leaver, mark two folders personal, add a note, download the ZIP, then let the cutoff run; verify the successor never saw the personal folders, the counts and sizes were visible to the team lead without names, and no trace of the personal folders remains in the leaver's deleted files or versions.

**Acceptance Scenarios**:

1. **Given** Ben has an open plan, **When** he opens **My offboarding**, **Then** he sees last working day, cutoff time, successor, plan creator, creator's message, the number and size of files to be handed over, and his personal folders.
2. **Given** an open plan before cutoff, **When** Ben marks or unmarks a folder he owns as Personal, **Then** the change takes effect immediately for the preview and the plan summary.
3. **Given** personal folders exist, **When** the team lead, an offboarding admin or the successor views the plan, **Then** they see only the number and total size of personal folders, never names, paths or contents.
4. **Given** personal folders exist, **When** Ben chooses *Download personal folders*, **Then** he receives a single ZIP with all of them.
5. **Given** the cutoff is 3 days away and Ben has personal folders, **When** the reminder is due, **Then** Ben receives a notification and email reminding him to download them.
6. **Given** the cutoff runs, **When** the personal-folder step completes, **Then** the personal folders, their versions, any of their items already in deleted files, and any shares or links pointing into them are permanently removed, and none of them are transferred.
7. **Given** Ben writes or edits a note on a folder, **When** the successor opens that folder in the preview (and after cutoff, in the transferred folder), **Then** the latest note is shown.
8. **Given** cutoff has started, **When** Ben (or anyone) tries to change personal marks or notes, **Then** the change is refused.

---

### User Story 4 - Sharers decide about files they shared with the leaver (Priority: P2)

Files that others shared with the leaver are handled at cutoff: shares from members of the leaver's own groups move to the successor so team work continues; for all other incoming shares, the sharer receives a *Re-share with successor* notification and can re-share in one click.

**Why this priority**: Implements G5 and avoids silently losing access to shared team folders. It is part of cutoff but can be tested separately.

**Independent Test**: Give the leaver one incoming share from a groupmate and one from a non-groupmate; after cutoff verify the first is now shared with the successor, the second sharer received a notification whose action re-shares with the successor.

**Acceptance Scenarios**:

1. **Given** a share to the leaver from someone who shares a group with the leaver, **When** the cutoff runs, **Then** the share is moved to the successor with the same permissions.
2. **Given** a share to the leaver from someone who does not share a group with the leaver, **When** the cutoff runs, **Then** the share is not moved and the sharer receives a *Re-share with successor* notification.
3. **Given** the sharer receives that notification, **When** they choose *Re-share*, **Then** the item is shared with the successor with the permissions the leaver had, and the notification is resolved; **when** they dismiss it, **then** nothing is shared.

---

### User Story 5 - Successor takes over the leaver's team roles (Priority: P2)

At cutoff the successor joins the leaver's groups and takes over the leaver's group-admin assignments, so lecturers' student groups and team approvals continue the next morning (Brightwater).

**Why this priority**: Completes G3 for organisations where access hangs off group membership. Depends on Story 1.

**Independent Test**: Make the leaver a member of two groups and group admin of one, run cutoff, and check the successor's memberships and group-admin rights; check the leaver's memberships are unchanged.

**Acceptance Scenarios**:

1. **Given** the leaver is a member of groups A and B, **When** the cutoff runs under a plan created by an instance admin, **Then** the successor is a member of A and B.
2. **Given** the leaver is group admin of group A, **When** the cutoff runs under a plan created by an instance admin, **Then** the successor is group admin of A.
3. **Given** the leaver is in the `admin` group or in a group that grants delegated administration rights, **When** the cutoff runs, **Then** those memberships are not handed over and the report lists them for manual follow-up.
4. **Given** the plan was created by a team lead, **When** the cutoff runs, **Then** only memberships and group-admin assignments of groups that team lead administers are handed over; all others are listed in the report as "needs an administrator".
5. **Given** the cutoff has run, **When** an admin looks at the leaver's account, **Then** the leaver still has all original memberships and group-admin assignments.

---

### User Story 6 - HR system drives plans through an HR connector (Priority: P3)

An instance admin or offboarding admin creates an HR connector for SAP SuccessFactors, receives a secret once, and configures the HR system. HR sends *leaver created*, *leaver updated* and *leaver cancelled* events. Plans appear labelled *From HR (SuccessFactors)* and behave like manual plans. Every plan status change is reported back to HR, either by callback or by HR polling.

**Why this priority**: Requested by Hanseatic and Kestrel (G6), but every other story works without it, and admins and team leads can create the same plans by hand.

**Independent Test**: Create a connector, send a signed *leaver created* event, verify the plan, send *leaver updated* with a new date and *leaver cancelled*, verify each callback and the polled status.

**Acceptance Scenarios**:

1. **Given** an admin creates a connector with name, HR product, field mapping and default callback URL, **When** it is saved, **Then** the secret is shown exactly once and the connector is in *Setup*.
2. **Given** a connector in Setup, **When** an unsigned event arrives, **Then** it is stored and shown in the delivery log with the account matches it would produce, but no plan is created, changed or cancelled.
3. **Given** a connector in Setup, **When** the first event with a valid signature arrives, **Then** the connector becomes *Live* and the event is processed.
4. **Given** a Live connector, **When** an event arrives without a valid signature, with a timestamp older than 5 minutes or more than 5 minutes in the future, **Then** it is rejected as unauthorised and nothing is processed.
5. **Given** a valid *leaver created* event whose leaver and successor emails each match exactly one eligible account, **When** it is processed, **Then** a plan exists labelled with the connector, and the HR system receives the plan identifier with an "accepted" answer.
6. **Given** an event ID already received, **When** it arrives again, **Then** it is acknowledged as a duplicate and ignored.
7. **Given** an email matches no eligible account or more than one, **When** the event is processed, **Then** it is stored as *unmatched*, shown in the delivery log, and reported back to HR as unmatched.
8. **Given** a plan from HR, **When** a *leaver updated* event changes the date or successor, **Then** the plan is updated; **when** a *leaver cancelled* event arrives, **then** the plan is cancelled (if cutoff has not started).
9. **Given** a plan from HR changes status, **When** the change happens, **Then** HR receives a status message at the event's callback address if it is permitted, otherwise at the connector's default callback address, and failed deliveries are retried for 24 hours at 1, 5, 15, 60 minutes, then hourly.
10. **Given** HR polls the status of an event with a valid signature, **When** the request is accepted, **Then** it receives the same status payload as the callback plus the time and HTTP status of the last callback attempt; **when** the poll is unsigned or wrongly signed, **then** it is refused in every connector state.
11. **Given** a connector is paused, **When** events arrive, **Then** they are refused and logged; **when** its secret is rotated, **then** a Live connector stays Live and only the new secret is accepted.

---

### User Story 7 - Administrators oversee, configure and recover (Priority: P3)

Instance admins and offboarding admins see all plans, retry a failed cutoff from the failed step, configure defaults (team leads allowed, default cutoff time, out-of-office template), manage connectors and read the delivery log. Instance admins can give the Offboarding admin section to an HR-IT group.

**Why this priority**: Operational safety net; required for the beta but not for a first demonstrable slice.

**Independent Test**: Force a cutoff step to fail, verify the plan is *failed* at that step and the creator and admins are notified, then retry and verify the run resumes at the failed step without repeating completed steps.

**Acceptance Scenarios**:

1. **Given** a cutoff step fails, **When** the run stops, **Then** the plan is *failed*, shows the failed step and reason, and admins and the creator are notified.
2. **Given** a failed plan, **When** an instance admin or offboarding admin retries, **Then** the run resumes at the failed step; team leads cannot retry.
3. **Given** *Team leads can start offboarding* is off, **When** a group admin opens account actions, **Then** they cannot start or edit plans; existing plans continue.
4. **Given** an instance admin delegates the Offboarding section to group *HR-IT*, **When** a member of *HR-IT* signs in, **Then** they can manage all plans, connectors and the delivery log but gain no other admin rights.
5. **Given** any plan, connector or cutoff action, **When** it happens, **Then** an admin audit log entry records the action, the actor (account or connector) and the plan or connector concerned.

---

### Edge Cases

- **Second plan for the same leaver**: saving a new plan for a leaver who already has an open plan updates the open plan instead of creating another; the actor must be allowed to edit that plan.
- **Leaver starts their own plan**: nobody can create or edit a plan in which they are the leaver; the leaver's own changes are limited to personal marks, notes and the ZIP.
- **Leaver is an administrator**: team leads cannot offboard instance admins or delegated admins (they cannot disable them today either); HR events for such leavers are held as *needs administrator review* and only an instance admin can confirm them.
- **Successor equals leaver, is disabled, or does not exist**: rejected when saving. If the successor is disabled or deleted after saving, the creator and admins are warned immediately, and the cutoff fails at the file-transfer step (after the account was disabled) until the successor is changed and the plan retried.
- **Leaver deleted before cutoff**: the plan is cancelled automatically and the creator is notified.
- **Leaver re-enabled by an admin after cutoff**: no automatic reversal; files stay with the successor, the leaver keeps their memberships (FR-034).
- **Successor already has a folder named like the handover folder**: the transferred folder gets a unique name (for example with a numeric suffix); nothing is overwritten.
- **Successor storage quota**: the transfer is not blocked by the successor's quota; the report states the size moved.
- **Personal folder inside a shared or external location**: only folders in the leaver's own storage can be marked; incoming shares, external storages and team folders cannot be marked personal.
- **Personal folder nested in another personal folder**: counted once; size is not double-counted.
- **Leaver deletes a work file into their deleted files to hide it**: the successor can still see it in the preview's deleted files; the leaver is told this on **My offboarding**.
- **Cutoff time edited to the past**: treated like an immediate-effect plan, with the same confirmation.
- **Change attempts once cutoff has started**: edits, cancellation, personal marks and notes are refused while the plan is *executing*, *completed* or *failed*.
- **HR event for a leaver whose plan was created manually**: a valid *leaver updated* or *leaver cancelled* acts on the open plan for that leaver; the plan source changes to the connector, and the original creator is notified.
- **HR event arrives while connector is paused or deleted**: refused; nothing is stored for deleted connectors.
- **HR event names a successor whose email is self-chosen and unverified**: that account is not eligible for matching, so the event is *unmatched* (prevents a user from claiming another person's address to receive their files).
- **Callback address points to a non-permitted host, a private/internal address the admin has not allowed, or redirects elsewhere**: the callback is not sent (or the redirect not followed), and the attempt is logged as blocked.
- **Many plans reaching cutoff at the same time** (for example end of semester at Brightwater): each plan runs independently; a failure in one plan does not affect others.
- **Very large homes**: the cutoff may take longer than one background run; progress is kept per step so it continues instead of restarting.

## Requirements *(mandatory)*

### Functional Requirements

**Plans**

- **FR-001**: The system MUST let an authorised person create an offboarding plan with: leaver, successor, last working day, cutoff time (default from the admin setting, 18:00 instance time on the last working day), optional message to the leaver.
- **FR-002**: Each plan MUST record status (*scheduled*, *in handover*, *executing*, *completed*, *cancelled*, *failed*), source (manual or a named HR connector), creator (account or connector), current cutoff step, and creation and update times.
- **FR-003**: The system MUST allow at most one open plan (not *completed* or *cancelled*) per leaver; saving another plan for the same leaver MUST update the open plan.
- **FR-004**: The handover period MUST start when the plan is saved and end when cutoff starts. A plan whose cutoff time is now or in the past MUST start cutoff at the next cutoff check (within 5 minutes); a manual creator MUST explicitly confirm an immediate-effect plan.
- **FR-005**: Successor, last working day and cutoff time MUST be changeable, and the plan MUST be cancellable, until cutoff starts; after that, only retry (and closing a failed plan by an admin) is possible.
- **FR-006**: The successor MUST be an enabled account other than the leaver. The successor does not accept; they MUST be notified (in-app and email) when named and when removed as successor.
- **FR-007**: The leaver MUST be notified (in-app and email) when a plan is created, changed or cancelled, and MUST see the plan under **My offboarding**.

**Who may do what**

- **FR-008**: The system MUST check permission on every plan action on the server, before performing it, regardless of the user interface used.
- **FR-009**: Instance admins and offboarding admins MAY create, edit and cancel plans for any leaver, except that only instance admins MAY create plans for instance admins or delegated admins.
- **FR-010**: Delegated account admins MAY create, edit and cancel plans for leavers who are not instance admins or delegated admins.
- **FR-011**: Team leads (group admins) MAY create, edit and cancel plans only for leavers whose account they are allowed to disable today, and only while *Team leads can start offboarding* is on. A team lead MAY NOT edit or cancel a plan for a leaver they cannot access, even if they are its successor.
- **FR-012**: No one MAY create or edit a plan in which they are the leaver.
- **FR-013**: A plan MUST be visible to the leaver, the successor, the creator, team leads who can access the leaver, offboarding admins and instance admins, and to no one else.
- **FR-014**: Only instance admins and offboarding admins MAY retry or close a failed plan, manage HR connectors and read the delivery log.

**Handover preview**

- **FR-015**: While a plan is open and before cutoff, the successor MUST see a folder *Handover from <leaver display name>* at the root of their Files in the web interface, desktop and mobile clients and WebDAV.
- **FR-016**: The preview MUST show the leaver's current files live (no copy), plus the leaver's deleted files and older versions of files.
- **FR-017**: The preview MUST expose only the leaver's Files, deleted files and versions; it MUST NOT expose any other data stored for the leaver (for example application data, upload caches or encryption material).
- **FR-018**: The preview MUST exclude personal folders, their contents, their versions and deleted items that originated in them, both from listing and from direct access by path or identifier.
- **FR-019**: The successor MUST NOT be able to create, modify, rename, move, delete or restore anything in the preview.
- **FR-020**: The successor MAY share preview items read-only with other accounts and groups on the instance; public links, email shares and federated shares from the preview MUST NOT be possible. These shares MUST carry over to the transferred files at cutoff and MUST be removed if the plan is cancelled or the successor changes.
- **FR-021**: The leaver's notes MUST appear in the sidebar of the matching folder in the preview and, after cutoff, of the matching transferred folder.
- **FR-022**: The preview MUST disappear when the plan is cancelled, when the successor is changed (for the former successor), and at cutoff, where it is replaced by the transferred folder.
- **FR-023**: Only the successor of an open plan MAY see or reach that plan's preview.

**Personal folders and notes**

- **FR-024**: Until cutoff starts, the leaver MUST be able to mark and unmark any folder in their own storage (not the root, not incoming shares, external storage or team folders) as Personal.
- **FR-025**: Everyone except the leaver (team leads, admins, offboarding admins, successor, creator) MUST see only the number and total size of personal folders, never names, paths or contents.
- **FR-026**: Until cutoff starts, the leaver MUST be able to download all personal folders as one ZIP from **My offboarding**.
- **FR-027**: The leaver MUST receive a reminder (in-app and email) 3 days before cutoff if they have personal folders; plans with less than 3 days left send the reminder on creation.
- **FR-028**: At cutoff, personal folders MUST NOT be handed over and MUST be deleted permanently, including their versions, deleted items originating from them, and shares or links pointing into them; nothing from them may remain in the leaver's deleted files.
- **FR-029**: Until cutoff starts, the leaver MUST be able to add, edit and remove a plain-text note (up to 2,000 characters) on any non-personal folder they own; notes are visible to the successor only.
- **FR-030**: The leaver MUST be told on **My offboarding** that their deleted files and older versions are visible to the successor unless they are inside a personal folder.

**Cutoff**

- **FR-031**: The system MUST run cutoff for every plan whose cutoff time has passed, without anyone being signed in, running these steps in order and recording each step's outcome on the plan:
  1. Disable the leaver's account, revoke all sessions, app passwords and remembered logins, and trigger a remote wipe for devices registered for it.
  2. Delete personal folders (FR-028).
  3. Transfer all remaining files to the successor under *Handover from <leaver display name> (<last working day>)*.
  4. Re-create every share the leaver made (user, group, email, federated, public link) as a share by the successor, keeping recipients, permissions, link address, password, expiry and other settings.
  5. Handle incoming shares (FR-032).
  6. Hand over roles (FR-033 to FR-035).
  7. Set an out-of-office period on the leaver's account starting at cutoff with no end date, naming the successor as replacement and using the admin-configured message template.
  8. Send the handover report (FR-036).
- **FR-032**: Shares the leaver received from members of their own groups MUST move to the successor with the same permissions; for every other incoming share, the sharer MUST receive a *Re-share with successor* notification whose action shares the item with the successor with the leaver's former permissions.
- **FR-033**: The successor MUST be added to the leaver's groups and given the leaver's group-admin assignments, limited to what the plan's creator could grant: for plans created by team leads, only groups that team lead administers; for plans from HR connectors or admins, all groups. Groups and assignments not handed over MUST be listed in the report.
- **FR-034**: The `admin` group and groups that grant delegated administration rights MUST never be handed over; the report MUST list them if the leaver was a member. The leaver MUST keep all memberships and group-admin assignments while disabled.
- **FR-035**: If any step fails, the run MUST stop, the plan MUST become *failed* at that step with the reason, and the creator and admins MUST be notified. A retry MUST resume at the failed step without repeating completed steps. A long-running step MUST continue where it stopped instead of restarting.
- **FR-036**: At completion, the creator (if an account) and the successor MUST receive a handover report in-app and by email, downloadable as PDF, containing files moved (count and size), shares re-created, incoming shares moved and sharers notified, groups and group-admin assignments handed over and not handed over, personal folders deleted (count and size), and any step that needed a retry. For HR-created plans without an account creator, the report goes to the successor and the offboarding admins.
- **FR-037**: Cutoff MUST NOT delete the leaver's account and MUST NOT change how the existing manual ownership transfer (command line and personal setting) behaves.

**HR connectors**

- **FR-038**: Instance admins and offboarding admins MUST be able to create, pause, resume, delete and rotate the secret of HR connectors, each with a name, HR product (selecting a field-mapping preset), field mapping and default callback address. The secret MUST be generated by the system, stored protected, and shown only once at creation or rotation.
- **FR-039**: Each connector MUST have a unique, non-guessable identifier used in its event address, and the admin page MUST show that address.
- **FR-040**: A connector MUST accept events of type *leaver created*, *leaver updated* and *leaver cancelled* carrying an event ID, the leaver's email, the last working day, the successor's email and an optional callback address (fields mapped per connector).
- **FR-041**: Every event and status poll MUST be authenticated with a signature computed with the connector's secret over the request timestamp and the raw request body, accompanied by that timestamp; requests with timestamps more than 5 minutes old or in the future MUST be rejected.
- **FR-042**: A new connector MUST start in *Setup*. In Setup, unsigned events MUST be stored and shown in the delivery log (with a dry-run of account matching) so field mapping can be tested, but MUST NOT create, change or cancel plans or trigger callbacks. Signed events MUST be processed normally.
- **FR-043**: The first event with a valid signature MUST move the connector to *Live*; from then on, events without a valid signature MUST be rejected as unauthorised. Rotating the secret MUST keep a Live connector Live. Paused and deleted connectors MUST refuse all events.
- **FR-044**: Event IDs MUST make delivery idempotent per connector: a repeated event ID MUST be acknowledged as a duplicate and not processed again.
- **FR-045**: An accepted event MUST be answered with "accepted" and the plan identifier (when known); a duplicate with "OK"; an invalid or unauthenticated event with a matching error, without revealing whether accounts exist.
- **FR-046**: Leaver and successor MUST be matched by primary email address among accounts whose email is either set by an administrator/provisioning system or verified; an address matching zero or several eligible accounts MUST make the event *unmatched*. Events whose leaver is an instance admin or delegated admin MUST be held for instance-admin confirmation.
- **FR-047**: Plans created from events MUST behave exactly like manual plans, including immediate effect (FR-004), and MUST show their connector as source (for example *From HR (SuccessFactors)*).
- **FR-048**: On every status change of a plan created or last updated by a connector, the system MUST send `{event ID, plan ID, status, step, message}` to the event's callback address, else to the connector's default callback address.
- **FR-049**: Callback addresses MUST be restricted to hosts an admin has permitted for that connector (the default callback host is permitted automatically). Private, loopback and link-local addresses MUST only be reachable if an admin has explicitly allowed internal addresses for that connector. Redirects MUST only be followed when the target passes the same checks.
- **FR-050**: Failed callbacks MUST be retried at 1, 5, 15 and 60 minutes, then hourly, until 24 hours after the first attempt.
- **FR-051**: Authenticated HR systems MUST be able to poll an event's status and receive the callback payload plus time and HTTP status of the last callback attempt. The first 2 KB of the last callback response MUST be shown only in the admin delivery log, not in the poll response.
- **FR-052**: The delivery log MUST show, per connector, the last 500 events with payload, signature validity, status (*received*, *processed*, *unmatched*, *duplicate*, *rejected*, *needs review*), linked plan and last callback result. Admins MUST be able to send a test event that is processed as a dry-run.
- **FR-053**: The event endpoint MUST be rate-limited per connector and per source address.

**Administration, events and traceability**

- **FR-054**: The Offboarding admin section MUST be delegable to a group; members of that group become offboarding admins with only the rights in FR-009 and FR-014.
- **FR-055**: The admin section MUST offer: *Team leads can start offboarding* (default on), *Default cutoff time* (default 18:00), *Out-of-office message template* (default "<name> has left <organisation>. Please contact <successor>."), connectors, and the delivery log.
- **FR-056**: Administrators MUST be able to list plans, retry a plan and list connectors from the command line.
- **FR-057**: The admin audit log MUST record plan created, updated and cancelled (with actor or connector), cutoff started, each step completed or failed, and connector created, paused, resumed, deleted, secret rotated and state changed.
- **FR-058**: Activity entries MUST be created for the leaver (plan created, changed, cancelled) and the successor (named, removed, cutoff completed).
- **FR-059**: The system MUST announce plan created, plan updated, plan cancelled, cutoff started and cutoff completed to other apps, each with the plan ID, leaver and successor.
- **FR-060**: Opted-in telemetry MUST report plans per month, share of plans from HR, median days from creation to cutoff, cutoff failure rate per step, and share of successors who opened the preview.

### Key Entities

- **Offboarding plan**: one leaver's planned departure. Leaver, successor, last working day, cutoff time, status, source (manual / connector), creator, current cutoff step and step outcomes, creator's message, timestamps.
- **Personal mark**: a folder in the leaver's storage marked Personal under a plan; time of marking.
- **Handover note**: plain-text note from the leaver on a folder under a plan; last update time.
- **HR connector**: an integration with one HR system. Name, HR product, field mapping, protected secret, state (*Setup*, *Live*, *Paused*), default callback address, permitted callback hosts, internal-address permission, creator, creation time.
- **HR event**: one delivery from a connector. Event ID, type, raw payload, signature validity, processing status, linked plan, callback address, last callback attempt (time, HTTP status, response excerpt), receive time.
- **Handover report**: the result of a completed cutoff, derived from the plan's step outcomes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can create a complete plan (leaver, successor, date) in under 2 minutes without help from an instance admin.
- **SC-002**: For 100% of completed plans, every file the leaver owned outside personal folders is in the successor's Files after cutoff, and every public link and share the leaver made remains reachable by its recipients.
- **SC-003**: 99% of cutoffs start within 10 minutes of the planned cutoff time and complete without manual intervention.
- **SC-004**: In 100% of completed plans, the leaver cannot sign in or sync from any device after cutoff.
- **SC-005**: No account other than the leaver can obtain the name, path or content of a personal folder at any time, verified by testing as successor, team lead, offboarding admin and through the preview's deleted files and versions.
- **SC-006**: Within 3 months of release, support tickets about leavers (lost files, broken links, successor without access, disabled account still syncing) fall by at least 50% at design-partner instances, compared with Q3 2026.
- **SC-007**: Repeat manual ownership transfers (same source account run twice) fall by at least 50% on opted-in instances.
- **SC-008**: At least 60% of successors open the handover preview before cutoff.
- **SC-009**: For HR-driven plans, HR receives the status of every plan change within 5 minutes when its callback address is reachable, and 0 events without a valid signature change any plan.
- **SC-010**: Every plan action and every cutoff step can be traced in the admin audit log to an actor or connector.

## Assumptions

- **Time zone for cutoff (PRD open question 1)**: cutoff time uses the instance time zone for Nextcloud 36; per-leaver time zones are a later enhancement. Creators can still set an explicit cutoff time per plan.
- **Checklist templates (open question 2)** are out of scope for this release.
- **Report recipients (open question 3)**: the report is not sent to a leaver's personal email address; the leaver's account is disabled and personal addresses are outside the scope of this release.
- **Naming (open question 4)**: the user-facing term is "Successor", which tested best with three of four partners.
- **Status *scheduled***: a plan is *scheduled* only between being saved and its notifications being sent and preview being available; it then becomes *in handover*. Both states allow edits and cancellation.
- **Setup-mode connectors (deviation from PRD FR-26)**: the PRD lets Setup connectors process unsigned events end to end. Because a plan disables an account and hands its files to a named successor, an unauthenticated request would let anyone on the internet disable accounts and redirect their files. Setup therefore accepts unsigned events for mapping and dry-run only; a pilot leaver goes end to end with signed events. HR admins can still map fields with a real payload before configuring authentication, which was the stated reason.
- **Signature scope (refinement of PRD FR-24)**: the signature covers the timestamp and the body, so a captured request cannot be replayed with a fresh timestamp; future timestamps beyond 5 minutes are also rejected.
- **Polling authentication (refinement of PRD FR-31)**: polling always requires a valid signature, also in Setup, and does not return the callback response body, so the endpoint cannot be used to read responses from internal services. The response excerpt stays available to admins in the delivery log.
- **Callback destinations (refinement of PRD §9.5)**: on-premises HR systems remain supported via an explicit per-connector admin opt-in for internal addresses, and redirects are allowed only to permitted targets, because callback addresses can arrive inside event payloads.
- **Email matching (refinement of PRD FR-21)**: only admin-set or verified emails are eligible, because on many instances users can set their own email and could otherwise be matched as someone else's successor.
- **Role handover scope (refinement of PRD FR-15/16)**: team-lead plans hand over only groups that team lead administers, and groups granting delegated admin rights are never handed over, so offboarding cannot be used to obtain memberships or admin rights the creator could not grant directly.
- **Preview sharing (refinement of PRD FR-8)**: preview shares are limited to internal accounts and groups, read-only, matching the PRD's "colleagues who will help with the handover", and are removed if the plan is cancelled.
- **Preview scope**: the preview exposes Files, deleted files and versions only, and hides personal content everywhere, to keep the PRD's promise that personal folders are never seen by others (PRD FR-13).
- **Self-offboarding**: nobody can create or edit a plan in which they are the leaver, so the leaver cannot pick where their own files go or move the date.
- The cutoff check runs at least every 5 minutes on instances with working background jobs.
- The existing ownership transfer, share, group, out-of-office, notification, mail, activity and audit capabilities of Nextcloud are reused; the PRD's §9 component list and the HR endpoint paths in PRD §8 are inputs for the implementation plan.
- The feature ships as a bundled app enabled by default in Nextcloud 36, with the Offboarding admin section delegable.
- Deleting accounts, groupware data beyond the out-of-office reply, rehiring flows and multi-step approval are out of scope (PRD §4).
- Success criteria SC-006 to SC-008 are measured through design-partner feedback and opted-in telemetry.
