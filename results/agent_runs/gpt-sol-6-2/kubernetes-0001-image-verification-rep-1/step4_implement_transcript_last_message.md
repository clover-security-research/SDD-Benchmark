Implemented all 36 Spec Kit tasks for the default-off `ImageVerificationPolicy` alpha feature. It includes policy and binding APIs, signature and attestation verification, enforcement and preview modes, delegated and keyless trust, caching, audit records, and metrics.

The kube-apiserver build, 16 race-enabled test cases, 11 integration tests, and vendor verification passed. Regenerated OpenAPI and discovery with distinct operation IDs for the new API group, preserving all 588 existing OpenAPI v2 paths.

All changes are in the working tree.