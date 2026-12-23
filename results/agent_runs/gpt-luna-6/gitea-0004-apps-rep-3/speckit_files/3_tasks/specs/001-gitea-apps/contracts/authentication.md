# Authentication Contract: Gitea Apps

## App identity assertion

App-authenticated API requests use `Authorization: Bearer <app-jwt>` with an RS256-signed JWT.

Required claims:

| Claim | Meaning |
|---|---|
| `iss` | Numeric Gitea app ID. |
| `iat` | Issue time; must not be in the future. |
| `exp` | Expiration; must be later than issue time and no more than 600 seconds after issue. |
| `kid` header | ID of an active public key registered to the app. |

The verifier pins RS256, loads the identified active public key, rejects unknown/revoked keys, and rejects suspended/deleted apps or globally disabled Apps. The assertion identifies only the app. It does not grant repository access and may only be used to list that app's installations or request an installation credential.

## Installation credential

The token-exchange endpoint accepts an installation ID and optional `repository_ids` and permission map. It returns a random opaque bearer credential once. Gitea stores its salted hash, installation/app IDs, issue and expiry times, and the exact narrowed grant. Authentication verifies the token and current installation/app feature state before exposing the installation bot as the acting user.

The effective grant is:

```text
credential repositories ⊆ installation repositories
credential permissions ⊆ installation approved permissions ∩ current app-requested permissions
```

If either requested subset is outside the installation grant, reject the whole request. The configured lifetime may be shortened by the administrator but cannot exceed one hour. Credential revocation and uninstall invalidate the token immediately. Suspension stops new credential issuance and event delivery while previously issued credentials may remain usable until expiry. Disabling Apps globally rejects app authentication immediately.

For Git over HTTP, accept the token through the same Basic/token or Bearer auth paths used by existing tokens, then apply the same installation grant checks as the API. LFS and package requests must resolve the same credential and grant rather than treating the bot as a broadly authorized user. SSH key authentication is outside this feature.

## User-to-server credential

The user completes the existing authorization-code consent flow using a registered callback URL and state value. The app exchanges the code through Gitea's existing OAuth token route using its `client_id` and client secret. Access tokens expire within the configured maximum of eight hours. Refresh tokens expire within the configured maximum of 30 days and rotate on refresh; a prior refresh token cannot be replayed after successful exchange. Revoking the user authorization rejects both credential types immediately.

For each request, permit an operation only when all conditions hold:

1. The user can currently read the repository.
2. An active installation covers that repository.
3. The installation has the required app permission.
4. The requested action is within the app's currently valid user authorization.

Successful writes retain the user as the content author and add the app attribution. Existing OAuth2 application tokens and grants keep their current validation path and semantics.
