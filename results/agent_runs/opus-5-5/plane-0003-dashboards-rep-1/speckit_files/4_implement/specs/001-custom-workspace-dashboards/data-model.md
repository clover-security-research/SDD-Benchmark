# Data Model: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Feature**: `001-custom-workspace-dashboards` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

## Storage conventions

- Every model lives in `apps/api/plane/db/models/dashboard.py` and is exported from `apps/api/plane/db/models/__init__.py`. Migrations go in `apps/api/plane/db/migrations/` and are generated with `uv run python manage.py makemigrations db -n workspace_dashboards`, which also rewrites `apps/api/migrations_lockfile.txt`.
- Models extend `BaseModel`, which provides a UUID `id`, audit fields, soft delete with `deleted_at`, `objects` / `all_objects`. Workspace-scoped models extend `WorkspaceBaseModel` with `project` left `NULL`.
- Table names use the `workspace_dashboard_` prefix (research R-01). Uniqueness uses partial `UniqueConstraint(condition=Q(deleted_at__isnull=True))`, as `deploy_board.py` does.
- New tables only. Nothing is backfilled.

```text
Workspace 1─┬─* WorkspaceDashboard 1─┬─* WorkspaceDashboardMember *─1 User
            │                        ├─* WorkspaceDashboardWidget 1─0..1 WorkspaceDashboardExternalState
            │                        ├─* WorkspaceDashboardDigest 1─┬─* WorkspaceDashboardDigestRecipient
            │                        │                              └─* WorkspaceDashboardDigestSendLog
            │                        └─0..1 DeployBoard (entity_name="dashboard")
            ├─0..1 WorkspaceDashboardSetting
            └─* WorkspaceDashboardActivity
```

---

## WorkspaceDashboard

