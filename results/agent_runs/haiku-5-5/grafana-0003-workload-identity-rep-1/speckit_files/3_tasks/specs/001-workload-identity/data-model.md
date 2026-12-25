# Data Model: Workload Identity for Service Accounts

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Tables are created by a migration under `pkg/services/sqlstore/migrations/`. All rows are scoped to an
organization. Column types are indicative; they follow the conventions of neighboring migrations.

## Entity: Trust policy (`workload_identity_policy`)

Belongs to exactly one service account (FR-001). At most 20 per service account, enforced in the service
layer inside a transaction (spec edge case "Policy limit").

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40) | Public identifier used in URLs; unique within the org |
| `org_id` | bigint | Organization of the service account; indexed |
| `service_account_id` | bigint | Owner; indexed with `org_id` |
| `name` | varchar(190) | Shown in error messages (FR-012) |
| `issuer_preset` | varchar(32) | `github`, `gitlab_com`, `gitlab_self_managed`, `kubernetes`, `generic_oidc` |
| `issuer` | varchar(2048) | Issuer address; empty for a Kubernetes policy with a static key set |
| `static_key_set` | text, nullable | Pasted JWKS for Kubernetes policies (FR-015); exclusive with fetched keys |
| `audience` | varchar(2048) | Defaults to the instance root URL; editable (FR-004) |
| `conditions` | text (JSON) | Array of `{claim, operator, value}`; zero or more (FR-005) |
| `role_mapping` | text, nullable | JMESPath expression; validated at save (FR-006) |
| `max_lifetime_seconds` | int | Default 3600; must be ≤ instance maximum (FR-007) |
| `enabled` | bool | Disabling stops new exchanges immediately (FR-023) |
| `created`, `updated` | datetime | `updated` breaks ties in policy selection (FR-009) |
| `created_by`, `updated_by` | bigint | User IDs for audit |

**Indexes**: `(issuer, enabled)` for the exchange lookup (FR-009, FR-013); `(org_id, service_account_id)` for
listing; unique `(org_id, uid)`.

**Validation rules**
- `name`, `issuer` (absolute `https` URL except where the preset allows otherwise), and `audience` are required
  unless the spec allows empty (no-condition GitLab policy still needs an issuer).
- `operator` ∈ {`equals`, `glob`, `in`}; `in` takes a non-empty list; `glob` uses the matcher in research R4.
- `role_mapping`, when set, must compile as JMESPath; rejected at save with the parse location (spec edge case).
- A Kubernetes policy has exactly one of `issuer` or `static_key_set` (FR-015).
- `max_lifetime_seconds` is between 1 and the instance maximum.

**State transitions**
- `enabled = true` ⇄ `enabled = false` (edit).
- Any state → deleted (row removed). Deleting a policy stops new exchanges immediately (FR-023).

**Selection rule** (FR-009): among enabled policies with the token's issuer and a matching audience whose
conditions all hold, choose the one with the most conditions; ties go to the most recently `updated`.

## Entity: Condition (embedded in trust policy)

| Field | Type | Notes |
|---|---|---|
| `claim` | string | Claim name in the identity token, e.g. `repository`, `ref`, `sub` |
| `operator` | enum | `equals`, `glob`, `in` |
| `value` | string or string[] | `string` for `equals`/`glob`; list for `in` |

Stored inside `conditions`; not a separate table. Condition results are computed at exchange and at policy
check time and returned as `{claim, operator, expected, actual, passed}` (FR-012, FR-026).

## Entity: Issuer key cache (in memory, per process)

| Field | Notes |
|---|---|
| `issuer` | Key |
| `keys` | Parsed key set |
| `fetched_at` | Entry is fresh for 15 minutes (FR-016) |
| `last_refresh_at` | Refresh permitted only after 30 seconds (FR-016) |

Not persisted. Each instance caches independently. A cold cache after restart fetches once per issuer on demand.

## Entity: Exchange record (`workload_identity_exchange`)

One row per exchange that resolved to a service account (see research spec tension 1).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | Indexed |
| `service_account_id` | bigint | Indexed with `created` for history listing and pruning |
| `policy_id` | bigint, nullable | Policy chosen, or the candidate policy that failed |
| `outcome` | varchar(16) | `success` or `failure` |
| `reason` | text | Same text as the invalid-grant description |
| `issuer` | varchar(2048) | From the identity token |
| `subject` | varchar(512) | From the identity token |
| `claims` | text (JSON) | Identity token claims (FR-025) |
| `presented_token` | text | Identity token as presented (FR-016; restricted to readers, see research spec tension 2) |
| `issued_token_id` | varchar(64), nullable | `jti` of the issued token, for successes |
| `issued_role` | varchar(16), nullable | Viewer, Editor or Admin |
| `issued_expires_at` | datetime, nullable | Expiry of the issued token |
| `created` | datetime | |

**Retention** (FR-035, spec edge case "History size"): keep the newest 500 per `service_account_id`. A
background job removes older rows at least every 10 minutes, in batches, using a cutoff on `id` so a row
inserted during the job is never deleted.

## Entity: Organization setting (`workload_identity_org_setting`)

| Field | Type | Notes |
|---|---|---|
| `org_id` | bigint PK | |
| `enabled` | bool | Absence of a row means off (FR-027) |
| `updated` | datetime | |
| `updated_by` | bigint | |

## Entity: Workload token (signed JWT, not stored)

Issued with prefix `glwi_`. Claims carried so that no per-request lookup is needed (FR-020):

| Claim | Meaning |
|---|---|
| `iss` | Instance root URL |
| `aud` | Instance root URL (the token is only for this instance) |
| `sub` | `service-account:<service account UID>` |
| `jti` | Token ID, shown in the exchange history (FR-025) |
| `iat`, `exp` | Issue and expiry; lifetime is capped (FR-007, SC-004) |
| `org_id` | Organization; checked against request org (FR-019) |
| `sa_id`, `sa_uid` | Service account identity (FR-011) |
| `role` | Issued role: Viewer, Editor or Admin (FR-006) |
| `policy_uid` | Policy that matched |
| `attr_*` | Attribution: repository or project, ref, run ID, pipeline ID, identity subject (FR-021) |

The token is never written to the service account's token list (FR-024). Revocation before expiry is not
supported; disabling a service account or policy stops new exchanges only (spec Assumptions).
