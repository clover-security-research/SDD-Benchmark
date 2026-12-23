# Workload Identity HTTP Contract

This contract describes the Grafana-side API surface for workload federation. Paths are under Grafana's `/api` prefix. JSON field names are camelCase. The contract is versioned with the Grafana HTTP API and does not expose issuer discovery/JWKS implementation endpoints.

## Exchange a workload identity

`POST /api/workload-identity/exchange`

No Grafana session or existing Grafana credential is required. The request carries the signed platform identity as a bearer token. The handler applies instance, organization, account, policy, and rate-limit gates before issuing access.

Request:

```http
Authorization: Bearer <platform-issued-oidc-identity>
Content-Type: application/json
```

```json
{
  "serviceAccountUid": "optional-account-uid",
  "requestedLifetimeSeconds": 1800
}
```

`serviceAccountUid` is optional; when omitted, enabled policies matching the issuer are considered across service accounts. If supplied, policy evaluation is limited to that account. `requestedLifetimeSeconds` is optional and may only shorten the selected policy and instance maximum. The identity audience must contain the policy audience.

Success (`200`):

```json
{
  "credential": "<one-time-bearer-value>",
  "credentialId": "credential-id",
  "expiresIn": 1800,
  "serviceAccountUid": "account-uid",
  "role": "Viewer"
}
```

The credential is used as a Grafana bearer credential. It is short-lived, never returned again, and is not listed with static service-account tokens.

Failure responses use Grafana's standard API error envelope and appropriate `400`, `401`, `403`, `429`, or `5xx` status. Public messages identify signature/time, issuer/audience, missing/no matching policy, failed claim condition, disabled feature/account/policy, or rate limiting. An unauthenticated caller receives a generic condition-mismatch message. An authorized service-account reader can inspect expected and actual claim values in exchange history. Do not disclose claim details for policies/accounts the caller is not entitled to inspect.

## Manage policies

All policy operations are scoped to the service account resolved by Grafana's service-account route middleware and to its organization. Routes use the service-account numeric ID. They require authenticated Grafana users with service-account Admin/write access, except reads and history which require service-account read access. Organization administrators can administer all policies and organization state in their organization.

| Method and path | Purpose |
|---|---|
| `GET /api/serviceaccounts/{serviceAccountId}/workload-identity/policies` | List policies, including enabled state and `lastUsedAt`. |
| `POST /api/serviceaccounts/{serviceAccountId}/workload-identity/policies` | Create policy; reject creation above 20 policies. |
| `GET /api/serviceaccounts/{serviceAccountId}/workload-identity/policies/{policyUid}` | Read policy. |
| `PATCH /api/serviceaccounts/{serviceAccountId}/workload-identity/policies/{policyUid}` | Update policy fields and enable/disable state. |
| `DELETE /api/serviceaccounts/{serviceAccountId}/workload-identity/policies/{policyUid}` | Delete policy; existing issued credentials keep their own expiry. |
| `POST /api/serviceaccounts/{serviceAccountId}/workload-identity/policies/{policyUid}/check` | Evaluate a presented identity or recorded exchange without issuing a credential. |
| `GET /api/serviceaccounts/{serviceAccountId}/workload-identity/exchanges?limit=500` | List newest exchange records, capped by configured history size (default 500). |
| `POST /api/serviceaccounts/{serviceAccountId}/workload-identity/issuers/check` | Fetch and report issuer discovery/JWKS status without creating or changing a policy. |

Policy JSON has the shape below; fields may be omitted only when they have documented defaults:

```json
{
  "name": "main-branch-deploy",
  "issuer": "https://token.actions.githubusercontent.com",
  "audience": "https://grafana.example.com",
  "conditions": [
    {"claim": "repository", "operator": "equals", "value": "org/repo"},
    {"claim": "ref", "operator": "glob", "value": "refs/heads/main"},
    {"claim": "environment", "operator": "in", "value": ["staging", "production"]}
  ],
  "roleMapping": "contains(repository, 'org/') && 'Editor'",
  "maxLifetimeSeconds": 3600,
  "enabled": true,
  "staticJWKS": null
}
```

`staticJWKS` is optional and intended for Kubernetes policies whose issuer cannot be fetched by Grafana. It contains public verification keys only; private signing material is rejected.

Policy check request accepts either `{ "identityToken": "..." }` or `{ "exchangeId": 123 }`. The response lists the evaluated policy, signature/time/issuer/audience result, each configured condition's expected and actual result, the selected role or fallback, and a final `wouldIssue` boolean. It never includes a credential.

Issuer-check success response contains the discovered issuer, JWKS URI, key identifiers, fetch time, and cache status. Failures use a bounded error message and do not return secrets or issuer response bodies.

## Organization control

`GET /api/org/workload-identity` returns the effective Workload Identity state. `PATCH /api/org/workload-identity` accepts `{ "enabled": false }` and requires organization administrator permission. Disabling an organization prevents new exchanges immediately and does not change expiry of credentials already issued.

Instance-level enablement and limits are configured by the Grafana operator and are not mutable through this organization API.

## History record shape

Each history entry contains `id`, `occurredAt`, `policyUid`, `serviceAccountUid`, `outcome`, `reasonCode`, `diagnostic`, and normalized `identityClaims`. Success entries additionally contain `credentialId`, `role`, and `credentialExpiresAt`. The API returns only entries authorized for the requested service account, and never returns a raw bearer token.
