# Quickstart: validating Just-in-Time Workload Access

A run guide for proving the feature end to end once it is implemented. Object shapes are in
[data-model.md](./data-model.md); exact responses in [contracts/](./contracts/).

## Prerequisites

- A build of this branch (`make quick-release-images` or `kind build node-image`).
- A cluster started with, on kube-apiserver and kube-controller-manager:
  `--feature-gates=WorkloadAccessRequests=true`, and on kube-apiserver
  `--runtime-config=access.k8s.io/v1alpha1=true`.
- kubectl from the same build, with `export KUBECTL_WORKLOAD_ACCESS=true`.
- Four identities (client certificates or impersonation by a cluster admin for a smoke test):
  `dana` (engineer), `erin` (second engineer), `lee` (team lead), `vic` (read-only), plus the
  cluster admin.

## Setup (cluster admin)

```sh
kubectl create namespace payments
kubectl -n payments create deployment api --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- /agnhost pause
kubectl -n payments run db --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- /agnhost pause

# Opt the namespace in; no node delegation yet.
kubectl apply -f - <<'EOF'
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessEnrollment
metadata:
  name: payments
spec:
  nodeDebugImage: registry.k8s.io/e2e-test-images/busybox:1.37.0-1
EOF

# Read-only plus requester for engineers; admin for the lead; view for the stakeholder.
# Note: no one but lee holds exec here, and lee holds it only through the built-in admin role.
kubectl -n payments create rolebinding eng-view --clusterrole=view --user=dana --user=erin --user=vic
kubectl -n payments create rolebinding eng-req  --clusterrole=workload-access-requester --user=dana --user=erin
kubectl -n payments create rolebinding lead     --clusterrole=admin --user=lee
```

## Scenario 1 — request, approve, use, expire (US1)

```sh
kubectl --as dana -n payments exec deploy/api -- true          # expect: Forbidden
kubectl --as dana -n payments alpha access request inc-1 \
  --target deployment/api --verb exec --duration 5m --reason "latency investigation"
kubectl --as dana -n payments alpha access approve inc-1 --yes  # expect: requester may not approve
kubectl --as lee  -n payments alpha access approve inc-1 --yes
kubectl --as dana -n payments exec deploy/api -- hostname       # expect: pod name
kubectl --as dana -n payments exec db -- true                   # expect: Forbidden (not a target)
kubectl --as dana -n payments port-forward deploy/api 8080      # expect: Forbidden (verb not approved)
kubectl --as erin -n payments exec deploy/api -- true           # expect: Forbidden (not the requester)
kubectl -n payments scale deploy/api --replicas=2               # new pod is covered once Running
sleep 300
kubectl --as dana -n payments exec deploy/api -- true           # expect: Forbidden, request is Expired
```

Repeat the last three lines with kube-controller-manager stopped: the result must be the same.

## Scenario 2 — revoke closes an open session (US2)

```sh
# terminal A
kubectl --as dana -n payments alpha access request inc-2 --target pod/db --verb exec --reason "check"
kubectl --as lee  -n payments alpha access approve inc-2 --yes
kubectl --as dana -n payments exec -it db -- sh
# terminal B
kubectl --as lee -n payments alpha access revoke inc-2
```

Expected: the shell in terminal A closes within 30 s with a message naming the request; a new
`exec` is refused immediately; `approve`, `edit-scope` and `token` on `inc-2` are rejected.

## Scenario 3 — recording and who can read it (US3)

```sh
kubectl --as lee -n payments alpha access describe inc-2          # session list with IDs
kubectl --as lee -n payments alpha access replay inc-2 --session <ID>
kubectl --as vic -n payments alpha access describe inc-2          # expect: allowed, sessions listed
kubectl --as vic -n payments alpha access replay inc-2 --session <ID>   # expect: Forbidden
kubectl --as lee -n payments delete workloadaccessrequest inc-2   # expect: Forbidden
```

In a session, run `printf '\033]0;owned\007'` and confirm replay shows `^[]0;owned^G` as text and the
terminal title does not change.

## Scenario 4 — one approval, one session (US4)

```sh
kubectl --as lee -n payments apply -f - <<'EOF'
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessPolicy
metadata:
  name: default
spec:
  sessionLimit: {required: true, max: 1}
  maxDurationSeconds: 3600
  allowedVerbs: [exec]
EOF
kubectl --as dana -n payments alpha access request inc-3 --target pod/db --verb exec --reason "x"
#   expect: rejected, names spec.sessionLimit.required
kubectl --as dana -n payments alpha access request inc-3 --target pod/db --verb exec --session-limit 1 --reason "x"
kubectl --as lee  -n payments alpha access approve inc-3 --yes
for i in $(seq 20); do kubectl --as dana -n payments exec db -- sleep 5 & done; wait
#   expect: exactly one succeeds; 19 report "has used all 1 of its sessions"
```

