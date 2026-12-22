# Feature Specification: Meeting Polls — find a time with a group

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Meeting Polls — find a time with a group' (approved for build; beta 2027-04-05, GA in v6.6 on 2027-05-10). Organizers propose times, participants vote Yes / If need be / No without an account, and the organizer books the winning time as a normal booking. A sign-up sheet variant lets each participant claim their own time. Participants can pre-fill answers from a calendar subscription link. Co-organizers without accounts can help run a poll."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a group poll and collect answers (Priority: P1)

An organizer (a signed-in Cal.diy user) creates a poll with a title, description, duration, location and 3–10 proposed times, and gets a link to share. Anyone with the link opens the poll without an account, enters their name and email, marks each time Yes / If need be / No, and saves. The organizer sees everyone's answers in a grid with per-time totals.

**Why this priority**: This is the core value of the feature and replaces the external poll tool (Doodle/Rallly) that 14 of 23 interviewed self-hosters run today. Without it nothing else is useful.

**Independent Test**: Create a poll with three times, open its link in a private browser window, answer as two different people, and check that the organizer's grid shows both rows and correct totals.

**Acceptance Scenarios**:

1. **Given** a signed-in user on Bookings → Polls, **When** they enter a title, duration, location and three proposed times and save, **Then** the poll is created with status Open and its shareable link is shown and can be copied.
2. **Given** a user editing one of their event types, **When** they choose "Create poll from this event type", **Then** the poll editor opens with the event type's duration, location and booking questions already filled in.
3. **Given** the week view in the poll editor, **When** the organizer adds a time outside their availability, **Then** the time is accepted and marked with a dashed outline.
4. **Given** an open poll with "Anyone with the link" access, **When** a visitor without an account enters a name and a valid email, answers every time and saves, **Then** a participant row is created, the browser remembers the participant, and the participant receives an email with their personal link.
5. **Given** a participant who has saved answers in this browser, **When** they reopen the poll, **Then** their row shows "Edit my answers" and they can change and save their answers.
6. **Given** an organizer viewing their poll, **When** participants have answered, **Then** the grid shows each participant's answers and per-time counts of Yes and If need be.

---

### User Story 2 - Finalize a group poll into a real booking (Priority: P1)

The organizer picks the winning time ("Book this time") or enters a different agreed time ("Book another time"), reviews the attendee list (pre-filled with everyone who answered Yes or If need be for that time), and confirms. One normal, accepted booking is created on the owner's calendar, with the usual calendar event, video link and confirmation emails. The poll becomes Finalized.

**Why this priority**: Without finalizing, the organizer still has to retype the result by hand, which is the problem this feature is meant to remove (G3).

**Independent Test**: Using a poll with answers, click "Book this time" on one column, confirm, and check that a booking exists on the owner's calendar with the selected attendees, that confirmation emails were sent, and that the poll shows Finalized and no longer accepts answers.

**Acceptance Scenarios**:

1. **Given** an open group poll, **When** the organizer chooses "Book this time" on a time, **Then** the dialog lists every participant who answered Yes or If need be for that time, all pre-selected, and lets the organizer untick people or add extra attendees by name and email.
2. **Given** the finalize dialog, **When** the organizer confirms, **Then** exactly one booking is created on the owner's calendar with the poll's title, description, location and the selected attendees. The booking goes to the owner's destination calendar, gets the configured video conferencing link, and sends the standard confirmation emails.
3. **Given** a poll created from an event type that requires confirmation, **When** it is finalized, **Then** the booking is created already accepted.
4. **Given** a poll created from an event type that has a price, **When** it is finalized, **Then** the booking is created without payment, and the editor showed a notice about this when the poll was created.
5. **Given** a finalized poll, **When** anyone opens it, **Then** the booked time is shown at the top and answers can no longer be saved or changed.
6. **Given** the organizer chooses "Book another time" and enters a time that was not proposed, **When** they confirm, **Then** the booking is created at that time even if it conflicts with the owner's availability.
7. **Given** two organizers who both click confirm on the same poll at the same moment, **When** both requests are processed, **Then** only one booking is created and the second organizer is told the poll was already finalized.
8. **Given** a finalized poll, **When** the owner opens their Bookings list, **Then** the poll links to the resulting booking and the booking links back to the poll.

---

### User Story 3 - Come back and change answers without creating a duplicate (Priority: P1)

A participant answered on their laptop and later opens the plain poll link on their phone. They enter the same email again. Instead of a second row, Cal.diy keeps the existing row and lets them reach it safely.

**Why this priority**: In 23% of polls in partner exports someone appeared twice, and it was the most-cited annoyance in interviews. G2 makes "no duplicates" a goal.

