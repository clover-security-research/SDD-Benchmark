# External Secrets Interfaces

## Management

`[actions] EXTERNAL_SECRETS = false` by default. When enabled, Org → Actions → Secret backends exposes connections, grants and reachability status to owners. The matching API v1 routes require organization owner authorization and applicable token scope.

| Resource under `/api/v1/orgs/{org}/actions/secret-backends` | Operations |
| --- | --- |
| Collection | GET paginated list, POST create |
| `/{name}` | GET configuration metadata and status, PATCH partial update, DELETE remove |
| `/{name}/grants` | GET paginated list, POST create |
| `/{name}/grants/{id}` | GET, PATCH, DELETE |

Use conventional 200/201/204 responses, `X-Total-Count` for lists and the common API error response. Return 403 to authenticated non-owners, 404 when the feature or resource is unavailable, 422 for invalid input and 409 for name conflicts. Fields include `name`, `provider`, `endpoint`, `auth_method`, typed `provider_settings`, `enabled` and `allow_passthrough`. Auth material is write-only. Omitted update fields retain their values. Read responses contain only public settings and the last probe time and outcome. Grant fields are `all_repositories`, `repository_ids`, optional `environment`, and `paths`. The path list contains exact resources. No wildcard grants in 1.29.

Vault settings identify the HTTPS origin, JWT mount, resource profiles and approved role mappings. AWS settings identify the HTTPS regional Secrets Manager endpoint, region and IAM role, with write-only bootstrap credentials. Server-selected regional STS destinations obey the same instance egress policy.

## Workflow

Proposed job-level declaration in a concrete executable workflow job:

```yaml
external-secrets:
  SERVICE_TOKEN:
    connection: central-vault
    path: kv/data/services/${{ inputs.service }}
    key: token
```

Use the result as `${{ secrets.SERVICE_TOKEN }}`. A job can declare `environment: production` and wait for a repository administrator to approve the named environment on the job view. Approval is tied to the attempt. Reusable child jobs declare their own references and evaluate the invoking repository identity and resolved inputs. Declarations on call wrappers, invalid expressions, alias conflicts and unknown fields fail validation. Allow only supported scalar path expressions. Reject ambiguous or escaped resource syntax, dot segments and empty path segments before backend access.

Vault paths are exact API resource paths relative to `/v1/`, including the mount and KV v2 `data` segment where applicable. Vault reads select a string field. AWS accepts a full secret ARN, selects a string key from JSON `SecretString`, and requests `AWSCURRENT`. For Vault token passthrough use `mode: passthrough` and omit `key`. The path limits the token's backend access. Require both connection opt-in and an enforceable provider role. Denial, unsupported modes and unavailable current values fail the job before steps start.

## Runner and reporting

Deliver only to the assigned runner through authenticated task pickup using the existing task Secrets map. Supported runners mask external aliases before emitting logs. Enforce masking at Gitea's persistence boundary for runner logs, outputs and job summaries as well. Unsupported runner versions cannot receive external values. Job failures use a stable redacted reason, and summaries list safe aliases and connection names.

Owner audit history includes grant/connection actions, denials and successful resolutions, and lease acquisition, renewal, revocation, retry and expiry outcomes. Metrics use low-cardinality labels such as provider and outcome. Report rotation latency only with trustworthy provider-side timing for an observed version change. No reuse hit ratio is reported when reuse is disabled.
