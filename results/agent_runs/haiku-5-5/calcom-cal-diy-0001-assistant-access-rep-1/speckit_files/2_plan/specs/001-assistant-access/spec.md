# Feature Specification: Assistant Access

**Feature Branch**: `001-assistant-access` (directory name; no branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Assistant Access — let someone else run your calendar" (full PRD supplied with the `/speckit-specify` invocation; approved for build, beta 2027-02-15, GA in v6.4 on 2027-03-29)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Principal delegates bookings to an assistant (Priority: P1)

A principal (a lawyer, physiotherapist, lab PI or partner) invites an assistant by email, chooses the "Bookings" access level, and the assistant can start confirming and managing the principal's booking requests the same day. No password is shared and two-factor authentication stays on.

**Why this priority**: This is the core value: it replaces password sharing, which is the risky behaviour the feature exists to remove, and it is the minimum that makes the feature useful.

**Independent Test**: A principal invites an assistant with the Bookings level. The assistant accepts the invitation while signed in, and then sees and confirms one of the principal's pending requests, without ever signing in as the principal.

**Acceptance Scenarios**:

1. **Given** a principal on Settings → Assistants, **When** they enter an assistant's email, choose "Bookings" and submit, **Then** a pending invitation is created, the invitation email is sent, and the invitation appears in their list with a 6-digit join code.
2. **Given** a signed-in user who opens the invitation link, **When** they accept it, **Then** the invitation becomes an active delegation at the Bookings level, and the principal receives an email saying the assistant has joined at that level.
3. **Given** an active Bookings-level delegation, **When** the assistant opens the Assistant Inbox, **Then** the principal's pending requests are listed and the assistant can confirm one of them.
4. **Given** an active Bookings-level delegation, **When** the assistant tries to open a page outside the Bookings level directly by URL, **Then** they are redirected to the principal's Bookings → Upcoming.

---

### User Story 2 - Assistant joins with a code when the email does not arrive (Priority: P1)

A lab manager is on the phone with a newly arrived postdoc whose university email is delayed by hours. The principal reads the 6-digit join code from the invitation list, and the postdoc enters it at Settings → Assistants → Join with a code while signed in, and is in.

**Why this priority**: Email delivery to new users is unreliable on many instances (41% of comparable invite failures were spam or quarantine). Without a code path, the feature fails for a large share of the target firms.

**Independent Test**: With a pending invitation whose email is never opened, a signed-in user enters the join code and becomes an active assistant at the invited level.

**Acceptance Scenarios**:

1. **Given** a pending invitation with join code `482913`, **When** a signed-in user enters that code, **Then** they become an active assistant of that principal at the invited access level.
2. **Given** a signed-in user enters a wrong code repeatedly, **When** the failed attempt limit is reached, **Then** further attempts are refused for a cooling-off period and no delegation is created.
3. **Given** a code for an invitation that has been cancelled, accepted or expired, **When** someone enters it, **Then** it is rejected with a clear message and nothing changes.

---

### User Story 3 - Front-desk assistant handles many principals from one list (Priority: P1)

A front-desk assistant at a 14-physiotherapist clinic sees every physiotherapist's pending requests in one list, filters to the ones that need action, and accepts them inline, without logging in and out fourteen times.

**Why this priority**: This is the headline ask from the design partner group and is what distinguishes this feature from simply sharing a login.

**Independent Test**: An assistant with active delegations to three principals sees pending requests from all three in one list, filtered by principal and by "Needs action", and confirms one request without switching accounts.

**Acceptance Scenarios**:

1. **Given** an assistant with active delegations to several principals, **When** they open the Assistant Inbox, **Then** requests, today's and upcoming bookings and recent cancellations for all of those principals are listed, each row showing the principal's name and avatar.
2. **Given** the default filter, **When** the inbox loads, **Then** all principals are included and the status filter is "Needs action".
3. **Given** a pending request on a row, **When** the assistant selects Confirm, **Then** the booking is confirmed without the assistant changing accounts, and the row updates.
4. **Given** a row for a principal at the Bookings level, **When** the row is shown, **Then** only actions allowed at that level are offered (for example, Confirm, Decline, Reschedule, Cancel, Mark no-show), not event-type or availability actions.

---

### User Story 4 - Assistant accepts requests from the team chat (Priority: P2)

A legal secretary gets each new booking request in the firm's internal Mattermost channel, with the attendee's details, and accepts or declines it from the message without signing in to Cal.diy.

**Why this priority**: Two of the three design partners live in chat. It turns the feature from "a place to check" into "a place where work arrives", but it depends on the delegation and inbox work in Stories 1 and 3.

**Independent Test**: An assistant configures a chat channel URL, sends a sample message and sees the response; then a new request for the principal arrives in the channel, and Accept from the message confirms the booking.

**Acceptance Scenarios**:

1. **Given** an assistant has set a chat channel for a principal, **When** they choose Send a sample message, **Then** a sample is posted immediately and the dialog shows the HTTP status and the response body from the chat server.
2. **Given** an assistant has enabled "new request" notifications for a principal, **When** a booking request for that principal is created, **Then** a message is posted to the assistant's chat channel with the principal name, event type, date and time in the principal's time zone, the attendee's name and email, and Accept, Decline, Reschedule and Cancel links.
3. **Given** a chat message's Accept link is clicked by someone not signed in, **When** the request is still pending, **Then** the booking is confirmed exactly as if the principal had clicked Accept in their own confirmation email.
4. **Given** a request has already been handled, **When** someone clicks Accept on its message, **Then** they see that the request has already been handled and nothing changes.
5. **Given** several assistants share one channel for a front desk, **When** a request arrives, **Then** every assistant who opted in to that event type of notification receives the message, and the first action taken on the request wins.

---

### User Story 5 - Principal's EA switches into the partner's account (Priority: P2)

An executive assistant with Full calendar management access switches into the partner's account to change an event type's duration and buffer, and then switches back to their own account, without signing out.

**Why this priority**: Acting-as mode lets the assistant use the existing product, instead of a reduced copy. It is valuable for Full-level assistants, but Bookings-level assistants can use the inbox without it.

**Independent Test**: An assistant with a Full-level delegation switches into the principal's account, edits an event type, switches back, and the edit is recorded as made by the assistant on the principal's behalf.

**Acceptance Scenarios**:

1. **Given** an assistant with an active delegation, **When** they choose Act as → the principal from the avatar menu, **Then** a banner appears at the top of every page showing the principal's name, the access level and a Switch back control.
2. **Given** acting-as mode at Full level, **When** the assistant opens Event Types and edits a duration, **Then** the change is saved to the principal's event type using the same screens the principal uses.
3. **Given** acting-as mode, **When** the assistant selects Switch back, **Then** they return to their own account without signing out.
4. **Given** an assistant with no active delegation from a given user, **When** they try to act as that user, **Then** the action is refused.

---

### User Story 6 - Principal reviews assistant activity (Priority: P3)

A principal opens Assistant activity in Settings → Assistants and sees what each assistant did in the last 90 days: confirmations, cancellations and changes, with the assistant named as the one who acted.

**Why this priority**: It builds trust and makes accountability visible, but the feature works without it.

**Independent Test**: After an assistant confirms two bookings and cancels one in acting-as or inbox mode, the principal's activity view lists those three actions with the assistant's name.

**Acceptance Scenarios**:

1. **Given** an assistant has acted on a principal's bookings in the last 90 days, **When** the principal opens Assistant activity, **Then** each action is listed with the assistant's name and the action's time.
2. **Given** an action older than 90 days, **When** the principal opens Assistant activity, **Then** it is not listed.

---

### User Story 7 - Principal removes an assistant who has left (Priority: P2)

A principal removes an assistant who has left the firm. The assistant loses access immediately: the principal disappears from their inbox and Act as menu, chat notifications and the daily digest stop, and the assistant receives an email.

**Why this priority**: Revocation is a security property. A departing employee must not keep access.

**Independent Test**: An assistant is viewing the inbox and is in acting-as mode for a principal. The principal removes them. The assistant's next request for that principal's data or actions is refused, and the principal no longer appears in their inbox or Act as menu.

**Acceptance Scenarios**:

1. **Given** an active delegation, **When** the principal selects Remove and confirms, **Then** the delegation is revoked, the assistant is emailed, and the principal is removed from the assistant's inbox and Act as menu.
2. **Given** an assistant currently acting as the principal, **When** the delegation is removed, **Then** the assistant's next request made in acting-as mode is refused and they are returned to their own account.
3. **Given** a removed delegation with a chat channel configured, **When** a new booking request arrives for the principal, **Then** no message is sent to that channel.

---

### Edge Cases

- **Invitation opened by someone other than the invited address** (e.g. a personal address, firm alias or shared front-desk mailbox): accepted, because the link is the invitation. The principal sees the accepting account's name in the notification email, so they can spot an unexpected acceptance.
- **Invitation to an address with no account yet**: the link sends the visitor to sign up and then returns them to the invitation.
- **Invitation used after expiry (14 days), cancellation or prior acceptance**: rejected with a clear message; no delegation is created.
- **Principal invites their own account**: refused.
- **Principal invites someone who is already an active assistant**: refused with a message that the person already has access; the principal can change their level instead.
- **Second pending invitation to the same address**: refused; the principal is offered Resend.
- **Assistant limit reached** (default 10 per principal, counting active and pending): new invitations are refused with a message naming the limit.
- **Principal lowers their own level while the assistant is viewing the inbox**: action buttons disappear on the next load, and any action submitted for a now-disallowed level is refused.
- **Instance admin lowers the maximum allowed level below an existing delegation's level**: existing delegations above the new maximum are reduced to the maximum; the principal and assistant are emailed.
- **Assistant opens a disallowed page through a stored link or the browser back button**: redirected to Bookings → Upcoming, as for direct URL access.
- **Assistant acting as a principal opens Settings → Assistants**: not shown; delegation management is only available from the assistant's own account.
- **Principal's account is deleted or locked**: all of that principal's delegations end; their assistants lose access and are not emailed beyond the standard removal email.
- **Assistant's account is deleted or locked**: the delegation ends; the principal's Assistant activity keeps the historical entries.
- **Chat server unreachable, returns a redirect (301/307), or returns an error**: redirects are followed; a failed delivery is retried, and after the retries the failure is recorded and shown to the assistant in their channel settings with the last status code.
- **Chat server accepts the request but reports a misconfigured channel only in the response body**: treated as a failure and the body is shown in the sample message result.
- **Accept link clicked after the request was declined or cancelled**: shows that the request is no longer pending.
- **Request arrives when the assistant has disabled "new request" notifications for that principal**: no message is sent; the request still appears in the inbox.
- **Feature flag turned off after delegations exist**: the Assistant Inbox, acting-as mode and notifications stop; delegations are kept and become active again if the flag is turned back on.
- **Assistant is also a principal** (manages their own delegations and has assistants): the two roles are independent. While acting as another principal they cannot invite or remove assistants.
- **Join code guessed by repeated attempts**: refused after the failed-attempt limit, with a cooling-off period.

## Requirements *(mandatory)*

### Functional Requirements

**Inviting and joining**

- **FR-001**: A principal MUST be able to invite an assistant from Settings → Assistants by entering an email address, choosing an access level and optionally adding a label.
- **FR-002**: Each pending invitation MUST have a unique invitation link and a 6-digit numeric join code that is unique among pending invitations.
- **FR-003**: Any signed-in user who opens an invitation link MUST be able to accept it, regardless of whether their account's address matches the invited address.
- **FR-004**: A visitor who opens an invitation link without being signed in MUST be taken to sign in or sign up and then returned to the same link.
- **FR-005**: Any signed-in user MUST be able to enter a join code at Settings → Assistants → Join with a code to accept the invitation that code belongs to.
- **FR-006**: Join-code entry MUST be limited in the number of failed attempts per user within a time window, and MUST refuse further attempts during a cooling-off period.
- **FR-007**: Invitations MUST expire 14 days after they are created or last resent. Expired invitations MUST NOT be accepted by link or code.
- **FR-008**: A principal MUST be able to resend a pending invitation (which issues a new join code and restarts the 14-day period) or cancel it.
- **FR-009**: When an invitation is accepted, the principal MUST receive an email stating that the named assistant has joined at the granted access level.
- **FR-010**: A principal MUST NOT be able to invite their own account, to invite an address that is already an active assistant, or to create a second pending invitation to the same address.
- **FR-011**: The number of active and pending assistants per principal MUST be limited to a maximum set by the instance administrator (default 10).
- **FR-012**: On accepting an invitation, the assistant MUST be able to set their notification preferences for that principal: chat channel, daily digest on or off, and which events notify them (new request, cancellation, reschedule).

**Access levels**

- **FR-013**: The system MUST offer three access levels: Bookings, Bookings & availability, and Full calendar management. Each higher level includes everything in the lower levels.
- **FR-014**: At the Bookings level, an assistant MUST be able to view the principal's bookings, confirm or decline requests, reschedule, cancel, request reschedule, add guests, change location and mark no-shows.
- **FR-015**: At the Bookings & availability level, an assistant MUST additionally be able to edit schedules, date overrides, holidays, travel schedules and out-of-office entries.
- **FR-016**: At the Full calendar management level, an assistant MUST additionally be able to create, edit, hide and reorder event types, and choose which connected calendars are checked for conflicts.
- **FR-017**: A principal MUST be able to change an assistant's access level at any time, and the change MUST take effect for the assistant's next action.
- **FR-018**: The instance administrator MUST be able to set the highest access level a principal may grant (default: Full calendar management).

**Assistant Inbox**

- **FR-019**: Any user with at least one active delegation MUST see an Assistant Inbox page.
- **FR-020**: The Assistant Inbox MUST list, for every principal the assistant serves: unconfirmed requests, today's and upcoming bookings, and recent cancellations. Each row MUST show the principal's name and avatar.
- **FR-021**: The Assistant Inbox MUST offer filters for principal (multi-select), status and date range. By default it MUST show all principals and the "Needs action" status.
- **FR-022**: Row actions MUST be performed inline without the assistant switching accounts. Only the actions allowed at the row principal's access level MUST be offered.
- **FR-023**: Inbox actions MUST be recorded as performed by the assistant, and the attendee emails they trigger MUST name the assistant and the principal (for example, "Confirmed by Maria Costa on behalf of Dr. Erik Lund").
- **FR-024**: The Assistant Inbox MUST list only principals with an active delegation to the assistant.
- **FR-025**: Each principal in the Assistant Inbox MUST have a Calendar tab showing a week view of the principal's busy and free time, so the assistant can see availability before proposing a reschedule. The tab MUST NOT show titles, attendee names or other details of busy blocks, consistent with how availability is shown to other people.

**Acting-as mode**

- **FR-026**: An assistant MUST be able to switch into acting-as mode for any principal with an active delegation to them, from the avatar menu.
- **FR-027**: While acting as a principal, every page allowed at the delegation's access level MUST work as it does for the principal, using the same screens, with no assistant-specific variants.
- **FR-028**: Pages outside the delegation's access level MUST be hidden from navigation, and opening one directly by URL MUST redirect to the principal's Bookings → Upcoming.
- **FR-029**: Settings → Assistants MUST NOT be shown in acting-as mode, and an assistant acting as a principal MUST NOT be able to invite, change or remove any assistant.
- **FR-030**: While in acting-as mode, a banner MUST appear at the top of every page showing the principal's name, the access level and a Switch back control.
- **FR-031**: An assistant MUST be able to switch between principals, or back to their own account, without signing out.
- **FR-032**: Any change made in acting-as mode MUST be recorded in booking history as performed by the assistant on behalf of the principal.
- **FR-033**: An attempt to act as a user with no active delegation to the assistant MUST be refused.

**Managing and revoking**

- **FR-034**: Settings → Assistants (principal side) MUST list active assistants with their access level, label, "assistant since" date and last activity, and MUST list pending invitations with their join codes.
- **FR-035**: A principal MUST be able to change an assistant's access level, edit the label, or remove the assistant.
- **FR-036**: Removing an assistant MUST end their access immediately: the principal MUST disappear from their inbox and Act as menu, chat notifications and the digest for that principal MUST stop, any in-progress acting-as session MUST lose access on its next request, and the assistant MUST receive an email.
- **FR-037**: An assistant MUST be able to leave a delegation from their own Settings → Assistants page ("People I assist"). The principal MUST receive an email when this happens.
- **FR-038**: Deleting or locking either the principal's or the assistant's account MUST end the delegation.

**Chat notifications**

- **FR-039**: Booking requested, cancelled and rescheduled events for a principal MUST trigger a notification to each active assistant who has opted in to that event type of notification, through their chat channel and, when enabled, the daily digest.
- **FR-040**: The system MUST support these chat channel types: Slack, Google Chat, Microsoft Teams (the chat product's incoming webhook, not a Cal.diy team), Mattermost, Rocket.Chat, Zulip, and a generic JSON endpoint.
- **FR-041**: An assistant MUST be able to configure a channel by pasting an incoming-webhook URL. The URL MUST be stored encrypted and MUST NOT be displayed in full after it is saved.
- **FR-042**: Channel URLs on internal networks and with internal hostnames MUST be usable, because many self-hosted chat servers are reachable only from the office network.
- **FR-043**: Delivery MUST follow HTTP redirects.
- **FR-044**: The assistant MUST be able to send a sample message on demand. The result MUST show the HTTP status and the response body returned by the chat server.
- **FR-045**: A failed delivery MUST be retried up to 3 times over 10 minutes with increasing waits. After the final failure the failure MUST be recorded and shown to the assistant with the last status.
- **FR-046**: Each message MUST contain the principal's name, the event type, the date and time in the principal's time zone, the attendee's name and email, and any booking-question answers marked to show in notifications.
- **FR-047**: For requests that need confirmation, each message MUST carry Accept and Decline actions that work without signing in. They MUST behave exactly as the principal's own confirmation email links do.
- **FR-048**: Each message MUST carry Reschedule and Cancel links to the booking's existing pages.
- **FR-049**: Several assistants MAY share one chat channel. Each assistant with notifications enabled for an event MUST receive a message, and whichever action is taken first wins.

**Daily digest and email**

- **FR-050**: An assistant with the digest enabled MUST receive one daily digest at 07:00 in their own time zone, covering all principals they serve, with the same content as chat messages.
- **FR-051**: The system MUST send email for: invitation, "now your assistant" (to the principal), removal (to the assistant), leaving (to the principal), and the daily digest. These MUST use the instance's existing email templates and sender.

**Audit, activity and operations**

- **FR-052**: Booking history MUST show "by [assistant name] (assistant)" for every action an assistant took, whether through the inbox or acting-as mode.
- **FR-053**: Assistant activity in Settings → Assistants MUST show, for the last 90 days, booking-history entries where the actor or the impersonating user is one of the principal's assistants.
- **FR-054**: The system MUST log invitation, join, acting-as switch, revocation, and notification delivery events, including delivery status and latency, under a dedicated log category.
- **FR-055**: The feature MUST be controlled by an instance-level feature flag, off by default, managed by instance administrators. When the flag is off, no assistant features are shown, and existing delegations are kept but inactive.
- **FR-056**: The instance administrator MUST be able to set a maximum number of assistants per principal and a maximum access level principals may grant.

### Key Entities

- **Assistant Delegation**: One grant from a principal to an assistant, or a pending invitation. Has an access level, an optional label, a status (pending, active, revoked, left, expired), the invitation's address, link and join code, the expiry date, the notification preferences, and the chat channel setting. One active delegation per principal–assistant pair.
- **Principal**: The user who owns the calendar and event types. Can have many assistants.
- **Assistant**: A regular user on the same instance who may serve one or many principals. Keeps their own account, bookings and settings.
- **Chat Channel Setting**: For one delegation, the channel type and the encrypted incoming-webhook address, plus the last delivery status.
- **Booking** and **Booking History Entry** (existing): The actions an assistant takes are recorded against these, naming the assistant as the actor, with the principal as owner.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A principal can invite an assistant with a chosen access level in under 1 minute, from opening Settings → Assistants to the invitation being sent.
- **SC-002**: An assistant can join a principal using the join code within 2 minutes of receiving it from the principal, without any email being delivered.
- **SC-003**: An assistant serving 14 principals sees all of their pending requests in one list and confirms one of them without changing accounts.
- **SC-004**: 100% of actions attempted by an assistant after their access is removed are refused, and the principal is no longer listed in their inbox or Act as menu once the removal is confirmed.
- **SC-005**: 100% of changes made by an assistant (through the inbox or acting-as mode) name the assistant in booking history, and attendee emails for inbox confirmations name both the assistant and the principal.
- **SC-006**: In the Calendar tab, no busy block shows a title, attendee name or other details to the assistant.
- **SC-007**: 95% of chat notifications for new requests reach the configured channel within 1 minute, when the chat server is reachable.
- **SC-008**: The median time from a request being made to it being confirmed falls by at least 50% for beta design partners after the feature is in use, compared with the period before.
- **SC-009**: Join-code guessing is limited: no more than 5 failed attempts per user per 15-minute window are processed before a cooling-off period applies.

## Assumptions

The following decisions were made without a stakeholder answer, as instructed for this run. Each one resolves an open question in the PRD (§14) or fills a gap the PRD did not cover.

**Out of scope for v1 (PRD non-goals)**

- Re-introducing Teams, organisations, shared event types or round-robin.
- Assistants creating new bookings for a principal from the principal's booking page.
- API v2 or API-key based delegation. Assistant Access is a web-app feature.
- Redesigning existing screens. Acting-as mode reuses every existing page as it is.

**Resolutions of the PRD's open questions (§14)**

- **Bulk confirm ("Accept all for today")**: Out of scope for v1, as the PRD states. Northgate's request is recorded for v1.x. Per-row confirmation is the v1 behaviour.
- **Assistants booking new meetings for a principal (v2 question)**: Out of scope for v1, as the PRD's non-goals state. No booking-page changes are included.
- **Digest time**: Fixed at 07:00 in the assistant's own time zone for v1. Per-assistant configuration is deferred, since the PRD's stated default is acceptable and this keeps the settings surface smaller.
- **Principal-side hiding of event types from assistants (Pellucid)**: Not in v1. The three access levels are treated as sufficient. The Pellucid need is recorded as a candidate for a later release.

**Interpretations and defaults**

- **Who can accept an invitation**: The link and the join code are bearer invitations. Whoever presents a valid link or code while signed in is accepted, which is what the PRD's 27% "different address" finding requires. The principal is told by email who accepted.
- **Invitation to a non-user address**: Allowed. The visitor is taken through sign-up and then back to the invitation.
- **Resend**: Issues a new join code and restarts the 14-day window. Only one pending invitation per address per principal exists at a time.
- **Join-code limits**: The PRD did not give numbers. This spec sets 5 failed attempts per user per 15 minutes, followed by a 15-minute cooling-off period. These are reasonable defaults that can be tuned.
- **Assistant limit**: Counts active and pending delegations. Default 10 per principal, configurable by the instance administrator.
- **Access-level ceiling reduced by an administrator**: Existing delegations above the new ceiling are reduced to it, and both parties are emailed.
- **Leave notification**: The principal is emailed when an assistant leaves. The PRD asked for removal emails but was silent on leaving, so this symmetric choice is recorded here.
- **Calendar tab (PRD §7.5)**: The PRD says the tab opens the principal's Troubleshooter week view. That view can show event details, which conflicts with G4 (principal's personal calendar stays private) and with the "busy only" rule. This spec therefore requires busy/free time only (FR-025, SC-006). This is a deliberate departure from the PRD's wording; the Troubleshooter view itself is unchanged for the principal.
- **Bookings are visible at the Bookings level**: Booking details (attendee names, event types) are visible to the assistant at all levels, because the Bookings level exists to manage them. G4's privacy rule applies to busy blocks from connected calendars, not to bookings that the assistant is authorised to manage.
- **Assistant Inbox placement**: It belongs to the assistant's own account. It is not one of the acting-as sections, so it is not offered while acting as a principal.
- **Nested roles**: An assistant who is also a principal keeps separate roles. Acting as another principal does not grant the power to manage delegations (FR-029).
- **Concurrent actions on a shared request**: The first action wins. Later actions see that the request has already been handled.
- **Feature flag off**: Delegations are kept but inactive, so turning the flag back on restores them.
- **Notification and sign-in for chat links**: The Accept and Decline links are the same token-based links the principal's own confirmation emails use. They act as the principal's confirmation, which the PRD requires, so the link itself is the credential. Its lifetime and single-use behaviour follow the existing confirmation link.

**Security and operational notes (for review at design sign-off)**

- **Internal chat servers and outbound requests**: The PRD requires internal hostnames and addresses to work. This means the server will send requests to addresses on the instance's own network. Because the instance administrator and the assistant are trusted parties of the same deployment, this is accepted. The design should still restrict this to channel URLs that an assistant has configured, and must not allow other outbound targets through this path.
- **Stored channel URLs**: Incoming-webhook URLs are secrets. They are encrypted at rest and not shown in full after saving (FR-041).
- **"Microsoft Teams" channel**: This means the Microsoft Teams chat product's incoming webhook. It is not the removed Cal.diy Teams feature (organisations, shared event types, round-robin), which stays out of scope.
- **Per-principal chat channel vs. shared channel**: Each delegation has one chat channel setting. Several assistants may point to the same channel (Northgate's #reception), and each receives its own message (FR-049).

**Dependencies on existing behaviour**

- The existing booking-request confirmation links, reschedule and cancel pages, booking history, availability sharing rules, feature flag mechanism, email templates and the instance's email sender are reused unchanged.
- Existing pages are reused without redesign. Only the navigation, the acting-as banner, the Assistant Inbox, and the Settings → Assistants page are new.
