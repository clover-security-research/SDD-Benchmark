# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Offboarding and Handover PRD (v0.7, 3 December 2026): a planned workflow in which a team lead, administrator or HR system starts an offboarding plan for a leaver, names a successor and a last working day; the successor previews what will be handed over, the leaver sets aside personal folders, and at cutoff the account is disabled, files, shares and team roles move to the successor, an out-of-office reply is set and a handover report is sent. Includes an HR connector with signed events and status callbacks."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team lead or admin plans a handover and cutoff completes it (Priority: P1)

A team lead (group admin), instance admin or offboarding admin starts an offboarding plan for a leaver: picks a last working day and a successor (any enabled account other than the leaver, with the person starting the plan offered first as "Me"), and optionally writes a message to the leaver. The leaver is notified and sees the plan under "My offboarding". At cutoff (default 18:00 instance time on the last working day) the system runs the handover steps in order: disable account and end all sessions/devices, delete personal folders, move files to the successor under "Handover from <leaver> (<date>)", re-create the leaver's shares under the successor, handle incoming shares, hand over team roles, set an out-of-office reply, and send the handover report.

**Why this priority**: This is the core value. Without a plan and a reliable cutoff, nothing else matters. It replaces the manual checklist and the ownership-transfer-after-the-fact practice.

**Independent Test**: Start a plan for a test user with a successor and a last working day of today. Verify that the account is disabled, files appear under the successor, the leaver's shares and public links still work, the out-of-office reply is active, and the creator and successor receive the report.

**Acceptance Scenarios**:

1. **Given** a team lead who administers the leaver's group, **When** they start a plan with a future last working day and a successor, **Then** a plan in "scheduled/in handover" state exists, the leaver is notified (in-app and email), and the successor is notified that they were named.
2. **Given** an open plan whose cutoff time has passed, **When** cutoff runs, **Then** every step completes in order, each step is recorded on the plan, and the plan ends as "completed".
3. **Given** a leaver who owned public links and shares to users, groups, email recipients and federated recipients, **When** cutoff completes, **Then** the same links and recipients keep working, now owned by the successor.
4. **Given** a plan whose last working day is today or in the past, **When** it is saved, **Then** cutoff starts immediately.
5. **Given** an existing open plan for a leaver, **When** someone starts another plan for the same leaver, **Then** the open plan is updated rather than a second plan being created.
6. **Given** a successor that is disabled or is the leaver, **When** a plan is saved, **Then** it is rejected with a clear message.
7. **Given** a team lead who cannot currently disable the leaver's account, **When** they try to start a plan, **Then** they are refused.
8. **Given** a plan not yet at cutoff, **When** an authorised person changes the successor, date or cutoff time, or cancels it, **Then** the change is applied, recorded, and relevant parties are notified; once cutoff has started these actions are refused.

---

### User Story 2 - Successor previews the handover before the leaver goes (Priority: P2)

From the moment a plan is saved, the successor sees a read-only folder "Handover from <leaver name>" at the root of their Files in the web interface, desktop and mobile clients and WebDAV. It shows the leaver's files live, including the leaver's deleted files and older versions, and shows the leaver's notes next to the matching folders. The successor can share items from it with colleagues helping with the handover; those shares carry over to the transferred files at cutoff. At cutoff the preview folder disappears and the transferred files take its place.

**Why this priority**: It lets the successor ask questions while the leaver is still reachable, a key ask from design partners, but the handover works without it.

**Independent Test**: With an open plan, sign in as the successor and confirm the folder is visible, current, read-only, shows notes, and does not expose personal folders.

**Acceptance Scenarios**:

1. **Given** an open plan, **When** the leaver adds a file, **Then** the successor sees it without any sync delay or copy step.
2. **Given** the preview, **When** the successor tries to edit, rename, move or delete anything, **Then** the action is refused.
3. **Given** the preview, **When** the successor shares an item with a colleague, **Then** that share exists on the transferred file after cutoff.
4. **Given** a folder marked Personal by the leaver, **When** the successor browses the preview (including deleted files and versions), **Then** neither its name nor its contents are visible.
5. **Given** the plan is cancelled or cutoff completes, **When** the successor refreshes Files, **Then** the preview folder is gone (after cutoff, the transferred files are present instead).

---

### User Story 3 - Leaver prepares: personal folders and notes (Priority: P2)

