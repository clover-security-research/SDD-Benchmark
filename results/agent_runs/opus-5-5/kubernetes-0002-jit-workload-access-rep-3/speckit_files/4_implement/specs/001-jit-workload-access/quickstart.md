# Quickstart & Validation Guide: Just-in-Time Workload Access

This guide proves the feature works end to end. Contracts:
[API](./contracts/api-access-v1alpha1.md), [authz/RBAC](./contracts/authorization-and-rbac.md),
[CLI](./contracts/kubectl-access.md), [grant credential](./contracts/grant-credential.md),
[config/hook](./contracts/configuration-and-notifications.md). Objects: [data-model.md](./data-model.md).

## 1. Automated validation (run in the repo)

```sh
make update                                   # regenerate after API changes; must produce no diff afterwards
make verify WHAT="gofmt golint typecheck codegen featuregates api-lint"   # or full `make verify`

make test WHAT=./pkg/apis/access/...
make test WHAT=./pkg/registry/access/...
make test WHAT=./plugin/pkg/auth/authorizer/workloadaccess/...
make test WHAT=./plugin/pkg/admission/workloadaccess/...
make test WHAT=./pkg/controller/workloadaccess/...
make test WHAT=./pkg/serviceaccount/workloadaccess/...
make test WHAT=./pkg/registry/core/pod/rest/...
make test WHAT=./staging/src/k8s.io/apiserver/pkg/util/proxy/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/access/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/...

make test-integration WHAT=./test/integration/workloadaccess
make test-integration WHAT=./test/integration/etcd          # storage/round-trip for new resources
```

Expected: everything passes. The integration suite covers the scenario table in section 4, including the
3-apiserver session-limit stress test (SC-004) and the 50-concurrent-session recording test (SC-003).

## 2. Manual end-to-end (local-up-cluster)

Prerequisites: a Linux host that can run `hack/local-up-cluster.sh`, and kubectl ≥ 1.31 built from this
tree (`make WHAT=cmd/kubectl`).

```sh
FEATURE_GATES=WorkloadAccessRequests=true \
RUNTIME_CONFIG=access.k8s.io/v1alpha1=true \
AUTHORIZATION_MODE=Node,WorkloadAccess,RBAC \
hack/local-up-cluster.sh
export KUBECTL_ACCESS=true
```

Operator setup (as cluster-admin):

```sh
kubectl create ns payments && kubectl create ns inventory
kubectl label ns payments access.k8s.io/mode=jit
kubectl -n payments create deployment payments-api --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- /agnhost pause
kubectl -n payments create rolebinding alice-view  --clusterrole=view                      --user=alice
kubectl -n payments create rolebinding alice-req   --clusterrole=workload-access-requester --user=alice
kubectl -n payments create rolebinding carol-req   --clusterrole=workload-access-requester --user=carol
kubectl -n payments create rolebinding bob-admin   --clusterrole=admin                     --user=bob
kubectl -n payments create rolebinding sam-view    --clusterrole=view                      --user=sam
# node debug prerequisites (US6)
kubectl create ns workload-access-system
kubectl label ns workload-access-system pod-security.kubernetes.io/enforce=privileged
kubectl -n workload-access-system create rolebinding node-debug \
  --clusterrole=system:controller:workload-access-node-debug \
  --serviceaccount=kube-system:workload-access-node-debug-controller
```

Use `--as=<user>` (operator impersonation) to act as each user.

