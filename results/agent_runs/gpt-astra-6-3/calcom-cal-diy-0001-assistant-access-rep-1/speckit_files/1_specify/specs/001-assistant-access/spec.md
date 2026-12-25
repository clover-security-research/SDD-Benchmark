# Feature Specification: Assistant Access

**Feature Branch**: Detached checkout (feature directory `001-assistant-access`)
**Created**: 2026-12-24
**Status**: Draft
**Input**: Approved Assistant Access PRD dated 2026-12-04. Beta targets Northgate, Halvorsen & Bjerke and Lumen on 2027-02-15. General availability targets v6.4 on 2027-03-29.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant and withdraw help (Priority: P1)

A principal invites a secretary without sharing credentials or changing two-factor authentication.

**Why this priority**: Every delegated task depends on consent and immediate withdrawal.

**Independent Test**: Use two personal accounts and repeat onboarding by email and phone.

**Acceptance Scenarios**:

1. **Given** an enabled instance, **when** a signed-out recipient follows an invitation and registers under another address, **then** they return to the invitation, join under their actual identity and the principal receives their name and level.
2. **Given** delayed email, **when** the recipient enters the current six-digit code, **then** access starts once and neither invitation method can be reused.
3. **Given** an open delegated page, **when** the principal removes the assistant, **then** the next read or change fails, the principal disappears from account choices and the assistant receives removal email.

### User Story 2 - Work through one queue (Priority: P1)

Reception staff handle requests across 14 calendars while staying in their own accounts.

**Why this priority**: One list eliminates repeated account changes.

**Independent Test**: Give a receptionist 14 active grants and prepare requests for those calendars and an unrelated fifteenth.

**Acceptance Scenarios**:

1. **Given** those requests, **when** reception opens the inbox, **then** only the 14 represented principals appear and filtering to two shows only their requests.
2. **Given** a scheduling conflict, **when** reception checks the week and reschedules inline, **then** personal conflicts appear only as busy intervals and the attendee sees who rescheduled for whom.
3. **Given** a former assistant, **when** the principal reviews recent activity, **then** their past delegated decisions remain identifiable.

### User Story 3 - Manage a calendar in context (Priority: P1)

An assistant uses familiar pages to edit a schedule or change an event's duration and buffers.

**Why this priority**: Principals need precise control over changes beyond bookings.

**Independent Test**: Assign different levels for two principals and switch between them and self.

**Acceptance Scenarios**:

1. **Given** Full calendar management, **when** the assistant edits an event type, **then** only the named principal's event changes.
2. **Given** a downgrade to Bookings during editing, **when** the assistant saves, **then** the change fails and revisiting that page opens the principal's Upcoming bookings.
3. **Given** an acting-as banner, **when** the assistant switches back, **then** their own bookings and settings return without signing out.

### User Story 4 - Respond from chat and email (Priority: P2)

A secretary receives requests in an internal Mattermost channel and reviews a morning digest.

**Why this priority**: Notifications shorten response times while the inbox remains independently useful.

**Independent Test**: Configure two assistants in a shared channel and enable one digest.

**Acceptance Scenarios**:

1. **Given** an approved internal destination, **when** the assistant tests delivery, **then** a sample arrives and the assistant can inspect the destination's status and diagnostic message.
2. **Given** two recipients of one request, **when** both decide, **then** only the first valid decision changes the booking and the second sees the resolved status.
3. **Given** different local times, **when** the digest arrives at 07:00 assistant time, **then** each booking displays the principal's time and zone.

### User Story 5 - Control instance rollout (Priority: P1)

An administrator limits how many people can assist each principal and what they can change.

**Why this priority**: Operators must control exposure before enabling access.

**Independent Test**: Enable the feature with a one-assistant cap and Bookings ceiling.

**Acceptance Scenarios**:

1. **Given** those settings, **when** a principal tries a higher level or a second concurrent invitation, **then** neither exceeds the limits.
2. **Given** active grants, **when** the administrator disables access, **then** delegated operations and delivery stop while personal scheduling continues.

### Edge Cases

