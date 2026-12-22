# Data Model: Support Center

**Feature**: `001-support-center` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Storage is the existing Grafana SQL database (SQLite, MySQL, PostgreSQL) through migrations in `pkg/services/sqlstore/migrations/` (new file `support_center_mig.go`), plus the existing KV store namespace `supportbundle` for archive bytes (R-02). All times are stored as Unix seconds (`BIGINT`) to match the existing `Bundle.CreatedAt/ExpiresAt`. `org_id = 0` means instance-level.

---

## 1. Support bundle

Go type: `supportbundles.Bundle` (extended). Table: `support_bundle` (metadata). Archive bytes: KV `supportbundle/<uid>` (unchanged JSON shape with `tarBytes`).

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK autoincrement | |
| `uid` | VARCHAR(40) NOT NULL | UUID v4, unique index; same value as the KV key |
| `org_id` | BIGINT NOT NULL | `0` for instance scope |
| `scope` | VARCHAR(16) NOT NULL | `org` \| `instance` |
| `state` | VARCHAR(16) NOT NULL | `pending` \| `complete` \| `error` \| `timeout` (existing states) |
| `creator_login` | VARCHAR(190) NOT NULL | existing `Creator` field |
| `creator_user_id` | BIGINT NOT NULL | `0` for legacy / unknown |
| `collectors` | TEXT NOT NULL | JSON array of collector UIDs as requested + always-included |
| `connectivity` | TEXT NULL | JSON: selected data source UIDs + endpoint URLs (redacted user-info) |
| `recipe_run_uid` | VARCHAR(40) NULL | set when created by a recipe `bundle` step |
| `created` | BIGINT NOT NULL | |
| `expires` | BIGINT NOT NULL | `created + 72h` |
| `size_bytes` | BIGINT NOT NULL DEFAULT 0 | archive size after compression/encryption |
| `encrypted` | BOOL NOT NULL DEFAULT false | true when `public_keys` set at build time |
| `files` | TEXT NULL | JSON manifest `[{path,size,contentType}]`; null when encrypted |
| `errors` | TEXT NULL | JSON `[{collector, message}]` (messages redacted) |
| `replica` | VARCHAR(190) NOT NULL DEFAULT '' | instance name of the replica that built it |

Indexes: `UQE_support_bundle_uid (uid)`, `IDX_support_bundle_org_id_created (org_id, created)`, `IDX_support_bundle_expires (expires)`.

Validation and rules:
- `scope = instance` ⇔ `org_id = 0` (enforced in service code and a unit test).
- `scope = org` ⇒ every collector in `collectors` has `Scope = org` or is always-included (FR-006).
- Legacy KV bundles without a row are backfilled as `scope=instance, org_id=0, creator_user_id=0, collectors=[]` (FR-012).
- Access check (FR-005): instance bundles need instance authorisation; org bundles need `org_id == requester.OrgID` plus the action in that org. Failing either → treated as not found.

State transitions:

```text
pending ──build ok──▶ complete
pending ──collector panic / archive error──▶ error
pending ──20 min build timeout──▶ timeout
complete|error|timeout ──expires passed AND no active share link──▶ (deleted: row + KV entry + link rows)
any non-pending ──user delete──▶ (deleted; active links stop working immediately)
```

## 2. Collector

Go type: `supportbundles.Collector` (in-memory registry, not persisted).

| Field | Type | Notes |
|---|---|---|
| `UID` | string | unique in registry |
| `DisplayName`, `Description` | string | user-facing |
| `Scope` | `CollectorScope` | **new**: `org` \| `instance`; required |
| `IncludedByDefault` | bool | existing "always included" flag |
| `Default` | bool | preselected |
| `Fn` | `func(ctx, CollectRequest) (*SupportItem, error)` | **signature change** (R-05) |
| `EnabledFn` | `func() bool` | existing |

Classification (FR-008):

| UID | Scope | Always included | Default |
|---|---|---|---|
| `basic` | instance | yes | yes |
| `server-logs` (new) | instance | yes | yes |
| `settings` | instance | no | yes |
| `db` | instance | no | yes |
| `usage-stats` | instance | no | yes |
| `users` | instance | no | no |
| `auth-ldap` | instance | no | no |
| `oauth-*` | instance | no | no |
| `plugins` | org | no | yes |
| `folder-stats` | org | no | yes |
| `connectivity` (new) | org | no | yes |

`basic` and `server-logs` run in org bundles too but produce org-safe output (FR-033, FR-034).

`CollectRequest`: `{ BundleUID string; Scope CollectorScope; OrgID int64; Requester identity.Requester; Connectivity *ConnectivityOptions }`.

## 3. Connectivity result (inside the archive, not persisted in SQL)

