# Feature Specification: Meeting Polls — find a time with a group

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Meeting Polls — find a time with a group' (Status: Approved for build; beta 2027-04-05, GA in v6.6 on 2027-05-10). Organizers propose times, participants without an account answer Yes / If need be / No, and the organizer books the winning time as a normal Cal.diy booking. A sign-up sheet variant lets each participant claim their own time, each claim becoming its own booking. Participants can pre-fill answers from a calendar subscription link. Owners can bring in co-organizers who have no account."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a group poll, collect answers, and book the winning time (Priority: P1)

An organizer (a signed-in Cal.diy user, the poll **owner**) creates a group poll with a title, description, duration, location and 3–10 proposed times, and shares its link. Participants open the link without an account, enter their name and email, answer Yes / If need be / No for each time, and save. The owner sees the results grid, picks the best time with **Book this time**, confirms the attendee list, and a normal Cal.diy booking is created on the owner's calendar with those attendees. The poll then shows as Finalized and stops accepting answers.

**Why this priority**: This is the core value of the feature (PRD G1, G2, G3) and replaces the external Doodle/Rallly + manual retyping workflow that 14 of 23 interviewed self-hosters use today. On its own it is a viable MVP.

**Independent Test**: Create a poll with 3 times, answer it as 3 different people in 3 separate browsers, book the time with the most Yes answers, and confirm a booking exists on the owner's calendar with the 3 people as attendees and that confirmation emails were sent.

**Acceptance Scenarios**:

1. **Given** a signed-in user on Bookings → Polls, **When** they enter a title, duration, location and pick 3 proposed times and save, **Then** the poll is created with status Open and its shareable link `/poll/<pollUid>` is shown.
2. **Given** a proposed time outside the owner's availability, **When** the owner adds it in the week view, **Then** it is accepted and displayed with a dashed outline.
3. **Given** an open poll, **When** a visitor without an account enters name and email, picks an answer for every time and saves, **Then** a participant row is created, this browser is remembered as that participant, and the participant receives an email with their personal link.
4. **Given** an open group poll with answers, **When** the owner clicks **Book this time** on a column, **Then** the dialog lists every participant who answered Yes or If need be for that time, and the owner can untick listed people or add extra attendees by name and email.
5. **Given** the owner confirms the booking dialog, **When** the booking is created, **Then** exactly one booking exists on the owner's calendar with the poll's title, description, location and the selected attendees; it is in the accepted state even if the source event type requires confirmation; destination calendar, video conferencing and standard confirmation emails behave as for any booking; the poll shows status Finalized with the booked time at the top; and further answers are refused.
6. **Given** the group agreed on a time that was not proposed, **When** the owner uses **Book another time** and enters a start time, **Then** the booking is created at that time with the poll's duration.
7. **Given** a finalized poll, **When** the owner views their Bookings list, **Then** the booking links back to the poll and the poll links to the booking.
8. **Given** two organizers click **Book this time** on the same poll at nearly the same moment, **When** both confirm, **Then** exactly one booking is created and the second organizer is told the poll was already finalized.

---

### User Story 2 - Participants return and change answers without creating duplicates (Priority: P1)

A participant answers from their laptop, later opens the poll on their phone (or opens the plain link instead of their personal invitation link) and wants to change their answers. Cal.diy recognises them by email and keeps exactly one row per person, without letting anyone who merely knows an email address take over someone else's row.

**Why this priority**: Duplicate participants occurred in 23% of analysed polls and were the most-cited annoyance in interviews (target < 2%). This is a P1 quality bar for G2.

**Independent Test**: Answer a poll as "Renate Leitner / r.leitner@example.org" in browser A. In browser B, save answers with "R.Leitner@Example.org". Verify no second row is created, the email owner receives their personal link, and after opening it browser B can edit the single existing row.

**Acceptance Scenarios**:

1. **Given** a participant with a personal link (`?p=<token>`) or a remembered browser, **When** they open the poll, **Then** their own row shows **Edit my answers** and saving updates that row only.
2. **Given** a row already exists for an email on this poll, **When** someone in an unrecognised browser saves answers using that email in any letter case, **Then** no second row is created, the existing row is NOT modified yet, and the system emails the personal link to that address and tells the visitor: "You've already answered this poll. We've emailed you a link to update your answers."
3. **Given** the visitor from scenario 2 opens the emailed personal link, **When** the poll loads, **Then** this browser is remembered as that participant and their row is editable (any answers they had entered in step 2 are pre-filled for confirmation if still held in this browser).
4. **Given** an invited participant who opens the plain poll link instead of their personal link, **When** they save with their invited email, **Then** the same flow as scenario 2 applies and their pre-created invited row is used — never a new one.
5. **Given** a signed-in Cal.diy user whose account email is verified, **When** they open a poll, **Then** their name and email are pre-filled, and if a row with that email exists on the poll they can edit it directly without the email round trip.

---

### User Story 3 - Sign-up sheet: each participant claims their own time (Priority: P1)

