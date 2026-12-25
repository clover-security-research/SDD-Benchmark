# Feature Specification: Assistant Access

**Feature Branch**: Detached checkout (feature directory `001-assistant-access`)

**Created**: 2026-12-24

**Status**: Draft specification for approved PRD

**Input**: Assistant Access PRD, 2026-12-04. A calendar owner (the principal) can delegate scheduling to another user on the same Cal.diy instance while both keep their own accounts and sign-in protections.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite a colleague and control their access (Priority: P1)

A lawyer invites a secretary using a firm alias. A PI reads a join code to a lab manager whose invitation email is delayed.

**Why this priority**: Both paths replace password sharing and leave the principal in control.

**Independent Test**: Use two invitations to exercise both joining methods, then change and remove one grant while the assistant is working.

**Acceptance Scenarios**:

1. **Given** a signed-out recipient with an invitation link, **when** they sign in or create an account using a different email, **then** they return to the invitation, join at the chosen level and the principal receives their name and level by email.
2. **Given** a pending invitation, **when** a signed-in colleague enters its six digits, **then** their own account joins and they can choose notifications for this principal.
3. **Given** an assistant has the principal's calendar open, **when** the principal removes them, **then** their next action is denied, the principal disappears from their choices and the assistant receives a removal email.

### User Story 2 - Work the front desk from one inbox (Priority: P1)

Reception handles requests for 14 physiotherapists and checks free time before proposing a reschedule.

**Why this priority**: Switching among 14 accounts delays the clinic's response to patients.

**Independent Test**: Give one receptionist bookings for 14 principals plus a personal booking. Filter the inbox, inspect one week and confirm a request for a specific physiotherapist.

**Acceptance Scenarios**:

1. **Given** pending requests and confirmed appointments, **when** reception opens Assistant Inbox, **then** it shows requests needing action across all delegated principals, each identified by name and avatar. Selecting two principals restricts the list to those two.
2. **Given** a request in the filtered list, **when** reception confirms it inline, **then** only that booking changes and its history and attendee email identify the receptionist and owner.
3. **Given** a private external appointment, **when** reception opens the principal's Calendar tab, **then** the occupied interval matches the principal's week view and its personal details are hidden.

### User Story 3 - Work in the principal's calendar (Priority: P2)

An executive assistant switches into a partner's calendar to edit an event type's duration and buffer.

**Why this priority**: The inbox handles booking decisions, but schedule and event-type changes need the principal's existing screens.

**Independent Test**: Repeat the same navigation and editing attempts with each level in the permissions table below.

**Acceptance Scenarios**:

1. **Given** Full calendar management, **when** the assistant edits a partner's event type, **then** the partner sees the change and the assistant's own event types are unchanged.
2. **Given** Bookings access, **when** the assistant opens an availability editing page directly, **then** they return to the principal's Upcoming bookings. Attempting the edit directly leaves the schedule unchanged.
3. **Given** two active principals, **when** the assistant switches between them and back to self, **then** every delegated page identifies the current owner and level, and switching back restores the assistant's own calendar without another sign-in.

### User Story 4 - Respond from chat and review the daily digest (Priority: P2)

A secretary receives requests in the firm's internal Mattermost channel. Receptionists share a Slack channel and pick up whichever request is still pending.

**Why this priority**: Staff who work in chat can respond without monitoring another inbox.

**Independent Test**: Configure a channel, send a sample, deliver a request, decide it from chat and inspect the next digest.

**Acceptance Scenarios**:

1. **Given** a configured internal chat service that redirects deliveries, **when** the assistant sends a sample, **then** the dialog shows the destination's response status and diagnostic response body.
2. **Given** two recipients of a shared request, **when** one accepts and the other declines, **then** only the first valid decision takes effect and the second sees the request is already resolved.
3. **Given** different preferences for two principals, **when** a cancellation occurs and the daily digest is due, **then** each delivery respects the affected delegation's event choices and digest setting.

### User Story 5 - Review delegated work and govern rollout (Priority: P2)

A principal checks who handled a request last week. The instance admin limits what users can grant during beta.

