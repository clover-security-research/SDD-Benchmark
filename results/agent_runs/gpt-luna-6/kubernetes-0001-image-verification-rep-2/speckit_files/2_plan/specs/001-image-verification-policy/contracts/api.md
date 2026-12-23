# API Contract: Image Verification Policy

## API Group

- Group: `imageverification.k8s.io`
- Version: `v1alpha1`
- Alpha API exposure and admission evaluation require the `ImageVerificationPolicy` feature gate.
- API definitions are authored under `staging/src/k8s.io/api/imageverification/v1alpha1` and published through the normal Kubernetes discovery and OpenAPI endpoints.

## Resources

| Resource | Scope | REST collection path | Purpose |
|---|---|---|---|
| `imageverificationpolicies` (`ImageVerificationPolicy`) | Cluster | `/apis/imageverification.k8s.io/v1alpha1/imageverificationpolicies` | Cluster-authored image matching, trust requirements, validation action, failure behavior, and service configuration. |
| `imageverificationpolicybindings` (`ImageVerificationPolicyBinding`) | Namespace | `/apis/imageverification.k8s.io/v1alpha1/namespaces/{namespace}/imageverificationpolicybindings` | Namespace activation and further workload selection for one cluster policy. |
| `imageverificationtrustparameters` (`ImageVerificationTrustParameters`) | Namespace | `/apis/imageverification.k8s.io/v1alpha1/namespaces/{namespace}/imageverificationtrustparameters` | Namespace-scoped, policy-delegated verification trust inputs. |

Each resource supports standard Kubernetes discovery, `get`, `list`, `watch`, `create`, `update`, `patch`, and `delete` operations as appropriate to its scope. There is no status subresource in the initial alpha contract. Requests are authorized by normal Kubernetes RBAC and namespace scope; a namespace binding cannot alter the referenced policy's action or failure behavior. A namespaced trust-parameter reference must resolve in the binding's namespace and is valid only when the policy permits that delegation.

Field shape, validation, defaults, selectors, and resource relationships are specified in [data-model.md](../data-model.md). Invalid resource schemas, selectors, image globs, CEL rules, trust material, and disallowed references fail API write validation with field-specific errors.

## Pod Admission Contract

- The built-in validating admission plugin evaluates Pod create/update requests and ephemeral-container updates. It inspects regular, init, and ephemeral container image fields without changing any field in the submitted object.
- A Pod is evaluated only when a namespace binding and all policy/namespace/workload selectors match and at least one image matches a policy image pattern.
- Each tag reference is resolved to a registry digest at admission time. Signatures and required attestations are checked against that digest. A reference already containing a digest is verified against that digest.
- Every matching image must pass each applicable enforcing policy. Any failed enforcing policy rejects the admission request with the policy, image, resolved digest when available, and actionable failure reason.
- `Warn` and `Audit` policy failures admit the Pod and produce audit decision summaries. `Warn` also returns a standard Kubernetes warning header. `Audit` does not emit a client warning.
- Registry/trust service errors and timeout follow the policy's `Fail` or `Ignore` behavior. `Ignore` admits and records a distinct fail-open outcome. Namespace skip label `image-verification.k8s.io/skip: "true"` excludes evaluation and records that exclusion.
- Applicable policies are evaluated independently. One enforcing denial rejects the request even if another policy passes or is configured to warn/audit.
- Decision summaries must not contain registry credentials, secret data, private keys, or full attestation payloads. Detailed aggregate operation data is exposed through bounded-label metrics.

## Compatibility and Operational Contract

- The feature is alpha and disabled by default; clusters without the feature gate enabled do not expose the resources or enforce policies.
- Cache keys include the canonical digest and revisions of the policy, binding, and referenced trust parameters. Cache lifetime defaults to five minutes; verification timeout defaults to ten seconds. Mutable tags are resolved on every admission; a digest-pinned reference may reuse the complete verification decision without a registry/trust lookup on a cache hit.
- Registry and trust-service connections originate from kube-apiserver. Operators must provide network reachability and valid trust configuration. Requests honor the admission context deadline and the configured policy timeout.
- The API does not pin or rewrite mutable tags in Pod specs and does not guarantee that the node later pulls the digest resolved during admission.
