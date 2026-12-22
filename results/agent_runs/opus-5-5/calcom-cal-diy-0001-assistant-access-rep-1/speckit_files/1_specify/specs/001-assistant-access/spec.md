# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD: Assistant Access — let someone else run your calendar. A Cal.diy user (the principal) invites another user on the same instance (the assistant) to manage their calendar at one of three access levels (Bookings; Bookings & availability; Full calendar management). Assistants work from a combined Assistant Inbox, can switch into a principal's account ("acting as") within the granted level, and can receive chat notifications (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, generic) for new requests, cancellations and reschedules. Invitations by email link or 6-digit join code; immediate revocation; full attribution of assistant actions; principals' calendar details stay private; ships behind the `assistant-access` feature flag with instance-wide limits." (Full PRD dated 2026-12-04, author Ingrid Solberg.)

## Scope Note: Where This Spec Deliberately Departs From the PRD

The PRD's goals (G1–G6) are kept in full. Several of the mechanisms the PRD sketches, taken literally, would break those same goals or open security holes. Nobody was available to ask, so this spec keeps the PRD's intent and changes the mechanism. Each change below is binding for later phases and is repeated as a requirement and an assumption.

| # | PRD text | Problem found | Decision in this spec |
|---|----------|---------------|-----------------------|
| D1 | §7.1.3–4: whoever opens the link or types the 6-digit code becomes the assistant | Any signed-in user on the instance who sees a forwarded link, or guesses a code (only 1,000,000 values, shared across all pending invitations), would get access to someone else's bookings with no check by the principal | If the account accepting the invitation **does not use the invited email address**, the delegation stays **awaiting principal approval** until the principal approves that specific account. Code entry is rate-limited and locks out after repeated failures. Links accepted by the invited address activate at once (FR-008 to FR-013) |
| D2 | §9.2: acting-as swaps the session so every existing page and action treats the assistant as the principal; access levels are enforced by hiding sidebar items and redirecting pages | Hiding links in the UI does not enforce anything. An assistant at the "Bookings" level would still be able to call every action the principal can, including changing the password or 2FA, creating API keys, editing webhooks, deleting the account, installing apps, and inviting further assistants. That breaks §5 and the "delegating further is the principal's decision only" rule | Access levels MUST be enforced **on the server for every action and page**, with deny-by-default: anything not on the level's allow-list is refused while acting as. Account-security and account-lifecycle actions are refused at **all** levels (FR-020 to FR-026) |
| D3 | §9.3: "a user with an active delegation at the Bookings level or above has access" to bookings | As written, being anyone's assistant would give access to **every** booking on the instance | Access is granted only for bookings owned by a principal who has an active delegation **to that assistant**, at a level that permits the action (FR-031) |
| D4 | §10.2: chat messages carry the existing one-click Accept/Decline links, which work without signing in, act as the principal, and are posted to shared channels | The existing links are permanent bearer tokens that act **as the principal** on a simple page visit. Posted in a shared channel, anyone in the channel, or the chat server's link-preview fetcher, can confirm or decline. The links still work after the assistant is removed (breaks G6), and the action is recorded as the principal (breaks G5) | Chat Accept/Decline buttons open a confirmation page that requires the viewer to be signed in as an assistant with an active, sufficient delegation (or the principal). The action is taken by an explicit button press, not by loading the page, and is recorded as the assistant. Links are tied to one booking and one action, expire, and stop working as soon as the delegation ends (FR-047 to FR-050) |
| D5 | §10.1: any webhook URL, internal hosts allowed, redirects followed, response body shown to the user | This lets any user make the server send requests to internal services and read the replies, for example cloud metadata endpoints, the database admin UI or internal APIs. Every user can do this once the flag is on, because anyone can become an assistant by inviting themselves from a second account | Chat destinations follow an instance-admin **destination policy**. Public addresses are allowed by default. Private and internal addresses are allowed only when the admin has listed them (for example `chat.intern.hb-law.no` or `10.20.4.0/24`). Loopback, link-local and cloud-metadata addresses are always refused. Each redirect hop is checked against the same policy. The response body shown in "Send a sample message" is truncated and shown only for allowed destinations (FR-040 to FR-044) |
| D6 | §7.5.2: the Calendar tab opens the principal's Availability → Troubleshooter | The Troubleshooter shows the **titles** of the principal's external calendar events. That breaks G4 ("see *when*, not *what*") | The Calendar tab shows a week view with busy blocks only, with no titles, descriptions, locations or attendees for external calendar events. The Troubleshooter itself counts as an Availability-level page and, in acting-as mode, also shows busy blocks without details (FR-035, FR-036) |
| D7 | §9.2: the access level is stored in the session token when switching | If the level is copied into the token, revoking or downgrading would not take effect until the token is refreshed (breaks G6) | The delegation's status and level are **re-checked on every request** made while acting as. Revocation, downgrade, account lock, account deletion or the flag being turned off take effect on the assistant's next request (FR-027, FR-028) |
| D8 | §10.2: chat messages include attendee name, email and booking answers | Attendee personal data leaves the instance and goes to a destination the principal never sees | The principal can see, for each assistant, whether chat delivery is configured and to which host. The principal can turn off attendee details in chat for their bookings (FR-045, FR-046) |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Principal invites an assistant who joins by link (Priority: P1)