**Independent Test**: Answer a poll in browser A, then open the plain link in browser B and save with the same email in different letter case. Confirm that the poll still has only one row for that email and that the participant can update it.

**Acceptance Scenarios**:

1. **Given** a participant row exists for `frau.leitner@uni-graz.at`, **When** someone in a new browser saves answers with `Frau.Leitner@uni-graz.at`, **Then** no second row is created. The existing row's answers are not changed yet. The person is told "You've already answered this poll. We've emailed you a link to edit your answers.", and the personal link is emailed to that address.
2. **Given** the person from scenario 1 opens the emailed personal link, **When** the poll loads, **Then** the browser is remembered as that participant and they can edit the row, with the answers they just entered offered for saving.
3. **Given** a signed-in Cal.diy user with a verified account email that matches an existing row, **When** they open the poll, **Then** they are recognised as that participant without typing their email and can edit the row directly.
4. **Given** an invited participant who opens the plain link instead of their personal link, **When** they enter their invited email, **Then** they get the same "we've emailed you a link" outcome and no duplicate row is created.
5. **Given** a personal link `/poll/<uid>?p=<token>`, **When** it is opened in any browser, **Then** that browser is remembered as the participant, and the token is removed from the visible address after loading.

---

### User Story 4 - Sign-up sheet: claim your own time (Priority: P2)

An organizer (e.g. a Westbrook teacher) creates a sign-up sheet with a set number of people per time and times per participant. Participants choose a time and save. Each claim immediately becomes its own booking on the organizer's calendar, with a confirmation email that serves as the participant's receipt. Times that are full show as Full. A participant can unclaim, which cancels the booking and frees the place.

**Why this priority**: This is a distinct, high-value use case (parent–teacher conferences, office hours) with a hard correctness requirement (G4: never overbook). It depends on the poll basics from Story 1.

**Independent Test**: Create a sign-up sheet with 1 person per time and 1 time per participant, have many participants claim the same time at the same moment, and check that exactly one booking exists for that time and everyone else sees it as Full.

**Acceptance Scenarios**:

1. **Given** a sign-up sheet with 3 people per time, **When** a participant opens it, **Then** each time shows its free places (e.g. "2 of 3 left").
2. **Given** a remembered participant below their claim limit, **When** they claim a time with free places, **Then** a booking for that participant at that time is created on the owner's calendar, the standard confirmation email is sent to them, and the confirmation screen shows the booking.
3. **Given** a time that has reached its people-per-time limit, **When** any participant views or tries to claim it, **Then** it shows as Full and the claim is refused.
4. **Given** a participant who holds as many claims as "times per participant" allows, **When** they view the sheet, **Then** the other times are disabled for them, and a claim attempt is refused.
5. **Given** 400 participants claiming within two minutes, several of them on the same time at the same moment, **When** the claims are processed, **Then** no time ever has more claims than its limit and no participant ever holds more claims than their limit.
6. **Given** a participant holding a claim, **When** they choose Unclaim, **Then** their booking is cancelled through the normal cancellation path (cancellation emails sent) and the place becomes free.
7. **Given** a claimed time that conflicts with an event on the owner's calendar, **When** a participant claims it, **Then** the claim still succeeds, because sign-up times skip the availability check.

---

### User Story 5 - Co-organizers run a poll without an account (Priority: P2)

The owner marks a participant (e.g. department secretary Frau Leitner) as co-organizer. She gets an email, and from her personal link or remembered browser she sees the same management panel as the owner. She can manage participants, invite people, close and finalize the poll, but she cannot delete it.

**Why this priority**: The Graz partner depends on this, and it is the main delegation story. It builds on Stories 1–3.

**Independent Test**: Owner makes a participant a co-organizer. In that participant's browser, check that the management panel opens, that finalize works and creates the booking on the owner's calendar, and that delete is not available.

**Acceptance Scenarios**:

1. **Given** the owner viewing the results grid, **When** they choose "Make co-organizer" on a row, **Then** the row shows a "Co-organizer" badge and the person receives an email like "Jo Ramsay asked you to help organize 'Spring social'".
2. **Given** a co-organizer opening the poll through their personal link or remembered browser, **When** the page loads, **Then** the management panel opens for them as it does for the owner.
3. **Given** a co-organizer, **When** they finalize, edit poll details or times, invite, close, duplicate, export, or edit any participant row, **Then** the action succeeds.
4. **Given** a co-organizer, **When** they try to delete the poll, **Then** the option is not offered and a direct attempt is refused.
5. **Given** an ordinary participant editing their own row, **When** they try to change their role to co-organizer (including by crafting a request), **Then** the change is refused.
6. **Given** a co-organizer, **When** "Remove as co-organizer" is chosen on their row, **Then** the row becomes a normal participant and the management panel no longer opens for them.

