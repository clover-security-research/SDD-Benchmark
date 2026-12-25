# Data Model: Support Center

**Feature**: `001-support-center` | **Research**: [research.md](research.md) | **Spec**: [spec.md](spec.md)

Entities come from the spec's Key Entities section. Storage follows research R1: bundle metadata and archive stay in the KV store; everything else lives in SQL tables created by migrations in `pkg/services/sqlstore/migrations/`. Table and column names are proposed for planning and are confirmed against the migration conventions when the migration is written.

## 1. Support bundle (KV, extends existing `supportbundles.Bundle`)

Existing fields are unchanged: `uid`, `state`, `creator`, `createdAt`, `expiresAt`, `tarBytes`.

| Field | Type | Notes |
|---|---|---|
| `orgId` | int64, omitted for instance bundles | Organization that created the bundle. Missing or 0 means instance-wide (FR-048) |
| `scope` | `organization` \| `instance` | Derived at creation: org endpoint → `organization`; instance endpoint → `instance` |
| `collectors` | []string | Collector UIDs requested (FR-002) |
| `recipeUid` | string, optional | Applied recipe that created the bundle (FR-002, FR-043) |
| `encrypted` | bool | True when the instance encryption keys are set at creation (FR-021) |
| `size` | int64 | Archive bytes, for the list view (FR-006) |
| `creatorLogin` | string | Login at creation time, for audit (FR-002) |

**Validation**
- `orgId` is set only through org endpoints; instance endpoints never set it.
- `state` transitions: `pending → complete | error | timeout`. A complete bundle is immutable.
- A bundle with `scope = organization` must always include the `basic` and `server-log` collectors (FR-004).

**Lifecycle**
- Created `pending`, filled by the collector run, then `complete` or `error` (edge case: partial failure keeps usable collector output).
- Removed by the 72-hour cleanup unless an active share link exists (R14, FR-030), or by delete (FR-028 revokes links first).

## 2. Support share link (SQL: `support_bundle_share_link`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | string, unique | Non-secret identifier used in logs and the UI |
| `bundle_uid` | string, indexed | Owning bundle |
| `org_id` | bigint | Copied from the bundle for scope checks |
| `token_hash` | string(64), **unique** | `SHA-256(token)` hex. The token itself is never stored (FR-024) |
| `label` | string(128), nullable | Optional label (FR-025) |
| `created_by` | string | Login (FR-032) |
| `created_at` | timestamp | |
| `expires_at` | timestamp | Creation + `[support_bundles] share_link_ttl` (default 168h = 7 days, FR-027). Extended on each download (FR-029) |
| `revoked_at` | timestamp, nullable | Set on revoke; authoritative for "revoked" (FR-026) |
| `download_count` | bigint, default 0 | Incremented on archive download (FR-026) |
| `last_downloaded_at` | timestamp, nullable | (FR-026) |

**Validation and invariants**
- At most 3 links with `revoked_at IS NULL AND expires_at > now` per `bundle_uid`. The count and insert run in one transaction (FR-025).
- A link cannot be created for a bundle that is not `complete` or is `encrypted` (FR-022, FR-021, edge case "encrypted bundle with share link").
- A link is usable only when `revoked_at IS NULL`, `expires_at > now` and its bundle still exists (SC-005).
- Deleting a bundle sets `revoked_at` on all its links in one statement (FR-028).
- The share page returns the same generic "not available" result for every failing case (FR-031).

**State**

```text
active ──download──▶ active (expires_at = download time + TTL, download_count++)
active ──revoke────▶ revoked   (terminal)
active ──time──────▶ expired   (terminal; expires_at passed without download)
active ──bundle deleted──▶ revoked (terminal)
```

## 3. Recipe publisher (SQL: `support_recipe_publisher`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `uid` | string, unique | |
| `scope` | `instance` \| `organization` | The built-in publisher is not stored; it is compiled in (R9) |
| `org_id` | bigint, nullable | Set for `organization` scope; null for `instance` |
| `key_id` | string(16) | First 16 hex chars of `SHA-256(publicKey)` (FR-035) |
| `display_name` | string(128) | |
| `public_key` | string(64 hex) | Ed25519 public key, 32 bytes, stored as lowercase hex (T112, decision 73) |
| `created_by` | string | |
| `created_at` | timestamp | |

**Storage note (T013)**: `org_id` is `NOT NULL DEFAULT 0`, with 0 meaning instance scope, instead of nullable. A unique index treats NULLs as distinct on some databases. See research.md R-scope-2.

**Validation**
- `public_key` must decode to exactly 32 bytes; `key_id` is derived from it on the server, never trusted from input (FR-035).
- Unique on (`scope`, `org_id`, `key_id`) so one key cannot be added twice in one org.
- A publisher in organization A is never consulted for organization B (FR-038, spec US7 scenario 2).
- Removing a publisher is a hard delete; recipes it signed fail verification from then on (US7 scenario 3).
- The built-in Grafana Labs Support publisher is compiled in and not in this table, so it cannot be deleted (FR-036).

**Verification scope rules (FR-038)**

| Recipe scope | Publishers consulted |
|---|---|
| organization (org N) | built-in + instance publishers + publishers with `org_id = N` |
| instance | built-in + instance publishers |

An instance publisher verifies org recipes (spec Assumptions, "Publisher scope for recipes"). An org publisher never verifies instance recipes.

## 4. Recipe (not stored; parsed on paste or upload)

