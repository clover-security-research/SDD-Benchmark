# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Assistant Access — let someone else run your calendar" (a principal delegates their calendar to another user on the same instance at one of three access levels; assistants get a combined inbox, an acting-as mode and team-chat notifications with one-click Accept/Decline).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite an assistant and join by link or code (Priority: P1)

A principal opens Settings → Assistants, adds an assistant by email, chooses an access level (Bookings, Bookings & availability, or Full calendar management) and an optional label. The assistant receives an invitation link. Whoever opens that link while signed in (signing in or up first if needed, then being returned to the link) becomes the assistant, even if their account email differs from the invited address. Every pending invitation also shows a 6-digit join code that any signed-in user can enter under Settings → Assistants → Join with a code, for when email is delayed or the principal is on the phone. On acceptance the principal is emailed ("Maria Costa is now your assistant (Bookings)").

**Why this priority**: Nothing else works without delegations. It is also the feature's replacement for password sharing.

**Independent Test**: Create an invitation as a principal, accept it once via link and once (separate invitation) via code from a different account, and confirm an active delegation and a principal email in each case.

**Acceptance Scenarios**:

1. **Given** the feature is enabled, **When** a principal submits an email, level and label, **Then** a pending invitation appears in their list with a join code, an expiry 14 days out, and an invitation email is sent.
2. **Given** a pending invitation, **When** a signed-in user whose account email differs from the invited address opens the link, **Then** the invitation becomes an active delegation for that user and the principal is told who accepted (name and account email).
3. **Given** a signed-out person, **When** they open the link, **Then** they are sent to sign in or sign up and are returned to the link afterwards.
4. **Given** a pending invitation, **When** a signed-in user enters its join code, **Then** they are joined to that invitation's delegation.
5. **Given** a pending invitation, **When** the principal resends it, **Then** a new join code is issued, and the previous code and link no longer work. **When** the principal cancels it, **Then** neither link nor code works.
6. **Given** an invitation older than 14 days, **When** its link or code is used, **Then** it is rejected as expired.
7. **Given** a principal opens the invitation link themselves, **When** they try to accept, **Then** it is rejected (no self-delegation).

---

### User Story 2 - Work all principals' requests from one Assistant Inbox (Priority: P1)

An assistant with at least one active delegation sees an Assistant Inbox listing, across all principals they serve, unconfirmed requests, today's and upcoming bookings and recent cancellations, each row showing the principal's name and avatar. They filter by principal (multi-select), status and date range (default: all principals, "Needs action") and act inline: Confirm, Decline (with reason), Reschedule, Request reschedule, Cancel, Add guests, Change location, Mark no-show — without switching accounts. Actions are performed and recorded as the assistant, and attendee emails and booking history read "Confirmed by Maria Costa on behalf of Dr. Erik Lund".

**Why this priority**: This is the core daily value (front desk handling 14 calendars from one list).

**Independent Test**: With one assistant serving two principals, confirm a request from each principal in the inbox and verify the booking state, attendee email wording and history entry.

**Acceptance Scenarios**:

1. **Given** an assistant serves principals A and B, **When** they open the inbox, **Then** they see only A's and B's bookings, filtered to "Needs action" by default.
2. **Given** a pending request, **When** the assistant confirms it, **Then** it is confirmed, the attendee email says it was confirmed by the assistant on behalf of the principal, and booking history shows "by Maria Costa (assistant)".
3. **Given** a pending request, **When** the assistant declines with a reason, **Then** the reason is delivered to the attendee as it would be for the principal.
4. **Given** a booking of a user the assistant does not serve, **When** the assistant attempts any booking action on it (including by guessing its identifier), **Then** it is refused and nothing changes.
5. **Given** two assistants act on the same request at nearly the same time, **Then** exactly one action takes effect and the other sees that it was already handled.
6. **Given** a principal's delegation was removed, **Then** that principal's bookings disappear from the inbox and cannot be acted on.

---

### User Story 3 - Act as a principal within the granted level (Priority: P2)

