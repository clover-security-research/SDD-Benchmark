# Contract: Registry artifacts and outbound connections

## Artifact

```json
{
  "schemaVersion": 2,
  "mediaType": "application/vnd.oci.image.manifest.v1+json",
  "artifactType": "application/vnd.k8s.container.checkpoint.v1",
  "config": {"mediaType": "application/vnd.oci.empty.v1+json", "digest": "sha256:44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a", "size": 2},
  "layers": [{"mediaType": "application/vnd.k8s.container.checkpoint.v1.tar", "digest": "sha256:…", "size": 0}],
  "annotations": {"checkpoint.k8s.io/uid": "<ContainerCheckpoint UID>"}
}
```

| Store | Repository | Tag |
|---|---|---|
| `CheckpointStore` | `<spec.repository>` | checkpoint UID |
| `ClusterCheckpointStore` | `<spec.repository>/<namespace>/<namespace UID>` | checkpoint UID |

Tags help clean-up only. Every read uses digests. Namespace, Pod and user names are not written to manifests.

## Accepted imports

- Reference host equals the store endpoint, and its repository equals `spec.repository` or is below it on a `/` boundary. For the default store it must be within the namespace's own repository. This is checked before credentials are read.
- An OCI image manifest (not an index), ≤ 4 MiB, whose bytes match the pinned digest, with exactly one layer.
- Layer type: the type above, or `application/vnd.oci.image.layer.v1.tar`, optionally `+gzip`.
- Content: contains `config.dump`, `spec.dump` and a `checkpoint/` directory. Otherwise `NotACheckpointArchive`.
- Size limits apply to stored bytes and to decompressed bytes.

Pushing an archive made with `crictl checkpoint` is shown in [quickstart.md](../quickstart.md).

## Registry operations

| Use | Requests |
|---|---|
| Probe | `GET /v2/`, token, `POST …/blobs/uploads/`, `DELETE` of that upload |
| Push | `POST`, `PATCH` (stream), `PUT ?digest=`, then manifest `PUT` |
| Pull, download, import | Manifest `GET` by digest, blob `GET` |
| Delete | Manifest `DELETE` by digest |

The token `realm` must be HTTPS and is honoured only in a challenge from the endpoint itself, not from a redirect target.

## Connection rules

Applied at connect time to every hop: probe, token, redirect, push, pull, delete.

| Class | Tenant store | Cluster store endpoint host | Operator CIDR |
|---|---|---|---|
| Loopback, link-local, metadata, multicast, unspecified | deny | deny | deny |
| Private, ULA, CGNAT, other special-purpose | deny | allow | allow |
| Cluster networks (Node, Pod, Service, control plane) | deny | allow | allow |
| Other public addresses | allow | allow | allow |

HTTPS with verification always; at most 5 redirects; `Authorization` dropped when the host or port changes; environment proxies ignored.

## What may reach users

Step name, scheme, host, path, HTTP status, time, our own reason and hint, and registry error codes on the OCI fixed list (`UNAUTHORIZED`, `DENIED`, `NAME_UNKNOWN`, …). Never bodies, headers, query strings or credentials. Redirect targets are reported by host only.

## Policy ConfigMap `kube-system/container-checkpoint-policy`

Internal contract between components, key `policy.json`:

```json
{"version": 1, "maxArchiveSizeBytes": 68719476736, "allowedCIDRs": ["10.20.0.0/16"], "clusterCIDRs": ["203.0.113.0/24"]}
```

Owned by the store controller; manual edits are overwritten. Consumers fail closed if it is missing, invalid or of an unknown version.
