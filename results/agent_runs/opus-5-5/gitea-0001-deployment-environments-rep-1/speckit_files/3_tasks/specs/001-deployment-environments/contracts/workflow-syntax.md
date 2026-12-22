# Contract: Workflow syntax and job behavior

## Syntax (GitHub-compatible)

```yaml
jobs:
  deploy-staging:
    runs-on: ubuntu-latest
    environment: staging
    steps: [...]
  deploy-prod:
    needs: deploy-staging
    runs-on: ubuntu-latest
    environment:
      name: production
      url: https://prod.example.com   # accepted, ignored: the environment's configured URL is shown
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}   # production value
          REGION: ${{ vars.REGION }}               # production value if defined there
```

- `name` may use the `github`, `inputs`, `vars` and `matrix` contexts, e.g. `environment: ${{ matrix.env }}`.
- Names that are still unresolved after evaluation (for example ones using `needs.*.outputs`) are treated as undefined.
- `environment` on a reusable-workflow caller job (`uses:`) is rejected; declare it on the called workflow's jobs instead.

## Resolution (FR-006, FR-007, FR-002)

1. Look for a repository environment with the same case-insensitive name.
2. Otherwise, look for an organisation environment of the repository's owner.
3. Otherwise, fail the job before it starts, with the summary "Environment `prodution` is not defined for this repository". No environment is created automatically.

## Outcomes when the job's needs are done

| Condition | Job | Deployment | Reviewers notified |
|---|---|---|---|
| Feature disabled | runs as if `environment` were absent | none | no |
| Fork PR run (not `pull_request_target`) | Failure, summary explains | `policy_failed` | no |
| Environment undefined | Failure, summary names the environment | none | no |
| Ref fails branch/tag policy | Failure, summary names the policy | `policy_failed` | no |
| No protection rules | Waiting → runs with environment secrets and variables | `released` immediately | no |
| Rules pending | stays Blocked; shown as "Waiting for deployment approval" | `awaiting` | yes (if reviewers configured) |
| Rules satisfied or break-glass | Waiting → runs | `released` | break-glass only |
| Rejected / expired / environment deleted / gate failure | Failure with reason | terminal state | no |
| Run cancelled while held | Cancelled | `cancelled` | no |

## Secrets and variables seen by a released job (FR-008, FR-009)

The released job sees the following, where later layers override earlier ones by name:

- secrets: organisation secrets, then repository secrets, then environment secrets;
- variables: global variables, then organisation variables, then repository variables, then environment variables.

Other jobs in the same run never see environment values. Re-runs create a new deployment that needs fresh approval (FR-023).
