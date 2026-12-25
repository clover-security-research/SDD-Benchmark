# Contract: Server Administration

## `/etc/zulip/settings.py`

| Setting | Default | Meaning |
|---|---|---|
| `COMPLIANCE_EXPORT_ENABLED` | `False` | Makes the feature available to authorized organizations |
| `COMPLIANCE_EXPORT_RETENTION_DAYS` | `30` | Bundle lifetime; at least 1 |
| `COMPLIANCE_EXPORT_MAX_RUNNING`, `COMPLIANCE_EXPORT_MAX_QUEUED` | `2`, `20` | Per organization |
| `COMPLIANCE_EXPORT_TMPFILE_DIRECTORY` | `None` | Working space for builds; needs room for the largest bundle |
| `COMPLIANCE_DELIVERY_CA_BUNDLE` | `None` | Extra certificate authorities, added to the system ones |
| `COMPLIANCE_DELIVERY_APPROVED_DESTINATIONS` | `[]` | Private destinations; see below |

```python
COMPLIANCE_DELIVERY_APPROVED_DESTINATIONS = [
    {"realm": "acme", "host": "minio.corp.example", "port": 9000, "addresses": ["10.20.0.15/32"]},
]
```

All four keys are required. The destination is allowed only for that organization, host and port, and only while the
host resolves within `addresses`. There is no setting that disables address checks or certificate verification.

## `/etc/zulip/zulip.conf`

`[application_server] compliance_export_workers = true` runs the two workers and the five-minute task. Apply with
`zulip-puppet-apply`.

## `/etc/zulip/zulip-secrets.conf`

`compliance_encryption_keys`: comma-separated Fernet keys, newest first, generated on install and upgrade. Back it up.
Without it, saved credentials and locally stored bundles cannot be read.

## Commands

| Command | Behavior |
|---|---|
| `manage.py set_owner_full_content_access --enable -r <realm>` | Existing; authorizes the organization |
| `manage.py process_compliance_tasks` | Schedules, retries, stalled jobs, expiry; safe to run repeatedly |
| `manage.py import <subdomain> <unpacked directory> --reviewer-email <email>` | Review import of a compliance bundle |
| `manage.py scrub_realm`, `delete_realm` | Refuse with "Compliance holds prevent this deletion" and no details |

## System checks

| Condition | Result |
|---|---|
| Enabled without workers or encryption keys | Error; creation is refused |
| Enabled with S3 uploads but no `S3_EXPORT_BUCKET` | Error; the fallback bucket is public |
| Invalid approved destination entry | Error; the entry is ignored |
| Unreadable `COMPLIANCE_DELIVERY_CA_BUNDLE` | Error; deliveries fail, verification stays on |
