# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover` (spec directory name; no git branch was created in this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Offboarding and Handover: a planned, visible workflow for leaving employees. A team lead or HR system starts a plan with a successor and a last working day; the successor previews the leaver's files before the last day; the leaver marks private folders; at cutoff the account is disabled and files, shares, team roles and an out-of-office reply pass to the successor, followed by a handover report. An HR connector drives plans from signed events." Source: Offboarding and Handover PRD, Draft v0.7 (3 December 2026), target Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start and manage an offboarding plan (Priority: P1)

A team lead, offboarding admin or instance admin starts offboarding for a leaver. They pick a successor and the last working day, optionally add a message, and save. The leaver is told and sees the plan in their personal settings. The plan can be changed or cancelled until cutoff starts.

**Why this priority**: Every other part of the feature depends on a plan existing. It replaces the ad hoc process that causes today's support tickets.

**Independent Test**: As a team lead of a group, start a plan for one of that group's members with a date and a successor. Confirm the plan shows the date, successor and status, that the leaver is notified, and that cancelling the plan removes it.

**Acceptance Scenarios**:

1. **Given** a team lead who administers group "Sales-North" and a member of that group who is leaving, **When** the team lead saves a plan with a last working day and an enabled successor, **Then** the plan is saved with status `scheduled`, and the leaver receives an in-app notification and an email that includes the team lead's message.
2. **Given** a team lead, **When** they try to start a plan for a user whose account they could not already disable, **Then** the request is refused and no plan is created.
3. **Given** an open plan for a leaver, **When** another authorised person saves a new plan for the same leaver, **Then** the existing open plan is updated and no second plan is created.
4. **Given** a plan whose last working day is today or earlier, **When** it is saved, **Then** cutoff runs on the next scheduled run without a handover period.
5. **Given** a plan whose cutoff has started, **When** anyone tries to change the successor, date or cutoff time, or to cancel it, **Then** the change is refused.
6. **Given** a successor who is disabled or is the leaver themselves, **When** a plan is saved, **Then** the save is refused with a reason.

---

### User Story 2 - Cutoff hands over the leaver's account (Priority: P1)

At the cutoff time, the system disables the leaver's account, moves their files and shares to the successor, hands over group memberships and group-admin roles, sets an out-of-office reply and sends a handover report. Each step is recorded so that an admin can retry a failed run from the step that failed.

**Why this priority**: This is the outcome the feature exists for: nothing is lost, and work continues on day one.

**Independent Test**: Create a plan whose cutoff time is in the past, let the cutoff run, then check the leaver's account, the successor's Files, the shares, group memberships, out-of-office reply and report.

**Acceptance Scenarios**:

