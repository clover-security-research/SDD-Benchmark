# Community Links Interface Contracts

## Local UI

| Surface | Authorized actor and behavior |
| --- | --- |
| Admin → Community Links | Site admins enable the plugin, resolve the category group moderation prerequisite, invite, inspect peer metadata, confirm, rotate and remove. Show partner title/URL, state, bridge count and last successful delivery per direction. Display the unconsumed invitation value only in the creation response. |
| Category bridge management | Site admins and category-group moderators with management rights for the relevant category propose, approve, pause, resume and remove. Show direction from the local perspective and destination audience in the confirmation flow. Filter offered names and detail routes server-side. |
| Topic and author UI | Use native topics with partner badge on mirrored content, partner profile link for shadows and a dated partner notice when sharing ends. Apply local view and participation rules, including after category moves. |
| Review and Activity | Expose scoped delegated actions through authorized review flows. Admin Activity shows 30 days of daily inbound/outbound volume, failures and median latency. Record link invite/accept/remove/rotate and bridge propose/accept/pause/remove actions in the staff log without credentials, invitation values or email addresses. |

Use same-site session authentication and CSRF protection for state-changing UI requests. Require authorization on each action. Creation responds with 201 and resource data, state changes with 200 when returning state and 204 when no response body is needed. Surface permission denial, validation errors and stale confirmations through existing UI error patterns.

## Versioned peer protocol

Mount under the plugin engine at `/community-links/v1`. Peer operations use separate authentication from staff UI sessions. Bind signatures to method, request target, payload digest, timestamp, nonce, sender and key version. Require bounded request bodies, authenticated replay handling and stable retry event IDs. Limit bootstrap responses to intended partner metadata and confirmation state.

| Operation | Request and outcome |
| --- | --- |
| `POST /invitations/confirm` | Intended site identities, single-use challenge and acceptance proof. Return verified peer metadata during preview, and activate only after confirmed acceptance and durable credential establishment on both sites. Repeated authenticated confirmation returns the previously established result without accepting the token as a new invitation. |
| `POST /links/:id/control` | Versioned metadata refresh, rotation, unlink, category proposal/approval, pause/resume and bridge removal messages. Persist revision before returning success. Treat duplicate operations idempotently and give terminal removal precedence. |
| `POST /links/:id/bridges/:bridge_id/events` | Event ID, sender/stream sequence, stable object and parent references, event kind, state version, event time and kind-specific payload. Acknowledge durable receipts with 202 and a receipt reference, with idempotent retries returning the existing outcome. |
| `GET /links/:id/receipts/:id` | Authenticated sender sees received, waiting, applied, rejected or expired and a bounded problem code, with successful application time for delivery metrics. |
| Private identity proof exchange | Bound to link, peer user and current verification state. Exchange private proof material and a match outcome. Exclude plaintext email and reusable email-derived identifiers. |

Event kinds cover topic and post creation, revision, replies, mapped category and tag updates, state and moderation changes, deletion/recovery, eligibility retraction and two-way flag events. Send raw eligible source text and bounded attachment descriptors for local rendering. Whispers, hidden bodies, small actions, private messages and chat never enter a content payload. Keep topic-origin association across moves. Reauthenticate and reauthorize at apply time. Use 401 for invalid authentication, 403 for disallowed operations, 409 for pause or a retryable dependency conflict, 410 for removed or expired resources when safe to disclose, and 422 for invalid payloads. Respect retry deadlines and server backoff. Control traffic remains available for authenticated removal while content exchange is paused.

## Metrics

Aggregate active sites, bridges per link, weekly mirrored posts, verified versus shadow attribution, cross-site reply share and time to first reply compared with local non-bridged topics. Count applied effects once despite retransmission. Use receipt application time for latency and keep credentials, post bodies and private identities out of telemetry.
