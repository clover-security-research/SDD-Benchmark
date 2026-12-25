Completed the technical implementation plan for `001-gitea-apps` in the detached checkout. The plan makes cross-protocol suspension a release gate for the first partner beta.

- [Implementation plan](./specs/001-gitea-apps/plan.md)
- [Research and design decisions](./specs/001-gitea-apps/research.md)
- [Data model](./specs/001-gitea-apps/data-model.md)
- [Interface contracts](./specs/001-gitea-apps/contracts/interfaces.md)
- [Validation quickstart](./specs/001-gitea-apps/quickstart.md)

The plan records two consequential design choices: installation tokens snapshot repository IDs at issuance and recheck live coverage on use, and app package access requires a link to a covered repository. I verified the local document links. Feature tests remain for implementation.