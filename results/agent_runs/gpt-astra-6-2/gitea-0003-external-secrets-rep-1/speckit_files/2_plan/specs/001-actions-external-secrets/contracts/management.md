# Organization management contract

Both Actions and `[actions] EXTERNAL_SECRETS` must be enabled. The switch defaults to false. The proposed duration setting `[actions] EXTERNAL_SECRETS_CACHE_TTL` defaults to `60s`; zero disables reuse and negative values are invalid. Disabled routes return 404, hide navigation and make no backend calls. Existing Actions secrets use their existing routes. Enabling the feature exposes **Secret backends** under organization Actions settings. The web forms and REST handlers use the same organization service. Web mutations require CSRF protection.

## REST operations

Base path: `/api/v1/orgs/{org}/actions/secret-backends`. Use the organization's existing API token scope with the appropriate read or write level. For **every** operation verify actual Owners team membership via `org.IsOwnedBy`. Site administration alone is insufficient. Resolve each nested ID through its parent and the organization.

| Resource relative to base | Methods and successful responses |
| --- | --- |
| Collection | GET 200 paginated connection summaries, POST 201 created connection |
| `/{connection_id}` | GET 200 summary and health, PATCH 200 edited summary, DELETE 204 |
| `/{connection_id}/grants` | GET 200 paginated grants, POST 201 created grant |
| `/{connection_id}/grants/{grant_id}` | GET 200 grant, PUT 200 complete replacement, DELETE 204 |

Use Gitea list pagination and JSON error envelopes. Authentication failure returns 401, insufficient owner or token rights 403, missing or foreign objects 404, duplicate names or stale concurrent edits 409, malformed JSON 400, and invalid fields or policy-disallowed endpoints 422. GET never performs a backend read. Return only allowlisted error categories. Generate Swagger from the API option, response and endpoint declarations.

## Connection

Create supplies an org-unique lower-case ASCII name, provider (`vault` or `aws`), absolute HTTPS endpoint, provider configuration and authentication method. `passthrough_enabled` defaults to false. Vault configuration identifies AppRole mount and role ID with write-only SecretID. AWS configuration identifies region, bootstrap IAM role, scoped role mapping and operator-provisioned freshness authority. Use the configured server workload identity to assume AWS roles. Provider privileges and mappings belong to the backend administrator. Operators must enroll the trust and freshness profiles in [the research decisions](../research.md).

A response contains ID, name, provider, endpoint, non-sensitive settings, auth method, passthrough setting, revision and last reachability status. Never serialize auth input, ciphertext or raw provider responses. Omitted authentication input on PATCH preserves the current credential. Changing provider requires creating another connection. A changed trust endpoint requires explicit credential reconfiguration and enrollment for the new destination before use. Return a quoted decimal revision in ETag on individual resources. Require that revision in If-Match for PATCH, PUT or DELETE (428 if omitted, 409 if stale).

Validate the origin and resolved host addresses under the instance security egress policy before saving. Disallow userinfo, fragments and query credentials. Re-check the effective URL, DNS and direct dial under current policy for each operation, including provider-specific identity and freshness calls. Reject redirects and unsupported proxy paths. Keep TLS verification enabled. A periodic policy-checked probe supplies `unknown`, `reachable`, `unreachable` or `policy_denied` plus `checked_at`; before the first probe the timestamp is null. A live HTTP endpoint responding with an authorization denial can establish reachability. Health grants no job permission.

## Grant

Example request to the grants collection:

```json
{"path":"secret/data/payments","key":"password","repository_scope":"selected","repository_ids":[42],"environments":["production"]}
```

`all` requires an empty repository list. `selected` requires at least one distinct repository ID currently owned by the organization. An empty environments list allows any environment including an absent environment. Otherwise require exact membership of a named environment. Reject wildcard scopes, empty keys and ambiguous provider paths. The same provider canonicalizer validates grants and evaluated requests. Do not normalize ambiguous inputs into an allowed target. Show effective scope and revision on inspection.

Withdrawal or deletion takes effect for all new admissions on commit. Fence concurrent deliveries and renewals with the policy revision and invalidate affected active jobs or credentials. Keep pending cleanup visible to owners by status/count even after the resource has been removed. In-flight probes must discard results if the connection revision changed.
