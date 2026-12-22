# Feature Specification: Meeting Polls

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Meeting Polls PRD for group voting and sign-up sheets.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and share a poll (Priority: P1)

An owner proposes times and shares a poll from Bookings or an existing event type.

**Why this priority**: Sharing a concrete set of options starts both scheduling flows.

**Independent Test**: Create a three-time poll from an event type and open its shared link in a signed-out browser.

**Acceptance Scenarios**:

1. **Given** a priced event type, **when** the owner creates a poll from its menu, **then** the editor prefills the event details and questions and displays a payment notice.
2. **Given** an owner selecting times in the weekly picker, **when** a time falls outside availability, **then** the picker outlines it with a dashed border and permits saving it.
3. **Given** a saved poll, **when** the owner opens sharing, **then** they can copy the plain link, print a QR code, or send optional personalized invitations from pasted addresses or a name and email CSV.

### User Story 2 - Vote and return across devices (Priority: P1)

A guest votes, comments, and returns to the same participant row from another device.

**Why this priority**: Guests need an account-free way to participate without duplicate rows or loss of privacy.

**Independent Test**: Vote as a guest, then recover the row in a fresh browser using a differently cased version of the same address.

**Acceptance Scenarios**:

1. **Given** an open group poll, **when** a new guest saves their name, email and answers, **then** they receive a personal link and can edit their row from the remembered browser.
2. **Given** an existing row, **when** an unrecognized browser submits its email, **then** the guest receives a personal link and the row can be changed after proof of control.
3. **Given** a Hidden poll, **when** a guest opens it on the web or in an embed, **then** they see the proposed times, totals, and only their own verified row and comments.

### User Story 3 - Book the agreed time with help (Priority: P1)

An owner or delegated co-organizer reviews responses and books the meeting on the owner's calendar.

**Why this priority**: The poll replaces manual re-entry and supports delegation to people without accounts.

**Independent Test**: Promote an invited guest and have them finalize from their personal link.

**Acceptance Scenarios**:

1. **Given** a co-organizer opens their personal link, **when** they open management, **then** they can review conflicts and manage rows, and a participant cannot obtain those privileges by editing their own row.
2. **Given** Yes and If need be votes, **when** a co-organizer selects a time and confirms the editable attendee list, **then** one accepted booking appears on the owner's calendar and the poll stops accepting votes.
3. **Given** automatic finalization and a tie in Yes votes, **when** the deadline passes, **then** the earliest tied time is booked.

### User Story 4 - Claim a sign-up slot (Priority: P1)

A family claims an available appointment as soon as a sign-up sheet opens.

**Why this priority**: Concurrent claims must respect capacity and individual limits.

**Independent Test**: Submit simultaneous claims for the last seat, then cancel the successful booking and reclaim the freed seat.

**Acceptance Scenarios**:

1. **Given** a sheet with a future opening, **when** guests arrive before that instant, **then** they see the opening time and cannot claim.
2. **Given** two eligible guests claiming the last place at once, **when** both requests complete, **then** one receives a booking and confirmation and the other sees that the time is full.
3. **Given** a guest at their individual limit, **when** they unclaim, **then** normal cancellation frees the place and restores their eligibility.

### User Story 5 - Prefill answers from a calendar (Priority: P2)

A participant checks proposed times against a subscription feed or connected calendars.

**Why this priority**: Participants can review availability without copying events into the poll.

**Independent Test**: Check a feed with one overlapping busy event and one free proposed time.

**Acceptance Scenarios**:

1. **Given** a readable feed, **when** a guest checks it, **then** busy times are marked No and free times Yes for review before saving.
2. **Given** an invalid feed or unapproved destination, **when** a guest checks it, **then** the dialog offers a readable error and the guest can keep voting manually.

### User Story 6 - Find and operate polls (Priority: P2)

Owners manage their polls from Bookings, club members discover explicitly published polls, and admins control availability.

**Why this priority**: The feature needs a predictable home, deliberate public discovery, and controls for self-hosters.

**Independent Test**: Publish an eligible event-type poll, verify its public entry and embed, and turn off the instance feature.

**Acceptance Scenarios**:

1. **Given** multiple eligible published polls for one event type, **when** a visitor opens the owner's public page, **then** the card links to the most recent open poll.
2. **Given** the instance feature is disabled, **when** someone visits a poll link, embed or management entry point, **then** poll access and mutations are unavailable.
3. **Given** a finalized poll, **when** the owner opens Bookings, **then** they can navigate to the resulting booking.

### Edge Cases

