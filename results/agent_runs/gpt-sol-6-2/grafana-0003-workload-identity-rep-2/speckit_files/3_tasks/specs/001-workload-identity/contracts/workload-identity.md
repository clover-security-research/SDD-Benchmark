# Workload Identity Interfaces

Paths, extension fields and configuration keys below are proposed for this feature.

## Token exchange

`POST /api/serviceaccounts/token-exchange` accepts `application/x-www-form-urlencoded` without a Grafana session. Follow [RFC 8693](https://www.rfc-editor.org/rfc/rfc8693.html) request and response framing.

| Form field | Value |
| --- | --- |
| `grant_type` | `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token` | Workload OIDC token |
| `subject_token_type` | `urn:ietf:params:oauth:token-type:id_token` or `urn:ietf:params:oauth:token-type:jwt` for projected workload JWTs |
| `requested_token_type` | Optional `urn:ietf:params:oauth:token-type:access_token` |
| `service_account_uid` | Optional target UID. Reject ambiguous resolution among eligible accounts. |
| `requested_lifetime_seconds` | Optional positive integer, capped by policy and instance settings |

A successful JSON response has `access_token` with prefix `glwi_`, `issued_token_type` set to the access-token URN, `token_type` set to `Bearer`, `expires_in`, `service_account_uid` and `effective_role`. Token responses use `Cache-Control: no-store`. Send the credential in `Authorization: Bearer` to existing service-account entry points. An explicit `X-Grafana-Org-Id` must match the issuing org.

Invalid requests use HTTP 400 and OAuth-style error fields. Invalid grants include a correlation ID and a stable reason code such as `invalid_signature`, `invalid_time` or `policy_mismatch`. Signature and time reasons carry no account details. Verified and independently bound callers can also receive scoped org, account and policy identifiers and an array of failed checks with approved expected and actual values. Unknown or ambiguous attribution yields generic mismatch. Rate exhaustion returns HTTP 429 with `Retry-After`.

## Management

Relative paths below use the existing `/api/serviceaccounts/:serviceAccountId` prefix and org-scoped account resolution.

| Method and path | Authorization and behavior |
| --- | --- |
| GET `/workload-identity/policies` | Account read. Return current policy summaries and applicable actions. |
| POST `/workload-identity/policies` | Account Admin or org admin. Create policy and return it with generated UID. |
| PATCH or DELETE `/workload-identity/policies/:policyUid` | Account Admin or org admin. Edit fields including enabled state, or delete. |
| GET `/workload-identity/exchanges` | Account read. Return newest attributable results first with cursor paging limited to the retained window. |
| POST `/workload-identity/check-issuer` | Account Admin or org admin. Accept draft issuer settings and return sanitized discovery and usable-key status. |
| POST `/workload-identity/check-policy` | Account Admin or org admin. Accept a policy draft and either a sample OIDC token or a scoped history ID. Return verification or replay status, per-condition status and role evaluation. Replay marks unavailable comparisons and role results as indeterminate. |

Management JSON follows Grafana API conventions. Require the caller's resolved org and account scope before accessing any policy or history ID. Use 400 for validation errors, 403 for prohibited actions and 404 for absent resources within scope. Return 409 on policy quota exhaustion. Check routes issue no credential. UI actions use this same contract. Place workload history under Exchanges and existing service-account tokens under Tokens.

## Configuration and clients

Use the `workloadIdentity` flag and a disabled-by-default `[workload_identity]` section. Proposed keys are `enabled`, `max_lifetime` (12h), `issuer_cache_duration` (15m), `rate_limit_per_minute` (600), `history_size` (500) and `allowed_destinations`. Use existing org settings authorization for the org-level exchange toggle. GitHub Actions requests the configured audience and supplies the exchanged value as `GRAFANA_AUTH`. GitLab CI uses job-issued identity tokens. Terraform and grafanactl take tokens from environment or file and renew before expiry. Operator and Alloy use projected Kubernetes tokens and reread the file for renewal.
