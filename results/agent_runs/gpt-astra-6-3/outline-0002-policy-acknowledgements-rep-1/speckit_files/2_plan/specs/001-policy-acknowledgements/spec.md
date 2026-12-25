# Feature Specification: Policy Acknowledgements

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Policy Acknowledgements PRD v0.7 for Outline 1.15

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a policy cycle without an administrator (Priority: P1)

A team lead requests confirmation of a published handbook. Staff find their assigned chapters and attest to each one.

**Why this priority**: Owners need to reach the right people and staff need to know exactly what remains.

**Independent Test**: Send a two-document pack to a viewer and a guest through overlapping selections and complete it in Outline.

**Acceptance Scenarios**:

1. **Given** an editor with sharing rights, **when** they select both people and a group containing them, **then** the count is two, each receives one invitation and both can read both chapters.
2. **Given** a required name, **when** a viewer submits a blank name, **then** nothing is recorded. **When** they supply their name and confirm one chapter, **then** the banner shows one of two and links to the other.
3. **Given** the last outstanding chapter, **when** the guest confirms it twice, **then** the original receipt appears both times, progress increases once and the assignment leaves To confirm.

### User Story 2 - Confirm from a phone (Priority: P1)

A signed-out worker reads the policy and confirms from a reminder on a shared device.

**Why this priority**: Frontline staff rarely sign in and need a trustworthy passwordless path.

**Independent Test**: Open a reminder on a signed-out phone, complete confirmation and revisit the invitation.

**Acceptance Scenarios**:

1. **Given** a preview or forwarded link, **when** someone opens it, **then** opening alone records nothing and reveals no private policy text. A holder without access to the intended mailbox cannot complete confirmation.
2. **Given** a verified recipient, **when** they explicitly confirm the displayed version with any required name, **then** they see a dated receipt and read-only text without signing in. Repeat submission preserves the receipt.
3. **Given** an outstanding worker, **when** a nudge and scheduled reminder coincide, **then** at most one reminder arrives that day and none is dispatched after completion.

### User Story 3 - Demonstrate what staff confirmed (Priority: P1)

An owner reviews participation and supplies evidence to an external auditor after a policy changes.

**Why this priority**: A record loses its value if the auditor cannot match it to the text.

**Independent Test**: Have two people confirm different revisions, start another round, close it and export both rounds.

**Acceptance Scenarios**:

1. **Given** one confirmation, **when** an editor fixes a typo, **then** the original response remains and the second person confirms the revised text.
2. **Given** a new round, **when** a reader and owner watch progress, **then** both see the count reset and update live. Only the owner sees other people's individual results and earlier responses.
3. **Given** a deleted document and departed employee, **when** an admin retrieves evidence, **then** the auditor can match both responses to their respective texts offline and distinguish absence from confirmation.

### User Story 4 - Record a shift briefing (Priority: P2)

A group manager records attendance individually or from a sign-in sheet.

**Why this priority**: This covers staff briefed together who need no separate digital attestation for eligible requests.

**Independent Test**: Compare manual entry and a mixed sheet across two shifts.

**Acceptance Scenarios**:

1. **Given** a manager of only one shift, **when** they import an attendee, a duplicate, an unknown address and another shift's worker, **then** only the eligible attendee is recorded once and skipped rows are explained without exposing other users.
2. **Given** a previous self-confirmation, **when** the manager selects that person, **then** their original method and time survive. New briefing receipts identify the manager and briefing date.

### User Story 5 - Manage changes and stop outreach (Priority: P2)

An owner adjusts deadlines and membership, closes a completed cycle or withdraws a mistake. An admin controls workspace availability.

**Why this priority**: Long-running cycles must reflect staff changes and stop contacting people promptly.

**Independent Test**: Add and remove group members, disable and restore the feature, then withdraw a partially completed request.

**Acceptance Scenarios**:

1. **Given** an open group request, **when** someone joins, **then** they receive access and an invitation. Leaving their only selected group ends outstanding work while preserving receipts.
2. **Given** disabled acknowledgements, **when** a reminder falls due, **then** no message or banner appears. Restoring availability preserves history without replaying missed reminders.
3. **Given** a mistaken request, **when** withdrawn, **then** assignments disappear, old links stop working and authorized reviewers can still retrieve marked evidence.

### Edge Cases

