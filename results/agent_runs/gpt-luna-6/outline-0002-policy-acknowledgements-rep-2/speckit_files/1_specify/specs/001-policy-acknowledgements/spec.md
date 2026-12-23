# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create a policy acknowledgement workflow based on the supplied PRD."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request acknowledgement (Priority: P1)

A user who can edit a published policy starts an acknowledgement request for selected people, groups, or everyone in the workspace. They set a due date, optionally provide a message and require a typed name, and can include nested policy documents. The request makes covered documents readable to its audience, notifies them, and shows the owner how many people are included.

**Why this priority**: Creating a request is the foundation of the feature and lets policy owners replace manual tracking with a workflow attached to the policy itself.

**Independent Test**: A policy editor can start a request for a small audience, and each selected person can open the covered policy and see that confirmation is requested.

**Acceptance Scenarios**:

1. **Given** a user can edit a published, non-archived document, **When** they start a request for named people, groups, or everyone and submit it, **Then** an open request is created with the selected audience and a visible count.
2. **Given** a request includes nested documents, **When** the owner chooses to cover them, **Then** each nested document is part of the request and audience members can read each covered document.
3. **Given** a person is added to an audience who could not previously read a covered document, **When** the request is sent or the person joins an included group, **Then** the person can open the covered document and is notified about the request.
4. **Given** a document is a draft, template, archived, or the requester cannot edit it, **When** they try to start a request, **Then** the request is not created.
5. **Given** a document already has an open request, **When** a user tries to start another request for it, **Then** the existing open request remains the only open request for that document.

---

### User Story 2 - Confirm a policy (Priority: P1)

An audience member reads the policy and confirms in Outline or from the request email. They can see their own status and the overall progress, while individual responses remain private to request owners and workspace administrators.

**Why this priority**: Confirmation is the main action the policy owner needs to collect, and a low-friction path supports people who rarely sign in.

**Independent Test**: An audience member can confirm a request, see the confirmation and updated progress, and stop receiving reminders for that request and round.

**Acceptance Scenarios**:

1. **Given** an audience member has not confirmed the current round, **When** they open a covered document or their To confirm list, **Then** they see the request, due date, optional owner message, and a way to confirm.
2. **Given** a request requires a typed name, **When** the audience member confirms without providing one, **Then** the confirmation is not recorded; **When** they provide a name and confirm, **Then** the name is included in the response.
3. **Given** an audience member confirms in Outline, **When** the confirmation succeeds, **Then** it is recorded for the current round with the time, method, relevant policy version, and available device details, and the person sees their confirmed status.
4. **Given** an audience member opens a valid acknowledgement link in a request email while signed out, **When** they choose Acknowledge, **Then** the response is recorded for the intended audience member without requiring sign-in and a confirmation page shows the policy.
5. **Given** the person already confirmed in the current round, **When** they confirm again, **Then** the original response remains unchanged and no duplicate response is created.
6. **Given** a confirmation is recorded, **When** reminders are next considered, **Then** no further reminder is sent to that person for the current round.
7. **Given** a policy pack has multiple covered documents, **When** a person confirms one document, **Then** that document is marked confirmed while the pack remains incomplete until all covered documents have been confirmed.

---

### User Story 3 - Record in-person briefings (Priority: P2)

A manager of a group included in a request records which audience members attended a live briefing, either by selecting attendees or importing a sign-in sheet. The report identifies the manager and briefing date for each such response.

**Why this priority**: This supports frontline teams that are briefed together and cannot be expected to sign in individually during a shift.

**Independent Test**: An eligible group manager can record an in-person response for an audience member and see that method, recorder, and briefing date in the report.

**Acceptance Scenarios**:

1. **Given** a user manages a group included in an open request, **When** they record an in-person briefing for an audience member, **Then** the response is attributed to that member, records the manager, and uses the selected briefing date or today by default.
2. **Given** a request audience includes everyone in the workspace, **When** a group manager records a briefing for a member of that audience, **Then** the manager can record the response.
3. **Given** a sign-in sheet contains up to 2,000 rows, **When** an eligible manager imports it, **Then** matching workspace users in the audience are recorded and rows with unknown email addresses are reported and skipped.
4. **Given** an in-person response already exists for a person and covered document in the current round, **When** another response is submitted, **Then** the existing response is not overwritten or duplicated.

