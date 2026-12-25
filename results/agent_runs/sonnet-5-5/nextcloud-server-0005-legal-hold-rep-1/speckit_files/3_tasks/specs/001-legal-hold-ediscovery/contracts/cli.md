# Contract: occ commands (FR-035)

Read-only, run by the system administrator. They respect `--output=json|json_pretty|plain`.

| Command | Output |
|---|---|
| `occ legal-hold:cases [--status=open\|closed]` | id, name, matter number, owner, status, custodians count |
| `occ legal-hold:custodians <caseId>` | uid, hold type, since, notice sent, acknowledged, released |
| `occ legal-hold:held` | uid, since, open case count, preserved bytes, state |

Exit code `0` on success and `1` for an unknown case. The commands do not modify data.
