# Contract: `kubectl access`

Registered only when `KUBECTL_ACCESS` is `1` or `true`. The shared `FeatureGate.IsEnabled` accepts only `true`, so this command parses the variable itself. Standard flags (`-n`, `-o`, `--context`) apply.

| Command | Behaviour |
|---|---|
| `request TARGET... --verb=exec[,attach] --reason=TEXT [--duration=1h] [--max-sessions=N] [--incident=REF] [--severity=sev1] [--wait]` | Files a request and prints its name. `TARGET` is `pod/x`, `deploy/x`, `sts/x`, `ds/x`, `job/x` or `node/x`. `--wait` follows until decided |
| `list [-A] [--phase=P] [--mine]` | Table: name, requester, targets, verbs, phase, expires, sessions |
| `describe NAME` | Scope, pending difference, approvals, sessions, history, and the node entry command if any |
| `approve NAME [--yes] [--message=TEXT]` | Shows what is being approved, and for an amendment only the difference; asks; submits the UID and generation it displayed |
| `approve NAME --generation=N` | For scripts. Fails if N is not current |
| `deny NAME [--message=TEXT]` | Same version check |
| `revoke NAME [--message=TEXT]` | For requesters and approvers |
| `complete NAME` | For the requester: revoke with reason `Completed` |
| `watch [NAME]` | Follows history |
| `replay SESSION [--no-timing]` | Plays a recording with original timing. For port-forward, prints connections |

Amendments use `kubectl edit` or `kubectl patch` on the request.

## Rules

- On 409, `approve` says the request changed and asks the user to review again. It never retries with a new generation.
- Without a terminal, `approve` needs `--yes` or `--generation`.
- All user-supplied text (reason, names, messages, command) is escaped before printing, including C1 controls (U+0080 to U+009F), which the existing `printers.EscapeTerminal` does not cover.
- `replay` parses the stream and passes only printable text, tab, newline, carriage return, backspace, colour/style, cursor movement and erase sequences. It drops everything else, including OSC (clipboard, title), DCS, APC, mode changes and status queries that would make the terminal send input. Sequences split across frames are handled. It resets style on exit, including on interrupt.

## Changes to existing commands

`kubectl exec POD`: if the initial pod GET is Forbidden and a pod was named directly, continue and let the server validate the container. All other errors are unchanged. This is how requesters enter node environments:

```
kubectl exec -it -n kube-workload-access <pod> -- chroot /host
```
