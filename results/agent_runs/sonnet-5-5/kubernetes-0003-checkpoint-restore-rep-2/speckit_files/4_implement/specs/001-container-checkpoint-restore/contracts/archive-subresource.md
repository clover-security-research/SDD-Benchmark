# Contract: archive download

`GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints/{name}/archive`

| Aspect | Contract |
|---|---|
| Success | `200`, `Content-Type: application/octet-stream`, `Content-Length` = recorded size, header `Docker-Content-Digest: sha256:...` (recorded digest), body streamed from the registry, never buffered |
| Not Completed | `409 Conflict`, message names the current phase |
| Not found / deleting hold | `404` |
| Unauthorized | `403`. `view` always gets this |
| Mid-stream digest mismatch | Connection aborted (RST/trailer-less close) and a server-side error event/audit annotation. Client sees a truncated body or reset, never a clean end |
| Ranges | Not supported in Alpha (spec Assumptions) |

## Authorization (both must hold unless noted)

1. RBAC: `get` on `containercheckpoints/archive` in the namespace (granted by `edit`, `admin`, and cluster-wide by `checkpoint-responder`).
2. In-handler: the caller is authorized to `get secrets` in the namespace, **or** is authorized for `get containercheckpoints/archive` cluster-wide (the responder path).

Audit: Metadata level; annotations `checkpoint.k8s.io/uid`, `checkpoint.k8s.io/digest`, `checkpoint.k8s.io/bytes-sent`.

## Credentials

The apiserver reads the store's `credentialsRef` Secret with its own privileged client and never returns it. Callers need no store credentials (Story 6 scenario 3).

## Client verification

`kubectl checkpoint download` writes to `<out>.partial`, computes sha256, compares with `status.archive.digest` (and the header), renames to the final name only on a match, and deletes the partial file on mismatch with `digest mismatch: expected X, got Y`.

## Implementation notes

- `archive` is in the long-running subresource set (`pkg/controlplane/apiserver/config.go`), otherwise the 60 s request timeout cuts large downloads.
- A storage handler cannot raise the audit level. Operators need an audit policy rule at `Metadata` level for group `checkpoint.k8s.io`, resource `containercheckpoints/archive`. The handler sets the `checkpoint.k8s.io/{uid,digest,bytes-sent}` annotations itself.
- The last 32 KiB chunk is held back until the digest verifies, so a corrupt archive can never look like a complete one to the client.
