# Feature Specification: Meeting Polls

**Feature Branch**: `001-meeting-polls` (not created; see Assumptions)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the Meeting Polls PRD (find a time with a group): organizers propose times, participants answer Yes / If need be / No without an account, finalizing books one Cal.diy booking; sign-up sheets let participants claim times; calendar-link pre-fill; co-organizers; visibility modes; instance flag and limits."

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. Each one can be built, tested and shipped on its own.
  P1 stories together form the MVP for beta: group polls that an organizer can share, answer and book.
-->

### User Story 1 - Organizer creates a group poll and shares it (Priority: P1)

A Cal.diy user creates a poll with a title, description, duration, location and 3 to 10 proposed times, then shares a single link. The poll can also be created from an existing event type, which copies its duration, location and booking questions.

**Why this priority**: Nothing else in the feature works until a poll exists and has a shareable link. This is goal G1 (create and share in under a minute).

**Independent Test**: Sign in as an owner, create a poll with 3 proposed times from the poll editor, and confirm the poll page URL is shown and opens for an anonymous visitor.

**Acceptance Scenarios**:

1. **Given** a signed-in owner on the poll editor, **When** they enter a title, a duration, a location and 3 proposed times and save, **Then** the poll is created with status Open and the page shows the link `/poll/<pollUid>`.
2. **Given** an owner with 10 proposed times, **When** they try to add an 11th, **Then** the editor refuses it and explains the 10-time limit.
3. **Given** an owner on an event type's menu, **When** they choose "Create poll from this event type", **Then** the editor opens with the title, duration, location and booking questions prefilled from that event type.
4. **Given** a proposed time outside the owner's availability, **When** the owner adds it, **Then** it is accepted and marked visually as outside availability.

---

### User Story 2 - Participant answers without an account and can come back (Priority: P1)

Anyone with the poll link opens it, enters a name and email, chooses Yes / If need be / No for each proposed time, and saves. Later, from the same or another device, they can change their answers. Saving again with the same email updates the existing row and never creates a duplicate.

**Why this priority**: Answering without an account is the core participant experience (G2). Duplicate votes were the most-cited problem in partner research (23% of polls).

**Independent Test**: Open the poll link in a private window, answer and save, then open the link on a second browser, save with the same email in different case, and confirm the poll shows one row for that person with the newer answers.

**Acceptance Scenarios**:

1. **Given** an anonymous visitor on an open poll, **When** they enter name and email, choose an answer for every time, and save, **Then** a participant row is created with those answers and the browser is remembered as that participant.
2. **Given** a participant who saved from one browser, **When** they open the link from another browser and save with the same email (any letter case), **Then** their answers replace their earlier answers on the same row and the new browser is remembered as that participant.
3. **Given** a participant with a remembered browser or a personal link, **When** they view the poll, **Then** they see an "Edit my answers" action on their own row.
4. **Given** a signed-in Cal.diy user, **When** they answer, **Then** their account email is used without retyping it and their row is linked to their account.
5. **Given** a poll whose deadline has passed, **When** a participant tries to save, **Then** the save is refused and the poll shows as closed to answers.

---

### User Story 3 - Organizer finalizes a group poll into one booking (Priority: P1)

The owner (or a co-organizer) picks the winning time. Cal.diy shows everyone who answered Yes or If need be for that time, lets them adjust the list, and on confirm creates one accepted booking on the owner's calendar with the poll's title, description, location and those attendees. The poll then shows as Finalized and stops accepting answers.

**Why this priority**: This is the payoff of the feature (G3). Without it, organizers still retype the winning time into Cal.diy by hand.

**Independent Test**: Create a poll with three participants answering Yes for one time, finalize that time, and confirm exactly one booking exists on the owner's calendar with those attendees, the poll shows Finalized with the booked time, and new answers are refused.

**Acceptance Scenarios**:

