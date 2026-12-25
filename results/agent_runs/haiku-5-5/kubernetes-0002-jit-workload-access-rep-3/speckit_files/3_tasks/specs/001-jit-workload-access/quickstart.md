# Quickstart: Validate Just-in-Time Workload Access

**Feature**: [spec.md](./spec.md) | **Contracts**: [workloadaccess-api.md](./contracts/workloadaccess-api.md), [notification-events.md](./contracts/notification-events.md) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It covers prerequisites, build and test commands, and the expected outcome of each scenario. It does not repeat implementation detail; see `tasks.md` (created by `/speckit-tasks`) for that.

## Prerequisites

- A checkout of this repository on the feature branch.
- Go toolchain matching the root `go.mod` (Go 1.27.0).
- A local cluster from the repo tooling, with the gate enabled, for example `FEATURE_GATES=WorkloadAccessRequests=true`, and `--runtime-config=access.k8s.io/v1alpha1=true`.
- Three users: `engineer` (requester), `teamlead` (approver in namespace `payments`), `outsider` (no rights in `payments`). Bind roles per contracts §7.
- Namespace `payments` labelled `access.k8s.io/just-in-time=true`.
- `KUBECTL_WORKLOAD_ACCESS=1` in the client environment for the `kubectl access` commands.

## Build and generated code

After editing API types, regenerate and verify:

```bash
make update          # all generators and formatters (generated types, deepcopy, openapi, docs)
make verify          # all verification checks
```

Never edit `zz_generated.*` or `generated.pb.go` by hand (AGENTS.md).

## Unit tests (one package at a time)

```bash
make test WHAT=./pkg/workloadaccess/decision GOFLAGS=-v
make test WHAT=./pkg/workloadaccess/recording GOFLAGS=-v
make test WHAT=./pkg/workloadaccess/grant GOFLAGS=-v
make test WHAT=./pkg/apis/access/validation GOFLAGS=-v
make test WHAT=./pkg/registry/access/... GOFLAGS=-v
make test WHAT=./pkg/controller/workloadaccess GOFLAGS=-v
make test WHAT=./pkg/registry/core/pod/rest GOFLAGS=-v
```

Expected: all pass. The pod REST package tests must still pass with the gate off, which proves FR-043 (behavior unchanged when off).

## Integration tests

```bash
make test-integration WHAT=./test/integration/workloadaccess
```

Expected: pass. This covers the security-critical behaviors listed in Scenarios 4–8.

## End-to-end scenarios

Each scenario maps to spec acceptance criteria. "Expected" is the pass condition.

### S1. Gate off and unlabelled namespaces are unchanged (FR-043, FR-044)

1. With the gate off, `kubectl exec -n payments api-0 -- true` works as it does on the baseline cluster.
2. With the gate on, label a second namespace `staging` (not JIT) and repeat the exec as `engineer` with standing RBAC.

**Expected**: Both succeed exactly as before. No request objects are needed.

### S2. Core flow: file, approve, exec, record, expire (US1, FR-019, FR-031, FR-047, FR-048)

1. As `engineer`: `kubectl access request --namespace payments --pod api-0 --verb exec --duration 30m --reason "INC-1234 api 500s"`.
   **Expected**: request in `Pending`. `kubectl exec -n payments api-0 -- true` is refused with the "no active workload access request covers exec on pod/api-0" message.
2. As `teamlead`: `kubectl access approve -n payments <request>`.
   **Expected**: `phase: Active`, `approval.by` is `teamlead`, `expiresAt` = approval + 30 min.
3. As `engineer`: `kubectl exec -n payments -it api-0 -- sh`, type `echo hi`, exit.
   **Expected**: Works with no extra flags. A `WorkloadAccessSession` exists in `Closed`, with requester `engineer` and approver `teamlead`. Audit log has the session start annotation with request and approver.
4. Fast-forward the clock or use a 1-minute request, then retry exec.
   **Expected**: Refused with the "expired at" message. Request is `Expired`.

### S3. Self-approval and cross-namespace refusal (FR-009, US2-3, US2-5)

1. As `engineer` (who also holds approve rights for a test case), approve own request.
   **Expected**: `403`: cannot approve your own request.
