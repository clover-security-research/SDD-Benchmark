# Feature Specification: Policy Acknowledgements

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Policy Acknowledgements PRD v0.7, targeting Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and confirm a policy in Outline (Priority: P1)

A policy editor assigns a published policy to the people who need to read it. Recipients can find their outstanding work and confirm what they have read.

**Why this priority**: Owners and recipients need a complete workflow without administrator involvement.

**Independent Test**: Send a policy to overlapping users and groups, then confirm as a targeted viewer.

**Acceptance Scenarios**

1. Given an eligible document, when an editor selects users and groups, then the dialog previews the unique audience count and defaults the due date to 14 days.
2. Given a recipient with access, when they open a covered document, then they see the owner, deadline, optional message, and “I've read and understood.” After confirming, they see their confirmation date and completed requests leave To confirm.
3. Given a pack with three documents, when a guest confirms one, then they see “1 of 3 documents confirmed,” can navigate to the next outstanding document, and remain outstanding for the pack.
4. Given an overlapping open request or an unauthorized audience grant, when an owner tries to send, then nothing is sent and the owner sees what must change.

### User Story 2 - Confirm from a phone without signing in (Priority: P1)

A frontline recipient opens the email, reads the requested policy, and explicitly confirms from a mobile browser.

**Why this priority**: Frontline staff often lack an active Outline session.

**Independent Test**: Open an invitation in a signed-out browser, inspect the text, and submit the confirmation.

**Acceptance Scenarios**

1. Given a valid link, when a mail scanner or browser merely opens it, then no response is recorded. When the recipient explicitly confirms, then they see their receipt and the exact confirmed text.
2. Given a typed-name requirement, when the recipient submits without the name, then they are prompted for it and remain outstanding.
3. Given a new round, closed or disabled request, removed recipient, or tampered link, when an old or invalid link is opened, then it reveals no policy text and cannot record a response.
4. Given a completed recipient, when the next reminder is due, then the recipient receives no reminder for that round.

### User Story 3 - Track completion and export evidence (Priority: P1)

Owners and admins see who confirmed and can provide auditors with the policy text tied to each response.

**Why this priority**: Auditors need to reconcile each attestation with the exact policy it covers.

**Independent Test**: Collect responses, edit the document, and export the report after closing the request.

**Acceptance Scenarios**

1. Given a viewer and an owner watching the same request, when a response arrives, then both see live aggregate progress and only the owner sees another recipient's details.
2. Given a pack and multiple rounds, when an owner filters the report, then they can inspect individual chapter and historical statuses and reconcile them with the export.
3. Given a later text edit or document deletion, when an authorized owner or admin exports retained evidence, then the ZIP contains the text from each referenced version and the recorded identities and dates.
4. Given a suspended or deleted recipient, when an owner opens the report, then the recipient is marked Left the workspace and any prior response remains visible.

### User Story 4 - Record an in-person briefing (Priority: P2)

A group manager records attendees individually or uploads a sign-in sheet for an eligible group.

**Why this priority**: Shift leads need to record briefings completed away from Outline.

**Independent Test**: Submit a mixed sheet with eligible, duplicate, unrecognized, and out-of-group email addresses.

**Acceptance Scenarios**

1. Given a manager of a selected group, when they select eligible attendees and covered documents, then each accepted response shows the briefing date and manager.
2. Given a sheet within the row limit, when it contains valid and invalid rows, then valid rows are recorded and invalid or ineligible rows are identified with reasons. Existing responses are returned as already recorded.
3. Given Everyone as the audience, when a manager opens the picker, then they can record only for their own group members who are eligible recipients.

### User Story 5 - Manage the request lifecycle (Priority: P2)

An owner adjusts an open request, asks for a new round after material changes, or ends the request while keeping its evidence.

**Why this priority**: Owners need to correct mistakes and manage policy updates without losing the audit trail.

**Independent Test**: Change group membership and the due date, publish edits, launch another round, and withdraw.

**Acceptance Scenarios**

1. Given an open request, when an eligible person joins a selected group, then they receive the invitation once. When they lose their last audience source, then unfinished work stops and any recorded response remains available.
2. Given an active round, when an editor fixes a typo, then existing progress and evidence stay intact. When the owner asks everyone again, then eligible recipients receive a fresh invitation and the earlier round remains available.
3. Given a request that reaches 30 days after its due date, closes manually, or is withdrawn, then outstanding actions and reminders stop and authorized users can still retrieve retained evidence.
4. Given an admin disables the feature, then active banners, confirmations, and reminders are suspended and authorized users can still retrieve evidence.

### Edge Cases

