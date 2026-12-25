# Quickstart: validating the feature

Prerequisites: a local cluster built from this branch (`hack/local-up-cluster.sh`), with
`--feature-gates=ImageVerificationPolicy=true`, `--runtime-config=admissionregistration.k8s.io/v1alpha1=true`
and an admission config per [contracts/plugin-config.md](contracts/plugin-config.md) allowlisting a local
registry. Create a test key pair and sign test images (`cosign generate-key-pair`; `cosign sign --key`;
`cosign attest --key` for provenance). Object shapes: [contracts/api-types.md](contracts/api-types.md).

## Automated

```
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/...
make test WHAT=./pkg/apis/admissionregistration/... GOFLAGS=-v
make test-integration WHAT=./test/integration/apiserver/imageverification
make update && make verify
```

Expected: all pass; `make verify` shows no generated-file or feature-gate-list drift.

## Manual scenarios (map to spec)

1. **US1**: apply policy + `Enforce`. Signed digest Pod admitted; unsigned denied naming policy and image;
   unrelated-image Pod admitted; tag-only denied with digest-pin message (SC-001).
2. **US2**: switch to `Warn`: failing Pod admitted with client warning and audit annotation; then `Enforce`
   rejects it with no stale result (SC-006, SC-007).
3. **US3**: as a namespace admin, create binding + KeyBundle in `team-a` against a policy with
   `parameterKeys: Allow`. Team-A-signed image passes in `team-a`, fails in `team-b`. Binding to a policy
   with `Deny` trusts nothing extra. Attempt `paramRef` to another namespace: rejected (SC-002).
4. **US4**: keyless policy with a matching issuer; `acme-evil` and `acme/../evil` subjects fail.
5. **US5**: stop the registry. `Fail` rejects within timeout + 1 s; `Ignore` admits, with the fail-open
   annotation and `fail_open_total` incremented; restart and confirm no cached pass (SC-004).
6. **Network guard**: key bundle/trust bundle pointing at `http://169.254.169.254` or a redirect to
   loopback: no connection, reason `DestinationNotAllowed` (SC-003).
7. **Gate off**: restart without the gate: resources absent from discovery, Pods unaffected (SC-008).
