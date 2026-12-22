# Contract: kubectl commands

Code: `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhook.go`,
`staging/src/k8s.io/kubectl/pkg/cmd/admission/{admission.go,pause.go}`,
`staging/src/k8s.io/kubectl/pkg/describe/describe.go`, `pkg/printers/internalversion/printers.go`.

## `kubectl create nvwc|nmwc`

```
kubectl create namespacedvalidatingwebhookconfiguration NAME   (alias: nvwc)
kubectl create namespacedmutatingwebhookconfiguration   NAME   (alias: nmwc)
    --webhook-name=STRING        required; DNS subdomain with >=3 segments
    (--url=https://... | --service=NAMESPACE/NAME[:PORT][/PATH])   exactly one
    --ca-bundle-file=PATH        optional
    --rule=OPS:RESOURCES         repeatable, e.g. CREATE,UPDATE:pods,deployments.apps  (API versions default to *)
    --object-selector=SELECTOR   optional label selector
    --scope=Namespace|Team       default Namespace
    --failure-policy=Fail|Ignore default Fail
    --timeout=DURATION           default 10s, 1s..30s
    --side-effects=None|NoneOnDryRun  default None
    --auth-secret=[NAMESPACE/]NAME:KEY  optional
    --reinvocation-policy=Never|IfNeeded   nmwc only
    -n NAMESPACE, --dry-run, -o, --save-config, --field-manager (standard create flags)
```

Creates one config holding one webhook with `admissionReviewVersions: [v1]`. Additional webhooks are
added by editing/applying YAML. Flag-level validation errors exit 1 before any request.

## `kubectl admission pause`

```
kubectl admission pause -n NAMESPACE CONFIG --for=DURATION [--type=validating|mutating]
```

- `--for`: Go duration, `0 < d <= 30m`; client rejects otherwise with
  `error: --for must be greater than 0 and at most 30m (got "<d>")`.
- Looks up `CONFIG` in both kinds; if both exist and `--type` is omitted →
  `error: both a namespacedvalidatingwebhookconfiguration and a namespacedmutatingwebhookconfiguration named "<c>" exist in "<ns>"; pass --type`.
  If neither exists → `error: no namespaced webhook configuration named "<c>" in namespace "<ns>"`.
- Sends a JSON merge patch setting `metadata.annotations["admission.k8s.io/paused-until"]` to
  `now+d` (UTC, RFC 3339, second precision).
- Output: `namespacedvalidatingwebhookconfiguration.admissionregistration.k8s.io/<c> paused until <time>`.
- Help text documents clearing: `kubectl annotate -n NS nvwc CONFIG admission.k8s.io/paused-until-`.

## `kubectl get` columns

```
NAME   WEBHOOKS   SCOPE            PAUSED-UNTIL           COVERED   AGE
```
`SCOPE` = `Namespace`, `Team(<recordedTeam>)`, or `Mixed(<recordedTeam>)`; `PAUSED-UNTIL` = annotation
value if in the future, else `<none>`; `COVERED` = `status.coveredNamespaces`.

## `kubectl describe`

Shows: name, namespace, labels/annotations, paused-until (with "expired" marker), recorded team,
covered namespaces, `Ready` condition (reason + message), last call time, last error (webhook, class,
HTTP status, time), then each webhook: endpoint (URL or service), auth Secret reference
(`<ns>/<name>:<key>` — never the value), scope, rules, objectSelector, matchConditions, failurePolicy,
timeout, sideEffects, reinvocationPolicy. Followed by events.
