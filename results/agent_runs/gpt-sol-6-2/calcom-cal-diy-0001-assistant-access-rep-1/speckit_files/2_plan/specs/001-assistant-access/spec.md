# Feature Specification: Assistant Access

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Assistant Access PRD dated 2026-12-04.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant and end access (Priority: P1)

A principal invites an assistant who uses their own Cal.diy account, then manages the relationship from Settings → Assistants.

**Why this priority**: Delegation replaces shared passwords and preserves each user's sign-in protections.

**Independent Test**: Invite two users in separate trials, one by email and one by phone, then remove one and have the other leave.

**Acceptance Scenarios**

1. **Given** Assistant Access is enabled, **when** the named recipient signs in and accepts a valid email invitation, **then** the delegation becomes active at the selected level and the principal receives the assistant's name and level by email.
2. **Given** an assistant uses a different address, **when** they enter a valid phone code while signed in, **then** the principal can review the claiming account and approve it before access starts.
3. **Given** an assistant has an open inbox, an acting-as session and a queued notification, **when** the principal removes them, **then** the next protected interaction is denied, the principal disappears on refresh, queued delivery is suppressed and the assistant receives a removal email.

---

### User Story 2 - Work across calendars (Priority: P1)

A front-desk assistant handles requests for several principals from the Assistant Inbox and checks availability before rescheduling.

**Why this priority**: One queue reduces the time spent finding and confirming requests.

**Independent Test**: With two active principals and one unrelated calendar, filter the inbox, open the week view and perform each booking action on eligible bookings.

**Acceptance Scenarios**

1. **Given** active delegations, **when** the assistant opens the inbox, **then** it starts on Needs action for all principals, identifies each principal by name and avatar and offers principal, status and date-range filters.
2. **Given** an eligible request, **when** the assistant confirms it inline, **then** it leaves Needs action and history and attendee email identify the assistant and principal.
3. **Given** a Bookings-level assistant opens Calendar, **when** they view a week with private conflicts, **then** they see the same free/busy picture as the principal with private entries shown only as busy intervals.

---

### User Story 3 - Manage a principal's calendar (Priority: P2)

An assistant switches into a principal's calendar to use the existing screens for the operations the principal delegated.

**Why this priority**: Availability and event-type changes require the controls already available in the calendar screens.

**Independent Test**: Switch among principals at different levels, open allowed and restricted pages directly, attempt restricted actions, then switch back.

**Acceptance Scenarios**

1. **Given** Full calendar management, **when** the assistant switches into the principal and edits an event type, **then** the existing editor updates that principal's event type and the banner displays the principal, level and Switch back.
2. **Given** Bookings access, **when** the assistant opens an Availability editing page directly, **then** it redirects to Bookings → Upcoming and a submission from a previously open editor is denied.
3. **Given** an active acting-as session, **when** the principal reduces the level, **then** the next protected operation uses the reduced level and the refreshed sidebar reflects it.

---

### User Story 4 - Receive and handle chat notifications (Priority: P2)

An assistant receives booking updates in an approved team channel and handles pending requests from links in chat or the daily digest.

**Why this priority**: Shared reception and legal teams coordinate in chat, including on internally hosted services.

**Independent Test**: Configure a permitted internal channel, send a sample, trigger a booking request and follow its decision link as an authorized assistant and as a user without access.

**Acceptance Scenarios**

1. **Given** a permitted destination, **when** the assistant sends a sample, **then** the setup dialog shows its delivery status and a sanitized diagnostic if delivery fails.
2. **Given** a new request in a shared channel, **when** a signed-in assistant with current access confirms it, **then** the decision is attributed to that assistant. A channel member without access cannot change the booking.
3. **Given** cancellation and reschedule events, **when** chat and digest preferences differ across principals, **then** each delivery respects the relevant preferences and the digest arrives at 07:00 assistant local time.

---

### User Story 5 - Set limits and review activity (Priority: P3)

An instance admin controls rollout and delegation limits. A principal reviews what assistants did on their calendar.

**Why this priority**: Instance operators need rollout controls and principals need accountability.