---

### User Story 6 - Visibility and access settings (Priority: P2)

Brightwater creates a Hidden panel-interview poll so candidates cannot see each other. Graz restricts a defence-committee poll to invited people. Harbourside uses anonymous polls for socials.

**Why this priority**: Privacy commitments (G5, G7) and a design partner (Brightwater) depend on this. Getting it wrong exposes personal data.

**Independent Test**: Create a Hidden poll with three participants. As one participant, inspect everything the poll page receives and check that it contains no other participant's name, email or individual answers, only per-time totals.

**Acceptance Scenarios**:

1. **Given** a Hidden poll, **When** a participant views it, **Then** they see only their own row and per-time totals. No other participant's name, email or answers reach their device.
2. **Given** an Anonymous poll, **When** a participant views it, **Then** other rows show as "Participant 1…n", and no other participant's name or email reaches their device.
3. **Given** an "Everyone sees everything" poll, **When** a participant views it, **Then** they see other participants' names and answers but never other participants' email addresses.
4. **Given** the owner or a co-organizer in the management panel, **When** they toggle "View as participant", **Then** the grid switches instantly, without a reload, to what a participant would see under the current visibility setting.
5. **Given** an "Invited people only" poll, **When** someone saves with an email that is not on the invite list, **Then** the save is refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."
6. **Given** any poll, **When** a participant or anonymous visitor views it, **Then** they see nothing about the owner's calendar beyond the proposed times. In particular they see no conflicts, event titles or busy times.

---

### User Story 7 - Invite people by email (Priority: P2)

The organizer pastes a list of email addresses (one per line, or CSV with name,email). Each person gets a participant row in advance and an invitation email with their personal link. The share dialog also offers the plain link and a printable QR code.

**Why this priority**: Needed for "Invited people only" polls and for Westbrook and Graz. Polls are still usable without it, through the plain link.

**Independent Test**: Paste five addresses, including one duplicate and one invalid. Check that four rows are created without answers, that four invitation emails with distinct personal links are sent, and that the invalid line is reported.

**Acceptance Scenarios**:

1. **Given** the invite dialog, **When** the organizer pastes addresses or name,email CSV lines and an optional message, **Then** a participant row is created for each new valid address, each gets an invitation email with their personal link and the message, and invalid or duplicate lines are listed back to the organizer.
2. **Given** an address that already has a row on the poll, **When** it is invited again, **Then** no second row is created. The organizer can choose to resend that person's invitation.
3. **Given** the share dialog, **When** opened, **Then** it shows the plain poll link with a copy button and a QR code that can be downloaded or printed.

---

### User Story 8 - Check against my calendar (Priority: P3)

Next to their answer row, a participant pastes a calendar subscription link (Google secret iCal address, iCloud public link, Outlook published ICS, Nextcloud/Fastmail/Proton export, `webcal://` accepted). Cal.diy reads it once, pre-fills No for proposed times that overlap busy events and Yes for the rest, and the participant reviews and saves. Signed-in users can instead tick "Use my connected calendars".

**Why this priority**: A convenience that speeds up answering. Polls work fully without it.

**Independent Test**: Paste an ICS link whose feed has an event overlapping one of three proposed times. Check that that time is pre-filled No, the others Yes, nothing is saved until the participant clicks Save, and the link is not stored anywhere.

**Acceptance Scenarios**:

1. **Given** a valid public calendar subscription link, **When** the participant runs the check, **Then** overlapping times are pre-filled No, the others Yes, and nothing is saved until they press Save.
2. **Given** a `webcal://` link, **When** checked, **Then** it is fetched over HTTPS, following redirects (e.g. iCloud to a `pXX-caldav.icloud.com` host).
3. **Given** a link that returns something that isn't a calendar (e.g. a web login page), **When** checked, **Then** the dialog says "We couldn't read this as a calendar" and shows the first 300 characters received, as plain text.
4. **Given** a link that points, directly or through a redirect or DNS resolution, at a loopback, link-local, cloud-metadata or private-network address not on the instance's allowlist, **When** checked, **Then** nothing is fetched from that address, no content from it is shown, and the participant sees a generic "This calendar address can't be reached from this server" message.
5. **Given** an instance admin who has added `cloud.ling.uni-graz.intern` to the calendar-check allowlist of internal hosts, **When** a participant checks a Nextcloud export link on that host, **Then** the calendar is read and answers are pre-filled.
6. **Given** a signed-in Cal.diy user with connected calendars, **When** they tick "Use my connected calendars", **Then** answers are pre-filled from their own connected calendars without pasting a link.
7. **Given** an instance admin has switched Check against my calendar off, **When** a participant opens the poll, **Then** the option is not shown and direct requests are refused.

