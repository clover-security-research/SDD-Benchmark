# HTTP and CLI Contract

All paths are relative to Jenkins' context path. Use the configured Jenkins root URL verbatim for the provider identity audience. Credentials and provider identities travel over TLS. Credential responses carry `Cache-Control: no-store`.

## Exchange

`POST /service-account-token/exchange` accepts JSON with `accountId` and `identityToken`, both strings. The endpoint uses the supplied provider identity as its sole authentication input and accepts sessionless requests without a crumb. Limit body and JWT sizes before parsing. Return JSON.

| Status | Body |
|---|---|
| 200 | `token`, UTC RFC 3339 `expiresAt`, `accountId`, and `matchedRule` with stable `id` and display `name` |
| 400 | `error` for malformed request or missing fields |
| 401 | Generic invalid identity `error` |
| 403 | Generic unavailable account `error` or `{"error":"no matching rule"}` for a verified identity with an eligible account and no match |
| 503 | Generic temporary failure `error` when verification infrastructure or durable issuance is unavailable |

Only the POST exchange route receives the sessionless endpoint crumb exemption. Verified diagnostics are accessible through the owning folder's read permission. Successful retries may return distinct credentials.

## Existing remote entry points

- Static credentials use Basic with the full account ID as username and token as password, or bearer with the token alone.
- Exchanged credentials use bearer. A recognized invalid service-account credential fails authentication without human fallback.
- Existing API and build endpoints apply normal Jenkins response and permission semantics. Verified service tokens qualify for token-based crumb handling.
- Use the Jenkins CLI's `-auth @file` for static Basic or `-bearer @file` for either bearer type with `-http` or `-webSocket`. Authorization is checked against current state during command execution.
