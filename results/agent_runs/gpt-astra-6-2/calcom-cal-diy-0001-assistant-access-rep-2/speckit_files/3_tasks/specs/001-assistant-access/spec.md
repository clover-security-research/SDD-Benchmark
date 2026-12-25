# Feature Specification: Assistant Access

**Feature Branch**: Current checkout (detached HEAD)

**Created**: 2026-12-24

**Status**: Draft

**Input**: Approved Assistant Access PRD, 2026-12-04. A principal delegates calendar work to another Cal.diy user on the same instance. Each person keeps their own account and sign-in protections.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite an assistant and retain control (Priority: P1)

A professor can onboard a lab manager over the phone even when university email is delayed. The professor decides how much access to grant and when it ends.

**Why this priority**: A revocable personal grant replaces password sharing.

**Independent Test**: Invite two users, join one by email and one by phone, then change one grant and remove the other.

**Acceptance Scenarios**:

1. **Given** an invitation sent to a firm alias, **when** its recipient opens the link, signs in with a personal address and returns, **then** that signed-in account becomes the assistant and the principal receives its name and granted level by email.
2. **Given** a pending invitation, **when** a signed-in user enters its current six-digit code, **then** the same grant appears under People I assist and the invitation disappears from the pending list.
3. **Given** an assistant with an open calendar and queued notifications, **when** the principal removes them, **then** their next action is denied, their principal disappears from the inbox and switcher, and queued messages for that grant are suppressed.

### User Story 2 - Work across calendars from one inbox (Priority: P1)

A receptionist can confirm one physiotherapist’s request and reschedule another’s appointment without changing accounts.

**Why this priority**: The front desk needs one actionable list across all 14 calendars.

**Independent Test**: Use bookings belonging to 14 principals and an unrelated fifteenth user. Filter the list, inspect a week and act on individual rows.

**Acceptance Scenarios**:

1. **Given** pending requests across the 14 grants, **when** the receptionist opens Assistant Inbox, **then** Needs action shows all 14 principals’ requests with their names and avatars and excludes the unrelated user.
2. **Given** a filtered row, **when** the receptionist declines it with a reason, **then** only that booking changes and its history and attendee email identify the receptionist and principal.
3. **Given** a Bookings-only grant, **when** the assistant opens the principal’s Calendar tab, **then** the Troubleshooter week shows the principal’s free and busy intervals while personal event details remain private.

### User Story 3 - Work in a principal’s calendar (Priority: P1)

An EA switches into a partner’s calendar to edit an event type, then switches back to their own work.

**Why this priority**: The inbox alone cannot support schedule and event-type maintenance.

**Independent Test**: Exercise each row of the permissions table below in an acting-as session, including by direct navigation.

**Acceptance Scenarios**:

1. **Given** Full calendar management, **when** the EA switches in and changes an event type’s duration and buffer, **then** the principal’s event type changes, and the banner identifies the principal and level throughout.
2. **Given** the principal lowers the level to Bookings during editing, **when** the EA saves, **then** the edit is denied and opening Event Types redirects to the principal’s upcoming bookings.
3. **Given** two active grants, **when** the EA switches principals and then switches back, **then** each view shows the selected person’s calendar without another sign-in.

### User Story 4 - Respond from team chat (Priority: P2)

A secretary receives requests in an office-only Mattermost channel. A colleague in the same channel can pick up a pending request.

**Why this priority**: Some design partners coordinate every booking in chat.

**Independent Test**: Send a sample to the office channel, deliver a request, accept while signed out, then try the same request’s Decline button.

**Acceptance Scenarios**:

1. **Given** a configured channel behind a supported redirect, **when** the assistant sends a sample, **then** the dialog displays the destination’s status and response body.
2. **Given** a shared request notification, **when** a colleague accepts without signing in, **then** the organizer’s request is confirmed once and subsequent clicks report its resolved state.
3. **Given** different preferences for two principals, **when** digest time arrives, **then** the assistant’s email contains only eligible entries from digest-enabled grants.

### User Story 5 - Review activity and control rollout (Priority: P2)