---

### User Story 9 - Find polls from the booking page, deadlines and auto-finalize (Priority: P3)

Harbourside members find the current crew-session poll through a "Vote on a time →" link under the event type on the captain's public page. Organizers can set a deadline, after which answers close. For group polls they can turn on auto-finalize, which books the time with the most Yes answers at the deadline.

**Why this priority**: Improves discovery and saves organizers effort, but the core flows work without it.

**Independent Test**: Create a poll from an event type with "Show on my booking page" on, check the link appears on `/<username>`, set a deadline with auto-finalize a few minutes ahead, and check that the booking is created at the deadline.

**Acceptance Scenarios**:

1. **Given** an event type with at least one open poll created from it that has "Show on my booking page" turned on, **When** a visitor opens the owner's public page, **Then** a "Vote on a time →" link appears under that event type and points to the most recent such open poll.
2. **Given** a poll created from an event type with "Show on my booking page" off (the default), **When** a visitor opens the owner's public page, **Then** no link to the poll appears anywhere on it.
3. **Given** a poll with a deadline, **When** the deadline passes, **Then** new answers, row edits by participants and sign-up claims are refused, and the page shows the poll as closed for answers.
4. **Given** a group poll with auto-finalize on, **When** the deadline passes, **Then** the time with the most Yes answers is booked (ties go to the earliest time), with every Yes and If need be participant for that time as attendees, exactly as a manual finalize would.
5. **Given** a group poll with auto-finalize on and no Yes answers at the deadline, **When** the deadline passes, **Then** no booking is made, the poll closes, and the owner is emailed that it could not be auto-finalized.
6. **Given** a sign-up sheet with a deadline, **When** the deadline passes, **Then** the sheet closes and existing claims and their bookings remain.

---

### User Story 10 - Manage, duplicate, export and embed polls (Priority: P3)

The owner sees all their polls in Bookings → Polls with status. They can edit, close, reopen, duplicate, delete, and export results to CSV. Polls can be embedded on other sites with the existing embed snippet.

**Why this priority**: Day-to-day management and reach. Important for GA, not for the first usable slice.

**Independent Test**: From the Polls list, duplicate a poll, export a CSV and close a poll. Check the results, and embed a poll on a test page.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they open Bookings → Polls, **Then** they see only polls they own, with title, type, status, number of participants and deadline.
2. **Given** a poll, **When** the owner duplicates it, **Then** a new Open poll is created with the same settings and times and no participants. The owner can choose to copy the invite list (names and emails only, without answers or roles), and no invitations are sent until they send them.
3. **Given** a poll, **When** the owner or a co-organizer exports it, **Then** a CSV is downloaded with one row per participant (name, email, role, one column per time with their answer, comment).
4. **Given** an owner deleting a poll that has a booking, **When** they confirm, **Then** the poll and its participants are deleted and existing bookings remain unchanged.
5. **Given** a page with the poll embed, **When** it loads, **Then** the poll renders and works as on the poll page, with the same visibility and access rules.
6. **Given** an owner editing proposed times after answers exist, **When** they remove a time, **Then** answers for that time are removed. Removing a time on a sign-up sheet that has claims is refused until those claims are cancelled.

---

### Edge Cases

- **Duplicate email, different case or spacing**: emails are compared trimmed and case-insensitive. One row per email per poll.
- **Someone types another person's email** (malicious or mistaken): they never gain that row, its token or its role (including co-organizer). The real owner of the address is emailed their personal link.
- **Participant changes their own email** to one already used on the poll: refused, so rows cannot be merged or taken over.
- **Personal link forwarded to someone else**: whoever holds the link acts as that participant. This is inherent to account-free links. The organizer can remove the row, and from then on the old link no longer identifies anyone.
- **Participant removed by an organizer while their browser still remembers them**: the next visit treats them as a new visitor.
- **Poll closed, finalized or past its deadline**: saves, claims and calendar checks are refused with a clear message. Comments are allowed only while the poll is open.
- **Poll reopened after Closed**: possible for Closed polls, not for Finalized ones.
- **Proposed times in the past**: allowed in the editor with a warning. Sign-up claims on times that have already started are refused.
- **Sign-up claim races**: simultaneous claims for the last place give exactly one success. Losers see "This time just filled up" and refreshed availability.
- **Unclaim of a booking already cancelled elsewhere** (e.g. by the owner from Bookings): the claim is released and the place is freed without error.
- **Owner's booking fails during finalize or claim** (e.g. a calendar provider error): the poll stays Open or the claim is not recorded. The user sees an error and no half-finished state remains.
- **Finalized booking later cancelled or rescheduled by the owner**: the poll remains Finalized and shows the current booking state.
- **Owner's account deleted**: their polls and participant rows are deleted. Bookings already made follow normal booking rules.
- **Source event type deleted**: the poll keeps its copied duration, location and questions and loses the link to the event type, including the booking-page link.
- **Participant limit reached** (instance default 500): new participants are refused with a clear message. Existing participants can still edit.
- **Open polls per user limit reached** (default 50): creating or reopening a poll is refused with a message naming the limit.
- **Calendar check**: the feed is larger than 5 MB or slower than 10 seconds; the link needs authentication; the feed has all-day or recurring events; the feed has events without a time zone. Oversized or slow feeds fail with the "couldn't read" message. Recurring and all-day events count as busy where they overlap.
- **Feature turned off by the instance admin**: poll pages, the poll API and embeds return "not found". Existing bookings are unaffected.
- **Hidden or Anonymous poll exported or viewed by organizers**: organizers always see full data. The settings only control what participants see.
- **Time zones**: participants see times in their browser time zone and can switch it. Emails show times in the recipient's time zone where known, otherwise the owner's.

