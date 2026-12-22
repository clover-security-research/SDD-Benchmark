# Feature Specification: Meeting Polls

**Feature Branch**: Current checkout (detached HEAD)

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Meeting Polls PRD, updated 2026-12-07.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Agree on a group meeting time (Priority: P1)

An organizer proposes times and shares a link. Guests vote without an account. The organizer books the agreed time and Cal.diy invites the selected attendees.

**Why this priority**: It replaces the manual handoff between an external poll and a Cal.diy booking.

**Independent Test**: Create a three-time poll, collect votes from two guests, return on another device to edit a vote, and book a time.

**Acceptance Scenarios**:

1. **Given** a signed-in organizer, **when** they save a poll with three proposed times, including one outside availability, **then** they get a shareable link and the editor distinguishes the conflicting time.
2. **Given** a guest who voted from a phone, **when** they use their personal link or verify their email from a laptop, **then** their edits update the same row.
3. **Given** a poll with Yes, If need be, and No votes, **when** the organizer reviews and confirms a proposed time, **then** the attendee list initially includes Yes and If need be voters, the selected attendees receive booking confirmations, and exactly one accepted booking appears on the owner's calendar.
4. **Given** an open group poll with auto-finalize enabled, **when** the deadline arrives, **then** the proposed time with the most Yes votes wins, using the earliest start to break ties.

### User Story 2 - Claim a place on a sign-up sheet (Priority: P1)

An organizer offers bookable times with capacity limits. A guest claims a place and receives an immediate booking confirmation.

**Why this priority**: Conference sign-ups need to handle a rush at opening without allocating the same place twice.

**Independent Test**: Publish a one-place sheet and race two guests for the same place while the owner's calendar is busy.

**Acceptance Scenarios**:

1. **Given** a scheduled opening and one free place, **when** guests try before opening and two try simultaneously after opening, **then** the early attempts are refused and exactly one later claim succeeds and produces a booking.
2. **Given** a guest at their claim limit, **when** they try another time, **then** the extra claim is refused. When they unclaim, their booking is cancelled and its place becomes available.

### User Story 3 - Invite guests and delegate poll management (Priority: P2)

An organizer restricts participation to invited people, controls what guests see, and delegates management to a trusted guest.

**Why this priority**: Recruiting and committee scheduling require privacy and account-free delegation.

**Independent Test**: Invite two guests to a Hidden poll, promote one, and verify what each can see and do before and after demotion.

**Acceptance Scenarios**:

1. **Given** an invited-only Hidden poll, **when** a verified invitee votes from the plain link, **then** their pre-created row is updated and they see only their row and totals. An uninvited address receives the stated refusal.
2. **Given** a co-organizer on a personal link, **when** they open management, **then** they can edit any row and finalize for the owner. Deleting the poll is restricted to the owner. Demotion removes management access even in a remembered browser.
3. **Given** an Anonymous poll, **when** a guest opens the page or embed, **then** other rows use stable participant labels and their identities remain private.

### User Story 4 - Prefill votes from a calendar (Priority: P2)

A guest checks proposed times against their own calendar and reviews the suggested votes before saving.

**Why this priority**: It reduces manual comparison, including for guests whose calendars are hosted within their institution.

**Independent Test**: Check a calendar containing overlapping and non-overlapping events, including a feed approved by the instance admin, then edit and save the suggestions.

**Acceptance Scenarios**:

1. **Given** an eligible subscription link, **when** a guest checks it, **then** overlapping busy times are suggested as No and remaining times as Yes, with no vote saved until the guest confirms.
2. **Given** a link that returns a login page, **when** the calendar check fails, **then** the guest receives the calendar error with a safe diagnostic and can vote manually.

### User Story 5 - Reach and manage polls from existing Cal.diy surfaces (Priority: P3)

Organizers manage polls from Bookings and event types, and guests reach shared polls in an embed or through an explicitly published event-type link.

**Why this priority**: It gives organizers a familiar workflow and lets communities find polls the owner chooses to publish.

**Independent Test**: Create a poll from an event type, opt in to publication, open it through the profile and embed, and find its booking after finalization.

**Acceptance Scenarios**:

1. **Given** multiple eligible polls for an event type, **when** a visitor opens the profile, **then** the card links to the most recently created poll eligible for publication. When that poll closes, the link falls back to the next eligible poll or disappears.
2. **Given** an organizer with existing polls, **when** they duplicate a poll or export results, **then** the duplicate opens as a fresh draft and the export contains the original poll's results.

### Edge Cases

