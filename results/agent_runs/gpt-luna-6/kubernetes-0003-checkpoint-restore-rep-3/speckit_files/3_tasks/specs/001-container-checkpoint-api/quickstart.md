# Quickstart: Container Checkpoint API

This guide validates capture, digest-checked download, restore, and store diagnostics after the alpha API is implemented.

## Prerequisites

- A Linux Kubernetes cluster with the `ContainerCheckpoint` feature gate enabled in the apiserver, controller-manager, and kubelet.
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

Start a running Pod in `checkpoint-demo`, then request a checkpoint:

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

Expected: the source container remains running; the checkpoint reaches `Completed` with capture time, archive reference, digest, size, and summary. The downloaded file's SHA-256 equals the digest in status. If digest verification fails, the command exits with an actionable error and removes its partial output.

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

Expected: the restored container resumes the captured process. A pending checkpoint yields waiting reason `CheckpointNotReady`. An incompatible runtime or archive yields `RestoreFailed` and does not start the image entry point. A compatible security-setting difference is reported as `RestoreSettingsDiffer` while restore proceeds.

## Validate policy and forensic retention

For an opt-out check, label a test Pod with `checkpoint.k8s.io/policy: Never` and request a normal or migration checkpoint. Expected: failure reason `PolicyNever`, no archive reference, and no registry artifact.

For a forensic retention check, request `--purpose forensic`, inspect the resulting `retentionUntil`, and attempt deletion before that time. Expected: deletion is rejected and the archive remains. After the retention date, an authorized responder may delete it; the archive is removed from the selected store.

## Validate import

Register a compatible digest-pinned artifact with `kubectl checkpoint import`, then inspect its status and restore a Pod using its `restoreFrom` reference. Expected: a valid artifact reaches `Completed` with digest, size, and summary; an invalid or unsupported archive reaches `Failed` with a specific condition and cannot be restored.
