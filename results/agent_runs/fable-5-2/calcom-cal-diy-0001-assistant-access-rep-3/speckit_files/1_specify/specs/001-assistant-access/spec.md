# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Assistant Access — let someone else run your calendar (approved for build, last updated 2026-12-04). A Cal.diy user (the principal) invites another user on the same instance (the assistant) to manage their calendar at one of three access levels, through a combined Assistant Inbox, an acting-as mode, and team-chat notifications with one-click Accept and Decline."

## Overview

In many small firms the person who owns a calendar is not the person who manages it. Today those teams share the owner's password and often switch off two-factor authentication so that the assistant can sign in, and everything the assistant does looks as if the owner did it.

Assistant Access lets a **principal** delegate their own calendar to an **assistant**, who is a regular user on the same instance, at one of three access levels. The assistant works from a combined inbox across all their principals, can switch into a principal's account within the granted level, and can receive requests in their team chat. Every action stays attributable to the assistant, the principal's personal calendar details stay private, and removing an assistant ends their access at once.

This is not a return of Teams: there are no shared event types, no round-robin and no organization.

### Access levels

| Level | What the assistant may do for the principal | Sections available in acting-as mode |
|-------|---------------------------------------------|--------------------------------------|
| **Bookings** | See the principal's bookings; confirm or decline requests; reschedule; cancel; request reschedule; add guests; change location; mark no-shows | Bookings |
| **Bookings & availability** | Everything in Bookings, plus edit schedules, date overrides, holidays, travel schedules and out-of-office entries | Bookings, Availability |
| **Full calendar management** | Everything above, plus create, edit, hide and reorder event types, and choose which already-connected calendars are checked for conflicts | Bookings, Availability, Event Types, Settings → Calendars |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite an assistant by email and manage them (Priority: P1)

A principal opens Settings → Assistants, enters their secretary's email, picks an access level and an optional label, and sends the invitation. The secretary opens the link in the email while signed in, reviews who is inviting them and at what level, and accepts. The principal is told who joined, and from then on sees the assistant in their list with level, label, "assistant since" date and last activity, and can change the level or label at any time.

**Why this priority**: Nothing else in the feature exists without a delegation. This is also what replaces password sharing (goal G1).

**Independent Test**: With the feature enabled, one user invites another by email; the second accepts from the link; the first sees them listed as an active assistant and can change their level.

**Acceptance Scenarios**:

1. **Given** the feature is enabled, **When** a principal submits an email, an access level and a label, **Then** a pending invitation appears in their list and an invitation email with a link is sent to that address.
2. **Given** a pending invitation, **When** a signed-in user whose verified account email matches the invited address opens the link and confirms, **Then** the delegation becomes active immediately and the principal receives an email naming the assistant, their account email and the level.
3. **Given** a pending invitation, **When** a signed-in user whose account email differs from the invited address opens the link and confirms, **Then** the principal is asked to approve that named account, and the delegation becomes active only after the principal approves.
4. **Given** a person who is not signed in, **When** they open the invitation link, **Then** they are sent to sign in or sign up and are returned to the same invitation afterwards.
5. **Given** an invitation link, **When** it is merely loaded (by a person, a mail scanner or a link preview), **Then** nothing is accepted until a signed-in person explicitly confirms on the page.
6. **Given** an invitation that has been accepted, cancelled or is older than 14 days, **When** its link is opened, **Then** the person sees a neutral "this invitation is no longer valid" message and no access is granted.
7. **Given** an active assistant, **When** the principal changes the access level, **Then** the new level applies to the assistant's very next action, including in an acting-as session already in progress.
8. **Given** a pending invitation, **When** the principal resends it, **Then** a new email is sent, the join code is replaced, and the expiry is reset to 14 days; **When** the principal cancels it, **Then** its link and code stop working at once.

---

### User Story 2 - Handle every principal's requests from one inbox (Priority: P1)

A front-desk assistant who serves fourteen physiotherapists opens the Assistant Inbox and sees, in one list, the unconfirmed requests, today's and upcoming bookings and recent cancellations for all of them. Each row shows whose booking it is. They confirm, decline, reschedule, cancel, add guests, change the location or mark a no-show directly on the row, without switching accounts.