An owner (e.g. a Westbrook teacher) creates a sign-up sheet with N times, a "people per time" limit (1–50) and a "times per participant" limit (1–10). Each participant claims a time; the claim immediately books that participant on the owner's calendar and sends the normal booking confirmation. Full times show as **Full**; once a participant reaches their limit, other times are disabled for them. **Unclaim** cancels the booking and frees the place.

**Why this priority**: Directly addresses the Westbrook double-booking problem (31 cases last spring) and G4. Independently valuable even without group polls being finalized.

**Independent Test**: Create a sheet with 3 times, 1 person per time, 1 time per participant. Have 4 participants try to claim the same time concurrently; exactly one succeeds and gets a booking; the others see the time as Full. Unclaim it and verify the booking is cancelled and the place is free again.

**Acceptance Scenarios**:

1. **Given** a sign-up sheet with "people per time" = 3 and one existing claim on a time, **When** a participant views it, **Then** the time shows "2 of 3 left".
2. **Given** a remembered participant with no claims, **When** they claim a time with free places, **Then** a booking for that participant at that time is created on the owner's calendar, the standard confirmation email is sent to the participant, and the confirmation screen shows the booking.
3. **Given** a time that has reached its limit, **When** any participant tries to claim it (including via a stale page or concurrent request), **Then** the claim is refused with a "This time is full" message and no booking is created.
4. **Given** a participant holding as many claims as "times per participant", **When** they view the sheet, **Then** other times are disabled for them, and any attempt to claim more is refused.
5. **Given** a participant with a claim, **When** they choose **Unclaim**, **Then** their booking is cancelled through the normal cancellation path (with normal cancellation emails), the place becomes free, and their claim is removed.
6. **Given** the owner's calendar has a busy block covering the sign-up times, **When** a participant claims a time, **Then** the claim still succeeds (sign-up bookings are not checked against the owner's availability).
7. **Given** a claim-created booking is cancelled from the owner's Bookings list, **When** the sheet is viewed, **Then** the place is free again.

---

### User Story 4 - Co-organizers run a poll without an account (Priority: P2)

The owner (or an existing co-organizer) marks a participant row as **Co-organizer**. That person (e.g. Frau Leitner, department secretary) receives an email and from then on, via their personal link or remembered browser, sees the same management panel as the owner and can do everything the owner can except delete the poll.

**Why this priority**: Required by the Graz design partner and common for EAs/club captains, but polls are usable without it.

**Independent Test**: As owner, make a participant co-organizer. Open that participant's personal link in a fresh browser; verify the management panel opens, the co-organizer can edit another participant's row and finalize the poll, and cannot delete it.

**Acceptance Scenarios**:

1. **Given** the owner viewing the results grid, **When** they choose **Make co-organizer** on a row, **Then** the row shows a "Co-organizer" badge and the person receives an email "<Owner name> asked you to help organize '<Poll title>'" containing their personal link.
2. **Given** a co-organizer opens their personal link or a remembered browser, **When** the poll page loads, **Then** the management panel opens exactly as it does for the owner.
3. **Given** a co-organizer, **When** they edit details/times, invite people, edit any participant row, make/remove co-organizers, finalize, close, duplicate or export, **Then** the action succeeds; **When** they try to delete the poll, **Then** it is refused.
4. **Given** a row marked co-organizer, **When** the owner or a co-organizer chooses **Remove as co-organizer**, **Then** the row returns to a normal participant and that person immediately loses management access.
5. **Given** a normal participant editing their own row, **When** they submit a change to their own role (e.g. by tampering with the request), **Then** the role change is refused; only the owner or a co-organizer can change roles.

---

### User Story 5 - Invite people, restrict answering, and control visibility (Priority: P2)

The owner pastes a list of emails (one per line, or CSV `name,email`). Each address gets an invitation email with a personal link, and a participant row is pre-created. The owner can restrict answering to invited people only and choose a visibility mode: Everyone sees everything, Hidden (participants see only their own row and per-time totals) or Anonymous (other participants shown as "Participant 1…n").

**Why this priority**: Required by Brightwater (candidates must not see each other) and Graz (committee lists); G7. Group polls work without it in Open/Everyone mode.

**Independent Test**: Create a Hidden, Invited-only poll; invite 3 addresses; verify an un-invited email is refused with the exact message, and that an invited participant's view and the data delivered to their browser contain only their own row, per-time totals and no other participants' names or emails.

**Acceptance Scenarios**:

1. **Given** the owner pastes 5 lines of emails or `name,email` CSV, **When** they send invitations, **Then** 5 participant rows exist with name/email and no answers, each address receives an invitation (with optional organizer message) containing its own personal link, and malformed or duplicate lines are reported back without being created.
2. **Given** an Invited-only poll, **When** someone saves with an email not on the invite list, **Then** the save is refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."
3. **Given** a Hidden poll, **When** a participant views it, **Then** they see only their own row and the per-time totals, and no other participant's name, email, answers or comment is delivered to their device.
4. **Given** an Anonymous poll, **When** a participant views it, **Then** other rows are shown as "Participant 1…n" and no other participant's name or email is delivered to their device.
5. **Given** any visibility mode, **When** a non-organizer views the poll, **Then** no participant email addresses other than their own are delivered to their device.
6. **Given** the owner or a co-organizer in the management panel, **When** they toggle **View as participant**, **Then** the grid instantly switches to the participant rendering of the current visibility mode without a page reload.
7. **Given** the share dialog, **When** the owner opens it, **Then** it offers the plain poll link, a copy button and a printable QR code.

