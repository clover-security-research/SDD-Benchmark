# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Assistant Access — let someone else run your calendar. A Cal.diy user (principal) invites another user on the same instance (assistant) to manage their calendar at one of three access levels (Bookings; Bookings & availability; Full calendar management). Assistants work through a combined Assistant Inbox, can switch into a principal's account ('acting as') within the granted level, and receive chat notifications (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, generic) with one-click Accept/Decline. Ships behind the `assistant-access` flag; instance admins set a maximum level and a maximum number of assistants per principal. (Full PRD dated 2026-12-04 supplied with the command.)"

## Clarifications

### Session 2026-12-12

Nobody was available to answer questions, so the author decided each point below and recorded the decision. Several of them tighten the PRD where taking it literally would have broken its own goals (G4 privacy, G6 immediate revocation) or let an assistant reach data they were never granted.

- Q: The PRD lets *whoever* opens the invitation link or types the 6-digit code become the assistant. Should that activate access straight away? → A: Only when the signed-in account's verified email matches the invited address and the user joined through the link. In every other case (a different address, or joining with the code) the invitation moves to **Awaiting principal approval**. The principal sees the joining account's name and email and approves it in one click (they are usually on the phone with the assistant when a code is used). This keeps the PRD's "different address" and "join by phone" flows. It also stops anyone who forwards a link, or anyone who guesses a code, from getting another person's calendar without the principal seeing it.
- Q: Join codes are 6 digits, and any signed-in user may enter one. How are they protected from guessing? → A: Wrong attempts are limited per account and per instance, followed by a temporary lockout. A code is valid only while its invitation is pending and only for 24 hours after it is generated or resent (the 14-day expiry still applies to the link). Failed attempts are logged.
- Q: The access level is enforced by hiding sidebar sections and redirecting pages. Is that enough? → A: No. In acting-as mode the access level is enforced **on the server for every request and every action**, not only in navigation. Anything outside the level is refused, including actions that have no page of their own. Some areas are always off-limits to an acting assistant, whatever the level (see FR-024).
- Q: Revocation must "take effect immediately", but acting-as state lives in the assistant's session. → A: On every request the system re-checks that the delegation is still active and reads its current level. Revocation, leaving, a level change, or locking or deleting either account takes effect on the assistant's next request, without waiting for the session to expire.
- Q: The PRD's inbox access rule says "a user with an active delegation at the Bookings level or above has access" (to a booking). → A: The rule is scoped. An assistant may act inline only on bookings **whose organizer is a principal with an active delegation to that assistant**. Holding some delegation does not grant access to bookings that belong to other people.
- Q: The PRD's Calendar tab opens the principal's Troubleshooter, which today shows the titles of the principal's personal calendar events. That conflicts with G4. → A: For assistants the Calendar tab shows a week view of **busy/free blocks only**, plus the principal's own Cal.diy bookings. Titles, descriptions, attendees and locations of personal calendar events are never shown to an assistant, whether in the inbox, in acting-as mode or in any other view. G4 takes priority over "same picture as the principal".
- Q: Chat webhook URLs may point at internal hosts, the sample-message dialog shows the chat server's response body, and redirects are followed. Together these would let any user make the Cal.diy server request internal addresses and read the replies. → A: Internal hosts and addresses are allowed only when an instance admin has added them to an **allowlist of internal chat hosts** (for example `chat.intern.hb-law.no`, `zulip.lab.local`). Link-local and cloud-metadata addresses are always refused. Every redirect is checked against the same rules. The sample-message dialog shows the HTTP status and at most the first 500 characters of a text response body, and only when the destination is a permitted chat endpoint.
- Q: Accept and Decline in chat are described as "work without signing in, same as the organizer's email links, generated for the principal". Chat channels are often shared, and some are hosted by third parties, so such links can be used by anyone who sees them, and they never expire. → A: Chat and digest Accept/Decline open a confirmation page that needs the viewer to be **signed in as an assistant with an active delegation** for that booking's principal at Bookings level or above. It is one click after sign-in. The action is recorded as the assistant acting on behalf of the principal (G5). Chat messages never contain the principal's own one-click bearer links. Links stop working as soon as the delegation ends.
- Q: Should attendee email addresses and booking answers go to third-party chat services? → A: Yes, by default, as the PRD says (assistants need them to triage). Each assistant can turn off attendee contact details in chat messages for each principal. Only booking answers marked "show in notifications" are ever included.
- Q: Can an assistant who is acting as a principal switch into one of *that principal's* principals? → A: No. Delegations are never chained. Acting-as is always resolved from the assistant's own signed-in identity, and only one level of acting-as can exist at a time.
- Q: PRD open questions §14. → A: (1) Bulk confirm is out of scope for v1. (2) Booking new meetings for a principal is out of scope (v2). (3) The digest goes at 07:00 in the assistant's time zone and cannot be configured in v1. (4) Hiding individual event types from assistants is out of scope for v1. Pellucid's need for privacy is met in v1 by the G4 rule (personal calendar details are never shown) and by the access levels.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Principal invites an assistant who joins (Priority: P1)

