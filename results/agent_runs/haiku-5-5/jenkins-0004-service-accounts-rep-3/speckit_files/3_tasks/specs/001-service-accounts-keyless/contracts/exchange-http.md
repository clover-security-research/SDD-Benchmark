# Contract: Token Exchange (HTTP)

**Covers**: FR-023, FR-024, FR-025, FR-027, FR-028, FR-030, A18 · **Research**: R-3, R-4, R-5, R-9

## Endpoint

`POST {rootUrl}/service-accounts/exchange`

- **Authentication**: none. The ID token in the body is the only credential. No session, crumb, or API token is needed (FR-023). Exempt from the crumb check by `ServiceAccountExchangeCrumbExclusion` (R-3).
- **Method**: `POST` only (`@RequirePOST`). Other methods return 405.
- **Request body**: `application/json`, at most 16 KiB (R-9).

```json
{
  "account": "team-payments/deployer",
  "id_token": "<compact JWS, RS256>"
}
```

| Field | Required | Rules |
|---|---|---|
| `account` | yes | Service-account id `<folder>/<name>`. |
| `id_token` | yes | Compact JWS. Only RS256 accepted. |

Any other field is ignored. The endpoint never reads `Authorization`.

## Success: `200 OK`

```json
{
  "token": "<opaque token value, shown once to the caller>",
  "expiresAt": "2026-12-24T18:00:00Z",
  "accountId": "team-payments/deployer",
  "rule": "main-deploys"
}
```

- `token` is used with `Authorization: Bearer <token>` on later requests (see token-auth.md).
- `expiresAt` is ISO-8601 UTC: the earlier of the rule lifetime (clamped to the controller maximum, A11) and the ID token's `exp`.
- `rule` is the matched rule's name (FR-023).
- A reused token (FR-028) returns the same `token` and `expiresAt` as the earlier response, while it has ≥10 minutes left.

## Failure: `4xx`

```json
{
  "error": "no_matching_rule",
  "message": "No trust rule on team-payments/deployer matches this pipeline run. Check the repository, branch, event, and workflow in the rule tester.",
  "reason": "NO_MATCHING_RULE"
}
```

| HTTP | `reason` | When (FR-030) |
|---|---|---|
| 400 | `MALFORMED` | Body not JSON, missing fields, token not three JWS parts, or `alg` is not RS256. |
| 401 | `BAD_SIGNATURE` | Signature does not verify against the provider's key for `kid`. |
| 401 | `EXPIRED` | `exp` is in the past (beyond leeway). |
| 401 | `NOT_YET_VALID` | `nbf` is in the future (beyond leeway). |
| 401 | `WRONG_AUDIENCE` | `aud` is not this controller's root URL. |
| 401 | `UNKNOWN_ISSUER` | `iss` does not match any registered provider. Message: "no provider registered for this issuer". Nothing is fetched from the issuer (edge case). |
| 401 | `KEYS_UNAVAILABLE` | Provider has never fetched keys, or the `kid` is still unknown after one refresh. |
| 403 | `DISABLED_ACCOUNT` | Account is disabled (FR-007). |
| 404 | `UNKNOWN_ACCOUNT` | No account with this id. |
| 403 | `NO_MATCHING_RULE` | No rule of the account matches the normalized claims (FR-025). |

Status codes are a proposal; the reason code is the stable part. Responses do not echo the ID token or claims. Those are visible to folder members through the history page (FR-037), not here.

## Behavior notes

- **Rule order**: first matching rule in the account's list (FR-025).
- **Idempotent**: the same valid ID token can be exchanged repeatedly while valid (FR-027, US2-5).
- **Pull requests**: a GitLab `merge_request_event` is read as `pull_request`; a GitHub `pull_request` uses `base_ref` as branch (FR-026, A9).
- **Race**: concurrent exchanges for one reuse key mint at most one token (FR-028, SC-004).
- **Recording**: every attempt, success or failure, adds one entry to the account's in-memory history (FR-029). Attempts for unknown accounts are not recorded, because there is no account to attach them to.

## Example

```bash
curl -sS -X POST "https://jenkins.example.com/service-accounts/exchange" \
  -H "Content-Type: application/json" \
  --data-binary @body.json
```

`body.json` is built from the CI runner's ID token. The token must not be printed to logs. Use `--form-string` or a file for untrusted values.

## Compatibility

New path, no existing consumers. Adding fields to the response is compatible. Removing or renaming `reason` values is a breaking change.
