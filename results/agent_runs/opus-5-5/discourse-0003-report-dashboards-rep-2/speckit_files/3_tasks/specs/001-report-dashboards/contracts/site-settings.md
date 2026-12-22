# Contract: Site Settings

These settings are added to `plugins/discourse-data-explorer/config/settings.yml` under `discourse_data_explorer`. The descriptions in `server.en.yml` use sentence case.

| Setting | Type / default | Client | Notes |
|---|---|---|---|
| `data_explorer_dashboards_enabled` | bool, `false` | yes | FR-001. Hidden unless `data_explorer_enabled` is on (`depends_on`) |
| `data_explorer_dashboards_allow_public_sharing` | bool, `true` | yes | FR-044. The description says it covers share links, embeds and email-only recipients, and that **approved embedding hosts are the same hosts used for embedded comments** (Assumptions) |
| `data_explorer_dashboard_max_tiles` | integer, `24`, min 1, max 100 | yes | FR-006 |
| `data_explorer_dashboard_max_external_recipients` | integer, `10`, min 0, max 100 | yes | FR-017, per subscription |
| `data_explorer_dashboard_daily_external_recipient_cap` | integer, `50`, min 0, max 1000 | no | FR-018, per group per rolling 24 h |
| `data_explorer_dashboard_refresh_batch_size` | integer, `200`, min 10, max 2000, **hidden** | no | FR-012, per site per 15 min |
| `data_explorer_dashboard_import_max_size_kb` | integer, `1024`, min 16, max 10240, **hidden** | no | Assumptions (1 MB) |

Changing `data_explorer_dashboards_enabled` or `…_allow_public_sharing` takes effect on the next request, because every surface reads the setting directly and nothing is cached.
