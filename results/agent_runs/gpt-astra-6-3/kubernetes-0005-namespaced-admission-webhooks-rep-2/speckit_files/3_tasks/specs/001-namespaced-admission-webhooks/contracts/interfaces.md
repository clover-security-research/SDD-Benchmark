# Interface contracts

## API and commands

Under `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{namespace}/` serve the following collections only with NamespacedAdmissionWebhooks enabled (alpha, false by default).

| Kind | Collection | Alias |
|---|---|---|
| NamespacedValidatingWebhookConfiguration | namespacedvalidatingwebhookconfigurations | nvwc |
| NamespacedMutatingWebhookConfiguration | namespacedmutatingwebhookconfigurations | nmwc |

Support standard list/watch including all namespaces, create, named get/update/patch/delete and named /status get/update/patch. Aggregate read verbs including status into view and main resource writes into admin. Grant admin the separate pause verb on the main resource. Check it for annotation additions, changes and removal including create, apply and full replacement. Edit or view alone cannot pause. Invalid input returns Invalid, missing authority or quota returns Forbidden.

`kubectl create nvwc NAME -n HOME --webhook=NAME --url=HTTPS_URL --resource=pods --verb=CREATE` creates one v1, sideEffects None entry. Support nmwc identically and standard file input through create -f. Describe both aliases with scope, destination, pause and status, omitting credential values. `kubectl admission pause -n HOME NAME --for=15m` resolves both kinds, requires nvwc/NAME or nmwc/NAME on collision and patches the annotation with a resourceVersion precondition. Reject nonpositive or over-30-minute durations. Server validates changed admission.k8s.io/paused-until as future RFC3339 within 30 minutes. Exempt authorized pause-only writes and deletion of these configurations from team checks, retaining all platform checks.

## Operator policy

| Flag | Replacement default |
|---|---|
| --namespaced-webhook-team-label | team |
| --namespaced-webhook-excluded-namespaces | kube-system,kube-public,kube-node-lease |
| --namespaced-webhook-max-per-namespace | 10 |

Validate label key, namespace names and positive limit. Use identical operator-owned plugin configuration on all servers. Proposed policy inputs are trusted provisioner usernames, verified membership records (UID, owner), pending creation approvals (name, owner, provisioner, single-use identity), and grants binding home UID or verified team to recipients, resource/data classes and optional exact Secret namespace/name/key. Provisioning maintains authoritative live records in a platform-only store (ConfigMaps in platform-policy referenced by plugin configuration, with resourceVersion-conditional updates). Consume creation approvals only on real creates, bind to resulting UID through provisioning reconciliation and reject stale approvals. Dry run never consumes them. Require credential-owner approval for shared grants. Missing grants deny delivery. Protect the configured ownership label and all pod-security.kubernetes.io/ labels against team patches, including removal and parent replacement. Reject violations regardless of Ignore.

## Review exchange

Send admission.k8s.io/v1 AdmissionReview POST with UID, operation, resource/kind and original equivalents, subresource, name, namespace, requester userInfo, full applicable object and oldObject, options and dryRun. Apply standard side-effect checks. Require explicit Secret-data permission before sending either Secret object. Use service DNS identity or URL hostname with supplied CA or system roots. Resolve credentials live using a restricted server identity, including platform-policy grants. Never attach ambient API credentials. Rotation must take effect within five minutes.

Disable automatic redirects. Resolve each Location, require HTTPS, reauthorize recipient, resolved network destination, data and credential before dialing, preserve POST and verify TLS anew. Permit three hops within one deadline. Validate response version, UID and decision and allow only standard mutating JSONPatch. Missing credentials, unauthorized delivery, fourth redirect, transport errors and invalid responses follow Fail or Ignore. Ignore continues remaining checks. Explicit denial always wins.

## Diagnostics

Prefix denials with `<namespace>/<config>/<webhook>`. Render approved safe status.message or category. For HTTP or malformed replies include HTTP status and at most the first 1024 bytes of approved public response text. Use category alone with status if unsafe. Distinguish connection, TLS and timeout. Never propagate bearer data, raw payloads or arbitrary remote annotations into diagnostics, events, logs or audit. Emit WebhookTimeout or WebhookCallFailed per the [state model](../data-model.md).

Under `apiserver_admission_namespaced_webhook_` expose histogram admission_duration_seconds(namespace, config, webhook, type, rejected), counter rejection_count(namespace, config, reason) and gauge paused(namespace, config). For colliding names aggregate paused as any paused. Remove obsolete series on deletion.

Audit each call at `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` with allowed and mutated booleans, kind, round and ordinal. Append a unique ordinal suffix on repeat or collision. Preserve request identity and omit team patches. Test long names against the audit sink.
