# Feature Specification: Meeting Polls

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Meeting Polls — find a time with a group. An organizer proposes several times, participants answer Yes / If need be / No without an account, and the organizer books the winner as a normal booking. A sign-up sheet variant lets each participant claim their own time. Co-organizers help run a poll without an account. Participants can pre-fill answers from a calendar subscription link."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a group poll and collect answers (Priority: P1)

An organizer (a signed-in Cal.diy user) creates a poll with a title, description, duration, location and 3–10 proposed times, then shares its link. Anyone with the link opens it without an account, enters a name and email, picks Yes / If need be / No for each time, and saves. The participant appears as a row in the results grid, subject to the poll's visibility setting.

**Why this priority**: This is the core value: replacing an external poll tool. Every other story builds on a poll that exists and receives answers.

**Independent Test**: Create a poll with 3 times, open the link in a private browser window, answer, save, and see the row in the grid and in the organizer's view.

**Acceptance Scenarios**:

1. **Given** a signed-in organizer, **When** they save a new poll with a title, duration, location and 3 proposed times, **Then** the poll is created and a shareable link is shown.
2. **Given** an open poll, **When** a visitor without an account enters name and email and saves answers for every time, **Then** a participant row is created and this browser is remembered as that participant.
3. **Given** a participant who saved answers, **When** they return in the same browser, **Then** they see "Edit my answers" on their row and can change their answers.
4. **Given** a participant who answered, **When** the save completes, **Then** they receive an email containing their personal link.
5. **Given** a poll whose deadline has passed, **When** anyone tries to answer or change answers, **Then** the change is refused and the poll shows that answers are closed.
6. **Given** an instance where the feature is switched off, **When** anyone opens a poll link or a poll management page, **Then** the poll is not available.

---

### User Story 2 - Returning participants never create duplicates (Priority: P1)

A participant who lost their personal link, or who switches between phone and laptop, saves answers using the email they used before. Their answers land on their existing row; no second row is created, and the new browser is remembered as that participant.

**Why this priority**: Duplicate participants affected 23% of polls in comparable tools and are the most-cited annoyance. The target is under 2%.

**Independent Test**: Answer a poll in one browser, then answer again from a different browser using the same email with different letter case, and confirm exactly one row exists with the newer answers.

**Acceptance Scenarios**:

1. **Given** a row exists for `Frau.Leitner@example.org`, **When** someone saves from a new browser with `frau.leitner@example.org`, **Then** the existing row is updated and no new row is created.
2. **Given** an invited participant who opens the plain poll link instead of their personal link, **When** they save with their invited email, **Then** their pre-created row is used.
3. **Given** an "Invited people only" poll, **When** someone saves with an email that is not on the invite list, **Then** the save is refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."
4. **Given** a signed-in Cal.diy user, **When** they answer, **Then** their account email is used without typing it and their row is linked to their account.
5. **Given** a row held by a co-organizer, **When** someone else types that co-organizer's email into the answer form from a browser that does not hold that co-organizer's personal link, **Then** the answers are saved to the row but the browser is not granted any organizer rights (see FR-016).

---

### User Story 3 - Finalize a group poll into a normal booking (Priority: P1)

The owner or a co-organizer picks a winning time ("Book this time") or enters a different time ("Book another time"), reviews and adjusts the attendee list (pre-filled with everyone who answered Yes or If need be), and confirms. One booking is created on the owner's calendar as for any booking, accepted immediately, and the poll becomes Finalized and stops accepting answers.

**Why this priority**: Without this the poll is just a vote; this removes the retyping step.

**Independent Test**: With a poll that has answers, finalize one time and verify the booking exists in the owner's Bookings list, attendees received the usual confirmation, and the poll shows Finalized with the booked time.

**Acceptance Scenarios**:

1. **Given** a poll with answers, **When** the owner confirms "Book this time" on a column, **Then** one accepted booking is created with the poll's title, description, location, and the selected attendees, and the poll becomes Finalized.
2. **Given** the booking dialog, **When** the organizer unticks a person or adds an extra attendee, **Then** the booking reflects exactly the final list.
3. **Given** a poll created from an event type that normally requires confirmation, **When** the poll is finalized, **Then** the booking is accepted without a separate confirmation step.
4. **Given** a Finalized poll, **When** a participant tries to answer, **Then** it is refused; the Bookings list links the booking to the poll.
5. **Given** a time that conflicts with an owner's other event or lies outside their availability, **When** the organizer finalizes it, **Then** the booking is still created (the organizer chose it deliberately) and any known conflict was shown to organizers beforehand.
6. **Given** two organizers finalize at nearly the same moment, **When** both confirm, **Then** exactly one booking is created and the second gets a clear message that the poll is already finalized.

---

### User Story 4 - Sign-up sheets with limited places (Priority: P1)

An organizer creates a sign-up sheet with a number of places per time (1–50) and a maximum number of times per participant (1–10). Each time shows remaining places ("2 of 3 left"). A participant claims a time and a booking is created immediately for that participant on the owner's calendar, with the normal confirmation email as their receipt. A full time shows "Full". A participant can unclaim, which cancels their booking and frees the place.

**Why this priority**: Westbrook (about 400 families in two minutes) and Graz need this; the guarantee that no time is ever over-allocated is a headline goal.

**Independent Test**: Create a sheet with 1 place on a time, have two participants claim it at the same moment, and verify exactly one succeeds, one booking exists, and the other sees "Full".

**Acceptance Scenarios**:

1. **Given** a time with 2 of 3 places left, **When** a participant claims it, **Then** a booking is created, a confirmation email is sent, the confirmation screen shows the booking, and the time shows "1 of 3 left".
2. **Given** a time at its limit, **When** a participant tries to claim it, **Then** the claim is refused and the time shows "Full".
3. **Given** a participant who holds the maximum number of claims, **When** they view the sheet, **Then** all other times are disabled for them.
4. **Given** many participants claiming the last place simultaneously, **When** all requests are processed, **Then** no time ever ends up with more claims than allowed and no participant ends up with more claims than allowed.
5. **Given** a participant with a claim, **When** they unclaim, **Then** their booking is cancelled through the normal cancellation flow and the place is available again.
6. **Given** a time that overlaps an event on the owner's calendar, **When** a participant claims it, **Then** the claim succeeds because owner-chosen times are not checked against the owner's availability.
7. **Given** the Westbrook launch profile (about 400 families in the first two minutes), **When** claims arrive, **Then** claims are answered within 300 ms for 95% of requests.

---

### User Story 5 - Invite people by email (Priority: P2)

The organizer pastes email addresses (one per line, or CSV with name,email). Each address gets an invitation email with a personal link (and an optional message from the organizer), and a participant row is created in advance. The share dialog also offers the plain link and a printable QR code.

**Why this priority**: Required for "Invited people only" polls and for hidden panel interviews, but a poll is usable via plain link without it.

**Independent Test**: Paste three addresses, verify three pre-created rows with no answers, three emails with distinct personal links, and that the QR code resolves to the plain poll link.

**Acceptance Scenarios**:

1. **Given** a pasted list with duplicates and malformed lines, **When** the organizer sends invitations, **Then** each valid unique address is invited once and the organizer sees which lines were skipped and why.
2. **Given** an invited person, **When** they open their personal link, **Then** they are recognised as that participant and this browser is remembered.
3. **Given** the participant limit has been reached, **When** more invitations are sent, **Then** the excess is refused with a clear message.

---

### User Story 6 - Check against my calendar (Priority: P2)

A participant, with or without an account, pastes a calendar subscription link (Google secret iCal address, iCloud public link, Outlook published ICS, Nextcloud / Fastmail / Proton export link; `webcal://` accepted). The system finds which proposed times overlap busy events, pre-fills No for those and Yes for the rest, and the participant reviews and saves. The link is used once and never stored. Signed-in users may instead use their connected calendars.

**Why this priority**: Differentiating convenience; polls work without it.

