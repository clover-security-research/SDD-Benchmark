# Data Model: Workload Identity for Service Accounts

**Feature**: `001-workload-identity-federation` | **Date**: 2026-12-12

Persistent entities are stored in the Grafana SQL database through `sqlstore`/`migrator` (SQLite, MySQL, PostgreSQL). In-memory entities are per replica. Column types use migrator types (`DB_BigInt`, `DB_NVarchar`, `DB_Text`, `DB_MediumText`, `DB_Bool`, `DB_DateTime`).

## Entity overview

```text
org 1───* service account (user, is_service_account=1) 1───0..20 TrustPolicy
                                                    1───0..N  ExchangeRecord *───0..1 TrustPolicy
org 1───0..1 OrgSetting
TrustPolicy *───1 IssuerKeyCacheEntry (in memory, keyed by normalized issuer)
WorkloadToken (not stored) ──references── TrustPolicy, service account, org
RevocationSnapshot (in memory) ──derived from── TrustPolicy, OrgSetting
```

---

## TrustPolicy — table `workload_identity_policy`

| Field | Column / type | Rules |
|-------|---------------|-------|
| ID | `id` BigInt PK autoincr | internal |
| UID | `uid` NVarchar(40) | generated short UID; unique per org; used in URLs and in the workload token `pid` claim |
| OrgID | `org_id` BigInt | = SA's org |
| ServiceAccountID | `service_account_id` BigInt | must reference an existing SA in `org_id` |
| Name | `name` NVarchar(190) | 1–190 chars, trimmed; unique per (`org_id`,`service_account_id`) |
| Enabled | `enabled` Bool | default true |
| IssuerKind | `issuer_kind` NVarchar(32) | enum `github_actions`, `gitlab_com`, `gitlab_self_managed`, `kubernetes`, `generic_oidc` |
| IssuerURL | `issuer` NVarchar(255) | normalized (research R-17); HTTPS unless host permitted by `allow_insecure_hosts`; fixed to preset for `github_actions` (`https://token.actions.githubusercontent.com`) and `gitlab_com` (`https://gitlab.com`) |
| KeySet | `key_set` MediumText NULL | `kubernetes` only; JWKS JSON with ≥1 public asymmetric key, no private material, ≤ 64 KB; when set, issuer URL is still required (matched against `iss`) but never fetched |
| Audience | `audience` NVarchar(255) | non-empty; default = `[server] root_url` |
| Conditions | `conditions` Text (JSON array of Condition) | 0–20 items; FR-007 scoping rule for `github_actions`/`gitlab_com`; empty allowed for others (warning) |
| RoleMapping | `role_mapping` Text NULL | optional JMESPath; must compile; ≤ 2 KB |
| MaxLifetimeSeconds | `max_lifetime_seconds` BigInt | default 3600; 60 ≤ v ≤ `max_token_lifetime` |
| CreatedBy | `created_by` BigInt | user ID |
| UpdatedBy | `updated_by` BigInt | user ID |
| Created / Updated | `created`, `updated` DateTime | `updated` used as tie-breaker (FR-020) |

**Indexes**: unique (`org_id`,`uid`); unique (`org_id`,`service_account_id`,`name`); (`issuer`,`enabled`) for candidate lookup and snapshot; (`service_account_id`).

**Validation rules** (in `policy/validate.go`): max 20 per SA (FR-004, checked in the same transaction as insert); issuer/kind consistency; FR-007 scoping; FR-010 HTTPS; FR-011 lifetime bounds; role mapping compiles (FR-012); `key_set` only for `kubernetes`.

