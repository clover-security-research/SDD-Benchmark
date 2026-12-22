Completed Spec Kit planning through Phase 1 for `001-audit-compliance-streaming`. The checkout is at detached HEAD.

- [Implementation plan](specs/001-audit-compliance-streaming/plan.md)
- [Research and design decisions](specs/001-audit-compliance-streaming/research.md)
- [Data model](specs/001-audit-compliance-streaming/data-model.md)
- [HTTP contract](specs/001-audit-compliance-streaming/contracts/http.md) and [delivery and integrity contract](specs/001-audit-compliance-streaming/contracts/transport.md)
- [Validation guide](specs/001-audit-compliance-streaming/quickstart.md)

The plan extends Gitea’s existing audit stack and specifies an independently operated integrity witness, durable delivery queues, and scoped exports with explicit completion records. This step produced design artifacts only.