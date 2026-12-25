# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Assistant Access — let someone else run your calendar. A Cal.diy user (the principal) invites another user on the same instance (the assistant) to manage their calendar at one of three access levels. The assistant gets a combined Assistant Inbox across all principals they serve, can switch into a principal's account ('acting as') within the granted level, and receives notifications in team chat (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, generic webhook) with one-click Accept and Decline. Ships behind the `assistant-access` flag, with instance-wide limits set by the instance admin."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite an assistant and let them join (Priority: P1)

A principal opens Settings → Assistants, enters the assistant's email address, picks an access level (Bookings, Bookings & availability, or Full calendar management) and optionally a label such as "Front desk". Cal.diy emails an invitation link and also shows a 6-digit join code next to the pending invitation. Whoever opens the link while signed in, or enters the code at Settings → Assistants → Join with a code, becomes the assistant. If they are not signed in, they sign in or sign up first and are returned to the link. The principal is emailed "Maria Costa is now your assistant (Bookings)". Pending invitations expire after 14 days and can be resent or cancelled.

**Why this priority**: Nothing else works without a delegation. It is also the feature's core promise: delegate without sharing a password or disabling two-factor authentication.

**Independent Test**: With the feature enabled, one user invites a second user, who joins by link. Repeat with a join code. In both cases the delegation becomes active and the principal is notified. No password is shared.

**Acceptance Scenarios**:

1. **Given** a principal on an instance with the feature enabled, **When** they submit an email, a level and a label, **Then** a pending invitation appears in their list with a join code, and an invitation email is sent to that address.
2. **Given** a pending invitation, **When** a signed-in user opens the link, even with an account email different from the one invited, **Then** the invitation becomes active for that user and the principal receives the "now your assistant" email.
3. **Given** an invitation link opened by someone who is not signed in, **When** they sign in or sign up, **Then** they are returned to the same link and the join completes.
4. **Given** a pending invitation with a join code, **When** any signed-in user enters the code at Join with a code, **Then** they join that invitation and the code stops working.
5. **Given** a pending invitation older than 14 days, **When** someone opens its link or enters its code, **Then** they are told it has expired and no delegation is created.
6. **Given** a pending invitation, **When** the principal resends it, **Then** a new email goes out, the link and code from before stop working, and the 14-day period restarts. **When** the principal cancels it, **Then** neither the link nor the code works any more.
7. **Given** the principal opens their own invitation link or enters their own code, **Then** they are refused.
8. **Given** a user who has already used or lost an invitation, **When** the link or code is used a second time, **Then** it is refused with a clear message and nothing changes.

---

### User Story 2 - Work every principal's requests from one inbox (Priority: P1)

An assistant who serves several principals opens the Assistant Inbox (`/assistant`). It lists unconfirmed requests, today's and upcoming bookings, and recent cancellations for all their principals, each row showing the principal's name and avatar. The default view is all principals with status "Needs action". The assistant can filter by principal (multi-select), status and date range. On each row they can Confirm, Decline (with a reason), Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show without switching accounts. Each principal also has a Calendar tab showing a week view of when the principal is free or busy.

**Why this priority**: This is the headline value (G2). Northgate's front desk manages 14 calendars without logging in and out 14 times.

**Independent Test**: Give one assistant active delegations from two principals, each with a pending request. The assistant confirms one request and declines the other from the inbox, and both principals' bookings change accordingly.

**Acceptance Scenarios**:

1. **Given** an assistant with active delegations from three principals, **When** they open the inbox, **Then** they see the pending requests of all three principals, each row labelled with that principal's name and avatar.
2. **Given** the inbox, **When** the assistant filters to one principal or to a date range, **Then** only matching rows are shown.
3. **Given** a pending request row, **When** the assistant confirms it, **Then** the booking is confirmed, and the attendee email and booking history read "Confirmed by Maria Costa on behalf of Dr. Erik Lund".
4. **Given** a request row, **When** the assistant declines with a reason, **Then** the booking is declined and the reason is delivered to the attendee as it would be if the principal had declined.
5. **Given** a user with no active delegation, **When** they look for the inbox, **Then** there is no navigation entry and opening `/assistant` directly does not show any principal's data.
6. **Given** an assistant's delegation is removed or left, **When** the inbox refreshes or the assistant attempts an action on one of that principal's rows, **Then** that principal's rows disappear and the action is refused.
7. **Given** an assistant opens a principal's Calendar tab, **Then** they see only free and busy time. They never see titles, attendees, descriptions or locations of the principal's personal or external-calendar events.

