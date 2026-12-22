# Data Model: Workload Identity for Service Accounts

**Feature**: `001-workload-identity-keyless-ci` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Storage choices are justified in research R-02. The Go types live in `pkg/services/workloadidentity/models.go`. The
SQL tables are created by `pkg/services/sqlstore/migrations/workloadidentity/migrations.go`. Adding them requires a
human to regenerate the migration-ID golden file.

---

## 1. TrustPolicy (table `workload_trust_policy`)

| Field | Go type | SQL | Notes / validation |
|---|---|---|---|
| `ID` | `int64` | `id BIGINT PK AUTOINCREMENT` | internal |
| `UID` | `string` | `uid NVARCHAR(40) NOT NULL` | `util.GenerateShortUID()`, unique per org |
| `OrgID` | `int64` | `org_id BIGINT NOT NULL` | must equal the SA's org |
| `ServiceAccountID` | `int64` | `service_account_id BIGINT NOT NULL` | `user.id` with `is_service_account = true` |
| `Name` | `string` | `name NVARCHAR(190) NOT NULL` | 1–190 chars, unique per SA |
| `Enabled` | `bool` | `enabled BOOL NOT NULL DEFAULT true` | FR-002 |
| `IssuerKind` | `IssuerKind` | `issuer_kind NVARCHAR(32) NOT NULL` | enum below. Informational and used as a metric label. Security checks use `Issuer` |
| `Issuer` | `string` | `issuer NVARCHAR(512) NOT NULL` | absolute URL; `https` (or `http` if `allow_insecure_http_issuers`); no query/fragment; stored **normalised** (lowercase scheme and host, no trailing `/`); exact match with token `iss` after the same normalisation |
| `Audience` | `string` | `audience NVARCHAR(512) NOT NULL` | default `cfg.AppURL` without trailing `/` (FR-004); non-empty |
| `Conditions` | `[]Condition` | `conditions TEXT NOT NULL` (JSON) | ≤ 32 entries; see Condition |
| `RoleMapping` | `string` | `role_mapping TEXT NULL` | optional JMESPath; ≤ 1024 chars; must parse; escalation check (R-08) |
| `MaxLifetimeSeconds` | `int64` | `max_lifetime_seconds BIGINT NOT NULL` | default 3600; 60 ≤ v ≤ `cfg.WorkloadIdentity.MaxTokenLifetime` (default 43200) (FR-010) |
| `JWKS` | `*jose.JSONWebKeySet` | `jwks TEXT NULL` (JSON) | optional pasted public key set; ≤ 64 KiB; ≤ 20 keys; public keys only (reject if any key `IsPublic() == false`); asymmetric only |
| `CreatedBy` | `int64` | `created_by BIGINT NOT NULL` | user ID |
| `Created` | `time.Time` | `created DATETIME NOT NULL` | |
| `Updated` | `time.Time` | `updated DATETIME NOT NULL` | used as the specificity tie-break (FR-016) |

**Indexes**: `UQE_workload_trust_policy_org_id_uid (org_id, uid)`, `UQE_workload_trust_policy_sa_name
(service_account_id, name)`, `IDX_workload_trust_policy_issuer (issuer)`, `IDX_workload_trust_policy_sa
(service_account_id)`.

**Invariants**

- At most **20** policies per SA (FR-001). Enforced in `Store.Create` inside a transaction with
  `SELECT COUNT(*) … WHERE service_account_id = ?`. A losing concurrent insert gets `409`.
- **Shared-issuer pin** (FR-006/SD-1): if the normalised `Issuer` is in `SharedIssuers`, at least one pinning
  condition must be present (R-08). Otherwise a save with empty `Conditions` succeeds and the response sets
  `warnings: ["unconditional_issuer"]`.
- **Role-mapping escalation** (FR-009/SD-3): checked against the SA's current role at save time.
- **SA deletion** cascades: `DeleteBySA(orgID, saID)` removes policies and history (R-09).
- `IssuerKind = kubernetes` with `JWKS` set: the issuer still must match the token `iss`, but no network fetch ever
  happens for that policy.

### IssuerKind (enum)

`github_actions` · `gitlab_com` · `gitlab_self_managed` · `kubernetes` · `generic_oidc`

### SharedIssuers (built-in, code constant)

| Issuer | Pinning claims |
|---|---|
| `https://token.actions.githubusercontent.com` | `repository`, `repository_id`, `repository_owner`, `repository_owner_id`, `sub` |
| `https://gitlab.com` | `project_path`, `project_id`, `namespace_path`, `namespace_id`, `sub` |

## 2. Condition (embedded JSON in `TrustPolicy.Conditions`)

| Field | Type | Validation |
|---|---|---|
| `claim` | `string` | 1–128 chars; top-level claim name. Dotted paths are **not** supported in v1 (it keeps semantics explicit) |
| `operator` | `"equals" \| "glob" \| "in"` | required |
| `value` | `string` | required for `equals`/`glob`; ≤ 512 chars; the `glob` pattern must compile |
| `values` | `[]string` | required for `in`; 1–100 entries; each ≤ 512 chars |

**Evaluation result** (`ConditionResult`, not persisted except inside history `reason`/check output):
`{claim, operator, expected, actual, passed}`. `actual` is the string form of the claim value, or `"(missing)"`.

## 3. ExchangeRecord (table `workload_exchange`)

