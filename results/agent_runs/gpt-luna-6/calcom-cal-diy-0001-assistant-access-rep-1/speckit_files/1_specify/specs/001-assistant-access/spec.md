# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: Approved product requirements for Assistant Access, enabling a principal to delegate calendar management to one or more assistants.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite and onboard an assistant (Priority: P1)

A principal invites a person to help manage their calendar, chooses the access they may have, and can get them started whether the invitation email arrives or not. An assistant can serve several principals while continuing to use their own Cal.diy account.

**Why this priority**: Delegation is the foundation of the feature and removes the need to share passwords or weaken account security.

**Independent Test**: A principal invites an assistant, and the assistant accepts by invitation link or join code and can see the new delegation.

**Acceptance Scenarios**:

1. **Given** Assistant Access is available and a principal has room under the instance limit, **When** they invite an assistant with an access level, **Then** the invitation appears as pending, has a 6-digit join code, and an invitation email is sent.
2. **Given** an invited person opens the link while signed in as a Cal.diy user whose email differs from the invitation address, **When** they accept, **Then** that signed-in account becomes the assistant and the principal is notified.
3. **Given** an assistant has a join code, **When** they enter it while signed in, **Then** they join the delegation without needing to receive or use the invitation email.
4. **Given** an invitation is pending, **When** 14 days pass without acceptance, **Then** it expires and can no longer be accepted; the principal can resend or cancel it before then.
5. **Given** an assistant serves multiple principals, **When** they use their account, **Then** their own calendar and account remain separate from each principal's calendar.

---

### User Story 2 - Manage bookings for several principals from one inbox (Priority: P1)

An assistant handles requests and upcoming bookings for all principals they serve from one Assistant Inbox, without repeatedly switching accounts.

**Why this priority**: A unified work queue directly addresses the central need of assistants supporting multiple calendars.

**Independent Test**: Give an assistant active delegations to two principals with bookings in different states; verify that the assistant can filter and perform the allowed booking actions from one list, with each row identifying its principal.

**Acceptance Scenarios**:

1. **Given** an assistant has active delegations, **When** they open Assistant Inbox, **Then** it shows unconfirmed requests, today's and upcoming bookings, and recent cancellations for those principals, with the principal identified on each row.
2. **Given** the inbox contains bookings for multiple principals, **When** the assistant filters by principal, status, or date range, **Then** only matching bookings are shown; by default all principals and items needing action are selected.
3. **Given** an assistant has permission for a booking, **When** they confirm, decline with a reason, reschedule, request a reschedule, cancel, add guests, change location, or mark a no-show, **Then** the selected action is performed and reflected in booking history and attendee communications as an action by that assistant on behalf of the principal.
4. **Given** an assistant's access level does not permit an action, **When** they view or attempt to act on that booking, **Then** that action is unavailable and cannot be completed.
5. **Given** an assistant has a delegation to a principal, **When** they view that principal's Calendar tab, **Then** they can see the week schedule and free/busy information needed to discuss rescheduling, but not the contents of private calendar events.

---

### User Story 3 - Act as a principal within the granted access level (Priority: P1)

When the inbox is not enough, an assistant switches into a principal's workspace to use the familiar calendar pages and tools available at their assigned access level.

**Why this priority**: Acting as a principal enables the full range of delegated calendar work without sharing credentials or creating a separate set of assistant-only pages.

**Independent Test**: Assign each access level in turn, switch into the principal's workspace, and verify available pages, permitted actions, prohibited direct routes, and switching back to the assistant's own account.

**Acceptance Scenarios**:

1. **Given** an assistant has an active delegation, **When** they choose that principal from Act as, **Then** the principal's workspace opens with a visible acting-as banner that identifies the principal and access level.
2. **Given** the assistant is acting as a principal, **When** they switch to another principal or back to their own account, **Then** the change takes effect without signing out.
3. **Given** the assistant has Bookings access, **When** they act as the principal, **Then** they can use booking management and cannot access availability, event types, or calendar settings.
4. **Given** the assistant has Bookings & availability access, **When** they act as the principal, **Then** they can manage bookings, schedules, date overrides, holidays, travel schedules, and out-of-office entries, but cannot manage event types or calendar conflict settings.
5. **Given** the assistant has Full calendar management access, **When** they act as the principal, **Then** they can also create, edit, hide, and reorder event types and choose calendars checked for conflicts.
6. **Given** the assistant opens a page that is outside their access level, including Settings → Assistants, **When** the page is requested directly, **Then** they are returned to the principal's Bookings → Upcoming page and cannot perform the restricted action.
7. **Given** a delegation is no longer active, **When** the assistant tries to act as that principal, **Then** access is denied.

