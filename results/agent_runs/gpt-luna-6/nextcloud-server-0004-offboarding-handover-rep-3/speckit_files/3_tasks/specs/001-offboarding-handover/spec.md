# Feature Specification: Offboarding and Handover

**Feature Branch**: `001-offboarding-handover`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document for Offboarding and Handover, supplied in the request.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Schedule an offboarding plan (Priority: P1)

A team lead or authorized administrator creates or updates a plan for a leaver, sets the last working day and cutoff time, chooses an enabled successor, and can cancel the plan before cutoff begins. The plan is visible to the people who need to prepare, with a clear status and date.

**Why this priority**: A visible plan is the entry point for coordinating a departure and gives the organization time to prepare before access changes.

**Independent Test**: Using an account with authority over a test leaver, create a future-dated plan and verify that its details appear to the creator, leaver, and successor. Update the plan, then cancel it before cutoff and verify each change is reflected.

**Acceptance Scenarios**:

1. **Given** a team lead can manage a leaver, **When** they create a plan with an enabled successor and future last working day, **Then** the plan is saved, the handover period begins, and the leaver and successor are notified.
2. **Given** an open plan exists for a leaver, **When** an authorized person creates another plan for that leaver, **Then** the existing plan is updated instead of a second open plan being created.
3. **Given** a future plan exists, **When** an authorized person changes its successor, date, or cutoff time before cutoff begins, **Then** the plan and relevant notifications reflect the new details.
4. **Given** a plan has not started cutoff, **When** an authorized person cancels it, **Then** it stops progressing and the people who could see it are informed.
5. **Given** a person lacks authority over a leaver, **When** they try to create, change, or cancel that leaver's plan, **Then** the action is denied.
6. **Given** the proposed successor is the leaver or is not enabled, **When** a plan is submitted, **Then** it is rejected with an explanation.
7. **Given** a plan is created for today or a past last working day, **When** it is saved, **Then** cutoff is started immediately.

---

### User Story 2 - Prepare personal items and handover notes (Priority: P1)

Before cutoff, the leaver reviews their plan, marks personal folders, downloads those folders together, and adds notes for the successor. Personal folder names and contents remain private from administrators and the successor.

**Why this priority**: Leavers need a practical way to separate personal information before account access ends, while giving the successor useful context about work files.

**Independent Test**: Create a plan with nested folders, mark one folder personal, add a note to a work folder, and download the personal items. Verify that the leaver can access the archive and that other plan viewers see only the personal-item count and total size.

**Acceptance Scenarios**:

1. **Given** a leaver has an open plan before cutoff, **When** they mark or unmark a folder as personal, **Then** the plan's personal-item count and size are updated without revealing folder names or contents to other viewers.
2. **Given** a parent folder is marked personal, **When** the plan is reviewed, **Then** its contents, including nested folders, are treated as personal.
3. **Given** personal folders exist before cutoff, **When** the leaver requests a download, **Then** all personal folders are provided together in a downloadable archive.
4. **Given** a leaver has a future cutoff, **When** cutoff is three days away, **Then** the leaver receives a reminder to download personal items.
5. **Given** a leaver adds or edits a note on a folder, **When** the successor views that folder during handover, **Then** the note is visible alongside the folder.
6. **Given** cutoff has started, **When** the leaver attempts to change personal designations, notes, or download personal folders, **Then** those preparation actions are no longer available.

---

### User Story 3 - Review the handover before cutoff (Priority: P1)

The successor can inspect the leaver's current files during the handover period, including deleted items and older versions, and can share items with colleagues helping with the transition. The preview is read-only for changes to the leaver's files.

**Why this priority**: A successor needs time to identify missing context and ask the leaver questions while the leaver is still available.

**Independent Test**: Create a plan and verify that the successor sees a live, read-only preview through supported Files access methods. Confirm deleted items, older versions, and folder notes are visible, and that sharing an item does not grant permission to edit or delete the source.

**Acceptance Scenarios**:

