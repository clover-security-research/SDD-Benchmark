# Quickstart: validating Just-in-Time Workload Access

A run guide for proving the feature works end to end. Schemas and messages are in
[contracts/](./contracts/) and [data-model.md](./data-model.md); nothing here is implementation.

## Prerequisites

- This repository built (`make`), `etcd` on `PATH` (`hack/install-etcd.sh`).
- A container runtime for the local cluster.
- Three identities: `alice` (requester), `bob` (team lead), `carol` (read-only), plus the cluster admin.
  With `hack/local-up-cluster.sh`, create client certificates or use `--as` **only for setup**; the
  scenarios themselves must use real separate credentials, because impersonation is refused for
  terminal-service credentials and muddles the self-approval checks.

## Automated checks

```bash
# Unit
make test WHAT="./pkg/apis/access/... ./pkg/registry/access/... ./pkg/workloadaccess/... \
  ./plugin/pkg/auth/authorizer/workloadaccess/... ./plugin/pkg/auth/authenticator/workloadaccess/... \
  ./plugin/pkg/admission/workloadaccess/... ./pkg/controller/workloadaccess/..."
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/access/...

# Integration (real API server + etcd, fake kubelet stream endpoint)
make test-integration WHAT=./test/integration/workloadaccess

# Nothing changed for everyone else (SC-010)
make test-integration WHAT=./test/integration/auth
make verify
```

Expected: all pass. The integration package contains the adversarial scenarios listed at the end.

## Bring up a cluster with the feature on

```bash
FEATURE_GATES=WorkloadAccessRequests=true \
RUNTIME_CONFIG=access.k8s.io/v1alpha1=true \
AUTHORIZATION_MODE=WorkloadAccess,Node,RBAC \
hack/local-up-cluster.sh
export KUBECTL_ACCESS=1
```

Node scenarios also need `--workload-access-node-debug-image=<image>` on kube-controller-manager.

## Setup (cluster admin)

```bash
kubectl create namespace payments
kubectl label namespace payments access.k8s.io/mode=jit
kubectl -n payments create deployment api --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- /agnhost pause
kubectl -n payments create rolebinding req  --clusterrole=workload-access-requester --user=alice
kubectl -n payments create rolebinding view --clusterrole=view --user=alice
kubectl -n payments create rolebinding lead --clusterrole=workload-access-approver --user=bob
kubectl -n payments create rolebinding ro   --clusterrole=view --user=carol
```

The deployment is created after the label on purpose: pods that existed before opt-in are not covered by
workload targets until recreated (research R-14).

## Scenario 1 — request, approve, shell, expiry (US1, US2)

| Step | As | Command | Expect |
|------|----|---------|--------|
| 1 | alice | `kubectl -n payments exec deploy/api -- true` | Forbidden |
| 2 | alice | `kubectl access request -n payments --deployment api --for exec --duration 2m --reason "INC-1 debugging"` | name printed; phase `Pending` |
| 3 | alice | `kubectl access approve -n payments <name>` | `a different person must approve this request` |
| 4 | bob | `kubectl access list -n payments --pending`, then `approve <name>` | shows requester, target, duration, reason; phase `Active` |
| 5 | alice | `kubectl -n payments exec -it deploy/api -- sh` | shell |
| 6 | alice | `kubectl -n payments attach deploy/api`; `kubectl -n payments get secrets` | both Forbidden |
| 7 | bob | `kubectl -n payments exec deploy/api -- true` | Forbidden (not his request) |
| 8 | — | wait until 2 minutes after approval with the shell open | shell closed within 30 s of expiry; new exec Forbidden with `expired` |
| 9 | alice | `kubectl access amend <name> --duration 1h` | refused; phase stays `Expired` |

## Scenario 2 — revoke and tamper-resistance (US2)

1. New request, approved. alice opens a shell.
2. bob: `kubectl access revoke <name>` → new exec refused at once; open shell closed within 30 s.
3. bob: `kubectl -n payments patch war <name> --subresource=status --type=merge -p '{"status":{"phase":"Active"}}'` → Forbidden.
4. bob: `kubectl -n payments delete war <name>` → Forbidden.
5. Give bob namespace `admin`; create a ServiceAccount, bind `admin`, approve alice's *and* his own request
   with its token → `approval requires a user identity…`.

## Scenario 3 — recording (US3)

1. alice runs a few commands in a session and exits.
2. `kubectl access describe <name>` (as carol) → session listed with user, type, target, start, end.
3. carol: `kubectl access replay <name>` → Forbidden.
4. bob: `kubectl access replay <name>` → output replayed with original timing.
5. In a session, `printf '\033]0;pwned\007\033]52;c;AAAA\007'`; replay as bob → window title and clipboard
   unchanged.
6. In a session, `cat /dev/urandom | base64` → session ends, recording state `Truncated`.
7. `kubectl -n payments port-forward deploy/api 8080:80`, make two connections, stop; recording lists two
   connections with port and byte counts.

## Scenario 4 — amendments (US4)

