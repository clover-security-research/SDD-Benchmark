# Workload identity HTTP contract

## Exchange

POST `/api/workload-identity/token` with `application/x-www-form-urlencoded`. No Grafana session is required. Require exactly one grant_type of `urn:ietf:params:oauth:grant-type:token-exchange`, subject_token_type of `urn:ietf:params:oauth:token-type:id_token`, and compact signed subject_token. Optional service_account selects a UID, requested_lifetime is a positive integer number of seconds. Reject duplicate or malformed parameters. Return JSON with Cache-Control: no-store and Pragma: no-cache.

```json
{
  "access_token": "glwi_<signed-credential>",
  "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
  "token_type": "Bearer",
  "expires_in": 3600,
  "service_account": "sa-dashboard-sync",
  "role": "Viewer"
}
```

Grant rejection returns 400 with error `invalid_grant` and a human-readable error_description. A verified mismatch describes each evaluated candidate's policy name, account name, org ID/name, and failed checks with claim name, expected and actual value (explicitly mark missing). Include only checks whose configured keys verified that identity. Unknown, expired, premature or unverifiable inputs get a verification or no-trust reason without candidate detail. An explicit UID never broadens the search. Rate limiting returns 429 and Retry-After. Infrastructure failures return 5xx without tokens or upstream secrets.

Use the access token with Authorization: Bearer at normal service-account endpoints. An explicit X-Grafana-Org-Id must equal the signed org. Reject malformed/conflicting org selections, invalid signatures, unknown local keys and expired credentials. Audit and authorization consume the issued identity.

## Management

Under `/api/serviceaccounts/:serviceAccountId/workload-identity`, resolve the account in the request org through the existing ID/UID resolver. Accept and return JSON. Use scoped read access for reads and scoped trust-policy write access for mutations and checks. Return 403 for denied operations, 404 for absent scoped resources, 400 for invalid fields and 409 on the policy limit or a conflicting edit.

| Method and suffix | Input | Output |
| --- | --- | --- |
| GET /policies | None | 200 array of policy objects |
| POST /policies | Policy fields below | 201 saved object with UID, creator and timestamps |
| PATCH /policies/{uid} | Changed mutable fields, including enabled | 200 updated object |
| DELETE /policies/{uid} | None | 204 |
| POST /check-issuer | issuerKind, issuer, optional publicJwks | 200 metadata and public keys with source, or bounded upstream status and body when available in a failed check |
| POST /check-policy | Policy UID or draft plus exactly one of subjectToken and exchangeId | 200 evaluation with verification status, audience and individual condition results, effective role if valid, and reasons. Historical input must belong to this account. |
| GET /exchanges | Optional opaque cursor and bounded limit | 200 items plus nextCursor, newest first, within configured history depth. Return claims, decision and success metadata only. |

A writable policy contains name, enabled, issuerKind, issuer, audience, conditions, optional roleMapping, maxLifetimeSeconds and optional publicJwks (Kubernetes only). Use camelCase JSON. Example condition objects are `{"claim":"repository","operator":"equals","value":"acme/dashboards"}`, `{"claim":"ref","operator":"glob","value":"refs/heads/*"}` and `{"claim":"environment","operator":"in","values":["prod","stage"]}`. Check responses carry claim, operator, expected, actual, missing and matched. Check operations have no issuance or exchange-history side effects. Render diagnostics as text.

GET and PUT `/api/serviceaccounts/workload-identity/settings` expose the current org's enabled boolean to org admins. Use a literal route separate from the dynamic account route. Org enablement cannot override operator controls.