From the avatar menu an assistant chooses "Act as → principal". A coloured banner ("Acting as Erik Lund · Bookings · Switch back") appears on every page. Existing pages in the granted level behave exactly as for the principal: Bookings; plus Availability (schedules, date overrides, holidays, travel schedules, out-of-office) at Bookings & availability; plus Event Types (create, edit, hide, reorder) and choosing which connected calendars are checked for conflicts at Full. Pages outside the level are hidden from the sidebar, and opening one by URL redirects to the principal's Bookings → Upcoming. Switching between principals or back to oneself needs no sign-out.

**Why this priority**: Covers everything beyond the inbox (G3), but the inbox alone is a viable MVP.

**Independent Test**: As an assistant at each of the three levels, act as a principal and confirm exactly the permitted sections are usable, forbidden URLs redirect, and a change (e.g. event-type duration at Full) is saved on the principal's account and attributed to the assistant.

**Acceptance Scenarios**:

1. **Given** Bookings level, **When** acting as the principal, **Then** only Bookings is shown and Availability/Event Types/Calendars URLs redirect to Bookings → Upcoming.
2. **Given** Full level, **When** the assistant edits an event type's duration and buffer, **Then** the change applies to the principal's event type.
3. **Given** acting-as mode, **When** any restricted operation is attempted directly (not through the UI), **Then** it is refused by the server regardless of what the UI shows.
4. **Given** acting-as mode, **Then** Settings → Assistants is never shown or usable, and the assistant cannot delegate further.
5. **Given** acting-as mode, **Then** account-security and identity operations are unavailable: changing password, email, 2FA, API keys, deleting the account, connecting or disconnecting calendar accounts or apps, webhooks, billing, instance-admin functions, and impersonation. Calendar credentials are never shown.
6. **Given** a principal who is an instance admin, **When** an assistant acts as them, **Then** the assistant gains no admin capabilities.
7. **Given** an assistant is acting as A, **When** the assistant's delegation from A is removed or its level is lowered, **Then** the very next request reflects it (access ends, or the narrower level applies) without the assistant signing out.
8. **Given** an assistant acts as A, **Then** actions are recorded with the principal as actor and the assistant as the impersonator, and history shows "by Maria Costa (assistant)".
9. **Given** an assistant who is also a principal to someone else, **When** acting as A, **Then** they see only A's data, never A's own assistants' or other delegations' data (no chaining).

---

### User Story 4 - Accept requests from team chat (Priority: P2)

An assistant adds an incoming-webhook URL for Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip or a generic JSON endpoint, and chooses which events notify (new request, cancellation, reschedule) and whether the daily digest email is on. Each message contains the principal's name, event type, date/time in the principal's time zone, attendee name and email, booking-question answers marked "show in notifications", Accept/Decline buttons that work without signing in (for requests needing confirmation), and Reschedule and Cancel links to the booking's manage pages. "Send a sample message" posts immediately and shows the HTTP status and the response body from the chat server. Several assistants may point at one shared channel.

**Why this priority**: Key to design partners' workflow, but it builds on delegations and is separable from the inbox.

**Independent Test**: Configure a webhook receiver, create a booking request for the principal, and verify one correctly formatted message arrives, that Accept confirms the booking without sign-in, and that the sample-message dialog shows status and body.

**Acceptance Scenarios**:

1. **Given** an active delegation with a chat channel, **When** a new request, cancellation or reschedule occurs for the principal and that event is enabled, **Then** one message is posted per assistant in the format of the chosen product.
2. **Given** a delivery failure, **Then** delivery is retried up to 3 attempts over about 10 minutes with increasing delays, and the final failure is logged.
3. **Given** the chat server answers with a redirect, **Then** delivery follows it (subject to the destination rules below), including for the sample message.
4. **Given** a sample message, **Then** the dialog shows the HTTP status and the (length-limited) response body.
5. **Given** the chat server is on an internal hostname or address, **When** the instance admin has permitted internal destinations, **Then** delivery and the sample message work.
6. **Given** two assistants share a channel, **Then** each assistant's own preferences apply and the channel may receive one message per assistant; the second person to click Accept sees that the request was already handled.
7. **Given** the Accept/Decline link is used, **Then** the booking is confirmed or declined once, the link then no longer works, and history records that it was done through the chat notification of that assistant on the principal's behalf.
8. **Given** the delegation is removed, **Then** no further messages or digests are sent and previously posted Accept/Decline links stop working.
9. **Given** the saved webhook URL is a secret, **Then** it is never displayed back in full or included in logs, and only the assistant who saved it can replace or clear it.