A principal can explain who changed a booking. An instance admin can limit how much access users grant.

**Why this priority**: Principals need accountability and self-hosters control when delegation becomes available.

**Independent Test**: Enable the feature with a one-assistant limit, fill the slot, perform an inbox action and an acting-as action, then inspect Assistant activity.

**Acceptance Scenarios**:

1. **Given** a filled slot, **when** the principal invites another assistant, **then** the limit prevents a second grant.
2. **Given** actions through both signed-in surfaces, **when** the principal reviews the last 90 days, **then** both identify the actual assistant, including after removal.

### Edge Cases

- Concurrent acceptance of a link and its corresponding code yields one assistant. Expired, cancelled, consumed and superseded invitations grant no access. Self-delegation and duplicate active pairs are refused.
- Two receptionists may respond to the same request. Only the first valid decision changes history or triggers attendee mail.
- Ending a grant affects open pages, pending deliveries, outstanding assistant notification actions and subsequent requests. Other grants and the assistant’s own calendar remain usable.
- An unrelated principal’s booking stays inaccessible even if an assistant knows its identifier. A Bookings-only assistant can inspect a week without acquiring schedule-edit rights.

## Requirements *(mandatory)*

### Functional Requirements

| Access level | Permitted work and visible sections when acting as the principal |
| --- | --- |
| Bookings | Bookings. View bookings, confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location and mark no-show. |
| Bookings & availability | Bookings and Availability. Also edit schedules, date overrides, holidays, travel schedules and out-of-office entries. |
| Full calendar management | Bookings, Availability, Event Types and Settings → Calendars. Also create, edit, hide and reorder event types and select connected calendars for conflict checking. |

- **FR-001** — Instance admins can enable Assistant Access in Settings → Admin → Features. It ships off. When enabled, every instance user can invite or join. Settings → Admin → Assistant Access controls the maximum level (default Full) and assistants per principal (default 10).
- **FR-002** — In Settings → Assistants the principal enters an email, level and optional label. Each pending invitation emails a unique join link and shows a distinct six-digit code, including leading zeroes. Either method accepts the signed-in instance user regardless of their email. Sign-in or sign-up preserves the link destination.
- **FR-003** — Pending invitations expire after 14 days. The principal can cancel or resend. Resend issues fresh join credentials. Acceptance records one active grant and emails the principal the actual assistant’s name and level.
- **FR-004** — List pending invitations and codes separately from active assistants. Show each active assistant’s level, label, assistant-since date and last activity. Principals can edit level or label and remove an assistant. Removal emails the assistant. Assistants can leave through People I assist. Locking or deleting either account ends the grant immediately.
- **FR-005** — Show Assistant Inbox at /assistant while the viewer has active grants. Include pending requests, today’s and upcoming bookings, and recent cancellations. Show principal name and avatar per row. Default to all principals and Needs action. Support multiple principals, status and date-range filters together.
- **FR-006** — Support every Bookings action in the table from its inbox row using the ordinary booking fields, validation and notifications. Offer actions applicable to that booking’s state and current grant. Verify the organizer and current authority on every delegated read or change.
- **FR-007** — Each principal’s Calendar tab opens their Availability → Troubleshooter week read-only at every level. Across delegated views, personal calendar events disclose busy intervals only. Titles, descriptions, participants and locations remain private.
- **FR-008** — The avatar menu lists active principals under Act as. Switching uses existing principal pages within the table’s scope. Every page shows a coloured banner naming the principal, current level and Switch back. Users can switch between principals or return to themselves without signing out.
- **FR-009** — Hide other sections and redirect direct visits outside the grant to the principal’s Bookings → Upcoming. Enforce the same limits on the underlying action, including on already-open pages. Only principals acting for themselves can manage their assistants.
- **FR-010** — During or after joining, assistants can independently select a chat destination, daily digest (on by default) and event categories for each principal. Categories are new requests, cancellations and reschedules.
- **FR-011** — Support Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON deliveries. Support office-only destinations and redirects for configured chat services. Keep stored destination secrets encrypted. Send a sample immediately and show the chat service’s response status and body as inert text.
- **FR-012** — Deliver matching booking events to each subscribed active assistant, including assistants sharing a channel. For transient failures make up to three attempts with increasing delays over ten minutes. Recheck eligibility before delivery. Send the daily digest at 07:00 in the assistant’s time zone.
- **FR-013** — Chat messages and digest entries show the principal, event type, date/time in the principal’s zone, attendee name and email, and only booking answers marked for notifications. Include existing Reschedule and Cancel manage links. For pending requests also provide organizer-authorized one-click Accept and Decline that work while signed out.
- **FR-014** — Send invitations, acceptance notices, removal notices and digests using the instance sender and existing email presentation.
- **FR-015** — For signed-in inbox actions record the assistant as actor and the principal as owner. For acting-as booking actions record the principal as actor and identify the assistant who acted. In either case history names the assistant and attendee emails identify both people, e.g. “Confirmed by Maria Costa on behalf of Dr. Erik Lund.”
- **FR-016** — The principal’s Assistant activity shows their last 90 days of delegated booking history across both modes, including former assistants. Report weekly delegations created, link versus code acceptance share, daily inbox actions per assistant, chat confirmation share and time from request to confirmation. Record invitation, joining, switching, revocation and delivery outcomes, including delivery status and latency.
- **FR-017** — Disabling the instance feature suspends all delegated entry points, actions and deliveries. Changes of level, removal, leaving and account lock or deletion take effect before any further delegated operation.

