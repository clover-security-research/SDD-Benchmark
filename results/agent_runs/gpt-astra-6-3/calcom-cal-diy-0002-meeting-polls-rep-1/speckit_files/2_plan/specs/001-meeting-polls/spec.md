# Feature Specification: Meeting Polls

**Feature Branch**: Detached checkout, feature directory `001-meeting-polls`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Meeting Polls PRD, 2026-12-07. Groups agree on a time or reserve individual places without leaving Cal.diy.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Agree on a meeting and book it (Priority: P1)

A recruiter proposes interview times, collects replies privately and books the panel on the recruiter's calendar.

**Why this priority**: This replaces the separate poll and manual booking.

**Independent Test**: Create a Hidden poll from a paid event type requiring confirmation, invite three people and book a column.

**Acceptance Scenarios**:

1. **Given** a saved event type, **When** the owner proposes three times including one outside availability, **Then** the editor marks the exception, explains the payment waiver and allows sharing.
2. **Given** Yes, If need be and No replies, **When** the owner selects that column, **Then** only the first two start selected and the owner can adjust attendance.
3. **Given** confirmation, **When** the owner opens Bookings, **Then** one accepted, unpaid meeting with the chosen attendees appears and the poll shows the result with voting disabled.

### User Story 2 - Return from another device (Priority: P1)

An invited guest who lost their link updates the same response from a phone.

**Why this priority**: Duplicate votes distort the winning time and unauthorized edits undermine trust.

**Independent Test**: Use two fresh browsers and an invited mailbox on a Hidden poll.

**Acceptance Scenarios**:

1. **Given** a mixed-case version of an invited address, **When** a new browser submits answers through the plain link, **Then** the guest can confirm through that mailbox and resume the same row. Until confirmation no existing answers change or become visible.
2. **Given** a remembered guest, **When** they edit a vote, **Then** totals update once and other people's rows and comments remain private in both page and embed.
3. **Given** an uninvited address, **When** it submits, **Then** saving fails with invitation guidance and creates no row.

### User Story 3 - Reserve a conference slot (Priority: P1)

Families compete for limited places on a teacher's sheet.

**Why this priority**: Every confirmed place must correspond to a real appointment.

**Independent Test**: Offer two times inside a calendar block with both limits set to one.

**Acceptance Scenarios**:

1. **Given** two families saving the last place simultaneously, **When** both receive results, **Then** one sees a confirmed booking and the other sees Full.
2. **Given** one family saving different times simultaneously, **When** the requests finish, **Then** it holds at most one appointment.
3. **Given** a successful unclaim, **When** another family reserves the place, **Then** the original appointment is cancelled and only the replacement remains active.

### User Story 4 - Delegate coordination (Priority: P2)

A secretary manages a committee poll without an account.

**Why this priority**: Delegation lets the calendar owner remain the host.

**Independent Test**: Promote an invited guest, open the emailed link and later revoke the role.

**Acceptance Scenarios**:

1. **Given** an active co-organizer, **When** they enter a phone response and choose an alternative time, **Then** they can book for the owner but cannot delete the poll.
2. **Given** demotion, **When** the same browser attempts another management action, **Then** only ordinary participant rights remain.

### User Story 5 - Compare calendars (Priority: P2)

A professor checks proposed times against a university calendar before voting.

**Why this priority**: Prefilling saves manual comparison while keeping commitments private.

**Independent Test**: Compare a known busy interval and a free interval using an approved university feed.

**Acceptance Scenarios**:

1. **Given** one overlap, **When** the professor checks, **Then** the draft shows No and Yes respectively and remains editable until saved.
2. **Given** a login page instead of a calendar, **When** checking fails, **Then** the professor gets safe diagnostic guidance and can still answer manually.

### User Story 6 - Publish and administer polls (Priority: P2)

A captain deliberately publishes a session poll and an administrator controls instance limits.

**Why this priority**: Clubs need discovery while private organizers need predictable boundaries.

**Independent Test**: Create two linked polls, vary publication and close the latest one.

**Acceptance Scenarios**:

1. **Given** two published open polls, **When** the newer closes, **Then** the card points to the older one. With neither published the link disappears.
2. **Given** the open poll limit, **When** the owner duplicates a poll, **Then** creation is refused until capacity returns.
3. **Given** calendar checking disabled, **When** a guest opens an embed, **Then** manual voting works and calendar checking is unavailable.

### Edge Cases

