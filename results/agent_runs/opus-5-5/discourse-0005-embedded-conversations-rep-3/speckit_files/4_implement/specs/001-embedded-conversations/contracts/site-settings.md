# Contract: Site settings and staff action types

## Site settings (`config/site_settings.yml`, `embedding:` section, `area: "embedding"`)

| Setting | Type | Default | Limits | Client | Notes |
|---------|------|---------|--------|--------|-------|
| `embed_conversations_enabled` | bool | `false` | — | yes | Master switch (FR-001). Admin-only, as are all settings |
| `embed_reader_token_max_age_hours` | integer | `24` | min 1, max 168 | no | FR-004 |
| `embed_feed_poll_minutes` | integer | `15` | min 5, max 1440 | no | FR-035 |
| `embed_comment_box_min_trust_level` | enum `TrustLevelSetting` | `0` | 0–4 | no | FR-015 |
| `embed_reader_sessions_per_minute_per_ip` | integer | `30` | min 1 | hidden | R14 |
| `embed_reader_sessions_per_minute_per_host` | integer | `1200` | min 1 | hidden | R14 |
| `embed_reader_accounts_per_hour_per_host` | integer | `60` | min 1 | hidden | R14 |
| `embed_reader_accounts_per_hour_per_ip` | integer | `5` | min 1 | hidden | R14 |

Each setting gets a sentence-case description in `config/locales/server.en.yml` under `site_settings.*`.

## Staff action log types (`UserHistory.actions`)

`embed_host_team_changed`, `embed_host_key_rotated`, `embed_host_settings_changed`, `embed_commenter_list_downloaded`. Their ids are appended after the current maximum, and they are added to `UserHistory.staff_actions`. Client labels go in `js.admin.logs.staff_actions.actions.*`. See [data-model.md §7](../data-model.md#7-staff-action-log-existing-user_histories) for payloads.

## Problem check

`ProblemCheck::EmbeddableHostsWithoutTeam`: shows a warning with a link to `/admin/customize/embedding` when the flag is on and any host has no team (FR-044).
