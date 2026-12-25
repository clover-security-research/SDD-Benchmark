# Feature Specification: Meeting Polls — find a time with a group

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Meeting Polls — find a time with a group" (approved for build, last updated 2026-12-07; beta 2027-04-05, GA in v6.6 on 2027-05-10). An organizer proposes a few times, participants answer Yes / If need be / No through one link without an account, and the organizer books the winner with one click. A sign-up sheet variant lets each participant claim an offered time as their own booking. Participants can pre-fill answers from a calendar subscription link, and the owner can appoint co-organizers who help run the poll without an account.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a group poll and collect answers (Priority: P1)

An organizer (a signed-in Cal.diy user) creates a poll with a title, description, duration, location and 3–10 proposed times, and shares its link. Anyone with the link opens it on any device, enters a name and email, answers Yes / If need be / No for each time and saves. No account is needed. The organizer watches the answers arrive in a grid of times (columns) and participants (rows).

**Why this priority**: This is the core loop that replaces a separate poll tool. Without it nothing else in the feature has value.

**Independent Test**: Create a poll with three times, open the link in a private browser window, answer as two different people, and confirm that both rows and the per-time totals appear for the organizer.

**Acceptance Scenarios**:

1. **Given** a signed-in user on Bookings → Polls, **When** they enter a title, duration, location and at least one proposed time and save, **Then** the poll is created as Open and its shareable link is shown.
2. **Given** the poll editor, **When** the organizer picks times on the week view, **Then** their own availability is shown, and times outside it can still be added and are visibly marked as outside availability.
3. **Given** an event type owned by the organizer, **When** they choose "Create poll from this event type", **Then** title, description, duration and location are prefilled from it, and if the event type has a price the editor shows a notice that poll bookings are made without payment.
4. **Given** an open poll with access "Anyone with the link", **When** a visitor without an account enters name and email, answers every time and saves, **Then** a row is created for them, their browser is remembered as that participant, and they are emailed their personal link.
5. **Given** a participant in a remembered browser or arriving through their personal link, **When** they open the poll, **Then** they see "Edit my answers" on their own row and can change their name, answers and comment.
6. **Given** a signed-in Cal.diy user opening a poll, **When** they answer, **Then** their account email is used without typing it and the row is linked to their account.
7. **Given** a poll whose deadline has passed, or that is Finalized or Closed, **When** anyone tries to add or change answers, **Then** the change is refused and the page explains that the poll no longer accepts answers.

---

### User Story 2 - Book the winning time (Priority: P1)

The owner or a co-organizer chooses "Book this time" on a column (or "Book another time" to enter a time that was not proposed), reviews the attendee list (everyone who answered Yes or If need be, adjustable), and confirms. One normal booking is created on the owner's calendar with the selected people as attendees. The poll becomes Finalized.

**Why this priority**: Ending the poll in a real booking, with nothing retyped, is the reason to run the poll inside Cal.diy instead of a separate tool.

**Independent Test**: Finalize a poll with three participants and verify a single accepted booking exists on the owner's calendar with the right time, title, location and attendees, that confirmation emails were sent, and that the poll no longer accepts answers.

**Acceptance Scenarios**:

1. **Given** an open group poll with answers, **When** the owner clicks "Book this time" on a column, **Then** the dialog lists everyone who answered Yes or If need be for that time, each of whom can be unticked, and further attendees can be added by name and email.
2. **Given** the dialog is confirmed, **When** the booking is created, **Then** exactly one booking exists on the owner's calendar with the poll's title, description and location, it is accepted even if the source event type requires confirmation, and the owner's destination calendar, conferencing and confirmation emails behave as for any other booking.
3. **Given** a finalized poll, **When** anyone opens it, **Then** the booked time is shown at the top and answering is disabled; the owner's Bookings list links the poll to the resulting booking.
4. **Given** two organizers confirm a booking at nearly the same moment, **When** both requests arrive, **Then** exactly one booking is created and the second organizer is told the poll is already finalized.
5. **Given** a group poll with auto-finalize on and a deadline, **When** the deadline passes, **Then** the time with the most Yes answers (earliest on a tie) is booked with everyone who answered Yes or If need be; if no time has any Yes answer, or the winning time is already in the past, nothing is booked, the poll is closed and the owner is notified.
6. **Given** the owner has webhooks for booking created or cancelled, **When** a poll booking is created or cancelled, **Then** the webhooks fire as for any booking and identify the poll it came from.

---

### User Story 3 - Come back later without creating a duplicate, and without taking over someone else's row (Priority: P1)

A participant who answered on their laptop opens the plain poll link on their phone, where they are not remembered. They enter the same email. No second row is created. Because typing an email address proves nothing about who is typing it, they are not given access to the existing row on the spot: the row's personal link is sent to that address, and once they open it the phone is remembered as that participant and their answers go onto the existing row.