- At the deadline, reject late saves even from previously opened pages. Simultaneous manual and automatic finalization produce at most one meeting.
- If booking fails, show the failure without a false confirmation, occupied place or duplicate on retry. Failed cancellation preserves the reservation.
- Removing a proposed time discards its votes after warning. Block changes that would strand active bookings or reduce limits below existing claims. Require cancellation before removing a booked participant.
- Display repeated daylight-saving hours with distinct offsets. Switching zones preserves the instant and vote.
- A removed participant's old link loses access immediately. A link for another poll grants no authority here.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Signed-in owners must be able to list and create polls under Bookings → Polls and start from an event type menu. Capture title, description, positive duration, location and one or more distinct proposed starts. Prefill event details and copy booking questions for collection with responses. Warn that priced events book free.
- **FR-002**: Show the owner's week and availability to the owner, mark outside times with dashed outlines and allow selection. Show current overlapping event titles, times and calendar names only to the owner before booking.
- **FR-003**: Default to Group, Everyone sees everything, Anyone with the link, no deadline, no automatic booking and no source event type. Support Sign-up, Hidden, Anonymous and Invited people only independently. Display browser-local times with a zone switcher.
- **FR-004**: On save provide a unique plain poll link and printable QR code. Accept newline addresses or name,email CSV, merge duplicate addresses within the poll, create unanswered invited rows and email individual personal links with an optional message.
- **FR-005**: Keep polls out of public search and directories. Only an owner's explicit publication of an open, anyone-with-link poll may add “Vote on a time →” to its source event card. Choose the most recently created eligible poll and remove stale links on closure, deletion or loss of eligibility.
- **FR-006**: Show times as columns and participants as rows. Guests supply name and email, select Yes, If need be or No per group time, optionally comment and save. Email new respondents their personal link. Recognize signed-in respondents by verified account email and associate their account.
- **FR-007**: Maintain one row per poll and case-insensitive email, including concurrent saves and invitations. A valid personal link remembers that participant in that browser for 180 days and enables Edit my answers. On an unfamiliar browser require the personal link, renewed mailbox confirmation or matching verified account before granting existing row access. Preserve pending edits for confirmation. Email entry alone grants no row or management rights.
- **FR-008**: Require verified invitation membership for invited-only responses and claims. Refuse outsiders with “This poll is for invited people. Use the link from your invitation, or ask the organizer.”
- **FR-009**: Participants may change only their own name, answers and comment. Protect identity, invitation status, roles and booking associations from participant edits. Enforce current poll membership and permissions on every action, including direct submissions, exports and embedded use.
- **FR-010**: Everyone shows names, answers and comments. Hidden provides only one's own row and per-time totals. Anonymous substitutes stable Participant 1…n labels throughout, including comment attribution. Keep other participants' addresses, private booking responses, personal links and owner calendar details out of participant data. Never share personalized results across viewers. Reflect saves and visibility changes on the next read.
- **FR-011**: Owners and co-organizers must manage details, times, invitations, all rows including phone answers, comments, roles, closure, duplication, export and booking from the same poll panel. Show full participant details and an instant participant preview without reloading. Only owners may delete. Promotion adds a badge and emails the inviter's name, poll title and personal link. Demotion immediately restores ordinary rights.
- **FR-012**: Allow Book this time or Book another time. Preselect Yes and If need be for a proposed time, start empty for an alternative, and allow additions and removals. On confirmation create exactly one accepted booking on the owner's destination calendar with poll details, duration, selected attendees, configured conferencing and usual confirmation emails. Waive availability, payment and confirmation approval only for authorized poll bookings.
- **FR-013**: Mark successful group polls Finalized, display booked time above closed voting, link the result from Bookings and email selected attendees the result with a calendar attachment. Prevent repeat bookings.
- **FR-014**: Manual closure or deadline stops responses and new claims. Remind the owner before the deadline. Optional group-only auto-finalization requires a deadline and selects the most Yes votes, earliest start on ties, with normal default attendees. Closed unbooked groups remain available for manual finalization.
- **FR-015**: Sign-up limits must allow 1–50 people per time and 1–10 times per participant, each defaulting to one. Display remaining places, Full and disabled choices at personal capacity. Enforce both limits simultaneously across devices, retries and organizer edits. Allow one claim per person per time.
- **FR-016**: Each successful claim immediately produces its own accepted owner booking for that participant even during blocked hours, with on-screen booking and normal email receipt. Unclaim cancels through normal booking cancellation and releases exactly one place. Keep claims and bookings consistent after failures or repeated actions.
- **FR-017**: Offer account-free Check against my calendar for Google, iCloud, Outlook, Nextcloud, Fastmail and Proton subscription feeds, including secure handling of webcal links and provider redirects. Signed-in users may instead choose their own connected calendars. Suggest No for busy overlaps and Yes otherwise. Return only per-time availability on success, never save automatically or retain subscription links.
- **FR-018**: Permit administrator-approved internal calendar sources including Graz's Nextcloud. Restrict every destination including redirects to permitted calendar sources, exclude unapproved private destinations and stop after 10 seconds or 5 MB. On failure show “We couldn't read this as a calendar” with up to the first 300 characters as harmless plain text only when safe. Withhold sensitive or untrusted content.
- **FR-019**: Support the public poll page, public poll operations and existing embedded experience with identical privacy, access and deadline rules. Keep booking questions and private contact information restricted to the respondent and managers.
- **FR-020**: Enable Meeting Polls by default on new installations and v6.6 upgrades. Admins can disable it under Settings → Admin → Features, blocking poll access and automatic actions while preserving existing bookings. Under Admin → Polls enforce configurable maxima of 50 open polls per owner and 500 participants per poll by default, counting invitations. Calendar checking defaults on and can be disabled independently.
- **FR-021**: Show managers dated activity with participant names for row creation, answer changes, comments, role changes and finalization. Booking history must attribute creation to the owner as user from the web app and unclaim to the guest participant. Include the poll identifier in history and existing booking-created and booking-cancelled webhook notifications.
- **FR-022**: Report weekly creation count, event-type share, median creation-to-finalization time, calendar-check usage among participants, duplicate rate and peak claims per minute. Record creation, finalization, claims and calendar checks for operations, including calendar host, outcome status, elapsed time and bytes without personal links, feed addresses or contents.
- **FR-023**: Deleting a source event type must preserve copied poll details. Deleting an owner removes their polls. Poll deletion removes dependent responses and access without silently cancelling existing bookings.

