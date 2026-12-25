# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Assistant Access — let someone else run your calendar" (Ingrid Solberg, last updated 2026-12-04; beta 2027-02-15, GA in v6.4 on 2027-03-29). A Cal.diy user (the principal) invites another user on the same instance (the assistant) to manage their calendar at one of three access levels, through a combined Assistant Inbox, an "acting as" mode and team-chat notifications with one-click Accept and Decline.

## Overview

In many small firms the person who owns a calendar is not the person who manages it. Today these teams share the owner's password and often turn off two-factor authentication. Assistant Access replaces that with an explicit, limited, attributable and revocable delegation from one person to another. It does not re-introduce Teams.

**Terms**

- **Principal**: owns the calendar and decides who may help, and how much.
- **Assistant**: a regular user on the same instance who serves one or many principals and keeps their own account.
- **Instance admin**: enables the feature and sets instance-wide limits.
- **Delegation**: the link from one principal to one assistant, with an access level.
- **Acting as**: the mode in which an assistant uses Cal.diy as the principal, within the access level.

**Access levels** (each includes the one above it)

| Level | What the assistant can do | Sections shown when acting as the principal |
|---|---|---|
| **Bookings** | See the principal's bookings; confirm, decline, reschedule, request reschedule, cancel, add guests, change location, mark no-shows | Bookings |
| **Bookings & availability** | Also edit schedules, date overrides, holidays, travel schedules and out-of-office entries | Bookings, Availability (including holidays, travel schedules and out-of-office) |
| **Full calendar management** | Also create, edit, hide and reorder event types, and choose which connected calendars are checked for conflicts | Bookings, Availability, Event Types, Settings → Calendars (conflict checking only) |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite an assistant and have them join (Priority: P1)

A principal invites their secretary by email, chooses "Bookings", and the secretary joins from the email link. If the email does not arrive, the principal reads out a 6-digit code and the assistant types it in.

**Why this priority**: Nothing else works without a delegation. It alone removes the reason to share a password or disable two-factor authentication.

**Independent Test**: With two ordinary accounts, create an invitation in one and join from the other, once by link and once by code. Both must produce an active delegation at the chosen level.

**Acceptance Scenarios**:

1. **Given** a principal in Settings → Assistants, **When** they enter an email, pick a level, optionally add a label and submit, **Then** a pending invitation is listed with its expiry date and join code, and an invitation email is sent.
2. **Given** a signed-in person who opens a valid invitation link, **When** they see the principal's name and the access level and choose to accept, **Then** the delegation becomes active, even if their account address differs from the invited address.
3. **Given** a person who is not signed in, **When** they open the link, **Then** they are asked to sign in or sign up and are then returned to the same invitation.
4. **Given** a principal on the phone, **When** the assistant enters the code currently shown to the principal, **Then** the assistant sees whose invitation it is and can join.
5. **Given** an invitation was accepted, **When** the principal receives the confirmation email, **Then** it names the account that joined, its email address and the level, says when that address differs from the invited one, and links to where the assistant can be removed.
6. **Given** an invitation that was used, cancelled or resent, or is older than 14 days, **When** someone uses the old link or code, **Then** they are not joined and see a message that does not reveal the principal's details.
7. **Given** someone repeatedly enters wrong codes, **When** they reach the attempt limit, **Then** further codes are refused for a period, including correct ones.

---

### User Story 2 - Handle every principal's requests from one inbox (Priority: P1)

A front-desk assistant opens the Assistant Inbox, sees pending requests for all 14 physiotherapists in one list, and accepts or declines them inline.

**Why this priority**: This is the main daily job and the primary ask of the largest design partner.

**Independent Test**: Give one assistant active delegations from three principals with pending requests. Handle all requests from the inbox without switching accounts, then check the booking histories and attendee emails.

**Acceptance Scenarios**:

