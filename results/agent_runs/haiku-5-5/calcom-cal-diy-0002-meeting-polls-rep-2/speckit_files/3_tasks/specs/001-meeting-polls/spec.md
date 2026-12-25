# Feature Specification: Meeting Polls

**Feature Branch**: `001-meeting-polls` (no git branch created in this step; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Meeting Polls — find a time with a group" (Product Requirements Document, approved for build, last updated 2026-12-07). Group polls where an organizer proposes times and participants answer Yes / If need be / No, sign-up sheets where participants claim one time each, answering without an account, calendar-based pre-fill, and co-organizers without an account.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organizer runs a group poll and books the winning time (Priority: P1)

A signed-in Cal.diy user (the owner) creates a group poll with a few proposed times and shares one link. Participants open the link, enter their name and email, and answer Yes / If need be / No for each time. The owner then books one time with one action. The booking is a normal Cal.diy booking on the owner's calendar, with the people who can attend added as attendees.

**Why this priority**: This is the core value of the feature. Every other story builds on it. Without it, a group cannot agree on a time inside Cal.diy.

**Independent Test**: Create a poll with three proposed times, have two people answer from two separate browsers without accounts, then finalize the best time. Verify that exactly one booking exists on the owner's calendar, that its attendees are the people who answered Yes or If need be for that time, and that the poll shows as finalized and no longer accepts answers.

**Acceptance Scenarios**:

1. **Given** a signed-in owner, **When** they enter a title, duration, location and three proposed times and save, **Then** the poll is created, its shareable link is shown, and all three times are listed.
2. **Given** a participant who has the poll link and no Cal.diy account, **When** they enter a name and email, pick an answer for each time and save, **Then** their answers are stored and their row appears in the results.
3. **Given** a poll with answers, **When** the owner clicks "Book this time" on a column, reviews the attendee list and confirms, **Then** exactly one booking is created on the owner's calendar with the poll's title, description and location, the selected people as attendees, and the booking status is accepted even when the event type normally requires confirmation.
4. **Given** a finalized poll, **When** any participant opens it, **Then** they see the booked time at the top and cannot change their answers.

---

### User Story 2 - Participants come back and change answers without creating duplicates (Priority: P1)

A participant can return later, from another device or after losing their personal link, and change their answers. Their answers are attached to the row that already exists for their email address, so the poll never lists the same person twice.

**Why this priority**: 23% of analysed polls contained a duplicate participant, the most-cited complaint in partner interviews. Duplicates make results unreliable, so this must work from the first release.

**Independent Test**: Save answers as "Jo@Example.org" from one browser, then save different answers as "jo@example.org" from a second browser. Verify that the poll has one row for this person, that it holds the second set of answers, and that the second browser can now edit it.

**Acceptance Scenarios**:

1. **Given** a participant row exists for an email address, **When** someone saves the poll with that address in any letter case, **Then** the answers are written to that existing row, no new row is created, and the browser is remembered as that participant.
2. **Given** a participant who has their personal link or a remembered browser, **When** they view the poll, **Then** their row shows an "Edit my answers" action that opens their answers for change.
3. **Given** an invited person who opens the plain poll link instead of their personal link, **When** they enter the email address they were invited with and save, **Then** their answers are attached to their invited row.
4. **Given** a poll whose access is "Invited people only", **When** someone saves with an email address that is not on the invite list, **Then** the save is refused with the message "This poll is for invited people. Use the link from your invitation, or ask the organizer." and no row is created.
5. **Given** a signed-in Cal.diy user, **When** they open a poll, **Then** their account email is used to recognise their row and they do not have to type it.

---

### User Story 3 - Participants see only what visibility settings allow, and the owner's schedule stays private (Priority: P1)

The owner chooses how much participants can see of each other's answers. Whatever the setting, participants never see other people's email addresses, and never see anything about the owner's calendar.

**Why this priority**: Privacy and visibility are part of the promise to organizers (for example, a Hidden panel-interview poll where candidates must not see one another). A leak here is a trust-breaking defect, so it is a P1 concern even though the rest of the grid is simple.

**Independent Test**: Create one poll for each visibility mode with two answering participants and an owner calendar event overlapping one proposed time. Sign in as a participant and as an anonymous visitor with a personal link, then check what each can see.

**Acceptance Scenarios**:

1. **Given** a poll set to "Everyone sees everything", **When** a participant views it, **Then** they see every row with names and answers, but no other participant's email address.
2. **Given** a poll set to "Hidden", **When** a participant views it, **Then** they see only their own row and the per-time totals (count of Yes, If need be and No per time), and no other names or answers.
3. **Given** a poll set to "Anonymous", **When** a participant views it, **Then** rows are labelled "Participant 1" to "Participant n" and show answers without names.
4. **Given** the owner's calendar has an event that overlaps a proposed time, **When** a participant or anonymous visitor views the poll, **Then** the event title, time and calendar name appear nowhere in the response or the page.
5. **Given** the owner or a co-organizer, **When** they use "View as participant", **Then** the grid switches to what a participant would see immediately, without a page reload, and switches back on request.

---

### User Story 4 - Owner invites people and shares the poll (Priority: P2)

The owner pastes a list of email addresses, or a CSV of name and email, and Cal.diy sends each person an invitation with their personal link and creates their row in advance. The owner can also copy the plain link or print a QR code.

**Why this priority**: Invitations make invited-only polls and committee scheduling possible. The plain link already gives basic sharing in P1, so invitations can follow.

**Independent Test**: Paste five addresses, including one duplicate and one malformed address. Verify that four distinct invitation emails are sent, each containing a personal link, that the malformed entry is reported and skipped, and that the duplicate produces one row.

**Acceptance Scenarios**:

1. **Given** a poll and a list of addresses, **When** the owner invites them, **Then** each distinct address receives one invitation email with its personal link, and each gets a participant row with no answers.
2. **Given** a CSV with "name,email" lines, **When** it is imported, **Then** the name is stored on each invited row and malformed lines are listed back to the owner without blocking the valid ones.
3. **Given** an address that is already invited, **When** the owner invites it again, **Then** no second row or second invitation is created.
4. **Given** the share dialog, **When** the owner opens it, **Then** it offers the plain poll link and a QR code that can be printed.

---

### User Story 5 - Co-organizers help run the poll without an account (Priority: P2)

The owner or a co-organizer marks a participant row as co-organizer. That person receives an email and can then manage the poll from the poll page through their personal link or remembered browser, with the same powers as the owner except deleting the poll.

**Why this priority**: A department secretary or club captain often runs the poll day to day. Without co-organizers, the owner has to do every step.

**Independent Test**: As the owner, mark a participant as co-organizer. Using only that participant's personal link in a fresh browser, edit a participant's answers, and finalize a time. Confirm the delete action is not offered to them.

**Acceptance Scenarios**:

1. **Given** a participant row, **When** the owner chooses "Make co-organizer", **Then** the row shows a "Co-organizer" badge and the person receives an email saying who asked them to help and which poll it is.
2. **Given** a co-organizer, **When** they open the poll through their personal link or remembered browser, **Then** the management panel opens for them, including editing any row, finalizing, inviting and exporting.
3. **Given** a co-organizer, **When** they view the poll, **Then** the delete action is not offered to them.
4. **Given** a co-organizer, **When** the owner or another co-organizer chooses "Remove as co-organizer", **Then** that row becomes a normal participant again and loses management access at once.

---

### User Story 6 - Sign-up sheets: each participant claims their own time (Priority: P2)

For a sign-up sheet, each proposed time has a capacity (1 to 50 people) and each participant may claim up to a set number of times (1 to 10). A participant claims a time and a booking for them is created immediately on the owner's calendar, with the normal confirmation email as their receipt. A participant can unclaim to free the place.

**Why this priority**: This is the second poll type and the main need of the school reference customer (parent–teacher conferences). It depends on the invitation and identity work in P1 and P2.

**Independent Test**: Create a sign-up sheet with three times, capacity 1 per time and limit 1 per participant. Have two participants claim the same time from separate browsers, then have one participant try to claim a second time. Verify that only one claim succeeds for the contested time, the other participant is told it is full, the first participant's other times are disabled, and the owner's calendar holds exactly one booking per successful claim.

**Acceptance Scenarios**:

1. **Given** a sign-up sheet, **When** a participant views it, **Then** each time shows its free places (for example "2 of 3 left") and full times are marked "Full".
2. **Given** a time with one free place, **When** two participants try to claim it at the same moment, **Then** exactly one claim succeeds and the other is told the time is full, with no over-allocation.
3. **Given** a participant who has reached their claim limit, **When** they view the sheet, **Then** the remaining times are disabled for them with a reason shown.
4. **Given** a successful claim, **When** it completes, **Then** a booking for that participant exists on the owner's calendar at that time, the normal confirmation email is sent, and the confirmation screen shows the booking.
5. **Given** a sign-up claim, **When** the owner's calendar already has a busy event at that time, **Then** the claim still succeeds, because sign-up bookings skip the owner's availability check.
6. **Given** a claimed time, **When** the participant chooses "Unclaim", **Then** their booking is cancelled through the normal cancellation path, the answer is removed, and the place becomes available to others.

---

### User Story 7 - Check against my calendar pre-fills answers (Priority: P2)

A participant pastes a calendar subscription link. Cal.diy reads the calendar once, marks the proposed times that overlap busy events as No and the others as Yes, and the participant reviews and saves. The link is not stored.

**Why this priority**: It removes most of the effort of answering and is a visible differentiator from paper and spreadsheet polls. It can ship after the core answering flow works.

**Independent Test**: Paste a valid subscription link for a calendar with one event overlapping the second of three proposed times. Verify that the second time is pre-filled as No, the other two as Yes, that the participant can change them before saving, and that the link is not present in the stored poll data afterwards.

**Acceptance Scenarios**:

1. **Given** a participant on a poll, **When** they choose "Check against my calendar" and paste a subscription link, **Then** the proposed times are pre-filled from the calendar's busy events and the participant can change any answer before saving.
2. **Given** a `webcal://` link, **When** it is pasted, **Then** it is treated the same as the equivalent `https://` link.
3. **Given** a link that redirects, **When** it is read, **Then** the redirect is followed and the calendar is still read.
4. **Given** a link that cannot be read as a calendar (for example a web login page), **When** the check runs, **Then** the dialog says "We couldn't read this as a calendar" and shows the first 300 characters of what was received, so the participant can see what went wrong.
5. **Given** a signed-in Cal.diy user, **When** they tick "Use my connected calendars", **Then** their connected calendars are used instead of a pasted link.
6. **Given** the instance administrator has switched "Check against my calendar" off, **When** a participant views the poll, **Then** the option is not shown and no calendar is fetched.

---

### User Story 8 - Deadlines close answers; group polls can book themselves (Priority: P2)

The owner can set an optional deadline. After it, answers are closed. For a group poll with "Auto-finalize at deadline" on, the time with the most Yes answers is booked automatically, with ties going to the earliest time. Sign-up sheets only close at the deadline.

**Why this priority**: It lets the owner stop chasing responses, and the school and club scenarios depend on it. It is less central than the manual flow.

**Independent Test**: Create a group poll with a deadline and auto-finalize on, with two times tied on Yes answers. Let the deadline pass. Verify that the earlier tied time is booked once, the poll is finalized, and later saves are refused.

**Acceptance Scenarios**:

1. **Given** a poll past its deadline, **When** a participant tries to save, **Then** the save is refused and the poll says answers are closed.
2. **Given** a group poll with auto-finalize on, **When** the deadline passes, **Then** the time with the most Yes answers is booked as in User Story 1, with ties resolved to the earliest time.
3. **Given** a sign-up sheet with a deadline, **When** the deadline passes, **Then** the sheet closes and no booking is created by the deadline itself.
4. **Given** the owner's deadline reminder setting, **When** the deadline is close, **Then** the owner receives a reminder email.

---

### User Story 9 - Owner checks conflicts and starts from an event type (Priority: P2)

When the owner picks proposed times, the week view shows their connected calendar events that overlap each time, labelled as conflicts. The owner can also start a poll from an existing event type, which copies its duration, location and booking questions.

**Why this priority**: Conflicts are what the owner needs to avoid booking a clash, and event-type start saves setup time for recurring sessions. Both support the owner's own work, not the participant's.

**Independent Test**: With one owner calendar event overlapping a proposed time, create a poll. Verify the time shows "Conflicts with" the event title in the owner's view only. Then create a second poll from an event type and verify its duration, location and booking questions match the event type.

**Acceptance Scenarios**:

1. **Given** a proposed time that overlaps an owner calendar event, **When** the owner or co-organizer views the poll, **Then** the time shows a "Conflicts with: <event title>" badge.
2. **Given** a proposed time outside the owner's availability, **When** the owner adds it, **Then** it is accepted and shown with a dashed outline.
3. **Given** an event type, **When** the owner chooses "Create poll from this event type", **Then** duration, location and booking questions are prefilled and remain editable.
4. **Given** an event type with a price, **When** a poll is created from it, **Then** the editor shows a notice that the poll books without payment.

---

### User Story 10 - Participants find open polls on the owner's booking page and embed them (Priority: P3)

When an owner has an open poll created from one of their event types, and has chosen to show it, the owner's public booking page shows a "Vote on a time" link under that event type. Owners can also embed a poll on their own site.

**Why this priority**: It serves the club case where members look for sessions on a captain's page. It is useful but not needed for the core poll to work.

**Independent Test**: Create a poll from an event type, turn on "Show on my booking page", and load the owner's public page. Verify the link appears under that event type and goes to the poll. Turn the option off and verify the link disappears.

**Acceptance Scenarios**:

1. **Given** an open poll created from an event type with "Show on my booking page" on, **When** a visitor opens the owner's public page, **Then** a "Vote on a time" link appears under that event type and points to the most recent open poll.
2. **Given** the option is off (the default), **When** a visitor opens the owner's public page, **Then** no poll link appears.
3. **Given** a finalized poll, **When** the owner opens their bookings list, **Then** the poll's booking links to the resulting booking.
4. **Given** an embed snippet for a poll, **When** it is placed on a third-party page, **Then** the poll appears in the embed frame and follows the same visibility and privacy rules as the poll page.

---

### Edge Cases

- A household shares one email address for several people: the first row is reused for all of them, so later saves overwrite earlier answers. Shared inboxes are not split in this version (see Assumptions).
- A participant changes their name on return: the row keeps the same email and gets the new name.
- Two people claim the last free place at the same moment: exactly one succeeds; the other sees "Full".
- A participant has reached their claim limit and tries a claim through an old tab: the claim is refused and nothing is booked.
- The owner finalizes a time the group did not propose ("Book another time"): this is allowed and the booking is made for that time.
- Finalize is chosen with no attendees selected: the booking is made for the owner alone, and the owner is shown a warning first.
- Auto-finalize at the deadline with no Yes answers at all: no booking is created, the poll closes, and the owner is emailed that nothing was booked.
- A calendar link points at a private network address: it works when the instance administrator has enabled the check, and is refused with the standard message when it has not.
- A calendar link returns more than 5 MB or takes longer than 10 seconds: the check fails with "We couldn't read this as a calendar", and the preview is shown when any body was received.
- An invitation list line has an invalid address: that line is reported and the rest are still invited.
- The owner's event type is deleted after a poll was created from it: the poll keeps its copied settings and loses the link to the event type.
- The owner deletes a poll that already produced a booking: the booking stays on the calendar; only the poll is removed.
- The owner or a co-organizer tries to remove the owner's own row as co-organizer or delete the owner: this is refused.
- A poll reaches its participant limit: new participants are refused with a clear message, and existing participants can still change their answers.
- The owner already has the maximum number of open polls: creating another is refused with a clear message.
- A poll link that does not exist and a poll that exists but is not accessible return the same "not found" page, so the link space cannot be probed.
- The instance administrator turns the feature off: existing polls and their bookings remain, and poll links show a "not available" page.
- A participant views times in their browser time zone and switches the zone with the zone switcher: the displayed times change, and the stored times do not.

## Requirements *(mandatory)*

### Functional Requirements

**Poll creation and settings**

- **FR-001**: An owner MUST be able to create a poll with a title, description, duration, location and between 2 and 10 proposed times.
- **FR-002**: The owner MUST be able to choose poll type: group poll (one time for everyone) or sign-up sheet (each participant claims their own time). Group poll is the default.
- **FR-003**: The owner MUST be able to choose visibility: "Everyone sees everything" (default), "Hidden", or "Anonymous", with the meanings in User Story 3.
- **FR-004**: The owner MUST be able to choose access: "Anyone with the link" (default) or "Invited people only".
- **FR-005**: The owner MUST be able to set an optional deadline, after which answers are closed.
- **FR-006**: For group polls, the owner MUST be able to turn on auto-finalize at the deadline. It books the time with the most Yes answers; ties go to the earliest time; if no Yes answers exist, no booking is made.
- **FR-007**: For sign-up sheets, the owner MUST be able to set people per time (1 to 50, default 1) and times per participant (1 to 10, default 1).
- **FR-008**: Proposed times MAY fall outside the owner's availability. Such times MUST be accepted and shown with a visually distinct outline.
- **FR-009**: On creation, the poll MUST get a link of the form `/poll/<unique id>` on the instance, which is shown to the owner.
- **FR-010**: The owner MUST be able to create a poll from an event type. Duration, location and booking questions MUST be copied, remain editable, and be recorded as the poll's source.
- **FR-011**: If the source event type has a price, the poll editor MUST show a notice that the resulting booking is made without payment.

**Invitations and sharing**

- **FR-012**: The owner MUST be able to invite people by pasting email addresses (one per line) or a CSV of name and email.
- **FR-013**: Each distinct invited address MUST receive one invitation email with a personal link to the poll, and MUST get one participant row with no answers. Repeat addresses MUST NOT create additional rows or emails.
- **FR-014**: Invalid lines MUST be reported back to the owner, and valid lines MUST still be processed.
- **FR-015**: The share dialog MUST offer the plain poll link and a printable QR code of it.

**Answering and identity**

- **FR-016**: A participant MUST be able to answer without a Cal.diy account by entering a name and an email address, and choosing Yes, If need be or No for each proposed time.
- **FR-017**: Email addresses MUST be compared case-insensitively. A save with an email that already has a row on the poll MUST write to that row, MUST NOT create a second row, and MUST remember the browser as that participant.
- **FR-018**: A saved participant MUST be sent a personal link by email, and a participant with a personal link or a remembered browser MUST see "Edit my answers" on their row.
- **FR-019**: On "Invited people only" polls, a save MUST be accepted only if its email is on the invite list; otherwise it MUST be refused with the exact message in User Story 2.
- **FR-020**: A signed-in Cal.diy user MUST be recognised by their account email, and their account MUST be linked to their row when they answer.
- **FR-021**: A participant MUST be able to add a comment to the poll.
- **FR-022**: Saves MUST be refused once the deadline has passed, or the poll is finalized or closed. The refusal MUST say why.
- **FR-023**: A participant MUST be able to change only their own row. The owner and co-organizers MUST be able to change any row, including name, email, answers, role and removal.
- **FR-024**: The owner and co-organizers MUST be able to enter answers on behalf of a participant (for example, answers given by phone).

**Visibility and privacy**

- **FR-025**: Visibility MUST be enforced by the system for each viewer, not only by how the page is drawn. Data a viewer is not allowed to see MUST NOT be sent to that viewer.
- **FR-026**: Participants MUST NEVER be shown another participant's email address, in any visibility mode.
- **FR-027**: In "Hidden" mode, a participant MUST see only their own row and the per-time totals of Yes, If need be and No.
- **FR-028**: In "Anonymous" mode, names MUST be replaced by "Participant 1" to "Participant n" consistently.
- **FR-029**: Owner calendar information (event titles, times and calendar names) MUST NOT be shown to participants or anonymous visitors. Conflict information MUST be shown only to the owner and co-organizers.
- **FR-030**: Polls MUST be unlisted. Nothing on the instance MUST list, search or link to a poll, except the owner's opt-in booking-page link under FR-064. Poll pages MUST ask search engines not to index them.
- **FR-031**: A link to an unknown poll and a link to a poll the visitor cannot access MUST produce the same "not found" response.

**Owner and co-organizer management**

- **FR-032**: The owner MUST be able to see a list of their polls under Bookings, and to duplicate, close, delete and export each poll.
- **FR-033**: Duplicating a poll MUST copy its settings and times and its invite list (name and email, no answers, new personal links). It MUST NOT copy answers or bookings.
- **FR-034**: Closing a poll MUST stop answers without creating a booking. Deleting a poll MUST remove it and its answers, but MUST NOT cancel or remove bookings it already created.
- **FR-035**: Only the owner MUST be able to delete a poll.
- **FR-036**: The owner MUST be able to export the answers as a CSV. The export MUST contain name, email, role, answers per time and comment, and MUST NOT contain personal links or any other access token.
- **FR-037**: The owner or a co-organizer MUST be able to make a participant a co-organizer, and to remove that role. The affected person MUST receive an email when made co-organizer.
- **FR-038**: A co-organizer MUST have all of the owner's powers on the poll except deleting it and changing the owner.
- **FR-039**: The poll activity list MUST show, for the owner and co-organizers, each row created, answers changed, comment added, co-organizer added or removed, and finalized, with the participant's name and the time.

**Finalizing**

- **FR-040**: The owner or a co-organizer MUST be able to book a proposed time, or a time that was not proposed, after choosing the attendees. The attendee list MUST start with everyone who answered Yes or If need be for that time, and MUST allow people to be removed or added.
- **FR-041**: Finalizing MUST create exactly one booking on the owner's calendar with the poll's title, description and location and the chosen attendees. The booking MUST go through the normal booking path so that destination calendar, video conferencing, confirmation emails and webhooks behave as for any booking.
- **FR-042**: A finalized group poll booking MUST be accepted, even when the source event type normally requires confirmation.
- **FR-043**: After finalizing, the poll MUST show the booked time at the top, MUST stop accepting answers, and MUST be marked finalized. Finalizing a poll twice MUST NOT create a second booking.
- **FR-044**: Finalizing MUST NOT be blocked because the chosen time falls outside the owner's availability or overlaps the owner's existing calendar events. The group has already agreed the time, and the owner sees any conflict beforehand (FR-029, User Story 9).
- **FR-045**: A finalized poll's booking MUST be visible in the owner's bookings list with a link from the poll.
- **FR-046**: Finalizing a group poll MUST send the attendees a notification with the booked time and a calendar file attached.

**Sign-up sheets**

- **FR-047**: A participant MUST be able to claim a time when it has a free place and they are under their claim limit. A claim MUST create a booking for that participant on the owner's calendar, send the normal confirmation email, and show the booking on the confirmation screen.
- **FR-048**: A claim MUST NOT be granted beyond the time's capacity or the participant's limit, including when claims arrive at the same moment. Any refused claim MUST book nothing.
- **FR-049**: Sign-up bookings MUST NOT be checked against the owner's availability or existing calendar events.
- **FR-050**: Unclaiming MUST cancel the participant's booking through the normal cancellation path and free the place.
- **FR-051**: The sign-up sheet MUST show each time's free places and mark full times as "Full". When a participant reaches their claim limit, the remaining times MUST be disabled for them with a reason shown.
- **FR-052**: Sign-up sheets MUST NOT run auto-finalize. At the deadline they only close.

**Check against my calendar**

- **FR-053**: A participant, signed in or not, MUST be able to paste a calendar subscription link and have the proposed times pre-filled: busy times as No and free times as Yes. The participant MUST be able to change answers before saving.
- **FR-054**: The check MUST accept common subscription links: Google's secret iCalendar address, iCloud public calendar links, Outlook published calendar links, and Nextcloud, Fastmail and Proton export links. `webcal://` links MUST be accepted and read over HTTPS.
- **FR-055**: Redirects MUST be followed when reading a calendar.
- **FR-056**: The link MUST NOT be stored after the check.
- **FR-057**: If the link cannot be read as a calendar, the dialog MUST say "We couldn't read this as a calendar" and MUST show the first 300 characters of what was received.
- **FR-058**: A calendar read MUST time out after 10 seconds and MUST stop at 5 MB of content.
- **FR-059**: A signed-in Cal.diy user MUST be able to use their connected calendars instead of a link.
- **FR-060**: The instance administrator MUST be able to switch the check off. When off, the option MUST NOT be shown and no external calendar MUST be fetched.
- **FR-061**: Calendars on the instance's own private network MUST be readable when the check is on, because the primary beta customer keeps its calendars on an internal network.

**Deadline reminders and emails**

- **FR-062**: The owner MUST receive a reminder email before the deadline of a poll that has one.
- **FR-063**: The system MUST send these emails: poll invitation (with personal link and optional organizer message), "your personal link", "you're now a co-organizer", poll finalized (with booked time and calendar file), and owner deadline reminder. Booking confirmations MUST use the existing booking emails.

**Owner's booking page and embed**

- **FR-064**: For an open poll created from an event type, the owner MUST be able to choose "Show on my booking page". When on, the owner's public page MUST show a "Vote on a time" link under that event type, pointing to the most recent open poll. The option MUST default to off.
- **FR-065**: A finalized poll's booking MUST be linked from the owner's bookings list.
- **FR-066**: A poll MUST be embeddable in a third-party page, and the embed MUST follow the same rules as the poll page.

**Time zones**

- **FR-067**: Participants MUST see times in their browser's time zone and MUST be able to switch zones. Stored times MUST NOT change with the displayed zone.

**Administration and rollout**

- **FR-068**: The instance administrator MUST be able to turn the whole feature on or off. The feature MUST be on for new installations and for existing installations when they upgrade to the release that adds it.
- **FR-069**: The instance administrator MUST be able to set the maximum number of open polls per user (default 50) and the maximum number of participants per poll (default 500). Limits MUST be enforced at creation and invitation time.
- **FR-070**: The instance administrator MUST be able to switch "Check against my calendar" on or off (default on).
- **FR-071**: Bookings created by finalize and claim MUST record the owner as the actor who made them (with the poll identifier in the booking history). Unclaims MUST record the participant as the actor.
- **FR-072**: Webhooks MUST fire the existing booking-created and booking-cancelled events for poll bookings, with the poll identifier in the booking's metadata. No new webhook event types are added.
- **FR-073**: The system MUST log poll creation, finalize, claim and calendar check events (with the host, status code, latency and size for calendar checks) for operators. Logs MUST NOT contain personal links, tokens or the calendar link itself.

### Key Entities

- **Poll**: A group poll or sign-up sheet created by an owner. Has a title, description, duration, location, type, visibility, access mode, optional deadline, auto-finalize flag, optional source event type, status (open, finalized, closed) and, once finalized, the booking it produced. Not listed anywhere on the instance.
- **Proposed Time**: One candidate start and end for a poll. Carries conflict information for the owner only. For sign-up sheets, it also carries a capacity.
- **Participant**: A person attached to a poll: name, email (stored in lower case), role (participant or co-organizer), optional link to a signed-in account, optional invitation date, optional comment. Unique per poll by email. Has a secret personal access token that identifies them to the poll.
- **Answer**: One participant's response to one proposed time: Yes, If need be or No. For sign-up sheets, an answer can also be a claim that points to the booking created for it.
- **Booking**: An existing Cal.diy booking. Created by finalize (one, on the owner's calendar) or by a sign-up claim (one per claim). Unaffected by later deletion of the poll.
- **Invitation**: The state of a participant who was invited in advance. Has the invitation date and a personal link, and may have no answers yet.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An owner can create a poll with three proposed times and have its link ready to share in under 60 seconds.
- **SC-002**: In a test of people who answer from two devices, 100% of repeat saves with the same email (in any letter case) update one row, and fewer than 2% of real polls contain a duplicate participant, against the 23% baseline.
- **SC-003**: A participant can answer a poll without an account from a fresh browser in under 2 minutes, including entering their name and email.
- **SC-004**: Finalizing a poll takes no more than one confirmation step after choosing the time and attendees, and produces exactly one booking, visible to the owner, with the chosen attendees.
- **SC-005**: In a load test of concurrent claims on a sign-up sheet, the number of successful claims for any time never exceeds its capacity, and no participant gets more times than their limit, in 100% of runs.
- **SC-006**: During a load test that simulates about 400 participants claiming within two minutes of a sheet opening, 95% of claim responses arrive in under 300 milliseconds.
- **SC-007**: In privacy tests across all visibility modes, participant-facing responses and pages contain zero other participants' email addresses and zero owner calendar event details.
- **SC-008**: In "Hidden" polls, participants see only their own row and per-time totals in 100% of tests.
- **SC-009**: A calendar subscription link that works in the instance's existing calendar-reading feature also works in the poll check, in 100% of tested provider link formats.
- **SC-010**: When a calendar cannot be read, the participant sees the reason and the first 300 characters received, and can correct the link without contacting the owner, in usability tests.
- **SC-011**: No poll appears in any instance listing, search or sitemap, in 100% of checks, unless the owner has chosen to show it on their booking page.
- **SC-012**: Each of the four design partners can run their scenario (sign-up sheet for conferences, committee poll run without an account, open club poll from the captain's page, hidden panel interview from an event type) end to end in beta.

## Assumptions

### Scope and sources

- The Product Requirements Document (2026-12-07) is the source for behaviour. Its data model, endpoints, component layout and milestones are planning inputs and are deliberately left out of this specification, which stays technology-neutral. They are for `/speckit-plan`.
- Non-goals from the PRD are out of scope: recurring polls, ranked-choice voting, automatic time finding across participants' calendars, collective or round-robin team events, API v2 endpoints for polls, and paid polls (a notice only).
- The feature is delivered behind the instance feature switch in FR-068.
- The four design partners named in the PRD (Westbrook Community School, Institut für Angewandte Linguistik at Universität Graz, Harbourside Rowing Club, Brightwater Talent) are beta participants on their own instances. They are not requirements in themselves; their scenarios are covered by the stories above.

### Decisions on open questions and PRD gaps

These were resolved without asking, using the most reasonable reading. Each one can be changed in review.

- **D1 (PRD §13.1): auto-finalize for sign-up sheets.** Not applied. Sign-up sheets only close at the deadline, as the PRD's current answer says.
- **D2 (PRD §13.2): "If need be" label.** The label is a fixed translatable string in the standard translations. There is no per-poll custom label in this version. Graz's wording is a translation request to handle in the i18n work.
- **D3 (PRD §13.3): organisation field.** No free-text organisation field on the answer form in this version. The CSV export columns are fixed as in FR-036.
- **D4 (PRD §13.4): duplicating a poll copies the invite list.** Yes, as in FR-033. Answers, comments and bookings are not copied, and each invited person gets a fresh personal link. Westbrook's termly reuse is covered.
- **D5 (PRD §13.5): pinned time zone.** Not in this version. Participants see their browser zone with a switcher (FR-067). The owner sees the poll in their own zone.
- **D6 (privacy correction to PRD §8.2).** The PRD describes visibility as a display choice made in the browser from one data payload. That would send other participants' emails and the owner's calendar conflicts to every visitor, which breaks PRD goal G5 and G7. This specification requires the server to decide what each viewer receives (FR-025 to FR-029). The owner's "View as participant" preview uses the same server-side rules.
- **D7 (booking-page link vs PRD goal G6).** The PRD asks for the "Vote on a time" link to appear on every owner's public page. That makes an unlisted poll discoverable from a public page. This specification makes the link an opt-in per poll, default off (FR-064). Harbourside's scenario still works when the captain turns it on.
- **D8 (shared email addresses).** Rows are identified by email, as the PRD requires. A household or shared inbox therefore collapses into one row, and later saves overwrite earlier answers. Splitting such rows is not in this version. The owner can fix this by editing rows (FR-023).
- **D9 (personal link access).** Personal links are secret access tokens, as the PRD specifies. They are kept out of exports and logs (FR-036, FR-073). The owner can reissue a participant's personal link if one leaks. This is a small addition to the PRD and is included so that leaked links can be revoked.
- **D10 (auto-finalize with no Yes answers).** No booking is created. The poll closes and the owner is emailed. This is a safe default since the PRD defines the winner only as "the most Yes answers".
- **D11 (proposed-time count).** The PRD's goal is 3 to 10 times. This specification allows 2 to 10 so that a simple yes/no choice between two times is possible. The upper bound of 10 is an assumption; the PRD sets no hard limit.
- **D12 (deleting a poll with a booking).** The poll is removed, but the booking stays on the owner's calendar (FR-034). A booking is not silently cancelled by deleting a poll.
- **D13 (duplicate invitations and sign-up limits).** Repeat invitations are ignored, not re-sent (FR-013). The sign-up limits in FR-007 are the PRD's ranges.
- **D14 (instance limits).** The PRD defaults are kept: 50 open polls per user and 500 participants per poll (FR-069).

### Security and privacy assumptions requiring review before beta

- **S1 (calendar check reads user-supplied addresses from the server).** The PRD requires that links to private network addresses work (FR-061), and that the check is on by default (FR-070). Together these mean any visitor to a poll can make the instance fetch an address they choose and see the first 300 characters of the response (FR-057). The planning phase must treat this as a server-side request risk and decide the controls, including which address ranges are allowed, the scheme and redirect limits, and whether the preview is shown. The administrator's on/off switch is the only control in this specification. This is flagged for the security review.
- **S2 (credentials).** The calendar check must not forward any user or instance credentials to the calendar host, and must not store the link (FR-056).
- **S3 (personal link in the address).** Personal links carry access tokens in the address. Browsers, logs and referrers may record them. This is the PRD's design and is accepted here, with the export and log protections above.
- **S4 (not-found behaviour).** Poll identifiers are not guessable, and missing and forbidden polls look the same (FR-031), so the link space cannot be probed.

### Other reasonable defaults

- Participants and the owner see times in a time zone chosen per viewer. Owners see their own zone by default.
- The owner's default destination calendar, video conferencing app and booking emails apply to finalize and claim bookings, unchanged.
- Conflicts shown to the owner are based on the calendars connected to the owner's account at the time the poll is viewed (PRD §8.2).
- Deadline and auto-finalize run on a schedule, and their timing accuracy is set in planning.
- Accessibility follows the project's existing standards for forms, grids and dialogs.
- Every user-visible string is translatable and added to the standard English translation file.
- The "Edit my answers" action, claim limits and "Full" states are shown in the participant's language, using the poll's configured locale or the browser's.
