# Data Model

## SecretExport

A namespaced object identified by metadata UID. Its spec contains:

- `sourceSecretName`, a required name in the export namespace.
- `keys`, an optional distinct list of source keys. Omission shares all current keys and an explicitly empty list is invalid.
- `localGrant.namespaces` and `localGrant.namespaceSelector`. Authorization is their union. An omitted selector grants nothing and an empty selector matches every nonexcluded namespace.
- `bootstrapGrant`, an optional token and explicit namespace names or selector. The destination must satisfy the owner rule and carry the matching bootstrap label. The 15-minute period starts at Namespace creation.
- `configMapKeys`, the original key names explicitly approved for ConfigMap disclosure. Omission approves no keys for this representation.
- `distribution`, defaulting to `Pull`. `pushTarget` is valid for Push and includes optional name, kind and direct key mappings. The default name is the source name and default kind is Secret.
- `remoteGrants`, distinct pairs of configured peer ID and destination namespace.

Status carries a compact local consumer inventory with binding or push identity, namespace, target kind/name, last successful sync time and current listing flag. Record only materialized pushes and established local bindings. Retained push copies can be marked unlisted after eligibility loss. Compute listing from current rules and coalesce notifications on updates. Secret payloads and remote consumer entries are excluded.

## SecretImport

A namespaced declaration with `exportRef.namespace`, `exportRef.name`, optional `exportRef.peer`, and a `target` containing required name, kind defaulting to Secret and optional source-to-destination `keyMapping`. Source and target identity are immutable. Mapping changes trigger refresh. Every effective output key must be valid and unique, including collisions with unchanged keys. A mapping must refer to a selected source key. ConfigMap delivery requires every effective source key to be approved and every value valid UTF-8.

The API server persists the local `boundExportUID`, admission class and optional bootstrap deadline atomically with creation. Remote imports begin pending and gain a controller-owned UID binding on the first successful authorized fetch. Client requests cannot set or alter binding, ownership or status fields.

| State or event | Result |
|---|---|
| Local create, export absent or namespace unauthorized | Reject with a specific missing-export or authorization reason. No copy. |
| Regular local binding loses listing | Continue syncing the bound export, including current disclosure rules, and show unlisted. |
| Bootstrap refresh | Check current regular grant first. A regular grant promotes the binding durably. Otherwise require the current bootstrap rule, label and an unexpired deadline. |
| Refresh fails | Set `Synced=False` with a safe reason and preserve previous sync time, source version and destination. |
| Refresh succeeds | Set `Synced=True` and record observed generation, successful sync time and source version. |
| Bound export deleted or replaced | Report `ExportMissing` and retain last good data until import cleanup. |
| Import deleted | Release the cleanup finalizer after conditional deletion of its owned target, or after confirming the target is absent or independently replaced. |

## Materialized copy and takeover

An ordinary destination Secret or ConfigMap with controller-protected provenance recording the import UID for pull or export UID and namespace for push. Persist observed destination UID for cleanup and use live UID/resourceVersion checks on updates and deletes. Create fully populated outputs atomically. Update data in place while preserving compatible destination metadata. New Secrets are Opaque. Define compatibility as matching kind, Opaque type for Secrets and a mutable object when the payload changes.

A destination writer approves takeover by setting `sharing.k8s.io/allow-takeover` on the exact existing object with value `import:<UID>` or `export:<UID>`. Destination object identity bounds approval. The conditional takeover write consumes approval and sets provenance with the transformed data. Admission protects provenance and prevents approval from transferring ownership between shares. An existing unmanaged copy without matching approval or a copy owned by another share yields `TargetConflict`. Push eligibility loss stops updates and leaves the copy in place.

## Trusted peer

Operator configuration associates a stable peer ID with outbound approved HTTPS URLs and path boundaries, a peer-bound credential reference, optional custom roots and an inbound authenticated principal mapping. Refresh interval defaults to 60 seconds. Validate endpoints, trust configuration and uniqueness at startup. Peer settings, client credentials and private transport errors stay outside declaration and status objects.
