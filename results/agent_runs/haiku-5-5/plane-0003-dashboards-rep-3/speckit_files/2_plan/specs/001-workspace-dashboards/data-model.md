# Data Model: Workspace Dashboards

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from the spec's Key Entities section. Models follow the repo's conventions: a `BaseModel` (UUID `id`, `created_at`, `updated_at`, `created_by`) or `WorkspaceBaseModel` (adds `workspace` FK). Models live in `apps/api/plane/db/models/dashboard.py` and are exported from `plane/db/models/__init__.py`. The migration is generated with `makemigrations db -n dashboards`.

Table names use the `dashboard_` prefix.

---

## 1. Entity relationships

```text
Workspace 1─* Dashboard 1─* DashboardWidget
                │       1─* DashboardShare (user, role: editor|viewer)
                │       1─* DashboardDigest 1─* DashboardDigestRecipient
                │       1─* DashboardMetricSample (external metric widgets only)
Workspace 1─1 WorkspaceDashboardSettings
```

---

## 2. Entities

### 2.1 Dashboard

Table `dashboard_dashboards`. `WorkspaceBaseModel`.

| Field | Type | Rules |
|-------|------|-------|
| `name` | varchar(120) | required |
| `description` | text | optional, may be blank |
| `icon` | varchar(64) | optional emoji or icon key |
| `owner` | FK user | required; changes only through transfer (FR-002) |
| `access` | enum `private` \| `specific` \| `workspace` | default `private` (FR-003) |
| `layout_columns` | smallint | fixed at 12 (FR-005); kept as a column so the rule can be checked |
| `filter_defaults` | JSON | `{date_range, priority[], label_ids[], assignee_ids[]}`; only owner/editor may save (FR-006) |
| `public_enabled` | bool | default false |
| `public_epoch` | int | default 0; incremented on rotate, public on, and public off (research R4) |
| `is_deleted` | — | soft delete via `BaseModel` `deleted_at`; deleting is an owner/admin action (FR-044 records it) |

Constraints and indexes:
- `(workspace, owner)`, `(workspace, access)`.
- Service-level: `public_enabled` may be set only if the instance switch and `WorkspaceDashboardSettings.public_dashboards_allowed` are both true (FR-033, FR-045, FR-046).

Derived: `widget_count` (≤ 24, FR-005) computed from child rows.

### 2.2 DashboardShare

Table `dashboard_shares`. `WorkspaceBaseModel`. Unique `(dashboard, user)`.

| Field | Type | Rules |
|-------|------|-------|
| `dashboard` | FK Dashboard | `on_delete=CASCADE` |
| `user` | FK user | a workspace member or guest for viewers; workspace admin or member for editors (FR-004) |
| `role` | enum `editor` \| `viewer` | |

Rules:
- Owner is never a share row (owner is `Dashboard.owner`).
- Viewers with `access = specific` see the dashboard. With `access = workspace`, everyone in the workspace can view, so viewer rows are optional. With `access = private`, only owner and editors have access.
- Removing a share takes effect on the next request (FR-043). No cached session on the server.

### 2.3 DashboardWidget

Table `dashboard_widgets`. `WorkspaceBaseModel`. Index `(dashboard, position)`.

| Field | Type | Rules |
|-------|------|-------|
| `dashboard` | FK Dashboard | `on_delete=CASCADE` |
| `widget_type` | enum `number` \| `bar` \| `line` \| `pie` \| `table` \| `external_metric` | FR-010, FR-016 |
| `title` | varchar(120) | required |
| `layout` | JSON `{x, y, w, h}` | 12-column grid: `0 ≤ x`, `x + w ≤ 12`, `w ≥ 1`, `h ≥ 1` |
| `config` | JSON | Plane-data: `{project_ids[], measure, group_by, widget_filters, table_columns[]}`; external: see 2.3.1 |
| `revision` | int | starts at 1; +1 on each save (research R11, R3 cache key) |
| `last_updated_by` | FK user | for the conflict notice (R11) |

Plane-data `config` rules (FR-011, FR-012):
- `project_ids`: at least one; each must be a project the dashboard owner is an active member of at save time. Stored as ids. Archived or deleted projects remain in the list but are excluded from results with an editor notice (edge case).
- `measure` ∈ `work_item_count` | `estimate_points` | `cycle_progress`.
- `group_by` ∈ `state` | `state_group` | `priority` | `assignee` | `label` | `cycle` | `module` | `created_date` | `completed_date`. Bar, line and pie use it as the x-axis or slice dimension; number ignores it.
- `table_columns`: subset of an allowlist (`id`, `title`, `state`, `assignee`, `priority`, `due_date`, `created_at`, `completed_at`, `labels`); table result capped at 50 rows (FR-010).

