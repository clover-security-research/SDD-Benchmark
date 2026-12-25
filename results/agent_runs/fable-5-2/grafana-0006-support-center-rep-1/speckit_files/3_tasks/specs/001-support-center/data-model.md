# Phase 1 Data Model: Support Center

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Six tables are added by `pkg/services/sqlstore/migrations/support_center_mig.go`. Column types use the migrator's names. Times are Unix seconds, as in the existing bundle model. Three entities are not stored: collectors (registered in code), built-in and configured publishers (code and configuration), and the log buffer (memory).

## Relationships

```text
org 1 ──── * support_bundle (scope = org)            support_bundle (scope = instance) has org_id = 0
support_bundle 1 ──── 1 support_bundle_data
support_bundle 1 ──── * support_bundle_share_link     (deleted with the bundle)
org 1 ──── * support_publisher
support_recipe_run 1 ──── * support_log_level_override
support_recipe_run 0..1 ──── 0..1 support_bundle      (run.bundle_uid, bundle.recipe_run_uid)
```

## support_bundle

A point-in-time archive of diagnostic files (spec entity "Support bundle").

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | BigInt, PK, auto | no | |
| `uid` | NVarchar(40) | no | UUID; unique index |
| `scope` | NVarchar(16) | no | `org` or `instance`; set by the server from the route |
| `org_id` | BigInt | no | Owning org for `org`; `0` for `instance` |
| `state` | NVarchar(16) | no | `pending`, `complete`, `error`, `timeout` |
| `creator_user_id` | BigInt | no | `0` when created by the recipe runner without a resolvable user |
| `creator_login` | NVarchar(190) | no | Shown in lists, as today |
| `collectors` | Text | no | JSON array of requested collector UIDs after validation |
| `options` | Text | yes | JSON: selected data source UIDs, redacted endpoint URLs (for display only) |
| `files` | MediumText | yes | JSON manifest written on completion: `[{name, size, kind, collector}]`, plus `omitted` |
| `size_bytes` | BigInt | no | Archive size; `0` until complete |
| `encrypted` | Bool | no | True when operator public keys were configured at build |
| `built_by` | NVarchar(190) | yes | Replica name that built it (FR-046) |
| `recipe_run_uid` | NVarchar(40) | yes | Set when created by a recipe |
| `error_reason` | NVarchar(255) | yes | Short, fixed vocabulary |
| `created_at` | BigInt | no | |
| `expires_at` | BigInt | no | `created_at` + 72 h; never changed |

Indexes: unique (`uid`); (`scope`, `org_id`, `created_at`); (`state`, `created_at`); (`expires_at`).

Validation:

- `scope = org` ⇒ `org_id > 0`; `scope = instance` ⇒ `org_id = 0`.
- Every UID in `collectors` is registered, enabled and allowed for the scope (FR-011); checked on insert and again at build.
- Raw additional endpoint URLs are not stored; only redacted forms go into `options`.
- Insert is refused when pending rows younger than the build timeout reach the per-org or instance limit (FR-014).

State transitions:

```text
(insert) → pending ──build ok──────────→ complete
                   ──collector/archive error──→ error
                   ──build timeout / pending older than timeout on read──→ timeout
complete | error | timeout ──delete by authorised user──→ (removed, with data and links)
any ──now ≥ expires_at and no active link──→ (removed by cleanup)
```

A `pending` bundle cannot be deleted, shared or viewed. A bundle past `expires_at` that still has an active link is served to link holders and to authorised users, and is removed when the last link ends (FR-030).

## support_bundle_data

Archive bytes, kept apart so that lists never read them.

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `bundle_uid` | NVarchar(40), PK | no | |
| `data` | LongBlob | no | `tar.gz`, or `tar.gz.age` when encrypted |

Written once when the bundle completes; deleted with the bundle in the same transaction.

## support_bundle_share_link

A revocable, time-limited capability to read one bundle (spec entity "Share link").

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | BigInt, PK, auto | no | |
| `uid` | NVarchar(40) | no | Public identifier used to revoke; unique index |
| `bundle_uid` | NVarchar(40) | no | Index |
| `token_hash` | NVarchar(64) | no | Hex SHA-256 of the token; unique index. The token itself is never stored |
| `label` | NVarchar(100) | no | Free text, may be empty |
| `created_by_user_id` | BigInt | no | |
| `created_by_login` | NVarchar(190) | no | |
| `created_at` | BigInt | no | |
| `expires_at` | BigInt | no | `created_at` + configured lifetime at creation; never updated |
| `revoked_at` | BigInt | yes | Set once |
| `download_count` | BigInt | no | Incremented atomically on archive download |
| `last_download_at` | BigInt | yes | |

A link is **active** when `revoked_at IS NULL AND expires_at > now`.

Validation: bundle is `complete`, not encrypted, and the creator is authorised for it; fewer than 3 active links on the bundle, counted in the insert transaction (FR-029); label at most 100 characters with no control characters.

State transitions: `active → revoked` (by an authorised user, through the bundle), `active → expired` (time), any `→ removed` (bundle deleted or cleaned up). There is no transition back to active and none that moves `expires_at`.

## support_publisher

A public key an org has chosen to trust (spec entity "Trusted publisher", origin "added by one org"). Built-in and configured publishers are not rows.

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | BigInt, PK, auto | no | |
| `uid` | NVarchar(40) | no | Unique index |
| `org_id` | BigInt | no | Always `> 0` |
| `key_id` | NVarchar(64) | no | Hex SHA-256 of the public key |
| `public_key` | NVarchar(64) | no | Base64 of the 32-byte Ed25519 key |
| `display_name` | NVarchar(64) | no | |
| `name_folded` | NVarchar(64) | no | Folded form used for the imitation check |
| `created_by_user_id` | BigInt | no | |
| `created_at` | BigInt | no | |

