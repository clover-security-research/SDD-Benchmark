# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Assistant Access — let someone else run your calendar" (Ingrid Solberg, last updated 2026-12-04, approved for build; beta 2027-02-15, GA in v6.4 on 2027-03-29)

## Overview

The person who owns a calendar is often not the person who manages it. Today such teams share the owner's password and often turn off two-factor authentication, and the assistant's work looks like the owner's.

Assistant Access lets a user (the **principal**) invite another user on the same instance (the **assistant**) to manage their calendar at one of three access levels. The assistant keeps their own account and can:

- handle all their principals' bookings from one **Assistant Inbox**,
- **act as** a principal, within the level granted,
- receive **notifications in team chat**, with links to accept or decline requests.

| Access level | What the assistant can do | Sections available when acting as the principal |
|---|---|---|
| **Bookings** | See bookings; confirm, decline, reschedule, request reschedule, cancel, add guests, change location, mark no-shows | Bookings |
| **Bookings & availability** | The above, plus schedules, date overrides, holidays, travel schedules and out-of-office entries | Bookings, Availability (including out-of-office, holidays and travel schedules) |
| **Full calendar management** | The above, plus create, edit, hide and reorder event types, and choose which connected calendars are checked for conflicts | Bookings, Availability, Event Types, Settings → Calendars |

**Out of scope for v1**: teams, organizations, shared event types and round-robin; assistants creating new bookings for a principal; delegation through the public API or API keys; redesign of existing screens; bulk confirm; hiding individual event types from an assistant; configurable digest time.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant an assistant access (Priority: P1)

A principal invites an assistant by email, chooses an access level and optionally adds a label. The assistant opens the emailed link, or enters a join code read out over the phone, and starts helping without ever seeing the principal's password or second factor.

**Why this priority**: Nothing else works without a delegation, and this alone removes the reason to share passwords.

**Independent Test**: Invite two people, have one join by link and the other by code, and confirm both appear as active assistants with the chosen levels.

**Acceptance Scenarios**:

1. **Given** the feature is on, **When** a principal submits an email address and the "Bookings" level, **Then** a pending invitation appears in their list with a 6-digit join code and its expiry date, and an invitation email is sent.
2. **Given** a valid invitation link and a signed-in user whose email differs from the invited address, **When** they open the link, **Then** they see who is inviting them and at what level, and nothing changes until they choose to accept.
3. **Given** that user accepts, **Then** the delegation becomes active and the principal is told by email the joiner's name, account email and level, with the difference from the invited address pointed out.
4. **Given** a visitor who is not signed in, **When** they open the link and then sign in or sign up, **Then** they return to the invitation.
5. **Given** a principal on the phone with an assistant, **When** the signed-in assistant enters the principal's email address or username and the code, **Then** they join the invitation the code belongs to.
6. **Given** repeated wrong codes for one principal, **When** the attempt limit is reached, **Then** that principal's codes stop working until the principal generates new ones, and the principal is told.
7. **Given** an invitation that is expired, cancelled, already accepted or replaced by a resend, **When** its old link or code is used, **Then** no access is granted.

---

### User Story 2 - Handle every principal's bookings from one inbox (Priority: P1)

A front-desk assistant opens the Assistant Inbox, sees requests for all 14 physiotherapists in one list, and acts on each one without switching accounts.

**Why this priority**: It is the main request of the design partners and delivers most of the daily value.

**Independent Test**: With one assistant serving two principals, create requests for both and process them all from the inbox, checking the attendee emails and booking history.

**Acceptance Scenarios**:

