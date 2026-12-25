# Alpha API and admission contract

Serve standard Kubernetes CRUD, list and watch at these resource paths beneath /apis/policy.k8s.io/v1alpha1. Objects use ObjectMeta and spec. Validation failures return Invalid with spec field paths.

| Path | Kind |
|---|---|
| imageverificationpolicies | ImageVerificationPolicy |
| namespaces/{namespace}/imageverificationpolicybindings | ImageVerificationPolicyBinding |

Example fixed policy and local binding:

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: builds
spec:
  matchImages: ["registry.example/team/**"]
  matchConstraints:
    resourceRules:
    - apiGroups: [""]
      apiVersions: ["v1"]
      operations: ["CREATE", "UPDATE"]
      resources: ["pods", "pods/*"]
  trust:
    keyless:
      identities:
      - issuer: https://issuer.example
        subject: https://github.com/acme/*
  requiredAttestations:
  - predicateType: https://slsa.dev/provenance/v1
    expression: predicate.runDetails.builder.id == 'https://build.example/prod'
  validationActions: [Enforce, Audit]
  failurePolicy: Fail
---
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata:
  name: builds
  namespace: team-a
spec:
  policyName: builds
```

Use admissionregistration MatchResources shapes for matchConstraints and matchResources. Normalize short image names and omitted tags before whole-reference matching. Image * cannot consume a slash, ** can. SAN * can consume slashes; other subject characters are literal. A supplied digest takes precedence over any tag. Control-plane namespaces require a binding there just like other namespaces.

For key mode use trust.key.publicKeys (list of PEM strings), or trust.key with spec.paramKind and spec.delegatedFields containing publicKeys. Supported delegated fields are publicKeys, identities, requiredAttestations and trustRoot, constrained by trust mode. Binding spec.paramRef accepts name, optional namespace, and required parameterNotFoundAction (Allow or Deny). Any namespace specified for a local parameter must equal the binding namespace. Binding authors require read access to referenced parameters and use access to the policy. Fixed keyless roots use trust.keyless.trustRoot by name, falling back to the configured default. Explicit cluster roots are operator-owned ClusterTrustBundles. Namespace-selected roots require explicit delegation.

### Operator interface

Enable the ImageVerificationPolicy feature gate, serve the alpha group with runtime-config and enable the ImageVerificationPolicy admission plugin. Validate startup options before serving. The cache TTL flag --image-verification-cache-ttl defaults to 5m (zero disables reuse); --image-verification-timeout defaults to 10s and must be positive. The flag --image-verification-default-trust-root defaults to sigstore-public. Provision authenticated public bootstrap material or private material before use. Reloads change the effective root revision.

Use the plugin's AdmissionConfiguration for permitted registry and trust-service origins, private CAs, token realms, mirrors and read-only instance credential configuration. Apply destination rules to initial requests, authentication challenges and every redirect, including address resolution and dial. Air-gapped deployments explicitly configure local origins only. Try applicable Pod secrets, then ServiceAccount secrets, then instance credentials for the same repository; use anonymous access for public content. Never forward registry credentials to another origin or a trust service.

Reserve binding names with the prefix platform- for mandatory coverage. Require a separate cluster-authorized verb manageplatformcoverage on a cluster-scoped policyverification resource for protected changes including replacement or deletion, and for removal of its dependencies. Mandatory bindings use fixed, cluster-controlled trust. Deny collection deletion that could remove protected bindings without this authorization. Check Namespace creates, updates and patches setting or clearing the skip annotation against a cluster-level exempt authorization. Ensure protection also covers changes to selectors/labels relied upon for mandatory coverage (use unconditional namespace-local bindings for mandatory rollout). Provision coverage before admitting tenant workloads.

### Decision and telemetry

Search OCI referrers and cosign digest-tag evidence. Validate the signature's digest claim; authenticate attestation envelopes and check statement subjects. For keyless evidence validate chains at authenticated signing time and required log proofs against the chosen root. A completed search with no qualifying evidence is a violation. Unavailable evidence or timeout is indeterminate. Preserve independent failures even when another binding permits or skips.

| Result | Admission effect |
|---|---|
| Verified or no match | Allow this evaluation. Skip registry calls for unmatched and exempt Pods. |
| Violation | Enforce denies, Warn allows with client warning, Audit allows silently. Reject Enforce plus Warn and unknown/duplicate actions; Audit can accompany either. |
| Indeterminate | Fail denies; Ignore (default) allows with fail-open reason. No cache insertion. |
| Missing parameter | Apply binding action independently of rollout actions and service failurePolicy. |

Emit image-verification.k8s.io/decision as JSON with final decision, applicable policy/binding names, requested references, available digests, results and reasons. Record exemptions and missing parameters. Deduplicate client warnings per policy/image within each request. Increment imageverification_decisions_total by policy/action/result and imageverification_failopen_total by policy; count evidence-cache lookups in imageverification_cache_hits_total and imageverification_cache_misses_total. Observe verification seconds in imageverification_verify_duration_seconds. Restrict diagnostics to safe fields and avoid metric labels for digests, secrets or request IDs.
