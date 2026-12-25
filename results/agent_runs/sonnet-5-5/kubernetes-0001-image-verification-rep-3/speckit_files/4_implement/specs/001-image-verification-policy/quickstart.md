# Quickstart: validating the feature

Prerequisites: built repo, `hack/local-up-cluster.sh` with `FEATURE_GATES=ImageVerificationPolicy=true`, `RUNTIME_CONFIG=policy.k8s.io/v1alpha1=true`, a test registry (in-process for integration tests; `registry:2` locally), and a test key pair signing an image.

1. Unit and integration:
   ```
   make test WHAT=./plugin/pkg/admission/imageverification/...
   make test WHAT=./pkg/apis/policy/... ./pkg/registry/policy/...
   make test-integration WHAT=./test/integration/apiserver/imageverification
   ```
2. Repo checks: `make update && make verify`.
3. Manual scenarios (resources per [api-types](./contracts/api-types.md)):
   - **US1**: apply policy + `ClusterImageVerificationPolicyBinding` for a test namespace; signed digest Pod admitted, unsigned and tag-only Pods rejected with the messages in [observability](./contracts/observability.md).
   - **US2**: `validationActions: [Warn]` shows a client warning and audit annotation; switch to `Enforce` and the same Pod is rejected.
   - **US3**: `allowNamespaceTrust: true` plus an `ImageTrustBundle`; rotate the key and confirm effect on next admission (<1 min); with `false`, binding status `Honored=False`.
   - **US4**: keyless identities; look-alike subjects/issuers rejected.
   - **US5**: stop the registry; `Fail` rejects, `Ignore` admits with `failOpen` marker and metric; a warm-cache hit still passes.
4. Security checks (SC-006): a namespace-scoped user cannot delete/narrow cluster activation, cannot reach loopback/metadata hosts via image refs or redirects, and does not receive another namespace's cached allow.
5. Gate off: the five resources are absent from discovery and admission is unchanged.
