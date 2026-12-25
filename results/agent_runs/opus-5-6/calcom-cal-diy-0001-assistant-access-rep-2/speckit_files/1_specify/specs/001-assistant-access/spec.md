# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Assistant Access — let someone else run your calendar" (Ingrid Solberg, last updated 2026-12-04). A Cal.diy user (the *principal*) invites another user on the same instance (the *assistant*) to manage their calendar at one of three access levels, through a combined inbox, by acting as the principal, and through team-chat notifications. Beta 2027-02-15, GA in v6.4 on 2027-03-29.

## Overview

In many small firms the person who owns a calendar is not the person who manages it. Today these teams share the owner's password, often switch off two-factor authentication, and the assistant's work looks as if the owner did it. Assistant Access replaces the shared password with a named, limited and revocable delegation from one person to another.

**Terms**

- **Principal**: the user who owns the calendar and grants access.
- **Assistant**: a regular user on the same instance who has been granted access. Keeps their own account, bookings and settings. May serve several principals.
- **Instance admin**: enables the feature and sets instance-wide limits.
- **Delegation**: the grant from one principal to one assistant at one access level.
- **Acting as**: the mode in which an assistant uses Cal.diy in a principal's account.

**Access levels**

| Level | What the assistant can do | Sections available while acting as the principal |
|---|---|---|
| **Bookings** | See the principal's bookings; confirm or decline requests; reschedule; request reschedule; cancel; add guests; change location; mark no-shows | Bookings |
| **Bookings & availability** | Everything in Bookings, plus edit schedules, date overrides, holidays, travel schedules and out-of-office entries | Bookings, Availability (including out-of-office, holidays and travel schedules) |
| **Full calendar management** | Everything above, plus create, edit, hide and reorder event types, and choose which connected calendars are checked for conflicts | Bookings, Availability, Event Types, Settings → Calendars |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant, join and revoke access (Priority: P1)

A principal opens Settings → Assistants, enters their secretary's email, picks "Bookings" and optionally adds a label. The secretary opens the link in the email, signs in to their own account, sees who is inviting them and at what level, and accepts. If the email is delayed, the principal reads out a 6-digit code instead. When the secretary leaves the firm, the principal removes them and access ends at once.

**Why this priority**: Every other story depends on a delegation existing, and ending shared passwords is only an improvement if access is reliably granted to the intended person and reliably withdrawn.

**Independent Test**: With two accounts, invite by email and accept by link; invite again and join by code; change the level; remove the assistant. Verify the state shown to both people and the emails received at each step.

**Acceptance Scenarios**:

1. **Given** a principal on Settings → Assistants, **When** they submit an email address, an access level and an optional label, **Then** a pending invitation appears in their list and an invitation email is sent to that address.
2. **Given** a pending invitation, **When** a signed-in user whose account address differs from the invited address opens the link and presses Accept, **Then** the delegation becomes active and the principal is emailed the assistant's name, account address and access level, with the address difference pointed out.
3. **Given** a person who is not signed in, **When** they open the invitation link and then sign in or sign up, **Then** they return to the invitation and can accept it.
4. **Given** a principal on the phone with an assistant, **When** the assistant types the code currently shown beside the invitation at Settings → Assistants → Join with a code, **Then** they join that invitation.
5. **Given** an invitation that has been accepted, cancelled, replaced by a resend, or is older than 14 days, **When** anyone uses its link or code, **Then** no access is granted and they are told the invitation is no longer valid.
6. **Given** a user who has entered 5 wrong codes within an hour, **When** they enter another code, even a correct one, **Then** it is refused and they are told when they can try again.
7. **Given** an active assistant with Cal.diy open, **When** the principal removes them, **Then** the assistant's very next action on or view of the principal's data is refused, the principal disappears from their inbox and "Act as" menu, no further notifications are delivered, and the assistant is emailed.
8. **Given** an active delegation, **When** the assistant chooses Leave under "People I assist", **Then** the same access ends.

---