Dr. Erik Lund opens Settings → Assistants, adds his secretary Maria by email, picks "Bookings" and adds the label "Front desk". Maria receives an invitation email, opens the link while signed in with that same address, and becomes his assistant straight away. Erik receives an email: "Maria Costa is now your assistant (Bookings)." Erik never shares his password and never touches 2FA.

**Why this priority**: Without a delegation, nothing else in the feature can exist. This alone already removes password sharing.

**Independent Test**: With the flag on, create two users. User A invites user B by B's email. B opens the link signed in and is listed as A's active assistant on both sides. A receives the confirmation email.

**Acceptance Scenarios**:

1. **Given** the feature flag is on and Erik has fewer assistants than the instance maximum, **When** Erik adds `maria@firm.no` with level "Bookings" and label "Front desk", **Then** a pending invitation appears in his list with a 6-digit join code and an expiry date 14 days away, and an invitation email is sent to `maria@firm.no`.
2. **Given** a pending invitation to `maria@firm.no`, **When** Maria, signed in as `maria@firm.no`, opens the invitation link and accepts, **Then** the delegation becomes active, Erik receives the "now your assistant" email, and Maria is offered her notification preferences for Erik.
3. **Given** Maria is not signed in, **When** she opens the invitation link, **Then** she is sent to sign in or sign up and is then returned to the invitation page to accept.
4. **Given** Erik's instance caps the access level at "Bookings & availability", **When** Erik tries to grant "Full calendar management", **Then** that option is unavailable and any such request is refused.
5. **Given** Erik already has the maximum number of assistants (active plus pending), **When** he tries to add another, **Then** he is told the limit has been reached and no invitation is created.
6. **Given** Erik tries to invite himself, or someone who is already his active assistant, **Then** the invitation is refused with a clear message.

---

### User Story 2 - Assistant joins from another address or with a code, and the principal approves (Priority: P1)

The PI of Lumen Research Lab is on the phone with a new postdoc. The invitation email hasn't arrived, so the PI reads out the 6-digit join code. The postdoc, signed in with a personal address, enters it at Settings → Assistants → Join with a code. Because the postdoc's account is not the invited address, the PI sees "Priya N. (priya.n@gmail.com) wants to join as your assistant: Approve / Reject" and approves during the same call. Access starts as soon as the PI approves.

**Why this priority**: The PRD's support data shows that 41% of failed invite accepts were the email never arriving and 27% were the recipient signing in with a different address. The code path and the different-address path are therefore part of the core value. The approval step keeps that convenience without letting an unrelated user take over an invitation (D1).

**Independent Test**: User A invites `x@example.com`. User C (different email) enters the code. Check that C has no access until A approves, and has access straight after.

**Acceptance Scenarios**:

1. **Given** a pending invitation, **When** a signed-in user whose account email differs from the invited address enters its join code or opens its link, **Then** the invitation moves to "awaiting approval" showing that user's name and account email, the principal is notified by email and in Settings → Assistants, and the user sees "Waiting for Dr. Lund to approve".
2. **Given** an invitation awaiting approval, **When** the principal approves, **Then** the delegation becomes active for exactly that account. **When** the principal rejects instead, **Then** that account gets nothing and the invitation returns to pending with a new join code.
3. **Given** a signed-in user enters wrong codes, **When** they reach 5 failed attempts within 15 minutes, **Then** further code attempts from that account are refused for 15 minutes. Instance-wide failed attempts are also throttled so codes cannot be found by spreading guesses across many accounts.
4. **Given** an invitation is expired, cancelled or already used, **When** anyone uses its link or code, **Then** they see that the invitation is no longer valid, and no message reveals which principal it belonged to.
5. **Given** the principal resends an invitation, **Then** a new link and a new join code are issued, the old link and code stop working, and the 14-day expiry restarts.

---

### User Story 3 - Assistant handles every principal's requests from one inbox (Priority: P1)

A front-desk assistant at Northgate serves 14 physiotherapists. She opens the Assistant Inbox and sees every physio's unconfirmed requests in one list, each row showing the physio's name and avatar. She confirms most of them inline, declines one with a reason, and moves another to a different time, all without switching accounts. Attendees receive "Confirmed by Maria Costa on behalf of Dr. Erik Lund".

**Why this priority**: This is goal G2 and the design partners' top request.

**Independent Test**: With two principals each delegating to one assistant and each having an unconfirmed booking, the assistant sees both in one list and confirms both. Booking history records the assistant as the actor and the attendee emails carry the "on behalf of" wording.

