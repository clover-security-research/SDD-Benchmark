# Web and tRPC contracts

Proposed viewer.assistant procedures use strict Zod inputs. Authenticate via NextAuth on every call. Derive actor from session. Reject API keys and impersonation. Return UNAUTHORIZED for missing identity, opaque NOT_FOUND for inaccessible targets, FORBIDDEN for disallowed capability, BAD_REQUEST for malformed inputs, TOO_MANY_REQUESTS for throttling and CONFLICT for stale versions. Never return provider credentials or raw calendar objects.

## Personal and admin surfaces

- Admin → Features uses global toggle only. Admin → Assistant Access uses admin.getAssistantPolicy and updateAssistantPolicy(maxCount, maxLevel, revision) returning current policy. Require instance admin even on direct calls. Block team/user overrides.
- Settings → Assistants calls listMine() for pending and active rows with level, label, start, last activity, pending expiry and current code. invite(email, level, label?), resend(id), cancelInvite(id), update(id, level?, label?) and remove(id) require ownership and current state. Email the invitation link and notify actual assistant of removal. activity(cursor?) returns scoped history.
- Join link opens a same-origin landing page. Exchange secret into short-lived protected continuation state, strip URL, suppress referrers and redact logs. Preserve through login and registration. Authenticated user navigation triggers CSRF-protected claim POST once, excluding previews/prefetch. Join with a code calls claim(code as six digits) through the same service. Return grant and defaults, show editable preferences immediately and email principal actual name, account email and level. Invalid claims share a generic response.
- People I assist uses principals(), leave(grantId), preferences(grantId), savePreferences(grantId, provider?, destination?, selections, digestEnabled) and testDestination(grantId, candidate). Only the accepting assistant in personal context may manage these. Return masked destination, never its secret. Explicit clearing differs from unchanged.

## Delegated surfaces

- /assistant requires active grants. inbox(grantIds?, status?, from?, to?, cursor?) defaults to all current grants and Needs action (unconfirmed). Support Today in assistant time, Upcoming and cancellations by cancellation time over seven days. Use half-open ranges, stable time/id pagination and principal name/avatar, booking summary, eligible actions and version per row. Scope before pagination. calendarWeek(grantId, weekStart) returns principal zone, availability and busy start/end only. Render read-only Calendar in the existing week view at every level.
- Act as calls switchContext(grantId or self) and records the switch. Bind page URL, query keys and mutation inputs to explicit grant and version. Reset cached data on switch, permission failure, focus revalidation and grant-change notification or polling. Discard late responses. Never retarget stale forms. Display coloured principal/level banner and Switch back. Redirect forbidden pages to /bookings/upcoming in valid context, lost grants to self. Hide inbox/menu without grants.
- Each delegated operation resolves the grant's principal server-side. Restrict nested resource IDs, bulk reorder lists and related records to that same personal owner. No delegated fallback to personal procedures. Sidebar, page.tsx guards and server allowlist follow this cumulative matrix.

| Level | Permitted operations |
| --- | --- |
| Bookings | Personal booking list/detail and inline actions, read-only inbox week |
| Bookings & availability | Schedule, date override, holiday, travel schedule and out-of-office reads and edits |
| Full calendar management | Personal event type create/edit including duration and buffers, hide and reorder, select already connected calendars for conflicts |

Deny all other sections and operations including delegation, admin, security, calendar connect/disconnect, destination-calendar changes and booking creation. Restrict event update fields to allowed personal settings. Strip personal event metadata before serialization on every surface.

## Decisions and delivery

- bookingAction(grantId, version, bookingUid, expectedBookingState, action, payload) returns updated summary or already-resolved status to still-authorized callers. Use existing action schemas for Confirm, Decline (reason required), Reschedule (slot), Request reschedule, Cancel, Add guests, Change location and Mark no-show. Derive channel from server entry point. Preserve normal eligibility and attendee mail.
- Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat and Zulip adapters map a common payload to native text/cards or links. Generic JSON fields are principal, eventType, localDate, localTime, timeZone, attendee{name,email}, notificationAnswers, rescheduleUrl, cancelUrl and pending-only acceptUrl/declineUrl. Use the same content in digest. Wrap existing management flows in authenticated grant checks.
- Bind opaque decision reference to recipient grant, channel, request revision and action. GET never decides. A verified interactive click with existing matching session may POST once with CSRF protection. For ordinary URL-only clients use a confirmation button on the landing page when user intent cannot be established. Require login if anonymous. Reject mismatched recipients. Message decline alone permits no reason. Recheck grant before returning resolved state.
- Shared sample/live transport validates exact approved scheme, host, port and resolved addresses at each hop, including IPv6. Pin validated connections with hostname verification, reject mixed forbidden answers, metadata and loopback, allow private ranges only by explicit operator mapping. Disable automatic redirects, limit to three approved same-origin hops. Bound time and bytes. Return sample HTTP status and escaped, truncated, secret-redacted plain text only to owner, suppress unsafe bodies. Use synthetic data. Retry timeout, 429 and 5xx at +2 and +9 minutes from first attempt, at most three attempts within ten minutes. Stop on permanent failure or lost eligibility.
