# Data Model: Workload Identity Federation

## Trust Policy

One policy defines which identities from one issuer may act as one service account.

| Field | Type | Rules |
|---|---|---|
| `uid` | string | Stable unique policy identifier. |
| `orgId` | integer | Organization owning the service account and policy. |
| `serviceAccountUid` | string | Required owner; references one service account in `orgId`. |
| `name` | string | Required, non-empty, unique per service account. |
| `issuer` | URL string | Required exact `iss` match; validated against standard discovery metadata. |
| `audience` | string | Required; identity `aud` must contain it. Defaults to Grafana's public URL when created. |
| `conditions` | array of ClaimCondition | Optional; every condition must match. Empty means no extra claim restrictions. |
| `roleMapping` | string | Optional JMESPath role expression. Output must be Viewer, Editor, or Admin; an empty result uses the service account's configured role. |
| `maxLifetimeSeconds` | integer | Defaults to one hour; positive and no greater than the instance ceiling (default 12 hours). |
| `enabled` | boolean | Disabled policies cannot be selected for new exchanges. |
| `staticJWKS` | JSON object, nullable | Optional manager-supplied key set, allowed for Kubernetes policies when remote discovery is unreachable. Never accept both malformed or empty key sets as valid. |
| `createdAt`, `updatedAt` | timestamp | `updatedAt` is used to break equal-specificity policy ties. |
| `lastUsedAt` | timestamp, nullable | Updated after a successful exchange; shown in policy management. |

Policy validation: at most 20 policies per service account; names, issuer, audience, role expression, claim operators, and lifetime are validated before persistence. Supported condition operators are `equals`, `glob`, and `in`. A glob uses the repository's documented wildcard semantics consistently in evaluation and check output. Policies are always evaluated within their owning organization and service-account boundary.

### ClaimCondition

| Field | Type | Rules |
|---|---|---|
| `claim` | string | Required claim path in the normalized JWT claims object. |
| `operator` | enum | `equals`, `glob`, or `in`. |
| `value` | string or string array | Required; scalar for equals/glob, non-empty array for in. |

For list-valued claims such as `aud`, evaluation is membership-aware. Missing, malformed, or incompatible claim values fail the condition and produce a diagnostic expected/actual result without issuing a credential.

## Organization Workload Identity Configuration

| Field | Type | Rules |
|---|---|---|
| `orgId` | integer | Primary key; one config row per organization. |
| `enabled` | boolean | Organization administrator controlled. Missing row inherits enabled state from the instance feature gate; explicit false blocks new exchanges in that organization. |
| `updatedAt` | timestamp | Updated on administrator change. |

The effective exchange gate requires the instance feature to be enabled, the organization not to be disabled, the service account to be enabled, and the selected policy to be enabled.

## Workload Credential

A short-lived authentication credential created only after a successful exchange. It is distinct from an API key/static service-account token.

| Field | Type | Rules |
|---|---|---|
| `id` | string | Credential identifier returned in exchange response and stored in successful history. |
| `verifier` | bytes/string | One-way hash of a high-entropy random bearer secret; unique indexed value. Raw bearer is returned once and never persisted or logged. |
| `orgId` | integer | Snapshot of the service account's organization at issuance. |
| `serviceAccountUid` | string | Snapshot of the acting service account. |
| `policyUid` | string | Policy that authorized issuance. |
| `role` | enum | Effective Viewer, Editor, or Admin role at issuance. |
| `issuedAt`, `expiresAt` | timestamps | Expiry is bounded by requested duration, policy maximum/default, and instance maximum. |
| `workloadClaims` | JSON object | Normalized attribution claims needed to identify the pipeline/workload in activity and audit records. Exclude credential material. |

Credential state transitions: `issued -> expired`. Policy disable/delete, organization disable, or service-account disable/delete blocks later issuance immediately; credentials already issued remain valid only until their `expiresAt`. Credentials are excluded from static API-key list, creation, and revocation APIs. Expired rows may be deleted after the maximum retention needed for matching exchange history and request audit correlation.

## Exchange Record

One record is written for every attempted exchange, successful or failed.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/string | Stable history reference. |
| `orgId` | integer | Organization of the matched policy/account, when known. |
| `serviceAccountUid` | string | Owning account, when a policy/account was resolved. |
| `policyUid` | string | Selected or evaluated policy, when known. |
| `occurredAt` | timestamp | Server time of exchange. |
| `outcome` | enum | `success` or `failure`. |
| `reasonCode` | string | Stable, non-secret reason such as signature-invalid, expired, audience-mismatch, condition-mismatch, rate-limited, or no-policy-match. |
| `diagnostic` | JSON object | Actionable policy/account/organization and expected/actual condition details for authorized history readers. |
| `identityClaims` | JSON object | Normalized claims from presented identity, stored for troubleshooting and visible only to authorized service-account readers. Never store raw bearer JWT. |
| `credentialId` | string, nullable | Present only on success. |
| `role` | enum, nullable | Effective role on success. |
| `credentialExpiresAt` | timestamp, nullable | Issued credential expiry on success. |

History queries order by `occurredAt` descending and return at most the configured history size (default 500). Pruning removes older entries after writes. Account and organization scope is enforced in both query and authorization layers.

## Issuer Cache and Rate Counter (internal)

- **Issuer cache entry**: issuer URL, discovered metadata, JWKS, fetched time, and refresh deadline. Default TTL is 15 minutes. A failed or unknown key refresh is throttled to one refresh per issuer every 30 seconds. Metadata key URLs must be validated and fetched with bounded timeouts, response sizes, and redirect handling.
- **Rate counter**: fixed-window bucket keyed by a stable hash of issuer and subject, with window start and count. It is shared by replicas and enforces the configured default 600 exchanges per minute. Store a hash rather than raw subject when feasible; short-lived buckets are pruned.

## Relationships

```text
Organization 1 ── * Service Account 1 ── * Trust Policy
      │                                   │
      └── 0..1 Org Workload Config        ├── * Workload Credential
                                          └── * Exchange Record
Trust Policy 1 ─────────────────────────────┘
Exchange Record 0..1 ── 1 Workload Credential (success only)
```

Service Account is the existing Grafana identity. Workload Credential and Exchange Record do not create a separate authorization principal; the authn client presents the associated service account identity with the credential's organization, role, and workload attribution.
