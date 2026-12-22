# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Assistant Access — let someone else run your calendar. A Cal.diy user (the principal) invites another user on the same instance (the assistant) to manage their calendar at one of three access levels, through a combined Assistant Inbox, an 'acting as' mode, and team-chat notifications with one-click Accept/Decline. Behind the `assistant-access` feature flag; beta 2027-02-15, GA in v6.4 (2027-03-29)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Principal invites an assistant and the assistant joins (Priority: P1)

A principal (e.g. a lawyer) opens Settings → Assistants, enters their secretary's email address, picks an access level ("Bookings") and an optional label ("Front desk"). The secretary receives an invitation email, opens the link while signed in to their own Cal.diy account and joins. If the email does not arrive, the principal reads out the 6-digit join code shown next to the pending invitation, and the assistant enters it at Settings → Assistants → Join with a code. The principal can see, change the level of, relabel, and remove assistants, and resend or cancel pending invitations. No password is shared and nobody turns off two-factor authentication.

**Why this priority**: Every other capability depends on a delegation existing. On its own it replaces password sharing, which is the main problem the PRD describes.

**Independent Test**: With the feature flag on, user A invites user B. B joins by link (and separately, a third user joins by code). A sees B as an active assistant with the right level, and both receive the expected emails. Can be tested end to end without the inbox, acting-as or chat notifications.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and A is signed in, **When** A adds an assistant with email, level "Bookings" and label "Front desk", **Then** a pending invitation appears in A's list with its 6-digit join code and expiry date, and an invitation email is sent to that address.
2. **Given** a pending invitation addressed to `maria@firm.no`, **When** Maria opens the link while signed in with a Cal.diy account whose verified email is `maria@firm.no`, **Then** the delegation becomes active immediately, A receives "Maria Costa is now your assistant (Bookings)", and Maria is offered notification preferences for A.
3. **Given** a pending invitation addressed to `maria@firm.no`, **When** a user signed in as `m.costa@gmail.com` opens the link, **Then** the invitation moves to "Awaiting your confirmation" and shows who is asking to join. It becomes active only after A clicks Confirm. A can also Reject the request, which returns the invitation to pending.
4. **Given** A is on the phone with B and reads out the join code, **When** B enters the code at Settings → Assistants → Join with a code, **Then** the invitation moves to "Awaiting your confirmation" showing B's name and email, and becomes active when A confirms it.
5. **Given** a user who is not signed in opens an invitation link, **When** they sign in or sign up, **Then** they are returned to the invitation link and continue the join flow.
6. **Given** a pending invitation older than 14 days, **When** anyone opens its link or enters its code, **Then** they are told the invitation has expired, and A's list shows it as expired with a Resend action.
7. **Given** a pending invitation, **When** A resends it, **Then** a new link and a new join code are issued, the previous link and code stop working, and the 14-day expiry restarts.
8. **Given** A has an active assistant, **When** A changes the level from "Bookings" to "Full calendar management" or edits the label, **Then** the change applies to the assistant's next action without them signing out.

---

### User Story 2 - Assistant handles every principal's requests from one inbox (Priority: P1)

A front-desk assistant who serves 14 physiotherapists opens the Assistant Inbox. They see every physio's unconfirmed requests in one list, each row showing the principal's name and avatar, and they confirm or decline them inline without switching accounts. They can also reschedule, request a reschedule, cancel, add guests, change location and mark no-shows, as far as each principal's access level allows. Attendees and booking history show that the assistant acted on behalf of the principal.

**Why this priority**: This is the PRD's headline ask (G2, Northgate) and gives assistants daily value without the riskier acting-as mode.

**Independent Test**: With two active delegations to B (from A1 and A2), create unconfirmed bookings for A1 and A2. B opens the inbox, sees both under "Needs action", confirms one and declines the other with a reason. The attendees' emails and the booking history both name B as acting on behalf of the principal.

**Acceptance Scenarios**:

1. **Given** B has active delegations from A1 and A2, **When** B opens the Assistant Inbox, **Then** it lists A1's and A2's unconfirmed requests, today's and upcoming bookings, and cancellations from the last 7 days. The default filter is all principals and "Needs action".
2. **Given** the inbox, **When** B filters by principal (multi-select), status or date range, **Then** only matching rows are shown.
3. **Given** an unconfirmed request for A1, **When** B clicks Confirm, **Then** the booking is confirmed, the attendee email reads "Confirmed by Maria Costa on behalf of Dr. Erik Lund", and the booking history records Maria as the actor, labelled "(assistant)", with A1 as the booking owner.
4. **Given** B has no active delegation from A3, **When** B tries any booking action on one of A3's bookings by any means, **Then** the action is refused and nothing changes.
5. **Given** B's delegation from A1 was removed a moment ago, **When** B submits an inbox action on A1's booking from a page that was already open, **Then** the action is refused and A1's rows disappear from B's inbox when it refreshes.
6. **Given** a user with no active delegation, **When** they look at the navigation, **Then** no Assistant Inbox entry is shown, and opening the inbox address directly shows an empty or "not an assistant" state.

---

### User Story 3 - Assistant acts as the principal within the granted level (Priority: P2)

An executive assistant with Full calendar management picks "Act as → Oliver Grant" from the avatar menu. A coloured banner appears on every page ("Acting as Oliver Grant · Full calendar management · Switch back"). They change an event type's duration and buffer, then switch back to their own account without signing out. Pages outside their level are hidden and redirect to the principal's Bookings → Upcoming. Account-security pages are never available in acting-as mode.

**Why this priority**: Covers G3 (the inbox is not enough, e.g. editing event types or availability). It depends on Story 1 and carries the most risk, so it ships after the inbox.

**Independent Test**: B has a "Bookings & availability" delegation from A. B switches into A, edits a schedule, is redirected away from Event Types when opening it by URL, and is refused when trying to change A's password or API keys by any means. B switches back and sees their own account.

**Acceptance Scenarios**:

1. **Given** B has an active delegation from A, **When** B chooses Act as → A, **Then** every page shows the acting-as banner with A's name and the access level, and pages within the level show A's data and work as they do for A.
2. **Given** B is acting as A at "Bookings", **When** B opens Availability or Event Types by URL, **Then** they are redirected to A's Bookings → Upcoming, and any attempt to change A's availability or event types by other means is refused.
3. **Given** B is acting as A at any level, **When** B tries to view or change A's password, two-factor settings, email address, API keys, OAuth clients, webhooks, installed apps or credentials, profile, billing, Settings → Assistants, admin settings or account deletion, **Then** the page is hidden or redirects, and the change is refused by the server, not only hidden in the interface.
4. **Given** B is acting as A, **When** B opens the avatar menu, **Then** B can switch back to themselves or to another principal who has an active delegation to *B*. B never sees principals who delegated to A.
5. **Given** B is acting as A, **When** A removes B (or B's or A's account is deleted or locked, or the instance admin turns the feature off), **Then** B's very next request is served as B (or B is signed out), not as A.
6. **Given** B is acting as A and changes an event type, **When** A views the booking or change history, **Then** the action is shown as "by Maria Costa (assistant)".
7. **Given** A is an instance administrator, **When** B acts as A, **Then** B does not gain any administrator capability.

---

### User Story 4 - Assistant receives requests in team chat and acts on them (Priority: P2)

A legal secretary saves the incoming-webhook address of their firm's internal Mattermost channel in their notification preferences for each lawyer they assist, and sends a sample message to check it works. Each new request then appears in the channel with the principal, event type, time in the principal's time zone, attendee, and the booking answers the principal marked "show in notifications", plus Accept/Decline and Reschedule/Cancel links. They accept from there. A daily digest email summarises the day.

**Why this priority**: Key for the Halvorsen and Northgate partners, but the inbox already covers the core need.

**Independent Test**: B sets a Mattermost webhook for A. A new request for A produces exactly one message in the channel. Following Accept and confirming on the page it opens confirms the booking, recorded as B on behalf of A. After A removes B, no more messages are sent and the earlier Accept link no longer works.

**Acceptance Scenarios**:

1. **Given** B is A's assistant, **When** B saves a chat channel (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip or generic JSON) with a webhook address, **Then** it is stored for that delegation only, and only B can see the full address afterwards.
2. **Given** B clicks "Send a sample message", **When** the chat server responds, **Then** the dialog shows the HTTP status and the first part of the response body, so that configuration errors reported only in the body are visible.
3. **Given** the instance admin has allowed the internal host `chat.intern.hb-law.no`, **When** B saves a webhook on that host, **Then** delivery works. **Given** the destination resolves to a loopback, link-local or cloud-metadata address, or to an internal address the admin has not allowed, **When** B saves it, sends a sample or a redirect leads there, **Then** the request is refused with a clear message.
4. **Given** a new request needing confirmation for A and B has "new request" notifications on, **When** the request is created, **Then** one message is posted to B's channel with Accept and Decline links that work without signing in.
5. **Given** someone opens the Accept link (including a chat app's automatic link preview), **When** the page loads, **Then** nothing changes until a person clicks the confirm button on that page. After that the booking is confirmed and recorded as B on behalf of A.
6. **Given** an Accept/Decline link from a message, **When** the booking has already been handled, the link has expired, or B's delegation from A has ended, **Then** the link does nothing except show its status.
7. **Given** delivery to the chat server fails, **When** retries happen, **Then** there are at most 3 attempts over about 10 minutes, after which the failure is logged and the assistant is not notified again for that event.
8. **Given** B has digest on, **When** it is 07:00 in B's time zone, **Then** B receives one digest email covering all principals with digest enabled, with the same content rules as chat messages.

---

### User Story 5 - Principal reviews activity and removes or loses an assistant (Priority: P2)

A principal checks "Assistant activity" to see what their assistants did in the last 90 days and removes an assistant who has left the firm. The removal takes effect at once: the inbox, Act as menu, chat messages and digest all stop. An assistant can also leave a delegation from "People I assist".

**Why this priority**: G5 and G6 are trust requirements without which principals will not grant access.

**Independent Test**: B performs an inbox action and an acting-as action for A. A sees both in Assistant activity. A removes B, and every way B could still reach A's data (inbox, open acting-as session, chat links, digest) is checked and refused.

**Acceptance Scenarios**:

1. **Given** B has acted for A, **When** A opens Settings → Assistants → Assistant activity, **Then** A sees the last 90 days of booking-history and settings-change entries made by any of their assistants, whether in the inbox or in acting-as mode.
2. **Given** B is active, **When** A clicks Remove, **Then** B loses all access to A immediately (as in Story 3 scenario 5 and Story 4 scenario 6), chat and digest delivery for A stops, and B receives a "removed" email.
3. **Given** B assists A, **When** B clicks Leave in "People I assist", **Then** the delegation ends the same way, and A is notified by email.
4. **Given** A's or B's account is deleted or locked, **Then** all of that user's delegations end at once.

---

### User Story 6 - Assistant checks the principal's free time (Priority: P3)

From the Assistant Inbox, the assistant opens a principal's Calendar tab and sees a week view of when the principal is free or busy, so they can propose a reschedule.

**Why this priority**: Convenience. Reschedule already works without it.

**Independent Test**: A has a connected calendar with a private event "Divorce consultation – client X". B opens A's Calendar tab and sees a "Busy" block at that time with no title, description, location or attendees.

**Acceptance Scenarios**:

1. **Given** B assists A, **When** B opens A's Calendar tab, **Then** B sees A's working hours, Cal.diy bookings and busy times from A's connected calendars for the week.
2. **Given** A's connected calendar has events, **When** shown to B anywhere (Calendar tab, or the availability troubleshooter in acting-as mode), **Then** they appear only as "Busy" with start and end times. Titles and other details are never shown.

---

### User Story 7 - Instance admin enables and limits the feature (Priority: P3)

The instance admin turns on `assistant-access` in Settings → Admin → Features, and in Settings → Admin → Assistant Access sets the maximum access level principals may grant, the maximum number of assistants per principal, and which internal chat hosts are allowed.

**Why this priority**: Needed for rollout. The defaults work without configuration.

**Independent Test**: The flag is off and no Assistant Access UI is visible. The admin turns it on and the UI appears. The admin sets the maximum level to "Bookings" and existing Full delegations then act as Bookings.

**Acceptance Scenarios**:

1. **Given** the flag is off, **Then** no Assistant Access pages, menus, inbox, chat messages or digests are available, existing acting-as sessions end, and existing chat links do nothing.
2. **Given** a maximum of 10 assistants per principal, **When** a principal with 10 active and pending delegations tries to invite another, **Then** the invite is refused with an explanation.
3. **Given** the admin lowers the maximum level, **Then** existing delegations above it are capped at the new maximum straight away, and principals see the capped level.

---

### Edge Cases

- **Self-invite**: a principal cannot invite their own account, and a user cannot join their own invitation by link or code.
- **Duplicate**: if the joining user is already an active assistant of this principal, the invitation is not used and they are told they are already an assistant.
- **Invitation consumed**: an invitation link or code can only be used once. After it has been used to join, or is awaiting confirmation, other users who try it are told it is no longer available.
- **Forwarded or leaked link/code**: nobody can become an assistant through a link opened under a different email, or through a code, without the principal confirming that account by name.
- **Join code guessing**: wrong codes are limited per account (5 failed attempts per 15 minutes) and per instance. Repeated failures lock code entry for that account temporarily. Every code attempt is logged.
- **Chaining**: an assistant acting as a principal cannot act as, see the inbox of, or manage the delegations of that principal's own assistants or principals. Delegation is never transitive.
- **Admin impersonation**: while an instance admin is impersonating a user, that session cannot switch into acting-as. An assistant in acting-as mode cannot start admin impersonation.
- **Level changed mid-session**: if A lowers B's level while B is acting as A, B's next request is checked against the new level, and pages outside it redirect.
- **Principal deleted**: their bookings disappear from assistants' inboxes, and pending chat links no longer work.
- **Accept link and inbox at the same time**: if two assistants (or an assistant and the principal) act on the same request at once, the first one wins and the second sees that it was already handled.
- **Shared chat channel**: several assistants of the same principal pointing at one channel get one message per assistant, each with links tied to that assistant's delegation. Anyone who can read the channel can use those links; principals and assistants are told this when a channel is configured.
- **Webhook redirects**: each redirect target is checked by the same destination rules, with at most 3 redirects.
- **Large response body** from a chat server: only the first 2 KB is shown in the sample dialog, as plain text.
- **Booking-question answers** not marked "show in notifications" never appear in chat messages or digests.
- **Rejected confirmation**: if the principal rejects an "awaiting confirmation" join, the requester is told and the invitation returns to pending with a new code.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement & limits**

- **FR-001**: The system MUST gate all Assistant Access functionality behind an instance-level feature flag `assistant-access`, off by default and switchable by instance admins.
- **FR-002**: When the flag is on, every user MUST be able to invite assistants and to join with a link or code, without per-user setup.
- **FR-003**: Instance admins MUST be able to set a maximum grantable access level (default: Full calendar management) and a maximum number of active plus pending assistants per principal (default 10). Both MUST be enforced by the server. Lowering the maximum level MUST cap existing delegations straight away.
- **FR-004**: Instance admins MUST be able to maintain a list of internal hostnames and private address ranges that chat webhooks may reach (empty by default).

**Invitations & joining**

- **FR-005**: A principal MUST be able to create an invitation with an email address, an access level (Bookings, Bookings & availability, Full calendar management) and an optional label. An invitation email with a unique, unguessable link MUST be sent.
- **FR-006**: Each pending invitation MUST show the principal a 6-digit numeric join code that is unique among pending invitations on the instance. Only the principal can see it.
- **FR-007**: Opening the link while signed in with an account whose verified email matches the invited address MUST make the delegation active immediately.
- **FR-008**: Opening the link with any other account, or entering the join code, MUST put the invitation in an "awaiting confirmation" state showing the requesting account's name and email. The delegation MUST become active only when the principal confirms. The principal MUST be notified by email and in Settings → Assistants, and MUST be able to confirm or reject.
- **FR-009**: Users who are not signed in MUST be routed to sign in or sign up and then returned to the invitation.
- **FR-010**: Pending invitations MUST expire 14 days after creation or the last resend. Expired, cancelled, used or superseded links and codes MUST NOT work.
- **FR-011**: Principals MUST be able to resend an invitation (new link and new code, old ones stop working, expiry restarts) or cancel it.
- **FR-012**: Join-code entry MUST be rate-limited per account and per instance, and all attempts MUST be logged. Invitation creation MUST be rate-limited per principal to prevent invitation-email spam.
- **FR-013**: The system MUST NOT allow self-delegation, duplicate active delegations between the same principal and assistant, or joining an invitation that is already in use.
- **FR-014**: On activation, the principal MUST receive an email naming the assistant and the level.

**Managing & revoking**

- **FR-015**: Settings → Assistants MUST show the principal their active assistants (name, email, level, label, assistant since, last activity), pending and awaiting-confirmation invitations (email, code, expiry), and an Assistant activity view.
- **FR-016**: Principals MUST be able to change an assistant's level, edit the label and remove the assistant. Assistants MUST be able to leave a delegation from "People I assist".
- **FR-017**: Removal, leaving, deleting or locking either account, or turning the flag off MUST end the assistant's access to the principal on the assistant's next request, through every route: inbox, acting-as, booking actions, chat links and digests. The other party MUST be emailed on removal or leaving.
- **FR-018**: Changing a level MUST take effect on the assistant's next request.

**Assistant Inbox**

- **FR-019**: Users with at least one active delegation MUST see a top-level Assistant Inbox listing, for every principal they currently assist, unconfirmed requests, today's and upcoming bookings, and cancellations from the last 7 days. Each row MUST show the principal's name and avatar.
- **FR-020**: The inbox MUST support filtering by principal (multi-select), status and date range, and MUST default to all principals and "Needs action".
- **FR-021**: The inbox MUST offer Confirm, Decline (with reason), Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show, shown according to that row's principal's level. The inbox MUST NOT reveal bookings of users who have not delegated to the assistant.
- **FR-022**: For every booking action taken by a user who is not the booking's owner, the server MUST allow it only if that user has an active delegation **from that booking's owner** at a level that permits the action. Delegations from other principals MUST NOT grant access. This applies to every way of performing the action, not only the inbox.
- **FR-023**: Inbox actions MUST be recorded with the assistant as the actor and the principal as owner, and attendee emails MUST read "‹Action› by ‹assistant› on behalf of ‹principal›".

**Acting-as mode**

- **FR-024**: An assistant MUST be able to switch into, between and out of principals who have an active delegation to them, without signing out. The list of principals MUST always be based on the assistant's own identity.
- **FR-025**: In acting-as mode a persistent banner MUST show the principal's name, the level and a "Switch back" control on every page.
- **FR-026**: In acting-as mode, pages and actions within the level MUST behave as they do for the principal. Pages outside the level MUST be hidden from navigation and redirect to the principal's Bookings → Upcoming.
- **FR-027**: Access levels MUST be enforced on the server for every request made in acting-as mode, using an explicit list of what each level allows. Anything not on the list for the level MUST be refused, including actions that are not tied to a page.
  - *Bookings*: view and act on the principal's bookings.
  - *Bookings & availability*: plus schedules, date overrides, holidays, travel schedules and out-of-office entries.
  - *Full*: plus creating, editing, hiding and reordering event types, and choosing which already-connected calendars are checked for conflicts.
- **FR-028**: Regardless of level, acting-as mode MUST NOT allow viewing or changing the principal's password, two-factor settings, email or verified emails, sessions, API keys, OAuth clients, webhooks, app installations or credentials (connect or disconnect), profile, billing, Settings → Assistants, account deletion, or any instance-admin function.
- **FR-029**: Whether acting-as is still allowed (active delegation, feature on, neither account locked or deleted, current level) MUST be checked again on every request. A stale permission MUST NOT outlive revocation.
- **FR-030**: Actions in acting-as mode MUST be recorded with the principal as actor and the assistant as the person who actually performed them, and shown as "by ‹assistant› (assistant)". This includes changes to availability and event types as well as booking actions.
- **FR-031**: Acting-as MUST NOT be combined with instance-admin impersonation, and MUST NOT be chained (FR-024).

**Notifications**

- **FR-032**: Per delegation, the assistant MUST be able to set a chat channel (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, or generic JSON) with an incoming-webhook address, turn the daily digest on or off, and choose which events notify them (new request, cancellation, reschedule). The webhook address MUST be encrypted at rest and MUST be shown in full only to that assistant.
- **FR-033**: Chat delivery and "Send a sample message" MUST reach only public addresses or admin-allowed internal hosts and ranges (FR-004). Loopback, link-local, cloud-metadata addresses and the Cal.diy instance's own addresses MUST always be refused. Each redirect hop MUST be checked again, with at most 3 redirects. The resolved address MUST be the one connected to.
- **FR-034**: "Send a sample message" MUST show the HTTP status and up to the first 2 KB of the response body as plain text. It MUST be rate-limited per assistant.
- **FR-035**: When a principal receives a new request, a cancellation or a reschedule, each active assistant who opted in to that event MUST get one message in their chat channel. Failed deliveries MUST be retried up to 3 times over about 10 minutes with increasing delays.
- **FR-036**: Messages and digest entries MUST contain the principal's name, event type, date and time in the principal's time zone, attendee name and email, and only the booking-question answers marked "show in notifications". Requests that need confirmation MUST include Accept and Decline links. All messages MUST include links to the booking's reschedule and cancel pages.
- **FR-037**: Chat and digest Accept/Decline links MUST work without signing in, and MUST:
  - be issued for that assistant's delegation, never as a token for acting as the principal;
  - expire when the booking is handled, when the booking start time passes, or after 7 days, whichever is first;
  - stop working when the delegation ends or its level no longer allows confirming;
  - not change anything until the visitor clicks an explicit confirm control, so that link previews and scanners cannot act;
  - be recorded as the assistant acting on behalf of the principal.
- **FR-038**: A daily digest email MUST be sent at 07:00 in each assistant's time zone, covering all their principals with digest enabled. Nothing MUST be sent when there is nothing to report.
- **FR-039**: The system MUST send invitation, "now your assistant", "awaiting your confirmation", "removed", "left" and digest emails using the instance's existing email templates and sender.

**Privacy, audit & logging**

- **FR-040**: Assistants MUST NOT see the title, description, location or attendees of events from the principal's connected external calendars in any Assistant Access surface, including acting-as mode. Those events appear only as busy time. The Calendar tab MUST show the principal's week as free and busy times.
- **FR-041**: The principal MUST be able to see Assistant activity covering the last 90 days of actions by any of their assistants, from both the inbox and acting-as mode.
- **FR-042**: The system MUST log invite, join attempt (success or failure, with method), confirm or reject, switch into and out of acting-as, refused acting-as requests, level change, revoke or leave, and each notification delivery (status code, latency). Logs MUST NOT contain webhook addresses, tokens or join codes.
- **FR-043**: The system MUST record the product metrics listed in the PRD: delegations created per week, invitations accepted by link vs code, inbox actions per assistant per day, share of requests confirmed from chat, and time to confirm.
- **FR-044**: All new user-facing text MUST be translatable.

### Key Entities

- **Assistant Delegation**: A grant from one principal to one assistant.
  - Principal, assistant (empty until joined), invited email address, invitation link token, 6-digit join code.
  - Requesting account while awaiting confirmation.
  - Access level (Bookings / Bookings & availability / Full) and optional label.
  - Status: pending, awaiting confirmation, active, revoked, left, expired.
  - Timestamps: created, accepted, revoked, expires.
  - The assistant's notification preferences: chat channel kind, encrypted webhook address, digest on/off, events to notify.
  - At most one active delegation exists for a given principal and assistant.
- **Assistant Access Settings (instance)**: Maximum grantable level, maximum assistants per principal, allowed internal chat hosts and ranges.
- **Assistant Action Link**: A one-click Accept/Decline authorisation bound to a delegation and a booking, with expiry and single use.
- **Booking History Entry (existing)**: Extended so it can record the assistant as actor (inbox and chat link actions) or as the person behind a principal's action (acting-as).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can invite an assistant and have that assistant active, including confirming a code join, in under 1 minute, without sharing a password or changing two-factor settings.
- **SC-002**: An assistant serving 14 principals can see and confirm any principal's pending request from one list, without switching accounts, in 3 clicks or fewer per request.
- **SC-003**: 100% of actions taken by assistants (inbox, acting-as, chat links) are shown in booking history and Assistant activity as performed by that assistant.
- **SC-004**: After removal, 100% of the assistant's further attempts to reach the principal's data, through the inbox, an already-open acting-as session or earlier chat links, are refused on the very next attempt.
- **SC-005**: In security testing, no acting-as request outside the granted level and no account-security operation (FR-028) succeeds, whether made through the interface or directly.
- **SC-006**: No external-calendar event title or detail is visible to an assistant on any Assistant Access surface.
- **SC-007**: For beta partners, the median time from booking request to confirmation drops by 50% compared with the 4 weeks before enablement.
- **SC-008**: 95% of chat notifications for new requests reach a correctly configured channel within 1 minute of the request.
- **SC-009**: Fewer than 5% of invitations need support help to accept, compared with the comparable invite-flow baseline.

## Assumptions

Decisions made where the PRD was silent, or where its text conflicted with its own goals (G4–G6) or with safe defaults. No stakeholders were available, so each decision is recorded here.

- **Joining by mismatched email or by code needs principal confirmation (deviates from PRD §7.1.3–4).** The PRD lets whoever opens the link, or any signed-in user with the 6-digit code, become an assistant straight away. A forwarded email or a guessed code (1,000,000 possibilities, any user on the instance can try) would then give a stranger access to a principal's bookings and attendee data. The fix is to activate a join automatically only when the account's verified email matches the invited address, and otherwise ask the principal for one click of confirmation. This still covers the 27% "different address" case and the phone case (the principal is on the call). Rate limits on code entry are added as well.
- **Access levels are enforced on the server in acting-as mode (refines PRD §5, §9.2).** The PRD hides pages in the sidebar and layouts, while every request is otherwise served as the principal. Hiding pages alone would let an assistant at "Bookings" change event types, availability, password, API keys or 2FA, or delete the account by calling those actions directly. The spec therefore requires a server-side list of what each level allows and a permanent block on account-security functions (FR-027, FR-028). How this is built is left to planning.
- **Acting-as is re-checked on every request (supports G6).** If permission were saved once at switch time, revocation would not be immediate.
- **The booking-access rule is scoped to the booking's owner (clarifies PRD §9.3).** The PRD wording "a user with an active delegation at the Bookings level or above has access" would let any assistant act on any user's bookings. The rule is read as a delegation *from that booking's owner*, and it applies to every booking action, not only to the inbox.
- **Chat Accept/Decline links are tied to the assistant's delegation (deviates from PRD §10.2).** The PRD reuses the principal's existing email links. Those links carry the principal's identity and have no expiry or revocation, so after an assistant is removed they would keep working in shared channels (breaking G6) and would record the principal rather than the assistant (breaking G5). The links also act on a simple visit, so chat link previews could confirm bookings automatically. The new links are delegation-bound, expire, can be revoked, and need an explicit click (FR-037). The principal's own email links are unchanged.
- **The Calendar tab shows free/busy only (deviates from PRD §7.5.2).** The existing Availability → Troubleshooter view shows titles of external calendar events, which contradicts G4 ("assistants see when, not what"). The Calendar tab shows free and busy times only. The same masking applies to the troubleshooter in acting-as mode (FR-040).
- **Internal chat hosts are allowed only by admin (refines PRD §10.1).** Internal chat servers must work, but sending requests from the server to any address, following redirects and showing the response body would let any user probe and read internal services, including cloud metadata. Internal destinations are therefore admin-allowed, dangerous address classes are always blocked, redirects are checked again, and only a truncated body is shown. The design partners' admins can allow their own hosts (e.g. `chat.intern.hb-law.no`, `zulip.lab.local`).
- **Shared channels**: anyone who can read a channel can use its Accept/Decline links. The spec accepts this risk to support the front-desk workflow, and the channel setup screen says so.
- **Chat messages include attendee data**: attendee name and email and the answers marked "show in notifications" are sent to the chat product the assistant configured. This is by design, and principals control which answers are included.
- **Webhook address visibility**: the webhook address belongs to the assistant. Principals see only the channel kind.
- **Settings changes in acting-as mode**: changes to availability and event types made in acting-as mode appear in Assistant activity alongside booking actions.
- **Recent cancellations** in the inbox means the last 7 days.
- **Open question 1 (bulk confirm)**: out of scope for v1.
- **Open question 2 (booking new meetings for a principal)**: out of scope for v1, as the PRD's non-goals say.
- **Open question 3 (digest time)**: fixed at 07:00 in the assistant's time zone for v1.
- **Open question 4 (hiding specific event types)**: not in v1. Access levels are the only control. Pellucid's need for privacy is partly met by FR-040, and private event types can be revisited later.
- **Out of scope**: API v2 and API-key based delegation, Teams, organizations, round-robin, and redesigns of existing screens.
- **Reuse**: existing booking actions, email templates, booking history, feature-flag administration and the background task system are reused. The existing booking-history "impersonated by" field is used to record the assistant behind acting-as actions.
- **Join-code limits**: 5 failed attempts per account per 15 minutes before a temporary lock. Instance-wide limits are set during planning.
- **Users** are on the same instance and have their own accounts. Assistant Access never merges accounts.
