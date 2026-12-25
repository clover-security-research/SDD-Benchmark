# Contract: HTTP pages and routes (apps/web)

| Path | Method | Auth | Purpose |
|---|---|---|---|
| `/assistants/join/[token]` | GET (page) | Signed-in; otherwise redirect to `/auth/login?callbackUrl=<this URL>` (signup preserves the callback) | Calls `acceptByToken`; renders success, "already joined" or a generic invalid/expired message. |
| `/settings/my-account/assistants` | GET (page) | Own session only (redirects when acting as) | Tabs: My assistants (principal), People I assist (assistant, incl. chat settings, Leave), Join with a code. |
| `/assistant-inbox` | GET (page) | Own session, ≥ 1 active delegation | Inbox with filters and per-principal Calendar tab. |
| `/settings/admin/assistant-access` | GET (page) | Instance admin, own session | Max level, max assistants, internal destinations toggle. |
| `/assistant-access/chat-action/[token]` | GET (page) | None (token is the credential) | Read-only booking summary and one confirm button. **Never mutates on GET.** |
| `/api/assistant-access/chat-action` | POST | None (token in body) | Consumes the token once and confirms or declines. Returns generic message for unknown/used/expired/removed. |
| `/api/cron/assistant-digest` | GET | Existing cron secret (`CRON_API_KEY` pattern used by sibling cron routes) | Hourly: send 07:00-local digests, expire stale invitations, prune attempts. |

Responses for invalid join/link/chat tokens are deliberately identical regardless of cause (non-revealing, FR-005).

## Acting-as banner and navigation

- Session field: `session.user.actingAs?: { principal: { id, name, image }, level: "BOOKINGS" | "AVAILABILITY" | "FULL" }`; existing `session.user.impersonatedBy` is set to the assistant.
- Redirect target for forbidden pages: `/bookings/upcoming`.
