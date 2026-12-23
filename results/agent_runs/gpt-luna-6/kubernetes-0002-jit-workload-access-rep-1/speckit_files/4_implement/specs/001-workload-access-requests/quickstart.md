# Quickstart: Validate Just-in-Time Workload Access

This guide validates the alpha implementation on a disposable cluster. It assumes the cluster operator has enabled `WorkloadAccessRequests`, configured a healthy durable recording sink, and applied the controller/API-server configuration described in the implementation. A missing sink must make the feature report not-ready and reject sessions.

## Prerequisites

- A disposable Kubernetes cluster with the alpha feature gate enabled on all API servers and controller-manager instances.
- A configured HTTPS/mTLS recording sink reachable from every API server, plus sufficient storage for the test recordings; see [recording-sink contract](contracts/recording-sink.md).
- `kubectl` built with the `access` command group.
- Three identities/contexts: a requester, a namespace approver with `create` on `workloadaccessrequests/approve`, and a cluster operator for node approval tests.
- A test namespace with one Deployment and at least one running pod.

## Enable one namespace

Create a test namespace and a restrictive policy:

```sh
kubectl create namespace jit-demo
kubectl apply -f - <<'EOF'
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessPolicy
metadata:
  name: default
  namespace: jit-demo
spec:
  enabled: true
  maxDuration: 2h
  allowedActions:
  - exec
  - attach
  requireSessionLimit: true
  maxSessions: 5
  allowNodeTargets: false
EOF
```

The policy object opts in the namespace. Existing exec/attach/port-forward behavior in other namespaces must remain unchanged.

## Request, approve, and use an in-scope session

As the requester, submit an access request:

```sh
kubectl --context requester access request create -n jit-demo \
  --workload Deployment/web --action exec --duration 1h --max-sessions 3 \
  --reason 'Investigate elevated error rate' --incident INC-42 --severity sev2
```

As a different namespace approver, inspect and approve it:

```sh
kubectl --context approver access request get REQUEST_NAME -n jit-demo
kubectl --context approver access request approve REQUEST_NAME -n jit-demo
```

As the requester, use the existing Kubernetes workflow:

```sh
kubectl --context requester exec -n jit-demo deployment/web -- id
```

Expected: approval identifies the approver; the exec succeeds and creates a session record. A `port-forward` attempt to the same target is denied because it is outside the approved actions. Access to another workload is also denied, even if the requester has a standing RBAC exec grant. In a namespace without enabled policy, existing RBAC behavior continues.

## Inspect and replay history

As a user authorized to read the request:

```sh
kubectl --context approver access request events REQUEST_NAME -n jit-demo
kubectl --context approver access request sessions REQUEST_NAME -n jit-demo
kubectl --context approver access session replay SESSION_NAME -n jit-demo
```

Expected: history shows submission and approval identities, session start/end, and relevant updates. Replay preserves recorded event order and timing. No token or terminal payload appears in event objects. A separate port-forward session test should expose start/end time, requested port, and byte counts without recording application payload.

## Update and end access

As the requester, update the active request and confirm the field-level event:

```sh
kubectl --context requester access request update REQUEST_NAME -n jit-demo \
  --duration 45m --reason 'Continue investigation'
```

Expected: new sessions use the updated scope and expiration immediately, existing streams continue, and approvers can see a field-level history event. Then complete the request:

```sh
kubectl --context requester access request complete REQUEST_NAME -n jit-demo
```

Expected: new sessions are denied immediately; any open stream is closed within 30 seconds. Repeat with approver revocation and natural expiry. Verify each ending creates history and event notifications are retried independently if the notification endpoint is unavailable.

## Validate terminal-service credentials

While a request is active, as the requester obtain a credential for the terminal service's configured audience using the explicit machine-readable output mode. Deliver it to the test terminal service using the service's secret-handling mechanism; do not put it in shell history or request history. Open an in-scope exec session through the service.

Expected: the session is attributed to the original requester and approver, recorded against the same request, and limited to its current scope. Revoke or expire the request and repeat; the service is denied. Extend the request after issuing a credential and verify the original token still expires at its original expiry.

## Validate node access and recording failure

On a policy that enables node targets, request a node with a pod from the request namespace. Verify a namespace approver can approve, then create a node session and confirm only exec/attach to the server-managed debug pod is allowed. On a node without a pod from the namespace, verify namespace approval is refused and a cluster operator decision is required. End the request and verify the debug pod is removed and its stream closes within 30 seconds.

Finally, make the recording sink unavailable in the disposable environment. New sessions must fail with a specific service-unavailable error and no unrecorded session may proceed. If the sink fails during an active stream, the stream closes and its session/event records the recording failure.

Check the API-server `/metrics` endpoint for the aggregate request outcomes, approval-delay histogram, active-session gauge, and recording-byte counter specified in [contracts/api.md](contracts/api.md). Confirm metrics do not expose request IDs, usernames, approvers, or namespaces as labels; audit events and request history carry that attribution.

## Related design details

- API operations and authorization: [contracts/api.md](contracts/api.md)
- CLI surface: [contracts/cli.md](contracts/cli.md)
- Entity/state validation: [data-model.md](data-model.md)
