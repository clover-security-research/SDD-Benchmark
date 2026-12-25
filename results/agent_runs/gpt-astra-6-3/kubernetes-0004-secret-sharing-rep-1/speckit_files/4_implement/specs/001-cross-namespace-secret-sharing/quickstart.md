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
timeout 60s sh -c 'until [ "$(kubectl -n checkout get secret app -o jsonpath={.data.current})" = dGhyZWU= ]; do sleep 1; done'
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

## Audit configuration

Place these rules before broader request or response logging rules. Apply the policy on both API servers.

```yaml
apiVersion: audit.k8s.io/v1
kind: Policy
rules:
- level: Metadata
  resources:
  - group: sharing.k8s.io
    resources: ["secretexports/fetch"]
- level: Metadata
  verbs: ["create", "update", "patch"]
  resources:
  - group: ""
    resources: ["secrets"]
```

## Pilot evidence

No production pilot data is available in this checkout. Keep the following external milestones pending until measured.

| Evidence | Measurement | Status |
|---|---|---|
| SC-001 and SC-002 | Local p99 within 60 seconds, every remote within 120 seconds, both 4,100-namespace rotations under two minutes without gaps, restarts or edits | Pending |
| SC-003 | Hollin payments rotation without consumer PRs and three migration guides | Pending |
| SC-004 | Daily distinct import UIDs continuously failing over ten minutes divided by distinct imports, carrying open failures across midnight | Pending |
| SC-005 | Support classification of missing export, denied consumer and unavailable peer, with denied destinations checked for absence of values | Pending |
| Hollin | Consumer pull request count, target zero | Pending |
| Corvel | Replicator retirement by v1.40 | Pending |
| Migration documentation | Three published guides by beta | Pending |

## Local verification and fleet prerequisites

The source checkout defaults to 1.38. The integration test creates a 1.39 test server explicitly so it can enable the alpha gate. A production binary running at 1.38 rejects this gate as pre-alpha. Run the controller manager with `--use-service-account-credentials=true`. Namespace provisioning identities must belong to `sharing.k8s.io:provisioners` or `system:masters` to set grant labels or bootstrap provenance.

Use disposable namespaces for the fleet test. Provision exactly 4,100 with both `sharing.k8s.io/grant-scale=true` and `sharing.k8s.io/accept-push=true`, then run the serial e2e spec named `Secret sharing fleet rotation`. Delete the disposable namespaces after the run. Push copies intentionally survive export deletion.

Configure each origin with its own address ranges. For example, an API server peer file can contain the following entry. The controller file additionally needs `clientCertFile` and `clientKeyFile` for a dedicated peer identity. Never put those paths or private keys in a SecretImport.

```yaml
peers:
- clusterID: east
  authenticatedUsername: sharing-peer-east
  allowedServers: ["https://east.example.org"]
  allowedCIDRs:
    "https://east.example.org": ["192.0.2.0/24"]
```

## Disposable control-plane checks (2026-12-24)

Two local API servers with independent etcd stores and controller managers ran with the v1.39 alpha gate enabled. The remote import delivered one selected key and observed rotation after 57 seconds at the default polling interval. With a five-second polling interval, suspending the publisher produced `RemoteUnavailable` and retained the target. Resuming it restored `Synced`. Removing the remote grant produced `NotAConsumer` with the last copy intact.

A separate checkout probe for an absent publication reported `ExportMissing`. An outsider probe reported `NotAConsumer`. Neither created a target. The local CLI exercise selected only `b` and `current`, refused the outsider, refreshed after delisting and removed the target on import deletion. These checks use synthetic values and do not measure support-team performance or pilot adoption.

The first 4,100-namespace registry run with 32 workers missed the local p99 threshold at 77.84 seconds. The repeat used 80 workers with a 1,000 QPS client and burst of 1,500. Times include the source update request. Watches recorded no deletion or UID replacement.

| Target | Copies | p99 | Last delivery |
| --- | ---: | ---: | ---: |
| Registry Secret | 4,100 | 34.805 s | 34.807 s |
| Public ConfigMap | 4,100 | 38.425 s | 38.794 s |

The synthetic fleet had no running Pods. Its workload inventory stayed empty. Mounted-file and restart checks require the separate node-backed suite.

All three node-backed tests passed on a separate kind node with the patched API server and controller manager. The selected Secret, public text bundle and adopted Secret refreshed in mounted volumes without changing reader UID or restart count. A reviewer bound to the read-only base role could describe all three peer failure reasons and could not read Secrets.