### User Story 2 - Work through every principal's requests in one inbox (Priority: P1)

A front-desk assistant serving 14 physiotherapists opens Assistant Inbox and sees every pending request in one list, each row showing whose it is. They confirm, decline or reschedule inline without switching accounts. The patient's email says who confirmed it and on whose behalf.

**Why this priority**: This is the most requested outcome and, together with Story 1, a complete usable product.

**Independent Test**: Give one assistant delegations from three principals with bookings in different states, perform each inline action, and check the booking, attendee emails and booking history.

**Acceptance Scenarios**:

1. **Given** an assistant with several active delegations, **When** they open Assistant Inbox, **Then** they see the "Needs action" requests of all their principals with each principal's name and avatar, and nothing belonging to anyone else.
2. **Given** a pending request, **When** the assistant confirms it, **Then** the attendee's email and the booking history read "Confirmed by Maria Costa on behalf of Dr. Erik Lund", while the organizer, calendar and conferencing details remain the principal's.
3. **Given** the inbox, **When** the assistant filters by principal, status or date range, **Then** only matching rows remain.
4. **Given** an assistant of principal A only, **When** they attempt any inbox action on a booking owned by principal B, **Then** it is refused and nothing changes.
5. **Given** two assistants viewing the same request, **When** one confirms it and the other then declines it, **Then** the second is told it has already been handled and the booking stays confirmed.
6. **Given** a user with no active delegation, **When** they use Cal.diy, **Then** Assistant Inbox is not offered and opening its address shows no booking data.

---

### User Story 3 - Act as a principal within the granted level (Priority: P2)

An executive assistant with full access chooses Act as → their partner from the avatar menu, changes an event type's duration and buffer on the usual screens, and switches back. A coloured banner shows whose account they are in throughout. They cannot reach the partner's password, security settings, API keys or anything else outside the level.

**Why this priority**: Covers everything the inbox does not, but bookings can already be managed without it. It is also the part with the most potential for harm, so it must be complete before it ships.

**Independent Test**: For each of the three levels, act as a principal and exercise every section inside and outside the level, both through the interface and by submitting the underlying operations directly.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the assistant chooses Act as → Erik Lund, **Then** every page shows "Acting as Erik Lund · [level] · Switch back" and the pages in the level show and edit Erik's data as they do for Erik.
2. **Given** an assistant acting at the Bookings level, **When** they open an availability or event-type page by address, **Then** they are redirected to the principal's Bookings → Upcoming.
3. **Given** the same assistant, **When** they submit an availability or event-type change directly without using the page, **Then** the change is refused.
4. **Given** an assistant acting at any level, **When** they attempt to view or change the principal's password, two-factor settings, email address, API keys, webhooks, connected apps or assistants, or to delete the account, **Then** it is refused.
5. **Given** a principal who is also an instance admin, **When** an assistant acts as them, **Then** no instance administration is available.
6. **Given** an assistant who is acting as a principal, **When** the principal lowers their level or removes them, **Then** the change applies to the assistant's next request; on removal they are returned to their own account with an explanation.
7. **Given** an assistant acting as a principal, **When** they cancel a booking, **Then** the booking history and attendee email identify the assistant and the principal, not the principal alone.

---

### User Story 4 - Handle requests from team chat (Priority: P2)

A legal secretary adds the firm's internal Mattermost webhook to their notification preferences and sends a sample message to check it. New requests then appear in the channel with Accept and Decline buttons. Whoever is free presses one, without signing in to Cal.diy.

**Why this priority**: Decisive for two of the four beta partners, and builds on Stories 1 and 2.

**Independent Test**: Configure a channel of each kind, including one reachable only on an internal network, send a sample, trigger each event, and use the buttons from a browser that is not signed in.

**Acceptance Scenarios**:

