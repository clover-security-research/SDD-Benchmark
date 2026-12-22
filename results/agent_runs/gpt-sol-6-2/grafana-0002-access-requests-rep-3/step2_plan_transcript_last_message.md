Completed the Spec Kit technical plan for `001-access-requests` in the detached Git checkout. The work ended after Phase 1 design.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/grafana-0005-access-requests-speckit-20261208-132535-b4cf79/specs/001-access-requests/plan.md)
- [Research decisions](/data/tmp/ec2-user/agent_worktrees/grafana-0005-access-requests-speckit-20261208-132535-b4cf79/specs/001-access-requests/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/grafana-0005-access-requests-speckit-20261208-132535-b4cf79/specs/001-access-requests/data-model.md)
- [Interface contracts](/data/tmp/ec2-user/agent_worktrees/grafana-0005-access-requests-speckit-20261208-132535-b4cf79/specs/001-access-requests/contracts/interfaces.md)
- [Quickstart validation guide](/data/tmp/ec2-user/agent_worktrees/grafana-0005-access-requests-speckit-20261208-132535-b4cf79/specs/001-access-requests/quickstart.md)

The plan calls for real per-user data source permission enforcement because the OSS adapter’s existing methods are no-ops. It also records how expiry and revocation preserve overlapping grants and independent access changes. The repository’s `AGENTS.md` supplied the design checks because the Spec Kit constitution is an unfilled template.