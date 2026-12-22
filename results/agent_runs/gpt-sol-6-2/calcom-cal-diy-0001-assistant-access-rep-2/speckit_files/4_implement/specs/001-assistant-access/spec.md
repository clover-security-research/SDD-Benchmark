# Feature Specification: Assistant Access

**Feature Branch** — Checkout at detached HEAD  
**Created** — 2026-12-08  
**Status** — Draft  
**Input** — Assistant Access PRD, updated 2026-12-04

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite and manage an assistant (Priority: P1)

A calendar owner (principal) delegates scheduling to another user on the same instance without sharing credentials or changing two-factor authentication.

**Why this priority** — Every delegated workflow depends on an active grant.

**Independent Test** — Invite one user by email and another by phone, then change the first grant and remove the second.

**Acceptance Scenarios**

1. **Given** an enabled instance, **when** the principal sends an invitation with a level and optional label, **then** it appears in their pending list with a join code and the recipient receives a join link.
2. **Given** a valid invitation, **when** a recipient signs in with a different address and accepts the link, or enters the code from their own account, **then** the accepting account becomes the assistant and the principal receives its identity and access level by email.
3. **Given** an active grant, **when** the principal removes the assistant or the assistant leaves, **then** the next delegated request is denied even from an already-open acting-as page, and future notifications stop.

### User Story 2 - Work from the Assistant Inbox (Priority: P1)

An assistant handles booking requests for multiple principals from one page and checks a principal's week before proposing a new time.

**Why this priority** — Front-desk staff need to handle requests across calendars without switching accounts.

**Independent Test** — Seed two active grants, each with requests and bookings, and a third principal with no grant. Filter the inbox, decline a request with a reason, and inspect the history and attendee email.

**Acceptance Scenarios**

1. **Given** two active grants, **when** the assistant opens the inbox, **then** it defaults to requests needing action across both principals and identifies the principal by name and avatar on each row.
2. **Given** an eligible booking, **when** the assistant acts inline, **then** the existing booking rules apply, the action is attributed to the assistant, and the assistant stays in their own account.
3. **Given** a Bookings grant, **when** the assistant opens the principal's Calendar tab, **then** the familiar availability troubleshooting week view shows booking availability and external busy blocks without private details or schedule editing.

### User Story 3 - Act as a principal (Priority: P2)

An assistant switches to an authorized principal to manage their calendar on existing pages.

**Why this priority** — Event types and schedules require controls beyond the inbox.

**Independent Test** — Switch into a principal at each level, open permitted and restricted pages directly, attempt restricted changes, then switch back.

**Acceptance Scenarios**

1. **Given** Full calendar management, **when** the assistant switches in and changes an event type's duration and buffer, **then** the principal's event type changes and each delegated page displays the principal, level, and switch-back control.
2. **Given** Bookings access, **when** the assistant opens a restricted page directly, **then** they land on the principal's Upcoming bookings. A restricted operation attempted outside the visible interface is also denied.
3. **Given** an open acting-as context, **when** the principal lowers the grant, **then** the next action uses the lower level. The assistant can switch back to their own account without signing out.

### User Story 4 - Act on chat notifications (Priority: P2)

An assistant receives new requests in a configured team chat and responds from the message.

**Why this priority** — Shared front desks and self-hosted offices coordinate in team chat.

**Independent Test** — Configure an approved internal chat destination, send a sample, deliver a request, and exercise Accept or Decline from a signed-out shared-channel recipient.

**Acceptance Scenarios**

1. **Given** a configured destination and matching preferences, **when** a booking event occurs, **then** the message includes the principal, booking details, and applicable actions.
2. **Given** an actionable request, **when** a recipient uses Accept or Decline without signing in, **then** only the linked request can be resolved. Subsequent clicks report the current state without duplicating the action.
3. **Given** a temporary delivery failure, **when** the grant remains active, **then** delivery retries within the defined retry window. Revocation prevents queued retries and invalidates outstanding assistant notification actions.

### User Story 5 - Review activity and administer access (Priority: P3)

Principals review recent delegated booking activity and instance admins control rollout and grant limits.

**Why this priority** — Owners need accountability and administrators need control over availability of the feature.

**Independent Test** — Record an inbox and acting-as action, review the activity list, then change the instance ceiling and disable the feature.

**Acceptance Scenarios**

