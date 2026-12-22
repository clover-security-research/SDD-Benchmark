# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Policy Acknowledgements' (Draft v0.7, target release 1.15): let the people who own a policy ask a set of people to read it and confirm that they have, and give them and their auditors a trustworthy record of who confirmed, when, how and what they confirmed."

## Overview

Policy owners (anyone who can edit a published document) ask people, groups or everyone in the workspace to read a policy and confirm they have read and understood it. Audience members confirm from a banner in the document or from a one-tap button in the request and reminder emails without needing to be signed in. Group managers record confirmations for people briefed in person. Owners and workspace admins follow progress in a Report tab and export an evidence package for auditors. The resulting record must hold up as audit evidence (SOC 2, ISO 27001, HIPAA, PCI DSS, HR practice): who confirmed, which version, when and how, kept for seven years and never altered once given.

Several mechanisms proposed in the PRD conflict with its own goals (G1 evidence integrity, G4 privacy) or with existing workspace permissions. This specification resolves those conflicts; each resolution is listed under **Assumptions → Decisions that refine the PRD** so reviewers can see where the spec deliberately departs from the PRD text.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start a request and confirm in Outline (Priority: P1)

A policy owner opens a published policy, chooses **Request acknowledgement**, picks people, groups or Everyone, sets a due date (default 14 days), an optional message and whether a typed name is required, and sends. Audience members see a banner on the document ("Priya asked you to read and confirm this policy by 21 January") and the request in their **To confirm** list. After reading, they press **I've read and understood** (typing their name first if required) and the banner changes to "You confirmed on 9 January".

**Why this priority**: This is the smallest slice that replaces the spreadsheet/Google Forms process: a request, an audience, and a recorded confirmation tied to the version read. Every other story builds on it.

**Independent Test**: Create a request on a published document for two users, sign in as one of them, confirm, and verify the stored record (person, time, method "in Outline", version confirmed, typed name) and that the banner and To confirm list update for that person only.

**Acceptance Scenarios**:

1. **Given** a published, non-archived document the owner can edit with no open request, **When** the owner sends a request to a group of 12 people, **Then** a request exists with an audience of 12, each audience member sees the banner and a To confirm entry, and an audit event records who started it.
2. **Given** a draft, template, archived or deleted document, **When** anyone tries to start a request, **Then** it is refused with a clear message.
3. **Given** a document with an open request, **When** an owner tries to start a second request, **Then** it is refused and the owner is pointed to the existing request.
4. **Given** a request that requires a typed name, **When** an audience member presses **I've read and understood** with an empty name, **Then** nothing is recorded and they are asked to type their name.
5. **Given** an audience member who already confirmed in the current round, **When** they confirm again, **Then** no second record is created and the existing confirmation is returned.
6. **Given** a user who is not in the audience, **When** they open the document, **Then** they see no confirm button and cannot record a confirmation for the request.
7. **Given** a viewer or guest, **When** they open the document menu, **Then** **Request acknowledgement** is not offered.
8. **Given** a person who has been viewing the document while an owner saved an edit, **When** they press **I've read and understood**, **Then** they are told the policy changed since they opened it and must review the current version before the confirmation is recorded against it.

---

### User Story 2 - Acknowledge from the email without signing in (Priority: P1)

Frontline staff (store staff, clinicians, drivers) receive the request email on their phone. It shows the owner's message, the due date, a short excerpt, **Open policy** and **Acknowledge**. Tapping **Acknowledge** opens a page with the full policy text and a single **Confirm** button; pressing it records the confirmation (method "from email") and shows "Thanks, Ana — your acknowledgement was recorded". No sign-in is needed. Reminders follow 3 days before the due date, on the due date, and weekly afterwards until the person confirms or the request closes.

**Why this priority**: Frontline audiences rarely sign in; without this path the design partners' largest audiences (Harbor & Pine, Meridian, Corvid) cannot use the feature (G2).

**Independent Test**: Send a request, open the Acknowledge link from the captured email in a browser with no session, confirm, and verify a "from email" record for the addressed person in the current round; repeat the link and verify no duplicate.

**Acceptance Scenarios**:

