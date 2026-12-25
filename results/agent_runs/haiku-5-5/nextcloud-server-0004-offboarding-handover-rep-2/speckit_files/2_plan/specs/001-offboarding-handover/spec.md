# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the Offboarding and Handover PRD (Draft v0.7): planned offboarding plans with a successor and last working day, a live handover preview for the successor, personal folders kept out of handover, a cutoff that disables the leaver and moves files, shares, team roles and out-of-office to the successor, a handover report, and an HR connector that drives plans through signed events."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start a planned offboarding for a leaver (Priority: P1)

A team lead (group admin) or an offboarding admin opens a leaver's account and starts an offboarding plan. They choose the last working day and a successor, optionally add a message for the leaver, and save. The leaver is notified and sees the plan in their personal settings. The plan shows a visible status from the moment it is saved.

**Why this priority**: Every other part of the feature depends on a plan existing with a date, a successor and a status. It replaces the current ad-hoc process and is the core of goal G1.

**Independent Test**: As a team lead of a group containing a test user, start a plan with a future last working day and an enabled successor. Verify the plan is listed with status `scheduled`, the leaver receives a notification and an email, and the leaver's "My offboarding" page shows the date and the successor.

**Acceptance Scenarios**:

1. **Given** a team lead who administers group G with member L, **When** they start an offboarding plan for L with a future last working day and an enabled successor S, **Then** the plan is saved with status `scheduled`, the default cutoff time of 18:00 on the last working day, and source "manual".
2. **Given** a team lead, **When** they try to start a plan for a user who is not in any group they administer, **Then** the plan is refused and no notification is sent.
3. **Given** an existing open plan for leaver L, **When** another authorised person starts a plan for L, **Then** the existing open plan is updated instead of a second plan being created.
4. **Given** a successor selection, **When** the chosen successor is the leaver themselves or a disabled account, **Then** the plan is refused with a clear message.
5. **Given** a plan is saved, **When** the leaver or successor is notified, **Then** the leaver receives the notification and email, and the successor receives a notification naming them as successor.

---

### User Story 2 - Successor previews the leaver's files before the last day (Priority: P1)

From the moment a plan is saved, the successor finds a read-only folder named "Handover from <leaver name>" in the root of their Files. It shows the leaver's current files, including items in the leaver's deleted files and older versions, so the successor can ask questions while the leaver is still there. The successor can share items from the preview with colleagues, but cannot change or delete anything in it.

**Why this priority**: Design partner Valmont Legal identified the successor's need to see the work before the leaver goes as the main reason for this feature (G3). It is the main value delivered before cutoff.

**Independent Test**: With an open plan where the successor is S and the leaver L has files, log in as S in the web interface and in a WebDAV client; verify the preview folder lists L's files and that edit and delete operations inside it are refused.

**Acceptance Scenarios**:

1. **Given** an open plan with successor S, **When** S opens their Files, **Then** a folder "Handover from <leaver name>" is visible in the root, in the web interface, desktop client, mobile client and WebDAV.
2. **Given** the leaver adds, changes or deletes a file after the plan was saved, **When** S refreshes the preview, **Then** S sees the current state without any copy or delay beyond normal file listing.
3. **Given** L deleted a file on the last day, **When** S opens the preview's deleted files area, **Then** the file is listed and can be viewed as in normal deleted-files browsing.
4. **Given** S is in the preview, **When** S attempts to rename, move, edit, delete or restore an item, **Then** the operation is refused.
5. **Given** S shares an item from the preview with a colleague, **When** the share is created, **Then** the share is allowed and is recorded so that it carries over at cutoff (see User Story 3).
6. **Given** the plan is cancelled or cutoff completes, **When** S opens their Files, **Then** the preview folder is no longer shown.
7. **Given** S is not the successor of any open plan, **When** S opens their Files, **Then** no handover folder is shown.

---

### User Story 3 - Cutoff disables the leaver and hands everything over (Priority: P1)

At the cutoff time, the system runs the cutoff steps in order: disables the leaver's account and signs them out everywhere, deletes personal folders permanently, moves the leaver's files to the successor under "Handover from <leaver> (<date>)", re-creates the leaver's shares as shares from the successor, moves qualifying incoming shares to the successor, hands over team roles, turns on an out-of-office reply naming the successor, and sends the handover report. A failed step stops the run and lets an admin retry from that step.