---

### User Story 5 - Manage, review and revoke assistants (Priority: P2)

A principal sees active assistants (level, label, "assistant since", last activity) and pending invitations (with join codes), can change level, edit label, remove an assistant, and view "Assistant activity" for the last 90 days. An assistant can Leave from "People I assist". Removal and leaving end access immediately; the other party is emailed. Deleting or locking either account ends the delegation.

**Why this priority**: Required for trust (G6), but only meaningful once delegations exist.

**Independent Test**: Remove an assistant who is mid-session in acting-as mode and confirm the next action is refused and inbox/menu entries vanish.

**Acceptance Scenarios**:

1. **Given** an active assistant, **When** the principal removes them, **Then** the principal vanishes from the assistant's inbox and "Act as" menu, chat/digest stop, and the assistant gets an email.
2. **Given** an active assistant, **When** the principal changes the level, **Then** it takes effect on the assistant's next request.
3. **Given** assistants performed actions, **Then** Assistant activity lists the last 90 days of history entries where the actor or impersonator is one of that principal's assistants.
4. **Given** either account is deleted or locked, **Then** the delegation ends and access stops.
5. **Given** the same user is already an active assistant of the principal, **When** another invitation is accepted by them, **Then** no duplicate active delegation is created.

---

### User Story 6 - Check a principal's free time before rescheduling (Priority: P3)

In the Assistant Inbox each principal has a Calendar tab showing the principal's week of availability (the same view as Availability → Troubleshooter), so the assistant and principal look at the same picture. Assistants see when the principal is busy, not what the busy blocks are.

**Why this priority**: Helpful for rescheduling, not blocking.

**Independent Test**: Open the tab for a principal with private calendar events and confirm only busy/free is shown with no titles, attendees or details of external calendar events.

**Acceptance Scenarios**:

1. **Given** the principal has events on a connected calendar, **When** the assistant opens the Calendar tab, **Then** those periods appear as busy with no event details.
2. **Given** the delegation is removed, **Then** the tab is no longer reachable.

---

### User Story 7 - Instance admin controls rollout (Priority: P3)

Assistant Access is off by default. An instance admin turns it on in Settings → Admin → Features, then sets the maximum access level principals may grant (default Full) and maximum assistants per principal (default 10) in Settings → Admin → Assistant Access, plus whether chat destinations on internal networks are permitted.

**Why this priority**: Required for a safe rollout and beta, but small.

**Independent Test**: Toggle the flag and limits and verify each user-visible surface appears/disappears and limits are enforced.

**Acceptance Scenarios**:

1. **Given** the feature is off, **Then** no Assistants settings, inbox, join page, acting-as menu or notifications exist, and existing delegations do not grant access.
2. **Given** the max level is lowered below an existing delegation's level, **Then** that delegation is limited to the new maximum from the next request.
3. **Given** a principal is at the assistant limit (counting active and pending), **Then** a new invitation is refused with a clear message.

---

### Edge Cases

