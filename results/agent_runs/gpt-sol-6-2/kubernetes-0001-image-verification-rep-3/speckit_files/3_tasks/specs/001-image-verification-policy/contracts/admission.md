# Alpha API and Admission Contract

## Kubernetes API

Use native Kubernetes CRUD, discovery, list and watch in `policy.k8s.io/v1alpha1`.

| Resource | Collection path |
|---|---|
| ImageVerificationPolicy | `/apis/policy.k8s.io/v1alpha1/imageverificationpolicies` |
| ImageVerificationPolicyBinding | `/apis/policy.k8s.io/v1alpha1/namespaces/{namespace}/imageverificationpolicybindings` |
| TrustBundle | `/apis/policy.k8s.io/v1alpha1/trustbundles` |

Proposed Alpha field layout follows the [data model](../data-model.md).

- Policy `spec` contains `matchConstraints`, `imagePatterns`, `trust`, `attestations`, optional `paramKind`, `delegatedNamespaces`, `validationActions` and `failurePolicy`. Match canonical registry/repository, with `*` confined to a slash-delimited segment and `**` able to cross segments. CEL expressions return bool and receive the parsed JSON `predicate` map. All expressions on one rule must pass on the same trusted statement of the required predicate type.
- Binding `spec` contains `policyName`, `managementClass` (Platform or Tenant), optional `matchConstraints`, `imagePatterns` and `paramRef`. Parameter references use `name` and `parameterNotFoundAction`. Tenant key ConfigMaps use PEM public keys in `data.publicKeys`. An explicit missing-parameter Deny blocks admission and Allow skips this binding only.
- TrustBundle `spec` contains operator-provisioned trusted material and profile-specific configuration for approved Fulcio, Rekor and optional TUF services. Validate required evidence against the effective profile. Delegated selection is restricted to profiles explicitly named by the policy.
- Platform binding operations require native RBAC on the binding and the additional platform-only `use` permission on the referenced policy. Evaluate the old object on update and delete. Enforce the equivalent authorization path for collection deletion or omit that verb. Platform-bound parameters must be writable only by the platform. Cluster parameter references require operator approval. The exemption annotation requires both operator enablement and an approved namespace UID. Deployment in control-plane namespaces requires explicit matches in policy and a binding there.

## Admission Behavior

Validate Pod CREATE and UPDATE including the ephemeral containers subresource. No matching rules yields no verification findings. Resolve report-only tags once per request for the applicable access context. A submitted digest wins when both tag and digest are present. Preserve workload fields.

| Finding | Behavior |
|---|---|
| Verified | Permit through this control, with audit details |
| Policy violation | Enforce denies, Warn emits one aggregate request warning, Audit records the finding. Preserve requested warnings alongside a denial |
| Dependency or configuration error | Fail denies, Ignore permits through this control and records fail-open |
| Authorized exemption or missing parameter with Allow | Audit a skip including its reason |

Use eligible Pod pull secret credentials, then ServiceAccount pull secret credentials, then explicitly configured instance credentials. Check workload access before reading or applying secrets, including namespace, current ServiceAccount and allowed references under the platform credential policy. In Alpha, platform rules may authorize ordinary Pod pull access or enforce explicit named credential grants. Use only credentials matching the requested registry and repository, and stop at the first eligible credential that authenticates. Isolate registry authentication from trust-service clients.

## Server Settings and Diagnostics

- Feature gate `ImageVerificationPolicy` defaults to false. Gate-enabled test servers enable `policy.k8s.io/v1alpha1` through runtime config.
- `--image-verification-timeout` defaults to 10s and applies across all external work. `--image-verification-cache-ttl` defaults to 5m. `--image-verification-default-trust-root` defaults to `sigstore-public`. The default public profile uses pinned, operator-approved Sigstore bootstrap material.
- Admission plugin configuration carries approved HTTPS destinations, network policy, profile selection permissions, approved exemption namespaces and optional instance credentials. Permit only approved token realms, redirects and dial destinations. Strip registry authentication across origin changes and reauthorize each request before sending credentials.
- Write one JSON array as audit annotation `image-verification.k8s.io/decision`. Entries include policy, binding, image and digest where available, outcome, reason and fail-open. Report exemption scope when it bypasses evaluation. Aggregate relevant image details in warnings. Keep secrets, tokens and upstream response bodies out of diagnostics.
- Publish `imageverification_decisions_total{policy,action,result}`, `imageverification_failopen_total{policy}`, `imageverification_cache_hits_total`, `imageverification_cache_misses_total` and histogram `imageverification_verify_duration_seconds`.
