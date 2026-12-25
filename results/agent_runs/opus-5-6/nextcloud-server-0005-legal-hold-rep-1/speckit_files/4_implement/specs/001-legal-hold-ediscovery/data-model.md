# Data Model: Legal Hold and eDiscovery

Tables are created by `OCA\LegalHold\Migration\Version1000Date*`. Names omit the instance prefix and stay within the 27-character limit. Every table has a `BIGINT` primary key `id` unless stated. Times are UTC Unix timestamps. Booleans are nullable, as Oracle requires. There are no foreign keys, following repository convention; services delete dependants explicitly.

## Overview

```text
case ─┬─ member            hold ──< copy_hold >── preserved copy ── blob
      ├─ range entry         │
      ├─ custodian ── hold ──┘
      ├─ search ── search part ── result
      ├─ item tag
      ├─ export ── export item
      │     └── delivery ── destination
      └─ log entry
```

A **custodian** and the **hold** for that case are one row: every custodian of a case has exactly one hold.

## Cases

### `legal_hold_cases`

| Column | Type | Rule |
|---|---|---|
| `public_id` | string 20 | Random, unique; the only ID used outside the server |
| `name` | string 255 | Required, not blank |
| `matter_number` | string 128 | Required |
| `description` | text | Optional |
| `owner_uid` | string 64 | Must hold the eDiscovery right or be instance admin |
| `status` | string 16 | `open`, `closed`, `deleted` |
| `default_hold_type` | string 16 | `notified`, `silent` |
| `range_type` | string 16 | `none` (initial), `selection`, `all` |
| `notice_text` | text | Plain text, at most 10,000 characters |
| `created_at`, `closed_at` | bigint | |

**Transitions**: `open → closed → deleted`. No way back. `deleted` keeps the row and log for instance admins; everything else of the case is removed.

### `legal_hold_members`

`case_id`, `uid`, `added_by`, `added_at`. Unique `(case_id, uid)`. A person cannot be owner or member and current custodian of the same case. This is checked when adding either one and when handing over, inside a transaction that locks the case row.

### `legal_hold_range`

`case_id`, `type` (`group`, `user`), `target_id`. Unique together. Used only if `range_type` is `selection`; group membership is evaluated at the time of use.

## Holds and preservation

### `legal_hold_holds`

| Column | Type | Rule |
|---|---|---|
| `case_id` | bigint | |
| `uid` | string 64 | |
| `hold_type` | string 16 | `notified`, `silent` |
| `state` | string 16 | See below |
| `started_at` | bigint | Shown in the notice; unchanged when re-added |
| `ended_at` | bigint | |
| `added_by` | string 64 | |
| `notice_sent_at`, `reminded_at`, `acknowledged_at` | bigint | |
| `mail_status` | string 16 | `none`, `sent`, `failed`, `no_address` |

Indexes: `(uid, state)` for the lookup on every destructive operation; `(case_id, state)`.
At most one hold per `(case_id, uid)` that is not `finalized`, enforced in the same transaction as the member check.

```text
pending ──► active ──► ended ──► finalized
   │          ▲          │
   │          └──────────┘  re-added before cleanup; gap is logged
   └────────────────────►  ended
```

| State | Preserves content | Current custodian |
|---|---|---|
| `pending` | yes | no (shown as *Placing on hold…*) |
| `active` | yes | yes |
| `ended` | no | no |
| `finalized` | no; terminal | no |

An account is **on hold** if any hold is `pending` or `active`. Expiry is **paused** if any such hold is `notified`.

### `legal_hold_copies`

| Column | Type | Rule |
|---|---|---|
| `uid` | string 64 | Account the content belongs to |
| `file_id` | bigint | File ID of the removed content |
| `origin_file_id` | bigint | File it belongs to; for a version, the versioned file. Null if unknown |
| `origin_path` | string 4000 | Path in the home; for trash, the original location |
| `reason` | string 24 | `deleted`, `overwritten`, `moved_out`, `trash_removed`, `version_removed` |
| `actor_uid` | string 64 | Null for background processes |
| `size` | bigint | |
| `mimetype` | string 255 | |
| `mtime` | bigint | Of the original |
| `sha256` | string 64 | Computed while writing |
| `blob_name` | string 64 | Unique |
| `created_at` | bigint | |

Indexes: `(uid, origin_file_id)`, `(uid, file_id)`. Rows are never updated.

### `legal_hold_copy_holds`

`copy_id`, `hold_id`; primary key both, index on `hold_id`. Written in the transaction that inserts the copy, one row for every `pending` or `active` hold of the account.