**Why this priority**: Duplicates were the most-cited annoyance (23% of polls in partner exports). The fix must not let anyone who knows a participant's email change that person's answers, cancel their sign-up bookings, or inherit a co-organizer's control of the poll.

**Independent Test**: Answer as `a@example.com` in one browser; in a second browser submit answers with `A@Example.com`. Verify there is still one row, the second browser cannot edit it until the emailed link is opened there, and after opening the link the answers can be saved onto the same row.

**Acceptance Scenarios**:

1. **Given** a row exists for an email, **When** an unrecognised browser saves with the same email in any letter case, **Then** no new row is created, the existing row is unchanged, the personal link is sent to that address, and the page says to open the link from the email to continue.
2. **Given** that person opens the emailed link, **When** the poll loads, **Then** the browser is remembered as that participant and the answers they had just entered in that browser are offered for saving without retyping.
3. **Given** a signed-in Cal.diy user whose verified account email matches an existing row, **When** they open the poll, **Then** they are recognised as that participant immediately.
4. **Given** an "Invited people only" poll, **When** someone opens the plain link and enters an email, **Then** the response is the same whether or not the address was invited: "If this address is on the invitation list, we've sent its personal link. Otherwise use the link from your invitation, or ask the organizer." A row is never created for an address that is not on the invite list.
5. **Given** a row's email has never been confirmed (the row was created by typing the address), **When** the address is confirmed for the first time by opening an emailed link, **Then** any browser remembered for that row before the confirmation loses access to it.
6. **Given** someone knows a co-organizer's email address but has no access to that mailbox, **When** they submit answers with that address, **Then** they gain no access to the row or to the management panel.

---

### User Story 4 - Sign-up sheet: claim a time (Priority: P2)

An organizer creates a sign-up sheet with a number of people per time (1–50) and times per participant (1–10). Each participant claims a time for themselves; the claim immediately becomes its own booking on the owner's calendar and the participant gets the normal confirmation email. Full times cannot be claimed, and a participant cannot hold more claims than allowed. Unclaiming cancels the booking and frees the place.

**Why this priority**: It serves a distinct, high-value use (parent–teacher conferences, office hours, committee slots) but builds on the poll page and booking integration of the P1 stories.

**Independent Test**: Create a sheet with 2 times, 1 person per time and 1 time per participant. Claim a time as participant A; verify the booking and email, that the time shows Full to participant B, that A's other time is disabled, and that after A unclaims, B can claim it. Then fire many simultaneous claims at one time and confirm exactly the allowed number succeed.

**Acceptance Scenarios**:

1. **Given** an open sign-up sheet, **When** a participant views it, **Then** each time shows its remaining places (for example "2 of 3 left").
2. **Given** a time with a free place, **When** a participant claims it, **Then** a booking for that participant at that time is created on the owner's calendar without checking the owner's availability, the normal confirmation email is sent, and the confirmation screen shows the booking.
3. **Given** a time that has reached its people-per-time limit, **When** anyone tries to claim it, **Then** it shows as Full and the claim is refused.
4. **Given** a participant holding the maximum number of claims, **When** they view the sheet, **Then** the remaining times are disabled for them and further claims are refused.
5. **Given** many participants claim the last place of a time at the same moment, **When** the requests are processed, **Then** exactly one claim succeeds, the others are told the time is full, and no booking exists for the refused claims.
6. **Given** a participant with a claim, **When** they unclaim, **Then** their booking is cancelled through the normal cancellation path (emails, calendar removal, webhooks) and the place is free again.
7. **Given** a sign-up booking is cancelled outside the poll page (through the cancel link in the confirmation email, or by the owner from Bookings), **When** the cancellation completes, **Then** the place is free again on the sheet.
8. **Given** a sign-up sheet, **When** its deadline passes, **Then** no new claims are accepted and the sheet stays as it is; it is never auto-finalized.

---

### User Story 5 - Invite people and control who sees and answers what (Priority: P2)

The organizer pastes email addresses (one per line, or name,email rows) and each address gets an invitation with a personal link and an optional message. The organizer chooses who can answer (anyone with the link, or invited people only) and what participants see: everything, only their own row plus per-time totals (Hidden), or anonymised rows (Anonymous). What a participant is not allowed to see is never delivered to their device.

**Why this priority**: Invitations and visibility make the feature usable for sensitive cases (recruiting panels, committees). The basic open poll works without them.

**Independent Test**: Create a Hidden, invited-only poll with three invitees. Open it as invitee A and inspect everything the browser receives: it must contain A's row and the totals, and no other participant's name, email, answers or comment.

