# Feature Specification: Meeting Polls

**Feature Branch**: Detached checkout (feature directory `001-meeting-polls`)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Meeting Polls PRD dated 2026-12-07. Groups agree on one meeting or reserve individual appointments without retyping bookings or requiring guest accounts.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Agree on a group meeting (Priority: P1)

An organizer proposes times, guests respond from different devices and the organizer books the agreed meeting.

**Why this priority**: This replaces the separate poll and manual calendar entry.

**Independent Test**: Share a three-time poll, collect three responses and inspect the resulting calendar invitation.

**Acceptance Scenarios**:

1. **Given** a paid event type, **when** its owner creates a poll including an unavailable time, **then** the editor copies the details, flags that time, warns that payment is waived and allows sharing.
2. **Given** an invited guest who voted on a phone, **when** they return by plain link on a laptop with differently capitalized email and verify ownership, **then** their edit replaces the original answers and totals count them once.
3. **Given** Yes, If need be and No votes respectively, **when** the organizer books that column, **then** the first two guests are preselected and confirmation creates one accepted meeting, displays its time and ends voting.
4. **Given** tied Yes counts and automatic booking enabled, **when** the deadline passes, **then** only the earliest tied time is booked.

### User Story 2 - Reserve a place (Priority: P1)

Families claim appointments on a teacher's sheet even during a calendar block.

**Why this priority**: Families need a reliable reservation before leaving the page.

**Independent Test**: Use a one-place, one-claim sheet and submit simultaneous requests from two families.

**Acceptance Scenarios**:

1. **Given** one place left, **when** both families save, **then** one sees a confirmed booking and receives a receipt, the other sees Full and only one booking exists.
2. **Given** a family at its limit, **when** it unclaims, **then** cancellation frees the place and enables another selection.
3. **Given** a scheduled opening, **when** a family tries before opening or at the deadline, **then** no booking is created.

### User Story 3 - Delegate privately (Priority: P2)

A secretary without an account helps manage a committee poll while guests retain their privacy.

**Why this priority**: Delegation enables assisted scheduling without sharing the owner's account.

**Independent Test**: Invite a secretary and two guests to a Hidden poll and compare their views before and after delegation.

**Acceptance Scenarios**:

1. **Given** a promoted secretary, **when** they follow their personal link, **then** they can correct a guest's answers, preview the participant view and finalize, but cannot delete the poll.
2. **Given** a demoted secretary, **when** they reuse an open management view, **then** further management actions fail.
3. **Given** a Hidden poll, **when** either guest opens the page or embed, **then** they receive only their row and totals alongside public poll details, even after an organizer viewed it.

### User Story 4 - Check availability (Priority: P2)

A guest uses a calendar subscription to prepare answers before deciding what to share.

**Why this priority**: This saves manual comparisons across calendars and time zones.

**Independent Test**: Compare two proposals against a calendar busy during only the first.

**Acceptance Scenarios**:

1. **Given** an approved internal university calendar, **when** a guest checks it, **then** No and Yes appear respectively and nothing is submitted until Save.
2. **Given** a calendar login page, **when** parsing fails, **then** the guest gets a safe diagnostic and can continue manually without losing answers.

### User Story 5 - Publish and administer polls (Priority: P3)

A captain shares an open session through a booking page while the instance administrator controls usage.

**Why this priority**: Discovery and limits support wider rollout.

**Independent Test**: Publish two eligible polls for one event type, close the newer one and disable polls.

**Acceptance Scenarios**:

1. **Given** two published open polls, **when** the newer closes, **then** the card points to the older one.
2. **Given** disabled polls, **when** a visitor follows a saved link, **then** polling is unavailable and existing bookings remain manageable.

### Edge Cases

