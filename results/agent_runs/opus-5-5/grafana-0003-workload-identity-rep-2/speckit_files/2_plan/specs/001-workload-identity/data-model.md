# Data Model: Workload Identity for Service Accounts

**Feature**: `001-workload-identity` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

The SQL tables are created by migrator migrations in `pkg/services/sqlstore/migrations/workloadidentity/`. The Go models live in `pkg/services/workloadidentity/models.go`. Column types use the migrator's dialect-neutral types (`DB_BigInt`, `DB_NVarchar`, `DB_Text`, `DB_Bool`, `DB_DateTime`), so SQLite, MySQL and PostgreSQL are all supported.

---

## 1. TrustPolicy — table `workload_identity_trust_policy`

| Field (Go / column) | Type | Rules |
|---|---|---|
| `ID` / `id` | BigInt PK autoincr | internal |
| `UID` / `uid` | NVarchar(40) | unique per org; generated with `util.GenerateShortUID()`; used in URLs and tokens |
| `OrgID` / `org_id` | BigInt | must equal the service account's org |
| `ServiceAccountID` / `service_account_id` | BigInt | FK (logical) → `user.id` where `is_service_account = true` |
| `Name` / `name` | NVarchar(190) | 1–190 chars, trimmed; unique per service account |
| `Enabled` / `enabled` | Bool | default `true` |
| `IssuerKind` / `issuer_kind` | NVarchar(32) | enum `github_actions` \| `gitlab_com` \| `gitlab_self_managed` \| `kubernetes` \| `generic_oidc` |
| `Issuer` / `issuer` | NVarchar(512) | normalized URL (lowercase scheme and host, no trailing `/`, no default port, no query or fragment); must be `https` (or `http` if `allow_insecure_http_issuers`); fixed for `github_actions` (`https://token.actions.githubusercontent.com`) and `gitlab_com` (`https://gitlab.com`); other kinds MUST NOT use those two (FR-009) |
| `Audience` / `audience` | NVarchar(512) | non-empty; default `cfg.AppURL` without trailing `/` (FR-004) |
| `Conditions` / `conditions` | Text (JSON array of `Condition`) | 0–20 items; empty only for kinds that allow it, together with `acknowledgeUnrestricted=true` (FR-008) |
| `RoleMapping` / `role_mapping` | Text, nullable | ≤ 2048 chars; must compile as JMESPath (FR-006) |
| `MaxLifetimeSeconds` / `max_lifetime_seconds` | BigInt | default 3600; 60 ≤ v ≤ `max_workload_token_lifetime` (FR-007) |
| `JWKS` / `jwks` | Text, nullable | only for `kubernetes`; must parse as a JWKS with 1–20 asymmetric public keys and no private parts; ≤ 64 KiB |
| `CreatedBy` / `created_by` | BigInt | user/service account ID of the creator |
| `Created` / `created` | DateTime | |
| `Updated` / `updated` | DateTime | used as the tie-breaker (FR-016) |

**Indexes**: `UQE_wi_policy_org_uid (org_id, uid)`, `UQE_wi_policy_sa_name (org_id, service_account_id, name)`, `IDX_wi_policy_issuer_enabled (issuer, enabled)` (exchange lookup by `iss`), `IDX_wi_policy_sa (org_id, service_account_id)`.

**Invariants**

