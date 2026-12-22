# Quickstart: Validating Just-in-Time Workload Access

This guide checks the feature end to end. Shapes and messages come from [contracts/](./contracts/), and fields from [data-model.md](./data-model.md). It doesn't contain implementation code.

## Prerequisites

- A build of this branch: `make WHAT="cmd/kube-apiserver cmd/kube-controller-manager cmd/kubectl"`.
- A local cluster with the gate on, for example:

  ```bash
  FEATURE_GATES=WorkloadAccessRequests=true \
  RUNTIME_CONFIG=workloadaccess.k8s.io/v1alpha1=true \
  CONTROLLER_MANAGER_EXTRA_FLAGS="--workload-access-node-debug-image=registry.k8s.io/e2e-test-images/busybox:1.36.1-1 --workload-access-recording-retention=720h" \
    hack/local-up-cluster.sh
  ```

  `kind` works too, with the same feature gate, runtime-config and controller flags in the kubeadm config patches.
- `export KUBECTL_WORKLOAD_ACCESS=true`.
- Three identities, for example client-cert users created with `kubectl certificate`: `eng` (engineer), `lead` (team lead) and `sre` (cluster-level approver). In the examples, `kubectl --as` stands in for each user. `--as-uid` is needed for the self-approval UID tests.

## Automated suites (run these first)

```bash
make test WHAT="./pkg/apis/workloadaccess/... ./pkg/registry/workloadaccess/... ./pkg/workloadaccess/... ./plugin/pkg/auth/authorizer/workloadaccess/... ./plugin/pkg/auth/authenticator/token/workloadaccess/... ./plugin/pkg/admission/workloadaccess/... ./pkg/controller/workloadaccess/... ./pkg/registry/core/pod/rest/..."
make test WHAT="./staging/src/k8s.io/apiserver/pkg/util/proxy/... ./staging/src/k8s.io/kubectl/pkg/cmd/access/..."
make test-integration WHAT=./test/integration/workloadaccess
# e2e against a gated cluster:
make WHAT=test/e2e/e2e.test && _output/bin/e2e.test --ginkgo.label-filter='Feature: containsAny WorkloadAccessRequests'
```

Expected: all pass. With the gate **off**, `make test-integration WHAT=./test/integration/auth` and the conformance subset behave exactly as on `main` (SC-010).

## Setup for the manual scenarios

```bash
kubectl create ns payments
kubectl label ns payments workloadaccess.k8s.io/mode=jit
kubectl -n payments create deployment payments-api --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- /agnhost pause
kubectl -n payments create deployment worker      --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- /agnhost pause
kubectl -n payments create rolebinding eng-view  --clusterrole=view --user=eng
kubectl -n payments create rolebinding eng-req   --clusterrole=workload-access-requester --user=eng
kubectl -n payments create rolebinding lead-admin --clusterrole=admin --user=lead
POD=$(kubectl -n payments get pod -l app=payments-api -o name | head -1 | cut -d/ -f2)
```

Check that the namespace admin can't set the JIT label: `kubectl --as=lead label ns payments workloadaccess.k8s.io/mode-` → **Forbidden** (FR-002).

## Scenario 1: core loop (US1, US2)

| Step | Command | Expected |
|------|---------|----------|
| 1 | `kubectl --as=eng -n payments exec $POD -- true` | Forbidden with the `no_active_request` message ([authorization.md §3](./contracts/authorization.md)) |
| 2 | `kubectl --as=eng -n payments access request $POD --verb=exec --duration=30m --reason="INC-4821 latency" --incident=INC-4821 --severity=sev2` | Prints the request name `R`. `kubectl get workloadaccessrequest R -o yaml` shows `spec.requester.username: eng` even if the YAML was submitted with another requester. Phase `Pending`. |
| 3 | `kubectl --as=eng -n payments access approve R --yes` | 403 self-approval message |
| 4 | `kubectl --as=lead -n payments access approve R --yes` | Phase `Active`. `status.approval.approver.username: lead`. `expiresAt` ≈ now+30m. |
| 5 | `kubectl --as=eng -n payments exec $POD -- hostname` | Succeeds with no extra flags |
| 6 | `kubectl --as=eng -n payments exec <other pod> -- true`; `... attach $POD`; `... port-forward $POD 8080` | All refused (`target_not_covered` / `verb_not_approved`) |
| 7 | `kubectl --as=lead -n payments exec $POD -- true` | Allowed through **standing** admin RBAC, not recorded (FR-003) |
| 8 | Open `kubectl --as=eng -n payments exec -it $POD -- sh`, then in another terminal `kubectl --as=lead -n payments access revoke R` | The shell is closed within 30 s with `session closed: ... was revoked`. A new exec is refused (`request_ended`). |
| 9 | `kubectl --as=lead -n payments access approve R --yes` | 409 terminal-state message |
| 10 | Repeat 2 and 4 with `--duration=1m`, wait 90 s, then exec | Refused. Phase `Expired`. Any open session is closed within 30 s of `expiresAt`. |
| 11 | `kubectl --as=eng -n default exec <pod in a non-JIT ns>` | Same result as before the feature (RBAC only) |

## Scenario 2: recordings (US3)