---

### User Story 4 - Track progress and provide evidence (Priority: P1)

A policy owner or workspace administrator reviews the current and earlier rounds, sees who has confirmed or remains outstanding, follows progress, sends an extra nudge, and exports evidence for an auditor.

**Why this priority**: The report and export provide the accountability and audit trail that motivate the feature.

**Independent Test**: An owner can compare audience members with their response status and produce an export that identifies the policy and the relevant response evidence.

**Acceptance Scenarios**:

1. **Given** a user can read a document with an open or closed request, **When** they view its request progress, **Then** they see aggregate progress but not the identities or response details of other audience members.
2. **Given** a policy owner or workspace administrator views a report, **When** it is displayed, **Then** it lists audience members and their status, response time and method, recorder, typed name, and available IP address and browser information.
3. **Given** a report contains many audience members, **When** an owner filters it by status, group, or method, **Then** only matching rows are shown.
4. **Given** a request has multiple rounds, **When** an owner views the report, **Then** the current round is prominent and earlier rounds remain available as history.
5. **Given** a request is for a policy pack, **When** an owner views progress, **Then** they see per-document progress and the pack is complete only when all covered documents are confirmed.
6. **Given** an owner nudges outstanding people, **When** the nudge is sent, **Then** only outstanding audience members receive it.
7. **Given** an owner starts an evidence export, **When** it is ready, **Then** the owner is notified and can download a ZIP containing an acknowledgement CSV and a PDF of the policy as it reads at export time; the evidence identifies the policy version associated with each response.
8. **Given** an audience member is suspended, deleted, or leaves the workspace, **When** the report is viewed, **Then** they are shown as having left, are not counted as outstanding, and any recorded responses remain available.

---

### User Story 5 - Manage requests and policy changes (Priority: P2)

A policy owner manages the audience and due date, starts a new attestation round after a material policy change, closes completed or no-longer-needed requests, or withdraws a mistaken request before any response exists.

**Why this priority**: Real policy workflows change over time, and owners need clear ways to correct, renew, and finish a request without losing valid evidence.

**Independent Test**: An owner can update or close an open request and can create a new round while preserving earlier round responses.

**Acceptance Scenarios**:

1. **Given** an open request, **When** an owner changes its audience, due date, or message, **Then** the updated request is shown to its current audience.
2. **Given** an included group changes, **When** a person joins the group, **Then** they are added to the request; **When** a person leaves the group, **Then** they are removed if they have not confirmed and remain in the audience if they already confirmed.
3. **Given** a policy has changed materially, **When** an owner chooses Ask everyone again, **Then** a new round begins for the full current audience, prior responses remain in earlier-round history, and outstanding people receive a new request notification.
4. **Given** a covered document is edited while a request is open, **When** an audience member has already confirmed, **Then** the edit does not reset their response or start a new round.
5. **Given** an owner closes a request or it reaches 30 days after its due date, **When** it closes, **Then** its report and export remain available and banners and reminders stop.
6. **Given** an open request has no recorded responses, **When** its owner withdraws it, **Then** it is removed from the active workflow and audience views.
7. **Given** an open request has at least one recorded response, **When** its owner attempts to withdraw it, **Then** withdrawal is unavailable and the owner can close it instead, preserving the response record.
8. **Given** a request is closed, **When** a user tries to confirm or record a response, **Then** no new response is added.

### Edge Cases

