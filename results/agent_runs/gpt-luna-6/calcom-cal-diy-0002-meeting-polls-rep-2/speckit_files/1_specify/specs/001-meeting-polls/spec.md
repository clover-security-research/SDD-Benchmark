# Feature Specification: Meeting Polls

**Feature Branch**: `not-created (specification-only step)`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: Approved PRD “Meeting Polls — find a time with a group” supplied in the request.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Agree on a group meeting time (Priority: P1)

An organizer proposes a small set of possible meeting times and shares a poll. Invitees and anyone with the link can respond without creating an account. They can return later from another device to update the same response. The organizer can see the outcome, discuss options with participants, and book the agreed time with the selected attendees.

**Why this priority**: This is the central group-scheduling need and replaces the separate poll-and-manual-booking workflow.

**Independent Test**: Create a group poll, submit and revise responses as multiple participants, then book one proposed time and confirm that one accepted booking is created for the organizer with the selected attendees.

**Acceptance Scenarios**:

1. **Given** an organizer with an active account, **When** they create a poll with 3–10 proposed times and share its link, **Then** people can open it without signing in and answer Yes, If need be, or No for each time.
2. **Given** a participant has answered, **When** they return using their personal link, remembered browser, or the same email address from another device, **Then** their existing row is updated and no duplicate row is created.
3. **Given** a group poll has responses, **When** the owner or a co-organizer books a proposed or agreed alternate time, **Then** they can adjust the attendee list and confirmation creates one accepted booking on the owner's calendar with the poll details.
4. **Given** a poll uses Hidden or Anonymous visibility, **When** a participant views it, **Then** they see only their own answers and totals, or anonymized participant names respectively, while the owner and co-organizers retain the full management view.
5. **Given** the poll is finalized or closed, **When** a participant opens it or tries to change an answer, **Then** the poll's outcome or closed state is shown and further responses are not accepted.

---

### User Story 2 - Claim a slot on a sign-up sheet (Priority: P1)

An organizer publishes a sign-up sheet for offered appointments or sessions. Each participant claims available times for themselves. A confirmed claim is a booking, and cancelling the claim returns the place to the sheet.

**Why this priority**: Sign-up sheets prevent duplicate appointments in high-volume scheduling such as parent–teacher conferences and provide a second core poll mode.

**Independent Test**: Create a sign-up sheet with per-time capacity and a per-person limit, claim slots from several participant identities, and verify that confirmed bookings never exceed either limit and cancellation frees a place.

**Acceptance Scenarios**:

1. **Given** a sign-up sheet with available places, **When** a participant claims a time, **Then** the place is reserved, a booking is created for that participant on the owner's calendar, and the participant sees a confirmation.
2. **Given** the time has no remaining places or the participant has reached their claim limit, **When** they attempt another claim, **Then** the claim is refused and the sheet shows why the time is unavailable.
3. **Given** a participant has a confirmed claim, **When** they unclaim it, **Then** the associated booking is cancelled through the normal cancellation experience and the place becomes available again.
4. **Given** multiple people try to claim the last available place at once, **When** their requests are processed, **Then** no more than one succeeds and the time's capacity is never exceeded.

---

### User Story 3 - Delegate poll management (Priority: P2)

An owner can ask a participant to co-organize a poll. That person can manage poll details, responses, invitations, and finalization from their personal link without needing a Cal.diy account, but cannot delete the poll.

**Why this priority**: Assistants, department secretaries, and club volunteers often run scheduling on behalf of the person whose calendar receives the booking.

**Independent Test**: Promote a participant to co-organizer, verify they can manage the poll through their personal link, then verify they cannot delete it and that the owner can remove their role.

**Acceptance Scenarios**:

1. **Given** an owner or co-organizer selects a participant to help, **When** that participant opens their personal link, **Then** they can manage the poll and see the full results.
2. **Given** a co-organizer attempts to delete the poll, **When** the action is submitted, **Then** deletion is refused.
3. **Given** the owner or a co-organizer removes a co-organizer role, **When** that person next opens the poll, **Then** they no longer have management access unless they are independently the owner.

