# Feature Specification: Assistant Access

**Feature Branch**: Detached checkout (feature directory `001-assistant-access`)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Assistant Access PRD dated 2026-12-04. Let people delegate calendar management without sharing passwords or changing two-factor authentication.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite and join (Priority: P1)

A principal invites a secretary by email or reads a code over the phone when mail is delayed.

**Why this priority**: Both routes replace shared logins.

**Independent Test**: Invite two users and complete one invitation by each route.

**Acceptance Scenarios**:

1. **Given** a pending Bookings invitation sent to an alias, **when** a signed-out recipient follows the link and signs up with another address on this instance, **then** they return to the invitation, join under their own account and the principal receives their name and level.
2. **Given** a resent invitation, **when** a signed-in assistant enters the replacement code, **then** only that invitation activates and neither the old code nor another use of the link grants access.

### User Story 2 - Work across calendars (Priority: P1)

A receptionist handles requests for 14 practitioners from one list and checks free time before moving a booking.

**Why this priority**: Switching accounts for each decision defeats the front desk workflow.

**Independent Test**: Give one receptionist 14 active grants and include bookings from an unrelated practitioner.

**Acceptance Scenarios**:

1. **Given** pending requests across those calendars, **when** the receptionist opens the inbox, **then** only the 14 principals' requests appear and confirming one updates only its booking without switching accounts.
2. **Given** two selected principals and a date range, **when** the receptionist filters by status and opens one principal's Calendar, **then** matching rows identify their owners and the week shows private conflicts only as busy intervals.

### User Story 3 - Control access and review activity (Priority: P1)

A principal reviews who changed a booking, reduces access and removes a departing assistant.

**Why this priority**: Principals need immediate control and lasting accountability.

**Independent Test**: Change a booking, downgrade the assistant during an open editing session, then remove them.

**Acceptance Scenarios**:

1. **Given** an open event editor, **when** Full access drops to Bookings, **then** saving fails without changes and reopening the page leads to Upcoming.
2. **Given** a removed assistant, **when** they revisit an open inbox or use an earlier notification, **then** no further delegated access succeeds and past actions remain visible to the principal within the activity window.

### User Story 4 - Act as a principal (Priority: P2)

An assistant uses familiar scheduling screens to manage a principal's calendar.

**Why this priority**: Schedule and event changes extend everyday booking work.

**Independent Test**: Use one account with a different grant at each level.

**Acceptance Scenarios**:

1. **Given** Bookings & availability, **when** the assistant edits a date override, **then** only that principal's availability changes and event editing remains unavailable.
2. **Given** Full calendar management, **when** the assistant changes an event duration and buffer then switches back, **then** the principal's event reflects both changes and the assistant sees their own unchanged account.

### User Story 5 - Respond from chat and email (Priority: P2)

A secretary receives requests in office chat and reviews a morning digest.

**Why this priority**: Timely decisions depend on reaching staff where they work.

**Independent Test**: Configure internal Mattermost for one principal and digest only for another.

**Acceptance Scenarios**:

1. **Given** a configured channel, **when** a sample follows an approved redirect, **then** the assistant sees the destination's status and response text.
2. **Given** a pending request in shared chat, **when** someone accepts without signing in and another person declines later, **then** the first decision stands and the second person sees that the request was handled.
3. **Given** different time zones, **when** the digest arrives at 07:00 assistant local time, **then** each enabled principal's entries show that principal's local time and zone.

### User Story 6 - Govern the instance (Priority: P1)

An administrator enables delegation and bounds how much access users can grant.

**Why this priority**: Each self-hosted instance controls rollout.

**Independent Test**: Start with defaults, enable the feature and set a limit of one Bookings assistant.

**Acceptance Scenarios**:

1. **Given** a new instance, **when** an ordinary user visits delegation settings, **then** delegation is unavailable until an administrator enables it.
2. **Given** the configured limit, **when** a principal with one assistant tries to add another or grant Full access, **then** both attempts fail with the applicable limit explained.

### Edge Cases

- Simultaneous link and code redemption can produce only one winner. Reject self-delegation, duplicate active pairs and attempts beyond capacity without changing existing grants.
- Invalid, cancelled, expired or consumed invitations grant nothing. Limit repeated failed code attempts and disclose no principal details on failure.
- If two assistants act concurrently, reject stale decisions without duplicate emails or history. An empty filter result offers a reset. Losing the last grant removes inbox navigation.
- If delivery fails, booking changes stand. Stop retries after the delivery window or earlier if permission or preferences change.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Assistant Access must default off in Settings → Admin → Features. Enabling it makes invitations and joining available instance-wide. Only administrators may change the switch or set the maximum level (default Full calendar management) and assistants per principal (default 10) in Settings → Admin → Assistant Access.
- **FR-002**: Settings → Assistants must let principals enter email, level and optional label, send a unique invitation link and display a six-digit code unique among pending invitations. Pending invitations expire 14 days after creation. Principals can cancel or resend with a replacement code.
- **FR-003**: Any signed-in user on the same instance other than the principal may redeem a valid link or use Join with a code regardless of email match. Preserve the destination through sign-in or registration. Activate once, enforce current limits and email the principal the accepting identity and level.
- **FR-004**: List pending invitations with codes and active assistants with level, label, start date and last activity. Principals may edit labels and levels or remove assistants. Email removed assistants. Assistants may leave from People I assist in their own settings.
- **FR-005**: Removal, departure, locking or deleting either account must immediately end the grant across open sessions, inbox, principal selection, delegated links, queued deliveries and digests. Recheck current rights before every delegated read, change and delivery. Never transfer a stale action to another account.
- **FR-006**: Enforce the following cumulative permissions for each principal across all entry points. Deny every unlisted delegated capability, including account security changes and further delegation.