**Why this priority**: This is the outcome the whole feature exists for: nothing is lost (G2), the successor can continue (G3), and the account is closed on time. Without it the preview and plans have no effect.

**Independent Test**: Create a leaver with files, a public link, a user share, a group share and an incoming share from a group member. Run the cutoff (or advance the clock past the cutoff time). Verify each outcome listed in the acceptance scenarios below.

**Acceptance Scenarios**:

1. **Given** a plan whose cutoff time has passed, **When** the cutoff runs, **Then** the leaver cannot log in, all of the leaver's active sessions, app passwords and remembered logins are revoked, and devices registered for remote wipe are wiped.
2. **Given** the leaver's files and folders, **When** the file transfer step completes, **Then** everything is under the successor's Files in a folder named "Handover from <leaver> (<YYYY-MM-DD>)" and nothing remains in the leaver's own files.
3. **Given** the leaver created a public link, a user share, a group share, a mail share and a federated share, **When** the share step completes, **Then** each recipient still reaches the same content through a share created by the successor, and the link URLs keep working.
4. **Given** the leaver received a share from a member of one of the leaver's groups, **When** the incoming-share step completes, **Then** the share moves to the successor.
5. **Given** the leaver received a share from anyone else, **When** the incoming-share step completes, **Then** the original sharer is notified with a "Re-share with successor" action and the share is not moved automatically.
6. **Given** the cutoff has completed, **When** a sender emails the leaver, **Then** the out-of-office reply is sent naming the successor as replacement, with no end date.
7. **Given** the cutoff has completed, **When** the report step runs, **Then** the creator of the plan and the successor each receive the handover report (see User Story 6).
8. **Given** the cutoff is running, **When** a step fails, **Then** the plan status becomes `failed`, the failed step is shown, the remaining steps do not run, and an admin can retry from the failed step.
9. **Given** a cutoff step has already completed in an earlier run, **When** the run is retried, **Then** the completed steps are not repeated.
10. **Given** a plan whose last working day is today or earlier at the time it is saved, **When** it is saved, **Then** the cutoff starts at the next scheduled cutoff run instead of waiting for the cutoff time.

---

### User Story 4 - Leaver keeps personal folders out of the handover (Priority: P2)

The leaver can mark folders in their own Files as "Personal" while the plan is open. Marked folders are not handed over. Before cutoff the leaver can download all personal folders as one ZIP and receives a reminder three days before cutoff. Team leads, offboarding admins and the successor see only how many personal folders there are and their total size, never their names or contents. Leaver can also write short notes on folders for the successor; the notes are visible in the preview.

**Why this priority**: The data protection requirement (G4) is a hard condition for law firms and public bodies, but it applies to a subset of plans, so it follows the core flow.

**Independent Test**: As a leaver with a plan, mark a nested folder as personal, download the ZIP, then run the cutoff and verify the folder is gone and not in trash or versions, and that the successor sees only a count and size.

**Acceptance Scenarios**:

1. **Given** an open plan, **When** the leaver marks a folder as Personal, **Then** the folder and everything under it are recorded as personal, and the leaver can unmark it while cutoff has not started.
2. **Given** a folder marked personal, **When** the successor or a team lead views the plan, **Then** they see only the count of personal folders and their total size.
3. **Given** the leaver has personal folders, **When** they request the ZIP download before cutoff, **Then** a single ZIP containing all personal folders is produced.
4. **Given** the cutoff reaches the personal-folder step, **When** it completes, **Then** the personal folders are removed permanently and do not appear in the leaver's deleted files or as versions.
5. **Given** three days remain before the cutoff, **When** the reminder is due, **Then** the leaver receives a reminder that personal folders will be deleted and that they can download them.
6. **Given** a leaver writes a note on a folder, **When** the successor opens the matching folder in the preview, **Then** the note is shown in the Files sidebar.

---

### User Story 5 - Successor takes over the leaver's team roles (Priority: P2)

At cutoff, the successor becomes a member of every group the leaver belonged to and takes over every group-admin assignment the leaver held, so they can pick up group folders, shared calendars and approvals that depend on group membership. The leaver keeps their memberships while disabled. The `admin` group is never handed over; if the leaver was an instance admin, the report says so.

