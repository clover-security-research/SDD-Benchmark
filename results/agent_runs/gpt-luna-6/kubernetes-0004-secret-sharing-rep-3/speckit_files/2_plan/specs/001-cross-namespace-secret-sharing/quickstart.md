# Quickstart: Validate Cross-Namespace Secret Sharing

This guide covers the planned alpha validation flow. It becomes runnable after the separate implementation step adds the API and controller packages described in [plan.md](plan.md). The resource fields and remote content endpoint are defined in [contracts/api-contract.md](contracts/api-contract.md); status and ownership are described in [data-model.md](data-model.md).

## Prerequisites

- A development Kubernetes control plane built from this checkout, with kube-apiserver and kube-controller-manager configured with `--feature-gates=SecretSharing=true`.
- `kubectl` built against or able to discover the feature API.
- Permission to create a source Secret and SecretExport in `platform`, and a SecretImport and target Secret in `payments`.
- For remote scenarios, two development clusters with operator-configured peer endpoint, TLS trust, and peer credential; the importing namespace must be authorized by the source export.

## Local pull: allowed, filtered, and denied

1. Create a source Secret with sample-only values:

   ```sh
   kubectl -n platform create secret generic app-credential \
     --from-literal=username=demo --from-literal=password=sample
   ```

2. Apply a `SecretExport` named `app-credential` in `platform` whose source Secret is `app-credential`, whose key allowlist is only `username`, and whose consumer list includes `payments`.

3. Apply a `SecretImport` in `payments` that references `platform/app-credential`'s export, requests a local Secret named `runtime-credential`, and maps `username` to `user`.

4. Inspect the import and target:

   ```sh
   kubectl -n payments get secretimports runtime-credential
   kubectl -n payments get secret runtime-credential -o jsonpath='{.data}'
   ```

   Expected: Import is Ready; its status has a last sync time and source revision; target contains `user` and does not contain `password`.

5. Create an import in an unlisted namespace. Expected: the API request is rejected with `Forbidden`, and no target is created. Repeat with a namespace carrying the matching bootstrap annotation while it is younger than 15 minutes; expected: admitted only for the annotated source namespace. After that window, a new otherwise-unlisted import is rejected.

## Source rotation, object adoption, and cleanup

1. Change `username` in the source Secret. Expected: the target updates within the local 60-second p99 target, without changing its name or UID.
2. Before importing into another namespace, create the requested target object with harmless sample data and metadata. Expected: synchronization updates it in place; it is never absent during adoption.
3. Remove an existing consumer from the export policy. Expected: its existing import continues synchronizing, and the owner view reports that the namespace is no longer listed.
4. Delete an import. Expected: only its target carrying that import's ownership UID is removed. A same-named unrelated object without that marker remains.
5. Delete the export or source Secret. Expected: target data remains, the import becomes non-ready with a missing-source reason, and no status or event contains the sample values.

## Push distribution

1. Configure an export with `distribution.mode: Push`, a stable target name/kind, and a namespace selector.
2. Label a test namespace to match and set `secretsharing.k8s.io/accept-push: "true"`. Expected: selected data appears under the configured local name in one distribution cycle.
3. Create another matching opted-in namespace while the export already exists. Expected: it receives the current data without recreating the export.
4. Remove the opt-in or exclude the namespace through operator policy. Expected: the controller stops refreshing the target; it does not create another target in excluded namespaces. Existing material is retained and the owner view reflects current eligibility.
5. Repeat with an existing local target and confirm its UID and name remain stable across adoption.

## Remote pull

1. Configure a named peer in kube-controller-manager with its HTTPS API endpoint, trusted CA, and a controller-namespace Secret reference containing its peer credential. Configure reciprocal trust and namespace authorization on the source cluster.
2. Create a remote `SecretImport` naming the configured peer and source export. Expected: only the authorized peer/namespace receives filtered content, and the import records a healthy source revision.
3. Rotate the remote source. Expected: the target updates within the two-minute p99 target while the peer is available.
4. Make the peer unavailable, remove authorization, and test a redirect chain of three hops and one of four hops. Expected: unavailable/denied/redirect-limit reasons are distinct and actionable; last-known-good data remains; redirects never exceed three; credentials do not cross origins.

## Automated validation commands

Run the focused packages added by implementation:

```sh
make test WHAT=./pkg/apis/secretsharing/...
make test WHAT=./pkg/admission/plugin/secretsharing/...
make test WHAT=./pkg/registry/secretsharing/...
make test WHAT=./pkg/controller/secretsharing/...
```

Run the feature-gated API-server integration coverage added under `test/integration/apiserver` using its package path, and run the repository feature-gate verification after updating the generated feature-gate reference files with `hack/update-featuregates.sh`. The acceptance checks above should be covered by tests, including the 4,100-namespace distribution scale target and checks that Secret values never enter status, Events, logs, or metric labels.