1. **Given** an assistant with several principals, **When** they open the inbox, **Then** they see all "Needs action" items across principals, each with the principal's name and avatar.
2. **Given** a pending request, **When** the assistant confirms it, **Then** the attendee email and the booking history read "Confirmed by Maria Costa on behalf of Dr. Erik Lund", and Dr. Lund remains the organizer.
3. **Given** a user with no active delegation from a booking's organizer, **When** they attempt any inbox action on that booking by any means, **Then** it is refused and nothing changes.
4. **Given** another person already handled a request, **When** the assistant tries to confirm it, **Then** they are told it has been handled and no second email is sent.
5. **Given** a user with no active delegations, **When** they look for the inbox, **Then** it is not in navigation and opening it directly shows no bookings.

---

### User Story 3 - Change or end an assistant's access (Priority: P1)

A principal lowers an assistant's level, or removes an assistant who has left the firm, and the change applies right away.

**Why this priority**: Delegation is only safer than password sharing if it can be ended reliably. It must ship with the first release of access.

**Independent Test**: While an assistant is signed in, acting as the principal, with an open page and unhandled chat links, remove them and try every route again.

**Acceptance Scenarios**:

1. **Given** an assistant acting as the principal, **When** the principal removes them, **Then** their very next request is refused, they are returned to their own account with an explanation, and no change is saved to the principal's account.
2. **Given** a removed assistant, **When** they check their inbox, "Act as" menu, chat channel and digest, **Then** the principal is absent from all of them, and previously sent Accept and Decline links no longer work.
3. **Given** an assistant with full access, **When** the principal changes the level to "Bookings", **Then** the assistant's next attempt to edit an event type is refused, without signing out first.
4. **Given** an assistant, **When** they choose Leave under "People I assist", **Then** the delegation ends with the same effects as removal.
5. **Given** either account is locked or deleted, **When** the other party next uses the feature, **Then** the delegation has ended. Unlocking the account does not restore it.

---

### User Story 4 - Act as a principal (Priority: P2)

An executive assistant with full access switches into a partner's account to fix an event type's duration and buffer, then switches back.

**Why this priority**: It covers everything the inbox does not, but the inbox delivers value without it.

**Independent Test**: At each level, switch into a principal, exercise each allowed page, and attempt every excluded action both through the pages and by sending the request directly.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the assistant chooses Act as → Dr. Erik Lund, **Then** every page shows a banner with the principal's name, the level and "Switch back", and only the level's sections appear.
2. **Given** a "Bookings" assistant acting as the principal, **When** they open an availability or event-type page by URL, **Then** they are redirected to the principal's Bookings → Upcoming.
3. **Given** the same assistant, **When** they submit an availability or event-type change without using the page, **Then** the change is refused.
4. **Given** an assistant at any level, **When** they try to view or change the principal's password, two-factor settings, email address, API keys, connected-app authorizations, webhooks or assistants, or to delete the account, **Then** it is refused.
5. **Given** the principal is an instance admin, **When** the assistant acts as them, **Then** no admin page or admin action is available.
6. **Given** an assistant switches from one principal to another in one tab, **When** they submit a form that was opened for the first principal in another tab, **Then** the submission is refused with an explanation instead of being applied to the wrong person.

---

### User Story 5 - Receive and answer requests in team chat (Priority: P2)

A legal secretary gets each new request in the firm's internal Mattermost channel and accepts it from there without signing in.

**Why this priority**: Two design partners depend on it, but requests can already be handled in the inbox.

**Independent Test**: Connect a channel, send a sample, create a booking that needs confirmation, and accept it from the message in a browser with no Cal.diy session.

**Acceptance Scenarios**:

1. **Given** an assistant pastes an incoming-webhook address, **When** they send a sample message, **Then** the sample appears in the channel and the dialog shows the response status and the chat server's explanation.
2. **Given** a chat server on the office network that the instance admin has approved, **When** a notification is sent, **Then** it is delivered.
3. **Given** a new request in chat, **When** someone selects Accept and then confirms on the page that opens, **Then** the booking is confirmed without signing in, and the history shows it was confirmed through the assistant's chat link.
4. **Given** the chat product or a mail scanner automatically opens links to preview them, **When** the message is posted, **Then** the booking stays pending.
5. **Given** a request has been handled, its link has expired, or the delegation has ended, **When** someone uses the link, **Then** nothing changes and they see why.
6. **Given** an address or a redirect that leads to a forbidden destination, **When** the assistant saves it, sends a sample or a notification is due, **Then** nothing is sent there and no response content is shown.

---

### User Story 6 - Review what an assistant did (Priority: P3)

A principal opens "Assistant activity" to see what their assistant did this week.

**Why this priority**: It supports trust and accountability, and relies on attribution delivered by the earlier stories.

**Independent Test**: Perform one action from the inbox, one while acting as the principal and one from chat, then check that all three are listed under the right assistant.

**Acceptance Scenarios**:

1. **Given** bookings handled from the inbox, in acting-as mode and through chat, **When** the principal opens Assistant activity, **Then** each is listed with the assistant, action, booking and time for the last 90 days.
2. **Given** an assistant who also works for others, **When** a principal opens the activity list, **Then** they see only activity on their own bookings.
3. **Given** an assistant who has been removed, **When** the principal opens the activity list, **Then** that assistant's earlier actions are still shown.

---

### User Story 7 - See when a principal is free (Priority: P3)

Before proposing a new time, an assistant opens the principal's Calendar tab and sees a week view of free and busy time.

**Why this priority**: It makes rescheduling easier but is not required to handle requests.

**Independent Test**: Put an event with a distinctive title in the principal's connected calendar, then check both the page and the data delivered to the assistant's browser.

**Acceptance Scenarios**:

1. **Given** a principal with a personal event in a connected calendar, **When** an assistant at any level opens the Calendar tab, **Then** the time shows as "Busy" and no title, description, location, participant or calendar name reaches the assistant's browser.
2. **Given** an assistant acting as the principal, **When** they open the availability troubleshooter, **Then** personal events are masked the same way.
3. **Given** the principal opens their own troubleshooter, **When** it loads, **Then** they still see their own event titles.

---

### User Story 8 - Enable and limit the feature (Priority: P3)

An instance admin turns the feature on, sets the highest level principals may grant, sets how many assistants each may have, and approves internal chat servers.

**Why this priority**: Safe defaults cover most instances, though self-hosted firms with internal chat need the approval setting for Story 5.

**Independent Test**: Change each setting as an admin and confirm its effect on a principal and an existing assistant.

**Acceptance Scenarios**:

1. **Given** the feature is off, **When** any user opens a page, link or action belonging to it, **Then** it is unavailable.
2. **Given** existing full-access delegations, **When** the admin lowers the maximum to "Bookings", **Then** those assistants are limited to "Bookings" from their next request.
3. **Given** the feature is turned off while delegations exist, **When** an assistant next acts, **Then** all delegated access, notifications and chat links stop.

### Edge Cases

- A principal opens their own invitation or enters their own code: refused.
- Someone who is already an active assistant accepts a second invitation from the same principal: refused with an explanation; the existing level does not change.
- Two people use the same invitation at the same moment: exactly one joins.
- Two people are assistants to each other: allowed, as two independent delegations.
- An assistant acting as principal A tries to reach a principal whom A assists: refused. Delegated access never chains.
- The admin's maximum level or assistant limit is lowered between invitation and acceptance: the limits at acceptance apply.
- An assistant is already an attendee on a principal's booking: their assistant actions are still recorded as the assistant's.
- A request is part of a recurring series: confirming or declining from the inbox or chat covers the same bookings as when the principal does it, and only bookings that belong to that principal.
- A booking has several hosts: access comes only from a delegation granted by its organizer.
- A booking moves to a different organizer: assistants of the previous organizer lose access to it.
- An attendee enters text that looks like chat formatting, a link or a channel-wide mention: it is shown as plain text and alerts no one.
- The chat server is down: delivery is retried, and the booking itself is unaffected.
- The assistant changes or clears their chat channel while notifications are queued: queued messages are not sent to the old address.
- Several assistants use one shared channel: each assistant's notification is posted and names that assistant. The first answer wins.
- An assistant is removed between a notification or digest being queued and being sent: it is not sent.
- The digest day has no requests or bookings: no digest is sent.
- A daylight-saving change affects 07:00: exactly one digest is sent that day.

