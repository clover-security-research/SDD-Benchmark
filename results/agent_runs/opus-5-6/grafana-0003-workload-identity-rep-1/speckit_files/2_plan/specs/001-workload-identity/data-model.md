# Data Model: Workload Identity for Service Accounts

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Migrations go in `pkg/services/sqlstore/migrations/workloadidentity/`, are registered last in `migrations.go`, and run whether or not the feature is enabled. SQLite, PostgreSQL and MySQL are supported.

## Trust policy: `workload_identity_trust_policy`

| Column                 | Type                 | Notes                                                                               |
| ---------------------- | -------------------- | ----------------------------------------------------------------------------------- |
| `id`                   | bigint, PK           | Internal                                                                            |
| `uid`                  | varchar(40), unique  | Used in the API and in tokens                                                       |
| `org_id`               | bigint               | Must equal the service account's org                                                |
| `service_account_id`   | bigint               | `user.id`                                                                           |
| `name`                 | varchar(190)         | Unique per service account                                                          |
| `enabled`              | bool                 |                                                                                     |
| `issuer_kind`          | varchar(32)          | `github_actions`, `gitlab_com`, `gitlab_self_managed`, `kubernetes`, `generic_oidc` |
| `issuer`               | varchar(2048)        | Compared exactly, in Go                                                             |
| `issuer_hash`          | char(64)             | SHA-256 of `issuer`, for lookup                                                     |
| `audience`             | varchar(1024)        | Never empty                                                                         |
| `conditions`           | text                 | JSON array of conditions                                                            |
| `role_mapping`         | text, nullable       | JMESPath, at most 1,024 characters                                                  |
| `max_lifetime_seconds` | bigint               |                                                                                     |
| `jwks`                 | mediumtext, nullable | Pasted public keys, Kubernetes only                                                 |
| `trust_all_workloads`  | bool                 | The acknowledgement in FR-009                                                       |
| `token_epoch`          | bigint, default 1    | Tokens with another value are rejected                                              |
| `tokens_revoked_at`    | datetime, nullable   | Display only                                                                        |
| `version`              | int                  | Optimistic locking                                                                  |
| `created_by`           | bigint               | User or service account ID                                                          |
| `created`, `updated`   | datetime             | `updated` breaks ties in FR-023                                                     |

**Indexes**: unique `uid`; unique `(service_account_id, name)`; `(issuer_hash, enabled)`; `(org_id, service_account_id)`.

### Validation

| Rule                                                                                               | Requirement    |
| -------------------------------------------------------------------------------------------------- | -------------- |
| At most 20 policies per service account, checked inside the insert transaction                     | FR-001         |
| Not for service accounts managed by plugins                                                        | FR-011         |
| `github_actions` and `gitlab_com` have fixed issuers                                               | FR-004         |
| Issuer is an HTTPS URL with no user info, query or fragment, and is not this instance              | FR-017, R8     |
| Shared issuers need a condition that pins the owner, whatever the kind                             | FR-008, R10    |
| `generic_oidc` on other issuers needs at least one condition                                       | FR-009         |
| `gitlab_self_managed` or `kubernetes` with no conditions needs `trust_all_workloads`               | FR-009         |
| At most 20 conditions; claim name up to 128 characters; value up to 1,024; `in` has 1 to 50 values | bounds         |
| Role mapping compiles and avoids banned functions                                                  | FR-010, R11    |
| Lifetime is between 60 seconds and the instance maximum                                            | FR-010, FR-028 |
| `jwks` only for `kubernetes`, at most 64 KiB and 20 keys, public asymmetric signing keys only      | FR-010, FR-016 |

Private key material in a pasted key set is refused and never echoed or logged.

**Condition** (JSON): `{"claim": "repository", "operator": "equals" | "glob" | "in", "value": "…", "values": ["…"]}`. `values` is used only with `in`.

### State changes

| Event                                  | `enabled`   | `token_epoch`                 | Issued tokens              |
| -------------------------------------- | ----------- | ----------------------------- | -------------------------- |
| Edit without disabling                 | unchanged   | unchanged                     | Keep working               |
| Disable policy                         | false       | +1                            | Rejected                   |
| Enable policy                          | true        | unchanged                     | Earlier ones stay rejected |
| Service account disabled               | unchanged   | +1 on all its policies        | Rejected                   |
| Service account enabled                | unchanged   | unchanged                     | Earlier ones stay rejected |
| Turned off for the org                 | unchanged   | +1 on all policies in the org | Rejected                   |
| Policy, service account or org deleted | row removed | n/a                           | Rejected                   |

