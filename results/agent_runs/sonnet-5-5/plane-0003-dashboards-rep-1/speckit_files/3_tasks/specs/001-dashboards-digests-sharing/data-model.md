# Phase 1 Data Model: Dashboards

All tables are **new** (FR-041). Models live in `apps/api/plane/db/models/dashboard.py`, inherit the repo's `BaseModel` / `WorkspaceBaseModel` (UUID pk, audit fields, soft delete) and are exported from `plane/db/models/__init__.py`. Table names use the `dashboard_` prefix.

## Dashboard (`dashboards`)
| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | |
| name | Char(255) | required |
| description | Text | optional |
| logo_props | JSON | emoji/icon (same shape as other entities) |
| owner | FK User | transferable; must be workspace admin/member |
| sharing_mode | Char choices | `private` \| `specific` \| `workspace` (default `private`) |
| layout | JSON | `{widget_id: {x,y,w,h}}`, 12 columns |
| default_filters | JSON | allow-listed keys: date_range, priority, labels, assignees |
| is_public | Bool | public on/off (default false) |
| last_opened_at | DateTime null | drives pre-warming (7 days) |
| paused_reason | Char null | e.g. `owner_deactivated` (D11) |

Constraints: widget count ≤ 24 enforced in service layer under `select_for_update` on the dashboard row. Index `(workspace, -updated_at)`, `(last_opened_at)`.

## DashboardMember (`dashboard_members`)
`dashboard` FK, `member` FK User, `role` (`editor` \| `viewer`). Unique `(dashboard, member)` where not deleted. Validation: editors must be workspace admin/member; viewers may also be guests. Owner is not stored here.

## DashboardWidget (`dashboard_widgets`)
| Field | Type | Notes |
|---|---|---|
| dashboard | FK | |
| type | choices | `number`, `bar`, `line`, `pie`, `table`, `external_metric` |
| title | Char | |
| config | JSON | validated against a per-type schema (whitelist). Plane-data: `projects[]`, `measure`, `group_by`, `filters`, `columns` (table, ≤50 rows). External: `url`, `header_name`, `json_path`, `unit`, `refresh_minutes ∈ {5,15,60}` |
| secret_blob | Binary/Text null | Fernet-encrypted header value; **never serialized** |
| config_version | Int | incremented on every config save; part of cache keys |
| external_last_value | Decimal null | |
| external_history | JSON | bounded (≤100 points) |
| external_last_success_at / external_last_attempt_at | DateTime null | |
| external_last_error | JSON null | `{status, excerpt(≤1KB, sanitized), at}`; editor/owner only |

Relationships: widget project IDs reference `Project` IDs only inside `config` (no FK, so project deletion/archival is handled at read time by intersecting with live visible projects).

## DashboardDigest (`dashboard_digests`)
`dashboard` FK, `created_by` FK, `frequency` (`daily|weekly|monthly`), `weekdays` (int list, weekly), `month_day` (1–31; clamps to month end), `send_time` (Time), `timezone` (IANA name, validated), `subject` (Char ≤200, no CR/LF/control), `enabled`, `next_run_at`, `last_sent_at`. Limit 5 per dashboard (service layer, transactional).

## DigestRecipient (`dashboard_digest_recipients`)
`digest` FK, exactly one of `member` FK User **or** `email` (normalized lowercase, validated; ≤20 external per digest, de-duplicated by unique `(digest, email)`), `unsubscribed_at` null. Unsubscribe is per digest per recipient (D12).

## DigestRun (`dashboard_digest_runs`)
`digest` FK, `occurrence_at` (UTC), `trigger` (`scheduled|manual`), `recipient_count`, `status` (`pending|sent|partial|failed`), `started_at`, `finished_at`. **Unique `(digest, occurrence_at)` for scheduled runs** (partial unique constraint `trigger='scheduled'`) — guarantees one send per occurrence (FR-029). Manual runs have `occurrence_at = now` and are counted for rate limiting.

## DashboardPublicLink (`dashboard_public_links`)
`dashboard` OneToOne (active link), `anchor` (Char, unique, `secrets.token_urlsafe(32)`), `epoch` Int (default 0), `enabled`, `enabled_by` FK, `rotated_at`. Embed tokens are stateless signed values (not stored) validated against `epoch` in Redis (research R8).

## WorkspaceDashboardSettings (`workspace_dashboard_settings`)
`workspace` OneToOne, `dashboards_enabled` (default false), `allow_public_dashboards` (default true), `internal_sources` (JSON list of hosts/CIDRs, validated, ≤100 entries), `digest_sender_name` (Char ≤80, no CR/LF/control).

## DashboardActivity (`dashboard_activities`)
`workspace`, `dashboard` (nullable after delete; keep `dashboard_id` + name snapshot), `actor` FK, `verb` (`created|deleted|sharing_changed|ownership_transferred|public_enabled|public_disabled|link_rotated`), `old_value`, `new_value`, `epoch`. Never stores secrets.

## Non-persistent structures
- **Audience**: `{kind: viewer|owner_aggregate, user_id?, workspace_role, project_ids[], restricted_guest_project_ids[]}`; `scope_hash` derived. Not stored.
- **Widget Result** (Redis, TTL 600 s): key `dash:res:{widget_id}:{config_version}:{scope_hash}:{filters_hash}`, value = series payload.
- **Revocation state** (Redis): `dash:pub:epoch:{link_id}`, `dash:pub:off:{dashboard_id}`.
- **Scope usage** (Redis ZSET): `dash:scopes:{dashboard_id}` → `scope_hash` with project-id list for pre-warming.

## State transitions
- Dashboard `sharing_mode`: any → any by owner/workspace admin; takes effect next request.
- Public link: `absent → enabled → (rotated → enabled) → disabled`; every transition bumps `epoch` and writes `DashboardActivity`. Owner deactivation, workspace switch off, instance switch off act as implicit disabled (checked at read, plus epoch bump from the signal/task that observes it).
- Digest run: `pending → sent | partial | failed`; retries reuse the same run row (idempotent per recipient batch).
- External widget: `ok → stale(error)` on failure (keeps last value) `→ ok` on success; `disabled` when instance toggle off.

## Validation rules (summary)
Widget ≤24/dashboard; digests ≤5/dashboard; external recipients ≤20 valid unique emails; refresh interval ∈ {5,15,60}; URL scheme http/https only, checked at save, test and every fetch/hop; subject/sender name reject control characters; viewer filter payloads are never persisted; duplicate resets sharing/public/digests/secret and drops non-member projects.
