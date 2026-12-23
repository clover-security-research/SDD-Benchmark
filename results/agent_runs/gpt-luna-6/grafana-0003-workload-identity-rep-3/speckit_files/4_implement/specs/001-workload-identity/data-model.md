# Data Model: Workload Identity for Service Accounts

## Organization Workload Identity Settings

One row per organization controls whether its service accounts may use workload identity.

| Field | Type | Rules |
| --- | --- | --- |
| `org_id` | int64 | Required; unique; references the owning organization. |
| `enabled` | boolean | Required; defaults to false. |
| `updated_at` | timestamp | Required; updated on change. |
| `updated_by` | int64/UID | Admin principal that last changed the setting. |

Instance settings are held in Grafana configuration rather than this row: feature enablement (default false), maximum credential lifetime (default 12 hours), issuer key cache duration (15 minutes), unknown-key refresh interval (30 seconds), per issuer/subject exchange limit (600 per minute), and visible history size (500).

## Service Account Trust Policy

An independently enabled trust rule owned by exactly one service account and organization.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | int64 | Primary key. |
| `uid` | string | Stable public identifier used by management routes. |
| `service_account_id` | int64 | Required owner; references a service account. |
| `org_id` | int64 | Required organization boundary; must match the owner. |
| `name` | string | Required, non-empty; unique within a service account. |
| `provider` | enum | `github`, `gitlab_com`, `gitlab_self_managed`, `kubernetes`, or `oidc`; presets seed initial issuer/condition values only. |
| `issuer` | string | Required OIDC issuer string; exact match against validated `iss`. Parse it for safe discovery/JWKS retrieval without changing the comparison value. |
| `audience` | string | Required; defaults to the Grafana public base URL. Token `aud` may be a string or string array and must contain this exact audience. |
| `conditions` | JSON array | Optional; at most 50 conditions; each has an RFC 6901 JSON Pointer claim path, operator (`eq`, `glob`, `in`), and string or string-set operand. All conditions must pass. Glob uses `*` for zero or more characters including `/` and `?` for one character. |
| `role_mapping` | JSON/null | Optional RFC 6901 JSON Pointer claim path and explicit string-value-to-role map. Output roles are Viewer, Editor, or Admin. Missing/unmapped claim falls back to the service-account role. Unsupported configured or runtime roles fail closed. |
| `max_credential_lifetime_seconds` | int64 | Positive; defaults to 3,600; no greater than the instance maximum. |
| `manual_jwks_encrypted` | bytes/null | Optional encrypted key set for an unreachable Kubernetes issuer; validate supported key types and issuer association on write. |
| `enabled` | boolean | Required; defaults false. Disabled policies cannot match new exchanges. |
| `last_used_at` | timestamp/null | Refreshed from successful exchanges with throttled/batched writes; displayed in the policy list. |
| `created_at`, `updated_at` | timestamps | Required; `updated_at` is the tie-breaker for equal-specificity matches. |
| `created_by`, `updated_by` | int64/UID | Required audit principals. |

**Validation**: A service account can own no more than 20 policies. Validate provider, URL scheme, issuer, audience, condition shape and operator, role set, lifetime, and manual JWKS on create/update. Reject malformed JSON Pointers and excessive policy input sizes. Equality/glob require a string claim; membership accepts a string or string array. Private OIDC issuers are supported; remote discovery/JWKS fetches are HTTPS-only, bounded by time and response size, block link-local/cloud metadata targets, allow private-network destinations only for the explicitly configured issuer and its discovered JWKS endpoint, and restrict redirects to the same origin.

**Relationships**: One service account has zero to 20 policies. Each policy has zero or many exchange-history entries and workload credential grants.

## External Workload Identity Token

An input JWT issued by the configured OIDC provider. It is validated for signature, issuer, audience, expiry, and not-before with at most 60 seconds of clock skew before its claims are evaluated. Relevant fields are `iss`, `sub`, `aud`, `exp`, `nbf`, and provider-specific claims. Tokens with missing/invalid claim shape fail closed.

The token is not a Grafana credential. A copy retained for exchange history and policy re-check is encrypted. The exchange rate-limit key is a one-way digest of issuer and subject, not a metric or log label.

## Workload Credential Grant

