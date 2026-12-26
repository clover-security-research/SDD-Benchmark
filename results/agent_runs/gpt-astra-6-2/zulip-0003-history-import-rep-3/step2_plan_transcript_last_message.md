Completed the [technical implementation plan](./specs/001-history-import/plan.md) for `001-history-import`. Spec Kit resolved that feature name in a detached Git checkout.

The plan includes [research decisions](./specs/001-history-import/research.md), the [data model and lifecycle](./specs/001-history-import/data-model.md), [API and UI contracts](./specs/001-history-import/contracts/history-import.md), and a [validation quickstart](./specs/001-history-import/quickstart.md).

Two design decisions affect implementation. Chronological message retrieval is opt-in so existing API clients retain ID-based pagination. Linked exports whose metadata cannot be read selectively require a source-generated index bound to the reviewed archive.

Verified that all five artifacts exist, their local Markdown links resolve, and no clarification markers remain. The work stopped after Phase 1 design. Runtime and capacity targets remain for implementation testing.