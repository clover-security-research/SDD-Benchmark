Created the [Just-in-Time Workload Access specification](specs/001-jit-workload-access/spec.md) in `specs/001-jit-workload-access`. All 16 items in the [requirements checklist](specs/001-jit-workload-access/checklists/requirements.md) passed, and no clarification markers remain.

The spec records the decisions made where the PRD’s requirements conflicted. Grant expansions require human approval, and a pending sev1 request escalates to a human after ten minutes. Namespace approvers can authorize isolated node diagnostics, while host-level access requires cluster-wide approval. Terminal credentials are checked against the current grant, and simultaneous connections share one session limit.

The specification is ready for planning. Only the specify step was run.