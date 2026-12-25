# Data Model: Workspace Dashboards

All tables extend `WorkspaceBaseModel` (UUID pk, audit fields, soft delete via `deleted_at`) unless noted. Unique constraints are conditional on `deleted_at IS NULL`, following `DeployBoard`. Models live in `apps/api/plane/db/models/dashboard.py`.

## Dashboard (`dashboards`)
| Field | Type | Notes |
|---|---|---|
| name | char(255) | required |
| description | text | optional |
| logo_props | JSON | emoji/icon (same shape as project/cycle `logo_props`) |
| owner | FK User | must be workspace admin or member |
| access | enum `private`/`specific`/`workspace` | FR-003 |
| layout_version | int | optimistic concurrency on layout |
| default_filters | JSON | date range, priority, label, assignee (validated schema) |
| last_opened_at | datetime null | throttled update; gates external refresh |
| paused_reason | char null | `owner_ineligible` pauses public + digests |

Rules: ≤24 widgets; only owner/admin can delete or transfer; guest owners are invalid.

## DashboardMember (`dashboard_members`)
`dashboard` FK, `member` FK User, `role` enum `editor`/`viewer`. Unique on (dashboard, member). Editors must be workspace admin/member; viewers may also be guests. `access=specific` or `private` consults this table. Removal is hard-checked on every request (no caching of membership beyond the request).

## DashboardWidget (`dashboard_widgets`)
| Field | Type | Notes |
|---|---|---|
| dashboard | FK | |
| type | enum `number`/`bar`/`line`/`pie`/`table`/`external` | |
| title | char | |
| position | JSON `{x,y,w,h}` | 12-col grid; validated bounds |
| config | JSON | project_ids, measure, group_by, filters, table columns. Validated per type |
| version | int | bumped on any `config` change; part of cache key |
| external_url | text | only for `external`; validated |
| external_header_name | char | |
| external_secret | text | **Fernet-encrypted header value**; never serialized |
| external_json_path, external_unit | char | |
| external_interval_minutes | enum 5/15/60 | |
| next_fetch_at | datetime null | |
| last_value | decimal null | last good |
| last_value_at | datetime null | |
| history | JSON | ≤48 `[ts, value]` points for the sparkline |
| last_error | JSON null | `{status, excerpt, at}`: editors only |

`config.project_ids` may reference projects an editor cannot see; they are retained on save and returned to that editor as `{restricted: true}` placeholders (no name or ID).

## DashboardDigest (`dashboard_digests`)
`dashboard` FK, `author` FK User, `frequency` (`daily`/`weekly`/`monthly`), `days_of_week` (int array), `day_of_month`, `time_of_day`, `timezone` (IANA), `subject`, `next_run_at` (UTC), `last_sent_at`, `is_active`. Max 5 per dashboard.

## DashboardDigestRecipient (`dashboard_digest_recipients`)
`digest` FK, `member` FK User null, `email` (external, validated, lower-cased) null, `unsubscribed_at` null. Check constraint: exactly one of `member`/`email`. Max 20 external per digest. Unique on (digest, member) and (digest, email).

## DashboardDigestRun (`dashboard_digest_runs`)
`digest` FK, `trigger` (`schedule`/`manual`), `recipient_count`, `sent_count`, `skipped_count`, `status`, `started_at`, `finished_at`. Satisfies FR-034 and carries no recipient addresses beyond counts.

## DashboardPublicShare (`dashboard_public_shares`)
`dashboard` FK (one active per dashboard), `anchor` (unique, unguessable), `is_active`, `generation` (int, bumped on rotate), `exposed_project_ids` (array; projects whose names may show publicly), `created_by`. State transitions: *off → on* (creates/refreshes anchor), *on → off*, *rotate* (new anchor, generation+1, embeds invalidated).

## DashboardEmbedToken (`dashboard_embed_tokens`)
`share` FK, `generation`, `expires_at` (365 d), `minted_by`, `revoked_at`. The signed token itself is not stored; this table is the audit record for FR-043 and lets "mint fresh" be listed. Validity = signature + `exp` + share state (`active` and the matching `generation`).

## DashboardWorkspaceSettings (`dashboard_workspace_settings`)
One row per workspace: `is_enabled` (the `dashboards` flag), `allow_public` (default true), `internal_sources` (array of CIDR strings, validated; loopback/link-local/metadata ranges rejected on write), `digest_sender_name`.

## DashboardActivity (`dashboard_activities`)
`dashboard` FK null (kept after delete), `actor`, `verb`, `field`, `old_value`, `new_value`, `comment`. Never stores secrets or header values.

## Not persisted (derived)
- **Cached Widget Result**: Redis only. See research R4 for the key.
- **Share state**: Redis only (`dash:share:{id}`).

## Relationships
Workspace 1—1 DashboardWorkspaceSettings; Workspace 1—* Dashboard; Dashboard 1—* DashboardMember/Widget/Digest/Activity; Dashboard 1—0..1 active PublicShare 1—* EmbedToken; Digest 1—* Recipient, Run.

## Migration
Single `makemigrations db -n dashboards` migration (next number after `0125_reset_project_deploy_board_identity`). `apps/api/migrations_lockfile.txt` is regenerated by the command and committed, never hand-edited. A second migration adds nothing else; the instance config keys are created by the existing config-sync on boot.
