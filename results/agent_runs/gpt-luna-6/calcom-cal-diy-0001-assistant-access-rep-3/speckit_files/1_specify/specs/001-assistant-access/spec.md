# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Assistant Access lets one Cal.diy user delegate calendar management to another user on the same instance, with configurable permissions, a combined inbox, acting-as access, notifications, and immediate revocation."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite and join an assistant (Priority: P1)

A principal invites a person to help manage their calendar, selects the level of access, and optionally adds a label to identify the assistant's role. The assistant can join using the invitation link while signed in, or by entering a short join code if the email is delayed or unavailable. The assistant uses their own account and can continue to manage their own calendar.

**Why this priority**: Delegation must be easy to establish without sharing credentials or weakening account security; it is the foundation for all other journeys.

**Independent Test**: A principal can invite a second account, and that account can join by link or code and see the principal among the calendars they assist, with the selected access level.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a principal has room under the instance limit, **When** they invite an email address with an access level, **Then** a pending invitation is created, the address receives an invitation, and the principal can see a six-digit join code.
2. **Given** a signed-in user opens a valid invitation link, **When** they accept it, **Then** they become the assistant even if their account email differs from the invited address, and the principal is notified.
3. **Given** a signed-in user has a valid join code, **When** they enter it, **Then** they join the delegation represented by that code.
4. **Given** an invitation is pending, **When** it reaches 14 days without acceptance, **Then** it expires and cannot be used to join.
5. **Given** an invitation is pending, **When** the principal resends or cancels it, **Then** the invitation remains usable with a refreshed code or can no longer be accepted, respectively.

---

### User Story 2 - Work from one assistant inbox (Priority: P1)

An assistant who serves one or more principals opens the Assistant Inbox to review requests needing action, today's and upcoming bookings, and recent cancellations across those principals. The assistant filters the list and performs permitted booking actions without repeatedly switching accounts.

**Why this priority**: A combined view directly solves the repeated sign-in and account-switching burden for assistants serving several calendars.

**Independent Test**: Give one assistant active delegations to two principals with different access levels and bookings in several states. Confirm the inbox shows both principals, applies filters, and offers only the actions allowed for each row.

**Acceptance Scenarios**:

1. **Given** an assistant has active delegations, **When** they open the Assistant Inbox, **Then** they see requests requiring action by default across all principals, plus options to view today's/upcoming bookings and recent cancellations.
2. **Given** the inbox contains bookings for several principals, **When** the assistant filters by one or more principals, status, or date range, **Then** only matching bookings are shown and each row identifies its principal.
3. **Given** a booking row has an action permitted by that principal's access level, **When** the assistant confirms, declines with a reason, reschedules, requests a reschedule, cancels, adds guests, changes location, or marks a no-show, **Then** the action is completed and attributed to the assistant on behalf of the principal.
4. **Given** the assistant's access level does not permit an action, **When** they view that booking, **Then** the action is not offered and cannot be completed.
5. **Given** a delegation is revoked, **When** the assistant refreshes or uses the inbox, **Then** that principal's bookings and actions are no longer available.

---

### User Story 3 - Act as a principal within granted access (Priority: P1)

An assistant can switch into the account of any principal they actively assist, use the principal's existing calendar pages according to the granted access level, and switch back to their own account or another principal without signing out.

**Why this priority**: Some delegated work requires the existing calendar-management experience beyond the inbox, and should not require shared credentials.

**Independent Test**: For each access level, switch into a principal and verify that permitted pages and actions work, restricted pages are hidden and redirected, and switching back restores the assistant's own account.

**Acceptance Scenarios**:

1. **Given** an assistant has an active delegation, **When** they choose that principal from “Act as,” **Then** they see a clear banner identifying the principal and access level, and can switch back.
2. **Given** the assistant has Bookings access, **When** they act as the principal, **Then** they can manage bookings but cannot access availability, event-type, or calendar settings pages.
3. **Given** the assistant has Bookings & availability access, **When** they act as the principal, **Then** they can also manage schedules, date overrides, holidays, travel schedules, and out-of-office entries, but cannot manage event types or connected calendars.
4. **Given** the assistant has Full calendar management access, **When** they act as the principal, **Then** they can manage bookings, availability, event types, and the principal's conflict-checking calendar choices.
5. **Given** an assistant opens a restricted page directly, **When** access is checked, **Then** they are returned to the principal's Upcoming Bookings page; the assistant-management page is never available while acting as a principal.
6. **Given** an assistant no longer has an active delegation, **When** they try to act as that principal, **Then** the switch is unavailable and access is denied immediately.