| # | Step | Expected |
|---|---|---|
| 1 | `kubectl --as=alice -n payments exec deploy/payments-api -- true` | 403. The message names `payments` and suggests `kubectl access request`. (US1-1) |
| 2 | `kubectl --as=alice access request -n payments --target pod/<pod> --verb exec --duration 30m --reason "pager 03:00"` | Request created, `Pending`. |
| 3 | `kubectl --as=alice access approve <req> -n payments --yes` | 403 self-approval. (US1-4) |
| 4 | `kubectl --as=bob access list -n payments` | Shows requester, targets, verbs, duration, reason, incident, severity, state. (US2-1) |
| 5 | `kubectl --as=bob access approve <req> -n payments --yes` | `Approved`. `describe` shows bob plus a timestamp. Audit log has the approve call. (US2-2) |
| 6 | `kubectl --as=alice -n payments exec -it <pod> -- sh` | Works with no extra flags, within seconds. (US1-2) |
| 7 | Same pod: `kubectl --as=alice -n payments port-forward <pod> 8080:80`. Another pod: `exec` | Both 403. (US1-3) |
| 8 | `kubectl --as=carol access done <req> -n payments` / `kubectl --as=carol access token <req>` | 403 "only the requester". (US4-4) |
| 9 | Keep the session from step 6 open. Run `kubectl --as=bob access revoke <req> -n payments` | The session closes within 30 s. New exec is refused. (US1-5) |
| 10 | `kubectl --as=sam access replay <req> -n payments --session 1` | 403 on recordings. `kubectl --as=sam access describe` shows the sessions list. (US3-5) |
| 11 | `kubectl --as=bob access replay <req> -n payments --session 1` | Plays back with original timing, and the header shows alice, bob, target and times. (US3-1) |
| 12 | `kubectl --as=bob -n payments delete workloadaccessrequest <req>` | 403, retained until … (US3-3) |
| 13 | New request with `--session-limit 1`, approved by bob. Fire 20 concurrent `exec … -- true` | Exactly 1 succeeds. 19 get `session limit (1) reached`. (US5-2) |
| 14 | Active request + open session. `kubectl --as=alice access amend <req> --add-target deployment/payments-api --duration 90m` | The open session continues. `describe` shows the diff. Exec to another replica is 403 until bob approves, and works after. (US4-2/3) |
| 15 | `kubectl --as=bob access approve <old-generation>` race: alice amends between bob's describe and approve | 409 stale, and the new diff is printed. (US2-4) |
| 16 | Node request `--target node/<node> --verb exec`. bob approves | 403 naming `nodetargets` `approve`. Operator approval → `kubectl --as=alice access exec <req> --node <node>` gives a shell with `/host`. Revoke → debug pod gone within 60 s. (US6) |
| 17 | `kubectl --as=alice access token <req> > t.jwt` then `kubectl --token=$(cat t.jwt) -n payments get secrets` | 401. `exec` to a covered pod with the same token works, and the session shows `authPath: GrantCredential`. After revoke, the open session closes within 30 s. (US7) |
| 18 | `--severity sev1` request left pending for 10 min | `Escalated` event and hook POST. Still `Pending`. (US8) |
| 19 | Exec into a pod in `inventory` (non-JIT) as a user with RBAC exec | Unchanged behaviour. No request objects touched. (US1-6) |

## 3. Disable / rollback check

Restart kube-apiserver without `WorkloadAccess` in the authorization config (gate still on). Step 6
access is refused (fail closed). With the gate off, `access.k8s.io` is not served, and configuring the
`WorkloadAccess` authorizer fails at startup with an explicit message.

## 4. Integration-test scenario map (test/integration/workloadaccess)

| Test | Covers |
|---|---|
| `TestRequestLifecycle` | FR-004–FR-015, US1, US2 |
| `TestAmendNarrowWiden` | FR-016–FR-021, US4, SC-009 |
| `TestSessionLimitAcrossAPIServers` (3 servers, 100 attempts, limit N∈{1,3}) | FR-023, SC-004 |
| `TestConcurrentSessionsRecording` (50 sessions) | FR-032–FR-034, SC-003 |
| `TestRecordingFailureTerminatesSession` (failing loopback writes) | FR-034 |
| `TestRevokeExpireClosesSessions` (fake clock where possible, real for 30 s bound) | FR-019, FR-024, SC-005 |
| `TestFailClosedBeforeSync` | FR-025 |
| `TestOwnerChainForgery`, `TestPodRecreatedSameName` | FR-026 |
| `TestNodeTargetApprovalAndDebugPod` | FR-027–FR-031 |
| `TestRecordingProtection` | FR-035, FR-036 |
| `TestGrantCredentialScope` | FR-039–FR-043 |
| `TestNonJITNamespaceUnchanged` | FR-002, FR-003 |
| `TestEscalationNeverApproves`, `TestNotificationPayloadAllowList` | FR-047–FR-049 |
