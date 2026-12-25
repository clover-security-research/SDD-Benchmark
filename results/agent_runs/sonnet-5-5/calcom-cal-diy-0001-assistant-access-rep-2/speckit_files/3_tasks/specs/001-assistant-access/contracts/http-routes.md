# Contract: HTTP routes and pages

| Route | Method | Auth | Purpose |
|---|---|---|---|
| `/assistants/join/[token]` | GET (page) | Signed-in; signed-out → `/auth/login?callbackUrl=<same url>` (sign-up link preserves callback) | Shows principal name/avatar and level; "Accept" button calls `viewer.assistants.acceptInvitation`. Invalid/expired shows the generic message. |
| `/settings/my-account/assistants` | GET (page) | Signed-in, not acting-as, feature on | Principal and assistant management incl. "Join with a code" dialog |
| `/assistant-inbox` | GET (page) | Signed-in, flag on, ≥1 ACTIVE delegation (checked in `page.tsx`) | Assistant Inbox |
| `/settings/admin/assistant-access` | GET (page) | Admin | Limits and internal destination allow-list |
| `/assistant-action/[token]` | GET (page) | None (token) | **Read-only** confirmation page. Renders booking summary (principal, event type, time in principal's TZ, attendee) and a form with a confirm button (Decline: optional reason). Never mutates. `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`. |
| `/api/assistant-action/[token]` | POST | None (token) | Consumes the link and performs accept/decline. Body: `{ reason? }` (decline only). Same-origin form POST; rejects cross-origin `Origin`. |
| `/api/cron/assistant-digest` | GET/POST | Cron secret (same mechanism as other `/api/cron/*`) | Hourly: send 07:00-local digests; expire stale invitations; purge expired action links/deliveries |

## `/api/assistant-action/[token]` outcomes

| Condition | Result |
|---|---|
| Token unknown, expired, delegation not ACTIVE, feature off, principal/assistant locked | `410`-style page: "This link is no longer valid." No change. |
| Link already used, or booking no longer PENDING (someone else acted) | Page: "This request was already handled." No change. |
| Valid | Atomically `UPDATE AssistantActionLink SET usedAt=now() WHERE groupId=… AND usedAt IS NULL` (affects 0 rows → treated as already handled), then run confirm/decline logic; audit `via: "assistant-chat-link"`, `assistantDelegationId`; attendee email names "an assistant of <principal>" since the clicker is unknown. Page: "Booking confirmed/declined." |

Link tokens are 32 random bytes, base64url, never logged; only the hash is stored. URLs in messages: `${WEBAPP_URL}/assistant-action/<token>`. Reschedule/Cancel links reuse the booking's existing manage pages (`/reschedule/<uid>`, `/booking/<uid>?cancel=true`).

## Rate limits

| Key | Limit |
|---|---|
| `assistantJoin:user:<id>` failures | 5 / 15 min, then 30 min block |
| `assistantJoin:ip:<ip>` failures | 20 / 15 min |
| `assistantSample:user:<id>` | 5 / 10 min |
| `assistantAction:ip:<ip>` (GET+POST on action pages) | 60 / 10 min |
| `assistantInvite:user:<id>` | 20 / hour |
