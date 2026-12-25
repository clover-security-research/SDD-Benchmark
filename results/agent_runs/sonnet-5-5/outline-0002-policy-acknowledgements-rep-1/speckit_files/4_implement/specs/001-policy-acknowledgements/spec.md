# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Policy Acknowledgements PRD (v0.7): let policy owners ask people, groups or everyone to read a published document and confirm it, with reminders, one-tap email confirmation, in-person recording, progress reporting and an auditor-ready evidence export."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start a request and confirm in Outline (Priority: P1)

A policy owner (anyone who can edit a published document) opens the document, chooses **Request acknowledgement**, picks an audience (people, groups, or Everyone in the workspace), sets a due date (default 14 days), an optional message, whether a typed name is required, and, when the document has nested documents, whether the request covers them ("policy pack"). Audience members see a banner on the document ("Priya asked you to read and confirm this policy by 21 January") and the document appears in their **To confirm** list until they confirm. They press **I've read and understood** (typing their name first if required) and the banner changes to "You confirmed on 9 January".

**Why this priority**: This is the core loop. Without it nothing else has value, and it alone replaces the spreadsheet or form that teams use today.

**Independent Test**: A non-admin owner starts a request for two users on a published document; both users see the banner and the To confirm entry, one confirms, and the progress reads "1 of 2 confirmed" for the owner.

**Acceptance Scenarios**:

1. **Given** a published, non-archived document the user can edit, **When** they send a request with an audience and due date, **Then** every audience member sees the banner on their next visit and the request appears in their To confirm list.
2. **Given** a request that requires a typed name, **When** an audience member tries to confirm without one, **Then** the confirmation is refused and nothing is recorded.
3. **Given** an audience member who already confirmed in the current round, **When** they confirm again, **Then** no second record is created and the existing confirmation is shown.
4. **Given** a draft, a template, an archived document, or a document that is covered by another open request (directly or as a nested document of a policy pack), **When** an owner tries to start a request, **Then** it is refused with a clear reason.
5. **Given** an audience member who cannot yet open a covered document, **When** they are added to the request, **Then** they are given view access to it (and to every nested document of a pack) so they are never asked to confirm a page they cannot open.
6. **Given** a policy pack of 13 documents, **When** an audience member has confirmed 3, **Then** the banner on each covered document reads "3 of 13 documents confirmed", links to the next unconfirmed document, and the person counts as confirmed on the request only when all 13 are confirmed.

---

### User Story 2 - One-tap confirmation from email without signing in (Priority: P1)

Every audience member receives an email with the owner's message, the due date, a short excerpt of the policy, an **Open policy** button and an **Acknowledge** button. Frontline staff on a phone, or someone on a shared tablet's mailbox, can confirm without signing in, and then read the full policy on the confirmation page.

**Why this priority**: Frontline staff who never sign in are a design-partner requirement and the main reason the feature exists beyond what comments or reactions can do.

**Independent Test**: Open the **Acknowledge** link from the request email in a browser with no session and confirm; the response is recorded with method "email" and the full policy is shown below the confirmation.

**Acceptance Scenarios**:

1. **Given** an outstanding audience member opening the **Acknowledge** link with no session, **When** they confirm, **Then** a confirmation is recorded for them with method "email", the page says "Thanks, Ana — your acknowledgement was recorded", and the policy text is shown read-only below it.
2. **Given** a person who already confirmed in this round, **When** they open the link again, **Then** the page shows the existing confirmation and the policy, and nothing new is recorded.
3. **Given** a request that requires a typed name, **When** the person confirms from the email, **Then** they are asked for their typed name before the confirmation is recorded.
4. **Given** an email link that is altered, belongs to a closed or withdrawn request, belongs to someone no longer in the audience, or belongs to a suspended or deleted user, **When** it is opened, **Then** nothing is recorded and the page explains that the link is no longer valid.
5. **Given** an email security scanner or mail client that merely fetches the link, **When** it loads the page, **Then** no confirmation is recorded; only an explicit confirm action by the person records one.
6. **Given** the request goes through a first email and reminders, **When** the person uses the link from the first email while the request is open, **Then** it still works.

---

### User Story 3 - Reminders until confirmed (Priority: P2)

Outstanding audience members receive reminders 3 days before the due date, on the due date, and weekly after it, until they confirm or the request closes. Owners can **Nudge** everyone outstanding.

**Why this priority**: Reminders drive completion and are the "low noise" half of the goal, but a request is usable without them.

