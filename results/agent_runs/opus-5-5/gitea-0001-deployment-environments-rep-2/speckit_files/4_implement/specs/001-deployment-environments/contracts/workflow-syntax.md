# Contract: Workflow syntax and job behaviour

This contract follows the GitHub `jobs.<job_id>.environment` syntax.

```yaml
jobs:
  deploy-prod:
    runs-on: ubuntu-latest
    environment: production
  deploy-dyn:
    needs: plan
    environment:
      name: ${{ needs.plan.outputs.target }}
      url: https://example.com
    steps: [...]
```

## Accepted forms and expressions

- The value can be a string, or a mapping with `name` (required) and `url` (optional).
- `name` can use expressions with the contexts `github`, `needs`, `strategy`, `matrix`, `vars` and `inputs`.
- The resolved name is what gets checked, shown and audited. An empty resolved name means the job has no environment.
- `url` is stored for display only. Gitea does not evaluate `url` expressions from step outputs in 1.28.

## Behaviour when `[actions] ENVIRONMENTS = true`

| Situation | Job result | Environment secrets | Message shown on the job |
|---|---|---|---|
| No environment exists with that name (case-insensitive) in the repository, or in an organisation that allows this repository | failure | none | `Environment "<name>" not found` |
| Fork or untrusted run targets a protected environment | failure | none | `Runs from forks cannot deploy to protected environment "<name>"` |
| Fork or untrusted run targets an unprotected environment | runs | none | none |
| `run.Ref` is not allowed by the branch policy | failure, never held | none | `Ref "<ref>" is not allowed to deploy to "<name>"` |
| Environment has no protection rules | runs at once | yes | none |
| Gates are pending | stays blocked and is never offered to runners | none | `Waiting for approval / wait timer / external gate` |
| A deployment is rejected, expired, cancelled, or its environment is deleted | failure. Jobs that `need` it are skipped | none | reason |
| All gates pass, checked again at release | waiting, then runs | yes, with environment > repository > organisation precedence | none |

When `[actions] ENVIRONMENTS = false`, nothing changes from today: the key is parsed and ignored, and no environment secrets are delivered.

## Grouping and re-runs

- All jobs in one run attempt that resolve to the same environment share a single deployment and a single approval.
- A re-run creates a new attempt, which gets a new deployment and must pass the current rules again. The approval prompt links to the previous deployment.
