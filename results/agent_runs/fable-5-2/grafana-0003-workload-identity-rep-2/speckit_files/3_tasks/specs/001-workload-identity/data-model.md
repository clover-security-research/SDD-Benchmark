# Data Model: Workload Identity for Service Accounts

**Feature**: `001-workload-identity` | **Date**: 2026-12-25 | **Research**: [research.md](./research.md)

## Overview

| Entity | Storage | Lifetime |
|--------|---------|----------|
| Trust policy | SQL table `workload_identity_trust_policy` | Until deleted, or its service account is deleted |
| Condition | JSON inside the trust policy row | With the policy |
| Exchange record | SQL table `workload_identity_exchange` | Trimmed by the clean-up job |
| Org Workload Identity setting | Existing `kv_store` (org-scoped) | Until changed |
| Issuer key cache | In memory, per replica | TTL (default 15 m) |
| Workload token | Not stored; self-contained signed token | Until `exp` |

## Trust policy

Table `workload_identity_trust_policy`.

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint, PK, auto-increment | Internal |
| `uid` | varchar(40), not null | Public identifier, generated with `util.GenerateShortUID` |
| `org_id` | bigint, not null | Always the service account's org (FR-001) |
| `service_account_id` | bigint, not null | `user.id` of the service account |
| `name` | varchar(190), not null | Unique per service account |
| `enabled` | bool, not null, default true | FR-003 |
| `issuer_kind` | varchar(32), not null | `github`, `gitlab`, `gitlab_self_managed`, `kubernetes`, `oidc` |
| `issuer` | varchar(512), not null | HTTPS URL, compared exactly to the token's `iss` |
| `audience` | varchar(512), not null | Non-empty |
| `conditions` | text, not null | JSON array of conditions, `[]` when none |
| `role_mapping` | text, null | JMESPath expression |
| `max_lifetime_seconds` | int, not null, default 3600 | |
| `jwks` | mediumtext, null | Pasted public key set; `kubernetes` kind only |
| `created_by` | bigint, not null | User ID of the creator |
| `created` | datetime, not null | |
| `updated` | datetime, not null | Used for tie-breaking |

Indexes: unique `(org_id, uid)`; unique `(service_account_id, name)`; index `(issuer, enabled)` for the exchange lookup; index `(org_id, service_account_id)`.

**Validation (on create and update)**

- The service account exists in the caller's org and is a service account (FR-044).
- At most 20 policies per service account; the count and insert run in one transaction (FR-002).
- `name`: 1 to 190 characters, unique within the service account.
- `issuer`: absolute `https` URL with a host, no query, fragment or user info (FR-006). For kind `github` it must be `https://token.actions.githubusercontent.com`; for `gitlab`, `https://gitlab.com`. For `kubernetes` with a pasted key set it is still required, since it is matched against `iss`.
- `audience`: non-empty; the API fills the instance's `AppURL` when omitted (FR-007).
- `conditions`: at most 20; each valid as below. Shared-issuer rule from research R10 (FR-009).
- `role_mapping`: must compile as JMESPath (FR-010).
- `max_lifetime_seconds`: between 60 and the instance ceiling (FR-011).
- `jwks`: only when `issuer_kind` is `kubernetes`; valid JWK Set with 1 to 16 keys, 64 KiB at most; public keys only (any private or symmetric key material is rejected and not stored); RSA of at least 2048 bits, EC P-256/P-384/P-521 or Ed25519 (FR-030).

**State**: `enabled` ⇄ `disabled` by update; deleted by explicit delete or by service account deletion. Every write sets `updated`.

**Relationships**: many policies to one service account (`user` row with `is_service_account`); one policy to many exchange records.

## Condition

Element of `conditions`.

| Field | Type | Notes |
|-------|------|-------|
| `claim` | string | Top-level claim name, 1 to 128 characters |
| `operator` | string | `equals`, `glob`, `in` |
| `value` | string | For `equals` and `glob`; 1 to 512 characters |
| `values` | string array | For `in`; 1 to 50 entries, each 1 to 512 characters |

Evaluation rules are in research R10.

## Exchange record

Table `workload_identity_exchange`.

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint, PK, auto-increment | Also the "history entry" identifier used by Check policy |
| `org_id` | bigint, not null | |
| `service_account_id` | bigint, not null | |
| `policy_id` | bigint, null | Null for unverified attempts recorded against a named service account |
| `policy_name` | varchar(190), null | Copied so the entry stays readable after the policy is deleted |
| `outcome` | varchar(16), not null | `success`, `failure` |
| `reason` | varchar(1024), not null | Empty for success; otherwise the failed checks or verification reason |
| `verified` | bool, not null | False when signature or validity could not be verified (FR-039) |
| `issuer` | varchar(512), not null | |
| `subject` | varchar(512), not null | |
| `claims` | text, not null | JSON object of the presented token's claims, capped at 8 KiB |
| `claims_truncated` | bool, not null | |
| `token_id` | varchar(40), null | `jti` of the issued token; success only |
| `role` | varchar(16), null | Success only |
| `expires_at` | datetime, null | Success only |
| `created` | datetime, not null | |

Indexes: `(service_account_id, created)`; `(org_id, service_account_id)`.

Never stored: the presented platform token, the issued workload token, signatures.

**Retention**: research R13. Rows are removed by the clean-up job and when the service account is deleted.

## Org Workload Identity setting

`kv_store` row: `org_id` = the org, `namespace` = `workloadidentity`, `key` = `disabled`, `value` = `true` or absent. Absent means on. Read during exchanges and by the settings endpoint; not read when a workload token is used.

## Issuer key cache (in memory)

| Field | Notes |
|-------|-------|
| `issuer` | Key; exact issuer string |
| `metadata` | Discovery document fields (`issuer`, `jwks_uri`); absent for built-in key locations |
| `keys` | Public JWK Set |
| `fetchedAt` | For TTL |
| `lastRefreshAttempt` | Enforces one unknown-key refresh per 30 s |

Shared by all policies using the issuer. Never holds pasted keys (FR-019).

## Workload token (not stored)

Claims and header are defined in [contracts/workload-token.md](./contracts/workload-token.md). Logical fields: instance issuer, fixed audience, org ID, service account ID and UID, role, policy UID, unique token ID, issued-at, expiry, attribution (issuer, subject, repository, ref, run ID, project path, pipeline ID).

## Permissions

| Action | Scope | Granted through |
|--------|-------|-----------------|
| `serviceaccounts.trustpolicies:read` | `serviceaccounts:id:<id>` | `Edit` and `Admin` levels on the service account; `fixed:serviceaccounts:reader` (org Admin) |
| `serviceaccounts.trustpolicies:write` | `serviceaccounts:id:<id>` | `Admin` level on the service account; `fixed:serviceaccounts:writer` (org Admin) |

## Migrations

1. Create `workload_identity_trust_policy` with its indexes.
2. Create `workload_identity_exchange` with its indexes.
3. Code migration adding the two new actions to existing managed roles (research R15).

All are registered from `pkg/services/sqlstore/migrations/migrations.go`; the migration ID golden file is regenerated.