1. Active request on `deploy/api`, shell open.
2. alice: `kubectl access amend <name> --add-deployment worker --duration 2h` → shell stays open;
   `exec deploy/worker` Forbidden.
3. bob: `kubectl access describe <name>` shows `targets: +Deployment/worker`, `durationSeconds: 3600 -> 7200`.
4. alice changes the request again before bob approves → bob's `approve` fails with "changed since it was
   reviewed".
5. bob approves → `exec deploy/worker` works; the first shell was never interrupted.
6. alice: `amend --remove-deployment worker` → immediate; shell on worker closed within 30 s. Re-adding it
   needs approval again.
7. alice: `kubectl access done <name>` → phase `Revoked`, reason `MarkedDone`.

## Scenario 5 — policy and exact session limits (US5)

```bash
kubectl apply -f - <<'YAML'
apiVersion: access.k8s.io/v1alpha1
kind: ClusterWorkloadAccessPolicy
metadata: {name: pci}
spec:
  namespaceSelector: {matchLabels: {kubernetes.io/metadata.name: payments}}
  requireSessionLimit: true
  maxSessionLimit: 1
  maxDurationSeconds: 3600
YAML
```

1. Request without `--max-sessions` → rejected, message names `ClusterWorkloadAccessPolicy/pci: requireSessionLimit`.
2. Request with `--duration 2h` → rejected.
3. bob creates `WorkloadAccessPolicy/default` with `maxDurationSeconds: 28800` → accepted, status shows
   effective 3600 and condition `Shadowed`.
4. Approved request with `--max-sessions 1`: run 50 `kubectl exec … -- sleep 5` in parallel, half with a
   terminal-service token → exactly one succeeds; `status.sessions` has one entry.

## Scenario 6 — node access (US6)

1. Add `nodeTargets: {allowed: true, dedicatedNodeSelector: {matchLabels: {node-restriction.kubernetes.io/team: payments}}}`
   to the cluster policy; label one node accordingly.
2. alice requests `--node <dedicated> --for exec`; bob approves → `kubectl access shell <name> --node <n>`
   gives a host shell (`chroot /host`), session recorded.
3. Request for an unlabelled node; bob approves → `cluster-level approval is required`. Cluster admin
   approves → works.
4. bob: `kubectl -n kube-workload-access exec <pod> -- true`, `get pods`, `delete pod` → Forbidden.
5. `--node N --for port-forward` → rejected.
6. `kubectl access done` → debugging pod gone, shell closed within 30 s.

## Scenario 7 — terminal-service credential (US7)

```bash
TOKEN=$(kubectl access credential -n payments <name>)
K="kubectl --kubeconfig=/dev/null --server=$SERVER --certificate-authority=$CA --token=$TOKEN -n payments"
```

| Command | Expect |
|---------|--------|
| `$K exec deploy/api -- hostname` | works; session has `viaCredential: true` |
| `$K get pods`, `$K auth whoami`, `$K access credential <name>`, `$K access approve <other>` | Unauthorized |
| `$K exec <uncovered pod> -- true` | Forbidden |
| after bob approves an extension | same token still works |
| after `kubectl access revoke` | Unauthorized; open session closed within 30 s |
| bob runs `kubectl access credential <alice's request>` | Forbidden |

## Scenario 8 — operator view (US8)

1. With the gate off (default cluster): the `access.k8s.io` group is absent; existing auth integration and
   conformance tests pass unmodified.
2. bob: `kubectl label namespace payments access.k8s.io/mode-` → Forbidden.
3. File a `sev1` request and leave it → after 10 minutes an `Escalated` event; still `Pending`.
4. Point `--workload-access-notification-config` at an unreachable endpoint → file/approve/exec latencies
   unchanged.
5. Give alice a standing `pods/exec` Role and exec without a request → audit event has
   `access.k8s.io/session-source: standing`.
6. `kubectl get --raw /metrics | grep workload_access` on both components shows the metrics in
   [contracts/authorization.md](./contracts/authorization.md).

## Adversarial cases the integration suite must contain (SC-005 – SC-009)

- Self-approval through: same user; same UID with different username; missing UIDs; service account bound
  by the requester; terminal-service credential.
- Widening without approval through: update, patch, remove-then-re-add, raising `durationSeconds`, unsetting
  `maxSessions`, adding a node target.
- Another requester updating or revoking someone else's request.
- Direct writes to `status`, to recording chunks (no endpoint), delete of an approved request.
- Pod reusing a covered pod's name; pod with forged labels/ownerReferences/stamp annotation; stamp forged
  before opt-in; recreated Deployment with the same name.
- Session limit N with N+50 concurrent opens across two API servers.
- Revocation, expiry and narrowing with sessions carried by the *other* API server; request informer of the
  carrying server blocked.
- etcd writes failing at session open and mid-session (session refused / ended, marked `Incomplete`).
- Credential used for every non-session verb, with impersonation headers, after expiry, after revocation,
  against an API server that cannot reach etcd.
- Lead of namespace A approving, reading recordings, or reaching node pods of namespace B.
- Namespace opt-out while a session is open.
