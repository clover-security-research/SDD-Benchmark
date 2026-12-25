# Data Model

## Table `workload_identity_policy`
| Column | Type | Notes |
|---|---|---|
| id | bigint PK autoinc | |
| uid | nvarchar(40) unique | public identifier |
| org_id | bigint | indexed with service_account_id |
| service_account_id | bigint | FK-by-convention to `user.id`; deleted with the SA |
| name | nvarchar(190) | unique per service account |
| enabled | bool | default true |
| issuer | nvarchar(500) | indexed with `enabled` (lookup before any outbound fetch) |
| issuer_kind | nvarchar(20) | github, gitlab_com, gitlab_self_managed, kubernetes, generic |
| audience | nvarchar(500) | defaults to root URL |
| conditions | text | JSON array of `{claim, operator, value}` |
| role_mapping | text null | JMESPath expression |
| max_lifetime_seconds | int | default 3600, ≤ instance ceiling |
| jwks | text null | pasted key set (public keys only) |
| created_by | bigint | |
| created, updated | datetime | |

Validation: ≤20 per SA; operator ∈ {equals, glob, in}; claim non-empty; at least one condition when `issuer_kind` ∈ {github, gitlab_com}; HTTPS issuer (unless operator-allowed); pasted JWKS must contain no private key material; role mapping must compile; lifetime within (0, ceiling].

## Table `workload_identity_exchange`
| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| org_id, service_account_id | bigint | index `(service_account_id, id)` |
| policy_id | bigint null | null when no policy matched |
| outcome | nvarchar(20) | success / failure |
| reason | text | failure reason (same text class as FR-023 named form) |
| claims | text | JSON claims of the verified token |
| presented_token | text null | encrypted; nulled once `token_exp` passes |
| token_exp | datetime null | index for purge |
| issued_token_id | nvarchar(40) null | `jti` |
| issued_role | nvarchar(20) null | |
| issued_expires | datetime null | |
| created | datetime | |

Retention: newest 500 per service account; pruned at least every 10 min. Signature-failures never inserted.

## Table `workload_identity_org_setting`
`org_id` PK, `enabled` bool, `updated` datetime. Missing row = enabled.

## In-memory
- **IssuerKeyEntry**: `{issuer, discovery, jwks, fetchedAt, lastRefreshAttempt}`; TTL 15 min; refresh throttle 30 s.
- **RevocationSnapshot**: `{disabledPolicies set, disabledServiceAccounts set, disabledOrgs set, saRoles map, loadedAt}`; reload every 30 s; reject tokens if `loadedAt` older than 60 s.

## Workload token claims
See [contracts/workload-token.md](./contracts/workload-token.md).

## State transitions
Policy: enabled ⇄ disabled → deleted. Exchange record: created → token purged (at token expiry) → deleted (pruning). Deleting a service account cascades to its policies and exchange rows.
