# Contract: occ commands

- `occ offboarding:plans:list [--status=<s>] [--output=json|table]` – lists plans (ids, leaver, successor, date, status, step). Never prints personal folder names.
- `occ offboarding:plans:retry <planId>` – resumes a failed plan at its failed step; exit code ≠ 0 if plan is not failed.
- `occ offboarding:connectors:list [--output=json|table]` – lists connectors (id, name, product, state, event address); never prints secrets.

Existing `occ files:transfer-ownership` is unchanged (FR-050).