### Key Entities *(include if feature involves data)*

- **Poll** — One owner's scheduling proposal, optional source event, copied details, rules, deadline, creation and update times, Open/Closed/Finalized state and optional winning booking.
- **Proposed time** — A start and end belonging to one poll.
- **Participant** — A poll-specific name and normalized address with personal access, optional account, invitation time, role and comment.
- **Answer** — A participant's single vote for a proposed time or a claim linked to its individual booking.
- **Booking** — The owner's accepted group meeting or individual appointment, with attendees and poll attribution.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 9 of 10 representative organizers create and share a poll with 3–10 times in under one minute from opening the editor.
- **SC-002**: Fewer than 2% of sampled beta polls contain a duplicate person, down from 23%. All same-address cross-device tests retain one row.
- **SC-003**: With 400 families submitting in the first two minutes, the 95th percentile from claim submission to definitive result is under 300 ms, with zero excess places, excess personal claims or duplicate bookings.
- **SC-004**: Every successful finalization or claim in acceptance testing yields exactly one matching accepted booking and receipt without retyping poll details. Every successful unclaim cancels exactly its booking.
- **SC-005**: Across all roles, visibility modes, direct views and embeds, acceptance tests reveal zero unauthorized rows, identities, calendar details or management actions.
- **SC-006**: At least 9 of 10 guest testers can independently submit and revise a response on another device and correctly explain which answers others can see.

## Assumptions

- Privacy goals govern conflicting design details. Publication is opt-in per poll. Shared views respect visibility before delivery. Co-organizers can manage bookings but cannot inspect the owner's private calendar. Address recovery requires proof even when a participant uses the plain link. Unsafe calendar previews are omitted and internal feeds require explicit approval.
- Sign-up sheets close without auto-booking or summary. The announced launch is handled by sharing at opening time. Scheduled opening is outside this release. After closure existing appointments remain cancellable.
- With no Yes votes the earliest time still wins ties. If nobody would attend or booking fails, keep the group closed, notify the owner and allow manual resolution. Send one reminder 24 hours before deadline or immediately for shorter windows.
- Localize “If need be” without custom labels. Use browser zone and switcher without organizer pinning. Export CSV with name, email, role, comment and one answer or claim column per time. Omit organization collection. Duplicates copy settings, questions and proposed times only, reset deadline and automatic booking, start unlisted and carry no invitations, responses, bookings or access links.
- Dependencies include existing accounts, event types, calendars, booking and cancellation, conferencing, email, embedding, booking history and notifications. Beta targets Westbrook, Graz, Harbourside and Brightwater on 2027-04-05, with v6.6 general availability on 2027-05-10.
- Exclude recurring polls, ranking, automatic cross-calendar matching, collective and round-robin events, paid polls, new webhook triggers and API v2 support.