---

### User Story 3 - Receive requests in team chat and accept them there (Priority: P2)

An assistant opens their notification preferences for a principal, pastes an incoming-webhook URL, chooses the chat product (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, or a generic JSON endpoint), picks which events notify (new request, cancellation, reschedule) and turns the daily digest on or off. "Send a sample message" posts a sample immediately and shows the HTTP status and the response body from the chat server. From then on each new request, cancellation or reschedule appears in the channel with principal name, event type, date and time in the principal's time zone, attendee name and email, and booking-question answers marked "show in notifications". New requests carry Accept and Decline buttons that work without signing in, plus Reschedule and Cancel links.

**Why this priority**: Halvorsen's secretaries say "if the request doesn't show up in Mattermost, it doesn't exist". It is high value, but the inbox already delivers the core value without it.

**Independent Test**: Configure an assistant's channel, send a sample, create a booking request for the principal, and confirm the message arrives with working Accept and Decline links. Open Accept and verify the booking is confirmed.

**Acceptance Scenarios**:

1. **Given** a configured channel and a new booking request for the principal, **When** the request is created, **Then** one message in the format of the chosen chat product is delivered to the channel.
2. **Given** a channel hosted on an internal hostname or private network address that the instance admin has allowed, **When** a sample or real message is sent, **Then** it is delivered.
3. **Given** a chat server that answers with a redirect, **When** a message is delivered, **Then** the redirect is followed, subject to the same destination rules as the first request.
4. **Given** the sample message dialog, **When** the chat server replies, **Then** the dialog shows its HTTP status and body, even when the status is a success but the body reports a misconfiguration.
5. **Given** a delivery failure, **When** retries run, **Then** delivery is attempted up to 3 times over about 10 minutes with increasing waits, after which it is abandoned and the failure is logged.
6. **Given** several assistants pointing at one shared channel, **When** a request arrives, **Then** the channel may receive one message per assistant, and the first Accept or Decline wins while later ones tell the clicker the request was already handled.
7. **Given** the daily digest is on, **When** it is 07:00 in the assistant's time zone, **Then** the assistant receives one email listing, per principal, pending requests and that day's bookings, and nothing is sent on a day with no content for any principal.
8. **Given** a message was posted in chat and the delegation is later removed, **When** anyone opens the Accept or Decline link from that old message, **Then** it no longer confirms or declines anything.

---

### User Story 4 - Act as a principal (Priority: P2)

From the avatar menu, an assistant chooses Act as → a principal. A coloured banner appears on every page ("Acting as Erik Lund · Bookings · Switch back"). Within the granted level, every existing page works exactly as it does for the principal: Bookings for all levels, plus Availability for the second level, plus Event Types and Settings → Calendars for the third. Pages outside the level are hidden. Opening one by URL sends the assistant to the principal's Bookings → Upcoming. The assistant can switch to another principal or back to themselves without signing out.

**Why this priority**: It lets assistants fix an event type or availability without the principal being involved (G3), but most day-to-day work is in the inbox.