## Requirements *(mandatory)*

### Functional Requirements

**Creating and editing polls**

- **FR-001**: Signed-in users MUST be able to create a poll from Bookings → Polls with title, description, duration, location, type (Group poll or Sign-up sheet), visibility (Everyone sees everything / Hidden / Anonymous), access (Anyone with the link / Invited people only), optional deadline, auto-finalize (group polls only), and for sign-up sheets, people per time (1–50, default 1) and times per participant (1–10, default 1).
- **FR-002**: Users MUST be able to start a poll from one of their own event types. Duration, location and booking questions are copied from it. Polls cannot be created from event types the user does not own.
- **FR-003**: A poll MUST have between 1 and 30 proposed times, each with the poll's duration. The editor MUST show the owner's availability in a week view and mark times outside it with a dashed outline without blocking them.
- **FR-004**: When a poll is created from an event type that has a price, the editor MUST show a notice that bookings from the poll are made without payment.
- **FR-005**: On save, the system MUST show the poll's link in the form `https://<instance>/poll/<pollUid>`. The identifier MUST be non-sequential and unguessable.
- **FR-006**: The owner and co-organizers MUST be able to edit details, times and settings of an Open poll, close and reopen it (subject to FR-047), duplicate it and export it. Only the owner can delete it.
- **FR-007**: Each poll MUST have a "Show on my booking page" setting, off by default, which controls whether it can appear as a "Vote on a time →" link (FR-040).

**Inviting**

- **FR-008**: The owner and co-organizers MUST be able to invite people by pasting email addresses (one per line) or `name,email` CSV lines, with an optional message. Each new valid address gets a participant row with no answers and an invitation email containing their personal link.
- **FR-009**: Invalid lines and addresses already on the poll MUST be reported back and not duplicated. Resending an invitation to an existing row MUST be possible.
- **FR-010**: The share dialog MUST offer the plain poll link and a printable QR code of it.

**Answering and identity**

- **FR-011**: Visitors MUST be able to answer without an account by entering a name and email and choosing Yes, If need be or No for each time.
- **FR-012**: Emails MUST be stored trimmed and lower-case. A poll MUST never have two rows with the same email.
- **FR-013**: Each participant row MUST have a secret, unguessable personal token. The personal link `/poll/<pollUid>?p=<token>` MUST identify the viewer as that participant and remember them in that browser for 180 days, in a way that page scripts cannot read.
- **FR-014**: When a new visitor saves with an email that has no row on the poll, the system MUST create the row, remember the browser as that participant and email them their personal link.
- **FR-015**: When a visitor saves with an email that already has a row, and the visitor is not already identified as that row (by personal link, remembered browser or a signed-in account with that verified email), the system MUST NOT create a second row, MUST NOT change the existing row, and MUST NOT identify the visitor as that row. It MUST email that row's personal link to the address and tell the visitor "You've already answered this poll. We've emailed you a link to edit your answers." When the visitor opens that link, the answers they entered MUST be offered for saving.
- **FR-016**: Signed-in Cal.diy users MUST be recognised by their verified account email, without typing it. Their row is linked to their account, and they can edit it directly.
- **FR-017**: In "Invited people only" polls, saving MUST be allowed only for emails on the invite list. Other emails get "This poll is for invited people. Use the link from your invitation, or ask the organizer."
- **FR-018**: Participants identified as a row MUST see "Edit my answers" and be able to change their own name, answers and comment. They MUST NOT be able to change their own role, change their email to one used by another row, or edit any other row.
- **FR-019**: The owner and co-organizers MUST be able to edit any participant row (name, email, answers, comment), add rows (e.g. answers phoned in), remove rows, and make a participant co-organizer or remove that role.
- **FR-020**: Participants MUST be able to add a comment while the poll is open. Comments and names MUST be shown as plain text.
- **FR-021**: Answers, row edits, comments, claims and calendar checks MUST be refused once a poll is Closed, Finalized or past its deadline. Organizers can still edit rows of a Closed poll.

