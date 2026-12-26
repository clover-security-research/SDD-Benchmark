# Contract: Authenticating with a service-account token

Covers FR-003, FR-015, FR-017, FR-038 – FR-042, FR-053, FR-059.

## Token values

| Kind | Shape | Obtained from |
|---|---|---|
| Static | `jsa_s_` + 64 lowercase hex characters | account page, shown once at creation |
| Exchanged | `jsa_x_` + 32 hex characters + `_` + 43 base64url characters | exchange endpoint |

The `jsa_` prefix is reserved: a credential starting with it is only ever evaluated as a service-account token.

## Presenting a token

| Scheme | Accepted kinds | Form |
|---|---|---|
| Bearer | static, exchanged | `Authorization: Bearer <token>` |
| Basic | static only | `Authorization: Basic base64(<account id>:<token>)` — the user name must be the account's current id |

Accepted on every HTTP entry point that accepts user API tokens: remote API, build triggers
(`…/build`, `…/buildWithParameters`), and the CLI over HTTP and WebSocket
(`java -jar jenkins-cli.jar -s <url> -bearer <token> …` or `-auth '<account id>:<static token>'`).
State-changing requests authenticated this way need no crumb.

## Outcomes

| Situation | Result |
|---|---|
| Valid, live token | request proceeds as the service account; permissions per `authorization-semantics.md` |
| `jsa_` token that is unknown, malformed, expired, revoked, of a disabled/deleted account, issued through a rule since deleted or changed, or issued before the owning folder was renamed/moved | `401`, `WWW-Authenticate: Bearer` (or the Basic challenge); the request is **not** retried as the session user or as anonymous |
| Bearer value without the `jsa_` prefix | untouched by this feature |
| Basic with a `jsa_x_…` (exchanged) token | `401` |
| Valid token, action outside scope | `403` (or `404` where Jenkins hides the existence of an item) |

## Guarantees

- Validation reads only in-memory state; it performs no read or write of account or user records.
- No HTTP session is created or reused, no cookie is set, no remember-me token is issued, and no `User` record is
  created for the account id.
- Liveness is re-evaluated on every permission check, so an already-open CLI/WebSocket connection loses access on its
  next check after a disable, revoke, scope reduction or rule change.
- All of the refusals above persist across controller restarts; unrevoked, unexpired tokens keep working after a
  restart.
- Each successful authentication notifies `SecurityListener#authenticated2` with the account id as user name and
  no authorities other than `anonymous`; `loggedIn` is not fired.
- `/whoAmI/api/json` for such a request reports the account id as `name` and `anonymous: true` (service accounts are
  not users).
