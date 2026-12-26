# Data Model: Support Center

**Feature**: `001-support-center` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

`org_id = 0` means "instance" everywhere in this document. All times are stored as Unix seconds in UTC, as the existing bundle record does.

## Overview

```text
Org ──┬── Support bundle (kv_store, partitioned by org_id) ──< Share link (max 3 active)
      │            ▲
      │            │ produced by
      ├── Recipe run ──< Log-level override
      │        │ verified against
      └── Trusted publisher (org)      Trusted publisher (instance: built-in, settings) — not stored
```

## Support bundle

Stored in `kv_store`, namespace `supportbundle`, `org_id` = owning org, key = `uid`, value = JSON record. The archive is stored in namespace `supportbundle.data` under the same `org_id` and key (research R2).

| Field (JSON) | Type | Notes |
|--------------|------|-------|
| `uid` | string (UUID v4) | existing |
| `state` | `pending` \| `complete` \| `error` \| `timeout` | existing |
| `creator` | string | existing; login of the creator |
| `createdAt` | int64 | existing |
| `expiresAt` | int64 | existing; `createdAt` + 72 h. Not changed by share links |
| `tarBytes` | bytes | existing; present only in records written before the upgrade |
| `orgId` | int64 | new; `0` for instance-wide. Absent in old records → `0` |
| `scope` | `org` \| `instance` | new. Absent in old records → `instance` |
| `creatorId` | int64 | new; user id, used for audit lines |
| `collectors` | string[] | new; collectors requested (always-included ones are not listed) |
| `size` | int64 | new; archive size in bytes, set on completion |
| `encrypted` | bool | new; true when built with `public_keys` set |
| `builtBy` | string | new; name of the server that built it |
| `recipeRunUid` | string | new; empty unless created by a recipe run |

**Rules**

- `scope = org` ⇔ `orgId > 0`; `scope = instance` ⇔ `orgId = 0`. The record's `orgId` must equal the partition it is stored in; a mismatch is treated as not found.
- Scope and allowed collectors are decided by the server (FR-004, research R6).
- A caller obtains a bundle only through the access-checked lookup (FR-005, research R5).
- `pending` bundles cannot be deleted, viewed or shared. `error` and `timeout` bundles can be deleted, not viewed or shared.
- Encrypted bundles can be downloaded, not viewed or shared (FR-023).
- Cleanup removes a bundle when `now ≥ expiresAt` and it has no active share link (FR-029). A `pending` bundle older than the build timeout plus a margin is set to `timeout`.
- Deleting a bundle deletes its archive and its share-link rows.

**State transitions**

```text
pending ──► complete
   ├──────► error      (archive could not be produced)
   └──────► timeout    (build exceeded 20 minutes, or the building server stopped)
```

## Collector (not stored)

Registered in memory at start-up (`supportbundles.Collector`).

| Field | Type | Notes |
|-------|------|-------|
| `uid` | string | existing |
| `displayName`, `description` | string | existing |
| `includedByDefault` | bool | existing; "always included" |
| `default` | bool | existing; pre-selected in the picker |
| `scope` | `org` \| `instance` | new; unset → `instance` |

Classification is in research R7.

## Share link — table `support_bundle_share`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint, PK, auto-increment | |
| `uid` | nvarchar(40), unique | public identifier used by the management API |
| `org_id` | bigint | the bundle's org; `0` for instance-wide |
| `bundle_uid` | nvarchar(40) | |
| `slot` | smallint | 1–3 |
| `label` | nvarchar(64) | optional; plain text, control characters refused |
| `token_hash` | nvarchar(64), unique | hexadecimal SHA-256 of the token |
| `created_by` | bigint | user id; `0` when created by a recipe step |
| `created_by_login` | nvarchar(190) | |
| `recipe_run_uid` | nvarchar(40), nullable | set when created by a recipe step |
| `created_at` | bigint | |
| `expires_at` | bigint | `created_at` + `share_link_ttl`; never updated |
| `revoked_at` | bigint, nullable | |
| `download_count` | bigint, default 0 | archive downloads only |
| `last_download_at` | bigint, nullable | |

Indexes: unique `(token_hash)`, unique `(uid)`, unique `(bundle_uid, slot)`, `(org_id)`.

