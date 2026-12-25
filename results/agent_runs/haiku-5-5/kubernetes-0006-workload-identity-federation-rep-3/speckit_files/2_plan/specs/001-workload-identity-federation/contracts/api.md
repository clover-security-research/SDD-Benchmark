# Contract: `WorkloadIdentityFederation` API

Group/version: `authentication.k8s.io/v1alpha1`. Kind: `WorkloadIdentityFederation`. Resource: `workloadidentityfederations`. Short name: `wif`. Scope: namespaced. Served only when the `WorkloadIdentityFederation` feature gate is enabled (FR-001, FR-039).

## Object shape

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  name: <string>            # DNS subdomain
  namespace: <string>       # federation namespace
spec:
  issuer:
    url: <https URL>                 # required
    discoveryURL: <https URL>        # optional
    certificateAuthority: <PEM>      # optional
  audiences: [<string>]              # optional; default kubernetes.io/workload-identity
  subjects: [<string>]               # optional; exact or prefix*
  serviceAccountRef:
    name: <DNS label>                # required
    namespace: <DNS label>           # optional; default = metadata.namespace
  claimMappings:                     # optional
    groups: {claim, prefix, expression}
    extra: [{key, valueExpression}]
    # username and uid are not accepted
  claimValidationRules: [{claim, requiredValue, expression, message}]
status:
  conditions: [IssuerReady, ServiceAccountFound]
  recentSubjects: [{subject, lastSeenTime}]
  serviceAccountLastSeenUID: <string>
  serviceAccountLastSeenTime: <timestamp>
  issuerLastRefreshTime: <timestamp>
```

Field semantics for `issuer`, `claimMappings` and `claimValidationRules` are identical to the matching fields of `AuthenticationConfiguration` (FR-002, FR-007, FR-009).

## Verbs and subresources

| Verb / path | Allowed | Notes |
|---|---|---|
| `create`, `get`, `list`, `watch`, `update`, `patch`, `delete`, `deletecollection` on the resource | Yes, subject to RBAC | Standard generic store behavior. Audit events are recorded like other writes (FR-042). |
| `update`, `patch` on `/status` | Controller identity only | User writes to `/status` are rejected by the strategy. |
| `/status` `get` | Yes | Read-only view for users. |

Changing `spec` on update drops cached identities for the federation (FR-025). Status-only updates do not change `metadata.generation`.

## Validation

Each rule names the field and the accepted form (FR-011). Errors are returned as `422 Invalid`.

| Rule | Example message |
|---|---|
| Issuer URL not `https` | `spec.issuer.url: must be an https URL, for example https://token.actions.githubusercontent.com` |
| Issuer equals a configured service-account issuer | `spec.issuer.url: must not be a service-account issuer of this cluster; use a separate issuer for federation` |
| Empty subject entry | `spec.subjects[1]: must not be empty` |
| `*` not last | `spec.subjects[2]: '*' is allowed only as the last character` |
| ServiceAccount name not a DNS label | `spec.serviceAccountRef.name: must be a DNS label (lowercase alphanumerics and '-', at most 63 characters)` |
| Claim expression does not compile | `spec.claimMappings.groups.expression: <CEL compile error>` |
| Username or UID mapping set | `spec.claimMappings.username: not supported on WorkloadIdentityFederation; the username always comes from the referenced ServiceAccount` |
| Per-namespace limit reached | `metadata: namespace "<ns>" already has <N> WorkloadIdentityFederation objects (limit <N>); raise --workload-identity-federation-max-per-namespace on the kube-apiserver to allow more` |

## Warnings

| Condition | Warning text (FR-035) |
|---|---|
| Empty `subjects` and issuer is `https://token.actions.githubusercontent.com` or `https://gitlab.com` | `spec.subjects is empty: every workflow from <issuer> is accepted; list subjects to restrict access` |

## Conditions

### `IssuerReady`

| Status | Reason | Message |
|---|---|---|
| `True` | `Fetched` | `Issuer keys refreshed at <RFC3339 time> from <discovery URL>`. |
| `False` | `DiscoveryFailed` | `Discovery at <fetched URL>: HTTP <status>: <first 1 KiB of body>`. Used when a status was received and the body is not a valid discovery document. |
| `False` | `KeysFailed` | `Fetching keys from <jwks URL>: HTTP <status>: <first 1 KiB of body>`. Used when the body is not valid key data. |
| `False` | `ConnectionFailed` | `Fetching <URL>: <dial or TLS error text>`. Used when no response was received. |
| `False` | `IssuerDisallowed` | `Issuer <url> is a service-account issuer of this cluster`. |

Redirects are followed. When a redirect ends in a failure, the message names the final URL (Edge Cases).

### `ServiceAccountFound`

| Status | Reason | Message |
|---|---|---|
| `True` | `Found` | `ServiceAccount <ns>/<name> exists and is consented`. |
| `False` | `WithinGraceWindow` | `ServiceAccount <ns>/<name> is missing; tokens remain accepted until <RFC3339 time>`. |
| `False` | `NotFound` | `ServiceAccount <ns>/<name> not found; grace window ended at <RFC3339 time>`. |
| `False` | `NotConsented` | `ServiceAccount <ns>/<name> does not allow federation from namespace <ns>; add the annotation authentication.kubernetes.io/workload-identity-federation-namespaces containing "<ns>"`. |

`ServiceAccountFound` is `False` during the grace window (FR-022) even though tokens are still accepted. The condition reports the state of the reference, and the grace window is a separate, time-bounded allowance.

## Printing

`kubectl get wif` prints columns `NAME`, `ISSUER`, `SERVICEACCOUNT`, `ISSUER-READY`, `AGE`. `kubectl describe` prints spec, all conditions and recent subjects (FR-036).

## RBAC

| Role | Rules |
|---|---|
| `admin` (namespace) | Create, get, list, watch, update, patch, delete on `workloadidentityfederations` (FR-043). |
| `edit`, `view` (namespace) | Get, list, watch on `workloadidentityfederations` (FR-043). |
| Other roles | No change (FR-044). |

Aggregation labels: write rule `aggregate-to-admin`, read rule `aggregate-to-view` and `aggregate-to-edit`.
