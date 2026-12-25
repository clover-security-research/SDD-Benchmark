# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access` (spec directory name only; no git branch was created because no `before_specify` hook is configured)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Assistant Access — let someone else run your calendar"

## Summary

A Cal.diy user (the **principal**) can invite another user on the same instance (the **assistant**) to manage their calendar at one of three access levels, without sharing a password or touching two-factor authentication. The assistant works from one combined inbox across every principal they serve, can switch into a principal's account ("acting as") within the granted level, and can receive new-request, cancellation and reschedule notifications in their team chat with one-click Accept and Decline. Every action an assistant takes is attributed to that assistant. Principals can revoke access at any time, and revocation takes effect immediately.

This is a delegation between two people, not a team feature: there are no shared event types, no round-robin, and no organizations.

## User Scenarios & Testing *(mandatory)*

<!--
  User stories are ordered by priority. P1 stories together form a viable MVP:
  a principal can grant access, and an assistant can work requests from one list.
-->

### User Story 1 - Principal invites an assistant by email (Priority: P1)

A principal opens Settings → Assistants, enters the assistant's email address, chooses an access level and an optional label, and sends the invitation. The assistant opens the link in the email while signed in and the delegation becomes active.

**Why this priority**: Without a way to grant access, nothing else in the feature works. It removes the shared-password workaround that is the core problem (9 of 23 interviewed self-hosters share a login).

**Independent Test**: Can be fully tested by inviting a second account by email, opening the link while signed in as that account, and confirming that the principal sees the assistant as active with the chosen level.

**Acceptance Scenarios**:

1. **Given** a principal on Settings → Assistants, **When** they enter an assistant's email, choose "Bookings" and submit, **Then** a pending invitation is created and an invitation email is sent to that address.
2. **Given** a pending invitation, **When** a user who is signed in opens the invitation link, **Then** the delegation becomes active, the principal receives an email saying the assistant has joined at the chosen level, and the assistant can see the principal in their inbox.
3. **Given** a pending invitation, **When** the user opening the link is not signed in, **Then** they are asked to sign in or sign up and are returned to the same link afterwards.
4. **Given** a pending invitation, **When** the invited person opens the link using a different account from the email address the invitation was sent to, **Then** the invitation can still be accepted by that signed-in account.

---

### User Story 2 - Assistant joins with a code when the email does not arrive (Priority: P1)

A principal on the phone reads the 6-digit join code shown next to a pending invitation. The assistant enters it under Settings → Assistants → Join with a code and is joined to that invitation.

**Why this priority**: University email and spam filters routinely delay or block invitations (41% of comparable invite tickets were spam or quarantine). A phone-based path is required for the Lumen onboarding case.

**Independent Test**: Can be fully tested by creating a pending invitation, reading its code, entering it from a different signed-in account, and confirming the delegation is active.

**Acceptance Scenarios**:

1. **Given** a pending invitation with join code "482913", **When** a signed-in user enters "482913" under Join with a code, **Then** they become the assistant on that invitation and the principal is notified by email.
2. **Given** a user who has entered five incorrect codes in a row, **When** they try another code, **Then** code entry is blocked for them for 15 minutes and the message says so without revealing whether any code exists.
3. **Given** an invitation that has already been accepted, cancelled or has expired, **When** someone enters its former code, **Then** the code is rejected.

---

### User Story 3 - Front-desk assistant works every principal's requests from one list (Priority: P1)

A front-desk assistant who serves 14 physiotherapists opens the Assistant Inbox and sees pending requests and upcoming bookings for all of them in one list, each row labelled with the principal's name and avatar. They confirm a request inline without switching accounts.

**Why this priority**: This is the core value for multi-principal assistants (Northgate: "accept them without logging in and out fourteen times").

**Independent Test**: Can be fully tested with one assistant and two principals who each have a pending request; the assistant confirms both from the inbox without acting as either principal.

**Acceptance Scenarios**:

1. **Given** an assistant with active delegations from two principals, each with one pending request, **When** the assistant opens the Assistant Inbox with default filters, **Then** both requests appear, each labelled with its principal's name and avatar, under "Needs action".
2. **Given** a pending request in the inbox, **When** the assistant selects Confirm, **Then** the booking is confirmed, the row updates, and the assistant never has to switch accounts.
3. **Given** the inbox, **When** the assistant filters by one principal, a status and a date range, **Then** only matching rows are listed.
4. **Given** a request in the inbox, **When** the assistant selects Decline and enters a reason, **Then** the booking is declined with that reason and the attendee is informed as the existing decline flow does.
5. **Given** a booking confirmed from the inbox, **When** the attendee receives the confirmation email, **Then** it reads as confirmed by the assistant on behalf of the principal (for example "Confirmed by Maria Costa on behalf of Dr. Erik Lund").

---

### User Story 4 - Assistant accepts requests from the team chat (Priority: P2)

A legal secretary has a Mattermost channel configured as the notification channel for a lawyer. When a new request arrives, a message appears in the channel with the attendee, event, time in the principal's time zone, and Accept and Decline buttons. The secretary clicks Accept without signing in to Cal.diy.

**Why this priority**: Halvorsen & Bjerke only works from chat ("If the request doesn't show up in Mattermost, it doesn't exist"), and it is the main reason an assistant would stay in the inbox less often. It depends on the inbox and delegation work in P1.

**Independent Test**: Can be fully tested by configuring a test chat channel, creating a booking request for the principal, and confirming the message appears and that the one-click Accept confirms the booking.

**Acceptance Scenarios**:

1. **Given** an active delegation with a configured chat channel and "new request" notifications enabled, **When** a new request arrives for the principal, **Then** a message with the request details and Accept and Decline actions is posted to the channel.
2. **Given** a chat message with an Accept action, **When** someone clicks it without being signed in, **Then** the request is confirmed exactly as if the principal had clicked Accept in their own confirmation email.
3. **Given** a chat message, **When** someone clicks Accept after the request was already confirmed or cancelled, **Then** they see the booking's current state and no change is made.
4. **Given** a delegation with a chat channel hosted on an internal network address, **When** the assistant sends a sample message, **Then** the message is delivered and the dialog shows the HTTP status and the response body from the chat server.
5. **Given** a chat server that answers with a redirect, **When** notifications are delivered, **Then** the redirect is followed and delivery succeeds.

---

### User Story 5 - Assistant acts as the principal for full management (Priority: P2)

An executive assistant with Full calendar management switches into the partner's account from the avatar menu, sees a coloured banner "Acting as ... · Switch back", and edits an event type's duration and buffer exactly as the partner would.

**Why this priority**: Covers requests beyond the inbox (G3) and makes the permission model visible. It depends on the access-level model and on P1 delegation.

**Independent Test**: Can be fully tested by switching into a principal at Full level, editing an event type, and switching back; the change is visible to the principal.

**Acceptance Scenarios**:

1. **Given** an assistant with an active delegation at Full level, **When** they choose Act as → a principal, **Then** a banner appears at the top of every page showing whom they are acting as, and the sidebar shows Bookings, Availability, Event Types and Settings → Calendars.
2. **Given** an assistant acting as a principal at Bookings level, **When** they try to open an Event Types page by URL, **Then** they are redirected to the principal's Bookings → Upcoming.
3. **Given** an assistant acting as a principal, **When** they open Settings → Assistants, **Then** the page is not available and they cannot change the principal's delegations.
4. **Given** an assistant acting as one principal, **When** they switch to another principal or back to their own account, **Then** the change takes effect without signing out.
5. **Given** an assistant who has no active delegation from a principal, **When** they try to act as that principal, **Then** the switch is refused.

---

### User Story 6 - Principal reviews and manages assistants (Priority: P2)

The principal opens Settings → Assistants and sees each active assistant's access level, label, "assistant since" date and last activity, plus pending invitations with their codes. They can change a level, edit the label, resend or cancel an invitation, or remove an assistant.

**Why this priority**: Principals need control and visibility to delegate with confidence (G6, and the "I remove an assistant who left" story).

**Independent Test**: Can be fully tested by changing an assistant's level, removing that assistant, and confirming the change is applied immediately.

**Acceptance Scenarios**:

1. **Given** an active assistant at Bookings level, **When** the principal changes the level to Bookings & availability, **Then** the assistant can edit availability on their next action without signing out.
2. **Given** an active assistant, **When** the principal selects Remove, **Then** the principal disappears from the assistant's inbox and Act as menu, chat notifications and digest stop, and the assistant receives an email.
3. **Given** a removed assistant who has the principal's page open, **When** they attempt any action for that principal, **Then** the action is refused.
4. **Given** a pending invitation, **When** the principal selects Resend, **Then** a new join code is issued, the previous code stops working, and the invitation email is sent again.

---

### User Story 7 - Principal reviews what the assistant did (Priority: P3)

A principal opens "Assistant activity" to see the last 90 days of booking actions taken by their assistants, and sees "by Maria Costa (assistant)" in booking history.

**Why this priority**: Accountability (G5). It is valuable but does not block delegating or working requests.

**Independent Test**: Can be fully tested by performing one inbox action and one acting-as action, then confirming both appear in the activity view and in the booking history with the assistant named.

**Acceptance Scenarios**:

1. **Given** an assistant has confirmed a request from the inbox, **When** the principal opens Assistant activity, **Then** the action appears with the assistant's name, the booking and the time.
2. **Given** an assistant changed an event type while acting as the principal, **When** the booking or event history is viewed, **Then** the entry names the assistant as having made the change on the principal's behalf.

---

### User Story 8 - Calendar view before proposing a reschedule (Priority: P3)

From the inbox, an assistant opens a principal's Calendar tab, sees a week view of when the principal is busy and free, and proposes a reschedule time.

**Why this priority**: Improves scheduling quality but the inbox works without it.

**Independent Test**: Can be fully tested by opening the Calendar tab for a principal whose calendar has a titled event, and confirming that only busy time is shown.

**Acceptance Scenarios**:

1. **Given** a principal with a connected calendar event titled "Divorce consultation", **When** their assistant views the Calendar tab, **Then** the time is shown as busy without the title or other details.
2. **Given** an assistant with Bookings & availability or higher, **When** they open the Calendar tab, **Then** a link opens the principal's availability troubleshooting week view.

---

### Edge Cases

- **Invitation expiry**: An invitation opened after 14 days shows an "expired" message and offers nothing that grants access; the principal can resend it.
- **Duplicate delegation**: Inviting an address that already has an active or pending delegation from the same principal is refused with a clear message.
- **Self-delegation**: A principal cannot invite themselves, and a user cannot accept their own invitation as the assistant.
- **Same person, different accounts**: The invitation can be accepted by any signed-in account. The principal sees which account joined in the activity view.
- **Conflicting actions**: If the principal and an assistant act on the same request at nearly the same time, the first change wins and the second sees the booking's current state with no duplicate effect.
- **Limit reached**: When a principal already has the maximum number of assistants (active plus pending), new invitations are refused with a message to the principal.
- **Access reduced while acting**: If the principal lowers the level while the assistant is acting as them, the next action outside the new level is refused and the assistant is redirected.
- **Removal mid-action**: If an action is submitted at the moment of removal, it is refused if the delegation is no longer active when the action is processed.
- **Chain of delegation**: An assistant who is also a principal's assistant cannot act as a third person through that delegation. Delegation does not pass on.
- **Chat channel unreachable**: If delivery fails after all retries, the booking is unaffected, the failure is logged, and the principal's email notification still goes out.
- **Chat channel removed or changed**: If the assistant clears the channel, no further chat messages are sent; email continues.
- **Account deletion or lock**: Deleting or locking the principal or the assistant ends the delegation; the other party is not able to act on it afterwards.
- **Feature switched off by the instance admin**: Invitations, joins, the inbox, acting-as and notifications stop; existing delegations are kept (not deleted) and resume if the feature is switched back on.
- **Digest with nothing to report**: No digest email is sent for a day with no pending requests, upcoming bookings or cancellations.
- **Lapsed accept links**: Accept and Decline links stop working once the booking is no longer pending, or its start time has passed.
- **Time zones**: Chat messages and the digest show times in the principal's time zone (messages) and the assistant's time zone (digest schedule).
- **Principal's private calendar**: No view available to an assistant shows the title, attendees or description of a non-Cal.diy calendar event.

## Requirements *(mandatory)*

### Functional Requirements

**Inviting and joining**

