# Data model

| Entity | Fields and relationships |
|---|---|
| Namespaced webhook configuration | Standard object metadata, ordered `webhooks`, and server-owned `status`. UID identifies one lifetime. Namespace is immutable. Both kinds share quota. |
| Webhook entry | Unique name within configuration, clientConfig, rules, objectSelector, matchConditions, failurePolicy, timeoutSeconds, sideEffects, admissionReviewVersions, scope, and reinvocationPolicy for mutators. |
| Destination | Exactly one HTTPS URL or Service reference. Service has namespace, name, optional path and port. Client config optionally contains caBundle and credentialRef. |
| Credential reference | Secret namespace, name and key. Namespace defaults to configuration namespace. Value is treated as opaque bearer material and read only after authorization. |
| Namespace membership | Namespace UID, configured assignment label, exclusion, and effective ownership generation. Missing or empty assignment permits Namespace scope only. |
| Platform grant | Platform-managed identity, scope subject, destination identity, resolved destination constraints and optional credential binding to Secret UID and key. Platform operators own grant writes. |
| Quota | Internal namespace UID and committed combined count. Transaction increments on create and decrements on final deletion. Dry-run evaluates current count without reservation. |
| Status | Covered namespace union count, last completed call timestamp and optional most recent call error with webhook name and safe category. |
| Call outcome | Request audit context, registration UID, namespace/name/entry, type, duration, result, and whether a mutation was applied. |

Entry validation reuses existing webhook field rules where applicable, rejects namespaceSelector and more than ten entries, and requires support for v1 AdmissionReview. Defaults are Namespace scope, Fail policy, 10s timeout, and Never reinvocation for mutators. Namespace coverage uses the home Namespace and eligible namespaces sharing its current trusted assignment. The count excludes pending Namespace creations and ignores pause, request-level matching, and endpoint health.

Configurations move between active, paused and active again as pause annotations are set, cleared or expire. Main-resource writes preserve status and status writes preserve user fields. A later completed successful call or valid denial clears the last error, including after earlier failures arrive out of order. Namespace ownership generations advance only through the platform-authorized workflow. Namespace deletion or replacement invalidates old membership and grants bound to that Namespace UID.
