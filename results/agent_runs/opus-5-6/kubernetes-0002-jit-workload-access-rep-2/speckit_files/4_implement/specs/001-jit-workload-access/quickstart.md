# Quickstart: validating Just-in-Time Workload Access

Proves the feature end to end. Behavior is defined in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

- Linux, Go at the version in `.go-version`, a container runtime with CRI, `jq`
- etcd: `hack/install-etcd.sh`, then add `third_party/etcd` to `PATH`
- `openssl`, and `ss` or `netstat`: `hack/update-openapi-spec.sh`, which `make update` runs, stops without them

## Automated checks

```bash
# Without the switch, a 1.39 alpha also drops the APIs that are removed in 1.39 from the specification. It works only in a
# checkout with tags, or with KUBE_GIT_VERSION_FILE.
export KUBE_APISERVER_STRICT_REMOVED_API_HANDLING_IN_ALPHA=false
make update && make verify
make test WHAT="./pkg/apis/access/... ./pkg/registry/access/... ./pkg/workloadaccess/... ./pkg/controller/workloadaccess/..."
make test WHAT="./plugin/pkg/auth/... ./plugin/pkg/admission/workloadaccess/... ./pkg/registry/core/pod/rest/..."
make test WHAT="./staging/src/k8s.io/kubectl/pkg/cmd/access/... ./staging/src/k8s.io/apiserver/pkg/..."
make test-integration WHAT=./test/integration/workloadaccess GOFLAGS=-v
```

All pass. The integration suite includes these, which are hard to do by hand:

| Check | Expected | Criterion |
|---|---|---|
| 1,000 rounds of 50 simultaneous opens, two API servers, limit 1 | exactly one opens each round | SC-006 |
| Revoke through server A, sessions on server B, its watch blocked | closed within 30 s | SC-007 |
| Each protocol in [R6](./research.md#r6-recording-every-streaming-protocol) | works and is recorded | FR-021, FR-033 |
| Chunk writes fail mid-session | closed within 10 s, `Incomplete` | FR-034 |
| Controller stopped, request expires | refused at once, sessions closed | edge case |
| Same calls in a namespace without the label, gate on and off | identical | SC-011 |

## Local cluster

```bash
FEATURE_GATES=WorkloadAccessRequests=true \
RUNTIME_CONFIG=access.k8s.io/v1alpha1=true \
AUTHORIZATION_MODE=Node,RBAC,WorkloadAccess \
hack/local-up-cluster.sh
```

Node debugging also needs `--workload-access-node-debug-image` on kube-controller-manager, with an image that has a shell,
for example `registry.k8s.io/e2e-test-images/agnhost:2.68.0`. `local-up-cluster.sh` has no variable for it.

A [kind](https://kind.sigs.k8s.io) cluster (0.33 or later) with a node image built from this tree works as well and was used to
check this document. Set the same options under `apiServer.extraArgs` and `controllerManager.extraArgs` of a
`kubeadmConfigPatches` entry for `ClusterConfiguration`.

In another shell, as cluster admin. Users need **real credentials**: impersonation (`--as`) is refused for sessions by
design, so issue client certificates for `alice` (engineer) and `bob` (lead) through the CSR API and create the kubeconfig
contexts `alice` and `bob`:

```bash
for user in alice bob; do
  openssl req -new -newkey rsa:2048 -nodes -keyout $user.key -subj "/CN=$user" -out $user.csr
  kubectl apply -f - <<YAML
apiVersion: certificates.k8s.io/v1
kind: CertificateSigningRequest
metadata: {name: $user}
spec: {request: $(base64 -w0 $user.csr), signerName: kubernetes.io/kube-apiserver-client, usages: [client auth]}
YAML
  kubectl certificate approve $user
  sleep 2
  kubectl get csr $user -o jsonpath='{.status.certificate}' | base64 -d > $user.crt
  kubectl config set-credentials $user --client-certificate=$user.crt --client-key=$user.key --embed-certs
  kubectl config set-context $user --cluster="$(kubectl config view --minify -o jsonpath='{.clusters[0].name}')" --user=$user
done
```

```bash
export KUBECTL_ACCESS=1
kubectl create namespace shop
kubectl label namespace shop access.k8s.io/mode=jit
kubectl -n shop create deployment web --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- /agnhost pause
kubectl -n shop create rolebinding alice-view --clusterrole=view --user=alice
kubectl -n shop create rolebinding alice-req --clusterrole=workload-access-requester --user=alice
kubectl -n shop create rolebinding bob-appr --clusterrole=workload-access-approver --user=bob
```

## Scenarios

### 1. Request, approve, shell (story 1)

```bash
kubectl --context=alice -n shop exec deploy/web -- id                       # refused, says how to file
kubectl --context=alice -n shop access request deployment/web --verb=exec --duration=5m --reason="demo"
kubectl --context=alice -n shop access approve NAME --yes                   # refused: no approve permission
kubectl --context=bob   -n shop access approve NAME                         # asks for confirmation; --yes without a terminal
kubectl --context=alice -n shop exec deploy/web -- id                       # works
kubectl --context=alice -n shop port-forward deploy/web 8080                # refused: verb not approved
```

Also grant `alice` the approver role and approve her own request: refused as self-approval. After 5 minutes `exec` is refused.

### 2. Recordings (story 2)

```bash
kubectl --context=alice -n shop get workloadaccessrecordings                # refused
kubectl -n shop access replay NAME                                          # shows the session with timing
kubectl --context=bob -n shop delete workloadaccessrequest NAME             # refused, even with a wildcard role
```

Run `printf '\033]0;owned\007\033]52;c;eA==\007'` in a session, then replay: window title and clipboard do not change.

### 3. Revoke (story 3)

Keep `alice` in a shell, then `access revoke NAME` as `bob`. The shell closes within 30 seconds; a new one is refused;
approving again gives a conflict.

### 4. Amend (story 4)

With a shell open, run `access amend NAME --add-target=pod/OTHER` as `alice`. The shell stays; the new pod is refused until
`bob` approves the comparison shown. `--duration=1m` applies without approval.

### 5. Single session (story 5)

```bash
kubectl -n shop apply -f - <<'YAML'
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessPolicy
metadata: {name: default}
spec: {maxSessions: 1}
YAML
```

A request without `--max-sessions=1` is rejected with the maximum. After approval, a mistyped `-c` container does not use up
the session; the second successful `exec` is refused.

### 6. Grant token (story 6)

```bash
TOKEN=$(echo '{"apiVersion":"access.k8s.io/v1alpha1","kind":"WorkloadAccessTokenRequest"}' | kubectl --context=alice create \
  --raw /apis/access.k8s.io/v1alpha1/namespaces/shop/workloadaccessrequests/NAME/token -f - | jq -r .status.token)
```

Against the API server with `Authorization: Bearer $TOKEN`: `GET` on pods, secrets and `/api` return 403; the pod's `exec`
endpoint works with a WebSocket client; after revocation it returns 403.

### 7. Node (story 7)

`alice` requests `node/NAME` with `--verb=exec`. `bob` is refused until the operator grants `approve` on
`nodetargets.access.k8s.io` for that node. The resource exists only in RBAC, so `kubectl create clusterrole` does not accept it:

```bash
kubectl apply -f - <<'YAML'
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata: {name: approve-node-access}
rules:
- {apiGroups: [access.k8s.io], resources: [nodetargets], verbs: [approve], resourceNames: [NAME]}
YAML
kubectl create clusterrolebinding bob-nodes --clusterrole=approve-node-access --user=bob
```

After approval, `describe` shows the command for the debug pod in `kube-workload-access`, and it works for `alice` only. Stop kube-controller-manager, revoke, start it
again: the pod is deleted once the controller manager is the leader again.

### 8. Escalation (story 8)

File with `--severity=sev1` and wait 10 minutes: a `RequestEscalated` event appears and the request is still `Pending`. With
an unreachable hook configured, scenarios 1 to 3 behave the same.

## Disable again

Restart without the gate, the API version and the authorizer mode. Previously approved requests give no access, and people
with `edit` still have theirs. After enabling it again, requests that have not expired work again.

## End-to-end tests

```bash
make WHAT="test/e2e/e2e.test github.com/onsi/ginkgo/v2/ginkgo cmd/kubectl"
_output/bin/ginkgo --focus='Workload access' _output/bin/e2e.test -- --provider=skeleton \
  --kubeconfig=$KUBECONFIG --kubectl-path=$PWD/_output/bin/kubectl
```

Two tests run with the feature on, one with it off.