1. **Given** an open group poll with answers, **When** the owner clicks "Book this time" on a column, **Then** a confirmation dialog lists everyone who answered Yes or If need be for that time.
2. **Given** the dialog is open, **When** the owner unticks one attendee and adds an extra name and email, **Then** the booking is created with only the ticked attendees plus the extra one.
3. **Given** the owner confirms, **When** the booking is created, **Then** it appears on the owner's bookings with the poll's title, description and location, goes through the usual calendar, video and confirmation email behavior, and is accepted even if the source event type normally requires confirmation.
4. **Given** a finalized poll, **When** any participant opens it, **Then** the booked time is shown at the top and answer editing is disabled.
5. **Given** the owner wants a time that was not proposed, **When** they choose "Book another time" and enter one, **Then** the booking is created at that time and the poll is finalized the same way.

---

### User Story 4 - Organizer invites people and restricts who can answer (Priority: P2)

The owner pastes a list of email addresses (one per line, or CSV with name and email). Each invitee receives an email with a personal link and gets a participant row in advance. The owner can switch a poll to "Invited people only", so that answers are accepted only from invited addresses.

**Why this priority**: Invitations solve the "two Frau Leitners" problem and the committee and panel-interview use cases, but a poll is usable without them through the plain link.

**Independent Test**: Invite two addresses to a poll, confirm each receives one email with a personal link, switch the poll to Invited people only, and confirm an address that is not invited is refused with the specified message.

**Acceptance Scenarios**:

1. **Given** a CSV with two name and email rows, **When** the owner invites them, **Then** two participant rows are created with no answers and two invitation emails are sent, each with its own personal link.
2. **Given** a poll set to Invited people only, **When** a visitor saves with an email that is not on the invite list, **Then** the save is refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."
3. **Given** an invitee who opens the plain poll link and saves with their invited email, **When** they save, **Then** their answers go to their invited row, not a new one.
4. **Given** a poll set to Anyone with the link, **When** the owner invites someone, **Then** the invitation still works and the plain link stays open to everyone.

---

### User Story 5 - Sign-up sheet with capacity and per-person limits (Priority: P2)

For sign-up sheets, each proposed time has a capacity (1 to 50 people) and each participant may claim up to a set number of times (1 to 10). A participant claims a time by choosing it and saving, which immediately creates a booking for them on the owner's calendar and sends the normal confirmation email. Unclaiming cancels that booking and frees the place.

**Why this priority**: Parent–teacher conferences, office hours and thesis slots are the second core use case and the main load case (Westbrook launch at 19:00).

**Independent Test**: Create a sign-up sheet with one time of capacity 2, have three visitors claim it, and confirm exactly two bookings exist, the third sees the time as Full, and unclaiming one frees the place for the third.

**Acceptance Scenarios**:

1. **Given** a sign-up time with capacity 3 and 2 claims, **When** the sheet is shown, **Then** the time displays "1 of 3 left".
2. **Given** a time with no places left, **When** a participant tries to claim it, **Then** the claim is refused and the time shows as Full.
3. **Given** a participant who has reached their per-person limit, **When** they view the sheet, **Then** the remaining times are disabled for them.
4. **Given** a successful claim, **When** it completes, **Then** a booking exists for that participant at that time on the owner's calendar, a confirmation email is sent, and the confirmation screen shows the booking.
5. **Given** a participant with a claimed booking, **When** they choose "Unclaim", **Then** the booking is cancelled through the normal cancellation path and the place is free again.
6. **Given** a sign-up time whose slot is already in the owner's calendar as busy, **When** someone claims it, **Then** the claim still succeeds, because the owner chose the time for this purpose.

---

### User Story 6 - Participant pre-fills answers from their calendar (Priority: P2)

Next to their answer row, a participant can paste a calendar subscription link (Google secret iCal, iCloud public calendar, Outlook published ICS, or a Nextcloud, Fastmail or Proton export). Cal.diy reads the calendar once, marks proposed times that overlap busy events as No and the rest as Yes, and lets the participant review before saving. The link is not stored.

**Why this priority**: It reduces effort for participants and is a differentiator over Doodle, but a poll works fully without it.

**Independent Test**: Paste a valid ICS feed that has one event overlapping one of three proposed times, confirm the overlapping time is pre-filled No, the others Yes, and that the link is absent from the stored poll data afterwards.

**Acceptance Scenarios**:

1. **Given** a valid calendar link with one busy event overlapping proposed time 2, **When** the participant runs the check, **Then** time 2 is pre-filled No and the other times Yes, and nothing is saved until the participant saves.
2. **Given** a `webcal://` link, **When** it is submitted, **Then** it is fetched over HTTPS and treated like any other link.
3. **Given** a link that redirects, **When** it is fetched, **Then** the redirect is followed and the calendar is read from the final address.
4. **Given** a link that returns a web page instead of a calendar, **When** the check runs, **Then** the dialog says "We couldn't read this as a calendar" and shows the first 300 characters of what was received.
5. **Given** a calendar on the instance's own network, **When** it is checked from the instance, **Then** it can be read.
6. **Given** the instance admin has switched Check against my calendar off, **When** a participant opens the check, **Then** the option is not offered.
7. **Given** a signed-in Cal.diy user, **When** they tick "Use my connected calendars", **Then** their connected calendars are used for the pre-fill instead of a link.

---

### User Story 7 - Co-organizers help run the poll without an account (Priority: P2)

The owner or a co-organizer makes any participant row a co-organizer. That person gets an email and can then manage the poll from the poll page through their personal link or remembered browser, with the same powers as the owner except deleting the poll. The owner can remove co-organizer status, which returns the row to a normal participant.

**Why this priority**: Secretaries and assistants run polls for others (Graz committee polls). It depends on personal links and remembered browsers from US2 and US4.

**Independent Test**: Make a participant co-organizer, open the poll through that person's personal link, confirm the management panel opens and finalize works, then remove co-organizer status and confirm the panel no longer opens for them.

**Acceptance Scenarios**:

1. **Given** a participant row, **When** the owner chooses "Make co-organizer", **Then** the row shows a Co-organizer badge and the person receives an email saying the owner asked them to help.
2. **Given** a co-organizer, **When** they open the poll through their personal link or remembered browser, **Then** the management panel opens for them.
3. **Given** a co-organizer, **When** they try to delete the poll, **Then** the action is not offered to them.
4. **Given** a co-organizer, **When** they finalize a time, **Then** the booking is created on the owner's calendar, not theirs.
5. **Given** the owner chooses "Remove as co-organizer", **When** the change is saved, **Then** that person's panel access ends and their row is a normal participant row.

---

### User Story 8 - Visibility modes control what participants see (Priority: P2)

Each poll chooses one visibility mode: Everyone sees everything (default), Hidden (participants see only their own row and the per-time totals), or Anonymous (other rows show as "Participant 1…n"). The owner and co-organizers always see full details and can preview the poll as a participant with an instant toggle.

**Why this priority**: The Brightwater panel-interview case requires candidates not to see each other, and the Hidden mode is explicitly required by goal G7.

**Independent Test**: Create a Hidden poll with three answering participants, view it as a participant, and confirm only that participant's own row and per-time totals are present in what the participant receives.

**Acceptance Scenarios**:

1. **Given** a Hidden poll, **When** a participant views it, **Then** they see their own row and per-time totals only, and no other names, emails or answers are included in what they receive.
2. **Given** an Anonymous poll, **When** a participant views it, **Then** other rows show as "Participant 1", "Participant 2" and so on, with answers visible.
3. **Given** an owner viewing a Hidden poll, **When** they switch "View as participant" on and off, **Then** the grid changes immediately without a page reload.
4. **Given** a Hidden poll, **When** a participant opens the poll before answering, **Then** they see the proposed times and totals, and no other participant's row.

---

### User Story 9 - Deadline and automatic finalization (Priority: P3)

The owner can set an optional deadline. After it, answers close. For group polls, the owner can turn on Auto-finalize: at the deadline the time with the most Yes answers is booked, with ties broken by the earliest time. The owner receives a reminder before the deadline.

**Why this priority**: Useful for recurring school and club events, but organizers can finalize by hand.

**Independent Test**: Create a group poll with a deadline and Auto-finalize on, where two times tie on Yes answers, let the deadline pass, and confirm the earlier tied time is booked once and the poll is Finalized.

**Acceptance Scenarios**:

