# Contract: occ commands

| Command | Output |
|---|---|
| `occ legal-hold:cases [--status=open\|closed] [--output=plain\|json]` | id, name, matter number, owner, status, default hold type, created, closed |
| `occ legal-hold:custodians <case-id> [--output=...]` | user ID, hold type, added, released, acknowledged |
| `occ legal-hold:held-accounts [--output=...]` | user ID, held since, preserved bytes, case IDs holding it |

Read-only; exit code 1 and a message for an unknown case ID. Registered in `info.xml` `<commands>`.
