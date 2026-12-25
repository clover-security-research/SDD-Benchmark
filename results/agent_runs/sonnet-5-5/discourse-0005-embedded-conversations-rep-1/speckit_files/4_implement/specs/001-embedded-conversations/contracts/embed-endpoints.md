# Contract: Embed endpoints (reader-facing)

All are on `EmbedController` / `EmbedContinueController`, `layout "embed"`, frame headers as the existing embed actions. Reader identity is optional unless noted (`required`). Errors use the standard Discourse JSON error shape (`{errors: [...], error_type}`); no email/IP is ever returned.

| Method and path | Auth | Purpose | Success | Errors |
|-----------------|------|---------|---------|--------|
| `GET /embed/comments` (existing, extended) | optional reader token/session | Comment list HTML. Adds: comment box (labelled with username) when allowed, **Sign in to comment** button, restricted-category teaser (count + "Members can join this conversation") | 200 HTML. Cache: public 1 min only for token-less, non-restricted; otherwise `private, no-store` | 400 invalid host; 404 |
| `POST /embed/session` | reader token `required` | Verify token, link/create account, return session credential and display info | 200 `{session, username, can_comment, avatar_template, reason?}` | 401 `invalid_token`; 403 reader not eligible (staff/suspended/inactive: returned as visitor with `can_comment:false`); 429 |
| `POST /embed/comments` | reader token or session `required` | Create comment. Params: `topic_id`, `raw` | 201 `{post_id, html}` (html is the refreshed list for that reader) | 403 (not host's article, commenting off, silenced/suspended, below trust level, cannot read category, closed/archived); 422 validation/spam/length; 429 |
| `PUT /embed/comments/:id` | `required` | Edit own comment (forum edit window) | 200 `{html}` | 403, 404, 422 |
| `DELETE /embed/comments/:id` | `required` | Delete own comment | 200 `{html}` | 403, 404 |
| `POST /embed/handoff` | **valid reader token** `required` | Create one-time forum login for **Open full discussion** | 200 `{url}` (to `/embed/continue/:code`) or `{url}` straight to topic for ineligible accounts | 401 |
| `GET /embed/continue/:code` | none (code) | Consume code, log in as linked user, redirect to topic | 302 | 404 invalid/expired/used code |

Behavioural rules: every mutating action re-checks host match (token host = article's host = referer host), `embed_conversations_enabled`, host `commenting_enabled`, account state and category read access. Rate limits: invalid tokens per IP and host; comment attempts per user (plus normal post limits).
