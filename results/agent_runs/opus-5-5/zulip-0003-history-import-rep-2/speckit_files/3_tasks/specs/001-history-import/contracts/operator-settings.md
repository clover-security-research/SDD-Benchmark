# Contract: Server operator settings and processes

**Feature**: `001-history-import` | **Covers**: FR-003, FR-007, FR-032, FR-037

Self-hosted administrators configure these settings. They will be
documented in `zproject/prod_settings_template.py` and in `docs/production/`.

## Django settings (`zproject/default_settings.py`)

| Setting | Default | Meaning |
|---------|---------|---------|
| `HISTORY_IMPORT_ENABLED` | `False` (Zulip Cloud: `True`) | Master switch (FR-003). When off, the API, the UI and the scheduler are inactive. Pending imports don't start. |
| `HISTORY_IMPORT_ENABLED_REALM_IDS` | `None` | Optional per-realm gate, used for the Cloud design-partner rollout. `None` means all realms. |
| `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` | `2` | Server-wide limit on imports in `queued`/`running` (FR-037). |
| `MAX_WEB_DATA_IMPORT_SIZE_MB` | existing | The archive upload limit is reused (FR-005). `0` hides the upload option; archive links still work. |
| `IMPORT_TMPFILE_DIRECTORY` | existing | Working directory for runs. |

## Secret (`/etc/zulip/zulip-secrets.conf`)

| Secret | Created by | Use |
|--------|-----------|-----|
| `history_import_credentials_key` | `scripts/setup/generate_secrets.py` (new installs, and upgrades through `upgrade-zulip`) | SecretBox key used to encrypt source credentials (FR-007). If it's rotated, the credentials of pending imports can't be decrypted. Those imports fail with a "Credentials must be entered again" reason. |

## Outgoing proxy (`/etc/zulip/zulip.conf`, FR-032)

- Every request an import makes goes through Smokescreen
  (`[http_proxy]`).
- In production, if `HISTORY_IMPORT_ENABLED = True` and no proxy is
  configured, the Django system check `zerver.E…`
  ("History import requires the outgoing HTTP proxy") fails, and every
  outbound request an import makes is refused.
- Private file hosts (self-hosted only) are allowed with the existing
  `[http_proxy] allow_addresses` / `allow_ranges` options, followed by
  `zulip-puppet-apply`. Users of an organization can't change what's
  reachable.

## Processes (`puppet/`)

| Process | Where | Notes |
|---------|-------|-------|
| `zulip_deliver_scheduled_history_imports` | `supervisor/zulip-once.conf.template.erb` (one host per deployment) | Runs `manage.py deliver_scheduled_history_imports`. Loops once a minute, promotes approved imports to `queued` within the limits, and re-enqueues stuck runs. |
| `zulip_events_history_imports` | Queue worker; `history_imports` added to `$base_queues` | The default `history_imports_workers` is 2. The database limit is authoritative. |

## Logs

`/var/log/zulip/history_imports.log`, a new logger `zulip.history_import`.
Each line is tagged with the realm string ID and import ID. Credentials
and archive URL query strings are never logged.
