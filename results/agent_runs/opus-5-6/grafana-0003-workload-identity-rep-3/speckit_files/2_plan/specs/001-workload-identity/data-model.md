# Data Model: Workload Identity for Service Accounts

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

Column types are indicative; migrations use the existing xorm migrator for SQLite, MySQL and Postgres. Times are UTC.

```text
org 1──0..1 workload_identity_org_setting
 └─1──* service account (user, is_service_account) 1──0..20 workload_identity_policy
                                                   1──0..500 workload_identity_exchange
```

## Trust policy: `workload_identity_policy`

| Field | Type | Rules |
|---|---|---|
| `id` | bigint, key | Internal only |
| `uid` | varchar(40), unique | Always server-generated, never reused |
| `org_id` | bigint | Must equal the service account's org |
| `service_account_id` | bigint | Not an externally managed service account (FR-011) |
| `name` | varchar(190) | Required; unique within the service account |
| `enabled` | bool | Default true |
| `epoch` | bigint | Starts at 1; +1 on each change from enabled to disabled |
| `issuer` | varchar(512) | Absolute `https` URL without user info, query or fragment; stored exactly as entered |
| `issuer_hash` | char(64) | SHA-256 of `issuer`, for a portable index; the full value is still compared |
| `issuer_kind` | varchar(32) | See below |
| `audience` | varchar(512) | Required; API and editor default it to the instance URL |
| `conditions` | text (JSON) | List of conditions, at most 20 |
| `no_conditions_acknowledged` | bool | Must be true when `conditions` is empty (FR-008) |
| `role_mapping` | text | Optional, at most 1,024 characters, valid JMESPath, restricted functions |
| `max_lifetime_seconds` | int | 60 up to the instance maximum; default 3,600 or the instance maximum if lower |
| `jwks` | text, nullable | Kubernetes only; at most 64 KiB and 20 keys; public asymmetric keys only |
| `created_by`, `updated_by` | varchar(190) | Identity UID of the actor |
| `created`, `updated` | datetime | `updated` breaks ties (FR-021); stored to at least millisecond precision |

**Indexes**: unique `uid`; unique `(service_account_id, name)`; `(issuer_hash, enabled)`; `(org_id, service_account_id)`.

**Limit**: The 20-policy limit is checked in the same transaction as the insert, after locking the service account's row (or SQLite's write transaction), so parallel requests cannot exceed it.

### Issuer kind

| Value | Conditions | Pasted keys |
|---|---|---|
| `github_actions` | Required, must pin the owner | No |
| `gitlab_com` | Required, must pin the owner | No |
| `gitlab_self_managed` | Optional with acknowledgement | No |
| `kubernetes` | Optional with acknowledgement | Yes |
| `generic_oidc` | At least one required | No |

The server overrides the requested kind for known shared issuers and refuses the optional-condition kinds for other known shared issuers ([R8](./research.md#r8-shared-issuers-and-owner-pinning)). These rules apply on every create and update.

### Condition

| Field | Rules |
|---|---|
| `claim` | Exact top-level claim name, 1–128 characters |
| `operator` | `equals`, `glob` or `in` |
| `values` | Non-empty strings, each at most 1,024 characters. Exactly one for `equals` and `glob`; 1–100 for `in` |

### State changes

```text
create ──> enabled ──disable (epoch+1)──> disabled ──enable──> enabled (old tokens stay refused)
              └───────────── delete ──────────┴──> gone (old tokens refused)
```

Other edits do not change `epoch`; they affect only new exchanges. Disabling an already disabled policy changes nothing. The epoch is incremented in the update statement itself, not read and written back.

## Org setting: `workload_identity_org_setting`

| Field | Rules |
|---|---|
| `org_id` | Primary key |
| `enabled` | A missing row means enabled, with epoch 0 |
| `epoch` | +1 on each change from on to off |
| `updated`, `updated_by` | Who changed it and when |

## Exchange record: `workload_identity_exchange`

| Field | Type | Rules |
|---|---|---|
| `id` | bigint, key | Order within the history |
| `reference` | varchar(40), unique | Random, at least 128 bits; shown to the pipeline |
| `org_id`, `service_account_id` | bigint | Ownership checks on every read |
| `policy_uid`, `policy_name` | nullable | Name copied at the time; empty if no single policy applied |
| `outcome` | `success` or `failure` | |
| `reason` | varchar(64) | From the reason list |
| `checks` | text (JSON) | Per policy: check name, expected, actual, passed. Expected values visible only here |
| `issuer`, `subject` | varchar(512), text | From the verified token |
| `claims` | text (JSON) | All verified claims; the presented token is limited to 16 KiB |
| `token_id`, `role`, `role_capped`, `role_only`, `expires_at` | nullable | Success only |
| `created` | datetime | |

**Indexes**: unique `reference`; `(service_account_id, outcome, id)`.

**Never stored**: the presented token, its signature, the workload token, or a hash of either.

**What is recorded**: every success; a failure only if the workload named this service account and the signature was valid (FR-044).

**Retention**, with N = history size, S = successes and F = failures:

- Failures kept: newest `min(F, max(floor(N/2), N − S))`
- Successes kept: newest `min(S, N − failures kept)`

### Reasons

| Reason | Recorded in history | Meaning |
|---|---|---|
| `ok` | Yes | Token issued |
| `audience_mismatch`, `condition_failed` | If named | A policy check failed |
| `role_mapping_failed` | If named | Expression failed or returned an unsupported value |
| `not_accepted` | If the account exists and is named | No enabled policy for the issuer, or account, policy or org disabled |
| `ambiguous` | No | Matches on several service accounts |
| `signature_invalid`, `algorithm_not_allowed`, `issuer_keys_unavailable` | No | Signature could not be verified |
| `token_expired`, `token_not_yet_valid`, `expiry_missing` | If named | Time checks, made after signature verification |
| `rate_limited`, `invalid_request` | No | Server log only |

## Workload token (not stored)

Fields and verification rules: [contracts/workload-token.md](./contracts/workload-token.md).

## In-memory state (per server)

| State | Key | Lifetime |
|---|---|---|
| Issuer keys and discovery data | Issuer | 15 minutes, plus 1 hour if refresh fails; at most 1,000 issuers |
| Policy state (enabled and epoch for policy and org) | Policy UID | Refresh after 20 seconds; unusable after 45 seconds |
| Workload token public keys | Key ID | Until the key expires |
| Rate limiters | Issuer, subject and key source; source address; user | Bounded LRU |

Pasted keys are never placed in the shared issuer cache.

## Deletion

| Event | Policies | History | Outstanding tokens |
|---|---|---|---|
| Policy deleted | Deleted | Kept, with copied policy name | Refused within 60 seconds |
| Service account deleted (both paths) | Deleted | Deleted | Refused within 60 seconds |
| Org deleted | Deleted, with org setting | Deleted | Refused within 60 seconds |

A cleanup job removes rows whose service account no longer exists.

## Permission migration

| Existing role | Existing permission | Added with the same scope |
|---|---|---|
| Managed or custom | `serviceaccounts:read` | `serviceaccounts.trustpolicies:read` |
| Managed, action-set-only | `serviceaccounts:edit` or `serviceaccounts:admin` | `serviceaccounts.trustpolicies:read` |
| Managed, Admin level | `serviceaccounts.permissions:write` or `serviceaccounts:admin` | `serviceaccounts.trustpolicies:write` |

`basic:` and `fixed:` roles are excluded because seeding updates them. The migration can be repeated without creating duplicates.