---

### User Story 6 - Check against my calendar (Priority: P2)

A participant pastes a calendar subscription link (Google secret iCal address, iCloud public calendar, Outlook published ICS, Nextcloud/Fastmail/Proton export; `webcal://` accepted). Cal.diy reads it once, pre-fills **No** for proposed times that overlap busy events and **Yes** for the rest; the participant reviews and saves as usual. Signed-in users may instead tick **Use my connected calendars**.

**Why this priority**: Reduces effort and errors for participants; Graz relies on it for professors' internal Nextcloud calendars. Polls are fully usable without it.

**Independent Test**: Paste a public ICS link containing an event overlapping proposed time #2; verify #2 is pre-filled No and others Yes, nothing is saved until the participant saves, and the link is not stored anywhere.

**Acceptance Scenarios**:

1. **Given** a valid public ICS/webcal link, **When** the participant runs the check, **Then** answers are pre-filled (No for overlapping times, Yes otherwise) and not saved until the participant clicks Save.
2. **Given** a link that redirects (e.g. iCloud webcal → `pXX-caldav.icloud.com`), **When** the check runs, **Then** the redirect is followed (each hop subject to the same address rules) and the calendar is read.
3. **Given** a link that returns something that is not a calendar (e.g. a public web login page), **When** the check runs, **Then** the dialog says "We couldn't read this as a calendar" and shows the first 300 characters of what was received, so the participant can recognise the problem.
4. **Given** a link (or any redirect hop) that resolves to a loopback, link-local, cloud-metadata or other private/internal network address that is NOT on the instance admin's calendar-check allowlist, **When** the check runs, **Then** no request is made to that address and the participant is told the link cannot be checked.
5. **Given** an instance admin has allowlisted an internal host (e.g. `cloud.ling.uni-graz.intern`), **When** a participant checks a link on that host, **Then** the calendar is read; if it is not a calendar, only a generic diagnosis is shown (e.g. "This looks like a web page or sign-in page, not a calendar") and no content from the internal response is returned.
6. **Given** the instance admin has switched **Check against my calendar** off, **When** a participant views a poll, **Then** the option is not offered and direct requests are refused.
7. **Given** a slow or huge feed, **When** it exceeds 10 seconds or 5 MB, **Then** the check stops and reports that the calendar could not be read.

---

### User Story 7 - Owner sees calendar conflicts while keeping their calendar private (Priority: P3)

In the management panel each proposed time shows "Conflicts with: <event title>" badges for events in the owner's connected calendars that overlap it, so organizers can notice clashes before booking. Participants never see anything about the owner's schedule other than the proposed times.

**Why this priority**: Helpful for organizers, but G5 (privacy) is the binding constraint.

**Independent Test**: Put "Dentist" on the owner's connected calendar overlapping proposed time #1; verify the owner and co-organizers see the badge, and that a participant's page and the data delivered to them contain no conflict information.

**Acceptance Scenarios**:

1. **Given** an owner's event overlaps a proposed time, **When** the owner or a co-organizer views the management panel, **Then** the time shows a "Conflicts with: <title>" badge with start, end and calendar name.
2. **Given** any participant or anonymous visitor (including through the embed), **When** they load the poll, **Then** no conflict data, owner event titles or owner availability is delivered to them.

---

### User Story 8 - Deadlines, auto-finalize, closing and lifecycle management (Priority: P3)

The owner can set an optional deadline after which answers (and claims) close. For group polls they can enable Auto-finalize, which at the deadline books the time with the most Yes answers (ties → earliest). Owners and co-organizers can close, duplicate and export polls; only owners can delete.

**Why this priority**: Convenience and lifecycle completeness; core flows work without it.

**Independent Test**: Create a group poll with a deadline 2 minutes ahead and Auto-finalize on; collect answers; after the deadline verify a booking was created at the top-Yes time with Yes and If need be respondents as attendees, and the poll is Finalized.

**Acceptance Scenarios**:

1. **Given** a poll whose deadline has passed, **When** anyone tries to save answers, comment or claim, **Then** it is refused with "This poll is closed for answers."; organizers can still finalize manually.
2. **Given** a group poll with Auto-finalize on, **When** the deadline passes, **Then** the time with the most Yes answers (ties broken by earliest start) is booked exactly as in manual finalization, with all Yes and If need be respondents as attendees, and the owner is emailed the result.
3. **Given** an Auto-finalize poll with no Yes answers at all at the deadline, **When** the deadline passes, **Then** no booking is created, the poll is closed, and the owner is emailed that no time could be auto-selected.
4. **Given** an owner, **When** they set a deadline, **Then** they receive a deadline reminder email before the deadline (24 hours before, or at creation if less than 24 hours remain).
5. **Given** the owner or a co-organizer chooses **Close**, **Then** the poll stops accepting answers and claims without creating a booking; existing sign-up bookings remain.
6. **Given** the owner or a co-organizer chooses **Duplicate**, **Then** a new Open poll owned by the poll owner is created with the same settings and times but no participants, answers, comments or co-organizers.
7. **Given** the owner or a co-organizer chooses **Export**, **Then** they get a CSV of participants, emails, roles, answers per time and comments; cell values starting with `=`, `+`, `-`, `@`, tab or carriage return are neutralised so they cannot run as spreadsheet formulas.
8. **Given** the owner deletes a poll, **Then** the poll, its times, participants, answers and comments are removed; bookings already created remain as normal bookings.

---

### User Story 9 - Create a poll from an event type and find it from the booking page (Priority: P3)

An owner chooses **Create poll from this event type** in an event type's menu; duration, location and booking questions are prefilled. On the owner's public page (`/<username>`), an event type with at least one open poll created from it shows a small "Vote on a time →" link to the most recent open poll.