---

### User Story 4 - Receive booking notifications in a preferred channel (Priority: P2)

An assistant chooses how to receive updates for each principal they assist, including a supported team-chat webhook, daily digest email, and the booking events that should trigger notifications. They can send a sample message to check the channel setup.

**Why this priority**: Chat notifications let teams act where they already coordinate, while the inbox remains available for a consolidated view.

**Independent Test**: Configure a chat destination and notification preferences for a delegation, send a sample, then cause each selected booking event and verify the assistant receives the expected message and available actions.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the assistant saves notification preferences, **Then** they can choose a supported chat channel, enable or disable the daily digest, and select notifications for new requests, cancellations, and reschedules.
2. **Given** the assistant has configured a chat destination, **When** they send a sample message, **Then** they see whether delivery succeeded and the response information returned by the destination.
3. **Given** the assistant is subscribed to a new booking request, **When** the request is sent to chat, **Then** the message identifies the principal, event, local date and time, attendee, and notification-enabled answers, with one-click Accept and Decline actions and links to manage the booking.
4. **Given** an assistant has enabled the daily digest, **When** the daily delivery occurs, **Then** it summarizes relevant booking activity in the assistant's local time zone.
5. **Given** a principal removes an assistant, **When** a later booking event or digest is due, **Then** no notification is sent for that delegation.
6. **Given** an enabled digest preference, **When** the scheduled delivery time arrives, **Then** the digest is sent at 07:00 in the assistant's time zone.
7. **Given** a request requires confirmation and a chat message includes Accept and Decline actions, **When** a recipient selects either action, **Then** the request is confirmed or declined for the principal without requiring the recipient to sign in.

---

### User Story 5 - Manage, review, and end delegations (Priority: P1)

A principal reviews pending invitations and active assistants, changes access or labels, checks recent assistant activity, and removes access when needed. An assistant can also leave a delegation. Removing or leaving takes effect immediately.

**Why this priority**: Principals need continuing control and visibility over who can access their calendar; assistants also need control over which principals they serve.

**Independent Test**: Create an active delegation, change its access level and label, review attributed activity, then remove it and verify access and notifications stop. Separately verify an assistant can leave.

**Acceptance Scenarios**:

1. **Given** a principal has pending invitations or active assistants, **When** they open Settings → Assistants, **Then** they see each invitation's status and join code and each assistant's access level, label, start date, and recent activity.
2. **Given** an active assistant, **When** the principal changes the access level or label, **Then** the updated permissions or label apply to that delegation.
3. **Given** booking actions were taken by an assistant, **When** the principal reviews assistant activity or booking history, **Then** the acting assistant and principal on whose behalf the action occurred are identifiable.
4. **Given** an active assistant is removed, **When** removal completes, **Then** the assistant immediately loses inbox and acting-as access, pending actions are unavailable, notifications stop, and the assistant is emailed.
5. **Given** an assistant chooses to leave, **When** they confirm leaving, **Then** their access to that principal ends immediately.
6. **Given** either account is deleted or locked, **When** the change takes effect, **Then** the delegation no longer grants access.

---

### User Story 6 - Check a principal's available time (Priority: P2)

An assistant views a principal's week in the Assistant Inbox Calendar tab to identify free time before coordinating a reschedule.

**Why this priority**: A shared view of availability helps assistants and principals coordinate without exposing private calendar details.

**Independent Test**: Compare the assistant's week view with the principal's availability and with a personal calendar viewed by another user; verify free/busy alignment and absence of private event details.

**Acceptance Scenarios**:

1. **Given** an assistant has an active delegation, **When** they open that principal's Calendar tab, **Then** they see a week view of the principal's schedule and availability.
2. **Given** a private or personal calendar contains busy blocks, **When** the assistant views availability, **Then** the blocks show only when the principal is busy and do not reveal their titles or details.

### User Story 7 - Configure instance-wide access limits (Priority: P2)

An instance administrator enables Assistant Access and sets the highest access level and the number of assistants each principal may have. These settings let the instance control whether delegation is available and set consistent boundaries for all users.

**Why this priority**: Instance-wide controls are required to roll out the feature and enforce the limits administrators choose.

