# Quickstart: Just-in-Time Workload Access

**Feature**: `001-workload-access-jit` | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide shows how to check that the feature works end to end. It is a validation guide, not an implementation guide. Implementation detail is in [data-model.md](./data-model.md), [research.md](./research.md) and `tasks.md`.

## Prerequisites

- A kube-apiserver and kube-controller-manager built from this branch.
- A test cluster where you are a cluster operator (can set feature gates, flags and namespace labels).
- Two user accounts: `engineer` (no standing `pods/exec`, `pods/attach`, `pods/portforward`) and `lead` (approval rights in the namespace). Also a `view`-only user, `reviewer`.
- `KUBECTL_ACCESS=1` set in the shell that runs `kubectl access`.
- A test namespace `jit-test` with a Deployment `web` (one or more replicas) and a pod on a known node.

## Setup

1. Enable the gate on kube-apiserver: `WorkloadAccessRequests=true` (off by default, FR-044).
2. Enable escalation only in the escalation scenario. Default is off (FR-043). On kube-controller-manager: `--workloadaccess-escalation-enabled=true`.
3. Set the notification URL on kube-apiserver only in the notification scenario: `--workloadaccess-notification-url=<url>`.
4. Remove the test engineer's standing `pods/exec`, `pods/attach` and `pods/portforward` rights (spec Assumptions: standing access removal is the operator's job).
5. Label the namespace for JIT: `access.k8s.io/jit=true` (FR-045).
6. Grant the lead approval rights in `jit-test` (RBAC on `workloadaccessrequests/approve`). Do not grant it to the engineer.

## Scenario A: request, approve, use, record (User Story 1)

| Step | Command | Expected |
|------|---------|----------|
| A1 | As `engineer`: `kubectl exec -n jit-test <pod> -- true` | Refused. Message names the missing request and `kubectl access request` (FR-048). |
| A2 | As `engineer`: `kubectl access request -n jit-test --pod <pod> --verbs exec --duration 30m --reason "incident 42"` | Prints request name. Phase `Pending`. |
| A3 | As `engineer`: `kubectl exec` to the pod | Refused until approved. Message says the request is pending. |
| A4 | As `engineer`: `kubectl access approve <name>` | Refused: approver must be a different account (FR-009). Request stays `Pending`. |
| A5 | As `lead`: `kubectl access approve <name>` | Approved. `approver` is `lead`. Phase `Active`. |
| A6 | As `engineer`: `kubectl exec -it -n jit-test <pod> -- sh` then run `echo hello`, exit | Session opens with no extra flags (FR-014). |
| A7 | As `reviewer`: `kubectl access sessions <name>` | One session, sequence 1, requester `engineer`, approver `lead` (SC-003). |
| A8 | As `reviewer`: `kubectl access replay <name> --session 1` | Output shows `hello` with original timing (FR-030). |
| A9 | As a user with no `view`: `kubectl access replay <name> --session 1` | Refused (US7 AS2). |
| A10 | As `engineer`: `kubectl exec` to a different pod in `jit-test` | Refused: request does not cover the pod (US1 AS6). |
| A11 | As `engineer`: `kubectl exec` with `--verbs` not approved (for example `attach`) | Refused: verb not in request (US1 AS6). |

## Scenario B: revoke and expiry close open sessions (User Story 2)

| Step | Expected |
|------|----------|
| B1 | With an active request and a running `kubectl exec -it ... -- sh`, run `kubectl access revoke <name>` as `lead`. |
| B2 | The open shell closes within 30 seconds (FR-024, SC-004). |
| B3 | New `kubectl exec` is refused, message says the request was revoked (FR-023). |
| B4 | Use a grant token issued before revoke: refused (FR-025, US8 AS4). |
| B5 | Expiry variant: file with `--duration 2m`, approve, open a session, wait for the duration. Session closes within 30 seconds of expiry, and new sessions are refused. |

## Scenario C: update during an incident (User Story 4)

| Step | Expected |
|------|----------|
| C1 | As `engineer`: `kubectl access update <name> --add-pod <other-pod>` (or `--workload Deployment/web`). |
| C2 | `kubectl exec` to the new target succeeds with no new approval (SC-006). |
| C3 | The open session from A6 was not interrupted (FR-019). |
| C4 | `kubectl access get <name>` shows an `Updated` event with the field diff (FR-020). `lead` sees the same. |
| C5 | Extend to 9h: refused, message gives the 8h maximum (FR-018, US4 AS2). |