**Independent Test**: Provide a calendar feed with one event overlapping the second proposed time and confirm the answer form is pre-filled No for that time and Yes for the others, and that nothing from the link remains stored afterwards.

**Acceptance Scenarios**:

1. **Given** a valid subscription link, **When** the participant runs the check, **Then** overlapping times are pre-filled No, the rest Yes, and nothing is saved until the participant saves.
2. **Given** a link that redirects (e.g. iCloud `webcal://`), **When** the check runs, **Then** the redirect is followed (subject to the same address rules at each hop).
3. **Given** a link that does not return a readable calendar (for example a login page), **When** the check runs, **Then** the dialog says "We couldn't read this as a calendar" and shows the first 300 characters received.
4. **Given** a link to a calendar hosted on the instance's own internal network, **When** the instance administrator has explicitly allowed that host, **Then** the check works; **When** it has not been allowed, **Then** the check is refused with a message that tells the participant the address is not permitted (without fetching it).
5. **Given** the administrator switched the check off, **When** a participant opens the poll, **Then** the option is not offered.
6. **Given** a feed that is very large or slow, **When** it exceeds 10 seconds or 5 MB, **Then** the check fails with a clear message.

---

### User Story 7 - Co-organizers without an account (Priority: P2)

The owner (or a co-organizer) chooses "Make co-organizer" on a participant row. That person gets an email, and from their personal link or remembered browser sees the same management panel as the owner (everything except deleting the poll). "Remove as co-organizer" reverts them to a normal participant.

**Why this priority**: Needed for secretaries and assistants (Graz); the owner can run polls alone without it.

**Independent Test**: Promote a participant, open their personal link in a clean browser, see the management panel, finalize a poll, then demote them and confirm the panel no longer opens.

**Acceptance Scenarios**:

1. **Given** a participant row, **When** an organizer makes them co-organizer, **Then** the row shows a "Co-organizer" badge and an email "Jo Ramsay asked you to help organize 'Spring social'" is sent.
2. **Given** a co-organizer opened via their personal link, **When** they open the poll, **Then** the management panel is available and they can edit any row, invite, finalize and close, but cannot delete the poll.
3. **Given** a co-organizer who is removed, **When** they reload the poll, **Then** the management panel is no longer available to them.
4. **Given** an ordinary participant, **When** they try to change their own role or another row, **Then** the change is refused.

---

### User Story 8 - Visibility modes and privacy of the organizer (Priority: P2)

Polls can be "Everyone sees everything", "Hidden" (participants see only their own row and per-time totals) or "Anonymous" (names replaced by "Participant 1…n"). Organizers see everything and can preview the participant view instantly via a "View as participant" toggle. Participants never see anything about the owner's calendar beyond the proposed times.

**Why this priority**: Brightwater (candidates must not see each other) depends on this; it is a trust issue rather than a core mechanic.

**Independent Test**: In a Hidden poll with three participants, load the poll as one participant and confirm no other participant's name, email, answers or comments are present anywhere in what the browser receives, only totals per time.

**Acceptance Scenarios**:

1. **Given** a Hidden poll, **When** a participant views it, **Then** they see only their own row and per-time totals; other participants' names, emails, answers and comments are not delivered to their device at all.
2. **Given** an Anonymous poll, **When** a participant views it, **Then** other rows show "Participant 1…n" with answers, and no names, emails or comments that identify people.
3. **Given** any poll, **When** a participant (non-organizer) views it, **Then** other participants' email addresses are never shown; only organizers see emails.
4. **Given** any poll, **When** a participant views it, **Then** no information about the owner's calendar events (titles, times, calendar names) is shown; conflict badges appear only in the organizer's management panel.
5. **Given** an organizer toggles "View as participant", **When** they switch modes, **Then** the grid switches instantly without a reload, showing exactly what a participant in that role would see.

---

### User Story 9 - Comments, close, duplicate, delete, export, auto-finalize (Priority: P3)