Limits: at most 24 widgets per dashboard (FR-005, refused with a message beyond that).

#### 2.3.1 External metric config

`config` for `widget_type = external_metric`:

| Key | Type | Rules |
|-----|------|-------|
| `url` | string | http or https only; not localhost; checked on save and on every redirect (FR-019) |
| `header_name` | string, optional | |
| `header_value_ciphertext` | string, optional | Fernet ciphertext (research R6); never serialized to viewers (FR-024) |
| `json_path` | string | dotted/bracket path to a number |
| `unit` | string, optional | |
| `refresh_minutes` | enum `5` \| `15` \| `60` | FR-016 |
| `last_good_value` | number, nullable | kept on failure (FR-022) |
| `last_good_at` | datetime, nullable | |
| `last_error` | object, nullable | `{status_code, message, response_excerpt (≤ 4 KB), at}` |
| `next_fetch_at` | datetime | drives `dispatch_due_metric_fetches` |

Keeping `next_fetch_at`, `last_good_*` and `last_error` in `config` avoids a join on every widget read. `config` for external metrics is not returned to viewers in full (serializer split, FR-024).

### 2.4 DashboardMetricSample

Table `dashboard_metric_samples`. Index `(widget, fetched_at)`.

| Field | Type | Rules |
|-------|------|-------|
| `widget` | FK DashboardWidget | `on_delete=CASCADE` |
| `fetched_at` | datetime | |
| `status` | enum `ok` \| `error` | |
| `value` | number, nullable | set when `ok` |
| `status_code` | int, nullable | |
| `response_excerpt` | text, nullable | ≤ 4 KB, set when `error` |

Retention: 7 days (FR-023), pruned daily by `prune_metric_samples`. Sparkline query: last 7 days, `ok` only, capped at 200 points.

### 2.5 DashboardDigest

Table `dashboard_digests`. `WorkspaceBaseModel`. Max 5 per dashboard (FR-025), enforced under a row lock on the dashboard.

| Field | Type | Rules |
|-------|------|-------|
| `dashboard` | FK Dashboard | |
| `subject` | varchar(200) | default `"{dashboard name} – {send date}"` (Assumptions) |
| `frequency` | enum `daily` \| `weekly` \| `monthly` | FR-025 |
| `weekdays` | smallint[] | for weekly: 0 (Mon) to 6 (Sun), at least one |
| `day_of_month` | smallint | for monthly: 1 to 28 |
| `local_time` | time | e.g. `08:00` |
| `time_zone` | varchar(64) | IANA name, validated with `zoneinfo` |
| `enabled` | bool | default true |
| `next_run_at` | datetime (UTC) | computed from schedule (research R7); advanced in the dispatch transaction |
| `last_run_at` | datetime, nullable | |
| `last_run_status` | enum `sent` \| `skipped_no_widgets` \| `failed` \| null | edge case "no widgets" |
| `last_manual_send_at` | datetime, nullable | rate limit one per 5 minutes (FR-029) |

Rules:
- Recipients: at most 20 external addresses (FR-026). Workspace members are selected from a picker.
- A dashboard with no widgets is not sent. The owner is shown the reason in digest settings (edge case).
- If the owner has lost access to the dashboard or is no longer in the workspace, `enabled` is effectively false until ownership is transferred (Assumptions, owner removed). Implemented as a check in dispatch, not by flipping `enabled`.

State: `enabled` true/false; `next_run_at` advances after each scheduled dispatch.

### 2.6 DashboardDigestRecipient

Table `dashboard_digest_recipients`. Unique `(digest, email)`.

| Field | Type | Rules |
|-------|------|-------|
| `digest` | FK DashboardDigest | `on_delete=CASCADE` |
| `member` | FK user, nullable | set for workspace members |
| `email` | email | always set; for members, copied from the user at add time |
| `is_external` | bool | true for non-member addresses; max 20 per digest |
| `unsubscribed_at` | datetime, nullable | per-recipient, per-digest (FR-030) |
| `unsubscribe_token_hash` | char(64) | SHA-256 of a random token; the email carries the raw token |
| `bounced_at` | datetime, nullable | set by the mail backend bounce hook if available; otherwise unused (edge case) |

