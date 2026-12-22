# Alpha interface contracts

## Kubernetes API

| Kind | Plural resource | Alias |
|---|---|---|
| NamespacedValidatingWebhookConfiguration | namespacedvalidatingwebhookconfigurations | nvwc |
| NamespacedMutatingWebhookConfiguration | namespacedmutatingwebhookconfigurations | nmwc |

Resources use `admissionregistration.k8s.io/v1alpha1`. The namespace collection path is `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{namespace}/{plural}`. Support normal create, get, list, watch, update, patch and delete operations, and all-namespace list/watch subject to RBAC. Address status at `/{name}/status` under the collection path. Default view grants include read access to both kinds and their status. Default admin grants include configuration writes. Default edit requires an explicit write grant. Status writes are granted separately to the publishing identity.

The top-level payload has `apiVersion`, `kind`, `metadata`, `webhooks` and read-only `status` on the main resource. Standard webhook fields retain their names and semantics. Add per-entry `scope` with values `Namespace` and `Team`, and optional `clientConfig.bearerTokenSecretRef` with `namespace`, `name` and `key`. Service client settings include namespace, name, path and port, using native defaults for omitted path and port. Consult the [data model](../data-model.md) for validation and defaults.

## CLI

- `kubectl create -n <ns> -f <manifest>` uses generic create with either kind.
- `kubectl describe -n <ns> nvwc/<name>` and the corresponding `nmwc` form display the webhook settings, pause expiry and safe status.
- `kubectl admission pause -n <ns> <name> --for=15m` resolves a unique configuration. If both kinds share the name, the command returns an actionable ambiguity error and accepts `nvwc/<name>` or `nmwc/<name>`. Require an explicitly supplied namespace and a positive duration of at most 30 minutes.

## Dispatch

POST a standard `admission.k8s.io/v1` AdmissionReview with the original requester and applicable request fields. Validate response version and UID. Mutations use standard JSON Patch and protected-field checks. Serial ordering is by configuration name, configuration namespace and entry position. For Namespace CREATE, Namespace scope compares against the target Namespace name, and Team scope uses approved proposed membership. Namespace UPDATE evaluates coverage from the old Namespace.

Accept at most three authorized method-preserving HTTPS redirects within the original timeout. An authorization failure, unusable redirect or invalid response is a call failure. Return explicit denials and fail-closed call failures with the namespace/configuration/webhook identifier and safe diagnostics. An available HTTP status may be included in failure diagnostics.

## Operator policy and telemetry

Use a versioned plugin configuration referenced through kube-apiserver's AdmissionConfiguration. Define the membership label key, authorized membership writers, exclusions, Namespace metadata allowlist, workload protected paths, namespace quota limit and destination and credential grants. Grant subjects are namespace names or trusted team values. Destination and credential changes use a validated, atomically published policy snapshot. Activate with the feature gate and standard alpha API runtime configuration.

Audit annotations identify the configuration namespace, name, webhook, phase and invocation sequence, with allow and mutation outcomes when known. Keep the requester in the standard audit record. Export call-duration metrics by namespace, configuration, webhook, type and outcome, rejections by namespace, configuration and reason, and a pause gauge per configuration. Configuration events distinguish repeated timeouts from other call failures. Use bounded reason categories and safe messages throughout, omitting raw patches, upstream bodies and credentials.
