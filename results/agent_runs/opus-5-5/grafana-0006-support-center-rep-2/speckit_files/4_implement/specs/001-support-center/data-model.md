# Data Model: Support Center

**Feature**: `001-support-center` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new SQL tables are created by one migration file, `pkg/services/sqlstore/migrations/supportcenter_mig.go`, which is registered in `migrations.go` and the migration-ID golden test. Columns use migrator types (`DB_BigInt`, `DB_NVarchar`, `DB_Text`, `DB_MediumText`, `DB_Bool`, `DB_DateTime`) so they work on SQLite, MySQL and PostgreSQL. Timestamps are UTC. In every table, `org_id = 0` means instance-wide.

Migration IDs:
- `create support_bundle table`
- `add unique index support_bundle.uid`, `add index support_bundle.org_id_created`
- `create support_bundle_share table`
- `add unique index support_bundle_share.token_hash`, `add unique index support_bundle_share.uid`, `add index support_bundle_share.bundle_uid`
- `create support_recipe_publisher table`, `add unique index support_recipe_publisher.org_id_key_id`
- `create support_recipe_run table`, `add unique index support_recipe_run.uid`, `add index support_recipe_run.org_id_state`
- `create support_log_override table`, `add index support_log_override.ended_at_ends_at`

---

## 1. Support bundle

**Storage**: Metadata goes in the SQL table `support_bundle`. The archive bytes go in `kv_store` (`org_id=0`, `namespace='supportbundle'`, `key=<uid>`), using the existing JSON document format `{uid,state,creator,createdAt,expiresAt,tarBytes}`, which is unchanged so the legacy download path keeps working.

| Field (column) | Type | Notes / validation |
|---|---|---|
| `id` | bigint PK autoincrement | |
| `uid` | nvarchar(40) unique | UUIDv4 (existing format) |
| `org_id` | bigint | `0` for instance-wide. Otherwise the creating org. Never taken from client input (FR-003). |
| `scope` | nvarchar(16) | `org` \| `instance`. Invariant: `scope='instance' ⇔ org_id=0`. |
| `state` | nvarchar(16) | `pending` \| `complete` \| `error` \| `timeout` (existing states) |
| `error_reason` | text null | Set when `state ∈ {error,timeout}` (edge case "archive cannot be produced") |
| `creator_login` | nvarchar(190) | existing `creator` |
| `creator_user_id` | bigint | 0 for legacy rows and for recipe bundles on instance scope without a user |
| `collectors` | text (JSON array of UIDs) | Requested plus always-included. In org scope, every UID must be `Scope=org` or always-included (FR-005). |
| `options` | text (JSON) | `{endpoints: string[] (≤ connectivity_max_endpoints, http/https, absolute), datasources: string[] (UIDs in org_id)}` |
| `size_bytes` | bigint | Archive length after encryption |
| `encrypted` | bool | `true` when `public_keys` was configured at build time (FR-024) |
| `built_by` | nvarchar(190) | Replica identity (instance name/hostname) |
| `recipe_run_uid` | nvarchar(40) null | Set when created by a recipe bundle step |
| `created_at` | datetime | |
| `expires_at` | datetime | `created_at + 72h` (existing `defaultBundleExpiration`) |

**Legacy import**: For each KV entry without a row, insert `scope='instance'`, `org_id=0`, `creator_login` = the KV `creator`, `collectors='[]'`, `encrypted` inferred as unknown/false, and `size_bytes = len(tarBytes)`. This is idempotent and runs once under serverlock with a KV marker (`supportbundle_meta/legacy_import_done`).

**State transitions**

```text
          create (row + KV doc, state=pending)
                 │
     ┌───────────┼──────────────────┐
     ▼           ▼                  ▼
  complete     error             timeout       (20 min bundleCreationTimeout)
     │           │                  │
     └─────── delete / cleanup ─────┘  → row, KV doc and share rows removed
```