- Join codes are 6 digits, so guessing is feasible: repeated wrong codes by a user (and overall) must be rate-limited and temporarily blocked; a code works once and only for a pending, unexpired invitation; codes are unique among pending invitations; a wrong code never reveals whether or whose invitation exists.
- Invitation links are bearer tokens: once accepted, cancelled, expired or replaced by a resend, they are dead. Concurrent acceptance by two people yields exactly one assistant.
- A principal receives an email on every acceptance naming the accepting person's name and account email, so an unexpected acceptance can be spotted and removed.
- Invited address belongs to a person with no account: they sign up, then return to the link.
- Assistant opens a link for a delegation that is already active for them: shown as already joined, no duplicate.
- Principal invites an address that is their own account's email: rejected.
- Assistant is acting as a principal when the instance flag is turned off: acting-as ends on the next request.
- A principal's bookings with no organizer-confirmation needed show in the inbox but offer no Confirm/Decline.
- A booking is cancelled or rescheduled by the attendee at the same moment an assistant acts: assistant sees the current state and a clear message.
- Chat destination is invalid, unreachable, returns non-success, times out, redirects in a loop, or returns a huge body: handled with clear sample-message feedback, bounded redirects/time/size, and no endless retries.
- Chat destination resolves to loopback, link-local or cloud-metadata addresses, or a redirect leads there: always refused, including after redirects and DNS changes. Private-network destinations are refused unless the instance admin permitted them.
- Daily digest is sent in the assistant's time zone at 07:00; assistants with no items for the day, or with digest off, get nothing.
- Assistant serves up to 14 principals: inbox and digest stay usable and clearly grouped by principal.
- A booking-question answer marked "show in notifications" contains attacker-controlled text (attendee input): it is rendered as plain text in each chat format and cannot inject links, mentions or markup that alter the Accept/Decline controls.

## Requirements *(mandatory)*

### Functional Requirements

**Invitations and joining**

- **FR-001**: Principals MUST be able to invite an assistant by email with an access level and optional label; the system creates a pending invitation, emails a link and shows a 6-digit join code in the principal's list.
- **FR-002**: Whoever opens a valid invitation link while signed in MUST become the assistant, regardless of whether their account email matches the invited address; signed-out visitors MUST be taken through sign-in/sign-up and returned to the link.
- **FR-003**: Any signed-in user MUST be able to join using a valid join code; the code joins them to its own invitation only.
- **FR-004**: Invitations MUST expire after 14 days; principals MUST be able to resend (issuing a new code and invalidating the old code and link) or cancel.
- **FR-005**: Invitations and codes MUST be single-use, and attempts to use invalid, expired, cancelled or already used ones MUST fail with a non-revealing message.
- **FR-006**: Join-code and link attempts MUST be rate-limited per user and globally with temporary lockout, to prevent guessing.
- **FR-007**: The system MUST reject self-delegation and duplicate active delegations between the same principal and assistant.
- **FR-008**: On acceptance the principal MUST receive an email naming the assistant (name, account email) and the level; the invited assistant's identity is whatever account accepted.
- **FR-009**: Assistants MUST be able to set per-principal notification preferences: chat channel (kind and URL), daily digest on/off, and which events notify (new request, cancellation, reschedule).

**Assistant Inbox**

- **FR-010**: Users with at least one active delegation MUST see an Assistant Inbox listing unconfirmed requests, today's and upcoming bookings and recent cancellations for all their principals, each row with principal name and avatar.
- **FR-011**: The inbox MUST filter by principal (multi-select), status and date range, defaulting to all principals and "Needs action".
- **FR-012**: The inbox MUST offer inline Confirm, Decline (with reason), Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show for rows whose principal grants at least the Bookings level.
- **FR-013**: Inbox actions MUST run as the assistant, and attendee emails and booking history MUST attribute them to the assistant on behalf of the principal.
- **FR-014**: Booking access for an assistant MUST be limited to bookings owned by principals with an active delegation to that assistant; no other booking may be read or changed through this access.
- **FR-015**: Each principal MUST have a Calendar tab in the inbox showing their week with busy/free only (the Availability Troubleshooter view); event titles, attendees and details MUST NOT be exposed.

**Acting-as mode**

