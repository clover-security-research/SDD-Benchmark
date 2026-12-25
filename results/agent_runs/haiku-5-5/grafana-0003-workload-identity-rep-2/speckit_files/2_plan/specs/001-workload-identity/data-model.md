# Data Model: Workload Identity for Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Storage is SQL (SQLite, MySQL, PostgreSQL) through xorm, with a feature-owned migration package. Column names are snake_case. Timestamps are UTC.

## Entities

### 1. Trust Policy (`workload_identity_trust_policy`)

Grants a workload the right to act as one service account (spec Key Entities).

| Column | Type | Null | Notes |
| --- | --- | --- | --- |
| `id` | bigint PK autoincrement | no | Internal ID. |
| `uid` | varchar(40) | no | Public ID used in routes. Unique per org. |
| `org_id` | bigint | no | Owning organization. Same org as the service account. |
| `service_account_id` | bigint | no | FK to the service account's `user` row. Cascade delete. |
| `name` | varchar(190) | no | Unique per service account. |
| `issuer` | varchar(2048) | no | Exact `iss` value. Normalized only by trimming whitespace. |
| `issuer_type` | varchar(32) | no | `github`, `gitlab`, `kubernetes`, `oidc`. Derived from preset, used for metrics. |
| `audience` | varchar(2048) | no | Defaults to the instance root URL. Editable. |
| `conditions` | text (JSON) | no | Array of `{claim, operator, value}`. Max 20 items. |
| `role_mapping` | text | yes | JMESPath-style expression. Empty means "use the SA role". |
| `max_lifetime_seconds` | integer | no | Default 3600. Must be ≤ instance `max_token_lifetime`. |
| `pasted_key_set` | text (JSON) | yes | JWKS supplied by the admin. Used instead of discovery when set. |
| `enabled` | boolean | no | Default true. |
| `created_by` | bigint | yes | User ID. |
| `updated_by` | bigint | yes | User ID. |
| `created` | datetime | no | |
| `updated` | datetime | no | Used for specificity tie-break (most recent wins). |

**Indexes**
- `UQ (org_id, uid)`
- `UQ (service_account_id, name)`
- `IDX (issuer, enabled)`: the exchange looks up candidates by issuer across orgs.
- `IDX (service_account_id)`

**Validation rules** (`FR-001`, `FR-002`, `FR-004`, `FR-005`, `FR-006`, `FR-007`, `FR-008`)
- `name`, `issuer`, `audience`, `max_lifetime_seconds` are required.
- `issuer` must be an absolute `https` URL. Exception: none. `http` is refused.
- `conditions` length ≤ 20. Each `claim` is non-empty. `operator` is one of `equals`, `glob`, `in`. `glob` patterns must compile. `in` requires a non-empty list.
- `role_mapping`, when set, must parse, and the probe check in research R6 must pass.
- `max_lifetime_seconds` default 3600. Upper bound is the instance `max_token_lifetime` (default 43200).
- Service account policy count ≤ 20 (`max_policies_per_service_account`). Enforced in the same transaction as insert.
- `pasted_key_set` must parse as a JWKS with at least one key whose `alg` is `RS256` or `ES256` (or absent with a known `kty`).

**Relationships**
- Many trust policies → one service account (`service_account_id`).
- Many trust policies → one organization (`org_id`), which equals the service account's org.

### 2. Condition (value object inside Trust Policy)

Stored inside `conditions`, not a separate table.

| Field | Type | Notes |
| --- | --- | --- |
| `claim` | string | Name of an identity-token claim, e.g. `repository`, `ref`, `sub`. |
| `operator` | enum | `equals` \| `glob` \| `in` |
| `value` | string or string[] | `string` for `equals`/`glob`; `string[]` for `in`. |

Conditions are evaluated with AND semantics. A policy with zero conditions accepts every valid token from its issuer and audience (FR-005).

### 3. Exchange Record (`workload_identity_exchange`)

One row per exchange attributed to a service account (spec Key Entities, FR-026).