**Independent Test**: With a request due in 3 days, advance time and verify only outstanding people receive a reminder on each scheduled day, and none after confirming.

**Acceptance Scenarios**:

1. **Given** an outstanding person, **When** the schedule reaches 3 days before due, the due date, or each week after, **Then** they receive exactly one reminder for that slot, even if the scheduler runs more than once.
2. **Given** a person who confirms, **When** the next reminder slot arrives, **Then** they receive nothing.
3. **Given** a person who already received a reminder today, **When** the owner nudges, **Then** that person is not emailed again that day and the owner is told how many were skipped.
4. **Given** a request that is closed, withdrawn, or whose workspace turned the feature off, **When** a slot arrives, **Then** no reminders are sent.
5. **Given** a suspended or deleted user, **When** a slot arrives, **Then** they receive nothing.

---

### User Story 4 - Report, progress and evidence export (Priority: P2)

Owners and workspace admins see a **Report** tab beside History with one row per audience member (status Confirmed, Outstanding, Overdue, Left the workspace; date; method; recorded by; typed name; device details), filters by status, group and method, earlier rounds collapsed, and live progress ("212 of 260 confirmed"). **Export evidence** produces a ZIP with a CSV and the policy as a PDF and emails the owner a download link when ready.

**Why this priority**: Auditor-ready evidence is the main business value for compliance customers, but it depends on stories 1 and 2 producing data.

**Independent Test**: With a mix of confirmed and outstanding people across two rounds, open the Report, apply filters, export, and check the CSV and PDF against the report.

**Acceptance Scenarios**:

1. **Given** an owner or admin, **When** they open the Report tab, **Then** they see every audience member with the described columns, current round first and earlier rounds collapsed.
2. **Given** a person confirms while the Report or banner is open elsewhere, **When** the confirmation is recorded, **Then** progress counts update live for viewers and the new row detail appears for owners and admins.
3. **Given** an owner requests an export, **When** it finishes, **Then** the owner receives an email with a download link to a ZIP containing the evidence CSV and a PDF of the document, and the CSV states the document title and last-updated date.
4. **Given** the CSV, **Then** it has one row per audience member (per covered document and per round for packs and re-asks) with name, email, status, acknowledged at, method, recorded by, typed name, and the version of the document that was acknowledged.
5. **Given** a typed name or other text that begins with a spreadsheet formula character, **When** it is written to the CSV, **Then** it is neutralized so it opens as text.
6. **Given** a suspended or deleted user, **Then** they show as "Left the workspace", are excluded from the outstanding count, and keep any response they gave.

---

### User Story 5 - Record in-person briefings (Priority: P2)

A group manager (for example a charge nurse) opens the request from the banner menu, chooses **Record in person**, ticks the attendees from the audience, and saves; or uploads a CSV sign-in sheet (column `email`, optional `date`, up to 2,000 rows). Each attendee is recorded as "In person — recorded by Ana Ruiz".

**Why this priority**: Required by Meridian and Harbor & Pine for staff without devices at the point of briefing.

**Independent Test**: A group manager records three members of their group; each shows method "in person", recorded by the manager, with the briefing date.

**Acceptance Scenarios**:

1. **Given** a manager of a group that is part of the audience (or any group when the audience is Everyone), **When** they record attendees from that group, **Then** each is recorded with method "in person", the manager as recorder, and the briefing date (today if none given).
2. **Given** a sheet with rows that do not match a workspace user, are not in the audience, or are not members of the manager's group, **When** it is imported, **Then** those rows are skipped and returned in a report of skipped rows with the reason; valid rows are recorded.
3. **Given** a sheet with more than 2,000 rows or a briefing date in the future, **When** it is submitted, **Then** it is rejected without recording anything.
4. **Given** a person who has already confirmed in this round, **When** a manager records them, **Then** nothing changes and they are listed as already confirmed.
5. **Given** a user who is neither a policy owner, an admin, nor a manager of a relevant group, **When** they try to record in person, **Then** it is refused.

---

### User Story 6 - Keep the request current: groups, changes, rounds, closing, withdrawing (Priority: P3)

While a request is open: people joining an audience group are added, get view access and the first email; people leaving a group stay if they already confirmed. Edits to the document change nothing. When the policy materially changes, the owner chooses **Ask everyone again** to start a new round (earlier rounds stay in the report). Owners can change audience, due date and message, close the request, or withdraw a request started by mistake. Requests close automatically 30 days after the due date.

**Why this priority**: Needed for real annual cycles, but not for a first usable release.

