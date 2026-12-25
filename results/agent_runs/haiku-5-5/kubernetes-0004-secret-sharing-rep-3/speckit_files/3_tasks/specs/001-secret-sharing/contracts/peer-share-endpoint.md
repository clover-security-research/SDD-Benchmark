# Contract: peer share endpoint and remote fetch

**Feature**: `001-secret-sharing` | **Spec**: FR-033 to FR-040, User Story 8 | **Decision**: [research.md](../research.md) Decisions 9–11

Peer clusters exchange shared data over mutual TLS. The owning cluster serves it; the consuming
cluster fetches it on a timer.

## Serving side (owning cluster)

```text
GET https://<owner-apiserver>/apis/sharing.k8s.io/v1alpha1/namespaces/{namespace}/secretexports/{name}/shared
```

Authentication:

- Mutual TLS. The client certificate must chain to the client CA in the operator's peer file on the
  owning apiserver.
- The certificate identity maps to one `clusterID` through the peer file. A request whose
  identity is not mapped is denied (FR-037).
- The request does not carry a cluster ID the server trusts. The server uses the certificate's
  mapping only, so a caller cannot claim to be another cluster (spec Assumption, "Remote identity").

Authorization:

- The export must exist, and the namespace must be listed for the calling `clusterID` in
  `spec.consumers.clusters[]`.
- Any failure (unknown identity, export missing, namespace not listed) returns the same
  response: `403 Forbidden`, same body, so existence is not revealed (FR-037).

Success response (`200 OK`), JSON:

```json
{
  "kind": "SecretExportShare",
  "apiVersion": "sharing.k8s.io/v1alpha1",
  "metadata": { "resourceVersion": "<source resourceVersion>" },
  "type": "Opaque",
  "data": { "<key>": "<base64 value>" }
}
```

- `data` holds only the keys the export shares (FR-002).
- `metadata.resourceVersion` is the source Secret's version, used as `sourceVersion` on the import.
- A non-success response carries no shared data.

## Consuming side (remote import)

- Poll interval: 60 seconds default, operator-configurable (FR-038).
- Client: TLS with the peer's CA (`spec.caBundle` if given, otherwise system roots; FR-034), and
  the local client certificate from the peer file.
- Scheme: `https` only, for the first request and every redirect (FR-035, FR-036).
- Redirects: up to 3. Each redirect target must chain to the same peer CA and return the same peer
  identity (research Decision 10, SIG review item).
- Successful response: write the copy and set `Synced=True`, `lastSyncTime`, `sourceVersion`.
- Failure (dial, TLS, redirect limit, non-https redirect, non-2xx):
  - `Synced=False`, reason `RemoteUnavailable` (FR-028, FR-039).
  - Message: the error kind. For a non-2xx response, the HTTP status and at most the first 512 bytes
    of the body (FR-039). Successful responses are never echoed into status.
  - The local copy is not changed (FR-025).

## Failure messages

```text
RemoteUnavailable: peer "brightwave-eu" answered HTTP 403: <body excerpt, max 512 bytes>
RemoteUnavailable: peer "brightwave-eu": redirect to "http://..." refused, https required
RemoteUnavailable: peer "brightwave-eu": stopped after 3 redirects
RemoteUnavailable: peer "brightwave-eu": dial tcp: lookup ... : no such host
RemoteUnavailable: peer "brightwave-eu": tls: certificate signed by unknown authority
```

## Operator configuration (not an API)

- Owning apiserver: `--secret-sharing-peer-client-ca-file` and a peer file mapping certificate
  identity to `clusterID`.
- Consuming kube-controller-manager: `--secret-sharing-peers-file` with, per peer, `clusterID`,
  `serverAddress` (https), `caBundleFile`, `clientCertFile`, `clientKeyFile`, and
  `--secret-sharing-remote-refresh` (default 60s, FR-038).
- Excluded namespaces: `--secret-sharing-excluded-namespaces` (default `kube-system,kube-public,kube-node-lease`, FR-044).
- Include-excerpt switch: `--secret-sharing-include-error-body` (default true, FR-039, SIG review item).

Flag names above are proposed. Final names are set in the option structs under
`cmd/kube-apiserver/app/options/` and `cmd/kube-controller-manager/app/options/`.