---

### User Story 4 - Use calendar availability to answer (Priority: P2)

A participant can compare proposed times with a calendar subscription link, including when they are not signed in. Cal.diy pre-fills answers based on busy events and lets the participant review and save them. Signed-in users can use connected calendars instead.

**Why this priority**: Calendar-aware suggestions reduce effort for participants and make polls useful to people whose calendars are not connected to Cal.diy.

**Independent Test**: Provide a readable calendar subscription with events that overlap some proposed times and verify that only those times are pre-filled as No, the remaining times as Yes, and the participant can edit the suggestions before saving.

**Acceptance Scenarios**:

1. **Given** a participant supplies a supported calendar subscription link, **When** it is readable, **Then** overlapping proposed times are pre-filled as No and non-overlapping times as Yes, and the participant can change any answer before saving.
2. **Given** the supplied link is not a readable calendar, **When** the check fails, **Then** the participant receives a clear explanation and a preview of the first 300 characters received so they can correct the link.
3. **Given** a participant checks a calendar, **When** the check completes, **Then** the subscription link is not retained for later use.

---

### User Story 5 - Find and manage polls in Cal.diy (Priority: P3)

An organizer can manage polls from their bookings area, create a poll from an event type, and share it through a link, invitation, QR code, or embed. Visitors to the organizer's public page can find the most recent open poll associated with an event type.

**Why this priority**: These entry points make polls discoverable to existing users and their communities without listing polls publicly or requiring another service.

**Independent Test**: Create a poll from an event type, verify copied details, share the poll through the available surfaces, and confirm public discovery points only to the most recent open poll.

**Acceptance Scenarios**:

1. **Given** an organizer creates a poll from an event type, **When** the poll is opened, **Then** its duration, location, and booking questions are prefilled from that event type; if the event type has a price, the organizer is told the poll booking will not collect payment.
2. **Given** an event type has an open poll, **When** a visitor views the organizer's public page, **Then** the event type links to the most recent open poll.
3. **Given** a poll is shared by direct link or embedded, **When** someone opens it, **Then** they reach the same poll and its access and visibility rules still apply.
4. **Given** a poll is open, finalized, or closed, **When** someone browses or searches the instance without its link, **Then** the poll is not listed or searchable.

### Edge Cases

