# Contract: Operator interface

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `HISTORY_IMPORT_ENABLED` | on for Zulip Cloud, off for self-hosted | Turns the feature on |
| `HISTORY_IMPORT_REALM_ALLOWLIST` | `None` | If set, only these subdomains; temporary, for the rollout |
| `HISTORY_IMPORT_TEAMS_CREDENTIAL_HOSTS` | `[]` | Additional exact hosts allowed to receive Teams credentials over `https`. A system check requires it to be empty on Zulip Cloud |
| `HISTORY_IMPORT_PROCESSES` | `4` | Rendering and download processes per run |
| `MAX_WEB_DATA_IMPORT_SIZE_MB` (existing) | `0` | Upload limit; `0` disables uploads but not links |
| `IMPORT_TMPFILE_DIRECTORY` (existing) | `None` | Working space; needs room for the archive |

- Internal hosts for files and archives: `[http_proxy] allow_addresses` / `allow_ranges` in `/etc/zulip/zulip.conf`. This applies to all outgoing requests.
- Secret: `history_import_encryption_key`, created by `generate_secrets.py`. If it is lost, credentials and links must be entered again; nothing else is affected.

## `manage.py process_history_imports`

Run by supervisor as `zulip_process_history_imports` (`zulip-once.conf`), by `tools/run-dev`, and included in `restart-server` and `stop-server`.

- Builds previews, starts due runs, takes over expired leases and performs hourly cleanup.
- On `SIGTERM`, finishes the current batch and releases its lease; work continues after restart.

## Logs

`/var/log/zulip/history_import.log`, added to the logrotate configuration. Lines have the import ID, organization, phase, counts, duration, converter warnings and per-file failure reason with host.

Never logged: credentials, full URLs, response bodies, message content, file names. A logging filter also redacts known token formats, as a second safeguard.

## Metrics

Starts, completions, duration, messages imported and failure reasons can be queried from `HistoryImport`. A read-only `manage.py history_import_stats --since` prints weekly totals.
