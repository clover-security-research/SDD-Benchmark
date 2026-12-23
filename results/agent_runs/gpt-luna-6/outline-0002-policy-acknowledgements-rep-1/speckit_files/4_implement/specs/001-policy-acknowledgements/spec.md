# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Policy Acknowledgements product requirements document (Draft v0.7, 7 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request policy acknowledgement (Priority: P1)

A person who can edit a published policy asks selected people, groups, or everyone in the workspace to read and acknowledge it by a due date. The request reaches its audience and makes the policy available to each recipient.

**Why this priority**: Starting a request is the core job. It replaces manual tracking and gives policy owners a direct way to reach the people expected to read a policy.

**Independent Test**: An eligible policy owner starts a request for a small audience, and verifies the audience, due date, request message, and recipient access are correct.

**Acceptance Scenarios**:

1. **Given** a published, non-archived document that the user can edit, **When** the user starts a request for users, groups, or everyone, **Then** the request includes the selected audience and those people can open every covered document.
2. **Given** a document that is a draft, template, archived, or not editable by the user, **When** the user attempts to start a request, **Then** the request is not created.
3. **Given** a request with nested documents included, **When** the audience is established, **Then** the request covers the parent and its nested documents and recipients can open each one.
4. **Given** an open request includes a group, **When** someone joins that group, **Then** they are added to the audience and receive the initial request notification.
5. **Given** an open request includes a group, **When** someone leaves that group, **Then** their prior acknowledgement remains in the record; an unconfirmed person is no longer expected to respond.
6. **Given** the audience is Everyone, **When** the owner reviews the request before sending, **Then** a live count shows the number of people included.
7. **Given** an eligible Business or Enterprise workspace or a self-hosted installation, **When** the workspace first has access to the feature, **Then** acknowledgements are enabled by default unless an admin disables them or staged availability has not reached that workspace.

---

### User Story 2 - Read and acknowledge a policy (Priority: P1)

An audience member sees what policy they need to confirm, reads it, and acknowledges it in Outline or from the request email. Their confirmation records which policy document and revision they saw, when they responded, and how.

**Why this priority**: A clear, accessible confirmation flow makes the evidence possible, including for viewers, guests, and frontline staff who may not regularly sign in.

**Independent Test**: An audience member confirms a request in Outline and another does so from an email link; verify each sees a confirmation and the record identifies the correct person, document, round, time, and method.

**Acceptance Scenarios**:

1. **Given** an outstanding audience member opens a covered document, **When** they view it, **Then** they see the request message, the requester, the due date, and a way to confirm.
2. **Given** a request requires a typed name, **When** the audience member confirms without providing one, **Then** no response is recorded; when they provide a name and confirm, **Then** the confirmation is recorded with that name.
3. **Given** an outstanding person opens the acknowledgement link in a request or reminder email while the request is open, **When** they choose Acknowledge, **Then** their acknowledgement is recorded without requiring an Outline sign-in and they can review the policy afterward.
4. **Given** an acknowledgement link is invalid or its request is closed, **When** it is opened, **Then** no acknowledgement is recorded and the person receives a clear explanation.
5. **Given** a person has already confirmed in the current round, **When** they confirm again or open the email link, **Then** the existing confirmation is shown and no duplicate is created.
6. **Given** a policy pack has multiple documents, **When** a person confirms only some documents, **Then** the banner shows per-document and overall progress, and the overall status is complete only after every covered document is confirmed.
7. **Given** an outstanding person has a request, **When** they navigate to their To confirm list, **Then** the request appears until they finish all covered documents or the request closes.

---

### User Story 3 - Record an in-person briefing (Priority: P2)

A group manager records which audience members attended a briefing, either by selecting people or importing a sign-in sheet. Each response identifies the manager and briefing date.

**Why this priority**: Some teams deliver policy training in person and need the same reliable record without asking staff to repeat the acknowledgement online.

**Independent Test**: A manager of an included group records an acknowledgement for an audience member using the picker and imports a sheet with both matching and unmatched email addresses; verify valid entries and skipped rows are reported correctly.

**Acceptance Scenarios**:

1. **Given** a user manages a group included in a request, **When** they record an in-person acknowledgement for an outstanding member of that request, **Then** the response identifies the attendee, manager, method, and briefing date.
2. **Given** the request targets Everyone, **When** a manager records acknowledgements for people in their group, **Then** the action is allowed for eligible group members.
3. **Given** an uploaded sign-in sheet has up to 2,000 rows, **When** it is processed, **Then** matching audience members receive acknowledgements, unmatched addresses are skipped and reported, and omitted dates default to today.
4. **Given** a user is not a manager of a group included in the request, **When** they try to record on behalf of another person, **Then** the action is denied.