- Two participants submit the same email with different letter casing; the existing row is updated rather than duplicated.
- An invite-only poll receives an answer from an email address that is not on its invite list; the answer is refused with a clear instruction to use the invitation or contact the organizer.
- A participant opens a plain poll link despite having an invitation; matching their email to the invited row lets them answer that row.
- A poll deadline passes while a participant is editing; their answer cannot be saved after the poll has closed.
- An auto-finalizing group poll has a tie; the earliest tied time is selected. If no Yes answers exist, no booking is created, the poll closes, and the owner is notified.
- A sign-up time is already full or the participant has reached their limit when their claim is submitted; no booking or claim is created.
- The calendar subscription redirects, cannot be reached, exceeds the allowed fetch size or time, or contains unparseable data; the participant receives a useful failure response and no answers are silently saved.
- An organizer proposes a time that conflicts with their calendar; the organizer can still offer it, but the conflict is indicated only in the management view and no other calendar events or details are revealed to participants.
- A poll is finalized or closed while another management action is in progress; the poll must not create multiple group bookings or accept new responses or claims after closure.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let a signed-in owner create a group poll or sign-up sheet with a title, description, duration, location, and 3–10 proposed times.
- **FR-002**: The system MUST let an owner optionally create a poll from an event type and prefill its duration, location, and booking questions; poll bookings MUST NOT collect event-type payment, and the organizer MUST be informed of this when editing the poll.
- **FR-003**: The system MUST let the owner view their own availability when choosing times, indicate conflicts on the management view, and allow a conflicting time to be proposed. Participants MUST NOT learn other events or details from the owner's calendar.
- **FR-004**: The system MUST support Everyone sees everything, Hidden, and Anonymous visibility. Hidden participants MUST see only their own answers and per-time totals. Anonymous participants MUST see participant names replaced with labels. Participant views MUST NOT reveal email addresses. Owner and co-organizer management views MUST show full results.
- **FR-005**: The system MUST support open-link and invited-people-only access. In invited-only polls, only an invited email address may submit or update answers.
- **FR-006**: The system MUST allow owners to invite people by email, create an answer row for each invitee, send a personal poll link, and share a plain poll link and QR code.
- **FR-007**: Participants MUST be able to answer without an account, provide a name and email, and select Yes, If need be, or No for every proposed time. A participant MUST be able to return later and change their own row.
- **FR-008**: The system MUST match participant email addresses without regard to letter casing and update an existing row when the same participant returns with the same email. It MUST NOT create a duplicate row in that case.
- **FR-009**: The system MUST recognize signed-in participants by their account email and associate their response with their account. Participants MUST only be able to change their own row; owners and co-organizers MUST be able to edit any row.
- **FR-010**: The system MUST allow a participant to comment on a poll and allow the owner or co-organizer to manage participant answers and comments.
- **FR-011**: The system MUST allow the owner or a co-organizer to make a participant a co-organizer and later remove that role. Co-organizers MUST be able to manage polls using a personal link without an account, but MUST NOT be able to delete the poll.
- **FR-012**: The system MUST allow an optional deadline to close responses and claims. Group polls MAY auto-finalize at the deadline by selecting the time with the most Yes answers, breaking ties in favor of the earliest time. Sign-up sheets MUST close at the deadline without auto-finalizing.
- **FR-013**: The system MUST allow the owner or co-organizer to book a proposed time or enter an alternate time for a group poll, review and adjust the attendee list, and create one accepted booking on the owner's calendar. The initial attendee list MUST include everyone who answered Yes or If need be for the selected time. The booking MUST include the poll's title, description, location, and selected attendees and use the normal confirmation and calendar experience.
- **FR-014**: When a group poll is finalized, the system MUST stop accepting answers and show the booked time. If an auto-finalized poll has no Yes answers, the system MUST close it without creating a booking and notify the owner.
- **FR-015**: The system MUST let the owner configure sign-up capacity per time from 1–50 and maximum claims per participant from 1–10. A claim MUST create a booking for the participant, MUST respect both limits even when claims are concurrent, and MUST return a confirmation to the participant.
- **FR-016**: Sign-up claims MUST use the organizer's offered times without requiring those times to pass an availability check. Unclaiming MUST cancel the booking through the normal cancellation experience and release the capacity.
- **FR-017**: The system MUST allow participants to check proposed times against a calendar subscription link, prefill busy times as No and free times as Yes, and let them review and change those suggestions before saving. Signed-in users MUST also be able to check connected calendars.
- **FR-018**: Calendar checking MUST accept supported HTTPS and webcal subscription links, follow redirects, allow subscriptions reachable on the Cal.diy instance's own network, complete within 10 seconds, and process no more than 5 MB. The supplied link MUST be used only for that check and MUST NOT be stored. On a read or parse failure, the system MUST explain the issue and show no more than the first 300 characters received.
- **FR-019**: The system MUST render poll times in the viewer's local time zone and let viewers switch the displayed time zone. It MUST preserve the same proposed instant when the displayed zone changes.
- **FR-020**: Owners MUST be able to list, edit, close, delete, duplicate, and export poll results. Duplicate polls MUST copy poll settings, proposed times, and invite list, but MUST start without responses, comments, claims, or bookings.
- **FR-021**: The system MUST allow a poll to be shared through a direct link, invitation email, QR code, and embed. Polls MUST remain unlisted and absent from instance-wide search and listings.
- **FR-022**: The owner's public page MUST link from an event type to its most recent open poll. Finalized polls MUST link to the resulting booking from the owner's bookings list.
- **FR-023**: The system MUST send poll invitations, personal-link messages, co-organizer notices, finalization notices with a calendar attachment, and owner deadline reminders. Booking confirmations and cancellations MUST follow the existing booking experience.
- **FR-024**: The system MUST record poll management activity, including answer changes, comments, co-organizer role changes, finalization, and sign-up claims or cancellations, with the responsible participant and time.
- **FR-025**: Instance administrators MUST be able to enable or disable Meeting Polls, set maximum open polls per owner (default 50) and participants per poll (default 500), and enable or disable calendar checking (default on). The feature MUST be on by default for new installs and after upgrade to the stated general-availability release.
- **FR-026**: The system MUST refuse new poll, participant, or calendar-check actions when their configured limits or feature availability do not permit them, and provide a clear explanation.
- **FR-027**: Poll bookings MUST trigger the owner's existing booking-created or booking-cancelled webhook notifications, and those notifications MUST identify that the booking originated from a poll.