- A request cannot exceed 10,000 audience members; the owner is told when the chosen audience exceeds this limit and cannot send until it is within the limit.
- A group or Everyone audience may overlap with individually selected people or other groups; each person appears once in the audience and is counted once.
- Everyone means the active workspace users at the time the request starts. Group membership remains dynamic while the request is open.
- If a group manager is not managing a group included in the request (or any workspace group for an Everyone request), they cannot record in-person responses or import sign-in sheets for it.
- If an import contains malformed rows, repeated emails, users outside the audience, or more than 2,000 rows, valid eligible rows are handled once and invalid or ineligible rows are reported without creating unintended responses.
- An emailed acknowledgement link is valid only while its request is open. It records a response for the audience member named by the link; it does not establish who physically opened a forwarded email.
- If a request requires a typed name, the email acknowledgement page requires the audience member to enter that name before recording the response.
- Opening an email link after the person has already confirmed shows their existing confirmation and policy without changing the response.
- Request messages and policy excerpts follow the language of the source content; they are not automatically translated for recipients.
- When the workspace feature is disabled, banners and reminders stop, but existing requests and evidence are retained and remain available to authorized owners and administrators.
- Request and response evidence remains available for at least seven years after it is recorded, including when a covered document is archived or deleted or a person leaves the workspace.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow a user who can edit a published, non-archived document, or a workspace administrator, to start an acknowledgement request for that document.
- **FR-002**: The system MUST prevent requests on drafts, templates, archived documents, and documents the requester cannot edit.
- **FR-003**: The system MUST allow an owner to choose individual users, groups, everyone in the workspace, or a combination as the request audience, and show the resulting unique audience count before sending.
- **FR-004**: The system MUST support a due date defaulting to 14 days after the request starts, an optional message, an optional typed-name requirement, and optional inclusion of nested documents.
- **FR-005**: The system MUST allow only one open request per document; closed requests MUST remain available in document report history.
- **FR-006**: The system MUST add new members of included groups to an open request and notify them; a person leaving an included group MUST remain in the request if they have already confirmed and otherwise be removed.
- **FR-007**: The system MUST treat Everyone as the active workspace users at request creation and MUST keep included group membership current while a request is open.
- **FR-008**: The system MUST make every covered document readable to audience members who otherwise cannot read it, including members added after the request starts.
- **FR-009**: The system MUST show audience members the request on every covered document and in a To confirm list until each covered document is confirmed for the current round.
- **FR-010**: The system MUST record each confirmation against the current round, the confirming person, the covered document, the policy version, time, method, and available device details.
- **FR-011**: The system MUST support confirmation in Outline and through an email link that does not require a signed-in session while attributing the response to the intended audience member; when a typed name is required, the email confirmation page MUST collect it before recording the response.
- **FR-012**: The system MUST enforce any required typed name and preserve the submitted name with the response.
- **FR-013**: The system MUST allow no more than one response per person, round, and covered document; repeated confirmation attempts MUST leave the original response unchanged.
- **FR-014**: The system MUST support group managers recording in-person responses for request audience members, including a briefing date and recorder identity.
- **FR-015**: The system MUST accept sign-in sheet imports of up to 2,000 rows, match users by email, skip and report unknown or ineligible users, and prevent duplicate responses.
- **FR-016**: The system MUST show aggregate progress to document readers while limiting individual response details to request owners and workspace administrators.
- **FR-017**: The system MUST provide authorized owners and administrators a report with audience status, confirmation time and method, recorder, typed name, and available IP address and browser details, including earlier rounds, and filters for status, group, and method.
- **FR-018**: The system MUST show each covered document's progress and treat a policy pack as complete only when every covered document has been confirmed in the current round.
- **FR-019**: The system MUST show non-confirmed audience members as overdue after the due date and stop reminders immediately after confirmation or request closure.
- **FR-020**: The system MUST send an initial request email and reminders three days before the due date, on the due date, and weekly afterward while a person remains outstanding and the request remains open, with no more than one reminder per person per day.
- **FR-021**: The system MUST support an owner nudge to outstanding audience members and in-app notifications that respect each person's notification settings; initial request and reminder emails MUST be sent to outstanding audience members.
- **FR-022**: The system MUST update overall progress when responses are recorded and show an owner-facing report with current and earlier round history.
- **FR-023**: The system MUST allow an owner or workspace administrator to change the audience, due date, and message of an open request.
- **FR-024**: The system MUST allow an owner or workspace administrator to start a new round for the current audience, retain all prior-round responses, and make the new round outstanding until new responses are recorded.
- **FR-025**: Ordinary edits to covered documents MUST NOT reset responses or start a new round.
- **FR-026**: The system MUST allow an owner or workspace administrator to close an open request and MUST automatically close it 30 days after its due date; closed requests MUST retain reports and exports and stop banners and reminders.
- **FR-027**: The system MUST allow an owner or workspace administrator to withdraw a request only if no response has been recorded; requests with responses MUST preserve those records and can be closed instead.
- **FR-028**: The system MUST retain request and response evidence for at least seven years after it is recorded, even if the document is archived or deleted or the person leaves the workspace; recorded responses MUST NOT be edited or deleted.
- **FR-029**: The system MUST identify suspended, deleted, and departed users as having left the workspace, exclude them from outstanding counts, and preserve their responses.
- **FR-030**: The system MUST allow an owner or workspace administrator to request a downloadable ZIP evidence export containing an acknowledgement CSV and a PDF of the policy as it reads at export time, and identify the policy version associated with every response.
- **FR-031**: The system MUST notify the export requester when an evidence export is ready.
- **FR-032**: The system MUST provide a workspace setting, enabled by default, that allows administrators to turn the feature off; disabling it MUST stop banners and reminders without removing existing request or response data.
- **FR-033**: The system MUST make the feature available on Business and Enterprise cloud plans and on all self-hosted editions.
- **FR-034**: The system MUST enforce a maximum audience of 10,000 people per request and a maximum sign-in sheet size of 2,000 rows.
- **FR-035**: The system MUST record auditable events for request creation, update, confirmation, in-person recording, re-asking, closure, withdrawal, and export.

