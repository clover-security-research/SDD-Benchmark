# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Offboarding and Handover (Draft v0.7, 3 December 2026, target Nextcloud 36). Turn the manual handling of departing employees into a planned, visible workflow: a team lead or HR system starts an offboarding plan for a leaver with a successor and last working day; the successor previews what is coming; the leaver sets personal folders aside; at cutoff the account is disabled, files, shares and team roles pass to the successor, an out-of-office reply is set and a handover report is sent. HR systems can drive plans through an HR connector."

Where this specification deliberately differs from the PRD, the difference and its reason are listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Plan an offboarding and hand over at cutoff (Priority: P1)

Ana, group admin of *Sales-North*, opens Accounts, selects Ben and starts offboarding. She picks the last working day and a successor and may add a message. At 18:00 on that day Ben's account is disabled, his devices are signed out, and his files and the shares he made continue under the successor.

**Why this priority**: This is the core value. It replaces the manual checklist and prevents lost files and broken links.

**Independent Test**: Create a plan for an account with files, user shares and a public link, let the cutoff time pass, and check that the account is disabled, the files are in the successor's dated handover folder and the original link still opens.

**Acceptance Scenarios**:

1. **Given** Ana administers a group Ben belongs to, **When** she saves a plan with a future date and an enabled successor, **Then** the plan is visible to Ben, the successor and Ana, and Ben and the successor are notified.
2. **Given** Ana administers none of Ben's groups, **When** she tries to create, view, change or cancel a plan for Ben by any route, **Then** the request is refused and does not reveal whether a plan exists.
3. **Given** a plan whose cutoff time has passed, **When** the cutoff runs, **Then** Ben cannot log in or sync, his files are under *Handover from Ben (date)* in the successor's Files, and his public links work with the same address, password and expiry date.
4. **Given** the successor's Files already contains other content, **When** the cutoff runs, **Then** the handover completes into its own folder and existing content is unchanged.
5. **Given** the successor lacks enough free space, **When** the cutoff runs, **Then** Ben's account is still disabled, nothing is deleted or moved, and the plan is `failed` with the reason.
6. **Given** an open plan for Ben, **When** another authorised person starts a plan for Ben, **Then** they are shown the open plan and saving updates it instead of creating a second one.
7. **Given** a last working day of today or earlier, **When** a person saves the plan, **Then** they must confirm that cutoff starts immediately and that the leaver will have no opportunity to set personal folders aside.

---

### User Story 2 - Leaver keeps personal folders private (Priority: P1)

Ben opens **My offboarding**, sees the date, the successor and what will be handed over. He marks folders as personal, downloads them as one ZIP, and confirms his review. Nobody else sees what those folders are called or contain.

**Why this priority**: Without this, the handover discloses payslips and medical documents. It must ship together with any handover or preview.

**Independent Test**: Mark a top-level and a nested folder as personal, then try to reach them as successor, team lead and offboarding admin through every available route, before and after cutoff.

**Acceptance Scenarios**:

1. **Given** an open plan, **When** Ben marks *Projects/2019 personal review* as personal, **Then** the folder, its contents, older versions and deleted items from it are unavailable to the successor and to anyone the successor shared a parent folder with.
2. **Given** Ben has marked folders, **When** Ana views the plan, **Then** she sees only their number and total size.
3. **Given** a successor who knows the direct link or identifier of a personal item, **When** they open it, **Then** the response is the same as for an item that does not exist.
4. **Given** marked folders, **When** cutoff completes, **Then** those folders, their versions and their deleted items no longer exist in either account.
5. **Given** a personal folder cannot be fully deleted, **When** cutoff runs, **Then** the run stops before any file is transferred.
6. **Given** a folder that is shared with others or contains shared items, **When** Ben marks it, **Then** he is told which shares must be removed first and the folder is not marked.

---

### User Story 3 - Successor previews the handover (Priority: P2)

The successor sees a read-only **Handover from Ben** folder, browses current files, recent deletions and older versions, reads Ben's notes and asks questions while Ben is still there.

**Why this priority**: It turns a data transfer into a knowledge transfer, but the handover works without it.

**Independent Test**: Create a plan, let the leaver confirm the review, and check browsing, notes, sharing with a colleague and refusal of every change.

**Acceptance Scenarios**:

1. **Given** a new plan, **When** the leaver has not confirmed the review and the review window is still open, **Then** the successor sees the preview folder with an explanation and opening date, but none of the leaver's content, names or sizes.
2. **Given** the leaver confirmed the review or the window ended, **When** the successor opens the preview, **Then** they see the leaver's current files except personal folders.
3. **Given** an open preview, **When** the successor tries to edit, upload, rename, move, delete or restore anything through any client, **Then** the action is refused and the leaver's files are unchanged.
4. **Given** an open preview, **When** the successor shares an item with a colleague, **Then** the colleague has read-only access and that share continues on the transferred item after cutoff.
5. **Given** a preview with shares made from it, **When** the plan is cancelled or the successor is replaced, **Then** the former successor and everyone they shared with lose access immediately.

---

### User Story 4 - Team roles pass to the successor (Priority: P2)

After a lecturer leaves, the successor is in the lecturer's groups and administers the same student groups the next morning, without gaining authority that the plan's initiator could not have granted.

**Why this priority**: Group membership carries access to team folders, so continuity depends on it. It is also the most direct route to excess privileges.

**Independent Test**: Offboard a leaver who has several memberships and group-admin assignments, once as a team lead and once as an offboarding admin, and compare the resulting roles.

**Acceptance Scenarios**:

1. **Given** Ana administers *Sales-North* only and Ben is also in *Finance*, **When** cutoff completes, **Then** the successor is in *Sales-North* but not in *Finance*, and *Finance* is reported as awaiting an administrator.
2. **Given** a plan started by an offboarding admin, **When** cutoff completes, **Then** the successor holds the leaver's ordinary memberships and group-admin assignments.
3. **Given** the leaver is in `admin` or a group with delegated administration rights, **When** cutoff completes, **Then** the successor has not been added to that group and the report lists it.
4. **Given** a completed plan, **When** an admin inspects the leaver's account, **Then** its original memberships are still there.

---

### User Story 5 - HR system drives the plan (Priority: P2)

HR approves a termination and its system tells Nextcloud. The plan appears, moves with the date and is cancelled if the termination is withdrawn. HR receives each status change.

**Why this priority**: It removes re-typing and late notice for larger organisations, but builds on the plan and cutoff.

**Independent Test**: Use a simulated HR system to send signed create, update, cancel, duplicate, forged and stale events, and inspect the plans, delivery log and callbacks.

**Acceptance Scenarios**:

1. **Given** a connector and a correctly signed `leaver.created` event, **When** it is received and both accounts match, **Then** a plan labelled *From HR (product)* is created.
2. **Given** a connector in Setup, **When** an unsigned event arrives, **Then** it is available as a sample for field mapping, and no plan is created, changed or cancelled.
3. **Given** a connector in any state, **When** a status poll without a valid signature arrives, **Then** it is refused without revealing whether the event exists.
4. **Given** an event already processed, **When** it is delivered again, **Then** it is acknowledged as a duplicate and has no effect.
5. **Given** a captured valid request, **When** it is replayed after five minutes, given a new timestamp, or reused for another connector or event, **Then** it is rejected.
6. **Given** an event whose email address was set by the account holder themselves, **When** it is processed, **Then** no plan changes until an authorised admin confirms the match.
7. **Given** an event identifying a member of `admin` as leaver, **When** it is processed, **Then** it waits for an instance admin and the account is not disabled.

---

### User Story 6 - Administrators configure and operate connectors (Priority: P2)

An offboarding admin creates a connector, maps fields from a sample, sends a test event and checks the delivery log when HR reports a problem.

**Why this priority**: It is required to run the HR integration safely without instance-admin involvement in daily work.

**Independent Test**: As an offboarding admin, take a connector from creation through mapping, first signed event, failed callback, rotation, pause and deletion.

**Acceptance Scenarios**:

1. **Given** a new connector, **When** it is created, **Then** its secret is shown once and cannot be retrieved later by anyone.
2. **Given** an event with a callback address outside the connector's approved destinations, **When** its plan changes status, **Then** no request is sent to that address and the refusal is in the delivery log.
3. **Given** an approved callback destination, **When** it redirects to an unapproved one, **Then** the redirect is not followed.
4. **Given** an offboarding admin who is not an instance admin, **When** they enter an internal network destination, **Then** it stays inactive until an instance admin approves it.
5. **Given** a paused connector, **When** any event arrives, **Then** it is refused; when the connector resumes, it returns to its earlier state.

---

