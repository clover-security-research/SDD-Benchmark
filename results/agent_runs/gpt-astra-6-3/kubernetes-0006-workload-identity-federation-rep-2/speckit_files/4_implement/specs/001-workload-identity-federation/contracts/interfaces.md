# Alpha interfaces

## REST and authorization

Serve under /apis/authentication.k8s.io/v1alpha1/namespaces/{namespace}/ with standard Kubernetes collection, watch, item and patch semantics.

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata: {name: main, namespace: claims-api}
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
  serviceAccount: {name: deployer}
  subjects: ["repo:vantor/claims-api:ref:refs/heads/main"]
  audiences: ["kubernetes.io/workload-identity"]
```

- workloadidentityfederations (wif) and workloadidentityfederationapprovals grant admin CRUD including patch, and admin/edit/view get/list/watch. Only system workers write federation /status. Keep existing account and role rights. Ordinary resource audit applies. Return Forbidden with namespace and limit on excess create, Invalid with field causes for malformed policy.
- WorkloadIdentityFederationApproval lives in the target namespace. Require spec.source.{namespace,name,uid} and spec.serviceAccount.{name,uid}. Admin creates it after reading both UIDs. No status.
- Require HTTPS issuer.url, optional HTTPS issuer.discoveryURL and optional issuer.certificateAuthority PEM using structured authentication semantics and system roots by default. Allow repeated issuers across objects. Require DNS-label serviceAccount.name and default serviceAccount.namespace to metadata.namespace. Empty or omitted audiences use only the example default. Explicit audiences match any entry. Reject empty entries in either list and stars except a single final subject wildcard.
- Optional spec.claimValidationRules and spec.claimMappings.groups and .extra use AuthenticationConfiguration JWT shapes, claim/prefix and CEL typing. Reject username, uid, reserved provenance keys and compilation errors even on patch. Reject mapping failures or any unapproved output for the candidate.
- status.conditions and status.recentSubjects[] with subject and RFC3339 lastSeen follow the [model](../data-model.md). IssuerReady message includes latest stage, sanitized destination without userinfo, query, fragment or sensitive paths, HTTP status when available and safe diagnostic text. Inspect only first 1 KiB on failed or malformed bodies. Allow only operator-approved public literal snippets, including HTML error labels. Otherwise withhold body. Classify TLS and connection errors without raw nested URLs or tokens.

## Operator and CLI

Default-off WorkloadIdentityFederation plus authentication.k8s.io/v1alpha1 runtime enablement. Set --workload-identity-federation-max-per-namespace (positive integer, default 50) and --workload-identity-federation-cache-ttl (nonnegative duration, default 15m).

Proposed --workload-identity-federation-policy-file loads strict YAML at startup on each replica. Absent policy permits no destinations or mapped outputs. Reject malformed policy at startup. Example for a test provider with system-trusted TLS:

```yaml
destinations:
- origin: https://issuer.example.org
  cidrs: ["192.0.2.10/32"]
  publicErrorSnippets: ["Bad Gateway"]
mappings:
- source: ci-system/main
  issuer: {url: https://issuer.example.org}
  groups: ["oidc:delivery"]
  extras: {"example.org/team": ["delivery"]}
```

Match the full issuer tuple including override and CA. Group and extra key/value grants are exact. Operator changes require coordinated restart. Federation changes are live.

kubectl create workloadidentityfederation NAME (alias wif) requires --issuer and --service-account NAME, accepts repeated --subject and --audience. Expand github to https://token.actions.githubusercontent.com and gitlab to https://gitlab.com. Pass explicit URLs unchanged. Use manifests for remote namespace and advanced options. Describe prints spec, both conditions and recent activity.

## Authentication and observability

Return system:serviceaccount:namespace:name with current UID, system:serviceaccounts, system:serviceaccounts:namespace, system:authenticated and approved mapped groups/extras. Set authentication.k8s.io/federation to namespace/name and authentication.kubernetes.io/credential-id to JTI=<jti> only when present. Extras are string arrays. Keep TokenReview, SelfSubjectReview, whoami and audit user fields consistent. Use Metadata audit level for TokenReviews and exclude credentials from errors, logs and status.

Count one apiserver_federation_authentication_total{result} per fallback with success, cache_hit (successful reuse), no_match or invalid. Record apiserver_federation_issuer_fetch_total{result} with success/error, apiserver_federation_issuer_fetch_duration_seconds histogram and apiserver_federation_cache_entries gauge. No identity, URL or token labels.