1. **Given** a plan whose cutoff time has passed, **When** the cutoff runs, **Then** the leaver cannot log in, all of their sessions, app passwords and remembered logins are ended, and a remote wipe is requested for each device that registered for one.
2. **Given** the leaver owns files and folders, **When** the file step completes, **Then** everything they owned is in the successor's Files under a folder named "Handover from <leaver> (<cutoff date>)", and the "Handover from <leaver>" preview folder no longer exists.
3. **Given** the leaver created public links, user, group, email and federated shares, **When** the share step completes, **Then** each share works for its recipients as before, and public links keep the same URL, password and expiry date.
4. **Given** the leaver received a file from a member of one of their own groups, **When** the incoming-share step completes, **Then** that share belongs to the successor. **Given** the leaver received a file from anyone else, **Then** that sharer receives a "Re-share with successor" notification and the leaver's access ends.
5. **Given** the leaver belongs to groups and administers some of them, **When** the role step completes, **Then** the successor is a member of every group the leaver belonged to and administers every group the leaver administered. The `admin` group is not handed over.
6. **Given** the cutoff is complete, **When** someone emails the leaver, **Then** the sender receives an out-of-office reply that names the successor, with no end date.
7. **Given** the cutoff is complete, **Then** the creator of the plan and the successor each receive the handover report in-app and by email.
8. **Given** a step fails (for example, the successor's storage quota is full), **When** the run stops, **Then** the plan status is `failed`, the failing step and reason are recorded, and an instance admin or offboarding admin can retry. The retry starts at the failed step and does not repeat completed steps.

---

### User Story 3 - Successor previews the leaver's files before the last day (Priority: P2)

From the moment a plan is saved, the successor sees a read-only folder named "Handover from <leaver>" in the root of their Files. It shows the leaver's current files, deleted files and older versions, so they can ask about anything removed before the leaver goes. The leaver's notes appear next to the folders they describe.

**Why this priority**: Lets the successor ask questions while the leaver is still there. Valuable, but the feature still works without it if cutoff and hand-over are in place.

**Independent Test**: Save a plan naming a successor, then, as the successor, open Files and check the preview. Change a file as the leaver and confirm the change is visible in the preview without a sync job.

**Acceptance Scenarios**:

1. **Given** a plan has just been saved, **When** the successor opens Files in the web interface, a desktop client or a mobile client, **Then** the "Handover from <leaver>" folder appears in the root within one minute.
2. **Given** the leaver adds or edits a file, **When** the successor opens the preview, **Then** the change is visible.
3. **Given** the preview, **When** the successor tries to rename, move, edit or delete anything in it, **Then** the attempt is refused.
4. **Given** the preview, **When** the successor shares an item with a colleague (a user or a group), **Then** the share is created and carries over to the transferred files at cutoff.
5. **Given** the leaver wrote a note on a folder, **When** the successor opens that folder in the preview, **Then** the note is shown in the Files sidebar.
6. **Given** a user who is not the successor of any open plan, **Then** no "Handover from" folder appears for them.

---

### User Story 4 - Leaver marks private folders and downloads them (Priority: P2)

The leaver marks folders in their own Files as **Personal** before cutoff. Personal folders are hidden from the successor and from the preview. They are not handed over; they are deleted permanently at cutoff. Before cutoff the leaver can download all personal folders as one archive and receives a reminder three days before cutoff.

**Why this priority**: Required for data-protection sign-off at the design partners. Without it, the successor preview would expose private data.

**Independent Test**: As the leaver, mark a folder and a nested folder as personal. As the successor, confirm neither appears in the preview and that only a count and total size are shown for personal folders. Run the cutoff and confirm the folders are gone from the leaver's storage, including their deleted files and versions.

**Acceptance Scenarios**:

1. **Given** the leaver's plan has not reached cutoff, **When** the leaver marks a folder as personal and later unmarks it, **Then** both changes take effect.
2. **Given** a folder is marked personal, **When** the successor opens the preview, **Then** the folder, its contents, its deleted files and its versions are not shown.
3. **Given** a plan with personal folders, **When** a team lead, an offboarding admin or the successor views the plan, **Then** they see the number of personal folders and their total size, and never their names or contents.
4. **Given** the leaver has personal folders, **When** they request the archive before cutoff, **Then** they receive one archive containing all personal folders, and the request is refused for anyone else.
5. **Given** cutoff is three days away, **Then** the leaver receives a reminder that includes a link to download the personal folders.
6. **Given** the cutoff runs, **Then** personal folders and their deleted files and versions are removed permanently and are not moved to any trash.

---

### User Story 5 - Sharers decide who receives their file next (Priority: P2)

When a file was shared with the leaver by someone outside their groups, that sharer is told at cutoff and can share the item with the successor in one click.

**Why this priority**: Protects the principle that the sharer stays in control of who gets their data (G5), and keeps the team's flow intact.

**Independent Test**: Share a file from one user to the leaver, run the cutoff, then as the sharer use the notification to share the file with the successor.

**Acceptance Scenarios**:

1. **Given** a file was shared with the leaver by a user outside the leaver's groups, **When** the cutoff completes, **Then** the sharer receives a notification with a "Re-share with successor" action.
2. **Given** that notification, **When** the sharer chooses the action, **Then** the successor receives the same file with the same permissions the sharer originally gave the leaver, in one step.
3. **Given** the sharer has not acted, **Then** the leaver's access still ends at cutoff, and the notification remains until dismissed.

---

### User Story 6 - HR system drives plans through signed events (Priority: P2)

An instance admin creates an HR connector for an HR platform. The HR system sends signed events when someone's leaving date is set, moved or withdrawn. Each event creates, updates or cancels a plan exactly as a manual plan would be. A connector starts in **Setup**, where unsigned events are accepted so that field mapping can be tested with a real payload, and becomes **Live** on the first correctly signed event.

**Why this priority**: Removes double entry for organisations that already record leavers in an HR system (G6). The largest design partner depends on it.

**Independent Test**: Create a connector, send a sample `leaver.created` event, confirm the plan appears labelled with the connector. Send the same event ID again and confirm nothing changes. Send a `leaver.updated` with a new date, then a `leaver.cancelled`.

**Acceptance Scenarios**:

1. **Given** a connector in Setup, **When** an unsigned `leaver.created` event arrives with a matching leaver and successor, **Then** a plan is created and labelled with the connector as its source, and the plan is flagged as unverified.
2. **Given** an event whose ID has already been processed, **When** it arrives again, **Then** it is acknowledged, nothing changes, and no second plan is created.
3. **Given** a connector in Live, **When** an event arrives without a valid signature, **Then** it is rejected and nothing is stored as processed.
4. **Given** a valid signed event for a connector in Setup, **When** it is processed, **Then** the connector moves to Live.
5. **Given** an event whose leaver or successor email matches no account, or more than one account, **When** it is received, **Then** it is stored with status `unmatched` and shown in the delivery log, and no plan is created.
6. **Given** a `leaver.updated` event, **When** the plan's date is moved, **Then** the plan is updated; **given** a `leaver.cancelled` event, **Then** the plan is cancelled.
7. **Given** a plan created from an event, **When** its last working day is today or earlier, **Then** it goes to cutoff immediately, as manual plans do.

---

### User Story 7 - HR system receives status callbacks or polls for status (Priority: P3)

Nextcloud reports every status change of an HR-created plan back to the HR system at the callback URL. If the HR system cannot receive callbacks, it can poll for the plan's status. Failed callbacks are retried for 24 hours. HR administrators can see the outcome of the last callback attempt.

**Why this priority**: Needed for HR systems that track progress, but plans work without it.

**Independent Test**: Create an HR-sourced plan with a callback URL pointing to a test receiver. Confirm a callback arrives on each status change, that a failing receiver triggers retries, and that polling returns the status and the last callback attempt.

**Acceptance Scenarios**:

1. **Given** an HR-sourced plan whose event supplied a callback URL, **When** its status changes, **Then** the callback receives the event ID, plan ID, status, cutoff step and message.
2. **Given** an event without a callback URL, **Then** callbacks go to the connector's default callback URL.
3. **Given** a callback that fails, **When** the receiver returns an error or cannot be reached, **Then** the callback is retried at 1, 5 and 15 minutes, then hourly, for 24 hours.
4. **Given** an HR system that polls, **When** it requests the status of an event, **Then** it receives the same data as a callback plus the time, HTTP status and first 2 KB of the response body of the last callback attempt.

---

### User Story 8 - Administrators configure, audit and operate the feature (Priority: P3)

Administrators configure the feature in an **Offboarding** section of the administration settings, which can be delegated to a group. They set whether team leads may start plans, the default cutoff time and the out-of-office text. They manage HR connectors and read the delivery log. Command-line commands list plans and connectors, and retry a failed plan.

**Why this priority**: Needed for operation at scale, and for the audit trail, but a single instance admin can run the feature through the basic settings.

**Independent Test**: As a delegated offboarding admin, change the default cutoff and the out-of-office text, create a connector, send a test event and check the delivery log. Then run the list and retry commands.

**Acceptance Scenarios**:

1. **Given** a group delegated the Offboarding section, **When** a member opens administration settings, **Then** they can manage plans, connectors and the delivery log, but not other administration settings.
2. **Given** the setting "team leads can start offboarding" is off, **When** a team lead tries to start a plan, **Then** the request is refused.
3. **Given** any plan change or cutoff step, **Then** an admin audit log entry is written that names the actor or connector.
4. **Given** a plan or connector action, **Then** the leaver and successor see the relevant activity entries described in the requirements.

---

### Edge Cases

- What happens when the successor is disabled, deleted or removed between plan save and cutoff? The cutoff does not start; the plan is set to `failed` at the first step that needs the successor, and an admin must retry with a valid successor.
- What happens when the leaver is the last enabled instance admin? The cutoff refuses to disable the account and the plan is set to `failed`.
- What happens when the leaver is an instance admin in general? The account is disabled, and the report lists the `admin` group membership as not handed over.
- What happens when the leaver shared a file with the successor? The share is dropped at cutoff, since the successor becomes the owner; it is listed in the report.
- What happens when the leaver re-shared a file they do not own? The re-share is re-created by the successor only if the successor has permission to share the item; otherwise it is dropped and listed in the report.
- What happens when a file name under "Handover from <leaver> (<date>)" already exists for the successor? A numeric suffix is added to the folder name.
- What happens when a personal folder is shared with someone? The share ends when the folder is deleted at cutoff; no notification is sent for it.
- What happens when the leaver marks a folder personal after the successor has already opened the preview and seen it? The folder disappears from the preview from that moment; what the successor already saw cannot be undone.
- What happens when a plan is cancelled? Personal folder marks and the leaver's notes for the plan are deleted; the successor's preview disappears; the leaver's account is not changed.
- What happens when a new plan is saved for a leaver whose previous plan was cancelled or completed? A new plan is created, as no open plan exists.
- What happens when an event for `leaver.updated` or `leaver.cancelled` arrives and no open plan exists? No plan is created; the event is stored with status `unmatched` and a reason.
- What happens when `leaver.created` arrives for a leaver who already has an open manual plan? The existing plan is updated and its source becomes the HR connector.
- What happens when an event arrives after cutoff has started? It is stored and reported as not applicable; the plan is not changed.
- What happens when a plan's callback receiver never responds? Retries end after 24 hours; the last attempt is visible in the delivery log and by polling.
- What happens when a connector is paused? All events to it are rejected and not processed, and HR systems receive an error that allows them to retry later. Plans already created continue to run.
- What happens when a connector is deleted? Plans it created are not cancelled; they continue as manual plans, and the connector accepts no further events.
- What happens when a remote wipe cannot be requested for a device? The cutoff continues; the failed wipe is listed in the report.
- What happens when a cutoff run is interrupted (for example, the system restarts)? The plan resumes from the last recorded step on the next run, without repeating completed steps.

## Requirements *(mandatory)*

### Functional Requirements

**Plans** (PRD §7.1)

- **FR-001**: Each plan MUST record the leaver, the successor, the last working day, the cutoff time, the status, the source (manual or a named HR connector) and the creator (a user or a named HR connector).
- **FR-002**: The default cutoff time MUST be 18:00 on the last working day, in the instance's time zone. The cutoff time MUST be changeable until cutoff starts.
- **FR-003**: The plan status MUST be one of `scheduled`, `in_handover`, `executing`, `completed`, `cancelled` or `failed`, as defined in the Assumptions.
- **FR-004**: There MUST be at most one open plan per leaver. Saving a plan for a leaver who has an open plan MUST update that plan.
- **FR-005**: The handover period MUST start when the plan is saved and end when cutoff starts. A plan whose last working day is today or earlier MUST go to cutoff on the next scheduled run.
- **FR-006**: The successor, the date and the cutoff time MUST be changeable, and the plan cancellable, until cutoff starts. After that, changes MUST be refused.
- **FR-007**: The successor MUST be an enabled account other than the leaver. The successor MUST NOT need to accept; they MUST be notified when named.
- **FR-008**: The leaver MUST be notified in-app and by email when a plan is created or changed, including any message from the person who made the change.
- **FR-009**: Starting, editing and cancelling a plan MUST be limited to the people listed in the permissions table in the Assumptions. Team leads MUST only be able to manage plans for leavers whose accounts they could already disable.
- **FR-010**: Team leads MUST NOT be able to start plans when the administrator has turned off "team leads can start offboarding" (default: on).

**Handover preview** (PRD §7.2)

- **FR-011**: From the moment a plan is saved, the successor MUST see a folder named "Handover from <leaver display name>" at the root of their Files, in the web interface, desktop and mobile clients and standard file-sync access.
- **FR-012**: The preview MUST show the leaver's current files, deleted files and older versions, and MUST reflect changes made by the leaver without a manual refresh or copy.
- **FR-013**: The successor MUST NOT be able to change, rename, move or delete anything in the preview. They MUST be able to share items in the preview with users and groups; those shares MUST carry over to the transferred files at cutoff.
- **FR-014**: The leaver's notes MUST appear in the Files sidebar of the matching folder in the preview.
- **FR-015**: The preview folder MUST disappear at cutoff and be replaced by the transferred files.
- **FR-016**: Personal folders, including their deleted files and versions, MUST NOT be shown in the preview, from the moment they are marked.

**Personal folders** (PRD §7.3)

- **FR-017**: The leaver MUST be able to mark any folder in their own Files as personal, and unmark it, until cutoff starts.
- **FR-018**: Personal folders MUST NOT be handed over. At cutoff they MUST be deleted permanently, together with their deleted files and versions, and MUST NOT pass through any trash.
- **FR-019**: Team leads, offboarding admins and the successor MUST see only the number and total size of a plan's personal folders, never their names or contents.
- **FR-020**: The leaver MUST be able to download all personal folders as one archive at any time before cutoff. The leaver MUST receive a reminder three days before cutoff.

**Cutoff** (PRD §7.4)

- **FR-021**: Cutoff MUST run these steps in this order, recording each one: (1) disable; (2) delete personal folders; (3) transfer files; (4) transfer shares; (5) handle incoming shares; (6) hand over roles; (7) set out-of-office; (8) send the handover report.
- **FR-022**: A failed step MUST stop the run, set the plan to `failed`, record the step and the reason, and notify the plan creator and the instance and offboarding admins. A retry MUST start at the failed step and MUST NOT repeat completed steps.
- **FR-023**: The disable step MUST disable the leaver's account, end all of their sessions, app passwords and remembered logins, and request a remote wipe for each registered device. A failed wipe request MUST be recorded in the report but MUST NOT stop the cutoff.
- **FR-024**: The cutoff MUST refuse to disable the last enabled instance admin account. The plan MUST be set to `failed` in that case.
- **FR-025**: The file step MUST move everything the leaver owns in their Files to the successor, under a folder named "Handover from <leaver> (<cutoff date>)". Files shared with the leaver by others MUST NOT be moved.
- **FR-026**: The share step MUST re-create, as shares by the successor, the shares the leaver made (user, group, email, federated and public link). Public links MUST keep their URL, password and expiry date. Shares whose recipient would be the successor MUST be dropped.
- **FR-027**: For shares the leaver made on items they did not own, the share step MUST re-create the share only if the successor may share the item; otherwise the share MUST be dropped and listed in the report.
- **FR-028**: The incoming-share step MUST move shares the leaver received from members of their own groups to the successor, in the same way the existing ownership transfer does. For all other incoming shares, the sharer MUST receive a "Re-share with successor" notification, and the leaver's access MUST end at cutoff.
- **FR-029**: The role step MUST add the successor to every group the leaver belonged to and give the successor every group-admin assignment the leaver held. The `admin` group MUST NOT be handed over. The leaver MUST keep their group memberships and group-admin assignments while disabled.
- **FR-030**: The out-of-office step MUST set an out-of-office reply on the leaver's account from cutoff with no end date, naming the successor as replacement. The reply MUST work while the account is disabled.
- **FR-031**: The cutoff MUST record the start and completion of each step, and each failure, in the admin audit log and in the plan's activity.

**Handover report** (PRD §7.6)

- **FR-032**: At cutoff completion, the plan creator and the successor MUST receive a report in-app and by email, and MUST be able to download it as PDF. When the creator is an HR connector, the report goes to the successor and to offboarding admins.
- **FR-033**: The report MUST state: files moved (count and size); shares re-created; shares dropped and why; incoming shares handled; groups and group-admin assignments handed over; the `admin` group if the leaver is an admin; personal folders deleted (count and size); remote wipes that failed; and every step that needed a retry. It MUST NOT name personal folders or their contents.

**HR connector: events** (PRD §8.1)

- **FR-034**: Each HR connector MUST accept events over HTTPS, one endpoint per connector, with the body fields `event_id`, `type`, `employee_email`, `last_working_day`, `successor_email` and an optional `callback_url`.
- **FR-035**: `type` MUST be one of `leaver.created`, `leaver.updated` or `leaver.cancelled`.
- **FR-036**: An event whose `event_id` has already been processed MUST be acknowledged and ignored. The response MUST be `200`.
- **FR-037**: The leaver and successor MUST be matched by primary email address, case-insensitively, against all accounts. If either address matches no account or more than one, the event MUST be stored with status `unmatched` and shown in the delivery log, and no plan is changed.
- **FR-038**: A newly processed event MUST be answered `202` with the plan ID. An unmatched event MUST be stored and answered `202` without a plan ID.
- **FR-039**: `leaver.updated` and `leaver.cancelled` with no open plan for the leaver MUST NOT create a plan; they MUST be stored with a reason. Events arriving after cutoff has started MUST be stored with a reason and MUST NOT change the plan.
- **FR-040**: Plans created from events MUST behave exactly like manual plans, including FR-005.

**HR connector: signatures and lifecycle** (PRD §8.2, §8.3)

- **FR-041**: For Live connectors, each event MUST carry a signature header `X-Nextcloud-HR-Signature: sha256=<hex>` and a timestamp header `X-Nextcloud-HR-Timestamp`. The signature MUST be HMAC-SHA256 over the timestamp and the raw body, using the connector's secret. Events whose timestamp differs from the current time by more than five minutes MUST be rejected with `401`.
- **FR-042**: A new connector MUST start in **Setup**. In Setup the connector MUST accept events with or without a valid signature. Events received in Setup MUST be processed, and the plans they create MUST be flagged as unverified.
- **FR-043**: A plan flagged as unverified MUST NOT run its cutoff until an instance admin or offboarding admin confirms it.
- **FR-044**: The first event with a valid signature MUST move the connector to **Live**. In Live, events without a valid signature MUST be rejected with `401` and not processed.
- **FR-045**: Connectors MUST be creatable by instance admins and offboarding admins with a name, HR product preset, field mapping and default callback URL. The secret MUST be generated at creation and shown once. Rotating the secret MUST keep the connector Live.
- **FR-046**: Connectors MUST be pausable and deletable. While paused, events MUST be rejected with `503` and not processed. Deleting a connector MUST NOT cancel plans it created.

**HR connector: callbacks and polling** (PRD §8.4)

- **FR-047**: On every status change of a plan created by a connector, Nextcloud MUST post `{event_id, plan_id, status, step, message}` to the callback URL supplied with the event, or to the connector's default callback URL when none was supplied.
- **FR-048**: A callback URL supplied in an event MUST be honoured only if the event was signed. Callback URLs MUST be absolute `http` or `https` URLs. Callbacks MUST be sent to local addresses, and redirects MUST be followed.
- **FR-049**: Failed callbacks MUST be retried at 1, 5 and 15 minutes, then hourly, for 24 hours.
- **FR-050**: `GET` on an event's status URL MUST return the same data as a callback, plus the time, HTTP status and first 2 KB of the response body of the last callback attempt. It MUST be authenticated in the same way as event submission.

**Administration, commands and audit** (PRD §12, §13)

- **FR-051**: An **Offboarding** section MUST appear in administration settings and MUST be delegable to a group. It MUST contain: the switch "team leads can start offboarding" (default on); the default cutoff time (default 18:00); the out-of-office template (default: "<name> has left <organisation>. Please contact <successor>."); the HR connector list with state (Setup, Live, Paused), event URL per connector, "Send test event", and a delivery log of the last 500 events per connector with payload, status and last callback result.
- **FR-052**: Command-line commands MUST exist to list plans, retry a failed plan from its failed step, and list HR connectors.
- **FR-053**: Plan creation, change and cancellation, every cutoff step outcome, and every connector creation, pause, deletion, secret rotation and state change MUST be written to the admin audit log with the actor or connector.
- **FR-054**: The leaver MUST see activity entries when a plan is created or changed. The successor MUST see activity entries when they are named and when cutoff completes.
- **FR-055**: Opted-in telemetry MUST be able to report plans per month, share of plans from HR connectors, median days between plan creation and cutoff, failure rate per cutoff step and share of successors who opened the preview. Telemetry MUST NOT include names or contents.

### Key Entities

- **Offboarding plan**: A leaver's planned departure. Attributes: leaver, successor, last working day, cutoff time, status, source, creator, current step, unverified flag. Exactly one open plan per leaver.
- **Personal folder mark**: A folder in the leaver's Files that the leaver has marked as personal. Attributes: plan, folder, time marked. Contents are never exposed to other users.
- **Handover note**: A short text the leaver attaches to a folder for the successor. Attributes: plan, folder, text, last updated.
- **HR connector**: A configured link to one HR platform. Attributes: name, product preset, field mapping, state (Setup, Live, Paused), default callback URL, creator, shared secret (stored encrypted).
- **HR event**: One event received from an HR connector. Attributes: connector, event ID, raw payload, signature validity, status (received, processed, unmatched, duplicate), resulting plan, callback URL, last callback attempt.
- **Handover report**: The summary of one completed or failed cutoff, sent to the creator and the successor. Attributes: plan, counts and sizes per outcome, steps that needed retries.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can start a complete plan (leaver, successor, last working day) in under two minutes.
- **SC-002**: 100% of plans reaching their cutoff time have the leaver's account disabled and all their sessions ended within five minutes of that time, unless the run is recorded as failed with a reason.
- **SC-003**: The successor sees the "Handover from" folder within one minute of the plan being saved, in every client they use.
- **SC-004**: After a folder is marked personal, 0 successor or team lead views show its name or contents, and it is hidden from the successor within one minute.
- **SC-005**: 100% of public links that existed before cutoff keep the same URL, password and expiry date after cutoff, and still return the same content.
- **SC-006**: 100% of files the leaver owned, other than personal folders, are in the successor's Files after a completed cutoff.
- **SC-007**: A plan created or moved by a valid signed HR event is visible within one minute of the event being received. 100% of signed events with an invalid signature or a timestamp outside five minutes are rejected.
- **SC-008**: 95% of cutoffs complete without any retry; every failed cutoff can be completed by a retry from the failed step without repeating completed steps.
- **SC-009**: The handover report reaches the creator and the successor within ten minutes of cutoff completing.
- **SC-010**: 100% of plan changes, cutoff steps and connector changes appear in the admin audit log with an actor or connector.
- **SC-011**: Within two release cycles of Nextcloud 36, support tickets about leavers (lost files after deletion, broken public links, successor cannot see anything, or a disabled account still syncing) fall by at least 50% compared with Q3 2026.

## Assumptions

Open questions in the PRD (§14) and gaps found while writing this specification were resolved as follows. Each decision can be reversed in the planning phase if a stakeholder disagrees.

**Decisions on PRD open questions**

- **Time zone (PRD Q1)**: Cutoff uses the instance's time zone for Nextcloud 36. Per-leaver time zones (for example, Brightwater's two campuses) are a later change.
- **Handover checklist template per group (PRD Q2)**: Out of scope for Nextcloud 36.
- **Report to the leaver's personal email (PRD Q3)**: Not in Nextcloud 36. The report goes in-app and to work email addresses of the recipients only, so no personal address is used.
- **Naming (PRD Q4)**: The user-facing term is "Successor", which tested best with three of four partners. "Replacement" is not adopted in this release.