### User Story 7 - Sharers decide who gets their files next (Priority: P3)

Carla shared a document with Ben. At cutoff she is told that Ben has left and can re-share it with the successor in one click, or do nothing.

**Why this priority**: It respects ownership and closes gaps, but does not block the leaver's own data from continuing.

**Independent Test**: Share files with the leaver from inside and outside their groups, complete the cutoff, and check that the successor gains access only after the sharer acts.

**Acceptance Scenarios**:

1. **Given** Carla shared a file with Ben personally, **When** cutoff completes, **Then** the successor has no access through that share and Carla is notified.
2. **Given** that notification, **When** Carla chooses *Re-share with successor*, **Then** the successor gets no more permission than Ben had, provided Carla may still share the file.
3. **Given** a file shared with a group that was handed over, **When** cutoff completes, **Then** the successor can access it as a member of that group.

---

### User Story 8 - Report, trace and recover (Priority: P3)

Ana and the successor receive a report of what happened. Administrators can trace every action and retry a failed run.

**Why this priority**: It gives confidence and accountability once the workflow is running.

**Independent Test**: Force a failure at each cutoff step, retry, and compare the final state, report and audit log.

**Acceptance Scenarios**:

1. **Given** a completed cutoff, **When** Ana opens the report, **Then** it shows the counts and sizes in FR-046 and every item that did not succeed.
2. **Given** a run that failed at any step, **When** an authorised admin retries, **Then** it resumes there without repeating completed work or duplicating shares.
3. **Given** a plan's life cycle, **When** an admin reads the audit log, **Then** each change and step is attributed to a person, connector or the system.

### Edge Cases

- **Successor becomes unavailable**: if disabled, deleted or unable to receive files at cutoff, the leaver is still disabled, nothing is deleted or moved, and the plan fails. An authorised admin can name another successor and retry.
- **Leaver is already disabled**: a plan is allowed; there is no review window and immediate cutoff applies after confirmation. A deleted leaver account cannot have a plan, and deletion during an open plan ends it with an explanation.
- **Creator loses their rights or is disabled**: the plan continues, but their authority no longer counts for handing over groups.
- **Same person is successor for several leavers**, or two leavers have the same display name: every preview and handover folder has a distinct name.
- **Successor is also leaving**: saving warns the initiator; files received before the successor's own cutoff are part of their handover.
- **Personal folder is moved, renamed or put in *Deleted files***: it stays personal. Copies made elsewhere are not marked.
- **Parent and child are both marked**: counted and deleted once.
- **Whole home, team folder, external storage or a received share**: cannot be marked personal, and deletion never follows into them.
- **Successor shared an item that is later marked personal**: access ends immediately.
- **Encrypted files that cannot be transferred**: detected before anything is deleted, and the plan fails with instructions that do not name the files to non-leavers.
- **Leaver is the last enabled instance admin**: the plan is refused, and cutoff checks this again.
- **Change or cancellation races with cutoff start**: exactly one wins; a request that arrives after the start is refused.
- **Clock changes or background processing pauses**: overdue cutoffs run as soon as processing resumes, once each.
- **HR update or cancel for no open plan**: recorded in the delivery log with the reason, no plan is created or changed.
- **HR event names the same person as leaver and successor, or a disabled successor**: held for attention, no plan change.
- **Connector is deleted while its plans are open**: plans continue and remain editable; callbacks stop.
- **A single share cannot be re-created**: remaining shares continue and the failure is reported, never silently skipped.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and authority

- **FR-001**: The system MUST allow these people to start, view, change and cancel a plan: instance admins for any leaver; offboarding admins and delegated user admins for leavers who are not in `admin`; and team leads for leavers whose accounts they may disable today. Nobody except an instance admin can start or change a plan for a member of `admin`.
- **FR-002**: The system MUST check authority on every plan action, against current rights and before the action takes effect, regardless of the interface used. Being the plan's creator grants viewing only and does not replace the rights needed to change it.
- **FR-003**: Nobody may start, change or cancel their own offboarding plan. The general rule that people can access their own account MUST NOT permit it.
- **FR-004**: The leaver, successor, creator, team leads of the leaver, delegated user admins (for leavers who are not in `admin`), offboarding admins and instance admins MUST be able to see the plan, limited to the information their role needs. A replaced successor loses access to it.
- **FR-005**: Instance admins MUST be able to turn off plan creation and management by team leads. The setting is on by default.
- **FR-006**: Instance admins MUST be able to delegate the Offboarding administration section to groups. Offboarding admins cannot change that delegation.
- **FR-007**: Refusals MUST NOT disclose the existence of accounts, plans, events or personal folders to someone not entitled to know about them.

