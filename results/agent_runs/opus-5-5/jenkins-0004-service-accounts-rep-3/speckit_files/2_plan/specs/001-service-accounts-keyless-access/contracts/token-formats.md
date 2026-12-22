# Contract: Token Formats and Request Authentication

**Requirements**: FR-002, FR-004, FR-012, FR-013, FR-016, FR-018, FR-034, FR-035, FR-036, FR-049 | **Implementation**: `ServiceAccountBasicHeaderAuthenticator`, `BasicHeaderProcessor` (Bearer branch), `ServiceAccountTokenCodec`, `ServiceAccountIdentityGuardFilter`, `ServiceAccountACL`

## 1. Static tokens

- **Format**: identical to user API tokens (`ApiTokenStore`): the `11` version prefix followed by 32 hex characters. The value is shown once when it's created. Only its SHA-256 hash is stored.
- **Expiry**: required, 1–90 days (`LocalDate`). A token is rejected the day after its expiry date, using the same semantics as `HashedToken.isExpired()`.

## 2. Exchanged tokens

```text
jsa_<base64url-no-pad(payload JSON, UTF-8)>.<base64url-no-pad(HMAC-SHA256(K, "jsa_" + payloadSegment))>
```

- `K` is a 256-bit `HMACConfidentialKey` (`jenkins.security.serviceaccounts.ServiceAccountTokenCodec.signing`) stored in `$JENKINS_HOME/secrets/`. It survives restarts (FR-035, SC-009).
- The payload keys are listed in [data-model.md §6](../data-model.md#6-exchanged-token-self-contained-not-persisted).
- Tokens longer than 8 KB, those without the `jsa_` prefix, those with a malformed segment, a MAC mismatch (compared with `MessageDigest.isEqual`) or an unknown `v` are rejected.
- The `jsa_` prefix is stable and documented so that secret scanners (GitHub push protection, GitLab secret detection) can detect leaks.

## 3. Accepted request forms

| Header | Token kinds | Notes |
|---|---|---|
| `Authorization: Basic base64(<account id>:<token>)` | static, exchanged | The user name must equal the account id. A mismatch, an unknown token or an expired token gives 401. Realm authentication is **never** attempted for a service-account id. |
| `Authorization: Bearer <token>` | static, exchanged | Core handles values starting with `jsa_`, or matching a service-account static token hash. Other Bearer values pass through unchanged, as before this feature. |

These apply on **every URL** processed by `HudsonFilter`: the remote API (`/api/*`), build trigger URLs (`/job/.../build`, `/buildWithParameters`), all Stapler actions, and the CLI over HTTP (`/cli`) and WebSocket (`/cli/ws`). For the CLI, use `java -jar jenkins-cli.jar -s URL -auth <id>:<token> …` or `-bearer <token>`, with `-http` or `-webSocket`.

**Crumbs**: as with user API tokens today, token-authenticated requests are exempt from CSRF crumbs. On success, the service-account authenticator sets the request attribute `BasicHeaderApiTokenAuthenticator.class.getName()` = `true`, the same attribute `ApiCrumbExclusion` already checks. This applies to both Basic and Bearer requests.

## 4. Outcomes

| Situation | Result |
|---|---|
| Valid token, account enabled, and every per-request check passes ([data-model §6](../data-model.md)) | The request runs as `ServiceAccountAuthentication` with name = the account id. |
| Account disabled or deleted, token revoked or expired, rule deleted, or provider removed | `401 Unauthorized` with a `WWW-Authenticate: Basic realm="Jenkins"` header and **no** reason in the body. The failure is logged at FINE, and `SecurityListener.fireFailedToAuthenticate` fires. |
| Permission outside the effective scope | `403` (or `404` where the item isn't visible), exactly as for a human user without the permission. |
| Any interactive login, `j_spring_security_check`, remember-me cookie, or session resolving to a service-account id through a non-service-account authentication | Rejected by `ServiceAccountIdentityGuardFilter`: the security context is cleared, the session is invalidated, and the response is `401`. |
| Open CLI connection after disable or scope reduction | Subsequent permission checks inside the command fail, because checks re-read in-memory state. |

## 5. Permission semantics for a ServiceAccountAuthentication

| Target | Granted |
|---|---|
| `Jenkins` root | `Overall/Read` only (FR-013). |
| Item or view inside a granted folder subtree | Permissions in the effective scope grant for that subtree, plus permissions they imply (for example, `Item/Read` implies `Item/Discover`). |
| Anything else (other items, nodes, computers, clouds, users, global config) | Nothing. |
| Service-account management, trust rules, active-token revocation, provider configuration | Always denied, regardless of scope (FR-015). |

The configured `AuthorizationStrategy` is **not consulted** for service-account authentications (FR-012). Its behavior for all other authentications is unchanged (FR-051).

## 6. Events and counters (FR-049)

- `SecurityListener.fireAuthenticated2` runs on success. It is coalesced to at most one event per token per minute; the counters still increment on every request.
- `ServiceAccountMetrics`:
  - `tokenAuthentications{type=static|exchanged}`
  - `exchanges{provider,result}`
  - `activeServiceAccounts`: enabled accounts that authenticated in the last 30 days.

  Exported at `GET /manage/serviceAccounts/api/json?tree=metrics[*]` (requires Administer).
