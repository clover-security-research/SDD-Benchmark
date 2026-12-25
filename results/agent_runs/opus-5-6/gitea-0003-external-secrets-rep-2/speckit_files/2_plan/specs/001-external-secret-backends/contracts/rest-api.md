# Contract: REST API

Base: `/api/v1/orgs/{org}/actions/secret-backends`

- Requires a signed-in organization owner or instance administrator (`reqToken`, `reqOrgOwnership`), and a token with the organization scope: read for `GET`, write otherwise.
- All routes return 404 while `[actions] EXTERNAL_SECRETS` is off.
- Validation errors return 422. Lists take `page` and `limit` and set `X-Total-Count`.
- Request and response types go in `modules/structs/org_secret_backend.go` and are registered for Swagger.

| Method | Path | Result |
|---|---|---|
| GET | `` | 200, connections |
| POST | `` | 201, connection |
| GET | `/{id}` | 200, connection |
| PATCH | `/{id}` | 200, connection. Also enables and disables |
| DELETE | `/{id}` | 204. Grants go too, leases are released |
| POST | `/{id}/check` | 200, connection with the new check result |
| GET | `/{id}/activity` | 200, events, newest first |
| GET | `/{id}/grants` | 200, grants |
| POST | `/{id}/grants` | 201, grant |
| GET | `/{id}/grants/{grant_id}` | 200, grant |
| PATCH | `/{id}/grants/{grant_id}` | 200, grant |
| DELETE | `/{id}/grants/{grant_id}` | 204 |

A connection or grant of another organization returns 404.

## Connection

```json
{
  "id": 3,
  "name": "vault",
  "type": "vault",
  "auth_method": "job_identity",
  "address": "https://vault.example.com",
  "vault": {"namespace": "", "auth_mount": "jwt", "role": "gitea"},
  "enabled": true,
  "identity_issuer": "https://gitea.example.com/api/actions/external-secrets",
  "identity_audience": "https://gitea.example.com/api/actions/external-secrets/6c1f...",
  "check_status": "reachable",
  "checked_at": "2027-01-10T09:00:00Z",
  "created_at": "2027-01-10T08:00:00Z",
  "updated_at": "2027-01-10T08:00:00Z"
}
```

AWS connections have `"aws": {"region": "...", "role_arn": "...", "sts_address": ""}` instead of `vault`.

**Create** takes `name`, `type`, `auth_method`, `address`, `enabled` and the block for the type.

**Edit** takes the same fields as optional, except `type` and `auth_method`, which return 422 if they differ. For a connection with stored credentials, a change to `address`, `namespace`, `auth_mount`, `region` or `sts_address` must include `grant_credentials`, a list of `{"grant_id": 7, "credential": {...}}` covering every grant. Otherwise nothing is saved and the response is 422.

## Grant

```json
{
  "id": 7,
  "repository": {"id": 42, "full_name": "acme/payments"},
  "environment": "production",
  "refs": ["refs/heads/main"],
  "paths": ["secret/data/payments/*"],
  "role": "",
  "has_credential": false,
  "passthrough_role": "",
  "identity_subject": "repository_owner_id:5:repository_id:42:environment:production",
  "created_at": "2027-01-10T08:00:00Z",
  "updated_at": "2027-01-10T08:00:00Z"
}
```

`repository` is null for all repositories.

**Create and edit** take `repository_id` (0 for all), `environment`, `refs`, `paths`, `role`, `passthrough_role`, and `credential` (write only): `{"role_id", "secret_id"}` for Vault or `{"access_key_id", "secret_access_key"}` for AWS. The repository and environment cannot be edited. An edit without `credential` keeps the stored one.

## Activity entry

```json
{
  "id": 901,
  "time": "2027-01-10T09:12:00Z",
  "kind": "resolve",
  "repository": {"id": 42, "full_name": "acme/payments"},
  "environment": "production",
  "run_id": 1200,
  "job_id": 3400,
  "path": "secret/data/payments/db",
  "key": "password",
  "outcome": "success",
  "reused": false,
  "leased": false
}
```

## Never returned

Credentials, tokens, lease handles, secret values and raw backend responses, in any response or error.