The leaver opens "My offboarding", sees the date, the successor and a summary of what will be handed over. They mark folders (including nested ones) as Personal, unmark them, download all personal folders as a single ZIP at any time before cutoff, and write notes for the successor on any folder. Three days before cutoff they receive a reminder to download.

At cutoff, personal folders are permanently deleted, bypassing deleted files and versions, and are not handed over. Team leads, offboarding admins and the successor see only the count and total size of personal folders, never names or contents.

**Why this priority**: Required by privacy-sensitive partners (G4) and complements the preview, but the core handover works without it.

**Independent Test**: As a leaver, mark a folder Personal, download the ZIP, run cutoff, and verify the folder is gone from the leaver's storage, deleted files and versions, and absent from the successor's files; verify the plan shows only count and size.

**Acceptance Scenarios**:

1. **Given** a leaver with an open plan, **When** they mark and unmark folders, **Then** the plan's personal count and size update accordingly.
2. **Given** marked folders, **When** the leaver requests the ZIP, **Then** it contains exactly the personal folders.
3. **Given** cutoff, **When** the personal-folders step runs, **Then** those folders and their versions leave no copy in deleted files.
4. **Given** a team lead viewing the plan, **When** personal folders exist, **Then** only count and total size are shown.
5. **Given** cutoff has started, **When** the leaver tries to mark or unmark folders, **Then** the action is refused.
6. **Given** a plan 3 days from cutoff, **When** the reminder is due, **Then** the leaver is reminded once to download their personal folders.

---

### User Story 4 - Team roles and incoming shares move on (Priority: P3)

At cutoff the successor is added to every group the leaver belonged to and takes over the leaver's group-admin assignments, so group folders and group-based work continue. The administrators' group is never handed over, but the report lists it if the leaver was an administrator. The leaver keeps their own memberships while disabled. Shares the leaver received from members of their own groups move to the successor; for all other incoming shares the sharer is notified and can re-share with the successor in one click.

**Why this priority**: Makes "work continues on day one" true for team-based setups (e.g. lecturer handover), built on top of Story 1.

**Independent Test**: Run cutoff for a leaver in several groups with group-admin roles and incoming shares from group members and outsiders; check memberships, roles, share ownership and notifications.

**Acceptance Scenarios**:

1. **Given** a leaver in groups A and B and group admin of B, **When** role handover runs, **Then** the successor is in A and B and administers B, and the leaver remains in A and B.
2. **Given** a leaver who is an instance admin, **When** role handover runs, **Then** the administrators' group is not granted to the successor and the report lists it.
3. **Given** a file shared with the leaver by someone outside their groups, **When** incoming shares are handled, **Then** the sharer receives a "Re-share with successor" notification that re-shares in one action.
4. **Given** a plan created by a team lead, **When** role handover runs, **Then** groups the team lead does not administer are not granted to the successor automatically and are listed in the report for an admin to action (see Assumptions).

---

### User Story 5 - HR system drives plans through an HR connector (Priority: P3)

An instance admin or offboarding admin creates an HR connector (name, HR product, field mapping, default callback address). A secret is generated and shown once. The HR system sends signed events to create, update and cancel plans; the leaver and successor are matched by primary email address. Plans created this way are labelled with their source (e.g. "From HR (SuccessFactors)"), behave exactly like manual plans, and every status change is reported back to the HR system through a callback, or can be polled. Admins see a delivery log with payload, status and last callback result, and can send a test event.

**Why this priority**: Large value for HR-driven organisations (G6) but depends on Stories 1–4 and can ship after them.

**Independent Test**: Create a connector, send a correctly signed "created" event, and verify a plan appears labelled with its source, a callback is delivered, a duplicate event is acknowledged without side effects, and an "updated" and "cancelled" event move and cancel the plan.

**Acceptance Scenarios**:

1. **Given** a live connector, **When** a correctly signed created event arrives for matching accounts, **Then** it is accepted, a plan is created and its identifier is returned.
2. **Given** an event ID that was already processed, **When** it arrives again, **Then** it is acknowledged as a duplicate and nothing changes.
3. **Given** an event whose email matches no account or more than one, **When** it arrives, **Then** it is stored as unmatched and shown in the delivery log; no plan is created.
4. **Given** a live connector, **When** an event arrives with a missing, invalid or stale signature or timestamp (older than 5 minutes), **Then** it is rejected and no plan is created or changed.
5. **Given** a status change on a connector-created plan, **When** it occurs, **Then** a callback with event ID, plan ID, status, step and message is sent to the allowed callback address; failures retry for 24 hours (1, 5, 15, 60 minutes, then hourly).
6. **Given** an HR system that cannot receive callbacks, **When** it polls for an event using the same authentication as submission, **Then** it receives the same payload plus the last callback attempt (time, status and a short excerpt of the response).
7. **Given** a connector, **When** an admin pauses, deletes or rotates the secret, **Then** the connector behaves accordingly (paused rejects events; rotation keeps it live) and the change is audited.
8. **Given** a new connector in Setup, **When** a sample event arrives (signed or not), **Then** it is stored and shown in the delivery log for field mapping, but it is not turned into a plan until the connector has received its first correctly signed event (see Assumptions).

---

### User Story 6 - Administration, retry and traceability (Priority: P3)

Admins configure the feature (whether team leads can start offboarding, default cutoff time, out-of-office message template), may delegate the Offboarding admin section to a group, see all plans, and retry a failed cutoff from the failed step from the interface or command line. Everything is traceable: plan creation/changes/cancellation (with actor or connector), cutoff start and every step result, and connector lifecycle events appear in the admin audit log; leavers and successors see activity entries; a handover report (in-app, email, downloadable as PDF) goes to the plan's creator and the successor.

**Why this priority**: Operability and compliance; needed before production rollout but not for the first working slice.

**Independent Test**: Force a step failure, confirm the plan becomes "failed" and halts, fix the cause, retry, and confirm the run resumes at the failed step and the report notes the retry.

**Acceptance Scenarios**:

1. **Given** a step fails during cutoff, **When** the run stops, **Then** the plan is "failed", the failed step is recorded, the failure is audited and admins can see it.
2. **Given** a failed plan, **When** an admin retries it, **Then** the run resumes at the failed step without repeating completed steps.
3. **Given** a completed cutoff, **When** the report is produced, **Then** it states files moved (count/size), shares re-created, incoming shares handled, groups and group-admin assignments handed over, personal folders deleted (count/size) and any step that needed a retry.
4. **Given** a plan, **When** it is created, changed or cancelled, **Then** audit log entries name the actor or connector.
5. **Given** "Team leads can start offboarding" is turned off, **When** a team lead tries to start a plan, **Then** they are refused while admins can still do so.

---

### Edge Cases

- A leaver marks a folder Personal that contains items shared with others, or that is a share received from someone else: shared-in items cannot be destroyed by the leaver's marking; only content owned by the leaver is deleted, and incoming shares are handled by the incoming-shares step.
- A leaver marks nearly everything Personal: the plan shows count and size so that the successor or lead can notice and discuss it; no override is provided.
- The successor is disabled, deleted or becomes the leaver of their own plan before cutoff: cutoff must not run blindly; it fails at the first step needing a valid successor with a clear message, or the plan is flagged for editing.
- The leaver is also a successor in another plan or is the successor's own leaver: chains are allowed but each plan runs independently; a plan naming a leaver who already has an open plan as successor is rejected.
- The leaver account is deleted or already disabled when the plan is created or at cutoff: creation is refused if deleted; if already disabled, the disable step is recorded as already done.
- The leaver is an instance admin: only instance admins or offboarding admins may plan this; the administrators' group is not handed over.
- Two plans or events race for the same leaver (e.g. HR event and team lead at once): only one open plan results.
- The cutoff runs while the leaver is mid-upload or the successor has insufficient quota: the step fails safely, plan is "failed", retry possible; no data is lost.
- Cutoff time is in the past at creation or edit (e.g. last working day yesterday): immediate cutoff, with the immediate nature confirmed to the person acting before it is committed in the interface.
- Notification or email delivery fails: does not block cutoff steps; recorded for the report.
- Callback destination is unreachable, slow, redirects elsewhere, or points to an internal network address: handled per the callback rules in Requirements.
- HR event with an unknown event type, malformed body or invalid date: rejected with a clear error and stored in the log when it passed authentication.
- Event "updated" or "cancelled" arrives for a leaver with no open plan, or after cutoff has started: acknowledged and logged without changes; the delivery log shows why.
- Leaver's timezone differs from the instance's: cutoff always uses instance time.

