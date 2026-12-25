# Feature Specification: Policy Acknowledgements

**Feature Branch**: Detached checkout  
**Created**: 2026-12-23  
**Status**: Draft for release 1.15  
**Input**: Policy Acknowledgements PRD v0.7, 7 December 2026

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a policy request (Priority: P1)

A team lead requests confirmation of the handbook. A contractor reads each chapter and can see what remains.

**Why this priority**: The people responsible for a policy need to complete the cycle without an administrator.  
**Independent Test**: Give a non-admin editor sharing rights to a handbook and one chapter. Include a guest both directly and through a group.

**Acceptance Scenarios**

1. **Given** those selections, **when** the editor sends the request, **then** the live count includes the guest once, the guest can open both documents and receives one invitation.
2. **Given** the guest confirms the handbook, **when** they reopen it, **then** the banner shows the confirmation date, “1 of 2 documents confirmed” and the next chapter. Confirming the chapter removes the request from To confirm.
3. **Given** two recipients read different revisions after an edit, **when** both confirm, **then** each has evidence of the version they read and the first recipient receives no new assignment.

### User Story 2 - Confirm from a phone (Priority: P1)

A viewer uses a reminder on a shared tablet without signing in to Outline.

**Why this priority**: Email is the primary route for frontline staff.  
**Independent Test**: Open a reminder on a signed-out phone, complete the confirmation, then open it again.

**Acceptance Scenarios**

1. **Given** an eligible recipient with no typed-name requirement, **when** they deliberately acknowledge from their own email, **then** they see their confirmation and the acknowledged text without entering a password.
2. **Given** a required typed name, **when** the recipient leaves it blank, **then** the assignment stays outstanding. Submitting the name completes it once.
3. **Given** a forwarded invitation, **when** another person opens it, **then** opening alone neither confirms for the recipient nor discloses restricted policy text.

### User Story 3 - Supply evidence to an auditor (Priority: P1)

An owner exports a completed cycle. A colleague with read access follows overall progress without seeing anyone else’s record.

**Why this priority**: The export must stand on its own after the policy changes.  
**Independent Test**: Export a round containing two revisions and a departed employee. Compare the archive with the report as owner, then check the ordinary reader’s view.

**Acceptance Scenarios**

1. **Given** a reissued request, **when** the owner opens Report, **then** the current round appears first and earlier rounds expand to show their own rosters and responses.
2. **Given** the document has since been deleted, **when** an admin downloads the evidence, **then** the auditor can identify the person, method, time and exact policy text for each confirmation without an Outline account.
3. **Given** another reader has the banner open, **when** a colleague confirms, **then** aggregate progress changes live and the reader receives no identifying details about that colleague.

### User Story 4 - Record a shift briefing (Priority: P2)

A group manager records attendees at a huddle from a picker or sign-in sheet.

**Why this priority**: A manager can document a briefing for staff who share a device.  
**Independent Test**: Import a sheet containing an attendee, a duplicate, an unknown email and a member of another shift.

**Acceptance Scenarios**

1. **Given** the manager’s group is selected, **when** they import that sheet, **then** the eligible attendee is recorded once with the manager and briefing date. The result identifies skipped rows and reasons.
2. **Given** an Everyone request, **when** the manager opens the picker, **then** only eligible members of their managed group can be selected. Choosing another group confers no authority.

### User Story 5 - Manage changes and end a cycle (Priority: P2)

An owner adjusts the deadline, sends a nudge, starts a fresh round after a material change or ends a mistaken request.

**Why this priority**: Owners need to stop unnecessary reminders while preserving the history.  
**Independent Test**: Reissue a partly confirmed request, confirm once in the new round, then withdraw it.

**Acceptance Scenarios**

1. **Given** a new round, **when** a recipient follows the previous round’s email, **then** it cannot confirm the new assignment.
2. **Given** a withdrawal, **when** recipients revisit the request, **then** active assignments and reminders have ended. An authorized reviewer can still find the withdrawn round and its evidence.

### Edge Cases