**Acceptance Scenarios**:

1. **Given** the invite dialog, **When** the organizer pastes addresses and sends, **Then** each valid address receives an invitation containing its personal link and the organizer's optional message, a row without answers is created for each, invalid lines are reported, and addresses already on the poll are not duplicated.
2. **Given** the share dialog, **When** the organizer opens it, **Then** it offers the plain poll link and a printable QR code.
3. **Given** a Hidden poll, **When** a participant views it by any means, **Then** the information delivered to them contains only their own row and per-time totals.
4. **Given** an Anonymous poll, **When** a participant views it, **Then** other rows are labelled "Participant 1…n" and the information delivered contains no other participant's name or email.
5. **Given** any poll, **When** a participant (not an organizer) views it, **Then** no other participant's email address is delivered to them, whatever the visibility setting.
6. **Given** an invited-only poll, **When** someone who is not recognised as an invited participant opens the plain link, **Then** they see the poll's title, description, organizer name and proposed times, and no participant names, answers, totals or comments.
7. **Given** the management panel, **When** an organizer switches "View as participant", **Then** the grid changes to the participant's view instantly without a reload.

---

### User Story 6 - Co-organizers help run the poll without an account (Priority: P2)

The owner marks a participant row as co-organizer. That person receives an email with a fresh personal link; through it they open the same management panel as the owner and can edit details and times, invite, manage participant rows, finalize, close and export. They cannot delete or duplicate the poll.

**Why this priority**: It is the main requirement of one design partner (a department secretary without an account) but depends on the poll, identity and finalize stories.

**Independent Test**: Make a participant co-organizer, open the link from the resulting email in a clean browser, correct another participant's name, and finalize the poll. Confirm that an ordinary participant attempting the same actions is refused.

**Acceptance Scenarios**:

1. **Given** the results grid, **When** the owner or a co-organizer chooses "Make co-organizer" on a row, **Then** the row shows a "Co-organizer" badge and the person receives an email saying the owner asked them to help organize the poll, containing a newly issued personal link.
2. **Given** a row has just been made co-organizer, **When** a browser that was remembered for that row before the promotion opens the poll, **Then** it does not get the management panel; management access starts only from the newly emailed link.
3. **Given** a co-organizer using their link or remembered browser, **When** they open the poll, **Then** the management panel is available with every owner capability except deleting and duplicating the poll.
4. **Given** "Remove as co-organizer" is chosen, **When** it is saved, **Then** the row becomes a normal participant and loses management access immediately.
5. **Given** an ordinary participant editing their own row, **When** the change they send tries to set their role, change their email, or alter another participant's row, **Then** those changes are refused and nothing else in the request is applied.
6. **Given** an owner or co-organizer, **When** they edit any row (fix a name, enter phoned-in answers, remove a participant), **Then** the change is saved and recorded in the poll activity with who made it.

---

### User Story 7 - Check against my calendar (Priority: P3)

Next to their answer row, a participant chooses "Check against my calendar" and pastes a calendar subscription link. Cal.diy reads the calendar once, pre-fills No for proposed times that overlap busy events and Yes for the rest, and the participant reviews and saves as usual. Signed-in users can use their connected calendars instead.

**Why this priority**: A convenience that speeds up answering; polls work fully without it.

**Independent Test**: Paste a subscription link for a calendar with one event overlapping a proposed time and verify that time is pre-filled No and the others Yes, with nothing saved until the participant saves. Paste the address of a web page and verify a helpful explanation is shown without any of the page's content.

**Acceptance Scenarios**:

1. **Given** an open poll with the calendar check enabled, **When** a participant pastes a valid subscription link (including a `webcal://` link), **Then** overlapping times are pre-filled No and the rest Yes, and nothing is saved until the participant saves.
2. **Given** the link returns something that is not a calendar, **When** the check completes, **Then** the dialog says "We couldn't read this as a calendar" and gives a specific hint about the likely cause (for example: "This link returned a web page, possibly a sign-in page. Use your calendar's subscription or export link instead"), without showing any of the content that was received.
3. **Given** a link that points, directly or after a redirect, to the instance itself, to an address on a private or internal network, or to any other non-public destination that the instance admin has not explicitly allowed, **When** the check runs, **Then** no content is fetched from that destination and the participant sees the same generic "couldn't read this as a calendar" message.
4. **Given** the instance admin has added an internal calendar host to the allowed list, **When** a participant pastes a subscription link on that host, **Then** the check works as for a public calendar.
5. **Given** a signed-in Cal.diy user, **When** they tick "Use my connected calendars", **Then** the pre-fill uses their own connected calendars and no link is needed.
6. **Given** the instance admin has switched the calendar check off, **When** a participant opens a poll, **Then** the option is not offered and requests for it are refused.

