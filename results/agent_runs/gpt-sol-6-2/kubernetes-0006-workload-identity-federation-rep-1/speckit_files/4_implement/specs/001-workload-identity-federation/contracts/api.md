# API, Operator and CLI Contracts

## Resource endpoints

Both resources are namespaced built-in `authentication.k8s.io/v1alpha1` APIs, gated by `WorkloadIdentityFederation` (default false). Standard discovery, list/watch, CRUD, field validation and Kubernetes error conventions apply. Federation status has a separate `/status` subresource. Disabling service of either resource disables the corresponding trust path and leaves persisted data inactive.

| Resource | Spec |
|---|---|
| `workloadidentityfederations` (`wif`) | `issuer.url`, optional `issuer.discoveryURL`, `issuer.certificateAuthority` (PEM) and `issuer.audiences`; optional `subjects`, `claimValidationRules`, group and extra entries under `claimMappings`; required `targets` keyed by name, with optional `subjects` and `serviceAccountRef` (namespace/name/uid) |
| `workloadidentityfederationgrants` | `federationRef` (namespace/name/uid/generation), `targetName`, and local `serviceAccountRef` (name/uid). Approve through create and withdraw through delete. Reapproval replaces the grant |

An omitted or empty audience list becomes `[kubernetes.io/workload-identity]`. A nonempty list supplies the complete set. Namespaced admin receives writes via RBAC aggregation, while admin, edit and view receive federation reads. Destination grant writes aggregate into destination admin only. Status writes require separate permission. Exceeding the operator-managed namespace limit produces a quota rejection.

## Operator policy

Proposed kube-apiserver options select an operator-owned ConfigMap in a protected system namespace for versioned federation policy. The policy sets the namespace quota and verification reuse TTL, defaulting to 50 and 15 minutes. It specifies allowed HTTPS destinations with host, port and permitted address ranges, plus exact group allowlists scoped by source and destination namespace. An empty destination or group policy confers no corresponding permission. Include the operator policy revision in per-server freshness checks and verifier generations. Validate the policy before activation. Missing, invalid or stale operator policy disables federation on that replica until it has current valid policy. Apply the revocation bound from the acknowledged policy write.

Apply destination policy to every discovery, JWKS and redirect destination, including the IP selected for the connection. Require hostname and certificate verification using system roots or the federation's configured roots. Bound fetch time, redirects, response size and concurrency, and avoid ambient proxy configuration. Report status as a fixed operation/reason and sanitized endpoint (scheme and authority), with HTTP code or categorized transport, TLS or parse failure. Publish per-target ServiceAccount availability and aggregate `ServiceAccountFound` across configured targets.

## Kubectl

```text
kubectl create workloadidentityfederation NAME --issuer=URL|github|gitlab \
  --service-account=NAME [--subject=PATTERN]... [--audience=AUDIENCE]...
kubectl describe wif NAME -n NAMESPACE
```

The create command uses a single local target and supports standard create namespace, dry-run and output options. GitHub expands to `https://token.actions.githubusercontent.com` and GitLab to `https://gitlab.com`. Use manifests for multiple targets, consent and advanced issuer policy. Describe displays the configuration, conditions, target availability and recent subjects.
