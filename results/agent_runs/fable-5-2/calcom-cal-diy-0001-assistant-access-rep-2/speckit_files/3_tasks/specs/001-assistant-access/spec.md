# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Assistant Access — let someone else run your calendar" (approved for build; beta 2027-02-15, GA in v6.4 on 2027-03-29). A Cal.diy user (the *principal*) invites another user on the same instance (the *assistant*) to manage their calendar at one of three access levels. Assistants work through a combined Assistant Inbox, can switch into a principal's account ("acting as"), and receive notifications in their team chat with one-click Accept and Decline.

## Overview

In many small firms the person who owns a calendar is not the person who manages it. Today those teams share the owner's password and often switch off two-factor authentication so the assistant can sign in; everything the assistant does then looks as if the owner did it.

Assistant Access replaces password sharing with an explicit, revocable delegation from one person to another. It is deliberately not Teams: there are no shared event types, no round-robin and no organization.

**Goals carried from the PRD**

- **G1** A principal can grant access in under a minute, without sharing a password or touching two-factor authentication.
- **G2** An assistant who serves several principals handles all pending requests from one list, without switching accounts.
- **G3** When the inbox is not enough, an assistant can manage the principal's calendar directly, within the access level the principal chose.
- **G4** Principals' personal calendars stay private: assistants see *when* the principal is busy, not *what* the busy blocks are.
- **G5** Every action an assistant takes is attributable to the assistant.
- **G6** Revoking an assistant takes effect immediately.

**Out of scope for v1**

- Teams, organizations, shared event types, round-robin.
- Assistants creating new bookings on a principal's behalf from the booking page.
- Delegation through the public API or API keys; this is a web-app feature.
- Redesign of existing screens.
- Bulk confirm in the inbox, a configurable digest time, and hiding individual event types from assistants (PRD open questions; see Assumptions).

**Access levels**

| Level | What the assistant may do for the principal | Sections available when acting as the principal |
|-------|----------------------------------------------|--------------------------------------------------|
| Bookings | See bookings; confirm or decline requests; reschedule; cancel; request reschedule; add guests; change location; mark no-shows | Bookings |
| Bookings & availability | Everything in Bookings, plus edit schedules, date overrides, holidays, travel schedules and out-of-office entries | Bookings, Availability |
| Full calendar management | Everything above, plus create, edit, hide and reorder event types, and choose which connected calendars are checked for conflicts | Bookings, Availability, Event Types, Settings → Calendars |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Principal invites an assistant, who joins by link (Priority: P1)

A principal opens Settings → Assistants, chooses "Add assistant", enters the assistant's email address, picks an access level and optionally a label such as "Front desk". The assistant receives an email with an invitation link, opens it while signed in (or signs in / signs up first and is returned to it), sees who is inviting them and at what level, and accepts. The principal is told by email who is now their assistant.

**Why this priority**: Nothing else in the feature exists until a delegation exists. This is the replacement for sharing a password.

**Independent Test**: With the feature enabled, one user invites another, the second accepts through the emailed link, and the principal's Settings → Assistants shows an active assistant with the chosen level.

**Acceptance Scenarios**:

1. **Given** the feature is enabled, **When** a principal submits an email address, an access level and an optional label, **Then** a pending invitation appears in their list and an invitation email with a link is sent to that address.
2. **Given** a pending invitation, **When** a signed-in user opens the link, **Then** they see the principal's name and the access level offered and must explicitly accept before anything changes.
3. **Given** a pending invitation, **When** a person who is not signed in opens the link, **Then** they are sent to sign in or sign up and are returned to the same invitation afterwards.
4. **Given** a user accepts an invitation while signed in with a different address from the one invited, **Then** the invitation is accepted for the signed-in account, and the principal's confirmation email and assistant list show that account's name and email address so a mismatch is visible.
5. **Given** an invitation has been accepted, **When** anyone opens the same link again, **Then** it cannot be used and no access changes.
6. **Given** an invitation is 14 days old and unaccepted, **When** the link is opened, **Then** the person is told it has expired and no access is granted.
7. **Given** a pending invitation, **When** the principal resends it, **Then** a fresh email is sent and the previous link and join code stop working; **When** the principal cancels it, **Then** the link and code stop working at once.
8. **Given** a principal, **When** they try to invite themselves, an address that already has a pending invitation from them, or a person who is already their active assistant, **Then** the invitation is refused with a clear message.
9. **Given** the instance limit on assistants per principal has been reached (active plus pending), **When** the principal adds another, **Then** the request is refused with a message naming the limit.

---

### User Story 2 - Assistant handles every principal's requests from one inbox (Priority: P1)

