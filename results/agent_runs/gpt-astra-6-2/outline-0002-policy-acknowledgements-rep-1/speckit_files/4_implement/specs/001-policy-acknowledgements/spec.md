# Feature Specification: Policy Acknowledgements

**Feature Branch**: Detached checkout  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Policy Acknowledgements PRD v0.7, targeting Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a policy cycle without an administrator (Priority: P1)

A team lead selects **Request acknowledgement** on a published policy. A contractor opens the policy from **To confirm**, reads it and selects **I’ve read and understood**.

**Why this priority** — Editors need to reach their own audience and see who still needs to respond.

**Independent test** — Give a non-admin editor a policy and select a group plus an individual guest.

**Acceptance scenarios**

1. **Given** the guest is also in the group, **when** the editor previews and sends, **then** the count includes the guest once and the guest can open the policy.
2. **Given** a typed name is required, **when** the guest submits a name and confirms twice, **then** the banner shows the original confirmation date, progress increases once and the item leaves To confirm.
3. **Given** an ordinary reader has the document open, **when** the guest confirms, **then** the reader sees updated totals while the editor can also see the guest’s row.

### User Story 2 - Confirm from a phone (Priority: P1)

A frontline worker uses a request or reminder email on a phone or shared tablet.

**Why this priority** — Staff who rarely sign in must be able to respond during a shift.

**Independent test** — Open a current invitation in a signed-out mobile browser and complete it.

**Acceptance scenarios**

1. **Given** a worker has the invitation, **when** they choose Acknowledge and deliberately confirm, **then** they see their dated receipt and the text they confirmed without signing in.
2. **Given** the invitation was forwarded to a shared mailbox, **when** another person opens it, **then** opening alone records nothing and the intended recipient is identified before confirmation.
3. **Given** the owner starts another round, **when** the worker uses the previous email, **then** it cannot confirm the new round or reveal policy text.

### User Story 3 - Deliver evidence to an auditor (Priority: P1)

An owner inspects the Report tab and requests an evidence file that an external auditor can read offline.

**Why this priority** — Each attestation must remain attributable to the policy text the person confirmed.

**Independent test** — Export a round in which two people confirmed different revisions and a third left the workspace.

**Acceptance scenarios**

1. **Given** a policy changed between confirmations, **when** the auditor opens the ZIP, **then** each response identifies its exact included text and the current policy is dated separately.
2. **Given** the document was deleted after close, **when** a workspace admin exports the round during retention, **then** the original identities, statuses and texts remain available.

### User Story 4 - Record a shift briefing (Priority: P2)

A group manager selects attendees or imports a sign-in sheet after a briefing.

**Why this priority** — One manager can record a shift’s participation while preserving who witnessed it.

**Independent test** — Import a sheet containing an attendee, a duplicate, an unknown email and a member of another shift.

**Acceptance scenario** — **Given** the manager leads only the first shift, **when** they submit that sheet, **then** the attendee has one receipt naming the manager and briefing date, and the result identifies skipped rows without disclosing other shifts’ records.

### User Story 5 - Maintain a handbook across rounds (Priority: P2)

An owner tracks chapter completion, corrects a typo, and later asks everyone to confirm a material change.

**Why this priority** — Owners need fresh evidence after substantive changes without repeatedly chasing staff over minor edits.

**Independent test** — Start with two chapters, confirm one, edit it, then start another round and close the request.

**Acceptance scenario** — **Given** a partially completed pack, **when** the owner edits a chapter, **then** chapter progress persists. **When** the owner asks everyone again, **then** current progress resets, earlier chapter receipts remain visible, and closing stops further reminders.

### Edge Cases

