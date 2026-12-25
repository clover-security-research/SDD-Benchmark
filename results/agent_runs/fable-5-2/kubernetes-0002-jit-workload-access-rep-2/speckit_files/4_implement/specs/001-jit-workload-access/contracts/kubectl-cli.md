# Contract: `kubectl alpha access`

Available only when `KUBECTL_WORKLOAD_ACCESS=true` is set; otherwise the command group is not
registered. All commands honour `-n/--namespace` and the usual kubeconfig flags. `exec`, `attach`
and `port-forward` to covered pods use the existing commands with no new options (FR-019).

| Command | API call | Notes |
|---|---|---|
| `request NAME --target KIND/NAME… --verb VERB… --reason TEXT [--duration 1h] [--session-limit N] [--incident REF] [--severity sevN]` | create request | `--target` accepts `pod/x`, `deployment/x`, `statefulset/x`, `daemonset/x`, `job/x`, `node/x`. Prints name and phase |
| `get [NAME]` | list/get | Same output as `kubectl get workloadaccessrequests`; supports `-o`, `-w` |
| `describe NAME` | get + events | Layout below |
| `edit-scope NAME [--add-target …] [--remove-target …] [--add-verb …] [--remove-verb …] [--duration …] [--session-limit N\|none]` | update | States whether the change is effective now (narrowing) or waiting for approval (widening) |
| `approve NAME [--message TEXT]` | create `approval` | Reads the request, prints what is being approved (the pending diff if active), sends the UID and generation it read. `--yes` skips the confirmation prompt |
| `deny NAME [--message TEXT]` | create `approval` (Deny) | |
| `revoke NAME [--message TEXT]` | create `revocation` | |
| `done NAME` | create `completion` | |
| `events NAME [-w]` | list/watch events regarding the request | |
| `token NAME` | create `token` | Prints only the token to stdout; expiry to stderr |
| `node-shell NAME [--node NODE] [-- COMMAND…]` | connect `pods/exec` in `kube-node-debug` | Reads pod name from `status.nodeEnvironments`; waits for it to be `Ready`; default command is a shell with the host root at `/host` |
| `replay NAME --session ID [--speed 1.0] [--no-timing]` | get `recording` | Sanitised playback, see below |

Exit status is non-zero on any refusal; the server's message is printed unchanged.

## `describe` layout

Each field is on its own labelled line. Free text is printed after validation has already excluded
control and format characters, and is additionally quoted.

```text
Name:        inc-4711
Namespace:   payments
Phase:       Active (expires in 41m, at 2027-01-10T04:04:05Z)
Requester:   dana
Approver:    lee (2027-01-10T03:04:05Z)
Severity:    sev1
Incident:    "PAY-4711"
Reason:      "checkout latency, need heap dump"
Verbs:       exec
Targets:
  Deployment/api
  !! NODE gpu-a17   (full administrative access to the node)
Duration:    1h0m0s
Sessions:    2 used, limit 5
Pending change (generation 4, awaiting approval):
  + target  Deployment/worker
  ~ duration  1h0m0s → 2h0m0s
Session history:
  ID        VERB  POD            OPENED-BY  START     END       REASON        RECORDING
  9f2c…     exec  api-7c9d-x2x   Direct     03:05:10  03:31:40  ClientClosed  47 KiB
Events:
  …
```

## `replay` safety rules

- Recorded bytes are never written to the terminal unmodified. Every C0 and C1 control character
  except newline, carriage return and tab is shown as visible text (`^[`, `\x9b`), so no escape
  sequence can be interpreted by the reviewer's terminal.
- Input events are shown on their own lines with an `in>` marker, including input the original
  session did not echo; control keys appear in caret notation.
- Output to a non-terminal (pipe, file) applies the same transformation.
- Timing follows the recorded offsets, scaled by `--speed`; `--no-timing` prints immediately.
- An incomplete recording ends with `-- recording incomplete: no trailer --`.
