Implementation is incomplete. **2 of 44 tasks** are complete.

- Added the default-off `ImageVerificationPolicy` Alpha feature gate.
- Documented rollout and rollback procedures.
- Verified `go test ./pkg/features` passes.

The dependency trial was reverted because it introduced unrelated upgrades without retaining the required Sigstore dependency. The API, admission plugin, verification engine, and integration tests remain unfinished.

Changes are uncommitted in the working tree.