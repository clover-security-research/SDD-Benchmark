# Alpha interface contract

## Kubernetes API and CLI

Serve `admissionregistration.k8s.io/v1alpha1`. The collection path is `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{namespace}/{resource}`. Resource names are `namespacedvalidatingwebhookconfigurations` (nvwc) and `namespacedmutatingwebhookconfigurations` (nmwc). Support normal namespaced CRUD, patch, list/watch including all-namespace collection reads, and get/update/patch on the named status subresource. Publish discovery, OpenAPI and server-side apply field ownership. Use standard Status responses with field paths for invalid entries, Forbidden on quota exhaustion and Conflict for a stale resourceVersion.

The webhook list is top-level as in v1 cluster configurations. Retain matchPolicy, rules including rule scope, objectSelector, matchConditions, failurePolicy, sideEffects, admissionReviewVersions and other corresponding entry fields, subject to [model invariants](../data-model.md). Entry scope is Namespace or Team. Require support for admission.k8s.io/v1 reviews. Default failurePolicy to Fail and timeoutSeconds to 10 (integer range 1–30). Service port defaults to 443. Example entry:

```yaml
name: registry.payments.example
scope: Team
clientConfig:
  service: {namespace: payments, name: policy, path: /validate, port: 443}
  authSecretRef: {namespace: platform, name: vendor, key: token}
rules:
- operations: [CREATE, UPDATE]
  apiGroups: [""]
  apiVersions: [v1]
  resources: [pods]
sideEffects: None
admissionReviewVersions: [v1]
```

Expose short names to kubectl and accept `kubectl create nvwc -f FILE` and `kubectl create nmwc -f FILE` with manifest-kind validation. Describe shows entry scope, coverage count, latest call, safe error and pause deadline. Aggregate create/update/patch/delete on both resources into admin, and get/list/watch on resources and status into view. Bind the health controller separately for status updates. Standard RBAC namespace bindings delimit these grants.

`kubectl admission pause -n NS [KIND/]NAME --for=15m` resolves both kinds, requires qualification on ambiguity and patches `admission.k8s.io/paused-until` with an RFC3339 UTC time. Reject durations outside (0,30m] in the CLI. The server rejects malformed or changed deadlines over 30 minutes in the future. Removing the annotation resumes immediately. Exempt management requests for the two kinds and their status from both team dispatchers. Existing cluster enforcement still applies.

## Operator and owner authorization

Register alpha gate `NamespacedAdmissionWebhooks`, default false. Enable both new plugins by default with the gate. Options are `--namespaced-webhook-team-label=team`, `--namespaced-webhook-excluded-namespaces=kube-system,kube-public,kube-node-lease` and `--namespaced-webhook-max-per-namespace=10`. Validate label syntax, namespace names and a nonnegative cap. Disabling the gate removes serving and invocation and retains existing data.

Proposed alpha operator policy uses a versioned admission configuration object shared by both plugins (load one validated configuration at startup). Entries identify consumer home namespaces or verified teams, allowed Service identities or HTTPS origins and path boundaries, allowed dial address ranges and an optional exact safe-message catalog. Namespace metadata delegation maps teams to exact label/annotation keys. Reject reserved keys and ambiguous or contradictory entries at startup. Empty policy grants no destinations or delegated keys.

Use the existing authorizer with a synthetic resource attribute: verb `assign`, group `admissionregistration.k8s.io`, cluster resource `webhookteams`, resourceName equal to the team value. A platform ClusterRoleBinding can grant assign on specified resourceNames. Enforce for introducing or removing protected membership, checking both values on transfer, and again on the final Namespace before persistence. For activation, existing labels must be attested by the platform before use (operator bootstrap reconciliation of an approved namespace UID/team inventory). Persist attestation in protected Namespace metadata bound to the current assignment. Ignore unverified legacy labels. Deny team writes to attestation. Membership edits and attestation persist atomically.

The Secret owner publishes `admission.k8s.io/webhook-credential-grants` on the referenced Secret as a JSON array of objects with fields `key`, `consumerNamespaces`, `consumerTeams`, and `destinations` (exact Service identity or normalized HTTPS origin/path). Match the key, at least one consumer and one destination in the same grant. Apply the same rule to local and cross-namespace references. Missing or malformed grants deny token use. Trust write access to that Secret as owner authority. Resolve with a privileged API-server reader on demand so rotation is observed on the next call. Never expose Secret existence or data via lookup diagnostics.

## AdmissionReview exchange

Check authorizations before sending review bytes. Permit verified HTTPS only. Bind TLS name to the approved host or Service DNS name, validate caBundle or use system roots. Reject userinfo, fragments and ambiguous paths. Canonicalize relative Location values, effective ports, hosts and paths before grant checks. Apply operator egress selection and approved address checks at connection time, including service endpoint resolution. Disable implicit proxy credentials, client certificates, cookie jars and automatic redirects. Rebuild each authorized redirected POST, preserving UID and payload and adding the bearer only after reauthorization. Limit the entire exchange to one timeout and three redirects.

Use the existing v1 request builder for userInfo, operation, GVR, subresource, converted kind, object, oldObject, options and dryRun. Full Secret payloads are permitted only on authorized matches. Verify UID, decoded response, allowed and applicable patch semantics. Evaluate Namespace patches on a private copy and compare the full decoded result with the original allowing only delegated key differences. A forbidden change denies admission regardless of requester or failurePolicy. Explicit denials always deny. Ignore skips call failures, including credential, TLS, timeout, redirect and response errors.

Prefix errors with `<namespace>/<config>/<webhook>`. Return safe catalog-matched status.message or response text capped at the first 1024 bytes at a valid UTF-8 boundary. Otherwise give a local reason and HTTP status when available. Use the same boundary for status, events and logs. Suppress untrusted warnings, audit annotations and response bodies outside this contract.

## Telemetry

Expose `apiserver_admission_namespaced_webhook_admission_duration_seconds{namespace,config,webhook,type,rejected}`, `apiserver_admission_namespaced_webhook_rejection_count{namespace,config,reason}` and `apiserver_admission_namespaced_webhook_paused{namespace,config}`. Use bounded reason values. For same-name configurations aggregate the paused gauge by logical OR. Remove obsolete series on configuration deletion. Expiry must update the gauge even without traffic.

Publish WebhookCallFailed or WebhookTimeout Events against the config UID for consecutive call failures, using event aggregation. Update status asynchronously using conflict retries, config UID and ordered observations so delayed workers cannot overwrite newer results. Record explicit denials as successful protocol exchanges with a rejection metric. On the original audit event use `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` with a JSON array of invocation records carrying kind, identity components, sequence, round, allowed and mutated (plus failure outcome for a skipped failure). Append under collisions and serialize once even on early denial. Preserve userInfo and never publish returned team patches under the cluster patch annotations.