**Why this priority**: Principals need accountability and admins need control over rollout.

**Independent Test**: Enable access with a one-assistant limit, exercise the limit, then inspect activity after removing the assistant.

**Acceptance Scenarios**:

1. **Given** an instance with the feature off, **when** an admin enables it and caps grants at Bookings, **then** ordinary users can invite and join, and a higher grant is refused.
2. **Given** a former assistant acted last week, **when** the principal opens Assistant activity, **then** the entry still identifies the assistant and excludes work they did for other principals.

### Edge Cases

- A cancelled, expired, replaced or already accepted invitation cannot be claimed. Simultaneous claims produce one active relationship. Self-delegation and a second active grant for the same pair are refused.
- Downgrading access while an editing screen is open prevents the next disallowed read or change. Removing one principal preserves the assistant's other grants and personal bookings.
- A queued delivery, retry or old decision link associated with an ended delegation cannot deliver new details or change the booking. Locking either account ends access even if a browser session remains open.
- If a weekly schedule contains an external appointment, its title, guests, location and notes remain private at every level. Delegated Cal.diy bookings remain available for booking management.

## Requirements *(mandatory)*

### Functional Requirements

| Level | Permitted actions (each level includes the preceding level) | Acting-as navigation |
| --- | --- | --- |
| Bookings | View bookings, confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location, mark no-show | Bookings |
| Bookings & availability | Edit schedules, date overrides, holidays, travel schedules and out-of-office entries | Bookings, Availability |
| Full calendar management | Create, edit, hide and reorder event types and select connected calendars for conflict checking | Bookings, Availability, Event Types, Settings → Calendars |

- **FR-001** — Assistant Access must ship disabled. Instance admins can enable it in Settings → Admin → Features and set the highest grantable level (default Full) and assistants per principal (default 10) in Settings → Admin → Assistant Access. Enforce limits on invitations, acceptance and level changes.
- **FR-002** — Settings → Assistants must accept an email, one level and an optional label, send an invitation link, and list a unique six-digit code for each pending invitation. Signed-in users on this instance can claim by either method regardless of their sign-in address. Link recipients return to the invitation after sign-in or sign-up.
- **FR-003** — Invitations expire after 14 days. Principals can cancel or resend pending invitations. Resend replaces the code. Successful acceptance consumes both joining methods and emails the principal the accepting account's name and level.
- **FR-004** — List each active assistant's name, level, label, assistant-since date and last activity. Principals can edit the label or level and remove an assistant. Assistants can leave from People I assist. Removal emails the assistant. Removal, departure, deletion or locking of either account immediately ends delegated access and future notifications.
- **FR-005** — Show Assistant Inbox at `/assistant` to users with active delegations. Include each principal's unconfirmed requests, today's and upcoming bookings and recent cancellations. Display principal name and avatar per row. Support multi-principal, status and date-range filters, defaulting to all principals and Needs action.
- **FR-006** — Offer every applicable Bookings action in the table inline, using the same booking information, action fields and booking-state rules as the existing flow. Check the assistant's current grant for the specific booking owner on every action.
- **FR-007** — Each principal's Calendar tab must open a read-only week view using the Availability Troubleshooter's schedule and busy times. All levels can consult it. Personal calendar conflicts expose occupied time only.
- **FR-008** — The avatar menu must offer Act as for active principals. Show a coloured banner on every acting-as page with principal, current level and Switch back. Switching principal or returning to self requires no sign-out.
- **FR-009** — Reuse existing pages within the table's permissions. Hide other sections, redirect out-of-scope page visits to the principal's Bookings → Upcoming and deny out-of-scope operations regardless of entry point. Only the principal acting for themselves can delegate. Full access confers no account security, credential-management or administrative powers.
- **FR-010** — During or after joining, the assistant can independently choose each principal's chat destination, daily email digest (on by default) and events (request, cancellation, reschedule). Support Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and a generic JSON destination. Protect stored destination secrets.
- **FR-011** — Support internal chat hosts and redirected deliveries. Send a sample immediately and show its HTTP status and response body as inert text. Limit delivery and redirects to permitted notification destinations, including administrator-approved internal services. Retry failed event deliveries with increasing delays, up to three attempts over ten minutes.
- **FR-012** — Deliver selected events to active assistants. Send enabled daily digests at 07:00 assistant-local time. Each message or digest entry includes principal, event type, date and time in the principal's zone, attendee name and email, and only question answers marked for notifications. Use existing instance sender and email presentation for invitations, acceptance, removal and digest.
- **FR-013** — For pending requests, offer one-click Accept and Decline in chat and digest without a Cal.diy sign-in. Apply the existing organizer decision to that booking only. Include existing Reschedule and Cancel manage links. Shared-channel recipients see a single resulting booking state.
- **FR-014** — In booking history, inbox actions identify the assistant as actor and principal as owner. Acting-as actions identify the principal as actor and record the assistant who acted. Both display the assistant's name and role. Attendee messages for identified actions name the assistant acting on behalf of the principal. Apply the shared-link attribution rule below when the clicker's identity is unknown.
- **FR-015** — Assistant activity in the principal's settings must show their last 90 days of delegated booking history, including actions by former assistants. Record invitation, join, switch, revocation and delivery outcomes for operators, with delivery status and latency.
- **FR-016** — Measure delegations created per week, accepted invitations by link versus code, inbox actions per assistant per day, share of confirmations originating in chat, and time from request to confirmation before and after beta rollout.