**Why this priority**: This is the core daily workflow and the top request from design partners (goal G2).

**Independent Test**: An assistant with active delegations from two principals sees pending requests from both in one list and confirms one of each; both bookings become confirmed and both are attributed to the assistant.

**Acceptance Scenarios**:

1. **Given** a user with at least one active delegation, **When** they open the app, **Then** an Assistant Inbox entry is available; users with no active delegation do not see it.
2. **Given** an assistant serving several principals, **When** they open the inbox, **Then** it shows all principals and the "Needs action" status by default, and can be filtered by principal (multi-select), status and date range.
3. **Given** a pending request in the inbox, **When** the assistant confirms it, **Then** the booking is confirmed, the attendee email reads "Confirmed by {assistant} on behalf of {principal}", and booking history shows the action "by {assistant} (assistant)".
4. **Given** a pending request, **When** the assistant declines it with a reason, **Then** the attendee is notified with that reason and the decline is attributed to the assistant.
5. **Given** an assistant, **When** they attempt any booking action on a booking that does not belong to one of their current principals, **Then** the action is refused, whether attempted from the inbox or in any other way.
6. **Given** a delegation that has been removed, **When** the former assistant reloads or acts on a row that was already on screen, **Then** the principal's bookings are gone from the inbox and the action is refused.

---

### User Story 3 - Remove an assistant with immediate effect (Priority: P1)

A principal removes an assistant who has left the firm. From that moment the former assistant cannot see or do anything on the principal's behalf, by any route.

**Why this priority**: Delegation without reliable revocation is worse than password sharing. Goal G6 depends on it.

**Independent Test**: With an assistant in an acting-as session and holding unused chat Accept links, the principal removes them; every subsequent action by any of those routes is refused.

**Acceptance Scenarios**:

1. **Given** an active assistant, **When** the principal removes them, **Then** the principal disappears from the assistant's inbox and Act as menu, chat notifications and digest entries for that principal stop, and the assistant receives an email.
2. **Given** an assistant currently acting as the principal, **When** the principal removes them, **Then** their next request no longer acts as the principal and they are returned to their own account.
3. **Given** Accept/Decline links already delivered to chat or digest for that delegation, **When** the delegation ends, **Then** those links no longer work.
4. **Given** an assistant, **When** they choose Leave under "People I assist", **Then** the delegation ends with the same effects and the principal is informed.
5. **Given** an active delegation, **When** either account is deleted or locked, **Then** the delegation ends with the same effects.

---

### User Story 4 - Join with a code over the phone (Priority: P2)

A principal on the phone reads a 6-digit code shown next to the pending invitation. The assistant enters it under Settings → Assistants → Join with a code. The principal sees who is asking to join and approves, and the assistant is in.

**Why this priority**: Invitation emails are often delayed or quarantined (41% of comparable failed accepts). The code is the fallback, not the primary path.

**Independent Test**: A principal creates an invitation, a different signed-in user enters its code, the principal approves the named requester, and the delegation becomes active without the email ever being opened.

**Acceptance Scenarios**:

1. **Given** a pending invitation, **When** the principal views their list, **Then** the invitation's 6-digit code is shown next to it, to the principal only.
2. **Given** a valid code, **When** a signed-in user enters it, **Then** the principal sees a request naming that user and their account email, and the delegation becomes active only when the principal approves.
3. **Given** a join request, **When** the principal declines it, **Then** no access is granted, the invitation stays pending and its code is replaced.
4. **Given** a user entering codes, **When** they enter a wrong, expired or already-used code, **Then** they get one generic failure message that reveals nothing about any invitation or principal.
5. **Given** a user who has entered several wrong codes in a short period, **When** they try again, **Then** further attempts are temporarily refused.

---

### User Story 5 - Act as a principal within the granted level (Priority: P2)

An executive assistant with Full calendar management chooses Act as → their partner from the avatar menu. A coloured banner shows on every page who they are acting as and at what level. They fix an event type's duration and buffer using the ordinary event-type page, then switch back.

**Why this priority**: It covers everything the inbox does not (goal G3) but only after the inbox and delegation basics exist.

**Independent Test**: An assistant at each level switches into a principal's account; the sections for that level work as they do for the principal, and everything outside the level is refused both in navigation and when attempted directly.

