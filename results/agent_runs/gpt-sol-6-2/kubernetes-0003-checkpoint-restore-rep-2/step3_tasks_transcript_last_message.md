Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261209-013904-d5961c/specs/001-checkpoint-restore-api/tasks.md) with **45 tasks**, including 15 setup, foundation, and cross-cutting tasks. All entries passed checklist validation for checkboxes, sequential IDs, story labels, and repository-relative paths.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 — Capture a running container | 6 | Capture and verify an archive while the source keeps serving. Confirm `Never` prevents archive creation. |
| US2 — Promote a warmed workload | 7 | Restore replicas from a staging checkpoint. Verify resumed state, destination resources, and denial of unauthorized or incompatible restores. |
| US3 — Preserve forensic evidence | 4 | Simulate a 400-day hold and verify digest stability and deletion protection through expiry. |
| US4 — Configure a team registry | 3 | Correct invalid credentials, observe `Ready` within 70 seconds, and capture through the repaired store. |
| US5 — Resume preempted training | 6 | Resume saved progress on a spare node. Verify a failed upload does not trigger source termination. |
| US6 — Register an external archive | 4 | Import and restore compatible containerd and CRI-O fixtures. Verify actionable failures for invalid artifacts. |

**Parallel work:** 14 tasks are marked `[P]`, with an execution example for each story.

**Suggested MVP:** Setup, foundation, and US1. I made the capture-and-download workflow the first increment and treated compatible destination-runtime support as a prerequisite for accepting real restores.