- **Deletable**: all linked holds are `finalized`.
- **Visible to a case**: linked to the current hold of that case.

## Search

### `legal_hold_searches`

`case_id`, `name`, `created_by`, `created_at`, `finished_at`, `status` (`queued`, `running`, `done`, `cancelled`), `generation` (current result generation), `sources` (JSON), `scope` (JSON: `all` or user IDs), `filters` (JSON per source, see [API](contracts/ocs-api.md#filters)).

### `legal_hold_search_parts`

One row per custodian and source: `search_id`, `uid`, `source`, `status` (`queued`, `running`, `complete`, `incomplete`, `skipped`), `reason`, `item_count`, `attempts`, `heartbeat_at`. Unique `(search_id, uid, source)`.
`skipped` means the person was no longer a custodian. A part whose worker stops responding is retried three times, then `incomplete`. A part becomes `complete` only after the provider has returned its last row without an error.

### `legal_hold_results`

`search_id`, `generation`, `uid`, `source`, `item_ref`, `ref_hash` (SHA-256), `title`, `properties` (JSON), `property_errors` (JSON), `preserved` (whether this hold covers the item). Unique `(search_id, generation, ref_hash)`.
A re-run fills a new generation. When it finishes, the search points to it and the old rows are deleted.

## Review

### `legal_hold_tags`

`case_id`, `name`, `builtin`. Unique `(case_id, name)`. Every case starts with *Responsive*, *Privileged* and *Not responsive*.

### `legal_hold_item_tags`

`case_id`, `item_ref` (canonical), `ref_hash`, `tag_id`, `tagged_by`, `tagged_at`. Unique `(case_id, ref_hash, tag_id)`.

## Exports and delivery

### `legal_hold_exports`

`case_id`, `name`, `created_by`, `created_at`, `status` (`queued`, `building`, `ready`, `failed`, `expired`, `cancelled`), `blob_name`, `size`, `sha256`, `item_count`, `excluded_count`, `expires_at`, `heartbeat_at`.

### `legal_hold_export_items`

`export_id`, `position`, `requested_ref`, `status` (`queued`, `included`, `excluded`), `reason`. Reasons are listed in the [export contract](contracts/export-format.md#not_includedcsv).

### `legal_hold_destinations`

| Column | Type | Rule |
|---|---|---|
| `case_id`, `name`, `created_by` | | |
| `type` | string 16 | `webdav`, `s3`, `relativity` |
| `address` | string 2048 | `https` only; no user name or password in the URL |
| `upload_addresses` | JSON | At most 10, same rules |
| `on_premises` | boolean | Gives no access by itself |
| `options` | JSON | For example bucket and region |
| `credentials` | text | Encrypted with `ICrypto`; never returned |

Changing `address`, `upload_addresses`, `type` or `on_premises` requires new credentials.

### `legal_hold_deliveries`

`case_id`, `export_id`, `destination_id`, `created_by`, `status` (`queued`, `running`, `retrying`, `delivered`, `failed`, `stopped`), `attempts`, `next_attempt_at`, `give_up_at` (24 hours after start), `http_status`, `last_message` (4 KB, masked).

## Log and settings

### `legal_hold_log`

`case_id`, `actor_uid` (null for the system), `actor_type` (`user`, `system`, `cli`), `action`, `target_type`, `target_id`, `details` (JSON), `created_at`. Index `(case_id, id)`. Insert only. Never contains credentials or mentions another case.

### `legal_hold_platforms`

Approved on-premises platforms: `host` (lower case, ASCII), `port`, `added_by`, `added_at`. Unique `(host, port)`. No wildcards.

### App configuration (`IAppConfig`, defined in a config lexicon)

| Key | Default |
|---|---|
| `manager_groups` | `[]` |
| `default_hold_type` | `notified` |
| `notice_template` | translated text |
| `reminder_unacknowledged_days` | 14 |
| `reminder_acknowledged_days` | 90 |
| `export_retention_days` | 30 |

## Removal

| Event | Removed |
|---|---|
| Custodian removed | Hold → `ended`; open notification withdrawn. Result rows stay |
| Case closed | All holds → `ended`; destination credentials; queued searches, exports and deliveries stopped |
| Case deleted | Members, range, searches, results, tags, exports with content, destinations, deliveries. Log and case row stay |
| Nightly cleanup | Holds `ended` → `finalized`; copies whose holds are all `finalized`; orphaned content |
| Export expired | Archive content; the row stays as `expired` |