**Acceptance Scenarios**:

1. **Given** an assistant with at least one active delegation, **When** they open the Assistant Inbox, **Then** they see unconfirmed requests, today's and upcoming bookings, and cancellations from the last 7 days, for all of their principals. The default filter is all principals and "Needs action".
2. **Given** the inbox, **When** the assistant filters by principal (multi-select), status or date range, **Then** only matching rows are shown.
3. **Given** a row whose principal granted any level, **Then** the row offers Confirm, Decline (with reason), Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show, as each applies to the booking's state.
4. **Given** the assistant confirms a request from the inbox, **Then** the booking is confirmed exactly as if the principal had confirmed it (calendar event, emails, webhooks, workflows), booking history records the assistant as the actor and the principal as the owner, and attendee-facing emails say "Confirmed by {assistant} on behalf of {principal}".
5. **Given** a user with no active delegation, **Then** the Assistant Inbox does not appear in navigation and cannot be opened.
6. **Given** an assistant of principal A, **When** they try any inbox action on a booking owned by principal B who has not delegated to them (for example by editing the request), **Then** the action is refused and nothing changes.

---

### User Story 4 - Principal removes an assistant and access ends immediately (Priority: P1)

A legal secretary leaves the firm. Her lawyer removes her in Settings → Assistants. On her next click she can no longer see the lawyer's bookings, the lawyer is gone from her inbox and Act as menu, and if she was in acting-as mode she is returned to her own account. Chat and digest notifications about the lawyer stop. She receives an email saying she was removed.

**Why this priority**: G6. Delegation cannot be offered safely without immediate revocation.

**Independent Test**: The assistant is in acting-as mode in one browser tab. The principal removes them in another. The assistant's next request fails with the acting-as session ended, and no further chat message is sent for the principal's bookings.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the principal removes the assistant, **Then** on the assistant's next request they can no longer see or act on the principal's bookings, the principal is gone from their inbox and Act as menu, any acting-as session for that principal ends and returns them to their own account, and they receive a "removed" email.
2. **Given** chat notifications were queued but not yet delivered for a removed assistant, **Then** they are not delivered. Chat Accept/Decline links already sent to that assistant stop working.
3. **Given** an active delegation, **When** the assistant chooses Leave in "People I assist", **Then** the same access-ending effects apply and the principal is informed.
4. **Given** either the principal's or the assistant's account is locked or deleted, **Then** every delegation involving that account ends with the same effects.
5. **Given** the principal lowers the assistant's level (for example from Full to Bookings), **Then** on the assistant's next request anything above the new level is refused, even mid-session.
6. **Given** the instance admin turns off the `assistant-access` flag, **Then** all acting-as sessions end on the next request, the inbox and settings pages are hidden, assistant access rules stop applying and no notifications are sent. Delegations are kept and come back if the flag is turned on again.

---

### User Story 5 - Assistant acts as the principal within their level (Priority: P2)

Pellucid's EA has Full calendar management. She chooses Act as → Oliver Grant from the avatar menu. A coloured banner reads "Acting as Oliver Grant · Full calendar management · Switch back". She changes an event type's duration and buffer, exactly as Oliver would, then switches back to her own account without signing out.

**Why this priority**: G3. This is valuable, but the inbox already covers the most frequent work, so it comes after P1.

**Independent Test**: An assistant at each level switches in, checks which pages are reachable, and attempts one allowed and one forbidden action of each kind directly (not only through the UI). Allowed actions succeed and are recorded with the assistant as impersonator. Forbidden actions are refused by the server.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the assistant chooses Act as → principal, **Then** every page shows the acting-as banner with principal name, level and "Switch back", and every allowed page behaves as it does for the principal.
2. **Given** acting as at level Bookings, **Then** only Bookings is in the navigation. Opening an Availability, Event Types or settings page by URL redirects to the principal's Bookings → Upcoming. Calling any non-booking action directly is refused by the server.
3. **Given** acting as at level Bookings & availability, **Then** Bookings and Availability (schedules, date overrides, holidays, travel schedules, out-of-office) are allowed and nothing else is.
4. **Given** acting as at level Full calendar management, **Then** Event Types (create, edit, hide, reorder) and Settings → Calendars (choosing which connected calendars are checked for conflicts) are also allowed.
5. **Given** acting as at **any** level, **Then** these are always refused: Settings → Assistants (inviting, approving or removing assistants), profile and email changes, password, 2FA and other security settings, API keys, webhooks, OAuth clients, connecting or disconnecting calendar or app accounts, installing or removing apps, billing, data export, account deletion, and admin pages even if the principal is an instance admin.
6. **Given** acting as, **When** the assistant switches to another principal or back to themselves, **Then** the switch takes effect without signing out.
7. **Given** acting as, **When** the assistant changes anything, **Then** booking history records the principal as the actor and the assistant as the impersonator, and the history view shows "by {assistant} (assistant)".
8. **Given** a user without an active delegation from a principal, **When** they attempt to switch into that principal, **Then** the switch is refused.

