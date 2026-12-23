# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Let policy owners ask people to read and confirm published documents, track acknowledgements, and export evidence."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request acknowledgement (Priority: P1)

A policy owner asks a selected set of people, groups, or everyone in the workspace to confirm a published policy. The owner sets a due date, can add a message, can require a typed name, and can include nested policy documents. People who need access to a covered policy receive read access as part of being added. The request reaches its audience by email and appears on covered documents.

**Why this priority**: Creating a request is the starting point for every policy cycle and gives owners a self-service way to collect evidence.

**Independent Test**: An editor starts a request for a published policy and verifies the chosen audience, options, due date, and request notice are visible to the appropriate people.

**Acceptance Scenarios**:

1. **Given** a user can edit a published, non-archived document, **When** they start a request for selected people, groups, or everyone, **Then** the request includes those eligible workspace users and shows the audience count before it is sent.
2. **Given** the owner has not specified a due date, **When** the request is created, **Then** its due date is 14 days from creation.
3. **Given** the audience includes a person who cannot read a covered document, **When** that person is added to the request, **Then** they receive read access to every covered document they cannot otherwise open.
4. **Given** a request is open and includes a group, **When** a person joins that group, **Then** they are added to the audience, receive needed read access, and receive the initial request email.
5. **Given** a document is a draft, a template, or archived, or the requester cannot edit it, **When** they try to start a request, **Then** no request is created.
6. **Given** a document already has an open request, **When** an editor tries to start another, **Then** the existing request remains the only open request for that document.

---

### User Story 2 - Confirm in Outline or from email (Priority: P1)

An audience member reads the policy and confirms it from the document banner or a request email. They can find outstanding requests in a personal To confirm list. A person who rarely signs in can confirm from an email link without signing in and then review the policy text they confirmed.

**Why this priority**: A simple, accessible confirmation flow is the core outcome for frontline workers and other audience members.

**Independent Test**: Add a member, viewer, and guest to a request; verify each can find and confirm the request through the supported flow, and that a repeat action does not create a second confirmation for the same round and document.

**Acceptance Scenarios**:

1. **Given** an audience member has not confirmed the current round, **When** they open a covered document or their To confirm list, **Then** they see the request, its due date and owner message, and a way to confirm.
2. **Given** the request requires a typed name, **When** the person confirms in Outline, **Then** they must provide a name before their confirmation is recorded.
3. **Given** an audience member follows the Acknowledge link in their email while the request is open, **When** the link is valid, **Then** their confirmation is recorded without requiring an Outline session and the resulting page shows the policy text.
4. **Given** the person already confirmed in the current round, **When** they confirm again or reopen the email link, **Then** their original confirmation is shown and no duplicate is recorded.
5. **Given** a person confirms, **When** the owner or an administrator views the report, **Then** the record identifies the person, time, confirmation method, covered document revision, and any required typed name.
6. **Given** the request covers a policy pack, **When** a person confirms individual documents, **Then** each document's confirmation status is tracked and overall completion is reached only when all covered documents are confirmed.

---

### User Story 3 - Record in-person briefings (Priority: P2)

A group manager records confirmations for audience members they briefed in person, either by selecting attendees or importing a sign-in sheet. The record identifies the manager and briefing date so the report can distinguish an in-person briefing from a self-confirmation.

**Why this priority**: Clinical, retail, and other shift-based teams need to record briefings that happen away from individual devices.

**Independent Test**: A manager in an audience group records one in-person confirmation and imports a valid sign-in sheet, then verifies matching audience members' methods, recorder, and dates in the report.

**Acceptance Scenarios**:

1. **Given** a user manages a group included in the request, **When** they record confirmations for selected audience members, **Then** each eligible person is confirmed for the current round with method In person and the manager identified as recorder.
2. **Given** a request is sent to everyone, **When** a group manager records a briefing for members of their group who are in the audience, **Then** the eligible members' confirmations are recorded.
3. **Given** an imported sign-in sheet contains up to 2,000 rows, **When** it is processed, **Then** matching workspace users who are audience members are recorded using the supplied briefing date or today's date, and unmatched email addresses are reported and skipped.
4. **Given** a person is not in the request audience or the actor does not manage an applicable group, **When** an in-person confirmation is attempted for them, **Then** that person's response is not recorded.

