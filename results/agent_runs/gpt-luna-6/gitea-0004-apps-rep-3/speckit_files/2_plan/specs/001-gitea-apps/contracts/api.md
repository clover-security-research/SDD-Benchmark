# API Contract: Gitea Apps

This contract proposes API v1 routes and the web confirmation flow for the spec. Route handlers must use typed request/response structs and Swagger definitions under `modules/structs/` and `routers/api/v1/swagger/`. All list routes are paginated and return `X-Total-Count`.

## App registration and management

| Method and route | Authentication | Purpose |
|---|---|---|
| `GET /api/v1/apps` | Public | Paginated public app directory. |
| `GET /api/v1/user/apps` | Signed-in app owner | List apps owned by the current user. |
| `POST /api/v1/user/apps` | Signed-in app owner | Register an app under the current user; return its client secret once. |
| `GET /api/v1/orgs/{org}/apps` | Organization owner | List apps owned by the organization. |
| `POST /api/v1/orgs/{org}/apps` | Organization owner | Register an app under the organization; return its client secret once. |
| `GET /api/v1/apps/{slug}` | Public | Read fields intended for directory/install review. Private apps are visible only to their owner account. |
| `PATCH /api/v1/apps/{slug}` | App owner | Update app metadata, callbacks, requested permissions/events, or webhook settings. |
| `DELETE /api/v1/apps/{slug}` | App owner | Delete the app and reject related credentials. |
| `GET /api/v1/apps/{slug}/keys` | App owner | List public keys and fingerprints only. |
| `POST /api/v1/apps/{slug}/keys` | App owner | Create a key pair; return the private key only in this response. Reject when two active keys exist. |
| `DELETE /api/v1/apps/{slug}/keys/{key_id}` | App owner | Revoke a public key immediately. |
| `POST /api/v1/apps/{slug}/client-secret/rotate` | App owner | Replace the OAuth client secret; return the new secret once. |
| `GET /api/v1/apps/{slug}/deliveries` | App owner | List recent delivery history. |
| `POST /api/v1/apps/{slug}/deliveries/{delivery_id}/redeliver` | App owner | Queue a redelivery and return `202 Accepted`. |

## Installation management

| Method and route | Authentication | Purpose |
|---|---|---|
| `GET /api/v1/user/apps/installations` | Signed-in account owner | List installations on the current user account. |
| `POST /api/v1/user/apps/installations` | Signed-in account owner | Approve an app installation on the current user account. |
| `GET /api/v1/orgs/{org}/apps/installations` | Organization owner | List installations on the organization. |
| `POST /api/v1/orgs/{org}/apps/installations` | Organization owner | Approve an app installation with permissions and `all` or `selected` repository selection. Personal account installation uses the corresponding current-user route. |
| `PATCH /api/v1/orgs/{org}/apps/installations/{id}` | Account owner | Change selected repositories or approve a pending permission update. |
| `POST /api/v1/orgs/{org}/apps/installations/{id}/suspend` | Account owner | Suspend the installation. |
| `POST /api/v1/orgs/{org}/apps/installations/{id}/resume` | Account owner | Resume the installation. |
| `DELETE /api/v1/orgs/{org}/apps/installations/{id}` | Account owner | Uninstall and immediately reject credentials for this installation. |
| `GET /api/v1/repos/{owner}/{repo}/apps` | Repository reader/admin | List apps covering the repository; repository admins can request an uncovered app. |
| `POST /api/v1/repos/{owner}/{repo}/apps/requests` | Repository admin | Notify account owners of an app request; grants no access. |

Equivalent user-account routes must apply the same account-owner check. Installation response objects include the account, repository selection/selected repositories, approved permissions, suspension state, and whether an app permission update is pending.

## App authentication and credential exchange

| Method and route | Authentication | Purpose |
|---|---|---|
| `GET /api/v1/app` | App JWT | Return the authenticated app identity. |
| `GET /api/v1/app/installations` | App JWT | List only installations belonging to this app. |
| `POST /api/v1/app/installations/{installation_id}/access_tokens` | App JWT | Issue an installation credential, optionally narrowing repository IDs and permissions within the current installation grant. |
| `DELETE /api/v1/app/installations/{installation_id}/access_tokens/{credential_id}` | App JWT | Revoke one credential issued for this app and installation. |
| `GET /api/v1/admin/apps` | Site administrator | View instance metrics and registered apps. |
| `POST /api/v1/admin/apps/{slug}/suspend` | Site administrator | Suspend an app across all installations. |
| `POST /api/v1/admin/apps/{slug}/resume` | Site administrator | Resume an app across all installations. |

The site administrator Apps page toggles the global feature state. Owner limits, token lifetimes, registration eligibility, and logo limits use the `[apps]` configuration section and are documented with the other instance settings.

## Existing API behavior extended by app credentials

- Existing repository, issue, pull request, release, Git-over-HTTP, LFS, and package routes apply the same installation/user grant checks when called with an app credential.
- Existing status and check-run creation routes require the app's write permission for statuses/checks. Result objects identify the app, and required-check selection can name eligible app bots/check contexts.
- Existing branch-protection push, merge, and bypass allowlists can include the app bot identity.
- Content created with a user-to-server credential remains attributed to the user and includes app attribution.
- App lifecycle and access changes use existing Gitea audit history. Existing OAuth2 application endpoints and grants retain their current behavior.

Installation credential response:

```json
{
  "token": "<shown-once-bearer-token>",
  "token_type": "bearer",
  "expires_at": "<RFC3339 timestamp>",
  "permissions": {"contents": "read"},
  "repository_ids": [12, 34]
}
```

The returned expiration cannot exceed one hour or the instance-configured lower maximum. Omitted repositories/permissions inherit the installation's grant. Requested values outside that grant fail as a whole; no partial broader grant is issued.

## Manifest setup flow

1. The signed-in owner submits a manifest to the web preview route. It returns field-level validation results and a sanitized preview and creates no app.
2. The owner confirms the preview. Gitea creates the app/key and redirects to the registered setup callback with a single-use code and the caller's `state` value.
3. The app exchanges the code at `POST /api/v1/app-manifests/code-exchange` with the callback URL. Gitea returns the app identity, client ID/secret, private key, and webhook secret once. The code expires after ten minutes and is consumed atomically.

User-to-server authorization uses Gitea's existing `GET /login/oauth/authorize` consent route and `POST /login/oauth/access_token` exchange route. The app's `client_id` and client secret authenticate code and refresh exchanges. Add an app-client branch to those handlers while keeping existing OAuth2 application IDs and grants on their current branch and behavior.

Validation errors include the field name, submitted non-secret value where safe, and corrective context. Secret values are masked. Logo retrieval failures include status, media type, and at most two kilobytes of response content.

## Common errors

Use Gitea's normal API error response. Return `400` for malformed requests, `401` for missing/invalid/expired credentials, `403` for valid credentials outside their grant, `404` when an inaccessible app or installation should not be disclosed, `409` for configured limits or a conflicting state change, and `410` for an expired/used manifest conversion code. Re-check owner role at the point of mutation and do not return partial credentials on failure.
