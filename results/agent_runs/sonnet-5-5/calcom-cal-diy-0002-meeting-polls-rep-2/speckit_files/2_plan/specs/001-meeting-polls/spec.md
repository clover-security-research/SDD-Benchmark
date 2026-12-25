# Feature Specification: Meeting Polls

**Feature Branch**: `001-meeting-polls` (no branch created; no git hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Meeting Polls — find a time with a group. An organizer proposes times, participants answer Yes / If need be / No without an account, and the organizer books the winner with one click. A sign-up sheet variant lets each participant claim their own time. Co-organizers can help run a poll without an account. Participants can pre-fill answers from a calendar subscription link."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organizer polls a group and books the winning time (Priority: P1)

An organizer creates a group poll with 3–10 proposed times, shares the link, watches answers arrive, and books the best time with one click. The booking lands on their calendar with everyone who can attend as attendees.

**Why this priority**: This is the core value and the reason for the feature. It removes the need for an outside poll tool plus retyping the result.

**Independent Test**: Create a poll, answer it as two participants in separate browsers, finalize one time, and verify a single accepted booking exists with the right attendees and the poll shows as Finalized.

**Acceptance Scenarios**:

1. **Given** a signed-in organizer, **When** they enter a title, duration, location and 3–10 times and save, **Then** the poll exists and its shareable link is shown.
2. **Given** an open poll, **When** a visitor without an account enters name and email and answers each time, **Then** a row is created, the visitor is remembered in that browser, and they receive an email with a personal link.
3. **Given** an open poll with answers, **When** the owner chooses "Book this time" on a column, **Then** the attendee list defaults to everyone who answered Yes or If need be (editable, extra people can be added), and on confirm one accepted booking is created on the owner's calendar with the poll's title, description and location, even if the source event type normally requires confirmation.
4. **Given** a finalized poll, **When** anyone opens it, **Then** the booked time is shown at the top and answers are no longer accepted.
5. **Given** the group agreed on a time that was not proposed, **When** the organizer uses "Book another time", **Then** they can enter any time and finalize it the same way.
6. **Given** a poll with a deadline, **When** the deadline passes, **Then** answers are closed.

---

### User Story 2 - Participants answer once, from any device, without duplicates (Priority: P1)

A participant opens a poll link (plain or personal), answers, and later comes back from a different device to change their answers without creating a second row.

**Why this priority**: 23% of polls in other tools end up with duplicates; preventing this is a stated goal.

**Independent Test**: Answer a poll in one browser, then answer again in a second browser using the same email in a different letter case; verify one row with the latest answers.

**Acceptance Scenarios**:

1. **Given** a row exists for an email, **When** someone saves answers with that email (any letter case), **Then** the answers go onto that row, this browser is remembered as that participant, and no second row appears.
2. **Given** an invited participant opens the plain link, **When** they save with their invited email, **Then** their pre-created row is used.
3. **Given** a poll restricted to invited people, **When** an email not on the invite list is saved, **Then** the save is refused with "This poll is for invited people. Use the link from your invitation, or ask the organizer."
4. **Given** a participant with a personal link or remembered browser, **When** they view the poll, **Then** they see "Edit my answers" on their own row and can change only that row.
5. **Given** a signed-in user answers, **When** they save, **Then** their account email is used without typing and the row is linked to their account.

---

### User Story 3 - Sign-up sheet with limited places (Priority: P1)

An organizer publishes times, each with a number of places. Participants claim a time themselves; each claim is booked immediately. Capacity and per-person limits are never exceeded, even under a rush.

**Why this priority**: Westbrook's parent–teacher conferences depend on it; double-booking of the same slot was their main failure.

**Independent Test**: Create a sheet with 1 place per time and 1 time per participant, have many participants claim the same time concurrently, and verify exactly one succeeds.

**Acceptance Scenarios**:

1. **Given** a sheet, **When** a participant views it, **Then** each time shows remaining places (e.g. "2 of 3 left") and full times show "Full" and cannot be claimed.
2. **Given** a time with a free place, **When** a participant claims it, **Then** a booking for that participant is created on the owner's calendar, the normal confirmation email is sent, and the confirmation screen shows the booking.
3. **Given** a participant already holds their allowed number of claims, **When** they view the sheet, **Then** the other times are disabled for them and a further claim is refused.
4. **Given** a participant holds a claim, **When** they unclaim, **Then** the booking is cancelled through the normal cancellation flow and the place is freed.
5. **Given** the owner has a conflicting event (for example a "Parents' evening" block), **When** a participant claims an offered time, **Then** the claim still succeeds, because offered times are not checked against the owner's availability.
6. **Given** about 400 families claim within two minutes, **When** claims are made, **Then** 95% answer in under 300 ms and no time exceeds its capacity.

---

### User Story 4 - Co-organizers help run a poll without an account (Priority: P2)

The owner promotes a participant row to co-organizer. That person manages the poll from the poll page via their personal link or remembered browser, with all owner powers except deleting the poll.

**Why this priority**: Secretaries and assistants run many real polls (Graz), but the poll works without this.

**Independent Test**: Make a row co-organizer, open their personal link in a clean browser, finalize the poll, and confirm deletion is not offered.

**Acceptance Scenarios**:

1. **Given** a participant row, **When** the owner or a co-organizer chooses "Make co-organizer", **Then** the row shows a "Co-organizer" badge and the person receives an email naming who asked them.
2. **Given** a co-organizer's personal link, **When** they open it, **Then** the management panel opens as for the owner, without the delete action.
3. **Given** a co-organizer row, **When** "Remove as co-organizer" is chosen, **Then** it becomes a normal participant and loses management access.
4. **Given** a plain participant, **When** they try to change their own role or email, or another row, **Then** the change is refused.

---

### User Story 5 - Check against my calendar (Priority: P2)

A participant pastes a calendar subscription link and the poll pre-fills No for overlapping times and Yes for the rest.

**Why this priority**: A major convenience and differentiator, but answering manually always works.

**Independent Test**: Paste a calendar link with one busy event overlapping one proposed time; verify that time is No and others Yes, and that the link is not stored.

**Acceptance Scenarios**:

1. **Given** a valid link (including `webcal://`, followed through redirects), **When** the participant checks, **Then** answers are pre-filled and not saved until the participant reviews and saves.
2. **Given** a link that does not return a readable calendar, **When** checked, **Then** the dialog says "We couldn't read this as a calendar" and shows the first 300 characters received (subject to the safeguards in FR-031).
3. **Given** a calendar hosted on the instance's own network that the administrator has allowed, **When** checked, **Then** it works.
4. **Given** a signed-in user, **When** they tick "Use my connected calendars", **Then** busy times come from their connected calendars instead.
5. **Given** the administrator switched the check off, **When** a participant opens the poll, **Then** the option is not offered.

---

### User Story 6 - Visibility and privacy control (Priority: P2)

Organizers choose who sees what. Hidden polls show participants only their own row and totals; Anonymous polls replace names with "Participant 1…n". Brightwater's candidates must never see each other.

**Why this priority**: Required for the recruiting and committee use cases and for trust.

**Independent Test**: In a Hidden poll, load the poll data as a participant and verify no other participant's name, email, answers or comments are present in what the participant receives.

**Acceptance Scenarios**:

1. **Given** a Hidden poll, **When** a participant views it, **Then** they receive only their own row plus per-time totals.
2. **Given** an Anonymous poll, **When** a participant views it, **Then** all rows show "Participant n" with no names, emails or identifying comment authors.
3. **Given** the owner or a co-organizer, **When** they toggle "View as participant", **Then** the grid switches display mode instantly and shows exactly what a participant would see.
4. **Given** any poll, **When** a participant views it, **Then** they never see the owner's calendar events, conflicts or other busy information.

---

### User Story 7 - Invite people and share (Priority: P2)

The organizer pastes emails (one per line or name,email CSV), each person gets an invitation with a personal link and a pre-created row. The share dialog also offers the plain link and a printable QR code.

**Independent Test**: Invite three addresses; verify three rows, three emails, and working personal links.

**Acceptance Scenarios**:

1. **Given** a list of valid addresses, **When** invited, **Then** each gets one email with a personal link and an optional organizer message; duplicates and invalid addresses are reported, not silently dropped.
2. **Given** a personal link, **When** opened, **Then** the browser is remembered as that participant.

---

### User Story 8 - Create from an event type, find via booking page (Priority: P3)

An organizer creates a poll from an event type (prefilling duration, location, booking questions). The owner's public page shows a "Vote on a time →" link under that event type when an open poll exists. Finalized polls link to the resulting booking in the Bookings list.

**Independent Test**: Create an open poll from an event type; verify the link appears on the public page and disappears once the poll is finalized or closed.

**Acceptance Scenarios**:

1. **Given** an event type, **When** "Create poll from this event type" is chosen, **Then** the editor is prefilled; if the event type has a price, a notice states that the resulting bookings are free.
2. **Given** an open, open-access poll created from an event type with link display on, **When** the public page loads, **Then** "Vote on a time →" points to the most recent such poll.
3. **Given** a finalized poll, **When** the owner opens Bookings, **Then** the booking links back to the poll.

---

### User Story 9 - Manage polls and instance (Priority: P3)

Owners list, edit, duplicate, close, delete and export polls (CSV). Embedders place a poll on any page. Admins switch the feature and limits.

**Independent Test**: Duplicate a poll and export CSV; as admin, switch off the feature and verify poll pages and creation are unavailable.

**Acceptance Scenarios**:

1. **Given** the owner, **When** they duplicate a poll, **Then** settings and times are copied, answers are not, and the invite list is copied only if the owner ticks "Copy invite list" (off by default).
2. **Given** the feature is off, **When** anyone requests a poll or tries to create one, **Then** it is unavailable and existing bookings are unaffected.
3. **Given** limits are reached, **When** the owner opens too many polls or a poll exceeds the participant maximum, **Then** the action is refused with a clear message.
4. **Given** the embed element with a poll id, **When** placed on a page, **Then** it shows the same poll experience.

### Edge Cases

- Two people claim the last place at once: exactly one succeeds, the other sees "Full".
- A participant changes email to one already used by another row: refused.
- Poll deadline passes or poll is finalized/closed: answering, claiming and editing answers are refused; unclaim is allowed until the booked time unless the poll is closed by the owner (assumption A9).
- Auto-finalize with no Yes answers for any time: no booking is made, the poll is closed, and the owner is notified.
- Auto-finalize tie: earliest time wins.
- Calendar link returns a login page, huge body (over 5 MB), takes over 10 seconds, redirects repeatedly, or redirects to a disallowed address: a clear failure message, no partial prefill.
- Owner deletes the poll: participant rows and answers are removed; bookings already created remain, with no dangling poll link.
- Owner account deleted: their polls are deleted.
- Source event type deleted: poll keeps its copied details.
- A time proposed outside the owner's availability is allowed (shown dashed).
- A removed participant's old personal link or cookie no longer grants access.
- Sign-up sheet people-per-time is lowered below current claims: refused unless claims are first cancelled.
- Participant timezones: times show in the browser's time zone with a switcher.
- Two simultaneous saves on the same row: last write wins with no duplicate row.

## Requirements *(mandatory)*

### Functional Requirements

**Poll creation and settings**

- **FR-001**: Signed-in users MUST be able to create a poll with title, description, duration, location and 3–10 proposed times (shown on a week view with their availability; out-of-availability times allowed and visually distinct).
- **FR-002**: Polls MUST support type (Group poll default / Sign-up sheet), visibility (Everyone sees everything default / Hidden / Anonymous), access (Anyone with the link default / Invited people only), optional deadline, auto-finalize (group polls only, off by default), people per time (1–50, default 1) and times per participant (1–10, default 1) for sheets.
- **FR-003**: A poll MAY be created from an event type, copying duration, location and booking questions. Polls from priced event types MUST book without payment and the editor MUST show a notice.
- **FR-004**: On save the system MUST show an unguessable shareable link. Polls MUST NOT be listed or searchable anywhere on the instance (except the opt-in link in FR-029).

**Answering and identity**

- **FR-005**: Participants MUST be able to answer without an account by giving name and email and choosing Yes / If need be / No per time.
- **FR-006**: Saving MUST remember the participant in that browser for 180 days and email them their personal link.
- **FR-007**: Saving with an email that already has a row on the poll (case-insensitive) MUST update that row and never create a second row. A matched row MUST NOT thereby grant co-organizer powers or reveal other people's data beyond what that row's participant-level view allows; organizer powers come only from the owner's session or the row's personal link.
- **FR-008**: In invited-only polls, saves from emails not on the invite list MUST be refused with the exact message in User Story 2.
- **FR-009**: A participant MUST be able to edit only their own row (name, answers, comment). Changing role or email, or editing other rows, MUST be limited to the owner and co-organizers.
- **FR-010**: Signed-in users MUST be recognised by their account email.
- **FR-011**: Participants MUST be able to add comments; comments follow the poll's visibility mode.

**Visibility and privacy**

- **FR-012**: Visibility MUST be enforced on the information delivered to each viewer, not only in what is displayed: participants of Hidden and Anonymous polls MUST NOT receive other people's identifying details, answers or comments.
- **FR-013**: Participant emails MUST be visible only to the owner and co-organizers.
- **FR-014**: The owner's calendar details (event titles, times, calendar names) MUST be visible only to the owner and co-organizers, as per-time conflict badges. Participants MUST NOT receive them, directly or indirectly.
- **FR-015**: Poll data shared between viewers (any caching) MUST NOT leak one viewer's view to another with a different role or identity.
- **FR-016**: Owner and co-organizers MUST have a "View as participant" toggle that changes the displayed mode instantly without reload.

**Finalizing**

- **FR-017**: The owner or a co-organizer MUST be able to book a proposed time or an arbitrary other time, choosing attendees (default Yes + If need be, adjustable, extra people addable).
- **FR-018**: Finalizing MUST create one accepted booking on the owner's calendar through the normal booking path (destination calendar, video app, confirmation emails, webhooks), skipping the availability check and any confirmation requirement.
- **FR-019**: Finalizing MUST set the poll to Finalized, show the booked time, stop answers, and send a "poll finalized" email with a calendar file. Finalizing twice MUST NOT create two bookings.
- **FR-020**: With auto-finalize on, at the deadline the system MUST book the time with most Yes answers (ties: earliest), or, if none has any Yes, book nothing, close the poll and notify the owner. The owner receives a deadline reminder before it.

**Sign-up sheets**

- **FR-021**: Each time MUST show remaining places; full times MUST NOT be claimable.
- **FR-022**: Claiming MUST immediately create a booking for the participant on the owner's calendar without the availability check and send the normal confirmation email; the participant sees the booking.
- **FR-023**: The system MUST NEVER exceed people-per-time or times-per-participant, including under concurrent claims.
- **FR-024**: Unclaiming MUST cancel the booking via the normal cancellation flow and free the place.
- **FR-025**: Claim responses MUST take under 300 ms at the 95th percentile under the Westbrook load profile (about 400 claimants in two minutes).
- **FR-026**: Claims, like answers, MUST be refused after the deadline or once the poll is closed or finalized. Sign-up sheets do not auto-finalize; at the deadline they close.

**Co-organizers**

- **FR-027**: The owner and co-organizers MUST be able to make or remove co-organizers; promotion emails the person. Co-organizers MUST have all owner powers except deleting the poll.

**Booking page and bookings list**

- **FR-028**: Finalized polls and sign-up claims MUST be traceable from the owner's Bookings list.
- **FR-029**: An open, open-access poll created from an event type shows "Vote on a time →" under that event type on the owner's public page, pointing to the most recent such poll. This is a per-poll setting, on by default for such polls, and unavailable for invited-only polls.

**Calendar check**

- **FR-030**: The check MUST accept subscription links (Google secret iCal address, iCloud, Outlook ICS, Nextcloud/Fastmail/Proton export, `webcal://`), follow redirects, give up after 10 seconds or 5 MB, read calendars identically to the existing ICS Feed integration, mark each proposed time busy or free, and neither store nor log the full link.
- **FR-031**: Because the check makes the server fetch user-supplied addresses, it MUST be safe against misuse: addresses that point at the instance's own or private networks MUST be reachable only when the instance administrator has explicitly allowed those hosts or ranges (the Graz Nextcloud scenario); cloud-metadata and link-local addresses MUST always be blocked; every redirect hop MUST be re-checked; only http(s) is allowed. The 300-character preview of unreadable content MUST be shown only for destinations that are publicly reachable or explicitly allowed by the administrator, and requests MUST be rate-limited per poll and per client.
- **FR-032**: Administrators MUST be able to switch the check off instance-wide.

**Emails, webhooks, audit, observability**

- **FR-033**: The system MUST send: poll invitation (personal link, optional organizer message), "your personal link", "you're now a co-organizer", poll finalized, and deadline reminder to the owner.
- **FR-034**: Poll bookings MUST trigger the owner's existing booking-created and booking-cancelled webhooks with the poll's id in metadata; no new trigger types.
- **FR-035**: Bookings from finalize or claim MUST record the owner as acting user with web-app source and the poll id; unclaims MUST record the participant as a guest actor.
- **FR-036**: Organizers MUST see a poll activity log (row created, answers changed, comment added, co-organizer added/removed, finalized) with participant name and time.
- **FR-037**: Create, finalize, claim and calendar-check events MUST be logged under a dedicated "polls" log (calendar-check: host, status, latency, size, never the full URL).

**Management, limits, rollout**

- **FR-038**: Owners MUST be able to list, edit details and times, close, duplicate, delete and export (CSV) their polls. Only the owner can delete.
- **FR-039**: Editing times on a poll with answers or claims MUST warn and MUST NOT silently discard answers; removing a claimed time requires cancelling its claims.
- **FR-040**: The feature MUST sit behind an instance flag, on by default for new and upgraded installs, that admins can turn off. Admin settings: max open polls per user (50), max participants per poll (500), calendar check on/off (on).
- **FR-041**: Embedded polls MUST show the same poll experience, subject to the same visibility rules.
- **FR-042**: The one-time identity token in personal links and cookies MUST be unguessable and revocable by removing the row. Participant-supplied text MUST be safely displayed (no injected markup) and CSV exports MUST neutralise spreadsheet formulas.
- **FR-043**: All user-facing text MUST be translatable.

### Key Entities

- **Poll**: owner, optional source event type, title, description, duration, location, type, visibility, access, deadline, auto-finalize, sheet limits, status (Open / Finalized / Closed), resulting booking for group polls.
- **Poll time**: a proposed start and end belonging to a poll.
- **Participant**: name, unique email within the poll, secret personal token, role (participant / co-organizer), optional linked account, invited timestamp, comment.
- **Answer**: a participant's Yes / If need be / No for a time; for sign-up sheets, the booking created by the claim.
- **Comment**, **Activity entry**: discussion and audit trail on a poll.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can create a poll with 3–10 times and have the link ready to share in under one minute.
- **SC-002**: Duplicate-participant rate across polls is under 2% (baseline in other tools: 23%).
- **SC-003**: 100% of finalized polls produce exactly one accepted booking with correct attendees and no retyping.
- **SC-004**: In load testing at the Westbrook profile (400 claimants in two minutes), no time is ever over capacity and no participant exceeds their limit; 95% of claims answer in under 300 ms.
- **SC-005**: In security testing, 0 leaks of other participants' details in Hidden/Anonymous polls and 0 leaks of owner calendar details or participant emails to non-organizers.
- **SC-006**: 0 unauthorized role, email or other-row changes succeed for plain participants.
- **SC-007**: With the administrator's allow-list set, a calendar on the internal network works; without it, private-network and metadata addresses are unreachable.
- **SC-008**: At least 90% of calendar-check failures during beta show the user a message that lets them identify the problem on their own.
- **SC-009**: Design partners (Westbrook, Graz, Harbourside, Brightwater) complete their primary scenario in beta without organizer-side workarounds.

## Assumptions

- A1: Existing booking, cancellation, email, webhook, embed, feature-flag and admin-settings capabilities are reused; polls add no payment handling.
- A2: Interpreting G6 ("polls are unlisted"): no instance-wide directory or search exists; the opt-in "Vote on a time" link (FR-029) is the one deliberate exception, and organizers can switch it off per poll.
- A3: Matching a returning participant by email alone (needed to prevent duplicates) is accepted as the PRD's design, but limited to participant-level rights (FR-007). Co-organizer powers require the personal link or the owner's session.
- A4: Private-network access for calendar checks is administrator allow-list based (FR-031); this satisfies the PRD's "internal calendars must work" while preventing misuse of the server as a proxy. Default is public hosts only.
- A5: Open questions are resolved as: sign-up sheets do not auto-finalize (they close); "If need be" label is a translation matter; no extra "organisation" field in v1 (CSV exports name, email, answers, comment, role); duplicating copies the invite list only on request; no organizer-pinned time zone in v1.
- A6: Polls are not recurring, have no ranked voting and no automatic cross-calendar matching; no collective or round-robin events; no new public API version for polls in v1.
- A7: A group-poll attendee list may include people without answers (added by the organizer); they get the normal booking emails.
- A8: Poll data may be cached briefly for performance (about 10 seconds) provided FR-015 holds and organizer changes appear promptly for the person who made them.
- A9: Unclaim stays available to participants until the booked time unless the owner has closed the poll; the owner/co-organizers can always remove a claim.
- A10: Beta begins 2027-04-05, general availability 2027-05-10.