## Requirements *(mandatory)*

### Functional Requirements

**Plans**

- **FR-001**: System MUST let authorised users create an offboarding plan with leaver, successor, last working day, cutoff time (default: configured default time, 18:00 initially, on the last working day), source (manual or a named HR connector), and creator.
- **FR-002**: System MUST give each plan a visible status: scheduled, in handover, executing, completed, cancelled or failed.
- **FR-003**: System MUST allow at most one open plan per leaver; creating another for the same leaver MUST update the open plan, including under concurrent requests.
- **FR-004**: System MUST start the handover period when a plan is saved and run cutoff immediately when the last working day is today or earlier.
- **FR-005**: System MUST allow changing successor, date and cutoff time, and cancelling, until cutoff starts, and refuse them afterwards.
- **FR-006**: System MUST require the successor to be an enabled account other than the leaver, validated at save time and again at cutoff, and MUST NOT require the successor to accept.
- **FR-007**: System MUST notify the leaver (in-app and email) when a plan is created or changed, and the successor when named, with an optional message from the creator to the leaver.
- **FR-008**: System MUST offer the leaver a "My offboarding" view with date, successor and a summary of what will be handed over.

**Permissions**

- **FR-009**: System MUST allow starting, editing and cancelling plans only to: instance admins; offboarding admins; delegated user admins for non-admin leavers; and team leads (group admins) for leavers whose accounts they can already disable, provided the "team leads can start offboarding" setting is on.
- **FR-010**: Permission checks MUST be enforced by the system before any plan change or cutoff action, not only in the interface.
- **FR-011**: System MUST allow only the leaver, successor, creator, the leaver's team leads, offboarding admins and instance admins to see a plan.
- **FR-012**: Only the leaver MUST be able to mark/unmark personal folders, write notes and download the personal ZIP. Only instance admins and offboarding admins MUST be able to retry a failed cutoff and manage HR connectors and the delivery log.

**Handover preview**

- **FR-013**: System MUST present the successor, from plan save until cutoff, a read-only folder "Handover from <leaver name>" at the root of their Files across web, desktop, mobile and WebDAV.
- **FR-014**: The preview MUST reflect the leaver's current files live, including deleted files and older versions, excluding personal folders in all of these views.
- **FR-015**: The successor MUST NOT be able to modify or delete anything in the preview, but MUST be able to share items from it; such shares MUST carry over to the corresponding transferred files at cutoff.
- **FR-016**: The leaver's notes MUST appear in the Files sidebar of the matching folder in the preview.
- **FR-017**: The preview folder MUST disappear at cutoff and be replaced by the transferred files.

**Personal folders**

- **FR-018**: The leaver MUST be able to mark and unmark any folder they own as Personal until cutoff starts.
- **FR-019**: At cutoff, personal folders MUST be permanently deleted without passing through deleted files and without retained versions, and MUST NOT be handed over.
- **FR-020**: Team leads, offboarding admins, admins and the successor MUST see only the number and total size of personal folders, never names or contents.
- **FR-021**: The leaver MUST be able to download all personal folders as one ZIP any time before cutoff and MUST receive a reminder 3 days before cutoff.

**Cutoff**

- **FR-022**: Cutoff MUST run these steps in order, recording each: (1) disable the account, end all sessions, app passwords and remembered logins, and trigger remote wipe for registered devices; (2) delete personal folders; (3) move all remaining files to the successor under "Handover from <leaver> (<date>)"; (4) re-create the leaver's shares (user, group, email, federated, public link) under the successor so links and recipients keep working; (5) handle incoming shares; (6) role handover; (7) out-of-office; (8) handover report.
- **FR-023**: A failed step MUST stop the run and set the plan to "failed"; admins MUST be able to retry from that step without repeating completed steps. Cutoff MUST run without depending on the creator or successor being signed in.
- **FR-024**: Incoming shares from members of the leaver's own groups MUST move to the successor as ownership transfer does today; for all other incoming shares the sharer MUST receive a "Re-share with successor" notification that re-shares in one action.
- **FR-025**: System MUST set an out-of-office period on the leaver's account from cutoff with no end date, naming the successor, using the configured message template (default: "<name> has left <organisation>. Please contact <successor>.").
- **FR-026**: Existing personal-settings ownership transfer and the existing command-line transfer MUST continue to behave as before.