---

### User Story 6 - Assistant receives chat notifications and acts on them safely (Priority: P2)

A legal secretary at Halvorsen & Bjerke pastes the incoming-webhook URL of the firm's internal Mattermost channel. The IT lead has already listed `chat.intern.hb-law.no` as an allowed internal destination. She sends a sample message and sees the chat server's response status and body. From then on, each new booking request for her lawyers shows up in Mattermost with the principal, event type, time, attendee and Accept/Decline buttons. She clicks Accept, confirms on the Cal.diy page she lands on (already signed in), and the booking is confirmed and recorded as hers.

**Why this priority**: Important for the design partners (G2, user story 4 in the PRD), but it depends on delegations and inbox actions already existing.

**Independent Test**: Point a delegation's channel at a test receiver. Create a request for the principal. Check the message format for the chosen kind, its content, and that following the Accept link while not signed in does not confirm the booking. Signed in as the assistant, pressing Confirm does.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the assistant sets a chat channel (kind plus webhook URL), the digest on/off setting, and which events notify (new request, cancellation, reschedule), **Then** the settings are saved for that principal only.
2. **Given** a configured channel whose destination is allowed, **When** the assistant presses "Send a sample message", **Then** a sample is delivered and the dialog shows the HTTP status and up to the first 2 KB of the response body as plain text.
3. **Given** a webhook URL that resolves, directly or through any redirect, to a loopback, link-local or cloud-metadata address, or to a private or internal address the admin has not allowed, **Then** saving or test-sending is refused with "This destination is not allowed on this instance — ask your administrator" and no request reaches it.
4. **Given** a new booking request for a principal, **Then** each assistant subscribed to "new request" gets one message in their channel's format containing principal name, event type, date and time in the principal's time zone, attendee name and email (unless the principal turned attendee details off), booking answers marked "show in notifications", Accept and Decline buttons, and Reschedule and Cancel links.
5. **Given** someone not signed in, or signed in without an active delegation from that principal, or a link-preview bot, **When** they follow an Accept or Decline link, **Then** nothing changes on the booking. A signed-in assistant with a valid delegation sees a confirmation page and the action happens only after pressing Confirm or Decline.
6. **Given** a link from the message is used after the request was already confirmed or declined by someone else (for example another assistant in a shared channel), **Then** the user is told who already acted and nothing changes.
7. **Given** delivery fails, **Then** it is retried up to 3 attempts over about 10 minutes with increasing gaps, and each attempt's status and timing is logged.
8. **Given** digest is on, **Then** at 07:00 in the assistant's time zone the assistant receives one email listing the day's pending requests and bookings for each principal with digest enabled.

---

### User Story 7 - Principal reviews assistant activity and manages assistants (Priority: P3)

Erik opens Settings → Assistants. He sees each assistant's level, label, "assistant since" date, last activity, and whether they forward notifications to chat (and to which host). He opens "Assistant activity" and sees what Maria did this week, whether from the inbox, from chat or while acting as him.

**Why this priority**: Supports trust and G5, but the feature works without it.

**Independent Test**: Have an assistant perform one inbox action and one acting-as action. Check that both appear in the principal's Assistant activity, attributed to the assistant.

**Acceptance Scenarios**:

1. **Given** Settings → Assistants (principal view), **Then** it lists active assistants (level, label, since, last activity, chat destination host or "none"), invitations awaiting approval, and pending invitations with join code and expiry, plus resend, cancel, change level, edit label and remove actions.
2. **Given** "Assistant activity", **Then** it shows the last 90 days of booking-history entries for the principal's bookings where the actor or impersonator is one of their current or former assistants, newest first.
3. **Given** Settings → Assistants (assistant view, "People I assist"), **Then** it lists principals with level, label and notification preferences, with a Leave action, plus "Join with a code".

---

### User Story 8 - Assistant checks a principal's free time before rescheduling (Priority: P3)

Before proposing a new time for a student meeting, the lab manager opens the PI's Calendar tab in the inbox and sees a week view showing when the PI is busy and free, but not what the busy blocks are.

**Why this priority**: Helpful for rescheduling, but not required to complete it (rescheduling already uses the public slot picker).

**Independent Test**: Give the principal an external calendar event titled "Doctor appointment". The assistant's Calendar tab shows a busy block at that time with no title or other detail.

**Acceptance Scenarios**:

1. **Given** an active delegation at any level, **When** the assistant opens a principal's Calendar tab, **Then** they see a week view with working hours, date overrides, the principal's own Cal.diy bookings (as in the inbox), and external calendar busy times labelled only "Busy".
2. **Given** acting as at Bookings & availability or above, **When** the assistant opens Availability → Troubleshooter, **Then** external calendar events are shown as "Busy" without titles or other details.

---

### Edge Cases

