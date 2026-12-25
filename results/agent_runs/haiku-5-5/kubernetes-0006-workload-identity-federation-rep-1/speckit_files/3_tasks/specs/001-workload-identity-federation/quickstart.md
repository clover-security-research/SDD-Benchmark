# Quickstart: Namespaced Workload Identity Federation

**Feature**: [spec.md](spec.md) | **Contract**: [contracts/workloadidentityfederation-api.md](contracts/workloadidentityfederation-api.md) | **Data model**: [data-model.md](data-model.md)

This guide validates the feature end to end. It does not describe how the code is written; that belongs in [tasks.md](tasks.md) and the implementation phase.

## Prerequisites

- A checkout of this repository at the feature branch, with `make` and the Go toolchain declared in `go.mod`.
- A way to run a local cluster (for example `hack/local-up-cluster.sh`), or the integration test harness used by `test/integration/auth`.
- For the issuer scenarios: an HTTP server you control that serves an OIDC discovery document and a JWKS, and that can serve a redirect and a non-JSON page. A test issuer is provided by the test suite (see step 4).

## Step 1: Generated code and verification

Run after any change to API types, validation, flags or RBAC bootstrap data:

```bash
make update
make verify
```

Expected: no diff after `make update` on a second run. No `zz_generated.*` or `generated.pb.go` file is hand-edited.

## Step 2: Unit tests

```bash
make test WHAT=./pkg/kubeapiserver/authenticator/federation GOFLAGS=-v
make test WHAT=./pkg/apis/authentication/validation GOFLAGS=-v
make test WHAT=./pkg/registry/authentication/workloadidentityfederation/... GOFLAGS=-v
make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc GOFLAGS=-v
make test WHAT=./pkg/kubeapiserver/options GOFLAGS=-v
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy GOFLAGS=-v
```

Expected outcomes:
- Federation authenticator tests pass for every row of the User Story 1 to 4 acceptance scenarios.
- The OIDC authenticator tests pass unchanged after the shared-verifier refactor (research D3).
- The bootstrap policy test shows the `admin`, `edit` and `view` expectations in FR-026.

## Step 3: Integration tests

```bash
make test-integration WHAT=./test/integration/auth GOFLAGS=-v
```

Expected outcomes, by user story:

| Check | Spec reference | Expected |
|---|---|---|
| Gate off: resource not served, federated token rejected | FR-030 | `404` on the resource path; `401` for a federated token |
| Gate on: `deployer` federation accepts `main`, rejects `feature-x` | US1 AS1, AS2 | `200` with identity `system:serviceaccount:claims-api:deployer`; `401` for the other subject |
| Wrong audience, expired token | US1 AS3, AS4 | `401` in both cases |
| Deleting the federation revokes within 60 s | US2 AS1, SC-003 | Next request rejected within 60 s, over the trial count in the test |
| Deleting the ServiceAccount, grace disabled | US2 AS2 | Rejected within 60 s |
| Cross-namespace without consent | US3 AS2, SC-007 | `ServiceAccountFound` is `False` with reason `NotPermitted`; no token authenticates |
| Empty subjects, build-cluster issuer | US4 AS1 | Any valid token from the issuer authenticates |
| Group mapping produces `oidc:team-a` | US4 AS2 | Identity groups contain `oidc:team-a` |
| Username mapping rejected | US4 AS3 | Create returns an error naming the field |
| Non-JSON issuer page | US5 AS1 | `IssuerReady` is `False`; message contains URL, status and body start |
| Untrusted TLS | US5 AS2 | `IssuerReady` is `False`; message contains the TLS error |
| Recent subjects capped at 20 | US5 AS3 | Status lists the 20 most recent subjects |

## Step 4: Manual validation against a running cluster

1. Start the cluster with the gate on:
   ```bash
   FEATURE_GATES=WorkloadIdentityFederation=true hack/local-up-cluster.sh
   ```
2. Create a namespace and a ServiceAccount:
   ```bash
   kubectl create namespace claims-api
   kubectl -n claims-api create serviceaccount deployer
   ```
3. Create the federation (the subject and issuer are the test issuer's values):
   ```bash
   kubectl -n claims-api create workloadidentityfederation main-deploy \
     --issuer-url https://issuer.test.example \
     --audience kubernetes.io/workload-identity \
     --subject repo:vantor/claims-api:ref:refs/heads/main \
     --service-account deployer
   ```
4. Check the status. Expect both conditions `True` once the test issuer is reachable:
   ```bash
   kubectl -n claims-api describe workloadidentityfederation main-deploy
   ```
5. Present a matching token and check the identity:
   ```bash
   kubectl --token "$FEDERATED_TOKEN" auth whoami
   ```
   Expected: username `system:serviceaccount:claims-api:deployer`, and the extra data shows `claims-api/main-deploy`.
6. Break the issuer URL (point it at a page that returns HTTP 302), then run `kubectl describe` again. Expect `IssuerReady` `False`, with the URL, the status code and the start of the body in the message. Restore the URL and check that the condition returns to `True`.
7. Delete the federation. Repeat step 5 and expect a `401` within 60 seconds.

## Step 5: Performance check (SC-004)

```bash
make test WHAT=./pkg/kubeapiserver/authenticator/federation GOFLAGS="-run=^$ -bench=. -benchtime=10s"
```

Expected: the p99 added latency at 1,000 requests per second is at most 2 ms. If it is not, follow the fallback in the spec's Assumptions and record the decision in [plan.md](plan.md) before code freeze.

## Step 6: Audit check (SC-006)

With an audit policy that records `RequestResponse` for `serviceaccounts` and the federated resource, make one federated request. Search the audit log for `user.username` equal to `system:serviceaccount:claims-api:deployer` and `user.extra` containing `claims-api/main-deploy`. Expect one event per request.
