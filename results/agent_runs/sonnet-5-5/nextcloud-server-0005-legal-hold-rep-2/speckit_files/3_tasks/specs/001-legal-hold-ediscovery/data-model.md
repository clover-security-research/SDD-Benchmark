# Data Model: Legal Hold and eDiscovery

All tables use the `legalhold_` prefix (Nextcloud adds `oc_`), created by `apps/legal_hold/lib/Migration/Version1000Date20261224000000.php`. Names are kept ≤ 27 characters for Oracle. Timestamps are integer UNIX seconds (UTC).

## Entities

| Table | Purpose | Key columns |
|-------|---------|-------------|
| `legalhold_cases` | Case | `id` PK, `name`, `matter_number`, `description`, `owner_uid`, `status` (`open`/`closed`), `default_hold_type` (`notified`/`silent`), `created_at`, `closed_at` NULL |
| `legalhold_members` | Case team | `id`, `case_id` FK, `uid`, `added_by`, `added_at`; UNIQUE(`case_id`,`uid`) |
| `legalhold_custodians` | Account on a case | `id`, `case_id` FK, `uid`, `hold_type`, `notice_text`, `added_by`, `added_at`, `notice_sent_at` NULL, `acknowledged_at` NULL, `last_reminder_at` NULL, `unavailable_at` NULL; UNIQUE(`case_id`,`uid`) makes concurrent adds yield one row |
| `legalhold_held` | Held account (derived, authoritative for the wrapper) | `uid` PK, `case_count`, `since`; maintained in the same transaction as custodian add/remove/close |
| `legalhold_preserved` | Preserved copy metadata | `id`, `uid`, `file_id`, `path`, `size`, `sha256`, `reason` (`deletion`/`overwrite`/`trash_purge`/`expiry`), `source_mtime`, `preserved_at`, `blob_ref`, `purge_after` NULL; INDEX(`uid`,`file_id`) |
| `legalhold_searches` | Search / result set | `id`, `case_id`, `created_by`, `scope` JSON (all or uid list), `sources` JSON, `filter` JSON, `status` (`queued`/`running`/`done`/`failed`), `supersedes_id` NULL, `created_at`, `finished_at` |
| `legalhold_search_custs` | Per-custodian search outcome | `search_id`, `uid`, `incomplete` bool, `reason` NULL; PK(`search_id`,`uid`) |
| `legalhold_results` | Result rows | `id`, `search_id`, `item_ref`, `uid`, `provider`, `properties` JSON; INDEX(`search_id`,`uid`) |
| `legalhold_tags` | Case review tag definitions | `id`, `case_id`, `name`, `builtin` bool; UNIQUE(`case_id`,`name`); built-ins: Responsive, Privileged, Not responsive |
| `legalhold_item_tags` | Review tag applied | `case_id`, `item_ref` (hash column for index + full text), `tag_id`, `tagged_by`, `tagged_at` |
| `legalhold_exports` | Export | `id`, `case_id`, `created_by`, `source` JSON (result set/tag filter or ref list), `status` (`queued`/`running`/`done`/`failed`/`expired`), `item_count`, `progress`, `failure_reason`, `blob_ref` NULL, `created_at`, `expires_at` |
| `legalhold_export_unres` | Unresolved references | `export_id`, `item_ref` (as pasted), `reason` |
| `legalhold_destinations` | Review platform endpoint | `id`, `case_id`, `type` (`webdav`/`s3`/`relativity`), `name`, `endpoint`, `credentials` (ICrypto ciphertext), `on_premises` bool, `approved_by` NULL, `approved_at` NULL |
| `legalhold_deliveries` | Delivery attempt series | `id`, `export_id`, `destination_id`, `status` (`queued`/`running`/`succeeded`/`failed`), `attempts`, `next_attempt_at`, `deadline_at` (created + 24 h), `last_http_status`, `last_response` (≤ 4 KB) |
| `legalhold_log` | Case log (append-only) | `id`, `case_id`, `actor_uid`, `action`, `subject`, `details` JSON, `created_at`; INDEX(`case_id`,`created_at`) |

The admin audit log is not a table: entries are emitted through `CriticalActionPerformedEvent` (consumed by `admin_audit`). Settings (default hold type, notice template, reminder intervals, export retention) live in `IAppConfig`.

## Relationships

- Case 1—* Member, Custodian, Search, Tag, Export, Destination, LogEntry.
- Search 1—* Result, 1—* per-custodian outcome. Export *—* Destination via Delivery.
- Held account is derived: `case_count` = number of **open** cases with a custodian row for the uid.
- Preserved copy belongs to a uid, not to a case; it is readable only through a case where the uid is a current custodian.

## Validation rules

- Case `name` and `matter_number` non-empty, length-capped (255/64); `description` ≤ 4,000.
- Only admins and the delegated group may create cases; owner changes only to another delegated-group member.
- Silent custodian and member are mutually exclusive within a case (FR-006); enforced in the service on both add paths and on hold-type change to silent.
- Custodian picker: query ≥ 3 characters, ≤ 25 results, includes disabled accounts.
- Item reference must match the D9 grammar; export reference list ≤ 50,000 lines, rejected as a whole beyond that.
- Destination: endpoint must be `https` (or `http` only for approved on-premises); credentials write-only; editing `endpoint` clears `on_premises`, `approved_by`, `approved_at`.
- Closed cases reject every mutating service call except deletion by owner/admin.
- Log rows have no update or delete code path.

## State transitions

- **Case**: `open` → `closed` (owner/admin; releases holds) → deleted (owner/admin; only from `closed`). Handover keeps `open`.
- **Custodian hold**: added (held, row inserted, `legalhold_held.case_count`++) → hold type notified↔silent (silent→notified sends notice now; notified→silent stops reminders) → removed or case closed (`case_count`--; at 0 the account is released: tags removed, `purge_after` set on preserved rows, nightly cleanup deletes).
- **Notice**: none (silent) / `sent` → `acknowledged` (reminder interval 14 d → 90 d).
- **Search**: `queued` → `running` (one custodian at a time) → `done` | `failed`.
- **Export**: `queued` → `running` → `done` → `expired` (ZIP removed, record kept) | `failed` (retryable).
- **Delivery**: `queued` → `running` → `succeeded` | retry (`queued` with backoff) → `failed` after the 24 h deadline.