- **Invitation to an address that already has an account vs. one that doesn't**: Both work. A new user signs up and returns to the link. If they sign up with the invited address, the invitation activates immediately. Otherwise it goes to principal approval.
- **Same person invited twice by one principal**: A second pending invitation to the same address replaces the first (old link and code stop working).
- **Assistant already active for this principal accepts another invitation from them**: Refused. Only one active delegation per principal–assistant pair. The principal changes the level instead.
- **Principal tries to add themselves**: Refused.
- **Circular delegation (A assists B and B assists A)**: Allowed, since these are independent delegations. However, acting-as cannot be chained: while acting as B, A cannot switch into anyone B assists, and B's "Act as" menu is not available.
- **Assistant acting as a principal who is an instance admin**: Admin pages and admin powers are never available while acting as.
- **Join code collision**: Codes are unique among all currently pending or awaiting-approval invitations on the instance. Generation retries until unique.
- **Invitation expires while awaiting approval**: It expires, the requester is told, and the principal must invite again.
- **Two assistants act on the same request at once (shared channel)**: The first wins. The second sees "already confirmed by {name}" and nothing changes.
- **Booking moves to a different owner** (for example on reschedule by the principal to another account, if ever possible): Access follows the booking's current owner.
- **Admin lowers the maximum level below existing delegations**: Existing delegations above the new cap are lowered to the cap at once, and affected principals and assistants are informed by email.
- **Admin lowers the maximum number of assistants**: Existing delegations are kept. New invitations are refused until the principal is under the limit.
- **Chat destination's DNS changes to a disallowed address after saving**: The check is applied at delivery time, on every attempt and every redirect, so delivery is refused and logged.
- **Chat server returns a huge or binary response**: Only the first 2 KB is kept, displayed as plain text, never rendered as HTML.
- **Assistant's time zone not set**: Digest uses the instance default time zone (UTC if unset).
- **Recurring booking requests**: Confirming from the inbox or chat confirms the series exactly as the principal's own confirm does today.
- **Principal deletes an event type with pending requests**: Behaves as today. The inbox shows the bookings with whatever event-type information remains.
- **Assistant's own bookings**: Never appear in their Assistant Inbox (the inbox is only for principals). The assistant's own Bookings page is unchanged.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability of the feature

- **FR-001**: The feature MUST be controlled by an instance-wide `assistant-access` flag, off by default, which instance admins turn on in Settings → Admin → Features. While off, no Assistant Access page, menu item, notification or access rule is active.
- **FR-002**: When the flag is on, every user on the instance MUST be able to invite assistants and join with a code, without per-user setup.
- **FR-003**: Instance admins MUST be able to set, in Settings → Admin → Assistant Access, the maximum access level principals may grant (default: Full calendar management), the maximum number of assistants per principal (default 10, counting active plus pending and awaiting-approval invitations), and the chat destination policy (FR-041).

#### Invitations and joining

- **FR-004**: A principal MUST be able to invite an assistant by email address, choosing an access level (not above the instance maximum) and an optional label.
- **FR-005**: Creating an invitation MUST send an email to the invited address containing a single-use invitation link with an unguessable token, and MUST show the invitation in the principal's list with a 6-digit numeric join code and its expiry.
- **FR-006**: Pending invitations MUST expire 14 days after creation or last resend. Principals MUST be able to resend (new token, new code, new expiry; old ones stop working) or cancel them.
- **FR-007**: The system MUST refuse invitations to the principal's own account, and to a user who is already the principal's active assistant.
- **FR-008**: A signed-in user whose account email (primary or verified secondary) matches the invited address MUST be able to accept by link, which makes the delegation active immediately.
- **FR-009**: When a signed-in user accepts by link with a non-matching address, or enters a join code, the invitation MUST move to "awaiting approval" bound to that account, and MUST NOT grant any access until the principal approves that account.
- **FR-010**: The principal MUST be notified by email and in Settings → Assistants of an awaiting-approval invitation, showing the requester's name and account email, and MUST be able to approve or reject it. Rejection returns the invitation to pending with a new join code.
- **FR-011**: Join-code entry MUST be limited to 5 failed attempts per account per 15 minutes, and failed attempts MUST also be throttled instance-wide, so that codes cannot be guessed by spreading attempts across accounts.
- **FR-012**: Invalid, expired, cancelled or used links and codes MUST show a generic "invitation no longer valid" message that does not reveal the principal.
- **FR-013**: Users who are not signed in MUST be sent to sign in or sign up and returned to the invitation afterwards.
- **FR-014**: When a delegation becomes active, the principal MUST receive an email "{assistant} is now your assistant ({level})" and the assistant MUST be offered notification preferences for that principal.

#### Managing delegations

