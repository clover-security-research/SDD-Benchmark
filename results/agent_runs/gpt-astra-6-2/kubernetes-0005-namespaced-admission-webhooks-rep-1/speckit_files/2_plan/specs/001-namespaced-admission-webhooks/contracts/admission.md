# Alpha API and admission contracts

## Discovery and commands

The group/version is admissionregistration.k8s.io/v1alpha1. The resources are namespacedvalidatingwebhookconfigurations (nvwc) and namespacedmutatingwebhookconfigurations (nmwc). For each plural R, serve the collection at `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{namespace}/{R}` with POST, GET and watch. Support the standard all-namespaces list/watch and named GET, PUT, PATCH and DELETE. Serve GET, PUT and PATCH on the named status subresource, with writes reserved to the observation writer. Use ordinary Kubernetes object metadata, validation errors, optimistic concurrency, pagination and watch semantics. See [fields and defaults](../data-model.md).

Aggregate main-resource writes (create, update, patch, delete) to admin. Aggregate get/list/watch for both resources and status to view. Bindings determine namespaces. A status write grant is independent of pause authority. Existing broader RBAC grants retain their normal meaning.

Support `kubectl create nvwc NAME --webhook-file=ENTRY -n NS` and nmwc with repeatable YAML entry files. Manifest-based create continues to work. Describe both kinds with coverage, pause, last call and last error. Pause accepts a bare name if unique, or nvwc/name or nmwc/name. Resolve identity under the caller's credentials and patch the deadline with an object version precondition. Report both kind choices on ambiguity. Reject invalid durations and timestamps more than 30 minutes ahead. Team plugins skip authorized recovery-only writes (deadline change/removal) and deletions of either kind across all origins, including during outages. Other changes in the same patch receive normal processing.

## Operator interface

NamespacedAdmissionWebhooks is alpha at 1.39 and off by default. With the gate on enable the two namespaced plugins and resources by default, respecting explicit API/plugin options. With it off suppress discovery, storage mounting and dispatch for these resources. Keep objects and capacity records in storage. All API servers must use consistent settings.

| kube-apiserver option | Default |
| --- | --- |
| --namespaced-webhook-team-label | team |
| --namespaced-webhook-excluded-namespaces | kube-system,kube-public,kube-node-lease |
| --namespaced-webhook-max-per-namespace | 10 |

Use the same operator-owned AdmissionConfiguration policy file for NamespacedMutatingAdmissionWebhook and NamespacedValidatingAdmissionWebhook. Proposed component config kind NamespacedWebhookPolicy, apiserver.config.k8s.io/v1alpha1. Its provisioners bind exact users/groups to allowed old/new teams (including unowned). Its grants bind a team or origin Namespace UID to allowed target scopes, operations, group/resource/subresource and destinations. Include explicit credential triples, permitted patch paths/business label keys and audience-approved diagnostic strings per grant. Service grants identify namespace/name/port/path and trusted backend network or platform-controlled Service identity. URL grants specify HTTPS host, port, path and approved network ranges. Authenticate platform control of routing and prevent tenant-selected CA bundles from substituting an identity for shared-credential endpoints by binding acceptable trust roots to the grant. Missing grants allow no data or credential release. Validate conflicting settings on startup. Policy revisions are deployed through coordinated control-plane configuration.

## Wire protocol and response

Send a JSON admission.k8s.io/v1 AdmissionReview via HTTPS POST with standard UID, kind/resource/subresource, request equivalence fields, operation, namespace/name, userInfo, object/oldObject, options and dryRun as applicable. Evaluate grants over **all** disclosed versions and data, including subresources and old objects. Grant checks apply to the receiving service independently of requester privilege. Explicitly approved Secret reviews carry complete data. Enforce dry-run sideEffects semantics.

Reauthorize normalized destination, resolved dial address, TLS identity/trust, data and any Secret binding before each send. Only then attach the selected key as a bearer token. Never reuse API server credentials, proxy authorization or cookies. Implement up to three approved HTTPS redirects by replaying the same review as POST, bounded by the original timeout (default 10 s, range 1–30). Reject userinfo, ambiguous addresses, unsupported schemes or unauthorized paths before sending. Bind address validation to the actual dial. Bound credential caching to five minutes including deletion and read failure. Expired values cannot be used as fallback.

Require a valid v1 response with matching UID and decision. Mutators can return JSONPatch. Apply to a copy, enforce delegated fields and platform invariants, then publish atomically. Ignore cannot permit an unauthorized mutation. An explicit denial always rejects. Call failures obey Fail (default) or Ignore. Prefix errors with namespace/config/webhook and preserve the safe denial status.message. For HTTP failures or invalid reviews include HTTP status and at most the first 1024 bytes of audience-approved printable response text. Otherwise retain only the category and actionable sanitized detail. Use an operator-approved message vocabulary for upstream free text, including denial messages. Never expose Secret contents, request payloads, raw transport errors or unverified service-supplied annotations/warnings through secondary channels.

## Observation

Emit WebhookTimeout or WebhookCallFailed on the owning configuration for repeated failures, with rate limiting. Export apiserver_admission_namespaced_webhook_admission_duration_seconds{namespace,config,webhook,type,rejected}, apiserver_admission_namespaced_webhook_rejection_count{namespace,config,reason} and apiserver_admission_namespaced_webhook_paused{namespace,config}. Remove stale series on deletion and compute active pause using the deadline. Attach namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook> to the original request audit event. Buffer an ordered JSON array of per-invocation records (kind, round, ordinal, allowed, mutated and call-failure category when applicable), then publish once per key so repeated invocations and same-name configurations retain distinct outcomes. No team patch bytes in audit annotations.