Indexes: unique (`org_id`, `key_id`); unique (`org_id`, `name_folded`); unique (`uid`).

Validation is listed in research R13. Every read includes `org_id` in the condition. The same `key_id` may appear under different orgs.

In memory, the resolved publisher is `{keyId, publicKey, displayName, origin}` with `origin ∈ builtin | instance | org`.

## support_recipe_run

One application of a recipe on one surface (spec entity "Recipe run").

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | BigInt, PK, auto | no | |
| `uid` | NVarchar(40) | no | Unique index |
| `scope` | NVarchar(16) | no | `org` or `instance`, from the route |
| `org_id` | BigInt | no | `0` for instance |
| `recipe_id` | NVarchar(64) | no | `id` from the payload |
| `active_key` | NVarchar(128) | yes | `recipe_id|scope|org_id` while active, NULL afterwards; unique index |
| `payload` | Text | no | The verified payload bytes as submitted |
| `recipe_expires_at` | BigInt | no | From the payload |
| `publisher_key_id` | NVarchar(64) | no | |
| `publisher_name` | NVarchar(64) | no | Display name at apply time |
| `publisher_origin` | NVarchar(16) | no | `builtin`, `instance`, `org` |
| `applied_by_user_id` | BigInt | no | |
| `applied_by_login` | NVarchar(190) | no | |
| `applied_at` | BigInt | no | |
| `state` | NVarchar(16) | no | `active`, `completed`, `stopped` |
| `stopped_at` | BigInt | yes | |
| `stopped_by_login` | NVarchar(190) | yes | |
| `bundle_state` | NVarchar(16) | no | `none`, `pending`, `running`, `done`, `skipped`, `cancelled`, `failed` |
| `bundle_due_at` | BigInt | yes | `applied_at` + delay |
| `bundle_uid` | NVarchar(40) | yes | Set when the step created a bundle |
| `bundle_reason` | NVarchar(255) | yes | Why skipped or failed |
| `share_state` | NVarchar(16) | no | `none`, `requested`, `available`, `revealed`, `unavailable` |

Indexes: unique (`uid`); unique (`active_key`); (`scope`, `org_id`, `applied_at`); (`bundle_state`, `bundle_due_at`).

State transitions:

```text
run.state:     active ──all log-level steps ended and bundle step terminal──→ completed
               active ──Stop now──→ stopped

bundle_state:  none                                   (recipe has no bundle step)
               pending ──due, claimed by one replica──→ running ──→ done | failed
               pending ──re-check fails at due time──→ skipped (reason)
               pending ──Stop now──→ cancelled

share_state:   requested ──bundle done, shareable──→ available ──Reveal link──→ revealed
               requested ──bundle encrypted / links disabled / step not done──→ unavailable
```

`active_key` is cleared in the same statement that moves `state` out of `active`.

## support_log_level_override

A temporary level for one logger (spec entity "Log-level override").

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | BigInt, PK, auto | no | |
| `run_uid` | NVarchar(40) | no | Index |
| `logger` | NVarchar(128) | no | Validated name |
| `level` | NVarchar(8) | no | `debug`, `info`, `warn`, `error` |
| `created_at` | BigInt | no | |
| `expires_at` | BigInt | no | `created_at` + duration, at most 1,440 minutes |
| `ended_at` | BigInt | yes | Set by Stop now |

Index: (`ended_at`, `expires_at`).

Effective level of a logger on a replica (research R14): among rows with `ended_at IS NULL`, `expires_at > now` and `created_at > replica start`, the most verbose level; with no such row, the configured level. Rows are deleted by the cleanup loop a day after they end.

## Collector (in code)

`supportbundles.Collector`, existing fields plus:

| Field | Type | Notes |
|-------|------|-------|
| `Scope` | `CollectorScope` | `"org"` or `"instance"`; empty is `instance` (FR-010) |
| `OrgFn` | `func(ctx, OrgCollectRequest) ([]SupportItem, error)` | Required for a collector to be usable in an org bundle |

`OrgCollectRequest`: `OrgID`, `BundleUID`, `Requester` (an identity limited to that org), `Options` (data source UIDs, endpoint URLs). `SupportItem` gains `Kind` (`text`, `log`, `json`, `connectivity-record`, `connectivity-summary`) used by the manifest and the viewer.

## Log buffer entry (in memory)

`{Time, Level, Logger, OrgID (0 = none), Line}`; ring of `log_excerpt_lines` entries; `Line` at most 8 KB.

## Legacy bundle (kv_store)

Unchanged JSON in namespace `supportbundle`. Read-only projection into the model above: `scope = instance`, `org_id = 0`, `encrypted` from current configuration, no `files`. Not shareable, not viewable.

## Requirement coverage

| Requirement | Where it is enforced in the model |
|-------------|-----------------------------------|
| FR-003, FR-004, FR-005 | `scope`, `org_id` set by server; org lookups by (`uid`, `org_id`) |
| FR-009 | Legacy projection is always `instance` |
| FR-014 | Pending-row count on insert |
| FR-026, FR-033 | `token_hash` only |
| FR-028 | `expires_at` immutable; `revoked_at` |
| FR-029 | Active-link count on insert |
| FR-030 | Cleanup condition on bundle expiry and active links |
| FR-031 | `label`, `created_at`, `expires_at`, `download_count`, `last_download_at` |
| FR-037, FR-038 | `support_publisher.org_id` in every key and lookup |
| FR-040 | Override rows with `expires_at`, `ended_at`; effective-level rule |
| FR-041 | `support_recipe_run` states; `active_key` uniqueness |