- Simultaneous link and code claims have one winner. Invalid, cancelled, expired or replaced credentials disclose no calendar data. Repeated failed code attempts are temporarily limited.
- A principal cannot accept their own invite. A duplicate active pair cannot gain a second grant or silently raise its level.
- A stale tab must never apply a change to a different principal after switching. Losing the last grant returns the assistant to personal context.
- A forwarded message, automated preview or previously delivered button cannot authorize an unidentified person or revive ended access.
- A failed chat delivery does not undo a booking or delay delivery to other assistants.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Assistant Access must default off in Settings → Admin → Features. Only instance admins may enable it for all users or set the maximum level (default Full calendar management) and count per principal (default 10) in Admin → Assistant Access.
- **FR-002**: In personal Settings → Assistants, principals must be able to enter an email, level and optional label, send a unique invitation link and see a six-digit numeric code unique among pending invitations. Pending invitations expire after 14 days. Resend replaces both credentials and restarts the period. Cancellation invalidates both immediately.
- **FR-003**: The first eligible signed-in user on the same instance to open the link or submit the code in Join with a code must receive the grant regardless of email match. Preserve the link through sign-in or registration. Notify the principal by email of the actual assistant and level.
- **FR-004**: Principals must see pending invites and active assistants with level, label, start date and last activity, edit labels and levels, and remove assistants with email notice. Assistants must be able to leave from People I assist. Locking or deleting either account ends the relationship.
- **FR-005**: Every delegated read, change, notification and retry must respect current enablement, identity, grant, principal ownership and effective level. Removal or departure immediately ends access across open sessions, inbox, menus, message actions and queued deliveries. Level reductions immediately withdraw affected privileges.
- **FR-006**: Show Assistant Inbox at `/assistant` only to users serving at least one active principal. Default to all principals and Needs action (unconfirmed requests). Include today, upcoming bookings and recent cancellations, principal name and avatar per row, multi-principal selection, status and date range filters.
- **FR-007**: At every level allow viewing bookings and performing Confirm, Decline with reason, Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show inline and in acting-as Bookings. Preserve existing booking eligibility, required inputs and attendee notifications. Reject actions on unrelated bookings.
- **FR-008**: Each inbox principal's Calendar tab must open the Availability Troubleshooter week view even at Bookings level, read-only from this tab. Match the principal's free and busy times. Across all surfaces disclose only busy intervals for personal calendar events, excluding titles, participants, locations, notes and other details.
- **FR-009**: The avatar's Act as menu must offer only current direct principals. Switching between them or back to self requires no sign-out. Every delegated page must show a coloured banner naming the principal, effective level and Switch back.
- **FR-010**: Reuse existing pages. Bookings shows only Bookings in the sidebar. Bookings & availability adds Availability and editing schedules, date overrides, holidays, travel schedules and out-of-office entries. Full calendar management adds Event Types (create, edit, hide, reorder) and Settings → Calendars (choose connected calendars for conflict checks).
- **FR-011**: Hide all other sections and redirect direct visits outside scope to the principal's Bookings → Upcoming. Independently deny all unlisted operations, including account security changes, calendar connection changes, administration and further delegation. Never expose Settings → Assistants while acting as someone else.
- **FR-012**: During joining and later, assistants must control each grant's chat destination, daily email digest (on by default) and event selections for requests, cancellations and reschedules. Send selected events to each eligible assistant's configured channel and summarize selected events daily at 07:00 assistant local time. Use existing instance email templates and sender.
- **FR-013**: Support Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON receivers, including approved internal names and addresses. Protect stored destination secrets. Follow redirects only to permitted destinations. Apply identical restrictions to immediate synthetic samples and live messages. Show the configuring assistant the sample response status and safely displayed body with secrets removed. Retry transient delivery failures with increasing delays for up to three total attempts over ten minutes.
- **FR-014**: Chat and digest entries must include principal, event type, principal-local date, time and zone, attendee name and email, and only answers marked for notifications. Include existing Reschedule and Cancel management links. Pending requests must offer one-click Accept and Decline without a fresh sign-in where the acting assistant can be verified. Apply only one decision per pending request and preserve individual attribution in shared channels.
- **FR-015**: Booking history must record the assistant as actor for inbox decisions and the principal as actor with the assistant identified separately in acting-as mode. Preserve principal ownership and show “by Maria Costa (assistant)” or equivalent for every delegated booking action, including verified message decisions. Attendee emails must name the assistant acting on behalf of the principal. Assistant activity must show only that principal's delegated booking history for the last 90 days.
- **FR-016**: Record invitation, joining, switching, revocation and delivery outcomes including delivery status and elapsed time without secrets or message contents. Report weekly grants created, acceptance split by link and code, daily inbox actions per assistant, proportion of confirmations from chat and time from request to confirmation before and after rollout.

### Key Entities *(include if feature involves data)*

- **Delegation** connects one principal to at most one accepting assistant, with invitation address, label, level, creation, expiry, acceptance and ending dates. Pending becomes active, expired or revoked. Active becomes revoked or left. A fresh invitation is required after ending.
- **Notification preferences** belong to the assistant for one delegation and describe the private destination, selected events and digest choice.
- **Booking activity** associates a principal-owned booking with the actual assistant, action, time and channel. It survives withdrawal of access.
- **Instance policy** defines enablement and the two limits shared by all principals.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of beta onboarding pairs with both users signed in complete a grant in under 60 seconds from Add assistant, without sharing passwords or changing two-factor settings.
- **SC-002**: In a 14-principal reception exercise, staff can decide all 14 pending requests from one list with zero account switches and no unrelated bookings.
- **SC-003**: Beta partners reduce median request-to-confirmation time by at least 50% across the first four beta weeks compared with the preceding four weeks for the same principals.
- **SC-004**: Across all levels and entry points, every tested out-of-scope or post-removal attempt is denied, no personal event details appear and every successful delegated booking change identifies the correct assistant in history and any attendee email.
- **SC-005**: At least four of five beta assistants can independently identify whose calendar they are managing, explain their permissions and return to their own account without help.

## Assumptions

- V1 covers individual web accounts only. Bulk confirmation, creating bookings on behalf of others, event-specific exclusions and configurable digest times are deferred. No organizations, Teams membership, shared event types, round-robin, API-key delegation or page redesign. Microsoft Teams remains a chat destination.
- Pending invitations reserve capacity. Lower count limits block additions until capacity returns without evicting existing assistants. Lower level ceilings cap existing and pending grants immediately. Disabling suspends grants while invitation expiry continues.
- Recent means the past seven days. All three notification categories start selected. Digests combine eligible events since the previous daily cutoff and skip empty days.
- Shared organizer links cannot establish who clicked. Individual attribution and withdrawal take precedence over unconditional signed-out decisions. Use verified chat identity or an existing signed-in identity, otherwise require sign-in before deciding. Message declines use the existing one-click behavior without an inbox reason prompt.
- Internal chat requires operator approval of destinations, including redirect targets. Assistants are responsible for choosing channels whose members may receive attendee information. Already delivered copies cannot be recalled.
- Delivery depends on the instance mail sender and reachable chat services. Scheduling depends on existing booking rules, calendar availability and history. The onboarding threshold, comparison windows and usability sample are proposed beta acceptance measures.
