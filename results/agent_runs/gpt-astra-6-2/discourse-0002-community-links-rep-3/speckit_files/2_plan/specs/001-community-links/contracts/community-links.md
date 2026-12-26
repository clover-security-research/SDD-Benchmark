# Community Links interfaces

## Browser surfaces

Use session-authenticated JSON under the plugin engine, CSRF on mutations, translated labels and Guardian checks on every action. Return 201 with resource identity on creation, 200 for reads and preview, 204 for completed updates/deletes with no body, 403 for denied management and 409 for stale/conflicting transitions.

| Surface | Operations and observable result |
| --- | --- |
| Admin → Community links | List title, URL, lifecycle, bridge count and last success in/out. Invite by base URL and display name, show code once. Enter partner URL and code to preview title, logo and base URL, explicitly confirm, rotate or unlink. Show enablement, limits and category moderation prerequisite. |
| Category Settings → Community links | Category-scoped access for its moderation groups or admin. Discover eligible roots, propose with both endpoints and direction visible, accept only at the target, pause, resume or remove. Localize send/receive labels for each viewer. |
| Topic, post and profile | Link to original topic, badge each imported contribution “via [partner name]”, identify shadow home community/profile. Show end date and partner on retained copies. Local members can continue locally under normal ACLs. Remote-only accounts cannot sign in or write after removal. |
| Admin → Community links → Activity | Per-link daily direction counts, latency medians, bounded failure diagnostics over 30 days. Show staff history entries for lifecycle actions. |

## Peer protocol v1

Mount versioned JSON endpoints under `/community-links/v1`. Publish protocol version, canonical base URL, site UUID, title, logo and media origins at discovery. Refresh active links daily using authenticated metadata. Validate identity against configured endpoints. Require authenticated HTTPS for secrets and identity negotiation, including private deployments. HTTP media remains supported under the link's destination policy.

| Method and path suffix | Request and response semantics |
| --- | --- |
| GET /site | Bootstrap identity metadata, no categories or credentials. |
| POST /invites/preview, POST /invites/confirm | Use a high-entropy once-displayed code, domain-separated standard HKDF-derived keys and expiring challenge proofs bound to both site IDs, base URLs and invitation. Verify both directions. Preview leaves code usable. Confirm transaction consumes once, returns same receipt on authenticated retry and activates after bilateral acknowledgement. Reject expired/consumed codes on new transactions. |
| GET /categories | Authenticated link gets stable IDs, names and paths visible to its assigned principal. Proposal/accept rechecks visibility and ownership. |
| POST /controls | Idempotent ID, expected lifecycle version, endpoints and kind. Covers bridge proposal/accept, pause/resume/remove, key rotation and unlink. A durable receipt and retries reconcile partial commits. New key accepted on installation, previous key expires after 24 hours. Exchange replacement secret over authenticated TLS, redact it everywhere. |
| POST /events | Link ID and key ID, signed event UUID, bridge ID, origin site/topic/post or case IDs, queue timestamp, sequence, dependencies, event kind and typed payload. Return 202 only after durable receipt, acknowledge duplicates without side effects. Expose applied/deferred/failed result by authenticated GET /events/:id so last success and latency reflect application. |

Authenticate requests with standard HMAC over method, canonical request target, link/key IDs, fresh request time, nonce and exact body digest. Check signature in constant time and reject replayed transport nonces. Retry with a fresh signature around the same immutable event. Use separate key contexts for transport and matching. Refuse unsupported versions, invalid schemas, oversized bodies and mismatched peer/bridge references before mutation. Use 401 for invalid authentication, 403 for authorization or direction, 409 for a recoverable state conflict, 410 with permanent bridge-removal reason for terminal removal, and 429/5xx for retryable capacity or service errors.

## Application rules

- Content kinds cover topic creation/title, post creation/raw edit, tags, category path, close/pin/unlist/archive, delete and recover. Send source text, author ID, current fingerprint, display/profile/avatar metadata, moderator claim and stable reply target. Ignore cooked HTML and arbitrary local IDs. Reject PMs, whispers, hidden and small-action posts across snapshot, live, edit and retry paths. Allow first association only after independently proving local category eligibility, origin and unclaimed topic identity.
- Materialize in the receiving category under its local ACL. Never transport group lists or permission settings. Derive posting bypass options locally following authorization. User and asset links require validated URLs. Import only from exact approved endpoints, validating each of at most three redirects before connecting and validating resolved addresses at connect time. Preserve TLS verification. Apply a 30-second read deadline and enforce the byte cap while streaming even without Content-Length. Default 25 MB, maximum 100 MB. Leave the original text reference and record a reason on failure.
- A missing reply parent defers that event ten times at 30-second intervals, then records terminal dependency failure. Do not append it elsewhere. Recheck queued eligibility and bridge direction at application. Suppress echoes including asynchronous revisions caused by local media replacement.
- Ordinary moderation follows content direction. Flag creation, resolution requests/outcomes and lifecycle controls travel both ways. Bind flags and authors to the exact link, bridge and mapped post. Queue disputed decisions at the arbiter until a single canonical outcome is available.
- Pause stops send and apply on that bridge on each site when observed. Keep pending work for seven days. Order controls idempotently and resume when the negotiated pause clears. Bridge removal ends content immediately. Unlink cancels outbound content, tombstones every bridge, revokes group grants and queues an authenticated notice separately. Reconcile concurrent unlink notices using the earlier valid removal instant. For inbound work require immutable queue time strictly before removal, arrival/application before removal + 72 hours, active pre-removal bridge, allowed direction and all ordinary eligibility checks. Never restore moderation-group grants on grace delivery. At cutoff refuse pending work. A permanent removal receipt cancels outstanding deliveries for that bridge.
