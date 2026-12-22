# Contract: occ commands (FR-045)

All three commands are read-only and available to whoever can run `occ`, which in practice means instance admins. They support `--output=plain|json|json_pretty` (default `plain`, a table). They read through the same services as the web UI (US8-4), and their help text uses the word "Case" (FR-046).

## `occ legal-hold:case:list`

Options: `--status=open|closed|all` (default `all`).

| Column | Source |
|---|---|
| `id` | `lh_cases.id` |
| `name` | |
| `matter_number` | |
| `status` | `open` \| `closed` |
| `owner` | user ID |
| `members` | count |
| `custodians` | count |
| `created_at`, `closed_at` | ISO 8601 |

Exit codes: `0` on success.

## `occ legal-hold:custodian:list <caseId>`

| Column | Source |
|---|---|
| `uid`, `display_name`, `enabled` | account |
| `hold_type` | `notified` \| `silent` |
| `added_by`, `added_at` | |
| `notice_status`, `notice_sent_at`, `last_reminder_at`, `acknowledged_at` | |

Exit codes: `0` on success, `1` ("Case not found") for an unknown `caseId`.

## `occ legal-hold:held:list`

| Column | Source |
|---|---|
| `uid`, `display_name` | |
| `held_since` | `lh_held_accounts.held_since` |
| `open_cases` | IDs of open cases holding the account (admins may see these) |
| `preserved_copies` | count of `lh_preserved` rows |
| `preserved_bytes` | `lh_held_accounts.preserved_bytes` |

Exit codes: `0` on success.

The commands are registered in `appinfo/info.xml` `<commands>` and implemented with the `OCP\Console\Attribute\AsCommand` style used by `core/Command/Search/QueryCommand.php`.
