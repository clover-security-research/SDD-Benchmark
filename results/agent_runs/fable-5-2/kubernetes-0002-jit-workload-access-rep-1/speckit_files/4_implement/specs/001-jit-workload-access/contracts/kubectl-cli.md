# Contract: kubectl commands

Registered under `kubectl alpha access` only when `KUBECTL_WORKLOAD_ACCESS=true`. All commands honour `-n`,
`-o json|yaml|name` where a resource is printed, and exit non-zero with the server's message on refusal.
`kubectl exec`, `attach` and `port-forward` gain no flags (FR-023).

| Command | Purpose | API call |
|---|---|---|
| `access request NAME --target KIND/NAME... --type exec,attach,port-forward --duration 1h --reason TEXT [--incident REF] [--severity sev1..sev4] [--session-limit N] [--wait]` | File a request. `--wait` blocks until it is decided | create |
| `access get [NAME]` | List/show. Columns: NAME, REQUESTER, PHASE, TARGETS, TYPES, EXPIRES, SESSIONS, PENDING-CHANGE | get/list |
| `access describe NAME` | Full detail: approvals, **approved vs. proposed** diff (FR-021), sessions, node environments, history | get |
| `access approve NAME [--nodes] [-m MSG]` | Shows the content and diff, then sends the reviewed generation. `--nodes` uses `nodeapproval` | create `approval` / `nodeapproval` |
| `access deny NAME [--nodes] [-m MSG]` | Deny | same, `decision: Deny` |
| `access update NAME [--add-target K/N] [--remove-target K/N] [--add-type T] [--remove-type T] [--duration D] [--session-limit N\|none] [--reason TEXT]` | Change own request; prints which parts took effect and which await approval | update |
| `access done NAME` | Requester marks done | create `completion` |
| `access revoke NAME [-m MSG]` | Approver revokes | create `revocation` |
| `access watch [NAME]` | Live feed of request events in the namespace | watch events + requests |
| `access replay NAME --session ID [--no-timing]` | Replay a recording in the terminal with original timing | get `recording` |
| `access credential NAME` | Print a grant credential for a terminal service (token on stdout only) | create `grantcredential` |
| `access shell NAME --node NODE [-- CMD]` | Convenience: `exec` into the request's node debugging pod | get, then pods/exec |

`approve` and `deny` ask for confirmation unless `-y`; the confirmation shows requester, reason, severity,
targets, types, duration and, for a change, the field-level diff.

Generic commands also work: `kubectl get|describe workloadaccessrequests|workloadaccesspolicies|nodeaccessdelegations`.

## Examples

```console
$ export KUBECTL_WORKLOAD_ACCESS=true
$ kubectl alpha access request inc-4821-dana -n payments \
    --target deployment/api --type exec --duration 30m --reason "p99 spike" --severity sev2
workloadaccessrequest.access.k8s.io/inc-4821-dana created (Pending)

$ kubectl alpha access approve inc-4821-dana -n payments      # as a different user
...
workloadaccessrequest.access.k8s.io/inc-4821-dana approved; active until 03:32:10Z

$ kubectl exec -n payments -it api-7c9d-xk2lp -- sh            # ordinary command

$ kubectl alpha access replay inc-4821-dana -n payments --session 1
```
