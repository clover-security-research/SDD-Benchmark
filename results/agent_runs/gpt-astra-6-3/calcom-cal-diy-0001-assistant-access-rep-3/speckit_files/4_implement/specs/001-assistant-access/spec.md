# Feature Specification: Assistant Access

**Feature Branch**: Detached checkout, feature directory `001-assistant-access`  
**Created**: 2026-12-24  
**Status**: Draft based on approved PRD  
**Input**: Assistant Access PRD, 2026-12-04. Delegate calendar work while keeping separate accounts, two-factor authentication and a visible record of who acted.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invite and join (Priority: P1)

A principal gives a secretary limited access by email or reads a code to a lab manager over the phone.

**Why this priority**: Both paths replace password sharing even when email is delayed.

**Independent Test**: Invite two users on one instance. Have one join through a mailbox alias and the other by phone.

**Acceptance Scenarios**:

1. **Given** a signed-out recipient, **When** they open the invitation and sign up or sign in with a different address, **Then** they return to the invitation, join at the selected level and the principal receives their actual account name and level.
2. **Given** a pending invitation, **When** a signed-in user enters its six digits, **Then** the same grant activates and neither the link nor the code can grant access again.

### User Story 2 - Handle a shared queue (Priority: P1)

Reception staff process requests across 14 physiotherapists and check free time before rescheduling.

**Why this priority**: One queue removes repeated account switching.

**Independent Test**: Give one assistant 14 active grants and seed matching bookings plus an unrelated calendar.

**Acceptance Scenarios**:

1. **Given** mixed booking states, **When** the assistant opens the inbox, **Then** only pending requests across those 14 principals appear initially and filters can narrow the list to two selected principals.
2. **Given** a private appointment, **When** reception checks the week and reschedules a booking inline, **Then** only the busy interval is disclosed for that appointment and the attendee sees who rescheduled for whom.
3. **Given** two assistants viewing one request, **When** they submit competing decisions, **Then** only the first valid decision takes effect and the other sees the updated state.

### User Story 3 - Review and end access (Priority: P1)

A principal reviews a secretary's work, reduces permissions and removes them when they leave.

**Why this priority**: Control over existing access is essential from the first invitation.

**Independent Test**: Use an active assistant with open pages, prior activity and a pending notification.

**Acceptance Scenarios**:

1. **Given** an open schedule editor, **When** the principal lowers access to Bookings, **Then** saving a schedule fails immediately while booking work remains available.
2. **Given** an assistant acting for the principal, **When** removed, **Then** the assistant returns to their own account, loses that principal's rows and actions, receives removal email and gets no further deliveries for that grant.
3. **Given** a former assistant, **When** the owner reviews activity, **Then** their booking actions from the past 90 days remain identifiable.

### User Story 4 - Work in a principal's calendar (Priority: P2)

An executive assistant adjusts event duration and buffers using familiar screens.

**Why this priority**: Detailed editing extends the high-volume inbox workflow.

**Independent Test**: Switch between three principals with distinct levels and return to the assistant's calendar.

**Acceptance Scenarios**:

1. **Given** Full calendar management, **When** the assistant edits an event type and switches back, **Then** only the principal's event changes and the banner disappears.
2. **Given** Bookings access, **When** the assistant opens an availability editor directly, **Then** they land on that principal's Upcoming bookings and cannot change availability.
3. **Given** Bookings & availability, **When** the assistant edits a holiday, **Then** the principal sees the change while event type editing remains unavailable.

### User Story 5 - Respond from chat or digest (Priority: P2)

A secretary handles requests in internal Mattermost while another assistant uses a shared Slack channel.

**Why this priority**: Staff can respond where they already coordinate.

**Independent Test**: Configure different preferences for two principals, send samples and compare live deliveries with the next digest.

**Acceptance Scenarios**:

1. **Given** an internal chat destination that redirects, **When** the assistant sends a sample, **Then** the dialog displays the final status and diagnostic response.
2. **Given** a pending request in a shared channel, **When** a recipient accepts without signing in, **Then** the request is confirmed once and history distinguishes the delivery recipient from an authenticated actor.
3. **Given** cancellations disabled for one principal, **When** both principals cancel bookings, **Then** only the other principal's cancellation appears in enabled deliveries.

