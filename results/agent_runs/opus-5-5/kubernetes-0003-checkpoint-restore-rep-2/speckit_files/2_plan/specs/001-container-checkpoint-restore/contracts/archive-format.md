# Contract: Checkpoint archive in an OCI registry

Rationale: [research R7, R8, R9](../research.md).

## Manifest (OCI image-spec v1.1)

```json
{
  "schemaVersion": 2,
  "mediaType": "application/vnd.oci.image.manifest.v1+json",
  "artifactType": "application/vnd.kubernetes.container-checkpoint.v1",
  "config": { "mediaType": "application/vnd.oci.empty.v1+json", "digest": "sha256:44136fa3…", "size": 2 },
  "layers": [
    { "mediaType": "application/vnd.kubernetes.container-checkpoint.layer.v1.tar",
      "digest": "sha256:<layer>", "size": 4294967296 }
  ],
  "annotations": {
    "org.opencontainers.image.created": "2027-01-10T12:00:00Z",
    "checkpoint.k8s.io/runtime": "containerd/2.1.0"
  }
}
```

Import also accepts layer media type `application/vnd.oci.image.layer.v1.tar` and a missing `artifactType` if the
config media type is `application/vnd.oci.empty.v1+json`. Anything else → `InvalidArchive`
(`manifest artifactType "application/vnd.oci.image.config.v1+json" is not a container checkpoint`).

## Layer content

The unmodified tar from CRI `CheckpointContainer`. Members read by Kubernetes (each capped at 1 MiB):
- `config.dump` — runtime/container metadata (image name, image ref, runtime).
- `spec.dump` — OCI runtime spec at checkpoint time; source of recorded security settings and mounts.
- `checkpoint/` — CRIU images; `pstree.img` entry count → `processCount` (best effort, 0 if unknown).

Tar entries with absolute paths, `..`, device nodes or links escaping the root → `InvalidArchive`. Kubernetes never
extracts the archive to disk except through the runtime.

## Locations

| Store | Repository | Tag |
|---|---|---|
| `CheckpointStore` | `<spec.repository>` | `<checkpoint-name>-<uid[0:8]>` |
| default / forensic `ClusterCheckpointStore` | `<spec.repository>/<namespace>/<checkpoint-name>` | `<uid[0:8]>` |

`status.archive.reference` = `<host>/<repository>@sha256:<manifest-digest>`; `status.archive.digest` = layer digest.

## Deletion

`DELETE /v2/<repo>/manifests/<manifest-digest>` with store credentials, only for `origin: Captured` and only if no
other `ContainerCheckpoint` has the same `archive.reference`. `405`/`UNSUPPORTED` → `ArchiveDeletionFailed` with the
registry message; retried with exponential backoff (max 10 min).