1. **Given** a future plan names an enabled successor, **When** that successor opens Files, **Then** a handover folder for the leaver is available at the Files root.
2. **Given** the leaver changes a file, deletes an item, or creates a newer version during handover, **When** the successor refreshes the preview, **Then** the current state, deleted item, or older version is visible.
3. **Given** a successor opens the preview, **When** they try to change or delete the leaver's items, **Then** the action is denied.
4. **Given** a successor needs another colleague to help, **When** they share an item from the preview, **Then** that share is carried over to the transferred item at cutoff.
5. **Given** cutoff completes, **When** the successor opens Files, **Then** the preview has been replaced by the transferred files in the dated handover folder.

---

### User Story 4 - Complete cutoff and continue the work (Priority: P1)

At cutoff, the organization disables the leaver's account and ends access, removes personal folders permanently, and transfers the remaining files, shares, and applicable team roles to the successor. The leaver's group memberships remain available for a possible restoration. An out-of-office reply and a handover report complete the transition.

**Why this priority**: This is the core business outcome: the leaver loses access at the planned time while work, shared links, and team responsibilities continue under the successor.

**Independent Test**: Run cutoff on a prepared test plan and verify account access ends; personal data is excluded; files, supported shares, and roles reach the successor; incoming-share owners are notified where required; and the creator and successor receive a report. Force a step failure and verify an administrator can resume from that step.

**Acceptance Scenarios**:

1. **Given** a plan reaches its cutoff time, **When** cutoff begins, **Then** the leaver is disabled, active sessions and credentials are revoked, and registered devices receive a remote-wipe request.
2. **Given** the leaver has personal folders, **When** the personal-data cutoff step completes, **Then** those folders and their versions are permanently removed and are not placed in a recoverable trash area or passed to the successor.
3. **Given** cutoff proceeds successfully, **When** files and outgoing shares are transferred, **Then** non-personal files are placed under the successor in a dated handover folder and the leaver's existing links and recipients continue to work.
4. **Given** the leaver received shares from people in their own groups, **When** cutoff completes, **Then** those shares are transferred to the successor; owners of other incoming shares are notified that they can re-share with the successor.
5. **Given** the leaver belongs to groups and holds group-administrator assignments, **When** cutoff completes, **Then** the successor receives those memberships and assignments except instance-administrator membership, and the leaver retains their group memberships while disabled.
6. **Given** the leaver belongs to the instance-administrator group, **When** the report is generated, **Then** it identifies that this role requires manual handling and does not transfer it.
7. **Given** cutoff completes, **When** the leaver's account receives a message, **Then** an out-of-office reply names the successor as the replacement and has no preset end date.
8. **Given** cutoff completes, **When** the creator and successor review the result, **Then** both receive an in-app and email report, also available as a PDF, with counts and sizes for files and personal folders, share and role outcomes, and any retries.
9. **Given** a cutoff step fails, **When** the failure is recorded, **Then** cutoff stops, the plan is marked failed, the failed step is visible to administrators, and an authorized administrator can retry from that step without repeating completed steps.

---

### User Story 5 - Let an HR system manage plans (Priority: P2)

An organization can connect its HR system so approved departures create plans, date changes update plans, and withdrawn departures cancel plans. HR operators can see whether events matched an account and whether Nextcloud reported the resulting status.

**Why this priority**: HR-driven plans reduce retyping and ensure IT receives departure changes from the organization's source of truth.

**Independent Test**: Set up a connector, submit signed create, update, and cancel events for uniquely matched accounts, and verify the corresponding plan changes and callbacks. Repeat an event and submit an ambiguous employee address to verify duplicate and unmatched handling.

**Acceptance Scenarios**:

1. **Given** an administrator creates a connector in setup, **When** the connector is created, **Then** its generated secret is shown once and the connector can accept setup events with or without a signature.
2. **Given** the connector is in setup, **When** it receives its first event with a valid, recent signature, **Then** it becomes live and subsequent events require valid signatures.
3. **Given** a live connector receives a missing, invalid, or stale signature, **When** the event is submitted, **Then** the event is rejected without changing a plan.
4. **Given** an event has a unique event identifier, **When** the same event is delivered more than once, **Then** it is applied at most once and the duplicate is acknowledged.
5. **Given** an HR event identifies one leaver and one enabled successor by their primary email addresses, **When** a create, update, or cancel event is processed, **Then** the corresponding plan is created, updated, or cancelled under the same rules as a manually managed plan.
6. **Given** either email address matches no account or more than one account, **When** an event is processed, **Then** it is marked unmatched and shown in the connector delivery log without changing a plan.
7. **Given** a plan created by a connector changes status, **When** a callback address is available, **Then** the HR system receives the event and plan identifiers, status, step, and message; a per-event callback address takes precedence over the connector default.
8. **Given** a callback attempt fails, **When** the retry period is active, **Then** delivery is retried with increasing delays for up to 24 hours, and polling exposes the latest attempt time, response status, and a limited response excerpt.
9. **Given** a connector is paused or deleted, **When** a new event is submitted, **Then** it is not processed; rotating a live connector's secret does not change its live state.
10. **Given** an authorized administrator opens the delivery log, **When** they review a connector, **Then** they can inspect its latest 500 events and delivery outcomes.

## Edge Cases