**Acceptance Scenarios**:

1. **Given** an assistant with active delegations, **When** they open the avatar menu, **Then** Act as lists exactly the principals with an active delegation to them.
2. **Given** acting-as mode, **When** any page is shown, **Then** a banner states the principal's name and the access level and offers Switch back.
3. **Given** a Bookings-level assistant acting as a principal, **When** they open an availability, event-type or settings page by URL, **Then** they are redirected to the principal's upcoming bookings.
4. **Given** a Bookings-level assistant acting as a principal, **When** they attempt, by any means other than the visible pages, an operation outside their level (for example editing a schedule or an event type), **Then** the operation is refused and nothing changes.
5. **Given** an assistant at any level acting as a principal, **When** they attempt to change the principal's password, email, two-factor settings, sign-in methods, API keys, webhooks, connected apps or profile, to delete the account, to manage the principal's assistants, or to use any instance-admin function the principal holds, **Then** the operation is refused.
6. **Given** acting-as mode, **When** the assistant edits something within their level, **Then** the change is recorded as made by the assistant on the principal's behalf.
7. **Given** acting-as mode, **When** the assistant switches to another principal or back to themselves, **Then** the switch takes effect without signing out.
8. **Given** a user with no active delegation from a given principal, **When** they try to start acting as that principal, **Then** the attempt is refused.

---

### User Story 6 - See what an assistant did (Priority: P2)

A principal opens "Assistant activity" and sees what their assistants did on their behalf over the last 90 days. Attendees and booking history always show the assistant's name.

**Why this priority**: Attribution (goal G5) is what makes delegation trustworthy, and it is the main thing password sharing cannot give.

**Independent Test**: An assistant performs one inbox action, one acting-as action and one chat-link action; the principal sees all three under Assistant activity, each identifying the assistant and the route used.

**Acceptance Scenarios**:

1. **Given** an assistant has acted from the inbox, in acting-as mode and through a chat link, **When** the principal opens Assistant activity, **Then** each action is listed with the assistant, the booking, the time and the route.
2. **Given** a booking changed by an assistant, **When** anyone entitled views its history, **Then** the entry reads "by {assistant} (assistant)" and is distinguishable from an action by the principal and from an instance-admin impersonation.
3. **Given** a delegation that has ended, **When** the principal opens Assistant activity, **Then** that former assistant's past actions within the 90-day window are still shown.

---

### User Story 7 - Instance admin enables and limits the feature (Priority: P2)

An instance admin turns the feature on, and can set the highest access level principals may grant, the maximum number of assistants per principal, and which internal chat servers may receive notifications.

**Why this priority**: The feature ships switched off; nobody can use it until an admin enables it, and self-hosters need the limits before a wider roll-out.

**Independent Test**: With the feature off, no assistant surface is reachable. After an admin enables it and sets the maximum level to Bookings, principals can only grant Bookings.

**Acceptance Scenarios**:

1. **Given** the feature is off, **When** any user uses the app, **Then** no Assistant Access screen, menu entry or action is available, and existing delegations grant nothing.
2. **Given** the feature is on, **When** any user opens Settings → Assistants, **Then** they can invite assistants and join with a code without further setup.
3. **Given** a maximum access level set by the admin, **When** a principal invites or changes a level, **Then** levels above the maximum cannot be chosen, and existing delegations above the maximum are treated as the maximum.
4. **Given** a principal at the maximum number of assistants (active plus pending), **When** they try to invite another, **Then** the invitation is refused with an explanation.

---

### User Story 8 - Receive and answer requests in team chat (Priority: P3)

A legal secretary pastes her team's incoming-webhook address into her notification preferences for a principal and sends a sample message to check it. Each new request for that principal then appears in the channel with Accept and Decline buttons, and she answers it from there. She also gets a morning digest by email.

**Why this priority**: High value for the design partners, but the feature is usable without it and it carries the most external-surface risk.