**Why this priority**: Required by Brightwater (create from "Panel interview — 60 min") and Harbourside (members find polls on Jo's page), but optional for core polling.

**Independent Test**: Create a poll from an event type, check prefilled fields; visit `/<username>` and verify the "Vote on a time →" link appears only for that event type and points to the latest open poll.

**Acceptance Scenarios**:

1. **Given** an event type, **When** the owner chooses **Create poll from this event type**, **Then** the editor opens with its duration, location and booking questions prefilled, and participants are asked those booking questions when answering.
2. **Given** the event type has a price, **When** the editor opens, **Then** a notice says poll bookings are made without payment.
3. **Given** an event type with one or more open polls created from it, **When** a visitor views `/<username>`, **Then** a "Vote on a time →" link under that event type card points to the most recently created open poll; event types without open polls, hidden event types, and polls created without an event type are never linked.
4. **Given** the owner sets "Show on my booking page" off for a poll, **When** a visitor views `/<username>`, **Then** that poll is not linked.

---

### User Story 10 - Comments and embed (Priority: P3)

Participants can leave a comment on the poll. The poll can be embedded on another site with the existing embed snippet using `<cal-poll uid="…">`, offering the same experience as the poll page.

**Why this priority**: Nice-to-have collaboration and distribution features.

**Independent Test**: Post a comment as a participant and see it in the poll; embed the poll on a test page and complete an answer from inside the embed.

**Acceptance Scenarios**:

1. **Given** an open poll with visibility "Everyone sees everything", **When** a participant posts a comment, **Then** everyone viewing the poll sees it with the author's name.
2. **Given** a Hidden poll, **When** a participant posts a comment, **Then** only the author and the organizers see it; given an Anonymous poll, comment authors are shown as their "Participant n" label to other participants.
3. **Given** the embed snippet with `<cal-poll uid="…">`, **When** loaded on a third-party page, **Then** the poll renders and works as the poll page does, with the same visibility and privacy rules.

---

### Edge Cases

- **Identity by email (anti-takeover)**: Typing an existing participant's or co-organizer's email never grants that row's identity, personal link, or management access in an unrecognised browser; ownership is proven only by the personal link, a remembered browser, or a signed-in account with that verified email (US2).
- **Repeated "send me my link" requests** for the same email are rate-limited (at most 3 per email per poll per hour) and the response does not reveal whether a row exists in Invited-only or Hidden/Anonymous polls beyond the generic message.
- **Personal link leakage**: A co-organizer whose link is compromised can be removed as co-organizer by the owner; the owner can **Reset link** on any row, which invalidates the old personal link and remembered browsers and emails a new one.
- **Remembered browser after removal**: If a participant row is removed, the remembered browser is treated as a new visitor.
- **Times edited after answers**: If an organizer removes a proposed time, answers for it are discarded; if a time with existing claims would be removed or have its limit lowered below current claims, the organizer is warned and must first unclaim/cancel those bookings.
- **Answers after finalize/close/deadline**: Refused with a clear message; the finalized time is shown.
- **Organizer limits**: Creating a poll beyond the instance's "maximum open polls per user" (default 50) is refused with a message; adding a participant beyond "maximum participants per poll" (default 500) is refused.
- **Proposed times count**: Saving a poll with no proposed times or more than 10 is refused with a message (G1's "3–10" is the typical case, not a hard minimum).
- **Times in the past** cannot be added; a poll whose all times are in the past can still be finalized with **Book another time**.
- **Time zones**: Participants see times in their browser time zone with a switcher; booking uses absolute times.
- **Owner account deleted**: Polls and participants are deleted; existing bookings follow normal user-deletion behaviour.
- **Source event type deleted**: The poll keeps its copied duration/location/questions and simply loses the event-type link.
- **Calendar check abuse**: Calendar checks are rate-limited per visitor and per poll (default 10 per visitor per poll per hour); non-HTTP(S)/webcal schemes (file:, ftp:, data:, etc.) are refused; credentials embedded in the URL are not echoed back.
- **Concurrency on claims**: Many simultaneous claims on the last place result in exactly the allowed number of bookings; a participant double-clicking or claiming from two tabs never exceeds their per-participant limit.
- **Booking creation fails** during finalize or claim (e.g. calendar provider error): The poll status/claim is not changed and the organizer/participant sees an error and can retry; no orphan claim or half-finalized poll remains.
- **Feature disabled** by an instance admin: Poll pages, links and the "Vote on a time" link return "not found"; existing bookings are unaffected.
- **Signed-in user with unverified email**: Treated like an anonymous visitor for row matching.
- **Invited-only + sign-up sheet**: Only invited participants can claim.

## Requirements *(mandatory)*

### Functional Requirements

**Feature availability & instance configuration**

- **FR-001**: The system MUST provide a `meeting-polls` instance feature flag that is ON by default for new installs and for existing installs upgrading to v6.6, and that instance admins can turn off in Settings → Admin → Features. When off, all poll pages, actions and links MUST be unavailable.
- **FR-002**: Instance admins MUST be able to set, in Settings → Admin → Polls: maximum open polls per user (default 50), maximum participants per poll (default 500), an on/off switch for **Check against my calendar** (default on), and an allowlist of internal hostnames/networks that calendar checks may reach (default empty).

**Creating & editing polls**

- **FR-003**: Signed-in users MUST be able to create a poll from Bookings → Polls → New poll, or from **Create poll from this event type**, specifying title, description, duration, location, type (Group poll | Sign-up sheet, default Group poll), visibility (Everyone sees everything | Hidden | Anonymous, default Everyone), who can answer (Anyone with the link | Invited people only, default Anyone), optional deadline, Auto-finalize (group polls only, default off), and for sign-up sheets "people per time" (1–50, default 1) and "times per participant" (1–10, default 1). A poll MUST have between 1 and 10 proposed times, each with start and end = start + duration, and none in the past.
- **FR-004**: The proposed-time picker MUST show the owner's availability on a week view and allow times outside it, visually marked with a dashed outline.
- **FR-005**: When created from an event type, the poll MUST copy its duration, location and booking questions; if the event type has a price, the editor MUST show a notice that poll bookings are made without payment.
- **FR-006**: On save the system MUST show the poll link `/poll/<pollUid>`, where `pollUid` is a non-guessable random identifier.
- **FR-007**: Polls MUST be unlisted: no page, search, sitemap or listing on the instance exposes polls to anyone other than their owner, except the owner-controlled "Vote on a time →" link (FR-041). Poll pages MUST be marked not-for-indexing by search engines.
- **FR-008**: The owner and co-organizers MUST be able to edit poll details and times, close, duplicate (settings and times only) and export; only the owner MUST be able to delete.

**Inviting**

- **FR-009**: Organizers MUST be able to paste emails one per line or as CSV `name,email`, with an optional message. For each valid, new address the system MUST pre-create a participant row (name, email, no answers, marked invited) and send an invitation email containing that participant's personal link `/poll/<pollUid>?p=<token>`. Invalid and duplicate lines MUST be reported without creating rows.
- **FR-010**: The share dialog MUST offer the plain poll link and a printable QR code.

**Viewer identity**

- **FR-011**: The system MUST identify a participant by a personal link token or by a remembered-browser credential tied to that token (HTTP-only, valid 180 days, scoped to that poll). Opening a valid personal link MUST remember the browser.
- **FR-012**: Personal-link tokens MUST be unguessable (at least 128 bits of randomness), unique, and act as credentials: they MUST NOT be shown to other participants, MUST NOT appear in exports, logs or analytics, and MUST be revocable by the owner/co-organizers via **Reset link**, which invalidates the old token and any remembered browsers.
- **FR-013**: The owner MUST be recognised by their signed-in session. A signed-in user whose account email is verified MUST have name/email pre-filled and MUST be matched to an existing row with the same email; their row MUST record their account.

**Answering**

- **FR-014**: A new visitor MUST be able to save a row with name, email (stored case-insensitively, normalised to lower case), an answer (Yes | If need be | No) per proposed time, any booking questions copied from the event type, and an optional comment. On success the row is created, the browser remembered, and the participant emailed their personal link.
- **FR-015**: The system MUST keep at most one row per email per poll. When an unrecognised visitor saves with an email that already has a row, the system MUST NOT create a second row, MUST NOT modify the existing row, MUST NOT grant the visitor that row's identity, and MUST email the personal link to that address and tell the visitor to use it (US2-2).
- **FR-016**: In Invited-people-only polls, saves with an email not on the invite list MUST be refused with: "This poll is for invited people. Use the link from your invitation, or ask the organizer." The response MUST be the same generic message whether or not other rows exist.
- **FR-017**: Recognised participants MUST see **Edit my answers** on their own row and be able to update their name, answers and comment.
- **FR-018**: There MUST be a single row-save rule set used by both the participant's **Edit my answers** and the organizer's inline grid editor. A participant MAY change only their own row's name, answers and comment. Only the owner or a co-organizer MAY change any row's name, email, answers, comment, or role, or remove a row. A participant MUST NOT be able to change their own or anyone else's role.
- **FR-019**: Answers, comments and claims MUST be refused once a poll is Finalized, Closed, or past its deadline.

**Visibility & privacy**

- **FR-020**: Visibility MUST be enforced by what data is delivered to each viewer, not only by what is displayed:
  - Everyone sees everything: participants receive all rows' names, answers and (non-hidden) comments.
  - Hidden: participants receive only their own row, per-time totals, and their own comments.
  - Anonymous: participants receive other rows' answers with names replaced by stable "Participant 1…n" labels.
  - In every mode, non-organizers MUST NOT receive any email address other than their own, any personal-link token other than their own, or any roles other than the "Co-organizer" badge in Everyone mode.
- **FR-021**: Owners and co-organizers MUST receive the full poll data (all rows, emails, roles, comments, conflicts) and MUST be able to toggle **View as participant** to preview the participant rendering instantly, without a page reload.
- **FR-022**: The owner's calendar MUST stay private (G5): calendar conflicts (title, start, end, calendar name) for each proposed time MUST be computed from the owner's connected calendars and delivered only to the owner and co-organizers. Participants, anonymous visitors and embeds MUST receive no conflict data, owner availability or owner event details.
- **FR-023**: Any short-term caching of poll data MUST keep organizer data and per-participant data separate, so one viewer never receives data prepared for another; caches MUST be refreshed on every save, and data shown MUST be no more than 10 seconds stale.

**Check against my calendar**

- **FR-024**: Participants (signed-in or not) MUST be able to submit a calendar subscription link (http, https or webcal; webcal fetched over HTTPS); the system MUST read it once, mark each proposed time busy or free, and pre-fill No / Yes without saving. The link MUST NOT be stored or logged in full (host only).
- **FR-025**: Link compatibility MUST match the existing ICS Feed calendar app's parsing so that a link working in one works in the other.
- **FR-026**: Calendar checks MUST follow redirects (maximum 5 hops), MUST stop after 10 seconds or 5 MB, and MUST refuse non-http(s)/webcal schemes.
- **FR-027**: Calendar checks MUST NOT connect to loopback, link-local, cloud-metadata, or private/internal network addresses — checked on the resolved address of the initial URL and of every redirect hop — unless the destination host is on the instance admin's allowlist (FR-002). Blocked attempts MUST be logged.
- **FR-028**: When content received is not a readable calendar: for public destinations the response MUST say "We couldn't read this as a calendar" and include the first 300 characters received; for allowlisted internal destinations it MUST include only a generic diagnosis (e.g. sign-in page, HTML page, empty, not a calendar) and no content.
- **FR-029**: Calendar checks MUST be rate-limited per visitor and per poll, and MUST be unavailable when the admin switch is off.
- **FR-030**: Signed-in users MUST be able to tick **Use my connected calendars** instead of pasting a link, with the same pre-fill behaviour.

**Co-organizers**

- **FR-031**: The owner and co-organizers MUST be able to **Make co-organizer** / **Remove as co-organizer** on any participant row. Making someone co-organizer MUST email them "<Owner name> asked you to help organize '<Poll title>'" with their personal link.
- **FR-032**: Co-organizers, recognised via personal link or remembered browser, MUST get the same management panel and permissions as the owner, except deleting the poll. Removing the role MUST revoke management access immediately.

**Finalizing group polls**

- **FR-033**: Owners and co-organizers MUST be able to finalize via **Book this time** (a proposed time) or **Book another time** (any future or past start time with the poll's duration). The dialog MUST pre-select all participants who answered Yes or If need be for that time, allow unticking them and adding extra attendees by name and email.
- **FR-034**: Finalizing MUST create exactly one booking with the owner as organizer, the poll's title, description and location, and the selected attendees, through the normal booking process (destination calendar, video conferencing, confirmation emails, webhooks), in the accepted state regardless of the source event type's confirmation setting, without checking the owner's availability, and without payment.
- **FR-035**: After finalizing, the poll MUST be Finalized, show the booked time at the top, stop accepting answers, and link to/from the booking in the owner's Bookings list. Participants who answered the poll but are not attendees of the booking MUST receive a "poll finalized" email with the booked time and a calendar attachment; attendees receive the normal booking confirmation instead.
- **FR-036**: Finalizing MUST be atomic and idempotent: concurrent or repeated finalize requests on the same poll result in exactly one booking; if booking creation fails the poll stays Open.
- **FR-037**: Auto-finalize MUST run at the deadline for group polls with it enabled, picking the time with the most Yes answers (ties → earliest start), with all Yes and If need be respondents as attendees, using the same rules as FR-034–FR-036. If no time has any Yes answer, the poll MUST be closed without a booking and the owner notified. Sign-up sheets MUST NOT auto-finalize; they only close at the deadline.

**Sign-up sheets**

- **FR-038**: Each sign-up time MUST display remaining places ("<n> of <limit> left") or **Full**; times MUST be disabled for a participant who holds "times per participant" claims.
- **FR-039**: Claiming MUST immediately create a booking for that participant at that time with the owner as organizer, through the normal booking process (standard confirmation email to the participant, accepted state, no availability check, no payment) and show the booking on the confirmation screen. Claims MUST be refused if the time is full or the participant is at their limit, and these limits MUST hold under concurrent claims (no over-allocation ever).
- **FR-040**: **Unclaim** MUST cancel the participant's booking through the normal cancellation process and free the place. A claim-created booking cancelled by any other route MUST also free the place. Organizers MUST be able to unclaim on behalf of a participant.

**Booking page & bookings list**

- **FR-041**: On `/<username>`, an event type that is visible on the booking page and has at least one open poll created from it with "Show on my booking page" enabled (default on for polls created from an event type) MUST show a "Vote on a time →" link to the most recently created such poll.
- **FR-042**: Bookings created from polls MUST be identifiable as poll bookings in the owner's Bookings list and link to their poll.

**Emails**

- **FR-043**: The system MUST send: poll invitation (personal link, optional organizer message), "your personal link", "you're now a co-organizer", poll finalized (booked time + calendar attachment), and an owner deadline reminder. Booking confirmations and cancellations MUST use the existing booking emails. All user-entered text (titles, names, messages) MUST be safely escaped in emails and pages.

**Webhooks, audit, activity & logging**

- **FR-044**: The owner's existing webhooks MUST fire the existing booking-created and booking-cancelled events for poll bookings, including the poll's identifier in the booking metadata. No new webhook event types.
- **FR-045**: Booking history MUST record poll bookings with the poll identifier and the person who actually performed the action: the owner (as a user actor) when the owner finalizes; the co-organizer (as a guest actor identified by name and email) when a co-organizer finalizes; the system when auto-finalized; the participant (as a guest actor) for claims and unclaims; source web app.
- **FR-046**: The management panel MUST show poll activity: row created, answers changed, comment added, co-organizer added/removed, link reset, row removed, finalized, closed — each with actor name and time.
- **FR-047**: The system MUST log poll creation, finalization, claims, and calendar checks (destination host, status, latency, bytes — never the full URL or response body).

**Embed & comments**

- **FR-048**: The poll MUST be embeddable via the existing embed snippet as `<cal-poll uid="…">`, using the same data, rules and privacy guarantees as the poll page.
- **FR-049**: Participants MUST be able to post comments on an open poll, subject to the visibility rules in US10 and FR-020. Organizers MUST be able to delete any comment.

**Abuse protection**

- **FR-050**: Public poll actions (save row, request personal link, comment, claim, calendar check) MUST be rate-limited per visitor, and inputs MUST be length-limited (name ≤ 100, email ≤ 254, comment ≤ 2,000, description ≤ 5,000 characters).

### Key Entities *(include if feature involves data)*

- **Poll**: A request to find a time, owned by one Cal.diy user. Attributes: public identifier, owner, optional source event type, title, description, duration, location, type (group/sign-up), visibility (all/hidden/anonymous), access (open/invited), sign-up limits (people per time, times per participant), optional deadline, auto-finalize flag, "show on booking page" flag, status (open/finalized/closed), resulting booking (group polls), copied booking questions, timestamps.
- **Proposed Time**: One candidate time of a poll (start, end).
- **Participant**: One person's row on a poll. Name, email (unique per poll, lower case), personal-link token (secret), role (participant/co-organizer), optional linked account, invited-at, answers to booking questions, timestamps.
- **Answer**: A participant's value (Yes / If need be / No) for one proposed time; for sign-up sheets a claim, linked to the booking it created. One per participant per time.
- **Comment**: Text posted on a poll by a participant or organizer, with author and time.
- **Poll Activity Entry**: Record of a management-relevant event (actor, action, time).
- **Instance Poll Settings**: Admin-level limits, calendar-check switch and calendar-check internal-host allowlist.
- **Booking** (existing): Created by finalize or claim; carries a reference to its poll.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can create a poll with 3–10 proposed times and copy its link in under 1 minute (median, measured in usability testing with design partners).
- **SC-002**: The share of polls with at least one duplicate participant (same person, two rows) is below 2%, versus the 23% baseline.
- **SC-003**: 100% of finalized group polls produce a booking on the owner's calendar with attendees and confirmation emails, with no manual retyping.
- **SC-004**: Under the Westbrook launch profile (≈400 participants claiming within 2 minutes on one instance), 95% of claims complete in under 300 ms and zero times are allocated beyond their "people per time" limit or to a participant beyond their "times per participant" limit.
- **SC-005**: In security review and automated tests, zero cases where a participant can obtain another participant's email, token, hidden answers or the owner's calendar details, or can gain co-organizer rights they were not granted.
- **SC-006**: In security review and automated tests, zero cases where a calendar check reaches a non-allowlisted private, loopback, link-local or metadata address, including via redirects.
- **SC-007**: At least 70% of participants who use "Check against my calendar" with a supported link get their answers pre-filled successfully on the first attempt; of failures, most participants recover after seeing the diagnosis (measured in beta).
- **SC-008**: All four design partners (Westbrook, Graz, Harbourside, Brightwater) complete their primary scenario during beta without using an external poll tool.
- **SC-009**: Median time from poll creation to finalization is tracked weekly, along with polls created per week, share created from an event type, and share of participants using calendar check.

## Assumptions

Decisions taken without stakeholder input (nobody was available to answer questions); each resolves an ambiguity or a conflict in the PRD:

- **Returning participants (deviation from PRD §6.3.4 / §8.3)**: The PRD saves answers onto an existing row and hands that row's cookie to whoever types its email. That would let anyone who knows an email address impersonate the participant, read their row in Hidden polls, and — for a co-organizer's email — take over poll management (including finalizing bookings on the owner's calendar). We keep "no duplicate rows" but require proof of email ownership: the personal link is emailed to the address, and the browser is remembered once it is opened. Signed-in users with a verified matching email skip this step.
- **Invited-only matching**: Same proof-of-ownership rule applies; typing an invited email is not enough to answer as that person.
- **Roles on row save (§8.4)**: The single row-save shape includes `role`, but participants may not change roles; only owners/co-organizers can.
- **Visibility is enforced on the data, not just the display (deviation from §8.2)**: The PRD delivers one payload with all participants, emails and the owner's calendar conflicts to every viewer and hides data in the UI. That would break G5 and G7 for anyone inspecting the page data. Participants receive only what their visibility mode allows; organizers receive everything. The "View as participant" instant preview is preserved because organizers already hold the full data and the preview is rendered from it.
- **Owner calendar conflicts** are delivered only to the owner and co-organizers (G5).
- **Payload caching** remains (≤ 10 s) but is separated per viewer role/participant.
- **Calendar check and internal networks (deviation from §9.1)**: Fetching arbitrary URLs from the server on behalf of anonymous visitors, following redirects to any host and echoing the response body would let anyone probe and read the instance's internal network and cloud metadata. Internal destinations are blocked by default (checked on every redirect hop, reusing the project's existing server-side request protection), and instance admins can allowlist specific internal hosts such as `cloud.ling.uni-graz.intern` to support Graz. The 300-character preview is shown only for public destinations; allowlisted internal destinations get a generic diagnosis instead.
- **Audit actor (deviation from §11)**: The PRD records the owner as actor for every finalize/claim. We record who actually acted (owner, co-organizer, participant or system) for accountability, while the booking's organizer is always the owner.
- **Deadline reminder** is sent 24 hours before the deadline (or immediately if less than 24 hours remain at creation).
- **Auto-finalize with no Yes answers** closes the poll without booking and notifies the owner. Attendees for auto-finalize are all Yes and If need be respondents.
- **Open question 1 (auto-finalize for sign-up sheets)**: No; sign-up sheets only close at the deadline.
- **Open question 2 ("If need be" label)**: Handled through translations only; not configurable per poll.
- **Open question 3 (organisation column)**: Not in v1; export contains name, email, role, answers, booking-question answers and comment.
- **Open question 4 (duplicate copies invite list)**: No; duplicate copies settings and times only, to avoid emailing people unintentionally. Organizers can re-paste the list.
- **Open question 5 (time zones)**: Participants see times in their browser time zone with a switcher; pinning a zone is out of scope for v1.
- **Proposed time count**: 1–10 allowed (G1 states 3–10 as the typical case; a 1–2 time poll is still useful for sign-up sheets).
- **"Show on my booking page"** is a per-poll flag, default on for polls created from a visible event type, so owners keep control over the one exception to "unlisted" (G6).
- **Sign-up bookings cancelled elsewhere** free their place.
- **Personal-link rate limits**: at most 3 "send me my link" emails per email per poll per hour; calendar checks default 10 per visitor per poll per hour.
- **Booking questions** copied from an event type are asked when answering (group) or claiming (sign-up) and passed into the booking.
- **Non-goals (from PRD)**: recurring polls, ranked-choice voting, automatic cross-calendar time finding, collective/round-robin team events, API v2 endpoints, paid polls.
- **Dependencies**: existing booking creation and cancellation process, existing booking emails and webhooks, the ICS Feed calendar app's feed parsing, connected-calendar busy-time lookup for owners, existing embed snippet, existing feature-flag and admin settings areas, existing booking audit history, existing scheduled-task runner (for auto-finalize and reminders), existing server-side request protection utilities.
- **Rollout**: Beta from 2027-04-05 with the four design partners on their own instances; GA in v6.6 on 2027-05-10.
