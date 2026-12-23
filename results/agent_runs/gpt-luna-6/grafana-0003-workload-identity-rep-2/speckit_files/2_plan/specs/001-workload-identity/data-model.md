# Data Model: Workload Identity for Service Accounts

## Trust policy

An organization-owned rule attached to one Grafana service account. It describes which OIDC identities can exchange for access and what role and lifetime they receive.

| Field | Type | Rules |
|---|---|---|
| `id` | int64 | Primary key. Stable within the Grafana instance. |
| `serviceAccountId` | int64 | Required service account owner; must resolve in the same organization. |
| `orgId` | int64 | Required; copied for scoped queries and checked against the owning service account. |
| `name` | string | Required, trimmed, unique per service account. |
| `issuer` | URL string | Required HTTPS issuer URL (HTTP permitted only under development/test configuration); normalized and matched exactly to the token `iss`. |
| `audience` | string | Required; defaults to the configured Grafana public URL and matches if it appears in the token audience set. |
| `conditions` | array of claim conditions | Optional; at most 50 per policy. Claim names are limited to 256 bytes and each condition has at most 50 expected values of at most 1,024 bytes each. Every configured condition must match. Each condition selects a claim and one of `exact`, `glob`, or `anyOf` comparison with one or more expected values. |
| `roleMapping` | optional claim mapping | Maps one validated claim value to `Viewer`, `Editor`, or `Admin`. Missing/empty output falls back to the service account role; an unsupported value fails closed. |
| `maxLifetimeSeconds` | int64 | Defaults to 3,600 seconds; must be positive and no greater than the configured instance maximum (default 43,200 seconds). |
| `enabled` | bool | Defaults true after creation. Disabled policies cannot issue credentials. |
| `signingKeys` | GSM-encrypted JSON/JWKS bytes, optional | Manager-supplied keys for supported Kubernetes policies when discovery cannot be reached. Encrypt using the organization-scoped Grafana Secrets Manager `EncryptionManager`; never return keys in plaintext after write. |
| `createdAt`, `updatedAt` | timestamp | UTC. `updatedAt` determines policy-selection tie breaks. |

**Relationships and lifecycle**: Many policies belong to one service account; no more than 20 may be enabled or disabled for an account. Deleting a service account deletes its policies and associated exchange history. Disabling or deleting a policy immediately removes it from exchange evaluation.

## Workload identity

An external, signed OIDC JWT presented for exchange. It is not a Grafana user or a persisted Grafana identity. Before claim conditions are evaluated, validate its signature using keys bound to the configured issuer, exact issuer, policy audience, and `exp`/`nbf`/`iat` validity with at most 60 seconds of clock leeway. Claims used for request attribution are captured as a bounded, sanitized snapshot.

## Workload credential

A short-lived Grafana-signed JWT returned after a successful exchange. It carries the Grafana issuer and internal workload-credential audience, service-account subject, organization ID, granted organization role, selected policy ID, unique credential ID (`jti`), expiry, and validated workload attribution claims. It is authenticated through a dedicated authn client and converted to the existing service-account identity type. It is not stored in `api_key`, exposed by static token list/create/delete APIs, or written to exchange history. A workload may request a shorter lifetime; it cannot extend the policy or instance maximum.

## Exchange record

An append-only record for one evaluated policy outcome. A failed request that evaluates multiple applicable policies can create one record per evaluated policy, grouped by an exchange ID. A request with no identifiable service-account policy may have no account-scoped history record.

| Field | Type | Rules |
|---|---|---|
| `id` | int64 | Primary key and stable order tie breaker. |
| `exchangeId` | UUID/string | Groups policy results from one incoming exchange request. |
| `serviceAccountId` | int64 nullable | Set when a candidate policy identifies a service account. |
| `orgId` | int64 nullable | Set when a candidate policy identifies an organization. |
| `policyId` | int64 nullable | Selected policy on success, evaluated policy on a policy-specific failure. |
| `createdAt` | timestamp | UTC attempt time; participates in per-account retention order. |
| `outcome` | enum | `success` or `failure`. |
| `reason` | string/code | Diagnostic reason without secrets; signature and time failures are explicit. |
| `failedChecks` | array | Claim name, comparison, expected value(s), actual value when available, and result. Values are bounded and sanitized for readable diagnostics. |
| `identityClaims` | JSON object | Bounded verified or safely decoded claim snapshot used for attribution and review. Do not use unverified data to authorize. |
| `presentedIdentityToken` | GSM-encrypted bytes | Encrypt using the organization-scoped Grafana Secrets Manager `EncryptionManager` before persistence; decrypt only for authorized history review or policy-check operation. Do not include in logs. |
| `credentialId` | string nullable | Successful credential `jti`; never the bearer credential itself. |
| `grantedRole` | enum nullable | Successful role; restricted to Viewer, Editor or Admin. |
| `credentialExpiresAt` | timestamp nullable | Successful credential expiry. |

**Retention and access**: For each service account retain the newest 500 records, deleting older rows transactionally after insert. Index by `(service_account_id, created_at, id)` for ordered lookup/retention. Readers need service-account read permission; decrypted tokens and policy checks require the same account scope. Service-account deletion removes its rows.

## Organization workload identity setting

One boolean per organization, default `enabled` when the instance-level feature flag is on. An org admin can set it false to block new exchanges for that organization. This setting cannot override the instance flag being off. Its change is persisted and read during exchange evaluation.

## Exchange rate state

An operational shared-cache bucket keyed by a one-way hash of issuer and subject. It counts exchanges in the configured one-minute window, defaults to 600, and expires after the window. Raw subject values are not used as cache keys. State is not part of service-account history and must fail closed when the limit cannot be enforced consistently across Grafana replicas.
