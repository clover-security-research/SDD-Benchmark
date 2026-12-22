# Contract: occ commands (FR-048)

All commands are read-only and extend `OC\Core\Command\Base` (support `--output=plain|json|json_pretty`). They are registered in `appinfo/info.xml` `<commands>`.

| Command | Arguments / options | Output columns |
|---|---|---|
| `legal-hold:case:list` | `--status=open\|closed` | `id, name, matter_number, owner, status, custodians (current), created_at, closed_at` |
| `legal-hold:custodian:list` | `<caseId>` `[--include-released]` | `id, uid, display_name, hold_type, held_at, released_at, notice_sent_at, acknowledged_at` |
| `legal-hold:held:list` | `[--uid=<uid>]` | `uid, display_name, case_ids, preserved_count, preserved_bytes` |

Exit codes: `0` on success, `1` for an unknown case id.

`occ user:delete <uid>` for a held account fails with a message naming legal hold and exit code `1` (research R-07).
