# Contract: `kubectl access`

Enabled only when `KUBECTL_ACCESS` is `1` or `true`. Otherwise the group is absent.

| Command | Behaviour |
|---|---|
| `kubectl access request --pod P \| --deployment D \| --node N [--verb exec,attach,portforward] [--duration 30m] [--max-sessions 1] --reason R [--incident I] [--severity sev1]` | Creates the request and prints its name. |
| `kubectl access list [-A] [--pending]` | Table: name, requester, targets, verbs, phase, expires. |
| `kubectl access describe NAME` | Spec, status, approver, sessions, pending widening and its diff, events. |
| `kubectl access approve NAME [--message M]` | Uses `approval`. For node targets it uses `nodeapproval` and surfaces the cluster-level hint on 403. |
| `kubectl access deny NAME [--message M]` | Same path. |
| `kubectl access revoke NAME` | `action: revoke`, available to approvers. |
| `kubectl access done NAME` | Requester ends their own request, which is revoked. |
| `kubectl access watch [NAME]` | Tails events for the request or the namespace. |
| `kubectl access replay NAME [--session N]` | Plays a recording with original timing. Needs the recordings-read permission. Default is the latest session. |

`kubectl exec`, `attach` and `port-forward` are unchanged (FR-014).