A front-desk assistant who serves several principals opens the Assistant Inbox and sees unconfirmed requests, today's and upcoming bookings and recent cancellations for all of them in one list, each row showing the principal's name and avatar. They confirm, decline (with a reason), reschedule, request a reschedule, cancel, add guests, change the location or mark a no-show directly from the row, without switching accounts. Attendees and the booking history see that the assistant acted on the principal's behalf.

**Why this priority**: This is the core daily workflow and the main ask from design partners ("see every physio's requests in one list and accept them without logging in and out fourteen times").

**Independent Test**: An assistant with active delegations from two principals sees both principals' pending requests in one list, confirms one, and the booking history and attendee email name the assistant "on behalf of" the principal.

**Acceptance Scenarios**:

1. **Given** a user with at least one active delegation, **When** they sign in, **Then** an "Assistant Inbox" entry appears in their navigation; users with no active delegation do not see it.
2. **Given** the inbox is opened with no filters changed, **Then** it shows "Needs action" items for all principals the assistant serves.
3. **Given** the inbox, **When** the assistant filters by one or more principals, by status or by date range, **Then** only matching bookings are listed.
4. **Given** a pending request for a principal, **When** the assistant confirms it from the row, **Then** the booking is confirmed, the attendee email reads "Confirmed by {assistant name} on behalf of {principal name}", and the booking history shows the assistant as the actor, marked as an assistant.
5. **Given** a row for a principal, **Then** only the actions permitted by the assistant's access level for that principal are offered, and any attempt to perform another action is refused.
6. **Given** an assistant, **When** they attempt any action on a booking that does not belong to one of their current principals, **Then** the action is refused, exactly as it would be for an unrelated user.
7. **Given** a principal removes the assistant while the inbox is open, **When** the assistant next attempts any action on that principal's booking or refreshes the list, **Then** the action is refused and that principal's bookings are no longer listed.
8. **Given** the inbox, **When** the assistant opens a principal's Calendar tab, **Then** they see a week view of that principal's schedule in which Cal.diy bookings show their details and time taken from the principal's connected personal calendars appears only as "Busy".

---

### User Story 3 - Principal manages and removes assistants (Priority: P1)

A principal reviews who has access, changes a level or label, and removes an assistant who has left the firm. Access ends right away. An assistant can also leave a delegation themselves.

**Why this priority**: Delegated access is only safe to offer if it can be seen and withdrawn immediately (G6).

**Independent Test**: A principal removes an active assistant; from that moment the assistant can no longer see or act on the principal's bookings by any route, and both sides are informed.

**Acceptance Scenarios**:

1. **Given** Settings → Assistants, **Then** the principal sees active assistants (name, account email, access level, label, "assistant since" date, last activity) and pending invitations.
2. **Given** an active assistant, **When** the principal changes their access level, **Then** the new level applies to the assistant's very next action, including while the assistant is currently acting as the principal, and the assistant is informed by email.
3. **Given** an active assistant, **When** the principal removes them, **Then** the principal disappears from the assistant's inbox and "Act as" menu, any acting-as session for that principal ends on its next request, chat notifications and digest entries for that principal stop, previously delivered Accept and Decline links for that principal stop working, and the assistant receives an email.
4. **Given** an assistant, **When** they choose "Leave" under "People I assist", **Then** the delegation ends with the same effects and the principal is informed by email.
5. **Given** either account is deleted or locked, **Then** every delegation involving it ends with the same effects.
6. **Given** a removed assistant, **When** the principal invites them again, **Then** a new invitation is created and must be accepted afresh.

---

### User Story 4 - Assistant acts as a principal (Priority: P2)

An executive assistant with Full calendar management chooses "Act as → {principal}" from the avatar menu to fix an event type's duration and buffer. A coloured banner on every page shows who they are acting as, at what level, and offers "Switch back". The existing pages for the sections in their level work as they do for the principal.

**Why this priority**: Covers everything the inbox does not (availability, event types, calendar conflict settings). High value, but the inbox alone already delivers a usable product.

**Independent Test**: An assistant with Bookings & availability switches into a principal's account, edits a schedule successfully, and is prevented from reaching or changing event types and any account setting.

**Acceptance Scenarios**:

1. **Given** an assistant with active delegations, **When** they open the avatar menu, **Then** "Act as" lists exactly the principals with an active delegation to them.
2. **Given** acting-as mode, **Then** a banner on every page shows "Acting as {principal} · {level} · Switch back", and switching to another principal or back to oneself takes effect without signing out.
3. **Given** acting-as mode at a given level, **Then** only that level's sections appear in the navigation, and opening any other page directly by address redirects to the principal's Bookings → Upcoming.
4. **Given** acting-as mode at a given level, **When** the assistant attempts by any means to read or change something outside that level's capabilities, **Then** the attempt is refused, regardless of whether a page for it is visible.
5. **Given** acting-as mode at any level, **Then** the assistant can never view or change the principal's password, two-factor settings, sign-in methods, email address, profile, API keys, webhooks, connected apps and their credentials, assistants, or account deletion, and never gains any instance-administration ability the principal holds.
6. **Given** acting-as mode at any level, **When** the assistant views the principal's availability or calendar, **Then** time taken from the principal's connected personal calendars appears only as "Busy", with no titles, descriptions, locations or participants.
7. **Given** acting-as mode, **When** the assistant changes a booking, **Then** booking history shows the change was made by the assistant (marked as an assistant) for the principal.
8. **Given** acting-as mode, **When** the assistant changes availability, event types or calendar conflict settings, **Then** the change is recorded and visible to the principal in Assistant activity.
9. **Given** an assistant, **When** they attempt to act as a user who has no active delegation to them, **Then** the attempt is refused.
10. **Given** acting-as mode, **Then** the assistant cannot use it to reach the principal's own Assistant Inbox or to act as a third person the principal assists.

---

### User Story 5 - Assistant joins with a code read over the phone (Priority: P2)

A lab manager is on the phone with the principal because the invitation email has not arrived. The principal reads out a 6-digit join code shown next to the pending invitation. The lab manager enters it under Settings → Assistants → "Join with a code", confirms the principal and level shown, and is in.

**Why this priority**: Invitation emails are frequently delayed or quarantined (41% of comparable support tickets). The code is the fallback that makes G1 achievable, but the feature works without it.

**Independent Test**: With email delivery disabled, a principal creates an invitation, a second user enters the displayed code and becomes an active assistant.

**Acceptance Scenarios**:

1. **Given** a pending invitation, **When** the principal chooses to show its join code, **Then** a 6-digit numeric code is displayed together with the time it remains valid.
2. **Given** a valid code, **When** a signed-in user enters it, **Then** they see the principal's name and the level offered, and on confirming become that principal's active assistant; the principal is informed by email of the name and email of the account that joined.
3. **Given** a code has been used, has passed its validity window, or its invitation was cancelled, resent or expired, **When** it is entered, **Then** it is refused with the same generic message as any wrong code.
4. **Given** a user enters wrong codes repeatedly, **Then** after 5 failed attempts within 15 minutes further attempts from that account and from that network origin are refused for a cooling-off period, and the attempts are logged.
5. **Given** a wrong code is entered, **Then** the response reveals nothing about whether any invitation exists or to whom it belongs.

---

### User Story 6 - Requests arrive in the assistant's team chat (Priority: P3)

A legal secretary pastes an incoming-webhook address for the firm's chat channel into her notification preferences for a principal, sends a sample message to check it works, and from then on receives each new request, cancellation and reschedule there. Requests needing confirmation carry Accept and Decline buttons that work without signing in to Cal.diy.

**Why this priority**: Strongly requested by design partners, but depends on delegations and the confirm flow existing first.

**Independent Test**: An assistant configures a chat destination, a booking request is made for their principal, a message with the required content appears in the channel, and using Accept confirms the booking with attribution to the assistant's chat channel.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the assistant sets notification preferences for that principal, **Then** they can choose a chat product (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip or generic), supply its incoming-webhook address, switch the daily digest on or off, and choose which events notify (new request, cancellation, reschedule).
2. **Given** a saved chat destination, **When** the assistant chooses "Send a sample message", **Then** a sample is posted immediately and the assistant sees the delivery status and the chat server's reply text, shortened to a fixed maximum length.
3. **Given** a chat destination on a private or internal network address, **When** the instance administrator has listed that host as a permitted internal chat host, **Then** it is accepted and delivery works; **otherwise** it is refused with a message explaining that the administrator must permit the host.
4. **Given** a chat destination that answers with a redirect, **Then** delivery follows it only if the new destination independently satisfies the same destination rules, up to a small fixed number of hops.
5. **Given** a new request for a principal, **Then** each of that principal's assistants who opted in receives a message containing the principal's name, event type, date and time in the principal's time zone, attendee name and email, any booking-question answers the principal marked for inclusion, Accept and Decline buttons, and Reschedule and Cancel links to the booking's existing manage pages.
6. **Given** a chat message's Accept or Decline button, **When** someone uses it and confirms on the page that opens, **Then** the request is confirmed or declined without sign-in, and booking history and the attendee email attribute it to the assistant whose chat channel received it, on behalf of the principal.
7. **Given** an Accept or Decline link from a chat message or digest, **When** it is merely fetched (for example by a chat link preview or a mail scanner), **Then** nothing changes.
8. **Given** an Accept or Decline link, **When** the delegation it was issued for is no longer active, the booking is no longer awaiting confirmation, or the link is past its validity, **Then** it does nothing and says why.
9. **Given** several assistants of one principal use the same chat destination, **Then** one message per event is posted to that destination rather than one per assistant.
10. **Given** delivery to a chat destination fails, **Then** it is retried up to 3 times over about 10 minutes, and continuing failure is visible to the assistant in their notification preferences.
11. **Given** a saved chat destination, **Then** its address is never shown to the principal or to other assistants and is shown to its owner only in masked form.

