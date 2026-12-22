# Alpha validation guide

Run after implementation on a disposable Linux test cluster with etcd, a compatible container runtime, kubectl from the checkout and existing workload images. Use an HA control plane with shared etcd for concurrency and failover cases. Enable the `WorkloadAccess` feature gate on kube-apiserver and kube-controller-manager, enable `access.k8s.io/v1alpha1`, and enroll the `incident` namespace through operator configuration. Set short retention for the cleanup trial and configure a local test notification receiver. Configure authenticated contexts `engineer`, `lead`, `viewer` and `operator` with distinct stable UIDs and the roles in the [contract](contracts/access.md).

Remove the engineer's standing exec, attach and port-forward grants, including grants inherited through groups. Check both get and create on the Pod subresources as well as Pod proxy, kubelet and impersonation permissions. Before filing, attempt ordinary exec, attach and port-forward and verify denial. An unenrolled control namespace with its existing grants should still behave normally.

Save the following as `request.yaml` and ensure `deployment/demo` is running in the enrolled namespace.

```yaml
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessRequest
metadata:
  name: drill
spec:
  reason: Validate incident access
  targets:
    - kind: Deployment
      name: demo
      actions: [exec]
```

```sh
export KUBECTL_ACCESS=1
kubectl --context operator api-resources --api-group=access.k8s.io
kubectl --context engineer -n incident access request -f request.yaml
kubectl --context engineer -n incident access describe drill
kubectl --context lead -n incident access approve drill
kubectl --context engineer -n incident exec deploy/demo -- echo drill
kubectl --context viewer -n incident access describe drill
kubectl --context viewer -n incident access replay drill --session "$SESSION_UID"
```

Set `SESSION_UID` from the session list in the describe output. Confirm denial before approval and on attempted self-approval, and verify replay and requester/approver attribution. Use fresh requests where a trial needs unused allowance.

| Trial | Exercise | Expected result |
| --- | --- | --- |
| Last slot | On a one-session request start ordinary exec and console exec concurrently through different apiservers. Obtain the console credential via `access credential`. Force a failed handshake in a separate run | At most one established session. A failed pre-establishment handshake releases the allowance |
| Termination | Repeat with explicit completion, explicit revocation and short expiry while exec remains open. Continuously attempt fresh opens. Fail over an apiserver in a separate run | Zero opens after the terminal transition, stream closure within 30 seconds |
| Revisions and replacement | Keep a stream open while applying a reduction and an expansion via `kubectl patch`. Review history before and after approval. Replace a controller with the same name and separately roll its Pods | Reductions constrain fresh opens and additions require approval. Existing streams survive routine edits. New child Pods of the original controller qualify |
| Transport and capture | Exercise attach, exec and forwarding over both supported transports. Delay interactive output and forward bytes in both directions. Inject recording storage failure in the integration test | Replay preserves timing and channels. Forwarding shows timestamps, ports and counters. Capture failure closes the stream and leaves an incomplete record |
| Node | Try namespace approval for a node with a qualifying Pod and one without. Separately approve host diagnostics as the operator where admission permits | Namespace approval yields a confined environment. Other node access requires cluster approval. Completion removes the diagnostic Pod |
| History and lifecycle | Use `access watch`, deny one request and leave a sev1 request undecided for ten minutes. Inspect Events, hook delivery, audit metadata and metrics. End a request and wait out test retention | One escalation without approval, attributable audit entries and removal of request and captures at retention |
| Delegation and access checks | Try using the console credential after scope reduction, closure and on unrelated endpoints. Test a lost authorization store and an unauthorized viewer | Each open requires verified current coverage. Unrelated calls and unauthorized reads are refused |

Use `make test WHAT=./pkg/registry/core/pod/rest` for Pod connect regression coverage and `make test-integration WHAT=./test/integration/workloadaccess` for the planned feature suite. In pilot drills, time filing to the first usable session and track first-attempt success for engineers, approvers and reviewers. Compare the results with the 95% within two minutes and 90% first-attempt targets in the specification.
