# Contract: Pages and HTTP Routes

**Feature**: `001-assistant-access` | **Design**: [research.md R3, R5, R6, R17, R18, R23](../research.md)

Every page and route below returns `404` when the `assistant-access` flag is off. The exception is `DELETE /api/assistant-access/acting-as`, which always clears the cookie. Permission checks happen in `page.tsx` or the route handler, never in `layout.tsx`.

## New pages (App Router, `apps/web/app/(use-page-wrapper)/…`)

| Path | Auth | Purpose | Behaviour |
|---|---|---|---|
| `/settings/assistants` | Session | Principal's list: active, pending (with code and expiry), awaiting confirmation, expired; Invite dialog | Redirects to `/bookings/upcoming` while acting-as |
| `/settings/assistants/activity` | Session | Assistant activity (90 days) | same |
| `/settings/assistants/people-i-assist` | Session | Assistant's principals, Leave, notification preferences, Send sample | same |
| `/settings/assistants/join` | Session | "Join with a code" form | same |
| `/assistants/join/[token]` | Session (redirects to login otherwise) | Invitation landing | Unauthenticated: `302 /auth/login?callbackUrl=<WEBAPP_URL>/assistants/join/<token>`. Authenticated: shows `previewByToken`; the **Join** button calls `acceptByToken`. GET never changes state. If acting-as, shows "Switch back to join" |
| `/assistant-inbox` | Session | Assistant Inbox (tabs: Inbox, Calendar) | Not an assistant: empty "not an assistant" state (US2-6); refused while acting-as |
| `/assistants/action/[token]` | **Public** | Accept/Decline landing for chat and digest | GET renders `actionLink.preview` with Accept and Decline buttons; **no mutation on GET**; headers `X-Robots-Tag: noindex`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` |
| `/settings/admin/assistant-access` | Admin (`role === ADMIN` checked in `page.tsx`) | Instance settings (research R1) | |

## New HTTP routes (`apps/web/app/api/…`)

### `POST /api/assistant-access/acting-as`

Starts or switches acting-as.

- **Request**: JSON `{ delegationUuid: string, csrfToken: string }`.
- **Checks**, in order:
  1. CSRF token valid.
  2. Session present.
  3. Flag on.
  4. Token has no `impersonatedBy`.
  5. Delegation `ACTIVE` with `assistantId === session.user.id`.
  6. Neither user locked.

  The current acting-as cookie is ignored for authorization, so switching between principals always uses the assistant's own identity.
- **Response 200**: `{ redirectTo: "/bookings/upcoming" }`, plus `Set-Cookie: calcom.acting-as=<encrypted>; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=<session max age>`.
- **Errors**: `400` invalid CSRF; `401` no session; `403 not_an_assistant_of_principal`; `404` flag off.
- **Side effects**: an `AssistantActivityLog` `ACTING_AS_STARTED` row (and `ACTING_AS_ENDED` for the previous principal when switching); the log line `assistant-access.acting-as.switch`.

### `DELETE /api/assistant-access/acting-as`

Switches back. CSRF token in the JSON body.

- **Response 200**: `{ redirectTo: "/bookings/upcoming" }`, plus `Set-Cookie: calcom.acting-as=; Max-Age=0`.
- Logs `ACTING_AS_ENDED` when a valid context was present.

### `GET /api/cron/assistantDigest`

Hourly.

- **Auth**: `authorization: <CRON_API_KEY>` header or `?apiKey=`, the same as `changeTimeZone`. Otherwise `401`.
- **Response 200**: `{ ok: true, digestsSent: number, skippedEmpty: number, expiredInvitations: number, purgedActivity: number }`.
- **Schedule**: `.github/workflows/cron-assistantDigest.yml` (`"0 * * * *"`) and an `apps/web/vercel.json` entry.

## Changes to existing routes and pages

| Route / page | Change |
|---|---|
| `apps/web/proxy.ts` | Matcher extended to page paths. If the `calcom.acting-as` cookie is present and the path is not in the acting-as page prefix allowlist ([acting-as-policy.md](./acting-as-policy.md#page-allowlist)), `302 → /bookings/upcoming`. `/auth/logout` also deletes `calcom.acting-as` |
| `/bookings/[status]`, `/booking/[uid]`, `/reschedule/[uid]`, `/availability*`, `/event-types*`, `/settings/my-account/out-of-office`, `/settings/my-account/calendars` `page.tsx` | Use `getActingAsAwareSession({ requiredLevel })`. If the level is insufficient, `redirect("/bookings/upcoming")` |
| `/api/availability/calendar` | Opts in at FULL (selected calendars) |
| `/api/cancel` | Opts in at BOOKINGS (attribution) |
| Login and signup | No change. `callbackUrl` already round-trips through `getSafeRedirectUrl` (US1-5) |

## Cookie: `calcom.acting-as`

| Property | Value |
|---|---|
| Content | `symmetricEncrypt(JSON.stringify({ v: 1, delegationId: number, assistantId: number, issuedAt: number }), CALENDSO_ENCRYPTION_KEY)` |
| Flags | `HttpOnly`, `Secure` (when `WEBAPP_URL` is https), `SameSite=Lax`, `Path=/` |
| Trust | **None.** It is only a pointer. Every request re-validates it against the DB ([acting-as-policy.md](./acting-as-policy.md#preconditions-checked-on-every-acting-as-request-fr-029)) |
| API v2 | Ignored |
