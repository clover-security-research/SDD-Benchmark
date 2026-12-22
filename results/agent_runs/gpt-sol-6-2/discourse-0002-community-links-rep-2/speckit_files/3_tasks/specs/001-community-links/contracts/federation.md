# Federation contract v1

Mount versioned peer JSON endpoints under `/community-links/v1`. Browser sessions and peer credentials use separate controllers. Use bounded JSON envelopes and reject unsupported versions and event types before mutation.

| Operation | Request and result |
|---|---|
| POST /handshake/preview | Partner-specific invitation proof and intended peer identity. Return inviter title, logo, base URL and a short-lived confirmation challenge after partner binding |
| POST /handshake/confirm | Challenge and proof of peer key ownership. Consume the invitation once and establish reciprocal link identity and keys. A retried confirmation for an already committed handshake reconciles its result without creating a second link |
| GET /metadata | Authenticated site identity and media sources. Receiver stages newly advertised network destinations for admin approval |
| GET /categories | Authenticated offered category IDs and names |
| POST /control | Signed consent, bridge pause/resume/removal, link removal, authority updates or key rotation. Include state revision and an idempotency ID. Return success only after durable acceptance |
| POST /events | Signed member content, canonical commits and moderation intents. Return durable receipt and processing status. Retried event IDs return the same receipt |
| GET /events/:id | Authenticated receipt lookup for pending dependencies, applied events or terminal failure |

Sign peer requests over method, path, body digest, link ID, timestamp and nonce with key ID. Reject stale/replayed authentication, using a fresh nonce for each retry of the same event. Require TLS verification wherever HTTPS is used. Use explicit local configuration for authorized internal HTTP routes. Retain the minimum tombstone verification material needed to acknowledge reciprocal removal. Notifications about termination include the originating removal time and are idempotent.

Each event carries UUID, bridge and consent revision, topic UUID, source site, actor reference, event type, source time, causal dependencies and a typed payload. Post events carry stable post and parent IDs and eligible raw content. Hidden transitions carry state only. Metadata uses explicit topic status or category operations. Review events carry the shared flag ID and minimum moderation data. Member content obeys direction even when routed through the sequencer. Apply sequencer commits in sequence and preserve stable local URLs and reply links.

Use 200 for lookups or existing receipts, 201 for newly established resources, 202 for durable pending processing and 204 for immediate successful control with no body. Use 400 for malformed input, 401 for failed authentication, 403 for denied scope, 409 for conflicting state, 410 for removed scope and 429 or 503 for retryable overload or unavailability. Expose machine-readable error keys and keep credentials, private endpoints and content out of diagnostic messages. Retry missing reply parents up to ten times at 30-second intervals. Retry transient delivery failures within seven days from one minute up to six hours between attempts. Stop content retries after confirmed removal. Pause suspends application and dispatch on both sides after receipt, retaining work of eligible age for resume.
