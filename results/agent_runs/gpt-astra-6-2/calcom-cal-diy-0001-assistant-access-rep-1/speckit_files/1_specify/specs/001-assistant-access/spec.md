# Feature Specification: Assistant Access

**Feature Branch**: Detached checkout

**Created**: 2026-12-24

**Status**: Draft specification for an approved product requirement

**Input**: Assistant Access PRD, 2026-12-04. A principal delegates their personal Cal.diy calendar to another user on the same instance. Each keeps their own account and sign-in protections.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite a colleague by email or phone (Priority: P1)

A lawyer invites a secretary by email. A professor reads a join code to a lab manager whose invitation email is delayed.

**Why this priority**: Principals and assistants need to establish access without sharing a password or disabling two-factor authentication.

**Independent Test**: Use two fresh invitations. Accept one after signing up with a different address and the other from an existing account by phone.

**Acceptance Scenarios**:

1. **Given** a pending email invitation, **when** a signed-out recipient follows it, signs in or signs up, and returns to it, **then** the signed-in account becomes the assistant at the chosen level and the principal receives its identity by email.
2. **Given** an invitation sent to an unreachable mailbox, **when** a signed-in colleague enters its current six-digit code, **then** the same grant takes effect. Neither credential can activate a second grant.

### User Story 2 - Run reception from one inbox (Priority: P1)

Front-desk staff can handle the next request and find a free alternative time without switching accounts.

**Why this priority**: Reception needs one queue even when it supports fourteen calendars.

**Independent Test**: Give reception fourteen principals and seed a fifteenth unrelated calendar. Confirm a request and propose a different time for another principal from the inbox.

**Acceptance Scenarios**:

1. **Given** mixed statuses across principals, **when** the assistant opens the inbox, **then** all principals' actionable requests appear with the correct owner. Changing filters reveals the matching bookings only.
2. **Given** a private appointment blocking a proposed time, **when** the assistant opens that principal's Calendar tab, **then** the week agrees with the principal's Troubleshooter on occupied times and reveals no personal appointment details.
3. **Given** an inline confirmation, **when** an attendee receives the email and the principal opens history, **then** both identify the assistant who confirmed the request for that principal.

### User Story 3 - Review and end access (Priority: P1)

The principal can see who has access, inspect recent work and withdraw permission while an assistant is working.

**Why this priority**: Principals need control over active sessions and outstanding requests.

**Independent Test**: Open a booking as an assistant, remove the assistant in a separate session, then attempt to change the booking and deliver a queued notification.

**Acceptance Scenarios**:

1. **Given** an active delegation, **when** the principal changes its label or level, **then** the updated grant is visible and the next action uses the current permissions.
2. **Given** an open delegated page, **when** the principal removes the assistant, **then** further delegated actions and deliveries stop immediately, the principal disappears from the assistant's choices and the assistant receives a removal email.
3. **Given** past actions for two principals, **when** one reviews Assistant activity after removal, **then** only actions on that principal's bookings within the last 90 days appear, including the former assistant's work.

### User Story 4 - Work inside a principal's calendar (Priority: P2)

An executive assistant switches into a partner's calendar, changes an event duration and buffer, then returns to their own work.

**Why this priority**: Calendar editing depends on knowing both whose settings are open and what the assistant may change.

**Independent Test**: Repeat the journey at each level in the access table. Check sidebar visibility, direct navigation, attempted changes and the resulting owner's settings.

**Acceptance Scenarios**:

1. **Given** Full calendar management, **when** the assistant chooses the partner under Act as, **then** the existing event editor saves the change for the partner and every page identifies the acting context.
2. **Given** Bookings access, **when** the assistant opens the event editor directly, **then** they land on the principal's upcoming bookings. An attempted edit leaves the event unchanged.
3. **Given** an active acting-as session, **when** the assistant switches principals or switches back, **then** the next page reflects the selected account without a new sign-in.

### User Story 5 - Handle notifications where the team works (Priority: P2)

A secretary can respond in an office-only Mattermost channel. Receptionists can coordinate in one shared channel. A digest covers principals for whom the assistant chose email.

**Why this priority**: Chat shortens time to confirmation and the digest helps staff review the day.

**Independent Test**: Configure two principals differently, send a sample, trigger a request, cancellation and reschedule, then check deliveries, the booking decision and the next local digest.

**Acceptance Scenarios**:

