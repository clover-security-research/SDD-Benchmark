# Data model

## SecretExport

Namespace-scoped object. The source is the Secret identified by `spec.sourceName` in the export namespace. `spec.keys` is optional and defaults to all keys. The source name is immutable. Recipient policy consists of `spec.namespaces`, optional `spec.namespaceSelector` and `spec.remoteConsumers` entries keyed by peer ID and namespace. `spec.mode` defaults to Pull. Push uses `spec.targetName` (defaults to source name) and `spec.targetKind` (defaults to Secret). `spec.allowConfigMap` defaults to false.

Status records local imports, pushes and acknowledged remote imports by delivery identity, including receiving namespace, peer ID for remote deliveries, claimant UID, last successful sync and current authorization. Membership in the currently authorized set is independent of last delivery. Retain previously materialized entries while associated, including unauthorized entries. Drop local pull entries after import deletion. Remote association ends via authenticated deregistration. Push status uses the destination namespace UID to distinguish recreation. Update entries by delivery identity with conflict retries.

## SecretImport

Namespace-scoped object. `spec.exportRef` contains namespace, name and optional peer ID. `spec.targetName` is required, `spec.targetKind` defaults to Secret, and `spec.keyRenames` is an optional map of selected input keys to output keys. Export reference, target name and kind are immutable. Create stores the local export UID in protected metadata. Remote status stores the bound UID before any remote target write. Both bindings are immutable for the lifetime of an import.

The controller owns the status subresource. Status contains a standard `Synced` condition with observed generation, last successful sync, opaque source version, and last committed target UID. After failure, retain successful-sync fields. A repeated reconciliation of unchanged data need not emit a fresh success event.

## Materialized copy

A Secret or ConfigMap in the destination namespace follows core API permissions and validation. A protected claim identifies the sharing object by kind, namespace, name and UID. An existing unclaimed object may be adopted through an explicit annotation naming the claimant UID. Adoption preserves target UID and consumes approval in the same write. The system replaces the managed data map as a unit. ConfigMaps use `data` with UTF-8 strings. Secret delivery preserves source type where valid. Immutable targets, incompatible types, duplicate output keys and invalid final core objects fail before any mutation.

## Trusted peer

Operator configuration maps a stable ID to an authenticated TLS principal, trust roots, credential file references, HTTPS origins and explicitly delegated receiving namespace names. The peer and source must independently authorize a namespace. Credentials stay in control-plane configuration. Peer receipt state stores import UID, export UID, sync sequence and source version with the consumer status. It carries no payload.

## Lifecycle

| Trigger | Result |
| --- | --- |
| Authorized first delivery | Bind export identity, claim target, write data and record success |
| Source rotates | Re-evaluate policy and converge the same target using its current resource version |
| Eligibility lost or refresh fails | Preserve target, mark failing import and update current export authorization |
| Eligibility restored for same UID | Resume updates |
| Export absent or replaced | Report ExportMissing for its bound import and preserve target |
| Import deleted | Finish conditional cleanup of its claimed target before removing finalizer |
| Sharing disabled | Stop delivery and cleanup workers and leave copies available |