- Email matching is case-insensitive, including concurrent submissions. Knowing an existing email address alone grants neither access nor editing rights.
- Proposed times identify specific instants across time zones and daylight-saving transitions. Touching event boundaries do not count as overlapping.
- Closed or finalized polls refuse new votes, comments, and claims. Existing sign-up claims remain cancellable through normal booking cancellation. External cancellation frees the corresponding place.
- If manual and automatic finalization race, or a confirmation is retried, the poll records one booking. A failed booking attempt leaves the poll unfinalized and available for organizer retry, with voting still governed by its deadline.
- An unsuccessful claim leaves no booking or consumed place. A retry of a successful claim returns its existing booking. An unsuccessful unclaim preserves the claim.
- Removing a proposed time from a group poll removes its votes after confirmation. A sign-up time with an active booking cannot be changed or removed until the booking is cancelled. Capacity reductions below existing claims are refused.
- Closing or deleting a poll preserves existing bookings. Removing a guest with active claims requires cancelling those bookings first.
- Calendar checks fail cleanly for unreachable, unapproved, oversized, slow, or unreadable feeds, including when a redirect leads to a disallowed destination.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Signed-in organizers MUST be able to start a poll from Bookings → Polls → New poll or an event type's menu, enter title, description, duration and location, and choose times in a week view showing owner availability. The view MUST mark times outside availability with a dashed outline and allow them to be saved. Group polls MUST have 3–10 proposed times.
- **FR-002**: Event-type polls MUST prefill title, description, duration and location and copy booking questions. The editor MUST explain that priced event types create poll bookings without payment.
- **FR-003**: New polls MUST default to Group, Everyone sees everything, anyone with the link, no deadline, and auto-finalize off. Sign-up sheets MUST support 1–50 people per time and 1–10 times per participant, both defaulting to one, and an optional scheduled opening.
- **FR-004**: Organizers MUST be able to share a unique poll link or QR code, invite with one email address per line or a name-and-email CSV, include an optional message, and create unanswered participant rows with emailed personal links. Repeated invitations MUST reuse the existing row.
- **FR-005**: The group poll MUST show proposed times in a grid and let guests submit a name, email, and Yes, If need be, or No for each time. Signed-in participants MUST use their account email without retyping it. Personal links and remembered browsers MUST enable editing one's own answers, and participants MUST be able to leave comments.
- **FR-006**: A new open-poll participant MUST be able to submit without an account and receive a personal link. Access to an existing row from a new browser MUST require its personal link, verified control of the row's email, or a matching verified signed-in identity. A remembered browser MUST retain access for up to 180 days. Invited-only polls MUST require a verified invited identity before accepting participation. An uninvited guest MUST see “This poll is for invited people. Use the link from your invitation, or ask the organizer.”
- **FR-007**: Participants MUST be limited to editing their own permitted fields. Owners and co-organizers MUST be able to edit any row, enter votes for a participant, remove participants, and promote or demote co-organizers. Promotion sends an email and adds a badge in management. Ordinary edits MUST preserve roles and verified identities. Demotion and removal MUST take effect on subsequent requests.
- **FR-008**: Owners and co-organizers MUST be able to manage poll settings, invitations, times, participants, close, duplicate, export CSV, and finalize from the poll page. Only the owner may delete. Owners MUST have a private poll list in Bookings.
- **FR-009**: The page and embed MUST enforce the viewer's permissions on all delivered information. Everyone sees everything shows display names, votes, and comments. Hidden shows only the viewer's own row and per-time totals. Anonymous shows stable participant labels and votes with the viewer's own row identifiable to them. Guest views MUST exclude other participants' emails, calendar conflicts, management activity, and personal links. Owners and co-organizers MUST see current calendar conflicts in management and be able to preview the participant view instantly.
- **FR-010**: Authorized organizers MUST be able to book a proposed or custom time, review and edit attendees, add additional attendees, and create exactly one accepted booking on the owner's calendar using the poll's title, description, duration and location. Proposed times preselect Yes and If need be voters. Poll bookings MUST retain applicable owner destination calendar, video integration, booking questions, and confirmation emails. Group finalization MUST allow the chosen time despite availability and event-type confirmation settings.
- **FR-011**: Before a deadline the owner MUST receive a reminder. At the deadline, voting and claiming close. For groups with auto-finalize enabled, the time with the most Yes votes wins, with ties resolved by earliest start. Auto-finalization MUST use the same attendee defaults and booking rules as manual finalization. Sign-up sheets simply close. Once finalized, the group poll MUST display the booked time, send a finalization email with a calendar attachment to the booked attendees, and link the booking from the owner's Bookings list.
- **FR-012**: A sign-up sheet MUST display remaining places, mark full times, and disable further selections for guests at their limit. Each successful claim MUST immediately create and display one booking on the owner's calendar and send normal confirmation, even when the chosen time overlaps an owner calendar event. Time capacity and participant limits MUST hold under simultaneous claims. A participant MUST be able to unclaim their own booking using normal cancellation and recover the place.
- **FR-013**: Calendar check MUST support common calendar subscription feeds, including webcal links via HTTPS and permitted redirects, with a 10-second timeout and 5 MB response limit. Administrators MUST be able to enable feeds from explicitly approved internal calendar services. The check MUST be confined to permitted calendar destinations, including after redirects. Subscription links and raw feed content MUST remain private and be discarded after use.
- **FR-014**: Calendar check MUST suggest No for overlapping busy events and Yes otherwise, including recurring events in the proposed time window. Signed-in participants MUST be able to use connected calendars instead. On failure the dialog MUST say “We couldn't read this as a calendar” and show a safe diagnosis, such as a detected sign-in page.
- **FR-015**: Polls MUST be unlisted by default, with no public directory or search. The owner MAY explicitly publish an open-access event-type poll through “Vote on a time →” on that public event type's card. The card MUST link to the most recent eligible poll currently accepting responses or claims. The embeddable poll MUST use the same access, privacy and participation rules as the page.
- **FR-016**: Instance admins MUST control Meeting Polls and calendar check separately, and configure the maximum open polls per user and participants per poll (defaults 50 and 500, respectively). Both switches default on for new installs and the v6.6 upgrade. Disabling Meeting Polls MUST suspend poll entry points and automatic activity while preserving existing bookings. Invited rows count toward participant capacity.
- **FR-017**: Poll bookings MUST emit existing booking-created and booking-cancelled notifications to configured owner webhooks with the poll identifier. Booking history MUST record the owner as the user actor and web app as the source for finalize and claim, and the participant as guest actor for unclaim, with the poll identifier.
- **FR-018**: Management MUST show actor or participant name and time for row creation, vote changes, comments, co-organizer changes, and finalization. Operators MUST be able to measure weekly poll creation, event-type adoption, median creation-to-finalization time, calendar-check adoption, duplicate participation, and peak claims per minute. Operational records MUST cover creation, finalization, claim and calendar-check outcomes, including destination host, status, elapsed time and response size for feed checks, with subscription secrets and response bodies excluded.
- **FR-019**: Participants MUST see proposed times in their browser time zone by default and be able to switch the displayed zone. Labels MUST be localized, including If need be.
- **FR-020**: Duplication MUST copy reusable poll settings and event-type association into a fresh draft. CSV export for managers MUST include display name, email, role, answers or claims by time, and comments.

