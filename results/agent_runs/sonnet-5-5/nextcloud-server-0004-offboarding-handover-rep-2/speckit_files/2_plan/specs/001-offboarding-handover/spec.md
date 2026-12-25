# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the Offboarding and Handover PRD (Draft v0.7): a planned workflow in which a team lead, administrator or HR system starts an offboarding plan for a leaver, names a successor and a last working day; the successor previews what they will inherit, the leaver sets aside personal folders, and at cutoff the account is disabled, files, shares and team roles move to the successor, an out-of-office reply is set and a handover report is sent. Includes an HR connector with signed events, status callbacks and polling."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team lead starts an offboarding plan (Priority: P1)

A team lead (group admin) selects a person in the groups they administer, chooses **Start offboarding**, picks the last working day and a successor (any enabled account, with the team lead offered first as "Me"), and optionally adds a message for the leaver. The leaver and the successor are notified, the plan is visible to everyone entitled to see it, and it can be edited or cancelled until cutoff starts.

**Why this priority**: Without a plan there is no workflow. It also delivers the "team leads offboard without tickets" outcome on its own, because plans can be created, tracked and executed by anyone who already manages the person's account.

**Independent Test**: As a group admin, start a plan for a member of an administered group, check that the leaver and successor are notified, that the plan shows status and date to permitted viewers only, then edit the successor and date and cancel it.

**Acceptance Scenarios**:

1. **Given** a team lead who administers a group containing Ben, **When** they start offboarding for Ben with last working day 15 February and themselves as successor, **Then** a plan is saved with default cutoff 18:00 instance time on that day, Ben and the successor receive an in-app notification and an email, and the plan appears under Ben's **My offboarding**.
2. **Given** a team lead who does not administer any group of a person, **When** they try to start offboarding for that person, **Then** the action is refused and no plan is created.
3. **Given** an open plan for Ben, **When** anyone starts a second plan for Ben, **Then** the open plan is updated rather than a second one created.
4. **Given** an open plan, **When** the creator selects a disabled account, or Ben himself, as successor, **Then** the selection is rejected with an explanation.
5. **Given** a plan before cutoff starts, **When** an authorised person changes the successor, date or cutoff time, or cancels it, **Then** the change takes effect, affected people are notified, and the change is recorded in the audit log.
6. **Given** the instance setting "Team leads can start offboarding" is off, **When** a team lead tries to start a plan, **Then** it is refused, while administrators and offboarding admins can still do so.
7. **Given** a plan whose last working day is today or in the past, **When** it is saved, **Then** cutoff begins immediately.

---

### User Story 2 - Cutoff hands everything over to the successor (Priority: P1)

At the cutoff time the system runs a fixed sequence of steps without anyone being online: disable the leaver and end all their sessions and devices, delete personal folders, move all files to the successor, re-create the leaver's shares under the successor so links and recipients keep working, handle incoming shares, hand over team roles, set an out-of-office reply, and send the handover report. Each step is recorded; a failed step stops the run, marks the plan failed, and an administrator can retry from that step.

**Why this priority**: This is the core value (nothing lost, work continues on day one) and replaces the error-prone manual checklist.

**Independent Test**: With a leaver who owns files, shares (user, group, mail, federated and public link), has incoming shares and group memberships, trigger cutoff and verify each outcome, then force a step failure and retry.

**Acceptance Scenarios**:

1. **Given** a plan whose cutoff time has passed, **When** cutoff runs, **Then** the leaver cannot log in, all sessions, app passwords and remembered logins are revoked, and devices registered for remote wipe are wiped.
2. **Given** the leaver owns files and folders, **When** cutoff runs, **Then** all non-personal content appears in the successor's Files under "Handover from <leaver> (<date>)" and the preview folder is gone.
3. **Given** the leaver made user, group, mail, federated and public-link shares, **When** cutoff runs, **Then** each continues to work for its recipients, and existing public links keep the same address.
4. **Given** the leaver received shares from members of the leaver's own groups, **When** cutoff runs, **Then** those shares move to the successor; **and given** shares received from anyone else, **Then** each sharer is notified with a one-click "Re-share with successor" action.
5. **Given** a step fails, **When** the run stops, **Then** the plan status is failed, the failed step is shown, later steps have not run, and an administrator can retry from that step without repeating completed steps.
6. **Given** an out-of-office reply is set at cutoff, **When** someone emails the leaver, **Then** the reply names the successor, starts at cutoff and has no end date.
7. **Given** the successor was disabled or removed after the plan was saved, **When** cutoff is due, **Then** cutoff does not run, the plan is shown as failed with that reason, and the creator and administrators are told.