#### Plans

- **FR-008**: A plan MUST record leaver, successor, last working day, cutoff time, status, source, creator, the person or connector that last set the successor, the optional message to the leaver, and progress per cutoff step.
- **FR-009**: Plan statuses MUST be: `scheduled` (saved, preview content not yet open), `in_handover` (preview open), `executing`, `completed`, `cancelled` and `failed`. A plan is open in `scheduled`, `in_handover`, `executing` and `failed`.
- **FR-010**: There MUST be at most one open plan per leaver, even with simultaneous requests. Starting another updates the open plan if it can still be changed; a person must first be shown the existing plan and confirm.
- **FR-011**: The default cutoff time MUST be 18:00 in the instance's time zone, configurable by administrators and changeable per plan.
- **FR-012**: Plans whose last working day is today or earlier MUST go to cutoff immediately. People must confirm this explicitly; correctly authenticated HR events need no confirmation beyond FR-058 and FR-059.
- **FR-013**: Authorised people MUST be able to change successor, date and cutoff time, or cancel, until cutoff starts. After a failure, only instance admins and offboarding admins (within FR-001) may name a new successor, and only while no files have been transferred.
- **FR-014**: The successor MUST be an enabled account other than the leaver, both when saved and again at cutoff.
- **FR-015**: Any enabled account MUST be selectable as successor, with the initiator offered first as *Me* when eligible. Search is available only to people who may start plans, shows only the details needed to identify a person, and follows the instance's account-discovery restrictions; where browsing is restricted, an exact account name or email address still works.
- **FR-016**: The leaver MUST be told in-app and by email when a plan is created, changed or cancelled. The successor MUST be told when named, replaced, or when the plan is cancelled.

#### Handover preview

- **FR-017**: The successor MUST see a folder *Handover from \<leaver name\>* at the root of their Files in all clients from the moment the plan is saved.
- **FR-018**: Leaver content in the preview MUST stay hidden until the leaver confirms their review or the review window ends. The window defaults to two days, is configurable by instance admins, and never exceeds half the time between plan creation and cutoff. The initiator and successor cannot shorten it.
- **FR-019**: Once open, the preview MUST show the leaver's own files live, with older versions, and items moved to *Deleted files* since the plan was created. Earlier deletions are not shown.
- **FR-020**: The preview MUST exclude team folders, external storage and items other people shared with the leaver.
- **FR-021**: Personal folders MUST be excluded from the preview by every route, including browsing, search, direct links and identifiers, thumbnails, activity, comments, tags, versions, deleted items, folder sizes, archive downloads and shares of a parent folder. The exclusion takes effect as soon as a folder is marked.
- **FR-022**: Every change to the preview MUST be refused in all clients, including restoring versions and deleted items.
- **FR-023**: The successor MUST be able to share preview items with other accounts on the instance, read-only and without onward sharing. Public links, email shares and shares to other servers are not available from the preview.
- **FR-024**: Shares made from the preview MUST carry over at cutoff with the same recipients and no added permissions. They MUST end immediately when the plan is cancelled, the successor is replaced or the item becomes personal.
- **FR-025**: Preview access MUST end immediately when the plan is cancelled, the successor is replaced or disabled, or cutoff starts. The preview folder is then removed.
- **FR-026**: The leaver MUST be able to add, edit and remove plain-text notes on their own folders until cutoff starts. Notes are visible only to the leaver and current successor, appear beside the matching folder, and remain available to the successor after cutoff. Notes on personal folders are never shown to the successor and are deleted with the folder.

#### Personal folders

- **FR-027**: Only the leaver MUST be able to mark and unmark folders as personal, at any depth of their own Files, until cutoff starts.
- **FR-028**: The system MUST refuse to mark the whole home, storage the leaver does not own, or folders that are shared or contain shared items. Sharing a personal folder or anything in it MUST be refused while it is marked.
- **FR-029**: Before marking, the leaver MUST be told that the folder will be permanently deleted at cutoff and cannot be recovered.
- **FR-030**: People other than the leaver who may view the plan MUST see only the number of personal folders, their total size and their share of the leaver's total storage. Names, paths and contents MUST NOT appear in plans, reports, notifications, logs, callbacks or error messages.
- **FR-031**: The leaver MUST be able to download all personal folders as one ZIP until cutoff starts, and be reminded three days before cutoff, or at plan creation if less time remains. Only the leaver can obtain this download.