2. As a team lead of `payments` only, approve a request in namespace `billing`.
   **Expected**: `403` from RBAC.

### S4. Scope narrowing and widening (FR-013, FR-014, FR-016, US3)

1. With an active request that has an open exec session, remove a verb and shorten the duration.
   **Expected**: Takes effect immediately. History entry with field diff. Open session still running.
2. Add a second pod target and extend the duration.
   **Expected**: Request shows `pendingChange`. Exec into the new pod is refused, naming the missing target. Exec into the original pod still works.
3. As `teamlead`, approve the change.
   **Expected**: New target usable. Approver sees diff with requester's reason beforehand.
4. Try extending past 8 hours from original approval.
   **Expected**: `422` with the ceiling message.

### S5. Session limit exact under concurrency (FR-021, US4-3)

1. Policy `default` requires `maxSessions`. File a request with `maxSessions: 1`. Approve.
2. Launch two `kubectl exec` sessions at the same instant against two apiservers if available.
   **Expected**: Exactly one admitted. The second receives the session-limit refusal.

### S6. Revocation closes open sessions within 30 seconds (FR-022, SC-004)

1. Open an exec session under an active request. Revoke as `teamlead`.
   **Expected**: New sessions refused immediately. The open session closes within 30 seconds (design target about 1 second). Recording is closed and readable.

### S7. Recording refusal and storage failure (FR-033, A-9)

1. Inject a recorder start failure (test hook in integration tests).
   **Expected**: Session refused with the recording-start message. No session object in `Recording`.
2. Inject a storage failure mid-session.
   **Expected**: Stream closes. Session `Failed`. Request condition `RecordingFailure=True`. Earlier chunks readable.

### S8. Node-level incident (US5, FR-027–FR-030)

1. Pod from `payments` runs on `gpu-a17`. Policy allows node targets (controller flag `--workload-access-allow-node-targets=true`, which is off by default).
2. File a node request for `gpu-a17` with verb `exec`; approve as `teamlead`.
   **Expected**: Approved. Controller creates the debug pod on `gpu-a17` with the feature's labels and owner reference.
3. `kubectl access exec` into the node environment.
   **Expected**: Session opens and is recorded.
4. File a node request for `gpu-b02` (no `payments` pod).
   **Expected**: Approval by `teamlead` refused with the "runs no pod from namespace" message. Operator approval succeeds.
5. Request `port-forward` on a node target.
   **Expected**: Refused at validation.

### S9. Grants for terminal services (FR-037–FR-041, US6)

1. Obtain a grant with `POST …/grants` on an active request. Use `Authorization: Bearer <token>` to exec.
   **Expected**: Session attributed to `engineer` and `teamlead`, recorded.
2. Revoke the request. Retry with the same grant.
   **Expected**: `401` with the request-phase message, even though the grant's own expiry is later.
3. Use the grant against a different request name.
   **Expected**: `403` bound-request message.

### S10. Replay and read access (FR-034, US7)

1. As a user with only `view` in `payments`, list sessions for the request, then replay one with `kubectl access replay <session>`.
   **Expected**: Requester, approver, target, verb and time range are visible. Playback keeps the original timing.
2. As a user with no access in `payments`, request the recording.
   **Expected**: `403`.

### S11. Escalation and notifications (FR-024, FR-026, A-3)

1. File a `sev1` request and leave it pending for 10 minutes.
   **Expected**: `WorkloadAccessEscalated` event. Request still `Pending`. No session possible.
2. Configure a webhook that is unreachable. Repeat S2.
   **Expected**: Request, approval and session work. `NotificationFailed` condition appears after retries.

## Security checks (run before Alpha)

- Confirm no path grants access to the requester before a different user approves (SC-005). Integration test covers approve, widen and grant issue.
- Confirm PSA exemption is limited to `system:serviceaccount:kube-system:workloadaccess-controller` (FR-030).
- Owner decisions for A-4 recorded before enabling node targets.

## Cleanup

```bash
kubectl delete workloadaccessrequests -n payments --all
kubectl label namespace payments access.k8s.io/just-in-time-
```

Expected: request deletion cascades sessions, chunks and grants (FR-035).
