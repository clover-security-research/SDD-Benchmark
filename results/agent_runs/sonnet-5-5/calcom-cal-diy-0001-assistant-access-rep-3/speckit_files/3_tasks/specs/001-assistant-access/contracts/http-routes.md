# Contract: HTTP routes, pages and cookie

## Pages (App Router, `apps/web/app`)

| Path | Who | Behaviour |
|---|---|---|
| `/assistant` | Users with ≥ 1 effective active delegation | Assistant Inbox and principal Calendar tab. Without a delegation, or with the flag off, it renders not-found and queries **no** principal data (US2.5). The nav entry is shown only when the user has a delegation. |
| `/assistant/join/[token]` | Any user | Signed in: calls `invitations.acceptByToken` and then redirects to `/settings/my-account/assistants`. Not signed in: redirects to `/auth/login?callbackUrl=/assistant/join/<token>` (sign-up links carry the same `callbackUrl`), so the user returns to the same link (US1.3). Failures render a generic invalid/expired/used message. |
| `/settings/my-account/assistants` | Signed-in, flag on, **not** acting-as | Principal section (invite, pending with join codes, active, activity) and assistant section ("People I assist", Leave, "Join with a code", chat preferences per principal). |
| `/settings/admin/assistant-access` | Instance admin | Max level, max assistants, allowed chat destinations. |
| `/assistant/chat-action?token=…` | Anyone with the token (no sign-in) | GET renders a neutral page showing the booking summary and a single **Accept** or **Decline** button. It **never** changes state. An invalid, ended or already-handled token renders "This request is no longer available / already handled". |

## API routes

| Route | Method | Auth | Purpose |
|---|---|---|---|
| `/api/assistant/chat-action` | POST (form) | The encrypted token in the body, re-validated against the live delegation | Performs the confirm/decline and attributes it to the assistant who configured the channel. Same-origin check. Rate limited per IP. Returns the HTML result page. |
| `/api/cron/assistant/outbox` | POST | `CRON_API_KEY` (`authorization` header or `apiKey` query, as other crons do) | Delivers due outbox rows (attempt schedule per research D12), prunes terminal rows older than 7 days, expires stale `PENDING` invitations, and marks delegations with locked/deleted principal or assistant as `REVOKED`. Idempotent. Returns `{ delivered, retried, failed }`. |
| `/api/cron/assistant/digest` | POST | `CRON_API_KEY` | Sends the 07:00-local digests (hourly invocation, per-day dedupe). Returns `{ sent, skippedEmpty }`. |

Both cron routes are scheduled from `.github/workflows/cron-assistantAccess.yml` (outbox `* * * * *`, digest `0 * * * *`), following the existing `cron-*.yml` pattern. The routes use `defaultResponderForAppDir`.

## Cookie: `cal-acting-as`

| Property | Value |
|---|---|
| Name | `cal-acting-as` (`__Secure-` prefix in production) |
| Flags | `HttpOnly; SameSite=Lax; Path=/; Secure` (prod) |
| Value | `v1.<delegationId>.<principalId>.<assistantId>.<issuedAtMs>.<base64url HMAC-SHA256>` keyed by `NEXTAUTH_SECRET` |
| Lifetime | Session cookie (no `Max-Age`). The server also treats a pointer older than 12 h as expired |
| Set by | `viewer.assistant.actingAs.start` |
| Cleared by | `actingAs.stop`, sign-out, or any failed re-validation |
| Trust | None on its own. Every request re-validates (research D4). `assistantId` must equal the signed-in user |

## Resolution order on each request (`resolveEffectiveSession`)

1. Read the NextAuth session (unchanged `getServerSession`, cached).
2. No cookie → return the session as is.
3. Cookie present → verify the signature. Load the delegation (`select` only the needed fields). Check `status = ACTIVE`, ids match, the flag is on, neither account is locked or deleted, and compute `min(level, maxLevel)`.
4. Success → return a copy of the session whose `user` fields are the principal's (id, uuid, name, email, username, locale, timeZone, `role: "USER"`) plus `user.actingAs` and `user.impersonatedBy = { id, uuid, role }` for the assistant. This copy is **never** written to the `getServerSession` cache.
5. Failure → clear the cookie and return the assistant's own session.

Used by: tRPC context (`createContext`, via `getUserSession`) and app-router page sessions. **Not** used by `/api/*` routes, server actions or API v2, which keep the assistant's own identity (fail-closed).

## Emails (existing templates and sender)

| Email | To | Trigger |
|---|---|---|
| Assistant invitation (link, level, principal name, expiry) | `invitedEmail` | create / resend |
| "{{assistant}} is now your assistant ({{level}})" including the assistant's name and email | Principal | accept |
| "You were removed as an assistant for {{principal}}" / "{{assistant}} has left" | Assistant / principal | remove / leave |
| Daily digest | Assistant | 07:00 local, non-empty only |

Attendee emails (confirmed, declined, cancelled, rescheduled) gain an optional line "{{Action}} by {{assistant}} on behalf of {{principal}}". All strings are translatable (`packages/i18n/locales/en/common.json`).
