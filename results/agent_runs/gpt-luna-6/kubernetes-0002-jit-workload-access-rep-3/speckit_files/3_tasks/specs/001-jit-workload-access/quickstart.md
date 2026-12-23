# Quickstart: Validate Just-in-Time Workload Access

This guide describes the Alpha integration validation environment and end-to-end scenarios. Run these after the feature is implemented in the branch.

## Prerequisites

- A built Kubernetes control plane and a test cluster with at least one worker node.
- `WorkloadAccess=true` on every kube-apiserver and `workloadaccess.k8s.io/v1alpha1=true` in API resource configuration.
- A durable cluster-local recording store configured and reachable by every kube-apiserver replica. Admission must fail closed if the store is unavailable.
- A test namespace, `jit-demo`, with an operator-created `WorkloadAccessPolicy` that enables JIT, permits `exec` and `port-forward`, sets a maximum duration and finite session limit, and allows node targets.
- A running Deployment named `api` in `jit-demo`.
- Three kubeconfig identities: requester `alice`, namespace approver `bob`, and unauthorized viewer `mallory`. `alice` and `bob` must have different user UIDs.
- The feature integration test package and its fixtures built by the implementation.

## Start the test cluster

Use the repository's normal local integration-cluster workflow. Configure the API server as above, then confirm discovery and namespace policy:

```sh
kubectl api-resources --api-group=workloadaccess.k8s.io
kubectl get workloadaccesspolicy -n jit-demo
```

Expected: the API resources are present only with the feature enabled; the policy reports `enabled: true` and the configured constraints.

## Request, approve, and open an ordinary session

As `alice`, create a scoped request:

```sh
kubectl --context requester access request create \
  --target deployment/api \
  --action exec \
  --duration 1h \
  --max-sessions 2 \
  --reason "Investigate elevated error rate" \
  --incident INC-1234 \
  --severity sev2
```

Capture the returned request name, then as `bob` approve it:

```sh
kubectl --context approver access request approve REQUEST_NAME
```

As `alice`, open a regular session without JIT-specific flags and review the request history:

```sh
kubectl --context requester exec -n jit-demo deploy/api -- id
kubectl --context requester access request describe REQUEST_NAME
kubectl --context requester access session replay REQUEST_NAME SESSION_NAME
```

Expected: approval records `bob`'s UID and timestamp; exec succeeds and is attributed to the request, `alice`, and `bob`; replay shows timestamped input and output. A second approver identity is required: `alice` attempting to approve her own request is rejected.

## Check denial and atomic session limits

As `mallory`, attempt to read the request and replay its session. As `alice`, issue more sessions than the configured maximum, including concurrent attempts:

```sh
kubectl --context unauthorized access request describe REQUEST_NAME
kubectl --context unauthorized access session replay REQUEST_NAME SESSION_NAME
```

Expected: both unauthorized reads are denied. Of the concurrent sessions, no more than two are admitted; every admitted session has a session record and recording. Attempts after the request expires or is revoked are denied even when using an already-issued terminal credential.

## Update, complete, revoke, and expire

As `alice`, update the target/action/duration within policy, then inspect events:

```sh
kubectl --context requester access request update REQUEST_NAME --duration 30m
kubectl --context requester access request events REQUEST_NAME --watch
```

As `bob`, revoke the request while a session is open:

```sh
kubectl --context approver access request revoke REQUEST_NAME
```

Expected: the update event contains field-level old/new values; future connects fail immediately; open sessions close within 30 seconds on every API-server replica. Requester completion and natural expiry have the same admission and shutdown behavior. A notification destination outage does not alter the request decision or enable access.

## Validate port-forward, node access, and terminal-service credential

- Create and approve a request with `port-forward`; open a regular `kubectl port-forward` session. Expected: recording metadata contains port, connection open/close times, and byte counts; replay is metadata-only.
- Approve a Node target as a namespace approver when a pod from `jit-demo` is on that node. Expected: only exec/attach into the request-owned diagnostic environment succeeds. Repeat with no namespace pod on the node; namespace approval is denied and cluster-wide approval is required.
- As `alice`, request a terminal-service credential for an active request and use it through the configured test terminal client. Expected: the credential is bound to `alice` and the request, cannot exceed the current request scope, and cannot start a session after request end.

## Repository validation commands

Run the targeted Go tests added by implementation:

```sh
make test WHAT=./pkg/apis/workloadaccess/...
make test WHAT=./pkg/registry/workloadaccess/...
make test WHAT=./pkg/registry/core/pod/rest
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/access/...
make test-integration WHAT=./test/integration/workloadaccess
```

Expected: validation/strategy tests cover rejected identities and transitions; registry tests cover storage and atomic session admission; connect tests cover scope, fail-closed recording, and shutdown; CLI tests cover each command; integration tests cover approval, ordinary workload sessions, recording/replay, policy, expiry, revocation, node eligibility, and terminal-service attribution.

For generated API artifacts, run the repository generator workflow (`make update`) after editing source API definitions; do not hand-edit generated files. Do not run `go mod tidy`.
