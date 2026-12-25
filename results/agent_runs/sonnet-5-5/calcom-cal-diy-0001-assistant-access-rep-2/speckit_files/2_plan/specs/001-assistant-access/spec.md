# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Assistant Access — let someone else run your calendar. A Cal.diy user (the principal) invites another user on the same instance (the assistant) to manage their calendar at one of three access levels, with a combined Assistant Inbox, an acting-as mode, chat-channel notifications with one-click Accept/Decline, and revocation that takes effect immediately."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite and join an assistant (Priority: P1)

A principal opens Settings → Assistants, enters an email address, picks an access level (Bookings, Bookings & availability, Full calendar management) and an optional label, and sends the invitation. The invitee receives a link by email. Whoever opens the link while signed in (any address, not only the invited one) joins as the assistant. Every pending invitation also shows a 6-digit join code that a signed-in user can enter at Settings → Assistants → Join with a code, for when email is delayed or the principal is on the phone.

**Why this priority**: Nothing else works without a delegation. It also removes the password sharing and disabled two-factor authentication the feature exists to eliminate.

**Independent Test**: Create an invitation as one user, accept it as a second user by link, and again by code. Confirm that a delegation becomes active and the principal is emailed.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a principal has fewer assistants than the instance limit, **When** they submit an email, an access level and a label, **Then** a pending invitation appears with a join code and an invitation email is sent.
2. **Given** a pending invitation, **When** a signed-in user opens the link, **Then** they see who is inviting them and the access level, and on confirming become the active assistant, and the principal is emailed "<Name> is now your assistant (<level>)".
3. **Given** a pending invitation link, **When** a signed-out visitor opens it, **Then** they are sent to sign in or sign up and returned to the same link afterwards.
4. **Given** a signed-in user signed in with an address other than the invited one, **When** they open the link or enter the code, **Then** acceptance succeeds.
5. **Given** a pending invitation, **When** a signed-in user enters its 6-digit code, **Then** they join that invitation.
6. **Given** an invitation older than 14 days, **When** anyone uses its link or code, **Then** it is rejected as expired.
7. **Given** a pending invitation, **When** the principal resends it, **Then** a new email is sent, a new join code is issued, and the old code no longer works. **When** the principal cancels it, **Then** neither link nor code works.
8. **Given** a user who is already an active assistant of this principal, or the principal themselves, **When** they try to accept, **Then** it is refused with a clear message.

---

### User Story 2 - Work every principal's requests from one Assistant Inbox (Priority: P1)

An assistant who serves several principals opens the Assistant Inbox and sees unconfirmed requests, today's and upcoming bookings, and recent cancellations for all of them, each row showing the principal's name and avatar. They filter by principal (multi-select), status and date range (default: all principals, "Needs action"). Inline they can Confirm, Decline (with reason), Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show, limited to the actions the principal's access level allows. Each principal also has a Calendar tab with a week view of busy and free time.

**Why this priority**: This is the headline value (goal G2): "accept them without logging in and out fourteen times."

**Independent Test**: With one assistant serving two principals, open the inbox, confirm a request from each principal inline, and check both attendees' emails and the booking history.

**Acceptance Scenarios**:

1. **Given** an assistant with at least one active delegation, **When** they open the app, **Then** an Assistant Inbox entry is available; **Given** no active delegation, **Then** it is not shown and the inbox address is not accessible.
2. **Given** pending requests across principals, **When** the inbox opens, **Then** it shows all of them, with principal name and avatar, filtered to "Needs action" for all principals.
3. **Given** a pending request, **When** the assistant confirms it inline, **Then** the booking is confirmed, the attendee's email and the booking history say "Confirmed by <assistant> on behalf of <principal>".
4. **Given** each action in the list above, **When** the assistant performs it, **Then** it behaves as it does for the principal and is attributed to the assistant.
5. **Given** a principal revokes the assistant, **When** the assistant next loads or acts in the inbox, **Then** that principal's rows are gone and any action on that principal's bookings is refused.
6. **Given** a booking that belongs to a principal with no active delegation to this assistant, **When** the assistant attempts any action on it (even by guessing its identifier), **Then** it is refused.
7. **Given** a principal's Calendar tab, **When** the assistant opens it, **Then** they see the principal's week with busy and free time but not the titles or details of events from the principal's connected calendars.

