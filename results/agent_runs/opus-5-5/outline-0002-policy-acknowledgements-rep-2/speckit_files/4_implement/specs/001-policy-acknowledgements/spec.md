# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Policy Acknowledgements' (Draft v0.7, target release 1.15): let the people who own a policy ask a set of people to read it and confirm that they have, and give them and their auditors a trustworthy record of who confirmed, when, how and what they confirmed."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Policy owner requests acknowledgement and audience members confirm in Outline (Priority: P1)

A policy owner (anyone who can edit a published document, typically a team lead who is not a workspace admin) opens a policy such as the Information Security Policy, chooses **Request acknowledgement**, picks the audience (people, groups or Everyone in the workspace), sets a due date (default 14 days), an optional message and whether a typed name is required, and sends. Each audience member sees a banner on the document ("Priya asked you to read and confirm this policy by 21 January.") and the request in a **To confirm** list. After reading, they press **I've read and understood** (typing their name first if required) and the banner changes to "You confirmed on 9 January".

**Why this priority**: This is the core loop. Without it there is nothing to remind, report or export. On its own it already replaces the spreadsheet or form that teams use today.

**Independent Test**: Start a request on a published document for two users, sign in as each user, confirm from the banner, and check that the banner, the To confirm list and the progress count ("1 of 2 confirmed", then "2 of 2 confirmed") update correctly.

**Acceptance Scenarios**:

1. **Given** a published, non-archived document the owner can edit and that has no open request, **When** the owner starts a request for a group and two individual users, **Then** the request is created, the audience is every active member of the group plus the two users (each counted once), and a live count of the audience size was shown in the dialog before sending.
2. **Given** a draft, a template, an archived document or a document the user can only read, **When** the user tries to start a request, **Then** the action is not offered and a direct attempt is rejected.
3. **Given** a document that already has an open request, **When** an owner tries to start another, **Then** it is rejected and the owner is pointed to the existing request.
4. **Given** an audience member who has not yet confirmed, **When** they open the document, **Then** they see the banner with the requester's name, the due date, the owner's message and the **I've read and understood** button.
5. **Given** a request that requires a typed name, **When** the audience member presses the button without typing a name, **Then** nothing is recorded and they are asked to type their name.
6. **Given** an audience member viewing the document, **When** they confirm, **Then** a response is recorded with them as the person, the method "in Outline", the time, the typed name if any, their IP address and browser, and the exact version of the document they were shown; the banner then reads "You confirmed on <date>" and the request leaves their To confirm list.
7. **Given** the document was edited after the audience member loaded it, **When** they confirm, **Then** no response is recorded for the outdated version; they are told the policy changed and are asked to review the current version before confirming.
8. **Given** an audience member who already confirmed in the current round, **When** they confirm again (for example from a second tab), **Then** no new response is created and the existing response is returned.
9. **Given** a reader of the document who is not in the audience, **When** they open the document, **Then** they see no prompt to confirm; they may see the overall progress count but never who has or has not confirmed.

---

### User Story 2 - Frontline staff acknowledge from the email without signing in (Priority: P1)

A store employee who rarely signs in gets the request email on their phone. The email shows the owner's message, the due date, an excerpt of the policy, **Open policy** and **Acknowledge**. Tapping **Acknowledge** opens a page, without sign-in, that names the person the link was sent to, shows the policy text read-only and has a single **Confirm** button (plus a name field if a typed name is required). Pressing it records the acknowledgement and shows "Thanks, Ana — your acknowledgement was recorded". Reminders arrive 3 days before the due date, on the due date and weekly afterwards until the person confirms or the request closes.

**Why this priority**: Goal G2. The design partners with frontline staff (retail, clinics, logistics) cannot use the feature without it, and it is where most confirmations are expected to come from (target: at least 40% by email in frontline workspaces).

**Independent Test**: Start a request for a user, open the Acknowledge link from the delivered email in a browser with no session, confirm, and check that a response with method "email" is recorded for that user and that the owner's progress count increases.

