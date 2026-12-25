Created [spec.md](./specs/001-jit-workload-access/spec.md) in `specs/001-jit-workload-access/`. All 16 [quality checklist](./specs/001-jit-workload-access/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

Four assumptions affect access decisions:

- A sev1 request escalates after ten minutes and still requires human approval.
- Amendments within previously approved bounds take effect immediately. Broader access requires approval on the same request.
- Namespace leads can approve host access on operator-designated, team-exclusive nodes running a team pod. Shared nodes require cluster-wide approval.
- Delegated credentials follow the current grant. If its state cannot be verified, a new session cannot open.