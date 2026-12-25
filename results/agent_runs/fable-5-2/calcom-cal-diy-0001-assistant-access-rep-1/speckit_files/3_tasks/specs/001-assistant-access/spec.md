# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Assistant Access — let someone else run your calendar" (approved PRD by Ingrid Solberg, last updated 2026-12-04; beta 2027-02-15, GA in v6.4 on 2027-03-29). A Cal.diy user (the **principal**) invites another user on the same instance (the **assistant**) to manage their calendar at one of three access levels. The assistant works through a combined Assistant Inbox, can switch into the principal's account ("acting as"), and can receive notifications in a team chat channel with one-click Accept and Decline.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant, join and revoke assistant access (Priority: P1)

A principal opens Settings → Assistants, enters their assistant's email address, picks an access level (Bookings, Bookings & availability, or Full calendar management) and optionally a label such as "Front desk". The assistant receives an invitation link by email. If the email does not arrive, or the two are on the phone, the principal reads out the 6-digit join code shown next to the pending invitation and the assistant enters it. Either way the assistant confirms, the delegation becomes active, and the principal is told exactly which account joined. The principal can later change the level, edit the label, or remove the assistant, and removal takes effect at once. The assistant can also leave on their own.

**Why this priority**: Nothing else in the feature works without a delegation. It also replaces the practice that causes the problem in the first place: sharing the owner's password and turning off two-factor authentication.

**Independent Test**: With two accounts on one instance, create an invitation, join once by link and once by code, check that the principal's list and emails reflect the result, then remove the assistant and check that every form of access has ended.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a principal is on Settings → Assistants, **When** they enter an email address, choose "Bookings" and submit, **Then** a pending invitation appears in their list with its join code and expiry date, and an invitation email is sent to that address.
2. **Given** a pending invitation, **When** a signed-in user opens the invitation link, **Then** they see who is inviting them, the access level being granted and which account they are signed in to, and nothing changes until they explicitly accept.
3. **Given** the user accepts, **When** acceptance completes, **Then** the invitation becomes an active delegation for the account that accepted (even if its email differs from the invited address), the link and code stop working, and the principal receives an email naming the assistant's display name, account email and access level.
4. **Given** a person who is not signed in opens the invitation link, **When** they sign in (or sign up, where the instance allows sign-up), **Then** they are returned to the same invitation to review and accept it.
5. **Given** a pending invitation, **When** a signed-in user enters the principal's email address or username together with the correct 6-digit code at Settings → Assistants → Join with a code, **Then** they see the same review step and can accept.
6. **Given** a pending invitation, **When** wrong codes are entered for it 5 times, **Then** that code stops working, the principal is told, and a new code is issued only when the principal resends the invitation.
7. **Given** a pending invitation that is 14 days old, **When** anyone tries the link or the code, **Then** it is refused as expired and no delegation is created.
8. **Given** a pending invitation, **When** the principal resends it, **Then** a new link and a new code are issued, the earlier link and code stop working, and the 14-day period restarts. **When** the principal cancels it, **Then** neither link nor code works.
9. **Given** an active delegation, **When** the principal changes the access level, **Then** the new level applies to the assistant's very next action, in the inbox, in acting-as mode and through chat links.
10. **Given** an active delegation, **When** the principal removes the assistant, **Then** the principal disappears from the assistant's inbox and Act as menu, an acting-as session that is in progress stops working on its next action, chat and digest notifications stop, previously delivered Accept and Decline links stop working, and the assistant receives an email.
11. **Given** an active delegation, **When** the assistant chooses Leave under "People I assist", **Then** the delegation ends with the same effects and the principal is notified by email.
12. **Given** an active delegation, **When** either account is deleted or locked, **Then** the delegation ends with the same effects.

---

### User Story 2 - Handle every principal's requests from one inbox (Priority: P1)

A front-desk assistant who serves several principals opens the Assistant Inbox and sees one list of unconfirmed requests, today's and upcoming bookings, and recent cancellations across all of them. Each row shows whose booking it is. The assistant confirms, declines, reschedules, cancels, adds guests, changes the location or marks a no-show directly from the row, without switching accounts. Attendees and the booking history show that the assistant acted on the principal's behalf.

**Why this priority**: This is the main daily workflow and the most requested capability ("see every physio's requests in one list and accept them without logging in and out fourteen times"). Together with Story 1 it is a usable product.

**Independent Test**: Give one assistant active delegations from three principals with pending requests, then confirm, decline and reschedule from the inbox and check the result, the attendee emails and the booking history.

**Acceptance Scenarios**:

1. **Given** a user with at least one active delegation, **When** they open the application, **Then** an Assistant Inbox entry is available in the main navigation. A user with no active delegation does not see it.
2. **Given** an assistant serving several principals, **When** they open the inbox, **Then** it lists items for all of them, filtered by default to all principals and "Needs action", and each row shows the principal's name and avatar.
3. **Given** the inbox, **When** the assistant filters by one or more principals, by status or by date range, **Then** only matching rows are shown.
4. **Given** a pending request row, **When** the assistant chooses Confirm, **Then** the booking is confirmed, the attendee email reads "Confirmed by Maria Costa on behalf of Dr. Erik Lund", and the booking history records the assistant as the person who acted.
5. **Given** a pending request row, **When** the assistant chooses Decline and gives a reason, **Then** the booking is declined with that reason and the same attribution.
6. **Given** a booking row, **When** the assistant reschedules, requests a reschedule, cancels, adds guests, changes the location or marks a no-show, **Then** the action has the same effect as if the principal had done it, and is attributed to the assistant.
7. **Given** an assistant, **When** they try to view or act on a booking that does not belong to one of their current principals (for example by using another booking's identifier), **Then** the request is refused and nothing about that booking is disclosed.
8. **Given** a principal in the inbox, **When** the assistant opens that principal's Calendar tab, **Then** they see a read-only week view of the principal's free and busy time. Bookings made through Cal.diy show their details. Busy time from the principal's connected personal calendars shows only as "Busy", with no title, description, location or participants.

---

### User Story 3 - Act as a principal within the granted level (Priority: P2)

An executive assistant with Full calendar management needs to fix an event type's duration and buffer. From the avatar menu they choose Act as → Dr. Erik Lund. A coloured banner on every page shows who they are acting as, the access level and a Switch back control. They use the same pages the principal uses, limited to the sections their level allows. Everything outside the level is unavailable however it is reached. Switching to another principal or back to their own account does not need a sign-out.

**Why this priority**: It delivers the "do anything the principal could do, within the level" goal, but an assistant can already cover the most common work through the inbox, so it follows the P1 stories.

**Independent Test**: With one delegation at each level, enter acting-as mode and check which sections are available, that allowed changes take effect on the principal's account, and that everything else is refused both in the interface and when requested directly.

**Acceptance Scenarios**:

1. **Given** an assistant with active delegations, **When** they open the avatar menu, **Then** Act as lists exactly the principals with an active delegation to them.
2. **Given** the assistant picks a principal, **When** the switch completes, **Then** every page shows the acting-as banner with the principal's name, the access level and Switch back, and the assistant has not been signed out.
3. **Given** acting-as mode at the Bookings level, **When** the assistant looks at the navigation, **Then** only Bookings is shown. At Bookings & availability, Bookings and Availability are shown. At Full calendar management, Bookings, Availability, Event Types and Settings → Calendars are shown.
4. **Given** acting-as mode, **When** the assistant opens the address of a page outside their level, **Then** they are redirected to the principal's Bookings → Upcoming.
5. **Given** acting-as mode at any level, **When** the assistant attempts an operation outside that level by any route other than the visible pages (for example a saved form, a direct request or a second browser tab), **Then** the operation is refused and nothing is changed or disclosed.
6. **Given** acting-as mode at any level, **When** the assistant tries to reach the principal's password, email address, two-factor settings, sign-in methods, API keys, webhooks, connected-app credentials, profile, account deletion, Settings → Assistants, or (where the principal is an instance admin) any admin function, **Then** it is unavailable.
7. **Given** acting-as mode, **When** the assistant makes an allowed change to a booking, **Then** the booking history shows it as done "by Maria Costa (assistant)" for the principal.
8. **Given** acting-as mode, **When** the principal removes the assistant or lowers the level, **Then** the assistant's next action reflects the change without waiting for the assistant to switch, refresh or sign out.
9. **Given** acting-as mode, **When** the assistant chooses Switch back or picks another principal, **Then** the change takes effect immediately without signing out.
10. **Given** acting-as mode, **When** the assistant views the principal's schedule, **Then** busy time from the principal's connected personal calendars shows only as "Busy".

---

### User Story 4 - Receive requests in team chat and act on them there (Priority: P2)

A legal secretary pastes her team channel's incoming-webhook address into her notification preferences for a principal, picks the chat product, chooses which events should notify her, and sends a sample message to check it works. From then on each new request for that principal appears in the channel with the booking's details and Accept and Decline buttons that work without signing in. A daily digest email summarises what needs her attention.

**Why this priority**: For two of the three beta partners, chat is where the work happens ("if the request doesn't show up in Mattermost, it doesn't exist"). It depends on Stories 1 and 2.

**Independent Test**: Configure a chat destination for one delegation, create a booking request for the principal, and check the message arrives, its buttons work once, and they stop working after the delegation is removed.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the assistant opens their notification preferences for that principal, **Then** they can set a chat product (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, or generic), a chat destination address, whether the daily digest is on, and which events notify (new request, cancellation, reschedule).
2. **Given** a chat destination that is permitted for the instance, **When** the assistant chooses Send a sample message, **Then** a sample notification is posted and the dialog shows the response status and the response text returned by the chat server, so a misconfigured channel can be diagnosed.
3. **Given** a chat destination on an internal network that the instance admin has approved, **When** a sample or real notification is sent, **Then** it is delivered.
4. **Given** a chat destination that is not permitted (an internal address the admin has not approved, the server's own machine, or an infrastructure metadata address), **When** the assistant saves it or sends a sample, **Then** it is refused with a clear message and no request is made to it.
5. **Given** a configured destination and "new request" enabled, **When** a booking that needs confirmation is created for the principal, **Then** a message arrives in the channel with the principal's name, event type, date and time in the principal's time zone, attendee name and email, any booking-question answers marked to show in notifications, Accept and Decline buttons, and Reschedule and Cancel links.
6. **Given** such a message, **When** someone in the channel chooses Accept and confirms on the page that opens, **Then** the booking is confirmed without that person signing in, and the attendee email and booking history attribute it to the assistant whose notification settings produced the message, marked as done from a chat link.
7. **Given** a chat system that automatically opens links to build previews, **When** it fetches an Accept or Decline link, **Then** the booking is not changed.
8. **Given** an Accept or Decline link, **When** the request has already been decided, the booking's start time has passed, or the delegation has ended, **Then** the link does nothing except explain why.
9. **Given** the chat server answers with a redirect, **When** the notification is delivered, **Then** the redirect is followed only if the new destination is also permitted.
10. **Given** a delivery fails, **When** retries are exhausted (3 attempts over about 10 minutes), **Then** the failure is recorded and the assistant can see in their preferences that the last delivery failed.
11. **Given** the digest is on, **When** it is 07:00 in the assistant's time zone and at least one principal has items needing action or bookings that day, **Then** the assistant receives one digest email covering all principals they serve.

---

### User Story 5 - See what an assistant has done (Priority: P3)

A principal opens Assistant activity in Settings → Assistants to review what their assistants did over the past weeks, and the booking history of any individual booking shows which changes were made by an assistant.

**Why this priority**: Accountability is a stated goal, and the attribution itself is delivered by Stories 2 to 4. This story adds the principal's review screen on top.

**Independent Test**: Have an assistant act from the inbox, in acting-as mode and from a chat link, then check the principal's Assistant activity and each booking's history.

**Acceptance Scenarios**:

1. **Given** an assistant has acted on a principal's bookings in the last 90 days, **When** the principal opens Assistant activity, **Then** each action is listed with the assistant's name, what was done, to which booking, when, and by which route (inbox, acting as, or chat link).
2. **Given** a booking changed by an assistant, **When** anyone entitled to see its history opens it, **Then** the entry reads "by Maria Costa (assistant)".
3. **Given** an assistant entered acting-as mode for the principal, **When** the principal opens Assistant activity, **Then** the time of each switch into their account is listed.
4. **Given** the principal's assistant list, **When** they view an active assistant, **Then** they see the access level, label, "assistant since" date, last activity, and whether that assistant sends the principal's booking notifications to a chat destination (chat product and host name only).

---

### User Story 6 - Enable and limit the feature for an instance (Priority: P3)

An instance admin turns Assistant Access on, and can set the highest access level principals may grant, the maximum number of assistants per principal, and which internal chat servers assistants may send notifications to.

**Why this priority**: Needed for rollout, but the defaults allow the earlier stories to be built and tested first.

**Independent Test**: Toggle the feature and each limit as an admin and check the effect for an ordinary principal and assistant.

**Acceptance Scenarios**:

1. **Given** the feature is off (the default), **When** any user uses the application, **Then** no Assistant Access screens, menu entries or behaviours are available.
2. **Given** the admin turns the feature on, **When** any user opens Settings → Assistants, **Then** they can invite assistants and join with a code with no per-user setup.
3. **Given** the admin sets the maximum access level to "Bookings & availability", **When** a principal adds an assistant or changes a level, **Then** "Full calendar management" cannot be chosen, and existing delegations above the maximum are treated as being at the maximum for as long as it applies.
4. **Given** a maximum of 10 assistants per principal, **When** a principal with 10 active assistants and pending invitations combined tries to add another, **Then** they are told the limit is reached.
5. **Given** the admin adds an internal chat server to the approved destinations, **When** an assistant uses an address on that server, **Then** it is accepted.
6. **Given** delegations exist, **When** the admin turns the feature off, **Then** all assistant access stops at once (inbox, acting as, notifications, chat links) and delegations are kept so that turning it back on restores them.

---

### Edge Cases

- **Inviting yourself**: a principal cannot accept their own invitation, by link or by code.
- **Already an assistant**: a user who is already an active assistant of the principal cannot accept a second invitation from them. They are told so and the invitation stays pending.
- **Duplicate invitation**: inviting an address that already has a pending invitation from the same principal offers to resend it instead of creating a second one.
- **Link opened by the wrong account**: the review step shows the signed-in account so the person can switch accounts before accepting. Once accepted, the principal's email and list show the accepting account's real name and email so a wrong or unexpected assistant can be removed in one step.
- **Forwarded or leaked invitation link**: the link works once, for one account. After that, or after resend, cancel or expiry, it shows a neutral "no longer valid" page that reveals nothing about the principal.
- **Guessing join codes**: wrong attempts are limited per invitation (5) and per account (10 per hour). A failed attempt does not reveal whether the principal exists or has pending invitations.
- **Invitation abuse**: a principal can resend a given invitation at most 3 times per day, and pending invitations count towards the per-principal maximum, so the feature cannot be used to send bulk email.
- **Mutual and chained delegations**: A may assist B while B assists A. Delegation is never transitive: while acting as B, an assistant cannot open B's Assistant Inbox, act as B's principals, or manage B's assistants.
- **Admin impersonation**: acting-as mode cannot be started from an admin-impersonated session, and impersonation cannot be started from acting-as mode.
- **Principal is an instance admin**: the assistant gains no admin capability at any level.
- **Bookings where the principal is not the organizer**: an assistant's authority over a booking never exceeds the principal's own. Bookings the principal merely attends as a guest are not actionable from the inbox.
- **Two assistants act on the same request**: the first action wins. The second assistant sees that the request was already handled and by whom.
- **Request decided before a chat button is used**: the link reports that the booking was already confirmed or declined and by whom.
- **Several assistants share one channel**: each assistant's settings produce their own message. A shared channel normally needs only one of them to configure it, and actions from that message are attributed to that assistant with the "chat link" marker. Anyone who can read the channel can use its buttons. This is stated to the assistant when they configure a chat destination.
- **Chat destination stops working**: failures are recorded and shown to the assistant. Bookings are never blocked or delayed by a failing chat destination.
- **Level lowered while a page is open**: the next action outside the new level is refused and the assistant is taken to the principal's Bookings → Upcoming.
- **Admin lowers the per-principal maximum below a principal's current count**: existing delegations stay, and no new invitations can be created until the principal is under the limit.
- **Assistant changes time zone**: the digest follows the assistant's current time zone from the next day.
- **Expired or ended delegations**: they remain in history for attribution, and booking history keeps naming the assistant after the delegation has ended.

## Requirements *(mandatory)*

### Functional Requirements

**Delegations and access levels**

- **FR-001**: A principal MUST be able to delegate management of their own calendar to another user of the same instance at exactly one of three levels: Bookings, Bookings & availability, or Full calendar management.
- **FR-002**: The Bookings level MUST allow seeing the principal's bookings and, for those bookings: confirm, decline with a reason, reschedule, cancel, request a reschedule, add guests, change location, and mark no-shows.
- **FR-003**: The Bookings & availability level MUST add editing the principal's schedules, date overrides, holidays, travel schedules and out-of-office entries.
- **FR-004**: The Full calendar management level MUST add creating, editing, hiding and reordering the principal's event types, and choosing which of the principal's already connected calendars are checked for conflicts.
- **FR-005**: Access levels MUST be enforced by the system for every operation, however it is invoked. Hiding navigation entries and redirecting pages are conveniences and MUST NOT be the only control.
- **FR-006**: Anything not listed in FR-002 to FR-004 MUST be unavailable to an assistant at every level. This includes, without being limited to: the principal's password, email address, two-factor settings, sign-in methods and sessions; API keys, webhooks and any other credential or token; connecting or disconnecting calendars and apps; app and payment settings; profile and general account settings; account deletion; Settings → Assistants and any other way of delegating further; the principal's own Assistant Inbox and delegations; and all instance-admin functions.
- **FR-007**: A delegation's status and level MUST be checked at the time of each assistant action. Removal, leaving, expiry, account deletion or locking, a level change, an admin limit change and switching the feature off MUST all take effect on the assistant's next action, with no dependence on the assistant signing out, refreshing or switching.
- **FR-008**: An assistant MUST only ever gain access to principals who have an active delegation to that assistant, and delegation MUST NOT be transitive.
- **FR-009**: An assistant keeps their own account, bookings and settings. Accounts are never merged, and the principal gains no access to the assistant's account.

**Inviting and joining**

- **FR-010**: A principal MUST be able to create an invitation from Settings → Assistants by giving an email address, an access level and an optional label.
- **FR-011**: The system MUST email the invited address an invitation link that cannot be guessed, and MUST show a 6-digit numeric join code next to each pending invitation in the principal's list.
- **FR-012**: An invitation MUST be acceptable by any signed-in user of the instance who holds the link, whatever email address their account uses, other than the principal themselves or a user who is already an active assistant of that principal.
- **FR-013**: A person who opens the link without being signed in MUST be sent to sign in, or to sign up where the instance allows it, and then returned to the same invitation.
- **FR-014**: Any signed-in user MUST be able to join from Settings → Assistants → Join with a code by entering the principal's email address or username together with the code.
- **FR-015**: Before a delegation becomes active, the joining user MUST see the principal's name, the access level and the account they are signed in to, and MUST explicitly accept. Opening a link or entering a code alone MUST NOT create a delegation.
- **FR-016**: An invitation MUST be usable once. On acceptance, the link and code stop working.
- **FR-017**: The system MUST limit wrong join-code attempts to 5 per invitation, after which that code is disabled until the principal resends, and to 10 per account per hour. Responses to failed attempts MUST NOT reveal whether the principal or an invitation exists.
- **FR-018**: Pending invitations MUST expire 14 days after they were created or last resent.
- **FR-019**: A principal MUST be able to resend a pending invitation (issuing a new link and code, invalidating the old ones and restarting the 14 days, at most 3 times per day per invitation) and to cancel it.
- **FR-020**: On acceptance, the principal MUST receive an email that names the assistant's display name, account email address and access level, for example "Maria Costa (maria@example.com) is now your assistant (Bookings)".
- **FR-021**: The number of active assistants plus pending invitations per principal MUST NOT exceed the instance's maximum.

**Managing and ending delegations**

- **FR-022**: Settings → Assistants MUST show the principal their active assistants (name, account email, access level, label, "assistant since" date, last activity, and chat product and host name if the assistant has a chat destination for this principal) and their pending invitations (invited address, level, label, join code, expiry).
- **FR-023**: A principal MUST be able to change an assistant's level, edit the label and remove the assistant.
- **FR-024**: An assistant MUST be able to see the people they assist, with their level for each, and leave any of those delegations.
- **FR-025**: When a delegation ends for any reason, the system MUST stop inbox access, acting-as access, chat and digest notifications, and all previously issued Accept and Decline links for that delegation.
- **FR-026**: The system MUST email the assistant when a principal removes them, and email the principal when an assistant leaves.
- **FR-027**: Deleting or locking either account MUST end the delegations that account is part of.

**Assistant Inbox**

- **FR-028**: A top-level Assistant Inbox MUST be available to every user with at least one active delegation as an assistant, and to no one else.
- **FR-029**: The inbox MUST list, across all of the assistant's principals: unconfirmed requests, today's and upcoming bookings, and recent cancellations, each row showing the principal's name and avatar.
- **FR-030**: The inbox MUST offer filters for principal (multiple), status and date range, defaulting to all principals and "Needs action".
- **FR-031**: Each row MUST offer inline Confirm, Decline (with reason), Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show, according to the assistant's level for that principal and the state of the booking.
- **FR-032**: An assistant's access to a booking, for viewing and for every action, MUST be limited to bookings organised by a principal who has an active delegation to that assistant at the time, and MUST never exceed what that principal could do with the booking. Holding a delegation from one principal MUST NOT give any access to anyone else's bookings.
- **FR-033**: Inbox actions MUST be performed and recorded as the assistant acting on behalf of the principal.
- **FR-034**: The inbox MUST offer a read-only Calendar week view for each principal, available at every level, showing free and busy time.

**Acting-as mode**

- **FR-035**: An assistant MUST be able to start acting as any of their current principals from the avatar menu, switch between principals, and switch back, without signing out.
- **FR-036**: While acting as a principal, every page MUST show a clearly visible banner with the principal's name, the access level and a Switch back control.
- **FR-037**: In acting-as mode, the pages and operations within the assistant's level MUST behave as they do for the principal, and take effect on the principal's account.
- **FR-038**: In acting-as mode, navigation MUST show only the sections for the level (Bookings; plus Availability; plus Event Types and Settings → Calendars), and opening any other page MUST redirect to the principal's Bookings → Upcoming.
- **FR-039**: Acting-as mode MUST NOT be startable from an admin-impersonated session, and admin impersonation MUST NOT be startable from acting-as mode.
- **FR-040**: Acting-as mode MUST NOT let the assistant create credentials or sessions that outlive the delegation (for example API keys, app connections or sign-in changes on the principal's account).

**Privacy of the principal's personal calendar**

- **FR-041**: Wherever an assistant sees a principal's schedule (inbox Calendar view, acting-as pages, reschedule flows), busy time that comes from the principal's connected external calendars MUST be shown as busy time only, without titles, descriptions, locations or participants. Bookings made through Cal.diy are shown with their details.
- **FR-042**: Assistants MUST never be shown, or be able to retrieve, the secrets that connect the principal's calendars and apps.

**Chat notifications and digest**

- **FR-043**: For each principal they assist, an assistant MUST be able to set, during or after joining: a chat product and destination address, whether the daily digest is on (default on), and which events notify (new request, cancellation, reschedule).
- **FR-044**: Supported chat products MUST be Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat and Zulip, each receiving a message in that product's native format, plus a generic destination that receives a structured message.
- **FR-045**: The system MUST send notifications only to permitted destinations. Destinations on the public internet are permitted. Destinations on internal or private networks are permitted only if an instance admin has approved that host. The Cal.diy server itself and infrastructure metadata services are never permitted. The check MUST apply to the destination actually contacted, on every send, not only to the address as typed.
- **FR-046**: Delivery MUST follow redirects, up to a small fixed number, and every redirect target MUST pass the same destination check before it is contacted.
- **FR-047**: "Send a sample message" MUST post a sample notification that contains no real booking data, and show the assistant the response status and the response text, limited in length and displayed as plain text. It MUST be subject to FR-045 and FR-046 and to a per-user rate limit.
- **FR-048**: A chat destination address MUST be treated as a secret: stored protected, shown in full only to the assistant who set it, shown to the principal only as product and host name, and kept out of logs.
- **FR-049**: When a booking for a principal is requested, cancelled or rescheduled, the system MUST notify each active assistant of that principal who has a chat destination and has that event enabled.
- **FR-050**: Each chat message and digest entry MUST contain the principal's name, the event type, the date and time in the principal's time zone, the attendee's name and email, and booking-question answers only for questions the principal has marked to show in notifications.
- **FR-051**: Messages about requests that need confirmation MUST include Accept and Decline controls that work without signing in. Each such link MUST be issued for one delegation, one booking and one purpose, and MUST stop working when the request has been decided, when the booking's start time has passed, or when that delegation ends or the feature is turned off.
- **FR-052**: Following an Accept or Decline link MUST show a confirmation step, and the booking MUST change only when that step is completed, so that automatic link previews and scanners cannot decide a request.
- **FR-053**: An action taken from a chat or digest link MUST be attributed to the assistant whose delegation the link was issued for, and marked as taken from a chat or digest link.
- **FR-054**: Messages MUST include Reschedule and Cancel links that lead to the booking's existing manage pages. These links give only what any attendee holding the booking's link can already do, and are attributed accordingly unless the person is signed in as an assistant.
- **FR-055**: Failed deliveries MUST be retried up to 3 times over about 10 minutes, MUST never delay or block the booking itself, and the outcome of the latest delivery MUST be visible to the assistant.
- **FR-056**: When the digest is on, the assistant MUST receive one email per day at 07:00 in their own time zone covering all principals they serve, and no email on days with nothing to report.
- **FR-057**: Invitation, "now your assistant", "removed", "left" and digest emails MUST use the instance's existing email look and configured sender.
- **FR-058**: When configuring a chat destination, the assistant MUST be told that anyone who can read that channel can use its Accept and Decline buttons.

**Attribution and activity**

- **FR-059**: Every booking action taken by an assistant, by any route, MUST be recorded in the booking's history so that the assistant is identifiable, and displayed as "by {assistant name} (assistant)".
- **FR-060**: Emails to attendees about assistant actions MUST name both people, for example "Confirmed by Maria Costa on behalf of Dr. Erik Lund".
- **FR-061**: A principal MUST be able to view Assistant activity: the last 90 days of booking actions by their assistants (who, what, which booking, when, by which route) and the times their assistants switched into their account.
- **FR-062**: The system MUST keep operational records of invitations, joins (including failed code attempts), switches into and out of acting-as mode, removals, refused out-of-level operations and notification deliveries (outcome and duration), without recording invitation links, join codes or chat destination addresses.

**Rollout and administration**

- **FR-063**: The feature MUST be off by default and switchable per instance by an instance admin. While off, no part of it is reachable or active.
- **FR-064**: Once on, every user of the instance MUST be able to invite assistants and join invitations without per-user setup.
- **FR-065**: Instance admins MUST be able to set the maximum level principals may grant (default Full calendar management), the maximum number of assistants per principal (default 10), and the list of approved internal chat hosts (default empty).
- **FR-066**: When the maximum level is lowered, delegations above it MUST be treated as being at the maximum for as long as the lower maximum applies.
- **FR-067**: Turning the feature off MUST suspend all assistant access and notifications while keeping delegations, so that turning it on again restores them.
- **FR-068**: The feature MUST provide the measurements needed for the product metrics: delegations created per week, share of invitations accepted by link versus code, inbox actions per assistant per day, share of requests confirmed from chat, and time from request to confirmation.

**Out of scope for this version**

- Teams, organizations, shared event types and round-robin.
- Assistants creating new bookings on a principal's behalf.
- Delegation through the public API or API keys.
- Redesign of existing screens.
- Bulk confirmation in the inbox.
- Hiding individual event types or bookings from an assistant.
- A configurable digest time.
- An itemised history of availability and event-type edits made in acting-as mode.

### Key Entities *(include if feature involves data)*

- **Assistant delegation**: the relationship between one principal and one assistant. Holds the access level, an optional label, its state (pending, active, revoked, left, expired), when it was created, accepted and ended, and the assistant's notification preferences for this principal. At most one active delegation exists per principal and assistant pair. While pending it has no assistant and represents an invitation.
- **Invitation (pending delegation)**: the invited email address, a single-use link, a 6-digit join code that is unique among the principal's pending invitations, a wrong-attempt count and an expiry date.
- **Notification preferences**: per delegation, set by the assistant. Chat product, chat destination address (secret), digest on or off, the events that notify, and the outcome of the latest delivery.
- **Chat action link**: a single-purpose permission to accept or decline one booking request, tied to one delegation, with an end of validity.
- **Assistant activity entry**: a record of what an assistant did for a principal, drawn from booking history (action, booking, time, route) and from switches into acting-as mode.
- **Instance settings for Assistant Access**: whether the feature is on, the maximum grantable level, the maximum assistants per principal, and the approved internal chat hosts.
- **Booking question (existing)**: gains a "show in notifications" choice, off by default.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can go from opening Settings → Assistants to having sent an invitation in under 1 minute, and an assistant on the phone with the principal can join by code in under 1 minute, with no password shared and no two-factor setting changed.
- **SC-002**: An assistant serving 14 principals can see and confirm a pending request for any of them from one screen, with no account switch.
- **SC-003**: Median time from a booking request to its confirmation falls by at least 50% for beta partners compared with before they adopted the feature.
- **SC-004**: 100% of booking changes made by an assistant, by any route, name that assistant in the booking's history and in the attendee email.
- **SC-005**: After a principal removes an assistant, 0 further actions by that assistant on the principal's account succeed, by any route including links delivered before removal, starting with the first attempt after removal.
- **SC-006**: In testing of every operation in the application at each access level, 0 operations outside the granted level succeed in acting-as mode, and 0 bookings outside an assistant's current principals can be viewed or changed.
- **SC-007**: In every assistant-facing view of a principal's schedule, 0 titles or details of the principal's external calendar events are shown.
- **SC-008**: At least 95% of chat notifications reach a correctly configured channel within 1 minute of the booking event.
- **SC-009**: Notifications can be delivered to a chat server that is reachable only on the customer's internal network once the admin has approved it, and 0 requests are made to destinations that are not permitted.
- **SC-010**: "Can't accept invitation" support tickets for this feature are fewer than half the rate seen on comparable invitation flows (baseline: 312 tickets in September 2026, of which 68% were lost emails or a different sign-in address).
- **SC-011**: By GA, at least 30% of confirmations made by assistants at beta partners that use chat notifications come from a chat message.
- **SC-012**: The three beta partners (Northgate Physiotherapy, Halvorsen & Bjerke, Lumen Research Lab) can each run their stated primary workflow end to end by 2027-02-15.

## Assumptions

### General

- Nobody was available to answer questions while this specification was written. Every choice below was made on best judgement and should be confirmed at design review (2026-12-18 sign-off group: Amara Okafor, Tomasz Wróbel, Felipe Andrade).
- Principals and assistants are ordinary users of the same Cal.diy instance. Cross-instance delegation is not considered.
- Existing booking actions, booking history, email sending, feature switches, rate limiting and the admin impersonation mechanism are reused. Existing screens are not redesigned.
- "Recent cancellations" in the inbox means cancellations in the last 7 days.
- "Last activity" for an assistant means their most recent booking action or switch into the principal's account.
- Ended delegations are kept as history. A principal may invite the same person again, which creates a new delegation.
- The PRD's milestones and beta partners are unchanged. The data model and component list in PRD §8 and §9 are input for the planning step and are not restated here.

### PRD open questions (§14), resolved for v1

- **Bulk confirm**: not in v1.
- **Assistants booking new meetings for a principal**: not in v1 (already a PRD non-goal).
- **Digest time**: fixed at 07:00 in the assistant's time zone, not configurable.
- **Hiding specific event types from assistants (Pellucid's request)**: not in v1. The access level is the only control. An assistant at any level sees all of the principal's Cal.diy bookings. Pellucid's need is therefore only partly met: private items held in the partner's own connected calendar are hidden (FR-041), but private Cal.diy event types are not.

### Decisions that depart from the PRD

The PRD's goals and some of the mechanisms it proposes conflict with each other. In each case the goal was kept and the mechanism adjusted. These are the points most in need of review.

1. **Access levels are enforced by the system, not by navigation (FR-005, FR-006, FR-007).** PRD §9.2 plans for acting-as mode to present the assistant as the principal to the whole application, with no per-operation changes, and for the level to control only which sidebar sections and pages are shown. Built that way, an assistant granted "Bookings" could do anything the principal can by making requests directly: change the password or email, switch off two-factor authentication, create API keys, add further assistants, delete the account, or use admin functions if the principal is an admin. That contradicts G3 ("within the access level the principal chose") and §5 ("Delegating further is the principal's decision only"). The specification therefore requires every operation to be allowed or refused by level, with everything unlisted refused. The planning step should expect this to cost more than "no per-procedure changes", most likely as a default-deny rule applied in one place.
2. **Delegation state is checked on every action (FR-007).** PRD §9.2 stores the principal and level in the session when the assistant switches. On its own that would keep a removed or downgraded assistant working until their session changes, which contradicts G6.
3. **The booking access rule is scoped to the assistant's own principals (FR-032).** PRD §9.3 words the new rule as "a user with an active delegation at the Bookings level or above has access". Read literally, any assistant of anyone could act on any booking on the instance. The rule here is: access only to bookings organised by a principal with an active delegation to that assistant.
4. **Personal calendar details are hidden from assistants (FR-041, FR-034).** PRD §7.3 and §7.5 say assistants use the principal's own pages unchanged, including the Availability → Troubleshooter week view. That view currently shows the titles of the principal's external calendar events, which contradicts G4 ("when, not what"). Assistant-facing views show external busy time as "Busy" only. The inbox Calendar tab is a read-only week view available at every level, since the Troubleshooter sits under Availability, which a Bookings-level assistant cannot open.
5. **Chat Accept and Decline links are issued per assistant, not for the principal (FR-051 to FR-053).** PRD §10.2 reuses the organizer's existing email links, generated for the principal. Those links act as the principal, never expire, are not tied to any delegation, and act as soon as they are fetched. Posted to a chat channel they would: record assistant actions as the principal's (against G5); keep working for a removed assistant or anyone holding the old message (against G6); and let a chat system's automatic link preview decide a booking. The links here still work without signing in, as the PRD requires, but are tied to one delegation, end with it, are attributed to that assistant, and need one confirming click.
6. **Shared channels have weaker attribution, and this is disclosed (FR-058).** Because the buttons work without signing in, anyone who can read the channel can use them, and the action is attributed to the assistant who configured the channel. This is accepted because the PRD asks for both shared channels and no sign-in. If per-person attribution in shared channels matters, the alternative is to require sign-in on the confirmation step.
7. **Chat destinations are restricted, and internal ones need admin approval (FR-045 to FR-047, FR-065).** PRD §10.1 asks that any pasted address works, including internal hosts, that redirects are followed, and that the sample dialog shows the server's response text. Together these would let any user who can become an assistant make the Cal.diy server send requests to machines on its internal network and read the answers. Internal chat servers still work (Halvorsen's Mattermost, Lumen's Zulip), after a one-time approval of the host by the instance admin in Settings → Admin → Assistant Access. The server's own machine and infrastructure metadata addresses are never allowed, redirect targets are checked, and the displayed response is length-limited plain text. This adds one admin step for those two beta partners.
8. **Joining by code also asks for the principal's email or username, and wrong attempts are limited (FR-014, FR-017).** PRD §7.1 lets any signed-in user enter a bare 6-digit code that is matched against all pending invitations on the instance. With only a million possible codes, anyone with an account could guess their way into a stranger's calendar, at whatever level that invitation carries. Naming the principal ties each guess to one invitation, which can then be locked after 5 wrong attempts. On the phone this adds one field the assistant already knows. Codes therefore need to be unique only among one principal's pending invitations.
9. **Accepting needs an explicit click, and the principal is told which account joined (FR-015, FR-020).** The PRD lets whoever opens the link become the assistant, by design, so that a different email address works. That is kept. Because the link alone grants access, acceptance needs a deliberate confirmation showing the signed-in account, the link is single-use, and the principal's notification includes the accepting account's email so an unintended assistant is obvious and can be removed.
10. **Resending replaces the link as well as the code, and restarts the 14 days (FR-019).** The PRD only says the code is regenerated.
11. **"Settings → Calendars" at the Full level is limited to choosing which connected calendars are checked for conflicts (FR-004, FR-006).** The existing page also connects and removes calendar accounts. Those stay with the principal, as does deleting event types (the PRD lists create, edit, hide and reorder) and connecting apps or managing webhooks from within an event type. This is the one place where an existing page needs to behave differently for an assistant.
12. **Assistant activity also lists switches into the principal's account (FR-061).** PRD §12 limits activity to booking history. Availability and event-type edits made in acting-as mode leave no itemised trail in v1, so the switch record is the minimum that lets a principal see that an assistant was in their account. A full change history for those edits is listed as out of scope.
13. **"Show in notifications" for booking questions does not exist today.** PRD §10.2 refers to it as if it did. It is assumed to be a new per-question choice, off by default, so no booking answers reach chat unless the principal opts in.
14. **Reschedule and Cancel links in chat are the existing booking links and are not ended by removal (FR-054).** They are kept as the PRD describes. They carry the same ability every attendee of that booking already has, so a removed assistant who kept an old message can still cancel or reschedule that one booking as an attendee could, but cannot confirm, decline or see anything else. If that is not acceptable, these links should open the signed-in inbox instead.
15. **Admin limits apply to existing delegations (FR-066, FR-067).** The PRD does not say what happens to existing delegations when the maximum level is lowered or the feature is turned off. They are capped or suspended, not deleted.