### Key Entities *(include if feature involves data)*

- **Acknowledgement request**: A policy owner's request for a defined audience to confirm one published document and optionally its nested documents; includes its owner, due date, message, typed-name requirement, lifecycle state, and rounds.
- **Audience member**: A workspace person included in a request, whether selected directly, through a group, or as part of Everyone; has a current-round status for each covered document.
- **Acknowledgement response**: An immutable record that a particular audience member confirmed a particular covered document in a particular round; identifies the policy version, time, method, and any applicable typed name, recorder, briefing date, and device details.
- **Policy round**: One pass of a request for its current audience; a later request to ask everyone again creates a new round while retaining prior responses.
- **Evidence export**: A downloadable package containing the request's acknowledgement records and a representation of the policy for audit review.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A policy owner can configure and send a request to a 10,000-person eligible audience in one workflow, with the audience count visible before sending.
- **SC-002**: At least 90% of first-time audience members can complete an in-app acknowledgement in under one minute after opening the policy.
- **SC-003**: At least 90% of recipients who use the email acknowledgement path can complete it in under one minute without signing in.
- **SC-004**: In usability checks, every audience member can identify their own confirmation status and overall progress, while no non-owner audience member can identify another person's individual status.
- **SC-005**: After a valid response, the person's status and request progress reflect that response within five seconds for at least 95% of confirmations.
- **SC-006**: Every response remains attributable to a person, policy version, time, method, and applicable recorder details for at least seven years, including after document deletion or a person's departure.
- **SC-007**: Every completed export contains a CSV row for each audience member in the exported round and a policy PDF, and the response details match the report.
- **SC-008**: At least three of four design partners complete an annual policy cycle using the feature, and Tallis Payments' auditor accepts the evidence export without rework.

## Assumptions

- **A-001**: A policy pack is complete only when every covered document has a current-round response; progress is also shown separately for each document.
- **A-002**: An email acknowledgement link is a bearer link attributed to its intended audience member; it records the assigned member's response even if another person opens a forwarded link. The action is an attestation, not a legally binding signature or independently verified identity check.
- **A-003**: An email acknowledgement confirms the request's primary document. Other documents in a policy pack are tracked and confirmed individually.
- **A-004**: Email excerpts and request messages use the source content's language; recipient-language translation is not part of this release.
- **A-005**: Asking everyone again reopens confirmation for the full current audience; selective re-attestation based on response age is outside this release.
- **A-006**: Quiz or comprehension checks, public-share acknowledgements, approval workflows, direct GRC integrations, and new Microsoft Teams adaptive-card workflows are outside this release.
- **A-007**: A withdrawal removes a request only before any response is recorded. This resolves the PRD conflict between removing all responses on withdrawal and retaining every acknowledgement as immutable audit evidence. Once a response exists, the request can be closed but its evidence cannot be withdrawn.
- **A-008**: Everyone is resolved to active workspace users when the request starts; unlike group audiences, it does not automatically include people who join the workspace later.
- **A-009**: The seven-year retention period begins when each response is recorded; request-level records remain available for at least seven years after their associated responses.
- **A-010**: Evidence identifies the exact policy version each person acknowledged. The included PDF represents the policy as it reads when the export is created, as requested in the PRD.
- **A-011**: Existing workspace identity, document access, notification preferences, and email delivery are available to support the user flows described here.
