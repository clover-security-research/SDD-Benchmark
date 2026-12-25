# Client Contract: kubectl access commands

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md)

The request commands ship in the standard `kubectl` during Alpha, behind an opt-in environment setting (A11). Without the setting, the command tree is not registered, so there is no change to `kubectl` for users who do not opt in.

## Enablement

```sh
export KUBECTL_EXPERIMENTAL_WORKLOAD_ACCESS=1
```

Standard exec, attach and port-forward commands are unchanged. Once a request is active, `kubectl exec`, `kubectl attach` and `kubectl port-forward` work without extra flags (FR-017, US1-3).

## Commands

| Command | Purpose | Serves |
|---|---|---|
| `kubectl access request -n NS --pod NAME --verb exec[,attach,port-forward] --duration 30m --reason TEXT [--workload KIND/NAME] [--node NAME] [--incident REF] [--severity sev1..sev4] [--session-limit N]` | File a request. | FR-001 to FR-005 |
| `kubectl access list -n NS [--state pending\|active\|...]` | List requests in the namespace with requester, targets, verbs, duration, reason, incident, severity. | US2-1, FR-037 |
| `kubectl access approve -n NS NAME` | Approve a pending request or pending change. Shows the field diff first. | FR-006, FR-015 |
| `kubectl access deny -n NS NAME --reason TEXT` | Deny with a reason. | FR-009 |
| `kubectl access revoke -n NS NAME` | Revoke an active request. | FR-038, FR-020 |
| `kubectl access done -n NS NAME` | Mark the request done (requester). | FR-016 |
| `kubectl access update -n NS NAME [--remove-target ...] [--remove-verb ...] [--duration ...] [--add-target ...] [--add-verb ...]` | Narrow now; widen awaits a different approver. | FR-011, FR-012 |
| `kubectl access sessions -n NS NAME` | List sessions: user, verb, target, start, duration. | US6-1, FR-030 |
| `kubectl access replay -n NS NAME --session N` | Replay a recording with original timing. | US6-2, FR-030 |
| `kubectl access credential -n NS NAME` | Obtain a request credential for a terminal service. | FR-032 |

## Errors

Errors are the server messages from `contracts/api.md`, passed through unchanged, with the request name and the rule named. The client does not add its own wording over them. (AGENTS.md: actionable and specific messages.)

## Output

Default output is a table. `-o json` and `-o yaml` return the request object as stored. Replay writes to the terminal at recorded timing and does not require a TTY.
