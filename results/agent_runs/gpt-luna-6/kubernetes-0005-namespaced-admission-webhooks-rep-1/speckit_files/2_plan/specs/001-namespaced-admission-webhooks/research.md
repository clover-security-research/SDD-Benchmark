# Research: Namespaced Admission Webhooks

## Decisions

### API and storage

- **Decision:** Add two distinct built-in API resources to `admissionregistration.k8s.io/v1`, backed by internal hub types in `pkg/apis/admissionregistration`. Register them through the existing API machinery and `pkg/registry/admissionregistration/rest` paths. Generate serialization, deepcopy, lifecycle, OpenAPI, discovery, and client artifacts with the repository generators.
- **Rationale:** Kubernetes API source types live in `staging/src/k8s.io/api`; built-in REST storage and internal types live in `pkg/`. Existing admissionregistration resources are wired by `RESTStorageProvider` and `APIResourceConfigSource`.
- **Alternatives considered:** Reusing `ValidatingWebhookConfiguration` and `MutatingWebhookConfiguration` is unsuitable because those resources are cluster scoped, use cluster-wide names, and do not have the required scope, pause, or status fields. CRDs do not provide the required built-in API registration and admission-stage integration.

### Admission runtime and matching

- **Decision:** Add a namespaced configuration manager and matcher to the existing mutating and validating webhook stages. Reuse webhook request conversion, transport, review-version negotiation, and call machinery where practical, but keep separate namespaced accessor types and the team-scope matcher. Index configurations by their owner namespace and by `(team-label-key, team-label-value)`; use the submitted Namespace object for Namespace create/update matching and cached Namespace metadata for other requests.
- **Rationale:** `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic` already owns webhook matching and configuration plumbing. The current selector matcher does not implement the feature's single team label, excluded namespace list, Namespace update semantics, or covered namespace lookup. Indexing allows a fast path when no matching configuration exists.
- **Alternatives considered:** Treating team scope as `namespaceSelector` permits arbitrary labels and does not naturally use a Namespace update's submitted labels. A new independent admission plugin for namespaced mutation risks breaking cross-set reinvocation; integrating dispatch into the existing mutating webhook stage preserves the common reinvocation context.

### Mutation and validation order