---

### User Story 3 - Successor previews the handover before cutoff (Priority: P2)

From the moment a plan is saved, the successor sees "Handover from <leaver name>" in the root of their Files in the web, desktop, mobile and WebDAV clients. It shows the leaver's current files live, including deleted files and older versions, and the leaver's notes next to the matching folders. The successor cannot modify or delete anything but can share items with colleagues helping with the handover; those shares carry over at cutoff.

**Why this priority**: It lets the successor ask questions while the leaver is still present. It depends on plans existing (Story 1) but is independently demonstrable.

**Independent Test**: Save a plan, sign in as the successor, browse the preview, attempt an edit/delete (refused), share an item, change a file as the leaver and see it reflected.

**Acceptance Scenarios**:

1. **Given** a saved plan, **When** the successor opens Files in any supported client, **Then** the "Handover from <leaver name>" folder is present with no waiting for a sync job.
2. **Given** the leaver changes or deletes a file, **When** the successor refreshes, **Then** the current state is shown and the deleted file is reachable under deleted files.
3. **Given** the preview, **When** the successor tries to edit, rename, move or delete, **Then** it is refused.
4. **Given** the successor shares an item from the preview, **When** cutoff completes, **Then** the share exists on the transferred item.
5. **Given** the plan is cancelled, **When** the successor next opens Files, **Then** the preview is gone and shares the successor created from it no longer grant access.
6. **Given** the leaver wrote a note on a folder, **When** the successor selects that folder in the preview, **Then** the note appears in the sidebar.

---

### User Story 4 - Leaver protects personal data and prepares notes (Priority: P2)

The leaver opens **My offboarding**, sees date, successor and a summary of what will be handed over, marks folders as **Personal** (or unmarks them), downloads all personal folders as one ZIP at any time, and writes notes for the successor. Personal folders are permanently deleted at cutoff and never handed over. Others see only the count and total size.

**Why this priority**: Required by privacy-sensitive partners (law firm DPO) and the "personal stays personal" goal, but the handover works without it.

**Independent Test**: As a leaver, mark two folders (one nested), download the ZIP, confirm the successor cannot see them in the preview, run cutoff, confirm nothing of them remains anywhere, including deleted files and versions.

**Acceptance Scenarios**:

1. **Given** an open plan, **When** the leaver marks a folder as Personal, **Then** it disappears from the successor's preview (including its deleted copies and versions) and from handover counts, and the plan shows only the number and total size of personal folders to team leads, offboarding admins and the successor.
2. **Given** personal folders, **When** the leaver chooses download, **Then** one ZIP with all of them is produced, any time before cutoff.
3. **Given** cutoff runs, **Then** personal folders are permanently deleted without entering deleted files and without retained versions.
4. **Given** the leaver unmarks a folder before cutoff starts, **Then** it is handed over like any other.
5. **Given** cutoff is 3 days away, **Then** the leaver receives a reminder if personal folders are marked or ZIP download is available.
6. **Given** cutoff has started, **When** the leaver tries to mark, unmark or add notes, **Then** it is refused.

---

### User Story 5 - Team roles move to the successor (Priority: P2)

At cutoff the successor is added to every group the leaver was in and takes over the leaver's group-admin assignments, so group folders, shared calendars and approvals keep working. The administrator group and groups that grant delegated administration are never handed over; they are listed in the report. The leaver keeps their memberships while disabled.

**Why this priority**: Needed for the university "same groups, someone new in charge" outcome; it extends Story 2.

**Independent Test**: Leaver in three groups, admin of one, also member of the administrator group; run cutoff and compare memberships and the report.

**Acceptance Scenarios**:

1. **Given** the leaver belongs to groups A and B and administers B, **When** cutoff runs with an administrator or HR-created plan, **Then** the successor is a member of A and B and an admin of B.
2. **Given** the leaver is in the administrator group, **Then** the successor is not added and the report lists it.
3. **Given** the plan was created by a team lead, **When** cutoff runs, **Then** only groups that team lead administers are handed over; others are listed in the report as not handed over.
4. **Given** cutoff completed, **Then** the leaver's memberships are unchanged.

---

### User Story 6 - HR system drives plans through a connector (Priority: P2)

An administrator or offboarding admin creates an HR connector (name, HR product, field mapping, default callback address). The HR system sends signed events to create, update and cancel plans, identifying people by primary email. Plans are labelled with their HR source and behave exactly like manual plans. Every status change is reported back to the HR system, or can be polled.

**Why this priority**: Key for the largest partner, but manual plans already deliver value.

**Independent Test**: Create a connector, send a valid created event, see a plan; send updated (date moves), cancelled (plan cancels), repeat an event (acknowledged, ignored), send an unknown email (logged unmatched), and observe callbacks and polling.

**Acceptance Scenarios**:

1. **Given** a live connector, **When** a valid, correctly signed "created" event arrives, **Then** it is acknowledged as accepted with the plan identifier, and a plan labelled "From HR (<product>)" exists.
2. **Given** an event ID already processed, **When** it is delivered again, **Then** it is acknowledged as a duplicate and no further change is made.
3. **Given** an email that matches no account or more than one account, **When** an event is processed, **Then** it is stored as unmatched and appears in the delivery log, and no plan is changed.
4. **Given** a live connector, **When** an event arrives with a missing, invalid or stale (older than 5 minutes) signature or timestamp, **Then** it is rejected as unauthorised and no plan is changed.
5. **Given** an "updated" or "cancelled" event for a plan that has not started cutoff, **Then** the plan is moved or cancelled; **and given** cutoff has started, **Then** the event is not applied and the HR system is told why.
6. **Given** a plan from a connector changes status, **When** the callback address (event's own, otherwise the connector default) is reachable, **Then** the HR system receives event ID, plan ID, status, step and message; **and given** it fails, **Then** delivery is retried at 1, 5, 15 and 60 minutes then hourly for 24 hours.
7. **Given** a polling HR system, **When** it requests an event's result using the same authentication as submission, **Then** it receives the callback payload plus the last callback attempt (time, status, first 2 KB of the response).
8. **Given** a connector, **When** an admin pauses it, rotates its secret or deletes it, **Then** a paused connector accepts no events, rotation keeps it live, and the secret is shown only once at creation or rotation.

---

### User Story 7 - Administrators configure, monitor and recover (Priority: P3)

Administrators and offboarding admins (a delegated admin role) configure team-lead permission, default cutoff time and out-of-office template, manage connectors (state badges, event address, test event, delivery log of the last 500 events per connector), list plans, retry failed cutoffs and manage connectors from the command line. All plan, cutoff and connector activity appears in the admin audit log, and leaver and successor see it in their activity stream.

**Why this priority**: Operational control and traceability; the core flow is usable with defaults.

**Independent Test**: Delegate the section to a group, sign in as a member, change settings, send a test event, view the log, retry a failed plan, and check audit entries.

**Acceptance Scenarios**:

1. **Given** a group has been given the Offboarding delegated section, **When** a member opens administration settings, **Then** they can manage all plans and connectors and read the delivery log, but cannot change other instance settings.
2. **Given** a failed plan, **When** an administrator or offboarding admin retries it (UI or command line), **Then** it resumes at the failed step.
3. **Given** any plan, cutoff step or connector change, **Then** an audit entry names the actor or connector and the outcome.
4. **Given** cutoff completes, **Then** the plan creator (or, for HR plans, the successor and offboarding admins) and the successor receive the handover report in-app and by email, downloadable as PDF, listing files moved, shares re-created, incoming shares handled, groups and admin assignments handed over (and not handed over), personal folders deleted (count and size only) and any retried step.

---

### Edge Cases

- Successor becomes disabled or is removed before cutoff: cutoff does not start; plan fails with a clear reason; stakeholders notified.
- Leaver is already the successor in another open plan, or the successor is themselves a leaver with an open plan: the creator is warned; assumed behavior is to reject chains that would hand the same data on twice (see Assumptions).
- Two cutoffs due at once, or the schedule runs while a previous run for the same plan is still active: only one run per plan.
- Last working day in the past (immediate termination): cutoff begins immediately; the leaver has no time to mark folders, so no personal deletion occurs and the report states that.
- The leaver tries to mark their whole home, a folder shared with others, a received share or group-folder content as Personal: refused, since it is shared work content (see Assumptions).
- A folder marked Personal is renamed, moved or deleted by the leaver before cutoff: marking follows the folder; if it no longer exists, it is skipped and noted.
- An HR event arrives for a leaver with a plan already executing, completed or cancelled: not applied; reported back; a new plan after cancel/complete follows the normal creation rule.
- Events with invalid JSON, missing fields, bad dates, oversized bodies or flooding: rejected without side effects and rate limited.
- Connector remains in Setup (unsigned events accepted): events are accepted for mapping, but plans from unauthenticated events are held until an administrator confirms them (see Assumptions).
- A callback address is unreachable, redirects elsewhere or points to a disallowed destination: failure is recorded in the delivery log and does not affect the plan.
- Plan cancelled while the successor has shared items from the preview: those shares stop granting access.
- Instance time zone changes or leaver and creator in different time zones: cutoff always uses the instance time zone.
- The plan creator no longer exists at report time: report goes to the successor and offboarding admins.

## Requirements *(mandatory)*

### Functional Requirements

**Plans**

- **FR-001**: The system MUST let authorised people create an offboarding plan with leaver, successor, last working day, cutoff time (default 18:00 instance time on the last working day), source (manual or a named HR connector) and creator, with status one of scheduled, in handover, executing, completed, cancelled or failed.
- **FR-002**: The system MUST allow at most one open plan per leaver; creating another for the same leaver MUST update the open one.
- **FR-003**: The handover period MUST start when a plan is saved (and confirmed, for held plans, see FR-040) and end at cutoff; a plan whose last working day is today or earlier MUST go to cutoff immediately.
- **FR-004**: Successor, date and cutoff time MUST be editable, and the plan cancellable, until cutoff starts; afterwards these actions MUST be refused.
- **FR-005**: The successor MUST be an enabled account other than the leaver; the successor needs no acceptance but MUST be notified when named; the leaver MUST be notified when a plan is created or changed (in-app and email), including any message from the creator.
- **FR-006**: Plan creation, edit and cancellation MUST be allowed only to instance admins, offboarding admins, delegated user admins (for non-admin leavers) and team leads (for leavers they can already manage and disable, when the team-lead setting is on). Authorisation MUST be checked before any change is made.
- **FR-007**: A plan MUST be visible only to the leaver, successor, creator, team leads of the leaver, offboarding admins and instance admins.
- **FR-008**: Before cutoff runs, the system MUST re-verify that the successor is still enabled and the leaver still exists, and refuse to run otherwise.

**Handover preview**

- **FR-009**: From plan save, the successor MUST see a folder "Handover from <leaver name>" in the root of their Files in web, desktop, mobile and WebDAV access.
- **FR-010**: The preview MUST show the leaver's current content live, including deleted files and older versions, excluding anything marked Personal (including its deleted copies and versions).
- **FR-011**: The successor MUST NOT be able to modify, move, rename or delete anything in the preview, but MUST be able to share items from it; such shares MUST carry over to the transferred items at cutoff and MUST stop granting access if the plan is cancelled.
- **FR-012**: The leaver's notes MUST be shown in the Files sidebar of the matching folder in the preview.
- **FR-013**: The preview MUST disappear at cutoff, replaced by the transferred files.

**Personal folders and notes**

- **FR-014**: The leaver MUST be able to mark and unmark folders they own as Personal until cutoff starts; the whole home, folders shared with others, received shares and group-folder content MUST NOT be markable.
- **FR-015**: Personal folders MUST NOT be handed over and MUST be permanently deleted at cutoff, with no copy left in deleted files and no retained versions.
- **FR-016**: Team leads, offboarding admins and the successor MUST see only the number and total size of personal folders, never names or contents; this MUST also hold in audit entries, reports, notifications and the delivery log.
- **FR-017**: The leaver MUST be able to download all personal folders as one ZIP at any time before cutoff, and MUST receive a reminder 3 days before cutoff.
- **FR-018**: The leaver MUST be able to add and edit notes for the successor on any folder until cutoff starts; only the leaver can write notes.

**Cutoff**

- **FR-019**: Cutoff MUST run these steps in order: (1) disable account, revoke all sessions, app passwords and remembered logins, trigger remote wipe for registered devices; (2) delete personal folders; (3) transfer all remaining files to the successor under "Handover from <leaver> (<date>)"; (4) re-create the leaver's shares (user, group, mail, federated, public link) under the successor so links and recipients keep working; (5) move incoming shares from members of the leaver's own groups to the successor and notify every other sharer with a one-click "Re-share with successor" action; (6) hand over roles; (7) set an out-of-office reply from cutoff with no end date naming the successor; (8) send the handover report.
- **FR-020**: Each step MUST be recorded on the plan; a failed step MUST stop the run, set the plan to failed and show the failed step; an administrator MUST be able to retry from that step without repeating completed steps.
- **FR-021**: Cutoff MUST run without any user being online and MUST run at most once per plan at a time.
- **FR-022**: The out-of-office message MUST come from an admin-configurable template (default: "<name> has left <organisation>. Please contact <successor>.").

**Role handover**

- **FR-023**: At cutoff the successor MUST be added to the groups the leaver belonged to and MUST take over the leaver's group-admin assignments, subject to FR-024 and FR-025.
- **FR-024**: The administrator group, and groups that grant delegated administration of any settings section, MUST NOT be handed over; the report MUST list them.
- **FR-025**: For plans created by a team lead, only groups the team lead themselves administers MUST be handed over; other groups MUST be listed in the report as not handed over.
- **FR-026**: The leaver MUST keep their memberships while disabled.

**Handover report**

- **FR-027**: At cutoff the plan creator and the successor MUST receive a report in-app and by email, downloadable as PDF, with files moved (count and size), shares re-created, incoming shares handled, groups and group-admin assignments handed over and not handed over, personal folders deleted (count and size only) and any step that needed a retry. For HR-created plans, the recipients are the successor and offboarding admins.

**HR connector: events**

- **FR-028**: The system MUST accept HR events at a per-connector address as JSON containing event ID, type (created, updated, cancelled), employee email, last working day, successor email and an optional callback address.
- **FR-029**: Event ID MUST make delivery idempotent: an already processed event ID MUST be acknowledged as a duplicate and ignored.
- **FR-030**: Leaver and successor MUST be matched by primary email, case-insensitively, among all accounts; no match or more than one match MUST store the event as unmatched, visible in the delivery log, with no plan change.
- **FR-031**: Plans created from events MUST behave exactly like manual plans, including immediate cutoff for past or current dates; their creator is the connector.
- **FR-032**: A new event MUST be answered as accepted with the plan identifier; a duplicate with a distinct success answer; invalid, unauthenticated, paused or unknown-connector requests MUST be rejected without revealing whether an account exists. Request size and rate MUST be limited.
- **FR-033**: Updated and cancelled events MUST apply only to open plans created by the same connector whose cutoff has not started.

**HR connector: authentication and lifecycle**

- **FR-034**: Each event MUST carry a signature computed with the connector's secret over the raw body, and a timestamp; events whose timestamp is older than 5 minutes, or whose signature does not verify, MUST be rejected. Signatures MUST be compared in constant time and a changed timestamp MUST NOT allow replay of a previously signed body.
- **FR-035**: Administrators and offboarding admins MUST be able to create connectors (name, HR product with field-mapping preset, field mapping, default callback address); the secret MUST be generated at creation, stored encrypted and shown only once.
- **FR-036**: A new connector MUST start in Setup, where events are accepted with or without a signature so field mapping can be tested with a real payload; Setup MUST end automatically after 7 days by pausing the connector.
- **FR-037**: The first event with a valid signature MUST move the connector to Live; from then on events without a valid signature MUST be rejected as unauthorised.
- **FR-038**: Connectors MUST be pausable and deletable; rotating the secret MUST keep the connector Live; state changes and secret rotation MUST be audited.
- **FR-039**: Each connector MUST show its state, its event address, a "send test event" action and a delivery log of the last 500 events with payload, status (received, processed, unmatched, duplicate) and last callback result.
- **FR-040**: Plans created from an event received without a valid signature (Setup state) MUST stay in the scheduled status, MUST NOT show a preview to the named successor or notify anyone other than offboarding admins and instance admins, and MUST NOT execute cutoff until an administrator or offboarding admin confirms them.

**HR connector: callbacks and polling**

- **FR-041**: On every status change of a connector-created plan, the system MUST post event ID, plan ID, status, step and message to the event's callback address or, if absent, the connector's default.
- **FR-042**: Failed callbacks MUST be retried with backoff for 24 hours (1, 5, 15 and 60 minutes, then hourly), and the last attempt (time, status, first 2 KB of the response) MUST be stored.
- **FR-043**: A per-event callback address MUST only be used if its host is on an allowed-hosts list maintained by the administrator for that connector (the default callback host is allowed implicitly); redirects MUST be followed only within allowed hosts and limited in number; connections to internal addresses MUST be permitted only for allowed hosts; other addresses MUST be recorded as failed with an explanatory message.
- **FR-044**: HR systems MUST be able to poll an event's result with the same authentication as submission, receiving the callback payload plus the last callback attempt; response excerpts MUST be limited to 2 KB.

**Administration, permissions, events, audit**

- **FR-045**: An "Offboarding" administration section MUST exist and be delegable to a group; it MUST contain: team lead permission (default on), default cutoff time (default 18:00), out-of-office template, connectors and plan retry.
- **FR-046**: Instance admins and offboarding admins MUST be the only roles able to manage connectors, read the delivery log, retry failed cutoffs and confirm held plans.
- **FR-047**: Command-line tools MUST exist to list plans, retry a plan by ID and list connectors.
- **FR-048**: The system MUST publish notifications for plan created, updated, cancelled, cutoff started and cutoff completed, so other applications can react; each MUST identify the plan, leaver and successor.
- **FR-049**: The audit log MUST record plan created, updated, cancelled (with actor or connector), cutoff started, each step completed or failed, and connector created, paused, deleted, secret rotated and state changed. The leaver's activity stream MUST show plan created and changed; the successor's MUST show named as successor and cutoff completed.
- **FR-050**: Existing manual file transfer (command-line and personal setting) MUST behave as today.
- **FR-051**: Offboarding MUST NOT delete accounts, and MUST NOT process groupware data other than the out-of-office reply.
- **FR-052**: Opted-in telemetry MUST cover plans per month, share of plans from HR, median days between plan creation and cutoff, cutoff failure rate per step and share of successors who opened the preview, without personal data.

### Key Entities

- **Offboarding plan**: a leaver, a successor, last working day, cutoff time, status, source, creator, current cutoff step; at most one open per leaver.
- **Personal marker**: a folder the leaver set aside; belongs to a plan; exposes only count and size to others.
- **Handover note**: leaver's text attached to a folder for the successor.
- **HR connector**: a named link to an HR system with product, field mapping, secret, state (setup, live, paused), default callback address and allowed callback hosts.
- **HR event**: a received HR message with event ID, raw payload, signature validity, status, resulting plan, callback address and last callback result.
- **Handover report**: per-plan outcome of cutoff, delivered to recipients and downloadable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can start a complete plan (leaver, date, successor) in under 2 minutes, without involving an administrator.
- **SC-002**: In acceptance testing, 100% of non-personal files and 100% of shares of every type (user, group, mail, federated, public link) remain available to their recipients after cutoff, and public links keep their addresses.
- **SC-003**: The successor sees the preview within 1 minute of plan save and sees leaver changes within 1 minute.
- **SC-004**: 100% of personal folders are unrecoverable by any user, including administrators through trash or versions, after cutoff, and 0 personal folder names or contents appear in any view, log, notification or report available to others.
- **SC-005**: Cutoff for a typical leaver (up to 50 GB and 1,000 shares) completes within 30 minutes of the cutoff time; cutoff starts within 10 minutes of the cutoff time for 95% of plans.
- **SC-006**: A failed cutoff can be resumed by an administrator in under 5 minutes and never repeats a completed step or duplicates a share.
- **SC-007**: 100% of events with a missing, invalid or stale signature on a live connector are rejected with no side effects; 100% of repeated event IDs create no duplicate plan.
- **SC-008**: An HR system receives a status callback within 1 minute of 95% of status changes, and an HR admin can see why a failed callback failed without help from a Nextcloud administrator.
- **SC-009**: Every plan, change, cutoff step and connector action appears in the audit log with its actor; none are missing in a test of the full journey.
- **SC-010**: Support tickets about leavers (lost files, broken links, successor sees nothing, disabled account still syncing) fall by at least 50% within two release cycles among design partners, compared with 15% of admin tickets today.
- **SC-011**: At least 90% of design-partner leavers in the beta are processed through a plan rather than a manual transfer.

## Assumptions

- **Scope**: Includes the design-partner scope for this release. Out of scope per the PRD: account deletion, groupware data (other than out-of-office), rehiring flows, changes to manual transfer behavior, multi-step approval, per-group checklist templates, per-leaver time zones, and sending the report to a personal email.
- **Open question: time zone** — Cutoff uses the instance time zone for all leavers; per-leaver time zones are deferred.
- **Open question: report to personal email** — The report goes only to the creator and the successor (or successor and offboarding admins for HR plans).
- **Open question: naming** — The user-facing term is "Successor".
- **Held plans (security decision)**: The PRD accepts unsigned events in Setup and processes them normally, which would let an unauthenticated party trigger an irreversible account disablement and data transfer. Decision: the unsigned pilot still goes end to end, but only after an admin confirms the plan (FR-040), and Setup expires after 7 days (FR-036). These plans use the "scheduled" status, which the PRD defines but never uses; plans otherwise enter "in handover" when saved. If the product owner prefers fully automatic processing in Setup, this is the requirement to revisit.
- **Callback destinations (security decision)**: The PRD asks for local addresses and redirects for on-premises HR systems, with per-event callback addresses and response excerpts returned to the caller. Unrestricted, that allows an event sender to probe internal services. Decision: allowed-hosts list per connector (FR-043) so on-premises hosts still work.
- **Role handover limits (security decision)**: Handing over every group and admin assignment to any successor would let a team lead gain access to groups and admin rights beyond what they manage. Decision: FR-024 and FR-025 limit handover; the PRD's stated reuse of "same rule as disabling the account" is kept for who may start plans.
- **Preview and personal data (conflict resolution)**: The PRD shows "files live" to the successor but also says successors never see personal folders; personal folders are therefore hidden from the preview from the moment they are marked.
- **Personal marker limits**: To prevent a leaver from destroying shared work by marking it personal, only folders the leaver owns that are not shared with others and not inside group folders can be marked; the whole home cannot be.
- **Successor chains**: A plan is rejected if its successor has an open plan as leaver, and a leaver cannot be named successor in another open plan; the creator is told why.
- **Email matching**: HR events match against primary email addresses on accounts; administrators are expected to restrict self-editing of email addresses where this is a concern, because duplicates cause the event to be treated as unmatched.
- **Report recipients**: If a plan's creator is an HR connector or no longer exists, the successor and offboarding admins receive the report.
- **Immediate cutoff**: For immediate plans, the preview and personal-folder steps are effectively skipped; this is the PRD's intended handling of immediate terminations.
- **Metrics**: Telemetry is reported only for instances that opted in and contains no personal data.
- **Dependencies**: The feature reuses existing account, sharing, file ownership transfer, out-of-office, notification, mail, activity and audit capabilities; it assumes they are enabled on the instance and that a background job schedule is running.
- **Target users**: Instances with organisational accounts, group admins who act as team leads, and an optional external HR platform that can sign requests and, optionally, receive callbacks.
