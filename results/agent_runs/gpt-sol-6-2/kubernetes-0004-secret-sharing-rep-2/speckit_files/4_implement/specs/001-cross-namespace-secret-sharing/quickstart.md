# Validation quickstart

Run after the implementation lands. Use a disposable cluster with a test administrator, built binaries from this checkout, and synthetic Secret data. Enable the gate on both control-plane components and enable the alpha API group. See the [interface contract](contracts/sharing-api.md) for flags and fields.

Set `--feature-gates=CrossNamespaceSecretSharing=true` on both control-plane binaries and `--runtime-config=sharing.k8s.io/v1alpha1=true` on kube-apiserver. To pause reconciliation while keeping discovery available, set `--controllers=*,-secret-sharing-controller` on kube-controller-manager. Set the same `--secret-sharing-excluded-namespaces` list on both binaries if you override the reserved namespace defaults.

For a peer deployment, set `--secret-sharing-peer-config` on both binaries to a configuration file with a `peers` array. Each entry supplies `id`, `principal`, `namespaces`, `origins`, `caFile`, `certFile`, and `keyFile`. The principal is the peer's client certificate identity as authenticated by kube-apiserver. Origins are exact HTTPS origins, with ports where needed. The CA file verifies the peer's server certificate. The certificate and key files supply this cluster's outbound client credentials. The default `--secret-sharing-peer-refresh` interval is 60 seconds.

After an export or import is gone, a destination owner can set `sharing.k8s.io/release-for` to the retired claimant's UID. An operator with the `release` verb for `sharing.k8s.io/secretsharingclaims` in the destination namespace can then remove the release annotation and protected claim in one update. The update must use the target's current resource version.

From the repository root:

```sh
make test WHAT="./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/controller/sharing/..."
make test-integration WHAT=./test/integration/sharing
```

## Local pull and rotation

```sh
kubectl create namespace payments
kubectl create namespace checkout
kubectl create namespace refunds
kubectl -n payments create secret generic signing --from-literal=key=first --from-literal=private=omit
kubectl apply -f - <<'YAML'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: signing
  namespace: payments
spec:
  sourceName: signing
  keys: [key]
  namespaces: [checkout]
---
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: signing
  namespace: checkout
spec:
  exportRef:
    namespace: payments
    name: signing
  targetName: local-signing
  keyRenames:
    key: signing-key
YAML
kubectl -n checkout wait --for=condition=Synced secretimport/signing --timeout=60s
kubectl -n checkout get secret local-signing -o go-template='{{index .data "signing-key" | base64decode}}{{"\n"}}'
kubectl -n payments patch secret signing --type=merge -p '{"stringData":{"key":"second"}}'
kubectl -n checkout describe secretimport signing
```

The initial result is `first` with a single target key. Poll the same target for `second` and compare its UID before and after rotation. Try the same import in refunds and expect create to fail. Remove checkout from `spec.namespaces`, wait for `IneligibleConsumer`, rotate again, and verify the target keeps its previous version. Restore checkout and verify it catches up. Delete the export and recreate it under the same name. Expect `ExportMissing` and a retained target until the import is recreated with current authorization. Delete the import and check that only the claimed target is removed.

## Automated acceptance scenarios

Run the integration suite above with test fixtures for these cases. Measure delivery from the source write to the destination becoming readable.

| Setup and action | Expected result |
| --- | --- |
| Opted-in matching namespace has an existing target with explicit consent for the export UID. Add a second opted-in namespace and remove the first namespace's opt-in after adoption. | Original target UID survives adoption, second target appears within ten minutes, and the first copy stays at its last delivered version. Excluded and unmatched namespaces receive no push. |
| Enable ConfigMap output and publish UTF-8 data. Rotate to invalid UTF-8 or introduce a rename collision. | Valid text appears under `data`. Invalid projection leaves the previous object intact. Omit owner authorization and verify denial. |
| Run two integration API servers with configured TLS identities and one delegated destination namespace. Rotate the source, then fail transport or change current policy. Exercise allowlisted redirects and the hop limit. | Authorized target reflects rotation within 120 seconds with the default interval. Receipt updates source status. Failures preserve the copy and report a sanitized reason. |
| Bind only the built-in view role for a test reader. Describe an import before and after a failed refresh and check audit and telemetry. | Metadata stays readable with no Secret permissions. No shared values or credentials appear in status, events, logs, metrics or audit bodies. Copy-write audit metadata identifies the controller. |
| Race two claimants, replace a target before cleanup, and disable the controller and gate in separate runs. | One claimant wins. Replacement survives cleanup. Disabling preserves copies and stops delivery. |

For fleet validation, record rotation latency, adoption UID continuity, and durations of failed syncs against SC-001 through SC-005 in the specification. Track the incumbent retirement and migration-documentation milestones from SC-002 and SC-006 with the release and pilot owners.
