# Data Model

## ContainerCheckpoint

Namespaced resource with Kubernetes object metadata. Creation selects exactly one immutable source: `pod` with name, container and optional expected UID, or `import` with an OCI manifest digest within the selected store. Capture binds the resolved Pod UID at admission and the running container ID at claim time. Purpose is Diagnostic (default), Forensic or Migration. Imports use Diagnostic lifecycle defaults and require store use permission. Store selection is immutable and resolves once to a store UID and canonical repository. Existing captures retain that binding.

Writable fields are ordinary TTL (default seven days from completion) and authorized forensic deadline extensions. A forensic hold defaults to 90 days from capture. Hold requests must establish a future deadline and can only extend the stored deadline. Ordinary updates cannot change purpose, source, store, archive metadata, managed finalizers or grants. Admission applies rules across create, update, patch, apply and relevant delete operations.

Status records observed generation, assignment node, capture and completion times, outcome reason and conditions. A Completed checkpoint contains immutable archive metadata: canonical repository, manifest digest, archive blob digest, byte size, ownership, and any available image digest, runtime format/version and bounded process summary. Status never holds archive bytes or credentials. An independent cleanup condition records deadline waits, registry retries and completion.

| Operation | State transitions |
|---|---|
| Capture | Pending → Capturing → Uploading → Completed |
| Import | Pending → Completed after validation and durable claim |
| Failure | Active phase → Failed with reason and cleanup reconciliation |
| Migration | Uploading → durable published handoff → source stop confirmed → Completed. A stop failure reports failure and is reconciled against the actual source state. |
| Expiry or deletion | Live → eligible/terminating → reference released → managed cleanup or shared reference retained → finalizer removed. Hold blocks release until deadline. |

## Stores

CheckpointStore is namespaced. ClusterCheckpointStore is cluster scoped and operator managed. Spec includes HTTPS origin, canonical OCI repository, approved credential and optional trust references. Namespace references resolve in the same namespace. The default store name is component configuration. Managed publication addresses have namespace/name scope and a UID component to prevent reuse after recreation.

Readiness tracks observed generation, last check time, Ready condition, probe stage, sanitized destination and optional HTTP status. Check immediately on changes and periodically. A store stays protected while dependent work or archives require it. Endpoint and repository changes require a new store while pinned references exist. Credential rotation keeps the store identity and passes the same destination and scope checks.

## Artifact and claims

OCI manifest identifies one runtime archive blob and format metadata. The SHA-256 of raw runtime bytes is the download and restore verification digest. Manifest and blob digests serve distinct roles. The internal ledger holds canonical identity, ownership, operation lease, claim UIDs and deletion state in durable control-plane storage. Deletion and acquisition are mutually exclusive during cleanup. Claims may survive object termination until release. Held claims protect content and access through namespace termination. Imported external artifacts remain owned by their registry operator.

## Restore references and grants

A per-container reference carries checkpoint name and optional namespace. Admission records authoritative checkpoint and destination identities using server-owned data. A cross-namespace grant on the source checkpoint names a supported workload kind, namespace, name and UID. Direct same-namespace restore requires restore permission, and controller-created restore must be traced to its admitted live workload template. Revalidation checks live grants, identities, node binding and digest; cache keys include archive identity and digest. Pending work waits with CheckpointNotReady. Missing dependencies, incompatible runtime or destination settings, corrupt data and revoked approval prevent startup. A settings conflict reports RestoreSettingsDiffer with RestoreFailed.

## Job handoff

Opt-in names a regular template container. An internal record links Job UID, source Pod UID, optional completion index, target container, deadline and checkpoint UID. It moves from requested through publication and source termination to replacement consumption. A failed or expired handoff permits normal Job replacement under the Job's policy. A controller-generated restore reference is confined to the matching replacement. Compare-and-swap updates and UID preconditions prevent duplicate claims and replay across recreated objects.
