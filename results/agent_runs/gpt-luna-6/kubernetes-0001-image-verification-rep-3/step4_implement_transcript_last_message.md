Implemented the image verification feature, with all 33 tasks checked in [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261222-073546-86e89c/specs/001-image-verification/tasks.md). The API now appears in generated discovery and OpenAPI; verification includes policy admission, OCI signatures, keyless bundle checks, namespace trust parameters, caching, warnings, audit decisions, and metrics.

Validation passed:

- Focused image verification, API, registry, and admission package tests.
- Apiserver integration tests: 887 passed, 12 skipped.
- OpenAPI generation and `git diff --check`.

The full `make update` stopped at OpenAPI generation when it found missing `WatchEvent` scheme registration. I added the standard metav1 registration and reran OpenAPI generation successfully. The apiserver feature gate is set for this checkout’s 1.38 release.