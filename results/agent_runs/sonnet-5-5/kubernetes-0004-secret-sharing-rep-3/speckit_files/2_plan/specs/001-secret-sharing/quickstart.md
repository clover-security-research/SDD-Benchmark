# Quickstart: validating Cross-Namespace Secret Sharing

Contracts: [contracts/api.md](contracts/api.md), [contracts/peer-endpoint.md](contracts/peer-endpoint.md), [contracts/operator-config.md](contracts/operator-config.md). Entities: [data-model.md](data-model.md).

## Prerequisites

- Built tree; `hack/local-up-cluster.sh` with `FEATURE_GATES=CrossNamespaceSecretSharing=true` and `RUNTIME_CONFIG=sharing.k8s.io/v1alpha1=true`.
- Two non-admin users (`alice` in `payments`, `bob` in `checkout`) with the `edit` role in their namespaces.

## Automated checks

```bash
make test WHAT=./pkg/controller/secretsharing
make test WHAT=./plugin/pkg/admission/secretsharing
make test WHAT=./pkg/registry/sharing/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create
make test-integration WHAT=./test/integration/secretsharing
make test-integration WHAT=./test/integration/etcd
make verify
```

## Scenario 1: share and consume (US1, US3)

1. As alice: create Secret `creds` and `kubectl create secretexport creds --secret=creds --namespaces=checkout -n payments`.
2. As bob: `kubectl create secretimport creds --from=payments/creds --target=creds -n checkout`.
3. Expect: Secret `creds` in `checkout`; `kubectl describe secretimport creds -n checkout` shows `Synced=True`, last sync, source version.
4. As a user in an unlisted namespace: same import is rejected with the uniform message.
5. As a `view`-only user: describe works, `kubectl get secret creds -n checkout` is forbidden.

## Scenario 2: rotation and key removal (US2)

Update the source Secret; expect the copy to match within 60 s. Remove a key; expect it gone locally. Export `keys` naming a missing key ⇒ `Synced=False reason=MissingKeys`, old data kept.

## Scenario 3: revoke (US8, SC-010)

Remove `checkout` from the export; rotate the source. Expect: copy unchanged, import `NotAConsumer`, export status `listed: false`. Delete and recreate the export; import stays `ExportMissing`.

## Scenario 4: push (US4)

As `alice` (edit only): creating a Push export is rejected. As cluster admin: create it with an empty selector; label two namespaces `sharing.k8s.io/accept-push=true`, leave a third unlabelled. Expect copies in the two only; a newly labelled namespace is served within 10 minutes. A second push export claiming the same target ⇒ `Conflict`, no overwrite.

## Scenario 5: adoption (US5)

Pre-create a Secret with stale data in `checkout`, record its UID, create an import targeting it. Expect same UID, fresh data, managed label, `Adopted` event. A Secret of different type or already owned ⇒ `Conflict`, unchanged.

## Scenario 6: ConfigMap form (US6)

Without `--allow-configmap` the ConfigMap import is rejected; with it, a ConfigMap with text keys appears and follows rotation. A binary key ⇒ `NonTextValue`.

## Scenario 7: peers (US7)

Two local-up clusters with matching peer config. Remote import syncs; rotate and expect propagation under 2 minutes; unlisted namespace gets 403 and no data. Import naming an unregistered endpoint is rejected. Point a peer at a redirecting server: in-registry redirect followed (≤3), other host not followed and no token received. Confirm status text distinguishes wrong URL, missing export, expired trust.

## Scenario 8: gate off (FR-026/028)

Restart without the gate: API absent, existing materialized objects intact.