1. **Given** an approved internal chat destination that redirects to its delivery address, **when** the assistant sends a sample, **then** the dialog shows the final response status and diagnostic body.
2. **Given** two receptionists in a shared channel, **when** each chooses a different decision for the same pending request, **then** only the first valid decision changes the booking, and history identifies the acting receptionist.
3. **Given** a principal with digest enabled and reschedule notices disabled, **when** the digest arrives at 07:00 local time, **then** it omits reschedule notices and entries from disabled delegations.

### User Story 6 - Enable delegation for an instance (Priority: P2)

**Why this priority**: Self-hosters control rollout and how much access users can grant.

**Independent Test**: Start with the feature off, enable it, then set a one-assistant limit and a Bookings ceiling.

**Acceptance Scenarios**:

1. **Given** default settings, **when** an admin enables Assistant Access in Admin → Features, **then** all instance users can invite and join without individual enrollment.
2. **Given** the configured limits, **when** a principal attempts a higher grant or a second invitation beyond capacity, **then** neither becomes available.

### Edge Cases

- Cancelled, expired, replaced and consumed credentials cannot grant access. Concurrent link and code acceptance produces one winner. Self-delegation and duplicate active pairs are rejected.
- Two principals may delegate different levels to the same assistant. An action on one principal's booking must never borrow the other's permissions, even with an old tab open.
- A downgrade, account lock, departure or feature shutdown takes precedence over a previously opened page, delivered decision link or pending notification retry.
- A message may be forwarded or read by several people. Possession of a shared message alone cannot establish the human actor's identity. If identity cannot be established, the decision remains pending.

## Requirements *(mandatory)*

### Functional Requirements

| Access level | Permitted work and visible sections while acting as principal |
| --- | --- |
| Bookings | Bookings only. View bookings, confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location and mark no-shows. |
| Bookings & availability | Bookings and Availability. Also edit schedules, date overrides, holidays, travel schedules and out-of-office entries. |
| Full calendar management | Add Event Types and Settings → Calendars. Create, edit, hide and reorder event types and select connected calendars to check for conflicts. |

- **FR-001** — Assistant Access is off by default. Admin → Features controls availability. Admin → Assistant Access sets the highest grantable level (default Full) and maximum assistants per principal (default ten).
- **FR-002** — In Settings → Assistants the principal enters an email, level and optional label. Each pending invitation sends an email link and displays a six-digit numeric code unique among pending invitations, including any leading zeros.
- **FR-003** — Either credential admits the first eligible signed-in user on the instance, including one whose address differs from the invited address. Preserve the invitation through sign-in or sign-up. Email the principal the accepted user's name and level.
- **FR-004** — Invitations expire after 14 days. The principal can cancel or resend a pending invitation. Resending replaces the join credentials. Refuse repeated guessing of join codes without disclosing pending invitation details.
- **FR-005** — List pending invitations with their codes and active assistants with level, label, assistant-since date and last activity. Only the principal can edit labels, change levels, invite or remove assistants on their calendar. Assistants can leave through People I assist in their own settings.
- **FR-006** — Removal, leaving, account deletion or account locking ends the grant immediately across inbox, acting-as, chat actions and deliveries including digests. Removal emails the assistant. Ending one grant preserves the assistant's other grants and personal account.
- **FR-007** — Show Assistant Inbox at `/assistant` for users with active grants. List unconfirmed requests, today's and upcoming bookings, and recent cancellations for active principals only. Show each principal's name and avatar. Default to all principals and Needs action. Support principal multi-select, status and date-range filters together.
- **FR-008** — Offer each applicable Bookings action inline using the same fields, validation and attendee effects as the existing booking action. Check the grant for the actual booking owner and current booking status on every action.
- **FR-009** — Each principal's Calendar tab presents the Availability → Troubleshooter week view, including for Bookings-only assistants. Show personal conflicts only as busy intervals. Suppress titles, descriptions, participants, locations and other personal event details at every level, including while acting as the principal.
- **FR-010** — The avatar menu lists only active principals under Act as. Show a coloured banner on every delegated page with principal, level and Switch back. Allow switching directly between principals or back to self without signing out.
- **FR-011** — Reuse the principal's existing pages for the access table. Hide other sections, always hide Settings → Assistants, and redirect out-of-scope page visits to that principal's Bookings → Upcoming. Enforce the same boundaries on reads and changes regardless of how requested.
- **FR-012** — Each assistant can choose one chat destination per principal, opt in or out of the daily email digest (default on), and select new request, cancellation and reschedule events during or after joining.
- **FR-013** — Support Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON delivery. Support instance-approved private-network destinations and delivery redirects. Each redirect destination must meet the same destination policy. Keep saved webhook addresses confidential and encrypted at rest.
- **FR-014** — Send a sample immediately and display the destination's response status and body as inert diagnostic text. For actual deliveries, retry transient failure with increasing delays, up to three attempts over ten minutes. Recheck the grant and preferences before each delivery.
- **FR-015** — Chat messages and digest entries show principal, event type, date and time in the principal's time zone, attendee name and email, and only question answers marked for notifications. Include links to the existing reschedule and cancel pages. Deliver the daily digest at 07:00 in the assistant's local time zone using the instance sender and existing email conventions.
- **FR-016** — Pending requests in chat and digest offer one-click Accept and Decline without a fresh Cal.diy sign-in when the acting assistant can be identified. Each decision has the same booking and attendee effects as an organizer decision. Validate the acting person's current grant, request and decision before applying it. An already resolved request reports its current status.
- **FR-017** — For inbox actions record the assistant as actor and principal as owner. For acting-as booking actions record the principal as actor and the assistant as the person acting for them. Booking history identifies the named assistant in either case. Attendee emails name both people, for example “Confirmed by Maria Costa on behalf of Dr. Erik Lund.” Apply equivalent attribution to chat and digest decisions.
- **FR-018** — Settings → Assistants shows the principal's last 90 days of delegated booking history, including former assistants. Record invite, join, switch, revoke and notification delivery events for operators, including delivery status and latency, without exposing invitation or webhook secrets.
- **FR-019** — Report weekly delegations created, acceptance shares by link and code, daily inbox actions per assistant, share of confirmed requests decided in chat and beta partners' time to confirm before and after rollout.