---

### User Story 4 - Receive booking notifications in a chat channel (Priority: P2)

An assistant chooses how to be notified about a principal's booking changes and can receive notifications in a supported team chat channel, including a self-hosted service reachable by the Cal.diy instance.

**Why this priority**: Chat notifications let assistants respond where their team coordinates, including shared reception channels.

**Independent Test**: Configure an assistant's channel and event preferences, send a sample message, then trigger each selected booking event and verify the notification content and available actions.

**Acceptance Scenarios**:

1. **Given** an assistant is active for a principal, **When** they set their notification preferences, **Then** they can select a supported chat destination, turn the daily email digest on or off, and choose notifications for new requests, cancellations, and reschedules.
2. **Given** an assistant has configured a chat destination, **When** they request a sample message, **Then** they see whether delivery succeeded, including the response status and message returned by that destination.
3. **Given** an assistant is subscribed to a booking event, **When** that event occurs for the principal, **Then** the configured chat destination receives a message with the principal, event type, time in the principal's time zone, attendee details, and only question answers designated for notifications.
4. **Given** a request needs confirmation, **When** the assistant receives its chat notification, **Then** it provides one-click Accept and Decline actions; the notification also provides links to the existing reschedule and cancellation flows when relevant.
5. **Given** a self-hosted chat destination is reachable from the Cal.diy instance, **When** a notification is sent, **Then** the destination can receive it even when it uses an internal hostname or address and redirects the request.
6. **Given** an assistant has enabled the daily digest, **When** the daily digest is sent, **Then** it includes relevant booking updates at 07:00 in the assistant's time zone.

---

### User Story 5 - Review, change, and end delegations (Priority: P2)

A principal manages who can help, what they can do, and can review recent activity. An assistant can leave a delegation when they no longer provide help.

**Why this priority**: Clear control and accountability protect the principal's calendar and make the delegation relationship manageable over time.

**Independent Test**: Create a delegation, change its access level and label, inspect activity, revoke it, and verify the assistant loses delegation-based access; separately verify an assistant can leave.

**Acceptance Scenarios**:

1. **Given** a principal has pending invitations or active assistants, **When** they open Settings → Assistants, **Then** they see invitation codes and invitation status, and active assistants' access level, label, start date, and last activity.
2. **Given** a principal has an active assistant, **When** they change the access level or label, **Then** the updated value applies to subsequent delegated work.
3. **Given** a principal removes an assistant, **When** the removal completes, **Then** the assistant immediately loses inbox and acting-as access, disappears from the principal's Act as choices, stops receiving future notifications and digests for that principal, and receives an email notice.
4. **Given** an assistant no longer wants to help a principal, **When** they choose Leave from their own assistant settings, **Then** that delegation ends and the principal is notified as appropriate.
5. **Given** a principal or assistant account is deleted or locked, **When** that account becomes unavailable, **Then** its active and pending delegations end and cannot be used.
6. **Given** a principal reviews Assistant activity, **When** they select the activity view, **Then** they can see the last 90 days of booking actions by their assistants, with the acting assistant identified.
7. **Given** an assistant performs an action through the inbox or while acting as a principal, **When** the principal or attendee reviews booking history or receives an email, **Then** the action is attributed to the assistant and identifies the principal on whose behalf it was taken.

---

### User Story 6 - Control Assistant Access for the instance (Priority: P3)

An instance administrator decides whether Assistant Access is available and sets instance-wide limits on the level and number of assistants a principal may grant.

**Why this priority**: Instance controls let self-hosted administrators roll out delegation in line with local needs and policy.

