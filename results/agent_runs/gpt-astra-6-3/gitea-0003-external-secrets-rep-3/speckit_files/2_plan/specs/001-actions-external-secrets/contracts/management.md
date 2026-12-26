# Organization management contract

Set under `[actions]` in app.ini.

```ini
EXTERNAL_SECRETS = false
EXTERNAL_SECRETS_MAX_AGE = 60s
```

Reject negative durations. Zero disables reuse. Both initial providers always read fresh.

Expose **Org → Settings → Actions → Secret backends** under `/org/{org}/settings/actions/secret-backends`. Require organization ownership, Actions enabled and CSRF protection on form changes. Hide disabled navigation. Mirror behavior under `/api/v1/orgs/{org}/actions/secret-backends` with authenticated organization scope, write scope for mutations and reqOrgOwnership. Generate Swagger from route annotations.

| Method and relative path | Result |
|---|---|
| GET / and GET /{id} | 200 list or detail with status, checked time and configured flag |
| POST / | 201 connection with no grants |
| PATCH or DELETE /{id} | 200 updated metadata or 204 removed |
| POST /{id}/check | 200 timestamp and sanitized status |
| GET or POST /{id}/grants | 200 list or 201 grant |
| PATCH or DELETE /{id}/grants/{grantID} | 200 replacement scope or 204 removed |
| POST /approvals/{jobID} | 204 approve displayed commit and environment for this caller job |
| GET /audit | 200 paginated owner review, filter by job, connection and time |

Connection JSON accepts name, provider (vault or aws), endpoint, passthrough and write-only auth. Vault auth contains AppRole role_id and secret_id per caller binding. AWS auth names a role ARN and region. Use server-managed source identity. Omitted auth on edit retains existing material. Require replacement on identity or origin change. Never echo auth, including in validation errors. Grant JSON example follows.

```json
{"all_current":false,"repo_ids":[42],"environments":["production"],"path":"secret/data/payments","field":"password"}
```

Use 401 for missing authentication, 403 for insufficient rights, 404 for disabled or foreign resources, 409 for duplicates or stale revisions and 422 for invalid scope, endpoint or provider pairing. Check every nested ID against its parent. Record actor and safe scope changes. Approval must compare the submitted commit and environment to the pending job. No API returns resolved values.