**Why this priority**: Required for G3 (same team roles) and for Brightwater's lecturer case, but a plan can still deliver value via files and shares without it.

**Independent Test**: Give the leaver membership in two groups, one of which they administer. Run cutoff and verify the successor is in both groups, administers the group the leaver administered, and the leaver still belongs to both groups while disabled.

**Acceptance Scenarios**:

1. **Given** the leaver is a member of groups G1 and G2 and administers G2, **When** the role step completes, **Then** the successor is a member of G1 and G2 and is a group admin of G2.
2. **Given** the leaver is a member of `admin`, **When** the role step completes, **Then** the successor is not added to `admin` and the report lists `admin` as not handed over.
3. **Given** the cutoff has completed, **When** an admin inspects the leaver's account, **Then** the leaver's group memberships are unchanged.
4. **Given** the successor is already a member of a group the leaver belonged to, **When** the role step runs, **Then** no duplicate membership is created and the step still succeeds.

---

### User Story 6 - Handover report for the creator and the successor (Priority: P2)

At cutoff, the creator of the plan and the successor receive a report in the app and by email, and can download it as PDF. The report states files moved (count and size), shares re-created, incoming shares handled, groups and group-admin assignments handed over, personal folders deleted (count and size), and any step that needed a retry.

**Why this priority**: The report is the audit-facing summary for G7 and is what the team lead gives to HR or management; it is independently valuable but depends on the cutoff outputs.

**Independent Test**: Complete a cutoff with a known set of files, shares, groups and personal folders; open the report in the app, check the email and the PDF, and compare the counts.

**Acceptance Scenarios**:

1. **Given** a completed cutoff, **When** the creator and the successor open the report, **Then** the counts match what was actually transferred.
2. **Given** a cutoff where a step was retried, **When** the report is produced, **Then** the report lists the step and the number of attempts.
3. **Given** the leaver was an instance admin, **When** the report is produced, **Then** it states that the `admin` group was not handed over.
4. **Given** a creator who is not the successor, **When** the report is sent, **Then** the creator receives the same report as the successor.

---

### User Story 7 - HR system drives plans through a signed connector (Priority: P2)

An HR system sends events to a Nextcloud HR connector when a leaver is created, when the date or successor changes, or when a termination is withdrawn. Each event is authenticated with a signature over the raw body, rejected if it is older than five minutes, and processed exactly once. The HR system receives status callbacks for each change, and can poll for the latest status and the result of the last callback attempt. Administrators create connectors and move them through Setup, Live and Paused states.

**Why this priority**: Required for G6 and for the Hanseatic design partner, but it reuses the manual plan flow, so it can follow once plans and cutoff are in place.

**Independent Test**: Create a connector, send a `leaver.created` event with a valid signature, and verify a plan labelled as from the connector is created with status `scheduled`; send the same event again and verify it is acknowledged without a second plan; send a `leaver.cancelled` event and verify the plan is cancelled.

**Acceptance Scenarios**:

1. **Given** a Live connector, **When** a `leaver.created` event with a valid signature and both email addresses matching accounts arrives, **Then** the endpoint answers `202` with the plan ID and a plan appears as if a team lead had created it, labelled as from the HR connector.
2. **Given** an event whose `event_id` was already processed, **When** it arrives again, **Then** the endpoint answers `200` and no change is made.
3. **Given** an event with a signature that does not match the body, **When** it arrives at a Live connector, **Then** it is rejected with `401` and nothing is stored as processed.
4. **Given** an event with a timestamp older than five minutes, **When** it arrives, **Then** it is rejected.
5. **Given** a connector in Setup, **When** an event arrives with no signature, **Then** it is processed normally, and the first event with a valid signature moves the connector to Live.
6. **Given** an event whose leaver or successor email matches no account or more than one account, **When** it is processed, **Then** it is stored as `unmatched` and shown in the delivery log, and no plan is created or changed.
7. **Given** a `leaver.updated` event for an open plan, **When** it is processed, **Then** the plan's date and successor are updated.
8. **Given** a plan created by a connector changes status, **When** the change is saved, **Then** a callback with the event ID, plan ID, status, step and message is posted to the event's callback URL, or to the connector's default callback URL if the event has none.
9. **Given** a callback fails, **When** retries are due, **Then** retries happen at 1, 5, 15 and 60 minutes and then hourly, for 24 hours in total.
10. **Given** an HR system that cannot receive callbacks, **When** it polls the event's status, **Then** it receives the current plan status and the time, HTTP status and first 2 KB of the response body of the last callback attempt.
11. **Given** a paused connector, **When** an event arrives, **Then** the event is refused and not processed.
12. **Given** a secret is rotated on a Live connector, **When** events signed with the new secret arrive, **Then** they are accepted and the connector stays Live.