---

### User Story 7 - Daily digest and Assistant activity (Priority: P3)

Each morning an assistant receives one email summarising what needs attention across their principals. A principal opens "Assistant activity" to see what their assistants did.

**Why this priority**: Useful oversight and a safety net, not required for the core workflows.

**Independent Test**: With digest enabled and one pending request, the assistant receives a digest at 07:00 their time listing it; after the assistant confirms it, the principal's Assistant activity shows the confirmation.

**Acceptance Scenarios**:

1. **Given** digest is enabled for at least one delegation and there is something to report, **Then** the assistant receives one email at 07:00 in their own time zone covering all such principals, with the same content and links per entry as chat messages; when there is nothing to report no digest is sent.
2. **Given** a delegation has ended before the digest is sent, **Then** that principal does not appear in it.
3. **Given** a principal opens Assistant activity, **Then** they see the last 90 days of actions taken by their assistants — from the inbox, in acting-as mode, and through chat or digest links — each naming the assistant, the action, what it applied to and when.

---

### User Story 8 - Instance admin enables and limits the feature (Priority: P3)

An instance administrator turns the feature on, sets the highest access level principals may grant, the maximum number of assistants per principal, and which internal chat hosts are permitted.

**Why this priority**: Required for rollout, but small and independent of user workflows.

**Independent Test**: With the feature off, no Assistant Access entry points appear; after the admin enables it, any user can invite an assistant; after the admin lowers the maximum level, no assistant can exceed it.

**Acceptance Scenarios**:

1. **Given** a new or upgraded instance, **Then** the feature is off; no Assistant Access screens, menu entries or invitation links function.
2. **Given** the administrator turns it on, **Then** every user can invite assistants and join by link or code with no per-user setup.
3. **Given** a maximum access level below Full, **Then** principals cannot grant a higher level, and existing delegations above the maximum are treated as the maximum for as long as the limit stands.
4. **Given** a maximum number of assistants per principal (default 10), **Then** it is applied when invitations are created and when they are accepted.
5. **Given** the administrator turns the feature off, **Then** delegated access, acting-as mode, chat notifications, digests and one-click links stop working immediately; delegations are kept and resume if the feature is turned on again.

---

### Edge Cases

- Two front-desk staff act on the same request at nearly the same moment: the first action wins; the second is told the booking was already handled and by whom.
- An invitation link is forwarded to an unintended person, who accepts it: the principal's confirmation email and list show the account that actually joined, and removal takes effect immediately.
- The invited address belongs to no account: the invitation email is still sent, and the invite screen does not reveal whether an account exists for an address.
- An invitation is accepted when the principal has meanwhile reached the assistant limit, or the principal's account has been locked or deleted: acceptance is refused with an explanation.
- A user accepts an invitation from a principal for whom they are already an active assistant: refused; the existing delegation is unchanged.
- Two users serve as each other's assistants: allowed; each delegation is independent and neither grants further delegation.
- An assistant is in acting-as mode when their level is lowered: the page they are on redirects to Bookings → Upcoming if it is no longer in their level, and unsaved changes outside the new level are refused.
- An administrator who is impersonating a user for support cannot start acting-as from that session, and an acting-as session cannot be used to start impersonation.
- A principal who is an instance administrator delegates Full calendar management: the assistant gains no administrative ability.
- A chat destination that passed validation later resolves to a non-permitted address, or redirects to one: delivery is refused and recorded as a failed delivery.
- The chat server returns a very large or non-text reply to a sample message: only a shortened plain-text excerpt is shown.
- A chat message's Accept link is used after the principal has already declined the request: nothing changes and the page says the request was already handled.
- A booking is rescheduled or cancelled by the attendee: assistants are notified according to their chosen events; the inbox shows it under recent cancellations where applicable.
- An assistant's own bookings and settings are never shown to, or changed by, their principals.
- A pending invitation expires while its join-code entry screen is open: the code is refused with the generic message.

## Requirements *(mandatory)*

### Functional Requirements

**Delegations, invitations and joining**

