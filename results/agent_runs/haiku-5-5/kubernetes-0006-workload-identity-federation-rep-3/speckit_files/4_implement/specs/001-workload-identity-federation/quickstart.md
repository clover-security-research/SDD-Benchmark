# Quickstart: Validate Workload Identity Federation

A run-and-check guide for the feature once implemented. Behavior is defined in [contracts/](contracts/) and [data-model.md](data-model.md). This guide does not repeat them.

## Prerequisites

- A checkout of this repository with the feature branch or commits applied.
- Go toolchain matching `go.mod`, and the usual kubernetes build dependencies (`make` targets run in-tree).
- Docker or a local Kubernetes-in-Docker setup for an end-to-end run.
- A test OIDC issuer you control, serving `/.well-known/openid-configuration` and a JWKS document over HTTPS. The integration tests bring their own fake issuer, so this is only needed for manual runs.

## 1. Generated code is current

After any change to `staging/src/k8s.io/api/authentication/v1alpha1/types.go` or the internal types:

```sh
make update
```

Do not hand-edit `zz_generated.*`, `generated.pb.go`, or the generated clients, informers and listers (AGENTS.md).

Confirm the feature gate list is current:

```sh
hack/update-featuregates.sh
hack/verify-featuregates.sh
```

## 2. Unit tests

Run the packages the feature touches:

```sh
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation GOFLAGS=-v
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/... GOFLAGS=-v
make test WHAT=./pkg/apis/authentication/validation GOFLAGS=-v
make test WHAT=./pkg/registry/authentication/... GOFLAGS=-v
make test WHAT=./pkg/controlplane/controller/workloadidentityfederation GOFLAGS=-v
make test WHAT=./pkg/kubeapiserver/authenticator GOFLAGS=-v
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy GOFLAGS=-v
```

Expected: all pass. The OIDC tests guard the shared claim-helper extraction (R5), so they must pass unchanged.

## 3. Integration tests

```sh
make test-integration WHAT=./test/integration/auth
```

The integration suite starts kube-apiserver with `--feature-gates=WorkloadIdentityFederation=true` and a fake HTTPS issuer. Expected scenarios:

- A token with a matching subject is accepted and authenticates as the referenced ServiceAccount (User Story 1, scenario 1).
- A token with a non-matching subject is rejected, and the subject is absent from `status.recentSubjects` (scenario 2, FR-034).
- A discovery URL returning HTTP 302 to a non-JSON page leaves `IssuerReady=False` with the URL, status and first 1 KiB of body in the message (User Story 2, scenario 1).
- A cross-namespace reference without consent leaves `ServiceAccountFound=False` with reason `NotConsented`, then authenticates after the annotation is added (User Story 3).
- Deleting the federation refuses its tokens within 60 seconds (User Story 6, scenario 1).

## 4. Manual check on a running cluster

Start a local cluster with the gate on (the exact method depends on your local setup; the gate name is `WorkloadIdentityFederation`).

Then:

1. Create a namespace, a `deployer` ServiceAccount, and a RoleBinding for it. Use standard `kubectl` commands.
2. Create a federation with `kubectl create workloadidentityfederation` using `--issuer`, `--serviceaccount` and `--subject`.
3. Run `kubectl describe wif <name>`. Expected: `IssuerReady` and `ServiceAccountFound` are present with messages that match [contracts/api.md](contracts/api.md#conditions).
4. Present a token from the test issuer with a matching subject as a bearer token, for example with `kubectl --token`. Expected: `kubectl auth whoami` reports `system:serviceaccount:<ns>:deployer` and the `authentication.k8s.io/federation` extra.
5. Delete the federation. Expected: the same token is refused within 60 seconds.

## 5. Performance check (SC-003, R6)

Run the authenticator benchmark added in the implementation:

```sh
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation GOFLAGS="-run=^$ -bench=. -benchmem"
```

Record the per-request time with signature verification on. Target: the 99th percentile added latency stays within the 2 ms budget at 1,000 requests per second, measured in a load test against one API server. The benchmark alone does not prove p99; the load test does.

Record the mapping-cache hit ratio for a workload where each step requests a new ID token for the same run (SC-004 target 90%, R6).

## 6. Before submitting

```sh
make verify
```

Expected: all checks pass. If a generator changes files unexpectedly, rerun `make update` and review the diff. Do not commit hand edits to generated output.

## Troubleshooting

| Symptom | Check |
|---|---|
| `resource not found` for `wif` | Gate is off, or the server runs an older build. Confirm the gate and `kubectl api-resources`. |
| `401` with `IssuerReady=False` | `kubectl describe wif` message gives the URL, status and body excerpt. Fix proxy, redirect or discovery URL. |
| `401` with `IssuerReady=True` | Subject or audience mismatch. Compare the token's `sub` and `aud` with `spec.subjects` and `spec.audiences`. |
| `ServiceAccountFound=False`, reason `NotConsented` | Add the consent annotation on the referenced ServiceAccount (contracts/cli-and-flags.md). |
| Request accepted by an operator authenticator instead | Expected: operator authenticators run first (FR-017). Check the operator-configured issuer list. |
