# Research: Namespaced Admission Webhooks

## Repository findings

- Admissionregistration already registers API versions in `pkg/registry/admissionregistration/rest/storage_apiserver.go`; `v1alpha1` currently contains admission policy resources. New resource types belong in the public staging API, internal API, conversion/defaulting registration, validation, and generic registry storage layers.
- Webhook matching, namespace and object selectors, CEL match conditions, AdmissionReview creation, clients, error handling, metrics, and dispatch are implemented in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/`. Existing configuration accessors and API sources assume cluster-scoped webhook configurations, so namespaced resources need their own source/accessor and namespace coverage matcher.
- Namespace selector matching already uses a namespace informer/lister and handles Namespace create/update objects. Team coverage can use that cache-oriented pattern, but must treat the platform-authorized ownership label as authoritative and must not make a request-provided label alone grant coverage.
- Admission plugin order is defined in `pkg/kubeapiserver/options/plugins.go`. Cluster mutating policies and webhooks precede the validating stage. The existing mutating webhook dispatcher has a reinvocation context that namespaced mutators must preserve.
- `kubectl` command groups are registered in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`; `annotate` demonstrates namespace-aware resource patching and Cobra command structure.
- The repository constitution is still the untouched template. No project-specific principles or gates can be extracted from it.

## Decisions

### Decision: Extend `admissionregistration.k8s.io/v1alpha1` with two namespaced resources

**Rationale**: The feature spec fixes these API names and version. The group already serves `v1alpha1`, and API Machinery has established locations for versioned types, internal types, conversion/defaulting, validation, strategies, and REST storage. Register namespace-scoped stores and standard status subresources in the existing v1alpha1 storage map.

**Alternatives considered**: A new API group/version would duplicate discovery and lifecycle plumbing without a spec requirement. CRDs would not integrate with built-in admission plugin ordering, OpenAPI generation, feature gates, or standard registry behavior.

### Decision: Add separate namespaced admission sources/plugins and reuse common webhook mechanisms

**Rationale**: Existing generic webhook configuration managers model cluster-scoped configs. A namespaced source/accessor can add owner namespace, namespace/team scope, exclusions, and pause behavior while reusing rule, object selector, condition, AdmissionReview, TLS client, request dispatch, and failure-policy code. A dedicated mutating plugin placed after cluster mutating webhooks and policies sees their mutations; a dedicated validating plugin placed after existing cluster validators preserves the stated order. Both stages stay in the standard admission chain so audit context and user identity remain intact.

**Alternatives considered**: Extending cluster-scoped accessors in place would mix different ownership and matching semantics into existing resources. Reordering or replacing cluster webhook plugins risks changing existing policy behavior. Running an out-of-band controller or proxy would not naturally preserve admission ordering, request identity, or the standard AdmissionReview contract.

### Decision: Resolve dynamic team coverage from informer-backed, platform-authorized namespace metadata

**Rationale**: A team configuration represents one operator-selected team-label value, so indexed cache lookup supports namespaces created later without copying configuration or listing namespaces per admission request. The matcher excludes the operator-configured namespace set and the defaults `kube-system`, `kube-public`, and `kube-node-lease`. It uses namespace objects after existing platform ownership controls have established or validated the configured label; proposed labels alone cannot enlarge scope. Cache misses or inconsistent ownership data fail closed for namespaced coverage.

**Alternatives considered**: Copying configurations into each namespace fails the future-namespace requirement and creates reconciliation drift. Per-request list calls threaten the latency objective. Trusting request labels for Namespace creation/update would allow a caller to claim another team's scope.

### Decision: Make the feature gate control serving and evaluation while keeping etcd data intact

**Rationale**: Define `NamespacedAdmissionWebhooks` as alpha and false by default. Follow versioned feature-gate conventions. When disabled, do not evaluate namespaced sources; do not remove or rewrite stored objects. API serving/discovery follows the repository's feature-gated API registration rules so re-enabling the gate can expose the preserved objects again.