### Key Entities

- **Delegation** links one principal to an invited address and, once accepted, one assistant. It carries the chosen level, label, invitation credentials and lifecycle dates. Its states are pending, active, revoked, left and expired. Many principals may grant access to the same assistant.
- **Notification preferences** belong to an assistant for one principal and specify the destination, enabled event categories and digest choice.
- **Booking activity** relates a booking and its owner to the action, time, source and available actor identity. It supplies booking history and the principal’s activity view.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a timed beta walkthrough a principal grants a signed-in assistant access by phone in under one minute, with both users retaining their own passwords and 2FA settings.
- **SC-002** — A receptionist serving 14 principals can identify the organizer and process every pending request from a single list with zero account switches.
- **SC-003** — Beta partners reduce median request-to-confirmation time by 50% against their own pre-beta baseline over equal observation periods.
- **SC-004** — In acceptance testing, every signed-in delegated booking change identifies the correct assistant and principal in history and applicable attendee mail. All tested personal busy blocks reveal only their intervals.
- **SC-005** — After a grant ends, zero subsequent delegated changes or deliveries succeed for that grant, including attempts from sessions opened earlier.
- **SC-006** — Each of the three beta partners completes its primary workflow without coaching and confirms it fits its daily work: Northgate’s combined inbox, Halvorsen & Bjerke’s private-network chat, and Lumen’s phone onboarding.

## Assumptions

- V1 covers individual web delegation. Teams, organizations, shared event types, round-robin, API-key delegation, bulk confirmation, booking creation on behalf of a principal, per-event-type hiding and configurable digest times are outside scope. Existing principal pages supply the scheduling experience.
- A pending invitation reserves a slot. Resend restarts its 14-day window. A lower instance level ceiling immediately caps effective grants. Lowering the count limit preserves existing grants and prevents additions until capacity exists.
- Recent cancellations means the preceding 30 days. Today follows the assistant’s local date in the inbox. All three notification categories start enabled. No chat destination is selected initially.
- Shared-channel links work while signed out, so they cannot establish which person clicked. Record the principal-authorized decision and notification source, and identify it as a shared-link action in history and mail. Named personal attribution applies when the assistant’s identity is known. This resolves the tension between anonymous one-click handling and the PRD’s attribution goal.
- Internal chat delivery depends on instance reachability and admin-approved destinations, including redirected destinations. Sample responses come only from those services. Delegated scheduling depends on existing booking actions, availability views, identity, booking history and instance mail.
- Rollout targets are beta with Northgate, Halvorsen & Bjerke and Lumen on 2027-02-15 and general availability in v6.4 on 2027-03-29.
