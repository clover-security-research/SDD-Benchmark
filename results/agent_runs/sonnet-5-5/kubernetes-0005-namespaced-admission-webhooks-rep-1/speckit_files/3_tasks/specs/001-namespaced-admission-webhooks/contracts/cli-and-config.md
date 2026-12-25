# Contract: kubectl and Operator Configuration

## kubectl

```
kubectl create namespacedvalidatingwebhookconfiguration <name> -n <ns> --url=... | --service=<ns>/<name>[:<port>] [flags]
kubectl create nvwc|nmwc ...           # short names
kubectl admission pause -n <ns> <config> --for=<duration>   # duration <= 30m; sets admission.k8s.io/paused-until
kubectl describe nvwc|nmwc <name> -n <ns>   # shows webhooks, scope, covered namespaces, last call, last error, pause state
```

- `pause` rejects `--for` over 30m client-side with the same message the server would give, and still lets the server be authoritative.
- Exit codes follow existing kubectl conventions (non-zero on error, message to stderr).

## kube-apiserver flags (names assumed, see research R9)

| Flag | Default | Effect |
|------|---------|--------|
| `--feature-gates=NamespacedAdmissionWebhooks=true` | false | Serves kinds, activates both plugins. |
| `--namespaced-webhook-team-label-key` | `team` | Namespace label that defines teams. |
| `--namespaced-webhook-excluded-namespaces` | `kube-system,kube-public,kube-node-lease` | Never covered. |
| `--namespaced-webhook-max-configs-per-namespace` | 10 | Soft limit on write. Lowering does not delete. |
| `--namespaced-webhook-service-namespace-allowlist` | empty | Extra namespaces `service` references may name. |

## Default RBAC

- `admin`: create, update, patch, delete on both resources (no `namespacedwebhookteams` grant).
- `view`: get, list, watch on both resources and `/status`.
