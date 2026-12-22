Completed the Spec Kit planning step for `001-image-verification-policy`. The checkout is at detached HEAD `d576041686e`.

- [Implementation plan](specs/001-image-verification-policy/plan.md)
- [Research](specs/001-image-verification-policy/research.md)
- [Data model](specs/001-image-verification-policy/data-model.md)
- [Alpha API and admission contract](specs/001-image-verification-policy/contracts/admission.md)
- [Validation quickstart](specs/001-image-verification-policy/quickstart.md)

The plan proposes an in-process Cosign verifier, RBAC-protected platform bindings, and a per-apiserver cache scoped to the effective policy and authorization context. The checkout uses Go 1.27.0, and v1.34 remains the PRD’s release target. No extension hooks were configured. Validation commands are documented for use after implementation.