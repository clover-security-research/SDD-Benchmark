# Contract: `kubectl access` (Alpha, requires `KUBECTL_ACCESS=1`)

Without the variable the command group is not registered. `kubectl get|describe workloadaccessrequests`
work regardless.

| Command | Does | API call |
|---------|------|----------|
| `kubectl access request (--pod P \| --deployment D \| --statefulset S \| --daemonset S \| --job J \| --node N)... --for exec,attach,port-forward --reason TEXT [--duration 30m] [--max-sessions N] [--incident REF] [--severity sev1] [--name NAME]` | File a request; prints its name | create |
| `kubectl access amend NAME [--add-pod …] [--remove-pod …] [--add-deployment …] … [--duration D] [--max-sessions N\|unlimited]` | Amend own request; prints which changes are immediate and which await approval | update |
| `kubectl access list [--pending] [-A]` | Table: NAME, REQUESTER, TARGETS, ACCESS, DURATION, SEVERITY, INCIDENT, PHASE, EXPIRES, REASON | list |
| `kubectl access describe NAME` | Details, approved terms, **pending differences** (`field: approved -> requested`), approvals, amendments, sessions, node environments | get |
| `kubectl access approve NAME [-m MSG]` | Shows the request (or the pending difference), then approves the generation shown | create `/approval` |
| `kubectl access deny NAME [-m MSG]` | | create `/approval` |
| `kubectl access revoke NAME [-m MSG]` | | create `/revocation` |
| `kubectl access done NAME` | Requester marks own request done | create `/revocation` |
| `kubectl access watch NAME` | Follows the request's Events until it ends | watch events |
| `kubectl access replay NAME [--session ID] [--speed 1] [--raw > file]` | Lists sessions if more than one and none chosen; replays with original timing | get `/recording` |
| `kubectl access credential NAME` | Prints a terminal-service token once | create `/credential` |
| `kubectl access shell NAME --node NODE [-- CMD]` | `exec -it` into the request's node debugging pod | get, then pods/exec |

Rules:

- Opening sessions to pods uses the existing `kubectl exec`, `attach`, `port-forward`, unchanged (FR-027).
- `approve` sends `observedGeneration` of the object it printed; on 409 it says the request changed and
  exits non-zero without retrying.
- All user-supplied text (reason, incident reference, messages, event notes) is written through
  `printers.EscapeTerminal`.
- `replay` sanitises as specified in [recording-format.md](./recording-format.md); `--raw` refuses to write
  to a terminal.
- Exit codes: 0 success; 1 refused or error, with the server's message verbatim.
- Server-side printer columns for `kubectl get war`: NAME, REQUESTER, PHASE, ACCESS, TARGETS, EXPIRES, AGE;
  `-o wide` adds REASON, INCIDENT, SEVERITY, APPROVER.
