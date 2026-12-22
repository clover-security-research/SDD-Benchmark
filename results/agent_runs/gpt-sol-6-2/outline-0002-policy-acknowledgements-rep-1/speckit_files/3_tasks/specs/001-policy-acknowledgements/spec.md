# Feature Specification: Policy Acknowledgements

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Policy Acknowledgements PRD v0.7 for Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and confirm a policy in Outline (Priority: P1)

A policy owner asks a defined audience to read a published policy. A recipient finds it in To confirm and attests to reading it.

**Why this priority**: This is the core workflow for owners and recipients.

**Independent Test**: Start a request as a non-admin editor and complete it as a viewer.

**Acceptance Scenarios**

1. **Given** an eligible document, **when** the editor selects overlapping users and groups, **then** the dialog shows a deduplicated count and a default due date 14 days away.
2. **Given** an assigned viewer or guest without access, **when** the request starts, **then** they can open every authorized covered document, see the request, and confirm.
3. **Given** a pack requiring typed names, **when** a recipient confirms one chapter, **then** a blank name is rejected, a valid confirmation advances chapter progress, and the pack stays in To confirm until complete.
4. **Given** an ordinary reader and an owner viewing the same document, **when** someone confirms, **then** both see updated totals without reloading and only the owner sees the respondent's details.

### User Story 2 - Confirm from a phone without signing in (Priority: P1)

A frontline recipient opens an email, reads the assigned policy, and confirms without signing in.

**Why this priority**: This reaches staff who seldom use Outline or work on shared devices.

**Independent Test**: Complete a request from its email in a signed-out phone browser.

**Acceptance Scenarios**

1. **Given** an active assignment, **when** the recipient opens the email link, **then** they can read the covered text and explicitly confirm, entering their name if required.
2. **Given** an email preview or automated link check, **when** it loads the link, **then** no acknowledgement is recorded.
3. **Given** a completed assignment, **when** the next scheduled reminder runs, **then** the recipient receives no reminder.
4. **Given** a closed request or superseded round, **when** someone follows its email link, **then** the page reports that the link is inactive and reveals no policy text.

### User Story 3 - Record a group briefing (Priority: P2)

A group manager records attendance using a picker or imports a sign-in sheet.

**Why this priority**: Shift leads need to document briefings where staff read together.

**Independent Test**: Record attendance for a participating group using each input method.

**Acceptance Scenarios**

1. **Given** a manager of an eligible group, **when** they submit eligible recipients and a covered document, **then** the report shows in-person confirmation, the recorder, and the briefing date.
2. **Given** a sheet containing an unknown email, an out-of-group recipient, a malformed date, a duplicate and a valid row, **when** the manager imports it, **then** valid attendance is recorded once and skipped rows have actionable reasons.
3. **Given** a request for Everyone, **when** a manager opens the picker, **then** it shows only eligible recipients in groups they manage.

### User Story 4 - Manage rounds and export evidence (Priority: P1)

An owner tracks confirmations privately, requests fresh attestations after a material change, and supplies auditors with evidence tied to policy versions.

**Why this priority**: Auditors need to match attestations to the text people actually confirmed.

**Independent Test**: Confirm a policy, edit it, start another round, withdraw it, and export the earlier evidence.

**Acceptance Scenarios**

1. **Given** a confirmed recipient, **when** the document is edited, **then** their response stays intact and only outstanding recipients receive reminders. When the owner asks everyone again, the eligible audience starts outstanding and the prior round stays visible.
2. **Given** a request with responses spanning multiple revisions, **when** an owner exports evidence, **then** the ZIP identifies each confirmed version and includes its matching text, even after policy deletion or user departure.
3. **Given** a request started in error, **when** an owner withdraws it, **then** confirmations and reminders end, active views clear, and authorized historical reporting retains an explicit withdrawn status and existing evidence.

### Edge Cases

