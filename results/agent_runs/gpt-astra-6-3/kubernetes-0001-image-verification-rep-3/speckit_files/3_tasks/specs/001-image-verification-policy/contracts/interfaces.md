# Proposed Alpha interfaces

## Kubernetes resources

Serve standard CRUD, list, watch and patch under /apis/policy.k8s.io/v1alpha1 for cluster imageverificationpolicies and namespaces/{namespace}/imageverificationpolicybindings. Use normal metadata and RBAC. Grant no broad default write permissions.

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: builds
spec:
  images: ["registry.test/team/**"]
  matchConstraints:
    namespaceSelector: {}
    objectSelector: {}
  trust:
    key:
      delegated: true
  paramKind:
    apiVersion: v1
    kind: ConfigMap
  signatureCondition: "size(signature.digest) > 0"
  attestations:
  - predicateType: https://slsa.dev/provenance/v1
    condition: 'attestation.predicate.runDetails.builder.id == "builder-a"'
  validationActions: [Enforce, Audit]
  failurePolicy: Fail
---
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata:
  namespace: team-a
  name: builds
spec:
  policyName: builds
  matchResources:
    objectSelector: {}
  paramRef:
    name: team-keys
    parameterNotFoundAction: Deny
```

- Require nonempty images and actions. Match anchored literal references with single star within a segment and double star across segments. Reject empty patterns, whitespace, unsupported glob syntax and longer star runs. Both match blocks accept Kubernetes namespaceSelector and objectSelector plus optional operations drawn from CREATE and UPDATE. Empty selects all eligible Pods. Intersect both blocks within the binding namespace.
- Require exactly one of trust.key or trust.keyless. Key accepts either publicKeys (nonempty PEM string array) or delegated true with paramKind. Optional requireTransparencyLog requires proof. Keyless requires nonempty identities with exact issuer and anchored subject glob (star spans slashes, remaining text literal). Match one pair on one certificate. Always require proof for keyless.
- Both modes accept a fixed root (sigstore-public or named cluster bundle) and rekorURL, fulcioURL and tufMirrorURL, or explicitly delegate root and locations through a bundle parameter. Use operator default for omitted fixed root. Authenticate public root updates using pinned TUF bootstrap metadata. A mirror supplies metadata, never initial authority. Binding spec may supply these URL fields only for delegated locations, overriding bundle URLs. No action, failure or fixed trust overrides.
- Permit v1 ConfigMap data.publicKeys (concatenated PEM) for delegated keys, or trust.image-verification.k8s.io/v1alpha1 TrustBundle (local) and ClusterTrustBundle (cluster). Bundle spec accepts publicKeys, certificateAuthorities and logPublicKeys as PEM arrays and the three URL fields. Require material appropriate to the mode. Local paramRef.namespace defaults to binding namespace and must equal it. Cluster references forbid namespace. Require name for delegated references. Absence of a required parameter defaults to Deny, Allow skips only that binding. Restrict shared root writes to cluster operators and require binding writers to have get access to referenced parameters.
- Compile optional boolean signatureCondition against signature (digest, keyID, issuer, subject strings) and each optional boolean condition against attestation (dynamic JSON statement including predicateType, subject and predicate) and its signature. Require nonempty predicateType. Reject syntax, type and cost-limit errors on create/update. Runtime errors or false fail that candidate. Missing or invalid evidence alone is a violation.

## Operator controls and network

Enable ImageVerificationPolicy via --feature-gates and policy.k8s.io/v1alpha1=true via --runtime-config. Defaults are --image-verification-timeout=10s, --image-verification-cache-ttl=5m and --image-verification-default-trust-root=sigstore-public. Require positive timeout, nonnegative TTL (zero disables reuse) and valid root name.

Use the plugin entry in AdmissionConfiguration for allowedHosts (exact host and port), allowedCIDRs and credential provider configuration. Require explicit destination approval. Validate HTTPS, host, resolved dial address and port at every redirect, token challenge and connection. Dial the checked address with original TLS name. Disallow URL userinfo and uncontrolled proxies. Strip credentials across origins. Scope token exchange to approved registry realms and repository pull rights. Try matching local Pod secrets, then local ServiceAccount secrets, then configured instance/node providers until authenticated. Use anonymous access for public content. Exhausted authentication is a violation. Never send registry credentials to evidence trust services.

## Observable outcomes

Use a unique nonempty subset of Enforce, Warn and Audit excluding simultaneous Enforce and Warn. Violations deny under Enforce, warn under Warn and otherwise allow silently. Unavailability independently denies under Fail or allows with fail-open under Ignore (default). Namespace annotation image-verification.k8s.io/skip equal to the literal string true exempts all Pods.

Write image-verification.k8s.io/decision once as a JSON array of objects with policy, binding, image, digest, action, result and reason. Omit unavailable identifiers. Results distinguish verified, denied, warned, audited, exempt, no-match, parameter-skipped and fail-open. Use sanitized reasons including missing signature, predicate mismatch, authentication refusal and timeout. Include policy, image and reason in forbidden responses and equivalent details including digest when known in Warning headers. Deduplicate warnings by policy, image, digest and reason per request.

Expose imageverification_decisions_total{policy,action,result}, imageverification_failopen_total{policy}, imageverification_cache_hits_total, imageverification_cache_misses_total and histogram imageverification_verify_duration_seconds on /metrics. Count decisions per evaluation, hits/misses per lookup and duration per verification request. Never expose credentials, raw endpoint errors or evidence bodies.
