# Data Model: Namespaced Admission Webhooks

## NamespacedValidatingWebhookConfiguration

A namespace-owned admissionregistration object containing up to 10 validating webhook definitions.

| Field | Type | Rules |
|---|---|---|
| `metadata.namespace` | string | Required API namespace. Namespace RBAC controls ownership and visibility. |
| `metadata.name` | string | Required Kubernetes object name. |
| `spec.scope` | `Namespace` or `Team` | Applies uniformly to every webhook in this configuration. Defaults to `Namespace`. |
| `spec.webhooks` | list of validating webhook definitions | May contain up to 10 entries. Each entry uses normal admission rules, object selectors, match conditions, client destination, timeout, and failure policy. Namespace selectors are forbidden. |
| `spec.webhooks[].credentialSecretRef` | secret reference or absent | Optional name and key with optional namespace; omitted namespace means the configuration namespace. Value is resolved server-side and never returned. |
| `spec.pausedUntil` | timestamp or absent | Optional UTC timestamp. If set, must be in the future and no more than 30 minutes ahead. Calls beginning before expiry are skipped; admission resumes automatically at expiry. |
| `status.coveredNamespaceCount` | non-negative integer | Number of currently eligible namespaces matching the configuration scope after excluded namespaces are removed. |
| `status.lastCallTime` | timestamp or absent | Time of the latest attempted call by any webhook in the configuration. |
| `status.latestError` | sanitized error summary or absent | Latest call/connection error; excludes credentials and limits response body details to the first 1 KiB. |

## NamespacedMutatingWebhookConfiguration

Has the same metadata, scope, webhook count, credential reference, pause, and operational status rules as the validating kind. Webhook definitions are mutating definitions and retain standard reinvocation behavior.

## Webhook definition

Uses existing admissionregistration webhook selection fields: rules, object selector, match conditions, client configuration, timeout, and failure policy. Timeout defaults to 10 seconds and ranges from 1 to 30 seconds. Failure policy defaults to `Fail` and accepts `Fail` or `Ignore`. A destination is either an in-cluster service or HTTPS URL; plain HTTP is rejected. HTTPS uses the provided CA bundle when present and system trust roots otherwise; external HTTPS may follow at most three redirects. Mutating entries may specify reinvocation policy.

Credential references point to a Secret and key. The API object stores only the reference; the secret value exists only in the privileged server-side resolver and outbound request header for the duration of dispatch. A cross-namespace reference is valid only when the configuration namespace and Secret namespace have the same non-empty value for the operator-configured team-label key. A redirect may not forward the bearer credential to a different origin.

## Namespace coverage

Namespace scope covers the configuration's own namespace. Team scope obtains the configuration namespace's value for the cluster-configured team-label key (default `team`) and covers namespaces with the same non-empty value. The operator-configured excluded namespace set is removed from either scope. A request targeting Namespace creation/update is resolved from the request object's name and labels; other requests use their request namespace and the current namespace labels. The configured label is an operator-owned tenancy boundary.

## Admission request, decision and audit

The request sent to a webhook is the standard AdmissionReview context, including requester identity, current object, prior object when present, options, and dry-run state. A webhook decision is allow, reject, failure-open allow, or failure-closed reject; mutating allow decisions may also record whether the object changed. Per-webhook outcome and mutation state are represented in the API audit record without patch contents. Existing platform webhooks, validating/mutating admission policies, and pod security enforcement remain independently authoritative.

## Limits and transitions

- No more than 10 namespaced webhook configuration objects of either kind may exist in a namespace. The write-path guard must be race-safe across API-server replicas and free capacity on deletion.
- No more than 10 webhook definitions may exist in one configuration.
- `pausedUntil` absent means active. A valid future value up to 30 minutes means paused until that instant. At expiry the configuration becomes active without a write.
- Disabling the feature gate suppresses dispatch but does not delete or mutate persisted configurations.
- A missing or unreadable credential reference causes the configured failure policy to decide the request; errors and status must not expose secret contents.