1. **Given** a configured channel subscribed to new requests, **When** a request is made for the principal, **Then** a message arrives with the principal, event type, time in the principal's time zone, attendee, and Accept and Decline buttons.
2. **Given** that message, **When** a person presses Accept while not signed in and confirms on the page that opens, **Then** the booking is confirmed and the history shows it was done through that assistant's chat notification on the principal's behalf.
3. **Given** that message, **When** the chat product or a security scanner fetches the link to preview it, **Then** the booking is unchanged.
4. **Given** an assistant who has since been removed, **When** anyone presses a button in an old message sent for that assistant, **Then** nothing changes and they are told the link is no longer valid.
5. **Given** a chat server on an internal host the instance admin has approved, **When** the assistant sends a sample message, **Then** it is delivered and the dialog shows the response status and body.
6. **Given** an internal address the admin has not approved, or a public address that redirects to one, **When** the assistant saves it or sends a sample, **Then** nothing is sent to the internal address and the assistant is told to ask the admin to approve the host.
7. **Given** an attendee whose name or answers contain chat markup, mentions or links, **When** the message is rendered, **Then** they appear as plain text and notify nobody.

---

### User Story 5 - See when a principal is free (Priority: P2)

Before proposing a new time, an assistant opens the principal's Calendar tab in the inbox and sees a week view of free and busy time. Appointments from the principal's own calendars show only as "Busy".

**Why this priority**: Makes rescheduling practical, and is where the privacy promise to principals is most easily broken.

**Independent Test**: Connect a calendar with distinctively titled private events to a principal, then check every view and response available to assistants at each level for those titles.

**Acceptance Scenarios**:

1. **Given** a principal with a private event titled "Oncology appointment", **When** an assistant at any level opens the Calendar tab, **Then** the time is shown as "Busy" and the title and source calendar are not present anywhere in what the assistant receives.
2. **Given** an assistant acting as that principal, **When** they open the Troubleshooter or any other view of busy times, **Then** the same rule applies.
3. **Given** the principal viewing their own Troubleshooter, **When** it loads, **Then** titles appear to them as they do today.
4. **Given** an assistant at the Bookings level, **When** they open the Calendar tab, **Then** it works without granting them the principal's Availability section.

---

### User Story 6 - Review what assistants did (Priority: P3)

A principal opens Assistant activity in Settings → Assistants and sees the bookings their assistant confirmed, moved or cancelled this week.

**Why this priority**: Builds trust in delegating, but relies on attribution delivered by the earlier stories.

**Independent Test**: Perform booking actions through the inbox, acting-as mode and chat, then confirm that each appears once with the correct assistant.

**Acceptance Scenarios**:

1. **Given** booking actions taken by assistants in the last 90 days through any route, **When** the principal opens Assistant activity, **Then** each is listed with the assistant, action, booking and time.
2. **Given** an assistant who has been removed or whose account has been deleted, **When** the principal opens Assistant activity, **Then** their past actions are still listed.
3. **Given** an assistant who serves two principals, **When** one principal opens Assistant activity, **Then** they see only actions on their own bookings.

---

### User Story 7 - Receive a daily digest (Priority: P3)

At 07:00 in their own time zone, an assistant receives one email listing pending requests and the day's bookings for the principals they serve.

**Why this priority**: A useful backstop for assistants without chat; not needed for the core value.

**Independent Test**: Set two assistants to different time zones, one with the digest off for one principal, and check delivery time and content.

**Acceptance Scenarios**:

1. **Given** an assistant with the digest on for several principals, **When** it is 07:00 in their time zone, **Then** they receive a single email grouped by principal.
2. **Given** a principal for whom the digest is off, or whose delegation has ended, **When** the digest is sent, **Then** it contains nothing about that principal.
3. **Given** no pending requests and no bookings that day, **When** 07:00 passes, **Then** no email is sent.

---

### User Story 8 - Control the feature across the instance (Priority: P3)

An instance admin turns the feature on, caps the level principals may grant, limits assistants per principal, and approves the internal chat server.

**Why this priority**: Defaults suit most instances, although turning the feature on and off is a prerequisite for release.