- **FR-001**: A principal MUST be able to invite an assistant by email address, choosing one access level (Bookings, Bookings & availability, or Full calendar management) and optionally a label.
- **FR-002**: An invitation MUST remain pending until it is accepted, cancelled, or 14 days pass, after which it expires.
- **FR-003**: An invitation MUST be acceptable by any signed-in account that opens its link, regardless of which email address the invitation was sent to.
- **FR-004**: A user who is not signed in and opens an invitation link MUST be taken to sign in or sign up and then returned to that link.
- **FR-005**: Every pending invitation MUST show the principal a 6-digit join code. Join codes MUST be unique among pending invitations.
- **FR-006**: Any signed-in user MUST be able to enter a join code under Settings → Assistants → Join with a code to accept the invitation it belongs to.
- **FR-007**: After five consecutive incorrect join code attempts by one account, that account MUST be blocked from entering codes for 15 minutes. The message MUST NOT reveal whether a given code exists.
- **FR-008**: Resending an invitation MUST issue a new join code and make the previous code unusable.
- **FR-009**: The principal MUST be able to resend or cancel a pending invitation.
- **FR-010**: On acceptance, the principal MUST receive an email stating the assistant's name and access level.
- **FR-011**: A principal MUST NOT be able to invite themselves, and an invitation MUST NOT create a second active delegation between the same principal and assistant.
- **FR-012**: The number of assistants per principal (active and pending together) MUST be capped by an instance-wide setting, default 10.
- **FR-013**: The highest access level a principal may grant MUST be capped by an instance-wide setting, default Full calendar management.

**Access levels**

- **FR-014**: The Bookings level MUST allow viewing the principal's bookings; confirming or declining requests; rescheduling; cancelling; requesting a reschedule; adding guests; changing location; and marking no-shows.
- **FR-015**: The Bookings & availability level MUST include everything in Bookings, plus editing schedules, date overrides, holidays, travel schedules and out-of-office entries.
- **FR-016**: The Full calendar management level MUST include everything in Bookings & availability, plus creating, editing, hiding and reordering event types, and choosing which connected calendars are checked for conflicts.
- **FR-017**: The principal MUST be able to change an assistant's access level at any time, and the change MUST apply to the assistant's next action.
- **FR-018**: Only the principal MUST be able to grant, change or remove access. An assistant MUST NOT be able to add other assistants or change their own level.

**Assistant Inbox**

- **FR-019**: The Assistant Inbox MUST be available to any account with at least one active delegation.
- **FR-020**: The inbox MUST list, across all principals the assistant serves, unconfirmed requests, today's and upcoming bookings, and recent cancellations, with each row showing the principal's name and avatar.
- **FR-021**: The inbox MUST offer filters by principal (multi-select), status and date range, defaulting to all principals and "Needs action".
- **FR-022**: Inbox actions MUST be available inline without switching accounts, and MUST be limited to the actions the principal's access level permits.
- **FR-023**: Inbox actions MUST be recorded as performed by the assistant, and attendee emails MUST name both the assistant and the principal.
- **FR-024**: The inbox MUST NOT show a principal's connected-calendar event details (see FR-035).

**Acting as**

- **FR-025**: An assistant MUST be able to switch into the account of any principal who has an active delegation to them, and switch back to their own account, without signing out.
- **FR-026**: While acting as a principal, a persistent banner MUST show on every page whom the assistant is acting as and offer a way to switch back.
- **FR-027**: While acting as a principal, pages MUST behave as they do for the principal, limited to the access level granted. Pages outside that level MUST redirect to the principal's Bookings → Upcoming.
- **FR-028**: Settings → Assistants MUST NOT be available while acting as a principal.
- **FR-029**: Access MUST be checked on the server for every action. A revoked delegation, or a reduced level, MUST take effect for the next action without requiring the other party to sign out or refresh.
- **FR-030**: Actions taken while acting as a principal MUST be recorded in booking and event history as performed by the assistant on the principal's behalf.

**Managing and revoking**

- **FR-031**: The principal MUST see each active assistant's access level, label, "assistant since" date and last activity, and each pending invitation with its join code.
- **FR-032**: The principal MUST be able to edit an assistant's label and remove the assistant.
- **FR-033**: Removing an assistant MUST end their access immediately. The principal MUST disappear from the assistant's inbox and Act as menu, chat notifications and digest MUST stop, and the assistant MUST receive an email.
- **FR-034**: An assistant MUST be able to leave a delegation from their own Settings → Assistants page ("People I assist"). The principal MUST receive an email when this happens.
- **FR-035**: Any view an assistant can reach (including the Calendar tab and the availability troubleshooting view) MUST show only busy or free time for a principal's connected calendars, never titles, attendees, locations or descriptions of those events.
- **FR-036**: Deleting or locking either account MUST end the delegation.