1. **Given** an outstanding audience member, **When** they open the Acknowledge link without a session, **Then** they see the policy and a Confirm button, and nothing is recorded until they press it.
2. **Given** an automated link scanner or mail-preview service fetches the Acknowledge link, **When** it only loads the page, **Then** no confirmation is recorded.
3. **Given** the person presses Confirm, **When** the request is open and in the round the link was issued for, **Then** a "from email" confirmation is recorded for the addressed person against the version displayed on the page, and the page says so.
4. **Given** the person already confirmed in this round, **When** they open the link, **Then** the page shows their existing confirmation and the policy with no Confirm button.
5. **Given** a link whose token was altered, a link for a closed or withdrawn request, a link from an earlier round, a link for a suspended or removed person, or a link while the feature is turned off for the workspace, **When** it is opened, **Then** nothing is recorded, no policy text is shown, and a neutral message explains the link is no longer valid (with a sign-in option where relevant).
6. **Given** a request open for a month, **When** the person uses the first email after returning from holiday, **Then** the link still works for the current round.
7. **Given** a person confirms in the app on 9 January, **When** the next reminder slot arrives, **Then** no reminder is sent to them.
8. **Given** the hourly reminder run executes twice for the same slot, **When** reminders are evaluated, **Then** each person receives at most one email for that slot and at most one email per day for the request.

---

### User Story 3 - Report progress privately and export evidence (Priority: P1)

Owners and workspace admins open a **Report** tab next to the document's History: one row per audience member with status (Confirmed, Outstanding, Overdue, Left the workspace), date, method, recorded by, typed name, the version confirmed, and device details (IP address and browser). They filter by status, group and method, **Nudge** everyone outstanding, and **Export evidence**, which produces a downloadable package containing a spreadsheet of every audience member and the policy as confirmed, delivered by an emailed link when ready. Everyone else in the audience sees only their own status and the overall progress ("212 of 260 confirmed").

**Why this priority**: Auditor-acceptable evidence is the core business reason (G1) and privacy by default (G4) is a hard requirement for HR and healthcare customers.

**Independent Test**: With a request where some people confirmed by different methods, verify as owner that the Report tab shows all rows and the export contains matching rows and the confirmed versions; verify as a plain reader that only own status and aggregate counts are available, both in the UI and from the underlying data the app receives (including live updates).

**Acceptance Scenarios**:

1. **Given** an owner or admin, **When** they open the Report tab, **Then** they see every audience member's row for the current round and, collapsed, earlier rounds.
2. **Given** a reader of the document who is not an owner or admin, **When** they view the document or the request, **Then** they receive their own status and aggregate progress only — never other people's names, statuses, typed names, IP addresses or browsers.
3. **Given** someone confirms while others have the document open, **When** the confirmation is recorded, **Then** the progress count updates live for everyone viewing, and row details update live only for owners and admins.
4. **Given** an owner exports evidence, **When** the export finishes, **Then** the owner receives an email with a download link; only the requester of the export and workspace admins can download it.
5. **Given** the export, **When** an auditor opens it, **Then** the spreadsheet has one row per audience member (name, email, status, acknowledged at, method, recorded by, typed name, version confirmed) with the document title and export time in the header, and the package contains the text of each version that anyone confirmed, labelled so each row can be matched to the text it confirmed.
6. **Given** a typed name or user name beginning with `=`, `+`, `-` or `@`, **When** the spreadsheet is opened in a spreadsheet program, **Then** it is displayed as text and not evaluated as a formula.
7. **Given** a suspended or deleted user who had confirmed, **When** the report is viewed, **Then** they appear as "Left the workspace", keep their confirmation details, and are excluded from the outstanding count.
8. **Given** an owner presses **Nudge**, **When** reminders go out, **Then** only outstanding, active audience members are emailed and the one-per-day limit is respected.

---

### User Story 4 - Policy owners manage the request lifecycle (Priority: P2)

Owners change the audience, due date or message of an open request, **Ask everyone again** after a material change (new round: everyone becomes outstanding and is emailed; earlier rounds stay in the report), **Close request** (also automatic 30 days after the due date), and **Withdraw** a request started by mistake. Small edits to the policy during a request never reset anyone.

**Why this priority**: Required for real annual cycles and for recovering from mistakes, but a first release could function with create/confirm/report alone.

**Independent Test**: Run a request through edit → re-ask → close, and separately create-then-withdraw, verifying statuses, emails and retained records at each step.

**Acceptance Scenarios**:

1. **Given** an open request with confirmations, **When** an owner edits the document text, **Then** no round starts, existing confirmations stay, and reminders continue only for outstanding people.
2. **Given** an open request in round 1, **When** an owner chooses **Ask everyone again**, **Then** round 2 starts, all active audience members become outstanding and get a new email, round 1 confirmations remain visible under "Earlier rounds", and round 1 email links stop recording confirmations.
3. **Given** a request whose due date passed 30 days ago, **When** the scheduled run executes, **Then** the request closes, banners, To confirm entries and reminders stop, and the report and export remain available.
4. **Given** an owner withdraws a request, **When** withdrawal completes, **Then** banners, To confirm entries, reminders and email links stop immediately, the request disappears from the document's normal report view, any confirmations already given are kept (marked as belonging to a withdrawn request) and remain visible to workspace admins and in the audit log, and view access granted solely by this request is revoked.
5. **Given** an owner removes a person from the audience of an open request, **When** that person had already confirmed, **Then** their confirmation is kept and shown in the report.
6. **Given** the owner who started a request loses edit access to the document, **When** another person who can edit it opens the request, **Then** they can manage it.

---

### User Story 5 - Record in-person briefings (Priority: P2)

At the morning huddle a charge nurse (a manager of a group in the audience) opens the request, chooses **Record in person**, ticks attendees from the members of the group they manage, and saves; each row shows "In person — recorded by Ana Ruiz" with the briefing date. Alternatively they upload the paper sign-in sheet as a CSV file (column `email`, optional `date`) of up to 2,000 rows.

**Why this priority**: Critical for clinical and retail design partners but secondary to self-service confirmation.

**Independent Test**: As a group manager, record two group members in person, and upload a sheet containing valid, unknown and out-of-scope emails; verify recorded rows, the per-row results, and that nothing is recorded for people outside the manager's group.

**Acceptance Scenarios**:

1. **Given** a manager of group G where G is in the audience (or the request goes to Everyone), **When** they record in person for members of G who are in the audience, **Then** "in person" confirmations are recorded with the recorder and briefing date (default today).
2. **Given** the same manager, **When** they try to record for someone who is not a member of a group they manage, or who is not in the audience, **Then** that person is refused and reported back.
3. **Given** a manager tries to record an in-person confirmation for themselves, **When** they save, **Then** it is refused and they are asked to confirm for themselves instead.
4. **Given** a sheet with 2,001 data rows, **When** it is uploaded, **Then** it is rejected without recording anything and the limit is explained.
5. **Given** a sheet with rows whose emails do not match a workspace user, rows for people outside the manager's scope, duplicate rows and malformed or future dates, **When** it is uploaded, **Then** valid rows are recorded and every other row is reported back with its reason.
6. **Given** a person who already confirmed in the current round, **When** they appear on a sheet, **Then** their existing confirmation is unchanged and the row is reported as already confirmed.

---

### User Story 6 - Group membership changes and policy packs (Priority: P3)

Audiences that include groups stay current: people who join a group while the request is open join the audience and get the first email; people who leave keep their record if they had confirmed, and drop out otherwise. A request on a document with nested documents can cover them all ("policy pack", e.g. the Employee Handbook and 12 chapters); the banner on each covered document shows "3 of 13 documents confirmed" and links to the next unconfirmed one.

**Why this priority**: Valuable for long-running and handbook-style requests but not needed for a single-policy cycle.

**Independent Test**: Add a user to an audience group mid-request and verify audience, access and email; create a pack request, confirm a subset of documents and verify per-document and overall status.

**Acceptance Scenarios**:

1. **Given** an open request that includes group G, **When** a user is added to G, **Then** they join the audience, receive view access where needed (subject to FR-009), and receive the first email once.
2. **Given** a user who leaves G before confirming, **When** the change is processed, **Then** they leave the audience unless they are in it through another route (directly, another group, or Everyone).
3. **Given** a pack of 13 documents, **When** a person confirms 3, **Then** their overall status is Outstanding, the banner shows "3 of 13 documents confirmed", and the owner's report shows per-document status.
4. **Given** a pack, **When** a person confirms all 13 in the current round, **Then** they count as Confirmed and reminders stop.
5. **Given** a nested document added to the pack's parent after the request started, **When** the request is viewed, **Then** the set of covered documents is the set fixed when the request was sent (or last updated by an owner), so progress does not silently regress.

---

