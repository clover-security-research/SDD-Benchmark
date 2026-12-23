# API Contract: API Tokens & Connected Apps

This is the feature-level REST contract to implement in Zulip's `zerver/openapi/zulip.yaml` and routes. Paths are proposed under `/api/v1`; names may be adjusted to match route conventions while preserving semantics. Requests use Zulip's standard JSON response and error envelope. All write endpoints require authenticated user context except app request creation/update/claim, which use the request capability described below.

## Credential management

| Method and path | Caller | Behavior |
|---|---|---|
| `POST /users/me/api_tokens` | Eligible human | Create a personal token; accept name, scopes, optional allowed channels, expiry, and optional rotation configuration. Return token metadata and the full secret once. Enforce policy and active-token limits server-side. |
| `GET /users/me/api_tokens` | Token owner | List active and retained personal tokens with metadata only; never return current or previous secrets. |
| `GET /users/me/api_tokens/{token_id}` | Token owner | Return token metadata and permitted activity. |
| `PATCH /users/me/api_tokens/{token_id}` | Token owner | Rename, change allowed channels, update expiry within policy, and configure automatic rotation. |
| `DELETE /users/me/api_tokens/{token_id}` | Token owner | Revoke immediately and remove from active listings. |
| `POST /users/me/api_tokens/{token_id}/rotate` | Token owner | Issue a new secret once, keep the previous secret valid for 24 hours, and return only the new secret in this response. |
| `PUT /users/me/api_tokens/{token_id}/rotation_delivery` | Token owner | Set or clear a validated HTTPS callback destination. When enabling, return the signing secret once; later reads show only destination/status metadata. |
| `GET /users/me/api_tokens/{token_id}/rotation_delivery` | Token owner | Return destination, recent result, retry state, and sanitized response metadata; never return the signing secret. |
| `POST /users/me/api_tokens/{token_id}/rotation_delivery/test` | Token owner | Queue a test callback and return a delivery job/status identifier. |
| `POST /bots/{bot_id}/api_tokens` | Eligible owner of the bot | Create a named token owned by the bot, enforcing the bot's active-token limit and the owner's current permissions. |
| `GET /bots/{bot_id}/api_tokens` | Owner of the bot | List bot tokens without returning secrets. |
| `GET /realm/api_tokens/{token_id}` | Organization administrator | Inspect retained token metadata and activity. |
| `DELETE /realm/api_tokens/{token_id}` | Organization administrator | Revoke immediately and remove from active listings. |

Human and bot token routes must enforce the same count, scope, expiry, and secret rules. Bot routes additionally require current bot ownership.

## App connection requests

App-side paths are public capability endpoints and must be rate-limited. The capability is sent in an authorization header, never a query string. Zulip returns the capability only when creating the request; store only its digest. The public request ID is not sufficient to update or claim a request.

| Method and path | Caller | Behavior |
|---|---|---|
| `POST /connected_apps/requests` | App, no user API key | Create an initial request containing app name, scopes, channels, and requested expiry. Return a request ID, an approval URL, and a one-time app capability. Pending request expires after 24 hours. |
| `PATCH /connected_apps/requests/{request_id}` | App with request capability | Replace current requested name/scopes/channels/expiry while pending. Reviewers see the latest request. |
| `GET /connected_apps/requests/{request_id}` | Signed-in eligible user via approval page | Display current app name, human-readable requested scopes, channels, expiry, and the decision options. Do not expose the app capability. |
| `POST /connected_apps/requests/{request_id}/approve` | Requester with sufficient permission or configured approver | Approve current request. Self-approval is allowed only when the actor's current grants cover every requested scope, channel, and expiry. Elevated approval makes the approver the token owner and records requester and approver independently. |
| `POST /connected_apps/requests/{request_id}/decline` | Requester or configured approver | Decline; no credential can be issued or claimed. Notify requester. |
| `POST /connected_apps/requests/{request_id}/claim` | App with request capability | For an approved, unclaimed initial request within the claim window, return credential metadata and the complete secret once; mark claimed atomically. Repeated claims fail. |
| `POST /connected_apps/{connection_id}/access_requests` | App authenticated with its current connected-app token | Request additional scopes/channels/expiry. Approval updates the existing credential's grants without changing its secret. |

