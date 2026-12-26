# Contract: Operations and Configuration

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `HISTORY_IMPORT_ENABLED` | `None` | `None` = enabled if `CORPORATE_ENABLED` |
| `HISTORY_IMPORT_ENABLED_SUBDOMAINS` | `[]` | Organizations enabled regardless of the above |
| `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` | `2` | Server-wide |
| `HISTORY_IMPORT_MAX_FILE_SIZE_MB` | `1024` | Per downloaded file |
| `MAX_WEB_DATA_IMPORT_SIZE_MB` | existing | Upload limit; 0 disables uploads only |
| `IMPORT_TMPFILE_DIRECTORY` | existing | Working area |

Internal file hosts are allowed only through the existing `[http_proxy]` `allow_addresses` / `allow_ranges` in `/etc/zulip/zulip.conf`.

## Command

`./manage.py process_history_imports --mode={prepare,run}` runs under supervisor on the host that runs `zulip_deliver_scheduled_messages`: one `prepare` process and two `run` processes. It must be added to the Puppet template, `scripts/restart-server`, `scripts/stop-server`, log rotation and `tools/run-dev`.

| Mode | Work |
|---|---|
| `prepare` | Previews, link verification, 30-day and 7-day expiry, cleanup sweep |
| `run` | Claims and runs approved, resumed or interrupted imports |

Lease: 5 minutes, renewed every minute by a separate thread. On SIGTERM, the batch finishes and the lease is released.

## Phases of a run

| Phase | Changes the organization? | Work |
|---|---|---|
| `checking` | No | Permission, approver, licenses, disk, archive reachable and identical, plan re-resolved |
| `downloading_archive` | No | Fetch only needed entries |
| `converting` | No | Run the converter |
| `downloading_files` | Storage only | Fetch and store files, update ledger |
| `writing` | Yes | Accounts and roles → channels → subscriptions → emoji → messages |
| `finishing` | Yes | First-message pointers, history limit, accounting check, version increment, summary, cleanup |

## Metrics and logs

A log line per transition and phase in `/var/log/zulip/history_import.log`, with import ID, realm, duration, counts and `failure_code`. `./manage.py history_import_stats` reports starts, completions, durations, messages imported and failures by reason from the database (FR-052). URLs, credentials, email addresses and message content are never logged.
