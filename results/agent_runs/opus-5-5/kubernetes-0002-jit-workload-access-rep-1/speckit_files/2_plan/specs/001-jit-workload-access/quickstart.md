# Quickstart: validating Just-in-Time Workload Access

Validation guide only — mechanisms are in [research.md](./research.md), fields in [data-model.md](./data-model.md), surfaces in [contracts/](./contracts/).

## 1. Static checks (every slice)

```bash
make update                                   # codegen: deepcopy, conversion, defaults, protobuf, clients, openapi, applyconfigs, featuregate lists
make verify WHAT="gofmt boilerplate codegen openapi-spec api-group-versions featuregates golangci-lint"
hack/verify-boilerplate.sh
```

Expected: clean tree after `make update`; no import of `k8s.io/kubernetes` from staging (`hack/verify-imports.sh`).

## 2. Unit tests

```bash
make test WHAT="./pkg/apis/access/... ./pkg/registry/access/... ./pkg/workloadaccess/... \
  ./plugin/pkg/auth/authorizer/workloadaccess/... ./plugin/pkg/admission/workloadaccess/... \
  ./pkg/controller/workloadaccess/... ./pkg/serviceaccount/... ./pkg/registry/core/pod/rest/..." GOFLAGS=-v
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/access/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy   # golden role files
```

Must cover: effective-scope intersection and 8 h cap; self-approval matrix (UID / username / neither / credential caller); generation-bound approvals; verified-controller chain incl. forged owner reference with real UID; credential-scope guard on non-session attributes; recorder chunking, back-pressure and close-on-failure timing (fake clock).

## 3. Integration tests

```bash
make test-integration WHAT=./test/integration/workloadaccess GOFLAGS=-v
```

| Test | Proves | Expected |
|---|---|---|
| `TestLifecycle` | Story 1, 3; FR-013–016 | exec denied before approval with `kubectl access request` hint; allowed after; attach/other pod/other user denied; denied after expiry; terminal states non-approvable |
| `TestNamespaceBoundary` | SC-006 | `admin` in `payments` cannot approve in `search`; namespace admin cannot approve Node target |
| `TestStatusLockdown` | FR-017 | `admin` gets 403 on `workloadaccessrequests/status` |
| `TestAmendments` | Story 4 | reductions immediate; expansions pending with prior scope usable; stale-generation approval → 409 |
| `TestSessionLimitMultiServer` | Story 5, SC-005 | 3 apiservers, 100 concurrent admits, exactly 1 success (`WA_SESSION_TRIALS=1000` for periodic job) |
| `TestRecording` | Story 2 | 2 exec + 1 port-forward → 3 recordings with distinct session IDs; `view` forbidden on recordings; admin/delete of recordings and request denied during retention |
| `TestRecordingFailClosed` | FR-043, SC-004 | webhook rejecting recording creates → session refused; failure mid-session → closed ≤30 s with message |
| `TestGrantCredential` | Story 6, SC-007 | credential denied for `get secrets`/`list pods`; works across approved extension; refused ≤30 s after revoke; refused (not allowed) right after apiserver restart before sync |
| `TestNodeTargets` | Story 7 | debug pod created only after cluster-scoped approval, in node-debug namespace, exec only by requester, removed ≤60 s after end |
| `TestFeatureOff` | FR-003, edge cases | gate off / namespace unlabelled → identical RBAC outcomes; stored objects survive gate toggle |

## 4. Manual end-to-end on a local cluster

Prerequisites: `hack/local-up-cluster.sh` (or kind built from this tree), kubectl from this tree.

```bash
FEATURE_GATES=WorkloadAccessRequests=true,WorkloadAccessNodeTargets=true \
RUNTIME_CONFIG=access.k8s.io/v1alpha1=true \
AUTHORIZATION_MODE=Node,WorkloadAccess,RBAC \
hack/local-up-cluster.sh
export KUBECTL_ACCESS=1
```

Setup (as cluster admin):

```bash
kubectl create ns payments
kubectl label ns payments access.k8s.io/mode=jit
kubectl -n payments create deployment payments-api --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- /agnhost pause
kubectl -n payments create rolebinding alice-req --clusterrole=workload-access-requester --user=alice
kubectl -n payments create rolebinding alice-view --clusterrole=view --user=alice
kubectl -n payments create rolebinding bob-admin --clusterrole=admin --user=bob
kubectl access standing -n payments      # lists bob (via admin→edit aggregation) and cluster-admin
```

Note: built-in `edit`/`admin` still grant `pods/exec|attach|portforward`; Alpha does not change that. Bob's own sessions here would be RBAC-authorized and unrecorded — exactly what `kubectl access standing` exists to surface (FR-005). Production onboarding binds approvers to a copy of `admin` without session subresources.

Walkthrough (impersonation stands in for real users):

```bash
POD=$(kubectl -n payments get pod -l app=payments-api -o name | head -1 | cut -d/ -f2)
kubectl --as=alice -n payments exec $POD -- date                 # 403 with "kubectl access request" hint
kubectl --as=alice -n payments access request --deployment payments-api --verb exec --for 5m --reason "INC-1 test" --name inc-1
kubectl --as=alice -n payments access approve inc-1 --yes        # 403 self-approval
kubectl --as=bob   -n payments access approve inc-1 --yes        # approved
kubectl --as=alice -n payments exec $POD -- date                 # works
kubectl --as=alice -n payments attach $POD                       # 403 (verb not approved)
kubectl --as=alice -n payments access amend inc-1 --add-verb attach   # "pending approval"
kubectl --as=bob   -n payments access describe inc-1             # shows "+ verbs: attach (pending approval)"
kubectl --as=bob   -n payments access replay inc-1 --session 1   # replays "date" output
kubectl --as=alice -n payments access replay inc-1               # 403 (no recording-reader)
kubectl --as=alice -n payments access done inc-1
kubectl --as=alice -n payments exec $POD -- date                 # 403 "... was revoked"
kubectl --as=bob   -n payments delete war inc-1                  # 403 "recordings retained until ..."
```

Long-lived session closure: start `kubectl --as=alice -n payments exec -it $POD -- sh` under a fresh request, revoke from another terminal, expect `session closed: ... was revoked by bob` within 30 s.

## 5. e2e

```bash
make WHAT=test/e2e/e2e.test
_output/bin/e2e.test --ginkgo.focus='\[Feature:WorkloadAccessRequests\]' --kubeconfig=$KUBECONFIG
```

Expected: all specs in `test/e2e/auth/workloadaccess.go` pass on a cluster started with the flags in §4.