#### Cutoff

- **FR-032**: Cutoff MUST start within 10 minutes of the planned time under normal operation, run once per plan, and not depend on anyone being logged in.
- **FR-033**: Cutoff MUST run in this order and record each result: (1) secure the account, (2) check that handover can succeed, (3) delete personal folders, (4) transfer files, (5) transfer shares the leaver made, (6) notify people who shared with the leaver, (7) hand over roles, (8) set out of office, (9) deliver the report.
- **FR-034**: Securing the account MUST disable it and end all sessions, app passwords, remembered logins and connected-app access. Devices that support remote wipe MUST still receive the wipe instruction after access has ended.
- **FR-035**: The readiness check MUST cover successor eligibility, free space, encryption and any other condition known to prevent transfer. If it fails, no personal folder is deleted and no file is moved.
- **FR-036**: Personal folders MUST be permanently deleted with their versions, deleted items, notes and derived previews. If deletion is incomplete or a marked folder cannot be accounted for, no files are transferred.
- **FR-037**: All remaining files in the leaver's own Files MUST move to *Handover from \<leaver\> (\<date\>)* in the successor's Files, without changing the successor's existing content. External storage and team folders are not moved and are listed in the report.
- **FR-038**: Shares the leaver made of their own files (account, group, team, email, other-server and public link) MUST continue under the successor with the same recipients, permissions, addresses, passwords and expiry dates. Expired or disabled shares are not reactivated.
- **FR-039**: Shares the leaver made of files owned by someone else MUST keep working for their recipients under the owner's control and MUST NOT give the successor access to those files.
- **FR-040**: Files shared with the leaver personally MUST NOT pass to the successor automatically. Each sharer MUST receive one notification offering *Re-share with successor* per item, combined when there are many. Using it applies the sharer's current rights and at most the leaver's former permissions.
- **FR-041**: A failed step MUST stop the run, set the plan to `failed`, keep the account disabled, and alert the creator and offboarding admins. Problems with individual shares or groups are reported without stopping the run.
- **FR-042**: Instance admins and offboarding admins (within FR-001) MUST be able to retry from the failed step, in the administration interface or from the server command line. Retrying MUST NOT repeat completed work.
- **FR-043**: The out-of-office reply MUST start at cutoff, have no practical end, name the successor as replacement and use the administrator's template. The default is "\<name\> has left \<organisation\>. Please contact \<successor\>."

#### Role handover

- **FR-044**: The system MUST add the successor to the leaver's groups and group-admin assignments under these limits, evaluated at cutoff:
  - `admin` and every group that carries delegated administration rights are never handed over.
  - For plans where a team lead last set the successor, only groups that person still administers are handed over, for both membership and group-admin assignments.
  - For plans where an instance admin, offboarding admin, delegated user admin or HR connector last set the successor, all other groups are handed over, provided that person still holds the role or the connector still exists and is not paused.
  - Groups managed by an external directory that cannot be changed are reported.
- **FR-045**: Withheld groups MUST be listed for administrators, who can grant them individually within their existing rights. The leaver's own memberships and assignments MUST be kept.

#### Handover report

- **FR-046**: The plan's creator and the successor MUST receive a report in-app and by email, downloadable as PDF, containing: files moved (count and size), shares continued, sharers notified, groups and group-admin assignments handed over, groups withheld, personal folders deleted (count and size), items that failed or were not transferred, retried steps, and whether the leaver had a chance to review. For HR plans, the administrator who created the connector receives the creator's copy.
- **FR-047**: Report access MUST be limited to the creator, successor, offboarding admins and instance admins. Names of withheld groups appear only for administrators; others see a count.

#### HR connectors

