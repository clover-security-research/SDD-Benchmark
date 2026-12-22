Completed Phase 0 research and Phase 1 design for History Import. Spec Kit identified the feature as `001-history-import` in a detached Git checkout.

- [Implementation plan](specs/001-history-import/plan.md)
- [Research and design decisions](specs/001-history-import/research.md)
- [Data model and lifecycle](specs/001-history-import/data-model.md)
- [Settings and API contract](specs/001-history-import/contracts/history-import.md)
- [Validation quickstart](specs/001-history-import/quickstart.md)

The plan chooses timestamp-based pagination for merged history while preserving existing message IDs. The Spec Kit constitution is an unfilled template, so the plan uses Zulip’s repository guidance for its design checks. Runtime validation remains for implementation.