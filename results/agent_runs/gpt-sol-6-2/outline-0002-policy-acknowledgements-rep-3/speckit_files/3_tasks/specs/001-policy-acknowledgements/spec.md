# Feature Specification: Policy Acknowledgements

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Policy Acknowledgements PRD, draft v0.7, for Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and confirm a policy (Priority: P1)

A policy editor requests acknowledgements without involving an admin. A recipient reads and confirms the policy in Outline.

**Why this priority**: The owner and recipient can complete a policy cycle in the same workspace.

**Independent Test**: Send a request to a group and an explicitly selected guest, then confirm as the guest on a phone.

**Acceptance Scenarios**:

1. **Given** an eligible document, **when** its editor selects overlapping people and groups, **then** the dialog previews the distinct audience and defaults the due date to 14 days away. Sending once makes the request visible to each recipient and delivers one initial email per person.
2. **Given** a request requiring a typed name, **when** a recipient confirms, **then** a nonblank name is required, the banner shows the confirmation date, progress updates, and repeating the action returns the original evidence.
3. **Given** a policy pack, **when** a recipient confirms one chapter, **then** they see partial progress and a link to the next outstanding document. The request stays in To confirm until all covered documents are confirmed.
4. **Given** an open group request, **when** an eligible user joins the group, **then** they become outstanding and get the initial email once. If a new recipient lacks document access and the owner cannot grant it, that person sees no policy content and the owner sees the access issue.

### User Story 2 - Confirm from email and stop reminders (Priority: P1)

A frontline worker uses the email on a phone without signing in.

**Why this priority**: Workers on phones or shared devices need a short, accessible path to confirm.

**Independent Test**: Open a request email from a signed-out phone and confirm, then advance past the next reminder slot.

**Acceptance Scenarios**:

1. **Given** a valid email invitation, **when** the recipient opens it, **then** they can read the covered policy version without signing in. Evidence is recorded only after they explicitly confirm and provide a name when required.
2. **Given** an automated link preview or an invitation from an earlier round, **when** the link is opened, **then** no acknowledgement is recorded for the current round.
3. **Given** an outstanding recipient and an eligible reminder date, **when** scheduled and manual reminders coincide, **then** at most one reminder is sent that day. After completion or closure, reminders stop.

### User Story 3 - Record an in-person briefing (Priority: P2)

A group manager records attendance from a picker or a sign-in sheet.

**Why this priority**: Shift leads need evidence for briefings delivered away from a desk.

**Independent Test**: Record attendance for a covered chapter using a sheet with eligible, unknown and out-of-group addresses.

**Acceptance Scenarios**:

1. **Given** a manager of an eligible group, **when** they submit selected attendees or a valid sheet, **then** eligible group members receive evidence with the manager, covered document, recording time and briefing date.
2. **Given** a sheet with mixed eligibility, invalid dates and duplicate entries, **when** imported, **then** valid entries are recorded once and the manager receives row-level outcomes for the rest.

### User Story 4 - Manage rounds and deliver evidence (Priority: P1)

Owners and admins follow progress and deliver an evidence file an auditor can use independently.

**Why this priority**: Adoption depends on linking each confirmation to the policy text it covered.

**Independent Test**: Confirm a policy, reissue after an edit, close the request, delete the source document and export evidence from retained history.

**Acceptance Scenarios**:

1. **Given** an acknowledgement and a subsequent edit, **when** the owner asks everyone again, **then** eligible recipients are outstanding in the new round, receive a fresh invitation, and prior evidence remains in earlier rounds.
2. **Given** the edits and eventual deletion of the source document, **when** an authorized owner exports, **then** the emailed download contains audience and status evidence and the exact retained policy versions referenced by the records.
3. **Given** a document reader and a report administrator, **when** both view live progress, **then** both see aggregate counts and only the administrator can see other recipients’ evidence or export it.
4. **Given** an erroneous request with responses, **when** it is withdrawn, **then** active prompts stop and retained evidence is available only through authorized history.

### Edge Cases