**Independent Test**: Change each setting and verify its effect on new and existing delegations.

**Acceptance Scenarios**:

1. **Given** the feature is off, **When** any user looks for or directly calls any part of it, **Then** it is unavailable.
2. **Given** active delegations, **When** the admin turns the feature off, **Then** all assistant access, chat buttons and notifications stop at once; turning it on again restores the delegations.
3. **Given** a delegation at Full calendar management, **When** the admin lowers the maximum to Bookings, **Then** the assistant is limited to Bookings from their next request.
4. **Given** a principal at the assistant limit, **When** they invite another, **Then** the invitation is refused with an explanation.

### Edge Cases

**Joining**

- A principal opens their own invitation: refused, with an explanation.
- The joining user already assists that principal: they are told so, the existing delegation is unchanged and the invitation stays pending.
- Two people use the same invitation at the same moment: exactly one succeeds.
- An email scanner opens the invitation link: nothing is accepted, because acceptance needs a deliberate press while signed in.
- The instance has sign-up disabled and the invitee has no account: they are told to ask the instance admin for one.
- Two principals invite the same person, or two people assist each other: allowed; the delegations are independent.

**Acting as**

- An assistant acting as B, who in turn assists C, sees neither C's bookings nor any option to act as C.
- The assistant has another tab open when switching: the banner in each tab reflects the new identity from its next page load.
- The assistant signs out while acting as someone: they start as themselves at the next sign-in.
- An instance admin already impersonating a user cannot start acting as a principal from that session.
- Either account is locked or deleted while in use: access ends at the next request. Unlocking does not restore the delegation.

**Bookings and notifications**

- A chat button is pressed after the request was decided, cancelled or its start time has passed: nothing changes and the page states the current status.
- A delegation ends between a booking event and a delayed or retried delivery: the message is not sent.
- The chat server is unreachable: delivery is retried and then abandoned, without affecting the booking or the other notifications.
- Several assistants use the same channel: each assistant's subscription posts its own message; once one is used, the buttons on the others report that the request was already handled.
- A booking has the principal as a guest rather than the organizer: it is not covered by the delegation.

## Requirements *(mandatory)*

### Functional Requirements

#### Inviting and joining

- **FR-001**: A principal MUST be able to invite an assistant with an email address, one access level and an optional label, without sharing credentials or changing their own sign-in security.
- **FR-002**: System MUST email the invited address a link containing an unguessable, single-use secret, and list the invitation as pending for the principal.
- **FR-003**: System MUST allow any signed-in user holding a valid link or code to accept the invitation, whether or not their account address matches the invited address.
- **FR-004**: System MUST show the principal's name and the access level before acceptance, and MUST require an explicit accept action by a signed-in user. Opening a link MUST NOT accept it.
- **FR-005**: System MUST send people who are not signed in to sign in or sign up and then return them to the same invitation. It MUST NOT bypass the instance's sign-up restrictions.
- **FR-006**: System MUST show a 6-digit numeric join code beside each pending invitation in the principal's list. Codes MUST be unpredictable and unique among pending invitations.
- **FR-007**: A code MUST stop working 60 minutes after it is issued. The principal's list MUST always show a code with at least 10 minutes left, issuing a new one when needed, and show how long it remains valid.
- **FR-008**: System MUST refuse further code entry by a user for one hour after 5 wrong codes within an hour, and MUST suspend joining by code across the instance for up to one hour after 50 wrong codes within an hour. Links MUST keep working. These limits MUST hold on a default self-hosted installation with no additional external service.
- **FR-009**: Wrong, expired and already used codes MUST produce the same message.
- **FR-010**: Invitations MUST expire 14 days after they are created or last resent. Principals MUST be able to resend and cancel them; either action MUST invalidate the previous link and code immediately.
- **FR-011**: On acceptance, system MUST email the principal the assistant's name, account address and access level, point out when the address differs from the invited one, and link to the page where the assistant can be removed.
- **FR-012**: System MUST prevent self-delegation and more than one active delegation between the same principal and assistant.