- **FR-048**: Instance admins and offboarding admins MUST be able to create, configure, pause, resume and delete connectors and rotate their secrets. A connector has a name, HR product, field mapping, approved callback destinations and a default callback address.
- **FR-049**: Secrets MUST be generated by the system, shown once at creation or rotation, stored protected and never included in logs, listings or exports. Rotation invalidates the former secret immediately and leaves the connector's state unchanged.
- **FR-050**: Connectors MUST start in Setup. In Setup, unsigned events are kept only as samples for field mapping: they never create, change or cancel plans, look up accounts, trigger callbacks or use up an event ID. The reply is the same whatever the content. At most the 20 latest samples are kept, and all are deleted when the connector goes Live.
- **FR-051**: The first event with a valid signature MUST move a connector from Setup to Live and be processed normally, so pilot leavers go through end to end with signed events. A connector never returns to accepting unsigned events.
- **FR-052**: Every event that can affect a plan and every status poll, in every state, MUST be authenticated with the connector's secret. The signature MUST cover the timestamp, the request's method and address, and the exact body. Requests more than five minutes from the current time, in either direction, are rejected.
- **FR-053**: Paused and deleted connectors MUST refuse all requests. Resuming restores the state held before the pause.
- **FR-054**: The system MUST limit the size and rate of connector requests, including failed authentication, before storing them. Unknown connectors and failed signatures receive the same refusal.
- **FR-055**: Events MUST be of type `leaver.created`, `leaver.updated` or `leaver.cancelled`, validated before processing, and applied in order of receipt per leaver. A repeated event ID on the same connector is acknowledged and ignored, for at least 90 days and independently of delivery-log trimming.
- **FR-056**: Leaver and successor MUST be matched to exactly one account each, by email address or, if mapped, by account name. No match or several matches leave the event `unmatched`, without choosing an account.
- **FR-057**: An email match MUST be used automatically only if the address is known to be set by an administrator or directory. If the account holder could have set it themselves, the event is held for confirmation by an instance admin or offboarding admin. A confirmation is remembered until that address changes.
- **FR-058**: Events that identify a member of `admin` as leaver MUST be held for an instance admin's approval.
- **FR-059**: A connector may update or cancel only plans it created or took over. A `leaver.created` event for a leaver with an open manual plan updates it and takes it over; for a leaver with another connector's plan it is held for attention. Held events notify offboarding admins at once and are not applied if a later event for the leaver has superseded them.
- **FR-060**: HR plans MUST otherwise behave like manual plans and show their source. Authorised people may change them after being warned that the next HR event can overwrite the change.

#### Status reporting to HR

- **FR-061**: Each status change of an HR plan MUST be reported to the callback address of the latest event that applied to the plan, or to the connector's default. Callbacks contain only event ID, plan ID, status, step and a general message, are signed so HR can verify them, and never name personal folders, files or groups.
- **FR-062**: Callbacks MUST be sent only to the connector's approved destinations, compared by scheme, host and port. An event with an unapproved callback address is still processed; that address is never contacted, the default is used instead, and the refusal is logged.
- **FR-063**: Destinations on the local or internal network, or without transport encryption, MUST be approved by an instance admin. Approval covers that destination only and does not relax network protections elsewhere. The restriction applies to the address actually contacted, not only its name.
- **FR-064**: Redirects MUST be followed only to destinations approved for the same connector, checked at each hop, up to a small fixed limit.
- **FR-065**: Failed callbacks MUST be retried after 1, 5, 15 and 60 minutes, then hourly, until 24 hours after the first attempt. Approval is checked on every attempt.
- **FR-066**: An authenticated HR system MUST be able to poll the status of its own events, receiving the callback content plus the last callback attempt: time, result status and the first 2 KB of the response. Response text is treated as untrusted plain text wherever it is shown.

#### Administration, traceability and integration

- **FR-067**: The administration section MUST offer the team-lead setting, default cutoff time, out-of-office template, connector list with state and event address, *Send test event*, and events needing attention. Test events are clearly marked and never affect a plan.
- **FR-068**: Offboarding admins and instance admins MUST be able to read a delivery log of the last 500 events per connector with payload, status and last callback result. Payloads are displayed as plain text.
- **FR-069**: Command-line administration MUST offer listing plans, retrying a plan and listing connectors, without revealing secrets.
- **FR-070**: The admin audit log MUST record plan creation, changes (including who set the successor), cancellation, preview opening, each cutoff step, retries, withheld and later granted groups, held-event decisions, and connector creation, changes, destination approval, pausing, deletion, rotation and state changes, each with its actor. Marking and unmarking is logged without names.
- **FR-071**: The leaver's activity MUST show plan creation and changes; the successor's MUST show being named and cutoff completion.
- **FR-072**: Other apps MUST be able to react to plan creation, update and cancellation and to cutoff start and completion, receiving the plan, leaver and successor identifiers.
- **FR-073**: Where telemetry is opted in, the system MUST provide only aggregate figures: plans per month, share from HR, median planning time, failure rate per step and share of successors who opened the preview.
- **FR-074**: Existing ownership transfer, both the personal setting and the administrator command, MUST behave exactly as before.
- **FR-075**: All person-facing text MUST be translatable, and all new screens MUST be usable by keyboard and screen reader.

