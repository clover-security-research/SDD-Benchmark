# Contract: Remote read (peer cluster)

**Feature**: [spec.md](../spec.md) | **Research**: [research.md §13](../research.md) | **API**: [sharing-api.md](./sharing-api.md)

Phase F only (User Story 7, P3). Gated by the separate alpha feature gate `SecretSharingRemote`, which requires `SecretSharingAPI`. Not reachable with the phase A–E gate set.

## Purpose

A consuming cluster's controller reads the rendered key set for one import from the owning cluster, so a remote `SecretImport` can be kept current (FR-015, FR-034).

## Endpoint

```text
POST https://<peer apiserver>/apis/sharing.k8s.io/v1alpha1/namespaces/{exportNamespace}/secretexports/{exportName}/render
```

Request body:

```json
{ "consumerNamespace": "checkout", "keyMapping": [ { "from": "tls.key", "to": "private-key" } ] }
```

- Subresource `render` on `secretexports`. Served by the peer's kube-apiserver. Read-only in effect; `POST` is used because the body carries the consumer's `keyMapping` (see decision note).
- `consumerNamespace` names the namespace on the calling cluster that is asking to consume.
- The caller **does not** send a cluster identity. Identity comes from the TLS client certificate (research §13, FR-032).
- Transport: HTTPS only, certificate verification on. The consumer cannot disable it (FR-017).
- Redirects: up to three hops (FR-016). Each hop keeps TLS verification. Redirect targets are not trusted for identity; the client certificate is re-presented on each hop.

## Authorization (peer side)

The request is allowed only if all of the following hold:

1. The client certificate maps, through operator-configured trust, to a cluster ID `C`.
2. The export lists `C` in `spec.consumers.peers`.
3. The `consumerNamespace` is listed for `C` in that peer grant.
4. The export exists and its source Secret exists.

Any other case is denied. The response does not reveal values, and it does not reveal which check failed beyond what FR-031 allows.

| Outcome | HTTP | Body |
|---|---|---|
| Allowed | 200 | Rendered object (below) |
| Authenticated, not allowed | 403 | `{"reason": "NotAConsumer", "message": "access denied for namespace <consumerNamespace>"}` |
| Export missing | 404 | `{"reason": "NotFound", "message": "export <ns>/<name> not found"}` |
| Certificate not mapped to a cluster | 401 | Standard Kubernetes Unauthorized status |

The 403 message is the one that User Story 7, scenario 2 asks for ("access was denied for that namespace").

## Allowed response

```json
{
  "kind": "SecretRender",
  "apiVersion": "sharing.k8s.io/v1alpha1",
  "clusterIdentity": "<peer cluster ID>",
  "resourceVersion": "<source Secret resourceVersion>",
  "type": "<source Secret type>",
  "as": "Secret | ConfigMap",
  "data": { "<key>": "<base64 for Secret; text for ConfigMap>" }
}
```

- `data` is the same rendered key set a local import in `consumerNamespace` would receive (FR-034): owner filter applied first, then the `keyMapping` from the request body. The peer applies both, using the same render function as the local controller.
- `clusterIdentity` must equal the configured identity for the peer. A mismatch makes the import fail with `RemoteUnavailable` naming the identity mismatch (Edge Cases).

## Caller-side handling

| Condition | Import status |
|---|---|
| Non-2xx response | `Synced=False`, reason `RemoteUnavailable`, message includes HTTP status and first 512 bytes of the body (FR-033) |
| Connection or TLS error | `Synced=False`, reason `RemoteUnavailable`, message names the error type (FR-033) |
| `clusterIdentity` mismatch | `Synced=False`, reason `RemoteUnavailable`, message names the identity mismatch |
| 403 with `NotAConsumer` | `Synced=False`, reason `RemoteUnavailable`, message says access denied for that namespace |
| Success | Write local copy, `Synced=True`, `sourceResourceVersion` from response |

Last synced values stay in place on every failure (User Story 7, scenario 5).

## Decision note: method

The rendered output depends on the consumer's `keyMapping`, so the request must carry it. That makes the endpoint a `POST` with a body, which is acceptable for a subresource that does not mutate state, and it keeps the render function in one place. Alternative rejected: the caller fetches the full key set and renames locally. Rejected because it sends secret values for keys the consumer will not receive. Expect SIG API Machinery review for `POST`-as-read.

## Operator configuration

Held outside the API, on the calling cluster's controller:

```yaml
peers:
  - clusterID: brightwave-edge-1
    address: https://edge-1.example.internal:6443
    caBundleFile: /etc/sharing/edge-1-ca.crt   # optional; system roots if absent (FR-015)
    expectedIdentity: brightwave-edge-1
refreshInterval: 60s                             # FR-019 default
```

The consumer object refers to `clusterID` only. Addresses are operator-owned so a tenant cannot direct a controller at an arbitrary URL.

## Open items

- Trust mechanism between clusters (client certificate issuer, mapping from certificate to cluster ID) is provided by the platform's identity federation, not specified here. **Blocks phase F.** Needs SIG Auth review.
- The `POST`-as-read decision above needs API review.