- Simultaneous creation attempts on overlapping covered documents produce at most one open request per document. Initial access failures prevent the request from being sent.
- Concurrent app, email and briefing submissions for the same recipient, round and document preserve the first recorded response. A stale submission across a round change requires a fresh invitation or refreshed document view.
- Removing one audience source preserves eligibility through other sources. Departures and removals stop future reminders when no eligibility remains. Prior responses remain available in history.
- Incorrect, expired, revoked or superseded invitations show a generic error without revealing recipient details or policy text. A repeat action on a valid completed invitation shows the existing confirmation.
- Oversized sign-in sheets are rejected before any rows are recorded. Unknown addresses, ambiguous matches, malformed dates and ineligible users are skipped and reported.
- Turning the workspace feature off suspends participation and delivery while report history and evidence remain available to authorized users. Expired requests close even while delivery is paused.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Document editors and workspace admins can start requests on published, non-archived documents they can read. Drafts, templates and public shares are ineligible. A document can belong to at most one open request, whether it is the root or a chapter.
- **FR-002** — Owners can select individual workspace users, groups or Everyone, including active members, viewers and guests. The dialog previews the distinct count, accepts a due date, optional message, typed-name requirement and optional inclusion of published, non-archived descendants. A request accepts 1–10,000 recipients.
- **FR-003** — Sending a request requires read access for each recipient on each covered document. Additional view access requires the acting owner’s existing sharing authority, is visible in the document’s sharing controls and is attributed to the authorizing owner. Later additions follow the same checks. When later enrollment fails because of access or capacity, the owner sees who could not be enrolled and why. No invitation or excerpt is sent for an incomplete enrollment.
- **FR-004** — Open requests follow selected group membership changes and active workspace membership for Everyone. Additions get outstanding tasks and one initial email. Removals preserve confirmed evidence and cancel incomplete obligations if no other source applies. Owners can update audience, message and due date while open. Suspended or deleted users are labeled Left the workspace and excluded from active progress and reminders.
- **FR-005** — Recipients see the owner, due date, optional message, aggregate progress and their own state on covered documents. To confirm lists incomplete requests. Each covered document requires a separate acknowledgement. Pack progress shows completed documents and points to the next outstanding chapter. A recipient counts as confirmed for the pack once all covered documents are confirmed. Progress counts currently eligible recipients only.
- **FR-006** — The app records an explicit attestation from the eligible signed-in recipient, requires a nonblank typed name where configured, and shows the confirmation date. An immutable response binds the recipient, request, round, covered document, exact presented policy version, method and recording timestamp. Self-confirmations also capture the typed name when supplied, IP address and user agent. Duplicate submissions return the first response.
- **FR-007** — Initial and reminder emails include the due date, owner message when present, up to 600 characters of policy text in its source language, Open policy and Acknowledge. The Acknowledge entry point opens a mobile-friendly, signed-out view of the specific covered policy and requires an intentional confirmation. Each invitation is limited to its intended recipient, covered document and round while eligible and open. Confirmation shows the exact policy text and recorded result. Passive email scanning cannot record evidence. Owners can revoke and reissue an exposed or misdirected invitation.
- **FR-008** — Send scheduled reminders three days before the due date, on the due date and every seven days thereafter while outstanding and open. Owners can nudge outstanding recipients. Limit scheduled and manual reminders together to one per recipient per request per workspace calendar day. Send initial requests and eligible reminders by email regardless of notification preferences. Initial in-app and existing chat notifications respect recipient preferences.
- **FR-009** — A group manager can record attendance only for current members of a managed group that is among the selected groups or covered by Everyone, and only while those users are eligible for the request. The picker and CSV import record one covered document per operation. CSV accepts up to 2,000 data rows with email and optional briefing date. Let the manager identify the retained version covered by the briefing, defaulting to the issued version. Store the recording manager and date of briefing, defaulting to today, separately from the recording time. Mark evidence as in person and attribute any captured device details to the recorder.
- **FR-010** — Ordinary edits leave confirmations and rounds intact. Owners can ask everyone again on an open request, with a future due date, to start a fresh round for currently eligible recipients. Keep earlier rounds, reset current progress and send fresh invitations. Historical evidence and previously recorded versions remain accessible.
- **FR-011** — Report is available to authorized owners and workspace admins and lists all audience members by round, with earlier rounds collapsed by default. Show current or final status (Confirmed, Outstanding, Overdue, Left the workspace, or Removed), response time, method, recorder, typed name, IP address and user agent where available. Provide filters by status, group and method and individual chapter progress for packs. Aggregate progress updates without page reload. Closed rounds preserve their final outcomes.
- **FR-012** — Document readers can see aggregate progress on documents they can read. Recipients can see their own participation and evidence. Identifiable responses and device details are restricted to authorized reporting users and the person’s own evidence. Managers see only the eligible roster and outcomes needed for their briefing. Apply these rules to all interfaces, live updates and supported assistant actions for listing, viewing and confirming requests.
- **FR-013** — Owners can request a background ZIP export and receive a download link by email when ready. Recheck report access at download. Include acknowledgements.csv with each retained round, audience member and covered document, containing name, email, status, response time, method, recorder, typed name and version reference. Include title and revision date for each referenced policy and a PDF for each distinct evidenced version, named policy.pdf when there is only one. Include the round’s issued version for an unconfirmed document and identify it as issued evidence.
- **FR-014** — Owners can close an open request manually. Requests close automatically 30 calendar days after the due date. Withdrawal cancels a mistaken request and labels it Withdrawn in restricted history. Closure and withdrawal end prompts, invitation actions and reminders while preserving reports and exportable evidence.
- **FR-015** — Keep each acknowledgement and its associated policy text and reporting context immutable and retrievable for at least seven years from recording, including after user departure, withdrawal, and source archival or deletion. Retained history is available to workspace admins and authorized owners through a workspace report history when the document is no longer available.
- **FR-016** — Offer the feature on Business and Enterprise cloud plans and all self-hosted editions. Cloud rollout can be staged. The workspace setting defaults to on when eligible. Workspace admins can disable it, stopping new requests, confirmations and outbound reminders and hiding participation UI while retaining reporting.
- **FR-017** — Log creation, updates, confirmation method, in-person recording, reissue, closure, withdrawal and export in the workspace audit log. Track requests started per active workspace, median time to 90% completion, method share, reminder emails per confirmation and exports per closed request.

