# Contract: `kubectl access` (Alpha)

Available only when `KUBECTL_ACCESS=true` (`1` is also accepted). Otherwise `kubectl access` returns
`unknown command`. Code: `staging/src/k8s.io/kubectl/pkg/cmd/access/`. All subcommands accept `-n`,
`-o json|yaml|wide|name` where they list or show objects, and use the standard kubeconfig flags.

| Command | Maps to | Notes |
|---|---|---|
| `kubectl access request --target pod/NAME [--target deployment/NAME ...] --verb exec[,attach,portforward] [--duration 30m] [--session-limit N] --reason TEXT [--incident REF] [--severity sev1..sev4] [--wait]` | create request | Prints the request name. `--wait` blocks until a decision is made. |
| `kubectl access list [--mine] [--state pending\|active\|ended] [-A]` | list | Columns: NAME, REQUESTER, TARGETS, VERBS, DURATION, SEVERITY, INCIDENT, REASON (truncated), STATE, AGE (US2-1). |
| `kubectl access describe NAME` | get + events | Shows requester, approvals, approved scope, requested scope, **diff** (`+`/`-` per field), sessions table, conditions and events (US4-3). |
| `kubectl access approve NAME [--reason]` | POST `/approve` | Sends the generation the user last saw: it fetches, shows a summary and the diff, and asks for confirmation (`--yes` skips the prompt). On 409 it prints the new diff. |
| `kubectl access deny NAME [--reason]` | POST `/deny` | |
| `kubectl access revoke NAME [--reason]` | POST `/revoke` | |
| `kubectl access done NAME` | POST `/done` | |
| `kubectl access amend NAME [--add-target ...] [--remove-target ...] [--add-verb ...] [--remove-verb ...] [--duration D] [--session-limit N]` | patch spec | Reports which parts took effect immediately and which are pending approval. |
| `kubectl access watch [NAME]` | watch events (`regarding.kind=WorkloadAccessRequest`) | Tails the FR-047 events. |
| `kubectl access replay NAME [--session N] [--show-input]` | list recordings | Without `--session` it lists sessions. See [recording-format.md](./recording-format.md). |
| `kubectl access token NAME [--expiration 1h]` | POST `/token` | Prints the token to stdout only. |
| `kubectl access exec NAME --node NODE [-- cmd]` | exec into the debug pod in `workload-access-system` | A convenience wrapper for node targets. Prints `NodeDebugReady` status while waiting. |

Exit codes: 0 on success. 1 on any API error, with the server's message printed verbatim (the messages are
written to be actionable; see the error contract).

Ordinary `kubectl exec`, `attach` and `port-forward` are unchanged (FR-022).