## Scenario D: namespace policy (User Story 5)

| Step | Expected |
|------|----------|
| D1 | Set a policy in `jit-test` requiring a session limit (`WorkloadAccessPolicy` named `default`). |
| D2 | File a request with no `--session-limit`: refused, names the required field (FR-033). |
| D3 | File with `--session-limit 1`, approve, open one session. The second attempt is refused and names the limit (US5 AS2). |
| D4 | Run two `kubectl exec` attempts at the same moment under limit 1: exactly one is admitted (spec edge case). |

## Scenario E: cross-namespace and self-approval (User Story 3)

| Step | Expected |
|------|----------|
| E1 | As `lead` of `jit-test`: approve a pending request in another namespace. Refused (FR-013, SC-005). |
| E2 | As `lead`: `kubectl access list -n jit-test --pending` shows requester, targets, verbs, duration, reason, incident and severity (US3 AS1). |
| E3 | As `lead`: `kubectl access deny <name> --reason "use the runbook"`. Requester sees the reason in `kubectl access get` (FR-012). |

## Scenario F: node request (User Story 6)

| Step | Expected |
|------|----------|
| F1 | Schedule a pod from `jit-test` on node X. As `engineer`: `kubectl access request -n jit-test --node X --verbs exec`. |
| F2 | `lead` approves: accepted (FR-034). |
| F3 | Node request for node Y with no `jit-test` pods: `lead` approval refused, message says a cluster operator must approve (US6 AS2). A cluster operator can approve. |
| F4 | `--verbs port-forward` on a node request: refused at filing (FR-004). |
| F5 | Open a node session: runs in the node debug pod for that node and is recorded (FR-035). |
| F6 | End the request. The node debug pod is removed (US6 AS5). |

## Scenario G: standing access and other namespaces (regression)

| Step | Expected |
|------|----------|
| G1 | In a namespace without the JIT label, `kubectl exec` behaves exactly as before (FR-015, SC-007). |
| G2 | The existing access-control suites pass without modification (SC-007). |
| G3 | In `jit-test`, `engineer` with `view` can still `get pods` and `get secrets` as before (FR-016). |

## Scenario H: terminal service (User Story 8)

| Step | Expected |
|------|----------|
| H1 | As `engineer`, with an active request: `kubectl access token <name>`. |
| H2 | A test client opens an exec session to a covered pod with the token. Succeeds, recorded as `engineer` (SC-009). |
| H3 | Same token, uncovered pod: refused (US8 AS3). |
| H4 | Revoke the request. Same token: refused (US8 AS4). |

## Scenario I: escalation and notifications (User Story 9)

Run only with escalation enabled.

| Step | Expected |
|------|----------|
| I1 | File a sev1 request. Wait 10 minutes with no decision. It becomes `Active` with approver `system:workloadaccess-escalation` and an `Escalated` event (FR-043). |
| I2 | File a sev2 request. Wait 10 minutes: no change (US9 AS2). |
| I3 | Escalation disabled (default): a sev1 request stays `Pending` (US9 AS4). |
| I4 | With the notification URL set, file, approve, update, revoke: each produces a POST to the URL. Unset: events still appear on the request (US9 AS6). |

## Automated checks

Run these from the repo root. They cover the behaviour above in tests.

```text
make test WHAT=./pkg/kubeapiserver/authorizer/workloadaccess
make test WHAT=./pkg/registry/access/...
make test WHAT=./pkg/registry/core/pod/rest        # gate off: unchanged behaviour
make test WHAT=./pkg/workloadaccess/...
make test WHAT=./pkg/controller/workloadaccess
make test-integration WHAT=./test/integration/access
make verify
```

Expected: all pass. `make verify` checks generated code, boilerplate and formatting (AGENTS.md).

## Known limitations (Alpha)

- Recordings are readable by anyone with `view` in the namespace. Secrets printed to the terminal are visible to them (spec Assumptions). Do not rely on this feature for secret-bearing workloads without that in mind.
- `kubectl auth can-i` does not reflect JIT coverage (see [kubectl-access.md](./contracts/kubectl-access.md)).
- The four-eyes check compares account identity only (spec Assumptions).
- Standing rights must be removed by the operator. Until then, sessions are allowed by either path.