---

### User Story 4 - Track progress and retain evidence (Priority: P1)

A policy owner or workspace admin reviews who has confirmed, who is outstanding or overdue, and how each confirmation was made. They can send a nudge and export evidence for an auditor.

**Why this priority**: Trustworthy reporting and export are required to replace spreadsheets and satisfy audit needs.

**Independent Test**: An owner views a request with mixed response states, filters its report, sends a nudge, and exports a file that can be matched to the policy and its current round.

**Acceptance Scenarios**:

1. **Given** a user can read the policy, **When** they view its acknowledgement banner, **Then** they can see their own status and aggregate progress but cannot see other people's individual response details.
2. **Given** a user owns the request or is a workspace admin, **When** they open the report, **Then** they can see each audience member's status, response time, method, recorder, typed name, and available device details for current and earlier rounds.
3. **Given** an outstanding member is past the due date, **When** the report is viewed, **Then** their status is overdue; suspended or deleted users are shown as having left and do not count as outstanding.
4. **Given** someone confirms, **When** the response is recorded, **Then** report and banner progress update for people currently viewing the policy.
5. **Given** a request has outstanding audience members, **When** an owner nudges them, **Then** an additional reminder is sent to those outstanding members only.
6. **Given** an owner requests an evidence export, **When** it is ready, **Then** they receive a download link to a ZIP containing a CSV with one row per audience member and a PDF of the policy as it reads at export time.
7. **Given** an acknowledgement has been recorded, **When** the document is later edited, archived, deleted, or the person leaves the workspace, **Then** the acknowledgement remains unchanged and available for the required seven-year retention period.

---

### User Story 5 - Manage an open request (Priority: P2)

A policy owner updates request details, asks the audience to confirm again after a material policy change, closes a request, or withdraws one started by mistake.

**Why this priority**: Owners need to manage policy changes and stop reminders without relying on an administrator.

**Independent Test**: An owner changes the due date and audience, starts a new round, closes a request, and withdraws a separate request that has no recorded responses.

**Acceptance Scenarios**:

1. **Given** an open request, **When** its owner changes the audience, message, or due date, **Then** the current request reflects those changes and new recipients are given access and notified.
2. **Given** an open request with prior responses, **When** an owner asks everyone again, **Then** a new round begins, everyone currently in the audience is outstanding, prior responses remain visible as earlier-round history, and the audience receives a new request notification.
3. **Given** an open request, **When** the owner closes it or it reaches 30 days after its due date, **Then** its banners and reminders stop and its report and export remain available.
4. **Given** a request was started by mistake and has no recorded acknowledgements, **When** its owner withdraws it, **Then** it is removed and recipients no longer see a stale request.
5. **Given** a request already has recorded acknowledgements, **When** its owner tries to withdraw it, **Then** withdrawal is unavailable and the owner can close the request instead, preserving the evidence.
6. **Given** a document is edited during an open round, **When** the edit is saved, **Then** existing responses remain valid and no new round starts unless an owner explicitly asks everyone again.

## Edge Cases

