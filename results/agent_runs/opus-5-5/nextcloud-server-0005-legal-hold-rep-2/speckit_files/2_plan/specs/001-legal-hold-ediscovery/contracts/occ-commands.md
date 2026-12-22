# Contract: occ Commands (FR-039)

Registered in `apps/legal_hold/appinfo/info.xml` `<commands>`. They extend `OC\Core\Command\Base`, so they support `--output=plain|json|json_pretty`.

| Command | Arguments / options | Output columns |
|---|---|---|
| `legal_hold:case:list` | `--status=open\|closed` | `id`, `name`, `matter_number`, `owner`, `status`, `custodians`, `created_at`, `closed_at` |
| `legal_hold:custodian:list <case-id>` | | `uid`, `display_name`, `hold_type`, `added_by`, `added_at`, `notice_sent_at`, `acknowledged_at` |
| `legal_hold:held:list` | `--include-released` | `uid`, `held_since`, `released_at`, `cases` (IDs of open cases holding the account), `preserved_bytes` |

All commands are read-only. An unknown `case-id` exits `1` with `Case not found`. These commands are for admins with shell access, so the uniform-404 rule for web users does not apply.
