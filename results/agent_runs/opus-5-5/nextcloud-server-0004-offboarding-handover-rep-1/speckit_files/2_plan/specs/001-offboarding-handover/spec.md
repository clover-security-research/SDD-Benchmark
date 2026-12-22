# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Offboarding and Handover' (Draft v0.7): planned offboarding of leavers with a named successor, a handover preview, personal folders, an automated cutoff (disable, transfer files/shares/roles, out-of-office, report) and an HR connector that drives plans through signed events."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team lead or admin plans an offboarding and cutoff happens automatically (Priority: P1)

A team lead (group admin), a delegated user admin, an offboarding admin or an instance admin opens the leaver's account, chooses **Start offboarding**, picks the last working day and a successor, and optionally writes a message for the leaver. The plan is saved with a visible status. The leaver and the successor are notified. At the cutoff time, the system disables the leaver's account and signs out all their devices, moves the leaver's files and the shares they made to the successor, handles the shares the leaver received, hands over the leaver's group memberships and group-admin roles, sets an out-of-office reply that names the successor, and sends a handover report to the plan creator and the successor.

**Why this priority**: This is the core of the feature. Without it nothing is planned or automated, and today's problems remain: lost files, broken links, late or early disabling, and a successor who cannot see anything. Every other story builds on the plan and the cutoff.

**Independent Test**: As a group admin, create a plan for a member of your group with a cutoff a few minutes in the future and name another account as successor. Wait for the cutoff. Verify that the leaver cannot log in, the leaver's files are in the successor's Files under "Handover from <leaver> (<date>)", the leaver's public links still open, the successor is in the leaver's groups, and both creator and successor have received the report.

**Acceptance Scenarios**:

1. **Given** Ana is group admin of *Sales-North* and Ben is a member of it, **When** Ana starts offboarding for Ben with last working day 2027-02-15 and successor Carla, **Then** a plan exists with status `in_handover`, cutoff 2027-02-15 18:00 instance time, source `manual`, and creator Ana, and Ben and Carla each get an in-app notification and an email.
2. **Given** Ana is group admin of *Sales-North* only, **When** she tries to start offboarding for an account that is not in any group she administers, or for an instance admin or delegated admin, **Then** the system refuses and no plan is created.
3. **Given** an open plan for Ben exists, **When** someone allowed to manage it saves another plan for Ben, **Then** the open plan is updated rather than duplicated, and the change is recorded in the audit log.
4. **Given** a plan whose last working day is today and whose cutoff time has already passed, or whose last working day is in the past, **When** it is saved, **Then** cutoff starts on the next scheduler run (within 5 minutes) without waiting for another day.
5. **Given** a plan in `in_handover`, **When** the cutoff time passes, **Then** the steps run in this order: disable and sign out, delete personal folders, transfer files, transfer outgoing shares, handle incoming shares, hand over roles, set out-of-office, send report. Each step is recorded on the plan, and the plan ends as `completed`.
6. **Given** a cutoff step fails, **When** the failure happens, **Then** the run stops, the plan becomes `failed` showing the failed step, and an instance admin or offboarding admin can retry. The retry resumes at the failed step and does not repeat completed steps.
7. **Given** Ben made user, group, mail, federated and public-link shares, **When** cutoff completes, **Then** each share still works for its recipients with the same link token, now owned by the successor.
8. **Given** Ben received shares from members of his own groups and from people outside his groups, **When** cutoff completes, **Then** shares from group members have moved to the successor, and each other sharer gets a *Re-share with successor* notification that re-shares the item with the successor in one action.
9. **Given** a plan before cutoff has started, **When** an authorised person cancels it or changes the successor, date or cutoff time, **Then** the change takes effect, the leaver and the affected successor(s) are notified, and the change is audit-logged. Once cutoff has started, these actions are refused.

---

### User Story 2 - Successor previews the handover before the leaver leaves (Priority: P1)

From the moment a plan is saved, the successor sees a read-only folder **Handover from <leaver name>** in the root of their Files. It shows the leaver's non-personal files as they are right now, plus their deleted files and older versions, and the leaver's notes appear in the sidebar. The successor can ask the leaver questions while the leaver is still around. The successor can also share preview items with internal colleagues who help with the handover.

