# Community Links v1 interfaces

All paths below are relative to the site's base path under `/community-links`. Use JSON, opaque IDs, UTC timestamps with microseconds and version 1. Reject unknown event kinds, malformed or oversized fields and incompatible versions before mutation. Apply strong parameters and rate limits. Never log codes, keys, fingerprints, private raw or signed URLs.

## Browser

Use session authentication and CSRF protection for mutations. Return 200 for reads and representations, 201 with IDs for creation, 204 for completed actions without data, 403 for insufficient authority, 404 for unavailable resources, 409 for conflicting state and 422 with localized field errors for invalid input.

| Interface | Behavior |
| --- | --- |
| Admin → Community links | Admin-only settings and link list. Default off, require enable_category_group_moderation with actionable prompt. Default link limit 10 including pending, history 30 per sending tree (zero allowed), file limit 25 MB (positive, max 100). |
| GET /admin/links and GET /admin/links/:id/activity | Title, address, state, bridge count, last success each way. Activity returns daily counts by direction, median queue-to-apply latency and recent failures including per-file reasons. |
| POST /admin/invitations, /admin/previews, /admin/confirmations | Accept base URL and display name, return code once. Code entry returns verified inviter title, logo, URL and short-lived preview ID. Explicit confirmation consumes code. Cancel discards preview. |
| POST /admin/links/:id/rotate and DELETE /admin/links/:id | Rotate or remove with audit. Show retained partner name and end date on affected topics. |
| GET /categories/:id/bridges and GET /categories/:id/partners/:link_id/categories | Category Settings → Community links. Return active choices, authorized offers, current proposals, direction from viewer's side and permitted actions. |
| POST /categories/:id/bridges, POST /categories/:id/bridges/:uuid/{accept,pause,resume}, DELETE /categories/:id/bridges/:uuid | Enforce local manager rights and root ownership. Proposal includes link, remote category and direction (default both). Acceptance references immutable pair and direction. Changes need fresh consent. |
| Topic stream and profile | Batch-load authorized plugin metadata. Display original links, translated “via %{partner}”, fixed badge and shadow membership card with home link. Use stable IDs for reply navigation and ordered pagination. Expose no identity fingerprints. |

## Peer protocol

- GET /v1/site returns site ID, canonical URL, title, logo, versions and upload origins. GET /v1/categories returns public category IDs, names and parent relationships for authenticated partners only. Disabled sites return 404 for discovery and suspend processing. Refresh daily, retaining last verified data on failure.
- POST /v1/preview and /v1/confirm use an invitation containing inviter URL, invitation ID and random single-use secret. Validate target against the receiving site's own URL before contact. Exchange fresh challenges and proofs of code possession bound to both site IDs, origins and version. Verify both origins by callback. Use a verifier derived from the code as the bootstrap key. Transfer a fresh random link key over verified TLS, acknowledge possession and persist idempotent commit receipts before enabling traffic. Retry lost acknowledgements without issuing another link. Never include secrets in URLs.
- POST /v1/events accepts one immutable envelope with version, event_id, link_id, sender, recipient, queued_at, stream, sequence, kind, optional bridge_id, topic origin tuple and typed payload. Include key ID, request timestamp and HMAC-SHA256 signature in headers. Sign newline-separated method, path, key ID, timestamp and exact body bytes. Compare in constant time, allow five minutes request skew, re-sign retries without changing queued_at. Authenticate receipts with request ID and outcome. Accept old key only before rotation time + 24 hours.
- Require correct peer, generation, state, direction, origin and existing mappings. Only explicit eligible topic creation can establish a new mapping. A reply or update cannot claim an arbitrary local ID. Reject changed bodies under reused IDs. Return 202 for durable pending work, 200 for applied or identical completed replay. Poll via signed GET /v1/events/:id for final receipt with applied_at. Retry transient failures including timeouts, 429 and 5xx. Return 409 for pause (retain at sender), 401/403 for authentication or policy failure, 422 for invalid data and authenticated 410 for permanent removal. Only verified permanent responses terminate a bridge.
- POST /v1/media issues a short-lived file-scoped download grant for a verified mapped transfer, including protected files. Bind to link, post revision and upload. Never forward site cookies or credentials across origins.

| Event family | Payload and rules |
| --- | --- |
| Link controls | Rotation prepare/commit with new key ID, protected key and effective time. Removal includes cutoff and partner identity. Deliver controls independently of content queues. |
| Bridge controls | Propose/accept include root identities, direction, generation and snapshot boundary. Pause/resume/remove carry agreed bridge ID and actor. Reciprocal send/receive views invert. Controls and review events are bidirectional. |
| History and progress | Snapshot start/end, ordered topic and post events, contiguous sequence watermark through a queue time, explicit expired sequence ranges. Never advance past unseen work without a terminal disposition. |
| Content | Topic create, title, tags, relative path or outside marker, closed/pinned/listed/archived values, post create/edit with raw, parent tuple and file manifest, topic/post delete or recover. Send absolute state including reversals. Include origin URLs and author ID, handle, name, avatar, home URL, fingerprint and bridge moderator declaration. Ignore cooked HTML. |
| Reviews | Flag ID, mapped post, reason and origin. Resolution proposal includes decision ID, supported action and actor. Only origin's committed outcome settles both reviews. Apply content effects once subject to direction. |

At link removal time T halt outbound data and cancel bridges. The authenticated notice remains deliverable. Accept only verified work on previously active, unpaused bridges with queue time < T and arrival < T + 72 hours, preserving all other checks. Use the earliest verified cutoff on concurrent removal. Individual bridge removal has no grace.
