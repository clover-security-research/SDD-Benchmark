Completed the Spec Kit planning step for `001-actions-external-secrets`. The checkout is at detached HEAD. This step produced design artifacts only.

- [Implementation plan](specs/001-actions-external-secrets/plan.md)
- [Research and decisions](specs/001-actions-external-secrets/research.md)
- [Data model](specs/001-actions-external-secrets/data-model.md)
- [Interface contracts](specs/001-actions-external-secrets/contracts/interfaces.md)
- [Validation quickstart](specs/001-actions-external-secrets/quickstart.md)

The plan uses fresh reads for every resolution, requires runner-enforced lease deadlines, and limits passthrough to eligible Vault configurations. It records AWS Secrets Manager’s eventual-consistency limit and defines how the pilot will measure rotation.