1. **Given** a deadline has passed and Auto-finalize is on, **When** the deadline task runs, **Then** the time with the most Yes answers is booked on the owner's calendar and the poll is Finalized.
2. **Given** two times tie on Yes answers, **When** auto-finalize runs, **Then** the earlier time is booked.
3. **Given** no time has any Yes answer at the deadline, **When** auto-finalize runs, **Then** nothing is booked, the poll is Closed, and the owner is notified.
4. **Given** a sign-up sheet with a deadline, **When** the deadline passes, **Then** claims stop and the sheet is Closed; no summary is sent to the owner.
5. **Given** the deadline is 24 hours away, **When** the reminder time arrives, **Then** the owner receives a deadline reminder email.

---

### User Story 10 - Discoverability from the booking page and embed (Priority: P3)

On the owner's public booking page, an event type that has at least one open poll created from it shows a "Vote on a time" link to the most recent open poll. Polls can also be embedded on another site through the existing embed snippet. Finalized polls link to their booking from the owner's bookings list.

**Why this priority**: Harbourside members find events from the captain's page; embedding is a convenience.

**Independent Test**: Create an open poll from an event type, open the owner's public page, and confirm the link appears under that event type and opens the poll. Finalize the poll and confirm the bookings list links to the booking.

**Acceptance Scenarios**:

1. **Given** an event type with an open poll created from it, **When** a visitor opens the owner's public page, **Then** a "Vote on a time" link appears under that event type and points to the most recent open poll.
2. **Given** no open poll exists for an event type, **When** the page is shown, **Then** no such link appears.
3. **Given** a finalized poll, **When** the owner opens their bookings list, **Then** the booking links to the poll it came from.
4. **Given** an embed of a poll, **When** it is loaded on another site, **Then** it shows the same poll content as the poll page under the same visibility rules.

---

### Edge Cases

- A participant saves with an email that matches a row created by an invitation, but in a different letter case: the row is matched case-insensitively and updated, not duplicated.
- Two saves from the same email arrive at nearly the same moment from two devices: only one row exists afterwards and the answers are those of the later save.
- A sign-up claim arrives for a time that becomes full a moment earlier from another participant: the claim is refused and the participant sees Full, with no over-allocation.
- Two claims for the last place arrive at the same moment: exactly one succeeds.
- An owner tries to finalize a time that has no Yes or If need be answers: the owner can still book it but the dialog warns that nobody has said yes.
- The owner's account is deleted: their polls are deleted with it. A participant row removed by the owner or a co-organizer has its sign-up claims cancelled through the normal cancellation path, so no claim is left orphaned.
- The owner unclaims a participant's sign-up booking from the owner side: this is treated the same as the participant's own unclaim (cancel through the normal path and free the place).
- A calendar link responds slowly or sends a very large body: the check stops after 10 seconds or 5 MB and shows the "couldn't read" message.
- A calendar link points to an address the instance cannot reach: the check fails with the "couldn't read" message and does not reveal network details beyond the first 300 characters of the response body.
- Times are shown in each participant's browser time zone; the booking itself is created in the owner's time zone.
- A poll is finalized while a participant is saving an answer: the final save is refused because the poll is no longer open.
- A poll has more than the maximum number of participants configured by the instance: new rows are refused with a clear message; existing rows can still be edited.
- The owner has reached the instance's maximum number of open polls: creating another is refused with a clear message.
- The instance admin turns the feature off: existing public poll links show a "This poll is no longer available" page and no new polls can be created; existing bookings made from polls are unaffected.
- A paid event type is used to create a poll: the poll is created, the editor shows a notice that bookings are free, and finalized or claimed bookings are not charged.

## Requirements *(mandatory)*

### Functional Requirements

**Creating and sharing polls**

- **FR-001**: A signed-in user MUST be able to create a poll with a title, optional description, duration, location, and 3 to 10 proposed times.
- **FR-002**: The system MUST allow a poll to be created from an existing event type, copying its duration, location and booking questions into the poll.
- **FR-003**: The system MUST show the owner a shareable link of the form `/poll/<pollUid>` once a poll is saved.
- **FR-004**: Proposed times MUST be selectable on a week view showing the owner's availability; times outside availability MUST be accepted and visibly marked.
- **FR-005**: Polls MUST NOT appear in any list, search or directory on the instance; they are reachable only by their link or an invitation.

**Poll settings**

