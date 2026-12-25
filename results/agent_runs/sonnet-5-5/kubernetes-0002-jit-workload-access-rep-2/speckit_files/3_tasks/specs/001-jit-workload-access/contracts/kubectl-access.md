# Contract: `kubectl access` (enabled with `KUBECTL_ACCESS=1`)

| Command | Behaviour |
|---------|-----------|
| `kubectl access request --pod P \| --workload deploy/D \| --node N [--exec] [--attach] [--port-forward] --duration 30m --reason R [--incident I] [--severity sev1] [--max-sessions 1] [--wait]` | Creates a request; prints name; `--wait` blocks until approved/denied. Default verb set: `exec`. |
| `kubectl access list [-n ns] [-A] [--pending]` | Table: name, requester, targets, verbs, state, expires |
| `kubectl access describe NAME` | Spec, state, approver, pending diff (from `RequestUpdated`/`status.pendingExpansion`), sessions, events |
| `kubectl access approve NAME [--message M]` / `deny NAME` | Reads the request, sends `observedSpecHash`; prints refusal reasons verbatim |
| `kubectl access revoke NAME` | Revokes (approver/admin) |
| `kubectl access done NAME` | Requester revokes own request (FR-014) |
| `kubectl access watch [NAME] [-n ns]` | Tails events (FR-037) |
| `kubectl access replay NAME [--session N]` | Streams recording to the terminal with original timing; default last session |
| `kubectl access credential NAME` | Prints token JSON for terminal services |

Exit codes: 0 success, 1 error, 2 refused by policy/authorization (message names the reason). Output formats: table, `-o json|yaml`.
Without `KUBECTL_ACCESS=1` the command is absent. Ordinary `kubectl exec|attach|port-forward` is unchanged (FR-015).
