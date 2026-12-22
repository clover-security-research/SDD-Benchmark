Completed the Spec Kit technical plan for History Import. Spec Kit resolved the feature as `001-import-history`. The checkout is at detached HEAD.

- [Implementation plan](specs/001-import-history/plan.md)
- [Research and design decisions](specs/001-import-history/research.md)
- [Data model](specs/001-import-history/data-model.md)
- [Interface contracts](specs/001-import-history/contracts/interfaces.md)
- [Validation guide](specs/001-import-history/quickstart.md)

The plan proposes indexed packaging for large linked archives whose metadata cannot be read independently. It also specifies how to recheck owner-approved access changes before writing and how interrupted runs resume without duplicating committed history.

The repository constitution is an unfilled template, so the plan uses Zulip’s `AGENTS.md` guidance for its design checks. This step produced planning artifacts only.