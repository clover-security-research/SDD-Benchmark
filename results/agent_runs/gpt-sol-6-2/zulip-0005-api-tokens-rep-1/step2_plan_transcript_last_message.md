Completed the Spec Kit planning step for **API Tokens & Connected Apps**. Spec Kit selected `001-api-tokens-apps` in the checkout, which remains detached at `3ed5a54415`.

- [Implementation plan](specs/001-api-tokens-apps/plan.md)
- [Research and design decisions](specs/001-api-tokens-apps/research.md)
- [Data model](specs/001-api-tokens-apps/data-model.md)
- [Interface contracts](specs/001-api-tokens-apps/contracts/interfaces.md)
- [Validation guide](specs/001-api-tokens-apps/quickstart.md)

The plan uses Zulip’s repository guidelines because the Spec Kit constitution is still a template. It records the decisions to issue initial app credentials atomically at claim time, block rotation redirects in beta, and require clients to register a new event queue when switching credential generations.

Verified links and whitespace across all five artifacts. No extension hooks were configured.