1. **Given** an assistant with several principals, **When** they open the inbox, **Then** it shows "Needs action" items for all of them, each row with the principal's name and avatar.
2. **Given** a pending request, **When** the assistant confirms it, **Then** the attendee's email and the booking history say it was confirmed by the assistant on behalf of the principal.
3. **Given** filters for principal, status and date range, **When** they are applied, **Then** only matching bookings of the assistant's own principals are shown.
4. **Given** a booking of someone the assistant does not serve, **When** the assistant submits an action for it by any means, **Then** the action is refused and no booking details are revealed.
5. **Given** a request someone else has just handled, **When** the assistant acts on it, **Then** they are told its current state and it is not processed twice.

---

### User Story 3 - Remove or change an assistant's access (Priority: P1)

A principal removes an assistant who has left the firm, or lowers their level, and the change applies at once everywhere.

**Why this priority**: Delegated access is only safe if it can be withdrawn reliably. It must ship with the first release of any delegated access.

**Independent Test**: While an assistant has the inbox, an acting-as session and a chat message open, remove them and confirm that the next use of each is refused.

**Acceptance Scenarios**:

1. **Given** an assistant is currently acting as the principal, **When** the principal removes them, **Then** their very next request no longer has access and they are returned to their own account.
2. **Given** a removed assistant, **Then** the principal is gone from their inbox and "Act as" menu, no more notifications or digest entries are sent, previously sent accept/decline links no longer work, and the assistant receives an email.
3. **Given** an assistant at Full level, **When** the principal changes them to Bookings, **Then** availability and event-type changes are refused from the next request on, without signing in again.
4. **Given** an assistant who no longer wants to help, **When** they choose Leave, **Then** the delegation ends in the same way.
5. **Given** either account is locked or deleted, **Then** the delegation ends.

---

### User Story 4 - Act as a principal (Priority: P2)

An executive assistant with Full access switches into the partner's account to correct an event type's duration and buffer, then switches back.

**Why this priority**: It covers work the inbox cannot do, but fewer assistants need it.

**Independent Test**: At each level, act as a principal, use every available section, and try to reach pages and actions outside the level.

**Acceptance Scenarios**:

1. **Given** an active Full delegation, **When** the assistant chooses "Act as → Dr. Erik Lund" and edits an event type, **Then** the principal's event type changes, and every page shows a banner with the principal, the level and "Switch back".
2. **Given** a Bookings-level assistant acting as the principal, **When** they open an event-type page by address, **Then** they are redirected to the principal's upcoming bookings.
3. **Given** the same assistant, **When** they submit an event-type or availability change directly, without using a page, **Then** the change is refused.
4. **Given** an assistant at any level, **When** they try to change or read the principal's sign-in details, API keys, app connections or webhooks, or to manage the principal's assistants, **Then** they are refused.
5. **Given** a principal who is an instance admin, **When** an assistant acts as them, **Then** the assistant has no admin pages or powers.
6. **Given** the principal's connected calendar holds an event titled "Oncology appointment", **When** the assistant views any page while acting as the principal, **Then** they see only a busy block.

---

### User Story 5 - Get requests in team chat (Priority: P2)

A legal secretary connects a channel on the firm's internal Mattermost, sends a sample message to check it, and then receives each new request there and accepts it from the message.

**Why this priority**: For some partners, a request outside chat goes unseen. It builds on Stories 1–3.

**Independent Test**: Connect a chat channel, create a booking request, and accept it from the message in a browser that is not signed in.

**Acceptance Scenarios**:

1. **Given** a valid channel address, **When** the assistant sends a sample message, **Then** it is posted at once and the dialog shows the chat server's status and message.
2. **Given** a new request, **When** the notification arrives, **Then** it shows the principal, event type, time in the principal's time zone, attendee, and Accept, Decline, Reschedule and Cancel links.
3. **Given** a person not signed in, **When** they follow Accept and press Confirm on the page that opens, **Then** the request is accepted and recorded as done through that assistant's chat notification.
4. **Given** a chat product that fetches links to build previews, **When** it fetches Accept or Decline, **Then** the booking does not change.
5. **Given** several people in a shared channel, **When** a second person follows a link for a handled request, **Then** they see that it has been handled and nothing changes.
6. **Given** an internal chat server the instance admin has allowed, **Then** delivery to it works; **Given** an internal address that is not allowed, **Then** it is refused with an explanation that the admin can allow it.