**Why this priority**: Valmont's main request. It is what makes the handover a handover rather than a dump at cutoff. It is also the part with the biggest privacy exposure, so its limits must be built in from the start.

**Independent Test**: Create a plan, log in as the successor, and check that the preview folder appears in the web UI and over WebDAV. Check that files can be opened but not changed, moved or deleted, that folders marked personal are absent, that notes show in the sidebar, and that the folder disappears when the plan is cancelled.

**Acceptance Scenarios**:

1. **Given** a saved plan naming Carla as successor of Ben, **When** Carla opens her Files (web, desktop, mobile or WebDAV), **Then** she sees a folder "Handover from Ben Ortiz" at the root that lists Ben's current files.
2. **Given** the preview, **When** Carla tries to edit, rename, move, upload into or delete anything in it, **Then** the action is refused and Ben's data is unchanged.
3. **Given** Ben has marked *Private* as personal, **When** Carla browses the preview, including its deleted files and versions, **Then** neither *Private*, nor anything inside it, nor deleted items or versions that came from it are visible, listed, searchable or downloadable.
4. **Given** Ben deleted a non-personal file today, **When** Carla opens the preview's deleted files, **Then** she sees the file and can open it read-only, but cannot restore or permanently delete it.
5. **Given** Ben wrote a note on *Sales/Q1 pipeline*, **When** Carla selects that folder in the preview, **Then** the note appears in the sidebar as plain text.
6. **Given** the preview, **When** Carla shares an item from it with an internal colleague or group, **Then** the share is created. **When** she tries to create a public link, mail share or federated share, or to give the recipient re-share or edit permission, **Then** it is refused.
7. **Given** the plan is cancelled or the successor is changed to someone else, **When** Carla next lists her Files, **Then** the preview folder is gone and the shares she created from it are removed.
8. **Given** cutoff completes, **When** Carla lists her Files, **Then** the preview folder has been replaced by "Handover from Ben Ortiz (2027-02-15)". Shares she created from the preview (other than to Ben himself) now point at the matching transferred items.

---

### User Story 3 - Leaver keeps personal data personal (Priority: P2)

The leaver sees their plan under **My offboarding**, including date, successor and a summary of what will be handed over. They can mark folders as **Personal**, download all personal folders as one ZIP, and write notes for the successor. Personal folders are never shown to anyone else and are deleted permanently at cutoff.

