# Contract: Token Exchange Endpoint

Public, stable contract for client integrations (GitHub Action, GitLab CI component, Terraform provider, CLI, Grafana Operator, Alloy) — FR-018 – FR-025, FR-041.

## Request

```http
POST /api/workload-identity/token HTTP/1.1
Host: grafana.example.com
Content-Type: application/x-www-form-urlencoded
Accept: application/json

grant_type=urn:ietf:params:oauth:grant-type:token-exchange
&subject_token=<identity token, compact JWS>
&subject_token_type=urn:ietf:params:oauth:token-type:id_token
&service_account=<optional service account UID>
&requested_lifetime=<optional seconds>
```

| Parameter | Required | Rules |
|-----------|----------|-------|
| `grant_type` | yes | exactly `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token` | yes | ≤ 16 KB, compact JWS (3 segments) |
| `subject_token_type` | yes | `urn:ietf:params:oauth:token-type:id_token` or `urn:ietf:params:oauth:token-type:jwt` |
| `service_account` | no | SA UID; restricts evaluation to that SA's enabled policies (FR-020). Unknown UID behaves exactly like "no matching policy" (no existence oracle). |
| `requested_lifetime` | no | positive integer seconds; clamped to the policy maximum; `0`, negative or non-numeric → `invalid_request` |
| `requested_token_type`, `audience`, `resource`, `scope` | no | ignored if present (reserved) |

- No `Authorization` header is required or used. Requests carrying a Grafana session cookie are processed identically (the cookie is ignored).
- `X-Grafana-Org-Id` is ignored on this endpoint; the org is determined by the matched policy.
- Route exists only when the `workloadIdentity` toggle and `[workload_identity] enabled` are both on; otherwise `404`.

## Success — `200 OK`

```json
{
  "access_token": "glwi_eyJhbGciOiJFUzI1NiIsImtpZCI6Ii4uLiIsInR5cCI6Imdsd2krand0In0....",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer",
  "expires_in": 3600,
  "service_account_uid": "ci-dashboards-uid",
  "role": "Admin",
  "exchange_id": "wix_01JF3Y8Q8M2N4K5P6R7S8T9V0W"
}
```

Headers: `Cache-Control: no-store`, `Pragma: no-cache`.

## Failure — `400 Bad Request`

```json
{
  "error": "invalid_grant",
  "error_description": "no trust policy matched. Token: iss=https://token.actions.githubusercontent.com aud=https://grafana.example.com sub=repo:brightline/dashboards-v2:ref:refs/heads/main repository=brightline/dashboards-v2 ref=refs/heads/main. Reference: wix_01JF3Y...",
  "exchange_id": "wix_01JF3Y8Q8M2N4K5P6R7S8T9V0W",
  "failure_category": "no_matching_policy"
}
```

- `error` is `invalid_request` for malformed form parameters / unsupported grant or token type / bad lifetime, `unsupported_grant_type` for a wrong grant, otherwise `invalid_grant`.
- `failure_category` is one of the enum values in [data-model.md](../data-model.md#failure-category-enum-fr-025).
- `error_description` content rules (FR-025):
  - **Includes**: human-readable category; token's own `iss`, `aud`, `sub`; values **from the token** of claims examined by candidate policies' conditions (union of claim names, values truncated to 256 chars, only when the signature verified); exchange reference.
  - **Excludes**: policy names/UIDs, SA names/IDs/UIDs, org IDs/names, expected values, counts of candidate policies, and anything that varies with the existence of other orgs' policies beyond the category itself.
  - Claims are listed only after signature verification succeeds; for `malformed_token`/`signature_invalid`/`unknown_signing_key`/`issuer_not_trusted` only `iss` (and `kid`) are echoed.
  - `ambiguous_match` description: "more than one service account trusts this token; pass the service_account parameter".

## Rate limiting — `429 Too Many Requests`

```json
{ "error": "rate_limit_exceeded", "error_description": "too many exchanges for this subject; retry after 12s", "exchange_id": "wix_..." }
```

Header `Retry-After: <seconds>`. Per issuer+subject after signature verification (default 600/min); per client address for unverified failures (60/min).

## Ordered checks (FR-019)

1. Form/size/structure → `invalid_request` / `malformed_token`
2. `alg` asymmetric; issuer has ≥1 enabled policy → else `issuer_not_trusted` (no outbound call)
3. Keys (cache → refresh) → `issuer_keys_unavailable` / `unknown_signing_key`
4. Signature → `signature_invalid`
5. `exp` present and valid, `nbf` (60 s leeway) → `token_expired` / `token_not_yet_valid`
6. Post-verify rate limit → `429`
7. Per candidate policy (named SA only, or all enabled policies with this issuer): audience → conditions; org switch; SA enabled
8. Select: 0 matches → most relevant category among `audience_mismatch` / `no_matching_policy` / `org_disabled` / `service_account_disabled` (computed from attributable candidates; when nothing is attributable, `no_matching_policy`); >1 SA → `ambiguous_match`; 1 SA → most specific policy
9. Role mapping → `invalid_role_mapping` / `mapped_role_exceeds_sa_role`
10. Mint token, record history, metrics, log

## Compatibility

- Additive fields may be added to success/error bodies; existing fields and categories will not change meaning within a major version.
- Client libraries should treat unknown `failure_category` values as generic failures and always print `error_description` and `exchange_id`.
