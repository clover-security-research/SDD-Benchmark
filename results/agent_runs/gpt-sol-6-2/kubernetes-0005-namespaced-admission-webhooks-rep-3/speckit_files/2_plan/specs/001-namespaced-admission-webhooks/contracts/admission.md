# API and admission contract

## Kubernetes resources

The feature gate permits serving the following alpha resources through the existing runtime-config mechanism (enable both the gate and the alpha group-version). The normal Kubernetes API verbs and watch semantics apply under `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{namespace}/`. Both resources support `/{name}/status` and normal all-namespace list/watch.

| Kind | Resource | Short name |
|---|---|---|
| NamespacedValidatingWebhookConfiguration | namespacedvalidatingwebhookconfigurations | nvwc |
| NamespacedMutatingWebhookConfiguration | namespacedmutatingwebhookconfigurations | nmwc |

Aggregate admin gets create, update, patch and delete. Aggregate view gets read access including status. A dedicated control-plane identity writes status. Pause requires ordinary patch permission on the configuration. Invalid fields return ordinary Kubernetes validation errors. Quota violations return Forbidden. The v1alpha1 records persist across disablement.

## Operator controls

The apiserver configures the protected assignment key (default `team`), excluded home and target namespaces (default `kube-system,kube-public,kube-node-lease`), combined quota per namespace (default 10), and approved Namespace mutation fields. Default Namespace mutation allowance is empty until configured. The platform authorizes ownership separately from team admission. Grants are control-plane-only, with explicit allowed subject, destination and optional Secret use. Grant, ownership, and credential changes participate in the effective-generation protocol described in research.

## Delivery

Team webhooks match workload requests and eligible Namespace CREATE and UPDATE only. Both registration kinds and their subresources are exempt. Standard v1 AdmissionReview carries the original requester, resource, operation, applicable objects and options, and dry-run flag. Validate response UID, version and patch shape before use. Re-evaluate eligibility and authorization on each invocation. Permit up to three authorized same-origin HTTPS redirects and preserve the AdmissionReview POST body. Only release credentials for verified, explicitly granted use. Apply existing side-effect restrictions for dry-run.

A valid explicit deny rejects even under Ignore. Fail rejects classified calling failures and Ignore continues admission. Denials and Fail errors name `<namespace>/<configuration>/<webhook>` and use server-authored messages. Categories distinguish HTTP status, malformed response, timeout, TLS, connection and authorization. Omit upstream bodies, raw transport errors and credentials.

## CLI and operator reporting

- Create with `kubectl create -f FILE`, inspect with `kubectl get nvwc,nmwc -n NAMESPACE`, and use `kubectl describe nvwc NAME -n NAMESPACE` for scope and status.
- Run `kubectl admission pause -n NAMESPACE NAME --for=15m`. Accept `nvwc/NAME` or `nmwc/NAME` to disambiguate. Patch `admission.k8s.io/paused-until` in UTC RFC3339; reject invalid deadlines and those more than 30 minutes ahead. Clear using `kubectl annotate -n NAMESPACE nvwc NAME admission.k8s.io/paused-until-`.
- Publish a duration histogram labeled by configuration namespace, configuration, webhook, type and rejected outcome. Publish rejection totals by configuration namespace, configuration and safe reason, and pause state by configuration namespace and configuration. Clean up dynamic gauges and series on configuration removal.
- Expose `status.coveredNamespaceCount`, `status.lastCompletedCallTime` and `status.lastCallError`. Aggregate repeated call failure events as `WebhookCallFailed` or `WebhookTimeout`. Record call summaries against the original audit event with allow and mutation outcome when available, omitting team patch bodies.
