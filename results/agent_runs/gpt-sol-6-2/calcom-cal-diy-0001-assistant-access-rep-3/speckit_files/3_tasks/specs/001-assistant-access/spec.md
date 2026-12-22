# Feature Specification: Assistant Access

**Feature Branch** — Detached checkout at specification time

**Created** — 2026-12-08

**Status** — Draft

**Input** — Assistant Access PRD, updated 2026-12-04. Beta is targeted for 2027-02-15 with Northgate, Halvorsen & Bjerke and Lumen. GA is targeted for v6.4 on 2027-03-29.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite and manage an assistant (Priority: P1)

A principal grants a colleague access to their calendar while both keep their own accounts and sign-in protections.

**Why this priority** — Delegation replaces password sharing and gives the principal control over access.

**Independent Test** — Invite two colleagues, have one join by email and one by phone code, then change one grant and remove the other.

**Acceptance Scenarios**

1. **Given** an enabled instance, **when** a principal enters an email, selects a level and optionally adds a label, **then** a pending invitation appears with a six-digit code and an email is sent.
2. **Given** a valid invitation link or code, **when** the recipient signs in and redeems it, **then** the signed-in account receives the grant even if its email differs from the invitation address, and the principal receives their name and access level by email.
3. **Given** a pending invitation, **when** the principal resends, cancels or lets it expire, **then** the previous credentials are unusable. A resend issues fresh credentials and starts a new 14-day window.
4. **Given** an active delegation, **when** the principal changes the level or removes it, the assistant leaves, or either account is locked or deleted, **then** subsequent actions reflect the new permission or end of access immediately.

### User Story 2 - Work from one Assistant Inbox (Priority: P1)

A front-desk assistant manages requests and bookings across multiple principals from one screen.

**Why this priority** — Assistants can handle the work as it arrives without repeatedly switching accounts.

**Independent Test** — Seed multiple active grants and bookings in different states, open the inbox and complete actions on rows from two principals.

**Acceptance Scenarios**

1. **Given** active grants from multiple principals, **when** the assistant opens Assistant Inbox, **then** the default shows Needs action for all principals. Each row shows the owning principal's name and avatar, and the assistant can filter by multiple principals, status and date range.
2. **Given** an actionable row, **when** the assistant confirms, declines with a reason or performs another available booking action, **then** the booking follows its usual rules, the inbox reflects the result and history identifies the assistant.
3. **Given** a Bookings grant, **when** the assistant opens a principal's Calendar tab, **then** they see the same free/busy week as the principal's Availability Troubleshooter, with personal events shown only as busy time.

### User Story 3 - Act as a principal within a grant (Priority: P2)

An assistant switches into a principal's calendar to use existing booking, availability or event-type pages.

**Why this priority** — Some scheduling work requires settings and context beyond an inbox row.

**Independent Test** — Switch into principals at different levels, exercise allowed actions and try to reach an out-of-scope page before switching back.

**Acceptance Scenarios**

1. **Given** an active delegation, **when** the assistant chooses a principal from Act as, **then** the existing pages in scope operate on that principal's data and every page shows the principal, access level and Switch back control.
2. **Given** a Bookings assistant, **when** they navigate directly to the principal's event-type settings, **then** they land on Bookings → Upcoming. An attempted event-type change is refused.
3. **Given** Full calendar management, **when** the assistant edits an event type's duration and buffer or changes conflict calendars, **then** the changes apply to the principal. Switching principals or back to their own account requires no new sign-in.

### User Story 4 - Receive chat notifications and a digest (Priority: P2)

An assistant receives updates in a shared reception channel or by email and can resolve a request from its notification.

**Why this priority** — Staff can handle incoming work from the channels they already monitor.

**Independent Test** — Configure a supported chat destination, send a sample and trigger a request, change and cancellation. Check delivery, decision links and preferences.

**Acceptance Scenarios**

1. **Given** an approved internal chat destination and enabled request notifications, **when** a principal receives a new request, **then** the chat message includes the selected booking details and links for the available actions.
2. **Given** a valid Accept or Decline link for a pending request, **when** a channel recipient uses it, **then** the decision applies to that request without a Cal.diy sign-in. Reusing a resolved, expired or revoked link leaves the booking unchanged.
3. **Given** a configured channel, **when** the assistant sends a sample, **then** the result displays the delivery status and a bounded, sanitized diagnostic. With digest enabled, the assistant receives the digest at 07:00 local time.

