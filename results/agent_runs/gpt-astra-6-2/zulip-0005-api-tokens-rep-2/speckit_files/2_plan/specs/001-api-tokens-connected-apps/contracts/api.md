# Proposed API and browser contract

Paths below are relative to /api/v1 except the browser link. Declare operation IDs, parameter models, examples and errors in zerver/openapi/zulip.yaml. Use Zulip's result/msg envelope and existing parameter encoding. Return secrets in non-cacheable success bodies only. Redact request credentials and one-time response fields from logging.

| Method and path | Caller and result |
| --- | --- |
| POST /api-tokens | Authenticated management session, eligible human or owner of the specified bot. Accept name, scopes, optional channel_ids, expires_at, rotation_days and destination. Return metadata and one-time secret. |
| GET /api-tokens | Session. Return personal, manageable bot and shared connections, deduplicated by ID, with participants, suffix and last use. Organization inventory and user-profile filters require realm admin/owner or applicable personal visibility. |
| PATCH, DELETE /api-tokens/{id} | Authorized editor changes named fields. DELETE revokes or disconnects. Realm admins/owners can revoke any realm item. Return success after invalidation. |
| POST /api-tokens/{id}/rotate | Authorized participant or owner initiates replacement. Return secret once to authorized recipient or queue delivery to the approved destination. A delegated requester's initiation requires acting-user confirmation before changing recipient or disclosing a replacement. |
| POST /api-tokens/delivery-test | Authorized editor submits proposed destination. Return bounded, redacted response text and status or a transport error. Use synthetic data only. |
| GET /api-tokens/self | Scoped credential. Return own name, scopes, channel_ids (null or array), expiry. |
| GET /api-tokens/{id}/activity | Authorized participant, bot owner or realm admin/owner. Paginate newest first, including attribution and sampled endpoint/IP. Enforce visibility on every page. |
| POST /app-connection-requests | Anonymous, realm-local, rate limited. Accept app terms; return opaque id, private claim_secret and realm browser URL /connect-app/{id}. For expansion require target ID and its management proof. |
| PATCH /app-connection-requests/{id} | Private proposal proof, accepted in a secret header. Replace explicit scope/channel choices while pending or awaiting review. Return incremented revision. |
| GET /app-connection-requests/{id} | Session review of current terms. Preserve realm-local link through login. Bind first eligible requester via CSRF-protected POST on entry. A reviewer can inspect assigned requests without taking ownership. |
| GET /app-connection-requests | Realm-authorized Requests tab. Show requester, latest terms, deadline and revision. |
| POST /app-connection-requests/{id}/decision | Session and CSRF. Submit revision and connect, escalate, approve or decline, optionally shortened expiry. Return 409 on stale terms with instruction to refresh. Recheck current authority at commit. Escalation notifies every designated approver; notify requester on decision. |
| POST /app-connection-requests/{id}/claim | Private proposal proof. Return pending through review, declined or expired on terminal failure, approved with initial token and management proof once, then claimed. For an update return approved once without credentials, then claimed. |

Use normal realm settings update endpoints for permission groups and cap. Wrong organization or proof yields a generic failure with no terms or state. Rate-limit proposal creation, mutation, polling and delivery tests. Feature suspension rejects issuance, claims, scoped authentication and scheduled work while retaining admin inventory/revocation. An invalid, expired, superseded or revoked scoped secret yields HTTP 401 with INVALID_API_KEY. Authenticated operations missing a grant or current authority fail with Zulip permission errors, preserving existing resource non-disclosure behavior.

## Existing API operations

Map each supported operation to the nine grants and activities in FR-003; validate every method including webhook variants. Token self-inspection and authorized event transport are explicit special cases. Require every applicable grant for composite responses, or omit unauthorized collections through explicit projections. New or unclassified operations and event types are closed to scoped callers. Deny credential management, session creation, full-key retrieval and regeneration with scoped auth. The user's normal rights remain mandatory.

A null or omitted channel selection leaves normal user access; [] excludes all conversations. Apply the intersection before pagination, search, counts and narrow matches. Check both ends of moves and every message/attachment in bulk operations. Never infer upload access from uploader identity alone for a limited token. Serve bytes through reauthorized download paths. For limited sends allow staging a new upload privately for the authorized principal and constrain its eventual message association. Exclude DMs and related metadata from restricted responses and queues. Deny resource creation/changes that cannot meet the channel selection.

## Delivery contract

POST JSON containing delivery_id, token_id, name, secret, expires_at and previous_secret_valid_until. Sign exact UTF-8 body bytes with HMAC-SHA256 using the per-token signing secret; X-Zulip-Signature contains sha256= followed by the lowercase hex digest. Show the signing secret once to the authorized configuring recipient. Receivers verify with constant-time comparison and deduplicate delivery_id. A 2xx acknowledges delivery. Preserve body and ID for five further attempts at 5, 15, 35, 65 and 120 minutes after the first attempt. Recheck validity before each attempt. On exhaustion record failure and DM the acting user.

Test and live sends use the same OutgoingSession, approved HTTPS destination policy, bounded redirects and ten-second total deadline. Validate each hop against operator and proxy policy before forwarding a body. Permit redirects preserving POST only to authorized recipients; deny scheme downgrade and unmanaged internal addresses. Bound streamed response bytes, redact secrets and render as text. A test uses a visibly dummy secret and identifies itself as a test.

## Browser surfaces

Personal settings includes creation and Connected apps. Bot controls select only owned bots. Show channel restriction explicitly, permission labels, calculated expiry, and destination before confirmation. Offer 7, 30, 90, 365 days and custom date within policy. The issuance modal exposes Copy and Download zuliprc using in-memory data, then clears it on close. The connect page distinguishes Connect from Needs approval / Ask an administrator. Both review surfaces display exact terms and require a new decision after a stale revision. Personal, organization and profile views show the actor separately from the requester. Every destination editor includes Send test delivery. At GA label the legacy credential Full access key and update integration guidance.