### User Story 7 - Workspace control and assistant access (Priority: P3)

Workspace admins can turn the feature off in Settings → Features (banners, reminders, email links and new requests stop; data is kept) and see acknowledgement events in the audit log. People using the workspace's AI assistant integration can list their pending requests, see a request, and confirm for themselves.

**Why this priority**: Operational controls and integrations matter for rollout but not for the core flow.

**Independent Test**: Toggle the preference and verify banners, reminders and email links stop and resume without data loss; use the assistant tools to list and confirm and verify the record is marked as made through an integration.

**Acceptance Scenarios**:

1. **Given** the feature is turned off, **When** anyone opens a covered document or an email link, **Then** no banner or confirmation path is shown and no reminders are sent; turning it back on restores open requests unchanged.
2. **Given** a person confirms through the assistant integration or an API key, **When** the record is created, **Then** its method shows it was made through an integration (distinct from in Outline, from email and in person), and it is subject to the same audience and typed-name rules.
3. **Given** any create, update, confirm, in-person record, re-ask, close, withdraw or export, **When** it happens, **Then** an audit event is written that workspace admins can see.

---

### Edge Cases

- **Document archived, deleted or moved during an open request**: archiving or deleting closes the request (no more banners or reminders); records, report and export remain available to admins and to anyone who can still manage the request; the export uses the stored confirmed versions, not the live document. Moving to a collection the audience cannot see does not grant new access beyond FR-009.
- **Document unpublished**: treated like archiving for the request (closed); records kept.
- **Person leaves the workspace** (suspended or deleted): shown as "Left the workspace", excluded from the outstanding count, no emails, email links invalid, confirmations kept.
- **Person returns** (reactivated): becomes outstanding again if they have no confirmation in the current round.
- **Forwarded email**: the link page shows a "You're confirming as Ana Ruiz (a•••@example.com). Not you? Don't confirm." notice. Confirmations from a link are always attributed to the addressed person and device details are recorded so disputes can be investigated.
- **Owner selects Everyone in a workspace with guests**: the dialog shows how many people are in the audience and how many of them will be given view access, before sending.
- **Audience over 10,000 people**: sending is refused with an explanation; the live count makes this visible beforehand.
- **Owner lacks permission to manage access** to a covered document while some audience members cannot open it: see FR-009.
- **Typed name differs from the account name**: accepted and stored as typed (it is an attestation, not identity proof); the report shows both.
- **Concurrent confirmations** from app and email by the same person: exactly one confirmation exists for that person, document and round.
- **Due date in the past or more than one year ahead** when creating or updating: refused.
- **Due date moved after reminders were sent**: reminders are recomputed from the new date; already-sent slots are not re-sent.
- **Request reaches 30 days after due date while some people are outstanding**: they remain Overdue in the closed report.
- **Retention**: confirmations, audience membership history and confirmed versions remain retrievable for at least seven years, including after the document is deleted or permanently deleted from the trash, or the person is deleted.

## Requirements *(mandatory)*

### Functional Requirements

**Starting and managing requests**

- **FR-001**: The system MUST let anyone who can edit a published, non-archived, non-template document (and workspace admins) start an acknowledgement request on it; drafts, templates, archived and deleted documents MUST NOT have requests.
- **FR-002**: A document MUST have at most one open request at a time; closed requests MUST stay listed in that document's request history for owners and admins.
- **FR-003**: The audience MUST be any combination of individual users, groups and Everyone (all active members, viewers and guests). The dialog MUST show a live count of distinct people and refuse audiences over 10,000.
- **FR-004**: The request MUST capture a due date (default 14 days from today; not in the past, at most one year ahead), an optional message (plain text, length-limited), whether a typed name is required, and, when the document has nested documents, whether nested documents are covered. The set of covered documents MUST be fixed when the request is sent and change only when an owner updates the request.
- **FR-005**: Owners (people who can edit the document) and workspace admins MUST be able to change the audience, due date and message of an open request, ask everyone again, close it, withdraw it, nudge outstanding people and export evidence, without involving a workspace admin.
- **FR-006**: Requests MUST close automatically 30 days after the due date, and immediately when the document is archived, unpublished or deleted. A closed request keeps its report and export; banners, To confirm entries, reminders and email links stop.
- **FR-007**: **Withdraw** MUST stop the request entirely (banners, To confirm entries, reminders, email links) and remove it from the document's normal report view. It MUST NOT delete any confirmation already given: such confirmations are retained, labelled as belonging to a withdrawn request, and remain visible to workspace admins, in the audit log and in admin evidence exports. View access granted solely by the withdrawn request MUST be revoked unless the person has since been given access some other way.