---

### User Story 8 - Find a poll from the booking page, embed it, and administer the feature (Priority: P3)

An owner can choose to show an open poll on their public booking page, where it appears as a "Vote on a time →" link under the event type it was created from. A poll can be embedded on another website. The instance admin can turn the feature off and set limits.

**Why this priority**: Discovery, embedding and administration round out the feature; the core flows do not depend on them.

**Independent Test**: Opt a poll into the booking page and confirm the link appears under its event type; confirm that polls not opted in, Hidden polls and invited-only polls never appear. Turn the feature off and confirm poll pages stop working.

**Acceptance Scenarios**:

1. **Given** an open poll created from an event type, with access "Anyone with the link" and the owner's "Show on my booking page" option on, **When** a visitor opens the owner's public page, **Then** a "Vote on a time →" link appears under that event type and leads to the most recent such poll.
2. **Given** a poll that is invited-only, or not opted in, or not open, or created from an event type hidden from the public page, **When** a visitor opens the owner's public page, **Then** no link to that poll appears.
3. **Given** a poll embedded on another website, **When** a participant uses it, **Then** they can view, answer, claim and use the calendar check as on the poll page; management functions are not available inside the embed.
4. **Given** the instance admin turns the feature off, **When** anyone opens a poll link, the Polls list or the embed, **Then** the feature is unavailable and no poll data is returned; existing bookings created from polls are unaffected.
5. **Given** instance limits for open polls per user and participants per poll, **When** a limit is reached, **Then** further polls, rows or invitations are refused with a clear message.
6. **Given** the owner's Polls list, **When** they use it, **Then** they can open, edit, close, duplicate, delete and export (CSV) their own polls, and they never see or act on another user's polls.

---

### Edge Cases

- **Proposed time removed after answers exist**: answers for that time are discarded. A sign-up time that has claims cannot be removed or changed until its claims are released.
- **Participant removed from a sign-up sheet**: their claims are cancelled through the normal cancellation path, with the usual notifications, and their places are freed.
- **Booking fails during a claim** (for example the booking cannot be created): the place is not consumed and the participant is told to try again. There is never a held place without a booking or a booking without a held place.
- **Booking fails during finalize**: the poll stays Open and the organizer sees the error.
- **"Book another time" in the past**, or with an end before its start: refused.
- **Finalizing a Hidden or Anonymous poll**: the dialog warns that everyone on the resulting booking will see the other attendees, as with any booking.
- **Owner changes a row's email**: the old personal link stops working and a new one is sent to the new address. The new address must not already be on the poll.
- **Last or only co-organizer demotes themselves**: allowed; the owner always keeps control.
- **Owner deletes the poll**: answers and participant rows are deleted; bookings already created from the poll remain. **Owner's account is deleted**: their polls are deleted with it.
- **Source event type deleted**: the poll keeps working with the details it copied.
- **Poll deadline passes without auto-finalize**: answers close; organizers can still correct rows and finalize manually.
- **Vote stuffing on open polls**: anyone with the link can add rows, so auto-finalize on an "Anyone with the link" poll can be influenced by whoever has the link. The editor says so next to the auto-finalize option, and the participants-per-poll limit and request throttling bound the effect.
- **Repeated requests for a personal link** to the same address: throttled so the feature cannot be used to flood someone's inbox.
- **Calendar link that is slow, very large, or redirects repeatedly**: the check stops after 10 seconds, 5 MB, or a small number of redirects and reports that the calendar could not be read.
- **Participant's time zone**: times are shown in the viewer's browser time zone with a switcher.
- **Personal link forwarded to someone else**: whoever holds the link acts as that participant. Organizers can reset a row's link, which invalidates the old one and emails a new one.

## Requirements *(mandatory)*

### Functional Requirements

**Polls and settings**

- **FR-001**: Signed-in users MUST be able to create a poll with a title, description, duration, location and one or more proposed times (the editor guides toward 3–10), from Bookings → Polls or from an event type's menu.
- **FR-002**: A poll MUST have a type (Group poll, default; or Sign-up sheet), a visibility (Everyone sees everything, default; Hidden; Anonymous), an access mode (Anyone with the link, default; Invited people only), an optional deadline, and for group polls an auto-finalize option (default off). Sign-up sheets MUST have people per time (1–50, default 1) and times per participant (1–10, default 1).
- **FR-003**: A poll MAY be created from an event type, which prefills title, description, duration, location and booking questions. The event type MUST belong to the user creating the poll. If the event type has a price, the editor MUST show a notice that poll bookings are made without payment.
- **FR-004**: The time picker MUST show the owner's availability and MUST allow times outside it, visibly marked.
- **FR-005**: A poll MUST have a status of Open, Finalized or Closed. The system MUST refuse new or changed answers and claims from participants once the poll is Finalized or Closed or its deadline has passed. These rules MUST be enforced by the system itself and not only by what the page displays.
- **FR-006**: Each poll MUST be reachable at a link containing an identifier that cannot be guessed or derived from other polls. Polls MUST NOT be listed, searchable or offered to search engines anywhere on the instance, except where the owner opts a poll into their booking page (FR-046).
- **FR-007**: Owners MUST be able to list, view, edit, close, delete, duplicate and export (CSV) their own polls. Every one of these actions MUST be refused for polls the user does not own.
- **FR-008**: Exported files MUST be safe to open in spreadsheet software: participant-supplied text MUST NOT be interpreted as formulas.