- **Decision:** Run cluster mutating webhooks before namespaced mutating webhooks within the existing mutating webhook stage, sharing its reinvocation context. Run namespaced validating webhooks after the current cluster validating webhook stage and alongside the existing final-object policy checks, with the exact plugin ordering covered by integration tests.
- **Rationale:** The dispatcher and plugin order are implemented in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/{mutating,validating}` and `pkg/kubeapiserver/options/plugins.go`. A separate mutation plugin would not share the existing per-round reinvocation machinery.
- **Alternatives considered:** Relying on generic plugin registration order alone is not sufficient to guarantee a single final object and reinvocation across both webhook sets.

### Operator configuration and feature gate

- **Decision:** Add `NamespacedAdmissionWebhooks` as an alpha, disabled-by-default feature gate. Add validated kube-apiserver options for the team label key (default `team`), excluded namespaces (default the three system namespaces), and combined validating-plus-mutating configuration limit per namespace (default 10). Keep the per-object webhook cap at 10 and existing timeout/failure-policy defaults in API defaulting and validation.
- **Rationale:** Feature gates are defined in `pkg/features/kube_features.go`; kube-apiserver options are validated and passed into admission initialization. Operator configuration must be consistent across all API server replicas.
- **Alternatives considered:** Per-configuration label keys or namespace selectors would let teams choose coverage labels, contrary to FR-006. Persisting effective operator settings on individual objects would make a cluster-wide setting inconsistent after configuration changes.

### Credential references

- **Decision:** Resolve referenced Secret keys through a privileged apiserver-side Secret reader, never copy credential bytes into API objects, status, events, audit annotations, metrics, or logs, and redact the exact credential from diagnostic response text. A cross-namespace Secret must explicitly opt in to the referencing configuration namespace and destination through owner-controlled Secret metadata; same-namespace credentials need no cross-namespace grant. Validate the initial and every redirect destination against that grant before forwarding credentials.
- **Rationale:** A configuration writer who can choose both a credential reference and an arbitrary HTTPS endpoint can otherwise exfiltrate a shared platform token. Redirects are another exfiltration path if credentials follow an unapproved origin. This preserves the requirement that teams need no Secret `get` permission while making shared credential use an explicit grant from the Secret owner.
- **Alternatives considered:** Requiring the team administrator to read the Secret defeats FR-011. Allowing every cross-namespace reference without destination restriction exposes any referenced credential to an arbitrary endpoint. A new grant API would add a third resource kind and broad authorization machinery; owner-controlled Secret metadata is the smaller first implementation.

### Status, events, and observability

- **Decision:** Add a read-only status subresource and a rate-limited, asynchronous status reporter for latest call time, latest sanitized error, and covered namespace count. Emit rate-limited Events for repeated failures/timeouts. Record per-call audit outcomes and metrics in the admission path. Do not put mutation patch bytes in central audit annotations.
- **Rationale:** Existing admissionregistration policy storage demonstrates a separate status REST strategy. Synchronous status writes on every request would add admission latency and write contention. Existing webhook dispatchers already provide hooks for request tracing, metrics, and audit annotations, but not the required persisted status/event lifecycle.
- **Alternatives considered:** A controller that only watches configuration objects cannot derive per-call details without another reporting channel. Writing status synchronously from the dispatch path risks recursive admission and hot-object contention.

### CLI and compatibility

- **Decision:** Support normal manifest-based `kubectl apply/create -f`, `get`, and `describe` by registering discoverable resources and the short names `nvwc` and `nmwc`. Add a focused `kubectl pause` workflow that validates and sets `spec.pauseUntil`; do not add one-off create generators because complete webhook rules, selectors, conditions, and client configuration are better represented as manifests.
- **Rationale:** `kubectl` already handles discovered API resources generically. REST resources expose short names through `rest.ShortNamesProvider`. A dedicated pause operation is needed to calculate a bounded time and avoid hand-authored invalid timestamps.
- **Alternatives considered:** Bespoke create generators duplicate a large API schema in CLI flags. A plain annotation or unvalidated patch cannot enforce the 30-minute maximum.

## Repository patterns reviewed

- API source and registration: `staging/src/k8s.io/api/admissionregistration/v1`, `pkg/apis/admissionregistration`, `pkg/apis/admissionregistration/install/install.go`.
- REST storage and API group registration: `pkg/registry/admissionregistration/rest/storage_apiserver.go`; status storage pattern: `pkg/registry/admissionregistration/validatingadmissionpolicy/storage/storage.go`.
- Webhook managers and runtime: `staging/src/k8s.io/apiserver/pkg/admission/configuration/` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/{generic,mutating,validating}/`.
- Feature gates and plugin order: `pkg/features/kube_features.go` and `pkg/kubeapiserver/options/plugins.go`.
- CLI command registration: `staging/src/k8s.io/kubectl/pkg/cmd/`.

## Risks and implementation constraints

- Adding built-in API types touches generator inputs and many generated outputs. Hand-editing generated files is prohibited; use `make update` and inspect generated diffs.
- The status reporter must coalesce updates, avoid recursive status admission, sanitize secret values, and tolerate multiple API server replicas reporting concurrently.
- Team membership is dynamic: namespace label changes affect the next request, and Namespace update requests must use the submitted labels rather than stale informer state.
- The per-namespace cap is shared across both configuration kinds; enforce it atomically at storage validation to avoid concurrent creates exceeding the configured maximum.
- Cross-namespace Secret grants and destination checks are security boundaries and must fail closed when missing, malformed, or stale.
- The feature gate controls admission evaluation, not persistence or discovery; disabled clusters retain objects but must make no namespaced webhook calls.
