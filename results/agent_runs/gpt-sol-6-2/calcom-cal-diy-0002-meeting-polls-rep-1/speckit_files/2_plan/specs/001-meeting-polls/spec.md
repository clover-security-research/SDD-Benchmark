# Feature Specification: Meeting Polls

**Feature Branch**: Current checkout (detached HEAD)  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Meeting Polls PRD, approved 2026-12-07

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a poll and collect answers (Priority: P1)

As an organizer, I want to propose times and share a poll so guests can respond from any device without creating an account.

**Why this priority**: This replaces the separate poll tool and gives organizers one set of answers per person.

**Independent Test**: Create a poll, invite a guest, and have them save and revise answers on two devices.

**Acceptance Scenarios**:

1. **Given** an organizer proposes three times, including one outside their availability, **When** they save, **Then** they receive a share link and can print its QR code. The editor distinguishes the out-of-availability time.
2. **Given** an invited guest opens the plain link on a new device and enters the same email with different capitalization, **When** they verify ownership through their personal link and save, **Then** their existing row is updated and the browser remembers them.
3. **Given** an invited-only poll, **When** an uninvited guest attempts to save, **Then** the poll displays the invitation-only message and creates no row.

### User Story 2 - Delegate and book the agreed time (Priority: P1)

As an owner, I want a co-organizer to manage responses and book the agreed time on my calendar.

**Why this priority**: The person coordinating the group can finish scheduling without an account or access to the owner's calendar account.

**Independent Test**: Promote an invited guest, have them revise a row and finalize, then verify the owner's booking and attendee confirmations.

**Acceptance Scenarios**:

1. **Given** an owner promotes a participant, **When** that participant opens their personal link, **Then** they can manage the poll and update rows. After demotion, the same link grants participant access only.
2. **Given** a time with Yes, If need be and No responses, **When** the co-organizer selects it, **Then** the confirmation dialog starts with the Yes and If need be respondents and allows additions and removals. Confirming creates one accepted booking on the owner's calendar and closes voting.
3. **Given** auto-finalization is enabled and two times tie for most Yes answers, **When** the deadline arrives, **Then** the earliest tied time is booked with its Yes and If need be respondents.

### User Story 3 - Claim and release a sign-up slot (Priority: P1)

As a participant, I want a confirmed booking as soon as I claim a place on a sign-up sheet.

**Why this priority**: Schools need each claim to reserve a place even during a rush.

**Independent Test**: Open a scheduled sheet, race two guests for its last place, then have the winner unclaim.

**Acceptance Scenarios**:

1. **Given** a slot with one place remaining and two simultaneous eligible claimants, **When** both submit, **Then** exactly one receives a booking and the other sees that the time is full.
2. **Given** a participant holds their maximum claims, **When** they try to claim another, **Then** the request is refused. Canceling a claim sends the normal cancellation and makes its place available again.
3. **Given** a sheet scheduled for 19:00 and a slot covered by an owner calendar block, **When** an eligible guest claims it at or after 19:00 within the response window, **Then** the block does not prevent the booking.

### User Story 4 - Control participant visibility and discovery (Priority: P2)

As an organizer, I want to control who can discover a poll and what participants can see.

**Why this priority**: Recruiting needs candidate privacy, while clubs want to share selected polls from a familiar page.

**Independent Test**: Open the same Hidden poll as its owner, a participant and an embedded visitor, then check discovery on the owner's booking page.

**Acceptance Scenarios**:

1. **Given** a Hidden poll, **When** a participant views it directly or embedded, **Then** they receive only their own response row and per-time totals. The organizer can preview that view immediately.
2. **Given** a public event type with two eligible published polls, **When** someone visits the booking page, **Then** its card links to the most recent eligible open poll. Closing it reveals the next eligible poll, if any.

### User Story 5 - Prefill answers from a calendar (Priority: P2)

As a participant, I want to check proposed times against my calendar before submitting answers.

**Why this priority**: Guests can respond accurately without manually comparing each time.

**Independent Test**: Submit a supported calendar subscription link with a known busy interval and verify the suggested answers before saving.

**Acceptance Scenarios**:

1. **Given** a guest supplies a supported subscription link, including a feed on an instance-approved internal calendar service, **When** the check succeeds, **Then** overlapping times are prefilled No and the rest Yes, with all suggestions editable before save.
2. **Given** an invalid feed or a calendar destination outside instance policy, **When** a guest checks it, **Then** they see a calendar-read error and can still answer manually.

### Edge Cases

