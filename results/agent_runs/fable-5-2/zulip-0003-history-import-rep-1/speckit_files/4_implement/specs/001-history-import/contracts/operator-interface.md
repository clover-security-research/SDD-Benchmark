# Contract: Operator Interface

**Feature**: `001-history-import`

## Settings (`/etc/zulip/settings.py`)

Documented in `zproject/prod_settings_template.py` and
`docs/production/settings.md`; defaults in `zproject/default_settings.py`.
The table is in [../data-model.md](../data-model.md#server-settings-not-database).

## Outgoing requests

History Import makes no outgoing request except through the server's
outgoing proxy. To let imports fetch files from an internal file store,
operators use the existing `[http_proxy]` `allow_addresses` / `allow_ranges`
keys in `/etc/zulip/zulip.conf`, as for outgoing webhooks. There is no
organization-level or per-import override. If the outgoing proxy has been
disabled, imports fail with `failure_code` `outgoing_proxy_required`.

## Processes

| Process | Where configured | Purpose |
|---------|------------------|---------|
| `history_import` queue worker | `puppet/zulip/manifests/app_frontend_base.pp`; process count through the existing per-queue worker count setting | Executes runs. |
| `start_scheduled_history_imports` | `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` | Starts due imports, fails stalled runs, removes expired secrets and uploads. |

## Management commands

| Command | Purpose |
|---------|---------|
| `./manage.py start_scheduled_history_imports` | The loop above. |
| `./manage.py history_import_info -r <realm> [--import-id N] [--message-id M]` | Show an import's status and summary, or which import created a given message (FR-045). Prints no secrets. |
| `./manage.py history_import_stats [--weeks N]` | Imports started and completed per week, run durations, messages imported, failure reasons (FR-057). |

## Logs

Logger `zulip.history_import`, written to `history_import.log`: phase
timings, converter warnings, per-file download failures as host and status.
Credentials and link query strings are never logged.