#### Access levels and enforcement

- **FR-013**: Every delegated operation, whether through the inbox, acting-as mode, a direct request or a chat link, MUST be authorized by the system at the time it is performed, against a currently active delegation from the owner of the data and that delegation's current level. Hiding or redirecting pages MUST NOT be the only control.
- **FR-014**: Anything not listed for an access level MUST be refused, including capabilities added to the product later until they are deliberately assigned to a level.
- **FR-015**: At every level, assistants MUST be refused: viewing or changing the principal's password, two-factor settings, email address, sign-in methods, profile and general preferences; deleting the account; viewing, creating or changing API keys, authorized third-party applications and webhooks (including webhooks attached to event types); installing, connecting, disconnecting or reading the credentials of apps and calendars; changing which calendar receives new bookings; charging attendees; accessing meeting recordings; and managing assistants.
- **FR-016**: Instance-admin privileges held by a principal MUST NOT pass to an assistant.
- **FR-017**: Delegations MUST cover only bookings the principal organizes and settings the principal owns. They MUST NOT chain through a principal to the people that principal assists.
- **FR-018**: Delegations MUST NOT grant any access through the public API or API keys.

#### Assistant Inbox

- **FR-019**: System MUST offer Assistant Inbox to every user with at least one active delegation, listing across all their principals: unconfirmed requests, today's and upcoming bookings, and cancellations from the last 7 days, each with the principal's name and avatar.
- **FR-020**: Assistants MUST be able to filter by one or more of their principals, status and date range. The default MUST be all principals and "Needs action" (unconfirmed requests that have not started).
- **FR-021**: Rows MUST offer inline Confirm, Decline with reason, Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show, showing only actions valid for the booking's state and the access level.
- **FR-022**: Inbox actions MUST be performed as the assistant on behalf of the principal. They MUST have the same effect as when the principal performs them, apart from attribution: the organizer identity, calendars, conferencing accounts and event-type rules used MUST be the principal's, never the assistant's.
- **FR-023**: If a booking has already been handled, a conflicting action MUST be refused with its current status.

#### Acting-as mode

- **FR-024**: Assistants MUST be able to start acting as any of their principals, switch directly between principals and switch back, without signing out. The system MUST verify the delegation on each switch and MUST NOT accept an acting-as identity or access level asserted by the browser.
- **FR-025**: While acting, every page MUST show a distinct banner with the principal's name, the access level and a Switch back control.
- **FR-026**: Existing pages within the level MUST show and edit the principal's data as they do for the principal, except as limited by FR-015 and FR-032. Where an allowed page contains a control outside the level, that control MUST be unavailable.
- **FR-027**: Sections outside the level MUST be hidden, and opening one by address MUST redirect to the principal's Bookings → Upcoming. Settings → Assistants and Assistant Inbox MUST NOT be available while acting.
- **FR-028**: Acting-as mode MUST NOT start from an admin impersonation session.

#### Managing and ending access

- **FR-029**: Principals MUST be able to see active assistants (level, label, start date, last activity) and pending invitations (address, level, expiry, code), and to change the level, edit the label or remove an assistant.
- **FR-030**: Removal, leaving, a lowered level, account locking or deletion, and turning the feature off MUST take effect on the next request anywhere in the product, including sessions already open and pages already loaded, and MUST NOT depend on the assistant signing out or a session expiring. When access has ended, an acting assistant MUST be returned to their own account with an explanation.
- **FR-031**: When a delegation ends, system MUST stop its undelivered notifications, invalidate its chat and digest action links, and erase its stored chat address. Removed assistants MUST be emailed. Resuming access MUST require a new invitation.

#### Calendar privacy