- A leaver and successor resolve to the same account, or the successor becomes disabled before cutoff; invalid successor choices are rejected or the plan is failed for administrator attention before transfer.
- The leaver or successor account cannot be uniquely matched from an HR event; the event remains unmatched and does not create or alter a plan.
- A second plan is submitted while one is open; the open plan is updated and remains unique for that leaver.
- The last working day is today or has passed; cutoff begins immediately after plan creation or update.
- A plan is edited or cancelled after cutoff has started; the change is denied, and an administrator must resolve an executing or failed cutoff.
- A personal folder contains nested folders or versions; all descendants and versions are excluded from handover and permanently removed at cutoff.
- A cutoff operation fails after earlier steps succeeded; completed steps remain recorded, later steps do not run, and retry resumes at the failed step.
- The leaver is an instance administrator; this membership is not transferred and is called out in the handover report.
- A duplicate HR event is delivered; it is acknowledged but has no second effect.
- A connector is in setup, live, or paused state; signature and processing rules follow that state, including rejecting unsigned events after it becomes live.
- Callback delivery fails or the HR system cannot receive callbacks; retries and authenticated status polling make the latest delivery result available.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let authorized instance administrators, delegated offboarding administrators, and team leads with authority over the leaver create, view, update, and cancel offboarding plans within their permitted scope.
- **FR-002**: Each plan MUST identify one leaver, one enabled successor other than the leaver, a last working day, a cutoff time, its current status, its source, and its creator.
- **FR-003**: The system MUST allow no more than one open plan for a leaver; a new plan request for that leaver MUST update the existing open plan.
- **FR-004**: The handover period MUST begin when a plan is saved. Future-dated plans MUST remain available for preparation until cutoff. Plans for a last working day that is today or earlier MUST start cutoff immediately.
- **FR-005**: Authorized plan managers MUST be able to change the successor, last working day, and cutoff time, and cancel the plan, until cutoff begins.
- **FR-006**: The plan MUST default to 18:00 on the last working day in the instance time zone, and MUST use the configurable instance default cutoff time when that setting differs.
- **FR-007**: The system MUST notify the leaver and successor when a plan is created or materially changed, and make the plan visible to its authorized viewers.
- **FR-008**: The successor MUST be notified when named and MUST NOT need to accept the handover.
- **FR-009**: The successor MUST see a handover preview at the root of Files during the open plan, through web, desktop, mobile, and WebDAV access.
- **FR-010**: The preview MUST reflect current files and expose the leaver's deleted items and older versions during handover.
- **FR-011**: The preview MUST prevent the successor from changing or deleting the leaver's source items. The successor MUST be able to share preview items, and those shares MUST carry over to transferred items at cutoff.
- **FR-012**: The preview MUST display the leaver's notes for the corresponding folders and MUST be replaced by the transferred files when cutoff completes.
- **FR-013**: The leaver MUST be able to mark and unmark any folder as personal and add or update folder notes until cutoff starts.
- **FR-014**: Marking a folder personal MUST include its contents and nested folders. Personal folders MUST NOT be transferred; cutoff MUST permanently delete them, including versions, without placing them in a recoverable deleted-items area.
- **FR-015**: The leaver MUST be able to download all personal folders together in one archive before cutoff and MUST receive a reminder three days before cutoff.
- **FR-016**: Plan viewers other than the leaver MUST see the number and combined size of personal folders but MUST NOT see their names or contents.
- **FR-017**: Cutoff MUST disable the leaver, revoke active sessions, app passwords, and remembered logins, and request remote wipe for devices registered for remote wipe.
- **FR-018**: Cutoff MUST transfer all non-personal files to the successor in a dated handover folder.
- **FR-019**: Cutoff MUST recreate shares made by the leaver as shares of the successor, preserving the existing links and recipients wherever the share type supports continuity.
- **FR-020**: Cutoff MUST transfer incoming shares from members of the leaver's own groups to the successor. Owners of other incoming shares MUST receive a notification with an action to re-share with the successor.
- **FR-021**: Cutoff MUST add the successor to the leaver's groups and transfer the leaver's group-administrator assignments, except instance-administrator membership. The disabled leaver MUST retain group memberships.
- **FR-022**: Cutoff MUST set an out-of-office reply on the leaver's account with no end date, using the configured message template and naming the successor as replacement.
- **FR-023**: On completion, the system MUST send the plan creator and successor an in-app and email handover report and make a PDF copy available. The report MUST summarize files moved, shares handled, incoming shares, group and group-administrator changes, personal folders removed by count and size, instance-administrator membership requiring manual handling, and retries.
- **FR-024**: Cutoff MUST record each step in order. A failed step MUST stop further execution, mark the plan failed, and allow an authorized administrator to retry from that step without repeating completed steps.
- **FR-025**: Every plan creation, update, cancellation, cutoff start, cutoff step result, retry, and connector lifecycle or security-state change MUST appear in the administrative audit log with the actor or connector identified.
- **FR-026**: The system MUST provide the leaver and successor with activity updates about relevant plan changes and completed cutoff.
- **FR-027**: An administrator MUST be able to configure whether team leads can start plans, the default cutoff time, the out-of-office message template, and delegated access to offboarding administration.
- **FR-028**: Instance administrators and offboarding administrators MUST be able to create, pause, delete, and rotate credentials for HR connectors and view their delivery logs.
- **FR-029**: Each HR connector MUST have a name, HR product, field mapping, optional default callback address, state, and generated secret that is shown only once at creation.
- **FR-030**: A setup connector MUST accept events with or without a signature so an organization can test its mapping. Its first valid, recent signed event MUST move it to live; a live connector MUST reject events without a valid signature or with a timestamp older than five minutes.
- **FR-031**: HR events MUST support leaver creation, update, and cancellation and MUST be matched using unique primary email addresses for the leaver and successor. Events with missing or ambiguous account matches MUST be recorded as unmatched and MUST NOT change a plan.
- **FR-032**: Each HR event MUST have an identifier that makes processing idempotent. Repeated identifiers MUST be acknowledged without repeating their effects.
- **FR-033**: HR-created plans MUST follow the same plan, permission, timing, and cutoff rules as manually created plans.
- **FR-034**: For every status change to an HR-created plan, the system MUST send a callback to the event-specific callback address when provided, or otherwise the connector default, with the event and plan identifiers, status, step, and message.
- **FR-035**: Failed callbacks MUST be retried with increasing delays for up to 24 hours. Authorized HR operators MUST be able to poll event status and see the latest callback time, response status, and no more than the first 2 KB of its response.
- **FR-036**: Authorized administrators MUST be able to review up to the most recent 500 events for each connector, including payload, match/processing status, and latest callback result.
- **FR-037**: A paused or deleted connector MUST NOT process new events. Rotating the secret of a live connector MUST leave it live.
- **FR-038**: The system MUST provide instance administrators with an overview of plans, a way to retry failed cutoffs, a way to inspect connectors, and basic counts for plan volume, HR-originated plans, time from creation to cutoff, cutoff failures by step, and successor preview use.
- **FR-039**: Plans MUST be visible only to the leaver, successor, creator, team leads with access to the leaver, offboarding administrators, and instance administrators. The plan MUST show its status as scheduled, in handover, executing, completed, cancelled, or failed.
- **FR-040**: Team leads MUST be allowed to start plans by default. The default out-of-office message MUST state that the leaver has left the organization and direct correspondents to the successor, using the leaver's name, organization name, and successor's name.

