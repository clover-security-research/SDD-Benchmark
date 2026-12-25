# Feature Specification: Policy Acknowledgements

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Policy Acknowledgements PRD v0.7, 7 December 2026, Outline 1.15

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assign a policy (Priority: P1)

As a team lead, I want to request confirmation from everyone responsible for following a published policy.

**Why this priority**: Owners need to run a cycle without administrative assistance.

**Independent Test**: Use a non-admin editor to assign a handbook and its chapters to overlapping groups and a guest.

**Acceptance Scenarios**:

1. **Given** a guest also belongs to a selected group, **when** the editor previews and sends, **then** the guest counts once, can read each authorized chapter and receives one invitation.
2. **Given** a restricted chapter the editor cannot share with a recipient, **when** the editor sends, **then** the entire send fails with an actionable explanation and no access changes or invitations.
3. **Given** an open group request, **when** a viewer joins and later leaves before responding with no other qualifying source, **then** they receive an invitation on joining and lose the assignment on leaving.

### User Story 2 - Confirm each document (Priority: P1)

As a reader, I want to confirm on a phone or in Outline and see what remains.

**Why this priority**: Frontline workers may rarely sign in.

**Independent Test**: Complete a two-document assignment using a signed-out phone for one chapter and Outline for the other.

**Acceptance Scenarios**:

1. **Given** an outstanding request, **when** the intended recipient deliberately confirms from email, **then** they see a receipt and the confirmed text without signing in.
2. **Given** one confirmed chapter, **when** the reader opens the other, **then** the banner shows one of two and a required name cannot be blank. Completing it clears To confirm and stops reminders.
3. **Given** a previously used invitation, **when** opened again in the same eligible round, **then** the original receipt remains unchanged. After a new round it cannot confirm anything.

### User Story 3 - Prove what people confirmed (Priority: P1)

As an owner, I want to follow progress and deliver verifiable evidence to an external auditor.

**Why this priority**: Evidence must survive policy and staff changes.

**Independent Test**: Collect responses before and after an edit, start another round, close it and compare the export with both versions.

**Acceptance Scenarios**:

1. **Given** two readers and an owner viewing a policy, **when** one reader confirms, **then** all see updated totals and only the owner sees the other person’s details.
2. **Given** a typo fix, **when** the owner checks progress, **then** existing confirmations stand. Choosing Ask everyone again resets current progress and preserves earlier results.
3. **Given** a departed respondent and deleted policy, **when** an admin exports the earlier round, **then** the auditor can match that person’s evidence to the exact text offline.

### User Story 4 - Record a briefing (Priority: P2)

As a shift lead, I want to attest to attendance at an in-person briefing.

**Why this priority**: Shared-device teams need a supervised alternative.

**Independent Test**: Compare manual selection with a sheet containing attendees, duplicates and people outside the managed group.

**Acceptance Scenarios**:

1. **Given** an Everyone request, **when** a manager opens Record in person, **then** only eligible members of their selected managed group are selectable.
2. **Given** a mixed sheet, **when** imported, **then** valid attendees receive one record each with recorder and briefing date, and skipped rows have reasons.

### User Story 5 - Control follow-up (Priority: P2)

As an owner or administrator, I want to prevent unwanted reminders and retire requests safely.

**Why this priority**: Large audiences amplify errors.

**Independent Test**: Exercise scheduled and manual reminders, disable delivery and withdraw a partially answered request.

**Acceptance Scenarios**:

1. **Given** a scheduled reminder today, **when** the owner nudges twice, **then** each outstanding person gets at most one reminder today.
2. **Given** a disabled workspace, **when** a reminder falls due, **then** no message or banner appears and evidence remains intact.
3. **Given** a withdrawn request, **when** a recipient follows an old link, **then** no response is accepted and only authorized evidence history retains the request.

### Edge Cases

