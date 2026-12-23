# Workflow Contract: External Secret References

`external-secrets` is a Gitea Actions job property. `values` maps aliases exposed through the existing `secrets` context to backend references. An optional `passthrough` requests one scoped provider credential for the job:

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    external-secrets:
      values:
        REGISTRY_PASSWORD:
          connection: release-vault
          path: applications/${{ github.repository }}/deploy/${{ inputs.stage }}
          key: password
      passthrough:
        connection: release-vault
```

Contract rules:

- Gitea evaluates `path` before dispatch. Supported expression contexts are `github`, `inputs`, `matrix`, `needs`, and `vars`; expressions requiring runner-time state or secret values fail validation.
- `connection` resolves within the organization that owns the repository. A missing, disabled, unhealthy, or unauthorized connection fails the job's secret resolution.
- `key` selects one value from the provider response. The resolved alias is supplied as `secrets.REGISTRY_PASSWORD` only to that concrete runner job. A reusable workflow job declares and resolves its own references using its input values; external values are not implicitly forwarded by callers.
- An explicit `version` is rejected in this release. Vault and AWS reads use their latest/current version.
- Passthrough is disabled by default on each connection, must be explicitly enabled by an organization owner, and is denied by policy for fork pull request jobs. It supplies `VAULT_TOKEN` for Vault or `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, and `AWS_SESSION_TOKEN` for AWS through the runner's secret payload. Only one passthrough connection may be requested by a job.
- Gitea checks instance enablement, fork status, repository/environment policy, and endpoint egress policy before a provider read or delivery. Provider paths remain constrained by provider-side permissions.
- The runner task receives values in the existing Actions secret payload. The task delivery must register them with the runner's log masker; acceptance validation verifies that exact values are hidden. Resolution errors identify the connection/reference and next action without returning provider credentials or values.
- A fork pull request job receives no external value or passthrough credential, including `pull_request_target` jobs.

## Errors

Malformed declarations fail workflow/job validation. A request-time missing connection, denied policy, disallowed endpoint, provider outage, missing path/key, or lease failure fails closed. No error path falls back to a Gitea-managed secret or stale cached value.
