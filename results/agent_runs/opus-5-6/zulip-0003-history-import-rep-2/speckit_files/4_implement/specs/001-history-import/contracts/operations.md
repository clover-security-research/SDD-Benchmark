# Contract: Server operation

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md)

## Settings (`/etc/zulip/settings.py`)

| Setting | Default | Meaning |
|---|---|---|
| `HISTORY_IMPORT_ENABLED` | `False` (Zulip Cloud: `True`) | Turns the feature on |
| `HISTORY_IMPORT_REALMS` | `None` | If set, only these subdomains may use it. For staged rollout |
| `MAX_WEB_DATA_IMPORT_SIZE_MB` | Existing, `0` | Upload limit. `0` means archive links only |
| `IMPORT_TMPFILE_DIRECTORY` | Existing | Working space for runs |

A Django system check reports an error if the feature is enabled in production without an outgoing proxy.

## Internal file hosts (`/etc/zulip/zulip.conf`)

```ini
[http_proxy]
allow_addresses = 10.20.0.15
allow_ranges = 10.30.0.0/24
```

Then run `zulip-puppet-apply`. Documentation must say that these are IP addresses, not host names; that they apply to all of Zulip's outgoing requests; and that anyone who can import history can then bring files from those addresses into Zulip.

On Zulip Cloud, confirm before launch that the outgoing proxy allows no internal addresses.

## Commands

### `manage.py process_history_imports`

Long-running, managed by supervisor, and safe on several servers at once. It:

- starts due previews and runs, within the limits (previews: 2; runs: 1 per organization and 2 per server installation);
- takes over work whose lease has expired;
- expires inactive imports, and removes leftover secrets, archives and temporary files.

If the feature is disabled, it starts nothing but still cleans up. Imports that were running stay paused until it is enabled again.

### `manage.py run_history_import <id> --phase=preview|run`

Started by the command above. It refuses to run without a valid lease.

| Exit code | Meaning |
|---|---|
| 0 | Finished, or stopped cleanly; state is in the database |
| Other | Crashed. The lease expires and the work is retried; after 3 crashes without progress the import fails |

`SIGTERM` finishes the current batch, releases the lease and exits, so `restart-server` can be used during a run.

## Logs

`/var/log/zulip/history_import.log` records import ID, phase, counts, host names and reason codes. It never contains links, tokens, email addresses or message content.

## Limits

| Limit | Value |
|---|---|
| Redirects per request | 5 |
| Total time per file | 10 minutes |
| Archive entries | 5 million |
| Expansion | 10 times the compressed size, once over 1 GB (existing Slack rule), and never more than available space |
| Single JSON member | 1 GB |
| Lease | 5 minutes, renewed every 30 seconds |

Initial values, to be tuned with partner exports. Mattermost's `import.jsonl` is read line by line, so the single-member limit does not apply to it.
