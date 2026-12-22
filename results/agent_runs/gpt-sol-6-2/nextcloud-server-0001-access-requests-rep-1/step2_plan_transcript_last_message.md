Completed the Spec Kit planning step for `001-access-requests` in the detached checkout at `f8338cb584e`.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-160045-e7d5be/specs/001-access-requests/plan.md)
- [Research decisions](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-160045-e7d5be/specs/001-access-requests/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-160045-e7d5be/specs/001-access-requests/data-model.md)
- [Interface contract](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-160045-e7d5be/specs/001-access-requests/contracts/access-requests.md)
- [Live validation guide](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-160045-e7d5be/specs/001-access-requests/quickstart.md)

The design reuses ordinary Nextcloud shares, commits the grant and request outcome together, and queues delivery after commit. It records a companion survey client change as a dependency for fleet-wide telemetry.

Verified the five artifacts and their local links. Runtime validation is deferred to implementation.