- Concurrent app, email and briefing submissions for the same assignment produce one immutable first response.
- If the displayed revision changes before submission, confirm the displayed text or ask the reader to review the changed text before accepting it.
- If the audience exceeds 10,000 or a required share is unauthorized, show the owner what prevented sending. No partial launch, grant or invitation occurs.
- If a due date changes while a reminder is pending, use the current deadline and outstanding status at delivery. Closure wins over pending deliveries.
- Losing one audience source leaves a person assigned while another source still qualifies them. Departure never erases historical evidence.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Document editors and workspace admins can start and manage requests on published, unarchived documents within their authority. Drafts, templates and public share pages are ineligible. Each root document has at most one open request. Guests and viewers can confirm.
- **FR-002** — The dialog supports people, groups and Everyone (active workspace members, viewers and guests), a live distinct count, a due date defaulting to 14 days from creation, an optional message, required typed name and optional nested documents. Require 1–10,000 distinct recipients at launch.
- **FR-003** — Every recipient must have view access to every covered document. Show required new shares before sending and grant only view access through ordinary visible sharing, under the requester’s authority for each document. Preserve existing permissions. Apply the same checks to later additions. If a later addition cannot be admitted, notify the owner and withhold the assignment and invitation.
- **FR-004** — While open, owners can edit audience, message and deadline. Admit newly qualifying group members and Everyone joiners, sending one first invitation per new recipient per round. Remove unconfirmed leavers who lose their last qualifying source. Retain confirmed or partial records on removal and stop chasing removed people.
- **FR-005** — Each covered document shows the requester, deadline, message, personal status and live overall progress to eligible readers. Assigned readers can select “I’ve read and understood”, supplying their name when required. Show the confirmation date afterward. To confirm lists outstanding requests, including overdue ones. Packs show chapter counts and link to the next outstanding document.
- **FR-006** — Record one confirmation per person, document and round. Preserve its exact revision, timestamp, method (app, email or in person), typed name where supplied, IP address and browser of the submitting device. Repeats return the original result. Signed-in users may self-confirm only their own assignments, including through the supported MCP list, detail and self-confirm actions, with identical visibility and eligibility rules.
- **FR-007** — Initial and reminder emails include the owner’s message, due date, first 600 characters of the relevant policy (or all if shorter), Open policy and Acknowledge. Support passwordless confirmation for a specific recipient, document and round. Require deliberate action. A preview, automated fetch or forwarded link alone cannot attest or reveal the full text. On completion show the read-only acknowledged text. A valid repeat shows the same receipt.
- **FR-008** — Send outstanding recipients reminders three days before the due date, on the due date and weekly after it. Owners may nudge outstanding people. Limit scheduled and manual reminders combined to one per recipient per request per day. Stop on completion, departure, removal, withdrawal or closure. Initial and reminder emails reach eligible recipients regardless of notification preferences. Inbox and existing chat notifications respect personal delivery settings.
- **FR-009** — A manager can record in-person attendance only for current members of a group they manage who are eligible for the request. The group must be selected, or the request must target Everyone. Both picker and CSV apply the same limits on authority. Identify the covered documents briefed, recorder, date of briefing (today by default) and separate recording time. Device details describe the recorder.
- **FR-010** — Accept CSV sheets with an email column and optional date, up to 2,000 data rows. Reject larger sheets before recording. Process valid rows, skip unknown, ineligible or invalid rows, and return per-row outcomes including existing confirmations. A retry cannot replace an earlier response.
- **FR-011** — Edits leave assignments and responses intact. “Ask everyone again” on an open request starts a new numbered round, resets eligible recipients’ obligations and sends a fresh invitation. Preserve earlier rosters, evidence and per-document progress.
- **FR-012** — Report beside History lists each audience member with Confirmed, Outstanding, Overdue or Left the workspace, plus per-document detail, time, method, recorder, typed name and device. Support status, group and method filters. A pack is confirmed only when every covered document is confirmed. Suspended and deleted people show Left the workspace and retain their evidence. Live totals count completed people among active assigned people.
- **FR-013** — Only current document editors and workspace admins see named reports, device details and exports. Other document readers see aggregate progress and their own status only. A briefing manager may see the minimum roster needed for their own group. Apply these limits to history, lists, direct access and live updates.
- **FR-014** — Owners and admins may export a selected round in the background and receive a download link by email when ready. Check authorization at download. The ZIP contains acknowledgements.csv with one summary row per audience member (name, email, status, time, method, recorder and typed name), and policy.pdf with the policy at export time. Include title and last-updated date in the CSV header. Supply per-document confirmation detail and uniquely identified copies of every attested revision so mixed versions, methods and partial packs can be reconciled without guessing.
- **FR-015** — Close on owner action or 30 days after the due date. Withdrawal immediately removes a mistaken request from active use and labels its history withdrawn. Both actions stop banners, assignments, confirmation links and reminders. Authorized reviewers retain report and export access for seven years after the request ends, including after archive, deletion or departure. No user can edit or delete a given attestation.
- **FR-016** — Enable by default in eligible workspaces (Business and Enterprise on cloud, all self-hosted editions). Support staged cloud availability and an admin switch in Settings → Features. Disabling hides banners and assignments, prevents new activity and delivery, and preserves data and authorized historical reporting.
- **FR-017** — Admin audit history identifies creation, updates, confirmations with method, in-person recording, new rounds, closure, withdrawal and export. Measure requests per active workspace, median time to 90% completion, share by confirmation method, reminders per confirmation and exports per closed request.