Rules:
- Unsubscribing removes that recipient from that digest only (FR-030). Other digests and other recipients are unaffected.
- A recipient with `unsubscribed_at` or `bounced_at` is skipped on later runs.

### 2.7 WorkspaceDashboardSettings

Table `dashboard_workspace_settings`. One row per workspace (`OneToOne` to Workspace), created lazily.

| Field | Type | Rules |
|-------|------|-------|
| `workspace` | OneToOne Workspace | |
| `is_enabled` | bool | the `dashboards` feature flag; default false (FR-047) |
| `internal_sources` | JSON list | hosts or CIDR ranges allowed for external metrics (FR-020); admin-only |
| `digest_sender_name` | varchar(120) | default workspace name (FR-031) |
| `public_dashboards_allowed` | bool | default true (FR-046) |

### 2.8 DashboardActivity (only if the existing activity model cannot take these entries)

Table `dashboard_activities`. Fields: `workspace`, `dashboard`, `digest` (nullable), `verb` (created, deleted, shared, unshared, public_on, public_off, rotated, digest_sent, digest_created, digest_deleted), `trigger` (scheduled | manual | null), `recipient_count` (nullable), `actor` (nullable for scheduled runs), `created_at`. No recipient addresses (Assumptions, activity). Decision R12 says to check the existing activity model first.

---

## 3. Validation rules (cross-entity)

| Rule | Source | Enforced in |
|------|--------|-------------|
| At most 24 widgets per dashboard | FR-005 | service, under row lock on dashboard |
| Widget grid inside 12 columns | FR-005 | serializer validation |
| At most 5 digests per dashboard | FR-025 | service, under row lock on dashboard |
| At most 20 external recipients per digest | FR-026 | serializer and service |
| Manual send at most once per 5 min per digest | FR-029 | service, using `last_manual_send_at` and cache lock |
| External URL: http/https, no localhost, internal-source rule | FR-019, FR-020 | service on save and on each redirect |
| Header value never returned to viewers | FR-024 | serializer split |
| Public and embed responses: no titles, comments, emails | FR-036, SC-006 | public serializers (see contracts/public-and-embed.md) |
| Public enable allowed only if instance and workspace allow it | FR-033, FR-045, FR-046 | service |
| Digest does not carry share rows or public state on duplicate | FR-007 | duplicate service |

---

## 4. State transitions

### 4.1 Public access (`Dashboard.public_enabled`, `public_epoch`)

```text
off  --enable (allowed)-->   on,  epoch+1   (old embeds stay dead)
on   --rotate-->             on,  epoch+1   (all old links and embeds dead)
on   --disable-->            off, epoch+1   (all links and embeds dead at once)
off  --rotate-->             not offered
```

### 4.2 Digest (`DashboardDigest.enabled`, `next_run_at`)

```text
created (enabled, next_run_at computed) --due--> dispatched (next_run_at advanced in same txn)
                                              --> sent | skipped_no_widgets | failed (last_run_status)
enabled --owner/admin disables--> disabled (no dispatch)
enabled --owner lost (removed/left, no transfer)--> dispatch refuses; admins notified
```

### 4.3 External metric widget

```text
configured (next_fetch_at set) --fetch ok-->    last_good updated; sample ok
                              --fetch fails--> last_good kept; last_error set; sample error; warning badge
last_error set --next fetch ok--> last_error cleared
```

### 4.4 Digest recipient

```text
active --unsubscribe link--> unsubscribed (this digest only)
active --bounce-->           bounced (skipped on later runs)
```

---

## 5. Indexes and retention summary

| Table | Index | Reason |
|-------|-------|--------|
| dashboard_dashboards | (workspace, owner), (workspace, access) | list and access filter |
| dashboard_widgets | (dashboard, position) | grid load |
| dashboard_shares | unique (dashboard, user) | access check |
| dashboard_digests | (enabled, next_run_at) | minute dispatcher |
| dashboard_metric_samples | (widget, fetched_at) | sparkline; prune |
| dashboard_digest_recipients | unique (digest, email) | dedupe; unsubscribe lookup on `unsubscribe_token_hash` |

Retention: metric samples 7 days; digest artifacts (PNG/CSV in S3) follow the existing exporter expiry pattern (decided without clarification: 30 days).