- A deadline, close action, or finalization can coincide with a save. Enforce the response window when accepting the change. A failed finalization creates no finalized state, and retries and simultaneous finalizations yield at most one booking.
- Claims must respect both limits even when requests for different times arrive simultaneously from the same participant. Repeating a successful claim for the same time returns the existing booking. Failed booking or cancellation leaves capacity consistent with active bookings.
- Removed times with active claims cannot be deleted until those claims are canceled. Lowering a limit below existing claims is refused. Removing a participant with active claims requires canceling those claims first.
- An expired, revoked, or wrong-poll personal link grants no access to a row. Concurrent case variants of one address still yield one row.
- A calendar lookup that times out, exceeds the size limit, or fails parsing preserves existing answers. Removing the source event type leaves the poll usable with its copied details.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** The signed-in owner MUST be able to create, list and manage their own polls from Bookings → Polls, and start a poll from an event type menu. The editor MUST support title, description, duration and location, prefill event-type details and booking questions when applicable, and explain that priced event types book without payment.
- **FR-002** The owner MUST be able to propose 3–10 times in a week view showing their availability, including times outside availability, which MUST be visibly marked. Participants MUST see times in their browser time zone by default and be able to switch zones.
- **FR-003** Polls MUST default to Group, Everyone sees everything, Anyone with the link, no deadline and auto-finalization off. Sign-up sheets MUST default to one place per time and one claim per participant and accept limits of 1–50 and 1–10 respectively. Organizers MUST be able to schedule when responses open and set an optional deadline after opening. The deadline MUST end new responses and claims.
- **FR-004** Organizers MUST be able to share a plain link and printable QR code, or invite guests using newline-delimited email addresses or name/email CSV. Invitations MUST create unanswered rows and email personal links with an optional message. Reinviting a matching address MUST reuse its row.
- **FR-005** Guests MUST be able to submit name, email and Yes, If need be or No per proposed group time without an account. Signed-in guests MUST be recognized by their account email. A personal link MUST allow a guest to return and edit their answers and remember the browser for up to 180 days. The system MUST email new guests a personal return link.
- **FR-006** Polls MUST maintain one row per case-insensitive email address. Returning on another device MUST reuse the row after proving control via an existing personal link, a fresh link sent to that address, or a matching verified account. Entering an address alone MUST NOT grant access to an existing row. Invited-only polls MUST accept responses only from verified invitees and tell uninvited guests to use their invitation or ask the organizer.
- **FR-007** Participants MUST be able to edit their own name, answers and comment within the response window. Owners and co-organizers MUST be able to correct any participant's details and answers, add or remove participants, and grant or revoke co-organizer access. Email changes MUST preserve row uniqueness and require verification before the new address grants participant access. Only the owner may delete the poll. Co-organizers MUST be able to use the management panel from their personal link or remembered browser without an account.
- **FR-008** The grid MUST show proposed times, answers and permitted comments. Everyone sees everything MUST show participant display names and responses. Hidden MUST show only the viewer's own row and per-time totals. Anonymous MUST use stable numbered labels for other rows and suppress identifying details. Other participants' email addresses and personal links MUST stay private in every mode. These rules MUST apply to all participant-facing data, including embeds. Organizers MUST be able to preview participant visibility immediately.
- **FR-009** Only the owner and authorized co-organizers MUST be able to see calendar conflicts for proposed times, including overlapping event title, period and calendar name. Participants MUST see proposed times without owner availability or conflict details. Organizer edits MUST appear on the next read. Changes to access or visibility MUST take effect immediately across all views.
- **FR-010** Organizers MUST be able to finalize a group poll at a proposed or custom time and review, add or remove attendees before confirming. A proposed time MUST preselect Yes and If need be respondents. Finalization MUST create exactly one accepted booking under the owner's identity using poll title, description, location, booking questions where applicable, and the owner's configured calendar, conferencing and confirmation delivery. It MUST honor the chosen time even if the owner's calendar is busy or the source event type requires approval. The finalized poll MUST show the booked time and the owner's Bookings list MUST link to the booking.
- **FR-011** Group auto-finalization MUST use the most Yes votes, breaking ties by earliest start, and invite the winning slot's Yes and If need be respondents. A sign-up sheet MUST close at its deadline and MUST NOT auto-finalize. The owner MUST receive a deadline reminder and participants MUST receive a finalization notice with a calendar attachment as applicable.
- **FR-012** Sheets MUST show places remaining and disable full or ineligible times. An eligible claim MUST immediately return a confirmed booking for that participant, send the regular confirmation, and respect both limits under concurrent use. Claims MUST honor the organizer's offered time regardless of calendar blocks. Participants MUST be able to unclaim their own bookings through normal cancellation, including after the sheet closes, subject to the booking's cancellation rules.
- **FR-013** Guests MUST be able to check availability using compatible Google, iCloud, Outlook, Nextcloud, Fastmail and Proton subscription feeds, including secure handling of webcal links and provider redirects. Instance-approved internal calendar services MUST be supported. Destinations and redirects MUST stay within instance policy. Signed-in participants MUST also be able to use their own connected calendars.
- **FR-014** Calendar checks MUST prefill editable Yes or No responses based on busy overlap, complete or fail within 10 seconds and accept at most 5 MB of feed data. Subscription links and feed contents MUST be used only for the check and excluded from storage and logs. Failures MUST show “We couldn't read this as a calendar” with a safe diagnostic and guidance to use the subscription link. Raw fetched response text MUST remain private.
- **FR-015** Polls MUST remain absent from general public lists and search. An organizer MUST be able to explicitly publish a link for an open, currently accepting, open-access group poll created from a publicly visible event type. That event type card MUST show “Vote on a time” linking to the most recent eligible published poll. Organizer lists MUST remain private. Shared polls MUST support the existing embed experience and retain their permissions there.
- **FR-016** Owners and co-organizers MUST be able to edit, close, duplicate and export a poll. CSV export MUST include participant name, email, role, per-time answers or claims, and comments. A duplicate MUST start as a new open poll with copied settings and proposed times, without response or booking history. Closing or deleting a poll MUST preserve existing bookings.
- **FR-017** Instance administrators MUST be able to disable Meeting Polls and independently disable participant calendar checks. Meeting Polls MUST default to on for new installs and upgrades to v6.6. Calendar checking MUST default to on. Admin settings MUST enforce configurable limits of 50 open polls per owner and 500 participants per poll by default, including invited rows.
- **FR-018** Poll bookings and cancellations MUST emit the owner's existing booking-created and booking-canceled webhooks with the poll identifier. Booking history MUST identify the owner as actor for finalization and claims, the participant as guest actor for unclaims, and the poll as the source context for web activity. The management activity view MUST show row creation, answer changes, comments, role changes and finalization with actor names and times.
- **FR-019** Reporting MUST track weekly poll creation, source event type share, median time to finalize, calendar-check usage, duplicate participant rate and peak claims per minute. Operational logs MUST record create, finalize, claim and calendar-check outcomes, including calendar-check host, status, latency and byte count while omitting subscription secrets.

