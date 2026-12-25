# occ Command Contract (FR-044, FR-045)

| Command | Output |
|---------|--------|
| `occ legal-hold:cases [--status=open\|closed] [--output=plain\|json\|json_pretty]` | id, name, matter number, status, owner, hold type default, created |
| `occ legal-hold:custodians <case-id> [--output=...]` | uid, hold type, since, notice sent, acknowledged |
| `occ legal-hold:held [--output=...]` | uid, case name(s), status, hold type, since |

All are read-only and require no case membership (CLI is administrator context). Exit code 0 on success, 1 on unknown case. `occ app:disable legal_hold` while accounts are held writes an `app.disabled` admin audit entry (FR-045). Core offers no veto hook for app disablement, so no confirmation flag exists in this release; adding one (working name `--confirm-legal-hold-loss`) requires a new core event and is tracked as a follow-up (research D17).
