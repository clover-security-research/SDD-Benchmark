# Assistant Access interfaces

Proposed internal viewer.assistants tRPC procedures use strict Zod inputs. Authenticate through authedProcedure except for the dedicated decision route. Derive requester from the session. Reject impersonated contexts and never accept a caller-supplied actor. No API v2 additions.

## Administration and relationships

| Procedure | Input → result |
|---|---|
| viewer.admin toggleFeatureFlag and assistantPolicy read/update | Global assistant-access flag or maxLevel and maxSeats → effective policy. Instance admins only |
| list | Self only → pending invitations with code and expiry, assistants with avatar, name, level, label, acceptance and last activity or “No activity”, People I assist with effective levels and masked preferences |
| invite | Valid email, permitted level, optional trimmed label → pending summary and six-digit string. Send link only to supplied mailbox |
| resend, cancel, update, remove | Owner grant ID and revision, update accepts level/label only → fresh summary or terminal state |
| claim | Exactly one of link token or six ASCII digits plus optional preferences → active grant and effective level. Notify owner of actual name and level |
| leave, preferences, sample | Assistant's own grant ID plus applicable settings → ended state, masked summary or final HTTP status and bounded redacted text |
| activity | Owner-only cursor → delegated booking actions from rolling 90 days, newest first |
| switch | Active grant ID or self → scoped landing URL and operation record. Resolve from original account on every switch |

Settings → Admin → Features controls rollout. Admin → Assistant Access edits limits. Settings → Assistants hosts Add assistant, Join with a code, People I assist and Assistant activity. Keep invitation secrets out of logs and referrers. Exchange landing token for short-lived HttpOnly same-site continuation before sign-in or registration, restore through a local callback, then confirm claim and preferences. No email equality check. Throttle failed claims by account and IP (initially five per account and thirty per IP per 15 minutes). Return generic unavailable for invalid, self, duplicate or stale claims, TOO_MANY_REQUESTS on throttle, explicit limit errors to owners.

## Calendar work

- Show /assistant only with live grants. inbox accepts optional grant IDs, status set, half-open date range, cursor and bounded page size (default 25, max 100). Default all and Needs action. Use assistant-local today, future upcoming and cancellation timestamp within 30 days. Return authorized booking summaries with principal avatar/name, revision, applicable actions and next cursor. Reject unauthorized filters. No personal or shared bookings.
- week(grantId, weekStart, eventTypeId) returns principal zone, working intervals and busy start/end only. Validate individual ownership. Project before serialization across all calendar views, errors and caches.
- act(grantId, bookingUid, revision, operationId, action, payload) uses a discriminated union of existing booking schemas for confirm, decline with reason, reschedule, request reschedule, cancel, add guests, location and no-show. Reuse eligibility, slot and required-field checks. Return refreshed row or conflict with current authorized state. The inbox stays in self mode.
- Avatar Act as opens scoped Upcoming. Show coloured principal, effective level and Switch back on every acting page. Bookings grants only the above work. Availability adds schedule, override, holiday, travel and out-of-office editing. Full adds create/edit/hide/reorder individual event types and conflict selection among existing owner calendars only. Mirror sections in sidebar. Deny everything else including credentials, delegation, security and admin. Redirect forbidden pages to scoped Upcoming, ended grants to self. Reject forbidden RPCs without resource detail.
- Preserve booking owner. Inbox actor is assistant, acting actor is principal with assistant reference. Both histories render “by Maria Costa (assistant)” using actual snapshot. Attendee mail names action and both parties. Unsigned actor is null, render “Confirmed for Dr. Erik Lund via Maria Costa’s Slack notification” in history and mail.

## Delivery and decisions

POST /api/cron/assistantAccess validates the instance cron secret and leases due IDs. Recheck flag, generation, both users, grant, selected event and channel before each send. Retry network errors, 408, 429 and 5xx at +2 and +10 minutes from first attempt, three total. Record status and elapsed time per attempt. Never roll back bookings.

Render Slack blocks, Google Chat cards, Teams Adaptive Cards, Mattermost and Rocket.Chat markdown attachments, Zulip stream/topic content or generic JSON with principal, eventType, start, end, timeZone, attendee name/email, notification-approved answers and management URLs. Use the same fields in instance-styled digest entries. Wrap existing Reschedule and Cancel links in grant-checked authenticated navigation. Pending entries add Accept and Decline.

Allow only operator-permitted HTTP(S) hosts, ports and resolved addresses, including explicitly approved private destinations. Pin validated addresses, check each of up to three redirects, reject downgrade and never forward credentials across origins. Bound time and response size. Sample uses synthetic data, displays final status and escaped plain text after masking secrets and URLs. Never log raw diagnostics.

Unsigned decision URLs bind one action to one grant, channel, delivery and request revision. Use a non-mutating landing GET and automatic same-origin POST from the clicked page with token in fragment, no session required, no analytics or referrer. Reject invalid or withdrawn capabilities generically. For valid resolved copies report current state only. Use organizer email decision semantics including its default decline reason. Never infer clicker identity. Disable caching and clear fragment immediately.