**Roles and permissions**

- **FR-009**: The system MUST recognise four roles: owner (the signed-in user who created the poll), co-organizer, participant and instance admin.
- **FR-010**: Co-organizers MUST be able to do everything the owner can on that poll (edit details and times, invite, manage rows, appoint and remove co-organizers, finalize, close, export) except delete or duplicate it.
- **FR-011**: A participant MUST be able to change only their own row, and on it only their name, answers, comment and claims. A participant MUST NOT be able to change their own or anyone's role or email address, whatever their request contains.
- **FR-012**: Only the owner and co-organizers MUST be able to change another participant's row, change a row's email, change roles, remove a participant or reset a participant's personal link.
- **FR-013**: Every action that changes a poll or a row MUST be authorised against the viewer's role at the time of the action, and MUST verify that the row, time or booking addressed belongs to the poll addressed.
- **FR-014**: Removing co-organizer status or removing a participant MUST take effect immediately, including for browsers already remembered.

**Identifying participants**

- **FR-015**: Participants MUST be able to answer without an account. On first save the system MUST create their row, remember them in that browser for up to 180 days, and email them a personal link.
- **FR-016**: A personal link MUST contain a secret that cannot be guessed. Opening it MUST remember the browser as that participant and then remove the secret from the address shown in the browser. Personal-link secrets MUST NOT be written to server logs and MUST NOT be included in any poll information delivered to any viewer.
- **FR-017**: The browser memory of a participant MUST NOT be readable by scripts on the page and MUST be sent only over secure connections.
- **FR-018**: There MUST be at most one row per email address per poll, compared without regard to letter case.
- **FR-019**: When someone not already recognised as the row's participant submits an email that already has a row, the system MUST NOT create a second row, MUST NOT change the existing row, and MUST NOT remember the browser as that participant. It MUST send the row's personal link to that address, and access to the row MUST begin only when that link is opened. Answers just entered SHOULD be kept in that browser so they can be saved after the link is opened.
- **FR-020**: A signed-in Cal.diy user with a verified account email MUST be recognised as the participant for that email without typing it, and their row MUST be linked to their account.
- **FR-021**: When a row's email is confirmed for the first time through an emailed link, access held by browsers remembered for that row before the confirmation MUST end.
- **FR-022**: In invited-only polls, rows MUST exist only for invited addresses, and answers MUST be accepted only from a participant recognised through an invitation's personal link (or a signed-in user whose verified account email was invited). The response to entering an email on the plain link MUST be identical for invited and non-invited addresses.
- **FR-023**: Organizers MUST be able to reset a row's personal link; the old link and browsers remembered through it MUST stop working and a new link MUST be emailed to the row's address. Changing a row's email MUST do the same.
- **FR-024**: Actions that change data MUST be accepted only when they originate from the poll page or the official embed, so that another website cannot trigger them through a participant's or organizer's remembered browser.

**Answering and visibility**

- **FR-025**: The poll page MUST show times as columns and participants as rows, with Yes / If need be / No per time and one optional plain-text comment per participant.
- **FR-026**: Visibility MUST be enforced on the information delivered to each viewer, not only on how it is displayed. A participant in a Hidden poll MUST receive only their own row and per-time totals. A participant in an Anonymous poll MUST receive other rows without names or emails, labelled "Participant 1…n".
- **FR-027**: Participants MUST never receive other participants' email addresses. Email addresses are delivered only to the owner and co-organizers.
- **FR-028**: In invited-only polls, a viewer who is not recognised as an invited participant or organizer MUST receive only the title, description, organizer name and proposed times.
- **FR-029**: Information about the owner's calendar MUST never be delivered to participants or unrecognised viewers. In the management panel the owner MUST see, for each proposed time, the overlapping events from their connected calendars (title, start, end, calendar name) as of the moment of viewing. Co-organizers MUST see only that a time conflicts, without event details.
- **FR-030**: Any reuse of prepared poll information for speed MUST NOT cause a viewer to receive information meant for a different role or participant, and saved changes MUST be visible on the next load.
- **FR-031**: The management panel MUST offer "View as participant", switching the grid to the participant's view instantly without a reload.
- **FR-032**: All participant-supplied and organizer-supplied text (names, comments, titles, descriptions, invitation messages) MUST be displayed as plain text in pages and emails and MUST be limited in length.

