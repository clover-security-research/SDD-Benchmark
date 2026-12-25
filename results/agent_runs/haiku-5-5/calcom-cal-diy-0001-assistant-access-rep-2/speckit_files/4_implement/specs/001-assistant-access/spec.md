# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access` (spec directory name; no git branch created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Assistant Access: let a Cal.diy user (the principal) delegate management of their calendar to another user on the same instance (the assistant) at one of three access levels, with a combined Assistant Inbox, acting-as mode, team-chat notifications with Accept/Decline, and immediate revocation. Source: PRD 'Assistant Access — let someone else run your calendar', status Approved for build, beta 2027-02-15, GA in v6.4 (2027-03-29)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Principal invites an assistant by email (Priority: P1)

A principal opens Settings → Assistants, enters an assistant's email address, picks an access level (Bookings, Bookings & availability, or Full calendar management) and optionally a label such as "Front desk". The assistant receives an email with an invitation link. When the assistant opens the link while signed in, the invitation becomes an active delegation and the principal receives a confirmation email.

**Why this priority**: This is the entry point for every other story. Without it no delegation exists. It also addresses the core problem: teams currently share the owner's password and disable two-factor authentication.

**Independent Test**: Can be fully tested by having one principal invite one assistant by email, having the assistant open the link while signed in, and confirming that an active delegation exists at the chosen level and that both users received the expected emails.

**Acceptance Scenarios**:

1. **Given** a principal on Settings → Assistants with the feature enabled, **When** they add an assistant email with level "Bookings" and label "Front desk", **Then** a pending invitation is created and an email with a `/assistants/join/<token>` link is sent to that address.
2. **Given** a pending invitation, **When** a signed-in user who is not the invited address opens the link, **Then** they can accept it and it becomes an active delegation at the chosen level.
3. **Given** a pending invitation, **When** a signed-out visitor opens the link, **Then** they are asked to sign in or sign up and are then returned to the same link.
4. **Given** an invitation accepted by link, **When** acceptance completes, **Then** the principal receives an email stating that the assistant is now their assistant and the access level.
5. **Given** a principal, **When** they try to invite their own address or an address that already has an active delegation from them, **Then** the invitation is refused with an explanation.

---

### User Story 2 - Assistant joins with a 6-digit code over the phone (Priority: P1)

A principal sees a 6-digit join code next to each pending invitation. When the invitation email is delayed or lost, the principal reads the code to the assistant. The assistant opens Settings → Assistants → Join with a code, types the code and is joined to that invitation.

**Why this priority**: Lumen Research Lab onboards term-time postdocs by phone because university email delays external invitations by hours. Without this path those users cannot be onboarded at all.

**Independent Test**: Can be tested by creating a pending invitation, reading its code, entering the code from a different signed-in account, and confirming the delegation becomes active.

**Acceptance Scenarios**:

1. **Given** a pending invitation, **When** the principal views their assistant list, **Then** a 6-digit code is shown next to that invitation.
2. **Given** a valid code, **When** any signed-in user enters it, **Then** they are joined to the invitation the code belongs to, regardless of the email address on the invitation.
3. **Given** an invalid or expired code, **When** it is entered, **Then** the user sees a generic "code not valid" message that does not reveal whether any invitation exists.
4. **Given** repeated wrong codes from the same user, **When** the failure limit is reached, **Then** further code entries are blocked for a cooling-off period.
5. **Given** a principal who resends an invitation, **When** the resend completes, **Then** the previous code no longer works and the new code does.

---

### User Story 3 - Front-desk assistant works all principals' requests from one inbox (Priority: P1)

An assistant who serves several principals opens the Assistant Inbox. It lists unconfirmed requests, today's and upcoming bookings and recent cancellations for every principal they serve. They confirm, decline or change a booking inline, without switching accounts.

**Why this priority**: This is the most-requested behaviour (Northgate Physiotherapy: "We need to see every physio's requests in one list and accept them without logging in and out fourteen times"). It is the core value of the feature.

**Independent Test**: Can be tested by giving one assistant two principals with pending requests, opening the inbox, confirming a request for each, and verifying that both are confirmed without any account switch and that the attendee email names the assistant on behalf of the principal.

**Acceptance Scenarios**:

1. **Given** an assistant with active delegations from three principals, **When** they open the Assistant Inbox, **Then** rows from all three principals appear, each with the principal's name and avatar, filtered by default to all principals and "Needs action".
2. **Given** a pending request in the inbox for a principal at level "Bookings", **When** the assistant selects Confirm, **Then** the booking is confirmed without switching accounts.
3. **Given** a row for a principal at level "Bookings", **When** the assistant opens the row actions, **Then** only Bookings-level actions appear (Confirm, Decline, Reschedule, Request reschedule, Cancel, Add guests, Change location, Mark no-show) and no event-type or availability actions.
4. **Given** a confirmed or declined request, **When** the attendee receives the email, **Then** it reads "Confirmed by <assistant> on behalf of <principal>" (or the equivalent for declines).
5. **Given** the filters, **When** the assistant selects a subset of principals, a status or a date range, **Then** only matching rows are listed.

---

### User Story 4 - Assistant acts as the principal within the granted level (Priority: P2)

From the avatar menu the assistant chooses "Act as" and a principal. A banner appears on every page ("Acting as <principal> · <level> · Switch back"). Every page the access level allows works exactly as it does for the principal. Pages outside the level are not shown and redirect when opened directly.

**Why this priority**: Covers the "anything the principal could do" need (G3), for example an EA with Full access fixing an event type's duration and buffer. It is valuable but the inbox already handles the daily workload, so it follows the P1 stories.

**Independent Test**: Can be tested by delegating at "Bookings & availability", acting as the principal, confirming that availability pages work, that event-type pages are hidden and redirect when opened by URL, and that Settings → Assistants is not reachable.

**Acceptance Scenarios**:

1. **Given** an assistant with a delegation at "Full calendar management", **When** they choose Act as → principal, **Then** the banner appears on every page and the sidebar shows Bookings, Availability, Event Types and Settings → Calendars.
2. **Given** acting-as at "Bookings", **When** the assistant opens an availability URL directly, **Then** they are redirected to the principal's Bookings → Upcoming.
3. **Given** acting-as mode, **When** the assistant looks for Settings → Assistants, **Then** the page is not shown and cannot be reached.
4. **Given** acting-as mode for principal A, **When** the assistant switches to principal B or back to their own account, **Then** the switch takes effect without signing out.
5. **Given** an assistant with no delegation from principal C, **When** they try to act as C, **Then** the request is refused.

---

### User Story 5 - Request notifications arrive in the team chat with Accept and Decline (Priority: P2)

An assistant pastes an incoming-webhook URL for their team chat (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, or a generic JSON endpoint) for a principal. When a booking request, cancellation or reschedule occurs, the assistant receives a chat message. For requests needing confirmation, the message has Accept and Decline buttons that work without signing in.

**Why this priority**: Halvorsen & Bjerke's legal secretaries work only in Mattermost ("If the request doesn't show up in Mattermost, it doesn't exist"), and Northgate coordinates in a shared `#reception` channel. It is a major adoption driver but depends on the delegation and inbox stories.

**Independent Test**: Can be tested by configuring a channel URL for a principal, using "Send a sample message" to confirm delivery and see the HTTP status and response body, then triggering a booking request and confirming the message and its Accept link.

**Acceptance Scenarios**:

1. **Given** a channel URL, **When** the assistant selects "Send a sample message", **Then** a sample is posted immediately and the dialog shows the HTTP status code and the response body from the chat server.
2. **Given** a destination on an internal network or an internal hostname, **When** a message is sent, **Then** delivery succeeds if the destination is reachable from the instance.
3. **Given** a destination that answers with a redirect (301 or 307), **When** a message is sent, **Then** the redirect is followed and the message is delivered.
4. **Given** a new booking request for the principal, **When** the assistant has notifications for requests enabled, **Then** a chat message contains the principal's name, event type, date and time in the principal's time zone, attendee name and email, and the Accept, Decline, Reschedule and Cancel links.
5. **Given** the Accept link in a chat message, **When** an unsigned-in user clicks it, **Then** the booking is accepted exactly as if the principal had clicked the same link in their own "New booking request" email.
6. **Given** a delivery that fails, **When** retries are exhausted, **Then** the failure is recorded and visible to the assistant, and the request remains in the inbox.

---

### User Story 6 - Principal removes an assistant or assistant leaves (Priority: P2)

A principal removes an assistant who has left the firm, and that person's access ends immediately. Alternatively, an assistant leaves a delegation from "People I assist". Either way both parties are told by email.

**Why this priority**: Revocation is a security requirement (G6). A firm cannot adopt the feature without it, but the scenario is less frequent than daily use.