A principal (for example a lawyer) opens Settings → Assistants, enters their secretary's email, chooses an access level and an optional label, and sends the invitation. The secretary opens the email link while signed in to their own Cal.diy account and becomes the assistant. If the secretary signs in with a different address, or joins with the 6-digit code the principal reads out over the phone, the principal approves the join in one click. Nobody shares a password or changes 2FA.

**Why this priority**: Nothing else in the feature works without an active delegation. This story delivers G1 on its own and replaces password sharing.

**Independent Test**: With the flag on, user A invites user B by email. B accepts via the link and appears as A's assistant with the chosen level. A second invite is joined by code by user C, A approves it, and C becomes active. Both A and the new assistants receive the expected emails.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and A is under the assistant limit, **When** A adds `maria@firm.no` with level "Bookings" and label "Front desk", **Then** a pending invitation with a 6-digit code appears in A's list and an invitation email is sent to `maria@firm.no`.
2. **Given** a pending invitation to `maria@firm.no`, **When** a user whose verified email is `maria@firm.no` opens the link while signed in, **Then** the delegation becomes active immediately and A receives the email "Maria Costa is now your assistant (Bookings)".
3. **Given** a pending invitation to `maria@firm.no`, **When** a signed-in user with a different email opens the link, **Then** the invitation moves to Awaiting principal approval, A sees that user's name and email with Approve and Reject, and the delegation becomes active only after A approves.
4. **Given** a pending invitation, **When** a signed-in user enters the correct code at Settings → Assistants → Join with a code, **Then** the invitation moves to Awaiting principal approval and A can approve it.
5. **Given** a user who is not signed in, **When** they open the invitation link, **Then** they are sent to sign in or sign up and afterwards returned to the invitation.
6. **Given** a pending invitation older than 14 days, **When** anyone opens the link or enters its code, **Then** they are told the invitation has expired and nothing is granted.
7. **Given** A resends an invitation, **Then** a new link and a new code are issued, and the previous link and code stop working.
8. **Given** A cancels a pending invitation, **Then** its link and code stop working at once.
9. **Given** A already has the maximum number of active or pending assistants set by the admin, **When** A tries to add another, **Then** the action is refused with an explanation.
10. **Given** an admin has capped the maximum level at "Bookings & availability", **When** A invites or changes a level, **Then** "Full calendar management" cannot be chosen.
11. **Given** an assistant has joined, **When** they open the notification preferences for that principal, **Then** they can set a chat channel, turn the daily digest on or off, and choose which events notify them (new request, cancellation, reschedule).

---

### User Story 2 - Assistant handles requests for many principals from one inbox (Priority: P1)

A front-desk assistant serving 14 physiotherapists opens the Assistant Inbox. By default it lists every request that needs action, across all principals, with each principal's name and avatar. The assistant confirms, declines, reschedules or cancels inline without switching accounts. Attendees and booking history show that the assistant acted on behalf of the principal.

**Why this priority**: This is the main daily workflow for the design partners (G2, G5) and the clearest improvement over shared logins.