**Acceptance Scenarios**:

1. **Given** an outstanding audience member with the request email, **When** the Acknowledge link is opened in a browser without a session, **Then** a confirmation page loads that states who is confirming ("You are confirming as Ana Ruiz"), shows the policy, and records nothing yet.
2. **Given** the confirmation page, **When** the person presses **Confirm** (after typing their name if required), **Then** a response with method "email" is recorded for the person the link was sent to, in the current round, with the IP address, browser and the version of the document shown on the page, and the page shows the thanks message followed by the policy text.
3. **Given** an email security scanner or link previewer fetches the Acknowledge link automatically, **When** it only loads the page, **Then** no acknowledgement is recorded.
4. **Given** the person already confirmed in the current round, **When** they open the link, **Then** the page shows their existing confirmation and the policy, and nothing new is recorded.
5. **Given** a link whose request was closed or withdrawn, whose round was superseded by **Ask everyone again**, whose recipient was removed from the audience, suspended or deleted, or whose workspace turned the feature off, **When** it is opened, **Then** nothing is recorded, no policy text is shown and the page explains that the link is no longer valid (offering **Open policy** with sign-in instead).
6. **Given** a tampered or forged link (changed identifier or signature), **When** it is opened, **Then** it is rejected with the same generic "link is no longer valid" page and nothing is recorded.
7. **Given** an outstanding audience member, **When** each reminder slot is reached (3 days before due, on the due date, then every 7 days after), **Then** they receive exactly one reminder for that slot, never more than one reminder per day for the request, and reminders stop once they confirm or the request closes.

---

### User Story 3 - Owner follows progress in the Report and exports auditor evidence (Priority: P1)

The policy owner opens the **Report** tab next to the document's History. It lists every audience member with status (Confirmed, Outstanding, Overdue, Left the workspace), date, method, who recorded it, typed name and device (IP address and browser), with filters for status, group and method, and earlier rounds collapsed underneath. **Nudge** sends an extra reminder to everyone outstanding. **Export evidence** produces a ZIP for the auditor and emails the owner a download link when ready.

**Why this priority**: Goal G1. The evidence file is the reason compliance-driven customers buy the feature; Tallis's auditor accepting it without rework is a GA success criterion.

**Independent Test**: With a request that has confirmed, outstanding and departed audience members, open the Report as the owner and as a non-owner reader, then export evidence and check the ZIP contents against the recorded responses.

**Acceptance Scenarios**:

1. **Given** a request with responses, **When** an owner or workspace admin opens the Report tab, **Then** they see one row per audience member for the current round with all report columns, and earlier rounds collapsed.
2. **Given** a reader of the document who is neither an owner nor a workspace admin (including audience members), **When** they view the document or query the request, **Then** they receive only the overall progress and their own status, never other people's statuses, names, methods, typed names, IP addresses or browsers.
3. **Given** a person confirms while others have the document open, **When** the confirmation is recorded, **Then** the progress count updates live for everyone viewing the document, and the Report rows update live only for owners and admins; per-person details are never sent to other viewers.
4. **Given** suspended or deleted audience members, **When** the Report is viewed, **Then** they appear as "Left the workspace", are excluded from the outstanding count and from the progress denominator, and any responses they gave are kept and shown.
5. **Given** an owner presses **Nudge**, **When** some outstanding members already received a reminder for this request today, **Then** only those who have not been reminded today get the extra reminder.
6. **Given** an owner presses **Export evidence**, **When** the export finishes, **Then** the owner receives an email with a download link that requires them to be signed in and authorized, and the ZIP contains `acknowledgements.csv` and the policy PDF(s) described in FR-040 to FR-043.
7. **Given** respondents confirmed different versions of the policy (because of small edits during the request), **When** evidence is exported, **Then** each CSV row identifies the version that person confirmed, and the ZIP contains a PDF of every version that anyone confirmed, so the auditor can match each person to the exact text.
8. **Given** a typed name or user name starting with `=`, `+`, `-`, `@` or a tab/carriage return, **When** the CSV is exported, **Then** the value is neutralized so spreadsheet software does not execute it as a formula.