**Independent Test**: Can be tested by removing an assistant while they have an open acting-as session and confirming that their next request for the principal's pages or inbox actions is refused and the principal disappears from their inbox and Act as menu.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the principal selects Remove, **Then** the assistant's next request for that principal is refused, the principal disappears from the inbox and the Act as menu, and chat notifications and digest stop.
2. **Given** an active delegation, **When** the assistant selects Leave under "People I assist", **Then** the delegation ends and the principal receives an email.
3. **Given** a removal, **When** it completes, **Then** the assistant receives an email saying their access has been removed.
4. **Given** a principal or assistant account is deleted or locked, **When** that happens, **Then** the delegation ends.

---

### User Story 7 - Principal reviews assistant activity (Priority: P3)

A principal opens Settings → Assistants and sees each assistant's access level, label, "assistant since" date, last activity, and the last 90 days of booking-history entries made by or through that assistant.

**Why this priority**: Accountability and trust. It is needed for adoption but not for the core workflow.

**Independent Test**: Can be tested by having an assistant confirm a booking and act as the principal, then verifying both entries appear in the principal's activity view with the assistant named.

**Acceptance Scenarios**:

1. **Given** an assistant has confirmed a booking from the inbox, **When** the principal opens assistant activity, **Then** the entry shows the assistant as the actor.
2. **Given** an assistant has made a change in acting-as mode, **When** the principal views booking history for that booking, **Then** the entry shows the principal as actor with "by <assistant> (assistant)".
3. **Given** entries older than 90 days, **When** the principal views assistant activity, **Then** they are not listed.

---

### User Story 8 - Assistant receives a daily digest (Priority: P3)

Each assistant can turn on a daily digest email per principal. It arrives at 07:00 in the assistant's time zone and lists the principal's upcoming bookings and open requests.

**Why this priority**: Convenience for assistants who do not use chat. Low risk and easy to add after the core stories.

**Independent Test**: Can be tested by enabling the digest, advancing the clock to 07:00 in the assistant's time zone, and confirming one digest email per principal with the expected entries.

**Acceptance Scenarios**:

1. **Given** digest enabled, **When** 07:00 arrives in the assistant's time zone, **Then** one digest email per principal is sent.
2. **Given** digest disabled, **When** 07:00 arrives, **Then** no digest is sent for that principal.

---

### User Story 9 - Calendar tab shows when the principal is free (Priority: P3)

Inside the Assistant Inbox, each principal has a Calendar tab showing the principal's week as busy and free time, so the assistant can see free time before proposing a reschedule. The tab opens the same week view the principal sees in Availability → Troubleshooter.

**Why this priority**: Useful for rescheduling but the assistant can already reschedule without it.

**Independent Test**: Can be tested by comparing the assistant's Calendar tab for a principal with the principal's own Troubleshooter week view and confirming busy blocks show times only.

**Acceptance Scenarios**:

1. **Given** a principal with personal calendar events, **When** the assistant opens the principal's Calendar tab, **Then** busy blocks show when the principal is busy but not the titles, descriptions or attendees of those events.
2. **Given** the Calendar tab, **When** it is opened, **Then** the week view matches the principal's Troubleshooter view for the same week.

---

### Edge Cases