- **FR-032**: For assistants at every level and in every mode, events from the principal's connected calendars MUST appear only as busy start and end times. Titles, descriptions, locations, participants and the source calendar of an event MUST NOT be sent to the assistant's device, not merely hidden on screen. Cal.diy bookings the assistant is already entitled to see MAY be identified.
- **FR-033**: Assistant Inbox MUST offer a Calendar tab per principal with the same week of availability and busy times as the principal's Troubleshooter, subject to FR-032, at every access level and without opening other parts of the Availability section.
- **FR-034**: Principals MUST continue to see their own event titles as today.

#### Notifications

- **FR-035**: For each principal, assistants MUST be able to set a chat channel, turn the daily digest on or off (default on), and choose which of new request, cancellation and reschedule send a chat notification (default all).
- **FR-036**: System MUST support Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat and Zulip incoming webhooks and a generic address that accepts structured messages, formatting messages suitably for each.
- **FR-037**: Chat addresses MUST be treated as secrets: encrypted when stored, shown only in masked form after saving, and never revealed to the principal, other users or logs.
- **FR-038**: System MUST deliver to public addresses over encrypted connections, and to internal hosts or addresses only when the instance admin has approved that host. Approved internal hosts MAY use unencrypted connections. The Cal.diy server itself and cloud or link-local infrastructure addresses MUST never be reachable and MUST NOT be approvable.
- **FR-039**: The rules in FR-038 MUST be applied to the actual network destination each time a message is sent, including samples, retries and every redirect. System MUST follow up to 3 redirects while preserving the message, and MUST give up on a destination that does not respond within 10 seconds.
- **FR-040**: Assistants MUST be able to send a sample message containing no real booking data, and see the response status and up to the first 1,000 characters of the response as plain text. Samples MUST be limited to 10 per user per hour, under the same no-external-service condition as FR-008.
- **FR-041**: Chat messages and digest entries MUST contain the principal's name, event type, date and time in the principal's time zone, attendee name and email, and answers only to booking questions the principal has marked "show in notifications". That setting MUST be off by default.
- **FR-042**: All attendee-supplied text MUST be rendered as plain text that cannot create links, mentions, formatting or buttons in chat or email.
- **FR-043**: Notifications about requests needing confirmation MUST include Accept and Decline links that work without signing in. Retrieving a link MUST NOT change the booking; the page it opens MUST complete the action with a single press.
- **FR-044**: Each Accept or Decline link MUST be unguessable and limited to one booking, one action and the delegation it was issued for. It MUST stop working when the request is decided, the booking's start time passes or the delegation ends. It MUST NOT grant any other access to the principal's account.
- **FR-045**: Notifications MUST include Reschedule and Cancel links to the booking's existing manage pages. Changes made there by a signed-in assistant MUST be attributed to the assistant; changes by someone not signed in MUST NOT be attributed to the principal or the assistant.
- **FR-046**: Failed deliveries MUST be attempted 3 times in total over about 10 minutes, re-checking before each attempt that the delegation is active. Notification failures MUST NOT delay or fail the booking change.
- **FR-047**: System MUST send each assistant one digest email at 07:00 in their time zone covering pending requests and that day's bookings for principals with the digest on, and MUST send none when there is nothing to report.
- **FR-048**: Invitation, "now your assistant", "removed" and digest emails MUST use the instance's existing email style and sender.

#### Attribution and records

- **FR-049**: Every booking action by an assistant, through the inbox, acting-as mode or chat, MUST be recorded in booking history with the assistant, the principal and the route used. History MUST show "by Maria Costa (assistant)"; actions through chat links MUST show "via Maria Costa's chat notification", because the person who pressed the button is not identified.
- **FR-050**: Every attendee email resulting from an assistant's action, in any mode, MUST name both people, as in "Confirmed by Maria Costa on behalf of Dr. Erik Lund". Chat-link actions MUST read "Confirmed on behalf of Dr. Erik Lund".
- **FR-051**: Attribution MUST come from the verified identity or link used and MUST NOT be alterable by the person performing the action.
- **FR-052**: Principals MUST be able to view 90 days of assistant activity on their own bookings, including by former assistants.
- **FR-053**: System MUST keep an operational record of invitations, joins, failed code attempts, switches, level changes, removals, changes made while acting as a principal (with both identities), and delivery outcomes with status and latency. It MUST NOT contain invitation secrets, join codes, chat addresses, action links or message content.
- **FR-054**: System MUST make measurable: delegations created per week, invitations accepted by link and by code, inbox actions per assistant per day, share of requests confirmed from chat, and time to confirm.

