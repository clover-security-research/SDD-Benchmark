# Data Model: Workload Identity for Service Accounts

**Feature**: `001-workload-identity` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Four new SQL tables, added by a new migration package `pkg/services/sqlstore/migrations/workloadidentity/` and registered in `pkg/services/sqlstore/migrations/migrations.go`. Two in-memory structures. One existing entity (service account) gains behaviour but no columns.

Column types use the migrator's portable types; all tables must work on SQLite, MySQL and PostgreSQL.

---

## 1. Trust policy — table `workload_identity_trust_policy`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto-increment | internal |
| `uid` | nvarchar(40), not null | public identifier (`{uid}` in paths), generated with `util.GenerateShortUID` |
| `org_id` | bigint, not null | the service account's org |
| `service_account_id` | bigint, not null | `user.id` of the service account |
| `name` | nvarchar(190), not null | unique within the service account |
| `enabled` | bool, not null, default true | |
| `issuer` | nvarchar(512), not null | exact string compared with the token's `iss` |
| `issuer_hash` | nvarchar(64), not null | hex SHA-256 of `issuer`; indexed (the full value is too long for a portable index) |
| `issuer_kind` | nvarchar(32), not null | `github`, `gitlab`, `gitlab_self_managed`, `kubernetes`, `generic` |
| `audience` | nvarchar(512), not null | |
| `conditions` | text, not null | JSON array of `{claim, operator, value | values}` |
| `role_mapping` | text, null | JMESPath expression |
| `max_lifetime_seconds` | int, not null, default 3600 | |
| `jwks` | mediumtext, null | pasted public key set; Kubernetes kind only |
| `tokens_valid_after` | bigint, not null, default 0 | Unix seconds; tokens with `iat` ≤ this are refused |
| `last_disabled_at` | datetime, null | |
| `created_by` | nvarchar(40), not null | UID of the user who created it |
| `created` | datetime, not null | |
| `updated` | datetime, not null | used for tie-breaking (FR-027) |

**Indexes**: unique `(org_id, uid)`; unique `(service_account_id, name)`; index `(issuer_hash, enabled)`; index `(org_id, service_account_id)`.

**Validation (on create and update; the pinning rule is re-applied at exchange)**

| Rule | Source |
|---|---|
| Service account exists in the caller's org and is not an external service account | FR-001, FR-016, FR-054 |
| At most 20 policies per service account (counted in the same transaction as the insert) | FR-001 |
| `name` 1–190 characters, unique within the service account | FR-002 |
| `issuer` is an absolute `https` URL, no query, no fragment, no user info, ≤ 512 characters; destination passes the outbound guard unless a key set is pasted | FR-004, FR-018 |
| `audience` non-empty, ≤ 512 characters; defaults to the instance root URL | FR-005 |
| `conditions`: ≤ 20; operator ∈ `equals`, `glob`, `in`; claim ≤ 128, value ≤ 256, `in` list 1–50 values | FR-006 |
| Shared public issuer requires a pinning condition with a wildcard-free owner part | FR-008, research R7 |
| `role_mapping` compiles; ≤ 1024 characters | FR-010 |
| 60 ≤ `max_lifetime_seconds` ≤ instance maximum | FR-014 |
| `jwks` only when `issuer_kind = kubernetes`; 1–20 public keys, no private or symmetric material, allowed key types and sizes, ≤ 64 KiB | FR-015 |
| `issuer_kind` is one of the five values; it selects the UI preset and metric label only, never security behaviour | FR-003, FR-008 |

**Save-time warnings** (returned as data, do not block): no conditions on a non-shared issuer (FR-009); role mapping names a role above the service account's current role (FR-013); directly assigned permissions apply to every token (FR-013).

**State transitions**

```
            create (enabled=true)
                  │
                  ▼
   ┌────────── enabled ◄──────────┐
   │ disable:                      │ enable:
   │  enabled=false                │  enabled=true
   │  last_disabled_at=now         │  tokens_valid_after unchanged
   │  tokens_valid_after=now       │
   ▼                               │
 disabled ─────────────────────────┘
   │
   └── delete (from either state): row removed; history rows keep policy_uid
```

`tokens_valid_after` only ever increases. It is also raised to `now` on every policy of a service account when that service account is disabled, and on every policy of an org when the org turns the feature off.

An update that changes the issuer, audience, conditions, role mapping or key set also raises `tokens_valid_after` to `now`: narrowing a policy (for example removing a compromised repository from an `in` list) is a withdrawal of trust, and tokens issued under the old terms must not outlive it. Workloads simply exchange again. Changing only the name or the maximum lifetime does not.

---

