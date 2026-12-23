# Feature Specification: Assistant Access

**Feature Branch**: Not specified

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: PRD “Assistant Access — let someone else run your calendar” (approved for build; beta target 2027-02-15, GA target 2027-03-29).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite and onboard an assistant (Priority: P1)

A principal invites another Cal.diy user to help manage their calendar, selects an access level, and optionally labels the relationship. The assistant can join through the invitation link while signed in or by entering the six-digit code the principal shares with them. The assistant uses their own account and can serve more than one principal.

**Why this priority**: Delegation is the foundation for every other Assistant Access journey and removes the need to share passwords or weaken two-factor authentication.

**Independent Test**: A principal can invite a second user at a chosen access level; that user can join by link or code and see the resulting delegation without using the principal's credentials.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and the principal is within the instance's delegation limit, **When** they invite an email address and select an access level, **Then** a pending invitation is created, an invitation email is sent, and a six-digit join code is shown to the principal.
2. **Given** a pending invitation, **When** a signed-in user opens its invitation link, **Then** that user can accept the invitation even if their Cal.diy sign-in address differs from the invited address.
3. **Given** a pending invitation, **When** a signed-in user enters its join code, **Then** the delegation becomes active for that user and the principal receives an email confirming who joined and at what level.
4. **Given** a pending invitation that has not been accepted, **When** 14 days pass, **Then** it expires and can no longer be accepted; before expiry the principal can resend or cancel it.

---

### User Story 2 - Manage requests across principals in one inbox (Priority: P1)

An assistant who serves one or more principals opens Assistant Inbox and reviews requests needing action, today's and upcoming bookings, and recent cancellations in one place. They can filter by principal, status, and date, and take the booking actions allowed by each delegation without switching accounts.

**Why this priority**: The combined inbox directly addresses the high-volume front-desk workflow and lets assistants manage many calendars without repeatedly signing in and out.

**Independent Test**: Give an assistant active delegations to multiple principals with different booking states and access levels; verify that the inbox combines the records, filters them, and only offers permitted actions for each principal.

**Acceptance Scenarios**:

1. **Given** an assistant has active delegations to multiple principals, **When** they open Assistant Inbox, **Then** they see the eligible requests, today's and upcoming bookings, and recent cancellations across those principals, with each row identifying its principal.
2. **Given** the inbox contains bookings for multiple principals, **When** the assistant filters by principal, status, or date range, **Then** only matching rows remain; the default view includes all principals and items needing action.
3. **Given** an assistant has permission to manage a booking, **When** they confirm, decline with a reason, reschedule, request a reschedule, cancel, add guests, change location, or mark it as a no-show, **Then** the selected action is applied and the action is attributed to the assistant.
4. **Given** an assistant's access level does not allow a particular action, **When** they view that booking in the inbox, **Then** that action is unavailable.
5. **Given** the assistant has no active delegations, **When** they access Assistant Inbox, **Then** no principals' booking information is exposed.

---

### User Story 3 - Act as a principal within granted access (Priority: P1)

An assistant chooses a principal from the account menu and works in Cal.diy's regular screens as that principal, subject to the selected access level. The assistant can switch between principals or return to their own account without signing out.

**Why this priority**: Some calendar work requires the principal's existing screens and settings, while the assistant still needs a separate identity for accountability.

**Independent Test**: For each access level, enter acting-as mode and verify the permitted sections and actions; then attempt a restricted page directly and verify it returns to the principal's upcoming bookings.

**Acceptance Scenarios**:

1. **Given** the assistant has an active delegation, **When** they choose to act as that principal, **Then** Cal.diy shows a clear banner naming the principal, the access level, and a way to switch back.
2. **Given** an assistant is acting as a principal, **When** they switch to another principal or back to their own account, **Then** the selected account context changes without requiring sign-out.
3. **Given** Bookings access, **When** the assistant acts as the principal, **Then** they can see and manage bookings, but cannot manage availability or event types.
4. **Given** Bookings & availability access, **When** the assistant acts as the principal, **Then** they can also manage schedules, date overrides, holidays, travel schedules, and out-of-office entries, but cannot manage event types or connected-calendar conflict settings.
5. **Given** Full calendar management access, **When** the assistant acts as the principal, **Then** they can also create, edit, hide, and reorder event types and choose which connected calendars are checked for conflicts.
6. **Given** an assistant opens a page outside their access level directly, **When** the page is requested, **Then** they are redirected to the principal's upcoming bookings; Settings → Assistants is not available while acting as a principal.
7. **Given** an assistant acts as a principal, **When** they take an action, **Then** booking history and attendee-facing messages identify the assistant and make clear that the action was on behalf of the principal.

---