- Simultaneous confirmations for the same person, round and document return the first response without changing its attribution or timestamp.
- A recipient leaving one group remains eligible through another matching source. If all sources are removed, existing evidence survives and further confirmation or delivery stops until they are assigned again.
- Suspended or deleted users appear as Left the workspace, keep earlier evidence, and are excluded from active progress totals and reminders.
- A due-date change applies to future reminders and automatic closure. Rescheduling and manual nudges still respect the daily send limit.
- An inaccessible pack document that the requester cannot share blocks creation or addition for the affected scope and explains the missing permission. The system avoids sending an invitation for unreadable content.
- A link invalidated by closure, withdrawal, reassignment, feature disablement or a new round cannot create a response. If an assignment is restored, a fresh link is sent.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Allow document editors and workspace admins to start and manage requests on published, non-archived documents and view their reports and exports. Exclude drafts, templates and public share pages. Permit one open request per root document.
- **FR-002**: Allow owners to select individuals, groups or Everyone, including active members, viewers and guests. Show the distinct recipient count and require 1–10,000 recipients at creation. Apply the same upper bound to later additions and surface any pending group additions that exceed it.
- **FR-003**: Offer a default due date of 14 days, an optional message and typed-name requirement, and the option to include published, non-archived, non-template descendants in a pack. Let owners change audience, due date and message while open.
- **FR-004**: Give each eligible recipient read access through ordinary document sharing for each covered document they cannot already open, subject to the requester's existing ability to grant that access. Show these shares in the sharing panel. Apply the same rules when members join selected groups or otherwise enter the audience while open. Preserve prior-round rosters and response evidence.
- **FR-005**: Show assigned recipients a banner on every covered document and an outstanding request in To confirm until they finish. Show confirmed date after attestation. For packs show personal chapter progress and a link to the next outstanding chapter. Show overall progress live on the banner and report.
- **FR-006**: Record the attesting recipient, method, capture time, covered document and exact version displayed or identified for the attestation. For self-service confirmations capture IP address and browser information, and require a nonblank typed name if configured. Accept one immutable response per person per round per covered document. Reject confirmation for an ineligible person, document or round.
- **FR-007**: Send an invitation when a round opens or a person is added, and reminders three days before the due date, on the due date and weekly afterward. Include due date, owner message when present, up to 600 characters of the policy, Open policy and Acknowledge. Stop delivery when the recipient finishes or loses eligibility, or when the request or feature becomes inactive. Deduplicate reminder sends and cap manual and scheduled reminders together at one per recipient per request per day. Send request inbox and existing chat notifications according to recipient settings and send acknowledgement emails independently of notification preferences.
- **FR-008**: Permit signed-out email confirmation by the intended recipient through an expiring invitation valid at most for the open round. Require deliberate confirmation after the policy is displayed and apply the same typed-name rule as in Outline. Keep a confirmation page with the version acknowledged available while the invitation remains valid. Bind use to the assigned recipient and covered scope. Deny stale, invalid or revoked invitations without revealing private policy text.
- **FR-009**: Allow managers of participating groups, or any workspace group for Everyone, to record in-person attendance only for currently eligible recipients they manage. Support a picker and CSV with up to 2,000 data rows, an email column and an optional date. Skip and report invalid, duplicate and unauthorized rows. Record the recorder and briefing date, defaulting to today, and record capture time separately. Apply the action to explicitly selected covered documents.
- **FR-010**: Preserve confirmations after ordinary edits. Allow an owner to start a new round on the same request, with new invitations for the current eligible audience, a fresh due date, and earlier rounds available in the report.
- **FR-011**: Show owners and admins one row per audience member per round with Confirmed, Outstanding, Overdue or Left the workspace status, plus removal status where applicable. Show response time, method, recorder, typed name, IP address and browser information where applicable. Include per-document pack details and filter by status, group and method. Let owners nudge outstanding recipients. Keep earlier rounds collapsed by default.
- **FR-012**: Restrict reader-facing views and live updates to request information, aggregate progress and the requesting recipient's own status. Provide managers only the recipient details needed to select and record within their authorized group. Apply the same permission and disclosure rules across interactive, integration and live views, including supported assistant actions to list, inspect and confirm requests.
- **FR-013**: Build a background evidence ZIP and email the requesting owner or admin a protected download link. Include acknowledgements.csv with name, email, status, acknowledgement time, method, recorder, typed name and version mapping, plus document title and last-updated date for each included version. Include policy.pdf for the current export-time policy and PDF copies of the exact versions attested where they differ. Include every covered document in a pack. Allow authorized export of current and earlier rounds, including closed and withdrawn requests.
- **FR-014**: Close automatically 30 days after the due date or immediately on owner action. Remove active banners, pending entries and reminders on close or withdrawal. Keep both states in authorized history, clearly labeled, and retain immutable acknowledgement evidence and necessary identity and version context for seven years from capture, including after withdrawal, document archive or deletion, or user departure. Give admins access to retained evidence independently of the original document.
- **FR-015**: Offer the feature on cloud Business and Enterprise and all self-hosted editions. Support staged cloud eligibility and an admin-controlled setting under Settings → Features, on by default when eligible. When off, hide active surfaces and suspend new requests, confirmations and reminders while retaining authorized history and exports.
- **FR-016**: Audit creation, updates, confirmations with method, in-person recording, reasking, closure, withdrawal and exports for workspace admins. Measure requests per active workspace, median time to 90% completion, method share, reminder emails per confirmation and exports per closed request.

