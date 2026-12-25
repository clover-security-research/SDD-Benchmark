# Alpha interfaces

## Serving and administration

NamespacedAdmissionWebhooks defaults off. When on, enable both plugins and both resources by default. Serve only under `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{namespace}/` with collections `namespacedvalidatingwebhookconfigurations` (nvwc) and `namespacedmutatingwebhookconfigurations` (nmwc). Support standard create, get, list, watch, update, patch and delete, all-namespace list/watch and named /status. Ignore status on ordinary writes. Restrict status writes to the internal controller. Return Invalid for schema errors and Forbidden for exhausted quota. See [fields](../data-model.md).

| kube-apiserver flag | Default |
|---|---|
| --namespaced-webhook-max-per-namespace | 10 combined, positive integer |
| --namespaced-webhook-team-label | team, qualified label key |
| --namespaced-webhook-excluded-namespaces | kube-system,kube-public,kube-node-lease |

Bootstrap aggregate-to-view grants get/list/watch on configurations and read access to status. Aggregate-to-admin adds create/update/patch/delete on main resources only. Edit inherits view. Preserve existing bindings.

- `kubectl create nvwc NAME -n NS --webhooks-file=entries.yaml` and equivalent nmwc accept an array of entries. Support standard dry-run and output flags. Describe shows entries, deadline and all summary status fields.
- `kubectl admission pause -n NS NAME --for=15m` resolves both resources. On collision require `--kind=nvwc` or `--kind=nmwc`. Explicit kind permits patch without listing. Patch only `admission.k8s.io/paused-until` using RFC3339 UTC. Reject nonpositive CLI durations, malformed timestamps or new deadlines over 30 minutes ahead. Past deadlines are inert. Remove via kubectl annotate with a trailing minus.

## Proposed platform provisioning contract

Use `admission.k8s.io/verified-team` equal to the nonempty configured label. Validate ownership changes after mutation via authorizer verb `verify` on core namespaces by name, including CREATE. Protect removal and changes to either field while verified. Refuse direct transfers until the home has no configurations. Serialize provisioning with config writes during transfer by temporarily withdrawing home write grants and draining pending writes. Suppress Team calls on ownership-changing UPDATE. On CREATE authorize the proposed pair before dispatch and validate it again at completion.

Use the same versioned plugin configuration for both plugins via --admission-control-config-file. Proposed kind NamespacedWebhookConfiguration in apiserver.config.k8s.io/v1alpha1 contains grants[] with homeNamespace, homeUID, optional team, destination (exact HTTPS URL or Service tuple), allowedCIDRs, optional authSecretRef and safeMessages[] (literal public responses). Require a matching grant for every hop, including anonymous calls. A platform administrator records owner approval for local and shared keys including platform-policy. Bind grants to approved Secret identity by UID and reapprove replacements. Roll out identical files to all replicas and drain old replicas before relying on revocation. Missing grants deny delivery. No additional tenant Secret permissions.

## Delivery and observation

POST JSON admission.k8s.io/v1 AdmissionReview with original userInfo, resource, kind, operation, identifiers, options, object, oldObject and dryRun as applicable. Match UID and version, require decision, accept JSONPatch only for mutation. Respect v1 dry-run rules. Follow 301/302/303/307/308 explicitly as POST with unchanged body for up to three authorized HTTPS hops under one deadline. Never reuse Authorization across hops. Use Bearer only from the approved key.

Prefix errors with `<namespace>/<config>/<webhook>`. Explicit rejection always blocks with safe status.message. For errors report HTTP status plus at most 1024 bytes of approved UTF-8 text or a safe timeout, TLS, dial, authorization or invalid-response reason. Replace unapproved content with a fixed explanation. Suppress control characters, credentials, echoed objects, raw URLs, remote warnings and annotations in every sink. Fail blocks and Ignore records then continues. Emit WebhookTimeout or WebhookCallFailed on the configuration per [state transitions](../data-model.md).

Under `apiserver_admission_namespaced_webhook_` publish histogram `admission_duration_seconds{namespace,config,webhook,type,rejected}`, counter `rejection_count{namespace,config,reason}` and gauge `paused{namespace,config}` (1 if either same-name kind is paused). Remove obsolete series. Append ordered {kind,round,ordinal,allowed,mutated,reason} records per `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` and flush once per key into request audit context even on early return. Preserve requester and omit patches.
