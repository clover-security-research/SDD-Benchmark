# Community Links v1 interfaces

All paths relative to the site base. JSON, UTC ISO 8601 timestamps, UUID references. Return stable error codes and localized local messages. Never log codes, raw bodies, fingerprints, signed URLs or secrets.

## Local UI and session API

Use Rails session authentication, CSRF on writes, strong parameters and Guardian checks on every action. Under /admin/plugins/community-links expose GET links, POST invitations (address, display name), POST preview (code), POST confirm (preview ID), POST links/:id/rotate, DELETE links/:id and GET links/:id/activity. Return 201 for creations, 200 for representations and 204 for empty successful mutations. Use 403 for forbidden actions, 409 for conflicts and 422 for invalid settings or inputs.

* Admin → Community links shows prerequisite prompt, configurable limits, one-time private code, verified preview with title, logo and address, explicit confirmation, partner status, bridge count and last successful traffic each way. Activity shows daily counts by direction, attempts, failures, latest sanitized errors and median queue-to-application latency.
* Category Settings → Community links uses /community-links/categories/:id with GET partners, GET bridges, POST bridges (link, peer category, direction), POST bridges/:uuid/{accept,pause,resume} and DELETE bridges/:uuid. Show active partners, public choices, descendant scope, audience, backfill and reversed peer direction. Default two-way. Changing terms requires fresh approval.
* Show fixed “via [partner name]” on mirrored posts, home profile and original topic links and dated termination banner. Keep native review controls with pending confirmation and final outcome. No category list counts.

## Peer API under /community-links/v1

GET /manifest when enabled returns site_id, version, title, logo_url, base_url, upload_origins and categories_url. Refresh daily. GET /categories requires active peer authentication and returns public IDs, names and paths only. Validate all returned locations before use.

POST /preview, /confirm and /activate exchange invitation ID, both addresses, site IDs, protocol, fresh nonces and reciprocal proofs over the bound transcript. Code contains issuer URL, intended recipient, ID and 256-bit seed. Preview never consumes it. Reject self, mismatch, expiry (seven days), reuse or incompatible versions. Persist confirmed state and retry identical activation receipts until both proofs are acknowledged. Block traffic until mutual verification. POST /rotate exchanges fresh key material over authenticated TLS, stages both peers then switches at agreed UTC instant. Accept previous version only while elapsed time is strictly below 24 hours.

Sign requests and receipts using versioned keys and an unambiguous length-prefixed encoding of method, path/query, sender, recipient, link ID, key version, request ID, timestamp and SHA-256 of exact body bytes. Bind response status and request ID to receipts. Compare MACs in constant time. Use fresh transport IDs and timestamps on retry with five-minute clock tolerance, retaining stable event IDs. Reject replayed transport IDs, authenticate before consulting event receipts.

POST /events carries event_id, queued_at, bridge_id, generation, stream sequence, topic_id where relevant, type and payload. Require signed durable receipt (202 pending, 200 applied or duplicate). GET /events/:id reports final outcome and applied_at. Retry uncertain outcomes with the same event. Return 401 invalid proof, 403 scope violation, 409 state conflict, 422 malformed payload, 429 or 5xx transient failure. Only authenticated 410 for permanent removal retires the affected bridge immediately.

| Type family | Required payload and authority |
|---|---|
| bridge.propose/accept/pause/resume/remove | Root IDs, direction, generation, actor reference and scope. Acceptance binds identical terms. Apply control independently of held content. Either pause blocks both directions until coordinated resume. |
| topic.create/update, post.create/edit | Origin IDs, revision, path, title/tags or raw text, parent, media references, author ID, keyed fingerprint, username, display name, avatar, profile and bridge moderator assertion. Require permitted sender. |
| moderation, flag.open/decide | Known mapped item, authorized action, actor and revision, flag ID and reason or outcome. Allow either side for explicit moderation including reversible statuses, move, delete and recover. Never apply site-wide sanctions from peer. |
| order.commit | Topic authority returns accepted event ID, revision and shared position to confirm pending operations. No mirrored content re-export. |
| link.remove | Signed cutoff and retired generation references. Acknowledge idempotently even after retirement. |

Register signed event ID, body digest and queue time with the receiver before transferring payload (POST /commitments, batchable). Require a matching pre-cutoff registration for late arrivals, including on the notified site. Reject backdated unregistered work. At removal cancel outgoing content, retry only the removal notice. Accept committed inbound work only if queued and registered before cutoff, previously authorized and received before cutoff + 72 hours. Recheck at application, never restore grants. Use the initiating site's cutoff on both sides.