**Independent Test**: Toggle the feature, configure lower limits and review a principal's activity after inbox and acting-as actions.

**Acceptance Scenarios**

1. **Given** the feature starts disabled, **when** the admin enables it and sets limits, **then** eligible users can invite and join within those limits and attempts to exceed them are rejected.
2. **Given** an assistant acted from both inbox and acting-as mode, **when** the principal opens Assistant activity after removing the assistant, **then** both entries remain labeled with the assistant for the 90-day window.

### Edge Cases

- An expired, canceled, consumed or superseded invitation cannot be redeemed. Resending replaces both credentials and starts a fresh 14-day period.
- Concurrent claims of the same invitation produce at most one active delegation. Self-delegation and duplicate active relationships are rejected.
- When two assistants act on a stale request, only an eligible state transition succeeds. The other assistant sees the current state without a duplicate notification or history entry.
- Account deletion or locking ends the relationship. Unlocking requires a fresh grant.
- Disabling the feature suppresses access and delivery while disabled. Already committed booking actions retain their history.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Admins MUST be able to enable Assistant Access instance-wide, with the feature off by default, and configure the maximum level and assistant count per principal. Defaults are Full calendar management and 10 assistants.
- **FR-002** — A principal MUST be able to invite by email in Settings → Assistants with a level and optional label. Each pending invitation MUST have a 14-day expiry, an email link and a six-digit code shown to the principal, plus resend and cancel controls.
- **FR-003** — Invitees MUST sign in or sign up on the same instance and return to the invitation. Link acceptance MUST use a verified account matching the invited address. An assistant may claim a code or request acceptance with a different account, subject to explicit principal approval of that account before activation. Claims MUST be rate limited and each valid invitation MUST activate at most one relationship. The principal MUST receive an activation email identifying the assistant and level.
- **FR-004** — Settings → Assistants MUST list pending invitations and active assistants with level, label, assistant-since date and last activity. Principals MUST be able to edit labels and levels or remove assistants. Assistants MUST be able to leave from People I assist.
- **FR-005** — All delegated access MUST be limited to the currently authorized principal, level and operation, including direct navigation and action submissions. Removal, leaving, locking or deleting either account MUST end access immediately, suppress subsequent deliveries and remove the relationship from the inbox and switcher. Removal MUST send an email to the assistant.
- **FR-006** — Bookings MUST permit viewing bookings, confirming and declining with a reason, rescheduling, requesting reschedule, canceling, adding guests, changing location and marking no-shows. Bookings & availability MUST additionally permit editing schedules, date overrides, holidays, travel schedules and out-of-office entries. Full calendar management MUST additionally permit creating, editing, hiding and reordering event types and choosing which connected calendars are checked for conflicts.
- **FR-007** — Users with active delegations MUST have an Assistant Inbox showing unconfirmed requests, today's and upcoming bookings and recent cancellations across their principals. Rows MUST show the principal's name and avatar and offer eligible FR-006 booking actions inline. Filters MUST support multiple principals, booking status and date range. Defaults MUST be all principals and Needs action.
- **FR-008** — The inbox MUST provide a read-only Calendar tab per principal using the Availability Troubleshooter week view. All delegated views MUST expose only free/busy intervals for private calendar conflicts and withhold event details.
- **FR-009** — Assistants MUST be able to switch among active principals and back to themselves from the avatar menu without signing out. Every acting-as page MUST show the principal, level and Switch back. Existing pages MUST support the granted operations. The sidebar MUST show Bookings, then Availability at the middle tier, then Event Types and Settings → Calendars at Full. Direct navigation to other pages MUST redirect to the principal's Bookings → Upcoming. Delegation management, account security and unrelated settings remain available only in the user's own authorized account context.
- **FR-010** — Assistants MUST be able to configure chat delivery, daily digest and event preferences per principal during or after joining. Supported events MUST include new requests, cancellations and reschedules. Digest MUST default to enabled and run at 07:00 in the assistant's time zone through the instance's configured email sender, which also sends invitation, activation and removal emails.
- **FR-011** — Chat delivery MUST support Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON destinations approved by the instance admin, including approved private-network chat services. Destination secrets MUST be protected at rest and omitted from diagnostics. Sample and live deliveries MUST use the same destination restrictions, including for redirects. Sample delivery MUST provide status and sanitized diagnostics. Transient live delivery failures MUST receive up to three attempts total with increasing delays within ten minutes.
- **FR-012** — Chat messages and digest entries MUST include principal, event type, time in the principal's time zone, attendee name and email, and only booking-question answers marked for notifications. Pending requests MUST offer Accept and Decline. Messages MUST also offer Reschedule and Cancel through the existing management flows. Delegated links MUST require sign-in and current authority for the booking and action, and shared-channel membership alone grants no authority.
- **FR-013** — Inbox booking history MUST record the assistant as actor and the principal as owner. Acting-as history MUST record the principal's context and the assistant who acted. Both histories, including decisions reached from notifications, MUST identify the assistant in the displayed entry. Attendee emails for delegated actions MUST identify the assistant and principal. Principal-visible Assistant activity MUST show the preceding 90 days of delegated booking history.
- **FR-014** — Operators MUST be able to measure delegations created per week, acceptance share by link versus code, inbox actions per assistant per day, share of confirmations initiated from chat and time-to-confirm before and after adoption. Operational logs MUST cover invite, join, switch, revoke and delivery outcomes, including delivery status and latency, with invitation credentials and destination secrets omitted.
- **FR-015** — V1 scope MUST be limited to individual delegation in the web app. Team and organization features, shared event types, round-robin, API-key and API v2 delegation, bulk confirmation and creating a booking on a principal's behalf from their booking page are outside scope.