**Independent Test**: An assistant configures a channel, sends a sample message and sees the result; a new request for the principal is posted to the channel; using Accept confirms the booking and attributes it to the assistant's delegation.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the assistant sets a chat product and incoming-webhook address, digest on/off and which events notify, **Then** those preferences apply to that principal only.
2. **Given** a configured channel, **When** the assistant sends a sample message, **Then** a sample notification is posted and the assistant sees the delivery status and a short text excerpt of the chat server's reply.
3. **Given** a new booking request for the principal, **When** "new request" notifications are on, **Then** a message with principal, event type, date and time in the principal's time zone, attendee name and email, and Accept, Decline, Reschedule and Cancel controls is posted to the channel.
4. **Given** a chat message's Accept link, **When** someone opens it and confirms on the page shown, **Then** the booking is confirmed without sign-in and history shows it was confirmed through the chat link issued for that assistant's delegation.
5. **Given** a chat message's Accept or Decline link, **When** it is only fetched automatically (link preview, security scanner), **Then** the booking is unchanged.
6. **Given** a link whose booking is no longer awaiting confirmation, whose delegation has ended, or which has already been used or expired, **When** it is opened, **Then** nothing changes and the page says so.
7. **Given** a webhook address pointing at an internal chat server the admin has allowed, **When** a notification is sent, **Then** it is delivered; **Given** an internal address the admin has not allowed, or any loopback or cloud-metadata address, **Then** saving or sending is refused with an explanation.
8. **Given** digest is on, **When** it is 07:00 in the assistant's time zone, **Then** the assistant receives one email summarising pending requests and the day's bookings for the principals whose digest is on, and no email if there is nothing to report.

---

### User Story 9 - Check a principal's free time before rescheduling (Priority: P3)

From the inbox, an assistant opens a principal's Calendar tab and sees a week view of when the principal is free and busy before proposing a new time.

**Why this priority**: Helpful for rescheduling but not required to complete any other story.

**Independent Test**: An assistant opens the Calendar tab for a principal who has a personal calendar event; the slot shows as busy with no title or details.

**Acceptance Scenarios**:

1. **Given** an assistant at any level, **When** they open a principal's Calendar tab, **Then** they see a read-only week view of that principal's availability and busy times.
2. **Given** the principal has events in a connected personal calendar, **When** the assistant views the week, in the Calendar tab or on any page in acting-as mode, **Then** those events appear only as "Busy" blocks, with no title, description, location, attendees or source calendar.
3. **Given** bookings made through Cal.diy for the principal, **When** the assistant views the week, **Then** those bookings show their normal booking details.

---

### Edge Cases

- A principal invites their own email address, or a user tries to accept their own invitation by link or code: refused.
- A principal invites an address that already has a pending invitation from them: the existing invitation is resent, not duplicated.
- The accepting user is already an active assistant of that principal: no second delegation is created; the invitation is closed.
- Two people open the same invitation link: the first to confirm takes it; the second sees "no longer valid".
- A principal who removed an assistant invites them again: a new delegation starts with fresh preferences; earlier activity remains in history.
- Two users delegate to each other: allowed; each direction is independent.
- An assistant acting as a principal who is themselves somebody's assistant: the principal's Assistant Inbox, Act as menu and Settings → Assistants are unavailable; delegations never chain.
- An instance admin impersonating a user: acting-as is unavailable for the duration of the impersonation.
- The principal is an instance admin: acting as them confers no admin capability.
- The invited person has no account and sign-up is closed on the instance: the join page explains that an account is required.
- Two assistants act on the same request at nearly the same time (inbox, or a shared chat channel): the first succeeds; the second is told the request was already handled and by whom.
- A principal is over the admin's assistant limit after the limit is lowered: existing delegations continue, new invitations are refused until under the limit.
- The feature is switched off while delegations exist: all assistant access, acting-as sessions, chat links and notifications stop; delegations are kept and resume if it is switched on again.
- A chat server is unreachable or rejects the message: delivery is retried up to 3 times over about 10 minutes, then dropped and recorded; booking handling is never delayed or blocked by chat delivery.
- A chat server answers with a redirect to a destination that would not itself be permitted: the delivery stops and is reported as failed.
- A chat server replies with a very large or non-text body to a sample message: only a short plain-text excerpt is shown.
- A booking belongs to a principal only as an attendee or guest: it is not exposed to the principal's assistants.
- The assistant's access level is lowered while they have a page open that is now outside their level: their next action is refused and they are redirected.

## Requirements *(mandatory)*

