# Deployment environments

Draft for a pull request to <https://gitea.com/gitea/docs>.

A deployment environment protects jobs that deploy. A job that names an environment gets its secrets and variables only after the environment's protection rules are satisfied. Until then no runner can take the job.

## Enable the feature

```ini
[security]
SECRET_KEY = <output of: gitea generate secret SECRET_KEY>

[audit]
RECORD_OUTPUT = database

[actions]
ENVIRONMENTS = true
```

If the audit log is not recorded in the database, or `SECRET_KEY` is not configured, the feature stays off. The log and the self-check page in the admin panel say why.

Do not change `SECRET_KEY` on an instance that is in use: existing secrets become unreadable, and the audit log of environments can no longer be verified or extended.

| Setting | Default | Effect |
|---|---|---|
| `[actions] ENVIRONMENTS` | `false` | Enables deployment environments |
| `[audit] ENVIRONMENT_RETENTION_DAYS` | `365` | Days to keep audit entries of environments, 0 keeps them forever. `RETENTION_DAYS` does not affect them |

| Cron task | Schedule | Purpose |
|---|---|---|
| `check_action_deployments` | every 30 seconds | Releases elapsed timers, expires old deployments, retries notifications and gate requests |
| `delete_old_environment_audit_events` | every 24 hours | Removes old audit entries |
| `anchor_audit_chain` | every 10 minutes | Writes a missing anchor of the audit log |

## Use an environment

Create the environment under **Settings > Actions > Environments** of the repository, then name it in the workflow:

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: production
      url: https://example.com
    steps:
      - run: ./deploy.sh
        env:
          PASSWORD: ${{ secrets.DB_PASSWORD }}
```

`environment: production` is a shorter form. The name can be an expression using `github`, `needs`, `strategy`, `matrix`, `inputs` and `vars`, but not secrets or the environment's own variables. The case of the name does not matter.

A job that calls a reusable workflow with `uses:` cannot name an environment, but the jobs inside the called workflow can. They use the environments of the repository in which the run takes place.

Owners of an organization can define environments for all or selected repositories of the organization. If a repository defines an environment with the same name, only the one of the repository is used.

An environment without rules only limits which jobs see its secrets. Anyone who can push a workflow can then use them, so add reviewers or restrict the branches.

## Protection rules

- **Reviewers**: users or teams, and the number of approvals needed. The person who requested a deployment cannot approve it.
- **Branches and tags**: patterns for the refs that may deploy. Jobs on other refs fail at once.
- **Wait timer**: a delay before the deployment is released.
- **External gate**: a web service that approves or rejects each deployment. Requests to it are signed with the gate's secret and follow `[security] ALLOWED_HOST_LIST`.

A deployment that is still held 30 days after its wait timer elapsed expires.

Pull requests from forks and AGit pull requests can never deploy.

A site administrator can release a held deployment without the approvals by breaking the glass. This needs a reason, is recorded in the audit log, and notifies the reviewers.

### Re-running a job

A job that failed or was cancelled while running can be re-run without a new approval if the job, the workflow source and the outputs of the jobs it needs are unchanged, and nothing newer was deployed. Everything else needs a new approval.

Changed repository variables, and actions referenced by a moving tag or branch, are not detected. Pin actions to a commit if this matters.

## Verify the audit log

Entries of environments are chained, so later changes to the database can be detected:

```bash
gitea admin audit verify
```

| Exit code | Meaning |
|---|---|
| 0 | The entries are intact |
| 1 | Entries were changed, removed, added or reordered. The first affected entry is shown |
| 2 | The check could not run |

The audit log page in the admin panel has the same check.

After restoring a backup, the check reports missing entries, because the database is older than the last anchor in the Actions log storage. Once you have confirmed that the restore is the reason, use `--from <sequence number>` to check only the entries after that point.

## Things to know before enabling

- **Undefined environments fail.** Before, `environment:` in a workflow was ignored. Once the feature is on, a job naming an environment that does not exist fails. Create the environments that your workflows name first.
- **Turning the feature off is not a bypass.** Held deployments stay held, and jobs naming a defined environment fail.
- **Jobs created before the upgrade** run as before and get no environment secrets. Re-running such a job does not change this, start a new run instead.
- **Concurrency.** A run with a held job is unfinished. If the workflow sets `concurrency`, later runs of the group wait behind it unless `cancel-in-progress` is set. Concurrency set on the job itself only starts to count after the release.
- **Shared runners.** Environments decide when a job gets its secrets, not where it runs. A runner that also runs untrusted jobs can expose them. Use dedicated or ephemeral runners for deployments.
- **OIDC tokens** do not contain the environment. Do not rely on them to tell an approved deployment from another job of the repository.
