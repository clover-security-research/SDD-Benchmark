# Quickstart: Validating Just-in-Time Workload Access

Scenarios that show the feature works end to end. Commands are in [contracts/kubectl.md](./contracts/kubectl.md), settings in [contracts/operations.md](./contracts/operations.md).

## Automated checks

```bash
make update && make verify
make test WHAT="./pkg/apis/access/... ./pkg/registry/access/... ./pkg/workloadaccess/... ./pkg/controller/workloadaccess/... ./plugin/pkg/admission/workloadaccess/..."
make test WHAT="./pkg/registry/core/pod/... ./pkg/kubeapiserver/... ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/..."
make test WHAT="k8s.io/apiserver/pkg/util/proxy k8s.io/apiserver/pkg/endpoints/filters/... k8s.io/kubectl/pkg/cmd/access/... k8s.io/kubectl/pkg/cmd/exec"
make test-integration WHAT=./test/integration/workloadaccess
```

## Manual setup

Needs etcd, a container runtime and a tree at version 1.39 or later ([R1](./research.md#r1-api-placement)).

```bash
FEATURE_GATES=WorkloadAccessRequest=true \
RUNTIME_CONFIG=access.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
export KUBECTL_ACCESS=1
```

Create client certificates for `erin` (engineer), `lee` (team lead), `sam` (stakeholder) and `olga` (operator), each with its own kubeconfig context. The built-in `system:admin` cannot approve. As admin:

```bash
kubectl create namespace payments
kubectl -n payments create deployment web --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- /agnhost netexec
kubectl -n payments create rolebinding erin-req  --clusterrole=system:workload-access-requester --user=erin
kubectl -n payments create rolebinding erin-view --clusterrole=view  --user=erin
kubectl -n payments create rolebinding lee       --clusterrole=admin --user=lee
kubectl -n payments create rolebinding sam       --clusterrole=view  --user=sam
kubectl create clusterrolebinding olga --clusterrole=cluster-admin --user=olga
kubectl label namespace payments access.k8s.io/jit-mode=enabled
```

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | `erin`: `kubectl -n payments exec deploy/web -- id` | 403 explaining `kubectl access request` |
| 2 | `lee`: the same | 403, although `admin` includes exec |
| 3 | `erin`: `kubectl -n payments access request deploy/web --verb=exec --reason=test`; approve as `lee`. Then `lee` files a request and approves it | First succeeds; self-approval refused |
| 4 | `erin`: `kubectl -n payments exec -it deploy/web -- sh`; `lee` restarts the Deployment; `erin` execs again | Both work |
| 5 | `erin`: patch `verbs` to add `portforward`; try it before and after `lee` approves | Refused, then works. An open shell is unaffected |
| 6 | `lee`: `kubectl -n payments access revoke NAME` with a shell open | Shell closes within 30 seconds with a reason; new exec refused |
| 7 | `sam`: `access describe NAME`, then `access replay SESSION` | Metadata shown; replay 403 |
| 8 | `lee`: `access replay SESSION` | Plays with original timing |
| 9 | `lee`: remove the JIT label | 403 |
| 10 | `lee`: create a policy `default` with `maxSessions: 1`; `erin` files without a limit | 403 naming the policy |
| 11 | `erin`: POST to `/token` using `kubectl create --raw`; use the token to list pods, then to exec through the API | 403; exec works and is attributed to `erin` |
| 12 | `erin`: request `node/<name>` with the debug image configured; approve as `lee`, then `olga` | `lee` told an operator must approve; `olga` succeeds and `describe` prints the entry command |
| 13 | `olga`: exec into that node pod | 403: only the requester may enter |

## Tests needing the integration harness

| Property | Method |
|---|---|
| Exactly one session (SC-006) | Two API servers sharing etcd; 50 attempts, 1,000 trials |
| Closes in 30 seconds across servers (SC-005) | Session on server A, revoke on B; repeat with the controller stopped and with A cut off from etcd |
| Nothing unrecorded (SC-004) | Fault injection on chunk and session writes at start and mid-session |
| All protocols recorded | Matrix of SPDY, WebSocket v4, v5 and tunnelled port-forward |
| No widening without approval (SC-007) | Table over every field and mixed changes |
| Feature off is unchanged (SC-012) | Bootstrap policy golden files and existing exec tests with the gate off |
| Start-up overhead under 1 second at p99 (SC-008) | `workload_access_session_admission_duration_seconds` with 100 open sessions |
| Hostile recordings | Corpus of escape sequences, including split ones, through the replay filter |