### Key Entities *(include if feature involves data)*

- **Poll**: A scheduling activity owned by a Cal.diy user, with proposed times, group or sign-up type, access and visibility choices, optional deadline, and open, finalized, or closed state.
- **Proposed time**: A specific start and end time offered in a poll, with group responses or sign-up capacity and claims.
- **Participant**: A person identified by name and email who can answer without an account; may be invited in advance, linked to a signed-in account, or granted the co-organizer role.
- **Response**: A participant's Yes, If need be, or No answer for a proposed time, or a sign-up claim associated with its resulting booking.
- **Booking**: A normal Cal.diy calendar booking created for a finalized group poll or a sign-up claim, with the organizer and selected participant(s).
- **Poll activity**: A dated record of participant and organizer actions needed to review poll management history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An owner can create a poll with at least three proposed times and obtain a shareable link in under one minute in usability testing.
- **SC-002**: At least 90% of first-time participants in usability testing can submit or update their answers without creating or signing into a Cal.diy account.
- **SC-003**: Fewer than 2% of participants who return to a poll create a duplicate row, improving on the 23% baseline observed in partner poll exports.
- **SC-004**: Every finalized group poll creates exactly one accepted booking with the confirmed time and selected attendees; no poll booking exposes the organizer's other calendar events to participants.
- **SC-005**: Across simultaneous sign-up attempts, zero time slots exceed their configured capacity and zero participants exceed their configured claim limit.
- **SC-006**: During a launch-profile sign-up period of 400 families in two minutes, the 95th-percentile time from a claim attempt to a clear success or failure response is under 300 milliseconds.
- **SC-007**: In visibility checks, 100% of Hidden poll participant views expose only that participant's answers and per-time totals, and 100% of Anonymous poll participant views conceal participant names.
- **SC-008**: At least 90% of tested participants who use calendar checking can identify which offered times overlap their calendar and review the suggested answers before saving.

## Assumptions

- Poll times are shown in each viewer's local time zone by default, with an option to switch zones. The organizer does not pin a time zone for a poll; changing the display zone never changes the underlying offered instant.
- Duplicate polls copy settings, times, and the invite list because recurring school terms reuse invitees. They do not copy participant answers, comments, sign-up claims, or bookings.
- Auto-finalization applies only to group polls. A sign-up sheet simply closes at its deadline. A group poll with no Yes answers closes without a booking and the owner is notified.
- The wording for If need be is a fixed translatable label in v1; poll-specific custom wording is not supported.
- CSV exports contain the poll and participant response data, but there is no separate free-text organization field in v1.
- Calendar checks support subscriptions readable by the Cal.diy instance, including internal network calendars where the instance can reach them. The feature does not promise access to calendars that require interactive login.
- The owner is the booking organizer for group finalization and sign-up claims. Poll bookings are accepted without payment or an additional owner confirmation step.
- V1 includes the web application, public poll experience, and embed. Recurring polls, ranked voting, automatic matching across participant calendars, paid polls, team or round-robin scheduling, and integrations with third-party scheduling tools beyond poll links and embeds are out of scope.
- Meeting Polls depends on the existing Cal.diy account, calendar, booking, cancellation, and email experiences.