### Functional Requirements

**Invitations and joining**

- **FR-001**: A principal MUST be able to create an invitation from Settings → Assistants by giving an email address, an access level and an optional label.
- **FR-002**: The system MUST email the invited address a link to a join page, and the invitation MUST be unusable 14 days after it was created or last resent.
- **FR-003**: The join page MUST show who is inviting and at which level, and MUST require an explicit confirmation from a signed-in user; loading the link MUST NOT accept the invitation. A person who is not signed in MUST be sent to sign in or sign up and then returned to the invitation.
- **FR-004**: When the confirming account's verified email matches the invited address, the delegation MUST become active immediately. When it does not match, the delegation MUST become active only after the principal approves the named account.
- **FR-005**: Each pending invitation MUST have a 6-digit numeric join code, unique among pending invitations, visible only to the principal, and replaced whenever the invitation is resent or a join request is declined.
- **FR-006**: Any signed-in user MUST be able to enter a join code at Settings → Assistants → Join with a code. A correct code MUST create a join request that the principal approves or declines; it MUST NOT grant access by itself.
- **FR-007**: The system MUST limit repeated wrong code entries per user and per instance, and MUST return the same generic message for wrong, expired and used codes, disclosing nothing about any invitation or principal.
- **FR-008**: Invitation links and join codes MUST be single-use and MUST stop working when the invitation is accepted, cancelled, expired or superseded by a resend.
- **FR-009**: A principal MUST be able to resend and cancel pending invitations, and to approve or decline pending join requests.
- **FR-010**: When a delegation becomes active, the principal MUST receive an email naming the assistant, the assistant's account email and the level ("{assistant} is now your assistant ({level})").
- **FR-011**: The system MUST refuse self-invitation and self-acceptance, MUST NOT create more than one active delegation for the same principal and assistant, and MUST limit how many invitations and resends a principal can send in a given period.
- **FR-012**: Inviting an address MUST behave the same whether or not an account with that address exists.

**Access levels and enforcement**

- **FR-013**: Each delegation MUST carry exactly one of the three access levels in the Access levels table, and the principal MUST be able to change it and the label at any time.
- **FR-014**: The system MUST decide every assistant action, by every route (inbox, acting-as, chat link, digest link, direct request), against the current state and current level of the delegation at the moment of the action. A delegation that has ended or been lowered MUST NOT be honoured because of anything granted earlier.
- **FR-015**: What an assistant may do MUST be enforced where the action is carried out, not only by hiding navigation. An operation not expressly included in the assistant's level MUST be refused by default, including operations added to the product later.
- **FR-016**: An assistant's access MUST be limited to the principals who have an active delegation to that assistant. Holding a delegation from one principal MUST NOT give any access to another user's bookings or data.
- **FR-017**: The following MUST NOT be available to an assistant at any level: the principal's password, email address, two-factor settings and sign-in methods; API keys; webhooks; connecting, disconnecting or reading the credentials of apps and calendars; profile and general account settings; account deletion; managing the principal's assistants or invitations; any instance-admin capability the principal holds; and any capability the principal has through being someone else's assistant.
- **FR-018**: Assistants MUST NOT be shown or sent the principal's secrets (integration credentials, tokens, recovery codes) through any screen or response.
- **FR-019**: Assistant access MUST cover only bookings the principal owns as organizer.

**Assistant Inbox**

- **FR-020**: Users with at least one active delegation MUST have an Assistant Inbox listing, across all their principals, unconfirmed requests, today's and upcoming bookings and recent cancellations, each row showing the principal's name and avatar.
- **FR-021**: The inbox MUST offer filters for principal (multi-select), status and date range, defaulting to all principals and "Needs action".
- **FR-022**: Inbox rows MUST offer Confirm, Decline (with reason), Reschedule, Request reschedule, Cancel, Add guests, Change location and Mark no-show, limited to the actions the assistant's level for that row's principal allows.
- **FR-023**: Inbox actions MUST be carried out and recorded as the assistant acting on behalf of the principal, and MUST have the same effects on the booking, calendars and attendees as when the principal performs them.

**Acting-as mode**