## Requirements *(mandatory)*

### Functional Requirements

#### Inviting and joining

- **FR-001**: Principals MUST be able to invite an assistant from Settings → Assistants with an email address, one access level and an optional label.
- **FR-002**: The system MUST email the invited address a link that is impractical to guess, and MUST list the pending invitation for the principal with its expiry.
- **FR-003**: Any signed-in user holding a valid link MUST be able to accept it, whatever their account address, except the principal. Opening the link alone MUST NOT accept it: the person sees the principal's name and access level and explicitly accepts.
- **FR-004**: People who are not signed in MUST be returned to the invitation after signing in or signing up.
- **FR-005**: Each pending invitation MUST show the principal a random 6-digit join code. A code MUST stop working at most 1 hour after it was first shown; viewing the list after that shows a fresh code.
- **FR-006**: Any signed-in user MUST be able to enter a code under Settings → Assistants → Join with a code, see whose invitation it is, and explicitly accept it.
- **FR-007**: The system MUST limit wrong codes to 5 per account per hour and 50 across the instance per hour. When a limit is reached, code entry MUST be refused for the rest of the hour, while invitation links keep working. These limits MUST work on every installation without an external service, and MUST refuse attempts if they cannot be checked.
- **FR-008**: Wrong, expired, used and cancelled codes MUST all produce the same message.
- **FR-009**: An invitation MUST be usable once, by one account, and MUST expire after 14 days. Accepting, cancelling or expiry MUST invalidate both its link and its code.
- **FR-010**: Principals MUST be able to cancel or resend a pending invitation. Resending MUST replace the link and code, invalidate the old ones and restart the 14 days.
- **FR-011**: On acceptance the system MUST email the principal the joining account's name and address and the access level, state when the address differs from the invited one, and link to removal.
- **FR-012**: The system MUST limit each principal to 20 invitation emails per day, including resends, and MUST show names and labels in emails as plain text.
- **FR-013**: The access level and assistant limit set by the admin MUST be enforced both when inviting and when accepting. Active assistants and pending invitations both count towards the limit when inviting.
- **FR-014**: A principal and an assistant MUST have at most one active delegation in the same direction.

#### Authorization

- **FR-015**: Every delegated read and change MUST be checked by the system at the moment it happens against a currently active delegation, its current level, the admin's maximum level and the feature being on. Hiding or redirecting a page MUST NOT be the only protection.
- **FR-016**: The effective access level MUST be the lower of the level granted and the admin's current maximum.
- **FR-017**: Access to a booking MUST require an active delegation from that booking's organizer. An active delegation from anyone else MUST NOT give access.
- **FR-018**: Every action MUST verify that everything it refers to (booking, recurring series, attendee, guest, seat, schedule, event type, calendar) belongs to that principal, regardless of what the inbox or page displayed.
- **FR-019**: Anything not listed for a level in the access-level table MUST be refused by default, including capabilities added to Cal.diy later, until deliberately assigned to a level.
- **FR-020**: Delegated access MUST NOT be usable through the public API, API keys or connected third-party apps.

#### Assistant Inbox

