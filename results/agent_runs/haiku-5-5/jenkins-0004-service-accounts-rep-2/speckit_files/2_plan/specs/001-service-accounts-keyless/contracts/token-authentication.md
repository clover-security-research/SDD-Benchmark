# Contract: Using service-account tokens on request paths

**Covers**: FR-007, FR-009, FR-010, FR-027, FR-029 to FR-031, SC-003, SC-004. **Stories**: US1, US2, US5, US8.

## Accepted credential forms

| Form | Example | Token kinds accepted |
|---|---|---|
| HTTP Basic | `Authorization: Basic base64("team-payments/deployer:<token>")` | Static tokens only. |
| Bearer | `Authorization: Bearer <token>` | Static tokens and exchanged tokens. |

- Basic is handled by a `BasicHeaderAuthenticator` extension. It runs only when the user name is a registered service-account id; otherwise the existing user path runs unchanged.
- Bearer is handled by the header processing added in this feature. It applies only to service-account tokens. A Bearer value that matches neither a valid static token nor a valid exchanged token is refused. User API tokens presented as Bearer are refused (research D13; FR-010 wording to be confirmed by the spec owner).
- Both forms require the feature flag. With the flag off, the header is handled exactly as today.

## Decision order for one request

1. Parse the header. Unknown or malformed → not a service-account request; fall through.
2. Static token: for Basic, the account is the user name (the account id). For Bearer, the account is resolved from an in-memory index of token hashes to (account, token) built with the snapshot (research D5), because a bare Bearer value carries no account id. Then check enabled, the token's hash, `expiresAt`, `revoked`.
3. Exchanged token: verify MAC (`HMACConfidentialKey`); check `exp` with 60 s skew; check `acct` is enabled; check `iat` > `disabledAt`; check the rule id still exists.
4. Build `ServiceAccountAuthentication` with effective scope = token grants ∩ account grants ∩ rule Limit-to (FR-007).
5. The authorization path (research D7) answers every permission check from that scope:
   - Overall/Read: always granted.
   - Any other global permission: always denied.
   - Item-level permission on folder F: granted only if the effective scope has that permission on F or on an ancestor group that the grant covers (a grant covers its folder and everything below it, per US5).
6. Builds started with the token record a `ServiceAccountCause` (research D8). Build authorization uses the existing `QueueItemAuthenticator` configuration (FR-030).

## Refusal responses

Status codes follow the existing Jenkins behaviour for a denied or unauthenticated request on the path:

| Situation | Status | Body reason (where the path returns text) |
|---|---|---|
| Static token expired | 401 | "token expired" |
| Static token revoked | 401 | "token revoked" |
| Account disabled (any token kind) | 401 | "account disabled" |
| Exchanged token whose rule was deleted | 401 | "rule deleted" |
| Exchanged token issued before a disable | 401 | "token issued before account was disabled" |
| Permission outside effective scope | 403 | Existing Jenkins "access denied" response for that path |

These reasons are logged at FINE. They are not secrets, so they may appear in responses.

## Revocation timing

- Disable, rule delete, and scope cut each take effect on the next request that uses the token, with no waiting for expiry (SC-004). Verified by checking the in-memory snapshot (research D5), not by reading the store.
- Re-enable does not revive exchanged tokens issued before the disable (FR-006).

## Paths that must accept service-account tokens (FR-027)

- Remote REST API (including the API root, which needs Overall/Read).
- Build triggers (`/job/<name>/build`, parameterized and non-parameterized).
- Command-line client over HTTP and over WebSocket.

Paths that do not accept user API tokens today are out of scope for this feature.

## Attribution

- Every build started through a service-account token has a cause naming the account (FR-031, SC-009).
- For exchanged tokens the cause also names provider, repository, branch, workflow, and run, taken from the token payload (FR-031).
- Admin changes are visible in the account history with the editor and time (FR-038).

## Non-goals in this contract

- No change to user API token behaviour, including the Basic-only restriction on user tokens.
- No writes to account records on these paths (SC-011). Only the debounced last-used flush (research D5) touches the store, and it is not triggered per request.
