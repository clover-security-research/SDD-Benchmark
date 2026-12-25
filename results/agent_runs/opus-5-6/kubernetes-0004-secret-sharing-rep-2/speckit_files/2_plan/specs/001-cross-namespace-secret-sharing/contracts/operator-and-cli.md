# Contract: operator settings, `kubectl` and observability

## Flags

| Flag | Components | Default |
|---|---|---|
| `--secret-sharing-excluded-namespaces` | kube-apiserver, KCM | `kube-system,kube-public,kube-node-lease` |
| `--secret-sharing-push-namespaces` | kube-apiserver, KCM | empty |
| `--secret-sharing-trusted-namespace-labels` | kube-apiserver, KCM | `kubernetes.io/metadata.name` |
| `--secret-sharing-remote-refresh-period` | KCM | `60s` (minimum `10s`) |
| `--concurrent-secret-sharing-syncs` | KCM | `50` (1 to 200) |

Set shared flags identically on both components. If they differ, deliveries follow KCM's values. Refresh periods above 60s forfeit the 2-minute remote target. Flags are accepted and ignored when the gate is off, so a rollback does not prevent startup.

A trusted label is only trustworthy if consuming teams cannot set it. Operators must enforce that, for example with a ValidatingAdmissionPolicy.

## Connecting a peer

To let `us-east` import from `eu-central`:

1. **Both**: confirm that `--service-account-issuer` is unique and that `eu-central` can fetch `us-east`'s issuer keys.
2. **eu-central**: add a JWT authenticator for the `us-east` issuer with the single audience `sharing.k8s.io/peer/eu-central` and a prefixed username, for example `"us-east:" + claims.sub`.
3. **eu-central**: bind `system:secret-sharing-peer` to `us-east:system:serviceaccount:kube-system:secret-sharing-controller`, and create `SecretSharingPeer/us-east` with `inbound.issuer`.
4. **us-east**: create `SecretSharingPeer/eu-central` with `outbound`.

To disconnect, delete the peer object, the binding and the authenticator entry. Deleting the peer object alone stops deliveries. Existing copies remain.

## `kubectl`

```text
kubectl create secretexport NAME --secret=NAME [--key=K]... [--config-map-key=K]...
    [--to-namespace=NS]... [--to-namespace-selector=SEL] [--to-all-namespaces]
    [--to-remote=CLUSTER:NS]... [--push [--push-name=N] [--push-kind=Secret|ConfigMap] [--adopt]]
kubectl create secretimport NAME --from=NS/EXPORT [--from-cluster=ID] [--target-name=N]
    [--target-kind=Secret|ConfigMap] [--map=FROM=TO]... [--adopt]
kubectl describe secretexport|secretimport NAME
```

- Both create commands support `--dry-run` and `-o`. `--target-name` defaults to NAME.
- An empty selector is an error that points to `--to-all-namespaces`.
- `--to-all-namespaces` cannot be combined with `--to-namespace` or a selector.
- An export with no consumer flag is created with a warning.
- `describe` prints key names, never values, and says when the consumer list is truncated.

## Metrics (ALPHA)

| Metric | Type | Labels |
|---|---|---|
| `secret_sharing_controller_syncs_total` | counter | `mode`, `reason` |
| `secret_sharing_controller_sync_duration_seconds` | histogram | `mode` |
| `secret_sharing_controller_delivery_latency_seconds` | histogram | `mode` |
| `secret_sharing_controller_remote_fetches_total` | counter | `peer`, `result` |
| `secret_sharing_controller_export_consumers` | gauge | `namespace`, `listed` |

Delivery latency runs from observing a source or export change to writing the copy. `peer` contains only connected peers; unknown IDs are never used as label values.

## Events

On the import, or the export for push: `Synced` (when data changes), `Adopted`, `Released`, and a warning using each failure reason on transition. Events contain names and reasons only.