- **FR-021**: Users with at least one active delegation MUST see an Assistant Inbox listing unconfirmed requests, today's and upcoming bookings, and cancellations from the last 7 days, for all their principals.
- **FR-022**: Each row MUST show the principal's name and avatar. The list MUST be filterable by principal (several at once), status and date range, defaulting to all principals and "Needs action".
- **FR-023**: Rows MUST offer Confirm, Decline (with reason), Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show wherever the booking's state and the event type's rules allow them. All three access levels include all of these actions.
- **FR-024**: Inbox actions MUST have the same result as when the principal performs them, including calendar updates, conferencing, refunds and event-type rules. The principal MUST remain the organizer, and the principal's connected accounts, never the assistant's, MUST be used.
- **FR-025**: The inbox MUST show only what the principal sees on their own bookings pages, and MUST NOT deliver connected-account secrets to the browser.
- **FR-026**: If a booking has changed since the row was loaded, the action MUST be refused with an explanation and the row refreshed.

#### Acting as a principal

- **FR-027**: Assistants MUST be able to act as any principal with an active delegation to them, switch between principals and switch back without signing out.
- **FR-028**: Only the system MUST be able to set who a session is acting as, after checking the delegation. A value supplied by the browser MUST NOT be trusted.
- **FR-029**: Every page in this mode MUST show a banner with the principal's name, the level and "Switch back".
- **FR-030**: Pages within the level MUST work as they do for the principal, subject to FR-031 to FR-036. Pages outside it MUST be hidden and MUST redirect to the principal's Bookings → Upcoming.
- **FR-031**: At every level the following MUST be refused in this mode: profile, email, password, two-factor and sign-in settings; account deletion; API keys and connected-app authorizations; webhooks, including those on event types; installing, connecting, reconnecting or removing apps, calendars or conferencing accounts; payment account settings; Settings → Assistants, invitations and join codes; the principal's own Assistant Inbox and "Act as" menu.
- **FR-032**: Instance-admin privileges held by the principal MUST NOT be available in this mode.
- **FR-033**: Calendar settings at the Full level MUST be limited to choosing which already connected calendars are checked for conflicts.
- **FR-034**: Travel schedules, holidays and out-of-office entries MUST be reachable from the Availability section in this mode without exposing the other settings on the pages where they live today.
- **FR-035**: A change submitted from a page opened under a different identity MUST be refused, not applied to the current one.
- **FR-036**: The assistant's own account, preferences and time zone MUST NOT be changed by acting as someone, and the principal's settings MUST NOT be changed automatically because the assistant's browser differs.

#### Managing and ending access

- **FR-037**: Principals MUST see active assistants with name, email, level, label, start date and last activity, and pending invitations with their codes. They MUST be able to change the level, edit the label or remove the assistant.
- **FR-038**: Assistants MUST see "People I assist" with their level, and MUST be able to leave any delegation.
- **FR-039**: Removal, leaving, a lower level, locking or deleting either account, a lower admin maximum and turning the feature off MUST all apply from the next request in every open session, tab and device. No remembered session information may extend access.
- **FR-040**: When a delegation ends, the system MUST stop queued and future notifications and digests, disable every chat and digest link issued under it, and delete the stored chat address.
- **FR-041**: The assistant MUST be emailed when a principal removes them, and the principal MUST be emailed when an assistant leaves.
- **FR-042**: A delegation that has ended MUST NOT become active again. A new invitation is needed. Turning the feature off suspends delegations, and they resume when it is turned back on.

#### Calendar privacy

- **FR-043**: The inbox MUST offer a Calendar tab per principal with the same week, working hours, bookings and busy blocks the principal sees in their troubleshooter, except as limited by FR-044.
- **FR-044**: Events from the principal's connected calendars MUST appear to assistants only as busy time, at every level, on every page and in acting-as mode. Titles, descriptions, locations, participants and source calendar MUST be removed before data leaves the system, not just hidden on the page. Calendar names may appear only in the conflict-checking setting in FR-033.

#### Chat notifications and digest

