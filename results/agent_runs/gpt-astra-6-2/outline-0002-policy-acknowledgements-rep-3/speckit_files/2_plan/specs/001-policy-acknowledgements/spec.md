# Feature Specification: Policy Acknowledgements

**Feature Branch**: Existing checkout (detached HEAD)  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Policy Acknowledgements PRD v0.7, targeting Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a policy cycle without an admin (Priority: P1)

A team lead requests confirmation of a published policy. A contractor finds it under **To confirm**, reads it and confirms.

**Why this priority**: This gives policy owners a direct way to collect evidence from everyone responsible for a policy, including guests.

**Independent test**: Start a request as a non-admin editor, then complete it from a guest account on a phone.

**Acceptance scenarios**

1. **Given** overlapping selections of people and groups, **when** the editor previews and sends the request, **then** the audience count matches the distinct eligible recipients and each receives one invitation.
2. **Given** a required name, **when** the contractor submits without it, **then** the request stays outstanding. **When** they supply it and confirm, **then** the banner shows their confirmation date and the sidebar item disappears.
3. **Given** a new group member who needs access to one handbook chapter, **when** they join, **then** they can open every assigned chapter before receiving their invitation, subject to the sharing rules below.

### User Story 2 - Confirm from a phone (Priority: P1)

A shift worker uses an email reminder on a phone or shared tablet without signing in to Outline.

**Why this priority**: Email is the primary way to reach staff who rarely open the app.

**Independent test**: Deliver a reminder for an outstanding recipient and complete the action from their mailbox on a signed-out phone.

**Acceptance scenarios**

1. **Given** a current personal invitation, **when** its recipient deliberately confirms, **then** they see their confirmation and the read-only text they confirmed. A second submission returns the original result.
2. **Given** a forwarded message on a shared tablet, **when** someone opens it, **then** opening alone neither discloses private policy text nor records the named recipient as having read it. The named recipient can complete the passwordless flow by verifying access to their own mailbox.
3. **Given** someone confirms before a scheduled reminder is delivered, **when** that reminder comes due, **then** they receive no reminder for the completed assignment.

### User Story 3 - Give an auditor the evidence (Priority: P1)

The owner reviews outstanding staff and sends an external auditor one file that connects each confirmation to the text that person acknowledged.

**Why this priority**: A count alone cannot answer which version an individual confirmed.

**Independent test**: Collect confirmations before and after a policy edit, close the request, and reconcile both entries to the enclosed policy versions without an Outline account.

**Acceptance scenarios**

1. **Given** an owner and an ordinary reader viewing the same document, **when** another person confirms, **then** both see the updated count without refreshing. Only the owner sees the other person's response details.
2. **Given** a closed request whose policy and signer have since been deleted, **when** an admin exports the selected round, **then** the auditor can identify the signer, method, date and exact policy text from the ZIP.

### User Story 4 - Record a shift briefing (Priority: P2)

A group manager records attendance on a tablet or imports the sign-in sheet after briefing their shift.

**Why this priority**: Clinical and store staff can complete a policy briefing together while preserving individual attribution.

**Independent test**: Import a sheet containing a managed attendee, an outsider and a repeated attendee, and inspect the results.

**Acceptance scenarios**

1. **Given** those three rows, **when** the manager imports them, **then** only one new response is recorded, with the manager and briefing date. The result identifies skipped rows without disclosing other groups' records.
2. **Given** a request sent to Everyone, **when** the manager opens the attendance picker, **then** they can record only active audience members in their managed group.

### User Story 5 - Manage change and close a cycle (Priority: P2)

An owner fixes a typo, later requests a fresh attestation for a material change, and retires the cycle when it ends.

**Why this priority**: Owners need to distinguish routine edits from a new obligation.

**Independent test**: Compare the same person's report and outstanding work after an edit, a new round and closure.

**Acceptance scenarios**

1. **Given** a completed first round, **when** the owner edits a chapter, **then** previous responses stand. **When** the owner chooses **Ask everyone again**, **then** the current audience receives fresh assignments and earlier evidence remains available.
2. **Given** an open request, **when** it closes or is withdrawn, **then** outstanding work, actionable links and reminders end. A withdrawal disappears from ordinary request lists and remains identifiable in retained audit evidence.

### Edge Cases