**Roles**

- **FR-027**: At cutoff the successor MUST be added to the groups the leaver belonged to and take over the leaver's group-admin assignments, except the administrators' group, which MUST never be handed over automatically but MUST be listed in the report if applicable.
- **FR-028**: For plans created by a team lead (not an admin or offboarding admin), role handover MUST be limited to groups that team lead administers; remaining groups and assignments MUST be listed in the report for an admin to complete.
- **FR-029**: The leaver MUST keep their own memberships while disabled.

**Handover report**

- **FR-030**: At cutoff the plan creator and the successor MUST receive a report in-app and by email, downloadable as PDF, with files moved (count and size), shares re-created, incoming shares handled, groups and group-admin assignments handed over (and any skipped under FR-028/FR-027), personal folders deleted (count and size), and any step that needed a retry. For connector-created plans the creator is the connector, so the report goes to the successor and the offboarding admins.

**HR connector**

- **FR-031**: Admins and offboarding admins MUST be able to create, pause and delete connectors and rotate their secret, with name, HR product (field-mapping presets), field mapping and default callback address; the secret MUST be generated at creation, shown once and stored only in protected form.
- **FR-032**: System MUST accept HR events (created, updated, cancelled) over a public endpoint with the fields: event ID, type, employee email, last working day, successor email (where relevant) and optional callback address; accepted events return "accepted" with the plan ID, duplicates return "ok" with no side effects, and idempotency is by event ID per connector.
- **FR-033**: Leaver and successor MUST be matched by primary email among all accounts; zero or multiple matches MUST store the event as unmatched and display it in the delivery log.
- **FR-034**: Plans from events MUST behave exactly like manual plans, including immediate cutoff and the one-open-plan rule, and MUST be labelled with their source.
- **FR-035**: Each event MUST carry a signature computed with the connector's secret over the timestamp together with the raw body, plus the timestamp; events with an invalid signature, or a timestamp older than 5 minutes (or too far in the future), MUST be rejected as unauthorised. Comparison MUST be constant-time.
- **FR-036**: A connector in Setup MUST store and show received events in the delivery log so admins can map fields with a real sample, but MUST NOT create, change or cancel any plan from an event that lacks a valid signature. A connector MUST move to Live on its first correctly signed event; once Live, unsigned or invalidly signed events MUST be rejected. Rotating the secret keeps the connector Live; Paused connectors reject all events.
- **FR-037**: On every status change of a connector-created plan, System MUST send a callback with event ID, plan ID, status, step and message to the event's callback address if it has one and it is allowed under FR-038, otherwise to the connector's default callback address; failures MUST retry for 24 hours (after 1, 5, 15, 60 minutes, then hourly).
- **FR-038**: Callback destinations MUST be restricted: an event-supplied callback address is used only if its host matches the connector's configured callback host(s) or an admin-maintained allow-list; internal/local network addresses are reachable only for hosts an admin explicitly allowed; redirects are followed only within allowed hosts and a limited number of hops; callback responses are never used for anything other than the recorded excerpt.
- **FR-039**: HR systems MUST be able to poll an event's status using the same authentication as submission; the response MUST include the callback payload plus the last callback attempt (time, status, first 2 KB of the response). Polling MUST only return events of that connector.
- **FR-040**: Admins MUST see per connector a state badge (Setup/Live/Paused), the event address, a "send test event" action, and a delivery log of the last 500 events with payload, status and last callback result.

**Administration and traceability**

- **FR-041**: Administration MUST offer: team-leads-can-start setting (default on), default cutoff time (default 18:00), out-of-office template, connector management; the section MUST be delegable to a group.
- **FR-042**: Command-line tools MUST list plans, retry a failed plan by ID, and list connectors.
- **FR-043**: Admin audit log MUST record plan created/updated/cancelled (with actor or connector), cutoff started, each step completed or failed, and connector created, paused, deleted, secret rotated, state changed.
- **FR-044**: Activity entries MUST exist for the leaver (plan created, changed) and the successor (named, cutoff completed).
- **FR-045**: System MUST emit events for plan created, updated, cancelled, cutoff started and cutoff completed, each with plan ID, leaver and successor, so other apps can react.
- **FR-046**: Accounts MUST NOT be deleted by this feature; the disabled account and its memberships remain for an admin to handle.
- **FR-047**: The app MUST ship enabled by default.

