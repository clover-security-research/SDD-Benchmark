# Contract: App credentials

These are the three credentials an app uses. The paths are relative to `ROOT_URL`. Design decisions are in [research.md](../research.md) R3, R6 and R7.

## 1. App JWT

The app uses this to authenticate as itself. It is accepted **only** on `/api/v1/app/**`.

Header:

```json
{ "alg": "RS256", "typ": "JWT", "kid": "<key fingerprint as shown in app settings>" }
```

Claims:

| Claim | Required | Rule |
|---|---|---|
| `iss` | yes | App ID (number or decimal string) or the app's client ID |
| `iat` | yes | ≤ now + 60 s |
| `exp` | yes | > now − 60 s, and `exp − iat` ≤ 600 s |

Sent as `Authorization: Bearer <jwt>`.

Rejections:

| Case | Response |
|---|---|
| Algorithm is not RS256 | `401` |
| Missing `kid` | `401` |
| Key `kid` not found **for the app named by `iss`** | `401` |
| Bad signature | `401` |
| Expired, or `iat` in the future beyond 60 s | `401` |
| Lifetime > 10 min | `401` |
| App suspended | `403` "app is suspended" |
| Apps disabled | `404` |

Any other credential on `/api/v1/app/**` returns `401`. That includes installation tokens, user tokens, PATs, sessions and Basic auth.

An App JWT used anywhere outside `/api/v1/app/**` is treated as an unknown credential: `401` on endpoints that need authentication, anonymous elsewhere.

## 2. Installation token

The app uses this to act as `<slug>[bot]` on one installation.

- Format: `gai_` + 40 alphanumeric characters.
- Lifetime: `[apps] INSTALLATION_TOKEN_LIFETIME`, at most 1 h.
- Issued by `POST /api/v1/app/installations/{id}/access_tokens` (see [rest-api.md](./rest-api.md)).

Accepted on:

| Surface | How the token is sent |
|---|---|
| REST API `/api/v1/**` (except `/app/**`) | `Authorization: token <t>` or `Bearer <t>` |
| Git over HTTP(S) | Basic auth, password = token (any username, `x-access-token` recommended) |
| Git LFS | Same as Git over HTTP, or LFS batch with Basic auth |
| Package registry | Basic auth password, or Bearer where the registry supports it |

Effective access on each request:

- **Repository**: in the token's list ∩ the current installation coverage. Otherwise the repository is treated as **not found** (`404`).
- **Units**: the token's permissions mapped as in research R5. A missing permission returns `403`. On Git, it returns "Repository not found" or a push denial.
- **Identity**: content is attributed to `<slug>[bot]`.
- **Rejected**: an expired, revoked or unknown token, a suspended or uninstalled installation, a suspended or deleted app, or apps disabled. The token is checked on every request with no grace period.

## 3. User-to-server token

The app uses this to act as a user, through the existing OAuth2 provider.

1. Authorize: `GET /login/oauth/authorize?client_id=<app client id>&redirect_uri=<registered callback>&response_type=code&state=…` (PKCE supported). The consent page names the app and says "wants to act on your behalf".
2. Exchange: `POST /login/oauth/access_token` with `grant_type=authorization_code` plus the client credentials.
3. Response: the standard OAuth2 token response:
   - `expires_in` = `[apps] USER_TOKEN_LIFETIME` (default 28800).
   - `refresh_token` is valid for 30 days.
4. Refresh: `grant_type=refresh_token`. This uses the existing reuse detection.

Effective access per repository:

- If no active installation of the app covers the repository, it is not found.
- Otherwise, per unit, `min(user's permission, installation effective permission)`.

Revocation:

- Settings → Applications → **Authorized OAuth2 applications** → Revoke. All tokens stop working immediately.
- Uninstalling or suspending an installation removes access through that installation.
- Suspending the app instance-wide removes all user-token access.

Content created with a user-to-server token shows the user as author and "via <app name>" (research R8).
