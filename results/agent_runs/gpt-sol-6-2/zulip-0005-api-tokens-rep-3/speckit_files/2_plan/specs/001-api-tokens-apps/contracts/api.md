# Proposed REST and webhook contracts

Paths below are relative to `/api/v1` except the browser review link. Use Zulip's standard JSON success/error envelope and parameter conventions. IDs in resources are typed and realm-scoped. Secret-bearing responses use HTTPS and no-store, and receive explicit logging and error-reporting redaction. Mutations revalidate authorization and state in the transaction.

| Method and path | Authorization | Parameters and result |
| --- | --- | --- |
| GET, POST `/api_tokens` | Session | List personal inventory, optionally for an owned bot, or create with subject, name, scopes, optional channels and expiry. Creation returns token metadata and one-time secret. |
| PATCH, DELETE `/api_tokens/{id}` | Session | Edit name, channels or expiry as authorized, or revoke. Administrators may revoke within their realm. Disconnect uses the connected app route. |
| POST `/api_tokens/{id}/rotate` | Session manager | Replace secret immediately. Return metadata and replacement once. |
| PUT, DELETE `/api_tokens/{id}/rotation` | Session manager, with owner consent for destination changes | Set or clear URL and whole-day interval. Return signing key only on enablement. |
| POST `/api_tokens/{id}/rotation/test` | Session manager | Test the approved destination. Return status code or safe failure reason and bounded redacted excerpt. |
| GET `/api_tokens/current` | Scoped API key | Return name, scopes, effective channel IDs and expiry. Channel IDs are null for unrestricted grants and an array for restricted grants. |
| GET `/api_tokens/{id}/activity` | Authorized session viewer | Cursor-paginated Activity with actor, timestamp, event and allowed diagnostics. |
| GET `/realm/api_tokens` | Session administrator | Cursor-paginated inventory with optional subject and status filters for profile and organization views. |
| POST `/connection_requests` | Realm-bound anonymous, rate limited | Accept name, scopes, optional channels, expiry and hook URL. Return request ID, separate private request credential and browser consent URL. |
| GET, PATCH `/connection_requests/{id}` | Private request credential in Authorization bearer header | Poll status or edit pending terms with expected version. Update increments the version. |
| POST `/connection_requests/{id}/claim` | Private request credential | Atomically consume approved initial secret and return it with API login identifier and token metadata. Approved upgrade returns only completion metadata. Subsequent calls return claimed status. Pending, declined and expired responses omit secret. |
| GET `/realm/connection_requests` | Session eligible approver | Paginated awaiting-review entries with requester and latest terms. |
| GET `/connection_requests/{id}/review`, POST `/connection_requests/{id}/decision` | Session plus consent handle or appropriate request role | Return latest review. Submit version and connect, request approval, approve or decline, with optional approved expiry. Return conflict for stale terms and expired status for expired requests. |
| GET `/connected_apps`, DELETE `/connected_apps/{id}` | Session requester or token user | List active connections or disconnect. Use token routes for other management. |
| POST `/connected_apps/{id}/requests` | Private request credential of initial connection | Propose additive scopes/channels. Return new request and consent credentials. Current owner approves against the current grant and permissions. |

Use existing realm settings update for policy. Consent URL opens a signed-in realm route, preserving the continuation through login. The browser handle and app credential have distinct audiences. Return standard scope-denial errors for authenticated unsupported operations, HTTP 401 with `INVALID_API_KEY` for invalid scoped API credentials, and an indistinguishable missing-resource response for inaccessible object IDs. Use existing Basic email/key or webhook key conventions. New management APIs require session and CSRF even if the subject is a bot. Private request credentials are never valid on ordinary API endpoints.

## Scoped request and binding contract

Maintain a reviewed allowlist by HTTP method and operation, mapped to the named catalog scopes. Cover history, matching, direct reads and message events with messages:read, sends/reactions/uploads with messages:send, edits/moves/deletes with messages:manage, discovery and channel administration with channels:read/manage, user reads and mutations with users:read/manage, organization settings mutations with organization:manage, and file downloads with uploads:read. Treat edit history as a message read. Apply both ends of message moves and check attachment provenance. Register and poll only authorized event types, including filtered initial state and replay. Legacy key clients retain existing responses. Python and JavaScript bindings use current-token metadata through their existing authentication options and retain existing event subscription call sites.

## Rotation push

Send JSON with `token_id`, `name`, `secret`, `expires_at` and `previous_secret_expires_at`. Send `X-Zulip-Delivery-Id` and `X-Zulip-Signature` with lowercase hex HMAC-SHA256 of the exact request body using the per-token signing key. Retries retain the ID and body. Test deliveries are distinguishable via `X-Zulip-Test-Delivery` and carry sample data only. Status and diagnostics omit secrets and signing keys.