**Independent Test**: An assistant with Bookings & availability access acts as a principal, edits a schedule and a date override, then tries to open Event Types by URL. The edits are saved and the Event Types visit is redirected. Switching back restores the assistant's own account.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the assistant chooses Act as for that principal, **Then** the banner shows the principal, the level and a Switch back control, and the pages for that level show the principal's data.
2. **Given** acting-as mode at Bookings level, **When** the assistant opens Availability or Event Types, from the sidebar or by URL, **Then** the entry is not in the sidebar and the URL redirects to the principal's Bookings → Upcoming.
3. **Given** acting-as mode at any level, **Then** Settings → Assistants is never shown or reachable, and no assistant-delegation changes can be made.
4. **Given** acting-as mode at any level, **Then** none of the following can be done on the principal's account: change password, email or two-factor settings; create or view API keys; delete or lock the account; manage security or sessions; use instance-admin features, even if the principal is an instance admin.
5. **Given** a user with no active delegation from X, **When** they attempt to act as X by any means, **Then** it is refused.
6. **Given** an action taken in acting-as mode, **When** it is recorded, **Then** booking history shows the principal as actor and the assistant as the person who impersonated them, displayed as "by Maria Costa (assistant)", and any attendee email says it was done by the assistant on behalf of the principal.
7. **Given** the assistant is acting as one principal, **When** they switch to another principal or back to themselves, **Then** it takes effect immediately and no stale data from the previous principal remains visible.

---

### User Story 5 - Manage and revoke assistants (Priority: P1)

In Settings → Assistants a principal sees active assistants (level, label, "assistant since" date, last activity) and pending invitations with their join codes. They can change a level, edit a label, remove an assistant, and view "Assistant activity": the last 90 days of booking-history entries made by their assistants on the principal's bookings, whether through the inbox or acting-as mode. Removal takes effect immediately. An assistant can see "People I assist" on their own Settings → Assistants page and can Leave a delegation. Deleting or locking either account ends the delegation.

**Why this priority**: Immediate revocation (G6) and attribution (G5) are what make delegation safe. They have to ship with invitations.

**Independent Test**: With an assistant actively acting as a principal, the principal removes the assistant. The assistant's next request of any kind is refused, they are no longer able to see the principal in the inbox or Act as menu, and both parties get the expected emails.

**Acceptance Scenarios**:

1. **Given** an active assistant currently acting as the principal in an open tab, **When** the principal removes them, **Then** the assistant's very next action or page load is refused and they are returned to their own account.
2. **Given** a principal changes an assistant's level, **When** the assistant's next action runs, **Then** the new level applies, including for an acting-as session already in progress.
3. **Given** a removal, **Then** the assistant receives an email, the principal disappears from their inbox and Act as menu, and chat notifications and digest entries for that principal stop.
4. **Given** an assistant chooses Leave, **Then** the delegation ends the same way as a removal and the principal is told.
5. **Given** either account is deleted or locked, **Then** the delegation ends and, for the assistant side, any acting-as session ends at the next request.
6. **Given** the Assistant activity view, **Then** it lists only entries on the principal's own bookings, made by that principal's assistants, within the last 90 days. It never shows what an assistant did on their own bookings or for other principals.

---

### User Story 6 - Instance admin enables and bounds the feature (Priority: P2)

An instance admin turns Assistant Access on in Settings → Admin → Features (off by default). In Settings → Admin → Assistant Access they set the maximum access level principals may grant (default Full calendar management) and the maximum number of assistants per principal (default 10). They can also list the internal chat destinations (hostnames or address ranges) to which notifications may be sent.

**Why this priority**: The instance-level controls are needed for a safe rollout, but a default configuration works for the first partners.

**Independent Test**: With the feature off, no assistant UI is reachable. Turn it on, set the max level to Bookings, and a principal can no longer pick a higher level.

**Acceptance Scenarios**:

1. **Given** the feature is off, **Then** no assistant navigation, pages or notifications exist for any user, and existing delegations grant nothing until it is turned back on.
2. **Given** a maximum level of Bookings, **When** a principal tries to grant a higher level, **Then** only levels up to the maximum are offered and a request for a higher one is refused.
3. **Given** the maximum is lowered below an existing delegation's level, **Then** that delegation's effective level drops to the new maximum at once, and raising the maximum later does not restore it beyond what the principal granted.
4. **Given** a maximum of N assistants, **When** a principal already has N active plus pending, **Then** adding another is refused with a message naming the limit.

---

### Edge Cases