**Audience and access**

- **FR-008**: Group audiences MUST stay current while the request is open: people who join an audience group join the audience and receive the first email once; people who leave remain in the audience if they already confirmed in any round, and otherwise leave it unless they are still included through another route.
- **FR-009**: Audience members who cannot open a covered document MUST be given view access to it, visible in the document's sharing settings, only when the person granting it (the request's owner acting at that moment) is permitted to manage access to that document under existing workspace rules. If the owner cannot grant access to some covered document, the dialog MUST list the affected people and documents and MUST NOT send until they are removed from the audience or access is arranged; for people added later through a group, the system MUST NOT grant access, MUST NOT email them, and MUST flag them in the report as "Can't open the policy" for owners to resolve. Access MUST never be granted to documents outside the request's covered set.
- **FR-010**: A person MUST only be able to confirm (in any way) a covered document that they can currently open.

**Confirming**

- **FR-011**: Audience members MUST see a banner on every covered document and an entry in their To confirm list until they have confirmed every covered document in the current round. The banner MUST show the owner's name, due date, message and overall progress; for packs it MUST also show "N of M documents confirmed" and link to the next unconfirmed document.
- **FR-012**: Confirming in Outline MUST record, for the current round: the person, the covered document, the method ("in Outline"), the time, the typed name when required, the IP address and browser, and the exact version of the document content that was presented to the person. If the document changed after the person loaded it, the system MUST ask them to review the current version before recording.
- **FR-013**: Each person MUST have at most one confirmation per covered document per round, including under concurrent attempts; repeat confirmations MUST return the existing confirmation without changing it.
- **FR-014**: Once recorded, a confirmation MUST NOT be editable or deletable by anyone through the product, including owners and admins, and MUST be retained for at least seven years regardless of later document archiving, deletion or permanent deletion, request closure or withdrawal, and user suspension or deletion. The text of every confirmed version MUST be retained alongside it.
- **FR-015**: When a request requires a typed name, confirmations without a non-empty typed name MUST be refused for in-Outline, email and integration confirmations.

**Email confirmation**

- **FR-016**: Request and reminder emails MUST include the message, due date, the first 600 characters of the policy, **Open policy** and **Acknowledge**. They MUST be sent to outstanding, active audience members who can open the policy, regardless of in-app notification preferences.
- **FR-017**: The **Acknowledge** link MUST work without a session. It MUST carry an unguessable, tamper-evident token bound to the specific person, request and round, verifiable by the server, and MUST be valid only while that request is open, in that round, the person is active and in the audience, and the feature is enabled.
- **FR-018**: Opening the Acknowledge link MUST NOT record anything by itself. It MUST show who is confirming, the full policy text read-only, a typed-name field when required, and an explicit Confirm action; only that action records a "from email" confirmation for the addressed person, against the version shown. If they already confirmed in the round, the page MUST show the existing confirmation and the policy.
- **FR-019**: Invalid, expired, tampered, wrong-round and closed-request links MUST NOT reveal policy text or whether the person exists, and repeated failed or rapid attempts MUST be rate limited.
- **FR-020**: Reminders MUST be sent 3 days before the due date, on the due date, and weekly afterwards until the person confirms or the request closes, at most one email per person per day per request (including nudges), and each reminder slot MUST be sent at most once per person and round even if processing repeats.
- **FR-021**: Audience members MUST also receive an in-app notification for new requests and new rounds that respects their notification settings for in-app and chat delivery.

**In-person briefings**

- **FR-022**: A user who manages a group MUST be able to record "in person" confirmations only for audience members who are members of a group they manage, where that group is part of the request's audience (any group counts when the request goes to Everyone). They MUST NOT record for themselves.
- **FR-023**: In-person confirmations MUST store who recorded them, the briefing date (default today; not in the future; not before the request started), and the recorder's IP address and browser.
- **FR-024**: Managers MUST be able to upload a CSV sign-in sheet (column `email`, optional `date`) of at most 2,000 data rows that they uploaded themselves. Oversized sheets MUST be rejected while reading, before anything is recorded. Each row MUST be reported back as recorded, already confirmed, unknown email, out of scope, duplicate, or invalid date.