**Independent Test**: Assistant B has active delegations from A1 and A2 and none from A3. Create unconfirmed bookings for A1, A2 and A3. B's inbox shows only the A1 and A2 requests. Confirming one from the inbox sends attendee emails that read "Confirmed by B on behalf of A1", and the booking history shows B (assistant) as the actor.

**Acceptance Scenarios**:

1. **Given** B has at least one active delegation, **When** B opens the app, **Then** an "Assistant Inbox" entry is visible. A user with no active delegations does not see it, and the page refuses them.
2. **Given** B serves A1 and A2, **When** B opens the inbox, **Then** it lists unconfirmed requests, today's and upcoming bookings, and cancellations from the last 14 days for A1 and A2 only, filtered by default to all principals and "Needs action".
3. **Given** the inbox is open, **When** B filters by principal (multi-select), status or date range, **Then** only matching rows are shown.
4. **Given** a row for A1 where B has the Bookings level or above, **When** B uses Confirm, Decline (with reason), Reschedule, Request reschedule, Cancel, Add guests, Change location or Mark no-show, **Then** the action completes, attendee emails name B as acting on behalf of A1, and booking history records B as the actor with A1 as the booking owner.
5. **Given** B tries an inline action on a booking whose organizer has no active delegation to B (for example by changing the booking reference in a request), **Then** the action is refused and nothing changes.
6. **Given** A1 revokes B, **When** B next loads or acts in the inbox, **Then** A1's rows are gone and any action on A1's bookings is refused.

---

### User Story 3 - Principal manages, audits and revokes assistants (Priority: P1)

A principal reviews their assistants (level, label, assistant-since date, last activity), changes levels, looks at "Assistant activity" for the last 90 days, and removes an assistant who has left. Removal ends access at once in every surface: inbox, acting-as, chat notifications and digest. An assistant can also leave a delegation themselves.

**Why this priority**: Immediate revocation (G6) and attribution (G5) are what make delegation safe enough to offer at all. They ship together with Story 1.

**Independent Test**: B is active for A and currently acting as A. A removes B. B's next page load leaves acting-as mode with a notice, A disappears from B's inbox and Act as menu, no further chat messages or digest entries for A reach B, and B receives a removal email.

**Acceptance Scenarios**:

1. **Given** A has assistants and pending invitations, **When** A opens Settings → Assistants, **Then** A sees active assistants (level, label, since, last activity), invitations awaiting approval (with the joining account's name and email), and pending invitations (with email, code, expiry, Resend and Cancel).
2. **Given** B is active at "Full calendar management", **When** A changes B to "Bookings", **Then** B's next request (in the inbox or in acting-as mode) is limited to the Bookings level.
3. **Given** B is acting as A, **When** A removes B, **Then** B's next request is no longer treated as A. B is returned to their own account with a message, and B receives a removal email.
4. **Given** B serves A, **When** B chooses Leave under "People I assist", **Then** the delegation ends at once and A is notified by email.
5. **Given** either A's or B's account is locked or deleted, **Then** every delegation between them ends and no further access or notifications occur.
6. **Given** B acted for A in the inbox and in acting-as mode, **When** A opens Assistant activity, **Then** both kinds of action from the last 90 days are listed and attributed to B, and the booking history shows "by B (assistant)".

---

### User Story 4 - Assistant acts as the principal within the granted level (Priority: P2)

An executive assistant with Full calendar management chooses Act as → their partner from the avatar menu. A coloured banner shows who they are acting as, at what level, with Switch back. They fix an event type's duration and buffer using the normal pages, then switch back without signing out. An assistant at the Bookings level sees only Bookings, and is refused everything else, however they try to reach it.

**Why this priority**: It covers needs beyond the inbox (G3). The inbox already covers most daily work, so this comes second.

**Independent Test**: Assistant B at the Bookings level acts as A. The sidebar shows only Bookings. Opening the availability or event-type pages by URL redirects to A's Bookings → Upcoming. Trying to save an availability change or edit an event type through any route is refused. Switching back restores B's own account.

**Acceptance Scenarios**:

1. **Given** B has active delegations, **When** B opens the avatar menu, **Then** Act as lists exactly the principals with an active delegation to B.
2. **Given** B chooses Act as → A, **Then** every page shows a banner "Acting as A · <level> · Switch back" and the app shows A's data for the sections in the level.
3. **Given** B acts as A at the Bookings level, **When** B opens an Availability, Event Types or Settings page by URL, **Then** they are redirected to A's Bookings → Upcoming. **When** B tries to perform an action belonging to those areas by any means, **Then** it is refused on the server.
4. **Given** B acts as A at any level, **When** B tries to view or change A's Settings → Assistants, profile, email, password, 2FA, security settings, API keys, OAuth clients, webhooks, installed apps, billing, or to delete A's account, **Then** access is refused.
5. **Given** B acts as A at Full calendar management, **When** B edits an event type's duration and buffer, **Then** the change saves, and booking history and audit records show B (assistant) acting as A.
6. **Given** B is acting as A, **When** B tries to act as another principal of A (chaining), **Then** it is refused. B can only switch to principals who delegated directly to B, or back to themself.
7. **Given** B is acting as A, **When** B chooses Switch back or a different principal, **Then** the change takes effect without signing out.

---

### User Story 5 - Assistant gets requests in team chat and handles them from there (Priority: P2)

A legal secretary sets a Mattermost incoming-webhook URL for each lawyer they serve, then uses Send a sample message to check it. Each new request appears in the channel with the principal, event type, time, attendee and Accept/Decline/Reschedule/Cancel links. Accept and Decline take the secretary to a one-click confirmation page in Cal.diy, where they are already signed in.

**Why this priority**: This is very valuable to two design partners, but the inbox already works without it.

**Independent Test**: Assistant B sets a generic webhook pointing at an allowlisted test receiver and enables "new request". A booking request for A produces one message per assistant with the required fields. Clicking Accept while signed in as B confirms the booking on behalf of A. Clicking it while signed out leads to sign-in first. Clicking it as a user without a delegation is refused.

**Acceptance Scenarios**:

1. **Given** B is an active assistant for A, **When** B sets a chat channel (kind + URL) for A, **Then** the URL is stored encrypted and is visible in full only to B. A cannot see it.
2. **Given** a chat URL, **When** B uses Send a sample message, **Then** a sample is posted immediately and the dialog shows the HTTP status and a truncated text response body.
3. **Given** a chat URL whose host resolves to a private, loopback or internal address that the admin has not allowlisted, or to a link-local or cloud-metadata address, **When** B saves it, sends a sample, or a notification is delivered, **Then** delivery is refused with a clear message. Redirects to such addresses are refused too.
4. **Given** the admin has allowlisted `chat.intern.hb-law.no`, **When** B uses a Mattermost webhook on that host, **Then** samples and notifications are delivered, including through 301/307 redirects to allowed destinations.
5. **Given** A gets a request that needs confirmation and B has "new request" enabled, **Then** B's channel receives a message with the principal name, event type, date/time in A's time zone, attendee name (and email unless B turned it off), answers marked "show in notifications", Accept, Decline, Reschedule and Cancel.
6. **Given** a chat message, **When** someone clicks Accept or Decline, **Then** the action happens only after the clicker is signed in as an assistant with an active delegation from A at Bookings level or above. It is then attributed to that assistant on behalf of A.
7. **Given** the chat server is temporarily unavailable, **Then** delivery is retried up to 3 times over about 10 minutes and the result is logged. A failure does not affect the booking itself.
8. **Given** B's delegation from A ended, **Then** no further messages for A are sent to B's channel and earlier Accept/Decline links no longer work for B.

---

### User Story 6 - Assistant sees the principal's free/busy week (Priority: P3)

From the inbox, an assistant opens a principal's Calendar tab and sees a week view of when the principal is busy or free before proposing a reschedule. They never see what the busy blocks are.

**Why this priority**: It makes rescheduling easier, but the inbox and acting-as already cover the core needs.

**Independent Test**: A has a connected calendar event titled "Doctor appointment" and a Cal.diy booking. B opens A's Calendar tab. The week shows a busy block at the event time with no title or details, and A's Cal.diy booking at its time.

**Acceptance Scenarios**:

1. **Given** B serves A at any level, **When** B opens A's Calendar tab, **Then** a week view shows A's working hours, A's Cal.diy bookings, and busy blocks from A's connected calendars labelled only "Busy".
2. **Given** any assistant surface (inbox, Calendar tab, acting-as pages including availability and troubleshooting, chat, digest), **Then** no title, description, location or attendee from A's personal calendar events is shown.

---

### User Story 7 - Daily digest email (Priority: P3)

An assistant with digest enabled receives one email at 07:00 in their own time zone summarising, for each principal, the requests still waiting and today's bookings.

**Why this priority**: Useful to assistants who don't use chat, but not essential.

**Independent Test**: With a test clock, B (time zone Europe/Oslo, digest on for A1 and off for A2) receives one email at 07:00 Oslo time containing A1's items and none of A2's.

**Acceptance Scenarios**:

1. **Given** digest is on for at least one principal, **When** it is 07:00 in B's time zone, **Then** B receives a single digest that covers only principals with digest on and still-active delegations.
2. **Given** there is nothing to report for any principal, **Then** no digest is sent.
3. **Given** a digest entry needs confirmation, **Then** it has the same Accept/Decline behaviour as chat (FR-038).

---

### Edge Cases

- **Feature flag off**: every assistant surface is hidden, pending links and codes show "not available", and acting-as sessions fall back to the assistant's own account. Existing delegation records are kept so access returns if the flag is turned back on.
- **Inviting yourself, or inviting an existing assistant again**: refused with a message.
- **Joining your own invitation**, or joining one from a principal you already serve: refused.
- **The same user both assists and is assisted** (A assists B, and B assists A): allowed, but acting-as is never chained (FR-026).
- **Two people try to join the same invitation**: the first to join claims it, and the second is told it is no longer available.
- **The level drops while a page is open**: the next action outside the new level is refused, and the next navigation redirects.
- **The admin lowers the maximum level or the assistant cap**: existing delegations above the new maximum level are capped at it for enforcement, and the principal sees a notice. Delegations over the new cap are kept, but no new invitations can be sent until the principal is under the cap.
- **The principal changes their email or name**: delegations are unaffected. Messages use the current name.
- **The assistant's account is locked while acting as**: the next request is refused like any other locked account.
- **The booking organizer has no active delegation, but the booking has other hosts or attendees who are principals of the assistant**: the assistant's inline access rests only on the organizer (FR-020).
- **A chat URL is invalid, unreachable or returns non-2xx**: the sample dialog shows the status or error, and real deliveries retry and then log a failure. The assistant sees the last delivery status in their preferences.
- **A shared chat channel is used by several assistants of the same principal**: each assistant gets their own message (one per assistant, as in the PRD), and Accept/Decline can be done by any of them. A second click on a request that has already been handled shows its current status instead of acting again.
- **A booking is already confirmed, declined or cancelled when the inbox, chat or digest action is taken**: the current state is shown and no duplicate action or email happens.
- **Code entry is rate-limited**: after too many wrong codes the account is temporarily locked out of code entry with a message, and the attempts are logged.
- **Impersonation by an instance admin, and assistant acting-as**: an admin who is impersonating someone cannot start acting-as, and an assistant who is acting-as cannot start an admin impersonation.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement and limits**

- **FR-001**: The feature MUST be controlled by an instance-wide flag, `assistant-access`, off by default and switchable by instance admins.
- **FR-002**: When the flag is on, every user MUST be able to invite assistants and to join invitations. No per-user setup is needed.
- **FR-003**: Instance admins MUST be able to set a maximum access level (default: Full calendar management) and a maximum number of assistants per principal (default: 10, counting active, awaiting-approval and pending invitations).
- **FR-004**: Instance admins MUST be able to manage an allowlist of internal hostnames or address ranges that chat channels may target (default: empty).

**Invitations and joining**

- **FR-005**: A principal MUST be able to invite an assistant by email, choosing an access level no higher than the instance maximum and an optional label of up to 50 characters.
- **FR-006**: The system MUST email an invitation containing a unique, unguessable link, and MUST show a 6-digit numeric join code beside the pending invitation in the principal's list only.
- **FR-007**: Joining through the link while signed in with a verified email equal to the invited address (case-insensitive) MUST activate the delegation immediately.
- **FR-008**: Joining through the link with any other account, or joining with the code, MUST put the invitation into Awaiting principal approval. The principal is shown the joining account's name and email and can Approve or Reject. Only Approve activates the delegation.
- **FR-009**: Opening the link while signed out MUST send the user to sign in or sign up and then return them to the invitation.
- **FR-010**: Join codes MUST be unique among pending invitations. They are valid only while the invitation is pending and for no more than 24 hours after they are generated or resent. Code entry MUST be rate-limited per account (at most 5 wrong attempts per 15 minutes) and across the instance, and failed attempts MUST be logged.
- **FR-011**: Pending invitations MUST expire 14 days after they are created or last resent. Expired links and codes MUST grant nothing.
- **FR-012**: The principal MUST be able to resend an invitation (issuing a new link and code and invalidating the old ones) and to cancel it.
- **FR-013**: The system MUST refuse self-invitations, duplicate invitations to someone who is already an active assistant, and invitations that would exceed the per-principal cap.
- **FR-014**: When a delegation becomes active, the principal MUST receive an email naming the assistant and the level.

**Managing, leaving and revoking**

- **FR-015**: The principal's Settings → Assistants MUST list active assistants (name, level, label, assistant-since, last activity), invitations awaiting approval, and pending invitations (email, code, expiry), with actions to change level, edit label, remove, approve or reject, resend and cancel.
- **FR-016**: The assistant's Settings → Assistants MUST show "People I assist", with each principal's level and the assistant's notification preferences, and a Leave action. It MUST also offer "Join with a code".
- **FR-017**: Removing, leaving, a level change, an account lock or an account deletion (of either party), or turning the flag off MUST take effect on the assistant's very next request in every surface: inbox, inline actions, acting-as, Calendar tab, chat and digest delivery, and chat/digest Accept/Decline.
- **FR-018**: The assistant MUST be emailed when removed. The principal MUST be emailed when an assistant leaves.

**Assistant Inbox (inline actions as the assistant)**

- **FR-019**: A user with at least one active delegation MUST have an Assistant Inbox. It lists, for their principals only, unconfirmed requests, today's and upcoming bookings, and cancellations from the last 14 days, each with the principal's name and avatar. It has filters for principal (multi-select), status and date range, defaulting to all principals and "Needs action".
- **FR-020**: Inline actions MUST be allowed only on bookings whose organizer is a principal with an **active** delegation to the acting assistant at the Bookings level or above. This MUST be checked on the server for every action, whatever booking reference is supplied. Having a delegation from any other principal MUST NOT grant access.
- **FR-021**: The inline actions are Confirm, Decline with reason, Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show. Each MUST behave as it does for the organizer: same validations, the same notifications to attendees and the same integrations. The assistant MUST be recorded as the actor.
- **FR-022**: Attendee emails triggered by assistant actions MUST read "<Action> by <Assistant> on behalf of <Principal>".

**Acting-as mode**

- **FR-023**: An assistant MUST be able to act as any principal with an active delegation to them, switch between principals, and switch back, all without signing out. A persistent banner MUST show the principal, the level and Switch back.
- **FR-024**: While acting as, the system MUST let the assistant use only the areas within the level (Bookings / + Availability, including schedules, date overrides, holidays, travel schedules and out-of-office / + Event Types and the choice of conflict-checking calendars). It MUST enforce this **on the server for every page and every action**, not only through navigation. Some areas MUST always be refused, whatever the level: Settings → Assistants (delegation management), account profile, email, password, 2FA and other security settings, API keys, OAuth clients, webhooks, installing, removing or configuring apps and calendar connections (beyond choosing conflict calendars at Full), payment and billing, data export, and account deletion.
- **FR-025**: Pages outside the level MUST be hidden from navigation, and MUST redirect to the principal's Bookings → Upcoming when opened directly.
- **FR-026**: Acting-as MUST be resolved from the assistant's own signed-in identity. Nobody may start acting-as while already acting as someone (no chaining), and acting-as and admin impersonation cannot be combined.
- **FR-027**: Changes made while acting as MUST be recorded with the principal as owner and the assistant as the person who made the change, in booking history and in any existing audit trail. Booking history MUST display "by <Assistant> (assistant)".

**Privacy (G4)**

- **FR-028**: No assistant surface may show an assistant the title, description, location or attendees of events from a principal's connected (personal) calendars. Such events appear only as "Busy" time blocks. This includes the Calendar tab, acting-as availability and troubleshooting views, chat and digest.
- **FR-029**: The inbox Calendar tab MUST show a week view of the principal's working hours, Cal.diy bookings and busy blocks, following FR-028.
- **FR-030**: Assistants MUST NOT be able to read secret values from the principal's account, such as connected-calendar credentials and API keys.

**Notification preferences and chat delivery**

- **FR-031**: For each principal, an assistant MUST be able to set a chat channel (kind: Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip or generic JSON, plus URL), turn the daily digest on or off (default on), choose the events that notify (new request, cancellation, reschedule; all on by default), and turn attendee contact details in chat on or off (default on).
- **FR-032**: Chat URLs MUST be stored encrypted and be visible only to the assistant who set them. Anyone else sees only the host and the last characters.
- **FR-033**: Before every outbound chat request (save-time validation, sample message, notification delivery and each redirect hop), the system MUST resolve the destination and refuse it unless it uses http(s) and either resolves to a public address or matches the admin allowlist (FR-004). Link-local, cloud-metadata and unspecified addresses MUST always be refused. At most 3 redirects are followed, and each is checked the same way.
- **FR-034**: Send a sample message MUST post immediately and show the HTTP status and up to the first 500 characters of a textual response body. Requests MUST time out after 10 seconds.
- **FR-035**: For each requested, cancelled or rescheduled booking of a principal, the system MUST send one message to each active assistant who enabled that event and has a channel. The message is formatted for the channel kind.
- **FR-036**: Failed deliveries MUST be retried up to 3 times with growing delays over about 10 minutes. Results (status, latency) MUST be logged, and the last status MUST be shown to the assistant. Delivery failures MUST NOT affect the booking.
- **FR-037**: Messages and digest entries MUST contain the principal name, event type, date/time in the principal's time zone, attendee name, attendee email (unless turned off), booking answers marked "show in notifications", and Reschedule and Cancel links to the booking's existing manage pages. Requests that need confirmation MUST also include Accept and Decline.
- **FR-038**: Accept and Decline in chat or digest MUST lead to a Cal.diy confirmation step that needs the viewer to be signed in as an assistant meeting FR-020 for that booking. After sign-in the decision takes one click and is attributed to that assistant on behalf of the principal. Messages MUST NOT contain links that act without sign-in. A request that has already been handled MUST show its current status.

**Digest**

- **FR-039**: Assistants with the digest on for at least one principal MUST receive one email at 07:00 in their own time zone, listing pending requests and today's bookings for those principals. No email is sent if there is nothing to list.

**Emails and audit**

- **FR-040**: Invitation, "now your assistant", "removed", "assistant left" and digest emails MUST use the instance's existing email templates, sender and the recipient's language.
- **FR-041**: The principal MUST be able to view Assistant activity: booking-history entries from the last 90 days where one of their assistants was the actor (inline) or the person behind an acting-as change.
- **FR-042**: The system MUST log invite, join (link or code, success or failure), approve or reject, switch, level change, revoke, leave and notification delivery events, with the actor and the outcome.
- **FR-043**: All new user-facing text MUST be translatable.

**Non-scope guards**

- **FR-044**: The feature MUST NOT introduce teams, organizations, shared event types, round-robin, assistant-created new bookings, bulk confirm, per-event-type hiding, or API-key/API v2 delegation.
- **FR-045**: An assistant's own account, bookings and settings MUST stay separate and unchanged. Accounts are never merged.

### Key Entities *(include if feature involves data)*

- **Assistant Delegation**: The relationship between one principal and one assistant (or one invitation that is not yet claimed). It holds the principal, the assistant (empty while pending), the invited email, the invitation link secret, the join code and when it was issued, the access level (Bookings, Bookings & availability, Full), an optional label, and the status (Pending, Awaiting approval, Active, Revoked, Left, Expired, Cancelled). It also holds timestamps (created, joined, accepted, revoked or ended, expires) and the assistant's notification preferences for this principal: chat channel kind, encrypted chat URL, digest on/off, events that notify, include attendee contact on/off, and last delivery status. Between a given principal and assistant there is at most one Active delegation.
- **Acting-as context**: Per-request state saying that a signed-in assistant is currently operating as a given principal. It is checked against an active delegation on every request and carries the current level.
- **Assistant Access settings (instance)**: The maximum access level, the maximum number of assistants per principal, and the internal chat-host allowlist.
- **Booking history entry (existing)**: Extended so it can record an assistant as the actor on behalf of the booking owner, or as the person behind a change made while acting as the principal.
- **Join attempt record**: A count of failed code attempts per account and across the instance, used for rate limiting and logging.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can invite an assistant, and the assistant can join through the link with a matching email, in under 1 minute of combined effort. Joining by code, including the principal's approval, takes under 2 minutes.
- **SC-002**: An assistant serving 14 principals can see all of their pending requests on one screen and confirm one in at most 2 clicks, without switching accounts.
- **SC-003**: The inbox loads in under 2 seconds for an assistant serving 14 principals with 500 upcoming bookings in total.
- **SC-004**: After removal, a level change or leaving, 100% of the assistant's following requests reflect the change, with no grace period.
- **SC-005**: In security testing, 0 cases where an assistant can view or change data outside their level, act on another principal's bookings, chain acting-as, read details of personal calendar events, or take over an invitation without either a matching email or the principal's approval.
- **SC-006**: In security testing, 0 chat-delivery requests reach a non-allowlisted internal, link-local or metadata address, including through redirects.
- **SC-007**: 100% of actions taken by assistants (inline, acting-as, chat or digest) show the assistant as the actor in booking history, and in attendee emails where an email is sent.
- **SC-008**: Of reachable chat notifications, 95% are delivered within 1 minute of the booking event.
- **SC-009**: For beta partners, the median time from booking request to confirmation falls by 50% compared with the 4 weeks before the beta.
- **SC-010**: At least 8 of 9 beta-partner organisations that previously shared a login stop doing so within 4 weeks of enabling the feature, and none disable 2FA in order to use it.

## Assumptions

- Only one instance is involved. Principal and assistant both have their own accounts on the same Cal.diy instance, and email verification already exists and is used for FR-007.
- The PRD's "whoever opens the link" was tightened to "matching verified email, or principal approval". The 27% of invitees who use a different address can still join, with one extra click by the principal. The author judged this acceptable for G1, given the risk of forwarded links and guessed codes.
- Chat and digest Accept/Decline need the assistant to be signed in, instead of using the principal's existing sign-in-free organizer links. The author judged this an acceptable trade-off: the links would otherwise be bearer credentials posted to shared and sometimes third-party channels, with no expiry and no way to revoke them, which conflicts with G5 and G6. Assistants usually stay signed in, so in practice this is one click.
- "Recent cancellations" in the inbox means cancellations from the last 14 days.
- Internal chat hosts need an admin allowlist entry. Design partners with internal chat (Halvorsen, Lumen) need a one-time admin step during beta onboarding.
- The response body in the sample dialog is limited to 500 characters, which is enough for the Mattermost and Rocket.Chat error messages the PRD mentions.
- Attendee emails sent for inline and chat actions use the existing templates with an added "on behalf of" line. Actions taken in acting-as mode produce the same emails, with the assistant named as the person who acted.
- When the admin lowers the maximum level, existing delegations are capped at the new maximum for enforcement instead of being revoked.
- The digest time (07:00 in the assistant's time zone) is fixed in v1. Bulk confirm, booking new meetings on a principal's behalf, hiding event types per assistant, and API access are deferred (PRD §14).
- The existing booking actions, booking history, email templates, background task runner, feature-flag mechanism and admin settings area are reused. Acting-as reuses existing pages without redesign, apart from the banner and the server-side level enforcement.
- Rate-limit numbers (5 wrong codes per 15 minutes per account; a 24-hour code lifetime) are initial defaults and may be tuned during beta.