- A person is invited by an email that has no Cal.diy account: after sign-up they complete the join from the link or the code.
- The same person already has an active delegation from this principal: a second acceptance is refused and no duplicate is created.
- Two people use the same link or code at the same moment: exactly one becomes the assistant, and the other gets the "already used" message.
- Someone guesses join codes: repeated wrong codes by one user, or in aggregate across the instance, are throttled and logged, and a correct code from a throttled user is also refused until the lock clears.
- A principal who is an assistant to someone else, or an assistant who is also a principal: both roles coexist and acting-as mode never chains (an assistant acting as A cannot act as A's assistants' principals).
- An instance admin is made a principal: the assistant never gains admin abilities.
- A principal changes their email or name: delegations are unaffected. An assistant changing their own email does not affect delegations.
- A booking is reassigned, deleted or already past: inbox actions on it fail with a clear message and the row refreshes.
- A booking request is already confirmed by the principal or another assistant: Accept from the inbox, the chat link or the digest says so and changes nothing.
- A chat server is down, slow, returns an error, or returns a redirect loop: delivery is retried as specified, abandoned afterwards, and never blocks the booking itself.
- A webhook URL points at loopback, link-local, cloud metadata or any other destination not allowed by the admin: the save or send is refused with an explanation and nothing is sent.
- A booking-question answer is long or contains markup: it is truncated and escaped for the target chat product.
- An assistant's time zone changes: the digest follows the new zone from the next day.
- The feature is turned off while acting-as sessions are open: they end at the next request.
- Pending invitation on a principal who is later deleted or locked: the invitation is void.

## Requirements *(mandatory)*

### Functional Requirements

**Invitations and joining**

- **FR-001**: A principal MUST be able to invite an assistant by email, choosing one access level and an optional label, and the system MUST create a pending invitation that expires 14 days after creation or resend.
- **FR-002**: The system MUST email the invitation address a single link that identifies the invitation and MUST show the principal a 6-digit numeric join code for each pending invitation.
- **FR-003**: Any signed-in user MUST be able to accept an invitation by opening its link or entering its code, regardless of which email address their account uses. A user who is not signed in MUST be taken through sign-in or sign-up and returned to the same link.
- **FR-004**: An invitation MUST be usable once only. Accepting it MUST make the delegation active, record who accepted and when, and invalidate the link and code.
- **FR-005**: Resending MUST invalidate the previous link and code and issue new ones. Cancelling or expiry MUST invalidate both.
- **FR-006**: The system MUST refuse an invitation that a principal tries to accept themselves, one for an expired, cancelled or already-used invitation, and a second active delegation between the same principal and assistant.
- **FR-007**: The system MUST limit join-code and link attempts per user and across the instance so that guessing 6-digit codes is impractical, MUST log throttled attempts, and MUST NOT reveal whether a code belongs to any particular principal when an attempt fails.
- **FR-008**: The system MUST limit how many invitations a principal can send in a given period so the invitation email cannot be used for spam. The limit MUST be a reasonable default.
- **FR-009**: On acceptance the principal MUST receive an email naming the assistant and the access level. The principal's list MUST show the assistant's account name and email, so that a joiner using an unexpected address is visible and can be removed at once.
- **FR-010**: An assistant MUST be able to set, per principal, a chat channel (kind and webhook URL), whether the daily digest is on, and which of new request, cancellation and reschedule notify, during or after joining.

**Access levels**

- **FR-011**: The system MUST offer exactly three levels:
  - Bookings: view the principal's bookings; confirm or decline requests; reschedule; cancel; request reschedule; add guests; change location; mark no-shows.
  - Bookings & availability: everything in Bookings, plus schedules, date overrides, holidays, travel schedules and out-of-office entries.
  - Full calendar management: everything above, plus create, edit, hide and reorder event types, and choose which connected calendars are checked for conflicts.
- **FR-012**: A principal MUST be able to change an assistant's level or label at any time, and the effective level MUST be the lower of the granted level and the instance maximum.
- **FR-013**: Access levels MUST be enforced on every operation, not only through hidden menus. Any operation not explicitly permitted for the level MUST be refused in acting-as mode, even if the page or action is reached directly.
- **FR-014**: A delegation MUST give access only to the delegating principal's data. Holding a delegation from one principal MUST NOT give access to any other user's bookings or account.

**Assistant Inbox**