Table `workspace_dashboards`. Spec entity: **Dashboard**.

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace (from base) | required |
| `name` | Char(255) | required, trimmed, 1–255 |
| `description` | Text | optional, ≤ 2000 |
| `logo_props` | JSON | optional, `{in_use: "emoji"\|"icon", emoji?: {value}, icon?: {name, color}}`, same shape as project `logo_props` |
| `owner` | FK User, `PROTECT`, `related_name="owned_workspace_dashboards"` | required. Must be an active workspace member with role ≥ MEMBER when assigned |
| `access` | Char(16) choices `private`, `specific`, `workspace` | default `private` (FR-003) |
| `saved_filters` | JSON | default `{}`. Schema in [contracts/app-api.md §Filters](./contracts/app-api.md#filters) |
| `is_public` | Bool | default `False`. Mirrors the `DeployBoard` enabled state for fast checks |
| `publication_generation` | PositiveInteger | default `1`. Bumped on rotate, public off, ownership transfer and delete (R-08) |
| `last_opened_at` | DateTime, nullable, db_index | updated at most once per 5 min per dashboard (Redis guard) |
| `sort_order` | Float | default 65535, used to order the list |

**Indexes**: `(workspace, deleted_at)`, `(workspace, owner)`, `(last_opened_at)` partial where `deleted_at IS NULL`.

**Derived rules**:
- *Can view (in app)*: the user is the owner, OR an active `WorkspaceDashboardMember`, OR `access = workspace`. In every case the user must also be an active `WorkspaceMember`. A `specific` dashboard requires a member row. A `private` dashboard requires owner or editor.
- *Can edit*: the user is the owner, or an editor whose workspace role is ≥ MEMBER *now*. That role is re-checked on every request, because a member demoted to guest loses editing.
- *Can administer* (manage members, access, public, transfer, delete): the user is the owner, or a workspace ADMIN.
- *Owner active*: a `WorkspaceMember(owner, workspace, is_active=True)` exists and `owner.is_active`.

**State transitions**:

```text
           create (owner=creator, access=private, is_public=False, gen=1)
                │
                ▼
  ┌──────── Private ◀──────▶ Specific ◀──────▶ Workspace ────────┐   (access changes: owner/admin)
  │                                                               │
  │  public on (owner/admin; instance+workspace allow) ⇒ is_public=True, DeployBoard enabled
  │  public off ⇒ is_public=False, DeployBoard.is_disabled=True, gen += 1
  │  rotate (while public) ⇒ DeployBoard.anchor = new, gen += 1
  │  transfer owner ⇒ owner=new, previous owner → editor member row, gen += 1, digests un-paused if paused for owner_inactive
  └─ delete (owner/admin) ⇒ soft delete dashboard + children, DeployBoard soft-deleted, gen += 1
```

Every transition invalidates `dash:pub:{id}` on commit and writes a `WorkspaceDashboardActivity` row.

## WorkspaceDashboardMember

Table `workspace_dashboard_members`. Spec entity: **Dashboard Member**.

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK (base) | |
| `dashboard` | FK WorkspaceDashboard, CASCADE, `related_name="members"` | |
| `member` | FK User, CASCADE | must be an active workspace member |
| `role` | Char(8) choices `editor`, `viewer` | `editor` requires workspace role ≥ MEMBER (refused for guests, FR-004). `viewer` allows any role |

**Constraints**: a unique `(dashboard, member)` where `deleted_at IS NULL` gives one active role per person (spec). The owner never has a member row. When ownership is transferred, the old owner gets an `editor` row and any row the new owner had is soft-deleted.

**Lifecycle**: removing a member soft-deletes the row. When a person leaves the workspace or is deactivated, the row is *not* deleted. Instead every permission check also requires an active `WorkspaceMember`, so access ends on the next request (FR-005) and comes back if they rejoin while still listed.

## WorkspaceDashboardWidget

Table `workspace_dashboard_widgets`. Spec entity: **Dashboard Widget**.

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK (base) | |
| `dashboard` | FK WorkspaceDashboard, CASCADE, `related_name="widgets"` | at most 24 non-deleted rows per dashboard (FR-009). Checked under `select_for_update` on the dashboard |
| `type` | Char(16) choices `number`, `bar`, `line`, `pie`, `table`, `external` | immutable after create |
| `title` | Char(255) | required |
| `position` | JSON `{x, y, w, h}` | integers. `0 ≤ x`, `x + w ≤ 12`, `2 ≤ w ≤ 12`, `2 ≤ h ≤ 12`, `y ≥ 0` |
| `display` | JSON | allow-listed keys only: `variant` (`bar`: `grouped`/`stacked`/`horizontal`; `pie`: `pie`/`donut`; `line`: `line`/`area`), `palette` (`modern`/`horizon`/`earthen`), `show_legend`, `sort` (`value_desc`/`value_asc`/`label`), `show_sparkline` (external) |
| `config` | JSON | Plane-data or external schema, below |
| `config_version` | PositiveInteger | default 1. Bumped on every `config` or `display` save and on every dashboard `saved_filters` save (FR-019) |
| `projects` | M2M Project through `WorkspaceDashboardWidgetProject` | Plane-data widgets only. Mirrors `config.project_ids` for joins and cascade cleanup |

### Plane-data `config` (types number, bar, line, pie, table)

| Key | Type | Rules |
|---|---|---|
| `project_ids` | UUID[] 1–50 | each must be an active, non-archived workspace project where **the saving user and the owner** are active members (FR-016) |
| `measure` | enum `work_item_count`, `estimate_points`, `cycle_progress` | `cycle_progress` only with `group_by = cycle` or `type = number` |
| `group_by` | enum `state`, `state_group`, `priority`, `assignee`, `label`, `cycle`, `module`, `created_date`, `completed_date`, or `null` | required for bar, line and pie; `null` for number and table. Line requires a date axis or `cycle` |
| `segment_by` | same enum minus date axes, nullable | bar and line only, must differ from `group_by` |
| `filters` | Filters object | widget-level, same schema as dashboard filters |
| `table` | `{columns: string[], sort: string, limit: ≤50}` | table only. `columns` ⊆ {`sequence_id`, `name`, `state`, `priority`, `assignees`, `due_date`, `created_at`} |

### External `config` (type external)

| Key | Type | Rules |
|---|---|---|
| `url` | string ≤ 2048 | `http`/`https` only, no userinfo, host required (FR-026). Destination checked per FR-027 on save |
| `header_name` | string ≤ 128, nullable | RFC 7230 token. The names `host`, `content-length`, `transfer-encoding`, `connection` and `cookie` are refused |
| `json_path` | string ≤ 256 | grammar `$(.key|[index])+` (R-10) |
| `unit` | string ≤ 16 | optional |
| `refresh_minutes` | int ∈ {5, 15, 60} | |

Secret fields are stored outside `config` so that serializers cannot leak them by accident:

| Field | Type | Rules |
|---|---|---|
| `header_value_encrypted` | Text, nullable | Fernet ciphertext (R-10). Never serialized |
| `header_origin` | Char(512), nullable | `scheme://host:port` of `url` when the header was stored |
| `credentials_needed` | Bool | default False. Set on duplicate, or when the origin changes without a new value (FR-013, FR-025) |

**Validation (write-only header protocol)**:
- Input may carry `header_value` (replace the secret and set `header_origin` to the origin of the new URL), or `clear_header_value: true` (remove it). If it carries neither, the secret is kept.
- If the new URL's origin ≠ `header_origin` and no `header_value` is supplied, the ciphertext and origin are set to NULL. If `header_name` is set, `credentials_needed` becomes True.
- Output carries only `header_name`, `has_header_value` and `credentials_needed`.

## WorkspaceDashboardWidgetProject

Table `workspace_dashboard_widget_projects`. A through table with `widget`, `project` and a unique `(widget, project)` where not deleted. Querying "widgets that use project P" lets the widget show "Some projects are no longer available" when a project is archived or deleted (edge case).

## WorkspaceDashboardExternalState

Table `workspace_dashboard_external_states`. Part of **Dashboard Widget** (external state).

| Field | Type | Rules |
|---|---|---|
| `widget` | OneToOne WorkspaceDashboardWidget, CASCADE | type `external` only |
| `last_value` | Decimal(30, 10), nullable | last successful value |
| `last_success_at` | DateTime, nullable | |
| `history` | JSON list of `[iso_ts, value]` | ≤ 288 entries (FIFO) |
| `last_attempt_at` | DateTime, nullable | |
| `last_error_status` | Char(32), nullable | HTTP status or class: `timeout`, `blocked_destination`, `too_large`, `not_json`, `path_not_numeric`, `too_many_redirects`, `network` |
| `last_error_excerpt` | Char(512), nullable | owners and editors only (FR-032). Cleared on success |
| `next_fetch_at` | DateTime, db_index | `last_attempt_at + refresh_minutes` |

**Display state** (computed): `disabled` (instance kill switch) → `credentials_needed` → `no_data` (no `last_success_at`) → `stale` (the last attempt failed) → `ok`.

## WorkspaceDashboardDigest

Table `workspace_dashboard_digests`. Spec entity: **Dashboard Digest**.

| Field | Type | Rules |
|---|---|---|
| `workspace`, `dashboard` | FK | ≤ 5 non-deleted per dashboard (FR-034) |
| `subject` | Char(200) | required, no `\r` or `\n` (FR-040) |
| `frequency` | Char(8) choices `daily`, `weekly`, `monthly` | |
| `weekdays` | JSON int[] (0=Mon…6=Sun) | weekly only, 1–7 distinct values |
| `day_of_month` | SmallInt 1–31 | monthly only. Clamped to month end at runtime |
| `send_time` | Time (minute precision) | local wall-clock time |
| `timezone` | Char(64) | must be a valid key in `zoneinfo.available_timezones()` |
| `next_run_at` | DateTime (UTC), db_index | recomputed on save and after each dispatch (R-11) |
| `last_sent_at` | DateTime, nullable | |
| `is_paused` | Bool | default False |
| `pause_reason` | Char(32) choices `owner_inactive`, `feature_disabled`, nullable | |

`created_by` from the base model is the spec's **creator**.

**State transitions**: `active —(owner leaves | flag off, detected at dispatch)→ paused(reason)`, then `paused —(ownership transferred to an active member | flag on)→ active`, which recomputes `next_run_at` from now with no catch-up sends. Delete is a soft delete.

## WorkspaceDashboardDigestRecipient

Table `workspace_dashboard_digest_recipients`. Spec entity: **Digest Recipient Subscription**.

| Field | Type | Rules |
|---|---|---|
| `digest` | FK, CASCADE, `related_name="recipients"` | |
| `kind` | Char(8) choices `member`, `external` | |
| `member` | FK User, nullable | required when `kind = member`. Must be an active workspace member when added. Skipped at send time if no longer active (US5-6) |
| `email` | EmailField(254), nullable | required when `kind = external`. Lower-cased, validated by `django.core.validators.validate_email`. ≤ 20 external per digest |
| `unsubscribe_nonce` | Char(64) | random `secrets.token_hex(32)` set on create. Unsubscribe tokens are derived from it (R-11, [contracts/tokens.md](./contracts/tokens.md)); regenerating it invalidates earlier links |
| `unsubscribed_at` | DateTime, nullable | |
| `resubscribed_notice_pending` | Bool | default False. Cleared after the next send |

**Constraints**: unique `(digest, member)` and `(digest, email)` where not deleted.

**Unsubscribe rules**:
- Adding a recipient whose row has `unsubscribed_at` is refused with 409 `RECIPIENT_UNSUBSCRIBED` unless `resubscribe: true` is passed. A resubscribe clears `unsubscribed_at` and sets `resubscribed_notice_pending`.
- The token is `"{recipient_id}.{HMAC-SHA256(SECRET_KEY-derived key, recipient_id:nonce)}"`. It can be regenerated for every email without storing it, cannot be guessed, and only ever identifies this one recipient row (edge case "Unsubscribe link reused or forwarded").

## WorkspaceDashboardDigestSendLog

Table `workspace_dashboard_digest_send_logs`. FR-042.

| Field | Type |
|---|---|
| `digest` | FK |
| `trigger` | `scheduled` / `manual` |
| `sent_by` | FK User, nullable (manual only) |
| `recipient_count`, `delivered_count`, `skipped_count`, `failed_count` | PositiveInteger |
| `outcome` | `sent` / `partial` / `failed` / `paused` |
| `error_class` | Char(64), nullable |

No email addresses are stored.

## DeployBoard (existing, extended)

`apps/api/plane/db/models/deploy_board.py`. Spec entity: **Public Publication**.

- Add `("dashboard", "Dashboard")` to `TYPE_CHOICES`. This is a choices-only migration.
- For dashboards: `entity_name="dashboard"`, `entity_identifier=dashboard.id`, `workspace=dashboard.workspace`, `project=NULL`.
- `anchor` is rotated in place on *Rotate link*. `is_disabled` is the off switch. The generation lives on `WorkspaceDashboard.publication_generation`.
- The comments, reactions, votes and intake fields are unused for dashboards and stay at their defaults.

## Embed Code (not stored)

Spec entity: **Embed Code**. A signed token, `TimestampSigner(salt="plane.dashboards.embed").sign_object({"d": "<dashboard uuid>", "g": <generation>})`, valid for 365 days. It is valid only while `g == publication_generation` and the cached public status is `live` (R-08). See [contracts/tokens.md](./contracts/tokens.md).

## WorkspaceDashboardSetting

Table `workspace_dashboard_settings`. Spec entity: **Workspace Dashboard Settings**, plus the feature flag.

| Field | Type | Rules |
|---|---|---|
| `workspace` | OneToOne Workspace | created lazily |
| `is_enabled` | Bool, nullable | the `dashboards` feature flag. NULL means the instance default `DASHBOARDS_ENABLED_BY_DEFAULT` (R-02). Writable only by the management command |
| `allow_public_dashboards` | Bool | default True (FR-043, FR-053). Turning it off invalidates the public status of every dashboard in the workspace |
| `digest_sender_name` | Char(64), nullable | no `\r`, `\n`, `<`, `>` or `"`. Fallback "Plane" |
| `internal_sources` | JSON list of `{kind: "cidr"\|"host", value}` | ≤ 50 entries. A CIDR must parse with `ip_network(strict=False)` and must not overlap loopback, link-local, IPv4-mapped or unspecified space (FR-029). Hosts must be valid DNS names. Editable only when instance `DASHBOARDS_ALLOW_INTERNAL_SOURCES = 1` |

## WorkspaceDashboardActivity

Table `workspace_dashboard_activities`. FR-054 (research R-15).

| Field | Type |
|---|---|
| `workspace` | FK (base) |
| `dashboard` | FK, nullable, `SET_NULL` (survives hard delete) |
| `dashboard_name` | Char(255), a snapshot |
| `actor` | FK User, nullable |
| `verb` | Char(64), choices listed in R-15 |
| `old_value`, `new_value` | Char(255), nullable: role names, access levels, the user display name for member and ownership events, CIDR or host for internal sources. Never URLs or secrets |

Ordering is `-created_at`, with an index `(workspace, created_at)`.

## Instance configuration (existing mechanism)

New keys go in `apps/api/plane/utils/instance_config_variables/core.py` (category `DASHBOARDS`) and are read with `get_configuration_value`. Details are in [contracts/settings.md](./contracts/settings.md).

| Key | Default | Meaning |
|---|---|---|
| `DASHBOARDS_ENABLED_BY_DEFAULT` | `"1"` | default when a workspace has no explicit flag |
| `DASHBOARDS_PUBLIC_ENABLED` | `"1"` | *Enable public dashboards* |
| `DASHBOARDS_EXTERNAL_METRICS_ENABLED` | `"1"` | *Enable external metric widgets* |
| `DASHBOARDS_ALLOW_INTERNAL_SOURCES` | `"0"` | *Allow workspace internal sources* |

## Ephemeral state (Redis, not tables)

Spec entity: **Computed Widget Result**.

| Key | Value | TTL | Purpose |
|---|---|---|---|
| `dash:res:{widget_id}:{config_version}:{filters_hash}:{surface}:{scope_fp}` | result JSON | 600 s | FR-018. One result per visibility scope (R-07) |
| `dash:lock:{res_key}` | `1` | 30 s | single flight |
| `dash:scopes:{dashboard_id}` | ZSET scope_fp → score (recent opens). Hash `dash:scope_rep:{dashboard_id}` scope_fp → user_id | 7 d | warm-up targets |
| `dash:pub:{dashboard_id}` | `{anchor, generation, live}` | 60 s | revocation status (R-08) |
| `dash:sendnow:{digest_id}` | counter | 3600 s | Send-now limit (FR-038) |
| `dash:opened:{dashboard_id}` | `1` | 300 s | throttles `last_opened_at` writes |