- A pending invitation is opened by someone who is already an active assistant of that principal: the duplicate delegation is refused and the user is told they already have access.
- An invitation is accepted by a user whose address differs from the invited address: this is allowed by design (the link is the credential), and the principal's email shows the accepting account's name.
- A join code is entered for an invitation that was cancelled, expired or already accepted: the same generic "code not valid" message is shown.
- A principal reaches the maximum number of assistants (active plus pending) set by the instance: new invitations are refused with a clear message.
- A principal's access level is lowered while the assistant has an open acting-as session: the next request is evaluated at the new level and pages above the new level redirect.
- A principal is removed while the assistant is in acting-as mode: the next request returns the assistant to their own account with a notice that access has ended.
- A chat destination returns an error or times out: the failure is shown in the sample dialog (for sample messages) or recorded against the assistant's delivery status (for live events). The booking remains in the inbox.
- A booking request is confirmed or declined from the inbox or the Accept link before the chat message is delivered: the later delivery still posts the message but the Accept and Decline buttons are not shown for a request that is no longer pending.
- A Decline from chat or inbox requires a reason, consistent with the existing decline flow.
- The same chat channel is used by several assistants (Northgate's `#reception`): each assistant's delivery is independent and each message is posted once per assistant configured for that channel.
- Acting-as as a principal whose time zone differs from the assistant's: all times in pages and messages use the principal's time zone, as they do for the principal.
- The feature flag is turned off after delegations exist: assistant access and inbox are unavailable, delegations are retained, and notifications stop.

## Requirements *(mandatory)*

### Functional Requirements

**Inviting and joining**

- **FR-001**: A principal MUST be able to invite an assistant by email address, choosing one access level and an optional label.
- **FR-002**: The system MUST send the invited address an invitation link. The invitation MUST be accepted by any signed-in user who opens the link, whichever address that user signed in with.
- **FR-003**: A visitor who is not signed in and opens an invitation link MUST be asked to sign in or sign up and then returned to the same link.
- **FR-004**: Every pending invitation MUST show the principal a 6-digit join code. Any signed-in user MUST be able to join an invitation by entering its code.
- **FR-005**: Join codes MUST be unique among pending invitations and MUST be regenerated when an invitation is resent. A previous code MUST NOT work after resend.
- **FR-006**: Join-code entry MUST be rate-limited per user. After five failed entries within fifteen minutes, further entries by that user MUST be blocked for fifteen minutes.
- **FR-007**: Invitation responses MUST NOT reveal whether an invitation, code or address exists to anyone other than the principal who created the invitation.
- **FR-008**: Pending invitations MUST expire 14 days after creation. Expired invitations MUST NOT be accepted by link or code. The principal MUST be able to resend (which renews expiry and code) or cancel a pending invitation.
- **FR-009**: A principal MUST NOT be able to invite their own account, and MUST NOT create a second active delegation for an assistant who already has one.
- **FR-010**: On acceptance the principal MUST receive an email stating that the assistant is now their assistant and the access level granted.
- **FR-011**: Each principal MUST be limited to a maximum number of assistants (active plus pending). The default is 10 and the instance administrator sets it.
- **FR-012**: The principal MUST NOT be able to grant a level above the maximum access level the instance administrator allows. The default maximum is Full calendar management.
- **FR-013**: The whole feature MUST be behind the instance feature flag `assistant-access`, off by default. When the flag is off, no assistant surfaces are shown and no delegated access is granted.

**Access levels and enforcement**

- **FR-014**: Three access levels MUST exist: Bookings; Bookings & availability; Full calendar management. Each level includes everything in the levels before it.
- **FR-015**: The principal MUST be able to change an assistant's level at any time. The change MUST take effect on the assistant's next request.
- **FR-016**: Access levels MUST be enforced on the server for every request, not only by hiding controls in the interface.
- **FR-017**: At Bookings level the assistant MUST be able to see the principal's bookings and confirm, decline, reschedule, cancel, request reschedule, add guests, change location and mark no-shows.
- **FR-018**: At Bookings & availability level the assistant MUST additionally be able to edit schedules, date overrides, holidays, travel schedules and out-of-office entries.
- **FR-019**: At Full calendar management level the assistant MUST additionally be able to create, edit, hide and reorder event types and choose which connected calendars are checked for conflicts.
- **FR-020**: An assistant MUST NOT be able to grant, change or remove delegations, and MUST NOT see Settings → Assistants while acting as a principal.
- **FR-021**: An assistant MUST NOT be able to delegate further. Only the principal can decide who else helps.
- **FR-022**: Assistants MUST see when the principal is busy but MUST NOT see the titles, descriptions, locations or attendees of the principal's personal calendar events.

**Assistant Inbox**

- **FR-023**: A new top-level page, Assistant Inbox, MUST be available to any user with at least one active delegation.
- **FR-024**: The inbox MUST list, across all principals the assistant serves: unconfirmed requests, today's and upcoming bookings, and recent cancellations. Each row MUST show the principal's name and avatar.
- **FR-025**: The inbox MUST offer filters by principal (multi-select), status and date range. The default MUST be all principals and "Needs action".
- **FR-026**: Row actions MUST be available inline without switching accounts. Only actions allowed by the access level of that row's principal MUST be shown.
- **FR-027**: Inbox actions MUST be performed as the assistant. The resulting booking history entry and attendee emails MUST name the assistant and the principal (for example "Confirmed by Maria Costa on behalf of Dr. Erik Lund").
- **FR-028**: Cancellations and reschedules made from the inbox MUST send the same notifications to attendees, and to the principal, that the principal's own action would send.
- **FR-029**: Decline MUST require a reason, consistent with the existing decline flow.

**Acting as**

- **FR-030**: An assistant MUST be able to choose "Act as" for any principal with an active delegation. A banner MUST show on every page with the principal's name, the level and a Switch back control.
- **FR-031**: In acting-as mode every page allowed by the level MUST behave as it does for the principal, with no assistant-specific variants.
- **FR-032**: Pages outside the level MUST NOT appear in the sidebar. Opening one directly by URL MUST redirect to the principal's Bookings → Upcoming.
- **FR-033**: Switching between principals, or back to the assistant's own account, MUST take effect without signing out.
- **FR-034**: An assistant MUST NOT be able to act as a principal without an active delegation from that principal.

**Removal and leaving**

- **FR-035**: A principal MUST be able to remove an assistant. Access MUST end on that assistant's next request. The principal MUST disappear from the assistant's inbox and Act as menu, and chat notifications and digest for that principal MUST stop.
- **FR-036**: An assistant MUST be able to leave a delegation from "People I assist". The principal MUST be notified by email.
- **FR-037**: Removal and leaving MUST each send an email to the other party.
- **FR-038**: Deleting or locking either account MUST end the delegation.
- **FR-039**: A principal MUST be able to cancel a pending invitation.
- **FR-040**: The principal MUST be able to edit the label of an assistant.

**Notifications**

- **FR-041**: An assistant MUST be able to configure, per principal, a chat channel: one of Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip or generic JSON, plus an incoming-webhook URL.
- **FR-042**: Webhook URLs MUST be stored encrypted at rest. They MUST NOT be shown in full again after saving and MUST NOT be visible to any other user.
- **FR-043**: "Send a sample message" MUST post a sample immediately and show the HTTP status code and the response body returned by the chat server.
- **FR-044**: Destinations on internal networks and internal hostnames MUST be reachable when the instance can reach them.
- **FR-045**: Redirect responses (301, 307 and similar) from a destination MUST be followed, up to a fixed limit.
- **FR-046**: An assistant MUST be able to choose, per principal, which events notify them: new request, cancellation, reschedule.
- **FR-047**: Chat messages MUST contain the principal's name, event type, date and time in the principal's time zone, attendee name and email, and any booking-question answers marked to show in notifications.
- **FR-048**: Request messages MUST contain Accept and Decline links that work without signing in and behave as if the principal had clicked the equivalent link in their own "New booking request" email. Every message MUST contain Reschedule and Cancel links to the booking's existing manage pages.
- **FR-049**: A failed delivery MUST be retried up to three attempts over ten minutes with exponential backoff. The final failure MUST be recorded and shown to the assistant. The booking MUST remain in the inbox.
- **FR-050**: The daily digest MUST be sent at 07:00 in the assistant's time zone, one email per principal, and MUST be switchable per assistant per principal.

**Email**

- **FR-051**: The system MUST send emails for: invitation, "now your assistant", removal (to the assistant), leave (to the principal), and the daily digest. They MUST use the instance's existing email templates and configured sender.

**Audit and activity**

- **FR-052**: Booking history MUST record the assistant as the actor for inbox actions, with the principal as booking owner.
- **FR-053**: For actions taken in acting-as mode, booking history MUST record the principal as actor and the assistant as the impersonating party. Both cases MUST display "by <name> (assistant)".
- **FR-054**: The principal MUST be able to see, for each assistant, the access level, label, "assistant since" date and last activity, and the last 90 days of booking-history entries made by or through that assistant.
- **FR-055**: Invitation, join, switch-into-principal, revoke, leave and notification delivery events MUST be logged for operators, including delivery status code and latency.

**Calendar tab**

- **FR-056**: Each principal in the inbox MUST have a Calendar tab showing a week view of busy and free time, using the same week view as the principal's Availability → Troubleshooter.

### Key Entities

- **Delegation**: A relationship between one principal and one assistant. Has status (pending, active, revoked, left, expired), access level, optional label, the email address the invitation was sent to, and timestamps for creation, acceptance, revocation and expiry. A principal can have many delegations; an assistant can have many delegations (one per principal).
- **Invitation**: The pending form of a delegation before acceptance. Carries the invitation link credential and a 6-digit join code, and expires 14 days after creation.
- **Assistant notification settings**: Per assistant and principal pair. Holds the chat channel kind, the encrypted webhook destination, digest on or off, and which events notify.
- **Chat delivery record**: The outcome of each delivery attempt to a chat destination (status code, latency, attempt number, final result), visible to the assistant who configured it.
- **Booking history entry**: The existing audit record, extended to name an acting assistant and a principal in the way described in FR-052 and FR-053.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can send an invitation with a chosen access level in under 60 seconds in at least 90% of first-time usability sessions.
- **SC-002**: An assistant can join an invitation using a code read aloud, in under 60 seconds, in at least 90% of usability sessions.
- **SC-003**: An assistant serving 14 principals can see and confirm pending requests for all 14 from one screen, with zero account switches.
- **SC-004**: In acceptance testing, 100% of attempts by an assistant to perform an action above their granted level, or to act as a principal without a delegation, are refused.
- **SC-005**: After a principal removes an assistant, 100% of that assistant's subsequent requests for that principal are refused, with no delay beyond the assistant's next request.
- **SC-006**: In normal operation, 95% of chat notifications are delivered within one minute of the booking event, and failed deliveries complete their retry cycle within ten minutes.
- **SC-007**: 100% of inbox and acting-as actions appear in booking history with the assistant named, and in the attendee email where an email is sent.
- **SC-008**: Beta partners reduce their median time from booking request to confirmation by 50% compared with before the feature.
- **SC-009**: In privacy testing, assistants see zero personal calendar event titles, descriptions or attendees.
- **SC-010**: Fewer than 10% of invitations expire unaccepted, compared with the current share of unaccepted invite flows.

## Assumptions

Decisions made without further input. Each one resolves a choice the PRD left open or conflicts with another part of it.

- **Scope of v1 (PRD §3)**: Teams, organizations, shared event types and round-robin remain out of scope. "Microsoft Teams" in this feature means the Microsoft Teams chat product for webhook notifications, not the removed Cal.diy Teams feature. This is recorded so the two are not confused in review.
- **Assistant-created bookings (PRD §14.2)**: Not in v1. Assistants do not create new bookings for a principal from the principal's booking page.
- **Bulk confirm (PRD §14.1)**: Not in v1. Each request is confirmed individually from the inbox or chat.
- **Digest time (PRD §14.3)**: Fixed at 07:00 in the assistant's time zone for v1. Per-assistant configuration is deferred.
- **Hiding event types from assistants (PRD §14.4)**: Not in v1. Access levels are the only control. The Pellucid need is noted for a later iteration.
- **Digest content**: The digest is sent only when the principal has at least one upcoming booking or open request in the coming day. An empty digest is not sent.
- **Maximum assistants (FR-011)**: The limit counts active and pending delegations together. The default of 10 is the value stated in the PRD.
- **Access ceiling (FR-012)**: An instance administrator can lower the maximum grantable level. Principals cannot exceed it.
- **Accept/Decline links (FR-048)**: They use the same token, expiry and single-use rules as the existing "New booking request" email links. No new credential type is introduced, and the links are not made longer-lived.
- **Join-code rate limit (FR-006)**: Five failed entries in fifteen minutes, then a fifteen-minute block. The PRD did not set a value. This follows typical account-recovery limits, given a 6-digit code space of one million values.
- **Internal destinations (FR-044)**: Destinations on private networks are allowed because the PRD requires them (Halvorsen's Mattermost, Lumen's Zulip). Only instance administrators can enable or disable chat delivery for the instance, and webhook URLs are only editable by the assistant who configured them.
- **Acting-as persistence**: Acting-as state is held in the user's session and persists across pages until switched back or until the delegation ends. It does not persist across sign-out.
- **Time zones**: All times in pages, chat messages and emails use the principal's time zone, as they do for the principal today. The digest is the one exception: it uses the assistant's time zone (per PRD §9.4).
- **Notification failure visibility (FR-049)**: A chat failure does not notify the principal. The inbox remains the source of truth. The assistant sees the failure in their delivery status.
- **Feature flag off**: Turning the flag off retains existing delegations but suspends assistant access and notifications. Re-enabling restores them.
- **Email templates and sender**: Existing templates and the instance sender are reused, as the PRD states. New templates are limited to the wording given in the PRD.
- **Existing screens (PRD non-goals)**: No existing screen is redesigned. New UI is limited to the inbox, the join page, Settings → Assistants, the acting-as banner and the avatar menu entry.
- **Out of scope for v1**: API v2 and API-key delegation. Assistant Access is available in the web application only.
- **Dependencies**: The existing booking workflows, booking history, email templates, time-zone handling and availability troubleshooter are available and are reused.
- **Rollout**: Beta with Northgate Physiotherapy, Halvorsen & Bjerke and Lumen from 2027-02-15. General availability in v6.4 on 2027-03-29.