### User Story 4 - Receive and act on chat notifications (Priority: P2)

An assistant configures notification preferences for a principal and can receive booking notifications in a supported team chat channel, as a daily email digest, or both. For a request needing confirmation, an authorized recipient can accept or decline directly from the message.

**Why this priority**: Chat delivery meets teams where they coordinate work and is essential for design partners whose staff rely on internal chat channels.

**Independent Test**: Configure an assistant's channel and event preferences, generate each selected booking event, and verify delivery content and available actions; use the sample-message flow to inspect the chat server's response.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the assistant configures preferences, **Then** they can choose a supported chat channel and webhook, daily digest email on or off, and notifications for new requests, cancellations, and reschedules.
2. **Given** a configured chat channel and an enabled event preference, **When** the corresponding booking event occurs, **Then** the assistant receives a message with principal and event details, attendee details, the principal's local date and time, and only booking-question answers designated for notifications.
3. **Given** a booking request needs confirmation, **When** a recipient selects Accept or Decline in its chat message, **Then** the request is confirmed or declined without requiring a Cal.diy sign-in.
4. **Given** a chat notification includes a booking, **When** the recipient follows its reschedule or cancel link, **Then** they reach the existing booking management flow for that booking.
5. **Given** a webhook URL is configured, **When** the assistant sends a sample message, **Then** the result shows the HTTP status and response body, and delivery follows redirects, including for self-hosted internal chat services.
6. **Given** the assistant has enabled the daily digest, **When** the daily delivery time arrives, **Then** they receive a digest for the principals they serve in the assistant's local time zone.

---

### User Story 5 - Review, change, or end a delegation (Priority: P1)

A principal reviews active assistants and pending invitations, sees each assistant's access level, label, start date, and recent activity, and can change access, update a label, or remove an assistant. An assistant can also leave a delegation from their own settings.

**Why this priority**: Principals need ongoing control over access, and access must end promptly when work relationships change.

**Independent Test**: Change an assistant's access level, then remove them; verify the allowed capabilities update and all access through the ended delegation is denied.

**Acceptance Scenarios**:

1. **Given** a principal has assistants and pending invitations, **When** they open Settings → Assistants, **Then** they can review those entries, including active access level and label, assistant-since date, last activity, and pending invitation join codes.
2. **Given** an active delegation, **When** the principal changes its level or label, **Then** the updated level or label applies to subsequent use of the delegation.
3. **Given** an active delegation, **When** the principal removes the assistant, **Then** the assistant immediately loses access to the principal's inbox data and acting-as mode, future notifications stop, and the assistant receives an email.
4. **Given** an active delegation, **When** the assistant chooses Leave, **Then** the delegation ends and the principal no longer appears in the assistant's inbox or account-switch menu.
5. **Given** either account is deleted or locked, **When** that account state takes effect, **Then** the related delegation ends.
6. **Given** an assistant has performed booking actions for a principal, **When** the principal reviews Assistant Activity, **Then** they can see the last 90 days of relevant activity and identify the assistant responsible.

---

### User Story 6 - Check a principal's schedule while planning (Priority: P2)

An assistant opens a principal's Calendar tab in Assistant Inbox to see the principal's week and identify free time before proposing a reschedule. Personal calendar details remain private; assistants see busy time rather than event details.

**Why this priority**: Seeing a shared view of availability helps assistants and principals coordinate reschedules while preserving personal calendar privacy.

**Independent Test**: With a principal who has both busy and free periods, open the Calendar tab as an assistant and verify the week view matches the availability view while hiding private event details.

**Acceptance Scenarios**:

1. **Given** an assistant has an active delegation, **When** they open that principal's Calendar tab, **Then** they see the principal's week view in the availability troubleshooter.
2. **Given** the principal has personal calendar events, **When** an assistant views their availability, **Then** busy periods are visible without exposing event titles or other personal event details.

---

### User Story 7 - Enable and limit Assistant Access for an instance (Priority: P2)

An instance administrator enables Assistant Access and sets the maximum access level and maximum number of assistants a principal may have. Once enabled, all users on the instance can invite assistants and join invitations.

**Why this priority**: Administrators need an instance-level rollout and a way to set delegation boundaries before users adopt the feature.

**Independent Test**: Enable the feature, set limits, and verify that users can create delegations within those limits but cannot exceed them.

**Acceptance Scenarios**:

1. **Given** Assistant Access is disabled, **When** a user opens the application, **Then** Assistant Access workflows are unavailable.
2. **Given** an administrator enables Assistant Access, **When** users on the instance open their settings, **Then** they can invite assistants or join with a code.
3. **Given** an administrator sets a maximum access level or assistant count, **When** a principal creates or updates a delegation, **Then** the selected access and number of active assistants cannot exceed the configured limits.
4. **Given** no custom limits have been set, **When** principals create delegations, **Then** the maximum grantable level is Full calendar management and each principal can have up to 10 assistants.

