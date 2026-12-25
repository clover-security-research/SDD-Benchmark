Completed the Spec Kit planning step for `001-directory-sync` in the detached checkout. The [implementation plan](specs/001-directory-sync/plan.md) maps the requirements to Outline’s existing services, storage, permissions, and rollout gates.

The design artifacts include [research decisions](specs/001-directory-sync/research.md), the [data model](specs/001-directory-sync/data-model.md), the [SCIM HTTP contract](specs/001-directory-sync/contracts/scim.md), the [management contract](specs/001-directory-sync/contracts/management.md), and a [validation quickstart](specs/001-directory-sync/quickstart.md).

The plan preserves Outline’s last-active-admin protection. A directory change that would remove the final active admin returns a conflict and rolls back across all affected workspaces. It also identifies a cloud GA dependency: the deployment must supply authoritative Business and Enterprise subscription eligibility.

Validation scenarios are documented for the implementation step. No application code or `tasks.md` was generated.