- Concurrent confirmations and retries return the first response for the same recipient, round, and covered document. A confirmation racing a lifecycle change must either be valid for the original round or be rejected.
- A recipient who leaves a group but still matches another selected source remains eligible. A group leaver with partial pack responses keeps those records but receives no more requests for that pack unless eligible again.
- An empty audience, an audience exceeding 10,000 unique eligible recipients, and a sheet exceeding 2,000 data rows are rejected before sending or importing.
- A person who loses access through a document permission change cannot retrieve its text through an old email link. Owners can see that access must be restored.
- A deleted root or covered document closes an affected open request and stops delivery. Archived covered documents have the same effect. Retained evidence remains available.
- Email delivery and export failures preserve recorded responses. An owner can retry a failed export and see its status.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Document editors and workspace admins can start requests on published, non-archived documents. Drafts, templates, and public shares are ineligible. Each document may belong to one open request, including coverage through a pack.
- **FR-002**: The dialog supports users, groups, and Everyone, including active members, viewers, and guests. It shows a deduplicated live count and accepts a due date, optional message, typed-name requirement, and optional inclusion of eligible descendants. Send validates the audience, access, and coverage before activating the request.
- **FR-003**: Owners can update audience, due date, and message on an open request. Individual selections, selected groups, and Everyone are independent audience sources. Selected groups and Everyone track active membership while open. New recipients receive the initial invitation and completed or removed recipients retain their historical records.
- **FR-004**: Each active recipient must be able to read every covered document. When needed, the request may grant ordinary read access only where the owner has permission to share that document, including for later additions. An initial request or manual audience change that cannot grant required access fails with an explanation. An automatic addition that cannot be completed is withheld, with the owner notified and the affected recipient invited once access is resolved.
- **FR-005**: The document banner and To confirm list show personal status for active recipients. Pack progress counts documents confirmed out of the covered total and links to the next outstanding document. Overall progress counts fully confirmed people out of active recipients and updates without refreshing. Confirmed recipients and other eligible readers can see aggregate progress.
- **FR-006**: Recipients can confirm for themselves in Outline or from email when eligible in the active round. A response records the identity, covered document, exact version presented for attestation, recorded time, method, typed name when applicable, and the submitting device's IP address and user agent when available. A duplicate returns the existing response. A new version displayed before submission requires fresh review of that version.
- **FR-007**: Invitation and reminder emails include the optional message, due date, up to 600 characters of the root policy, Open policy, and Acknowledge. Acknowledge opens a signed-out review of the recipient's requested text and requires an explicit confirmation action. After submission it shows the receipt and confirmed text. Links are scoped to the recipient, round, and covered documents, and require current recipient eligibility and document access. A valid repeat visit shows the existing response. Forwarded links represent the original recipient and never permit choosing a different identity.
- **FR-008**: Send initial emails to outstanding recipients regardless of notification preferences. Deliver inbox and existing chat notifications according to user preferences. Send scheduled reminders three days before the deadline, on the deadline, and weekly thereafter while outstanding and open. Owners can nudge outstanding recipients. Send at most one reminder per recipient per request per day, including nudges, and skip elapsed slots when a request starts or its deadline changes.
- **FR-009**: Managers of a targeted group can record in-person confirmations for eligible members of that group. Everyone makes all workspace groups eligible for this purpose. Managers can select recipients and covered documents or upload a CSV with email and optional briefing date, up to 2,000 data rows. Resolve email case-insensitively within the workspace, report and skip invalid or unauthorized rows, and record the manager and briefing date, defaulting to today. Evidence identifies this as a manager attestation without a recipient typed name.
- **FR-010**: Editing policy content leaves existing responses and reminders intact. Ask everyone again starts a new round on the same request, preserves earlier rounds, and sends a new invitation to the current eligible audience. Responses are tracked per recipient, round, and document. A pack is confirmed once all covered documents are confirmed.
- **FR-011**: Document editors and workspace admins can access the detailed Report tab and request history. They can filter current and earlier rounds by status, group, and method, and inspect per-document pack progress. Each audience row includes status, response time, method, recorder, typed name, IP address, and user agent when applicable. Suspended or deleted users appear as Left the workspace and are excluded from active progress counts. Other readers receive aggregate progress and their own status only, including through integrations and live updates. Group managers receive only the eligible identities and recording status needed for their group.
- **FR-012**: Authorized owners and admins can request a background ZIP export and receive a download notification when ready. Download requires current report authorization. The ZIP includes acknowledgements.csv with one row per person in the selected round, including unconfirmed recipients, plus per-document details for packs. It includes name, email, status, acknowledged time, method, recorder, typed name, and references to the covered policy versions. It includes policy.pdf for a single represented version, or labeled PDFs and a manifest when multiple versions or documents are represented. PDF and CSV metadata include document title, version, and last-updated date. Opening the export requires no Outline account once the owner has downloaded and shared the file.
- **FR-013**: Owners and admins can close or withdraw open requests. Requests also close 30 days after the due date. Closing and withdrawing stop confirmations, reminders, and active banners. Closing preserves history. Withdrawal removes the mistaken request from ordinary history and marks it withdrawn in restricted audit history, with prior responses preserved.
- **FR-014**: Responses are immutable. Preserve evidence, associated policy text, and audience identity and round records for at least seven years after the final closure or withdrawal, including after workspace departure, or document archive or deletion. Admins can locate retained evidence through workspace history when its original document is unavailable.
- **FR-015**: Offer request listing, request details, and self-confirmation through Outline's assistant integration with the same permissions, response visibility, version review, and typed-name requirements as the application.
- **FR-016**: Provide the feature to cloud Business and Enterprise and all self-hosted editions. Enable it by default within eligible rollout cohorts. Admins can turn it off in Settings → Features, suspending banners, new requests, confirmations, and mailings while retaining evidence and authorized reporting. Cloud rollout progresses from internal testing to design partners on February 18, 2027, and eligible customers at GA on April 6, 2027.
- **FR-017**: Workspace audit history records creation, updates, confirmation method, in-person recording, new rounds, closure, withdrawal, and export. Measure requests per active workspace, median time to 90% completion, method mix, reminder emails per confirmation, and exports per closed request.