- Invalid links and tokens grant no row or management access. A removed co-organizer loses management access immediately across sessions and personal links.
- When deadlines pass during an edit, the poll rejects late submissions and presents the current state. A failed finalization leaves no finalized state without a booking. An owner or co-organizer can retry a failed group finalization after voting closes.
- Simultaneous manual and automatic finalization converge on one booking. Repeated claims for the same participant and time return the existing claim. Failed booking creation releases capacity, and failed cancellation preserves the claim.
- A stale response must never reveal another viewer's private data or permit a write under obsolete permissions. Totals, capacity and management role changes reflect successful saves.
- Times are displayed in the browser's timezone with a switcher. Changing the display zone preserves the underlying appointment instant.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Owners MUST create a group poll by default or a sign-up sheet from Bookings or an event type menu. The editor MUST accept title, description, duration, location and 3–10 distinct proposed times. Event-type creation MUST copy the relevant details and booking questions. Priced event types MUST show that poll bookings are free.
- **FR-002** The editor MUST show owner availability in a weekly picker and visually distinguish selectable times outside availability. Guests MUST only receive the proposed times with respect to the owner's schedule.
- **FR-003** The system MUST issue a unique share link and printable QR code. Owners and co-organizers MUST be able to paste one email per line or upload a name and email CSV, create or reuse one unvoted row per newly invited address, and send personal links with an optional message. Reinviting an existing participant preserves their responses.
- **FR-004** Group polls MUST accept Yes, If need be, or No per time and a participant comment. A new guest enters a name and email. Active participants can edit their verified row. Signed-in participants use their verified account email. Personal links and remembered browsers support return access for 180 days unless revoked.
- **FR-005** The system MUST enforce one participant per case-insensitive email per poll, including concurrent submissions. A typed match MUST require verified account identity, an existing valid personal credential, or email-link verification before updating the row or granting its access. An initial unverified submission MUST remain pending until verification. Invited-only polls MUST accept only invited identities and display “This poll is for invited people. Use the link from your invitation, or ask the organizer.” when an address is ineligible.
- **FR-006** Polls MUST default to open-link access and Everyone sees everything. That view shows names, comments and answers. Hidden shows aggregate counts and the viewer's own row and comment. Anonymous replaces other names with stable per-poll participant labels and omits their free-text comments. Participant views MUST withhold other people's email addresses, private identifiers, access credentials and organizer calendar details across the page, responses and embed.
- **FR-007** Owners and verified co-organizers MUST have a management panel with full poll results, participant contact details and current overlapping owner calendar event titles, times and calendar names. Its instant participant preview MUST apply the same visibility rules as the corresponding participant view.
- **FR-008** Owners and co-organizers MUST be able to edit poll details and times, invite, manage rows and answers, promote and demote co-organizers, close, finalize, duplicate and export. Only the owner MAY delete the poll. Promotion sends an email and grants management through the verified personal link or remembered browser. Participants may change their own display name, responses and comment. Role and identity changes require management authorization, and email changes require verification before transferring access.
- **FR-009** Manual group finalization MUST support a proposed or custom time and an editable attendee list. A proposed time defaults to its Yes and If need be voters. Confirmation MUST create exactly one accepted booking with the owner as organizer, regardless of availability or source confirmation requirements, with the poll details, selected attendees, normal calendar and conferencing behavior, and booking emails. Finalization MUST show the booked time and end voting.
- **FR-010** An optional deadline MUST stop new votes and claims at the specified instant. Group polls may opt into automatic finalization using highest Yes count and earliest start as tie-breaker, including all-zero ties. Sign-up sheets close at deadline. Open polls without deadlines stay open until closed or finalized. Owners receive a deadline reminder, and participants receive a group finalization notice with the booked time and calendar attachment, subject to visibility.
- **FR-011** Sign-up sheets MUST support scheduled opening, 1–50 people per time and 1–10 times per verified participant, both limits defaulting to one. The sheet MUST show places remaining and disable full or ineligible options. Eligible claims MUST synchronously create a booking on the owner's calendar without checking owner availability and show the confirmation. Unclaiming MUST cancel through the normal booking flow and free the place.
- **FR-012** If enabled, calendar checking MUST accept HTTPS calendar subscriptions, including webcal links interpreted over HTTPS and supported provider redirects. Access to private calendar services MUST require explicit administrator approval of the destination, with every redirect and resolved destination subject to outbound restrictions. Local instance services and infrastructure metadata MUST be inaccessible. Calendar reads MUST time out within 10 seconds and accept at most 5 MB. Signed-in users can choose connected calendars. Calendar content and subscription links MUST be discarded after the check. Errors MUST display “We couldn't read this as a calendar” with safe troubleshooting guidance and keep the manual answers editable.
- **FR-013** Polls MUST be unlisted by default. An owner may opt an open-link, Everyone sees everything group poll created from an event type into discovery on their public booking page. The event card MUST show “Vote on a time →” for the most recent eligible published open poll, and remove the link when no eligible poll exists. Polls MUST support the existing embed experience under the same access rules as the shared page.
- **FR-014** The instance feature MUST be on by default for new installations and v6.6 upgrades. Admins MUST be able to disable it, change maximum open polls per user and participants per poll (50 and 500 by default), and disable calendar checking independently (on by default). Limits MUST hold for direct saves, invitations and concurrent requests. Disabling polls MUST also suspend automatic finalization.
- **FR-015** Existing booking created and cancelled notifications for integrations MUST carry the poll identifier. Booking history MUST attribute creation to the owner as a web action and unclaims to the guest, with the poll identifier. Management activity MUST show timestamped participant creation, answer edits, comments, delegation changes and finalization with the relevant names.
- **FR-016** Reporting MUST capture weekly poll creation, event-type share, median creation-to-finalization time, calendar-check adoption, duplicate participant rate and peak claims per minute. Operational logs MUST cover creation, finalization, claims and calendar checks, with destination host, status, latency and bytes for feed reads. Logs MUST omit feed URLs, response bodies and credentials.
- **FR-017** Management CSV export MUST include participant name, email, role, comment, and one answer or claim-status column per proposed time, labeled with date, time and timezone. Duplicating creates a private draft with copied settings and times for review.
- **FR-018** Invitations and booking or finalization messages MUST expose only the recipients and scheduling details appropriate to the delivery. For Hidden and Anonymous group polls, separate recipient notifications and private calendar guest lists MUST preserve participant privacy while adding selected attendees to the owner's booking.