### Key Entities *(include if feature involves data)*

- **Poll** — Owner, optional source event type, copied booking details, settings, response window, status, publication choice and optional resulting group booking.
- **Proposed time** — A start and end within a poll, with vote totals or remaining claim capacity.
- **Participant** — One identity per poll and normalized email, with invitation, name, personal access, optional account association, role and comment.
- **Response or claim** — A participant's answer to one proposed time or an active place linked to that participant's booking.
- **Booking and activity** — The resulting group or individual booking, plus management and booking history attributed to the relevant actor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 90% of representative organizers in a usability test can create and share a poll with 3–10 proposed times in under 60 seconds.
- **SC-002** At least 90% of representative guests can answer and update a poll from a second device on their first attempt without creating an account. Fewer than 2% of beta polls contain a duplicate participant, compared with the PRD's 23% baseline.
- **SC-003** Every successful group finalization in acceptance testing produces exactly one accepted owner booking with the reviewed attendees, expected calendar entry, confirmation emails and a conferencing link when configured.
- **SC-004** Under 400 attempted claims within two minutes of opening, 95% return an outcome in under 300 ms with zero capacity violations, excess participant claims or duplicate bookings.
- **SC-005** All visibility and access acceptance cases pass across direct and embedded views, including zero unauthorized exposures of Hidden responses, participant email addresses or owner conflicts.

## Assumptions

- Sign-up sheets only close at the deadline. The If need be label follows the viewer's locale. The export uses the listed columns, with no organization field in v1.
- Duplicates exclude invitees, votes, claims and delegated roles. They clear deadlines, scheduled opening and public publication so organizers can review before sharing. Participants can switch time zones freely. Organizer-pinned zones are outside v1.
- Polls are unlisted by default. Explicit booking-page publication resolves the PRD's competing discovery requirements. Scheduled opening applies to both poll types and covers the school launch scenario.
- Verified email ownership takes precedence over address-only recovery. Participant edits cannot grant management permissions. Role removal takes effect for existing links and browser sessions. Reassigning an email revokes prior row access and sends the new address a verification link.
- Privacy rules apply to data delivered to the viewer as well as what the grid displays. Anonymous comments are visible only to their authors and organizers because free text can identify its author. Hidden comments are visible to the author and organizers.
- Internal calendar access is limited to destinations explicitly approved by the instance administrator. Calendar failures use safe diagnostic guidance in place of the raw 300-character body preview in the PRD.
- Custom-time finalization starts with an empty attendee list. Auto-finalization with zero Yes or If need be respondents on the winning time closes the poll and informs the owner without booking an empty meeting. Deadline reminders are sent 24 hours before closing, or immediately if an open poll's deadline is sooner.
- The 300 ms target is measured from claim submission to a booking outcome in the launch load test. Regular booking, calendar, notification and embedding capabilities are dependencies.
- V1 covers the web app, guest poll interactions and embed. Recurrence, ranked choice, automatic cross-calendar scheduling, collective and round-robin team events, API v2 and paid booking are outside scope.
- Rollout targets are beta on 2027-04-05 with Westbrook, Graz, Harbourside and Brightwater, and general availability in v6.6 on 2027-05-10.