### User Story 6 - Control rollout (Priority: P1)

An instance admin enables delegation and sets limits for the instance.

**Why this priority**: Each self-hoster controls availability and scope before issuing grants.

**Independent Test**: Start with a fresh instance and configure one Bookings-only assistant per owner.

**Acceptance Scenarios**:

1. **Given** default settings, **When** a regular user opens Assistant Access, **Then** they cannot delegate until an admin enables it.
2. **Given** the configured limits, **When** a principal tries to grant Full or add a second assistant, **Then** the system explains the applicable limit and creates no excess grant.

### Edge Cases

- Simultaneous claims by link and code produce one winner and one activation email. Reject self-delegation, duplicate active pairs and unavailable codes without revealing another invitation's details.
- A code beginning with zero retains all six digits. Repeated unsuccessful attempts are rate limited. Expired, cancelled and replaced invitations cannot activate.
- A stale tab, saved action link or queued retry cannot restore withdrawn rights. Ending one relationship leaves other relationships and personal bookings intact.
- A failed chat delivery never reverses a booking decision. A digest crossing a daylight-saving change runs once per local day.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Assistant Access must start off under Settings → Admin → Features. Only instance admins may enable it for all users or change Settings → Admin → Assistant Access limits. Defaults are Full calendar management and ten assistants per principal.
- **FR-002**: Settings → Assistants → Add assistant must accept an email address, one permitted level and an optional label. Show pending invitations with unique six-digit codes and send a unique invitation link to the supplied address.
- **FR-003**: Any other signed-in user on the instance may claim a pending invitation by opening its link or using Settings → Assistants → Join with a code, regardless of email match. Preserve the link through sign-in or registration. Bind the first successful claimant only and email the principal their name and level.
- **FR-004**: Pending invitations expire 14 days after creation. Allow the principal to cancel or resend while pending. Resending replaces both code and link. Check eligibility and limits at invitation and acceptance.
- **FR-005**: List active assistants with level, label, acceptance date and last activity or “No activity”. Allow the owner to edit level and label or remove access. Allow assistants to leave via People I assist in their own settings.
- **FR-006**: Removal, departure, account lock or deletion on either side must immediately end delegated viewing, changes, switching, outstanding notification actions and future deliveries, including retries. Email removed assistants. Unlocking must not restore ended grants.
- **FR-007**: Enforce the current grant for every delegated view and action, including direct requests and existing sessions. Only the following cumulative permissions apply.

| Level | Permitted work added | Sidebar sections shown |
| --- | --- | --- |
| Bookings | View bookings, confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location and mark no-show | Bookings |
| Bookings & availability | Edit schedules, date overrides, holidays, travel schedules and out-of-office entries | Bookings, Availability |
| Full calendar management | Create, edit, hide and reorder event types and select already connected calendars for conflict checks | Bookings, Availability, Event Types, Settings → Calendars |