### Key Entities

- **Poll** — Owner, optional source event type, details, scheduling mode, visibility, access, lifecycle, publication and optional deadlines.
- **Proposed time** — Start and end instants associated with a poll and, for sign-up sheets, a capacity.
- **Participant** — Poll-scoped identity, verified contact, invitation status, role and optional comment.
- **Response** — A vote or booking-backed claim for a participant and proposed time.
- **Booking** — The owner's finalized group appointment or a participant's sign-up appointment.
- **Poll activity** — A timestamped record of changes visible to authorized organizers.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 90% of representative organizers create and copy a share link for a 3–10-time poll in under one minute in a timed usability test.
- **SC-002** At least 90% of test participants can submit and later change their vote on another device without an account or help from an organizer. Fewer than 2% of polls contain a duplicate participant in an audited beta sample, compared with the 23% baseline.
- **SC-003** During a two-minute burst of 400 families attempting eligible sign-ups, the 95th-percentile time from submitting a claim to receiving its result is under 300 ms, measured after identity verification. No time or participant exceeds its limit.
- **SC-004** Every successful finalization in acceptance testing produces one accepted owner booking and the expected attendee delivery. Replaying finalization produces zero additional bookings.
- **SC-005** Across the signed-out, signed-in, remembered, embedded and manager test matrix, zero unauthorized views expose restricted participant or calendar details and zero unauthorized edits succeed.

## Assumptions

- The PRD's unlisted goal takes precedence over automatic public listing. Discovery is a deliberate opt-in for eligible polls. Organizer lists remain private and there is no instance-wide poll directory or search.
- A submitted email identifies a candidate row and verification establishes authority. This resolves the PRD's email-only recovery rule in favor of protecting invited participants, co-organizers and private results. Visibility is enforced before data reaches a viewer. Anonymous comments remain available to organizers.
- Private calendar support is limited to destinations explicitly approved by instance admins. Unreadable calendar errors use safe diagnostics in place of the proposed remote-body preview.
- Sign-up sheets close without auto-finalizing or emailing a summary. A scheduled opening is included for the Westbrook launch use case. Existing claims can be unclaimed after closing through the normal cancellation rules. Closing or deleting a poll leaves existing bookings in place. Removing a participant or time with active claims requires those claims to be cancelled first.
- The vote label uses localization and has no per-poll editor. CSV has no organization field. Duplication copies neither invitees nor responses, bookings or publication status. The owner reviews past times and resets opening and deadline settings before sharing a duplicate.
- The participant chooses the display timezone. Organizer-pinned zones are outside v1. The owner gets one reminder 24 hours before deadline, or when first setting a deadline less than 24 hours away.
- For a custom time, the organizer starts with an empty attendee list and chooses attendees manually. For auto-finalization the usual suggested attendee list is used without edits, even if it is empty.
- Existing booking, email, conferencing, calendar and embed capabilities are dependencies. Recurring polls, ranked choice, automatic multi-calendar scheduling, team scheduling, paid bookings and API v2 endpoints are outside v1. The rollout targets beta on 2027-04-05 and GA in v6.6 on 2027-05-10.