**Rounds and changes**

- **FR-025**: Edits to a covered document during an open request MUST NOT start a new round or change existing confirmations.
- **FR-026**: **Ask everyone again** MUST start a new round in which all active audience members are outstanding and receive the first email again; earlier rounds' confirmations MUST remain viewable under "Earlier rounds" and earlier rounds' email links MUST stop recording.

**Reporting and privacy**

- **FR-027**: Statuses MUST be: Confirmed (all covered documents confirmed in the current round), Outstanding (before the due date), Overdue (after the due date), Left the workspace (suspended or deleted; excluded from outstanding counts, confirmations kept), and Can't open the policy (FR-009).
- **FR-028**: Only the request's owners (people who can edit the document) and workspace admins MUST be able to see who has and hasn't confirmed, typed names, methods, recorders, IP addresses and browsers. Any other reader of the document MUST receive only their own status and aggregate progress, from every channel the product uses (screens, data responses, live updates, notifications, integrations).
- **FR-029**: Progress ("212 of 260 confirmed") MUST update live on the banner and in the Report tab for people viewing the document; per-person details MUST be pushed live only to people allowed to see them under FR-028.
- **FR-030**: The Report tab MUST support filtering by status, group and method, and show current-round rows plus collapsed earlier rounds. For packs it MUST show per-document status.
- **FR-031**: **Export evidence** MUST run in the background and email the requester a download link when ready, like existing collection exports. Only the export's requester and workspace admins MUST be able to download it.
- **FR-032**: The export MUST contain a spreadsheet with one row per audience member in the current round (name, email, status, acknowledged at, method, recorded by, typed name, briefing date, confirmed version identifier and timestamp), with the document title, last-updated date and export time in the header, plus a PDF of each document version that was confirmed and a PDF of the current version, named so each row maps to the text it confirmed. Cell values MUST be neutralized so spreadsheet programs do not evaluate them as formulas.

**Configuration, limits and audit**

- **FR-033**: Workspace admins MUST be able to turn the feature off and on (on by default). Off hides banners and To confirm entries, stops reminders, invalidates email links and prevents new requests, while keeping all data.
- **FR-034**: The feature MUST be available to Business and Enterprise plans on cloud and to all self-hosted editions, and MUST be controllable by a server-level rollout switch.
- **FR-035**: The system MUST write audit events, visible to workspace admins, for create, update, confirm (with method), record in person, re-ask, close, withdraw, export and access grants or revocations made by a request.
- **FR-036**: The workspace's AI-assistant integration MUST be able to list the current user's requests, show a request (subject to FR-028), and confirm for the current user only; such confirmations MUST be recorded with a distinct "via integration" method.

### Key Entities *(include if feature involves data)*

- **Acknowledgement request**: A request on one document (optionally covering its nested documents as a fixed set). Attributes: workspace, document, covered documents, creator, audience definition (users, groups, Everyone), message, typed-name requirement, due date, current round number, state (open, closed, withdrawn) with timestamps. Must not be physically deleted while it has confirmations.
- **Audience membership**: A person's inclusion in a request: how they were included (directly, through a group, through Everyone), when, access status (can open / access granted by this request / can't open), and removal time if they left the audience.
- **Acknowledgement (confirmation)**: Immutable record that a person confirmed a covered document in a round. Attributes: request, round, person, document, confirmed version (with retained text), method (in Outline, from email, in person, via integration), recorded by (for in person), typed name, briefing date, IP address, browser, time. Unique per request, round, person and document. Survives deletion of the document and the person.
- **Reminder delivery**: Record that a specific email (first, reminder slot, or nudge) was sent to a person for a request round, used to enforce once-per-slot and once-per-day limits.
- **Evidence export**: A background export of a request's report and confirmed versions, owned by its requester, with a time-limited download.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A frontline audience member can go from opening the email on a phone to a recorded confirmation in under 1 minute, without signing in.
- **SC-002**: A policy owner who is not a workspace admin can start a request for 500 people in under 2 minutes, with no admin involvement.
- **SC-003**: For 100% of audience members, the evidence export states whether they confirmed, when, how and the exact text they confirmed; an auditor can match every confirmed row to its text without asking the owner.
- **SC-004**: 0 confirmations are recorded by merely opening or pre-fetching an email link, and 0 confirmations are altered or lost after a document edit, withdrawal, document deletion or user deletion (verified by tests and audit sampling).
- **SC-005**: 0 instances of a non-owner, non-admin reader receiving another person's acknowledgement status or device details through any channel (verified by permission tests on every screen, response and live update).
- **SC-006**: Progress counts visible to viewers reflect a new confirmation within 5 seconds.
- **SC-007**: No audience member receives more than one acknowledgement email per day per request, and reminders stop for 100% of people within one reminder cycle of their confirming.
- **SC-008**: An evidence export for a 10,000-person request is delivered within 15 minutes.
- **SC-009**: At GA, 3 of 4 design partners run their annual policy cycle in Outline, at least one auditor accepts the export without rework, and at least 40% of confirmations in frontline workspaces come from email.