A short-lived Grafana credential associated with a single service account and organization.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | int64 | Primary key and credential ID recorded in success history. |
| `credential_digest` | bytes | Required digest of an opaque random secret; never store or return after the one-time exchange response. Credential text uses the `glwi_` prefix. |
| `service_account_id` | int64 | Required; service account identity represented by the credential. |
| `org_id` | int64 | Required and immutable; must match service account organization. |
| `policy_id` | int64 | Required source policy. |
| `effective_role` | enum | Required Viewer, Editor, or Admin after role mapping/fallback. Authn uses this per-grant role. |
| `expires_at` | timestamp | Required; no later than the request, policy, and instance limits. |
| `created_at` | timestamp | Required issue time. |
| `revoked_at` | timestamp/null | Optional immediate revocation marker. |

**Authentication rules**: A dedicated authn client resolves a `glwi_` secret by digest, rejects expired/revoked grants, and verifies the associated service account remains usable. The returned identity stays in the grant's organization and uses the grant's effective role. It is not listed by ordinary service-account token APIs. Disabling or deleting a policy prevents new exchanges; an already issued credential remains usable until its expiry unless explicitly revoked or the service account is disabled/deleted.

## Exchange History Entry

An immutable parent record for each exchange attempt. Policy evaluation rows associate it with the service accounts whose policies were considered, so one attempt can appear in more than one service-account history without duplicating its encrypted token payload.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | int64 | Primary key. |
| `occurred_at` | timestamp | Required; indexed for chronological history reads. |
| `issuer_type` | enum | Bounded value derived from provider preset or `oidc`, with `unknown` for unattributed failures; used for metrics. |
| `outcome` | enum | `success` or `failure`. |
| `reason_code` | enum/string | Safe, bounded reason code; human-readable details may include expected/actual claims only in authorized API responses, not logs/metrics. |
| `presented_token_encrypted` | bytes | Encrypted copy for authorized historical re-check. |
| `claims_encrypted` | bytes | Encrypted parsed claims for authorized review. |
| `credential_id` | int64/null | Set on success; refers to workload credential grant. |
| `effective_role` | enum/null | Set on success. |
| `credential_expires_at` | timestamp/null | Set on success. |

## Exchange Policy Evaluation

An association between an exchange attempt and one candidate service-account policy. This supports per-service-account history and the multi-policy failure detail in exchange errors.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | int64 | Primary key. |
| `exchange_id` | int64 | Required parent exchange attempt. |
| `service_account_id` | int64 | Required service account whose policy was considered or explicitly selected; indexed with `exchange_id`. |
| `org_id` | int64 | Required; copied from the owning account for scoped queries. |
| `policy_id` | int64/null | Candidate policy when known; null for issuer/token validation failures associated with an account but before policy evaluation. |
| `policy_checks` | JSON array | Per-condition pass/failure with expected and actual values, subject to read permission. Empty when token validation failed before policy evaluation. |
| `reason_code` | string/null | Policy-specific mismatch or validation result. |

**History query and retention**: Users with service-account read permission can view the newest 500 exchange attempts associated with that service account, including token and claims as required by the spec. A manager can re-check a prior attempt by its exchange ID. If a target service account was supplied, record validation failures against that account; otherwise associate validated or issuer-identifiable attempts with each candidate service account, without treating unverified claims as policy matches. Only service-account Admins or org admins may re-run policy checks. Maintain lookup indexes on `(service_account_id, exchange_id)` and attempt time; apply bounded cleanup so no more than the newest 500 attempts per service account remain available. Never log encrypted payloads, decrypted tokens, or full claims.

The service-account history API projects the parent exchange data together with its evaluation rows. A malformed request that cannot be associated with an organization or candidate service account remains in server logs but is not visible in a per-service-account history list.

## Service Account Manager

Authorization is evaluated through Grafana's existing service-account resource permissions. Read permission permits policy and exchange-history inspection. The existing Admin permission/action set on the service account or organization-admin permission is required for policy mutation and checking. Organization-level availability changes require org-admin permission. Instance configuration is controlled by the Grafana operator.

## State Transitions

```text
Trust policy: draft -> disabled -> enabled -> disabled -> deleted
Exchange:     received -> token_validated -> policies_evaluated -> issued | rejected
Credential:   active -> expired | revoked
History:      appended -> visible among newest 500 -> pruned
```

An exchange does not move a policy out of its enabled state. A disabled/deleted policy is excluded from subsequent exchange matching immediately.
