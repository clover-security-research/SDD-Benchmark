# Feature Specification: Meeting Polls

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Meeting Polls PRD, updated 2026-12-07. Beta target 2027-04-05 with Westbrook, Graz, Harbourside and Brightwater. General availability target 2027-05-10 in v6.6.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Agree on a time and book it (Priority: P1)

A host offers times, collects responses from guests on their phones or laptops and books the group without retyping the meeting.

**Why this priority**: This completes the core scheduling journey.

**Independent Test**: Create a three-time poll, invite three guests, collect each kind of answer and book a column. Inspect the host's booking and the guests' confirmations.

**Acceptance Scenarios**:

1. **Given** a paid event type, **when** its owner creates a poll, **then** the editor shows the copied details and questions, warns that poll bookings are free and allows the owner to offer a time outside availability.
2. **Given** an invited guest who voted on a laptop, **when** they return through the plain link on a phone with differently capitalized email and confirm their identity, **then** their changes appear on the original row and the phone offers “Edit my answers.”
3. **Given** a mix of answers, **when** the owner books a column, **then** Yes and If need be voters are preselected, the owner can adjust attendees, and confirmation produces one accepted booking and locks voting.
4. **Given** a group poll with automatic booking and two times tied for most Yes votes, **when** the deadline passes, **then** the earlier tied time is booked once.

### User Story 2 - Claim a conference slot (Priority: P1)

A family reserves a place on a teacher's sheet and leaves with a confirmed appointment.

**Why this priority**: Each sign-up is a booking commitment, including during the rush at opening.

**Independent Test**: Open a sheet over a teacher's existing calendar block. Have two families request the last place together, cancel the winner's claim and let the other family take it.

**Acceptance Scenarios**:

1. **Given** a sheet scheduled for 19:00, **when** families visit early, **then** they see the opening time and can claim only from 19:00 onward.
2. **Given** one remaining place, **when** two families compete, **then** one receives a booking, the other sees Full, and only one booking exists for that place.
3. **Given** a participant at their claim limit, **when** they unclaim, **then** their booking is cancelled, the place reopens and they may choose another time.

### User Story 3 - Delegate a private poll (Priority: P2)

A department secretary manages a poll without an account. A recruiter can use the same tools while keeping candidates' responses private.

**Why this priority**: Delegation and confidentiality determine whether the partner organizations can use polls.

**Independent Test**: Promote an invited guest on a Hidden poll, edit another row from their personal link, preview the participant view, then demote them and revisit the page.

**Acceptance Scenarios**:

1. **Given** a promoted guest, **when** they open their link, **then** they see the management panel, can correct any row and book on the owner's calendar, and cannot delete the poll.
2. **Given** a Hidden poll, **when** a candidate opens the page or embed, **then** only their own row and per-time totals are available. A demoted manager has the same restrictions on their next request.
3. **Given** an invitation-only poll, **when** an uninvited guest submits an answer, **then** the invitation guidance appears and no vote is recorded.

### User Story 4 - Check a calendar before answering (Priority: P2)

A guest checks a subscription calendar and reviews suggested answers before saving them.

**Why this priority**: This reduces manual comparison for guests, including professors using a university calendar.

**Independent Test**: Check an approved university feed containing one overlapping appointment and one appointment ending exactly at another option's start.

**Acceptance Scenarios**:

1. **Given** those appointments, **when** the guest checks the feed, **then** the overlapping option suggests No and the adjacent option suggests Yes. The guest may change either suggestion before saving.
2. **Given** an unreadable calendar, **when** the check fails, **then** the guest gets a diagnostic and can still answer manually with their existing choices intact.

### User Story 5 - Share and operate polls (Priority: P3)

A club captain publishes an open session on their booking page. An instance admin controls access and capacity.

**Why this priority**: Discovery and operational controls support rollout beyond direct invitations.

**Independent Test**: Publish a club poll, follow its event card and embed, close it, and inspect both surfaces again.

**Acceptance Scenarios**:

1. **Given** two published open polls for one event type, **when** the newer closes, **then** its card points to the earlier open poll. When both close, the link disappears.
2. **Given** an instance at its participant limit for one poll, **when** another person joins, **then** they see the limit and existing participants can still edit.
3. **Given** an admin disables calendar checking, **when** a guest visits through a shared link or embed, **then** manual answers remain available and calendar checks are refused.

### Edge Cases

