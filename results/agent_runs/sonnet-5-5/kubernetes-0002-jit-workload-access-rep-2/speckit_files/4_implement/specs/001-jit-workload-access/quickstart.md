# Quickstart: Validating Just-in-Time Workload Access

Detailed behaviour: [spec.md](./spec.md); API in [contracts/](./contracts/); fields in [data-model.md](./data-model.md).

## Prerequisites

- Local cluster built from this branch (`hack/local-up-cluster.sh`) with:
  - `--feature-gates=WorkloadAccessRequests=true` on kube-apiserver and kube-controller-manager
  - `--runtime-config=access.k8s.io/v1alpha1=true`
  - authorization config listing `WorkloadAccess` **first**, then `Node`, `RBAC`
  - encryption config covering `secrets` and `workloadaccessrecordings.access.k8s.io`
- If the `WorkloadAccess` authorizer is not in the chain, the API server logs a warning and does not serve the `credential` subresource (section 5 then fails); everything else still works. Starting with it in a position other than first fails startup.
- `export KUBECTL_ACCESS=1`; two users, `alice` (requester) and `bob` (approver, `admin` in the namespace); `carol` with `view` only.

```bash
kubectl create ns payments && kubectl label ns payments access.k8s.io/mode=jit
kubectl -n payments create deploy web --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- pause
```

## 1. Four-eyes loop (US1, SC-001/002)

```bash
kubectl --as alice -n payments exec deploy/web -- true                  # expect: Forbidden
kubectl --as alice access request --workload deploy/web --exec --duration 30m --reason "p1 triage" --severity sev1
kubectl --as alice access approve <name>                                 # expect: refused (self-approval)
kubectl --as bob   access approve <name>                                 # expect: approved
kubectl --as alice -n payments exec -it deploy/web -- sh                 # expect: shell
kubectl --as alice -n payments port-forward deploy/web 8080:80           # expect: Forbidden (verb not approved)
kubectl --as bob access revoke <name>                                    # expect: open shell closed in <30 s
```

## 2. Recording and replay (US2, US8)

```bash
kubectl --as alice access replay <name> --session 1     # expect: replay with original timing
kubectl --as carol access describe <name>               # expect: works (view)
kubectl --as carol access replay <name> --session 1     # expect: Forbidden
```

## 3. Session limit race (US3, SC-005)

File with `--max-sessions 1`, approve, then start 50 parallel `kubectl exec` attempts: exactly one succeeds.

## 4. Update and expansion (US4)

```bash
kubectl --as alice access request --update <name> --duration 20m    # reduction: immediate
kubectl --as alice access request --update <name> --duration 3h     # expansion: pending; old access unchanged
kubectl --as bob   access describe <name>                           # shows diff; approve to activate
```

## 5. Credential (US5)

```bash
TOKEN=$(kubectl --as alice access credential <name> -o jsonpath='{.token}')
kubectl --token "$TOKEN" -n payments exec deploy/web -- true        # expect: works
kubectl --token "$TOKEN" -n payments get pods                       # expect: Forbidden
kubectl --as bob access revoke <name>; kubectl --token "$TOKEN" -n payments exec deploy/web -- true   # expect: Forbidden
```

## 6. Node access (US7)

`kubectl --as alice access request --node gpu-a17 --exec --reason ...`; `bob` approval refused with "cluster-level approval";
a cluster approver approves; a labelled debug pod appears; it is removed after `done`.

## Automated validation

```bash
make test WHAT=./pkg/apis/access/... GOFLAGS=-v
make test WHAT=./pkg/registry/access/... 
make test WHAT=./plugin/pkg/auth/authorizer/workloadaccess/... 
make test WHAT=./plugin/pkg/admission/workloadaccess/...
make test WHAT=./pkg/controller/workloadaccess/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/access/...
make test-integration WHAT=./test/integration/workloadaccess GOFLAGS=-v
make update && make verify      # generated code, RBAC testdata, feature list
```

Regression (SC-006): run the existing `plugin/pkg/auth/authorizer/rbac`, `pkg/registry/core/pod/rest`, and PodSecurity admission suites with the gate both on and off.