## Assumptions

### Decisions that refine the PRD

- **Email link does not record on open** (PRD §10 says opening the link records). Corporate mail security (link scanners, Safe Links, previews) fetches links automatically, which would create false attestations and destroy evidence value (G1). The link now opens a page with the policy and an explicit Confirm action; this still meets the one-minute, no-sign-in goal (G2).
- **Email link tokens are bound to person, request and round**, not just the audience row, so earlier-round links cannot satisfy a re-ask, and they stop working when the request closes, is withdrawn, the feature is turned off or the person leaves.
- **Withdraw does not delete confirmations** (PRD §5.7/§7 cascades deletion). This contradicts G1 ("nobody edits or deletes an acknowledgement once it has been given"). Withdrawal hides the request and stops everything, but retains confirmations for admins and the audit log, and revokes access granted only by the request so a mistaken Everyone request does not leave the policy shared with everyone.
- **Records survive document and user deletion** (G1). Confirmations and confirmed version text must not be removed when the document or person is deleted, rather than cascading.
- **Automatic view access requires permission to manage access** (PRD FR-4/§7). In this workspace, editing a document does not imply permission to share it; granting view access on the strength of edit rights alone would let a requester expose restricted documents to anyone, including guests. Access is granted only where the owner may already manage access, checked when it is granted (including later group joins).
- **Privacy of live updates and request info** (PRD §7/§9 send full responses, including IP and browser, to everyone who can read the document). This contradicts G4. Readers receive only their own status and aggregate progress; per-person details go only to owners and admins.
- **In-person recording scope** (PRD §11 lets any group manager record for anyone when a request goes to Everyone). Group managers can add members to their own groups, so this would let any group manager attest on behalf of any person. Recording is limited to members of groups the recorder manages, never for themselves, and always attributed to the recorder.
- **Confirmed version** is the exact content presented to the person, not "latest stored revision at confirmation time", which can differ from what was read if the document was edited or revisions lag. The export includes the confirmed versions, not only the current text (auditors ask "which version").
- **Integration confirmations** (PRD §7 MCP) are allowed for the current user only and recorded with a distinct method so evidence does not misrepresent how the attestation was made.

### Resolved open questions and other defaults

- Policy pack status (PRD §14 Q1): overall Confirmed only when every covered document is confirmed; owners see per-document status.
- Email excerpt is not localised when the recipient's language differs (PRD §14 Q2).
- Quizzes, "only people who confirmed more than N months ago" re-ask, Microsoft Teams cards and GRC integrations are out of scope (PRD §14 Q3–Q5, non-goals).
- Legally binding e-signatures, approval workflows, and acknowledgements on drafts, templates or public share links are out of scope.
- Retention is seven years from the confirmation; deletion after that is a separate future capability.
- Who can see the Report tab: the request's owners (anyone who can currently edit the document) and workspace admins; managers who record in person see only the audience members in their scope and their own recordings.
- Device details (IP address and browser) are collected for every confirmation for dispute investigation, and are shown only to owners and admins.
- Email links remain usable for the life of the open round (no shorter expiry), per PRD; the token-binding and explicit-confirm decisions mitigate forwarding and prefetch risk.
- The message is plain text, limited to 1,000 characters; the typed name is limited to 255 characters.
- Existing workspace notifications, email delivery, background jobs, file exports, document-to-PDF rendering, sharing memberships, groups and audit events are reused.
- Dates in banners and emails use the recipient's language and the workspace's time zone conventions already used by notifications.