**Independent Test**: With Assistant Access disabled, verify users cannot invite or join. Enable it, lower the allowed access level and assistant count, and verify principals cannot exceed either limit.

**Acceptance Scenarios**:

1. **Given** Assistant Access is disabled, **When** a user tries to invite or join an assistant delegation, **Then** the feature is unavailable and no delegation is created.
2. **Given** the administrator enables Assistant Access, **When** users open assistant settings, **Then** principals can invite assistants and signed-in users can join valid invitations.
3. **Given** the administrator sets an access-level maximum or an assistant-count maximum, **When** a principal attempts to grant a higher level or exceed the count, **Then** the change is prevented and the principal is told which limit applies.
4. **Given** the administrator makes the limits less restrictive, **When** a principal makes a new grant or level change within the new limits, **Then** the change can be completed.

## Edge Cases

- A join link or code is expired, canceled, revoked, or invalid; joining is declined with a clear explanation and no access is granted.
- A pending invitation is resent; the previous join code cannot accidentally join the refreshed invitation.
- The principal has reached the instance's assistant limit or the maximum permitted access level; the principal is told what limit prevented the change.
- The same assistant is already active for the principal; a second active delegation is not created.
- A principal changes or revokes access while the assistant has a page open; subsequent actions and navigation use the current access state.
- An assistant has no active delegations; the Assistant Inbox and “Act as” choices are unavailable, while their own calendar remains usable.
- A chat destination is unreachable, redirects, or reports an error in its response; the assistant can see the sample delivery result and normal booking workflows remain available.
- A booking changes or is acted on by someone else after it appears in the inbox; the assistant receives a current-state result and cannot apply an action to stale state.
- An assistant serves many principals; filtering and row-level permissions continue to apply independently for each principal.
- A delegation is pending when either account is locked or deleted; it cannot later become an active grant.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The instance administrator MUST be able to enable or disable Assistant Access for the instance.
- **FR-002**: The instance administrator MUST be able to set the maximum access level principals may grant and the maximum number of assistants per principal; the initial defaults are Full calendar management and 10 assistants.
- **FR-003**: A principal MUST be able to invite another person by email, select an access level, and optionally assign a label.
- **FR-004**: The system MUST provide each pending invitation with an invitation link and a six-digit numeric join code, and allow the principal to resend or cancel the invitation.
- **FR-005**: A signed-in user who opens a valid invitation link or enters its valid code MUST be able to accept the invitation without their account email matching the invited email.
- **FR-006**: The system MUST require sign-in or sign-up before accepting an invitation, then return the user to the invitation they opened.
- **FR-007**: Pending invitations MUST expire after 14 days; resending MUST refresh the join code, and a canceled or expired invitation MUST NOT grant access.
- **FR-008**: The assistant MUST use their own account and MUST be able to assist multiple principals while retaining their own calendar and settings.
- **FR-009**: The principal MUST be able to view pending and active delegations, change an active delegation's access level and label, and remove an assistant.
- **FR-010**: An assistant MUST be able to view the principals they assist and leave any active delegation.
- **FR-011**: The system MUST provide an Assistant Inbox to users with at least one active delegation, consolidating unconfirmed requests, today's and upcoming bookings, and recent cancellations for all principals they assist.
- **FR-012**: The inbox MUST support filtering by one or more principals, booking status, and date range, and default to all principals and items needing action.
- **FR-013**: The inbox MUST offer booking actions supported by the applicable access level: confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location, and mark no-show.
- **FR-014**: Inbox actions MUST be attributable to the assistant and identify the principal on whose behalf they were performed in booking history and attendee communications.
- **FR-015**: An assistant MUST be able to act as an active principal and switch between that principal, other active principals, and their own account without signing out.
- **FR-016**: While acting as a principal, the assistant MUST be limited to the granted access level. Bookings access covers booking management; Bookings & availability also covers schedule, date override, holiday, travel, and out-of-office management; Full calendar management also covers event types and conflict-checking calendar choices.
- **FR-017**: Pages outside the granted access level MUST be hidden from acting-as navigation and direct attempts to open them MUST return the assistant to the principal's Upcoming Bookings page. Assistant delegation management MUST not be accessible while acting as a principal.
- **FR-018**: Personal calendar availability MUST show busy/free information only and MUST NOT expose private event titles or details to assistants.
- **FR-019**: The Assistant Inbox MUST provide each principal with a week-view Calendar tab for reviewing the principal's availability.
- **FR-020**: For each principal, assistants MUST be able to choose a supported team-chat channel or generic webhook destination, enable or disable a daily digest, and choose notifications for new requests, cancellations, and reschedules.
- **FR-021**: The system MUST allow an assistant to send a sample message to a configured chat destination and view the delivery status and response information. Privately hosted chat destinations, including internal hostnames and addresses, MUST be supported.
- **FR-022**: Chat notifications and digest entries MUST identify the principal and booking, include the date and time in the principal's time zone and attendee details, and include only booking-question answers designated to appear in notifications.
- **FR-023**: Notifications for requests needing confirmation MUST provide one-click Accept and Decline actions that can be used without signing in and decide the request for the principal; chat messages MUST also link to the booking's existing reschedule and cancellation management pages.
- **FR-024**: The system MUST send enabled daily digests at 07:00 in the assistant's time zone.
- **FR-025**: Revoking or leaving a delegation MUST immediately remove inbox and acting-as access and stop future chat and digest notifications for that delegation.
- **FR-026**: Deleting or locking either account MUST end any delegation involving that account.
- **FR-027**: The system MUST email the principal when an invitation is accepted and email the assistant when access is removed.
- **FR-028**: The feature MUST be unavailable while disabled by the instance administrator.

