# Feature Specification: Meeting Polls

**Feature Branch**: `001-meeting-polls`

**Created**: 2026-12-21

**Status**: Draft

**Input**: Product requirements document: “Meeting Polls — find a time with a group” (approved for build; last updated 2026-12-07)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Propose and agree on a group meeting time (Priority: P1)

An organizer creates a poll with a title, meeting details, and 3–10 possible times, then shares one link. Participants open it without signing in, provide their name and email, and mark each time Yes, If need be, or No. They can return later to change their answers. The organizer chooses a time, confirms who will attend, and turns the poll into a normal booking on the organizer's calendar.

**Why this priority**: This is the central group-scheduling journey and replaces the separate poll tool and manual re-entry that prompted the feature.

**Independent Test**: Create a group poll, answer it from multiple participant browsers, reopen one participant's link to edit an answer, and finalize a time. Confirm the resulting booking contains the selected attendees and stops the poll from accepting answers.

**Acceptance Scenarios**:

1. **Given** an organizer with an account, **When** they create and save a group poll with 3–10 proposed times, **Then** the poll is saved and a shareable link is shown.
2. **Given** an open poll, **When** a participant submits their name, email, and an answer for each time, **Then** their answers appear on the poll without requiring an account and they receive a way to return to their row.
3. **Given** a participant already has a row on the poll, **When** they answer again using the same email with different capitalization, **Then** their existing row is updated and no duplicate row is created.
4. **Given** a group poll with answers, **When** the organizer or co-organizer books a proposed time and confirms the attendee list, **Then** one accepted booking is created on the owner's calendar with the selected attendees, and the poll is finalized and no longer accepts answers.
5. **Given** the group agrees to a time that was not proposed, **When** the organizer enters and books that time, **Then** the booking is created with the same poll details and attendee confirmation flow.

---

### User Story 2 - Run a limited-capacity sign-up sheet (Priority: P1)

An organizer offers a set of times for individual appointments. Participants claim available times, receive a booking confirmation, and can unclaim later. The organizer controls how many people may claim each time and how many claims each participant may hold.

**Why this priority**: Sign-up sheets address the school and office-hours use case, including the need to prevent duplicate claims during a busy opening period.

**Independent Test**: Create a sign-up sheet with a capacity per time and a per-participant limit. Have participants claim, hit both limits, and unclaim; verify places are allocated once and freed on cancellation.

**Acceptance Scenarios**:

1. **Given** an open sign-up sheet, **When** a participant claims an available time, **Then** a booking is created for that participant and the confirmation screen and email provide a receipt.
2. **Given** a time at its capacity, **When** another participant tries to claim it, **Then** the claim is refused and the time is shown as full.
3. **Given** a participant at their claim limit, **When** they try to claim another time, **Then** the additional claim is refused while their existing claims remain intact.
4. **Given** a participant with a claim, **When** they unclaim it, **Then** the booking is cancelled through the normal cancellation experience and the place becomes available again.
5. **Given** multiple people try to claim the last place at once, **When** their claims are processed, **Then** no more than the configured capacity is booked.

---

### User Story 3 - Invite helpers and control what participants can see (Priority: P2)

The owner can invite people by email, limit participation to invitees, and appoint a participant as a co-organizer. The owner and co-organizers manage the poll together, while the owner retains exclusive ability to delete it. The owner can choose whether participants see all responses, only their own response and totals, or anonymized responses.

**Why this priority**: Invitation access and privacy are necessary for sensitive scheduling, while co-organizers let people without accounts help manage polls.

**Independent Test**: Create a poll with invite-only access and Hidden visibility, invite participants, appoint one as a co-organizer, and verify permitted and refused actions using their respective links.

**Acceptance Scenarios**:

1. **Given** an invite-only poll, **When** the owner invites people by email, **Then** each invitee receives a personal link and a row is prepared for them.
2. **Given** an invite-only poll, **When** an uninvited email attempts to answer, **Then** the answer is refused with guidance to use an invitation or contact the organizer.
3. **Given** an existing participant row, **When** the owner or a co-organizer appoints that participant, **Then** the person can manage the poll through their personal link without creating an account.
4. **Given** a co-organizer, **When** they attempt to delete the poll, **Then** deletion is unavailable; the owner can delete it.
5. **Given** Hidden visibility, **When** a participant views results, **Then** they see their own answers and totals for each time but not other participants' answers.
6. **Given** Anonymous visibility, **When** a participant views results, **Then** names are replaced with participant labels; the owner and co-organizers can still manage named rows.

