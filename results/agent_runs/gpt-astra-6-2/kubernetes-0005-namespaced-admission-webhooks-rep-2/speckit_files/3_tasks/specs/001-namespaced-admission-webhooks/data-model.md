# Phase 1 data model

| Entity | Identity and fields | Invariants |
|---|---|---|
| NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration | TypeMeta, namespaced ObjectMeta, top-level ordered webhooks, status. Separate list types. | Kubernetes name, UID, generation and resourceVersion semantics. At most ten entries. Names unique per object. Preserve cluster webhook validation and defaults where applicable. |
| Entry | Corresponding validating or mutating webhook fields, scope, extended clientConfig. | Namespace is the default scope. Team requires a common verified, nonempty team at dispatch. Omit namespaceSelector from both schemas and reject explicit use (including non-strict decoding paths). Only mutators accept reinvocationPolicy. |
| Destination and credential | One service (namespace/name, optional port/path) or HTTPS URL, optional caBundle, optional authSecretRef (namespace/name/key). | Name and key required in a reference. Namespace defaults to the configuration namespace. Destination and credential permissions must intersect on every hop. |
| Membership | Namespace name, UID, configured label key and its authorized team value. | Empty membership grants no Team coverage. Platform authorization governs transitions including removal. Exclusion applies to both origin and target. |
| Policy | Operator-controlled destinations, delegated Namespace label and annotation keys, safe message catalog. Owner grants in Secret metadata. | Team authors cannot enlarge the operator policy. Ownership, Pod Security labels and other reserved metadata are always protected. |
| Occupancy | Private per-namespace total for both kinds with storage revision. | Increment on committed insertion, decrement on physical deletion including finalizer completion. Dry run and failed operations consume no slots. Lowering limit blocks new creates while existing objects remain editable. |
| Health | status.coveredNamespaces (integer), lastCallTime (optional metav1.Time), lastError (string). | Distinct union of nonexcluded Namespace names covered by any entry, independent of rules, pause and endpoint health. Zero before any coverage. Time absent until a call. Clear error on latest successful exchange. |
| Invocation | Request UID, configuration UID/kind/home/name, entry, round, sequence, completion time, verdict, mutation and safe diagnostic. | Preserve request identity, distinguish config recreation and both kinds. Raw review, patch and token never enter health data. |

## Transitions

On create validate and default, discard supplied status, then acquire capacity as part of the storage commit. On normal update preserve status and advance generation for webhook changes. Status writes preserve configuration and metadata. Validate a new pause deadline against server time on create or change. An unchanged or elapsed deadline permits subsequent edits. Evaluate pause against the clock on every match, including reinvocation. Delete by normal namespace lifecycle and release capacity exactly once.

Namespace creation with authorized initial ownership establishes Team coverage for that Namespace admission. On ordinary UPDATE use persisted verified membership when unchanged. For a transfer or removal suppress Team scope on the transition review to avoid disclosure to either team across the boundary. After commit use the new membership for subsequent submissions. Namespace scope remains tied to the home name and active home UID. Apply the Namespace patch restrictions to every team invocation including Namespace-scoped entries.