---

### User Story 8 - Administrators configure and monitor offboarding (Priority: P3)

Instance admins and members of the Offboarding delegated section configure the feature in Administration settings: whether team leads may start plans, the default cutoff time, the out-of-office template, and HR connectors. They can send a test event, view the delivery log for each connector, and retry a failed cutoff. Command-line tools list plans, retry a plan, and list connectors.

**Why this priority**: Needed for rollout and operations, but the feature's core behaviour works with the defaults.

**Independent Test**: As a member of the Offboarding delegated section who is not an instance admin, create a connector, send a test event, view the delivery log, and retry a failed plan; then verify the same on the command line.

**Acceptance Scenarios**:

1. **Given** a user in the Offboarding delegated section, **When** they open Administration settings, **Then** they can manage connectors and plans but cannot change unrelated admin settings.
2. **Given** the setting "Team leads can start offboarding" is off, **When** a team lead opens a leaver's account, **Then** they cannot start a plan, while instance admins and offboarding admins still can.
3. **Given** a connector, **When** an admin sends a test event, **Then** a test event is processed through the same path as a real event and shows in the delivery log, and it is marked as a test.
4. **Given** the delivery log, **When** it is viewed, **Then** it shows the most recent 500 events per connector with payload, status and last callback result.
5. **Given** a plan in `failed` status, **When** an admin retries it from the command line or the web interface, **Then** the cutoff resumes from the failed step.
6. **Given** the command-line tools, **When** `offboarding:list` and `offboarding:connector:list` are run, **Then** they print the plans and connectors with their status.

---

### Edge Cases

- **Leaver with no successor because the successor was disabled or deleted before cutoff**: the plan cannot run; it is set to `failed` with a clear message and an admin must choose a new successor before retry.
- **Successor equals leaver** or the successor is a disabled account: the plan is refused when saved and when edited.
- **Leaver has a public link to a file inside a personal folder**: the file is deleted at cutoff, so the link stops working. The plan shows the number of personal folders so the team lead can see this before cutoff; the link is not moved.
- **Leaver shares a file with a user who is also in a group the leaver belongs to**: the leaver's outgoing share is re-created by the successor (cutoff step 4); the incoming-share rule only applies to shares the leaver received.
- **Plan saved with a last working day in the past**: the cutoff starts at the next scheduled run; the plan shows status `executing` or `completed` immediately after that run.
- **Date or successor changed after the handover preview is open**: the preview is updated for the new successor and disappears from the old successor's Files.
- **Two events for the same leaver with different successors arrive in quick succession**: they are processed in arrival order; the last processed change wins and the delivery log records both.
- **Manual plan already exists when an HR event creates the leaver**: the open plan is updated and its source becomes the connector.
- **Cutoff step fails partway through the file transfer**: already moved files stay with the successor; the retry continues from the failed step and does not move the same files twice.
- **Leaver is in the `admin` group and is the only instance admin**: the offboarding is still allowed; the report lists `admin` as not handed over, and the admin must handle admin rights manually.
- **Event timestamp is in the future or clocks differ**: events with a timestamp more than five minutes away from the server time are rejected.
- **Connector secret is rotated while events are in flight**: events signed with the old secret that have not yet been processed are rejected; the HR system must re-send them.
- **A callback URL returns a redirect**: the redirect is followed.
- **Callback never succeeds within 24 hours**: the plan is not affected; the callback is marked as given up and visible through polling and the delivery log.
- **Leaver's files are very large**: the transfer runs in the background and the report is sent only once the transfer has completed.

## Requirements *(mandatory)*

### Functional Requirements

**Plans (User Story 1)**