Participants can leave a comment. The owner can edit details and times, close a poll, duplicate it, delete it (co-organizers cannot delete), and export results as CSV. For group polls with auto-finalize enabled, the time with the most Yes answers (ties → earliest) is booked at the deadline; the owner receives a deadline reminder.

**Why this priority**: Useful lifecycle features that round out the product but are not needed for the first useful poll.

**Independent Test**: Enable auto-finalize with a deadline in the near future, add answers, wait past the deadline, and verify the correct time is booked and the owner notified.

**Acceptance Scenarios**:

1. **Given** auto-finalize is on and the deadline passes, **When** the scheduled run happens, **Then** the time with most Yes answers is booked (ties → earliest) with attendees who answered Yes or If need be for it.
2. **Given** auto-finalize is on but nobody answered Yes to any time, **When** the deadline passes, **Then** no booking is created, the poll closes, and the owner is told why.
3. **Given** a sign-up sheet with a deadline, **When** the deadline passes, **Then** the sheet closes (no auto-finalize applies) and no new claims are accepted.
4. **Given** the owner exports results, **When** the CSV is produced, **Then** it contains one row per participant with their answers per time and is safe to open in a spreadsheet (cells starting with `=`, `+`, `-`, `@` are neutralised).
5. **Given** a poll is duplicated, **When** the copy is created, **Then** settings and proposed times are copied but participants, answers, comments and invite list are not.
6. **Given** an owner edits proposed times after answers exist, **When** a time is removed, **Then** the owner is warned that answers (and any sign-up claims, which are cancelled with notification) for that time are affected before confirming.

---

### User Story 10 - Create from event type and discover from the booking page (Priority: P3)

From an event type's menu, the owner can "Create poll from this event type", prefilling duration, location and booking questions. On the owner's public page, an event type with at least one open, link-accessible poll created from it shows a "Vote on a time →" link to the most recent such poll. A paid event type produces a poll that books without payment, and the editor shows a notice.

**Why this priority**: Convenience and discoverability (Harbourside); polls work without it.

**Independent Test**: Create a poll from an event type, open the owner's public page logged out, and confirm the link appears; close the poll and confirm it disappears.

**Acceptance Scenarios**:

1. **Given** an event type, **When** the owner creates a poll from it, **Then** duration, location and booking questions are prefilled and editable.
2. **Given** an event type with a price, **When** the owner starts a poll from it, **Then** a notice states the resulting bookings are not paid.
3. **Given** an open poll with open access created from an event type, **When** a visitor opens the owner's page, **Then** a "Vote on a time →" link to the most recent open poll shows under that event type.
4. **Given** an "Invited people only", closed, finalized or hidden-from-listing poll, **When** a visitor opens the owner's page, **Then** no link to it appears.

---

### User Story 11 - Embed and instance administration (Priority: P3)

A poll can be embedded in other websites through the existing embed mechanism. Instance admins can turn the feature on or off, set the maximum open polls per user (default 50) and maximum participants per poll (default 500), switch "Check against my calendar" on or off, and allow specific internal hosts for the calendar check.

**Why this priority**: Operational controls and reach; needed by GA but not for first usage.

**Independent Test**: Turn the feature off and confirm existing poll links and management pages become unavailable; turn on and confirm they return with data intact.

**Acceptance Scenarios**:

1. **Given** the embed snippet for a poll, **When** it is placed on a page, **Then** the poll renders and works in the embed with the same behaviour and privacy rules as the poll page.
2. **Given** a user at the open-poll limit, **When** they try to create another, **Then** it is refused with a message naming the limit.
3. **Given** a poll at the participant limit, **When** a new person tries to answer, **Then** they are told the poll is full.
4. **Given** a new install or an upgrade to the GA release, **When** the instance starts, **Then** the feature is on by default.

---

### Edge Cases

