# Contract: Authorization, Admission and Control-Plane Configuration

## Default roles

All rules are added only when the gate is on.

| Role | Rules (group `checkpoint.k8s.io`) |
|---|---|
| `view` | get, list, watch `containercheckpoints`, `checkpointstores` |
| `edit` | view + create, update, patch, delete, deletecollection `containercheckpoints`; get `containercheckpoints/archive`; `use` `checkpointpurposes` [`Diagnostic`, `Migration`] |
| `admin` | edit + create, update, patch, delete, deletecollection `checkpointstores` |
| `checkpoint-responder` (new, unbound) | create, get, list, watch, update `containercheckpoints`; get `containercheckpoints/archive`; `use` `checkpointpurposes` [`Forensic`]; core `pods` get, list, watch |
| `cluster-admin` | `*`, therefore also `release-hold` |

`view` is aggregated into `edit` and `admin`, so `archive` must never be added there. `status` is not granted to any
of these roles.

Controllers: the checkpoint controller gets `use` on all purposes and `set-default-retention`, but not `release-hold`; the Job controller gets get,
list, watch, create, patch on checkpoints and `use` on `Migration`. The Role `kube-system/container-checkpoint-policy-reader`
lets `system:nodes` get the one policy ConfigMap.

## Admission plugin `ContainerCheckpoint`

Validating, on by default, no effect with the gate off.

| Request | Check |
|---|---|
| CREATE `containercheckpoints` | `use` on `checkpointpurposes/<purpose>` |
| UPDATE changing `spec` | same, for the object's purpose |
| CREATE or UPDATE adding to `allowedRestoreNamespaces` | also `update` on the checkpoint and `get` on its `archive` subresource |
| UPDATE shortening or clearing `retainUntil`, or removing the hold finalizer, while held | `release-hold` on the checkpoint |
| UPDATE setting an unset `retainUntil` while held (G4) | `set-default-retention` or `release-hold` on the checkpoint; otherwise a responder could end the hold by choosing a near date |
| DELETE while held | always rejected; release first |
| CREATE or UPDATE `clustercheckpointstores` setting `default` | rejected if another store has it (live list) |

## Changes to existing plugins and validation

- `NodeDeclaredFeatureValidator`: also checks CREATE of Pods with `nodeName`, of `pods/binding`, and of the legacy
  `bindings` resource (G3), for the `ContainerCheckpointAPI` feature only, so other features behave as before.
- `NodeRestriction`:
  - rejects mirror Pods with `restoreFrom`;
  - allows `containercheckpoints/status` updates only for non-terminal objects assigned to the caller;
  - restricts them to phase, reason, message, container ID, times, archive and summary;
  - rejects an archive reference outside the assigned store's area.
- Pod validation: policy annotation immutability is enforced on **every** write path: `pods`, `pods/status`,
  `pods/ephemeralcontainers`, `pods/resize`, `pods/dynamic`, and `pods/binding`, which merges annotations outside the
  Pod strategy.

## Node authorizer

| Resource | Verbs | When |
|---|---|---|
| `containercheckpoints` | list, watch | field selector `status.nodeName=<self>` |
| `containercheckpoints` | get | active capture on this node, or a bound non-mirror Pod restores it and it is `Completed` and shared |
| `containercheckpoints/status` | update, patch | active capture on this node |
| `checkpointstores`, `clustercheckpointstores` | get | reachable through such a checkpoint |
| `secrets` | get | additionally those of a reachable namespace store |

All denials are identical, whether or not the object exists. The graph is described in
[research.md R6](../research.md#r6-authorizing-nodes-including-cross-namespace-restore-fr-026-fr-027-fr-034).

## kube-controller-manager

Controllers `container-checkpoint-controller` (assignment, deadlines, import, TTL, hold expiry, archive deletion) and
`checkpoint-store-controller` (probes, policy publication).

| Flag | Default |
|---|---|
| `--checkpoint-store-probe-interval` | 60s |
| `--checkpoint-default-ttl` | 168h |
| `--checkpoint-default-forensic-retention` | 2160h |
| `--checkpoint-max-archive-size` | 64Gi |
| `--checkpoint-allowed-registry-hosts` | empty |
| `--checkpoint-allowed-registry-cidrs` | empty |
| `--concurrent-checkpoint-imports` | 2 |

Probe timeout is fixed at 10 s. Each store is probed on its own schedule with jitter; there is no shared worker pool a
slow store could occupy.

kube-apiserver: `--max-checkpoint-downloads-inflight`, default 10. Per-user limit 3, fixed in Alpha.

## Destination policy

ConfigMap `kube-system/container-checkpoint-policy`, key `policy.json`, written only by the store controller:

```json
{
  "version": 1,
  "allowedHosts": ["registry.internal.example.com:443"],
  "allowedCIDRs": ["10.20.0.0/24"],
  "clusterCIDRs": ["10.96.0.0/12", "203.0.113.10/32"],
  "maxArchiveBytes": 68719476736
}
```

For a **namespace** store, in order, applied to the address being connected to:

1. Loopback, link-local (including metadata), unspecified, multicast: refused always.
2. Allowed host (matched on the requested host and port) or allowed CIDR: permitted.
3. Private, unique-local, carrier-grade NAT, or `clusterCIDRs`: refused.
4. Anything else: permitted.

HTTPS with verification on every hop; at most 5 redirects; no proxy. Missing or unparseable policy refuses everything.
The operator's cluster store is exempt from steps 2 and 3, not from step 1 or HTTPS.

Credentials go to the store's endpoint and to the token service named in its challenge. `Authorization` is dropped when
a redirect changes host.

**Error text**: URL without user-info or query, HTTP status, and up to 1 KiB of the body of an error response from a
permitted destination, with non-printable characters removed and values of token-like fields and any credential used in
the request replaced by `[redacted]`.