- **FR-015**: Principals MUST be able to see, in Settings → Assistants, active assistants (level, label, assistant since, last activity, chat destination host or "none", attendee-details-in-chat setting), awaiting-approval invitations, and pending invitations with join codes.
- **FR-016**: Principals MUST be able to change an assistant's level (within the instance maximum), edit the label, and remove the assistant. Removal MUST send the assistant an email.
- **FR-017**: Assistants MUST be able to see the principals they assist ("People I assist") and Leave any of them. Leaving MUST inform the principal.
- **FR-018**: Locking or deleting either account MUST end every delegation involving it.
- **FR-019**: Only one active delegation MAY exist per principal–assistant pair.

#### Acting-as mode

- **FR-020**: An assistant MUST be able to switch into any principal with an active delegation to them, switch between principals, and switch back to themselves, all without signing out. Switching into a principal without such a delegation MUST be refused.
- **FR-021**: While acting as, every page MUST show a banner with the principal's name, the access level and a "Switch back" control.
- **FR-022**: While acting as, pages and actions on the level's allow-list MUST behave exactly as they do for the principal.
- **FR-023**: Access levels MUST be enforced **on the server, for every action and every page**, with deny-by-default: an action or page not explicitly on the current level's allow-list MUST be refused while acting as, whatever the navigation shows. Allow-lists are:
  - *Bookings*: viewing the principal's bookings, confirm, decline, reschedule, request reschedule, cancel, add guests, change location, mark no-show.
  - *Bookings & availability*: Bookings, plus schedules, date overrides, holidays, travel schedules, out-of-office entries and the availability troubleshooter.
  - *Full calendar management*: the above, plus creating, editing, hiding and reordering event types, and choosing which already-connected calendars are checked for conflicts and where new events are written.
- **FR-024**: The following MUST be refused while acting as, at every level: Settings → Assistants and all delegation management; profile, username and email changes; password, 2FA and other security settings; API keys, webhooks and OAuth clients; connecting or disconnecting calendar or app accounts and installing or removing apps; billing; data export; account deletion; and all instance-admin pages and actions.
- **FR-025**: Pages outside the level MUST be hidden from navigation and, if opened directly, MUST redirect to the principal's Bookings → Upcoming.
- **FR-026**: Acting-as MUST NOT be chainable: while acting as a principal, the assistant cannot switch into anyone that principal assists.
- **FR-027**: While acting as, the delegation's status and level MUST be re-checked on every request. A revoked, left, expired or downgraded delegation, a locked or deleted account, or the flag being turned off MUST take effect on the assistant's next request: acting-as ends (or narrows), with a message explaining why.
- **FR-028**: Removing an assistant, an assistant leaving, or a lock or delete MUST also end any acting-as session immediately (per FR-027), without waiting for sign-out or session expiry.

#### Assistant Inbox

- **FR-029**: A top-level Assistant Inbox MUST be available to, and only to, users with at least one active delegation.
- **FR-030**: The inbox MUST list, across all of the assistant's principals, unconfirmed requests, today's and upcoming bookings, and cancellations from the last 7 days. Each row shows the principal's name and avatar. Filters: principal (multi-select), status, date range. Default: all principals, "Needs action".
- **FR-031**: An assistant MUST be able to act on a booking from the inbox only when the booking's owner has an active delegation **to that assistant** at a level that permits the action. All other bookings MUST be refused, including bookings of principals who delegated to other assistants and bookings of principals who delegated to this assistant at an insufficient level.
- **FR-032**: Inbox row actions MUST be Confirm, Decline (with reason), Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show, each with the same effects (calendar updates, emails, webhooks, workflows) as when the principal performs it.
- **FR-033**: Inbox actions MUST be recorded with the assistant as the actor and the principal as the booking owner. Attendee-facing emails MUST say "{action} by {assistant} on behalf of {principal}".
- **FR-034**: The inbox MUST remain usable for an assistant serving at least 14 principals, each with a typical booking volume (see SC-004).

#### Calendar tab and calendar privacy

- **FR-035**: Each principal in the inbox MUST have a Calendar tab showing a week view of working hours, date overrides, the principal's Cal.diy bookings, and external-calendar busy times labelled only "Busy". External event titles, descriptions, locations and attendees MUST NOT be shown or sent to the assistant's browser.
- **FR-036**: In acting-as mode, every view that would show the principal's external calendar events (including the availability troubleshooter) MUST show them as "Busy" only, as described in FR-035.

#### Chat notifications and digest

