# Data Model: Workload Identity for Service Accounts

Decisions behind this model: [research.md](./research.md). Migrations go in `pkg/services/sqlstore/migrations/workloadidentity/`, are always created whatever the toggle, and must work on SQLite, MySQL and PostgreSQL.

## `workload_identity_policy` (Trust policy)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | Internal |
| `uid` | nvarchar(40) | Public ID, never reused |
| `org_id` | bigint | Org of the service account |
| `service_account_id` | bigint | `user.id` |
| `name` | nvarchar(190) | |
| `enabled` | bool | |
| `issuer_kind` | nvarchar(32) | `github_actions`, `gitlab_com`, `gitlab_self_managed`, `kubernetes`, `generic_oidc` |
| `issuer` | nvarchar(512) | Compared exactly |
| `issuer_hash` | char(64) | SHA-256 of `issuer`, for a portable index |
| `audience` | nvarchar(512) | |
| `conditions` | mediumtext | JSON array of Condition. 20 conditions with 50 values each do not fit in a MySQL `text` |
| `role_mapping` | text, null | JMESPath |
| `max_ttl_seconds` | int | Default 3600 |
| `jwks` | mediumtext, null | Pasted key set, `kubernetes` only |
| `generation` | bigint | Starts at 1; see [Revocation](#revocation) |
| `created_by`, `updated_by` | bigint | |
| `created`, `updated` | datetime | `updated` breaks ties between matches |

**Indexes**: unique (`uid`); unique (`service_account_id`, `name`); (`issuer_hash`, `enabled`); (`org_id`).

### Validation on save

| Field | Rule | Source |
|---|---|---|
| Service account | In the caller's org; not managed by a plugin or external service | FR-013, edge case |
| Count | At most 20 per service account, checked inside the insert transaction | FR-001 |
| `name` | 1–190 characters, unique per service account | FR-002 |
| `issuer` | Absolute `https` URL, at most 512 characters, no user info, query or fragment | FR-042 |
| `audience` | Not empty; defaults to the instance public URL | FR-004 |
| `conditions` | At most 20; valid claim, operator and values | FR-010 |
| Owner condition | Required for shared issuers, decided from the issuer | FR-007, R9 |
| No conditions | Rejected for `generic_oidc`; for `gitlab_self_managed` and `kubernetes` requires `allowAllWorkloads: true` in the same request | FR-008 |
| `role_mapping` | Parses and passes the complexity check; rejected with remote unified storage | FR-010, R5, R10 |
| `max_ttl_seconds` | 60 up to the instance maximum | FR-009 |
| `jwks` | `kubernetes` only; public asymmetric keys; at most 20 keys and 64 KB | FR-002, FR-047 |

## Condition (JSON)

| Field | Rule |
|---|---|
| `claim` | 1–128 characters; a top-level claim, or a dotted path for nested claims such as `kubernetes.io`. An exact top-level name wins over a path. |
| `operator` | `equals`, `glob` (one value each) or `in` (1–50 values) |
| `values` | Non-empty strings, at most 512 characters each |

Matching is case-sensitive on the whole value. Strings, numbers (canonical decimal) and booleans are compared as text. For an array, any matching element is enough. Missing claims and objects fail.

## `workload_identity_exchange` (Exchange record)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | Order for pruning and paging |
| `reference_id` | nvarchar(40) | May repeat across service accounts |
| `org_id`, `service_account_id` | bigint | |
| `policy_uid` | nvarchar(40), null | |
| `policy_name` | nvarchar(190), null | Copied, so it survives deletion of the policy |
| `outcome` | nvarchar(16) | `success`, `failure` |
| `reason` | nvarchar(64) | `ok`, `claims_rejected`, `ambiguous`, `role_exceeded`, `role_mapping_failed`, `role_unsupported`, `rate_limited` |
| `details` | mediumtext | JSON list of checks: name, operator, expected, actual, passed |
| `claims` | mediumtext | Decoded payload only. Never the raw token, header or signature |
| `token_id` | nvarchar(40), null | Issued token's `jti` |
| `role` | nvarchar(20), null | |
| `token_expires` | datetime, null | |
| `created` | datetime | |

**Indexes**: (`service_account_id`, `outcome`, `id`); (`service_account_id`, `reference_id`); (`org_id`).

**Retention**: newest 500 of each outcome per service account (configurable), pruned every 5 minutes.

## Org setting

`kvstore`, namespace `workloadidentity`, key `disabled`, value `true`. Absent means on, so an org is on once the instance is on. `kv_store` rows are already removed with the org.

The instance marker (R6) uses org 0, key `active`.

## In memory, per server

| Structure | Content | Bound |
|---|---|---|
| Policy state | Policy UID → generation, org, service account; load start time | Enabled policies; unusable after 50 s |
| Issuer key set | Issuer → public keys, fetch time, last attempt | LRU 1,000; 15 minutes |
| Signing keys | Key ID → public key | A few entries |
| Rate limits | See R11 | LRU 10,000 each |

## Workload token

Not stored. See [contracts/workload-token.md](./contracts/workload-token.md).

## Identity additions (`authn.Identity`)

`WorkloadIdentity`: token ID, policy UID, token role and attribution claims. Nil for every other method. `AuthenticatedBy` is `workloadidentity`, or `workloadidentity_rolelimited` when the token's role differs from the service account's current role.

## State transitions

```text
          create                 disable (generation + 1)
  (none) ───────▶ enabled ─────────────────────────▶ disabled
                    ▲  │ edit: generation unchanged      │
                    │  └──▶ enabled                      │
                    └──────── enable (unchanged) ────────┘
  any state ── delete ──▶ gone (tokens rejected: policy not found)
```

## Revocation

| Event | Effect, in the same transaction |
|---|---|
| Policy disabled | Its `generation` + 1 |
| Policy deleted | Row deleted |
| Service account disabled | `generation` + 1 for all its policies |
| Service account deleted | Its policies and exchange records deleted |
| Org setting turned off | Setting written; `generation` + 1 for all policies in the org |
| Org deleted | Policies and exchange records deleted through `orgdelete.Registrar` |
| Service account role changed | None; the role is compared on every request |
| Policy edited | None; issued tokens stay valid (FR-039) |

A token is accepted only if its policy is present and enabled, the generations are equal, and the org and service account match.