- **FR-006**: Each poll MUST have exactly one type: Group poll or Sign-up sheet. Group poll is the default.
- **FR-007**: Each poll MUST have exactly one visibility mode: Everyone sees everything (default), Hidden, or Anonymous.
- **FR-008**: Each poll MUST have exactly one access setting: Anyone with the link (default) or Invited people only.
- **FR-009**: A poll MAY have an optional deadline (date and time). After the deadline, answers and claims MUST be refused.
- **FR-010**: Group polls MAY have Auto-finalize on or off (default off). Sign-up sheets MUST NOT have Auto-finalize.
- **FR-011**: Sign-up sheets MUST have a capacity per time from 1 to 50 (default 1) and a limit of times per participant from 1 to 10 (default 1).
- **FR-012**: A poll MUST be editable by its owner while it is Open. Changing proposed times after answers exist MUST warn the owner that existing answers for removed times will be discarded.

**Answering**

- **FR-013**: Any visitor with the poll link MUST be able to answer without signing in, by entering a name and an email address.
- **FR-014**: A participant's answer for each proposed time MUST be one of Yes, If need be, or No, and every time MUST have an answer before saving.
- **FR-015**: Email addresses MUST be compared case-insensitively. Saving with an email that already has a row on the poll MUST update that row and MUST NOT create a second row.
- **FR-016**: After a participant saves, the browser MUST be remembered as that participant so they can edit their answers later without an account.
- **FR-017**: Each participant MUST be able to change their own answers at any time while the poll is open.
- **FR-018**: On Invited people only polls, answers MUST be accepted only from email addresses on the invite list. Other saves MUST be refused with the message "This poll is for invited people. Use the link from your invitation, or ask the organizer."
- **FR-019**: A signed-in Cal.diy user MUST have their account email used automatically, and their row MUST be linked to their account.
- **FR-020**: A participant MAY leave an optional comment, which is shown with their row.

**Invitations**

- **FR-021**: The owner or a co-organizer MUST be able to invite people by pasting email addresses (one per line) or a CSV with name and email columns.
- **FR-022**: Each invitation MUST send an email containing a personal link that identifies that invitee, and MUST create their participant row in advance with no answers.
- **FR-023**: The share dialog MUST offer the plain poll link and a printable QR code of it.

**Calendar check**

- **FR-024**: A participant MUST be able to submit a calendar subscription link; the system MUST accept Google secret iCal, iCloud public calendar, Outlook published ICS, Nextcloud, Fastmail and Proton export links, and `webcal://` addresses.
- **FR-025**: The system MUST mark each proposed time as busy (pre-fill No) if it overlaps a busy event, and as free (pre-fill Yes) otherwise. The result MUST be pre-filled only; nothing is saved until the participant saves.
- **FR-026**: The submitted link MUST NOT be stored after the check completes.
- **FR-027**: When the calendar cannot be read, the system MUST show "We couldn't read this as a calendar" with the first 300 characters of the response body received.
- **FR-028**: The calendar fetch MUST follow redirects, MUST time out after 10 seconds, and MUST stop reading after 5 MB.
- **FR-029**: Calendar links on the instance's own network MUST be readable.
- **FR-030**: The calendar check MUST be available to participants who are not signed in and to signed-in users; signed-in users MAY instead use their connected calendars.
- **FR-031**: The instance admin MUST be able to switch the calendar check off, and when it is off the option MUST NOT be offered.

**Co-organizers**

- **FR-032**: The owner or a co-organizer MUST be able to make any participant row a co-organizer, which MUST send that person an email.
- **FR-033**: A co-organizer MUST be able to do everything the owner can do on the poll except delete the poll, including editing any row, inviting, finalizing, and making or removing co-organizers.
- **FR-034**: Co-organizer access MUST be granted only through that person's personal link or remembered browser for that poll.
- **FR-035**: The owner or a co-organizer MUST be able to remove co-organizer status from a row, which returns the row to a normal participant row.

**Editing rows**

- **FR-036**: A participant MUST be able to change only their own row. The owner and co-organizers MUST be able to change any row, including name, email, answers, comment, role, and removal.

**Visibility**

