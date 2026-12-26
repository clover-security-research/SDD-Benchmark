Implementation is incomplete. I completed and marked 2 of 46 tasks.

- **T010** — Added anchored image and certificate subject matching with passing unit tests.
- **T036** — Added namespaced and cluster-scoped trust bundle CRD manifests.

The Sigstore dependency pin did not survive vendor regeneration. I reverted the resulting unrelated dependency changes.

The admission plugin, native APIs, verification pipeline, and integration tests remain unfinished. All changes are uncommitted in the working tree.