- Shares can be created only when `state=complete` (edge case).
- A collector failure or panic does **not** fail the bundle. It writes `errors/<collector-uid>.txt` into the archive (edge case).
- Delete is refused while `pending`, as today.

**Retention**: `deletable = now ≥ expires_at AND NOT EXISTS(active share)`. Active share means `revoked_at IS NULL AND expires_at > now` (FR-030).

**Derived (API only)**: `shareCount` (active shares), `requestedCollectors`.

---

## 2. Collector (in-memory registry; not persisted)

| Field | Type | Notes |
|---|---|---|
| `UID` | string | unique in registry |
| `DisplayName`, `Description` | string | user-facing |
| `Scope` | `org` \| `instance` | Empty is treated as `instance` (safe default for unknown or enterprise collectors) |
| `IncludedByDefault` | bool | "Always included". Cannot be deselected. |
| `Default` | bool | Pre-selected in the picker |
| `Fn` | `func(ctx) (*SupportItem, error)` | legacy |
| `ScopedFn` | `func(ctx, CollectorParams) (*SupportItem, error)` | new. Takes precedence over `Fn`. |
| `EnabledFn` | `func() bool` | existing |

The `SupportItem` gains optional `Files []SupportFile` (multi-file output, used by connectivity). `Filename` and `FileBytes` still work for single-file collectors.

Classification (FR-004):

| UID | Scope | Always | Default |
|---|---|---|---|
| `basic` | instance | ✓ | ✓ |
| `server-log` (new) | instance | ✓ | ✓ |
| `settings` | instance | | ✓ |
| `db` | instance | | ✓ |
| `usage-stats` | instance | | ✓ |
| `users` | instance | | |
| `auth-ldap`, `oauth-*` | instance | | |
| `plugins` | org | | ✓ |
| `folder-stats` | org | | ✓ |
| `connectivity` (new) | org | | ✓ |

`CollectorParams`: `{BundleUID string, Scope CollectorScope, OrgID int64, Datasources []string, Endpoints []string, Requester identity.Requester}`.

---

## 3. Bundle archive contents (files)

| Path in archive (`/bundle/…`) | Producer | Viewer kind |
|---|---|---|
| `basic.json` | basic | json |
| `server-log.txt`, `server-log.json` | server-log | text / json |
| `settings.json`, `db.json`, `usage-stats.json`, `users.json`, `auth-*.json` | instance collectors (unchanged) | json |
| `plugins.json`, `folders.json` | org collectors (org-filtered in org scope) | json |
| `connectivity/summary.json` | connectivity | summary |
| `connectivity/datasources/<dsUID>.har` | connectivity | har |
| `connectivity/endpoints.har` | connectivity | har |
| `errors/<collector-uid>.txt` | any failed collector | text |
| `manifest.json` (new) | bundler | json (scope, orgId, collectors, builtBy, createdAt, file list) |

Every file passes through the redaction pipeline before compression (FR-020): settings rule (existing), HAR rule (FR-013), log rule (FR-019).

### Connectivity summary row (`connectivity/summary.json` → `rows[]`)

| Field | Type | Notes |
|---|---|---|
| `kind` | `datasource` \| `endpoint` | |
| `name` | string | Data source name or endpoint URL (credentials removed) |
| `uid` | string | Data source UID (data sources only) |
| `type` | string | Plugin ID (data sources only) |
| `result` | `pass` \| `fail` \| `blocked by policy` \| `not checked (time limit)` | |
| `statusCode` | int null | Final HTTP status |
| `dns` | `{host, ok, error?}` | |
| `resolvedIP` | string null | |
| `latencyMs` | int | |
| `tlsCertExpiry` | RFC3339 null | Leaf certificate `NotAfter` |
| `reason` | string null | Failure reason or health-check message |
| `redirects` | `{url, status}`[] | Endpoints only, ≤ 10 |
| `trafficFile` | string | Path to HAR |

### HAR entry (extends `harcapture`)