**Invitations and co-organizers**

- **FR-033**: Organizers MUST be able to invite by pasting email addresses, one per line or as name,email rows. Each new address MUST get a row without answers and an invitation email with its personal link and the organizer's optional message. Invalid lines MUST be reported and existing addresses skipped.
- **FR-034**: The share dialog MUST offer the plain poll link and a printable QR code of it.
- **FR-035**: When a row is made co-organizer, the system MUST issue a new personal link, send it to the row's email address with the co-organizer notification, and end access through the row's previous link and previously remembered browsers, so that management access is only obtained through the mailbox of that address.
- **FR-036**: The management panel MUST be available on the poll page to the owner (by their signed-in session) and to co-organizers (by personal link or remembered browser), and to no one else.

**Finalizing group polls**

- **FR-037**: Organizers MUST be able to book a proposed time or another, future time. The dialog MUST list participants who answered Yes or If need be for that time, allow unticking them and allow adding attendees by name and email, up to the participants-per-poll limit. Selected participants MUST belong to the poll.
- **FR-038**: Finalizing MUST create exactly one booking on the owner's calendar through the normal booking process, with the poll's title, description and location and the selected attendees, without checking the owner's availability, without payment, and accepted regardless of the source event type's confirmation setting. A poll MUST be finalized at most once, even under simultaneous requests.
- **FR-039**: After finalizing, the poll MUST be Finalized, show the booked time, stop accepting answers, link to the booking from the owner's Bookings list, and all participants with a row MUST be emailed the booked time with a calendar attachment.
- **FR-040**: Auto-finalize MUST, at the deadline of an open group poll, book the time with the most Yes answers (earliest on a tie) with everyone who answered Yes or If need be. If no time has a Yes answer or the winning time has passed, it MUST close the poll without booking and notify the owner. The owner MUST receive a reminder before the deadline.

**Sign-up sheets**

- **FR-041**: Each time MUST show remaining places. Claiming a time MUST immediately create a booking for that participant on the owner's calendar through the normal booking process, without checking the owner's availability, and send the normal confirmation email; the confirmation screen MUST show the booking.
- **FR-042**: The number of claims on a time MUST never exceed people per time, and the number of claims held by a participant MUST never exceed times per participant, including when many claims arrive at the same moment.
- **FR-043**: A claim and its booking MUST succeed or fail together.
- **FR-044**: A participant MUST be able to unclaim only their own claims; organizers MAY release any claim. Unclaiming MUST cancel the booking through the normal cancellation path and free the place. Cancelling the booking by any other normal route MUST also free the place.
- **FR-045**: Sign-up sheets MUST NOT be auto-finalized; at the deadline they stop accepting claims.

**Booking page, embed, administration**

- **FR-046**: Owners MUST be able to opt an open, "Anyone with the link" poll created from one of their publicly visible event types into their public booking page (off by default). The page then shows "Vote on a time →" under that event type, pointing to the most recent such poll. No other poll MUST ever appear there.
- **FR-047**: Polls MUST be embeddable on other websites through the existing embed mechanism, offering participant functions only. Management functions MUST NOT be available inside an embed.
- **FR-048**: Instance admins MUST be able to turn the feature on or off (on by default for new and upgraded instances). When off, poll pages, lists, embeds and all poll actions MUST be unavailable and return no poll data.
- **FR-049**: Instance admins MUST be able to set the maximum open polls per user (default 50), the maximum participants per poll (default 500), whether "Check against my calendar" is available (default on), and a list of internal calendar hosts the check may reach (default empty). Limits MUST be enforced by the system on every path that creates polls, rows or invitations.
- **FR-050**: Row creation, personal-link emails, invitations, claims and calendar checks MUST be throttled per poll and per requester so they cannot be used to flood mailboxes, exhaust places or overload the instance.

**Check against my calendar**

