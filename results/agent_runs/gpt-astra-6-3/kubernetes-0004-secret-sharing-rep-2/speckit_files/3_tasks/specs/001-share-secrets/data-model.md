# Sharing data model

Both resources use TypeMeta and ObjectMeta. See [wire fields](contracts/api.md). Validate DNS names, core key syntax, unique lists, selectors and supported enums. Reject empty explicit key lists. No payload in sharing storage.

## Publication and binding

SecretExport names one same-namespace Secret. Many exports can reference it. Pull membership is explicit name OR matching selector outside exclusions OR trusted bootstrap. Nil selector matches none, {} matches all subject to exclusions. Default exclusions are kube-system, kube-public and kube-node-lease. Explicit names override exclusions only for pull. Bootstrap requires a non-excluded namespace with operator-issued sharing.k8s.io/bootstrap-from equal to the source namespace and age in [0,15m). Evaluate against server time. Push additionally requires exact sharing.k8s.io/accept-push label "true", never uses bootstrap and always excludes operator exclusions.

On local SecretImport creation require a Pull export and membership. Reject missing exports with a field error and nonmembers with Forbidden and remediation. Persist resolved export UID and destination namespace UID as protected metadata. Ignore supplied bindings on create and reject subsequent edits across all write paths. Remote creation binds only the local namespace UID. Recheck namespace identity before delivery. Local membership loss changes listed only. Missing or replaced export yields ExportMissing until the original returns or the import is recreated. Keep source name and mode immutable per export.

Aggregate consumers by cluster ID and namespace UID, preserving namespace name, latest successful time and current listed flag. Count a local namespace until its last import disappears. Include active push destinations and expire peer observations per [protocol](contracts/peer.md). Merge concurrent updates with resourceVersion retries. Batch and size-test 4,100 entries.

## Destination lifecycle

Serialize by namespace, kind and name. Fresh-read source and policy, select keys then rename. Ignore mappings for withdrawn keys. Reject missing selected source keys, final collisions, non-UTF-8 text and invalid type-specific data before writing. Preserve Secret type, reject controller-populated service account tokens and incompatible types. Replace the entire data map atomically, clearing ConfigMap binaryData. Preserve unrelated metadata. Immutable or invalid objects retain previous data.

Claim with protected sharing.k8s.io annotations for owner kind, UID, namespace UID and created/adopted origin in the same write as the managed label and data. Protect claim metadata through gated core REST validation for controller identity. Reject foreign active claims, unrelated controlling references and existing unclaimed ConfigMaps. Adopt an approved Secret via resourceVersion update. On create conflict reread and arbitrate. Use retained origin to recover interrupted status writes. Track target UID and origin in import status. Never reclaim an unrelated replacement during the same binding. Release stale claims only after verifying prior ownership ended. On push withdrawal release management without changing data or writing to a nonconsenting namespace by treating the claim as inactive.

Install the import finalizer before first write. On deletion verify claim and created origin, then delete with UID and resourceVersion preconditions. Recover interrupted creation from the protected claim. Leave adopted objects intact and remove only matching management metadata. Missing or replaced targets require no deletion. Retry transient failures before removing finalizer. Export deletion never cascades. Drain pending deletions before planned gate shutdown. Pending finalizers resume on re-enable.

## Sync state

Pending has no success fields. Successful writes or verified unchanged copies set Synced=True and record opaque source version and successful time. Failures set False with actionable reason and preserve both success fields and copy. Retry on correction. Emit transition Events, including Adopted separately. Record push errors on export Events and status. Never include payloads in errors.
