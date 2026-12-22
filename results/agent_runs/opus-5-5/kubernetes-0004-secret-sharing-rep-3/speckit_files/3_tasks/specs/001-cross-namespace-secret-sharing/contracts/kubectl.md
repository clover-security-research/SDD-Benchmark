# Contract: kubectl surface (FR-043)

Implemented in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go`, `create_secretimport.go`, and describers in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`. Server-side `get` columns come from `pkg/printers/internalversion/printers.go`.

## `kubectl create secretexport`

```text
kubectl create secretexport NAME --secret=SECRET
    [--key=KEY]...                          # repeatable; default all keys
    [--consumer-namespace=NS]...            # repeatable
    [--remote-consumer=CLUSTER/NS]...       # repeatable
    [--distribution=Pull|Push]              # default Pull
    [--target-name=NAME]                    # Push only
    [--push-representation=Secret|ConfigMap]
    [--allow-configmap-delivery]
    [--dry-run=none|client|server] [-o yaml|json|name] [--field-manager=...]
```

Errors (client-side): `--secret is required`; `at least one of --consumer-namespace or --remote-consumer is required`; `--target-name requires --distribution=Push`; `--remote-consumer must be CLUSTER/NAMESPACE`. Selectors are YAML-only in alpha.

## `kubectl create secretimport`

```text
kubectl create secretimport NAME --export=NAMESPACE/NAME
    [--cluster=CLUSTER_ID]
    [--target-name=NAME]                    # default: export name
    [--representation=Secret|ConfigMap]
    [--map=FROM=TO]...                      # repeatable key rename
    [--adopt]
    [--dry-run=...] [-o ...] [--field-manager=...]
```

Server warnings (NotAConsumer / export not yet present) are printed to stderr as `Warning: ...` by the existing warning handler.

## `kubectl describe secretimport`

```text
Name:            payments-signing-key
Namespace:       checkout
Export:          payments/signing-key           (cluster: local | us-east)
Bound Export UID: 1b2c...
Target:          Secret/payments-signing-key (uid 9a8b...)
Representation:  Secret
Key Mappings:    tls.key -> private.pem
Adopt Existing:  false
Last Sync:       2026-12-12T10:00:00Z (35s ago)
Source Version:  184467
Remote:          last HTTP status 200 at ...       # remote only
Conditions:
  Type    Status  Reason  Message
  Synced  True    Synced  copy matches source version 184467
Events:   ...
```

Never prints data of the copy.

## `kubectl describe secretexport`

```text
Name:            signing-key
Namespace:       payments
Source Secret:   payments-signing-key (version 184467)
Shared Keys:     tls.crt, tls.key
Distribution:    Pull
ConfigMap Delivery Allowed: false
Consumers:       namespaces: checkout, refunds
Remote Consumers: us-east: cdn
Conditions:      SourceAvailable True SourceFound
Consumer Status:
  Cluster   Namespace  Type    Name                  Listed  Last Sync              Conflict
  local     checkout   Import  payments-signing-key  true    2026-12-12T10:00:00Z
  local     refunds    Import  signing               true    2026-12-12T10:00:01Z
  local     marketing  Import  signing               false   2026-12-01T08:00:00Z
  us-east   cdn        Import                        true    2026-12-12T10:00:30Z
```

Long consumer lists are truncated to 50 rows with `... and N more (kubectl get secretexport -o yaml)`.
