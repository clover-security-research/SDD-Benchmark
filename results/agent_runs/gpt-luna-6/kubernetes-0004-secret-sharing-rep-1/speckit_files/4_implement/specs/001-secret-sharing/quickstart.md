# Quickstart: Validate Secret Sharing

This guide validates the alpha API after the API server and controller-manager changes are built and installed.

## Prerequisites

- A test cluster running kube-apiserver and kube-controller-manager with `--feature-gates=SecretSharing=true` set on both components. The API is unavailable while the gate is off; existing targets are left in place.
- An account allowed to create Secrets and SecretExports in `platform`, and an account allowed to create SecretImports and read target Secrets/ConfigMaps in `team-a`.
- A test Secret in `platform` containing only disposable values. Do not use production credentials for this validation.
- `kubectl` with access to the test cluster.

The operator must separately configure any peer endpoint, TLS roots, and client identity before remote validation. In the kube-controller-manager component config, set `secretSharing.peers` entries with `name`, an HTTPS `apiEndpoint`, optional `caFile`, and optional `clientCertificateFile`/`clientKeyFile` as a pair. The peer certificate must authenticate as `system:secret-sharing-peer:<name>` at the exporting API server. The `secretSharing.excludedNamespaces` label selector is applied to all push delivery and overrides export rules. Push also requires `sharing.k8s.io/accept-push=true` on each receiving namespace.

## Local pull, key selection, and rotation

Apply a SecretExport and SecretImport using the examples in [contracts/sharing.k8s.io-v1alpha1.yaml](contracts/sharing.k8s.io-v1alpha1.yaml), changing source key names and namespaces to match the test cluster:

```sh
kubectl apply -f export.yaml
kubectl apply -f import.yaml
kubectl get secretimport registry-auth -n team-a -o yaml
kubectl get secret registry-credentials -n team-a -o yaml
```

Expected result: the import is admitted, its status becomes `Synchronized`, the target contains only the exported/mapped key, and status contains no value. Change the source Secret and confirm the target reflects the rotation within 60 seconds. Repeat with a namespace not in the explicit list or matching selector; admission must reject the import with an actionable authorization reason.

`distribution.mode` is required and immutable after creation. Local imports are UID-bound when admitted; a source export deletion or same-name replacement reports `SourceMissing` and does not rebind an existing import. Imports keep their original authorization after export consumer rules change. Delete an import to remove its same-namespace target.

For a one-time bootstrap import, label the consumer Namespace with `sharing.k8s.io/bootstrap-export-namespace=platform`. The namespace must have been created within the previous 15 minutes. The label permits import creation only and does not turn the namespace into a continuing export consumer.

## ConfigMap representation and target lifecycle

Create an import with `target.representation: ConfigMap` and a one-to-one key rename. Verify the target is a ConfigMap with the renamed value. For a UTF-8 source value it appears in `data`; for opaque bytes it appears in `binaryData`.

Create a same-kind ConfigMap under the desired target name before applying the import. Verify its contents are updated in place and the object UID remains unchanged. Repeat with a Secret under a requested ConfigMap name; the import must report a conflict and leave the Secret unchanged. Delete the import and verify its owned target is eventually removed. Delete an export and verify an existing pull target remains while the import reports the missing source UID.

## Push opt-in and exclusions

Create a Push export with an explicit namespace list or selector. In one matching namespace, set `sharing.k8s.io/accept-push=true`; verify that the target appears without a SecretImport. Remove the opt-in label or make the namespace match the operator exclusion selector; verify the controller removes only the target marked as owned by that export UID. Confirm a broad empty selector does not bypass exclusions.

Push adopts an existing same-kind target in place and preserves its UID. A wrong-kind object or a target controlled by another object is reported as a conflict and is left intact.

## Remote pull

Configure a named peer in kube-controller-manager using `secretSharing.peers[].apiEndpoint`, optional `caFile`, and the client certificate/key pair. Confirm the export owner allows that peer and the intended remote namespace. Create an import naming the configured peer and the export UID returned by the peer's export metadata. The content endpoint returns only selected data and does not copy source labels or annotations. Verify synchronization, then rotate the source and confirm the target updates within two minutes. Test an unlisted namespace, unavailable peer, stale export UID, invalid TLS chain, and redirect behavior; each must fail with a useful value-free status reason. Verify redirects beyond three are not followed.

## Operational and feature-gate checks

- Inspect Import and Export status with a view-only identity that has no Secret/ConfigMap read access. It must see health, timestamps, and reasons without shared values.
- Inspect controller metrics for outcome and latency aggregates; confirm labels do not include namespace names, resource names, or values.
- With API audit enabled, inspect a target write event and verify its user is the kube-controller-manager system identity.
- Disable `SecretSharing` in the control plane. Reconciliation must stop and existing targets must remain. Re-enable it and verify reconciliation resumes.

## Focused repository validation

After implementation, run the focused Go packages and integration suite:

```sh
make test WHAT=./pkg/apis/sharing/...
make test WHAT=./pkg/registry/sharing/...
make test WHAT=./plugin/pkg/admission/secretsharing/...
make test WHAT=./pkg/controller/secretsharing/...
make test-integration WHAT=./test/integration/secretsharing
```

Use generated API/client verification through the repository's `make update` workflow; do not hand-edit generated files.