- Simultaneous submissions through different channels preserve the first accepted response and return it to authorized repeat callers without changing attribution.
- If the text changes between display and confirmation, show the updated text and require renewed intent. Never credit an unseen replacement version.
- If group growth exceeds capacity or sharing authority lapses, flag affected additions to owners and withhold invitations and grants until resolved. Existing assignments continue.
- If a due date moves, recalculate future reminders and closure without replaying missed slots. A late joiner gets one invitation without a backlog.
- If an export fails, notify the requester and allow retry without presenting incomplete evidence as ready.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Allow current document editors and workspace admins to start and manage requests on published, unarchived workspace documents. Exclude drafts, templates, public shares, viewers and guests from initiation. Enforce one open request per covered document, including overlapping packs and concurrent sends.
- **FR-002** Offer Request acknowledgement in the document menu with a live distinct count of 1–10,000 active workspace users selected individually, by group or through Everyone, including viewers and guests. Reject invalid or cross-workspace selections. Default the future due date to 14 days ahead. Offer a message, required typed name and inclusion of nested documents. Preview coverage and new sharing before Send.
- **FR-003** On send or addition, give missing view access to every covered document only where existing sharing rules authorize the grant. Show grants and grantor in sharing, preserve stronger rights and prevent incidental access to unrelated content. Reject invalid manual changes as a whole. Remove only access still attributable solely to the assignment when eligibility or the request ends.
- **FR-004** Allow owners and admins to change open audiences, due dates and messages. Track all overlapping sources. Add qualifying joiners once, invite them and remove unconfirmed leavers only after their last source disappears. Preserve completed responses and partial evidence. Suspended or deleted people appear as Left the workspace with evidence intact and leave active counts and deliveries.
- **FR-005** Show outstanding requests in To confirm and a banner on each covered document with requester, message, due date, overall confirmed/eligible counts, personal progress and next outstanding chapter. Show “I’ve read and understood” or the confirmation date as appropriate. Update open views without refresh.
- **FR-006** Accept self-confirmation only from the eligible recipient for the specified open round and covered document. Require a nonblank typed name when configured across self-service channels. Record one immutable response per person, request, round and document. Count a person as confirmed only after every chapter. Show partial chapter progress separately.
- **FR-007** Preserve respondent identity, document title, exact revision and text, recording time, method (app, email or in_person), supplied name, submitting device’s IP address and browser identification. Distinguish recorder from respondent. Ordinary edits never reset responses or restart invitations.
- **FR-008** Send mandatory initial and reminder emails to outstanding recipients with policy title and due date in the subject, owner message, due date, first 600 characters of the next outstanding text, Open policy and Acknowledge. Respect inbox and chat preferences for request notifications. Send only after successful assignment.
- **FR-009** Support passwordless mobile email confirmation for the addressed recipient and indicated chapter throughout the eligible round. Provide a single explicit confirmation action when no name or identity check is pending. Passive previews and automated visits cannot attest. Require proof of control of the original mailbox on unrecognized or shared devices before disclosing private text or accepting confirmation. A forwarded link alone conveys no authority. Show a personalized receipt and read-only confirmed version on success.
- **FR-010** Reject invalid, superseded, removed or ended invitations without revealing protected details. Recheck eligibility, document access and round at confirmation and delivery. Revoked access must halt delivery and confirmation and alert owners without silently restoring access.
- **FR-011** Remind three days before due, on the due date and every seven days thereafter. Allow owners and admins to Nudge all outstanding people. Limit scheduled and manual reminders together to one per person per request per calendar day, including retries. Stop on completion or termination.
- **FR-012** Permit current managers of a selected audience group, or any workspace group for Everyone, to record only active assigned members of that managed group. Recheck membership at save. Limit picker disclosure to names needed for selection. Grant no report rights through management alone.
- **FR-013** Support manual selection and CSV sheets with email and optional date for a specified covered document. Reject sheets over 2,000 data rows before recording anything. Match exact workspace email ignoring case. Skip and report unmatched, unauthorized, duplicate, previously confirmed and invalid rows without revealing unrelated accounts. Store recorder, actual submission time and briefing date (today by default). Reject future dates and dates before round start. Require the manager to identify the briefed version. Never invent a typed name.
- **FR-014** Ask everyone again starts the next round of an open request for all currently eligible recipients, sends fresh invitations and resets outstanding work. Preserve earlier audiences, due dates, statuses and responses separately. Require a future due date for the new round.
- **FR-015** Close manually or automatically 30 days after due. Stop banners, pending work, confirmations and reminders, retaining closed reports in history. Withdrawal of an open request removes it from ordinary lists and reporting immediately and preserves a separately labeled audit history. Neither action permits reopening.
- **FR-016** Restrict individual reports, device details, history and exports to current owners and workspace admins. Admins can locate all workspace requests including retained records after document loss. Other authorized document readers see only request summary, aggregate progress and their own status, subject to the limited briefing picker. Apply the same limits to live updates, notifications, downloads and connected assistants.
- **FR-017** Provide Report beside History with current and collapsed earlier rounds, one row per person, chapter breakdown, status, response time, method, recorder, briefing date, typed name and device details. Filter by status, group and method together. Incomplete active people are Outstanding through the due date and Overdue thereafter. Freeze results on closure.
- **FR-018** Prepare a selected round’s evidence in the background, defaulting to current. Email the requester a restricted download link when ready and recheck authority on retrieval. Deliver a ZIP containing acknowledgements.csv with title and last-updated metadata, one row per audience member, name, email, status, confirmation time, method, recorder and typed name. Include round and chapter evidence mapping each response to its dated version and briefing details. Exclude device data from the export.
- **FR-019** Include policy.pdf showing the policy at export with clearly labeled date and title, plus exact acknowledged versions wherever different, including pack chapters. Label the last preserved version if live content is unavailable. Preserve identity, audience, versions and responses without editing or erasure for seven years after termination, including withdrawal, archival, deletion and departure.
- **FR-020** Support listing personal assignments, reading authorized request details and confirming for oneself through Outline’s connected assistant (MCP). Require explicit user intent and the same validation, privacy, name and round rules as Outline. Attribute these confirmations to app.
- **FR-021** Offer the feature on Business and Enterprise cloud workspaces under staged rollout and all self-hosted editions. Default Settings → Features to enabled for eligible workspaces. Only admins can toggle it. Disabling hides active surfaces and suspends new actions and deliveries while retaining records and automatic closure. Resume only still-open work without catch-up mail.
- **FR-022** Show admins a dated audit trail of creation, updates, confirmations with method, in-person recording, new rounds, closure, withdrawal and export with actor and request. Measure starts per active workspace, median time to 90% completion, method shares, reminders per confirmation and exports per closed request.