File `connectivity/summary.json`: array of:

| Field | Type | Notes |
|---|---|---|
| `kind` | `datasource` \| `endpoint` | |
| `target` | string | data source name + UID, or redacted URL |
| `datasourceType` | string | data sources only |
| `result` | `pass` \| `fail` \| `blocked` \| `timeout` \| `not_checked` \| `not_run` | |
| `reason` | string | required unless `pass` |
| `statusCode` | int | HTTP status of last response, or plugin health status text |
| `dns` | `{ok bool, error string}` | |
| `resolvedIP` | string | first address used |
| `latencyMs` | int | |
| `tlsExpiry` | RFC 3339 string \| null | leaf certificate `NotAfter` |
| `requestLog` | string | path of the `.har` file in the bundle |
| `trafficCaptured` | bool | false for external plugins |

Request logs: `connectivity/datasources/<ds-uid>.har` (one per data source) and `connectivity/endpoints.har`. HAR entries include `_tls` (custom HAR field: certificate chain subject/issuer/notBefore/notAfter/SANs), `_truncated` (bool) and `_blocked` (reason) extensions; bodies limited to 64 KB.

Validation: endpoint list ≤ `connectivity_max_endpoints`; each URL ≤ 2,048 chars, scheme `http`/`https`, non-empty host; data source UIDs must belong to the bundle org.

## 4. Share link

Table: `support_bundle_share_link`.

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK autoincrement | |
| `uid` | VARCHAR(40) NOT NULL | unique; used in revoke URLs |
| `bundle_uid` | VARCHAR(40) NOT NULL | → `support_bundle.uid` |
| `org_id` | BIGINT NOT NULL | copy of bundle org for org deletion and listing |
| `token_hash` | CHAR(64) NOT NULL | hex SHA-256 of token; unique index |
| `token_reveal_encrypted` | BLOB NULL | recipe-created links only; wiped after first reveal (R-11) |
| `label` | VARCHAR(100) NOT NULL DEFAULT '' | plain text |
| `created_by_user_id` | BIGINT NOT NULL | 0 for recipe-created links → uses run's applier |
| `created_by_login` | VARCHAR(190) NOT NULL | |
| `recipe_run_uid` | VARCHAR(40) NULL | |
| `created` | BIGINT NOT NULL | |
| `expires` | BIGINT NOT NULL | `created + share_link_ttl`; never extended |
| `revoked` | BIGINT NULL | |
| `download_count` | BIGINT NOT NULL DEFAULT 0 | |
| `last_download` | BIGINT NULL | |

Indexes: `UQE_..._uid`, `UQE_..._token_hash`, `IDX_..._bundle_uid`, `IDX_..._org_id`, `IDX_..._expires`.

Rules:
- Active ⇔ `revoked IS NULL AND expires > now` and bundle exists.
- ≤ 3 active per bundle (checked in the insert transaction, FR-029).
- Creation only for `complete`, non-encrypted bundles the caller can access, with `support.bundles:share`, when `share_links_enabled` and toggle on.
- Label: trimmed, ≤ 100 runes, control characters rejected.

State transitions:

```text
active ──revoke──▶ revoked (terminal)
active ──now ≥ expires──▶ expired (terminal, computed)
active ──bundle deleted──▶ (row deleted)
```

## 5. Trusted publisher

Go type `recipes.Publisher`. Built-in and configured publishers are in memory; org publishers in table `support_recipe_publisher`.

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK autoincrement | |
| `uid` | VARCHAR(40) NOT NULL | unique |
| `org_id` | BIGINT NOT NULL | always > 0 for stored rows |
| `key_id` | CHAR(16) NOT NULL | first 16 hex of SHA-256(public key), computed |
| `display_name` | VARCHAR(100) NOT NULL | |
| `public_key` | VARCHAR(64) NOT NULL | base64 standard encoding of 32-byte Ed25519 key |
| `created_by_user_id` | BIGINT NOT NULL | |
| `created_by_login` | VARCHAR(190) NOT NULL | |
| `created` | BIGINT NOT NULL | |

Indexes: `UQE_support_recipe_publisher_org_id_key_id (org_id, key_id)`, `UQE_..._uid`.

In-memory fields: `Origin` = `builtin` \| `configured` \| `org`; `ReadOnly` = origin ≠ `org`.

Validation: key decodes to exactly 32 bytes; key ID not in the built-in/configured set and not already in the org; display name 1–100 chars, not imitating built-in/configured names (R-14).

Trust set for verification in org `O`: built-in ∪ configured ∪ publishers where `org_id = O`. In instance context: built-in ∪ configured.

## 6. Diagnostic recipe (document, not persisted as its own entity)