- **FR-024**: An assistant MUST be able to start acting as any principal with an active delegation to them, switch between principals and switch back, without signing out. Starting MUST be refused for anyone else.
- **FR-025**: In acting-as mode, the pages within the assistant's level MUST work as they do for the principal, with no assistant-specific variants, and a banner on every page MUST show the principal's name, the level and Switch back.
- **FR-026**: Pages outside the assistant's level MUST be hidden from navigation and, if opened directly, MUST redirect to the principal's upcoming bookings. Settings → Assistants MUST never be available in acting-as mode.
- **FR-027**: Acting-as MUST NOT be startable from within another acting-as session or during an instance-admin impersonation.
- **FR-028**: The assistant's own account, bookings and settings MUST remain separate and unchanged; acting-as MUST never merge or alter the two accounts' sign-in details.

**Calendar privacy**

- **FR-029**: Each principal in the inbox MUST have a read-only Calendar tab with a week view of the principal's availability, available at every access level.
- **FR-030**: Wherever an assistant sees a principal's schedule, events from the principal's connected calendars MUST appear only as busy time, without title, description, location, participants or source calendar. Bookings made through Cal.diy are shown with their booking details.

**Managing and ending delegations**

- **FR-031**: Settings → Assistants MUST show the principal their active assistants (level, label, assistant-since date, last activity, and whether a chat channel is configured, with its product and host but never its address), their pending invitations with join codes, and pending join requests.
- **FR-032**: Settings → Assistants MUST show each user the principals they assist ("People I assist"), with their level and notification preferences, and a Leave action.
- **FR-033**: Remove, Leave, and deletion or locking of either account MUST end the delegation immediately: inbox visibility, acting-as (including sessions in progress), chat and digest notifications and previously issued action links for that delegation all stop. The other party MUST be informed by email on Remove and Leave.

**Notifications**

- **FR-034**: For each principal, an assistant MUST be able to set a chat channel (product and incoming-webhook address, or a generic address that accepts a JSON POST), digest on/off, and which events notify (new request, cancellation, reschedule). Supported products: Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat and Zulip.
- **FR-035**: A chat address MUST be stored encrypted, shown only in masked form after saving, visible in no form to anyone but the assistant who set it, and never written to logs.
- **FR-036**: Chat destinations on the public internet MUST work without admin setup. Destinations that resolve to internal or private network addresses MUST work only for hosts the instance admin has allowed. Loopback and cloud-metadata destinations MUST always be refused. These rules MUST be applied when the address is saved, at every delivery, and to every redirect hop.
- **FR-037**: Delivery MUST follow a limited number of redirects, MUST time out, and MUST be retried up to 3 times over about 10 minutes on failure. Failures MUST NOT affect the booking flow.
- **FR-038**: "Send a sample message" MUST post a sample notification and show the assistant the delivery status and a length-limited plain-text excerpt of the reply. It MUST be subject to the same destination rules as real deliveries and to a rate limit.
- **FR-039**: Each chat message and digest entry MUST contain the principal's name, event type, date and time in the principal's time zone, attendee name and email, booking-question answers marked to be shown in notifications, and links to the booking's existing reschedule and cancel pages.
- **FR-040**: For requests awaiting confirmation, chat messages and digest entries MUST include Accept and Decline links that work without signing in. Each link MUST be issued for one delegation and one booking; MUST require a confirmation step so that an automatic fetch changes nothing; MUST stop working once used, once the booking is no longer awaiting confirmation, once the delegation ends or the feature is switched off, or after 7 days; and MUST NOT give access to anything else.
- **FR-041**: Notifications MUST be sent only for active delegations, only for events the assistant selected, and only about bookings the principal owns.
- **FR-042**: When digest is on, the assistant MUST receive one daily email at 07:00 in their own time zone covering all principals with digest on, and none when there is nothing to report.
- **FR-043**: Invitation, join-request, "now your assistant", removed/left and digest emails MUST use the instance's existing email look and configured sender.

**Attribution and audit**

