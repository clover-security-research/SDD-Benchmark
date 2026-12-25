# Alpha validation guide

Run after implementation on a disposable cluster with two API servers sharing etcd, a controller manager, synchronized clocks, Metadata audit and a test HTTPS receiver. Use real human contexts engineer and lead with distinct stable UIDs and trusted reviewer group membership, plus operator, viewer and unrelated contexts. Review sensitive input exposure with viewers. Retained requests can delay namespace removal.

## Build and test

```sh
make update
make test WHAT="./pkg/registry/access/... ./pkg/controller/workloadaccess/... ./pkg/registry/core/pod/rest ./staging/src/k8s.io/kubectl/pkg/cmd/access"
make test-integration WHAT=./test/integration/workloadaccess
make WHAT="cmd/kube-apiserver cmd/kube-controller-manager cmd/kubectl"
export PATH="$PWD/_output/bin:$PATH" KUBECTL_ACCESS=1
```

First run disabled and save discovery and authorization baselines for a control namespace. Enable --feature-gates=WorkloadAccess=true on both services, --runtime-config=access.k8s.io/v1alpha1=true on every API server and put WorkloadAccess first in --authorization-mode before Node,RBAC. Configure trusted reviewer groups, operator debug image and notification destination per [contract](contracts/access.md). Verify discovery and controller health before enrollment.

## Migrate and exercise

Inspect RoleBindings, ClusterRoleBindings, group membership, wildcard rules and aggregated roles. Replace inherited edit/admin streaming permissions with scoped roles preserving review, policy and necessary workload reads. Check every affected identity before labeling. Remove alternative proxy and privileged workload creation paths from test users. Use a clean test namespace and set ENGINEER and LEAD to authenticated usernames.

```sh
kubectl --context operator create namespace payments
op() { kubectl --context operator -n payments "$@"; }
eng() { kubectl --context engineer -n payments "$@"; }
lead() { kubectl --context lead -n payments "$@"; }
op run payments-api --image=busybox:1.36 --command -- sleep 3600
op wait --for=condition=Ready pod/payments-api --timeout=120s
op create rolebinding requester --clusterrole=workload-access-requester --user="$ENGINEER"
op create rolebinding reads --clusterrole=view --user="$ENGINEER"
op create clusterrole payments-reviewer --verb=get,list,watch --resource=workloadaccessrequests.access.k8s.io,workloadaccessrequests.access.k8s.io/history
op create role decisions --verb=create --resource=workloadaccessrequests.access.k8s.io/approval,workloadaccessrequests.access.k8s.io/revoke
op create rolebinding decisions --role=decisions --user="$LEAD"
op create rolebinding review --clusterrole=payments-reviewer --user="$LEAD"
for context in engineer lead; do
  for sub in exec attach portforward; do
    for verb in get create; do
      kubectl --context "$context" -n payments auth can-i "$verb" pods --subresource="$sub"
    done
  done
done
op label namespace payments access.k8s.io/mode=jit
eng access request incident1 --target Pod/payments-api --operations exec --reason diagnosis --duration 30m --session-limit 1
eng access approve incident1
eng exec payments-api -- id
lead access describe incident1
lead access approve incident1
eng exec -it payments-api -- sh
eng exec payments-api -- id
eng access done incident1
kubectl --context viewer -n payments access replay incident1 --session 1
```

Bind viewer to view in payments and unrelated to view only in the control namespace. All pre-label checks must say no. Expect self-approval and first exec to fail. At the approved prompt run id then exit. The retry must fail. Verify timed evidence and unrelated-reader rejection. Repeat with --deny, attach and the control namespace. Compare disabled and unselected behavior to baseline.

## Acceptance matrix

Run the following as integration fixtures and real cluster drills using fresh names. Record elapsed times, audit IDs, indexed recording manifests and metrics deltas.

- SC-001 and SC-005 — Time 20 request-to-prompt runs with a ready lead. Require 19 under 120 seconds. Reject every self-review even with review RBAC, label-only target, replaced UID, forbidden policy field and cross-team attempt. Race approve against deny and require one decision.
- SC-002 — Send 100 concurrent direct and console attempts across both servers for one slot. Require one opening, one index and one recording. Repeat after failed upgrades, restart and capture outage. Check incomplete markers, port byte totals without payloads and both protocol families.
- SC-003 — While streaming, patch targets and duration, reject then approve expansions, check issued-token intersection and unchanged time origin. Test done, revoke, expiry, shortening past elapsed time, loss of fresh reads and isolation loss. Require immediate refusal after termination, closure within 30 seconds and zero interruptions from history writes.
- SC-004 — Have reviewers reconstruct identities, operation, target and timeline in ten of ten cases. Compare audit annotations and replay. With a short test retention, verify early delete refusal, eventual paired removal and isolation after name reuse.
- Compare dedicated and shared Nodes with and without Running team Pods. Verify operator fallback, admission rejection, recorded shell, denied port forwarding and cleanup. Disconnect webhook, advance fake clock ten minutes and verify only undecided sev1 escalates once. Check Event watch and all four metrics.