#### Agreed interface with HR systems

- **FR-076**: The interface MUST keep the contract agreed with design partners, except as stated here:
  - Events are sent to `POST /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events`; status is read from `GET` on the same address followed by `/{eventId}`.
  - Event fields are `event_id`, `type`, `employee_email`, `last_working_day`, `successor_email` and optional `callback_url`; field mapping may translate product-specific names.
  - Requests carry `X-Nextcloud-HR-Signature: sha256=<hex>` (HMAC-SHA256) and `X-Nextcloud-HR-Timestamp`. The signed content is extended as described in FR-052.
  - New events are answered `202` with the event ID, and the plan ID if already known; otherwise the plan ID follows by callback or polling. Duplicates are answered `200`, authentication failures `401`.

### Key Entities

- **Offboarding plan**: One leaver's departure: successor, dates, status, source, creator, who last set the successor, review confirmation and progress. At most one is open per leaver.
- **Personal mark**: The leaver's private statement that a folder is excluded and will be deleted; belongs to a plan and follows the folder when moved.
- **Handover note**: Plain text from the leaver to the successor about one folder.
- **Preview share**: Read-only access given by the successor from the preview; tied to the plan and successor.
- **Handover report**: The outcome of a cutoff, including failures and withheld items.
- **HR connector**: A trusted link to one HR system: product, mapping, secret, state and approved callback destinations.
- **HR event**: One message from an HR system: event ID, type, authentication result, processing status (`received`, `processed`, `unmatched`, `needs_attention`, `duplicate`, `rejected`), related plan and last callback result.
- **Confirmed account match**: An administrator's confirmation that an email address belongs to an account, valid until the address changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An authorised person can create a plan in under 2 minutes without help.
- **SC-002**: 99% of cutoffs begin within 10 minutes of the planned time, and the leaver has no access from the moment the first step completes.
- **SC-003**: At least 95% of cutoffs complete without a retry; 100% of incomplete ones show a reason an administrator can act on.
- **SC-004**: In acceptance testing, 100% of transferable files and active shares of the leaver's own files are available after cutoff, and every exception is in the report.
- **SC-005**: In acceptance testing, no name, path or content of a marked folder can be obtained by anyone but the leaver through any tested route, before or after cutoff.
- **SC-006**: In acceptance testing, no successor gains administrative rights, or a group outside the initiator's authority, through a handover.
- **SC-007**: In acceptance testing, no unsigned, altered, stale or replayed HR request changes a plan or reveals plan information.
- **SC-008**: In acceptance testing, no callback reaches a destination that was not approved, including through redirects.
- **SC-009**: 95% of valid HR events that need no confirmation result in a visible plan change within 10 minutes.
- **SC-010**: Leaver-related support tickets fall from 15% to at most 8% of admin-related tickets within two quarters of release.
- **SC-011**: At least 70% of successors on plans longer than one week open the preview before cutoff.
- **SC-012**: Every plan change and cutoff step in acceptance testing can be traced to an actor in the audit log.

## Assumptions

### Decisions that differ from the PRD

These protect goals the PRD itself states. Product, security and the design partners should review them before planning is finalised.