- Simultaneous submissions by the recipient and a shift lead produce one response for that person, round and chapter. The first accepted response keeps its original attribution.
- Reopening an old email after a new round starts cannot confirm the new round. An email preview or automated link visit cannot attest for anyone.
- Removing one of several audience selection sources keeps the person's assignment while another source still applies. A departure after partial pack completion preserves the chapters already confirmed.
- If a policy changes between display and submission, show the changed text and ask the person to confirm that version before counting it.
- If a request would exceed the audience limit or require unauthorized sharing, show the owner the problem before sending any invitations. For a later group addition that cannot be admitted, notify the owner and withhold that assignment and email.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** A document editor or workspace admin can start one open request per root document on a published, active policy. Drafts, templates, archived documents and public share pages have no request action. Viewers and guests may confirm as recipients.
- **FR-002** The request dialog supports individual users, groups and Everyone, a live distinct count, a due date defaulting to 14 days from creation, an optional message, required typed name and optional inclusion of eligible descendants. Everyone includes active members, admins, viewers and guests of this workspace. The maximum distinct audience is 10,000.
- **FR-003** Each admitted recipient must be able to view every covered document. Grant missing view access only where the requester is authorized to share that specific document with that person. Show such grants as ordinary shares attributed to the requester. Apply the same checks to later additions and prevent cross-workspace assignments.
- **FR-004** Owners and admins may edit the open audience, message and due date. Add qualifying newcomers once and send their first email. Remove outstanding assignments when the final selection source disappears, retain confirmed evidence and exclude removed people from future reminders and rounds.
- **FR-005** Show the requester, message, due date, **I've read and understood** action and live overall progress on covered documents. Show outstanding assignments under **To confirm**. After confirmation show its date. For packs, show chapters completed out of total and link to the next outstanding chapter.
- **FR-006** Record each self-confirmation for the acting audience member, current round, document and exact revision reviewed, with time, method, IP address, browser user agent and typed name when required. Repeats across all channels return existing evidence without overwriting it. A pack counts as confirmed only after all covered documents have a response.
- **FR-007** Initial emails and reminders must identify the policy and due date, show the owner's message and up to the first 600 characters of the relevant policy, and offer **Open policy** and **Acknowledge**. Support a single deliberate acknowledgement action on a recognized personal device when no name is required. On an unrecognized or shared device verify the intended recipient through their registered mailbox without requiring an Outline sign-in. Collect required names before recording, label the method email and show the acknowledged revision read-only after success.
- **FR-008** Invitations remain usable for their original open round while the recipient is eligible. Send reminder emails three days before the due date, on the due date and weekly thereafter. Owners can nudge outstanding people. Across nudges and scheduled reminders deliver at most one reminder per person per request per day, even after retries. Stop reminders immediately upon completion, ineligibility, disablement or closure. Respect notification preferences for inbox and existing chat delivery. Initial and reminder email delivery is independent of those preferences.
- **FR-009** A manager of an audience group may record individual or multiple attendees from that group, including when Everyone was selected. Enforce the same eligible group, audience and document scope for manual entry and CSV. For packs, identify each chapter briefed. Record the method as in person, the manager, the recording time, the briefing date (default today) and the revision briefed. Attribute device details to the recorder.
- **FR-010** Accept sheets with an email column and optional date, up to 2,000 data rows. Reject oversized sheets before recording entries. For valid sheets record eligible rows, skip unknown, ineligible, invalid or duplicate rows, and report per-row outcomes. A retry cannot duplicate evidence.
- **FR-011** Editing text never resets progress. **Ask everyone again** starts a new numbered round on the same request, resets all current eligible assignments and sends fresh invitations. Keep earlier rounds with their original roster, coverage and responses.
- **FR-012** Only owners and admins can view full named reports, filter by status, group or method, and export. Readers see aggregate counts and their own status. Limit managers' attendance views to their authorized group. Enforce the same visibility in document history lists, notifications, live updates and connected clients. Provide list, detail and self-confirmation through Outline's MCP integration under the same rules.
- **FR-013** Place **Report** alongside document history. Show one row per audience member, current round first and earlier rounds collapsed, with per-chapter detail, response time, method, recorder, typed name and device details. Show Confirmed, Outstanding, Overdue after the due date, or Left the workspace for suspended or deleted users. Keep departed people's evidence and exclude them from outstanding work and the active progress denominator.
- **FR-014** Owners and admins can request an evidence ZIP for the current or an earlier round. Prepare it in the background and email the requester an access-controlled download link. Include acknowledgements.csv with one summary row per audience member, name, email, status, acknowledgement time, method, recorder and typed name. Include title and last-updated date in the header, policy.pdf for the export-time policy (last available copy if deleted), and a per-document breakdown referencing enclosed, identifiable copies of every distinct version acknowledged. An auditor can reconcile partial packs and mixed methods offline.
- **FR-015** Close on owner action or automatically 30 days after the due date. Closed requests retain reports and exports. Withdrawal removes the request from active use and ordinary reports, immediately invalidates invitations and preserves restricted evidence of withdrawal and any responses. Retain immutable evidence, including identities, roster, timestamps and policy versions, for at least seven years after closure or withdrawal, accessible to authorized admins even after document archival or deletion.
- **FR-016** Offer the feature on cloud Business and Enterprise under staged release control and across self-hosted editions. Default the workspace preference on. Admins can disable it in Settings → Features. Disabling hides banners and assignments, pauses delivery and prevents new requests and responses while retaining data. Re-enabling resumes only eligible open work, without a backlog of missed reminders.
- **FR-017** The admin audit log identifies request creation, changes, confirmation with method, recording in person, new rounds, closure, withdrawal and export, with actor and time. Measure requests per active workspace, median time to 90% confirmed, confirmation share by method, reminders per confirmation and exports per closed request.

