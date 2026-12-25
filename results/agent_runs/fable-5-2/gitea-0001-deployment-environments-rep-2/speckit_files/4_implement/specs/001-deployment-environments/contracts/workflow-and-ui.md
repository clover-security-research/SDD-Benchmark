# Contract: Workflow syntax, configuration and web interface

## Workflow syntax

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production          # or:
    # environment:
    #   name: production
    #   url: https://example.com
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
          REGION: ${{ vars.REGION }}
```

| Behaviour | Requirement |
|---|---|
| One environment per job; `name` may be an expression using `github`, `inputs`, `vars`, `matrix` and `needs` | FR-008 |
| Name matched ignoring case against the repository's environments, then the organisation's | FR-002, FR-037 |
| Unknown name: the job fails with a job summary naming the environment | FR-009 |
| Run from a fork pull request: the job fails with an explanation | FR-007 |
| Ref not allowed by the environment: the job fails with an explanation | FR-026 |
| Otherwise the job stays `blocked` while its deployment is `awaiting_approval`, then runs | FR-011 |
| `secrets.*` and `vars.*` of the environment exist only inside the released job and win over repository and organisation values of the same name; secrets are masked in logs like any secret | FR-004–FR-006 |
| Environment variables are not available to the job's `if:`, `concurrency:`, `runs-on:` or `strategy:` | FR-004 |
| A reusable workflow's job may declare an environment; it resolves in the repository whose run it is | FR-008 |
| Jobs without `environment:` are unaffected | FR-011 |
| With the feature off the key is ignored, as today | FR-049 |

## Configuration (`app.ini`)

```ini
[actions]
;; Enable deployment environments: named deployment targets with their own secrets, variables and protection rules.
;ENVIRONMENTS = false
;; Time after which a deployment still awaiting approval expires
;ENVIRONMENT_PENDING_TIMEOUT = 720h
;; Longest time an external gate may take to answer; an environment can set a shorter one
;ENVIRONMENT_GATE_TIMEOUT = 24h
;; Time during which re-running a failed deployment job reuses its approval
;ENVIRONMENT_APPROVAL_CARRY_OVER = 24h
```

External gate requests follow `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST` and `[webhook] DELIVER_TIMEOUT`.
Audit entries follow `[audit] RECORD_OUTPUT` and `RETENTION_DAYS`.

## Web routes

All answer 404 while the feature is off. POST routes use the existing CSRF protection and accept only a
browser session, never a token.

| Route | Access | Purpose |
|---|---|---|
| `GET /{owner}/{repo}/settings/actions/environments` | Repository admin | List, create |
| `GET, POST /{owner}/{repo}/settings/actions/environments/{name}` | Repository admin | Edit URL and protection rules |
| `POST …/environments/{name}/delete` | Repository admin | Delete |
| `POST …/environments/{name}/secrets`, `…/secrets/delete` | Repository admin | Add or replace, remove a secret |
| `POST …/environments/{name}/variables/new`, `…/{id}/edit`, `…/{id}/delete` | Repository admin | Manage variables |
| `/org/{org}/settings/actions/environments…` | Organisation owner | Same pages for shared environments |
| `GET /{owner}/{repo}/actions/environments` | Actions reader | Environments with their latest deployment and count awaiting approval |
| `GET /{owner}/{repo}/actions/environments/{name}` | Actions reader | Deployments awaiting approval, history, median time held |
| `POST /{owner}/{repo}/actions/environments/{name}/review` | Signed in; eligibility per deployment | Approve or reject the selected deployments; the response lists each one's outcome (FR-023) |
| `POST /{owner}/{repo}/actions/runs/{run}/jobs/{job}/deployment/review` | Signed in; eligibility decided by the service | Approve or reject from the run page |
| `POST /{owner}/{repo}/actions/runs/{run}/jobs/{job}/deployment/bypass` | Instance administrator | Break-glass with a reason |

## Pages

- **Environment settings**: name (fixed after creation), URL, reviewers (users and teams) with required approvals, wait timer, allowed branches and tags, external gate (URL, secret, timeout), then the secrets and variables lists used elsewhere in Actions settings. Secret values and the gate secret are never shown.
- **Environment page**: each deployment awaiting approval shows commit, workflow, job, who triggered it, approvals so far, timer and gate state, and whether the viewer may review it. Checkboxes select several for one approve or reject with a comment. If the approval count can no longer be reached, the page says so and that a repository admin can change the reviewers.
- **Run page**: a held job shows the environment, the reason it is waiting, a link comparing the last successful deployment of that environment with this commit, and approve / reject with a comment for eligible reviewers. The triggering person sees that someone else must approve. Instance administrators also see "Bypass protection rules", which requires a reason. A refused or rejected job shows the reason.
- **Audit log**: unchanged; the action filter offers `actions:environment`.

## E-mail

| Event | Recipients |
|---|---|
| Deployment awaiting approval | Eligible reviewers |
| Released, rejected, expired | Whoever triggered the run or re-run |
| Break-glass used | Eligible reviewers and repository admins |

A recipient whose Actions e-mail preference is `disabled` is skipped.