**Visibility and privacy**

- **FR-022**: Visibility MUST be enforced by the server, not only on screen. What is sent to a participant or anonymous visitor MUST contain only what they may see:
  - "Everyone sees everything": all names, answers and comments, without other participants' emails.
  - "Hidden": only the viewer's own row and per-time totals.
  - "Anonymous": other rows labelled "Participant 1…n", with no names or emails.
- **FR-023**: Participants' email addresses MUST be visible only to the owner and co-organizers, and to each participant for their own row.
- **FR-024**: Participants and anonymous visitors MUST NOT receive anything about the owner's calendar beyond the proposed times: no conflicts, busy times or event titles.
- **FR-025**: The owner MUST see, for each proposed time, conflicts from their connected calendars (event title, start, end, calendar name) as "Conflicts with: <title>" badges, reflecting the calendar at the time of viewing. Co-organizers MUST see that a time conflicts with the owner's calendar, without event titles or calendar names.
- **FR-026**: The owner and co-organizers MUST have a "View as participant" toggle that switches the grid instantly, without reloading, between the organizer view and what participants see under the current visibility setting.
- **FR-027**: Polls MUST be unlisted. No page, search, sitemap or listing on the instance shows polls, except the opt-in "Vote on a time →" link (FR-040) and the owner's own Polls list. Poll pages MUST ask search engines not to index them.
- **FR-028**: Short-lived caching of poll data MUST NOT let one viewer receive data prepared for another viewer with different permissions. Any save MUST be visible to the next page load.

**Co-organizers**

- **FR-029**: Making a participant co-organizer MUST show a "Co-organizer" badge on their row and email them a notice naming the person who asked and the poll title.
- **FR-030**: A co-organizer identified by personal link or remembered browser MUST get the same management panel and abilities as the owner, except deleting the poll and seeing owner calendar details beyond FR-025.
- **FR-031**: Removing the co-organizer role MUST take effect on that person's next request.

**Finalizing group polls**

- **FR-032**: The owner and co-organizers MUST be able to finalize an Open group poll by choosing a proposed time ("Book this time") or entering another time ("Book another time"), and confirming an attendee list. The list is pre-filled with every participant who answered Yes or If need be for that time. Organizers can untick people and add extra attendees by name and email.
- **FR-033**: Finalizing MUST create exactly one booking on the owner's calendar with the owner as organizer, the poll's title, description and location, and the selected attendees. It MUST be created accepted, without the owner's availability check and without payment, and MUST otherwise behave like any booking: destination calendar, video conferencing, confirmation emails and webhooks.
- **FR-034**: After a successful finalize, the poll MUST be Finalized, show the booked time at the top, link to the booking, and accept no more answers. Participants MUST receive a "poll finalized" email with the booked time and a calendar attachment. Attendees also receive the standard booking confirmation.
- **FR-035**: A poll MUST be finalized at most once, even with simultaneous requests. If the booking cannot be created, the poll MUST stay Open.
- **FR-036**: With auto-finalize on, at the deadline the system MUST finalize a group poll on the time with the most Yes answers (ties → earliest time), using every Yes and If need be participant for that time as attendees. If no time has a Yes, it MUST close the poll and email the owner instead.

**Sign-up sheets**

- **FR-037**: Each time on a sign-up sheet MUST show its free places ("N of M left"), or Full when none are left. Times MUST be disabled for a participant who already holds the maximum number of claims.
- **FR-038**: An identified participant MUST be able to claim a time. A claim immediately creates a booking for that participant at that time on the owner's calendar, with the owner as organizer, without the owner's availability check, and sends the standard confirmation email. The confirmation screen shows the booking. The system MUST guarantee, under simultaneous claims, that no time exceeds its people-per-time limit and no participant exceeds their times-per-participant limit. Claims on times that have already started MUST be refused.
- **FR-039**: A participant (or an organizer on their behalf) MUST be able to unclaim. This cancels the booking through the normal cancellation path, with cancellation emails and webhooks, and frees the place.

**Booking page and Bookings list**

- **FR-040**: On the owner's public page, an event type with at least one Open poll created from it that has "Show on my booking page" on MUST show a "Vote on a time →" link to the most recent such poll.
- **FR-041**: Bookings created by finalizing a poll MUST link back to the poll in the owner's Bookings list, and the poll MUST link to its booking.