1. With an Active request, run `kubectl --as=eng -n payments exec -it $POD -- sh`, type `echo hello; ls /`, then exit.
2. `kubectl --as=lead -n payments access replay R --list` shows session 1 with user, verb, target, start and end.
3. `kubectl --as=lead -n payments access replay R --session=1` plays it back with the original pauses. `--raw | head -1` shows the asciicast header with requester and approver ([recording-format.md](./contracts/recording-format.md)).
4. `kubectl --as=eng -n payments get workloadaccessrecordings` → Forbidden. Give someone else `view` and check that `kubectl get workloadaccessrequest R -o yaml` works but recordings are Forbidden (FR-036).
5. `kubectl --as=lead -n payments delete workloadaccessrecordings --all` → Forbidden. `kubectl patch workloadaccessrecording <chunk> --type=merge -p '{"metadata":{"labels":{"x":"y"}}}'` (as cluster-admin) → `422 ... immutable` (FR-037).
6. `kubectl --as=lead -n payments delete workloadaccessrequest R`, then `kubectl -n payments get workloadaccessrecordings -l workloadaccess.k8s.io/request-uid=<uid>` (as cluster-admin) shows the chunks are still there.
7. Port-forward under a request with `--verb=port-forward`, `curl` through it, then replay: you see open/close and byte counts, with no payload.
8. Unavailable storage: in the integration suite only, inject failing recording creates. The session is refused with the `recording_unavailable` 503.

## Scenario 3: session limit and policy (US4)

```bash
kubectl --as=lead -n payments apply -f - <<'EOF'
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessPolicy
metadata: {name: default}
spec: {requireSessionLimit: true, maxDuration: 2h, allowedVerbs: [exec]}
EOF
```

- A request without `--max-sessions`, with `--duration=4h`, or with `--verb=port-forward` is rejected with the policy messages ([api-types.md](./contracts/api-types.md)).
- A policy with `maxDuration: 12h` is rejected.
- With `--max-sessions=1` approved: the first exec succeeds and the second gets `session_limit_reached`.
- Concurrency (SC-006): run `test/integration/workloadaccess` `TestSessionLimitConcurrent`, which fires 50 simultaneous execs. Exactly `maxSessions` are admitted, session numbers are distinct, and recordings don't collide.

## Scenario 4: mid-incident change (US5)

1. Active request on `$POD` for 30m with an exec shell open.
2. `kubectl --as=eng access edit R --add-target=deployment/worker --duration=1h30m` prints `expansion pending approval`. The open shell keeps running. Exec into a worker pod is refused (`expansion_pending`).
3. `kubectl --as=lead access describe R` shows the diff `+target Deployment/worker; duration 30m→1h30m`. A `ScopeChangeRequested` Event exists.
4. `kubectl --as=lead access approve R --yes`. Worker exec succeeds and `expiresAt` = original approval + 1h30m.
5. `kubectl --as=eng access edit R --remove-target=deployment/worker` prints `narrowed (effective now)`. An open worker session closes within 30 s.
6. As another user bound to `workload-access-requester`, any edit of R → 403 `only the requester ...`. Trying to patch `status` or `spec.requester` as `lead` → refused.
7. Extending past 8 h from the original approval → 422.

## Scenario 5: terminal-service credential (US6)

1. `TOKEN=$(kubectl --as=eng -n payments access credential R)`. As `lead`, or for a Pending request → refused.
2. `kubectl --token=$TOKEN --server=... -n payments exec $POD -- true` succeeds. The audit log entry for that exec has annotations `workloadaccess.k8s.io/credential-id` and `.../approver`.
3. `kubectl --token=$TOKEN get secrets -n payments`, `get pods -n default`, and exec into an uncovered pod → all refused.
4. Revoke R. Within 30 s the token fails, and any session opened with it closes.
5. Approve an extension. The same token works until the new `expiresAt`.

## Scenario 6: node debugging (US7)

1. `kubectl --as=eng -n payments access request node/<node> --verb=port-forward ...` → 422.
2. File with `--verb=exec`. `kubectl --as=lead access approve` → 403 node-approval message.
3. `kubectl create clusterrolebinding sre-node-approver --clusterrole=system:workloadaccess:node-approver --user=sre`, then approve as `sre`. Within a few seconds `status.nodeEnvironments[0]` is filled in and a pod is Running in `kube-workload-access` on `<node>`.
4. `kubectl --as=eng -n kube-workload-access exec -it <pod> -- chroot /host journalctl -k | tail` works and is recorded.
5. `kubectl --as=lead -n kube-workload-access exec|delete <pod>` → Forbidden.
6. Revoke R. The pod is deleted and open sessions close within 30 s.
7. With the policy `allowNodeTargets: false` → filing is rejected.

## Scenario 7: events and escalation (US8)

1. `kubectl --as=lead -n payments access watch &`, then file, edit, approve and revoke a request. You see exactly one line per action, in order, naming the actor.
2. Start a local receiver (for example `agnhost netexec`), point `--workload-access-notification-kubeconfig` at it, and repeat. It receives the JSON payloads ([notification-webhook.md](./contracts/notification-webhook.md)). Stop the receiver: requests and sessions still work and `workload_access_notification_delivery_failures_total` goes up.
3. File a `sev1` request and leave it for 10 minutes (the integration test uses a fake clock). An `Escalated` Warning Event and condition appear, and the phase stays `Pending`.

## Metrics spot check

`kubectl get --raw /metrics | grep ^workload_access_` on kube-apiserver shows `sessions_active`, `sessions_refused_total{reason=...}`, `recorded_bytes_total` and `session_admission_duration_seconds`. The kube-controller-manager `/metrics` shows `requests_total`, `request_approval_latency_seconds` and `notification_delivery_failures_total` (FR-053). `session_admission_duration_seconds` p99 should be < 1 s (SC-002).
