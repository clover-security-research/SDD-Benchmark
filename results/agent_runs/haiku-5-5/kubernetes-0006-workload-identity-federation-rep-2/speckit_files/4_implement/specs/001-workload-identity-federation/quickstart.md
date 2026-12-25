# Quickstart: Validate Namespaced Workload Identity Federation

**Feature**: `001-workload-identity-federation` | **Date**: 2026-12-24

This guide runs the feature end to end. It assumes the implementation from [plan.md](./plan.md) is in place. Object shapes are in [contracts/workloadidentityfederation-v1alpha1.yaml](./contracts/workloadidentityfederation-v1alpha1.yaml). Behaviour rules are in [data-model.md](./data-model.md).

## Prerequisites

- A checkout of this repository on the feature branch, built with `make`.
- A local control plane you can start with the feature gate, e.g. `hack/local-up-cluster.sh`. Pass `--feature-gates=WorkloadIdentityFederation=true` to kube-apiserver. Confirm the script passes apiserver flags through before relying on it.
- Two issuers you control, for the positive and negative cases. One is a test OIDC issuer that serves discovery and a JWKS and can sign tokens with a `repo:org/app:ref:refs/heads/main` subject and a `feature-x` subject. The other is an HTTP server that returns HTML with status 200 and one that refuses connections.
- A cluster admin account for setup, and a namespace admin account for the team namespace.

## Setup commands

```bash
# Build and unit-test the new packages (see plan.md Technical Context)
make test WHAT=./pkg/kubeapiserver/authenticator/federation GOFLAGS=-v
make test WHAT=./pkg/registry/authentication/workloadidentityfederation
make test WHAT=./pkg/apis/authentication/validation

# Integration tests for the API and authenticator, run in-process
make test-integration WHAT=./test/integration/auth

# Start the control plane with the gate on (adapt to your dev cluster script)
hack/local-up-cluster.sh   # with --feature-gates=WorkloadIdentityFederation=true on kube-apiserver
```

## Scenario 1: Namespace admin sets up CI trust without a restart (US1, SC-001)

1. As the namespace admin of `claims-api`, confirm the `deployer` ServiceAccount and its RoleBinding exist.
2. Create the federation in the team namespace using `kubectl create workloadidentityfederation` (or `kubectl apply` with the contract shape). Use the test issuer, subject `repo:org/app:ref:refs/heads/main`, and `serviceAccountRef` `deployer`.
3. Wait for `IssuerReady=True` and `ServiceAccountFound=True`:

   ```bash
   kubectl -n claims-api describe workloadidentityfederation ci-main-branch
   ```

**Expected**: Both conditions `True` within a few seconds. No control-plane restart.

## Scenario 2: A pipeline token from the right branch works; another branch is rejected (US1 AC1–2, FR-015)

1. Mint a token from the test issuer with subject `repo:org/app:ref:refs/heads/main`, the default audience `kubernetes.io/workload-identity`, and a valid expiry.
2. Call the API with it, for example by listing pods in the team namespace:

   ```bash
   kubectl --token="$TOKEN" -n claims-api get pods
   ```

3. Repeat with a token for `repo:org/app:ref:refs/heads/feature-x`.

**Expected**: Step 2 succeeds and the request is authorized exactly as `system:serviceaccount:claims-api:deployer` (RBAC decides). Step 3 returns `401 Unauthorized`.

## Scenario 3: Whoami and TokenReview report the same identity (FR-020, FR-031)

```bash
kubectl --token="$TOKEN" auth whoami
```

**Expected**: The username is `system:serviceaccount:claims-api:deployer`, and the extra attributes include `authentication.k8s.io/federation` with `claims-api/ci-main-branch` (the federation's `<namespace>/<name>`). The same identity comes back from a TokenReview.

## Scenario 4: Diagnose a broken issuer from status alone (US2, SC-005)

1. Create a federation pointing at the HTML 200 issuer, then one pointing at the refused-connection issuer.
2. Read each federation's status:

   ```bash
   kubectl -n claims-api describe workloadidentityfederation broken-html
   kubectl -n claims-api describe workloadidentityfederation broken-refused
   ```

**Expected**: `IssuerReady=False`. For the HTML case the message names the URL, `HTTP 200`, and the first part of the HTML body. For the refused case it names the URL and the dial error text. Neither message needs API server logs.

## Scenario 5: Missing ServiceAccount opt-in blocks cross-namespace creation (US3 AC1, SC-007)

1. As the `ci-system` admin, create a federation that references `claims-api/deployer` in namespace `ci-system`, with no opt-in on the ServiceAccount.
2. Add the opt-in as the `claims-api` admin:

   ```bash
   kubectl -n claims-api annotate serviceaccount deployer authentication.kubernetes.io/federation-namespaces=ci-system
   ```

3. Repeat the create.

**Expected**: Step 1 is rejected with a message naming the annotation key and the namespace to add. Step 3 succeeds.

## Scenario 6: Revocation within 60 seconds (FR-033, SC-003)

1. Keep a valid token running against the cluster in a loop.
2. Delete the federation, or remove the opt-in annotation.
3. Time how long until requests with that token return `401`.

```bash
kubectl -n claims-api delete workloadidentityfederation ci-main-branch
```

**Expected**: `401` within 60 seconds on every API server. Repeat with the opt-in removed to confirm the cross-namespace path.

## Scenario 7: Gate off changes nothing (SC-008, FR-037)

1. Restart the kube-apiserver without the gate.
2. Try to list federations and use a previously valid federated token.

**Expected**: `kubectl get workloadidentityfederations` reports that the resource is not served. Federated tokens return `401`. Ordinary ServiceAccount tokens and operator-configured OIDC tokens are unaffected.

## Scenario 8: Latency budget (SC-004)

```bash
go test -run=^$ -bench=BenchmarkFederatedAuthenticate ./pkg/kubeapiserver/authenticator/federation/
```

**Expected**: Per-request overhead of federated authentication over ordinary token verification is within the 2 ms p99 target at 1,000 requests per second per API server. If it is not, see the escalation in [research.md](./research.md) R-08 (optimise verification; do not skip it).

## Verification status

- Covered by automated tests: Scenarios 2 (accept and reject paths), 3 (TokenReview and identity), 5 (opt-in), 7 (gate off), and 8 (benchmark). The integration suite is `make test-integration WHAT=./test/integration/auth KUBE_TEST_ARGS="-run=TestWorkloadIdentityFederation"` and needs `etcd` on `PATH`.
- Not run on a live cluster: Scenarios 1, 4, 6. Scenario 4 (diagnosis from status) is covered by unit tests of the status writer, not end to end.
- Deviations from the steps above: the gate is `1.38` in this tree (see research.md D-1), so the gate version the commands rely on differs from the spec text.

## Troubleshooting

| Symptom | Where to look |
|---------|---------------|
| `IssuerReady=False` with `NotYetFetched` for a long time | Leader election: the status writer is on the instance holding `kube-system/workload-identity-federation-status`. |
| Token rejected after a rotation | `IssuerReady` should be `True` after an unknown-`kid` refresh (rate-limited to once per minute per issuer, D10). Wait a minute and retry. |
| Tokens rejected after an apiserver restart while a ServiceAccount is missing | Expected under O-3: grace tombstones are not persisted. Recreate the ServiceAccount. |
| Federated token accepted by the wrong identity | Federations are tried in creation order (FR-013). Check `metadata.creationTimestamp`. |
