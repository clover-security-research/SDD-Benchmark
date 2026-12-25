# Quickstart: validating Cross-Namespace Secret Sharing

Prerequisites: a built tree, `hack/local-up-cluster.sh` (or a kind cluster built from this tree).

## 1. Enable the feature

```bash
FEATURE_GATES=SecretSharing=true RUNTIME_CONFIG=sharing.k8s.io/v1alpha1=true hack/local-up-cluster.sh
```

## 2. Story 1: pull sharing (contracts: sharing.k8s.io-v1alpha1.md)

```bash
kubectl create ns payments; kubectl create ns checkout; kubectl create ns intruder
kubectl -n payments create secret generic payments-signing-key --from-literal=k=v1
kubectl -n payments create secretexport payments-signing-key --secret=payments-signing-key --namespaces=checkout
kubectl -n checkout create secretimport payments-signing-key --from=payments/payments-signing-key --target=payments-signing-key
kubectl -n checkout get secret payments-signing-key        # appears within 60 s
kubectl -n intruder create secretimport x --from=payments/payments-signing-key --target=x   # rejected, names the export
```

Rotate: `kubectl -n payments create secret generic payments-signing-key --from-literal=k=v2 --dry-run=client -o yaml | kubectl apply -f -` and verify the checkout copy updates within 60 s.

De-list `checkout`, rotate again, and verify the copy keeps `v2`, `kubectl -n checkout describe secretimport` shows `Synced=False NotAConsumer`, and the export status shows `listed: false`.

## 3. Story 2: diagnosis as view-only

Bind a test user to `view` in `checkout`, then run `kubectl --as=viewer -n checkout describe secretimport payments-signing-key` (conditions visible) and `kubectl --as=viewer -n checkout get secret payments-signing-key` (Forbidden).

## 4. Story 3: push

Label namespaces `sharing.k8s.io/accept-push=true`. As a namespace `edit` user, creating a Push export must be Forbidden. As cluster-admin it succeeds. Check copies appear only in labelled, non-excluded namespaces; create a new labelled namespace and wait at most 10 minutes.

## 5. Story 4: adoption

Pre-create `registry-creds` in a target namespace, record its UID, create the share, verify the UID is unchanged, the managed label is present and an `Adopted` event exists. Delete the import: the object remains, markers removed.

## 6. Story 5: ConfigMap

Export without `--configmap-allowed`: `--as=ConfigMap` import is rejected. Re-create the export with it allowed: import succeeds, binary values appear under `binaryData`.

## 7. Story 6: peers

Two local-up clusters; configure `--secret-sharing-peers-config` on B, a JWTAuthenticator on A and RBAC for `system:sharing-peers`. Follow `contracts/peer-data-endpoint.md` and `contracts/controller-configuration.md`. Verify sync, 2-minute propagation, refusal for unlisted namespaces, and `PeerNotRegistered` for an unregistered endpoint (no request must reach it).

## Automated equivalents

```bash
make test WHAT=./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/controller/secretsharing/... ./plugin/pkg/admission/secretsharing/...
make test-integration WHAT=./test/integration/secretsharing GOFLAGS=-v
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create
make verify
```