---

### User Story 4 - Compare proposed times with a participant's calendar (Priority: P2)

A participant may provide a calendar subscription link to prefill their answers based on busy events, or a signed-in participant may use connected calendars. They review and save the suggested answers themselves. The calendar link is used only for that check.

**Why this priority**: Calendar comparison reduces the effort of answering, including for participants who do not have a Cal.diy account or whose calendar is hosted on a private network.

**Independent Test**: Check a poll against a calendar containing both overlapping and free periods; verify suggested answers match the busy periods, can be edited before saving, and the link is not retained.

**Acceptance Scenarios**:

1. **Given** a participant with a readable calendar subscription link, **When** they check it against the poll, **Then** overlapping times are prefilled as No and non-overlapping times as Yes for their review.
2. **Given** a participant who has checked a calendar, **When** they change a suggested answer and save, **Then** the saved row reflects their reviewed answers.
3. **Given** a calendar link that cannot be read, **When** the check fails, **Then** the participant is told it could not be read and shown up to the first 300 characters received so they can correct the input.
4. **Given** a participant uses the calendar check, **When** the check is complete, **Then** the subscription link is not stored for future access.

---

### User Story 5 - Find, publish, and manage polls in familiar places (Priority: P3)

An organizer can create a poll from an event type, manage polls from their bookings area, and share a poll through a printed QR code or an embedded poll. Visitors to the organizer's public page can follow an open poll associated with an event type.

**Why this priority**: Familiar entry points make polls discoverable to existing users and their communities without changing the core poll journey.

**Independent Test**: Create a poll from an event type, verify its details are prefilled, and open it from the owner's public page and an embed.

**Acceptance Scenarios**:

1. **Given** an event type, **When** the owner creates a poll from it, **Then** the poll starts with the event type's duration, location, and booking questions.
2. **Given** an event type with an open poll, **When** a visitor views the owner's public page, **Then** a link to the most recent open poll appears under that event type.
3. **Given** a poll, **When** the organizer opens the share options, **Then** they can copy a plain poll link or use a QR code.
4. **Given** a poll is embedded on another page, **When** a visitor opens the embed, **Then** they can view and use the poll according to its access and visibility settings.

### Edge Cases

