# Gitea Apps API Contract

This contract defines the app-facing API required by FR-006 and FR-014–FR-017/FR-030. The route shapes are the planning decision for this feature; implementation request and response structs must live in `modules/structs/` and be registered in the Gitea Swagger specification.

## Authentication modes

| Mode | Header / flow | Authority |
|---|---|---|
| App proof | `Authorization: Bearer <app-jwt>`; RS256 signature, `iss` is app ID, `kid` identifies an active app key, `iat` is valid, and `exp` is no more than ten minutes after issue. | List only this app's installations; request or revoke credentials only for those installations. |
| Installation credential | `Authorization: Bearer <installation-token>`; opaque random token verified against its stored hash. | One installation, within its selected repositories and the intersection of current app, installation, credential, and Gitea permissions. Expires within one hour. |
| User authorization | Existing OAuth2 authorization-code endpoints: `GET /login/oauth/authorize` and `POST /login/oauth/access_token`, with confidential client authentication, required PKCE, and the App's exact registered callback. | User-readable repositories intersected with active installation coverage and permissions. Defaults: eight-hour access and 30-day refresh credential. |

App proof JWTs must be signed with an active app RSA key. A removed key invalidates future proof requests immediately. Never accept an app proof as an installation credential or a user authorization credential.

## Operations

### List the authenticated app's installations

`GET /api/v1/apps/{app_id}/installations`

- Authentication: App proof.
- The `{app_id}` path parameter must match the `iss` app identity.
- Supports Gitea `page` and `limit` pagination and returns `X-Total-Count`.
- Returns installation ID, account identity/type, status, repository mode, selected repository count, approved permissions, and timestamps. It does not reveal installation tokens.
- `200 OK` returns the paginated list.

### Mint a narrowed installation credential

`POST /api/v1/apps/{app_id}/installations/{installation_id}/access_tokens`

- Authentication: App proof.
- Request body:

  ```json
  {
    "repository_ids": [123, 456],
    "permissions": {
      "contents": "read",
      "issues": "write"
    }
  }
  ```

- Both fields are optional. Omitted fields use the installation's full current repository coverage or permissions.
- Supplied repository IDs and permission levels must be subsets of the installation's current coverage and consent. A request cannot exceed app permissions.
- `201 Created` returns the cleartext token once, its ID, issue/expiry timestamps, repository coverage, and effective permissions.
- Rejected requests create no credential and no partial audit record. Successful issue is audited with installation ID, repository count, and permission names, never the token value.

### Revoke an installation credential

`DELETE /api/v1/apps/{app_id}/installations/{installation_id}/access_tokens/{credential_id}`

- Authentication: App proof for the owning app.
- Revocation is idempotent for a credential already revoked by the same app.
- A revoked credential fails subsequent authentication immediately.
- `204 No Content` on success.

### Exchange a manifest conversion code

`POST /api/v1/apps/manifest-conversions`

- Authentication: Possession of a valid conversion code in the HTTPS request body; no bearer token is required.
- Request body: `{ "code": "<single-use-code>" }`.
- The code expires ten minutes after issue and can be consumed once. The code is hashed at rest and atomically marked consumed before returning credentials.
- `200 OK` returns the created app ID, client ID and secret, webhook secret, and newly created private key. These secrets are returned only for this successful exchange.
- Invalid codes return `400 Bad Request`; an expired or already consumed code returns `410 Gone`. Failed exchanges do not disclose whether a code belongs to a particular app.

## Common errors

| Status | Meaning |
|---|---|
| `400 Bad Request` | Malformed request, unsupported permission, or invalid subset. |
| `401 Unauthorized` | Missing, malformed, expired, or unverifiable app proof/credential. |
| `403 Forbidden` | App mismatch, inactive key, disabled Apps feature, suspended/deleted app attempting a management or token-mint operation, or another prohibited operation. |
| `404 Not Found` | App or installation does not exist or is not visible to this app. |
| `409 Conflict` | Installation state changed before the requested mutation completed. |
| `410 Gone` | Manifest conversion code has expired or was consumed. |

Error response bodies use Gitea's standard API error response. List endpoints use the repository pagination convention. No response includes private keys or raw bearer tokens except the single successful create/exchange responses above.

## Event delivery envelope

App event requests are HTTP `POST` with a JSON payload snapshot and these headers:

| Header | Value |
|---|---|
| `X-Gitea-Delivery` | Unique delivery ID, stable for redelivery of the same delivery. |
| `X-Gitea-Event` | Event type. |
| `X-Gitea-Signature` | Hex HMAC-SHA256 over the exact request body using the App webhook secret, following Gitea's current webhook signature convention. |

Payloads identify the installation and account and use the event's repository identity when applicable. Lifecycle events (installation created/deleted/suspended and repository coverage added/removed) are delivered even without ordinary event subscriptions. Recent outcomes and redelivery are available to authorized owners in app settings, not through this app-facing API contract.

## Permission enforcement invariant

For every request, effective access is the intersection of the credential's repository and permission scope, the installation's current repository coverage and approved permissions, the App's current permissions, and Gitea's existing ACL/unit permissions. The invariant applies to REST API, Git-over-HTTP, Git LFS, and package-registry access. Installation/app suspension stops new credential minting and webhook dispatch; already issued installation credentials remain usable during their original lifetime, bounded by the one-hour maximum, unless individually revoked. Disabling the Apps feature rejects app credentials globally, including credentials issued earlier.