- **FR-015**: Users with at least one active delegation MUST see an Assistant Inbox listing, across all their principals, unconfirmed requests, today's and upcoming bookings, and recent cancellations (the last 7 days), each row showing the principal's name and avatar.
- **FR-016**: The inbox MUST support filtering by principal (multi-select), status and date range, defaulting to all principals and "Needs action".
- **FR-017**: From a row the assistant MUST be able to Confirm, Decline with a reason, Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show, each behaving as it does for the principal today, with only the actions the level allows.
- **FR-018**: Inbox actions MUST be performed in the assistant's own identity and MUST be refused for bookings that do not belong to a principal with an active delegation to that assistant.
- **FR-019**: Each principal MUST have a Calendar tab in the inbox, available at every access level, showing a week view of the principal's free and busy time and matching what the principal sees in Availability → Troubleshooter. It MUST show busy blocks without their titles, attendees, locations or other details.

**Acting-as mode**

- **FR-020**: An assistant MUST be able to act as any principal with an active delegation to them from the avatar menu, switch between principals and return to their own account without signing out, and MUST NOT be able to act as anyone else.
- **FR-021**: While acting as a principal, every page and operation permitted for the level MUST behave as for the principal, with no assistant-specific variants, and a persistent banner MUST show the principal, the level and a Switch back control.
- **FR-022**: Pages outside the level MUST be hidden from navigation and MUST redirect to the principal's Bookings → Upcoming when opened directly. Settings → Assistants MUST never be available in acting-as mode.
- **FR-023**: In acting-as mode, the following MUST always be refused regardless of level: changing the principal's password, email or two-factor settings; creating or revealing API keys or other credentials; deleting or locking the account; managing the principal's assistants; managing the principal's login sessions; and any instance-admin capability.
- **FR-024**: Delegation status, level, instance maximum, feature flag and both accounts' state MUST be re-checked on every request. Removal, leaving, a level reduction, account deletion or locking, or turning the feature off MUST take effect on the assistant's next request, including in open tabs.

**Revocation and lifecycle**

- **FR-025**: A principal MUST be able to remove an assistant, and an assistant MUST be able to leave. Either ends access immediately and emails the other party.
- **FR-026**: After removal, leaving or account deletion or locking, the system MUST stop chat notifications and digest entries for that delegation and MUST make previously posted Accept and Decline links unusable for it.
- **FR-027**: The system MUST NOT retain delegation data in a way that lets an ended delegation grant access again. Re-granting access requires a new invitation.

**Notifications**

- **FR-028**: The system MUST deliver chat messages for new requests, cancellations and reschedules to each active assistant whose preferences include that event, formatted for the chosen chat product (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, or generic JSON).
- **FR-029**: Each message and digest entry MUST contain the principal's name, the event type, the date and time in the principal's time zone, the attendee's name and email, and booking-question answers marked "show in notifications". Long values MUST be truncated and escaped for the target product.
- **FR-030**: Messages for requests needing confirmation MUST include Accept and Decline actions that work without signing in, and every message MUST include links to the booking's existing Reschedule and Cancel pages.
- **FR-031**: Accept and Decline links in chat and digests MUST be specific to one booking and one delegation, usable only to confirm or decline that booking, and expire when the booking is handled, the request lapses or the delegation ends. A confirmation made this way MUST be recorded as made through the assistant's channel and attributed to the assistant who configured it, not to the principal.
- **FR-032**: Delivery MUST retry with growing intervals, 3 attempts over about 10 minutes, then stop and log the failure. Delivery failure MUST NOT delay or fail the booking.
- **FR-033**: "Send a sample message" MUST post a sample notification immediately and show the HTTP status and the response body returned by the chat server. The shown body MUST be limited in length.
- **FR-034**: Delivery MUST follow HTTP redirects up to a small fixed limit, and every redirect target MUST be subject to the same destination rules as the original URL.
- **FR-035**: Outbound chat delivery MUST send only to destinations permitted by the instance. Public destinations are permitted by default. Internal hostnames and private network addresses MUST be permitted when the instance admin has allowed them, so that office-network Mattermost and Zulip servers work. Loopback, link-local and cloud-metadata addresses MUST always be refused. The rules MUST be applied to the address actually connected to, not only to the hostname typed.
- **FR-036**: The webhook URL MUST be stored encrypted, MUST be shown only in masked form after it is saved, and MUST NOT be visible to the principal or to other assistants. The principal MUST be able to see that an assistant has chat notifications enabled and which chat product, without seeing the URL.
- **FR-037**: The daily digest MUST be sent at 07:00 in the assistant's time zone to assistants who have it on, as one email per assistant covering all principals with pending requests and that day's bookings. It MUST NOT be sent when it would be empty.
- **FR-038**: Invitation, "now your assistant", "removed" and digest emails MUST use the instance's existing email templates and configured sender.

