# Contract: kubectl

## `kubectl create namespacedvalidatingwebhookconfiguration NAME` (alias `nvwc`)
## `kubectl create namespacedmutatingwebhookconfiguration NAME` (alias `nmwc`)

Creates a config with one webhook. Configs with several webhooks are written as manifests.

| Flag | Required | Default | Meaning |
|---|---|---|---|
| `--webhook-name` | yes | | `webhooks[0].name` |
| `--url` | one of | | `clientConfig.url` |
| `--service` | one of | | `[NAMESPACE/]NAME[:PORT]` |
| `--service-path` | no | | `clientConfig.service.path` |
| `--ca-bundle-file` | no | | PEM file read into `caBundle` |
| `--auth-secret` | no | | `[NAMESPACE/]NAME:KEY` |
| `--rule` | yes, repeatable | | `OPERATIONS:GROUP/VERSION:RESOURCES`, comma-separated lists, e.g. `CREATE,UPDATE:/v1:pods` or `*:apps/v1:deployments,statefulsets` |
| `--scope` | no | `Namespace` | `Namespace` or `Team` |
| `--failure-policy` | no | `Fail` | `Fail` or `Ignore` |
| `--timeout` | no | `10s` | 1s–30s |
| `--side-effects` | no | `None` | `None` or `NoneOnDryRun` |
| `--reinvocation-policy` | no (`nmwc` only) | `Never` | `Never` or `IfNeeded` |

Standard create flags apply (`-n`, `--dry-run`, `-o`, `--save-config`, `--field-manager`, `--validate`).

Exit status is non-zero with the server's message on any rejection listed in [api-types.md](./api-types.md).

## `kubectl get nvwc|nmwc`

| Column | Source |
|---|---|
| `NAME` | `metadata.name` |
| `WEBHOOKS` | `len(webhooks)` |
| `COVERED` | `status.coveredNamespaces` |
| `PAUSED-UNTIL` | pause annotation if in the future, else `<none>` |
| `LAST-CALL` | `status.lastCallTime` as age |
| `AGE` | creation time |

## `kubectl describe nvwc|nmwc NAME`

Shows metadata, then per webhook: name, scope, destination (URL or `namespace/name:port/path`), credential reference (names only), rules, failure policy, timeout, side effects, reinvocation policy. Then:

```text
Paused:              Until 2026-12-26T03:15:00Z (12m remaining)   | No
Status:
  Covered Namespaces:  3
  Last Call:           2026-12-26T02:58:11Z (2m ago)
  Last Error:          payments-prod/payments-defaults/sidecar…: failed calling webhook: HTTP 401: …
  Last Writer:         system:serviceaccount:payments-ci:gitops
Events:                …
```

## `kubectl admission pause [TYPE/]NAME --for=DURATION`

Sets `admission.k8s.io/paused-until` on one config to now + `DURATION`.

| Argument / flag | Meaning |
|---|---|
| `NAME` | Config name. If both kinds have a config with that name in the namespace, the command fails and asks for `nvwc/NAME` or `nmwc/NAME`. |
| `--for` | Required. Go duration, greater than 0 and at most `30m`; larger values are rejected client-side before any request. |
| `-n`, `--namespace` | Namespace of the config. |
| `--dry-run`, `-o` | As usual. |

Output: `namespacedvalidatingwebhookconfiguration.admissionregistration.k8s.io/NAME paused until <RFC 3339 time>`.

The timestamp is computed from the client clock. The server enforces the 30-minute limit against its own clock; its rejection message includes the server time.

Running the command again extends or shortens the pause. `--for` cannot be zero; to resume early, remove the annotation (`kubectl annotate nvwc NAME admission.k8s.io/paused-until-`).

Requires `patch` on the config, i.e. `admin` in the namespace.