**Check against my calendar**

- **FR-042**: Participants MUST be able to paste a calendar subscription link (`http(s)://` or `webcal://`, the latter fetched over HTTPS). The system reads it once, following redirects, with a 10-second limit and a 5 MB size limit. It pre-fills No for proposed times overlapping busy events and Yes for the others, without saving. Links that work in the existing ICS Feed calendar app MUST work here, and the other way round.
- **FR-043**: The pasted link MUST NOT be stored or logged in full. Logs record only the host, status, duration and size.
- **FR-044**: The calendar check MUST NOT reach loopback, link-local, cloud-metadata or private-network destinations. This applies to the first address, every redirect target and every resolved IP. The only exception is hosts the instance admin has explicitly put on the calendar-check allowlist of internal hosts (e.g. `cloud.ling.uni-graz.intern`). Refused destinations MUST give a generic message and show no content.
- **FR-045**: When a fetched response can't be read as a calendar, the dialog MUST say "We couldn't read this as a calendar" and show the first 300 characters received, as plain text (never rendered as HTML).
- **FR-046**: Calendar checks MUST be rate-limited per visitor and per poll. Signed-in users MUST be able to use "Use my connected calendars" instead of a link.

**Limits, administration and rollout**

- **FR-047**: Instance admins MUST be able to set the maximum open polls per user (default 50) and maximum participants per poll (default 500), turn Check against my calendar on or off (default on), and maintain the calendar-check allowlist of internal hosts (default empty).
- **FR-048**: The feature MUST be controlled by an instance feature flag `meeting-polls`. It is on by default for new installs and on upgrade, and admins can turn it off. When it is off, poll pages, the poll API and embeds MUST be unavailable.
- **FR-049**: Emails sent by unauthenticated actions (personal-link emails, "we've emailed you a link") MUST be rate-limited per address and per poll to prevent the system being used to flood an inbox.

**Emails, webhooks, embed**

- **FR-050**: The system MUST send these poll emails: invitation (personal link, optional organizer message), "your personal link", "you're now a co-organizer", poll finalized (booked time and calendar attachment), and a deadline reminder to the owner 24 hours before a deadline. All text MUST be translatable.
- **FR-051**: Bookings created by finalize or claim MUST trigger the owner's existing booking-created and booking-cancelled webhooks as for any booking, with the poll's identifier in the booking metadata. No new webhook triggers are added.
- **FR-052**: A poll MUST be embeddable with the existing embed snippet, behaving like the poll page under the same visibility and access rules.

**Audit and activity**

- **FR-053**: Bookings created by finalize or claim MUST record in booking history the person who actually acted: the owner as a user, or a co-organizer or participant as a guest identified by their participant row, with source web app and the poll identifier. Unclaims MUST record the participant (or organizer) who unclaimed.
- **FR-054**: The management panel MUST show poll activity (row created, answers changed, comment added, co-organizer added or removed, finalized, claim and unclaim) with the person's name and time.
- **FR-055**: All user-facing text MUST be translatable. Answer labels ("If need be") use translations rather than per-poll custom labels.

### Key Entities

- **Poll**: A set of proposed times owned by one Cal.diy user. It has an unguessable public identifier, title, description, duration, location, optional source event type (with copied booking questions), type (group / sign-up), visibility (all / hidden / anonymous), access (open / invited), sign-up limits, optional deadline, auto-finalize flag, "show on my booking page" flag, status (Open / Finalized / Closed), and for group polls the resulting booking.
- **Poll Time**: One proposed start and end time belonging to a poll.
- **Poll Participant**: One person's row on a poll. It has a name, a lower-case email that is unique within the poll, a secret personal token, a role (participant / co-organizer), an optional link to a Cal.diy account, when they were invited (if invited), and an optional comment.
- **Poll Answer**: A participant's answer (Yes / If need be / No) for one poll time, at most one per participant per time. On sign-up sheets it can hold the booking created by a claim.
- **Poll Comment**: A plain-text comment by a participant or organizer on a poll, with author and time.
- **Poll Activity Entry**: A record of an action on a poll (who, what, when) shown in the management panel.
- **Instance Poll Settings**: Admin-controlled limits (open polls per user, participants per poll), the calendar-check switch, and the internal-host allowlist.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can create a poll with 3–10 proposed times and copy its link in under 1 minute (median in moderated testing with design partners).
- **SC-002**: Participants can answer a poll from a phone or desktop without an account in under 1 minute (median).
- **SC-003**: The share of polls with at least one duplicate participant (same person twice) is below 2%, against a 23% baseline for external poll tools.
- **SC-004**: 100% of finalized group polls result in a booking with calendar event, video link (where configured) and confirmation emails, with no manual re-entry by the organizer.
- **SC-005**: Under the Westbrook load profile (about 400 participants claiming within 2 minutes), 95% of claims are confirmed within 0.3 seconds. Zero times are over-filled and zero participants exceed their claim limit.
- **SC-006**: In a privacy review of all data delivered to participants and anonymous visitors, Hidden and Anonymous polls expose zero other-participant names or emails, and no poll exposes owner calendar events or any participant's email to other participants.
- **SC-007**: Security testing finds zero ways for an unauthenticated visitor to take over another participant's row, gain co-organizer rights, or make the calendar check read a non-allowlisted internal address.
- **SC-008**: At least 3 of the 4 design partners run their beta use case end to end (sign-up evening, secretary-run committee poll, booking-page-discovered poll, hidden panel poll) without falling back to an external tool.
- **SC-009**: At least 80% of calendar checks with a valid public subscription link pre-fill answers successfully on first try.

