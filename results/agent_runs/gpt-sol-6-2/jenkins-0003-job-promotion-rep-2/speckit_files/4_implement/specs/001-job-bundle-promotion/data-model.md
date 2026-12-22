# Promotion Data Model

| Entity | Fields and relationships | Validation and lifecycle |
|---|---|---|
| Bundle | Version, source URL and fingerprint, exporter, export time, plugin versions, item paths/types/XML members, integrity metadata and protected secrets | Require a valid parent for every descendant. Reject duplicate paths, unsafe names, broken integrity and excess bytes. Keep external credentials as references. |
| Link and grant | Destination folder, name, source URL and pinned identity. Source-side grant records target identity, allowed roots, secret scope and administrator attribution. | Configure manages links. Source administrators grant or revoke access. Identity changes suspend use pending verification and acceptance. |
| Preview | Actor, destination, input reference, operations, masked diff, warnings, destination baseline, internal review fingerprint and expiry | Check actor, current permissions and baseline at apply. Bind review to canonical operations, configuration and keyed secret comparisons. |
| Request | ID, requester, destination, source selection or protected upload, reviewed preview and revision, governing folders, approver, timestamps, state and deadline | Require one independent approver with Configure on every governing folder. Retain uploads in protected request storage. |
| History | Transaction, item, operation, importer, approver, source attribution, committed time, item-scoped manifest and masked diff | Persist committed creates and updates. Apply current Item/Read and configuration visibility when rendering. |
| Staging and journal | Owner, cleanup deadline, input references, reservation, prior configurations, transaction-owned creates and commit state | Remove completed staging. Recover unfinished transactions before affected items become available. |
| Handoff | Opaque reference, destination binding, selection, expiry, consumed state | Consume once after authenticated, authorized destination confirmation. |

Requests transition from open through approved and applying to applied. A durable revision claim prevents duplicate approvals. A requester refresh or changed linked preview returns the request to open review, increments the revision and preserves the ID and deadline. Expiry is checked synchronously before approval and during cleanup. Eligibility failures prevent apply. A rolled-back apply becomes failed with a sanitized reason. Coordinate terminal state and history with journal recovery.
