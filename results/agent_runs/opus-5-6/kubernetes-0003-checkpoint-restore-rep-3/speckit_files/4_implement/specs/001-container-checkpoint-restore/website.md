# Text for kubernetes/website

Draft for the documentation change, which belongs in a separate repository. Suggested place: `docs/concepts/workloads/pods/container-checkpoints.md`, plus an entry for the `ContainerCheckpointAPI` feature gate.

## Archives contain secrets

A checkpoint archive contains the memory of every process in the container, including any passwords, keys and tokens held there. Therefore:

- Being able to download archives is equivalent to reading those secrets. `edit` and `admin` can do so in their namespaces. `view` cannot.
- The ClusterRole `checkpoint-responder` can capture any container that has not opted out and download the archive. Granting it is equivalent to granting access to the secrets in the memory of all of those containers. No binding exists by default.
- Listing a namespace in `spec.allowedRestoreNamespaces` shares the memory with everyone who can run Pods in it. Removing the namespace later stops further restores only.
- Everyone with access to the registry can read the archives. Limit that access, and have the registry encrypt its storage.

## Opting out

```yaml
metadata:
  annotations:
    checkpoint.k8s.io/policy: Never
```

The annotation forbids every capture through this API, for every purpose. It cannot be removed from a Pod, only from the template of its workload.

**Operators should set it on system Pods** that hold cluster credentials, such as CNI and CSI drivers, key management plugins and anything in `kube-system`. Nothing is opted out by default.

The annotation does not cover the older kubelet endpoint. **Do not grant `nodes/checkpoint`** to users, because it captures any container on a node, regardless of the annotation.

## Restoring

Every container restored from the same checkpoint starts with the same memory. That includes the state of random number generators, session keys, unique identifiers and leases. Replicas can therefore generate the same "random" values. Capture before the application creates such state, or have it start afresh after a restore.

The settings of the restoring Pod are the limit. If the archive requires more, the container does not start. The environment is part of the captured memory, so different variables in the Pod have no effect. The Event `RestoreSettingsDiffer` names them.

## Registries

The control plane and nodes only connect to registries over HTTPS. Private addresses, and those of the cluster itself, are refused unless the operator allows them:

```
kube-controller-manager --checkpoint-allowed-destinations=10.20.0.0/24
```

Allow the smallest range that contains the registry, as all tenants can name it in a CheckpointStore. Loopback, link-local and metadata addresses are always refused.

`HTTP_PROXY` and `HTTPS_PROXY` are ignored, because the real destination could not be checked. Clusters that only reach their registry through a proxy are not supported.

## Audit

Captures, changes and deletions are normal API requests. To record who downloaded an archive, the audit policy needs a rule, before any that drops requests to read:

```yaml
- level: Metadata
  resources:
  - group: checkpoint.k8s.io
    resources: ["containercheckpoints", "containercheckpoints/archive"]
```

## Turning the feature off

With the `ContainerCheckpointAPI` gate off, the API is not served. **Forensic holds are neither enforced nor expired** in the meantime. The objects and archives remain, and the holds apply again once the gate is on. The registry has to protect the archives until then, so do not turn the gate off while evidence is held.

Existing workloads with `restoreFrom` can still be read and updated. New uses are dropped.