HAR 1.2 entries keep their existing format, with these additions:
- `response.content.text` is capped at 65,536 bytes, with `_truncated: true` and `size` holding the full length. Binary content is base64 with `encoding: "base64"`.
- `_tls: {version, cipher, chain: [{subject, issuer, notBefore, notAfter, sha256}]}`
- `_resolvedIP`, `timings.dns`, `timings.connect` and `timings.ssl` come from `httptrace`.
- **Redaction** (applied in `harcapture.Buffer.ToHAR` with a `Redactor`): header values for `Authorization`, `Proxy-Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key`, `Api-Key`, `X-Auth-Token`, `X-Amz-Security-Token`, `X-Amz-Date`-paired `Authorization` (SigV4), `X-Goog-*-Token`, `X-Grafana-Support-Share-Token`, any header containing `token|secret|password|key|auth|session|signature`, and the data source's `httpHeaderName*` secure headers. Also URL user-info, and query parameters matching `(?i)(token|key|secret|password|passwd|pwd|signature|sig|auth|credential|access_token|api_key|X-Amz-Credential|X-Amz-Signature)`. All of these become `*********`. Other fields are preserved.

---

## 4. Share link (`support_bundle_share`)

| Field | Type | Notes / validation |
|---|---|---|
| `id` | bigint PK | |
| `uid` | nvarchar(40) unique | Public identifier for the revoke API. Not a secret. |
| `bundle_uid` | nvarchar(40) indexed | FK (logical) → `support_bundle.uid` |
| `org_id` | bigint | Copied from the bundle. Used for org deletion and authz. |
| `token_hash` | nvarchar(64) unique | `hex(sha256(token))`. The token itself is never stored (FR-025). |
| `label` | nvarchar(190) | Optional, ≤ 190 chars, trimmed. Rendered as text only. |
| `created_by_user_id` | bigint | |
| `created_by_login` | nvarchar(190) | |
| `created_at` | datetime | |
| `expires_at` | datetime | `created_at + share_link_ttl` (default 168h). **Immutable** (FR-028). |
| `revoked_at` | datetime null | |
| `download_count` | bigint | Incremented per archive download through the link |
| `last_download_at` | datetime null | |

**Validation**: The bundle is `complete`, there are fewer than 3 active shares per bundle (transactional count), `share_links_enabled=true`, the toggle is on, and the caller has `support.bundles:share` on the bundle per R-03.

**State**

```text
 active ──revoke──▶ revoked
   │
   ├──now ≥ expires_at──▶ expired
   └──bundle deleted / org deleted──▶ (row removed)
 (share_links_enabled=false or toggle off ⇒ every link treated as invalid, rows untouched)
```

---

## 5. Trusted publisher

Three sources are merged into a **trust set per context**:

| Kind | Source | Trusted in |
|---|---|---|
| `builtin` | Compiled-in constant (`Grafana Labs Support`) | every org + instance |
| `instance` | `[support_bundles] recipe_publisher_keys` | every org + instance |
| `org` | `support_recipe_publisher` table | that org only |

Table `support_recipe_publisher`:

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | > 0 (org publishers only) |
| `key_id` | nvarchar(16) | `hex(sha256(rawKey))[:16]`. Unique per `(org_id, key_id)` (FR-041, US7-6). |
| `display_name` | nvarchar(100) | 1–100 chars, must not imitate the built-in name (FR-042) |
| `public_key` | text | base64 raw 32-byte Ed25519 key, normalised from SPKI if given |
| `created_by_user_id`, `created_by_login` | | |
| `created_at` | datetime | |

Validation: The key must parse as Ed25519. A `key_id` collision with a builtin or instance key in the same context is refused, so a key ID is unique within a context.

---

## 6. Diagnostic recipe (document; not persisted except inside a run)

See [contracts/recipe-format.md](./contracts/recipe-format.md) for the wire format.

