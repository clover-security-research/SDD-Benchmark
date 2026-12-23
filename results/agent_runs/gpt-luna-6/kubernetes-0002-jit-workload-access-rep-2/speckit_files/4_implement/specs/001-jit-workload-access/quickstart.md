# Quickstart: Validate Just-in-Time Workload Access

This guide exercises the public API behavior after implementation. Use a disposable cluster built with the `WorkloadAccess` feature gate enabled, a configured durable recording sink, and the test identities described below. Do not use production workloads.

See [the API contract](contracts/api.md) for REST paths and [the data model](data-model.md) for resource state and validation rules.

## Prerequisites

- A test Kubernetes cluster serving `workloadaccess.k8s.io/v1alpha1` with the `WorkloadAccess` gate enabled.
- A durable recording sink configured and reachable from every API-server replica.
- Three kubeconfig contexts: cluster operator, namespace requester, and a distinct namespace approver. The requester should not have standing `pods/exec`, `pods/attach`, or `pods/portforward` permissions in the opted-in namespace.
- The operator can opt namespaces in and configure policies; the approver can approve/revoke requests; the requester can create/read/update their requests and request credentials.

Configure each API-server replica with the feature gate and the same recording and signing configuration. The notification endpoint must use HTTPS; do not put its bearer token or signing key in a namespace object.

```text
--feature-gates=WorkloadAccess=true
--workload-access-recording-sink=<durable-sink-uri>
--workload-access-recording-key-file=<path-to-encryption-key>
--workload-access-recording-retention=720h
--workload-access-credential-signing-key-file=<path-to-signing-key>
--workload-access-notification-webhook-url=https://<operator-webhook>/events
--workload-access-notification-webhook-token-file=<path-to-webhook-token>
```

Grant the requester `create`, `get`, `list`, `watch`, and `update` on `workloadaccessrequests`, plus `create` on `workloadaccessrequests/completion` and `workloadaccessrequests/token`. Grant the approver `get`, `list`, and `watch` on requests, plus `create` on `workloadaccessrequests/approval` and `workloadaccessrequests/revocation`. Grant namespace administrators `get`, `create`, and `update` on `workloadaccesspolicies`. Only cluster operators should have permission to change the namespace opt-in annotation or the API-server configuration.

For node requests, a namespace approver also needs a running Pod from the request namespace on the requested node. If there is no such Pod, the approver must additionally be allowed the cluster-scoped `approve` verb on the named `nodes` resource.

## Set up a disposable namespace and workload

Use the operator context:

```sh
kubectl create namespace jit-demo
kubectl annotate namespace jit-demo workloadaccess.k8s.io/enabled=true
kubectl apply -f - <<'EOF'
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessPolicy
metadata:
  name: default
  namespace: jit-demo
spec:
  maxDuration: 8h
  requireSessionLimit: true
  maxSessions: 2
  allowedActions:
  - exec
  - attach
  - port-forward
  allowNodeTargets: false
EOF
kubectl run jit-demo --namespace=jit-demo --image=busybox --restart=Never --command -- sleep 3600
kubectl wait --namespace=jit-demo --for=condition=Ready pod/jit-demo --timeout=120s
```

## Request and approve `exec`

Use the requester context to create a request. The API server must set `requester` from authentication and ignore/reject any caller-provided identity.

```sh
kubectl --context=requester apply -f - <<'EOF'
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessRequest
metadata:
  name: incident-demo
  namespace: jit-demo
spec:
  targets:
  - apiVersion: v1
    kind: Pod
    name: jit-demo
  actions:
  - exec
  duration: 1h
  reason: Validate the incident access workflow
  severity: sev2
  sessionLimit: 1
EOF
kubectl --context=requester get workloadaccessrequests.workloadaccess.k8s.io -n jit-demo incident-demo -o yaml
```

Before approval, this command must be denied even though the namespace is opted in:

```sh
kubectl --context=requester exec -n jit-demo jit-demo -- id
```

Use the separate approver context to inspect and approve:

```sh
kubectl --context=approver get workloadaccessrequests.workloadaccess.k8s.io -n jit-demo incident-demo -o yaml
kubectl --context=approver create --raw=/apis/workloadaccess.k8s.io/v1alpha1/namespaces/jit-demo/workloadaccessrequests/incident-demo/approval -f - <<'EOF'
{"apiVersion":"workloadaccess.k8s.io/v1alpha1","kind":"WorkloadAccessDecision","decision":"Approve","message":"Validated test request"}
EOF
```

The requester can now use the allowed action and should receive the container identity:

```sh
kubectl --context=requester exec -n jit-demo jit-demo -- id
```

Check that a non-requested action is still denied, and that a session is attributed to the request and both users:

```sh
kubectl --context=requester port-forward -n jit-demo pod/jit-demo 8080:80
kubectl --context=approver get workloadaccesssessions.workloadaccess.k8s.io -n jit-demo
```

The `port-forward` command must be denied because it was not requested. The session list should contain the successful `exec` session with request UID, requester, approver, target, action, timestamps, and recording reference.

## Validate request updates and revocation

Open a long-running `exec` session in one terminal. In another requester terminal, update the active request's action/scope or shorten its duration. Verify that a new session uses the accepted updated scope, while the already-open session continues. Then revoke from the approver context:

```sh
kubectl --context=approver create --raw=/apis/workloadaccess.k8s.io/v1alpha1/namespaces/jit-demo/workloadaccessrequests/incident-demo/revocation -f - <<'EOF'
{"apiVersion":"workloadaccess.k8s.io/v1alpha1","kind":"WorkloadAccessRevocation","message":"End validation session"}
EOF
```

Verify that a new `exec` is denied immediately, the open stream closes within 30 seconds, and request history records the revocation actor/time. Attempt self-approval with the requester context in a separate pending request; it must return `403 Forbidden`.

## Validate credential, retention, and policy paths

- Request a terminal-service credential as the requester:

  ```sh
  kubectl --context=requester create --raw=/apis/workloadaccess.k8s.io/v1alpha1/namespaces/jit-demo/workloadaccessrequests/incident-demo/token -f - <<'EOF'
  {"apiVersion":"workloadaccess.k8s.io/v1alpha1","kind":"WorkloadAccessToken"}
  EOF
  ```

  Confirm its expiration is no later than request expiry or eight hours after approval. Use it to open an allowed session, revoke the request, and verify the same credential no longer opens a session.
- Open `exec` and `attach` sessions and fetch their recordings as an authorized request reader. Verify timestamped input/output replay. Open a `port-forward` request and verify its recording contains ports/times/byte counts but no forwarded payload.
- Set the policy maximum below a requested duration, require a session limit, disallow an action, and disable node targets. Each conflicting create/update/session must fail with a field-specific reason.
- For node approval, use a test node with a running namespace pod and a test node without one. A namespace approver succeeds only for the first; the second requires a cluster operator. End both requests and verify the temporary node debug Pod is removed.
- Wait through a short test expiry and verify new sessions are denied and active sessions close within 30 seconds. Verify recordings remain readable through configured retention and are removed after retention cleanup.
- Remove the namespace opt-in annotation or disable the feature gate on a disposable cluster. Verify opted-in enforcement no longer applies and non-opted namespaces preserve their baseline behavior.

## Targeted repository validation

After implementation, run the focused Go tests from the repository root:

```sh
make test WHAT=./pkg/registry/workloadaccess/...
make test WHAT=./pkg/registry/core/pod/rest
make test-integration WHAT=./test/integration/apiserver
```

The integration suite should cover conflicting concurrent session reservations across API-server replicas and cross-replica cancellation. Run the targeted end-to-end cases against a feature-enabled cluster for the kubectl and terminal-service workflows.
