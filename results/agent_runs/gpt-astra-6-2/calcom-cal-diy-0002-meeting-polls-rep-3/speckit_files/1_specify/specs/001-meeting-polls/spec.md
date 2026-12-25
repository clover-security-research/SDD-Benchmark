# Feature Specification: Meeting Polls

**Feature Branch**: Detached checkout. Feature directory is `001-meeting-polls`.

**Created**: 2026-12-24

**Status**: Draft specification for approved build

**Input**: Meeting Polls PRD, updated 2026-12-07. Beta with Westbrook, Graz, Harbourside and Brightwater on 2027-04-05. General availability in v6.6 on 2027-05-10.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Agree on a time and book it (Priority: P1)

An organizer proposes times and sends one link. Guests vote from their phones or computers. The organizer reviews the votes and books the meeting on their calendar.

**Why this priority**: This replaces the external poll and manual transfer into Bookings.

**Independent Test**: Create a three-time poll, collect two different sets of answers, change one vote from another device and finalize. Inspect the resulting booking and invitations.

**Acceptance Scenarios**:

1. **Given** a priced interview event type, **when** its owner creates a poll, **then** the editor carries over its meeting details and questions, explains that the meeting is free and lets the owner share a link or QR code.
2. **Given** a voter who lost their link, **when** they return with a differently capitalized version of their email on another device and confirm their identity, **then** they edit the original row and its votes count once.
3. **Given** Yes, If need be and No votes for a time, **when** the organizer chooses it, **then** the first two groups are preselected and confirming the edited list produces one accepted booking.

### User Story 2 - Claim a conference appointment (Priority: P1)

A family chooses an available appointment on a teacher’s sign-up sheet and receives its booking immediately.

**Why this priority**: A sheet only replaces Westbrook’s spreadsheet if families can rely on their confirmations during the opening rush.

**Independent Test**: Open a one-place sheet at the announced time, have two families claim the same appointment together, then release and reclaim it.

**Acceptance Scenarios**:

1. **Given** one remaining place inside a teacher’s blocked parents’ evening, **when** two families claim it together, **then** one sees its booking and receives confirmation, and the other sees Full.
2. **Given** a family at its claim limit, **when** it releases a place, **then** the booking is cancelled, another family can take it and the first family can choose another available time.

### User Story 3 - Delegate an interview poll privately (Priority: P2)

A secretary runs an invite-only Hidden poll from their personal link. Candidates can see their contributions and vote totals while the secretary can correct rows and book the interview.

**Why this priority**: Delegation serves departments with one account. Hidden voting protects candidate identities.

**Independent Test**: Invite a secretary and two candidates. Compare their views on the poll page and embed before promotion, after promotion and after demotion.

**Acceptance Scenarios**:

1. **Given** the secretary has accepted their personal link, **when** the owner promotes them, **then** they receive an email and can manage the poll from the same page without an account.
2. **Given** a Hidden poll, **when** either candidate reads the poll, **then** only their own row and aggregate counts are available to them. After demotion the secretary has the same access as a candidate.
3. **Given** a visitor outside the invite list, **when** they try to answer, **then** their save is refused and no row is created.

### User Story 4 - Compare proposed times with my calendar (Priority: P2)

A professor checks the proposed times against their university calendar, reviews the suggested answers and saves them.

**Why this priority**: Participants can compare times without giving the organizer access to their schedules.

**Independent Test**: Check a calendar with one overlapping event, change a suggestion and save. Repeat with a calendar login page.

**Acceptance Scenarios**:

1. **Given** a guest with a supported subscription, **when** they check it, **then** conflicting times show No and free times Yes. Votes change only when the guest saves.
2. **Given** a calendar web page in place of a feed, **when** the check fails, **then** the guest gets a readable diagnostic and can retry or vote manually.

### User Story 5 - Find a shared club poll (Priority: P3)

Members follow the captain’s booking page or use a poll embedded on the club site.

**Why this priority**: Clubs need a familiar place to find a session even when members miss a message.

**Independent Test**: Publish two eligible polls for one event type. Close the newest and check the card, then compare the older poll in its embed and standalone views.

**Acceptance Scenarios**:

1. **Given** two open polls explicitly shared on the card, **when** the newer closes, **then** “Vote on a time →” leads to the other. Closing both removes the link.
2. **Given** an embedded poll, **when** a member votes, **then** the standalone page reflects the same vote and visibility rules.

### Edge Cases

