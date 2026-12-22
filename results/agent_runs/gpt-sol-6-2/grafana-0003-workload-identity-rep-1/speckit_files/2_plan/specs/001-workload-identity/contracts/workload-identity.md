# Workload Identity HTTP and UI Contract

These are planned interfaces. Paths are relative to the Grafana public root, including any configured subpath.

## Exchange

`POST /api/workload-identity/token` accepts `application/x-www-form-urlencoded`. It requires no Grafana session. Use TLS and return `Cache-Control: no-store`.

| Parameter | Value |
|---|---|
| `grant_type` | Required. `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token_type` | Required. `urn:ietf:params:oauth:token-type:jwt` |
| `subject_token` | Required OIDC identity JWT |
| `requested_token_type` | Optional. Defaults to `urn:ietf:params:oauth:token-type:access_token` |
| `service_account_uid` | Optional exact UID candidate filter. Omission searches eligible policies across the instance. |
| `expires_in` | Optional positive integer seconds. Cap at the policy limit. |

On HTTP 200 return JSON containing `access_token` (opaque to clients, prefix `glwi_`), `issued_token_type` (access token URN), `token_type` (Bearer), `expires_in`, `service_account_uid` and `role`. Treat expiration as a hard boundary and exchange a fresh workload identity before expiry.

Use HTTP 400 `invalid_request` for malformed envelopes, duplicate fields or invalid explicit lifetimes, and `unsupported_grant_type` for unsupported grants. Identity and policy failures return HTTP 400 `invalid_grant` with a bounded `reason` such as `invalid_token`, `invalid_signature`, `expired_token`, `token_not_yet_valid`, `audience_mismatch`, `claim_mismatch`, `role_denied` or `no_matching_policy`. A verified claim-condition failure may include `failed_claims`, limited to disclosure-safe claim names already present in the verified token or standardized names. Across instance-wide candidates, expose only diagnostic information safe to disclose independently of tenant or policy existence. Keep expected values, policy/account identity and raw credential data out of responses. Return HTTP 429 `rate_limited` with `Retry-After`. Return HTTP 503 for unavailable exchange infrastructure and make globally disabled issuance unavailable without account-dependent details.

A successful response can be presented as `Authorization: Bearer <access_token>` on Grafana routes that accept service-account credentials. With no organization selector, use the issuing org. Any explicit org selector must be well formed and equal the issuing org. Preserve existing service-account route authorization with the issued role as a ceiling.

## Management

Under `/api/serviceaccounts/{serviceAccountId}`, use the existing organization-aware account resolver. Read requires scoped service-account read. Changes and checks require scoped service-account Admin or in-org org admin. Use ordinary Grafana API error responses, with 400 for invalid inputs, 409 for limit conflicts and existing scoped authorization/not-found behavior.

| Method and suffix | Request and response |
|---|---|
| GET `/trust-policies` | 200 with policies and editable-permission metadata |
| POST `/trust-policies` | Policy fields from the data model, excluding server-owned IDs/timestamp. 201 with created policy. |
| PATCH `/trust-policies/{policyUid}` | Mutable field subset, including enabled. 200 with updated policy. |
| DELETE `/trust-policies/{policyUid}` | 204 on deletion |
| POST `/trust-policies/check-issuer` | Draft issuer and trust-source inputs. 200 with reachability, sanitized discovery/key summary and safe result code. |
| POST `/trust-policies/check-policy` | Draft or saved policy and fresh identity token. 200 with verification category, condition outcomes and resulting role when applicable. Dry run issues no credential and creates no exchange history. |
| GET `/exchanges` | 200 with newest attributable records first, capped at configured history size. Include issuance metadata only on success. |

`PATCH /api/org/workload-identity` accepts `{ "enabled": false }` or `true` and returns the saved organization setting. Restrict it to org admins operating within the selected organization. Instance configuration remains operator-owned.

## UI behavior

Within service-account details, show policy management and Exchanges to scoped readers when the feature is available. Enable mutation and checks for scoped account Admin or org admin. The editor provides GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes and generic OIDC presets, editable audience, condition preview and Kubernetes public JWKS input. Check forms clear supplied token values after use and avoid client-side persistence. Show empty, loading, validation and error states using existing Grafana UI patterns. Use Exchanges for workload issuance metadata and the existing Tokens view for static tokens.