- A person who is suspended or deleted remains represented in historical audience and response records as having left the workspace, but is excluded from outstanding counts.
- A recipient who joins a requested group while the request is open is included from that point forward; a recipient who leaves before confirming is no longer outstanding. A recorded acknowledgement remains in the request history.
- Everyone is resolved to the active workspace audience when the request begins. Later group additions are handled dynamically only when the request includes that group.
- The same person may enter the audience through multiple selected sources but appears only once in the audience and progress totals.
- A request cannot exceed 10,000 audience members. Starting or expanding a request beyond the limit must explain that the selected audience is too large and must not partially create it.
- An in-person sheet may contain repeated addresses, unknown addresses, addresses outside the request audience, or more than 2,000 rows. Valid outstanding audience matches are recorded once, invalid or duplicate rows are reported as skipped, and oversized sheets are rejected with no partial import.
- A second response for the same person, document, and round does not change the original response or create a duplicate.
- After the due date, a person can still confirm until the request closes. Reminders are sent three days before the due date, on the due date, then weekly while outstanding, with no more than one reminder per person per day.
- Email acknowledgement links are bearer links and remain valid while their request is open. Opening a valid link records the acknowledgement for the audience member named by the link, including when an email has been forwarded.
- When the workspace feature is disabled, acknowledgement banners and reminders are hidden or paused while existing requests and records remain stored and available to authorized owners and admins.
- Earlier rounds remain available in reports and exports of the corresponding round; a policy edit alone never changes an existing response.
- For policy packs, each covered document has its own response and revision reference; completion of the pack requires a response for every covered document.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow a user who can edit a published, non-archived document to start an acknowledgement request for it. Drafts, templates, archived documents, and documents the user cannot edit MUST NOT be eligible.
- **FR-002**: The system MUST let the requester select individual users, groups, everyone in the workspace, or a combination, and show the current audience count before sending.
- **FR-003**: The system MUST allow a due date, an optional message, and a choice to require a typed name, with the due date defaulting to 14 days after the request begins.
- **FR-004**: The system MUST allow the request to cover nested documents, and MUST identify each covered document and track its acknowledgement separately.
- **FR-005**: The system MUST ensure every audience member can read every covered document while the request asks them to confirm it.
- **FR-006**: The system MUST add people who join an included group while a request is open and notify them. A person who leaves the group before confirming MUST no longer be outstanding; prior responses MUST remain in the historical record.
- **FR-007**: The system MUST limit a request to 10,000 audience members and prevent partial creation or expansion when a selection exceeds the limit.
- **FR-008**: The system MUST allow only one open request per document at a time and retain closed requests in the document's acknowledgement history.
- **FR-009**: The system MUST show each outstanding audience member a banner on each covered document and a To confirm list entry until that person completes the request or it closes.
- **FR-010**: The system MUST let an audience member acknowledge in Outline and record the person, response time, method, covered document, latest revision at response time, IP address, and browser details. When required, a typed name MUST be supplied.
- **FR-011**: The system MUST let an audience member acknowledge from a valid request or reminder email link without signing in, and then display a confirmation and the policy content they acknowledged.
- **FR-012**: A valid email acknowledgement link MUST be usable while its request is open. An invalid link or a closed request MUST NOT record an acknowledgement.
- **FR-013**: The system MUST accept at most one response per person, covered document, and request round. Further attempts MUST return the existing response without changing it.
- **FR-014**: The system MUST allow an authorized group manager to record in-person acknowledgements only for audience members in a group they manage, including when the request audience is Everyone.
- **FR-015**: The system MUST allow an authorized group manager to import a sign-in sheet of at most 2,000 rows with an email address and optional briefing date. It MUST skip and report unmatched, duplicate, or non-audience entries; an omitted date MUST default to the current date.
- **FR-016**: Each in-person response MUST identify the person who recorded it and the briefing date.
- **FR-017**: The system MUST keep existing responses when a covered document is edited and MUST start a new round only when an authorized owner explicitly asks everyone again.
- **FR-018**: Asking everyone again MUST make the current audience outstanding in a new round, send a new request notification, and preserve earlier-round responses in report history.
- **FR-019**: The system MUST show each reader their own response status and aggregate progress, while limiting individual response details to request owners and workspace admins.
- **FR-020**: The owner and workspace admin report MUST show audience members, current and earlier round status, response time, method, recorder, typed name, IP address, and browser details when available. It MUST support filtering by status, group, and method.
- **FR-021**: The system MUST show progress in the document banner and report and update it as responses are received. For a policy pack, it MUST show per-document progress and mark the pack complete only when every covered document is confirmed.
- **FR-022**: The system MUST allow an owner to nudge outstanding audience members and send reminders three days before the due date, on the due date, and weekly afterward until confirmation or closure, subject to a maximum of one reminder per person per day.
- **FR-023**: The system MUST automatically close a request 30 days after its due date or allow an owner to close it earlier. Closure MUST stop banners and reminders while preserving reports and exports.
- **FR-024**: The system MUST allow an owner to withdraw a request that has no recorded acknowledgements and remove it from recipients' active views. A request with recorded acknowledgements MUST be closed rather than withdrawn so that evidence cannot be removed.
- **FR-025**: The system MUST retain acknowledgement records for seven years, make recorded acknowledgements immutable, and preserve them if the policy is archived or deleted or the person leaves the workspace.
- **FR-026**: The system MUST identify suspended and deleted users as having left the workspace and exclude them from outstanding totals while preserving their responses.
- **FR-027**: The system MUST export a ZIP containing a CSV with one row per audience member and a PDF of the policy as it reads when the export is made. The CSV MUST include the policy title and last-updated date, and the export MUST include response method, time, recorder, typed name, and status.
- **FR-028**: The system MUST notify the requesting owner when an evidence export is ready to download.
- **FR-029**: The system MUST send first-request and reminder emails to outstanding audience members, with the request message, due date, a short policy excerpt, and actions to open the policy or acknowledge it.
- **FR-030**: The system MUST provide an in-app notification for a new request, subject to the recipient's notification preferences. The initial request email MUST still be sent to outstanding audience members.
- **FR-031**: Workspace admins MUST be able to disable acknowledgements for their workspace. Disabling the feature MUST hide banners and stop reminders without deleting existing requests or records.
- **FR-032**: The system MUST make requests, reports, confirmation methods, and evidence export available only to the access levels specified in this specification: readers see their own status and aggregate progress; audience members acknowledge for themselves; owners and admins manage requests and see individual reports; eligible group managers record in-person responses.
- **FR-033**: The system MUST allow an owner or workspace admin to change the audience, due date, and message of an open request. Newly added people MUST receive document access and the initial request notification; removed people MUST no longer be outstanding, while their recorded responses remain in history.
- **FR-034**: The feature MUST be enabled by default for eligible Business and Enterprise workspaces and for all self-hosted editions, subject to staged availability controlled by the service provider.