Schema and canonicalisation: see [contracts/recipe-format.md](./contracts/recipe-format.md). Parsed Go type `recipes.Recipe { ID, Title, KeyID, ExpiresAt, Steps []Step }`, `Step` is a tagged union of `LogLevelStep{Logger, Level, DurationMinutes}`, `EndpointStep{URL}`, `CollectorStep{Collector}`, `BundleStep{AfterMinutes, Collectors, Share}`.

Validation highlights: `id` 1–100 chars `[A-Za-z0-9._-]`; at most one `bundle` step; `endpoint`/`collector` steps require a `bundle` step; `durationMinutes` 1–1,440; `afterMinutes` 0–1,440; `level` in `debug|info|warn|error` (+ `trace` only in instance context); logger name known; collectors exist and fit the context scope; endpoints obey connectivity validation; max 50 steps.

## 7. Recipe run

Table: `support_recipe_run`.

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK autoincrement | |
| `uid` | VARCHAR(40) NOT NULL | unique |
| `org_id` | BIGINT NOT NULL | 0 = instance context |
| `scope` | VARCHAR(16) NOT NULL | `org` \| `instance` |
| `recipe_id` | VARCHAR(100) NOT NULL | |
| `recipe_title` | VARCHAR(200) NOT NULL | |
| `recipe_canonical` | TEXT NOT NULL | JCS bytes of `recipe` that were verified |
| `signature` | VARCHAR(128) NOT NULL | |
| `publisher_key_id` | CHAR(16) NOT NULL | |
| `publisher_name` | VARCHAR(100) NOT NULL | snapshot at apply time |
| `publisher_origin` | VARCHAR(16) NOT NULL | `builtin` \| `configured` \| `org` |
| `applied_by_user_id` | BIGINT NOT NULL | |
| `applied_by_login` | VARCHAR(190) NOT NULL | |
| `applied` | BIGINT NOT NULL | |
| `state` | VARCHAR(16) NOT NULL | `active` \| `completed` \| `stopped` \| `failed` |
| `bundle_due` | BIGINT NULL | null when no bundle step |
| `bundle_uid` | VARCHAR(40) NULL | produced bundle |
| `share_link_uid` | VARCHAR(40) NULL | produced link |
| `ended` | BIGINT NULL | |
| `failure` | TEXT NULL | redacted reason |

Indexes: `UQE_..._uid`, `IDX_..._org_id_recipe_id_state (org_id, recipe_id, state)`, `IDX_..._state_bundle_due (state, bundle_due)`.

Rules: no second `active` run with the same `(org_id, recipe_id)` (FR-041, checked in the apply transaction). Applying in org context requires `support.bundles:create` in that org; instance context requires instance authorisation (FR-038).

State transitions:

```text
active ──all overrides expired AND (no bundle step OR bundle done)──▶ completed
active ──Stop now──▶ stopped (overrides stopped, pending bundle cancelled)
active ──bundle step error──▶ failed (overrides keep running until expiry)
active ──org deleted──▶ (row deleted)
```

## 8. Log-level override

Table: `support_log_override`.

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK autoincrement | |
| `run_uid` | VARCHAR(40) NOT NULL | → `support_recipe_run.uid` |
| `org_id` | BIGINT NOT NULL | org of the run (for org deletion) |
| `logger` | VARCHAR(190) NOT NULL | same names as `[log] filters` |
| `level` | VARCHAR(16) NOT NULL | `trace` \| `debug` \| `info` \| `warn` \| `error` |
| `created` | BIGINT NOT NULL | |
| `valid_until` | BIGINT NOT NULL | `created + durationMinutes*60` |
| `stopped` | BIGINT NULL | |

Indexes: `IDX_support_log_override_valid_until (valid_until)`, `IDX_support_log_override_run_uid (run_uid)`.

Rules:
- Active ⇔ `stopped IS NULL AND valid_until > now`.
- At most `max_active_log_overrides` active rows instance-wide (FR-040), checked at apply.
- Effective level per logger on each replica = most verbose of active overrides, else configured filter, else default level.
- "Previous level" is not stored: each replica restores its own configured level (`[log] filters` / `[log] level`), which also holds after a restart (R-10).

## Relationships

```text
support_recipe_run 1 ── * support_log_override
support_recipe_run 1 ── 0..1 support_bundle (bundle_uid / recipe_run_uid)
support_bundle     1 ── * support_bundle_share_link (≤ 3 active)
support_bundle     1 ── 1 KV supportbundle/<uid> (archive bytes)
org                1 ── * support_bundle / share_link / publisher / recipe_run / log_override (deleted with org)
publisher (built-in | configured | org) 1 ── * support_recipe_run (by key_id snapshot, no FK)
```