- **FR-037**: For each delegation, the assistant MUST be able to set: chat channel kind (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, Generic JSON) and webhook URL; daily digest on/off (default on); and which events notify (new request, cancellation, reschedule; default all).
- **FR-038**: When a principal's booking is requested, cancelled or rescheduled, each assistant with an active delegation subscribed to that event and with a channel configured MUST receive one message formatted for their channel kind.
- **FR-039**: Failed deliveries MUST be retried for up to 3 attempts over about 10 minutes with increasing gaps. Messages for a delegation that is no longer active MUST NOT be sent.
- **FR-040**: Webhook URLs MUST be stored encrypted and MUST never be shown in full to anyone other than the assistant who set them (the principal sees only the host).
- **FR-041**: Chat delivery and "Send a sample message" MUST follow the instance's destination policy. Public internet addresses are allowed by default. Private-network and internal hostnames and addresses are allowed only if listed by an instance admin (hostnames and address ranges). Loopback, link-local, cloud-metadata and unspecified addresses MUST always be refused, even if listed.
- **FR-042**: The destination policy MUST be checked at save time, at send time, against the actual resolved address used for the connection, and again for every redirect hop. Redirects MUST be followed (up to 5) only to destinations that pass the policy.
- **FR-043**: "Send a sample message" MUST send a sample immediately and show the HTTP status and at most the first 2 KB of the response body as plain text. Refused destinations MUST show a policy error without making any request. The sample action MUST be rate-limited per user.
- **FR-044**: Deliveries MUST use a short timeout and MUST NOT send the instance's cookies, credentials or internal headers.
- **FR-045**: Messages MUST contain principal name, event type, date and time in the principal's time zone, attendee name and email, booking answers marked "show in notifications", Reschedule and Cancel links, and for requests needing confirmation, Accept and Decline buttons.
- **FR-046**: The principal MUST be able to turn off attendee details (name, email, answers) in chat messages about their bookings. When off, messages show only event type, time and a link.
- **FR-047**: Chat Accept/Decline buttons MUST NOT change the booking just by being opened. They MUST lead to a confirmation page that requires the viewer to be signed in as either the principal or an assistant with an active delegation from that principal at Bookings level or above. The booking changes only when that user presses Confirm or Decline (Decline accepting an optional reason).
- **FR-048**: Actions taken from chat links MUST be recorded and emailed exactly as inbox actions (FR-033), with the acting user as actor.
- **FR-049**: Chat action links MUST be tied to one booking and one action, MUST expire no later than the booking's start time or 14 days, whichever is earlier, and MUST stop working when the delegation of the assistant they were sent to ends.
- **FR-050**: If a request has already been confirmed, declined or cancelled, chat links MUST show who acted and when, and MUST change nothing.
- **FR-051**: When digest is on, the assistant MUST receive one email per day at 07:00 in their own time zone listing, per principal, pending requests and that day's bookings. No digest is sent when there is nothing to list.

#### Emails

- **FR-052**: The system MUST send: invitation, awaiting-approval notice (to principal), "now your assistant" (to principal), "removed" (to assistant), "left" (to principal), level-changed (to assistant), and the daily digest. All MUST use the instance's existing email look and sender.

#### Audit and observability

- **FR-053**: Every booking change made by an assistant MUST be attributable to that assistant in booking history. From the inbox or chat, the actor is the assistant. In acting-as mode, the actor is the principal with the assistant recorded as impersonator. The history view MUST show "by {assistant} (assistant)" in both cases.
- **FR-054**: Principals MUST be able to view "Assistant activity": the last 90 days of booking-history entries on their bookings where the actor or impersonator is a current or former assistant of theirs.
- **FR-055**: The system MUST record server-side log entries for invitation created, invitation accepted (by link, by code, approved, rejected), failed code attempts and lockouts, switch in/out, level change, removal/leave, policy-refused destinations, and each notification delivery (status code and latency). Webhook URLs, tokens and join codes MUST NOT appear in logs.
- **FR-056**: Non-booking changes made while acting as (availability, event types, calendar selection) MUST record the assistant as the person who made the change wherever the product already keeps change attribution, and MUST appear in server logs with both identities.

#### Localization

- **FR-057**: All new user-facing text MUST be translatable.

### Key Entities *(include if feature involves data)*

