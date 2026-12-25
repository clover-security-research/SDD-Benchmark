# Publisher, reader and desk contracts

Paths below are proposed core routes. The legacy GET /embed/comments remains the publisher entry point. Feature handlers resolve the canonical article and its durable owner; a supplied topic ID can never substitute for this binding. The legacy topic-ID/full-app route retains ordinary forum access checks and cannot consume reader credentials.

## Publisher handshake and token

Continue accepting DiscourseEmbed.discourseUrl, discourseEmbedUrl and className. Add optional readerToken (compact signed JWT string) and onSignInRequested (function with no arguments). The parent waits for the expected iframe's ready message, then posts the token and article URL to the exact configured forum origin. The iframe checks event.source, exact publisher origin, a fresh frame nonce and article host/path binding. Use HTTPS in production. Preserve resizing and loading behavior. A sign-in request from that frame invokes the callback when present; otherwise open the configured HTTPS publisher sign-in URL on user action. Never send the token to this URL.

| JWT component | Required semantics |
|---|---|
| Header | alg fixed to HS256; kid is the generation issued with the key. Resolve keys only within the independently resolved host. |
| iss, aud | Stable host identifier issued by the forum (decimal host ID string), canonical forum base URL. |
| sub, email, email_verified | Nonempty stable publisher reader ID (max 255 characters), valid verified address, literal true. |
| iat, exp | Integer Unix seconds; iat ≤ current time < exp; positive interval at most configured maximum age. |
| name, avatar | Optional display name and HTTPS avatar URL subject to validation, guarded fetch and ordinary profile visibility. |

Return generation and base64url-encoded random key once at creation/rotation. Publisher libraries decode to bytes before HS256 signing. Generate readerToken on the publisher server after login; Node, PHP and Python examples must interoperate against the same fixture and keep secrets off the page. Do not log token-bearing requests or echo assertions. Establish an existing member link only with prior first-party member confirmation or a configured admin-trusted identity-provider binding proven for that account; fall back to first-party verification. Ordinary publisher keys never become trusted IdP credentials through team assignment.

## Reader HTTP

All reader requests ignore ambient forum cookies. Use a distinct controller outside the legacy controller-wide CSRF exemption. Require the scoped bearer on authenticated operations, validate origin/context, use same-origin iframe requests and exclude them from proxy and middleware response caches. Cookie-authenticated forum/desk mutations retain CSRF protection.

| Route | Input and result |
|---|---|
| POST /embed/conversations/session | Assertion, article URL and frame context. Success (201) returns scoped session, expiry and article context. When proof is needed return a pending link flow with visitor visibility. Invalid assertion returns 401 and the iframe renders the visitor view. |
| GET /embed/conversations/:article_id | Verify owner and optional bearer, re-evaluate read access. Return ordered normal comments with public identities and viewer-specific capability flags, or only count and localized members teaser. Return loading state for an allowed URL awaiting import. No private titles, authors, links or controls in teaser/errors. |
| POST /embed/conversations/:article_id/comments | Scoped bearer, bound context and Markdown raw body. Re-evaluate live host, user, trust, Guardian and topic. Published (201) returns accepted comment and refreshed ordered view, queued (202) returns private pending state, invalid content (422) returns localized errors, rate limit (429) honors retry guidance. A mismatch cannot redirect a write. |
| PUT or DELETE /embed/conversations/:article_id/comments/:id | Resolve the post through article and provenance. Recheck author, current host policy and ordinary edit/delete limits. Return updated data (200) or empty deletion (204). Missing or inaccessible targets return a nondisclosing error. |
| POST /embed/conversations/:article_id/continuations | Explicit user gesture, scoped bearer and context. Return a single-use ticket (201). Submit it by top-level form POST in a new tab to a dedicated forum endpoint with exact forum-origin and anti-login-CSRF binding to the initiating iframe. Atomically consume, recheck member, ordinary login restrictions including required second factor, host, expiry and topic access, then use normal first-party login/session rotation and redirect only to the stored topic. Resolve an existing different forum login explicitly before switching. Failed exchanges issue no forum session or continuation credit. |

## Desk and admin

Admin > Embedding retains admin-only host creation/deletion and team assignment. A regular user's Embedding menu links only to assigned hosts. GET /embed-hosts/:id supplies host configuration, permissible destinations and status. PATCH on that resource whitelists commenting, intranet toggle, sign-in/feed URLs and destination. POST /embed-hosts/:id/keys returns the new secret once with no-store. All changes require live team membership or admin status. Log embed_host_team_changed, embed_host_key_rotated and embed_host_settings_changed with actor and relevant fields. Dedicated status/management serializers contain neither signing keys nor private account fields.

Filter desk review lists and individual actions by persisted article origin and current visibility, including comments and reviewable targets. Reuse normal hide/delete/close/pin/unlist actions and flag resolution with a desk-specific action allowlist; forbid unrelated targets and member penalties. Record the real actor in staff/review history. Reader notices use “the moderators”.

GET /embed-hosts/:id/report returns 30-day article counts, distinct commenters, distinct signed-in readers and 100 × distinct continuing / distinct signed-in. GET /embed-hosts/:id/commenters.csv takes inclusive ISO start_date and end_date in UTC, rejects inverted/invalid ranges, streams one row per distinct commenter and logs embed_commenter_list_downloaded. Header is username,name,avatar,comments_count,last_commented_at. Use public name when visible, public avatar URL and UTC ISO timestamps. CSV-quote fields and neutralize spreadsheet formulas. Both surfaces require live host permission and private/no-store responses.

## Feed and outbound destinations

Operator configuration maps site and host ID to exact approved hostnames, ports and permitted private address ranges; desk routes cannot edit it. Normal external retrieval uses FinalDestination URI validation and connect-time filtering with verified TLS and deadlines. Enforce policy on every feed/article/redirect/canonical/image request, including delayed downloads, expansion and rebakes. Private destinations require both the host toggle and a matching operator entry. Keep system-reserved destinations denied. Validate selected resolved addresses at connection time, retain hostname verification and never broaden process-global network permissions. On an image with no approved retrieval path, omit it rather than enqueue an unrestricted fetch.

Read at most 5 MiB of decoded feed bytes before parsing. Parse only the current page. Cap new articles at 100 per check; existing revisions use the original discussion. Status contains check time, status code if received, parsed entry count if available, and up to the first 2,000 characters of display-safe response text. Project only known safe text, suppress markup, credentials, member identifiers and private addresses before storage. For arbitrary content that cannot be safely exposed, substitute a generic description; failures without a response return a bounded reason code/message.
