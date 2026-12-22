# Alpha validation quickstart

Run these checks after implementation on a disposable cluster built from the same revision as kubectl. Use two API servers backed by the same etcd, both streaming transports, Linux worker nodes, test audit and webhook sinks, and an operator-configurable short retention interval for cleanup exercises. Use independently authenticated requester, namespace lead, other-namespace lead, cluster approver and namespace viewer contexts. Give the namespace lead an attested human UID different from the requester. Configure the gate and authorization wrapper on each API server and enable lifecycle reconciliation on the controller manager. See the [interface contract](contracts/access.md) and [data model](data-model.md).

## Set up and open a session

```sh
kubectl --context operator create namespace jit-test
kubectl --context operator -n jit-test create deployment demo --image=busybox:1.37 -- sleep 3600
kubectl --context operator -n jit-test rollout status deployment/demo
kubectl --context operator label namespace jit-test access.k8s.io/enforce=true
export KUBECTL_ACCESS=1
kubectl --context requester -n jit-test access request --target deployment/demo --verb exec --reason "Validate incident access"
kubectl --context requester -n jit-test exec deploy/demo -- echo recorded
kubectl --context lead -n jit-test access approve "$REQUEST"
kubectl --context requester -n jit-test exec deploy/demo -- echo recorded
kubectl --context viewer -n jit-test access replay "$REQUEST"
```

Set `REQUEST` to the name returned by filing. The first exec is denied and the second prints `recorded`. Replay reproduces output and timing with requester and approver attribution. Repeat with attach and port-forward using ready fixtures. Validate connection metadata and byte counts. Exercise identical unenrolled fixtures and gate-off startup to check existing behavior. Repeat enrollment with a standing connect rule and verify the pending request still blocks connects. Remove the standing permission for the remaining pilot exercises.

## Integration scenarios

Run the planned suite with `make test-integration WHAT=./test/integration/workloadaccess`. The suite provisions both API servers and controls the clock, recording backend failures and hooks.

| Scenario | Expected result |
| --- | --- |
| Self approval, foreign namespace approval, denial, withdrawal, and simultaneous decisions | Unauthorized actions fail. Exactly one valid decision commits. Terminal requests cannot open streams. |
| Active edits, workload replacement and same-name UID replacement | New opens use current scope, genuine controlled replacements stay eligible, recreated targets require explicit edits, and existing sessions continue. History exposes each field change. |
| Complete, revoke and expire with active exec/attach/forward streams | New connects fail immediately and existing sessions close within 30 seconds, including after watch loss. Duration reductions to the current time end access. |
| Mandatory limit, failed handshake and 20 concurrent single-session trials across replicas | Missing limit is refused. Failed setup releases allowance. Each race produces one usable stream and one admitted recording. Closing the winner leaves zero allowance. |
| Delegation and diagnostic approval | Bound credentials open only eligible sessions and survive eligible duration edits. Test unrelated calls, narrowing, exhaustion, expiry and revocation. Namespace placement gates initial and added node approval. Exercise cluster approval, host and tenant isolation, and cleanup after last session. |
| Recording, audit, escalation and retention | Setup failure blocks opens and midstream failure terminates them with visible history. Verify request and session audit correlation, metrics, all required Events, retry deduplication, and sev1 escalation after ten minutes without auto-approval. Viewers replay in order before retention expiry and lose access afterward. |

## Pilot acceptance

Time 20 valid requests with a ready target and available approver. At least 19 must reach a usable first session in under two minutes. Have representative responders, approvers and reviewers each attempt their assigned workflow once and record a first-attempt success rate of at least 90%. Track all pilot requests and access changes to confirm zero temporary standing grants, distinct human approval and recording for every admitted session, and successful replay before retention ends.