**Independent Test**: Add a user to an audience group mid-request, edit the document, ask again, then close; verify each effect on audience, status and report.

**Acceptance Scenarios**:

1. **Given** an open request to a group, **When** a user joins the group, **Then** they join the audience, get view access if needed, and receive the first email; **When** a user who has not confirmed leaves the group, **Then** they leave the audience; if they had confirmed, they stay and keep their response.
2. **Given** an open request, **When** the document is edited, **Then** no round starts, no response changes, and reminders continue only for outstanding people.
3. **Given** an open request in round 1, **When** the owner chooses Ask everyone again, **Then** round 2 starts, everyone is outstanding, everyone gets the first email again, and round 1 responses remain under "Earlier rounds".
4. **Given** an open request, **When** the owner changes the due date to a new future date, **Then** reminder and auto-close timing follow the new date.
5. **Given** an owner who sent a request by mistake, **When** they withdraw it, **Then** banners, To confirm entries, reminders and email links stop immediately, and the request disappears from normal views; responses already recorded are retained (see Assumptions).
6. **Given** a request 30 days past its due date, **Then** it closes automatically; a closed request keeps its report and export but shows no banners and sends no reminders.

---

### User Story 7 - Privacy, permissions and workspace controls (Priority: P3)

Only owners and workspace admins see who has and has not confirmed, and device details. Everyone else who can read the document sees the request, overall progress, and their own status. Workspace admins can turn the feature off in Settings → Features (data is retained).

**Why this priority**: Cross-cutting; its rules apply to all earlier stories and are verified throughout.

**Independent Test**: As a reader who is not an owner, load the request and confirm no other person's name, status, IP address or browser appears in any response, including live updates.

**Acceptance Scenarios**:

1. **Given** a reader who is not an owner or admin, **When** they view the banner, progress or request data, **Then** they see only totals and their own response; live updates delivered to them contain only totals.
2. **Given** a group manager, **Then** they additionally see names and statuses for members of the groups they manage, but not device details.
3. **Given** a viewer or guest in the audience, **Then** they can confirm, but cannot start or manage requests.
4. **Given** the workspace turns the feature off, **Then** banners and the To confirm list disappear, reminders stop, email links show a "not available" page, and all data is retained and still visible to admins.
5. **Given** an automation using an API key or an AI assistant connection, **Then** it may read requests visible to the user, but cannot record a confirmation on the user's behalf.

### Edge Cases

- A document in a request is archived, unpublished or deleted while the request is open: the request is closed, banners and reminders stop, and all responses are retained.
- Nested documents are added to or removed from a policy pack while the request is open: added documents become covered (audience gets view access and they are outstanding for it); removed documents stop being covered; existing responses are kept.
- Everyone audience: users who join the workspace while the request is open are added and asked; suspended users are not.
- An audience exceeds 10,000 people: the request is refused with the limit stated.
- The same person is in the audience via several routes (individually and via groups): they appear once.
- The owner removes a person from the audience: if they have no response they leave the outstanding count; if they have one, they stay in the report with it.
- Due date in the past, or an update that moves it into the past: refused.
- Start request while another open request exists on the same document: refused; closed requests do not block.
- A due date of "today" with fewer than 3 days to run: the "3 days before" reminder is skipped, not sent late.
- Ask everyone again after the request has closed: refused; the owner starts a new request instead.
- The person who started the request loses edit access or leaves: the request continues; admins and any editor can manage it.
- Email link forwarded to another person: whoever holds the link can confirm for the original recipient. This is accepted so shared tablets and forwarded reminders work; it is mitigated by the explicit confirm action, device details in the report, and the "email" method being visible.
- Responses always refer to the document revision that was current when they were recorded, even if the document is later changed or deleted.

## Requirements *(mandatory)*

### Functional Requirements

**Requests**

- **FR-001**: Users who can edit a published, non-archived document MUST be able to start an acknowledgement request on it; drafts, templates, archived documents and public share links MUST NOT support requests.
- **FR-002**: A document MUST have at most one open request at a time, including when covered as a nested document by another open request; closed requests MUST remain listed in the document's Report history.
- **FR-003**: The audience MUST be any mix of individual users, groups and Everyone (members, viewers, guests; not suspended users); the dialog MUST show a live count of people before sending; the audience MUST NOT exceed 10,000 people.
- **FR-004**: The owner MUST be able to set a due date (default 14 days ahead, always in the future), an optional message, a typed-name requirement, and, for documents with nested documents, whether nested documents are covered.
- **FR-005**: Audience members who cannot open a covered document MUST be given view access to it, including people added later and every nested document of a pack. Requests MUST be refused if the requester cannot share a covered document with the audience. Access granted by a request MUST be visible in the document's sharing like any other share.
- **FR-006**: Groups in the audience MUST be kept current while the request is open: joiners are added, given access and emailed; leavers stay only if they have already confirmed. Everyone audiences MUST add users who later join the workspace.
- **FR-007**: Owners MUST be able to change the audience, due date and message of an open request, ask everyone again, close it and withdraw it.

