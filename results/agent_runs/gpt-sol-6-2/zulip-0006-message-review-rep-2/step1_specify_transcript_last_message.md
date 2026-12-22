Created the Message Review specification in `specs/001-message-review`. All 16 specification checklist items passed, and the feature is ready for `$speckit-plan`.

- [Feature specification](specs/001-message-review/spec.md)
- [Requirements checklist](specs/001-message-review/checklists/requirements.md)

The spec records the product decisions made from the PRD. Senders can restore withdrawn posts to compose, prior approval counts are omitted, and bulk decisions can span channels. To preserve confidentiality and permissions, mention alerts wait until approval, signed-out email actions require recipient-scoped links and confirmation, shared trust groups require owner delegation, and classifiers use operator-approved destinations.