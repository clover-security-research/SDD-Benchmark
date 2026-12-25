# Contract: Token exchange endpoint

**Covers**: FR-020 to FR-026, FR-039, FR-032 to FR-034 (Rule tester reuses the same evaluation). **Stories**: US3, US4, US6, US7.

## Endpoint

- **Method and path**: `POST /service-account-exchange` (relative to the controller root URL).
- **Authentication**: none. The identity token is the credential (spec assumption). No session, no crumb (exempt via `ApiCrumbExclusion`).
- **Content type**: request `application/json`; response `application/json`.
- **Size limit**: request body ≤ 16 KiB; larger bodies get `413` without parsing.
- **Feature flag**: when `jenkins.serviceAccounts.enabled` is false, the path returns `404`.

## Request

```json
{
  "account": "team-payments/deployer",
  "token": "<identity token, compact JWS>"
}
```

- `account`: required, a service-account id.
- `token`: required, a compact JWS string. Must have exactly three segments.

## Success response: `200 OK`

```json
{
  "token": "<exchanged token>",
  "expiresAt": "2026-12-24T18:00:00Z",
  "account": "team-payments/deployer",
  "rule": "main-deploy"
}
```

Fields are the four FR-025 requires. Repeated exchanges within the reuse window return the same `token` (FR-024).

## Refusal responses

All refusals use a JSON body and the same shape:

```json
{ "error": "<short code>", "reason": "<human-readable reason>" }
```

| HTTP | `error` | `reason` (exact text where the spec gives it) | Trigger |
|---|---|---|---|
| 400 | `malformed` | "identity token is not a compact JWS" | Wrong segment count or bad base64url. |
| 400 | `malformed` | "request body is not valid JSON with account and token" | Parse or missing fields. |
| 400 | `unsupported-algorithm` | "identity token algorithm is not RS256" | `alg` other than `RS256`, including `none`. |
| 401 | `unknown-issuer` | "issuer is not a registered identity provider: `<issuer>`" | Issuer not registered (US3-4). |
| 401 | `keys-unavailable` | "no signing keys have been fetched yet for issuer `<issuer>`" | Provider never produced keys (edge case). |
| 401 | `unknown-key` | "the identity token's key is not in the provider's key set" | Unknown `kid` after one refresh. |
| 401 | `bad-signature` | "identity token signature is invalid" | Signature fails. |
| 401 | `expired` | "identity token has expired" | `exp` past, beyond 60 s skew. |
| 401 | `not-yet-valid` | "identity token is not valid yet" | `nbf` future, beyond 60 s skew. |
| 401 | `bad-audience` | "identity token audience does not match this controller's root URL" | `aud` ≠ root URL exactly. |
| 401 | `no-root-url` | "this controller has no root URL configured, so exchanges are refused" | Root URL unset. |
| 404 | `unknown-account` | "no service account with id `<account>`" | Account id not found. |
| 403 | `account-disabled` | "account disabled" | Account disabled (FR-026). |
| 403 | `no-matching-rule` | "no matching rule" | No rule matched (FR-022). Per-rule reasons are in history, not in this response. |
| 403 | `pr-needs-event-rule` | "pull request runs need a rule that names the pull request event" | PR run, and every rule that would otherwise match omits Event (US4-1). |
| 500 | `internal` | "exchange failed; see controller log" | Unexpected error. Logged at WARNING with no token content. |

**Ordering of checks** (cheapest first, for the unauthenticated path): size → parse → algorithm → issuer lookup → account lookup → `kid` lookup → signature → time claims → audience → account enabled → rules.

**Rule-matching refusal precedence**: if the run is a PR and no rule names the PR event, the response is `pr-needs-event-rule`. Otherwise, if no rule matches, `no-matching-rule`. Both are logged in history with the per-rule reasons.

## Issued token

- **Format**: `base64url(payload-json) "." base64url(HMAC-SHA256(payload))` (research D4). Payload fields are listed in data-model.md (`ExchangedTokenPayload`).
- **Lifetime**: the rule's `lifetime`, capped at the controller maximum at exchange time (edge case). Issued tokens keep their `exp` if the maximum is later lowered.
- **Stored**: nowhere. Only the live-token map entry (D15) holds the string, in memory.

## Normalized claims (provider input)

Mapped per research D11. Claim names were verified in spike S5 against current provider documentation (GitHub OIDC and variables references; GitLab CI/CD ID token and job rules references), checked 2026-12-24.

| Normalized | GitHub Actions claim | GitLab CI claim |
|---|---|---|
| Repository | `repository` (`owner/name`) | `project_path` |
| Branch | `ref` with `refs/heads/` removed. For `pull_request` runs, use `base_ref` (the target branch). | `ref` with `refs/heads/` removed. In merge request pipelines this is the source branch; no target-branch claim exists. |
| Environment | `environment` | `environment` |
| Event | `event_name` (`pull_request` and `pull_request_target` map to PR) | `pipeline_source` (`merge_request_event` maps to PR) |
| Workflow | `workflow` | No `job_name` claim exists. Closest documented claim: `ci_config_ref_uri`. Owner to confirm. |

Normalized values are returned in history and the Rule tester, never the raw token.

## Exchange history entry (FR-032, FR-033)

Visible to folder members with Item/Read on the owning group. Fields: `time`, `provider`, `result`, `matchedRule` or `reasons` (one per rule), `normalizedClaims`, `rawClaims`. **The identity token is never included.**

## Logging

- Refusal: FINE, with `account`, `reason` code, and provider. No token, no claims values beyond repository and branch.
- Success: INFO once per newly minted token (account, rule, provider, repository, branch, run). Reuse is not logged.
- Key refresh failure: WARNING with issuer and error class.

## Compatibility and limits

- No rate limiting in the first release (spec decision). Flagged for security review.
- Endpoint is off when the feature flag is off; no other route changes.