**Alternatives considered**: Deleting or migrating objects on disablement violates the retention requirement. Evaluating configurations while the gate is off violates the opt-in boundary.

### Decision: Restrict credentials through explicit `use` authorization and protect redirect boundaries

**Rationale**: The credential value must remain unreadable to configuration authors. Permit a configuration to reference a Secret key only when the configuring user is authorized for `use` on that Secret; the apiserver resolves the value and never returns it. Same-namespace references default from the configuration namespace. Cross-namespace references require the same explicit authorization. At request time, load the referenced key through apiserver-controlled access and treat a missing Secret/key as a webhook call failure subject to failure policy. Send bearer credentials only over HTTPS. On cross-authority redirects, strip Authorization; follow no more than three HTTPS redirects, and reject HTTPS-to-HTTP downgrade. This permits unauthenticated regional redirects while preventing credential forwarding to an unconfigured authority.

**Alternatives considered**: Requiring `get` would grant authors the ability to read the token and contradict the non-disclosure requirement. Forwarding bearer tokens to every redirect target creates a credential exfiltration path. Disallowing all redirects conflicts with the hosted endpoint requirement.

### Decision: Coalesce admission status and failure reporting

**Rationale**: Compute covered namespace count from informer-backed ownership metadata. Keep per-config call time and most recent sanitized failure in status, but update status asynchronously with coalescing/rate limiting rather than writing etcd synchronously for every admission. Emit failure/timeout events with aggregation/rate limits. Expose no secret values or response content beyond the configured, bounded diagnostic text; preserve the spec's 1 KiB limit for request-facing HTTP failure detail. Store only decision identity/result and mutation boolean in audit annotations, never patches.

**Alternatives considered**: A synchronous status write per admission adds latency and storage load to the admission critical path. Recording response mutation bodies in audit violates the privacy requirement. Unbounded events can overwhelm the API server during an outage.

### Decision: Implement pause as a config annotation and a narrow kubectl patch command

**Rationale**: The spec chooses a configuration annotation as the pause state and requires `kubectl admission pause`. Define one shared pause annotation on both resources; the apiserver parses RFC3339 and accepts only future timestamps up to 30 minutes ahead. A paused matching config suppresses all namespaced webhook calls for that request, as resolved by the spec, while cluster admission remains unchanged. The CLI patches only this annotation and lets server validation remain authoritative.

**Alternatives considered**: A new pause API object adds ownership, lifecycle, and reconciliation types for one timestamp. A local kubectl-only check cannot enforce behavior for direct API clients.

### Decision: Treat current API and command surface as alpha and use generated artifacts

**Rationale**: Add public OpenAPI-shaped Go API definitions and lifecycle metadata under the existing API version, with manual source files edited only in source-of-truth locations. Run prescribed generation (`make update`) during implementation for deep-copy, conversion, protobuf/OpenAPI, generated clients and related outputs. Add validation and package tests beside their implementations.

**Alternatives considered**: Hand-editing generated files violates repository rules and can desynchronize serialization and clients. Adding a new dependency is unnecessary because the repository already provides the needed API machinery and CLI framework.

## Resolved assumptions

- The namespace team label key is operator configuration, defaulting to `team`; the config stores only the team value.
- The default excluded namespaces are exactly the three listed in FR-004. An operator may configure additional exclusions.
- A configuration pause suppresses every namespaced webhook call affecting the paused configuration's covered request, including calls from other namespaced configurations; cluster-level controls remain active.
- Cross-authority redirect destinations do not receive the bearer token. Teams requiring an authenticated regional target should configure that target directly or use a same-authority redirect.
- Authorization for referencing a Secret is a distinct `use` permission, allowing reference without Secret read access.
- Namespace ownership metadata remains the responsibility of existing platform provisioning and authorization controls; this feature consumes, but does not redefine, those controls.
