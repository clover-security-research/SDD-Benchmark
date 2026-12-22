# Alpha Validation Quickstart

Run after implementation with a kubectl built from the same checkout and a disposable Linux cluster. Enable `WorkloadAccessRequests=true` on every API server and controller manager and serve `access.k8s.io/v1alpha1=true` through API server runtime config. Enable audit delivery and configure a short retention period for the cleanup drill. Set up separate kubeconfig contexts named `operator`, `requester`, `approver` and `viewer` with stable, distinct human UIDs and the roles in the [interface contract](contracts/workload-access.md). Give the requester Pod read access and remove standing session permissions. Provision a running Pod named `fixture` with a shell and a TCP listener on port 8080 in namespace `jit-drill`.

## Request, approve and record

```bash
kubectl --context operator label ns jit-drill access.k8s.io/jit=true
wa() {
  local context="$1"
  shift
  kubectl --context "$context" -n jit-drill alpha workload-access "$@"
}
wa requester request incident --target pod/fixture --operation exec \
  --reason 'incident drill' --duration 5m --max-sessions 1
wa requester approve incident
kubectl --context requester -n jit-drill exec fixture -- true
wa approver approve incident
kubectl --context requester -n jit-drill exec -i fixture -- sh -c 'read line; echo "$line"; echo err >&2' <<< drill
kubectl --context requester -n jit-drill exec fixture -- true
wa viewer describe incident
```

Expect requester approval and pre-approval exec to fail. The first approved exec prints `drill` and `err` on separate streams. The last exec is forbidden. Use the session ID from describe to run `wa viewer replay incident --session SESSION_ID`. Verify input, both output streams, event times and the named approver. Use viewer watch to observe state transitions.

## Exercise the remaining boundaries

- Create a fresh request with a cap of one. Start simultaneous exec clients through different API servers. Exactly one should be admitted to the healthy fixture. With a fresh grant, cause a pre-admission upstream connection failure and then retry against the restored fixture. The retry should be admitted. Repeat with legacy standing session RBAC added to verify that it cannot authorize a second session.
- Approve another grant with exec, attach and port-forward. Capture a live exec with `kubectl exec -it fixture -- sh`, attach to a dedicated long-running interactive fixture using `kubectl attach -it fixture`, and transfer data to the listener using `kubectl port-forward fixture 18080:8080`. Replay each session and verify channel timing or port connection times and directional byte totals.
- While an approved session runs, use `kubectl --context requester -n jit-drill edit workloadaccessrequest incident` on a fresh active incident. Narrow the scope, check the viewer-visible diff and verify the open session continues. Propose an expansion and check that it becomes usable only after approval. Use `wa approver revoke incident` and time the active client closure. Repeat with `wa requester done incident` and with expiry. New admissions must fail and open streams must close within 30 seconds.
- Mint through the credential action in the contract. Reuse the returned token on a concrete Pod session URL with a WebSocket or SPDY terminal client. Check that it cannot read request or Pod APIs, consumes the same budget, and fails after revocation or loss of current grant state. Repeat across an approved extension within the original ceiling.
- On a node hosting a team Pod, file and approve an isolated node request. Check the reported diagnostic Pod placement and security context, connect through its Pod name and confirm cleanup after grant termination. Attempt namespace approval for host mode and for a node with no team Pod. Both must require `wa approver approve NAME --cluster` from a context with the cluster approval role.
- Deny a fresh pending request. Leave a sev1 request pending for ten minutes and verify one escalation without a grant. Simulate recording store failure during setup and during an active stream. Verify refusal or closure and attributable failure evidence. Wait through short retention and verify removal of both request and recordings.
- Repeat baseline ordinary streaming with the feature off and in a namespace without the opt-in label. Verify existing authorization and transport behavior. In rollout drills measure the proportion of staffed runs under two minutes and verify at least nine of ten pilot pairs finish without platform intervention.

## Automated checks

```bash
make test WHAT='./pkg/apis/access/... ./pkg/registry/access/... ./pkg/registry/core/pod/rest ./pkg/controller/workloadaccess/...'
make test-integration WHAT=./test/integration/workloadaccess
```

The planned integration suite uses real etcd and two API servers. Cover current-state loss, update races, target UID replacement, both client protocols, budget cleanup, injected recorder failures and retention retries. Run the kubectl e2e tests against the configured cluster for the client workflow.
