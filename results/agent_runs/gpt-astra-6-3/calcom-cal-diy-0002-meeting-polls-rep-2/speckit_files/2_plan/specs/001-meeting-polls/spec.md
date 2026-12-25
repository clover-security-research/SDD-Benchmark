# Feature Specification: Meeting Polls

**Feature Branch**: Detached checkout, no branch assigned

**Created**: 2026-12-24

**Status**: Draft

**Input**: Approved Meeting Polls PRD dated 2026-12-07. Groups agree on one meeting or reserve individual appointments without participants needing accounts. Partner beta targets 2027-04-05 and v6.6 general availability targets 2027-05-10.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Propose and share times (Priority: P1)

An organizer shares a choice of times without publishing their schedule.

**Why this priority**: Every poll starts with an organizer's offer.

**Independent Test**: Create a three-time poll and open the printed QR code in a fresh browser.

**Acceptance Scenarios**:

1. **Given** a week with a busy afternoon, **When** the owner includes an unavailable time, **Then** the editor marks it with a dashed outline and permits saving.
2. **Given** a priced interview event type, **When** the owner creates a poll from it, **Then** the editor copies its details, warns that booking is free and offers a share link on save.

### User Story 2 - Answer and return privately (Priority: P1)

A candidate answers on a phone and revises the same response on a laptop.

**Why this priority**: Duplicate votes distort the result and exposing candidates defeats private scheduling.

**Independent Test**: Invite two addresses to a Hidden poll and compare their views across devices.

**Acceptance Scenarios**:

1. **Given** a personal invitation, **When** the guest saves choices and returns in that browser, **Then** Edit my answers opens the same row.
2. **Given** an unfamiliar browser and an existing email in different case, **When** the guest follows a recovery link sent to that address, **Then** they can update the original row and totals count them once.
3. **Given** a Hidden poll, **When** a guest views the page or embed, **Then** they see their own answers and totals without other candidates' identities, comments or individual votes.

### User Story 3 - Book the agreed meeting (Priority: P1)

An organizer turns the result into a confirmed calendar event.

**Why this priority**: It eliminates manual transcription and duplicate scheduling.

**Independent Test**: Finalize a populated poll and inspect the owner's Bookings list and attendee invitations.

**Acceptance Scenarios**:

1. **Given** all three vote values, **When** the organizer selects a column, **Then** Yes and If need be start selected and the organizer can revise the list before confirmation.
2. **Given** a tie for most Yes votes at an automatic deadline, **When** voting ends, **Then** the earlier tied time is booked once and the result replaces voting controls.

### User Story 4 - Reserve a conference slot (Priority: P1)

Families reserve appointments even when the teacher has blocked the evening.

**Why this priority**: Each family needs a reliable reservation during the opening rush.

**Independent Test**: Have two guests request the last place simultaneously, then release and reclaim it.

**Acceptance Scenarios**:

1. **Given** one remaining place, **When** two families save, **Then** one receives a confirmed booking and the other sees Full without a booking.
2. **Given** a family at its limit, **When** it unclaims, **Then** its appointment is cancelled and both the place and personal allowance become available.

### User Story 5 - Delegate management (Priority: P2)

A secretary manages committee responses without an account.

**Why this priority**: Delegation lets the calendar owner remain the meeting host.

**Independent Test**: Promote a guest, enter a phone vote as that guest, then revoke access.

**Acceptance Scenarios**:

1. **Given** a promoted guest, **When** they follow their personal link, **Then** they can correct another row and preview participant visibility but cannot delete the poll.
2. **Given** an open management panel, **When** the owner demotes the guest, **Then** their next management action is refused and their own row remains editable during voting.

### User Story 6 - Compare a calendar (Priority: P2)

A professor checks proposed times against a subscription without sharing event details.

**Why this priority**: It reduces manual comparisons across calendars.

**Independent Test**: Compare a feed containing one busy event with two proposals and override a suggestion.

**Acceptance Scenarios**:

1. **Given** an approved university calendar, **When** one time overlaps, **Then** the guest sees No for that time and Yes for the other, with no vote until Save.
2. **Given** an unreadable calendar, **When** comparison fails, **Then** manual answering remains available and previous choices survive.

### User Story 7 - Control the rollout (Priority: P2)

An instance admin limits usage and calendar access.

**Why this priority**: Self-hosters need control over capacity and network access.

**Independent Test**: Set both limits to one and disable calendar checks.

**Acceptance Scenarios**:

1. **Given** limits already reached, **When** someone adds a poll or new participant, **Then** creation is refused with the applicable limit and existing participants can still edit.
2. **Given** disabled calendar checks, **When** a guest opens an embedded poll, **Then** comparison is unavailable and manual voting works.

### Edge Cases

- A save at or after the deadline fails even if the page was opened earlier. Manual and automatic finalization racing each other produce one result.
- A failed booking leaves no confirmed claim or finalized result. Show the organizer any automatic failure and allow manual retry after voting closes. Repeated confirmations must recover the same successful booking.
- Reject duplicate time intervals, nonpositive durations, foreign poll rows or times, and reductions below existing claims. Require cancellation before removing a claimed time or participant.
- Adjacent events sharing only an endpoint do not overlap. Show the zone and offset for repeated local times during daylight saving changes.
- Removing a source event type preserves the poll's copied details. Deleting a poll invalidates its links and removes responses without cancelling confirmed bookings.

## Requirements *(mandatory)*

### Functional Requirements

#### Creation and distribution

- **FR-001**: Signed-in owners must be able to list and create polls under Bookings → Polls or start from an event type they control. Allow title, description, duration, location and week-view time selection with private availability guidance. Support at least 3–10 proposals.
- **FR-002**: Copy event title, description, duration, location and booking questions. Collect required responses before participation and carry them into applicable bookings. Show a no-payment notice for priced sources.
- **FR-003**: Default to Group, Everyone sees everything, Anyone with the link, no deadline and automatic booking off. Allow Hidden, Anonymous, invited-only access and an optional deadline. Only group polls with deadlines allow automatic booking.
- **FR-004**: Provide an unlisted `/poll/<pollUid>` link, printable QR code and embedded poll with identical access rules. Exclude polls from public search and directories. Only explicit owner publication may show “Vote on a time →” under a public event card for its newest published, open, unrestricted poll. Remove or fall back to the next eligible poll on closure.
- **FR-005**: Accept one email per line or name,email CSV, deduplicate addresses, create unanswered invited rows and send individual personal links with an optional message. Reinvitation must preserve answers.

#### Participation and authority

- **FR-006**: Show owner name and avatar, times as columns and permitted rows with totals per choice. Accept a name, email, comment and Yes / If need be / No per proposal. Distinguish unanswered from No. Display times in the browser zone with a zone switcher.
- **FR-007**: Maintain one row per poll per case-insensitive email. Recognize verified account email automatically and associate the responding account. Email guests a personal link on first save and remember authenticated participation for 180 days in that browser for that poll.
- **FR-008**: A matching email alone must never reveal, modify or confer access to an existing row. Offer email recovery on a new device. Require verified invited identity for restricted saves. Reject uninvited saves with “This poll is for invited people. Use the link from your invitation, or ask the organizer.”
- **FR-009**: Participants may edit only their own name, answers and comment. Reserve identity reassignment and role changes for managers. Require fresh verification after address changes and revoke previous access. Personal links must be private and poll-specific.
- **FR-010**: Everyone mode shares names, votes and comments. Hidden shares only one's own row and per-time totals. Anonymous substitutes stable numbered participant labels including on comments. Never deliver other people's emails, private questions and responses, personal links, activity history or owner calendar details to participants. Apply restrictions to every view, shared result and data response, including immediately after a visibility change.
- **FR-011**: Owners and current co-organizers must have the same poll-page panel to edit details and times, invite, enter or correct any row, remove participants, delegate or revoke, close, duplicate, export and finalize. Only the owner can delete. Show managers current overlapping event title, interval and calendar, and instant participant preview without reloading.
- **FR-012**: Badge co-organizers and email them the delegator's name, poll title and personal access link. Enforce removal immediately across all devices. Record timestamped row creation, answer changes, comments, role changes and finalization with actor and affected participant where applicable.

#### Booking and closure

- **FR-013**: Offer Book this time and Book another time. Allow attendee additions and exclusions, starting with affirmative and conditional voters for a proposal or an empty selection for another time.
- **FR-014**: Confirmation must create one accepted booking on the owner's destination calendar using the agreed interval, poll details, attendees, configured conferencing and normal confirmations. Bypass availability and confirmation requirements and charge nothing. Display the booked time prominently, stop voting, link the booking from Bookings and send selected attendees the finalized time and calendar attachment.
- **FR-015**: Remind the owner before the deadline. Manual closure or deadline stops new answers, comments and claims. Automatic group booking uses the most Yes votes, then earliest start, with FR-013 defaults. Sheets only close. Closed unbooked groups remain available for manual booking.
- **FR-016**: Sheets allow 1–50 people per time and 1–10 times per participant, both defaulting to one. Display remaining and total places, mark Full and disable further choices at the personal limit. Enforce both limits across simultaneous requests and devices, including manager edits.
- **FR-017**: Each successful claim must immediately show a separate confirmed owner booking for that participant with normal email receipt, even over blocked availability. Prevent duplicate claims for the same person and time. Unclaim must cancel through normal cancellation and release capacity only after success.
- **FR-018**: Send the owner's standard booking creation and cancellation notifications to subscribed integrations with the poll identifier. Booking history must attribute creation to the owner as a web user and unclaim to the guest, preserving poll origin.