**Rules**

- The token is never stored; it is returned once by the create call (FR-025).
- **Active** = `revoked_at IS NULL` and `now < min(expires_at, created_at + current share_link_ttl)`.
- At most three active links per bundle, enforced by `slot` (research R15).
- Can be created only for a `complete`, unencrypted bundle the caller may access, by a caller holding `support.bundles:share`, while `now < bundle.expiresAt`, and while share links are enabled.
- Using a link never changes `expires_at` (FR-028).
- A link resolves only if it is active, share links and the toggle are on, and its bundle exists, is complete and unencrypted. Every failure looks the same to the caller (FR-030).

**State transitions**

```text
active ──► revoked   (Revoke, or bundle deleted → row removed)
   └─────► expired   (time; no write)
```

## Trusted publisher

### Instance publishers (not stored)

Built from the built-in key and `recipe_publisher_keys` at start-up. Origin `builtin` or `instance`. Read-only through the API.

### Org publishers — table `support_trusted_publisher`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint, PK, auto-increment | |
| `uid` | nvarchar(40), unique | |
| `org_id` | bigint | always > 0 |
| `publisher_id` | nvarchar(16) | first 16 hexadecimal characters of SHA-256 of the raw public key (the "key identifier" of FR-034) |
| `public_key` | nvarchar(64) | Base64 of the 32-byte Ed25519 public key |
| `display_name` | nvarchar(100) | |
| `display_name_norm` | nvarchar(100) | normalised form used for the imitation check |
| `added_by` | bigint | user id |
| `added_by_login` | nvarchar(190) | |
| `created_at` | bigint | |

Indexes: unique `(org_id, publisher_id)`, unique `(org_id, display_name_norm)`, `(org_id)`.

**Rules**

- Read and written only within the caller's current org (FR-035).
- `public_key` must decode to exactly 32 bytes.
- Refused if `publisher_id` equals an instance publisher's, or if `display_name_norm` equals an instance publisher's normalised name or contains `grafana` (research R17).
- Display name: 1–100 characters, no control characters.
- An org publisher never verifies a recipe outside its org, nor on the instance page, nor a recipe containing a `log_level` step (FR-037).

## Diagnostic recipe (not stored on its own)

Format in [contracts/recipe-format.md](./contracts/recipe-format.md). A verified recipe is stored only as part of a run.

| Field | Type | Rules |
|-------|------|-------|
| `version` | int | must be `1` |
| `id` | string | 1–64 characters, `[A-Za-z0-9._-]` |
| `title` | string | 1–120 characters, shown as text |
| `expiresAt` | RFC 3339 time | must be in the future at verification and at application |
| `steps` | array | 1–20 entries, at most one `bundle` |

Step rules:

| Type | Fields | Rules |
|------|--------|-------|
| `log_level` | `logger`, `level`, `durationMinutes` | `logger` 1–64 characters `[A-Za-z0-9._-]`; `level` one of `debug`, `info`, `warn`, `error`; `durationMinutes` 1–1440; instance-trusted publisher only; takes effect only where more verbose than configured |
| `endpoint` | `url` | same validation as an additional endpoint (FR-015, FR-021); requires a `bundle` step; counts towards `connectivity_max_endpoints` |
| `collector` | `collector` | must be a registered collector; requires a `bundle` step; left out, and shown as left out, when not allowed in the run's scope |
| `bundle` | `afterMinutes`, `collectors`, `share` | `afterMinutes` 0–1440; `collectors` as for `collector`; `share` boolean |

Any other step type, field or value makes the recipe invalid (FR-033).

