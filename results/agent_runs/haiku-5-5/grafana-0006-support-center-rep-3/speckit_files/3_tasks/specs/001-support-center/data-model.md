# Data Model: Support Center

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from the spec's Key Entities section. Two storage kinds are used (research R-01): the existing KV store for bundles, and new SQL tables for state that needs uniqueness, limits or cross-replica coordination. All SQL tables are created by one migration in `pkg/services/sqlstore/migrations/support_center_mig.go`. Column types use the sqlstore migrator helpers, and every table has an `id` primary key.

## 1. Support bundle (KV store, namespace `supportbundle`)

Existing JSON value keyed by `uid`. Only the new fields are added.

| Field | Type | Notes |
|---|---|---|
| `uid` | string | Existing. Also the download identifier. |
| `state` | string | `pending`, `complete`, `error`, `timeout` (existing). Partial results are never shared (spec edge case). |
| `creator` | string | Login of the creating user (existing). |
| `createdAt`, `expiresAt` | int64 unix | Existing. `expiresAt` is the 72-hour default. Cleanup keeps a bundle past it while it has an unexpired, unrevoked share link (FR-023). |
| `tarBytes` | bytes | Existing. Removed from list responses. |
| `organizationId` | int64 | **New.** `0` = instance-wide. Missing in stored JSON reads as `0` (FR-040). |
| `scope` | string | **New.** `organization` or `instance`. Derived from `organizationId` when absent. |
| `collectors` | []string | **New.** Requested collector UIDs (spec Key Entities). |
| `recipeRunId` | int64 | **New, optional.** Set when a recipe `bundle` step created it. |
| `encrypted` | bool | **New.** True when `public_keys` is set at creation. Disables viewer and share (FR-016). |
| `size` | int64 | **New.** Archive byte length, shown in the org list (FR-006). |
| `replica` | string | **New.** Replica that produced the log excerpt (FR-013). |

**Validation**: `scope = organization` requires `organizationId > 0`. `scope = instance` requires `organizationId = 0`. Encrypted bundles have no share links.

**State transitions**: `pending → complete | error | timeout`. A bundle in `pending` cannot be deleted (existing rule). `error` and `timeout` bundles cannot be shared.

**Known limit**: `List()` reads every KV value and filters by `organizationId` in memory. Acceptable because retention is 72 hours (research R-01).

## 2. Collector (in-code registry, `supportbundles.Collector`)

| Field | Type | Notes |
|---|---|---|
| `UID` | string | Existing. |
| `DisplayName`, `Description` | string | Existing. |
| `IncludedByDefault` | bool | Existing. Always-included collectors are `basic` and `server-logs` (FR-004). |
| `Default` | bool | Existing. |
| `Scope` | enum `organization` \| `instance` | **New** (FR-003). |
| `AlwaysIncluded` | bool | **New**, same meaning as `IncludedByDefault` for the new contract. Used for `basic` and `server-logs`. |
| `Fn`, `EnabledFn` | func | Existing. |

**Classification** (spec Assumptions, PRD §7.3): instance-scoped: `basic`, `server-logs`, `settings`, `db`, `usage-stats`, `users`, LDAP and OAuth collectors. Organization-scoped: `plugins`, `folder-stats`, `connectivity`. LDAP, OAuth and `users` are not on by default.

**New collectors**: `server-logs` (always included, instance and organization), `connectivity` (organization scope, opt-in by default off unless a recipe or the admin selects it).

## 3. Share link (SQL: `support_bundle_share_link`)

| Column | Type | Constraints |
|---|---|---|
| `id` | bigint PK | |
| `bundle_uid` | varchar(64) | Indexed. The bundle it grants access to. |
| `org_id` | bigint | Copy of the bundle's org, for org-scoped listing and checks. |
| `token_hash` | varchar(64) | **Unique.** Hex SHA-256 of the 32-byte token (FR-017). |
| `label` | varchar(120) | Optional (FR-019). |
| `created_by` | varchar(190) | Login. |
| `created_at` | bigint | Unix seconds. |
| `expires_at` | bigint | `created_at + share_link_ttl` (FR-022). Not extended by downloads. |
| `revoked_at` | bigint, nullable | Set on revoke (FR-021). |
| `download_count` | bigint | Default 0 (FR-020). |
| `last_downloaded_at` | bigint, nullable | (FR-020). |

**Constraints**: at most 3 rows with `revoked_at IS NULL AND expires_at > now` per `bundle_uid`, enforced by a conditional insert (research R-11). Deleting a bundle deletes or revokes all its rows (FR-021).

**Access rule** (every request): row found by hash AND `revoked_at IS NULL` AND `expires_at > now` AND bundle exists in KV AND bundle `state = complete` AND not `encrypted`. Any failure returns the same not-found body.

## 4. Recipe publisher (SQL: `support_recipe_publisher`, plus in-code and config sources)