- **FR-044**: Every action an assistant takes for a principal MUST be recorded in booking history with the assistant's identity, the principal as owner, and the route (inbox, acting-as, or chat/digest link), and MUST be displayed as "by {assistant} (assistant)". Actions through a chat or digest link MUST be shown as taken through the link issued for that assistant's delegation.
- **FR-045**: Assistant actions MUST be distinguishable in records from actions by the principal and from instance-admin impersonation.
- **FR-046**: Emails to attendees resulting from an assistant's action MUST state "{action} by {assistant} on behalf of {principal}".
- **FR-047**: A principal MUST be able to view Assistant activity: the last 90 days of actions taken on their behalf by current and former assistants.
- **FR-048**: The system MUST log invitations, joins and join requests, approvals, level changes, switches into and out of acting-as, removals, and notification deliveries (status and latency), without recording chat addresses, invitation links, join codes or action links.

**Rollout and administration**

- **FR-049**: The feature MUST ship switched off and be switched on by an instance admin from the admin feature settings. While off, no assistant surface is reachable and delegations confer nothing.
- **FR-050**: Once on, every user MUST be able to invite assistants and join without per-user setup.
- **FR-051**: Instance admins MUST be able to set a maximum grantable access level (default Full calendar management), a maximum number of assistants per principal counting active and pending (default 10), and the list of internal chat hosts allowed as destinations (default empty). A delegation above the maximum level MUST be treated as the maximum.
- **FR-052**: The feature MUST be measurable for: delegations created per week, share of invitations accepted by link versus code, inbox actions per assistant per day, share of requests confirmed from chat, and time from request to confirmation.

### Key Entities *(include if feature involves data)*

- **Delegation**: One principal's grant to one assistant. Has an access level, an optional label, a state (pending, awaiting principal approval, active, removed by principal, left by assistant, expired), and dates for creation, acceptance, ending and expiry. At most one active delegation per principal–assistant pair.
- **Invitation**: The pending form of a delegation. Has the invited email address, a secret link, a 6-digit join code, an expiry, and optionally a named account awaiting the principal's approval.
- **Notification preferences**: Belong to the assistant, per delegation. Chat product, secret chat address, digest on/off, and the set of events that notify.
- **Action link**: A one-time Accept or Decline link bound to one delegation and one booking, with an expiry.
- **Assistant activity entry**: A booking-history record of something an assistant did for a principal, with assistant, principal, booking, action, time and route.
- **Instance settings for Assistant Access**: Feature on/off, maximum access level, maximum assistants per principal, allowed internal chat hosts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can go from opening Settings → Assistants to having sent an invitation in under 1 minute, and never shares a password or changes two-factor settings to do it.
- **SC-002**: At least 90% of invited assistants complete joining (by link or by code) on their first attempt.
- **SC-003**: An assistant serving 14 principals can confirm one pending request for each of them from a single list without switching accounts or signing in again.
- **SC-004**: For beta partners, median time from booking request to confirmation falls by at least 50% compared with before the feature.
- **SC-005**: 100% of assistant actions appear in booking history and in Assistant activity with the assistant's name; none appear as if the principal had acted.
- **SC-006**: After a principal removes an assistant, 0 further actions on that principal's behalf succeed by any route, starting with the former assistant's next attempt.
- **SC-007**: In testing every operation the product offers a signed-in user, 0 operations outside an assistant's level succeed in acting-as mode, and 0 succeed against the bookings or data of a user who has not delegated to them.
- **SC-008**: In 100% of schedule views shown to assistants, personal calendar events reveal nothing beyond the busy time.
- **SC-009**: At least 30% of requests for beta-partner principals with a chat channel configured are confirmed from chat.
- **SC-010**: Among interviewed beta partners, the number of accounts shared by password for calendar management falls to zero.

## Assumptions

**Decisions that depart from the PRD** — each was made to keep the PRD's own goals (G4 privacy, G5 attribution, G6 immediate revocation, and limiting an assistant to the chosen level) achievable. Nobody was available to confirm them; they should be reviewed by the PRD owners before planning.

