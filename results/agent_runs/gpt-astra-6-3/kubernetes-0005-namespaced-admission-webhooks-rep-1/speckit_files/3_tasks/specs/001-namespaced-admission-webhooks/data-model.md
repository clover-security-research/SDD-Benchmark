# Phase 1 data model

| Entity | Fields and invariants |
|---|---|
| NamespacedValidatingWebhookConfiguration and NamespacedMutatingWebhookConfiguration | TypeMeta, ObjectMeta, top-level webhooks array keyed by unique DNS webhook name, status. Define corresponding List types. Identity is kind, namespace, name and UID. Bump generation on webhook changes. |
| Entry | name, scope (Namespace by default or Team), clientConfig, rules, objectSelector, matchConditions, matchPolicy, failurePolicy, timeoutSeconds, sideEffects, admissionReviewVersions and mutation-only reinvocationPolicy. Preserve declaration order. Validate 1–10 entries and apply v1 defaults and validation through conversion of shared fields. Reject namespaceSelector even on lenient decode using an explicitly forbidden field. Require v1 among review versions. |
| Client | Exactly one of url or service, optional caBundle bytes and authSecretRef with namespace defaulting to home, required name and key. Validate HTTPS, Service namespace/name, port 1–65535 (443 default), absolute path and CA parsing. Reject userinfo and fragments. |
| Membership | Namespace UID, name, configured label and protected verified team value. Empty or mismatched values confer no Team rights. Local scope uses namespace identity alone. Exclusions override both. |
| Publication | Operator grant binds home identity, optional verified team constraint, exact destination and optional Secret namespace/name/key. No token material in grants. |
| Quota ledger | Private namespace key containing set of kind/name pairs. Conditional create adds one, final deletion removes one. Updates, pending deletion and pauses retain slots. |
| Status | coveredNamespaces int32, optional lastCallTime metav1.Time and lastError string, entryStates keyed by name with consecutiveFailures and last completion time. Server-owned. Reset changed entries on generation change. |
| Invocation | Request UID, original user, kind/config UID, entry, round, ordinal, decision, changed flag and sanitized failure category. Transient only. |

## Transitions

- Active → paused on valid future deadline → active at deadline or annotation removal. Compare server time on every dispatch. Reconcile coverage on membership, exclusion or config change using the union of eligible namespaces, even while paused.
- Order completions by time with request UID and ordinal as tie breakers. Serialize status merges with optimistic concurrency, discard stale generations and deleted UIDs. Increment on call errors including ignored errors, emit events from count two onward. A valid response resets the streak. Record denial text in lastError and clear on allowance. Skips leave call state unchanged.
- Gate off stops workers and serving. Retain objects and ledger. On restart synchronize indexes and refresh coverage before readiness.