- **FR-037**: In Everyone sees everything polls, every participant MUST see every row with names and answers.
- **FR-038**: In Hidden polls, a participant MUST receive only their own row and the per-time totals of Yes, If need be and No; the server MUST NOT send other participants' names, emails or answers to them.
- **FR-039**: In Anonymous polls, other rows MUST be shown as "Participant 1" through "Participant n" with their answers, and their names and emails MUST NOT be sent to participants.
- **FR-040**: The owner and co-organizers MUST always see full details, and MUST be able to switch to a participant view of the poll without a page reload.

**Owner privacy**

- **FR-041**: Participants MUST see the proposed times and nothing else about the owner's schedule. Conflicts with the owner's calendar MUST be sent only to the owner and co-organizers.

**Finalizing group polls**

- **FR-042**: The owner or a co-organizer MUST be able to book any proposed time, or any other time they enter, as the poll's final time.
- **FR-043**: Before booking, the system MUST show the attendee list: everyone who answered Yes or If need be for that time, with the option to untick people and add extra attendees by name and email.
- **FR-044**: On confirmation, the system MUST create exactly one booking on the owner's calendar with the poll's title, description and location and the selected attendees, through the same booking path as any other booking, so calendar sync, video conferencing and confirmation emails behave as usual.
- **FR-045**: The booking created by finalizing MUST be accepted, even if the source event type normally requires confirmation.
- **FR-046**: After finalizing, the poll MUST show as Finalized with the booked time at the top, MUST refuse new answers, and MUST link to the resulting booking.
- **FR-047**: Finalizing a poll MUST NOT be possible twice; a second attempt MUST be refused.
- **FR-048**: A finalized booking MUST NOT be blocked by the owner's availability or minimum notice rules, because the group has agreed to the time.

**Sign-up sheets**

- **FR-049**: Each time on a sign-up sheet MUST show its free places, such as "2 of 3 left", and MUST show as Full when no places remain.
- **FR-050**: A participant MUST be able to claim a time. A successful claim MUST create a booking for that participant at that time on the owner's calendar and send the normal booking confirmation email.
- **FR-051**: The system MUST never allow more claims on a time than its capacity, even when several claims arrive at the same moment.
- **FR-052**: The system MUST never allow a participant to hold more claims than their per-participant limit.
- **FR-053**: Sign-up claims MUST NOT be blocked by the owner's availability or busy times for that time.
- **FR-054**: A participant MUST be able to unclaim one of their times. Unclaiming MUST cancel the booking through the normal cancellation path and free the place.
- **FR-055**: A claim MUST answer within 300 milliseconds at the 95th percentile at the Westbrook launch load.

**Deadlines and automatic finalization**

- **FR-056**: At the deadline, a poll MUST close to answers. Sign-up sheets MUST close to claims.
- **FR-057**: When Auto-finalize is on for a group poll, the system MUST book the proposed time with the most Yes answers at the deadline, breaking ties by the earliest time, and MUST set the poll to Finalized.
- **FR-058**: If no proposed time has any Yes answer at the deadline, the system MUST book nothing, set the poll to Closed, and notify the owner.
- **FR-059**: The owner MUST receive a deadline reminder email before the deadline.

**Booking page and embed**

- **FR-060**: On the owner's public booking page, an event type with at least one open poll created from it MUST show a "Vote on a time" link to the most recent open poll.
- **FR-061**: A poll MUST be embeddable on another site with the existing embed approach, showing the same content and visibility rules as the poll page.

**Notifications**

- **FR-062**: The system MUST send emails for: poll invitation (with personal link and optional organizer message), the participant's personal link after first answering, co-organizer appointment, poll finalized (with the booked time and a calendar attachment), and the owner's deadline reminder.

**Instance controls and limits**

- **FR-063**: The instance admin MUST be able to turn the whole feature on or off. When off, no polls can be created and existing poll links show a "This poll is no longer available" page.
- **FR-064**: The instance admin MUST be able to set the maximum number of open polls per user (default 50) and the maximum number of participants per poll (default 500).
- **FR-065**: The feature MUST be on for new installs and for existing installs when upgraded, unless the admin has turned it off.

**Audit and activity**

