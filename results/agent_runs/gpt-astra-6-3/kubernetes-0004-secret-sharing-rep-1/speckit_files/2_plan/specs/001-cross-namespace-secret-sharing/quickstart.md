# Validation after implementation

Use the repository Go toolchain, etcd and disposable clusters running the proposed binaries. Enable CrossNamespaceSecretSharing=true on both control-plane components via --feature-gates. Use matching exclusions and controller service account credentials. Run from the checkout.

```sh
make test WHAT='./pkg/controller/secretsharing ./pkg/registry/sharing/... ./staging/src/k8s.io/kubectl/pkg/cmd/create'
make test-integration WHAT=./test/integration/secretsharing
for ns in payments checkout refunds outsider; do kubectl create namespace "$ns"; done
kubectl -n payments create secret generic signing --from-literal=a=one --from-literal=b=two --from-literal=private=hidden
kubectl -n payments create secretexport keys --secret=signing --keys=a,b --namespaces=checkout,refunds
kubectl -n checkout create secretimport keys --from=payments/keys --target=app --rename=a=current
kubectl -n checkout wait --for=condition=Synced secretimport/keys --timeout=60s
kubectl -n checkout get secret app -o go-template='{{range $k,$v := .data}}{{$k}} {{end}}'
kubectl -n outsider create secretimport denied --from=payments/keys --target=app
```

Expect only b and current, then Forbidden and no outsider copy. Mount app in a test Pod and verify the same files.

```sh
kubectl -n payments patch secretexport keys --type=merge -p '{"spec":{"namespaces":["refunds"]}}'
kubectl -n payments patch secret signing --type=merge -p '{"stringData":{"a":"three"}}'
kubectl -n checkout wait --for=jsonpath='{.data.current}'=dGhyZWU= secret/app --timeout=60s
kubectl -n payments describe secretexport keys
kubectl -n payments delete secretexport keys
kubectl -n checkout describe secretimport keys
kubectl -n checkout delete secretimport keys
kubectl -n checkout get secret app
```

Expect listed=false, eventual ExportMissing with last success preserved, then NotFound only after import deletion.

## Additional exercises

- Push a synthetic registry Secret using the [model](data-model.md). Label refunds with sharing.k8s.io/accept-push=true and annotate a preexisting same-name Secret with sharing.k8s.io/adopt-export set to the new export UID before enabling the match. Watch UID continuity, Adopted and rotation. Label checkout later and time creation within ten minutes. Verify excluded and nonconsenting namespaces stay untouched. Remove consent and confirm retention without updates.
- Publish only a synthetic certificate with keys and publicKeys both set to [cert]. Import with --kind=ConfigMap. Verify only cert appears in data. Repeat with invalid UTF-8 and verify unchanged content.
- Configure two contexts east and west using the [peer contract](contracts/api.md). Grant west/checkout on east, apply a checkout import on west with peer.clusterID=east and its approved server. Rotate on east and time the west update. Disconnect the peer, restore it, then remove the pair. Check RemoteUnavailable, recovery and NotAConsumer with retained data. Check peer metrics and audit identity. Repeat describe as a view-only user and verify Secret reads fail and diagnostics contain no fixture values.
- Integration coverage must exercise bootstrap immediately before and at 15 minutes, namespace and export recreation, label protection, unauthorized patches, competing owners, replacement during deletion, invalid keys, redirects at three and four hops, trust mismatch, gate disable/re-enable and controller opt-out. Verify no denied recipient receives data.
- Watch target versions and Pod restart counts across 4,100 namespaces during both fleet rotations. Compare source commit to availability against SC-001/002. Track distinct daily imports continuously failing over ten minutes including intervals spanning midnight, require under 1%. Record support classification for all three SC-005 cases, Hollin consumer PR count (zero), Corvel retirement by v1.40 and three published migration guides by beta.