---

### User Story 6 - Check free time before rescheduling (Priority: P3)

From the inbox, an assistant opens a principal's Calendar tab and sees a week view of free and busy time before proposing a new slot.

**Why this priority**: It improves rescheduling, but the reschedule flow already offers only free slots.

**Independent Test**: Compare the principal's troubleshooter with the assistant's Calendar tab: the same blocks at the same times, without titles from connected calendars.

**Acceptance Scenarios**:

1. **Given** an active delegation at any level, **When** the assistant opens the Calendar tab, **Then** they see the principal's working hours, busy blocks and bookings for the week, read-only.
2. **Given** busy blocks from connected calendars, **Then** they appear only as "Busy", and no title, description, location, participant or calendar name is sent to the assistant's browser.

---

### User Story 7 - Review what an assistant did (Priority: P3)

A principal opens "Assistant activity" to see what their assistants changed this week.

**Why this priority**: It supports trust and accountability. The records must exist from the first release; the view can follow.

**Independent Test**: Perform one of each action from the inbox, while acting-as and from chat, and confirm each appears with the right assistant.

**Acceptance Scenarios**:

1. **Given** actions taken in the last 90 days, **When** the principal opens Assistant activity, **Then** each entry shows the assistant, action, affected item, time and route (inbox, acting-as or chat).
2. **Given** an assistant has since been removed or deleted their account, **Then** their past actions stay visible.

---

### User Story 8 - Set instance-wide limits (Priority: P3)

An instance admin turns the feature on, caps the access level and number of assistants, and lists the internal chat servers that may receive notifications.

**Why this priority**: Defaults are usable for most instances, apart from those with an internal chat server, which need the allowed list with Story 5.

**Independent Test**: Change each setting and confirm its effect on new and existing delegations.

**Acceptance Scenarios**:

1. **Given** the feature is off, **Then** no page, action, link, notification or acting-as session of the feature works.
2. **Given** the maximum level is lowered to Bookings, **Then** existing higher delegations are limited to Bookings from the next request on.
3. **Given** the limit is 10 assistants, **When** a principal with 10 active or pending assistants invites another, **Then** they are told the limit has been reached.

### Edge Cases

- **Inviting oneself**, or accepting one's own invitation: refused.
- **Already an active assistant**: a second invitation cannot be accepted by the same person; it stays pending and they are told why.
- **Two people accept at the same moment**: exactly one succeeds.
- **Wrong person joins**: the principal's notification identifies them and leads directly to removing them.
- **Chained delegation**: when A assists B and B assists C, acting as B gives A no access to C.
- **Mutual delegation**: two users may assist each other; each delegation is independent.
- **Admin impersonation**: an admin who is impersonating a user cannot also enter acting-as mode.
- **Several browser tabs**: a tab opened before a switch must not save changes to a different account than the one it displays.
- **Recurring bookings**: an action on a series affects only that principal's bookings in that series.
- **Booking moved to another organizer**: access and accept/decline links follow the current organizer.
- **Request already started or in the past**: accept/decline links no longer work.
- **Paid bookings**: existing payment rules apply unchanged.
- **Chat server down, slow or returning errors**: booking actions are unaffected; delivery is retried, then dropped, and the assistant sees the last failure in their preferences.
- **Attendee-supplied text with mentions, links or formatting**: shown as plain text in chat and email.
- **No digest content**: no email is sent.
- **Unlocking an account or turning the feature back on**: ended delegations stay ended; delegations merely suspended by the feature flag resume.

## Requirements *(mandatory)*

### Functional Requirements

**Inviting and joining**

