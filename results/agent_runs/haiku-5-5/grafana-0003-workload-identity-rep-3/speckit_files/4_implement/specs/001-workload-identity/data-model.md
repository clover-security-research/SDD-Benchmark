# Data Model: Workload Identity for Service Accounts (Keyless CI)

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This document covers the persistent entities, the in-memory state, and the state transitions. Table names are final for planning. Column types follow the xorm conventions used in `pkg/services/sqlstore/migrations/`.

## Persistent entities

### Service account (existing)

Unchanged. Used as the identity that workloads act as. Relevant fields: `id`, `uid`, `org_id`, `is_disabled`, `role` (its own basic role).

### Trust policy: `workload_identity_policy`

| Field | Type | Constraints | Source |
|---|---|---|---|
| `id` | bigint, PK | auto | |
| `uid` | varchar(40) | unique per org | Used in API paths |
| `org_id` | bigint | not null, indexed | FR-025 |
| `service_account_id` | bigint | not null, indexed | FR-001 |
| `name` | varchar(190) | not null, unique per service account | FR-003 |
| `preset` | varchar(32) | one of `github`, `gitlab_com`, `gitlab_self_managed`, `kubernetes`, `oidc`, `custom` | FR-004 (display only; the server stores the resolved issuer) |
| `issuer` | varchar(1024) | not null | FR-003. Indexed with `org_id` and `enabled` |
| `audience` | varchar(1024) | not null; defaults to the instance root URL on create | FR-005 |
| `conditions` | text (JSON) | array of `{claim, operator, value}`; `operator` in `equals`, `glob`, `in`; may be empty | FR-006 |
| `role_mapping` | varchar(2048) | optional JMESPath expression; empty means no mapping | FR-007 |
| `max_lifetime_seconds` | int | 1..instance maximum; default 3600 | FR-008 |
| `jwks` | text (JSON), nullable | pasted key set; only for Kubernetes policies | FR-018 |
| `enabled` | bool | default true | FR-001 |
| `created_by` | bigint | user ID | FR-003 (who created it) |
| `created` | datetime | | |
| `updated_by` | bigint | | |
| `updated` | datetime | used for the tie-break | Edge case: tie-break by most recently updated |

Indexes:
- `(org_id, issuer, enabled)`: exchange lookup.
- `(org_id, service_account_id)`: list policies and enforce the limit of 20.
- Unique `(org_id, service_account_id, name)`.

Validation rules:
- Name is required and unique per service account.
- Issuer is required. For github and gitlab presets, it is set by the preset and not editable.
- Audience is required and defaults to the instance root URL.
- Each condition's claim is a non-empty string. Operator is one of the three values. `glob` values must compile. `in` requires at least one value.
- Role mapping must evaluate to `Viewer`, `Editor`, `Admin`, or nothing when run against a sample token shape at save time (Decision 12).
- Maximum lifetime is between 1 and the instance maximum (default 12 hours).
- A service account may have at most 20 policies (FR-002). The limit is enforced inside the create transaction.

### Exchange record: `workload_identity_exchange`

| Field | Type | Constraints | Source |
|---|---|---|---|
| `id` | bigint, PK | auto, increasing | Newest-first ordering |
| `org_id` | bigint | not null | |
| `service_account_id` | bigint | not null | |
| `policy_id` | bigint, nullable | null when no policy matched | FR-031 |
| `policy_name` | varchar(190) | snapshot, kept after policy deletion | Edge case: deleted policy still shown |
| `issuer` | varchar(1024) | snapshot | |
| `issuer_type` | varchar(32) | enumerated | FR-043 |
| `outcome` | varchar(32) | `success`, `invalid_grant`, `rate_limited`, `disabled` | FR-031 |
| `reason` | text | failure description, never contains tokens or secrets | FR-023 |
| `claims` | text (JSON) | decoded identity token claims | FR-031 |
| `subject_token` | text, encrypted | presented identity token (Decision 9) | FR-031, FR-033 |
| `token_id` | varchar(64), nullable | `jti` of the issued token | FR-031 |
| `role` | varchar(16), nullable | `Viewer`, `Editor`, or `Admin` | FR-031 |
| `expires` | datetime, nullable | expiry of the issued token | FR-031 |
| `created` | datetime | | |

Indexes:
- `(org_id, service_account_id, id)`: newest-first list and pruning.