---

### User Story 4 - Track progress and export evidence (Priority: P1)

The owner follows the request report, sees who has confirmed and who is outstanding, sends a nudge, and exports evidence for an auditor. Workspace administrators can see and manage all requests. Audience members can see their own status and overall progress, but not other people's individual status.

**Why this priority**: Owners need to complete policy cycles and provide a trustworthy, private record without assembling evidence manually.

**Independent Test**: Create a request with confirmed, outstanding, overdue, and departed audience members; verify role-appropriate report visibility, filters, progress, reminder behavior, and exported evidence.

**Acceptance Scenarios**:

1. **Given** a request is open, **When** its owner or an administrator opens the report, **Then** they see every current audience member's status, confirmation time and method, recorder, typed name, and available device details, with earlier rounds available separately.
2. **Given** an audience member opens a covered document, **When** they view request progress, **Then** they can see their own status and the aggregate progress, but not other people's names or statuses.
3. **Given** a response is recorded, **When** people have the document or report open, **Then** the updated response and progress become visible without a manual reload.
4. **Given** audience members remain outstanding, **When** the owner filters by status, group, or method or selects Nudge, **Then** they can review the matching people and send them an additional reminder.
5. **Given** an owner requests an evidence export, **When** it is ready, **Then** the owner receives a download link to a ZIP containing a CSV of the audience and current-round statuses and a PDF of the policy as it reads at export time.
6. **Given** a user is suspended or deleted, **When** the report is viewed, **Then** they appear as Left the workspace, are excluded from the outstanding count, and any existing confirmations remain in the report.
7. **Given** a request is closed, **When** an owner or administrator opens its report, **Then** its report and export remain available and no further banner or reminder is shown.

---

### User Story 5 - Manage policy changes and request lifecycle (Priority: P2)

An owner keeps a request moving as the policy or audience changes. Routine edits do not invalidate confirmations. For a material policy change, the owner starts a new round while keeping earlier evidence. Requests close after completion of their lifecycle or can be closed or withdrawn by an authorized person.

**Why this priority**: Policy owners need to distinguish routine maintenance from a new attestation while keeping a clear history and avoiding unnecessary repeat work.

**Independent Test**: Edit a covered policy, change an open request's audience or due date, start another round, and exercise close and withdrawal; verify current and earlier round status and notifications.

**Acceptance Scenarios**:

1. **Given** a covered document is edited while a request is open, **When** a person has already confirmed, **Then** their response remains recorded and the edit does not start another round.
2. **Given** an owner selects Ask everyone again, **When** a new round starts, **Then** all current audience members become outstanding for that round, receive a new request email, and earlier round responses remain visible in the report.
3. **Given** an owner changes the audience or due date of an open request, **When** the change is saved, **Then** the report and future reminders reflect the updated request.
4. **Given** a request passes its due date, **When** it remains open, **Then** unconfirmed eligible people are overdue, reminders follow the stated schedule, and the request closes automatically 30 days after its due date.
5. **Given** an owner or administrator closes a request, **When** it is closed, **Then** banners and reminders stop while the report remains available.
6. **Given** an owner withdraws a request started by mistake, **When** withdrawal completes, **Then** the request and its responses are removed and no stale request banner or report row remains.
7. **Given** a person leaves a group named in an open request, **When** their membership changes, **Then** a person who has already confirmed remains represented in the report; unconfirmed eligibility follows current group membership.

### Edge Cases

