# Contract: Pages and HTTP routes

All paths are in `apps/web`. Page components live in `apps/web/modules/assistant-access/`; `page.tsx` files hold the permission checks. All visible text goes through `t()` with keys added to `packages/i18n/locales/en/common.json`.

## New pages

| Path | Who | Purpose |
|------|-----|---------|
| `/settings/my-account/assistants` | Signed-in user | Tabs: My assistants (list, invite, pending with code, requests), People I assist (level, notification preferences, Leave, Join with a code), Assistant activity. 404 when the feature is off. Redirects to `/bookings/upcoming` in acting-as mode. |
| `/settings/admin/assistant-access` | Instance admin | Maximum level, maximum assistants, allowed internal chat hosts; shows the switch state with a link to the flags page. |
| `/assistant-inbox` | User with ≥1 active delegation | Combined list with filters; per-principal Calendar tab (`?principal=<id>&tab=calendar`). Others are redirected to `/bookings/upcoming`. |
| `/assistant-access/join/[token]` | Anyone with the link | Signed out: redirect to `/auth/login?callbackUrl=<this page>` (sign-up keeps the same return). Signed in: shows inviter and level and a Confirm button. Loading the page accepts nothing. Invalid token: neutral "no longer valid" message. If sign-up is closed, the login page's existing message applies and the join page says an account is required. |
| `/assistant-access/action/[token]` | Anyone with the link, no sign-in | Confirmation page for one Accept or Decline. See below. |

## Start and stop acting-as

`POST /api/assistant-access/acting-as`

- Body: `{ principalId: number }` to start or switch; `{ principalId: null }` to switch back.
- Requires a session and the existing CSRF token check (`validateCsrfToken`).
- Start: runs the resolution in the [delegation policy](./delegation-policy.md). Refused (403 `assistant_access_denied`) when there is no active delegation, when the session is an impersonation, or when the request itself carries `x-cal-on-behalf-of`.
- Success: sets or clears the `cal-acting-as` cookie, writes `ACTING_AS_STARTED` / `ACTING_AS_STOPPED`, responds `{ redirectTo: "/bookings/upcoming" }` (start) or `{ redirectTo: "/assistant-inbox" }` (stop).
- Sign-out clears the cookie.

`GET /api/assistant-access/acting-as?returnTo=<path>`

- Added during implementation: a page render cannot clear cookies, so a page that finds a `cal-acting-as` cookie that no longer resolves sends the browser here.
- Only ever clears a cookie that does not resolve; never starts or switches acting-as. Redirects to `returnTo` when it is a same-site path outside `/api`, otherwise to `/bookings/upcoming`.

## Action links (chat and digest)

`GET /assistant-access/action/[token]`

- Never changes anything, whatever fetches it.
- Valid link: shows principal name, event type, date and time in the principal's time zone, attendee name, and one form with a button ("Confirm booking" or "Decline booking"; decline has an optional reason field, max 500 characters).
- Any link that is unknown, used, expired, revoked, or whose booking is no longer awaiting confirmation: one neutral page stating that the link is no longer valid and, when the booking was already handled, by whom and when (assistant's name or "the organizer").
- Headers: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`.

`POST /api/assistant-access/action`

- Body (form or JSON): `{ token: string, reason?: string }`. The action is taken from the stored link, not from the request.
- Steps, in order: rate limit by IP; look up by token hash; consume with a conditional update (`usedAt` null and not expired); require feature on, delegation `ACTIVE`, booking `PENDING`, `booking.userId` = delegation's principal; void the sibling link; call the same confirm handler as the app with the principal as booking owner and the acting context `{ assistant: delegation's assistant, route: CHAT_LINK | DIGEST_LINK }`.
- Result: redirect (303) to a result page: "Booking confirmed" / "Booking declined", or the neutral "no longer valid" page. No booking data beyond what the confirmation page showed.
- If two requests race, exactly one consumes the link; the other gets the neutral page.
- The link grants nothing else: no session is created and no other route accepts the token.

## Existing routes opened to assistants

All three accept `x-cal-on-behalf-of` (+ `x-cal-assistant-surface`). Without the header they behave exactly as today. With it, they run the policy resolution and, on failure, answer 403 instead of falling back to the caller's own identity.

| Route | Minimum level | Extra checks | Effect |
|-------|---------------|--------------|--------|
| `DELETE /api/cancel` | Bookings | Booking organised by the principal | `handleCancelBooking` runs with the principal as `userId` and the acting context; history and attendee email name the assistant. |
| `POST /api/book/event` with `rescheduleUid` | Bookings | Original booking organised by the principal | Reschedule recorded with the assistant as actor. Without `rescheduleUid` the header is refused (assistants cannot create bookings for a principal in v1). |
| `POST` / `DELETE /api/availability/calendar` | Full calendar management | Calendar belongs to a credential already connected by the principal | Toggles conflict checking. Connecting or disconnecting remains unavailable. |

## Cron

| Route | Schedule | Purpose |
|-------|----------|---------|
| `GET /api/cron/assistant-digest` | Every 15 minutes | Sends the 07:00 digest to assistants whose local time has just passed 07:00 and who have not received today's. Protected by the existing cron API key check. Added to `apps/web/vercel.json`; self-hosters add it to their scheduler like the other cron routes. |
| existing `GET /api/tasks/cleanup` | Daily | Additionally: marks invitations past expiry as `EXPIRED`, deletes expired action links, deletes `AssistantAccessEvent` rows older than 90 days and `AssistantAccessAttempt` rows older than one day. |

## Navigation and shell

| Element | Change |
|---------|--------|
| `proxy.ts` | When `cal-acting-as` is present and the first path segment is a signed-in app section not on the delegable list, redirect to `/bookings/upcoming`. No database access. Not a security control. |
| Side navigation | "Assistant Inbox" item when `status.hasActiveDelegations`. In acting-as mode only the sections for the effective level are shown. |
| User dropdown | "Act as" submenu listing `status.principals`; "Switch back" in acting-as mode. Hidden during impersonation. |
| Banner | Shown on every page in acting-as mode through `useBanners`: "Acting as {principal} · {level}" with Switch back. Uses a colour distinct from the impersonation banner. |
| Settings navigation | "Assistants" under My account when the feature is on; "Assistant access" under Admin. |
| tRPC client | Adds `x-cal-on-behalf-of` from the acting state the page was rendered with; the inbox adds it per row action with surface `inbox`. On `assistant_access_denied` the client refetches `status` and, if acting-as has ended, reloads to the assistant's own account. |

## Emails

All use `BaseEmail` and the instance's configured sender (FR-043).

| Email | To | Trigger | Contains |
|-------|----|---------|----------|
| Invitation | Invited address | invite, resend | Inviter name, level, link to the join page, expiry date. Never the join code. |
| Join request | Principal | link confirm from another address; code entry | Requester name and account email, link to Settings → Assistants |
| Now your assistant | Principal | activation | "{assistant} is now your assistant ({level})", assistant's account email |
| Removed | Assistant | remove | Principal name |
| Left | Principal | leave | Assistant name |
| Daily digest | Assistant | cron | Per principal with digest on: pending requests (with Accept / Decline action links, channel `DIGEST`) and today's bookings, each with the fields in FR-039 |

Attendee emails for confirm, decline, cancel, reschedule, request reschedule, location change and added guests gain one line when the action was taken by an assistant: "{action} by {assistant} on behalf of {principal}".
