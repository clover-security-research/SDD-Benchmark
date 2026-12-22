# Alpha Interface Contracts

## Kubernetes API

Serve `checkpoint.k8s.io/v1alpha1` with the built-in resource conventions.

| Resource | Scope | Operations |
|---|---|---|
| `containercheckpoints` | Namespace | CRUD, list and watch. `status` for authorized writers. `restoregrants` for explicit source-side grant mutation. `archive` for authorized streaming. |
| `checkpointstores` | Namespace | CRUD, list and watch. `status` for reconciler readiness. |
| `clustercheckpointstores` | Cluster | Operator CRUD, list and watch. `status` for reconciler readiness. |

Capture input is `spec.source.pod.{name,container,uid}`, where uid is optional input and is pinned server-side. Import input is `spec.source.import.manifestDigest` with required `spec.storeName`. Capture can omit `spec.storeName` to select the namespace store named `default` or the configured cluster default, in that order. `spec.purpose`, `spec.ttlSecondsAfterFinished` and `spec.retainedThrough` follow the [data model](../data-model.md). Store specs expose `endpoint`, `repository`, `credentialSecretRef` and optional `trustConfigMapRef`. Cluster credential and trust references are operator-controlled. For default captures and restores, nodes use provisioned registry credentials. Default archive downloads use a distinct operator-provided pull credential. Namespace credentials are available to authorized operations through a scoped server path without granting arbitrary Secret reads.

`GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{namespace}/containercheckpoints/{name}/archive` requires `get` on `containercheckpoints/archive`. Return 200 with `application/octet-stream` for Completed, including a Completed record terminating during an active hold. Supply the authoritative SHA-256 byte digest in `X-Kubernetes-Checkpoint-Digest` and the known byte length. Return standard Kubernetes forbidden, not found, or conflict statuses before streaming where applicable. Partial or corrupted responses fail verification. Authorize via normal apiserver audit and do not redirect clients to the registry.

Dedicated source-side `update` on `containercheckpoints/restoregrants` controls grants. Same-namespace direct use requires the `restore` authorization verb on the named checkpoint. Cross-namespace templated use requires a live grant matching the admitted destination workload and does not confer archive access. Dedicated `use` on a namespaced store controls selection. Configured default-store use is implicit for otherwise authorized captures. Responder authority is checked separately for forensic create and hold extension. View reads metadata, edit adds ordinary checkpoint management, and admin adds namespace store management. The responder role grants cross-namespace Pod lookup, checkpoint create/read/update, forensic actions and archive retrieval. Only operators manage cluster stores. Nodes claim and report work through constrained operations that revalidate identity and assignment on every request.

Core container templates expose `restoreFrom.checkpointRef.{name,namespace}`. A base image remains required. For Alpha, regular and init containers support restore, including restartable init containers. Ephemeral containers are supported as running capture sources. The Job API adds optional `spec.checkpointOnPreemption.containerName`. Grant targets include built-in controllers with verified Pod ownership and templates. A controller may act on a reference only through the admitted workload instance. Gate-disabled updates preserve stored fields under the repository's compatibility conventions, and execution requires both gates.

The kubelet direct checkpoint endpoint retains existing authorization and honors Never when the new feature is operational. Use `checkpoint.k8s.io/policy: Never` on Pod metadata. Capture status reasons include PolicyNever, SourceNotFound, SourceReplaced, ContainerNotRunning, UnsupportedRuntime, ArchiveTooLarge and UploadFailed. Store readiness reasons include AuthFailed, PushDenied and ProbeTimeout, with stage, sanitized destination and optional HTTP status. Restore reports CheckpointNotReady, RestoreFailed and RestoreSettingsDiffer as specified. Status and Events exclude registry response bodies and sensitive archive data. Metrics cover result and duration for capture, restore and probe, and archive size distributions with bounded labels.

## CLI

```text
kubectl alpha checkpoint capture POD --container=NAME --name=CHECKPOINT [--store=STORE]
kubectl alpha checkpoint capture POD --container=NAME --name=CHECKPOINT --forensic [--retention=400d]
kubectl alpha checkpoint capture POD --container=NAME --name=CHECKPOINT --migration
kubectl alpha checkpoint download CHECKPOINT --output=PATH
```

Capture creates a namespaced resource and reports its name. Forensic and migration flags are mutually exclusive. Retention supports whole days and normal Go duration units, with the deadline resolved at request creation. Download writes to a private temporary file beside the destination, verifies the expected digest, publishes by atomic rename, and returns nonzero on any failure. Interrupted downloads restart from byte zero.

## Runtime and registry

The additive CRI per-container restore uses a verified local archive path, live sandbox ID and destination container/sandbox config. It returns a CREATED container ID on success for normal kubelet start. Capability absence, unsupported format, identity/security mismatch or unsafe source-bound resources fail closed. Runtime checks effective user, capabilities, profiles, mounts, devices, base image and kernel/runtime compatibility. It uses destination mounts, environment configuration and ServiceAccount projection, with previously copied memory subject to the [specification](../spec.md). This requires compatible destination runtime support.

Publish the raw runtime archive unchanged as one OCI blob, with a typed OCI manifest and distinct manifest digest. Import accepts compatible producer archives registered in this OCI envelope. Validate descriptor, format and bounded metadata before exposing Completed. Restore verifies the manifest and streamed blob, enforces the size limit and only hands a verified private file to CRI. Archive parsing stays bounded and avoids unpacking untrusted paths on the host. Store probes, uploads, token exchange, redirects, downloads and cleanup share operator destination controls.

## Component defaults

ContainerCheckpointAPI defaults off and depends on ContainerCheckpoint. Enable `checkpoint.k8s.io/v1alpha1` explicitly in apiserver runtime-config. Register matching kubelet and controller-manager settings for their respective operations. Default store selection and registry destination policy are operator configuration. Default probe interval and timeout are 60 s and 10 s. Default ordinary TTL and forensic retention are seven and 90 days. The default archive limit is 64 GiB. Restore defaults on when both gates are enabled. The kubelet checkpoint directory is configurable and uses its private checkpoint directory by default. Validate positive durations and sizes and absolute node-local paths.
