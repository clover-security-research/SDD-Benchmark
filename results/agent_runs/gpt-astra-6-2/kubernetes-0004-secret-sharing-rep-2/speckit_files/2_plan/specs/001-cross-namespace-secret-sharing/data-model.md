# Cross-namespace Secret sharing data model

The [API contract](contracts/api.md) defines the wire representation. Names are lookup keys. Kubernetes UIDs identify particular lifetimes of objects, and resource versions are opaque concurrency tokens.

| Entity | Identity and relationships | Fields and invariants |
| --- | --- | --- |
| Source | Ordinary core/v1 Secret in the export namespace | Read the current type, data and resourceVersion together. Source deletion suspends delivery. Recreation of the source can resume delivery under the same export. |
| SecretExport | Namespaced declaration, referenced by potentially many imports and pushed targets | Owns source name, key filter, explicit namespace grants, label selector, bootstrap permission, remote grants, output permission and distribution policy. Validate key names and uniqueness. Omitted keys select all, and an explicitly empty list is invalid. |
| Destination namespace | Namespace name, UID and creationTimestamp | Named grants and selector grants form a union. Absent selector contributes no matches. Empty selector matches every non-excluded namespace. Push additionally requires namespace opt-in, even for explicit grants, and exclusions always block push. |
| SecretImport | Namespaced declaration with one local target name and kind | Export namespace/name and local binding UID are immutable. A remote import identifies the peer and export without resolving them during admission. Fix target kind/name on creation so edits cannot strand a previous target. Mapping edits may rename currently exported keys. |
| Managed target | Ordinary core/v1 Secret or ConfigMap addressed by group/resource, namespace and name | Record managed-by label, claim kind and UID, source resource version and timestamp of the last completed write on the target. Retain its Kubernetes UID across successful updates and adoption. Keep payload only in the target's native data fields. |
| Peer and delivery receipt | Peer trust is operator-owned. A receipt identifies a peer, importing namespace and import instance against an export UID | Acknowledge after the destination write. Retrying a receipt after restart must leave the same result. Apply release to the same import instance only. A fetch alone cannot establish a successful delivery. |
| Status | Status subresources of the declarations | Import carries Synced condition with reason, observed generation and actionable message, lastSyncTime and sourceResourceVersion. Export aggregates receiving namespaces by cluster and namespace with listed and lastSyncTime. Status and telemetry contain metadata only. |

## Authorization and binding

For a local create, resolve the export and read the namespace with current API state. Stamp the UID only after checking normal eligibility or explicitly permitted bootstrap. Bootstrap requires the protected source-namespace label, an owner grant and server time strictly before namespace creation plus 15 minutes. Treat authorization-bearing labels as platform-controlled. Make admission fail closed when it cannot resolve these inputs. Reject a mismatched caller-provided UID. Repeat validation on update to prevent changing the stamped identity. Remote creation validates structure without contacting the network. The controller checks configured peer trust before each connection.

Reconcile a bound local import by matching the export UID even after the owner's grant changes. Evaluate current export key and representation permissions on every delivery. A missing export or UID mismatch sets ExportMissing. A missing source on a matching export sets a distinct failure. For remote imports the origin rechecks peer and namespace permission on each fetch.

## Rendering and ownership

1. Resolve all selected keys from a single Secret snapshot, then rename. Reject missing explicit keys, unknown mapping inputs, invalid output names, or a collision with any mapped or unmapped key. Preserve compatible Secret type and validate the complete result using the native target rules, including required registry fields. ConfigMap requires export permission and valid UTF-8 for every value. Any invalid value fails the entire write.
2. On a missing target, create using the desired ownership identity. On AlreadyExists, reread. On an existing target, verify the claim or the destination's explicit adoption authorization for this particular claim. An unrelated controller owner, competing claim, immutable object or a source that would be overwritten by its own delivery is a conflict or validation failure. Only the destination's authorized writer can opt the existing target into migration.
3. Replace all data atomically (including clearing obsolete keys and ConfigMap binaryData), preserve unrelated metadata, and consume adoption approval in the same resourceVersion-conditional update. Never use a delete/create pair for migration. Bind pull targets to a same-namespace import via controller owner reference. Push ownership uses the export UID in target metadata because cross-namespace owner references are invalid. Do not attach an export owner reference to a target.
4. Confirm the write before updating status or acknowledging delivery. Retain success metadata on later failures. If the controller stops after a write, recover its timestamp and source version from the target. An unchanged retry verifies current ownership and rendered data, avoids a redundant write, then repairs status or receipts. After a write conflict recompute from current inputs and recheck ownership. Send Adopted on successful adoption and emit condition-change events without repeating them on every timer tick.

## Lifecycle and inventory

| Transition | Target action | Observable result |
| --- | --- | --- |
| Local binding ready / source rotated | Create, adopt or update complete target | Synced=True; record successful version/time. |
| Local grant withdrawn | Keep refreshing an existing UID-bound import | Inventory remains present with listed=false. New requests require a grant. |
| Export deleted/replaced, remote permission lost, peer down, or render fails | Preserve last successful target | Synced=False with reason; last successful time and version survive. Recovery clears the failure. |
| Push eligibility lost | Stop writes, retain target | Remove from current delivery inventory when no other binding serves this namespace. A new claim requires fresh destination approval to take over a retained target. |
| Import deleted | Garbage collection follows the local import UID for created and adopted targets | A new owner or replacement object must survive stale cleanup. Any explicit cleanup must reread ownership and delete with both UID and resourceVersion preconditions. |
| Gate disabled / controller stopped | Stop reconciliation; leave ordinary targets in place | Restart reconstructs work from watches, targets and committed receipts. |

Derive local inventory from successful imports and pushed targets. Deduplicate multiple imports in a namespace using their latest successful delivery time. Recompute listed from current grants independently of the last write. Batch export status updates and retry conflicts against fresh state. Track remote receipt/release by import identity before aggregation so one deletion cannot discard another binding. Report the last acknowledged time for an unreachable peer.

## Reconciliation at pilot scale

Follow the shared-informer and typed rate-limiting queue pattern in `pkg/controller/certificates/rootcacertpublisher/publisher.go`. Wait for cache sync. Index exports by source namespace/name, local imports by export reference and targets by claim. Watch metadata changes for Secrets where possible, then read payload only for a source or target in use. Enqueue individual destinations on relevant changes; avoid scanning all imports per rotation. Ignore status-only updates that cannot affect rendering. Namespace label changes enqueue affected pushes, backed by a ten-minute eligibility sweep. Schedule remote polls independently at the configured period, default 60 seconds. Bound worker concurrency, coalesce duplicate keys, back off failed deliveries and shut workers down on context cancellation. Budget API write throughput and inventory object size against the 4,100-namespace rotation scenario in [quickstart.md](quickstart.md).