**Attribution, audit and privacy**

- **FR-039**: Actions through the inbox MUST be recorded with the assistant as the actor and the principal as the booking owner. Actions in acting-as mode MUST be recorded with the principal as actor and the assistant as the impersonator. In both cases booking history MUST show "by <assistant name> (assistant)".
- **FR-040**: Emails to attendees caused by an assistant's action, in either mode, MUST say it was done by the assistant on behalf of the principal, for example "Confirmed by Maria Costa on behalf of Dr. Erik Lund".
- **FR-041**: The principal MUST be able to view "Assistant activity" for the last 90 days, listing booking-history entries on their own bookings made by their assistants through either path, and no other entries.
- **FR-042**: Assistants MUST see when a principal is busy but not what the busy blocks are, in the Calendar tab and in every other view the assistant is given. This is the same rule Cal.diy applies to anyone else viewing availability.
- **FR-043**: The system MUST write structured server logs for invite, join, join throttling, acting-as switch, revoke, leave and notification delivery (status code, latency), and MUST NOT log webhook URLs, join codes, invitation tokens or response bodies in full.
- **FR-044**: The system MUST record the data needed to measure delegations created per week, share of invites accepted by link versus code, inbox actions per assistant per day, share of requests confirmed from chat, and time-to-confirm.

**Rollout and configuration**

- **FR-045**: The feature MUST ship disabled by default and be enabled by an instance admin. When enabled, every user MUST be able to invite assistants and join with a code with no per-user setup.
- **FR-046**: An instance admin MUST be able to set the maximum access level principals can grant (default Full calendar management), the maximum number of assistants per principal counting active and pending (default 10), and the list of internal chat destinations that are allowed.
- **FR-047**: The feature MUST introduce no teams, organizations, shared event types or round-robin, and MUST NOT merge accounts. Assistants keep using their own account for their own calendar.

### Key Entities

- **Assistant delegation**: A principal's grant of access to one assistant. Attributes: principal, assistant (empty while pending), invited email, invitation link token, 6-digit join code, access level, label, status (pending, active, revoked, left, expired), the assistant's chat channel kind and URL (secret), daily digest on or off, events that notify, and when it was created, accepted, revoked and when it expires. At most one active delegation exists per principal and assistant pair.
- **Principal**: A Cal.diy user who owns the calendar and grants access.
- **Assistant**: A Cal.diy user on the same instance who has their own account and may serve any number of principals.
- **Access level**: One of Bookings, Bookings & availability, Full calendar management. It determines which operations and pages are available.
- **Acting-as session state**: Which principal, if any, an assistant is currently acting as. It is derived from a live active delegation and is never trusted on its own.
- **Chat notification**: A message or digest entry about a booking event, sent to an assistant's channel or email, with booking-specific action links.
- **Booking history entry**: The existing record of an action on a booking, extended to show the assistant as actor or impersonator.
- **Assistant Access instance settings**: Feature flag, maximum access level, maximum assistants per principal, allowed internal chat destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can invite an assistant, and the assistant can accept, in under 1 minute of active effort, with no password shared and no change to two-factor settings (G1).
- **SC-002**: A user can join by code, with the code read to them over the phone, in under 1 minute, without waiting for an email.
- **SC-003**: An assistant serving 14 principals can see and act on all pending requests from a single list, without switching accounts, and confirms a request in 3 interactions or fewer from the list.
- **SC-004**: After removal, leaving, level reduction, account deletion or locking, or feature disablement, 100% of the assistant's subsequent actions that rely on the ended access are refused, with no refresh or waiting period needed (G6).
- **SC-005**: 100% of booking actions taken by an assistant, through inbox or acting-as mode, are attributable to that assistant in booking history and in attendee emails (G5).
- **SC-006**: In testing, no assistant at any level can read the title, attendees, location or description of a principal's personal or external-calendar busy blocks, and no assistant can perform any operation outside their level, including by direct URL or direct request (G4).
- **SC-007**: Chat messages arrive in the channel within 1 minute of the booking event for 95% of events when the chat server is reachable, and failed deliveries are retried 3 times over about 10 minutes.
- **SC-008**: Beta partners' median time-to-confirm for booking requests drops by at least 50% compared with before adoption.
- **SC-009**: Among beta partners, no instance continues to share a principal's login with an assistant after the assistant has been invited, as reported at the end of the beta.
- **SC-010**: Support tickets of the form "can't accept invite" for this feature stay below those on the comparable invite flows (312 tickets in Sept 2026), with the link and code paths together covering at least 95% of successful joins.