- Two people answer with the same email at the same moment: exactly one row results.
- A participant's email differs only by case or surrounding whitespace: treated as the same person.
- An organizer changes a participant's email to one already used on the poll: refused with a clear message.
- A participant opens a personal link whose participant was removed: treated as a new visitor, with a clear message.
- A poll with proposed times in the past: past times cannot be claimed or finalized without explicit organizer override for group polls; they are not offered for claim on sign-up sheets.
- Participants in different time zones: times display in the viewer's browser time zone with a switcher; the stored times are unambiguous.
- Owner account deleted: the poll and its participants are deleted; existing bookings follow normal booking rules.
- Event type deleted after poll creation: the poll keeps its copied settings and loses only the link to the event type.
- Booking cancelled by the owner outside the poll (finalized poll or a claim): the poll reflects it (claim freed; finalized poll shows the booking as cancelled).
- Claim attempted after deadline, after close, or on a Finalized poll: refused.
- Calendar-check link points at a private/internal/loopback/link-local/cloud-metadata address that is not allowed, or redirects there: refused without leaking whether anything is listening there.
- Calendar-check response is not a calendar: only the first 300 characters are shown, and only when the fetch itself was permitted.
- A participant name or comment contains markup or script: displayed as plain text everywhere, including emails and CSV.
- Anonymous visitors hammering answer, claim or calendar-check endpoints: rate-limited with a friendly "try again shortly" message that does not block legitimate load at a sign-up launch.
- Poll payload shown to many participants at once during a sign-up launch: each viewer receives only what their role and the poll's visibility permit, never another viewer's data.
- Invitation email address matches an existing co-organizer or the owner's own email: handled without creating a duplicate or a privilege change.

## Requirements *(mandatory)*

### Functional Requirements

**Creating and editing**

- **FR-001**: Signed-in users MUST be able to create a poll with title, description, duration, location, 3–10 proposed times, type (Group poll or Sign-up sheet), visibility, who can answer, optional deadline and auto-finalize setting; defaults are Group poll, Everyone sees everything, Anyone with the link, no deadline, auto-finalize off.
- **FR-002**: Proposed times MUST be pickable on a week view that shows the owner's availability; times outside availability MUST be allowed and visibly distinguished (dashed outline).
- **FR-003**: On save the system MUST show the poll's unique, unguessable shareable link.
- **FR-004**: Sign-up sheets MUST support people per time (1–50, default 1) and times per participant (1–10, default 1); these settings MUST NOT apply to group polls. Auto-finalize MUST apply to group polls only.
- **FR-005**: Creating a poll from an event type MUST copy duration, location and booking questions, and MUST show a notice that bookings from polls are unpaid when the event type has a price.
- **FR-006**: The owner MUST be able to edit, close, duplicate (without participants, answers, comments or invite list), delete, and export CSV of a poll; co-organizers MUST NOT be able to delete.

**Inviting**

- **FR-007**: Organizers MUST be able to invite by pasted email list (one per line or `name,email` CSV); each valid unique address gets a pre-created participant row and an email with a personal link and optional organizer message; invalid and duplicate lines are reported back.
- **FR-008**: The share dialog MUST offer the plain link and a printable QR code.

**Answering and identity**

- **FR-009**: Participants MUST be able to answer without an account by entering name and email and choosing Yes / If need be / No for each time.
- **FR-010**: Saving MUST remember the participant in that browser for 180 days, inaccessible to page scripts, and email them their personal link.
- **FR-011**: Saving with an email that already has a row on the poll (case-insensitive) MUST update that row and MUST NOT create a second row, including for invited people using the plain link.
- **FR-012**: In "Invited people only" polls, saves from emails not on the invite list MUST be refused with the message "This poll is for invited people. Use the link from your invitation, or ask the organizer."
- **FR-013**: Signed-in users MUST be recognised by their account email, and their row linked to their account.
- **FR-014**: Participants MUST be able to change only their own row; owner and co-organizers MUST be able to change any row (name, email, answers, comment, role) or remove it. There MUST be a single validation rule set for row changes, whoever makes them.
- **FR-015**: Participants MUST be able to leave comments.
- **FR-016**: Organizer-level rights MUST be granted only to the owner's signed-in session or to a browser that proved it holds a co-organizer's personal link; they MUST NOT be granted merely because someone typed a co-organizer's email. A participant MUST NOT be able to change their own role. An email match MAY merge answers onto a row but only gives that browser participant-level rights on it.
- **FR-017**: Answers MUST be refused after the deadline, once Finalized or Closed, and when the participant limit is reached for new people.