- Simultaneous confirmation from two channels preserves the first accepted receipt, including its method and revision.
- A person selected directly and through two groups remains eligible after leaving either group. Losing the last source ends outstanding work and preserves any existing evidence.
- At 10,001 distinct recipients, sending fails before anyone receives access or an invitation. Later group additions exceeding capacity are flagged to owners and receive neither until capacity is available.
- A request closed while a reminder or confirmation is pending accepts no further confirmation and sends no pending reminder.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Document editors, including people granted edit access directly, and workspace admins may start and manage requests. Only published, active, non-template documents qualify. Public share visitors cannot participate. Each covered document may belong to at most one open request.
- **FR-002** — Before Send, show the distinct live count for any combination of individuals, groups and Everyone, including active members, viewers and guests in this workspace. Require 1–10,000 distinct people. Offer a due date defaulting to 14 days from today, optional message, typed-name requirement and inclusion of published active descendants.
- **FR-003** — Sending grants each recipient missing view access on every covered document, visibly attributed to the requester in sharing. Show the access impact before Send. The requester must be authorized to grant every necessary share, including on descendants. If any share is unauthorized, identify the obstacle to the requester and leave the request, access and notifications unchanged.
- **FR-004** — While open, owners may edit audience, message and due date. Newly eligible group members receive the same access checks, shares and initial invitation. People with a response who lose their last selection source stay in the round’s report; partial receipts remain evidence. Suspended and deleted users appear as Left the workspace, retain their receipts and are excluded from outstanding work.
- **FR-005** — Each covered document shows the recipient the requester, deadline, message and personal action or dated confirmation. To confirm lists outstanding requests. Packs show personal chapters completed out of total and link to the next outstanding chapter. Overall confirmation requires every covered document.
- **FR-006** — Self-confirmation applies only to the acting recipient, identified round and covered document. Record recipient, document, exact revision presented, time, method (app or email), required typed name, IP address and browser. A changed revision between display and submission requires presenting the updated text before acceptance. Duplicate submissions return the original receipt.
- **FR-007** — Initial and reminder emails include the policy title, due date, owner’s message, first 600 characters of the policy (or all if shorter), Open policy and Acknowledge. Send directly to outstanding recipients regardless of routine email preferences. Inbox and existing chat delivery respect recipient settings.
- **FR-008** — A recipient can complete email confirmation without an Outline session. Opening or previewing the link records nothing. Identify the intended person and chapter, collect a typed name if required, and accept an affirmative action. A valid repeat shows the receipt and acknowledged text. Scope links to the recipient, document and issuing round. Invalidate access through them on removal, loss of eligibility, closure, withdrawal or re-ask.
- **FR-009** — Remind outstanding recipients three days before the deadline, on the due date and weekly thereafter. Nudge targets current outstanding recipients. Across scheduled and manual reminders, deliver at most one per person per request per calendar day. Recheck eligibility and outstanding status at delivery.
- **FR-010** — A current manager of a selected group may record attendance only for eligible audience members currently in that group. For Everyone, any workspace group qualifies under the same restriction. Apply identical rules to the picker and CSV. Select the covered documents actually briefed. Record method in_person, recorder, recording time, revision, recorder’s device details and briefing date (defaults to today). Never attribute the recorder’s device or name to the attendee.
- **FR-011** — Accept CSV sheets with email and optional date, up to 2,000 data rows. Reject larger sheets before recording any rows. Skip unmatched, ineligible or invalid rows, explain outcomes by row, and preserve existing receipts on duplicate import.
- **FR-012** — Edits preserve existing receipts and outstanding assignments. Ask everyone again starts a new round with all currently eligible recipients outstanding and a fresh initial invitation. Preserve each earlier round’s roster, document versions and responses.
- **FR-013** — Readers see live aggregate progress and only their own details. The Report tab beside History is restricted to editors and workspace admins. Apply the same visibility to lists, individual requests, live updates and connected tools. Managers’ limited attendance picker grants no general report access.
- **FR-014** — Report one row per audience member with Confirmed, Outstanding, Overdue or Left the workspace, time, method, recorder, typed name when supplied, IP and browser. Show per-document detail for packs, filters by status, group and method, and collapsed earlier rounds. Overdue begins after the due date. Show eligible completed people over eligible people, counting a partially completed person as outstanding.
- **FR-015** — An authorized owner or admin can export the current or a selected earlier round in the background and receive a download link by email. Restrict download to authorized requesters. Include acknowledgements.csv with one row per audience member, name, email, status, acknowledged at, method, recorded by and typed name. Include policy title and last-updated date in the header and policy.pdf showing the policy at export time (last retained text if deleted). Include chapter-level receipts and uniquely identified copies of every acknowledged revision in the ZIP so mixed versions can be verified offline.
- **FR-016** — Close on owner action or 30 days after the due date. Close ends banners, reminders and further responses; reports and exports remain available. Withdraw removes the mistaken request from active work and normal completed-request history immediately. Retain a clearly labelled restricted withdrawal record with existing evidence. Preserve receipts, attributable identities and corresponding policy texts for at least seven years from recording, including after archive, deletion, withdrawal or departure. No actor may edit or delete a receipt during retention.
- **FR-017** — Offer acknowledgements on Business and Enterprise cloud plans under staged rollout (internal, design partners on 18 February 2027, general availability on 6 April 2027), and in every self-hosted edition. Default the workspace preference on; only admins can change it in Settings → Features. Disabling hides banners and outstanding work, prevents sends and confirmations, and preserves evidence.
- **FR-018** — Connected MCP clients can list requests, inspect a request and confirm for the acting user with the same eligibility, evidence and privacy rules as Outline. Workspace admins can audit creation, edits, confirmation with method, in-person recording, new rounds, closure, withdrawal and export.
- **FR-019** — Measure requests started per active workspace, median time to 90% confirmed, confirmation share by method, reminder emails per confirmation and exports per closed request.

