# Contract: Command line

All commands support `--output=plain|json|json_pretty` like other `occ` listings and are available only while the app is enabled.

| Command | Output |
|---|---|
| `occ legal-hold:cases [--status=open\|closed]` | ID, name, matter number, owner, status, number of active custodians, created, closed |
| `occ legal-hold:custodians <caseId>` | user ID, display name, hold type, added, notice sent, acknowledged, released |
| `occ legal-hold:held-accounts` | user ID, number of open cases holding it, number and total size of preserved copies |

Exit codes: `0` success; `1` case not found; `2` invalid arguments.

The commands are for server administrators and show silent holds; this is the accepted limit described in the specification.
