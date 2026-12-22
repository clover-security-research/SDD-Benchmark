# External interfaces — Actions external secrets

## Instance and settings

Set `[actions] EXTERNAL_SECRETS_ENABLED = true` and configure `EXTERNAL_SECRETS_ALLOWED_HOSTS` with explicit HTTPS destinations, including AWS STS when used. Both settings are instance-managed. Existing instance security rules apply as an additional check. Org owners manage connections, grants, health and audit under **Org → Actions → Secret backends**. Repository administrators manage environments and their reviewers under repository Actions settings. Pending deployment approval is available to designated reviewers on the affected run.

## Organization API

Base path `/api/v1/orgs/{org}/actions/secret-backends`. Apply organization owner and applicable token scope checks. Return 404 while disabled or on cross-organization identifiers, 403 for unauthorized access to an accessible org, 422 for invalid inputs including blocked endpoints, and 409 for duplicate names.

| Operation | Endpoint suffix | Success |
| --- | --- | --- |
| List or create | `GET /`, `POST /` | 200 paginated list or 201 connection |
| Read, update or delete | `GET /{id}`, `PATCH /{id}`, `DELETE /{id}` | 200 connection or 204 |
| List or create grants | `GET /{id}/grants`, `POST /{id}/grants` | 200 paginated list or 201 grant |
| Update or delete grant | `PATCH /{id}/grants/{grant_id}`, `DELETE /{id}/grants/{grant_id}` | 200 grant or 204 |
| List audit events | `GET /audit` | 200 paginated events, filterable by connection and attempt |

Connection input fields are `name`, `provider` (`vault` or `aws_secrets_manager`), `endpoint`, `auth_method`, provider-specific `auth_settings`, and `passthrough_enabled`. Omitting auth settings on patch preserves them. Changing provider or auth method requires complete replacement settings. Response includes ID, name, provider, endpoint, auth method, passthrough status, and health status/check time. Auth settings are write-only. Grants use `path`, either `all_repositories` or `repository_ids`, and optionally `environment`. A blank environment selector applies to any eligible environment context.

## Workflow

On a job with steps, declare a mapping named `external-secrets`. Use the separate `external_secrets` expression context in runner-side job env and steps.

```yaml
external-secrets:
  API_TOKEN:
    connection: team-vault
    path: kv/data/services/${{ inputs.service }}
    key: token
  TOOL_TOKEN:
    connection: team-vault
    passthrough:
      paths:
        - kv/data/tool-config
```

A value request has exactly one path and key. A passthrough request has a nonempty path list and grants read-only access using a provider credential. `${{ external_secrets.API_TOKEN }}` selects the external value. `${{ secrets.API_TOKEN }}` selects the stored secret. Path expansion supports job-start contexts such as inputs and matrix. It excludes secrets and step results. Vault uses exact canonical API paths and AWS uses full secret ARNs with JSON object keys. Reject ambiguous paths, alternate encodings, and paths containing query or fragment syntax. Failure ends the job before steps and shows a sanitized reason. Successful summaries show alias, connection, and safe target only to authorized job viewers.

## Runner and provider

The runner advertises support for external secret delivery and deadlines during registration and heartbeat. The authenticated task response supplies a separate alias-to-value map and a conservative remaining lease lifetime derived from the first deadline. Authenticated updates are monotonic by sequence and bound to the assigned task. The runner masks values before evaluating job env or starting steps, redacts output and log submissions, and applies stop deadlines to the entire job execution. An older runner cannot claim an external-secret job.

Provider calls consume server-verified repo and environment identity and canonical action scope. Supported Vault dynamic engine outputs must carry lease metadata for job delivery. Vault passthrough returns a service token with a provider TTL and a releasable handle. AWS reads use latest `AWSCURRENT` under a per-operation scoped role session and expose only the selected string. Unsupported operations return a fixed capability denial. Health probes use Vault health or AWS identity checks.
