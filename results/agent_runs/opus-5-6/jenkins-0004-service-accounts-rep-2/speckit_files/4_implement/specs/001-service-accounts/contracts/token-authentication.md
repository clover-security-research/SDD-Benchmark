# Contract: Using Service-Account Tokens

Implements FR-018 and FR-039 to FR-047. Applies to the remote API, build triggers, and the CLI over HTTP and WebSocket.

## Presenting a token

| Header | Static `jsas_…` | Exchanged `jsax_…` |
|---|---|---|
| `Authorization: Bearer <token>` | Accepted | Accepted |
| `Authorization: Basic <account id>:<token>` | Accepted | Accepted if the id is the token's account |
| CLI `-auth <account id>:<token>`, `-bearer <token>` | Accepted | Accepted |

Ids are compared with the controller's user-id rules.

| Situation | Result |
|---|---|
| Invalid, expired or revoked `jsas_`/`jsax_` token | 401; never treated as anonymous, even where anonymous access is allowed |
| Basic with a service account id and any other password | 401; not passed to the security realm |
| Bearer with another kind of token | Left for other handlers |
| Valid token, action not permitted | 403, or 404 where the item is not visible |

A valid request needs no crumb, creates no session and ignores the identity in any existing session.

## Permissions

| Object | Granted |
|---|---|
| Controller | Overall/Read only |
| Item, or run of an item, in or below a granted folder | The grant's permissions and those they imply |
| Parent of a granted folder | Nothing, except passing through its canonical `/job/a/job/b` address or full name |
| View owned by a granted folder | View/Read, if Item/Read is granted |
| Other items and views, agents, clouds, user records | Nothing |

The authorization strategy is never consulted. Restrictions in research R3 are evaluated on each check.

Whatever its scope, a service account cannot manage service accounts, rules or tokens, or change any user record.

## Revocation

Effective for every request that starts after the change has been acknowledged, and after restarts.

| Change | Static | Exchanged |
|---|---|---|
| Account disabled | Refused until enabled | Refused permanently |
| Account deleted | Refused | Refused |
| Token revoked | Refused | — |
| Permission or grant removed | Narrowed | Narrowed |
| Rule deleted, or no longer matching the run | — | Refused |
| Rule's *Limit to* narrowed | — | Narrowed |
| Provider removed | — | Refused |
| Scope or rule widened | Widened | Unchanged |

## Attribution

- Builds have a `ServiceAccountCause`, a subclass of `Cause.UserIdCause`. The remote API exposes `userId`, `authenticationType`, `provider`, `repository`, `branch`, `workflow` and `runId`; it never exposes issued access.
- `SecurityListener.fireAuthenticated2` is raised once per authenticated request.
- Item changes are logged at INFO with account and provenance. Control characters in claims are escaped in logs.