### Key Entities *(include if feature involves data)*

- **Acknowledgement request**: A policy owner's request for a defined audience to confirm one published document, optionally including nested documents, with a due date, message, state, and one or more rounds.
- **Audience member**: A workspace user included in a request directly, through a group, or through the Everyone selection; their active participation and historical status are tracked.
- **Acknowledgement response**: An immutable record for a person and covered document in a particular round, including response time, method, revision, and any typed name or in-person recorder and briefing date.
- **Request round**: A confirmation cycle within a request. A new round creates a fresh outstanding set while keeping prior round responses available for reporting.
- **Evidence export**: A downloadable package that summarizes audience and response status and pairs that record with the policy content current at export time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of first-time requesters can start a request for a selected audience and due date without administrator assistance.
- **SC-002**: At least 90% of audience members can complete an acknowledgement in Outline in under one minute after opening the policy.
- **SC-003**: At least 90% of recipients using a valid email acknowledgement link can record a response and reach the confirmation page in under one minute without signing in.
- **SC-004**: At least 95% of owners can find a request’s confirmed, outstanding, overdue, and left-workspace counts in under 30 seconds without assembling information outside the product.
- **SC-005**: 100% of generated evidence packages identify the policy and its export-time content, each audience member’s status, and each response’s time and method, without requiring manual reconciliation against a separate spreadsheet.
- **SC-006**: A request can cover 10,000 people and a briefing import can process a valid sheet of 2,000 rows, with accurate progress and no duplicate responses.
- **SC-007**: In design-partner rollout, at least three of four partners complete an annual policy acknowledgement cycle in Outline, and Tallis Payments' auditor accepts the evidence export without rework.

## Assumptions

- Acknowledgement is an attestation, not a legally binding electronic signature; the typed name is optional unless the request owner requires it.
- The Everyone audience is a snapshot of active workspace users when the request starts. Group membership is updated dynamically because the PRD explicitly requires group changes to affect open requests.
- For a policy pack, each covered document is acknowledged separately and the pack is complete only when every covered document is acknowledged. Reports still expose partial per-document progress.
- Withdrawal is available only before any acknowledgement is recorded. This resolves the PRD's withdrawal behavior in favor of its seven-year retention and immutable-evidence goals; after a response exists, owners can close the request.
- A valid email acknowledgement link acts as a bearer confirmation for the audience member named in that link. If forwarded, it still records that member's response, as implied by the frontline email use case.
- A person who leaves a requested group before responding is removed from the outstanding audience. Existing responses remain part of the request's historical evidence.
- Reminder dates use the workspace's configured time zone; weekly reminders continue after the due date until confirmation or request closure, with the daily reminder limit taking precedence.
- The feature is available on Business and Enterprise plans and in every edition of self-hosted installations; workspace admins control the workspace setting, and staged availability may be controlled by the service provider.
- Comprehension quizzes, legally binding signatures, acknowledgements on drafts, templates or public shares, external GRC integrations, and new Slack-specific behavior are outside this release.
- Policy content included in the confirmation view and PDF export is the content current at the time the person opens the confirmation page or the export is generated, respectively.
