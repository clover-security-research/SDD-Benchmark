# Data Model: Workload Identity

## workload_identity_policy
| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| uid | varchar(40) unique | public identifier |
| org_id | bigint | indexed with service_account_id |
| service_account_id | bigint | FK to `user`; cascade-deleted by service (max 20 per SA, FR-001) |
| name | varchar(190) | unique per service account |
| enabled | bool | |
| issuer_kind | varchar(32) | `github`, `gitlab`, `gitlab_self_managed`, `kubernetes`, `generic` |
| issuer | varchar(500) | indexed (candidate lookup by issuer) |
| audience | varchar(500) | defaults to instance root URL |
| conditions | text (JSON) | `[{claim, operator: equals|glob|in, value|values}]` |
| role_mapping | text | JMESPath expression, optional |
| max_lifetime_seconds | int | default 3600; ≤ instance max |
| jwks | text (encrypted JSON) | optional pasted key set |
| created_by, created, updated | | |

Validation: shared-issuer kinds (github, gitlab) require ≥1 scoping condition on `repository`/`repository_owner`/`project_path`/`namespace_path` that is not a bare wildcard (FR-005); GitHub issuer fixed to `https://token.actions.githubusercontent.com`, GitLab.com to `https://gitlab.com`; `in`/`equals`/`glob` values bounded in length; role mapping compiled at save time.

## workload_identity_exchange
| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| org_id, service_account_id | bigint | index (service_account_id, created desc) |
| policy_id | bigint null | policy name snapshotted in `policy_name` |
| outcome | varchar(16) | `success` / `failure` |
| reason | varchar(500) | |
| claims | text (JSON) | verified claims |
| presented_token | text null (encrypted) | cleared after `presented_token_expires` (FR-020) |
| presented_token_expires | bigint null | |
| token_id (jti), role, role_capped, expires | | success only |
| created | bigint | |

Pruned to newest `history_size` (500) per service account at least every 10 minutes; deleted with the service account.

## workload_identity_revocation
`(id, org_id, service_account_id null, kind: service_account|org, revoked_before bigint, updated bigint)`; polled by `updated`. `service_account_id` null with kind `org` marks an org-disabled watermark.

## workload_identity_org_setting
`(org_id PK, enabled bool, updated)`; absence means enabled (when the instance is enabled).

## In-memory
- **IssuerKeys**: `{issuer, discovery, jwks, fetched_at, last_refresh_attempt}`.
- **RevocationCache**: map of watermarks + last poll cursor.
- **Workload token claims**: see research R1.

State transitions: policy `enabled ⇄ disabled → deleted`; exchange record `created → presented_token cleared (at expiry) → pruned`.
