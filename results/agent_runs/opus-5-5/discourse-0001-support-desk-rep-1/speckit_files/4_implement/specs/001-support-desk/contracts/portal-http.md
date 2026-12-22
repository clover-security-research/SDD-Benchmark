# Contract: Requester portal (HTTP)

Controller: `DiscourseSupportDesk::PortalController` (and `PortalSessionsController`), inheriting `::ApplicationController`, `requires_plugin`, `skip_before_action :redirect_to_login_if_required, :check_xhr, :preload_json`. Rendered with plugin layout `support_desk_portal` (no Ember). Every action also responds to `.json` (FR-046).

**Identity**: cookie `_sd_portal` (encrypted; `HttpOnly`; `Secure` when `force_https`; `SameSite=Lax`; `Path=/support`; 30 days) → `support_desk_portal_sessions` by SHA-256 hash; must be unexpired, not revoked; user must exist and not be suspended. `current_user` is never set.

**Headers on every portal response except the sign-in page**: `Cache-Control: private, no-store`, `Vary: Cookie`; no `discourse_expires_in`. `X-Robots-Tag: noindex`.

**Not found**: unknown desk slug, unknown ticket number, and ticket the portal user cannot access all return the identical 404 page/JSON `{ "errors": ["not_found"] }` (FR-044).

| Method & path | Auth | Request | Response | Notes |
|---------------|------|---------|----------|-------|
| `GET /support/:slug` | none | — | sign-in form (HTML) | May be anon-cached 1 min (no personal data); redirects to `/tickets` if valid session |
| `POST /support/:slug/sign-in` | CSRF | `email` | always 200 + same "check your email" page/JSON `{ "status": "sent" }` | Rate limits before any lookup: 3 / 15 min per SHA-256(normalised email), 20 / hour per IP → 429 identical for all addresses. Enqueues `SendPortalSignInLink` (lookup in job) |
| `GET /support/:slug/sign-in/:token` | none | — | "Continue" page with POST form (no token consumption) | invalid/expired/used → "request a new link" page (200) |
| `POST /support/:slug/sign-in/:token` | CSRF | — | 302 → `/support/:slug/tickets`; sets cookie | Atomically `UPDATE … SET used_at = now WHERE token_hash = ? AND used_at IS NULL AND expires_at > now RETURNING`; failure → "request a new link" |
| `POST /support/:slug/sign-out` | session + CSRF | — | 302 → sign-in | revokes session |
| `GET /support/:slug/tickets?page=n` | session | — | list: 30 per page, newest activity first; each `{ reference, subject, status, status_label, updated_at, url }` (Closed included, labelled) | tickets on this desk where user is requester or current participant (FR-042) |
| `GET /support/:slug/tickets/:number` | session + access | — | `{ reference, subject, status, can_mark_solved, posts: [{ id, author_name, created_at, cooked, attachments: [{ name, url, size }] }], participants: [{ id, name }] (requester only: removable) }` | Only `post_type = regular`, not deleted/hidden posts. No notes, events, held mail (FR-043, US4-5). Attachment URLs go through a portal upload proxy that re-checks access (secure PM uploads) |
| `POST /support/:slug/tickets/:number/replies` | session + access + CSRF | `raw` (1..32000 chars) | 201 → redirect to ticket / JSON post | Posted as the portal user via the same `CreateCustomerReply` service as email (reopen rules, SLA, file capture). Rate limited per user (reuse `create_post` limits) |
| `POST /support/:slug/tickets/:number/solve` | session + access + CSRF | — | 302 / 200 | Status → solved, actor = portal user (FR-043, US4-7); not allowed when closed |
| `DELETE /support/:slug/tickets/:number/participants/:user_id` | session + requester only + CSRF | — | 204 | Requester removes participant (FR-022) |
| `GET /support/:slug/uploads/:sha1` | session + access | — | file stream | Upload must be referenced by a visible regular post of a ticket the user can access |
| `GET /support/:slug/rate/:signed_token` | signed token | `rating=good\|bad` | confirmation page with comment field | does not record |
| `POST /support/:slug/rate/:signed_token` | signed token + CSRF | `rating`, `comment` (≤2000) | thank-you page | upsert rating (FR-050) |

**Access check** (per request): `ticket.desk.slug == :slug` AND topic not deleted AND (`ticket.requester_id == user.id` OR active participant row exists). Removed participants fail immediately (US4-9).

**Branding**: layout shows `desk.portal_title` (or group full name) and `desk.portal_logo` (FR-047). All strings via `I18n.t("discourse_support_desk.portal.*")`; locale = site default.
