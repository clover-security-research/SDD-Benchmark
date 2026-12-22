Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261209-014056-b9d2e0/specs/001-container-checkpoint-restore/tasks.md) with **48 tasks**, including **16 marked for parallel work**. All checklist entries passed format validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 Capture | 9 | Capture and verify a download without node access. Confirm the source keeps running and a concurrent request waits. |
| US2 Restore | 8 | Resume 40 replicas with destination identity and mounts. Verify the readiness target and that rejected restores never invoke the entrypoint. |
| US3 Forensics | 5 | Verify byte-identical retrieval throughout a simulated 400-day hold and zero archives from opted-out Pods. |
| US4 Store readiness | 4 | Distinguish credential, permission, and connectivity failures and verify recovery within 70 seconds. |
| US5 Import | 4 | Restore an authorized external artifact without a source Pod and reject invalid, inaccessible, or oversized artifacts. |
| US6 Job recovery | 6 | Resume saved progress after a successful handoff and verify upload failure or insufficient notice leaves ordinary termination in control. |

The remaining 12 tasks cover setup, shared prerequisites, and final validation. **Suggested MVP** is US1 against a preconfigured ready default store. Runtime acceptance checks are defined in the task list and remain pending implementation.