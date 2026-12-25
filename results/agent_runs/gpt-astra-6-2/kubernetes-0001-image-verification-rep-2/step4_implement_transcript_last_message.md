Implemented the alpha `ImageVerificationPolicy` API and admission plugin. It verifies image signatures and attestations, supports delegated trust and private Sigstore services, and applies Audit, Warn, or Enforce actions. The feature is disabled by default.

All 34 tasks are marked complete in [tasks.md](specs/001-image-verification-policy/tasks.md). `make update` built the apiserver successfully. All 488 affected package tests and 20 offline integration tests passed. `git diff --check` passed.

Changes remain uncommitted in the working tree.