---

### User Story 4 - Group managers record in-person briefings (Priority: P2)

At the morning huddle a charge nurse (Manager role in the clinic's group) opens the request from the banner menu, chooses **Record in person**, ticks the attendees from the list of people they manage and saves. Each attendee is recorded as "In person — recorded by Ana Ruiz". Alternatively they upload the paper sign-in sheet as a CSV (`email`, optional `date`).

**Why this priority**: Required by healthcare and retail partners whose staff are briefed in person, but the core loop and email path deliver value without it.

**Independent Test**: As a manager of a group in the audience, record two group members in person and upload a CSV with valid, unknown and out-of-scope rows; check the recorded responses and the skipped-row report.

**Acceptance Scenarios**:

1. **Given** a user with the Manager role in a group that is part of the request's audience, **When** they open **Record in person**, **Then** the picker lists only outstanding audience members who are members of the groups they manage.
2. **Given** a request sent to Everyone, **When** a group manager opens **Record in person**, **Then** they can record only for audience members who belong to groups they manage, not for arbitrary people in the workspace.
3. **Given** the manager saves the selection, **When** responses are recorded, **Then** each has method "in person", the manager as recorder, the briefing date (today unless given) and the manager's IP address and browser.
4. **Given** a CSV of up to 2,000 rows, **When** it is uploaded, **Then** a response is recorded for each row whose email matches (case-insensitively) an outstanding audience member the manager may record for; every other row (unknown email, not in the audience, outside the manager's groups, already confirmed, invalid or future date, date before the request started, the manager's own row, duplicate row) is skipped and reported back with a reason.
5. **Given** a CSV over 2,000 rows, or a file that is not the uploader's own upload in this workspace, **When** it is submitted, **Then** it is rejected and nothing is recorded.
6. **Given** a user who is only a regular member of a group, or a manager of a group not in the audience, **When** they try to record in person, **Then** the action is not offered and direct attempts are rejected.
7. **Given** a person already confirmed in the current round, **When** a manager records them in person, **Then** the existing response is kept unchanged.

---

### User Story 5 - Owner manages an open request: audience, due date, rounds, close, withdraw (Priority: P2)

Owners change the audience, due date or message of an open request; choose **Ask everyone again** after a material change; **Close request** when done; or **Withdraw** a request started by mistake.

**Why this priority**: Needed to run requests over time and to recover from mistakes, but a first request can be run without it.

**Independent Test**: Run a request through an audience change, a typo edit, **Ask everyone again**, close and (separately) withdraw, checking the banner, emails, Report and retained records at each step.

**Acceptance Scenarios**:

1. **Given** an open request, **When** an owner edits the covered document (for example fixing a typo), **Then** no new round starts, existing responses are unchanged, and reminders continue only for outstanding people.
2. **Given** an open request, **When** an owner chooses **Ask everyone again**, **Then** a new round starts, everyone in the audience becomes outstanding and receives a new request email, and earlier rounds' responses stay visible under "Earlier rounds".
3. **Given** an open request, **When** an owner adds people or groups, **Then** the new members receive the first email and banner; **When** an owner removes people who have not confirmed, **Then** their banner, To confirm entry and reminders stop; people removed after confirming keep their responses in the Report.
4. **Given** a group in the audience, **When** a user joins that group while the request is open, **Then** they are added to the audience and get the first email; **When** a user leaves the group, **Then** they leave the audience unless they already confirmed (in which case they stay, shown as Confirmed).
5. **Given** an open request, **When** it reaches 30 days after its due date or an owner chooses **Close request**, **Then** banners, To confirm entries, reminders and email links stop, and the Report and export remain available.
6. **Given** a request started by mistake, **When** an owner withdraws it, **Then** banners, To confirm entries, reminders and email links stop immediately for everyone, the request no longer appears to audience members, any view access that was granted only because of this request is removed, and all responses already given are retained (not deleted) and remain visible to owners and admins as a withdrawn request.
7. **Given** a covered document is archived or deleted while a request is open, **When** that happens, **Then** the request closes automatically and its responses are retained.

---

### User Story 6 - Policy packs: a document and its nested documents (Priority: P3)

When the document has nested documents (the Employee Handbook and its 12 chapters), the owner can choose to cover them too. On each covered document the banner shows "3 of 13 documents confirmed" and links to the next unconfirmed one.

**Why this priority**: Valuable for handbooks but an extension of the single-document flow.

**Independent Test**: Start a pack request on a document with two nested documents, confirm one document, and check per-document responses, the pack banner and the person's overall status.

**Acceptance Scenarios**:

1. **Given** a pack request, **When** an audience member confirms one covered document, **Then** a response is recorded for that document only and the banner on every covered document shows the updated "N of M documents confirmed" with a link to the next unconfirmed one.
2. **Given** a pack request, **When** a person has confirmed every covered document, **Then** their overall status is Confirmed; until then they are Outstanding (or Overdue), and the Report shows per-document progress for owners.
3. **Given** a pack request, **When** a new nested document is added after the request starts, **Then** it is not added to the request; the covered set is fixed when the request starts (and when a new round starts).
4. **Given** the email Acknowledge link of a pack request, **When** it is used, **Then** the person confirms each covered document they were shown on the confirmation page; the page shows all covered documents in order.

---

### User Story 7 - Access for audience members who cannot open the policy (Priority: P2)

Some audience members (for example contractors who are guests) cannot yet open the policy. The dialog shows how many audience members lack access. If the owner is allowed to manage who the document is shared with, sending grants those people view-only access to every covered document, visible in the document's sharing panel. If the owner is not allowed to share, those people are listed and the owner must ask someone who can share, or remove them.

**Why this priority**: Prevents asking people to confirm a page they cannot open, but must not let a document editor widen access beyond what they are already allowed to do.

**Independent Test**: As an owner who can manage sharing, start a request including a guest without access and check the guest gets view-only access shown in the sharing panel; repeat as an editor who cannot manage sharing and check no access is granted and the guest is flagged.

**Acceptance Scenarios**:

1. **Given** an owner who can manage sharing of every covered document, **When** they send a request whose audience includes people without access, **Then** the dialog first shows how many people will be given view access (and how many are guests), and on sending those people get view-only access to each covered document, attributed to the owner and visible in the sharing panel.
2. **Given** an owner who can edit but cannot manage sharing of a covered document, **When** the audience includes people without access to it, **Then** no access is granted; the dialog lists those people, and the request can only be sent after they are removed from the audience or access is given through normal sharing.
3. **Given** a person joins an audience group later, **When** they lack access to a covered document, **Then** they get view access only if the request's creator can still manage sharing of that document; otherwise they are added to the audience flagged "No access" in the Report and owners are notified.
4. **Given** access was granted only because of a request, **When** the request is withdrawn or the person leaves the audience before confirming, **Then** that access is removed, unless it has since been changed by someone through normal sharing.

---

### Edge Cases

- **Feature turned off for the workspace**: banners, To confirm entries, reminders and email links stop; API actions that create, confirm or record are rejected; all data is kept and reappears when turned back on.
- **Audience above 10,000 people**: the dialog shows the count and sending is blocked with an explanation.
- **Audience members who are suspended or deleted at start**: they are excluded from the audience; suspended or deleted later, they show as "Left the workspace".
- **User removed from the workspace**: their responses remain, with the name and email they had at the time they responded so the evidence stays readable after the account is deleted or anonymized.
- **Owner loses edit access**: they can no longer manage the request; other editors and admins still can. The request continues.
- **Requester's account is suspended or deleted**: the request continues; banners and emails keep showing the original requester's name.
- **Due date in the past or more than one year ahead**: rejected when creating or updating the request.
- **Due date moved later**: reminder slots are recomputed from the new date; no slot already sent is re-sent.
- **Ask everyone again on a pack**: the covered set is re-read from the current nested documents.
- **Concurrent confirmations** (two tabs, email and app at the same time, manager recording while the person confirms): exactly one response exists per person, round and covered document; the others return it.
- **Confirmation through API keys, OAuth apps or AI assistants (MCP)**: rejected; confirmation must be made by the person in a signed-in browser session or through their personal email link, or recorded in person by a manager.
- **Request message containing links or markup**: shown as plain text in the banner, email and confirmation page.
- **Email link forwarded to another address or opened on a shared tablet**: the page clearly names whose acknowledgement it records; the response stores the device's IP address and browser so owners can investigate "it wasn't me" claims.
- **Repeated or automated hits on the email link or confirm actions**: rate-limited; invalid-link responses do not reveal whether a request or person exists.
- **Document shared publicly**: public share links never show the banner or allow confirming.

## Requirements *(mandatory)*

### Functional Requirements

**Starting and managing requests**

- **FR-001**: Users who can edit a document, and workspace admins, MUST be able to start an acknowledgement request on a published, non-archived, non-template document. Drafts, templates and archived or deleted documents MUST NOT accept requests.
- **FR-002**: A document MUST have at most one open request at a time, also under concurrent attempts. Closed and withdrawn requests remain listed in the document's request history for owners and admins.
- **FR-003**: The audience MUST be any combination of individual users, groups and Everyone in the workspace (active members, viewers and guests). Each person is in an audience at most once. Suspended and deleted users are never added.
- **FR-004**: The request dialog MUST show a live count of the audience and MUST block sending above 10,000 people.
- **FR-005**: A request MUST have a due date (default 14 days from now, not in the past, at most 1 year ahead), an optional plain-text message (up to 1,000 characters), a "require typed name" setting and, if the document has nested documents, a "cover nested documents" setting.
- **FR-006**: Owners (editors of the document) and workspace admins MUST be able to change the audience, due date and message of an open request, start a new round, close it, withdraw it and export evidence. Nobody else may do these actions.
- **FR-007**: While a request is open, people who join a group in its audience MUST be added to the audience and receive the first email. People who leave such a group MUST leave the audience unless they have confirmed in the current round.
- **FR-008**: The set of covered documents (the document, plus its nested documents if chosen) MUST be fixed when the request starts and when a new round starts. Only published, non-archived nested documents are covered.

**Access to covered documents**

- **FR-009**: Before sending, the system MUST show how many audience members cannot open each covered document.
- **FR-010**: View-only access MUST be granted to such people only if the person starting the request (or, for later group joins, the request's creator at that time) is allowed to manage who the covered document is shared with. Grants MUST be attributed to that person and appear in the document's sharing panel like any other share.
- **FR-011**: If the requester may not manage sharing of a covered document, the system MUST NOT grant access; the request MUST NOT be sent while the audience contains people who cannot open a covered document, except for people added later through a group, who are flagged "No access" in the Report with owners notified.
- **FR-012**: View access granted only because of a request MUST be removed when the request is withdrawn, or when that person leaves the audience before confirming, unless the access was since changed through normal sharing. Closing a request MUST NOT remove access.

**Confirming in Outline**

- **FR-013**: Audience members MUST see a banner on every covered document and the request in a To confirm list until they confirm (or the request closes or is withdrawn).
- **FR-014**: Confirming MUST record a response for the current round containing the person, the method (in Outline), the time, the typed name when required, the IP address, the browser, and the exact version of the covered document the person was shown.
- **FR-015**: If the covered document changed since the person loaded it, the confirmation MUST be rejected and the person asked to review the current version. A response MUST never reference a version other than the one shown to the person.
- **FR-016**: Only the audience member themselves MUST be able to confirm, from an interactive signed-in session. Confirmation through API keys, OAuth applications or AI assistant (MCP) integrations MUST be rejected.
- **FR-017**: A person MUST have at most one response per request, round and covered document. A repeated confirmation MUST return the existing response without changes.
- **FR-018**: When a typed name is required, a confirmation without a non-empty typed name (up to 255 characters) MUST be rejected.

**Confirming from email**

- **FR-019**: Every request and reminder email MUST include an **Acknowledge** link personal to the recipient, the request and the current round, which works without sign-in.
- **FR-020**: The link MUST be unguessable and verifiable without storing secrets per link, and MUST be invalid for any other person, request or round.
- **FR-021**: Opening the link MUST NOT record anything. It MUST show a page that names the person the acknowledgement will be recorded for, the policy text read-only (the covered documents, as of now), the typed-name field if required, and a **Confirm** button. Only pressing **Confirm** records the response.
- **FR-022**: A response recorded from the email page MUST have method "email", the IP address and browser of the device used, and the version of each covered document shown on the page; if a covered document changed after the page was loaded, the person MUST be asked to review the new version.
- **FR-023**: The link MUST stop working, without showing policy text, when the request is closed or withdrawn, a new round has started, the recipient left the audience or the workspace or was suspended, a covered document was archived or deleted, or the workspace turned the feature off. The invalid-link page MUST be the same in all cases and MUST offer **Open policy** (which requires sign-in).
- **FR-024**: If the recipient already confirmed in the current round, the page MUST show the existing confirmation and the policy, and record nothing.
- **FR-025**: The email link page and its confirm action MUST be rate-limited per link and per IP address.

**Email, reminders and notifications**

- **FR-026**: The first email MUST go to every audience member when the request starts, when they are added later, and when a new round starts. It MUST include the subject "Please confirm: <title> (due <date>)", the message, the due date, the first 600 characters of the policy as plain text, **Open policy** and **Acknowledge**.
- **FR-027**: Reminders MUST go to outstanding audience members 3 days before the due date, on the due date and every 7 days after, until they confirm or the request closes. Each slot MUST be sent at most once per person and round, and no person MUST get more than one reminder per request per day, including Nudges.
- **FR-028**: Request and reminder emails MUST be sent regardless of the recipient's email notification settings, but never to suspended or deleted users or to people no longer in the audience.
- **FR-029**: Audience members MUST also receive an in-app notification of the request, which respects their notification settings for in-app and chat delivery.
- **FR-030**: Requests MUST close automatically 30 days after their due date.

**In-person briefings**

- **FR-031**: Users with the Manager role in a group that is part of the audience MUST be able to record responses with method "in person" for outstanding audience members who are members of a group they manage. For requests sent to Everyone, every group counts as part of the audience, but managers can still only record for members of groups they manage.
- **FR-032**: Managers MUST NOT record for themselves, for people outside their managed groups, or for people not in the audience. Existing responses MUST NOT be changed.
- **FR-033**: In-person responses MUST store the recorder, the briefing date (today if not given; not in the future and not before the request started), and the recorder's IP address and browser.
- **FR-034**: Managers MUST be able to upload a CSV sign-in sheet with an `email` column and optional `date` column, up to 2,000 rows, from a file they uploaded to this workspace. Each valid row MUST be recorded as in FR-031 to FR-033; every other row MUST be skipped and reported back with its reason. Email matching MUST be exact and case-insensitive.

**Rounds and changes**

- **FR-035**: Editing a covered document MUST NOT start a new round or change any response.
- **FR-036**: **Ask everyone again** MUST start a new round: earlier responses are kept unchanged, everyone in the audience becomes outstanding, and the first email is sent again. Links from earlier rounds stop working.

**Reporting and privacy**

- **FR-037**: Owners and workspace admins MUST see the Report: one row per audience member with status (Confirmed, Outstanding, Overdue, Left the workspace, No access), response time, method, recorder, typed name, IP address and browser, per-document progress for packs, filters for status, group and method, and earlier rounds collapsed.
- **FR-038**: Everyone else who can read the document MUST see only the overall progress ("212 of 260 confirmed") and their own status. Per-person information MUST NOT be returned to them by any interface, list, request lookup or live update.
- **FR-039**: Progress MUST count audience members (excluding those who left the workspace) who have confirmed every covered document in the current round, and MUST update live for people viewing the document. Live per-person updates MUST only be delivered to owners and admins.

**Evidence export**

- **FR-040**: Owners and admins MUST be able to export evidence as a background job; when ready, the requester receives an email with a download link that requires them to be signed in and still authorized.
- **FR-041**: The export MUST contain `acknowledgements.csv` with one row per audience member and covered document for the current round (name, email, status, acknowledged at, method, recorded by, typed name, briefing date, version confirmed), with a header giving the policy title, export time and request details, plus the same for earlier rounds.
- **FR-042**: The export MUST contain a PDF of each document version that any response references, named so each CSV row maps to its PDF, and a PDF of the current version of each covered document.
- **FR-043**: CSV values MUST be neutralized against spreadsheet formula injection.

**Retention and integrity**

- **FR-044**: Responses MUST NOT be editable or deletable through any user-facing function, by any role. Withdrawing a request, closing it, deleting or archiving the document, removing a user from the audience or deleting a user MUST NOT delete responses.
- **FR-045**: Requests, audience membership history and responses MUST be retained for at least seven years, including the respondent's and recorder's name and email at response time and the referenced document versions.
- **FR-046**: Withdrawing MUST hide the request from audience members and stop all banners, reminders and links; withdrawn requests and their responses remain visible to owners and admins, labelled Withdrawn.

**Audit, configuration and integrations**

- **FR-047**: The system MUST record audit events, visible to workspace admins, for create, update, confirm (with method), record in person (with recorder and count), new round, close, withdraw and export.
- **FR-048**: Workspace admins MUST be able to turn the feature off in workspace settings (on by default). When off, banners, To confirm entries, reminders and email links stop and new actions are rejected; all data is kept.
- **FR-049**: The feature MUST be available on Business and Enterprise plans and in every self-hosted edition, and MUST support a server-level switch for staged rollout.
- **FR-050**: AI assistant (MCP) integrations MUST be able to list a user's requests to confirm and read a request with the same visibility rules as FR-037 and FR-038. They MUST NOT confirm (FR-016).
- **FR-051**: All user-facing actions that record responses, send emails (Nudge) or start exports MUST be rate-limited.

### Key Entities

- **Acknowledgement Request**: A request on one document to confirm it. Belongs to a workspace and a document. Has creator, audience settings (individual users, groups, Everyone), message, typed-name setting, pack setting, due date, current round number, state (open, closed, withdrawn) and close/withdraw time and actor.
- **Covered Document (per round)**: The documents a round covers: the request's document, plus its nested documents for packs, fixed at round start.
- **Audience Member**: A person in a request's audience. Records how they were added (individually, through a group, Everyone), when, whether they were given view access by the request, and when they left the audience if they did. Basis for each person's personal email link.
- **Acknowledgement Response**: An immutable record that a person confirmed one covered document in one round. Stores person (with name and email snapshot), method (in Outline, email, in person), recorder (with snapshot) for in-person, typed name, briefing date, IP address, browser, document version confirmed and time. Unique per request, round, person and covered document.
- **Reminder Delivery**: A record that a given reminder slot (or Nudge) was sent to a person for a request and round, used to guarantee at most one per slot and one per day.
- **Evidence Export**: A background export of a request's responses and document versions, owned by the requester, with its status and download.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A frontline audience member can go from opening the request email on a phone to a recorded acknowledgement in under 1 minute without signing in.
- **SC-002**: A policy owner who is not a workspace admin can start a request for an audience of up to 10,000 people in under 2 minutes, without admin involvement.
- **SC-003**: For 100% of audience members, the evidence export shows status, time, method and the exact version they confirmed, and an auditor can match every confirmation to the text confirmed without additional material.
- **SC-004**: 0 responses are lost or altered after withdrawal, closure, document deletion or user departure, verified over the 7-year retention period.
- **SC-005**: 0 acknowledgements are recorded by merely opening or prefetching an email link, and 0 per-person details are visible to people who are not owners or admins.
- **SC-006**: No audience member receives more than one reminder per request per day, and no reminder is sent after a person confirms.
- **SC-007**: Progress updates for viewers within 5 seconds of a confirmation.
- **SC-008**: Evidence for a 10,000-person request is ready for download within 10 minutes.
- **SC-009**: At least 3 of 4 design partners run their annual policy cycle in Outline; at least 40% of confirmations in frontline workspaces come from email; the Tallis auditor accepts the export without rework.

## Assumptions

- **Email link confirms by an explicit button press, not on open** (PRD §10 said opening the link records the acknowledgement). Email security scanners and link previewers open links automatically, which would record acknowledgements nobody gave and make the evidence worthless. One extra tap keeps G2 (under a minute, no sign-in).
- **Email links are bound to the recipient, request and round, and expire on close, withdrawal, new round or leaving the audience.** The PRD's "valid while the request is open" would let an old link confirm a materially changed policy after **Ask everyone again**. Forwarded links still work for the named recipient, as the PRD wants for shared tablets, and the page names whose acknowledgement is recorded.
- **Per-person data is only for owners and admins in every channel** (PRD §9 and §7 had the info/list endpoints and live updates return responses to every reader). That contradicted G4. Readers get progress counts and their own status only.
- **Automatic view access requires permission to manage sharing** (PRD FR-4 granted access whenever an editor started a request). Editing a document does not include deciding who can see it, and Everyone includes guests. Granted access is removed when a request is withdrawn or a person leaves before confirming.
- **Withdrawing keeps responses** (PRD §5.7 and §7 deleted them). Deleting them contradicts G1 ("nobody edits or deletes an acknowledgement once it has been given"). Withdrawn requests are hidden from audiences instead.
- **The evidence records the exact version each person confirmed, and the export includes those versions** (PRD exported only the current text and recorded "latest revision" at confirmation time, which can differ from what the person saw). Confirmations against an outdated view are rejected and the person reviews the current version.
- **Group managers can record only for members of groups they manage**, including on Everyone requests (PRD §11 allowed any manager to record for any audience member on Everyone requests, which would let any shift lead attest for the whole workspace).
- **Confirmation is not available through API keys, OAuth apps or MCP** (PRD §7 proposed an MCP `confirm_acknowledgement` tool). An attestation must be made by the person; read-only MCP tools remain.
- **Responses are unique per request, round, person and covered document** (PRD §7 said per request, round and person, which contradicts per-document responses for packs in §8).
- **Pack status** (PRD open question 1): overall status is Confirmed only when every covered document is confirmed; owners see per-document progress.
- **Email excerpts are not localized** (open question 2); comprehension quizzes (open question 3), partial re-attestation in Ask everyone again (open question 4) and Microsoft Teams reminders (open question 5) are out of scope for 1.15.
- Legally binding e-signatures, quizzes, acknowledgements on drafts/templates/public shares, approval workflows and direct GRC integrations are out of scope (PRD non-goals).
- Policy owners are defined as anyone who can currently edit the document; there is no separate owner list.
- Message limit (1,000 characters), typed-name limit (255 characters) and due-date range (today to 1 year) are reasonable defaults not given in the PRD.
- Times are shown in the viewer's time zone; reminder slots use the workspace's default time zone, or UTC if none.
- Reuses existing Outline capabilities: users, groups and group manager roles, document sharing, revisions, events and audit log, notifications, transactional email, live updates, background file exports and document-to-PDF rendering.
