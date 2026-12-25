# Contract: Token Exchange

External contract used by the GitHub Action, GitLab component, Terraform provider and others. It follows RFC 8693. Parameter names need checking against PRD §8.2 ([R18](../research.md#r18-points-to-check-against-the-prd)).

## Request

`POST /api/workload-identity/token`, `Content-Type: application/x-www-form-urlencoded`, no authentication, body at most 64 KiB.

| Parameter              | Required    | Value                                                  |
| ---------------------- | ----------- | ------------------------------------------------------ |
| `grant_type`           | yes         | `urn:ietf:params:oauth:grant-type:token-exchange`      |
| `subject_token`        | yes         | The workload's OIDC token                              |
| `subject_token_type`   | yes         | `urn:ietf:params:oauth:token-type:jwt` or `…:id_token` |
| `requested_token_type` | no          | Only `urn:ietf:params:oauth:token-type:access_token`   |
| `service_account`      | recommended | Service account UID                                    |
| `expires_in`           | no          | Requested lifetime, a positive whole number of seconds |

`actor_token`, `scope`, `resource` and `audience` are refused with `invalid_request` rather than ignored. Repeated parameters are refused. Parameters are read from the body only, so tokens in the URL are refused.

## Success: `200`

```json
{
  "access_token": "glwi_…",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer",
  "expires_in": 3600,
  "service_account": "fe1xejlha91xce",
  "role": "Admin"
}
```

All responses carry `Cache-Control: no-store`.

**Lifetime**: the smallest of the requested value, the policy maximum and the instance maximum. If nothing is requested, it is 1 hour or the permitted maximum if that is lower.

## Failure

```json
{
  "error": "invalid_grant",
  "error_description": "No trust policy accepted this token. Presented: issuer=https://token.actions.githubusercontent.com, audience=https://grafana.example.com, subject=repo:brightline/dashboards-v2:ref:refs/heads/main, repository=brightline/dashboards-v2, ref=refs/heads/main. Reference: wix_9f2c….",
  "reason": "no_matching_policy",
  "reference_id": "wix_9f2c…",
  "presented": {
    "issuer": "https://token.actions.githubusercontent.com",
    "audience": ["https://grafana.example.com"],
    "subject": "repo:brightline/dashboards-v2:ref:refs/heads/main",
    "claims": { "repository": "brightline/dashboards-v2", "ref": "refs/heads/main" }
  }
}
```

`default_audience` is added when the token's audience does not contain the instance's public URL. `error_description` repeats the important values, because many clients print only that field. It is limited to the characters RFC 6749 allows.

| Status | `error`                   | `reason`                                                                             | When                                                                |
| ------ | ------------------------- | ------------------------------------------------------------------------------------ | ------------------------------------------------------------------- |
| 400    | `invalid_request`         | `malformed_request`                                                                  | Bad or missing parameter, unreadable token, `glwi_` token presented |
| 400    | `unsupported_grant_type`  | `malformed_request`                                                                  | Other `grant_type`                                                  |
| 400    | `invalid_grant`           | `unsupported_algorithm`                                                              | Unsigned, HMAC or unknown algorithm                                 |
| 400    | `invalid_grant`           | `invalid_signature`                                                                  | No key verifies the token                                           |
| 400    | `invalid_grant`           | `token_expired`, `token_not_yet_valid`, `missing_expiry`                             | Time claims                                                         |
| 400    | `invalid_grant`           | `no_matching_policy`                                                                 | Nothing matched                                                     |
| 400    | `invalid_grant`           | `ambiguous_match`                                                                    | Matches in several orgs; advises naming the service account         |
| 400    | `invalid_grant`           | `role_exceeds_service_account`, `role_mapping_failed`, `role_mapping_invalid_result` | After a full match; may name the service account                    |
| 413    | `invalid_request`         | `request_too_large`                                                                  | Body over the limit                                                 |
| 429    | `temporarily_unavailable` | `rate_limited`                                                                       | With `Retry-After`                                                  |
| 503    | `temporarily_unavailable` | `issuer_keys_unavailable`                                                            | Keys could not be obtained                                          |
| 404    | none                      | none                                                                                 | Feature off for the instance                                        |

## Guarantees

1. `no_matching_policy` is identical, apart from the reference ID, in all of these cases: the named account does not exist, exists without a match, is disabled, is in an org with the feature off, or no policy uses the issuer. The history records the real reason (`service_account_disabled`, `policy_disabled`, `org_disabled`, `audience_mismatch`, `condition_failed`) for managers only.
2. No failure contains policy names, org details, expected values, issuer response content or network details.
3. A policy's audience mismatch is reported as `no_matching_policy`.
4. Verification does not depend on `service_account`.

## Processing order

1. Size and client-address limit, then parameters.
2. Read the issuer and algorithm without trusting them. Load enabled policies for the issuer.
3. Verify the signature, then the time claims.
4. Apply the issuer and subject limit.
5. Evaluate audience and conditions. With `service_account`, only its policies.
6. Refuse if matches span orgs. Otherwise the most conditions wins, then the most recently updated, then the lowest ID.
7. Work out the role from current database state, issue the token, record the exchange.

Policy, account and org state are read from the database on every exchange, never from the snapshot (FR-026).

## Using the token

`Authorization: Bearer glwi_…`, or basic auth with user `api_key`. Failures return `401` with one of these message IDs: `workload-identity.invalid`, `.expired`, `.revoked`, `.organization-mismatch`, `.unavailable`.