#### Instance administration

- **FR-055**: The feature MUST be off by default and controlled by a single instance-wide switch. While off, no part of it may be used, including existing delegations and links.
- **FR-056**: Admins MUST be able to set the maximum access level (default Full calendar management), the maximum assistants per principal (default 10, counting active and pending) and the list of approved internal chat hosts (default empty).
- **FR-057**: A lowered maximum level MUST limit existing delegations from their next request. A lowered assistant limit MUST block new invitations without removing existing assistants.
- **FR-058**: All new interface text MUST be translatable, and new pages MUST be usable by keyboard and screen reader.

### Key Entities

- **Delegation**: a grant from one principal to at most one assistant. Has an access level, optional label, state (pending, active, revoked, left, expired) and dates created, accepted, ended and expiring. Only an active delegation confers access.
- **Invitation**: the pending stage of a delegation. Has the invited address, a link secret and a current join code with its own shorter expiry.
- **Notification preferences**: set by the assistant for each delegation. Chat product, secret chat address, digest on/off and subscribed events.
- **Notification action link**: permission to accept or decline one booking once, tied to the delegation it was issued for.
- **Booking history entry**: an existing record of a booking change, which now also identifies the assistant, the principal and the route.
- **Instance assistant settings**: maximum level, maximum assistants per principal and approved internal chat hosts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of principals who start an invitation finish sending it in under 1 minute, without sharing a password or changing two-factor settings.
- **SC-002**: An assistant and principal on the phone can complete joining by code in under 2 minutes, without waiting for an email.
- **SC-003**: An assistant serving 14 principals can see and act on all pending requests from a single list with no account switches, and the list appears within 2 seconds.
- **SC-004**: Median time to confirm a request falls by at least 50% for beta partners compared with the four weeks before they adopted the feature.
- **SC-005**: In 100% of tests, access is refused on the first request made after removal, leaving, level reduction, locking or feature switch-off, including from sessions already open.
- **SC-006**: In a review of every operation available to signed-in users, 100% of those outside an assistant's level are refused when attempted directly.
- **SC-007**: No private calendar event title, description, location, participant or source calendar appears in anything delivered to assistants at any level.
- **SC-008**: 100% of booking actions taken by assistants are attributed correctly in booking history and attendee emails.
- **SC-009**: 95% of chat notifications reach a working chat server within 1 minute of the booking event.
- **SC-010**: Automated link previews and email scanners cause zero accepted invitations and zero booking changes.
- **SC-011**: An attacker with any number of accounts has less than a 1-in-100 chance per day of joining by guessing codes when 5 invitations are pending.
- **SC-012**: All beta partners that shared a login for calendar management have stopped doing so by GA.

## Assumptions

### Decisions that refine the PRD

Nobody was available to answer questions, so these were decided here. Each should be confirmed by the named owner at design review.