| Column | Type | Constraints |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | `0` is not used for this table; org publishers only. Instance and built-in publishers are not stored here. |
| `identifier` | varchar(16) | First 16 hex chars of SHA-256(public key) (FR-027). **Unique with `org_id`.** |
| `display_name` | varchar(120) | Shown in "Verified · <name>". |
| `public_key` | varchar(64) | Base64 of the 32-byte Ed25519 public key. |
| `created_by` | varchar(190) | |
| `created_at` | bigint | |

**Other sources** (not stored in SQL): built-in Grafana Labs Support (in code, research R-08; currently empty because the key is not supplied), instance publishers from `[support_bundles] recipe_publisher_keys`. Both are usable in every org. Org publishers are usable only in their own org.

**Display**: an instance or built-in publisher's `display_name` comes from config or code; the identifier is always computed from the key, never trusted from input.

## 5. Recipe (document, not stored as a table)

A signed document pasted by an administrator. The full wire format is in [contracts/recipe-format.md](./contracts/recipe-format.md). It is parsed and validated, then its accepted fields are copied into the recipe run. The raw document is kept on the run for audit, without any secret (recipes carry no secrets).

## 6. Recipe run (SQL: `support_recipe_run`)

| Column | Type | Constraints |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | `0` for instance-wide runs. |
| `recipe_id` | varchar(120) | From the recipe. **Unique with `org_id`** (FR-034). |
| `title` | varchar(200) | |
| `publisher_identifier` | varchar(16) | |
| `publisher_source` | varchar(16) | `builtin`, `instance`, `organization` (for usage stats). |
| `applied_by` | varchar(190) | Login. |
| `applied_at` | bigint | |
| `expires_at` | bigint | From the recipe. |
| `state` | varchar(16) | `active`, `stopped`, `completed`, `failed`. |
| `steps` | text (JSON) | Validated steps and their per-step state (`pending`, `applied`, `failed`, `cancelled`). Logger names and levels are stored here. |
| `bundle_due_at` | bigint, nullable | From the `bundle` step: `applied_at + afterMinutes`. |
| `bundle_state` | varchar(16), nullable | `scheduled`, `running`, `done`, `cancelled`. |
| `bundle_uid` | varchar(64), nullable | Bundle the run created. |
| `share_link_id` | bigint, nullable | Link shown on the status card (FR-031). |
| `stopped_at` | bigint, nullable | Set by Stop now. Stop is idempotent (FR-033). |

**Transitions**: `active → stopped` (Stop now, or every `log_level` step has ended and no bundle step is scheduled) `→` restores all overrides. `active → completed` when the bundle step is done and no override is active. `failed` is set when a step cannot be applied on any replica, with the failure shown on the card (spec edge case).

**Claim rule**: the reconciler moves `bundle_state` from `scheduled` to `running` with a conditional update, so one replica creates the bundle (research R-07).

## 7. Log-level override (SQL: `support_log_level_override`)

| Column | Type | Constraints |
|---|---|---|
| `id` | bigint PK | |
| `logger_name` | varchar(120) | Must be a known name from `[log] filters` or the known list (FR-028). |
| `level` | varchar(16) | `debug`, `info`, `warn`, `error`. |
| `run_id` | bigint | Recipe run that set it (nullable for manual use). |
| `created_at` | bigint | Replicas apply only overrides created after their own start (research R-06). |
| `ends_at` | bigint | `created_at + duration`, duration at most 1,440 minutes (FR-028). |
| `ended_at` | bigint, nullable | Set when reverted. Stop and expiry both set it, so both are idempotent. |

**Index**: `(ended_at, ends_at)` for the reconciler scan.

**Per-replica state** (in memory, not stored): the level each replica had before applying an override, so reversion restores it exactly.

## Relationships

- A **bundle** has zero or more **share links**. At most 3 active.
- A **recipe run** has at most one **bundle** through `bundle_uid`, and zero or more **log-level overrides** through `run_id`.
- A **publisher** (org) is referenced by identifier from **recipe runs**. A recipe run keeps its recorded publisher even if the publisher is later removed (US6 scenario 4).
- Deleting a bundle revokes its **share links** (FR-021). Deleting a run stops it and cancels a scheduled bundle step (spec edge case).
- Deleting an organization removes its bundles, links, publishers and runs through the normal cleanup (spec edge case).

## Migration notes

- New tables only. No existing table is altered, so rollback is "stop writing and ignore the tables".
- KV values without `organizationId` remain valid (FR-040).
- Indexes: `token_hash` unique; `(org_id, recipe_id)` unique; `(org_id, identifier)` unique; `(bundle_uid)` on links; `(ended_at, ends_at)` on overrides.
- Each table is tested on SQLite, MySQL and PostgreSQL through `TestIntegration*` (AGENTS.md).
