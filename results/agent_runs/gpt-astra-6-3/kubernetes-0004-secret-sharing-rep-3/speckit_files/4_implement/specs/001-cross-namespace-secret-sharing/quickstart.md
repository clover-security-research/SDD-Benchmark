# Validate the alpha implementation

Run after implementation from the repository root with the repository Go toolchain, etcd, kubectl and a disposable cluster built from the change. Configure both components per the [contract](contracts/sharing.md), enable service account credentials for controllers and set apiserver `--runtime-config=sharing.k8s.io/v1alpha1=true`. Use synthetic data only.

```sh
make test WHAT='./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/controller/secretsharing/... ./plugin/pkg/admission/secretsharing/...'
make test-integration WHAT=./test/integration/secretsharing
kubectl api-resources --api-group=sharing.k8s.io
for ns in payments checkout refunds unrelated; do kubectl create namespace "$ns"; done
kubectl -n payments create secret generic signing --from-literal=key=v1 --from-literal=extra=omit
kubectl apply -f - <<'YAML'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: signing, namespace: payments}
spec: {secretName: signing, keys: [key], namespaces: [checkout, refunds]}
YAML
request_import() {
  kubectl -n "$1" create -f - <<'YAML'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: signing}
spec:
  exportRef: {namespace: payments, name: signing}
  targetName: local-signing
  keyMapping: {key: current}
YAML
}
request_import checkout
request_import refunds
for ns in checkout refunds; do kubectl -n "$ns" wait --for=condition=Synced secretimport/signing --timeout=60s; done
if request_import unrelated; then echo "unexpected authorization" >&2; exit 1; fi # expect NotAConsumer
kubectl -n payments patch secretexport signing --type=merge -p '{"spec":{"namespaces":["checkout"]}}'
kubectl -n payments patch secret signing --type=merge -p '{"stringData":{"key":"v2"}}'
for ns in checkout refunds; do
  # kubectl wait treats the padding in base64 as a second comparison.
  for attempt in $(seq 1 60); do
    value=$(kubectl -n "$ns" get secret local-signing -o jsonpath='{.data.current}')
    [ "$value" = 'djI=' ] && break
    sleep 1
  done
  [ "$value" = 'djI=' ] || { echo "rotation timed out in $ns" >&2; exit 1; }
  kubectl -n "$ns" get secret local-signing -o go-template='{{len .data}}'
  kubectl -n "$ns" describe secretimport signing
done
kubectl -n payments get secretexport signing -o yaml
kubectl -n payments delete secretexport signing
kubectl -n checkout wait --for=condition=Synced=False secretimport/signing --timeout=60s
kubectl -n checkout delete secretimport signing
kubectl -n checkout wait --for=delete secret/local-signing --timeout=60s
kubectl -n refunds get secret local-signing
```

Wait for both initial imports to report Synced before rotation if measuring v1 to v2. Expect one key, matching source versions, refunds listed=false and ExportMissing after deletion with prior success intact.

## Additional acceptance runs

Use these planned integration test groups with the integration target above. Run each independently with fresh namespaces.

| Group | Setup and assertion |
|---|---|
| Binding | Fake clock immediately before and at 15m, selector expressions, exclusions, explicit overrides, patch/apply spoof attempts, export and namespace recreation. Check [identity rules](data-model.md) and immediate admission after addition. |
| Migration | Stop legacy writer, watch existing registry Secret by UID, enable consenting Push with empty selector and target override. Verify Adopted, unchanged UID/type, no delete, new consent within 10m, no excluded copies. Withdraw consent and rotate. Repeat with Pull and delete import. Inject restart between claim and write, conflicts and unrelated replacements. |
| Projection | Push and pull only a public CA as ConfigMap. Rotate, remove a key, introduce invalid text, collisions and immutable targets. Verify exact replacement, failure isolation and recovery. |
| Peers | Configure two TLS test servers and one approved namespace. Admit both imports offline. Restore service, verify only approved delivery and receipt. Exercise three redirects, fourth-hop rejection, unknown origin, invalid CA, removal, outage and recovery. Assert no credentials reach untrusted listeners and no sentinel payload appears in diagnostics. |
| Operations | Impersonate view, edit and admin. Check verb matrix and denied peer access. Diagnose healthy, missing, refused and offline states as view without Secret reads. Inspect metrics and audit identity. Disable push then sharing and verify preserved copies. |

For SC-01–04 repeat with four teams and then 4,100 namespaces receiving registry and CA rotations. Timestamp successful source saves and destination watch observations with one clock. Compare projected data in memory. Report local p99, remote maximum and pilot maximum against [plan thresholds](plan.md). Require zero missing intervals, workload changes or required restarts. Sample condition histories daily and require fewer than 1% continuously unsynced over ten minutes. Destroy disposable clusters after validation.

## Rollout and trust boundaries

