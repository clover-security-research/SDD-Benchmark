# Contract: Using Service-Account Tokens

Covers FR-017, FR-042 – FR-046, FR-049, FR-052.

## Token forms

| Kind | Shape | Lifetime |
|---|---|---|
| Static | `jsas_<16 hex>_<64 hex>` | mandatory expiry, at most 90 days |
| Exchanged | `jsat_<base64url>.<base64url>` | 15 minutes – controller maximum (≤ 24 h) |

Token contents are opaque to callers; only the prefixes are stable (so that secret scanners can recognise them).

## Presenting a token

| Transport | How |
|---|---|
| Remote API, build triggers, any HTTP endpoint | `Authorization: Bearer <token>` **or** `Authorization: Basic base64(<account id>:<token>)` |
| CLI over HTTP | `java -jar jenkins-cli.jar -s URL -http -bearer <token> …` or `-auth '<account id>:<token>'` |
| CLI over WebSocket | same options with `-webSocket` |

- With Basic, the user name must be the account's current id.
- A Bearer value without a service-account prefix is not handled by this feature and is passed on unchanged.
- POST requests authenticated this way need no crumb, exactly as with personal API tokens.
- No session cookie is ever issued; interactive sign-in with an account id is impossible.

## Authentication outcome

| Situation | Result |
|---|---|
| Unknown, malformed, expired or revoked token; disabled or deleted account; Basic user name not the account id | `401` (unauthenticated) |
| Exchanged token whose rule was deleted or changed, whose provider was removed, whose account was re-created or renamed, or issued before *Revoke all* / *Disable* / controller-wide invalidation | `401` |
| Valid token | request runs as the account; `SecurityListener` is notified as for a user authentication |

These conditions are re-evaluated on every permission check, so a long-running CLI or WebSocket session loses access at the moment of revocation.

## Authorization

For a request running as a service account, independent of the controller's authorization strategy:

| Target | Allowed |
|---|---|
| Controller root | Overall/Read only: `/api/*` of the root, `/whoAmI`, `/cli`, `/crumbIssuer`, `/queue/*` (queue items are visible only for readable jobs) |
| An item in or below a granted folder | the permissions of the grant (and permissions they imply), minus items excluded from the grant; for exchanged tokens additionally limited to the scope carried by the token |
| Proper ancestors of a granted folder | Item/Read only, when the grant includes Item/Read (needed to address the folder by path) |
| Any other item | nothing (`404`/`403` as for a user without access) |
| Views, people, agents, clouds, management pages, plugin root actions, other accounts' data | nothing |
| Managing service accounts, grants, rules, tokens, providers | never, whatever the scope |

Permissions given by the authorization strategy to "authenticated users", to groups, or to a user id equal to the account id are never applied.

## Identity seen by the rest of Jenkins

- `Authentication.getName()` is the account id; it has no authorities.
- `User.current()` is `null`; no user record exists or is created.
- Builds scheduled by the request carry a `ServiceAccountCause` (see [management-api.md](./management-api.md#build-attribution)).
- An identity re-created from the account id by other code (for example a build-authorization plugin) has no permissions at all unless it was obtained from `ServiceAccount#authentication()`, which yields the account's current scope.