**Confirming**

- **FR-008**: Audience members MUST see a banner on every covered document and the request in their To confirm list until they confirm; banners MUST show the owner's message, due date, progress, and for packs per-document progress with a link to the next unconfirmed document.
- **FR-009**: Confirming in Outline MUST record, for the current round, the person, method "app", time, typed name when required, IP address, browser, document, and the document revision that was latest at that moment.
- **FR-010**: The email **Acknowledge** link MUST work without a session, record method "email" with the same details, support the typed-name requirement, and, for packs, cover every document in the request while showing their text.
- **FR-011**: Email links MUST be tamper-proof, specific to one person and request, remain valid while the request is open and the person is still in the audience and an active user, and MUST NOT record anything merely because the page is fetched; recording requires an explicit confirm action. Link handling MUST be rate limited.
- **FR-012**: A person MUST confirm at most once per document per round; a repeat confirmation MUST return the existing response without creating another.
- **FR-013**: Confirmations given through programmatic access (API keys, assistant integrations) MUST NOT be accepted; such access MAY read request status.

**In-person briefings**

- **FR-014**: Managers of a group in the audience (every group when the audience is Everyone), policy owners and admins MUST be able to record in-person responses for audience members they are responsible for; managers are limited to members of the group they manage.
- **FR-015**: Sign-in sheets (CSV with `email`, optional `date`) MUST be limited to 2,000 rows, MUST skip and report rows that match no workspace user, are not in the audience or are not in the manager's group, and MUST reject future dates.
- **FR-016**: In-person responses MUST store who recorded them and the briefing date (default today), and show as "In person — recorded by <name>".

**Changes, rounds, closing**

- **FR-017**: Ask everyone again MUST start a new round: earlier responses are kept, everyone is outstanding, and the first email is sent again.
- **FR-018**: Edits to covered documents MUST NOT start a round or alter responses.
- **FR-019**: Requests MUST close automatically 30 days after the due date, when an owner closes them, or when the document is archived, unpublished or deleted; closed requests stop banners and reminders and keep their report and export.
- **FR-020**: Withdrawing MUST stop the request everywhere immediately, remove access grants that the request itself created, and hide the request from banners, To confirm and normal reports, while retaining every recorded response and an audit entry (see Assumptions).

**Reminders and notifications**

- **FR-021**: Reminders MUST go to outstanding, active audience members 3 days before due, on the due date, and weekly afterwards; each slot MUST send at most once per person per round; no person receives more than one reminder per day per request, including nudges.
- **FR-022**: The first email and reminders MUST contain the message, due date, a plain-text excerpt of the first 600 characters of the policy, **Open policy** and **Acknowledge**; subject "Please confirm: <title> (due <date>)". Email is always sent to outstanding audience members regardless of notification settings.
- **FR-023**: A request notification MUST appear in the in-app inbox and respect the user's in-app and chat notification settings.

**Reporting and evidence**

- **FR-024**: The Report MUST list every audience member with status (Confirmed, Outstanding, Overdue, Left the workspace), response time, method, recorded by, typed name, IP address and browser, for the current round and, collapsed, earlier rounds, with filters by status, group and method and a Nudge action.
- **FR-025**: Progress ("N of M confirmed") MUST show on the banner and Report and update live. Users who left are excluded from M unless they confirmed. Pack members count as confirmed only when every covered document is confirmed; the Report additionally shows per-document status.
- **FR-026**: Export evidence MUST run in the background and email the owner a download link. The ZIP MUST contain a CSV with all rounds (columns: document, round, name, email, status, acknowledged at, method, recorded by, typed name, version acknowledged) with the title and last-updated date in a header, and a PDF of the document as it reads at export time.
- **FR-027**: Suspended and deleted users MUST appear as "Left the workspace", leave the outstanding count, and keep their responses.

**Privacy, permissions, retention, controls**