### Key Entities *(include if feature involves data)*

- **Offboarding plan**: A leaver's planned departure and handover, including successor, dates, status, source, responsible creator, cutoff progress, and relationships to notifications and report.
- **Personal folder designation**: The leaver's private classification of a folder and its descendants, including the information needed to count and size the personal items without exposing their names to other viewers.
- **Handover note**: Context written by the leaver for a folder and shown to the successor during preparation.
- **HR connector**: An organization's named HR integration with its product, field mapping, callback preference, credential, and lifecycle state.
- **HR event**: A uniquely identified HR request, its matched plan or unmatched state, callback destination, processing outcome, and latest delivery result.
- **Handover report**: A summary of cutoff results, transferred work and roles, removed personal items, and any retries or manual follow-up.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of valid plans have one visible leaver, successor, last working day, cutoff time, status, and creator, and no leaver has more than one open plan.
- **SC-002**: In acceptance scenarios, every successor can access the live handover preview before cutoff and cannot change or delete the source items through that preview.
- **SC-003**: In cutoff acceptance scenarios, all non-personal files and supported outgoing shares are accounted for under the successor, and existing supported links remain usable by their original recipients.
- **SC-004**: In cutoff acceptance scenarios, 100% of designated personal folders and their versions are excluded from transfer and permanently removed; no viewer other than the leaver can identify their names or contents.
- **SC-005**: At least 95% of cutoff runs on supported configurations complete without administrator intervention; every unsuccessful run identifies its failed step and can be resumed without repeating completed steps.
- **SC-006**: 100% of valid, uniquely matched HR create, update, and cancel events result in the corresponding plan state; duplicate events produce no duplicate plan change, and unmatched events are visible for review.
- **SC-007**: For every completed cutoff, the plan creator and successor receive the required report, and the report accounts for each required transfer, deletion, role change, and retry.

## Assumptions

- The default cutoff is 18:00 in the instance time zone. The PRD's open question about user-specific time zones is resolved in favor of the instance time zone for this release.
- A plan whose last working day is today or earlier starts cutoff immediately when saved, as stated in the PRD, even if the default cutoff time for that day has not yet arrived.
- The term successor is used consistently in product copy. “Replacement” and “Deputy” are not used as alternate role names.
- A personal designation on a parent folder includes all nested folders and their contents; the leaver may download the complete set of personal items before cutoff.
- The handover report is sent to the plan creator and successor, not to a personal email address supplied by HR.
- Groupware data and rehiring workflows are outside this release. A cancelled plan stops without deleting or re-enabling an account; account deletion remains a separate administrative action.
- Group-specific handover checklist templates are deferred beyond this release.
- Organizations are responsible for supplying valid primary email addresses and callback addresses for HR integrations. Setup mode is a temporary mapping and pilot phase; moving a connector to live makes signature checks mandatory.
- The feature depends on existing account controls, file and share management, group administration, out-of-office, notification, email, and administrative audit capabilities being available in the instance.