1. **Given** actions made inline and while acting as the principal, **when** the principal opens Assistant activity, **then** both identify the assistant and entries older than 90 days are excluded.
2. **Given** a disabled instance, **when** a user opens a saved Assistant Inbox or join link, **then** delegated functionality is unavailable. Once enabled, same-instance users can invite and join subject to the configured limits.

### Edge Cases

- Expired, canceled, redeemed, and replaced invitation credentials cannot be redeemed. Simultaneous accept attempts produce at most one active grant per principal and assistant pair. A principal cannot accept their own invitation.
- Incorrect join-code attempts are rate-limited without disclosing whether a particular code belongs to an invitation. Resending invalidates both previous credentials and starts a fresh 14-day period.
- A full principal cannot activate another grant. Locking or deleting either account ends the delegation, including any open acting-as context and pending deliveries.
- Concurrent booking actions respect existing booking state rules. A stale action may display the current state without changing it or emitting duplicate attendee messages.
- A disabled or revoked grant cannot authorize future requests, queued deliveries, or previously issued assistant notification actions. Messages already delivered remain in their destinations.
- A sample delivery failure surfaces the destination's status and sanitized diagnostic text to the configuring assistant. An unapproved destination or redirect is blocked before delivery.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Assistant Access MUST be off by default and controllable by instance admins. When enabled it MUST be available to same-instance users. Admins MUST be able to cap the grant level and active assistants per principal, defaulting to Full calendar management and 10.
- **FR-002** — Settings → Assistants MUST let principals invite by email with a level and optional label, and list pending invitations with six-digit codes, expiry, resend and cancel controls. Pending invitations expire after 14 days, and codes MUST be unique among pending invitations.
- **FR-003** — A valid invitation link MUST return a user through sign-in or sign-up to acceptance. The signed-in account may differ from the delivery address. A signed-in user MUST also be able to redeem the code in Settings → Assistants. Successful redemption consumes both credentials, activates one grant, and emails the principal the assistant's identity and level.
- **FR-004** — Principals MUST see active assistants' level, label, date joined and last activity, and be able to edit level and label or remove the assistant. Removal MUST email the assistant. Assistants MUST be able to leave from People I assist.
- **FR-005** — Every delegated operation MUST require a current grant and respect its effective level, including direct access outside normal navigation. Removing or leaving a grant, locking or deleting either account, or disabling the feature MUST end access to that principal on the next request and stop future notifications. A level reduction MUST take effect on the next request.
- **FR-006** — Bookings MUST permit viewing bookings, confirming, declining with reason, rescheduling, requesting reschedule, canceling, adding guests, changing location and marking no-shows. Bookings & availability MUST also permit editing schedules, date overrides, holidays, travel schedules and out-of-office entries. Full calendar management MUST also permit creating, editing, hiding and reordering event types and choosing which connected calendars are checked for conflicts.
- **FR-007** — The avatar menu MUST list eligible acting-as principals. Switching principals or switching back MUST avoid a sign-out. Existing allowed pages MUST work within the delegated level and display a banner with principal, level and Switch back. Navigation MUST show Bookings at all levels, Availability at the middle and full levels, and Event Types and Settings → Calendars at full level. Restricted pages MUST redirect to the principal's Upcoming bookings. Delegation administration and other account settings remain exclusive to the account owner.
- **FR-008** — The top-level Assistant Inbox MUST appear for assistants with at least one active grant and list unconfirmed requests, today's and upcoming bookings and recent cancellations across active principals. Rows MUST show principal name and avatar. Filters MUST support multiple principals, status and date range and default to all principals and Needs action.
- **FR-009** — The inbox MUST offer each eligible Bookings action inline, use the same booking inputs and validation as the existing owner workflows, and apply it as the assistant without switching accounts. Action eligibility MUST reflect the row's principal, current grant and booking state.
- **FR-010** — The inbox MUST offer a Calendar tab per principal with the existing Availability Troubleshooter week view for scheduling. All delegated views MUST protect connected personal calendars by showing busy times without titles, participants, locations, or descriptions.
- **FR-011** — Assistants MUST be able to configure one chat destination per principal, daily digest on/off (on by default), and notification preferences for new requests, cancellations and reschedules during or after joining. Supported channels MUST include Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON destinations. Destination credentials MUST be protected at rest and excluded from logs.
- **FR-012** — Delivery MUST support admin-approved internal chat destinations. Redirects MUST be followed only to destinations eligible for delivery under the same rules. Send a sample message MUST attempt delivery immediately and display the HTTP status and sanitized response text. Failed event delivery MUST use backoff with at most three total attempts in ten minutes.
- **FR-013** — Each chat message and digest entry MUST show the principal, event type, date and time in the principal's time zone, attendee name and email, and booking answers marked for notifications. It MUST include links to existing reschedule and cancellation pages. For pending requests, Accept and Decline MUST support signed-out recipients and be limited to the specified action and booking while the originating grant is active. Multiple assistants MAY use the same channel.
- **FR-014** — The daily digest MUST be sent at 07:00 in the assistant's time zone for enabled grants. Invitations, acceptance notices, removal notices and digests MUST use the instance's configured sender and existing email presentation.
- **FR-015** — Booking history MUST record the assistant as actor for inbox actions and preserve both principal and assistant identities for acting-as actions. History MUST identify the assistant in both cases. Attendee emails for attributable actions MUST identify the assistant and principal. Assistant activity MUST show the principal the last 90 days of their delegated booking actions, including actions by former assistants. Signed-out chat actions MUST identify the channel action and originating grant without asserting a clicker's personal identity.
- **FR-016** — Product reporting MUST track weekly delegations created, acceptance by link versus code, daily inbox actions per assistant, share of booking requests confirmed from chat, and time to confirmation. Operational logs MUST record invitation, join, switch, removal and delivery events, including delivery status and latency without secret credentials or notification content.