**Independent Test**: Disable and enable the feature, configure limits, and verify user invitations and assigned access levels respect those controls.

**Acceptance Scenarios**:

1. **Given** Assistant Access is disabled by the instance administrator, **When** a user opens the feature's entry points, **Then** they cannot create or accept delegations.
2. **Given** Assistant Access is enabled, **When** a principal invites an assistant, **Then** the principal cannot grant a higher level or exceed the configured assistant limit; defaults are Full calendar management and 10 assistants per principal.

## Edge Cases

- A join code is entered after its invitation has expired, been cancelled, or already been accepted; the user is told it is no longer valid and no delegation is created.
- A principal resends a pending invitation; the refreshed invitation remains associated with the pending request, its join code changes so that the old code is no longer usable, and its 14-day acceptance period restarts.
- A user attempts to accept the same invitation more than once, or an active delegation already exists between the same principal and assistant; the system avoids creating a duplicate active delegation and explains the current state.
- The feature's instance limit is reached, or the configured maximum level is below the level requested; the principal is told what limit prevents the invitation or change. Pending invitations count toward the maximum assistant limit so concurrent invitations cannot exceed it.
- An assistant has different access levels for different principals; inbox actions and acting-as pages enforce the level for the relevant principal on every interaction.
- A principal revokes or changes access while the assistant has a page open; subsequent interactions use the new delegation status and level.
- A delegation ends while an assistant has a page or inbox open; the assistant cannot continue using that delegation after it ends.
- A booking notification or digest is requested for an event the assistant did not subscribe to; no notification for that event is sent.
- A configured chat destination is unreachable or returns an error; the assistant can see a delivery failure when sending a sample message, and booking actions remain available in Cal.diy.
- A busy block comes from a private connected calendar; assistants see only availability and do not see the event title, details, or attendees.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow an instance administrator to enable or disable Assistant Access for the instance.
- **FR-002**: The system MUST allow an instance administrator to set the maximum access level principals can grant and the maximum assistants per principal, with defaults of Full calendar management and 10 assistants.
- **FR-003**: The system MUST allow a principal to invite an assistant by email, choose an access level up to the instance maximum, and optionally set a label.
- **FR-004**: The system MUST provide each pending invitation with an invitation link and a 6-digit numeric join code, and allow the principal to resend or cancel the invitation.
- **FR-005**: The system MUST expire unaccepted invitations after 14 days and reject expired, cancelled, or already-used invitations and codes.
- **FR-006**: The system MUST allow an invitation to be accepted by a signed-in Cal.diy user even when that user's account email differs from the invitation email; a user who is not signed in must be able to sign in or create an account and return to acceptance.
- **FR-007**: The system MUST notify the principal by email when an invitation is accepted and notify the assistant when a delegation is removed.
- **FR-008**: The system MUST allow an assistant to maintain separate notification preferences for each principal they assist, including chat destination, daily digest on/off, and whether to be notified about new requests, cancellations, and reschedules.
- **FR-009**: The system MUST provide an Assistant Inbox to users with at least one active delegation, showing their eligible principals' unconfirmed requests, today's and upcoming bookings, and recent cancellations in one place.
- **FR-010**: The system MUST identify the principal for each inbox item and allow filtering by one or more principals, booking status, and date range; the default view MUST include all principals and items needing action.
- **FR-011**: The system MUST provide the inbox actions that are allowed by the assistant's access level for that principal: confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location, and mark no-show.
- **FR-012**: The system MUST let an assistant view a principal's week schedule and free/busy information for rescheduling while keeping private calendar event details hidden.
- **FR-013**: The system MUST allow an assistant to switch between their own account and any principal for whom they have an active delegation, without signing out, and MUST visibly identify the active principal and access level while acting as them.
- **FR-014**: The system MUST enforce the selected access level in acting-as mode. Bookings grants booking management; Bookings & availability adds schedule, override, holiday, travel, and out-of-office management; Full calendar management additionally grants event type management and choosing which connected calendars are checked for booking conflicts.
- **FR-015**: The system MUST hide pages outside an assistant's access level and return direct requests for restricted pages to the principal's Bookings → Upcoming page. Settings → Assistants MUST not be available in acting-as mode.
- **FR-016**: The system MUST allow a principal to view active assistants and pending invitations, change an assistant's access level and label, and remove an assistant.
- **FR-017**: The system MUST allow an assistant to leave a delegation from their own assistant settings.
- **FR-018**: The system MUST end a delegation when either account is deleted or locked, and MUST immediately end delegation-based access after removal or leaving.
- **FR-019**: The system MUST stop future chat notifications and digests for a delegation when it ends.
- **FR-020**: The system MUST provide a principal with the last 90 days of booking activity attributable to their assistants.
- **FR-021**: The system MUST attribute every assistant action in booking history and attendee communications to the assistant and identify the principal on whose behalf it was taken.
- **FR-022**: The system MUST send selected booking notifications to the assistant's configured Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, or generic chat destination and include relevant booking information, notification-approved answers, and applicable booking actions.
- **FR-023**: For a booking request requiring confirmation, the system MUST include one-click Accept and Decline actions in chat notifications that work without signing in; it MUST also include the existing reschedule and cancellation links when relevant.
- **FR-024**: The system MUST let an assistant send a sample notification to a configured chat destination and show the returned status and response content.
- **FR-025**: The system MUST deliver the daily digest at 07:00 in the assistant's time zone when enabled.

