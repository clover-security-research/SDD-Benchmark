# Feature Specification: Offboarding and Handover

**Feature Branch**: `not assigned`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Offboarding and Handover,” Draft v0.7 (3 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Plan a colleague’s departure (Priority: P1)

A team lead or administrator creates a plan for a departing colleague, names an enabled successor, and sets the last working day and cutoff time. The leaver and successor are notified, and both can see the plan details they need. The plan remains editable or cancellable until cutoff begins.

**Why this priority**: A visible, scheduled plan replaces the current improvised process and gives the leaver and successor time to prepare.

**Independent Test**: A team lead with access to a leaver creates a plan, and the leaver and successor can each see the correct plan and date. The team lead can change or cancel it before cutoff.

**Acceptance Scenarios**:

1. **Given** a team lead can manage a user’s account, **When** they create a plan with a last working day and an enabled successor, **Then** the plan is saved, the leaver and successor are notified, and each sees the appropriate plan details.
2. **Given** a plan is open, **When** its creator changes the successor or cutoff time before cutoff starts, **Then** the plan reflects the change and the relevant people are notified.
3. **Given** a plan is open and cutoff has not started, **When** an authorized person cancels it, **Then** it stops being scheduled and the leaver’s account and content remain unchanged.
4. **Given** an open plan already exists for a leaver, **When** an authorized person starts another plan for that leaver, **Then** the existing plan is updated rather than a second open plan being created.
5. **Given** a user cannot manage the leaver’s account, or the selected successor is the leaver or is disabled, **When** they try to create or change a plan, **Then** the change is rejected.
6. **Given** a plan is created for a last working day that is today or earlier, **When** it is saved, **Then** cutoff is eligible to begin immediately.

---

### User Story 2 - Prepare and preview the handover (Priority: P1)

During the handover period, the successor reviews the leaver’s live Files content, including deleted items and older versions, and can share items with colleagues helping with the transition. The leaver can mark folders as personal, download those folders, and leave notes for the successor. Other people can see only the count and total size of personal folders.

**Why this priority**: Early access lets the successor ask questions while the leaver is available, while personal data stays private.

**Independent Test**: With an open plan, the successor can view and share preview items but cannot modify or delete them; the leaver can mark and download personal folders and add notes; an administrator sees no personal folder names or contents.

**Acceptance Scenarios**:

1. **Given** a saved plan with an enabled successor, **When** the successor opens Files before cutoff, **Then** a read-only handover preview appears with the leaver’s current files, deleted items, and older versions.
2. **Given** a preview item, **When** the successor attempts to edit or delete it, **Then** the action is unavailable; **When** they share it with a colleague, **Then** the share is available for the transferred item after cutoff.
3. **Given** the leaver has an open plan, **When** they mark a folder as personal, **Then** the folder and its contents are excluded from the successor’s preview and handover; the leaver can unmark it until cutoff starts.
4. **Given** the leaver has marked personal folders, **When** they request their personal-folder download before cutoff, **Then** they receive one archive containing those folders.
5. **Given** a folder has a note from the leaver, **When** the successor views the matching folder in the preview, **Then** the note is visible to them.
6. **Given** a person other than the leaver views plan details, **When** personal-folder information is shown, **Then** it contains only the count and combined size, with no names or content.
7. **Given** cutoff is three days away and personal folders remain, **When** the reminder is due, **Then** the leaver receives a reminder that they can download them before cutoff.

---

### User Story 3 - Complete the handover at cutoff (Priority: P1)

At cutoff, the leaver’s account is disabled and access is revoked. Personal folders are permanently removed. The successor receives the leaver’s non-personal files, outgoing shares, eligible incoming shares, and team roles. Other incoming-share owners are notified and can re-share with the successor. The successor is named in an out-of-office reply, and the plan’s creator and successor receive a report.

**Why this priority**: A reliable cutoff protects the organisation’s access while preserving the work, links, and responsibilities colleagues depend on.

**Independent Test**: Run a scheduled handover and verify account access, personal-data removal, file and share continuity, group membership and administration, out-of-office details, and the report. Force a step to fail and verify that progress is visible and retry resumes from the failed step.

**Acceptance Scenarios**:

1. **Given** a valid plan reaches its cutoff time, **When** cutoff begins, **Then** the leaver is disabled, active access credentials and sessions are revoked, and remote wipe is requested for registered devices.
2. **Given** personal folders are marked at cutoff, **When** their removal step completes, **Then** they are permanently deleted without a recoverable trash copy or retained versions.
3. **Given** non-personal files and outgoing shares exist, **When** transfer completes, **Then** the successor owns the files and recreated shares, and existing recipients and public links continue to work.
4. **Given** the leaver has incoming shares from people in their own groups, **When** incoming-share handling completes, **Then** those shares move to the successor; owners of other incoming shares are notified and offered a one-step re-share action.
5. **Given** the leaver belongs to groups or administers groups, **When** role handover completes, **Then** the successor receives those memberships and group-admin assignments except membership in the instance-admin group; the leaver’s memberships remain recorded while disabled.
6. **Given** the leaver reaches cutoff, **When** out-of-office handling completes, **Then** an open-ended reply names the successor as the replacement.
7. **Given** cutoff completes, **When** the report is delivered, **Then** the plan creator and successor receive it in-app and by email, can download it as a PDF, and can see transfer counts and sizes, personal-folder counts and sizes, handled shares, group changes, and any retries.
8. **Given** a cutoff step fails, **When** the failure is recorded, **Then** later steps do not run, the plan is marked failed, an administrator can see the failed step, and a retry resumes from that step.
9. **Given** the leaver was an instance administrator, **When** the handover report is prepared, **Then** it identifies the administrator role as requiring manual handling.
10. **Given** cutoff begins, **When** the successor opens Files, **Then** the preview is replaced by the transferred files under a dated handover folder.

---

### User Story 4 - Manage offboarding from an HR system (Priority: P2)

An organisation can connect its HR system so termination events create, update, or cancel plans without re-entering employee details. Administrators can configure, pause, rotate credentials for, and remove connectors, and can review delivery and callback outcomes.

**Why this priority**: HR-driven plans reduce delays and duplicate manual entry for organisations whose HR system is the source of truth.

**Independent Test**: Submit a signed HR event for a uniquely matched leaver and successor, then verify plan creation and status reporting. Repeat the event to verify idempotence, change and cancel plans, and exercise unmatched-event and callback-failure handling.

**Acceptance Scenarios**:

1. **Given** an HR connector is configured and receives a valid termination event with uniquely matching primary email addresses, **When** the event is processed, **Then** a plan is created with the stated date and successor and is identified as HR-created.
2. **Given** an event identifier has already been processed, **When** that event is delivered again, **Then** it is acknowledged without applying the change twice.
3. **Given** an event identifies no account or multiple accounts for either person, **When** it is processed, **Then** it is recorded as unmatched and appears in the connector’s delivery log without creating an incorrect plan.
4. **Given** an HR event changes a termination date or cancels a termination, **When** it is processed, **Then** the matching plan is updated or cancelled, subject to the same cutoff limits as a manually managed plan.
5. **Given** a connector is in setup, **When** it receives an event, **Then** it can process the event without a signature; when its first valid signed event arrives, **Then** it becomes live and subsequent unsigned or invalidly signed events are rejected.
6. **Given** a live connector receives a signed event, **When** its timestamp is more than five minutes old or its signature is invalid, **Then** the event is rejected.
7. **Given** an HR-created plan changes status, **When** a callback destination is available, **Then** the change is sent to the event-specific destination or the connector default; failed callbacks are retried on the defined schedule for up to 24 hours.
8. **Given** an HR system cannot receive callbacks, **When** it requests an event’s status, **Then** it receives the latest plan status, step and message, plus the last callback attempt’s time, status code, and response excerpt of no more than 2 KB.
9. **Given** an administrator creates a connector, **When** setup completes, **Then** the connector has a generated secret shown once, a product or custom field mapping, and an optional default callback destination; administrators can pause or delete it and rotate its secret without taking a live connector out of service.

---

### User Story 5 - Review access, activity, and outcomes (Priority: P2)

Administrators and authorized team leads can review plan status and actions. Plan changes and cutoff steps are auditable, connector activity is visible to connector administrators, and the feature provides aggregate operational measures for instances that opt in to telemetry.

**Why this priority**: Traceability helps administrators resolve failures and demonstrates what happened to an account and its work.

**Independent Test**: Create, change, cancel, and complete a plan; verify the appropriate people see activity, the audit log records every state change and cutoff step, and connector administrators can inspect recent deliveries and callback outcomes.

**Acceptance Scenarios**:

1. **Given** a plan is created, changed, cancelled, or executed, **When** an authorized administrator reviews the audit history, **Then** the actor or connector, change, and cutoff step outcomes are recorded.
2. **Given** an HR connector is created, paused, deleted, has its secret rotated, or changes state, **When** an administrator reviews the audit history, **Then** the action and actor are recorded.
3. **Given** a plan changes or a successor is named, **When** the relevant user reviews their activity, **Then** the leaver and successor see the events relevant to them.
4. **Given** a connector administrator opens its delivery log, **When** they review recent events, **Then** they can inspect up to the 500 most recent events and their processing and callback outcomes.

---

### Edge Cases

- A successor becomes disabled before cutoff. Cutoff must not transfer files or roles to a disabled account; the plan must stop visibly and require an authorized person to select an enabled successor before retrying.
- The leaver is disabled or no longer exists before a scheduled plan begins. The plan must fail visibly without silently transferring data to a different account.
- A plan is edited, cancelled, or receives an HR update while cutoff is starting. Only one outcome may proceed; changes after cutoff starts are rejected and the active cutoff outcome is reported.
- A personal folder is nested inside another personal folder. The entire marked subtree is excluded and removed, with no duplicate content in the download or report totals.
- Files or shares cannot be transferred, a group change fails, or the out-of-office reply cannot be set. The failed step and prior completed steps remain visible, and retry does not repeat completed steps.
- An incoming share belongs to a sharer outside the leaver’s groups. The share remains under its owner’s control and the owner receives the re-share option.
- A duplicate HR delivery arrives while the original is still processing. It must not create a second plan or apply the same update twice.
- An HR event uses a previously processed identifier with different content. It must not be treated as a new valid change; the event is surfaced for administrative review.
- The event’s callback destination is absent or unavailable. The connector default is used when available; otherwise the delivery log and polling status remain available.
- The leaver has no assigned successor or either email address cannot be matched uniquely. No plan is created with an inferred or ambiguous person.
- The cutoff date falls on the current or a past date. The plan enters cutoff processing immediately, as specified for immediate-effect terminations.

## Requirements *(mandatory)*

### Functional Requirements

#### Plans and permissions

- **FR-001**: The system MUST let authorized instance administrators, offboarding administrators, delegated user administrators, and eligible team leads create, view, update, and cancel plans within their permitted scope. Team leads may manage only leavers whose accounts they are authorized to disable.
- **FR-002**: The system MUST let instance administrators delegate the Offboarding administration area to an authorized group and configure whether team leads can start plans (enabled by default); offboarding administrators MUST be able to manage all plans and HR connectors and review connector delivery logs.
- **FR-003**: The system MUST require each plan to identify one leaver, one enabled successor other than the leaver, a last working day, a cutoff time, a status (`scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, or `failed`), a source, and a creator. The successor picker MUST offer enabled accounts and put the current plan manager first as “Me” when eligible.
- **FR-004**: The system MUST allow no more than one open plan per leaver; a new authorized request for that leaver MUST update the open plan. A plan is open until it is completed or cancelled, including while it is failed and awaiting retry.
- **FR-005**: The system MUST set the cutoff time to 18:00 in the instance’s time zone by default and allow administrators to configure the default and authorized plan managers to change an individual plan’s time before cutoff begins.
- **FR-006**: The system MUST start the handover period and make the preview available when a plan is saved. A future-dated plan starts as `scheduled` and becomes `in_handover` when the successor first opens the preview. The system MUST allow the successor, date, and cutoff time to be changed and the plan to be cancelled until cutoff starts, then reject changes. At cutoff, the plan becomes `executing`, then `completed` or `failed` according to the outcome.
- **FR-007**: The system MUST begin cutoff immediately when a plan is saved with a last working day that is today or earlier, regardless of its configured cutoff time.
- **FR-008**: The system MUST show the plan to the leaver, successor, creator, authorized team leads of the leaver, offboarding administrators, and instance administrators according to their access rights.
- **FR-009**: The system MUST notify the leaver and successor in-app and by email when a plan is created or materially changed, and notify the successor when named.
- **FR-010**: The system MUST let the leaver see the planned date, successor, handover summary, personal folders, and their own notes through their offboarding view.

#### Preview and personal folders

- **FR-011**: From plan creation until cutoff, the system MUST provide the successor a live, read-only preview named “Handover from <leaver name>” in the root of Files, including the leaver’s files, deleted files, and older versions across supported Files access methods.
- **FR-012**: The system MUST prevent the successor from changing or deleting preview content while allowing them to share preview items with colleagues assisting the handover; those shares MUST continue on transferred items after cutoff.
- **FR-013**: The system MUST let the leaver mark and unmark any folder as personal until cutoff begins, and MUST exclude marked folders and their contents from the successor’s preview and transfer.
- **FR-014**: The system MUST let the leaver download all personal folders in one archive at any time before cutoff and remind them three days before cutoff when personal folders remain.
- **FR-015**: The system MUST permanently delete personal folders at cutoff without retaining them in deleted files or preserving older versions.
- **FR-016**: The system MUST let the leaver add and update notes associated with folders and show those notes to the successor with the matching folders in the preview.
- **FR-017**: The system MUST show authorized viewers other than the leaver only the count and combined size of personal folders, never their names or contents.

#### Cutoff and reporting

- **FR-018**: At cutoff, the system MUST disable the leaver’s account, revoke sessions, app passwords, and remembered logins, and request remote wipe for devices registered for remote wipe.
- **FR-019**: The system MUST run cutoff steps in this order: disable access; delete personal folders; transfer non-personal files; transfer outgoing shares; handle incoming shares; hand over eligible roles; set out-of-office; issue the report.
- **FR-020**: The system MUST transfer non-personal files to the successor in a dated handover folder and recreate outgoing user, group, mail, federated, and public shares under the successor so recipients and public links continue to work.
- **FR-021**: The system MUST transfer incoming shares from members of the leaver’s own groups to the successor; for other incoming shares, it MUST notify the sharer and offer an action to re-share with the successor.
- **FR-022**: The system MUST add the successor to the leaver’s groups and transfer group-administrator assignments, except for the instance-admin group, which requires manual handling; it MUST retain the leaver’s group memberships while the account is disabled.
- **FR-023**: The system MUST set an open-ended out-of-office reply from cutoff that names the successor as replacement, using an administrator-configurable message template whose default says the leaver has left and directs contacts to the successor.
- **FR-024**: The system MUST record each cutoff step and its result; a failed step MUST stop later steps, mark the plan failed, and allow an authorized administrator to retry from the failed step without repeating completed steps.
- **FR-025**: On completion, the system MUST replace the preview with the transferred files in “Handover from <leaver name> (<date>)” and deliver the human plan creator and successor an in-app and email handover report downloadable as a PDF. For HR-created plans, the administrator who created the connector receives the report on behalf of the connector, and the event callback receives the completion status.
- **FR-026**: The report MUST include file count and size, recreated shares, incoming shares handled, groups and group-administrator assignments transferred, personal-folder count and size, retry information, and any instance-admin role requiring manual handling.

#### HR connectors

- **FR-027**: The system MUST let instance and offboarding administrators create connectors with a name, HR product or custom mapping, optional default callback destination, and generated secret shown only once.
- **FR-028**: The system MUST accept HR events to create, update, and cancel plans; resolve the leaver and successor by unique primary email match; and record unmatched events for connector administrators.
- **FR-029**: The system MUST make event processing idempotent by event identifier; a repeated identifier MUST be acknowledged without applying the event again.
- **FR-030**: The system MUST require a valid cryptographic signature for events after a connector becomes live, reject signatures with timestamps older than five minutes, and transition a setup connector to live on its first valid signed event. Setup connectors MUST accept unsigned events so administrators can test mapping before HR authentication is configured.
- **FR-031**: The system MUST let administrators pause, delete, and rotate the secret of a connector; secret rotation MUST preserve its live state.
- **FR-032**: For each status change on an HR-created plan, the system MUST report the event identifier, plan, status, step, and message to the event-specific callback destination when provided, or otherwise to the connector default.
- **FR-033**: The system MUST retry failed callbacks using delays of 1, 5, 15, and 60 minutes and then hourly for up to 24 hours; HR systems MUST be able to retrieve the current event result and latest callback attempt details by polling with the same authentication required for event submission.
- **FR-034**: The connector delivery log MUST show up to the 500 most recent events per connector, their payloads and processing state, and callback attempt time, response status, and no more than the first 2 KB of the callback response.

#### Traceability and administration

- **FR-035**: The system MUST audit plan creation, changes, cancellation, cutoff start, each cutoff step result, and connector creation, pause, deletion, secret rotation, and state changes, identifying the actor or connector.
- **FR-036**: The system MUST show relevant plan-created, plan-changed, successor-named, and cutoff-completed activity to the leaver and successor.
- **FR-037**: The system MUST provide opted-in aggregate measures for plan volume, HR-created plan share, time from creation to cutoff, cutoff failure by step, and successor preview usage.
- **FR-038**: The system MUST retain disabled leaver accounts; offboarding MUST NOT delete an account.

### Key Entities *(include if feature involves data)*

- **Offboarding plan**: A scheduled departure for one leaver, with a successor, working day, cutoff, current status, source, creator, and recorded progress.
- **Leaver**: The account holder preparing for departure, who can mark personal folders, download them, and write successor notes before cutoff.
- **Successor**: An enabled account designated to receive the handover and review the preview before cutoff.
- **Personal folder**: A folder selected by the leaver for exclusion from preview and transfer and permanent deletion at cutoff.
- **Handover note**: Text associated with a leaver’s folder and visible to the successor during preview.
- **HR connector**: An administrator-configured connection that authenticates HR events, maps HR data, and reports plan status.
- **HR event**: A uniquely identified request to create, update, or cancel a plan, with matching results and delivery status.
- **Handover report**: A record of transferred content, shares, roles, personal-folder totals, and cutoff retries, delivered to the creator and successor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, every authorized team lead can create a complete plan with an enabled successor and cutoff date in three minutes or less.
- **SC-002**: In all completed handover scenarios, every non-personal file and outgoing share selected for transfer remains accessible to the successor, with existing public links and recipients continuing to work.
- **SC-003**: In all tested permission views, no person other than the leaver can see a personal folder’s name or contents, and no personal folder remains recoverable after cutoff.
- **SC-004**: Every failed cutoff scenario stops at the failing step, exposes that step to administrators, and resumes from it on retry without repeating completed steps.
- **SC-005**: Replaying any processed HR event identifier causes zero duplicate plans or duplicate applications of the same change.
- **SC-006**: Every plan status change, cutoff step outcome, and HR connector lifecycle change is present in the administrative audit history.
- **SC-007**: In acceptance testing, the leaver, successor, team lead, and administrator can each complete their primary offboarding task and correctly identify the plan’s current status without assistance.

## Assumptions

- Cutoff uses the instance time zone. The default is 18:00 and administrators can configure it; an individual plan can set another time. A leaver’s personal time zone does not change cutoff interpretation.
- “Successor” is the user-facing term for the person receiving the handover.
- The handover checklist templates discussed for a later release are out of scope for this release.
- The report is delivered only to the plan creator and successor; it is not sent to a leaver’s personal email address. For HR-created plans, the administrator who created the connector receives the report on behalf of the connector.
- The handover feature disables accounts but never deletes them. Existing retention practices and any later account deletion remain separate administrative actions.
- Mail, Calendar, Contacts, Deck, and Talk data are not transferred in this release. The out-of-office reply is the only groupware behavior included.
- The three-minute plan-creation time in SC-001 is the acceptance target for a team lead who already knows the leaver, successor, and date.
- A future-dated plan is `scheduled` until its successor first opens the preview, at which point it becomes `in_handover`; the preview and handover period are available from save time.
- A successor must remain enabled for cutoff. If they are disabled before cutoff, processing stops visibly until an authorized person assigns an enabled successor.
- A marked personal folder excludes its entire subtree, and nested personal selections are counted and packaged only once.
- HR identities must match exactly one account by primary email. Ambiguous or missing matches require administrator review; the system does not guess.
- Setup connectors may process unsigned events to support HR mapping pilots. Once the first valid signed event makes a connector live, all subsequent events require valid signatures.