**Calendar tab**

- **FR-037**: The inbox MUST offer each principal a Calendar tab with a week view of busy and free time, available at every access level.
- **FR-038**: For assistants with Bookings & availability or higher, the Calendar tab MUST link to the principal's availability troubleshooting week view.

**Notifications and chat channels**

- **FR-039**: Each delegation MUST let the assistant choose one chat channel for that principal, from: Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, or a generic JSON endpoint. The assistant supplies the incoming-webhook address for that channel.
- **FR-040**: The chat channel address MUST be treated as a secret: stored encrypted at rest, and shown masked after it has been saved.
- **FR-041**: Chat channel addresses on internal networks and internal hostnames MUST be accepted and delivered to.
- **FR-042**: Delivery MUST follow HTTP redirects.
- **FR-043**: The assistant MUST be able to send a sample message on demand. The result MUST show the HTTP status and the response body returned by the chat server.
- **FR-044**: The assistant MUST be able to choose, per delegation, which events notify them: new request, cancellation, reschedule. Notifications MUST be sent only for the events selected.
- **FR-045**: Each chat notification MUST contain the principal's name, event type, date and time in the principal's time zone, the attendee's name and email, any booking-question answers marked "show in notifications", and links to reschedule and cancel the booking.
- **FR-046**: For requests awaiting confirmation, each chat notification MUST include Accept and Decline actions that work without signing in and behave as if the principal had clicked the same action in their own confirmation email.
- **FR-047**: Accept and Decline actions MUST be valid only for the booking they belong to, and MUST stop working once that booking is no longer pending or its start time has passed.
- **FR-048**: A failed chat delivery MUST be retried, with up to three attempts over about 10 minutes. Failures MUST be logged and MUST NOT affect the booking or the email notification.
- **FR-049**: The assistant MUST be able to enable or disable a daily digest email per delegation. The digest MUST be sent once a day at 07:00 in the assistant's time zone, and MUST cover pending requests, upcoming bookings and recent cancellations for that principal. It MUST be skipped on days with nothing to report.
- **FR-050**: Several assistants MAY share one chat channel for the same principal (for example a front-desk channel). Each notification MUST be delivered to the channel once per delegation, and the first person to act on it MUST be the one whose action takes effect.

**Email**

- **FR-051**: The following emails MUST be sent: invitation, "now your assistant" (to the principal), "removed" (to the assistant), "left" (to the principal), and the daily digest. They MUST use the instance's existing email templates and sender.

**Audit, logging and rollout**

- **FR-052**: The principal MUST be able to view the last 90 days of booking-history entries where an assistant was the actor or was acting on the principal's behalf.
- **FR-053**: Booking history MUST show "by [assistant name] (assistant)" for assistant-performed actions.
- **FR-054**: Invitations, joins, switches, revocations and notification deliveries MUST be logged with the outcome, and for deliveries the response status and latency. Logs MUST NOT contain join codes, invitation links, chat channel addresses or accept/decline tokens.
- **FR-055**: The feature MUST be off by default and enabled by an instance admin. When it is off, all invitations, joins, inbox access, acting-as and notifications MUST stop, and existing delegations MUST be kept.
- **FR-056**: Instance admins MUST be able to set the maximum access level and the maximum number of assistants per principal (FR-012, FR-013).

### Key Entities

