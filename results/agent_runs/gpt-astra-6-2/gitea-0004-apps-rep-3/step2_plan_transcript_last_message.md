Completed the [technical implementation plan](./specs/001-installable-gitea-apps/plan.md) for `001-installable-gitea-apps` through Phase 1. The checkout remains at detached HEAD `23836eb610`.

The plan pairs installation access with immediate suspension across REST, Git over HTTP, LFS and packages. It records design choices made without clarification, including repository-scoped package access and required checks bound to the publishing app.

Supporting artifacts:

- [Research decisions](./specs/001-installable-gitea-apps/research.md)
- [Data model](./specs/001-installable-gitea-apps/data-model.md)
- [REST and credential contracts](./specs/001-installable-gitea-apps/contracts/rest.md)
- [Web and event contracts](./specs/001-installable-gitea-apps/contracts/web-and-events.md)
- [Quickstart validation guide](./specs/001-installable-gitea-apps/quickstart.md)

Verified all local links across the six artifacts. The quickstart scenarios are ready to run after implementation.