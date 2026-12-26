# Contract: Server Operator Interface

## Commands

| Command | Behavior |
|---|---|
| `manage.py set_compliance_export -r <realm> --enable\|--disable` | Refuses to enable without the server switch, dedicated storage and `compliance_encryption_key`, and names what is missing. Audited. Disabling reports how many holds stay in force. |
| `manage.py scrub_realm`, `delete_realm` | Refuse with an active hold. `--override-legal-holds` proceeds after typed confirmation and records the override. |
| `manage.py process_compliance_exports` | Supervised daemon |
| `manage.py process_compliance_tasks` | Supervised daemon |

`clean_archived_data` (in `archive_messages`) and `delete_old_unclaimed_attachments` keep their interfaces and honor holds.

## Settings

Documented in `prod_settings_template.py`; defaults in research R18. Private destinations need the address in both `COMPLIANCE_EXPORT_ALLOWED_PRIVATE_ADDRESSES` and Smokescreen's `allow_addresses`.

## Files

- `/var/log/zulip/compliance.log`: erasure overrides, skipped erasures, job failures. IDs and codes only.
- `COMPLIANCE_EXPORT_DIR`: owned by `zulip`, mode 0700, not under any nginx alias.
- `/etc/zulip/zulip-secrets.conf`: `compliance_encryption_key`. Must be backed up.
