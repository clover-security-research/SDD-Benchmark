# Feature Specification: Meeting Polls

**Feature Branch**: No branch created (detached checkout)

**Created**: 2026-12-24

**Status**: Draft specification for an approved feature

**Input**: “Meeting Polls — find a time with a group”, PRD dated 2026-12-07. Partner beta is targeted for 2027-04-05 and general availability for v6.6 on 2027-05-10.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Agree on a time and book it (Priority: P1)

A recruiter proposes interview times from an existing event type. Each panelist votes from their phone. The recruiter reviews the votes and books the interview on their calendar.

**Why this priority** — This completes the scheduling task that currently requires a separate poll and manual booking.

**Independent Test** — Create a Hidden poll, invite panelists, submit three different answers, edit one from another device, then book the winning column.

**Acceptance Scenarios**

1. **Given** a priced event type, **when** the recruiter creates a poll from it, **then** its details and questions carry over and the editor explains that the booking will be free.
2. **Given** an invited panelist with an existing row, **when** they use the plain link on another device and verify the same email with different capitalization, **then** they can update that row and see only their own answers and the totals.
3. **Given** Yes, If need be and No votes, **when** the recruiter selects a column, **then** the first two voters are preselected. Confirming the selection creates one accepted booking and closes voting.

### User Story 2 - Claim a conference appointment (Priority: P1)

Families claim places on a teacher’s sign-up sheet when registration opens. Each family immediately receives a booking they can use as their receipt.

**Why this priority** — A sheet is only usable if the promised places survive simultaneous claims.

**Independent Test** — Open a sheet with one place per time and one time per family. Have two families claim the last place together, then release and reclaim it.

**Acceptance Scenarios**

1. **Given** a scheduled opening, **when** a family visits early, **then** they see the opening time and cannot claim. At opening they see the free-place count.
2. **Given** competing claims, **when** one succeeds, **then** only that family gets a booking, the time shows Full, and the other family can choose another available time.
3. **Given** a confirmed claim, **when** the family unclaims, **then** the booking is cancelled and another family can claim the place.

### User Story 3 - Delegate the poll (Priority: P2)

A department secretary uses a personal invitation to run a committee poll without a Cal.diy account.

**Why this priority** — Delegation lets the secretary coordinate the meeting while the professor remains its calendar organizer.

**Independent Test** — Promote an invited secretary, enter a vote on someone’s behalf, preview the participant view and revoke the role.

**Acceptance Scenarios**

1. **Given** a newly promoted secretary, **when** they open their personal link, **then** their badge and management panel appear, and they can correct any row or book on the owner’s behalf.
2. **Given** a secretary with the panel already open, **when** the owner removes the role, **then** subsequent management actions are refused and the secretary retains their own participant row.

### User Story 4 - Check a calendar before voting (Priority: P2)

A professor checks a university calendar against the proposed times and reviews the suggested votes before sharing them.

**Why this priority** — Prefilling reduces the work of checking every proposed time while leaving the participant in control.

**Independent Test** — Supply a subscription with a known overlap, change a suggestion and save. Repeat with an unreadable feed.

**Acceptance Scenarios**

1. **Given** an approved internal university calendar with one busy interval, **when** a guest checks it, **then** overlapping proposals show No and all others Yes. Existing saved votes remain intact until Save.
2. **Given** a calendar website pasted by mistake, **when** the check fails, **then** the dialog explains the error, shows a bounded safe preview when available and allows manual voting.

### User Story 5 - Share a club poll where members look (Priority: P3)

A captain chooses to publish a session poll under its event type or shares it through the club’s embedded poll.

**Why this priority** — Publication and embedding extend reach once voting works by personal or shared link.

**Independent Test** — Create two eligible polls from the same event type, publish both, then close the newest and compare the public card and embed.

**Acceptance Scenarios**

1. **Given** two published open polls, **when** a member visits the captain’s page, **then** “Vote on a time →” opens the newest eligible one. Closing it makes the older one appear.
2. **Given** a Hidden poll shared through an embed, **when** a guest opens it, **then** the guest has the same voting rights and visibility as on the standalone poll.

### Edge Cases