### Key Entities

- **Principal and assistant** — Separate same-instance accounts. A principal grants a calendar role and an assistant may serve several principals.
- **Invitation and delegation** — Principal, intended email, claiming assistant, level, label, lifecycle state, invitation credentials and timestamps. Lifecycle covers pending, active, revoked, left and expired.
- **Notification preferences** — Per-delegation channel, protected destination, digest setting and selected event types.
- **Delegated activity** — Booking, principal, acting user, action, time and origin for history and reporting.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of usability participants send an invitation with the intended level within 60 seconds on their first attempt, without sharing credentials or changing sign-in protections.
- **SC-002** — A front-desk assistant serving 14 principals can view all pending requests and confirm eligible requests from at least two principals without switching accounts.
- **SC-003** — Across all three levels, every tested restricted operation is blocked and every tested delegated view redacts private event details. All tested access attempts and queued deliveries checked after revocation are denied or suppressed.
- **SC-004** — Every tested successful delegated decision from inbox, acting-as mode, chat or digest identifies the assistant in booking history and applicable attendee email.
- **SC-005** — Median time from request to confirmation falls by 50% for beta partners compared with their pre-beta baseline.

## Assumptions

- V1 uses individual decisions, a fixed 07:00 local digest and the three access levels without per-event-type visibility rules. Creating new bookings on behalf of a principal is deferred to v2.
- The alternate-address and phone flows use principal approval to preserve flexible onboarding while identifying the receiving account. Codes and links are single-use and replacements restart expiry.
- The PRD's chat actions are interpreted as shortcuts into authenticated booking decisions so individual attribution and immediate revocation apply in shared channels. Internal chat endpoints must be approved by an admin, redirects must stay within approved destinations and setup diagnostics expose sanitized information.
- The inbox's Calendar tab is a read-only scheduling aid at every level. Availability editing requires the middle tier or higher. Full calendar access permits conflict-calendar selection, with account and integration credential management reserved for the principal.
- Recent cancellations means the preceding seven calendar days. Needs action means unconfirmed requests. New relationships start with all three event types enabled and chat unset until configured.
- The maximum assistant count applies to active relationships at activation. Lowered limits block new grants above the limit. A lowered level ceiling caps existing delegated access while in force.
- Existing sign-in, scheduling, booking management and instance email delivery are dependencies. Access changes apply to subsequent protected operations and delivery attempts. Previously delivered messages remain visible in their destination.
- The PRD targets partner beta on 2027-02-15 and GA in v6.4 on 2027-03-29.