- If an audience member confirms at the same time as a reminder is due, only one current-round response is recorded and no later reminder is sent for that round.
- If an email acknowledgement link is opened after the request closes, it does not create a response; the person receives a clear explanation that the request is closed.
- If an email acknowledgement link is opened after a new round begins while the request remains open, it applies to the current round and shows the policy text.
- If a request includes nested documents, the same audience, status, and access rules apply to each covered document; progress shows partial completion and identifies the documents still outstanding.
- If a user is removed from a group while outstanding, they are no longer an eligible current audience member; if they had already confirmed, their historical response remains available.
- If an imported sheet has more than 2,000 rows, invalid dates, duplicate rows, or emails that do not match audience members, invalid entries are skipped and reported without preventing valid entries from being recorded.
- If an owner withdraws a request, its request and responses are removed even though ordinary acknowledgement records are retained for seven years; withdrawal is the explicit correction path for a request sent by mistake.
- If the workspace feature is disabled, no acknowledgement banners or reminders are shown or sent, and existing requests and records remain stored for when the feature is re-enabled.
- If the audience exceeds 10,000 people, the request is not created and the owner is told the audience limit was exceeded.
- If request export is not ready, the owner is informed that it is still being prepared; a download link is sent when it becomes available.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow a user who can edit a published, non-archived document to create an acknowledgement request for that document.
- **FR-002**: The system MUST reject requests for drafts, templates, archived documents, and documents the requester cannot edit.
- **FR-003**: The system MUST allow an owner to select individual users, groups, everyone in the workspace, or a combination of these audiences, and show the audience count before sending.
- **FR-004**: Everyone MUST include active workspace members, viewers, and guests. A request MUST support no more than 10,000 audience members.
- **FR-005**: The system MUST use a default due date 14 days after creation and allow owners to set or change the due date and optional message, typed-name requirement, and nested-document coverage. The message MUST appear in the document banner and request email.
- **FR-006**: The system MUST allow only one open acknowledgement request per document; closed request reports MUST remain available from that document.
- **FR-007**: For each audience member who cannot read a covered document, the system MUST grant the read access needed to open it when that member is added to the request, including members added later through a group.
- **FR-008**: While a request is open, the system MUST add new members of an included group to the audience and send them the initial request. A member who leaves an included group MUST remain represented if they already confirmed; an unconfirmed former member MUST no longer be eligible for the current round.
- **FR-009**: The system MUST show each audience member their own outstanding requests and a confirmation banner on every covered document until that member confirms all covered documents in the current round.
- **FR-010**: The system MUST let an audience member confirm in the application and MUST require a typed name first when the owner enabled that requirement.
- **FR-011**: The system MUST let an audience member confirm from a request or reminder email without signing in, and the confirmation page MUST show the policy text associated with the request.
- **FR-012**: The system MUST record at most one confirmation per audience member, covered document, and request round. Repeated confirmation attempts MUST return or show the existing confirmation without creating another.
- **FR-013**: Each confirmation MUST identify the audience member, covered document, request round, policy revision at confirmation time, time, method, and typed name when provided. In-person confirmations MUST also identify the recorder and briefing date.
- **FR-014**: The system MUST send the initial request email to outstanding audience members with the owner's message, due date, up to 600 characters of policy text, and Open policy and Acknowledge actions. It MUST send reminders three days before the due date, on the due date, and weekly after the due date until confirmation or request closure. It MUST stop reminders after confirmation or closure and send no more than one reminder per person per request per day.
- **FR-015**: The system MUST allow managers of groups included in the request to record in-person confirmations for audience members they manage. For a request to everyone, managers MUST be able to record for members of their group who are in the audience.
- **FR-016**: The system MUST accept sign-in sheets of up to 2,000 rows, use the supplied briefing date or today's date, and report and skip rows whose email does not match an eligible workspace audience member.
- **FR-017**: The system MUST let an owner change the audience, due date, or message of an open request, close it, withdraw it, and start a new round by asking everyone again.
- **FR-018**: Starting a new round MUST retain earlier responses, make the current eligible audience outstanding for the new round, and send a new initial email. Routine document edits MUST NOT start a new round or erase a response.
- **FR-019**: A request MUST close automatically 30 days after its due date if it has not already been closed. A closed request MUST retain its report and export availability and MUST stop its banners and reminders.
- **FR-020**: Withdrawing a request MUST remove its responses and active request so no stale banner or report entry remains. Ordinary acknowledgement records MUST otherwise be retained for seven years, including when the document is archived or deleted or the person leaves the workspace.
- **FR-021**: The report MUST show each audience member's current-round status, response time, method, recorder, typed name, and available IP address and browser details; earlier rounds MUST remain available separately.
- **FR-022**: Report status MUST distinguish confirmed, outstanding, overdue, and left the workspace. Suspended and deleted users MUST be shown as Left the workspace, excluded from the outstanding count, and retain any existing confirmations.
- **FR-023**: Owners and workspace administrators MUST be able to view individual statuses and responses. Other users MUST only be able to see their own status and aggregate request progress.
- **FR-024**: The system MUST provide report filters for status, group, and method, and allow an owner to send an additional reminder to all outstanding audience members.
- **FR-025**: The system MUST update request progress when a response is recorded so people viewing the covered document or report see current progress without reloading.
- **FR-026**: An evidence export MUST provide a ZIP containing a CSV with one row per current audience member and their name, email, status, confirmation time, method, recorder, typed name, and the revision they confirmed, plus a PDF of the policy as it reads at export time. The CSV MUST identify the policy title and its last-updated date.
- **FR-027**: Evidence export MUST be available as a background operation, and the owner MUST receive a download link when it is ready.
- **FR-028**: Workspace administrators MUST be able to enable or disable acknowledgements in workspace settings. When disabled, banners and reminders MUST stop while existing acknowledgement data remains available.
- **FR-029**: The system MUST record the creation, update, confirmation, in-person recording, new round, closure, withdrawal, and export actions in the workspace audit history.
- **FR-030**: The system MUST provide an in-app request notification that respects each user's in-app and chat notification settings; request and reminder emails MUST still be sent to outstanding audience members.
- **FR-031**: Requests and acknowledgement records MUST be available in Business and Enterprise workspaces and in all self-hosted editions.

