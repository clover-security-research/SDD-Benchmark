# Data Model: Support Center

All tables are added by one migration package (`pkg/services/sqlstore/migrations/supportcenter`) and must work on SQLite, MySQL and Postgres. Timestamps are Unix seconds (`BIGINT`) as in the existing bundle record.

## support_bundle (new; metadata)
| Column | Type | Notes |
|---|---|---|
| uid | NVARCHAR(40) PK | Same UID as the KV archive key |
| org_id | BIGINT NOT NULL default 0 | 0 means instance-wide |
| scope | NVARCHAR(16) | `org` or `instance`; `org` requires `org_id > 0` |
| state | NVARCHAR(16) | `pending`, `complete`, `error`, `timeout` |
| creator | NVARCHAR(190) | User login, kept for audit |
| created_at, expires_at | BIGINT | `expires_at` = base 72 h expiry |
| retain_until | BIGINT | Max of `expires_at` and the latest active link expiry (FR-027) |
| size_bytes | BIGINT | Archive size |
| encrypted | BOOL | True when archive keys are configured |
| replica | NVARCHAR(190) | Host that built the log excerpt |
| collectors | TEXT | JSON list of requested collectors |
| recipe_run_id | NVARCHAR(40) NULL | Origin recipe run |

Indexes: `(org_id, created_at)`, `(retain_until)`.
Rules: A KV bundle with no SQL row is read as `scope=instance, org_id=0`. Every read and write by an org user adds `org_id = <caller org>`. A non-matching bundle returns 404, the same as a missing one.
State: `pending → complete | error | timeout`. Startup sweep sets leftover `pending` to `error`.

## support_bundle_share (new)
| Column | Type | Notes |
|---|---|---|
| id | NVARCHAR(40) PK | Link identifier, shown in the list (not the token) |
| bundle_uid | NVARCHAR(40) | FK-like, indexed |
| token_hash | CHAR(64) UNIQUE | Hex SHA-256 of the token. The token is never stored |
| label | NVARCHAR(100) | Optional |
| creator | NVARCHAR(190) | |
| created_at, expires_at | BIGINT | `expires_at = created_at + ttl`, immutable |
| revoked_at | BIGINT NULL | |
| download_count | BIGINT | Incremented on archive download |
| last_download_at | BIGINT NULL | |

Rules: At most 3 links with `revoked_at IS NULL AND expires_at > now` per bundle, enforced in a transaction. The link is active iff not revoked, not expired and the bundle exists and is `complete`, unencrypted, and share links are enabled. Deleting a bundle revokes or removes its links.

## support_trusted_publisher (new; org publishers only)
| Column | Type | Notes |
|---|---|---|
| id | BIGINT PK auto | |
| org_id | BIGINT | Trust applies only here |
| key_id | CHAR(16) | First 16 hex chars of SHA-256(public key) |
| display_name | NVARCHAR(100) | |
| public_key | NVARCHAR(64) | Base64 Ed25519 key (32 bytes) |
| created_by, created_at | | |

Unique `(org_id, key_id)`. Validation: the key must be a valid 32-byte Ed25519 key. `key_id` must not equal a built-in or instance publisher key ID (checked at insert, and again at verify time, where built-in/instance wins). Built-in and instance publishers are not rows; they come from the binary and from config.

## support_recipe_run (new)
| Column | Type | Notes |
|---|---|---|
| id | NVARCHAR(40) PK | |
| org_id | BIGINT | 0 for instance-wide |
| recipe_id | NVARCHAR(100) | |
| publisher_key_id, publisher_name, publisher_type | | `builtin`, `instance` or `org` |
| applied_by | NVARCHAR(190) | Login |
| applied_at | BIGINT | |
| steps | TEXT | JSON array: step, parameters, `status`, `due_at`, `result` |
| status | NVARCHAR(16) | `active`, `completed`, `stopped`, `failed` |
| bundle_uid, share_url_shown | | Result of the bundle step. The share link is displayed once on the status card, so its token is not stored; the card keeps it in the response to the creating client only |

Rule: a unique active run per `(org_id, recipe_id)` (FR-034). State: `active → completed | stopped | failed`.

Note on the share link on the card: since tokens are never retrievable (FR-021), the run records only `link_id`. The token is returned to a status-card client that is polling during the creation window, and is not persisted. This is the least-bad way to meet FR-030 without storing tokens (see research R9).

## support_log_override (new)
| Column | Type | Notes |
|---|---|---|
| id | BIGINT PK auto | |
| run_id | NVARCHAR(40) | |
| logger | NVARCHAR(190) | Must exist at verify time |
| level | NVARCHAR(8) | `debug`, `info`, `warn`, `error` |
| ends_at | BIGINT | `applied + duration`, at most 1,440 min |
| status | NVARCHAR(12) | `active`, `restored` |

Replicas keep `prior level` in memory, since a restart already reverts. If several overrides cover one logger, the earliest-saved prior level is restored when the last one ends.

## In-memory / non-persisted
- **Log ring buffer**: Fixed-size ring of `{time, level, logger, orgId, text}`.
- **Connectivity recording files** (inside the archive): `connectivity/<datasource-uid>.har.json`, `connectivity/endpoints.har.json`, `connectivity/summary.json`.
- **Recipe document**: see [contracts/recipe-format.md](./contracts/recipe-format.md).

## Code-level types
- `supportbundles.Bundle` gains `OrgID int64 \`json:"orgId"\`` and `Scope string \`json:"scope"\``.
- `supportbundles.Collector` gains `Scope` and `AlwaysIncluded`. Existing fields are unchanged.
- Settings (`[support_bundles]`): `org_bundles_enabled`, `share_links_enabled`, `share_link_ttl` (7d), `log_excerpt_lines` (2000), `endpoint_allowlist`, `endpoint_denylist`, `trusted_publishers`.
