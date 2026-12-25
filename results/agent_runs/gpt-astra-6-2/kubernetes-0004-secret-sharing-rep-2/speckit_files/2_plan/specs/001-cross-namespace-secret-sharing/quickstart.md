# Validate cross-namespace Secret sharing

Run this guide after implementing the alpha. Use disposable clusters, synthetic credentials and a kubectl built from the same checkout. Run shell examples in Bash from the repository root. The package and tests below are planned deliverables.

## Start the control plane

Use a Linux development host with the prerequisites listed in `hack/local-up-cluster.sh`, including a working container runtime for workload tests. Install the repository's etcd version if needed.

```bash
hack/install-etcd.sh
export PATH="$PWD/third_party/etcd:$PATH"
FEATURE_GATES=CrossNamespaceSecretSharing=true \
RUNTIME_CONFIG=sharing.k8s.io/v1alpha1=true hack/local-up-cluster.sh
```

Keep that terminal running. In a second terminal use the admin kubeconfig and kubectl binary printed by the script. Put that binary on PATH as `kubectl`. Discovery must show both namespaced kinds.

```bash
set -euo pipefail
kubectl api-resources --api-group=sharing.k8s.io
for ns in payments checkout refunds; do kubectl create namespace "$ns"; done
kubectl -n payments create secret generic source --from-literal=shared=one --from-literal=private=hidden
```

## Publish, rotate and diagnose

```bash
kubectl -n payments create secretexport release --secret=source --consumer=checkout --consumer=refunds --key=shared
for ns in checkout refunds; do
  kubectl -n "$ns" create secretimport binding --from=payments/release --target-name=app-key
done
```

For each target, compare the selected value and the complete set of keys. Poll the data itself because the Synced condition can still describe the preceding successful rotation.

```bash
check_copy() {
  local ns=$1 expected=$2 deadline=$((SECONDS + 60))
  until [[ $(kubectl -n "$ns" get secret app-key -o go-template='{{range $k,$v := .data}}{{$k}}={{$v | base64decode}}{{end}}' 2>/dev/null) == "shared=$expected" ]]; do
    (( SECONDS < deadline )) || return 1
    sleep 1
  done
}
for ns in checkout refunds; do check_copy "$ns" one; done
kubectl -n payments patch secret source --type=merge -p '{"stringData":{"shared":"two","private":"rotated"}}'
for ns in checkout refunds; do check_copy "$ns" two; done
kubectl -n checkout create rolebinding sharing-reader --clusterrole=view --user=sharing-reader
kubectl -n checkout --as=sharing-reader describe secretimport binding
kubectl -n payments delete secretexport release
kubectl -n checkout wait --for='jsonpath={.status.conditions[?(@.type=="Synced")].reason}=ExportMissing' secretimport/binding --timeout=60s
kubectl -n checkout --as=sharing-reader describe secretimport binding
check_copy checkout two
kubectl -n checkout delete secretimport binding
kubectl -n checkout wait --for=delete secret/app-key --timeout=60s
```

The reader should see the last successful timestamp and an actionable missing-export reason without reading either Secret. Recreating the export with the same name leaves the refunds import bound to its original UID.

## Exercise the remaining acceptance paths

Run the planned integration suite with its normal API server, etcd and controller fixtures. Include fake clocks for admission age and resync boundaries. A passing suite must exercise the cases below.

```bash
make test-integration WHAT=./test/integration/secretsharing
```

| Fixture | Expected outcome |
| --- | --- |
| Update owner grants and trustworthy namespace labels. Create local imports before the export, just before and exactly at 15 minutes, and after removing a grant. | Only authorized new imports bind. Previously bound local imports continue updating with listed=false. A new same-name export requires explicit rebinding. |
| Push a registry credential to matching opted-in, matching-only, opted-in-only and excluded namespaces. Add another eligible namespace between resyncs. | Only eligible namespaces receive delivery, including the new one within ten minutes. Losing eligibility freezes the last copy. Adopt only a specifically approved target. Watch its UID and event stream throughout switchover and verify an unchanged Pod template can pull with the rotated credential. |
| Import text as a ConfigMap with a rename, then rotate and remove keys. Try binary text, absent keys, duplicate names, immutable targets, missing disclosure consent and concurrent claims. | Only a complete authorized render advances the last sync time. Retain the prior complete object on error. Stale cleanup cannot delete a replacement. |
| Use two independently authenticated API servers, approved peer endpoints and grants for one calling cluster and importing namespace. Rotate, disconnect before import creation, reconnect, then withdraw the grant. | Remote create succeeds offline. Status distinguishes connectivity, authorization and missing resources. A connected peer converges within 120 seconds. Denial preserves its last copy. Test approved redirect chains and reject unapproved hops, excessive redirects and caller-chosen trust roots without sending credentials. |
| Disable the gate on both components, then enable it with the controller deselected. | With the gate off, sharing discovery disappears and targets survive. With the controller deselected declarations remain available and updates stop. |
| Inspect view/edit RBAC, status, controller events, audit identities and metrics during the above runs using synthetic canaries. | Ordinary roles cannot fetch peer data. A reader can classify missing-export and unreachable-peer incidents. Diagnostics, labels and events contain neither fixture secret values nor credentials. |

## Pilot acceptance

Run the registry and CA rotations against 4,100 prepopulated namespaces on a representative fleet. Start watches before rotation and timestamp each committed source update and first matching destination update at the observer. Record local p99 (at most 60s), connected-peer p99 (at most 120s) and time until the last pilot target converges (under 120s). Verify continuity using target watches and repeated image pulls against a test registry with fresh images. Check the workload declarations and consumer repositories for zero required edits.

Record the proportion of imports continuously unsynced for over ten minutes across the pilot (under 1%). Retain Corvel's replicator retirement confirmation by v1.40, Hollin's rotation and view-only incident results, and links to three distinct replicator migration guides by beta as release evidence. These outcomes require pilot observations.
