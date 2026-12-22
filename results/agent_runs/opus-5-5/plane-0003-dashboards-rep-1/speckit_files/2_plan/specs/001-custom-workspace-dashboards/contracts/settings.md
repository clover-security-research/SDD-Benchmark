# Contract: Instance & Workspace Settings, Feature Flag, Background Jobs

## Instance configuration keys (FR-029, FR-033, FR-043, FR-053)

The keys are declared in `apps/api/plane/utils/instance_config_variables/core.py` as `dashboards_config_variables` and added to `core_config_variables`. `configure_instance` seeds them, and they are read with `plane.license.utils.instance_value.get_configuration_value`. Instance admins edit them in `apps/admin` on a new page, `(all)/(dashboard)/dashboards/page.tsx` + `form.tsx`, which calls the existing `PATCH /api/instances/configurations/`.

| Key | Env default | Admin label | Effect when changed |
|---|---|---|---|
| `DASHBOARDS_PUBLIC_ENABLED` | `"1"` | Enable public dashboards | `"0"`: the public status of every dashboard becomes non-live within 60 s, and turning public access on returns `403 PUBLIC_NOT_ALLOWED` |
| `DASHBOARDS_EXTERNAL_METRICS_ENABLED` | `"1"` | Enable external metric widgets | `"0"`: the scheduler and test-connection stop fetching, new external widgets are refused, and existing ones render `disabled` |
| `DASHBOARDS_ALLOW_INTERNAL_SOURCES` | `"0"` | Allow workspace internal sources | `"0"`: stored workspace internal sources are ignored when fetching, but kept, and the settings field is read-only |
| `DASHBOARDS_ENABLED_BY_DEFAULT` | `"1"` | *(not shown in UI; operator env)* | Default value of the workspace flag when it is unset |

All four keys are `is_encrypted: False`. Their TypeScript types go in `packages/types/src/instance/dashboards.ts` (`TInstanceDashboardsConfigurationKeys`), unioned into `TInstanceConfigurationKeys`.

## Workspace feature flag (FR-052)

- **Storage**: `WorkspaceDashboardSetting.is_enabled`, where NULL means use the instance default.
- **Operator command**: `uv run python manage.py dashboards_feature --workspace <slug> (--enable | --disable | --reset)`. The command writes the flag, invalidates `dash:pub:*` for that workspace, and un-pauses or pauses digests the next time they are dispatched.
- **Exposure**: the workspace serializer gets `dashboards_enabled: bool`.
- **Effect when off**:
  - Every in-app dashboards endpoint returns 404 `feature_disabled`.
  - Public and embed requests return the uniform 404.
  - Digest dispatch pauses with `feature_disabled`.
  - Warm-up and external fetches skip the workspace.
  - The sidebar item is hidden.

## Server settings (env, `apps/api/plane/settings/common.py`)

| Setting | Default |
|---|---|
| `DASHBOARDS_PUBLIC_THROTTLE_RATE` | `120/minute` |
| `DASHBOARDS_TEST_CONNECTION_USER_RATE` | `10/minute` |
| `DASHBOARDS_TEST_CONNECTION_WORKSPACE_RATE` | `60/minute` |
| `DASHBOARDS_SEND_NOW_PER_HOUR` | `5` |
| `DASHBOARDS_RESULT_TTL_SECONDS` | `600` |
| `DASHBOARDS_PUBLIC_STATUS_TTL_SECONDS` | `60` (MUST be ≤ 60 to meet FR-049) |

These are documented in `apps/api/.env.example`.

## Celery beat entries (`apps/api/plane/celery.py`)

| Name | Task | Schedule |
|---|---|---|
| `dashboards-dispatch-digests` | `plane.bgtasks.dashboard_digest_task.dispatch_due_digests` | every minute |
| `dashboards-dispatch-external-metrics` | `plane.bgtasks.dashboard_external_task.dispatch_due_external_metrics` | every minute |
| `dashboards-warm-results` | `plane.bgtasks.dashboard_refresh_task.warm_recent_dashboards` | every 10 minutes |

Every task checks the workspace flag and owner state before doing work, and logs IDs and counts only, never addresses, URLs or secrets.

## Email template contract

The templates are `apps/api/templates/emails/dashboards/digest.html` and `digest.txt`.

**Context**:
- `workspace_name`
- `dashboard_name`
- `dashboard_url` (in-app)
- `sender_name`
- `widgets: [{title, image_cid, key_number?, unit?, row_count?, stale_since?}]`
- `has_csv_attachments: bool`
- `resubscribed_notice: bool`
- `unsubscribe_url`

**Forbidden in the context**: work-item names, comments, user names or emails other than the recipient's own `To:` header, URLs of external sources, and error excerpts (FR-037).

The email footer states which workspace and dashboard sent the digest, and includes the unsubscribe link.