### Edge Cases

- A pending invitation is resent: its prior join code is no longer usable, the new code remains unique among pending invitations, and its pending period follows the invitation's original 14-day expiry unless it has expired and a new invitation is created.
- A person accepts an invitation after signing in with an address different from the invited address; the signed-in account becomes the assistant.
- Two assistants use the same shared chat channel; each receives only notifications for their own active delegations and selected event types.
- The same assistant serves many principals; inbox filters and row actions remain scoped to the principal and access level for each row.
- A principal revokes or an assistant leaves while an action or notification link is being used; any action initiated after the delegation has ended is denied, and future notifications are stopped.
- A principal reaches the instance's assistant limit or tries to grant a level above the administrator's maximum; the change is rejected with an explanation and no partial delegation is created.
- A booking is marked private or otherwise excluded from personal calendar details; assistants see only its busy interval in availability views.
- A chat server is unreachable, rejects the message, or returns an error in its response body; the assistant can see sample-send results, and ordinary delivery attempts do not change the booking's state.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The instance administrator MUST be able to enable or disable Assistant Access for the instance.
- **FR-002**: The instance administrator MUST be able to set a maximum grantable access level and maximum number of assistants per principal; defaults MUST allow Full calendar management and 10 assistants.
- **FR-003**: A principal MUST be able to invite another user by email, choose one of the three access levels, optionally set a label, and have an invitation sent to the entered address.
- **FR-004**: Each pending invitation MUST provide an invitation link and a six-digit numeric join code. The principal MUST be able to resend or cancel a pending invitation.
- **FR-005**: An invitation link or join code MUST be redeemable by a signed-in Cal.diy user, even when their account email differs from the invitation email. An unauthenticated recipient MUST be able to sign in or register and return to the invitation.
- **FR-006**: A pending invitation MUST expire after 14 days. Resending MUST regenerate its join code, and a canceled or expired invitation MUST NOT be accepted.
- **FR-007**: An assistant MUST retain their own account and be able to hold active delegations from multiple principals; a principal MUST be able to delegate to multiple assistants within the instance limit.
- **FR-008**: A newly active delegation MUST notify the principal by email with the assistant's identity and granted access level.
- **FR-009**: The assistant MUST be able to set per-principal chat notification, daily digest, and event-type preferences for new requests, cancellations, and reschedules.
- **FR-010**: An assistant with at least one active delegation MUST have an Assistant Inbox showing that assistant's eligible requests, today's and upcoming bookings, and recent cancellations for all served principals.
- **FR-011**: The inbox MUST support filtering by principal, status, and date range, and default to all principals and items needing action.
- **FR-012**: Inbox rows MUST identify their principal. Actions MUST be available only when permitted by the assistant's access level for that principal.
- **FR-013**: For permitted bookings, inbox actions MUST include confirming, declining with a reason, rescheduling, requesting a reschedule, canceling, adding guests, changing location, and marking a no-show.
- **FR-014**: Inbox actions MUST be attributed to the assistant in booking history and attendee-facing messages.
- **FR-015**: An assistant MUST be able to enter and exit acting-as mode for any principal with an active delegation and switch among those principals without signing out.
- **FR-016**: Acting-as mode MUST visibly identify the principal and access level and provide a way to switch back.
- **FR-017**: Bookings access MUST permit viewing and managing bookings only; Bookings & availability MUST additionally permit managing schedules, date overrides, holidays, travel schedules, and out-of-office entries; Full calendar management MUST additionally permit managing event types and connected calendars used for conflict checking.
- **FR-018**: Pages and actions outside the assistant's granted level MUST be unavailable in acting-as mode. Direct access to a restricted page MUST return the assistant to the principal's upcoming bookings. Settings → Assistants MUST not be available in acting-as mode.
- **FR-019**: Acting-as actions MUST identify the assistant in the booking history and attendee-facing messages as acting on behalf of the principal.
- **FR-020**: Assistant Inbox MUST provide a Calendar tab for each served principal that displays a week of availability in the same view used by the availability troubleshooter.
- **FR-021**: Assistant availability views MUST show when the principal is busy without exposing private calendar event details.
- **FR-022**: The assistant MUST be able to configure chat delivery using a supported chat webhook or a generic JSON webhook, including self-hosted services reachable on internal networks.
- **FR-023**: The assistant MUST be able to send a sample notification and see the resulting HTTP status and response body. Chat delivery MUST follow redirects.
- **FR-024**: Eligible chat notifications and daily digest entries MUST include the principal, event type, date and time in the principal's time zone, attendee name and email, and booking-question answers marked for notification display.
- **FR-025**: A notification for a request needing confirmation MUST provide one-click Accept and Decline actions without requiring sign-in, plus links to the existing reschedule and cancel flows when applicable.
- **FR-026**: A daily digest MUST be delivered at 07:00 in the assistant's time zone when enabled.
- **FR-027**: A principal MUST be able to view active assistants and pending invitations, including each active assistant's level, label, start date, last activity, and each pending invitation's join code.
- **FR-028**: A principal MUST be able to change an active assistant's access level or label, or remove the assistant.
- **FR-029**: A principal's removal of an assistant, or an assistant's decision to leave, MUST immediately end the delegation: subsequent access and actions MUST be denied, future notifications and digests MUST stop, and the principal MUST disappear from the assistant's inbox and acting-as choices. Removal MUST notify the assistant by email.
- **FR-030**: Deleting or locking either account MUST end its related delegations.
- **FR-031**: A principal MUST be able to review the last 90 days of booking-history activity attributable to their assistants.
- **FR-032**: Personal calendar event details MUST remain private to the principal; availability shared with an assistant MUST reveal busy periods only.
- **FR-033**: Assistant Access MUST NOT provide organization management, shared event types, round-robin scheduling, or booking creation on a principal's public booking page.

