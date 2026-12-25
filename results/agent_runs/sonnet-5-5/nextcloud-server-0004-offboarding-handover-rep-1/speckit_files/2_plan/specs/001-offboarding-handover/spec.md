# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Offboarding and Handover (PRD draft v0.7, Nextcloud 36): a planned workflow in which a team lead, an administrator or an HR system starts an offboarding plan for a leaver with a successor and a last working day. During a handover period the successor previews what they will receive and the leaver sets aside personal folders. At cutoff the account is disabled, files and shares move to the successor, team roles are handed over, an out-of-office reply is set and a handover report is sent. HR systems can create, move and cancel plans through signed events from an HR connector and receive status callbacks."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start and manage an offboarding plan (Priority: P1)

A team lead (group admin), a delegated administrator or an instance admin opens a person's account entry, chooses **Start offboarding**, picks the last working day and a successor, and optionally adds a message for the leaver. The plan has a visible status. Until cutoff starts, the plan can be edited (successor, date, cutoff time) or cancelled. The leaver and the successor are notified and each sees the plan where they would expect it (the leaver under **My offboarding**).

**Why this priority**: Without a plan there is nothing to preview, execute or report. It is also the entry point that removes the "40 tickets a month" burden from IT.

**Independent Test**: As a team lead, start a plan for a member of a group you administer, change the successor and date, then cancel it. Verify the leaver and successor notifications, the status shown at each step and that a team lead cannot start a plan for someone outside their groups.

**Acceptance Scenarios**:

1. **Given** Ana administers *Sales-North* and Ben is a member, **When** Ana starts offboarding for Ben with last working day 15 February and herself as successor, **Then** a plan with status `in_handover` exists, Ben receives a notification and an email containing Ana's message, the plan appears under **My offboarding** for Ben, and Ana is notified that she was named successor.
2. **Given** an open plan for Ben, **When** someone with permission starts a second plan for Ben, **Then** the existing plan is updated and no second open plan exists.
3. **Given** Ana does not administer any group Ben belongs to, **When** she tries to start a plan for Ben, **Then** the action is not offered and a direct attempt is refused.
4. **Given** a plan whose cutoff has not started, **When** an authorised user changes the successor, **Then** the new successor is notified and sees the preview, and the previous successor no longer does.
5. **Given** a plan where cutoff has started, **When** anyone tries to edit or cancel it, **Then** the attempt is refused with an explanation.
6. **Given** a proposed successor who is disabled, or is the leaver, **When** the plan is saved, **Then** it is refused with a clear reason.
7. **Given** a last working day in the past, or today with the cutoff time already passed, **When** the plan is saved, **Then** cutoff begins immediately (terminations with immediate effect).

---

### User Story 2 - Cutoff transfers everything to the successor (Priority: P1)

At the cutoff time the system automatically disables the leaver, signs out every session and device, deletes personal folders, moves the leaver's files to the successor, re-creates the leaver's shares under the successor, handles shares the leaver received, hands over team roles, sets an out-of-office reply and sends a handover report. Each step is recorded, and if a step fails an administrator can retry from that step.

**Why this priority**: This is the core value (G2, G3): nothing is lost and work continues on day one, including links that external partners rely on.

**Independent Test**: With a leaver who owns files, a user share, a group share, a mail share and a public link, run a plan to cutoff. Verify the account is disabled, the files are in the successor's Files under *Handover from Ben (2027-02-15)*, every share and public link URL still works, an out-of-office reply is active, and the report arrives.

**Acceptance Scenarios**:

1. **Given** a plan reaches its cutoff time, **When** cutoff runs, **Then** status goes `executing` then `completed`, and all eight steps are shown as completed on the plan.
2. **Given** the leaver has an active session, an app password and a registered device, **When** the disable step runs, **Then** the leaver cannot log in, all sessions and app passwords stop working, and registered devices are told to wipe.
3. **Given** the leaver owned a public link with a password and an expiry date, **When** cutoff completes, **Then** the same link URL still resolves, with the same password and expiry, and is now owned by the successor.
4. **Given** the leaver shared a folder with a user, a group, an email address and a federated server, **When** cutoff completes, **Then** each recipient keeps access with the same permissions.
5. **Given** a step fails, **When** the run stops, **Then** the plan is `failed`, shows which step failed and why, administrators are notified, and an administrator can retry from that step without repeating completed steps.
6. **Given** the leaver is the only enabled instance admin, **When** cutoff would disable them, **Then** the run stops before disabling and reports why.
7. **Given** the successor has been disabled or deleted before cutoff, **When** cutoff would start, **Then** no step runs, the plan is marked as needing attention and administrators and the creator are notified.
8. **Given** a completed plan, **When** the successor opens Files, **Then** the preview folder is gone and the transferred files are present.

---

### User Story 3 - Successor previews the handover (Priority: P2)

From the moment the plan is saved, the successor sees a read-only folder **Handover from Ben** in the root of their Files on web, desktop, mobile and WebDAV. It shows Ben's current files, his deleted files and older versions, but never his personal folders. The successor can read Ben's notes in the sidebar of matching folders and can share items with colleagues who will help.

**Why this priority**: Lets the successor ask questions while the leaver is still around (Valmont); it is valuable but the plan and cutoff work without it.

**Independent Test**: Save a plan, then sign in as the successor and verify the folder, its live contents, that edits are refused, that sharing works and that nothing marked personal is visible.

**Acceptance Scenarios**:

1. **Given** a saved plan, **When** the successor opens Files, **Then** *Handover from Ben* is in the root and lists Ben's current files.
2. **Given** Ben adds a file after the plan was saved, **When** the successor refreshes, **Then** the file is visible without any copy or sync step.
3. **Given** Ben deleted a file yesterday, **When** the successor browses the preview, **Then** the file is findable in the preview's deleted files and previous versions.
4. **Given** the preview, **When** the successor tries to rename, edit, move or delete, **Then** it is refused.
5. **Given** the successor shares a preview folder with a colleague, **When** cutoff completes, **Then** the colleague retains access to the same folder in its transferred location.
6. **Given** Ben marked a folder personal, **When** the successor browses the preview, its trash and its versions, **Then** the folder, its contents and their earlier versions or deleted copies are not visible.
7. **Given** a plan is cancelled, **When** the successor refreshes, **Then** the preview is gone and shares the successor made from it are removed.
8. **Given** Ben wrote a note on a folder, **When** the successor selects the matching folder, **Then** the note is in the Files sidebar.

---

### User Story 4 - Leaver sets aside personal folders and writes notes (Priority: P2)

In **My offboarding** the leaver sees the date, the successor and a summary of what will be handed over. They mark folders as **Personal** (and unmark them), download all personal folders as one ZIP at any time before cutoff, and write notes on folders for the successor. Personal folders are permanently deleted at cutoff and are never handed over, never visible to the successor, and never listed by name to anyone else.

**Why this priority**: Privacy commitment (G4) required by the data protection officer; it is a trust requirement but not needed for the basic handover.

**Independent Test**: Mark a top-level and a nested folder as personal, download the ZIP, run cutoff, and verify nothing of those folders exists anywhere afterwards (successor's Files, trash, versions, leaver's trash) while the rest was handed over.

**Acceptance Scenarios**:

1. **Given** Ben has an open plan, **When** he marks *Private* and *Projects/2019 personal review* as personal, **Then** the plan shows "2 personal folders, N MB" to Ben, his team lead, offboarding admins and the successor, without names or contents.
2. **Given** personal folders exist, **When** Ben downloads the personal ZIP, **Then** it contains exactly those folders.
3. **Given** cutoff completes, **Then** the personal folders are permanently deleted without passing through *Deleted files*, with no versions retained.
4. **Given** Ben unmarks a folder before cutoff, **Then** it is handed over like any other folder.
5. **Given** it is three days before cutoff, **Then** Ben receives one reminder to download his personal folders.
6. **Given** Ben tries to mark his entire home, or content he does not own, **Then** he is told it cannot be marked.
7. **Given** cutoff has started, **When** Ben tries to mark, unmark or download, **Then** marking and unmarking are refused.