- **FR-066**: Bookings created by finalizing or claiming MUST record the owner as the acting user, the source as the web app, and the poll identifier in the booking history.
- **FR-067**: Unclaiming MUST record the participant as the actor.
- **FR-068**: The poll MUST show an activity log to the owner and co-organizers: row created, answers changed, comment added, co-organizer added or removed, and finalized, each with the participant's name and time.

**Paid event types**

- **FR-069**: A poll created from a paid event type MUST book without payment, and the editor MUST show a notice that bookings from the poll are free.

**Data and export**

- **FR-070**: The owner and co-organizers MUST be able to export the poll's answers as a CSV file.
- **FR-071**: The owner MUST be able to duplicate a poll, which copies its settings and proposed times and its invite list, but not answers, claims or the finalized state.
- **FR-072**: The owner MUST be able to delete a poll; a co-organizer MUST NOT be able to.

### Key Entities *(include if feature involves data)*

- **Poll**: A time-finding request owned by one user. Has a type, visibility, access setting, optional deadline, optional source event type, status (Open, Finalized, Closed) and, once finalized, the booking it produced.
- **Proposed time**: One candidate start and end for a poll. For sign-up sheets it also carries capacity and the claims made on it.
- **Participant row**: A person on a poll, with a name, a lower-case email, a role (participant or co-organizer), an optional link to a Cal.diy account, optional comment, and an invite timestamp if invited. Unique per poll by email. Has a private access credential used by personal links and remembered browsers.
- **Answer**: One participant's answer (Yes, If need be, No) for one proposed time. For a sign-up claim, also the booking created for it.
- **Booking**: An existing Cal.diy booking, created by finalizing or claiming. Not a new kind of record.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can create a poll with 3 proposed times and copy its link in under 60 seconds, measured in a usability session with five organizers who have not seen the feature.
- **SC-002**: A participant with no account can answer a poll in under 60 seconds, from a phone, on first attempt, in at least 90% of usability sessions.
- **SC-003**: Across tests with 1,000 simulated answer saves, duplicate participant rows for the same email on the same poll occur in 0 cases.
- **SC-004**: Finalizing a poll results in exactly one booking on the owner's calendar, with every selected attendee listed, in 100% of tests.
- **SC-005**: In 1,000 concurrent claim attempts for a sign-up sheet with capacity 50, no more than 50 claims are ever granted and no participant ever receives more claims than their limit.
- **SC-006**: Under the Westbrook launch load profile (about 400 families in the first two minutes), 95% of claim requests complete in under 300 milliseconds.
- **SC-007**: In a Hidden poll, no participant-facing response contains another participant's name, email or individual answer, verified across all participant endpoints in 100% of tests.
- **SC-008**: A calendar link from a common provider (Google, iCloud, Outlook, Nextcloud, Fastmail, Proton) pre-fills the correct answers for a test calendar in at least 95% of checks.
- **SC-009**: The share of polls with a duplicate participant falls from the 23% baseline to under 2% within 90 days of general availability.
- **SC-010**: Participant-facing responses contain no information about the owner's calendar beyond the proposed times, verified in 100% of tests.

## Assumptions

Reasonable defaults chosen where the PRD and this request left details open. Each is a decision recorded for planning and review; none is a clarification marker.

**Scope and sources**

- The source of truth is the Meeting Polls PRD (status Approved for build, last updated 2026-12-07). This specification covers all of its user-facing behavior for v1 (web app, public poll API, embed). API v2 endpoints are out of scope for v1.
- Out of scope for v1: recurring polls, ranked-choice voting, automatic time finding across participants' calendars, collective or round-robin team events, and paid polls. Paid event types book without payment (FR-069).
- Polls are a new feature; existing bookings, event types and webhooks are unchanged. Webhooks keep their existing trigger types; poll bookings carry the poll identifier in their metadata (no new trigger types in v1).

**Decisions on the PRD's open questions**

