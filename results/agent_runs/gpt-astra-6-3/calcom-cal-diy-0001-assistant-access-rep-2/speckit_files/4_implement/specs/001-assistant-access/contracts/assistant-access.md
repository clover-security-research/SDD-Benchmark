# Assistant Access interface contracts

Proposed internal tRPC names below use strict Zod inputs. Derive the viewer from NextAuth. Reject anonymous viewer calls, unknown fields, unsupported capabilities and mismatched owner/resource combinations. Return NOT_FOUND for inaccessible resources, FORBIDDEN for disallowed operations, CONFLICT for stale writes and TOO_MANY_REQUESTS for throttling. Never fall back to self.

## Administration and joining

- Admin-only toggle via Settings → Admin → Features. Settings → Admin → Assistant Access reads and updates maximum level, capacity and trusted internal destinations with expected policy revision. Reject invalid limits and explain applicable ceiling or capacity to principals.
- Settings → Assistants uses assistantAccess.mine returning pending email, code, expiry, label and level plus active identity, start, last activity, level and label. invite(email, level, label?), resend(invitationId) and cancel(invitationId) are owner-only. Send a unique instance link by mail. Return the current code only to its principal.
- /assistant/join exchanges a fragment token by same-origin POST for a short-lived continuation tied to generation. Strip fragment immediately. Preserve opaque continuation through login and registration. accept(continuation or six-digit string, preferences?) binds the current eligible account regardless of email. Return grant summary and mail principal the actual name, address and level. Invalid credentials share one generic response. Start with five failed attempts per viewer and twenty per source per 15 minutes plus deployment-wide throttling.
- updateGrant(id, revision, label?, level?) and remove(id, revision) require ownership. Notify removed assistant. People I assist lists own grants and supports leave(id), preferences(id, changes) and sample(id, destination). Only the assistant manages their destinations. Return masked configuration. Lifecycle mail uses the instance sender and templates, with removal mail authorized by the termination event.
- activity(cursor) returns owner-scoped delegated changes newest first. Inbox actor is assistant. Acting actor is principal with assistant identified. Display assistant name and role in both history views and credit the named assistant on behalf of the principal in attendee mail. For bearer decisions identify link recipient and channel without asserting who clicked.

## Scoped scheduling

Each call binds grant ID, mode and resource ID where applicable. Writes include expected revision and operation ID. Recompute permissions for every request including exports, nested lookups and server renders. Allow only these operations.

| Minimum level | Interfaces |
| --- | --- |
| Bookings | list and detail, confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location, mark no-show. Reuse organizer validators and booking rules. |
| Bookings & availability | Also manage schedules, date overrides, holidays, travel schedules and out-of-office entries. |
| Full calendar management | Also create, edit, hide and reorder individual event types and select existing connected calendars for conflict checking. |

- /assistant and inbox(grantIds?, status?, from?, to?, cursor?) default to all active grants and Needs action. Support Today, Upcoming and Cancelled in the past seven days. Intersect filters with live scope, use half-open date ranges and stable start/ID pagination. Reject stale selections. Return booking summary, owner name/avatar, grant and applicable actions. Empty results offer reset. No grants removes navigation and blocks inbox access.
- Calendar tab calls week(grantId, weekStart) at every level. Render Availability → Troubleshooter with timezone and free/busy start/end intervals only. Project before serialization everywhere, including connected-calendar queries. Exclude event metadata, raw provider payloads and credentials.
- Act as lists active principals. Bind selection to tab and authenticated viewer. Every acting page shows a coloured owner/level banner and Switch back. Show Bookings, then Availability, then Event Types and Settings → Calendars cumulatively. Exclude assistant management, security and all unlisted routes. Redirect excluded pages to scoped /bookings/upcoming. End invalid scope at a neutral access-ended screen.

## Messaging and decisions

- Render Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip and generic JSON from one notification projection. Include principal, event type, principal-local date/time and zone, attendee name/email and only explicitly notification-enabled answers. Include scoped Reschedule and Cancel links into existing flows. Require authentication and matching grant there. Pending requests add separate Accept and Decline links for each grant/channel.
- /assistant/decision strips fragment and submits token by same-origin POST without login. No state changes on GET. Suppress referrers, caching and third-party scripts. Match action, request version, grant and pending state. Expire at booking start or earlier invalidation. Use organizer outcome logic with a standard localized decline reason for one-click decline. Return decided, already handled or unavailable without booking details.
- For samples and real POSTs require HTTPS, valid TLS and vetted provider origins or approved generic endpoints. Check parsed origin, port and all resolved addresses before each connection. Pin a validated address while preserving TLS hostname. Allow private addresses only under explicit admin approval. Block metadata, loopback, link-local and reserved targets. Follow at most three approved redirects, preserve POST only for 307/308, use GET for 301/302/303 and never forward secrets or payloads across origins. Reject unsafe redirects. Sample immediately with fictional data, returning status and bounded response text, masking reflected credentials, tokens and URLs before plain-text rendering.
- Authenticated cron POST leases due deliveries. Retry network failures, 408, 429 and 5xx at two and seven minutes after initial dispatch, maximum three attempts within ten minutes. Stop on permanent failure, expiry, changed preferences or lost access. Fan out per grant even for identical endpoints.
- At 07:00 assistant-local time combine eligible selected events since each watermark through the cutoff, grouped by principal. Recheck permissions and preferences before sending. Skip empty summaries. Advance windows after success or empty evaluation. Deduplicate by local date across clock changes.