- A repeated confirmation, claim or cancellation must converge on the original result. A failed booking must leave a retriable poll or available place. Concurrent closing, finalizing and voting must yield a consistent final tally and booking.
- Reject duplicate proposed instants and invalid intervals. Show the local date, time and offset for repeated clock hours. Changing the display zone preserves the instant being voted on.
- An owner removing a claimed time or participant must see the affected bookings and confirm cancellation before places or rows are removed. Closing a sheet preserves confirmed bookings.
- If the owner is deleted, remove their polls. If a source event type is deleted, retain the poll and its copied details.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Signed-in owners can list and create polls from Bookings → Polls or create one from an event type menu. Capture title, description, duration and location. Copy those values and booking questions from a selected event type. Show a no-payment notice for priced types and collect applicable required booking answers before booking.
- **FR-002** — The owner's week view shows availability and accepts deliberately conflicting times with a dashed outline. On save, provide the plain /poll/<pollUid> link and a printable QR code.
- **FR-003** — Default to Group, Everyone sees everything, Anyone with the link, no deadline and automatic booking off. Offer Hidden, Anonymous, invitation-only and an optional deadline. Sign-up sheets accept 1–50 people per time and 1–10 times per person, each defaulting to one.
- **FR-004** — Managers can invite newline-separated addresses or name,email CSV entries with an optional message. Create one unanswered row per distinct address, mark it invited and email its poll-specific personal link. An unanswered invitation contributes no votes.
- **FR-005** — Accountless guests enter name, email, a Yes / If need be / No answer per proposed time and an optional comment. Saving emails a personal link and remembers the guest for 180 days in that browser for this poll. Opening a personal link also remembers them. Recognize a signed-in participant by verified account email and associate their row with their account.
- **FR-006** — Match emails case-insensitively within a poll, including pre-created invitations. On a new device, let the participant recover the same row through their mailbox. Require proof of row ownership before revealing, changing or remembering an existing row. For invitation-only polls require an invited row and show rejected guests “This poll is for invited people. Use the link from your invitation, or ask the organizer.”
- **FR-007** — Show times as columns and participants as rows. Everyone mode shows names, comments and answers. Hidden shows only one's own row and per-time totals. Anonymous substitutes stable “Participant 1” style labels and attributes comments accordingly. Other guests' email addresses, access links and private calendar details must remain inaccessible in every participant view, including public poll data and embeds.
- **FR-008** — Owners and co-organizers can edit details and times, invite, add or correct any row, remove participants, promote or demote co-organizers, close, finalize, duplicate and export. Only the owner may delete. Participants may edit their own answers, name and comment. Changes to an identity address require verification before it grants access. A participant cannot grant management rights through any row edit.
- **FR-009** — Show the co-organizer badge and email the promoted person the inviter's name, poll title and personal link. Verified co-organizers manage the poll from the same slide-over panel as the owner. Demotion revokes management access immediately across devices. The panel shows current overlapping owner events with title, start, end and calendar name and offers an instant participant-view preview.
- **FR-010** — Manual group finalization offers “Book this time” and “Book another time.” For a proposed time preselect Yes and If need be voters. For another time start with an empty selection. Managers can add or remove attendees before confirming. Use the poll's details, owner's destination calendar, conferencing and normal confirmation emails. Honor the deliberate time despite availability conflicts. Create one accepted, payment-free booking even when the original event type requires confirmation.
- **FR-011** — A finalized poll displays the booked time, stops receiving answers and links to the resulting booking from Bookings. Send the finalized notice with booked time and calendar attachment to selected attendees. At the deadline stop new answers and claims. If automatic booking was enabled on a group poll, book the time with most Yes votes, breaking ties by earliest instant. Otherwise managers may finalize a closed group poll manually. Remind the owner of an approaching deadline.
- **FR-012** — Show remaining places per time, Full when exhausted, and disable additional times for a participant at their limit. Enforce both limits for simultaneous submissions, including the same participant on two devices. A successful claim immediately shows its own accepted booking on the owner's calendar and sends the normal confirmation. A calendar block does not prevent a claim. Unclaim uses normal cancellation and releases the place only once.
- **FR-013** — Guests can check Google, iCloud, Outlook, Nextcloud, Fastmail or Proton subscription calendars, including webcal links over HTTPS and supported provider redirects. Signed-in guests may choose their connected calendars. Count overlaps with busy occurrences including recurring events and respect their time zones. Suggest No for overlaps and Yes otherwise. Checking alone never submits answers.
- **FR-014** — Use subscription links and feed contents only for the requested check. Apply a 10-second total timeout and 5 MB maximum. Restrict internal calendars to destinations approved by the instance admin, including after redirects. On failure show “We couldn't read this as a calendar”. When safe, show up to the first 300 characters as plain text, withholding credentials, private content and responses from unapproved destinations.
- **FR-015** — Polls are unlisted by default and absent from public directories and search. For a deliberately published open-access poll, show “Vote on a time →” under its source event type on the owner's public page. Select the newest eligible open poll. Personal invitations, shared links and the existing poll embed must all respect the viewer's current permissions, visibility, deadline and poll status.
- **FR-016** — Admins can disable Meeting Polls from Admin → Features. Enable it by default on new installations and v6.6 upgrades. Admin → Polls controls open polls per owner (default 50), participants per poll (default 500, including invitations) and calendar checking (default on). Enforce limits on creation, duplication, invitation and joining as applicable. Disabling polls suspends poll access and automatic booking while preserving records and existing bookings.
- **FR-017** — Management activity identifies the actor and time for row creation, answer changes, comments, promotion, demotion and finalization. Booking history records finalize and claim under the owner as a user, with web-app source and poll UID. Record unclaims under the participant as a guest. Existing booking-created and booking-cancelled notifications to integrations carry the poll UID in booking metadata.
- **FR-018** — Report weekly creation count, fraction created from event types, median creation-to-finalization time, calendar-check adoption among participants, duplicate-participant rate and peak claims per minute. Record create, finalize, claim and calendar-check operations in poll logs. Calendar-check diagnostics include host, status, latency and byte count while excluding subscription secrets, response bodies and personal links.
- **FR-019** — Managers can export names, emails, answers or claims by time and comments as CSV. Duplication creates an independent poll with copied details, questions, settings and editable times. Offer an explicit choice to copy invitees as fresh rows with new personal links. Votes, comments, roles and bookings start empty or at participant defaults.

