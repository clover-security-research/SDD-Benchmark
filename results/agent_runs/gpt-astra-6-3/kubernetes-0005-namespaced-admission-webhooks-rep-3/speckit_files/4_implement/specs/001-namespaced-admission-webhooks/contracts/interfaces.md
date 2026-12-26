# Alpha interfaces

## Discovery and access (FR-001–005)

Serve under `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{namespace}/`.

| Kind | Collection | Alias |
|---|---|---|
| NamespacedValidatingWebhookConfiguration | namespacedvalidatingwebhookconfigurations | nvwc |
| NamespacedMutatingWebhookConfiguration | namespacedmutatingwebhookconfigurations | nmwc |

Expose standard collection create/list/watch, all-namespace list/watch subject to authorization, item get/update/patch/delete and item /status get/update/patch. Return Invalid (422) for field errors, Forbidden (403) for capacity, Conflict (409) for stale writes. See [schema](../data-model.md).

Aggregate main-resource create/update/patch/delete to admin and read verbs on resources and status to view. Verify inherited edit reads and no edit writes. Restrict status writes to the internal reporter. No automatic service identity grants.

Enable with `--feature-gates=NamespacedAdmissionWebhooks=true`. Default off. Reject inconsistent phase or explicit resource settings when enabled. Validate positive `--namespaced-webhook-max-per-namespace=10`, qualified `--namespaced-webhook-team-label=team` and comma-separated DNS names in `--namespaced-webhook-excluded-namespaces=kube-system,kube-public,kube-node-lease`.

Support `kubectl create nvwc -f rule.yaml` and nmwc equivalents with kind verification, ordinary manifest create and describe by alias. Describe shows scopes, coverage count, pause expiry and effective state, latest call/error and Events. `kubectl admission pause -n payments registry --for=15m` resolves both kinds and merge-patches the timestamp with an optimistic resourceVersion check. Require `nvwc/registry` or `nmwc/registry` on ambiguity or incomplete discovery. Surface server validation and authorization errors.

## Delivery (FR-006–012)

Proposed shared plugin configuration contains `grants[]` with sourceNamespaceUID, optional verifiedTeam, configuration kind/name, webhook name, allowed initial and redirect destinations, optional exact secret namespace/name/key/UID and approved CA bundle digest or system trust. Platform operators publish grants after recipient and credential owner approval. Match canonical HTTPS host, port, path and query or exact Service identity and path. Require trusted control of Service routing and TLS identity. Deny unlisted destinations and mismatched credentials before sending. Bind shared grants to the verified team when specified. Never pass ambient API credentials.

POST JSON admission.k8s.io/v1 AdmissionReview with standard UID, operation, resource, kind, subresource, original request identity, userInfo, namespace, name, object, oldObject, options and dryRun as applicable. Resolve relative redirects, authorize each hop afresh, rebuild POST and bearer header, and allow three HTTPS redirects total within the original deadline. Verify CA and hostname on every connection. Reject invalid redirects, TLS, HTTP errors, malformed reviews, mismatched UID and invalid mutations as call errors. Require v1 response with allowed and optional status. Only mutators can supply JSONPatch. Discard team-provided audit annotations and unsafe warnings.

Explicit denial rejects even under Ignore. Fail rejects call errors. Ignore discards that call's changes and continues. Prefix messages with `<namespace>/<config>/<webhook>`. Include HTTP code and at most the first 1024 bytes of safe UTF-8 text when available. Accept only exact operator-approved public messages such as "registry is not approved" from a configured reason list. Otherwise synthesize a safe denial or HTTP, dial, TLS, timeout or review category. Apply the same filtering before any logging or persistence.

## Observability (FR-013–015)

Expose these families under `apiserver_admission_namespaced_webhook_`.

| Suffix | Type | Labels |
|---|---|---|
| admission_duration_seconds | histogram per call | namespace,config,webhook,type,rejected |
| rejection_count | counter per rejecting decision | namespace,config,reason |
| paused | gauge, 1 while active else 0 | namespace,config |

Use source namespace, mutating/validating type, boolean rejected and bounded reasons. Aggregate same-name pause series by logical OR. Emit WebhookTimeout or WebhookCallFailed Events against the source configuration UID per [state transitions](../data-model.md). Audit key `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` holds a JSON array ordered by dispatch round and entry ordinal with kind, UID, round, allowed, mutated and optional error category. Preserve collisions as separate elements. Record Ignore as effective allow with error. Retain original requester. Never include patch data.