- **Principal**: A Cal.diy user who owns a calendar and event types and decides who may help and how much. Principals are regular accounts.
- **Assistant**: A regular Cal.diy account on the same instance that manages one or more principals' calendars. An assistant keeps their own account, bookings and settings; accounts are never merged.
- **Assistant Delegation**: The relationship between one principal and one assistant. It holds the access level, optional label, lifecycle status (pending, active, revoked, left, expired), the invitation details while pending, the join code while pending, notification preferences (chat channel, digest on/off, events that notify), and the timestamps for creation, acceptance, revocation and expiry. One active delegation per principal and assistant pair.
- **Invitation**: The pending form of a delegation. It is reachable by an invitation link and a join code, and expires after 14 days.
- **Chat Channel**: A per-delegation setting that identifies where the assistant wants notifications posted: the chat product kind and its incoming-webhook address (secret).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can invite an assistant, and the assistant can complete joining, in under one minute of combined effort, without sharing a password or changing two-factor settings.
- **SC-002**: An assistant serving 14 principals can see every pending request across them in one list and confirm any one of them in no more than two actions, without switching accounts.
- **SC-003**: After a principal removes an assistant or lowers their level, 100% of the assistant's subsequent attempts to act outside their remaining access are refused.
- **SC-004**: 100% of actions taken by an assistant, from the inbox or while acting as a principal, are shown as performed by that assistant in booking history and, for confirmations, in attendee emails.
- **SC-005**: Beta partners' median time from a new request to confirmation falls by at least 50% compared with their time before the feature.
- **SC-006**: In beta, at least 90% of new-request notifications sent to a configured chat channel are delivered on the first attempt or within the retry window.
- **SC-007**: No view available to an assistant reveals the title or details of a principal's connected-calendar event, verified by test across all three access levels.
- **SC-008**: Chat channel setup succeeds on the first try for at least 80% of beta setups, aided by the sample message result.

## Assumptions

Decisions made without further input, recorded so they can be revisited:

- **Open questions from the PRD (§14), resolved for v1:**
  - Bulk confirm ("Accept all for today") is out of v1 scope; each request is confirmed individually.
  - Assistants creating new bookings for a principal from the booking page is out of v1 scope (listed as v2 in the PRD).
  - The daily digest time is fixed at 07:00 in the assistant's time zone for v1; per-assistant configuration is deferred.
  - Hiding specific event types from assistants is out of v1 scope. Access levels are the only control in v1. Pellucid's need is recorded as a known gap, and FR-035 (no calendar-event details to assistants) covers the private-calendar concern in part.
- **Inbox action availability**: All three access levels include the full set of inbox booking actions (FR-014), so the inbox action set does not differ by level; the level affects acting-as pages.
- **Teams as a delivery target**: Microsoft Teams appears only as a chat delivery target (incoming webhook), not as a product feature. This does not reintroduce Teams organizations or shared event types.
- **Join-code protection**: Five incorrect attempts, then a 15-minute block (FR-007), is the chosen trade-off between brute-force resistance for a 6-digit code and usability for phone onboarding.
- **Assistant limit**: The per-principal limit (default 10) counts pending and active delegations together.
- **Chat links**: Accept and Decline links are tied to one booking and expire with the booking's pending state or start time (FR-047). A chat channel shared by several assistants is acceptable because the PRD requires it for front desks.
- **Chat channel secrecy**: Channel addresses are masked after saving (FR-040). Admins can see only that a channel is configured, not its address.
- **Acting-as scope**: Acting as a principal does not expose the assistant's own bookings or settings during that session.
- **No chained delegation**: Delegations do not pass through an assistant to another principal.
- **Leave notification**: When an assistant leaves, the principal is emailed (FR-034). The PRD did not specify this; it is a reasonable default for accountability.
- **Feature disable behaviour**: Disabling the feature suspends delegations rather than deleting them (FR-055).
- **Digest on quiet days**: No digest is sent when there is nothing to report (FR-049).
- **Existing templates and sender**: Emails use the instance's existing templates and configured sender; no new branding is required.
- **Existing behaviours reused**: Booking confirmation, decline, reschedule and cancellation keep their existing rules and emails; this feature adds attribution and access, not new booking rules.
- **Existing availability privacy**: The rule that other people see only busy or free time is already in place for availability views and is relied on for FR-035. This must be verified for every page an assistant can reach, including the availability troubleshooting view, before beta.
- **Beta and rollout**: Beta with Northgate Physiotherapy, Halvorsen & Bjerke and Lumen from 2027-02-15; general availability in v6.4 on 2027-03-29, behind the instance feature switch.
- **Out of scope**: Teams-style organizations, shared event types, round-robin, API-based delegation, and any change to existing screens beyond the new inbox, the Settings → Assistants page, the acting-as banner and the avatar menu entry.
