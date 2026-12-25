# Contract: kubectl

Source: `staging/src/k8s.io/kubectl/pkg/cmd/create`, `staging/src/k8s.io/kubectl/pkg/describe`, table columns in `pkg/printers/internalversion`.

## `kubectl create secretexport NAME`

| Flag | Meaning |
|---|---|
| `--secret=NAME` | Source Secret in the current namespace. Default: `NAME`. |
| `--key=K` (repeatable) | Share only these keys. |
| `--to-namespace=NS` (repeatable) | Explicit consumer namespace. |
| `--to-namespace-selector=EXPR` | Label selector over Namespaces. `--to-all-namespaces` writes the empty selector. |
| `--to-remote=CLUSTER_ID/NS` (repeatable) | Remote consumer. |
| `--distribution=Pull\|Push` | Default `Pull`. |
| `--push-target-name=NAME`, `--push-representation=Secret\|ConfigMap` | Only with `--distribution=Push`. |
| `--allow-configmap` | Permit ConfigMap materialization. |

## `kubectl create secretimport NAME`

| Flag | Meaning |
|---|---|
| `--export=NAMESPACE/NAME` | Required. |
| `--from-cluster=CLUSTER_ID` | Remote import. There is no URL or CA flag. |
| `--target-name=NAME` | Default: `NAME`. |
| `--representation=Secret\|ConfigMap` | Default `Secret`. Not `--as`, which is the global impersonation flag. |
| `--map-key=FROM=TO` (repeatable) | Rename keys; only mapped keys are copied. |

Both commands support the standard `--dry-run`, `-o`, `--save-config`, `--field-manager` and `--validate` flags and build the object client-side like the other `create` subcommands.

## `kubectl get`

| Kind | Columns |
|---|---|
| `secretexports` | NAME, SECRET, DISTRIBUTION, CONSUMERS (listed/total), READY, AGE |
| `secretimports` | NAME, EXPORT, CLUSTER (wide), TARGET, KIND, SYNCED, REASON, LAST-SYNC, AGE |
| `secretsharingpeers` | NAME, ENDPOINTS (count), AGE |

## `kubectl describe secretimport`

```text
Name:            payments-signing-key
Namespace:       checkout
Export:          payments/payments-signing-key
Source Cluster:  <local>
Target:          Secret/payments-signing-key (created)
Synced:          False
  Reason:        NotAConsumer
  Message:       namespace "checkout" is not listed as a consumer of secretexport "payments/payments-signing-key"; the existing copy is kept and no longer updated
Last Sync:       2026-12-25T10:02:11Z
Source Version:  184467
Events:          ...
```

## `kubectl describe secretexport`

```text
Name:              payments-signing-key
Namespace:         payments
Secret:            payments-signing-key
Keys:              <all>
Distribution:      Pull
Allow ConfigMap:   false
Consumers:
  Namespaces:      checkout, refunds
  Selector:        <none>
Remote Consumers:
  cluster-b:       n1
Ready:             True (SourceAvailable)
Current Consumers:
  NAMESPACE  MODE    LISTED  LAST SYNC             REASON
  checkout   Import  true    2026-12-25T10:02:11Z
  refunds    Import  false   2026-12-24T18:40:03Z
Events:            ...
```

When a selector is set, an extra line is printed: `Warning: selector consumers include any namespace whose labels match; anyone who can label a Namespace can add a consumer.`

Neither describer fetches or prints the source Secret or the copy.
