Created the [technical implementation plan](specs/001-audit-compliance-streaming/plan.md) for `001-audit-compliance-streaming`. The checkout remains at detached HEAD.

The plan extends Gitea’s existing audit pipeline with transactional recording, organization-scoped queries and exports, hold-aware retention, and durable collector delivery. It selects an independently administered witness so reviewers can detect missing trailing history and distinguish it from authorized expiry.

Supporting artifacts include the [research decisions](specs/001-audit-compliance-streaming/research.md), [data model](specs/001-audit-compliance-streaming/data-model.md), [administration contract](specs/001-audit-compliance-streaming/contracts/admin.md), [collector contract](specs/001-audit-compliance-streaming/contracts/delivery.md), and [validation quickstart](specs/001-audit-compliance-streaming/quickstart.md).

Verified the local document links and JSON example. This completes the planning step. Runtime acceptance checks are documented for implementation.