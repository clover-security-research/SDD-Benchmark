# Publisher and reader contract

Proposed endpoints are relative to the forum origin. Existing DiscourseEmbed options, styling and article URLs remain valid. With no assertion use visitor visibility on configured conversations. Leave legacy integrations unchanged when inactive.

## Bootstrap and sign-in

Publisher backend verifies the reader email and signs a compact JWT with HS256 using the base64url-decoded host key. Header kid selects current or eligible preceding key. Require aud (forum origin), host_id, article_url, sub (stable string), email, email_verified true and integer Unix seconds iat and exp. Optional name and avatar_url. Require iat ≤ now < exp and 0 < exp − iat ≤ configured hours × 3600. Match the normalized article including query to the requested article and configured host/path. Reject invalid signatures, other algorithms, unknown keys and mismatches before identity lookup.

Provide equivalent server-side examples for Node, PHP and Python with shared test claims, verified email checks, key storage, rotation within one hour and renewal on expiry. Never ship signing keys to JavaScript. The publisher supplies an optional token callback and sign-in dialog callback. On iframe ready, exchange typed postMessage events with exact origin, expected window and per-frame nonce checked in both directions. Restrict frame ancestors to the publisher. Send tokens only in message bodies and HTTPS POST, never URLs, analytics or persistent browser storage.

## Forum iframe API

Use /embed/conversations as prefix. Ignore ambient cookies on reader endpoints. Require JSON and same-origin requests, no credentialed cross-origin access, sensitive parameter filtering and private no-store responses. Use Authorization Bearer with the in-memory handle for authenticated operations. Keep normal Rails CSRF protection for cookie-backed confirmation and forum actions.

| Method and path | Input | Result |
|---|---|---|
| POST /sessions | article_url, assertion | 201 handle, expiry and public identity, or generic verification flow |
| GET /comments | article_url, optional after_post_number | 200 visible page, teaser or preparing state |
| POST /comments | article_url, raw Markdown | 201 accepted comment or 202 pending review |
| PUT /comments/:id | article_url, raw Markdown | 200 updated comment |
| DELETE /comments/:id | article_url | 204 |
| POST /continuations | article_url | 201 one-use handoff for this topic |

Invalid or expired credentials return generic 401. Clear identity, reload as visitor and offer renewed sign-in. Use a neutral pending response for first links and complete unused verified registrations automatically. Confirm existing ownership in a first-party forum flow bound to the pending identity. Never expose account lookup results. Denials return 403 or indistinguishable 404 for unavailable resources, validation 422 and throttling 429 with safe localized reasons.

Resolve current account restrictions, link, host, article and Guardian read rights on every request. Restricted response contains only count and localized “40 comments — Members can join this conversation” with actual count. No topic metadata, identity or controls. Never cache restricted or personalized data. If public fragments are enabled, check visibility first and invalidate on permission or moderation changes.

Readable responses include ordered flat post_number pages, sanitized cooked content, public author details, permitted controls and next cursor. Show “Commenting as ana_k” with the actual username only for eligible readers. Require commenting enabled, trust threshold, open unarchived ordinary topic and normal restrictions. Waive only category reply permission. Refresh through the accepted post immediately. Explain review privately and refer to “the moderators”. Require ownership, embedded provenance and ordinary edit/delete timing and permissions. Visitors on commentable articles get “Sign in to comment”, invoking the parent dialog first with configured HTTPS sign-in URL fallback.

“Open full discussion” opens a new tab by explicit gesture. POST the handoff to a first-party landing page, check browser account and CSRF-protected redemption, revalidate access and consume once before establishing a normal forum session and redirecting to the bound topic. Preserve any different active account and require an explicit account choice. Never accept a caller-supplied redirect or use the embed bearer as a general forum login.