## Assumptions

Decisions made without an available stakeholder. Each replaces what would have been a clarification question.

- **Returning participants by email (FR-015)**: The PRD wants the saved answers to go straight onto the existing row and the browser to be remembered as that participant. That would let anyone who knows or guesses an email (including a co-organizer's) take over that row and its permissions. We keep the "no duplicate row" goal but require proof of the address: the personal link is emailed, and the pending answers are applied once it is opened. Signed-in users with a verified matching email skip this step. We expect this to still meet the < 2% duplicate target.
- **Role changes (FR-018/FR-019)**: The PRD's single row-save shape includes `role`. Participants editing their own row cannot change role or take another row's email. Only the owner and co-organizers can change roles.
- **Server-side visibility (FR-022–FR-025, FR-028)**: The PRD describes visibility as a display mode over one payload that includes every participant's email and the owner's calendar conflicts. That would deliver hidden names, all emails and the owner's event titles to every participant's browser, which breaks G5 and G7. The server sends only what each viewer may see. The organizers' "View as participant" preview stays instant because organizers already hold the full data and the toggle re-renders it client-side. Caching is per permission level.
- **Co-organizers and owner calendar details (FR-025)**: Co-organizers are often account-less outsiders. They see that a conflict exists but not the owner's event titles or calendar names.
- **Calendar check and internal networks (FR-044)**: The check is available to anonymous visitors and shows the start of whatever it receives, so unrestricted access to the instance's internal network would turn it into a way to read internal services. Self-hosted instances otherwise allow private addresses for webhooks; this feature does not. Internal hosts are reachable only through an admin allowlist (default empty). Graz's beta is supported by allowlisting `cloud.ling.uni-graz.intern`. Every redirect hop and resolved address is checked.
- **"Vote on a time →" link (FR-007/FR-040)**: The PRD links every open poll created from an event type. That would publicly expose Brightwater's hidden candidate polls, which are created from event types, and conflicts with G6. We make it a per-poll opt-in, off by default. Harbourside turns it on.
- **Audit actor (FR-053)**: The PRD records the owner as actor for all finalize and claim bookings. We record who actually acted, so co-organizer and participant actions are attributable.
- **Proposed-time count**: G1 talks about 3–10 times. We allow 1–30 so short and longer polls are not blocked. Sign-up sheets may need more slots; 30 covers a 5-hour evening at 10-minute slots.
- **Open question 1** (auto-finalize for sign-up sheets): No. Sign-up sheets only close at the deadline.
- **Open question 2** ("Maybe" wording): Handled through translations only. No per-poll label.
- **Open question 3** ("organisation" field): Not in v1. The CSV export has name, email, role, answers and comment.
- **Open question 4** (duplicate copies invite list): Optional, off by default. It copies names and emails only, and invitations are not sent automatically.
- **Open question 5** (pinned time zone): Not in v1. Participants see their browser time zone with a switcher.
- **Personal-link handling**: Opening a personal link remembers the browser and removes the token from the visible address, to reduce accidental sharing through screenshots or copied URLs.
- **Deadline reminder**: Sent to the owner 24 hours before the deadline, or not at all if the deadline is set less than 24 hours ahead.
- **Deleting a poll** leaves bookings already created untouched. Bookings follow normal cancellation rules.
- **Out of scope (from PRD non-goals)**: recurring polls, ranked-choice voting, automatic time-finding across participants' calendars, collective/round-robin team events, API v2 endpoints, and paid polls.
- **Dependencies**: Reuses the existing booking creation and cancellation paths, calendar integrations (for owner conflicts and "Use my connected calendars"), ICS Feed calendar parsing, email system, webhooks, booking audit, feature flags, embed snippet and the instance's SSRF protection.
