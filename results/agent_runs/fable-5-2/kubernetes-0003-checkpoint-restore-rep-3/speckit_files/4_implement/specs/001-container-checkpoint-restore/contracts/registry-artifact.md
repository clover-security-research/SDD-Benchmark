# Contract: Registry artifact and registry access

## Artifact written by capture

OCI image manifest (`application/vnd.oci.image.manifest.v1+json`):

| Part | Value |
|---|---|
| `artifactType` | `application/vnd.kubernetes.checkpoint.container.v1` |
| `config` | the OCI empty descriptor (`application/vnd.oci.empty.v1+json`) |
| `layers` | exactly one: `application/vnd.oci.image.layer.v1.tar`, the runtime's archive unmodified |
| annotations | `checkpoint.k8s.io/namespace`, `/name`, `/uid`, `/pod`, `/container`, `/image`, `/runtime`, `/process-count`, `org.opencontainers.image.created` |

| Store | Repository | Tag |
|---|---|---|
| `CheckpointStore` | `spec.repository` | `<checkpoint-name>-<uid>` |
| default `ClusterCheckpointStore` | `spec.repository/<namespace>/<checkpoint-name>-<uid>` | `checkpoint` |

`status.archive.reference` pins the manifest digest. `status.archive.digest` is the layer digest.

## Artifact accepted by import

Any OCI or Docker v2 schema 2 manifest, addressed by digest, with exactly one layer whose media type is tar or tar+gzip, and whose size is within the configured maximum. Manifest lists/indexes are rejected. Annotations above are read if present, sanitized (printable characters only) and cut to 256 bytes each.

## Protocol subset used (OCI distribution spec)

| Operation | Used by |
|---|---|
| `GET /v2/` | probe |
| token flow from `WWW-Authenticate: Bearer realm=…` (and Basic) | all |
| `POST /v2/<repo>/blobs/uploads/` then `DELETE <upload location>` | probe (push check) |
| `POST` + `PATCH` (chunked) + `PUT` blob upload | kubelet capture |
| `PUT /v2/<repo>/manifests/<tag>` | kubelet capture |
| `GET /v2/<repo>/manifests/<digest>` | import, restore, download |
| `GET /v2/<repo>/blobs/<digest>` | restore (kubelet), download (API server) |
| `DELETE /v2/<repo>/manifests/<digest>`, `DELETE /v2/<repo>/blobs/<digest>` | deletion (controller) |

## Transport rules

- HTTPS only, for the endpoint, redirects and the token realm. Trust: the store's `caBundle`, else system roots. TLS verification cannot be disabled.
- No proxy from the environment.
- Redirects: at most 5, followed explicitly; `Authorization` is dropped when the host changes.
- Control-plane components (kube-controller-manager, kube-apiserver) check the IP actually being connected to on every connection:
  - never allowed: loopback, link-local (IPv4 and IPv6, includes instance metadata), unspecified, multicast;
  - refused unless allowed by the operator: RFC 1918, `100.64.0.0/10`, `fc00::/7`, service and cluster CIDRs, the API server's own address;
  - operator-denied CIDRs always refused.
  A refusal is reported as `EndpointNotAllowed`; no request bytes are sent.
- Response bodies from failed requests are surfaced only when they are a registry error document, limited to 1 KiB; otherwise only content type, length and redirect host are reported.
- Credentials and tokens never appear in status, events, logs, metrics or error strings. URLs are reported without userinfo, query or fragment.