- **FR-051**: Participants of an open poll, signed in or not, MUST be able to paste a calendar subscription link (secure web links and `webcal://` links, which are read securely) and have proposed times that overlap busy events pre-filled No and the rest Yes. Nothing is saved until the participant saves.
- **FR-052**: The pasted link MUST be used once and MUST NOT be stored. Logs MUST record only the host, outcome, duration and size, never the full link.
- **FR-053**: The check MUST only read from public internet destinations plus hosts the instance admin has explicitly allowed. Destinations on the instance itself, on private, internal or otherwise non-public networks, MUST be refused unless allowed. This MUST be verified against the actual destination being contacted and again for every redirect, with a small maximum number of redirects.
- **FR-054**: The check MUST stop after 10 seconds or 5 MB, and the effort spent interpreting a calendar (including repeating events) MUST be bounded.
- **FR-055**: When the calendar cannot be read, the participant MUST see "We couldn't read this as a calendar" with a hint chosen from a fixed set of causes (looks like a web page or sign-in page, not found, access denied, too large, timed out). The system MUST NOT return any of the content it received, and MUST NOT reveal details that distinguish refused destinations from unreachable ones.
- **FR-056**: Signed-in users MUST be able to use their own connected calendars for the pre-fill instead of a link.

**Notifications, history and logs**

- **FR-057**: The system MUST send: poll invitation, "your personal link", "you're now a co-organizer", poll finalized (with booked time and calendar attachment) and a deadline reminder to the owner. Booking confirmations and cancellations use the existing booking emails.
- **FR-058**: Bookings created or cancelled through polls MUST fire the owner's existing booking-created and booking-cancelled webhooks and carry a reference to the poll. No new webhook events are introduced.
- **FR-059**: Booking history MUST show that a poll booking was made on the owner's behalf through the poll, identify the poll, and identify who actually triggered it: the owner, a named co-organizer, the claiming participant, or the automatic finalize. Unclaims MUST be recorded against the participant (or the organizer who released the claim).
- **FR-060**: The management panel MUST show poll activity: row created, answers changed, comment added, co-organizer added or removed, participant removed, link reset, row edited by an organizer, finalized, closed, each with who did it and when.
- **FR-061**: The system MUST record operational events for poll creation, finalize, claim and calendar check, and the figures needed for the product metrics in Success Criteria.

### Key Entities

- **Poll**: A request to find a time. Belongs to one owner; optionally created from one of the owner's event types. Has title, description, duration, location, type (group or sign-up), visibility, access mode, optional deadline, auto-finalize flag, sign-up limits, booking-page opt-in, status (Open, Finalized, Closed), an unguessable link identifier, and for finalized group polls the resulting booking.
- **Proposed time**: A start and end offered by a poll. For sign-up sheets it has a number of places.
- **Participant**: One person's row on a poll: name, email (unique per poll, case-insensitive), role (participant or co-organizer), optional comment, whether they were invited, whether their email has been confirmed, an optional link to a Cal.diy account, and a secret personal link that can be reset.
- **Answer**: A participant's Yes / If need be / No for one proposed time. On a sign-up sheet, a claim: the participant's hold on a place, tied to the booking created for it.
- **Poll activity entry**: What happened on a poll, who did it and when.
- **Instance poll settings**: Feature on/off, open polls per user, participants per poll, calendar check on/off, allowed internal calendar hosts.
- **Booking** (existing): The normal Cal.diy booking created by finalizing or claiming; carries a reference to its poll.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can create a poll with three proposed times and have its link ready to share in under one minute.
- **SC-002**: A participant without an account can open a poll link and save their answers in under one minute on a phone.
- **SC-003**: Fewer than 2% of polls contain a duplicate participant (baseline 23% in comparable tools).
- **SC-004**: 100% of finalized group polls result in exactly one booking on the owner's calendar, with no details retyped by the organizer.
- **SC-005**: Under the reference load of 400 participants claiming within two minutes, no time is ever given to more people than allowed, no participant ever holds more times than allowed, and 95% of claims are answered in under 300 milliseconds.
- **SC-006**: In Hidden and Anonymous polls, and for the owner's calendar in every poll, inspection of everything delivered to a participant's device finds no information beyond what that participant is permitted to see, in 100% of tested cases.
- **SC-007**: A person who knows a participant's or co-organizer's email address but cannot read its mailbox cannot change that row or gain management access in any tested case.
- **SC-008**: The calendar check never returns content from, or confirms the existence of, a destination that is not public and not on the admin's allowed list, in 100% of tested cases.
- **SC-009**: At least half of participants who start "Check against my calendar" and hit an unreadable link succeed on a later attempt in the same visit.
- **SC-010**: A co-organizer without an account can go from the notification email to a finalized poll without help from the owner.
- **SC-011**: The product can report polls created per week, share created from an event type, median time from creation to finalize, share of participants using the calendar check, duplicate-participant rate and peak sign-up claims per minute.

## Assumptions

Decisions made where the PRD was silent, and places where this specification deliberately departs from the PRD's proposed design. Nobody was available for clarification; each item is the best informed choice and should be confirmed at design review.

**Departures from the PRD's proposed design (all for security or privacy reasons)**