## 2. Exchange history entry — table `workload_identity_exchange`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto-increment | ordering |
| `uid` | nvarchar(40), not null | `{entry}` in paths |
| `org_id` | bigint, not null | |
| `service_account_id` | bigint, not null | |
| `policy_uid` | nvarchar(40), null | chosen or evaluated policy |
| `policy_name` | nvarchar(190), null | name at the time, so the row reads correctly after the policy is deleted |
| `reference_id` | nvarchar(40), not null | shared by all rows of one attempt; shown to the pipeline |
| `outcome` | nvarchar(16), not null | `success` or `failure` |
| `reason_code` | nvarchar(64), not null | e.g. `ok`, `no_policy_matched`, `condition_failed`, `role_mapping_no_role`, `service_account_disabled`, `ambiguous_service_account`, `rate_limited` |
| `checks` | text, not null | JSON: per-policy, per-check results with expected and actual values |
| `claims` | text, not null | sanitised verified claims, ≤ 16 KiB |
| `issuer_kind` | nvarchar(32), not null | |
| `token_id` | nvarchar(40), null | issued workload token's `jti` (success only) |
| `token_role` | nvarchar(16), null | |
| `token_expires_at` | datetime, null | |
| `revoked_at` | datetime, null | |
| `revoked_by` | nvarchar(40), null | user UID |
| `created` | datetime, not null | |

**Indexes**: unique `(org_id, uid)`; index `(service_account_id, id)`; index `(reference_id)`.

**Rules**

- Written only for tokens whose signature verified (FR-046). Never contains the presented token, its signature, or the issued token (FR-045); there is no column that could hold one.
- Failure rows: only for a service account that was named, or whose policy audience the token matched; throttled per `(service account, issuer, subject)` (research R10).
- Retention: newest `history_size` rows per service account; pruned at least every 10 minutes (FR-043).
- Deleted with the service account (FR-042).
- State: `revoked_at` may be set once, only on a `success` row whose `token_expires_at` is in the future.

---

## 3. Revoked workload token — table `workload_identity_revoked_token`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto-increment | |
| `token_id` | nvarchar(40), not null, unique | `jti` |
| `org_id` | bigint, not null | |
| `service_account_id` | bigint, not null | |
| `expires_at` | datetime, not null | row is deleted after this |
| `created` | datetime, not null | |

Loaded into the trust snapshot while unexpired. Bounded by tokens issued in the last 12 hours.

---

## 4. Org Workload Identity setting — table `workload_identity_org_setting`

| Column | Type | Notes |
|---|---|---|
| `org_id` | bigint, PK | |
| `enabled` | bool, not null | absent row = enabled (FR-055) |
| `tokens_valid_after` | bigint, not null, default 0 | raised to `now` when turned off |
| `updated_by` | nvarchar(40), not null | |
| `updated` | datetime, not null | |

A dedicated table rather than the key-value store so the whole instance's flags and watermarks load in one query for the snapshot.

---

## 5. Workload token (not stored)

Claims and header are specified in [contracts/workload-token.md](./contracts/workload-token.md). Relationships: identifies one org, one service account (internal ID and UID), one trust policy (UID), one unique token ID. Not listed among service-account tokens because it is never written to `api_key` (FR-041).

## 6. Trust snapshot (in memory, per instance)

| Field | Content |
|---|---|
| `loadedAt` | time of last successful refresh; tokens are refused when older than 45 s |
| `policies` | policy UID → `{orgID, serviceAccountID, enabled, tokensValidAfter}` |
| `enabledIssuers` | set of issuers named by at least one enabled policy without pasted keys (gate for outbound requests, FR-020) |
| `revoked` | set of unexpired revoked token IDs |
| `orgs` | org ID → `{enabled, tokensValidAfter}` for orgs with a setting row |

Replaced atomically on refresh (every 15 s, and after local mutations). Read-only between refreshes, so request handling takes no lock beyond an atomic pointer load.

## 7. Issuer key cache (in memory, per instance)

| Field | Content |
|---|---|
| key | issuer string |
| `metadataIssuer`, `jwksURI` | from discovery |
| `keys` | public keys by key ID |
| `fetchedAt` | entry is valid for `issuer_cache_ttl` |
| `lastAttemptAt`, `lastError` | limits refresh to one per 30 s per issuer, including after failures |

Never populated from pasted key sets (FR-015).

## 8. Service account (existing: `user` row with `is_service_account`)

No schema change. Behaviour added:

- Disable (`UpdateServiceAccount`, `EnableServiceAccount`): raise `tokens_valid_after` on its policies in the same transaction.
- Delete (`serviceAccountDeletions`): also delete its rows from the three service-account-scoped tables above.
- Its current role bounds every token's effective role at request time (research R4).

---

## Relationships

```
org ──1:0..1── workload_identity_org_setting
 │
 └─1:N─ service account (user)
            ├─1:0..20─ workload_identity_trust_policy
            ├─1:N───── workload_identity_exchange ──(policy_uid, not enforced)──► trust policy
            └─1:N───── workload_identity_revoked_token ◄──(token_id)── exchange (success rows)
```

No database foreign keys, consistent with the rest of the schema; integrity is kept by the cascade in the service-account delete path and by org-and-service-account-scoped queries.