- **FR-028**: Names, statuses and device details of other people MUST be visible only to owners and admins; group managers also see names and statuses (not device details) for their groups' members; all other readers see totals and their own status. This MUST hold for live updates as well.
- **FR-029**: Responses MUST be retained for seven years and MUST NOT be editable or deletable by users, including after the document is archived or deleted, or the person leaves.
- **FR-030**: The feature MUST be available on Business and Enterprise plans (all editions when self-hosted), be controllable by a workspace preference in Settings → Features (on by default; off hides banners, stops reminders and email links, retains data), and be gated by a server rollout flag.
- **FR-031**: Every create, update, confirm (with method), in-person recording, re-ask, close, withdraw and export MUST be written to the workspace audit log visible to admins.
- **FR-032**: Assistant integrations MUST be able to list and view requests the user may see.

### Key Entities

- **Acknowledgement request**: owner's ask on one document (optionally with nested documents): audience definition, due date, message, typed-name flag, current round, state (open, closed, withdrawn).
- **Audience member**: a person in a request, with how they were added (individual, group, Everyone) and when.
- **Response**: an immutable record of one confirmation: person, request, round, document, revision acknowledged, method, recorder, typed name, device details, briefing date, time.
- **Round**: a numbered cycle of the request; "Ask everyone again" starts the next.
- **Policy pack**: a request that also covers a document's nested documents.
- **Reminder**: a scheduled email slot per person per round.
- **Evidence export**: background job producing the ZIP and its download email.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A frontline employee with a link in an email on a phone can confirm in under one minute, with no sign-in, in at least 95% of attempts.
- **SC-002**: A team lead who is not an admin can start a request, from opening the document to sending, in under 3 minutes.
- **SC-003**: Progress and Report update within 5 seconds of a confirmation for people viewing them.
- **SC-004**: An owner can produce a complete evidence export for a 2,000-person audience in under 10 minutes, with no manual assembly, and a design-partner auditor accepts it without rework.
- **SC-005**: No person receives more than one reminder per request per day, and none after confirming, in 100% of sampled runs.
- **SC-006**: In testing with a non-owner account, 0 other people's names, statuses or device details are exposed through any view, data response or live update.
- **SC-007**: 100% of recorded responses remain available after the document is archived or deleted or the person leaves, for seven years.
- **SC-008**: Minor edits cause 0 re-confirmation requests; 100% of Ask-everyone-again actions reach all current audience members.
- **SC-009**: At GA, at least 3 of 4 design partners run an annual policy cycle with the feature, and the share of confirmations by email is at least 40% in frontline workspaces.
- **SC-010**: A 300-person group briefing sheet is recorded in one action with skipped rows listed in the result.

## Assumptions

- **Withdrawing vs. retention**: The PRD both says withdrawing deletes responses and that records are kept seven years and never deleted. Decision: retention wins. Withdrawing hides the request from normal views and stops all activity, but responses are kept and viewable by admins in the audit trail. Access granted by a withdrawn request is removed; access granted by a closed request is kept so people can still read the policy.
- **Privacy of request data**: The PRD's rule that everyone who can read a document sees its request data conflicts with its "private by default" goal. Decision: goal wins; non-owners get totals and their own response only, including in live updates. Group managers' view of their own groups is added so they can run briefings.
- **Email link safety**: The PRD records on opening the link. Decision: the landing page requires one explicit confirm tap (to resist link scanners and prefetch). Forwarded-link risk is accepted and mitigated as described in Edge Cases. Links stop working for people removed from the audience or no longer active.
- **Pack confirmation by email**: One email confirmation covers every document in the pack, and the page shows them all. Per-document confirmation remains available in the app.
- **Programmatic confirmations**: The PRD lists a confirm tool for assistants. Decision: excluded in this release so attestations always come from a person acting directly; list and view tools are included. Revisit during planning if the product owner disagrees.
- **Open questions from the PRD**: Packs show both overall and per-document status; the email excerpt is not translated; quizzes, "only people who confirmed more than N months ago" re-asks and Microsoft Teams reminders are out of scope.
- **Export scope**: The PRD exports the current round only; decision is all rounds, with the acknowledged version per row, because auditors need "which version, when".
- **Due date**: A calendar date ending at the end of that day in the owner's time zone; displayed to others in their own time zone.
- **Seven-year retention**: Counted from the date of the response; personal-data erasure requests are handled outside this feature.
- **Out of scope**: legally binding signatures, quizzes, approval workflows, direct GRC integrations, Slack-specific features beyond the existing chat notification channel, acknowledgements on drafts, templates, or public shares.
- **Existing capabilities reused**: document sharing, groups with manager role, notifications inbox, email, background exports, audit log and live updates already exist.