### Key Entities

- **Poll** — One owner's meeting proposal with a shareable identifier, optional source event type, copied meeting details, response rules, status, optional opening time and deadline. A finalized group poll references one booking.
- **Proposed time** — A start and end instant belonging to one poll, with totals or available places derived from responses.
- **Participant** — A poll-specific person identified by normalized email, with name, optional account association, invitation status, personal access, role and optional comment.
- **Answer or claim** — One participant's response to one proposed time. A confirmed sign-up claim references its own booking.
- **Booking** — The ordinary Cal.diy appointment resulting from group selection or an individual claim, retaining the originating poll identifier.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a timed walkthrough an organizer can create and share a poll with 3–10 proposed times in under one minute.
- **SC-002** — Fewer than 2% of sampled polls contain duplicate rows for the same person, measured against the 23% export baseline. A guest returning on a second device with the same email completes the journey with one row and no account.
- **SC-003** — With 400 families arriving over two minutes, the 95th percentile time from submitting a claim to receiving its booking or refusal is under 300 ms. Zero slots or participants exceed their limits; every confirmed claim has exactly one booking.
- **SC-004** — In the group-booking walkthrough, the host and selected attendees receive the ordinary booking outcome with zero meeting details retyped and exactly one accepted booking, including after a retry.
- **SC-005** — In the Brightwater walkthrough, zero other candidates' identifying details or individual answers are accessible to a Hidden participant across the page, shared data and embed. In the Graz walkthrough, an accountless secretary completes finalization and a professor reviews suggestions from the approved internal calendar.
- **SC-006** — In the Harbourside walkthrough, a member reaches the published poll in one click from the event card. Across the same instance, zero unlisted or invitation-only polls appear on public cards.

## Assumptions

- The 3–10 range is the timed creation benchmark. The PRD gives no hard maximum on proposed times. Require at least two distinct choices for a group poll and one for a sheet. Westbrook's announced launch calls for optional scheduled opening of sheets; default to opening immediately.
- Explicit publication reconciles Harbourside's discovery requirement with the unlisted default. Allow it only for open-access polls linked to an event type. Duplication resets publication, opening time and deadline for review.
- A typed address identifies a row but cannot establish authority over it. A matching verified session, personal link or remembered browser proves ownership. A guest using only the plain link on a fresh device receives a recovery email before a matched row can change. Apply the same rule to co-organizers.
- Visibility governs everything delivered to the viewer. Management preview uses the manager's existing access. Shared or cached views must preserve viewer boundaries, and a save or permission change must be reflected on the next read.
- Support Graz through explicit approval of its internal feed destination. Limit failure previews to safe diagnostic text, such as a login-page heading. Omit the preview when the response cannot safely be shown.
- Auto-finalization applies only to group polls. If every option has zero Yes votes, the earliest wins under the stated tie rule, provided at least one eligible attendee can be booked. With no eligible attendees, close voting and notify the owner to select attendees manually.
- Use localized equivalents of “If need be” without per-poll label customization. Display times in the browser zone with a switcher. Organizer-pinned display zones and a free-text organisation field are outside v1. Invite-list copying defaults off.
- Assume one owner deadline reminder 24 hours beforehand, or immediately for a shorter lead time. After closure, ordinary cancellations remain available. Deleting a poll preserves existing bookings unless separately cancelled.
- Delivery depends on existing booking, cancellation, calendar, conferencing, email, embed, audit and webhook facilities. Scope covers the web app, its public poll interface and embed. Recurrence of polls, ranked voting, automatic cross-calendar time discovery, team scheduling, paid polls and API v2 endpoints are outside v1.
