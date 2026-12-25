# Contract: Using Service-Account Tokens

**Covers**: FR-009 to FR-012, FR-032 to FR-037, FR-038, US1 (scope), US3 (immediate revocation), US4 (folder grants), SC-002, SC-005, SC-007, SC-010.

## Presenting a token

| Form | Accepted for | Notes |
|------|--------------|-------|
| HTTP Basic, user name = account identifier (`team-payments/deployer`), password = static token | static tokens | Same mechanism as user API tokens (FR-011). Basic user name is case-sensitive; wrong case is refused (edge case). |
| HTTP Basic, user name = account identifier, password = exchanged token | exchanged tokens | Accepted wherever user API tokens are (FR-032). |
| `Authorization: Bearer <token>` | static and exchanged tokens | **New for service accounts** (R-20). User API tokens are not changed. |

Accepted for: remote API calls, build triggers, and the CLI over HTTP and WebSocket (FR-032).

## Validation order (per request)

1. Parse. Malformed token → not a service-account credential. Pass through to other authenticators; if no other matches, the request is anonymous. (Keeps human-user behaviour unchanged.)
2. Resolve the account by identifier, exact match. Not a service account (human user name) → refused (edge case). Unknown → refused with the same message as a bad token (no existence leak beyond the identifier).
3. Account disabled → refused (FR-036).
4. Static token: find by hash in the account's `ApiTokenStore`. Expired or revoked → refused. Matches → authenticated.
5. Exchanged token: verify HMAC; check `exp`; check `epoch == account.epoch`; check rule UUID exists in account. Failing any → refused (FR-034, FR-036).
6. Build `ServiceAccountAuthentication` with the effective scope read at this moment (FR-012, FR-035).
7. Usage counters update in memory only (R-04, FR-037). No stored-record writes.

## Authorization

- Every permission check for a service-account principal is decided by its scope (FR-033): folder prefix plus permission for item permissions; `Overall/Read` always; nothing else at Jenkins level.
- The human authorization settings (matrix, roles, administrator bypass) are not consulted (R-06).
- Refusal returns the controller's normal `403 Forbidden` for the request type. The body does not list scope contents.

## Attribution

- Static token build: `Cause` shows account identifier only (US8 s2).
- Exchanged token build: shows account, provider, repository, branch, workflow and run id from the identity token that minted the token (US8 s1, FR-038). For reused tokens, the run shown is the run that minted the token (Assumptions).

## Revocation and timing (acceptance)

- Account disable: all static and exchanged tokens refused on next use, no delay beyond the request (US3 s1, SC-005).
- Re-enable: static tokens work again; prior exchanged tokens stay refused (US3 s2).
- Rule delete: tokens issued through that rule refused from that moment on (US3 s3, FR-034).
- Scope change: removed permission refused immediately, including for exchanged tokens issued earlier (US3 s4, FR-035).
- Folder deletion: accounts deleted, tokens stop working (edge case).
- Controller restart: exchanged tokens valid until expiry (US7 s2, SC-007); the HMAC key is persisted (R-08).
- 100 out-of-scope attempts → 100 refusals (SC-002).

## Test cases

- Static token create → plain value shown once; stored value is a hash (FR-008, FR-009).
- Static token used for in-scope job start → success; out-of-scope job configure or global admin page → refused (US1 s2, s3).
- Basic with token as user name (wrong form) → refused; Bearer accepted for both token kinds.
- Restart: exchanged token from a 12-hour rule still accepted after restart (SC-007).
- Usage counters change after use and no file write occurs during a token check (FR-037, instrumented test).
