# Quickstart: Validating Just-in-Time Workload Access

Validation guide only. Implementation detail lives in `tasks.md`.

## Prerequisites
- A local cluster built from this branch (`hack/local-up-cluster.sh`) with:
  `FEATURE_GATES=WorkloadAccessRequests=true`, `RUNTIME_CONFIG=access.k8s.io/v1alpha1=true` and `WorkloadAccess` appended to the authorization modes.
- Two authenticated human users with UIDs, `alice` (requester) and `bob` (approver). Neither has standing `pods/exec`.
- Bindings: `alice` has ClusterRole `workload-access-requester` and `view` in namespace `payments`. `bob` has `admin` in `payments`.
- Namespace opt-in: `kubectl label ns payments access.k8s.io/jit=required` (as cluster admin).
- `export KUBECTL_ACCESS=1`. Fields and verbs: see [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Scenario 1: core loop (US1)
1. As alice: `kubectl exec -n payments deploy/web -- sh` → **denied**.
2. As alice: `kubectl access request -n payments --deployment web --verb exec --duration 30m --reason "p1 triage"`.
3. As alice, try to approve it → **rejected** (self-approval by UID).
4. As bob: `kubectl access approve -n payments <name>`.
5. As alice: `kubectl exec -n payments deploy/web -- sh` → shell opens.
6. As bob: `kubectl access revoke -n payments <name>` → alice's session closes within 30 s, new exec denied.

## Scenario 2: recording (US2)
Run commands in a session, then as bob, `kubectl access replay -n payments <name> --session 1`. The output and timing match. As alice (only `view`), the same command is **Forbidden**. Check the apiserver audit log for the `workloadaccess.k8s.io/request` and `/approver` annotations.

## Scenario 3: session limit (US3)
Create a policy with `requiredMaxSessions: 1`. A request without a limit is rejected naming the rule. With `--max-sessions 1`, start two sessions at once. Exactly one is admitted. A failed connect does not consume the slot.

## Scenario 4: widening (US4)
As alice, `kubectl edit` the active request to add a target. The target stays unusable until bob approves. A narrowing edit is effective at once. Open sessions persist.

## Scenario 5: grant token (US5)
`kubectl create token`-style call on the `token` subresource as alice. Use the token to open an exec session. After revoke it is refused. `kubectl get pods` with the token is refused.

## Scenario 6: node access (US6)
Request `--node <n>` in a `restricted` PSA namespace. `bob` (namespace admin) cannot approve. A user with `nodeapproval` can. Pod `wad-<request>-<node>` appears, and it is deleted on revoke.

## Scenario 7: escalation (US7)
File `--severity sev1`, wait 10 minutes. An `Escalated` event (and the webhook, if configured) appears once. The request is still `Pending`.

## Automated checks
```
make update && make verify
make test WHAT=./pkg/registry/access/... GOFLAGS=-race
make test WHAT=./plugin/pkg/auth/authorizer/workloadaccess/...
make test WHAT=./pkg/controller/workloadaccess/...
make test-integration WHAT=./test/integration/workloadaccess
make test-integration WHAT=./test/integration/auth GOFLAGS="-run WorkloadAccess"
```
Non-opted-in regression (SC-008): run the existing `test/integration/auth` and pod exec suites unchanged with the gate on.