- **FR-001**: The system MUST store an offboarding plan with leaver, successor, last working day, cutoff time, status, source (manual or an HR connector) and the creator (a user or a connector).
- **FR-002**: The status of a plan MUST be one of `scheduled`, `in_handover`, `executing`, `completed`, `cancelled` or `failed`.
- **FR-003**: The system MUST allow at most one open plan per leaver; starting a plan for a leaver with an open plan MUST update that plan.
- **FR-004**: The cutoff time MUST default to 18:00 on the last working day in the instance's time zone.
- **FR-005**: The handover period MUST start when the plan is saved and end at cutoff. A plan whose last working day is today or earlier MUST be eligible for cutoff at the next scheduled run.
- **FR-006**: The successor, last working day and cutoff time MUST be editable until cutoff starts. A plan MUST be cancellable until cutoff starts.
- **FR-007**: The successor MUST be an enabled account different from the leaver. The successor MUST NOT need to accept the handover; they MUST be notified when named.
- **FR-008**: Starting or editing a plan MUST be allowed to instance admins, offboarding admins, delegated user admins (for non-admin leavers), and team leads for leavers whose accounts they may already disable. The permission check MUST run before any change is saved.
- **FR-009**: The leaver MUST be notified (in-app and by email) when a plan is started or changed, and MUST see the plan in their personal settings.

**Handover preview (User Story 2)**

- **FR-010**: From the moment a plan is saved, the successor MUST see a folder named "Handover from <leaver name>" in the root of their Files, in web, desktop, mobile and WebDAV access.
- **FR-011**: The preview MUST show the leaver's current files, deleted files and older versions, without a copy.
- **FR-012**: The successor MUST NOT be able to change, rename, move, restore or delete anything in the preview.
- **FR-013**: The successor MUST be able to share items from the preview; such shares MUST be carried over at cutoff.
- **FR-014**: The leaver's notes MUST be shown in the Files sidebar of the matching folder in the preview.
- **FR-015**: The preview MUST be removed when the plan is cancelled or cutoff completes.

**Personal folders (User Story 4)**

- **FR-016**: The leaver MUST be able to mark and unmark any folder in their own Files as personal until cutoff starts. Items inside a personal folder are personal.
- **FR-017**: Personal folders MUST NOT be handed over. At cutoff they MUST be removed permanently, without passing through deleted files and without keeping versions.
- **FR-018**: Team leads, offboarding admins and the successor MUST see only the number and total size of personal folders on a plan, never names or contents.
- **FR-019**: The leaver MUST be able to download all personal folders as one ZIP until cutoff starts.
- **FR-020**: The leaver MUST receive a reminder three days before cutoff if they have personal folders.
- **FR-021**: The leaver MUST be able to add a short note to any folder; the note is visible to the successor in the preview.

**Cutoff (User Story 3)**

- **FR-022**: The cutoff MUST run these steps in this order: disable the leaver's account and revoke sessions, app passwords and remembered logins; trigger remote wipe for registered devices; delete personal folders; transfer files; re-create shares; handle incoming shares; hand over roles; set out-of-office; send the report.
- **FR-023**: The cutoff MUST record progress per step. A failed step MUST stop the run, set the plan to `failed` and record the failed step. A retry MUST resume from the failed step and MUST NOT repeat completed steps.
- **FR-024**: The file transfer MUST move everything in the leaver's Files to the successor under "Handover from <leaver> (<YYYY-MM-DD>)", using the existing ownership transfer behaviour.
- **FR-025**: The share step MUST re-create user, group, mail, federated and public link shares made by the leaver as shares from the successor, so existing recipients and link URLs keep working.
- **FR-026**: Incoming shares from members of one of the leaver's groups MUST move to the successor. Other incoming shares MUST NOT move; the original sharer MUST be notified with a "Re-share with successor" action.
- **FR-027**: The out-of-office reply MUST be set on the leaver's account from cutoff, with no end date, naming the successor, using the configured template.
- **FR-028**: The cutoff MUST run in the background, without needing the creator or the leaver to be online.
- **FR-029**: The cutoff MUST be retried for a failed plan by an instance admin or offboarding admin.

**Roles (User Story 5)**

- **FR-030**: At cutoff, the successor MUST be added to every group the leaver belonged to, excluding `admin`, and MUST take over every group-admin assignment the leaver held.
- **FR-031**: The leaver MUST keep their group memberships while disabled.
- **FR-032**: The `admin` group MUST NOT be handed over. The report MUST state this if the leaver was an instance admin.