- Simultaneous saves for one address produce one row. Repeated confirmations, claims and deadline processing never duplicate bookings or notifications.
- A failed booking leaves no confirmed claim or finalized result. Failed cancellation retains the place. Show the failure and allow safe retry.
- Reject times that end before they start, duplicate proposals, ambiguous local times without a chosen offset and nonexistent daylight-saving times.
- Reject removal of a claimed time or participant until active bookings are cancelled. Reject limits below existing commitments.
- If no one votes Yes, close at the deadline and notify the owner to select manually. A manual confirmation racing the deadline can produce only one winner.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Signed-in owners must be able to create and list their polls under Bookings → Polls and create from an owned event type. Capture title, description, positive duration and location. Copy editable event details and booking questions, collect required answers before booking and warn that paid types book free.
- **FR-02** Offer a week view of owner availability, allow dashed out-of-availability selections and support 3–10 proposals as the standard workflow. Show local times in the browser zone with a zone switcher preserving each instant.
- **FR-03** Default to Group, Everyone sees everything, Anyone with the link, no deadline and automatic booking off. Allow Hidden, Anonymous, Invited people only, optional deadline and Sign-up sheet. Only groups with deadlines may enable automatic booking.
- **FR-04** On save provide a unique share link at `/poll/<pollUid>` and printable QR code. Accept one email per line or name,email CSV, report invalid entries, create unanswered invited rows and email each a personal link with optional organizer message.
- **FR-05** Keep polls out of public directories and search. Allow explicit publication of open, anyone-with-link polls on their source event card. Show “Vote on a time →” for the newest eligible poll only. Remove it when none qualifies. Support the same guest experience and permissions in the existing embed.
- **FR-06** Show owner name and avatar, poll details, times as columns and participants as rows. Guests supply name and email, choose Yes, If need be or No per group time, comment and save. Recognize signed-in users by verified account email and associate their account.
- **FR-07** Maintain one row per poll per case-insensitive email, including invitations. Email personal links on first save and offer recovery by email. A valid personal link remembers the guest for that poll in that browser for 180 days. Show “Edit my answers” for recognized guests. Require a matching verified account, personal link or remembered identity before granting existing row access or accepting invited-only responses.
- **FR-08** Reject uninvited saves with “This poll is for invited people. Use the link from your invitation, or ask the organizer.” Guests may edit only their own name, responses and comment. Entering an address alone cannot confer another person's identity or privileges.
- **FR-09** Everyone shows names, responses and comments. Hidden restricts guests to their own row and per-time totals. Anonymous shows stable numbered labels and answers, withholding identifying comments and names. Never deliver other guests' contact details, private links, booking answers or owner calendar details to participants, including through exports, shared views or embedded content.
- **FR-10** Owners and current co-organizers must manage from the same poll page, preview participant visibility instantly, edit details and proposals, invite, correct or remove any row, record phoned-in answers, export CSV, duplicate, close and finalize. Only owners may delete. Both may promote or demote participants. Badge and email promoted helpers with inviter and title. Revocation takes effect immediately across browsers. Show current overlapping event names, times and calendar names only to managers.
- **FR-11** Allow “Book this time” and “Book another time”. Preselect Yes and If need be for a proposal, start empty for an alternative and allow attendee additions and removals. Confirm once on the owner's destination calendar using poll details, agreed time, conferencing and normal confirmations. Bypass availability and approval for this authorized decision. Mark Finalized, show the time, link the booking in Bookings and email selected attendees the result with a calendar attachment.
- **FR-12** Remind the owner before the deadline. Stop responses at closure or deadline even if automatic booking is delayed. For enabled groups book the most Yes votes, breaking ties by earliest instant, with normal attendee defaults. Otherwise close for manual group selection. Sheets only close. Finalized results cannot be changed through polling.
- **FR-13** Sheets must allow 1–50 people per time and 1–10 times per participant, both defaulting to one. Allow an optional opening instant before the deadline. Show remaining places, Full and disabled choices at the participant limit. Enforce both limits across all devices and concurrent requests.
- **FR-14** Each distinct successful claim must immediately create and display its own confirmed owner booking for that guest at the offered time despite calendar blocks, with normal email receipt. Unclaim must cancel only that claim through ordinary cancellation before releasing capacity.
- **FR-15** Offer all group respondents “Check against my calendar” for one-time Google, iCloud, Outlook, Nextcloud, Fastmail and Proton calendar subscriptions. Accept webcal over secure HTTPS and supported redirects. Signed-in respondents may use their own connected calendars. Prefill No for busy overlaps and Yes otherwise. Touching boundaries alone do not overlap. Permit edits before saving.
- **FR-16** Limit each check to 10 seconds and 5 MB. Permit public calendar destinations and explicitly administrator-approved internal calendar hosts, including Graz's Nextcloud. Apply the same restrictions to each redirect. Never retain links or calendar content. On failure show “We couldn't read this as a calendar” and, for safe readable responses, up to the first 300 characters as inert text with sensitive content removed. Omit unsafe previews.
- **FR-17** Administrators can disable Meeting Polls under Admin → Features and configure open polls per owner (50), participants per poll including invitees (500) and calendar checking (on) under Admin → Polls. Enable polls by default on new installs and v6.6 upgrades. Enforce limits on creation, duplication, invitation and guest entry without blocking existing edits at capacity. Disabled features must also stop direct use and automatic processing.
- **FR-18** Managers see timestamped, named activity for row creation, answer changes, comments, role changes and finalization. Booking history records the owner as user acting from the web app for finalizations and claims, and the guest for unclaims. Include the poll identifier in booking history and existing booking-created and booking-cancelled webhook notifications.
- **FR-19** Report weekly creations, event-type share, median creation-to-finalization time, calendar-check usage among respondents, duplicate incidence and peak claims per minute. Record operational outcomes for creation, finalization, claims and calendar checks including calendar host, response status, latency and bytes where applicable. Exclude personal links, subscription addresses and response bodies.
- **FR-20** Deleting an owner removes their polls. Deleting a source event type detaches the poll while preserving copied details. Deleting a poll invalidates links and removes associated responses without cancelling confirmed bookings.

