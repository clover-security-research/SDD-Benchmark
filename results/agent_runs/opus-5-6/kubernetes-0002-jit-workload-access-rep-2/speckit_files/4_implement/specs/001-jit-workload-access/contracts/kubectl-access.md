# Contract: `kubectl access`

Available only when `KUBECTL_ACCESS=1` (or `true`). Standard kubectl flags (`-n`, `--context`, `-o`) apply.

| Command | Purpose |
|---|---|
| `request TARGET... --verb=exec[,attach,portforward] --reason=TEXT [--duration=1h] [--max-sessions=N] [--incident=REF] [--severity=sevN] [--wait]` | file |
| `amend NAME [--add-target] [--remove-target] [--add-verb] [--remove-verb] [--duration] [--max-sessions]` | change own request |
| `list [--state=pending,active] [-A]` | list |
| `describe NAME` | details, sessions, history, approved vs. proposed scope |
| `approve NAME [--yes]` / `deny NAME [--message]` | decide |
| `revoke NAME [--message]` / `complete NAME` | end |
| `watch [NAME]` | follow changes until interrupted |
| `replay NAME [--session=ID] [--no-timing]` | replay recordings |

`TARGET` is `pod/x`, `deployment/x`, `statefulset/x`, `daemonset/x`, `job/x` or `node/x`.

## Behavior

- `approve` shows the full scope first, or for an amendment a line-by-line comparison built from `status`, never from
  Events. It then asks for confirmation and sends the generation **it displayed**. If the request changed meanwhile it
  prints the new version and exits 1; it never retries by itself. Without a terminal, `--yes` is required.
- `request` and `approve` state that sessions are recorded, including typed input.
- `request --wait` prints the matching `kubectl exec` command when access is ready, including debug pod and namespace
  for node targets. Exits 1 if denied, lapsed or ended.
- Refusals print the server's cause and next step. If the server does not serve the API, the message says that just-in-time
  access is not enabled in the cluster.
- All text from users or the server is escaped before printing.
- `replay` reads chunks page by page. Output passes the allow-list filter in
  [R19](../research.md#r19-kubectl). Incomplete recordings are labelled before and after. Gaps are shown. Typed input
  is shown for sessions without a TTY; with a TTY the echo is already in the output. Port-forward sessions print a table
  of connections.

Exit codes: 0 success, 1 refused or failed.

`-o json|yaml` on `list` and `describe` prints the API objects unchanged.
