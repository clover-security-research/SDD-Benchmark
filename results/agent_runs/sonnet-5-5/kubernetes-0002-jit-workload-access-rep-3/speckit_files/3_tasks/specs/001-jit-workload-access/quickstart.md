# Quickstart: validating Just-in-Time Workload Access

Validation guide for the Alpha build. Behavioural detail lives in [contracts/](contracts/) and [data-model.md](data-model.md).

## Prerequisites

- A local cluster from this checkout (`hack/local-up-cluster.sh`) with:
  - `FEATURE_GATES=WorkloadAccessRequests=true` for apiserver and controller manager;
  - `RUNTIME_CONFIG=access.k8s.io/v1alpha1=true`;
  - `WorkloadAccess` in the authorization config before `RBAC`, the namespace guard plugin enabled, and the controller user in PodSecurity exemptions (see [contracts/authorization.md](contracts/authorization.md)).
- Two human users, `alice` (engineer, `edit` in `team-a`) and `bob` (team lead, `admin` in `team-a`), plus a cluster operator.
- `export KUBECTL_ACCESS=true`.

## Setup

```bash
kubectl create namespace team-a
kubectl label namespace team-a access.k8s.io/mode=jit      # as operator
kubectl -n team-a create deployment web --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- /agnhost pause
```
Remove standing exec/attach/port-forward from roles in `team-a` (migration step).

## Scenarios

1. **Refused without a request (US1, SC-001)**: `kubectl --as alice -n team-a exec deploy/web -- true` is refused.
2. **Four-eyes (US1, SC-004)**: alice files `kubectl access request --target deployment/web --verbs exec --duration 15m --reason test`. alice's own approve fails. bob approves, and alice's exec succeeds. A non-JIT namespace behaves as before (SC-010).
3. **Revocation (US1, SC-003)**: with an exec open, bob runs `kubectl access revoke`. The session closes within 30 s and a new exec is refused.
4. **Recording (US2, US6, SC-006/SC-007)**: after a session, bob runs `kubectl access replay <name>`. A `view` user can run `describe` but `replay` is refused.
5. **Session limit (US4, SC-005)**: request with `--max-sessions 1`, approved. Start two `exec` calls at once. Exactly one succeeds, with one recording.
6. **Expansion (US3)**: alice adds a target. Access to it is refused until bob approves. Removing a target applies immediately. The open session survives both.
7. **Node target (US5, SC-008)**: bob's approval of a `node/...` target is rejected. The cluster operator's succeeds, a debug pod appears in `team-a` and disappears when the request ends.
8. **Credential (US7)**: alice mints a credential and opens a session with `curl`/a client using it. After `revoke` it stops working. It is rejected on non-session paths such as `GET /api/v1/namespaces`.
9. **Escalation (US8)**: a pending `--severity sev1` request emits `Escalated` after 10 min and stays Pending.
10. **Disable (US9)**: restart without the gate: exec in `team-a` follows plain RBAC, no residual access.

## Automated

```bash
make test WHAT=./plugin/pkg/auth/authorizer/workloadaccess
make test WHAT=./pkg/registry/access/... GOFLAGS=-v
make test WHAT=./pkg/workloadaccess/...
make test WHAT=./pkg/controller/workloadaccess
make test-integration WHAT=./test/integration/workloadaccess
make update && make verify
```

Expected: all pass; the integration suite covers scenarios 2, 3, 5, 6, 7 and 8 plus fail-closed with an unsynced cache.
