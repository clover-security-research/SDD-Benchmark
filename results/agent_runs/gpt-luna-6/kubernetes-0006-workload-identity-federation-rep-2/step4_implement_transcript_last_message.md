Implemented the Workload Identity Federation feature and completed all 27 tasks in [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0006-workload-identity-federation-speckit-20261222-140308-db2498/specs/001-workload-identity-federation/tasks.md).

The changes cover the gated API and generated clients, API server authentication and issuer handling, consent and namespace limits, status and metrics, and kubectl create/describe commands.

Focused package tests passed, and both `kube-apiserver` and `kubectl` binaries built successfully. `git diff --check` is clean. Changes remain uncommitted in the working tree.