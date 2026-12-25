# Quickstart: validating Container Checkpoint & Restore

What to run to show that the feature works. Contracts: [API](./contracts/api.md), [CRI](./contracts/cri.md), [registry](./contracts/registry.md), [CLI and configuration](./contracts/cli-and-config.md).

## What can be verified where

| Level | Runtime | Covers |
|---|---|---|
| Unit and integration tests | Fake | Everything except real process state |
| Local cluster, capture | containerd or CRI-O with CRIU, and `capture: Enabled` | Scenarios 1, 2, 4, 5 |
| Local cluster, restore | A runtime implementing `RestoreContainer`; none is released yet | Scenarios 3, 6, 7 |

## Automated tests

```bash
make test WHAT="./pkg/apis/checkpoint/... ./pkg/registry/checkpoint/... ./pkg/checkpoint/..."
make test WHAT="./pkg/controller/checkpoint/... ./pkg/controller/job ./pkg/kubelet/containercheckpoint/... ./pkg/kubelet/kuberuntime"
make test WHAT="./plugin/pkg/auth/authorizer/node ./plugin/pkg/admission/noderestriction ./plugin/pkg/admission/nodedeclaredfeatures"
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint
make test-integration WHAT=./test/integration/checkpoint
make verify
```

## Local cluster

```bash
FEATURE_GATES=ContainerCheckpointAPI=true \
RUNTIME_CONFIG=checkpoint.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

Also needed: a registry with HTTPS and basic authentication, and a `ClusterCheckpointStore` with `default: true` pointing at it. Nodes need a credential provider entry with push and pull rights for that registry.

## Scenarios

### 1. Capture and download (Story 1)

As a user with `edit` in namespace `demo`:

```bash
kubectl checkpoint counter -c app -n demo --name first
kubectl checkpoint download first -n demo -o first.tar
sha256sum first.tar
kubectl get containercheckpoint first -n demo -o jsonpath='{.status.archive.digest}'
```

Expect: phase `Completed`; equal digests; file mode 0600; the container's restart count unchanged; `/var/lib/kubelet/container-checkpoints/captures` empty. As a `view` user, `download` is forbidden.

### 2. Opt-out (Story 2)

```bash
kubectl annotate pod counter -n demo checkpoint.k8s.io/policy=never
kubectl checkpoint counter -c app -n demo                 # Failed, PolicyNever
kubectl checkpoint counter -c app -n demo --migrate       # Failed, PolicyNever
kubectl annotate pod counter -n demo checkpoint.k8s.io/policy-   # rejected
```

Expect: nothing written on the node or in the registry. The misspelt value still opts out.

### 3. Restore across namespaces (Story 3)

Create a Deployment in `match-prod` whose container restores `match-staging/warm`.

1. Before consent: Pods wait with `CheckpointUnavailable`. The message is identical when the name does not exist.
2. After adding `match-prod` to `allowedNamespaces`: all replicas start, each with a `Restored` event.
3. After removing it: running containers continue; a deleted Pod's replacement is refused, also on a node with a cached archive.
4. With a Pod that drops a capability the process holds: `RestoreFailed`, and `RestoreSettingsDiffer` names `capabilities`.

### 4. Forensic hold (Story 4)

```bash
kubectl checkpoint payments-api -c api -n payments --forensic --retain 400d --name ev1 --as responder
kubectl delete containercheckpoint ev1 -n payments --as payments-admin          # refused
kubectl delete containercheckpoints --all -n payments --as payments-admin       # refused
kubectl patch containercheckpoint ev1 -n payments --type merge \
  -p '{"metadata":{"finalizers":null}}' --as payments-admin                     # refused
```

Expect: also refused while the capture is still running. Deleting the namespace leaves it `Terminating` with a condition naming the hold. An operator's `/release` ends the hold and appears in the audit log.

### 5. Store diagnosis (Story 5)

Create stores with a wrong password, an untrusted certificate, an unknown host, a web page, `https://169.254.169.254`, and a redirect to a cluster Service.

Expect, within 60 seconds: `AuthFailed`, `CertificateInvalid`, `NameResolutionFailed`, `NotARegistry`, `EndpointNotAllowed`, `EndpointNotAllowed`. The internal targets log no connection. Correcting the password gives `Ready=True` without other changes.

### 6. Job preemption (Story 6)

Run a Job with `preemptionCheckpoint`, `podReplacementPolicy: Failed` and a 5-minute grace period, then evict its Pod. Expect: a completed `Migration` checkpoint, and a replacement that continues from the saved progress. With a 1-second grace period, eviction is not delayed and the replacement starts cold, with an event.

### 7. Import (Story 7)

Import a pushed archive by digest: `Completed`, `origin: Imported`. A reference to another repository gives `ReferenceNotAllowed`, with no request in the registry log. After deleting the object, the artifact is still in the registry.

### 8. Gate off (SC-013)

Restart with the gate off. The existing `/checkpoint` node endpoint works as before; new `restoreFrom` values are dropped; a stored Pod that has the field is refused with `RestoreFailed`, never cold-started.