| Field | Type | Validation |
|---|---|---|
| `id` | string | 1–128 chars `[A-Za-z0-9._:-]` |
| `title` | string | 1–200 chars |
| `publisher` | string | 16 hex chars key ID |
| `expires` | RFC3339 string | Must be > now (FR-033) |
| `steps` | array | 1–50 entries (edge case) |
| step `logLevel` | `{logger, level, durationMinutes}` | level ∈ debug/info/warn/error, more verbose than the configured level for that logger; `1 ≤ durationMinutes ≤ 1440` |
| step `endpoint` | `{url}` | http/https absolute URL. Counts toward `connectivity_max_endpoints`. |
| step `collector` | `{collector}` | Known UID. In org context, must be org-scoped or always-included (US6-8). |
| step `bundle` | `{afterMinutes, collectors[], share, shareLabel?}` | `0 ≤ afterMinutes ≤ 1440`. Collectors are checked as above. At most one bundle step. |

Document limits: ≤ 65,536 bytes raw input, numbers must be integers, and unknown fields or step types are refused **before** signature checking.

---

## 7. Recipe run (`support_recipe_run`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | nvarchar(40) unique | |
| `org_id` | bigint | 0 for instance context |
| `scope` | nvarchar(16) | `org` \| `instance` |
| `recipe_id`, `recipe_title` | nvarchar | From the document |
| `recipe_digest` | nvarchar(64) | `hex(sha256(JCS(recipe)))`, used to detect duplicate active runs |
| `recipe_body` | mediumtext | Canonical JSON (for audit and the status card) |
| `publisher_key_id`, `publisher_name`, `publisher_kind` | nvarchar | Snapshot at apply time. `kind ∈ builtin/instance/org`. |
| `applied_by_user_id`, `applied_by_login` | | |
| `applied_at` | datetime | |
| `state` | nvarchar(16) | `active` \| `completed` \| `stopped` |
| `steps` | text (JSON) | `[{index, type, description, state, endsAt?, endedReason?, bundleUID?, shareUID?, shareError?}]` |
| `pending_share_token` | text null | Share token from a recipe bundle step, encrypted with the Grafana secrets service (`secrets.Service.Encrypt`). Shown once to the applying user, then set to NULL. |
| `stopped_by_login` | nvarchar null | |
| `updated_at` | datetime | |

Step states: `logLevel`: `active → ended (expired|stopped|restart|org_deleted)`. `bundle`: `scheduled → running → done | failed | skipped (permissions) | cancelled`. `endpoint` and `collector`: `included` (applied to the bundle step).

Run state: `active` while any logging step is active or a bundle step is scheduled or running. It becomes `completed` when all steps have ended, and `stopped` on Stop now (FR-038). The invariant is that at most one `active` run exists per `(org_id, scope, recipe_digest)` (FR-039).

---

## 8. Logging override (`support_log_override`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `run_uid` | nvarchar(40) | → recipe run |
| `org_id` | bigint | 0 = all orgs (instance context) |
| `logger` | nvarchar(190) | Logger name as in `[log] filters` |
| `level` | nvarchar(16) | debug/info/warn/error |
| `created_at` | datetime | |
| `ends_at` | datetime | `created_at + durationMinutes` |
| `ended_at` | datetime null | Set on stop, expiry sweep, restart or org deletion |
| `ended_reason` | nvarchar(16) null | `expired` \| `stopped` \| `restart` \| `org_deleted` |

**Effective level** (per replica, recomputed every poll): for each `(logger, org_id)` the most verbose active level wins. An instance-wide override (`org_id=0`) applies to all records. An org override applies only to records whose `orgId` keyval equals `org_id`.

---

## Relationships

```text
org 1───* support_bundle 1───* support_bundle_share
org 1───* support_recipe_publisher
org 1───* support_recipe_run 1───* support_log_override
support_recipe_run 0..1───1 support_bundle (recipe_run_uid)
support_bundle 1───1 kv_store[supportbundle/<uid>] (archive)
```

Org deletion removes the rows of all five tables for that org (R-20).
