Completed the [technical implementation plan](specs/001-service-accounts/plan.md) for `001-service-accounts` through Phase 1. The Git checkout remains at detached HEAD.

The plan preserves existing UIDs, shares and app passwords during conversion. It also defines how pairing limits hold under concurrent requests, when credentials switch during delivery, and how a copier session stays bound to one recipient.

Supporting artifacts:

- [Research decisions and alternatives](specs/001-service-accounts/research.md)
- [Data model and lifecycle rules](specs/001-service-accounts/data-model.md)
- [API, CLI and device contracts](specs/001-service-accounts/contracts/interfaces.md)
- [Live validation guide](specs/001-service-accounts/quickstart.md)

Verified that all five documents exist and their Markdown links resolve. The repository constitution is an unratified template, so the plan uses the repository contribution rules for its design checks. No plan hooks were registered. Runtime validation is documented for the implementation phase.