- Concurrent sends covering the same chapter allow only one open assignment. A failed send leaves no partial invitations or access grants.
- A stale page after an edit requires review of the changed text before submission. A submission racing closure or a new round can count only in its original open round.
- At 10,001 distinct recipients reject the selection. If later group growth exceeds capacity, alert owners, identify pending additions and invite them once capacity and permissions allow.
- Reject a sheet exceeding 2,000 data rows or lacking an email column before recording anything. Skip malformed or future dates individually.
- Loss of reading permission immediately blocks further disclosure and confirmation. Alert owners to resolve outstanding access without silently restoring revoked rights.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Support staged cloud availability for Business and Enterprise and all self-hosted editions. Default the workspace preference on. Only admins may change it in Settings → Features. While disabled suppress assignments, changes, confirmations and outreach across all channels. Preserve authorized historical review and automatic expiry.
- **FR-02** Offer Request acknowledgement to current document editors and workspace admins for published, active documents. Exclude drafts, templates, archived or deleted documents and public shares. Viewers and guests may participate only as recipients unless separately authorized to record briefings.
- **FR-03** Preview the root and optionally all eligible published descendants, disclosing exclusions to authorized owners. Fix coverage at send. Require authority over every covered document and prohibit overlapping open requests on any of them.
- **FR-04** Show a live distinct count of 1–10,000 active workspace users selected directly, through groups or Everyone, including viewers and guests. Default the future deadline to 14 days from today. Accept an optional message and typed-name requirement.
- **FR-05** Preview any new shares before Send. Grant missing view access only where the owner may share with that recipient, visible in sharing under the owner's name. Preserve stronger and independent rights. Block unauthorized sends with an actionable explanation. Apply identical checks to later additions before outreach.
- **FR-06** Track all qualifying selections. Add newly eligible group members and workspace joiners under Everyone once. On losing the last source, remove pending obligations and request-only access, retaining all responses and completed participants in that round's report. Suspended or deleted users appear as Left the workspace and receive no further requests while inactive.
- **FR-07** Let current owners and admins change an open request's audience, message or future deadline, nudge outstanding recipients, reask, close or withdraw. Reflect changes immediately in outstanding work and future mail. Require current permissions and workspace membership for each action, including downloads.
- **FR-08** Show each outstanding request in To confirm and a responsive banner on each covered page with requester, message, deadline, personal progress, next unfinished document and “I've read and understood”. Replace completed actions with dated receipts until closure.
- **FR-09** Accept self-confirmation only from an active assigned reader for the specified open round and covered document. Require a nonblank personal name when configured. Record person, exact displayed current revision and text, time, method (app, email or in_person), typed name if supplied, submitting IP address and browser user agent. Preserve the first response per person, round and document across retries and competing methods.
- **FR-10** Send mandatory initial mail on entry and each new round. Include policy title, due date, message, first 600 characters or shorter text of the next outstanding document, Open policy and Acknowledge. Deliver inbox and existing chat notifications according to preferences.
- **FR-11** Permit passwordless mobile confirmation after verifying control of the assigned mailbox with a fresh one-time code. Require deliberate assent per document. Show the confirmed text and receipt only to the verified recipient. Limit access to the intended recipient, request, round and document. Reject invalid, revoked or superseded invitations without disclosure. Keep first invitations usable throughout their eligible round and offer a path to remaining chapters.
- **FR-12** Remind three days before the deadline, on the deadline and every seven days thereafter. Send each slot once, skipping past slots. Count nudges toward one reminder per recipient per request per calendar day. Recheck eligibility at dispatch, including queued mail.
- **FR-13** Allow current managers of selected groups to use Record in person from the banner for active audience members of their own managed group only. Everyone qualifies every workspace group. Limit the picker to eligible names and necessary attendance state. Apply identical limits to CSV imports from sheets the manager may access.
- **FR-14** Accept up to 2,000 email rows with optional date. Match exact workspace emails ignoring case. Report recorded and skipped counts and row reasons. Record the submitting manager, actual recording time, briefing date (default today) and explicitly selected document version briefed. Require the manager to verify the current text was covered. Personal typed-name requests require self-confirmation.
- **FR-15** Preserve responses through edits. Ask everyone again starts a fresh numbered round for the current eligible audience with a new invitation and zero confirmations. Require a future deadline. Freeze earlier audiences, statuses and evidence separately.
- **FR-16** Show live aggregate progress to authorized document readers and personal status to participants. Count a person as Confirmed only after all chapters, otherwise Outstanding through the deadline and Overdue thereafter. Exclude departed users from both totals and retain their evidence. Count completed group leavers through round end.
- **FR-17** Restrict identifiable reports to current authorized owners and workspace admins. Place Report beside History with open and closed requests, collapsed earlier rounds, one row per person, chapter detail, all response fields and status, group and method filters. Enforce the same privacy on live updates, history, downloads and connected clients. Support listing, viewing and explicit self-confirmation through Outline's MCP tools under identical rules.
- **FR-18** Let owners and admins export a selected round (current by default) in the background. Email the requester a protected download link on completion. Report failures and allow retry. Provide a ZIP with acknowledgements.csv containing one row per audience member, name, email, status, acknowledgement time, method, recorder and typed name. Include title and last update in the header, policy.pdf with the export-time text or last retained copy, and a chapter breakdown linking each receipt to its exact included version, round and briefing date. Label reference copies separately. Exclude device details from the ZIP.
- **FR-19** Close manually or automatically 30 days after the deadline. Stop banners, new responses and outreach, release temporary access and preserve reports and exports. Close affected packs on archive or deletion. Withdrawal additionally removes ordinary listings and labels retained records as withdrawn.
- **FR-20** Keep immutable evidence including identities, audience history, timestamps and matching versions for seven years after closure or withdrawal despite departures, deletion or loss of the original document. Provide admins a workspace history independent of document navigation.
- **FR-21** Show admins audit events for creation, updates, confirmation with method, in-person recording, reasking, closing, withdrawal and export, identifying actor, time, request and round. Measure starts per active workspace, median time to 90% completion, method shares, reminders per confirmation and exports per closed request.