Use a disposable cluster and a trusted namespace provisioner. Restrict namespace creation, label and annotation changes, including `sharing.k8s.io/bootstrap-from` and `sharing.k8s.io/accept-push`. Treat each selected label as permission to receive the entire published set. An empty selector matches every namespace outside the exclusions. Explicit Pull names can override exclusions. Removing an allowed name prevents new imports while existing bindings keep rotating. Delete a binding to retire it.

Set an audit policy with Metadata level for Secrets, ConfigMaps, both sharing resources, status, fetch and receipt before broader rules. Keep request bodies out of access logs and tracing. Select public UTF-8 keys explicitly for ConfigMaps. Every ConfigMap reader in the destination can see them. Stop and verify shutdown of previous writers before allowing adoption. Record the existing UID and type. Reject migration if another owner still controls the target.

Start the API server with SecretSharingProtection enabled, then the controller manager with service account credentials and Push paused. Use identical exclusions. Verify discovery and a synthetic Pull rotation before enabling Push for a consenting namespace. Watch the destination UID and the Synced condition. For rollback pause Push, stop the sharing controller, then disable the API and feature gate. Preserve kube-system ledger records, sharing resources and delivered objects. Re-enable in startup order, confirm recovery and rotate again before resuming Push.

### Peer configuration

Pass an operator-owned file via `--secret-sharing-peer-config` on each side. Protect private keys with filesystem permissions. For example, the receiving controller can use the following configuration.

```yaml
peers:
  provider:
    refreshSeconds: 60
    endpoints:
    - origin: https://provider.example
      path: /apis/sharing.k8s.io/v1alpha1/namespaces/payments/secretexports/signing/fetch
      serverName: provider.example
      caFile: /etc/sharing/provider.pem
      certFile: /etc/sharing/client.pem
      keyFile: /etc/sharing/client.key
    - origin: https://provider.example
      path: /apis/sharing.k8s.io/v1alpha1/namespaces/payments/secretexports/signing/receipt
      serverName: provider.example
      caFile: /etc/sharing/provider.pem
      certFile: /etc/sharing/client.pem
      keyFile: /etc/sharing/client.key
```

Register each redirect endpoint separately. On the provider map the receiving cluster ID to its dedicated authenticated certificate principal with `peers.consumer.principal`. Use the same positive refresh interval on both sides. Grant only create on the two named subresources in the source namespace and list the consumer ID and destination namespaces on the export. Never reuse the peer identity for workloads. Missing mappings deny access.

### External evidence

SC-06 remains pending. Track Corvel rollout and partner onboarding independently with dates, responsible operators and pilot measurements. Local synthetic test results do not establish either milestone.

## Scale and incident exercises

Run the real API server and etcd pilot with `KUBE_SECRET_SHARING_SCALE=true make test-integration WHAT=./test/integration/secretsharing`. The default pilot uses four namespaces. The large run uses 4,100 consenting namespaces, watches 8,200 destinations, and fails on a missing interval, replacement, rotation p99 over 60 seconds or maximum over two minutes.

For daily observations, provision an isolated synthetic namespace and set `KUBE_SECRET_SHARING_DRILL_NAMESPACE` on the e2e runner. Bind `secret-sharing-pilot-viewer` to view there. Keep four diagnostic imports named healthy, missing, refused and outage in the corresponding states. Label the separate pilot imports `e2e.kubernetes.io/sharing-pilot=true`. Schedule the daily sync history and viewer diagnostics test once per day and retain timestamped results. Inspect prolonged failures by condition transition time. Do not add the deliberately broken incident fixtures to the reliability denominator.

## Development run on 2026-12-25

This checkout serves 1.38. The default-off feature gate and generated lifecycle markers use 1.38 so the local server accepts runtime enablement. The planned release remains v1.39 alpha. The two resources share their registry implementation in `pkg/registry/sharing/rest`. Pull adoption records the authorized existing target UID in a server-owned import annotation to prevent adoption of a later replacement.

The first disposable API server run reached 3,307 of 8,200 initial copies in two minutes. After indexing, coalescing concurrent revision checks, suppressing feedback from persisted writes, and tuning to 64 workers with a five-second status flush, the pilot used 1,200 QPS and a burst of 1,800. These are the test values for a controller manager base of 20 QPS and burst 30.

| Measured run | Initial maximum | Rotation p99 | Rotation maximum |
|---|---:|---:|---:|
| 4,100 namespaces | 67.41 s | 33.10 s | 33.48 s |
| 4,100 namespaces with foreground reads | 42.69 s | 27.91 s | 28.20 s |

Both runs watched 8,200 targets for deletes and UID changes. The maximum observed foreground ConfigMap read was 190.08 ms. The 4,100-row protobuf benchmark measured 364,932 bytes. These are synthetic single-host observations. The paired-server test used a TLS test relay with an authenticated provider client and injected outages. A long-running daily series and external partner milestones require separate operational evidence.
