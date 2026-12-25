# Data Model: Workspace Dashboards

All models extend `WorkspaceBaseModel`/`BaseModel` (soft delete, audit columns, UUID pk). One additive migration in the `db` app. Tables are prefixed `workspace_dashboard*` (legacy `DeprecatedDashboard*` unchanged).

## WorkspaceDashboard (`workspace_dashboards`)
| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | |
| name / description / icon_prop | char(255) / text / JSON | FR-001 |
| owner | FK User | must be workspace admin/member (FR-002) |
| access | char: `private` \| `specific` \| `workspace` | default `private` |
| layout_version | int | bumped on layout/widget change; part of public payload key |
| saved_filters | JSON | date range, priority, label, assignee; owner-saved defaults only |
| is_public | bool | default false |
| public_anchor | char unique | random; regenerated on rotation |
| share_generation | int | starts 1; +1 on rotation/off→on; embed tokens carry it |
| public_enabled_by / public_enabled_at | FK User / datetime | audit |
| last_opened_at | datetime null | debounced; drives refresher (7-day window) |

Constraints: widgets ≤ 24 (enforced in service under row lock). Unique active `(workspace, public_anchor)`.

## WorkspaceDashboardMember (`workspace_dashboard_members`)
`dashboard` FK, `member` FK User, `role` (`editor` \| `viewer`). Unique `(dashboard, member)` while not deleted. Editors must be workspace admin/member; viewers may be guests. Owner is implicit (not a row).

## WorkspaceDashboardWidget (`workspace_dashboard_widgets`)
| Field | Type | Notes |
|---|---|---|
| dashboard | FK | |
| type | `number` \| `bar` \| `line` \| `pie` \| `donut` \| `table` \| `external` | |
| title | char | |
| config | JSON | Plane-data: `projects[]`, `measure` (count/estimate_points/cycle_progress), `group_by`, `filters`, `columns`(table), `limit≤50`. Validated per type. |
| position | JSON `{x,y,w,h}` | 12-col grid, w≤12 |
| version | int | optimistic concurrency + cache key |
| external_url | char(1024) | external only; **never** serialised to non-editors |
| external_json_path | char | external only; same |
| external_header_name | char | external only; same |
| external_header_value_enc | binary/text | encrypted; write-only |
| external_header_host | char | host the secret is bound to (FR-021) |
| unit / refresh_interval_min | char / smallint (5, 15, 60) | unit is public |
| last_value | decimal null | |
| last_history | JSON (≤ 48 `[ts,value]`) | sparkline |
| last_fetched_at / last_success_at | datetime | |
| last_error | JSON `{status, excerpt}` | excerpt ≤ 1 KB, secrets redacted; editors only |

Validation: project ids must be in the workspace; a save by an editor may only add/keep projects the editor belongs to; hidden projects already on the widget are preserved server-side (placeholders) (R12). External type requires instance toggle on; URL validated per FR-022; changing host clears `external_header_value_enc` unless a new value is supplied.

## WorkspaceDashboardDigest (`workspace_dashboard_digests`)
`dashboard` FK, `author` FK User, `frequency` (`daily`/`weekly`/`monthly`), `weekdays` int[] (weekly), `day_of_month` (1–31), `send_time` time, `timezone` char (IANA), `subject` char, `is_paused` bool (owner lost membership), `last_sent_at`. Limit 5 active per dashboard.

## WorkspaceDashboardDigestRecipient (`workspace_dashboard_digest_recipients`)
`digest` FK, `user` FK null (member recipient), `email` char (lower-cased; for externals; members resolved from user), `is_external` bool, `unsubscribe_token` char unique, `unsubscribed_at` null. Unique `(digest, lower(email))`; externals ≤ 20 per digest; de-duplicated across members/externals.

## WorkspaceDashboardDigestLog (`workspace_dashboard_digest_logs`)
`digest` FK, `recipient` FK null, `trigger` (`schedule`/`manual`), `scheduled_for` datetime, `status` (`sent`/`failed`/`skipped`), `recipient_count` (for the aggregate record), `error` text. Unique `(digest, recipient, scheduled_for)` ⇒ idempotent dispatch.

## WorkspaceDashboardSettings (`workspace_dashboard_settings`)
`workspace` OneToOne, `is_enabled` bool (rollout flag, default false), `allow_public` bool (default true), `digest_sender_name` char, `internal_sources` JSON list of CIDR/host entries (ignored on multi-tenant; link-local/metadata entries rejected).

## WorkspaceDashboardActivity (`workspace_dashboard_activity`)
`workspace`, `dashboard` (null-able after delete, plus `dashboard_name`), `actor`, `action` (created, deleted, access_changed, owner_transferred, public_on/off, link_rotated, digest_sent …), `metadata` JSON (e.g. digest id, trigger, recipient count). Feeds FR-040.

## Non-persistent: Widget Result (Redis)
Key `dash:res:{widget_id}:{widget_version}:{sha256(sorted visible project ids)}:{filters_hash}` → `{series, computed_at, no_data}`; TTL 10 min. Public/share state keys: `dash:share:{dashboard_id}` (TTL 60 s), `dash:pub:{dashboard_id}:{generation}:{layout_version}`.

## State transitions
- Public: `off → on` (confirmation lists owner's projects; generation set) → `rotate` (generation+1, anchor regenerated) → `off` (cache state flipped immediately; ≤ 60 s worst case). Auto-off conditions: dashboard delete, owner removed, workspace `allow_public` false, instance toggle off.
- Digest: `active ⇄ paused` (paused when author/owner deactivated; resumes after ownership transfer); recipient `subscribed → unsubscribed` (one-way via link).
- External widget: `unconfigured → ok ⇄ stale (last_error set)`; `disabled` when instance toggle off.