### Key Entities *(include if feature involves data)*

- **Acknowledgement request**: An owner's request for an audience to confirm one published document, its covered nested documents, message, due date, and current round; it can be open, closed, or withdrawn.
- **Audience member**: A workspace user included in a request, individually, through one or more groups, or through the everyone audience; their current eligibility and status are reported for each round.
- **Acknowledgement**: An immutable record for one person's confirmation of one covered document in one round, including a durable identifier for the policy revision, time, method, typed name when provided, and in-person recorder and date when applicable.
- **Request round**: A numbered attestation cycle within a request. A new round makes the eligible audience outstanding while retaining records from previous rounds.
- **Evidence export**: A downloadable package containing the report data and a PDF copy of the policy at export time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of first-time audience members can complete an acknowledgement in under one minute, measured from opening the in-app or email confirmation flow to receiving confirmation.
- **SC-002**: An owner can create a request for up to 10,000 audience members and see an accurate recipient count before sending.
- **SC-003**: An owner or manager can record an in-person sign-in sheet of up to 2,000 rows and receive a clear result for every accepted, skipped, or invalid row.
- **SC-004**: Every confirmation can be traced in the report and evidence export to a person, covered policy revision, time, and method, and the export can be matched to the policy title and last-updated date.
- **SC-005**: At least 3 of 4 design partners complete a policy cycle using acknowledgements, and the Tallis Payments auditor accepts the evidence export without rework.
- **SC-006**: At least 95% of policy owners can find outstanding people and send a nudge without assistance, measured in usability evaluation.
- **SC-007**: No reminder is sent to a person after that person confirms or after the request closes.
- **SC-008**: Users outside the owner and administrator roles cannot discover the names or individual statuses of other audience members through acknowledgement banners, lists, or reports.

## Assumptions

- This specification covers the 1.15 feature described in the supplied PRD. Comprehension quizzes, legal e-signatures, public-share acknowledgements, approval workflows, GRC integrations, Microsoft Teams cards, and selective re-attestation by time since confirmation are outside this release.
- Policy pack progress is partial by document, and the audience member is fully confirmed only after confirming every covered document in the current round.
- Email confirmation links are treated as audience-member-specific links, remain usable while the request is open, and confirm the addressee in the current round. Opening the link after the request closes cannot add a response.
- A group member who leaves the group and has not confirmed is no longer eligible for the open request; any confirmation they already gave remains in the historical report.
- Workspace feature disablement hides banners and stops reminders but preserves requests and acknowledgement records. Re-enabling restores active request behavior according to the request's current due date and status.
- Ordinary acknowledgement records are retained for seven years, including after document deletion or the person's departure. Withdrawal is an explicit exception that deletes the mistaken request and its responses, as specified in the PRD's withdrawal flow.
- The PDF in an evidence export represents the policy at export time. Each individual acknowledgement still identifies the policy revision recorded when that person confirmed.
- Suspended and deleted users are treated as having left the workspace for report status and progress calculations.
- The default due date is 14 calendar days after request creation. The report treats a response as overdue only after its due date has passed.
- Localization of email excerpts is not included; the email uses the policy's existing text.
