# Contract: `WorkloadIdentityFederation` API resource

Group/version `authentication.k8s.io/v1alpha1`, kind `WorkloadIdentityFederation`, plural
`workloadidentityfederations`, short name `wif`, namespaced. Served only when the
`WorkloadIdentityFederation` feature gate is on **and** `authentication.k8s.io/v1alpha1` is enabled in
`--runtime-config`. Field rules are in [../data-model.md](../data-model.md).

## Endpoints

| Verb | Path |
|---|---|
| create, list, watch, deletecollection | `/apis/authentication.k8s.io/v1alpha1/namespaces/{ns}/workloadidentityfederations` |
| get, update, patch, delete | `…/workloadidentityfederations/{name}` |
| get, update, patch | `…/workloadidentityfederations/{name}/status` |
| list, watch | `/apis/authentication.k8s.io/v1alpha1/workloadidentityfederations` |

## Example

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  name: github-main
  namespace: claims-api
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
    # discoveryURL: https://…          optional
    # certificateAuthority: |          optional PEM bundle
  audiences: []                        # empty: the cluster federation audience
  subjects:
  - repo:vantor/claims-api:ref:refs/heads/main
  - repo:vantor/claims-api:environment:*    # prefix; '*' only as last character
  serviceAccountRef:
    name: deployer
    # namespace: payments              optional; needs acceptance on that ServiceAccount
  claimValidationRules:
  - expression: claims.repository_owner == "vantor"
    message: token must come from the vantor organisation
  claimMappings:
    groups:
      expression: claims.teams
    extra:
    - key: example.com/run-id
      valueExpression: claims.run_id
status:
  audiences:
  - https://api.prod-eu.example.com
  conditions:
  - type: Accepted
    status: "True"
    reason: Accepted
  - type: IssuerReady
    status: "True"
    reason: KeysLoaded
  - type: ServiceAccountFound
    status: "True"
    reason: Found
  recentSubjects:
  - subject: repo:vantor/claims-api:ref:refs/heads/main
    lastSeenTime: "2026-12-26T10:15:00Z"
```

## Cross-namespace acceptance (on the target ServiceAccount)

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: deployer
  namespace: payments
  annotations:
    authentication.k8s.io/accepted-federations: ci-system/github-stellwerk-payments
```

## Write-time responses

| Situation | Result |
|---|---|
| Feature off or group-version disabled | `404` for the resource |
| No subjects; issuer not `https`; `*` not last; duplicate subject or audience | `422`, cause names the field and the allowed form |
| `subjects: ["*"]` with a well-known public issuer | `422` on `spec.subjects` |
| `subjects: ["*"]` otherwise | accepted, with warning: every identity the issuer can mint will be accepted |
| Prefix without `/` on a well-known public issuer | accepted, with warning: the prefix spans organisations |
| Issuer equals a ServiceAccount issuer or operator-configured issuer | `422` on `spec.issuer.url` |
| Expression does not compile; reserved extra key | `422` with the compiler / validation message |
| Namespace already holds the maximum | `403`, message states the limit |
| `status` in a write to the main resource; `spec` in a write to `/status` | silently reset to the stored value |

## Status condition messages

Fixed text plus only these variable parts: the issuer or discovery URL as written in the spec, an HTTP
status code, a content-type bucket, a byte count, a redirect hop number, the per-namespace limit. Never:
response body, response header bytes, resolved IP addresses, redirect targets, the `jwks_uri` value.

| Reason | Message shape |
|---|---|
| `DestinationNotPermitted` | `<url>: destination not permitted for issuer fetches; a cluster operator can allow it with --workload-identity-federation-allowed-issuer-cidrs` |
| `NameResolutionFailed` / `ConnectionFailed` / `TLSFailed` / `Timeout` | `<url>: <category> while fetching the <discovery document\|key set>` |
| `RedirectRefused` | `<url>: redirect refused at hop <n> (not https, not a permitted destination, or too many redirects)` |
| `ResponseTooLarge` | `<url>: response larger than <limit>` |
| `UnexpectedStatus` | `<url>: HTTP <code>, content type <bucket>, <n> bytes; not usable as a <discovery document\|key set>` |
| `InvalidDocument` | `<url>: HTTP 200, content type <bucket>, <n> bytes; could not be parsed as a <discovery document\|key set>` |
| `NotFoundOrNotAccepted` | `ServiceAccount <ns>/<name> does not exist or has not accepted this federation` |
| `NotFound` | `ServiceAccount <ns>/<name> does not exist` |
| `IssuerConflict` | `issuer is used by the cluster's own authenticators and cannot be federated` |
| `NamespaceLimitExceeded` | `namespace holds more than <limit> federations; only the oldest <limit> are active` |
| `ClusterAudienceNotConfigured` | `no audiences listed and the cluster has no federation audience configured` |

When a failure concerns the key location or a redirect hop, `<url>` is still the URL from the spec and
the message names the stage.

## Default RBAC

| ClusterRole | `workloadidentityfederations` | `…/status` |
|---|---|---|
| `admin` | get, list, watch, create, update, patch, delete, deletecollection | none |
| `edit` | get, list, watch | none |
| `view` | get, list, watch | none |
