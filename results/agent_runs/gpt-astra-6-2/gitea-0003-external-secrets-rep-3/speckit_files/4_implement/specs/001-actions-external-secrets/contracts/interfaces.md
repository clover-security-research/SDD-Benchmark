# External secret interfaces

## Organization management

The REST prefix is `/api/v1/orgs/{org}/actions/secret-backends`. Org → Settings → Actions → Secret backends uses the same service authorization, validation and sanitized DTOs. Require authenticated organization owner membership and appropriate organization token scope on every route. Apply normal CSRF protection to web forms. Disabled features are unavailable. Scope all ID lookups to the organization.

| Method and suffix | Input and success |
| --- | --- |
| GET collection or /{id} | Paginated summaries or owner detail (200). Include ID, name, provider, endpoint, binding identities, credential-configured indicator, revision, passthrough flag, last health result/time. |
| POST collection | Name, provider, endpoint, workload bindings, write-only authentication settings, passthrough flag default false. Create (201) without grants. |
| PATCH /{id} or DELETE /{id} | Optional patch fields and expected revision, or expected revision for deletion. Omitted credential means retain it. Return sanitized detail (200) or deletion acknowledgment (204) once access is fenced. |
| GET or POST /{id}/grants | Paginated grants (200), or create one exact path/key with repository selector and optional environments (201). |
| PATCH or DELETE /{id}/grants/{grant_id} | Modify (200) or remove (204) using expected revision. Atomically advance connection authority revision and fence affected active registrations. |

Use page/limit and X-Total-Count for lists. Reject unauthorized actors (403), missing or cross-org objects (404), revision conflicts (409) and invalid selectors, provider modes or destinations (422). Return safe field errors and correlation IDs. Never echo submitted credentials or provider response bodies. Include owner actions to approve a reviewed workflow revision and approve an environment for a pending job attempt in the web settings/job view. Record actor and outcome of both actions.

## Workflow and task handoff

A job-level env scalar must consist of one complete call. Connection and key are quoted literals. A path may contain literal components or whole-component substitutions from resolved scalar workflow inputs or approved caller context (initially `github.repository_owner` and `github.event.repository.name`). Use the caller repository record to derive those context values. Reject empty components, dot segments, separators inside a substitution, percent escapes, control bytes, unknown expressions and ambiguous YAML keys. Allow provider-specific canonical full ARNs for AWS. Do not normalize an ambiguous path into an allowed one.

```yaml
env:
  DB_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password') }}
```

For direct access, use the same argument shape with `secrets.extToken(...)` in a separate env declaration. Each call requests one token for exactly one field. Only a verified projection-engine profile with owner opt-in may fulfill it. Reject external calls in other expression positions. Parse the outer call and nested substitutions structurally before general expression interpolation. Ordinary stored secret references follow existing behavior.

Use a qualified runner's authenticated task claim. Send ephemeral values through `Task.Secrets`, rewriting the outgoing workflow aliases only after all declarations succeed. Install masks before debug tracing, steps, log upload, outputs and summaries. Suppress secret-bearing outputs and reject unsupported runners before issuing credentials. Extend the authenticated runner protocol with capability negotiation and per-task lease expiry/heartbeat acknowledgment. Bind all updates to assigned runner, task and active attempt. A heartbeat returns only the last confirmed deadline or a stop signal. Never use a task ID alone as authentication.

Show authorized Actions readers the env reference name, result, time and lease state on the job. Reveal canonical paths only after a separate owner/path-metadata permission check. Diagnostics identify a failed declaration by env name and safe reason code.

## Backend operations

A provider adapter exposes probe, establish workload identity, resolve latest field, validate current access, issue scoped token, renew and release. Unsupported operations return a capability error before issuing anything. Safe results include version, effective timestamp when available, correlation ID and expiry. Plaintext and bearer handles cross only the in-memory delivery boundary.

| Profile | Mediated read | Dynamic lease / direct access |
| --- | --- | --- |
| Vault AppRole | Workload-specific role and policy. Read current KV v2 on authoritative node and project one field. | Qualified dynamic engines support per-job leases with bounded cleanup. Direct access requires the separately provisioned field-projection engine. |
| AWS IAM role | Workload-specific STS session, exact secret ARN, AWSCURRENT, strong pre/post checks against the operator's change record. | Both operations denied for ordinary Secrets Manager. |

For the Vault projection engine, authenticate its online authorization call to Gitea using a connection-bound service identity over verified TLS. Submit registration ID, bound Vault token identity and canonical tuple. Answer allow only for the registered workload, exact field and live attempt under current policy. Deny on disablement, timeout, lost heartbeat, end or stale grant. Disable response caching and reject replay of an allow decision for a later read. Give the job token no access to raw KV, old versions, token management or the validation interface. See [provider prerequisites and consistency protocol](../research.md).