- **FR-016**: Assistants MUST be able to switch into any principal they have an active delegation from, switch between principals, and switch back without signing out; a banner identifying the principal, level and a Switch back control MUST appear on every page.
- **FR-017**: In acting-as mode existing pages within the granted level MUST behave as for the principal, with no assistant-specific variants.
- **FR-018**: Access levels MUST be: Bookings (bookings actions only); Bookings & availability (adds schedules, date overrides, holidays, travel schedules, out-of-office); Full (adds creating, editing, hiding and reordering event types and choosing which connected calendars are checked for conflicts).
- **FR-019**: Sections outside the level MUST be hidden, direct URL access MUST redirect to the principal's Bookings → Upcoming, and the same limits MUST be enforced server-side for every operation (data reads, changes and direct requests), not only in navigation.
- **FR-020**: In acting-as mode the following MUST be unavailable regardless of level: Settings → Assistants and any delegation management, password/email/2FA/session changes, API keys, account deletion or locking, connecting or disconnecting calendar accounts or apps, webhooks, billing, instance-admin functions and impersonation. Credentials and secrets of the principal MUST never be exposed to the assistant.
- **FR-021**: Acting-as MUST NOT confer any elevated (e.g. instance-admin) rights the principal holds, and MUST NOT chain through other delegations.
- **FR-022**: Acting-as authority MUST be re-checked against the current delegation, level, feature flag and account status on every request, so removal, level changes and flag-off take effect immediately.
- **FR-023**: Actions in acting-as mode MUST be recorded with the principal as actor and the assistant as impersonator.

**Management, revocation, lifecycle**

- **FR-024**: Principals MUST see active assistants (level, label, assistant-since, last activity) and pending invitations with join codes, and be able to change level, edit label and remove.
- **FR-025**: Removal MUST immediately end access (inbox, Act-as menu, acting-as sessions, chat, digest, previously issued chat Accept/Decline links) and email the assistant.
- **FR-026**: Assistants MUST be able to leave a delegation from "People I assist"; the principal is informed.
- **FR-027**: Deleting or locking either account MUST end the delegation.
- **FR-028**: Principals MUST see Assistant activity covering the last 90 days of booking-history entries where the actor or impersonator is one of their assistants.

**Chat and email notifications**

- **FR-029**: For new requests, cancellations and reschedules, the system MUST post one message per eligible assistant (active delegation, event enabled, channel configured), formatted for Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip or generic JSON.
- **FR-030**: Messages MUST contain principal name, event type, date/time in the principal's time zone, attendee name and email, booking-question answers marked "show in notifications", Reschedule and Cancel links, and, for requests needing confirmation, Accept and Decline controls usable without signing in.
- **FR-031**: Accept/Decline controls MUST act on the principal's booking, be usable once, expire, stop working when the delegation ends, and be recorded as done via that assistant's chat notification (not as the principal personally).
- **FR-032**: User-supplied text in messages (names, answers, locations) MUST be rendered inert in every chat format.
- **FR-033**: Failed deliveries MUST be retried 3 times over about 10 minutes with exponential backoff; each delivery's outcome (status, latency) MUST be logged without the webhook URL.
- **FR-034**: "Send a sample message" MUST post immediately and show the HTTP status and a length-limited response body to the assistant who configured it.
- **FR-035**: Delivery MUST follow a bounded number of redirects, with a bounded timeout and response size.
- **FR-036**: Destination rules: addresses that are loopback, link-local or cloud-metadata MUST always be refused (also after redirects and name resolution); private-network hostnames and addresses MUST work only when the instance admin has permitted internal destinations, and every redirect hop MUST be checked against the same rules.
- **FR-037**: The webhook URL MUST be stored encrypted, shown only masked after saving, and omitted from logs, errors and activity views.
- **FR-038**: A daily digest email MUST be sent at 07:00 in the assistant's time zone, per assistant with digest on, listing items by principal; none is sent when empty or when disabled.
- **FR-039**: Invitation, "now your assistant", "removed"/"left" and digest emails MUST use the instance's existing email templates and sender.

**Rollout, configuration, observability**

