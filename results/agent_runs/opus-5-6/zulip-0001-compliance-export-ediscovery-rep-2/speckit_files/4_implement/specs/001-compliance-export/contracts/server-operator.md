# Contract: Server Operator Interface

## zulip.conf

```ini
[application_server]
compliance_export_enabled = true
```

Requires `scripts/zulip-puppet-apply` and a restart. Starts the `compliance_exports` worker and sets `settings.COMPLIANCE_EXPORT_ENABLED`. The `process_compliance_jobs` cron job is installed on every server, whatever this setting, so that releases and expiry still complete if the feature is turned off; it exits at once when there is nothing to do.

## settings.py

| Setting | Default | Purpose |
|---|---|---|
| `S3_COMPLIANCE_EXPORT_BUCKET` | `""` | Private bucket. Required with S3 storage; must differ from the other buckets |
| `LOCAL_COMPLIANCE_EXPORTS_DIR` | `None` | Required with local storage; must be outside `LOCAL_UPLOADS_DIR` |
| `COMPLIANCE_EXPORT_WORK_DIR` | `None` | Temporary files, created with mode 0700. Required |
| `COMPLIANCE_EXPORT_STORAGE_IS_ENCRYPTED` | `False` | Declares that the working directory, and any storage Zulip cannot verify, is encrypted. Required |
| `COMPLIANCE_EXPORT_RETENTION_DAYS` | `30` | Time until bundles are removed |
| `COMPLIANCE_EXPORT_MAX_MESSAGES` | `10_000_000` | Larger exports are refused, never shortened |
| `COMPLIANCE_EXPORT_MAX_BYTES` | 500 GiB | As above |
| `COMPLIANCE_EXPORT_ALLOWED_INTERNAL_DESTINATIONS` | `[]` | Network and port, such as `"10.20.0.15/32:9000"` or `"[fd00::5/128]:9000"` |
| `COMPLIANCE_EXPORT_CA_BUNDLE` | `None` | Extra trusted certificate authorities, in addition to the system's |

Secret, in `zulip-secrets.conf`: `compliance_secrets_keys`, a JSON map of key id to key, created by `scripts/setup/generate_secrets.py`. The last entry encrypts new secrets; older entries remain for reading.

Django system checks report an error if the feature is on and any required value is missing or unsafe.

## Management commands

| Command | Purpose |
|---|---|
| `set_compliance_export_enabled -r <realm> --enable\|--disable` | Enable for an organization. Audited |
| `manage_legal_holds -r <realm> list` | Show active holds |
| `manage_legal_holds -r <realm> release <hold id>` | Release a hold, such as for a deactivated organization. Audited |
| `process_compliance_jobs` | Run by cron every 5 minutes |

`delete_realm` and `scrub_realm` refuse to run while holds are active, and list them. Automatic deletion of deactivated organizations skips such organizations and logs why. Before deleting an organization with an audit trail, `delete_realm` warns that the trail will be lost.

## Turning the feature off

| | Server or organization turned off |
|---|---|
| Holds, preservation, and processing of releases | **Continue** |
| Bundle expiry | Continues |
| API, downloads, tokens | Refused |
| Schedules and deliveries | Not run |
