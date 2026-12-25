Created the [implementation plan](./specs/001-embedded-conversations/plan.md) for `001-embedded-conversations`. Spec Kit identified that feature name, and the Git checkout remains at detached HEAD.

The plan uses a persisted article-to-host association to scope reader sessions, moderation, reports and imports. It keeps existing hosts read-only until a team is assigned and commenting is explicitly enabled. The WordPress checkbox and PHP example are planned for the companion WP Discourse release.

Phase 0 and Phase 1 artifacts are complete:

- [Research decisions](./specs/001-embedded-conversations/research.md) and [data model](./specs/001-embedded-conversations/data-model.md)
- [Publisher and reader contract](./specs/001-embedded-conversations/contracts/reader.md), [host management contract](./specs/001-embedded-conversations/contracts/management.md) and [feed contract](./specs/001-embedded-conversations/contracts/feed.md)
- [Quickstart validation guide](./specs/001-embedded-conversations/quickstart.md)

Verified that all document links resolve and no clarification markers remain. Ruby was unavailable, so `bin/lint --fix` could not run. Work stopped after planning as requested.