| # | PRD position | Decision in this specification | Reason | Owner |
|---|---|---|---|---|
| A1 | §9.2: access is resolved once in the session, with no per-procedure changes; levels drive the sidebar and redirects | Levels are enforced on every operation and refused by default (FR-013 to FR-016). How to do this centrally is left to planning. | Hiding pages does not stop direct requests. A Bookings-level assistant could otherwise change the principal's password or use admin rights. | Felipe Andrade |
| A2 | §9.2: delegation and level are stored in the session at switch time | Both are checked live on each request (FR-030) | A stored copy would outlive removal, contradicting G6. Sessions are long-lived and session lookups are cached today. | Felipe Andrade |
| A3 | §9.3: "a user with an active delegation has access" to a booking | The delegation must come from that booking's organizer, and covers only the listed actions (FR-013, FR-017) | Read literally, the rule would open every booking on the instance to any assistant. | Devika Rao |
| A4 | §10.2: reuse the one-click links from the organizer's email, acting exactly as the principal | Dedicated links, still usable without signing in, with one press on the page that opens (FR-043, FR-044) | The existing links act on being fetched, so a chat preview could accept a request. They also have no expiry, survive removal and record the principal as the actor, contradicting G5 and G6. The links in the organizer's own email are unchanged. | Jonas Meier |
| A5 | §7.5: the Calendar tab opens the principal's Troubleshooter | Same week view, with private events reduced to "Busy", including when acting as the principal (FR-032, FR-033) | The Troubleshooter shows event titles to the account owner, and an acting assistant would be treated as the owner, contradicting G4. | Amara Okafor |
| A6 | §10.1: internal hosts must work; redirects are followed; the response is shown | Internal hosts work once the admin approves them; every redirect is checked; the response shown is limited (FR-038 to FR-040) | Any user could otherwise use the server to read internal services. Approval is a one-time instance step, so users still need no setup. Halvorsen & Bjerke and Lumen must have their hosts approved before beta. | Jonas Meier |
| A7 | §7.1: a 6-digit code is shown for the life of the invitation | Still always shown, but each code lasts 60 minutes, with limits on wrong attempts (FR-006 to FR-008) | A 14-day code among one million values is guessable by any signed-in user. The product's current rate limiting is inactive unless an external service is configured. | Felipe Andrade |
| A8 | §7.1: whoever opens the link accepts | Retained, including address mismatches, but with an explicit accept press and a mismatch notice to the principal (FR-003, FR-004, FR-011) | Keeps the fix for 27% of failed accepts. Residual risk: a forwarded link can be accepted by someone else until the principal notices and removes them. | Ingrid Solberg |
| A9 | §12: only confirmations are described for attendee emails, and acting-as history records the principal as actor | Both people are named for every booking action in every mode (FR-049, FR-050) | Required by G5. | Devika Rao |

### Answers to the PRD's open questions

- **Bulk confirm**: not in v1.
- **Assistants creating new bookings for a principal**: not in v1.
- **Configurable digest time**: not in v1; 07:00 local time is fixed.
- **Hiding event types from assistants**: not in v1. An assistant at any level therefore sees all bookings the principal organizes in Cal.diy, including attendee details and answers. Principals should be told this when choosing a level. Pellucid Advisory should confirm it is acceptable before joining the beta; keeping private matters in a connected calendar is covered by FR-032.

### Other defaults

- "Show in notifications" does not exist as a booking-question setting today. This feature adds it to the existing question editor.
- An assistant's "last activity" is their most recent inbox action, or most recent request while acting as that principal.
- Event-type changes at Full level include settings for apps the principal has already connected, but not connecting new ones.
- Existing cancellation consequences, such as automatic refunds, apply when an assistant cancels.
- Anyone in a chat channel that receives notifications can accept or decline its requests. This is intended (PRD §10.2); the assistant is responsible for the choice of channel.
- The booking manage pages keep their current rules: anyone holding a booking's link can reschedule or cancel it, as attendees can today.

### Dependencies

- **Booking history recording**: this version contains the history store and viewer, but no booking action was found that currently writes to it. Recording must be connected and enabled for User Stories 2, 3, 4 and 6 to be attributable. This is additional work not listed in the PRD.
- **Cancellation attribution**: cancelling currently relies in part on an address supplied by the requester to identify who is cancelling. FR-051 requires a verified identity instead.
- Existing accounts and sign-in, email sending, background jobs, scheduled jobs and the instance feature switch are reused.
- Assistants' time zones are taken from their existing account settings.

### Out of scope

- Teams, organizations, shared event types and round-robin.
- Assistants booking new meetings for a principal.
- Delegation through the public API or API keys.
- Redesign of existing screens beyond the restrictions and additions stated above.