- Simultaneous saves for the same email create one row. Replaying a successful finalize, claim or cancellation cannot create extra bookings, consume extra places or free a place twice.
- A failed booking leaves the group poll unfinalized or the sign-up place available. A failed cancellation retains the claim until cancellation succeeds.
- If the deadline and a vote coincide, only votes accepted before the deadline count. Concurrent manual and automatic finalization can produce at most one booking.
- A participant changing a display name, comment or answers cannot thereby grant a role, take over another email identity or change another row.
- Removing a proposed time with a live claim requires cancellation of its bookings first. Reducing limits below existing claims is refused.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Signed-in owners can create polls from Bookings → Polls → New poll or an event type’s menu, and list, edit, close, duplicate, export and delete their polls. A poll starts with a title, description, duration, location and proposed times. The week view shows owner availability and distinguishes intentionally out-of-availability proposals with a dashed outline.
- **FR-002** — Creating from an event type prefills its details and copies booking questions. Participants can supply required answers for their bookings. Priced event types display a free-booking notice and generate no charge.
- **FR-003** — Defaults are Group poll, Everyone sees everything, Anyone with the link, no deadline and automatic finalization off. Owners can choose Hidden or Anonymous visibility, invitation-only access and a deadline. Sign-up sheets support 1–50 people per time and 1–10 times per participant, both initially one.
- **FR-004** — Saving provides a shareable /poll/<pollUid> address and printable QR code. Organizers can invite addresses one per line or import name,email CSV, optionally add a message, and send individual personal links. Each distinct invitee has one advance row with no answers.
- **FR-005** — Guests enter their name and email, choose Yes, If need be or No by time, optionally comment and save. Signed-in participants use their account email. Successful first saves send a personal link. Personal links and browsers remembered for 180 days offer “Edit my answers”.
- **FR-006** — One person’s email identifies one row per poll regardless of case. A returning participant on an unfamiliar device can recover that row through their mailbox or matching verified account, including from the plain link. Matching an email alone grants no access to the row or its privileges. Invitation-only saves require a verified invited identity. Refusals say “This poll is for invited people. Use the link from your invitation, or ask the organizer.”
- **FR-007** — The page, public poll data and embed disclose only the viewer’s permitted information. Everyone mode shows named rows, votes and comments. Hidden exposes only the participant’s own row and per-time totals. Anonymous uses stable “Participant 1” style labels, including on comments. Other participants’ emails, personal links, account identifiers and organizer calendar details stay private in all three modes.
- **FR-008** — Owners and co-organizers see named rows, email addresses, answers, comments and current conflicts for proposed times (event title, start, end and calendar name). They can switch instantly to a participant preview. Changes take effect across views without exposing one viewer’s privileged information to another.
- **FR-009** — Participants can change their own votes, name and comment. Managers can correct any row, record phoned-in votes, remove participants, invite, promote or demote a participant, edit settings, close, duplicate, export or finalize. Only the owner can delete. Promotion displays a badge and emails the recipient naming the inviter and poll. Personal or remembered access grants only the current role on that poll.
- **FR-010** — Guests can check a single-use subscription from Google, iCloud, Outlook, Nextcloud, Fastmail or Proton. Support secure subscriptions, including webcal links over HTTPS and legitimate redirects. Signed-in users may choose connected calendars. Return only busy/free suggestions for the proposed intervals. Participants review and edit before saving. Never retain the supplied address or calendar contents.
- **FR-011** — Admins can authorize specific internal calendar services, including Graz’s Nextcloud. Apply the same destination restrictions throughout redirects. Stop checks after 10 seconds or 5 MB. For unreadable calendars show “We couldn't read this as a calendar” with up to the first 300 characters of safe diagnostic text from an approved response. Omit sensitive content and render previews as plain text.
- **FR-012** — “Book this time” preselects Yes and If need be respondents. “Book another time” accepts an explicit alternative. Managers can add or remove attendees before confirming. Use the poll’s details, owner’s destination calendar, conferencing and ordinary booking confirmations. The agreed time bypasses availability and produces one accepted booking even when the source event type requires confirmation.
- **FR-013** — A finalized group poll displays its booked time, stops taking answers and links to the booking from Bookings. Send a finalization email with the time and calendar attachment to selected attendees. At a deadline stop accepting answers, remind the owner beforehand and, if enabled on a group poll, book the proposal with most Yes votes, breaking ties by earliest start. Sign-up sheets simply close.
- **FR-014** — Sheets show remaining places and Full times. Saving a claim immediately books that participant on the owner’s calendar despite conflicting availability, displays the confirmed booking and sends its standard confirmation. Enforce both limits under simultaneous requests, including claims by the same participant from two devices. Disable additional times for a participant at their limit. Unclaim uses normal cancellation and releases capacity.
- **FR-015** — Polls are unlisted by default and have no public directory or search. An owner can explicitly publish an open, anyone-with-link poll on its source event type card. The card links only to the most recently created eligible published poll. Embedding a poll preserves access rules, lifecycle and visibility.
- **FR-016** — Admins can toggle Meeting Polls under Admin → Features. It defaults on for new installations and upgrades to v6.6. Admin → Polls sets maximum open polls per owner (50 by default), participants per poll (500, including invitees) and calendar checking (on). Enforce limits on creation, duplication, invitations and joining. Existing participants can edit when the participant limit is reached. Disabling polls removes poll entry points and prevents poll operations while preserving existing bookings.
- **FR-017** — Booking creation and cancellation send the owner’s existing booking notifications to webhook subscribers with the poll reference (metadata.pollUid). Booking history records the owner as user actor and web app as source for finalizations and claims, and the participant as guest actor for unclaims. Management activity shows the person and time for row creation, answer edits, comments, role changes and finalization.
- **FR-018** — Report weekly poll creation, share sourced from event types, median time to finalization, share of participants using calendar checks, duplicate-participant rate and peak claims per minute. Operators can identify creation, finalization, claim and calendar-check outcomes. Calendar diagnostics record host, response status, latency and bytes while excluding secret addresses, response bodies and personal links.
- **FR-019** — Participants see times in their browser time zone and can switch zones without changing the underlying appointment. Sheets optionally open at a specified instant. Before then, participants can see the opening time but cannot claim.
- **FR-020** — Manager CSV exports contain participant name, email, comment and answers or claims by proposed time. Duplication copies details, proposed times, questions and settings into a fresh unlisted poll with its own link. The manager reviews dates and can explicitly copy invitation addresses before sending new invitations.