## Recipe run — table `support_recipe_run`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint, PK, auto-increment | |
| `uid` | nvarchar(40), unique | |
| `org_id` | bigint | where it was applied; `0` for the instance page |
| `recipe_id` | nvarchar(64) | from the recipe |
| `recipe_title` | nvarchar(120) | |
| `recipe_hash` | nvarchar(64) | SHA-256 of the signed recipe bytes |
| `recipe` | text | the verified recipe JSON, used when a delayed step runs |
| `recipe_expires_at` | bigint | |
| `publisher_id` | nvarchar(16) | |
| `publisher_name` | nvarchar(100) | as displayed at application |
| `publisher_origin` | nvarchar(10) | `builtin` \| `instance` \| `org` |
| `applied_by` | bigint | user id |
| `applied_by_login` | nvarchar(190) | |
| `applied_at` | bigint | |
| `state` | nvarchar(12) | `running` \| `completed` \| `stopped` |
| `steps` | text | JSON array of step states, see below |
| `bundle_state` | nvarchar(12) | `none` \| `pending` \| `running` \| `created` \| `skipped` \| `failed` |
| `bundle_due_at` | bigint, nullable | |
| `bundle_uid` | nvarchar(40), nullable | |
| `share_uid` | nvarchar(40), nullable | link created by the bundle step |
| `share_token_enc` | text, nullable | encrypted token awaiting its single display (research R20) |
| `note` | nvarchar(255), nullable | why a step was skipped or ended early |
| `ended_at` | bigint, nullable | |

Indexes: unique `(uid)`, `(org_id, state)`, `(bundle_state, bundle_due_at)`, `(org_id, recipe_hash)`.

Step state (JSON, one per recipe step): `{ "type", "state": "active" | "ended" | "ended_early" | "pending" | "done" | "skipped", "endsAt"?, "reason"? }`.

**Rules**

- Listed, read and stopped only where `org_id` equals the caller's current org, or `0` for callers with instance access on the instance page (FR-039).
- Refused if a run with the same `org_id` and `recipe_hash` is `running`.
- The recipe is verified again inside the apply call; nothing from an earlier verify call is trusted (FR-033).
- A delayed bundle step is claimed by `UPDATE … SET bundle_state = 'running' WHERE uid = ? AND bundle_state = 'pending'`; only the server whose update changed a row runs it.
- Before the bundle step runs, the applier's rights and the feature settings are checked again; failure → `skipped` with `note` (FR-038).
- `share_token_enc` is cleared when revealed, when the link is revoked or when it expires.

**State transitions**

```text
running ──► completed   (all log-level steps ended and bundle step is terminal)
   └──────► stopped     (Stop now; a pending bundle step still runs, then ended_at is set)

bundle_state: none
              pending ──► running ──► created
                 │           └──────► failed
                 └──────► skipped   (rights lost, feature off, org bundles disabled)
```

## Log-level override — table `support_log_level_override`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint, PK, auto-increment | |
| `org_id` | bigint | org of the run, for deletion with the org |
| `run_uid` | nvarchar(40) | |
| `logger` | nvarchar(64) | |
| `level` | nvarchar(8) | |
| `created_at` | bigint | |
| `expires_at` | bigint | |

Indexes: `(expires_at)`, `(run_uid)`, `(org_id)`.

**Rules**

- Effective level of a logger on a server = the most verbose of its configured level and the unexpired overrides for it. It is never less verbose than configured (FR-037).
- A logger with no unexpired override is at its configured level; no "previous level" is stored anywhere.
- Rows are deleted by **Stop now**, by a clean-up of expired rows, and all rows by any server at start-up (research R18).

## Server log entry (in memory only)

Ring buffer in `pkg/infra/log`, capacity `server_log_lines`.

| Field | Type | Notes |
|-------|------|-------|
| `time` | time | |
| `level` | string | |
| `logger` | string | |
| `line` | string | formatted as logfmt, share paths masked |
| `orgId` | int64 | from an explicit org key on the line; `0` when absent |

## Connectivity recording and summary (bundle files)

Not stored outside the archive. Formats in [contracts/bundle-files.md](./contracts/bundle-files.md).

## Org deletion

Added to the delete list in `pkg/services/org/orgimpl/store.go`: `support_bundle_share`, `support_trusted_publisher`, `support_recipe_run`, `support_log_level_override`, each by `org_id`. Bundles and archives are removed by the existing `kv_store` entry. Share links stop resolving at once because their rows and their bundles are gone.

## Counters for usage statistics

`kv_store`, existing namespace `supportbundlestats`, `org_id = 0`: `count` (existing), `created.org`, `created.instance`, `collector.<uid>`, `share.created`, `share.downloads`, `recipe.applied.builtin`, `recipe.applied.instance`, `recipe.applied.org`.
