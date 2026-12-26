Created the [Git Sync implementation plan](specs/001-git-sync/plan.md) for feature `001-git-sync` in the detached checkout. It covers GitHub and GitLab connections, cross-project references, replay-safe state transitions, permissions, and migration of the 214 legacy workspaces.

The supporting artifacts are [research and design decisions](specs/001-git-sync/research.md), the [data model](specs/001-git-sync/data-model.md), [interface contracts](specs/001-git-sync/contracts/git-sync.md), and the [validation quickstart](specs/001-git-sync/quickstart.md).

One design choice is that new links resolve workspace state-group defaults into concrete project state IDs at creation. Later changes to workspace defaults affect future links.

I verified the document links. The repository had no plan hooks configured. Work ended after Phase 1 design, before task generation or implementation.