### Key Entities

- **Acknowledgement request** — Owner, workspace, root policy, covered documents, audience selection, due date, message, typed-name rule and lifecycle.
- **Audience membership** — Recipient identity, selection sources, periods of eligibility and removal or departure status.
- **Round** — An issuance of the request with its document versions at issuance, audience history, due date and outcomes.
- **Covered policy version** — Title, revision date and retained text that was issued or presented for acknowledgement.
- **Acknowledgement** — Immutable evidence for a recipient, round and covered document, with version, method, time and applicable attestation and briefing details.
- **Invitation and reminder** — Scoped access to a recipient’s pending action and delivery history for each scheduled or manual reminder.
- **Evidence export** — Authorized bundle of retained audience outcomes and policy versions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of frontline pilot participants complete a standard signed-out email acknowledgement on their first attempt in under one minute, measured from opening the email action after reading.
- **SC-002** — A single request supports 10,000 distinct recipients and a sign-in sheet supports 2,000 data rows. Every valid import row is accounted for as recorded, already confirmed or skipped with a reason.
- **SC-003** — In acceptance checks, 100% of exported confirmations resolve to the exact retained text and identify who confirmed, when and how, including after closure, withdrawal, source deletion or departure.
- **SC-004** — Reminder checks show zero duplicate reminders per request, recipient and day and zero new reminders to completed recipients or closed requests.
- **SC-005** — At least 40% of confirmations in frontline workspaces use email. Three of four design partners complete an annual policy cycle in Outline, Tallis’s auditor accepts the export without rework, and zero P1 bugs remain open at GA.

## Assumptions

- Evidence integrity takes precedence over destructive withdrawal and exporting the latest live document. Withdrawal preserves restricted history, and export uses version-specific evidence across all rounds. After source deletion, the original owner retains reporting access while active and authorized by the workspace.
- The email path requires an explicit action after opening the message link. A recipient can forward it to another device for their own use. A forwarded invitation is not a delegation mechanism. If an invitation is exposed or misdirected, owners can revoke and reissue it without changing the recipient or prior evidence.
- App and email evidence captures the version presented to the recipient. For a briefing, the manager selects the retained version shown at the briefing, defaulting to the version issued for that round. Typed names apply to self-confirmation, while the manager’s identity supplies the attribution for in-person records.
- Pack membership is fixed at request creation. Each round preserves the version issued for every covered document. Pack emails consolidate pending documents into one message, with individual acknowledgement actions. Policy owners can close and create a replacement request if the pack composition changes.
- Only authorized ordinary sharing grants access. Request enrollment does not override sharing boundaries. Existing sharing controls govern continued document access after a request ends or membership changes. Removing the last audience source preserves confirmed members as historical entries and stops incomplete obligations. Active progress uses only currently eligible recipients.
- Dates use the workspace calendar, with UTC as a fallback. The due date is inclusive, and overdue status starts the following day. Closed rounds keep their final status. Manual nudges share the reminder cap, and missed reminder slots are not replayed after re-enabling the feature.
- Planned cloud stages are internal rollout, design-partner beta on 18 February 2027 and eligible GA on 6 April 2027. The scope excludes legal signatures, quizzes, publication approvals, selective re-attestation, GRC integrations, recipient-language excerpt translation and dedicated Slack or Microsoft Teams workflows.
- Delivery depends on existing workspace users, groups, document sharing and email delivery. Pilot targets require design-partner participation and an auditor review.
