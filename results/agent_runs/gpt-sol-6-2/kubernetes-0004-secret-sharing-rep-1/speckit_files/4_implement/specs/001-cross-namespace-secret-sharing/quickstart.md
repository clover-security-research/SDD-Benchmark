# Quickstart Validation

Run with an implementation build and a disposable control plane backed by etcd. Use an admin kubeconfig for setup, identities bound to destination edit and view for role checks, and a second TLS-enabled test control plane for remote coverage. Enable the alpha API and controller using the [operator controls](contracts/sharing.md#operator-controls). Inspect payloads only with the setup identity and use disposable values.

## Local pull and rotation

```sh
kubectl create namespace share-source
kubectl create namespace share-dest
kubectl create namespace share-denied
kubectl -n share-source create secret generic credential --from-literal=token=old
kubectl -n share-source create secretexport credential --source-secret credential --to-namespace share-dest
kubectl -n share-dest create secretimport local --from-namespace share-source --export credential --target-name existing-name
kubectl -n share-dest wait --for=condition=Synced secretimport/local --timeout=60s
kubectl -n share-dest get secret existing-name -o jsonpath='{.data.token}' | base64 -d
kubectl -n share-source patch secret credential --type=merge -p '{"stringData":{"token":"rotated"}}'
kubectl -n share-dest describe secretimport local
```

Expect `old` followed by `rotated` at the same target UID. Poll the target for rotation because a previously true condition can satisfy a wait before refresh. Repeat create in share-denied and verify rejection with no copy. Remove the grant, rotate again and verify the established copy still updates while export status marks it unlisted. Verify new imports are rejected. Delete and recreate the export, then verify `ExportMissing` and retained data. Delete the import and verify owned target removal. Repeat with an independently recreated target and verify its UID survives cleanup.

## Push, bootstrap and ConfigMap

1. Set up an opted-in namespace with a legacy Secret. Apply a Push export with the legacy target name, initially without a matching grant. Record the target UID, approve takeover on the target with the export UID, and add the grant. Poll the target and verify the UID is preserved and a workload's reference resolves throughout.
2. Add a matching opted-in namespace and verify materialization in 10 minutes. Exercise omitted and empty selectors, default and custom exclusions, opt-in removal and grant loss. Verify the existing push copy stops updating on eligibility loss. Try a competing export and verify its conflict leaves the copy intact.
3. Create a fresh namespace with the bootstrap label and test denial without owner authorization. Enable an explicit matching bootstrap grant, create an import and verify refresh. Advance an injected controller clock through 15 minutes in integration coverage. Verify bootstrap-only refresh stops and regular grant promotion survives expiry.
4. Export one text key from a multi-key Secret and put that key in `configMapKeys`. Create an import with `--target-kind ConfigMap --map-key ca.pem=bundle.pem`. Verify the single renamed key. Introduce missing keys, duplicate effective names, non-UTF-8 values and denied writes in separate runs. Verify failure status and compare the retained value and UID with the last success.

## Remote, authorization and fleet checks

1. Configure two peers with distinct principals, a trusted test endpoint and a grant naming the destination namespace. Create the remote import before granting access and verify it can be saved without receiving data. Grant access and verify delivery and subsequent rotation. Withdraw the grant and verify the next refresh reports authorization failure and leaves the copy intact.
2. Exercise wrong trust roots, unapproved origins and four consecutive redirects. Verify sanitized failure reasons and audit/body isolation. Use a test endpoint that records whether credentials arrived to verify that unapproved endpoints received none.
3. As a destination view user, run `kubectl describe secretimport local` and verify health, time and source version. Verify a Secret read, status update and peer fetch are denied. As an edit user verify declaration CRUD. Verify metrics, lifecycle events and controller identity in metadata audit events.
4. Disable the sharing controller, then disable the feature gate in a separate run. Rotate the source and verify the materialized copy remains available and retains its value.
5. For the fleet pilot, seed about 4,100 eligible namespaces and rotate registry or CA data. Record rotation-to-write latency per copy, the local and remote p99 values, the last local completion time, export status size and the fraction unsynced beyond ten minutes. Apply the [specification's success criteria](spec.md#success-criteria-mandatory). Monitor the workload references during migration and verify zero missing-copy intervals.

Run the implementation's API-server integration package with `make test-integration WHAT=./test/integration/secretsharing` and its controller tests with `make test WHAT=./pkg/controller/secretsharing`. Run the kubectl create and describe package tests and `make verify` before review.

## Operator configuration

The controller uses the `kube-system/secret-sharing-controller` service account. Enable
`--use-service-account-credentials=true` in kube-controller-manager for that identity.
Use `--controllers=*,-secret-sharing-controller` to pause reconciliation independently of
the API. Resume the controller and verify that an import with pending cleanup resumes.
Disable the feature gate on both components and confirm the ordinary Secret and ConfigMap
objects remain available. Re-enable the gate and alpha runtime config, then confirm a new
source rotation reaches the retained objects.

Set the controller's `--secret-sharing-excluded-namespaces` and the SecretSharing
admission plugin's `excludedNamespaces` to the same list when overriding the defaults.
Supply the admission setting using the plugin's configuration in the API server's admission
configuration file. The default list is `kube-system,kube-public,kube-node-lease`.

Configure an inbound peer principal on the source API server with
`--secret-sharing-peer-principals=USERNAME=PEER`. In the exporting namespace grant that
principal `create` on `secretexports/fetch` in group `sharing.k8s.io`. An export must also
include a matching peer and consumer namespace in `remoteGrants`. Give each outbound peer
its own token file and configure the receiving controller with
`--secret-sharing-peers-file` pointing to a YAML list such as:

```yaml
- id: source
  endpoint: https://source-api.example.com:6443
  pathPrefix: /apis/sharing.k8s.io/v1alpha1
  tokenFile: /etc/kubernetes/secret-sharing/source.token
  caFile: /etc/kubernetes/secret-sharing/source-ca.pem
```

Omit `caFile` to use system roots. To authenticate with mutual TLS, specify
`clientCertFile` and `clientKeyFile` in place of `tokenFile`. The controller defaults to a 60-second peer refresh
interval. The source export's peer ID identifies the caller. The import's peer ID names
the controller's configured destination endpoint.

Place these rules above rules that record request or response bodies:

```yaml
apiVersion: audit.k8s.io/v1
kind: Policy
rules:
- level: Metadata
  resources:
  - group: sharing.k8s.io
    resources: [secretexports/fetch]
- level: Metadata
  users: [system:serviceaccount:kube-system:secret-sharing-controller]
  verbs: [create, update, patch, delete]
  resources:
  - group: ""
    resources: [secrets, configmaps]
```

Verify the controller's service account appears in destination-write audit records. Check
that peer fetch records identify the caller and omit both request and response payloads.

## Implementation benchmark

The 4,100-namespace rotation benchmark uses the client-go fake API and the controller's
push reconciliation and write path. One run completed in 136 milliseconds with a p99 of
135 milliseconds and a 508,415-byte JSON inventory. Run it with
`go test ./pkg/controller/secretsharing -run '^$' -bench BenchmarkFleetRotation -benchtime=1x`.
This measures in-process execution. The fleet pilot uses API-server and etcd throughput,
rotation-to-write observations, and workload availability.

The etcd-backed local fixture measured a 418 ms rotation p99 over five samples. It
verified takeover and rotation at the original destination UID, preserved workload
metadata, and confirmed that cleanup leaves an independently recreated target in place.

The two-API-server TLS fixture measured a 1.276 s rotation p99 over five samples at
a one-second refresh interval. A separate rotation at the default 60-second interval
completed in 59.913 s. The fixture verified pending authorization, first UID binding,
ConfigMap projection, and retention after grant withdrawal. Live pilot and third-party
adoption evidence remain pending.