### Key Entities *(include if feature involves data)*

- **Request** — Root policy, covered documents, owner, audience rules, message, due date, typed-name setting and lifecycle state.
- **Audience assignment** — Recipient, qualifying sources, eligibility and delivery history. A round roster preserves reporting context.
- **Round** — An invitation cycle with its own due date and responses.
- **Acknowledgement** — Immutable attestation by or on behalf of one recipient for a covered document in a round, with method, timestamps, attribution and version.
- **Policy version** — Preserved title, modification time and content sufficient to reproduce the text attested.
- **Evidence export** — Authorized report and versioned policy files prepared for an owner or admin to share with an auditor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of frontline pilot participants who have read the policy complete a single-document email acknowledgement in under one minute from opening the invitation, without signing in.
- **SC-002**: A non-admin editor completes a request for 10,000 eligible recipients with correct deduplicated totals. A manager can submit 2,000 sign-in rows and receive an outcome for each skipped row.
- **SC-003**: Every sampled exported confirmation maps to the exact attested policy text after edits, document deletion or recipient departure. Tallis's auditor accepts the evidence export without rework.
- **SC-004**: At least 40% of confirmations in frontline workspaces use email. No completed recipient receives a newly initiated reminder, and no recipient receives more than one scheduled or manual reminder for the same request on the same day.
- **SC-005**: At least three of the four design partners run their annual policy cycle in Outline and zero P1 defects remain open at GA.

## Assumptions

- Evidence integrity takes precedence over destructive withdrawal and export-time rendering alone. Withdrawal preserves existing responses and audit history. An export includes current policy text where available and preserves the exact text associated with each attestation, including earlier rounds.
- Email confirmation uses a deliberate action to prevent previews or scanners from recording attestations. Staff may open their own invitation on shared devices or forward it to their own mailbox. A forwarded invitation conveys the assigned recipient's capability and cannot be used to delegate acknowledgement to another person. Briefings provide the supported delegated workflow.
- An email excerpt uses the policy's original language. Pack completion requires all covered documents and reporting includes chapter progress. Pack coverage is fixed at request creation. Archived or removed chapters retain preserved evidence and are flagged in open requests so owners can close and issue a corrected request.
- Everyone tracks active workspace users while open. Group and explicit audience updates use the union of qualifying sources. A removed recipient's prior response remains reportable and eligibility is recalculated separately. A suspended or departed user takes precedence in the displayed status.
- Standard document shares follow normal sharing administration. Acknowledgement workflows do not elevate the requester's sharing authority. A managed group's in-person record represents the recorder's attestation and does not collect a typed name on the attendee's behalf.
- Dates and reminder limits use workspace-local calendar days. A new round defaults to a new 14-day due date, editable by owners. Disabling the feature suppresses delivery while disabled and does not replay missed reminder slots.
- Release scope excludes legal signatures, comprehension quizzes, approval workflows, direct GRC integrations, age-based reasking and new Slack or Teams experiences. Cloud rollout targets internal use, design-partner beta on February 18, 2027, and GA on April 6, 2027.
