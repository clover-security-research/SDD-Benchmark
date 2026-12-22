Completed the Spec Kit planning step for `001-file-access-requests`. The Git checkout is at a detached HEAD.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-160808-43a5ad/specs/001-file-access-requests/plan.md)
- [Research decisions](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-160808-43a5ad/specs/001-file-access-requests/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-160808-43a5ad/specs/001-file-access-requests/data-model.md)
- [Interface contract](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-160808-43a5ad/specs/001-file-access-requests/contracts/access-requests.md)
- [Validation guide](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-160808-43a5ad/specs/001-file-access-requests/quickstart.md)

The plan defaults pre-access item disclosure to off and routes federated requests through manual review unless the requester proves control of the remote account. It calls out federation retry and deduplication as live validation requirements.

Verified the artifact links. No extension hooks were configured. Runtime validation remains part of implementation.