- **Returning participants (PRD §6.3.4, §8.3)**: The PRD saves answers onto an existing row and remembers the browser as that participant as soon as a matching email is typed. That would let anyone who knows a participant's email change their answers, cancel their sign-up bookings, and, for a co-organizer's email, take over management of the poll. This specification keeps the "no duplicate row" outcome but requires opening a link sent to that address first (FR-019, FR-021). Signed-in users with a verified account email skip this step.
- **Invited-only refusal message (PRD §6.3.5)**: The PRD's message tells anyone with the link whether a given address was invited. The specification uses one response for both cases, which still tells people what to do (FR-022).
- **Row saves (PRD §8.4)**: The PRD sends the same row shape, including role and email, from participants and organizers through one save path. The specification requires that role and email be changeable only by organizers (FR-011, FR-012); otherwise a participant could make themselves co-organizer.
- **One poll payload and visibility as a display mode (PRD §8.2)**: The PRD delivers all rows, emails and the owner's calendar conflicts to every viewer and hides them in the page. That contradicts goals G5 and G7 and the Brightwater requirement, since anything delivered can be read. The specification requires filtering per viewer (FR-026 to FR-030). Organizers still receive the full data, so "View as participant" stays instant.
- **Owner's calendar conflicts for co-organizers**: Co-organizers, who often have no account, see that a time conflicts but not the event's title or details (FR-029), in keeping with G5.
- **Calendar check reach and failure preview (PRD §6.4.4, §9.1)**: The PRD lets any visitor with a poll link make the instance fetch any address, including internal ones, follow redirects, and return the first 300 characters received. That would turn the instance into a way to read internal services. The specification limits the check to public destinations plus an admin-managed allowed list (which covers the Graz internal calendar host once their admin adds it), re-checks redirects, and replaces the raw preview with a specific hint (FR-049, FR-053, FR-055). The existing ICS Feed app's reading logic may be reused for consistent interpretation of calendars, but its fetching applies none of these safeguards today and must not be used as-is.
- **Co-organizer promotion (PRD §6.5)**: Promotion issues a new link delivered by email and ends earlier access to the row (FR-035), because a row's email may have been typed by someone who does not control it.
- **Booking page link (PRD §6.8) versus "polls are unlisted" (G6)**: The PRD shows a link for any open poll created from an event type, which would publish Hidden and invited-only polls such as Brightwater's. The specification makes it an owner opt-in, off by default, for "Anyone with the link" polls only (FR-046).
- **Booking history actor (PRD §11)**: The PRD records the owner as the actor for bookings triggered by co-organizers and participants. The specification records the booking as made on the owner's behalf and names who actually triggered it (FR-059), so the owner's history does not attribute to them actions they did not take.
- **Embed**: Management is excluded from the embed (FR-047) so an embedding website cannot trick an organizer into management actions.

**Decisions on points the PRD left open**

- Auto-finalize does not apply to sign-up sheets; they only close (PRD open question 1).
- The "If need be" label is a translation matter, not a per-poll setting (open question 2).
- No "organisation" field on the answer form or in the export in v1 (open question 3).
- Duplicating a poll copies its settings and proposed times, not its invite list, participants or answers (open question 4).
- Participants see times in their browser's time zone with a switcher; organizers cannot pin a zone in v1 (open question 5).
- Co-organizers cannot duplicate a poll, because a copy needs an owner account.
- There is no scheduled "opens at" time in v1. A sheet is live as soon as its link is shared, so the Westbrook launch works by sending the link at the announced time. This design partner's ask ("goes live at 19:00") is therefore only partly met and should be reviewed.
- Booking questions copied from an event type are asked when a participant claims a time on a sign-up sheet. They are not asked when finalizing a group poll.
- Sign-up bookings cannot be rescheduled through the normal reschedule link; the participant unclaims and claims another time.
- After a deadline, participants can still unclaim (cancel) but not claim; organizers can still correct rows and finalize manually.
- For the 300 ms target, the claim's outcome and booking are settled within that time; delivery of the confirmation email and the appearance of the event on external calendars may follow shortly after.
- "Comments" are one comment per participant row. In Hidden polls a participant sees only their own; in Anonymous polls comments appear under the anonymised label.
- Polls created from a priced event type book without payment; paid polls are out of scope.
- Out of scope for v1: recurring polls, ranked-choice voting, automatic time finding across participants' calendars, collective or round-robin events, API v2 endpoints, new webhook event types.

**Dependencies**

- The existing booking, cancellation, calendar, conferencing, email, webhook, embed, feature-flag and booking-history capabilities are reused unchanged in behaviour.
- The instance can send email; invitations, personal links and returning-participant confirmation depend on it.
