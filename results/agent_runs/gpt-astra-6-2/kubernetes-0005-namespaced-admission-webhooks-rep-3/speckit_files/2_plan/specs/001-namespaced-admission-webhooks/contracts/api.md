# Resource, command and telemetry contracts

Serve the following collections at /apis/admissionregistration.k8s.io/v1alpha1/namespaces/{namespace}/{resource}. Implement ordinary list/watch (including across namespaces), create, get, replace, patch and delete. Expose GET/PUT/PATCH on the named /status subresource with separate authorization. Publish discovery and OpenAPI including column and describe support for scope, pause, status and recent events.

| Resource | Kind | Short name |
|---|---|---|
| namespacedvalidatingwebhookconfigurations | NamespacedValidatingWebhookConfiguration | nvwc |
| namespacedmutatingwebhookconfigurations | NamespacedMutatingWebhookConfiguration | nmwc |

Use the [data model](../data-model.md) for fields. Return Invalid with field paths for invalid entries and Forbidden with namespace and configured limit for exhausted capacity. ResourceVersion conflicts retain standard Conflict behavior. Both kubectl create -f and kubectl create nvwc or nmwc -f FILE support manifests, with the latter checking the selected kind. Discovery resolves short names for get, describe, patch and delete.

kubectl admission pause -n NS CONFIG --for=15m patches the paused-until annotation using a resourceVersion precondition. Resolve a bare name across both kinds and fail on ambiguity with both qualified alternatives. Accept nvwc/NAME and nmwc/NAME explicitly. Reject nonpositive or excessive durations. Server validation applies to direct patches too. Aggregate main-resource writes into admin and read verbs on main and status into view. Controller identity alone needs status writes. A RoleBinding is scoped to the owning namespace.

Prefix rejection or call-error text with namespace/config/webhook. For explicit denial use the approved, sanitized status.message. For failures classify timeout, malformed review, HTTP authentication, TLS, dial or other HTTP errors. Include available HTTP status and at most the first 1024 bytes of approved safe diagnostic text, cutting at a character boundary. Omit unknown text and use a safe reason if a message could expose secrets. Use the same formatter for status, events and audit consumers. Aggregate repeated failures into WebhookTimeout or WebhookCallFailed events on the owning object. Keep token and raw response data out of traces and logs.

| Metric | Type | Labels |
|---|---|---|
| apiserver_admission_namespaced_webhook_admission_duration_seconds | Histogram | namespace, config, webhook, type, rejected |
| apiserver_admission_namespaced_webhook_rejection_count | Counter | namespace, config, reason |
| apiserver_admission_namespaced_webhook_paused | Gauge | namespace, config |

Use bounded reason values. For same-name configurations the pause gauge is 1 if either is paused, otherwise 0. Update at expiry even without requests and remove obsolete label series. Store a JSON list of invocation records under namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook> on the original request audit event. Separate typed identity fields inside each record disambiguate dotted names and kinds. Sort concurrent outcomes by assigned invocation ordinal. Use the audit event context to preserve full keys and flush also on early denial. Suppress existing team patch annotation generation at the dispatcher.

NamespacedAdmissionWebhooks defaults off. When enabled, serve both resources and activate both plugins. Configure kube-apiserver with --namespaced-webhook-team-label (team), --namespaced-webhook-excluded-namespaces (kube-system,kube-public,kube-node-lease) and --namespaced-webhook-max-per-namespace (10). Validate label key, namespace names and positive limit on startup. Reject conflicting explicit plugin or API disables while the gate is enabled.