- **FR-045**: For each principal, assistants MUST be able to set a chat channel (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip or a generic address accepting structured messages), turn the daily digest on or off, and choose which of new request, cancellation and reschedule notify them. All three events and the digest are on by default; chat needs a channel.
- **FR-046**: Principals MUST be able to see whether each assistant forwards notifications to chat, and to which product, but not the address.
- **FR-047**: Chat addresses MUST be stored encrypted, treated as secrets, and never shown in full again after saving, nor written to logs or error messages.
- **FR-048**: Messages MUST only be sent to web addresses on the public internet, or to internal hosts or network ranges the instance admin has approved for assistant chat. Once approved, internal hostnames and addresses MUST work.
- **FR-049**: The server Cal.diy runs on (loopback), link-local addresses and cloud-provider metadata services MUST never be reachable, even if they fall within an approved range.
- **FR-050**: The destination rules MUST be applied to the address actually connected to, when saving, at every send and at every redirect. At most 3 redirects MUST be followed, and the message MUST still arrive intact after a redirect.
- **FR-051**: "Send a sample message" MUST use only placeholder booking data and show the response status and up to 500 characters of the response as plain text. A blocked destination MUST show only that it is not allowed and that an instance admin can approve it. Samples MUST be limited to 10 per assistant per hour.
- **FR-052**: Each message and digest entry MUST contain the principal's name, event type, date and time in the principal's time zone, attendee name and email, and answers to booking questions marked "show in notifications".
- **FR-053**: "Show in notifications" MUST be a per-question choice on the event type, off by default.
- **FR-054**: Text supplied by attendees or users MUST be shown as plain text in chat and email, and MUST NOT create formatting, links or mentions.
- **FR-055**: Failed deliveries MUST be tried 3 times in total over about 10 minutes, MUST NOT delay or fail the booking, and MUST show the assistant the last delivery status in their preferences.
- **FR-056**: The daily digest MUST be one email at 07:00 in the assistant's time zone, grouped by principal, containing pending requests and that day's bookings for principals whose digest is on.

#### Accept and Decline links

- **FR-057**: Messages and digest entries for requests needing confirmation MUST include Accept and Decline links that work without signing in.
- **FR-058**: Opening a link MUST NOT change anything. It MUST show the request and require one explicit confirmation, so that link previews and scanners cannot answer requests.
- **FR-059**: Each link MUST be issued for one booking and one delegation, and MUST allow only accepting or declining that request. It MUST NOT sign anyone in or give other access.
- **FR-060**: Links MUST stop working at the earliest of: the request being answered, cancelled or rescheduled; the booking's start time; 7 days after sending; the delegation ending; or the assistant changing or removing the channel (chat links only).
- **FR-061**: An answer through a link MUST be recorded as made through the link issued to that assistant, never as the principal. If the person is signed in with their own active delegation from that principal, it MUST be recorded as theirs.
- **FR-062**: Messages MUST include links to the booking's existing Reschedule and Cancel pages. A signed-in assistant using them MUST be recognized and attributed as in the inbox. An unidentified visitor MUST have no more ability there than today and MUST NOT be recorded as the principal or the assistant.

#### Attribution, activity and logging

- **FR-063**: Booking history MUST record every assistant booking action. Inbox actions record the assistant as actor and the principal as owner; acting-as actions record the principal as actor and the assistant as the person behind it. Both MUST display "by Maria Costa (assistant)"; link answers MUST also display that a chat or digest link was used.
- **FR-064**: Attendee emails caused by an assistant's action in any mode MUST name the assistant and the principal, e.g. "Confirmed by Maria Costa on behalf of Dr. Erik Lund", without revealing the assistant's email address.
- **FR-065**: The person an action is attributed to MUST be determined by the system from the verified session or link, never from information supplied with the request.
- **FR-066**: Principals MUST see Assistant activity: booking-history entries of the last 90 days on their own bookings made by current or former assistants. Assistants MUST NOT be able to alter or delete it.
- **FR-067**: The system MUST log invitations, joins, failed and blocked code attempts, switches, level changes, endings, refused delegated actions, link answers and notification deliveries (status and duration). Changes made while acting as a principal, including availability, event types and calendar selection, MUST be logged with both identities.
- **FR-068**: Logs MUST NOT contain invitation links, join codes, Accept or Decline links, chat addresses or booking answers.
- **FR-069**: The system MUST make these measures available: delegations created per week, share of invitations accepted by link and by code, inbox actions per assistant per day, share of requests confirmed from chat, and time to confirm.

