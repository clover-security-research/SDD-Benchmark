# Contract: occ commands

- `occ service-account:create <uid> --display-name=<n> --description=<d> --manager=<user> [--manager=...]`
- `occ service-account:convert <uid> --manager=<user> [--manager=...]` — database-backend users only; removes the password, keeps files, shares, groups, app passwords.
- `occ service-account:list [--output=json]`

Exit code non-zero with a clear message on validation failure (no individual manager, name collision, manager outside allowed groups). Requirement: FR-007, US6.
