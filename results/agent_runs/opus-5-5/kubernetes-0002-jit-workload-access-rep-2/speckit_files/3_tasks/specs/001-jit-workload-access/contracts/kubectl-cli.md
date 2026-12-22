# Contract: `kubectl access` (Alpha, needs `KUBECTL_WORKLOAD_ACCESS=true`)

The command group isn't registered unless the environment variable is set. Every subcommand takes the standard `-n/--namespace`, `--context` and `-o` flags. Ordinary `kubectl exec|attach|port-forward` take **no new flags** (FR-022).

| Command | Behaviour | Exit status |
|---------|-----------|-------------|
| `kubectl access request <pod>\|<kind>/<name>\|node/<name> [more targets] --verb=exec[,attach,port-forward] [--duration=1h] [--max-sessions=N] --reason=TEXT [--incident=REF] [--severity=sev1..sev4] [--wait]` | Creates a `WorkloadAccessRequest` with `generateName: <first-target>-` and prints its name. `--wait` blocks until the request is Active, Denied or Expired. | 0 when created (or when it became Active with `--wait`); 1 when Denied or Expired with `--wait` |
| `kubectl access list [--all-namespaces] [--phase=Pending,...] [--mine]` | Table: `NAME PHASE REQUESTER TARGETS VERBS REMAINING SEVERITY INCIDENT REASON AGE` | 0 |
| `kubectl access describe <name>` | Requester, approver, phase, remaining time, reason, incident and severity; **approved vs proposed scope diff** when an expansion is pending; history; sessions (number, user, verb, target, start/end, credential); node environments; recent events | 0 |
| `kubectl access approve <name> [--message=TEXT]` | Shows the diff, then sends `approval` with `decision=Approve` and the currently observed `generation`. `--yes` skips the confirmation prompt. | 0 or the API error |
| `kubectl access deny <name> [--message=TEXT]` | `approval` with `decision=Deny` | 0 or the API error |
| `kubectl access revoke <name> [--message=TEXT]` | `revocation` | 0 or the API error |
| `kubectl access done <name>` | `revocation` by the requester (recorded as `done=true`) | 0 or the API error |
| `kubectl access edit <name> [--add-target=..] [--remove-target=..] [--verb=..] [--duration=..] [--max-sessions=..]` | Patches spec. It prints `narrowed (effective now)` or `expansion pending approval` from the resulting status. | 0 or the API error |
| `kubectl access credential <name> [-o json]` | Prints the token (or a JSON `WorkloadAccessCredential`) to stdout, once | 0 or the API error |
| `kubectl access replay <name> [--session=N] [--list] [--raw]` | `--list` lists sessions. By default it replays session N (default: the latest) in the terminal with the original timing. For port-forward sessions it prints a connection timeline. `--raw` writes the reassembled asciicast v2 stream to stdout. Speed control and search are out of scope (spec assumption). | 0; 1 if the recording is incomplete (missing chunk index); recording-read is forbidden → API 403 |
| `kubectl access watch [--all-namespaces]` | Streams Events whose `regarding.kind=WorkloadAccessRequest` as `TIME REASON REQUEST ACTOR MESSAGE` lines | Runs until interrupted |

Rules:

- No command writes `spec.requester` or any status field.
- `approve` refuses locally (exit 1, no API call) when the requester is the current user, using the same check as the server.
- Server errors are printed unchanged, because the server messages in [api-types.md](./api-types.md) and [authorization.md](./authorization.md) are already actionable.