### User Story 5 - Review assistant activity and control rollout (Priority: P3)

A principal reviews what changed on their behalf, and an instance admin controls which grants are available.

**Why this priority** — Principals need accountability and administrators need predictable rollout limits.

**Independent Test** — Enable the feature, configure a cap, record inbox, acting-as and chat decisions, then inspect booking history and Assistant activity.

**Acceptance Scenarios**

1. **Given** a booking changed in the inbox and one changed while acting as the principal, **when** the principal reviews booking history or Assistant activity, **then** both identify the assistant and the booking's principal. A shared-channel decision identifies the chat source.
2. **Given** an admin limit on count or level, **when** a principal tries to exceed it, **then** the grant is refused. When the feature is disabled, delegated views and actions are unavailable.

### Edge Cases

- Self-delegation and duplicate active grants for the same pair are refused. Concurrent redemption activates at most one grant per invitation and respects the principal's cap.
- Invalid, expired, cancelled, replaced and already redeemed credentials cannot grant access. Repeated guessing is rate-limited and unsuccessful attempts reveal no invitation details.
- If a grant ends or is downgraded while a page is open, the next operation uses current permissions. If acting-as access ends, the assistant returns to their own account.
- Concurrent inbox or chat decisions resolve a request at most once. Later attempts show its current state. Queued notifications and outstanding decisions stop when the associated grant ends or the feature is disabled.
- Chat failures do not roll back booking changes. Delivery attempts are counted and diagnostic output excludes credentials and unrelated response content.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — The instance-wide Assistant Access feature MUST ship disabled. Instance admins can enable it for all users and configure the maximum grant level and assistants per principal. Defaults are Full calendar management and 10 active assistants.
- **FR-002** — Settings → Assistants MUST let principals create invitations by email with a selected level and optional label. Pending invitations show a six-digit join code, unique among pending invitations, and support resending and cancellation. Pending invitations expire after 14 days.
- **FR-003** — An invitation link MUST return an unauthenticated recipient to the invitation after sign-in or sign-up. Any eligible signed-in user on the same instance holding the valid link or code can claim it. Joining by code is available in Settings → Assistants. Acceptance binds the invitation once to the signed-in account and emails the principal the assistant's name and level.
- **FR-004** — Principals MUST see pending invitations and active assistants with level, label, assistant-since date and last activity. They can edit the label or level and remove an assistant. Assistants can leave under People I assist. Removal sends the assistant an email. Account deletion or locking ends affected grants.
- **FR-005** — Each delegated operation MUST enforce the current grant, its principal and level. After access ends, subsequent requests and pending deliveries for that grant are denied, and the principal disappears from the refreshed inbox and Act as menu.
- **FR-006** — Bookings MUST allow viewing bookings, confirming, declining with a reason, rescheduling, requesting reschedule, cancelling, adding guests, changing location and marking no-shows, subject to the usual booking rules. Bookings & availability adds editing schedules, date overrides, holidays, travel schedules and out-of-office entries. Full calendar management adds creating, editing, hiding and reordering event types and choosing which connected calendars are checked for conflicts.
- **FR-007** — Acting-as mode MUST reuse existing pages and limit the sidebar to Bookings, Availability, Event Types and Settings → Calendars as permitted by level. Direct navigation outside scope redirects to Bookings → Upcoming. Settings → Assistants and further delegation are reserved for the principal in their own account. The banner shows principal, level and Switch back. Switching between authorized principals or back to oneself requires no sign-out.
- **FR-008** — Assistant Inbox MUST appear for users with an active grant. It lists unconfirmed requests, today's and upcoming bookings, and recent cancellations across authorized principals, with principal name and avatar per row. Filters cover principal multi-select, status and date range, defaulting to all principals and Needs action. It offers permitted booking actions inline with the same fields and validation as the regular booking pages.
- **FR-009** — The Calendar tab MUST show the principal's Availability Troubleshooter week in read-only mode at every level. Across delegated views, external personal calendar blocks reveal only busy times, including when the assistant manages conflict calendars.
- **FR-010** — Assistants MUST be able to configure a destination, digest opt-in and event selection per principal during or after joining. Events are new request, cancellation and reschedule. The digest defaults to enabled.
- **FR-011** — Notification delivery MUST support Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON destinations. Instance-approved internal hostnames and addresses are supported. Redirects are followed only to approved destinations. Webhook credentials are protected at rest and excluded from logs and diagnostics. Sample sends are immediate and show delivery status plus a bounded, sanitized response diagnostic.
- **FR-012** — Chat delivery MUST try up to three times over ten minutes with increasing delays. The daily digest sends at 07:00 in the assistant's time zone. Invitation, acceptance, removal and digest emails use the instance's configured sender and existing email styling.
- **FR-013** — Chat messages and digest entries MUST include principal name, event type, time in the principal's time zone, attendee name and email, and answers marked for notifications. They link to the existing reschedule and cancel pages. Pending requests include sign-in-free Accept and Decline actions limited to the booking, decision and active delegation. Shared channels may receive notifications for multiple assistants.
- **FR-014** — Inbox actions MUST record the assistant as actor and retain the booking owner. Acting-as booking actions record the principal and the assistant who acted for them. History labels the assistant in both flows and applicable attendee emails identify who acted on whose behalf. Chat decisions record the delegated chat source and principal, without attributing a shared-channel click to an unverified individual.
- **FR-015** — Assistant activity MUST show a principal's last 90 days of attributable delegated booking history, including actions from grants that have ended. Operational records cover invite, join, switch, revoke and delivery, with delivery status and latency. Product measurement covers weekly delegations created, acceptance by link vs code, daily inbox actions per assistant, share confirmed from chat and time to confirm before and after rollout.