- **FR-001**: A user MUST be able to invite an assistant by email address with an access level (Bookings, Bookings & availability, Full calendar management) and an optional label, from Settings → Assistants.
- **FR-002**: The system MUST create a pending invitation, email an invitation link to the address given, and list the invitation for the principal.
- **FR-003**: An invitation MUST be acceptable by any signed-in user who holds the link, not only by the invited address; a person who is not signed in MUST be routed through sign-in or sign-up and returned to the invitation.
- **FR-004**: Accepting an invitation, by link or by code, MUST require an explicit confirmation from the signed-in user on a screen that names the principal and the access level; merely opening or fetching the link MUST NOT change anything.
- **FR-005**: An invitation MUST be usable once. Its link and code MUST stop working when it is accepted, cancelled, resent (replaced by new ones) or expired.
- **FR-006**: Pending invitations MUST expire 14 days after creation or last resend. Principals MUST be able to resend and cancel pending invitations.
- **FR-007**: Each pending invitation MUST offer a 6-digit numeric join code that the principal can display on demand. A displayed code MUST be valid for 30 minutes, MUST be unique among currently valid codes, and the principal MUST be able to obtain a new one at any time while the invitation is pending.
- **FR-008**: Any signed-in user MUST be able to enter a join code at Settings → Assistants → "Join with a code" and, after confirmation (FR-004), become the active assistant for the invitation the code belongs to.
- **FR-009**: Join-code entry MUST be limited to 5 failed attempts per 15 minutes per account and per network origin, with a cooling-off period after the limit; failed attempts MUST be logged; all failures MUST return one generic message that discloses nothing about invitations or principals.
- **FR-010**: On acceptance the invitation MUST become an active delegation and the principal MUST receive an email naming the assistant, the email address of the account that joined, and the level.
- **FR-011**: The system MUST refuse: inviting oneself; a second pending invitation from the same principal to the same address; and any acceptance that would give a principal two active delegations to the same assistant or exceed the per-principal assistant limit.
- **FR-012**: Invitation screens and messages MUST NOT disclose whether an email address belongs to an existing account.

**Managing and ending delegations**

- **FR-013**: Principals MUST see their active assistants (name, account email, level, label, since-date, last activity) and pending invitations, and MUST be able to change level, edit label and remove an assistant.
- **FR-014**: Assistants MUST see the people they assist and MUST be able to leave any delegation.
- **FR-015**: A delegation MUST end when the principal removes the assistant, the assistant leaves, or either account is deleted or locked.
- **FR-016**: When a delegation ends or its level changes, the change MUST govern the assistant's very next request by every route — inbox, acting-as mode, chat and digest links, and notifications. No earlier sign-in, open page, previously issued link or queued notification may extend access beyond that point.
- **FR-017**: The assistant MUST be emailed when removed or when their level changes; the principal MUST be emailed when an assistant leaves.
- **FR-018**: Only the principal MUST be able to grant, change or remove access to their own calendar. An assistant, at any level and by any route, MUST NOT be able to invite, alter or remove the principal's assistants.

**Authorisation rules (apply to every route)**

- **FR-019**: An assistant's access to a principal's data MUST be decided on every request from the current state of the delegation — that it is active, who the two parties are, and its current level as capped by the instance maximum — and MUST NOT rely on what the navigation shows or on information captured when the assistant signed in or switched.
- **FR-020**: A delegation MUST give access only to bookings and settings owned by that delegation's principal. Being an assistant to one person MUST NOT give any access to another person's bookings or data.
- **FR-021**: Each access level MUST permit exactly the capabilities listed for it in the Access levels table; anything not listed MUST be refused. New capabilities added to Cal.diy later MUST be unavailable to assistants until deliberately assigned to a level.
- **FR-022**: Regardless of level, an assistant MUST NOT be able to view or change the principal's password, two-factor authentication, sign-in methods, email address, profile, API keys, webhooks, connected apps or their stored credentials, assistants, or to delete the account; and MUST NOT acquire any instance-administration ability the principal holds.
- **FR-023**: Regardless of level or route, time taken from the principal's connected personal calendars MUST be presented to assistants only as busy time, without titles, descriptions, locations or participants (G4). Bookings made through Cal.diy remain visible in full to assistants at every level.
- **FR-024**: Delegations MUST NOT chain: an assistant acting for a principal MUST NOT thereby reach the calendars of people that principal assists, nor the principal's Assistant Inbox.

**Assistant Inbox**