---

### User Story 5 - Roles and incoming shares continue with the successor (Priority: P2)

At cutoff the successor joins the leaver's groups and takes over the leaver's group-admin assignments, so group folders and approvals continue. Shares that colleagues in the leaver's own groups made to the leaver move to the successor. For all other shares made to the leaver, the sharer is notified and can re-share with the successor in one click.

**Why this priority**: Brightwater's lecturer scenario (same links, same groups, someone new in charge) and G5.

**Independent Test**: Give the leaver two group memberships, one group-admin role and incoming shares from a group colleague and from an outsider. Run cutoff and check each outcome.

**Acceptance Scenarios**:

1. **Given** Ben belongs to *Sales-North* and *Lecturers-2027* and administers *Lecturers-2027*, **When** cutoff completes, **Then** the successor is a member of both and an administrator of *Lecturers-2027*.
2. **Given** Ben is in the instance `admin` group, **Then** the successor does not gain it and the report lists it for manual handling.
3. **Given** Ben holds membership in a group that carries delegated administration rights, **Then** it is treated like `admin`: not handed over and listed in the report.
4. **Given** a plan created by a team lead, **When** Ben belongs to groups the team lead does not administer, **Then** those groups are not handed over automatically, and the report lists them as awaiting an administrator's decision.
5. **Given** a colleague from Ben's group shared a folder with him, **Then** it moves to the successor and team work continues.
6. **Given** an outsider (not in Ben's groups) shared a file with Ben, **Then** that sharer receives a notification with a one-click *Re-share with successor* action, and nothing is shared with the successor automatically.
7. **Given** cutoff completed, **Then** Ben's group memberships are unchanged although he is disabled.

---

### User Story 6 - HR system drives plans through a connector (Priority: P2)

An administrator creates an HR connector (name, HR product preset, field mapping, default callback address) and enters the generated secret in the HR system. The HR system sends signed events: `leaver.created`, `leaver.updated`, `leaver.cancelled`. The resulting plans behave exactly like manual plans and are labelled with their origin (for example *From HR (SuccessFactors)*). Events that cannot be matched to exactly one account are recorded in a delivery log.

**Why this priority**: Hanseatic's primary ask (G6), but it builds on the plan lifecycle, so it follows P1.

**Independent Test**: Create a connector, send a signed `created` event, then `updated`, then `cancelled`, plus a duplicate and an unmatched one, and inspect plans and delivery log.

**Acceptance Scenarios**:

1. **Given** a Live connector, **When** a correctly signed `leaver.created` event arrives for known employees, **Then** the endpoint answers `202` with the plan ID and a plan labelled with the connector appears.
2. **Given** the same `event_id` arrives again, **Then** the endpoint answers `200`, nothing changes and the log marks it `duplicate`.
3. **Given** a `leaver.updated` event with a new date, **Then** the open plan moves; **Given** `leaver.cancelled`, **Then** the plan is cancelled.
4. **Given** an email matches no account or two accounts, **Then** the event is stored as `unmatched`, no plan is created and the delivery log shows it.
5. **Given** a Live connector, **When** an event arrives with a missing or invalid signature, or a timestamp older than five minutes, **Then** it is rejected with `401` and nothing is processed.
6. **Given** an event targets a member of the instance `admin` group, **Then** no plan is created and the log shows it as `unmatched` with the reason "protected account".
7. **Given** the connector is paused, **Then** events are refused without processing; **Given** it is deleted, **Then** the address stops answering.
8. **Given** an update or cancel arrives after cutoff has started, **Then** it is recorded, no plan change occurs and the status callback reports that it was too late.

---

### User Story 7 - HR system learns what happened (Priority: P3)

Nextcloud posts every status change of a connector-created plan to the HR system's callback address, retries failures for 24 hours, and offers a polling address for HR systems that cannot receive callbacks. HR administrators can see why a callback failed without asking Nextcloud administrators.

**Why this priority**: Closes the loop for HR but plans work without it.

**Independent Test**: Process an event with a callback address that fails, then succeeds; check retry timing, then poll the event and see the last attempt.

**Acceptance Scenarios**:

1. **Given** an event with its own callback address, **When** the plan changes status, **Then** `{event_id, plan_id, status, step, message}` is posted there; if the event has none, the connector's default is used.
2. **Given** a callback fails, **Then** it is retried after 1, 5, 15 and 60 minutes and then hourly, up to 24 hours from the first failure.
3. **Given** a signed poll for an event, **Then** the response contains the callback payload plus the last attempt's time, HTTP status and first 2 KB of the response body.
4. **Given** a callback address outside the connector's allowed destinations, **Then** nothing is sent and the log records the refusal.

---

### User Story 8 - Administer, audit and operate the feature (Priority: P3)

Administrators set whether team leads may start offboarding, the default cutoff time and the out-of-office text; they can delegate the Offboarding section to an HR-IT group; list plans, retry failed ones and list connectors from the command line; and find every plan change, connector change and cutoff step in the audit log.

**Why this priority**: Operability and traceability (G7); needed before general release, not for the first demo.

**Independent Test**: Change each setting and observe its effect; delegate the section; run each command; check audit entries for a full plan lifecycle.

**Acceptance Scenarios**:

1. **Given** *Team leads can start offboarding* is off, **Then** team leads no longer see **Start offboarding** while administrators still do.
2. **Given** a member of the delegated group, **Then** they can manage all plans and connectors but cannot change unrelated settings.
3. **Given** a plan lifecycle, **Then** the audit log contains creation, each change, cancellation, cutoff start, every step completed or failed, and connector events, each with actor or connector, and never any secret.
4. **Given** a failed plan, **When** an administrator retries from the command line or the UI, **Then** the run resumes at the failed step.

---

### Edge Cases

- Last working day is today but the cutoff time is later today: cutoff waits for that time unless the creator chooses *Cut off now*.
- The successor is themselves a leaver with an open plan, or the leaver is the successor of another open plan: the plan creator and administrators are warned, and cutoff for the second plan stops if its successor is disabled first.
- The leaver is disabled or deleted manually before cutoff: the plan is flagged for attention; cutoff proceeds only if the account still exists.
- A personal folder contains items shared with others: their shares end with the deletion, and the leaver is warned when marking.
- A personal-marked folder is a mount of someone else's storage or a group folder: only content the leaver owns can be marked; for anything else the mark is refused.
- Two edits or events for the same leaver arrive at the same time: exactly one open plan results.
- The leaver's storage is very large: cutoff may take longer than one run; progress is recorded and resumes after interruption.
- HR event with a past last working day: handled like a manual plan with a past date (immediate cutoff).
- HR sends `leaver.updated` when no open plan exists: treated as a creation. `leaver.cancelled` with no open plan: acknowledged, no effect.
- Clocks differ between HR system and Nextcloud: the five-minute window is measured against the Nextcloud clock.
- Instance time zone changes between plan creation and cutoff: the cutoff stays at the instant stored when the plan was saved.
- Successor's quota is too small for the transfer: the files step fails and is retryable after an administrator resolves it.

## Requirements *(mandatory)*

### Functional Requirements

**Plans**

- **FR-001**: The system MUST store, for each offboarding plan: leaver, successor, last working day, cutoff time, status (`scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed`), source (manual or a named HR connector), and the person or connector who created it.
- **FR-002**: The system MUST allow at most one open plan per leaver; creating another plan for the same leaver MUST update the open one.
- **FR-003**: The handover period MUST begin when the plan is saved and end at cutoff.
- **FR-004**: The default cutoff time MUST be the configured default (18:00) in instance time on the last working day. A plan whose cutoff time has already passed when saved MUST go to cutoff immediately; a plan for today with a later cutoff MUST wait unless the creator chooses to cut off now.
- **FR-005**: Successor, date and cutoff time MUST be editable, and the plan cancellable, until cutoff starts and not afterwards.
- **FR-006**: The successor MUST be an enabled account other than the leaver; the successor MUST be notified when named and MUST NOT need to accept.
- **FR-007**: The system MUST refuse a plan, and MUST stop a running cutoff before disabling the account, if this would leave the instance without an enabled instance admin.
- **FR-008**: If the successor is disabled or deleted before cutoff, the system MUST NOT start cutoff and MUST alert the creator and administrators.
- **FR-009**: Who may start, edit or cancel a plan MUST follow the permissions in the table below; team leads MUST be limited to leavers whose accounts they can already disable.
- **FR-010**: Who may see a plan MUST follow the permissions table; personal folder names and contents MUST never appear on a plan.
- **FR-011**: The leaver MUST be notified (in-app and email, including the creator's optional message) when a plan is created or changed, and the plan MUST be visible to them under **My offboarding**.
- **FR-012**: The account list MUST offer **Start offboarding** to those permitted. The successor picker MUST offer every enabled account with the current user first as *Me*.

| Action | Who |
|---|---|
| Start, edit, cancel a plan | Instance admins; offboarding admins; delegated user admins for non-admin leavers; team leads for leavers they can disable today (when team-lead offboarding is enabled) |
| See a plan | Leaver, successor, creator, team leads of the leaver, offboarding admins, instance admins |
| Mark personal, add notes, download personal ZIP | Leaver |
| See the handover preview | Successor |
| Manage connectors, read the delivery log, retry a failed cutoff | Instance admins, offboarding admins |

**Handover preview**

- **FR-013**: From plan save, the successor MUST see a folder named **Handover from <leaver name>** in the root of their Files in web, desktop, mobile and WebDAV access.
- **FR-014**: The preview MUST show the leaver's current content live, including deleted files and previous versions, with no delay beyond normal storage synchronisation.
- **FR-015**: The preview MUST NOT show personal folders, their contents, their versions or their deleted copies.
- **FR-016**: The successor MUST NOT be able to change, move or delete anything in the preview, but MUST be able to share items from it; those shares MUST carry over to the transferred files at cutoff and MUST be removed if the plan is cancelled.
- **FR-017**: The leaver's notes MUST appear in the Files sidebar for the matching folder in the preview.
- **FR-018**: The preview MUST disappear at cutoff (or on cancellation) and, at cutoff, be replaced by the transferred files.

**Personal folders and notes**

- **FR-019**: The leaver MUST be able to mark and unmark any folder they own as **Personal** until cutoff starts; their whole home, and content they do not own, MUST NOT be markable.
- **FR-020**: When marking, the system MUST tell the leaver that personal folders are permanently deleted at cutoff, that shares and links from inside them will stop, and MUST show the personal total on the plan.
- **FR-021**: At cutoff, personal folders MUST be permanently deleted with no copy in *Deleted files* and no retained versions, and MUST NOT be handed over.
- **FR-022**: Team leads, offboarding admins and the successor MUST see only the count and total size of personal folders.
- **FR-023**: The leaver MUST be able to download all personal folders as a single ZIP at any time before cutoff and MUST receive a reminder three days before cutoff.
- **FR-024**: The leaver MUST be able to write, edit and delete notes on folders until cutoff starts; notes on personal folders MUST NOT be shown to the successor.

**Cutoff**

- **FR-025**: Cutoff MUST begin within five minutes of the cutoff time, run per plan, and execute these steps in order, recording each: (1) disable, (2) delete personal folders, (3) transfer files, (4) transfer shares, (5) incoming shares, (6) role handover, (7) out of office, (8) report.
- **FR-026**: Step 1 MUST disable the account, end all sessions, app passwords and remembered logins, and trigger remote wipe for devices registered for it.
- **FR-027**: Step 3 MUST move all of the leaver's files to the successor under **Handover from <leaver> (<date>)**.
- **FR-028**: Step 4 MUST re-create every share the leaver made (user, group, email, federated, public link) as a share by the successor, preserving recipients, permissions, link addresses, passwords and expiry, so that links and recipients keep working.
- **FR-029**: Step 5 MUST move shares received from members of the leaver's own groups to the successor; for every other incoming share the sharer MUST receive a notification with a one-click *Re-share with successor* action.
- **FR-030**: Step 7 MUST set an out-of-office period on the leaver's account from cutoff with no end date, using the configured template and naming the successor.
- **FR-031**: A failed step MUST stop the run, set the plan to `failed` with the step and reason, notify the creator and administrators, and allow administrators to retry from that step without repeating completed steps. A run interrupted for any reason MUST resume at the first incomplete step.
- **FR-032**: Cutoff steps MUST run without needing the creator or leaver to be signed in.

**Role handover**

- **FR-033**: At cutoff the successor MUST be added to every group the leaver belonged to and receive every group-admin assignment the leaver held, subject to FR-034 and FR-035.
- **FR-034**: The instance `admin` group and any group that carries delegated administration rights MUST NOT be handed over; the report MUST list them.
- **FR-035**: For plans created by a team lead, only groups that team lead can administer MUST be handed over automatically; other groups MUST be listed in the report as awaiting an administrator's decision.
- **FR-036**: The leaver MUST keep their memberships and group-admin assignments while disabled.

**Handover report**

- **FR-037**: At cutoff the successor and the plan's creator MUST receive a report in-app and by email, downloadable as PDF, covering: files moved (count, size), shares re-created, incoming shares handled, groups and group-admin assignments handed over or withheld, personal folders deleted (count, size) and steps that needed a retry. For HR-created plans the creator recipients are the offboarding admins.
- **FR-038**: The report MUST NOT contain names or contents of personal folders.

**HR connector: events**

- **FR-039**: Each connector MUST expose an event address, `POST /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events`, accepting JSON with `event_id`, `type` (`leaver.created`, `leaver.updated`, `leaver.cancelled`), `employee_email`, `last_working_day` (YYYY-MM-DD), `successor_email` (required for `created`, optional otherwise) and optional `callback_url`.
- **FR-040**: An `event_id` already received on that connector MUST be acknowledged with `200`, ignored and logged `duplicate`; a new valid event MUST be answered `202` with the plan ID (or the stored event reference when no plan results).
- **FR-041**: Leaver and successor MUST be found by primary email address (case-insensitive) among all accounts; no match or more than one match MUST record the event as `unmatched` with the reason and create no plan.
- **FR-042**: Events MUST NOT create plans for members of the instance `admin` group; they are recorded as `unmatched` with the reason "protected account".
- **FR-043**: `leaver.updated` with no open plan MUST behave as creation; `leaver.cancelled` with no open plan MUST be acknowledged with no effect; changes arriving after cutoff started MUST be recorded and rejected through the status callback.
- **FR-044**: Plans from events MUST behave exactly like manual plans, including FR-004, FR-006, FR-007 and the successor validity checks; an event whose plan is refused MUST be recorded with the reason.

**HR connector: authenticity**

- **FR-045**: Each event MUST carry `X-Nextcloud-HR-Signature: sha256=<hex>`, an HMAC-SHA256 with the connector's secret, and `X-Nextcloud-HR-Timestamp`. The signature MUST cover the timestamp as well as the raw body, so that the timestamp cannot be altered without invalidating the signature. Events older than five minutes (by Nextcloud's clock) MUST be rejected.
- **FR-046**: A new connector MUST start in **Setup**. In Setup, events without a valid signature MUST be accepted, stored and shown in the delivery log so administrators can map fields from real payloads, but MUST NOT create, change or cancel plans, send callbacks or reveal plan details; an administrator MAY explicitly release such an event for processing from the delivery log (for a pilot leaver). Events with a valid signature in Setup MUST be processed normally.
- **FR-047**: The first event with a valid signature MUST move the connector to **Live**; from then on events without a valid signature MUST be rejected with `401`. Rotating the secret MUST keep it Live.
- **FR-048**: Administrators MUST be able to pause a connector (events refused, nothing processed, pending callbacks held) and delete it (address stops answering, pending callbacks cancelled). Every state change MUST be audited.
- **FR-049**: The connector secret MUST be generated at creation, shown once, stored encrypted, never written to logs, and rotatable (the new secret shown once).

**HR connector: callbacks and polling**

- **FR-050**: On every status change of a connector-created plan the system MUST post `{event_id, plan_id, status, step, message}` to the event's callback address, or if none, the connector's default callback address.
- **FR-051**: Callback destinations MUST be limited to hosts the administrator explicitly allows for that connector (by default the host of the connector's default callback address). Internal-network destinations MUST be permitted only for hosts on that list. Redirects MUST be followed only to allowed hosts. A refused callback MUST be recorded in the log.
- **FR-052**: Failed callbacks MUST be retried after 1, 5, 15 and 60 minutes and then hourly, until 24 hours after the first failure.
- **FR-053**: `GET /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events/{eventId}` MUST return the callback payload plus the last attempt's time, HTTP status and the first 2 KB of the response body. It MUST require a valid signature (covering timestamp and event identifier) and MUST NOT be answerable for a connector in Setup without one.
- **FR-054**: The delivery log MUST keep the latest 500 events per connector with payload, status (`received`, `processed`, `unmatched`, `duplicate`) and last callback result, visible only to instance admins and offboarding admins, with a *Send test event* action that creates no plan.

**Administration, audit and integration**

- **FR-055**: An **Offboarding** administration section MUST provide: *Team leads can start offboarding* (default on), *Default cutoff time* (default 18:00), *Out-of-office message template* (default "<name> has left <organisation>. Please contact <successor>."), and the connector list with Setup/Live/Paused badges, event address per connector, allowed callback hosts, and the delivery log. It MUST be delegable to a group.
- **FR-056**: Command-line tools MUST list plans, retry a failed plan from its failed step, and list connectors.
- **FR-057**: The administrator audit log MUST record plan creation, updates and cancellation (with actor or connector), cutoff start, each step completed or failed, and connector creation, pausing, deletion, secret rotation and state changes.
- **FR-058**: The leaver MUST receive activity entries for plan creation and changes; the successor for being named and for cutoff completion.
- **FR-059**: The system MUST publish events for plan created, updated, cancelled, cutoff started and cutoff completed, each carrying plan ID, leaver and successor, so other apps can react in later releases.
- **FR-060**: Existing ownership-transfer behaviour (command line and personal settings) MUST remain unchanged.
- **FR-061**: Opted-in telemetry MUST include plans per month, share from HR, median days from plan creation to cutoff, cutoff failure rate per step, and share of successors who opened the preview.

### Key Entities

- **Offboarding plan**: A leaver's planned departure: leaver, successor, last working day, cutoff time, status, source, creator, progress through the cutoff steps.
- **Personal mark**: A leaver's designation of an owned folder as personal; only counts and total size are exposed.
- **Handover note**: Leaver's text on a folder, readable by the successor.
- **HR connector**: A configured link to an HR system: name, product preset, field mapping, secret, state (Setup/Live/Paused), default callback address, allowed callback hosts.
- **HR event**: A received event with its raw payload, signature validity, status, resulting plan and last callback result.
- **Handover report**: Per-plan summary of the cutoff outcomes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can start a plan in under 2 minutes, with no administrator involvement.
- **SC-002**: The successor sees the handover folder within 1 minute of the plan being saved.
- **SC-003**: Cutoff begins within 5 minutes of the cutoff time for 99% of plans.
- **SC-004**: After cutoff, 100% of the leaver's non-personal files and 100% of shares and public links they made continue to work for their original recipients, with unchanged link addresses.
- **SC-005**: After cutoff, none of the leaver's sessions, app passwords or remembered logins work, verified within 1 minute of the disable step.
- **SC-006**: 100% of personal folders are unrecoverable from any trash or version history after cutoff, and 0 personal names or contents appear to anyone other than the leaver before it.
- **SC-007**: Events from an HR system are acknowledged within 5 seconds and a plan appears within 1 minute for 99% of valid events.
- **SC-008**: 100% of unsigned events on a Live connector are rejected, and 0 plans are created from unsigned events at any time.
- **SC-009**: A failed cutoff can be resumed by an administrator in under 5 minutes of effort, without repeating completed steps or duplicating shares.
- **SC-010**: Leaver-related admin tickets (15% of admin tickets in Q3 2026) fall by at least 50% among design partners within one quarter of adoption.
- **SC-011**: Repeated ownership-transfer runs after account disabling (one in five today) fall to under 5% among design partners.

## Assumptions

- Offboarding disables accounts only; deletion, groupware data (Mail, Calendar, Contacts, Deck, Talk), rehiring and multi-step approval are out of scope. Existing ownership transfer behaviour is unchanged.
- The feature is delivered as a new bundled app, enabled by default, reusing existing account, sharing, transfer, notification, mail, activity, audit and out-of-office capabilities.
- Open questions in the PRD are resolved as follows: cutoff time follows the **instance** time zone (no per-leaver zone); no per-group handover checklist; the report is not sent to a personal email address; the role is labelled **Successor**.
- "Instance time" is the instance's configured default time zone.
- Primary email matching is case-insensitive; duplicate addresses are treated as no unambiguous match.
- The leaver, successor and group admins can be any account type the instance supports; guest or external accounts are not treated specially.
- User-visible text is translatable and follows existing interface conventions.
- **Departures from the PRD, chosen for security or consistency (to be confirmed by the product owner):**
  1. **Setup state (PRD FR-26)**: the PRD processes unsigned events in Setup, so anyone who knew a connector address could disable accounts and move files. Unsigned events are now stored for field mapping and released manually by an administrator (FR-046).
  2. **Callbacks (PRD §9.5)**: unrestricted local addresses plus redirects, a caller-supplied address and a readable response excerpt would let an HR event probe internal services. Callbacks are limited to administrator-allowed hosts (FR-051); the PRD's on-premises HR systems work by listing their hosts.
  3. **Signature (PRD FR-24)**: covering only the body leaves the timestamp unsigned and replayable; the timestamp is now signed (FR-045).
  4. **Preview and personal folders (PRD FR-7 vs FR-13)**: a live mount of the whole home would expose personal folders; the preview now excludes them and their trash and versions (FR-015).
  5. **Role handover (PRD FR-15/16)**: handing over every group lets a team lead gain groups and delegated administration rights outside their remit by naming themselves successor; delegated-admin groups are withheld and team-lead plans are limited to groups they administer (FR-034, FR-035).
  6. **Immediate cutoff (PRD FR-3)**: "today" with the later default cutoff time contradicts the 18:00 default; only already-passed cutoff times run immediately (FR-004).
  7. **Protected accounts**: HR events cannot target instance admins and cutoff never disables the last enabled admin (FR-007, FR-042).
- When an HR plan completes, report recipients are the offboarding admins since no person created the plan.
- Personal-folder deletion is irreversible by design; the only safeguards are the warning at marking time, the pre-cutoff ZIP and reminder, and visibility of the personal total to the team lead and administrators.
- Telemetry follows existing opt-in rules and contains no personal data.
