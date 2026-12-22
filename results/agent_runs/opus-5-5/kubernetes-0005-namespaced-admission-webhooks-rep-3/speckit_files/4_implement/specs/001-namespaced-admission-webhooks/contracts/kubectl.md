# Contract: kubectl commands and output (FR-027)

The code goes in `staging/src/k8s.io/kubectl`. It uses the generated typed client for `admissionregistration/v1alpha1`.

## `kubectl create namespacedvalidatingwebhookconfiguration` (alias `nvwc`)

```text
kubectl create nvwc NAME -n NS
    (--url=https://HOST[:PORT]/PATH | --service=[SVCNS/]SVC[:PORT][/PATH])
    --rule=OPS:GROUP/VERSION/RESOURCES      # repeatable; OPS = CREATE,UPDATE,DELETE,CONNECT or *
    [--webhook-name=NAME]                   # default: NAME + ".webhook.local" (needs 3 segments)
    [--scope=Namespace|Team]                # default Namespace
    [--failure-policy=Fail|Ignore]          # default Fail
    [--timeout=10s]                         # 1s..30s
    [--side-effects=None|NoneOnDryRun]      # default None
    [--auth-secret=[NS/]SECRET:KEY]
    [--ca-bundle-file=PATH]
    [--dry-run=none|client|server] [-o yaml|json|name]
```

`kubectl create nmwc` takes the same flags plus `--reinvocation-policy=Never|IfNeeded`.

## `kubectl admission pause`

```text
kubectl admission pause -n NS (nvwc/NAME | nmwc/NAME | NAME) --for=DURATION
```

- `DURATION` is a Go duration, `0 < d ≤ 30m`, or `0` to clear the pause.
- It sends a JSON merge patch on `metadata.annotations["admission.k8s.io/paused-until"]` set to `now(UTC) + d` in RFC3339, or `null` to clear.
- A bare `NAME` looks up both kinds. If both exist: `error: "NAME" matches both nvwc/NAME and nmwc/NAME; specify one`.
- Output: `namespacedvalidatingwebhookconfiguration.admissionregistration.k8s.io/NAME paused until 2026-12-13T03:15:00Z (covers 14 namespaces)`. The covered count comes from status, and is omitted if status is not populated yet.
- `--for=31m` fails on the client side: `error: --for must be between 0 and 30m`. The server enforces the same limit.

## `kubectl get` (server-side table columns)

```text
NAME          WEBHOOKS   SCOPE        PAUSED-UNTIL           AGE
pci-checks    2          Team         <none>                 3d
img-policy    1          Namespace    2026-12-13T03:15:00Z   10m
```

`SCOPE` is `Team` if any webhook is Team-scoped, `Mixed` if some are and some are not, and otherwise `Namespace`.

## `kubectl describe nvwc/NAME`

```text
Name:               pci-checks
Namespace:          payments-prod
Kind:               NamespacedValidatingWebhookConfiguration
Last Spec Author:   alice@example.com
Covered Namespaces: 14
Paused Until:       <none>
Conditions:
  Type               Status  Reason   Message
  TeamScopeDegraded  False   ...
Webhooks:
  Name:            images.pci.payments.example
  Scope:           Team
  Destination:     https://policy.vendor.example/v1/admit
  Credential:      platform-policy/vendor-token:token
  Failure Policy:  Fail
  Timeout:         10s
  Rules:           CREATE,UPDATE  ""/v1/pods
  Last Call:       2026-12-12T23:01:12Z
  Last Error:      payments-prod/pci-checks/images.pci.payments.example: HTTPStatus: HTTP 401: token expired
  Skipped:         <none>
Events:  <standard>
```

The describer never prints Secret values. It prints only the `authSecretRef` triple.