The human approval experience requires a signed-in Zulip session and normal CSRF protection. Capability-based endpoints do not permit browsing requests, approving, revoking, or changing token grants. An app's access-request endpoint is authorized by its active connected-app credential and connection ownership, not by a user-management scope; it can submit a proposed grant change but cannot approve or apply that change.

## Connected apps and organization policy

| Method and path | Caller | Behavior |
|---|---|---|
| `GET /users/me/connected_apps` | Requester or token owner | List connections visible to the signed-in user, with requester, token owner, approval actor, scopes, channels, expiry, and status. |
| `PATCH /connected_apps/{connection_id}` | Requester or token owner | Rename or narrow allowed channels/expiry and update rotation configuration within policy. Any requested increase in access uses the additional-access approval flow. |
| `POST /connected_apps/{connection_id}/rotate` | Requester or token owner | Rotate the connected-app credential and return the new secret once to the authorized actor, with the standard 24-hour overlap. |
| `DELETE /connected_apps/{connection_id}` | Requester or token owner | Disconnect and revoke its credential atomically. Remove it from active views immediately. |
| `GET /realm/api_token_settings` | Organization member; sensitive values filtered by role | Return token lifetime and policy groups. |
| `PATCH /realm/api_token_settings` | Organization administrator/owner per setting | Set creator group, approver group, and no maximum or a 30/90/180/365-day maximum. |
| `GET /realm/api_tokens` | Organization administrator | List retained organization tokens/connections and activity. |
| `DELETE /realm/api_tokens/{token_id}` | Organization administrator | Revoke an active credential immediately. |
| `GET /users/{user_id}/api_tokens` | Organization administrator | Review a user's retained tokens and connected apps. |

## Standard API authentication with a scoped token

The `zpt_<public-id>.<secret>` credential is accepted in the same API key field or HTTP Basic password field as the existing API key. The email/role component remains the token owner's Zulip email. Existing webhook key entry points resolve the same credential. Every authenticated operation requires a matching scope, and all ordinary Zulip permission checks still apply to the token owner.

The scope identifiers are stable API strings and are grouped as follows:

| Scope identifiers | Covered operations |
|---|---|
| `messages:read`, `messages:live` | Message history, search, narrow queries, and live message updates. |
| `messages:send`, `reactions:send`, `files:upload` | Send messages, add reactions, upload files. |
| `messages:edit`, `messages:move`, `messages:delete` | Edit, move, and delete messages. |
| `channels:read`, `subscriptions:read`, `topics:read` | List channels, subscribers, and topics. |
| `channels:manage`, `subscriptions:manage` | Create/manage channels and subscriptions. |
| `users:read`, `presence:read` | Read profile and presence information. |
| `users:manage`, `roles:manage`, `groups:manage` | Manage users, roles, and groups subject to owner permissions. |
| `organization:manage` | Organization settings, emoji, linkifiers, and playgrounds. |
| `files:download` | Download uploaded files, subject to associated message/channel access. |

Channel-limited credentials must not read, search, receive live events, or send outside their allowed channels. Direct messages are excluded for channel-limited credentials. Unknown endpoints and unclassified operations deny scoped-token access until their scope mapping is defined. A legacy full-access personal key continues to bypass this token scope layer as it does today.

## Rotation callback

Callbacks use HTTPS POST with a JSON body containing event type, token public ID, rotation time, new credential, and expiry. The `X-Zulip-Signature` header is an HMAC over the exact request body using the configured one-time signing secret. Callback delivery rejects redirects and non-public or reserved network destinations. Failed delivery records status and response metadata without recording the credential or signing secret. Initial delivery plus up to five retries occur over two hours; final failure notifies the token owner.

## Errors and state guarantees

- Invalid, expired, revoked, rotated-out, disabled, or deactivated-owner credentials authenticate as invalid credentials.
- Missing scope, channel access, or current Zulip permission returns the normal Zulip authorization error without disclosing protected resource existence.
- Invalid scope/channel combinations return a validation error. An expiry beyond organization policy is capped to the maximum and the response clearly identifies the effective expiry.
- Exceeded active-token limits return a validation/conflict response and do not create a token.
- Stale request state, expired capability, already-claimed capability, or unauthorized approver cannot issue credentials.
- Approval, claim, revocation, disconnect, and rotation state transitions are atomic. Secrets are returned only in the create, rotate, signing-secret setup, or claim response that creates them.

