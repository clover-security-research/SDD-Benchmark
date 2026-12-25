# Contract: runtime behaviour, configuration, observability

## Feature gate and operator configuration

- Gate: `NamespacedAdmissionWebhooks` (alpha, default `false`). API group version also needs `--runtime-config=admissionregistration.k8s.io/v1alpha1=true`.
- Plugin configuration (file given by `--admission-control-config-file`, entry for both `ValidatingAdmissionWebhook` and `MutatingAdmissionWebhook`):

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: WebhookAdmissionConfiguration
namespacedWebhooks:
  teamLabelKey: team                       # default
  excludedNamespaces: [kube-system, kube-public, kube-node-lease]   # default
  maxConfigsPerNamespace: 10               # default
  allowedDestinations: []                  # empty = any public destination; else host or *.suffix patterns
```

## Hook selection (per request)

1. Gate off, or request is for a config kind or cluster-level admission kind: no namespaced hooks.
2. Namespace excluded: none.
3. Collect configs from `byNamespace[ns]` and `byTeam[teamValue(ns)]`. Drop paused configs. Sort by (config name, namespace, webhook name).
4. Existing rule/object/matchConditions matching applies per webhook. A namespace selector is never evaluated.
5. Mutating: `cluster hooks ++ namespaced hooks` in one list. Validating: same.

## Call contract (FR-012..FR-017)

- Body: standard `admission.k8s.io/v1` `AdmissionReview`, unchanged.
- Header: `Authorization: Bearer <value>` only when `bearerTokenSecretRef` is set.
- Redirects: ≤3, `https` and same host only. Otherwise not followed, and the call fails as non-2xx.
- Dial refusal: loopback, link-local, metadata addresses always. Plus `allowedDestinations` when set.
- Credential: cross-namespace only if the grant on the Secret matches (namespace or team) AND destination. Checked at write and at call.

## Error text (FR-022)

| Case | Text |
|---|---|
| Rejection | `admission webhook "<ns>/<config>/<webhook>" denied the request: <webhook message>` |
| Non-2xx | `failed calling webhook "<ns>/<config>/<webhook>": HTTP <code>: <first 1 KiB of body>` |
| Malformed response / dial / TLS | `failed calling webhook "<ns>/<config>/<webhook>": <error text>` |
| Missing Secret or key | `failed calling webhook "<ns>/<config>/<webhook>": credential secret <ns>/<name> key "<key>" not found` |
| Grant refused at call | `...: credential secret <ns>/<name> is not shared with <ns> for <destination>; ask <secret ns> owners to grant it` |
| Protected label mutation | `admission webhook "<ns>/<config>/<webhook>" may not change label "<key>" on a Namespace` |

All text passes through the redactor. Failures follow `failurePolicy`.

## Observability

- Audit annotation: key `namespaced-webhook.admission.k8s.io/<ns>.<config>.<webhook>`, value `allowed=<bool>;mutated=<bool>`. Name part over 63 chars is truncated plus 8-char hash. Audit user is unchanged.
- Metrics (ALPHA):
  - `apiserver_admission_namespaced_webhook_admission_duration_seconds` (histogram: namespace, config, webhook, type, rejected)
  - `apiserver_admission_namespaced_webhook_rejection_count` (counter: namespace, config, reason)
  - `apiserver_admission_namespaced_webhook_paused` (gauge 0/1: namespace, config)
- Events on the config: `WebhookCallFailed`, `WebhookTimeout` (after 3 consecutive failures, then rate-limited).
- Status: see data-model.md.

## kubectl contract (FR-024)

```
kubectl admission pause -n <ns> <config> --for=<duration>   # kind inferred: tries nvwc then nmwc; --kind overrides; duration >30m refused
kubectl admission pause -n <ns> <config> --resume           # removes the annotation
kubectl create nvwc|nmwc <name> -n <ns> --url=<https url> | --service=<ns>/<name>[:port][/path] \
    [--rule=<group>/<version>/<resource>:<ops>] [--scope=Namespace|Team] [--failure-policy=Fail|Ignore] \
    [--token-secret=<name>:<key>[@<ns>]]
kubectl describe nvwc|nmwc <name> -n <ns>   # shows webhooks, scope, coverage count, paused-until, last call/error
```
