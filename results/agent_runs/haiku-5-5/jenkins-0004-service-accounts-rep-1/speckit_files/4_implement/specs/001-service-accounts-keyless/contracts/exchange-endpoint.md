# Contract: Token Exchange Endpoint

**Covers**: FR-024 to FR-031, US2, US5 (rule selection and limits), SC-003, SC-006, SC-009.

## Request

```text
POST {rootUrl}/service-accounts/exchange
Content-Type: application/json
(no session, no crumb)

{
  "accountId": "team-payments/deployer",
  "identityToken": "<compact JWS from the CI platform>"
}
```

Form fields `accountId` and `identityToken` are also accepted (same semantics).

## Success: `200 OK`

```json
{
  "token": "<exchanged token>",
  "expiresAt": "2026-12-24T18:00:00Z",
  "accountId": "team-payments/deployer",
  "rule": "main-deploy"
}
```

- `expiresAt` is ISO 8601 UTC (FR-029).
- The same request inside the 10-minute reuse window returns the same token (FR-028).

## Refusals

| HTTP | `reason` | When |
|------|----------|------|
| `403` | `no matching rule` | Account has no rule matching the token's normalized claims (FR-026, US2 scenario 2). The per-rule reasons are recorded in the account history only and are not returned to the caller. |
| `403` | `account disabled` | Account disabled or deleted (FR-030). Deleted and unknown accounts return the same `403 unknown account or no matching rule` text, so existence is not revealed beyond the identifier (edge case). |
| `401` | `invalid identity token` | Malformed, bad signature, wrong `alg`, `exp` passed, `nbf` in future, `aud` mismatch, `iss` with no provider (FR-025). Message names the failing check (for example `audience mismatch`) only when the root URL is set. |
| `503` | `identity provider keys unavailable, retry` | Unknown `kid` and keys cannot be refreshed (edge case). Includes `Retry-After: 60`. |
| `403` | `root URL not configured` | Root URL unset: every exchange is refused with this message (FR-025, Assumptions). Uses `403`, not `5xx`, so it is not mistaken for a server fault; the message tells the administrator what to fix. |

Every refusal that reaches rule evaluation is recorded in the account history with the reason each rule gave (FR-041). Refusals before the account is known (malformed, unknown issuer) are logged with a failed-exchange log line (FR-040) and recorded in the history only when the account is known.

## Rule evaluation

1. Normalize claims for the matched provider (`contracts/identity-claims.md`).
2. Evaluate the account's rules in order. The first rule whose non-empty conditions all match is used (FR-026).
3. A rule with no `event` condition does not match PR or MR runs (FR-021).
4. Matched rule's `limitTo` (if any) and lifetime determine the token.

## Token issued

- Lifetime = rule lifetime (default 1 h), capped by the controller maximum (FR-045).
- Token form and validation: `contracts/token-use.md`.

## Behaviour requirements

- No session, no crumb: the path is exempted by an `ApiCrumbExclusion` and served by an `UnprotectedRootAction` (R-18).
- Refused with `403 root URL not configured` when `Jenkins.get().getRootUrl()` is null (FR-025).
- Latency: p95 ≤ 150 ms with cached keys (SC-009). No JWKS fetch on this path except an unknown `kid`.
- Burst: 256 concurrent exchanges for one account and rule all succeed (SC-006, edge case). The number of new tokens minted per window is not strictly one (spec allows).
- Logging: each exchange logs one line: result, provider, account id, rule (or reason). The identity token is never logged.

## Test cases (acceptance)

- GitHub `main` workflow → success, expiry = now + rule lifetime, rule name returned (US2 s1).
- Same workflow on `feature/x` → `403 no matching rule` (US2 s2).
- Same rule satisfied by GitHub and GitLab tokens (US2 s3).
- Wrong audience, expired, not-yet-valid, unknown issuer, bad signature → `401` with recorded reason (US2 s4).
- Retry with same valid token → success (US2 s5).
- 256 parallel exchanges → all `200` (US2 s6, SC-006).
- Disabled account → `403 account disabled` (US3 s1).
- PR token targeting `main` matches only the PR rule (US5 s1); a rule without `event` does not match (US5 s4).
