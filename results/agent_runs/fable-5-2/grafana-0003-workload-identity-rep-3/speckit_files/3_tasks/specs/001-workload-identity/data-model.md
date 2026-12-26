# Data Model: Workload Identity for Service Accounts

**Feature**: `001-workload-identity` | **Date**: 2026-12-26 | Decisions referenced as R*n* are in [research.md](./research.md).

## Overview

```text
org ──1───*── service account (user, is_service_account) ──1───0..20── trust policy
                         │                                              │
                         └──1───*── exchange record ──*───0..1──────────┘
org ──1───0..1── organization setting (kvstore)
issuer (URL) ──1───0..1── issuer key cache entry (memory only)
workload token (signed, not stored) ── refers to ── org, service account, trust policy + revision
```

## Trust policy — table `sa_trust_policy`

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint, primary key | Internal only; never used in the API. |
| `uid` | string(40), unique | Generated; the identifier used in the API and in tokens. |
| `org_id` | bigint | Copied from the service account when created; never taken from the request body. |
| `service_account_id` | bigint | The owning service account (`user.id`). Never taken from the request body. |
| `name` | string(190) | Required; unique per service account. |
| `enabled` | bool | Default true. |
| `issuer_kind` | string(32) | `github_actions`, `gitlab_com`, `gitlab_self_managed`, `kubernetes`, `generic`. Informational and used as a metric label; rules for shared issuers follow the issuer URL, not this field. |
| `issuer` | string(512) | Required; `https` URL; compared exactly; not the instance's own URL. |
| `audience` | string(512) | Required, not empty; defaults to the instance URL in the editor. |
| `conditions` | text (JSON) | List of conditions, at most 20. |
| `role_mapping` | text | Optional; at most 1,024 characters; must compile. |
| `max_ttl_seconds` | int | Default 3600; 1 to the instance ceiling. |
| `jwks` | text | Optional pasted key set; Kubernetes kind only; at most 64 KiB, 20 keys, public keys only. |
| `revision` | bigint | Starts at 1; increases when `issuer`, `audience`, `conditions`, `role_mapping` or `jwks` change (R7). |
| `created_by` | bigint | User who created it. |
| `created`, `updated` | datetime | |

Indexes: unique (`uid`); unique (`org_id`, `service_account_id`, `name`); (`org_id`, `service_account_id`); (`issuer`, `enabled`).

Validation on save (FR-001 to FR-010, R10):

- At most 20 policies per service account; the 21st is refused with a message naming the limit.
- The service account exists in the caller's organization and is not externally managed.
- Shared public issuer (GitHub Actions, GitLab.com by URL): at least one ownership condition, otherwise refused with an explanation.
- A pasted key set is refused for a shared public issuer and for kinds other than Kubernetes.
- Every `glob` pattern and the role mapping compile.

State: `enabled` ⇄ `disabled`; delete removes the row. Disabling, deleting or a revision change stops new exchanges immediately and issued tokens within one minute.

### Condition (embedded in `conditions`)

| Field | Type | Rules |
|-------|------|-------|
| `claim` | string | Top-level claim name; 1 to 128 characters. |
| `operator` | string | `equals`, `glob`, `in`. |
| `value` | string | For `equals` and `glob`; at most 256 characters. |
| `values` | list of string | For `in`; 1 to 50 entries of at most 256 characters. |

## Exchange record — table `sa_token_exchange`

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint, primary key | |
| `uid` | string(40), unique | The reference returned in error responses and logs. |
| `org_id`, `service_account_id` | bigint | From the selected or named service account. |
| `policy_uid` | string(40), nullable | The selected policy, or the policy that rejected; empty when several policies rejected (detail then lists each). |
| `policy_name` | string(190) | Name at the time, so the row stays readable after the policy is deleted. |
| `outcome` | string(16) | `success`, `failure`. |
| `reason` | string(64) | Fixed codes: `ok`, `audience_mismatch`, `condition_failed`, `role_mapping_invalid`, `role_mapping_error`, `lifetime_invalid`, `policy_disabled`. |
| `detail` | text (JSON) | Per policy and per check: claim, operator, expected, actual, met. Expected values live only here. |
| `claims` | text (JSON) | The presented token's claims; each value at most 256 characters, document at most 8 KiB, marked when cut. |
| `token_id` | string(40) | Successes: the issued token's `jti`. |
| `token_role` | string(16) | Successes: role carried. |
| `token_expires` | datetime | Successes. |
| `created` | datetime | |

Index: (`org_id`, `service_account_id`, `outcome`, `created`).

Rules (FR-026 to FR-028, R13):

- Written only when the token was verified for at least one policy of the service account concerned.
- Never contains the presented token or the issued token, whole, in part, or hashed.
- Retention per service account: newest *N* successes and newest *N* failures (*N* default 500), pruned every 10 minutes. The list returns the newest 500 overall.
- Failure rows are subject to a per-service-account write budget and de-duplication.
- Rows are removed when the service account is deleted (in the legacy store's deletion statements) and by the pruning job for any other deletion path.

## Organization setting — `kvstore`

| Key | Value | Rules |
|-----|-------|-------|
| org ID, namespace `workloadidentity`, key `enabled` | `true` / `false` | Absent means on. Changed by organization admins. Off stops exchanges immediately and issued tokens within one minute, for that organization only. |

## Issuer key cache — memory only

| Field | Notes |
|-------|-------|
| `issuer` | Cache key; exact issuer string. |
| `metadata` | Parsed discovery document (issuer, `jwks_uri`, supported algorithms). |
| `keys` | Public keys from `jwks_uri`. |
| `fetched_at`, `expires_at` | Lifetime from configuration (default 15 minutes). |
| `last_refresh_at` | Enforces one forced refresh per 30 seconds. |
| `last_error` | Failure kind, cached 30 seconds. |

Shared by all policies naming the issuer. Never contains a pasted key set; pasted key sets are read from the policy row only when verifying for that policy.

## Workload token — not stored

Fields and validation are in [contracts/workload-token.md](./contracts/workload-token.md). Bound to one organization, one service account, one policy at one revision, and one role.

## Policy and organization state cache — memory only

Used when validating workload tokens (R7).

| Key | Value | Lifetime |
|-----|-------|----------|
| policy UID | exists, enabled, org ID, service account ID, revision | 30 seconds |
| org ID | enabled | 30 seconds |

## Permissions

| Action | Scope | Granted to |
|--------|-------|-----------|
| `serviceaccounts.trustpolicies:read` | `serviceaccounts:id:<id>` | Managed *Edit* and *Admin*; `fixed:serviceaccounts:reader`, `fixed:serviceaccounts:writer` |
| `serviceaccounts.trustpolicies:write` | `serviceaccounts:id:<id>` | Managed *Admin*; `fixed:serviceaccounts:writer` |
| `serviceaccounts.workloadidentity:write` | none | `fixed:serviceaccounts:writer` |

## Migrations

1. Create `sa_trust_policy` and its indexes.
2. Create `sa_token_exchange` and its index.
3. Add the two trust-policy actions to existing managed service-account permissions (*Edit*: read; *Admin*: read and write).

The migration ID golden file is updated with them.