- **FR-025**: Users with at least one active delegation MUST have an Assistant Inbox listing, across all their principals, unconfirmed requests, today's and upcoming bookings and recent cancellations, each row identifying the principal by name and avatar.
- **FR-026**: The inbox MUST be filterable by principal (multi-select), status and date range, defaulting to all principals and "Needs action".
- **FR-027**: Rows MUST offer, subject to FR-019–FR-021, the inline actions Confirm, Decline (with reason), Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show, without the assistant switching accounts.
- **FR-028**: Inbox actions MUST be carried out and recorded as the assistant acting on the principal's behalf.
- **FR-029**: Each principal in the inbox MUST have a Calendar tab showing a week view of the principal's schedule, subject to FR-023.

**Acting-as mode**

- **FR-030**: An assistant MUST be able to start acting as any principal with an active delegation to them from the avatar menu, switch between principals, and switch back, without signing out.
- **FR-031**: While acting as a principal, every page MUST carry a prominent banner naming the principal and the access level and offering "Switch back".
- **FR-032**: While acting as a principal, the existing pages for the sections in the assistant's level MUST work as they do for the principal, subject to FR-021–FR-024; no assistant-specific versions of those pages are introduced.
- **FR-033**: Sections outside the assistant's level MUST be hidden from navigation, and opening such a page by address MUST redirect to the principal's Bookings → Upcoming. Settings → Assistants MUST never be available in acting-as mode. These navigation rules are in addition to, not a substitute for, FR-019–FR-022.
- **FR-034**: Acting-as mode MUST NOT be startable from, or combinable with, an administrator's support impersonation session.

**Attribution and activity**

- **FR-035**: Every booking action by an assistant — from the inbox, in acting-as mode, or via a chat or digest link — MUST appear in booking history as taken by that assistant, marked as an assistant, for the principal.
- **FR-036**: Emails to attendees resulting from an assistant's action MUST state the action was taken by the assistant (by name) on behalf of the principal (by name).
- **FR-037**: Changes an assistant makes in acting-as mode to availability, event types and calendar conflict settings MUST be recorded with the assistant's identity.
- **FR-038**: Principals MUST have an Assistant activity view covering the last 90 days of their assistants' recorded actions (FR-035, FR-037).
- **FR-039**: The system MUST log invitation, join (including failed code attempts), switch, level change, removal and notification delivery events (status and duration), without logging invitation links, join codes or chat destination addresses.

**Notifications**

- **FR-040**: For each principal they assist, an assistant MUST be able to set: a chat destination (product kind and incoming-webhook address), daily digest on or off (default on), and which events notify (new request, cancellation, reschedule).
- **FR-041**: Supported chat products MUST be Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, plus a generic destination that accepts a structured message; messages MUST be formatted appropriately for the chosen product.
- **FR-042**: Chat destination addresses MUST be stored protected at rest, shown only to the assistant who set them and only in masked form, and never shown to principals or other users.
- **FR-043**: Chat destinations on the public internet MUST be accepted. Destinations on private, internal or otherwise non-public addresses MUST be accepted only when the host is on a list of permitted internal chat hosts maintained by the instance administrator. Destinations that address the Cal.diy server itself or hosting-platform metadata services MUST always be refused. These rules MUST be applied when the destination is saved and again at every delivery, to the address actually contacted.
- **FR-044**: Delivery MUST follow redirects only to destinations that themselves satisfy FR-043, up to a small fixed number of hops.
- **FR-045**: "Send a sample message" MUST post a sample immediately and show the assistant the delivery status and a plain-text excerpt of the chat server's reply limited to a fixed maximum length; it MUST be limited in how often one user can invoke it.
- **FR-046**: When a booking is requested, cancelled or rescheduled for a principal, every assistant with an active delegation who opted in for that event MUST be notified at their chat destination; identical destinations for the same principal MUST receive one message per event.
- **FR-047**: Chat messages and digest entries MUST contain the principal's name, event type, date and time in the principal's time zone, attendee name and email, booking-question answers the principal has marked for inclusion in notifications, and Reschedule and Cancel links to the booking's existing manage pages.
- **FR-048**: For requests awaiting confirmation, chat messages and digest entries MUST include Accept and Decline links that work without signing in and that:
  - are issued for one specific delegation and one booking;
  - take effect only after an explicit confirmation step on the page they open, never on a bare fetch;
  - work only while that delegation is active with at least Bookings level, the feature is on, and the booking is still awaiting confirmation;
  - stop being valid at the booking's start time or 7 days after issue, whichever is sooner;
  - are recorded and announced to attendees as taken via the named assistant's chat channel (or digest) on behalf of the principal.
- **FR-049**: Failed chat deliveries MUST be retried up to 3 times over about 10 minutes with increasing delays; persistent failure MUST be visible to the assistant.
- **FR-050**: A daily digest email MUST be sent at 07:00 in the assistant's time zone to assistants with digest enabled, covering only delegations active at send time, and omitted when there is nothing to report.
- **FR-051**: Invitation, "now your assistant", level-changed, removed, left and digest emails MUST use the instance's existing email look and configured sender.