### Key Entities *(include if feature involves data)*

- **Principal**: A Cal.diy user who owns a calendar and grants an assistant a defined level of access.
- **Assistant**: A Cal.diy user who receives access to one or more principals' calendars while retaining their own separate account.
- **Delegation**: The relationship between a principal and assistant, including its access level, optional label, status, invitation details, and lifecycle dates.
- **Invitation**: A pending request to establish a delegation, accepted through an invitation link or join code and subject to expiration or cancellation.
- **Assistant notification preferences**: Per-principal choices for chat destination, digest email, and booking events that trigger notifications.
- **Assistant activity**: Booking history entries attributable to an assistant, including actions made while acting as a principal.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of principals in usability evaluation can invite an assistant and select an access level in under one minute.
- **SC-002**: At least 90% of assistants who serve multiple principals can locate and act on a pending request for the correct principal from one inbox without changing accounts.
- **SC-003**: For beta partner instances, median time from a booking request arriving to confirmation is reduced by at least 50% compared with the pre-feature baseline.
- **SC-004**: 100% of actions performed through Assistant Access are identifiable in booking history and attendee communications as performed by the assistant on behalf of the principal.
- **SC-005**: In privacy acceptance checks, assistants can determine free/busy availability but cannot retrieve private calendar event titles, descriptions, or attendee details.
- **SC-006**: After a principal removes an assistant, all delegation-based inbox and acting-as attempts are denied immediately, and no later notifications or digests are sent for that delegation.
- **SC-007**: At least 95% of assistants in usability evaluation can complete invitation acceptance by either link or join code without administrator or support intervention.

## Assumptions

- Assistant Access is a web-app capability for users on the same Cal.diy instance; it does not provide organization-wide calendars, shared event types, round-robin scheduling, API-key delegation, or assistant-created bookings from a principal's public booking page.
- Invitation acceptance attaches the delegation to the Cal.diy account signed in when the user accepts, regardless of whether its email matches the invitation address; the invitation cannot be used to attach a second account after it is accepted.
- Bulk confirmation is not included in v1. Assistants act on inbox items individually.
- The maximum assistant limit counts active delegations and pending invitations; a resend restarts the invitation’s 14-day acceptance period.
- The daily digest time is fixed at 07:00 in the assistant's time zone and is not configurable in v1.
- Principals cannot hide selected event types from assistants in v1; event type visibility and management follow the assigned access level.
- The Calendar tab exposes the principal's schedule and busy/free state, but private connected-calendar event details remain private.
- Ending a delegation immediately removes the assistant's account-based access and stops future notifications. Chat action links already delivered follow Cal.diy's existing booking-link validity rules.
- Chat destinations are configured by the assistant separately for each principal; notification delivery and the sample message depend on the destination being reachable from the Cal.diy instance.
- Beta and GA dates are rollout targets from the PRD and do not change the functional scope of this specification.
