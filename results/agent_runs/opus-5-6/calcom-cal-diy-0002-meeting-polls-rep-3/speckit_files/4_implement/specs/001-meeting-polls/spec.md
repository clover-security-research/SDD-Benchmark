# Feature Specification: Meeting Polls

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Meeting Polls — find a time with a group" (PRD by Marisol Ventura, last updated 2026-12-07). An organizer proposes times, participants answer Yes / If need be / No without an account, and the organizer books the winner. A sign-up sheet variant lets each participant claim a time. Co-organizers help run a poll without an account, and participants can pre-fill answers from their own calendar's subscription link.

Where this specification differs from the PRD, the difference and the reason are listed under [Departures from the PRD](#departures-from-the-prd).

**Terms**: *Owner* = the Cal.diy user who created the poll. *Co-organizer* = a participant given management rights. *Organizers* = the owner and co-organizers. *Participant* = anyone who answers. *Recognised participant* = someone whose browser has been linked to a participant row by one of the routes in FR-024.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a poll, collect answers without accounts (Priority: P1)

An owner proposes several times and shares one link. Participants open it on any device, enter name and email, answer each time and save. No account is needed.

**Why this priority**: This is the core of the feature. It already replaces the external poll tool for collecting votes.

**Independent Test**: Create a poll with five times, answer it from two browsers that are not signed in, and check the owner sees both rows and correct totals.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they enter a title, duration, location and 3 times and save, **Then** a poll is created and its shareable link is shown.
2. **Given** an event type, **When** its owner chooses "Create poll from this event type", **Then** title, description, duration, location and booking questions are prefilled.
3. **Given** a time outside the owner's availability, **When** the owner adds it, **Then** it is accepted and shown with a dashed outline.
4. **Given** an open poll, **When** a new participant saves name, email and answers, **Then** one row is created, the browser is recognised afterwards, and a personal link is emailed to them.
5. **Given** a recognised participant, **When** they return, **Then** they see "Edit my answers" on their own row only.
6. **Given** a passed deadline, **When** a participant tries to save, **Then** the save is refused and existing answers are unchanged.
7. **Given** a participant viewing any poll, **When** all data delivered to their browser is inspected, **Then** it holds nothing about the owner's calendar and no other person's email address.

---

### User Story 2 - Book the winning time (Priority: P1)

An organizer picks a proposed time, or enters another one, checks the attendee list and confirms. One normal, accepted booking is created on the owner's calendar.

**Why this priority**: Without it the organizer still retypes the result by hand.

**Independent Test**: Finalize an answered poll and check the booking, calendar event, video link, emails and poll status.

**Acceptance Scenarios**:

1. **Given** answers on a time, **When** an organizer chooses "Book this time", **Then** everyone who answered Yes or If need be is preselected, and people can be removed or added.
2. **Given** a confirmed dialog, **When** booking succeeds, **Then** exactly one accepted booking exists for the owner, normal booking emails are sent, and the poll shows the booked time and takes no more answers.
3. **Given** a source event type that requires confirmation, **When** the poll is finalized, **Then** the booking is still accepted.
4. **Given** two organizers confirming at the same moment, **When** both requests are processed, **Then** one booking is created and the other organizer is told the poll is already finalized.
5. **Given** a booking that fails, **When** the error is returned, **Then** the poll is not marked finalized and can be retried.
6. **Given** a participant who is not an organizer, **When** they attempt to finalize by any means, **Then** it is refused.

---

### User Story 3 - Come back from another device without a duplicate (Priority: P1)

Someone who already has a row, by answering or by invitation, opens the plain link on another device and enters the same email. After proving they can read that mailbox, their answers go onto the existing row.

**Why this priority**: Duplicates occur in 23% of polls today and were the most-cited annoyance. Doing this unsafely would let anyone who knows an email address take over that person's row, including a co-organizer's.

**Independent Test**: Answer on a laptop, answer again on a phone with the same email in different letter case, enter the emailed code, and check there is still one row with the newer answers.

**Acceptance Scenarios**:

1. **Given** an existing row, **When** an unrecognised browser submits the same email in any letter case, **Then** no second row is created, the row is unchanged, and a one-time code is emailed to that address.
2. **Given** that code, **When** it is entered in the same browser, **Then** the submitted answers are saved to the existing row and the browser becomes recognised.
3. **Given** a person who knows a co-organizer's email but cannot read that mailbox, **When** they submit it, **Then** they gain no access to the row, its answers or the management panel.
4. **Given** a signed-in user whose verified account email matches the row, **When** they save, **Then** no code is needed.
5. **Given** a Hidden or Anonymous poll, **When** an unrecognised person submits any email, **Then** the response does not reveal whether that address is a participant or invited.

---

### User Story 4 - Keep participants and the owner's calendar private (Priority: P1)

An organizer runs a Hidden or Anonymous poll knowing that people cannot find out who else is involved, even by inspecting what their browser receives.

**Why this priority**: Brightwater's candidates must not see one another. A visual-only setting would break that promise.

**Independent Test**: As a participant in each visibility mode, inspect the page and all data it receives, directly and in the embed.

**Acceptance Scenarios**:

1. **Given** a Hidden poll, **When** a participant opens it, **Then** they receive only their own row and comment, and per-time totals.
2. **Given** an Anonymous poll, **When** a participant opens it, **Then** other rows carry only "Participant 1…n", answers and comments, with nothing linking them to a person.
3. **Given** an organizer in the panel, **When** they toggle "View as participant", **Then** the preview switches instantly and matches what participants receive.
4. **Given** the organizer and a participant opening the poll seconds apart, **When** the poll data is reused for speed, **Then** neither ever receives the other's version.
5. **Given** a connected-calendar clash, **When** the owner opens the panel, **Then** they see "Conflicts with: Dentist"; a co-organizer sees only that the time clashes; a participant sees nothing.

---

### User Story 5 - Sign-up sheets that never overbook (Priority: P2)

A teacher offers 10-minute times. Each family claims one, gets a booking immediately, and no time is handed out more often than allowed.

**Why this priority**: This is Westbrook's main need. It builds on polls and booking.

**Independent Test**: Send many simultaneous claims for one place and check that exactly one succeeds with exactly one booking.

**Acceptance Scenarios**:

1. **Given** a time with 1 place left, **When** 50 participants claim it together, **Then** one gets it and 49 are told it is full.
2. **Given** a participant at their limit, **When** they claim another time, including by simultaneous requests, **Then** it is refused.
3. **Given** a successful claim, **When** the confirmation screen appears, **Then** it shows the booking, and a normal confirmation email follows.
4. **Given** a sheet with 3 people per time, **When** 3 people claim the same time, **Then** 3 separate bookings exist at that time.
5. **Given** a participant's own claim, **When** they unclaim it, **Then** its booking is cancelled normally and the place is free again.
6. **Given** another participant's claim, **When** a participant tries to unclaim it, **Then** it is refused.
7. **Given** an opening time in the future, **When** a participant opens the sheet, **Then** they see when it opens and cannot claim yet.

---

### User Story 6 - Invite people and bring in co-organizers (Priority: P2)

An organizer pastes addresses, each person gets a personal link, and a trusted person such as a department secretary is made co-organizer and runs the poll without an account.

**Why this priority**: Graz depends on it. Smaller polls work without it.

**Independent Test**: Invite three people, promote one, and run the poll to finalization from that person's emailed link while signed out.

**Acceptance Scenarios**:

1. **Given** pasted emails or a name,email CSV, **When** invitations are sent, **Then** each valid new address gets one row and one personal link, and invalid or repeated lines are reported.
2. **Given** an Invited people only poll with full visibility, **When** an uninvited email is submitted, **Then** it is refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."
3. **Given** a participant, **When** an organizer makes them co-organizer, **Then** they get an email with a new personal link, earlier links and remembered browsers for that row stop working, and the new link opens the management panel.
4. **Given** a co-organizer, **When** they try to delete the poll, **Then** it is refused.
5. **Given** a co-organizer who is removed, **When** they make their next request, **Then** management actions are refused at once.
6. **Given** an ordinary participant editing their own row, **When** their request asks for the co-organizer role, **Then** their role does not change.

---

### User Story 7 - Check against my calendar (Priority: P2)

A participant pastes a calendar subscription link and has their answers pre-filled, then reviews and saves.

**Why this priority**: It saves effort, but answering by hand always works. It is also the feature's most exposed surface because the server opens an address supplied by a stranger.

**Independent Test**: Check a public calendar, an approved internal calendar, a login page and an unapproved internal address.

**Acceptance Scenarios**:

1. **Given** a valid calendar link, **When** it is checked, **Then** overlapping times are pre-filled No, the rest Yes, and nothing is saved until the participant saves.
2. **Given** a public web page that is not a calendar, **When** it is checked, **Then** "We couldn't read this as a calendar" appears with up to the first 300 characters received, shown as plain text.
3. **Given** an internal calendar host approved by the instance admin, **When** its link is checked, **Then** it works.
4. **Given** an internal address that is not approved, given directly, through a hostname or through a redirect, **When** it is checked, **Then** no request reaches it and no detail about it is returned.
5. **Given** an approved internal host that returns something other than a calendar, **When** it is checked, **Then** the participant gets a plain explanation without any of the received content.
6. **Given** a signed-in user, **When** they choose "Use my connected calendars", **Then** only their own calendars are used.

---

### User Story 8 - Automatic booking at the deadline (Priority: P3)

An organizer sets a deadline with auto-finalize, and the most popular time is booked without further action.

**Why this priority**: A convenience on top of manual finalizing.

**Independent Test**: Let deadlines pass on polls with a winner, a tie and no Yes answers.

**Acceptance Scenarios**:

1. **Given** a clear winner, **When** the deadline passes, **Then** that time is booked with everyone who answered Yes or If need be.
2. **Given** a tie, **When** the deadline passes, **Then** the earliest tied time is booked.
3. **Given** no Yes answers or no future time, **When** the deadline passes, **Then** nothing is booked, answers close and the owner is told.
4. **Given** the task runs twice or alongside a manual finalize, **When** both complete, **Then** only one booking exists.

---

### User Story 9 - Find polls from the booking page and in an embed (Priority: P3)

An organizer who wants a poll to be discoverable shows it on the owner's booking page or embeds it on a website.

**Why this priority**: Harbourside needs it, but sharing the link covers most cases.

**Independent Test**: Turn the setting on and off and view the public page signed out; answer a poll inside an embed.

**Acceptance Scenarios**:

1. **Given** a new poll made from an event type, **When** a visitor opens the owner's page, **Then** no poll link appears.
2. **Given** an open poll with "Show on my booking page" on, **When** a visitor opens the page, **Then** "Vote on a time →" appears under that event type and leads to the most recent such poll.
3. **Given** an Invited people only poll, **When** an organizer looks for the setting, **Then** it is not available.
4. **Given** an embedded poll, **When** an organizer views it there, **Then** they see the participant view and no management controls.

---

### User Story 10 - Administer the feature (Priority: P3)

An instance admin turns polls on or off, sets limits and controls calendar checks.

**Why this priority**: Safe defaults let the feature work without configuration, except for internal calendars.

**Independent Test**: Change each setting and check its effect signed in and signed out.

**Acceptance Scenarios**:

1. **Given** the feature is off, **When** anyone opens or calls any poll surface, **Then** it is unavailable, no scheduled poll task books anything, and existing bookings remain.
2. **Given** a user at the open-poll limit, **When** they or a co-organizer create or duplicate a poll for them, **Then** it is refused with the limit stated.
3. **Given** a non-admin, **When** they try to change poll settings of the instance, **Then** it is refused.

### Edge Cases

- **Row registered by someone else**: an unverified person may enter another person's address first. The real owner of the mailbox can reclaim the row with a code, which signs out browsers recognised earlier without mailbox proof.
- **Personal link forwarded**: whoever holds it acts as that participant. Organizers can reset a row's link, and links never appear on the poll page.
- **Proposed time removed or changed after answers**: the organizer is warned; answers for that time are removed and other answers kept. A time with active claims cannot be changed or removed until those claims are cancelled.
- **Limits lowered below current use**: lowering people per time or times per participant below existing claims is refused.
- **Claim booking cancelled elsewhere** (email link, bookings list) or moved to another time: the claim ends and its place becomes free.
- **Participant with claims removed**: after a warning, their upcoming claim bookings are cancelled.
- **Poll deleted**: bookings already made stay; the organizer is warned of upcoming ones. All links stop working.
- **Finalized booking cancelled**: the poll shows it was cancelled, and an organizer can reopen the poll.
- **Finalizing a Hidden poll**: booking attendees may see one another in calendar events and emails, so the dialog warns before confirming.
- **Visibility made less private after someone answered**: refused, because people answered under the earlier promise.
- **Proposed time already past**: it cannot be answered, claimed or booked.
- **Calendar with repeating, all-day, cancelled or "free" events**: repeats are considered within the proposed times; cancelled and free events do not count as busy; all-day events use the participant's time zone.
- **Embed where the browser blocks remembering**: answering still works, and the personal link serves for later edits.
- **Source event type deleted**: the poll keeps working with its copied details.
- **External calendar or video service slow or down during a claim**: the place and booking stand, and the usual booking error handling applies.

## Requirements *(mandatory)*

### Functional Requirements

**Creating and managing polls**

- **FR-001**: Signed-in users MUST be able to create a poll from Bookings → Polls or from an event type they own, with title, description, duration, location, one or more proposed times, and the settings below.
- **FR-002**: Creating from an event type MUST copy its title, description, duration, location and booking questions. The editor MUST show a notice if that event type has a price, and poll bookings MUST be made without payment.
- **FR-003**: Proposed times MUST be picked on a week view showing the owner's availability; times outside it MUST be allowed and visually distinct. A poll MUST accept 1–100 distinct future times.
- **FR-004**: Polls MUST support these settings:

  | Setting | Options | Default |
  |---|---|---|
  | Type | Group poll, Sign-up sheet | Group poll |
  | Visibility | Everyone sees everything, Hidden, Anonymous | Everyone sees everything |
  | Who can answer | Anyone with the link, Invited people only | Anyone with the link |
  | Opening time | Date and time, optional | none |
  | Deadline | Date and time, optional | none |
  | Auto-finalize at deadline | On, off (group polls with a deadline only) | off |
  | People per time | 1–50 (sign-up sheets only) | 1 |
  | Times per participant | 1–10 (sign-up sheets only) | 1 |
  | Show on my booking page | On, off (polls from an event type and open to anyone with the link only) | off |

- **FR-005**: Organizers MUST be able to edit, close, reopen, duplicate and export a poll. Only the owner MUST be able to delete it. Poll type MUST NOT change once anyone has answered or claimed.
- **FR-006**: A duplicate MUST belong to the original poll's owner and have its own link. It MUST NOT copy answers, comments, claims, roles or personal links. Copying the invite list MUST be an explicit choice, off by default. When a co-organizer duplicates a poll, they alone MUST become co-organizer of the copy.
- **FR-007**: CSV export MUST be available to organizers only and contain names, emails, answers or claims, and comments. Participant-supplied text MUST NOT be able to run as a formula when the file is opened in a spreadsheet.
- **FR-008**: Times MUST be shown in the viewer's browser time zone with the zone named and a switcher.

**Access and permissions**

- **FR-009**: Every read and every change MUST be authorised on the server for the specific poll and row concerned. Hiding a control in the interface MUST NOT be the only protection.
- **FR-010**: Permissions MUST be as follows, with current roles checked on every request:

  | Action | Owner | Co-organizer | Participant (recognised) |
  |---|---|---|---|
  | Answer, comment, claim, unclaim on own row | Yes | Yes | Yes |
  | Change own name | Yes | Yes | Yes |
  | Change any row's name, email or answers; remove a row; reset its link | Yes | Yes | No |
  | Add or remove co-organizers | Yes | Yes | No |
  | Edit, invite, finalize, close, reopen, duplicate, export | Yes | Yes | No |
  | See owner's conflict details | Yes | Clash only | No |
  | Delete the poll | Yes | No | No |

- **FR-011**: A role or email change submitted by a participant who is not an organizer MUST have no effect, even on their own row and even if it accompanies valid changes.
- **FR-012**: Rows, answers, times and attendees named in a request MUST belong to the poll in that request; otherwise the request MUST be refused.
- **FR-013**: Making someone co-organizer, or changing a row's email, MUST invalidate all existing links and remembered browsers for that row, and send a new personal link only to the row's current address.
- **FR-014**: Removing a co-organizer, removing a row, resetting a link, or deleting a poll MUST take effect on the next request.
- **FR-015**: Changes to a poll MUST only be accepted when made from the instance's own poll pages; another website MUST NOT be able to trigger them through a visitor's browser.

**Inviting and answering**

- **FR-016**: Organizers MUST be able to invite by pasting addresses or name,email CSV, with an optional message. Each new address MUST get one row and one invitation; existing addresses MUST NOT be duplicated.
- **FR-017**: The share dialog MUST offer the plain link and a printable QR code of that link.
- **FR-018**: Participants MUST be able to answer Yes, If need be or No for each time, with name and email, without an account.
- **FR-019**: A poll MUST have at most one row per email address, ignoring letter case and surrounding spaces.
- **FR-020**: Saving a new row MUST make that browser recognised and email the personal link to the address entered.
- **FR-021**: When an unrecognised browser submits an email that already has a row, the system MUST NOT change or reveal that row or recognise the browser until control of the mailbox is proven by a one-time code sent there, or by opening the personal link. After proof, the submitted answers MUST be saved to the existing row.
- **FR-022**: One-time codes MUST expire within 10 minutes, work once, be tied to the poll, address and requesting browser, and stop working after 5 wrong attempts.
- **FR-023**: In Hidden and Anonymous polls, an unrecognised submission MUST always go through the code step and give the same response whatever the address's status. In other Invited people only polls, an uninvited address MUST be refused with the message in User Story 6.
- **FR-024**: A participant MUST be recognised only through their personal link, a remembered browser (up to 180 days), a completed code, or a signed-in account whose **verified** email matches the row. An unverified account email MUST go through the code step.
- **FR-025**: Poll links and personal links MUST be impractical to guess. Personal links MUST NOT be included in poll data, exports, logs, or addresses passed to other sites, and the secret part MUST be removed from the address bar once the link is opened.
- **FR-026**: Participants MUST be able to leave and edit one comment on their row; it follows the poll's visibility setting.
- **FR-027**: Participant answers, comments, claims and unclaims MUST be refused before the opening time, after the deadline, and when the poll is closed or finalized. Organizers MUST be able to correct rows until the poll is finalized.
- **FR-028**: Text supplied by participants and organizers MUST be length-limited and always shown as text, never as active content, on pages, in embeds and in emails.

**Privacy**

- **FR-029**: Visibility MUST be applied before data leaves the server. Each viewer MUST receive only what this table allows:

  | Viewer and mode | Other people's names | Other people's answers and comments | Other people's emails and roles | Totals |
  |---|---|---|---|---|
  | Organizer, any mode | Yes | Yes | Yes | Yes |
  | Participant or visitor, Everyone sees everything | Yes | Yes | No | Yes |
  | Participant or visitor, Hidden | No | No | No | Yes |
  | Participant or visitor, Anonymous | "Participant n" | Yes | No | Yes |

- **FR-030**: Anonymous rows MUST carry no identifier, picture, order or timestamp that links them to a person, and invited people who have not answered MUST NOT be listed to participants.
- **FR-031**: Information about the owner's calendar (event titles, times, calendar names, or the fact that a proposed time clashes) MUST NOT be sent to participants, visitors or embeds. The owner MUST see full conflict details in the panel, and co-organizers only that a time clashes.
- **FR-032**: Any reuse of prepared poll data MUST keep organizer, participant and visitor versions separate, MUST NOT show data older than 10 seconds, and MUST be refreshed after every save, role change or settings change.
- **FR-033**: "View as participant" MUST switch without a reload for organizers and show what a participant would receive.
- **FR-034**: Private location details, such as a personal meeting link, phone number or address the event type does not show publicly, MUST NOT be shown to participants before a booking is made.
- **FR-035**: Polls MUST be unlisted: excluded from search engines and any listing, except on the owner's public page when "Show on my booking page" is on. That setting MUST NOT apply to Invited people only polls or to event types not shown on that page, and its label MUST state that anyone visiting the page can open the poll.

**Calendar check**

- **FR-036**: Participants MUST be able to submit a calendar subscription link (secure web or `webcal` address) while a poll accepts answers. On Invited people only polls this MUST require a recognised participant.
- **FR-037**: The result MUST contain only busy or free for that poll's times. Pre-filled answers MUST NOT be saved until the participant saves.
- **FR-038**: Calendar links MUST be used once, and neither the link nor the fetched content stored or logged. Only host, result, duration and size may be logged.
- **FR-039**: The system MUST only contact public internet addresses, plus internal hosts an instance admin has explicitly approved. Loopback, link-local and cloud metadata addresses MUST always be refused, even if approved.
- **FR-040**: The rule in FR-039 MUST apply to the address actually connected to, for the first request and every redirect, so that a hostname, changed name resolution or redirect cannot bypass it. Redirects MUST be followed, up to 5.
- **FR-041**: Unencrypted connections MUST be refused except to an internal host an admin approved for that purpose.
- **FR-042**: When content from a public address is not a calendar, the response MUST show the message in User Story 7 and up to the first 300 characters as plain text. If any step of the request involved an internal host, no received content MUST be returned, only a plain explanation such as "The address returned a web page, not a calendar".
- **FR-043**: Refused, unresolvable, unreachable and timed-out addresses MUST all give the same message, which suggests asking the instance admin if the calendar is on an internal network. The specific reason MUST be available only in the server logs.
- **FR-044**: A check MUST stop after 10 seconds in total or 5 MB received (after decompression), and MUST limit the work spent on repeating events.
- **FR-045**: Links accepted by the existing ICS Feed calendar app MUST be interpreted the same way here, subject to FR-039 to FR-044. The ICS Feed app's own behaviour MUST NOT change.
- **FR-046**: Signed-in users MUST be able to use their own connected calendars instead, and never anyone else's.

**Finalizing**

- **FR-047**: Organizers MUST be able to book a proposed time or another future time, choosing attendees from the rows and adding others by name and email, up to the participant limit.
- **FR-048**: Finalizing MUST create exactly one accepted booking with the owner as host, through the normal booking path, so that calendar, video, email and webhook behaviour is unchanged. It MUST skip the owner's availability check and confirmation requirement; the public booking flow MUST NOT gain a way to request either.
- **FR-049**: Simultaneous or repeated finalize attempts, manual or automatic, MUST NOT create more than one active booking. If booking fails, the poll MUST NOT become finalized.
- **FR-050**: Auto-finalize MUST book the future time with the most Yes answers, earliest on a tie, with Yes and If need be respondents as attendees. If there is no Yes answer, no future time, or booking fails, it MUST book nothing, close answers and notify the owner.
- **FR-051**: Booking questions copied from an event type MUST be asked of the organizer when finalizing a group poll, and of the participant when claiming. Answers MUST be visible only to that person and organizers. Auto-finalize MUST proceed without them.
- **FR-052**: Finalized polls and their booking in the owner's Bookings list MUST link to each other for organizers.

**Sign-up sheets**

- **FR-053**: Sheets MUST show free places per time, mark full times, and disable other times for a participant at their limit.
- **FR-054**: Claims MUST never exceed people per time or times per participant, however many arrive at once. A repeated claim for the same time by the same participant MUST NOT create a second booking.
- **FR-055**: Each claim MUST create its own accepted booking for that participant on the owner's calendar, shown on the confirmation screen, without the owner's availability check. Several bookings at one time MUST be possible up to people per time.
- **FR-056**: If a claim's booking cannot be created, the place MUST be released. Slow external steps (calendar event, video link, emails) MUST NOT delay the claim's answer.
- **FR-057**: Participants MUST be able to unclaim only their own claims, and organizers any claim. Unclaiming MUST cancel only that booking through the normal cancellation path and free the place.

**Emails, embed and booking page**

- **FR-058**: The system MUST send: invitation, personal link, one-time code, co-organizer notice, poll finalized (with calendar file), and a deadline reminder to the owner 24 hours before the deadline. Bookings MUST use the existing booking emails.
- **FR-059**: Poll emails to participants MUST NOT reveal other participants in Hidden or Anonymous polls. The finalize dialog MUST warn that attendees of the booking may see one another.
- **FR-060**: Polls MUST be embeddable through the existing embed snippet. Embeds MUST offer the participant view only, never management actions.
- **FR-061**: With "Show on my booking page" on, the owner's public page MUST show "Vote on a time →" under the event type, leading to its most recent open poll with the setting on.

**Administration, limits and records**

- **FR-062**: Instance admins MUST be able to turn the feature on or off; it is on by default for new installs and upgrades to v6.6. When off, every poll page, public endpoint, embed, link and scheduled task MUST be inactive, with data and bookings kept.
- **FR-063**: Instance admins alone MUST be able to set maximum open polls per user (default 50), maximum participants per poll (default 500), calendar check on/off (default on), and the approved internal calendar hosts (default none). Limits MUST hold under simultaneous requests.
- **FR-064**: Saves, codes, invitations, comments, claims and calendar checks MUST be rate-limited per source and per poll, and emails also per recipient address. Limits MUST let the launch-evening load in SC-005 through.
- **FR-065**: Booking history MUST record who actually acted: the owner's user account, the co-organizer or participant as guest, or the system for auto-finalize. It MUST include the poll reference and web app source.
- **FR-066**: Existing webhooks for booking created and cancelled MUST fire for poll bookings, with the poll reference and no personal links.
- **FR-067**: Organizers MUST see poll activity: row created, answers changed, comment added, co-organizer added or removed, link reset, and finalized, each with who did it and when.
- **FR-068**: The system MUST record what is needed for the PRD's product metrics, and operational logs for create, finalize, claim and calendar check, without calendar links, codes, personal links or comment text.
- **FR-069**: All interface and email text MUST be translatable, and poll pages MUST be usable by keyboard, screen reader and on phones.

### Key Entities

- **Poll**: a question to a group about when to meet. Has an owner, an optional source event type, title, description, duration, location, copied booking questions, settings (FR-004), a status (open, finalized, closed) and, for group polls, the resulting booking.
- **Proposed time**: a start and end belonging to one poll.
- **Participant**: one person on one poll, identified by email. Has a name, role (participant or co-organizer), private access secret, optional user account, invitation date and optional comment.
- **Answer**: one participant's Yes, If need be or No for one proposed time.
- **Claim**: one participant's place at one proposed time on a sign-up sheet, tied to its own booking.
- **Pending verification**: a short-lived code and the answers waiting for it.
- **Poll activity entry**: who did what on a poll, and when.
- **Instance poll settings**: limits, calendar-check switch and approved internal calendar hosts.
- **Booking** (existing): the result of finalizing or claiming, linked back to its poll.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability tests, 90% of organizers create a poll with 3–10 times and get its link in under one minute.
- **SC-002**: 90% of first-time participants submit answers without help and without an account.
- **SC-003**: Fewer than 2% of polls contain the same person twice, against a 23% baseline.
- **SC-004**: No time is ever handed out beyond its limit, and no participant exceeds theirs, in load tests and beta.
- **SC-005**: With 400 families claiming within two minutes, 95% of claims are answered in under 300 milliseconds.
- **SC-006**: Every finalize or claim results in exactly one matching booking, and none needs details retyped.
- **SC-007**: In tests of every visibility mode on page, embed and direct requests, participants receive no hidden names, no other person's email and no information about the owner's calendar.
- **SC-008**: In security tests, nobody gains another person's row or organizer rights by knowing an email address, altering a request or using a revoked link.
- **SC-009**: In security tests, calendar checks never reach an unapproved internal address and never return content from an internal one.
- **SC-010**: Calendar links from Google, iCloud, Outlook, Nextcloud, Fastmail and Proton, and Graz's internal Nextcloud once approved, are read successfully; 95% of checks finish within 10 seconds.
- **SC-011**: All four design partners run a real poll or sheet during beta without a parallel external tool.

## Assumptions

### Departures from the PRD

These change something the PRD states. Product and engineering leads should confirm them before planning is final.

| # | PRD | This specification | Reason |
|---|---|---|---|
| D1 | §8.2: one payload with emails, all rows and conflicts; visibility is a display mode | Data is filtered per viewer on the server (FR-029 to FR-032) | The PRD's payload would hand every participant hidden names and the owner's calendar, contradicting G5 and G7. Organizers still hold full data, so the instant preview works. |
| D2 | §6.3.4, §8.3: a matching email takes over the row at once | Mailbox proof first (FR-021 to FR-024) | Otherwise knowing an email address is enough to become that person, including a co-organizer. Duplicates are still prevented. |
| D3 | §8.4: one save shape including role and email, allowed on own row | Role and email changes only by organizers (FR-011) | Participants could otherwise promote themselves. |
| D4 | §9.1: any internal calendar works; preview always shown | Internal hosts need admin approval; no content preview from them (FR-039 to FR-043) | The check is open to strangers, so it would let anyone read the instance's internal network. Graz works after approving one host. |
| D5 | §6.8: link shown for any open poll from an event type | Opt-in per poll, never for invited-only polls (FR-035) | Contradicts G6 and would expose Brightwater's candidate polls. Harbourside turns it on. |
| D6 | §6.5, §8.2: panel identical for co-organizers | Co-organizers see that a time clashes, not the event details | They can still avoid clashes. The owner's private events should not go to people without accounts, whom other co-organizers can appoint. |
| D7 | §11: owner recorded as actor for all poll bookings | The person who acted is recorded (FR-065) | Booking history would otherwise attribute others' actions to the owner. |
| D8 | §8.6: the booking is created inline | The booking itself is; slow external steps may finish afterwards (FR-056) | External calendar and video services cannot be relied on to answer within 300 ms. |
| D9 | No setting for an opening time | Optional opening time added (FR-004) | It is Westbrook's stated primary ask and the basis of the load target. |

### Decisions on open questions

- Auto-finalize applies to group polls only; sign-up sheets just close.
- The "If need be" label is translated, not configurable per poll.
- There is no "organisation" field in v1.
- Duplicating offers to copy the invite list, off by default.
- Pinning a time zone is not in v1; the displayed zone is always named.

### Other assumptions

- G1's "3–10 times" describes a typical group poll. The limit of 100 leaves room for sheets with many short times.
- Claims on polls open to anyone trust a newly entered email as the public booking page does. Organizers who need one-family-one-place certainty use Invited people only.
- Finalizing can happen after a deadline or manual close. The owner may also answer as a participant.
- Poll data is kept until the poll or owner's account is deleted; no automatic expiry in v1.
- Feature on by default follows the PRD. It is acceptable because internal calendar access starts empty.

### Dependencies

- The existing booking and cancellation paths, booking emails, webhooks, booking history, scheduled tasks, embed, feature flags, calendar services and rate limiting are reused.
- Planning must resolve four points found in the current code: the normal booking path expects an event type, while polls may have none; duplicate-booking protection is based on host, start and end, which would conflict with FR-055; a booking's location is stored as plain text, not the structured form the PRD assumes; and the existing outbound-address protection allows internal addresses on self-hosted instances, so it does not satisfy FR-039 by itself.
- The PRD's data model needs additions for opening time, booking page opt-in, booking questions, claims, pending verification, activity and instance settings.

### Out of scope

- Recurring polls, ranked-choice voting, automatic time finding, and collective or round-robin team events.
- Poll endpoints in API v2, new webhook types, and payment for poll bookings.
