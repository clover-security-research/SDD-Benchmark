# Contract: `secretexports/fetch` (peer data endpoint)

Used only by a peer cluster's `secret-sharing-controller`. Design rationale: research R12–R14.

## Request

`POST /apis/sharing.k8s.io/v1alpha1/namespaces/{exportNamespace}/secretexports/{exportName}/fetch`
`Authorization: Bearer <TokenRequest token, aud = sharing.k8s.io/cluster/<this cluster's localClusterID>>`

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportFetch
spec:
  consumerNamespace: edge
```

## Response (200)

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportFetch
spec:
  consumerNamespace: edge
status:
  exportUID: 6b1e...
  sourceResourceVersion: "48211"
  type: Opaque
  data:                    # only spec.keys of the export (all keys if unset)
    token: <base64>
  allowedRepresentations: [Secret]
```

## Authorization sequence (all must pass, in order)

1. RBAC: caller has `create` on `secretexports/fetch` (operator binds `system:sharing:peer-fetch` to group `sharing.k8s.io:peers`). Not part of any aggregated role (FR-032).
2. Caller username matches `sharing.k8s.io:peer:<clusterID>`; anything else → 403, cause type `PeerIdentityRequired`.
3. `<clusterID>` ∈ local `--secret-sharing-config` peers → else 403, cause `PeerNotRegistered`.
4. Export exists → else 404. Export is `Pull` → else 403, cause `NotListedRemoteConsumer`.
5. Export `spec.consumers.remote` contains `{clusterID, consumerNamespace}` → else 403, cause `NotListedRemoteConsumer`.
6. Source Secret exists, is not an SA token, holds every key in `spec.keys` → else 409 Conflict with cause `SourceMissing` or `KeyMissing` (key names only).

The consumer side reads **only** the HTTP status code and `details.causes[].type` (fixed enumerated strings above); it never copies `message` or body content into status, events or logs (FR-018, FR-030).

## Identity provisioning (operator, exporting cluster)

Exporting cluster A's `--authentication-config` gains, per consuming peer B:

```yaml
jwt:
- issuer:
    url: https://b.example/            # B's service-account issuer
    audiences: ["sharing.k8s.io/cluster/a-cluster-id"]
    certificateAuthority: <B issuer CA, if private>
  claimValidationRules:
  - expression: "claims.sub == 'system:serviceaccount:kube-system:secret-sharing-controller'"
    message: "only the peer's secret-sharing-controller may fetch shared secrets"
  claimMappings:
    username:
      expression: "'sharing.k8s.io:peer:b-cluster-id'"
    groups:
      expression: "['sharing.k8s.io:peers']"
```

and a ClusterRoleBinding of `system:sharing:peer-fetch` to group `sharing.k8s.io:peers`.

## Consumer-side transport rules

- Token per peer, audience `sharing.k8s.io/cluster/<peer clusterID>`, `expirationSeconds: 600`, refreshed at 80 % lifetime (FR-026).
- TLS verified against the peer's configured CA only; `tlsServerName` honored.
- Redirects: ≤3 hops, each target's `scheme://host[:port]` must equal `server` or one of `alternateServers` for **that** peer; otherwise the request is aborted before sending and the import reports `RemoteUnavailable` / `RedirectRefused` (FR-029).
- No proxy from environment (`Proxy: nil`) so `HTTPS_PROXY` cannot divert the credential.
- Poll every `remoteSyncPeriod` (default 60 s) with jitter ±10 %; on failure exponential backoff capped at `remoteSyncPeriod` (FR-028).

## Audit

The response carries Secret data, exactly like a `get secrets` response. kube-apiserver has no per-subresource audit clamp, so the feature documentation adds `secretexports/fetch` to the recommended audit policy next to `secrets` (`level: Metadata`), and the cluster-up/GCE audit policy in `cluster/gce/gci/configure-helper.sh` is updated the same way. The handler itself never logs data.