## Assumptions

- Assistants and principals are users on the same instance; assistants may serve many principals and principals may have many assistants, up to the instance maximum.
- The web app is the only surface in v1. API key and API v2 delegation, assistants creating new bookings from a principal's booking page, bulk confirm, per-assistant digest time (fixed at 07:00 local), and hiding specific event types from assistants are all out of scope (PRD §3 and §14). Pellucid's "everything except private matters" need is met in v1 only by choosing a lower access level.
- The PRD's open questions are resolved for v1 as stated above: no bulk confirm, no assistant booking, digest fixed at 07:00 local, no per-event-type hiding.
- "Recent cancellations" in the inbox means the last 7 days.
- The daily digest lists, per principal, pending requests and that day's bookings. Its exact layout follows the existing email style.
- Invitations are accepted by whoever holds the link or code, as the PRD requires, because 27% of failed accepts came from address mismatches. To compensate, the spec adds single use, throttling (FR-007), expiry, an acceptance notice to the principal showing the joiner's name and email (FR-009), and immediate removal.
- The PRD's design note that acting-as is resolved once in the session layer with no per-procedure changes would, taken alone, give an assistant everything the principal can do at every level, since the access level would then only affect menus. This spec treats that as unacceptable and requires level enforcement and a never-allowed list (FR-013, FR-023) to hold on every operation. How to achieve this without touching every procedure is a planning decision.
- The PRD's statement that internal hostnames and addresses "must work" is read as: they work once an instance admin has allowed them (FR-035, FR-046). Allowing arbitrary internal destinations for any user would let any assistant probe the instance's internal network and read the responses through the sample dialog.
- The PRD says chat Accept and Decline links behave exactly as if the principal clicked them. The spec instead binds them to one booking and one delegation, ends them when the delegation ends, and attributes the result to the assistant (FR-031), to meet the PRD's own goals G5 and G6. Anyone who can see the shared channel can use a link while it is valid; this is accepted because the channel is chosen by an assistant the principal trusted with Bookings access.
- "Assistant activity" in the principal's Settings → Assistants is limited to the principal's own bookings (FR-041) so that principals do not see assistants' unrelated activity.
- The booking-access rule for assistants applies to a booking only if its owner is a principal with an active delegation to the actor (FR-014, FR-018).
- If the instance admin lowers the maximum level, existing delegations are capped immediately without being edited, and without email. If the admin lowers the maximum number of assistants, existing delegations stay and only new ones are blocked.
- When the feature is turned off, delegation data is kept and grants nothing until it is turned on again.
- Existing email templates, sender configuration, booking history, one-click confirmation mechanism, availability Troubleshooter, feature flags and admin settings are reused. All user-facing strings are translatable.
- The beta partners' timeline (beta 2027-02-15, GA 2027-03-29) and the milestone dates in the PRD guide delivery order: delegations and invites, then acting-as and the inbox, then chat notifications and digest.