| Level | Permitted work | Visible sections while acting |
|-------|----------------|-------------------------------|
| Bookings | View bookings, confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location and mark no-shows | Bookings |
| Bookings & availability | Also edit schedules, date overrides, holidays, travel schedules and out-of-office entries | Bookings, Availability |
| Full calendar management | Also create, edit, hide and reorder event types and choose connected calendars for conflict checks | Bookings, Availability, Event Types, Settings → Calendars |

- **FR-007**: Show Assistant Inbox at `/assistant` only to assistants with active grants. Default to all principals and Needs action. Include unconfirmed requests, today's and upcoming bookings and recent cancellations, with owner name and avatar. Combine multi-select principal, status and date range filters.
- **FR-008**: Offer all applicable Bookings actions inline under the assistant's identity, using normal booking rules and inputs. Verify the booking belongs to an active principal. Keep personal bookings separate.
- **FR-009**: Every inbox principal must have a Calendar tab opening the Availability → Troubleshooter week view even at Bookings level. Show free and busy times. Never reveal personal calendar event titles, attendees, locations, notes or other event details through any delegated surface.
- **FR-010**: The avatar menu must offer Act as for active principals only. Reuse existing pages and show a coloured banner on every acting page with principal, current level and Switch back. Allow switching principals or returning to self without signing out. Hide Settings → Assistants and all excluded sections. Redirect excluded page visits to that principal's Bookings → Upcoming.
- **FR-011**: During joining or later, assistants may independently choose each principal's chat destination, daily digest (on by default) and alerts for new requests, cancellations and reschedules. Send one notification per eligible assistant per selected event, including when destinations coincide. Send a daily digest at 07:00 in the assistant's time zone using the instance sender and existing email style for all feature mail.
- **FR-012**: Support Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON delivery. Support approved internal hosts and addresses and follow approved redirects, checking each destination including samples. Protect stored destination secrets. Send a sample immediately and show the assistant the returned status and response body as safe text with secrets masked. Allow three total attempts over ten minutes with increasing delays for transient delivery failures.
- **FR-013**: Each message and digest entry must show principal, event type, date and time in the principal's zone, attendee name and email, and only answers marked for notifications. Include existing Reschedule and Cancel management links. Pending requests must offer one-click Accept and Decline without sign-in with the same booking outcome as the organizer's decision. Limit each decision link to its request, action and active grant.
- **FR-014**: Booking history must retain the principal as owner, record the assistant as actor for inbox work and the principal with the acting assistant identified for acting mode. Display the assistant's name and role in both cases. Attendee mail must credit the action by name on behalf of the principal. Distinguish shared-link decisions as described below.
- **FR-015**: Assistant activity in the principal's settings must show the last 90 days of their delegated booking history, including former assistants and both modes, excluding personal actions.
- **FR-016**: Report weekly delegations created, link versus code acceptance shares, daily inbox actions per assistant, chat's share of confirmed requests and time to confirmation before and after rollout. Record invitation, joining, switching, revocation and delivery outcomes, including delivery status and elapsed time, without invitation codes, private links or message contents.

### Key Entities

- **Invitation** — Principal, delivery address, proposed level, optional label, link, code, creation and expiry times. Acceptance binds the actual account. Cancellation and expiry close pending invitations.
- **Delegation** — One active principal–assistant pair with level, label, acceptance and end dates, last activity and notification choices. Removal and departure retain distinct outcomes.
- **Booking and activity** — An organizer's booking and its dated changes, identifying the responsible account, represented principal and decision channel.
- **Instance policy** — Feature availability, maximum grant level and assistant capacity per principal.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of pilot principals send an invitation in under one minute without sharing credentials or changing two-factor authentication.
- **SC-002**: A receptionist can resolve one request for each of 14 principals in one inbox session with zero account switches and no unrelated bookings displayed.
- **SC-003**: Beta partners reduce median request-to-confirmation time by at least 50% across the first four complete beta weeks compared with the preceding four weeks.
- **SC-004**: Across all three levels, every tested out-of-scope or post-revocation action is denied immediately and no private busy-block details are disclosed.
- **SC-005**: In a pilot review, principals can correctly identify the responsible assistant and represented calendar for every sampled signed-in change and distinguish every shared-link decision.
- **SC-006**: At least 9 of 10 pilot assistants complete a join and first booking decision without help, with both joining routes represented.

## Assumptions

- V1 covers individual web accounts only. Exclude Teams as an account model, organizations, shared event types, round-robin, programmatic delegation, creating bookings for principals, bulk confirmation, configurable digest times and event-type exclusions. All principal bookings are in scope. Personal calendar conflicts remain private.
- A no-sign-in shared link proves which assistant received it but cannot establish who clicked. History and mail identify the assistant whose link was used, the principal and the channel, using wording such as “Confirmed through Maria Costa’s chat link on behalf of Dr. Erik Lund.” Individual attribution is limited to signed-in actions.
- Resending invalidates both earlier credentials without extending expiry. Pending invitations reserve capacity. Lowering the level ceiling immediately caps existing rights. Lowering capacity blocks additions until below the limit and preserves active grants. Disabling suspends all delegated use and delivery. Unlocking never restores ended grants.
- Recent cancellations cover the preceding seven days. All three event categories start enabled. Digests summarize selected events since the previous digest or activation and omit empty summaries. Chat is opt-in. Administrators designate trusted internal chat destinations. Samples use fictional data.
- Delivery depends on existing accounts, booking and availability screens, booking history, instance mail and reachable chat services. Beta targets Northgate, Halvorsen & Bjerke and Lumen on 2027-02-15, with general availability in v6.4 on 2027-03-29. Pilot completion thresholds and comparison windows are proposed measurement conventions.