### Key Entities *(include if feature involves data)*

- **Request** — Workspace, root policy, owner, covered documents, audience rules, deadline, message, attestation settings, and lifecycle status.
- **Round** — One solicitation cycle with its own audience history, responses, and policy coverage.
- **Audience entry** — Recipient identity, overlapping eligibility sources, and participation history.
- **Policy version** — Retained text, title, version identity, and update date associated with an attestation.
- **Response** — Immutable attestation for a recipient, covered document, and round, including recording method and its supporting details.
- **Evidence export** — Authorized report package linking audience outcomes and responses to policy versions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of frontline usability participants complete a single-document confirmation in under one minute from opening the invitation after they have read the policy, without signing in.
- **SC-002**: A request supports 10,000 distinct recipients and a sign-in sheet supports 2,000 data rows. Inputs one above either limit receive a clear error and create no partial request or sheet import.
- **SC-003**: Every sampled response in an evidence export can be matched to the person, method, recording time, and exact policy text, including earlier rounds, deleted documents, and former recipients. Tallis's auditor accepts the export without rework.
- **SC-004**: At least 40% of confirmations in frontline workspaces use email. At least three of four design partners complete their annual policy cycle in Outline before GA.
- **SC-005**: In acceptance testing, confirmed recipients receive zero further reminders for that round and ordinary readers receive zero other recipients' personal response details.
- **SC-006**: Zero P1 defects remain open at GA.

## Assumptions

- Exact-version evidence and seven-year retention take precedence over the PRD's current-content PDF and destructive withdrawal. Use the presented version for self-confirmations and have the recorder identify the version briefed for in-person records. Retain enough round evidence to report unconfirmed recipients and include the round's starting version for a document with no responses.
- A deliberate signed-out confirmation takes precedence over recording on link open, since mail scanners may open links automatically. A forwarded valid link is still a credential for the original recipient. The receipt identifies that recipient and email evidence identifies the channel rather than independently verifying the human holding the link. Initial and reminder links remain valid throughout the eligible round.
- Typed names apply to self-confirmation in all channels. In-person recording is a separate attestation by the authorized manager. An omitted sheet date uses the workspace calendar date. Deadlines and reminder slots use the workspace time zone, with UTC as fallback.
- Read grants follow ordinary document sharing permissions and appear in the sharing panel. Grants persist as ordinary shares after request changes. Later permission revocation is respected. Open requests are limited across overlapping packs and standalone requests. Pack membership is fixed at creation and carried forward across rounds.
- Earlier rounds preserve audience and deadline history. Current progress excludes inactive or removed recipients. Reports distinguish people removed by audience changes from people who left the workspace. Group filters use recorded participation, so historical reports still work after group changes.
- A new round keeps a still-future deadline by default, and otherwise requires a new future deadline before sending. Disabling the feature does not extend deadlines or replay elapsed reminder slots.
- The excerpt stays in the policy's language. Scope excludes legal e-signatures, quizzes, approval workflows, direct GRC exports, age-based partial re-attestation, new Teams or Slack integrations, and public-share acknowledgements. Existing sharing, group management, email delivery, and export facilities are dependencies.