- **FR-008**: Show Assistant Inbox at `/assistant` only to users with active grants. Show the principal name and avatar per row. Default to all principals and Needs action. Support multi-select principal, status and date-range filters across requests, today's bookings, upcoming bookings and recent cancellations.
- **FR-009**: Offer all applicable Bookings actions inline as the signed-in assistant without switching. Apply existing booking rules, required fields and state restrictions to the selected principal's booking only.
- **FR-010**: Each principal's Calendar tab must show the same week and free/busy intervals as Availability → Troubleshooter at every level. Across all delegated surfaces, personal calendar conflicts expose timing only. Never disclose their titles, descriptions, participants or locations.
- **FR-011**: The avatar menu must offer Act as for active principals. Reuse existing pages with a coloured banner on every page naming the principal, level and Switch back. Allow switching directly between principals or back to self without signing out.
- **FR-012**: Hide sections outside the level and redirect direct visits to the principal's Bookings → Upcoming. Always exclude Settings → Assistants, further delegation, account security and administration while acting. Switching must never chain through a principal's own grants.
- **FR-013**: At joining and later, assistants must independently select one optional chat destination per principal, daily digest email (on by default) and event selections for new requests, cancellations and reschedules.
- **FR-014**: Support Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON destinations, including shared channels, internal hostnames and private addresses. Protect saved destination secrets. Follow redirects to permitted chat destinations. Send a sample immediately and show the returned status and response body as safe text with secrets obscured.
- **FR-015**: Deliver each selected event to each eligible assistant's configured chat in the channel's native format. Retry transient failures with increasing delays for up to three total attempts over ten minutes. Send the daily digest at 07:00 in the assistant's time zone. Use existing instance email styling and sender for all Assistant Access emails.
- **FR-016**: Each message and digest entry must show principal, event type, date and time in the principal's zone, attendee name and email and only answers marked for notifications. Include existing Reschedule and Cancel management links.
- **FR-017**: Pending requests must also offer one-click Accept and Decline without sign-in, with the same booking outcome as the organizer's email decision. Limit each decision to the indicated request and active grant. Once resolved, further clicks must report the current state without duplicate changes or emails.
- **FR-018**: Preserve the principal as booking owner. Record the assistant as actor for inbox actions and the principal as actor with the actual assistant identified for acting-as actions. Both histories must show “by Maria Costa (assistant)” using the actual name. Attendee emails must identify the action, assistant and principal, for example “Confirmed by Maria Costa on behalf of Dr. Erik Lund”.
- **FR-019**: For unsigned decisions, identify the assistant whose notification was used, the channel and principal in history and attendee emails, without asserting who clicked. Settings → Assistants → Assistant activity must show only the owner's delegated booking history over the last 90 days across all paths.
- **FR-020**: Report weekly delegations created, acceptance split by link versus code, daily inbox actions per assistant, share of requests confirmed through chat and before/after time to confirm. Record invitations, joins, switches, revocations and delivery outcomes including status and elapsed time in Assistant Access operational records without invitation or destination secrets.

### Key Entities *(include if feature involves data)*

- **Principal and assistant** are roles held by separate accounts for one relationship. A user may hold either role in other relationships.
- **Delegation** connects an owner, invited address, optional label and level to a pending invitation and then one accepting account. Track creation, expiry, acceptance and end times. States are pending, active, revoked, left and expired.
- **Notification preferences** belong to one delegation and describe destination, event choices and digest participation.
- **Booking and activity entry** connect the owner's scheduled meeting to the decision, time, responsible account and action source.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 9 of 10 first-time principals issue an invitation in under one minute without sharing credentials or changing two-factor authentication.
- **SC-002**: In a 14-principal trial, reception staff can process every pending request from one list with zero account switches and no unrelated bookings.
- **SC-003**: Beta partners reduce median elapsed time from request to confirmation by at least 50% compared with the preceding equal-length period.
- **SC-004**: In acceptance tests across all three levels, zero private conflict details appear and zero attempted delegated actions or deliveries succeed after removal.
- **SC-005**: Every tested delegated booking change has matching history and, where sent, attendee email attribution. At least 9 of 10 reviewing owners can correctly explain who acted or which shared notification was used.

## Assumptions

- V1 covers individual web accounts only. Bulk confirmation, creating bookings for principals, event-specific hiding and configurable digest times are deferred. Teams, organizations, shared event types, round-robin, programmatic delegation and screen redesigns are excluded.
- Pending invitations reserve capacity. Resend preserves the original expiry. Lowering the count prevents additions without evicting existing assistants. Lowering the level immediately caps effective rights. Disabling the feature suspends all delegated use and deliveries.
- Recent cancellations cover the past 30 days. Last activity means the latest delegated booking action. The inbox week view is read-only even for Bookings assistants and grants no additional editing rights.
- All three event categories start selected. The digest covers selected events since the previous digest or activation. Delivery depends on instance email, reachable chat destinations and existing booking notifications, history and availability information.
- Shared unsigned links establish which assistant's copy was used, never the clicker's identity. This qualifies the PRD's individual attribution goal. Internal chat destinations must be permitted by instance network policy, including after redirects.
- The 90% usability thresholds and median comparison are proposed measurement conventions. Beta starts 2027-02-15 with Northgate, Halvorsen & Bjerke and Lumen. General availability targets v6.4 on 2027-03-29.