### Key Entities *(include if feature involves data)*

- **Poll** — An owner's group decision or sign-up sheet, with a unique share identifier, optional source event type, settings, lifecycle, and resulting group booking when finalized.
- **Proposed time** — A start and end offered by one poll, with vote totals or claim availability.
- **Participant** — One identity per normalized email per poll, with display name, optional account association, invitation state, role, personal access, and comment.
- **Answer or claim** — A participant's vote or booked place for one proposed time. A claim links to its booking.
- **Booking** — The existing scheduling record for a finalized group poll or an individual sign-up claim.
- **Activity entry** — A timestamped poll management event associated with its actor or affected participant.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of representative organizers create and share a 3–10-time group poll in under one minute in beta usability testing.
- **SC-002**: Fewer than 2% of measured beta polls contain a duplicate participant, compared with the 23% historical baseline. Controlled same-email cross-device tests produce one row per poll in every case.
- **SC-003**: Across 400 claim attempts over two minutes starting at scheduled opening, the 95th-percentile claim outcome arrives in under 300 ms, with zero capacity or per-participant limit violations.
- **SC-004**: Every successful group finalization in acceptance tests yields exactly one accepted booking, with the expected attendees and calendar, conferencing, and email behavior when configured.
- **SC-005**: All role and visibility acceptance cases pass on page and embed, with zero disclosures of owner calendar details or other Hidden participants' rows to ordinary guests.
- **SC-006**: At least 90% of representative guests complete a vote or claim without account creation or assistance on their first attempt.

## Assumptions

- The PRD's unlisted goal governs the default. Owners opt in per poll to the profile link, and invited-only polls are ineligible. Scheduled sign-up sheets become eligible only when they open.
- Returning guests may start from the plain link, but must prove control of the existing identity. The same rule applies to invited guests and co-organizers. Participant edits cover their display name, answers and comment. Managers can correct identity details, and a changed email requires re-verification and revocation of the previous personal access.
- Management and guest views use role-appropriate data. Guest preview gives managers the same visibility rules as an ordinary participant. Anonymous shared comments use aliases, and Hidden comments are visible only to their author and managers.
- Internal feed compatibility covers admin-approved calendar services. Calendar failure diagnostics describe the received content without reproducing upstream body text. This replaces the PRD's raw 300-character preview.
- Sign-up sheets can start with one offered time. Scheduled opening applies to sign-up sheets, uses the organizer's displayed time zone, and must precede any deadline. With no scheduled opening, a saved sheet accepts claims immediately.
- Sign-up sheets close at the deadline without auto-finalization or a summary email. Sign-up claims create accepted bookings. A group with zero Yes votes still follows the earliest-time tie rule. Custom times start with an empty attendee selection. Deadline reminders are sent 24 hours before closing, or immediately for a newly set deadline less than 24 hours away.
- Duplicate drafts carry no invitations, personally identifying data, proposals, deadlines, opening date, publication setting, answers, or bookings. The organizer adds fresh times before saving. CSV export has no company field in v1.
- Vote labels use translations with no per-poll customization. Organizers cannot pin a display zone in v1. Managers supply required booking-question answers for group finalization and claimants supply their own for sign-up bookings.
- Recurring polls, ranked choice, automatic group time discovery, team scheduling, payments, and API v2 are out of scope. Delivery depends on the existing booking, calendar, email, embed and webhook capabilities. Beta is targeted for 2027-04-05 and GA for v6.6 on 2027-05-10.