**Visibility and privacy**

- **FR-018**: Visibility rules (Everyone / Hidden / Anonymous) MUST be enforced on what is delivered to each viewer; data a viewer may not see MUST NOT reach their device, even in hidden form.
- **FR-019**: Only organizers MAY see participants' email addresses.
- **FR-020**: Participants MUST NOT see any information from the owner's calendars. Conflict information (title, start, end, calendar name of overlapping events) MUST be shown only to organizers, as "Conflicts with: …" badges on times, reflecting the owner's calendar at view time.
- **FR-021**: Polls MUST be unlisted: no listing or search of polls exists for the public, and poll pages MUST ask search engines not to index them. The only public pointer is the "Vote on a time →" link (FR-033).
- **FR-022**: Poll content visible to participants MUST be refreshed within 10 seconds of any change, but caching MUST NEVER cause one viewer to receive another viewer's data or a different role's view.
- **FR-023**: The management panel MUST include a "View as participant" toggle that instantly previews each visibility mode without reloading.

**Calendar check**

- **FR-024**: Any participant MUST be able to paste a calendar subscription link (including `webcal://`, treated as HTTPS) to pre-fill No for overlapping times and Yes otherwise; results MUST NOT be saved until the participant saves; the link MUST NOT be stored or logged beyond host-level diagnostics.
- **FR-025**: Calendar parsing MUST be consistent with the existing ICS Feed calendar integration, so a link valid in one is valid in the other.
- **FR-026**: Redirects MUST be followed. Timeout 10 seconds; maximum 5 MB.
- **FR-027**: By default the check MUST refuse addresses that are loopback, private, link-local, cloud-metadata or otherwise internal, checking every redirect hop and the resolved address at connection time. Instance administrators MUST be able to explicitly allow specific internal hosts or ranges so that on-premise calendars (for example a university Nextcloud) work.
- **FR-028**: On a permitted fetch that does not parse as a calendar, the response MUST say "We couldn't read this as a calendar" and show the first 300 characters received as plain text. For refused addresses, no part of any response is shown.
- **FR-029**: Signed-in users MUST be able to use their connected calendars instead of a link.
- **FR-030**: The calendar check MUST be rate-limited per visitor and per poll, and administrators MUST be able to switch it off.

**Finalizing**

- **FR-031**: Owner and co-organizers MUST be able to finalize a group poll on a proposed time or on a different time they enter, choosing attendees (default: everyone answering Yes or If need be for that time; list editable; extra attendees addable).
- **FR-032**: Finalizing MUST create exactly one accepted booking on the owner's calendar through the normal booking path (destination calendar, video app, confirmation emails, webhooks with the poll identifier in booking metadata), without enforcing the owner's availability, set the poll to Finalized, show the booked time on the poll, and link the booking from the owner's Bookings list. Concurrent finalize attempts MUST result in one booking.
- **FR-032a**: When finalizing, the system MUST send a "poll finalized" email with the booked time and a calendar file to the attendees.
- **FR-033**: On the owner's public page, an event type with at least one open, anyone-with-the-link poll created from it MUST show a "Vote on a time →" link to the most recent such poll; polls that are invited-only, closed, finalized or past deadline MUST NOT be linked.
- **FR-034**: Auto-finalize MUST run at the deadline for group polls with it enabled, picking the time with the most Yes answers (ties → earliest), and MUST notify the owner; with no Yes answers it MUST close the poll without booking and tell the owner. The owner MUST also receive a deadline reminder email.

**Sign-up sheets**

