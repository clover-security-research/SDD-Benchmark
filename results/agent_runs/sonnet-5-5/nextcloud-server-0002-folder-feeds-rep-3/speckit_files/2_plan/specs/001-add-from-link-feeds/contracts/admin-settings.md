# Contract: Admin settings (FR-036..038)

Section "Add from link and feeds" in the Files admin settings (`OCA\Files\Settings\AdminSettings`, `SettingsAdmin.vue`). Values persist as `files` app config keys declared in `ConfigLexicon` (see data-model.md → Settings).

| Control | Key | Validation |
|---|---|---|
| Allow add from link (master) | `feeds_allow_link` | bool |
| Allow feeds | `feeds_allow_feeds` | bool; effective only if master is on |
| Internal hosts (one per line) | `feeds_internal_hosts` | each line a hostname or `*.suffix`; no scheme/port/path; trimmed, lowercased |
| Maximum file size | `feeds_max_file_size` | 1 MiB – 50 GiB, else rejected (HTTP 400, value unchanged) |
| Daily transfer budget per person | `feeds_daily_budget` | 0 or positive |
| Minimum feed interval | `feeds_min_interval` | 1 hour – 1 week |

Writes go through `BeforeAppConfigSetListener`-style validation so out-of-range values are refused from both the UI and `occ config:app:set`. Each change emits an audit entry (key, old → new; no secrets involved). Effects: master off → UI entries hidden, API 403, jobs/triggers no-op, feeds retained (dormant, `pause_reason` unchanged); feeds off → only one-off links.

Capabilities (`OCA\Files\Capabilities`) expose `files.feeds = { link: bool, feeds: bool, minInterval: int, maxFileSize: int }` so the frontend can decide what to render.
