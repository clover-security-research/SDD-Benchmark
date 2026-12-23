# Namespaced Admission Webhooks API Contract

## Resources

The API group is `admissionregistration.k8s.io/v1` and serves namespaced resources:

- `namespacedvalidatingwebhookconfigurations` (`nvwc`)
- `namespacedmutatingwebhookconfigurations` (`nmwc`)

Both have normal Kubernetes metadata and a `spec` containing `scope` (`Namespace` default or `Team`), `pauseUntil`, and a `webhooks` list. Webhook entries follow the existing admission webhook rule, selector, condition, failure policy, timeout, side-effect, review-version, and client destination conventions. Mutating entries also include reinvocation policy. Credentials are references to Secret keys; credential values are never part of this API.

Create, read, update, list, watch, and delete use the namespace in the resource URL and standard Kubernetes authorization. Configuration and status are cluster-wide readable when RBAC grants access. Status writes use the `/status` subresource and are reserved to the apiserver reporter.

## Scope matching

- `Namespace` scope covers only `metadata.namespace` of the configuration.
- `Team` scope uses exact equality on the operator-configured label key (default `team`) and the non-empty value on the configuration namespace.
- Namespace requests are evaluated as requests for the Namespace object itself; create/update uses the submitted object labels.
- Excluded namespaces (default `kube-system`, `kube-public`, `kube-node-lease`) and namespaces without a matching team value are not covered.
- Team scope does not accept an arbitrary namespace selector or arbitrary label key.

## Admission behavior

- The feature gate is `NamespacedAdmissionWebhooks`, alpha and disabled by default. Disabling it retains configuration objects and skips their calls.
- Cluster mutations precede namespaced mutations. Reinvocation uses the common mutating webhook cycle. Validation evaluates the final object after mutation and retains all existing cluster admission controls.
- `system:masters` receives no implicit bypass.
- Calls include user info, object, old object when available, options, and dry-run state.
- Destinations may be HTTPS URLs or in-cluster Services in any namespace. HTTPS uses system trust when no CA bundle is configured and follows no more than three redirects.
- Missing or invalid credentials and call failures follow `failurePolicy`. Cross-namespace Secret references require owner-controlled metadata in `admissionregistration.k8s.io/credential-use-grants`: a JSON list of `{namespace, hosts}` entries with exact namespace and hostname matches. Wildcard hosts are not accepted. Each HTTPS redirect hostname must also be granted before a bearer credential is forwarded.

## Limits and status

- Maximum 10 webhooks per configuration.
- Combined configurations per namespace default to 10 and may be set by the cluster operator.
- Timeout range is 1–30 seconds, default 10 seconds; failure policy defaults to `Fail`.
- `pauseUntil` must be a future timestamp at most 30 minutes away. While active, only namespaced webhook calls from that configuration are skipped; expiry restores evaluation automatically.
- Status exposes latest call time, latest sanitized error, and covered namespace count. Repeated call failures and timeouts produce rate-limited Events.

## Diagnostics and audit

A rejection response identifies namespace, configuration, webhook, and rejection message. A call failure identifies the webhook and gives HTTP status plus at most 1 KiB of response body, or connection/TLS detail; secret values are redacted. Audit records include original requester, configuration/webhook identity, allow/reject decision, and mutation boolean. Namespaced mutation patches are not copied into central patch audit annotations.

## CLI workflow

- Create or update either resource from a manifest with `kubectl apply -f FILE` (or `kubectl create -f FILE`).
- Inspect configuration/status using `kubectl get nvwc,nmwc -n NAMESPACE` and `kubectl describe nvwc|nmwc NAME -n NAMESPACE`.
- Pause a configuration with `kubectl pause nvwc|nmwc NAME --for DURATION -n NAMESPACE`; the command writes a bounded `spec.pauseUntil` timestamp.
