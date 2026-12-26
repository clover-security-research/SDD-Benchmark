# Contract: API

## WorkloadIdentityFederation

`authentication.k8s.io/v1alpha1`, resource `workloadidentityfederations`, singular `workloadidentityfederation`, short name `wif`, namespaced. Verbs: create, get, list, watch, update, patch, delete, deletecollection; `/status`: get, update, patch.

Served only with `--feature-gates=WorkloadIdentityFederation=true` and `--runtime-config=authentication.k8s.io/v1alpha1=true`.

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  name: deployer
  namespace: claims-api
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
    # discoveryURL: https://...
    # certificateAuthority: <PEM>
  # audiences: []            # omit to use the derived audience
  subjects:
  - repo:vantor/claims-api:ref:refs/heads/main
  serviceAccountRef:
    name: deployer
    # namespace: claims-api
  claimValidationRules:
  - claim: repository_owner
    requiredValue: vantor
  claimMappings:             # needs operator approval
    groups: {claim: groups, prefix: "oidc:"}
    extra:
    - {key: vantor.example/repository, valueExpression: claims.repository}
status:
  effectiveAudiences:
  - https://api.prod.example.com/namespaces/claims-api/workloadidentityfederations/deployer
  conditions:
  - {type: Accepted, status: "True", reason: Accepted, observedGeneration: 1}
  - {type: IssuerReady, status: "True", reason: KeysFetched, observedGeneration: 1}
  - {type: ServiceAccountFound, status: "True", reason: Found, observedGeneration: 1}
  recentSubjects:
  - {subject: "repo:vantor/claims-api:ref:refs/heads/main", lastSeenTime: "2026-12-26T10:00:00Z"}
```

Rules are in [data-model.md](../data-model.md). Conditions and timestamps above are abbreviated.

## ServiceAccount consent

```yaml
apiVersion: v1
kind: ServiceAccount
metadata: {name: deployer, namespace: payments}
allowedFederations:
- namespace: ci-system            # every federation in ci-system
- namespace: other-ci
  name: payments-deploy           # this federation only
```

## Required error messages

Wording may be polished in review; the named facts must stay.

| Case | Status | Message must contain |
|---|---|---|
| No subjects | 422 | `spec.subjects`: list at least one subject, such as `repo:my-org/my-repo:ref:refs/heads/main`; use `*` to accept every subject of a dedicated issuer |
| Prefix too broad for a public issuer | 422 | The entry, and that the full organization or group followed by `/` is required |
| No audience available | 422 | No cluster audience is configured; set `spec.audiences`, or ask the cluster operator to set `clusterAudience` |
| Audience reserved | 422 | The value, and that it is reserved. It must not say by which federation or authenticator. |
| Group mapping not approved | 422 | No operator approval matches this issuer, claim and prefix |
| Extra key not approved | 422 | The key, and that the operator must approve it |
| Namespace limit reached | 403 | The limit, and the current count |

## Condition messages

- `IssuerReady=False` names the configured URL (`discoveryURL` if set, else `url`), the stage (`discovery` or `keys`), and the reason. Examples:
  - `discovery fetch for https://idp.example.com failed: HTTP 200 with content type text/html, expected JSON`
  - `discovery fetch for https://10.0.0.8 refused: destination is not permitted; the cluster operator controls permitted destinations`
  - `keys fetch for https://idp.example.com failed: certificate is not trusted`
- A redirect may add `after redirect to host <host>`.
- If last good keys are in use, the message ends with the time they stop working.
- Never present: response bodies, received `issuer` or `jwks_uri` values, other header values, full redirect URLs, resolved addresses, certificate contents, tokens.
- `ServiceAccountFound=False` for another namespace always has reason `ServiceAccountUnavailable` and the message `the ServiceAccount does not exist or does not allow this federation`.

## Default roles

| Role | `workloadidentityfederations` | `workloadidentityfederations/status` |
|---|---|---|
| `admin` | get, list, watch, create, update, patch, delete, deletecollection | none |
| `edit`, `view` | get, list, watch | none |

Rules are added to `system:aggregate-to-admin` and `system:aggregate-to-view`, and only when the gate is on.
