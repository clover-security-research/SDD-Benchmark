# Contract: Workflow syntax

Applies when `[actions].ENVIRONMENTS_ENABLED` is true. Otherwise `environment:` is accepted and ignored, as today.

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
```

```yaml
    environment:
      name: ${{ inputs.target }}
      url: https://${{ inputs.target }}.example.com
```

| Part | Rule |
|---|---|
| Name | String or expression using `github`, `inputs`, `vars`, `needs`, `strategy` or `matrix`. Matched regardless of case |
| URL | Same contexts. If it cannot be evaluated before the job starts, or is not `http(s)`, the environment's own URL is shown |
| Unknown or empty name | The job fails, with an explanation in its summary. Environments are never created implicitly |
| Matrix | Each combination is its own deployment |
| Job with `uses:` | Cannot declare an environment. Jobs inside the called workflow can |
| `if:` is false | The job is skipped, and no deployment is created |

## What the job receives

- Secrets and variables of the environment, only after release. They override repository, organisation and instance values.
- Environment variables are not available in job-level expressions evaluated by the server: `if`, `name`, `runs-on`, `strategy`, `concurrency` and `environment` itself. They are available in steps.
- In a called workflow, environment secrets arrive only if every caller passes them on with `secrets: inherit` or an explicit mapping.

## Outcomes visible to other jobs

| Deployment | `needs.<job>.result` |
|---|---|
| Refused or rejected | `failure` |
| Expired or cancelled | `cancelled` |
| Otherwise | The job's own result |

## Release note

Workflows that already contain `environment:` need a matching environment before the feature is switched on. Otherwise those jobs fail.
