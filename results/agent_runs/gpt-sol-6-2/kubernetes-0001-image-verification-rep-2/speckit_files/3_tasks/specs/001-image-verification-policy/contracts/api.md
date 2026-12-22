# Alpha API and Operator Configuration

## Discovery and lifecycle

The native API serves standard Kubernetes list/watch, get, create, update, patch and delete operations under `/apis/policy.k8s.io/v1alpha1`, subject to the `ImageVerificationPolicy` feature gate and Alpha runtime configuration.

| Kind | Resource path relative to the API version | Scope |
| --- | --- | --- |
| ImageVerificationPolicy | `/imageverificationpolicies` | Cluster |
| ImageVerificationPolicyBinding | `/namespaces/{namespace}/imageverificationpolicybindings` | Namespace |
| ClusterImageVerificationPolicyBinding | `/clusterimageverificationpolicybindings` | Cluster |

Policies and cluster bindings require administrator-granted cluster permissions. Namespace administrators can manage namespaced bindings with explicit namespace RBAC. No bindings activate automatically, including in control-plane namespaces. The TrustBundle CRDs are optional operator-installed assets, with separate cluster and namespace resources in `image-verification.k8s.io/v1alpha1`.

## Fields and validation

- `imagePatterns` are whole-reference, case-sensitive patterns. `*` stays within a slash-delimited component, and `**` may cross slashes. Reject unsupported glob syntax and malformed patterns with field-specific errors.
- `matchResources` allows Pod operation filters, object labels, and namespace labels on tenant activation. Binding constraints can only narrow policy matches. For mandatory activation, require policies without label selectors and enroll exact namespace names.
- `trust` is a union with `key` and `keyless`. Key mode selects inline public PEM keys or a delegated parameter key. Keyless mode selects the public trust profile by default or a permitted private profile/TrustBundle and can require issuer/SAN identity pairs. Match issuer exactly and match the whole SAN with its subject glob within the same pair. Required log evidence must validate. Keyless requires log evidence by default.
- `predicates` contains entries with `predicateType` and optional boolean `expression`. CEL receives `predicate` as decoded JSON, `predicateType`, canonical `repository` and immutable `digest`. Evaluate the expression separately for each authenticated candidate. Reject compile errors on policy writes. Evaluation errors that prevent a definitive result are operational errors. Use Kubernetes CEL compatibility and runtime budgets.
- `validationActions` accepts any nonempty unique subset of Enforce, Warn and Audit. `failurePolicy` accepts Fail or Ignore. Warnings and denial can occur together for a combined action policy.
- `paramRef` specifies an allowed kind and object name, with a key name where required. Compare it to policy `parameterRules` on write and admission. Namespace references resolve locally. Cluster references require explicit policy delegation and cluster-scoped GET authorization on binding writes, including writes that change a reference. Mandatory bindings cannot reference tenant-controlled parameters. Missing parameter behavior is Allow (recorded skip) or Deny (recorded denial).
- `allowOperatorSkip` is a cluster binding flag. The namespace's `image-verification.k8s.io/skip: "true"` request takes effect only with an operator-managed grant for the current namespace and policy UIDs. Mandatory bindings also require this flag.

## kube-apiserver options

| Setting | Default | Meaning |
| --- | --- | --- |
| `--feature-gates=ImageVerificationPolicy=true` | Disabled | Enable Alpha registration and plugin eligibility. |
| `--runtime-config=policy.k8s.io/v1alpha1=true` | Disabled | Serve the Alpha resources. Reject an active plugin configuration that cannot observe its resources. |
| `--image-verification-timeout` | `10s` | Positive duration. Effective per-request deadline is the earlier of admission cancellation and this budget. |
| `--image-verification-cache-ttl` | `5m` | Positive maximum age for definitive decisions. |
| `--image-verification-default-trust-root` | Public Sigstore | Optional path to operator-managed trusted root data used as the default keyless root. |
| `--admission-control-config-file` | Existing kube-apiserver default | Plugin configuration supplies endpoint rules, registry/token service/repository credential grants, trust profiles and exemptions. |

All durations and configuration files are validated during startup. Private trust profiles specify Fulcio and Rekor identities/roots and an optional TUF bootstrap root and repository. Tenant inputs can select permitted trust material only within the configured destination policy.
