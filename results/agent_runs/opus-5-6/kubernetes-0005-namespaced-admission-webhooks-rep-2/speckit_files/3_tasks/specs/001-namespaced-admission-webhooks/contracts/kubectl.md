# Contract: kubectl

## `kubectl admission pause`

```text
kubectl admission pause [nvwc/|nmwc/]NAME --for=DURATION [-n NAMESPACE] [--dry-run=none|client|server] [-o FORMAT]
```

- `--for` is required, greater than 0 and at most `30m`.
- Patches only `admission.k8s.io/paused-until` to now plus the duration, in UTC.
- A bare name found in both kinds is an error listing `nvwc/NAME` and `nmwc/NAME`.
- Pausing again replaces the time.

```text
$ kubectl admission pause -n payments-policy sidecar --for=15m
namespacedmutatingwebhookconfiguration.admissionregistration.k8s.io/sidecar paused until 2026-12-25T03:15:00Z
Platform policies and other webhooks still apply. To resume early:
  kubectl annotate -n payments-policy nmwc/sidecar admission.k8s.io/paused-until-
```

The hint goes to stderr. Exit code is non-zero on any failure, and server refusals are shown unchanged.

## Other commands

- `create -f`, `apply`, `get`, `edit`, `delete`: standard. Table columns: name, webhooks, covered, paused until, age.
- `describe`: webhooks (scope, destination, Secret *reference*, failure policy, timeout), authorized team, covered namespaces, pause (marked expired if past), last call, last error, events. Warns when `scope: Team` is inactive because the label and `authorizedTeam` differ, if the user can read the namespace.