#### Rollout and administration

- **FR-070**: The feature MUST ship off by default and be switched on by an instance admin in Settings → Admin → Features. No per-user setup may be needed.
- **FR-071**: Settings → Admin → Assistant Access MUST let instance admins set the maximum level (default Full calendar management), the maximum assistants per principal (default 10) and the approved internal chat destinations (default none).
- **FR-072**: Lowering the assistant limit MUST block new invitations and acceptances above it without removing existing assistants.
- **FR-073**: All new interface text MUST be translatable.

### Key Entities

- **Delegation**: links one principal to one assistant. Has an access level, optional label, status (pending, active, revoked, left, expired), and dates for creation, acceptance, expiry and ending. A pending delegation is an invitation and has no assistant yet.
- **Invitation credentials**: the invited email address, the link and the short-lived join code of a pending delegation.
- **Notification preferences**: belong to one delegation and are set by the assistant. Include chat product, secret chat address, digest on/off, events to notify and last delivery status.
- **Response link**: lets its holder accept or decline one request on behalf of one delegation until it expires or is used.
- **Acting-as state**: which principal, if any, an assistant's session is currently acting as. Valid only while the delegation is active.
- **Assistant activity entry**: a booking-history entry naming the action, booking, time, principal, assistant and route (inbox, acting-as or link).
- **Instance settings**: feature on/off, maximum level, maximum assistants per principal and approved internal chat destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of principals can create an invitation in under 1 minute without sharing a password or changing two-factor settings.
- **SC-002**: 95% of assistants with an existing account who are given a code by phone join within 2 minutes on their first attempt.
- **SC-003**: An assistant serving 14 principals can see and answer all their pending requests from one list with no account switches, and the list appears within 2 seconds.
- **SC-004**: Median time to confirm a request falls by at least 50% for beta partners compared with the period before the beta.
- **SC-005**: In testing, 100% of attempts after removal, leaving or a level reduction are refused from the very next request, across open sessions, tabs and previously sent links.
- **SC-006**: In testing at every level, 100% of actions outside that level are refused, whether attempted through a page or directly.
- **SC-007**: 100% of assistant booking actions show the correct assistant in booking history and in resulting attendee emails.
- **SC-008**: No personal event detail from a connected calendar appears in anything delivered to an assistant, in tests covering every level and page.
- **SC-009**: No request is answered by an automatic link preview or mail scan, tested with all six supported chat products.
- **SC-010**: An attacker making the maximum permitted number of guesses has less than a 0.1% chance per hour of hitting a live join code when 10 codes are live.
- **SC-011**: 95% of chat notifications arrive within 1 minute of the booking event when the chat server is reachable, including approved internal servers.
- **SC-012**: At least 80% of beta principals who previously shared a login report that they no longer do so by GA.

## Assumptions

### Scope

- Out of scope: Teams, organizations, shared event types, round-robin, assistants making new bookings from a booking page, public API delegation, and redesign of existing pages.
- Both people have accounts on the same instance. Accounts are never merged.
- The principal's own notifications, including the existing "New booking request" email and its links, are unchanged.

### PRD open questions, resolved for v1

- **Bulk confirm**: not included.
- **Booking new meetings for a principal**: v2.
- **Digest time**: fixed at 07:00 in the assistant's time zone.
- **Hiding specific event types from assistants**: not included. Any level shows all of the principal's Cal.diy bookings, so the invitation form must say so. Pellucid's partners should keep private matters in their connected calendar, where only busy time is visible. Confirm this with Pellucid before beta.

### Decisions that narrow or change the PRD

The PRD's literal wording conflicts with its own goals, or with safe operation, in these places. Each decision keeps the user-visible outcome and should be confirmed by the PM and engineering lead at design review.

