Completed the Spec Kit technical plan for Git-Backed Collections. Spec Kit resolved the feature as `001-git-backed-collections` from detached HEAD `a172a1775`.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261208-170557-670201/specs/001-git-backed-collections/plan.adoc)
- [Research decisions](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261208-170557-670201/specs/001-git-backed-collections/research.adoc)
- [Data model](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261208-170557-670201/specs/001-git-backed-collections/data-model.adoc)
- [Interface contract](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261208-170557-670201/specs/001-git-backed-collections/contracts/git-sync.adoc)
- [Validation guide](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261208-170557-670201/specs/001-git-backed-collections/quickstart.adoc)

The design uses verified branch snapshots for inbound sync and conditional Git writes for outbound sync. It defaults repository visibility to private until verified and records how retries, conflicts, and owner revocation affect pending work.

I verified the five artifacts and their local links. They use AsciiDoc to comply with the repository’s prohibition on new `.md` files. Subsequent Spec Kit steps need to use the `.adoc` paths.