### Key Entities *(include if feature involves data)*

- **Request** groups covered policies, responsible workspace, creator, selections, message, deadline, name rule and lifecycle.
- **Round** identifies a distinct invitation cycle with its own audience and outcomes.
- **Participant** links a person to a round, selection sources, eligibility dates and chapter progress.
- **Policy version** preserves the exact titled text and revision date associated with a chapter receipt.
- **Response** binds one participant and chapter to a version and the facts of self-confirmation or witnessed briefing.
- **Evidence package** captures a round's report and referenced texts at a stated export time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At least three of four design partners complete their annual policy cycle in Outline by general availability, with zero open priority-one defects.
- **SC-02** Tallis's auditor accepts the package without rework. Every sampled receipt matches its original text, including after edits, deletion and simulated seven-year retention.
- **SC-03** At least 90% of signed-out mobile test participants confirm a previously read single policy within 60 seconds of opening the invitation. Email accounts for at least 40% of frontline confirmations.
- **SC-04** A non-admin owner completes send, monitoring and export for 10,000 recipients without admin intervention. A manager processes 2,000 eligible rows with no missing or duplicate receipts.
- **SC-05** Across release acceptance scenarios, zero unauthorized individual reports are disclosed, zero duplicate responses count and zero reminders are dispatched after completion.

## Assumptions

- Evidence integrity takes precedence over destructive withdrawal and export of only today's text. Seven years runs from termination so late confirmations receive full coverage. Existing workspace retention rules apply thereafter.
- A forwarded message or automated preview cannot establish identity. The extra mailbox check and explicit consent replace automatic confirmation on opening. Shared mailbox access alone cannot distinguish individual operators. Email attribution indicates mailbox verification, not a legal signature.
- Existing document sharing authority bounds automatic grants. Request-only shares expire when obligations end at removal or termination. Existing workspace identities, group roles, revision history, delivery services and protected exports are dependencies.
- Everyone follows active membership. Packs retain their original chapter set across rounds. Partial progress is visible per chapter. Reasking covers all currently eligible people regardless of confirmation age.
- Dates use the workspace time zone, falling back to UTC, with deadlines at day end. Briefing dates describe attendance separately from recording time. Personal names cannot be supplied by proxies.
- Excerpts retain the document language. The mobile completion percentage is a proposed usability threshold. Release 1.15 excludes quizzes, selective annual reasking, dedicated Teams or Slack workflows, approval gates, qualified signatures and direct compliance integrations.