- A poll cannot be created with fewer than 3 or more than 10 proposed times; the organizer receives clear guidance on the permitted range.
- If two submissions use the same email with different capitalization, they refer to one participant row.
- In an invite-only poll, a matching invitee can answer through the plain poll link; an email not on the invite list cannot answer.
- Answers are closed when the deadline passes. For a group poll with automatic finalization enabled, a tie is resolved in favor of the earliest proposed time; for a sign-up sheet, the deadline closes sign-ups without selecting or booking a winner.
- A finalized or closed poll cannot accept new participant answers or new sign-up claims; an existing sign-up booking can still be cancelled through its normal cancellation path, and the poll outcome remains available to authorized viewers.
- If a participant's browser or personal link no longer identifies them, matching their case-insensitive email to an existing row restores that row rather than creating a duplicate.
- If all times are full, a sign-up participant cannot claim a time; if a participant reaches their limit, only their remaining claims can be changed or released.
- A proposed time may fall outside the organizer's availability. It remains available to propose, and the organizer is shown that it conflicts with their availability or connected calendar before booking.
- If the participant calendar cannot be fetched or parsed, existing answers remain unchanged and the participant can continue without the check.
- A poll created from a paid event type does not collect payment; the organizer is informed before creating it.
- The owner can close or delete a poll; a co-organizer can close it but cannot delete it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: An authenticated Cal.diy user MUST be able to create, view, edit, duplicate, close, and delete their polls, and manage them from a polls area associated with bookings.
- **FR-002**: A poll MUST support Group poll and Sign-up sheet types, and MUST allow 3–10 proposed times.
- **FR-003**: A poll MUST include a title, description, duration, location, and proposed times. When created from an event type, relevant meeting details and booking questions MUST be prefilled from that event type.
- **FR-004**: While selecting times, the organizer MUST be able to see their availability and distinguish proposed times that fall outside it. The organizer's calendar details MUST NOT be exposed to participants.
- **FR-005**: A participant MUST be able to open and answer an eligible poll without a Cal.diy account, providing a name, email, and a Yes, If need be, or No answer for each proposed time in a group poll.
- **FR-006**: A participant MUST be able to return to and change their own answers using a personal link or a remembered browser. A signed-in participant MUST be recognized by their account email.
- **FR-007**: A participant submitting an email already present on the poll, compared without regard to letter case, MUST update that participant's row rather than create a duplicate. This MUST also apply when an invitee opens the plain poll link.
- **FR-008**: The owner and co-organizers MUST be able to edit any participant row, including its name, email, answers, comment, and role. A participant MUST be able to edit only their own row.
- **FR-009**: The owner MUST be able to invite participants by email, optionally include a message, and provide a personal link for each invitee. The share options MUST also provide a plain link and a QR code.
- **FR-010**: An organizer MUST be able to restrict answers to invited email addresses. The poll MUST reject an answer from an email that is not on its invite list and explain how to proceed.
- **FR-011**: The owner or a co-organizer MUST be able to designate a participant as a co-organizer and later remove that role. A co-organizer MUST be able to manage the poll without a Cal.diy account and MUST NOT be able to delete it.
- **FR-012**: A poll MUST support Everyone sees everything, Hidden, and Anonymous visibility. Hidden participants MUST see only their own answers and per-time totals. Anonymous participants MUST see anonymized names. Owners and co-organizers MUST retain management access to named rows.
- **FR-013**: A poll MAY have a deadline. Once reached, the deadline MUST prevent further answers. A group poll MAY automatically book the time with the most Yes answers at its deadline, breaking ties by choosing the earliest time. A sign-up sheet MUST only close at its deadline.
- **FR-014**: For a group poll, the owner or a co-organizer MUST be able to book a proposed time or enter another time, review and adjust the attendee list, and confirm. Attendees MUST include participants who answered Yes or If need be unless the organizer changes the list.
- **FR-015**: Finalizing a group poll MUST create one accepted booking on the owner's calendar with the poll's meeting details and selected attendees, send the usual booking confirmations, and stop the poll from accepting answers.
- **FR-016**: A sign-up sheet MUST let the organizer set a capacity of 1–50 people per time and a limit of 1–10 claims per participant. It MUST show remaining places, prevent over-capacity and over-limit claims, and create a booking for each successful claim.
- **FR-017**: A participant MUST be able to cancel a sign-up claim through an unclaim action. The corresponding booking MUST be cancelled and its place released.
- **FR-018**: Sign-up bookings MUST use the offered time without checking the owner's availability, and MUST follow normal booking confirmation and cancellation experiences.
- **FR-019**: A participant MUST be able to check proposed times against a calendar subscription link from commonly used calendar services, including calendars reachable only on the Cal.diy instance's private network. The check MUST prefill busy times as No and free times as Yes, and the participant MUST be able to review answers before saving.
- **FR-020**: Calendar comparison MUST be optional and controlled by an instance administrator. If a calendar cannot be read, the participant MUST be able to continue without the check and, where a response body is available, see no more than its first 300 characters.
- **FR-021**: An instance administrator MUST be able to turn Meeting Polls on or off and set maximum open polls per user, maximum participants per poll, and whether calendar comparison is enabled. Defaults MUST be 50 open polls per user, 500 participants per poll, and calendar comparison on. The feature MUST be enabled by default for new installations and on upgrade to the target release.
- **FR-022**: An event type with at least one open poll MUST show a link to its most recent open poll on the owner's public page. A finalized poll MUST link to its resulting booking from the owner's bookings list.
- **FR-023**: A poll MUST be unlisted and reachable only through a link or invitation; poll titles and details MUST NOT appear in public listings or search.
- **FR-024**: Polls MUST support a public embed that respects the same access and visibility choices as the poll page.
- **FR-025**: A poll created from a paid event type MUST be bookable without payment, and the organizer MUST be shown a notice that poll bookings do not collect payment.
- **FR-026**: Booking creation and cancellation resulting from polls MUST use the existing booking confirmation, calendar, video-conferencing, and cancellation experiences. Poll-created bookings MUST be identifiable as originating from a poll in booking history and owner webhooks.
- **FR-027**: The poll management experience MUST let the owner or co-organizer preview the participant-facing visibility mode and view poll activity, including row creation, answer changes, comments, co-organizer changes, and finalization.
- **FR-028**: Participants MUST be able to add a comment to their own row. The owner and co-organizers MUST be able to edit comments on any row.
- **FR-029**: The owner MUST be able to export poll responses as a CSV file.
- **FR-030**: When a participant is made a co-organizer, they MUST receive an email explaining that they have been asked to help manage the poll. Participants MUST receive a personal link by email after first answering, and the owner MUST receive a reminder when a poll deadline is approaching.
- **FR-031**: When a group poll is finalized, participants MUST be notified of the booked time and receive a calendar invitation. The owner and co-organizers MUST be able to see the booked time and any conflicts with the owner's connected calendars before finalizing.
- **FR-032**: The feature MUST be available through the web experience and poll embed. Paid polls, recurring polls, ranked-choice voting, automatic calendar-based group-time finding, collective events, and a separate developer-facing poll API are outside this release.