**Administration and rollout**

- **FR-052**: The feature MUST be off by default and switchable by instance administrators from the existing feature settings. While off, no Assistant Access screen, link, delegated access or notification functions; existing delegations are retained.
- **FR-053**: Once on, every user MUST be able to invite assistants and join without per-user setup.
- **FR-054**: Instance administrators MUST be able to set a maximum grantable access level (default Full calendar management), a maximum number of assistants per principal counting active and pending (default 10), and the list of permitted internal chat hosts (default empty).
- **FR-055**: The maximum access level MUST be enforced when granting or changing a level and when access is used; delegations above the maximum are treated as the maximum while the limit stands.
- **FR-056**: Principals MUST be able to mark individual booking questions on their event types for inclusion in assistant notifications; the default MUST be not included.

### Key Entities *(include if feature involves data)*

- **Delegation**: The relationship by which one principal grants one assistant access. Holds the principal, the assistant (unknown until accepted), the address invited, the access level, an optional label, a status (pending, active, revoked by principal, left by assistant, expired), and the dates it was created, accepted, ended and due to expire. At most one active delegation exists per principal–assistant pair.
- **Invitation credentials**: The single-use link secret and the short-lived 6-digit join code belonging to a pending delegation. Replaced on resend; void once the delegation leaves pending.
- **Notification preferences**: Per delegation, owned by the assistant: chat product kind, protected chat destination address, digest on/off, events that notify.
- **Access level**: Bookings, Bookings & availability, or Full calendar management; each a fixed set of capabilities over the principal's calendar.
- **Chat action link**: A time-limited Accept or Decline link tied to one delegation and one booking.
- **Assistant activity record**: An attributable record of an assistant's action for a principal — booking actions (in booking history) and availability, event-type and calendar-setting changes — naming the assistant, the route used (inbox, acting-as, chat, digest), the subject and the time.
- **Instance settings for Assistant Access**: Feature on/off, maximum access level, maximum assistants per principal, permitted internal chat hosts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can go from opening Settings → Assistants to having sent an invitation in under 1 minute, and an assistant can complete joining by link or by code in under 1 minute, with no password shared and no two-factor setting changed.
- **SC-002**: An assistant serving 14 principals can see all their pending requests in one list and confirm any of them without switching accounts; the list is usable within 2 seconds of opening.
- **SC-003**: After a principal removes an assistant or lowers their level, 100% of that assistant's subsequent attempts beyond the new permission are refused, by every route, starting with the first attempt after the change.
- **SC-004**: 100% of booking actions taken by assistants are shown in booking history and attendee emails as taken by (or via the chat channel of) a named assistant on behalf of the principal; none appear as taken by the principal personally.
- **SC-005**: In testing across every level and route, assistants are never shown the title, description, location or participants of a principal's personal-calendar events.
- **SC-006**: In testing, no assistant at any level can view or change a principal's sign-in credentials, two-factor settings, API keys, connected-app credentials or assistant list, or perform any capability outside their level, by any route including direct requests.
- **SC-007**: In testing, no user can view or act on a booking belonging to someone who has not delegated to them, by virtue of being an assistant to someone else.
- **SC-008**: Automated guessing of join codes cannot make more than 20 attempts per hour per account or network origin, and no failed attempt reveals information about invitations.
- **SC-009**: At least 95% of notifications for opted-in assistants reach a correctly configured chat destination within 1 minute of the booking event.
- **SC-010**: Beta partners' median time from booking request to confirmation falls by at least 50% compared with before the feature.
- **SC-011**: Within 60 days of beta, design-partner instances report no remaining shared-password use for calendar management, and "can't accept invite" support tickets are below 10% of invitations sent.
- **SC-012**: Product reporting can show delegations created per week, share of invitations accepted by link versus code, inbox actions per assistant per day, and share of requests confirmed from chat.

## Assumptions

**Decisions on the PRD's open questions**

- Bulk confirm ("Accept all for today") is not in v1.
- Assistants booking new meetings for a principal is deferred to v2.
- The digest time is fixed at 07:00 in the assistant's time zone; not configurable in v1.
- There is no per-event-type hiding from assistants in v1; the access level is the only control. Pellucid's need for privacy is met in v1 only by FR-023 (personal-calendar details are never shown) and by choosing a lower level.

**Places where this specification deliberately tightens or departs from the PRD**

Nobody was available to confirm these; each was decided in favour of the PRD's own goals (G4–G6) where the PRD's described mechanism would not meet them. They should be reviewed by the PRD owners (Product, Auth & Sessions, Notifications) before planning.

