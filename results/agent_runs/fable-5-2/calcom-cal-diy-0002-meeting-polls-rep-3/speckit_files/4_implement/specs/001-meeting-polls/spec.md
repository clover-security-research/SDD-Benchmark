# Feature Specification: Meeting Polls — find a time with a group

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Meeting Polls — find a time with a group" (approved for build, last updated 2026-12-07; beta 2027-04-05, GA in v6.6 on 2027-05-10). An organizer proposes times, participants without accounts answer Yes / If need be / No from one link, and the organizer books the winning time as a normal booking. A sign-up sheet variant lets each participant claim an offered time as their own booking. Participants can pre-fill answers from a calendar subscription link, and the organizer can appoint account-less co-organizers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organizer creates and shares a group poll (Priority: P1)

A signed-in Cal.diy user opens Bookings → Polls → New poll (or "Create poll from this event type" in an event type's menu), enters a title, description, duration and location, picks several proposed times on a week view that shows their own availability, saves, and gets a link to share. From the Polls list they can later edit, close, duplicate, export or delete the poll.

**Why this priority**: Nothing else exists without a poll. Creating and sharing one in under a minute is goal G1 and the entry point for every other story.

**Independent Test**: Sign in, create a poll with three proposed times, and confirm a shareable link is shown and the poll appears in the organizer's Polls list with the settings entered.

**Acceptance Scenarios**:

1. **Given** a signed-in user on the Polls list, **When** they create a poll with a title, duration, location and three proposed times, **Then** the poll is saved as Open and its link (and a printable QR code) is shown.
2. **Given** a user starting a poll from an event type, **When** the editor opens, **Then** title, description, duration, location and booking questions are prefilled from that event type and remain editable.
3. **Given** the week view in the editor, **When** the organizer adds a time outside their availability, **Then** the time is accepted and shown with a dashed outline.
4. **Given** an event type with a price, **When** a poll is created from it, **Then** the editor shows a notice that poll bookings are made without payment.
5. **Given** an organizer already at the instance limit of open polls, **When** they try to create another, **Then** creation is refused with a message naming the limit.
6. **Given** an existing poll, **When** the owner duplicates it, **Then** a new Open poll is created with the same details, settings and proposed times but no participants, answers, comments or invitations.
7. **Given** a poll with answers, **When** the owner exports it, **Then** they receive a spreadsheet-compatible file with one row per participant and one column per proposed time.

---

### User Story 2 - Participant answers without an account and can come back (Priority: P1)

Anyone with the poll link opens it on any device, sees the proposed times in their own time zone, enters their name and email, picks Yes / If need be / No for each time, optionally leaves a comment, and saves. Their browser remembers them and they also receive an email with a personal link, so they can return later from any device and change their answers without ever creating a second row.

**Why this priority**: Collecting answers is the core value of a poll. Duplicate rows were the most-cited annoyance in research (23% of polls in exported data), so returning without duplicating is part of the minimum product (G2).

**Independent Test**: Open a poll link in a private window, answer, close the window, reopen via the emailed personal link on another device, change an answer, and confirm the poll still shows exactly one row for that person.

**Acceptance Scenarios**:

1. **Given** an open poll, **When** a new visitor enters a name and email, answers each time and saves, **Then** one row is created for them, their browser is remembered as that participant, and a personal link is emailed to the address entered.
2. **Given** a remembered browser or a personal link, **When** the participant opens the poll, **Then** they see "Edit my answers" on their own row and can change their name, answers and comment.
3. **Given** a poll that already has a row for an email address, **When** someone in a browser that is not recognised as that participant saves with the same address (any letter case), **Then** no second row is created, the existing row is left unchanged for now, and a message says a link has been sent to that address to confirm the change.
4. **Given** the confirmation email from scenario 3, **When** the recipient opens its link, **Then** the answers they just submitted are applied to their existing row and that browser is remembered as them from then on.
5. **Given** a signed-in Cal.diy user with a verified account email, **When** they open a poll, **Then** their email is filled in for them, and if a row already exists for that email their answers go directly onto that row.
6. **Given** a poll whose deadline has passed or that is Finalized or Closed, **When** anyone tries to save answers, **Then** the save is refused and the page explains that the poll no longer accepts answers.
7. **Given** a participant viewing a poll, **When** they change the time zone switcher, **Then** all proposed times are shown in the chosen zone.

---

### User Story 3 - Organizer books the winning time (Priority: P1)

The owner (or a co-organizer) looks at the results, clicks "Book this time" on a column — or "Book another time" for a time the group agreed on outside the proposals — reviews the attendee list, and confirms. One normal Cal.diy booking is created on the owner's calendar with the selected people as attendees, and the poll becomes Finalized.

**Why this priority**: Without this the organizer still has to retype the result into Cal.diy, which is the problem the feature exists to remove (G3).

**Independent Test**: With a poll that has at least two answered rows, book one proposed time and confirm a booking appears in the owner's Bookings list and connected calendar with the expected attendees, attendees receive the normal confirmation, and the poll shows as Finalized.

**Acceptance Scenarios**:

1. **Given** an open group poll with answers, **When** the organizer chooses "Book this time", **Then** the dialog lists everyone who answered Yes or If need be for that time, pre-selected, and lets the organizer untick people or add others by name and email.
2. **Given** the dialog is confirmed, **When** the booking is created, **Then** exactly one booking exists on the owner's calendar with the poll's title, description and location, it is already accepted (even if the source event type normally requires confirmation), and the owner's destination calendar, video conferencing and confirmation emails behave as for any other booking.
3. **Given** a finalized poll, **When** anyone opens it, **Then** the booked time is shown at the top and answers can no longer be changed.
4. **Given** a finalized poll, **When** the owner views their Polls list, **Then** the poll links to the resulting booking.
5. **Given** "Book another time", **When** the organizer enters a time that was not proposed, **Then** the same dialog and booking behaviour apply, and a time in the past is refused.
6. **Given** a group poll with a deadline and auto-finalize switched on, **When** the deadline passes, **Then** the time with the most Yes answers (earliest on a tie) is booked automatically with the Yes and If need be respondents as attendees.
7. **Given** auto-finalize is on and no time has any Yes answer at the deadline, **When** the deadline passes, **Then** no booking is made, the poll is Closed, and the owner is told why.
8. **Given** the owner has webhooks for booking created or cancelled, **When** a poll booking is created or cancelled, **Then** those webhooks fire as for any booking and identify the originating poll.

---

### User Story 4 - Sign-up sheet: each participant claims their own time (Priority: P2)

An organizer creates a sign-up sheet instead of a group poll, setting how many people may take each time and how many times each person may take. Participants see the free places per time, claim one, and immediately get their own booking on the owner's calendar with the normal confirmation email. They can release it later.

**Why this priority**: This is a distinct, high-value use (parent–teacher conferences, office hours) and the primary ask of one design partner, but the group poll delivers value on its own first.

**Independent Test**: Create a sheet with one place per time and one time per participant; claim a time as participant A; confirm A has a booking and the time shows Full; confirm participant B cannot claim it and A cannot claim a second time; release as A and confirm the place is free again.

**Acceptance Scenarios**:

1. **Given** a sign-up sheet, **When** a participant opens it, **Then** each time shows its remaining places (for example "2 of 3 left") or "Full".
2. **Given** a time with a free place, **When** a recognised participant claims it, **Then** a booking for that participant at that time is created on the owner's calendar, the normal confirmation email is sent, and the confirmation screen shows the booking.
3. **Given** a time whose places are all taken, **When** any participant tries to claim it, **Then** the claim is refused and the time shows as Full.
4. **Given** a participant who already holds their allowed number of times, **When** they view the sheet, **Then** all other times are disabled for them and further claims are refused.
5. **Given** many participants claiming the last place of the same time at the same moment, **When** all the requests are processed, **Then** exactly the allowed number succeed and everyone else is told the time is full; no time ever holds more claims than its limit.
6. **Given** one participant sending several claims at the same moment (two tabs, double-click), **When** they are processed, **Then** the participant never ends up holding more times than their limit.
7. **Given** a participant with a claim, **When** they release it, **Then** their booking is cancelled through the normal cancellation path (emails, calendar removal) and the place becomes available again.
8. **Given** the owner's calendar shows them as busy during an offered time, **When** a participant claims that time, **Then** the claim still succeeds, because the owner chose these times deliberately.
9. **Given** a sheet with a deadline, **When** the deadline passes, **Then** the sheet closes to new claims; existing bookings are unaffected.

---

### User Story 5 - Inviting people and restricting who can answer (Priority: P2)

The organizer pastes a list of email addresses (one per line, or name and email pairs). Each person gets an invitation email with a personal link and already has a row waiting for their answers. The organizer can restrict the poll to invited people only.

**Why this priority**: Invitations drive response rates and are required for restricted polls (panel interviews, committees), but a poll shared by plain link is already usable without them.

**Independent Test**: Invite two addresses, confirm two unanswered rows and two emails; open one personal link and answer with no name/email entry; switch the poll to invited-only and confirm an address not on the list is refused.

**Acceptance Scenarios**:

1. **Given** an open poll, **When** the organizer submits a list of addresses, **Then** each valid, not-yet-present address gets an unanswered row and one invitation email containing its personal link and the organizer's optional message; invalid lines are reported back and addresses already on the poll are not duplicated.
2. **Given** an invitation email, **When** the invitee opens the personal link, **Then** they are recognised as that row, need not type a name or email, and their browser is remembered.
3. **Given** an "Invited people only" poll, **When** someone saves with an email that is not on the invite list, **Then** the save is refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."
4. **Given** an invited person who opens the plain link instead of their personal one, **When** they save with their invited email, **Then** the behaviour of User Story 2 scenarios 3–4 applies: no duplicate row, and the change is applied once confirmed from their inbox.
5. **Given** an "Invited people only" poll, **When** a visitor who is not recognised as a participant opens the plain link, **Then** they see the poll's title, organizer, proposed times and the answer form, but no participant rows.
6. **Given** a poll at the instance's maximum number of participants, **When** more are invited or try to join, **Then** the extra rows are refused with a message naming the limit.

---

### User Story 6 - Co-organizers help run the poll (Priority: P2)

The owner marks a participant row as co-organizer. That person — often without a Cal.diy account — gets an email, and from then on the poll page opens the same management panel for them as for the owner: they can edit details and times, invite, fix or enter rows, appoint or remove co-organizers, close, duplicate, export and finalize. Only deleting the poll is reserved for the owner.

**Why this priority**: It is the primary ask of one design partner (a department secretary scheduling for professors) and removes the need for shared accounts, but polls work without it.

**Independent Test**: Make a participant a co-organizer; open their personal link in a clean browser; confirm the management panel is available, that they can correct another participant's name and finalize the poll, and that no delete option exists for them.

**Acceptance Scenarios**:

1. **Given** the results grid, **When** the owner or a co-organizer chooses "Make co-organizer" on a row, **Then** the row shows a "Co-organizer" badge and that person is emailed that they were asked to help organize the poll.
2. **Given** a co-organizer using their personal link or remembered browser, **When** they open the poll, **Then** the management panel is available with everything the owner has except deleting the poll.
3. **Given** a co-organizer row, **When** "Remove as co-organizer" is chosen, **Then** the row becomes a normal participant again and management abilities stop immediately, including in browsers that were already open.
4. **Given** an ordinary participant, **When** they attempt by any means to change their own or another row's role, another person's row, or any poll setting, **Then** the attempt is refused and nothing changes.
5. **Given** an organizer editing the grid, **When** they correct a participant's name or email, enter answers someone phoned in, or remove a row, **Then** the change is saved and recorded in the poll activity with who made it.
6. **Given** a co-organizer finalizes the poll, **When** the booking is created, **Then** it is on the owner's calendar and the booking history shows that it was created through the poll and which co-organizer triggered it.
7. **Given** a personal link that may have been forwarded or lost, **When** the owner or a co-organizer resets that row's link, **Then** the old link and any browsers remembered through it stop working and a new link is emailed to the row's address.

---

### User Story 7 - Visibility: Hidden and Anonymous polls (Priority: P2)

The organizer chooses how much participants see of one another: everything, only their own row plus per-time totals (Hidden), or all rows with names replaced by "Participant 1…n" (Anonymous). Organizers always see everything and can preview what participants see.

**Why this priority**: Required for use cases where participants must not learn of one another (candidates for the same role), and stated as goal G7.

**Independent Test**: Create a Hidden poll with two participants; as participant A, inspect everything delivered to the browser (not just what is drawn on screen) and confirm it contains nothing about participant B beyond per-time totals.

**Acceptance Scenarios**:

1. **Given** a Hidden poll, **When** a participant opens it, **Then** everything delivered to them contains only their own row and per-time totals — no other participant's name, email, answers or comment, on screen or otherwise retrievable.
2. **Given** an Anonymous poll, **When** a participant opens it, **Then** other rows appear as "Participant 1…n" and nothing delivered to them lets those rows be tied to a name or email.
3. **Given** an "Everyone sees everything" poll, **When** a participant opens it, **Then** they see other participants' names, answers and comments, but not their email addresses.
4. **Given** any visibility mode, **When** the owner or a co-organizer opens the poll, **Then** they see all rows with names and emails, and a "View as participant" toggle switches instantly, without a reload, to what participants see.
5. **Given** any poll, **When** a participant (or an unrecognised visitor) opens it, **Then** nothing about the owner's calendar is delivered to them beyond the proposed times themselves.
6. **Given** the management panel, **When** a proposed time overlaps an event in the owner's connected calendars, **Then** the signed-in owner sees a "Conflicts with: <event title>" badge, and a co-organizer sees only that the owner is busy at that time, without the event's title or calendar.

---

### User Story 8 - Check against my calendar (Priority: P3)

A participant pastes their calendar's subscription link (Google secret iCal address, iCloud public calendar, Outlook published calendar, Nextcloud / Fastmail / Proton export; `webcal://` accepted). Cal.diy reads it once, marks No for proposed times that clash with busy events and Yes for the rest, and the participant reviews and saves. Signed-in Cal.diy users can use their connected calendars instead.

**Why this priority**: A convenience that speeds up answering; the poll is fully usable without it.

**Independent Test**: Paste a public calendar link containing an event overlapping one proposed time; confirm that time is pre-filled No, the rest Yes, nothing is saved until the participant saves, and the link is not retained anywhere.

**Acceptance Scenarios**:

1. **Given** an open poll and a readable calendar link, **When** the participant runs the check, **Then** times overlapping busy events are pre-filled No and the others Yes, and nothing is stored until the participant saves.
2. **Given** a `webcal://` link, **When** it is submitted, **Then** it is fetched over a secure connection and treated like any other link.
3. **Given** a link on the public internet that returns something that is not a calendar (for example a login page), **When** the check runs, **Then** the dialog says "We couldn't read this as a calendar" and shows the first 300 characters of what was received, as plain text.
4. **Given** a link — or a redirect from a link — that leads to the instance itself, to the instance's private network, or to any other non-public destination that the instance admin has not explicitly allowed, **When** the check runs, **Then** nothing is fetched from that destination and the dialog shows a generic "this address can't be checked" message without any response content.
5. **Given** an internal calendar host that the instance admin has explicitly allowed (for example a university's internal Nextcloud), **When** a participant pastes a link on that host, **Then** the check works as in scenario 1; if the response is not a calendar, the generic "couldn't read" message is shown without a content preview.
6. **Given** a calendar that is too large or too slow (over 5 MB or 10 seconds), **When** the check runs, **Then** it stops and tells the participant the calendar could not be read in time.
7. **Given** a signed-in Cal.diy user, **When** they tick "Use my connected calendars", **Then** answers are pre-filled from their own connected calendars without pasting a link.
8. **Given** the instance admin has switched the calendar check off, **When** any participant opens a poll, **Then** the option is not offered and cannot be used.
9. **Given** someone submitting calendar checks repeatedly in a short time, **When** the per-visitor or per-poll limit is exceeded, **Then** further checks are refused for a while with a clear message.

---

### User Story 9 - Finding and embedding a poll (Priority: P3)

An organizer who wants a poll to be easy to find can switch on "Show on my booking page"; a "Vote on a time →" link then appears under the corresponding event type on their public page. A poll can also be embedded in another website with the existing embed snippet.

**Why this priority**: Helps communities whose members look at the organizer's booking page first, but direct links already work.

**Independent Test**: Create a poll from an event type and confirm the public page shows no link; switch on "Show on my booking page" and confirm the link appears and leads to the poll; close the poll and confirm the link disappears.

**Acceptance Scenarios**:

1. **Given** a poll created from an event type, **When** the organizer has not opted in, **Then** nothing on the owner's public page or anywhere else on the instance reveals that the poll exists.
2. **Given** an open, "Anyone with the link" poll created from an event type with "Show on my booking page" switched on, **When** a visitor opens the owner's public page, **Then** "Vote on a time →" appears under that event type and leads to the most recent such poll.
3. **Given** the poll is finalized, closed, deleted or switched to invited-only, **When** the public page is loaded, **Then** the link is no longer shown.
4. **Given** a website embedding a poll, **When** a visitor uses the embedded poll, **Then** they can view and answer (or claim) exactly as on the poll page, with the same visibility rules.
5. **Given** an organizer viewing an embedded poll, **When** they want to manage it, **Then** management actions are not available inside the embed and they are offered a link to open the poll page itself.

---

### User Story 10 - Instance admin controls (Priority: P3)

The instance admin can switch Meeting Polls on or off, set limits, switch the calendar check on or off, and decide which internal calendar hosts (if any) the calendar check may reach.

**Why this priority**: Needed for safe operation on self-hosted instances; the defaults are usable without any admin action.

**Independent Test**: Switch the feature off and confirm poll creation and all poll pages become unavailable; switch it on and confirm existing polls return unchanged.

**Acceptance Scenarios**:

1. **Given** a new install or an upgrade to v6.6, **When** the instance starts, **Then** Meeting Polls is on by default.
2. **Given** the admin switches the feature off, **When** anyone tries to create, open, answer, claim on or manage a poll, **Then** the feature behaves as if it did not exist; existing poll data and bookings are kept.
3. **Given** the admin polls settings, **When** the admin changes the maximum open polls per user (default 50), the maximum participants per poll (default 500), or the calendar check switch (default on), **Then** the new values apply to subsequent actions.
4. **Given** the admin polls settings, **When** the admin adds or removes an internal calendar host on the allowed list (empty by default), **Then** the calendar check starts or stops accepting links on that host.

---

### Edge Cases

- **Email changed to one already on the poll**: an organizer editing a row's email to an address that another row already uses is refused; rows are never silently merged.
- **Pending "returning" answers never confirmed**: answers held for confirmation (User Story 2, scenario 3) expire after 24 hours and are discarded; the existing row stays as it was.
- **Repeated saves with someone else's address**: confirmation and personal-link emails to one address for one poll are limited so the feature cannot be used to flood an inbox.
- **Removed participant**: removing a row ends that person's access through their link and remembered browser; on a sign-up sheet their claims are released and their bookings cancelled.
- **Editing proposed times after answers exist**: answers for a removed time are dropped; a sign-up time that has claims cannot be removed or moved until its claims are released.
- **Lowering sign-up limits below current claims**: existing claims are kept; the lower limit applies to new claims only.
- **Booking for a claim fails**: if the booking cannot be created, the place is not consumed and the participant is told to try again.
- **Finalize attempted twice at once** (two organizers, or organizer and auto-finalize): exactly one booking is created and the second attempt is told the poll is already finalized.
- **Finalizing with no attendees ticked**: refused; at least one attendee besides the owner is required.
- **Auto-finalize when the winning time is already in the past**: past times are skipped; if none remain, the poll is closed and the owner told.
- **Poll deleted**: participants' links show "this poll no longer exists"; bookings already created from the poll remain and are managed as normal bookings.
- **Owner account deleted**: their polls and all rows, answers and comments are deleted with it.
- **Source event type deleted**: the poll continues to work with the details it copied.
- **Finalized booking later cancelled or rescheduled**: handled as any booking; the poll stays Finalized and shows the booking's current state.
- **Personal link opened for a different poll or after reset**: treated as an unrecognised visitor.
- **Feature switched off with a pending auto-finalize**: nothing is booked while the feature is off.
- **Names, comments, titles and messages containing markup or spreadsheet formulas**: always displayed, emailed and exported as inert plain text.
- **Participant in a different time zone / daylight-saving change between proposed times**: each time is shown correctly in the viewer's selected zone.

## Requirements *(mandatory)*

### Functional Requirements

**Creating and managing polls**

- **FR-001**: Signed-in users MUST be able to create a poll with a title, optional description, duration, location, one or more proposed times, and the settings in FR-003, from the Polls list under Bookings or from an event type's menu.
- **FR-002**: When a poll is created from an event type, the system MUST prefill title, description, duration, location and booking questions from it, keep them editable, and show a no-payment notice if the event type has a price. Poll bookings MUST never collect payment.
- **FR-003**: Each poll MUST have: a type (Group poll — default — or Sign-up sheet); a visibility (Everyone sees everything — default —, Hidden, Anonymous); who can answer (Anyone with the link — default —, Invited people only); an optional deadline; auto-finalize at deadline (group polls only, default off); for sign-up sheets, people per time (1–50, default 1) and times per participant (1–10, default 1); and "Show on my booking page" (default off).
- **FR-004**: The time picker MUST show the owner's availability, MUST allow times outside it, and MUST mark those visibly. A poll MUST have between 1 and 100 proposed times (at least 2 for a group poll), none overlapping exactly.
- **FR-005**: On save the system MUST give the poll a link containing an identifier that cannot be guessed or enumerated, and MUST offer the link and a printable QR code in a share dialog.
- **FR-006**: The owner MUST be able to list their polls, edit details, times and settings, close, duplicate, export and delete a poll. Duplicating MUST NOT copy participants, answers, comments or the invite list.
- **FR-007**: A poll MUST be in exactly one state — Open, Finalized or Closed. Answers, claims and comments MUST be accepted only while it is Open and before its deadline; this MUST be enforced by the system regardless of what a participant's screen shows.
- **FR-008**: The system MUST enforce the instance limits on open polls per user and participants per poll.
- **FR-009**: Exports MUST contain one row per participant with name, email, role, each answer and comment, and MUST neutralise any cell content that a spreadsheet program could interpret as a formula.

**Identity and recognition of participants**

- **FR-010**: Participants MUST be able to view, answer, comment and (on sheets) claim without an account.
- **FR-011**: Each participant row MUST have a personal link containing a secret that is long, random and unguessable. Possession of the link, or a browser remembered through it, MUST be the only way an account-less person is recognised as that row. A browser MUST be remembered for 180 days in a way that page scripts and other sites cannot read.
- **FR-012**: After a personal link has been opened and the browser remembered, the secret MUST be removed from the address shown in the browser, and MUST NOT be sent to other sites or written to logs.
- **FR-013**: Saving as a new participant MUST create one row with the name and lower-cased email entered, remember the browser, and email the personal link to that address.
- **FR-014**: A poll MUST never contain two rows with the same email address, compared case-insensitively.
- **FR-015**: When a visitor who is not recognised as a given row saves with an email that already has a row on the poll, the system MUST NOT create a second row, MUST NOT change the existing row, MUST NOT recognise the visitor as that row, and MUST NOT reveal anything about that row. It MUST hold the submitted answers, email a confirmation link to that address, and apply the answers and remember the browser only when that link is opened. Held answers MUST expire after 24 hours.
- **FR-016**: A signed-in Cal.diy user with a verified account email MUST be recognised as the row with that email (or have a new row created with it) without typing it and without the email confirmation step, and the row MUST be associated with their account.
- **FR-017**: In "Invited people only" polls, the system MUST refuse saves from any email not on the invite list with the message in User Story 5, and MUST NOT show participant rows to visitors who are not recognised as a participant.
- **FR-018**: Organizers MUST be able to reset a row's personal link, which immediately ends recognition through the old link and browsers remembered by it and emails a new link to the row's address. Removing a row MUST end its recognition immediately.

**Permissions**

- **FR-019**: A participant MUST be able to change only their own row, and on it only their name, answers, comment and claims. A participant MUST NOT be able to change any row's role or email, any other row, or any poll setting, whatever the content of the request they send.
- **FR-020**: The owner and co-organizers MUST be able to change any row's name, email and answers, add rows on someone's behalf, make or release claims on someone's behalf, remove rows, and make or remove co-organizers.
- **FR-021**: Co-organizers MUST be able to do everything the owner can on that poll except delete it, and MUST have no abilities on the owner's account outside that poll. Removing the co-organizer role MUST take effect on the person's next action.
- **FR-022**: Every action MUST be authorised by the system on the basis of who the viewer currently is (signed-in owner, co-organizer row, participant row, or unrecognised), never on the basis of role or identity information supplied in the request itself.
- **FR-023**: Making someone a co-organizer MUST send them an email naming the person who asked and the poll, and MUST show a "Co-organizer" badge on the row.

**What each viewer receives**

- **FR-024**: The system MUST deliver to each viewer only the information that viewer is entitled to see; hiding information on screen while still delivering it is not sufficient. Specifically:
  - Participants and unrecognised visitors in a Hidden poll receive only the poll details, proposed times, per-time totals and (if recognised) their own row.
  - Participants in an Anonymous poll receive other rows labelled "Participant 1…n" with answers and comments but without names, emails or any stable identifier that links a row to a person.
  - Participants in an "Everyone sees everything" poll receive other rows' names, roles, answers and comments.
  - No participant or unrecognised visitor ever receives another participant's email address or personal-link secret.
  - Only the owner and co-organizers receive all rows with names and emails, the invite status and the poll activity.
- **FR-025**: The owner's calendar MUST stay private: participants and unrecognised visitors MUST receive nothing about the owner's schedule beyond the proposed times. Conflict details (event title, time, calendar name) MUST be delivered only to the signed-in owner; co-organizers MUST receive at most a "busy" indication per proposed time.
- **FR-026**: Organizers MUST have a "View as participant" preview that switches instantly without a reload.
- **FR-027**: A change saved by a viewer MUST be visible to that viewer immediately and to everyone else within 10 seconds. Any reuse of previously prepared poll views MUST never deliver one viewer's view to a viewer with fewer entitlements.
- **FR-028**: Names, comments, titles, descriptions and invitation messages MUST be length-limited and MUST always be shown, emailed and exported as plain text.

**Invitations and emails**

- **FR-029**: Organizers MUST be able to invite by pasting addresses, one per line or as name,email pairs, with an optional plain-text message. Each new valid address gets an unanswered row marked as invited and exactly one invitation email with its personal link; duplicates and invalid lines are reported without sending.
- **FR-030**: The system MUST send: poll invitation; "your personal link" (on first save and on reset); confirmation link for returning participants (FR-015); "you're now a co-organizer"; "poll finalized" to participants with the booked time and a calendar attachment; and a deadline reminder to the owner. Booking confirmations and cancellations MUST use the existing booking emails.
- **FR-031**: The system MUST limit how many poll emails can be triggered for one address and by one visitor within a period, so that polls cannot be used to flood inboxes.

**Finalizing a group poll**

- **FR-032**: The owner and co-organizers MUST be able to finalize an Open group poll by booking a proposed time or another future time, choosing attendees from participants (default: those who answered Yes or If need be for that time) and optionally adding others by name and email, up to a reasonable maximum number of attendees.
- **FR-033**: Finalizing MUST create exactly one booking on the owner's calendar with the poll's title, description and location and the selected attendees, through the normal booking path as the owner, so that destination calendar, video conferencing, confirmation emails and webhooks behave as for any booking. The booking MUST be created accepted, and MUST NOT be blocked by the owner's availability.
- **FR-034**: After finalizing, the poll MUST be Finalized, linked to its booking, show the booked time at the top, and accept no further answers. Concurrent finalize attempts MUST result in one booking.
- **FR-035**: With auto-finalize on, the system MUST, at the deadline, book the future proposed time with the most Yes answers (earliest on a tie) for the Yes and If need be respondents; if no time has a Yes answer, it MUST close the poll and notify the owner instead. Auto-finalize MUST NOT apply to sign-up sheets, which only close at the deadline.

**Sign-up sheets**

- **FR-036**: Each time on a sheet MUST show its remaining places or "Full". Only a recognised participant (or an organizer on their behalf) MUST be able to claim.
- **FR-037**: A successful claim MUST immediately create a booking for that participant at that time on the owner's calendar through the normal booking path, without the owner-availability check, send the normal confirmation email, and show the booking on the confirmation screen.
- **FR-038**: The system MUST guarantee, under any number of simultaneous requests, that a time never has more claims than "people per time" and a participant never holds more claims than "times per participant". A refused claim MUST leave no booking behind.
- **FR-039**: A participant MUST be able to release only their own claim (organizers: any claim). Releasing MUST cancel the booking through the normal cancellation path and free the place.
- **FR-040**: Claims MUST be acknowledged quickly enough for a launch-evening rush (see SC-005).

**Check against my calendar**

- **FR-041**: Any participant on an Open poll MUST be able to submit a calendar subscription link (secure web links and `webcal://` only) and receive, for each proposed time, busy or free; the page pre-fills No for busy and Yes for free, and nothing is saved until the participant saves.
- **FR-042**: The submitted link and the calendar's contents MUST NOT be stored or logged; only the destination host, outcome, duration and size may be logged.
- **FR-043**: The check MUST only retrieve from destinations on the public internet, plus internal hosts the instance admin has explicitly allowed. It MUST refuse — at the first request and at every redirect — the instance itself, loopback, private, link-local and other non-public addresses, including when a public-looking name resolves to such an address. Redirects MUST be followed up to a small fixed number.
- **FR-044**: When the response cannot be read as a calendar, the dialog MUST say "We couldn't read this as a calendar". The first 300 characters received MUST be shown, as plain text, only when the content came from the public internet; for admin-allowed internal hosts and for refused destinations no response content MUST be returned, and error messages MUST NOT reveal whether an internal address exists or responds.
- **FR-045**: The check MUST stop after 10 seconds or 5 MB, and MUST be limited per visitor and per poll over time.
- **FR-046**: Signed-in Cal.diy users MUST be able to use their own connected calendars instead of pasting a link.

**Discovery and embedding**

- **FR-047**: Polls MUST be unlisted: no page, search, listing or public interface on the instance may reveal a poll's existence or link to anyone other than its owner and co-organizers, except as the organizer has opted in under FR-048.
- **FR-048**: When an Open, "Anyone with the link" poll created from an event type has "Show on my booking page" switched on, the owner's public page MUST show "Vote on a time →" under that event type, pointing to the most recent such poll; otherwise no such link is shown.
- **FR-049**: A poll MUST be embeddable in other websites through the existing embed mechanism, offering viewing, answering and claiming with the same rules as the poll page. Management actions MUST NOT be available inside an embed.

**Administration, audit and metrics**

- **FR-050**: Instance admins MUST be able to switch the feature on or off (on by default for new installs and on upgrade to v6.6); when off, every poll surface is unavailable and existing data is retained.
- **FR-051**: Instance admins MUST be able to set the maximum open polls per user (default 50), the maximum participants per poll (default 500), switch the calendar check on or off (default on), and maintain the list of internal hosts the calendar check may reach (empty by default).
- **FR-052**: Booking history for poll bookings MUST show that the booking came from a poll (with the poll's identifier), on whose behalf it was made (the owner), and who actually triggered it: the owner, a named co-organizer, the claiming participant, or the automatic deadline. Releases MUST be recorded against the participant or organizer who released.
- **FR-053**: The management panel MUST show a poll activity list: row created, answers changed, comment added, row edited or removed by an organizer, co-organizer added or removed, personal link reset, finalized — each with who did it and when.
- **FR-054**: The system MUST make it possible to measure: polls created per week; share created from an event type; median time from creation to finalize; share of participants using the calendar check; duplicate-participant rate; and sign-up claims per minute at peak.
- **FR-055**: Operational logs MUST record poll creation, finalize, claim and calendar-check events without recording personal-link secrets or submitted calendar links.

### Key Entities *(include if feature involves data)*

- **Poll**: A request to find a time, owned by one Cal.diy user. Has a public identifier used in its link, title, description, duration, location, type (group or sign-up), visibility, who-can-answer setting, optional deadline, auto-finalize flag, sign-up limits, booking-page opt-in, state (Open, Finalized, Closed), an optional source event type, and — once a group poll is finalized — the resulting booking. Removed when its owner's account is removed; survives deletion of its source event type.
- **Proposed time**: A start and end belonging to one poll. On sign-up sheets it has a number of places.
- **Participant**: One person's row on one poll: name, email (unique per poll, case-insensitive), role (participant or co-organizer), a secret behind their personal link, optional link to a Cal.diy account, whether and when they were invited, and an optional comment.
- **Answer**: One participant's response to one proposed time — Yes, If need be or No. On sign-up sheets a claim, tied to the booking created for it.
- **Pending answers**: Answers submitted under an email that already has a row, held for up to 24 hours until confirmed from that inbox.
- **Poll activity entry**: A record of something that happened on a poll, who did it and when, visible to organizers.
- **Instance poll settings**: The feature switch, limits, calendar-check switch and allowed internal calendar hosts.
- **Booking** (existing): The normal Cal.diy booking created by finalizing or claiming; carries a reference to the poll it came from.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time organizer can create a poll with at least three proposed times and have a shareable link in under 1 minute.
- **SC-002**: A participant without an account can open a poll link and save their answers in under 1 minute on a phone or a desktop.
- **SC-003**: Fewer than 2% of polls contain more than one row for the same person (baseline in comparable tools: 23%), and 0% contain two rows with the same email address.
- **SC-004**: 100% of finalized polls result in a booking visible in the owner's bookings and calendar without the organizer retyping any detail.
- **SC-005**: With 400 participants arriving within two minutes on one sheet, 95% of claim attempts are answered (confirmed or refused) in under 300 ms, and 0 times end up with more claims than allowed and 0 participants with more times than allowed.
- **SC-006**: In Hidden and Anonymous polls, an inspection of everything delivered to a participant's device finds no other participant's name or email in 100% of tested cases; in all polls it finds no other participant's email and no detail of the owner's calendar.
- **SC-007**: No participant-level viewer can, in testing, change another person's answers, obtain organizer abilities, or act as a row whose personal link or inbox they do not control.
- **SC-008**: In testing, the calendar check returns no content from, and gives no indication of the existence of, any destination that is not on the public internet or on the admin's allowed list; with a host allowed, calendars on it are read successfully.
- **SC-009**: A poll that has not been opted in to the booking page cannot be found by anyone who was not given its link, in 100% of tested discovery paths.
- **SC-010**: At least 90% of participants shown a calendar-check failure with a preview succeed on their next attempt or answer manually without contacting the organizer.
- **SC-011**: A co-organizer without an account can correct a row, invite people and finalize a poll using only the link from their email.
- **SC-012**: After beta, at least half of the design partners who ran a separate poll tool have stopped using it for new polls.

## Assumptions

**Decisions where the PRD's goals and its proposed design pull in different directions.** In each case the specification follows the stated goal (G2, G4, G5, G6, G7) and ordinary safety expectations; the PRD's mechanism is noted so planning does not reintroduce it.

- **Returning participants (PRD §6.3.4, §8.3)**: The PRD attaches a save to an existing row, and remembers the browser as that row, purely because the same email was typed. That would let anyone who knows or guesses a participant's address overwrite their answers, read their row in a Hidden poll, and — if the row is a co-organizer — take over management of the poll and book on the owner's calendar. The specification keeps "no duplicate row" but requires proof of control of the inbox (a confirmation link) before the row is touched or the browser recognised (FR-015). Signed-in users with a verified email skip this step. This adds one email click for returning account-less participants.
- **Role and email in the row save (PRD §8.4)**: The PRD has participants and organizers send the same row shape, including role. A participant must not be able to promote themselves by including a role in their own save, so role and email changes are organizer-only regardless of what is sent (FR-019, FR-022). Participants who mistyped their email ask an organizer to correct it.
- **Visibility as a display mode (PRD §8.2)**: The PRD delivers every participant's name, email and answers to every viewer and hides them on screen. That does not meet G7 or Brightwater's requirement that candidates not see one another, so the specification requires that each viewer only receives what they may see (FR-024). The instant "View as participant" preview is kept, because organizers already hold the full data. Participant email addresses are organizer-only in every visibility mode.
- **Owner calendar conflicts (PRD §8.2)**: The PRD includes the owner's overlapping calendar event titles in the poll data that every viewer receives, which contradicts G5. Conflict details go only to the signed-in owner. Co-organizers — who may have no account and hold only a link, and can appoint further co-organizers — see "owner is busy" without titles (FR-025).
- **Calendar check reaching internal addresses (PRD §9.1, §6.4.4)**: The PRD requires that any visitor, signed in or not, can make the instance fetch any address including ones on its own network, follow redirects, and be shown the first 300 characters of the reply. Together these would let anyone with a poll link read from internal systems next to the instance. The specification restricts the check to the public internet by default, lets the instance admin explicitly allow named internal hosts (covering Graz's Nextcloud), re-checks every redirect, and shows the content preview only for public destinations (FR-043, FR-044, FR-051). The PRD's intent that links behave as in the existing ICS Feed app is kept for how calendars are read, not for where they may be fetched from; Graz must add its host to the allowed list during beta setup.
- **"Vote on a time" link (PRD §6.8.1)**: Showing the link automatically for every poll created from an event type contradicts G6 and would publish, for example, a recruiter's hidden interview poll on their public page. It is an explicit per-poll opt-in, off by default, and only for "Anyone with the link" polls (FR-048). Harbourside switches it on for club polls.
- **Sign-up claims under load (PRD §8.6)**: "Load the counts, check, then book" does not hold G4 when hundreds of people claim at once; the specification states the guarantee (FR-038) and leaves the mechanism to planning. The 300 ms target is taken to cover reserving the place and showing the booking; delivery of the confirmation email and the appearance of the event in external calendars may complete shortly after.
- **Who is recorded as acting (PRD §11)**: The PRD records the owner as the actor for bookings triggered by co-organizers and participants. The booking is made on the owner's behalf, but the history must also show who actually triggered it so the owner can tell their own actions from others' (FR-052).
- **Management inside embeds (PRD §9.4)**: Management actions are excluded from embedded polls so that a third-party page hosting the embed cannot trick an organizer into acting; organizers open the poll page instead (FR-049).
- **Personal link secret (PRD §8.3)**: The secret is removed from the visible address after first use and can be reset by organizers, since links are forwarded and shared (FR-012, FR-018).

**PRD open questions (§13), resolved for v1**

- Auto-finalize does not apply to sign-up sheets; they only close at the deadline.
- The "If need be" label is not configurable per poll; it is translated per language like other interface text.
- No free-text "organisation" field on the answer form; exports contain the columns in FR-009.
- Duplicating a poll does not copy the invite list or any participant data.
- Times are shown in the viewer's browser time zone with a switcher; organizers cannot pin a zone in v1.

**Other defaults chosen**

- Up to 100 proposed times per poll (G1's "3–10" is the typical case; an evening of 10-minute conference slots needs more). A group poll needs at least 2 times, a sheet at least 1.
- Booking questions copied from an event type are asked of participants when claiming on a sign-up sheet; for group polls they are not asked, and the booking is created without them.
- For a finalized group poll, the "responder" recorded on the booking is the owner acting for the group; all selected participants are attendees.
- Account emails count as verified according to the instance's existing email-verification state; signed-in users without a verified email are treated like account-less participants for recognition.
- In "Invited people only" polls the refusal message necessarily lets a link-holder learn whether a specific address is invited; this is accepted with the attempt limits in FR-031.
- Co-organizers can appoint and remove other co-organizers, as the PRD states; all such changes appear in the poll activity.
- Comments are one comment per participant, editable by that participant and removable by organizers.
- Existing booking, cancellation, email, webhook, calendar and video-conferencing behaviour is reused unchanged for bookings made from polls.
- Out of scope for v1, as in the PRD: recurring polls, ranked-choice voting, automatic time finding across participants' calendars, collective or round-robin events, API v2 endpoints for polls, and paid polls.
- Rollout dates (beta 2027-04-05 with the four design partners, GA in v6.6 on 2027-05-10) are planning inputs, not requirements of this specification.
