# Contract: Stores, registry traffic and the archive artifact

Covers FR-007, FR-009 – FR-018, FR-034. Reasoning: [research.md](../research.md) R3 – R5, R14.

## Artifact

```json
{
  "schemaVersion": 2,
  "mediaType": "application/vnd.oci.image.manifest.v1+json",
  "artifactType": "application/vnd.kubernetes.containercheckpoint.v1",
  "config": {"mediaType": "application/vnd.oci.empty.v1+json", "digest": "sha256:44136f…", "size": 2},
  "layers": [{
    "mediaType": "application/vnd.kubernetes.containercheckpoint.archive.v1+tar",
    "digest": "sha256:<archive digest>",
    "size": 1288490188
  }],
  "annotations": {
    "checkpoint.k8s.io/image": "registry.example.com/match:v12",
    "checkpoint.k8s.io/runtime": "cri-o",
    "checkpoint.k8s.io/process-count": "14"
  }
}
```

- Exactly one layer: the runtime's archive, unmodified.
- Annotations are optional, untrusted and display-only.

| Store | Repository | Tag |
|---|---|---|
| default `ClusterCheckpointStore` | `<spec.repository>/<namespace>/<checkpoint name>` | checkpoint UID |
| `CheckpointStore` | `<spec.repository>/<checkpoint name>` | checkpoint UID |

## Import acceptance

| Check | Failure |
|---|---|
| Reference has a digest and no tag | 422 |
| Host[:port] equals the store endpoint's; repository is inside the store's repository (default store: inside `<repo>/<namespace>/`), compared on path segments | 422 / `ImportReferenceInvalid` |
| Manifest exists | `ImportNotFound` |
| Manifest ≤ 1 MiB, `artifactType` and single layer media type as above | `ImportNotCheckpointArtifact` |
| Layer size ≤ maximum archive size | `ArchiveTooLarge` |

Only the manifest is fetched. Store credentials are used for that request and sent nowhere else. Deleting an imported checkpoint sends nothing to the registry.

## Store probe

Run on create, on spec or Secret change, and every probe interval (default 60 s, jittered); 10 s budget for the whole probe.

1. `GET <endpoint>/v2/`
2. On `401` with a Bearer challenge: token request to the `realm` with scope `repository:<repository>:pull,push`
3. `POST <endpoint>/v2/<repository>/blobs/uploads/`, then `DELETE` the returned upload session

| Result | `Ready` | Reason |
|---|---|---|
| All steps succeed | `True` | `Ready` |
| Destination refused by egress policy (any hop) | `False` | `EndpointNotAllowed` — message names the store field and hop kind only |
| DNS / connect failure | `False` | `Unreachable` |
| TLS failure | `False` | `TLSFailed` |
| 10 s exceeded | `False` | `Timeout` |
| `401`/`403` on step 1 or 2 | `False` | `AuthFailed` |
| `401`/`403` on step 3 | `False` | `PushDenied` |
| Secret missing or not a usable docker config for the endpoint | `False` | `CredentialsInvalid` |

Failure message format (all but `EndpointNotAllowed` and `CredentialsInvalid`):

```text
<METHOD> <url without query or userinfo>: <status code> <status text>: <first ≤1024 bytes of body>
```

Body excerpt: the password, the basic-auth value and any token the prober sent or received are replaced with `[REDACTED]`; non-printable bytes are escaped.

## Rules for all tenant-store requests

Apply to every component (KCM probes/imports/deletes, kubelet push/pull, kube-apiserver download) when the store is a `CheckpointStore`:

| Rule | Detail |
|---|---|
| Transport | `https` only; no proxy; operator CA bundle from the store if set |
| Destination check | on the connected IP of every connection: endpoint, each redirect target, token realm |
| Always denied | loopback, link-local (IPv4 and IPv6), unspecified, multicast, broadcast |
| Denied by default | service ranges, Pod ranges, node addresses, control-plane endpoints, operator `deniedCIDRs` |
| Operator exceptions | `allowedCIDRs` |
| Redirects | ≤ 5; never to `http`; `Authorization` is not sent to a different host |
| Credentials | basic credentials: store endpoint and its designated token realm only; bearer token: store endpoint only |
| Refusal | no request is written; surfaced as `EndpointNotAllowed`; no data from the destination is recorded |
| Logs / events / status | never contain credentials or tokens |

`ClusterCheckpointStore` traffic uses the same client without the destination check.

## Deletion

| Checkpoint | On delete |
|---|---|
| Captured | finalizer holds the object until `DELETE` of the manifest (and blob) returns success or `404`; event `ArchiveDeleted` |
| Captured, store or Secret gone | finalizer released; warning event `ArchiveOrphaned` |
| Captured, never uploaded / failed | tagged partial upload removed if present |
| Imported | nothing sent to the registry |
