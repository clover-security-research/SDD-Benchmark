# Contract: kubectl

## `kubectl admission pause`

```text
kubectl admission pause [TYPE/]NAME [-n NAMESPACE] [--for=DURATION]
```

| Element | Rule |
|---|---|
| `NAME` | Name of a config in the namespace. If it exists as exactly one kind, that one is used. If it exists as both, the command fails: `"pci" is both a NamespacedValidatingWebhookConfiguration and a NamespacedMutatingWebhookConfiguration; use nvwc/pci or nmwc/pci`. |
| `TYPE/` | `nvwc`, `nmwc`, or the full resource names. |
| `--for` | Go duration, default `15m`, greater than 0 and at most `30m`. Out of range fails client-side: `--for must be between 1s and 30m, got 45m`. |
| Effect | Merge-patches `metadata.annotations["admission.k8s.io/paused-until"]` to now + duration (RFC 3339, UTC). Needs `patch` on the config, nothing else. |
| Output | `namespacedvalidatingwebhookconfiguration.admissionregistration.k8s.io/pci paused until 2026-12-25T03:15:00Z` |
| Exit status | 0 on success; 1 with the server's message otherwise (for example forbidden for `edit`, or rejected time when the client clock is far off). |

Supports the usual `--dry-run`, `-o`, `--context`, `--as` flags through the standard kubectl helpers. Running it again extends or shortens the pause; removing the annotation (`kubectl annotate ... admission.k8s.io/paused-until-`) ends it.

## `kubectl get`

Server-side table columns:

| Kind | Columns |
|---|---|
| `nvwc`, `nmwc` | `NAME`, `WEBHOOKS` (count), `COVERED` (`status.coveredNamespaces`), `PAUSED-UNTIL` (blank if not paused), `AGE`; wide adds `LAST-ERROR` (time) |
| `wcg` | `NAME`, `SECRET`, `HOSTS`, `AGE` |
| `nwcov` | `NAME`, `CONFIGURATIONS` (count), `TEAM` |

## `kubectl describe`

For both config kinds: metadata; `Paused Until:` with remaining time, or `Paused: no` (an expired or invalid annotation is shown as `no (ignored: <reason>)`); per webhook: name, scope, destination, whether a credential reference is set (reference only), failure policy, timeout, rules, match conditions; `Status:` covered namespaces, last call, last error (time, webhook, message), conditions; recent events.

For `NamespacedWebhookCoverage`: the team value and a table of covering configs in dispatch order with type, namespace/name, webhooks, scope and pause.

## Creating

No dedicated generator. `kubectl create -f` and `kubectl apply -f` work through discovery once the API is served; `kubectl explain nvwc` works from the published OpenAPI.
