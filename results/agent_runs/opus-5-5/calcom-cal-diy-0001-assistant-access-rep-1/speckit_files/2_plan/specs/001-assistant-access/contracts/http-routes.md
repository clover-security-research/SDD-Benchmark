# Contract: Pages, HTTP Routes and Cron Jobs

**Implements**: FR-001, FR-008–FR-013, FR-020, FR-021, FR-029, FR-047, FR-051 | **Research**: R1, R6, R9, R14, R16

All new App Router pages live under `apps/web/app/(use-page-wrapper)/...` with their view components in `apps/web/modules/assistant-access/...` (tRPC hooks stay in `apps/web/modules`, never in `packages/features`, per `agents/rules/architecture-features-modules.md`). Permission and flag checks are done in `page.tsx`, never in `layout.tsx`. Every page returns `notFound()` when the `assistant-access` flag is off.

## Pages

| Path | Who | Behaviour | FR |
|------|-----|-----------|----|
| `/settings/my-account/assistants` | Any signed-in user | Two tabs: **My assistants** (principal view: list, invite dialog, approvals, pending codes, activity link, chat-privacy toggle) and **People I assist** (assistant view: list, preferences dialog, Leave, "Join with a code"). Settings nav item "Assistants" under My account. While acting as: denied (policy §2) | FR-015–FR-017, US1, US2, US7 |
| `/settings/my-account/assistants/activity` | Principal | Assistant activity (`principal.activity`) | FR-054 |
| `/assistant-access/invite/[token]` | Anyone | Not signed in → redirect to `/auth/login?callbackUrl=/assistant-access/invite/{token}`. The signup link on the login page keeps the `callbackUrl` (FR-013). Signed in, invalid/expired/used token → generic "This invitation is no longer valid" with no principal info (FR-012). Valid → shows principal name, level and label, plus an **Accept** button. The page `GET` never changes state | FR-008, FR-009, FR-012, FR-013 |
| `/assistant-inbox` | Users with ≥ 1 active delegation | Inbox list with filters (US3). Tab per principal → **Calendar** tab (`calendar.week`). Users without an active delegation → `notFound()`. Top-level nav item visible only to them (FR-029). While acting as: denied | FR-029–FR-035 |
| `/assistant-access/booking-action/[token]` | Signed-in principal or authorized assistant | See [Chat action page](#chat-action-page) | FR-047–FR-050 |
| `/settings/admin/assistant-access` | Instance admins | Max level, max assistants, allowed hostnames and CIDRs (`admin.*`). Linked from the Admin settings nav | FR-003, FR-041 |

### Invitation accept (server action)

`acceptInvitation(token)` is a Next.js server action defined next to the invite page. It is a POST, so it can't be triggered by link previews or prefetch. In one transaction (`SELECT ... FOR UPDATE` on the delegation row) it:

1. Re-validates: flag on, status `PENDING`, not expired, `inviteTokenHash` matches, the caller is not the principal, and the caller is not already the principal's `ACTIVE` assistant.
2. If the caller's primary email or a verified `SecondaryEmail` equals `invitedEmail` (case-insensitive), the status becomes `ACTIVE`. It sets `assistantId`, `assistantUserUuid`, `activePairKey`, `acceptedAt`, clears the token/code fields, creates default preferences, sends the "now your assistant" email to the principal, and redirects to `/settings/my-account/assistants?tab=people-i-assist&prefs={delegationId}` (FR-014: preferences offered).
3. Otherwise the status becomes `AWAITING_APPROVAL` with `requesterId`, `requestedVia = "link"` and `requestedAt`. It emails the principal and redirects to the "Waiting for {principal} to approve" state.

A token used once can't be used again: on activation it is cleared, and on awaiting-approval it stays only so the requester's page can show status. A second, different account opening it sees the generic invalid message.

### Chat action page

`GET /assistant-access/booking-action/[token]`:

| Situation | Result |
|-----------|--------|
| Not signed in | Redirect to login with `callbackUrl` back to this page. No booking information is shown |
| Unknown, expired or used token, or the delegation is no longer `ACTIVE` | Generic "This link is no longer valid" (FR-049) |
| Signed in as neither the principal nor an assistant passing R5 at `BOOKINGS` | Same generic message (no booking information leaks) |
| Booking no longer `PENDING` | "Already {confirmed/declined/cancelled} by {name} on {date}" and nothing else (FR-050) |
| Otherwise | Booking summary (event type, time in the viewer's time zone, attendee per FR-046) and a single **Confirm** or **Decline** button (with optional reason) calling `viewer.assistantAccess.chatAction.perform` |

Response headers: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`.

## HTTP routes

### `POST /api/assistant-access/acting-as`

Switch into a principal, or switch to another principal while already acting as.

- **Auth**: NextAuth session required, plus a same-origin `Origin` header check (CSRF).
- **Body**: `{ "delegationId": number }`.
- **Checks**: flag on. The delegation is `ACTIVE` with `assistantId = session.user.id` (the **session** user, never a principal: FR-026). Neither account is locked.
- **Success** `200 { "redirectTo": "/bookings/upcoming" }` and `Set-Cookie: calcom-acting-as=<delegationId>.<assistantUserId>.<issuedAt>.<hmac>; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=43200`. Logs `assistant_access.acting_as.switch_in`.
- **Errors**: `401` not signed in, `404` no such active delegation for this user (FR-020), `404` flag off.

### `DELETE /api/assistant-access/acting-as`

Switch back. Always allowed with a session. Clears the cookie (`Max-Age=0`), logs `assistant_access.acting_as.switch_out`, returns `200 { "redirectTo": "/assistant-inbox" }`.

### `POST /api/auth/signout` (existing)

Also clears `calcom-acting-as`. The logout handling in `proxy.ts` deletes it next to `next-auth.session-token`.

### Existing routes that adopt the acting-as guard

`/api/cancel`, `/api/book/event`, `/api/book/recurring-event` and `/api/availability/calendar` replace `getServerSession` with `getActingAsAwareSession({ requiredLevel })`. Their level is in [acting-as-policy.md §3](./acting-as-policy.md#3-http-routes-l1--l3). Their request and response formats do not change.

## Cron and tasks

| Job | Trigger | Auth | Behaviour |
|-----|---------|------|-----------|
| `GET /api/cron/assistant-digest` | Every 15 min (`apps/web/vercel.json`; self-hosters schedule it like the other `/api/cron/*` routes) | `CRON_API_KEY` (same pattern as `apps/web/app/api/cron/webhookTriggers/route.ts`) | R16. Returns `{ processed, sent }` |
| `GET /api/cron/assistant-access-maintenance` | Hourly | `CRON_API_KEY` | Expires `PENDING`/`AWAITING_APPROVAL` invitations past `expiresAt` (status `EXPIRED`, codes cleared, requester notified in-app). Deletes `AssistantJoinCodeAttempt` rows > 24 h, `AssistantNotificationDelivery` rows > 30 days, and chat action links 30 days past expiry |
| Task `assistantChatDelivery` | Internal tasker (`/api/tasks/cron`) | n/a | Payload `{ delegationId: number; bookingId: number; kind: "booking_requested" \| "booking_cancelled" \| "booking_rescheduled" }`, `referenceUid = "assistant-delegation:{delegationId}"`, `maxAttempts: 3`, `minRetryIntervalMins: 2`. Re-checks everything at send time (R13) |

Expiry is also checked lazily wherever an invitation is read, so correctness doesn't depend on the cron having run.
