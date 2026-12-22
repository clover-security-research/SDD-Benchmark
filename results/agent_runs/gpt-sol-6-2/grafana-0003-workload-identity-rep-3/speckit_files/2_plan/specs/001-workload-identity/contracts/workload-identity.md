# Workload identity interfaces

## Token exchange

`POST /api/login/workload-identity/token` accepts an anonymous HTTPS form request with `Content-Type: application/x-www-form-urlencoded`. Authenticate the submitted identity through policy verification. Apply bounded parsing and reject repeated fields.

| Field | Contract |
| --- | --- |
| `grant_type` | Required, `urn:ietf:params:oauth:grant-type:token-exchange` |
| `subject_token_type` | Required, JWT or ID token using its RFC 8693 URN |
| `subject_token` | Required, signed expiring platform OIDC identity |
| `requested_token_type` | Optional, `urn:ietf:params:oauth:token-type:access_token` |
| `service_account_uid` | Optional account selector. Restrict eligibility to this UID, with no cross-account fallback. Ambiguous resolution fails. |
| `requested_lifetime` | Optional positive whole seconds. Defaults to the policy maximum and caps at the smaller of policy and instance limits. |

Unsupported grant types and malformed protocol requests produce OAuth protocol errors. Rejected identities, invalid lifetime values, disabled issuance and throttled grants return HTTP 400 with `error: invalid_grant` and a safe `error_description`. Failures without safe targeted attribution receive the same generic grant message. Targeted verified callers may see a failed check or claim name where safely attributable. Never disclose values, names, or IDs from account or policy state in grant errors. Omit actor delegation, caller-selected scope/resource and refresh tokens from the supported profile.

Success returns HTTP 200 and JSON with `access_token` (opaque `glwi_` credential), `issued_token_type` (access-token URN), `token_type` (`Bearer`), `expires_in` (seconds), `service_account_uid` and `role`. Set `Cache-Control: no-store` and `Pragma: no-cache` on exchange responses. Existing service-account auth transports accept the issued credential. An explicit malformed or different org selector fails; otherwise the credential determines the org.

Protocol reference [RFC 8693](https://www.rfc-editor.org/rfc/rfc8693.html).

## Management API and UI

Paths below are relative to `/api/serviceaccounts/:serviceAccountId/workload-identity`, resolved inside the authenticated org.

| Method and path | Permission | Behavior |
| --- | --- | --- |
| GET `/policies` | Account read | Return configured policies and issuer presets/defaults. |
| POST `/policies` | Account Admin or owning org Admin | Create policy and return it with UID and revision. Return 409 when cap is reached. |
| PATCH `/policies/:uid` | Account Admin or owning org Admin | Edit fields or set enabled state. Require current revision and return 409 on concurrent changes. |
| DELETE `/policies/:uid` | Account Admin or owning org Admin | Delete the policy. |
| POST `/checks/issuer` | Account Admin or owning org Admin | Evaluate draft issuer configuration and return reachability, issuer match, key status and safe failure detail, including upstream status when known. Pasted keys report network checks as skipped. |
| POST `/checks/policy` | Account Admin or owning org Admin | Accept a policy UID or complete draft policy with a fresh subject token. Return verification and per-condition outcomes and mapped role when evaluable. No credential or original token in response or history. |
| GET `/exchanges` | Account read | Newest-first capped exchange and check outcomes, ordered by timestamp then record ID. |

Policy bodies carry name, issuer type, issuer, audience, optional JWKS, conditions, optional role mapping, lifetime seconds and enabled. Invalid input returns 400. Use existing scoped error conventions for unauthorized and missing resources. The Trust Policies editor and Exchanges view use these routes. The editor shows empty-condition trust, condition preview and mapped Admin delegation. Presets suggest repository/ref/environment for GitHub, project path/ref for GitLab and subject for Kubernetes.

GET and PUT `/api/org/service-account-settings` expose and update `workloadIdentityOptOut` for the current org to org Admins. The account UI consumes an effective availability indicator without needing org settings write access.

## Operator configuration

Plan an instance `[workload_identity]` section with `enabled=false`, `max_lifetime=12h`, `issuer_cache_ttl=15m`, `exchanges_per_minute=600`, `history_limit=500` and `private_verification_destinations` for explicitly approved HTTPS destinations. Pair enablement with the `workloadIdentity` rollout toggle. Validate limits at startup and let operators permit private issuer and key hosts independently. Neither policy authors nor token contents can expand network access. Issuer defaults are `https://token.actions.githubusercontent.com` and `https://gitlab.com`; use configured exact issuers for other presets. Default policy lifetime is one hour, capped by the instance ceiling, and default audience is Grafana's instance root URL.

## Client integration

- GitHub Actions requests an ID token with the Grafana audience and makes the exchanged access token available to later job steps. Preview targets github.com. GitLab CI uses an `id_tokens` audience and exports the exchanged token to the current job environment. Both mask bearer material and surface only sanitized errors.
- Terraform and grafanactl accept an upstream token from environment or a file and use `expires_in` to exchange before Grafana expiry. Re-read the file for fresh identity, coalesce concurrent renewals and surface an actionable failure if only expired upstream identity is available.
- Grafana Operator and Alloy read the projected service account token from a file, request projection with Grafana's audience and re-read on renewal. Cache access tokens in memory per instance/audience/account selector. Keep existing static credentials as a separate supported auth option.
- Preview release acceptance requires the GitHub Action and Terraform provider support. Client maintainers own the separately versioned releases.