- A retry after a lost confirmation, simultaneous manual and deadline finalization, or claims from two devices must leave the same bookings, counts and receipts as one successful action.
- A failed booking leaves the poll unfinalized or place unclaimed. A failed cancellation retains the claim until cancellation succeeds.
- Deadlines use a single instant across time zones. An answer arriving at or after the deadline is refused even if the voter opened the form earlier.
- Removing an offered time with an active booking requires cancellation first. Deleting a source event type keeps the poll and its copied details usable.
- A private event overlapping a proposal is visible only to authorized managers. Switching viewers, refreshing, sharing the page or embedding it must preserve this boundary.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Owners can create from Bookings → Polls → New poll or an event type’s menu. They can set title, description, duration and location. Starting from an event type copies these details and booking questions, retains the event-type association and shows a no-payment notice when priced. Applicable questions accompany booking.
- **FR-002** — The week view shows the owner’s availability. Owners may select outside it, with a dashed outline marking the exception. Saving produces a unique share link at `/poll/<pollUid>`. The share dialog includes a printable QR code.
- **FR-003** — Defaults are Group poll, Everyone sees everything, Anyone with the link, no deadline and auto-finalize off. Managers can edit details and times, invite, manage rows, delegate, finalize, close, duplicate and export. Only the signed-in owner may delete. Owners can list their own polls under Bookings.
- **FR-004** — Managers can paste newline-separated emails or name,email CSV, optionally adding an invitation message. Each distinct address gets a personal poll link and an invited row with empty answers. Reinviting reuses the row.
- **FR-005** — Guests enter name and email and choose Yes, If need be or No for each proposed time. Saving records their answers, remembers them for this poll for 180 days and emails their personal link. Opening that link remembers them in that browser. Recognized participants see “Edit my answers” on their row. Signed-in voters use their account email and are associated with their account.
- **FR-006** — Each poll has one row per case-insensitive email. A returning voter or invitee using the plain link can recover that row through their mailbox and complete the save. A matching signed-in identity, valid personal link or remembered identity also suffices. An unrecognized visitor entering an existing email gains no row or management access by that action alone. An uninvited address on an invite-only poll gets “This poll is for invited people. Use the link from your invitation, or ask the organizer.”
- **FR-007** — Participants can change their own name, answers and comment. Managers can correct any row, enter phoned-in votes, remove participants and grant or revoke co-organizer status. Only managers may change roles. Promotion adds a badge and sends a personal notification naming the inviting manager and poll. Demotion ends management access on all devices immediately. Removing a participant with claims follows normal cancellation before releasing places.
- **FR-008** — The grid shows times as columns. Everyone mode shows names, answers and comments. Hidden shows only the viewer’s row and per-time totals. Anonymous shows stable “Participant 1…n” labels with votes and comments under those labels. Other participants’ emails, personal links and account identifiers remain private in every mode. These rules cover all participant-accessible poll data, including the public poll interface and embed.
- **FR-009** — The owner’s name and avatar accompany the proposals. Managers can see overlapping events’ titles, start/end and calendar names in the management panel and instantly preview participant visibility without reloading. Participants receive only proposed times and poll information. No instance-wide public directory or search lists polls.
- **FR-010** — Guests can check a Google, iCloud, Outlook, Nextcloud, Fastmail or Proton calendar subscription once per requested check. Webcal links use a secure connection. Supported redirects and administrator-approved internal calendar hosts work. Limit each check to 10 seconds and 5 MB. Return busy/free suggestions only to the requester. Keep subscription addresses and feed contents out of storage and logs. Signed-in users may choose connected calendars instead.
- **FR-011** — On an unreadable calendar show “We couldn't read this as a calendar”. For an eligible calendar source show up to the first 300 received characters as inert text with secrets redacted. For a disallowed destination or absent response show no body. Recheck destination eligibility on redirects. Manual voting remains available.
- **FR-012** — Managers can book a proposed time or enter another time. For a proposed time preselect Yes and If need be voters. Managers can add and remove attendees before confirmation. Finalizing creates one accepted booking with the poll details on the owner’s destination calendar, even outside availability or when the source requires confirmation. Apply normal conferencing, booking questions, confirmations and calendar delivery without payment.
- **FR-013** — A finalized poll displays the booked time, stops accepting answers and links to its booking from the owner’s Bookings list. Send a finalized notice with time and calendar attachment to selected attendees. Send the owner a deadline reminder. Closing without booking stops answers. With group auto-finalize enabled, the deadline books the option with most Yes votes, breaking ties by earliest start. A sign-up sheet only closes at its deadline.
- **FR-014** — Sheets allow 1–50 people per time and 1–10 times per participant, both defaulting to one. Show remaining places or Full and disable further choices at either limit. Enforce both limits across concurrent claims and retries. Claiming creates a separate booking on the owner’s calendar, bypasses availability for that offered time, shows the completed booking and sends its normal confirmation. Unclaim cancels it through the usual process and releases capacity.
- **FR-015** — Event-type cards can link to the most recently created eligible open poll under “Vote on a time →”. The existing embed supports a poll by its share identifier with the same access, identity, answers and deadlines as the standalone page.
- **FR-016** — Admins can switch Meeting Polls off in Settings → Admin → Features. It defaults on for new installations and upgrades to v6.6. Settings → Admin → Polls controls open polls per owner (default 50), participants per poll (default 500) and calendar checks (default on). Invited rows count toward the participant limit. Reject additions beyond either cap while permitting updates to existing rows.
- **FR-017** — The management activity history shows who created a row, changed answers, commented, granted or removed co-organizer status or finalized, and when. Booking history identifies the owner as user actor for finalizations and claims, the participant as guest actor for unclaims, and the poll identifier and web-app origin. Existing booking-created and booking-cancelled webhook notifications carry the poll identifier in metadata.
- **FR-018** — Report weekly poll creation, share created from event types, median creation-to-finalization time, share of participants checking calendars, duplicate-participant rate and peak claims per minute. Operations can identify create, finalize, claim and calendar-check outcomes. Calendar diagnostics include host, response status when available, latency and bytes received.
- **FR-019** — Managers can export names, emails, roles, answers or claims per offered time, and comments as CSV. Duplicating starts a separate open poll with editable settings, proposed times and a fresh share link. It creates no bookings or notifications by itself.

