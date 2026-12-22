# Quickstart / Validation Guide: Cross-Namespace Secret Sharing

Runnable scenarios proving the feature end-to-end. API shapes: [contracts/sharing.k8s.io_v1alpha1.md](./contracts/sharing.k8s.io_v1alpha1.md). Peer setup: [contracts/peer-authentication.md](./contracts/peer-authentication.md). Roles: [contracts/rbac.md](./contracts/rbac.md).

## Prerequisites

- Built tree: `make WHAT="cmd/kube-apiserver cmd/kube-controller-manager cmd/kubectl"` (Go per `go.mod`, 1.27).
- etcd from `hack/install-etcd.sh`.
- Local cluster with the gate on:
  ```bash
  FEATURE_GATES=CrossNamespaceSecretSharing=true \
  RUNTIME_CONFIG=sharing.k8s.io/v1alpha1=true \
  hack/local-up-cluster.sh
  ```
- For US7, two clusters (e.g. two `kind` clusters built from this tree with `kind build node-image`) with distinct `--secret-sharing-cluster-id` on kube-controller-manager.

## Automated checks

```bash
make test WHAT=./pkg/apis/sharing/... 
make test WHAT=./pkg/registry/sharing/...
make test WHAT=./pkg/controller/secretsharing/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create
make test WHAT=./staging/src/k8s.io/kubectl/pkg/describe
make test-integration WHAT=./test/integration/secretsharing
make test-integration WHAT=./test/integration/etcd
hack/verify-codegen.sh && hack/verify-openapi-spec.sh && hack/verify-api-groups.sh
```

Expected: all pass; etcd storage test includes the three new resources; bootstrap policy golden files match.

## Manual scenarios

Setup common to scenarios 1–3:
```bash
kubectl create ns payments; kubectl create ns checkout; kubectl create ns refunds; kubectl create ns marketing
kubectl -n payments create secret generic payments-signing-key \
  --from-literal=tls.crt=CERT --from-literal=tls.key=KEY --from-literal=ca.key=SECRETCA
```

### 1. Owner shares, consumer imports (US1)

```bash
kubectl -n payments create secretexport signing-key --secret=payments-signing-key \
  --key=tls.crt --key=tls.key --consumer-namespace=checkout --consumer-namespace=refunds
kubectl -n checkout create secretimport payments-signing-key --export=payments/signing-key \
  --map=tls.key=private.pem
kubectl -n checkout wait secretimport/payments-signing-key --for=condition=Synced --timeout=60s
kubectl -n checkout get secret payments-signing-key -o jsonpath='{.data}'
```
Expected: keys `tls.crt`, `private.pem` only; no `ca.key`, no source labels/annotations; ownerReference to the SecretImport.

```bash
kubectl -n marketing create secretimport sk --export=payments/signing-key
```
Expected: `Warning: namespace "marketing" is not a consumer of SecretExport "payments/signing-key"...`; `Synced=False reason=NotAConsumer`; no Secret in `marketing`. Then
`kubectl -n payments patch secretexport signing-key --type=json -p='[{"op":"add","path":"/spec/consumers/namespaces/-","value":"marketing"}]'` → import becomes `Synced=True` within 60 s.

Authorization negatives (use `--as` with a user holding only the named rights):
- `edit` in `checkout` minus secrets create → `kubectl create secretimport` returns 403 naming `create and update on secrets`.
- `edit` in `payments` with no `get` on the Secret → export create returns 403 naming `get on secrets/payments-signing-key`.
- `edit` in `payments` → export with `--distribution=Push` returns 403 naming the `broadcast` verb.

### 2. Rotation (US2)

```bash
kubectl -n payments create secret generic payments-signing-key --from-literal=tls.crt=CERT2 \
  --from-literal=tls.key=KEY2 --dry-run=client -o yaml | kubectl apply -f -
```
Expected within 60 s: every import shows the new `sourceResourceVersion`; copies hold `KEY2`. Stop kube-controller-manager, rotate again, restart: copies converge without action.

### 3. View-only diagnosis (US3)

```bash
kubectl -n checkout describe secretimport payments-signing-key --as=viewer --as-group=system:authenticated
kubectl -n payments delete secretexport signing-key
kubectl -n checkout get secretimport payments-signing-key -o jsonpath='{.status.conditions[0].reason}'
```
Expected: no data in output; after deletion reason `ExportMissing`, copy still present. Recreating the export with the same name leaves the import at `ExportMissing` (UID mismatch).

### 4. Push to opted-in namespaces (US4)

```bash
kubectl create ns platform-shared; kubectl -n platform-shared create secret docker-registry registry-pull \
  --docker-server=r.example --docker-username=u --docker-password=p
kubectl label ns checkout sharing.k8s.io/accept-push=true
kubectl label ns kube-system sharing.k8s.io/accept-push=true      # must be ignored
kubectl apply -f - <<'EOF'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {namespace: platform-shared, name: registry}
spec: {secretName: registry-pull, distribution: Push, push: {targetName: regcred}, consumers: {namespaceSelector: {}}}
EOF
kubectl create ns newteam && kubectl label ns newteam sharing.k8s.io/accept-push=true
```
Expected: `regcred` in `checkout` and `newteam` (< 60 s), not in `refunds`, `marketing` or `kube-system`. Pre-create an unmanaged `regcred` in another opted-in namespace → untouched, export status shows `conflict: TargetNameConflict` for it.

### 5. Adoption (US5)

```bash
kubectl create ns legacy && kubectl label ns legacy sharing.k8s.io/accept-push=true
kubectl -n legacy create secret docker-registry regcred --docker-server=old --docker-username=u --docker-password=p
UID_BEFORE=$(kubectl -n legacy get secret regcred -o jsonpath='{.metadata.uid}')
kubectl -n legacy annotate secret regcred sharing.k8s.io/adopt-by-export=platform-shared/registry
```
Expected: same UID afterwards, data replaced, managed-by annotations set, `Adopted` event on the export; `kubectl get secret regcred -w` never shows a delete.

### 6. ConfigMap delivery (US6)

Create export with `--allow-configmap-delivery` over a CA bundle containing one non-UTF-8 key; import with `--representation=ConfigMap`. Expected: ConfigMap with text keys in `data`, binary key in `binaryData`. Without the flag: `Synced=False reason=ConfigMapNotAllowed`, no ConfigMap.

### 7. Peer clusters (US7)

1. Configure both clusters per [contracts/peer-authentication.md](./contracts/peer-authentication.md) (SharingPeer objects + JWT authenticator).
2. In `eu-central`: export `edge/cdn-cred` with `--remote-consumer=us-east/cdn`.
3. In `us-east`: `kubectl -n cdn create secretimport cdn-cred --cluster=eu-central --export=edge/cdn-cred` → `Synced=True`; rotate in `eu-central` → copy updated within 2 min.
4. Negatives:
   - `kubectl -n other create secretimport x --cluster=eu-central --export=edge/cdn-cred` → `RemoteForbidden`.
   - `--cluster=nowhere` → 422 `peer cluster "nowhere" is not registered`.
   - From a Pod in `us-east`: request a projected token with audience `sharing.k8s.io/eu-central` and `curl -X POST` the fetch URL → 401.
   - Point a test `SharingPeer` at an `httptest`-style server that 302-redirects to `169.254.169.254` → `RemoteRedirectRefused`, no request reaches the redirect target (covered in the integration test).

## Done criteria

All automated checks pass and scenarios 1–7 behave as stated; spec SC-007 negatives (unlisted namespace, selector/push without `broadcast`, unregistered peer, workload token, foreign redirect) all fail closed.