- **FR-035**: Each time MUST display remaining places and "Full" when none remain; participants at their limit MUST see other times disabled.
- **FR-036**: Claiming MUST immediately create a booking for the participant on the owner's calendar (not enforcing the owner's availability), send the normal confirmation email, and show the booking on the confirmation screen.
- **FR-037**: The system MUST NEVER allow more claims on a time than people-per-time, or more claims per participant than times-per-participant, including under simultaneous requests.
- **FR-038**: If booking creation fails, the claim MUST NOT be recorded; if recording fails after booking creation, the booking MUST be cancelled so places and bookings never disagree.
- **FR-039**: Unclaiming MUST cancel the participant's booking through the normal cancellation path and free the place; cancelling that booking elsewhere MUST free the place too.
- **FR-040**: Claims MUST answer within 300 ms for 95% of requests under about 400 claimants in two minutes.
- **FR-041**: Claims MUST be refused after the deadline, on closed polls, or for times already in the past.

**Co-organizers**

- **FR-042**: Organizers MUST be able to make a participant row a co-organizer and remove that status; making one MUST email that person, and the row MUST show a "Co-organizer" badge.
- **FR-043**: The management panel MUST open for the owner (signed in) and for co-organizers identified by personal link or remembered browser, and close immediately when co-organizer status is removed.

**Audit, activity and observability**

- **FR-044**: Bookings created by finalize or claim MUST be recorded in booking history with the owner as actor, source web app, and the poll identifier; unclaims MUST record the participant as a guest actor.
- **FR-045**: The management panel MUST show a poll activity log: row created, answers changed, comment added, co-organizer added/removed, finalized, each with participant name and time.
- **FR-046**: The system MUST log poll creation, finalize, claim and calendar-check events (for calendar check: host, status, latency, size) in a dedicated log stream, without logging full calendar URLs or participant emails.
- **FR-047**: The system MUST make it possible to measure: polls created per week, share created from an event type, median time from creation to finalize, share of participants using the calendar check, duplicate-participant rate, and claims per minute at peak.

**Administration and safety**

- **FR-048**: The feature MUST sit behind an instance-level switch, on by default for new installs and upgrades, that admins can turn off from the admin features settings; turning it off makes polls unavailable without deleting data.
- **FR-049**: Admins MUST be able to set maximum open polls per user (default 50), maximum participants per poll (default 500), the calendar-check switch (default on), and the internal-host allowlist (default empty).
- **FR-050**: All user-supplied text (names, comments, titles, descriptions) MUST be treated as plain text in pages, emails and exports.
- **FR-051**: Public answer, comment, claim and calendar-check actions MUST be rate-limited in a way that tolerates a school's launch evening.
- **FR-052**: Participant personal links are credentials and MUST be unguessable and MUST NOT appear in logs, analytics or referrer headers sent to third parties.
- **FR-053**: All new user-facing text MUST be translatable, including the wording of the middle answer ("If need be").
- **FR-054**: Polls MUST be embeddable via the existing embed mechanism with the same privacy rules as the poll page.

### Key Entities