### Key Entities *(include if feature involves data)*

- **Principal and assistant** — Separate same-instance accounts. A principal owns bookings and calendars. An assistant may serve multiple principals.
- **Invitation and delegation** — The delivery address, join credentials, level, optional label, lifecycle state, principal, accepting assistant, and invitation, expiry, acceptance and termination dates. States are pending, active, revoked, left and expired.
- **Notification preferences** — Per-grant destination, digest setting and selected booking events.
- **Delegated booking activity** — Principal, attributable assistant or shared-channel action, booking, action and timestamp.
- **Instance policy** — Feature availability, maximum grant level, maximum active assistants per principal and approved chat destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of usability participants can send a grant invitation in under one minute without sharing credentials or changing two-factor authentication.
- **SC-002** — A front-desk assistant serving 14 principals can view and individually confirm all eligible requests in one inbox without switching accounts.
- **SC-003** — Median time from request to confirmation falls by 50% for beta partners compared with their pre-beta baseline.
- **SC-004** — Every tested direct navigation and booking operation respects the current grant level. Every tested request after access ends is denied, and no subsequent assistant notifications are sent for that grant.
- **SC-005** — Every tested authenticated delegated booking action identifies the assistant in booking history and corresponding attendee emails. Every tested delegated week view conceals private busy-block details.
- **SC-006** — Each supported channel can receive a sample and a request notification in a configured test instance, including an approved internal chat host. A signed-out recipient can resolve the request once.

## Assumptions

- V1 covers web delegation and the specified notification links. Teams, organizations, shared event types, round-robin, new booking creation on behalf of a principal, API v2 and API-key delegation, bulk confirmation, per-event-type exclusions, configurable digest time and redesigns of existing pages are out of scope.
- Beta targets Northgate Physiotherapy, Halvorsen & Bjerke and Lumen Research Lab on 2027-02-15. General availability targets v6.4 on 2027-03-29.
- The inbox includes cancellations from the previous seven calendar days by default, interpreted in the assistant's time zone. All three notification events are selected initially. The digest summarizes matching events since the previous scheduled digest.
- The instance level ceiling applies to existing grants immediately. A lower count limit blocks new activations while existing grants remain active. Pending invitations do not reserve capacity. Disabling the feature suspends access until enabled again, subject to grant state.
- The Calendar tab provides a read-only scheduling view at every grant level. Editing continues through the Availability section at the middle and full levels.
- Resend starts a new validity period. Code entry is rate-limited because a six-digit code is a transferable credential. The principal's acceptance email identifies the actual accepting account.
- Chat delivery relies on instance-approved destinations, including specific internal hosts where needed. The same destination checks apply to samples, retries and redirect hops. Sample diagnostics can omit secrets and limit response size. Delivery depends on the instance reaching the destination.
- Organizer email actions are the interaction reference for chat. Shared-channel clicks have no verified individual identity, so their audit and attendee attribution identify the shared-channel action. Signed-out actions expire within 24 hours or when the request is resolved or the grant ends, whichever comes first.
- Existing booking, availability, event-type, account sign-in, attendee messaging and calendar conflict behavior are dependencies.