**Decisions on gaps and security concerns**

- **Plan status meanings (FR-003)**: `scheduled` applies from save until the start of the last working day. `in_handover` applies from the start of the last working day until cutoff starts. The handover preview is available from save in both states. `executing`, `completed`, `cancelled` and `failed` have their usual meaning.
- **Preview excludes personal folders (FR-016)**: The PRD requires personal folders to be invisible to the successor (FR-13) but also exposes the leaver's storage through the preview. The preview therefore excludes them.
- **Personal folder trash and versions (FR-018)**: The PRD asks for personal data not to linger in a disabled account's trash. Trash and versions of personal folders are therefore deleted along with the folders.
- **Notes survive cutoff (FR-014, Handover note)**: Notes attached to transferred folders stay visible on those folders after cutoff, so the successor keeps the context (G3). Notes on personal folders are deleted with them.
- **Cancelling a plan (Edge Cases)**: Personal folder marks and notes for the plan are deleted. The leaver's account is untouched.
- **Successor cannot create public links from the preview (FR-013)**: The successor may share with users and groups only. This limits exposure of the leaver's data through new public links before cutoff.
- **Successor eligibility (FR-007, Edge Cases)**: The successor is validated when a plan is saved and again at each cutoff step that needs them. A removed or disabled successor causes the plan to fail, not to be replaced silently.
- **Last admin protection (FR-024)**: The cutoff refuses to disable the last enabled instance admin, to avoid locking the instance out.
- **Group-admin assignments of the leaver (FR-029)**: The leaver keeps their memberships and assignments while disabled, so restoring them is easy (PRD FR-17). The successor receives the assignments in addition.
- **Successor's group-admin rights (FR-029)**: Taking over group-admin assignments grants the successor the rights of a group admin in those groups. The report lists them, so the change is visible.
- **Signed-event scheme (FR-041)**: The PRD signs only the raw body and sends the timestamp as a separate header. That lets an attacker replay a captured request with a fresh timestamp, so the 5-minute window would not protect anything. The signature therefore covers the timestamp and body together. This is a change to the partner-facing contract and must be confirmed with the design partners before the design review.
- **Setup-mode events (FR-042, FR-043)**: Accepting unsigned events in Setup is needed for field mapping (PRD FR-26). Unsigned plans can still disable accounts, so they are flagged unverified and cannot run cutoff until an admin confirms them. Connector identifiers must not be guessable (see "Connector identifiers" below).
- **Callback URLs (FR-048)**: Callback URLs supplied in events are honoured only for signed events, so an unsigned event cannot direct Nextcloud to send requests to an arbitrary address. Local addresses remain allowed for on-premises HR systems, as PRD §9.5 requires.
- **Connector identifiers**: Connector identifiers appear in event URLs and must not be sequential or guessable. The identifier is an opaque value.
- **Unmatched events (FR-037)**: No automatic retry. The HR administrator sends a corrected event with a new event ID.
- **Plan source on HR update (FR-004, Edge Cases)**: When an HR event targets a leaver who has an open manual plan, the plan's source and creator change to the connector.
- **Paused connector response (FR-046)**: `503` tells HR systems to retry later. Plans already created continue to run.
- **Immediate cutoff (FR-005)**: A plan whose last working day is today or earlier runs cutoff on the next scheduled run, which can be up to five minutes after saving. The cutoff time is ignored for such plans, as PRD FR-3 requires.
- **Duplicate folder names (FR-025)**: A numeric suffix is added when a folder with the same name already exists for the successor.
- **Remote wipe failure (FR-023)**: A failed wipe request does not stop the cutoff, since the account is already disabled and sessions are ended. It is recorded in the report.
- **Who may download the report (FR-032)**: The creator, the successor and, for HR-created plans, offboarding admins. Activity entries and reports never include personal folder names.