| PRD section | PRD wording | Decision | Reason |
|---|---|---|---|
| §7.1.3 | Accepted by whoever opens the link | Any signed-in holder may still accept, but must press Accept, and the principal is told exactly who joined (FR-003, FR-011) | Nobody should join by accident. A forwarded link remains a risk the PRD accepts in return for fewer failed invitations |
| §7.1.4, §8 | A join code shown for the life of the invitation | Same 6 digits in the same place, valid for 1 hour, with attempt limits (FR-005 to FR-008) | Six digits valid for 14 days can be guessed, giving a stranger access to a calendar |
| §7.2.6, §9.3 | The row knows its booking; any active delegation gives access | Every action checks for a delegation from that booking's organizer (FR-017, FR-018) | Otherwise any assistant could act on any booking on the instance |
| §7.3.2, §9.2 | As if the principal had signed in; no per-action changes; pages hidden or redirected | The level is enforced on every action, and anything unlisted is refused (FR-015, FR-019, FR-031, FR-032) | Hiding pages does not stop direct requests. The assistant could otherwise take over the account or inherit admin rights |
| §5, §7.3.2 | Calendar settings and event types work exactly as for the principal | Connecting accounts and webhooks are excluded (FR-031, FR-033) | They reach credentials or keep sending data out after removal |
| §9.2 | Level stored in the session at switch time | The session only remembers the choice; the delegation is checked on every request (FR-039) | A stored level would outlive removal, contradicting G6 |
| §7.5.2 | Calendar tab opens the principal's troubleshooter | Same week view with personal events masked, also in acting-as mode (FR-043, FR-044) | The troubleshooter shows its owner event titles, contradicting G4 |
| §10.1 | Internal addresses must work; follow redirects | Internal addresses work once an admin approves them; redirects are followed but re-checked (FR-048 to FR-050) | Otherwise any user could use the server to probe the office network |
| §10.1 | Show the response body | Shown as plain text, limited to 500 characters, only for permitted destinations (FR-051) | Keeps the diagnostic value without exposing internal services |
| §10.2 | Reuse the organizer email's links, as if the principal had clicked | Separate links tied to the delegation, with expiry, a confirmation page and assistant attribution (FR-057 to FR-061) | The existing links act as soon as they are opened, do not expire and record the principal. Chat previews could answer requests, access would survive removal, and G5 would fail |

### Other defaults

- Anyone in a shared channel can answer requests posted there. The assistant chooses the channel and is accountable for it; the preferences page must say this. History names the assistant whose link was used and does not claim to know who clicked.
- "Recent cancellations" means the last 7 days.
- Declining from chat may include an optional reason.
- Numeric limits not given in the PRD (code lifetime, attempt limits, email and sample limits, link lifetime) are starting values that may be tuned if SC-005, SC-009 and SC-010 still hold.
- Ended delegations are kept so that past activity remains attributable, and are removed when either account is deleted, as the PRD's data model specifies. Booking history keeps its own record.

### Dependencies and current behaviour to plan for

- Beta partners with internal chat (Halvorsen & Bjerke, Lumen) need their admin to approve their chat server before testing.
- Booking history exists, but a review of the code found no evidence that confirming, declining, cancelling, adding guests, changing location or requesting a reschedule currently writes to it. FR-063 and FR-066 depend on closing that gap.
- Existing booking actions differ in how they decide who is allowed, and some treat the signed-in person as the organizer. Each needs individual attention to meet FR-017 and FR-024.
- Cancelling and rescheduling currently accept the acting person's email from the request. FR-065 requires this not to be relied on.
- The general-purpose attempt limiter is inactive on installations without a third-party key, which includes most self-hosted ones. FR-007 therefore cannot rely on it alone.
- Signed-in session details are currently remembered between requests. FR-039 requires that this never decide delegated access.
- No "show in notifications" option exists on booking questions today, so FR-053 is new work.
- Travel schedules and out-of-office entries currently live under Settings, not Availability; FR-034 covers this.
- Existing booking events, email templates and the instance's configured sender are reused.
