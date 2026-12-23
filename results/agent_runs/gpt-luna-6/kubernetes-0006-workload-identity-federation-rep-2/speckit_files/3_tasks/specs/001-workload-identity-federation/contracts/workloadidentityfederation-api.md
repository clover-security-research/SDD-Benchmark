# WorkloadIdentityFederation API Contract

## Resource endpoint

- API group/version: `authentication.k8s.io/v1alpha1`
- Kind: `WorkloadIdentityFederation`
- Resource: `workloadidentityfederations`
- Short name: `wif`
- Scope: namespaced
- Feature gate: `WorkloadIdentityFederation`, off by default
- Status: `status` is server-managed through the `workloadidentityfederations/status` subresource

When the gate is disabled, the federation resource and authenticator are unavailable. Existing authentication mechanisms keep their configured behavior.

## Versioned object shape

The following manifest illustrates the contract. Implementations must generate and publish the actual OpenAPI schema from the API types.

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  name: ci-deployer
  namespace: build
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
    # Optional. Defaults to the issuer's standard OIDC discovery URL.
    discoveryURL: https://token.actions.githubusercontent.com/.well-known/openid-configuration
    # Optional PEM CA bundle for issuer metadata and signing-key TLS.
    certificateAuthority: |
      -----BEGIN CERTIFICATE-----
      ...
      -----END CERTIFICATE-----
  audiences:
    - https://kubernetes.example.test
  subjects:
    - repo:example/project:ref:refs/heads/main
    - repo:example/project:environment:production*
  serviceAccountRef:
    name: deployer
    # Omit namespace to use metadata.namespace.
    namespace: production
  claimMappings:
    groups:
      claim: groups
      prefix: ci:
    extra:
      - key: repository
        valueExpression: claims.repository
  claimValidationRules:
    - expression: claims.repository_owner == "example"
      message: token must come from the example organization
```

The API contains no username or UID claim mapping. The authenticated username and UID always come from the referenced ServiceAccount. Group mappings append to the standard ServiceAccount groups. Extra mappings cannot override the reserved `authentication.k8s.io/federation` or `authentication.kubernetes.io/credential-id` values.

## Field behavior

- `spec.issuer.url` identifies the expected JWT `iss` and must use HTTPS. Multiple resources may share it.
- `spec.issuer.discoveryURL` and `certificateAuthority` change metadata/key retrieval, not the expected JWT issuer value. Discovery and JWKS retrieval use API-server egress controls.
- The effective accepted audiences are `kubernetes.io/workload-identity` plus any configured audiences. If `spec.audiences` is omitted or empty, only the default audience is accepted.
- Each subject is either exact or a prefix ending in one `*`. A sole empty list accepts any subject. Any other wildcard placement is invalid.
- `serviceAccountRef.namespace` defaults to the federation namespace. A cross-namespace reference requires the target ServiceAccount annotation `authentication.k8s.io/workload-identity-federation-allow` to contain the exact `<federation-namespace>/<federation-name>` entry. Missing or malformed consent fails closed.
- Claim validation runs only after signature, issuer, audience, and time validation. `iat` and `jti` are required. Expiration, not-before, and issued-at checks allow at most 60 seconds of clock skew.
- A failed federation candidate does not prevent later candidates from being checked. Candidates with the same issuer and audience are tried by creation time, then stable object key/UID order.
- Operator-configured authenticators, including JWT and webhook authenticators, run first. Federation authentication is considered only if none accepts the token.

## Authenticated identity

For an accepted token, the API server returns standard `user.Info` data:

- Username: `system:serviceaccount:<serviceAccountNamespace>:<serviceAccountName>`
- UID: the current referenced ServiceAccount UID
- Standard groups: `system:serviceaccounts`, `system:serviceaccounts:<serviceAccountNamespace>`, and `system:authenticated`
- Configured groups and extras: appended from verified claims after claim validation
- Required extras:
  - `authentication.k8s.io/federation`: `<federationNamespace>/<federationName>`
  - `authentication.kubernetes.io/credential-id`: `JTI=<jti>`

The identity flows through ordinary API requests, TokenReview, SelfSubjectReview/`kubectl auth whoami`, and audit identity fields. It is not marked as a Kubernetes-issued ServiceAccount token.

## Status contract

Status includes `IssuerReady`, `ServiceAccountFound`, and `CrossNamespaceAuthorized` conditions. A failed `IssuerReady` condition identifies the attempted URL and carries the HTTP status plus at most 1 KiB of response body when available, or a connection/TLS diagnostic. Status also contains no more than 20 distinct recently authenticated subjects, each with a last-seen timestamp, sorted newest first.

Federation or ServiceAccount deletion, ServiceAccount UID replacement, spec changes, and consent removal prevent new authentications through stale trust state within 60 seconds. Successful identity decisions may be reused for the configured duration, default 15 minutes, subject to the live state checks and token expiry.

## kubectl surface

Create:

```text
kubectl create workloadidentityfederation <name> \
  --issuer=<https-url|github|gitlab> \
  --service-account=<name> \
  [--namespace=<namespace>] [--service-account-namespace=<namespace>] \
  [--subject=<value> ...] [--audience=<value> ...]
```

The `github` and `gitlab` aliases expand to `https://token.actions.githubusercontent.com` and `https://gitlab.com`. The command supports normal kubectl namespace, dry-run, validation, and output flags. Subject/audience flags may be repeated. `kubectl describe wif <name>` displays spec, conditions, bounded issuer diagnostics, and recent subjects. `kubectl auth whoami` displays federation and credential identifiers in the standard extra identity fields.

