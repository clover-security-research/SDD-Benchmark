# Organization secret backend management contract

Use the Gitea JSON REST API prefix `/api/v1/orgs/{org}/actions/secret-backends`. Mount this group only on the organization router in `routers/api/v1/api.go`. The owner page lives under `/org/{org}/settings/actions/secret-backends` and uses the same service methods. Show its Actions settings navigation entry only when available to the signed-in owner.

Require Actions and external secrets enabled, authenticated organization owner membership and the applicable organization token scope on every API operation, including list, status and approvals. Reject public-only tokens. `reqOrgOwnership()` permits a site administrator override, so explicitly check `organization.IsOrganizationOwner` for both web and API requests. The web page uses Gitea's CSRF-protected form posts. Scope all child lookups by organization and connection ID.

| Method and relative path | Request | Success |
| --- | --- | --- |
| GET / | Standard page and limit | 200, connection metadata list |
| POST / | Create connection | 201, connection metadata |
| GET /{id} | — | 200, connection metadata with last health check |
| PATCH /{id} | Partial connection update, including write-only credential replacement | 200, updated metadata |
| DELETE /{id} | — | 204, connection removed from resolution and grants withdrawn atomically |
| GET /{id}/grants | Standard page and limit | 200, grant list |
| POST /{id}/grants | Complete grant | 201, grant with assigned ID |
| PUT /{id}/grants/{grant_id} | Complete replacement grant | 200, updated grant |
| DELETE /{id}/grants/{grant_id} | — | 204 |
| POST /environment-approvals | Job ID, run attempt ID, exact environment | 201, approval metadata (200 for identical existing approval) |

**Connection input.** Require `name`, `provider`, `endpoint` and `auth`. Permit `passthrough_enabled` (default false). Use a lowercase organization-local slug for the workflow identifier. Endpoints must be valid provider base URLs, exclude userinfo, query and fragment, and satisfy the instance's outbound policy. Changing the endpoint requires explicit credential replacement/rebinding. The `auth.method` field selects the provider-specific settings below.

| Provider | Auth method and fields | Workload binding |
| --- | --- | --- |
| `vault` | `approle` with auth mount, bootstrap role ID and write-only secret ID | Backend admin provisions per-workload AppRoles for repository and approved environment or explicit absence, derived from immutable IDs and exact environment. |
| `aws-secrets-manager` | `iam-role` with region, target role ARN, optional write-only external ID and a designated bootstrap IAM credential source | Assume the authorized role with verified workload attributes and a restricted session policy. Limit access to the configured account, region and KMS permissions required for reads. |

**Connection output.** Return ID, identifier, provider, endpoint, nonsecret auth settings, whether credentials are configured, passthrough enablement, timestamps and a health object. Its `result` is `unknown`, `reachable`, `unreachable` or `blocked`. The `checked_at` timestamp is null until checked. Saving validates endpoint policy independently of later reachability. The settings form provides a blank replacement credential input and never prepopulates it. Reading a connection or probing its status reveals no credential and does not fetch a secret.

**Grant body.** This grant allows one repository to read the payments password in production.

```json
{
  "path": "secret/data/payments",
  "keys": ["password"],
  "repositories": {"mode": "selected", "ids": [42]},
  "environments": {"mode": "named", "names": ["production"]},
  "modes": ["read"]
}
```

Support repository mode `all` and environment mode `any` without lists. Reject an empty selection, foreign repository ID, unknown mode, wildcard resource, ambiguous path, empty key or unsupported provider resource. For AWS require a complete secret ARN in the bound region/account. Passthrough requires connection opt-in, a matching `passthrough` grant and a provider capable of enforcing the exact boundary. Withdrawing any required permission fences future delivery and renewal.

**Approvals.** The owner sees pending named-environment jobs in organization settings, with repository, run, attempt, job, commit and environment. The service takes `job_id`, `run_attempt_id` and `environment`, loads immutable job/run context and checks current eligibility and organization membership. Approval makes a queued job eligible for the usual dispatch checks. A stale, terminal or mismatched attempt is rejected. An approval never overrides fork provenance.

**Errors.** Use Gitea's API error envelope. Return 401 for missing authentication, 403 for inadequate authority, 404 for disabled management or unavailable scoped objects, 409 for conflicting identifiers or stale approval state, and 422 for invalid bodies or endpoint policy rejection. Exclude submitted credentials, expanded workflow inputs, raw backend errors and lease handles from every response. Views render neutral codes and the latest check time. Use English strings in `options/locale/locale_en-US.json`. Document the proposed routes in Gitea Swagger annotations and regenerate the API description during implementation.
