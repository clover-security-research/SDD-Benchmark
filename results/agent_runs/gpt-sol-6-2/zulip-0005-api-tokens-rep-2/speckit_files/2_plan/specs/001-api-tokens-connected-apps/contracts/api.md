# HTTP API contract

Paths below are relative to the organization's `/api/v1`. Use Zulip's success and error envelopes and normal request parameter encoding. List endpoints use bounded pagination and stable ordering. Session-only surfaces enforce CSRF on writes. Secret-bearing responses use `Cache-Control: no-store`. Keep secrets out of URLs except where an existing webhook's key transport requires one, and redact that parameter at ingress and downstream logging.

## Management and credential use

| Method and path | Authentication and action |
| --- | --- |
| GET, POST `/api_tokens` | Session. List the caller's active personal tokens or create one. Optional `user_id` selects a bot owned by the caller. |
| GET, PATCH, DELETE `/api_tokens/{token_id}` | Session with resource authorization. Read metadata, rename or edit expiry and channels, or revoke. For apps, disconnect through the connection route. Admin organization views are read/revoke only unless actor has a separate manager relationship. |
| POST `/api_tokens/{token_id}/rotate` | Session manager. Rotate manually and return credentials once. An unresolved automatic delivery yields a conflict. |
| PATCH `/api_tokens/{token_id}/rotation` | Session manager. Set or disable interval and destination. First enablement returns signing secret once. Re-enable after disable creates a new signing secret. |
| POST `/api_tokens/{token_id}/rotation/test` | Session manager. Test configured or proposed authorized destination with synthetic data and return optional HTTP status and sanitized outcome. |
| GET `/api_tokens/{token_id}/activity` | Session manager or authorized realm admin. Return lifecycle and sampled usage. |
| GET `/api_tokens/me` | Scoped Basic auth. Get metadata for the presented token, including effective scopes, effective channel IDs or null, and DM eligibility under the channel grant. |
| GET `/realm/api_tokens`, GET `/realm/connected_apps` | Realm admin/owner session. List organization tokens or connections, with optional subject filter and retained offboarding view. |
| PATCH `/realm` | Existing settings endpoint extended with creation group and lifetime fields for admins and approver group field for owners. |
| GET `/connected_apps`, PATCH or DELETE `/connected_apps/{connection_id}` | Session. List active apps for requester/token user, rename or disconnect as either party. Realm admins can disconnect. Token rotation endpoints honor both manager relationships. |

Create accepts `name`, `scopes`, optional `channel_ids` and `expires_at`. Omitted or null channel IDs mean account visibility, an empty array is a restricted grant with zero channels, and omitted PATCH fields preserve their prior values. Metadata includes token/user ID, name, scopes, stored channel grant, expiry, last four, last-used time, rotation state and optional app association. One-time issuance, claim and manual rotation return `api_key`, `email` and the metadata needed to configure a client. Activity returns typed entries with actor, timestamp and, for sampled usage, operation and IP.

Existing REST Basic auth and incoming webhook auth accept scoped keys with existing invalid-key responses for unusable credentials. Operations require explicit scope mappings based on the [scope catalog](../spec.md#scope-catalog). Mixed-scope responses expose only authorized sections. Unmapped operations and known disallowed targets fail with a permission error, subject to existing resource confidentiality. Collections and events filter unauthorized targets. A scoped queue requires the same live token on polling and deletion. Bindings inspect `/api_tokens/me`, subscribe according to effective limits, and rediscover on invalidation while treating an unsupported endpoint on legacy servers using existing fallback behavior.

## App proposals and consent

| Method and path | Authentication and action |
| --- | --- |
| POST `/app_connection_requests` | Realm-specific anonymous entry point, throttled. Accept app name, scopes and optional channel IDs, expiry and destination. For expansion also accept connection ID and original private claim credential in a protected request header. Return request ID, new private claim credential, status, deadline and same-realm connect URL. |
| GET, PATCH `/app_connection_requests/{request_id}` | Private request credential in Authorization header. Poll status or edit pending scopes and channels. PATCH returns the new revision. |
| POST `/app_connection_requests/{request_id}/claim` | Private request credential. Return an approved initial credential at most once. Polling and later claims return status, including claimed, declined and expired, with no secret. Approved expansion returns status only. |
| GET `/app_connection_reviews`, GET `/app_connection_reviews/{request_id}` | Session. List requests visible to the caller or load the current proposal and revision for review. An unbound connect-link holder must be eligible and must submit a consent action before becoming requester. |
| POST `/app_connection_reviews/{request_id}/decision` | Session. Submit displayed revision and `connect`, `request_approval`, `approve` or `decline`; eligible approvers may choose expiry. Stale revision returns conflict and requires a reread. Authority, quota and expiry failures are actionable on the review surface. Expansion is bound to the existing requester. When requester and token user differ, requester consent routes the proposal to the existing token user for elevated review. Expansion keeps the current expiry. |

Connect and review links contain opaque request IDs only. Wrong claim proof, unknown IDs and cross-realm lookups return the same generic unavailable response. Before approval, the app sees status and its own proposal revision. After successful initial claim, it also receives the stable connection ID. Rate limit proposal, polling, credential verification and review notifications. Approval and decline trigger requester notifications; escalation sends review links to eligible approvers.