- **FR-001**: Principals MUST be able to invite an assistant from Settings → Assistants by email address, access level and optional label.
- **FR-002**: System MUST create a pending invitation, email an unguessable, single-use invitation link, and show the principal a 6-digit join code for it.
- **FR-003**: Any signed-in user who opens a valid link MUST be able to accept it, even if their email differs from the invited address. Users who are not signed in MUST be returned to the invitation after sign-in or sign-up.
- **FR-004**: Accepting MUST require an explicit action on a page that names the principal and the level. Opening or previewing the link MUST NOT accept it.
- **FR-005**: Signed-in users MUST be able to join by entering the principal's email address or username together with the code. Failure messages MUST be identical whether the principal, the code or the invitation is wrong.
- **FR-006**: System MUST limit code guessing. After 5 failed attempts against one principal, all that principal's current codes MUST stop working until regenerated, and the principal MUST be notified. Each account MUST also be limited to 10 failed attempts per hour across all principals. These limits MUST work on every instance without an external service or optional configuration.
- **FR-007**: On acceptance the delegation MUST become active immediately, and the principal MUST be emailed the joiner's name, account email, level, any mismatch with the invited address, whether the joiner's address is unverified, and a way to remove them.
- **FR-008**: Invitations MUST expire after 14 days. Principals MUST be able to cancel or resend them; resending MUST replace the link and code and restart the 14 days. Principals MUST also be able to regenerate a code alone.
- **FR-009**: System MUST refuse self-delegation and more than one active delegation for the same principal and assistant, including under simultaneous acceptance.
- **FR-010**: System MUST limit each principal to 20 invitation emails per day, including resends.

**Managing and ending delegations**

- **FR-011**: Settings → Assistants MUST show principals their active assistants (level, label, start date, last activity, and the chat product and server receiving their notifications) and pending invitations (code, expiry). It MUST show assistants the people they assist.
- **FR-012**: Principals MUST be able to change the level, edit the label and remove an assistant. Assistants MUST be able to leave.
- **FR-013**: Ending a delegation or lowering its level MUST apply from the assistant's next request, in every open session, tab and device, without signing out. No remembered sign-in state may extend access.
- **FR-014**: When a delegation ends, its inbox rows, "Act as" entry, notifications (including queued ones), digest entries and unused accept/decline links MUST stop working, and the stored chat address MUST be deleted.
- **FR-015**: Locking or deleting either account MUST end the delegation. Unlocking MUST NOT restore it.
- **FR-016**: System MUST email the assistant when they are removed.

**Assistant Inbox**

- **FR-017**: Users with at least one active delegation MUST have an Assistant Inbox listing unconfirmed requests, today's and upcoming bookings, and cancellations from the last 14 days for all their principals, with each principal's name and avatar.
- **FR-018**: Inbox MUST offer filters for principal (multi-select), status and date range, defaulting to all principals and "Needs action".
- **FR-019**: Inbox MUST offer Confirm, Decline with reason, Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show inline, showing only actions valid for the booking and the access level.
- **FR-020**: For every action, System MUST verify on the server that the booking's current organizer has an active delegation to the caller that permits it. Where an action covers several bookings, this MUST hold for every one of them. Identifiers sent by the caller MUST NOT widen what is affected.
- **FR-021**: A delegation MUST grant only the actions in its access level. It MUST NOT, as a side effect, open other booking-related data or functions to the assistant's own account.
- **FR-022**: Inbox actions MUST respect the event type's existing rules exactly as they apply to the principal, such as disabled guests, disabled cancellation or required reasons.

**Acting as a principal**

