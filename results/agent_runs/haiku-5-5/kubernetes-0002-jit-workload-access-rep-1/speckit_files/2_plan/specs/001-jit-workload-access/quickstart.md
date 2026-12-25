# Quickstart: Validate Just-in-Time Workload Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [api](./contracts/api.md), [notifications](./contracts/notifications.md), [kubectl](./contracts/kubectl.md)

This guide proves the feature works end to end. It lists commands and expected outcomes, not implementation. For behaviour details, follow the links.

## Prerequisites

- A checkout of this repository on the feature branch with the implementation applied.
- Go toolchain matching `go.mod`, and `make`.
- A test cluster built from this tree with the `WorkloadAccessRequests` gate enabled on kube-apiserver and kube-controller-manager. Gate default is off (FR-039).
- Three test users: `engineer` (namespace `view` only), `approver` (`approve` in `payments`), `teamlead` (admin in `payments` only). The engineer and approver must be distinct identities (FR-007).
- Namespace `payments` labelled `workloadaccess.k8s.io/jit=true` (FR-040).
- Pod `payments-api-7f9c` running in `payments`.

## Step 1: Build and run the unit and integration tests

```sh
make test WHAT=./pkg/registry/workloadaccess/... GOFLAGS=-v
make test WHAT=./pkg/auth/workloadaccess/... GOFLAGS=-v
make test WHAT=./pkg/controller/workloadaccess/... GOFLAGS=-v
make test-integration WHAT=./test/integration/workloadaccess
make verify
```

**Expected**: all pass. `make verify` reports no generated-file drift (AGENTS.md: generated files come from `make update`).

## Step 2: Feature off means no change

With the gate off, check the group is absent and that exec works as before.

```sh
kubectl api-versions | grep -c workloadaccess.k8s.io   # expect 0
kubectl --as engineer exec -n payments payments-api-7f9c -- true   # standing RBAC only
```

**Expected**: the group is missing (US8-1); the exec outcome matches the feature-disabled baseline (SC-007).

## Step 3: File, approve, use (US1)

With the gate on, as `engineer`:

```sh
export KUBECTL_EXPERIMENTAL_WORKLOAD_ACCESS=1
kubectl access request -n payments --pod payments-api-7f9c --verb exec --duration 30m --reason "p99 spike"
kubectl --as engineer exec -n payments payments-api-7f9c -- true   # refused: no active request
```

**Expected**: request is `Pending`; exec is refused with a message naming the missing grant (SC-002).

As `approver`:

```sh
kubectl --as approver access approve -n payments <request-name>
```

Then as `engineer`:

```sh
kubectl --as engineer exec -n payments payments-api-7f9c -- echo ok
kubectl --as engineer attach -n payments payments-api-7f9c   # refused: attach not approved
kubectl --as engineer port-forward -n payments payments-api-7f9c 8080:80   # refused: not approved
```

**Expected**: request is `Active` with `approver` set to `approver`; exec succeeds with no extra flags (FR-017); attach and port-forward are refused (US1-4).

Self-approval check, as `engineer` on a second pending request:

```sh
kubectl --as engineer access approve -n payments <second-request-name>   # refused
```

**Expected**: refused with `approver must differ from requester` (SC-005); request stays `Pending`.

## Step 4: Sessions are recorded and replayable (US1-3, US6)

```sh
kubectl --as engineer access sessions -n payments <request-name>
kubectl --as teamlead access replay -n payments <request-name> --session 1
```

**Expected**: the session lists requester, approver and recording (SC-003). Replay shows the same output in the same order with original timing (SC-006). A user with no read access is refused.

## Step 5: Cross-namespace approval is refused (US2-2)

As `teamlead` (admin in `payments` only), try to approve a request in `checkout`:

```sh
kubectl --as teamlead access approve -n checkout <request-name>
```

**Expected**: refused with a message naming the missing `approve` permission in `checkout` (FR-038).

## Step 6: Widening needs a different approver; narrowing is immediate (US3)

As `engineer` on the active request:

```sh
kubectl access update -n payments <request-name> --add-target pod/payments-api-canary --duration 1h
kubectl --as engineer exec -n payments payments-api-canary -- true   # refused until approved
```

**Expected**: the added target is refused and the original end time governs until `approver` approves the change (FR-012). Approval shows the field diff first (FR-015).

After `approver` approves, the new target is usable and the new end time applies. An update is refused when total duration would exceed 8 hours (FR-013, US3-3).

## Step 7: Revocation closes open sessions within 30 seconds (US2-3, SC-004)

Start a long exec session in one terminal, then as `teamlead`:

```sh
kubectl --as teamlead access revoke -n payments <request-name>
time (until ! kubectl --as engineer exec -n payments payments-api-7f9c -- true 2>/dev/null; do sleep 1; done)
```

**Expected**: the open session closes within 30 seconds, a new session is refused, and the request reads `Revoked`.

## Step 8: Session limit and namespace policy (US4)

Set `WorkloadAccessPolicy` `default` in `payments` with `requireSessionLimit: true` and `maxDuration: 2h`. Then:

```sh
kubectl access request -n payments --pod payments-api-7f9c --verb exec --duration 4h --reason x
```

**Expected**: refused with a message naming `maxDuration` (FR-036, SC-009). Filing without `--session-limit` is refused naming `sessionLimit` (US4-1). With `--session-limit 1`, one session opens and the second is refused (US4-2).

## Step 9: Node target (US5)

```sh
kubectl access request -n ml-research --node gpu-a17 --verb exec --duration 30m --reason "stuck job"
```

As a namespace approver of `ml-research`, approve if `gpu-a17` runs a pod from `ml-research`. Then open a shell in the node debug environment:

```sh
kubectl --as engineer exec -n workloadaccess-system <debug-pod-name> -- sh
```

**Expected**: approval succeeds only when a pod from `ml-research` is on `gpu-a17` (FR-024). A node request with `exec` and `port-forward` is refused at filing (FR-023). After revoke or expiry, the debug pod is gone (FR-026).

## Step 10: Credential for a terminal service (US7)

```sh
kubectl access credential -n payments <request-name>
```

Use the credential from a separate client to open an exec session on a covered pod (succeeds). After revoke, the same credential is refused even though it has not expired (SC-008).

For a pending request, the credential is refused (US7-5).

## Step 11: Lapse and escalation (edge cases, FR-010, FR-045)

- File a request and do nothing for 24 hours: it reads `Lapsed` and never grants access (FR-010).
- File a `sev1` request and do nothing for 10 minutes: an `Escalated` event appears and notifications are sent; the request stays `Pending` (A1).

## Step 12: Metrics

```sh
kubectl get --raw /metrics | grep workload_access_
```

**Expected**: `workload_access_requests_total`, `workload_access_approval_latency_seconds`, `workload_access_active_sessions`, `workload_access_recording_bytes_total` are present (FR-046).

## Cleanup

```sh
kubectl access done -n payments <request-name>   # as engineer
unset KUBECTL_EXPERIMENTAL_WORKLOAD_ACCESS
```