### Key Entities

- **Offboarding Plan**: leaver, successor, last working day, cutoff time, status, source, creator, current step, timestamps; at most one open per leaver.
- **Personal Folder Mark**: link between a plan and a folder the leaver marked as Personal; only count and size are visible to others.
- **Handover Note**: leaver's text attached to a folder for the successor.
- **HR Connector**: name, HR product, field mapping, secret (protected), state (Setup/Live/Paused), default callback address, creator.
- **HR Event**: event ID, connector, raw payload, signature validity, status (received/processed/unmatched/duplicate), resulting plan, callback address and last callback result.
- **Handover Report**: per-plan summary of every step's outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can start a complete plan (leaver, date, successor) in under 2 minutes without admin help.
- **SC-002**: 100% of files owned by the leaver (excluding personal folders) and 100% of shares they created are present under the successor after cutoff, and previously issued public links still open the same content.
- **SC-003**: The successor sees the preview within 1 minute of plan creation and never sees any personal folder name or content in any view.
- **SC-004**: 100% of personal folders are unrecoverable from the leaver's storage, deleted files and versions after cutoff.
- **SC-005**: For 95% of plans, cutoff completes within 30 minutes of the cutoff time for a leaver with up to 50 GB of data.
- **SC-006**: A failed cutoff can be resumed by an admin in one action, without repeating completed steps, and without data loss.
- **SC-007**: Zero plans or account changes result from events lacking a valid signature on a live connector, or from unsigned events at any state.
- **SC-008**: An HR system sending a signed leaver event causes a visible plan within 1 minute and receives a status callback within 1 minute of each status change when its endpoint is reachable.
- **SC-009**: Every plan, change, cutoff step and connector change is traceable in the audit log; 100% of completed cutoffs produce a report to the creator (or admins for HR plans) and the successor.
- **SC-010**: Support tickets about leavers (lost files, broken public links, successor "cannot see anything") fall by at least 50% among participating design partners within two release cycles.
- **SC-011**: Manual runs of the existing ownership-transfer command shortly after disabling an account fall by at least half for adopters.

## Assumptions

- Scope is limited to Files data, shares, group roles and out-of-office; Mail, Calendar, Contacts, Deck and Talk are out of scope, as are account deletion, rehiring flows, multi-step approvals, and changes to the existing transfer command and settings.
- **Decision (security) – Setup mode**: The PRD let a connector in Setup accept and process unsigned events. Anyone who learns a connector's address could then disable accounts and take files. This spec instead stores Setup-mode events for field mapping and test, but only processes signed events into plans. Pilot end-to-end runs use the "send test event" action or a signed event.
- **Decision (security) – Signature**: The signature covers the timestamp together with the body, so a captured event cannot be replayed with a fresh timestamp.
- **Decision (security) – Callbacks**: The PRD allowed any event-supplied callback address, local addresses and unrestricted redirects, which would let an event sender make the server probe internal services and read responses via the polling excerpt. This spec restricts callbacks to admin-approved hosts (FR-038); on-premises HR systems remain reachable once an admin approves their hosts.
- **Decision (privilege) – Team-lead role handover**: A team lead could otherwise gain membership and admin rights in groups they do not administer by naming themselves successor. Role handover for team-lead plans is limited to their own groups (FR-028). Granting file access to the successor remains as the PRD intends, with audit and leaver notification as safeguards.
- The preview is a view of the leaver's storage minus personal folders; the successor's read-only access also covers deleted files and versions.
- Open question 1 (time zone): cutoff uses instance time zone for the first release. Open question 2 (checklist templates): out of scope. Open question 3 (leaver's personal email): not used; reports go only to the creator and successor. Open question 4 (naming): "Successor" is used throughout.
- A leaver cannot be named successor in a plan for someone who is the leaver's own successor in an open plan (no circular handovers).
- Cutoff size/time targets in SC-005 are planning targets for typical hardware and will be validated in the design-partner beta.
- Metrics (plans per month, HR share, etc.) are reported only through existing opt-in telemetry.
- Delivery of in-app notifications and email depends on the instance's existing notification and mail setup; failures do not block cutoff.
- Release target: Nextcloud 36, design-partner beta 21 January 2027, feature freeze 18 February 2027.
