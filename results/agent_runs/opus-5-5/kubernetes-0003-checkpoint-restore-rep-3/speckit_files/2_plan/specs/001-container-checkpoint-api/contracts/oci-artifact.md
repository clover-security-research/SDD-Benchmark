# Contract: Checkpoint archive OCI artifact and registry interactions

## Manifest

```json
{
  "schemaVersion": 2,
  "mediaType": "application/vnd.oci.image.manifest.v1+json",
  "artifactType": "application/vnd.k8s.checkpoint.v1",
  "config": {
    "mediaType": "application/vnd.k8s.checkpoint.config.v1+json",
    "digest": "sha256:…", "size": 812
  },
  "layers": [{
    "mediaType": "application/vnd.k8s.checkpoint.archive.v1.tar",
    "digest": "sha256:<archive digest = status.archive.digest>",
    "size": 3221225472
  }],
  "annotations": {
    "org.opencontainers.image.created": "2026-12-13T10:00:04Z",
    "io.k8s.checkpoint.runtime": "containerd 2.1.0",
    "io.k8s.checkpoint.image": "ghcr.io/acme/api:1.4.2"
  }
}
```

No namespace, Pod name, or UID appears in annotations of artifacts written to namespace stores beyond what the tag already encodes.

## Config blob (informational; never trusted for authorization)

```json
{"image":"…","imageID":"…@sha256:…","runtime":"containerd 2.1.0","processCount":3,"captureTime":"…","kubernetesVersion":"v1.39.0"}
```

## Layer

The runtime's checkpoint archive unchanged (tar). Expected entries used by the node inspector: `config.dump`, `spec.dump`, `checkpoint/` (CRIU images; `core-*.img` counted for processCount), optional `rootfs-diff.tar`, `deleted.files`, `container.log`, `stats-dump`. Missing `spec.dump`/`config.dump` → `InvalidArchive`.

## Import acceptance (controller)

- Manifest media type must be OCI image manifest; `artifactType` (or config media type) must be `application/vnd.k8s.checkpoint.v1`; exactly one layer of the archive media type → else `UnknownMediaType`.
- Layer size ≤ `maxArchiveSizeBytes` → else `ArchiveTooLarge`.
- Controller streams the layer once to validate it is a tar containing `spec.dump` and `config.dump` (reads only headers + those two files, discards the rest) → else `InvalidArchive`; fills `summary` from those files (not from config blob).
- Tag references resolved once; `status.archive.reference` stores `@sha256:` form.

## Registry operations and identities

| Actor | Operation | Store | Credentials |
|---|---|---|---|
| kubelet | push blob + config + manifest | namespace store | store Secret (via node authorizer) |
| kubelet | push | default store | kubelet image credential provider/keyring for the store host |
| kubelet | pull blob (restore) | either | same as above |
| KCM prober | ping, token, upload-session open/close | both | store Secret |
| KCM | manifest GET + blob GET (import) | namespace store | store Secret |
| KCM | manifest DELETE (archive cleanup) | both | store Secret |
| kube-apiserver | blob GET (download) | both | store Secret |

All HTTP via `pkg/checkpoint/destination` guarded transport: HTTPS only, CA bundle or system roots, per-request timeout (10 s probe; idle-read timeout 60 s for transfers), ≤ 5 redirects, each redirect target re-checked, `Authorization` stripped on host change except to the token realm advertised by the registry.

## Tags / paths

- Default store: `<endpoint-host>/<repository>/<namespace>/<checkpoint-name>:<uid>`
- Namespace store: `<endpoint-host>/<repository>:<namespace>.<checkpoint-name>.<uid-prefix-8>` (truncated to 128 chars)
