# Draft: Checkpointing and restoring containers

Draft for the website repository. It covers what users and operators have to know beyond the API reference.

**Feature state**: Kubernetes v1.39, alpha, off by default. Linux nodes only.

## Before you begin

Enable the feature gate `ContainerCheckpointAPI` on every component, and the API with
`--runtime-config=checkpoint.k8s.io/v1alpha1=true` on the API server. Nodes need CRIU 3.16 or later and a runtime that
supports it:

| Runtime | Capture | Restore |
|---|---|---|
| containerd 2.0 | Yes | No |
| containerd 2.1 to 2.3 | Yes | Yes, through a deprecated interface |
| containerd after 2.3 | Yes | Only once it implements the CRI call `RestoreContainer` |
| CRI-O with CRIU support enabled | Yes | Yes |

Restore on the runtime that made the archive. Restoring a containerd archive on CRI-O, or the other way round, may fail,
because they record the image differently. A failure is reported on the Pod; the container is never started from its
image instead.

Nodes that support the feature declare `ContainerCheckpointAPI` in `status.declaredFeatures`. Pods with `restoreFrom`
are scheduled only to these.

## Setting up the default store

Archives are kept in an OCI registry. A `ClusterCheckpointStore` with `spec.default: true` is used when a checkpoint names
no store, and always for forensic ones. It needs two credentials:

- For the control plane, a Secret of type `kubernetes.io/dockerconfigjson`, named in `spec.secretRef`.
- For nodes, a file of the same format, named in `checkpointRestore.defaultStoreCredentialsFile` of the kubelet
  configuration. Make it readable by root only. It is read on every use, so it can be rotated in place.

**Use an identity that image pulls do not use.** An archive is an ordinary artifact in the registry. If the credentials with
which nodes pull images can read the checkpoint repository, a Pod can name another team's archive as its image, and
Kubernetes cannot detect that. Check this in particular where nodes get registry access from one cloud identity.

**Protect the repository from deletion outside of Kubernetes.** A forensic hold keeps users of the cluster from deleting
a checkpoint. It has no effect on somebody who can delete artifacts in the registry, or on the registry's own retention
rules. For evidence, use the registry's immutability or retention lock, for longer than the longest hold. Archives of
expired checkpoints then remain until the lock ends, which their conditions report.

All nodes share one credential for the default store. Separation between namespaces there relies on the kubelet.

## Stores of a namespace

Namespace admins can create a `CheckpointStore` for their own registry. Its `Ready` condition gives one reason for what is
wrong. Registries on private or cluster-internal addresses are refused unless the operator allows them with
`--checkpoint-allowed-registry-hosts` or `--checkpoint-allowed-registry-cidrs` on the controller manager. Loopback and
link-local addresses, such as a cloud's metadata service, are always refused.

## What an archive contains

An archive has the **complete memory** of the container. Treat it like the most sensitive data that the process ever
handled:

- Environment variables, Secrets that were read, TLS keys and access tokens are in it in plain text. The token of a
  service account stays valid until it expires.
- Every replica restored from one archive continues with the same state. Random number generators that were seeded before
  the capture produce the same values, and session IDs, nonces or unique IDs derived from them repeat. Reseed after a
  restore, or capture before any secret or seed is created.
- Open connections of the original do not survive. Applications must reconnect.

`view` does not include downloading archives. `edit` does, in the same way as it includes `kubectl exec`.

### Opting out

Set the annotation `checkpoint.k8s.io/policy: Never` on a Pod to prevent all captures through this API, forensic ones
included. It cannot be removed from an existing Pod. Any value means `Never`.

Cluster admins can still use the kubelet's checkpoint endpoint or the runtime directly. Whoever can edit a workload can
create new Pods without the annotation. To make it mandatory, enforce it with a `ValidatingAdmissionPolicy`.

## Restoring

Declare in the Pod the settings that the archive needs. If the user, capabilities, seccomp, AppArmor or SELinux settings,
namespaces, devices or mounts differ, the restore fails and the event `RestoreSettingsDiffer` lists all differences. An
archive never gets more privileges than its Pod.

A checkpoint is found by name. Whoever owns it can delete it and create another of the same name, so share checkpoints
only between namespaces that trust each other. A namespace that is taken off `allowedRestoreNamespaces` cannot restore
any more, not even where the archive is cached. Containers that already run are not stopped, but they cannot restart.

## Moving a Job after a disruption

With `spec.checkpointOnDisruption`, a Job captures the named container when its Pod is evicted, and the replacement
continues from there.

- **The whole Pod is stopped**, sidecars included, as soon as the capture is safe. The same is true for
  `kubectl checkpoint --migrate`. Only the named container is restored; the others start from their images.
- **Set `terminationGracePeriodSeconds` to the time that a capture and upload take**, with some reserve. The default of 30
  seconds is rarely enough. The API server warns below 60 seconds. When the time runs out, the container is stopped, and
  the replacement starts from the beginning.
- Files in the Pod's volumes are not part of the archive. Keep data that must survive in a persistent volume.
- A failed capture never blocks the Job, and does not count as a failure of the Job.

## Importing archives

An archive that is already in a registry can be imported by digest, within the part of the store that belongs to the
namespace. Kubernetes never deletes imported archives.

An import runs code that no image policy has inspected. To forbid it:

```yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: no-checkpoint-imports
spec:
  matchConstraints:
    resourceRules:
    - apiGroups: ["checkpoint.k8s.io"]
      apiVersions: ["v1alpha1"]
      operations: ["CREATE"]
      resources: ["containercheckpoints"]
  validations:
  - expression: "!has(object.spec.source.import)"
    message: "importing checkpoints is not allowed in this cluster"
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: no-checkpoint-imports
spec:
  policyName: no-checkpoint-imports
  validationActions: ["Deny"]
```

For a container with a seccomp profile, imports can be restored only by runtimes with the CRI call `RestoreContainer`. With
others, the filter in the archive cannot be verified, and the restore is refused.

## Upgrading and rolling back

- Turning the gate off keeps all objects. New uses of `restoreFrom` and `checkpointOnDisruption` are rejected. ReplicaSets
  whose template uses `restoreFrom` create no Pods until the gate is back on, rather than Pods that start from the
  beginning. Archives are not deleted while the gate is off.
- **Drain a node before downgrading its kubelet below v1.39.** An older kubelet does not know `restoreFrom` and would start
  the container from its image.

## Accepted risks

- CRIU runs with privileges on the node and parses the archive. Checks before the restore reduce what a manipulated
  archive can do, but do not remove the exposure. Consider forbidding imports.
- Cluster admins can capture Pods that opted out, as described above.
- The repository of the default store is separated by namespace in the kubelet and the control plane, not by the registry.
- If a namespace is deleted while its own registry cannot be reached, its archives stay there after 24 hours of attempts.
  The event `ArchiveOrphaned` names them.
