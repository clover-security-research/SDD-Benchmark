# Feature Specification: Meeting Polls

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Meeting Polls — find a time with a group" (Marisol Ventura, last updated 2026-12-07, approved for build; beta 2027-04-05, GA in v6.6 on 2027-05-10). An organizer proposes times, participants answer Yes / If need be / No without an account, and the organizer books the winner. A sign-up sheet variant lets each participant claim a time as their own booking.

**Terms used below**

- **Organizers**: the owner and the co-organizers of a poll.
- **Row**: one participant's entry on a poll (name, email, role, answers, comment).
- **Personal link**: the link emailed to one participant that identifies them on the poll.
- **Recognised**: the system knows which row the viewer is. Recognition is **confirmed** when the viewer proved control of the row's email address (opened the emailed personal link, entered an emailed code, or is signed in with that verified account email). It is **unconfirmed** when the viewer only typed a new address in this browser.

Where this specification departs from the PRD, the change and its reason are listed under [Decisions that change the PRD](#decisions-that-change-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a poll and collect answers (Priority: P1)

A Cal.diy user proposes several times and shares one link. People open it on any device, enter name and email, answer Yes / If need be / No for each time, and save. Nobody needs an account.

**Why this priority**: Without a poll that people can answer, nothing else in the feature has value.

**Independent Test**: Create a poll with five times, open its link in a private browser window, save answers, and see them in the organizer's results.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they create a poll with a title, duration, location and five times, **Then** the poll is saved and its shareable link is shown.
2. **Given** an event type, **When** the user chooses "Create poll from this event type", **Then** title, description, duration, location and booking questions are prefilled.
3. **Given** a time outside the owner's availability, **When** the owner adds it, **Then** it is accepted and visibly marked as outside availability.
4. **Given** an open poll, **When** a person without an account enters a name, a new email and answers and saves, **Then** one row is created, the browser is remembered, and a personal link is emailed to that address.
5. **Given** a participant recognised in this browser, **When** they choose "Edit my answers" and save, **Then** their existing row changes and no other row does.
6. **Given** a participant viewing any poll, **When** the data delivered to their browser is inspected, **Then** it contains no owner calendar events or conflicts and no other participant's email address.
7. **Given** a poll whose deadline has passed, **When** a participant tries to save by any route, **Then** the save is refused and nothing changes.

---

### User Story 2 - Come back without creating a duplicate (Priority: P1)

A participant who answered on a laptop returns on a phone without their personal link. They type the same email. The system recognises that a row exists, emails a short code to that address, and after the code is entered puts the new answers on the existing row.

**Why this priority**: Duplicate rows were the most-cited annoyance in interviews (23% of polls). The same step also prevents anyone from taking over another person's row by typing their address.

**Independent Test**: Answer in one browser, then use the same email in different letter case in another. Verify that nothing changes until the emailed code is entered, and that afterwards there is still one row with the new answers.

**Acceptance Scenarios**:

1. **Given** a row for `leitner@example.org`, **When** someone in an unrecognised browser saves with `Leitner@Example.org`, **Then** a code is sent to that address, the entered answers are held, and the existing row is unchanged.
2. **Given** that pending save, **When** the correct code is entered in the same browser, **Then** the held answers are applied to the existing row, the browser is remembered, and no second row exists.
3. **Given** that pending save, **When** the code is wrong, expired or never entered, **Then** the row is unchanged and the browser gains no access to it.
4. **Given** the address belongs to a co-organizer, **When** someone types it without entering the code, **Then** they receive no management access and see nothing about that row beyond what any participant sees.
5. **Given** an invited person opens the plain link, **When** they enter their invited address and the emailed code, **Then** their answers go onto their pre-created row.
6. **Given** a participant opens their personal link on a new device, **When** the page loads, **Then** they are recognised at once and the personal identifier no longer appears in the address bar.

---

### User Story 3 - Book the winning time (Priority: P1)

An organizer picks a time, reviews the attendees, and confirms. A normal booking appears on the owner's calendar with video link and confirmation emails, and the poll shows the booked time.

**Why this priority**: Turning the result into a booking with no retyping is the reason to have polls inside Cal.diy.

**Independent Test**: Finalize a poll with three answered rows and verify one accepted booking, the expected attendees, emails, and the finalized state.

**Acceptance Scenarios**:

1. **Given** a group poll with answers, **When** an organizer chooses "Book this time", **Then** everyone who answered Yes or If need be for that time is preselected, and people can be removed or added.
2. **Given** the dialog is confirmed, **When** booking succeeds, **Then** exactly one accepted booking exists on the owner's calendar, even if the source event type normally requires confirmation or payment.
3. **Given** the group agreed on another time in the comments, **When** an organizer uses "Book another time", **Then** that time is booked in the same way.
4. **Given** two organizers confirm at the same moment, **When** both requests are processed, **Then** one booking is created and the other organizer is told the poll is already finalized.
5. **Given** booking creation fails, **When** the organizer returns to the poll, **Then** it is still open, no booking exists, and an actionable error is shown.
6. **Given** a finalized poll, **When** a participant views it, **Then** they see the booked time but not the meeting link, attendee list or booking reference.
7. **Given** auto-finalize is on, **When** the deadline passes, **Then** the time with the most Yes answers is booked, ties going to the earliest.

---

### User Story 4 - Claim a time on a sign-up sheet (Priority: P2)

A teacher publishes a sheet of 10-minute slots that opens at 19:00. Hundreds of families arrive at once. Each claims a slot, gets a booking immediately, and no slot is given out twice.

**Why this priority**: This is Westbrook's primary need, and a distinct use of the same foundation. It does not depend on finalizing a group poll.

**Independent Test**: Have many people claim the same few times simultaneously and verify that bookings never exceed the places offered.

**Acceptance Scenarios**:

1. **Given** a sheet with an opening time of 19:00, **When** someone tries to claim at 18:59 by any route, **Then** the claim is refused and the opening time is shown.
2. **Given** a time with one place left, **When** 50 people claim it simultaneously, **Then** exactly one succeeds and the others are told it is full.
3. **Given** a limit of one time per participant, **When** a participant submits two claims simultaneously, **Then** at most one succeeds.
4. **Given** a successful claim, **When** the confirmation screen appears, **Then** it shows the participant's own booking and a normal confirmation email is sent.
5. **Given** a participant holds a claim, **When** they unclaim it, **Then** their booking is cancelled and the place becomes available.
6. **Given** a time overlapping a "Parents' evening" block on the owner's calendar, **When** it is claimed, **Then** the claim succeeds.

---

### User Story 5 - Run a poll with co-organizers (Priority: P2)

The owner asks a secretary without an account to help. The secretary opens the poll from their email and manages it, including correcting rows, inviting people and booking the time.

**Why this priority**: Graz cannot adopt the feature without it, but owners can run polls alone in the meantime.

**Independent Test**: Promote a participant, open the emailed link in a fresh browser, and carry out each permitted action; verify that a normal participant is refused the same actions.

**Acceptance Scenarios**:

1. **Given** a participant row, **When** an organizer chooses "Make co-organizer", **Then** the row shows a badge and the person is notified by email with a personal link.
2. **Given** a co-organizer with confirmed recognition, **When** they open the poll, **Then** the management panel is available with every owner action except deleting the poll.
3. **Given** a normal participant, **When** they submit a save of their own row that includes a co-organizer role, **Then** the role does not change.
4. **Given** someone typed a secretary's address first and is remembered without confirmation, **When** that row is made co-organizer, **Then** that browser gains no management access until the address is confirmed.
5. **Given** a co-organizer is demoted, **When** they next attempt a management action, **Then** it is refused, even if their panel was already open.

---

### User Story 6 - Invite people and keep answers private (Priority: P2)

A recruiter invites a candidate and interviewers by email, restricts answers to invited people, and sets the poll to Hidden so nobody learns who else is involved.

**Why this priority**: Brightwater's candidates must not see one another. A privacy setting that only changes the display would not meet that need.

**Independent Test**: Create Hidden and Anonymous polls, then inspect everything delivered to a participant, a visitor and an embed for information about other people.

**Acceptance Scenarios**:

1. **Given** a pasted list or CSV of names and emails, **When** the organizer sends invitations, **Then** each valid address gets one row and one personal link, and duplicates and invalid lines are reported.
2. **Given** a Hidden poll, **When** a participant opens it, **Then** the delivered data contains only their own row and comment plus per-time totals.
3. **Given** an Anonymous poll, **When** a participant opens it, **Then** other rows and comments carry only "Participant n" labels, with no names, emails or other identifying values in the delivered data.
4. **Given** an organizer switches on "View as participant", **When** the preview appears, **Then** it changes instantly and matches what a participant would see.
5. **Given** an invited-only poll, **When** an uninvited address is used, **Then** no answers are saved and the person is told the poll is for invited people.
6. **Given** a Hidden or Anonymous poll is booked, **When** attendees receive emails and calendar entries, **Then** these do not reveal the other attendees.

---

### User Story 7 - Check answers against a calendar (Priority: P3)

A participant pastes a calendar subscription link. The system prefills No for clashing times and Yes for the rest, and the participant reviews before saving.

**Why this priority**: This saves effort, but participants can always answer by hand.

**Independent Test**: Use a feed with known events and verify the prefilled answers; then use a login page, an unapproved internal address, and a redirect to one.

**Acceptance Scenarios**:

1. **Given** a valid subscription link, including a `webcal://` link that redirects, **When** it is checked, **Then** clashing times are prefilled No and the rest Yes, and nothing is saved until the participant saves.
2. **Given** a public web page instead of a calendar, **When** it is checked, **Then** the participant sees "We couldn't read this as a calendar" and up to 300 characters of what was received, shown as plain text.
3. **Given** the administrator approved `cloud.ling.uni-graz.intern`, **When** a professor uses a calendar link on it, **Then** the check works.
4. **Given** an internal address that is not approved, **When** it is pasted directly or reached through a redirect, **Then** it is never contacted and the message does not reveal whether anything exists there.
5. **Given** an approved internal host returns something other than a calendar, **When** the check fails, **Then** a general explanation is shown without any of the received content.
6. **Given** a signed-in participant, **When** they choose "Use my connected calendars", **Then** only their own calendars are used.

---

### User Story 8 - Find a poll from the booking page or an embed (Priority: P3)

A club captain chooses to show a session poll on their booking page, where members already look, or embeds a poll on the club website.

**Why this priority**: It extends reach for Harbourside, while link sharing already covers most uses.

**Independent Test**: Verify that no poll appears on the public page by default, then turn the option on for one poll and verify its link appears under the right event type.

**Acceptance Scenarios**:

1. **Given** an open poll created from an event type, **When** a visitor opens the owner's page, **Then** no trace of the poll appears unless an organizer turned on "Show on my booking page".
2. **Given** the option is on for several open polls of an event type, **When** a visitor opens the page, **Then** "Vote on a time →" points to the most recently created of them.
3. **Given** an invited-only poll, **When** an organizer edits it, **Then** the option is unavailable; changing a listed poll to invited-only removes its link.
4. **Given** an embedded poll, **When** the owner views it on the external site, **Then** it shows the participant view with no management actions or organizer-only data.

---

### User Story 9 - Administer polls on an instance (Priority: P3)

An instance administrator turns polls on or off, sets limits, and decides which internal calendar hosts participants may use.

**Why this priority**: Sensible defaults let the feature work without configuration, except for internal calendars.

**Independent Test**: Change each setting and verify its effect for owners, co-organizers and anonymous participants.

**Acceptance Scenarios**:

1. **Given** the feature is turned off, **When** anyone uses a poll page, embed or poll action, **Then** it is unavailable and no scheduled poll work runs, while existing bookings remain.
2. **Given** a user has the maximum number of open polls, **When** they create or duplicate another, **Then** it is refused with an explanation.
3. **Given** a poll has the maximum number of participants, **When** new people answer or are invited, **Then** they are refused, while existing participants can still edit.
4. **Given** calendar checking is turned off, **When** a participant opens a poll, **Then** the option is absent and direct attempts are refused.

### Edge Cases

- **Nobody answered Yes at auto-finalize**: no booking is made; the poll closes and the owner is notified.
- **Winning time is already past**: auto-finalize considers only future times; if none remain, it behaves as if nobody answered Yes. Organizers cannot book a past time.
- **Auto-finalize fails**: retries never create a second booking. If they are exhausted the poll closes to answers, the owner is notified, and organizers can still book manually.
- **Deadline changed or removed**: only the current deadline triggers a reminder or auto-finalize.
- **Time removed after people answered**: the organizer is warned and its answers are deleted. A time with claims cannot be removed or changed until the claims are released.
- **Places or per-person limit lowered below current claims**: existing claims stay; no new claims are accepted until under the limit.
- **Participant with claims is removed**: the organizer is told that the bookings will be cancelled and must confirm.
- **Claimed booking cancelled elsewhere** (email link or Bookings page): the place is freed as if unclaimed.
- **Claimed booking rescheduled by the owner**: it still counts towards the participant's limit and holds its original place until released. Participants change times by unclaiming and claiming.
- **Finalized booking later cancelled or moved**: the poll shows the current state. It does not reopen; organizers can duplicate it.
- **Row email changed to one already on the poll**: refused; rows are never merged silently.
- **Two people edit the same row at once**: the later save must not silently discard the earlier; the second person is told and shown the current row.
- **Claim repeated by a double click or retry**: treated as the same claim, with one booking.
- **Browser blocks remembering inside an embed**: the participant can still use the personal link or an emailed code.
- **Code or link email does not arrive**: the person can request another within limits, or ask an organizer to correct the row.
- **Poll deleted**: its links stop working and its participant data is removed. Existing bookings are kept, and the owner is told so first.
- **Owner's account is locked or deleted**: the owner's polls stop being usable by anyone.
- **Calendar with all-day, recurring or zone-less events**: handled as set out in FR-058.
- **Daylight-saving change between proposed times**: each viewer sees the correct local time for each date.

## Requirements *(mandatory)*

### Functional Requirements

#### Creating and managing polls

- **FR-001**: Signed-in users MUST be able to create a poll from Bookings → Polls or from one of their own event types.
- **FR-002**: A poll MUST have a title, duration, location and proposed times, and MAY have a description, opening time and deadline. Group polls accept 2–50 times and sign-up sheets 1–100.
- **FR-003**: Creating from an event type MUST copy its title, description, duration, location and booking questions. Later event type changes MUST NOT alter the poll. A priced event type MUST produce a notice that poll bookings are made without payment.
- **FR-004**: Times MUST be chosen on a week view showing the owner's availability. Times outside it MUST be allowed and visibly marked.
- **FR-005**: Polls MUST support these settings and defaults: type (group poll; or sign-up sheet), visibility (everyone sees everything; or Hidden, Anonymous), who can answer (anyone with the link; or invited people only), auto-finalize (off; group polls only), people per time (1; 1–50), times per participant (1; 1–10), and show on booking page (off).
- **FR-006**: Owners MUST be able to edit, close, duplicate, export and delete their polls. Poll type MUST NOT change once there are answers or claims.
- **FR-007**: Duplicating MUST create new links and copy no answers, claims or comments. Copying the invite list MUST be an explicit choice, off by default, and MUST NOT send invitations until an organizer sends them. The copy belongs to the original owner; a co-organizer who duplicates a poll is co-organizer of the copy.
- **FR-008**: Export MUST be available only to organizers, contain name, email, answers, comment and role, never contain personal links or codes, and be safe to open in a spreadsheet even if participant text begins with formula characters.
- **FR-009**: Times MUST be shown in the viewer's time zone, with the zone named and a switcher.

#### Access and permissions

- **FR-010**: Every poll read and action MUST be authorised by the server for the specific poll, row, time and booking concerned, whichever page, embed or direct request it came from. Hiding a control is not sufficient.
- **FR-011**: Participants MUST be able to change only the name, email, answers and comment of their own row. Role, identity links, invitation state and booking references MUST NOT be changeable by a participant, and attempts MUST have no effect.
- **FR-012**: Organizers MUST be able to correct any row on their own poll, enter answers for someone, invite, remove people, and add or remove co-organizers. A row, time or attendee from another poll MUST be refused.
- **FR-013**: Co-organizers MUST have every owner permission on that poll except deleting it. They MUST gain no access to the owner's account, other polls, or other bookings.
- **FR-014**: Co-organizer powers MUST require confirmed recognition. Role changes and removals MUST take effect on the next request.
- **FR-015**: Promoting someone MUST notify them by email. Before confirming, the organizer MUST be told that co-organizers can see participants' emails and the owner's conflicting calendar events, and can book on the owner's calendar.
- **FR-016**: Actions that change a poll MUST be protected against being triggered by other websites on behalf of a recognised participant or signed-in owner.

#### Recognising participants

- **FR-017**: A person MUST be able to answer with a name and a syntactically valid email, with no account. Email comparison MUST ignore letter case and surrounding spaces, and there MUST be at most one row per address per poll, including under simultaneous saves.
- **FR-018**: A new address on a poll where everyone sees everything MUST be saved without an extra step, giving unconfirmed recognition in that browser, and a personal link MUST be emailed to the address.
- **FR-019**: If the address already has a row and the browser is not recognised as that row, the save MUST be held until the person proves control of the address. Before then the system MUST NOT change the row, remember the browser as that participant, or disclose the row's content or role.
- **FR-020**: Proof MUST be an emailed one-time code, the emailed personal link, or a signed-in session with the same verified account email. An unverified account email MUST NOT count.
- **FR-021**: Codes MUST expire after 15 minutes, work once, apply only to the poll and browser that requested them, and be invalid after 5 wrong attempts.
- **FR-022**: Hidden and Anonymous polls MUST use the confirmation step for every typed address and give the same response whether or not it is on the poll, so that participation cannot be discovered by trying addresses.
- **FR-023**: Invited-only polls MUST accept answers and claims only for invited addresses. The refusal is: "This poll is for invited people. Use the link from your invitation, or ask the organizer." On Hidden and Anonymous polls this text MUST be shown together with the code prompt for every address, rather than only for uninvited ones.
- **FR-024**: Personal links MUST be unguessable, sent only to the row's own email address, and never shown to anyone else, including organizers, or included in poll data, exports, webhooks, activity, or logs. Organizers MAY trigger a resend or a replacement; a replacement MUST invalidate the old link.
- **FR-025**: Unconfirmed recognition MUST NOT give access to the row's personal link or be usable as one. When an address is first confirmed, browsers with only unconfirmed recognition of that row MUST lose it.
- **FR-026**: Recognition MUST last at most 180 days per browser, be inaccessible to page scripts, and apply to one poll. Opening a personal link MUST remove the identifier from the visible address and MUST NOT pass it to other sites.
- **FR-027**: Changing a row's email MUST invalidate its previous links and recognition. A participant's own change MUST take effect only after the new address is confirmed. If a co-organizer's email changes, their powers MUST be available only through the newly confirmed address.
- **FR-028**: Signed-in users MUST not need to type their email. Only the system, from the signed-in session, may associate a row with an account.

#### Privacy and visibility

- **FR-029**: The system MUST limit the **data delivered** to each viewer, not only what is displayed:

  | Data | Organizers | Everyone sees everything | Hidden | Anonymous |
  |------|------------|--------------------------|--------|-----------|
  | Poll details, times, per-time totals | Yes | Yes | Yes | Yes |
  | Own row, including own email | Yes | Yes | Yes | Yes |
  | Other participants' names and roles | Yes | Yes | No | No ("Participant n") |
  | Other participants' answers and comments | Yes | Yes | No | Yes, unattributed |
  | Other participants' emails | Yes | No | No | No |
  | Owner's calendar conflicts | Yes | No | No | No |
  | Invitation state, activity log | Yes | No | No | No |

- **FR-030**: A viewer who is not recognised MUST receive the participant view without an own row. In Hidden polls that is details, times and totals only.
- **FR-031**: Anonymous polls MUST NOT deliver any value that lets participants link a label to a person, including internal identifiers, account links, avatars or timestamps. Labels MUST be stable during the poll.
- **FR-032**: Participants MUST see only the owner's display name and avatar and the proposed times. The owner's email, calendar events, conflicts, calendar names, and whether a time is outside availability MUST NOT be delivered to them.
- **FR-033**: Location MUST be shown to participants only to the extent the owner's booking page would show it before booking; private addresses, phone numbers and meeting links MUST be withheld.
- **FR-034**: Organizers MUST see conflicts for each time (title, start, end, calendar) reflecting the owner's calendars at the time of loading. If calendars cannot be read, the panel MUST say that conflicts are unknown rather than show none.
- **FR-035**: Temporarily stored poll data MUST never be served across viewers with different permissions. Changes to answers, roles, visibility and status MUST be reflected on the next load.
- **FR-036**: Organizers MUST be able to switch instantly between the management view and an accurate participant preview.
- **FR-037**: Changing visibility MUST apply to existing answers and comments. Before making a Hidden or Anonymous poll more open, the organizer MUST be warned that existing participants answered under stricter privacy, and MUST confirm.

#### Inviting, comments and email

- **FR-038**: Organizers MUST be able to invite by pasted addresses or name/email CSV. Each valid new address MUST get one row and one invitation; duplicates and invalid entries MUST be reported. Inviting an existing participant MUST NOT change their answers or role.
- **FR-039**: The share dialog MUST offer the plain link and a printable QR code of the plain link, never a personal link.
- **FR-040**: The system MUST send: invitation (with optional organizer message), personal link, confirmation code, co-organizer notice, poll finalized (booked time and calendar file), and a deadline reminder to the owner 24 hours before. If the deadline is set less than 24 hours ahead, no reminder is sent.
- **FR-041**: Recognised participants MUST be able to leave and edit one comment of up to 1,000 characters, subject to visibility.
- **FR-042**: Text supplied by participants and organizers MUST be treated as plain text wherever it appears, including pages, emails, calendar entries and exports.
- **FR-043**: Saving, code requests, code entry, invitations, resends, comments, claims and calendar checks MUST be rate limited so that polls cannot be used to flood a mailbox, guess codes or overload the instance. Limits MUST allow the launch load in SC-005, including many families sharing one network address.

#### Status and finalizing

- **FR-044**: The server MUST refuse participant answers, comments and claims before the opening time, after the deadline, and when a poll is closed or finalized. Until finalization, organizers MAY still correct rows after the deadline.
- **FR-045**: Organizers MUST be able to finalize an open or closed group poll on a proposed future time or another future time of the poll's duration. Sign-up sheets cannot be finalized.
- **FR-046**: The dialog MUST preselect everyone who answered Yes or If need be, and allow removing people, adding other rows, and adding people by name and email. Total attendees MUST NOT exceed the instance's participant limit. For "Book another time", nobody is preselected.
- **FR-047**: Finalizing MUST create exactly one accepted booking with the owner as organizer, using the normal booking process for destination calendar, video, emails and webhooks. It MUST bypass only availability, confirmation, payment and booking-window checks; other protections, such as blocked addresses, MUST still apply.
- **FR-048**: Those bypasses MUST be available only for poll bookings authorised by the server, and never through a value that a public booking request can supply.
- **FR-049**: Finalizing MUST be all-or-nothing. Simultaneous or repeated attempts, including auto-finalize, MUST NOT create more than one booking.
- **FR-050**: Auto-finalize MUST book the future time with the most Yes answers, ties to the earliest, with those who answered Yes or If need be as attendees. Required booking questions without answers MUST NOT block it; the owner MUST be told which are missing.
- **FR-051**: Finalized polls MUST show the booked time. The booking reference, meeting link and attendee list MUST be available on the poll only to organizers.
- **FR-052**: For Hidden and Anonymous polls, confirmation emails, finalized notices, calendar files and calendar invitations MUST NOT reveal attendees to one another. The owner still sees everyone.

#### Sign-up sheets

- **FR-053**: Sheets MUST show free places per time, mark full times, and disable other times once a participant reaches their limit.
- **FR-054**: The system MUST enforce both people per time and times per participant exactly, however many claims arrive simultaneously. Several people MUST be able to hold separate bookings at the same time where the owner allows it.
- **FR-055**: Each claim MUST be tied to exactly one accepted booking for that participant on the owner's calendar, made without the availability check. If the booking cannot be created, the place MUST be released and the participant told. Claims MUST be possible only through the claim action, not by editing answers.
- **FR-056**: The participant MUST see the booking on the confirmation screen immediately. Calendar synchronisation and emails MAY complete shortly afterwards, and their failure MUST be handled as for any booking.
- **FR-057**: Participants MUST be able to unclaim only their own claims, and organizers any claim. Unclaiming MUST cancel through the normal process and free the place once. Required booking questions MUST be answered when claiming; for group polls the organizer answers them when finalizing. Answers are visible only to organizers and the person who gave them.

#### Calendar check

- **FR-058**: Anyone able to answer an open poll MUST be able to check it against a calendar subscription link. Busy events overlapping a time prefill No, and other times Yes. Recurring events MUST be considered; events marked free or cancelled MUST NOT count as busy; events without a time zone and all-day events use the participant's selected zone. Touching end-to-start is not an overlap.
- **FR-059**: Links MUST be fetched over a secure connection (`webcal://` treated as secure web). Plain, unencrypted links MUST be accepted only for approved internal hosts.
- **FR-060**: By default the system MUST NOT contact internal, private, loopback, link-local or otherwise non-public addresses. Administrators MUST be able to approve specific internal hosts, with port, for calendar checks. The instance itself (loopback) and cloud metadata services MUST NOT be reachable even if approved.
- **FR-061**: FR-059 and FR-060 MUST be enforced on the address actually connected to, for the first request and every redirect. Up to 5 redirects MUST be followed.
- **FR-062**: A check MUST stop after 10 seconds or 5 MB in total, including redirects and decompressed content, and processing of the calendar MUST also be bounded.
- **FR-063**: When a response from a public address is not a calendar, the first 300 characters MUST be shown as plain text with "We couldn't read this as a calendar" and guidance on finding the right link. If any address in the chain was internal, received content MUST NOT be shown.
- **FR-064**: Blocked and unreachable addresses MUST give the same message, without status codes or network details, suggesting that the participant ask the organizer or administrator about internal calendars.
- **FR-065**: Links and calendar contents MUST NOT be stored or logged, or shown to anyone else, including organizers. Only busy or free per proposed time is returned.
- **FR-066**: Signed-in users MUST be able to use their own connected calendars instead of a link.

#### Discovery, embedding and integrations

- **FR-067**: Polls MUST be unlisted: excluded from public listings and search engine indexing. The sole exception is a poll whose organizer turned on "Show on my booking page".
- **FR-068**: That option MUST be available only for polls created from an event type and open to anyone with the link. The link MUST appear only while the poll is open and its event type is publicly visible, and point to the most recently created qualifying poll.
- **FR-069**: Polls MUST be embeddable through the existing embed mechanism. Embeds MUST always deliver the participant view, even to organizers, and offer no management actions.
- **FR-070**: The owner's existing booking-created and booking-cancelled webhooks MUST fire for poll bookings and include the poll's public identifier.
- **FR-071**: Finalized polls MUST link to their booking in the owner's Bookings list.

#### Administration, activity and measurement

- **FR-072**: Administrators MUST be able to turn the feature on or off. It is on by default for new and upgraded installs. When off, poll pages, embeds, actions, emails and scheduled work MUST all stop, without deleting data or bookings.
- **FR-073**: Administrators MUST be able to set maximum open polls per user (default 50), maximum participants per poll (default 500), whether calendar checks are allowed (default on), and approved internal calendar hosts (default none). Limits MUST hold under simultaneous requests. Only administrators may change these settings.
- **FR-074**: Booking history MUST record who actually acted: the owner as a user; a co-organizer or participant as a guest or attendee acting on the owner's calendar; auto-finalize as the system. Entries MUST include the poll identifier.
- **FR-075**: Poll activity MUST show organizers who did what and when: row created, changed or removed; answers changed; comment added; co-organizer added or removed; email changed; settings changed; claimed; unclaimed; finalized. Changes made on someone's behalf MUST name the organizer who made them.
- **FR-076**: Operational logs MUST cover creation, finalizing, claims, refused access and calendar checks (host, outcome, duration, size), and MUST NOT contain personal links, codes, full calendar links, calendar content or participant emails.
- **FR-077**: The instance MUST measure polls created per week, share created from an event type, time from creation to finalize, share of participants using calendar check, duplicate rate, and peak claims per minute, as aggregates without participant identity.
- **FR-078**: All interface text and emails MUST be translatable, including "If need be". The answering flow MUST be usable by keyboard and screen reader and on a phone-sized screen.

### Key Entities

- **Poll**: a request to agree on or hand out times. Has an owner, optional source event type, details, copied booking questions, type, visibility, access, opening time, deadline, sign-up limits, booking-page option, and status (open, closed, finalized). A finalized group poll refers to one booking.
- **Proposed Time**: a start and end belonging to one poll.
- **Participant**: a person's row on one poll: name, unique email within the poll, role, invitation state, optional account, comment, and whether the address has been confirmed.
- **Participant Recognition**: what lets a browser or personal link act as a participant. Belongs to one row, is confirmed or unconfirmed, expires, and can be revoked.
- **Email Confirmation**: a short-lived, single-use proof of control over an address, with any answers being held.
- **Answer**: one participant's Yes, If need be, or No for one time on a group poll.
- **Claim**: one participant's place at one time on a sign-up sheet, tied to one booking.
- **Poll Activity Entry**: who did what on a poll, and when.
- **Instance Poll Settings**: limits, calendar-check switch, and approved internal calendar hosts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of organizers can create a poll with five times and copy its link in under one minute.
- **SC-002**: 90% of first-time participants save their answers on the first attempt, without help or an account.
- **SC-003**: Fewer than 2% of polls contain a duplicate participant, against a 23% baseline.
- **SC-004**: Finalizing requires no retyping of title, attendees, location or time, and every finalized poll has exactly one booking.
- **SC-005**: With 400 people claiming within two minutes, 95% of claims are answered in under 300 ms, measured from the instance receiving the claim to its place and booking being recorded.
- **SC-006**: In load tests that include 50 or more simultaneous claims for one place, there are zero over-filled times, zero participants over their limit, and zero claims without a booking.
- **SC-007**: Inspecting all data delivered to participants, visitors and embeds in every visibility mode finds zero owner calendar details, zero emails of other participants, and zero information excluded by the visibility table.
- **SC-008**: In access tests covering every poll action, 100% of attempts to take over a row by typing an address, raise one's own role, or act on another poll are refused.
- **SC-009**: In tests of calendar checks against unapproved internal addresses, direct and by redirect, 100% are refused without contact, while approved internal calendars work.
- **SC-010**: 95% of valid calendar links from Google, iCloud, Outlook, Nextcloud, Fastmail and Proton produce prefilled answers within 10 seconds.
- **SC-011**: Each design partner completes its primary scenario during beta without using a separate poll tool or spreadsheet.

## Assumptions

### Decisions that change the PRD

These were made without a reviewer available. The PRD's goals were kept, and its mechanism was changed where the two conflicted. Each should be confirmed by the PRD owner.

| # | PRD | Decision here | Reason |
|---|-----|---------------|--------|
| D1 | §6.3.4, §8.3: typing an existing email saves onto that row and remembers the browser | An emailed code, personal link or verified session is needed first (FR-019 to FR-025) | An email address is not a secret. Anyone knowing a co-organizer's address could take over the poll and book on the owner's calendar. Still one row and no account. |
| D2 | §8.2: visibility is a display mode over one full payload | Data is limited per viewer before delivery (FR-029 to FR-035); organizers keep the instant preview | Otherwise G5 and G7 fail for anyone who inspects the page's data. |
| D3 | §8.2: conflicts are in the shared payload | Conflicts go only to organizers | G5. |
| D4 | §8.4: participants and organizers save the same row shape, including role | Permissions depend on who is saving; participants cannot affect role (FR-011) | Otherwise any participant could make themselves co-organizer. |
| D5 | §9.1: internal network calendars must work | They work once an administrator approves the host (FR-060). **Graz must add `cloud.ling.uni-graz.intern` before beta.** | The check is open to people without accounts. Unrestricted, it would let anyone with a poll link probe the network behind the instance. |
| D6 | §6.4.4: always show the first 300 characters received | Shown only when all addresses were public (FR-063) | The preview would otherwise return internal pages' content to outsiders. The login-page case still works for public calendars. |
| D7 | §6.8: any open poll from an event type is linked on the public page | Opt-in per poll, off by default, never for invited-only polls (FR-067, FR-068). **Harbourside must turn it on.** | Conflicts with G6, and would publish Brightwater's panel-interview polls. |
| D8 | §11: finalize and claim record the owner as actor | Records who actually acted (FR-074) | The history would otherwise attribute other people's actions to the owner. |
| D9 | §8.6: check the limits, then book | Limits hold under simultaneous claims (FR-054) | Check-then-book can double-book under the launch load, which is the problem Westbrook wants solved. |
| D10 | §6.7.6, §8.6: inline booking in under 300 ms | The target covers securing the place and recording the booking; calendar sync and email may follow (FR-056) | External calendar services cannot be relied on to answer within 300 ms. |
| D11 | No opening time in §5 | Optional opening time added (FR-002, FR-044) | Westbrook's primary ask is a sheet that opens at 19:00. |
| D12 | §6.6: selected people become ordinary attendees | Attendees are not revealed to one another for Hidden and Anonymous polls (FR-052) | Booking emails and calendar entries would otherwise undo the privacy setting. |

### Answers to the PRD's open questions

- **Auto-finalize for sign-up sheets**: no; sheets only close.
- **"If need be" wording**: handled by translation, with no per-poll label.
- **Organisation field**: not in v1; a booking question or comment can hold it.
- **Copying the invite list when duplicating**: offered, off by default (FR-007).
- **Pinning a time zone**: not in v1; the zone is always named and switchable.

### Other defaults

- "3–10 proposed times" in G1 describes the typical poll, not a limit; an evening of 10-minute conferences needs more.
- Holding a poll's plain link is enough to view it, subject to visibility. "Invited people only" restricts answering, not viewing.
- On polls where everyone sees everything, the code prompt reveals that an address is already on the poll. This is accepted because participants' names are already visible there.
- A forwarded personal link lets the recipient act as that participant, as with other emailed links. Organizers can replace the link.
- Co-organizers see full conflict details because the PRD gives them the owner's panel; the owner is told before promoting (FR-015).
- Poll data is kept until the poll or owner's account is deleted. Automatic expiry is out of scope.

### Out of scope

- Recurring polls, ranked-choice voting, automatic time finding across participants, collective or round-robin events, platform API endpoints for polls, payment for poll bookings, and new webhook types.
- Changing the ICS Feed app itself. The same valid feeds should be readable in both places, but the calendar check applies stricter rules on which addresses may be contacted, as it is open to people without accounts.

### Dependencies and existing behaviour to account for in planning

- Depends on the existing booking, cancellation, calendar, email, webhook, booking-history, embed, feature-switch and scheduled-work capabilities, and on working outgoing email.
- Existing duplicate-booking protection identifies an accepted booking by owner and exact start and end. As it stands it would block a second person at the same time, so planning must reconcile it with FR-054.
- The existing ICS Feed reader has no address restrictions, time or size limits, and does not return the content of failed reads. It also counts events marked free as busy. FR-058 to FR-063 cannot be met by calling it unchanged.
- The existing protection for user-supplied addresses permits private addresses on self-hosted instances and does not itself cover redirects. It is therefore not sufficient for FR-060 and FR-061.
- Existing calendar entries hide guests from one another only for seated events, so FR-052 needs explicit support.
- The project constitution is still an unfilled template and imposes no additional constraints. Repository engineering rules apply in planning, including splitting delivery into small changes.
