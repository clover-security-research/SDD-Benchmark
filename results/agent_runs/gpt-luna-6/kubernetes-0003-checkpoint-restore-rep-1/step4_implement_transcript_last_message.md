Implemented and marked all 38 tasks complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261222-080442-9cd410/specs/001-container-checkpoint-restore/tasks.md).

The changes add checkpoint APIs, registry-backed archive handling, capture and restore flows, store management, RBAC, migration support, kubectl commands, and component wiring. `make update` completed successfully.

Focused tests passed for the checkpoint APIs, registry and controllers, kubelet, API server, controller manager, admission validation, RBAC, and generated clients. `git diff --check` passed.