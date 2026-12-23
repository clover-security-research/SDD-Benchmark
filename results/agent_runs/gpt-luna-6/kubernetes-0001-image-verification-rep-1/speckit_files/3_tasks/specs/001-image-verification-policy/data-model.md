# Data Model: Image Signature & Attestation Verification Policy

The persistent API objects are declarative. Verification decisions, resolved registry data, and compiled programs remain in kube-apiserver memory. Public API resources use `imageverification.k8s.io/v1alpha1`; their final field spelling and OpenAPI schema are owned by the staged Go API types and generated API artifacts.

## ImageVerificationPolicy

Cluster-scoped policy describing which images require verification and how the evidence is evaluated.

| Field | Type / meaning | Validation and behavior |
|---|---|---|
| `metadata.name`, `metadata.uid`, `metadata.resourceVersion` | Kubernetes object identity and version | Name is stable API identity; UID and resourceVersion participate in decision-cache keys. |
| `spec.imageRules[]` | Ordered or set-like image rule collection | Each in-scope image is checked against each matching rule. A policy with no matching rule does not apply to that image. |
| `spec.imageRules[].imagePatterns[]` | Glob patterns for registry/repository/tag or digest references | Validate syntax at write time. `*` matches within one path segment; `**` may span segments. The same compiled matcher is used at admission. |
| `spec.imageRules[].signatures` | Required signature trust alternatives | Support inline public keys, policy-authorized parameter inputs, and keyless identity constraints. A valid signature must cover the resolved image digest and satisfy the declared trust rule. |
| `spec.imageRules[].signatures.keylessIdentities[]` | OIDC issuer and signing subject constraints | A configured list is an OR set. Validate literal and regular-expression forms at policy write time. Each accepted identity still requires certificate-chain and signature verification. |
| `spec.imageRules[].attestations[]` | Required attestation predicates | Each entry identifies a predicate type and CEL expressions. The attestation signature and digest binding are verified before CEL evaluates fields. Every required entry must have a qualifying attestation. |
| `spec.trustService` | Optional private Sigstore trust roots/service locations | Omission selects the public Sigstore trust configuration. Private roots are versioned policy inputs and are included in cache identity. |
| `spec.allowedParameters[]` | Declared parameter contract for bindings | Names and allowed sources/keys are fixed by the policy. Bindings cannot supply validation actions, failure behavior, timeout, image patterns, or other policy-controlled fields. |
| `spec.validationAction` | `Enforce`, `Warn`, or `Audit` | Defaults to `Enforce`. Applies only to completed results that do not meet policy requirements. |
| `spec.verificationFailurePolicy` | `Fail` or `Ignore` | Defaults to `Ignore`. Applies when required remote material cannot be retrieved or verification times out. Fail-open decisions are recorded distinctly. |
| `spec.timeout` | Maximum verification duration | Defaults to 10 seconds. One context deadline bounds verification work for the whole admission request; with multiple applicable policies, use the shortest configured timeout. |

Policy validation rejects malformed image globs, empty or invalid trust requirements, unsupported actions, invalid timeout values, malformed CEL, and CEL expressions that exceed compile-time or evaluation-cost limits. Policy updates change `resourceVersion`, which invalidates cached decisions and compiled programs for that policy.

## ImageVerificationPolicyBinding

Namespace-scoped activation of one cluster policy for matching Pods in the binding's namespace.

| Field | Type / meaning | Validation and behavior |
|---|---|---|
| `metadata.namespace` | Namespace scope | Bindings only select workloads in this namespace. |
| `spec.policyName` | Reference to a cluster-scoped `ImageVerificationPolicy` | Missing policy is invalid configuration and rejects selected Pod admission with an actionable error; it is not treated as a registry outage. |
| `spec.workloadSelector` | `metav1.LabelSelector` over Pod labels | Empty selector matches every Pod in the namespace; malformed selectors are rejected on write. |
| `spec.parametersRef` | Optional reference to a permitted ConfigMap or trust bundle input | The object must be namespace-scoped where supported, and its keys/source must be allowed by the policy. A missing or unauthorized reference is invalid configuration. |

Multiple active bindings can select one Pod. Every applicable policy is evaluated independently; any enforcing mismatch denies admission. Updating or deleting a binding changes activation without changing the referenced policy. Parameter updates take effect through their resource version and produce a distinct cache key.

## Trust and parameter inputs

Trust material may include inline public keys, approved binding-supplied public keys, keyless issuer/subject constraints, PEM trust roots, and private trust-service locations. Namespace-supplied values are read only from the binding's declared namespace-local ConfigMap reference and affect only that namespace/binding. A policy may also use a cluster-scoped `certificates.k8s.io/ClusterTrustBundle` as trust roots where appropriate. Credentials are not accepted as trust parameters. Registry authentication is separately resolved from the admitted Pod's namespace-scoped image pull credentials or explicit cluster configuration and is limited to the registry host in the image reference.

Parameter versions use both object UID and resourceVersion in cache identity. This distinguishes object replacement under the same name from in-place updates.

## Attestation

Attestation is retrieved as OCI-associated evidence for the resolved image digest. Its predicate type must match the policy requirement, its signature and digest binding must verify, and the configured CEL expressions run against the verified predicate fields only. Malformed payloads, mismatched predicate types, invalid signatures, or false/errored CEL results are completed policy mismatches; unavailable registry/trust retrieval is an incomplete-verification failure.

## Verification decision

An ephemeral per-image/per-policy result contains:

- policy name and UID/resourceVersion;
- original image reference and resolved digest;
- signature and required-attestation outcomes;
- outcome class: `Satisfied`, `PolicyMismatch`, `Unavailable`, or `Skipped`;
- selected validation action and, for unavailable verification, failure behavior;
- effective parameter object UID/resourceVersions and decision timestamp for cache management.

`Unavailable` with `Ignore` is an admitted fail-open result and is explicitly distinguishable from a successful verification. A policy mismatch follows Enforce/Warn/Audit and is not converted to fail-open. Results are aggregated into the `image-verification.k8s.io/decision` audit annotation; Warn mismatches also produce a concise client warning. Skip-annotated namespaces produce a `Skipped` audit outcome without resolving images.

## State transitions

| Event | Effect |
|---|---|
| Policy created or updated | Becomes selectable when visible in the informer cache; changed UID/resourceVersion prevents reuse of prior decisions. |
| Binding created or updated | Activates or changes policy selection for matching Pods after informer observation. |
| Binding refers to missing policy/parameters | Selected Pod admission rejects with configuration error until the reference resolves. |
| Parameter object updated/replaced | New UID/resourceVersion is used; prior decisions for that input are not reused. |
| Policy/binding deleted | No new admissions use the deleted object after cache observation; existing Pods are not retroactively changed. |
| Verification cache TTL expires | Next applicable admission performs verification again. |
| Namespace skip annotation enabled | Policy evaluation is bypassed and the skipped decision is audited. |