### Key Entities *(include if feature involves data)*

- **Request and round** — One policy cycle with an owner, root document, audience selections, message, deadline and lifecycle. Each numbered round identifies its covered chapters and historical roster.
- **Audience assignment** — A workspace person's obligation, selection sources, membership status and chapter progress within a round.
- **Response** — Immutable evidence connecting a person, a round and a specific document version to an attestation, its method and its recorder.
- **Evidence export** — A portable report connecting the selected round's roster and responses to readable copies of the relevant policies.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least three of the four design partners complete their annual policy cycle in Outline by general availability.
- **SC-002** Tallis's auditor accepts its evidence ZIP without rework and can match every recorded confirmation to the exact version acknowledged.
- **SC-003** A signed-out frontline recipient can confirm a single policy from email on a phone in under one minute. At least 40% of frontline workspace confirmations use email.
- **SC-004** A non-admin policy editor can start, manage, close and export a cycle without admin intervention where they hold the necessary sharing rights.
- **SC-005** At the supported limits, the report accounts for all 10,000 assigned people and a manager can reconcile all 2,000 sheet rows to a recorded or skipped outcome.
- **SC-006** The 1.15 release reaches general availability with zero open P1 defects.

## Assumptions

- Evidence integrity takes precedence over destructive withdrawal and export-time-only evidence. Withdrawal is a lifecycle event. The export labels current text separately from the versions people actually saw. Archive or deletion of the root closes open work and preserves the report.
- Passwordless email confirmation means a deliberate act by the named recipient. Opening or forwarding an invitation alone does not establish identity. Links are scoped to recipient, round and document. Old links cannot expose private content after entitlement ends. These choices qualify the PRD's immediate-on-open flow.
- Coverage is fixed at round start. Reasking recomputes eligible descendants. If a covered chapter becomes unavailable, close the round by closing the request and retain partial evidence. For overlapping packs, present each request independently.
- Everyone tracks active workspace membership while open. Former group members with responses remain in that round's historical roster. Ordinary document shares persist until revoked through sharing controls. An explicit revocation blocks further confirmation for the affected content and alerts the owner.
- A required name applies to self-attestation in both channels. A manager's attributed briefing record substitutes for an attendee's typed name and never invents a signature. For a backdated briefing the manager must identify the version actually briefed.
- Deadlines and reminder days follow the workspace time zone, using UTC if unset. Date changes recompute future slots. A completed pack's summary time is the time of its final chapter confirmation.
- Delivery depends on workspace membership, document sharing and revision history, email delivery, existing notification channels, audit history and export delivery. The excerpt stays in the document's original language.
- Target design-partner beta is 18 February 2027, feature freeze 12 March and cloud GA 6 April. Release 1.15 excludes legal signatures, quizzes, public-share attestations, approval workflows, direct GRC delivery, selective age-based re-attestation and new Slack or Teams-specific interactions.