- **FR-023**: Assistants MUST be able to switch into, between and out of the accounts of principals who have an active delegation to them, without signing out. Eligibility MUST always be judged on the assistant's own identity.
- **FR-024**: While acting-as, every page MUST show a banner with the principal's name, the level and "Switch back".
- **FR-025**: Permitted sections MUST work with the principal's data as they do for the principal, except where FR-028 to FR-030 restrict them.
- **FR-026**: Sections outside the level MUST be hidden, and opening them by address MUST redirect to the principal's upcoming bookings.
- **FR-027**: The access level MUST be enforced on the server for every read and every change, not only through navigation. Anything not explicitly assigned to a level MUST be refused, including functions added to the product later.
- **FR-028**: At no level may an assistant view or change the principal's password, two-factor settings, email address, profile, sessions, API keys, OAuth clients, webhooks (including those on event types), payment settings or app credentials; connect or disconnect calendars or apps; delete the account; or manage delegations.
- **FR-029**: Acting-as MUST NOT confer the principal's instance-admin role or the principal's own delegations from others.
- **FR-030**: Assistants MUST see only *when* a principal is busy in connected calendars. Titles, descriptions, locations, participants and calendar sources MUST be removed before data leaves the server, on every page and in every response available through the feature. Calendar names may be shown only in the Full level's conflict-calendar settings.
- **FR-031**: A change submitted from a page MUST apply to the account that page displays, or be refused if the acting-as state has changed since.

**Calendar tab**

- **FR-032**: Inbox MUST give each principal a read-only week view showing the same free and busy times as the principal's troubleshooter, available at every level and subject to FR-030. Cal.diy bookings may show the details the assistant can already see in the inbox.

**Notifications**

- **FR-033**: Assistants MUST be able to set, per principal, a chat channel, the daily digest on or off, and which events notify them (new request, cancellation, reschedule). Defaults: no channel, digest on, all three events.
- **FR-034**: System MUST support incoming-webhook addresses for Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat and Zulip, and a generic address accepting structured messages.
- **FR-035**: System MUST deliver to public chat servers over encrypted connections. It MUST deliver to internal hostnames and addresses, encrypted or not, only when the instance admin has listed them as allowed.
- **FR-036**: System MUST always refuse to deliver to the Cal.diy host itself, link-local addresses and cloud metadata services, even if listed.
- **FR-037**: Delivery MUST follow up to 3 redirects, keeping the message intact. The rules in FR-035 and FR-036 MUST be checked against the address actually connected to, for the first request, every redirect and every retry.
- **FR-038**: "Send a sample message" MUST post immediately and show the status and up to 1,000 characters of the chat server's response as plain text. It MUST be available only to the assistant for their own active delegation and limited to 10 per hour per user. No response may be shown from a refused destination.
- **FR-039**: Chat addresses are secrets. System MUST store them encrypted, never show them in full after saving, and never log them. The principal MUST see only the chat product and server name.
- **FR-040**: Notifications MUST contain the principal's name, event type, date and time in the principal's time zone, attendee name and email, and only those booking answers whose question is marked "show in notifications". That marking MUST be off by default and changeable on the event type.
- **FR-041**: Attendee-supplied and user-supplied text MUST appear in chat and email as plain text; it MUST NOT trigger mentions, formatting or disguised links.
- **FR-042**: Failed deliveries MUST be tried at most 3 times over about 10 minutes and MUST NOT delay or fail the booking action. System MUST recheck the delegation, preferences and request state before each attempt.
- **FR-043**: Assistants with the digest on MUST receive one email a day at 07:00 in their time zone, covering all such principals' pending requests, that day's bookings, and changes since the last digest.

**Accept and decline links**

- **FR-044**: Notifications and digests about pending requests MUST carry Accept and Decline links that work without signing in. Following a link MUST open a page showing the request; only pressing its button may change the booking.
- **FR-045**: Each link MUST be unguessable or tamper-proof, valid only for one booking, one decision and one delegation, and MUST NOT give access to anything else.
- **FR-046**: Links MUST stop working when the request is handled, rescheduled or past its start time, when the delegation ends or the feature is turned off. Expired links MUST show a clear message without revealing booking details beyond the booking's state.
- **FR-047**: Decisions through these links MUST be recorded as made through the named assistant's chat or digest notification on behalf of the principal, never as made by the principal.
- **FR-048**: Reschedule and Cancel links MUST lead to the booking's existing manage pages. A signed-in assistant using them for their principal's booking MUST be treated and recorded as the assistant.

