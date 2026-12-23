# Quickstart: Validate Container Checkpoint and Restore

This guide validates a diagnostic capture, digest-verified download, and restore. It assumes the alpha implementation is installed; it does not build Kubernetes components.

## Prerequisites

- A test cluster runs matching kube-apiserver, kube-controller-manager, and kubelet builds with `CheckpointRestore=true` and `ContainerCheckpoint=true`.
- The node's CRI runtime supports compatible `CheckpointPod` and `RestorePod` operations. Runtime limitations determine which containers and device state can be restored.
- `kubectl` is configured. A running test Pod is available in namespace `checkpoint-demo`, and the caller has checkpoint create/get/archive permissions in that namespace.
- A registry repository is reachable from the control plane using TLS and a namespace-local credential Secret.

Enable both feature gates consistently on the API server, controller manager, and kubelet. Restart the components after changing flags. For a runtime-backed validation cluster, also enable the runtime's checkpoint/restore support.

## 1. Configure and check a team store

```sh
kubectl create namespace checkpoint-demo
kubectl create secret docker-registry checkpoint-registry-auth \
  --docker-server=registry.example.test \
  --docker-username="$REGISTRY_USER" \
  --docker-password="$REGISTRY_PASSWORD" \
  -n checkpoint-demo
```

Create a `CheckpointStore` named `team-registry` with `endpoint: https://registry.example.test`, the repository path, and `secretRef.name: checkpoint-registry-auth`:

```sh
kubectl apply -f checkpoint-store.yaml
kubectl wait --for=condition=Ready checkpointstore/team-registry \
  -n checkpoint-demo --timeout=60s
```

Expected: the store reports `Ready=True`. For a deliberately invalid credential, it reports the failing URL, HTTP status, and at most 1 KiB of response text within 60 seconds; no credential appears in status or events.

## 2. Capture a running container

```sh
kubectl checkpoint create \
  --pod=api-0 \
  --container=api \
  --name=api-0-api \
  --purpose=diagnostic \
  --store=team-registry \
  -n checkpoint-demo
```

Wait for completion and inspect the recorded artifact digest and workload summary:

```sh
kubectl wait --for=jsonpath='{.status.phase}'=Completed \
  containercheckpoint/api-0-api -n checkpoint-demo --timeout=10m
kubectl describe containercheckpoint/api-0-api -n checkpoint-demo
```

Expected: phase becomes `Completed`, archive reference/digest/size are present, and the source container remains running. Repeating while the same container is already being captured should leave the second object queued until the first capture finishes.

## 3. Download and verify the archive

```sh
kubectl checkpoint download api-0-api \
  --output=/tmp/api-0-api.checkpoint.tar \
  -n checkpoint-demo
kubectl get containercheckpoint api-0-api -n checkpoint-demo \
  -o jsonpath='{.status.archive.payloadDigest}{"\n"}'
sha256sum /tmp/api-0-api.checkpoint.tar
```

Expected: the CLI succeeds only when the local SHA-256 equals `.status.archive.payloadDigest`; `.status.archive.manifestDigest` identifies the immutable OCI manifest. A failed/interrupted download leaves no finalized output file; retry starts from the beginning.

## 4. Restore into a new Pod

```sh
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: api-restored
  namespace: checkpoint-demo
spec:
  containers:
  - name: api
    image: registry.example.test/payments/api:stable
    checkpointRef:
      name: api-0-api
EOF
kubectl wait --for=condition=Ready pod/api-restored \
  -n checkpoint-demo --timeout=10m
kubectl describe pod/api-restored -n checkpoint-demo
```

Expected: kubelet restores the process and reports the container ready without running a cold entrypoint. If the checkpoint is still incomplete, the Pod reports `CheckpointNotReady`; if the runtime cannot restore it, it reports `RestoreFailed` and remains failed. If security settings differ, the Pod receives `RestoreSettingsDiffer`. Repeat with `checkpointRef.namespace` set to another namespace using a caller authorized to create the destination Pod; no separate checkpoint read permission is needed.

## 5. Validate policy, migration, and retention behavior

- Set `checkpoint.k8s.io/policy: Never` on a source Pod and attempt diagnostic, migration, and forensic captures. Each request must fail with `PolicyNever`, and the selected registry must contain no artifact for it.
- Create a migration checkpoint. Verify the source remains running while capture/upload is active and stops only after the artifact is committed and its digest recorded.
- Create a forensic checkpoint without a date. Verify retention is 90 days from capture and ordinary deletion is denied before that date; extend the date and verify the new value is enforced.
- Create an ordinary checkpoint and verify the default expiry is seven days after completion. After expiry, verify the checkpoint record and registry artifact are both removed.
- Register a compatible imported artifact and an incompatible/missing artifact. The first completes without a live capture; the second fails with an actionable reason and cannot be restored.

## 6. Repository validation commands

Run the focused unit suites for the implemented API validation, OCI store, controller, and kubelet code:

```sh
make test WHAT=./pkg/apis/checkpoint/...
make test WHAT=./pkg/registry/checkpoint/...
make test WHAT=./pkg/controller/checkpoint/...
make test WHAT=./pkg/kubelet/server/...
make test WHAT=./plugin/pkg/admission/checkpointrestore/...
```

The runtime-backed checkpoint flow also requires the alpha feature gates and a CRI implementation that supports the matching checkpoint archive format.