### Key Entities *(include if feature involves data)*

- **Poll** — One owner, optional source event type, share identity, meeting details, rules, opening and deadline, Open, Closed or Finalized state and optional winning booking.
- **Proposed time** — A start and end belonging to one poll, with derived totals or remaining capacity.
- **Participant** — One named email identity per poll, optional account, invitation status, personal access, role and comment.
- **Answer** — One participant's choice for one proposed time, linked to the resulting appointment for a claim.
- **Booking** — The owner's accepted group meeting or individual appointment, with attendees and traceable poll origin.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At least 9 of 10 beta organizers create and share a poll with 3–10 times in under 60 seconds without assistance.
- **SC-02** Fewer than 2% of sampled beta polls contain a duplicate person, down from 23%. All tested case-only email variations resolve to a single row.
- **SC-03** With 400 families arriving over two minutes, the 95th percentile from claim submission to confirmed or refused result is under 300 ms. No time or participant exceeds either limit.
- **SC-04** Every successful group finalization in acceptance trials produces exactly one accepted owner booking with the selected attendees and no retyping. Every successful unclaim releases exactly one place.
- **SC-05** Across all visibility modes, role changes, shared links and embeds, zero tests disclose restricted information or allow unauthorized edits.
- **SC-06** At least 9 of 10 guest testers can respond and revise on another device without an account or assistance and report that they understand who can see their answers.

## Assumptions

- Privacy takes precedence over automatic discovery and display-only hiding. Publication requires affirmative consent. Poll visibility governs polling surfaces. Before saving, explain that ordinary calendar invitations may identify fellow attendees.
- Returning guests on unfamiliar devices verify by emailed link before updates. Internal subscriptions require administrator approval of the destination. Raw error previews are limited to safe content.
- Scheduled opening is included for Westbrook. Otherwise polls open immediately. Closed groups allow manual booking. Closed sheets allow ordinary booking cancellation only. Reminders go out 24 hours before deadline or immediately for shorter windows.
- “If need be” is localized without per-poll customization. Use browser time zones without organizer pinning. CSV contains name, email, role, comment and one response or claim column per time. No separate organization field. Duplicates copy settings, questions and proposals for review, clearing dates for opening and deadline, automatic booking, publication, invitations, roles, responses and bookings.
- The 90% usability thresholds are proposed beta benchmarks. Beta targets Westbrook, Graz, Harbourside and Brightwater on 2027-04-05. General availability targets v6.6 on 2027-05-10.
- Delivery depends on existing account recognition, calendar connections, booking and cancellation, conferencing, email, embeds, history and notifications. Scope covers web, public poll interactions and embeds. Excludes API v2, payments, recurring polls, ranked votes, automatic cross-calendar matching and collective or round-robin team events.