A recipe is a signed envelope. It is parsed, verified and shown; the parsed form is stored only on apply, as part of the applied recipe.

| Field | Type | Notes |
|---|---|---|
| `payload.id` | string | Recipe identifier |
| `payload.title` | string | Shown to the admin |
| `payload.expiresAt` | RFC 3339 timestamp | Refuse if in the past (FR-034, US6 scenario 4) |
| `payload.steps` | array | See section 5 |
| `keyId` | string(16) | Must match a trusted publisher in scope |
| `signature` | base64 Ed25519 signature | Over the canonical payload bytes (R8) |

## 5. Recipe step (inside `payload.steps`)

Discriminated by `type`. Limits from the spec are enforced at parse time, so an out-of-range step refuses the whole recipe (US6 scenario 7).

| `type` | Fields | Limits |
|---|---|---|
| `log_level` | `logger` (string), `level` (`debug`\|`info`\|`warn`\|`error`), `durationMinutes` | 1 ≤ `durationMinutes` ≤ 1440 |
| `extra_endpoint` | `url` (http or https) | Max 10 across the bundle, including the admin's own (FR-010) |
| `collector` | `uid` | Must be a collector in the recipe's scope (FR-003) |
| `bundle` | `delayMinutes`, `share` (bool) | `share` refused when the bundle would be encrypted (R-share rule) |

Profiling steps are out of scope (spec Assumptions).

## 6. Applied recipe (SQL: `support_recipe_applied`)

| Column | Type | Notes |
|---|---|---|
| `uid` | string PK | |
| `scope` | `instance` \| `organization` | |
| `org_id` | bigint, nullable | |
| `recipe_id` | string | From `payload.id` |
| `title` | string | |
| `publisher_key_id` | string(16) | |
| `publisher_type` | `built_in` \| `instance` \| `organization` | Metrics label (FR-050) |
| `applied_by` | string | Login (FR-043) |
| `applied_at` | timestamp | Used by the restart rule (R5) |
| `steps_json` | text | Normalized steps as applied |
| `state` | `active` \| `completed` \| `stopped` \| `failed` | |
| `bundle_due_at` | timestamp, nullable | From a `bundle` step |
| `bundle_claimed_by` | string, nullable | Replica ID that holds the lease (R10) |
| `bundle_claimed_until` | timestamp, nullable | Lease expiry |
| `bundle_uid` | string, nullable | Bundle created by this recipe (FR-043) |
| `stopped_at` | timestamp, nullable | Set by Stop now |
| `failure_reason` | string(255), nullable | Set when the recipe fails, for example a bundle step that ended in error (decision 69 in tasks.md) |

**Storage note (T013)**: `org_id` is `NOT NULL DEFAULT 0` (0 = instance scope), as for the publisher table. See research.md R-scope-2.

**Validation and state rules**
- Re-applying a recipe with the same `recipe_id` in the same scope while one is `active` is refused (spec edge case "applied twice"); replacing logging levels without losing the original level is not supported, which keeps the rule simple.
- `stopped` sets `stopped_at` and every linked logging override's `ends_at = now` (FR-042).
- The bundle step is idempotent: `bundle_uid` is set once, and a claim only succeeds while `bundle_uid IS NULL`.

## 7. Logging override (SQL: `support_logging_override`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `applied_recipe_uid` | string, indexed | Owning applied recipe |
| `logger` | string(255) | Named logger (FR-039) |
| `level` | string(16) | Target level |
| `applied_at` | timestamp | Restart rule (R5) |
| `ends_at` | timestamp | Creation + duration; "Stop now" sets it to now (FR-040, FR-042) |

**Validation and invariants**
- `ends_at - applied_at <= 1440 minutes` (FR-039).
- A replica applies a row only when `applied_at >= replica.startedAt` and `ends_at > now` (R5).
- Each replica keeps an in-memory map of loggers it has overridden and restores the configured level when no row applies. The restore is triggered by the same reconciler as R5, within 10 seconds (FR-041).

## 8. Collector (in-memory registry, existing)

Existing `supportbundles.Collector` gains one field and two new collectors. No storage change.

| Field | Notes |
|---|---|
| `scope` (new) | `organization` or `instance` (FR-003). This is the narrowest scope the collector may run in: an `organization` collector also runs in instance bundles. An empty scope is treated as `instance`. The existing collectors' scopes are in research.md R-scope |
| `IncludedByDefault` | `basic` and `server-log` are true (FR-004) |
| `Default` | `connectivity` is true for organization bundles (FR-008) |

New collector UIDs: `server-log` (organization and instance, always included), `connectivity` (organization, default on).

## 9. Connectivity recording and summary (archive files, not stored separately)

Documented in `contracts/bundle-archive.md`. Summary per target:

| Field | Notes |
|---|---|
| `target` | `{ "kind": "datasource" \| "endpoint", "id": ... }` |
| `pass` | bool |
| `statusCode`, `dnsResult`, `resolvedAddress`, `latencyMs`, `certExpiresAt` | FR-013 |
| `reason` | Set for failures and `not checkable` (edge cases) |

## Relationships

```text
Support bundle 1 ── * Share link          (bundle deletion revokes all)
Support bundle 0..1 ── 1 Applied recipe   (bundle_uid on applied recipe)
Applied recipe 1 ── * Logging override    (applied_recipe_uid)
Applied recipe * ── 1 Recipe publisher    (by publisher_key_id and scope; built-in not in table)
Support bundle * ── * Collector           (collectors list; registry is in-memory)
```
