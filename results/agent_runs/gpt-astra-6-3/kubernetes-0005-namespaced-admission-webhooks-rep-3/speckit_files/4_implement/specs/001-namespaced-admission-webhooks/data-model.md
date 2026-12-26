# Phase 1 data model

## API objects

Both namespaced kinds carry TypeMeta, ObjectMeta, top-level `webhooks[]` and server-owned `status`. Each list type carries ListMeta and typed items. Use separate versioned and internal types, structural schemas and stable protobuf field numbers. Preserve array order. Validate the complete resulting object on patch.

| Field | Rule |
|---|---|
| webhooks | 1–10 entries with unique fully qualified names, ordered within the configuration |
| scope | Namespace by default or Team, independent of each rule's resource scope |
| rules, objectSelector, matchConditions, matchPolicy | Reuse v1 matching, conversion and CEL validation including Equivalent default. Explicitly reject namespaceSelector even under permissive field validation, using a reserved input check before pruning |
| failurePolicy, timeoutSeconds | Fail or Ignore, default Fail. Integer 1–30, default 10 |
| sideEffects, admissionReviewVersions | Require None or NoneOnDryRun and a version list containing v1 |
| reinvocationPolicy | Mutators only, Never by default or IfNeeded |
| clientConfig | Exactly one HTTPS URL or service with required namespace and name, optional path and port (443 default). Validate URL and service syntax as for v1. Optional PEM caBundle and authSecretRef |
| authSecretRef | Required Secret name and key, optional namespace defaults to source namespace |
| status | coveredNamespaces integer, optional lastCallTime (metav1.Time) and lastError string. No token, patch, object or membership list |

Main writes discard incoming status and preserve existing status. Status writes preserve spec and metadata. Increment generation on webhook changes. Protect server-recorded source namespace UID and verified team binding from client mutation. Rebind only on authorized re-registration. Reject new Team scopes without a verified source. Existing Team scopes become inactive on lost verification or binding mismatch.

## Derived state

- Key configuration instances by kind and UID, entries by instance and name. Index by source namespace and bound team. Rebuild on configuration or Namespace changes. Drop stale UIDs, timers and metric series on deletion.
- Membership requires a nonempty configured label equal to platform-owned `admission.k8s.io/verified-team`. Excluded sources and targets contribute nothing. Local entries require source name and UID equality for existing namespaces. Count the union of live covered namespaces once, independent of filters and pause.
- A new or changed `admission.k8s.io/paused-until` must parse as RFC3339 with server time < instant ≤ server time + 30m. Unchanged expired values allow unrelated updates. A configuration pauses its entire union while now < instant. Removal or expiry resumes calls unless another pause covers the target. Compute on request and schedule gauge refresh at expiry.
- Capacity transitions from reserved to persisted to released as detailed in [research](research.md). Lowering the cap preserves existing objects and prevents additional creates until below limit.
- On completion enqueue sanitized time, outcome and failure category by UID and entry. Serialize updates with resourceVersion retries, ignore older observations for latest status, clear lastError on success and report safe denials. Persist per-entry streak category and capped count in private shared state across replicas. Emit one warning on transition to two consecutive timeouts or two consecutive other call failures. A valid response resets the streak, a category change starts at one. Deduplicate retries by call ID. Coverage updates must preserve call fields. Skips leave call state unchanged.
