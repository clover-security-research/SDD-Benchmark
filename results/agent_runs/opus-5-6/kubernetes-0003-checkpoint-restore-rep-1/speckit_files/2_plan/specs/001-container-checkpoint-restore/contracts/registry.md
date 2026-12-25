# Contract: Archive artifact and registry access

## Artifact written by a capture

```json
{
  "schemaVersion": 2,
  "mediaType": "application/vnd.oci.image.manifest.v1+json",
  "artifactType": "application/vnd.kubernetes.container.checkpoint.v1",
  "config": {"mediaType": "application/vnd.oci.empty.v1+json", "digest": "sha256:44136f...", "size": 2},
  "layers": [{"mediaType": "application/vnd.kubernetes.container.checkpoint.v1.tar", "digest": "sha256:...", "size": 3221225472}],
  "annotations": {"io.kubernetes.checkpoint.uid": "<checkpoint UID>"}
}
```

- Tag `checkpoint-<UID>`, so that registries which collect untagged manifests keep it. All access is by digest.
- Annotations contain no Pod, namespace or user names.
- Default store location: `<repository>/<namespace>`.

## Artifacts accepted by import

One image manifest of at most 4 MiB with exactly one layer: the media type above, or an OCI or Docker tar layer, plain or gzip. Indexes, several layers, foreign layers and other compression give `UnsupportedArchive`. The reference must equal the store's normalised endpoint and repository; for the default store, that includes the importing namespace's path.

## Client rules

These apply to every request from every component.

| Rule | Value |
|---|---|
| Scheme | HTTPS only on every hop, certificates verified; the store's CA bundle is added to the system roots for its endpoint and token service |
| Destination | Checked at connect time by the destination evaluator, on every new connection |
| Redirects | At most 3, followed by our code, not by `net/http` |
| Credentials | Sent only to the store's host and port, and to the token service named by its `WWW-Authenticate` challenge. Never to a redirect or upload location on another host |
| Token scope | Built from the store's repository and the needed actions; the scope suggested by the server is ignored |
| Environment proxy | Ignored |
| Non-blob response bodies | At most 4 MiB for manifests, 64 KiB for all others |
| Upload | `POST` a session, one streaming `PATCH`, `PUT` with digest, then the manifest |

## Probe

Each probe has 10 seconds in total. Steps, in order: resolve, connect, TLS, `GET /v2/`, token, then:

- **`CheckpointStore`**: `POST` an upload session and `DELETE` it. No blob or manifest is written. If the registry does not support cancelling, the empty session expires there.
- **`ClusterCheckpointStore`**: a pull-scoped request for the repository. Push is reported by `PushVerified` (research R6).

A response counts as a registry only if `GET /v2/` returns 200 or 401 with either `Docker-Distribution-Api-Version` or a well-formed challenge. Otherwise the reason is `NotARegistry`.

Probes run in a dedicated worker pool with jitter and at most five in flight per namespace, so slow stores cannot hold up other tenants.

## Messages

Format: `<step> failed: <METHOD> <URL> returned <status>: <CODE>: <message>`

- The URL has no query, fragment or user info.
- Code and message are included only from a well-formed registry or token-service error, as one line of printable characters.
- Any other body is described, not quoted: `returned text/html, which looks like a login page or proxy`.
- For `EndpointNotAllowed`, only the host name from the configuration or redirect is given, never the resolved address.
- At most 1 KiB.
