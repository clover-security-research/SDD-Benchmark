Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0002-jit-workload-access-speckit-20261222-074707-255d09/specs/001-jit-workload-access/tasks.md).

There are **38 tasks**: US1: 6, US2: 6, US4: 5, US3: 3, US5: 3, US6: 2, US7: 4. The remaining 9 cover setup, foundations, and polish. All task lines passed checklist-format validation. No extension hooks were configured.

Independent test criteria are included for each story: US1 scope and approval enforcement; US2 decisions and access termination; US4 recording, review, replay, and retention; US3 scope updates and history; US5 node approval and cleanup; US6 credential scope and expiry; US7 policy enforcement, metrics, and unchanged behavior outside opted-in namespaces.

Parallel work is identified for setup, shared foundations, workload resolution and authorization, recording sink work, and separate policy, options, and metrics tasks. Suggested MVP: **US1 plus the minimum US2 approval path**. Add US4 recording before operationally enabling sessions.