### Key Entities

- **Poll** — Owned by one user, optionally derived from an event type. Carries its share address, details, questions, access rules, limits, opening and deadline, creation and update times, and open, closed or finalized status. A finalized group poll references its booking.
- **Proposed time** — A start and end belonging to one poll. Votes and claims refer to that proposal across time-zone displays.
- **Participant** — One named email identity per poll, with invitation status, personal access, optional linked account, role and comment.
- **Answer or claim** — One participant’s response to one proposal. A live sign-up claim refers to its individual booking.
- **Booking** — The normal calendar appointment held by the owner, with selected attendees for a group poll or the claimant for a sign-up time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — An organizer can create a poll with 3–10 proposals and copy its share link in under one minute in a timed beta walkthrough.
- **SC-002** — Fewer than 2% of sampled beta polls contain a duplicate participant, using the same per-poll measure as the 23% baseline. A verified cross-device return updates exactly one existing row.
- **SC-003** — With 400 families attempting claims in the first two minutes, the 95th percentile from claim submission to a confirmed or refused result is under 300 ms. No time or participant exceeds its configured limit.
- **SC-004** — Every successful group finalization produces exactly one accepted owner booking with the chosen attendees. Every successful live claim maps to exactly one confirmed booking. Retrying either action preserves those counts.
- **SC-005** — In standalone and embedded privacy checks, zero other named rows are disclosed to Hidden participants and zero organizer calendar events are disclosed to any ordinary participant.
- **SC-006** — In partner acceptance walkthroughs a secretary can manage a committee poll without an account, a professor can review suggestions from the approved internal feed, and a club member can reach a published session from the captain’s card without a separate invitation.

## Assumptions

- The public-card request is an explicit publication exception to the unlisted goal. Publishing is opt-in per poll and unavailable for invitation-only polls.
- The participant privacy goals govern what leaves the service. The instant management preview is available to authorized managers. Cross-device recovery requires proof of mailbox control before a returning guest’s edits or remembered identity take effect.
- Internal feeds require instance approval of the calendar destination. A diagnostic preview may be shortened or withheld to protect credentials or private content. Ordinary participants cannot use calendar checking to read arbitrary internal resources.
- Scheduled opening is included for sign-up sheets to meet Westbrook’s launch requirement. Group polls open on creation. Deadlines without automatic finalization close submissions while allowing managers to finish booking a group manually. Send one owner reminder 24 hours before a deadline, or on setting it if less time remains.
- Auto-finalize is group-only. If nobody answered Yes, the earliest proposal wins the tie when it has willing attendees. If the winning time has no willing attendees, close voting and notify the owner for manual selection. An alternative time begins with an empty attendee selection.
- Localize “If need be” through the usual translations. Per-poll wording, organizer-pinned zones and a new organisation field are outside v1. Copying invitees is opt-in, with fresh personal links and no copied roles, answers, comments or bookings.
- Removing a participant with claims requires cancelling those bookings first. Closing a sheet preserves existing bookings and their normal cancellation options. Deleting a poll requires explicit owner confirmation and preserves existing bookings. Removing its source event type leaves the poll usable with its copied details.
- Delivery depends on existing account identity, calendars, conferencing, booking and cancellation, email, embeds and owner webhooks. V1 covers the web app, public poll interface and embed. Recurring polls, ranked voting, automatic cross-calendar time finding, team scheduling, paid polls and API v2 poll endpoints are outside scope.
