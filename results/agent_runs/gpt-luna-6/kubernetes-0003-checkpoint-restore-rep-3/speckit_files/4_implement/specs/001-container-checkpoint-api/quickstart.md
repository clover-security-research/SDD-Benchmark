# Quickstart: Container Checkpoint API

This guide covers the implemented checkpoint API, store health, archive import/download, and lifecycle behavior. Capture dispatch to kubelet and restore handoff to CRI are not implemented in this tree yet, so the capture and restore walkthroughs below record the expected workflow and its current gaps.

## Prerequisites

- A Kubernetes cluster with the `ContainerCheckpoint` feature gate enabled in the apiserver, controller-manager, and kubelet. In this checkout the existing gate is Beta and default-on.
- A CRI runtime that implements compatible `CheckpointPod` and `RestorePod` operations.
- A reachable OCI registry and a registry credential Secret in the target namespace.
- A user authorized to manage checkpoints and inspect the selected store.
- `kubectl` built with the `checkpoint` command group.

## Configure and inspect a namespace store

Create a credential Secret using the registry's documented credential keys, then apply a namespace store:

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: CheckpointStore
metadata:
  name: team-archives
  namespace: checkpoint-demo
spec:
  registry: registry.example.test
  repository: teams/checkpoint-demo
  credentialSecretRef:
    name: registry-credentials
```

```sh
# Save the store YAML above as checkpoint-store.yaml.
kubectl create namespace checkpoint-demo
kubectl -n checkpoint-demo create secret generic registry-credentials \
  --from-file=.dockerconfigjson=/secure/path/config.json \
  --type=kubernetes.io/dockerconfigjson
kubectl apply -f checkpoint-store.yaml
kubectl -n checkpoint-demo get checkpointstores team-archives -w
```

Expected: the store reports `Ready=True` within 60 seconds. For a bad endpoint or credential, `Ready=False` identifies the failed address and response status with no more than 1 KiB of response detail.

## Capture and download

Start a running Pod in `checkpoint-demo`, then submit a checkpoint request:

```sh
kubectl checkpoint create match-server-before-rollout \
  --namespace checkpoint-demo \
  --pod match-server \
  --container server \
  --purpose capture \
  --store team-archives
kubectl -n checkpoint-demo get containercheckpoints match-server-before-rollout -w
kubectl checkpoint get match-server-before-rollout --namespace checkpoint-demo
kubectl checkpoint download match-server-before-rollout \
  --namespace checkpoint-demo --output ./match-server.checkpoint
sha256sum ./match-server.checkpoint
```

The API and `kubectl checkpoint create` command are present, but this checkout has no capture reconciler or kubelet archive handoff. The object therefore remains `Pending`; source validation, source continuity, archive creation, and the expected `Completed` status are not yet implemented. `kubectl checkpoint get` can inspect status, and `download` can retrieve a completed object when its archive is already present in the configured OCI store. It verifies SHA-256 before replacing the output file.

## Restore into a new Pod

Create a Pod with a restore reference. Keep destination volumes, environment, and service account settings in the destination Pod spec:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: match-server-restored
  namespace: checkpoint-demo
spec:
  containers:
  - name: server
    image: registry.example.test/match-server:v4
    restoreFrom:
      name: match-server-before-rollout
```

```sh
kubectl apply -f restored-pod.yaml
kubectl -n checkpoint-demo get pod match-server-restored -w
```

The `restoreFrom` API field is present and validated, but kubelet checkpoint lookup, CRI restore, and restore condition reporting are not implemented. Applying this Pod does not resume the checkpointed process in this checkout.

## Validate policy and forensic retention

The `checkpoint.k8s.io/policy: Never` capture guard and migration capture flow are not implemented yet, so do not use this walkthrough to verify that policy.

Completed forensic checkpoints receive a default 90-day retention deadline when capture time is present. Archive cleanup uses a finalizer and waits until retention expires before removing the archive. Forensic capture creation and responder-specific retention authorization still need implementation.

## Validate import

Register a compatible digest-pinned OCI checkpoint artifact with `kubectl checkpoint import`, then inspect its status. The import controller verifies the manifest type, archive size, and SHA-256 digest before setting `Completed`; malformed, unsupported, unavailable, and tampered archives set `Failed` without archive status. Restore from an imported checkpoint remains unavailable until kubelet restore support is implemented.