**Attribution and activity**

- **FR-049**: Every booking action by an assistant MUST be recorded in booking history with the assistant's identity, the principal and the route used. This applies to every action in the Bookings level, including any that booking history does not record today.
- **FR-050**: Booking history MUST show such actions as "by <assistant name> (assistant)", for inbox and acting-as actions alike.
- **FR-051**: Attendee emails caused by an assistant's action by any route MUST name the assistant and the principal, e.g. "Confirmed by Maria Costa on behalf of Dr. Erik Lund". For FR-044 links they MUST say it was done through the named assistant's notification. The assistant's email address MUST NOT be disclosed to attendees.
- **FR-052**: Changes made while acting-as to availability, event types and conflict calendars MUST be recorded with the assistant, the item, the kind of change and the time.
- **FR-053**: Principals MUST be able to see the last 90 days of all their assistants' actions, including past assistants. Assistants MUST NOT be able to alter or remove these records.
- **FR-054**: System MUST log invitations, joins, failed code attempts, level changes, account switches, removals and deliveries (status and duration). Logs MUST NOT contain links, codes, chat addresses, message contents or response bodies.

**Rollout and administration**

- **FR-055**: The feature MUST be off by default and controlled by the `assistant-access` flag. Turning it off MUST immediately suspend all delegated access, links and notifications without deleting delegations.
- **FR-056**: Instance admins MUST be able to set the maximum access level (default Full), the maximum number of assistants per principal (default 10, counting active and pending) and the list of allowed internal chat servers (default empty).
- **FR-057**: Lowering the maximum level MUST limit existing delegations immediately. Lowering the maximum number MUST block new invitations and acceptances but keep existing assistants.
- **FR-058**: System MUST make these measurable: delegations created per week, share of joins by link and by code, inbox actions per assistant per day, share of requests confirmed from chat, and time to confirm.

### Key Entities *(include if feature involves data)*

- **Assistant delegation**: One principal's grant to one assistant. Has an access level, label, status (pending, active, revoked, left, expired), and creation, acceptance, end and expiry dates. At most one is active per principal and assistant.
- **Invitation**: The pending stage of a delegation. Has the invited email address, single-use link, join code and failed-attempt state.
- **Notification preferences**: Belong to one delegation and are set by the assistant. Hold the chat product and secret address, digest choice, chosen events and last delivery result.
- **Accept/decline link**: Permission to make one decision on one booking through one delegation.
- **Acting-as state**: Which principal, if any, an assistant is currently working as. Always depends on a currently active delegation.
- **Assistant activity entry**: A record of an action, with assistant, principal, item, route and time. Outlives the delegation.
- **Instance limits**: Maximum access level, maximum assistants per principal and allowed internal chat servers.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of principals complete an invitation in under 1 minute, without sharing a password or changing two-factor settings.
- **SC-002**: An assistant on the phone with a principal can join by code in under 2 minutes from being signed in.
- **SC-003**: An assistant serving 14 principals can process all their pending requests from one page with no account switches, and the list appears within 2 seconds.
- **SC-004**: After removal or a level reduction, 100% of the assistant's subsequent attempts to use the withdrawn access fail, on every route.
- **SC-005**: 100% of assistant actions, tested across every action and route, name the correct assistant in history and, where an attendee email is sent, in that email.
- **SC-006**: Tests of every page and response available to assistants reveal no connected-calendar event details.
- **SC-007**: Tests of every function outside each access level, submitted directly rather than through pages, are 100% refused.
- **SC-008**: 95% of chat notifications reach a working chat server within 1 minute of the booking event.
- **SC-009**: No booking changes state because a chat or email product previewed or scanned a link.
- **SC-010**: Median time to confirm a request falls by 50% for beta partners compared with the month before they adopted the feature.
- **SC-011**: By the end of beta, no participating partner still shares an owner's password for calendar management.