**Save-time warnings (non-blocking)**: no conditions (FR-007/US5 #3); role literal above SA role (FR-017); `generic_oidc` issuer equal to a known shared issuer or a GitHub Enterprise Server-looking issuer without scoping condition (spec Open question 1).

**State transitions**: `enabled ⇄ disabled` (PATCH); `→ deleted` (DELETE, or cascade when SA or org is deleted). Disable/delete takes effect for new exchanges immediately and for outstanding tokens within the snapshot interval (FR-030).

## Condition (embedded JSON)

| Field | Type | Rules |
|-------|------|-------|
| `claim` | string | 1–128 chars, top-level claim name (no JMESPath) |
| `operator` | enum `equals` \| `glob` \| `in` | |
| `value` | string (`equals`, `glob`) or string[] (`in`, 1–100 items) | non-empty; each ≤ 512 chars |

Evaluation: see research R-17. Results per condition: `pass`, `fail` (expected vs actual), `claim_absent`, `type_mismatch`.

## ExchangeRecord — table `workload_identity_exchange`

| Field | Column / type | Rules |
|-------|---------------|-------|
| ID | `id` BigInt PK autoincr | |
| ExchangeID | `exchange_id` NVarchar(40) | public reference (`wix_` + 26-char ULID); unique |
| OrgID | `org_id` BigInt | |
| ServiceAccountID | `service_account_id` BigInt | |
| PolicyUID | `policy_uid` NVarchar(40) NULL | selected policy on success, or the single best candidate on failure |
| Outcome | `outcome` NVarchar(16) | `success` \| `failure` \| `rate_limited` |
| FailureCategory | `failure_category` NVarchar(48) NULL | enum, see below |
| Details | `details` MediumText | JSON: per candidate policy `{policyUid, policyName, checks:[{check, result, expected, actual}]}`, signature status, mapped role |
| TokenHeader | `token_header` Text | decoded JOSE header JSON (`alg`, `kid`, `typ`) |
| TokenClaims | `token_claims` MediumText | decoded claims JSON, ≤ 8 KB (values truncated with marker) |
| Issuer / Subject | `issuer`, `subject` NVarchar(255) | copied for filtering |
| IssuedTokenID | `issued_token_id` NVarchar(40) NULL | `jti` of workload token |
| IssuedRole | `issued_role` NVarchar(16) NULL | |
| IssuedExpires | `issued_expires` DateTime NULL | |
| Created | `created` DateTime | |

**Indexes**: unique (`exchange_id`); (`org_id`,`service_account_id`,`created`) for listing and pruning.

**Never stored**: raw identity token, workload token (FR-037).

**Retention**: newest `history_size` (default 500) per SA, pruned by background job (R-16); deleted with SA / org.

**Attribution rule**: a record is written per SA that is attributable — the named SA, or each distinct SA owning a candidate policy whose issuer matched (so an ambiguous match produces a record for each involved SA, each listing only that SA's policies).

### Failure category enum (FR-025)

`malformed_token`, `issuer_not_trusted`, `unknown_signing_key`, `signature_invalid`, `token_expired`, `token_not_yet_valid`, `issuer_keys_unavailable`, `audience_mismatch`, `no_matching_policy`, `ambiguous_match`, `invalid_role_mapping`, `mapped_role_exceeds_sa_role`, `service_account_disabled`, `org_disabled`, `invalid_request` (bad lifetime / grant type / token type), `rate_limited`.

## OrgSetting — table `workload_identity_org_setting`

| Field | Column / type | Rules |
|-------|---------------|-------|
| OrgID | `org_id` BigInt PK | |
| Enabled | `enabled` Bool | absent row ⇒ enabled |
| UpdatedBy | `updated_by` BigInt | |
| Updated | `updated` DateTime | |

Transitions: `enabled ⇄ disabled` by org admins (`orgs:write`). Deleted with the org.

## IssuerKeyCacheEntry (in memory)

| Field | Notes |
|-------|-------|
| Key | normalized issuer URL, or `policy:<uid>` for pasted key sets |
| Discovery | `issuer`, `jwks_uri`, `id_token_signing_alg_values_supported` |
| JWKS | parsed `jose.JSONWebKeySet` (public keys only) |
| FetchedAt / ExpiresAt | TTL `key_cache_ttl` |
| LastRefreshAttempt | enforces ≤ 1 refresh / 30 s |
| LastError | category for metrics/Check issuer |

## WorkloadToken (not stored)

See [contracts/workload-token.md](./contracts/workload-token.md). Key fields: `org_id`, `sa_uid`, `sa_id`, `role`, `pid` (policy UID), `jti`, `iat`, `nbf`, `exp`, `att` (attribution). Lifetime = min(requested, policy max, instance max).

## RevocationSnapshot (in memory)

| Field | Notes |
|-------|-------|
| Policies | map policy UID → {orgID, saID, enabled, issuerKind, issuer} |
| EnabledIssuers | set of normalized issuers with ≥1 enabled policy (pre-fetch gate, FR-019) |
| DisabledOrgs | set of org IDs |
| LoadedAt | refresh time; used for unknown-`pid` refresh trigger |
| SigningJWKS | copy of `signingkeys` JWKS for `glwi_` verification |

Token acceptance (in addition to signature/expiry): `pid ∈ Policies ∧ enabled ∧ org(pid)=token.org ∧ sa(pid)=token.sa ∧ token.org ∉ DisabledOrgs ∧ feature on`; then post-auth hook: SA exists, not disabled, effective role = min(token.role, SA role).
