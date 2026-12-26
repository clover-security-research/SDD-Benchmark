# Sharing data model

All persisted resources use ObjectMeta. Treat UIDs and resource versions as opaque strings. Validate names with the corresponding core resource validators, keys with ConfigMap key rules, and selectors with metav1 validation. Reject duplicate list entries, empty explicit key lists and unknown enum values.

## SecretExport

| spec field | Semantics |
|---|---|
| secretName | Required local source Secret name |
| keys | Optional list of source keys, absent means all |
| namespaces, namespaceSelector | Explicit names union matching namespace labels. Nil selector matches none, {} matches all except exclusions. Support matchLabels and matchExpressions |
| mode | Pull by default or Push |
| targetName, as | Push only, default source name and Secret, alternative ConfigMap |
| remoteConsumers | List keyed by clusterID with explicit namespaces only |

For new local imports require Pull and an explicit name, non-excluded selector match or trusted bootstrap annotation equal to the exporting namespace with age in [0,15m). Exclusions never permit selector or push delivery. Bootstrap is independent of selectors. Use API server time and namespace creationTimestamp. Operators restrict namespace creation and changes to eligibility labels and bootstrap metadata to trusted provisioners. Push requires current matching name or selector, no exclusion and exact consent label value true. Skip self-overwrite of the source as a conflict. Mode changes stop old pushes and leave established pull bindings intact.

Status recipients aggregate by clusterID and namespace, using an empty clusterID locally. Include listed, optional lastSyncTime and delivery reason including Adopted. Aggregate active imports using latest success, remove rows on last release. Show eligible push attempts including failures. Remote rows carry lastFetchTime separately, use receipt time for success and expire inactive usage after three negotiated refresh intervals. Delisted active recipients show listed=false.

## SecretImport

Required spec.exportRef has namespace and name. Optional spec.peer has clusterID, HTTPS server and optional base64 caBundle. Require spec.targetName. Default spec.as to Secret. Optional spec.keyMapping maps selected source names to output names. Freeze reference, peer, target, kind and server-assigned spec.binding on creation. Binding contains namespaceUID and local exportUID for local pulls, only namespaceUID for remote. Reject attempts to set or change server identities, allow unchanged round trips and mapping edits.

Status has conditions keyed by type with status, reason, safe message, observedGeneration and lastTransitionTime, plus optional lastSyncTime and sourceResourceVersion. Start pending with no success fields. On confirmed write or verified equality set Synced=True and record source version and time. On failure set Synced=False retaining both success fields. Recover on retry. A missing or different local export UID yields ExportMissing until a fresh import. Delisting alone leaves sync active.

## Destination and claim lifecycle

Filter before renaming. Reject missing selected keys, mappings outside the selection, collisions including unchanged names and invalid UTF-8 for ConfigMaps. Replace entire data payload atomically, clearing stale binaryData. Preserve valid source Secret type including registry types, reject invalid type-specific projections, incompatible immutable types and service-account token copies that would invoke local token management. Leave failed targets untouched.

Claim key hashes namespace UID, kind and name. Record full tuple, import UID or push export UID, operation ID, created/adopted disposition, phase and target UID. Compare full identity on every transition.

1. Reserve by create or resourceVersion compare-and-swap. Reject competing claims, terminating objects, immutable objects, existing ConfigMaps and Secrets with other owners or management markers. Require explicit destination consent and update authorization for adoption. Persist intended disposition and existing UID before updating.
2. Create or update in place with managed label and protected operation annotation in the same write. Never switch a failed create into adoption. Recover pending writes only with matching provenance. Store resulting UID as active. On replacement report conflict.
3. On import deletion delete only a created copy whose UID and provenance still match using UID and resourceVersion preconditions. Release adopted objects by removing only sharing metadata. Push withdrawal releases management and preserves data. Export loss freezes local pull copies with claims intact. Namespace UID mismatch cancels stale work. Remove records after confirmed release, retry interrupted cleanup.
