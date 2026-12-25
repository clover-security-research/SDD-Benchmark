# Contract: Management API (authenticated)

Base `/api/serviceaccounts/:serviceAccountId` (UID or ID resolved by existing `saUIDResolver`). Read = `serviceaccounts.workloadidentity:read`, write = `serviceaccounts.workloadidentity:write` scoped to the service account.

| Method & path | Permission | Purpose |
|---|---|---|
| GET `/trust-policies` | read | list policies |
| POST `/trust-policies` | write | create (validation per data-model; 409/422 on >20 or missing condition) |
| GET/PUT/DELETE `/trust-policies/:policyUid` | read/write/write | get, update (incl. enable/disable), delete |
| POST `/trust-policies/check-policy` | write | body `{policyUid?, token? , exchangeId?}` → per-condition `{claim, operator, expected, actual, passed}`, `mappedRole`, `cappedRole`; issues nothing, records nothing as success |
| POST `/trust-policies/check-issuer` | write | body `{issuer}` → `{discovery, jwks}` or `{status, excerpt}` (≤200 chars) |
| GET `/exchanges?limit&continue` | read | newest first, max 500; `presentedToken` omitted unless caller has write |
| GET `/exchanges/:id` | read | single entry, same redaction |

Org settings: `GET/PUT /api/org/workload-identity` → `{enabled}`; write requires org admin (`orgs:write`).

Policy JSON: `{uid,name,enabled,issuer,issuerKind,audience,conditions:[{claim,operator,value}],roleMapping,maxLifetimeSeconds,jwks,created,updated}`.