**Why this priority**: This is a data-protection requirement (G4, Valmont's DPO). The P1 stories can technically run without it, but no design partner with privacy obligations can go live until it exists.

**Independent Test**: As the leaver, mark a folder personal, add a note on another folder and download the personal ZIP. As the successor and as the team lead, confirm that only the count and total size of personal folders are visible. After cutoff, confirm the personal folder is gone from the successor's files, the leaver's trash and the leaver's versions.

**Acceptance Scenarios**:

1. **Given** Ben has an open plan, **When** he opens *My offboarding*, **Then** he sees last working day, cutoff time, successor, the message from the creator, plan status, and a summary of what will be handed over (file count and size, shares, groups and group-admin roles).
2. **Given** an open plan before cutoff, **When** Ben marks *Private* and *Projects/2019 personal review* as personal, **Then** both are recorded, and he can unmark them again until cutoff starts.
3. **Given** Ben tries to mark his Files root, a file rather than a folder, a folder shared with him by someone else, or a folder on external or group storage he does not own, **When** he submits, **Then** the system refuses. Only folders he owns in his own home can be marked.
4. **Given** personal folders are marked, **When** the team lead, an offboarding admin, an instance admin or the successor views the plan, **Then** they see only the number and total size of personal folders, never names, paths or contents.
5. **Given** personal folders are marked, **When** Ben chooses *Download personal folders*, **Then** he gets a single ZIP of all of them. **When** anyone else requests it, **Then** it is refused.
6. **Given** cutoff is 3 days away and Ben has personal folders, **When** the reminder is due, **Then** Ben gets a notification and an email reminding him to download them.
7. **Given** cutoff runs, **When** the personal-folder step completes, **Then** those folders, their deleted copies and their versions are gone permanently, and no shares of them remain (including public links).
8. **Given** Ben writes a note on a folder, **When** he saves it, **Then** it appears for the successor in the preview sidebar. Ben can edit or remove it until cutoff starts.

---

### User Story 4 - HR system drives offboarding through a connector (Priority: P2)

An instance admin or offboarding admin creates an HR connector for the organisation's HR platform. The HR platform sends signed `leaver.created`, `leaver.updated` and `leaver.cancelled` events. The system matches the leaver and successor to accounts, creates, moves or cancels plans that behave exactly like manual ones, and reports each plan status change back to the HR system by callback or polling.

**Why this priority**: Hanseatic's main request (G6). It depends on US1 for plan behaviour but can be delivered and tested separately.

**Independent Test**: Create a connector and send a signed `leaver.created` event for a test leaver with a future date. Verify the plan appears labelled "From HR (<product>)". Then send `leaver.updated` with a new date, then `leaver.cancelled`, checking the plan each time. Verify the configured callback endpoint gets one status message per change and that the polling endpoint returns the same status.

**Acceptance Scenarios**:

1. **Given** a Live connector, **When** a correctly signed `leaver.created` event arrives with a fresh timestamp and both emails matching exactly one eligible account each, **Then** the endpoint answers `202 Accepted` with the plan ID, and a plan exists with source = the connector, labelled "From HR (<product>)".
2. **Given** an event ID that was already received by this connector, **When** the same event ID arrives again, **Then** the endpoint answers `200` with the original plan ID and nothing changes.
3. **Given** a Live connector, **When** an event arrives with no signature, a wrong signature, or a timestamp more than 5 minutes off the server clock in either direction, **Then** it is rejected with `401` and nothing is created.
4. **Given** an email in an event matches no eligible account, or more than one, **When** the event is processed, **Then** it is stored as `unmatched`, shown in the delivery log with the reason, and no plan is changed.
5. **Given** an event names a leaver who is an instance admin or holds delegated admin rights, **When** it is processed, **Then** it is stored as `unmatched` with the reason "protected account", and an admin must plan that leaver manually.
6. **Given** an HR-created plan, **When** `leaver.updated` arrives with a new last working day or successor, **Then** the plan is updated as if edited manually (refused if cutoff has started). **When** `leaver.cancelled` arrives, **Then** the plan is cancelled if cutoff has not started.
7. **Given** a new connector in **Setup**, **When** an unsigned event arrives, **Then** it is stored as a sample in the delivery log for field mapping and shown with its payload, but no plan is created, changed or cancelled and no callback is sent.
8. **Given** a connector in Setup, **When** the first correctly signed event arrives, **Then** the connector becomes **Live**, that event is processed normally, and from then on unsigned or badly signed events get `401`.
9. **Given** a paused connector, **When** any event arrives, **Then** it is refused without processing. **Given** a deleted connector, **Then** its endpoint behaves as if it never existed.
10. **Given** an HR-created plan changes status, **When** a callback is due, **Then** a message `{event_id, plan_id, status, step, message}` goes to the event's callback URL if it is allowed for this connector, otherwise to the connector's default callback URL. Failed deliveries are retried after 1, 5, 15 and 60 minutes, then hourly, for up to 24 hours.
11. **Given** an HR system that cannot receive callbacks, **When** it sends a correctly signed poll for an event ID, **Then** it gets the same status payload plus the time and HTTP status of the last callback attempt. Unsigned polls are refused in every connector state.
12. **Given** an instance admin or offboarding admin, **When** they rotate a connector's secret, **Then** the new secret is shown once, the connector stays Live, and the old secret stops working right away.

---

### User Story 5 - Admins configure, monitor and recover offboarding (Priority: P3)

Instance admins can delegate the **Offboarding** admin section to a group, such as HR-IT. In it, admins and offboarding admins set the defaults (whether team leads may start offboarding, the default cutoff time, the out-of-office template), manage HR connectors and their delivery logs, see all plans, and retry failed cutoffs. Command-line equivalents exist for listing plans and connectors and for retrying.

**Why this priority**: Needed for operation and support, but the P1/P2 stories carry the user value.

**Independent Test**: Delegate the Offboarding section to a group. As a member of that group, change the default cutoff time and confirm that new plans use it. Turn off "Team leads can start offboarding" and confirm a group admin can no longer start a plan. Force a cutoff step to fail and retry it from the admin UI and from the command line.

**Acceptance Scenarios**:

1. **Given** an instance admin delegates the Offboarding section to group *HR-IT*, **When** a member of *HR-IT* opens Administration settings, **Then** they can see and manage every plan and HR connector. They cannot reach other admin sections through this feature.
2. **Given** "Team leads can start offboarding" is off, **When** a group admin who is not otherwise an admin tries to start, edit or cancel a plan, **Then** it is refused. Plans that already exist are unaffected.
3. **Given** a `failed` plan, **When** an admin or offboarding admin retries it (UI or `occ offboarding:retry <planId>`), **Then** execution resumes at the failed step. The report notes which steps needed a retry.
4. **Given** any plan, connector or cutoff action, **When** it happens, **Then** the admin audit log records it with the acting user or connector.

---

### Edge Cases

- **Successor becomes unavailable**: if the successor is disabled or deleted before cutoff, the plan stays open, the creator and the offboarding admins are told to pick a new successor, and cutoff will not start for it. If this happens during cutoff, the run fails at the current step and can be retried after the successor is changed.
- **Successor not ready to receive files**: if server-side encryption requires the successor to have logged in once and they have not, the file-transfer step fails with a clear reason and can be retried after they log in. The creator is warned about this when the plan is saved.
- **Leaver or successor is the plan creator**: a team lead cannot start a plan for themselves. A team lead may name themselves as successor.
- **Leaver already disabled**: a plan can still be created. Step 1 just confirms the account is disabled and revokes any remaining sessions and tokens.
- **Successor is also a leaver**: allowed. The successor's own plan later hands over the transferred files like any other files. A plan whose successor is the leaver of a plan that has already completed is refused, because that account is now disabled.
- **Chains and loops**: A → B and B → A plans can both be open. The second cutoff to run finds a disabled successor and does not start, as described above.
- **Concurrent edits**: if two people edit the same plan at once, the last save wins and both changes are audit-logged. An edit that arrives after cutoff has started is refused.
- **Cutoff time already past when the date is changed**: the plan goes to cutoff on the next scheduler run (same rule as immediate terminations).
- **Personal folder moved or renamed**: the mark follows the folder. If the leaver moves a personal folder into another personal folder, it is counted once.
- **Personal folder contains shares from the leaver**: those shares are deleted with the folder at cutoff and are not re-created for the successor. The report counts them under personal-folder deletions, without names.
- **Personal folder unmarked after leaver deleted it**: it is no longer personal. It reaches the preview's deleted files only if it was never marked at deletion time. Items deleted while marked stay hidden from the preview.
- **Very large homes**: cutoff must finish without per-file interaction and must survive a background job being interrupted. Progress is recorded per step, so a rerun continues where the last one stopped.
- **External storage or group-folder content**: content the leaver does not own (group folders, external storages mounted for others) is not transferred and not previewed. It stays where it is, and the report lists it as not handed over.
- **Leaver is in the `admin` group**: membership of `admin` is never handed over, and the report says the leaver was an admin. The same applies to groups that carry delegated admin rights (see FR-033).
- **HR event for a leaver who has an open manual plan**: the HR event updates the existing plan (one open plan per leaver). The plan's source becomes the connector, and the change is audit-logged.
- **HR event changing date after cutoff started**: refused. The event is stored, the delivery log shows the reason, and a callback with the current status is sent.
- **Clock skew of HR system**: events more than 5 minutes outside the server time, in either direction, are rejected with `401` and a reason that says the timestamp is out of range.
- **Callback URL not allowed**: if an event's callback URL is not allowed for the connector, the event is still processed, callbacks go to the default URL (or nowhere if none is set), and the delivery log shows why.

## Requirements *(mandatory)*

### Functional Requirements

#### Plans

- **FR-001**: A plan MUST record: leaver, successor, last working day, cutoff date-time, status (`scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed`), source (manual or a specific HR connector), creator (user or connector), an optional message for the leaver, the current cutoff step, and created/updated times.
- **FR-002**: The cutoff MUST default to the configured default cutoff time (18:00 unless changed) in the instance time zone on the last working day. Whoever creates or edits the plan MAY set another cutoff time.
- **FR-003**: There MUST be at most one open plan per leaver. A plan is open while its status is `scheduled`, `in_handover`, `executing` or `failed`. Saving a new plan for a leaver with an open plan MUST update that plan, subject to FR-008.
- **FR-004**: The handover period MUST start when the plan is saved, and the plan MUST then be in `in_handover`. `scheduled` is used only for a plan whose successor is temporarily unavailable (Edge Cases). A plan whose cutoff time is now or in the past MUST start cutoff on the next scheduler run, within 5 minutes.
- **FR-005**: Successor, last working day, cutoff time and message MUST be editable, and the plan MUST be cancellable, until cutoff starts. After that these actions MUST be refused.
- **FR-006**: The successor MUST be an enabled account other than the leaver. The successor MUST NOT have to accept, and MUST be notified (in-app and email) when named or removed.
- **FR-007**: The leaver MUST be notified (in-app and email) when a plan for them is created, changed or cancelled. The plan MUST appear under *My offboarding* in their personal settings.

#### Who may do what (checked before every action, on the server)

- **FR-008**: Starting, editing and cancelling a plan MUST be allowed only for: instance admins; offboarding admins; delegated user admins, for leavers who are not instance admins; and team leads (group admins), for leavers they could disable today, but only while *Team leads can start offboarding* is on. Team leads MUST NOT be able to start a plan for themselves, for instance admins, or for accounts with delegated admin rights.
- **FR-009**: A plan, its status and its summary MUST be visible only to the leaver, the successor, the creator, team leads who can manage the leaver, offboarding admins and instance admins. Anyone else MUST get the same response as for a plan that does not exist.
- **FR-010**: Marking personal folders, writing notes and downloading the personal ZIP MUST be allowed only for the leaver, and only before cutoff starts.
- **FR-011**: Retrying a failed cutoff, managing HR connectors and reading the delivery log MUST be allowed only for instance admins and offboarding admins.
- **FR-012**: Every plan change by a person MUST re-check that person's permission for the leaver at the time of the change, not only when the plan was created.

#### Handover preview

- **FR-013**: While a plan is open and before cutoff, the successor MUST see a folder "Handover from <leaver display name>" at the root of their Files in every client (web, desktop, mobile, WebDAV). If that name is taken, a distinguishing suffix MUST be added.
- **FR-014**: The preview MUST show the leaver's current own files live, and the leaver's deleted files and file versions, read-only.
- **FR-015**: The preview MUST exclude every folder marked personal, everything inside it, and deleted items and versions that came from a personal folder. Excluded items MUST NOT be reachable by listing, search, direct path, file ID, preview images, download or sharing.
- **FR-016**: The preview MUST NOT allow the successor to create, change, rename, move, delete, restore or permanently delete anything.
- **FR-017**: The successor MAY share preview items only with internal users and groups, read-only, without re-share. Public links, mail shares and federated shares from the preview MUST be refused.
- **FR-018**: When the plan is cancelled or the successor changes, the preview MUST disappear for the previous successor, and shares they created from it MUST be removed. At cutoff, the preview MUST be replaced by the transferred files, and preview shares MUST carry over to the matching transferred items.
- **FR-019**: Leaver notes MUST be shown as plain text (never as markup) in the Files sidebar for the matching folder in the preview.
- **FR-020**: *My offboarding* MUST tell the leaver plainly that the successor can see their non-personal files, deleted files and versions during the handover period.

#### Personal folders

- **FR-021**: Before cutoff starts, the leaver MUST be able to mark and unmark as personal any folder they own in their own home, except the home root. Files, shared-in folders and storages they do not own MUST NOT be markable.
- **FR-022**: Team leads, offboarding admins, instance admins and the successor MUST see only the number and total size of personal folders, never names, paths or contents.
- **FR-023**: The leaver MUST be able to download all personal folders as one ZIP until cutoff starts, and MUST get a reminder (in-app and email) 3 days before cutoff if any personal folders are marked. Plans with less than 3 days left send the reminder when the first folder is marked.
- **FR-024**: At cutoff, personal folders MUST be deleted permanently, together with their deleted copies, versions and any shares of them, without passing through *Deleted files*. They MUST NOT be transferred.

#### Cutoff

- **FR-025**: Cutoff MUST run in this order and record each step's outcome on the plan: (1) disable the account, revoke all sessions, app passwords and remembered logins, and trigger remote wipe for devices registered for it; (2) delete personal folders; (3) transfer files; (4) transfer outgoing shares; (5) handle incoming shares; (6) role handover; (7) out-of-office; (8) handover report.
- **FR-026**: Cutoff MUST run without any user session and MUST NOT depend on the creator or leaver being online.
- **FR-027**: If a step fails, the run MUST stop, the plan MUST become `failed` with the failed step and reason recorded, and a retry MUST resume at that step without repeating completed steps. Each step MUST be safe to rerun after a partial failure.
- **FR-028**: A plan MUST NOT be executed by two runs at the same time.
- **FR-029**: File transfer MUST move all of the leaver's own files (except personal folders) into the successor's Files under "Handover from <leaver display name> (<last working day, YYYY-MM-DD>)", using the existing ownership-transfer behaviour.
- **FR-030**: Every share the leaver made (user, group, mail, federated, public link) MUST continue under the successor's ownership with unchanged recipients, permissions, expiry, passwords and link tokens.
- **FR-031**: Incoming shares from people who share a group with the leaver MUST move to the successor in the same way the existing ownership transfer does. For every other incoming share, the sharer MUST get a *Re-share with successor* notification that re-shares the same item with the successor in one action, with the original permissions.

#### Role handover

- **FR-032**: At cutoff, the successor MUST be added to each group the leaver belonged to, and given each group-admin assignment the leaver held, except as limited by FR-033 and FR-034. The leaver MUST keep their own memberships and assignments.
- **FR-033**: Membership of `admin` and of any group that grants delegated admin rights MUST NOT be handed over. The report MUST list these groups as "not handed over – admin rights" for an instance admin to decide.
- **FR-034**: For plans created or last edited by a team lead, role handover MUST cover only groups that team lead administers. All other groups MUST be listed in the report as "not handed over – outside creator's scope".

#### Out-of-office

- **FR-035**: At cutoff, the leaver's account MUST get an out-of-office period from cutoff with no end date, naming the successor as replacement, using the configured message template.

#### Handover report

- **FR-036**: At cutoff completion, the creator (or, for HR plans, the offboarding admins) and the successor MUST receive a report in-app and by email, also downloadable as PDF. It MUST contain: files moved (count, size); shares re-created by type; incoming shares moved and sharers notified (counts); groups and group-admin assignments handed over and not handed over (with reason); personal folders deleted (count, size only); and steps that needed a retry.

#### HR connector

- **FR-037**: Instance admins and offboarding admins MUST be able to create a connector with name, HR product (selects a field-mapping preset), field mapping, default callback URL and allowed callback hosts. A random secret MUST be generated at creation and shown once. The secret MUST be stored encrypted and never shown again.
- **FR-038**: Each connector MUST have an event endpoint identified by a non-guessable connector identifier, and MUST accept JSON events with `event_id`, `type` (`leaver.created`, `leaver.updated`, `leaver.cancelled`), `employee_email`, `last_working_day`, `successor_email` and optional `callback_url`, after applying the connector's field mapping.
- **FR-039**: An event MUST be signed with HMAC-SHA256 using the connector secret, computed over the timestamp header value and the raw body together, and sent in `X-Nextcloud-HR-Signature: sha256=<hex>` with `X-Nextcloud-HR-Timestamp`. Signature comparison MUST be constant-time. Timestamps more than 5 minutes away from server time MUST be rejected.
- **FR-040**: A new connector MUST start in **Setup**. In Setup, unsigned or badly signed events MUST be stored as samples (payload visible in the delivery log for mapping) but MUST NOT create, change or cancel plans or trigger callbacks. The first correctly signed event MUST move the connector to **Live** and MUST be processed normally.
- **FR-041**: In **Live**, events without a valid signature MUST be rejected with `401` and MUST NOT be stored as processable. In **Paused**, all events MUST be refused without processing. Deleting a connector MUST disable its endpoints. Rotating the secret MUST keep the connector's state, and the old secret MUST stop working immediately.
- **FR-042**: `event_id` MUST be unique per connector. A repeated event ID MUST be answered `200` with the original plan ID and MUST NOT change anything. A new accepted event MUST be answered `202` with the plan ID.
- **FR-043**: Leaver and successor MUST be matched by primary email, case-insensitively. An email counts as a match only for accounts whose primary email is set by an admin or identity provider, or is verified. A matched successor MUST be enabled. If either address matches zero or several eligible accounts, the event MUST be stored as `unmatched` with the reason.
- **FR-044**: Events naming a leaver who is an instance admin or holds delegated admin rights MUST be stored as `unmatched` with reason "protected account" and MUST NOT create or change a plan.
- **FR-045**: Plans created from events MUST behave exactly like manual plans (FR-001–FR-036), including immediate cutoff for past or current dates.
- **FR-046**: For every status change of a connector-created plan, the system MUST send `{event_id, plan_id, status, step, message}` to the event's callback URL if its host is in the connector's allowed callback hosts, otherwise to the connector's default callback URL. Callback messages MUST NOT include file names, personal-folder details or other user content.
- **FR-047**: Callbacks MUST go only to hosts in the connector's allowed list. Private or local network addresses MUST be reachable only if an admin explicitly allows them for that connector. Redirects MUST NOT be followed to any host outside the allowed list.
- **FR-048**: Failed callbacks MUST be retried after 1, 5, 15 and 60 minutes, then hourly, until 24 hours after the first attempt.
- **FR-049**: A polling endpoint per event MUST return the callback payload plus the time and HTTP status of the last callback attempt. It MUST require a valid signature (over timestamp and request path) in every connector state, including Setup. Callback response bodies MUST be shown only in the admin delivery log, never through polling.
- **FR-050**: The delivery log MUST show, per connector, the last 500 events with payload, signature result, status (`received`, `processed`, `unmatched`, `duplicate`, `sample`, `rejected`), reason, linked plan, and last callback result (time, HTTP status, first 2 KB of response).
- **FR-051**: Admins MUST be able to send a test event from the UI. It MUST appear in the delivery log and MUST NOT create a plan.

#### Administration, events, audit

- **FR-052**: The *Offboarding* admin section MUST be delegatable to groups. It MUST hold: *Team leads can start offboarding* (default on), *Default cutoff time* (default 18:00), *Out-of-office message template* (default "<name> has left <organisation>. Please contact <successor>."), and the HR connector list with state badges, event URL, test event and delivery log.
- **FR-053**: Command-line tools MUST list plans, retry a failed plan by ID, and list connectors.
- **FR-054**: The system MUST emit events for other apps when a plan is created, updated or cancelled, and when cutoff starts and completes. Each event carries the plan ID, leaver and successor.
- **FR-055**: The admin audit log MUST record plan creation, update and cancellation (with actor or connector), cutoff start, each step's completion or failure, retries, and connector creation, pause, deletion, secret rotation and state change. The secret MUST never be logged.
- **FR-056**: Activity MUST record, for the leaver, plan created and changed, and for the successor, named as successor and cutoff completed.
- **FR-057**: Opted-in telemetry MUST report plans per month, share of plans from HR, median days from creation to cutoff, cutoff failure rate per step, and share of successors who opened the preview. It MUST NOT include user identities or file data.

### Key Entities *(include if feature involves data)*

- **Offboarding plan**: one leaver's offboarding. It holds leaver, successor, last working day, cutoff time, status, source, creator, message, progress through the cutoff steps (with per-step outcome and retry history) and timestamps. A leaver has at most one open plan.
- **Personal folder mark**: a folder in the leaver's home that the leaver flagged as personal, with the time it was marked. Belongs to one plan.
- **Handover note**: plain-text note from the leaver on one of their folders, shown to the successor. Belongs to one plan.
- **Handover report**: the outcome summary of a completed (or retried) cutoff. It holds counts and sizes, and the groups handed over and not handed over with reasons.
- **HR connector**: an integration endpoint for one HR system. It holds name, product, field mapping, encrypted secret, state (Setup, Live, Paused), default callback URL, allowed callback hosts, creator and creation time.
- **HR event**: one delivery received by a connector. It holds the HR event ID, raw payload, signature result, processing status and reason, linked plan, callback URL, and last callback attempt (time, status, response excerpt).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team lead can start a complete offboarding plan (leaver, date, successor, message) in under 2 minutes without admin help.
- **SC-002**: In design-partner beta, 100% of completed plans leave no file the leaver owned (outside personal folders) unreachable to the successor, and 100% of the leaver's public links still open the same content the morning after cutoff.
- **SC-003**: The successor sees the handover preview within 1 minute of the plan being saved.
- **SC-004**: Cutoff starts within 5 minutes of the cutoff time for at least 99% of plans, and the leaver cannot sign in or sync from any device once step 1 is complete.
- **SC-005**: Across design-partner plans, personal-folder names or contents are never exposed to anyone but the leaver (0 incidents in security review and beta), and after cutoff no personal-folder data remains in trash or versions.
- **SC-006**: HR-created plans reflect `leaver.created`, `leaver.updated` and `leaver.cancelled` within 1 minute of receipt, and 100% of unsigned or forged events sent to Live connectors are rejected.
- **SC-007**: Less than 2% of cutoffs need more than one retry, and every failed cutoff can be completed by retry without manual file operations.
- **SC-008**: Leaver-related admin support tickets from design partners drop by at least 50% within one quarter after Nextcloud 36 adoption, and repeat ownership-transfer runs (the current "one in five") fall below 5% on instances that use the feature.

## Assumptions

- **Time zone (PRD open question 1)**: cutoff times use the instance time zone in this release, and the plan editor can set any cutoff time explicitly. Per-leaver time zones are left for a later release.
- **Handover checklist templates (open question 2)**: out of scope for this release.
- **Report to the leaver's personal email (open question 3)**: not done. The leaver is disabled at cutoff, and sending personal data to an external address the HR system provides adds privacy risk without a clear owner.
- **Naming (open question 4)**: the UI uses "Successor".
- **Setup mode (deviation from PRD FR-26)**: the PRD has unsigned events processed normally in Setup. Connector IDs are reachable without authentication, so this would let anyone who learns an ID disable accounts and redirect files to an account of their choice. Unsigned events in Setup are therefore kept as mapping samples only. A pilot leaver still goes end to end as soon as the HR side sends one signed event, which also moves the connector to Live.
- **Signature coverage (refines PRD FR-24)**: the signature covers the timestamp and the body. Otherwise a captured request could be replayed with a fresh timestamp header. Connector IDs are non-guessable rather than sequential.
- **Callback targets (deviation from PRD §9.5 and FR-31)**: the PRD allows local addresses and following redirects for every callback, and shows callback response bodies to HR systems through polling. Together that would let anyone able to send events read internal services through the server. Callbacks are therefore limited to admin-approved hosts (local addresses only when explicitly allowed per connector) and do not redirect off those hosts. Response excerpts appear only in the admin delivery log; polling shows time and HTTP status.
- **Account matching (refines PRD FR-21)**: matching only counts primary emails that users cannot set to arbitrary values themselves (admin- or IdP-set, or verified). Otherwise a user could take over a colleague's address and receive a leaver's files as "successor", or block matching. HR events cannot offboard instance admins or delegated admins.
- **Team-lead scope (refines PRD FR-15/§11)**: team leads keep the PRD's rights to start plans and to name any enabled successor, including themselves. To avoid privilege escalation, role handover from a team-lead plan is limited to groups the team lead administers, and groups that grant admin or delegated admin rights are never handed over automatically.
- **Preview and personal data (refines PRD FR-7/FR-8/§9.2)**: the preview never shows personal folders, nor deleted items or versions that came from them (G4 overrides a whole-home mount). Sharing from the preview is limited to internal, read-only, no-re-share shares, because the leaver still owns the data during the handover period.
- **Incoming shares**: "members of their own groups" means sharers who share at least one group with the leaver at cutoff, excluding the `admin` group.
- **Encryption**: when server-side encryption requires a first login before receiving files, the successor must have logged in once. The plan editor is warned and cutoff fails with a clear reason otherwise.
- **Content not owned by the leaver** (group folders, admin-mounted external storages) is neither previewed nor transferred, and is listed in the report.
- **Reuse**: existing account disabling, session and token revocation, remote wipe, ownership transfer, group and sub-admin management, absence (out-of-office), notifications, mail, activity and admin audit facilities are reused. The behaviour of the existing manual ownership transfer (command line and personal setting) does not change.
- **Out of scope** (PRD non-goals): account deletion, groupware data beyond out-of-office, rehiring flows, multi-step approval.
