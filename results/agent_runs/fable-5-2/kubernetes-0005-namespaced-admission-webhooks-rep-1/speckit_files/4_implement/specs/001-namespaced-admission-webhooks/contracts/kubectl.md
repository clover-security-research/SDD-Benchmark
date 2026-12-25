# Contract: kubectl

## `kubectl create namespacedvalidatingwebhookconfiguration NAME` (alias `nvwc`)
## `kubectl create namespacedmutatingwebhookconfiguration NAME` (alias `nmwc`)

Creates a config with one webhook. Standard create flags apply (`-n`, `--dry-run`, `-o`, `--save-config`, `--field-manager`, `--validate`).

| Flag | Required | Default | Meaning |
|---|---|---|---|
| `--webhook-name` | yes | — | `webhooks[0].name` |
| `--url` | one of | — | `clientConfig.url` |
| `--service` | one of | — | `[NAMESPACE/]NAME[:PORT][/PATH]` |
| `--ca-bundle-file` | no | — | PEM file for `clientConfig.caBundle` |
| `--auth-secret` | no | — | `[NAMESPACE/]NAME:KEY` |
| `--rule` | yes, repeatable | — | `OPERATIONS:GROUP/VERSION/RESOURCE`, e.g. `CREATE,UPDATE:/v1/pods`, `*:apps/v1/deployments` |
| `--scope` | no | `Namespace` | `Namespace` or `Team` |
| `--failure-policy` | no | `Fail` | `Fail` or `Ignore` |
| `--timeout` | no | `10s` | 1s–30s |
| `--side-effects` | no | `None` | `None` or `NoneOnDryRun` |
| `--admission-review-versions` | no | `v1` | Comma-separated |
| `--reinvocation-policy` | no (`nmwc` only) | `Never` | `Never` or `IfNeeded` |

Errors are reported before any request is sent for: missing `--webhook-name` or `--rule`, both or neither of `--url`/`--service`, malformed `--rule`/`--service`/`--auth-secret`, `--timeout` out of range.

Output: `namespacedvalidatingwebhookconfiguration.admissionregistration.k8s.io/NAME created`.

## `kubectl admission pause [TYPE/]NAME --for=DURATION`

Sets `admission.k8s.io/paused-until` to now + `DURATION` with a merge patch.

| Argument / flag | Meaning |
|---|---|
| `NAME` | Looked up as both kinds in the namespace; if both exist the command fails and asks for `nvwc/NAME` or `nmwc/NAME` |
| `--for` | Required. Greater than 0 and at most 30m |
| `-n`, `--dry-run`, `-o` | Standard |

- `--for` over 30 minutes fails client-side with the server's message: `must be no more than 30m0s from now`.
- Output: `namespacedvalidatingwebhookconfiguration.admissionregistration.k8s.io/NAME paused until 2026-12-25T03:15:00Z`.
- Requires `patch` on the resource; a user with only `edit` gets the server's `Forbidden`.

## `kubectl get nvwc|nmwc`

```text
NAME        WEBHOOKS   COVERED   PAUSED-UNTIL           AGE
pci-rules   1          12        2026-12-25T03:15:00Z   3d
```

`PAUSED-UNTIL` is `<none>` when not paused.

## `kubectl describe nvwc|nmwc NAME`

Shows name, namespace, labels, annotations, then:

```text
Paused:              until 2026-12-25T03:15:00Z (11m left)   | No
Covered Namespaces:  12
Last Call:           2026-12-25T02:58:00Z
Last Error:          payments-home/pci-rules/images.payments.example: failed calling webhook: HTTP 401 Unauthorized: "token expired"
Conditions:
  Type                Status  Reason    Message
  CoverageHonored     True    TeamHome
  CredentialsHonored  True    Resolved
Webhooks:
  images.payments.example
    Scope:           Team
    Endpoint:        https://policy.vendor.example/v1/admit
    Auth Secret:     platform-policy/vendor-token (key token)
    Failure Policy:  Fail
    Timeout:         10s
    Rules:           CREATE,UPDATE /v1 pods
Events:              <events for the object>
```

Secret values are never shown.