## Scenario 5 — widening waits, narrowing does not (US5)

```sh
kubectl --as lee -n payments delete workloadaccesspolicy default
kubectl --as dana -n payments alpha access request inc-4 --target deployment/api --verb exec --reason "x"
kubectl --as lee  -n payments alpha access approve inc-4 --yes
kubectl --as dana -n payments exec -it deploy/api -- sh            # keep open
kubectl --as dana -n payments alpha access edit-scope inc-4 --add-target pod/db
kubectl --as dana -n payments exec db -- true                      # expect: Forbidden (pending)
kubectl --as lee  -n payments alpha access describe inc-4          # shows "+ target Pod/db"
kubectl --as lee  -n payments alpha access approve inc-4 --yes
kubectl --as dana -n payments exec db -- true                      # expect: ok; first shell never dropped
kubectl --as erin -n payments alpha access edit-scope inc-4 --add-verb attach   # expect: Forbidden
kubectl --as dana -n payments alpha access edit-scope inc-4 --remove-target deployment/api
#   expect: the open shell on api closes within 30 s
```

## Scenario 6 — node access (US6)

```sh
NODE=$(kubectl get nodes -o jsonpath='{.items[0].metadata.name}')
kubectl --as dana -n payments alpha access request inc-5 --target node/$NODE --verb exec --reason "driver logs"
kubectl --as lee  -n payments alpha access approve inc-5 --yes     # expect: requires cluster-level approval
kubectl patch workloadaccessenrollment payments --type=merge \
  -p "{\"spec\":{\"delegatedNodes\":{\"names\":[\"$NODE\"]}}}"
kubectl --as lee  -n payments alpha access approve inc-5 --yes     # expect: approved
kubectl --as dana -n payments alpha access node-shell inc-5 -- ls /host/etc/kubernetes
kubectl --as lee  -n kube-node-debug get pods                      # expect: Forbidden
kubectl --as dana -n payments alpha access done inc-5
kubectl -n kube-node-debug get pods                                # expect: gone within 30 s
```

## Scenario 7 — grant token (US7)

```sh
kubectl --as dana -n payments alpha access request inc-6 --target pod/db --verb exec --reason "x"
kubectl --as lee  -n payments alpha access approve inc-6 --yes
TOKEN=$(kubectl --as dana -n payments alpha access token inc-6)
K="kubectl --token=$TOKEN --server=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}') --insecure-skip-tls-verify"
# kubectl exec first GETs the pod, which a token may not do; use a client that connects directly,
# e.g. the integration test helper, or:
$K get pods -n payments                                            # expect: Forbidden
$K -n payments alpha access approve inc-6 --yes                    # expect: Forbidden
kubectl --as lee -n payments alpha access revoke inc-6
$K get --raw /version                                              # expect: Unauthorized
```

The positive path (token opens a recorded session, counted and marked `GrantToken`) is exercised by
`test/integration/workloadaccess`, which connects to `pods/exec` over WebSocket without a prior
pod read.

## Scenario 8 — escalation (US8)

```sh
kubectl --as dana -n payments alpha access request inc-7 --target pod/db --verb exec \
  --severity sev1 --reason "prod down"
kubectl --as vic -n payments alpha access events inc-7 -w
```

Expected: `Filed` at once, `Escalated` at about ten minutes, phase still `Pending`, `exec` still
refused.

## Automated suites

```sh
make test WHAT=./pkg/apis/access/... ./pkg/registry/access/... ./pkg/workloadaccess/... \
  ./plugin/pkg/auth/authorizer/workloadaccess/... ./plugin/pkg/auth/authenticator/token/workloadaccess/... \
  ./plugin/pkg/admission/workloadaccess/... ./pkg/controller/workloadaccess/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/access/...
make test-integration WHAT=./test/integration/workloadaccess
make verify
# e2e, against a cluster started as in Prerequisites:
_output/bin/e2e.test --ginkgo.focus='\[Feature:WorkloadAccessRequests\]' --kubeconfig=$KUBECONFIG
```

Passing means: every row of the test-strategy table in [plan.md](./plan.md) is green, and with the
gate off the authorization snapshot test shows no difference from the baseline.

## Before enabling for real users

Remove standing `pods/exec`, `pods/attach` and `pods/portforward` from the bindings in the enrolled
namespace. The built-in `admin` and `edit` roles include them, and the feature does not take them
away: holders keep unrecorded access until the operator replaces those bindings.