### Key Entities *(include if feature involves data)*

- **Principal and assistant** — Separate accounts on the same instance. An account may assist several principals and may grant access to its own calendar.
- **Invitation and delegation** — Principal, invitation address, redemption credentials, access level, optional label, status and lifecycle dates. The assistant account is bound on acceptance. Lifecycle states are pending, active, revoked, left and expired.
- **Notification preferences** — Per-grant destination, event selections and digest preference. The destination includes a protected webhook credential.
- **Booking action record** — Booking, principal, source, actor where verifiable and timestamp.
- **Instance settings** — Feature enablement, highest grantable level, active-assistant cap and approved chat destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of principals in beta usability tests send an invitation with the intended level in under 60 seconds while keeping their existing sign-in protections.
- **SC-002** — At least 90% of front-desk testers can locate and confirm requests for three different principals from an inbox covering 14 principals, on their first attempt and with zero account switches.
- **SC-003** — Every tested operation outside the active level or attempted after access ends is denied on the next request. Every tested Calendar tab displays busy times without revealing personal event details.
- **SC-004** — Every tested inbox or acting-as booking change is attributable to the assistant in history and applicable attendee emails. Every shared-channel decision shows its source and applies at most once.
- **SC-005** — Median elapsed time from request creation to confirmation falls by 50% at beta partners compared with their pre-beta baseline.

## Assumptions

- V1 decisions on the PRD's open questions are individual confirmation only, no delegated creation of new bookings, a fixed 07:00 local digest and no per-event-type visibility rules. Existing access levels govern event-type management.
- The Calendar tab is a read-only scheduling exception available to Bookings assistants. Existing booking pages, availability, authentication, history and delivery facilities are dependencies. Teams, organizations, shared event types, round-robin and API-key delegation are out of scope.
- Needs action means unconfirmed requests. Upcoming bookings cover the next 30 days by default and recent cancellations cover the previous seven days. Date filters use the assistant's local dates. All three notification events are selected initially, and empty digests are skipped.
- The cap counts active grants and is checked at acceptance. Lowering the level ceiling immediately reduces effective permissions. Lowering the count cap preserves existing grants and blocks new activations until there is room.
- Shared-channel decisions use expiring, single-use authorization specific to each delivery and rely on channel membership for access to the message. Decision links expire after 24 hours or sooner if the booking is resolved or delegation ends. Sign-in or an equivalent verified identity would be required for personal attribution.
- Internal webhook destinations require instance approval, including after redirects. Diagnostic responses are limited to information needed to correct delivery failures.
- Usability thresholds and the median comparison in Success Criteria are evaluation assumptions. Compare each beta partner's first four complete weeks with the four weeks immediately preceding rollout.
