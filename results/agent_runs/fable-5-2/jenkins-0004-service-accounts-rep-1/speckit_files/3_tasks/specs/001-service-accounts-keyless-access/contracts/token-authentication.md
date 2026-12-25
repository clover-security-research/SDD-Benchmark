# Contract: Authenticating with Service-Account Tokens

Covers FR-013 – FR-015, FR-035, FR-037 – FR-044.

## Token values

| Kind | Shape | Notes |
|---|---|---|
| Static | `jsa_s1_` + 64 hex characters | shown once at creation; stored only as SHA-256 |
| Exchanged | `jsa_x1_` + base64url(payload) + `.` + base64url(MAC) | tamper-evident; payload is not secret but must be treated as opaque by clients |

Both start with the fixed prefix `jsa_` (secret-scanner pattern: `jsa_[sx]1_[A-Za-z0-9_.-]{40,}`).

## Presenting a token

Accepted wherever user API tokens are accepted — remote API, build triggers, CLI over HTTP, CLI
over WebSocket:

```text
Authorization: Bearer <token>
Authorization: Basic base64(<account id>:<token>)        # account id = "<folder full name>/<name>"
```

CLI: `java -jar jenkins-cli.jar -s <root URL> -auth '<account id>:<token>' <command>` (also `-webSocket`).

Rules:

- No crumb is needed for requests authenticated this way (as with API tokens).
- With Basic, the user name must be the account's **current** id; a mismatch is a 401.
- A Basic password or bearer value that does not start with `jsa_` is not handled by this feature
  at all; existing authentication behaves exactly as before.
- A `jsa_` token that is invalid for any reason yields `401` with `WWW-Authenticate`; the response
  does not say why.
- No HTTP session is created for, or bound to, a service account.

## What a token can do

On every permission check, in memory:

1. The token must be valid: feature on; account exists and is enabled; static token not expired or
   revoked; exchanged token within its expiry, not older than the controller maximum lifetime, issued
   before no disable/"revoke all", through a rule and provider that still exist unchanged.
2. Allowed, and nothing else:
   - `Overall/Read` on the controller (needed by the remote API and CLI);
   - on an item in or below a grant's folder (minus exclusions): the permissions of that grant and
     those they imply, intersected — for exchanged tokens — with the token's own scope and the
     rule's *Limit to*;
   - `Item/Read` and `Item/Discover` on the containers above a granted folder (to reach it by URL);
   - `View/Read` on views of a container on which the token has `Item/Read`.
3. Refused: every other permission on every other object — global permissions, agents, clouds,
   users, items elsewhere, and all service-account management, even with `Item/Configure` in scope.

Disabling, deleting, narrowing, rule deletion or change, provider removal and revocation apply to
the next permission check, including on already-open CLI connections, and persist across restarts.

## Attribution

A build started with a service-account token has a `ServiceAccountCause`:

| Token | Shown on the build page / in `api/json` (`causes[]`) |
|---|---|
| Static | `shortDescription`: "Started by service account team-payments/deployer"; `accountId` |
| Exchanged | additionally `provider`, `repository`, `branch`, `workflow`, `runId` — from the verified identity token only |

The cause is never a `UserIdCause`, so no user is associated with the build.

## Unchanged behaviour (regression contract)

Human passwords, user API tokens, sessions, remember-me, and the existing Basic header processing
order are untouched. Existing authentication test suites must pass unmodified (SC-014).