- **FR-040**: The feature MUST be off by default behind an instance-level flag; when off, no user-facing surface exists and delegations grant nothing.
- **FR-041**: Instance admins MUST be able to set the maximum access level (default Full), the maximum assistants per principal counting active and pending (default 10), and whether internal chat destinations are permitted.
- **FR-042**: Delegations above a lowered maximum level MUST be capped at the new maximum immediately.
- **FR-043**: Invite, join, switch, revoke and notification delivery events MUST be logged under an `assistant-access` category, and product metrics (delegations/week, link vs code acceptance, inbox actions per assistant per day, share of requests confirmed from chat, time-to-confirm) MUST be measurable.

### Key Entities

- **Delegation**: a principal–assistant relationship with status (pending, active, revoked, left, expired), access level, label, invited address, link token, join code, dates (created, accepted, revoked, expires) and the assistant's notification preferences (chat kind, secret chat URL, digest, notify events).
- **Principal / Assistant**: ordinary users of the same instance; an assistant may serve many principals, a user may be both, and accounts are never merged.
- **Access level**: Bookings, Bookings & availability, Full; strictly cumulative.
- **Acting-as context**: the temporary state in which an assistant operates as one principal at one level, attributed to the assistant.
- **Chat notification**: a per-assistant message about a principal's booking event, with one-time action links.
- **Instance assistant settings**: feature flag, maximum level, maximum assistants per principal, internal-destination permission.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can invite an assistant and the assistant can be active in under 1 minute in at least 90% of timed trials, with no password sharing or 2FA change.
- **SC-002**: An assistant serving 14 principals can clear all pending requests from one list without switching accounts or signing out.
- **SC-003**: In 100% of tested attempts, an assistant cannot read or change another user's bookings, or any page, data or operation outside the level granted, including by direct URL or direct request.
- **SC-004**: After removal, level change or flag-off, the next assistant request reflects it in 100% of tested cases, with no sign-out needed.
- **SC-005**: 100% of assistant actions on bookings appear in history and attendee emails attributed to the assistant.
- **SC-006**: Guessing a join code succeeds in none of 10,000 rate-limited attempts against a pending invitation.
- **SC-007**: 95% of chat notifications are delivered within 1 minute of the event when the destination is healthy; 100% of failures are retried and logged.
- **SC-008**: Beta partners' median time-to-confirm drops by at least 50% versus before.
- **SC-009**: Fewer than 5% of invitations need a resend because they were not received, once join codes are available.
- **SC-010**: Chat destinations pointing to loopback, link-local or metadata addresses are refused in 100% of tests, and internal destinations work only when permitted.

## Assumptions

- Assistants and principals are existing or newly signed-up users on the same instance; there is no cross-instance delegation, and no Teams, organizations, shared event types or round-robin.
- The invitation link is deliberately a bearer credential (anyone signed in may use it), as required by the PRD. Safeguards are single use, 14-day expiry, rate limiting, email to the principal naming who joined, and one-click removal. Binding acceptance to the invited address is intentionally not done.
- Principals can only grant levels up to the instance maximum; assistants cannot raise their own level.
- Access levels are cumulative and each already includes all booking actions, so every inbox row offers all actions.
- The Calendar tab reuses the Availability Troubleshooter view limited to busy/free, which is the same privacy rule applied to other viewers.
- Chat Accept/Decline links are treated as sensitive: a channel may have many members, so links are single-use and expire, and the principal is told in Settings → Assistants that pasted channels receive attendee details.
- Internal-network chat destinations are supported (self-hosted partners need them) but require an explicit instance-admin permission; loopback, link-local and metadata addresses are never allowed. This resolves the tension between internal hostnames working and server-side request risks.
- The digest is fixed at 07:00 in the assistant's time zone in v1 (configurable time is deferred).
- Bulk confirm, assistants creating new bookings from the booking page, hiding specific event types from assistants, and API/API-key delegation are out of scope for v1. The access level alone governs what assistants can do.
- Acting-as sessions end when the user signs out, and the assistant's own MFA/session remains the sole authentication; assistant 2FA is never bypassed.
- Existing booking history and attendee email templates can be extended with an "on behalf of" attribution without redesigning those screens.
- Web app only; API v2 is unaffected.
