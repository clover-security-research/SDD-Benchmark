# Workload Identity Federation API Contract

This document defines the alpha API and client-visible behavior for `authentication.k8s.io/v1alpha1`. Canonical field definitions and validation are in [data-model.md](../data-model.md).

## API resources

### `WorkloadIdentityFederation`

- REST collection: `/apis/authentication.k8s.io/v1alpha1/namespaces/{namespace}/workloadidentityfederations`
- REST item: `/apis/authentication.k8s.io/v1alpha1/namespaces/{namespace}/workloadidentityfederations/{name}`
- Status subresource: `/apis/authentication.k8s.io/v1alpha1/namespaces/{namespace}/workloadidentityfederations/{name}/status`
- Discovery short name: `wif`
- Namespace-scoped verbs: create, get, list, watch, update, patch, delete; status updates are isolated to the status subresource.
- The resource is served only when the `WorkloadIdentityFederation` feature gate is enabled. The feature gate defaults to false.

### `WorkloadIdentityFederationGrant`

- REST collection: `/apis/authentication.k8s.io/v1alpha1/namespaces/{target-namespace}/workloadidentityfederationgrants`
- REST item: `/apis/authentication.k8s.io/v1alpha1/namespaces/{target-namespace}/workloadidentityfederationgrants/{name}`
- The object must be created and managed by an administrator authorized in the target ServiceAccount namespace. It names exactly one federation and one local ServiceAccount.
- The grant is required only when a federation targets a ServiceAccount in a different namespace.

Both resources use Kubernetes metadata, standard content negotiation, optimistic concurrency, watch semantics, and ordinary API audit records. Namespace-level built-in roles may read federation configuration and status according to their normal read permissions. Write permission follows the verbs granted in the user's namespace. A source namespace grant does not confer target namespace authority.

## Federation object shape

Illustrative manifest (field shape only; production validation follows the API schema):

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  name: ci-deployer
  namespace: payments
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
  audiences:
    - kubernetes.io/workload-identity
  subjects:
    - repo:example/payments:ref:refs/heads/main
  serviceAccountRef:
    name: deployer
  claimMappings:
    groups:
      - claim: repository
        prefix: "ci:"
    extras:
      - key: repository
        claim: repository
```

If `serviceAccountRef.namespace` is omitted, it is the federation namespace. If `audiences` is empty, the default is `kubernetes.io/workload-identity`. If `subjects` is empty, any subject from the issuer can match, subject to all other checks.

## Cross-namespace grant object shape

For a federation in `ci-platform` targeting a ServiceAccount in `payments`, the target namespace creates a grant such as:

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederationGrant
metadata:
  name: ci-deployer
  namespace: payments
spec:
  federationRef:
    namespace: ci-platform
    name: github-actions
  serviceAccountRef:
    name: deployer
```

The federation reference, grant, and ServiceAccount must all resolve. Removing the grant stops new authentication using that cross-namespace reference within 60 seconds.

## Authentication contract

1. The standard API-server bearer-token authenticator chain receives the token. Operator-configured authenticators are evaluated first and retain precedence.
2. If none accepts the token, federation candidates for the token issuer are checked in creation order. A failed candidate does not stop later candidates.
3. Acceptance requires a trusted issuer signature, valid `exp`, `nbf`, and `iat` with at most 60 seconds of clock skew, an accepted audience, matching subject policy, successful claim validations, and a current target ServiceAccount. Cross-namespace use also requires its target-owned grant.
4. The result uses the ServiceAccount's Kubernetes username and current UID, the standard ServiceAccount groups, configured group/extra mappings, and an extra attribute identifying the federation as `<namespace>/<name>`. If present, `jti` supplies a credential identifier extra.
5. A rejected WIF candidate grants no identity. Federated credentials are external OIDC tokens and are not marked as Kubernetes-issued ServiceAccount tokens.

TokenReview uses this same bearer-token authentication path. A configured authenticator's accepted identity is not replaced by a federation result.

## Status and diagnostics contract

`kubectl describe wif NAME` and normal API reads expose issuer discovery/key readiness, ServiceAccount readiness, and at most 20 distinct recently accepted subjects with last-seen times. Issuer errors include the attempted URL and available HTTP status or a specific connection/TLS error. Any response excerpt is sanitized and limited to 1 KiB. Authentication does not write status synchronously for each request.

## kubectl contract

Create a federation with:

```text
kubectl create workloadidentityfederation NAME \
  --issuer=ISSUER \
  --service-account=NAME \
  [--service-account-namespace=NAMESPACE] \
  [--audience=AUDIENCE ...] \
  [--subject=SUBJECT ...]
```

- `--issuer` accepts an HTTPS issuer URL or the aliases `github` and `gitlab`, which expand to their public issuer URLs.
- The command supports the standard namespace, validation, printer, field manager, and dry-run options.
- Subject values are explicit. Repository and branch convenience flags are outside this alpha contract.
- A cross-namespace ServiceAccount still requires a separately created target-owned `WorkloadIdentityFederationGrant`.
- `kubectl describe wif NAME` displays normal configuration and status. `kubectl auth whoami` displays federation identity extras through the existing SelfSubjectReview output.

## Metrics and audit contract

Metrics expose authentication result, issuer fetch result and duration, and cache-entry counts. Labels are bounded and exclude token, subject, issuer, and namespace. Successful API requests are audited as the resulting ServiceAccount identity; the federation identifier is available in the identity extras. Federation and grant object writes are audited as ordinary API resource changes.
