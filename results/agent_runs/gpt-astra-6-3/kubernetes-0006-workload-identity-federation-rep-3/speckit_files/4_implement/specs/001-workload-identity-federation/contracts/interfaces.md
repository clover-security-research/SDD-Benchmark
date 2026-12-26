# Alpha interfaces

## API and access

Under `/apis/authentication.k8s.io/v1alpha1/namespaces/{namespace}/`, expose `workloadidentityfederations` (short name wif) and `workloadidentityfederationapprovals`. Use standard collection POST, GET and watch, named GET, PUT, PATCH and DELETE, and authorized all-namespace list/watch. See [fields](../data-model.md). Only grants have a /status endpoint. Grant status update and patch to the internal publisher alone in bootstrap policy. Aggregate read verbs into view, edit and admin and mutation verbs into admin only for both resources. Leave account and binding rules unchanged.

Return standard Status responses with field causes for invalid input (422), forbidden policy or capacity (403 including applicable limit), stale versions (409) and exhausted storage retries (503). Missing accounts or approvals confer no identity. Gate off removes discovery and routes for both resources.

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  namespace: claims-api
  name: github-main
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
  subjects: ["repo:vantor/claims-api:ref:refs/heads/main"]
  serviceAccountRef:
    name: deployer
```

## Operator controls

- WorkloadIdentityFederation defaults false. Enable both resources with the gate unless explicitly disabled by runtime config. Reject partial enablement. Never allow runtime config to bypass the gate.
- `--workload-identity-federation-max-per-namespace=50` requires a positive integer. `--workload-identity-federation-cache-ttl=15m` requires a nonnegative duration.
- Proposed `--workload-identity-federation-policy-file` accepts startup YAML with allowedInternalDestinations entries {host, port, cidrs} and mappingPermissions entries {grantNamespace, grantName, issuerURL, discoveryURL, caSHA256, serviceAccountNamespace, serviceAccountName, groups, extras}. Use exact group names and an extras map from key to permitted string values. Pin effective discovery and root configuration (system for default roots). Omission denies both extensions. Validate strictly at startup. Roll out identical policies to all instances. Reject unapproved mapping configuration at write and recheck all outputs at runtime, including after restart. Always prohibit system: groups and Kubernetes-reserved extra domains and attribution keys.

## Client and identity

`kubectl create workloadidentityfederation NAME --issuer ISSUER --service-account NAME [--subject PATTERN]... [--audience VALUE]...` accepts alias wif, standard namespace, output and dry-run flags. Preserve repeated values literally. Expand github to https://token.actions.githubusercontent.com and gitlab to https://gitlab.com. Pass explicit HTTPS URLs through. Use manifests for remote targets. Describe renders spec, both conditions with messages and recent subjects.

A successful request returns system:serviceaccount:NS:NAME, live UID, system:serviceaccounts, system:serviceaccounts:NS and system:authenticated exactly once plus approved mappings. Extra arrays include `authentication.k8s.io/federation` with NS/GRANT and, only with jti, `authentication.kubernetes.io/credential-id` with JTI=VALUE. Preserve these through SelfSubjectReview, whoami, TokenReview and audit user.extra. Explicit TokenReview audiences require and return the nonempty token/grant/request intersection. Direct and default reviews require token/grant overlap and report local API acceptance scope. Failed reviews return authenticated false. Failed bearer authentication yields 401 and authorization denial yields 403.

## Telemetry

Expose ALPHA component-base metrics. Increment `apiserver_federation_authentication_total{result}` once per fallback attempt. Use success for cold success, cache_hit for revalidated warm success, no_match for absent eligible policy and invalid for malformed evidence or failed verification. Count each outbound fetch by success or error in `apiserver_federation_issuer_fetch_total{result}`, record seconds in `apiserver_federation_issuer_fetch_duration_seconds` and gauge candidate entries in `apiserver_federation_cache_entries`. No identity, URL or token labels.