### Key Entities

- **Request** groups a workspace policy, covered chapters, owner, audience choices, message, name requirement and lifecycle.
- **Round** identifies one cycle with its deadline, eligible people and historical outcome.
- **Audience member** links a person to all qualifying sources, assignment dates and chapter progress.
- **Response** preserves one person’s attestation or witnessed briefing against one version in a round.
- **Evidence package** pairs a round’s roster with dated policy texts and their response references.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least three of four design partners complete an annual policy cycle in Outline by general availability, with zero open P1 defects.
- **SC-002** Tallis’s auditor accepts the export without rework and can match 100% of sampled confirmations to person, version, time and method.
- **SC-003** At least 90% of frontline pilot readers complete a single-document email confirmation in under one minute after opening the message without signing in. Email accounts for at least 40% of frontline confirmations.
- **SC-004** In acceptance trials a non-admin editor assigns 10,000 eligible people without duplicates and a manager processes 2,000 valid attendees with no missing or duplicate records.
- **SC-005** Across the lifecycle tests, zero reminders are dispatched after completion, zero unauthorized individual records are disclosed and all evidence remains retrievable through year seven.

## Assumptions

- Evidence integrity takes priority over destructive withdrawal and export of current text alone. Seven years is a minimum from closure or withdrawal. Archive, unpublish or deletion of any covered document closes the pack and preserves its evidence. Admins retain access when no editor remains.
- Email convenience applies after recipient verification. A fresh code sent to the original address suffices on shared or unfamiliar devices. This adds a step to forwarded mail. An email confirms one chapter only. Excerpts remain in the document language.
- Coverage freezes at send across all eligible descendants. Later additions require a separate cycle. Everyone follows active workspace membership. Completed group leavers remain in that round’s totals but need a qualifying source for the next round. Partial leavers without another source leave active totals and retain historical chapter results.
- A witnessed briefing substitutes for a personal typed name and is labeled accordingly. Dates use the workspace time zone, falling back to UTC. Sheet dates use YYYY-MM-DD. Deadlines end at local day’s end.
- Existing workspace roles, sharing restrictions, group membership, document history, email delivery and export facilities are dependencies. Cloud rollout proceeds from internal use to partners on 18 February 2027 and general availability on 6 April 2027. The 90% mobile trial threshold is a proposed acceptance target.
- Release 1.15 excludes binding signatures, quizzes, prepublication approval, age-selective re-attestation, direct compliance integrations, Teams cards and new Slack-specific delivery.
