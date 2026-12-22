# Contract: `kubectl access`

Available only when `KUBECTL_ACCESS=1` (kubectl `cmdutil.FeatureGate`). Without it, `kubectl access` is an unknown command. All subcommands accept the standard `-n/--namespace`, `--context`, `-o` where noted. Exit code 0 on success, 1 on server/validation error with the server message printed verbatim.

| Command | Arguments / flags | Behaviour |
|---|---|---|
| `kubectl access request` | `--pod NAME`, `--deployment NAME`, `--statefulset NAME`, `--daemonset NAME`, `--job NAME`, `--node NAME` (each repeatable; ≥1 required); `--verb exec\|attach\|portforward` (repeatable; default `exec`); `--for DURATION` (default `1h`); `--reason TEXT` (required); `--incident REF`; `--severity sev1..sev4`; `--max-sessions N`; `--name NAME` (default generated `<user-short>-<rand5>`); `--wait` (block until approved/denied, print state) | Creates a request. Prints name and `waiting for approval; approvers can run: kubectl access approve -n <ns> <name>`. |
| `kubectl access list` | `-A`, `--state pending\|active\|ended\|all` (default `pending,active`), `-o wide\|json\|yaml` | Table: NAME, REQUESTER, TARGETS, VERBS, DURATION, REASON, INCIDENT, SEVERITY, MAX-SESSIONS, STATE, AGE (acceptance 3.1). |
| `kubectl access describe NAME` | | Spec, effective scope, pending amendment diff (`+`/`-` per field, state `pending approval`/`applied`), approvals history, sessions (metadata), recent Events. |
| `kubectl access approve NAME` | `--message TEXT`, `--amendment` (approve pending amendment; default auto-detects) | Reads the request, shows a one-screen summary, sends `ApproveAmendment`/`Approve` with the displayed `generation`. `--yes` skips the prompt. |
| `kubectl access deny NAME` | `--message TEXT`, `--amendment` | `Deny` / `DenyAmendment`. |
| `kubectl access revoke NAME` | `--message TEXT` | `Revoke`. |
| `kubectl access done NAME` | | Requester: patch `spec.relinquished=true`. |
| `kubectl access amend NAME` | same target/verb flags prefixed `--add-…` / `--remove-…`, `--for DURATION`, `--max-sessions N\|unset` | Requester: patches spec; prints whether the change applied immediately or awaits approval. (Spec story 4.) |
| `kubectl access watch [NAME]` | `-A` | Streams Events whose `regarding` is a `WorkloadAccessRequest` (events.k8s.io/v1 watch with field selector). |
| `kubectl access replay NAME` | `--session N` (default: list sessions, replay the only one or prompt) | Requires recording-reader. exec/attach: writes stdout/stderr to the terminal with original timing; stdin shown dimmed when not echoed by TTY. port-forward: prints open/close, ports and byte counts. No `--speed` (Alpha). |
| `kubectl access standing` | `-n NS` or `-A` | Operator report of subjects still holding standing session RBAC in JIT namespaces ([operator-config.md](./operator-config.md#standing-access-report-fr-005)). |
| `kubectl access token NAME` | `-o json` | Requester: prints a grant credential (for terminal services/bots). |

`kubectl exec|attach|port-forward` are unchanged; denial text comes from the server ([authorization.md](./authorization.md)).