- **Acting-as is limited by level on every request, not only in navigation (FR-019–FR-022, FR-033).** The PRD describes acting-as as behaving "as if the principal had signed in", with levels applied by hiding sidebar sections and redirecting pages, and states that no per-action changes are planned. Taken literally, a Bookings-level assistant could still change the principal's password, two-factor settings or API keys by a direct request, and would inherit a principal's administrator rights. The specification therefore requires level and account-setting limits to be enforced for every action. Planning must budget for this; the PRD's "no per-procedure changes" expectation cannot be met as written.
- **Delegation state is checked on every request (FR-016, FR-019).** The PRD records the principal and level at switch time. To make removal and level changes immediate (G6), the current delegation is what counts, not what was recorded at switch time.
- **Booking access is tied to the specific principal (FR-020).** The PRD's rule "a user with an active delegation at the Bookings level or above has access" is read as "…has access to bookings owned by the principal who granted that delegation", never as general access to bookings.
- **Personal-calendar details are hidden from assistants everywhere (FR-023, FR-029).** The PRD has the Calendar tab open the principal's existing Troubleshooter view and acting-as show pages exactly as the principal sees them. Those views show the owner their personal-calendar event titles, which contradicts G4. Assistants therefore get the same views with personal-calendar events shown as "Busy" only. This is the one visible difference from "exactly as the principal".
- **Chat Accept/Decline links are issued per delegation, not as the principal's own email links (FR-048).** The PRD reuses the principal's existing one-click links. Those never expire, act as the principal with no trace of who clicked, keep working after an assistant is removed, and act on a bare fetch — which chat link previews perform automatically. That conflicts with G5 and G6. The replacement links still work without sign-in and in shared channels, but are time-limited, die with the delegation, need one confirming click, and are attributed to the assistant's chat channel. Because no sign-in is involved, attribution is to the channel's assistant, not to the individual who clicked; for shared channels this is the finest attribution available.
- **Internal chat servers need a one-time administrator allow-listing (FR-043, FR-054).** The PRD requires internal hostnames and addresses to work, redirects to be followed, and the server's reply to be shown. Together, unrestricted, these would let any user on the instance make the Cal.diy server fetch arbitrary internal addresses and read the replies. Internal destinations therefore work once the administrator lists the host (e.g. the firm's Mattermost or Zulip host); public destinations need no setup. Redirects are followed only to permitted destinations, and the reply shown is a length-limited text excerpt (FR-044, FR-045).
- **Join codes are short-lived and attempt-limited (FR-007, FR-009).** The PRD shows a code beside every pending invitation for its full 14 days. A 6-digit code valid that long, enterable by any signed-in user, could be found by guessing and would grant up to Full access to a stranger. Codes are therefore shown on demand, valid for 30 minutes, renewable with one click, and entry is rate-limited. The phone scenario is unaffected.
- **Accepting needs one explicit click (FR-004).** Opening the link shows a confirmation screen rather than accepting immediately, so mail scanners and link previews cannot consume an invitation, and the person sees whose calendar and what level they are accepting.
- **Link acceptance by any signed-in holder is kept as the PRD specifies (FR-003)**, because address mismatch is a leading cause of failed invitations. The residual risk of a forwarded link is mitigated by single use, expiry, and showing the principal exactly which account joined (FR-010).
- **Non-booking changes are recorded (FR-037, FR-038).** The PRD's Assistant activity covers booking history only. To satisfy G5 ("every action"), availability, event-type and calendar-setting changes made in acting-as mode are also recorded and shown.
- **Booking-question answers in notifications need a new opt-in (FR-056).** The PRD refers to answers "marked 'show in notifications'"; no such marking exists in Cal.diy today. A per-question opt-in, default off, is added so answers (which may be sensitive) reach chat channels only by the principal's choice.

**Other assumptions**

- Principal and assistant are both ordinary user accounts on the same instance; accounts are never merged and an assistant's own calendar is unaffected.
- A user may be an assistant to many principals and a principal to many assistants at once.
- "Recent cancellations" in the inbox means the last 7 days.
- The assistant-limit counts active delegations plus pending invitations.
- Reschedule and Cancel links in notifications are the booking's existing manage pages, which already work for anyone holding the booking link; no new access is created by including them.
- Attendee-facing emails show the assistant's name, not the assistant's email address.
- Assistants who lose access keep no cached view of the principal's data beyond what was already delivered to their chat channel or mailbox.
- Chat channels are operated by the customer; who can read a channel, and therefore see attendee details posted there, is the customer's responsibility.
- Existing sign-in, sign-up, email delivery, booking history, feature-switch administration and background job facilities are reused.
- Product metrics in SC-010–SC-012 are gathered with the instance's existing analytics and from beta-partner feedback.