- **Poll**: A proposal to find or hand out times. Has an owner, optional source event type, title, description, duration, location, type, visibility, access mode, optional per-time and per-participant limits (sign-up sheets only), optional deadline, auto-finalize flag, status (Open, Finalized, Closed), and, for group polls, the resulting booking. Has a unique unguessable identifier used in its link.
- **Proposed Time**: One start/end option belonging to a poll.
- **Participant**: A person on a poll, identified by name, a lower-cased email unique within the poll, a secret personal token, a role (Participant or Co-organizer), optional link to a Cal.diy account, optional invitation time, and an optional comment.
- **Answer**: A participant's Yes / If need be / No for one time; on sign-up sheets also the booking made by their claim.
- **Comment / Activity entry**: Free-text participant comments and the management panel's log of what happened.
- **Booking (existing)**: Created by finalize or claim; linked back to the poll.
- **Instance settings**: Feature switch, limits, calendar-check switch and allowed internal hosts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can create a poll with 3–10 proposed times and have its link ready to share in under 1 minute.
- **SC-002**: Fewer than 2% of polls contain a duplicate participant (baseline in comparable tools: 23%).
- **SC-003**: 95% of participants complete answering on their first attempt without creating an account and from either a phone or a laptop.
- **SC-004**: Finalizing a poll produces a booking with correct attendees without any retyping in 100% of finalizations.
- **SC-005**: Across sign-up sheet launches, zero times are ever handed out beyond their allowed places and zero participants hold more than their allowed times, including under simultaneous claims.
- **SC-006**: During a launch of about 400 claimants in the first two minutes, 95% of claims receive a result in under 300 ms.
- **SC-007**: In Hidden and Anonymous polls, an inspection of everything a non-organizer's device receives reveals zero other participants' identifying data, and in all polls zero owner calendar details and zero other participants' emails.
- **SC-008**: Nobody without the owner's session or a co-organizer's personal link can reach organizer controls, in 100% of tested attempts including attempts that type a co-organizer's email.
- **SC-009**: Calendar check requests to internal, loopback or metadata addresses that the administrator has not allowed are refused in 100% of tested cases, including via redirect and via name resolution to such an address; allowed on-premise calendars work.
- **SC-010**: A participant pasting a link that is not a calendar can identify the problem from the dialog alone in at least 80% of usability sessions.
- **SC-011**: With the feature switched off, no poll page or poll action is reachable; with it switched on again, all earlier data is intact.
- **SC-012**: Design partners (Westbrook, Graz, Harbourside, Brightwater) each complete one real poll or sign-up sheet during the beta without using an external poll tool.

## Assumptions

- Repository scope: web app, public poll API and embed only; no separate public developer API in this version. No recurring polls, ranked-choice voting, automatic time-finding across participants' calendars, or collective/round-robin events.
- Paid polls are not supported: bookings from polls are unpaid and the editor shows a notice.
- Instance-wide switch off hides polls rather than deleting data; existing poll bookings are unaffected.
- **Decision (security) — calendar check and internal networks**: The PRD requires both that on-network calendars work and that any anonymous visitor can use the check and see a 300-character preview. Together these would let anyone read internal services. Resolution: internal addresses are blocked by default and administrators explicitly allow specific internal hosts (the Graz Nextcloud is the reference case). Everything else in the PRD's behaviour is retained.
- **Decision (security) — returning participants**: Matching by email lets answers merge onto an existing row (to meet the duplicate goal), but because email is not proof of identity, it grants only participant-level rights on that row. Co-organizer rights require the personal link (or a signed-in account whose verified email matches). A participant can never change their own role.
- **Decision (privacy) — one payload vs. visibility**: The PRD's idea of a single shared payload with display-only visibility is interpreted as one *source of data* whose content is filtered per viewer role before delivery. Participants' emails, owner-calendar conflicts and (in Hidden/Anonymous polls) other participants' data are never included for non-organizers. "View as participant" for organizers is a preview mode that is computed locally from organizer-visible data and does not weaken what real participants receive.
- **Decision — discoverability**: "Vote on a time →" is a deliberate exception to "unlisted" and applies only to open, anyone-with-the-link polls created from an event type. Invited-only polls are never linked.
- **Decision — open questions from the PRD**: (1) sign-up sheets do not auto-finalize; at their deadline they simply close. (2) The middle answer label is translatable text only; no per-poll custom label. (3) No free-text "organisation" field in v1; CSV export has name, email, role, answers per time and comment. (4) Duplicating a poll does not copy the invite list, for privacy; organizers can paste the list again. (5) Times show in the viewer's browser time zone with a switcher; pinning a zone is out of scope.
- Ties and multiple answers: "most Yes answers" counts only Yes (If need be is counted for attendee lists but not for ranking).
- Cleanup: polls and their participants are retained until deleted by the owner or the owner's account; no automatic expiry in v1.
- Participants' remembered-browser identity lasts 180 days; clearing cookies means using the personal link or retyping the same email.
- Beta rollout (from 2027-04-05), GA (2027-05-10) and the load test of sign-up claims are scheduling facts and not part of the feature's behaviour.
- Dependencies: existing booking, cancellation, email, webhook, booking-history, calendar-integration, ICS Feed calendar, scheduled-task, embed and admin-feature-flag capabilities are reused as they are.
