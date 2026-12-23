# Quickstart: Validate Container Checkpoint & Restore

This guide validates a completed implementation. It is a plan artifact; commands are not run during planning.

## Prerequisites

- A test cluster built from the implementation with `ContainerCheckpointRestore=true` on the API server, controller manager, and kubelets, and `ContainerCheckpoint=true` on kubelets.
- Kube-apiserver started with `--runtime-config=checkpoint.k8s.io/v1alpha1=true`.
- Linux nodes with a CRI runtime that implements compatible `CheckpointPod` and `RestorePod` behavior.
- A TLS-enabled OCI registry reachable by the control plane, a namespace store Secret, and a test workload whose process state is supported by the selected runtime.
- `kubectl` built with the `checkpoint` command.

Use a disposable namespace and non-sensitive workload. Checkpoint archives can contain process memory and open file data. Review the object fields and state semantics in [data-model.md](data-model.md) and [contracts/api-contract.md](contracts/api-contract.md).

## Configure a store and verify readiness

Create a namespace registry Secret using the format supported by the implementation, then apply the [CheckpointStore example](contracts/checkpoint-store.yaml), adjusting namespace and registry endpoint.

```sh
kubectl apply -f contracts/checkpoint-store.yaml
kubectl get checkpointstores -n payments
kubectl wait --for=condition=Ready checkpointstore/team-archives -n payments --timeout=90s
```

Expected: the store becomes Ready after its initial probe. With an invalid credential or endpoint, it becomes NotReady within the configured interval and reports destination, response status, and a bounded sanitized excerpt. Its status and Events contain no credential data.

## Capture, observe progress, and download

Start a supported workload in the same namespace and request a diagnostic capture:

```sh
kubectl checkpoint create match-server-warm \
  --pod=match-server-0 --container=server \
  --purpose=Diagnostic --store=team-archives \
  --namespace=payments --wait
kubectl get containercheckpoint match-server-warm -n payments -o yaml
kubectl checkpoint download match-server-warm --namespace=payments --output=/tmp/match-server.tar
sha256sum /tmp/match-server.tar
```

Expected: the object progresses through capture/upload to Ready and reports source node/time, archive reference, digest, size, image and runtime summary. The digest of the downloaded bytes matches `.status.archive.digest`. The source process remains running. Users without checkpoint view permission cannot inspect or download the artifact.

## Restore into a new Pod

After the checkpoint created in the previous section is Ready and unexpired, apply the [restoring Pod example](contracts/restoring-pod.yaml). The [checkpoint manifest](contracts/container-checkpoint.yaml) shows the equivalent declarative request.

```sh
kubectl apply -f contracts/restoring-pod.yaml
kubectl get pod match-server-restored -n payments -w
```

Expected: the kubelet stages and verifies the archive, calls CRI restore, and reports the restored container as ready without executing the image entrypoint. A Pending/Failed/deleted checkpoint, corrupt digest, or incompatible runtime produces a specific waiting/failure reason and no cold-start fallback. Compare process-defining fields, especially environment, against the captured container; the current CRI restore contract requires compatible captured process settings.

## Import an existing archive

Register a compatible archive reference and digest in a `ContainerCheckpoint` import request, then wait for Ready and use the same Pod restore flow.

```sh
kubectl checkpoint import imported-warm-state \
  --store=team-archives --archive=https://registry.example.com/team/app-checkpoints@sha256:<manifest-digest> \
  --digest=sha256:<digest> --namespace=payments --wait
kubectl get containercheckpoint imported-warm-state -n payments -o yaml
```

Expected: import records verified archive metadata without calling CRI capture. An unreadable or incompatible archive reports a failure and cannot trigger image-entrypoint startup.

## Verify policy, migration, and retention behavior

1. Add `checkpoint.k8s.io/policy: Never` to a test Pod and request diagnostic, migration, and forensic captures as a normal editor and responder. Each request must fail with the policy-specific reason and no archive reference.
2. Request a migration capture for an allowed workload while making registry upload fail. Confirm the source remains running and the checkpoint is Failed. Repeat with a usable store; the source may stop only after the checkpoint reaches Ready.
3. Create a forensic checkpoint and attempt deletion before `retentionUntil`. Confirm deletion is held and the artifact remains downloadable by an authorized viewer. After retention expires and deletion is requested, confirm the archive is removed before the object disappears.
4. Create a checkpoint with a store probe failure and inspect object status, Events, and audit records. Confirm the diagnostic excerpt is no more than 1 KiB and contains no auth material.

## Repository validation targets

After implementation, run focused package and integration tests for the new API validation/storage, checkpoint controllers/archive client, kubelet runtime flow, kubectl command, RBAC bootstrap policy, and API integration. The end-to-end validation must use a CRI runtime capable of capturing and restoring a supported workload; fake-CRI tests alone do not validate runtime compatibility or restore latency.

