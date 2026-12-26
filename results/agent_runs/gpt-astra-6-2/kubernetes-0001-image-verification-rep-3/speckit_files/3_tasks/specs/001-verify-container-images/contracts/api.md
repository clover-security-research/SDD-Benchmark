# Alpha API contract

The feature gate and API resource configuration enable the following native resources. Both support discovery, OpenAPI, get, list, watch, create, update, patch and delete. Use ordinary Kubernetes object metadata, optimistic concurrency and RBAC.

| Group/version | Kind | Collection under /apis/policy.k8s.io/v1alpha1 |
|---|---|---|
| policy.k8s.io/v1alpha1 | ImageVerificationPolicy | `imageverificationpolicies` |
| policy.k8s.io/v1alpha1 | ImageVerificationPolicyBinding | `namespaces/{namespace}/imageverificationpolicybindings` |

For example, a platform operator can publish the following rule after substituting the platform public key. A binding in the target namespace activates it.

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: internal-build
spec:
  matchImages: ["registry.example.test/builds/**"]
  trust:
    key:
      publicKeys: ["<PEM public key>"]
  attestations:
  - predicateType: https://slsa.dev/provenance/v1
    expression: predicate.runDetails.builder.id == 'https://build.example.test/ci'
  validationActions: [Enforce]
  failurePolicy: Fail
---
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata:
  namespace: team-a
  name: require-internal-build
spec:
  policyName: internal-build
```

## Matching and validation

- Require at least one nonempty image glob. Compile once on policy admission and return a field-specific Invalid status for invalid syntax. Match the whole normalized image name including tag or digest. Expand implicit registry, repository prefix and default tag using the repository's image reference parser. Treat punctuation literally, `*` as zero or more characters excluding slash, and `**` as zero or more characters including slash. Reject unsupported wildcard syntax and control characters.
- Optional `matchConstraints` (policy) and `matchResources` (binding) follow admissionregistration MatchResources semantics for positive/exclusion resource rules and namespace/object label selectors. Omission leaves all eligible Pod admissions in scope. The plugin independently restricts operation, resource, subresource and namespace. Apply selector update semantics to old/new labels so removing a matching label alone cannot bypass the check.
- Select exactly one trust member. `trust.key` requires either a nonempty list of parseable PEM public keys or `fromParam: true`. `trust.keyless` supports `identities: [{issuer, subject}]` plus an optional `rootProfile` naming operator trust configuration, or `fromParam: true` selecting bundle keyless material. For delegated keyless trust, the policy may list permitted profile names in `allowedRootProfiles`; omission permits only the configured default. Reject a bundle selection outside that set. Require at least one identity in the effective material. Issuer strings match exactly. Anchor the subject pattern at both ends of one certificate SAN, escape literal punctuation and interpret only the star as a wildcard. Check both fields on the same entry.
- Each attestation requires a nonempty `predicateType` and boolean CEL `expression` evaluated over the signed statement's parsed `predicate` (dynamic JSON). Type-check against the predicate environment and reject ill-formed programs or statically incompatible results on policy submission. Require an actual boolean true at runtime. Missing fields, invalid evidence and false results do not qualify that candidate. Bound expression size, evaluation cost and decoded input sizes; incomplete searches due to operational limits yield indeterminate.
- Require nonempty unique `validationActions` drawn from Enforce, Warn and Audit. Evaluate each configured action on a definitive violation; record every outcome in audit metadata. `failurePolicy` accepts Fail or Ignore and defaults to Ignore.
- A delegated trust source requires `paramKind: {apiVersion, kind}`. Permit only core v1 ConfigMap for keys or the two supported bundle kinds for the selected mode. Reject paramKind for inline trust. Binding `paramRef` selects one named object; look up scope from the policy's allowed kind. Use an optional namespace field so a conflicting value survives decoding and can be rejected on binding create/update. If supplied, it must equal the binding namespace for namespaced kinds and must be absent for cluster-scoped kinds. Resolve scope again during evaluation if the referenced policy changes. Accept named references only. The optional `parameterNotFoundAction` accepts Deny (default) or Allow. Absent required ref/target follows this setting. An API read failure follows failurePolicy. Prevent an unauthorized binding writer from referencing a parameter they cannot read, following admissionregistration's parameter authorization pattern on create/update.
- Cluster writers control policy changes. Binding writers can narrow selection and choose authorized parameters. A binding cannot change actions, failure policy, trust mode or grant permission to use additional service destinations. Limit writes to mandatory bindings and the Namespace exemption annotation through existing RBAC/admission controls.

## Delegated material

Provide installable structural CRDs for `imageverification.k8s.io/v1alpha1` TrustBundle (namespaced) and ClusterTrustBundle (cluster-scoped). Supply ordinary resource and list kinds, schemas and installation instructions. These are distinct from the certificates API's ClusterTrustBundle. A bundle has exactly one of `spec.publicKeys` (list of PEM public keys) and `spec.keyless` (identities plus operator-approved root profile). A ConfigMap uses `data["publicKeys.pem"]` containing one or more concatenated PEM public keys. Read public material only. An invalid or wrong-mode object cannot qualify a signature. Profile selection resolves trusted root material and authorized HTTPS locations from operator configuration. Tenants can rotate their public keys without editing a policy. Cluster operators control cluster-scoped parameters and the profiles each delegating policy permits.