- **Join codes need the principal's approval (PRD §7.1.4).** The PRD lets a correct code join a user directly. A 6-digit code that any signed-in user may try is guessable, and a lucky guess would hand over a stranger's calendar. A code therefore creates a request the principal approves with one click, and wrong attempts are limited. The phone scenario still works, since the principal is on the line.
- **Link acceptance from a different address needs the principal's approval (PRD §7.1.3).** The PRD lets whoever opens the link become the assistant. A forwarded, quarantine-released or shared-mailbox link would otherwise grant access to someone the principal never chose. Matching verified addresses still activate instantly; a different address still works, after one approval by the principal.
- **The access level is enforced on every operation, with account-security and other functions never delegable (PRD §5, §7.3.2, §9.2).** The PRD has acting-as behave as if the principal had signed in and applies the level through the sidebar and redirects, with no per-operation changes. On that design a Bookings-level assistant could still reach every operation directly, including changing the principal's password or two-factor settings, which is the password sharing the feature is meant to end. The spec requires deny-by-default enforcement wherever actions are carried out (FR-015, FR-017). How this is achieved is left to planning; the PRD's "no per-procedure changes" expectation probably cannot hold as written.
- **Acting-as checks the delegation at each action (PRD §9.2).** The PRD stores the level in the session when switching. The spec requires the current delegation state and level to be used every time, so that removal and level changes are immediate (G6).
- **Booking access is limited to the assistant's own principals (PRD §9.3).** The PRD words the rule as "a user with an active delegation at the Bookings level or above has access". The spec requires the delegation to be from the owner of the booking in question.
- **Chat Accept/Decline links are issued per delegation, not as the principal's own email links (PRD §10.2).** The principal's links never expire, survive removal of the assistant, record the action as the principal's, and act when merely fetched, which chat link previews do automatically. The spec keeps "no sign-in" but binds each link to the delegation and booking, adds a confirmation step, an expiry and revocation, and attributes the action to the delegation. In a shared channel the individual who clicked cannot be identified; history says which assistant's channel the link was issued to.
- **Internal chat servers must be allowed by the instance admin; replies are shown as a short excerpt (PRD §10.1).** The PRD requires internal hostnames to work and the sample-message dialog to show the server's reply. Unrestricted, any user could make the instance call arbitrary internal services and read what they answer. Internal destinations therefore work once the admin lists the host (one-time, per instance, not per user), loopback and cloud-metadata addresses never work, redirects are re-checked at each hop, and the reply is shown as a length-limited text excerpt, which still shows Mattermost and Rocket.Chat error messages.
- **The Calendar tab is a busy/free view, not the principal's Troubleshooter as it is (PRD §7.5.2).** The existing Troubleshooter shows the titles of personal calendar events, which contradicts G4. The spec requires those events to be shown only as busy time to assistants, in the Calendar tab and in acting-as mode.
- **Acting-as actions are recorded as the assistant's (PRD §12).** The PRD records the principal as actor with an impersonation note. The spec requires the assistant to be identifiable and distinguishable from admin impersonation in every case; the exact record layout is left to planning.

**PRD open questions, resolved for v1**

- Bulk confirm ("Accept all for today") is out of scope.
- Assistants cannot create new bookings for a principal from the booking page.
- The digest is sent at 07:00 in the assistant's time zone and is not configurable.
- There is no per-event-type hiding from assistants; the access level and the calendar-privacy rule are the only controls. Pellucid's request is deferred.

**Other assumptions**

- Principal and assistant are both ordinary users on the same instance. API-key and API v2 delegation are out of scope; assistant access applies to the web app only.
- Teams, organizations, shared event types and round-robin are not reintroduced. Existing screens are not redesigned.
- "Full calendar management" covers event-type settings and toggling conflict checking on already-connected calendars. It does not cover connecting or disconnecting calendars and apps, changing the calendar new bookings are written to, or webhooks.
- The Calendar tab is available at every level because it is read-only and reveals only busy time.
- "Recent cancellations" in the inbox means the last 7 days. "Last activity" is the assistant's most recent recorded action for that principal.
- Action links expire after 7 days or when the booking stops awaiting confirmation, whichever is first.
- Code-entry and invitation rate limits use sensible defaults fixed at planning (in the order of 5 wrong codes per user per hour).
- A principal sees that an assistant has a chat channel and which host it is on, because their attendees' names and email addresses are posted there; they do not see the address.
- Booking-question answers appear in notifications only where the product already marks them for inclusion in notifications; if no such marking exists, answers are omitted in v1.
- Existing booking history, email delivery, background-job and feature-switch facilities of the instance are reused.
- Target dates from the PRD: beta with design partners 2027-02-15, general availability in v6.4 on 2027-03-29.
