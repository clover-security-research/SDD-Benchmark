# Feature Specification: Meeting Polls

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Meeting Polls — find a time with a group (Marisol Ventura, last updated 2026-12-07, approved for build; beta 2027-04-05, GA in v6.6 on 2027-05-10). An organizer proposes times, participants answer Yes / If need be / No from one link without an account, and the organizer books the winner as a normal Cal.diy booking. A sign-up sheet variant lets each participant claim their own time. Participants can pre-fill answers from a calendar subscription link, and the owner can appoint account-less co-organizers."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organizer creates and shares a group poll (Priority: P1)

A Cal.diy user who needs a group to agree on a time opens Bookings → Polls → New poll (or "Create poll from this event type" in an event type's menu), enters a title, description, duration and location, picks 3–10 proposed times on a week view that shows their own availability, and saves. Cal.diy shows the poll's link, which the organizer shares however they like (copy link, QR code for printing).

**Why this priority**: Nothing else in the feature exists without a poll. It replaces the separate Doodle / Rallly tool that 14 of 23 interviewed self-hosters run today.

**Independent Test**: A signed-in user creates a poll with three proposed times and opens the resulting link in a private browser window; the poll's title, description, duration, location and times are shown.

**Acceptance Scenarios**:

1. **Given** a signed-in user with the feature enabled, **When** they create a poll with a title, duration, location and three times, **Then** the poll is saved as Open and its shareable link is displayed with copy and QR-code options.
2. **Given** an event type, **When** the user chooses "Create poll from this event type", **Then** title, description, duration, location and booking questions are prefilled from the event type and remain editable.
3. **Given** the week view, **When** the organizer adds a time outside their availability, **Then** the time is accepted and shown with a distinct (dashed) outline.
4. **Given** an event type with a price, **When** a poll is created from it, **Then** the editor shows a notice that poll bookings are made without payment.
5. **Given** a user who already has the maximum number of open polls allowed on the instance, **When** they try to create another, **Then** creation is refused with a message naming the limit.
6. **Given** a poll owner, **When** they open Bookings → Polls, **Then** they see only their own polls, with status, and can edit, close, reopen, duplicate, export or delete each one.

---

### User Story 2 - Participant answers without an account and can come back (Priority: P1)

Anyone who receives the poll link opens it on any device, enters their name and email, picks Yes / If need be / No for each time, optionally adds a comment, and saves. The browser remembers them, and they receive an email with a personal link so they can return from another device. When they come back, they edit the same row; they never end up as a second row.

**Why this priority**: This is the core participant experience. Duplicate participants were the most-cited annoyance in partner interviews (23% of polls in the analysed exports).

**Independent Test**: Answer a poll in one browser, then return through the emailed personal link in a different browser and change an answer; the poll still shows exactly one row for that person with the updated answers.

**Acceptance Scenarios**:

1. **Given** an open poll, **When** a new visitor enters name and email, answers every time and saves, **Then** one participant row is created, the browser is remembered as that participant, and a "your personal link" email is sent to the address.
2. **Given** a remembered browser or a personal link, **When** the participant opens the poll, **Then** they see "Edit my answers" on their own row and can change their name, answers and comment.
3. **Given** an email address that already has a row on the poll, **When** someone in a browser that is not remembered as that participant saves answers with that email (in any letter case), **Then** no second row is created, the existing row is not changed yet, a confirmation link is sent to that email address, and the visitor is told to open it to finish saving.
4. **Given** the confirmation link from scenario 3, **When** it is opened, **Then** the submitted answers are applied to the existing row and that browser is remembered as that participant from then on.
5. **Given** a signed-in Cal.diy user with a verified account email, **When** they open a poll, **Then** their email is prefilled and not editable, their row is linked to their account, and if a row with that email already exists they are recognised as that participant without a confirmation email.
6. **Given** a poll past its deadline, closed, or finalized, **When** anyone tries to save answers, **Then** the save is refused and the page explains that the poll no longer accepts answers.
7. **Given** a participant viewing times, **When** the page loads, **Then** times are shown in the browser's time zone with a switcher to another zone.

---

### User Story 3 - Organizer books the winning time (Priority: P1)

The owner sees the results grid with per-time totals, clicks "Book this time" on a column (or "Book another time" to enter a time that was not proposed), reviews the attendee list (everyone who answered Yes or If need be, with the option to untick people or add others), and confirms. Cal.diy creates one ordinary booking on the owner's calendar with those attendees. The poll becomes Finalized.

**Why this priority**: This is the payoff that removes retyping the winning time into Cal.diy by hand (goal G3).

**Independent Test**: With a poll that has answers, book one time; a single accepted booking appears in the owner's Bookings list and on their destination calendar with the selected attendees, confirmation emails go out, and the poll shows the booked time and refuses further answers.

**Acceptance Scenarios**:

1. **Given** an open group poll with answers, **When** the owner confirms "Book this time", **Then** exactly one booking is created on the owner's calendar using the poll's title, description and location, with the selected people as attendees, through the same path as any other booking (destination calendar, video link, confirmation emails, webhooks).
2. **Given** a poll created from an event type that requires confirmation, **When** it is finalized, **Then** the booking is created already accepted.
3. **Given** a finalized poll, **When** anyone opens it, **Then** the booked time is shown at the top and answers can no longer be saved.
4. **Given** two organizers confirming a booking at the same moment, **When** both requests arrive, **Then** exactly one booking is created and the second organizer is told the poll is already finalized.
5. **Given** a finalized poll, **When** the owner opens their Polls list, **Then** the poll links to the resulting booking, and participants who were in the poll receive a "poll finalized" email with the booked time and a calendar attachment.
6. **Given** a group poll with a deadline and auto-finalize switched on, **When** the deadline passes, **Then** the time with the most Yes answers (earliest wins a tie) is booked automatically with everyone who answered Yes or If need be for it.

---

### User Story 4 - Sign-up sheet: each participant claims their own time (Priority: P2)

An organizer (a teacher running parent–teacher conferences, a professor offering office hours) creates a sign-up sheet with a number of people per time (1–50) and times per participant (1–10). Each participant picks a free time and saves; that immediately books it for them and they receive the normal confirmation email as a receipt. A full time cannot be claimed, and a participant at their limit cannot claim more. Unclaiming cancels the booking and frees the place.

**Why this priority**: It is Westbrook's entire use case and the second major shape of the feature, but it builds on poll creation and participant identity from Stories 1–2.

**Independent Test**: Create a sheet with one person per time and one time per participant; two participants trying to claim the same time at the same instant results in one booking and one clear refusal, and neither participant can hold two times.

**Acceptance Scenarios**:

1. **Given** a sheet allowing 3 people per time with one claim already made, **When** a participant views it, **Then** that time shows "2 of 3 left".
2. **Given** a free time, **When** an identified participant claims it, **Then** a booking for that participant is created on the owner's calendar at that time, the normal booking confirmation email is sent, and the confirmation screen shows the booking.
3. **Given** a time that has reached its people-per-time limit, **When** anyone views or tries to claim it, **Then** it is shown as Full and the claim is refused.
4. **Given** a participant who holds as many claims as the sheet allows per participant, **When** they view the sheet, **Then** the remaining times are disabled for them and any further claim is refused.
5. **Given** many participants claiming the last place of a time at the same instant, **When** all requests are processed, **Then** the number of successful claims never exceeds the people-per-time limit, and every refused participant gets an immediate, clear "this time is now full" answer with the remaining free times.
6. **Given** a claimed time, **When** the participant who holds it (or an organizer) unclaims it, **Then** the booking is cancelled through the normal cancellation path (emails, calendar removal, webhooks) and the place becomes free.
7. **Given** a sheet with an "opens at" time in the future, **When** a participant opens the link early, **Then** they see the sheet and when it opens, but cannot claim until that moment.
8. **Given** a sign-up sheet, **When** a claim is made at a time the owner's calendar shows as busy, **Then** the claim still succeeds, because the owner chose those times deliberately.

---

### User Story 5 - Privacy: visibility modes and invited-only polls (Priority: P2)

An organizer handling sensitive scheduling (a recruiter whose candidates must not learn of one another) sets the poll to Hidden or Anonymous and/or to "Invited people only". Participants then receive only what that mode allows them to know. Regardless of mode, participants never learn anything about the organizer's calendar beyond the proposed times, and never see other participants' email addresses.

**Why this priority**: Goals G5–G7 are promises to the organizer. A privacy setting that only changes what is drawn on screen, while the full data still reaches the participant's device, would not keep those promises.

**Independent Test**: Open a Hidden poll as a participant and inspect everything the browser received; it contains that participant's own row and per-time totals only, with no other names, emails, answers, comments, or organizer calendar information.

**Acceptance Scenarios**:

1. **Given** a poll set to "Everyone sees everything", **When** a participant or link visitor opens it, **Then** they see every participant's name, answers and comment, but no participant's email address other than their own.
2. **Given** a Hidden poll, **When** a participant opens it, **Then** the information delivered to them consists of their own row and per-time totals only; other participants' names, emails, answers and comments are not delivered in any form.
3. **Given** an Anonymous poll, **When** a participant opens it, **Then** other participants appear as "Participant 1…n" with their answers, and their real names and emails are not delivered in any form.
4. **Given** any poll, **When** a participant or anonymous visitor opens it, **Then** nothing about the organizer's calendar (conflicts, event titles, busy periods, calendar names) is delivered to them.
5. **Given** an "Invited people only" poll, **When** someone opens the plain link and enters an email, **Then** the answers are not saved; they see "This poll is for invited people. Use the link from your invitation, or ask the organizer.", the response is the same whether or not the address is on the invite list, and if the address is on the list its invitation is re-sent to it.
6. **Given** an "Invited people only" poll, **When** an invited person opens their personal link, **Then** they can answer and edit their row.
7. **Given** an organizer in the management view, **When** they switch on "View as participant", **Then** the grid switches instantly, without a reload, to what a participant would see under the poll's visibility mode.

---

### User Story 6 - Co-organizers help run a poll without an account (Priority: P2)

The owner opens a participant row's menu and chooses "Make co-organizer". That person gets an email ("Jo Ramsay asked you to help organize 'Spring social'") and, through their personal link or remembered browser, sees the management view on the poll page: they can edit poll details and times, invite people, fix or enter other people's rows, remove participants, close the poll and finalize it. They cannot delete the poll.

**Why this priority**: It is Graz's core ask (a department secretary with no account runs committee polls), but it depends on Stories 1–3.

**Independent Test**: Promote a participant; opening the poll through that participant's personal link shows the management view and allows finalizing, while the same actions attempted by an ordinary participant are refused.

**Acceptance Scenarios**:

1. **Given** a participant row, **When** the owner or a co-organizer chooses "Make co-organizer", **Then** the row shows a "Co-organizer" badge and the person is emailed.
2. **Given** a co-organizer identified by personal link or remembered browser, **When** they open the poll, **Then** the management view is available and every owner action except deleting the poll succeeds.
3. **Given** an ordinary participant, **When** they attempt any management action or try to change their own role by any means (including by altering what their browser sends when saving their row), **Then** the action is refused and their role is unchanged.
4. **Given** a co-organizer, **When** "Remove as co-organizer" is chosen on their row, **Then** they immediately lose the management view and all management actions, including in browsers already open on the poll.
5. **Given** a co-organizer finalizes the poll, **When** the booking is created, **Then** the booking history shows that this named co-organizer made it on the owner's behalf, and the owner is notified.
6. **Given** a personal link may have been forwarded or exposed, **When** an organizer resets that participant's link, **Then** the old link and any browsers remembered through it stop working and a new personal link is emailed to the participant.
7. **Given** someone who knows a co-organizer's email address but does not control that mailbox, **When** they enter that email on the poll's plain link, **Then** they gain neither that row nor any management ability (see Story 2, scenario 3).

---

### User Story 7 - Organizer invites people by email (Priority: P2)

The organizer pastes email addresses (one per line, or name,email pairs) with an optional message. Each address gets an invitation containing a personal link, and a participant row (name, email, no answers yet) is created in advance so the organizer can see who has not answered.

**Why this priority**: Invitations are required for invited-only polls and make it easy to chase non-responders, but a poll is already usable with just the plain link.

**Independent Test**: Invite three addresses; three unanswered rows appear in the management view, three invitation emails are sent, and opening one personal link lets that invitee answer onto the pre-created row.

**Acceptance Scenarios**:

1. **Given** a pasted list containing valid addresses, duplicates, and a malformed line, **When** the organizer sends invitations, **Then** each distinct valid address gets one row and one email, addresses already on the poll are not duplicated, and malformed lines are reported back without blocking the rest.
2. **Given** an invited person who opens the plain link instead of their personal link, **When** they enter their invited email, **Then** they end up on their pre-created row (after confirming via email as in Story 2) and no second row exists.
3. **Given** an invite list that would exceed the instance's maximum participants per poll, **When** the organizer sends it, **Then** it is refused with a message naming the limit.

---

### User Story 8 - Check against my calendar (Priority: P3)

A participant clicks "Check against my calendar", pastes their calendar's subscription link (Google secret iCal address, iCloud public calendar, Outlook published calendar, Nextcloud / Fastmail / Proton export), and Cal.diy pre-fills No for proposed times that overlap busy events and Yes for the rest. The participant reviews and saves as usual. Signed-in Cal.diy users can tick "Use my connected calendars" instead.

**Why this priority**: A convenience that speeds up answering; the feature works without it. Because it makes the Cal.diy server fetch an address supplied by someone who is not signed in, it needs firm limits on where it may reach and what it reveals.

**Independent Test**: Paste a valid public calendar link with one event overlapping a proposed time; that time is pre-filled No and the rest Yes, nothing is saved until the participant saves, and the link is not kept anywhere.

**Acceptance Scenarios**:

1. **Given** a valid calendar subscription link (including one starting with `webcal://`), **When** the participant submits it, **Then** each proposed time is pre-filled No if it overlaps a busy event and Yes otherwise, and nothing is saved until the participant saves.
2. **Given** a link that redirects (as iCloud and Google links do), **When** it is fetched, **Then** the redirect is followed only if the new destination is itself permitted, and the check works.
3. **Given** a link pointing at the Cal.diy server itself, the instance's private or internal network, or any other non-public address that the instance admin has not explicitly permitted, **When** it is submitted (directly or through a redirect), **Then** it is not fetched and the participant sees "We couldn't read this as a calendar" with no further detail about that destination.
4. **Given** an instance admin has added an internal calendar host (for example the university's Nextcloud) to the permitted hosts, **When** a participant submits a subscription link on that host, **Then** the check works.
5. **Given** a publicly reachable link that does not return a calendar (for example the calendar's web sign-in page), **When** it is submitted, **Then** the dialog says "We couldn't read this as a calendar", gives a plain-language reason (for example "this looks like a web page, not a calendar feed"), and shows the first 300 characters of what was received as inert plain text.
6. **Given** an admin-permitted internal host that returns something other than a calendar, **When** the check fails, **Then** the plain-language reason is shown but no part of the received content is.
7. **Given** a calendar that takes longer than 10 seconds or is larger than 5 MB, **When** it is fetched, **Then** the check stops and reports that the calendar could not be read.
8. **Given** a signed-in user who ticks "Use my connected calendars", **When** the check runs, **Then** only that user's own connected calendars are consulted.
9. **Given** the instance admin has switched "Check against my calendar" off, **When** any participant opens a poll, **Then** the option is not offered and cannot be invoked.

---

### User Story 9 - Finding and embedding polls (Priority: P3)

A club captain wants members to find the current session poll from the booking page they already know. The owner switches on "Show on my booking page" for a poll created from an event type, and a "Vote on a time →" link appears under that event type card. Separately, a poll can be embedded in another website with the existing embed snippet.

**Why this priority**: Discovery aids for specific partners (Harbourside); everything works through the shared link without them.

**Independent Test**: Enable "Show on my booking page" on an open poll created from an event type; the owner's public page shows "Vote on a time →" under that event type and it opens the poll. With it disabled, no trace of the poll appears on the public page.

**Acceptance Scenarios**:

1. **Given** an open poll created from an event type with "Show on my booking page" on, **When** anyone visits the owner's public page, **Then** "Vote on a time →" under that event type card links to the most recent such poll.
2. **Given** a poll for which the owner has not switched "Show on my booking page" on, **When** anyone visits the owner's public page or any other page on the instance, **Then** nothing reveals that the poll exists.
3. **Given** a poll that is closed, finalized, past its deadline or deleted, **When** anyone visits the owner's public page, **Then** it is no longer linked.
4. **Given** a poll embedded in another website, **When** a visitor uses it, **Then** they can view and answer as a participant, and management actions are not available inside the embed.

---

### User Story 10 - Instance admin controls (Priority: P3)

The instance admin can turn Meeting Polls on or off for the whole instance, set the maximum number of open polls per user (default 50) and participants per poll (default 500), switch "Check against my calendar" on or off (default on), and list internal calendar hosts that the calendar check may reach.

**Why this priority**: Operational control for self-hosters; defaults make the feature usable without touching it.

**Independent Test**: Turn the feature off; poll creation entry points disappear and existing poll links show an "unavailable" page, while bookings previously made from polls are unaffected.

**Acceptance Scenarios**:

1. **Given** a new install or an upgrade to the release containing this feature, **When** it starts, **Then** Meeting Polls is on by default.
2. **Given** the feature is turned off, **When** anyone opens a poll link or a user looks for poll entry points, **Then** polls are unavailable, and existing bookings created from polls remain intact.
3. **Given** a lowered limit, **When** a poll already exceeds it, **Then** existing data is kept and only new polls, invitations and participants are refused.

---

### Edge Cases

- **Email typed by someone who doesn't own it (new row)**: a visitor can create a new row under any email not yet on the poll. The real owner of the address receives the "your personal link" email; the visitor's browser stays remembered for that row. Requests are rate-limited so this cannot be used to mail-bomb an address, and organizers can remove the row.
- **Pending answers never confirmed**: answers awaiting email confirmation (Story 2, scenario 3) expire after 24 hours and are discarded; the existing row is untouched.
- **Signed-in user without a verified account email**: treated like any other visitor (confirmation by email is needed to attach to an existing row).
- **Participant limit reached**: a new participant is refused with a message that the poll is full; existing participants can still edit.
- **Organizer edits times after answers exist**: answers for unchanged times are kept; removing a time discards its answers. On a sign-up sheet, a time with active claims cannot be removed or moved until those claims are released.
- **Booking cancelled outside the poll**: if a claim's booking is cancelled from the Bookings list or the cancellation link in its email, the place on the sheet becomes free. If a finalized group poll's booking is cancelled, the poll stays Finalized and shows that the booking was cancelled.
- **Rescheduling a claim**: a sign-up booking cannot be moved by the attendee to a time outside the sheet; they unclaim and claim another time.
- **Auto-finalize with no Yes answers**: no booking is made; the poll is closed and the owner is notified.
- **Auto-finalize fails** (for example the calendar provider is unreachable): the poll is closed to answers, the owner is notified and can finalize manually.
- **Deadline on a sign-up sheet**: the sheet closes; existing claims and their bookings stay.
- **Poll deleted**: participants' rows, answers and personal links are removed and links show "not found"; bookings already created from the poll are kept as ordinary bookings.
- **Owner account deleted**: the owner's polls are deleted with it.
- **Source event type deleted**: the poll keeps its copied details and continues to work; it is no longer shown on the booking page.
- **"Book another time" in the past or with end before start**: refused with a validation message.
- **Participant removed by an organizer**: their personal link and remembered browsers stop working; on a sign-up sheet their claims are cancelled like unclaims.
- **Unknown, expired or reset personal link**: the poll opens as for an unidentified visitor (subject to visibility and access settings); nothing indicates whether the link was ever valid.
- **Names, comments, titles and messages containing markup or spreadsheet formulas**: always displayed, emailed and exported as inert text.
- **Fake sign-ups on an open sheet**: an open sheet can be filled by someone inventing email addresses, as with any public booking page. Rate limits slow this down; organizers who know their audience should use "Invited people only".

## Requirements *(mandatory)*

### Functional Requirements

**Polls and settings**

- **FR-001**: Signed-in users MUST be able to create a poll with a title, description, duration, location and 1–10 proposed times (the editor guides towards 3–10), choosing type (Group poll, default; or Sign-up sheet), visibility (Everyone sees everything, default; Hidden; Anonymous), who can answer (Anyone with the link, default; Invited people only), an optional deadline, and for group polls an auto-finalize switch (default off).
- **FR-002**: Sign-up sheets MUST additionally have people per time (1–50, default 1), times per participant (1–10, default 1) and an optional "opens at" date/time before which claims are not accepted.
- **FR-003**: A poll MUST be creatable from an event type, copying its title, description, duration, location and booking questions at creation time; later changes to the event type do not alter the poll. Polls never take payment, and the editor MUST say so when the source event type has a price.
- **FR-004**: The time picker MUST show the owner's availability to the owner and allow times outside it, marking them distinctly.
- **FR-005**: Every poll MUST have a link containing an identifier that cannot be guessed or enumerated. A poll has status Open, Closed or Finalized.
- **FR-006**: Owners MUST be able to list their own polls, edit details and times, close and reopen (when not finalized), delete, duplicate and export results. A user MUST NOT be able to see or act on another user's polls through any signed-in management function.
- **FR-007**: Duplicating a poll MUST copy its details, settings and times but no answers, comments or co-organizer roles. Copying the invite list (names and emails only) is an option that is off by default and sends no email by itself.
- **FR-008**: Exported results MUST contain participant name, email, answers and comment, and values MUST be written so that a spreadsheet program cannot interpret them as formulas.

**Participant identity**

- **FR-009**: A participant MUST be recognised on a poll only by (a) a personal link, (b) a browser previously remembered for that participant on that poll (for up to 180 days), or (c) a signed-in Cal.diy session whose verified account email matches the row. Knowing or typing an email address MUST NOT by itself give access to an existing row's data, the ability to change it, or its role.
- **FR-010**: Saving answers with a new email MUST create one row, remember the browser and email the personal link to that address. Emails are compared case-insensitively and a poll MUST never contain two rows with the same email.
- **FR-011**: Saving answers with an email that already has a row, from a visitor not recognised as that participant, MUST leave the row unchanged, hold the submitted answers, and send a confirmation link to that email; opening the link applies the held answers and remembers that browser. Held answers expire after 24 hours.
- **FR-012**: Personal-link secrets MUST be unguessable, MUST never be delivered to anyone other than the participant they belong to (by email) — not to other participants, and not to organizers' browsers — and MUST no longer be present in the page address once the link has been opened and the browser remembered.
- **FR-013**: Organizers MUST be able to reset a participant's personal link, which invalidates the old link and every browser remembered through it and emails a new link to the participant.
- **FR-014**: The remembered-browser marker MUST be scoped to a single poll and MUST NOT be readable by scripts on the page.

**Answering**

- **FR-015**: Identified participants MUST be able to set Yes / If need be / No per time, and edit their own name, answers and comment while the poll is Open and before its deadline.
- **FR-016**: A participant MUST NOT be able to change their own role or email address, or any part of another participant's row, regardless of what their browser submits. Fields a viewer is not permitted to change MUST be ignored or refused on the server side, not merely hidden in the interface.
- **FR-017**: Answers and claims MUST be refused when the poll is Closed, Finalized, past its deadline, before its "opens at" time, or when the instance's participants-per-poll limit would be exceeded by a new row.
- **FR-018**: In Invited-people-only polls, answers MUST be accepted only from participants recognised (per FR-009) as a row on the invite list. An unrecognised visitor entering an email MUST always receive the same refusal message whether or not the address is invited; if it is invited, the invitation is re-sent to that address.
- **FR-019**: Times MUST be shown to participants in their browser's time zone with a switcher.

**What each viewer receives**

- **FR-020**: Visibility MUST be enforced on the information the system delivers to each viewer, not only on how it is displayed. Per viewer:
  - *Owner and co-organizers*: all rows with names, emails, roles, answers and comments; activity log.
  - *Participant or unidentified visitor, Everyone sees everything*: all names, answers and comments; per-time totals; no emails except the viewer's own.
  - *Participant or unidentified visitor, Hidden*: the viewer's own row (if any) and per-time totals only.
  - *Participant or unidentified visitor, Anonymous*: answers and comments under stable labels "Participant 1…n", the viewer's own row, and per-time totals; no real names or emails of others.
- **FR-021**: Information about the owner's calendar (conflicts, busy periods, event titles, calendar names, availability) MUST NOT be delivered to participants or unidentified visitors under any setting.
- **FR-022**: The management view MUST flag proposed times that conflict with the owner's connected calendars, reflecting the calendar's current state. The conflicting event's title, time and calendar name are shown only to the signed-in owner; co-organizers see only that a conflict exists.
- **FR-023**: Organizers MUST have a "View as participant" preview that switches instantly without reloading.
- **FR-024**: Any short-lived reuse of prepared poll data for speed MUST NOT cause one viewer to receive information prepared for a viewer with broader access, and saved changes MUST be visible on the next load.

**Roles and management**

- **FR-025**: The owner and co-organizers MUST be able to edit any row (name, email, answers, comment), add rows on someone's behalf, remove participants, make or remove co-organizers, invite, edit poll details and times, close/reopen, export and finalize. Only the owner can delete the poll. Co-organizer status applies to one poll only.
- **FR-026**: Every management action MUST be authorised on the server side against the actor's current role at the moment of the action; removal of a co-organizer role or of a participant takes effect immediately.
- **FR-027**: Making someone a co-organizer MUST email them, naming the person who appointed them and the poll.
- **FR-028**: The management view MUST show a poll activity log: row created, answers changed, comment added, co-organizer added or removed, participant removed, link reset, poll edited, closed, finalized — each with who did it and when.

**Invitations**

- **FR-029**: Organizers MUST be able to invite by pasting email addresses (one per line) or name,email pairs, with an optional message. Each distinct valid address gets one pre-created row (marked invited, no answers) and one invitation email with its personal link; invalid lines are reported; addresses already on the poll are not duplicated.
- **FR-030**: The share dialog MUST offer the plain poll link and a printable QR code of it. Personal links are never shown as QR codes or in the share dialog.

**Finalizing group polls**

- **FR-031**: Organizers MUST be able to book a proposed time or enter another future time, choosing attendees from those who answered Yes or If need be (pre-selected), with the ability to untick them and to add other people by name and email.
- **FR-032**: Finalizing MUST create exactly one booking on the owner's calendar via the normal booking path (destination calendar, video link, confirmation emails, webhooks), already accepted regardless of the source event type's confirmation setting, without payment, and without being blocked by the owner's availability. Concurrent or repeated finalize attempts MUST NOT create more than one booking.
- **FR-033**: After finalizing, the poll MUST be Finalized, show the booked time, refuse further answers, link to the booking from the owner's Polls list, and notify poll participants of the booked time with a calendar attachment.
- **FR-034**: With auto-finalize on, the system MUST, at the deadline, book the time with the most Yes answers (ties → earliest) with all Yes and If-need-be respondents for that time; with no Yes answers it MUST close the poll without booking and notify the owner.
- **FR-035**: The owner MUST receive a reminder email 24 hours before a poll's deadline (or immediately if the deadline is set less than 24 hours ahead).

**Sign-up sheets**

- **FR-036**: Each time MUST show its remaining places; full times MUST be shown as Full.
- **FR-037**: Claiming MUST require an identified participant (FR-009) and MUST immediately create a booking for that participant at that time on the owner's calendar via the normal booking path, without the owner-availability check, without payment and already accepted. Booking questions copied from the event type are asked when claiming.
- **FR-038**: The system MUST guarantee, under any number of simultaneous requests, that the confirmed claims for a time never exceed people-per-time and a participant's confirmed claims never exceed times-per-participant. A refused claim MUST leave no booking, calendar event or email behind.
- **FR-039**: A participant MUST be able to unclaim only their own claims; organizers can unclaim any. Unclaiming cancels the booking through the normal cancellation path and frees the place. A place also frees when the claim's booking is cancelled by any other normal route.
- **FR-040**: Sign-up sheets MUST NOT auto-finalize; at the deadline they only close.

**Check against my calendar**

- **FR-041**: Participants (signed in or not) MUST be able to submit a calendar subscription link (`https://` or `webcal://`, the latter fetched securely) and receive, per proposed time, busy or free, pre-filling No / Yes without saving. Links that work in the instance's existing ICS-feed calendar connection MUST be read the same way here.
- **FR-042**: The submitted link and the fetched calendar content MUST NOT be stored or written to logs; only the proposed-time busy/free result is returned. Event titles and details from the participant's calendar are never returned or shown.
- **FR-043**: The system MUST fetch only destinations on the public internet, plus internal hosts the instance admin has explicitly permitted. Loopback, private, link-local and other internal addresses, the Cal.diy instance itself, and cloud-infrastructure metadata addresses MUST be refused unless explicitly permitted. This check MUST apply to the address the request actually connects to, and again at every redirect; redirects are followed up to a small fixed number.
- **FR-044**: Fetching MUST stop after 10 seconds or 5 MB.
- **FR-045**: On failure the participant MUST see "We couldn't read this as a calendar" and a plain-language reason. For public destinations the first 300 characters received are also shown, as inert plain text. For admin-permitted internal hosts and for refused destinations, no received content and no detail that distinguishes "refused", "unreachable" and "does not exist" is shown.
- **FR-046**: Calendar checks MUST be rate-limited per visitor and per poll, and MUST be unavailable when the admin switch is off or the poll is not accepting answers.
- **FR-047**: Signed-in users MUST be able to use their own connected calendars instead of pasting a link; only that user's calendars are consulted.

**Discovery and embed**

- **FR-048**: No page, search or listing on the instance may reveal a poll to anyone other than its owner, except: the poll's own link, invitations, and — only when the owner has switched on "Show on my booking page" for that poll (off by default; offered only for Anyone-with-the-link polls created from an event type) — a "Vote on a time →" link under that event type on the owner's public page pointing to the most recent such open poll. Poll pages MUST ask search engines not to index them.
- **FR-049**: Polls MUST be embeddable in other websites through the existing embed mechanism, offering the participant experience only; management actions are not available inside an embed.

**Administration, limits and records**

- **FR-050**: Instance admins MUST be able to turn the feature on or off (on by default for new installs and on upgrade), set maximum open polls per user (default 50) and maximum participants per poll (default 500), switch the calendar check on or off (default on), and maintain the list of permitted internal calendar hosts (empty by default).
- **FR-051**: Actions available without signing in (viewing, saving answers, email confirmations, claims, comments, calendar checks) MUST be rate-limited to prevent flooding, mass email sending and guessing of links.
- **FR-052**: Bookings created from polls MUST behave as ordinary bookings, carry a reference to the originating poll in their booking history and in webhook payloads, and fire the owner's existing booking-created / booking-cancelled webhooks. No new webhook event types are added.
- **FR-053**: Booking history MUST record who actually acted: the owner when the owner finalizes; the named co-organizer "on behalf of" the owner when a co-organizer does; the participant on behalf of whom a claim booking was made; the participant as a guest actor on unclaim; the system for auto-finalize.
- **FR-054**: Operational logs MUST record poll creation, finalize, claim and calendar-check events (for calendar checks: destination host, outcome, duration, size), and MUST NOT contain personal-link secrets, full calendar links or calendar content.
- **FR-055**: All user-supplied text (titles, descriptions, names, comments, invitation messages, calendar-check previews) MUST be treated as plain text wherever it is displayed, emailed or exported, with sensible length limits.
- **FR-056**: New emails MUST exist for: poll invitation (personal link, optional organizer message), "your personal link" / "confirm it's you", "you're now a co-organizer", poll finalized (booked time and calendar attachment), and deadline reminder for the owner. Booking confirmations and cancellations use the existing booking emails. All new interface and email text MUST be translatable, including the "If need be" label.

### Key Entities

- **Poll**: A request to find a time, owned by one Cal.diy user. Has a public identifier used in its link, title, description, duration, location, type (group poll or sign-up sheet), visibility mode, access mode, optional deadline and opens-at time, auto-finalize switch, sign-up limits, status (Open / Closed / Finalized), "show on booking page" switch, an optional source event type, and — once a group poll is finalized — the resulting booking.
- **Proposed time**: A start and end belonging to a poll. On sign-up sheets it has a number of places.
- **Participant**: One person's row on one poll: name, email (unique per poll, case-insensitive), role (participant or co-organizer), a secret behind their personal link, an optional link to a Cal.diy account, whether and when they were invited, an optional comment.
- **Answer**: A participant's Yes / If need be / No for one proposed time. On sign-up sheets, a claim, tied to the booking it produced.
- **Pending answers**: Answers submitted under an existing email by an unrecognised visitor, held until confirmed through the emailed link or expired.
- **Poll activity entry**: Who did what on a poll and when.
- **Instance poll settings**: Feature on/off, limits, calendar-check switch, permitted internal calendar hosts.
- **Booking** (existing): The ordinary Cal.diy booking produced by finalizing or by a claim, referencing its poll.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can create a poll with three proposed times and have its link ready to share in under one minute.
- **SC-002**: A first-time participant with no account can answer a five-time poll in under one minute on a phone.
- **SC-003**: Fewer than 2% of polls contain a duplicate participant (the same person on two rows), against a 23% baseline in the other tools partners use today.
- **SC-004**: In every finalized poll, the organizer retypes nothing: one confirmation produces a booking with calendar event, video link (where the location calls for one) and emails to all selected attendees.
- **SC-005**: Under the reference load of 400 participants claiming within two minutes of a sheet opening, zero times receive more claims than allowed, zero participants hold more times than allowed, and 95% of claim attempts get their definite accepted/refused answer in under 300 ms.
- **SC-006**: In Hidden and Anonymous polls, an examination of everything delivered to a participant's device finds zero names, emails, answers or comments they are not entitled to; in all polls it finds zero information about the organizer's calendar and zero email addresses of other participants.
- **SC-007**: Zero cases in testing where a person gains access to another participant's row, a co-organizer's abilities, or another user's poll by knowing an email address, altering a request, or guessing a link.
- **SC-008**: The calendar check reads valid subscription links from Google, iCloud, Outlook, Nextcloud, Fastmail and Proton in at least 95% of attempts, and in testing never retrieves or reveals content from a non-public destination that the admin has not permitted.
- **SC-009**: A poll that the owner has not chosen to show on their booking page cannot be discovered by any means other than its link or an invitation.
- **SC-010**: At least half of the design partners who run a separate poll tool today stop using it for new polls during the beta.

## Assumptions

**Scope**

- Out of scope for this version: recurring polls, ranked-choice voting, automatic time-finding across participants' calendars, collective or round-robin team events, public programmatic (API v2) access to polls, and paid polls.
- Dates in the PRD (beta 2027-04-05, GA 2027-05-10) are delivery targets, not requirements of this specification.
- No project constitution has been ratified (`.specify/memory/constitution.md` is still the blank template), so no constitutional constraints were applied.

**Open questions in the PRD, resolved**

- Auto-finalize does not apply to sign-up sheets; they only close at the deadline (PRD's current answer).
- The "If need be" label is not configurable per poll; alternative wording is handled through translation.
- No free-text "organisation" field on the answer form in this version; export columns are name, email, answers, comment.
- Duplicating a poll does not copy the invite list by default; the owner can opt in, and no emails are sent by duplication.
- Participants see times in their browser's time zone with a switcher; pinning a single zone per poll is deferred.

**Decisions where the PRD's proposed design conflicts with its own goals or with safe operation.** Nobody was available to consult, so each was resolved in favour of the PRD's stated goals (G2, G4–G7) and of protecting participants, organizers and the instance. Each deserves a look from the PRD's authors before planning.

- **Returning by email (PRD §6.3.4, §8.3).** The PRD moves a browser onto an existing row as soon as its email is typed. Email addresses are not secrets, so anyone could overwrite another person's answers, read their row in a Hidden poll, cancel their sign-up bookings, or — by typing a co-organizer's address — take over management of the poll and book on the owner's calendar. This spec keeps "no second row" (G2) but requires proof of control of the mailbox first: the answers are held and applied when the emailed link is opened (FR-009–FR-011). Signed-in users with a verified matching email skip that step. Cost: one extra click for a returning participant on a new device.
- **Invited-only by typed email (PRD §6.3.5, §8.3).** For the same reason, typing an invited address does not grant access; the invitation is re-sent instead. The refusal message is identical for invited and non-invited addresses so the invite list cannot be probed (FR-018).
- **One payload, visibility as a display mode (PRD §8.2).** Sending every participant's name, email, answers and the owner's calendar conflicts ("Conflicts with: Dentist") to every browser and hiding parts on screen contradicts G5 and G7: anyone can read what their browser received. This spec requires that each viewer is only sent what they may know (FR-020, FR-021). The instant "View as participant" preview that the designs depend on is unaffected, because organizers legitimately hold the full data (FR-023). Other participants' emails are not shown to participants in any mode.
- **Conflict details for co-organizers (PRD §8.2).** Co-organizers are often account-less and identified by an emailed link; they see that a time conflicts but not the owner's event titles or calendar names. Only the signed-in owner sees those (FR-022).
- **One save shape including `role` (PRD §8.4).** If a participant's own save may carry a role, a participant can make themselves co-organizer. Role and email changes are restricted to organizers and enforced on the server side (FR-016, FR-025, FR-026).
- **Calendar check reaching the instance's own network and echoing what it received (PRD §6.4.4, §9.1).** As written, anyone holding a poll link — signed in or not — could make the server fetch any internal address and read back the first 300 characters, turning the feature into a window onto the instance's private network. This spec refuses non-public destinations by default, lets the instance admin explicitly permit named internal hosts (so Graz's Nextcloud works once listed), re-checks every redirect, and shows the 300-character preview only for public destinations (FR-043, FR-045, FR-050). Cost: Graz's admin must add one host name, and professors pasting the wrong internal URL get a plain-language reason rather than a content preview.
- **"Vote on a time" on the public page vs. unlisted polls (PRD §6.8.1 vs. G6).** Showing every open poll created from an event type would publish, for example, Brightwater's candidate polls on the consultant's public page. The link is therefore a per-poll opt-in, off by default, and not offered for invited-only polls (FR-048). Harbourside switches it on.
- **Capacity under load (PRD §8.6 vs. G4, §6.7.6).** The PRD describes checking the counts and then booking; under Westbrook's launch load that sequence can hand out the same place twice. This spec states the outcome that must hold under simultaneous claims (FR-038) and leaves the mechanism to planning. The 300 ms target applies to the participant's definite accepted/refused answer and the booking shown on the confirmation screen; delivery of the calendar event and emails may complete shortly afterwards.
- **Who is recorded as actor (PRD §11).** Recording the owner as the actor when a co-organizer finalizes would make the owner's history say they did something they did not. History records the actual actor acting on the owner's behalf, and the owner is notified (FR-053).
- **Personal link in the address (PRD §8.3).** Kept, but the secret is removed from the address once the browser is remembered, is never sent to other viewers, and can be reset by organizers (FR-012, FR-013), since these links also carry co-organizer powers.
- **Embed (PRD §9.4).** The embed offers the participant experience only, so a third-party page cannot frame the management controls (FR-049).

**Additions beyond the PRD's settings**

- An optional "opens at" time for sign-up sheets (FR-002) is included because Westbrook's primary ask is a sheet that "goes live at 19:00" and the PRD defines no way to do that other than sending the link at that moment.
- Rate limits on signed-out actions, plain-text handling of user-supplied text, formula-safe export and no-index poll pages (FR-051, FR-055, FR-008, FR-048) are standard protections for pages reachable without an account.

**Other defaults chosen**

- A poll needs at least one proposed time; 3–10 is the recommended range and 10 the maximum.
- A participant has one comment, stored with their row.
- Anyone with the link can view a poll (subject to its visibility mode); "Who can answer" restricts answering only. Organizers who need confidentiality use Hidden.
- Booking questions copied from an event type are asked on the answer form for group polls (optional there, so they never block finalizing) and when claiming on sign-up sheets.
- The owner is the host of every poll booking and is not a participant row unless they add themselves.
- Held (unconfirmed) answers expire after 24 hours; the deadline reminder is sent 24 hours ahead.
- When the feature is switched off, poll data is retained and becomes available again when it is switched back on.
- Existing Cal.diy capabilities are relied on as they are: bookings and cancellations, connected calendars and conferencing apps, the ICS-feed calendar connection, transactional email, webhooks, booking history, feature switches, the embed snippet, and the instance's existing protections for outbound requests.