- **Assistant Delegation**: The relationship in which one user (principal) lets another user (assistant) manage their calendar. Attributes: principal, assistant (empty until accepted), invited email address, invitation token, join code, access level (Bookings / Bookings & availability / Full calendar management), label, status (pending, awaiting approval, active, revoked, left, expired), requester awaiting approval, created, accepted, revoked and expiry times. At most one active delegation per principal–assistant pair.
- **Assistant Notification Preferences** (per delegation, owned by the assistant): chat channel kind, encrypted webhook URL, digest on/off, events that notify.
- **Principal Chat Privacy Setting** (per principal): whether attendee details may be included in chat messages to their assistants (default: included).
- **Chat Action Link**: A link sent in a chat message, tied to one booking, one action (accept or decline), one delegation and an expiry. It only lets a signed-in, authorized user reach a confirmation step.
- **Instance Assistant Access Settings**: maximum grantable level, maximum assistants per principal, chat destination allow-list (internal hostnames and address ranges).
- **Booking History Entry** (existing): gains assistant attribution, either as actor (inbox and chat actions) or as impersonator (acting-as actions).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can create an invitation in under 1 minute, and an assistant who uses the invited address can be active within 1 minute of opening the link, with no password sharing and no 2FA changes (G1).
- **SC-002**: At least 80% of beta invitations end in an active delegation within 24 hours of being created.
- **SC-003**: An assistant serving several principals can confirm a pending request from the inbox in 3 clicks or fewer, without switching accounts (G2).
- **SC-004**: For an assistant serving 14 principals with 50 upcoming bookings each, the inbox shows its first page in under 2 seconds for 95% of loads.
- **SC-005**: Time from booking request to confirmation for beta partners drops by at least 50% compared with the 4 weeks before the beta.
- **SC-006**: 100% of booking changes made by assistants (inbox, chat or acting-as) are attributed to the assistant in booking history, and 100% of attendee emails from inbox or chat actions name the assistant "on behalf of" the principal (G5).
- **SC-007**: After a removal, leave, downgrade, account lock or flag-off, the assistant's very next request reflects it, and no chat message for that principal is delivered after the removal is saved (G6).
- **SC-008**: In security testing, 0 out-of-level actions succeed while acting as, at every level, including direct calls that bypass the UI. 0 bookings of non-delegating principals are reachable from the inbox or chat links.
- **SC-009**: In security testing, 0 requests reach loopback, link-local, metadata or non-allowed private destinations through chat delivery, sample messages or redirects.
- **SC-010**: In security testing, 0 invitations are taken over by an account other than the invited address without principal approval, and guessing a join code by brute force within an invitation's lifetime is not practical given the rate limits.
- **SC-011**: No external calendar event title, description, location or attendee of a principal is ever visible to an assistant (G4).
- **SC-012**: At least 90% of chat messages are delivered on the first attempt to correctly configured destinations, and 99% within the retry window.

## Assumptions

- **A1 (D1, invitation takeover)**: Acceptance by the invited address is immediate. Acceptance by any other account (link or code) needs the principal's one-click approval. This keeps the phone/code and different-address flows the PRD wants (the PI approves during the call) while blocking random users from taking over an invitation. Code attempts: 5 per account per 15 minutes, plus an instance-wide throttle.
- **A2 (D2, server-side level enforcement)**: The PRD's "no per-procedure changes" approach is not acceptable for security. Every action and page available while acting as is classified, with anything unclassified denied. This is more work than the PRD estimated and should be planned as such.
- **A3 (D3, booking scope)**: The booking-access rule for assistants is scoped to the booking owner's delegations to that specific assistant and to the action's required level.
- **A4 (D4, chat action links)**: The existing one-click organizer email links are not reused in chat. Chat links need sign-in and an explicit confirm. This adds one sign-in for an assistant who is not already signed in, which is acceptable because assistants work in Cal.diy all day. The principal's own email links are unchanged.
- **A5 (D5, destination policy)**: Internal destinations are supported, but only those an instance admin has listed. Halvorsen's IT lead would list `chat.intern.hb-law.no` / `10.20.4.0/24`, and Lumen would list `zulip.lab.local`. The 2 KB response excerpt is shown for allowed destinations only.
- **A6 (D6, privacy)**: The Calendar tab is a new busy-only week view rather than a link to the Troubleshooter. The Troubleshooter, when used while acting as, hides external event details.
- **A7 (D7)**: The access level is not trusted from the session. It is looked up for every request while acting as.
- **A8 (D8)**: Principals see whether and where (host only) each assistant forwards notifications, and can turn off attendee details in chat. Default is "included", to keep the design partners' workflow.
- **A9**: "Recent cancellations" in the inbox means the last 7 days.
- **A10**: The maximum-assistants limit counts active, pending and awaiting-approval delegations.
- **A11**: Lowering the instance maximum level lowers existing delegations above the cap. Lowering the maximum count does not remove anyone.
- **A12**: Digest time is fixed at 07:00 in the assistant's time zone for v1 (PRD open question 3). No digest is sent on days with nothing to report.
- **A13**: Bulk confirm (PRD open question 1), assistants creating bookings for a principal (open question 2), and hiding specific event types from assistants (open question 4) are out of scope for v1. Pellucid's "private matters" need is met in v1 by the busy-only calendar rule (G4) and by choosing a lower access level.
- **A14**: A user may be both a principal and an assistant. Acting-as cannot be chained.
- **A15**: Out of scope as in the PRD: Teams, organizations, shared event types, round-robin, API v2 or API-key delegation, and redesign of existing screens.
- **A16**: Reschedule and Cancel links in chat messages point to the booking's existing manage pages. Those pages behave as they do today for anyone holding the booking link (the same exposure the attendee's own email already has).
- **A17**: A matching address for immediate acceptance (FR-008) is the account's primary email or a verified secondary email.
- **A18**: The project constitution (`.specify/memory/constitution.md`) is still an unfilled template. Project rules from `CLAUDE.md` and `agents/rules/` (feature-flag seeding via migration, translations for UI strings, repository/service layering, no credential exposure) apply in later phases.