## Assumptions

### Decisions that refine or depart from the PRD

These resolve conflicts within the PRD, or between the PRD and how the product works today. They should be confirmed by the product and engineering leads at review.

- **Acceptance by a different address (PRD 7.1.3)**: Kept as written, since 27% of failed accepts come from address mismatch. Anyone holding a forwarded link can therefore join, so the spec adds single use, explicit acceptance and a prompt notice to the principal (FR-002, FR-004, FR-007).
- **Join code also needs the principal's email or username (PRD 7.1.4)**: A 6-digit code alone, open to every signed-in user, could be guessed against all pending invitations at once. Naming the principal limits guesses to one person and allows a strict cut-off. The existing rate limiter does nothing on instances without an external service key, so it is not sufficient by itself (FR-006).
- **Access is checked on every request (PRD 9.2)**: The PRD stores the level in the sign-in token, and sessions are cached today. Relying on either would let removed assistants continue, contrary to goal G6 (FR-013).
- **Levels are enforced beyond the sidebar (PRD 7.3.2, 9.2)**: The PRD expects no per-function changes. Without a server-side check, a Bookings-level assistant could perform any action as the principal, including account takeover. How to do this centrally is left to planning (FR-027 to FR-029).
- **"Exactly as the principal" excludes private calendar details (PRD 7.3.2, 7.5.2)**: The troubleshooter shows owners the titles of their calendar events. Goal G4 takes precedence, so assistants see the same times without details (FR-030, FR-032).
- **Accept/decline links differ from the organizer's email links (PRD 10.2)**: The existing links act as the principal, take effect when merely fetched and do not depend on a delegation. Reusing them would break goals G5 and G6 and let chat previews accept bookings. The new links need one extra click (FR-044 to FR-047).
- **Shared channels**: A link in a shared channel cannot identify who clicked it. The action is attributed to the assistant whose notification carried the link. Several assistants using one channel each produce a message.
- **Internal chat servers need one admin step (PRD 10.1)**: Internal addresses work once listed by the admin. Otherwise, any user could use the sample message to probe and read internal services (FR-035 to FR-038).
- **Event-type webhooks and app connections are excluded from Full (PRD 5)**: They are not in the PRD's description of the level, and could keep sending data out after an assistant is removed (FR-028).
- **Activity covers more than bookings (PRD 12)**: Goal G5 covers every action, but booking history cannot hold availability or event-type changes, so these are recorded too (FR-052).

### Answers to the PRD's open questions

- Bulk confirm, new bookings on behalf of a principal, and a configurable digest time are not in v1; the digest is sent at 07:00 local time.
- Hiding event types from assistants is not in v1. Principals must be told, when inviting, that assistants at every level see all of their Cal.diy bookings.

### Other assumptions

- "Recent cancellations" means the last 14 days. The numeric limits in FR-006, FR-010, FR-037 and FR-038 are defaults chosen here.
- Both people have accounts on the same instance; sign-up follows the instance's existing rules, so an instance with sign-up disabled needs the admin to create the assistant's account.
- Emails use the instance's existing sender and templates. All new interface text is translatable.
- Existing accessibility and browser support standards apply.

### Dependencies

- **Booking history**: The existing history can record who acted on someone's behalf, but most booking actions in this fork do not appear to write to it today. Meeting FR-049 includes closing that gap for the Bookings-level actions.
- **"Show in notifications"**: No such setting on booking questions was found in the product, so it is part of this feature (FR-040).
- Existing booking, availability, event-type, out-of-office, troubleshooter, email, background-task and feature-flag capabilities.
- Beta depends on Northgate, Halvorsen & Bjerke and Lumen, and on the latter two listing their internal chat servers.