- At most **20** policies per service account (FR-001). This is checked in the create transaction with `SELECT COUNT(*) … FOR UPDATE` (or the dialect equivalent); on conflict it returns `409 workloadidentity.policy-limit`.
- The owner-pinning rule ([research.md R7](./research.md#r7-owner-pinning-rule-fr-008-fr-009)) is validated on create, update and enable.
- `JWKS` set ⇒ `IssuerKind == kubernetes`. Exchanges for that policy never fetch from the issuer.

**State**: `enabled ⇄ disabled` (PATCH `enabled`), then `deleted` (hard delete). Disable or delete ⇒ new exchanges are refused immediately, and issued tokens stop working within 60 seconds ([R11](./research.md#r11-revocation-and-role-ceiling-without-a-db-query-per-request-fr-025-sc-005-sc-006)). Exchange records keep `policy_uid` and `policy_name` as copied snapshot values, so they still display after the policy is deleted.

## 2. Condition (embedded JSON)

```json
{ "claim": "repository", "operator": "equals", "value": "kestrel/observability-as-code" }
{ "claim": "ref", "operator": "glob", "value": "refs/heads/release/**" }
{ "claim": "environment", "operator": "in", "values": ["prod", "staging"] }
```

| Field | Rules |
|---|---|
| `claim` | 1–128 chars, matches `^[A-Za-z0-9_:.\-/]+$`; top-level claim name only (no paths) |
| `operator` | `equals` \| `glob` \| `in` |
| `value` | required for `equals`/`glob`; 1–512 chars |
| `values` | required for `in`; 1–100 items, each 1–512 chars, no duplicates |

**Evaluation**: The claim must be present. A string claim is compared directly. A list claim is accepted only for `equals` and `in`, and matches if any element that is a string matches. Any other type fails with reason `not_a_string`. The result per condition is `{claim, operator, expected, actual, passed, reason}`. Only `claim` + `actual` are ever shown to the exchange caller.

## 3. ExchangeRecord — table `workload_identity_exchange`

| Field (Go / column) | Type | Rules |
|---|---|---|
| `ID` / `id` | BigInt PK autoincr | |
| `RefID` / `ref_id` | NVarchar(40) | random `wix_<base32 16B>`; also returned to the caller and logged |
| `OrgID` / `org_id` | BigInt | |
| `ServiceAccountID` / `service_account_id` | BigInt | |
| `PolicyUID` / `policy_uid` | NVarchar(40), nullable | the policy chosen (success), or the closest candidate (failure, for display) |
| `PolicyName` / `policy_name` | NVarchar(190), nullable | snapshot |
| `Outcome` / `outcome` | NVarchar(32) | `success` \| `no_match` \| `rate_limited` \| `disabled` \| `invalid_lifetime` |
| `Reason` / `reason` | NVarchar(255) | short reason code/text |
| `Checks` / `checks` | Text (JSON) | per candidate policy: audience result + each condition `{claim, operator, expected, actual, passed, reason}` + role mapping result (`mapped`, `ceiling`, `granted`) |
| `Claims` / `claims` | Text (JSON) | **verified** claims of the OIDC token, ≤ 16 KiB (larger values are truncated with a marker); never the raw token (FR-030) |
| `Issuer` / `issuer` | NVarchar(512) | verified `iss` |
| `Subject` / `subject` | NVarchar(512) | verified `sub` |
| `TokenID` / `token_id` | NVarchar(40), nullable | `jti` of the issued workload token (success only) |
| `Role` / `role` | NVarchar(16), nullable | granted role (success only) |
| `ExpiresAt` / `expires_at` | DateTime, nullable | (success only) |
| `Created` / `created` | DateTime | |

**Indexes**: `IDX_wi_exchange_sa_created (org_id, service_account_id, created)`, `UQE_wi_exchange_ref (ref_id)`.

**Write rule (FR-031)**: A record is written **only** when (a) the exchange succeeded for that service account, or (b) the exchange failed **after** signature verification **and** the request named that service account (`service_account` parameter) **and** that service account is in an org with the feature on. All other failures go only to the server log and metrics.

**Retention**: After each insert, the oldest rows beyond `history_size` (default 500) for `(org_id, service_account_id)` are deleted in the same transaction. The rows are also deleted when the service account or org is deleted.

## 4. WorkloadToken (not stored)

A signed `glwi_` JWS. The claims are listed in [contracts/workload-token.md](./contracts/workload-token.md). It is bound to `org_id`, the service account `uid`/`id`, `policy_uid`, `role`, `exp` and `jti`. The only server-side trace is the success `ExchangeRecord` (`token_id`, `role`, `expires_at`). The **Tokens** tab (`/api/serviceaccounts/:id/tokens`, backed by `api_key`) never shows it (FR-032).

**Lifecycle**: issued → valid → (expired | revoked-by-state). Revocation is derived from state and is not tracked per token: policy disabled or deleted, service account disabled or deleted, org switch off, or instance switch off. The effective role is `min(token.role, current saRole)`.

## 5. IssuerKeyCache (in memory, per replica)

| Field | Notes |
|---|---|
| `issuer` (key) | normalized issuer URL |
| `discovery` | parsed `{issuer, jwks_uri}` (other fields ignored) |
| `keys` | `jose.JSONWebKeySet` (public, asymmetric only) |
| `fetchedAt`, `expiresAt` | `expiresAt = fetchedAt + issuer_cache_ttl` |
| `lastForcedRefreshAt` | enforces ≤ 1 forced refresh / 30 s / issuer |
| `lastError` | classified reason (see R5) |

Policies with pasted JWKS do not use this cache. Their keys are parsed once per policy version and kept in an LRU keyed by `(policy_uid, updated)`.

## 6. RevocationSnapshot (in memory, per replica, TTL 30 s)

Key `(org_id, service_account_id, policy_uid)` → `{saUID, saLogin, saName, saRole, saDisabled, policyEnabled, policyExists, orgEnabled, loadedAt}`. It is loaded by one batched query on a miss, and local writes evict the matching entries. See [R11](./research.md#r11-revocation-and-role-ceiling-without-a-db-query-per-request-fr-025-sc-005-sc-006).

## 7. OrgWorkloadIdentitySetting (kvstore)

`kvstore` namespace `workload-identity`, key `enabled`, org-scoped. Values are `"true"`/`"false"`. A missing key means **enabled** (the instance-level gates still apply). Only callers with `serviceaccounts.workloadidentity.settings:write` can change it (FR-033).

## 8. Relationships

```text
org 1──* service account (user.is_service_account) 1──* TrustPolicy (≤20) ──* Condition (embedded)
service account 1──* ExchangeRecord (≤ history_size, newest kept)
TrustPolicy 0..1──* ExchangeRecord (by policy_uid snapshot)
issuer (string) 1──1 IssuerKeyCache ──* TrustPolicy (same issuer)
org 1──1 OrgWorkloadIdentitySetting
WorkloadToken ─references→ org, service account, TrustPolicy (validated through RevocationSnapshot)
```

## 9. Policy selection (FR-015, FR-016, FR-018)

1. Candidates = enabled policies with `issuer == verified iss` whose service account is enabled, in orgs with the feature on. If the `service_account` UID is given, only that service account's policies are used (the UID is resolved across orgs, since UIDs are unique per instance; if it is not found or its org is off, the result is the generic `no_match`).
2. Keep the candidates whose key source verified the token, whose audience matches, and whose conditions all pass.
3. Group them by service account. If more than one service account remains and none was named, the result is `ambiguous`.
4. Within the service account, pick the policy with the most conditions; on a tie, the one with the greatest `updated`; on a further tie, the greatest `id` (deterministic).
5. Lifetime = `min(requested_lifetime or policy.max, policy.max, cfg.max_workload_token_lifetime)`. A `requested_lifetime` that is ≤ 0 or not an integer gives `invalid_request`.
6. Role = `min(roleMapping(claims) or saRole, saRole)`.