| Field | Go type | SQL | Notes |
|---|---|---|---|
| `ID` | `int64` | `id BIGINT PK AUTOINCREMENT` | |
| `OrgID` | `int64` | `org_id BIGINT NOT NULL` | |
| `ServiceAccountID` | `int64` | `service_account_id BIGINT NOT NULL` | |
| `PolicyUID` | `string` | `policy_uid NVARCHAR(40) NULL` | the matched policy or, on failure, the closest policy (most conditions passed) |
| `Outcome` | `Outcome` | `outcome NVARCHAR(32) NOT NULL` | `success` · `no_match` · `ambiguous` · `rate_limited` · `internal_error` |
| `Reason` | `string` | `reason TEXT NOT NULL` | human-readable, e.g. `repository: expected "a", got "b"`; ≤ 4 KiB |
| `Claims` | `map[string]any` | `claims TEXT NOT NULL` (JSON) | presented token claims, ≤ 16 KiB (R-12). **Never the raw token** (FR-029) |
| `Issuer` | `string` | `issuer NVARCHAR(512) NOT NULL` | copy of `iss` for filtering |
| `Subject` | `string` | `subject NVARCHAR(512) NOT NULL` | copy of `sub` |
| `TokenID` | `string` | `token_id NVARCHAR(40) NULL` | issued `jti` (success only) |
| `Role` | `string` | `role NVARCHAR(16) NULL` | granted role (success only) |
| `ExpiresAt` | `*time.Time` | `expires_at DATETIME NULL` | success only |
| `ClientAddr` | `string` | `client_addr NVARCHAR(64) NOT NULL` | caller IP, for audit |
| `Created` | `time.Time` | `created DATETIME NOT NULL` | |

**Indexes**: `IDX_workload_exchange_sa_created (org_id, service_account_id, created)` (list newest first and prune),
`IDX_workload_exchange_policy_outcome (policy_uid, outcome, created)` ("last used").

**Lifecycle**: append only. The pruner (every 10 min, under a server lock) keeps the newest
`cfg.WorkloadIdentity.HistoryMaxEntries` (default 500) per SA (FR-028). Between prune runs the count may exceed 500
(edge case). The list API caps at 500.

**Write rules**: a row is written only when the exchange has reached at least one known SA's enabled policy with the
token's issuer and the token verified (R-12). Verification failures and unknown issuers write **no** row. They are
logged and counted in metrics only.

## 4. OrgSetting (kv_store, namespace `workload-identity`, key `org-settings`)

```json
{ "enabled": true }
```

- Missing key means **enabled** (the instance-level `[workload_identity] enabled` and the toggle are the master gates).
  The org switch is an opt-out (FR-032: "Org admins MUST be able to turn Workload Identity off").
- Turning it off removes every policy and token of that org from the snapshot within the refresh interval (FR-025,
  US8-3). Existing `glsa_` tokens are unaffected.

## 5. WorkloadToken (not persisted)

Its structure is defined in [contracts/workload-token.md](./contracts/workload-token.md). Go type
`WorkloadTokenClaims` embeds `jwt.Claims` and adds `OrgID`, `Namespace`, `ServiceAccountID`, `Role`, `PolicyUID`,
`Attribution map[string]string`.

## 6. IssuerKeyCache (in-memory, per process)

| Field | Type | Notes |
|---|---|---|
| key | normalised issuer URL | shared across orgs; public data only |
| `Discovery` | `{issuer, jwks_uri}` | other discovery fields are ignored |
| `Keys` | `jose.JSONWebKeySet` | filtered to `use ∈ {"", "sig"}` and asymmetric |
| `FetchedAt` | `time.Time` | TTL `jwks_cache_ttl` (default 15m) |
| `LastForcedRefresh` | `time.Time` | floor 30s per issuer for unknown-`kid` refresh (FR-020) |
| `LastError` | `*FetchError` | classified error (R-05). A previous good key set is kept until TTL × 2 (stale-while-error) |

There is no eviction other than the TTL, and the size is bounded by the number of distinct issuers on enabled policies.
Entries for issuers no longer in the snapshot are dropped at refresh.

## 7. Snapshot (in-memory, per process)

```text
Snapshot {
  LoadedAt          time.Time
  PoliciesByIssuer  map[normIssuer][]*PolicyEntry          // candidate selection (FR-014)
  PoliciesByKey     map[(orgID, saID, policyUID)]*PolicyEntry  // token check (FR-025)
  SAByUID           map[(orgID, saUID)]*SAEntry
}
PolicyEntry { TrustPolicy; SA *SAEntry }
SAEntry     { ID, UID, OrgID, Login, Name, Role org.RoleType }   // only enabled SAs in enabled orgs
```

**State transitions affecting the snapshot**

```text
Policy:   created(enabled) ──disable──▶ disabled ──enable──▶ enabled
              │                            │
              └──────────delete────────────┴──▶ (gone)      // gone/disabled ⇒ absent from snapshot
SA:       active ──disable/delete──▶ absent from snapshot (all its policies too)
SA role:  role change ──▶ SAEntry.Role updated ⇒ effective role = min(token.role, SAEntry.Role)
Org:      switch on ──off──▶ all PolicyEntries/SAEntries of org dropped
Token:    issued ──(exp reached) or (policy/SA/org absent from snapshot)──▶ rejected
```

## 8. Relationships

```text
Org 1───* ServiceAccount(user) 1───0..20 TrustPolicy 1───* Condition (embedded)
ServiceAccount 1───* ExchangeRecord *───0..1 TrustPolicy (by uid, soft reference)
TrustPolicy *───1 IssuerKeyCache entry (by issuer; unless JWKS pasted)
WorkloadToken ──references──▶ (OrgID, ServiceAccountID, PolicyUID)
Org 1───0..1 OrgSetting
```