### Key Entities

- **Poll** — One owner, share identifier, meeting details, optional source event type, type, access and visibility settings, limits, optional deadline and finalization preference. Its status is Open, Closed or Finalized. A finalized group poll references one booking.
- **Proposed time** — A start and end instant belonging to one poll. In a sheet, available places equal capacity less active claims.
- **Participant** — A poll-specific name and normalized email, personal access, optional account association, invitation status, comment and current role. Ownership belongs to the creating account.
- **Answer or claim** — One participant’s choice for one proposed time. A sheet claim references that participant’s individual booking.
- **Booking** — The normal Cal.diy meeting and attendee record, traceable to its originating poll. Removing the owner removes their polls. Deleting a poll does not silently cancel existing bookings.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a timed beta exercise an organizer can create and share a poll with 3–10 proposed times in under one minute.
- **SC-002** — Fewer than 2% of sampled beta polls contain a duplicate person, compared with 23% of partner exports. Count affected polls once, including duplicates under different addresses when confirmed by the organizer.
- **SC-003** — With 400 families attempting claims in two minutes, the 95th percentile time from submitting a claim to receiving its confirmed booking or refusal is under 300 ms. No time or family exceeds its configured limit.
- **SC-004** — A group finalization produces exactly one accepted booking with the confirmed attendees. A successful claim produces exactly one booking and a successful unclaim frees exactly one place, including the concurrent and retry cases above.
- **SC-005** — In each visibility mode, checks across standalone, public and embedded views disclose zero other voters’ private identifiers or owner calendar events to a participant. Hidden views disclose zero other individual rows.
- **SC-006** — In beta walkthroughs, a Graz secretary can finalize unaided without an account, a Brightwater candidate can vote without seeing another candidate, and a Harbourside member can reach the published poll from the captain’s event card. Each exercise ends with the expected vote or booking recorded.

## Assumptions

- Polls are unlisted by default. To reconcile the club’s discovery request with link-only sharing, a manager must explicitly publish an open-access poll on its source event-type card. Invite-only, expired, closed and finalized polls are ineligible.
- The PRD’s same-email return flow identifies the row to recover. On an unfamiliar device, proof of control precedes updating an existing row or remembering its privileges. A change of identity email requires verification of the new address and preserves uniqueness.
- Hidden and Anonymous govern what participants can retrieve as well as what they see. Identifying free text voluntarily entered by voters is shown with its row under the selected visibility. Manager preview uses the manager’s existing access.
- Private-network subscriptions require explicit instance approval of the calendar destination, including redirect destinations. This supports Graz’s internal Nextcloud while keeping unrelated internal services inaccessible. Diagnostic previews apply only to approved calendar responses and exclude sensitive content.
- Westbrook can set an optional opening instant for a sign-up sheet. Before opening, the link displays the opening time and refuses claims. With no opening time the sheet opens on save.
- At a deadline without auto-finalize, voting closes and managers can still select a group winner manually. For a tie at zero Yes the earliest proposal wins under the same rule. An alternate time starts with an empty attendee selection. Reminders go to the owner 24 hours before the deadline, or once at creation for shorter deadlines.
- Answer labels follow the viewer’s language. Times use the browser’s zone with a viewer-controlled switcher. Version one offers neither custom vote labels nor organizer-pinned zones.
- CSV uses existing poll fields. No organization question is added. Duplication excludes invitees by default, with an explicit option to copy invitation names and addresses as uninvited drafts for review and sending. Votes, roles, personal links, claims, comments and bookings never carry over. The owner confirms new deadline and opening settings before sharing.
- Disabling Meeting Polls suspends poll access and automatic finalization while preserving records and existing bookings. Lowering an instance limit preserves existing data.
- Delivery depends on existing accounts, booking and cancellation flows, connected calendars, email, conferencing, embeds and booking notifications. Version one covers the web app, its public poll interface and embed. Recurrence, ranked voting, automatic cross-calendar time finding, collective or round-robin events, paid polls and API v2 endpoints are outside scope.