### Key Entities *(include if feature involves data)*

- **Request and round** — The owner’s request identifies the root policy, audience rules, deadline and options. Each numbered round groups the covered documents, assignments and evidence for one cycle.
- **Audience assignment** — A person’s inclusion through one or more sources, eligibility, and progress on each covered document.
- **Attestation** — A person’s immutable confirmation of a specific text in one round, with method, time and attribution. A briefing also identifies the recorder and briefing date.
- **Evidence package** — A portable round report and identified policy texts that an external auditor can reconcile offline.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least three of four design partners run their annual policy cycle in Outline. A non-admin policy editor can complete creation, follow-up, closure and export without admin intervention when they have the necessary sharing rights.
- **SC-002** — A frontline recipient can complete a standard email confirmation on a signed-out phone within one minute. At least 40% of confirmations in frontline workspaces use email.
- **SC-003** — Tallis’s auditor accepts the export without rework. Every sampled confirmation, including earlier rounds, deleted documents and departed staff, matches one person, method, timestamp and identifiable policy revision.
- **SC-004** — At the 10,000-person request and 2,000-row sheet limits, every eligible person is accounted for exactly once per covered document per round. No completed recipient receives a subsequent reminder for that round.
- **SC-005** — Release 1.15 reaches general availability with zero open P1 defects. Target design-partner beta is 18 February 2027, feature freeze 12 March and general availability 6 April.

## Assumptions

- **Evidence takes precedence over destructive withdrawal.** Keep withdrawn requests in clearly labeled restricted history. If the root is archived or deleted, close the cycle and retain admin access through workspace history. For deleted content, the last retained text serves as the reference PDF and is labeled accordingly. The exact attested revisions remain available separately.
- **Email identity and intent.** One-tap confirmation assumes an intentional action attributable to the recipient. On an unrecognized or shared device require proof of access to the originally addressed mailbox, without an Outline sign-in. A required typed name adds an input step. Earlier emails remain usable only during their original open round and while the assignment is eligible. Email excerpts are in the document’s original language.
- **Policy packs.** Fix the list of eligible published descendants at the start of each round. Include all listed chapters in the reference PDF. An email action identifies one outstanding chapter and offers the next after confirmation. Opening one chapter cannot confirm the pack.
- **Briefings.** A manager’s recorded attendance is a distinct attestation. When an owner requires a personal typed name, only the recipient can complete the assignment. A manager cannot type it on their behalf.
- **Membership and sharing.** Ordinary shares granted by an authorized owner follow existing sharing controls. Ending a request does not revoke ordinary document access. Losing read access prevents further confirmation until access is restored. Historical rows for people explicitly removed from the audience are labeled as removed and excluded from active totals.
- **Calendar and resumption.** Use the workspace calendar, defaulting to UTC, for deadlines and reminder limits. On re-enablement close expired requests and resume the current schedule without delivering missed reminders.
- **Dependencies and scope.** The feature relies on existing workspace identity, group management, sharing, revision history, email, notifications, audit history and export delivery. Release 1.15 excludes qualified signatures, quizzes, publication approvals, selective age-based re-attestation, direct GRC delivery and new Slack or Teams integrations.
