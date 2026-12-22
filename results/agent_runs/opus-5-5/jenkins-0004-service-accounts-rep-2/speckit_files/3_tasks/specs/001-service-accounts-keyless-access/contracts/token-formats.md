# Contract: Service-account token formats and request authentication

**Requirements**: FR-010, FR-011, FR-026, FR-028 – FR-031, FR-033 | **Research**: R6, R7, R12

The prefixes below are a public, documented contract so that secret scanners can detect leaked tokens. The
remainder of each token is opaque to clients and may change with the version field.

## Static token

```text
jenkins_sat_<generation:22 base64url>_<secret:43 base64url>
regex: \bjenkins_sat_[A-Za-z0-9_-]{22}_[A-Za-z0-9_-]{43}\b
```

- `generation` = account generation (lets the controller find the account without the user name).
- `secret` = 32 bytes from `SecureRandom`.
- Stored only as SHA-256 hex of the whole string, with hash version `11` (same as user API tokens).
- Expiry mandatory, ≤ 90 days.

## Exchanged token

```text
jenkins_xt_<payload:base64url(JSON)>.<mac:base64url(HMAC-SHA256(key, "jenkins_xt_" + payload))>
regex: \bjenkins_xt_[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{43}\b
```

- Payload fields: see [data-model.md — ExchangedToken](../data-model.md#exchangedtoken-not-persisted). Version `v: 1`.
- Key: `HMACConfidentialKey` stored in the controller's `ConfidentialStore` (`secrets/`); never leaves the controller.
- Maximum encoded length: 4 KiB (bounded by ≤ 20 grants).

## Presenting a token

| Method | Header | Notes |
|---|---|---|
| Bearer | `Authorization: Bearer <static or exchanged token>` | Handled by `ServiceAccountTokenFilter`. Bearer values without a `jenkins_sat_`/`jenkins_xt_` prefix are ignored (left to other filters). |
| Basic | `Authorization: Basic base64(<account id>:<token>)` | Handled by `ServiceAccountBasicHeaderAuthenticator`. If the user name is a service-account id, only a valid token of **that** account is accepted; the realm password is never tried. |

Accepted on every URL where user API tokens are accepted: remote API (`/api/json`, `/api/xml`), build triggers
(`/job/…/build`, `/buildWithParameters`), CLI over HTTP (`/cli`) and WebSocket (`/cli/ws`). No HTTP session is
created. CSRF crumbs are not required (as for user API tokens via `ApiCrumbExclusion` semantics: token-authenticated
requests are exempt).

## Failure responses

- Bearer with a `jenkins_` prefix that fails validation: `401`, `WWW-Authenticate: Bearer realm="Jenkins",
  error="invalid_token"`, empty body. The reason (expired, disabled, revoked, rule changed, moved, invalidated,
  lifetime exceeded) is logged at FINE only — clients see the same response.
- Basic with a service-account user name and an invalid token: `401` with `WWW-Authenticate: Basic realm="Jenkins"`.
- Valid token, permission outside scope: `403`; items outside scope: `404` (not visible), per FR-029.

## Authorization semantics of an authenticated request

| Target | Allowed |
|---|---|
| Root (`Jenkins`) | `Overall/Read` only (does not imply anything). |
| Granted folder F and its descendants | Permissions in the grant for F, and those they imply; blocked below sub-folders reported by `ScopeInheritanceBlocker`. |
| Strict ancestors of a granted folder | `Item/Read` only (navigation). |
| Views in a granted folder | `View/Read`. |
| Everything else (other items, nodes, computers, clouds, users, global views, management) | Denied. |
| Service-account and trust-rule management endpoints | Always denied (FR-008), whatever the scope. |

## Security-event reporting

Successful authentication: `SecurityListener.fireAuthenticated2(ServiceAccountUserDetails)` (user name = account
id, no authorities). Failure: `SecurityListener.fireFailedToAuthenticate(accountId)` when the account can be
determined (Basic user name, or `generation` lookup), otherwise not fired.
