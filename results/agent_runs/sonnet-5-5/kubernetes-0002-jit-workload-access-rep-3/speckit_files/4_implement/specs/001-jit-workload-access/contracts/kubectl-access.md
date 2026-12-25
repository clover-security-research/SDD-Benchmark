# Contract: `kubectl access`

Alpha. Visible only when `KUBECTL_ACCESS=true`. All subcommands use the standard kubectl flags (`-n`, `--context`, `-o`).

| Command | Behaviour |
|---|---|
| `kubectl access request --target pod/NAME [--target deployment/NAME ...] --verbs exec,attach --duration 1h --reason TEXT [--incident ID] [--severity sev1] [--max-sessions N]` | Create a request; prints the name and "waiting for approval". Node targets: `--target node/NAME`. |
| `kubectl access list [-n NS] [-A] [-o ...]` | Table: name, requester, targets, phase, expires. |
| `kubectl access describe NAME` | Request, approval, expansions, sessions, and events including `Updated` diffs. |
| `kubectl access approve NAME [--expansion]` | Sends `approval` with the `specHash` of what the approver was just shown. Exit code non-zero with the server's reason on refusal. |
| `kubectl access deny NAME --reason TEXT` | Denies. |
| `kubectl access revoke NAME` | Approver revoke. |
| `kubectl access done NAME` | Requester completes. |
| `kubectl access watch [NAME]` | Tails the request's events. |
| `kubectl access replay NAME [--session ID]` | See [recording.md](recording.md). |

Exec, attach and port-forward are unchanged: `kubectl exec`, `kubectl attach`, `kubectl port-forward` work with no new options (FR-017).

Errors name the reason and the fix, for example: `refused: request "fix-db" expired at 14:05:00Z; file a new request with kubectl access request`.
