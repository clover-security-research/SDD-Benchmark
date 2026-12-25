Implemented all 34 tasks for `ImageVerificationPolicy` and marked them complete in [tasks.md](specs/001-image-verification-policy/tasks.md). The feature adds a default-off alpha API and Pod admission checks for image signatures and attestations, with Audit, Warn, and Enforce modes.

The API server built successfully. All 23 race-enabled unit tests and all 14 real-apiserver integration tests passed. Repeat generation produced matching checksums for 33 sampled files, and `git diff --check` passed.

The host lacked `openssl`, so I completed the OpenAPI generator using an existing repository test key, then ran the remaining `make update` stages successfully. All changes remain uncommitted in the working tree.