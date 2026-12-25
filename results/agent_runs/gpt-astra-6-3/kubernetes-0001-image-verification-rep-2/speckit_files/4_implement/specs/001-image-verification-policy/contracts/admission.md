# Alpha API and admission contract

Under `/apis/policy.k8s.io/v1alpha1` expose cluster `imageverificationpolicies` and `namespaces/{namespace}/imageverificationpolicybindings` with standard Kubernetes CRUD, list, watch, patch and deletecollection semantics. See [field definitions](../data-model.md). Bundle CRDs are installed separately as trustbundles and clustertrustbundles. Use strict decoding and field-specific Invalid causes for bad specs. Reject forbidden delegation at admission.

Example policy spec for private infrastructure supporting keyless verification

```yaml
matchImages: ["registry.example/team/**"]
matchConstraints:
  resourceRules:
  - apiGroups: [""]
    apiVersions: ["v1"]
    operations: ["CREATE", "UPDATE"]
    resources: ["pods", "pods/ephemeralcontainers"]
trust:
  rootName: private
  identities:
  - issuer: https://issuer.example
    subject: "https://ci.example/team/*"
attestations:
- name: builder
  predicateType: https://slsa.dev/provenance/v1
  expression: 'predicate.runDetails.builder.id == "https://ci.example/team/build"'
validationActions: [Enforce, Audit]
failurePolicy: Fail
```

Bind a policy named trusted with `spec: {policyName: trusted}` in each intended namespace. Intersect ValidatingAdmissionPolicy MatchResources rules, exclusions and selectors with the binding and hard Pod scope. Only main Pod CREATE/UPDATE and ephemeralcontainers UPDATE qualify. Explicit matching bindings opt control-plane namespaces in. Namespace annotation `image-verification.k8s.io/skip: "true"` takes precedence and is audited.

Anchor globs to complete normalized references including default registry, library prefix where applicable and default tag when unpinned. Image * excludes slash and ** crosses slashes. Reject empty patterns, malformed wildcard runs and unsupported glob operators. Match subject * across any characters with all other characters literal and full SAN anchoring. Require exact issuer on the same entry.

## Server and network

Enable with `--feature-gates=ImageVerificationPolicy=true` and `--runtime-config=policy.k8s.io/v1alpha1=true`. Defaults are `--image-verification-cache-ttl=5m`, `--image-verification-timeout=10s` and `--image-verification-default-trust-root=sigstore-public`. Require positive durations. Explicit roots override the default.

Use AdmissionConfiguration plugin settings for allowed registry hosts and repositories, token services, trust hosts, permitted destination address ranges and instance credential file. Deny unlisted destinations. Validate HTTPS, port, resolved address at dial and every redirect or challenge. Block internal addresses unless explicitly authorized. Isolate trust clients and strip credentials on origin changes. Try matching Pod then ServiceAccount pull secrets in the Pod namespace, then instance credentials, stopping at first authentication. Allow anonymous public reads when no credentials apply. Never report secrets, tokens or raw upstream errors.

Read OCI referrers and legacy digest-derived .sig and .att tags. Unsupported discovery falls back to legacy reads. Verify signed payload digest and DSSE in-toto subject digest before using evidence. Require one trusted signature plus one qualifying signed statement per predicate rule, including SBOM or custom types. Verify keyless chains and selected Rekor inclusion using configured sources only. A complete empty lookup or only invalid candidates violates the rule. Incomplete lookup with insufficient evidence is operational unless failure is already definitive.

## Outcomes

Require nonempty distinct actions from Audit, Warn and Enforce. Reject Warn with Enforce. Audit allows silently, Warn allows with Kubernetes warning headers, Enforce returns Forbidden naming image and requirement. Operational errors use Ignore by default (allow and record fail-open) or Fail (deny under every action). Any denial wins.

Emit one JSON array under audit annotation `image-verification.k8s.io/decision` using the decision fields above, including exemptions, skips and ignored errors. Use null for inapplicable fields. Deduplicate warnings by policy, binding, image and failed rule within a request, retaining all locations and decision details. Successful digests appear only in audit.

Expose counters `imageverification_decisions_total{policy,action,result}` per decision and configured action, `imageverification_failopen_total{policy}` per ignored error, `imageverification_cache_hits_total` and `imageverification_cache_misses_total` per probe, plus histogram `imageverification_verify_duration_seconds` per verification miss. Use bounded result values verified, violation, error, skipped and exempt. Omit image and credential labels.
