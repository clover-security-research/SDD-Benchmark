# Contract: `kubectl`

## Create, apply, edit, delete

`kubectl create -f`, `apply`, `edit` and `delete` work for all three kinds. There is no `kubectl create <kind>` generator, as for the cluster-level kinds.

## `kubectl admission pause`

```text
kubectl admission pause ([nvwc|nmwc]/)NAME --for=DURATION [-n NAMESPACE] [--dry-run=none|client|server] [-o FORMAT]
```

Sets `admission.k8s.io/paused-until` to the current time plus the duration.

| Input | Result |
|---|---|
| Name found in one kind | Patched. `namespacedvalidatingwebhookconfiguration.admissionregistration.k8s.io/pod-rules paused until 2027-01-10T03:29:00Z` |
| Name found in both kinds | Error, nothing changed: `"pod-rules" matches both a validating and a mutating configuration; use nvwc/pod-rules or nmwc/pod-rules` |
| Name found in neither | Not found error naming the namespace |
| `--for` missing, zero, negative or over 30 m | Error before any request: `--for must be greater than 0 and at most 30m` |

Full resource names are accepted as well as short names. Pausing again replaces the time. To end a pause early:

```text
kubectl annotate nvwc/pod-rules admission.k8s.io/paused-until-
```

## `kubectl get`

| Kind | Columns |
|---|---|
| `nvwc`, `nmwc` | `NAME`, `WEBHOOKS`, `EFFECTIVE`, `COVERED`, `PAUSED-UNTIL`, `AGE` |
| `admissionwebhookteams` | `NAME`, `TEAM`, `HOMES`, `AGE` |

`PAUSED-UNTIL` is `<none>` when unset or past.

## `kubectl describe`

```text
Name:                pod-rules
Namespace:           payments-prod
Effective:           True
Covered Namespaces:  1
Paused:              until Sun, 10 Jan 2027 03:29:00 +0000 (12m remaining)
Last Call:           Sun, 10 Jan 2027 03:13:41 +0000
Last Failure:        HTTPStatus (401) from pods.policy.payments.example at Sun, 10 Jan 2027 03:14:02 +0000
Webhooks:
  pods.policy.payments.example
    Scope:           Namespace
    Destination:     service payments-prod/policy:443/validate
    Credential:      Secret payments-prod/policy-token, key token
    Failure Policy:  Fail
    Timeout:         10s
    Rules:           CREATE,UPDATE pods (v1)
Events:              <none>
```

When not effective, the condition's reason and message follow `Effective: False`. The command shows the Secret reference and never reads the Secret.