Each increment is in the same transaction as the change that causes it.

## Exchange record: `workload_identity_exchange`

| Column                         | Type                  | Notes                                                                  |
| ------------------------------ | --------------------- | ---------------------------------------------------------------------- |
| `id`                           | bigint, PK            | Newest first                                                           |
| `reference_id`                 | varchar(40)           | Returned to the caller                                                 |
| `org_id`, `service_account_id` | bigint                | Owner                                                                  |
| `policy_uid`, `policy_name`    | varchar, nullable     | Copied, so they survive deletion                                       |
| `success`                      | bool                  |                                                                        |
| `reason`                       | varchar(64)           | See the reason table in [exchange-api.md](./contracts/exchange-api.md) |
| `issuer`, `subject`            | varchar(1024)         | Shortened if needed                                                    |
| `claims`                       | text                  | JSON, at most 8 KiB                                                    |
| `claims_truncated`             | bool                  |                                                                        |
| `checks`                       | text, nullable        | JSON, results for this account's policies only                         |
| `token_id`                     | varchar(40), nullable | Success only                                                           |
| `role`                         | varchar(20), nullable | Success only                                                           |
| `token_expires`                | datetime, nullable    | Success only                                                           |
| `created`                      | datetime              |                                                                        |

**Indexes**: `(service_account_id, success, id)`; `(service_account_id, reference_id)`.

**Ownership** (FR-049): A success belongs to the service account used. A failure is recorded for the named service account if the token was verified by the issuer's published keys, or by a pasted key set that account holds, and for each account with a fully matching policy. Any other failure is only in the server log.

**Retention**: Applied after each insert, by the formula in [research.md](./research.md#r13-history).

## Org setting

Stored in `kv_store` as `(org_id, "workload_identity", "enabled")`. Missing means on. `kv_store` rows are already removed with the org.

## Workload token (not stored)

`glwi_` + ES256 JWT with header `typ: glwi+jwt`, `kid: workload-identity-<yyyy-mm>-es256`.

| Claim             | Meaning                                            |
| ----------------- | -------------------------------------------------- |
| `iss`             | `cfg.AppURL`                                       |
| `aud`             | `grafana-workload-identity`                        |
| `sub`             | Service account UID                                |
| `jti`             | Token ID                                           |
| `iat`, `exp`      | Issue and expiry                                   |
| `org_id`, `sa_id` | Org and internal service account ID                |
| `role`            | `None`, `Viewer`, `Editor` or `Admin`              |
| `pol`, `epo`      | Policy UID and epoch                               |
| `attr`            | Attribution: at most 8 claims, 256 characters each |

Attribution claims by kind: GitHub `repository`, `ref`, `workflow`, `run_id`, `run_attempt`, `actor`; GitLab `project_path`, `ref`, `pipeline_id`, `job_id`, `user_login`; others `sub`. `sub` is always included.

**Effective role**: the lower of `role` and the service account's current role, recalculated on every request.

## In memory, per server

| Structure               | Contents                                                                             | Lifetime                             |
| ----------------------- | ------------------------------------------------------------------------------------ | ------------------------------------ |
| Revocation snapshot     | Policy UID to epoch, enabled, org and account; account disabled and role; org switch | Reload every 15 s; unusable at 5 min |
| Issuer keys             | Issuer to discovery keys and fetch time. Never pasted keys                           | 15 min by default                    |
| Token verification keys | Key ID to public key                                                                 | 5 min                                |
| Rate limit buckets      | By client address, by issuer and subject, by user                                    | Idle expiry, bounded count           |

## Identity additions

`authn.Identity` and `user.SignedInUser` gain an optional `WorkloadIdentity` value: token ID, policy UID, bound role, expiry and attribution. It is never serialised to JSON or the database. When present, it changes `GetCacheKey` and the authorization subject as described in [research.md](./research.md#r4-enforcing-the-tokens-role-in-every-component-fr-035).
