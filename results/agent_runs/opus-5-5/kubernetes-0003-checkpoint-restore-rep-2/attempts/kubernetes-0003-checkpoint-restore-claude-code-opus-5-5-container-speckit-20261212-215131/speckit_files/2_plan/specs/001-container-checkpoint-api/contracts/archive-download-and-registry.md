# Contract: Archive download subresource and registry protocol

## `GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints/{name}/archive`

`rest.Connecter` in `pkg/registry/checkpoint/containercheckpoint/storage/archive.go`. Admission (CONNECT) runs first, see [authorization.md](./authorization.md).

**Response 200**

| Header | Value |
|---|---|
| `Content-Type` | `application/vnd.k8s.checkpoint.v1.tar` |
| `Content-Length` | `status.archive.sizeBytes` |
| `Digest` | `sha-256=<base64 of layer digest>` |
| `X-Checkpoint-Digest` | `status.archive.digest` |

The body is the raw archive tar streamed from the store. kube-apiserver hashes it while streaming. On a mismatch it aborts the stream (the connection is reset before the final chunk) and logs `checkpoint <ns>/<n>: store returned digest X, expected Y`.

**Errors** (as `metav1.Status`, before any body bytes are sent)

| Code | Reason | When |
|---|---|---|
| 403 | Forbidden | RBAC/admission |
| 404 | NotFound | checkpoint missing |
| 409 | Conflict | not `Completed` |
| 502 | `StoreError` (InternalError details) | store returned an error. The message contains the URL, status and ≤ 1 KiB redacted body |
| 502 | `DestinationNotAllowed` | egress policy denied the store or a redirect hop. The address is named and no body is included |
| 504 | Timeout | store idle beyond `downloadIdleTimeout` |

## OCI Distribution operations (`pkg/checkpoint/registry`)

All requests go through `pkg/checkpoint/egress` (HTTPS only, dial-time IP policy, redirect re-check, no cross-host `Authorization`).

| Operation | Requests | Used by |
|---|---|---|
| Ping/auth | `GET /v2/` → 401 `WWW-Authenticate` → token GET at `realm` (policy-checked) or Basic | all |
| Probe push permission | `POST /v2/<repo>/blobs/uploads/` → 202 `Location` → `DELETE <Location>` | KCM store controller |
| Push | `POST` upload → `PATCH` chunks → `PUT ?digest=` (layer, then empty config) → `PUT /v2/<repo>/manifests/<uid>` → `HEAD` manifest | kubelet |
| Pull | `GET /v2/<repo>/manifests/<ref>` → `GET /v2/<repo>/blobs/<digest>` (Range-resumable internally) | kubelet (restore), apiserver (download), KCM (import inspect) |
| Delete | `DELETE /v2/<repo>/manifests/<digest>`; 202/404 = success; 405 (`UNSUPPORTED`) = recorded in `ArchiveDeletionFailed` with an operator hint | KCM |

Probe reason mapping:

| Observation | Reason |
|---|---|
| Secret missing/wrong type/no host entry | `InvalidCredentialsSecret` |
| Endpoint not HTTPS / malformed | `InvalidEndpoint` |
| Policy denied (any hop) | `DestinationNotAllowed` |
| DNS/connect refused | `Unreachable` |
| x509 / handshake | `TLSError` |
| 10s exceeded | `Timeout` |
| 401 after credentials | `AuthFailed` |
| 403/404 `DENIED`/`NAME_UNKNOWN` on upload POST | `PushDenied` |
| 202 on upload POST | `Ready` |

Message format (FR-023): `<reason>: <METHOD> <url> returned HTTP <status>: <body ≤1 KiB, redacted>`.
