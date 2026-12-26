# Contract: Workflow Syntax, Configuration and Web Interface

## Configuration

```ini
[actions]
;; Deployment environments and approval gates. Requires [audit] RECORD_OUTPUT = database.
;ENVIRONMENTS_ENABLED = false
```

When enabled without database audit recording, the feature stays off and an error is logged at start-up.

## Workflow syntax

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production          # or: environment: {name: production}
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
          REGION: ${{ vars.REGION }}
```

| Situation | Behaviour |
|-----------|-----------|
| Name is an expression | Evaluated when the job's `needs` are finished; the result is treated like a literal name |
| Name matches a repository environment | That environment is used |
| Otherwise matches an environment of the owning organisation | The organisation environment is used |
| No match | The job fails with "Environment `<name>` is not defined"; nothing is created |
| Environment has no rules | The job starts and receives the environment's secrets and variables |
| Environment has rules | The job is held; nothing of the environment is delivered until every rule is satisfied |
| Run executes a fork's workflow for a pull request | The job runs as today, without any environment values, and is not a deployment |
| Feature switched off | `environment` is ignored as today; a job already held when the switch was turned off fails |

Precedence inside the job for a name defined at several levels: environment, then repository, then organisation, then instance (variables only).

Environment variables are not visible to expressions Gitea evaluates before the job starts (`if`, `concurrency`, matrix, the environment name).

A held job does not occupy a concurrency group or a `max-parallel` slot. Other jobs of the run that do not need it are unaffected.

## Web pages

| Page | Path | Who | Content |
|------|------|-----|---------|
| Environment list | `/{owner}/{repo}/settings/actions/environments` | Repository admins | Repository environments, inherited ones marked read-only, a warning on environments with secrets and no rules |
| Environment edit | `…/settings/actions/environments/{name}` | Repository admins | URL, reviewers and required approvals, wait timer, branch and tag patterns, external gate with last delivery outcome, secrets (name and last change only), variables, delete |
| Organisation environments | `/org/{org}/settings/actions/environments[/{name}]` | Organisation owners | Same |
| Environment overview | `/{owner}/{repo}/actions/environments/{name}` | Actions readers | Pending deployments with checkboxes and Approve / Reject for reviewers, then deployment history |
| Deployment review | `/{owner}/{repo}/actions/runs/{run}/deployments/{id}` | Actions readers | Commit, branch or tag, triggered by, workflow, link comparing with the last successful deployment (or a note that there is none), rule status, reviews, Approve / Reject with comment, Force with reason for instance administrators |
| Run view | existing | Actions readers | A held job shows "Awaiting approval" and links to its deployment review |

All changes are `POST` with CSRF protection. The batch action posts the selected deployment IDs; each is checked and recorded on its own, and the result page lists per deployment whether it was recorded or why it was left held. Comments, reasons and environment names are rendered as plain text.

## Notifications

| Event | Recipients |
|-------|------------|
| Deployment awaiting review | Eligible reviewers, so never the person who triggered it |
| Deployment forced by break-glass | The environment's reviewers and the repository's admins |

Sent by e-mail and to the in-app notification list.