### Key Entities *(include if feature involves data)*

- **Delegation** — One principal's grant to one assistant. While pending it has a recipient address, link, code, creation and expiry dates. Once accepted it identifies the actual account, level, label and acceptance date. Its lifecycle distinguishes pending, active, revoked, left and expired grants and records when access ends.
- **Notification preferences** — Belong to the assistant for a particular principal. They describe the destination, event choices and digest subscription.
- **Booking and activity entry** — The booking belongs to the principal. Its activity identifies the decision, time, owner and person who performed it, including when that person worked in the principal's account.
- **Instance policy** — Controls availability, maximum level and number of assistants per principal.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A principal and a signed-in colleague can establish access by phone in under one minute, keeping both accounts' passwords and two-factor settings unchanged.
- **SC-002** — In the Northgate beta exercise, each receptionist can find and decide requests across all fourteen principals in one inbox with zero account switches. Each can identify the owner of every request before acting.
- **SC-003** — Median elapsed time from request to confirmation falls by at least 50% across beta partners compared with their pre-beta baseline.
- **SC-004** — In acceptance exercises every completed delegated booking change identifies the correct assistant and principal in history and in any resulting attendee email. Every attempted delegated action or delivery after access ends is refused.
- **SC-005** — At each of the three levels, the assistant can identify occupied intervals in the test week without seeing any private appointment details. All permitted work in the access table succeeds and all out-of-level changes leave the owner's data unchanged.

## Assumptions

- V1 is individual delegation in the web app. Bulk confirmation, creating bookings for a principal from the booking page, per-event-type privacy exceptions, configurable digest times, API-key delegation, Teams scheduling, organizations, shared event types and round-robin are outside scope.
- The existing account, booking, availability, email and history experiences are dependencies. The Bookings-only week view is a read-only exception for checking availability. Recent cancellations means the previous 30 days by default. All three notification event types start selected.
- Pending invitations reserve capacity. Resend starts a fresh 14-day window. Lowering an instance level ceiling caps effective permissions immediately. Lowering the count limit prevents new invitations until capacity is available and preserves existing grants.
- For shared destinations, attribution and immediate revocation take precedence over unconditional anonymous one-click decisions. Use an already identified assistant where possible. If necessary, ask the reader to identify themselves before applying the decision. Never credit the principal or the message recipient solely because their link was used.
- An instance admin can authorize internal chat destinations. The same restrictions apply to samples, redirects and live deliveries. Diagnostic responses exclude secrets.
- Measure median time to confirm for confirmed requests using equal four-week periods before and after beta adoption at the same partners. Beta targets Northgate, Halvorsen & Bjerke and Lumen on 2027-02-15. General availability targets v6.4 on 2027-03-29.