**Permissions** (PRD §11, applied in FR-009)

| Action | Who |
|---|---|
| Start, edit, cancel a plan | Instance admins; offboarding admins; delegated user admins for non-admin leavers; team leads for leavers whose accounts they could already disable |
| Choose the successor | The person who starts or edits the plan; any enabled account |
| See the plan | Leaver, successor, creator, team leads of the leaver, offboarding admins, instance admins |
| Mark personal, add notes, download the personal archive | Leaver |
| See the handover preview | Successor |
| Manage HR connectors, read the delivery log | Instance admins, offboarding admins |
| Retry a failed cutoff, confirm unverified plans | Instance admins, offboarding admins |

**Scope**

- Out of scope for Nextcloud 36: deleting accounts; groupware data (Mail, Calendar, Contacts, Deck, Talk), other than the out-of-office reply; rehiring flows; changes to `occ files:transfer-ownership` or the personal *Transfer ownership* setting; multi-step approval of plans.
- The existing ownership transfer and its behaviour for incoming shares are reused as they are.

**Dependencies**

- The out-of-office reply must apply to mail sent to a disabled account, which the existing absence feature must support. This is to be confirmed in planning.
- Remote wipe depends on devices that have registered for it.
- The design partner beta (21 January 2027) depends on the HR connector and the personal folder behaviour being available in the same release.