### Key Entities

- **Request and round** — A policy owner’s invitation, its covered documents, audience selections, message, deadline and lifecycle. Each round identifies a distinct call for confirmation.
- **Audience member** — A workspace person assigned through one or more selections, with round eligibility and retained identity for reporting.
- **Receipt** — Immutable evidence for one person, document and round, linked to the exact text and circumstances of the attestation.
- **Evidence export** — A downloadable round roster, receipts and dated policy texts for an external auditor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a signed-out phone acceptance test, a recipient who has read the policy can confirm in under one minute. At least 40% of confirmations in frontline workspaces come from email.
- **SC-002** — At least three of four design partners run their annual policy cycle in Outline. Tallis’s auditor accepts its export without rework.
- **SC-003** — Every sampled receipt in a mixed-version export can be matched offline to one person, document version, method and recording time, including after departure or document deletion.
- **SC-004** — An authorized non-admin editor completes creation through export without admin intervention. A 10,000-person request and a 2,000-row sign-in sheet complete with the expected distinct counts.
- **SC-005** — Release 1.15 reaches general availability with zero open P1 bugs.

## Assumptions

- Withdrawal cancels operational work; the seven-year evidence commitment takes precedence over destructive withdrawal. Admins can retrieve evidence after document deletion. Archiving or deleting a covered document closes its open request to preserve the round as it stood.
- The export-time PDF serves as current context. Historical texts and chapter receipts supplement it because two people may attest to different revisions in the same round.
- Email attests to use of the named recipient’s invitation. Forwarding cannot establish who actually held the phone. The passwordless flow therefore identifies the intended recipient and requires an explicit submission; automated opens cannot attest. Typed names apply to self-attestations; witnessed briefings use the manager’s attribution.
- Everyone resolves at Send; selected groups track later membership changes. A round freezes its pack of published descendants. A new round resolves the pack again. People losing their last source cease receiving reminders even if partial evidence remains. Request-created shares behave like ordinary document shares and can be revoked independently; losing read access prevents confirmation.
- Use the workspace calendar for deadlines, briefing dates and reminder limits, with UTC as fallback. Resuming after disablement sends only currently due reminders and honors the original closure date.
- Dependencies are workspace identities, group roles, document sharing and revision history, existing email/chat delivery and background file exports. Policy excerpts stay in the author’s language. Full-audience re-asks are the only re-ask mode in 1.15.
- Qualified signatures, comprehension quizzes, pre-publication approvals, direct GRC delivery, selective age-based re-attestation and dedicated Slack or Microsoft Teams reminder experiences are outside this release.