Retention: rows beyond the newest 500 per service account are deleted by a periodic job. The job runs at least every 5 minutes, so pruning happens within 10 minutes of exceeding the limit (FR-032).

### Organization switch: `workload_identity_org`

| Field | Type | Constraints |
|---|---|---|
| `org_id` | bigint, PK | |
| `enabled` | bool | not null |
| `updated_by` | bigint | |
| `updated` | datetime | |

A missing row means the instance default applies. The default is off on self-managed and on for Grafana Cloud from 2027-03-01 (FR-039, FR-040). Setting the row ends all exchanges for the organization and revokes its tokens (FR-030).

## In-memory state

### Revocation snapshot (per process)

Held by `state.go`. It is not persisted.

- `activeOrgs`: set of organization IDs with the switch on.
- `activeServiceAccounts`: set of `(org_id, service_account_id)` that are enabled and not deleted.
- `activePolicies`: set of policy IDs that are enabled and not deleted.

Refresh: one query per process every 500 ms, deduplicated with `singleflight`. Local writes invalidate the snapshot at once.

Use: a `glwi_` token is accepted only if its organization, service account and policy are all present in the snapshot. The check needs no database access.

### Issuer key cache (per process)

Held by `issuer/keys.go`.

- Key: issuer URL.
- Value: discovery metadata, JWKS, fetched-at time, last-refresh-attempt time, last error (HTTP status and bounded body excerpt).
- Freshness: 15 minutes (FR-019).
- Refresh on unknown key ID: at most once per 30 s per issuer (FR-019).

### Exchange rate bucket (per process)

Held by `ratelimit.go`. Key: issuer plus subject. Capacity: 600 per minute (FR-015).

## Issued token (not stored)

The `glwi_` access token is a signed JWS. Its claims are the only record of the grant, which is why it is self-contained.

| Claim | Meaning |
|---|---|
| `iss`, `aud` | Instance root URL |
| `sub` | `service-account:<org_id>:<service_account_id>` |
| `org` | Organization ID |
| `sa` | Service account ID |
| `pol` | Policy ID |
| `role` | Role from the mapping, or the service account's own role |
| `iat`, `exp` | Issue and expiry times |
| `jti` | Token identifier, stored in the exchange record |
| `repo`, `ref`, `run`, `project_path`, `pipeline`, `subject` | Attribution claims copied from the identity token (FR-042) |

The token is never listed on the service account's Tokens tab, because it is not stored in `api_key` (FR-028).

## Relationships

- Service account 1 to 0..20 trust policies (`workload_identity_policy.service_account_id`).
- Service account 1 to many exchange records. A record may reference a policy, but the name is copied so deletion keeps history.
- Organization 1 to 0..1 switch row.

## State transitions

### Trust policy

```text
(none) --create--> enabled
enabled --disable--> disabled --enable--> enabled
enabled|disabled --delete--> deleted   (exchange history kept; policy shown as deleted)
```

- Disable or delete: exchanges that depend on it stop at once (FR-029). Issued tokens for that policy stop being accepted within 1 s (FR-030, SC-004).

### Service account

```text
enabled <--> disabled
enabled|disabled --delete--> deleted
```

- Disable or delete: stops exchanges and revokes issued tokens for that service account (FR-029, FR-030).

### Organization switch

```text
on <--> off
```

- Off: exchanges for the organization are refused. Issued tokens for it stop being accepted (FR-030, FR-039).

### Exchange outcome

```text
request --> [rate limit check]
  refused --> rate_limited (record, retry time in reason)
  allowed --> [org/SA/policy enabled checks]
    disabled --> disabled (record)
    enabled --> [parse, issuer key lookup, signature, time, audience]
      failed --> invalid_grant (record, reason lists failed check)
      passed --> [conditions, role mapping]
        no matching policy or condition failure --> invalid_grant (record, lists each policy considered)
        matched --> success (mint token, record token id, role, expiry)
```

## Validation summary (maps to spec requirements)

| Rule | Requirement |
|---|---|
| Max 20 policies per service account | FR-002 |
| Required fields and defaults | FR-003, FR-005 |
| Operators limited to `equals`, `glob`, `in` | FR-006 |
| Lifetime limits | FR-008 |
| Role mapping output limited to three roles | FR-007, Decision 12 |
| Exchange limit 600 per issuer and subject per minute | FR-015 |
| Key cache and refresh throttle | FR-019 |
| Clock leeway 60 s | FR-012 |
| History limit 500 per service account | FR-032 |