### Key Entities *(include if feature involves data)*

- **Principal**: The user who owns the calendar and grants another user access to it.
- **Assistant**: A regular user who can manage one or more principals' calendars while retaining their own account and calendar.
- **Delegation**: The relationship between a principal and assistant, including invitation state, granted access level, optional label, notification preferences, start and end dates, and lifecycle state.
- **Booking**: A scheduled event or booking request belonging to a principal, with status, attendee information, and history of actions taken by the principal or assistant.
- **Availability**: The principal's available and busy time, with personal calendar details hidden from assistants.
- **Notification preference**: The assistant's per-principal choices for chat delivery, daily digest, and which booking events trigger messages.
- **Assistant activity**: Booking-history entries connected to a principal's assistants, with the responsible assistant identifiable.
- **Instance limits**: Administrator-controlled feature availability, maximum grantable access level, and maximum assistants per principal.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can create an assistant invitation, choose an access level, and receive a join code in under one minute.
- **SC-002**: An assistant serving 14 principals can review their pending requests and upcoming bookings from one inbox without changing account sessions.
- **SC-003**: At least 50% less time is required to confirm booking requests for beta design partners compared with their pre-rollout baseline.
- **SC-004**: 100% of assistant actions in booking history and attendee-facing messages identify the assistant; acting-as actions also identify the principal they acted for.
- **SC-005**: On the first access attempt after a delegation is ended, the former assistant cannot view or change the principal's bookings, availability, or settings, and no further notifications are delivered for that delegation.
- **SC-006**: Assistant availability views expose busy periods but reveal zero private calendar event titles or details.
- **SC-007**: An assistant can accept or decline an eligible request from a configured chat notification without signing in to Cal.diy.
- **SC-008**: At least 95% of principals in usability evaluation can complete invitation and access-level setup correctly on their first attempt in under one minute.

## Assumptions

- Assistant Access is disabled by default and is available to all users on an instance once an administrator enables it.
- Invitation links and join codes identify the pending invitation, but the signed-in user who redeems either method becomes the assistant even when their account email differs from the invitation address.
- There is one active delegation between a given principal and assistant. An assistant may serve many principals, and a principal may have multiple assistants, subject to the instance limit.
- The invitation's 14-day expiry is measured from creation; resending regenerates the join code but does not extend the original expiry. A new invitation is required after expiry.
- Chat notification and daily digest preferences are set separately for each principal. The digest time is fixed at 07:00 in the assistant's local time zone for v1.
- Assistant-specific hiding of selected event types is out of scope for v1; the three access levels define the available scope.
- Bulk inbox actions and creation of new bookings on a principal's behalf from their booking page are out of scope for v1.
- A chat action link is scoped to the active delegation that received it. If the delegation ends before the link is used, the action is denied, preserving immediate revocation while retaining sign-in-free chat actions.
- Internal chat hostnames and addresses are valid destinations because supported chat services may only be reachable on an organization's network.
- The 95% first-attempt setup rate in SC-008 is a proposed usability evaluation target because the PRD defines a one-minute setup goal but no usability pass rate.
- The existing Cal.diy booking, reschedule, cancellation, availability, email, and identity experiences remain the user-facing basis for assistant workflows.
- Beta is targeted for 2027-02-15 with Northgate Physiotherapy, Halvorsen & Bjerke, and Lumen Research Lab; general availability is targeted for v6.4 on 2027-03-29.