| Column | Type | Null | Notes |
| --- | --- | --- | --- |
| `id` | bigint PK autoincrement | no | |
| `uid` | varchar(40) | no | Public ID for Check policy and detail routes. |
| `org_id` | bigint | no | |
| `service_account_id` | bigint | no | Indexed with `created`. |
| `trust_policy_uid` | varchar(40) | yes | Null when no candidate policy was matched but the SA was named. |
| `trust_policy_name` | varchar(190) | yes | Stored for display after the policy is deleted. |
| `outcome` | varchar(32) | no | `success`, `refused`, `rate_limited`, `issuer_unreachable`, `malformed`, `signature_invalid`, `expired`, `feature_off`. |
| `reason` | varchar(1024) | yes | The text returned to the caller (safe for display). |
| `claims` | text (JSON) | yes | Identity-token claims as presented. Stored so that admins can see them (FR-026, US5.2). |
| `presented_token` | text | yes | Encrypted identity token via `secrets.Service`. Decrypted only for the permitted readers (FR-027). |
| `issued_token_id` | varchar(64) | yes | The access token `jti`. Set only on success. |
| `issued_role` | varchar(16) | yes | `Viewer`, `Editor` or `Admin`. Success only. |
| `issued_expires` | datetime | yes | Success only. |
| `created` | datetime | no | |

**Indexes**
- `UQ (uid)`
- `IDX (service_account_id, created)`: list newest-first and trim oldest.
- `IDX (org_id, service_account_id)`

**Lifecycle**
- Insert happens for every exchange that resolves to a service account (named, or the single candidate). Inserted in the same transaction as trimming.
- Trimming: delete rows for the service account where `id` is not among the newest `history_size` (500) by `id`. Runs on every insert, so the 10-minute window of FR-028 is always met.
- Rows are deleted when their service account is deleted (cascade).

**Outcome state**
```
(request) ──► malformed | signature_invalid | expired | rate_limited | feature_off | issuer_unreachable | refused
          └─► success
```
Every outcome in the set above is a terminal state for one exchange. No row is updated after insert.

### 4. Workload Access Token (not stored)

Signed ES256 JWT with the `glwi_` prefix. Verified locally on each API request. Never stored as a row. Its `jti` is referenced from the exchange record.

| Claim | Type | Source |
| --- | --- | --- |
| `iss` | string | Grafana root URL. |
| `aud` | string | `grafana`. |
| `sub` | string | `service-account:<sa_uid>`. |
| `iat`, `nbf`, `exp` | number | Issue time and lifetime, capped at the policy max. |
| `jti` | string | Random, 128-bit, base64url. |
| `org_id` | number | Service account's org. Checked against the request's org. |
| `sa_id` | number | Numeric service account ID. Used to build the identity. |
| `role` | string | `Viewer`, `Editor`, `Admin`. |
| `trust_policy` | string | Policy UID. |
| `repository`, `ref`, `run_id`, `project`, `pipeline`, `workload_sub`, `workload_iss` | string | Attribution claims from the identity token, copied when present (FR-023). |

### 5. Organization Workload Identity Switch (kvstore)

Not a table. `kvstore` namespace `workload_identity`, key `enabled`, org-scoped. Absent means enabled (when the instance flag is on). The value is `"false"` when an org admin turns it off (FR-033).

### 6. Issuer Key Cache (in memory, per process)

Not persisted.

| Field | Notes |
| --- | --- |
| `issuer` | Map key. |
| `keys` | JWKS keyed by `kid`. |
| `fetched_at` | Starts the 15-minute TTL (FR-012). |
| `last_refresh_attempt` | Enforces the 30-second minimum between refreshes (FR-012). |
| `failures` | Count, exported as a metric (FR-036). |

## State transitions

### Trust policy
```
created ──► enabled ◄──► disabled
   │           │             │
   └──────────►└──────► deleted
```
- Disabling or deleting a policy stops new exchanges that rely on it from the moment the transaction commits (FR-024). Issued tokens are not revoked (spec Assumptions).
- Editing a policy takes effect on the next exchange. Its `updated` timestamp changes, which can change tie-break order (FR-010).

### Service account (effect on policies)
- Disabled: the exchange looks up the SA's state and refuses with "service account is disabled". No new tokens. Existing tokens remain valid until expiry.
- Deleted: cascade deletes its policies and exchange history.

### Organization switch
- On ↔ Off. Off refuses new exchanges for every service account in the org with reason "Workload Identity is turned off for this organization" (FR-033). Switching back on needs no policy change (US6.4).

## Validation summary by requirement

| Requirement | Enforced in |
| --- | --- |
| FR-001 (≤ 20 policies per SA) | Store insert, same transaction. |
| FR-002 (required fields) | Service validation before store. |
| FR-005 (operators) | Condition validation at save. |
| FR-006 / FR-008 (role mapping) | Save-time parse and probe (research R6). |
| FR-007 (lifetime bounds) | Save-time check against instance max. |
| FR-026 / FR-028 (history size, 10-minute trim) | Store insert, same transaction. |
| FR-027 (token visibility) | Handler, using the permission check in research R12. |