**Report (User Story 6)**

- **FR-033**: At cutoff the creator of the plan and the successor MUST each receive the handover report in-app and by email, and MUST be able to download it as PDF.
- **FR-034**: The report MUST state: files moved (count and size), shares re-created, incoming shares handled, groups and group-admin assignments handed over, personal folders deleted (count and size), and any step that needed a retry.

**HR connector (User Story 7)**

- **FR-035**: An HR connector MUST receive events at a fixed endpoint per connector. The body is JSON with `event_id`, `type` (one of `leaver.created`, `leaver.updated`, `leaver.cancelled`), `employee_email`, `last_working_day`, `successor_email` and optional `callback_url`.
- **FR-036**: An event whose `event_id` has already been processed MUST be acknowledged with `200` and MUST NOT change anything. A new event MUST be answered with `202` and the plan ID.
- **FR-037**: The leaver and successor MUST be matched by primary email address across all accounts. If either matches zero or more than one account, the event MUST be stored as `unmatched` and shown in the delivery log.
- **FR-038**: Plans created or changed by events MUST follow the same rules as manual plans, including FR-005.
- **FR-039**: Each event MUST carry an HMAC-SHA256 signature over the raw body using the connector's secret, and a timestamp. Events with a timestamp older than five minutes MUST be rejected.
- **FR-040**: A connector MUST start in Setup. In Setup it MUST accept events with or without a signature, and process them normally.
- **FR-041**: The first event with a valid signature MUST move the connector to Live. In Live, events without a valid signature MUST be rejected with `401`.
- **FR-042**: A paused connector MUST refuse events. Connectors MUST be pausable and deletable. Rotating a secret MUST keep the connector Live.
- **FR-043**: The secret MUST be generated when the connector is created and shown once; it MUST be stored encrypted.
- **FR-044**: On every status change of a plan created by a connector, the system MUST post `event_id`, `plan_id`, `status`, `step` and `message` to the event's callback URL, or to the connector's default callback URL when the event has none.
- **FR-045**: Failed callbacks MUST be retried at 1, 5, 15 and 60 minutes, then hourly, for 24 hours.
- **FR-046**: Each event's status MUST be retrievable by the HR system, authenticated in the same way as event submission, including the time, HTTP status and first 2 KB of the response body of the last callback attempt.

**Administration (User Story 8)**

- **FR-047**: Administration settings MUST provide an Offboarding section with: "Team leads can start offboarding" (default on), default cutoff time (default 18:00), out-of-office template (default: "<name> has left <organisation>. Please contact <successor>."), and the HR connector list.
- **FR-048**: The Offboarding section MUST be available as a delegated settings section, so instance admins can give it to an HR-IT group.
- **FR-049**: The connector view MUST show the state (Setup, Live, Paused), the event URL, a "Send test event" action, and the delivery log of the last 500 events per connector.
- **FR-050**: The command-line tools `offboarding:list`, `offboarding:retry <planId>` and `offboarding:connector:list` MUST be provided.

**Traceability (cross-cutting, G7)**

- **FR-051**: The admin audit log MUST record: plan created, updated, cancelled (with the actor or connector); cutoff started; each cutoff step completed or failed; connector created, paused, deleted, secret rotated, state changed.
- **FR-052**: The leaver's activity feed MUST show plan created and changed. The successor's activity feed MUST show being named as successor and cutoff completed.
- **FR-053**: Applications other than Offboarding MUST be able to react to plan created, updated, cancelled, cutoff started and cutoff completed. Each notification MUST carry the plan ID, leaver and successor.

### Key Entities

