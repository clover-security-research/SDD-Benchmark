# Data Model: Namespaced Admission Webhooks

## NamespacedValidatingWebhookConfiguration

A namespaced API object that defines validating webhook calls for resources in its own namespace or namespaces carrying its team label.

- **Identity:** `metadata.namespace` and `metadata.name`; these form the storage key.
- **Scope:** `spec.scope` is `Namespace` by default or `Team`. Team scope captures the configured team-label key and the configuration namespace's label value at match time; an absent or empty value matches only the owner namespace.
- **Webhooks:** Up to 10 entries. Each entry has a stable name, rules and operations, object and namespace selectors, match conditions, failure policy, timeout, side-effects declaration, supported AdmissionReview versions, destination, optional CA bundle, and optional credential reference.
- **Pause:** Optional `spec.pauseUntil`; the value must be in the future and no more than 30 minutes ahead when written. Expired values are inert without controller cleanup.
- **Status:** Read-only `status.latestCallTime`, sanitized `status.latestError`, and `status.coveredNamespaceCount`. Status reports the most recently observed call and the count from the current namespace cache view.
- **Relationships:** One configuration belongs to exactly one namespace. Team scope can match any non-excluded namespace with the same non-empty configured team-label value.

## NamespacedMutatingWebhookConfiguration

Same identity, scope, destination, webhook limits, pause, and status behavior as the validating type. Each webhook additionally supports `reinvocationPolicy`. Calls participate in the existing mutating webhook reinvocation cycle after cluster-level mutation.

## Webhook destination and credential reference

- A destination is exactly one of an HTTPS URL or an in-cluster Service reference; a Service can be in any namespace.
- HTTPS uses the provided CA bundle when present and system trust roots when absent. Redirect handling is limited to three redirects.
- A credential reference identifies a Secret namespace (defaulting to the configuration namespace), Secret name, and key. It contains no credential bytes.
- Cross-namespace references require the Secret annotation `admissionregistration.k8s.io/credential-use-grants`, a JSON list of `{namespace, hosts}` entries. Namespaces and hostnames are exact matches; wildcard hosts are not accepted. The grant must include the configuration namespace and the destination hostname. Every redirect hostname must also be granted before a bearer credential is forwarded. The apiserver resolves the key using its privileged Secret reader; unreadable, absent, malformed, or ungranted references fail according to the webhook failure policy. Credential bytes are redacted from diagnostics.

## Team namespace membership

- The cluster operator configures one label key, default `team`.
- A non-empty label value on the configuration namespace defines its team value.
- Matching uses exact key/value equality and the current label on the target namespace.
- Namespace create/update admission uses the submitted Namespace object's label value.
- Excluded namespaces are never covered; defaults are `kube-system`, `kube-public`, and `kube-node-lease`.

## Admission decision

Each dispatched call yields an allow, reject, mutation, or call-failure outcome. The original request user info, configuration identity, webhook name, decision, mutation boolean, and timestamp are represented in audit records. Duration and rejection/pause metrics are recorded with the labels required by FR-023. Mutation patch bytes are omitted from central patch audit annotations.

## Validation and invariants

- The feature gate is off by default; stored objects remain readable and unchanged while disabled.
- Only namespaced resources and the team's own Namespace object are eligible. Other cluster-scoped resources and cluster-level policies are rejected or excluded by rule validation.
- A configuration may not exceed 10 webhooks. The combined number of validating and mutating configurations in a namespace may not exceed the operator-configured limit, default 10.
- Timeout is 1–30 seconds, default 10 seconds. Failure policy is `Fail` or `Ignore`, default `Fail`.
- Team scope cannot choose arbitrary label keys or values; the value comes from the configuration namespace.
- A status update cannot change spec or metadata. A user update cannot set or overwrite status.