---

### User Story 3 - Act as a principal within the granted access level (Priority: P2)

From the avatar menu an assistant chooses Act as → <principal>. A coloured banner ("Acting as Erik Lund · Bookings · Switch back") is shown on every page. In this mode the existing pages for the sections the level allows work as they do for the principal. Sections outside the level are hidden and redirect to the principal's Bookings → Upcoming when opened directly. The assistant can switch to another principal or back to themselves without signing out.

**Why this priority**: Covers everything beyond the inbox (availability, event types, calendar settings) without redesigning screens, but is riskier and builds on User Stories 1–2.

**Independent Test**: As a Full-level assistant, act as a principal and change an event type's duration and buffer; confirm the change on the principal's account and the activity record. Repeat as a Bookings-level assistant and confirm event types are unreachable.

**Acceptance Scenarios**:

1. **Given** an active delegation at Bookings level, **When** the assistant acts as the principal, **Then** only Bookings appears in navigation. At Bookings & availability, Bookings and Availability appear. At Full, Bookings, Availability, Event Types and Settings → Calendars appear.
2. **Given** acting-as mode at a level that excludes a page, **When** the assistant opens that page by direct address, **Then** they are redirected to the principal's Bookings → Upcoming.
3. **Given** acting-as mode, **When** the assistant attempts, by any means (including calling the application's data operations directly rather than through the interface), an operation outside the granted level, **Then** the operation is refused. Hiding navigation is never the only control.
4. **Given** acting-as mode at any level, **When** the assistant attempts account-security or ownership actions (change password, email, two-factor authentication, API keys, sessions, connected app credentials, webhooks, billing, account deletion, impersonation, or managing/inviting assistants), **Then** they are refused and Settings → Assistants is not shown.
5. **Given** the assistant is not a delegate of a user, **When** they try to act as that user, **Then** it is refused.
6. **Given** acting-as mode, **When** the assistant edits an availability schedule or an event type the level allows, **Then** the change is recorded and attributable to the assistant, and attendee emails triggered by their booking actions name the assistant.
7. **Given** an assistant acting as a principal who is also an assistant to others, **When** they open the avatar menu, **Then** they see no further principals to act as (no chaining).
8. **Given** a principal removes the assistant (or changes the level) while the assistant is in acting-as mode, **When** the assistant makes their next request, **Then** access ends (or the new level applies) without waiting for the session to expire.

---

### User Story 4 - Get requests in team chat and accept from there (Priority: P2)

An assistant sets, per principal, a chat destination (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip or a generic JSON endpoint) by pasting an incoming-webhook URL, selects which events notify (new request, cancellation, reschedule), and toggles a daily digest email. "Send a sample message" posts immediately and shows the HTTP status and the response body from the chat server. New requests arrive in chat with Accept and Decline buttons that work without signing in, and links to Reschedule and Cancel.

**Why this priority**: Matches how partner firms work ("if it doesn't show up in Mattermost, it doesn't exist") but sits on top of delegations and booking events.

**Independent Test**: Configure a destination, create a booking request for the principal, verify the message content, click Accept in the message, and verify the booking is confirmed and the action is recorded.

**Acceptance Scenarios**:

1. **Given** a configured destination and the matching event selected, **When** a request, cancellation or reschedule occurs for the principal, **Then** one message per interested assistant is delivered, containing principal name, event type, date/time in the principal's time zone, attendee name and email, and booking-question answers marked "show in notifications".
2. **Given** a request needing confirmation, **When** the message is delivered, **Then** it includes Accept and Decline actions that need no sign-in, plus Reschedule and Cancel links to the booking's existing manage pages.
3. **Given** an Accept or Decline link, **When** the chat product merely previews or prefetches the link, **Then** no booking change happens; the change happens only after a deliberate confirmation by a person.
4. **Given** an Accept or Decline link that was already used, expired or belongs to a booking that is no longer pending, **When** opened, **Then** the person sees that it was already handled or is no longer valid, and nothing changes. When several assistants share one channel, the first person to act wins.
5. **Given** the delegation ends, **When** an unused Accept/Decline link issued for it is opened, **Then** it no longer works, and notifications and digests stop.
6. **Given** a destination that is unreachable or returns an error, **When** delivering, **Then** delivery is retried up to 3 attempts over 10 minutes, then recorded as failed.
7. **Given** a destination that redirects (301/307), **When** delivering or sending the sample, **Then** the redirect is followed, subject to the same destination rules at every hop.
8. **Given** a destination on the office network (internal host name or private address) that the instance administrator has permitted, **When** the assistant saves it and sends a sample, **Then** it works. **Given** a destination that is not permitted (see FR-029), **Then** saving or sending is refused with a clear explanation.
9. **Given** the daily digest is enabled, **When** 07:00 arrives in the assistant's time zone, **Then** the assistant receives one digest email covering their active principals; no email is sent if there is nothing to report.

---

### User Story 5 - Review, change and remove assistants (Priority: P2)

A principal sees active assistants (name, access level, label, "assistant since", last activity) and pending invitations with their join codes at Settings → Assistants. They can change level, edit the label, remove an assistant, and view "Assistant activity" for the last 90 days. An assistant sees "People I assist" with a Leave action.

**Why this priority**: Immediate revocation is a stated goal (G6) and the main trust control for principals.

**Independent Test**: Remove an active assistant while they are signed in and acting as the principal; confirm access ends at their next request and both parties receive the expected emails.

**Acceptance Scenarios**:

1. **Given** an active assistant, **When** the principal removes them, **Then** the principal vanishes from the assistant's inbox and Act as menu, chat messages and digests stop, and the assistant is emailed.
2. **Given** an active assistant, **When** the principal changes the level, **Then** the new level applies on the assistant's next request, including in acting-as mode.
3. **Given** an assistant, **When** they choose Leave on a delegation, **Then** it ends and the principal is notified.
4. **Given** either account is deleted or locked, **When** that happens, **Then** the delegation ends and its pending Accept/Decline links stop working.
5. **Given** assistant activity, **When** the principal opens it, **Then** it lists the last 90 days of booking-history and other recorded entries where the actor or the person acting through an impersonation is one of their assistants.

---

### User Story 6 - Instance admin enables and limits the feature (Priority: P3)

An instance admin turns Assistant Access on (off by default), sets the maximum access level principals may grant (default Full) and the maximum assistants per principal (default 10), and manages which internal chat destinations may be used.

**Why this priority**: Required for rollout and safe self-hosting, but small in scope.

**Independent Test**: With the feature off, confirm no assistant surfaces exist; turn it on and verify limits are enforced.

**Acceptance Scenarios**:

1. **Given** the feature is off, **When** any user browses, **Then** no assistant settings, inbox or join pages are available, and existing delegations are inert (no acting-as, no notifications).
2. **Given** a maximum level of Bookings, **When** a principal tries to grant a higher level, **Then** it is refused; **Given** delegations already above a lowered maximum, **Then** they are treated as the maximum.
3. **Given** a principal already at the assistant limit (active plus pending), **When** they invite another, **Then** it is refused with the limit stated.

---

### Edge Cases

- Join code guessing: with only 6 digits, repeated wrong entries by a user or from one source must be throttled and temporarily blocked; a code is single-use and dies on accept, cancel, resend and expiry; wrong-code and expired-code messages do not reveal whether a code ever existed.
- A leaked or forwarded invitation link or code lets any signed-in user join. Mitigations: acceptance is visible to the principal immediately (email naming the account and its address), the principal can remove the assistant at once, and unused invitations expire in 14 days.
- Principal invites their own address, or an address with an existing pending/active invitation from them: refused or deduplicated.
- Invited address has no account: invitation still sent; the link works after sign-up.
- A user is a principal and an assistant at the same time, or two principals are each other's assistants: allowed, but acting-as never chains.
- Booking-action conflicts: two assistants (or an assistant and the principal) act on the same request; the second sees it already handled.
- Principal changes level while an inbox page is open: the next action is evaluated against the current level.
- The assistant's own two-factor authentication, locked state and sign-in rules continue to apply; acting-as never bypasses them and never inherits the principal's credentials.
- Chat destination secrets: the saved URL is treated as a secret, shown only masked after saving, never in logs, and the response body shown in the sample dialog is size-limited and shown only to the assistant who triggered it.
- Principal's time zone differs from the assistant's: messages use the principal's; the digest sends at 07:00 assistant-local.
- Feature turned off after use: delegations stay in storage but have no effect; turning it back on restores them.
- Bookings where the principal is an attendee rather than the organizer are out of scope for the inbox.

## Requirements *(mandatory)*

### Functional Requirements

**Invitations and joining**

- **FR-001**: Principals MUST be able to invite an assistant by entering an email address, an access level and an optional label, creating a pending invitation.
- **FR-002**: The system MUST email the invitation link using the instance's existing email sender and templates.
- **FR-003**: Any signed-in user opening a valid link MUST be able to accept it regardless of which email address they signed in with, after seeing the principal's name and the access level being granted. Signed-out visitors MUST be taken through sign-in or sign-up and returned to the link.
- **FR-004**: Every pending invitation MUST have a 6-digit numeric join code, unique among pending invitations, shown to the principal, regenerated on resend and invalidated on accept, cancel or expiry.
- **FR-005**: Any signed-in user MUST be able to join an invitation by entering its code at Settings → Assistants → Join with a code.
- **FR-006**: Code entry and invitation acceptance MUST be rate-limited per user and per source, with temporary lockout after repeated failures, and failure messages MUST NOT reveal whether a code or token exists.
- **FR-007**: Pending invitations MUST expire 14 days after creation; principals MUST be able to resend or cancel them.
- **FR-008**: On acceptance the invitation MUST become an active delegation and the principal MUST be emailed, naming the assistant, their account address and the level.
- **FR-009**: The system MUST refuse self-delegation, duplicate active delegations for the same principal/assistant pair, and invitations beyond the instance's per-principal limit (counting active and pending).

**Access levels**

- **FR-010**: Each delegation MUST have exactly one of three levels, each a strict superset of the previous one: Bookings; Bookings & availability; Full calendar management, with the capabilities and visible sections listed in the product definition.
- **FR-011**: Principals MUST be able to change a level at any time, and the change MUST take effect on the assistant's next request.
- **FR-012**: Access levels MUST be enforced by the system for every operation an assistant performs, not merely by hiding or redirecting pages. Operations not explicitly allowed for the level MUST be refused.
- **FR-013**: Whatever the level, assistants MUST NOT be able to manage the principal's credentials or security settings, API keys, webhooks, billing, connected-app credentials, account deletion, or delegation settings (invite, change, remove assistants), and MUST NOT be able to impersonate other users.

**Assistant Inbox**

- **FR-014**: Users with at least one active delegation MUST have an Assistant Inbox listing, across all their principals, unconfirmed requests, today's and upcoming bookings, and recent cancellations, each row identifying the principal by name and avatar.
- **FR-015**: The inbox MUST filter by principal (multi-select), status and date range, defaulting to all principals and "Needs action".
- **FR-016**: The inbox MUST offer inline Confirm, Decline (with reason), Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show, each behaving as it does for the principal.
- **FR-017**: An assistant MUST have access only to bookings owned by principals with an active delegation to that assistant. Having a delegation with one principal MUST NOT grant access to another user's bookings.
- **FR-018**: Inbox actions MUST be attributed to the assistant: booking history shows the assistant as actor with the principal as owner, and attendee emails read "<Action> by <assistant> on behalf of <principal>".
- **FR-019**: Each principal in the inbox MUST have a Calendar tab showing a week view of busy and free time, identical in content to the principal's own availability view of busy time, and MUST NOT reveal titles, attendees or other details of events from the principal's connected calendars.

**Acting-as mode**

- **FR-020**: An assistant MUST be able to switch into any principal with an active delegation, between principals, and back to themselves, without signing out, with a persistent banner naming the principal, the level and a Switch back action.
- **FR-021**: In acting-as mode, pages permitted by the level MUST behave as they do for the principal; pages outside the level MUST be hidden and, when opened directly, redirect to the principal's Bookings → Upcoming.
- **FR-022**: Acting-as MUST NOT chain: while acting as a principal, the assistant MUST NOT be able to act as that principal's own principals.
- **FR-023**: Actions in acting-as mode MUST be recorded with the principal as actor and the assistant as the person who impersonated, and attendee emails resulting from them MUST name the assistant as for FR-018.
- **FR-024**: Acting-as access MUST be re-validated against the current delegation on every request, so revocation, level changes, account lock or deletion, and disabling of the feature apply immediately and not at session expiry.
- **FR-025**: The assistant's own account, bookings and settings MUST remain separate and unaffected; accounts are never merged.

**Managing, revoking, auditing**

- **FR-026**: Principals MUST see active assistants (level, label, "assistant since", last activity) and pending invitations (with join codes), and MUST be able to change level, edit label, and remove an assistant. Removal ends all access immediately and emails the assistant.
- **FR-027**: Assistants MUST be able to leave a delegation from "People I assist"; deleting or locking either account MUST end its delegations.
- **FR-028**: Principals MUST see "Assistant activity" covering the last 90 days of recorded entries where the actor or impersonator is one of their assistants. Assistant activity, invites, joins, switches, revocations and notification deliveries MUST be logged (without secrets).

**Chat notifications**

- **FR-029**: Per delegation, assistants MUST be able to set a chat destination (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip or generic JSON), which events notify (new request, cancellation, reschedule) and whether the daily digest is on. Destination URLs MUST be stored encrypted, shown back only in masked form, and never logged.
- **FR-030**: Destinations on internal hosts or private addresses MUST work when permitted by the instance administrator. By default private, loopback, link-local and cloud-metadata addresses MUST be refused, and loopback, link-local and cloud-metadata addresses MUST be refused even when internal destinations are permitted. The same rule MUST be applied to the address actually connected to and to every redirect hop, so that a permitted-looking host name cannot reach a forbidden address.
- **FR-031**: "Send a sample message" MUST post immediately and show the destination's HTTP status and (size-limited) response body to the requesting assistant only; it MUST be rate-limited.
- **FR-032**: Delivery MUST follow redirects (subject to FR-030), use a bounded timeout, and retry 3 attempts with exponential backoff over 10 minutes before recording failure.
- **FR-033**: Each message and digest entry MUST contain the principal name, event type, date/time in the principal's time zone, attendee name and email, booking answers marked "show in notifications", Reschedule and Cancel links, and, for requests needing confirmation, Accept and Decline actions.
- **FR-034**: Accept and Decline actions MUST work without signing in, be issued on behalf of the principal's delegation, be single-use and expire, take effect only after a deliberate confirmation step (not on mere link retrieval), stop working when the delegation ends, and be recorded in the booking history as actioned through an assistant chat link for that delegation.
- **FR-035**: The system MUST send emails for invitation, "now your assistant", "removed" and the daily digest (07:00 in the assistant's time zone, only when there is content), and MUST deliver messages for all assistants configured for the booking's organizer.

**Rollout and configuration**

- **FR-036**: The feature MUST be off by default and enabled by instance admins; when off, all assistant surfaces and effects are disabled.
- **FR-037**: Instance admins MUST be able to set the maximum access level (default Full) and maximum assistants per principal (default 10), and to manage the set of internal chat destinations permitted by FR-030.
- **FR-038**: The system MUST NOT introduce shared event types, round-robin, organizations or teams, and Assistant Access MUST be unavailable via the public API and API keys in v1.

### Key Entities

- **Delegation**: A relationship from one principal to one assistant (null while pending), with status (pending, active, revoked, left, expired), access level, label, invitation address, link token, join code, expiry, timestamps, and the assistant's notification preferences for that principal.
- **Chat destination**: The assistant's per-delegation endpoint, kind, and encrypted URL; the delivery status record of each message.
- **Principal / Assistant**: Ordinary users; the roles exist only through delegations. Either can hold both roles.
- **Acting-as context**: The temporary state in which an assistant is operating as a principal at a given level, always traceable to the assistant.
- **Assistant activity record**: Booking-history and related entries whose actor or impersonator is an assistant.
- **Instance settings**: Feature switch, maximum access level, maximum assistants per principal, permitted internal chat destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can send an invitation in under 60 seconds, and 90% of assistants who receive a code join within 2 minutes of entering it.
- **SC-002**: An assistant serving 14 principals can find and confirm any pending request without switching accounts, in at most 3 interactions per request.
- **SC-003**: After removal, a level change or the feature being turned off, 100% of the assistant's next requests reflect it; no action succeeds after revocation.
- **SC-004**: In security testing, 0 operations outside the granted access level succeed, including direct calls bypassing the interface, and 0 bookings of principals without an active delegation can be read or changed.
- **SC-005**: 100% of assistant-originated actions appear in booking history and attendee emails with the assistant named.
- **SC-006**: Chat messages for supported products are delivered within 1 minute of the booking event in 95% of cases when the destination is reachable, and failed deliveries are visible to the assistant.
- **SC-007**: Beta partners' median time-to-confirm a request falls by at least 50% versus before the feature.
- **SC-008**: Beta partners no longer share logins or disable two-factor authentication for assistants (target: 0 of the 9 interviewed sharing households continue after 60 days).
- **SC-009**: Zero attempts to reach loopback, link-local or cloud-metadata addresses through chat destinations succeed in testing, including through redirects.

## Assumptions

- **Invite acceptance by any signed-in user (decision)**: The product definition requires that whoever opens the link or enters the code can join, because assistants often use different addresses. This is kept; the risk (a leaked link or code grants access) is reduced by rate limiting, visible principal notification naming the account that joined, 14-day expiry, single use, and instant removal. Requiring the principal to approve each acceptance was considered and rejected as it defeats the phone/delayed-email use cases.
- **Access level is enforced on the server side (decision)**: The product definition describes sidebar hiding and redirects as the mechanism; this specification treats them as presentation only, because otherwise a Bookings-level assistant could do anything the principal can. Account-security and delegation actions are never available in acting-as mode.
- **Inbox access is scoped per principal (decision)**: A delegation grants access only to its own principal's bookings, even though the product definition words the booking-access rule loosely.
- **Calendar tab shows busy/free only (decision)**: Where the product definition points the Calendar tab at the existing availability troubleshooter, the busy blocks seen by assistants must follow goal G4 and omit connected-calendar event details.
- **Internal chat destinations (decision)**: Internal hostnames and private addresses are supported for design partners through an instance-admin allow-list; the default is to refuse private ranges and always to refuse loopback, link-local and metadata addresses. This is because a delivery feature that follows redirects and shows response bodies would otherwise let any user probe the instance's internal network.
- **Chat Accept/Decline links (decision)**: They remain sign-in-free as required, but with a confirmation step against link previews, single use, expiry, and invalidation when the delegation ends. They are recorded as chat-link actions on the delegation, because the clicker is unknown. Anyone who can read the channel can use them, so assistants should only point destinations at channels meant for that audience.
- **Digest time (open question 3)**: Fixed at 07:00 in the assistant's time zone for v1.
- **Hiding event types from assistants (open question 4)**: Not in v1; the access level is the only control.
- **Bulk confirm and assistant-created bookings (open questions 1 and 2)**: Out of scope for v1.
- **Level changes below existing grants**: Lowering the instance maximum clamps existing delegations to the new maximum rather than revoking them.
- **Cap counting**: Pending invitations count toward the per-principal assistant limit.
- **Notification fan-out**: Messages are sent per assistant delegation; duplicate messages in a shared channel are accepted, and the first action wins.
- **Out of scope**: Teams/organizations, API-based delegation, redesign of existing screens, and bookings where the principal is only an attendee.
- **Dependencies**: Existing booking actions, email sending, background task processing, booking history with impersonation context, the existing one-click booking confirmation links, and the instance feature-flag settings.