- **Offboarding plan**: A leaver's planned departure. Key attributes: leaver, successor, last working day, cutoff time, status, source, creator, current cutoff step.
- **Personal folder mark**: A record that a folder in the leaver's Files is personal, with the time it was marked. Belongs to a plan.
- **Handover note**: A short text the leaver attaches to a folder for the successor. Belongs to a plan.
- **HR connector**: A named integration with an HR product. Key attributes: name, product, field mapping, state (Setup, Live, Paused), default callback URL, secret (encrypted).
- **HR event**: A received event from a connector: its ID, type, raw payload, whether its signature was valid, processing status (received, processed, unmatched, duplicate), the plan it affected, and the last callback attempt.
- **Handover report**: The summary produced at cutoff for the creator and successor, with counts and any retried steps.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can start a complete offboarding plan (leaver, successor, last working day) in under 2 minutes without contacting an administrator.
- **SC-002**: A successor can see the leaver's current files in the handover preview within one minute of the plan being saved, and cannot change anything in it in 100% of tested attempts.
- **SC-003**: After a completed cutoff, 100% of the leaver's files that were not personal are available to the successor, and 100% of the leaver's shares resolve for their recipients through the successor, in acceptance tests covering each share type.
- **SC-004**: 100% of personal folders are absent from the successor's Files, from the leaver's deleted files and from versions after cutoff.
- **SC-005**: A cutoff completes within 10 minutes of its scheduled cutoff time for a leaver with up to 10,000 files, measured on a test instance.
- **SC-006**: A failed cutoff can be retried by an admin from the failed step, and a retry never repeats a completed step, in 100% of tested failure points.
- **SC-007**: 100% of HR events with an invalid signature or older than five minutes are refused on a Live connector, and a duplicate event never creates a second plan.
- **SC-008**: An HR administrator can see why a status callback failed, from the status endpoint or the delivery log, without asking a Nextcloud administrator.
- **SC-009**: The handover report's counts match the actual transferred items in 100% of tested cutoffs.
- **SC-010**: Every plan action, cutoff step and connector change appears in the admin audit log.

## Assumptions

- **Time zone (decided)**: Cutoff times use the instance's time zone for Nextcloud 36. Following the leaver's own time zone (PRD open question 1, relevant to Brightwater's two campuses) is out of scope for this feature and can be added later.
- **Checklist template per group (decided)**: Out of scope; deferred to Nextcloud 37 (PRD open question 2).
- **Report recipients (decided)**: The report goes to the plan creator and the successor only. It is not sent to any personal email address the leaver may have (PRD open question 3); this avoids sending employment data outside the organisation's accounts.
- **Naming (decided)**: The role is called "Successor" in the user interface, as tested best with three of four design partners (PRD open question 4). Renaming to "Replacement" is a text change, not a design change.
- **Immediate terminations**: "Immediate" means the next scheduled cutoff run, which occurs every five minutes; it is not an instant action.
- **Unsigned events in Setup (risk accepted, mitigated)**: Setup accepts unsigned events, as required for field mapping by the design partners. To limit exposure, a connector in Setup is shown with a visible warning in the administration view, and plans created from unsigned events are labelled as such in the plan list and in the audit log. Any cutoff of such a plan still requires that the connector has been moved to Live before its cutoff runs, unless an instance admin explicitly confirms the cutoff. Security review must confirm this before release.
- **Callback URLs from events (risk accepted, mitigated)**: Callbacks may go to local network addresses and follow redirects, as design partners run on-premises HR middleware. Because event payloads can carry a per-transaction callback URL, callbacks from events received in Setup are sent only to the connector's default callback URL, not to an event-supplied URL, until the connector is Live.
- **Existing mechanisms are reused**: Disabling, session revocation, remote wipe, ownership transfer, group management, out-of-office, notifications, email, activity and audit logging use the existing Nextcloud services; the feature adds no new storage engine.
- **Existing transfer behaviour is unchanged**: `occ files:transfer-ownership` and the personal "Transfer ownership" setting keep their current behaviour (PRD non-goal).
- **Deleting accounts is out of scope**: Offboarding disables accounts; deletion remains a separate admin action governed by each organisation's retention policy.
- **Groupware is out of scope**: Mail, Calendar, Contacts, Deck and Talk data are not moved; only the out-of-office reply is set.
- **Rehiring is out of scope**: A cancelled plan stops; restoring the account is an admin action.
- **Multi-step approval is out of scope**: A plan is created by one authorised person.
- **Leaver's group memberships are kept while disabled** (FR-031), so an admin can reverse a mistaken plan.
- **Target release**: Nextcloud 36, with design-partner beta from 21 January 2027 and feature freeze on 18 February 2027.
- **Dependencies**: Stable availability of the file transfer, sharing, user management, notification, out-of-office and audit services of the server.