- **Auto-finalize for sign-up sheets (PRD §13.1)**: Decided no. Sign-up sheets only close at the deadline and do not send a summary to the owner.
- **Configurable "Maybe" label (PRD §13.2)**: Decided no per-poll label in v1. The middle answer uses the localized "If need be" wording in every locale; custom wording is deferred to future work.
- **Organisation column in CSV export (PRD §13.3)**: Decided no free-text organisation field in v1. Brightwater's client-company column is deferred to future work; the CSV export contains name, email, role and answers.
- **Duplicating a poll copies the invite list (PRD §13.4)**: Decided yes, the invite list (names and emails, with fresh private access credentials) is copied, but answers, claims and finalized state are not. This supports Westbrook's termly reuse.
- **Time zones (PRD §13.5)**: Decided participants see times in their browser time zone with a switcher (as in the PRD). The organizer cannot pin a zone for a poll in v1; the booking uses the owner's time zone as any booking does. Pinning is deferred to future work.

**Decisions that resolve gaps or tensions in the PRD**

- **Owner calendar privacy vs conflict badges**: The PRD sends conflict badges in the same payload as the poll page. Decided that conflicts are included only for owners and co-organizers (FR-041), so the organizer's schedule never reaches participants (G5).
- **Hidden and Anonymous are enforced on the server**: The PRD describes visibility as a display mode over a single payload. Decided that the server filters what each viewer receives (FR-038, FR-039), so hiding rows in the interface alone is not accepted, because it would leak names and answers to anyone who inspects the response (G7).
- **Auto-finalize with no Yes answers**: The PRD does not say. Decided to book nothing and close the poll, then notify the owner (FR-058). Booking an unanswered time would contradict G3 and the group's agreement.
- **Sign-up claims ignore owner availability**: Taken directly from the PRD (FR-053). Claims still reject busy times that are already taken by other claims and full times.
- **Calendar links on the instance's network**: The PRD requires reading calendars on the instance's own network (FR-029). Decided that the check reads a calendar feed only, returns to the visitor only the busy/free result or the 300-character preview, and must pass the outbound-request review listed under Risks below.
- **Sign-up booking confirmations**: Sign-up bookings use the normal confirmation email as the participant's receipt (FR-050). They are created as accepted, consistent with finalize (FR-045).
- **Invitation email and first answer email**: The PRD asks for both an invitation with a personal link and a "your personal link" email after first answering. Decided to send the second only to participants who answered without an invitation, to avoid two emails with the same link.
- **Owner deletion**: The PRD cascades on owner deletion. Decided that when an owner account is deleted, their polls are deleted and any bookings already created stay as normal bookings.
- **Deadline and sign-up claims**: At the deadline claims stop; existing claims remain.
- **Limits**: Maximum open polls per user and maximum participants per poll apply as instance-wide defaults (FR-064). A newly created poll that would exceed the participant limit is refused at invite or answer time, not at poll creation.
- **Concurrency**: Capacity and per-person limits are enforced under concurrent writes (FR-051, FR-052). The exact mechanism is left to planning.
- **Pre-existing duplicate rows**: The system never creates duplicate rows (FR-015), so duplicates can only come from a data problem. Decided that v1 does not merge them automatically; the owner can delete one row.

**Risks and items for review before beta**

- **Outbound fetch for calendar check**: The calendar check fetches owner-supplied and participant-supplied addresses, including internal network addresses. Redirects are followed and response size is bounded. Reviewers should confirm that only the calendar fetch path can reach internal addresses, that the request carries no Cal.diy credentials, and that the instance admin switch (FR-031) can disable it. This is a security review item, not a settled design.
- **Personal links and cookies**: Personal links and remembered browsers are bearer credentials. A leaked personal link grants full participant rights for that row (or co-organizer rights if the row is co-organizer). Credentials should be unguessable and revocable by the owner.
- **Sign-up load**: The Westbrook load target (SC-006) is a requirement for planning and load testing, which the PRD schedules for 2027-03-26.
- **Paid event types**: Bookings from a paid event type go through without payment. This must be shown to the owner in the editor (FR-069).

**Dependencies on existing features**

- Existing calendar connections (for conflicts and "Use my connected calendars"), the ICS Feed calendar app's feed reader (for the calendar check), the booking path (for finalize and claim), the booking cancellation path (for unclaim), existing booking emails and calendar invitations, the embed snippet, the public booking page, and the instance feature list (for the on/off flag) are reused and not changed in behavior.
- Localization: all new user-facing text is added to the English translation file and is available in the existing languages through the normal translation process.
