# Contract: Commands

Read-only commands for server operators (FR-066). They extend `OC\Core\Command\Base` and support `--output=plain|json|json_pretty`.

| Command | Output |
|---|---|
| `occ legal_hold:cases:list [--status=open\|closed\|deleted]` | Case ID, name, matter number, status, owner, number of custodians |
| `occ legal_hold:custodians:list <case>` | User ID, hold type, date placed, notice status |
| `occ legal_hold:accounts:list` | Held accounts, number of cases, number and size of preserved copies, number of pending copies |

An unknown case returns exit code 1 and a message on standard error. No command changes holds, copies or logs.