### Key Entities *(include if feature involves data)*

- **Principal**: A Cal.diy user who owns the calendar and chooses whether to delegate access.
- **Assistant**: A Cal.diy user who receives access to one or more principals' calendars and continues to use their own account.
- **Delegation**: The relationship between one principal and one assistant, including its state, access level, optional label, start and end dates, and notification preferences.
- **Invitation**: A time-limited pending request to establish a delegation, identified by a link and a short join code.
- **Booking activity**: A booking change or decision with an identifiable actor and, when relevant, the principal on whose behalf the assistant acted.
- **Notification destination**: An assistant's per-principal chat destination and delivery preferences for booking updates and digests.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can invite an assistant, choose an access level, and provide the invitation details in under one minute.
- **SC-002**: An assistant with delegations to multiple principals can find and act on a pending request from one consolidated list without switching accounts.
- **SC-003**: At least 90% of invited assistants in usability evaluation can complete joining by link or code on their first attempt without help.
- **SC-004**: For beta partner booking requests that require confirmation, median time to confirmation decreases by at least 50% compared with the pre-rollout baseline.
- **SC-005**: In access-control evaluation, 100% of attempted actions outside the granted level are prevented, and revoked assistants cannot access the principal's calendar after revocation completes.
- **SC-006**: In privacy evaluation, assistants can identify busy periods but cannot identify private calendar event titles or details.
- **SC-007**: In audit evaluation, 100% of assistant booking actions identify the assistant and the principal in booking history and relevant attendee emails.
- **SC-008**: Assistants who enable a digest receive it at 07:00 in their local time on each scheduled day, and assistants with revoked delegations receive no later notifications for those principals.

## Assumptions

- Assistant Access is an optional instance-level feature, disabled by default; instance administrators enable it and limits apply to every principal on that instance.
- An invitation link or join code is a bearer invitation: any signed-in user who presents it may accept, regardless of account email. Invitation links and codes are valid only while their invitation is pending and unexpired.
- One assistant may serve many principals, and a principal may have multiple assistants, subject to the instance limit. Only one active delegation exists for a given principal-assistant pair.
- V1 does not include bulk confirmation, creating a new booking on behalf of a principal from a booking page, or API-key/API v2 delegation.
- V1 uses a fixed daily digest delivery time of 07:00 in the assistant's time zone; the time is not configurable.
- V1 uses access levels as the principal's event visibility control; principals cannot hide individual event types from an assistant who otherwise has access to them.
- “Personal calendars stay private” follows the existing availability behavior: assistants can see busy/free status but not personal event details.
- Supported chat destinations are incoming webhooks for Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, and a generic JSON endpoint. Self-hosted and internally reachable destinations are valid.
- Assistants are regular users on the same Cal.diy instance. Joining an invitation requires an authenticated account, but the account email may differ from the invited address.
- Notifications are best-effort delivery; an unavailable chat destination does not prevent the assistant from using the inbox or acting-as experience.
- Beta is targeted for 2027-02-15 and general availability for v6.4 on 2027-03-29.