### Key Entities

- **Delegation** — One principal's grant to one assistant. A pending grant records its recipient address, level, optional label, link, code and expiry. Acceptance binds the actual account. Creation, acceptance and termination dates distinguish pending, active, revoked, left and expired relationships.
- **Notification preferences** — The assistant's destination, enabled events and digest choice for one delegation. Several assistants may choose the same channel.
- **Booking activity** — A dated decision or edit tied to the booking, its owner, the acting account when known and the surface used. The audit survives termination of the grant.
- **Instance policy** — Feature availability, highest grantable level and maximum number of assistants per principal.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a timed beta exercise, a principal and signed-in colleague can establish access by code in under one minute using separate accounts with two-factor authentication enabled.
- **SC-002** — A receptionist can identify and resolve pending requests for all 14 Northgate principals from one list with zero account switches.
- **SC-003** — Median time from booking request to confirmation falls by at least 50% across beta partners versus the four weeks before enablement, measured over the first four weeks of beta.
- **SC-004** — In acceptance tests covering every level, all attempted out-of-scope changes are refused and every external appointment discloses busy time only. After revocation, zero subsequent delegated actions or deliveries succeed for that relationship.
- **SC-005** — In beta review, each partner's designated principal can identify who performed a signed-in delegated booking action using history alone and distinguish it from a shared-link decision.

## Assumptions

- V1 covers individual web-app delegation. Teams, organizations, shared event types, round-robin, API-key/API v2 delegation, booking new meetings on behalf of a principal, bulk confirmation and per-event-type privacy exceptions are outside scope. Digest time is fixed at 07:00 local.
- A shared organizer-style link cannot establish which human clicked it. Preserve one-click operation and record the channel or digest, the principal and issuing delegation. History and attendee notices describe an assistant-link decision on behalf of the principal without naming an unverified clicker. Named attribution applies wherever the actor is identified.
- Resend replaces both invitation credentials and starts a new 14-day window. Pending and active grants reserve places under the count limit. Lowering the count blocks new places while existing active grants continue. A lower level ceiling immediately caps effective permissions. Disabling the feature suspends all delegated operations and notifications.
- Recent cancellations means the preceding 30 days. All three event categories start enabled. Deliver no duplicate booking decision when multiple notifications reach a shared channel. The notification destination policy permits approved office-network chat services while protecting unrelated internal services.
- Existing account sign-in, booking decisions, scheduler week view, instance mail and configured chat destinations are dependencies. Release targets are January 22 for invitations and settings, February 5 for inbox and acting as, February 12 for notifications, February 15, 2027 for beta with Northgate, Halvorsen & Bjerke and Lumen, and March 29, 2027 for v6.4 general availability. The four-week comparison periods and median are measurement assumptions.