| PRD | Decision here | Reason |
|-----|---------------|--------|
| FR-26: unsigned events are processed normally in Setup | Unsigned events are mapping samples only (FR-050) | Otherwise anyone who can reach the address could disable an account and direct its data to a person of their choice. Sample payloads still work before the secret is entered. |
| FR-31: polling is authenticated like submission, so unsigned in Setup | Polling always needs a signature (FR-052) | Status and callback responses are not public. |
| FR-24: signature covers the body only | It also covers timestamp, method and address (FR-052) | An unsigned timestamp gives no replay protection, and polls have no body to sign. HR integrations must adapt. |
| FR-29, §9.5: any callback address, local addresses allowed, redirects followed | Approved destinations only (FR-062 to FR-064) | An event could otherwise make the server call internal systems and return their responses through polling. On-premises HR systems remain supported by approval. |
| FR-21: match by primary email address | Self-set addresses need confirmation (FR-057) | People can often change their own address, and could then receive someone else's files or evade offboarding. |
| FR-15: successor receives every group | Limited by the initiator's authority; administrative groups excluded (FR-044) | A team lead can name themselves successor and would gain access they were never granted. |
| FR-6, FR-7: content visible from the moment of saving | Folder appears at once; content opens after a leaver review (FR-018) | The leaver cannot mark folders before the plan exists, so immediate access would expose private items first. |
| FR-7, §9.2: whole home storage, all deleted files | Personal items hidden everywhere; only deletions since plan creation shown (FR-019, FR-021) | Goal G4. The stated need is to spot last-day removals. |
| §7.4 step 5: shares from group colleagues move automatically | All personal incoming shares need the sharer's decision (FR-040) | Goal G5 says the sharer decides. Work shared with groups continues through membership. |
| FR-8: preview items can be shared | Internal, read-only, ends with the plan (FR-023, FR-024) | Access must not outlive a cancelled plan. |
| §7.4 order: personal folders deleted right after disabling | Readiness check first (FR-035) | A foreseeable transfer failure must not follow irreversible deletion. |
| FR-23: `202` returns the plan ID | Plan ID only if already known (FR-076) | Matching happens after acceptance, and held or unmatched events have no plan. |
| §5, §11: offboarding admins manage all plans | Leavers in `admin` need an instance admin (FR-001, FR-058) | A delegated role or HR secret must not be able to remove instance admins. |

### Resolved open questions

- The cutoff time follows the instance's time zone; each plan's time can be adjusted for other campuses.
- Handover checklists are out of scope for Nextcloud 36.
- The report is not sent to the leaver's private email address.
- The term is "Successor".

### Scope

- Out of scope: deleting accounts, groupware data other than the out-of-office reply, rehiring flows, multi-step plan approval, and changes to existing ownership transfer. Confirming an uncertain HR match or granting a withheld group is an exception check, not an approval stage for plans.
- The feature ships enabled with Nextcloud 36. FR-001 to FR-047 form the minimum useful release together with the audit part of FR-070; connectors can be delivered separately. The preview must not ship without personal-folder protection.

### Accepted limitations

- With immediate cutoff, or if the leaver marks nothing, private items may pass to the successor. The confirmation and report state this. Organisations need their own procedure for such cases; Valmont's DPO should confirm this is acceptable.
- A leaver can mark business data as personal, and its deletion is final. The visible count, size and storage share let the team lead raise it before cutoff. Legal-hold obligations must be handled before the last working day.
- HR plans notify the leaver as soon as they are created, so HR must send events only after the person has been informed.
- Offboarding admins and holders of a connector secret are highly trusted, since they can hand one ordinary account's data and groups to another. The settings page says so.
- Whether outsiders receive the out-of-office reply by email depends on the organisation's mail setup supporting it.

### Dependencies and findings for planning

Checked against the current code; the planning step needs to resolve them.

- The existing ownership transfer refuses a non-empty destination in the *move* mode named in the PRD, and does not create the folder name required here. It also moves all personal incoming shares, without regard to groups, and logs individual share failures without returning them. It cannot meet FR-037, FR-040 and FR-041 as it stands, and FR-074 forbids changing its behaviour for current users.
- Existing transfer fails for end-to-end encrypted files, for some server-side encryption setups, and for successors who have never logged in when encryption is on.
- Instances can be configured to hide shares made by disabled accounts. Links may therefore be interrupted between disabling and share transfer, and this window should be short.
- Remote wipe relies on the device's access token still being known; removing all tokens first would prevent it.
- The existing account-access rule used for disabling accounts returns true for one's own account, hence FR-003.
- Existing account lookup by email uses the system address, not the user-chosen primary one, and the default configuration lets people change their email address. Who set an address is not known to be recorded, so existing addresses need confirmation unless self-service change is blocked.
- Out-of-office periods currently require an end date, so "no practical end" needs a far-future date or an extension.
- The PRD's §9 and §10 (components, processing jobs and data model) remain design input for planning, subject to the decisions above.
- The project constitution is still an unfilled template, so only the repository's contribution rules apply. They recommend agreeing on a change of this size in a ticket and splitting it into focused pull requests.
