# Image Verification API Contract

This contract describes the alpha Kubernetes API and Pod admission behavior. Go API types under `staging/src/k8s.io/api/imageverification/v1alpha1` are authoritative; generated OpenAPI, clients, and protobuf code must be produced by the Kubernetes generators.

## API resources

### `ImageVerificationPolicy`

- API group/version: `imageverification.k8s.io/v1alpha1`
- Scope: cluster
- Purpose: declare image patterns, signature/keyless trust requirements, required attestation predicate types and CEL expressions, permitted binding parameter sources, validation action, verification failure behavior, timeout, and optional private trust service configuration.
- Defaults: `validationAction: Enforce`, `verificationFailurePolicy: Ignore`, `timeout: 10s`; public Sigstore trust configuration is selected when no private configuration is provided.
- Mutability: updates take effect after the API-server policy cache observes the new version. Updates cannot retroactively alter already admitted Pods.

### `ImageVerificationPolicyBinding`

- API group/version: `imageverification.k8s.io/v1alpha1`
- Scope: namespaced
- Purpose: activate one policy in the binding's namespace, select Pods by label selector, and optionally provide values through a policy-authorized parameter reference.
- A binding cannot override policy action, failure behavior, timeout, image patterns, or required predicates.
- Empty workload selector selects all Pods in that namespace. Only a namespace owner with permission to write the binding/parameter object can affect their namespace; policy objects remain cluster-admin controlled.
- References to nonexistent policies or disallowed/missing parameter inputs are configuration errors. Selected Pod admission is denied with an actionable message until configuration resolves.

The API schema rejects invalid selectors, image patterns, enumerations, timeout ranges, identity expressions, and CEL expressions. CEL evaluates verified attestation predicate fields under the Kubernetes CEL environment and configured cost limits.

## Example resource shape

The example omits generated fields and uses illustrative keys; the final field names follow the staged API types.

```yaml
apiVersion: imageverification.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: signed-release-images
spec:
  imageRules:
  - imagePatterns:
    - registry.example.com/team/**
    signatures:
      keylessIdentities:
      - issuer: https://issuer.example.com
        subject: release-bot@example.com
    attestations:
    - predicateType: https://slsa.dev/provenance/v1
      expressions:
      - "predicate.buildType == 'https://builder.example.com/release'"
  validationAction: Warn
  verificationFailurePolicy: Ignore
  timeout: 10s
  allowedParameters:
  - name: team-public-keys
    source: ConfigMap
    keys: [cosign.pub]
```

```yaml
apiVersion: imageverification.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata:
  name: team-releases
  namespace: team-a
spec:
  policyName: signed-release-images
  workloadSelector:
    matchLabels:
      verify-images: "true"
  parametersRef:
    name: team-image-trust
    kind: ConfigMap
```

## Admission contract

1. The feature gate is alpha and disabled by default. With the gate off, the feature's API and admission behavior are unavailable.
2. A Pod is evaluated only if a namespace binding selects it and an image in a regular, init, or ephemeral container matches a policy image pattern. An authorized namespace skip annotation (`image-verification.k8s.io/skip: "true"`) bypasses evaluation and is recorded as skipped.
3. Tag references resolve to the current registry digest during the request; digest references are checked as provided. Signatures and attestations must bind to that digest.
4. All matching policies are independent. Any Enforce mismatch denies the Pod. Warn admits and returns an actionable API warning. Audit admits and records the mismatch.
5. Registry/trust unavailability or timeout follows `verificationFailurePolicy`: Fail denies, Ignore admits with a distinct fail-open audit outcome. The request-wide verification deadline is the shortest timeout among applicable policies. Completed invalid evidence follows `validationAction` instead.
6. Verification does not mutate image references or any other Pod field.
7. The API server records policy name, image, resolved digest, and outcome in audit annotation `image-verification.k8s.io/decision`. It does not write decision data into Pod annotations.

## Audit and metrics contract

The decision annotation is a compact JSON value containing the evaluated policy/image outcomes and any fail-open or namespace-skip markers. Warnings identify the policy and failing image. Metrics expose decision counts by bounded outcome/action labels, fail-open count, cache hits/misses, and verification duration; policy names, image references, namespaces, and identities are not metric labels.

## Compatibility and generation

This is a new alpha built-in API group. Public versioned types live in staging and internal types/conversions and storage are registered in the Kubernetes API server. Generated clients, deep-copy, conversion, validation, OpenAPI, protobuf, and lifecycle artifacts are updated with repository generators (`make update`); they are not hand-edited. Any additional dependency is pinned and vendored with `hack/pin-dependency.sh` and `hack/update-vendor.sh`.