### Key Entities *(include if feature involves data)*

- **Poll**: A group poll or sign-up sheet owned by a Cal.diy user, with its meeting details, times, visibility, access rules, deadline, status, and optional event type and resulting booking.
- **Poll time**: A proposed start and end time belonging to a poll; for sign-up sheets it also has a limited capacity.
- **Participant**: A person invited to or answering a poll, identified by name and email, with personal access, answers, optional comment, and participant or co-organizer role.
- **Answer or claim**: A participant's response to one proposed time. In a group poll it is Yes, If need be, or No; in a sign-up sheet a claim may correspond to a booking.
- **Booking**: A normal Cal.diy booking created when a group poll is finalized or a sign-up time is claimed, associated with the poll and its organizer or attendee.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can create a poll with proposed times and obtain a shareable link in under one minute.
- **SC-002**: At least 95% of first-time participants can submit answers without assistance and without creating a Cal.diy account.
- **SC-003**: Fewer than 2% of participant submissions create duplicate rows for the same person on a poll.
- **SC-004**: 100% of group poll finalizations create exactly one booking with the confirmed time and selected attendees, and the poll then stops accepting answers.
- **SC-005**: 100% of sign-up sheet claims respect both the per-time capacity and the participant's claim limit, including when participants compete for the last place.
- **SC-006**: During a launch surge of 400 families over two minutes, at least 95% of successful sign-up claims are confirmed within 300 milliseconds.
- **SC-007**: In Hidden polls, participants cannot see other participants' answers; in Anonymous polls, participant names are not shown to other participants.
- **SC-008**: Participants can complete or change poll answers from a phone or desktop without creating an account.

## Assumptions

- Times are displayed in each viewer's local time, with a time-zone switcher available. The organizer sees proposed times in their own time zone; a poll-wide pinned time zone is not included in this release.
- The Maybe/If need be wording is translated through the standard interface language and is not configurable per poll.
- CSV export includes the available participant, answer, comment, and time information; a separate free-text organization field is not included in this release.
- Duplicating a poll copies its meeting details and proposed times but not its invite list, participant rows, comments, answers, or bookings, to avoid carrying prior participants' private information into a new poll.
- A poll created from a paid event type does not collect payment, even if the event type normally requires payment; the organizer sees this before saving.
- Calendar subscription links are used for a single comparison and not retained. Supported links may redirect and may point to calendars reachable only from the Cal.diy instance's network.
- Group poll automatic finalization applies only to group polls. A sign-up sheet deadline closes the sheet without automatically assigning or booking a time.
- The owner is the organizer for group poll bookings. For sign-up claims, the participant is the attendee and the owner remains the organizer.
- Owners and co-organizers can manage participant identity and answers; participants can edit only their own rows.
