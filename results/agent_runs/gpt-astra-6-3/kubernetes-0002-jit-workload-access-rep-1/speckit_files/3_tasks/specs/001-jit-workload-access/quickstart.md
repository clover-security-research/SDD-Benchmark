# Validation and migration

Run after implementation from the repository root with Go 1.27, make, etcd and the built kubectl. Use a disposable two-apiserver cluster with synchronized clocks, matching [Alpha configuration](contracts/access.md), trusted reviewer group, pinned debug image, Metadata audit and controller leadership enabled.

```sh
make test WHAT='./pkg/registry/access/... ./pkg/controller/workloadaccess ./staging/src/k8s.io/kubectl/pkg/cmd/access'
make test-integration WHAT=./test/integration/workloadaccess
export KUBECTL_ACCESS=1
kubectl create namespace jit
kubectl -n jit run demo --image=busybox:1.36 -- sleep 86400
kubectl -n jit wait --for=condition=Ready pod/demo --timeout=120s
kubectl -n jit create rolebinding responders --clusterrole=workload-access-requester --user=dana
kubectl -n jit create rolebinding readers --clusterrole=view --user=dana --user=viewer
kubectl -n jit create rolebinding reviewers --clusterrole=admin --user=lee
```

Use authenticated contexts dana, lee and viewer with matching usernames and distinct stable UIDs. Review sensitive recording readership and host trust before enrolling. Disable nodes via policy on shared infrastructure. Inventory RoleBindings, ClusterRoleBindings, aggregated roles, groups, wildcard grants and other authorizers. Replace standing responder permissions with narrower bindings at their source. Check every responder context before enrollment. Any yes below blocks migration. Preserve an unenrolled control namespace for comparison.

```sh
for verb in get create; do
  for op in exec attach portforward; do
    kubectl --context=dana -n jit auth can-i "$verb" pods/demo --subresource="$op"
  done
done
kubectl label namespace jit access.k8s.io/mode=jit
kubectl --context=dana -n jit access request drill --target Pod/demo --operations exec --reason dispatch --incident-ref INC-4821 --duration 30m --max-sessions 1
kubectl --context=dana -n jit exec demo -- id
kubectl --context=dana -n jit access approve drill
kubectl --context=lee -n jit access approve drill
kubectl --context=dana -n jit exec -it demo -- sh
```

Expect both preapproval attempts to fail. Run id in the shell. In a second terminal try the same exec again (must fail), then run the following with KUBECTL_ACCESS=1.

```sh
kubectl --context=lee -n jit access revoke drill
kubectl --context=viewer -n jit access describe drill
kubectl --context=viewer -n jit access replay drill --session 1
kubectl --context=dana -n jit exec demo -- id
```

Expect closure within 30 seconds, timed activity with both identities and immediate reconnect refusal. Repeat with unique names ten times. Require nine shells within two minutes from filing, independent local review and replay.

## Required integration suite outcomes

- Race decisions and simultaneous direct/delegated opens across servers. Exactly one single-use success, no refund, failed handshake free. Verify deterministic overlapping grant selection, ownership churn and zero scope violations across protocols.
- Exercise deny, self-review with elevated rights, policy errors, escalation at ten minutes, extensions, removal, shortening, done and expiry. Preserve live streams on routine edits. Restart servers and simulate watch loss. Check original credential intersection and eight-hour ceiling.
- Compare occupied and vacated nodes in a restricted namespace. Assert cluster review fallback, ordinary pod restrictions and debug cleanup. Compare unenrolled and gate-off behavior to baseline.
- Inject recorder and hook failures. Verify incomplete evidence and stream shutdown only for capture failures, ordered multi-index replay, port counts without payload, Events, audit annotations and metric deltas. Advance fake clock across retention and verify joint disappearance.
