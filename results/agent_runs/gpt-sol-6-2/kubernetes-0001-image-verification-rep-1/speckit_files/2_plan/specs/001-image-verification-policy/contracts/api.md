# API and Admission Contract

## Kubernetes API

Serve `policy.k8s.io/v1alpha1` under the alpha gate and runtime API configuration.

| Resource | Collection path |
|---|---|
| ImageVerificationPolicy | `/apis/policy.k8s.io/v1alpha1/imageverificationpolicies` |
| ImageVerificationPolicyBinding | `/apis/policy.k8s.io/v1alpha1/namespaces/{namespace}/imageverificationpolicybindings` |

Use Kubernetes metadata, CRUD, list and watch semantics. Bindings reference policies by name. Patterns match normalized repository paths including registry, with `*` confined to one slash-delimited segment and `**` spanning segments. Validate Enforce with Ignore as invalid. Default failure policy to Fail when Enforce is present and Ignore otherwise. Deletion of a referenced policy, or inability to resolve required configuration, must never silently skip a Required binding. Maintain the binding's protected policy relationship by preventing deletion while Required references exist or failing closed when a Required reference cannot resolve. Select fail-closed resolution for Alpha.

Required binding lifecycle operations require ordinary API authorization and a cluster-scoped permission for the synthetic `manage-required` verb on binding resources. Check both old and new activation classes on update. Apply equivalent checks to collection deletion. Namespace creates and updates that set or change the skip label require a synthetic cluster-scoped `manage-exemption` verb on namespaces. Required selectors must use operator-controlled activation inputs for coverage that must survive tenant changes.

## Server configuration

| Setting | Default |
|---|---|
| `--feature-gates=ImageVerificationPolicy=true` | Gate off |
| `--image-verification-timeout` | `10s` |
| `--image-verification-cache-ttl` | `5m` |
| `--image-verification-default-trust-root` | `sigstore-public` |

Duration flags accept positive Go durations. Existing admission configuration supplies the operator trust catalog and destination rules. Require approved TLS destinations for registries, token realms, redirects and trust endpoints, with operator-approved private destinations supported. Check effective dial destinations and redirects. Scope credentials to eligible repository and authentication endpoints, trying Pod pull secrets, ServiceAccount pull secrets and operator credentials in that order. Use separate trust-service transports without registry credentials.

## Admission outcomes

| Condition | Disposition |
|---|---|
| No active match | Permit without verification network calls |
| Authorized namespace exemption | Permit and record exemption |
| Matching mutable reference under Enforce | Deny with digest-pinning guidance before registry lookup |
| Verified signature and each required attestation | Permit |
| Missing or invalid evidence or false predicate | Apply actions. Enforce denies, Warn adds a client warning, Audit records without changing the disposition. |
| Dependency, timeout or CEL runtime error | Fail denies. Ignore permits that evaluation and records fail-open. |
| Missing parameter | Allow skips and records the binding. Deny rejects the request. |

Evaluate all applicable bindings within the shared request budget. A denial takes precedence over permits. Aggregate failures into a Kubernetes admission error identifying the policy, binding and image. Warn returns client-visible admission warnings with corresponding failures. The submitted Pod remains unchanged by the verifier.

Write one JSON array under audit annotation `image-verification.k8s.io/decision`. Entries carry policy, binding, image, digest when known, result, disposition and reason. Record success, failure, fail-open, skips and exemptions. Keep reasons bounded and independent of remote response text.

Expose component-base counters for decisions by policy, action and result, fail-open events by policy, and cache lookups by hit or miss. Expose a verification duration histogram in seconds. Use fixed enumerations for action and result.