#### Calendar comparison and operation

- **FR-019**: Offer guests and members one-time comparison with Google, iCloud, Outlook, Nextcloud, Fastmail and Proton calendar subscriptions, including webcal over HTTPS and permitted redirects. Members may instead use connected calendars. Suggest No for busy overlaps and Yes otherwise, editable before saving. Never retain subscription links or expose event content.
- **FR-020**: Permit public calendar destinations and explicitly approved internal calendars such as Graz Nextcloud. Apply destination restrictions throughout redirects. Stop after 10 seconds or 5 MB. On failure show “We couldn't read this as a calendar” with safe diagnostic guidance. Preserve existing answers.
- **FR-021**: Enable Meeting Polls by default on new installations and v6.6 upgrades. Admins can disable it under Settings → Admin → Features, suspending poll access and automatic actions while preserving existing bookings. Settings → Admin → Polls controls maximum open polls per owner (50), participants including invitees per poll (500), and calendar comparison (on by default).
- **FR-022**: Report weekly creations, event-type share, median creation-to-finalization time, participant comparison usage, duplicate rate and peak claims per minute. Record creation, finalization, claim and comparison outcomes, including comparison host, response status, elapsed time and bytes without secrets or response bodies.

### Key Entities *(include if feature involves data)*

- **Poll** — Owner, optional source event, copied meeting details and questions, sharing settings, limits, deadline, creation and update times, open/closed/finalized state and optional group booking.
- **Proposed time** — One poll's start and end instants with derived vote totals or remaining places.
- **Participant** — Poll-specific identity, name, email, optional account, invitation status, access rights, role and comment.
- **Answer or claim** — One participant's choice for one proposed time, linked to the individual booking for a reservation.
- **Booking and activity** — Confirmed meeting or appointment with poll origin, plus a separate manager-visible history of poll actions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of beta organizers create and share a poll with 3–10 times in under one minute from opening the editor.
- **SC-002**: Fewer than 2% of sampled polls have a duplicate participant, down from 23%. Every tested case-only email variation resolves to one row.
- **SC-003**: With 400 families attempting claims in two minutes, the 95th percentile time from claim submission to confirmation or refusal is below 300 ms, with zero excess places, personal limit violations or duplicate bookings.
- **SC-004**: Every successful group finalization produces exactly one accepted booking with the agreed attendees and no retyping. Every successful unclaim releases exactly one place.
- **SC-005**: Across all visibility modes, guest, member, revoked helper and embed tests disclose zero unauthorized rows, identities or calendar details.
- **SC-006**: At least nine of ten beta guests can return on another device and change a vote without assistance or an account.

## Assumptions

- Privacy goals govern conflicts with the proposed design. Public discovery requires explicit publication per poll. Hidden and Anonymous restrict information delivered to viewers. Managers are trusted with conflict details. Email recovery requires proof of mailbox control before restoring access, including for helpers.
- Calendar comparison depends on existing calendar support and administrator approval for private hosts. Replace the proposed raw 300-character failure preview with a safe description such as “This looks like a sign-in page” to avoid exposing private content.
- Sheets close without automatic summaries. Localize If need be without custom labels. Use viewer-selected zones without organizer pinning. CSV exports include name, email, role, comment and one choice or claim per time, with no new organization field.
- Duplication copies meeting details, questions, times and settings for review under the original owner. Reset deadline, publication, invitations, participants, activity and bookings. Review past times before saving.
- Polls open on save. Westbrook can distribute the link at 19:00. Scheduled opening is outside the defined settings. Send one owner reminder 24 hours before deadline or immediately for shorter windows. With zero Yes votes across all times, leave the group closed for manual review.
- Existing booking, email, calendar, conferencing and embedding services are dependencies. Scope covers web, public poll interactions and embeds. Exclude recurring polls, ranked choices, automatic calendar matching across people, team scheduling, paid polls and API v2 expansion. The 90% usability thresholds are proposed beta acceptance targets.
